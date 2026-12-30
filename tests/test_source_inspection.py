"""Owned Git fixtures only; these checks are run in the offline software container."""
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import subprocess
import unittest
from unittest.mock import patch

from ci_demo import source_inspection as module
from ci_demo.common import read_json, write_json, sha256


class SourceInspectionTests(unittest.TestCase):
    def fixture(self, root):
        origin = root / 'origin'; origin.mkdir()
        original_run = subprocess.run

        def git(*args):
            return original_run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                                 '-C', str(origin), *args], capture_output=True, check=True).stdout.decode().strip()

        git('init', '-q')
        (origin / 'LICENSE').write_text('MIT License\nPermission is hereby granted, free of charge.\n')
        (origin / 'subject.py').write_text('raise RuntimeError("source must never be imported")\n')
        (origin / 'tests').mkdir()
        (origin / 'tests/test_subject.py').write_text('raise RuntimeError("tests must never be executed here")\n')
        git('add', '.'); git('commit', '-qm', 'base')
        base = git('rev-parse', 'HEAD')
        (origin / 'subject.py').write_text('raise RuntimeError("source must never be imported")\n# original repair\n')
        (origin / 'tests/test_subject.py').write_text('raise RuntimeError("tests must never be executed here")\n# original test\n')
        git('commit', '-qam', 'head')
        head = git('rev-parse', 'HEAD')
        folder = root / '.cache/screen/42'; folder.mkdir(parents=True)
        source = {'id': 42, 'number': 7, 'repo_url': 'https://api.github.com/repos/a/b', 'merged_at': 'merged'}
        write_json(folder / 'source-record.json', source)
        projection = root / '.cache/projection.json'
        write_json(projection, {'records': [{'source_projection': source}]})
        work = root / 'data-manifests/worklist.json'
        write_json(work, {'schema': 'aidev-metadata-worklist-v1',
                         'source_revision': 'b8dc67df93e7c11f6f20c84129db7232eb1ec253',
                         'selected': [{'id': 42, 'number': 7, 'repo_url': source['repo_url'], 'row_idx': 0,
                                       'proposed_role': 'validation', 'source_projection': {
                                           'path': '.cache/projection.json', 'sha256': sha256(projection)}}]})
        row = {'dataset_id': 42, 'pr': 7, 'repo': 'a/b', 'base': base, 'head': head,
               'proposed_role': 'validation', 'source_record_sha256': sha256(folder / 'source-record.json'),
               'decision': 'candidate_requires_causal_harness_and_pinned_license_review', 'artifacts': {}}
        values = {'repo': {'full_name': 'a/b', 'fork': False, 'private': False},
                  'pr': {'number': 7, 'merged_at': 'merged', 'changed_files': 2,
                         'base': {'sha': base, 'repo': {'full_name': 'a/b'}},
                         'head': {'sha': head, 'repo': {'full_name': 'a/b'}}},
                  'files': [{'filename': f, 'status': 'modified', 'sha': git('rev-parse', head + ':' + f)}
                            for f in ('subject.py', 'tests/test_subject.py')]}
        for key, value in values.items():
            write_json(folder / (key + '.json'), value)
            row['artifacts'][key] = {'path': (folder / (key + '.json')).relative_to(root).as_posix(),
                                     'sha256': sha256(folder / (key + '.json'))}
        results = root / 'data-manifests/results.json'

        def save():
            write_json(results, {'results': [row], 'worklist': 'data-manifests/worklist.json',
                                 'worklist_sha256': sha256(work)})
        save()
        manifest = root / 'study/manifest.json'
        write_json(manifest, {'operations': {}})
        runtime = root / 'runtime'; runtime.mkdir()
        calls, guards = [], []

        def transport(args, **kwargs):
            calls.append(list(args))
            args = list(args)
            if 'fetch' in args:
                args[args.index('https://github.com/a/b.git')] = str(origin)
            return original_run(args, **kwargs)

        def reserve(op, stage, **kwargs):
            state = read_json(manifest)
            state['operations'][op] = {'status': 'reserved', 'stage': stage, **kwargs}
            write_json(manifest, state)

        def finish(op, status, **kwargs):
            state = read_json(manifest)
            state['operations'][op].update(status=status, **kwargs)
            write_json(manifest, state)

        study = SimpleNamespace(folder=manifest.parent, manifest=manifest, reserve=reserve, finish=finish,
                                check=lambda *a, **k: guards.append(('full', a, k)),
                                check_metadata_step=lambda *a, **k: guards.append(('step', a, k)))
        return SimpleNamespace(root=root, row=row, save=save, folder=folder, values=values, study=study,
                               results=results, runtime=runtime, transport=transport, calls=calls, guards=guards)

    def patches(self, stack, f):
        stack.enter_context(patch.object(module, 'ROOT', f.root))
        stack.enter_context(patch.object(module, 'CACHE', f.root / '.cache'))
        stack.enter_context(patch.object(module, 'allowed_sources', return_value=({}, {})))
        stack.enter_context(patch.object(module, 'runtime_storage_path', return_value=f.runtime))
        stack.enter_context(patch('ci_demo.collection_worker.Collection', return_value=SimpleNamespace(
            status=lambda: {'worker_live': False})))
        stack.enter_context(patch('ci_demo.collection_checkpoint.write_checkpoint'))
        stack.enter_context(patch.object(module.subprocess, 'run', side_effect=f.transport))

    def rewrite(self, f, key, value):
        file = f.folder / (key + '.json')
        write_json(file, value)
        f.row['artifacts'][key]['sha256'] = sha256(file)
        f.save()

    def test_real_git_metadata_only_retained_hashes_no_case_or_source_execution(self):
        with TemporaryDirectory() as tmp, ExitStack() as stack:
            f = self.fixture(Path(tmp)); self.patches(stack, f)
            result = module.inspect(f.study, 'data-manifests/results.json', 42)
            self.assertEqual(result['role'], 'validation')
            self.assertEqual(result['python_tests'], ['tests/test_subject.py'])
            self.assertEqual(result['pinned_license']['family'], 'MIT')
            self.assertEqual(result['source_executions'], 0)
            self.assertFalse((f.root / 'cases').exists())
            self.assertTrue(all(c[0] == 'git' for c in f.calls))
            self.assertTrue(any(g[0] == 'full' for g in f.guards))
            for tree in result['trees'].values():
                self.assertEqual(sha256(f.root / tree['path']), tree['sha256'])
            count = len(f.calls)
            self.assertEqual(module.inspect(f.study, 'data-manifests/results.json', 42), result)
            self.assertEqual(len(f.calls), count, 'Completed inspection cannot download twice')

    def test_original_unversioned_worklist_keeps_identity_and_hash_guards(self):
        for change in ('none', 'unknown_schema', 'revision', 'number', 'projection', 'role'):
            with self.subTest(change=change), TemporaryDirectory() as tmp, ExitStack() as stack:
                f = self.fixture(Path(tmp)); self.patches(stack, f)
                work = f.root / 'data-manifests/worklist.json'
                data = read_json(work); data.pop('schema')
                if change == 'unknown_schema':
                    data['schema'] = 'unrecognized-format'
                elif change == 'revision':
                    data['source_revision'] = 'not-the-original-revision'
                elif change == 'number':
                    data['selected'][0]['number'] = 999
                elif change == 'projection':
                    data['selected'][0]['source_projection']['sha256'] = '0' * 64
                elif change == 'role':
                    f.row['proposed_role'] = 'test'
                write_json(work, data); f.save()
                before = sha256(work)
                if change == 'none':
                    row, _ = module.checked_record('data-manifests/results.json', 42)
                    self.assertEqual(row['dataset_id'], 42)
                    self.assertNotIn('schema', read_json(work))
                else:
                    with self.assertRaises(ValueError):
                        module.checked_record('data-manifests/results.json', 42)
                self.assertEqual(sha256(work), before)
                self.assertEqual(f.calls, [], 'Metadata validation must not fetch or execute source')

    def test_original_hash_and_prospective_role_must_match(self):
        for change in ('hash', 'role', 'worklist'):
            with self.subTest(change=change), TemporaryDirectory() as tmp, ExitStack() as stack:
                f = self.fixture(Path(tmp)); self.patches(stack, f)
                if change == 'hash':
                    (f.folder / 'files.json').write_text('[]')
                elif change == 'role':
                    f.row['proposed_role'] = 'test'; f.save()
                else:
                    (f.root / 'data-manifests/worklist.json').write_text('{}')
                with self.assertRaises(ValueError):
                    module.checked_record('data-manifests/results.json', 42)

    def test_fork_commit_and_merge_cannot_be_substituted(self):
        for key in ('fork', 'commit', 'merge'):
            with self.subTest(key=key), TemporaryDirectory() as tmp, ExitStack() as stack:
                f = self.fixture(Path(tmp)); self.patches(stack, f)
                if key == 'fork':
                    f.values['repo']['fork'] = True; self.rewrite(f, 'repo', f.values['repo'])
                else:
                    if key == 'commit':
                        f.values['pr']['head']['sha'] = 'a' * 40
                    else:
                        f.values['pr']['merged_at'] = 'different'
                    self.rewrite(f, 'pr', f.values['pr'])
                with self.assertRaises(ValueError):
                    module.checked_record('data-manifests/results.json', 42)

    def test_failed_inspection_retains_state_and_never_retries(self):
        with TemporaryDirectory() as tmp, ExitStack() as stack:
            f = self.fixture(Path(tmp)); self.patches(stack, f)
            f.values['files'][0]['sha'] = 'a' * 40
            self.rewrite(f, 'files', f.values['files'])
            with self.assertRaisesRegex(ValueError, 'head blob'):
                module.inspect(f.study, 'data-manifests/results.json', 42)
            state = read_json(f.study.manifest)
            self.assertEqual(state['operations']['inspect-aidev-42']['status'], 'failed')
            self.assertTrue((f.root / '.cache/dataset-v2-source-inspections/aidev-42/head-tree.json').exists())
            calls = len(f.calls)
            with self.assertRaisesRegex(ValueError, 'already attempted'):
                module.inspect(f.study, 'data-manifests/results.json', 42)
            self.assertEqual(calls, len(f.calls))

    def test_existing_disposition_or_conflicting_repo_role_refused_before_reserve(self):
        for allowed in (({}, {'aidev-42': {}}), ({'a/b': 'test'}, {})):
            with self.subTest(allowed=allowed), TemporaryDirectory() as tmp, ExitStack() as stack:
                f = self.fixture(Path(tmp)); self.patches(stack, f)
                stack.enter_context(patch.object(module, 'allowed_sources', return_value=allowed))
                with self.assertRaisesRegex(ValueError, 'authoritative'):
                    module.inspect(f.study, 'data-manifests/results.json', 42)
                self.assertEqual(read_json(f.study.manifest)['operations'], {})

    def test_tree_rejects_escaping_and_ambiguous_paths(self):
        blob = b'a' * 40
        for raw in (b'100644 blob ' + blob + b'\t../escape.py\0',
                    (b'100644 blob ' + blob + b'\ta.py\0') * 2):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                module.tree_inventory(raw)

    def test_retained_source_and_infrastructure_holds_prevent_new_fetch(self):
        for kind in ('intake', 'fixed', 'repository'):
            with self.subTest(kind=kind), TemporaryDirectory() as tmp, ExitStack() as stack:
                f = self.fixture(Path(tmp)); self.patches(stack, f)
                if kind == 'fixed':
                    path = f.root / 'data-manifests/dataset-v2-compilation-holds.json'
                else:
                    path = f.study.folder / 'collection' / ('intake-holds.json' if kind == 'intake' else 'infrastructure-holds.json')
                write_json(path, {'repos': {'https://github.com/a/b': {}}} if kind == 'repository'
                           else {'sources': {'aidev-42': {'reason': 'retained original hold'}}})
                with self.assertRaisesRegex(ValueError, 'hold'):
                    module.inspect(f.study, 'data-manifests/results.json', 42)
                self.assertEqual(f.calls, [])
                self.assertEqual(read_json(f.study.manifest)['operations'], {})

    def test_active_guard_and_boolean_identity_refused(self):
        with TemporaryDirectory() as tmp, ExitStack() as stack:
            f = self.fixture(Path(tmp)); self.patches(stack, f)
            with self.assertRaises(ValueError):
                module.checked_record('data-manifests/results.json', True)
            state = read_json(f.study.manifest)
            state['operations']['other'] = {'stage': 'audit', 'status': 'reserved'}
            write_json(f.study.manifest, state)
            with self.assertRaisesRegex(ValueError, 'guarded'):
                module.inspect(f.study, 'data-manifests/results.json', 42)
