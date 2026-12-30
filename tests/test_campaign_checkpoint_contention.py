"""Owned control-plane fixtures: ledger snapshot contention must not orphan a source worker."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from ci_demo.common import read_json, write_json, sha256
from ci_demo.data_study import DataStudy
from tests import test_collection_campaign as fixtures


class CampaignCheckpointContentionTests(unittest.TestCase):
    def run_controller(self, root, checkpoint):
        controller, campaign_path = fixtures.CampaignTests().fixture(root)
        # The checkpoint branch intentionally applies to DataStudy, not pilot mocks.
        controller.study.__class__ = DataStudy
        attempt = {'id': 'owned-contention', 'job': {'manifest': 'data-manifests/campaign.json',
                   'sha256': sha256(campaign_path), 'implementation': {}}}
        write_json(controller.active, attempt)
        write_json(controller.progress_path(attempt), {'status': 'starting'})
        controller.collection = Mock()
        controller.collection.launch.side_effect = [
            {'status': 'starting', 'pid': 123}, {'status': 'completed'}, {'status': 'completed'}]
        summary = root/'owned-summary.json'
        write_json(summary, {'fixture': True})
        controller.collection.status.return_value = {
            'worker_live': False, 'progress': {'status': 'completed', 'summary': str(summary)}}
        controller.prepare_review_packets = Mock(return_value=[])
        with patch('ci_demo.collection_campaign.ROOT', root), \
                patch('ci_demo.collection_campaign.implementation_hashes', return_value={}), \
                patch('ci_demo.collection_checkpoint.write_checkpoint', side_effect=checkpoint):
            controller.run(attempt['id'])
        return controller, read_json(controller.progress_path(attempt))

    def test_transient_busy_snapshot_keeps_child_tracking_and_retries_at_next_boundary(self):
        with TemporaryDirectory() as temporary:
            calls = []

            def checkpoint(study):
                calls.append(1)
                if len(calls) == 2:
                    raise RuntimeError('Checkpoint deferred because ledger is busy; previous snapshot retained')
                return 'owned-checkpoint.json'

            controller, result = self.run_controller(Path(temporary), checkpoint)
            self.assertEqual(result['status'], 'queue_completed')
            self.assertEqual(len(result['completed_batches']), 1)
            controller.prepare_review_packets.assert_called_once()
            self.assertGreater(len(calls), 2)
            self.assertNotIn('checkpoint_deferred', result)

    def test_busy_snapshot_retains_previous_bytes_and_reports_deferred_without_replay(self):
        with TemporaryDirectory() as temporary:
            root = Path(temporary)
            prior = root/'data-manifests/dataset-v2-checkpoint.json'
            write_json(prior, {'owned': 'last complete snapshot'})
            before = sha256(prior)

            def checkpoint(study):
                raise RuntimeError('Checkpoint deferred because ledger is busy; previous snapshot retained')

            controller, result = self.run_controller(root, checkpoint)
            self.assertEqual(result['status'], 'queue_completed')
            self.assertTrue(result['checkpoint_deferred'])
            self.assertEqual(sha256(prior), before)
            self.assertEqual(controller.collection.launch.call_count, 3)
            controller.prepare_review_packets.assert_called_once()

    def test_other_checkpoint_failures_remain_fatal(self):
        with TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(RuntimeError, 'owned corrupted ledger'):
                self.run_controller(Path(temporary), Mock(side_effect=RuntimeError('owned corrupted ledger')))
