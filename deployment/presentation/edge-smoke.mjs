// Exercise the real Worker with a local stand-in for the remote VPC binding.
import assert from 'node:assert/strict';
import worker from '../cloudflare/worker/src/index.ts';
const PUBLIC_HOST='kmg-presentation-v7351.vudz.workers.dev';
const VPC_SERVICE={async fetch(req) {
  const url=new URL(req.url);
  const headers=new Headers(req.headers);
  headers.set('Host', PUBLIC_HOST);
  return fetch('http://127.0.0.1:19851'+url.pathname+url.search,
    {method:req.method,headers,redirect:'manual'});
}};
const offline=process.argv.includes('--offline');
for(const [path,expected] of offline ? [['/demo/',503]] : [['/demo/',200],['/demo/status/',200],['/admin/',403],['/ve/thanhtoan/webhook/sepay/',403],['/__kmg_version__/',404]]){
  const res=await worker.fetch(new Request('https://'+PUBLIC_HOST+path),{PUBLIC_HOST,VPC_SERVICE});
  assert.equal(res.status,expected,path);
  assert.ok(res.headers.get('X-Request-ID'));
  if(path==='/demo/status/')assert.equal((await res.json()).version,'V7.3.5.1');
  console.log(path,res.status);
}
