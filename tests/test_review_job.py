from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from ci_demo.review_job import validate_rows, recorded_artifact_hashes


class ReviewJobTests(unittest.TestCase):
    def test_assessment_hash_binding_covers_raw_logs_and_declared_harness_without_a_verdict(self):
        from ci_demo.common import sha256
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            names = ['manifest.json', 'license-evidence.json', 'configuration-harness.json',
                     'base.txt', 'base.err', 'base.xml', 'head.txt', 'head.err', 'head.xml']
            for name in names:
                (root / name).write_text(name)
            raw = {'source': {'local_configuration_check': True},
                   **{role: {'stdout': role+'.txt', 'stderr': role+'.err', 'junit': role+'.xml'}
                      for role in ('base', 'head')}}
            bound = recorded_artifact_hashes(root, raw)
            self.assertEqual(bound, {name: sha256(root / name) for name in names})
            (root / 'head.xml').write_text('changed')
            self.assertNotEqual(recorded_artifact_hashes(root, raw), bound)
            raw['base']['stdout'] = '../escape.txt'
            with self.assertRaises(ValueError):
                recorded_artifact_hashes(root, raw)

    def test_current_exporter_still_matches_the_frozen_v5_source_inventory(self):
        from ci_demo.common import ROOT, read_json, sha256
        spec = read_json(ROOT / 'data-manifests/dataset-v2-input-protocol-v5.json')
        for filename, digest in spec['source_sha256'].items():
            with self.subTest(filename=filename):
                self.assertEqual(sha256(ROOT / filename), digest)

    def row(self):
        return {'run_id': 'reproduce-20261221T000001Z', 'source_case_id': 'aidev-1',
                'role': 'train', 'manifest_sha256': 'a'*64}

    def test_invalid_or_duplicate_identities_fail_before_any_container(self):
        row = self.row()
        self.assertEqual(validate_rows({'records': [row]}), [row])
        for rows in ([row, row], [], [row]*21, [{**row, 'run_id': '../escape'}],
                     [{**row, 'source_case_id': '../../escape'}], [{**row, 'role': 'development'}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                validate_rows({'records': rows})

    def test_no_technical_review_can_imply_gold_or_training_approval(self):
        row = self.row()
        row['assessment'] = {'gold': 'pending', 'human_confirmation': 'pending', 'training_eligibility': 'pending'}
        validate_rows({'records': [row]})
        for key in row['assessment']:
            changed = deepcopy(row)
            changed['assessment'][key] = 'approved'
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'cannot approve'):
                validate_rows({'records': [changed]})
