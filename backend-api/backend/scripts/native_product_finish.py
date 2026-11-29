"""Local-source native validation only. Never fetches, pushes, or needs GitHub credentials."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--flutter-root',type=Path,required=True)
    parser.add_argument('--chrome',type=Path,required=True)
    parser.add_argument('--driver',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--pg-staging-root',type=Path)
    args=parser.parse_args()
    repo=Path(__file__).resolve().parents[3]
    root=args.output.resolve()/('native-finish-'+uuid.uuid4().hex[:10]);root.mkdir(parents=True)
    report={'github_sync':{'status':'UNPUSHED','verification':'not_checked_by_native_launcher'},'production_accessed':False,'postgresql_staging_check_requested':bool(args.pg_staging_root),'steps':[]}
    source_approved=False;head=None
    env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8'}
    def git(*arguments):
        run=subprocess.run(['git','-C',str(repo),*arguments],env=env,stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE,encoding='utf-8',errors='replace',timeout=90)
        return run.returncode,run.stdout.strip()
    try:
        code,branch=git('branch','--show-current')
        if code or branch!='fix/collector-diagnostics':raise ValueError('unexpected_branch')
        code,head=git('rev-parse','HEAD')
        if code:raise ValueError('cannot_read_head')
        code,_=git('merge-base','--is-ancestor','926be14b0d367bd86e3b0fa28bed7e5439ddab25',head)
        if code:raise ValueError('required_upgrade_commit_missing')
        code,_=git('diff','--quiet','HEAD','--')
        if code:raise ValueError('tracked_worktree_dirty_preserved')
        source_approved=True
        report['steps'].append({'name':'local_source','status':'PASS','commit':head})
    except Exception as exc:
        report['steps'].append({'name':'local_source','status':'BLOCKED',
            'reason':str(exc) if isinstance(exc,ValueError) else type(exc).__name__})
    backend=repo/'backend-api/backend'
    commands=[('flutter',[sys.executable,'-m','scripts.verify_flutter_demo','--flutter-root',str(args.flutter_root),'--output',str(root)]),
              ('public_reader',[sys.executable,'-m','scripts.verify_reader_native','--chrome',str(args.chrome),'--driver',str(args.driver),'--output',str(root)])]
    if args.pg_staging_root:
        commands.append(('postgresql_staging',[sys.executable,'-m','scripts.run_product_pg_staging',
            '--deployment-root',str(args.pg_staging_root),'--output',str(root)]))
    if not source_approved:
        report['steps'].append({'name':'native_validation','status':'BLOCKED','reason':'source_preflight_not_approved'})
        commands=[]
    for name,command in commands:
        try:
            run=subprocess.run(command,cwd=backend,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                encoding='utf-8',errors='replace',timeout=660 if name=='flutter' else 360)
            (root/(name+'.log')).write_text(run.stdout,encoding='utf-8')
            try:
                payload=json.loads(run.stdout)
                if not isinstance(payload,dict):raise ValueError()
            except ValueError:
                report['steps'].append({'name':name,'status':'FAIL','reason':'invalid_child_report','exit_code':run.returncode})
                continue
            status='PASS'
            if name=='postgresql_staging':
                status=payload.get('status','FAIL')
            elif name=='flutter' and not payload.get('ok'):
                runtime_errors={3221225480,-1073741816}
                status='BLOCKED' if any(s.get('exit_code') in runtime_errors or s.get('exception_type')
                    for s in payload.get('steps',[])) else 'FAIL'
            elif name=='public_reader':
                platforms=payload.get('results',[])
                # A finished collector is not proof that the Reader read real DOM reviews.
                status='PASS' if len(platforms)==3 and all(s.get('reader_reviews',0)>0 for s in platforms) else 'BLOCKED'
            if run.returncode!=0 and status=='PASS':status='FAIL'
            if status not in ('PASS','FAIL','BLOCKED'):status='FAIL'
            report['steps'].append({'name':name,'status':status,'exit_code':run.returncode,'report':payload})
        except (OSError,subprocess.TimeoutExpired) as exc:
            report['steps'].append({'name':name,'status':'BLOCKED','exception_type':type(exc).__name__})
    report['note']='Reader completion is not proof of marketplace access; inspect per-platform results.'
    if source_approved:
        code,current=git('rev-parse','HEAD');dirty,_=git('diff','--quiet','HEAD','--')
        if code or current!=head or dirty:
            report['steps'].append({'name':'source_stability','status':'FAIL','reason':'source_changed_during_validation'})
        report['validated_source_commit']=head
    report['status']='FAIL' if any(s['status']=='FAIL' for s in report['steps']) else ('BLOCKED' if any(s['status']=='BLOCKED' for s in report['steps']) else 'PASS')
    (root/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'result':str(root/'result.json'),**report},indent=2))
    return 0 if report['status']=='PASS' else 1


if __name__=='__main__':raise SystemExit(main())
