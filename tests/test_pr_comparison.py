"""Owned divergent Git fixtures only; execute this suite in the software Docker runner."""
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ci_demo import compilation, compilation_intake, multicase, pr_comparison, source_roles, upstream_tests
from ci_demo.common import read_json, sha256, write_json
from tests import test_compilation_intake as legacy


class OriginalComparisonTests(unittest.TestCase):
    @contextmanager
    def fixture(self):
        with TemporaryDirectory() as temporary, ExitStack() as stack:
            root = Path(temporary)
            original = root / 'owned'; original.mkdir()
            real_run = subprocess.run

            def git(*args):
                return real_run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                                 '-C', str(original), *args], check=True, capture_output=True).stdout.decode().strip()

            git('init', '-q')
            (original / 'LICENSE').write_text('MIT License\nPermission is hereby granted, free of charge.\n')
            (original / 'app.py').write_text('def owned():\n    return (1))\n')
            git('add', '.'); git('commit', '-qm', 'owned original')
            merge = git('rev-parse', 'HEAD')
            (original / 'app.py').write_text('def owned():\n    return (1)\n')
            git('commit', '-qam', 'owned fix')
            head = git('rev-parse', 'HEAD')
            blob = git('rev-parse', 'HEAD:app.py')
            git('checkout', '-qb', 'target', merge)
            (original / 'unrelated.md').write_text('Target branch advanced independently\n')
            git('add', '.'); git('commit', '-qm', 'owned target advance')
            base = git('rev-parse', 'HEAD')
            item, folder = legacy.IntakeTests().fixture(root)
            item.update(base=base, head=head, proposed_role='train', license_spdx_hint='MIT')
            values = {'pr': read_json(folder/'pr.json'), 'repo': read_json(folder/'repo.json'),
                      'files': [{'filename': 'app.py', 'status': 'modified', 'sha': blob}]}
            values['pr']['base'].update(sha=base, repo={'full_name': 'a/b', 'fork': False})
            values['pr']['head']['sha'] = head
            values['repo']['size'] = 1
            for name, value in values.items():
                write_json(folder/(name+'.json'), value)
                item['artifacts'][name]['sha256'] = sha256(folder/(name+'.json'))
            screen = root/'data-manifests/screen.json'; write_json(screen, {'results': [item]})
            response = {'url': 'https://api.github.com/repos/a/b/compare/'+base+'...'+head,
                        'base_commit': {'sha': base}, 'merge_base_commit': {'sha': merge},
                        'status': 'diverged', 'ahead_by': 1, 'behind_by': 1, 'total_commits': 1,
                        'commits': [{'sha': head, 'parents': [{'sha': merge}]}], 'files': values['files']}
            remote = root/'.cache/comparison.json'; write_json(remote, response)
            binding = {'source_case_id': 'aidev-1', 'repo': 'a/b', 'original_api_base': base, 'head': head,
                       'original_screen_pr_sha256': item['artifacts']['pr']['sha256'],
                       'response': {'path': '.cache/comparison.json', 'sha256': sha256(remote)}}
            spec = root/'data-manifests/comparison.json'
            write_json(spec, {'schema': pr_comparison.POLICY, 'records': [binding]})
            cohort = root/'data-manifests/cohort.json'
            write_json(cohort, {'repo_roles': {}, 'selected': [], 'source_revision': 'fixture'})
            manifest = root/'study/manifest.json'
            write_json(manifest, {'operations': {}, 'source_role_lock': {
                'path': 'data-manifests/cohort.json', 'sha256': sha256(cohort)}})
            hold = {'reason': 'Exact Git diff differs from screened one-file patch', 'operation': 'prepare-original'}
            hold_path = manifest.parent/'collection/intake-holds.json'
            write_json(hold_path, {'sources': {'aidev-1': hold}})

            def reserve(operation, stage, **kwargs):
                state = read_json(manifest)
                state['operations'][operation] = {'stage': stage, 'status': 'reserved'}
                write_json(manifest, state)

            study = SimpleNamespace(manifest=manifest, folder=manifest.parent, lock=root/'study.lock',
                metadata_lock_wait_seconds=1, reserve=reserve, check_metadata_step=lambda *a, **k: None,
                check=lambda *a, **k: None, finish=lambda *a, **k: None,
                specification=lambda *a: {'targets': {'real': {'train': 490, 'validation': 105, 'test': 105}}})
            runtime = root/'runtime'; runtime.mkdir()

            def local_transport(args, **kwargs):
                args = list(args)
                if args[0] == 'git' and 'fetch' in args:
                    args[args.index('https://github.com/a/b.git')] = str(original)
                return real_run(args, **kwargs)

            for module in (compilation_intake, source_roles, upstream_tests, multicase, pr_comparison):
                stack.enter_context(patch.object(module, 'ROOT', root))
            for module in (compilation_intake, upstream_tests, multicase):
                stack.enter_context(patch.object(module, 'CACHE', root/'.cache'))
            stack.enter_context(patch.object(compilation_intake, 'runtime_storage_path', return_value=runtime))
            stack.enter_context(patch.object(compilation_intake, 'freeze_plan'))
            stack.enter_context(patch.object(compilation_intake.subprocess, 'run', side_effect=local_transport))
            yield SimpleNamespace(**locals())

    def prepare(self, fixture, name='owned-comparison'):
        return compilation_intake.prepare(fixture.study, 'data-manifests/screen.json', name, 1,
                                         comparison_spec='data-manifests/comparison.json')

    def test_first_source_uses_proven_original_parent_and_preserves_api_base_and_old_hold(self):
        with self.fixture() as f:
            originals = {p: sha256(p) for p in f.folder.glob('*.json')}
            hold_hash = sha256(f.hold_path)
            result = self.prepare(f)
            self.assertEqual(result['prepared'], 1, result)
            case = read_json(f.root/'cases/aidev-1-ds2-owned-comparison/case.json')
            self.assertEqual((case['base'], case['original_api_base'], case['head']), (f.merge, f.base, f.head))
            proof = compilation.provenance(case)
            self.assertEqual(proof['source_base_resolution']['git_graph']['merge_bases'], [f.merge])
            self.assertEqual(read_json(f.root/proof['pr_metadata'])['base']['sha'], f.base)
            self.assertEqual({p: sha256(p) for p in originals}, originals)
            self.assertEqual(sha256(f.hold_path), hold_hash)
            selected = read_json(f.root/result['plan'])['selected'][0]
            self.assertEqual(selected['base_commit'], f.merge)
            self.assertEqual(source_roles.allowed_sources(read_json(f.manifest))[1]['aidev-1']['base_commit'], f.merge)
            self.assertEqual(upstream_tests.references(case), ([compilation.TARGET], [], compilation.POLICY))
            # Legacy direct-diff provenance still rejects the mismatching API base.
            changed = dict(case); del changed['source_base_policy']
            with self.assertRaisesRegex(ValueError, 'provenance mismatch'):
                compilation.provenance(changed)
            f.remote.write_text('{}')
            with self.assertRaises(ValueError):
                compilation.provenance(case)

    def test_default_intake_does_not_silently_resolve_a_mismatch(self):
        with self.fixture() as f:
            f.hold_path.unlink()
            result = compilation_intake.prepare(f.study, 'data-manifests/screen.json', 'owned-default', 1)
            self.assertEqual(result['prepared'], 0)
            self.assertIn('Exact Git diff differs', result['outcomes'][0]['reason'])

    def test_rejects_known_profile_unknown_and_unrelated_holds_before_fetch(self):
        for condition in ('profile', 'unknown', 'global', 'known', 'other_hold'):
            with self.subTest(condition=condition), self.fixture() as f:
                state = read_json(f.manifest)
                if condition in {'profile', 'unknown'}:
                    state['operations']['real-aidev-1-ds2-old'] = {'stage': 'real_reproduction',
                        'status': 'unknown' if condition == 'unknown' else 'finished', 'artifacts': {}}
                elif condition == 'global':
                    write_json(f.root/'runs/reproduce-20000101T000000Z/manifest.json',
                               {'source': {'source_kind': 'aidev', 'record_id': 1}})
                elif condition == 'known':
                    write_json(f.cohort, {'repo_roles': {'a/b': 'train'}, 'source_revision': 'fixture',
                        'selected': [{'source_case_id': 'aidev-1', 'repo': 'a/b', 'role': 'train', 'base_commit': f.base}]})
                    state['source_role_lock']['sha256'] = sha256(f.cohort)
                else:
                    write_json(f.hold_path, {'sources': {'aidev-1': {'reason': 'Pinned root license missing'}}})
                write_json(f.manifest, state)
                result = self.prepare(f)
                self.assertEqual(result['prepared'], 0, result)
                self.assertEqual(result['outcomes'][0]['status'], 'not_admitted')
                self.assertEqual(list(f.runtime.iterdir()), [])

    def test_api_proof_requires_original_identity_exact_files_blobs_single_commit_and_parent(self):
        with self.fixture() as f:
            cases = [{'url': 'https://api.github.com/repos/wrong/repo/compare/x...y'},
                     {'base_commit': {'sha': f.merge}}, {'merge_base_commit': {'sha': f.base}},
                     {'status': 'ahead'}, {'behind_by': 17}, {'ahead_by': 2}, {'total_commits': 2},
                     {'commits': []}, {'commits': [{'sha': f.head, 'parents': [{'sha': f.base}]}]},
                     {'commits': [{'sha': f.head, 'parents': [{'sha': f.merge}, {'sha': f.base}]}]},
                     {'files': []}, {'files': [{**f.values['files'][0], 'sha': 'd'*40}]},
                     {'files': [{**f.values['files'][0], 'status': 'added'}]}]
            for changes in cases:
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    pr_comparison.comparison(f.item, f.values['files'], {**f.response, **changes})
            for name in ('../app.py', 'tests/test_app.py', 'conftest.py'):
                files = [{**f.values['files'][0], 'filename': name}]
                with self.subTest(name=name), self.assertRaises(ValueError):
                    pr_comparison.comparison(f.item, files, {**f.response, 'files': files})

    def test_runtime_rejects_spec_graph_or_recipe_tampering(self):
        for condition in ('spec', 'graph', 'policy', 'config'):
            with self.subTest(condition=condition), self.fixture() as f:
                result = self.prepare(f)
                self.assertEqual(result['prepared'], 1, result)
                case = read_json(f.root/'cases/aidev-1-ds2-owned-comparison/case.json')
                proof_path = f.root/case['compilation_provenance']
                if condition == 'spec':
                    write_json(f.spec, {'schema': pr_comparison.POLICY, 'records': [dict(f.binding, head=f.base)]})
                elif condition == 'graph':
                    info = read_json(proof_path)
                    info['source_base_resolution']['git_graph']['head_parents'] = [f.base]
                    write_json(proof_path, info)
                    case['compilation_provenance_sha256'] = sha256(proof_path)
                elif condition == 'policy':
                    case['source_base_policy'] = 'unapproved'
                if condition == 'config':
                    with self.assertRaisesRegex(ValueError, 'scoped'):
                        compilation.source_provenance(case, 'other', 'local_compilation_check', 'compilation')
                else:
                    with self.assertRaises(ValueError):
                        compilation.provenance(case)


if __name__ == '__main__':
    unittest.main()
