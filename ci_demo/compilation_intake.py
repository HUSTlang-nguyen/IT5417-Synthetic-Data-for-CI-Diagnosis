"""Prepare pinned one-file AIDev compilation recipes from saved metadata, without executing source."""
from __future__ import annotations

import argparse
from collections import Counter
import hashlib
import re
import subprocess

from .batch import batch_lock, BudgetStop
from .common import ROOT, CACHE, NO_CONSOLE, now, read_json, sha256, write_json
from .compilation import POLICY, provenance
from .data_study import DataStudy, runtime_storage_path
from .dataset_experiment import freeze_plan
from .multicase import safe_relative, validate_case, is_test, license_filename
from .source_roles import allowed_sources


def saved_inputs(item, *, intake_recipe='compilation'):
    """Only already-screened, original metadata with exact artifact hashes is admitted."""
    artifacts = {}
    for key in ('repo', 'pr', 'files'):
        binding = item['artifacts'][key]
        path = ROOT / safe_relative(binding['path'])
        if not path.resolve().is_relative_to(CACHE.resolve()) or sha256(path) != binding['sha256']:
            raise ValueError('Screen metadata hash/path mismatch')
        artifacts[key] = read_json(path)
    pr, files, repo = artifacts['pr'], artifacts['files'], artifacts['repo']
    if intake_recipe not in {'compilation', 'setuptools-metadata', 'hatchling-metadata', 'loki-import'}:
        raise ValueError('Unknown owned one-file intake recipe')
    name = files[0].get('filename', '') if len(files) == 1 else ''
    suitable = (name == 'pyproject.toml' if intake_recipe in {'setuptools-metadata', 'hatchling-metadata'}
                else name.endswith('.py') and not is_test(name))
    if (item['decision'] != 'candidate_requires_causal_harness_and_pinned_license_review'
            or len(files) != 1 or pr['changed_files'] != 1 or files[0]['status'] != 'modified'
            or not suitable
            or repo['full_name'] != item['repo'] or repo['fork'] or repo.get('private')
            or pr['base']['repo']['full_name'] != item['repo'] or pr['head']['repo']['full_name'] != item['repo']
            or pr['base']['sha'] != item['base'] or pr['head']['sha'] != item['head']):
        raise ValueError('Not an original, one-production-Python-file repair' if intake_recipe == 'compilation'
                         else 'Not an original, one-root-pyproject.toml repair')
    safe_relative(files[0]['filename'])
    source = (ROOT / item['artifacts']['pr']['path']).parent / 'source-record.json'
    if sha256(source) != item['source_record_sha256']:
        raise ValueError('Source projection changed')
    row = read_json(source)
    if (row['id'] != item['dataset_id'] or row['number'] != pr['number']
            or row['repo_url'] != 'https://api.github.com/repos/' + item['repo']
            or not pr['merged_at'] or row['merged_at'] != pr['merged_at']):
        raise ValueError('Original merge identity mismatch')
    return artifacts, source


def pinned_license_family(data):
    """Identify supported pinned text; current GitHub license is only a hint."""
    text = data.lower()
    found = []
    if b'permission is hereby granted' in text:
        found.append('MIT')
    if re.search(rb'apache license\s+version 2\.0', text):
        found.append('Apache-2.0')
    if b'redistribution and use in source and binary forms' in text and b'all advertising materials' not in text:
        found.append('BSD-3-Clause' if b'neither the name' in text else 'BSD-2-Clause')
    normalized = re.sub(rb'\s+', b' ', text)
    if (re.search(rb'(?m)^\s*mozilla public license version 2\.0\s*$', text)
            and all(marker in normalized for marker in (
                b'2. license grants and conditions', b'3. responsibilities',
                b'10. versions of the license'))):
        found.append('MPL-2.0')
    if len(found) != 1:
        raise ValueError('Pinned license family unclear or unsupported; retain hold')
    return found[0]


def license_hold_resolution(item, hold):
    """Release only a license-selector hold using exact original-byte evidence."""
    if hold.get('reason') not in {'Pinned root license missing', 'Pinned license family not confirmed by this intake recipe',
                                 'Pinned license family unclear or unsupported; retain hold'}:
        raise ValueError('Existing non-license compilation hold remains authoritative')
    binding = hold.get('resolution', {}).get('evidence', {})
    path = (ROOT / safe_relative(binding.get('path', 'missing'))).resolve()
    if not path.is_relative_to((ROOT / 'docs/evidence').resolve()) or sha256(path) != binding.get('sha256'):
        raise ValueError('Pinned license-resolution evidence missing or changed')
    rows = [r for r in read_json(path)['records'] if r['source_case_id'] == 'aidev-' + str(item['dataset_id'])]
    if len(rows) != 1:
        raise ValueError('License resolution does not identify one original source')
    info = rows[0]
    if (any(info.get(key) != item.get(key) for key in ('repo', 'base', 'head'))
            or info.get('predecessor_operation') != hold['operation']
            or info.get('original_screen_pr_sha256') != item['artifacts']['pr']['sha256']
            or license_filename([info['source_filename']]) != info['source_filename']):
        raise ValueError('License resolution differs from original source/hold')
    source = (ROOT / safe_relative(info['license_path'])).resolve()
    if not source.is_relative_to(CACHE.resolve()) or sha256(source) != info['license_sha256']:
        raise ValueError('Pinned license proof bytes changed or escaped')
    data = source.read_bytes()
    blob = hashlib.sha1(b'blob ' + str(len(data)).encode() + b'\0' + data).hexdigest()
    if blob != info['source_blob'] or pinned_license_family(data) != info['family']:
        raise ValueError('Original license blob/family proof differs')
    return info


def prepare(study, results_path, name, limit, *, intake_recipe='compilation', comparison_spec=None):
    if (not re.fullmatch('[a-z0-9][a-z0-9-]{0,40}', name) or type(limit) is not int or not 1 <= limit <= 8
            or intake_recipe not in {'compilation', 'setuptools-metadata', 'hatchling-metadata', 'loki-import'}):
        raise ValueError('Intake needs a fresh short name and limit 1..8')
    comparisons = {}
    if comparison_spec is not None:
        if intake_recipe != 'compilation' or limit > 2:
            raise ValueError('Explicit original PR comparison is limited to two compilation sources')
        from . import pr_comparison
        comparisons = pr_comparison.bindings(comparison_spec)
    dependencies = ()
    if intake_recipe in {'setuptools-metadata', 'hatchling-metadata', 'loki-import'}:
        from . import configuration
        check_provenance = configuration.provenance
        if intake_recipe == 'loki-import':
            policy, qualification = configuration.LOKI_POLICY, configuration.LOKI_QUALIFICATION
            dependencies = configuration.LOKI_PINS
        elif intake_recipe == 'hatchling-metadata':
            policy, qualification = configuration.HATCH_METADATA_POLICY, configuration.HATCH_METADATA_QUALIFICATION
            dependencies = configuration.HATCH_METADATA_PINS
        else:
            policy, qualification = configuration.METADATA_POLICY, configuration.METADATA_QUALIFICATION
        provenance_prefix = 'configuration'
    else:
        policy, qualification, check_provenance = POLICY, 'Local owned Python3.11 compilation only; no app import or historical CI claim', provenance
        provenance_prefix = 'compilation'
    path = ROOT / safe_relative(results_path)
    if not str(path.relative_to(ROOT)).replace('\\', '/').startswith('data-manifests/'):
        raise ValueError('Use a published screen manifest')
    operation = 'prepare-' + name
    plan_path = ROOT / 'data-manifests' / ('dataset-v2-' + name + '-plan.json')
    previous = read_json(study.manifest)['operations'].get(operation)
    if previous:
        if previous['status'] == 'finished':
            return previous['result']
        raise ValueError('Preparation already attempted or interrupted; inspect instead of replay')
    if plan_path.exists():
        raise ValueError('Prepared plan already exists; never overwrite or replay preparation')
    study.reserve(operation, 'metadata', timeout=1200)
    outcomes, selected, new_roles, proofs = [], [], {}, {}
    try:
        state = read_json(study.manifest)
        roles, known = allowed_sources(state)
        holds_path = study.folder / 'collection/intake-holds.json'
        holds = read_json(holds_path).get('sources', {}) if holds_path.exists() else {}
        fixed_holds = ROOT / 'data-manifests/dataset-v2-compilation-holds.json'
        if fixed_holds.exists():
            holds = {**holds, **read_json(fixed_holds)['sources']}
        rows = read_json(path)['results']
        candidates = []
        for item in rows:
            try:
                if item.get('decision') != 'candidate_requires_causal_harness_and_pinned_license_review':
                    raise ValueError('Screen decision: ' + str(item.get('decision')))
                inputs, source = saved_inputs(item, intake_recipe=intake_recipe)
                sid = 'aidev-' + str(item['dataset_id'])
                if comparison_spec is not None and sid not in comparisons:
                    raise ValueError('Source is outside the explicit original PR comparison specification')
                if sid in known:
                    raise ValueError('Source already in frozen cohorts; use its existing disposition')
                released = None
                resolution = None
                if sid in comparisons:
                    if sid not in holds or holds[sid].get('reason') not in pr_comparison.MISMATCH_HOLDS:
                        raise ValueError('Only an original comparison mismatch hold may use this explicit policy')
                    pr_comparison.untried_source(sid, state)
                    resolution = pr_comparison.resolve(item, inputs['files'], comparisons[sid])
                    resolution['predecessor_hold'] = holds[sid]
                elif sid in holds:
                    released = license_hold_resolution(item, holds[sid])
                role = roles.get(item['repo'], item['proposed_role'])
                if role != item['proposed_role']:
                    raise ValueError('Metadata role conflicts with frozen repository role')
                candidates.append((inputs['repo']['size'], item['dataset_id'], item, inputs, source, released, resolution))
            except (ValueError, KeyError, OSError, TypeError) as exc:
                outcomes.append({'source_case_id': 'aidev-' + str(item.get('dataset_id')),
                                 'status': 'not_admitted', 'reason': str(exc)})
        for _, _, item, inputs, source, released, resolution in sorted(candidates)[:limit]:
            sid = 'aidev-' + str(item['dataset_id'])
            identity = sid + '-ds2-' + name
            outcome = {'source_case_id': sid, 'role': item['proposed_role']}
            try:
                work = CACHE / 'dataset-v2-source/cases' / identity
                if work.exists() or (ROOT / 'cases' / identity).exists():
                    raise ValueError('Source preparation artifacts already exist')
                work.mkdir(parents=True)
                objects = runtime_storage_path(state, 'audit-staging') / (identity + '.git')
                if objects.exists():
                    raise ValueError('Pinned Git object cache already exists')

                def command(args, timeout=60, *, download=False):
                    study.check_metadata_step(operation, timeout=timeout)
                    if download:
                        study.check('metadata', timeout=timeout)
                    result = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=NO_CONSOLE)
                    if result.returncode:
                        raise ValueError('Git provenance command failed: ' + result.stderr.decode('utf-8', 'replace')[:600])
                    return result.stdout

                command(['git', 'init', '--bare', str(objects)], 20)
                prefix = ['git', '-c', 'core.longpaths=true', '--git-dir=' + str(objects)]
                refs = [item['base'], item['head']]
                if resolution:
                    refs.append(resolution['merge_base'])
                command([*prefix, 'fetch', '--no-tags', '--depth=' + ('32' if resolution else '1'),
                         'https://github.com/' + item['repo'] + '.git', *refs], download=True)

                def git(*args):
                    return command([*prefix, *args], 30)

                base = item['base']
                if resolution:
                    merge_bases = git('merge-base', '--all', item['base'], item['head']).decode().splitlines()
                    parents = git('rev-list', '--parents', '-n', '1', item['head']).decode().split()
                    if merge_bases != [resolution['merge_base']] or parents != [item['head'], resolution['merge_base']]:
                        raise ValueError('Actual original Git ancestry differs from the bound PR comparison')
                    resolution['git_graph'] = {'original_api_base': item['base'], 'head': item['head'],
                                               'merge_bases': merge_bases, 'head_parents': parents[1:]}
                    base = resolution['merge_base']
                file = inputs['files'][0]['filename']
                changed = git('diff', '--name-only', '-z', base, item['head']).decode('utf-8').strip('\0').split('\0')
                if changed != [file]:
                    raise ValueError('Exact Git diff differs from screened one-file patch')
                for revision in (base, item['head']):
                    for entry in git('ls-tree', '-rz', '--name-only', revision).decode('utf-8').split('\0'):
                        if entry:
                            safe_relative(entry)
                names = git('ls-tree', '--name-only', base).decode('utf-8').splitlines()
                license_name = license_filename(names)
                if license_name is None:
                    raise ValueError('Pinned root license missing')
                license_bytes = git('show', base + ':' + license_name)
                family = pinned_license_family(license_bytes)
                if released and (license_name != released['source_filename'] or family != released['family']
                                 or hashlib.sha256(license_bytes).hexdigest() != released['license_sha256']):
                    raise ValueError('Fetched original license differs from hold resolution')
                blobs = {role: git('rev-parse', revision + ':' + file).decode().strip()
                         for role, revision in (('base', base), ('head', item['head']))}
                if blobs['head'] != inputs['files'][0]['sha']:
                    raise ValueError('Screened file hash differs from Git blob')
                for key, data in [('source-record.json', source.read_bytes()),
                                  ('pr.json', (ROOT / item['artifacts']['pr']['path']).read_bytes()),
                                  ('files.json', (ROOT / item['artifacts']['files']['path']).read_bytes()),
                                  ('base-LICENSE', license_bytes), ('test.patch', b''),
                                  ('repair.patch', git('diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--binary',
                                                       base, item['head'], '--', file))]:
                    (work / key).write_bytes(data)
                def relative(name):
                    return (work / name).relative_to(ROOT).as_posix()
                info = {'policy': policy, 'source_case_id': sid, 'source_blobs': blobs,
                        'python_image': 'python:3.11-slim-bookworm',
                        'runtime_qualification': qualification,
                        'pinned_license': {'path': relative('base-LICENSE'), 'sha256': sha256(work / 'base-LICENSE'),
                                           'family': family, 'source_filename': license_name,
                                           'current_metadata_hint': item['license_spdx_hint'],
                                           'hint_matches_pinned_family': item['license_spdx_hint'] == family}}
                for field, name_ in [('source_record', 'source-record.json'), ('pr_metadata', 'pr.json'), ('pr_files', 'files.json')]:
                    info[field] = relative(name_)
                    info[field + '_sha256'] = sha256(work / name_)
                if resolution:
                    info['source_base_resolution'] = resolution
                write_json(work / (provenance_prefix + '-provenance.json'), info)
                case = {'case_id': identity, 'source_case_id': sid, 'record_id': item['dataset_id'], 'source_kind': 'aidev',
                        'dataset': 'hao-li/AIDev', 'dataset_revision': 'b8dc67df93e7c11f6f20c84129db7232eb1ec253',
                        'revision': 'v5', 'table': 'all_pull_request', 'repo_url': 'https://github.com/' + item['repo'],
                        'base': base, 'head': item['head'], 'allowed_file': file, 'license': family,
                        'verify_pinned_license': True, 'runner_kind': 'python-source-v2', 'split': 'development',
                        'experiment_role': item['proposed_role'], 'dataset_protocol': 'dataset-v2',
                        'generation_protocol': 'single-line-site-v3', 'local_compilation_check': True,
                        'test_targets': [file], 'frozen_test_files': [], 'fail_to_pass': [], 'pass_to_pass': [],
                        'source_id_matching': 'exact', 'python_image': info['python_image'], 'dependencies': [],
                        'pytest_plugins': [], 'install_project': False, 'test_workdir': 'work', 'python_paths': ['.'],
                        'resources': {'memory_mb': 1024, 'cpus': 1}, 'build_timeout': 1200, 'test_timeout': 300,
                        'actor': 'unknown', 'historical_hypothesis': 'Check original base/fixed with the same declared owned harness; no label or historical CI inferred.'}
                if resolution:
                    case.update(source_base_policy=pr_comparison.POLICY, original_api_base=item['base'])
                if intake_recipe in {'setuptools-metadata', 'hatchling-metadata', 'loki-import'}:
                    del case['local_compilation_check']
                    case.update(local_configuration_check=True,
                                configuration_recipe=('original_loki_import' if intake_recipe == 'loki-import' else
                                                      'generic_hatchling_metadata' if intake_recipe == 'hatchling-metadata'
                                                      else 'generic_setuptools_metadata'),
                                dependencies=list(dependencies))
                for field, name_ in [('repair_patch', 'repair.patch'), ('test_patch', 'test.patch'),
                                     (provenance_prefix + '_provenance', provenance_prefix + '-provenance.json')]:
                    case[field], case[field + '_sha256'] = relative(name_), sha256(work / name_)
                case['source_record_sha256'] = info['source_record_sha256']
                check_provenance(case)
                validate_case(case)
                write_json(ROOT / 'cases' / identity / 'case.json', case)
                selected.append({'source_case_id': sid, 'repo': item['repo'], 'role': case['experiment_role'],
                                 'base_commit': base, 'upstream_head': item['head'], 'case_id': identity,
                                 'case_sha256': sha256(ROOT / 'cases' / identity / 'case.json'),
                                 'source_version': 'local-Python3.11-' + intake_recipe, 'product_files': [file], 'test_files': []})
                new_roles[item['repo']] = case['experiment_role']
                proofs[item['repo']] = {'pr_metadata': info['pr_metadata'], 'pr_metadata_sha256': info['pr_metadata_sha256']}
                outcome.update(status='prepared', case_id=identity)
            except BudgetStop:
                raise
            except (ValueError, OSError, subprocess.SubprocessError) as exc:
                outcome.update(status='held_before_trial', reason=str(exc))
            outcomes.append(outcome)
            if outcome['status'] == 'held_before_trial':
                if not resolution:
                    holds[sid] = {'reason': outcome['reason'], 'recorded_at': now(), 'operation': operation}
                    write_json(holds_path, {'sources': holds, 'updated_at': now()})
            write_json(study.folder / (name + '-preparation-progress.json'), {'updated_at': now(), 'outcomes': outcomes})
        if selected:
            supplement = ROOT / 'data-manifests' / ('dataset-v2-source-supplement-' + name + '.json')
            write_json(supplement, {'schema': 'v2-source-role-supplement-v1', 'source_revision': 'b8dc67df93e7c11f6f20c84129db7232eb1ec253',
                                  'repo_roles': new_roles, 'selected': selected, 'repo_provenance': proofs})
            with batch_lock(study.lock, wait_seconds=study.metadata_lock_wait_seconds):
                state = read_json(study.manifest)
                state.setdefault('source_role_supplements', []).append({'path': supplement.relative_to(ROOT).as_posix(),
                                                                       'sha256': sha256(supplement)})
                allowed_sources(state)
                write_json(study.manifest, state)
                write_json(plan_path, {'created_at': now(), 'source_role_lock_sha256': state['source_role_lock']['sha256'],
                           'repo_roles': allowed_sources(state)[0], 'selected': selected,
                           'targets': {'real': sum(study.specification(state)['targets']['real'].values())},
                           'qualification': qualification + '; not labels or historical CI; no generator.'})
                freeze_plan(study, plan_path)
        receipt = {'recorded_at': now(), 'prepared': len(selected), 'outcomes': outcomes,
                   'counts': dict(Counter(o['status'] for o in outcomes)),
                   'plan': plan_path.relative_to(ROOT).as_posix() if selected else None,
                   'plan_sha256': sha256(plan_path) if selected else None}
        write_json(study.folder / (name + '-preparation-result.json'), receipt)
        study.check('metadata')
        study.finish(operation, 'finished', result=receipt)
        return receipt
    except Exception as exc:
        study.finish(operation, 'failed', error=str(exc))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--limit', type=int, default=8)
    parser.add_argument('--recipe', choices=('compilation', 'setuptools-metadata', 'hatchling-metadata', 'loki-import'), default='compilation')
    parser.add_argument('--pr-comparison-spec', help='Explicit original merge-base provenance for never-admitted/unexecuted sources')
    args = parser.parse_args()
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    print(prepare(study, args.results, args.name, args.limit, intake_recipe=args.recipe, comparison_spec=args.pr_comparison_spec))


if __name__ == '__main__':
    main()
