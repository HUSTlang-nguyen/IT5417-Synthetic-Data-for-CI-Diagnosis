"""Pinned offline wheel fixtures for unchanged upstream pip functional tests."""
import json
from pathlib import Path
import re
import shutil

from .common import ROOT, CACHE, read_json, write_json, sha256

SCHEMA = 'pip-functional-wheels-v1'
INPUTS = frozenset({'noxfile.py', 'tests/requirements.txt',
                    'tests/requirements-common_wheels.txt', 'tests/conftest.py'})
PACKAGES = frozenset({'setuptools', 'wheel', 'coverage'})
DESTINATION = 'tests/data/common_wheels'


def cached(path, digest):
    from .multicase import safe_relative
    literal = ROOT / safe_relative(path)
    if (literal.is_symlink() or not literal.resolve().is_relative_to(CACHE.resolve())
            or not literal.is_file() or not isinstance(digest, str)
            or not re.fullmatch('[0-9a-f]{64}', digest)
            or sha256(literal) != digest):
        raise ValueError('Offline test asset escaped cache or changed')
    return literal


def provenance(case):
    if 'pip_test_assets' not in case:
        return None
    binding = case['pip_test_assets']
    if (case.get('repo_url') != 'https://github.com/pypa/pip'
            or case.get('source_kind') != 'swebench'
            or case.get('dataset_protocol') != 'dataset-v2'
            or case.get('experiment_role') != 'train'
            or case.get('test_reference_policy') != 'upstream_pr_recovered_v1'
            or case.get('python_image') != 'python:3.9-slim-bookworm'
            or case.get('install_project', True)
            or case.get('test_workdir') != 'work'
            or not isinstance(binding, dict) or set(binding) != {'path', 'sha256'}):
        raise ValueError('Offline pip wheels require the declared recovered train recipe')
    info = read_json(cached(binding['path'], binding['sha256']))
    if (info.get('schema') != SCHEMA or info.get('source_case_id') != case.get('source_case_id')
            or info.get('base') != case.get('base')
            or set(info.get('source_inputs', {})) != INPUTS):
        raise ValueError('Offline test assets have different source provenance')
    for digest in info['source_inputs'].values():
        if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('Original fixture input hashes required')
    wheels = info.get('wheels')
    if not isinstance(wheels, list) or len(wheels) != 3:
        raise ValueError('Exactly three upstream common wheels required')
    names, files = set(), set()
    for item in wheels:
        name, version, filename = item['name'], item['version'], item['filename']
        if (name not in PACKAGES or name in names or filename in files
                or not isinstance(version, str) or not re.fullmatch(r'[0-9]+(?:\.[0-9]+){1,3}', version)
                or not isinstance(filename, str)
                or not re.fullmatch(re.escape(name + '-' + version) + r'-[A-Za-z0-9_.+-]+\.whl', filename)
                or not isinstance(item['bytes'], int) or isinstance(item['bytes'], bool)
                or not 0 < item['bytes'] <= 16 * 1024**2):
            raise ValueError('Invalid or duplicate pinned wheel')
        path = cached(item['path'], item['sha256'])
        if path.name != filename or path.stat().st_size != item['bytes']:
            raise ValueError('Wheel name or size changed')
        names.add(name)
        files.add(filename)
    if names != PACKAGES:
        raise ValueError('Incomplete common wheel fixture')
    return info


def prepare(case, context, evidence):
    info = provenance(case)
    if info is None:
        return None
    context = Path(context)
    for role in ('base', 'head'):
        for path, digest in info['source_inputs'].items():
            target = context / role / path
            if (target.is_symlink() or not target.resolve().is_relative_to((context / role).resolve())
                    or sha256(target) != digest):
                raise ValueError('Original functional fixture differs between source roles')
        destination = context / role / DESTINATION
        if destination.is_symlink() or (destination.exists() and any(destination.iterdir())):
            raise ValueError('Offline assets must not overwrite tracked fixture data')
    folder = context / 'pip-test-assets'
    folder.mkdir(exist_ok=False)
    inventory = {}
    for item in info['wheels']:
        target = folder / item['filename']
        shutil.copyfile(cached(item['path'], item['sha256']), target)
        if sha256(target) != item['sha256']:
            raise ValueError('Offline asset copy changed')
        inventory[item['filename']] = item['sha256']
    result = {'manifest': case['pip_test_assets'], 'inventory': inventory,
              'destination': DESTINATION, 'source_inputs': info['source_inputs']}
    write_json(Path(evidence) / 'pip-test-assets.json', result)
    return result


def docker_steps(assets):
    if assets is None:
        return ''
    # Only data is copied into the image; original exported trees stay unchanged.
    program = ('from pathlib import Path; import shutil; '
               'files=list(Path("/pip-test-assets").glob("*.whl")); '
               '[((Path("/source")/role/"tests/data/common_wheels").mkdir(parents=True,exist_ok=True), '
               '[shutil.copyfile(f,Path("/source")/role/"tests/data/common_wheels"/f.name) for f in files]) '
               'for role in ("base","head")]')
    return 'COPY pip-test-assets /pip-test-assets\nRUN ' + json.dumps(['python', '-c', program]) + '\n'


def check(case, gate):
    info = provenance(case)
    if info is None:
        return
    expected = {'manifest': case['pip_test_assets'],
                'inventory': {w['filename']: w['sha256'] for w in info['wheels']},
                'destination': DESTINATION, 'source_inputs': info['source_inputs']}
    if gate.get('pip_test_assets') != expected:
        raise ValueError('Offline test asset gate changed')
    folder = Path(gate['context']) / 'pip-test-assets'
    actual = {p.name: sha256(p) for p in folder.iterdir() if p.is_file() and not p.is_symlink()}
    if actual != expected['inventory'] or len(list(folder.iterdir())) != 3:
        raise ValueError('Offline test wheel context changed')
