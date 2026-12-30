"""Persistent v2 collection guards, reusing the existing reservation/finish protocol."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import math
import os
from pathlib import Path
import shutil
import stat
from copy import deepcopy

from .batch import BudgetStop, batch_lock
from .common import CACHE, ROOT, now, read_json, sha256, write_json
from .experiment import Experiment


def specification(state, spec_path, *, study_run_id=None):
    """Read the original policy plus an explicitly bound, narrow real-only amendment."""
    base = read_json(spec_path)
    if state.get('specification_sha256') != sha256(spec_path):
        raise ValueError('Collection spec changed')
    binding = state.get('collection_amendment')
    if binding is None:
        return base
    from .multicase import safe_relative
    relative = safe_relative(binding['path'])
    path = ROOT / relative
    if (not relative.startswith('data-manifests/') or path.is_symlink()
            or not path.resolve().is_relative_to(ROOT.resolve()) or sha256(path) != binding['sha256']):
        raise ValueError('Collection amendment changed or escaped repository')
    amendment = read_json(path)
    expected = {'real_targets': {'train': 490, 'validation': 105, 'test': 105},
                'maximum_per_repository': {'real_train': 147, 'validation': 42, 'test': 42},
                'execution_seconds': 259200, 'screened_source_identities': 10000,
                'new_source_cases': 2000, 'real_only': True}
    if (amendment.get('schema') != 'real-700-amendment-v1'
            or amendment.get('parent_specification_sha256') != state['specification_sha256']
            or not study_run_id or amendment.get('study_run_id') != study_run_id
            or any(amendment.get(key) != value for key, value in expected.items())
            or state.get('execution_limit_seconds') != expected['execution_seconds']):
        raise ValueError('Collection amendment differs from approved real-700 policy')
    effective = deepcopy(base)
    effective['targets']['real'] = amendment['real_targets']
    effective['targets']['synthetic_train'] = 0
    effective['maximum_per_repository'].update(amendment['maximum_per_repository'])
    effective['limits'].update({key: amendment[key] for key in
                               ('execution_seconds', 'screened_source_identities', 'new_source_cases')})
    effective['limits']['new_generator_requests'] = 0
    return effective


def tree_bytes(path, *, workers=1):
    path = Path(path)
    if not path.exists():
        return 0
    if path.is_symlink():
        raise ValueError('Artifact root must not be a symlink')
    if path.is_file():
        return path.stat().st_size
    total, pending, subtrees = 0, [(path, 0)], []
    while pending:
        directory, depth = pending.pop()
        if workers > 1 and depth == 2:
            subtrees.append(directory)
            continue
        try:
            entries = os.scandir(directory)
        except FileNotFoundError:
            continue
        with entries:
            for entry in entries:
                try:
                    info = entry.stat(follow_symlinks=False)
                except FileNotFoundError:
                    continue
                if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0) & 0x400:
                    continue
                if stat.S_ISDIR(info.st_mode):
                    pending.append((entry.path, depth + 1))
                else:
                    total += info.st_size
    if subtrees:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            total += sum(executor.map(tree_bytes, subtrees))
    return total


def elapsed(state, timestamp):
    intervals = sorted((datetime.fromisoformat(r['reserved_at']),
                        datetime.fromisoformat(r['finished_at']) if r.get('finished_at') else timestamp)
                       for r in state['operations'].values())
    used, end = float(state['preledger_charge_seconds']), None
    for left, right in intervals:
        if right < left:
            raise ValueError('Operation timestamps reversed')
        left = max(left, end) if end else left
        used += max(0, (right-left).total_seconds())
        end = max(end, right) if end else right
    return used


def runtime_storage_path(state, name):
    """Return a pre-created runtime directory on a volume included in the study guard."""
    configured = state.get("runtime_storage_root")
    if configured is None:
        return None
    root = Path(configured)
    if not root.is_absolute() or not any(Path(item["path"]) == root for item in state["artifact_baseline"]):
        raise ValueError("Runtime storage root is outside the study baseline")
    path = root / name
    if not path.is_dir() or path.resolve(strict=True) != path:
        raise ValueError("Runtime storage directory is missing or redirected: " + name)
    return path


class DataStudy(Experiment):
    metadata_lock_wait_seconds = 120

    def __init__(self, run_id):
        self.folder = ROOT/'runs'/run_id
        if not self.folder.resolve().is_relative_to((ROOT/'runs').resolve()):
            raise ValueError('Study path escape')
        self.manifest = self.folder/'manifest.json'
        state = read_json(self.manifest)
        if state.get('kind') != 'dataset_collection_v2':
            raise ValueError('Expected v2 collection study')
        self.lock = CACHE/'experiment-locks'/(run_id+'.lock')
        self.spec_path = ROOT/'data-manifests/dataset-v2.json'

    def specification(self, state=None):
        state = read_json(self.manifest) if state is None else state
        return specification(state, self.spec_path, study_run_id=self.folder.name)

    def adopt_amendment(self, path):
        """Explicit migration, preserving the old spec, ledger and all charged intervals."""
        from .multicase import safe_relative
        relative = safe_relative(path)
        literal = ROOT / relative
        binding = {'path': relative, 'sha256': sha256(literal)}
        with batch_lock(self.folder / 'reproduction-worker.lock'), batch_lock(
                self.lock, wait_seconds=self.metadata_lock_wait_seconds):
            state = read_json(self.manifest)
            if state.get('collection_amendment'):
                if state['collection_amendment'] != binding:
                    raise ValueError('A different amendment is already applied')
                self.specification(state)
                return {'status': 'already_applied', 'binding': binding}
            if any(row['status'] == 'reserved' for row in state['operations'].values()):
                raise ValueError('Reconcile outstanding reservations before amendment')
            before_hash = sha256(self.manifest)
            candidate = deepcopy(state)
            candidate.update(collection_amendment=binding, execution_limit_seconds=259200,
                             request_limits={'generator_7b': 0, 'diagnoser_3b': 0})
            self.specification(candidate)
            history = self.folder / 'policy-history' / ('before-real700-' + before_hash + '.json')
            history.parent.mkdir(exist_ok=True)
            if history.exists() and sha256(history) != before_hash:
                raise ValueError('Policy history collision')
            if not history.exists():
                history.write_bytes(self.manifest.read_bytes())
            candidate.setdefault('budget_policy_events', []).append({
                'recorded_at': now(), 'policy': 'real700_amendment', 'amendment': binding,
                'previous_ledger_sha256': before_hash, 'previous_ledger': history.relative_to(ROOT).as_posix(),
                'previous_execution_limit_seconds': state['execution_limit_seconds'],
                'new_execution_limit_seconds': 259200,
                'qualification': 'No operation interval, preledger charge or storage baseline reset'})
            write_json(self.manifest, candidate)
            return {'status': 'applied', 'binding': binding, 'history': str(history)}

    def reserve(self, operation, stage, *, request_role=None, timeout=0):
        state = read_json(self.manifest)
        if state.get('collection_amendment') and (stage == 'synthetic' or request_role is not None):
            raise ValueError('Amended collection authorizes only real data, no model requests')
        if request_role == 'generator_7b' and (stage != 'synthetic' or timeout > self.specification(state)['limits'].get('model_seconds',180)):
            raise ValueError('Generator stage/timeout differs from protocol')
        return super().reserve(operation,stage,request_role=request_role,timeout=timeout)

    def before_reservation(self, state, stage):
        if stage == 'real_reproduction' and sum(r['stage']==stage for r in state['operations'].values()) >= self.specification(state)['limits']['new_source_cases']:
            raise BudgetStop('New source-case limit reached')

    def check_prepare_step(self, *, timeout=180):
        """Preparation was admitted by reserve(); still check time/free space per command."""
        with batch_lock(self.lock, wait_seconds=self.metadata_lock_wait_seconds):
            state = read_json(self.manifest)
            if not any(row['stage'] == 'real_reproduction' and row['status'] == 'reserved'
                       for row in state['operations'].values()):
                raise ValueError('Preparation requires an admitted real-case operation')
            return self._check(state, 'real_reproduction', timeout, scan_artifacts=False)[1]

    def check_metadata_step(self, operation, *, timeout=30):
        """Read-only Git metadata commands retain time/free-space checks after admission."""
        with batch_lock(self.lock, wait_seconds=self.metadata_lock_wait_seconds):
            state = read_json(self.manifest)
            row = state['operations'].get(operation, {})
            if row.get('stage') != 'metadata' or row.get('status') != 'reserved':
                raise ValueError('Metadata subcommand requires its admitted operation')
            age = (datetime.fromisoformat(now()) - datetime.fromisoformat(row['reserved_at'])).total_seconds()
            if age + timeout > row['timeout_seconds']:
                raise BudgetStop('Metadata operation timeout reached')
            return self._check(state, 'metadata', timeout, scan_artifacts=False)[1]

    def _check(self, state, stage, timeout, *, scan_artifacts=True):
        if isinstance(timeout, bool) or not isinstance(timeout, (float,int)) or not math.isfinite(timeout) or timeout < 0:
            raise ValueError('Invalid timeout')
        if stage not in {'audit','metadata','real_reproduction','synthetic'}:
            raise ValueError('Stage not authorized for collection')
        spec = self.specification(state)
        if state.get('collection_amendment') and stage == 'synthetic':
            raise ValueError('Amended collection authorizes only real data')
        limits = spec['limits']
        if state['execution_limit_seconds'] != limits['execution_seconds'] or state['request_limits'] != {
                'generator_7b':limits['new_generator_requests'],'diagnoser_3b':0}:
            raise ValueError('Study budgets differ from locked spec')
        timestamp = datetime.fromisoformat(now())
        remaining = limits['execution_seconds'] - elapsed(state,timestamp)
        if state['status'] not in {'preflight','running'} or remaining <= timeout:
            raise BudgetStop('Collection time exhausted or study terminal')
        if stage in {'real_reproduction','synthetic'} and (not state['execution_enabled'] or state.get('pending_gates')):
            raise BudgetStop('Collection preflight gates incomplete')
        storage = state.get('artifact_baseline')
        if not storage:
            raise BudgetStop('Artifact storage baseline missing')
        workers = state.get('storage_scan_workers', 1)
        if workers not in (1, 4):
            raise ValueError('Unsupported storage scan worker count')
        growth = 0
        for entry in storage:
            path = Path(entry['path'])
            volume = path.anchor
            if shutil.disk_usage(volume).free < limits['minimum_free_bytes']:
                raise BudgetStop('Artifact/Docker volume free-space gate')
            if scan_artifacts:
                scanned = tree_bytes(path, workers=workers) if workers > 1 else tree_bytes(path)
                growth += max(0,scanned-entry['bytes'])
        if growth >= limits['maximum_artifact_growth_bytes']:
            raise BudgetStop('Artifact growth limit reached')
        return timestamp,remaining


if __name__ == '__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check',action='store_true')
    mode.add_argument('--amendment')
    args=parser.parse_args()
    study=DataStudy(read_json(CACHE/'dataset-v2-active.json')['run_id'])
    if args.amendment:
        print(study.adopt_amendment(args.amendment))
    else:
        print({'run_id':study.folder.name,'audit_remaining_seconds':study.check('audit'),
               'execution_enabled':read_json(study.manifest)['execution_enabled']})
