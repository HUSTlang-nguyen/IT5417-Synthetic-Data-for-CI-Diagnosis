"""Sequential, resumable real-case reconstruction for the frozen dataset experiment."""
from __future__ import annotations

import argparse
import re
from concurrent.futures import ThreadPoolExecutor
from collections import Counter, defaultdict
from functools import cache
from pathlib import Path
from time import monotonic

from . import multicase
from .batch import BudgetStop, batch_lock
from .common import ROOT, case_config, new_run, now, read_json, sha256, write_json
from .experiment import active_experiment


def runtime_infrastructure_signature(case, result, folder):
    """Conservative control-plane signals, never an application cause label.

    Preserve the saved result. Only matching precollection startup failures or
    original controls skipped in both roles feed the existing group breaker.
    """
    if result.get('status') != 'hypothesis_not_confirmed' or case.get('source_kind') != 'swebench':
        return None
    folder = Path(folder)
    path = folder / 'manifest.json'
    if not path.is_file():
        return None
    raw = read_json(path)
    if raw.get('kind') != 'case_reproduction':
        return None
    modules = []
    for role in ('base', 'head'):
        record = raw.get(role) or {}
        if (record.get('exit_code') in (None, 0) or record.get('timed_out') is not False
                or record.get('junit') or not record.get('stderr')):
            break
        stderr = folder / multicase.safe_relative(record['stderr'])
        if not stderr.is_file() or stderr.stat().st_size > 128 * 1024:
            break
        matches = re.findall(r"^ModuleNotFoundError: No module named ['\"]([A-Za-z_][A-Za-z0-9_.]*)['\"]\s*$",
                             stderr.read_text(encoding='utf-8', errors='replace'), re.MULTILINE)
        if len(matches) != 1:
            break
        modules.append(matches[0])
    if len(modules) == 2 and modules[0] == modules[1]:
        return {'repo': case['repo_url'], 'error': 'Precollection missing module in both roles: ' + modules[0]}
    skipped = {}
    for role in ('base', 'head'):
        skipped[role] = {row.get('source_id') for group in raw.get('source_test_resolution', [])
                         if group.get('role') == role and group.get('set') == 'PASS_TO_PASS'
                         for row in group.get('records', [])
                         if row.get('expected') == 'pass' and row.get('observed') == 'skip' and row.get('source_id')}
    if skipped['base'] & skipped['head']:
        return {'repo': case['repo_url'], 'error': 'Original PASS_TO_PASS controls skipped in both roles; environment diagnosis required'}
    return None


def infrastructure_signature(case, result, folder):
    if result.get('status') != 'environment_error':
        return runtime_infrastructure_signature(case, result, folder)
    error = result.get('error') or 'Unspecified environment error'
    if ' failed: see ' in error:
        stage, evidence = error.split(' failed: see ', 1)
        if evidence == stage + '.stderr.txt' and (folder / (stage + '.json')).is_file():
            command = read_json(folder / (stage + '.json'))
            detail = (folder / evidence).read_text(encoding='utf-8', errors='replace')
            reason = 'long_path' if 'Filename too long' in detail else command.get('exit_code')
            error = f"{stage}: {reason}, timeout={command.get('timed_out')}"
    return {'repo': case['repo_url'], 'error': error}


def plan_lock_path(experiment, path):
    return experiment.folder / ("source-plan-lock.json" if path.name == "dataset-v1-plan.json"
                                else "source-plan-lock-" + path.stem + ".json")


def verify_locked_case(identity, case, hashes):
    if sha256(ROOT / "cases" / identity / "case.json") != hashes["case_sha256"]:
        raise ValueError("Frozen case changed: " + identity)
    for field in ("repair_patch", "test_patch"):
        if sha256(ROOT / case[field]) != hashes[field + "_sha256"]:
            raise ValueError("Frozen patch changed: " + identity)


def freeze_plan(experiment, path):
    destination = plan_lock_path(experiment, path)
    plan = read_json(path)
    identities = [row["case_id"] for row in plan["selected"]]
    from .data_study import DataStudy
    target = 1000 if isinstance(experiment, DataStudy) else 250
    if isinstance(experiment, DataStudy) and read_json(experiment.manifest).get('collection_amendment'):
        spec = experiment.specification()
        if spec.get('targets', {}).get('real'):
            target = sum(spec['targets']['real'].values())
        # Existing source plans retain their bytes and target under their old lock.
        if target == 700 and plan['targets']['real'] == 1000 and destination.exists():
            previous_lock = read_json(destination)
            if previous_lock['plan_sha256'] == sha256(path):
                target = 1000
    if len(identities) != len(set(identities)) or plan["targets"]["real"] != target:
        raise ValueError("Duplicate profile or changed real-data target")
    if isinstance(experiment, DataStudy):
        from .source_roles import validate_plan_sources
        expected_sources = validate_plan_sources(read_json(experiment.manifest), plan)
    if destination.exists():
        locked = read_json(destination)
        if locked["plan_sha256"] != sha256(path):
            raise ValueError("Source plan changed after lock")
    else:
        locked = {"locked_at": now(), "plan_sha256": sha256(path), "cases": {}}
        for row in plan["selected"]:
            identity = row["case_id"]
            case = case_config(identity)
            if row.get('case_sha256') and row['case_sha256'] != sha256(ROOT / 'cases' / identity / 'case.json'):
                raise ValueError('Prepared recipe changed before source lock')
            if (case["experiment_role"] != row["role"] or plan["repo_roles"].get(row["repo"]) != row["role"]
                    or case["repo_url"] != "https://github.com/" + row["repo"]
                    or case["source_case_id"] != row["source_case_id"]):
                raise ValueError("Case identity/repository/role differs from source plan")
            locked["cases"][identity] = {"case_sha256": sha256(ROOT / "cases" / identity / "case.json"),
                "repair_patch_sha256": case["repair_patch_sha256"], "test_patch_sha256": case["test_patch_sha256"]}
        write_json(destination, locked)
    for row in plan["selected"]:
        identity = row["case_id"]
        case = case_config(identity)
        if isinstance(experiment, DataStudy):
            expected = expected_sources[row['source_case_id']]
            if case['base'] != expected['base_commit'] or case['dataset_revision'] != expected['source_revision']:
                raise ValueError('Case commit/revision differs from frozen source cohort')
            if case.get('source_kind') == 'aidev' and case['head'] != expected.get('upstream_head'):
                raise ValueError('AIDev head differs from frozen upstream commit')
        verify_locked_case(identity, case, locked["cases"][identity])
    return plan


def ordered_cases(plan):
    pools = {role: [row for row in plan["selected"] if row["role"] == role]
             for role in ("train", "validation", "test")}
    for index in range(max(map(len, pools.values()), default=0)):
        for role in pools:
            if index < len(pools[role]):
                yield pools[role][index]


def summary(experiment, plan, *, case_for=None):
    case_for = case_for or case_config
    state = read_json(experiment.manifest)
    totals = {role: Counter(selected=sum(r["role"] == role for r in plan["selected"]))
              for role in ("train", "validation", "test")}
    sources = {role: {key: set() for key in ("attempted_source_cases", "strict_reproduced", "seed_pass")}
               for role in totals}
    for operation, record in state.get("operations", {}).items():
        if not operation.startswith("real-"):
            continue
        artifacts = record.get("artifacts", {})
        case = case_for(artifacts.get("case_id", operation.removeprefix("real-")))
        role, identity = case["experiment_role"], case["source_case_id"]
        counts = totals[role]
        counts["attempted"] += 1
        counts[record["status"]] += 1
        result = record.get("result") or {}
        sources[role]["attempted_source_cases"].add(identity)
        for field, flag in (("strict_reproduced", "historical_supported"), ("seed_pass", "head_passed")):
            if result.get(flag):
                sources[role][field].add(identity)
    for role in totals:
        totals[role].update({key: len(values) for key, values in sources[role].items()})
    result = {"updated_at": now(), "plan_sha256": plan.get("_locked_plan_sha256"),
              "by_role": {role: dict(counts) for role, counts in totals.items()},
              "qualification": "Reconstruction counts, not finalized silver labels or training eligibility"}
    write_json(experiment.folder / "real-reproduction-summary.json", result)
    return result


def reproduce(experiment, plan, *, limit=None, profiles=None, should_stop=None, checkpoint=None, workers=1):
    from .data_study import DataStudy, runtime_storage_path
    is_v2 = isinstance(experiment, DataStudy)
    case_for = cache(case_config) if is_v2 else case_config
    if workers not in (1, 2) or (workers == 2 and not is_v2):
        raise ValueError("Only v2 supports the two-worker trial")
    processed = 0
    with batch_lock(experiment.folder / "reproduction-worker.lock"), ThreadPoolExecutor(max_workers=workers) as pool:
        state = read_json(experiment.manifest)
        if is_v2 and state.get('collection_amendment'):
            if workers != 1 or (profiles is not None and len(profiles) > 40):
                raise ValueError('Amended collection requires one worker and batches of at most 40')
            limit = min(limit, 40) if limit is not None else 40
        operations = state.get("operations", {})
        context_root = runtime_storage_path(state, "case-contexts") if is_v2 else None
        context = {"context_root": context_root} if context_root is not None else {}
        uncertain = [name for name, record in operations.items()
                     if name.startswith("real-") and record["status"] == "reserved"]
        if uncertain:
            raise RuntimeError("Uncertain interrupted reconstruction; inspect before any new profile: " + ", ".join(uncertain))
        by_source = defaultdict(list)
        infrastructure_failures = Counter()
        pending = []
        if workers == 2:
            scope = [row for row in plan["selected"] if profiles is None or row["case_id"] in profiles]
            if any(row["role"] != "train" for row in scope) or len({row["source_case_id"] for row in scope}) != len(scope):
                raise ValueError("Parallel trial requires distinct train sources")

        def settled(failure):
            if failure is not None:
                infrastructure_failures[failure] += 1
                if infrastructure_failures[failure] >= 2:
                    raise BudgetStop(f"Repeated infrastructure failure for {failure[0]}: {failure[1]}")

        def drain():
            for task in pending:
                settled(task.result())
            pending.clear()

        if is_v2:
            for name, record in operations.items():
                if name.startswith("real-"):
                    prior_case = case_for(record.get("artifacts", {}).get("case_id", name.removeprefix("real-")))
                    by_source[prior_case["source_case_id"]].append(record)
        for row in ordered_cases(plan):
            if len(pending) == workers:
                drain()
            if (limit is not None and processed >= limit) or (should_stop and should_stop()):
                break
            if profiles is not None and row["case_id"] not in profiles:
                continue
            operation = "real-" + row["case_id"]
            if not is_v2:
                operations = read_json(experiment.manifest).get("operations", {})
            previous = operations.get(operation)
            if previous:
                if previous["status"] == "reserved":
                    raise RuntimeError("Uncertain interrupted operation; inspect artifacts, do not replay: " + operation)
                continue
            # V2 still needs fault curation, deduplication and class/repository quotas.
            if is_v2:
                case = case_for(row["case_id"])
                source_profiles = by_source[case["source_case_id"]]
                if any((record.get("result") or {}).get("historical_supported") for record in source_profiles):
                    if checkpoint:
                        checkpoint(stage="already_reproduced", case_id=row["case_id"])
                    continue
                if len(source_profiles) >= 2:
                    raise BudgetStop('Only one environment correction is allowed per source case')
                if source_profiles:
                    if source_profiles[0]["status"] == "unknown":
                        raise BudgetStop("An interrupted source cannot be retried without a confirmed outcome")
                    reason = case.get('environment_correction')
                    if (case.get('profile_parent_case_id') != source_profiles[0]['artifacts']['case_id']
                            or not isinstance(reason, str) or not reason.strip()):
                        raise ValueError('Environment correction needs its exact parent and recorded reason')
            else:
                counts = summary(experiment, plan)["by_role"][row["role"]]
                if counts.get("strict_reproduced", 0) >= plan["targets"][row["role"]]:
                    continue
                if any((r.get("result") or {}).get("historical_supported") and
                       case_for(r["artifacts"]["case_id"])["source_case_id"] == row["source_case_id"]
                       for name, r in operations.items() if name.startswith("real-")):
                    continue
                case = case_for(row["case_id"])
            if checkpoint:
                checkpoint(stage="admission", case_id=row["case_id"])
            if "_locked_cases" in plan:
                verify_locked_case(row["case_id"], case, plan["_locked_cases"][row["case_id"]])
            if should_stop and should_stop():
                break
            started = monotonic()
            experiment.reserve(operation, "real_reproduction", timeout=1200)
            guard_seconds = monotonic() - started
            folder = new_run("reproduce")
            provenance = {"run_id": folder.name, "case_id": row["case_id"], "role": row["role"],
                          "implementation_sha256": sha256(multicase.__file__)}
            if is_v2:
                from . import data_study, source_roles
                provenance.update(budget_guard_sha256=sha256(data_study.__file__),
                                  source_case_id=case['source_case_id'],
                                  orchestration_sha256=sha256(__file__),
                                  source_role_policy_sha256=sha256(source_roles.__file__))
            experiment.attach(operation, **provenance)
            def execute(row=row, case=case, operation=operation, folder=folder,
                        started=started, admission_seconds=guard_seconds,
                        source_profiles=source_profiles if is_v2 else None):
                guard_seconds = admission_seconds
                guard_stop = None

                def guard(name):
                    nonlocal guard_seconds, guard_stop
                    if checkpoint:
                        checkpoint(stage=name, case_id=row["case_id"], run_id=folder.name)
                    checked_at = monotonic()
                    timeout = 1200 if name == "docker-build" else 300 if name.startswith("historical-") else 180
                    try:
                        if is_v2 and name != 'docker-build' and not name.startswith('historical-'):
                            experiment.check_prepare_step(timeout=timeout)
                        else:
                            experiment.check("real_reproduction", timeout=timeout)
                    except BudgetStop as exc:
                        guard_stop = exc
                        raise
                    finally:
                        guard_seconds += monotonic() - checked_at

                print(row["role"], row["case_id"], folder.name, "started", flush=True)
                try:
                    result = multicase.reproduce_case(case, folder, guard, **context)
                    outcome = {"run_id": folder.name, "role": row["role"],
                        "status": result["status"], "historical_supported": result.get("historical_supported", False),
                        "head_passed": result.get("head_passed", False), "error": result.get("error")}
                    signature = infrastructure_signature(case, result, folder) if is_v2 else None
                    if signature:
                        outcome['infrastructure_failure'] = signature
                    experiment.finish(operation, "finished", result=outcome)
                except Exception as exc:
                    experiment.finish(operation, "failed", result={"run_id": folder.name, "role": row["role"]}, error=str(exc))
                    summary(experiment, plan, case_for=case_for)
                    raise
                if is_v2:
                    record = {"artifacts": {"case_id": row["case_id"]}, "result": outcome, "status": "finished"}
                    operations[operation] = record
                    source_profiles.append(record)
                if checkpoint:
                    checkpoint(stage="case_finished", case_id=row["case_id"], run_id=folder.name,
                               outcome=outcome, duration_seconds=monotonic() - started, guard_seconds=guard_seconds)
                else:
                    summary(experiment, plan, case_for=case_for)
                print(row["case_id"], result["status"], result.get("error", ""), flush=True)
                if guard_stop is not None:
                    raise guard_stop
                if checkpoint and is_v2 and signature:
                    return signature['repo'], signature['error']
                return None
            processed += 1
            if workers == 1:
                settled(execute())
            else:
                pending.append(pool.submit(execute))
        drain()
        return summary(experiment, plan, case_for=case_for)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--limit", type=int, help="Maximum new cases this invocation; completed cases are skipped")
    parser.add_argument("--plan", default="data-manifests/dataset-v1-plan.json", help="Explicit immutable source/profile plan")
    parser.add_argument('--study-v2', action='store_true', help='Use the separate dataset-v2 study and limits')
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.study_v2:
        from .data_study import DataStudy
        from .common import CACHE
        experiment = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    else:
        experiment = active_experiment()
    with batch_lock(experiment.lock, wait_seconds=experiment.metadata_lock_wait_seconds):
        plan = freeze_plan(experiment, ROOT / args.plan)
    plan["_locked_plan_sha256"] = sha256(ROOT / args.plan)
    try:
        print(reproduce(experiment, plan, limit=args.limit), flush=True)
    except BudgetStop as exc:
        write_json(experiment.folder / "budget-stop.json", {"recorded_at": now(), "error": str(exc)})
        print(str(exc), flush=True)


if __name__ == "__main__":
    main()
