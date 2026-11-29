import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../src/lib/api.js',import.meta.url),'utf8').replaceAll('import.meta.env', '({VITE_API_BASE_URL:"http://api.test",DEV:false})');
const {api}=await import('data:text/javascript;base64,'+Buffer.from(source).toString('base64'));

test('invalid login reports backend credentials error; protected 401 expires the session',async()=>{
  const originals={window:globalThis.window,localStorage:globalThis.localStorage,fetch:globalThis.fetch,CustomEvent:globalThis.CustomEvent};
  let cleared=0;
  globalThis.window={location:{origin:'http://web.test',pathname:'/login'},dispatchEvent(){}};
  globalThis.CustomEvent=class {constructor(type){this.type=type;}};
  globalThis.localStorage={getItem(){return 'SYNTHETIC';},removeItem(){cleared++;}};
  globalThis.fetch=async()=>new Response(JSON.stringify({detail:'Email hoặc mật khẩu không đúng'}),{status:401,headers:{'content-type':'application/json'}});
  try {
    await assert.rejects(api.post('/api/auth/login',{email:'synthetic@example.com',password:'invalid'}),/Email hoặc mật khẩu không đúng/);
    assert.equal(cleared,0);
    await assert.rejects(api.get('/api/auth/me'),/Phiên đăng nhập đã hết hạn/);
    assert.equal(cleared,2);
  } finally {Object.assign(globalThis,originals);}
});