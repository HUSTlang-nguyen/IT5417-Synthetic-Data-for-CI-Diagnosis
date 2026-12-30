"""Explicit original PR comparison anchors for never-admitted AIDev sources."""
from pathlib import Path
import re

from .common import ROOT, read_json, sha256
from .upstream_tests import cached_file

POLICY = 'aidev_original_pr_merge_base_v1'
MISMATCH_HOLDS = frozenset({'Exact Git diff differs from screened one-file patch',
                           'Actual original Git delta differs from screened file list'})


def comparison(item, files, response):
    """One original fix commit, diverged target branch, exact original PR file/blob set."""
    from .multicase import is_test, safe_relative
    repo, api_base, head = item['repo'], item['base'], item['head']
    merge = response['merge_base_commit']['sha']
    commits = response.get('commits', [])
    actual = response.get('files', [])
    expected = {v['filename']: v for v in files}
    names = {v.get('filename'): v for v in actual}
    if (len(files) != 1 or len(expected) != 1 or len(actual) != 1 or len(names) != 1
            or any(not name.endswith('.py') or is_test(name) or Path(name).name == 'conftest.py'
                   or safe_relative(name) != name for name in expected)
            or response.get('url') != 'https://api.github.com/repos/'+repo+'/compare/'+api_base+'...'+head
            or response['base_commit']['sha'] != api_base or not re.fullmatch('[0-9a-f]{40}', merge)
            or merge in {api_base, head} or response.get('status') != 'diverged'
            or response.get('ahead_by') != 1 or not 1 <= response.get('behind_by', 0) <= 16
            or response.get('total_commits') != 1 or len(commits) != 1 or commits[0]['sha'] != head
            or [v['sha'] for v in commits[0].get('parents', [])] != [merge]
            or set(names) != set(expected)
            or any(v.get('status') != 'modified' or names[name].get('status') != 'modified'
                   or names[name].get('sha') != v.get('sha') for name, v in expected.items())):
        raise ValueError('Original single-commit PR merge-base comparison not proven')
    return merge


def bindings(path):
    """An explicit new intake only; no implicit fallback when a direct diff mismatches."""
    from .multicase import safe_relative
    literal = (ROOT / safe_relative(path)).resolve()
    if (not path.startswith('data-manifests/') or (ROOT / path).is_symlink()
            or not literal.is_relative_to((ROOT / 'data-manifests').resolve())):
        raise ValueError('Published original comparison specification required')
    spec = read_json(literal)
    rows = spec.get('records')
    if (spec.get('schema') != POLICY or not isinstance(rows, list) or not 1 <= len(rows) <= 2
            or len({r['source_case_id'] for r in rows}) != len(rows)):
        raise ValueError('Bounded explicit PR comparison bindings required')
    return {r['source_case_id']: {**r, 'spec': path, 'spec_sha256': sha256(literal)} for r in rows}


def resolve(item, files, binding):
    if (binding['source_case_id'] != 'aidev-'+str(item['dataset_id'])
            or binding.get('repo') != item['repo'] or binding.get('original_api_base') != item['base']
            or binding.get('head') != item['head']
            or binding.get('original_screen_pr_sha256') != item['artifacts']['pr']['sha256']):
        raise ValueError('Wrong source comparison identity')
    response_path = cached_file(binding['response']['path'], binding['response']['sha256'])
    response = read_json(response_path)
    merge = comparison(item, files, response)
    return {'policy': POLICY, 'original_api_base': item['base'], 'merge_base': merge, 'head': item['head'],
            'response': binding['response'], 'spec': binding['spec'], 'spec_sha256': binding['spec_sha256']}


def untried_source(sid, state):
    """A baseline can only be selected before any source profile, including old/unknown runs."""
    for name, operation in state['operations'].items():
        if operation.get('stage') == 'real_reproduction':
            artifacts = operation.get('artifacts', {})
            if (name.startswith('real-'+sid+'-') or artifacts.get('source_case_id') == sid
                    or artifacts.get('case_id', '').startswith(sid+'-')):
                raise ValueError('Original source already allocated a profile; no baseline replacement')
    for path in (ROOT / 'runs').glob('reproduce-*/manifest.json'):
        raw = read_json(path)
        source = raw.get('source', {})
        if (source.get('source_case_id') == sid or source.get('case_id', '').startswith(sid+'-')
                or (source.get('source_kind') == 'aidev' and str(source.get('record_id')) == sid.removeprefix('aidev-'))):
            raise ValueError('Existing global source evidence/unknown must not change baseline')


def checked_case(case, info, pr, files):
    """Read-only runtime validation; original API refs remain bound beside effective base."""
    proof = info.get('source_base_resolution')
    if (not isinstance(proof, dict) or case.get('source_base_policy') != POLICY
            or proof.get('policy') != POLICY or case.get('original_api_base') != proof.get('original_api_base')
            or case['base'] != proof.get('merge_base') or case['head'] != proof.get('head')):
        raise ValueError('Missing or inconsistent explicit original PR base resolution')
    candidates = bindings(proof['spec'])
    binding = candidates.get(case['source_case_id'])
    if (binding is None or binding['spec_sha256'] != proof['spec_sha256']
            or binding['response'] != proof['response'] or binding['repo'] != case['repo_url'].removeprefix('https://github.com/')
            or binding['original_api_base'] != pr['base']['sha'] or binding['head'] != case['head']
            or binding['original_screen_pr_sha256'] != info['pr_metadata_sha256']):
        raise ValueError('Original PR comparison specification/source binding changed')
    response = read_json(cached_file(proof['response']['path'], proof['response']['sha256']))
    resolved = comparison({'repo': case['repo_url'].removeprefix('https://github.com/'),
                           'base': pr['base']['sha'], 'head': case['head']}, files, response)
    graph = proof.get('git_graph', {})
    if (resolved != case['base'] or proof['original_api_base'] != pr['base']['sha']
            or graph.get('original_api_base') != pr['base']['sha'] or graph.get('head') != case['head']
            or graph.get('merge_bases') != [resolved] or graph.get('head_parents') != [resolved]):
        raise ValueError('Original Git graph/comparison source contract mismatch')
    return pr['base']['sha']
