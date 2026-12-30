"""Original Django test-description proof and bounded metadata orchestration."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from .batch import batch_lock
from .common import ROOT, CACHE, NO_CONSOLE, case_config, now, read_json, sha256, write_json
from .data_study import DataStudy, runtime_storage_path
from .dataset_experiment import freeze_plan
from .django_test_proof import POLICY, CONTROL_GROUP_POLICY, inspect_original_tests
from .multicase import apply_patch_file, check_bootstrap_pins, django_test_target, is_test, patch_paths, safe_relative, validate_case
from .source_roles import allowed_sources
from .swe_intake import make_case, references, template_score


def container_proof():
    import signal
    if sys.platform != 'linux' or not Path('/inputs/request.json').is_file():
        raise ValueError('Source AST inspection executes in the offline metadata container')
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('Source proof timeout')))
    signal.alarm(170)
    results = {}
    for item in read_json('/inputs/request.json')['cases']:
        try:
            tree = Path('/contexts') / item['source_case_id']
            result = inspect_original_tests(tree, item['files'], item['descriptions'],
                                            control_groups=item.get('control_groups', False))
            result.update(status='verified', source_case_id=item['source_case_id'], base_commit=item['base_commit'])
            results[item['source_case_id']] = result
        except (ValueError, OSError, SyntaxError) as exc:
            results[item['source_case_id']] = {'status': 'held', 'reason': str(exc)}
    write_json('/out/proof-results.json', {'status': 'finished', 'cases': results, 'source_executions': 0})


def prepare(study, request_path, name, limit):
    if not re.fullmatch('[a-z0-9][a-z0-9-]{0,40}', name) or type(limit) is not int or not 1 <= limit <= 8:
        raise ValueError('Fresh bounded Django preparation required')
    request_path = (ROOT / request_path).resolve()
    if not request_path.is_relative_to((ROOT / 'data-manifests').resolve()):
        raise ValueError('Use a pinned Django request manifest')
    request = read_json(request_path)
    ids = request.get('candidate_ids', [])
    image = request.get('audit_image', '')
    control_policy = request.get('control_description_policy', 'unique_v1')
    if (request.get('schema') != 'django42-reference-intake-v1' or not isinstance(ids, list)
            or not 1 <= len(ids) <= 40 or len(set(ids)) != len(ids)
            or any(not re.fullmatch('django__django-[0-9]+', sid) for sid in ids)
            or not re.fullmatch('sha256:[0-9a-f]{64}', image)
            or control_policy not in {'unique_v1', 'all_exact_members_v2'}):
        raise ValueError('Invalid bounded Django source proof request')
    operation = 'prepare-' + name
    state = read_json(study.manifest)
    previous = state['operations'].get(operation)
    if previous:
        if previous['status'] == 'finished':
            return previous['result']
        raise ValueError('Interrupted preparation needs evidence, never automatic replay')
    stage = runtime_storage_path(state, 'audit-staging') / operation
    if stage.exists():
        raise ValueError('Metadata stage already exists')
    study.reserve(operation, 'metadata', timeout=1200)
    try:
        roles, admitted = allowed_sources(state)
        primary = read_json(ROOT / state['source_role_lock']['path'])
        rows = {}
        for filename, digest in primary['sources'].items():
            source = (ROOT / filename).resolve()
            if not source.is_relative_to(CACHE.resolve()) or sha256(source) != digest:
                raise ValueError('Frozen source dataset differs')
            rows.update((r['instance_id'], r) for r in read_json(source))
        excluded = {r['sample_id'] for r in read_json(CACHE / 'dataset-v1/locked-v1.1.json')['records']}
        templates = []
        for record in state['operations'].values():
            if record['stage'] != 'real_reproduction':
                continue
            case = case_config(record['artifacts']['case_id'])
            excluded.add(case['source_case_id'])
            row = rows.get(case['source_case_id'])
            score = template_score(case, record.get('result') or {})
            if row and row['repo'] == 'django/django' and row['version'] == '4.2' and score:
                raw_path = ROOT / 'runs' / record['result']['run_id'] / 'manifest.json'
                raw = read_json(raw_path)
                if raw['source']['case_id'] != case['case_id'] or not raw['historical_supported'] or not raw['head_passed']:
                    raise ValueError('Strict Django template evidence differs')
                templates.append((score, case, {'case_id': case['case_id'], 'run_id': record['result']['run_id'],
                                                'manifest_sha256': sha256(raw_path)}))
        if not templates:
            raise ValueError('No strict Django4.2 recipe')
        _, template, template_binding = max(templates, key=lambda entry: entry[0])
        policy = study.specification(state)
        current_repo = current_role = 0
        for path in (CACHE / 'dataset-v2/records-retrieval-v5').glob('*/manifest.json'):
            meta = read_json(path)
            current_role += meta['role'] == roles['django/django']
            current_repo += meta['repo'] == 'https://github.com/django/django'
        role = roles['django/django']
        limit = min(limit, max(0, policy['maximum_per_repository'][role] - current_repo),
                    max(0, policy['targets']['real'][role] - current_role))
        holds = study.folder / 'collection/infrastructure-holds.json'
        if holds.exists() and 'https://github.com/django/django' in read_json(holds)['repos']:
            raise ValueError('Django repository remains held pending infrastructure diagnosis')
        stage.mkdir()
        contexts, evidence = stage / 'contexts', stage / 'evidence'
        contexts.mkdir(); evidence.mkdir()
        candidates, outcomes = [], []
        for sid in ids:
            if len(candidates) >= limit:
                break
            row, item = rows.get(sid), admitted.get(sid)
            try:
                if (sid in excluded or not row or not item or row['repo'] != 'django/django'
                        or row['version'] != '4.2' or item['role'] != roles['django/django']
                        or row['base_commit'] != item['base_commit']):
                    raise ValueError('Already attempted/v1 or source/cohort mismatch')
                for target in references(row, 'FAIL_TO_PASS'):
                    django_test_target(target)  # F2P descriptions need separate protocol review.
                frozen = set(item['test_files'])
                for target in references(row, 'FAIL_TO_PASS') + references(row, 'PASS_TO_PASS'):
                    try:
                        frozen.add(django_test_target(target).split('::')[0])
                    except ValueError:
                        pass
                if any(path.startswith(('tests/postgres_tests/', 'tests/gis_tests/')) for path in frozen):
                    raise ValueError('Requires external database recipe')
                paths = set(patch_paths(row['test_patch']))
                if (not paths or any(not is_test(p) for p in paths)
                        or set(patch_paths(row['patch'])) != set(item['product_files'])):
                    raise ValueError('Original test/product patch boundary differs')
                candidates.append((row, {**item, 'test_files': sorted(frozen)}, sorted(paths | frozen | {'tests/runtests.py', 'LICENSE'})))
            except (ValueError, KeyError) as exc:
                outcomes.append({'source_case_id': sid, 'status': 'held_before_trial', 'reason': str(exc)})
        objects = stage / 'objects.git'

        def command(args, timeout=45, allow_missing=False):
            study.check_metadata_step(operation, timeout=timeout)
            result = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=NO_CONSOLE)
            if result.returncode and not allow_missing:
                raise ValueError('Original Git proof failed: ' + result.stderr.decode('utf-8', 'replace')[:400])
            return result.stdout if not result.returncode else None

        proof_inputs, originals = [], {}
        if candidates:
            command(['git', 'init', '--bare', str(objects)], 20)
            prefix = ['git', '-c', 'core.longpaths=true', '--git-dir=' + str(objects)]
            study.check('metadata', timeout=90)
            command([*prefix, 'fetch', '--no-tags', '--depth=1', 'https://github.com/django/django.git',
                     *sorted({r['base_commit'] for r, _, _ in candidates})], 90)
            for row, item, files in candidates:
                sid = row['instance_id']
                try:
                    tree = contexts / sid
                    tree.mkdir()
                    for filename in files:
                        content = command([*prefix, 'show', row['base_commit'] + ':' + safe_relative(filename)], allow_missing=True)
                        if content is None:
                            if filename == 'tests/runtests.py' or filename == 'LICENSE':
                                raise ValueError('Required original harness/license absent')
                            continue  # New test files are added by the original test patch.
                        path = tree / filename
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(content)
                    if b'Redistribution and use in source and binary forms' not in (tree / 'LICENSE').read_bytes():
                        raise ValueError('Pinned BSD license marker missing')
                    identity = sid + '-ds2-' + name
                    raw_folder = CACHE / 'dataset-v2-source/cases' / identity
                    if raw_folder.exists() or (ROOT / 'cases' / identity).exists():
                        raise ValueError('Source preparation would overwrite artifacts')
                    raw_folder.mkdir(parents=True)
                    write_json(raw_folder / 'source-record.json', row)
                    for filename, field in (('repair.patch', 'patch'), ('test.patch', 'test_patch')):
                        (raw_folder / filename).write_bytes(row[field].encode('utf-8'))
                    audit = evidence / sid
                    audit.mkdir()
                    apply_patch_file(tree, raw_folder / 'test.patch', audit, 'original-test-patch',
                                     lambda _: study.check_metadata_step(operation, timeout=60))
                    descriptions = []
                    for target in references(row, 'PASS_TO_PASS'):
                        try:
                            django_test_target(target)
                        except ValueError:
                            descriptions.append(target)
                    proof_inputs.append({'source_case_id': sid, 'base_commit': row['base_commit'],
                                         'files': item['test_files'], 'descriptions': descriptions,
                                         'control_groups': control_policy == 'all_exact_members_v2'})
                    originals[sid] = (row, item, raw_folder)
                except (ValueError, OSError, subprocess.SubprocessError) as exc:
                    outcomes.append({'source_case_id': sid, 'status': 'held_before_trial', 'reason': str(exc)})
        write_json(stage / 'request.json', {'cases': proof_inputs})
        if proof_inputs:
            output = stage / 'output'; output.mkdir()
            container = 'it5417-django-proof-' + name
            args = ['docker', 'run', '--rm', '--name', container, '--network', 'none', '--read-only',
                    '--user', '65534:65534', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges',
                    '--memory', '512m', '--cpus', '1', '--pids-limit', '64',
                    '--tmpfs', '/tmp:rw,noexec,nosuid,size=64m', '--env', 'PYTHONDONTWRITEBYTECODE=1',
                    '--workdir', '/implementation', '--mount', 'type=bind,source=' + str(ROOT / 'ci_demo') + ',target=/implementation/ci_demo,readonly',
                    '--mount', 'type=bind,source=' + str(contexts) + ',target=/contexts,readonly',
                    '--mount', 'type=bind,source=' + str(stage / 'request.json') + ',target=/inputs/request.json,readonly',
                    '--mount', 'type=bind,source=' + str(output) + ',target=/out',
                    '--entrypoint', 'python', image, '-B', '-m', 'ci_demo.django_intake', '--container']
            try:
                with (stage / 'container.log').open('wb') as log:
                    process = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=180, creationflags=NO_CONSOLE)
                if process.returncode:
                    raise ValueError('Original source metadata container failed; inspect stage log')
            finally:
                subprocess.run(['docker', 'rm', '-f', container], capture_output=True, timeout=25, creationflags=NO_CONSOLE)
            results = read_json(output / 'proof-results.json')['cases']
        else:
            results = {}
        selected = []
        for sid, result in results.items():
            try:
                if result['status'] != 'verified':
                    raise ValueError(result['reason'])
                row, item, folder = originals[sid]
                if result['source_case_id'] != sid or result['base_commit'] != row['base_commit']:
                    raise ValueError('Original metadata proof belongs to another source')
                case = make_case(template, row, item, name, sha256(folder / 'repair.patch'), sha256(folder / 'test.patch'),
                                 django_descriptions=result['descriptions'], django_groups=result.get('description_groups'))
                apps = sorted({t.split('/')[1] for t in case['test_targets']})
                case.update(source_record_sha256=sha256(folder / 'source-record.json'),
                            django_upstream_test_apps=apps, recipe_template=template_binding,
                            django_disable_nose=True, django_preserve_warning_filters=True)
                info = {**result, 'policy': CONTROL_GROUP_POLICY if result.get('description_groups') else POLICY,
                        'source_record_sha256': case['source_record_sha256'],
                        'test_patch_sha256': case['test_patch_sha256'], 'apps': apps}
                write_json(folder / 'django-test-provenance.json', info)
                case['django_test_provenance'] = (folder / 'django-test-provenance.json').relative_to(ROOT).as_posix()
                case['django_test_provenance_sha256'] = sha256(folder / 'django-test-provenance.json')
                case_path = ROOT / 'cases' / case['case_id'] / 'case.json'
                validate_case(case); check_bootstrap_pins(case)
                write_json(case_path, case)
                selected.append({**item, 'case_id': case['case_id'], 'case_sha256': sha256(case_path)})
                outcomes.append({'source_case_id': sid, 'status': 'prepared', 'case_id': case['case_id']})
            except (ValueError, KeyError, OSError) as exc:
                outcomes.append({'source_case_id': sid, 'status': 'held_before_trial', 'reason': str(exc)})
        plan = ROOT / 'data-manifests' / ('dataset-v2-' + name + '-plan.json')
        if selected:
            if plan.exists():
                raise ValueError('Plan already exists')
            write_json(plan, {'created_at': now(), 'repo_roles': roles, 'selected': selected,
                             'targets': {'real': sum(study.specification(state)['targets']['real'].values())},
                             'request': {'path': request_path.relative_to(ROOT).as_posix(), 'sha256': sha256(request_path)},
                             'qualification': 'Original Django4.2 test/docstring/bootstrap proof only; no source execution, labels, CI or passing result claimed before trial.'})
            with batch_lock(study.lock, wait_seconds=study.metadata_lock_wait_seconds):
                freeze_plan(study, plan)
        result = {'recorded_at': now(), 'prepared': len(selected), 'outcomes': outcomes,
                  'counts': dict(Counter(r['status'] for r in outcomes)), 'metadata_stage': str(stage),
                  'plan': plan.relative_to(ROOT).as_posix() if selected else None,
                  'plan_sha256': sha256(plan) if selected else None, 'new_screened_identities': 0}
        write_json(study.folder / (name + '-preparation-result.json'), result)
        study.check('metadata')
        study.finish(operation, 'finished', result=result)
        return result
    except Exception as exc:
        study.finish(operation, 'failed', error=str(exc))
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--container', action='store_true')
    parser.add_argument('--request')
    parser.add_argument('--name')
    parser.add_argument('--limit', type=int, default=4)
    args = parser.parse_args()
    if args.container:
        container_proof()
    elif args.request and args.name:
        print(prepare(DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id']), args.request, args.name, args.limit))
    else:
        parser.error('Use --request and --name; --container is internal')
