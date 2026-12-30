"""Trusted JSON/Git-byte admission; application code is never executed here."""
import shutil

from .batch import batch_lock
from .collection_checkpoint import write_checkpoint
from .common import ROOT, CACHE, now, read_json, sha256, write_json
from .configuration import provenance
from .data_study import DataStudy
from .dataset_experiment import freeze_plan
from .dependency_closure import definition, pinned_closures
from .multicase import validate_case
from .source_roles import allowed_sources

def read_admission():
    import argparse
    import re
    from .multicase import safe_relative
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--admission', required=True)
    parser.add_argument('--start', action='store_true')
    args = parser.parse_args()
    path = ROOT / safe_relative(args.admission)
    if not path.resolve().is_relative_to((ROOT / 'data-manifests').resolve()):
        raise ValueError('Published bounded admission manifest required')
    value = read_json(path)
    if (value.get('schema') != 'verified-core-import-intake-v1'
            or not re.fullmatch('[a-z0-9][a-z0-9-]{0,40}', value.get('name', ''))
            or not re.fullmatch('software-[a-z0-9-]{1,65}', value.get('software_operation', ''))
            or not isinstance(value.get('sources'), dict) or not 1 <= len(value['sources']) <= 8):
        raise ValueError('Bounded software-verified intake required')
    for number, item in value['sources'].items():
        if (not re.fullmatch('[0-9]{1,12}', number) or set(item) != {'inspection_sha256', 'proof'}
                or not re.fullmatch('[0-9a-f]{64}', item['inspection_sha256'])
                or not re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]{0,90}\.json', item['proof'])):
            raise ValueError('Exact original inspection/proof identity required')
    return {**value, '_path': args.admission, '_sha256': sha256(path), '_start': args.start}



def record_preparation_error(study, operation, name, error):
    """A failed dispatch must never rewrite an already committed preparation."""
    state = read_json(study.manifest)
    status = state['operations'][operation]['status']
    if status == 'reserved':
        study.finish(operation, 'failed', error=str(error))
    else:
        path = study.folder / 'collection' / (name + '-post-preparation-error.json')
        if path.exists():
            raise ValueError('Existing dispatch error receipt must not be overwritten')
        write_json(path, {'recorded_at': now(), 'operation': operation, 'preparation_status': status,
                          'error': str(error), 'qualification': 'Committed preparation/raw state preserved; inspect the existing plan before any dispatch retry.'})


def main():
    request = read_admission()
    name, SOURCES = request['name'], request['sources']
    operation = 'prepare-' + name
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    state = read_json(study.manifest)
    if operation in state['operations'] or any(r['status'] == 'reserved' for r in state['operations'].values()):
        raise ValueError('No preparation replay or guarded overlap')
    software = state['operations'].get(request['software_operation'], {})
    if software.get('status') != 'finished':
        raise ValueError('Owned Docker software check has not passed')
    for file, digest in software['result']['implementation'].items():
        if sha256(ROOT / file) != digest:
            raise ValueError('Implementation differs from the passing owned check')
    roles, existing_sources = allowed_sources(state)
    plan_path = ROOT / ('data-manifests/dataset-v2-' + name + '-plan.json')
    supplement = ROOT / ('data-manifests/dataset-v2-source-supplement-' + name + '.json')
    campaign = ROOT / ('data-manifests/dataset-v2-' + name + '-campaign.json')
    if any(p.exists() for p in (plan_path, supplement, campaign)):
        raise ValueError('Admission outputs already exist; no overwrite')
    study.reserve(operation, 'metadata', timeout=300)
    try:
        selected, new_roles, repo_provenance = [], {}, {}
        for number, admission in SOURCES.items():
            sid = 'aidev-' + number; identity = sid + '-ds2-' + name
            from .pr_comparison import untried_source
            untried_source(sid, state)
            if sid in existing_sources:
                raise ValueError('Source has an existing disposition')
            inspection_path = CACHE / 'dataset-v2-source-inspections' / sid / 'inspection.json'
            if sha256(inspection_path) != admission['inspection_sha256']:
                raise ValueError('Original source inspection changed')
            inspection = read_json(inspection_path)
            repo, role = inspection['repo'], inspection['role']
            if (inspection['pinned_license']['family'] not in {'MIT', 'Apache-2.0', 'BSD-2-Clause', 'BSD-3-Clause'} or roles.get(repo, role) != role
                    or inspection['source_executions'] != 0 or inspection['model_calls'] != 0):
                raise ValueError('Original license, prospective role or inspection scope changed')
            if sha256(ROOT / inspection['screen']['path']) != inspection['screen']['sha256']:
                raise ValueError('Original metadata screen changed')
            screen = read_json(ROOT / inspection['screen']['path'])
            matches = [r for r in screen['results'] if r['dataset_id'] == int(number)]
            if len(matches) != 1 or matches[0]['proposed_role'] != role:
                raise ValueError('Original metadata role/identity changed')
            row = matches[0]; info_files = row['artifacts']
            for key in ('pr', 'files'):
                if sha256(ROOT / info_files[key]['path']) != info_files[key]['sha256']:
                    raise ValueError('Original complete GitHub provenance changed')
            source_record = (ROOT / info_files['pr']['path']).parent / 'source-record.json'
            if sha256(source_record) != row['source_record_sha256']:
                raise ValueError('Original source projection changed')
            trees = {}
            for revision in ('base', 'head'):
                item = inspection['trees'][revision]
                if sha256(ROOT / item['path']) != item['sha256']:
                    raise ValueError('Original source tree inventory changed')
                trees[revision] = read_json(ROOT / item['path'])
            original_patch = inspection_path.parent / 'original.patch'
            if sha256(original_patch) != inspection['original_patch_sha256']:
                raise ValueError('Original complete multi-file repair patch changed')
            case = {'source_case_id': sid, 'repo_url': 'https://github.com/' + repo, 'experiment_role': role,
                    'base': inspection['base'], 'head': inspection['head'],
                    'configuration_recipe': 'role_isolated_full_core_import'}
            spec = definition(case)
            work = CACHE / 'dataset-v2-source/cases' / identity
            case_path = ROOT / 'cases' / identity / 'case.json'
            if work.exists() or case_path.exists():
                raise ValueError('Original case/preparation artifacts already exist')
            work.mkdir(parents=True)
            shutil.copyfile(original_patch, work / 'repair.patch'); (work / 'test.patch').write_bytes(b'')
            relative = lambda path: path.relative_to(ROOT).as_posix()
            info = {'policy': spec['policy'], 'source_case_id': sid,
                    'source_record': relative(source_record), 'source_record_sha256': row['source_record_sha256'],
                    'pr_metadata': info_files['pr']['path'], 'pr_metadata_sha256': info_files['pr']['sha256'],
                    'pr_files': info_files['files']['path'], 'pr_files_sha256': info_files['files']['sha256'],
                    'source_blobs': {r: trees[r][spec['file']]['blob'] for r in trees},
                    'auxiliary_source_blobs': {f: {r: trees[r][f]['blob'] for r in trees} for f in spec['auxiliary_files']},
                    'python_image': spec.get('python_image', 'python:3.11-slim-bookworm'), 'runtime_qualification': spec['qualification']}
            write_json(work / 'configuration-provenance.json', info)
            case.update(case_id=identity, record_id=int(number), source_kind='aidev', dataset='hao-li/AIDev',
                        dataset_revision='b8dc67df93e7c11f6f20c84129db7232eb1ec253', revision='v5', table='all_pull_request',
                        allowed_file=spec['file'], license=inspection['pinned_license']['family'], verify_pinned_license=True,
                        runner_kind='python-source-v2', split='development', dataset_protocol='dataset-v2',
                        generation_protocol='single-line-site-v3', local_configuration_check=True,
                        configuration_provenance=relative(work / 'configuration-provenance.json'),
                        configuration_provenance_sha256=sha256(work / 'configuration-provenance.json'),
                        core_dependency_proof='.cache/dataset-v2-dependency-proofs/' + admission['proof'],
                        core_dependency_proof_sha256=spec['proof_sha256'], source_record_sha256=row['source_record_sha256'],
                        source_id_matching='exact', frozen_test_files=[], fail_to_pass=[], pass_to_pass=[],
                        test_targets=[spec['file']], test_workdir='work', python_image=info['python_image'], python_paths=['.'],
                        install_project=False, pytest_plugins=[], resources={'memory_mb': 2048, 'cpus': 1},
                        build_timeout=1200, test_timeout=300, actor='unknown',
                        historical_hypothesis='The original complete core dependency declaration omits an SDK/utility '
                        'import used by production code; local import availability only. No application, client/API/model '
                        'execution or historical CI claim. Auxiliary source/docs retained and hashed, not executed.')
            for key in ('repair_patch', 'test_patch'):
                file = work / (key.removesuffix('_patch') + '.patch')
                case[key] = relative(file); case[key + '_sha256'] = sha256(file)
            case['dependencies'] = list(pinned_closures(case)['base'])
            provenance(case); validate_case(case); write_json(case_path, case)
            selected.append({'source_case_id': sid, 'case_id': identity, 'case_sha256': sha256(case_path),
                             'repo': repo, 'role': role, 'base_commit': inspection['base'], 'upstream_head': inspection['head'],
                             'source_version': 'local-Python' + spec.get('target_python', '3.11') + '-full-core-import',
                             'product_files': [spec['file'], *spec['auxiliary_files']], 'test_files': [],
                             'repair_bytes': original_patch.stat().st_size, 'f2p_count': 0, 'p2p_count': 0})
            new_roles[repo] = role
            repo_provenance[repo] = {'pr_metadata': info['pr_metadata'], 'pr_metadata_sha256': info['pr_metadata_sha256']}
        write_json(supplement, {'schema': 'v2-source-role-supplement-v1',
                   'source_revision': 'b8dc67df93e7c11f6f20c84129db7232eb1ec253', 'repo_roles': new_roles,
                   'selected': selected, 'repo_provenance': repo_provenance})
        with batch_lock(study.lock, wait_seconds=study.metadata_lock_wait_seconds):
            current = read_json(study.manifest)
            current.setdefault('source_role_supplements', []).append({'path': relative(supplement), 'sha256': sha256(supplement)})
            known_roles, _ = allowed_sources(current); write_json(study.manifest, current)
            write_json(plan_path, {'created_at': now(), 'repo_roles': known_roles, 'selected': selected,
                       'source_role_lock_sha256': current['source_role_lock']['sha256'], 'targets': {'real': 700},
                       'qualification': spec['qualification'] + '; first trials, not exported/approved samples.'})
            freeze_plan(study, plan_path)
        write_json(campaign, {'schema': 'collection-campaign-v1', 'study_run_id': study.folder.name, 'created_at': now(),
                   'batch_size': len(SOURCES), 'plans': [{'path': relative(plan_path), 'sha256': sha256(plan_path)}], 'intakes': [],
                   'audit_image': 'sha256:86adf8dbadc3d6e82ee5dd2c74bec2e1c2467cdad47886280501df722372d2e1',
                   'qualification': 'First-trial complete-core import checks, one Docker worker, full original source '
                   'provenance and role-isolated wheels; no app/plugin/client/API/model calls. Packets only, not automatic '
                   'causal review/export/approval; all72h/resource/source-once/reference constraints retained.'})
        result = {'recorded_at': now(), 'prepared': len(selected), 'plan': relative(plan_path), 'plan_sha256': sha256(plan_path),
                  'campaign': relative(campaign), 'campaign_sha256': sha256(campaign),
                  'source_executions': 0, 'model_calls': 0, 'new_screened_ids': 0}
        result['admission'] = {'path': request['_path'], 'sha256': request['_sha256']}
        result['implementation_sha256'] = sha256(__file__)
        study.finish(operation, 'finished', result=result); write_checkpoint(study)
        if request['_start']:
            from .collection_campaign import Campaign
            launch = Campaign(study).start(relative(campaign))
            write_json(ROOT / 'docs/evidence' / (name + '-intake-launch.json'), {'recorded_at': now(), 'prepared': result, 'launch': launch})
            print(launch, flush=True)
        else:
            print(result, flush=True)
    except Exception as exc:
        record_preparation_error(study, operation, name, exc)
        raise


if __name__ == '__main__':
    main()
