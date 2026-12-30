"""Bind generic Django 4.2 app bootstrap to original source/test bytes."""
import ast
import re
from pathlib import Path

from .common import read_json, sha256
from .multicase import safe_relative
from .upstream_tests import cached_file

POLICY = 'django42_original_test_harness_v1'
CONTROL_GROUP_POLICY = 'django42_original_control_description_groups_v2'
CONTROL_PARSER = {
    'path': '.cache/dataset-v2-harness-source/python-log-parsers-726c5461.py',
    'sha256': '42f564edfee3c21751739bbf09d60cf3a3ecdc58ac5cf45717dc6b47a85d7459',
    'function': 'parse_log_django',
    'qualification': 'Source parser keys verbose unittest description text; all exact members must pass locally, never last-result wins.'}
SIGNATURE = ['verbosity', 'start_at', 'start_after', 'test_labels']


def inspect_original_tests(tree, files, descriptions, *, control_groups=False):
    """Container-only caller; parse source data, never import/execute it."""
    if type(control_groups) is not bool:
        raise ValueError('Control description group policy must be an explicit boolean')
    from .multicase import django_description_targets
    root = Path(tree).resolve()
    runner = root / 'tests/runtests.py'
    definitions = [n for n in ast.parse(runner.read_text(encoding='utf-8')).body
                   if isinstance(n, ast.FunctionDef) and n.name == 'setup_run_tests']
    if len(definitions) != 1 or [a.arg for a in definitions[0].args.args] != SIGNATURE:
        raise ValueError('Original Django bootstrap signature needs separate review')
    names = sorted(set(files) | {'tests/runtests.py'})
    inventory = {}
    for name in names:
        path = root / safe_relative(name)
        if path.is_symlink() or not path.resolve().is_relative_to(root) or path.stat().st_size > 2_000_000:
            raise ValueError('Unsafe or oversized original test source')
        inventory[name] = sha256(path)
    if control_groups:
        members = django_description_targets(root, files, descriptions, groups=True)
        single = {description: nodes[0] for description, nodes in members.items() if len(nodes) == 1}
        grouped = {description: nodes for description, nodes in members.items() if len(nodes) > 1}
        value = {'harness_files': inventory, 'call_signature': SIGNATURE, 'descriptions': single}
        if grouped:
            value.update(description_groups=grouped, parser_evidence=dict(CONTROL_PARSER))
        return value
    return {'harness_files': inventory, 'call_signature': SIGNATURE,
            'descriptions': django_description_targets(root, files, descriptions)}


def proof(case):
    required = ('django_test_provenance', 'django_test_provenance_sha256', 'django_upstream_test_apps',
                'source_case_id', 'base', 'source_record_sha256', 'test_patch_sha256', 'test_targets', 'frozen_test_files')
    if any(name not in case for name in required):
        raise ValueError('Django original test proof fields missing')
    if (case.get('source_kind') != 'swebench' or case.get('dataset_protocol') != 'dataset-v2'
            or case.get('repo_url') != 'https://github.com/django/django'
            or case.get('source_version') != '4.2' or case.get('django_upstream_test_app')
            or case.get('django_sqlite') is not True or case.get('source_id_matching') != 'django_unittest_pytest'):
        raise ValueError('Generic Django bootstrap requires the pinned 4.2 source protocol')
    value = read_json(cached_file(case['django_test_provenance'], case['django_test_provenance_sha256']))
    groups = case.get('django_test_description_groups', {})
    wanted = {'policy': CONTROL_GROUP_POLICY if groups else POLICY, 'source_case_id': case['source_case_id'], 'base_commit': case['base'],
              'source_record_sha256': case['source_record_sha256'], 'test_patch_sha256': case['test_patch_sha256'],
              'apps': case['django_upstream_test_apps'], 'descriptions': case.get('django_test_descriptions', {}),
              'call_signature': SIGNATURE}
    if groups:
        wanted.update(description_groups=groups, parser_evidence=CONTROL_PARSER)
        cached_file(CONTROL_PARSER['path'], CONTROL_PARSER['sha256'])
    if any(value.get(k) != v for k, v in wanted.items()):
        raise ValueError('Django original harness proof differs from the case')
    apps = value['apps']
    if (not isinstance(apps, list) or not 1 <= len(apps) <= 8 or len(set(apps)) != len(apps)
            or any(not isinstance(app, str) or not re.fullmatch('[A-Za-z_][A-Za-z0-9_]*', app) for app in apps)):
        raise ValueError('Explicit bounded Django test apps required')
    target_apps = set()
    for target in case['test_targets']:
        parts = safe_relative(target.split('::')[0]).split('/')
        if len(parts) < 3 or parts[0] != 'tests':
            raise ValueError('Django test target lacks an original app path')
        target_apps.add(parts[1])
    if target_apps != set(apps) or set(apps) & {'postgres_tests', 'gis_tests', 'oracle', 'mysql'}:
        raise ValueError('Django app proof is incomplete or requires an external database')
    inventory = value.get('harness_files')
    if (not isinstance(inventory, dict) or 'tests/runtests.py' not in inventory
            or not set(case['frozen_test_files']) <= set(inventory)
            or any(not re.fullmatch('[0-9a-f]{64}', digest) for digest in inventory.values())):
        raise ValueError('Original Django harness inventory incomplete')
    for name in inventory:
        safe_relative(name)
    return value


def verify_sources(case, tree):
    value = proof(case)
    root = Path(tree).resolve()
    for name, digest in value['harness_files'].items():
        path = root / safe_relative(name)
        if path.is_symlink() or not path.resolve().is_relative_to(root) or sha256(path) != digest:
            raise ValueError('Original Django source/harness changed: ' + name)
    if groups := case.get('django_test_description_groups'):
        from .multicase import django_description_targets
        wanted = {description: [node] for description, node in case.get('django_test_descriptions', {}).items()} | groups
        if django_description_targets(root, case['frozen_test_files'], wanted, groups=True) != wanted:
            raise ValueError('Original Django control description members changed')
    return value
