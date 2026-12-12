"""Trusted fixtures only; Django and upstream tests never execute on the host."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from ci_demo import multicase
from tests.test_multicase import config


class DjangoRecipeTests(unittest.TestCase):
    def test_exact_short_description_keeps_the_source_reference(self):
        case = self.fixture()
        target = multicase.django_test_target(case['pass_to_pass'][0])
        path, cls, method = target.split('::')
        description = 'Float precision smoke test.'
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / path
            source.parent.mkdir(parents=True)
            body = f'class {cls}:\n    def {method}(self):\n        """{description}"""\n'
            source.write_text(body, encoding='utf-8')
            aliases = multicase.django_description_targets(root, [path], [description])
            self.assertEqual(aliases, {description: target})
            source.write_text(body * 2, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'one frozen test'):
                multicase.django_description_targets(root, [path], [description])
            case.update(frozen_test_files=[path], pass_to_pass=[description], django_test_descriptions=aliases)
            multicase.validate_case(case)
            with self.assertRaises(ValueError):
                multicase.validate_case({**case, 'frozen_test_files': []})
            junit = root / 'results.xml'
            klass = path.removesuffix('.py').replace('/', '.') + '.' + cls
            junit.write_text(f'<testsuite><testcase classname="{klass}" name="{method}"/></testsuite>')
            ok, rows = multicase.resolve_targets({'junit': junit.name, 'django_test_descriptions': aliases},
                                               root, [description], 'pass', 'django_unittest_pytest')
            self.assertTrue(ok)
            self.assertEqual(rows[0]['source_id'], description)
            self.assertEqual(rows[0]['resolution'], 'django_unittest_short_description_exact')

    def fixture(self):
        failed='test_empty (utils_tests.test_numberformat.TestNumberFormat)'
        passed='test_float_numbers (utils_tests.test_numberformat.TestNumberFormat)'
        return {**config(), 'source_kind':'swebench', 'repo_url':'https://github.com/django/django',
                'source_version':'4.2', 'source_id_matching':'django_unittest_pytest', 'django_sqlite':True,
                'python_image':'python:3.11-slim-bookworm', 'python_paths':['.','tests'], 'test_workdir':'work',
                'install_project':True, 'pytest_plugins':['pytest_django.plugin'],
                'dependencies':['asgiref==3.6.0','sqlparse==0.4.4','pytest-django==4.8.0'],
                'fail_to_pass':[failed], 'pass_to_pass':[passed],
                'test_targets':sorted(multicase.django_test_target(t) for t in (failed,passed))}

    def test_declared_scope_and_runtime_environment_preserve_isolation_and_defaults(self):
        case=self.fixture();multicase.validate_case(case)
        for change in [{'django_sqlite':1}, {'django_sqlite':False}, {'source_kind':'aidev'},
                       {'source_version':'3.2'}, {'repo_url':'https://github.com/example/project'},
                       {'test_targets':case['test_targets'][:1]}, {'python_paths':['.']},
                       {'dependencies':None}, {'fail_to_pass':None}, {'dependencies':[]},
                       {'pytest_plugins':[]}, {'source_id_matching':'exact'}]:
            with self.subTest(change=change),self.assertRaises(ValueError):
                multicase.validate_case({**case,**change})
        with tempfile.TemporaryDirectory() as tmp:
            calls=[]
            def command(args,*unused,**kwargs):
                calls.append(args);return {'exit_code':0,'timed_out':False}
            with patch.object(multicase,'command',side_effect=command):
                multicase.execute(case,{'image_id':'sha256:fixture'},Path(tmp)/'django','run','base')
                multicase.execute(config(),{'image_id':'sha256:fixture'},Path(tmp)/'default','run')
            args=calls[0]
            for flag in ['--read-only','--network=none','65534:65534','--cap-drop=ALL',
                         'DJANGO_SETTINGS_MODULE=test_sqlite','PYTHONPATH=/source/base:/source/base/tests',
                         '--rootdir=/source/base','pytest_django.plugin']:
                self.assertIn(flag,args)
            for target in case['test_targets']:self.assertIn('/source/base/'+target,args)
            self.assertEqual(calls[1][:3],['docker','rm','-f'])
            self.assertNotIn('DJANGO_SETTINGS_MODULE=test_sqlite',calls[2])

    def test_nose_compatibility_correction_only_affects_pinned_profile(self):
        case = self.fixture()
        case.update(django_disable_nose=True, source_case_id='django__django-15863',
                    profile_parent_case_id='django__django-15863-ds2-pytest-sqlite-docstrings')
        multicase.validate_case(case)
        with self.assertRaises(ValueError):
            multicase.validate_case({**case, 'source_case_id': 'django__django-16002'})
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
            multicase.execute(case, {'image_id': 'sha256:fixture'}, Path(tmp), 'test', 'base')
            args = command.call_args_list[0].args[0]
            self.assertIn('no:nose', args)
            self.assertIn('pytest_django.plugin', args)
            self.assertIn('--network=none', args)
            self.assertIn('--read-only', args)

    def test_original_unittest_ids_map_exactly_to_pytest_class_and_method(self):
        case=self.fixture();target=case['fail_to_pass'][0]
        self.assertEqual(multicase.django_test_target(target),'tests/utils_tests/test_numberformat.py::TestNumberFormat::test_empty')
        for invalid in ['test_empty','test_empty (../escape)','test_empty (module)',None,'module::test_empty']:
            with self.subTest(invalid=invalid),self.assertRaises(ValueError):multicase.django_test_target(invalid)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);file=root/'results.xml';result={'junit':file.name,'timed_out':False}
            file.write_text('<testsuite><testcase classname="tests.utils_tests.test_numberformat.TestNumberFormat" name="test_empty"><failure>fixture</failure></testcase><testcase classname="tests.utils_tests.test_numberformat.TestNumberFormat" name="test_float_numbers"/></testsuite>')
            self.assertFalse(multicase.resolve_targets(result,root,[target],'fail')[0])
            ok,rows=multicase.resolve_targets(result,root,[target],'fail','django_unittest_pytest')
            self.assertTrue(ok);self.assertEqual(rows[0]['source_id'],target)
            self.assertEqual(rows[0]['resolution'],'django_unittest_to_pytest')
            self.assertTrue(multicase.resolve_targets(result,root,case['pass_to_pass'],'pass','django_unittest_pytest')[0])
            self.assertFalse(multicase.resolve_targets(result,root,[target.replace('TestNumberFormat','OtherTests')],'fail','django_unittest_pytest')[0])
            file.write_text('<testsuite><testcase classname="tests.utils_tests.test_numberformat.TestNumberFormat" name="test_float_numbers"><skipped/></testcase></testsuite>')
            self.assertFalse(multicase.resolve_targets(result,root,case['pass_to_pass'],'pass','django_unittest_pytest')[0])

    def test_orm_bootstrap_is_bound_to_model_fields_correction(self):
        case = self.fixture()
        for key in ('fail_to_pass', 'pass_to_pass', 'test_targets'):
            case[key] = [item.replace('utils_tests', 'model_fields') for item in case[key]]
        case.update(django_upstream_test_app='model_fields', source_case_id='django__django-16002',
                    profile_parent_case_id='django__django-16002-ds2-pytest-sqlite-docstrings')
        multicase.validate_case(case)
        with self.assertRaises(ValueError):
            multicase.validate_case({**case, 'django_upstream_test_app': 'proxy_models'})
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
            multicase.execute(case, {'image_id': 'sha256:fixture'}, Path(tmp), 'test', 'base')
            args = command.call_args_list[0].args[0]
            self.assertIn('runtests.setup_run_tests', args[args.index('-c') + 1])
            self.assertIn('model_fields', args)
            self.assertIn('--network=none', args)
            self.assertIn('--read-only', args)

    def test_asgi_bootstrap_is_bound_to_the_15744_correction(self):
        case = self.fixture()
        for key in ('fail_to_pass', 'pass_to_pass', 'test_targets'):
            case[key] = [item.replace('utils_tests', 'asgi') for item in case[key]]
        case.update(django_upstream_test_app='asgi', source_case_id='django__django-15744',
                    profile_parent_case_id='django__django-15744-ds2-pytest-sqlite-docstrings')
        multicase.validate_case(case)
        with self.assertRaises(ValueError):
            multicase.validate_case({**case, 'profile_parent_case_id': None})
