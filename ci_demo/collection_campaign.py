"""Independent controller for hash-pinned, prepared collection plans; never labels data."""
from __future__ import annotations

import argparse
from datetime import datetime
import os
import re
from pathlib import Path
import subprocess
import sys
import time
from uuid import uuid4

from .batch import batch_lock, BudgetStop
from .collection_worker import Collection, implementation_hashes, optional_json
from .common import ROOT, CACHE, now, read_json, sha256, write_json
from .data_study import DataStudy


class Campaign:
    def __init__(self, study):
        self.study = study
        self.collection = Collection(study)
        self.root = self.collection.root
        self.active = self.root / 'campaign-active.json'
        self.control = self.root / 'campaign-control.lock'
        self.owner = self.root / 'campaign-owner.lock'

    def live(self):
        try:
            with batch_lock(self.owner):
                return False
        except RuntimeError:
            return True

    def stop_path(self, attempt):
        return self.root / (attempt['id'] + '-campaign-stop.json')

    def progress_path(self, attempt):
        return self.root / (attempt['id'] + '-campaign-progress.json')

    def validate(self, path):
        path = (ROOT / path).resolve()
        if not path.is_relative_to((ROOT / 'data-manifests').resolve()) or path.suffix != '.json':
            raise ValueError('Campaign must be a manifest under data-manifests')
        value = read_json(path)
        if (value.get('schema') != 'collection-campaign-v1' or value.get('study_run_id') != self.study.folder.name
                or not isinstance(value.get('batch_size'), int)
                or value.get('batch_size') not in range(1, 41) or isinstance(value.get('batch_size'), bool)
                or not isinstance(value.get('plans'), list)
                or not (value['plans'] or value.get('intakes'))):
            raise ValueError('Invalid bounded campaign definition')
        if (type(value.get('defer_intakes', False)) is not bool
                or (value.get('defer_intakes') and (not value['plans'] or not value.get('intakes')))):
            raise ValueError('Deferred intakes require prepared plans followed by pinned intakes')
        seen = set()
        if value.get('audit_image') and not re.fullmatch('sha256:[0-9a-f]{64}', value['audit_image']):
            raise ValueError('Review packet image must be an immutable local ID')
        for binding in value['plans']:
            plan_path = (ROOT / binding['path']).resolve()
            if (not plan_path.is_relative_to((ROOT / 'data-manifests').resolve())
                    or plan_path.suffix != '.json' or sha256(plan_path) != binding['sha256']
                    or binding['path'] in seen):
                raise ValueError('Campaign plan changed, escaped or duplicated')
            seen.add(binding['path'])
        names = set()
        for intake in value.get('intakes', []):
            source = (ROOT / intake['path']).resolve()
            if (not source.is_relative_to((ROOT / 'data-manifests').resolve())
                    or source.suffix != '.json' or sha256(source) != intake['sha256']
                    or intake.get('recipe') not in {'compilation', 'setuptools-metadata', 'hatchling-metadata', 'loki-import', 'swe-reference', 'django-reference'}
                    or not re.fullmatch('[a-z0-9][a-z0-9-]{0,40}', intake.get('name', ''))
                    or intake['name'] in names or type(intake.get('limit')) is not int
                    or not 1 <= intake['limit'] <= (40 if intake.get('recipe') == 'swe-reference' else 8)):
                raise ValueError('Invalid or changed bounded intake')
            prerequisites = intake.get('requires_strict_profiles', [])
            if (not isinstance(prerequisites, list) or len(prerequisites) > 8
                    or any(not isinstance(identity, str) or not re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,120}', identity)
                           for identity in prerequisites)
                    or len(set(prerequisites)) != len(prerequisites)):
                raise ValueError('Intake prerequisites must be bounded exact profile identities')
            names.add(intake['name'])
        return path, value

    def prepare_intake(self, intake):
        # A deferred intake may wait a long time: recheck its hash at execution,
        # not only when the controller originally validated the campaign.
        if sha256(ROOT / intake['path']) != intake['sha256']:
            raise ValueError('Intake metadata changed before execution')
        operations = read_json(self.study.manifest)['operations']
        missing = []
        for identity in intake.get('requires_strict_profiles', []):
            row = operations.get('real-' + identity, {})
            result = row.get('result') or {}
            if (row.get('stage') != 'real_reproduction' or row.get('status') != 'finished'
                    or row.get('artifacts', {}).get('case_id') != identity
                    or result.get('historical_supported') is not True or result.get('head_passed') is not True):
                missing.append(identity)
        if missing:
            return {'deferred': True, 'unmet_strict_profiles': missing}
        if intake['recipe'] in {'compilation', 'setuptools-metadata', 'hatchling-metadata', 'loki-import'}:
            from .compilation_intake import prepare
        elif intake['recipe'] == 'django-reference':
            from .django_intake import prepare
        else:
            from .swe_intake import prepare
        options = {'intake_recipe': intake['recipe']} if intake['recipe'] in {'setuptools-metadata', 'hatchling-metadata', 'loki-import'} else {}
        return prepare(self.study, intake['path'], intake['name'], intake['limit'], **options)

    def status(self):
        attempt = optional_json(self.active)
        progress = optional_json(self.progress_path(attempt)) if attempt else {}
        live = self.live()
        if attempt and not live and progress.get('status') in {'starting', 'running'}:
            age = (datetime.fromisoformat(now()) - datetime.fromisoformat(attempt['started_at'])).total_seconds()
            if age >= 30:
                progress = {**progress, 'status': 'interrupted'}
        return {'controller_live': live, 'campaign': attempt, 'progress': progress,
                'collection': self.collection.status()}

    def update_infrastructure_holds(self, job):
        """Distinct source IDs, not retries, trigger a persistent repository hold."""
        state = read_json(self.study.manifest)
        groups = {}
        for name, row in state['operations'].items():
            signature = (row.get('result') or {}).get('infrastructure_failure')
            if not signature or datetime.fromisoformat(row['reserved_at']) < datetime.fromisoformat(job['created_at']):
                continue
            sid = row.get('artifacts', {}).get('source_case_id')
            if sid:
                key = (signature['repo'], signature['error'])
                groups.setdefault(key, {})[sid] = name
        path = self.root / 'infrastructure-holds.json'
        holds = optional_json(path).get('repos', {})
        for (repo, error), sources in groups.items():
            if len(sources) >= 2:
                holds.setdefault(repo, {'error': error, 'source_operations': sources, 'recorded_at': now(),
                                        'status': 'held_pending_environment_diagnosis'})
        if holds:
            write_json(path, {'repos': holds, 'updated_at': now()})
        return holds

    def prepare_review_packets(self, campaign, worker):
        """Queue only strict new evidence; this never supplies a proposed label."""
        if not campaign.get('audit_image') or not worker.get('summary'):
            return None
        from .review_job import launch
        child = read_json(self.collection.active)
        profiles = set(child['job']['profiles'])
        ledger = read_json(self.study.manifest)
        rows = []
        for record in ledger['operations'].values():
            artifacts, result = record.get('artifacts', {}), record.get('result') or {}
            if artifacts.get('case_id') in profiles and result.get('historical_supported'):
                raw_path = ROOT / 'runs' / result['run_id'] / 'manifest.json'
                raw = read_json(raw_path)
                rows.append({'source_case_id': raw['source']['source_case_id'], 'run_id': result['run_id'],
                             'role': raw['source']['experiment_role'], 'manifest_sha256': sha256(raw_path)})
        receipts = []
        for offset in range(0, len(rows), 20):
            request = ROOT / 'docs/evidence' / ('dataset-v2-packet-request-' + child['id'] + '-' + str(offset) + '.json')
            value = {'records': rows[offset:offset + 20], 'qualification': 'Evidence packets only; unreviewed, no automatic labels'}
            if request.exists() and read_json(request) != value:
                raise ValueError('Review packet request changed')
            if not request.exists():
                write_json(request, value)
            receipts.append(launch(request.relative_to(ROOT).as_posix(), campaign['audit_image']))
        return receipts

    def start(self, manifest=None):
        with batch_lock(self.control, wait_seconds=5):
            previous = optional_json(self.active)
            if self.live():
                raise RuntimeError('A campaign controller already owns this study')
            if previous:
                age = (datetime.fromisoformat(now()) - datetime.fromisoformat(previous['started_at'])).total_seconds()
                progress = optional_json(self.progress_path(previous))
                if progress.get('status') == 'starting' and age < 30:
                    raise RuntimeError('Campaign controller is starting')
            if manifest is None:
                if not previous:
                    raise ValueError('No campaign to resume')
                job = previous['job']
                self.validate(job['manifest'])
                if sha256(ROOT / job['manifest']) != job['sha256'] or implementation_hashes() != job['implementation']:
                    raise ValueError('Frozen campaign or implementation changed')
            else:
                if self.collection.status()['worker_live']:
                    raise RuntimeError('Collector already active; do not replace its job')
                path, value = self.validate(manifest)
                self.collection.preflight()
                job = {'manifest': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path),
                           'implementation': implementation_hashes(), 'created_at': now()}
            attempt = {'id': uuid4().hex, 'job': job, 'started_at': now()}
            write_json(self.active, attempt)
            write_json(self.progress_path(attempt), {'status': 'starting', 'updated_at': now(), 'completed_batches': []})
            log = self.root / (attempt['id'] + '-campaign.log')
            args = [sys.executable, '-u', '-m', 'ci_demo.collection_campaign', 'worker', '--attempt', attempt['id']]
            options = {'creationflags': subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP} if os.name == 'nt' else {'start_new_session': True}
            try:
                with log.open('xb') as output:
                    child = subprocess.Popen(args, cwd=ROOT, stdin=subprocess.DEVNULL,
                                             stdout=output, stderr=subprocess.STDOUT, **options)
            except OSError as exc:
                write_json(self.progress_path(attempt), {'status': 'failed', 'error': str(exc), 'updated_at': now()})
                raise
            return {'status': 'starting', 'pid': child.pid, 'attempt': attempt['id'], 'log': str(log)}

    def stop(self):
        with batch_lock(self.control, wait_seconds=5):
            attempt = optional_json(self.active)
            if attempt:
                write_json(self.stop_path(attempt), {'requested_at': now()})
                self.collection.stop()
            return {'status': 'stop_requested' if attempt else 'idle'}

    def run(self, identity):
        with batch_lock(self.owner):
            attempt = read_json(self.active)
            if attempt['id'] != identity:
                raise ValueError('Campaign attempt replaced')
            job = attempt['job']
            if sha256(ROOT / job['manifest']) != job['sha256'] or implementation_hashes() != job['implementation']:
                raise ValueError('Frozen campaign implementation changed')
            _, campaign = self.validate(job['manifest'])
            path = self.progress_path(attempt)
            progress = optional_json(path)
            if progress.get('status') != 'starting':
                raise ValueError('Campaign attempt already started')
            progress.update(status='running', pid=os.getpid())

            def save(**values):
                progress.update(values, updated_at=now())
                write_json(path, progress)
                if isinstance(self.study, DataStudy):
                    from .collection_checkpoint import write_checkpoint
                    try:
                        write_checkpoint(self.study)
                    except RuntimeError as exc:
                        # A child can legitimately hold the ledger during admission.
                        # Its already-launched work must remain supervised; the last
                        # complete snapshot is retained and the next save retries it.
                        if str(exc) != 'Checkpoint deferred because ledger is busy; previous snapshot retained':
                            raise
                        progress['checkpoint_deferred'] = True
                        write_json(path, progress)
                    else:
                        if progress.pop('checkpoint_deferred', False):
                            write_json(path, progress)

            try:
                plans = list(campaign['plans'])
                for intake in campaign.get('intakes', []):
                    if campaign.get('defer_intakes'):
                        plans.append({'_deferred_intake': intake})
                        continue
                    if self.stop_path(attempt).exists():
                        save(status='stopped')
                        return
                    save(stage='preparing_intake', intake=intake['name'])
                    prepared = self.prepare_intake(intake)
                    if prepared.get('deferred'):
                        save(stage='intake_deferred', intake=intake['name'], prerequisite_result=prepared)
                    if prepared.get('plan'):
                        plans.append({'path': prepared['plan'], 'sha256': prepared['plan_sha256']})
                for binding in plans:
                    if '_deferred_intake' in binding:
                        if self.stop_path(attempt).exists():
                            save(status='stopped')
                            return
                        intake = binding['_deferred_intake']
                        save(stage='preparing_deferred_intake', intake=intake['name'])
                        prepared = self.prepare_intake(intake)
                        if prepared.get('deferred'):
                            save(stage='intake_deferred', intake=intake['name'], prerequisite_result=prepared)
                        if prepared.get('plan'):
                            plans.append({'path': prepared['plan'], 'sha256': prepared['plan_sha256']})
                        continue
                    if sha256(ROOT / binding['path']) != binding['sha256']:
                        raise ValueError('Prepared plan changed before campaign admission')
                    while not self.stop_path(attempt).exists():
                        if 'created_at' in job:
                            self.update_infrastructure_holds(job)
                        if implementation_hashes() != job['implementation']:
                            raise ValueError('Campaign implementation changed before admission')
                        state = self.collection.status()
                        if state['worker_live']:
                            if state['plan'] != binding['path']:
                                raise RuntimeError('An unrelated collector is live; campaign will not adopt it')
                            save(stage='following_existing_worker', worker=state['progress'])
                        else:
                            result = self.collection.launch(binding['path'], campaign['batch_size'], 1)
                            if result['status'] == 'completed':
                                break
                            save(stage='batch_launched', launch=result, plan=binding['path'])
                        while True:
                            if self.stop_path(attempt).exists():
                                self.collection.stop()
                            current = self.collection.status()
                            if not current['worker_live']:
                                break
                            time.sleep(5)
                        outcome = current['progress']
                        if 'created_at' in job:
                            self.update_infrastructure_holds(job)
                        if outcome.get('status') != 'completed':
                            if (outcome.get('status') == 'blocked'
                                    and 'Repeated infrastructure failure' in outcome.get('error', '')
                                    and not self.stop_path(attempt).exists()):
                                save(stage='repository_group_held', worker=outcome)
                                continue
                            save(status='stopped' if self.stop_path(attempt).exists() else 'blocked',
                                 stage='batch_terminal', worker=outcome)
                            return
                        # The lightweight summary, not raw source logs, drives handoff.
                        receipt = outcome.get('summary')
                        if receipt:
                            progress.setdefault('completed_batches', []).append(
                                {'path': receipt, 'sha256': sha256(receipt)})
                        self.collection.refresh_reviews()
                        packet_receipts = self.prepare_review_packets(campaign, outcome)
                        if packet_receipts:
                            progress.setdefault('review_packet_jobs', []).extend(packet_receipts)
                        save(stage='batch_completed', worker=outcome)
                    if self.stop_path(attempt).exists():
                        save(status='stopped')
                        return
                save(status='queue_completed', stage='awaiting_review_or_more_prepared_sources')
            except (BudgetStop, OSError, RuntimeError, ValueError) as exc:
                save(status='blocked', error=str(exc))
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('start', 'status', 'stop', 'resume', 'worker'))
    parser.add_argument('--campaign')
    parser.add_argument('--attempt')
    args = parser.parse_args()
    if bool(args.attempt) != (args.command == 'worker') or (args.command == 'start') != bool(args.campaign):
        parser.error('Start requires --campaign; --attempt is internal to worker')
    study = DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])
    controller = Campaign(study)
    if args.command == 'worker':
        controller.run(args.attempt)
        return
    result = controller.start(args.campaign) if args.command == 'start' else controller.start() if args.command == 'resume' else controller.stop() if args.command == 'stop' else controller.status()
    import json
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
