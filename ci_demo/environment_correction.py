"""Exact, evidence-bound single corrections can run while a repository remains held."""
import re
from .common import ROOT, read_json, sha256
from .multicase import safe_relative


def held_profile_allowed(row, hold, records):
    permissions = hold.get('correction_permissions', {})
    permission = permissions.get(row['case_id']) if isinstance(permissions, dict) else None
    if permission is None:
        return False
    required = {'case_sha256', 'parent_case_id', 'parent_case_sha256', 'parent_run_id',
                'parent_manifest_sha256', 'evidence_path', 'evidence_sha256'}
    if not isinstance(permission, dict) or set(permission) != required:
        raise ValueError('Malformed bounded environment-correction permission')
    parent_id, run_id = permission['parent_case_id'], permission['parent_run_id']
    if (not all(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,180}', value)
                for value in (row['case_id'], parent_id))
            or not re.fullmatch(r'reproduce-[0-9TZ]+', run_id)):
        raise ValueError('Unsafe correction lineage identity')
    case_path = ROOT / 'cases' / row['case_id'] / 'case.json'
    parent_path = ROOT / 'cases' / parent_id / 'case.json'
    manifest_path = ROOT / 'runs' / run_id / 'manifest.json'
    evidence = ROOT / safe_relative(permission['evidence_path'])
    if (not evidence.resolve().is_relative_to((ROOT / 'docs/evidence').resolve()) or evidence.is_symlink()
            or any(sha256(path) != permission[key] for path, key in (
                (case_path, 'case_sha256'), (parent_path, 'parent_case_sha256'),
                (manifest_path, 'parent_manifest_sha256'), (evidence, 'evidence_sha256')))):
        raise ValueError('Environment correction lineage/evidence hash changed')
    case, parent, raw = read_json(case_path), read_json(parent_path), read_json(manifest_path)
    sid = row['source_case_id']
    profiles = [r for r in records.values() if r.get('artifacts', {}).get('source_case_id') == sid]
    original = records.get('real-' + parent_id, {})
    if (len(profiles) != 1 or profiles[0] != original or original.get('status') != 'finished'
            or original.get('artifacts', {}).get('run_id') != run_id
            or raw.get('status') != 'environment_error' or not raw.get('finished_at')
            or raw.get('historical_supported') or parent.get('profile_parent_case_id')
            or case.get('profile_parent_case_id') != parent_id
            or not isinstance(case.get('environment_correction'), str) or not case['environment_correction'].strip()
            or case.get('source_case_id') != sid or raw.get('source') != parent
            or case.get('repo_url') != 'https://github.com/' + row['repo']):
        return False
    immutable = ('source_case_id', 'repo_url', 'source_kind', 'dataset', 'dataset_revision',
                 'source_version', 'base', 'head', 'experiment_role', 'repair_patch', 'repair_patch_sha256',
                 'test_patch', 'test_patch_sha256', 'source_record_sha256', 'fail_to_pass', 'pass_to_pass',
                 'test_targets', 'frozen_test_files')
    return all(case.get(key) == parent.get(key) for key in immutable)
