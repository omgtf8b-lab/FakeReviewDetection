"""Read-only inspection of the DB selected by an existing backend process.
No main/models imports, authentication calls, schema setup or model deserialization.
"""
import argparse,json,sys,uuid,subprocess,os
from pathlib import Path

REPO=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def classify_listener(rows):
    pids=sorted({int(r['pid']) for r in rows if r.get('pid') and int(r['pid'])>0})
    if not rows:state='no_listener'
    elif not pids or any(not r.get('pid') for r in rows):state='process_identity_unverified'
    elif len(pids)==1:state='one_unique_pid'
    else:state='multiple_distinct_pids'
    return {'classification':state,'socket_row_count':len(rows),'unique_pid_count':len(pids),'pids':pids}


def parse_netstat(output,port):
    scanned=0;rows=[]
    for line in output.splitlines():
        parts=line.split()
        if len(parts)<5 or parts[0].upper()!='TCP':continue
        scanned+=1
        if parts[1].rsplit(':',1)[-1]==str(port) and parts[-2].upper() in ('LISTEN','LISTENING'):
            rows.append({'local_address':parts[1],'pid':int(parts[-1]) if parts[-1].isdigit() else None})
    return scanned,rows


def inspect_listener(port):
    attempts=[];observations=[]
    try:
        import psutil
        all_rows=psutil.net_connections(kind='tcp')
        rows=[{'local_address':c.laddr.ip+':'+str(c.laddr.port),'pid':c.pid} for c in all_rows if c.status=='LISTEN' and c.laddr.port==port]
        valid=bool(all_rows)
        attempts.append({'method':'psutil','status':'complete' if valid else 'empty_enumeration_unverified','enumerated_tcp_rows':len(all_rows),'listener_rows':rows})
        if valid:observations.append(rows)
    except Exception as exc:
        denied=isinstance(exc,PermissionError) or type(exc).__name__=='AccessDenied'
        attempts.append({'method':'psutil','status':'permission_denied' if denied else 'inspection_unavailable','exception_type':type(exc).__name__})
    try:
        proc=subprocess.run(['netstat','-ano','-p','TCP'],capture_output=True,text=True,timeout=8,creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
        scanned,rows=parse_netstat(proc.stdout,port)
        valid=proc.returncode==0 and scanned>0
        attempts.append({'method':'netstat','exit_code':proc.returncode,'status':'complete' if valid else 'empty_or_failed_enumeration_unverified','enumerated_tcp_rows':scanned,'listener_rows':rows})
        if valid:observations.append(rows)
    except Exception as exc:attempts.append({'method':'netstat','status':'inspection_unavailable','exception_type':type(exc).__name__})
    if not observations and os.name=='nt':
        # One read-only fallback; no script files or settings are executed/changed.
        command="$ErrorActionPreference='Stop'; try {$all=@(Get-NetTCPConnection -State Listen -ErrorAction Stop); @{enumerated=$all.Count;rows=@($all | Where-Object {$_.LocalPort -eq "+str(int(port))+"} | ForEach-Object {@{local_address=$_.LocalAddress;pid=$_.OwningProcess}})} | ConvertTo-Json -Compress -Depth 4} catch {@{error_type=$_.Exception.GetType().Name;permission_denied=($_.Exception -is [UnauthorizedAccessException])} | ConvertTo-Json -Compress}"
        try:
            proc=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],capture_output=True,text=True,timeout=8,creationflags=subprocess.CREATE_NO_WINDOW)
            value=json.loads(proc.stdout.lstrip('\ufeff'))
            rows=value.get('rows') or [];valid=proc.returncode==0 and value.get('enumerated',0)>0
            attempts.append({'method':'Get-NetTCPConnection','status':'complete' if valid else 'permission_denied' if value.get('permission_denied') else 'inspection_unavailable','enumerated_listeners':value.get('enumerated'),'listener_rows':rows,'exception_type':value.get('error_type')})
            if valid:observations.append(rows)
        except Exception as exc:attempts.append({'method':'Get-NetTCPConnection','status':'inspection_unavailable','exception_type':type(exc).__name__})
    if observations:
        result=classify_listener(observations[-1])
        if any(set(classify_listener(r)['pids'])!=set(result['pids']) for r in observations):
            result['classification']='process_identity_unverified';result['reason']='listener_changed_or_conflicting_observations'
        result['attempts']=attempts;return result
    return {'classification':'permission_denied' if any(a['status']=='permission_denied' for a in attempts) else 'inspection_unavailable','unique_pid_count':None,'pids':[],'attempts':attempts}


def row_identity_counts(connection):
    """Product-scoped IDs from JSON evidence, never the internal SQL index column."""
    from sqlalchemy import text
    from services.marketplaces import product_identity
    from services.review_identity import identify_review,historical_source_id
    explicit=set();legacy=set();counts={'total_rows':0,'rows_with_explicit_source_id':0,'rows_without_explicit_source_id':0,'legacy_http_rows_with_compatible_id':0}
    for payload,platform,url,source in connection.execute(text('SELECT c.payload,s.platform,s.canonical_url,s.source FROM collected_reviews c JOIN collection_snapshots s ON s.id=c.snapshot_id')):
        row=json.loads(payload);i=product_identity(url);key=(platform,i.get('shop_id'),i.get('product_id') or url);counts['total_rows']+=1
        value=identify_review(row)['source_review_id'] if 'source_review_id' in row else None
        if value is not None:
            counts['rows_with_explicit_source_id']+=1;explicit.add((key,value))
        else:
            counts['rows_without_explicit_source_id']+=1
            value=historical_source_id({'source':source},row) if 'source_review_id' not in row else None
            if value is not None:counts['legacy_http_rows_with_compatible_id']+=1;legacy.add((key,value))
    counts.update(unique_product_scoped_explicit_source_ids=len(explicit),duplicate_explicit_source_id_rows_across_snapshots=counts['rows_with_explicit_source_id']-len(explicit),unique_including_compatible_legacy_http_ids=len(explicit|legacy),duplicate_rows_including_compatible_legacy_ids=counts['rows_with_explicit_source_id']+counts['legacy_http_rows_with_compatible_id']-len(explicit|legacy),rows_without_resolvable_source_identity=counts['rows_without_explicit_source_id']-counts['legacy_http_rows_with_compatible_id'])
    return counts


def read_counts(connection,kind,fresh_ids):
    from sqlalchemy import text
    from services.review_identity import historical_source_id
    wanted=('users','products','reviews','collection_snapshots','collected_reviews','product_link_analyses')
    if kind=='sqlite':
        tables={r[0] for r in connection.execute(text("SELECT name FROM sqlite_master WHERE type='table'"))}
    else:
        tables={r[0] for r in connection.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema=current_schema() AND table_type='BASE TABLE'"))}
    result={'table_count':len(tables),'counts':{n:connection.execute(text('SELECT count(*) FROM '+n)).scalar_one() for n in wanted if n in tables},'missing_pipeline_tables':[n for n in wanted[3:] if n not in tables]}
    historical=set();shopee=set();samples=0;timeline=[]
    if 'collection_snapshots' in tables:
        for platform,url,payload,captured in connection.execute(text('SELECT platform,canonical_url,payload,created_at FROM collection_snapshots')):
            try:data=json.loads(payload)
            except (ValueError,TypeError):continue
            if data.get('data_kind')=='synthetic':continue
            for row in data.get('reviews',[]):
                source=historical_source_id(data,row)
                if source is None:continue
                if platform=='lazada' and 'i13326005147' in url:historical.add(str(source))
                if platform=='shopee':shopee.add(str(source))
            if platform=='lazada' and 'i13326005147' in url:
                samples+=1
                observed={value for row in data.get('reviews',[]) if (value:=historical_source_id(data,row)) is not None}
                timeline.append({'captured_at':str(captured),'source':data.get('source'),'records':len(data.get('reviews',[])),'source_ids':len(observed),'overlap_with_fresh':len(observed&fresh_ids)})
    if 'collected_reviews' in tables and 'collection_snapshots' in tables:result['review_identity_statistics']=row_identity_counts(connection)
    result['lazada_snapshot_timeline']=timeline
    result.update(comparison_scope='all visible owned snapshots in database; no authenticated user selected',lazada_real_snapshots=samples,lazada_historical_unique_ids=len(historical),fresh_lazada_unique=len(fresh_ids),
                  fresh_lazada_previously_present=len(fresh_ids&historical),fresh_lazada_new_unique=len(fresh_ids-historical),shopee_unique_source_ids=len(shopee))
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--port',type=int,default=8001);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--evidence',type=Path);a=p.parse_args()
    out=a.output_dir.resolve()/('db-readonly-'+uuid.uuid4().hex[:10]);out.mkdir(parents=True)
    result={'status':'BLOCKED','mode':'read_only','runtime_database_verified':False,'backend_port':a.port,'writes':0,'backend_restarted':False,'tables_created':False,'database_created':False}
    engine=None
    try:
        # Existing dependencies only; never install. Native launcher shares the old diagnostic dependency directory.
        deps=REPO.parent.parent/'aideps'
        if deps.is_dir():sys.path.insert(0,str(deps))
        result['stage']='listener'
        result['listener']=inspect_listener(a.port)
        state=result['listener']['classification']
        if state=='multiple_distinct_pids':
            result['candidate_processes']=[]
            for candidate_pid in result['listener']['pids']:
                item={'pid':candidate_pid}
                try:
                    import psutil
                    candidate=psutil.Process(candidate_pid);argv=candidate.cmdline()
                    item.update(parent_pid=candidate.ppid(),executable=candidate.exe(),working_directory=candidate.cwd(),uvicorn_mentioned=any('uvicorn' in v for v in argv),main_app_mentioned='main:app' in argv)
                except Exception as exc:item['inspection_error']=type(exc).__name__
                result['candidate_processes'].append(item)
        if state!='one_unique_pid':
            result['reason']='backend_8001_not_listening' if state=='no_listener' and a.port==8001 else state
            raise ValueError('listener_gate_stopped')
        import psutil
        result['stage']='process'
        process=psutil.Process(result['listener']['pids'][0])
        result['process_inspection']='pending'
        args=process.cmdline()
        if not any('uvicorn' in v for v in args) or 'main:app' not in args:raise ValueError('process_identity_unverified')
        cwd=Path(process.cwd()).resolve();env=process.environ()
        allowed={REPO/'backend-api/backend', REPO.parent.parent.parent/'outputs/FakeReviewDetection/backend-api/backend'}
        if cwd not in {p.resolve() for p in allowed} or not (cwd/'config.py').is_file() or not (cwd/'database.py').is_file():raise ValueError('process_identity_unverified')
        if '--app-dir' in args and Path(args[args.index('--app-dir')+1]).resolve()!=cwd:raise ValueError('process_identity_unverified')
        result.update(pid=process.pid,python_executable=process.exe(),working_directory=str(cwd),process_inspection='verified_uvicorn_main_app')
        if not env.get('DATABASE_URL') and (cwd/'.env').is_file() and (cwd/'.env').stat().st_mtime>process.create_time():raise ValueError('configuration_changed_since_process_start')
        result['stage']='database_configuration'
        from dotenv import dotenv_values
        from sqlalchemy import create_engine,text
        from sqlalchemy.engine import make_url,URL
        config=dotenv_values(cwd/'.env');url=make_url(env.get('DATABASE_URL') or config.get('DATABASE_URL') or 'sqlite:///./fake_review.db')
        result.update(pid=process.pid,backend_port=a.port,python_executable=process.exe(),working_directory=str(cwd),configuration_basis='process_environment_then_cwd_env_then_project_default')
        if url.drivername.startswith('sqlite'):
            if not url.database or url.database==':memory:':raise ValueError('runtime_memory_database_not_inspectable')
            path=Path(url.database)
            if not path.is_absolute():path=cwd/path
            path=path.resolve()
            if not path.is_file():raise ValueError('database_file_missing_no_creation_allowed')
            import sqlite3
            engine=create_engine('sqlite://',creator=lambda:sqlite3.connect(path.as_uri()+'?mode=ro',uri=True))
            result['database']={'driver':'sqlite','file':str(path)}
        elif url.drivername.startswith('postgresql'):
            if url.host not in ('localhost','127.0.0.1','::1'):raise ValueError('nonlocal_database_requires_separate_scope')
            options=url.query.get('options','')
            if not isinstance(options,str):raise ValueError('ambiguous_connection_options')
            engine=create_engine(url,hide_parameters=True,connect_args={'connect_timeout':5,'options':options+' -c default_transaction_read_only=on -c statement_timeout=5000'})
        else:raise ValueError('unsupported_existing_database_driver')
        fresh=set()
        if a.evidence:
            evidence=json.loads(a.evidence.read_text(encoding='utf-8'))
            if evidence.get('platform')!='lazada' or 'i13326005147' not in evidence.get('url','') or evidence.get('data_kind')=='synthetic':raise ValueError('wrong_evidence_product_or_synthetic')
            fresh={str(r['source_review_id']) for r in evidence.get('reviews',[]) if r.get('source_review_id') is not None}
        result['stage']='database_read'
        with engine.connect() as connection:
            sqlite=url.drivername.startswith('sqlite')
            if sqlite:connection.execute(text('PRAGMA query_only=ON'))
            else:
                identity=connection.execute(text("SELECT current_database(),inet_server_addr()::text,inet_server_port(),current_setting('transaction_read_only')")).one()
                if identity[3]!='on':raise ValueError('transaction_not_readonly')
                result['database']={'driver':'postgresql','database':identity[0],'host':identity[1],'port':identity[2],'transaction_read_only':identity[3],'schema':connection.execute(text('SELECT current_schema()')).scalar()}
            result['persisted_evidence']=read_counts(connection,'sqlite' if sqlite else 'postgresql',fresh)
            connection.rollback()
        result['status']='PASS_READONLY';result['runtime_database_verified']=True
        result['verification_basis']='verified_process_configuration_and_readonly_connection; not in-process ORM introspection'
    except Exception as exc:
        result['exception_type']=type(exc).__name__
        if type(exc).__name__ in ('AccessDenied','PermissionError'):result['reason']='permission_denied'
        elif result.get('stage')=='database_read':result.setdefault('reason','database_readonly_connection_unavailable')
        elif result.get('listener',{}).get('classification')=='one_unique_pid':result.setdefault('reason','process_identity_unverified')
        # Only our fixed error codes; never driver exceptions/connection strings.
        if isinstance(exc,ValueError) and str(exc) in {'backend_listener_not_unique_or_missing','listener_not_verified_as_uvicorn','runtime_memory_database_not_inspectable','database_file_missing_no_creation_allowed','nonlocal_database_requires_separate_scope','unsupported_existing_database_driver','wrong_evidence_product_or_synthetic','transaction_not_readonly','backend_cwd_not_verified','ambiguous_connection_options','process_identity_unverified','configuration_changed_since_process_start'}:result['reason']=str(exc)
    finally:
        if engine is not None:engine.dispose()
    (out/'result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(out/'result.json');return 0 if result['status']=='PASS_READONLY' else 1

if __name__=='__main__':raise SystemExit(main())
