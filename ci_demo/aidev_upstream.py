"""Original AIDev pytest provenance; local expectations remain separate from gold."""
import re
from pathlib import Path

from .common import ROOT, CACHE, read_json, sha256

POLICY = 'aidev_original_pytest_v1'


def provenance(case):
    from .upstream_tests import cached_file
    from .multicase import is_test, patch_paths, safe_relative
    if (case.get('test_reference_policy') != POLICY or case.get('source_kind') != 'aidev'
            or case.get('dataset_protocol') != 'dataset-v2' or case.get('split') != 'development'
            or case.get('experiment_role') not in {'train', 'validation', 'test'}
            or case.get('source_id_matching', 'exact') != 'exact'
            or case.get('dataset_revision') != 'b8dc67df93e7c11f6f20c84129db7232eb1ec253'
            or case.get('fail_to_pass') or case.get('pass_to_pass')):
        raise ValueError('Original AIDev local pytest policy required; no dataset references may be replaced')
    info = read_json(cached_file(case['upstream_test_provenance'], case['upstream_test_provenance_sha256']))
    inspection = read_json(cached_file(info['inspection']['path'], info['inspection']['sha256']))
    source = read_json(cached_file(info['source_record'], info['source_record_sha256']))
    pr = read_json(cached_file(info['pr_metadata'], info['pr_metadata_sha256']))
    files = read_json(cached_file(info['pr_files'], info['pr_files_sha256']))
    scope = (case['source_case_id'], case['repo_url'].removeprefix('https://github.com/'),
             case['experiment_role'], case['base'], case['head'])
    if (info.get('policy') != POLICY or scope != tuple(inspection[k] for k in ('source_case_id', 'repo', 'role', 'base', 'head'))
            or source['id'] != case.get('record_id') or case['source_case_id'] != 'aidev-' + str(source['id'])
            or source['repo_url'] != 'https://api.github.com/repos/' + scope[1]
            or source['number'] != pr['number'] or source['merged_at'] != pr.get('merged_at')
            or not pr.get('merged_at') or info['source_record_sha256'] != case['source_record_sha256']
            or case['license'] != inspection['pinned_license']['family']):
        raise ValueError('Original AIDev identity, role, revision or license differs')
    for role in ('base', 'head'):
        if (pr[role]['sha'] != case[role] or not re.fullmatch('[0-9a-f]{40}', case[role])
                or pr[role]['repo']['full_name'] != scope[1] or pr[role]['repo'].get('fork') is not False):
            raise ValueError('Original canonical commit/fork proof differs')
    if (not isinstance(files, list) or not files or len(files) != pr['changed_files']
            or files != inspection['changed_files']
            or any(f['status'] not in {'modified', 'added'} for f in files)):
        raise ValueError('Complete original PR delta required')
    paths = [safe_relative(f['filename']) for f in files]
    if len(set(paths)) != len(paths):
        raise ValueError('Duplicate original delta paths')
    for field, expected in (('repair_patch', {p for p in paths if not is_test(p)}),
                            ('test_patch', {p for p in paths if is_test(p)})):
        file = cached_file(case[field], case[field + '_sha256'])
        if (sha256(file) != info[field + '_sha256']
                or set(patch_paths(file.read_text(encoding='utf-8'))) != expected or not expected):
            raise ValueError('Incomplete or changed original product/test patch')
    head = read_json(cached_file(inspection['trees']['head']['path'], inspection['trees']['head']['sha256']))
    products = info['product_blobs']
    if ({row['path'] for row in products} != {p for p in paths if not is_test(p)}
            or len(products) != len({row['path'] for row in products})
            or any(head[row['path']]['blob'] != row['upstream_blob'] for row in products)):
        raise ValueError('Original repaired product Git blobs differ')
    frozen = info['original_frozen_test_blobs']
    if (set(frozen) != set(case['frozen_test_files'])
            or not {p for p in paths if is_test(p)}.issubset(frozen)):
        raise ValueError('Original changed tests and harness must remain complete')
    for path, blob in frozen.items():
        safe_relative(path)
        if ((not is_test(path) and Path(path).name != 'conftest.py')
                or head[path]['mode'] not in {'100644', '100755'} or head[path]['blob'] != blob):
            raise ValueError('Only exact regular original head tests/conftest allowed')
    targets = case['test_targets']
    failures, passes = case.get('local_expected_failures', []), case.get('local_expected_passes', [])
    if (not failures or len(targets) > 40 or len(set(targets)) != len(targets)
            or len(set(failures + passes)) != len(failures + passes)
            or set(targets) != set(failures + passes)
            or failures != info['local_expected_failures'] or passes != info['local_expected_passes']):
        raise ValueError('Bounded separately declared original local expectations required')
    for target in targets:
        file, sep, node = target.partition('::')
        if file not in frozen or not sep or not re.fullmatch(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*', node):
            raise ValueError('Explicit original local pytest node required')
    return info


def verify_harness(case, tree):
    """Check original frozen Git bytes without importing/AST-parsing source."""
    import hashlib
    info = provenance(case)
    tree = Path(tree)
    for path, blob in info['original_frozen_test_blobs'].items():
        file = tree / path
        if file.is_symlink() or not file.resolve().is_relative_to(tree.resolve()):
            raise ValueError('Original harness escaped source tree')
        data = file.read_bytes()
        if hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest() != blob:
            raise ValueError('Original frozen pytest harness changed')
