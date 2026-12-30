"""Owned offline data fixtures; never import or run upstream source."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ci_demo import pip_test_assets as assets, multicase
from ci_demo.common import sha256, write_json


class OfflineWheelTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.cache = self.root / '.cache'
        self.cache.mkdir()
        self.enterContext(patch.object(assets, 'ROOT', self.root))
        self.enterContext(patch.object(assets, 'CACHE', self.cache))
        self.context = self.root / 'context'
        self.context.mkdir()
        inputs = {}
        for name in assets.INPUTS:
            for role in ('base', 'head'):
                path = self.context / role / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'# inert original fixture data\n')
            inputs[name] = sha256(self.context / 'base' / name)
        wheels = []
        for name, version in [('setuptools', '57.5.0'), ('wheel', '0.37.1'), ('coverage', '5.5')]:
            filename = name + '-' + version + '-py3-none-any.whl'
            path = self.cache / filename
            path.write_bytes(b'inert owned wheel fixture: ' + name.encode())
            wheels.append({'name': name, 'version': version, 'filename': filename,
                           'path': path.relative_to(self.root).as_posix(),
                           'sha256': sha256(path), 'bytes': path.stat().st_size})
        self.info = {'schema': assets.SCHEMA, 'source_case_id': 'pypa__pip-999999',
                     'base': 'a' * 40, 'source_inputs': inputs, 'wheels': wheels}
        self.manifest = self.cache / 'assets.json'
        self.case = {'repo_url': 'https://github.com/pypa/pip', 'source_kind': 'swebench',
                     'dataset_protocol': 'dataset-v2', 'experiment_role': 'train',
                     'test_reference_policy': 'upstream_pr_recovered_v1',
                     'python_image': 'python:3.9-slim-bookworm', 'install_project': False,
                     'test_workdir': 'work', 'source_case_id': self.info['source_case_id'],
                     'base': self.info['base']}
        self.commit_manifest()

    def commit_manifest(self):
        write_json(self.manifest, self.info)
        self.case['pip_test_assets'] = {'path': '.cache/assets.json', 'sha256': sha256(self.manifest)}

    def test_prepare_preserves_source_and_identical_asset_inventory(self):
        before = {role: multicase.inventory(self.context / role) for role in ('base', 'head')}
        value = assets.prepare(self.case, self.context, self.root / 'evidence')
        self.assertEqual(before, {role: multicase.inventory(self.context / role) for role in before})
        gate = {'context': str(self.context), 'pip_test_assets': value}
        assets.check(self.case, gate)
        multicase.check_git_fixture(self.case, gate)
        steps = assets.docker_steps(value)
        self.assertIn('COPY pip-test-assets /pip-test-assets', steps)
        self.assertIn('("base","head")', steps.replace('\\"', '"'))
        self.assertNotIn('pip install', steps)
        self.assertNotIn('--network', steps)

    def test_wrong_source_role_environment_or_manifest_hash_rejected(self):
        changes = [{'repo_url': 'https://github.com/other/project'}, {'source_kind': 'aidev'},
                   {'experiment_role': 'test'}, {'base': 'b' * 40}, {'source_case_id': 'other'},
                   {'python_image': 'python:3.11-slim-bookworm'}, {'install_project': True},
                   {'test_workdir': 'source'}, {'test_reference_policy': 'dataset_supplied'},
                   {'pip_test_assets': {'path': '.cache/assets.json', 'sha256': '0' * 64}}]
        for change in changes:
            with self.subTest(change=change), self.assertRaises(ValueError):
                assets.provenance({**self.case, **change})

    def test_missing_duplicate_extra_traversal_and_bad_wheel_bindings_rejected(self):
        original = copy.deepcopy(self.info)
        changes = [lambda x: x['wheels'].pop(),
                   lambda x: x['wheels'].append(copy.deepcopy(x['wheels'][0])),
                   lambda x: x['wheels'].__setitem__(1, copy.deepcopy(x['wheels'][0])),
                   lambda x: x['wheels'][0].update(filename='../bad.whl'),
                   lambda x: x['wheels'][0].update(path='../outside.whl'),
                   lambda x: x['wheels'][0].update(bytes=1),
                   lambda x: x['wheels'][0].update(sha256='0' * 64),
                   lambda x: x['source_inputs'].pop('noxfile.py')]
        for change in changes:
            self.info = copy.deepcopy(original)
            change(self.info)
            self.commit_manifest()
            with self.subTest(info=self.info), self.assertRaises(ValueError):
                assets.provenance(self.case)

    def test_changed_test_scope_or_existing_data_refused_before_copy(self):
        path = self.context / 'head' / 'tests/conftest.py'
        original = path.read_bytes()
        path.write_bytes(b'# different fixture\n')
        with self.assertRaises(ValueError):
            assets.prepare(self.case, self.context, self.root / 'evidence')
        self.assertFalse((self.context / 'pip-test-assets').exists())
        path.write_bytes(original)
        destination = self.context / 'base' / assets.DESTINATION
        destination.mkdir(parents=True)
        (destination / 'original.whl').write_bytes(b'preserved')
        with self.assertRaises(ValueError):
            assets.prepare(self.case, self.context, self.root / 'evidence')
        self.assertEqual((destination / 'original.whl').read_bytes(), b'preserved')

    def test_gate_and_context_tampering_refused(self):
        value = assets.prepare(self.case, self.context, self.root / 'evidence')
        gate = {'context': str(self.context), 'pip_test_assets': value}
        with self.assertRaises(ValueError):
            assets.check(self.case, {**gate, 'pip_test_assets': {}})
        first = next((self.context / 'pip-test-assets').iterdir())
        first.write_bytes(b'changed')
        with self.assertRaises(ValueError):
            assets.check(self.case, gate)

    def test_absent_option_keeps_existing_recipes_unchanged(self):
        self.assertIsNone(assets.provenance({}))
        self.assertIsNone(assets.prepare({}, self.context, self.root / 'evidence'))
        self.assertEqual(assets.docker_steps(None), '')
        assets.check({}, {})


if __name__ == '__main__':
    unittest.main()
