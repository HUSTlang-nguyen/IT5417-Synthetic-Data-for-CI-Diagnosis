"""Bounded GitHub metadata intake; host orchestration, HTTP worker only in Docker."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def container_main():
    import signal
    if sys.platform != 'linux' or not Path('/inputs/worklist.json').is_file():
        raise ValueError('Metadata HTTP worker requires the isolated input mount')
    signal.signal(signal.SIGALRM, lambda *_: sys.exit(124))
    signal.alarm(1100)
    token = json.loads(sys.stdin.readline())['token']
    return screen(read('/inputs/worklist.json')['selected'], Path('/out'), token)


def screen(items, out, token):
    """Container caller only; HTTP is replaceable for software fixtures."""
    import hashlib
    import urllib.error
    import urllib.request
    if sys.platform != 'linux':
        raise ValueError('HTTP metadata processing runs in the Linux worker')
    from datetime import datetime, timezone
    def stamp():
        return datetime.now(timezone.utc).isoformat()
    def save(path, obj):
        temporary = path.with_suffix('.tmp')
        temporary.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        temporary.replace(path)
    if not 1 <= len(items) <= 40:
        raise ValueError('Bounded metadata rows required')
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None
    opener = urllib.request.build_opener(NoRedirect())
    results, stop = [], None
    for item in items:
        if (not re.fullmatch(r'[\w.-]+/[\w.-]+', item['repo'])
                or '..' in item['repo'] or type(item['pr']) is not int or item['pr'] <= 0):
            raise ValueError('Invalid original GitHub resource')
        row = {k: item[k] for k in ('dataset_id','repo','pr','proposed_role','source_record_sha256')}
        row.update(started_at=stamp(), artifacts={})
        dest = out / str(item['dataset_id'])
        dest.mkdir(exist_ok=False)
        def fetch(name, suffix=''):
            req = urllib.request.Request('https://api.github.com/repos/'+item['repo']+suffix,
                headers={'Authorization':'Bearer '+token, 'Accept':'application/vnd.github+json',
                         'User-Agent':'ci-dataset-v2-provenance'})
            with opener.open(req, timeout=25) as response:
                body = response.read(5*1024**2+1)
            if len(body) > 5*1024**2:
                raise ValueError('metadata_size_limit')
            (dest/(name+'.json')).write_bytes(body)
            row['artifacts'][name] = {'path':str(item['dataset_id'])+'/'+name+'.json',
                                      'sha256':hashlib.sha256(body).hexdigest()}
            return json.loads(body)
        try:
            meta = fetch('repo')
            hint = (meta.get('license') or {}).get('spdx_id')
            row.update(license_spdx_hint=hint, fork=meta['fork'], canonical_repo=meta['full_name'])
            if meta.get('private') or meta['fork'] or meta['full_name'].lower() != item['repo'].lower():
                row['decision'] = 'defer_repository_identity_or_family'
            elif hint in (None,'NOASSERTION'):
                row['decision'] = 'exclude_license_unresolved'
            else:
                pr = fetch('pr','/pulls/'+str(item['pr']))
                row.update(base=pr['base']['sha'],head=pr['head']['sha'],changed_files=pr['changed_files'],
                           merged_timestamp_matches=pr['merged_at']==item['merged_at'])
                if not pr['merged_at'] or not row['merged_timestamp_matches']:
                    row['decision'] = 'exclude_source_merge_provenance_mismatch'
                elif pr['changed_files'] > 8:
                    row['decision'] = 'defer_large_patch'
                else:
                    files = fetch('files','/pulls/'+str(item['pr'])+'/files?per_page=100')
                    row.update(file_paths=[f['filename'] for f in files],
                               decision='candidate_requires_causal_harness_and_pinned_license_review')
        except urllib.error.HTTPError as exc:
            row.update(decision='metadata_http_error',http_status=exc.code)
            if exc.code in (401,403,429):
                stop = 'HTTP '+str(exc.code)+'; no retry'
        except (urllib.error.URLError,TimeoutError,ValueError,KeyError,TypeError) as exc:
            row.update(decision='metadata_error',error=type(exc).__name__)
            stop = 'No automatic retry'
        row['finished_at'] = stamp()
        save(dest/'screen.json',row)
        results.append(row)
        save(out/'checkpoint.json',{'results':results,'requested':len(items),'stop':stop})
        print(json.dumps({'id':item['dataset_id'],'decision':row['decision']}),flush=True)
        if stop:
            break
    result = {'checked_at':stamp(),'results':results,'requested':len(items),
              'attempted':len(results),'unattempted':len(items)-len(results),'stop':stop}
    save(out/'results.json',result)
    return result


def checked_items(worklist, root, cache, digest):
    items = worklist.get('selected', [])
    if (worklist.get('schema') != 'aidev-metadata-worklist-v1' or not 1 <= len(items) <= 40
            or len({str(i['id']) for i in items}) != len(items)):
        raise ValueError('Unique bounded frozen metadata worklist required')
    rows = []
    for item in items:
        binding = item['source_projection']
        path = (root/binding['path']).resolve()
        if (not path.is_relative_to(cache.resolve()) or path.is_symlink()
                or digest(path) != binding['sha256']):
            raise ValueError('Original projection hash/path mismatch')
        source = read(path)['records'][item['row_idx']]['source_projection']
        if (type(item['id']) is not int or source['id'] != item['id']
                or source['number'] != item['number'] or source['repo_url'] != item['repo_url']
                or not source.get('merged_at') or item['proposed_role'] not in {'train','validation','test'}
                or not re.fullmatch(r'https://api.github.com/repos/[\w.-]+/[\w.-]+',source['repo_url'])
                or '..' in source['repo_url'].removeprefix('https://api.github.com/repos/')):
            raise ValueError('Original source projection identity mismatch')
        rows.append((item,source))
    return rows


def launch(worklist_path, name, image):
    from .batch import batch_lock
    from .common import ROOT,CACHE,NO_CONSOLE,now,read_json,sha256,write_json
    from .data_study import DataStudy,runtime_storage_path
    from .multicase import safe_relative
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,40}',name) or not re.fullmatch(r'sha256:[0-9a-f]{64}',image):
        raise ValueError('Fresh short metadata name and immutable image required')
    path = (ROOT/safe_relative(worklist_path)).resolve()
    if not path.is_relative_to((ROOT/'data-manifests').resolve()):
        raise ValueError('Pinned worklist must be under data-manifests')
    study = DataStudy(read_json(CACHE/'dataset-v2-active.json')['run_id'])
    operation = 'screen-'+name
    with batch_lock(study.folder/'metadata-screen.lock'):
        from .collection_worker import Collection
        if Collection(study).status()['worker_live']:
            raise RuntimeError('Wait for the source worker before a Docker metadata job')
        state = read_json(study.manifest)
        if any(r['status']=='reserved' and r['stage'] in {'audit','real_reproduction','metadata'}
               for r in state['operations'].values()):
            raise RuntimeError('A guarded operation is still active; do not overlap Docker jobs')
        if operation in state['operations']:
            raise ValueError('Metadata operation already attempted; never replay implicitly')
        original = checked_items(read_json(path),ROOT,CACHE,sha256)
        status_path = ROOT/'data-manifests/dataset-v2-status.json'
        # A failed or interrupted screen keeps a conservative reservation until
        # its saved artifacts are reconciled; it can never reset the ID budget.
        pending = sum(max(0,len(r.get('artifacts',{}).get('requested_source_ids',[]))
                              -(r.get('result') or {}).get('attempted',0))
                      for r in state['operations'].values() if r.get('operation','').startswith('screen-'))
        if read_json(status_path)['eligibility_screen_count']['total']+pending+len(original) > study.specification(state)['limits']['screened_source_identities']:
            raise ValueError('Screening identity cap would be exceeded')
        requested = {str(i['id']) for i,_ in original}
        if any(requested & set(r.get('artifacts',{}).get('requested_source_ids',[]))
               for r in state['operations'].values()):
            raise ValueError('Metadata identity already reserved, including partial or interrupted screens')
        for previous in (ROOT/'data-manifests').glob('dataset-v2*results*.json'):
            if requested & {str(r.get('dataset_id',r.get('id'))) for r in read_json(previous).get('results',[])}:
                raise ValueError('Metadata identity already screened')
        stage = runtime_storage_path(state,'audit-staging')/operation
        control = study.folder/'collection'/operation
        raw_root = CACHE/'dataset-v2-screen'/name
        if any(p.exists() for p in (stage,control,raw_root)):
            raise ValueError('Metadata artifacts already exist; no overwrite')
        study.reserve(operation,'metadata',timeout=1200)
        committed = False
        pointer = CACHE/'dataset-v2-active-metadata.json'
        container = 'it5417-metadata-'+name
        try:
            stage.mkdir();control.mkdir();raw_root.mkdir(parents=True)
            rows = []
            for item,source in original:
                folder = raw_root/str(item['id']);folder.mkdir()
                write_json(folder/'source-record.json',source)
                rows.append({'dataset_id':item['id'],'repo':source['repo_url'].removeprefix('https://api.github.com/repos/'),
                             'pr':item['number'],'proposed_role':item['proposed_role'],'merged_at':source['merged_at'],
                             'source_record_sha256':sha256(folder/'source-record.json')})
            write_json(control/'worklist.json',{'selected':rows})
            shutil.copyfile(__file__,control/'worker.py')
            args = ['docker','run','--rm','-i','--name',container,'--network','bridge','--read-only','--user','65534:65534',
                    '--cap-drop','ALL','--security-opt','no-new-privileges','--memory','512m','--cpus','1','--pids-limit','64',
                    '--tmpfs','/tmp:rw,noexec,nosuid,size=32m','--mount','type=bind,source='+str(control/'worker.py')+',target=/worker.py,readonly',
                    '--mount','type=bind,source='+str(control/'worklist.json')+',target=/inputs/worklist.json,readonly',
                    '--mount','type=bind,source='+str(stage)+',target=/out','--entrypoint','python',image,'-I','-B','/worker.py','--container']
            write_json(control/'launch.json',{'operation':operation,'command':args,'output':str(stage),
                       'worklist':worklist_path,'worklist_sha256':sha256(path),'implementation_sha256':sha256(control/'worker.py')})
            study.attach(operation,worklist=worklist_path,requested_source_ids=sorted(requested),output=str(stage))
            write_json(pointer,{'operation':operation,'status':'running','pid':__import__('os').getpid(),
                'recorded_at':now(),'worklist':worklist_path,'requested':len(rows),'output':str(stage),
                'progress':str(stage/'checkpoint.json'),'log':str(control/'container.log')})
            from .collection_checkpoint import write_checkpoint
            write_checkpoint(study)
            env = dict(__import__('os').environ,GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='never',GIT_TRACE='0',GIT_TRACE_CURL='0',GCM_TRACE='0')
            auth = subprocess.run(['git','credential','fill'],input='protocol=https\nhost=github.com\npath=HUSTlang-nguyen/IT5417-Synthetic-Data-for-CI-Diagnosis.git\n\n',
                                  capture_output=True,text=True,timeout=20,env=env,creationflags=NO_CONSOLE)
            token = dict(line.split('=',1) for line in auth.stdout.splitlines() if '=' in line).get('password')
            if auth.returncode or not token:
                raise ValueError('Existing GitHub connection unavailable')
            del auth
            with (control/'container.log').open('wb') as log:
                process = subprocess.Popen(args,stdin=subprocess.PIPE,stdout=log,stderr=subprocess.STDOUT,creationflags=NO_CONSOLE)
                process.stdin.write((json.dumps({'token':token})+'\n').encode());process.stdin.close();del token
                while process.poll() is None:
                    study.check_metadata_step(operation,timeout=6)
                    try:
                        process.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        pass
            raw = read_json(stage/('results.json' if (stage/'results.json').is_file() else 'checkpoint.json'))
            for row in raw['results']:
                folder = raw_root/str(row['dataset_id'])
                for key,binding in row['artifacts'].items():
                    if key not in {'repo','pr','files'} or binding['path'] != str(row['dataset_id'])+'/'+key+'.json':
                        raise ValueError('Unexpected metadata artifact')
                    source = stage/binding['path']
                    if source.is_symlink() or sha256(source) != binding['sha256']:
                        raise ValueError('Metadata artifact hash mismatch')
                    shutil.copyfile(source,folder/(key+'.json'))
                    if sha256(folder/(key+'.json')) != binding['sha256']:
                        raise ValueError('Metadata copy hash mismatch')
                    binding['path'] = (folder/(key+'.json')).relative_to(ROOT).as_posix()
                write_json(folder/'screen.json',row)
            result_path = ROOT/'data-manifests'/('dataset-v2-'+name+'-results.json')
            if result_path.exists():
                raise ValueError('Refuse overwrite metadata results')
            result = {**raw,'checked_at':now(),'attempted':len(raw['results']),
                      'unattempted':len(rows)-len(raw['results']),'worklist':worklist_path,
                      'worklist_sha256':sha256(path),'decision_counts':dict(Counter(r['decision'] for r in raw['results'])),
                      'source_executions':0,'model_calls':0,'qualification':'Provenance metadata only; no causal labels, pinned-base license or execution approval.'}
            write_json(result_path,result)
            with batch_lock(study.lock,wait_seconds=study.metadata_lock_wait_seconds):
                status = read_json(status_path)
                status['eligibility_screen_count']['total'] += result['attempted']
                status['eligibility_screen_count']['aidev'] += result['attempted']
                status['latest_metadata_screen'] = {'path':result_path.relative_to(ROOT).as_posix(),'sha256':sha256(result_path)}
                write_json(status_path,status)
            study.check('metadata')
            receipt = {'path':result_path.relative_to(ROOT).as_posix(),'sha256':sha256(result_path),
                       'attempted':result['attempted'],'requested':len(rows),'decision_counts':result['decision_counts']}
            study.finish(operation,'finished' if process.returncode==0 else 'failed',result=receipt,
                         error=None if process.returncode==0 else 'Container ended with partial metadata; no retry')
            committed = True
            write_json(pointer,{**read_json(pointer),'status':'finished' if process.returncode==0 else 'failed',
                                'finished_at':now(),'result':receipt})
            write_checkpoint(study)
            return receipt
        except Exception as exc:
            subprocess.run(['docker','rm','-f',container],capture_output=True,timeout=30,creationflags=NO_CONSOLE)
            if not committed:
                study.finish(operation,'failed',error=type(exc).__name__)
                if pointer.exists() and read_json(pointer).get('operation')==operation:
                    write_json(pointer,{**read_json(pointer),'status':'failed','finished_at':now(),
                                        'error':type(exc).__name__})
            raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--container',action='store_true')
    parser.add_argument('--worklist');parser.add_argument('--name');parser.add_argument('--image')
    args = parser.parse_args()
    if args.container:
        container_main()
    elif args.worklist and args.name and args.image:
        print(launch(args.worklist,args.name,args.image))
    else:
        parser.error('Use --worklist/--name/--image')
