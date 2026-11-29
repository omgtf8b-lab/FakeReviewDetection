"""Launcher regression checks; never launch Flutter/Chrome/PostgreSQL or Git network."""
import json
from types import SimpleNamespace
import pytest
from scripts import native_product_finish as launcher


@pytest.mark.parametrize('case,expected',[
    ('pass','PASS'),('dirty','BLOCKED'),('runtime','BLOCKED'),
    ('reader_restricted','BLOCKED'),('pg_gate','BLOCKED'),('invalid_report','FAIL'),
])
def test_native_validation_is_independent_of_github(tmp_path,monkeypatch,case,expected):
    calls=[]
    head='a'*40
    def fake_run(command,**kwargs):
        calls.append(command)
        if command[0]=='git':
            args=command[3:]
            assert args[0] in ('branch','rev-parse','merge-base','diff')
            if args[0]=='branch':return SimpleNamespace(returncode=0,stdout='fix/collector-diagnostics')
            if args[0]=='rev-parse':return SimpleNamespace(returncode=0,stdout=head)
            return SimpleNamespace(returncode=int(case=='dirty' and args[0]=='diff'),stdout='')
        module=command[2]
        if module=='scripts.verify_flutter_demo':
            payload={'ok':case!='runtime','steps':[{'exit_code':3221225480 if case=='runtime' else 0}]}
        elif module=='scripts.verify_reader_native':
            payload={'results':[{'reader_reviews':0 if case=='reader_restricted' else 1} for _ in range(3)]}
        else:
            assert module=='scripts.run_product_pg_staging'
            payload={'status':'BLOCKED' if case=='pg_gate' else 'PASS','initdb_called':False,'shutdown_requested':False}
        return SimpleNamespace(returncode=1 if ((case=='runtime' and module=='scripts.verify_flutter_demo')
            or (case=='pg_gate' and module=='scripts.run_product_pg_staging')) else 0,
            stdout='invalid report' if case=='invalid_report' else json.dumps(payload))
    monkeypatch.setattr(launcher.subprocess,'run',fake_run)
    monkeypatch.setattr(launcher.sys,'argv',['native','--flutter-root',str(tmp_path/'sdk'),
        '--chrome',str(tmp_path/'chrome'),'--driver',str(tmp_path/'driver'),
        '--pg-staging-root',str(tmp_path/'staging'),'--output',str(tmp_path)])
    exit_code=launcher.main()
    report=json.loads(next(tmp_path.glob('native-finish-*/result.json')).read_text())
    assert report['status']==expected
    assert exit_code==(0 if expected=='PASS' else 1)
    assert report['github_sync']['status']=='UNPUSHED'
    children=[c for c in calls if c[0]!='git']
    assert len(children)==(0 if case=='dirty' else 3)
    assert all('fetch' not in c and 'push' not in c for c in calls)
