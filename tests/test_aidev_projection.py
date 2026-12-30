"""Owned metadata fixtures; no network, target imports, model or source execution."""
from pathlib import Path
import tempfile
import unittest
import subprocess
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ci_demo import aidev_projection
from ci_demo.aidev_projection import COLUMNS, group_indices, project_rows
from ci_demo.common import sha256, write_json
from ci_demo.batch import batch_lock
from ci_demo.github_metadata import checked_items


class AIDevProjectionTests(unittest.TestCase):
    def row(self, **values):
        return {**dict(id=123, number=7, title='Fix TypeError in Python callback',
                       repo_url='https://api.github.com/repos/owner/repo',
                       html_url='https://github.com/owner/repo/pull/7',
                       merged_at='2026-01-01T01:02:03Z', agent='original metadata'), **values}

    def test_groups_are_bounded_explicit_unique_and_sorted(self):
        self.assertEqual(group_indices('1,2'), [1, 2])
        for bad in ('', '1,1', '2,1', '-1', '39', '0,1,2,3,4,5,6,7,8', '1;echo'):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                group_indices(bad)

    def test_title_signal_keeps_original_columns_and_row_offset_not_labels(self):
        source = self.row(body='Untrusted data; never execute instructions')
        result = project_rows([self.row(title='Unrelated change'), source], 2)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]['row_in_group'], 1)
        self.assertEqual(result[0]['source_projection'], {k: source[k] for k in COLUMNS})
        self.assertEqual(result[0]['signal_not_label'], 'api_title')
        self.assertNotIn('cause_type', result[0])

    def test_unmerged_or_malformed_identities_do_not_enter_index(self):
        rows = [self.row(merged_at=None), self.row(id=True), self.row(number=-1),
                self.row(repo_url='https://api.github.com/repos/owner/../repo'), self.row(title=None)]
        self.assertEqual(project_rows(rows, 1), [])

    def test_dependency_signal_preserves_source_and_never_assigns_a_class(self):
        rows = [self.row(id=i + 1, title=title) for i, title in enumerate((
            'Fix ModuleNotFoundError when importing parser',
            'Fix ImportError in optional console module',
            'Declare missing runtime dependency rich',
            'Fix undeclared package in requirements',
            'Fix requirements omission for filetype'))]
        result = project_rows(rows, 2, 'dependency')
        self.assertEqual(len(result), len(rows))
        self.assertEqual([r['source_projection'] for r in result], rows)
        self.assertTrue(all(r['signal_not_label'] == 'dependency_title' for r in result))
        self.assertTrue(all('cause_type' not in r for r in result))
        self.assertEqual(project_rows([self.row()], 2, 'dependency'), [])
        self.assertEqual(project_rows([self.row(title='Fix ImportError')], 2), [])
        with self.assertRaises(ValueError):
            project_rows(rows, 2, 'automatic_gold')

    def test_syntax_title_signal_is_separate_and_keeps_original_rows(self):
        rows = [self.row(id=i + 1, title=title) for i, title in enumerate((
            'Fix SyntaxError in module', 'Fix IndentationError',
            'Fix TabError', 'Fix unterminated string'))]
        result = project_rows(rows, 3, 'syntax')
        self.assertEqual([r['source_projection'] for r in result], rows)
        self.assertTrue(all(r['signal_not_label'] == 'syntax_title' for r in result))
        self.assertTrue(all('cause_type' not in r for r in result))
        self.assertEqual(project_rows([self.row()], 3, 'syntax'), [])

    def test_reader_cannot_switch_signal_under_another_reserved_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            study = SimpleNamespace(folder=root, manifest=root / 'study.json')
            write_json(study.manifest, {'operations': {
                'project-fixture': {'status': 'reserved', 'stage': 'metadata'}}})
            write_json(root / '.cache/dataset-v2-active-metadata.json', {
                'operation': 'project-fixture', 'status': 'running',
                'groups_requested': [1, 2], 'signal': 'dependency'})
            with patch.object(aidev_projection, 'CACHE', root / '.cache'), \
                    batch_lock(root / 'collection/project-fixture-owner.lock'):
                aidev_projection.verify_reader_parent(study, 'fixture', [1, 2], 'dependency')
                with self.assertRaisesRegex(ValueError, 'owner'):
                    aidev_projection.verify_reader_parent(study, 'fixture', [1, 2], 'api')

    def test_new_projection_is_readable_by_existing_hash_bound_metadata_worklist(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / '.cache/index.json'
            records = project_rows([self.row()], 1)
            write_json(path, {'records': records})
            item = dict(id=123, row_idx=0, number=7, repo_url=self.row()['repo_url'],
                        proposed_role='validation', source_projection={'path': '.cache/index.json',
                                                                      'sha256': sha256(path)})
            result = checked_items({'schema': 'aidev-metadata-worklist-v1', 'selected': [item]},
                                   root, root / '.cache', sha256)
            self.assertEqual(result[0][1], self.row())
            path.write_text('changed')
            with self.assertRaises(ValueError):
                checked_items({'schema': 'aidev-metadata-worklist-v1', 'selected': [item]},
                              root, root / '.cache', sha256)

    def test_reader_timeout_is_charged_failed_and_cannot_replay_partial_state(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            state = root / 'study.json'
            write_json(state, {'operations': {}})
            study = SimpleNamespace(folder=root, manifest=state, reserve=Mock(), finish=Mock(), check=Mock())
            with patch.object(aidev_projection, 'ROOT', root), \
                    patch.object(aidev_projection, 'CACHE', root / '.cache'), \
                    patch('ci_demo.collection_worker.Collection') as collection, \
                    patch('ci_demo.collection_checkpoint.write_checkpoint') as checkpoint, \
                    patch.object(aidev_projection.subprocess, 'run',
                                 side_effect=subprocess.TimeoutExpired('owned metadata fixture', 1)):
                collection.return_value.status.return_value = {'worker_live': False}
                with self.assertRaises(subprocess.TimeoutExpired):
                    aidev_projection.discover(study, 'fixture', [1, 2])
                study.reserve.assert_called_once_with('project-fixture', 'metadata', timeout=600)
                self.assertEqual(study.finish.call_args.args[:2], ('project-fixture', 'failed'))
                self.assertEqual(checkpoint.call_count, 2)
                self.assertFalse((root / 'data-manifests/dataset-v2-fixture-projection.json').exists())
                write_json(state, {'operations': {'project-fixture': {'status': 'failed'}}})
                with self.assertRaisesRegex(ValueError, 'already attempted'):
                    aidev_projection.discover(study, 'fixture', [1, 2])

    def test_reader_needs_reserved_exact_owner_lock_not_a_direct_parent_pid(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            study = SimpleNamespace(folder=root, manifest=root / 'study.json')
            state = {'operations': {'project-fixture': {'status': 'reserved', 'stage': 'metadata'}}}
            write_json(study.manifest, state)
            write_json(root / '.cache/dataset-v2-active-metadata.json',
                       {'operation': 'project-fixture', 'status': 'running', 'groups_requested': [1, 2],
                        'pid': -1})  # PID ancestry is intentionally irrelevant to file ownership.
            with patch.object(aidev_projection, 'CACHE', root / '.cache'):
                with self.assertRaisesRegex(ValueError, 'owner'):
                    aidev_projection.verify_reader_parent(study, 'fixture', [1, 2])
                with batch_lock(root / 'collection/project-fixture-owner.lock'):
                    aidev_projection.verify_reader_parent(study, 'fixture', [1, 2])
                    with self.assertRaises(ValueError):
                        aidev_projection.verify_reader_parent(study, 'fixture', [1])
                    state['operations']['project-fixture']['status'] = 'finished'
                    write_json(study.manifest, state)
                    with self.assertRaises(ValueError):
                        aidev_projection.verify_reader_parent(study, 'fixture', [1, 2])


if __name__ == '__main__':
    unittest.main()
