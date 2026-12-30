"""Local, manually controlled Windows worker for frozen v2 real-case plans."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
from threading import Lock
import shutil
import subprocess
import sys
from uuid import uuid4
from xml.etree import ElementTree

from .batch import BudgetStop, batch_lock
from .common import CACHE, NO_CONSOLE, ROOT, RUNS, now, read_json, run_path, sha256, write_json
from .data_study import DataStudy, elapsed
from .dataset_experiment import freeze_plan, ordered_cases, plan_lock_path, reproduce


def optional_json(path):
    try:
        return read_json(path)
    except FileNotFoundError:
        return {}


def implementation_hashes():
    return {path.relative_to(ROOT).as_posix(): sha256(path)
            for path in sorted((ROOT / "ci_demo").glob("*.py"))}


def real_records(state):
    return {name: row for name, row in state["operations"].items() if row["stage"] == "real_reproduction"}


def storage_status(state, minimum):
    volumes = dict.fromkeys(Path(entry["path"]).anchor for entry in state.get("artifact_baseline", []))
    result = {}
    for volume in volumes:
        free = shutil.disk_usage(volume).free
        result[volume] = {"free_bytes": free, "required_bytes": minimum, "shortfall_bytes": max(0, minimum - free)}
    return result


def format_shortfall(volumes):
    return "; ".join(f"{name} has {row['free_bytes'] / 1024**3:.2f} GiB free, needs "
                     f"{row['shortfall_bytes'] / 1024**3:.2f} GiB more to reach {row['required_bytes'] / 1024**3:g} GiB"
                     for name, row in volumes.items() if row["shortfall_bytes"])


def blockers(state, volumes, *, live=False):
    reasons = []
    if not state["execution_enabled"] or state.get("pending_gates"):
        reasons.append("Collection gates: " + (", ".join(state.get("pending_gates", [])) or "execution disabled"))
    shortfall = format_shortfall(volumes)
    if shortfall:
        reasons.append(shortfall)
    if not live:
        for name, row in real_records(state).items():
            if row["status"] == "reserved":
                reasons.append(f"Unresolved operation {name} ({row.get('artifacts', {}).get('run_id', 'no run ID')}); "
                               "inspect evidence or run RecoverAfterReboot if Windows restarted")
    return reasons


def reviewed_runs(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if key in {"run_id", "reproduction_run"} and isinstance(item, str) and item.startswith("reproduce-"):
                yield item
            else:
                yield from reviewed_runs(item)
    elif isinstance(value, list):
        for item in value:
            yield from reviewed_runs(item)


def review_index():
    receipts = [read_json(path) for path in (ROOT / "docs/evidence").glob("dataset-v2*review*.json")]
    exported = {read_json(path)["run_id"] for path in (CACHE / "dataset-v2/records-retrieval-v5").glob("*/manifest.json")}
    def reference_only(receipt):
        records = receipt.get('records')
        return bool(records) and isinstance(records, list) and all(
            isinstance(row, dict) and set(row) <= {'source_case_id', 'run_id', 'role', 'manifest_sha256'}
            for row in records)
    reviewed = exported.union(run_id for receipt in receipts if not reference_only(receipt)
                              for run_id in reviewed_runs(receipt))
    reviewed.update(run_id for path in (CACHE / "dataset-v2/assessments").glob("*.json")
                    for run_id in reviewed_runs(read_json(path)))
    awaiting_export = {row["run_id"] for receipt in receipts for row in receipt.get("records", [])
                       if (row.get("disposition") == "keep_for_silver_export" or
                           (isinstance(row.get('assessment'), dict) and row['assessment'].get('quality') == 'silver'
                            and row['assessment'].get('disposition') == 'include'))} - exported
    return sorted(reviewed), sorted(awaiting_export)


def pending_reviews(records, reviewed):
    return [{"operation": name, **row["result"]}
            for name, row in records.items() if (row.get("result") or {}).get("historical_supported")
            and row["result"]["run_id"] not in reviewed]


def case_timing(case_root, duration, guard):
    parts = {}
    for name in ("docker-build", "historical-base", "historical-fixed"):
        row = optional_json(case_root / (name + ".json"))
        parts[name] = row.get("duration_seconds")
    return {"duration_seconds": round(duration, 3), "admission_and_guards_seconds": round(guard, 3),
            "source_preparation_and_other_seconds": round(max(0, duration - guard - sum(v or 0 for v in parts.values())), 3),
            "docker_command_seconds": parts}


def next_windows_boot(reserved_at):
    since = datetime.fromisoformat(reserved_at).astimezone(timezone.utc).isoformat(timespec="seconds")
    query = ("*[System[Provider[@Name='Microsoft-Windows-Kernel-General'] and EventID=12"
             f" and TimeCreated[@SystemTime > '{since.replace('+00:00', 'Z')}']]]")
    result = subprocess.run(["wevtutil", "qe", "System", "/q:" + query, "/f:xml", "/rd:false", "/c:1"],
                            capture_output=True, text=True, timeout=15, check=True, creationflags=NO_CONSOLE)
    if not result.stdout.strip():
        raise ValueError("Windows System log has no verified reboot after reservation")
    ns = {"w": "http://schemas.microsoft.com/win/2004/08/events/event"}
    system = ElementTree.fromstring(result.stdout).find("w:System", ns)
    if (system.find("w:Provider", ns).attrib["Name"] != "Microsoft-Windows-Kernel-General"
            or system.findtext("w:EventID", namespaces=ns) != "12"):
        raise ValueError("Unexpected Windows boot event")
    timestamp = system.find("w:TimeCreated", ns).attrib["SystemTime"]
    boot = datetime.fromisoformat(timestamp)
    cutoff = boot.replace(microsecond=0) + timedelta(seconds=1)
    if not datetime.fromisoformat(reserved_at) < boot <= datetime.fromisoformat(now()):
        raise ValueError("Boot event is outside the interrupted operation timeline")
    return cutoff, {"provider": "Microsoft-Windows-Kernel-General", "event_id": 12,
                    "event_record_id": system.findtext("w:EventRecordID", namespaces=ns), "boot_time": timestamp}


class Collection:
    def __init__(self, study):
        self.study = study
        self.root = study.folder / "collection"
        self.control = self.root / "control.lock"
        self.owner = self.root / "owner.lock"
        self.active = self.root / "active.json"
        self.review = self.root / "review-queue.json"

    def progress_path(self, attempt):
        return self.root / (attempt["id"] + "-progress.json")

    def stop_path(self, attempt):
        return self.root / (attempt["id"] + "-stop.json")

    def owner_running(self):
        if not self.owner.exists():
            return False
        try:
            with batch_lock(self.owner):
                return False
        except RuntimeError:
            return True

    def worker_state(self, attempt):
        progress = optional_json(self.progress_path(attempt)) if attempt else {}
        running = self.owner_running()
        status = progress.get("status", "idle")
        if attempt and status == "starting" and not running:
            age = (datetime.fromisoformat(now()) - datetime.fromisoformat(attempt["started_at"])).total_seconds()
            if age < 30:
                return True, progress
        if status in {"starting", "running"} and not running:
            progress["status"] = "interrupted"
        return running, progress

    def refresh_reviews(self):
        with batch_lock(self.study.lock, wait_seconds=5):
            state = read_json(self.study.manifest)
        reviewed, awaiting_export = review_index()
        queue = pending_reviews(real_records(state), set(reviewed))
        result = {"checked_at": now(), "reviewed_run_ids": reviewed, "pending": queue, "awaiting_export": awaiting_export}
        with batch_lock(self.control, wait_seconds=5):
            write_json(self.review, result)
        return {"path": str(self.review), "pending": len(queue),
                "by_role": dict(Counter(row["role"] for row in queue)), "awaiting_export": len(awaiting_export)}

    def status(self):
        with batch_lock(self.control, wait_seconds=5):
            attempt = optional_json(self.active)
            live, progress = self.worker_state(attempt)
            stopping = bool(attempt and self.stop_path(attempt).exists() and live)
            index = optional_json(self.review)
        header = {"study_id": self.study.folder.name, "worker_live": live, "progress": progress,
                  "stop_requested": stopping, "plan": attempt.get("job", {}).get("plan"), "log": attempt.get("log")}
        try:
            with batch_lock(self.study.lock, wait_seconds=2):
                state = read_json(self.study.manifest)
        except RuntimeError as exc:
            return {**header, "ledger_busy": str(exc)}
        limits = (self.study.specification(state) if isinstance(self.study, DataStudy)
                  else read_json(self.study.spec_path))["limits"]
        records = real_records(state)
        volumes = storage_status(state, limits["minimum_free_bytes"])
        terminal = [row for row in records.values() if row["status"] != "reserved"]
        job = attempt.get("job", {})
        scope = {"real-" + case for case in job.get("profiles", [])}
        pending = scope.difference(records).difference("real-" + case for case in progress.get("skipped", []))
        job_finished = [records[name] for name in scope.intersection(records) if records[name].get("finished_at")]
        seconds = elapsed({"preledger_charge_seconds":0, "operations":dict(enumerate(job_finished))},
                          datetime.fromisoformat(now()))
        strict = sum(bool((row.get("result") or {}).get("historical_supported")) for row in job_finished)
        used_state = state if live else {**state, "operations": {
            key: row for key, row in state["operations"].items() if row.get("finished_at")}}
        review_count = len(pending_reviews(records, set(index["reviewed_run_ids"]))) if index else None
        return {**header, "job_profiles": len(scope),
                "job_finished": len(job_finished), "job_strict_reproduced": strict, "job_seconds": seconds,
                "job_strict_per_hour": round(3600 * strict / seconds, 2) if seconds else None,
                "job_pending": len(pending), "study_terminal_profiles": len(terminal),
                "study_profiles_by_status": dict(Counter(row["status"] for row in records.values())),
                "study_strict_profiles": sum(bool((row.get("result") or {}).get("historical_supported")) for row in terminal),
                "review_pending": review_count, "review_index_at": index.get("checked_at"),
                "review_awaiting_export": len(index.get("awaiting_export", [])) if index else None,
                "silver_prototype_exports": sum(1 for _ in (CACHE / "dataset-v2/records-retrieval-v5").glob("*/manifest.json")),
                "charged_seconds": elapsed(used_state, datetime.fromisoformat(now())),
                "execution_limit_seconds": limits["execution_seconds"], "unsettled_reservations": [
                    name for name, row in state["operations"].items() if row["status"] == "reserved"],
                "volumes": volumes, "blockers": blockers(state, volumes, live=live)}

    def preflight(self):
        state = read_json(self.study.manifest)
        limits = (self.study.specification(state) if isinstance(self.study, DataStudy)
                  else read_json(self.study.spec_path))["limits"]
        reasons = blockers(state, storage_status(state, limits["minimum_free_bytes"]))
        if reasons:
            raise BudgetStop(" | ".join(reasons))
        self.study.check("real_reproduction", timeout=limits["build_seconds"])

    def locked_plan(self, job):
        path = (ROOT / job["plan"]).resolve()
        if not path.is_relative_to((ROOT / "data-manifests").resolve()) or path.suffix != ".json":
            raise ValueError("Plan must be a JSON manifest under data-manifests")
        if sha256(path) != job["plan_sha256"] or implementation_hashes() != job["implementation"]:
            raise ValueError("Frozen plan or collection implementation changed")
        with batch_lock(self.study.lock, wait_seconds=self.study.metadata_lock_wait_seconds):
            plan = freeze_plan(self.study, path)
            plan["_locked_cases"] = read_json(plan_lock_path(self.study, path))["cases"]
        plan["_locked_plan_sha256"] = job["plan_sha256"]
        return plan

    def launch(self, plan_path=None, limit=None, workers=1):
        state = read_json(self.study.manifest)
        if state.get('collection_amendment'):
            if workers != 1 or (limit is not None and not 1 <= limit <= 40):
                raise ValueError('Amended collection requires one worker and batches of at most 40')
            if plan_path is not None and limit is None:
                limit = 40
        with batch_lock(self.control, wait_seconds=5):
            previous = optional_json(self.active)
            live, progress = self.worker_state(previous)
            if live:
                raise RuntimeError("A collector already owns this study")
            if plan_path is None and (not previous or progress.get("status") == "completed"):
                raise ValueError("No unfinished collection job; use Start with a plan")
            if plan_path is not None and previous and progress.get("status") not in {"completed", "stopped", "blocked", "failed", "interrupted"}:
                raise RuntimeError("Existing collection job is not ready to be replaced")
            with batch_lock(self.study.folder / "reproduction-worker.lock"):
                self.preflight()
                if plan_path is None:
                    job = previous["job"]
                    if state.get('collection_amendment') and (job.get('workers', 1) != 1 or len(job['profiles']) > 40):
                        raise ValueError('Legacy job exceeds amended worker/batch bounds; use a bounded new handoff')
                    self.locked_plan(job)
                else:
                    path = (ROOT / plan_path).resolve()
                    if not path.is_relative_to((ROOT / "data-manifests").resolve()) or path.suffix != ".json":
                        raise ValueError("Plan must be a JSON manifest under data-manifests")
                    job = {"id": uuid4().hex, "plan": path.relative_to(ROOT).as_posix(), "plan_sha256": sha256(path),
                           "implementation": implementation_hashes(), "limit": limit, "workers": workers}
                    plan = self.locked_plan(job)
                    records = real_records(read_json(self.study.manifest))
                    prior_skips = set()
                    if previous.get('job', {}).get('plan') == job['plan']:
                        prior_skips.update(previous['job'].get('excluded_profiles', []))
                        prior_skips.update(progress.get('skipped', []))
                    job['excluded_profiles'] = sorted(prior_skips)
                    held = optional_json(self.root / 'infrastructure-holds.json').get('repos', {})
                    from .environment_correction import held_profile_allowed
                    pending = [row["case_id"] for row in ordered_cases(plan)
                               if "real-" + row["case_id"] not in records and row['case_id'] not in prior_skips
                               and (('https://github.com/' + row.get('repo', '')) not in held
                                    or held_profile_allowed(row, held['https://github.com/' + row['repo']], records))]
                    job["profiles"] = pending[:limit]
                    if workers == 2 and (limit is None or limit > 40 or any(
                            row["role"] != "train" for row in plan["selected"] if row["case_id"] in job["profiles"])):
                        raise ValueError("Parallel jobs require a bounded, train-only scope of at most 40 profiles")
                    if not job["profiles"]:
                        return {"status": "completed", "reason": "All plan profiles already have ledger records"}
            attempt = {"id": uuid4().hex, "job": job, "started_at": now()}
            log = self.root / (attempt["id"] + ".log")
            attempt["log"] = str(log)
            write_json(self.progress_path(attempt), {"status": "starting", "updated_at": now()})
            write_json(self.active, attempt)
            args = [sys.executable, "-u", "-m", "ci_demo.collection_worker", "worker", "--attempt", attempt["id"]]
            kwargs = {"creationflags": subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == "nt" else {"start_new_session": True}
            try:
                with log.open("xb") as output:
                    process = subprocess.Popen(args, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=output,
                                               stderr=subprocess.STDOUT, **kwargs)
            except OSError as exc:
                write_json(self.progress_path(attempt), {"status": "failed", "error": str(exc), "updated_at": now()})
                raise
        return {"status": "starting", "pid": process.pid, "job_id": job["id"], "log": str(log)}

    def stop(self):
        with batch_lock(self.control, wait_seconds=5):
            attempt = optional_json(self.active)
            live, progress = self.worker_state(attempt)
            if not attempt or not live or progress.get("status") not in {"starting", "running"}:
                return {"status": progress.get("status", "idle")}
            write_json(self.stop_path(attempt), {"requested_at": now()})
        return {"status": "stop_requested", "log": attempt["log"]}

    def recover_after_reboot(self):
        with batch_lock(self.control, wait_seconds=5):
            if self.worker_state(optional_json(self.active))[0]:
                raise RuntimeError("Collection worker still owns the study")
            with batch_lock(self.study.folder / "reproduction-worker.lock"), batch_lock(
                    self.study.lock, wait_seconds=self.study.metadata_lock_wait_seconds):
                state = read_json(self.study.manifest)
                orphaned = {name: row for name, row in real_records(state).items() if row["status"] == "reserved"}
                if not orphaned:
                    return {"status": "no_interrupted_reproduction"}
                if len(orphaned) > 2:
                    raise ValueError("More than two interrupted reproductions require individual reconciliation")
                if len(orphaned) == 2:
                    job = read_json(self.active)["job"]
                    if job.get("workers") != 2 or not set(orphaned).issubset(
                            {"real-" + case_id for case_id in job["profiles"]}):
                        raise ValueError("Interrupted records do not belong to the same parallel job")
                recovered = []
                for operation, row in orphaned.items():
                    cutoff, boot_event = next_windows_boot(row["reserved_at"])
                    artifacts = row.get("artifacts", {})
                    run_id = artifacts.get("run_id")
                    evidence = {}
                    if run_id:
                        folder = run_path(run_id)
                        raw = read_json(folder / "manifest.json")
                        if (raw.get("kind") != "case_reproduction" or raw.get("status") != "running"
                                or raw.get("source", {}).get("case_id") != operation.removeprefix("real-")
                                or raw.get("finished_at")):
                            raise ValueError("Saved run needs individual reconciliation")
                        for path in folder.iterdir():
                            if path.is_file():
                                if path.stat().st_mtime > cutoff.timestamp():
                                    raise ValueError("Saved run has evidence newer than the reboot")
                                evidence[path.name] = sha256(path)
                    recovery = {"recorded_at": now(), "charged_until_upper_bound": cutoff.isoformat(),
                                "windows_boot": boot_event, "raw_artifact_sha256": evidence}
                    row.update(status="unknown", finished_at=cutoff.isoformat(), recovery=recovery,
                               result={"run_id": run_id, "role": artifacts.get("role"), "status": "interrupted_unknown"},
                               error="Interrupted before a recorded outcome; never replay this profile")
                    recovered.append({"status": "recovered_as_unknown", "operation": operation,
                                      "run_id": run_id, **recovery})
                write_json(self.study.manifest, state)
        return recovered[0] if len(recovered) == 1 else {"status":"recovered_as_unknown","records":recovered}

    def write_batch_summary(self, attempt, progress):
        job = attempt["job"]
        with batch_lock(self.study.lock, wait_seconds=self.study.metadata_lock_wait_seconds):
            ledger = read_json(self.study.manifest)
        operations = real_records(ledger)
        ids = {"real-" + profile for profile in job["profiles"]}
        records = {name: row for name, row in operations.items() if name in ids and row.get("finished_at")}
        outcomes, failures, timings, runs = Counter(), Counter(), Counter(), set()
        infrastructure_signals = Counter()
        complete_timings = 0
        for row in records.values():
            result = row.get("result") or {}
            outcomes[result.get("status", row["status"])] += 1
            if result.get("error") or row.get("error"):
                failures[result.get("error") or row["error"]] += 1
            signal = result.get('infrastructure_failure') or {}
            if signal.get('error'):
                infrastructure_signals[signal['error']] += 1
            run_id = result.get("run_id")
            if not run_id:
                continue
            runs.add(run_id)
            timing = optional_json(self.root / "timing" / (run_id + ".json"))
            if timing:
                complete_timings += 1
                timings.update({"admission_and_guards":timing["admission_and_guards_seconds"],
                                "preparation_and_other":timing["source_preparation_and_other_seconds"]})
                timings.update({key:value for key,value in timing["docker_command_seconds"].items() if value is not None})
        seconds = elapsed({"preledger_charge_seconds":0,"operations":records}, datetime.fromisoformat(now()))
        strict = sum(bool((row.get("result") or {}).get("historical_supported")) for row in records.values())
        plan = read_json(ROOT / job["plan"])
        source_ids = {row["source_case_id"] for row in plan["selected"] if "real-" + row["case_id"] in records}
        exports = sum(read_json(path)["run_id"] in runs for path in
                      (CACHE / "dataset-v2/records-retrieval-v5").glob("*/manifest.json"))
        spec = (self.study.specification(ledger) if isinstance(self.study, DataStudy)
                else read_json(self.study.spec_path))["limits"]
        report = {"recorded_at":now(),"job_id":job["id"],"plan_sha256":job["plan_sha256"],
                  "status":progress["status"],"workers":job.get("workers",1),"scope":len(ids),
                  "source_cases":len(source_ids),"attempted":len(ids.intersection(operations)),"terminal":len(records),
                  "strict":strict,"v5_exports_at_checkpoint":exports,"outcomes":dict(outcomes),"failures":dict(failures),
                  "infrastructure_signals":dict(infrastructure_signals),
                  "execution_seconds_union":seconds,"strict_per_hour":round(3600*strict/seconds,2) if seconds else None,
                  "timing_receipts":complete_timings,"stage_seconds_sum":dict(timings),
                  "charged_seconds":elapsed(ledger, datetime.fromisoformat(now())),
                  "volumes":storage_status(ledger,spec["minimum_free_bytes"])}
        path = self.root / (attempt["id"] + "-summary.json")
        write_json(path,report)
        return str(path)

    def work(self, attempt_id):
        with batch_lock(self.owner):
            with batch_lock(self.control, wait_seconds=5):
                attempt = read_json(self.active)
                if attempt["id"] != attempt_id:
                    raise ValueError("Collection attempt was replaced")
                path = self.progress_path(attempt)
                if read_json(path)["status"] != "starting":
                    raise ValueError("Collection attempt was already started")
                progress = {"status": "running", "stage": "preflight", "pid": os.getpid(), "skipped": []}
                write_json(path, {**progress, "updated_at": now()})
            job = attempt["job"]
            stop_requested = self.stop_path(attempt).exists

            def write_progress():
                with batch_lock(self.control, wait_seconds=5):
                    write_json(path, {**progress, "updated_at": now()})

            checkpoint_lock = Lock()

            def checkpoint(*, stage, case_id, run_id=None, **measurements):
                with checkpoint_lock:
                    record_progress(stage, case_id, run_id, **measurements)

            def record_progress(stage, case_id, run_id, **measurements):
                if stage == "admission" and implementation_hashes() != job["implementation"]:
                    raise ValueError("Pinned implementation changed before case admission")
                if stage == "already_reproduced":
                    progress["skipped"].append(case_id)
                if stage == "case_finished":
                    timing = case_timing(RUNS / run_id, measurements["duration_seconds"], measurements["guard_seconds"])
                    write_json(self.root / "timing" / (run_id + ".json"),
                               {"case_id": case_id, "run_id": run_id, "recorded_at": now(),
                                "outcome": measurements["outcome"], **timing})
                    progress["last_finished"] = {"case_id": case_id, "run_id": run_id, **timing}
                if job.get("workers", 1) == 2:
                    active_cases = progress.setdefault("active_cases", {})
                    if stage in {"case_finished", "already_reproduced"}:
                        active_cases.pop(case_id, None)
                    else:
                        active_cases[case_id] = {"stage":stage,"run_id":run_id}
                progress.update(stage=stage, case_id=case_id, run_id=run_id)
                write_progress()

            try:
                if not stop_requested():
                    self.preflight()
                    plan = self.locked_plan(job)
                    result = subprocess.run(["docker", "info", "--format", "{{.OSType}}"],
                                            capture_output=True, text=True, timeout=30, check=False,
                                            creationflags=NO_CONSOLE)
                    if result.returncode or result.stdout.strip() != "linux":
                        raise BudgetStop("Docker Desktop must be ready in Linux mode")
                    worker_options = {"workers":2} if job.get("workers", 1) == 2 else {}
                    reproduce(self.study, plan, **worker_options, profiles=set(job["profiles"]), should_stop=stop_requested,
                              checkpoint=checkpoint)
                progress["status"] = "stopped" if stop_requested() else "completed"
            except BudgetStop as exc:
                progress.update(status="blocked", error=str(exc))
            except Exception as exc:
                progress.update(status="failed", error=str(exc))
                raise
            finally:
                write_progress()
                if progress["status"] in {"completed", "stopped", "blocked", "failed"} and (ROOT / job["plan"]).is_file():
                    progress["summary"] = self.write_batch_summary(attempt, progress)
                    write_progress()
                    if isinstance(self.study, DataStudy) and read_json(self.study.manifest).get('collection_amendment'):
                        from .collection_checkpoint import write_checkpoint
                        write_checkpoint(self.study)
                print(json.dumps(progress, ensure_ascii=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("start", "resume", "status", "stop", "review-queue",
                                             "recover-after-reboot", "worker"))
    parser.add_argument("--plan")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--attempt")
    parser.add_argument("--workers", type=int, choices=(1,2))
    args = parser.parse_args()
    if args.command == "start":
        if not args.plan or (args.limit is not None and args.limit <= 0):
            parser.error("Start requires --plan and an optional positive --limit")
    elif args.plan is not None or args.limit is not None or args.workers is not None:
        parser.error("--plan, --limit and --workers require start")
    if (args.command == "worker") != bool(args.attempt):
        parser.error("Only the internal worker accepts --attempt")
    study = DataStudy(read_json(CACHE / "dataset-v2-active.json")["run_id"])
    collector = Collection(study)
    try:
        if args.command == "worker":
            collector.work(args.attempt)
            return
        if args.command in {"start", "resume"}:
            print("Checking study limits and frozen plan before launching the background worker.", file=sys.stderr, flush=True)
            result = collector.launch(args.plan, args.limit, args.workers or 1)
        elif args.command == "review-queue":
            result = collector.refresh_reviews()
        elif args.command == "recover-after-reboot":
            result = collector.recover_after_reboot()
        elif args.command == "stop":
            result = collector.stop()
        else:
            result = collector.status()
    except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(1, str(exc) + "\n")
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
