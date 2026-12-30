"""Prepare explicitly reviewed original AIDev pytest harnesses; never execute source."""
import argparse
import re
import subprocess

from .batch import batch_lock
from .common import ROOT, CACHE, NO_CONSOLE, now, read_json, sha256, write_json
from .data_study import DataStudy
from .dataset_experiment import freeze_plan
from .multicase import is_test, safe_relative, validate_case, patch_paths
from .source_inspection import checked_record
from .source_roles import allowed_sources
from .aidev_upstream import POLICY


def validate_request(value, inspection, row, files):
    """A request declares local expectations, never dataset-supplied F2P/P2P."""
    if (value.get('schema') != 'aidev-original-pytest-request-v1'
            or value.get('source_case_id') != inspection['source_case_id']
            or value.get('role') != inspection['role'] or value.get('role') != row['proposed_role']
            or value.get('license_scope_reviewed') is not True
            or not isinstance(value.get('qualification'), str) or not value['qualification']
            or not re.fullmatch(r'real700-[a-z0-9-]{1,30}', value.get('name', ''))):
        raise ValueError('Explicit original identity, license scope and qualification required')
    if value.get('python_image') != 'python:3.11-slim-bookworm':
        raise ValueError('Only reviewed Python3.11 original environments supported by this intake')
    if value.get('pytest_version', '8.3.5') not in {'7.4.4', '8.3.5'}:
        raise ValueError('Reviewed pytest version required')
    product = [f['filename'] for f in files if not is_test(f['filename'])]
    if (value.get('allowed_file') not in product or not value['allowed_file'].endswith('.py')
            or any(f['status'] not in {'modified', 'added'} for f in files)):
        raise ValueError('Need original production Python file and no removed/renamed paths')
    frozen = value.get('frozen_test_files', [])
    changed_tests = {f['filename'] for f in files if is_test(f['filename'])}
    if (not changed_tests or not isinstance(frozen, list) or len(frozen) > 12
            or len(set(frozen)) != len(frozen) or not changed_tests.issubset(frozen)):
        raise ValueError('Retain every original changed test and explicit required conftest')
    for path in frozen:
        safe_relative(path)
        if not is_test(path) and path.rsplit('/', 1)[-1] != 'conftest.py':
            raise ValueError('Frozen harness must be original tests/conftest')
    targets = value.get('test_targets', [])
    failures, passes = value.get('local_expected_failures', []), value.get('local_expected_passes', [])
    if (not targets or len(targets) > 40 or len(set(targets)) != len(targets)
            or len(set(failures + passes)) != len(failures + passes)
            or not failures or set(failures) & set(passes) or set(targets) != set(failures + passes)):
        raise ValueError('Declare each selected original test exactly once as a local expectation')
    for target in targets:
        file, separator, node = target.partition('::')
        if not separator or not re.fullmatch(r'[A-Za-z_]\w*(?:::[A-Za-z_]\w*)*', node) or file not in frozen:
            raise ValueError('Original explicit pytest node required')
    for pin in value.get('dependencies', []):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+==[A-Za-z0-9_.+!-]+', pin):
            raise ValueError('Explicit dependency pins only')
    if value.get('pytest_plugins', []) != ['pytest_cov']:
        raise ValueError('This initial upstream intake retains original pytest-cov configuration')
    return product, sorted(changed_tests)


def bind_local_references(case, proof, proof_path, digest):
    """Bind references before execution; never retrofit immutable old evidence."""
    case.update(test_reference_policy=POLICY,
                local_expected_failures=proof['local_expected_failures'],
                local_expected_passes=proof['local_expected_passes'],
                upstream_test_provenance=proof_path, upstream_test_provenance_sha256=digest)
    return case


def prepare(study, request_path):
    request_path = ROOT / safe_relative(request_path)
    if not request_path.resolve().is_relative_to((ROOT / 'data-manifests').resolve()):
        raise ValueError('Published request required')
    value = read_json(request_path)
    name = value['name']
    if not re.fullmatch(r'real700-[a-z0-9-]{1,30}', name):
        raise ValueError('Bounded request name required')
    operation = 'prepare-' + name
    if operation in read_json(study.manifest)['operations']:
        raise ValueError('Preparation already attempted; inspect retained artifacts')
    inspection_path = ROOT / safe_relative(value['inspection']['path'])
    if (not inspection_path.resolve().is_relative_to((CACHE / 'dataset-v2-source-inspections').resolve())
            or sha256(inspection_path) != value['inspection']['sha256']):
        raise ValueError('Pinned original inspection changed')
    inspection = read_json(inspection_path)
    screen = inspection['screen']
    if sha256(ROOT / safe_relative(screen['path'])) != screen['sha256']:
        raise ValueError('Original screen changed')
    row, data = checked_record(screen['path'], int(inspection['source_case_id'].removeprefix('aidev-')))
    products, tests = validate_request(value, inspection, row, data['files'])
    study.reserve(operation, 'metadata', timeout=1200)
    try:
        state = read_json(study.manifest)
        roles, known = allowed_sources(state)
        sid = inspection['source_case_id']
        if sid in known or roles.get(row['repo'], row['proposed_role']) != row['proposed_role']:
            raise ValueError('Existing source/repository disposition authoritative')
        for hold in (study.folder / 'collection/intake-holds.json', ROOT / 'data-manifests/dataset-v2-compilation-holds.json'):
            if hold.exists() and sid in read_json(hold).get('sources', {}):
                raise ValueError('Existing source hold requires resolution')
        identity = sid + '-ds2-' + name
        work = CACHE / 'dataset-v2-source/cases' / identity
        case_path = ROOT / 'cases' / identity / 'case.json'
        plan_path = ROOT / 'data-manifests' / ('dataset-v2-' + name + '-plan.json')
        if work.exists() or case_path.exists() or plan_path.exists():
            raise ValueError('Preparation outputs already exist; never overwrite')
        work.mkdir(parents=True)

        def git(*args):
            study.check_metadata_step(operation, timeout=30)
            result = subprocess.run(['git', '--git-dir=' + inspection['git_objects'], *args],
                                    capture_output=True, timeout=30, creationflags=NO_CONSOLE)
            if result.returncode:
                raise ValueError('Pinned Git read failed')
            return result.stdout

        for role in ('base', 'head'):
            binding = inspection['trees'][role]
            if sha256(ROOT / binding['path']) != binding['sha256']:
                raise ValueError('Original tree inventory changed')
        head_tree = read_json(ROOT / inspection['trees']['head']['path'])
        test_blobs = {}
        for path in value['frozen_test_files']:
            if head_tree[path]['mode'] not in {'100644', '100755'}:
                raise ValueError('Only regular original test files supported')
            test_blobs[path] = head_tree[path]['blob']
        for filename, paths in (('repair.patch', products), ('test.patch', tests)):
            patch = git('diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--binary',
                        row['base'], row['head'], '--', *paths)
            if set(patch_paths(patch.decode('utf-8'))) != set(paths):
                raise ValueError('Incomplete original patch paths')
            (work / filename).write_bytes(patch)
        relative = lambda p: p.relative_to(ROOT).as_posix()
        proof = {'recorded_at': now(), 'request': {'path': relative(request_path), 'sha256': sha256(request_path)},
                 'policy': POLICY,
                 'inspection': value['inspection'], 'original_frozen_test_blobs': test_blobs,
                 'local_expected_failures': value['local_expected_failures'],
                 'local_expected_passes': value['local_expected_passes'],
                 'qualification': value['qualification'], 'source_executions': 0}
        original_source = (ROOT / row['artifacts']['pr']['path']).parent / 'source-record.json'
        proof.update(source_record=relative(original_source), source_record_sha256=row['source_record_sha256'],
                     pr_metadata=row['artifacts']['pr']['path'], pr_metadata_sha256=row['artifacts']['pr']['sha256'],
                     pr_files=row['artifacts']['files']['path'], pr_files_sha256=row['artifacts']['files']['sha256'],
                     product_blobs=[{'path': path, 'upstream_blob': head_tree[path]['blob']} for path in products],
                     repair_patch_sha256=sha256(work / 'repair.patch'), test_patch_sha256=sha256(work / 'test.patch'))
        write_json(work / 'original-pytest-provenance.json', proof)
        case = {'case_id': identity, 'source_case_id': sid, 'record_id': row['dataset_id'], 'source_kind': 'aidev',
                'dataset': 'hao-li/AIDev', 'dataset_revision': 'b8dc67df93e7c11f6f20c84129db7232eb1ec253',
                'revision': 'v5', 'table': 'all_pull_request', 'repo_url': 'https://github.com/' + row['repo'],
                'base': row['base'], 'head': row['head'], 'allowed_file': value['allowed_file'],
                'license': inspection['pinned_license']['family'], 'verify_pinned_license': True,
                'runner_kind': 'python-source-v2', 'split': 'development', 'experiment_role': row['proposed_role'],
                'dataset_protocol': 'dataset-v2', 'test_targets': value['test_targets'],
                'frozen_test_files': value['frozen_test_files'], 'fail_to_pass': [], 'pass_to_pass': [],
                'python_image': value['python_image'], 'dependencies': value['dependencies'],
                'pytest_version': value.get('pytest_version', '8.3.5'),
                'pytest_plugins': value['pytest_plugins'], 'install_project': False, 'test_workdir': 'work',
                'python_paths': ['.'], 'resources': {'memory_mb': 1024, 'cpus': 1},
                'build_timeout': 1200, 'test_timeout': 300, 'actor': 'unknown',
                'historical_hypothesis': value['qualification'], 'source_record_sha256': row['source_record_sha256'],
                'original_pytest_provenance': relative(work / 'original-pytest-provenance.json'),
                'original_pytest_provenance_sha256': sha256(work / 'original-pytest-provenance.json')}
        for field, filename in (('repair_patch', 'repair.patch'), ('test_patch', 'test.patch')):
            case[field], case[field + '_sha256'] = relative(work / filename), sha256(work / filename)
        bind_local_references(case, proof, relative(work / 'original-pytest-provenance.json'),
                              sha256(work / 'original-pytest-provenance.json'))
        validate_case(case)
        write_json(case_path, case)
        selected = [{'source_case_id': sid, 'repo': row['repo'], 'role': row['proposed_role'],
                     'base_commit': row['base'], 'upstream_head': row['head'], 'case_id': identity,
                     'case_sha256': sha256(case_path), 'source_version': 'local-original-pytest',
                     'product_files': products, 'test_files': tests}]
        supplement = ROOT / 'data-manifests' / ('dataset-v2-source-supplement-' + name + '.json')
        write_json(supplement, {'schema': 'v2-source-role-supplement-v1', 'source_revision': case['dataset_revision'],
                               'repo_roles': {row['repo']: row['proposed_role']}, 'selected': selected,
                               'repo_provenance': {row['repo']: {'pr_metadata': row['artifacts']['pr']['path'],
                                                                 'pr_metadata_sha256': row['artifacts']['pr']['sha256']}}})
        with batch_lock(study.lock, wait_seconds=study.metadata_lock_wait_seconds):
            state = read_json(study.manifest)
            state.setdefault('source_role_supplements', []).append({'path': relative(supplement), 'sha256': sha256(supplement)})
            allowed_sources(state)
            write_json(study.manifest, state)
            write_json(plan_path, {'created_at': now(), 'source_role_lock_sha256': state['source_role_lock']['sha256'],
                                  'repo_roles': allowed_sources(state)[0], 'selected': selected,
                                  'targets': {'real': sum(study.specification(state)['targets']['real'].values())},
                                  'qualification': value['qualification']})
            freeze_plan(study, plan_path)
        receipt = {'recorded_at': now(), 'prepared': 1, 'plan': relative(plan_path), 'plan_sha256': sha256(plan_path),
                   'source_executions': 0, 'qualification': 'Original pytest preparation; local expectations separate, no dataset F2P/P2P fabricated.'}
        study.check('metadata')
        study.finish(operation, 'finished', result=receipt)
        return receipt
    except Exception as exc:
        study.finish(operation, 'failed', error=str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', required=True)
    args = parser.parse_args()
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    print(prepare(study, args.request))


if __name__ == '__main__':
    main()
