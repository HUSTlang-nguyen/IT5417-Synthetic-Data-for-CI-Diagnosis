"""Validate an original full-core dependency resolution before an isolated import check."""
import re
from urllib.parse import urlparse

from .common import read_json
from .upstream_tests import cached_file

POLICY = 'local_role_isolated_full_core_nltk_import_v1'
TARGET = 'test_nltk_import.py::test_nltk_import'
QUALIFICATION = ('Local Python3.11 import availability with the complete pinned core dependency closure; '
                 'no project import/installation, corpus/model download, chunking, upstream test or historical CI claim')
HARNESS = '''def test_nltk_import():
    import nltk

    assert callable(nltk.sent_tokenize)
'''
SOURCE_SCOPE = ('aidev-3127786300', 'https://github.com/scottfalconer/compact-memory', 'test',
                'a3970155070a7c84cf07ccad6e691449e5870da9', '9b144d81aaf1036a24f574309a82912de0857887')
PROOF_SHA256 = '04a21ddf582343676089b19cb96c0d4a6cb515a70613d074fbafb7ac54aaaa4a'
CORE_NAMES = ('openai', 'tiktoken', 'numpy', 'faiss-cpu', 'click', 'tqdm', 'pydantic', 'pyyaml',
              'typer', 'portalocker', 'rich', 'platformdirs')
ADDED_NAMES = {'nltk', 'defusedxml', 'joblib', 'cloudpickle'}
AUXILIARY_FILES = ('.codex/setup.sh',)
KINDS = ('role_isolated_full_core_nltk_import', 'role_isolated_full_core_import')
IMPORT_POLICY = 'local_role_isolated_full_core_import_v1'
IMPORT_QUALIFICATION = ('Local Python3.11 import availability with the complete pinned core dependency closure; '
                        'no project installation/import, application/plugin/client/API/model execution, '
                        'upstream regression, functional generator seed or historical CI claim')

# Recipe-owned source contracts, not case-supplied import strings or auxiliary allowlists.
IMPORT_SCOPES = {
    'aidev-3605722985': {
        'scope': ('aidev-3605722985', 'https://github.com/osoleve/glitchlings', 'validation',
                  'ff3de09009832c316465e17fb22b11050925bbb7', '7c82441e20eb44b4c166eb86a99f929e00d95f15'),
        'proof_sha256': '2171b7b7951118d1a9e2ce5f28beb81fb96be8417340d704159eb270165ba52f',
        'core_names': ('tomli', 'pyyaml'),
        'expected_addition': "importlib-resources>=5.0.0; python_version < '3.11'",
        'added_names': frozenset({'importlib-resources'}), 'file': 'pyproject.toml', 'declaration_kind': 'pep621',
        'auxiliary_files': ('.beads/issues.jsonl', 'src/glitchlings/zoo/assets/__init__.py'),
        'target_python': '3.10', 'python_image': 'python:3.10-slim-bookworm',
        'original_requirements': {
            'base': ("tomli>=2.0.1; python_version < '3.11'", 'pyyaml>=6.0.0'),
            'head': ("tomli>=2.0.1; python_version < '3.11'",
                     "importlib-resources>=5.0.0; python_version < '3.11'", 'pyyaml>=6.0.0')},
        'active_direct_names': {'base': ('tomli', 'pyyaml'), 'head': ('tomli', 'importlib-resources', 'pyyaml')},
        'qualification': ('Local Python3.10 import availability with the complete original marker-aware runtime core; '
                          'no project import/installation, Rust build, asset/application/API/model operation, '
                          'upstream regression or historical CI claim'),
        'target': 'test_core_import.py::test_core_import',
        'harness': 'def test_core_import():\n    from importlib_resources.abc import Traversable\n\n    assert callable(Traversable)\n',
    },
    'aidev-3125859928': {
        'scope': ('aidev-3125859928', 'https://github.com/scottfalconer/compact-memory', 'test',
                  '62711bc6954874cf307f06a61e314a6bc8288fea', '5bb772091627a7f295e39c67d50d620383da19a5'),
        'proof_sha256': 'fbd750f99f9832b5e0f40ec2ccc06a99610a2be47ca99c3e9b92670797aeccff',
        'core_names': CORE_NAMES[:-1], 'expected_addition': 'platformdirs',
        'added_names': frozenset({'platformdirs'}), 'file': 'pyproject.toml', 'declaration_kind': 'pep621',
        'auxiliary_files': ('README.md', 'CHANGELOG.md'),
        'target': 'test_core_import.py::test_core_import',
        'harness': 'def test_core_import():\n    from platformdirs import user_data_dir\n\n    assert callable(user_data_dir)\n',
    },
    'aidev-3934148075': {
        'scope': ('aidev-3934148075', 'https://github.com/KleinerBaum/Miris-Mikroabenteuer-Guide-2026', 'train',
                  '036523113aefdf1eab124ff4982e340feaa05809', '38ae2dc99a5e13ea3b8e855b3d3280ed5323253f'),
        'proof_sha256': 'ff81955ac318021ec337b6450fe84dc0fa0e4fa1b8d9259b0ba3a94fb3629d41',
        'core_names': ('streamlit', 'pydantic', 'pyyaml', 'pandas', 'requests', 'apscheduler', 'pytz',
                       'google-api-python-client', 'google-auth-httplib2', 'google-auth-oauthlib', 'google-auth'),
        'expected_addition': 'openai>=1.0',
        'added_names': frozenset({'openai', 'httpx2', 'httpcore2', 'jiter', 'sniffio', 'truststore'}),
        'file': 'requirements.txt', 'declaration_kind': 'requirements',
        'auxiliary_files': ('README.md', 'CHANGELOG.md', 'src/mikroabenteuer/openai_activity_service.py'),
        'target': 'test_core_import.py::test_core_import',
        'harness': 'def test_core_import():\n    from openai import OpenAI\n\n    assert callable(OpenAI)\n',
    },
}


def definition(case):
    """Resolve only the recipe-owned, exact source/revision/role contract."""
    kind = case.get('configuration_recipe')
    if kind == KINDS[0]:
        spec = {'scope': SOURCE_SCOPE, 'proof_sha256': PROOF_SHA256, 'core_names': CORE_NAMES,
                'expected_addition': 'nltk', 'added_names': ADDED_NAMES, 'file': 'pyproject.toml',
                'auxiliary_files': AUXILIARY_FILES, 'policy': POLICY, 'target': TARGET,
                'qualification': QUALIFICATION, 'harness': HARNESS}
    elif kind == KINDS[1] and case.get('source_case_id') in IMPORT_SCOPES:
        spec = {**IMPORT_SCOPES[case['source_case_id']], 'policy': IMPORT_POLICY}
        spec.setdefault('qualification', IMPORT_QUALIFICATION)
    else:
        raise ValueError('Unknown full-core import contract')
    actual = tuple(case.get(key) for key in ('source_case_id', 'repo_url', 'experiment_role', 'base', 'head'))
    if actual != spec['scope']:
        raise ValueError('Full-core import requires the exact original source, commits and split role')
    return spec


def check_scope(case):
    definition(case)


def pinned_closures(case):
    """Return wheel-URL/hash pins; never execute/install/import any source or dependency."""
    spec = definition(case)
    scope = spec['scope']
    if case.get('core_dependency_proof_sha256') != spec['proof_sha256']:
        raise ValueError('Original full-core resolution proof hash changed')
    proof = read_json(cached_file(case['core_dependency_proof'], spec['proof_sha256']))
    binding = proof.get('binding', {})
    if (proof.get('status') != 'verified_dependency_delta' or proof.get('source_executions') != 0
            or proof.get('model_calls') != 0 or proof.get('package_installations') != 0
            or proof.get('dependency_present') != {'base': False, 'head': True}
            or binding.get('source_case_id') != scope[0] or binding.get('role') != scope[2]
            or binding.get('repo') != scope[1].removeprefix('https://github.com/')
            or binding.get('expected_core_names') != list(spec['core_names'])
            or binding.get('expected_addition') != spec['expected_addition']
            or ('declaration_kind' in spec and (binding.get('declaration_kind') != spec['declaration_kind']
                                               or binding.get('declaration') != spec['file']))
            or any(binding.get('files', {}).get(role, {}).get('commit') != commit
                   for role, commit in zip(('base', 'head'), scope[3:]))):
        raise ValueError('Resolution proof does not bind the complete original core contract')
    if spec.get('target_python'):
        target = spec['target_python']
        if (proof.get('kind') != 'original_complete_core_binary_resolution_v4'
                or proof.get('target_python') != target or binding.get('target_python') != target
                or proof.get('marker_environment', {}).get('python_version') != target
                or proof.get('marker_environment', {}).get('sys_platform') != 'linux'
                or proof.get('requires_python') != {'base': '>=3.10', 'head': '>=3.10'}
                or any(proof[role].get('direct_requirements') != list(spec['original_requirements'][role])
                       or proof[role].get('active_direct_names') != list(spec['active_direct_names'][role])
                       for role in ('base', 'head'))):
            raise ValueError('Actual runtime/markers/original complete declarations differ from the owned source contract')
    resolved = {role: proof[role]['resolved'] for role in ('base', 'head')}
    if (not set(spec['core_names']) <= set(resolved['base'])
            or set(spec['added_names']) & set(resolved['base'])
            or set(resolved['head']) - set(resolved['base']) != set(spec['added_names'])
            or any(resolved['head'].get(name) != data for name, data in resolved['base'].items())):
        raise ValueError('Full baseline closure was reduced or fixed changed baseline versions/bytes')
    result = {}
    for role, packages in resolved.items():
        pins = []
        for name, data in sorted(packages.items()):
            url = data.get('url', '')
            parsed = urlparse(url)
            if (not re.fullmatch('[a-z0-9][a-z0-9-]*', name)
                    or not isinstance(data.get('version'), str) or not data['version']
                    or not re.fullmatch('[0-9a-f]{64}', data.get('sha256', ''))
                    or parsed.scheme != 'https' or parsed.netloc != 'files.pythonhosted.org'
                    or parsed.query or parsed.fragment or not parsed.path.endswith('.whl')):
                raise ValueError('Only hash-pinned binary index wheels are admitted')
            pins.append(name + ' @ ' + url + '#sha256=' + data['sha256'])
        result[role] = tuple(pins)
    result['added'] = tuple(pin for pin in result['head'] if pin not in result['base'])
    result['source_blobs'] = {role: binding['files'][role]['git_blob'] for role in ('base', 'head')}
    return result
