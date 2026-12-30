"""Owned fixture checks for atomic progress writes; never executes dataset code."""
from concurrent.futures import ThreadPoolExecutor
import errno
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo.common import write_json


class AtomicJsonTests(unittest.TestCase):
    def test_transient_windows_share_denial_retries_only_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'progress.json'
            path.write_text('{"old":true}', encoding='utf-8')
            original = Path.replace
            sources = []
            def replace(source, destination):
                sources.append(source)
                if len(sources) < 3:
                    exc = PermissionError(errno.EACCES, 'Fixture sharing denial')
                    exc.winerror = 32
                    raise exc
                return original(source, destination)
            with patch.object(Path, 'replace', replace), patch('ci_demo.common.time.sleep') as sleep:
                write_json(path, {'message': 'tiến độ', 'number': 3})
            self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'message': 'tiến độ', 'number': 3})
            self.assertEqual(sleep.call_count, 2)
            self.assertEqual(len(set(sources)), 1)
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_exhausted_windows_denial_preserves_previous_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'progress.json'
            previous = b'{"old":true}\n'
            path.write_bytes(previous)
            exc = PermissionError(errno.EACCES, 'Fixture access denial')
            exc.winerror = 5
            with patch.object(Path, 'replace', side_effect=exc) as replace, patch('ci_demo.common.time.sleep'):
                with self.assertRaises(PermissionError):
                    write_json(path, {'new': True})
            self.assertGreater(replace.call_count, 1)
            self.assertLessEqual(replace.call_count, 8)
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_non_windows_or_disk_errors_are_not_retried(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'progress.json'
            for exc in (PermissionError(errno.EACCES, 'Not a Windows sharing error'),
                        OSError(errno.ENOSPC, 'Fixture full disk')):
                with self.subTest(exc=exc), patch.object(Path, 'replace', side_effect=exc) as replace, \
                        patch('ci_demo.common.time.sleep') as sleep:
                    with self.assertRaises(OSError):
                        write_json(path, {'x': 1})
                    replace.assert_called_once()
                    sleep.assert_not_called()
                self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_concurrent_writers_use_distinct_temps_and_leave_complete_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'progress.json'
            original = Path.replace
            sources = []
            def replace(source, destination):
                sources.append(source)
                return original(source, destination)
            values = [{'writer': i, 'payload': str(i) * 1000} for i in range(20)]
            with patch.object(Path, 'replace', replace), ThreadPoolExecutor(max_workers=4) as executor:
                list(executor.map(lambda value: write_json(path, value), values))
            self.assertIn(json.loads(path.read_text(encoding='utf-8')), values)
            self.assertEqual(len(set(sources)), 20)
            self.assertEqual(list(Path(tmp).iterdir()), [path])


if __name__ == '__main__':
    unittest.main()
