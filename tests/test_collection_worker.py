from datetime import datetime, timedelta
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from ci_demo.batch import BudgetStop, batch_lock
from ci_demo.collection_worker import Collection, next_windows_boot
from ci_demo.common import command, now, read_json, sha256, write_json
from ci_demo.dataset_experiment import plan_lock_path


class CollectionTests(unittest.TestCase):
    def test_audit_requests_are_not_reviews_and_assessed_records_wait_for_export(self):
        from ci_demo.collection_worker import review_index
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence = root / 'docs/evidence'
            cache = root / '.cache'
            write_json(evidence / 'dataset-v2-machine-review-request.json', {'records': [
                {'source_case_id': 'source', 'run_id': 'reproduce-request', 'role': 'train', 'manifest_sha256': 'a'*64}]})
            write_json(evidence / 'dataset-v2-technical-review.json', {'records': [
                {'run_id': 'reproduce-assessed', 'assessment': {'quality': 'silver', 'disposition': 'include'}},
                {'run_id': 'reproduce-legacy', 'assessment': '.cache/legacy-assessment.json'},
                {'run_id': 'reproduce-excluded', 'disposition': 'exclude_feature_request'}]})
            with patch.multiple('ci_demo.collection_worker', ROOT=root, CACHE=cache):
                reviewed, waiting = review_index()
                self.assertNotIn('reproduce-request', reviewed)
                self.assertIn('reproduce-excluded', reviewed)
                self.assertIn('reproduce-legacy', reviewed)
                self.assertEqual(waiting, ['reproduce-assessed'])
                write_json(cache / 'dataset-v2/records-retrieval-v5/source/manifest.json', {'run_id': 'reproduce-assessed'})
                self.assertFalse(review_index()[1])

    def test_amended_batches_are_capped_and_legacy_parallel_resume_is_refused(self):
        with TemporaryDirectory() as temp:
            root, study, collector = self.fixture(temp)
            state = read_json(study.manifest)
            state['collection_amendment'] = {'fixture': True}
            write_json(study.manifest, state)
            manifest = root / 'data-manifests/bounded.json'
            plan = {'selected': [{'case_id': 'case-' + str(i), 'role': 'train'} for i in range(45)]}
            write_json(manifest, plan)
            write_json(plan_lock_path(study, manifest), {'cases': {}})
            with patch('ci_demo.collection_worker.ROOT', root), patch.object(collector, 'preflight'), \
                    patch('ci_demo.collection_worker.freeze_plan', return_value=plan), \
                    patch('ci_demo.collection_worker.subprocess.Popen', return_value=Mock(pid=1)) as spawn:
                collector.launch(str(manifest))
                attempt = read_json(collector.active)
                self.assertEqual(len(attempt['job']['profiles']), 40)
                attempt['job']['workers'] = 2
                write_json(collector.active, attempt)
                write_json(collector.progress_path(attempt), {'status': 'stopped'})
                with self.assertRaisesRegex(ValueError, 'Legacy job'):
                    collector.launch()
                self.assertEqual(spawn.call_count, 1)

    @unittest.skipUnless(os.name == "nt", "Windows console behavior")
    def test_child_runs_without_console_and_captures_output(self):
        with TemporaryDirectory() as temp:
            result = command([sys.executable, "-c",
                              "import ctypes; assert not ctypes.windll.kernel32.GetConsoleWindow(); print('logged')"],
                             temp, "window")
            self.assertEqual(result["exit_code"], 0, (Path(temp) / result["stderr"]).read_text())
            self.assertEqual((Path(temp) / result["stdout"]).read_text().strip(), "logged")

    def fixture(self, temp):
        root = Path(temp)
        study = Mock()
        study.folder = root / "study"
        study.manifest = study.folder / "manifest.json"
        study.spec_path = root / "spec.json"
        study.lock = root / "metadata.lock"
        study.metadata_lock_wait_seconds = 0
        write_json(study.manifest, {"operations": {}, "execution_enabled": True,
                                    "preledger_charge_seconds": 0, "artifact_baseline": [{"path": str(root)}]})
        write_json(study.spec_path, {"limits": {"execution_seconds": 172800,
                                               "minimum_free_bytes": 40 * 1024**3, "build_seconds": 1200}})
        return root, study, Collection(study)

    def test_disk_blocker_reports_delta_and_starts_nothing(self):
        with TemporaryDirectory() as temp:
            _, study, collector = self.fixture(temp)
            with patch("ci_demo.collection_worker.shutil.disk_usage", return_value=Mock(free=37 * 1024**3)), \
                    patch("ci_demo.collection_worker.subprocess.Popen") as spawn:
                with self.assertRaisesRegex(BudgetStop, r"37.00 GiB free, needs 3.00 GiB"):
                    collector.launch("data-manifests/fake.json", 20)
                self.assertEqual(len(collector.status()["blockers"]), 1)
                self.assertFalse(collector.active.exists())
                study.check.assert_not_called()
                spawn.assert_not_called()

    def test_stop_resume_same_frozen_scope_and_no_second_worker(self):
        with TemporaryDirectory() as temp:
            root, study, collector = self.fixture(temp)
            manifest = root / "data-manifests/frozen.json"
            plan = {"selected": [{"case_id": name, "role": "train"} for name in ("done", "first", "second", "third")]}
            write_json(manifest, plan)
            write_json(plan_lock_path(study, manifest), {"cases": {}})
            state = read_json(study.manifest)
            state["operations"]["real-done"] = {"stage": "real_reproduction", "status": "failed",
                                                "reserved_at": now(), "finished_at": now()}
            write_json(study.manifest, state)
            with patch("ci_demo.collection_worker.ROOT", root), \
                    patch("ci_demo.collection_worker.implementation_hashes", return_value={"runner": "frozen"}), \
                    patch.object(collector, "preflight"), patch("ci_demo.collection_worker.freeze_plan", return_value=plan), \
                    patch("ci_demo.collection_worker.subprocess.Popen", return_value=Mock(pid=5417)) as spawn, \
                    patch("ci_demo.collection_worker.subprocess.run", return_value=Mock(returncode=0, stdout="linux")), \
                    patch("ci_demo.collection_worker.reproduce") as reproduce:
                collector.launch(str(manifest), 2)
                first = read_json(collector.active)
                self.assertEqual(first["job"]["profiles"], ["first", "second"])
                self.assertIn("stdout", spawn.call_args.kwargs)
                with self.assertRaisesRegex(RuntimeError, "already owns"):
                    collector.launch(str(manifest), 2)
                self.assertEqual(collector.stop()["status"], "stop_requested")
                collector.work(first["id"])
                reproduce.assert_not_called()
                self.assertEqual(read_json(collector.progress_path(first))["status"], "stopped")
                collector.launch()
                resumed = read_json(collector.active)
                self.assertNotEqual(resumed["id"], first["id"])
                self.assertEqual(resumed["job"], first["job"])

                def process(_, plan, *, profiles, should_stop, checkpoint):
                    self.assertEqual(profiles, {"first", "second"})
                    with self.assertRaisesRegex(RuntimeError, "already owns"):
                        collector.launch()
                    checkpoint(stage="admission", case_id="first")
                    self.assertEqual(collector.stop()["status"], "stop_requested")
                    self.assertTrue(should_stop())

                reproduce.side_effect = process
                collector.work(resumed["id"])
                self.assertEqual(collector.status()["progress"]["status"], "stopped")
                write_json(manifest, {"changed": True})
                with self.assertRaisesRegex(ValueError, "Frozen plan"):
                    collector.launch()

    def test_only_verified_reboot_settles_orphan_and_preserves_raw_bytes(self):
        with TemporaryDirectory() as temp:
            root, study, collector = self.fixture(temp)
            state = read_json(study.manifest)
            current = datetime.fromisoformat(now())
            reserved = (current - timedelta(minutes=3)).isoformat()
            cutoff = current - timedelta(minutes=2)
            raw = root / "raw"
            write_json(raw / "manifest.json", {"kind": "case_reproduction", "status": "running",
                                               "source": {"case_id": "one"}})
            evidence = raw / "manifest.json"
            os.utime(evidence, (cutoff.timestamp() - 1, cutoff.timestamp() - 1))
            digest = sha256(evidence)
            state["operations"]["real-one"] = {"stage": "real_reproduction", "status": "reserved",
                                               "reserved_at": reserved, "artifacts": {"run_id": "raw"}}
            write_json(study.manifest, state)
            with batch_lock(collector.owner):
                with self.assertRaisesRegex(RuntimeError, "still owns"):
                    collector.recover_after_reboot()
            with patch("ci_demo.collection_worker.run_path", return_value=raw), \
                    patch("ci_demo.collection_worker.next_windows_boot", side_effect=ValueError("missing event")):
                with self.assertRaisesRegex(ValueError, "missing event"):
                    collector.recover_after_reboot()
                self.assertEqual(read_json(study.manifest), state)
            with patch("ci_demo.collection_worker.run_path", return_value=raw), \
                    patch("ci_demo.collection_worker.next_windows_boot", return_value=(cutoff, {"event_record_id": "42"})):
                self.assertEqual(collector.recover_after_reboot()["status"], "recovered_as_unknown")
                self.assertEqual(collector.recover_after_reboot()["status"], "no_interrupted_reproduction")
            row = read_json(study.manifest)["operations"]["real-one"]
            self.assertEqual(row["status"], "unknown")
            self.assertEqual(row["finished_at"], cutoff.isoformat())
            self.assertEqual(row["recovery"]["raw_artifact_sha256"]["manifest.json"], digest)
            self.assertEqual(sha256(evidence), digest)

    def test_windows_event_rounds_conservative_cutoff(self):
        xml = """<Event xmlns="http://schemas.microsoft.com/win/2004/08/events/event">
          <System><Provider Name="Microsoft-Windows-Kernel-General"/><EventID>12</EventID>
          <TimeCreated SystemTime="2026-11-24T07:49:33.8701325Z"/><EventRecordID>55125</EventRecordID>
          </System></Event>"""
        with patch("ci_demo.collection_worker.subprocess.run", return_value=Mock(stdout=xml)), \
                patch("ci_demo.collection_worker.now", return_value="2026-11-28T01:45:00+07:00"):
            cutoff, event = next_windows_boot("2026-11-24T14:48:04+07:00")
        self.assertEqual(cutoff.isoformat(), "2026-11-24T07:49:34+00:00")
        self.assertEqual(event["event_record_id"], "55125")
