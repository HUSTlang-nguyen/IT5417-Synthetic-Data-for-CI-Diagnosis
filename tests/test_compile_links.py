"""Owned archive fixtures, executed only in Docker; never follow source links."""
import io
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import Mock, patch

from ci_demo import compilation, multicase
from ci_demo.common import read_json
from tests import test_compilation as compilation_fixtures


class CompileLinkTests(unittest.TestCase):
    def entries(self, target='../pkg/cli.js'):
        source = tarfile.TarInfo('module.py')
        link = tarfile.TarInfo('node_modules/.bin/tool')
        link.type, link.linkname = tarfile.SYMTYPE, target
        return source, link

    def test_missing_internal_target_preserved_only_with_explicit_option(self):
        source, link = self.entries()
        archive = Mock(getmembers=lambda: [source, link])
        with self.assertRaisesRegex(ValueError, 'Missing target'):
            multicase.archive_links(archive)
        self.assertEqual(multicase.archive_links(archive, allow_dangling=True),
                         {'node_modules/.bin/tool': '../pkg/cli.js'})

    def test_escape_absolute_cycle_nested_members_and_special_files_still_rejected(self):
        for target in ('../../../outside', '/etc/passwd', 'C:/secrets', 'tool'):
            source, link = self.entries(target)
            with self.subTest(target=target), self.assertRaises(ValueError):
                multicase.archive_links(Mock(getmembers=lambda: [source, link]), allow_dangling=True)
        source, link = self.entries()
        child = tarfile.TarInfo('node_modules/.bin/tool/child.py')
        with self.assertRaises(ValueError):
            multicase.archive_links(Mock(getmembers=lambda: [source, link, child]), allow_dangling=True)
        link.type = tarfile.LNKTYPE
        with self.assertRaises(ValueError):
            multicase.archive_links(Mock(getmembers=lambda: [source, link]), allow_dangling=True)

    def test_export_keeps_exact_link_data_and_never_creates_host_symlink(self):
        raw = io.BytesIO()
        source, link = self.entries()
        data = b'# Owned inert source\n'
        source.size = len(data)
        with tarfile.open(fileobj=raw, mode='w') as archive:
            archive.addfile(source, io.BytesIO(data))
            archive.addfile(link)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            revision = 'a' * 40
            with patch.object(multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}), \
                    patch.object(multicase.subprocess, 'check_output', side_effect=[revision + '\n', raw.getvalue()]):
                actual = multicase.export_commit(root / 'repo', revision, root / 'out', root, 'base', None,
                                                allow_dangling_links=True)
            self.assertEqual((root / 'out/module.py').read_bytes(), data)
            self.assertEqual(read_json(root / 'base-source-links.json'), actual)
            self.assertEqual(actual['node_modules/.bin/tool'], '../pkg/cli.js')
            self.assertFalse((root / 'out/node_modules/.bin/tool').is_symlink())
            self.assertFalse((root / 'out/node_modules/.bin/tool').exists())

    def test_option_cannot_enable_runtime_project_install_or_dependency_execution(self):
        for replacement in ({'local_compilation_check': False}, {'install_project': True},
                            {'dependencies': ['requests==2.32.3']}, {'dataset_protocol': 'other'},
                            {'compile_allow_dangling_links': False}):
            case = {'compile_allow_dangling_links': True, 'local_compilation_check': True,
                    'dataset_protocol': 'dataset-v2', 'install_project': False, 'dependencies': []}
            case.update(replacement)
            with self.subTest(replacement=replacement), self.assertRaisesRegex(ValueError, 'compilation-only'):
                multicase.validate_case(case)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case, _ = compilation_fixtures.CompilationTests().fixture(root)
            case['compile_allow_dangling_links'] = True
            with patch.object(compilation, 'ROOT', root, create=True), \
                    patch('ci_demo.upstream_tests.ROOT', root), patch('ci_demo.upstream_tests.CACHE', root / '.cache'):
                multicase.validate_case(case)


if __name__ == '__main__':
    unittest.main()
