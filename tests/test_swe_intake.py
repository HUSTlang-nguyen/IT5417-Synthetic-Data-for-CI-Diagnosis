from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ci_demo.swe_intake import declared_templates, fixed_head_references_complete, make_case, references, template_score
from ci_demo.common import sha256


class SWEIntakeTests(unittest.TestCase):
    def declared_fixture(self, root):
        evidence = root/'.cache/dataset-v2-harness-source/owned.py'
        evidence.parent.mkdir(parents=True)
        evidence.write_text('raise AssertionError("metadata must never be imported")\n')
        env = {'runner_kind':'python-source-v2', 'python_image':'python:3.9-slim-bookworm',
               'dependencies':['py==1.11.0'], 'resources':{'memory_mb':1024,'cpus':1},
               'build_timeout':1200, 'test_timeout':300, 'test_workdir':'work',
               'python_paths':['src','.'], 'install_project':True}
        recipe = {'repository':'pytest-dev/pytest', 'source_version':'5.4', 'license':'MIT',
                  'dataset':'princeton-nlp/SWE-bench', 'dataset_revision':'a'*40,
                  'environment':env, 'qualification':'New trial, not passing evidence',
                  'evidence':{'path':evidence.relative_to(root).as_posix(),'sha256':sha256(evidence)}}
        return {'repositories':['pytest-dev/pytest'], 'candidate_ids':['pytest-dev__pytest-1'],
                'new_environment_recipes':[recipe]}, evidence

    def test_declared_pilot_is_pinned_metadata_without_import_or_passing_claim(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); request, _ = self.declared_fixture(root)
            with patch('ci_demo.swe_intake.ROOT', root), patch('ci_demo.swe_intake.CACHE', root/'.cache'):
                template, binding = declared_templates(request, 'a'*40)['pytest-dev/pytest','5.4']
            self.assertEqual(binding['environment_basis'], 'new_declared_trial')
            for key in ('passing_gate', 'historical_supported', 'head_passed', 'cause_type', 'test_targets'):
                self.assertNotIn(key, template)
            template['dependencies'].append('another==1')
            self.assertEqual(request['new_environment_recipes'][0]['environment']['dependencies'], ['py==1.11.0'])

    def test_declared_environment_rejects_missing_pins_revision_and_control_injection(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); request, evidence = self.declared_fixture(root)
            variants = []
            for field in ('passing_gate', 'cause_type', 'test_targets', 'source_id_matching'):
                row = deepcopy(request); row['new_environment_recipes'][0]['environment'][field] = 'injected'
                variants.append(row)
            variants.append({**request, 'candidate_ids':[]})
            variants.append({**request, 'candidate_ids':['source-'+str(i) for i in range(9)]})
            variants.append({**request, 'new_environment_recipes':request['new_environment_recipes']*2})
            for field, value in [('dataset_revision', 'b'*40), ('source_version', None),
                                 ('evidence', {'path':'../outside','sha256':'a'*64})]:
                row = deepcopy(request); row['new_environment_recipes'][0][field] = value
                variants.append(row)
            with patch('ci_demo.swe_intake.ROOT', root), patch('ci_demo.swe_intake.CACHE', root/'.cache'):
                for index, row in enumerate(variants):
                    with self.subTest(index=index), self.assertRaises(ValueError):
                        declared_templates(row, 'a'*40)
                evidence.write_text('# changed metadata\n')
                with self.assertRaisesRegex(ValueError, 'changed or escaped'):
                    declared_templates(request, 'a'*40)

    def fixed_head_fixture(self):
        source = {'instance_id': 'owner__repo-1', 'repo': 'owner/repo', 'base_commit': 'a'*40,
                  'FAIL_TO_PASS': ['tests/a.py::test_fault'], 'PASS_TO_PASS': ['tests/a.py::test_control']}
        case = {'source_case_id': source['instance_id'], 'repo_url': 'https://github.com/owner/repo',
                'base': source['base_commit'], 'fail_to_pass': source['FAIL_TO_PASS'],
                'pass_to_pass': source['PASS_TO_PASS'], 'case_id': 'environment', 'dependencies': []}
        groups = [{'role': 'head', 'set': group, 'records': [
            {'source_id': name, 'expected': 'pass', 'observed': 'pass',
             'resolved_name': name.split('::')[-1], 'resolution': 'exact'} for name in source[group]]}
                  for group in ('FAIL_TO_PASS', 'PASS_TO_PASS')]
        raw = {'source': deepcopy(case), 'head_passed': True,
               'head': {'exit_code': 0, 'timed_out': False}, 'source_test_resolution': groups,
               'historical_supported': False}
        return case, source, raw

    def test_complete_fixed_head_is_environment_only_and_default_remains_strict(self):
        case, source, raw = self.fixed_head_fixture()
        self.assertTrue(fixed_head_references_complete(case, source, raw))
        self.assertIsNone(template_score(case, raw))
        self.assertIsNotNone(template_score(case, raw, verified_fixed_head=True))
        # Base-reference failure is not converted into a data sample or a passing gate.
        self.assertFalse(raw['historical_supported'])
        self.assertNotIn('passing_gate', case)

    def test_fixed_head_rejects_missing_skipped_duplicate_unknown_or_wrong_references(self):
        case, source, original = self.fixed_head_fixture()
        variants = []
        for field, value in [('observed', 'skip'), ('expected', 'fail'), ('source_id', 'wrong'),
                             ('resolved_name', None), ('resolution', 'unknown')]:
            raw = deepcopy(original)
            raw['source_test_resolution'][0]['records'][0][field] = value
            variants.append(raw)
        for replacement in ([], [original['source_test_resolution'][0]],
                            original['source_test_resolution']*2):
            variants.append({**original, 'source_test_resolution': replacement})
        for changed in ({'exit_code': 1, 'timed_out': False}, {'exit_code': 0, 'timed_out': True}):
            variants.append({**original, 'head': changed})
        variants.append({**original, 'head_passed': False})
        variants.append({**original, 'source': {**case, 'base': 'b'*40}})
        for index, raw in enumerate(variants):
            with self.subTest(index=index):
                self.assertFalse(fixed_head_references_complete(case, source, raw))
        self.assertFalse(fixed_head_references_complete(case, {**source, 'base_commit': 'b'*40}, original))
        self.assertFalse(fixed_head_references_complete(case, {**source, 'FAIL_TO_PASS': []}, original))

    def test_empty_original_control_set_requires_no_invented_control_group(self):
        case, source, raw = self.fixed_head_fixture()
        case['pass_to_pass'] = []; source['PASS_TO_PASS'] = []
        raw['source'] = deepcopy(case)
        raw['source_test_resolution'] = raw['source_test_resolution'][:1]
        self.assertTrue(fixed_head_references_complete(case, source, raw))
        raw['source_test_resolution'].append({'role': 'head', 'set': 'PASS_TO_PASS', 'records': []})
        self.assertFalse(fixed_head_references_complete(case, source, raw))

    def test_recipe_selection_requires_complete_references_and_prefers_richer_pins(self):
        case = {'case_id': 'plain', 'dependencies': ['numpy==1'], 'pass_to_pass': ['control']}
        self.assertIsNone(template_score(case, {'head_passed': True, 'historical_supported': False}))
        strict = {'head_passed': True, 'historical_supported': True}
        richer = {**case, 'case_id': 'richer', 'dependencies': ['numpy==1', 'sparse==1']}
        self.assertGreater(template_score(richer, strict), template_score(case, strict))
        duplicate = {**case, 'dependencies': ['numpy==1', 'numpy==1']}
        self.assertEqual(template_score(duplicate, strict), template_score(case, strict))

    def fixture(self):
        template = {'repo_url': 'https://github.com/pydata/xarray', 'dataset': 'source',
                    'dataset_revision': 'revision', 'license': 'Apache-2.0',
                    'dependencies': ['example==1.0'], 'source_id_matching': 'exact',
                    'profile_parent_case_id': 'old', 'prior_reproduction_run': 'old-run',
                    'test_reference_policy': 'old-policy', 'fail_to_pass': ['old-test'],
                    'gold': 'approved', 'training_eligibility': 'approved',
                    'django_upstream_test_app': 'old-app'}
        row = {'instance_id': 'pydata__xarray-1', 'repo': 'pydata/xarray', 'version': '1.0',
               'base_commit': 'a'*40, 'original_split': 'test',
               'FAIL_TO_PASS': '["tests/test_one.py::test_new[x]"]',
               'PASS_TO_PASS': ['tests/test_one.py::test_control']}
        item = {'source_case_id': row['instance_id'], 'base_commit': row['base_commit'],
                'role': 'test', 'product_files': ['package/one.py'], 'test_files': ['tests/test_one.py']}
        return template, row, item

    def test_complete_references_preserved_without_old_lineage_labels_or_gates(self):
        template, row, item = self.fixture()
        result = make_case(template, row, item, 'new', 'b'*64, 'c'*64)
        self.assertEqual(result['fail_to_pass'], references(row, 'FAIL_TO_PASS'))
        self.assertEqual(result['pass_to_pass'], row['PASS_TO_PASS'])
        self.assertEqual(result['test_targets'], ['tests/test_one.py'])
        self.assertEqual(result['source_id_matching'], 'swebench_pytest_whitespace')
        for forbidden in ('profile_parent_case_id', 'prior_reproduction_run', 'test_reference_policy',
                          'gold', 'training_eligibility', 'django_upstream_test_app'):
            self.assertNotIn(forbidden, result)
        result['dependencies'].append('changed==1')
        self.assertEqual(template['dependencies'], ['example==1.0'])

    def test_wrong_identity_or_repository_and_missing_original_tests_fail(self):
        template, row, item = self.fixture()
        for changed in ({'repo': 'other/repo'}, {'base_commit': 'd'*40}, {'FAIL_TO_PASS': []}):
            candidate = {**row, **changed}
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                make_case(template, candidate, item, 'new', 'b'*64, 'c'*64)

    def test_unknown_django_description_is_held_without_dropping_control_test(self):
        template, row, item = self.fixture()
        template['repo_url'] = 'https://github.com/django/django'
        row.update(repo='django/django', FAIL_TO_PASS=['test_case (utils_tests.test_date.DateTests)'],
                   PASS_TO_PASS=['A description that needs pinned source proof.'])
        with self.assertRaisesRegex(ValueError, 'explicit Django'):
            make_case(template, row, item, 'new', 'b'*64, 'c'*64)
        row['PASS_TO_PASS'] = ['test_control (utils_tests.test_date.DateTests)']
        result = make_case(template, row, item, 'new', 'b'*64, 'c'*64)
        self.assertEqual(len(result['test_targets']), 2)
        self.assertIn('tests/utils_tests/test_date.py::DateTests::test_case', result['test_targets'])

    def test_proved_django_description_keeps_original_reference_and_exact_node(self):
        template, row, item = self.fixture()
        template['repo_url'] = 'https://github.com/django/django'
        row.update(repo='django/django', FAIL_TO_PASS=['test_case (utils_tests.test_date.DateTests)'],
                   PASS_TO_PASS=['Original description.'])
        mapping = {'Original description.': 'tests/utils_tests/test_date.py::DateTests::test_control'}
        result = make_case(template, row, item, 'new', 'b'*64, 'c'*64, django_descriptions=mapping)
        self.assertEqual(result['pass_to_pass'], ['Original description.'])
        self.assertIn(mapping['Original description.'], result['test_targets'])
        self.assertEqual(len(result['test_targets']), 2)

    def test_network_requirement_needs_separate_recipe(self):
        template, row, item = self.fixture()
        row['PASS_TO_PASS'] = ['tests/test_network.py::test_live']
        with self.assertRaisesRegex(ValueError, 'network recipe'):
            make_case(template, row, item, 'new', 'b'*64, 'c'*64)

    def test_sphinx_uses_source_whitespace_parser_instead_of_template_exact_mode(self):
        template, row, item = self.fixture()
        template['repo_url'] = 'https://github.com/sphinx-doc/sphinx'
        row['repo'] = 'sphinx-doc/sphinx'
        result = make_case(template, row, item, 'new', 'b'*64, 'c'*64)
        self.assertEqual(result['source_id_matching'], 'swebench_pytest_whitespace')

    def test_sqlfluff_uses_existing_original_parser_without_changing_references(self):
        template, row, item = self.fixture()
        template['repo_url'] = 'https://github.com/sqlfluff/sqlfluff'
        row['repo'] = 'sqlfluff/sqlfluff'
        row['FAIL_TO_PASS'] = ['test/core/test_jinja.py::test_fault[set_multiple]']
        row['PASS_TO_PASS'] = ['test/core/test_jinja.py::test_control[SELECT']
        original = deepcopy((template, row, item))
        result = make_case(template, row, item, 'new', 'b'*64, 'c'*64)
        self.assertEqual(result['source_id_matching'], 'swebench_pytest_whitespace')
        self.assertEqual(result['fail_to_pass'], row['FAIL_TO_PASS'])
        self.assertEqual(result['pass_to_pass'], row['PASS_TO_PASS'])
        self.assertEqual((template, row, item), original)

    def test_scikit_parser_preserves_original_truncated_controls_and_all_members(self):
        template, row, item = self.fixture()
        template['repo_url'] = 'https://github.com/scikit-learn/scikit-learn'
        row['repo'] = 'scikit-learn/scikit-learn'
        row['FAIL_TO_PASS'] = ['sklearn/tests/test_output.py::test_remainder']
        row['PASS_TO_PASS'] = ['sklearn/tests/test_output.py::test_verbose[fit-est0-text']
        original = deepcopy((template, row, item))
        result = make_case(template, row, item, 'new', 'b'*64, 'c'*64)
        self.assertEqual(result['source_id_matching'], 'swebench_pytest_whitespace')
        self.assertEqual(result['fail_to_pass'], row['FAIL_TO_PASS'])
        self.assertEqual(result['pass_to_pass'], row['PASS_TO_PASS'])
        self.assertEqual((template, row, item), original)
