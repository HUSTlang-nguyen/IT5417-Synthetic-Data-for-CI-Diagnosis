"""Bounded Docker-only evidence packets and assessed V5 export; host code only orchestrates/copies JSON."""
from __future__ import annotations

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import sys
from uuid import uuid4

from .common import ROOT, CACHE, NO_CONSOLE, now, read_json, sha256, write_json


def validate_rows(request):
    rows = request.get('records')
    if not isinstance(rows, list) or not 1 <= len(rows) <= 20:
        raise ValueError('Review job requires 1..20 evidence rows')
    seen = set()
    for row in rows:
        if (not re.fullmatch(r'reproduce-[0-9TZ]+', row['run_id'])
                or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,120}', row['source_case_id'])
                or row['run_id'] in seen or row['role'] not in {'train', 'validation', 'test'}
                or not re.fullmatch('[0-9a-f]{64}', row['manifest_sha256'])):
            raise ValueError('Invalid or duplicate review identity')
        seen.add(row['run_id'])
        if 'assessment' in row:
            assessment = row['assessment']
            if any(assessment.get(key) != 'pending' for key in ('gold', 'human_confirmation', 'training_eligibility')):
                raise ValueError('Technical review cannot approve gold or training')
    return rows


def metadata_file_allowed(relative, source):
    """Mount evidence bytes only; a Python parser is data, never imported."""
    if source.suffix.lower() in {'.json', '.patch', '.txt', '.whl'}:
        return True
    from .django_test_proof import CONTROL_PARSER
    if relative != CONTROL_PARSER['path']:
        return False
    if source.is_symlink() or sha256(source) != CONTROL_PARSER['sha256']:
        raise ValueError('Pinned control parser evidence hash/path mismatch')
    return True


def recorded_artifact_hashes(folder, raw):
    """Bind an assessment, without claiming a verdict; frozen export verifies it."""
    from .multicase import safe_relative
    names = ['manifest.json', 'license-evidence.json']
    for flag, filename in (('git_test_fixture', 'git-test-fixture.json'),
                           ('local_compilation_check', 'compilation-harness.json'),
                           ('local_configuration_check', 'configuration-harness.json')):
        if raw['source'].get(flag):
            names.append(filename)
    for role in ('base', 'head'):
        names.extend(safe_relative(raw[role][key]) for key in ('stdout', 'stderr', 'junit'))
    return {name: sha256(Path(folder) / name) for name in names}


def container_audit():
    import os
    import signal
    from .dataset import real_evidence, check_assessment
    from .input_protocol_v5 import checked_retriever, export_real_bound
    if sys.platform != 'linux' or not Path('/inputs/mapping.json').is_file():
        raise ValueError('Evidence auditing executes only in the isolated Linux job')
    signal.signal(signal.SIGALRM, lambda *_: (_ for _ in ()).throw(TimeoutError('Audit timeout')))
    signal.alarm(580)
    request = read_json('/inputs/request.json')
    rows = validate_rows(request)
    mapping = read_json('/inputs/mapping.json')
    ledger = read_json('/inputs/study.json')
    binding = ledger['input_protocol']
    checked_retriever(binding)
    pool = Path('/existing')
    before = {str(p.relative_to(pool)): sha256(p) for p in pool.glob('*/*.json')}
    out = Path('/out')
    report = {'started_at': now(), 'status': 'running', 'records': {}, 'model_calls': 0,
              'source_executions': 0, 'input_protocol': binding}
    (ROOT / 'runs').mkdir(exist_ok=True)
    try:
        for row in rows:
            rid, sid = row['run_id'], row['source_case_id']
            mounts = mapping[rid]
            raw_folder = Path(mounts['raw_mount'])
            if raw_folder.parent != Path('/raw') or sha256(raw_folder / 'manifest.json') != row['manifest_sha256']:
                raise ValueError('Raw mount/hash mismatch')
            raw = read_json(raw_folder / 'manifest.json')
            if (raw['source']['source_case_id'] != sid or raw['source']['experiment_role'] != row['role']
                    or mounts['original_context'] != raw['environment']['context']):
                raise ValueError('Review identity differs from raw evidence')
            original = mounts['original_context']
            if not re.match(r'^[A-Za-z]:[\\/]', original) or (ROOT / original).parent != ROOT:
                raise ValueError('Unexpected Windows context alias')
            context = Path(mounts['context_mount'])
            if context.parent != Path('/contexts'):
                raise ValueError('Unexpected context mount')
            if not (ROOT / 'runs' / rid).exists():
                os.symlink(raw_folder, ROOT / 'runs' / rid, target_is_directory=True)
            alias = ROOT / original
            if not alias.exists():
                os.symlink(context, alias, target_is_directory=True)
            if 'django_upstream_test_apps' in raw['source']:
                from .django_test_proof import verify_sources
                for role in ('base', 'head'):
                    verify_sources(raw['source'], context / role)
            operation = ledger['operations']['real-' + raw['source']['case_id']]
            if operation['status'] != 'finished' or operation['result']['run_id'] != rid:
                raise ValueError('Execution ledger is not terminal for this row')
            if 'assessment' in row:
                # export_real_bound below runs the complete, unchanged
                # real_evidence verifier. Avoid a second full inventory scan.
                evidence = recorded_artifact_hashes(raw_folder, raw)
            else:
                raw, evidence = real_evidence(rid)
            case = raw['source']
            packet = {'run_id': rid, 'source_case_id': sid, 'role': row['role'], 'evidence_hashes': evidence,
                      'qualification': raw.get('qualification'), 'proposed_label': None,
                      'gold': 'pending', 'human_confirmation': 'pending', 'training_eligibility': 'pending',
                      'repair_patch': (ROOT / case['repair_patch']).read_text(encoding='utf-8'),
                      'logs': {role: (raw_folder / raw[role]['stdout']).read_text(encoding='utf-8')[-24000:]
                               for role in ('base', 'head')}}
            hunks = re.findall(r'^@@ -(\d+)(?:,\d+)? \+(\d+)', packet['repair_patch'], re.MULTILINE)[:4]
            packet['code_excerpts'] = {}
            for role, offset in (('base', 0), ('head', 1)):
                file = context / role / case['allowed_file']
                lines = file.read_text(encoding='utf-8').splitlines()
                packet['code_excerpts'][role] = [
                    {'file': case['allowed_file'], 'start_line': max(1, int(h[offset]) - 14),
                     'text': '\n'.join(lines[max(0, int(h[offset]) - 15):int(h[offset]) + 20])}
                    for h in hunks]
            write_json(out / 'packets' / (sid + '.json'), packet)
            result = {'run_id': rid, 'role': row['role'], 'status': 'review_ready',
                      'packet_sha256': sha256(out / 'packets' / (sid + '.json'))}
            if 'assessment' in row:
                if (pool / sid).exists():
                    raise ValueError('Refuse to overwrite an existing V5 prototype')
                assessment = {**row['assessment'], 'run_id': rid, 'evidence_hashes': evidence}
                check_assessment(assessment, raw)
                assessment_path = out / 'assessments' / (sid + '.json')
                write_json(assessment_path, assessment)
                destination = out / 'records' / sid
                meta = export_real_bound(rid, assessment_path, destination, binding)
                if (meta['sample_id'] != sid or meta['role'] != row['role'] or meta['human_gold'] != 'pending'
                        or meta['evidence_hashes'] != evidence
                        or set(read_json(destination / 'input.json')) != {'execution_log', 'code'}):
                    raise ValueError('Export differs from input/approval contract')
                for part in ('input', 'reference', 'assessment'):
                    if sha256(destination / (part + '.json')) != meta[part + '_sha256']:
                        raise ValueError('Export artifact hash mismatch')
                result.update(status='staged_verified', files={part: sha256(destination / (part + '.json'))
                              for part in ('manifest', 'input', 'reference', 'assessment')})
            if sha256(raw_folder / 'manifest.json') != row['manifest_sha256']:
                raise ValueError('Raw manifest changed during audit')
            report['records'][sid] = result
            write_json(out / 'audit-results.json', report)
        if before != {str(p.relative_to(pool)): sha256(p) for p in pool.glob('*/*.json')}:
            raise ValueError('Existing prototype pool changed during audit')
        report.update(status='verified', finished_at=now(), existing_pool_unchanged=True)
        write_json(out / 'audit-results.json', report)
    except Exception as exc:
        report.update(status='failed', error=repr(exc), finished_at=now())
        write_json(out / 'audit-results.json', report)
        raise
    finally:
        signal.alarm(0)


def launch(request_path, image):
    from .batch import batch_lock
    from .data_study import DataStudy
    from .collection_worker import Collection
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    if Collection(study).status()['worker_live']:
        raise RuntimeError('Wait for the source worker boundary before a Docker review job')
    with batch_lock(study.folder / 'reproduction-worker.lock'):
        return _launch(request_path, image)


def _launch(request_path, image):
    """Control-plane metadata only; all source/log inspection/export occurs in Docker."""
    from .data_study import DataStudy, runtime_storage_path
    from .batch import batch_lock
    from .multicase import safe_relative
    request_path = ROOT / safe_relative(request_path)
    if not request_path.resolve().is_relative_to((ROOT / 'docs/evidence').resolve()):
        raise ValueError('Review request must be under docs/evidence')
    request = read_json(request_path)
    rows = validate_rows(request)
    if not re.fullmatch('sha256:[0-9a-f]{64}', image):
        raise ValueError('Audit image must be an immutable local image ID')
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    operation = 'review-' + uuid4().hex
    stage = runtime_storage_path(read_json(study.manifest), 'audit-staging') / operation
    stage.mkdir()
    control = study.folder / 'collection' / operation
    control.mkdir()
    shutil.copyfile(request_path, control / 'request.json')
    mapping, mounts = {}, []
    metadata_mounts = set()

    def add_metadata(value):
        if isinstance(value, dict):
            for item in value.values():
                add_metadata(item)
        elif isinstance(value, list):
            for item in value:
                add_metadata(item)
        elif isinstance(value, str) and value.startswith('.cache/'):
            relative = safe_relative(value)
            source = ROOT / relative
            if (not source.resolve().is_relative_to(CACHE.resolve()) or not source.is_file()
                    or not metadata_file_allowed(relative, source)
                    or relative in metadata_mounts):
                return
            metadata_mounts.add(relative)
            if not source.is_relative_to(CACHE / 'dataset-v2-source/cases'):
                mounts.append((source, '/workspace/' + relative, True))
            if source.suffix == '.json':
                add_metadata(read_json(source))
    for index, row in enumerate(rows):
        folder = ROOT / 'runs' / row['run_id']
        if sha256(folder / 'manifest.json') != row['manifest_sha256']:
            raise ValueError('Raw manifest differs from review request')
        raw = read_json(folder / 'manifest.json')
        add_metadata(raw['source'])
        context = Path(raw['environment']['context'])
        if not context.is_absolute() or not context.is_dir():
            raise ValueError('Raw context is unavailable')
        mapping[row['run_id']] = {'raw_mount': '/raw/' + str(index), 'context_mount': '/contexts/' + str(index),
                                   'original_context': str(context)}
        mounts.extend([(folder, '/raw/' + str(index), True), (context, '/contexts/' + str(index), True)])
    write_json(control / 'mapping.json', mapping)
    mounts.extend([(ROOT / 'ci_demo', '/workspace/ci_demo', True),
                   (ROOT / 'data-manifests', '/workspace/data-manifests', True),
                   (CACHE / 'dataset-v2-source/cases', '/workspace/.cache/dataset-v2-source/cases', True),
                   (CACHE / 'dataset-v2/implementation-snapshots', '/workspace/.cache/dataset-v2/implementation-snapshots', True),
                   (CACHE / 'dataset-v2/records-retrieval-v5', '/existing', True),
                   (control / 'request.json', '/inputs/request.json', True),
                   (control / 'mapping.json', '/inputs/mapping.json', True),
                   (study.manifest, '/inputs/study.json', True), (stage, '/out', False)])
    study.reserve(operation, 'audit', timeout=600)
    name = 'it5417-' + operation
    args = ['docker', 'run', '--rm', '--name', name, '--network', 'none', '--read-only', '--user', '65534:65534',
            '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--memory', '1g', '--cpus', '1',
            '--pids-limit', '128', '--tmpfs', '/workspace:rw,noexec,nosuid,size=256m,mode=1777',
            '--tmpfs', '/tmp:rw,noexec,nosuid,size=64m', '--workdir', '/workspace', '--env', 'PYTHONDONTWRITEBYTECODE=1']
    for source, target, readonly in mounts:
        args += ['--mount', 'type=bind,source=' + str(source) + ',target=' + target + (',readonly' if readonly else '')]
    args += ['--entrypoint', 'python', image, '-B', '-m', 'ci_demo.review_job', '--container']
    write_json(control / 'launch.json', {'operation': operation, 'output': str(stage), 'command': args,
                                       'request_sha256': sha256(control / 'request.json')})
    try:
        with (control / 'container.log').open('wb') as log:
            result = subprocess.run(args, stdout=log, stderr=subprocess.STDOUT, timeout=620, creationflags=NO_CONSOLE)
        if result.returncode:
            raise ValueError('Isolated review failed; inspect ' + str(control / 'container.log'))
        report = read_json(stage / 'audit-results.json')
        if report['status'] != 'verified' or not report.get('existing_pool_unchanged'):
            raise ValueError('Isolated audit did not finish')
        published = []
        with batch_lock(study.folder / 'collection' / 'v5-publication.lock'):
            for sid, row in report['records'].items():
                if row['status'] != 'staged_verified':
                    continue
                if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,120}', sid):
                    raise ValueError('Unsafe publication identity')
                source, destination = stage / 'records' / sid, CACHE / 'dataset-v2/records-retrieval-v5' / sid
                if destination.exists():
                    raise ValueError('Publication destination already exists')
                staged = control / 'publication' / sid
                staged.mkdir(parents=True)
                for part in ('manifest', 'input', 'reference', 'assessment'):
                    file = source / (part + '.json')
                    if sha256(file) != row['files'][part]:
                        raise ValueError('Staged hash mismatch')
                    shutil.copyfile(file, staged / file.name)
                    if sha256(staged / file.name) != row['files'][part]:
                        raise ValueError('Cross-volume copy changed artifact')
                meta = read_json(staged / 'manifest.json')
                if meta['sample_id'] != sid or meta['human_gold'] != 'pending':
                    raise ValueError('Publication identity/approval mismatch')
                staged.rename(destination)
                published.append(sid)
        receipt = {'recorded_at': now(), 'operation': operation, 'published': published,
                   'report': str(stage / 'audit-results.json'), 'sha256': sha256(stage / 'audit-results.json')}
        write_json(control / 'publication.json', receipt)
        study.finish(operation, 'finished', result=receipt)
    except Exception as exc:
        subprocess.run(['docker', 'rm', '-f', name], capture_output=True, timeout=30, creationflags=NO_CONSOLE)
        study.finish(operation, 'failed', error=str(exc))
        raise
    # A snapshot failure must not overwrite the already committed audit outcome.
    from .collection_checkpoint import write_checkpoint
    write_checkpoint(study)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--container', action='store_true')
    parser.add_argument('--request')
    parser.add_argument('--image')
    args = parser.parse_args()
    if args.container:
        container_audit()
    elif args.request and args.image:
        print(launch(args.request, args.image))
    else:
        parser.error('Use --request and --image; --container is internal')


if __name__ == '__main__':
    main()
