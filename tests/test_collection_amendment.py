from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ci_demo.common import read_json, write_json, sha256
from ci_demo.data_study import DataStudy, elapsed
from ci_demo.dataset_experiment import freeze_plan, plan_lock_path
from ci_demo.batch import BudgetStop


class AmendmentTests(unittest.TestCase):
    def test_read_only_metadata_subcommands_require_admission_and_preserve_resource_gates(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            with patch('ci_demo.data_study.ROOT', root), patch('ci_demo.data_study.CACHE', root / '.cache'):
                study = DataStudy('fixture')
                with self.assertRaisesRegex(ValueError, 'admitted'):
                    study.check_metadata_step('probe')
                study.reserve('probe', 'metadata', timeout=120)
                with patch('ci_demo.data_study.tree_bytes', side_effect=AssertionError('Read-only subcommand must not rescan')):
                    self.assertGreater(study.check_metadata_step('probe', timeout=1), 0)
                    with patch('ci_demo.data_study.shutil.disk_usage') as storage:
                        storage.return_value.free = -1
                        with self.assertRaises(BudgetStop):
                            study.check_metadata_step('probe', timeout=1)
                with self.assertRaisesRegex(BudgetStop, 'timeout'):
                    study.check_metadata_step('probe', timeout=121)
                (root / 'artifacts/large').write_bytes(b'x' * 10001)
                with self.assertRaises(BudgetStop):
                    study.check('metadata')

    def test_explicit_migration_is_idempotent_and_keeps_ledger_bytes(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            state, base, _ = self.fixture(root)
            state.pop('collection_amendment')
            state.update(execution_limit_seconds=172800, request_limits={'generator_7b': 3000, 'diagnoser_3b': 0})
            ledger = root / 'runs/fixture/manifest.json'
            write_json(ledger, state)
            old = ledger.read_bytes()
            old_spec = base.read_bytes()
            with patch('ci_demo.data_study.ROOT', root), patch('ci_demo.data_study.CACHE', root / '.cache'):
                study = DataStudy('fixture')
                result = study.adopt_amendment('data-manifests/real700.json')
                self.assertEqual(Path(result['history']).read_bytes(), old)
                first = ledger.read_bytes()
                self.assertEqual(study.adopt_amendment('data-manifests/real700.json')['status'], 'already_applied')
                self.assertEqual(first, ledger.read_bytes())
                self.assertEqual(base.read_bytes(), old_spec)
                self.assertEqual(read_json(ledger)['operations'], state['operations'])

    def fixture(self, root):
        base = root / 'data-manifests/dataset-v2.json'
        write_json(base, {'targets': {'real': {'train': 700, 'validation': 150, 'test': 150}},
                         'maximum_per_repository': {'real_train': 140, 'validation': 60, 'test': 60},
                         'limits': {'execution_seconds': 172800, 'new_generator_requests': 3000,
                                    'minimum_free_bytes': 0, 'maximum_artifact_growth_bytes': 10000,
                                    'new_source_cases': 2000}})
        amendment = root / 'data-manifests/real700.json'
        write_json(amendment, {'schema': 'real-700-amendment-v1', 'study_run_id': 'fixture',
            'parent_specification_sha256': sha256(base),
            'real_targets': {'train': 490, 'validation': 105, 'test': 105},
            'maximum_per_repository': {'real_train': 147, 'validation': 42, 'test': 42},
            'execution_seconds': 259200, 'screened_source_identities': 10000,
            'new_source_cases': 2000, 'real_only': True})
        state = {'kind': 'dataset_collection_v2', 'status': 'running', 'specification_sha256': sha256(base),
            'execution_limit_seconds': 259200, 'preledger_charge_seconds': 300,
            'request_limits': {'generator_7b': 0, 'diagnoser_3b': 0}, 'execution_enabled': True,
            'artifact_baseline': [{'path': str(root / 'artifacts'), 'bytes': 0}],
            'collection_amendment': {'path': 'data-manifests/real700.json', 'sha256': sha256(amendment)},
            'operations': {'old': {'stage': 'metadata', 'status': 'finished',
                'reserved_at': '2026-01-01T00:00:00+00:00', 'finished_at': '2026-01-01T00:01:00+00:00'}}}
        (root / 'artifacts').mkdir()
        write_json(root / 'runs/fixture/manifest.json', state)
        return state, base, amendment

    def test_carry_over_caps_real_only_and_hash_binding(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            state, base, amendment = self.fixture(root)
            original = base.read_bytes()
            with patch('ci_demo.data_study.ROOT', root), patch('ci_demo.data_study.CACHE', root / '.cache'):
                study = DataStudy('fixture')
                self.assertEqual(sum(study.specification()['targets']['real'].values()), 700)
                self.assertEqual(study.check('audit'), 259200 - 360)
                self.assertEqual(elapsed(read_json(study.manifest), datetime.now().astimezone()), 360)
                for stage, role in [('synthetic', None), ('audit', 'generator_7b'), ('metadata', 'diagnoser_3b')]:
                    with self.assertRaisesRegex(ValueError, 'only real data'):
                        study.reserve('forbidden', stage, request_role=role)
                study.reserve('new-metadata', 'metadata', timeout=1)
                study.finish('new-metadata', 'finished')
                self.assertEqual(base.read_bytes(), original)
                state = read_json(study.manifest)
                self.assertEqual(state['operations']['old']['finished_at'], '2026-01-01T00:01:00+00:00')
                amendment.write_text('{}')
                with self.assertRaisesRegex(ValueError, 'amendment changed'):
                    study.check('audit')

    def test_wrong_lineage_or_policy_fails_even_with_updated_binding(self):
        for change in ({'study_run_id': 'other'}, {'execution_seconds': 999999}, {'real_only': False}):
            with self.subTest(change=change), TemporaryDirectory() as tmp:
                root = Path(tmp)
                state, _, path = self.fixture(root)
                value = read_json(path)
                value.update(change)
                write_json(path, value)
                state['collection_amendment']['sha256'] = sha256(path)
                write_json(root / 'runs/fixture/manifest.json', state)
                with patch('ci_demo.data_study.ROOT', root), patch('ci_demo.data_study.CACHE', root / '.cache'):
                    with self.assertRaisesRegex(ValueError, 'approved real-700'):
                        DataStudy('fixture').check('audit')

    def test_legacy_plan_requires_existing_unchanged_lock(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            with patch('ci_demo.data_study.ROOT', root), patch('ci_demo.data_study.CACHE', root / '.cache'), \
                    patch('ci_demo.dataset_experiment.ROOT', root), \
                    patch('ci_demo.source_roles.validate_plan_sources', return_value={}):
                study = DataStudy('fixture')
                plan = root / 'data-manifests/old.json'
                write_json(plan, {'targets': {'real': 1000}, 'selected': []})
                with self.assertRaisesRegex(ValueError, 'changed real-data target'):
                    freeze_plan(study, plan)
                write_json(plan_lock_path(study, plan), {'plan_sha256': sha256(plan), 'cases': {}})
                self.assertEqual(freeze_plan(study, plan)['targets']['real'], 1000)
                write_json(root / 'data-manifests/new.json', {'targets': {'real': 700}, 'selected': []})
                self.assertEqual(freeze_plan(study, root / 'data-manifests/new.json')['targets']['real'], 700)
                write_json(plan, {'targets': {'real': 1000}, 'selected': [], 'changed': True})
                with self.assertRaises(ValueError):
                    freeze_plan(study, plan)
