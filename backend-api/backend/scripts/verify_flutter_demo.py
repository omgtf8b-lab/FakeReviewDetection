"""One native verification of changed Flutter screen + demo web build; no database access."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import uuid


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--flutter-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    project=Path(__file__).resolve().parents[3]/'frontend_mobile'
    root=args.output.resolve()/('native-'+uuid.uuid4().hex[:10])
    root.mkdir(parents=True)
    (root/'tmp').mkdir()
    env={**os.environ,'TEMP':str(root/'tmp'),'TMP':str(root/'tmp'),
         'FLUTTER_ROOT':str(args.flutter_root.resolve())}
    report={'production_accessed':False,'database_accessed':False,'steps':[]}
    steps=[('screen_tests',['test','--no-pub','--reporter','expanded','test/product_inspector_test.dart','test/review_csv_upload_test.dart']),
           ('web_build',['build','web','--no-pub','--no-wasm-dry-run','--dart-define=API_BASE_URL=http://127.0.0.1:8012'])]
    for name,arguments in steps:
        command=['cmd.exe','/d','/c',str(args.flutter_root/'bin/flutter.bat'),'--no-version-check',*arguments]
        try:
            run=subprocess.run(command,cwd=project,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                               encoding='utf-8',errors='replace',timeout=300)
            (root/(name+'.log')).write_text(run.stdout,encoding='utf-8')
            report['steps'].append({'name':name,'exit_code':run.returncode,
                'ok':run.returncode==0 and ('All tests passed!' in run.stdout if name=='screen_tests' else 'Built build' in run.stdout)})
        except (OSError,subprocess.TimeoutExpired) as exc:
            report['steps'].append({'name':name,'ok':False,'exception_type':type(exc).__name__})
    report['ok']=all(step['ok'] for step in report['steps'])
    (root/'result.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({'result':str(root/'result.json'),**report},indent=2))
    return 0 if report['ok'] else 1


if __name__=='__main__':raise SystemExit(main())
