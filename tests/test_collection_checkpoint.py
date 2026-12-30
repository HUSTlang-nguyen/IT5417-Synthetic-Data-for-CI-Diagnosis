from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ci_demo.common import read_json, sha256, write_json
from ci_demo import collection_checkpoint
from ci_demo.collection_checkpoint import pool_summary, sync_live_status


class CheckpointTests(unittest.TestCase):
    def test_busy_ledger_cannot_overwrite_last_complete_checkpoint_or_snapshot(self):
        from types import SimpleNamespace
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _, _ = self.snapshot_fixture(root)
            previous = path.read_bytes()
            snapshot = root / 'data-manifests/dataset-v2-status.json'
            previous_snapshot = snapshot.read_bytes()
            study_manifest = root / 'study.json'
            write_json(study_manifest, {})
            study = SimpleNamespace(manifest=study_manifest, specification=lambda state: {})
            with patch.object(collection_checkpoint, 'ROOT', root), \
                    patch.object(collection_checkpoint, 'CACHE', root / '.cache'), \
                    patch.object(collection_checkpoint, 'pool_summary', return_value=({}, {})), \
                    patch('ci_demo.collection_worker.Collection') as collector:
                collector.return_value.status.return_value = {'ledger_busy': 'held by worker'}
                with self.assertRaisesRegex(RuntimeError, 'previous snapshot retained'):
                    collection_checkpoint.write_checkpoint(study)
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(snapshot.read_bytes(), previous_snapshot)

    def snapshot_fixture(self, root):
        path = root / 'data-manifests/dataset-v2-checkpoint.json'
        counts = {'total': 4, 'aidev': 1, 'swebench': 3, 'limit': 10000}
        value = {'screened': counts, 'pool': {'prototypes': 2, 'gold': 'pending',
                 'training_eligibility': 'pending'}, 'final_selected': 0,
                 'worker': {'live': False}}
        legacy = {'eligibility_screen_count': counts, 'v2_real_selected': 0,
                  'compact_checkpoint': 'data-manifests/dataset-v2-checkpoint.json',
                  'history': [{'name': 'nguyên bản', 'count': 1}],
                  'human_confirmation': 'pending'}
        write_json(path, value)
        write_json(root / 'data-manifests/dataset-v2-status.json', legacy)
        return path, value, legacy

    def test_live_snapshot_preserves_nested_counters_history_and_approvals(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, value, legacy = self.snapshot_fixture(root)
            with patch.object(collection_checkpoint, 'ROOT', root), \
                    patch.object(collection_checkpoint, 'CACHE', root / '.cache'):
                self.assertTrue(sync_live_status(path))
            result = read_json(root / 'data-manifests/dataset-v2-status.json')
            for key, old in legacy.items():
                self.assertEqual(result[key], old)
            self.assertEqual(result['live_collection']['pool'], value['pool'])
            self.assertEqual(result['live_collection']['final_selected'], 0)
            self.assertEqual(result['live_collection']['checkpoint']['sha256'], sha256(path))

    def test_changed_screen_count_cannot_be_reset_by_an_older_checkpoint(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _, legacy = self.snapshot_fixture(root)
            legacy['eligibility_screen_count']['total'] = 5
            status = root / 'data-manifests/dataset-v2-status.json'
            write_json(status, legacy)
            before = status.read_bytes()
            with patch.object(collection_checkpoint, 'ROOT', root), \
                    patch.object(collection_checkpoint, 'CACHE', root / '.cache'):
                self.assertFalse(sync_live_status(path))
            self.assertEqual(status.read_bytes(), before)

    def test_invalid_counter_shape_and_noncanonical_checkpoint_are_rejected(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path, _, legacy = self.snapshot_fixture(root)
            status = root / 'data-manifests/dataset-v2-status.json'
            legacy['eligibility_screen_count'] = 4
            write_json(status, legacy)
            before = status.read_bytes()
            with patch.object(collection_checkpoint, 'ROOT', root), \
                    patch.object(collection_checkpoint, 'CACHE', root / '.cache'):
                with self.assertRaisesRegex(ValueError, 'object schema'):
                    sync_live_status(path)
                with self.assertRaisesRegex(ValueError, 'canonical'):
                    sync_live_status(root / 'other.json')
            self.assertEqual(status.read_bytes(), before)

    def test_counts_do_not_imply_selection_or_training_approval(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            policy = {'targets': {'real': {'train': 3, 'validation': 1, 'test': 1}},
                      'maximum_per_repository': {'real_train': 1, 'validation': 1, 'test': 1},
                      'minimum_real_per_class': {'train': 1, 'validation': 1, 'test': 1},
                      'labels': ['syntax', 'API/type']}
            for sid in ('one', 'two'):
                write_json(root / sid / 'manifest.json', {'role': 'train', 'repo': 'same', 'run_id': sid, 'sample_id': sid})
                write_json(root / sid / 'reference.json', {'cause_type': 'syntax'})
            result, _ = pool_summary(root, policy)
            self.assertEqual(result['prototypes'], 2)
            self.assertEqual(result['repo_cap_upper_bound']['train'], 1)
            self.assertEqual(result['minimum_missing_before_further_curation']['train'], 2)
            self.assertEqual(result['class_shortfalls']['train']['API/type'], 1)
            self.assertEqual(result['training_eligibility'], 'pending')
            self.assertFalse(result['artifact_errors'])

    def test_missing_reference_is_visible_in_snapshot(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_json(root / 'one/manifest.json', {'role': 'train', 'repo': 'same', 'run_id': 'r', 'sample_id': 'one'})
            policy = {'targets': {'real': {'train': 1, 'validation': 1, 'test': 1}},
                      'maximum_per_repository': {'real_train': 1, 'validation': 1, 'test': 1},
                      'minimum_real_per_class': {'train': 1, 'validation': 1, 'test': 1}, 'labels': ['syntax']}
            result, _ = pool_summary(root, policy)
            self.assertEqual(len(result['artifact_errors']), 1)
