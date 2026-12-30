"""Owned API fixture tests; no upstream code imports on the host."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ci_demo import configuration, multicase


class LokiImportTests(unittest.TestCase):
    def case(self):
        return {'configuration_recipe': 'original_loki_import', 'source_case_id': 'aidev-3155256809',
                'repo_url': 'https://github.com/tumf/grafana-loki-mcp', 'experiment_role': 'validation',
                'base': '49def9e6816a21557ca9b6186ea943b0a133820b',
                'head': '7bc6f72703133f129e929472b608186616c24f2d',
                'case_id': 'fixture', 'local_configuration_check': True,
                'allowed_file': 'grafana_loki_mcp/server.py', 'test_workdir': 'work',
                'test_targets': ['grafana_loki_mcp/server.py'],
                'resources': {'memory_mb': 1024, 'cpus': 1}}

    def test_wrong_original_identity_never_uses_recipe(self):
        case = self.case()
        self.assertEqual(configuration.recipe(case)[0], configuration.LOKI_POLICY)
        for changed in ({'head': 'a'*40}, {'experiment_role': 'train'},
                        {'repo_url': 'https://github.com/another/repo'}, {'source_case_id': 'aidev-1'}):
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                configuration.recipe({**case, **changed})

    def test_owned_harness_rejects_wrong_loaded_module_and_wrong_version(self):
        namespace = {}
        exec(configuration.LOKI_HARNESS, namespace)
        with TemporaryDirectory() as tmp:
            source = Path(tmp)/'grafana_loki_mcp/server.py'
            source.parent.mkdir()
            source.write_text('# Owned fixture only\n')
            module = SimpleNamespace(__file__=str(source), mcp=object())
            with patch.dict('os.environ', CI_CONFIG_SOURCE=str(source)), \
                    patch.dict(namespace, version=lambda name: {'fastmcp': '0.4.1', 'requests': '2.32.3'}[name]), \
                    patch('importlib.import_module', return_value=module):
                namespace['test_loki_server_import']()
                module.__file__ = str(source.parent/'wrong.py')
                with self.assertRaises(AssertionError):
                    namespace['test_loki_server_import']()
            with patch.dict(namespace, version=lambda name: 'latest'):
                with self.assertRaises(AssertionError):
                    namespace['test_loki_server_import']()

    def test_actual_runner_command_keeps_rootless_offline_owned_target(self):
        with TemporaryDirectory() as tmp, patch.object(multicase, 'command',
                return_value={'exit_code': 0, 'timed_out': False}) as command:
            multicase.execute(self.case(), {'image_id': 'sha256:fixture'}, Path(tmp), 'owned', 'base')
            args = command.call_args_list[0].args[0]
            for value in ('--network=none', '--read-only', '--cap-drop=ALL', '65534:65534',
                          '/configuration-harness/' + configuration.LOKI_TARGET):
                self.assertIn(value, args)


if __name__ == '__main__':
    unittest.main()
