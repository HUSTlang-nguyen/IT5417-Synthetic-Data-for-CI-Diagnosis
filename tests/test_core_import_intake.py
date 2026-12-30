"""Owned control-plane failures; no subject source, packages or model calls."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from ci_demo import core_import_intake as intake
from ci_demo.common import read_json, sha256, write_json


class CoreIntakeTests(unittest.TestCase):
    def study(self, root, status):
        manifest = root/'study/manifest.json'
        write_json(manifest, {'operations': {'prepare-owned': {'status': status, 'result': {'case': 'immutable'}}}})
        return SimpleNamespace(manifest=manifest, folder=manifest.parent, finish=Mock())

    def test_reserved_failure_is_committed_once(self):
        with TemporaryDirectory() as temporary:
            study = self.study(Path(temporary), 'reserved')
            intake.record_preparation_error(study, 'prepare-owned', 'owned', RuntimeError('owned failure'))
            study.finish.assert_called_once_with('prepare-owned', 'failed', error='owned failure')

    def test_dispatch_failure_preserves_committed_preparation_and_existing_case(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary); study = self.study(root, 'finished')
            case = root/'cases/owned/case.json'; write_json(case, {'source': 'owned unchanged'})
            before = (sha256(study.manifest), sha256(case))
            intake.record_preparation_error(study, 'prepare-owned', 'owned', RuntimeError('owned spawn failed'))
            study.finish.assert_not_called()
            self.assertEqual((sha256(study.manifest), sha256(case)), before)
            receipt = study.folder/'collection/owned-post-preparation-error.json'
            self.assertEqual(read_json(receipt)['preparation_status'], 'finished')
            with self.assertRaisesRegex(ValueError, 'not be overwritten'):
                intake.record_preparation_error(study, 'prepare-owned', 'owned', RuntimeError('second attempt'))
            self.assertEqual((sha256(study.manifest), sha256(case)), before)

    def test_cli_admission_is_bounded_and_proof_filename_cannot_escape(self):
        import sys
        with TemporaryDirectory() as temporary:
            root = Path(temporary); path = root/'data-manifests/admission.json'
            value = {'schema': 'verified-core-import-intake-v1', 'name': 'owned',
                'software_operation': 'software-owned-fixture', 'sources': {
                    '123': {'inspection_sha256': 'a'*64, 'proof': 'proof.json'}}}
            with patch.object(intake, 'ROOT', root), patch.object(sys, 'argv', ['owned', '--admission', 'data-manifests/admission.json']):
                write_json(path, value)
                self.assertEqual(intake.read_admission()['_sha256'], sha256(path))
                for change in ('escape', 'empty_sources', 'name', 'hash'):
                    bad = deepcopy(value)
                    if change == 'escape': bad['sources']['123']['proof'] = '../../outside.json'
                    elif change == 'empty_sources': bad['sources'] = {}
                    elif change == 'name': bad['name'] = '../outside'
                    else: bad['sources']['123']['inspection_sha256'] = 'not-a-hash'
                    write_json(path, bad)
                    with self.subTest(change=change), self.assertRaises(ValueError):
                        intake.read_admission()
