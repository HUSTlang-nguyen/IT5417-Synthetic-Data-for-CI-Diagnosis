"""Small collection handoff; pool counts never imply reviewed training eligibility."""
from collections import Counter
from pathlib import Path

from .common import ROOT, CACHE, now, read_json, sha256, write_json


def pool_summary(pool, policy):
    roles = ('train', 'validation', 'test')
    targets = policy['targets']['real']
    counts = Counter({role: 0 for role in roles})
    classes = {role: Counter() for role in roles}
    repos = {role: Counter() for role in roles}
    runs, errors = {}, []
    for path in sorted(Path(pool).glob('*/manifest.json')):
        try:
            meta = read_json(path)
            role = meta['role']
            if role not in counts:
                raise ValueError('Unknown prototype role')
            counts[role] += 1
            repos[role][meta['repo']] += 1
            runs[meta['run_id']] = meta['sample_id']
            reference = read_json(path.parent / 'reference.json')
            classes[role][reference['cause_type']] += 1
        except (OSError, ValueError, KeyError) as exc:
            errors.append({'path': str(path), 'error': str(exc)})
    caps = policy['maximum_per_repository']
    bounds = {role: sum(min(n, caps['real_train' if role == 'train' else role])
                       for n in repos[role].values()) for role in roles}
    result = {'prototypes': sum(counts.values()), 'by_role': dict(counts),
              'by_role_class': {role: dict(classes[role]) for role in roles},
              'repos_per_role': {role: len(repos[role]) for role in roles},
              'largest_repo_by_role': {role: repos[role].most_common(1) for role in roles},
              'repo_cap_upper_bound': bounds,
              'minimum_missing_before_further_curation': {role: max(0, targets[role] - bounds[role]) for role in roles},
              'class_shortfalls': {role: {label: max(0, policy['minimum_real_per_class'][role] - classes[role][label])
                                         for label in policy['labels']} for role in roles},
              'artifact_errors': errors, 'training_eligibility': 'pending', 'gold': 'pending',
              'qualification': 'Counts of exported prototypes and proposed silver labels; before final deduplication/selection'}
    return result, runs


def sync_live_status(path):
    """Mirror the compact handoff without rewriting historical counters/approvals."""
    from .batch import batch_lock
    path = Path(path)
    status_path = ROOT / 'data-manifests/dataset-v2-status.json'
    if (path.resolve() != (ROOT / 'data-manifests/dataset-v2-checkpoint.json').resolve()
            or path.is_symlink()):
        raise ValueError('Use the canonical compact checkpoint')
    if not status_path.is_file():
        return False
    try:
        with batch_lock(CACHE / 'dataset-v2-live-status.lock'):
            # Read after taking ownership so a delayed caller cannot mirror an
            # older in-memory checkpoint over a newer committed handoff.
            value, legacy = read_json(path), read_json(status_path)
            counts = legacy.get('eligibility_screen_count', {})
            if not isinstance(counts, dict) or not isinstance(value.get('screened'), dict):
                raise ValueError('Screening counters must retain their object schema')
            if counts != value['screened']:
                return False  # The metadata writer will commit its next checkpoint.
            binding = {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha256(path)}
            legacy.setdefault('compact_checkpoint', binding['path'])
            legacy['live_collection'] = {**value, 'checkpoint': binding,
                                         'qualification': 'Rolling metadata snapshot; historical fields remain historical. Counts do not approve gold, selection or training.'}
            write_json(status_path, legacy)
    except RuntimeError:
        return False  # Another metadata snapshot writer owns this short update.
    return True


def write_checkpoint(study):
    from .collection_worker import Collection, optional_json
    from .collection_campaign import Campaign
    state = read_json(study.manifest)
    policy = study.specification(state)
    pool, runs = pool_summary(CACHE / 'dataset-v2/records-retrieval-v5', policy)
    collector = Collection(study)
    status = collector.status()
    if status.get('ledger_busy'):
        # The last complete checkpoint remains authoritative at its recorded time.
        # A partial control-plane response must never erase execution counters.
        raise RuntimeError('Checkpoint deferred because ledger is busy; previous snapshot retained')
    campaign = Campaign(study)
    attempt = optional_json(campaign.active)
    progress = optional_json(campaign.progress_path(attempt)) if attempt else {}
    legacy = optional_json(ROOT / 'data-manifests/dataset-v2-status.json')
    if not isinstance(legacy.get('eligibility_screen_count', {}), dict):
        raise ValueError('Screening counters must retain their object schema')
    summary_path = status['progress'].get('summary')
    batch = optional_json(summary_path) if summary_path else {}
    value = {'updated_at': now(), 'study_run_id': study.folder.name,
             'policy': {'amendment': state.get('collection_amendment'), 'targets': policy['targets']['real'],
                        'maximum_per_repository': policy['maximum_per_repository'],
                        'execution_seconds': policy['limits']['execution_seconds'],
                        'screened_source_limit': policy['limits']['screened_source_identities'],
                        'profile_limit': policy['limits']['new_source_cases']},
             'pool': pool, 'final_selected': legacy.get('v2_real_selected', 0),
             'screened': legacy.get('eligibility_screen_count', {}),
             'execution': {key: status.get(key) for key in ('study_terminal_profiles', 'study_strict_profiles',
                 'study_profiles_by_status', 'charged_seconds', 'execution_limit_seconds', 'unsettled_reservations',
                 'volumes', 'blockers')},
             'worker': {'live': status['worker_live'], 'status': status['progress'].get('status'),
                        'stage': status['progress'].get('stage'), 'plan': status['plan'],
                        'case_id': status['progress'].get('case_id'), 'run_id': status['progress'].get('run_id')},
             'controller': {'live': campaign.live(), 'status': progress.get('status', 'idle'),
                            'stage': progress.get('stage'), 'attempt': attempt.get('id')},
             'metadata_job': optional_json(CACHE / 'dataset-v2-active-metadata.json'),
             'latest_batch': {'summary': summary_path,
                              'summary_sha256': sha256(summary_path) if summary_path else None,
                              'attempted': batch.get('attempted'), 'strict': batch.get('strict'),
                              'execution_seconds': batch.get('execution_seconds_union'),
                              'strict_per_execution_hour': batch.get('strict_per_hour'),
                              'v5_at_execution_checkpoint': batch.get('v5_exports_at_checkpoint'),
                              'qualification': 'Execution denominator excludes source preparation, review and chat idle time'},
             'codex_usage_reduction': 'Not quantitatively measured; no token-saving claim',
             'next_action': 'Follow the existing live job; if queue is complete review packets and prepare missing split/class sources. Never replay terminal or unknown profiles.'}
    path = ROOT / 'data-manifests/dataset-v2-checkpoint.json'
    write_json(path, value)
    sync_live_status(path)
    return str(path)


if __name__ == '__main__':
    from .data_study import DataStudy
    print(write_checkpoint(DataStudy(read_json(CACHE / 'dataset-v2-active.json')['run_id'])))
