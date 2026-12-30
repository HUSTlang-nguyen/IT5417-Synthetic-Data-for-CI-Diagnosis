"""Prepare fresh SWE reference-test cases using passing recipes from the same repo/version."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
import re

from .batch import batch_lock
from .common import ROOT, CACHE, case_config, now, read_json, sha256, write_json
from .data_study import DataStudy
from .dataset_experiment import freeze_plan
from .multicase import check_bootstrap_pins, django_test_target, django_test_targets, patch_paths, validate_case
from .source_roles import allowed_sources


ENVIRONMENT_FIELDS = ('runner_kind', 'python_image', 'python_paths', 'dependencies',
                      'pytest_plugins', 'install_project', 'resources', 'build_timeout',
                      'test_timeout', 'test_workdir', 'pytest_version', 'scm_build_version',
                      'stdlib_distutils', 'system_tools', 'bootstrap_toolchain', 'writable_dirs', 'django_sqlite',
                      'django_disable_nose')
WHITESPACE_REPOS = {'marshmallow-code/marshmallow', 'pvlib/pvlib-python', 'pydata/xarray',
                   'pylint-dev/astroid', 'pytest-dev/pytest', 'pallets/flask', 'pyvista/pyvista',
                   'sphinx-doc/sphinx', 'sqlfluff/sqlfluff', 'scikit-learn/scikit-learn'}


def template_score(case, result, *, verified_fixed_head=False):
    """A fixed-side pass with skipped source controls is not a proven recipe."""
    if not result.get('head_passed') or not (result.get('historical_supported') or verified_fixed_head):
        return None
    return (len(set(case.get('dependencies', []))),
            len(case.get('fail_to_pass', [])) + len(case.get('pass_to_pass', [])), case['case_id'])


def fixed_head_references_complete(case, source, raw):
    """Saved structured outcomes qualify an environment only, never a fault or passing gate.

    The caller checks the explicitly pinned case/run hashes and terminal ledger.
    No source, test, log or application code is executed here. Fresh cases still
    require their own full base/fixed execution and immutable evidence audit.
    """
    if (raw.get('source') != case or source.get('instance_id') != case.get('source_case_id')
            or source.get('base_commit') != case.get('base')
            or 'https://github.com/' + source.get('repo', '') != case.get('repo_url')
            or raw.get('head_passed') is not True or raw.get('head', {}).get('exit_code') != 0
            or raw.get('head', {}).get('timed_out') is not False):
        return False
    expected = {key: references(source, key) for key in ('FAIL_TO_PASS', 'PASS_TO_PASS')}
    if (not expected['FAIL_TO_PASS'] or expected['FAIL_TO_PASS'] != case.get('fail_to_pass', [])
            or expected['PASS_TO_PASS'] != case.get('pass_to_pass', [])
            or any(len(set(ids)) != len(ids) for ids in expected.values())):
        return False
    groups = [g for g in raw.get('source_test_resolution', []) if g.get('role') == 'head']
    nonempty = {key for key, ids in expected.items() if ids}
    if len(groups) != len(nonempty) or {g.get('set') for g in groups} != nonempty:
        return False
    for group in groups:
        records = group.get('records', [])
        ids = expected[group['set']]
        if (len(records) != len(ids) or {r.get('source_id') for r in records} != set(ids)
                or any(r.get('observed') != 'pass' or r.get('expected') != 'pass'
                       or not r.get('resolved_name') or r.get('resolution') not in {
                           'exact', 'exact_unique_function_name', 'unique_truncated_parameter_prefix'}
                       for r in records)):
            return False
    return True


def references(row, key):
    value = row.get(key) or []
    value = json.loads(value) if isinstance(value, str) else value
    if not isinstance(value, list) or any(not isinstance(t, str) or not t for t in value):
        raise ValueError('Invalid original test references')
    return value


def declared_templates(request, source_revision):
    """Explicit environment pilots, never evidence of a passing source.

    Fixed candidate IDs and pinned metadata bound each pilot. Only normal
    environment fields transfer; fresh source/reference/image gates still run.
    """
    recipes = request.get('new_environment_recipes', [])
    ids = request.get('candidate_ids', [])
    if (not isinstance(recipes, list) or len(recipes) > 4
            or (recipes and (not isinstance(ids, list) or not 1 <= len(ids) <= 8))):
        raise ValueError('Declared environments require a bounded explicit pilot')
    result = {}
    for recipe in recipes:
        required = {'repository', 'source_version', 'license', 'dataset', 'dataset_revision',
                    'environment', 'evidence', 'qualification'}
        if not isinstance(recipe, dict) or set(recipe) != required:
            raise ValueError('Incomplete declared environment')
        env = recipe['environment']
        if (not isinstance(env, dict) or not set(env) <= set(ENVIRONMENT_FIELDS)
                or not {'runner_kind', 'python_image', 'dependencies', 'resources', 'build_timeout',
                        'test_timeout', 'test_workdir', 'python_paths', 'install_project'} <= set(env)
                or not isinstance(recipe['repository'], str) or recipe['repository'] not in request['repositories']
                or not isinstance(recipe['source_version'], str)
                or not re.fullmatch('[0-9][A-Za-z0-9_.-]{0,30}', recipe['source_version'])
                or recipe['dataset'] != 'princeton-nlp/SWE-bench'
                or recipe['dataset_revision'] != source_revision
                or not isinstance(recipe['qualification'], str) or not recipe['qualification'].strip()):
            raise ValueError('Declared recipe cannot transfer controls, labels, gates or another source revision')
        evidence = recipe['evidence']
        if (not isinstance(evidence, dict) or set(evidence) != {'path', 'sha256'}
                or not isinstance(evidence['path'], str)
                or not evidence['path'].startswith('.cache/dataset-v2-harness-source/')
                or not isinstance(evidence['sha256'], str) or not re.fullmatch('[0-9a-f]{64}', evidence['sha256'])):
            raise ValueError('Pinned cached harness metadata required')
        from .multicase import safe_relative
        path = (ROOT / safe_relative(evidence['path'])).resolve()
        if (not path.is_relative_to((CACHE / 'dataset-v2-harness-source').resolve())
                or path.is_symlink() or sha256(path) != evidence['sha256']):
            raise ValueError('Declared recipe evidence changed or escaped')
        key = recipe['repository'], recipe['source_version']
        if key in result:
            raise ValueError('Duplicate declared environment')
        template = {**deepcopy(env), **{k: recipe[k] for k in ('dataset', 'dataset_revision', 'license')},
                    'repo_url': 'https://github.com/' + recipe['repository']}
        result[key] = (template, {'environment_basis': 'new_declared_trial',
                                  'evidence': deepcopy(evidence), 'qualification': recipe['qualification']})
    return result


def make_case(template, row, item, name, repair_hash, test_hash, *, django_descriptions=None, django_groups=None):
    """Only environment fields are inherited; no correction, gate, test or label transfer."""
    sid = row['instance_id']
    if (sid != item['source_case_id'] or template['repo_url'] != 'https://github.com/' + row['repo']
            or row['base_commit'] != item['base_commit']):
        raise ValueError('Source/cohort/template identity mismatch')
    f2p, p2p = references(row, 'FAIL_TO_PASS'), references(row, 'PASS_TO_PASS')
    if not f2p:
        raise ValueError('No supplied FAIL_TO_PASS')
    repo = row['repo']
    if repo == 'django/django':
        targets = sorted({node for target in f2p + p2p
                          for node in django_test_targets(target, django_descriptions, django_groups)})
        matching = 'django_unittest_pytest'
    else:
        if any('::' not in t or any(word in t.lower() for word in ('httpbin', 'remote_server', 'network', 'online'))
               for t in f2p + p2p):
            raise ValueError('Requires a separately reviewed test-reference or network recipe')
        targets = sorted({t.split('::')[0] for t in f2p + p2p})
        matching = ('swebench_pytest_whitespace' if repo in WHITESPACE_REPOS else
                    'swebench_pytest_options' if repo in {'psf/requests', 'pydicom/pydicom', 'pylint-dev/pylint'}
                    else template.get('source_id_matching', 'exact'))
    case = {key: deepcopy(template[key]) for key in ENVIRONMENT_FIELDS if key in template}
    case.update(case_id=sid + '-ds2-' + name, source_case_id=sid, record_id=sid, source_kind='swebench',
                dataset=template['dataset'], dataset_revision=template['dataset_revision'],
                table=row['original_split'], repo_url=template['repo_url'], base=row['base_commit'],
                head='base+repair:' + repair_hash, allowed_file=item['product_files'][0],
                license=template['license'], verify_pinned_license=True, split='development',
                experiment_role=item['role'], dataset_protocol='dataset-v2',
                generation_protocol='single-line-site-v3', source_version=row['version'],
                fail_to_pass=f2p, pass_to_pass=p2p, test_targets=targets,
                frozen_test_files=item['test_files'], source_id_matching=matching, actor='unknown',
                historical_hypothesis='Execute the complete supplied F2P/P2P references on base and repaired source with the same test patch. No causal label or historical CI result inferred.',
                recipe_basis='Same repository and source-version passing environment; fresh source, image and evidence gates required. No template result transfer.')
    root = '.cache/dataset-v2-source/cases/' + case['case_id']
    case.update(repair_patch=root + '/repair.patch', repair_patch_sha256=repair_hash,
                test_patch=root + '/test.patch', test_patch_sha256=test_hash)
    if django_descriptions:
        case['django_test_descriptions'] = deepcopy(django_descriptions)
    if django_groups:
        case['django_test_description_groups'] = deepcopy(django_groups)
    return case


def prepare(study, request_path, name, limit):
    if not re.fullmatch('[a-z0-9][a-z0-9-]{0,40}', name) or type(limit) is not int or not 1 <= limit <= 40:
        raise ValueError('Bounded fresh preparation name/limit required')
    operation = 'prepare-' + name
    state = read_json(study.manifest)
    prior = state['operations'].get(operation)
    if prior:
        if prior['status'] == 'finished':
            return prior['result']
        raise ValueError('Interrupted/failed preparation cannot be replayed')
    path = (ROOT / request_path).resolve()
    if not path.is_relative_to((ROOT / 'data-manifests').resolve()):
        raise ValueError('Use a pinned intake manifest')
    request = read_json(path)
    if (request.get('schema') != 'swe-reference-intake-v1' or not request.get('repositories')
            or len(set(request['repositories'])) != len(request['repositories'])):
        raise ValueError('Invalid SWE intake request')
    candidate_ids = request.get('candidate_ids')
    if candidate_ids is not None and (not isinstance(candidate_ids, list) or not 1 <= len(candidate_ids) <= 40
            or len(set(candidate_ids)) != len(candidate_ids)
            or any(not isinstance(sid, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,120}', sid)
                   for sid in candidate_ids)):
        raise ValueError('Explicit candidate identities must be unique and bounded')
    template_policy = request.get('environment_template_policy', 'strict_reproduction')
    pins = request.get('fixed_head_templates', [])
    if (template_policy not in {'strict_reproduction', 'fixed_head_complete_v1'}
            or not isinstance(pins, list) or len(pins) > 8
            or (template_policy == 'strict_reproduction' and pins)
            or (template_policy == 'fixed_head_complete_v1' and not pins)):
        raise ValueError('Invalid explicit environment-template policy')
    fixed_pins = {}
    for pin in pins:
        if (not isinstance(pin, dict) or set(pin) != {'case_id', 'run_id', 'case_sha256', 'manifest_sha256'}
                or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,180}', pin['case_id'])
                or not re.fullmatch('reproduce-[0-9TZ]+', pin['run_id'])
                or any(not re.fullmatch('[0-9a-f]{64}', pin[k]) for k in ('case_sha256', 'manifest_sha256'))
                or pin['case_id'] in fixed_pins):
            raise ValueError('Invalid or duplicate fixed-head template pin')
        fixed_pins[pin['case_id']] = pin
    study.reserve(operation, 'metadata', timeout=600)
    try:
        roles, admitted = allowed_sources(state)
        source_lock = read_json(ROOT / state['source_role_lock']['path'])
        rows = {}
        for filename, digest in source_lock['sources'].items():
            source_path = (ROOT / filename).resolve()
            if not source_path.is_relative_to(CACHE.resolve()) or sha256(source_path) != digest:
                raise ValueError('Original cached SWE dataset changed')
            for row in read_json(source_path):
                rows[row['instance_id']] = row
        excluded = {r['sample_id'] for r in read_json(CACHE / 'dataset-v1/locked-v1.1.json')['records']}
        templates, template_scores = {}, {}
        for record in state['operations'].values():
            if record['stage'] != 'real_reproduction':
                continue
            case = case_config(record['artifacts']['case_id'])
            excluded.add(case['source_case_id'])  # Includes unknown and every failure.
            source = rows.get(case['source_case_id'])
            result = record.get('result') or {}
            pin = fixed_pins.get(case['case_id'])
            fallback = bool(pin and not result.get('historical_supported'))
            if fallback:
                if (record['status'] != 'finished' or result.get('run_id') != pin['run_id']
                        or not result.get('head_passed') or result.get('error')
                        or sha256(ROOT / 'cases' / case['case_id'] / 'case.json') != pin['case_sha256']):
                    raise ValueError('Pinned fixed-head environment differs from terminal ledger/case')
                saved = ROOT / 'runs' / pin['run_id'] / 'manifest.json'
                if sha256(saved) != pin['manifest_sha256'] or not source:
                    raise ValueError('Pinned fixed-head manifest/source changed')
                if not fixed_head_references_complete(case, source, read_json(saved)):
                    raise ValueError('Fixed-head environment lacks complete original reference passes')
            score = template_score(case, result, verified_fixed_head=fallback)
            if (not source or score is None
                    or source['repo'] not in request['repositories'] or case.get('test_reference_policy')
                    or case.get('local_compilation_check') or case.get('local_configuration_check')):
                continue
            run = ROOT / 'runs' / record['result']['run_id'] / 'manifest.json'
            raw = read_json(run)
            if (raw['source']['case_id'] != case['case_id'] or not raw['head_passed']
                    or (not fallback and not raw['historical_supported'])):
                raise ValueError('Passing template evidence differs from ledger')
            score = (int(bool(result.get('historical_supported'))),) + score
            key = source['repo'], source['version']
            if key in template_scores and score <= template_scores[key]:
                continue
            template_scores[key] = score
            templates[key] = (case, {'case_id': case['case_id'],
                                      'case_sha256': sha256(ROOT / 'cases' / case['case_id'] / 'case.json'),
                                      'run_id': record['result']['run_id'], 'manifest_sha256': sha256(run),
                                      'environment_basis': 'fixed_head_complete_v1' if fallback else 'strict_reproduction',
                                      'qualification': 'Environment metadata only; fresh source/image/reference gates required.'})
        for key, pair in declared_templates(request, source_lock['source_revision']).items():
            templates.setdefault(key, pair)  # Prefer a proven strict same-version recipe.
        if fixed_pins and set(fixed_pins) - {r['artifacts'].get('case_id') for r in state['operations'].values()
                                           if r['stage'] == 'real_reproduction'}:
            raise ValueError('Pinned environment template absent from the execution ledger')
        held_repos = set()
        holds_path = study.folder / 'collection/infrastructure-holds.json'
        if holds_path.exists():
            held_repos = set(read_json(holds_path)['repos'])
        # Existing reviewed source dispositions remain authoritative.
        reviewed_holds = ROOT / 'docs/evidence/dataset-v2-dec15-sphinx-backlog-feature-review.json'
        if reviewed_holds.exists():
            excluded.update(r['source_case_id'] for r in read_json(reviewed_holds)['cases'])
        policy = study.specification(state)
        repo_counts, role_counts = Counter(), Counter()
        for meta_path in (CACHE / 'dataset-v2/records-retrieval-v5').glob('*/manifest.json'):
            meta = read_json(meta_path)
            role_counts[meta['role']] += 1
            repo_counts[meta['role'], meta['repo'].removeprefix('https://github.com/')] += 1
        rejected = Counter()
        pools = defaultdict(list)
        for sid, item in admitted.items():
            row = rows.get(sid)
            if (sid in excluded or not row or row['repo'] not in request['repositories']
                    or (candidate_ids is not None and sid not in candidate_ids)):
                continue
            if 'https://github.com/' + row['repo'] in held_repos:
                rejected['repository_infrastructure_hold'] += 1
                continue
            text = (row.get('problem_statement') or '').lower().lstrip()
            if 'is your feature request related to a problem' in text or text.startswith(('feature request', 'add support for', 'support for ')):
                rejected['explicit_feature_template_deferred'] += 1
                continue
            pair = templates.get((row['repo'], row['version']))
            if pair is None:
                rejected['no_same_repo_version_passing_recipe'] += 1
                continue
            try:
                if (set(patch_paths(row['patch'])) != set(item['product_files'])
                        or not row.get('test_patch') or roles[row['repo']] != item['role']):
                    raise ValueError('Patch/cohort mismatch or no tests')
                # Parse all references before creating any artifacts; never drop one.
                make_case(pair[0], row, item, name, '0'*64, '0'*64)
            except (KeyError, ValueError) as exc:
                rejected[str(exc)] += 1
                continue
            pools[item['role'], item['repo']].append((item, row, pair))
        for pool in pools.values():
            pool.sort(key=lambda p: (len(p[0]['product_files']), p[0]['repair_bytes'], p[0]['source_case_id']))
        selected = []
        while any(pools.values()) and len(selected) < limit:
            for key in sorted(pools, key=lambda k: ({'validation': 0, 'test': 1, 'train': 2}[k[0]], k[1])):
                if not pools[key] or len(selected) >= limit:
                    continue
                role, repo = key
                cap = policy['maximum_per_repository']['real_train' if role == 'train' else role]
                if repo_counts[key] >= cap or role_counts[role] >= policy['targets']['real'][role]:
                    rejected['current_repository_or_role_capacity'] += len(pools[key])
                    pools[key].clear()
                    continue
                item, row, (template, binding) = pools[key].pop(0)
                identity = row['instance_id'] + '-ds2-' + name
                folder = CACHE / 'dataset-v2-source/cases' / identity
                case_path = ROOT / 'cases' / identity / 'case.json'
                if folder.exists() or case_path.exists():
                    raise ValueError('Source preparation would overwrite artifacts')
                folder.mkdir(parents=True)
                write_json(folder / 'source-record.json', row)
                for filename, field in (('repair.patch', 'patch'), ('test.patch', 'test_patch')):
                    (folder / filename).write_bytes(row[field].encode('utf-8'))
                case = make_case(template, row, item, name, sha256(folder / 'repair.patch'), sha256(folder / 'test.patch'))
                if binding.get('environment_basis') == 'new_declared_trial':
                    case['recipe_basis'] = ('New declared environment pilot, not previously proven passing. '
                                            'Full fresh base/fixed/reference/image/evidence gates required; no verdict or label transfer.')
                case.update(source_record_sha256=sha256(folder / 'source-record.json'), recipe_template=binding)
                validate_case(case)
                check_bootstrap_pins(case)
                write_json(case_path, case)
                selected.append({**item, 'case_id': identity, 'case_sha256': sha256(case_path)})
                repo_counts[key] += 1
                role_counts[role] += 1
        plan = ROOT / 'data-manifests' / ('dataset-v2-' + name + '-plan.json')
        if selected:
            if plan.exists():
                raise ValueError('Source plan already exists')
            write_json(plan, {'created_at': now(), 'repo_roles': roles, 'selected': selected,
                             'targets': {'real': sum(study.specification(state)['targets']['real'].values())},
                             'request': {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path)},
                             'qualification': 'Fresh source identities with supplied references; same repo/version environment, explicitly marked for a new declared trial. No passing gate/image/evidence, label or approval inherited.'})
            with batch_lock(study.lock, wait_seconds=study.metadata_lock_wait_seconds):
                freeze_plan(study, plan)
        result = {'recorded_at': now(), 'prepared': len(selected), 'by_role': dict(Counter(r['role'] for r in selected)),
                  'rejections': dict(rejected), 'plan': plan.relative_to(ROOT).as_posix() if selected else None,
                  'plan_sha256': sha256(plan) if selected else None, 'new_screened_identities': 0}
        write_json(study.folder / (name + '-preparation-result.json'), result)
        study.check('metadata')
        study.finish(operation, 'finished', result=result)
        return result
    except Exception as exc:
        study.finish(operation, 'failed', error=str(exc))
        raise


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', required=True)
    parser.add_argument('--name', required=True)
    parser.add_argument('--limit', type=int, default=8)
    args = parser.parse_args()
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    print(prepare(study, args.request, args.name, args.limit))
