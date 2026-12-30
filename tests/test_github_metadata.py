import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError

from ci_demo.common import write_json, sha256
from ci_demo.github_metadata import checked_items, container_main, screen


class GithubMetadataTests(unittest.TestCase):
    def fixture(self, root):
        source = {'id':1,'number':2,'repo_url':'https://api.github.com/repos/owner/repo',
                  'merged_at':'2025-01-01T01:02:03Z','title':'Original title','agent':'source metadata'}
        projection = root/'.cache/projection.json'
        write_json(projection,{'records':[{'source_projection':source}]})
        item = {'id':1,'number':2,'repo_url':source['repo_url'],'row_idx':0,'proposed_role':'train',
                'source_projection':{'path':'.cache/projection.json','sha256':sha256(projection)}}
        return {'schema':'aidev-metadata-worklist-v1','selected':[item]},source

    def row(self, identity=1):
        return {'dataset_id':identity,'repo':'owner/repo','pr':2,'proposed_role':'train',
                'merged_at':'2025-01-01T01:02:03Z','source_record_sha256':'a'*64}

    def test_original_projection_hash_identity_and_timestamp_are_preserved(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp);worklist,source = self.fixture(root)
            result = checked_items(worklist,root,root/'.cache',sha256)
            self.assertEqual(result[0][1],source)
            self.assertEqual(result[0][1]['merged_at'],'2025-01-01T01:02:03Z')
            for change in ({'id':3},{'number':9},{'repo_url':'https://api.github.com/repos/other/repo'},
                           {'proposed_role':'test-and-train'}):
                with self.subTest(change=change),self.assertRaises(ValueError):
                    checked_items({**worklist,'selected':[{**worklist['selected'][0],**change}]},root,root/'.cache',sha256)
            (root/'.cache/projection.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'hash/path'):
                checked_items(worklist,root,root/'.cache',sha256)

    def test_duplicate_empty_or_oversized_worklist_rejected_before_http(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp);worklist,_ = self.fixture(root)
            for rows in ([],worklist['selected']*2,worklist['selected']*41):
                with self.subTest(length=len(rows)),self.assertRaises(ValueError):
                    checked_items({**worklist,'selected':rows},root,root/'.cache',sha256)

    def test_container_entrypoint_rejects_host_without_reading_credentials(self):
        with patch('ci_demo.github_metadata.sys.platform','win32'),patch('sys.stdin') as stdin:
            with self.assertRaisesRegex(ValueError,'isolated input mount'):
                container_main()
            stdin.readline.assert_not_called()

    def test_http_success_keeps_raw_hashes_and_never_persists_token(self):
        bodies = [json.dumps({'full_name':'owner/repo','private':False,'fork':False,
                              'license':{'spdx_id':'MIT'}}).encode(),
                  json.dumps({'base':{'sha':'a'*40},'head':{'sha':'b'*40},'changed_files':1,
                              'merged_at':self.row()['merged_at']}).encode(),
                  json.dumps([{'filename':'package.py'}]).encode()]
        opener = Mock();opener.open.side_effect = [io.BytesIO(body) for body in bodies]
        with TemporaryDirectory() as tmp,patch('urllib.request.build_opener',return_value=opener) as build:
            out = Path(tmp);result = screen([self.row()],out,'fixture-secret-token')
            self.assertEqual(result['attempted'],1)
            row = result['results'][0]
            self.assertEqual(row['decision'],'candidate_requires_causal_harness_and_pinned_license_review')
            for binding in row['artifacts'].values():
                self.assertEqual(sha256(out/binding['path']),binding['sha256'])
            self.assertIsNone(build.call_args.args[0].redirect_request(None,None,None,None,None,None))
            for call in opener.open.call_args_list:
                self.assertTrue(call.args[0].full_url.startswith('https://api.github.com/repos/owner/repo'))
                self.assertEqual(call.kwargs['timeout'],25)
            for path in out.rglob('*.json'):
                self.assertNotIn('fixture-secret-token',path.read_text())

    def test_rate_limit_stops_after_first_identity_without_retry(self):
        opener = Mock();opener.open.side_effect = HTTPError('https://api.github.com/repos/owner/repo',429,'rate limit',{},None)
        with TemporaryDirectory() as tmp,patch('urllib.request.build_opener',return_value=opener):
            result = screen([self.row(),self.row(2)],Path(tmp),'fixture-token')
            self.assertEqual(result['attempted'],1)
            self.assertEqual(result['unattempted'],1)
            self.assertIn('429',result['stop'])
            self.assertEqual(opener.open.call_count,1)

    def test_path_or_resource_injection_rejected_before_http(self):
        with TemporaryDirectory() as tmp,patch('urllib.request.build_opener') as build:
            for change in ({'repo':'owner/../secret'},{'repo':'other.example/repo?token=x'},{'pr':-1}):
                with self.subTest(change=change),self.assertRaises(ValueError):
                    screen([{**self.row(),**change}],Path(tmp),'fixture-token')
            build.return_value.open.assert_not_called()
