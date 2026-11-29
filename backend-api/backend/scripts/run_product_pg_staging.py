"""Attach-only validation of current development source on approved existing PG staging."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--deployment-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    deploy=args.deployment_root.resolve()
    source=Path(__file__).resolve().parents[1]
    root=args.output.resolve()/('pg-product-'+uuid.uuid4().hex[:10]);root.mkdir(parents=True)
    sys.path.insert(0,str(deploy/'tools'))
    report={'status':'BLOCKED','stage':'cluster_identity_gate','production_accessed':False,'initdb_called':False,'shutdown_requested':False}
    try:
        from staging_cluster import verify,checked_root
        cluster=deploy/'staging/pg17-b0a6a17f0a'
        identity=verify(cluster) # Marker, datadir, ACL, PID/start time and read-only SQL identity.
        report['stage']='prepare_current_source_tests'
        _,_,private=checked_root(cluster)
        password=private['fixture_password']
        target=cluster/'target.local.json'
        # Reuse the previously reviewed fail-closed target gate, never provision or stop.
        suite=deploy/'validation/postgres-suite'
        (root/'staging_target.py').write_bytes((suite/'staging_target.py').read_bytes())
        original=(suite/'test_postgres_compat.py').read_text(encoding='utf-8')
        original=original.replace("sys.path.insert(0,str(RELEASE/'backend-api/backend'))",f'sys.path.insert(0,{str(source)!r})')
        if f'sys.path.insert(0,{str(source)!r})' not in original:raise ValueError('compatibility_source_binding_not_found')
        (root/'test_postgres_compat.py').write_text(original,encoding='utf-8')
        additional='from test_postgres_compat import context,runtime\n'+(source/'tests/postgres_product_cases.py').read_text(encoding='utf-8')
        (root/'test_identity_cases.py').write_text(additional,encoding='utf-8')
        env={**os.environ,'FRD_PG_STAGING_CONFIG':str(target),'FRD_STAGING_PASSWORD':password,
             'DATABASE_URL':'sqlite://','PYTHONPATH':'','PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1',
             'PYTEST_ADDOPTS':'','PYTEST_DISABLE_PLUGIN_AUTOLOAD':'1','APP_ENV':'test','REDIS_URL':'',
             'TEMP':str(root),'TMP':str(root)}
        report['stage']='pytest_current_source'
        run=subprocess.run([sys.executable,'-B','-m','pytest','test_postgres_compat.py','test_identity_cases.py',
             '-q','-p','no:cacheprovider','--confcutdir='+str(root),'--basetemp='+str(root/'tmp'),
             '--junitxml='+str(root/'junit.xml')],cwd=root,env=env,stdout=subprocess.PIPE,
             stderr=subprocess.STDOUT,encoding='utf-8',errors='replace',timeout=180)
        sanitized=run.stdout.replace(password,'[REDACTED]')
        sanitized=re.sub(r'(?i)(postgres(?:ql)?(?:\+\w+)?://[^\s:/]+:)[^@\s]+@',r'\1[REDACTED]@',sanitized)
        (root/'pytest.log').write_text(sanitized,encoding='utf-8')
        counts={k:0 for k in ('tests','errors','failures','skipped')}
        if (root/'junit.xml').exists():
            for suite in ET.parse(root/'junit.xml').getroot().iter('testsuite'):
                for k in counts:counts[k]+=int(suite.get(k,'0'))
        counts['passed']=counts['tests']-counts['errors']-counts['failures']-counts['skipped']
        ok=run.returncode==0 and counts['passed']==16 and counts['skipped']==0
        report.update(status='PASS' if ok else 'FAIL',pytest_exit=run.returncode,counts=counts,
             staging_pid=identity['pid'],source_backend=str(source),
             source_files={name:hashlib.sha256((source/name).read_bytes()).hexdigest() for name in (
                 'services/review_identity.py','services/review_repository.py','services/link_analysis.py')})
    except Exception as exc:
        report.update(exception_type=type(exc).__name__,errno=getattr(exc,'errno',None),winerror=getattr(exc,'winerror',None))
        if type(exc).__name__=='StageError':report['reason']=str(exc).split(':',1)[0]
        # No raw exception strings, locals or credential-bearing connection arguments.
    (root/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'result':str(root/'result.json'),**report},indent=2))
    return 0 if report['status']=='PASS' else 3


if __name__=='__main__':raise SystemExit(main())
