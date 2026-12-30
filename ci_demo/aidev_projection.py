"""Bounded original-column discovery, separate from detailed eligibility screening.

This trusted metadata reader never imports or executes dataset source code.
Use the existing isolated data-tools Python environment for Arrow/fsspec.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time

from .common import CACHE, ROOT, NO_CONSOLE, now, read_json, sha256, write_json
from .data_study import DataStudy

REVISION = 'b8dc67df93e7c11f6f20c84129db7232eb1ec253'
URL = f'https://huggingface.co/datasets/hao-li/AIDev/resolve/{REVISION}/all_pull_request.parquet'
COLUMNS = ['id', 'number', 'title', 'repo_url', 'html_url', 'merged_at', 'agent']
API_SIGNAL = re.compile(
    r'(?:typeerror|attributeerror|unexpected keyword argument|'
    r'missing.{0,60}positional argument|not callable|unsupported operand type|'
    r'wrong argument type)', re.I)
DEPENDENCY_SIGNAL = re.compile(
    r'(?:modulenotfounderror|importerror|no module named|'
    r'(?:missing|undeclared).{0,45}(?:dependenc|requirement|package)|'
    r'(?:dependenc|requirements).{0,45}(?:missing|omission))', re.I)
SYNTAX_SIGNAL = re.compile(r'(?:syntaxerror|indentationerror|taberror|invalid python syntax|unterminated string)', re.I)
SIGNALS = {'api': API_SIGNAL, 'dependency': DEPENDENCY_SIGNAL, 'syntax': SYNTAX_SIGNAL}
QUALIFICATION = (
    'Original pinned column projection and title hypotheses only; no causal labels, '
    'eligibility reviews, source executions or model calls. Partial reads do not '
    'reverify the full Parquet LFS hash; provenance binds the pinned revision and '
    'the actual saved projection hash. Detailed screening counts separately.')


def group_indices(value):
    if not re.fullmatch(r'\d+(?:,\d+){0,7}', value):
        raise ValueError('Use one to eight explicit row-group indices')
    groups = [int(item) for item in value.split(',')]
    if len(groups) != len(set(groups)) or groups != sorted(groups) or not all(0 <= g <= 38 for g in groups):
        raise ValueError('Row groups must be unique, sorted and in 0..38')
    return groups


def project_rows(rows, group, signal='api'):
    if signal not in SIGNALS:
        raise ValueError('Unknown metadata title signal')
    selected = []
    for offset, row in enumerate(rows):
        if (not isinstance(row.get('title'), str) or not SIGNALS[signal].search(row['title'])
                or not isinstance(row.get('merged_at'), str) or not row['merged_at']):
            continue
        repo = row.get('repo_url', '')
        if (type(row.get('id')) is not int or row['id'] <= 0
                or type(row.get('number')) is not int or row['number'] <= 0
                or not isinstance(repo, str) or '..' in repo
                or not re.fullmatch(r'https://api.github.com/repos/[\w.-]+/[\w.-]+', repo)):
            continue
        source = {key: row[key] for key in COLUMNS}
        selected.append({'row_group': group, 'row_in_group': offset,
                         'signal_not_label': signal + '_title', 'source_projection': source})
    return selected


def verify_reader_parent(study, name, groups, signal='api'):
    """Use OS ownership across Windows venv redirectors, not direct-parent PID."""
    from .batch import batch_lock
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,40}', name):
        raise ValueError('Invalid projection name')
    operation = 'project-' + name
    progress = read_json(CACHE / 'dataset-v2-active-metadata.json')
    row = read_json(study.manifest)['operations'].get(operation, {})
    owner = study.folder / 'collection' / f'{operation}-owner.lock'
    held = False
    if owner.exists():
        try:
            with batch_lock(owner):
                pass
        except RuntimeError:
            held = True
    if (row.get('status') != 'reserved' or row.get('stage') != 'metadata'
            or progress.get('operation') != operation or progress.get('status') != 'running'
            or progress.get('groups_requested') != groups
            or signal not in SIGNALS or progress.get('signal', 'api') != signal or not held):
        raise ValueError('Reader requires its exact reserved metadata owner')


def read_projection(name, groups, signal='api'):
    """SDK work runs in the bounded metadata subprocess, never target code."""
    import aiohttp
    import fsspec
    import pyarrow.parquet as pq
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,40}', name) or signal not in SIGNALS:
        raise ValueError('Invalid projection name')
    groups = group_indices(','.join(str(g) for g in groups))
    checkpoint = CACHE / f'dataset-v2-aidev-{signal}-title-index-{name}-checkpoint.json'
    output = CACHE / f'dataset-v2-aidev-{signal}-title-index-{name}.json'
    if output.exists() or checkpoint.exists():
        raise ValueError('Never overwrite partial or completed projection evidence')
    summaries, records = [], []
    with fsspec.open(URL, block_size=1048576, mode='rb',
                     client_kwargs={'timeout': aiohttp.ClientTimeout(total=180)}) as stream:
        parquet = pq.ParquetFile(stream)
        if max(groups) >= parquet.num_row_groups or not set(COLUMNS) <= set(parquet.schema.names):
            raise ValueError('Pinned source column/row-group schema differs')
        for group in groups:
            rows = parquet.read_row_group(group, columns=COLUMNS, use_threads=False).to_pylist()
            matched = project_rows(rows, group, signal)
            records.extend(matched)
            if len(records) > 20000:
                raise ValueError('Bounded discovery result cap reached')
            summaries.append({'row_group': group, 'rows_read': len(rows), 'matches': len(matched)})
            write_json(checkpoint, {'recorded_at': now(), 'dataset_revision': REVISION,
                                   'groups': summaries, 'records': records, 'signal': signal,
                                   'qualification': QUALIFICATION})
            print({'row_group': group, 'rows_read': len(rows), 'matches': len(matched)}, flush=True)
    write_json(output, {'created_at': now(), 'dataset_revision': REVISION, 'url': URL,
                        'projection': COLUMNS, 'groups': summaries, 'records': records, 'signal': signal,
                        'qualification': QUALIFICATION})


def discover(study, name, groups, signal='api'):
    from .batch import batch_lock
    from .collection_worker import Collection
    from .collection_checkpoint import write_checkpoint
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,40}', name) or signal not in SIGNALS:
        raise ValueError('Fresh bounded metadata name required')
    groups = group_indices(','.join(str(g) for g in groups))
    operation = 'project-' + name
    output = CACHE / f'dataset-v2-aidev-{signal}-title-index-{name}.json'
    checkpoint = CACHE / f'dataset-v2-aidev-{signal}-title-index-{name}-checkpoint.json'
    receipt = ROOT / 'data-manifests' / f'dataset-v2-{name}-projection.json'
    pointer = CACHE / 'dataset-v2-active-metadata.json'
    stdout = CACHE / f'dataset-v2-aidev-{signal}-title-index-{name}.stdout.txt'
    stderr = CACHE / f'dataset-v2-aidev-{signal}-title-index-{name}.stderr.txt'
    state = read_json(study.manifest)
    if operation in state['operations'] or any(p.exists() for p in (output, checkpoint, receipt, stdout, stderr)):
        raise ValueError('Projection already attempted; inspect its checkpoint, never replay implicitly')
    if Collection(study).status()['worker_live'] or any(
            row['status'] == 'reserved' and row['stage'] in {'audit', 'metadata', 'real_reproduction'}
            for row in state['operations'].values()):
        raise ValueError('Wait for the current guarded job; do not overlap metadata/source/audit stages')
    # Metadata SDKs live outside the model environment. The subprocess enforces
    # a total deadline even if Arrow needs multiple individually bounded reads.
    started = time.monotonic()
    study.reserve(operation, 'metadata', timeout=600)
    progress = {'operation': operation, 'status': 'running', 'pid': __import__('os').getpid(),
                'recorded_at': now(), 'groups_requested': groups, 'signal': signal, 'checkpoint': str(checkpoint),
                'kind': 'aidev_title_projection', 'requested_unit': 'row_groups',
                'requested': len(groups), 'progress': str(checkpoint), 'output': str(output),
                'qualification': QUALIFICATION}
    write_json(pointer, progress)
    try:
        write_checkpoint(study)
        remaining = 570 - (time.monotonic() - started)
        if remaining <= 0:
            raise TimeoutError('Metadata reservation exhausted the bounded stage')
        owner = study.folder / 'collection' / f'{operation}-owner.lock'
        with batch_lock(owner), stdout.open('xb') as out, stderr.open('xb') as err:
            result = subprocess.run([sys.executable, '-u', '-m', 'ci_demo.aidev_projection',
                                     '--name', name, '--groups', ','.join(map(str, groups)),
                                     '--signal', signal, '--reader'],
                                    cwd=ROOT, stdout=out, stderr=err, timeout=remaining,
                                    creationflags=NO_CONSOLE)
        if result.returncode:
            raise RuntimeError('Projection reader failed; inspect its preserved stderr/checkpoint')
        index = read_json(output)
        if index.get('signal', 'api') != signal:
            raise ValueError('Reader output signal differs from its reserved owner')
        summaries, records = index['groups'], index['records']
        value = {'recorded_at': now(), 'operation': operation, 'dataset_revision': REVISION, 'signal': signal,
                 'groups': summaries, 'candidate_rows': len(records),
                 'unique_candidate_ids': len({r['source_projection']['id'] for r in records}),
                 'raw_index': output.relative_to(ROOT).as_posix(), 'raw_index_sha256': sha256(output),
                 'new_case_eligibility_reviews': 0, 'source_executions': 0, 'model_calls': 0,
                 'seconds': time.monotonic() - started, 'qualification': QUALIFICATION}
        write_json(receipt, value)
        study.check('metadata')
    except Exception as exc:
        study.finish(operation, 'failed', error=repr(exc))
        write_json(pointer, {**progress, 'status': 'failed', 'finished_at': now(),
                             'error_type': type(exc).__name__})
        write_checkpoint(study)
        raise
    study.finish(operation, 'finished', result={'path': receipt.relative_to(ROOT).as_posix(),
                                               'sha256': sha256(receipt), 'candidate_rows': len(records),
                                               'new_eligibility_reviews': 0})
    # A snapshot error cannot turn a committed metadata outcome into a failure.
    write_json(pointer, {**progress, 'status': 'finished', 'finished_at': now(), 'receipt': str(receipt)})
    write_checkpoint(study)
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--name', required=True)
    parser.add_argument('--groups', required=True, type=group_indices)
    parser.add_argument('--signal', choices=tuple(SIGNALS), default='api')
    parser.add_argument('--reader', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    if args.reader:
        from .batch import batch_lock
        verify_reader_parent(study, args.name, args.groups, args.signal)
        with batch_lock(study.folder / 'collection' / f'project-{args.name}-reader.lock'):
            read_projection(args.name, args.groups, args.signal)
        return
    print(discover(study, args.name, args.groups, args.signal))


if __name__ == '__main__':
    main()
