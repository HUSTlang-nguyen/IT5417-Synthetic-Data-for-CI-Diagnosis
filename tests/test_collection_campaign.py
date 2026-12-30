from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from ci_demo.collection_campaign import Campaign
from ci_demo.common import read_json, write_json, sha256, now


class CampaignTests(unittest.TestCase):
    def test_deferred_intake_options_and_prerequisite_identities_are_bounded(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); controller, path = self.fixture(root)
            value = read_json(path)
            intake = {'recipe':'swe-reference', 'name':'after', 'limit':8, **value['plans'][0]}
            value.update(defer_intakes=True, intakes=[intake])
            with patch('ci_demo.collection_campaign.ROOT', root):
                write_json(path, value); controller.validate(path)
                for changed in ({'defer_intakes':1}, {'defer_intakes':True,'plans':[]},
                                {'defer_intakes':True,'intakes':[]}):
                    write_json(path, {**value, **changed})
                    with self.subTest(changed=changed), self.assertRaises(ValueError):
                        controller.validate(path)
                for ids in ('profile', ['same','same'], ['../escape'], ['case'+str(i) for i in range(9)]):
                    write_json(path, {**value, 'intakes':[{**intake,'requires_strict_profiles':ids}]})
                    with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, 'prerequisites'):
                        controller.validate(path)

    def test_intake_requires_both_strict_and_head_pass_and_rechecks_metadata_hash(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); controller, path = self.fixture(root)
            intake = {'recipe':'swe-reference', 'name':'after', 'limit':8,
                      'requires_strict_profiles':['parent'], **read_json(path)['plans'][0]}
            for status, strict, head in [('reserved',True,True), ('unknown',True,True),
                                         ('finished',False,True), ('finished',True,False)]:
                write_json(controller.study.manifest, {'operations':{'real-parent':{
                    'stage':'real_reproduction','status':status,'artifacts':{'case_id':'parent'},
                    'result':{'historical_supported':strict,'head_passed':head}}}})
                with patch('ci_demo.collection_campaign.ROOT', root), patch('ci_demo.swe_intake.prepare') as prepare:
                    self.assertTrue(controller.prepare_intake(intake)['deferred'])
                    prepare.assert_not_called()
            write_json(root/intake['path'], {'changed':True})
            with patch('ci_demo.collection_campaign.ROOT', root), self.assertRaisesRegex(ValueError, 'changed before execution'):
                controller.prepare_intake(intake)

    def test_deferred_intake_runs_after_plans_and_uses_the_completed_strict_operation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); controller, path = self.fixture(root)
            value = read_json(path)
            intake = {'recipe':'swe-reference','name':'after','limit':8,
                      'requires_strict_profiles':['parent'], **value['plans'][0]}
            value.update(defer_intakes=True,intakes=[intake]);write_json(path,value)
            new_plan = root/'data-manifests/c.json';write_json(new_plan,{'fixture':'new'})
            attempt = {'id':'one','job':{'manifest':'data-manifests/campaign.json',
                'sha256':sha256(path),'implementation':{}}}
            write_json(controller.active,attempt)
            write_json(controller.progress_path(attempt),{'status':'starting'})
            controller.collection = Mock()
            controller.collection.status.return_value = {'worker_live':False,'progress':{'status':'completed'}}
            calls = []
            def launch(plan, *_):
                calls.append(plan)
                if plan.endswith('/b.json'):
                    write_json(controller.study.manifest, {'operations':{'real-parent':{
                        'stage':'real_reproduction','status':'finished','artifacts':{'case_id':'parent'},
                        'result':{'historical_supported':True,'head_passed':True}}}})
                return {'status':'completed'}
            def prepare(*_):
                self.assertEqual(calls,['data-manifests/a.json','data-manifests/b.json'])
                return {'plan':'data-manifests/c.json','plan_sha256':sha256(new_plan)}
            controller.collection.launch.side_effect = launch
            with patch('ci_demo.collection_campaign.ROOT',root), \
                    patch('ci_demo.collection_campaign.implementation_hashes',return_value={}), \
                    patch('ci_demo.swe_intake.prepare',side_effect=prepare):
                controller.run('one')
            self.assertEqual(calls,['data-manifests/a.json','data-manifests/b.json','data-manifests/c.json'])
            self.assertEqual(read_json(controller.progress_path(attempt))['status'],'queue_completed')

    def test_failed_prerequisite_keeps_new_intake_unattempted(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); controller, path = self.fixture(root)
            value = read_json(path)
            value.update(defer_intakes=True,intakes=[{'recipe':'swe-reference','name':'after','limit':8,
                'requires_strict_profiles':['missing-parent'], **value['plans'][0]}]);write_json(path,value)
            attempt = {'id':'one','job':{'manifest':'data-manifests/campaign.json',
                'sha256':sha256(path),'implementation':{}}}
            write_json(controller.active,attempt);write_json(controller.progress_path(attempt),{'status':'starting'})
            controller.collection = Mock()
            controller.collection.status.return_value = {'worker_live':False,'progress':{'status':'completed'}}
            controller.collection.launch.return_value = {'status':'completed'}
            with patch('ci_demo.collection_campaign.ROOT',root), \
                    patch('ci_demo.collection_campaign.implementation_hashes',return_value={}), \
                    patch('ci_demo.swe_intake.prepare') as prepare:
                controller.run('one')
            prepare.assert_not_called()
            self.assertEqual(controller.collection.launch.call_count,2)
            self.assertEqual(read_json(controller.progress_path(attempt))['prerequisite_result']['unmet_strict_profiles'],['missing-parent'])

    def test_django_recipe_is_pinned_and_bounded_to_eight_metadata_cases(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, path = self.fixture(root)
            value = read_json(path)
            value['intakes'] = [{'recipe': 'django-reference', 'name': 'django4', 'limit': 4,
                                 'path': value['plans'][0]['path'], 'sha256': value['plans'][0]['sha256']}]
            write_json(path, value)
            with patch('ci_demo.collection_campaign.ROOT', root):
                self.assertEqual(controller.validate(path)[1]['intakes'][0]['limit'], 4)
                value['intakes'][0]['limit'] = 9
                write_json(path, value)
                with self.assertRaisesRegex(ValueError, 'bounded intake'):
                    controller.validate(path)

    def fixture(self, root):
        study = Mock()
        study.folder = root / 'study'
        study.manifest = study.folder / 'manifest.json'
        write_json(study.manifest, {'operations': {}})
        campaign = Campaign(study)
        path = root / 'data-manifests/campaign.json'
        plans = []
        for name in ('a', 'b'):
            plan = root / ('data-manifests/' + name + '.json')
            write_json(plan, {'fixture': True})
            plans.append({'path': plan.relative_to(root).as_posix(), 'sha256': sha256(plan)})
        write_json(path, {'schema': 'collection-campaign-v1', 'study_run_id': 'study',
                          'batch_size': 40, 'plans': plans})
        return campaign, path

    def test_repository_breaker_needs_two_distinct_sources_and_survives_resume(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, _ = self.fixture(root)
            signature = {'repo': 'https://github.com/a/b', 'error': 'docker-build: 1, timeout=False'}
            def row(source):
                return {'reserved_at': '2026-01-01T00:00:00+00:00', 'status': 'finished',
                        'artifacts': {'source_case_id': source}, 'result': {'infrastructure_failure': signature}}
            state = {'operations': {'one': row('same'), 'retry': row('same')}}
            write_json(controller.study.manifest, state)
            job = {'created_at': '2026-01-01T06:59:00+07:00'}
            self.assertFalse(controller.update_infrastructure_holds(job))
            state['operations']['two'] = row('different')
            write_json(controller.study.manifest, state)
            held = controller.update_infrastructure_holds(job)
            self.assertIn('https://github.com/a/b', held)
            write_json(controller.study.manifest, {'operations': {}})
            self.assertIn('https://github.com/a/b', controller.update_infrastructure_holds(job))

    def test_batch_bounds_hashes_and_duplicate_plans(self):
        for change in ({'batch_size': 41}, {'batch_size': True}, {'batch_size': 40.0}, {'study_run_id': 'other'}):
            with self.subTest(change=change), TemporaryDirectory() as tmp:
                root = Path(tmp)
                controller, path = self.fixture(root)
                value = read_json(path)
                value.update(change)
                write_json(path, value)
                with patch('ci_demo.collection_campaign.ROOT', root), self.assertRaises(ValueError):
                    controller.validate(path)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, path = self.fixture(root)
            value = read_json(path)
            value['plans'].append(value['plans'][0])
            write_json(path, value)
            with patch('ci_demo.collection_campaign.ROOT', root), self.assertRaisesRegex(ValueError, 'duplicated'):
                controller.validate(path)

    def test_intake_allows_only_the_fixed_recipe_and_pinned_metadata(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, path = self.fixture(root)
            value = read_json(path)
            value['intakes'] = [{'recipe': 'arbitrary-command', 'path': value['plans'][0]['path'],
                                  'sha256': value['plans'][0]['sha256'], 'name': 'one', 'limit': 8}]
            write_json(path, value)
            with patch('ci_demo.collection_campaign.ROOT', root):
                with self.assertRaisesRegex(ValueError, 'bounded intake'):
                    controller.validate(path)
                value['intakes'][0]['recipe'] = 'compilation'
                write_json(path, value)
                self.assertEqual(controller.validate(path)[1]['intakes'][0]['limit'], 8)

    def test_controller_advances_prepared_plans_and_never_claims_dataset_complete(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, path = self.fixture(root)
            attempt = {'id': 'one', 'started_at': now(), 'job': {'manifest': 'data-manifests/campaign.json',
                       'sha256': sha256(path), 'implementation': {'fixture': 'unchanged'}}}
            write_json(controller.active, attempt)
            write_json(controller.progress_path(attempt), {'status': 'starting', 'completed_batches': []})
            controller.collection = Mock()
            controller.collection.status.return_value = {'worker_live': False, 'progress': {'status': 'completed'}}
            controller.collection.launch.side_effect = [{'status': 'starting'}, {'status': 'completed'},
                                                        {'status': 'starting'}, {'status': 'completed'}]
            with patch('ci_demo.collection_campaign.ROOT', root), \
                    patch('ci_demo.collection_campaign.implementation_hashes', return_value={'fixture': 'unchanged'}):
                controller.run('one')
            progress = read_json(controller.progress_path(attempt))
            self.assertEqual(progress['status'], 'queue_completed')
            self.assertEqual(controller.collection.launch.call_count, 4)
            self.assertEqual(controller.collection.refresh_reviews.call_count, 2)

    def test_unrelated_worker_is_not_adopted(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, path = self.fixture(root)
            attempt = {'id': 'one', 'job': {'manifest': 'data-manifests/campaign.json',
                       'sha256': sha256(path), 'implementation': {}}}
            write_json(controller.active, attempt)
            write_json(controller.progress_path(attempt), {'status': 'starting'})
            controller.collection = Mock()
            controller.collection.status.return_value = {'worker_live': True, 'plan': 'unrelated.json'}
            with patch('ci_demo.collection_campaign.ROOT', root), \
                    patch('ci_demo.collection_campaign.implementation_hashes', return_value={}), \
                    self.assertRaisesRegex(RuntimeError, 'unrelated'):
                controller.run('one')
            controller.collection.launch.assert_not_called()
