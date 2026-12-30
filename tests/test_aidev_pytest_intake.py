"""Owned request fixtures; no target source is imported or executed."""
import copy
import unittest

from ci_demo.aidev_pytest_intake import validate_request


class OriginalPytestIntakeTests(unittest.TestCase):
    def fixture(self):
        request = {'schema': 'aidev-original-pytest-request-v1', 'source_case_id': 'aidev-123',
                   'role': 'test', 'license_scope_reviewed': True, 'qualification': 'Local original test only',
                   'name': 'real700-owned', 'python_image': 'python:3.11-slim-bookworm',
                   'allowed_file': 'package/product.py',
                   'frozen_test_files': ['.tests/test_product.py', '.tests/conftest.py'],
                   'test_targets': ['.tests/test_product.py::test_regression', '.tests/test_product.py::test_control'],
                   'local_expected_failures': ['.tests/test_product.py::test_regression'],
                   'local_expected_passes': ['.tests/test_product.py::test_control'],
                   'dependencies': ['requests==2.32.3'], 'pytest_plugins': ['pytest_cov']}
        inspection = {'source_case_id': 'aidev-123', 'role': 'test'}
        row = {'proposed_role': 'test'}
        files = [{'filename': 'package/product.py', 'status': 'modified'},
                 {'filename': '.tests/test_product.py', 'status': 'added'},
                 {'filename': 'AGENTS.md', 'status': 'modified'}]
        return request, inspection, row, files

    def test_original_tests_and_all_non_test_changes_retained(self):
        value, inspection, row, files = self.fixture()
        products, tests = validate_request(value, inspection, row, files)
        self.assertEqual(products, ['package/product.py', 'AGENTS.md'])
        self.assertEqual(tests, ['.tests/test_product.py'])
        self.assertNotIn('fail_to_pass', value)

    def test_missing_tests_bad_node_conflicting_expectations_and_runtime_rejected(self):
        for field, replacement in (
                ('source_case_id', 'aidev-other'), ('role', 'train'), ('license_scope_reviewed', False),
                ('python_image', 'python:3.12'), ('name', '../outside'),
                ('allowed_file', '.tests/test_product.py'),
                ('frozen_test_files', ['.tests/conftest.py']),
                ('frozen_test_files', ['.tests/test_product.py', '../conftest.py']),
                ('local_expected_failures', []),
                ('local_expected_passes', ['.tests/test_product.py::test_regression']),
                ('test_targets', ['.tests/test_product.py']),
                ('dependencies', ['requests>=2']), ('pytest_plugins', [])):
            with self.subTest(field=field, replacement=replacement):
                value, inspection, row, files = self.fixture()
                value[field] = copy.deepcopy(replacement)
                with self.assertRaises(ValueError):
                    validate_request(value, inspection, row, files)

    def test_removed_or_renamed_original_paths_are_not_silently_omitted(self):
        for status in ('removed', 'renamed'):
            value, inspection, row, files = self.fixture()
            files[0]['status'] = status
            with self.assertRaises(ValueError):
                validate_request(value, inspection, row, files)


if __name__ == '__main__':
    unittest.main()
