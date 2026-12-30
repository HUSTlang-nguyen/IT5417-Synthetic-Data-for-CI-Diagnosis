from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from ci_demo import environment_correction as correction
from ci_demo.common import read_json, write_json, sha256


class PermissionTests(unittest.TestCase):
    def fixture(self, root):
        parent = {'case_id': 'parent', 'source_case_id': 'source', 'repo_url': 'https://github.com/owner/repo',
                  'base': 'a'*40, 'head': 'b'*40, 'fail_to_pass': ['test_failure'], 'pass_to_pass': ['test_control'],
                  'test_patch_sha256': 'c'*64, 'repair_patch_sha256': 'd'*64}
        child = {**parent, 'case_id': 'child', 'profile_parent_case_id': 'parent', 'environment_correction': 'Owned proof'}
        run = 'reproduce-20260101T000000Z'
        paths = {'case_sha256': root/'cases/child/case.json', 'parent_case_sha256': root/'cases/parent/case.json',
                 'parent_manifest_sha256': root/'runs'/run/'manifest.json', 'evidence_sha256': root/'docs/evidence/proof.json'}
        write_json(paths['case_sha256'], child); write_json(paths['parent_case_sha256'], parent)
        write_json(paths['parent_manifest_sha256'], {'status':'environment_error', 'finished_at':'fixture', 'source':parent})
        write_json(paths['evidence_sha256'], {'owned_fixture':'passed'})
        permission = {key:sha256(path) for key,path in paths.items()}
        permission.update(parent_case_id='parent', parent_run_id=run, evidence_path='docs/evidence/proof.json')
        hold = {'error':'retained original failure', 'correction_permissions':{'child':permission}}
        records = {'real-parent':{'status':'finished','artifacts':{'case_id':'parent','source_case_id':'source','run_id':run}}}
        return {'case_id':'child','source_case_id':'source','repo':'owner/repo'}, hold, records, paths

    def test_exact_permission_keeps_original_repository_hold_and_denies_fresh_profile(self):
        with TemporaryDirectory() as tmp, patch.object(correction, 'ROOT', Path(tmp)):
            row,hold,records,_ = self.fixture(Path(tmp)); original=deepcopy(hold)
            self.assertTrue(correction.held_profile_allowed(row,hold,records))
            self.assertEqual(hold,original)
            self.assertFalse(correction.held_profile_allowed({**row,'case_id':'fresh'},hold,records))

    def test_unknown_parent_or_already_allocated_second_profile_cannot_be_replayed(self):
        with TemporaryDirectory() as tmp, patch.object(correction, 'ROOT', Path(tmp)):
            row,hold,records,_=self.fixture(Path(tmp))
            records['real-parent']['status']='unknown'
            self.assertFalse(correction.held_profile_allowed(row,hold,records))
            records['real-parent']['status']='finished'
            records['real-other']={'status':'unknown','artifacts':{'source_case_id':'source'}}
            self.assertFalse(correction.held_profile_allowed(row,hold,records))

    def test_changed_evidence_or_tests_cannot_bypass_the_hold(self):
        with TemporaryDirectory() as tmp, patch.object(correction, 'ROOT', Path(tmp)):
            row,hold,records,paths=self.fixture(Path(tmp))
            write_json(paths['evidence_sha256'], {'tampered':True})
            with self.assertRaisesRegex(ValueError,'hash changed'):
                correction.held_profile_allowed(row,hold,records)
            hold['correction_permissions']['child']['evidence_sha256']=sha256(paths['evidence_sha256'])
            child=read_json(paths['case_sha256']); child['pass_to_pass']=[]; write_json(paths['case_sha256'],child)
            hold['correction_permissions']['child']['case_sha256']=sha256(paths['case_sha256'])
            self.assertFalse(correction.held_profile_allowed(row,hold,records))

    def test_unsafe_lineage_and_wrong_parent_are_rejected(self):
        with TemporaryDirectory() as tmp, patch.object(correction, 'ROOT', Path(tmp)):
            row,hold,records,paths=self.fixture(Path(tmp))
            hold['correction_permissions']['child']['parent_case_id']='../escape'
            with self.assertRaisesRegex(ValueError,'Unsafe'):
                correction.held_profile_allowed(row,hold,records)
