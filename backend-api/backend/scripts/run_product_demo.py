"""Independent demo: dedicated SQLite, API and React ports; no production settings writes."""
import argparse
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import time
import zipfile


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--data-dir',type=Path,required=True)
    parser.add_argument('--model',type=Path,required=True)
    parser.add_argument('--node',type=Path,required=True)
    parser.add_argument('--chrome',type=Path)
    parser.add_argument('--driver',type=Path)
    parser.add_argument('--flutter-build',type=Path)
    args=parser.parse_args()
    backend=Path(__file__).resolve().parents[1]
    repo=backend.parents[1]
    data=args.data_dir.resolve()
    if data==repo or 'outputs' in (p.lower() for p in data.parts):
        parser.error('Demo data must use an independent directory outside outputs')
    for port in ((8012,5175,8082) if args.flutter_build else (8012,5175)):
        with socket.socket() as probe:probe.bind(('127.0.0.1',port))
    if not args.model.is_file() or not args.node.is_file():parser.error('Missing trusted model or Node executable')
    data.mkdir(parents=True,exist_ok=True)
    # Package only reader source files; no profile or cookie data.
    with zipfile.ZipFile(repo/'frontend-web/public/browser-reader.zip','w',zipfile.ZIP_DEFLATED) as archive:
        for name in ('capture.js','manifest.json','popup.html','popup.js','merge.mjs'):
            archive.write(repo/'browser-reader'/name,name)
    (data/'tmp').mkdir(exist_ok=True)
    env={**os.environ,'DATABASE_URL':'sqlite:///'+(data/'demo.sqlite').as_posix(),
         'APP_ENV':'demo','AUTO_CREATE_TABLES':'true','SECRET_KEY':secrets.token_urlsafe(48),
         'MODEL_PATH':str(args.model.resolve()),'MODEL_METRICS_PATH':str(args.model.resolve().with_suffix('.json')),
         'CORS_ORIGINS':'http://127.0.0.1:5175,http://localhost:8082,http://127.0.0.1:8082','REDIS_URL':'','ELASTICSEARCH_URL':'',
         'FIREBASE_PROJECT_ID':'','SMTP_HOST':'','PYTHONPATH':str(backend),
         'PYTHONDONTWRITEBYTECODE':'1','PYTHONIOENCODING':'utf-8',
         'TEMP':str(data/'tmp'),'TMP':str(data/'tmp'),'BROWSER_TEMP_DIR':str(data/'tmp'),
         'NO_PROXY':'localhost,127.0.0.1','no_proxy':'localhost,127.0.0.1',
         'BROWSER_SCRAPING_ENABLED':'true','VITE_API_BASE_URL':'http://127.0.0.1:8012',
         'FRD_API_PROXY':'http://127.0.0.1:8012'}
    if args.chrome:env['BROWSER_BINARY']=str(args.chrome.resolve())
    if args.driver:env['BROWSER_DRIVER_PATH']=str(args.driver.resolve())
    children=[]
    flags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    try:
        children.append(subprocess.Popen([sys.executable,'-m','uvicorn','main:app','--host','127.0.0.1','--port','8012'],cwd=backend,env=env,creationflags=flags))
        children.append(subprocess.Popen([str(args.node),'node_modules/vite/bin/vite.js','--host','127.0.0.1','--port','5175','--strictPort'],cwd=repo/'frontend-web',env=env,creationflags=flags))
        if args.flutter_build:
            if not (args.flutter_build/'index.html').is_file():raise ValueError('Flutter web build is missing')
            children.append(subprocess.Popen([sys.executable,'-m','http.server','8082','--bind','127.0.0.1','--directory',str(args.flutter_build.resolve())],env=env,creationflags=flags))
        print('DEMO ONLY: http://127.0.0.1:5175 | API http://127.0.0.1:8012/docs',flush=True)
        if args.flutter_build:print('FLUTTER DEMO: http://127.0.0.1:8082',flush=True)
        print('Register a new demo account. Ctrl+C stops only the demo child processes.',flush=True)
        while all(p.poll() is None for p in children):time.sleep(1)
    except KeyboardInterrupt:pass
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=10)
                except subprocess.TimeoutExpired:child.kill();child.wait()


if __name__=='__main__':main()
