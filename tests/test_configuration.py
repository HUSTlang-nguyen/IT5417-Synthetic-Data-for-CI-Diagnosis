"""Owned fixture data only; no upstream backend or source executes on the host."""
from contextlib import ExitStack
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ci_demo import configuration, dataset, input_protocol_v5, multicase, ollama, upstream_tests
from ci_demo.common import read_json, sha256, write_json
from tests import test_compilation


class ConfigurationTests(unittest.TestCase):
    def test_generic_metadata_retains_original_provenance_and_old_identity_guard(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case = self.fixture(root)
            case['configuration_recipe'] = 'generic_setuptools_metadata'
            path = root / case['configuration_provenance']
            info = read_json(path)
            info['policy'] = configuration.METADATA_POLICY
            write_json(path, info)
            case['configuration_provenance_sha256'] = sha256(path)
            with patch.object(upstream_tests, 'ROOT', root), patch.object(upstream_tests, 'CACHE', root / '.cache'):
                self.assertEqual(configuration.provenance(case)['policy'], configuration.METADATA_POLICY)
                self.assertEqual(upstream_tests.references(case),
                                 ([configuration.METADATA_TARGET], [], configuration.METADATA_POLICY))
                for change in ({'local_configuration_check': False}, {'source_kind': 'swebench'},
                               {'allowed_file': 'nested/pyproject.toml'}, {'head': 'c'*40},
                               {'install_project': True}, {'dependencies': ['example==1']}):
                    with self.subTest(change=change), self.assertRaises(ValueError):
                        configuration.provenance({**case, **change})
            with self.assertRaisesRegex(ValueError, 'pinned AIDev recipe'):
                configuration.recipe({**case, 'configuration_recipe': 'setuptools_project_metadata'})

    def test_dependency_import_scopes_and_sdist_exception(self):
        entries = [
            ('role_isolated_filetype_import', 'aidev-4125407103', 'podonos/podonos-pysdk', 'test',
             '1d74f7ab0779395c9ad8db7d12d181e6fdbbae1b', 'af7552b6f09765cead2756ffec0539d0b543497b', ()),
            ('role_isolated_excel_import', 'aidev-3971396388', 'daedalus/agp_tool', 'validation',
             'fd3872523a2cf3aaaf0172d7488ee82a66af1c57', '90cc976300cfd34806a4cce338477fedaf64ca5d', ('--no-binary=odfpy',)),
        ]
        for name, sid, repo, role, base, head, options in entries:
            case = dict(configuration_recipe=name, source_case_id=sid, repo_url='https://github.com/'+repo,
                        experiment_role=role, base=base, head=head)
            with self.subTest(source=sid):
                self.assertEqual(configuration.fixed_install_options(case), options)
                self.assertTrue(configuration.isolated_fixed_dependencies(case))
                for change in ({'experiment_role':'train'}, {'head':'1'*40}, {'repo_url':'https://github.com/example/other'}):
                    with self.assertRaises(ValueError):
                        configuration.fixed_install_options({**case, **change})
        fixed = configuration.AGP_IMPORT_FIXED_DEPENDENCIES
        self.assertTrue(any(x.startswith('odfpy @ https://files.pythonhosted.org/') and '#sha256=' in x for x in fixed))
        self.assertEqual(configuration.fixed_install_options({'configuration_recipe':'role_isolated_croniter_import',
            'source_case_id':'aidev-3291576766','repo_url':'https://github.com/STAFE-GROUP-AB/2do-developer',
            'experiment_role':'train','base':'773ba8081b16b83d0dbfa2f9f87791391f7e526c','head':'e48faed1bd98a08e3ac08b716c8ae3675747a139'}), ())

    def test_console_import_is_pinned_to_validation_and_exact_source(self):
        case = dict(configuration_recipe='role_isolated_rich_import', source_case_id='aidev-3904038329',
                    repo_url='https://github.com/colinmakerofthings/video-sweep', experiment_role='validation',
                    base='48f6795f683202cbc22258a4851435af6b1ea7a9', head='ecc76f59572eafc134adf67d51f656822c84ae6b')
        policy, target, _, harness = configuration.recipe(case)
        self.assertEqual((policy, target), (configuration.VIDEO_IMPORT_POLICY, configuration.VIDEO_IMPORT_TARGET))
        self.assertIn('from rich.console import Console', harness)
        self.assertIn('rich==15.0.0', configuration.isolated_fixed_dependencies(case))
        for override in ({'experiment_role': 'train'}, {'head': '1'*40}, {'repo_url': 'https://github.com/example/other'}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                configuration.recipe({**case, **override})

    def test_twodo_import_recipe_is_bound_to_train_and_preserves_source_import(self):
        case = {'configuration_recipe': 'role_isolated_croniter_import', 'source_case_id': 'aidev-3291576766',
                'repo_url': 'https://github.com/STAFE-GROUP-AB/2do-developer', 'experiment_role': 'train',
                'base': '773ba8081b16b83d0dbfa2f9f87791391f7e526c', 'head': 'e48faed1bd98a08e3ac08b716c8ae3675747a139'}
        policy, target, qualification, harness = configuration.recipe(case)
        self.assertEqual((policy, target), (configuration.TWODO_IMPORT_POLICY, configuration.TWODO_IMPORT_TARGET))
        self.assertIn('import croniter', harness)
        self.assertIn('setup.py and requirements.txt already declare', qualification)
        self.assertIn('croniter==7.0.0', configuration.isolated_fixed_dependencies(case))
        for override in ({'experiment_role': 'test'}, {'head': '1'*40}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                configuration.recipe({**case, **override})

    def test_nomadcast_probe_is_bound_to_the_production_method(self):
        case = dict(configuration_recipe='missing_parent_probe', source_case_id='aidev-3854985534',
                    repo_url='https://github.com/jamesdwilson/nomadcast', experiment_role='train',
                    base='1b84990af7c98ebc94262b0d36bb4a29adfbaed9', head='293e1957f60b67186f759c88ca756c96e50b5c90')
        policy, _, _, harness = configuration.recipe(case)
        self.assertEqual(policy, configuration.NOMADCAST_POLICY)
        self.assertIn('probe._populate_rns_module(optional)', harness)
        with self.assertRaises(ValueError):
            configuration.recipe({**case, 'experiment_role': 'test'})

    def test_dsa_import_recipe_is_train_only_and_preserves_the_import(self):
        case = {'configuration_recipe': 'role_isolated_prettytable_import', 'source_case_id': 'aidev-3908146518',
                'repo_url': 'https://github.com/mitchellostrow/DSA', 'experiment_role': 'train',
                'base': '67516a915a8db34786367029161201ec97f2e303', 'head': '34ef07057a9a9745450309658481cdaab2f4e85c'}
        policy, target, _, harness = configuration.recipe(case)
        self.assertEqual((policy, target), (configuration.DSA_IMPORT_POLICY, configuration.DSA_IMPORT_TARGET))
        self.assertIn('from prettytable import PrettyTable', harness)
        self.assertEqual(configuration.isolated_fixed_dependencies(case),
                         ('prettytable==3.19.0', 'wcwidth==0.9.6'))
        for override in ({'experiment_role': 'test'}, {'head': '1'*40}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                configuration.recipe({**case, **override})

    def test_formatter_recipe_is_bound_to_the_pinned_validation_profile(self):
        case = {'configuration_recipe': 'pyproject_format_check', 'source_case_id': 'aidev-4168644557',
                'repo_url': 'https://github.com/adamtheturtle/openapi-mock', 'experiment_role': 'validation',
                'base': '80a817ddc75f963432e86acbbedf18ef2e4f0468',
                'head': 'b7408f98497179bbacb85223e6a3df6135eb5c42'}
        policy, target, _, harness = configuration.recipe(case)
        self.assertEqual((policy, target), (configuration.OPENAPI_FORMAT_POLICY, configuration.OPENAPI_FORMAT_TARGET))
        self.assertIn('--no-print-diff', harness)
        self.assertFalse(configuration.isolated_fixed_dependencies(case))
        for override in ({'experiment_role': 'train'}, {'head': '1'*40}):
            with self.subTest(override=override), self.assertRaises(ValueError):
                configuration.recipe({**case, **override})

    def test_parser_recipe_is_bound_to_validation_and_keeps_native_import_errors(self):
        case = {'configuration_recipe': 'role_isolated_parser_import', 'source_case_id': 'aidev-3120908793',
                'repo_url': 'https://github.com/tsilva/parsehealthlog', 'experiment_role': 'validation',
                'base': '72731e78c89347b19427a566936758b5925a5c8c',
                'head': 'c2e36e4a70324916c6923bfc0e84e3a9ce65662b'}
        policy, _, _, harness = configuration.recipe(case)
        self.assertEqual(policy, configuration.PARSEHEALTHLOG_POLICY)
        self.assertIn('from tqdm import tqdm', harness)
        self.assertNotIn('requirements.txt', harness)
        self.assertEqual(configuration.isolated_fixed_dependencies(case), configuration.PARSEHEALTHLOG_FIXED_DEPENDENCIES)
        with self.assertRaises(ValueError):
            configuration.recipe({**case, 'experiment_role': 'test'})

    def test_capsule_import_uses_a_separate_fixed_environment(self):
        case = {'configuration_recipe': 'role_isolated_fastapi_import', 'source_case_id': 'aidev-3126899461',
                'repo_url': 'https://github.com/fuzzylabs/capsule-mcp', 'experiment_role': 'test',
                'base': '734a123a7ce8995fae881497d574f694f5c2683d',
                'head': '2323b63308ced456350a164ef7a173586c4ac4cd', 'local_configuration_check': True,
                'allowed_file': 'pyproject.toml', 'resources': {'cpus': 1, 'memory_mb': 1024},
                'test_targets': ['pyproject.toml'], 'case_id': 'aidev-3126899461', 'test_workdir': 'work'}
        self.assertEqual(configuration.recipe(case)[0], configuration.CAPSULE_POLICY)
        with self.assertRaises(ValueError):
            configuration.recipe({**case, 'experiment_role': 'train'})
        with tempfile.TemporaryDirectory() as tmp, patch.object(
                multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
            for role, interpreter in [('base', '/opt/venv/bin/python'), ('head', '/opt/venv-fixed/bin/python')]:
                command.reset_mock()
                multicase.execute(case, {'image_id': 'sha256:fixture'}, Path(tmp), 'test', role)
                args = command.call_args_list[0].args[0]
                self.assertIn(interpreter, args)
                self.assertIn('--network=none', args)
                self.assertIn('/configuration-harness/' + configuration.CAPSULE_TARGET, args)

    def test_offline_dependency_recipe_pins_source_role_and_wheel_bytes(self):
        case = {'configuration_recipe': 'offline_pip_requirement', 'source_case_id': 'aidev-4014994683',
                'repo_url': 'https://github.com/chanubc/Alfredo-Hybrid-RAG', 'experiment_role': 'validation',
                'base': '635374008cee64d993aa228177fb0cfffe503886',
                'head': 'f3b6d606deda2c0523ee02c1920e5774d6b3b93c', 'local_configuration_check': True}
        self.assertEqual(configuration.recipe(case)[:2],
                         (configuration.DEPENDENCY_POLICY, configuration.DEPENDENCY_TARGET))
        with self.assertRaises(ValueError):
            configuration.recipe({**case, 'experiment_role': 'train'})
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp)
            wheel = root / configuration.DEPENDENCY_WHEEL
            wheel.write_bytes(b'inert wheel fixture')
            stack.enter_context(patch.object(configuration, 'DEPENDENCY_WHEEL_SHA256', sha256(wheel)))
            stack.enter_context(patch.object(configuration, 'cached_file', return_value=wheel))
            stack.enter_context(patch.object(configuration, 'provenance', return_value={'wheel': wheel.name}))
            stack.enter_context(patch.object(configuration, 'verify_sources'))
            (root / 'work').mkdir()
            metadata = configuration.prepare(case, root / 'work', root / 'evidence')
            gate = {'context': str(root / 'work'), 'configuration_harness': metadata}
            configuration.check(case, gate)
            copied = root / 'work/configuration-harness/wheels' / wheel.name
            self.assertEqual(copied.read_bytes(), wheel.read_bytes())
            copied.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'wheel changed'):
                configuration.check(case, gate)

    def test_setuptools_metadata_recipe_uses_a_separate_pinned_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            case = self.fixture(root)
            case.update(configuration_recipe='setuptools_project_metadata', source_case_id='aidev-3797621902',
                        repo_url='https://github.com/ansible/aap-rag-content',
                        base='5fc49894b2b0961ecb62414a5b50bfd70ab4709d',
                        head='3096e87afc849b935f24eaa02216520a787c033c')
            self.assertEqual(configuration.recipe(case)[:2],
                             (configuration.METADATA_POLICY, configuration.METADATA_TARGET))
            with self.assertRaisesRegex(ValueError, 'pinned AIDev recipe'):
                configuration.recipe({**case, 'head': 'b'*40})
            with patch.object(multicase, 'command', return_value={'exit_code': 0, 'timed_out': False}) as command:
                multicase.execute(case, {'image_id': 'sha256:fixture'}, root/'out', 'test', 'base')
            args = command.call_args_list[0].args[0]
            self.assertIn('/configuration-harness/'+configuration.METADATA_TARGET, args)
            self.assertIn('--network=none', args)
            self.assertIn('--read-only', args)
            raw = {'source': case, 'test_reference_origin': configuration.METADATA_POLICY}
            metadata = {'generator_seed_eligible': False, 'input_protocol_sha256': 'frozen'}
            with patch.object(configuration, 'run_path', return_value=root), patch.object(
                    input_protocol_v5, 'export_real_bound', return_value=metadata) as export:
                write_json(root/'manifest.json', raw)
                binding = {'sha256': 'frozen'}
                result = configuration.export_metadata_validation('run', 'assessment', root, binding)
                export.assert_called_once_with('run', 'assessment', root, binding)
                self.assertEqual(read_json(root/'manifest.json'), result)
                self.assertEqual(result['source_test_reference_policy'], configuration.METADATA_POLICY)
                self.assertEqual(result['input_protocol_sha256'], 'frozen')
                self.assertFalse(result['generator_seed_eligible'])

    def fixture(self, root):
        case, paths = test_compilation.CompilationTests().fixture(root)
        case.pop('local_compilation_check')
        case.update(local_configuration_check=True, allowed_file='pyproject.toml', test_targets=['pyproject.toml'])
        case['configuration_provenance'] = case.pop('compilation_provenance')
        case.pop('compilation_provenance_sha256')
        info = read_json(paths['provenance'])
        info['policy'] = configuration.POLICY
        files = read_json(paths['pr_files']); files[0]['filename'] = 'pyproject.toml'
        write_json(paths['pr_files'], files); info['pr_files_sha256'] = sha256(paths['pr_files'])
        write_json(paths['provenance'], info)
        case['configuration_provenance_sha256'] = sha256(paths['provenance'])
        return case

    def test_pinned_scope_harness_and_source_tampering(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp); case = self.fixture(root)
            stack.enter_context(patch.object(upstream_tests, 'ROOT', root))
            stack.enter_context(patch.object(upstream_tests, 'CACHE', root/'.cache'))
            multicase.validate_case(case)
            self.assertEqual(upstream_tests.references(case), ([configuration.TARGET], [], configuration.POLICY))
            for change in [{'local_configuration_check': False}, {'allowed_file': 'other.toml'},
                           {'python_image': 'python:3.10-slim-bookworm'}, {'dependencies': ['extra']},
                           {'local_compilation_check': True}, {'python_paths': ['lib']},
                           {'head': 'c'*40}, {'source_kind': 'swebench'}]:
                with self.subTest(change=change), self.assertRaises(ValueError):
                    configuration.provenance({**case, **change})
            work = root/'work'; evidence = root/'evidence'; work.mkdir(); evidence.mkdir()
            for role in ('base', 'head'):
                (work/role).mkdir(); (work/role/'pyproject.toml').write_bytes(b'# inert\n')
            metadata = configuration.prepare(case, work, evidence)
            gate = {'context': str(work), 'configuration_harness': metadata}
            configuration.check(case, gate)
            with self.assertRaises(ValueError): configuration.check(case, {'context': str(work)})
            source = work/'base/pyproject.toml'; source.write_bytes(b'# changed\n')
            with self.assertRaises(ValueError): configuration.check(case, gate)
            source.write_bytes(b'# inert\n')
            (work/'configuration-harness'/configuration.TARGET.split('::')[0]).write_bytes(b'# changed\n')
            with self.assertRaises(ValueError): configuration.check(case, gate)

    def test_isolated_runtime_and_no_generation_or_unbound_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); case = self.fixture(root); calls = []
            def command(args, *unused, **kwargs):
                calls.append(args); return {'exit_code': 0, 'timed_out': False}
            with patch.object(multicase, 'command', side_effect=command):
                multicase.execute(case, {'image_id': 'sha256:fixture'}, root/'out', 'test', 'base')
            args = calls[0]
            for value in ['--read-only', '--network=none', '65534:65534',
                          'CI_CONFIG_SOURCE=/source/base/pyproject.toml',
                          '--confcutdir=/configuration-harness', '/configuration-harness/'+configuration.TARGET]:
                self.assertIn(value, args)
            self.assertEqual(args[args.index('/opt/venv/bin/python')+1:args.index('/opt/venv/bin/python')+3], ['-I', '-B'])
            self.assertEqual(calls[1][:3], ['docker', 'rm', '-f'])
            with patch.object(ollama, 'model_info') as info, patch.object(ollama, 'request') as request, patch.object(multicase, 'execute') as execute:
                result = multicase.generate_case(case, 'http://127.0.0.1:11434', folder=root/'generation')
                self.assertEqual(result['attempt_count'], 3); self.assertEqual(result['attempts'], [])
                self.assertEqual(result['status'], 'environment_error')
                for tool in (info, request, execute): tool.assert_not_called()
            with patch.object(dataset, 'real_evidence', return_value=({'source': case, 'environment': {}}, {})):
                with self.assertRaisesRegex(ValueError, 'separately frozen'):
                    dataset.export_real('fixture', root/'missing-assessment', root/'export')

    def test_hatchling_pins_are_required_for_the_exact_hiperforge_revision(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp)
            case = self.fixture(root)
            stack.enter_context(patch.object(upstream_tests, 'ROOT', root))
            stack.enter_context(patch.object(upstream_tests, 'CACHE', root/'.cache'))
            repo = 'CesarManzoCode/HiperForge'
            case.update(source_case_id='aidev-4139291568', record_id=4139291568,
                        repo_url='https://github.com/'+repo, base='1a4de020da1e402f43d5e8a4a94d43d8fdaf0ee0',
                        head='0c5890de327dd2d4c55ea756bf1792857c166d0c',
                        dependencies=list(configuration.HIPERFORGE_BACKEND_PINS))
            path = root/case['configuration_provenance']
            info = read_json(path)
            row_path, pr_path = (root/info[k] for k in ('source_record', 'pr_metadata'))
            row, pr = read_json(row_path), read_json(pr_path)
            row.update(id=case['record_id'], repo_url='https://api.github.com/repos/'+repo)
            pr['base'].update(sha=case['base'], repo={'full_name':repo})
            pr['head']['sha'] = case['head']
            write_json(row_path, row)
            write_json(pr_path, pr)
            case['source_record_sha256'] = info['source_record_sha256'] = sha256(row_path)
            info.update(source_case_id=case['source_case_id'], pr_metadata_sha256=sha256(pr_path))
            write_json(path, info)
            case['configuration_provenance_sha256'] = sha256(path)
            multicase.validate_case(case)
            for change in ({'base':'a'*40}, {'source_case_id':'aidev-1'}, {'dependencies':[]},
                           {'dependencies':case['dependencies']+['arbitrary==1.0']}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    configuration.provenance({**case, **change})
            self.assertFalse((root/'export').exists())

    def test_owned_harness_backend_resolution_and_rejection(self):
        # Only this repository's static harness and mocked backends are exercised.
        namespace = {}; exec(configuration.HARNESS, namespace)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'pyproject.toml'
            for reference, extra, valid in [('fixture.backend', '', True),
                                            ('fixture.backend:entry.point', '', True),
                                            ('fixture.backend;bad', '', False),
                                            ('fixture.backend', 'backend-path=["."]', False)]:
                path.write_text('[build-system]\nbuild-backend="'+reference+'"\n'+extra, encoding='utf-8')
                backend = SimpleNamespace(build_wheel=lambda: None)
                module = SimpleNamespace(entry=SimpleNamespace(point=backend)) if ':' in reference else backend
                with patch.dict('os.environ', CI_CONFIG_SOURCE=str(path)), patch('importlib.import_module', return_value=module) as loader:
                    if valid:
                        namespace['test_build_backend_resolves'](); loader.assert_called_once_with('fixture.backend')
                    else:
                        with self.assertRaises(AssertionError): namespace['test_build_backend_resolves']()
                        loader.assert_not_called()
            path.write_text('[build-system]\nbuild-backend="fixture.backend"', encoding='utf-8')
            with patch.dict('os.environ', CI_CONFIG_SOURCE=str(path)), patch('importlib.import_module', return_value=object()):
                with self.assertRaises(AssertionError): namespace['test_build_backend_resolves']()
