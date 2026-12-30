"""Owned metadata fixtures; actual third-party metadata validation runs only in Docker."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from ci_demo import configuration, upstream_tests
from ci_demo.common import read_json, sha256, write_json
from tests import test_configuration, test_collection_campaign


class HatchMetadataTests(unittest.TestCase):
    def test_provenance_rejects_wrong_pins_source_and_changed_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case = test_configuration.ConfigurationTests().fixture(root)
            case.update(configuration_recipe='generic_hatchling_metadata',
                        dependencies=list(configuration.HATCH_METADATA_PINS))
            path = root / case['configuration_provenance']
            info = read_json(path)
            info['policy'] = configuration.HATCH_METADATA_POLICY
            write_json(path, info)
            case['configuration_provenance_sha256'] = sha256(path)
            with patch.object(upstream_tests, 'ROOT', root), patch.object(upstream_tests, 'CACHE', root / '.cache'):
                self.assertEqual(configuration.provenance(case)['policy'], configuration.HATCH_METADATA_POLICY)
                self.assertEqual(upstream_tests.references(case),
                                 ([configuration.HATCH_METADATA_TARGET], [], configuration.HATCH_METADATA_POLICY))
                for change in ({'dependencies': []}, {'dependencies': ['hatchling==1.26.3']},
                               {'dependencies': [*case['dependencies'], 'arbitrary==1']},
                               {'head': 'c' * 40}, {'allowed_file': 'nested/pyproject.toml'},
                               {'source_kind': 'swebench'}, {'install_project': True}):
                    with self.subTest(change=change), self.assertRaises(ValueError):
                        configuration.provenance({**case, **change})

    def test_campaign_routes_explicit_recipe_without_changing_defaults(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            controller, path = test_collection_campaign.CampaignTests().fixture(root)
            value = read_json(path)
            intake = {'recipe': 'hatchling-metadata', 'name': 'hatch', 'limit': 1, **value['plans'][0]}
            with patch('ci_demo.collection_campaign.ROOT', root), patch('ci_demo.compilation_intake.prepare', return_value={'prepared': 1}) as prepare:
                write_json(path, {**value, 'intakes': [intake]})
                controller.validate(path)
                controller.prepare_intake(intake)
                self.assertEqual(prepare.call_args.kwargs, {'intake_recipe': 'hatchling-metadata'})
            self.assertEqual(configuration.METADATA_POLICY, 'local_setuptools_metadata_validation_v1')

    @unittest.skipUnless(sys.platform == 'linux' and os.getenv('CI_HATCH_METADATA_FIXTURES') == '1',
                         'Pinned Hatch metadata runtime fixtures run in isolated Docker only')
    def test_real_hatch_accepts_spdx_rejects_bad_urls_and_holds_unsafe_metadata(self):
        namespace = {}
        exec(configuration.HATCH_METADATA_HARNESS, namespace)
        valid = '''[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
[project]
name = "owned-metadata-fixture"
version = "1.0"
readme = "README.md"
license = "MIT"
classifiers = ["License :: OSI Approved :: MIT License"]
dependencies = ["packaging>=24"]
[project.urls]
Homepage = "https://example.org/"
'''
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'README.md').write_text('Owned fixture, no application code.', encoding='utf-8')
            source = root / 'pyproject.toml'
            with patch.dict(os.environ, CI_CONFIG_SOURCE=str(source)):
                source.write_text(valid, encoding='utf-8')
                namespace['test_hatch_metadata_validates']()
                source.write_text(valid + 'dependencies = ["packaging>=24"]\n', encoding='utf-8')
                with self.assertRaisesRegex(TypeError, 'URL `dependencies`'):
                    namespace['test_hatch_metadata_validates']()
                import pytest
                for change in (
                    valid.replace('requires = ["hatchling"]', 'requires = ["hatchling<1.27"]'),
                    valid.replace('hatchling.build', 'custom.backend'),
                    valid.replace('version = "1.0"', 'dynamic = ["version"]'),
                    valid + '\n[tool.hatch.metadata.hooks.custom]\npath = "never-run.py"\n',
                ):
                    source.write_text(change, encoding='utf-8')
                    with patch.object(namespace['ProjectMetadata'], 'validate_fields', side_effect=AssertionError('Unsafe metadata was evaluated')):
                        with self.assertRaises(pytest.skip.Exception):
                            namespace['test_hatch_metadata_validates']()


if __name__ == '__main__':
    unittest.main()
