"""Owned metadata fixtures; no upstream package is installed or imported."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo import configuration, dependency_closure, multicase, upstream_tests
from ci_demo.common import sha256, write_json


class DependencyClosureTests(unittest.TestCase):
    def fixture(self, root):
        path = root / '.cache' / 'proof.json'
        path.parent.mkdir()

        def wheel(name):
            return {'version': '1.0', 'url': 'https://files.pythonhosted.org/fixture/' + name + '-1.0-py3-none-any.whl',
                    'sha256': '1' * 64, 'requires_dist': []}

        base = {name: wheel(name) for name in dependency_closure.CORE_NAMES}
        head = {**deepcopy(base), **{name: wheel(name) for name in dependency_closure.ADDED_NAMES}}
        scope = dependency_closure.SOURCE_SCOPE
        proof = {'status': 'verified_dependency_delta', 'source_executions': 0, 'model_calls': 0,
                 'package_installations': 0, 'dependency_present': {'base': False, 'head': True},
                 'binding': {'source_case_id': scope[0], 'repo': 'scottfalconer/compact-memory', 'role': 'test',
                             'expected_core_names': list(dependency_closure.CORE_NAMES), 'expected_addition': 'nltk',
                             'files': {role: {'commit': commit, 'git_blob': char * 40}
                                       for role, commit, char in zip(('base', 'head'), scope[3:], ('a', 'b'))}},
                 'base': {'resolved': base}, 'head': {'resolved': head}}
        case = dict(zip(('source_case_id', 'repo_url', 'experiment_role', 'base', 'head'), scope))
        case.update(configuration_recipe='role_isolated_full_core_nltk_import',
                    core_dependency_proof='.cache/proof.json')
        return path, proof, case

    def checked(self, root, path, proof, case):
        write_json(path, proof)
        digest = sha256(path)
        case = {**case, 'core_dependency_proof_sha256': digest}
        with patch.object(dependency_closure, 'PROOF_SHA256', digest), \
                patch.object(upstream_tests, 'ROOT', root), patch.object(upstream_tests, 'CACHE', root / '.cache'):
            return dependency_closure.pinned_closures(case)

    def test_complete_base_and_addition_use_binary_url_hash_pins(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, proof, case = self.fixture(root)
            pins = self.checked(root, path, proof, case)
            self.assertEqual(len(pins['base']), len(dependency_closure.CORE_NAMES))
            self.assertEqual({pin.split(' @ ')[0] for pin in pins['added']}, dependency_closure.ADDED_NAMES)
            self.assertTrue(all('https://files.pythonhosted.org/' in pin and '.whl#sha256=' in pin
                                for pin in (*pins['base'], *pins['added'])))
            self.assertFalse(any(pin.startswith('nltk @ ') for pin in pins['base']))

    def test_reduced_or_changed_baseline_and_unexpected_additions_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, original, case = self.fixture(root)
            variants = []
            value = deepcopy(original); del value['base']['resolved']['numpy']; variants.append(value)
            value = deepcopy(original); del value['head']['resolved']['numpy']; variants.append(value)
            value = deepcopy(original); value['head']['resolved']['numpy']['version'] = '2.0'; variants.append(value)
            value = deepcopy(original); value['head']['resolved']['numpy']['sha256'] = '2' * 64; variants.append(value)
            value = deepcopy(original); value['base']['resolved']['nltk'] = value['head']['resolved']['nltk']; variants.append(value)
            value = deepcopy(original); value['head']['resolved']['torch'] = value['head']['resolved']['numpy']; variants.append(value)
            for value in variants:
                with self.subTest(proof=value), self.assertRaises(ValueError):
                    self.checked(root, path, value, case)

    def test_original_contract_role_identity_and_non_execution_are_bound(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, original, case = self.fixture(root)
            for key in ('source_executions', 'model_calls', 'package_installations'):
                value = deepcopy(original); value[key] = 1
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.checked(root, path, value, case)
            for key, value in (('experiment_role', 'train'), ('head', 'c' * 40), ('repo_url', 'https://github.com/other/repo')):
                with self.subTest(key=key), self.assertRaises(ValueError):
                    self.checked(root, path, original, {**case, key: value})
            value = deepcopy(original); value['binding']['files']['head']['commit'] = 'd' * 40
            with self.assertRaises(ValueError):
                self.checked(root, path, value, case)

    def test_sdist_untrusted_index_and_missing_wheel_hash_are_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, original, case = self.fixture(root)
            for changes in ({'url': 'https://files.pythonhosted.org/nltk.tar.gz'},
                            {'url': 'https://example.org/nltk.whl'}, {'sha256': ''},
                            {'url': 'https://files.pythonhosted.org/nltk.whl?x=1'}):
                value = deepcopy(original); value['head']['resolved']['nltk'].update(changes)
                with self.subTest(changes=changes), self.assertRaises(ValueError):
                    self.checked(root, path, value, case)

    def test_proof_byte_hash_cannot_be_replaced_by_a_valid_looking_document(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, proof, case = self.fixture(root)
            write_json(path, proof)
            digest = sha256(path)
            with patch.object(dependency_closure, 'PROOF_SHA256', digest), \
                    patch.object(upstream_tests, 'ROOT', root), patch.object(upstream_tests, 'CACHE', root / '.cache'):
                path.write_text('{}', encoding='utf-8')
                with self.assertRaises(ValueError):
                    dependency_closure.pinned_closures({**case, 'core_dependency_proof_sha256': digest})

    def test_harness_keeps_real_import_without_loading_models_or_corpora(self):
        import ast
        module = ast.parse(dependency_closure.HARNESS)
        imports = [alias.name for node in ast.walk(module) if isinstance(node, ast.Import) for alias in node.names]
        self.assertEqual(imports, ['nltk'])
        calls = [node for node in ast.walk(module) if isinstance(node, ast.Call)]
        self.assertEqual(len(calls), 1)
        self.assertIsInstance(calls[0].func, ast.Name)
        self.assertEqual(calls[0].func.id, 'callable')
        case = dict(zip(('source_case_id', 'repo_url', 'experiment_role', 'base', 'head'), dependency_closure.SOURCE_SCOPE))
        case['configuration_recipe'] = 'role_isolated_full_core_nltk_import'
        self.assertEqual(configuration.recipe(case)[0], dependency_closure.POLICY)

    def test_url_exception_and_runtime_interpreter_stay_in_the_exact_import_scope(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path, proof, case = self.fixture(root)
            write_json(path, proof); digest = sha256(path)
            case.update(core_dependency_proof_sha256=digest, case_id='owned-nltk-fixture',
                        runner_kind='python-source-v2', source_kind='aidev', dataset_protocol='dataset-v2',
                        record_id=1, split='development', license='MIT', resources={'memory_mb': 512, 'cpus': 1},
                        local_configuration_check=True, allowed_file='pyproject.toml', test_targets=['pyproject.toml'],
                        frozen_test_files=[], fail_to_pass=[], pass_to_pass=[], install_project=False,
                        test_workdir='work', python_image='python:3.11-slim-bookworm')
            with patch.object(dependency_closure, 'PROOF_SHA256', digest), \
                    patch.object(upstream_tests, 'ROOT', root), patch.object(upstream_tests, 'CACHE', root / '.cache'):
                pins = dependency_closure.pinned_closures(case)
                case['dependencies'] = list(pins['base'])
                # Provenance is tested separately; this fixture isolates URL admission.
                with patch.object(configuration, 'provenance'):
                    multicase.validate_case(case)
                    for change in ({'configuration_recipe': 'other'}, {'head': 'c' * 40},
                                   {'dependencies': ['nltk @ https://example.org/nltk.whl']}):
                        with self.subTest(change=change), self.assertRaises(ValueError):
                            multicase.validate_case({**case, **change})
                with patch.object(multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
                    for role, interpreter in (('base', '/opt/venv/bin/python'), ('head', '/opt/venv-fixed/bin/python')):
                        command.reset_mock()
                        multicase.execute(case, {'image_id': 'sha256:fixture'}, root / 'out', 'test', role)
                        args = command.call_args_list[0].args[0]
                        self.assertIn(interpreter, args)
                        self.assertIn('--network=none', args)
                        self.assertIn('--read-only', args)
                        self.assertIn('/configuration-harness/' + dependency_closure.TARGET, args)


if __name__ == '__main__':
    unittest.main()
