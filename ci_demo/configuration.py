"""Owned configuration checks with no application build or functional seed."""
from pathlib import Path
from shutil import copyfile
from .common import read_json, run_path, sha256, write_json
from .compilation import source_provenance, verify_sources
from .upstream_tests import cached_file
from . import dependency_closure

POLICY = 'local_build_backend_resolution_v1'
LOKI_POLICY = 'local_original_loki_server_import_v1'
LOKI_TARGET = 'test_loki_import.py::test_loki_server_import'
LOKI_QUALIFICATION = 'Local original server-module import with complete pinned original core closure; no server run, Grafana request, upstream integration test or historical CI claim'
LOKI_PINS = ('annotated-types==0.7.0', 'anyio==4.8.0', 'certifi==2025.1.31',
    'charset-normalizer==3.4.1', 'click==8.1.8', 'colorama==0.4.6', 'exceptiongroup==1.2.2',
    'fastmcp==0.4.1', 'h11==0.14.0', 'httpcore==1.0.7', 'httpx==0.28.1', 'httpx-sse==0.4.0',
    'idna==3.10', 'markdown-it-py==3.0.0', 'mcp==1.3.0', 'mdurl==0.1.2',
    'pydantic==2.10.6', 'pydantic-core==2.27.2', 'pydantic-settings==2.8.1',
    'pygments==2.19.1', 'python-dotenv==1.0.1', 'requests==2.32.3', 'rich==13.9.4',
    'shellingham==1.5.4', 'sniffio==1.3.1', 'sse-starlette==2.2.1', 'starlette==0.46.1',
    'typer==0.15.2', 'typing-extensions==4.12.2', 'urllib3==2.3.0', 'uvicorn==0.34.0')
LOKI_HARNESS = '''import importlib
import os
from pathlib import Path
import sys
from importlib.metadata import version


def test_loki_server_import():
    assert version("fastmcp") == "0.4.1"
    assert version("requests") == "2.32.3"
    source = Path(os.environ["CI_CONFIG_SOURCE"])
    assert source.name == "server.py" and source.parent.name == "grafana_loki_mcp"
    sys.path.insert(0, str(source.parent.parent))
    module = importlib.import_module("grafana_loki_mcp.server")
    assert Path(module.__file__).resolve() == source.resolve()
    assert module.mcp is not None
'''
NOMADCAST_POLICY = 'local_missing_parent_probe_v1'
NOMADCAST_TARGET = 'test_module_probe.py::test_missing_parent_probe'
NOMADCAST_QUALIFICATION = 'Owned regression for optional module probing in the pinned production method; no Reticulum service or historical CI result'
NOMADCAST_HARNESS = '''import importlib.util
import os
import sys
from types import ModuleType

def test_missing_parent_probe():
    spec = importlib.util.spec_from_file_location('reviewed_fetchers', os.environ['CI_CONFIG_SOURCE'])
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    probe = module.ReticulumFetcher.__new__(module.ReticulumFetcher)
    optional = ModuleType('absent_optional_transport')
    probe._populate_rns_module(optional)
    assert not hasattr(optional, 'Reticulum')
'''
TARGET = 'test_build_backend.py::test_build_backend_resolves'
QUALIFICATION = 'Local pyproject backend import/hook-presence check only; no wheel build, application test or historical CI claim'
HIPERFORGE_BACKEND_PINS = ('hatchling==1.26.3', 'packaging==24.2', 'pathspec==0.12.1',
                          'pluggy==1.5.0', 'trove-classifiers==2024.10.21.16')
HARNESS = '''import importlib
import os
from pathlib import Path
import re
import tomllib

def test_build_backend_resolves():
    path = Path(os.environ['CI_CONFIG_SOURCE'])
    config = tomllib.loads(path.read_text(encoding='utf-8'))['build-system']
    assert not config.get('backend-path'), 'In-tree backends are outside this local check'
    reference = config['build-backend']
    identifier = r'[A-Za-z_][A-Za-z0-9_]*'
    dotted = identifier + r'(?:\\.' + identifier + r')*'
    assert isinstance(reference, str) and re.fullmatch(dotted + r'(?::' + dotted + r')?', reference)
    module, separator, attribute = reference.partition(':')
    backend = importlib.import_module(module)
    if separator:
        for component in attribute.split('.'):
            backend = getattr(backend, component)
    assert callable(getattr(backend, 'build_wheel', None)), 'Required build_wheel hook missing'
'''

METADATA_POLICY = 'local_setuptools_metadata_validation_v1'
METADATA_TARGET = 'test_project_metadata.py::test_project_metadata_validates'
METADATA_QUALIFICATION = 'Local Setuptools 75.6.0 metadata validation only; no project installation, wheel build or historical CI claim'
METADATA_HARNESS = '''import os
from importlib.metadata import version
from setuptools.config.pyprojecttoml import read_configuration

def test_project_metadata_validates():
    assert version("setuptools") == "75.6.0"
    read_configuration(os.environ["CI_CONFIG_SOURCE"], expand=False)
'''

HATCH_METADATA_POLICY = 'local_hatchling_metadata_validation_v1'
HATCH_METADATA_TARGET = 'test_hatch_metadata.py::test_hatch_metadata_validates'
HATCH_METADATA_QUALIFICATION = 'Local Hatchling 1.27.0 static metadata validation only; no wheel build, application installation or historical CI claim'
HATCH_METADATA_PINS = ('hatchling==1.27.0', 'packaging==24.2', 'pathspec==0.12.1',
                       'pluggy==1.5.0', 'trove-classifiers==2024.10.21.16')
HATCH_METADATA_HARNESS = '''import os
import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest
from packaging.requirements import Requirement
from hatchling.metadata.core import ProjectMetadata


def test_hatch_metadata_validates():
    assert version("hatchling") == "1.27.0"
    source = Path(os.environ["CI_CONFIG_SOURCE"])
    config = tomllib.loads(source.read_text(encoding="utf-8"))
    build = config.get("build-system", {})
    requires = build.get("requires", [])
    if (build.get("build-backend") != "hatchling.build" or build.get("backend-path")
            or not isinstance(requires, list) or len(requires) != 1):
        pytest.skip("Unsupported original backend contract; preserve as unconfirmed")
    requirement = Requirement(requires[0])
    if (requirement.name.lower() != "hatchling" or requirement.extras or requirement.marker
            or requirement.url or not requirement.specifier.contains("1.27.0")):
        pytest.skip("Pinned checker does not satisfy original backend requirement")
    hatch = config.get("tool", {}).get("hatch", {})
    if (config.get("project", {}).get("dynamic") or hatch.get("metadata", {}).get("hooks")
            or (source.parent / "hatch.toml").exists()):
        pytest.skip("Dynamic/custom metadata requires a separate original environment recipe")
    ProjectMetadata(str(source.parent), None, config=config).validate_fields()
'''

DEPENDENCY_POLICY = 'local_offline_dependency_resolution_v1'
DEPENDENCY_TARGET = 'test_dependency_resolution.py::test_dependency_resolves'
DEPENDENCY_QUALIFICATION = 'Local pip dry-run for one pinned requirement against an offline wheel; no package installation, transitive resolution or historical CI claim'
DEPENDENCY_WHEEL = 'streamlit_cookies_controller-0.0.4-py3-none-any.whl'
DEPENDENCY_WHEEL_SHA256 = 'f97fec6acdeee9cb9e16da25c3fc91d404b5b0ddced87c1d9fa9c62f65ca3251'
CAPSULE_POLICY = 'local_role_isolated_fastapi_import_v1'
CAPSULE_TARGET = 'test_capsule_dependency.py::test_fastapi_import'
CAPSULE_QUALIFICATION = 'Local Python 3.10 import check in separate dependency environments; no application or historical CI result'
CAPSULE_DEPENDENCIES = ('fastmcp==2.2.5', 'mcp==1.6.0', 'httpx==0.28.1', 'python-dotenv==1.1.0',
                        'uvicorn[standard]==0.34.2', 'pydantic==2.11.5')
CAPSULE_FIXED_DEPENDENCY = 'fastapi==0.115.12'
PARSEHEALTHLOG_POLICY = 'local_role_isolated_parser_import_v1'
PARSEHEALTHLOG_TARGET = 'test_parser_imports.py::test_parser_imports'
PARSEHEALTHLOG_QUALIFICATION = 'Local Python 3.11 import check in separate dependency environments; no parser execution or historical CI result'
PARSEHEALTHLOG_DEPENDENCIES = ('openai==3.66.0', 'python-dotenv==1.2.4')
PARSEHEALTHLOG_FIXED_DEPENDENCIES = ('tqdm==4.70.1', 'pandas==3.1.2', 'python-dateutil==4.0.0')
DSA_IMPORT_POLICY = 'local_role_isolated_prettytable_import_v1'
DSA_IMPORT_TARGET = 'test_table_import.py::test_table_import'
DSA_IMPORT_QUALIFICATION = 'Local Python 3.11 import check for the missing dependency confirmed by Linux-target wheel resolution; no DSA installation, full environment replay, or historical CI result'
DSA_IMPORT_FIXED_DEPENDENCIES = ('prettytable==3.19.0', 'wcwidth==0.9.6')
DSA_IMPORT_HARNESS = '''def test_table_import():
    from prettytable import PrettyTable

    assert callable(PrettyTable)
'''
PODONOS_IMPORT_POLICY = 'local_role_isolated_filetype_import_v1'
PODONOS_IMPORT_TARGET = 'test_filetype_import.py::test_filetype_import'
PODONOS_IMPORT_QUALIFICATION = 'Local Python 3.11 import check against the original filetype dependency omission, confirmed by Linux container dependency resolution; no audio operation, SDK call or historical CI result'
PODONOS_IMPORT_FIXED_DEPENDENCIES = ('filetype==1.2.0',)
PODONOS_IMPORT_HARNESS = '''def test_filetype_import():
    import filetype

    assert callable(filetype.guess)
'''
AGP_IMPORT_POLICY = 'local_role_isolated_excel_engine_import_v1'
AGP_IMPORT_TARGET = 'test_excel_import.py::test_excel_import'
AGP_IMPORT_QUALIFICATION = 'Local Python 3.11 Excel-engine import availability check for the PEP 621 dependency delta; requirements.txt already declares both engines. No patient data, spreadsheet read, complete application replay or historical CI result'
AGP_IMPORT_FIXED_DEPENDENCIES = ('defusedxml==0.7.1',
    'odfpy @ https://files.pythonhosted.org/packages/97/73/8ade73f6749177003f7ce3304f524774adda96e6aaab30ea79fd8fda7934/odfpy-1.4.1.tar.gz#sha256=db766a6e59c5103212f3cc92ec8dd50a0f3a02790233ed0b52148b70d3c438ec',
    'xlrd==2.0.2')
AGP_IMPORT_HARNESS = '''def test_excel_import():
    import xlrd
    from odf.opendocument import load

    assert callable(xlrd.open_workbook) and callable(load)
'''
VIDEO_IMPORT_POLICY = 'local_role_isolated_rich_import_v1'
VIDEO_IMPORT_TARGET = 'test_console_import.py::test_console_import'
VIDEO_IMPORT_QUALIFICATION = 'Local Python 3.11 console import check from the declared dependency delta, with Linux wheel closure verified; no CLI/filesystem operation, complete application replay or historical CI claim'
VIDEO_IMPORT_FIXED_DEPENDENCIES = ('markdown-it-py==4.3.0', 'mdurl==0.1.2', 'pygments==2.21.0', 'rich==15.0.0')
VIDEO_IMPORT_HARNESS = '''def test_console_import():
    from rich.console import Console

    assert callable(Console)
'''
TWODO_IMPORT_POLICY = 'local_role_isolated_croniter_import_v1'
TWODO_IMPORT_TARGET = 'test_scheduler_import.py::test_scheduler_import'
TWODO_IMPORT_QUALIFICATION = 'Local Python 3.11 import check against the PEP 621 dependency declaration delta; setup.py and requirements.txt already declare these dependencies. No complete application install, scheduler execution or historical CI claim'
TWODO_IMPORT_FIXED_DEPENDENCIES = ('apscheduler==3.11.3', 'croniter==7.0.0', 'python-dateutil==4.0.0',
                                  'python-dotenv==1.2.4', 'tzdata==2026.6', 'tzlocal==5.4.5')
TWODO_IMPORT_HARNESS = '''def test_scheduler_import():
    import croniter

    assert callable(croniter.croniter)
'''
OPENAPI_FORMAT_POLICY = 'local_pyproject_format_check_v1'
OPENAPI_FORMAT_TARGET = 'test_pyproject_format.py::test_pyproject_format'
OPENAPI_FORMAT_QUALIFICATION = 'Local check with the formatter declared by the source project; no full lint pipeline, project installation, or historical CI claim'
OPENAPI_FORMAT_DEPENDENCIES = ('pyproject-fmt==2.20.0', 'toml-fmt-common==1.2.0')
OPENAPI_FORMAT_HARNESS = '''import os
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


def test_pyproject_format():
    if (version('pyproject-fmt'), version('toml-fmt-common')) != ('2.20.0', '1.2.0'):
        pytest.skip('Unexpected formatter environment')
    from pyproject_fmt import run

    with TemporaryDirectory(dir='/work') as scratch:
        path = Path(scratch) / 'pyproject.toml'
        path.write_bytes(Path(os.environ['CI_CONFIG_SOURCE']).read_bytes())
        try:
            status = run(['--check', '--no-print-diff', str(path)])
        except (OSError, ValueError, SystemExit) as exc:
            pytest.skip(f'Formatter could not run: {exc}')
    if status not in (0, 1):
        pytest.skip(f'Unexpected formatter status: {status}')
    assert status == 0, 'Formatter check failed'
'''
PARSEHEALTHLOG_HARNESS = '''def test_parser_imports():
    from tqdm import tqdm
    from dateutil.parser import parse as date_parse
    import pandas as pd

    assert callable(tqdm) and callable(date_parse) and callable(pd.DataFrame)
'''
CAPSULE_HARNESS = '''import pytest


def test_fastapi_import():
    try:
        from fastapi import FastAPI
    except ModuleNotFoundError as error:
        if error.name != "fastapi":
            pytest.skip(f"Unrelated import failure: {error}")
        pytest.fail("pyproject.toml: FastAPI required by capsule_mcp/server.py:17 is missing")
    except ImportError as error:
        pytest.skip(f"Installed FastAPI could not expose its public API: {error}")
    assert callable(FastAPI)
'''

DEPENDENCY_HARNESS = r'''import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

def test_dependency_resolves():
    source = Path(os.environ["CI_CONFIG_SOURCE"])
    entries = [(index, line) for index, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1)
               if line.startswith("streamlit-cookies-controller")]
    if len(entries) != 1 or not re.fullmatch(r"streamlit-cookies-controller>=\d+\.\d+\.\d+", entries[0][1]):
        pytest.skip("The pinned simple requirement was not found")
    line, requirement = entries[0]
    try:
        result = subprocess.run([sys.executable, "-I", "-m", "pip", "--isolated", "install",
                                 "--dry-run", "--ignore-installed", "--no-index", "--no-deps",
                                 "--disable-pip-version-check", "--no-cache-dir",
                                 "--find-links=/configuration-harness/wheels", requirement],
                                capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as error:
        pytest.skip(f"Could not finish the offline pip dry-run: {error}")
    output = result.stdout + result.stderr
    if result.returncode == 0 and "Would install streamlit-cookies-controller-0.0.4" in output:
        return
    if result.returncode != 1 or "No matching distribution found for " + requirement not in output:
        pytest.skip("Unexpected pip dry-run result: " + output)
    pytest.fail(f"{source}:{line}: {output}")
'''


def recipe(case):
    if case.get('configuration_recipe') == 'original_loki_import':
        if (case.get('source_case_id'), case.get('repo_url'), case.get('experiment_role'),
                case.get('base'), case.get('head')) != (
                'aidev-3155256809', 'https://github.com/tumf/grafana-loki-mcp', 'validation',
                '49def9e6816a21557ca9b6186ea943b0a133820b', '7bc6f72703133f129e929472b608186616c24f2d'):
            raise ValueError('Loki import requires exact original revision and validation role')
        return LOKI_POLICY, LOKI_TARGET, LOKI_QUALIFICATION, LOKI_HARNESS
    if 'configuration_recipe' not in case:
        return POLICY, TARGET, QUALIFICATION, HARNESS
    if case.get('configuration_recipe') in dependency_closure.KINDS:
        spec = dependency_closure.definition(case)
        return tuple(spec[key] for key in ('policy', 'target', 'qualification', 'harness'))
    if case.get('configuration_recipe') in {'generic_setuptools_metadata', 'generic_hatchling_metadata'}:
        if (case.get('local_configuration_check') is not True or case.get('source_kind') != 'aidev'
                or case.get('dataset_protocol') != 'dataset-v2' or case.get('allowed_file') != 'pyproject.toml'):
            raise ValueError('Generic metadata check requires original AIDev root pyproject provenance')
        # provenance() still verifies the complete original one-file PR, pinned
        # Git blobs/license, empty test delta and the isolated owned harness.
        if case['configuration_recipe'] == 'generic_hatchling_metadata':
            return HATCH_METADATA_POLICY, HATCH_METADATA_TARGET, HATCH_METADATA_QUALIFICATION, HATCH_METADATA_HARNESS
        return METADATA_POLICY, METADATA_TARGET, METADATA_QUALIFICATION, METADATA_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_filetype_import', 'aidev-4125407103', 'https://github.com/podonos/podonos-pysdk',
            '1d74f7ab0779395c9ad8db7d12d181e6fdbbae1b', 'af7552b6f09765cead2756ffec0539d0b543497b', 'test'):
        return PODONOS_IMPORT_POLICY, PODONOS_IMPORT_TARGET, PODONOS_IMPORT_QUALIFICATION, PODONOS_IMPORT_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_excel_import', 'aidev-3971396388', 'https://github.com/daedalus/agp_tool',
            'fd3872523a2cf3aaaf0172d7488ee82a66af1c57', '90cc976300cfd34806a4cce338477fedaf64ca5d', 'validation'):
        return AGP_IMPORT_POLICY, AGP_IMPORT_TARGET, AGP_IMPORT_QUALIFICATION, AGP_IMPORT_HARNESS

    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_rich_import', 'aidev-3904038329', 'https://github.com/colinmakerofthings/video-sweep',
            '48f6795f683202cbc22258a4851435af6b1ea7a9', 'ecc76f59572eafc134adf67d51f656822c84ae6b', 'validation'):
        return VIDEO_IMPORT_POLICY, VIDEO_IMPORT_TARGET, VIDEO_IMPORT_QUALIFICATION, VIDEO_IMPORT_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_croniter_import', 'aidev-3291576766', 'https://github.com/STAFE-GROUP-AB/2do-developer',
            '773ba8081b16b83d0dbfa2f9f87791391f7e526c', 'e48faed1bd98a08e3ac08b716c8ae3675747a139', 'train'):
        return TWODO_IMPORT_POLICY, TWODO_IMPORT_TARGET, TWODO_IMPORT_QUALIFICATION, TWODO_IMPORT_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'missing_parent_probe', 'aidev-3854985534', 'https://github.com/jamesdwilson/nomadcast',
            '1b84990af7c98ebc94262b0d36bb4a29adfbaed9', '293e1957f60b67186f759c88ca756c96e50b5c90', 'train'):
        return NOMADCAST_POLICY, NOMADCAST_TARGET, NOMADCAST_QUALIFICATION, NOMADCAST_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_prettytable_import', 'aidev-3908146518', 'https://github.com/mitchellostrow/DSA',
            '67516a915a8db34786367029161201ec97f2e303', '34ef07057a9a9745450309658481cdaab2f4e85c', 'train'):
        return DSA_IMPORT_POLICY, DSA_IMPORT_TARGET, DSA_IMPORT_QUALIFICATION, DSA_IMPORT_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'pyproject_format_check', 'aidev-4168644557', 'https://github.com/adamtheturtle/openapi-mock',
            '80a817ddc75f963432e86acbbedf18ef2e4f0468', 'b7408f98497179bbacb85223e6a3df6135eb5c42', 'validation'):
        return OPENAPI_FORMAT_POLICY, OPENAPI_FORMAT_TARGET, OPENAPI_FORMAT_QUALIFICATION, OPENAPI_FORMAT_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_parser_import', 'aidev-3120908793', 'https://github.com/tsilva/parsehealthlog',
            '72731e78c89347b19427a566936758b5925a5c8c', 'c2e36e4a70324916c6923bfc0e84e3a9ce65662b', 'validation'):
        return PARSEHEALTHLOG_POLICY, PARSEHEALTHLOG_TARGET, PARSEHEALTHLOG_QUALIFICATION, PARSEHEALTHLOG_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'), case.get('base'),
            case.get('head'), case.get('experiment_role')) == (
            'role_isolated_fastapi_import', 'aidev-3126899461', 'https://github.com/fuzzylabs/capsule-mcp',
            '734a123a7ce8995fae881497d574f694f5c2683d', '2323b63308ced456350a164ef7a173586c4ac4cd', 'test'):
        return CAPSULE_POLICY, CAPSULE_TARGET, CAPSULE_QUALIFICATION, CAPSULE_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'),
            case.get('base'), case.get('head'), case.get('experiment_role')) == (
            'offline_pip_requirement', 'aidev-4014994683', 'https://github.com/chanubc/Alfredo-Hybrid-RAG',
            '635374008cee64d993aa228177fb0cfffe503886', 'f3b6d606deda2c0523ee02c1920e5774d6b3b93c', 'validation'):
        return DEPENDENCY_POLICY, DEPENDENCY_TARGET, DEPENDENCY_QUALIFICATION, DEPENDENCY_HARNESS
    if (case['configuration_recipe'], case.get('source_case_id'), case.get('repo_url'),
            case.get('base'), case.get('head')) != (
            'setuptools_project_metadata', 'aidev-3797621902', 'https://github.com/ansible/aap-rag-content',
            '5fc49894b2b0961ecb62414a5b50bfd70ab4709d', '3096e87afc849b935f24eaa02216520a787c033c'):
        raise ValueError('Metadata validation requires the pinned AIDev recipe')
    return METADATA_POLICY, METADATA_TARGET, METADATA_QUALIFICATION, METADATA_HARNESS


def fixed_install_options(case):
    return ('--no-binary=odfpy',) if recipe(case)[0] == AGP_IMPORT_POLICY else ()


def isolated_fixed_dependencies(case):
    if case.get('configuration_recipe') in dependency_closure.KINDS:
        return dependency_closure.pinned_closures(case)['added']
    if case.get('configuration_recipe') == 'role_isolated_filetype_import':
        return PODONOS_IMPORT_FIXED_DEPENDENCIES
    if case.get('configuration_recipe') == 'role_isolated_excel_import':
        return AGP_IMPORT_FIXED_DEPENDENCIES
    if case.get('configuration_recipe') == 'role_isolated_rich_import':
        return VIDEO_IMPORT_FIXED_DEPENDENCIES
    if case.get('configuration_recipe') == 'role_isolated_croniter_import':
        return TWODO_IMPORT_FIXED_DEPENDENCIES
    if case.get('configuration_recipe') == 'role_isolated_prettytable_import':
        return DSA_IMPORT_FIXED_DEPENDENCIES
    if case.get('configuration_recipe') == 'role_isolated_fastapi_import':
        return (CAPSULE_FIXED_DEPENDENCY,)
    if case.get('configuration_recipe') == 'role_isolated_parser_import':
        return PARSEHEALTHLOG_FIXED_DEPENDENCIES
    return ()


def provenance(case):
    policy, _, _, _ = recipe(case)
    filename = 'requirements.txt' if policy in (DEPENDENCY_POLICY, PARSEHEALTHLOG_POLICY) else 'pyproject.toml'
    core_spec = (dependency_closure.definition(case)
                 if case.get('configuration_recipe') in dependency_closure.KINDS else None)
    if core_spec:
        filename = core_spec['file']
    if policy == NOMADCAST_POLICY:
        filename = 'nomadcastd/fetchers.py'
    if policy == LOKI_POLICY:
        filename = 'grafana_loki_mcp/server.py'
    expected_image = (core_spec.get('python_image', 'python:3.11-slim-bookworm') if core_spec else
                      'python:3.10-slim-bookworm' if policy == CAPSULE_POLICY else 'python:3.11-slim-bookworm')
    if (case.get('local_compilation_check') or case.get('allowed_file') != filename
            or case.get('python_image') != expected_image
            or case.get('python_paths', ['.']) != ['.'] or case.get('system_tools', [])
            or case.get('writable_dirs', []) or case.get('stdlib_distutils', False)
            or case.get('git_test_fixture') or case.get('scm_build_version')):
        raise ValueError('Configuration checks require the declared file and isolated Python recipe')
    pins = {CAPSULE_POLICY: CAPSULE_DEPENDENCIES, PARSEHEALTHLOG_POLICY: PARSEHEALTHLOG_DEPENDENCIES,
            OPENAPI_FORMAT_POLICY: OPENAPI_FORMAT_DEPENDENCIES,
            HATCH_METADATA_POLICY: HATCH_METADATA_PINS,
            LOKI_POLICY: LOKI_PINS}.get(policy, ())
    auxiliary_files = ()
    closures = None
    if core_spec:
        closures = dependency_closure.pinned_closures(case)
        pins, auxiliary_files = closures['base'], core_spec['auxiliary_files']
    if (case.get('source_case_id') == 'aidev-4139291568'
            and case.get('repo_url') == 'https://github.com/CesarManzoCode/HiperForge'
            and case.get('base') == '1a4de020da1e402f43d5e8a4a94d43d8fdaf0ee0'
            and case.get('head') == '0c5890de327dd2d4c55ea756bf1792857c166d0c'):
        pins = HIPERFORGE_BACKEND_PINS
    info = source_provenance(case, policy, 'local_configuration_check', 'configuration',
                             pinned_dependencies=pins, auxiliary_files=auxiliary_files)
    if closures and info['source_blobs'] != closures['source_blobs']:
        raise ValueError('Original root metadata blobs differ from the full-core resolution')
    if policy == DEPENDENCY_POLICY:
        wheel = cached_file(info['wheel'], DEPENDENCY_WHEEL_SHA256)
        if wheel.name != DEPENDENCY_WHEEL:
            raise ValueError('Unexpected offline dependency wheel name')
    return info


def prepare(case, work, evidence):
    info = provenance(case)
    verify_sources(case, info, work)
    policy, target, qualification, harness = recipe(case)
    file = work / 'configuration-harness' / target.split('::')[0]
    file.parent.mkdir()
    file.write_text(harness, encoding='utf-8', newline='\n')
    metadata = {'policy': policy, 'harness_sha256': sha256(file), 'target': target,
                'qualification': qualification}
    if policy == DEPENDENCY_POLICY:
        wheels = file.parent / 'wheels'
        wheels.mkdir()
        copyfile(cached_file(info['wheel'], DEPENDENCY_WHEEL_SHA256), wheels / DEPENDENCY_WHEEL)
        metadata['wheel_sha256'] = DEPENDENCY_WHEEL_SHA256
    write_json(evidence / 'configuration-harness.json', metadata)
    return metadata


def check(case, gate):
    if not case.get('local_configuration_check'):
        return
    info = provenance(case)
    context = Path(gate['context'])
    verify_sources(case, info, context)
    metadata = gate.get('configuration_harness') or {}
    policy, target, _, harness = recipe(case)
    file = context / 'configuration-harness' / target.split('::')[0]
    if (metadata.get('policy') != policy or metadata.get('target') != target
            or file.is_symlink() or not file.is_file() or not file.resolve().is_relative_to(context.resolve())
            or sha256(file) != metadata.get('harness_sha256')
            or file.read_bytes() != harness.encode('utf-8')):
        raise ValueError('Configuration harness changed or missing')
    if policy == DEPENDENCY_POLICY:
        wheel = file.parent / 'wheels' / DEPENDENCY_WHEEL
        if (wheel.is_symlink() or not wheel.is_file() or not wheel.resolve().is_relative_to(context.resolve())
                or metadata.get('wheel_sha256') != DEPENDENCY_WHEEL_SHA256 or sha256(wheel) != DEPENDENCY_WHEEL_SHA256):
            raise ValueError('Configuration wheel changed or missing')


def export_metadata_validation(run_id, assessment_path, destination, binding):
    """Bind the new test origin without changing the frozen V5 input exporter."""
    return export_configuration(run_id, assessment_path, destination, binding, METADATA_POLICY)


def export_configuration(run_id, assessment_path, destination, binding, expected_policy):
    from .input_protocol_v5 import export_real_bound

    raw = read_json(run_path(run_id) / 'manifest.json')
    policy, _, qualification, _ = recipe(raw['source'])
    if policy != expected_policy or raw.get('test_reference_origin') != policy:
        raise ValueError('Expected evidence from the pinned configuration recipe')
    metadata = export_real_bound(run_id, assessment_path, destination, binding)
    metadata['source_test_reference_policy'] = policy
    metadata['source_test_reference_qualification'] = qualification
    write_json(Path(destination) / 'manifest.json', metadata)
    return metadata
