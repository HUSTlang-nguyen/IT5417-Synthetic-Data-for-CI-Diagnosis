"""Owned full-core metadata/runner fixtures; no third-party import or model calls."""
import ast
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo import configuration, dependency_closure as closure, multicase, upstream_tests
from ci_demo.common import sha256, write_json


class CoreImportScopeTests(unittest.TestCase):
    def fixture(self, root, sid):
        spec = closure.IMPORT_SCOPES[sid]
        scope = spec['scope']
        wheel = lambda name: {'version': '1.0', 'sha256': '1' * 64, 'requires_dist': [],
                              'url': 'https://files.pythonhosted.org/fixture/' + name + '-1.0-py3-none-any.whl'}
        base = {name: wheel(name) for name in (*spec['core_names'], 'certifi')}
        proof = {'status': 'verified_dependency_delta', 'source_executions': 0, 'model_calls': 0,
                 'package_installations': 0, 'dependency_present': {'base': False, 'head': True},
                 'binding': {'source_case_id': sid, 'repo': scope[1].removeprefix('https://github.com/'),
                             'role': scope[2], 'expected_core_names': list(spec['core_names']),
                             'expected_addition': spec['expected_addition'], 'declaration': spec['file'],
                             'declaration_kind': spec['declaration_kind'],
                             'files': {r: {'commit': c, 'git_blob': x * 40}
                                       for r, c, x in zip(('base', 'head'), scope[3:], ('a', 'b'))}},
                 'base': {'resolved': base},
                 'head': {'resolved': {**deepcopy(base), **{n: wheel(n) for n in spec['added_names']}}}}
        if spec.get('target_python'):
            proof.update(kind='original_complete_core_binary_resolution_v4', target_python=spec['target_python'],
                         marker_environment={'python_version': spec['target_python'], 'sys_platform': 'linux'},
                         requires_python={'base': '>=3.10', 'head': '>=3.10'})
            proof['binding']['target_python'] = spec['target_python']
            for role in ('base', 'head'):
                proof[role]['direct_requirements'] = list(spec['original_requirements'][role])
                proof[role]['active_direct_names'] = list(spec['active_direct_names'][role])
        case = dict(zip(('source_case_id', 'repo_url', 'experiment_role', 'base', 'head'), scope))
        case.update(configuration_recipe=closure.KINDS[1], core_dependency_proof='.cache/proof.json',
                    case_id='owned-core-fixture', record_id=1, runner_kind='python-source-v2',
                    source_kind='aidev', dataset_protocol='dataset-v2', split='development', license='MIT',
                    local_configuration_check=True, allowed_file=spec['file'], test_targets=[spec['file']],
                    frozen_test_files=[], fail_to_pass=[], pass_to_pass=[], install_project=False,
                    test_workdir='work', python_image=spec.get('python_image', 'python:3.11-slim-bookworm'),
                    resources={'memory_mb': 512, 'cpus': 1})
        return proof, case

    @contextmanager
    def bound(self, root, proof, case):
        path = root / '.cache/proof.json'
        write_json(path, proof)
        digest = sha256(path)
        sid = case['source_case_id']
        spec = {**closure.IMPORT_SCOPES[sid], 'proof_sha256': digest}
        with patch.dict(closure.IMPORT_SCOPES, {sid: spec}), \
                patch.object(upstream_tests, 'ROOT', root), patch.object(upstream_tests, 'CACHE', root / '.cache'):
            yield {**case, 'core_dependency_proof_sha256': digest}

    def test_full_transitive_baseline_and_fixed_delta_for_both_scopes(self):
        for sid in closure.IMPORT_SCOPES:
            with self.subTest(sid=sid), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); proof, case = self.fixture(root, sid)
                with self.bound(root, proof, case) as case:
                    pins = closure.pinned_closures(case)
                    self.assertEqual(len(pins['base']), len(proof['base']['resolved']))
                    self.assertEqual({p.split(' @ ')[0] for p in pins['added']}, closure.definition(case)['added_names'])
                    self.assertEqual(configuration.isolated_fixed_dependencies(case), pins['added'])
                for change in ('lost_transitive', 'changed_hash', 'changed_url', 'extra_addition', 'wrong_declaration'):
                    value = deepcopy(proof)
                    if change == 'lost_transitive':
                        del value['head']['resolved']['certifi']
                    elif change == 'changed_hash':
                        value['head']['resolved']['certifi']['sha256'] = '2' * 64
                    elif change == 'changed_url':
                        value['head']['resolved']['certifi']['url'] += '?different'
                    elif change == 'extra_addition':
                        value['head']['resolved']['unexpected'] = value['head']['resolved']['certifi']
                    else:
                        value['binding']['declaration'] = 'other.txt'
                    with self.subTest(change=change), self.bound(root, value, case) as bad, self.assertRaises(ValueError):
                        closure.pinned_closures(bad)

    def test_exact_role_commit_proof_scope_and_binary_origin(self):
        for sid in closure.IMPORT_SCOPES:
            with self.subTest(sid=sid), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); proof, case = self.fixture(root, sid)
                with self.bound(root, proof, case) as case:
                    for change in ({'experiment_role': 'test' if case['experiment_role'] == 'validation' else 'validation'}, {'base': 'f' * 40},
                                   {'repo_url': 'https://github.com/unrelated/project'},
                                   {'configuration_recipe': closure.KINDS[0]}, {'core_dependency_proof_sha256': '0' * 64}):
                        with self.subTest(change=change), self.assertRaises(ValueError):
                            closure.pinned_closures({**case, **change})
                added = next(iter(closure.IMPORT_SCOPES[sid]['added_names']))
                for bad_url in ('https://example.org/file.whl', 'https://files.pythonhosted.org/file.tar.gz',
                                'https://files.pythonhosted.org/file.whl?x=1'):
                    value = deepcopy(proof); value['head']['resolved'][added]['url'] = bad_url
                    with self.bound(root, value, case) as bad, self.assertRaises(ValueError):
                        closure.pinned_closures(bad)

    def test_provenance_binds_owned_file_and_all_auxiliary_files(self):
        for sid in closure.IMPORT_SCOPES:
            with self.subTest(sid=sid), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); proof, case = self.fixture(root, sid)
                with self.bound(root, proof, case) as case:
                    pins = closure.pinned_closures(case); case['dependencies'] = list(pins['base'])
                    with patch.object(configuration, 'source_provenance', return_value={'source_blobs': pins['source_blobs']}) as called:
                        configuration.provenance(case)
                        self.assertEqual(called.call_args.kwargs['pinned_dependencies'], pins['base'])
                        self.assertEqual(called.call_args.kwargs['auxiliary_files'], closure.definition(case)['auxiliary_files'])
                        with self.assertRaises(ValueError):
                            configuration.provenance({**case, 'allowed_file': 'other.txt'})
                    with patch.object(configuration, 'provenance'):
                        multicase.validate_case(case)
                        with self.assertRaises(ValueError):
                            multicase.validate_case({**case, 'dependencies': ['x @ https://example.org/x.whl']})

    def test_harness_is_import_and_callable_only_and_runner_stays_isolated(self):
        for sid in closure.IMPORT_SCOPES:
            with self.subTest(sid=sid), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); proof, case = self.fixture(root, sid)
                spec = closure.definition(case)
                tree = ast.parse(spec['harness'])
                self.assertEqual([n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call)], ['callable'])
                self.assertEqual(len([n for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]), 1)
                with self.bound(root, proof, case) as case, \
                        patch.object(multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as called:
                    for role, interpreter in (('base', '/opt/venv/bin/python'), ('head', '/opt/venv-fixed/bin/python')):
                        called.reset_mock()
                        multicase.execute(case, {'image_id': 'sha256:owned'}, root / 'out', 'test', role)
                        args = called.call_args_list[0].args[0]
                        for flag in (interpreter, '--network=none', '--read-only', '/configuration-harness/' + spec['target']):
                            self.assertIn(flag, args)

    def test_marker_scoped_proof_cannot_change_runtime_or_original_declarations(self):
        sid = 'aidev-3605722985'
        for change in ('kind', 'target', 'binding_target', 'marker_environment', 'platform', 'requirements', 'active_names'):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp); proof, case = self.fixture(root, sid)
                if change == 'kind':
                    proof['kind'] = 'old_unscoped'
                elif change == 'target':
                    proof['target_python'] = '3.11'
                elif change == 'binding_target':
                    del proof['binding']['target_python']
                elif change == 'marker_environment':
                    proof['marker_environment']['python_version'] = '3.11'
                elif change == 'platform':
                    proof['marker_environment']['sys_platform'] = 'win32'
                elif change == 'requirements':
                    proof['base']['direct_requirements'][0] = 'tomli>=2.0.1'
                else:
                    proof['head']['active_direct_names'] = ['pyyaml']
                with self.bound(root, proof, case) as bad, self.assertRaises(ValueError):
                    closure.pinned_closures(bad)

    def test_marker_scope_requires_its_owned_python_image_and_qualification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); proof, case = self.fixture(root, 'aidev-3605722985')
            with self.bound(root, proof, case) as case:
                pins = closure.pinned_closures(case); case['dependencies'] = list(pins['base'])
                self.assertIn('Python3.10', closure.definition(case)['qualification'])
                with patch.object(configuration, 'source_provenance', return_value={'source_blobs': pins['source_blobs']}):
                    configuration.provenance(case)
                    with self.assertRaises(ValueError):
                        configuration.provenance({**case, 'python_image': 'python:3.11-slim-bookworm'})


if __name__ == '__main__':
    unittest.main()
