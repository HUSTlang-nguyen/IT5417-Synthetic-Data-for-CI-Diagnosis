from pathlib import Path
import json
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ci_demo.common import write_json, sha256
from ci_demo.django_test_proof import POLICY, inspect_original_tests, proof, verify_sources


class DjangoProofTests(unittest.TestCase):
    def test_metadata_entrypoint_requires_the_isolated_input_mount(self):
        from ci_demo.django_intake import container_proof
        with self.assertRaisesRegex(ValueError, 'offline metadata container'):
            container_proof()

    def test_generic_bootstrap_passes_apps_as_json_argv_without_interpolation(self):
        from ci_demo import multicase
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            case, _, _ = self.fixture(root)
            case.update(resources={'memory_mb': 512, 'cpus': 1}, test_workdir='work', python_paths=['.', 'tests'])
            with patch.object(multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
                multicase.execute(case, {'image_id': 'sha256:fixture'}, root / 'output', 'fixture')
            args = command.call_args_list[0].args[0]
            code_index = args.index('-c') + 1
            self.assertEqual(json.loads(args[code_index + 1]), ['example'])
            self.assertIn('test_labels=json.loads(sys.argv[1])', args[code_index])
            self.assertNotIn('example', args[code_index])

    def test_nose_disable_requires_the_complete_original_source_proof(self):
        from ci_demo import multicase
        from tests.test_multicase import config
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture, value, _ = self.fixture(root)
            fixture['django_test_descriptions'] = value['descriptions'] = {}
            write_json(root / '.cache/proof.json', value)
            fixture['django_test_provenance_sha256'] = sha256(root / '.cache/proof.json')
            case = {**config(), **fixture, 'django_disable_nose': True, 'django_preserve_warning_filters': True,
                    'python_image': 'python:3.11-slim-bookworm', 'python_paths': ['.', 'tests'],
                    'test_workdir': 'work', 'pytest_plugins': ['pytest_django.plugin'],
                    'dependencies': ['asgiref==3.6.0', 'sqlparse==0.4.4', 'pytest-django==4.8.0'],
                    'fail_to_pass': ['test_one (example.tests.ExampleTests)'], 'pass_to_pass': []}
            with patch.multiple('ci_demo.upstream_tests', ROOT=root, CACHE=root / '.cache'):
                multicase.validate_case(case)
                for changes in ({'django_disable_nose': False}, {'django_preserve_warning_filters': False}, {'source_version': '4.1'},
                                {'django_test_provenance_sha256': 'd'*64}, {'source_case_id': 'django__django-2'}):
                    with self.subTest(changes=changes), self.assertRaises(ValueError):
                        multicase.validate_case({**case, **changes})
                missing = dict(case)
                del missing['django_test_provenance']
                with self.assertRaisesRegex(ValueError, 'proof fields missing'):
                    multicase.validate_case(missing)
            with patch.object(multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
                multicase.execute(case, {'image_id': 'sha256:fixture'}, root / 'output', 'fixture')
            args = command.call_args_list[0].args[0]
            self.assertIn('no:nose', args)
            self.assertIn('no:warnings', args)
            self.assertIn('--network=none', args)
            self.assertIn('--read-only', args)

    def fixture(self, root):
        file = root / 'tests/example/tests.py'
        file.parent.mkdir(parents=True)
        file.write_text('raise RuntimeError("metadata must never execute this module")\n'
                        'class ExampleTests:\n'
                        '    def test_one(self):\n'
                        '        """The original control description."""\n'
                        '        pass\n')
        runner = root / 'tests/runtests.py'
        runner.write_text('def setup_run_tests(verbosity, start_at, start_after, test_labels=None):\n    pass\n')
        files = ['tests/example/tests.py']
        value = inspect_original_tests(root, files, ['The original control description.'])
        case = {'source_kind': 'swebench', 'dataset_protocol': 'dataset-v2', 'source_version': '4.2',
                'repo_url': 'https://github.com/django/django', 'source_case_id': 'django__django-1',
                'base': 'a'*40, 'source_record_sha256': 'b'*64, 'test_patch_sha256': 'c'*64,
                'django_sqlite': True, 'source_id_matching': 'django_unittest_pytest',
                'django_upstream_test_apps': ['example'], 'django_test_descriptions': value['descriptions'],
                'test_targets': ['tests/example/tests.py::ExampleTests::test_one'], 'frozen_test_files': files,
                'django_test_provenance': '.cache/proof.json'}
        value.update(policy=POLICY, source_case_id=case['source_case_id'], base_commit=case['base'],
                     source_record_sha256=case['source_record_sha256'], test_patch_sha256=case['test_patch_sha256'],
                     apps=case['django_upstream_test_apps'])
        write_json(root / '.cache/proof.json', value)
        case['django_test_provenance_sha256'] = sha256(root / '.cache/proof.json')
        return case, value, file

    def test_ast_mapping_and_verification_never_execute_original_test_module(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            case, value, _ = self.fixture(root)
            self.assertEqual(value['descriptions']['The original control description.'], case['test_targets'][0])
            with patch.multiple('ci_demo.upstream_tests', ROOT=root, CACHE=root / '.cache'):
                self.assertEqual(verify_sources(case, root), value)

    def test_duplicate_short_description_is_not_guessed(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, _, file = self.fixture(root)
            with file.open('a') as stream:
                stream.write('    def test_two(self):\n        """The original control description."""\n        pass\n')
            with self.assertRaisesRegex(ValueError, 'one frozen test'):
                inspect_original_tests(root, ['tests/example/tests.py'], ['The original control description.'])

    def test_bootstrap_signature_change_needs_separate_review(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.fixture(root)
            (root / 'tests/runtests.py').write_text('def setup_run_tests(other_argument):\n    pass\n')
            with self.assertRaisesRegex(ValueError, 'signature'):
                inspect_original_tests(root, ['tests/example/tests.py'], [])

    def test_cross_source_base_and_patch_proof_rejected(self):
        for field in ('source_case_id', 'base', 'source_record_sha256', 'test_patch_sha256'):
            with self.subTest(field=field), TemporaryDirectory() as tmp:
                root = Path(tmp)
                case, _, _ = self.fixture(root)
                case[field] = 'other'
                with patch.multiple('ci_demo.upstream_tests', ROOT=root, CACHE=root / '.cache'), self.assertRaisesRegex(ValueError, 'proof differs'):
                    proof(case)

    def test_modified_original_harness_or_test_bytes_fail_verification(self):
        for name in ('tests/example/tests.py', 'tests/runtests.py'):
            with self.subTest(name=name), TemporaryDirectory() as tmp:
                root = Path(tmp)
                case, _, _ = self.fixture(root)
                with (root / name).open('a') as stream:
                    stream.write('\n# changed\n')
                with patch.multiple('ci_demo.upstream_tests', ROOT=root, CACHE=root / '.cache'), self.assertRaisesRegex(ValueError, 'changed'):
                    verify_sources(case, root)

    def test_app_injection_external_database_or_target_scope_mismatch_rejected(self):
        for app in ('example;command', '../example', 'postgres_tests', 'unrelated'):
            with self.subTest(app=app), TemporaryDirectory() as tmp:
                root = Path(tmp)
                case, value, _ = self.fixture(root)
                case['django_upstream_test_apps'] = value['apps'] = [app]
                if app == 'postgres_tests':
                    case['test_targets'] = ['tests/postgres_tests/tests.py::Example::test_one']
                write_json(root / '.cache/proof.json', value)
                case['django_test_provenance_sha256'] = sha256(root / '.cache/proof.json')
                with patch.multiple('ci_demo.upstream_tests', ROOT=root, CACHE=root / '.cache'), self.assertRaises(ValueError):
                    proof(case)
