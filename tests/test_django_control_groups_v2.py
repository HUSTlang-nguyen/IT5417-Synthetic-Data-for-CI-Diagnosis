"""Owned AST/JUnit fixtures: every grouped original control remains mandatory."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo import django_test_proof as proof_module, multicase, swe_intake
from ci_demo.common import sha256, write_json
from tests import test_django_recipe as recipe_tests


class DjangoControlGroupsTests(unittest.TestCase):
    description = 'The same original control description.'
    file = 'tests/example/test_controls.py'

    def fixture(self, root):
        file = root / self.file
        file.parent.mkdir(parents=True)
        file.write_text('raise RuntimeError("metadata must not execute source")\n'
                        'class TestControls:\n'
                        '    def test_one(self):\n'
                        f'        """{self.description}"""\n'
                        '        pass\n'
                        '    def test_two(self):\n'
                        f'        """{self.description}"""\n'
                        '        pass\n'
                        '    def test_regression(self):\n'
                        '        pass\n', encoding='utf-8')
        (root / 'tests/runtests.py').write_text(
            'def setup_run_tests(verbosity, start_at, start_after, test_labels=None):\n    pass\n')
        parser = root / '.cache/parser.py'
        parser.parent.mkdir()
        parser.write_text('# owned parser provenance fixture, never executed\n')
        parser_pin = {'path': '.cache/parser.py', 'sha256': sha256(parser), 'function': 'parse_log_django'}
        with patch.object(proof_module, 'CONTROL_PARSER', parser_pin):
            value = proof_module.inspect_original_tests(root, [self.file], [self.description], control_groups=True)
        case = recipe_tests.DjangoRecipeTests().fixture()
        case.update(dataset_protocol='dataset-v2', source_case_id='django__django-1',
                    base='a'*40, source_record_sha256='b'*64, test_patch_sha256='c'*64,
                    django_upstream_test_apps=['example'], django_test_descriptions=value['descriptions'],
                    django_test_description_groups=value['description_groups'],
                    django_test_provenance='.cache/proof.json', frozen_test_files=[self.file],
                    fail_to_pass=['test_regression (example.test_controls.TestControls)'],
                    pass_to_pass=[self.description],
                    test_targets=[self.file+'::TestControls::'+method for method in ('test_one','test_regression','test_two')])
        value.update(policy=proof_module.CONTROL_GROUP_POLICY, source_case_id=case['source_case_id'],
                     base_commit=case['base'], source_record_sha256=case['source_record_sha256'],
                     test_patch_sha256=case['test_patch_sha256'], apps=['example'])
        write_json(root / '.cache/proof.json', value)
        case['django_test_provenance_sha256'] = sha256(root / '.cache/proof.json')
        return case, value, parser_pin

    def test_default_unique_policy_still_holds_ambiguous_description(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            case, value, _=self.fixture(root)
            self.assertEqual(value['descriptions'], {})
            self.assertEqual(len(value['description_groups'][self.description]), 2)
            with self.assertRaisesRegex(ValueError, 'one frozen test'):
                proof_module.inspect_original_tests(root, case['frozen_test_files'], [self.description])
            self.assertEqual(multicase.django_test_targets(self.description, groups=case['django_test_description_groups']),
                             case['django_test_description_groups'][self.description])

    def test_zero_match_and_duplicate_qualified_definitions_remain_held(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            case, _, _=self.fixture(root)
            with self.assertRaises(ValueError):
                proof_module.inspect_original_tests(root, [self.file], ['Absent control'], control_groups=True)
            file=root/self.file
            file.write_text(file.read_text()+file.read_text())
            with self.assertRaises(ValueError):
                proof_module.inspect_original_tests(root, [self.file], [self.description], control_groups=True)

    def test_proof_case_and_original_members_are_bound_and_never_executed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            case, value, pin=self.fixture(root)
            with patch.multiple('ci_demo.upstream_tests', ROOT=root, CACHE=root/'.cache'), patch.object(
                    proof_module, 'CONTROL_PARSER', pin):
                self.assertEqual(proof_module.verify_sources(case, root), value)
                multicase.validate_case(case)
                altered=deepcopy(case)
                altered['django_test_description_groups'][self.description]=[self.file+'::TestControls::test_one',
                                                                           self.file+'::TestControls::test_regression']
                with self.assertRaisesRegex(ValueError, 'proof differs'):
                    proof_module.proof(altered)
                file=root/self.file
                file.write_text(file.read_text().replace(self.description, 'Different description.'))
                with self.assertRaisesRegex(ValueError, 'changed'):
                    proof_module.verify_sources(case, root)

    def test_parser_pin_and_policy_are_checked(self):
        for field in ('parser_evidence','policy'):
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp)
                case, value, pin=self.fixture(root)
                value[field]='not the declared proof'
                write_json(root/'.cache/proof.json',value)
                case['django_test_provenance_sha256']=sha256(root/'.cache/proof.json')
                with patch.multiple('ci_demo.upstream_tests',ROOT=root,CACHE=root/'.cache'), patch.object(
                        proof_module,'CONTROL_PARSER',pin), self.assertRaises(ValueError):
                    proof_module.proof(case)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            case, _, pin=self.fixture(root)
            (root/'.cache/parser.py').write_text('changed')
            with patch.multiple('ci_demo.upstream_tests',ROOT=root,CACHE=root/'.cache'), patch.object(
                    proof_module,'CONTROL_PARSER',pin), self.assertRaises(ValueError):
                proof_module.proof(case)

    def test_groups_cannot_remove_members_or_enter_f2p_or_omit_proof(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            case, _, pin=self.fixture(root)
            variants=[]
            for nodes in ([],[self.file+'::TestControls::test_one'],
                          [self.file+'::TestControls::test_one']*2,
                          [self.file+'::TestControls::test_'+str(i) for i in range(17)]):
                changed=deepcopy(case);changed['django_test_description_groups']={self.description:nodes};variants.append(changed)
            changed=deepcopy(case);changed['fail_to_pass']=[self.description];variants.append(changed)
            changed=deepcopy(case);changed['test_targets']=case['test_targets'][:1];variants.append(changed)
            changed=deepcopy(case);changed.pop('django_test_provenance');variants.append(changed)
            with patch.multiple('ci_demo.upstream_tests',ROOT=root,CACHE=root/'.cache'), patch.object(
                    proof_module,'CONTROL_PARSER',pin):
                for changed in variants:
                    with self.subTest(changed=changed), self.assertRaises(ValueError):
                        multicase.validate_case(changed)

    def result(self, root, statuses, *, duplicate=False):
        nodes=[self.file+'::TestControls::test_'+name for name in ('one','two')]
        rows=[]
        for name,status in zip(('one','two'),statuses):
            if status is None:continue
            child={'pass':'','fail':'<failure/>','skip':'<skipped/>'}[status]
            rows.append(f'<testcase classname="tests.example.test_controls.TestControls" name="test_{name}">{child}</testcase>')
        if duplicate:rows.append(rows[0])
        (root/'result.xml').write_text('<testsuite>'+''.join(rows)+'</testsuite>')
        return {'junit':'result.xml','django_test_description_groups':{self.description:nodes}}

    def test_group_requires_each_exact_node_pass_not_last_result(self):
        for statuses in (('pass','pass'),('fail','pass'),('pass','fail'),('skip','pass'),('pass','skip'),
                         (None,'pass'),('pass',None)):
            with self.subTest(statuses=statuses), tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);result=self.result(root,statuses)
                ok,rows=multicase.resolve_targets(result,root,[self.description],'pass','django_unittest_pytest')
                self.assertEqual(ok,statuses==('pass','pass'))
                self.assertEqual(rows[0]['source_id'],self.description)
                self.assertEqual(len(rows[0]['members']),2)
                if 'skip' in statuses and None not in statuses:
                    self.assertEqual(rows[0]['observed'],'skip')
                with self.assertRaises(ValueError):
                    multicase.resolve_targets(result,root,[self.description],'fail','django_unittest_pytest')

    def test_duplicate_junit_identity_cannot_mask_a_group_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);result=self.result(root,('pass','pass'),duplicate=True)
            self.assertFalse(multicase.resolve_targets(result,root,[self.description],'pass','django_unittest_pytest')[0])

    def test_fresh_case_expands_controls_without_inheriting_a_template_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);case,_,_=self.fixture(root)
            case.update(dataset='princeton-nlp/SWE-bench',dataset_revision='d'*40,license='BSD-3-Clause')
            row={'instance_id':'django__django-2','repo':'django/django','base_commit':case['base'],
                 'version':'4.2','original_split':'test',
                 'FAIL_TO_PASS':case['fail_to_pass'],'PASS_TO_PASS':case['pass_to_pass']}
            item={'source_case_id':row['instance_id'],'base_commit':case['base'],'role':'validation',
                  'product_files':['package/api.py'],'test_files':[self.file]}
            prepared=swe_intake.make_case(case,row,item,'owned-fresh','e'*64,'f'*64,
                                          django_descriptions={},django_groups=case['django_test_description_groups'])
            self.assertEqual(prepared['test_targets'],case['test_targets'])
            self.assertEqual(prepared['pass_to_pass'],[self.description])
            self.assertEqual(len(prepared['test_targets']),3)
            with self.assertRaises(ValueError):
                swe_intake.make_case(case,row,item,'owned-fresh','e'*64,'f'*64)

    def test_whole_reproduction_keeps_each_control_on_both_roles(self):
        for skip_role in (None,'base','head'):
            with self.subTest(skip_role=skip_role),tempfile.TemporaryDirectory() as tmp:
                root=Path(tmp);case,_,_=self.fixture(root)
                results={}
                for role in ('base','head'):
                    result=self.result(root,('pass','skip' if skip_role==role else 'pass'))
                    text=(root/'result.xml').read_text()
                    failure='<failure message="owned regression"/>' if role=='base' else ''
                    extra=f'<testcase classname="tests.example.test_controls.TestControls" name="test_regression">{failure}</testcase>'
                    (root/(role+'.xml')).write_text(text.replace('</testsuite>',extra+'</testsuite>'))
                    result.update(junit=role+'.xml',exit_code=1 if role=='base' else 0,
                                  timed_out=False,container_removed=True)
                    results[role]=result
                with patch.object(multicase,'prepare_case',return_value={'case_hash':'owned','image_id':'sha256:owned'}), patch.object(
                        multicase,'execute',side_effect=[results['base'],results['head']]),patch.object(
                        multicase,'CACHE',root/'cache'):
                    raw=multicase.reproduce_case(case,root)
                self.assertEqual(raw['historical_supported'],skip_role is None)
                groups=[g for g in raw['source_test_resolution'] if g['set']=='PASS_TO_PASS']
                self.assertEqual([g['role'] for g in groups],['base','head'])
                self.assertTrue(all(len(g['records'][0]['members'])==2 for g in groups))


if __name__=='__main__':
    unittest.main()
