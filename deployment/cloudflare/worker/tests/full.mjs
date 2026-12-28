import test from 'node:test';
import assert from 'node:assert/strict';
import edge, {routeStatus} from '../src/full.ts';
const root='https://kmg-presentation-v7351.vudz.workers.dev';
for (const [path,method,status] of [
  ['/','GET',200],['/demo/','GET',200],['/lich/?month=12','GET',200],
  ['/sukien/3/sua/','POST',200],['/workspace/cong-viec/','POST',200],
  ['/api/v1/messages/conversations/1/messages/','POST',200],
  ['/ve/thanhtoan/webhook/sepay/','POST',404],['/admin/','GET',404],
  ['/troly/music-coach/phan-tich/','POST',404],['/static/a.css','POST',405],
  ['/unknown/','GET',404],['/media/x.jpg','GET',404]
]) test(method+' '+path,()=>assert.equal(routeStatus(new Request(root+path,{method})),status));
test('requires Access assertion',async()=>{
  const response=await edge.fetch(new Request(root),{PUBLIC_HOST:new URL(root).host,
    MAINTENANCE:'0',ACCESS_TEAM:'test.cloudflareaccess.com',ACCESS_AUD:'demo',INVITED_EMAIL:'demo@example.invalid'});
  assert.equal(response.status,403);
});
