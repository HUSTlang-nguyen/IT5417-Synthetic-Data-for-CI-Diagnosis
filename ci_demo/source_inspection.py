"""Read pinned AIDev Git metadata before choosing a causal execution recipe.

This stage never imports, parses as Python, installs or executes source. It does
not create an experiment case, passing gate, label or dataset record.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess

from .common import ROOT, CACHE, NO_CONSOLE, now, read_json, sha256, write_json
from .batch import batch_lock
from .data_study import DataStudy, runtime_storage_path
from .github_metadata import checked_items
from .multicase import safe_relative, license_filename, is_test
from .compilation_intake import pinned_license_family
from .source_roles import allowed_sources


def cache_file(binding):
    literal = ROOT / safe_relative(binding['path'])
    if (literal.is_symlink() or not literal.resolve().is_relative_to(CACHE.resolve())
            or sha256(literal) != binding['sha256']):
        raise ValueError('Original metadata cache/hash mismatch')
    return literal


def checked_record(results_path, dataset_id):
    if type(dataset_id) is not int or dataset_id <= 0:
        raise ValueError('One original positive integer dataset ID required')
    path = ROOT / safe_relative(results_path)
    if path.is_symlink() or not path.resolve().is_relative_to((ROOT / 'data-manifests').resolve()):
        raise ValueError('Use published original screen results')
    result = read_json(path)
    matches = [r for r in result['results'] if r.get('dataset_id') == dataset_id]
    if len(matches) != 1 or matches[0].get('decision') != 'candidate_requires_causal_harness_and_pinned_license_review':
        raise ValueError('Need one original eligible metadata row, not a held source')
    row = matches[0]
    work = ROOT / safe_relative(result['worklist'])
    if (work.is_symlink() or not work.resolve().is_relative_to((ROOT / 'data-manifests').resolve())
            or sha256(work) != result['worklist_sha256']):
        raise ValueError('Original worklist binding changed')
    worklist = read_json(work)
    if worklist.get('source_revision') != 'b8dc67df93e7c11f6f20c84129db7232eb1ec253':
        raise ValueError('Unknown original source revision')
    selected = [r for r in worklist['selected'] if r['id'] == dataset_id]
    if len(selected) != 1:
        raise ValueError('Ambiguous original worklist identity')
    # Original November worklists omitted the version field. Normalize only
    # that missing field in memory; the pinned worklist/projection bytes,
    # revision, identity, merge and artifact checks remain mandatory.
    item, source = checked_items({'schema': worklist.get('schema', 'aidev-metadata-worklist-v1'),
                                  'selected': selected}, ROOT, CACHE, sha256)[0]
    data = {key: read_json(cache_file(row['artifacts'][key])) for key in ('repo', 'pr', 'files')}
    repo, pr, files = data['repo'], data['pr'], data['files']
    original = cache_file({'path': ((ROOT / row['artifacts']['pr']['path']).parent.relative_to(ROOT) / 'source-record.json').as_posix(),
                           'sha256': row['source_record_sha256']})
    if (read_json(original) != source or item['proposed_role'] != row['proposed_role']
            or row['repo'] != repo['full_name'] or repo.get('fork') is not False or repo.get('private')
            or not re.fullmatch(r'[\w.-]+/[\w.-]+', row['repo']) or '..' in row['repo']
            or source['repo_url'] != 'https://api.github.com/repos/' + row['repo']
            or source['number'] != pr['number'] or row['pr'] != pr['number']
            or not pr.get('merged_at') or source['merged_at'] != pr['merged_at']
            or not isinstance(files, list) or not 1 <= len(files) <= 12
            or pr['changed_files'] != len(files)):
        raise ValueError('Original canonical repository/merge/file identity mismatch')
    for role in ('base', 'head'):
        if (pr[role]['sha'] != row[role] or not re.fullmatch('[0-9a-f]{40}', row[role])
                or (pr[role].get('repo') or {}).get('full_name') != row['repo']):
            raise ValueError('Pinned commit/repository identity mismatch')
    names = [safe_relative(f['filename']) for f in files]
    if (len(names) != len(set(names)) or row['base'] == row['head']
            or any(f['status'] not in {'modified', 'added', 'removed'} for f in files)):
        raise ValueError('Renames, duplicate paths or empty source deltas need separate review')
    return row, data


def tree_inventory(raw):
    inventory = {}
    for entry in raw.rstrip(b'\0').split(b'\0'):
        if not entry:
            continue
        header, path = entry.split(b'\t', 1)
        mode, kind, blob = header.decode('ascii').split(' ')
        name = safe_relative(path.decode('utf-8'))
        if name in inventory or not re.fullmatch('[0-9a-f]{40}', blob):
            raise ValueError('Ambiguous Git path/blob inventory')
        inventory[name] = {'mode': mode, 'kind': kind, 'blob': blob}
    return inventory


def inspect(study, results_path, dataset_id):
    from .collection_worker import Collection
    from .collection_checkpoint import write_checkpoint
    sid = 'aidev-' + str(dataset_id)
    operation = 'inspect-' + sid
    with batch_lock(study.folder / 'inspection-control.lock', wait_seconds=5):
        state = read_json(study.manifest)
        previous = state['operations'].get(operation)
        if previous:
            if previous['status'] == 'finished':
                return previous['result']
            raise ValueError('Inspection already attempted; inspect retained evidence, never replay')
        if Collection(study).status()['worker_live'] or any(
                r['status'] == 'reserved' and r['stage'] in {'metadata', 'audit', 'real_reproduction'}
                for r in state['operations'].values()):
            raise ValueError('Another guarded operation is live')
        roles, known = allowed_sources(state)
        row, data = checked_record(results_path, dataset_id)
        if sid in known or (row['repo'] in roles and roles[row['repo']] != row['proposed_role']):
            raise ValueError('Existing source disposition or repository role remains authoritative')
        for hold_file in (study.folder / 'collection/intake-holds.json',
                          ROOT / 'data-manifests/dataset-v2-compilation-holds.json'):
            if hold_file.exists() and sid in read_json(hold_file).get('sources', {}):
                raise ValueError('Retained source hold requires its existing resolution workflow')
        infrastructure = study.folder / 'collection/infrastructure-holds.json'
        if infrastructure.exists() and 'https://github.com/' + row['repo'] in read_json(infrastructure).get('repos', {}):
            raise ValueError('Retained repository infrastructure hold remains authoritative')
        folder = CACHE / 'dataset-v2-source-inspections' / sid
        objects = runtime_storage_path(state, 'audit-staging') / (operation + '.git')
        if folder.exists() or objects.exists():
            raise ValueError('Inspection artifacts already exist; never overwrite')
        study.reserve(operation, 'metadata', timeout=600)
        pointer = CACHE / 'dataset-v2-active-metadata.json'
        progress = {'operation': operation, 'kind': 'aidev_git_inspection', 'status': 'running',
                    'pid': os.getpid(), 'recorded_at': now(), 'source_case_id': sid,
                    'implementation_sha256': sha256(__file__),
                    'requested': 1, 'output': str(folder), 'progress': str(folder / 'checkpoint.json')}
        try:
            folder.mkdir(parents=True)
            write_json(pointer, progress)
            write_checkpoint(study)

            def command(args, timeout=30, *, download=False):
                study.check_metadata_step(operation, timeout=timeout)
                if download:
                    study.check('metadata', timeout=timeout)
                result = subprocess.run(args, capture_output=True, timeout=timeout, creationflags=NO_CONSOLE)
                if result.returncode:
                    write_json(folder / 'git-error.json', {'arguments': args, 'returncode': result.returncode,
                                                          'stderr': result.stderr.decode('utf-8', 'replace')[:2000]})
                    raise ValueError('Git metadata command failed; retained git-error.json')
                if len(result.stdout) > 16 * 1024**2:
                    raise ValueError('Bounded Git metadata output exceeded')
                return result.stdout

            command(['git', 'init', '--bare', str(objects)], 20)
            prefix = ['git', '-c', 'core.longpaths=true', '--git-dir=' + str(objects)]
            command([*prefix, 'fetch', '--no-tags', '--depth=1', 'https://github.com/' + row['repo'] + '.git',
                     row['base'], row['head']], 150, download=True)
            inventories = {}
            for role in ('base', 'head'):
                inventories[role] = tree_inventory(command([*prefix, 'ls-tree', '-rz', row[role]]))
                write_json(folder / (role + '-tree.json'), inventories[role])
                write_json(folder / 'checkpoint.json', {**progress, 'stage': role + '_tree_saved'})
            changed = command([*prefix, 'diff', '--no-renames', '--name-only', '-z', row['base'], row['head']])
            if set(changed.decode('utf-8').rstrip('\0').split('\0')) != {f['filename'] for f in data['files']}:
                raise ValueError('Actual original Git delta differs from screened file list')
            for f in data['files']:
                if f['status'] != 'removed' and inventories['head'].get(f['filename'], {}).get('blob') != f['sha']:
                    raise ValueError('Screened original head blob differs from Git')
            roots = [n for n in inventories['base'] if '/' not in n]
            license_name = license_filename(roots)
            if license_name is None or inventories['base'][license_name]['mode'] not in {'100644', '100755'}:
                raise ValueError('Pinned regular root license unavailable')
            license_data = command([*prefix, 'show', row['base'] + ':' + license_name])
            family = pinned_license_family(license_data)
            (folder / 'base-LICENSE').write_bytes(license_data)
            for key, value in data.items():
                write_json(folder / (key + '.json'), value)
            patch = command([*prefix, 'diff', '--no-ext-diff', '--no-textconv', '--no-renames', '--binary', row['base'], row['head']])
            (folder / 'original.patch').write_bytes(patch)
            receipt = {'recorded_at': now(), 'source_case_id': sid, 'repo': row['repo'], 'role': row['proposed_role'],
                       'implementation_sha256': progress['implementation_sha256'],
                       'base': row['base'], 'head': row['head'], 'git_objects': str(objects),
                       'screen': {'path': results_path, 'sha256': sha256(ROOT / results_path)},
                       'trees': {r: {'path': (folder / (r + '-tree.json')).relative_to(ROOT).as_posix(),
                                     'sha256': sha256(folder / (r + '-tree.json'))} for r in inventories},
                       'original_patch_sha256': sha256(folder / 'original.patch'),
                       'pinned_license': {'name': license_name, 'family': family, 'sha256': sha256(folder / 'base-LICENSE')},
                       'python_tests': sorted(p for p in inventories['head'] if p.endswith('.py') and is_test(p)),
                       'changed_files': data['files'], 'source_executions': 0, 'model_calls': 0,
                       'qualification': 'Pinned Git metadata only. No AST/import/source execution, experiment admission, verdict, label or training approval.'}
            write_json(folder / 'inspection.json', receipt)
            study.check('metadata')
            study.finish(operation, 'finished', result=receipt)
        except Exception as exc:
            study.finish(operation, 'failed', error=str(exc))
            write_json(pointer, {**progress, 'status': 'failed', 'finished_at': now(), 'error': str(exc)})
            write_checkpoint(study)
            raise
        write_json(pointer, {**progress, 'status': 'finished', 'finished_at': now(),
                             'receipt': str(folder / 'inspection.json')})
        write_checkpoint(study)
        return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--results', required=True)
    parser.add_argument('--id', type=int, required=True)
    args = parser.parse_args()
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    receipt = inspect(study, args.results, args.id)
    print({key: receipt[key] for key in ('source_case_id', 'repo', 'role', 'git_objects', 'qualification')})


if __name__ == '__main__':
    main()
