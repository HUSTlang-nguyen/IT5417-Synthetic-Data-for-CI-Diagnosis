"""Pinned parser evidence is read-only data, not executable metadata."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo.common import sha256
from ci_demo.review_job import metadata_file_allowed


class ReviewParserMountTests(unittest.TestCase):
    def test_only_pinned_python_file_is_admitted_and_not_executed(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'parser.py'
            source.write_text('raise RuntimeError("never execute evidence")\n')
            pin = {'path': '.cache/parser.py', 'sha256': sha256(source)}
            with patch('ci_demo.django_test_proof.CONTROL_PARSER', pin):
                self.assertTrue(metadata_file_allowed('.cache/parser.py', source))
                self.assertFalse(metadata_file_allowed('.cache/unrelated.py', source))
                source.write_text('changed\n')
                with self.assertRaisesRegex(ValueError, 'hash/path mismatch'):
                    metadata_file_allowed('.cache/parser.py', source)

    def test_prior_data_suffixes_remain_allowed(self):
        for suffix in ('.json', '.patch', '.txt', '.whl'):
            self.assertTrue(metadata_file_allowed('.cache/fixture' + suffix,
                                                  Path('fixture' + suffix)))


if __name__ == '__main__':
    unittest.main()
