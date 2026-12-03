"""Serve the existing API, React build and optional Flutter build together."""
from pathlib import Path
import os
import socket
import sys

root=Path(__file__).resolve().parents[1]
backend=root/'backend-api/backend'
sys.path.insert(0,str(backend))
os.chdir(backend)
from dotenv import load_dotenv
load_dotenv(backend/'.env')
from main import app
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

dist=root/'frontend-web/dist'
if not (dist/'index.html').is_file():raise SystemExit('Build React first: cd frontend-web && npm ci && npm run build')
app.mount('/assets',StaticFiles(directory=dist/'assets'),name='market-assets')
mobile=root/'frontend_mobile/build/web'
if (mobile/'index.html').is_file():app.mount('/mobile',StaticFiles(directory=mobile,html=True),name='flutter-mobile')
def frontend():return FileResponse(dist/'index.html')
app.router.routes[:]=[route for route in app.router.routes if getattr(route,'path',None)!='/']
for path in ('/','/marketplace','/marketplace/{path:path}','/login','/register','/forgot-password','/reset-password','/account','/users','/workspace','/products','/reviews','/review-check','/history','/text-history','/help','/notifications','/result'):
    app.add_api_route(path,frontend,methods=['GET'],include_in_schema=False)
for filename in ('browser-reader.zip','browser-reader-guide.html','favicon.svg','icons.svg','review-import.example.json','review-import.example.csv'):
    def asset(name=filename):return FileResponse(dist/name)
    app.add_api_route('/'+filename,asset,methods=['GET'],include_in_schema=False)
listener=socket.socket()
if hasattr(socket,'SO_EXCLUSIVEADDRUSE'):listener.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
requested=int(sys.argv[1]) if len(sys.argv)>1 else 5208
try:listener.bind(('127.0.0.1',requested))
except OSError as failure:
    if failure.errno not in (98,48,10048,10013):raise
    listener.bind(('127.0.0.1',0))
listener.listen(2048)
port=listener.getsockname()[1]
os.environ['VERIFICATION_BASE_URL']=f'http://127.0.0.1:{port}'
print(f'Marketplace: http://127.0.0.1:{port}/marketplace',flush=True)
if (mobile/'index.html').is_file():print(f'Flutter mobile: http://127.0.0.1:{port}/mobile/',flush=True)
import uvicorn
uvicorn.Server(uvicorn.Config(app,loop='asyncio',http='h11')).run(sockets=[listener])
