"""Scheduler fixtures never execute source/candidates, Docker, or models."""
from pathlib import Path
from datetime import datetime, timedelta, timezone
import tempfile
import unittest
from unittest.mock import Mock, patch, call

from ci_demo.common import read_json, write_json, sha256
from ci_demo.dataset_experiment import freeze_plan, ordered_cases, reproduce, summary, infrastructure_signature
from ci_demo.experiment import Experiment


class DatasetExperimentTests(unittest.TestCase):
    def test_sequential_worker_stops_before_third_common_precollection_failure(self):
        from ci_demo.batch import BudgetStop
        from ci_demo.data_study import DataStudy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            experiment = Mock(spec=DataStudy)
            experiment.folder = root; experiment.manifest = root/'manifest.json'
            write_json(experiment.manifest, {'operations':{}})
            plan = {'targets':{'real':700},'selected':[
                {'case_id':str(i),'source_case_id':str(i),'repo':'owner/repo','role':'train'} for i in range(3)]}
            def reconstruct(case, folder, guard, **_):
                folder.mkdir()
                raw = {'kind':'case_reproduction','status':'hypothesis_not_confirmed',
                       'historical_supported':False,'head_passed':False}
                for role in ('base','head'):
                    (folder/(role+'.err')).write_text("ModuleNotFoundError: No module named 'missing_runtime'\n")
                    raw[role] = {'exit_code':1,'timed_out':False,'junit':None,'stderr':role+'.err'}
                write_json(folder/'manifest.json',raw)
                return raw
            with patch('ci_demo.dataset_experiment.case_config',side_effect=lambda identity:{
                    'source_case_id':identity,'experiment_role':'train','source_kind':'swebench',
                    'repo_url':'https://github.com/owner/repo'}), \
                    patch('ci_demo.dataset_experiment.new_run',side_effect=[root/'one',root/'two',root/'three']), \
                    patch('ci_demo.dataset_experiment.multicase.reproduce_case',side_effect=reconstruct):
                with self.assertRaisesRegex(BudgetStop,'Repeated infrastructure failure'):
                    reproduce(experiment,plan,workers=1,checkpoint=lambda **_:None)
            self.assertEqual(experiment.reserve.call_count,2)
            self.assertEqual(experiment.finish.call_count,2)
            self.assertFalse((root/'three').exists())

    def test_matching_missing_module_before_collection_is_an_infrastructure_signal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            raw = {'kind':'case_reproduction'}
            for role in ('base','head'):
                (root/(role+'.err')).write_text("Traceback (most recent call last):\nModuleNotFoundError: No module named 'toml'\n")
                raw[role] = {'exit_code':1,'timed_out':False,'junit':None,'stderr':role+'.err'}
            write_json(root/'manifest.json',raw)
            case = {'source_kind':'swebench','repo_url':'https://github.com/owner/repo'}
            result = {'status':'hypothesis_not_confirmed','historical_supported':False}
            signal = infrastructure_signature(case,result,root)
            self.assertEqual(signal['error'],'Precollection missing module in both roles: toml')
            self.assertFalse(result['historical_supported'])
            self.assertEqual(read_json(root/'manifest.json'),raw)
            for changed in ({'junit':'report.xml'}, {'timed_out':True}, {'exit_code':0}):
                altered = {**raw,'head':{**raw['head'],**changed}}
                write_json(root/'manifest.json',altered)
                self.assertIsNone(infrastructure_signature(case,result,root))
            write_json(root/'manifest.json',raw)
            (root/'head.err').write_text("ModuleNotFoundError: No module named 'other'\n")
            self.assertIsNone(infrastructure_signature(case,result,root))
            self.assertIsNone(infrastructure_signature(case,{'status':'hypothesis_supported_locally'},root))

    def test_only_same_original_control_skipped_in_both_roles_groups_the_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            groups = [{'role':role,'set':'PASS_TO_PASS','records':[
                {'source_id':'original-control','expected':'pass','observed':'skip'}]} for role in ('base','head')]
            raw = {'kind':'case_reproduction','source_test_resolution':groups}
            case = {'source_kind':'swebench','repo_url':'https://github.com/owner/repo'}
            result = {'status':'hypothesis_not_confirmed'}
            write_json(root/'manifest.json',raw)
            self.assertIn('controls skipped',infrastructure_signature(case,result,root)['error'])
            for change in ({'observed':'pass'}, {'source_id':'different-control'}, {'expected':'fail'}):
                raw['source_test_resolution'][1]['records'] = [
                    {**groups[0]['records'][0],**change}]
                write_json(root/'manifest.json',raw)
                self.assertIsNone(infrastructure_signature(case,result,root))

    def test_parallel_trial_drains_both_slots_before_repeated_failure_stop(self):
        from threading import Barrier
        from ci_demo.batch import BudgetStop
        from ci_demo.data_study import DataStudy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            experiment = Mock(spec=DataStudy)
            experiment.folder = root
            experiment.manifest = root / "manifest.json"
            write_json(experiment.manifest, {"operations": {}})
            plan = {"selected": [{"case_id": f"case-{i}", "source_case_id": f"source-{i}", "role": "train"}
                                 for i in range(3)]}
            overlap = Barrier(2, timeout=4)

            def reconstruct(case, folder, guard):
                overlap.wait()
                return {"status": "environment_error", "error": "same fixture failure"}

            with patch("ci_demo.dataset_experiment.case_config", side_effect=lambda case_id: {
                    "source_case_id":case_id,"experiment_role":"train","repo_url":"https://github.com/example/repo"}), \
                    patch("ci_demo.dataset_experiment.new_run", side_effect=[root/"first", root/"second"]), \
                    patch("ci_demo.dataset_experiment.multicase.reproduce_case", side_effect=reconstruct):
                with self.assertRaisesRegex(BudgetStop, "Repeated infrastructure failure"):
                    reproduce(experiment, plan, workers=2, checkpoint=lambda **event: None)
            self.assertEqual(experiment.reserve.call_count, 2)
            self.assertEqual(experiment.finish.call_count, 2)

    def test_v2_raw_success_target_does_not_replace_curated_quota(self):
        from ci_demo.data_study import DataStudy
        for cls, expected_calls in [(Experiment, 0), (DataStudy, 1)]:
            with self.subTest(cls=cls), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_json(root / 'manifest.json', {'operations': {}})
                study = Mock(spec=cls)
                study.folder, study.manifest, study.lock = root, root / 'manifest.json', root / 'lock'
                plan = {'selected': [{'case_id': 'fixture', 'source_case_id': 'source', 'role': 'train'}], 'targets': {'train': 1}}
                with patch('ci_demo.dataset_experiment.case_config', return_value={'source_case_id': 'source'}), patch('ci_demo.dataset_experiment.summary', return_value={'by_role': {'train': {'strict_reproduced': 1}}}), patch('ci_demo.dataset_experiment.new_run', return_value=root / 'reproduce'), patch('ci_demo.dataset_experiment.multicase.reproduce_case', return_value={'status': 'software_fixture'}) as execute:
                    reproduce(study, plan)
                self.assertEqual(execute.call_count, expected_calls)
                self.assertEqual(study.reserve.call_count, expected_calls)

    def test_v2_aidev_head_must_match_the_frozen_source_cohort(self):
        from ci_demo.data_study import DataStudy
        for head in ['b'*40,'c'*40]:
            with self.subTest(head=head),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);folder=root/'run';folder.mkdir();write_json(folder/'manifest.json',{})
                for name in ['repair.patch','test.patch']:(root/name).write_bytes(b'inert fixture\n')
                case={'source_kind':'aidev','base':'a'*40,'head':head,'dataset_revision':'revision',
                      'experiment_role':'train','repo_url':'https://github.com/example/repo','source_case_id':'source',
                      'repair_patch':'repair.patch','test_patch':'test.patch',
                      'repair_patch_sha256':sha256(root/'repair.patch'),'test_patch_sha256':sha256(root/'test.patch')}
                write_json(root/'cases/fixture/case.json',case)
                plan={'targets':{'real':1000},'repo_roles':{'example/repo':'train'},
                      'selected':[{'case_id':'fixture','source_case_id':'source','repo':'example/repo','role':'train'}]}
                path=root/'new-plan.json';write_json(path,plan)
                study=Mock(spec=DataStudy);study.folder=folder;study.manifest=folder/'manifest.json'
                expected={'source':{'base_commit':'a'*40,'upstream_head':'b'*40,'source_revision':'revision'}}
                with patch('ci_demo.dataset_experiment.ROOT',root),patch('ci_demo.dataset_experiment.case_config',return_value=case), \
                        patch('ci_demo.source_roles.validate_plan_sources',return_value=expected):
                    if head=='b'*40:freeze_plan(study,path)
                    else:
                        with self.assertRaisesRegex(ValueError,'AIDev head'):freeze_plan(study,path)

    def test_v2_refuses_unexplained_or_third_environment_profile_before_reservation(self):
        from ci_demo.data_study import DataStudy
        from ci_demo.batch import BudgetStop
        for previous_count in [1,2]:
            with self.subTest(previous_count=previous_count),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                operations={f'real-old{i}':{'status':'finished','artifacts':{'case_id':f'old{i}'},
                    'result':{'historical_supported':False}} for i in range(previous_count)}
                write_json(root/'manifest.json',{'operations':operations})
                experiment=Mock(spec=DataStudy);experiment.folder=root;experiment.lock=root/'lock';experiment.manifest=root/'manifest.json'
                plan={'selected':[{'case_id':'new','source_case_id':'same','role':'train'}],'targets':{'train':1}}
                with patch('ci_demo.dataset_experiment.case_config',return_value={'source_case_id':'same'}), \
                     patch('ci_demo.dataset_experiment.summary',return_value={'by_role':{'train':{}}}):
                    with self.assertRaises(BudgetStop if previous_count==2 else ValueError):reproduce(experiment,plan)
                experiment.reserve.assert_not_called()

    def test_v2_full_storage_checks_remain_at_each_build_and_test_boundary(self):
        from ci_demo.data_study import DataStudy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            external = root / "runtime"
            contexts = external / "case-contexts"
            contexts.mkdir(parents=True)
            write_json(root/"manifest.json", {"operations": {}, "runtime_storage_root": str(external),
                                              "artifact_baseline": [{"path": str(external), "bytes": 0}]})
            experiment=Mock(spec=DataStudy)
            experiment.folder=root;experiment.manifest=root/'manifest.json';experiment.lock=root/'lock'
            plan={'selected':[{'case_id':'fixture','role':'train'}],'targets':{'train':1}}
            result={'by_role':{'train':{}}}
            def reconstruct(case,folder,guard,*,context_root):
                self.assertEqual(context_root, contexts)
                for name in ['source-init','base-fetch','gold-repair','docker-build','historical-base','historical-head']:
                    guard(name)
                return {'status':'software_fixture'}
            with patch('ci_demo.dataset_experiment.case_config',return_value={'source_case_id':'source'}), \
                 patch('ci_demo.dataset_experiment.summary',return_value=result), \
                 patch('ci_demo.dataset_experiment.new_run',return_value=root/'reproduce'), \
                 patch('ci_demo.dataset_experiment.multicase.reproduce_case',side_effect=reconstruct):
                reproduce(experiment,plan)
            self.assertEqual(experiment.check.call_args_list,[call('real_reproduction',timeout=1200),
                call('real_reproduction',timeout=300),call('real_reproduction',timeout=300)])
            self.assertEqual(experiment.check_prepare_step.call_args_list,[call(timeout=180)]*3)

    def test_plan_lock_refuses_source_patch_mutation_and_role_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "run"
            folder.mkdir()
            write_json(root / "cases/case/case.json", {"case_id": "case"})
            (root / "repair.patch").write_text("fixture repair")
            (root / "test.patch").write_text("fixture tests")
            case = {"experiment_role": "train", "repo_url": "https://github.com/example/repo", "source_case_id": "source",
                    "repair_patch": "repair.patch", "test_patch": "test.patch", "repair_patch_sha256": sha256(root / "repair.patch"),
                    "test_patch_sha256": sha256(root / "test.patch")}
            plan = {"targets": {"real": 250}, "repo_roles": {"example/repo": "train"},
                    "selected": [{"case_id": "case", "source_case_id": "source", "repo": "example/repo", "role": "train"}]}
            path = root / "dataset-v1-plan.json"
            write_json(path, plan)
            experiment = type("FixtureExperiment", (), {"folder": folder})()
            with patch("ci_demo.dataset_experiment.ROOT", root), patch("ci_demo.dataset_experiment.case_config", return_value=case):
                freeze_plan(experiment, path)
                (root / "test.patch").write_text("changed tests")
                with self.assertRaises(ValueError):
                    freeze_plan(experiment, path)
                plan["repo_roles"]["example/repo"] = "test"
                alternate = root / "other-plan.json"
                write_json(alternate, plan)
                with self.assertRaises(ValueError):
                    freeze_plan(experiment, alternate)

    def test_environment_profiles_preserve_attempt_denominator_but_deduplicate_real_cases(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            state = {"operations": {"real-old": {"status": "finished", "artifacts": {"case_id": "old"},
                         "result": {"historical_supported": False}},
                    "real-corrected": {"status": "finished", "artifacts": {"case_id": "corrected"},
                         "result": {"historical_supported": True, "head_passed": True}}}}
            write_json(folder / "manifest.json", state)
            experiment = type("FixtureExperiment", (), {"folder": folder, "manifest": folder / "manifest.json"})()
            plan = {"selected": [{"case_id": "corrected", "role": "test"}]}
            with patch("ci_demo.dataset_experiment.case_config", return_value={"source_case_id": "same-real", "experiment_role": "test"}):
                result = summary(experiment, plan)["by_role"]["test"]
            self.assertEqual(result["attempted"], 2)
            self.assertEqual(result["attempted_source_cases"], 1)
            self.assertEqual(result["strict_reproduced"], 1)

    @patch('ci_demo.experiment.shutil.disk_usage', return_value=Mock(free=30 * 1024**3))
    def test_roles_are_interleaved_and_resume_never_replays_failure(self, _storage):
        plan = {"selected": [{"case_id": "t1", "role": "train"}, {"case_id": "t2", "role": "train"},
                             {"case_id": "v1", "role": "validation"}, {"case_id": "e1", "role": "test"}],
                "targets": {"train": 2, "validation": 1, "test": 1}}
        self.assertEqual([r["case_id"] for r in ordered_cases(plan)], ["t1", "v1", "e1", "t2"])
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "experiment"
            folder.mkdir()
            write_json(folder / "manifest.json", {"kind": "dataset_sft_experiment", "status": "running",
                "deadline": (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
                "stage_limits_seconds": {"real_reproduction": 4000}, "request_limits": {}})
            def new_run(_):
                destination = root / ("reproduce-" + str(len(list(root.glob("reproduce-*")))))
                destination.mkdir()
                return destination
            with patch("ci_demo.experiment.run_path", return_value=folder), patch("ci_demo.experiment.CACHE", root), \
                 patch("ci_demo.dataset_experiment.new_run", side_effect=new_run), \
                 patch("ci_demo.dataset_experiment.case_config", side_effect=lambda x: {"case_id": x, "source_case_id": x, "experiment_role": next(r["role"] for r in plan["selected"] if r["case_id"] == x)}), \
                 patch("ci_demo.dataset_experiment.sha256", return_value="fixture-hash"), \
                 patch("ci_demo.dataset_experiment.multicase.reproduce_case", return_value={"status": "environment_error", "error": "fixture"}) as run:
                exp = Experiment("run")
                result = reproduce(exp, plan)
                self.assertEqual(run.call_count, 4)
                self.assertEqual(result["by_role"]["train"]["attempted"], 2)
                self.assertEqual(result["by_role"]["train"]["strict_reproduced"], 0)
                reproduce(exp, plan)
                self.assertEqual(run.call_count, 4)
                state = read_json(exp.manifest)
                state["operations"]["real-t1"]["status"] = "reserved"
                write_json(exp.manifest, state)
                with self.assertRaises(RuntimeError):
                    reproduce(exp, plan)
                self.assertEqual(run.call_count, 4)


if __name__ == "__main__":
    unittest.main()
