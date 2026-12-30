from pathlib import Path
from contextlib import ExitStack
import subprocess
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ci_demo.common import write_json, sha256, read_json
from ci_demo.compilation_intake import saved_inputs, pinned_license_family, license_hold_resolution
from ci_demo.multicase import license_filename, pinned_license


class IntakeTests(unittest.TestCase):
    def test_metadata_preparation_with_real_owned_git_objects_and_no_network(self):
        from ci_demo import compilation_intake, source_roles, upstream_tests, multicase
        with TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp)
            original = root / 'original'; original.mkdir()
            real_run = subprocess.run
            def git(*args):
                return real_run(['git', '-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
                                 '-C', str(original), *args], check=True, capture_output=True).stdout.decode().strip()
            git('init', '-q')
            (original / 'LICENSE').write_text('MIT License\nPermission is hereby granted, free of charge, to any person obtaining a copy.\n')
            (original / 'pyproject.toml').write_text('[project]\nname = "owned-fixture"\n')
            git('add', '.'); git('commit', '-qm', 'owned base')
            base = git('rev-parse', 'HEAD')
            (original / 'pyproject.toml').write_text('[project]\nname = "owned-fixture"\nversion = "1.0"\n')
            git('commit', '-qam', 'owned repair')
            head = git('rev-parse', 'HEAD')
            item, folder = self.fixture(root)
            item.update(base=base, head=head, proposed_role='train', license_spdx_hint='MIT')
            values = {'pr': read_json(folder / 'pr.json'), 'repo': read_json(folder / 'repo.json'),
                      'files': [{'filename': 'pyproject.toml', 'status': 'modified',
                                 'sha': git('rev-parse', 'HEAD:pyproject.toml')}]}
            values['pr']['base'].update(sha=base, repo={'full_name':'a/b', 'fork':False})
            values['pr']['head']['sha'] = head
            values['repo']['size'] = 1
            for name, value in values.items():
                write_json(folder / (name + '.json'), value)
                item['artifacts'][name]['sha256'] = sha256(folder / (name + '.json'))
            source = root / 'data-manifests/screen.json'
            write_json(source, {'results':[item]})
            cohort = root / 'data-manifests/cohort.json'
            write_json(cohort, {'repo_roles':{}, 'selected':[], 'source_revision':'fixture'})
            manifest = root / 'study/manifest.json'
            write_json(manifest, {'operations':{}, 'source_role_lock':{
                'path':'data-manifests/cohort.json', 'sha256':sha256(cohort)}})
            def reserve(operation, stage, **kwargs):
                state = read_json(manifest); state['operations'][operation] = {'status':'reserved'}
                write_json(manifest, state)
            study = SimpleNamespace(manifest=manifest, folder=manifest.parent,
                lock=root/'study.lock', metadata_lock_wait_seconds=1, reserve=reserve,
                check_metadata_step=lambda *a, **k: None, check=lambda *a, **k: None,
                finish=lambda *a, **k: None,
                specification=lambda *a: {'targets':{'real':{'train':490,'validation':105,'test':105}}})
            runtime = root / 'runtime'; runtime.mkdir()
            def local_transport(args, **kwargs):
                args = list(args)
                if args[0] == 'git' and 'fetch' in args:
                    position = args.index('https://github.com/a/b.git')
                    args[position] = str(original)
                return real_run(args, **kwargs)
            for module in (compilation_intake, source_roles, upstream_tests, multicase):
                stack.enter_context(patch.object(module, 'ROOT', root))
            for module in (compilation_intake, upstream_tests, multicase):
                stack.enter_context(patch.object(module, 'CACHE', root / '.cache'))
            stack.enter_context(patch.object(compilation_intake, 'runtime_storage_path', return_value=runtime))
            freeze = stack.enter_context(patch.object(compilation_intake, 'freeze_plan'))
            stack.enter_context(patch.object(compilation_intake.subprocess, 'run', side_effect=local_transport))
            result = compilation_intake.prepare(study, 'data-manifests/screen.json', 'owned-metadata', 1,
                                                intake_recipe='setuptools-metadata')
            self.assertEqual(result['prepared'], 1, result)
            case = read_json(root/'cases/aidev-1-ds2-owned-metadata/case.json')
            self.assertEqual(case['configuration_recipe'], 'generic_setuptools_metadata')
            self.assertNotIn('local_compilation_check', case)
            proof = read_json(root / case['configuration_provenance'])
            self.assertEqual(proof['source_blobs']['head'], values['files'][0]['sha'])
            self.assertEqual(proof['policy'], 'local_setuptools_metadata_validation_v1')
            freeze.assert_called_once()

    def test_license_resolution_binds_commit_blob_and_original_hold_and_cannot_release_other_holds(self):
        import hashlib
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            item, _ = self.fixture(root)
            data = b'Apache License\n Version 2.0, January 2004\n'
            license_path = root / '.cache/original-LICENSE'
            license_path.write_bytes(data)
            info = {'source_case_id': 'aidev-1', 'repo': 'a/b', 'base': item['base'], 'head': item['head'],
                    'source_filename': 'LICENSE', 'license_path': '.cache/original-LICENSE',
                    'license_sha256': sha256(license_path), 'family': 'Apache-2.0',
                    'source_blob': hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),
                    'predecessor_operation': 'prepare-first', 'original_screen_pr_sha256': item['artifacts']['pr']['sha256']}
            path = root / 'docs/evidence/resolution.json'
            write_json(path, {'records': [info]})
            hold = {'reason': 'Pinned root license missing', 'operation': 'prepare-first',
                    'resolution': {'evidence': {'path': 'docs/evidence/resolution.json', 'sha256': sha256(path)}}}
            item['repo'] = 'a/b'
            with patch('ci_demo.compilation_intake.ROOT', root), patch('ci_demo.compilation_intake.CACHE', root / '.cache'):
                self.assertEqual(license_hold_resolution(item, hold), info)
                self.assertEqual(license_hold_resolution(item, {**hold, 'reason':
                    'Pinned license family unclear or unsupported; retain hold'}), info)
                for changes in ({'base': 'd'*40}, {'head': 'd'*40}, {'repo': 'other/repo'}):
                    with self.subTest(changes=changes), self.assertRaises(ValueError):
                        license_hold_resolution({**item, **changes}, hold)
                with self.assertRaisesRegex(ValueError, 'non-license'):
                    license_hold_resolution(item, {**hold, 'reason': 'Source contract is a feature request'})
                license_path.write_bytes(b'changed')
                with self.assertRaisesRegex(ValueError, 'bytes changed'):
                    license_hold_resolution(item, hold)

    def test_pinned_license_uses_original_text_and_accepts_unambiguous_case_alias(self):
        self.assertEqual(pinned_license_family(b'Apache License\n Version 2.0, January 2004'), 'Apache-2.0')
        self.assertEqual(pinned_license_family(b'MIT License\nPermission is hereby granted'), 'MIT')
        self.assertEqual(license_filename(['license.txt', 'README.md']), 'license.txt')
        self.assertEqual(license_filename(['LICENSE', 'license.txt']), 'LICENSE')
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'license.txt').write_text('MIT License\nPermission is hereby granted')
            result = pinned_license(root, 'MIT')
            self.assertEqual(result['path'], 'license.txt')
            self.assertEqual(result['sha256'], sha256(root / 'license.txt'))
        with self.assertRaisesRegex(ValueError, 'Ambiguous'):
            license_filename(['license.txt', 'copying'])

    def test_mpl_full_family_markers_are_required_and_conflicting_text_is_held(self):
        owned = (b'Mozilla Public License Version 2.0\n'
                 b'2. License Grants and Conditions\n3. Responsibilities\n'
                 b'10. Versions of the License\n')
        self.assertEqual(pinned_license_family(owned), 'MPL-2.0')
        for text in (b'SPDX-License-Identifier: MPL-2.0', owned.splitlines()[0],
                     owned.replace(b'2.0', b'1.1'), owned + b'Permission is hereby granted'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                pinned_license_family(text)
        with TemporaryDirectory() as tmp:
            root = Path(tmp); (root / 'LICENSE').write_bytes(owned)
            self.assertEqual(pinned_license(root, 'MPL-2.0')['sha256'], sha256(root / 'LICENSE'))

    def test_ambiguous_or_unresolved_license_text_is_not_guessed(self):
        for data in (b'Licensed under something', b'GNU GENERAL PUBLIC LICENSE Version 3',
                     b'Apache License\nVersion 2.0\nPermission is hereby granted'):
            with self.subTest(data=data), self.assertRaises(ValueError):
                pinned_license_family(data)

    def fixture(self, root):
        folder = root / '.cache/screen/1'
        source = {'id': 1, 'number': 2, 'repo_url': 'https://api.github.com/repos/a/b', 'merged_at': 'merged'}
        write_json(folder / 'source-record.json', source)
        values = {'repo': {'full_name': 'a/b', 'fork': False},
                  'pr': {'number': 2, 'changed_files': 1, 'merged_at': 'merged',
                         'base': {'sha': 'a'*40, 'repo': {'full_name': 'a/b'}},
                         'head': {'sha': 'b'*40, 'repo': {'full_name': 'a/b'}}},
                  'files': [{'filename': 'app.py', 'status': 'modified', 'sha': 'c'*40}]}
        item = {'dataset_id': 1, 'repo': 'a/b', 'base': 'a'*40, 'head': 'b'*40,
                'decision': 'candidate_requires_causal_harness_and_pinned_license_review',
                'source_record_sha256': sha256(folder / 'source-record.json'), 'artifacts': {}}
        for name, value in values.items():
            path = folder / (name + '.json')
            write_json(path, value)
            item['artifacts'][name] = {'path': path.relative_to(root).as_posix(), 'sha256': sha256(path)}
        return item, folder

    def test_root_pyproject_has_an_explicit_separate_intake_and_preserves_provenance(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            item, folder = self.fixture(root)
            files = read_json(folder / 'files.json')
            files[0]['filename'] = 'pyproject.toml'
            write_json(folder / 'files.json', files)
            item['artifacts']['files']['sha256'] = sha256(folder / 'files.json')
            with patch('ci_demo.compilation_intake.ROOT', root), patch('ci_demo.compilation_intake.CACHE', root / '.cache'):
                self.assertEqual(saved_inputs(item, intake_recipe='setuptools-metadata')[0]['files'][0]['filename'], 'pyproject.toml')
                with self.assertRaisesRegex(ValueError, 'Python-file'):
                    saved_inputs(item)
                for name in ('nested/pyproject.toml', 'requirements.txt', 'app.py', '../pyproject.toml'):
                    files[0]['filename'] = name
                    write_json(folder / 'files.json', files)
                    item['artifacts']['files']['sha256'] = sha256(folder / 'files.json')
                    with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'root-pyproject'):
                        saved_inputs(item, intake_recipe='setuptools-metadata')

    def test_metadata_source_and_merge_identity_are_bound(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            item, folder = self.fixture(root)
            with patch('ci_demo.compilation_intake.ROOT', root), patch('ci_demo.compilation_intake.CACHE', root / '.cache'):
                self.assertEqual(saved_inputs(item)[0]['files'][0]['filename'], 'app.py')
                write_json(folder / 'source-record.json', {'id': 99})
                with self.assertRaisesRegex(ValueError, 'Source projection changed'):
                    saved_inputs(item)

    def test_test_file_or_new_file_or_head_fork_is_not_a_production_recipe(self):
        for field, value in [('filename', 'tests/test_app.py'), ('status', 'added')]:
            with self.subTest(field=field), TemporaryDirectory() as tmp:
                root = Path(tmp)
                item, folder = self.fixture(root)
                path = folder / 'files.json'
                data = [{'filename': 'app.py', 'status': 'modified'}]
                data[0][field] = value
                write_json(path, data)
                item['artifacts']['files']['sha256'] = sha256(path)
                with patch('ci_demo.compilation_intake.ROOT', root), patch('ci_demo.compilation_intake.CACHE', root / '.cache'):
                    with self.assertRaisesRegex(ValueError, 'one-production'):
                        saved_inputs(item)
