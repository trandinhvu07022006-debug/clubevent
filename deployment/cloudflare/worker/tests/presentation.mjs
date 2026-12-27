import test from 'node:test';
import assert from 'node:assert/strict';
import edge,{routeStatus} from '../src/presentation.ts';
const url='https://kmg-presentation-v7351.vudz.workers.dev';
for (const [path,method,type,expected] of [
 ['/demo/','GET','',200],['/static/js/kmg-chat.js','GET','',200],['/workspace/quan-tri/','GET','',200],
 ['/api/v1/','GET','',403],['/media/test.png','GET','',403],['/thumbnail/','GET','',403],
 ['/ve/thanhtoan/webhook/sepay/','POST','application/json',403],['/admin/','GET','',403],
 ['/__kmg_version__/','GET','',403],['/workspace/','POST','application/json',405],
 ['/taikhoan/dangnhap/','POST','multipart/form-data',415],['/taikhoan/dangnhap/','POST','application/x-www-form-urlencoded',200]
]) test(method+' '+path+' '+type,()=>assert.equal(routeStatus(new Request(url+path,{method,headers:{'Content-Type':type}})),expected));
test('private edge fails closed without active release or identity',async()=>{
 const req=new Request(url+'/demo/');const env={PUBLIC_HOST:new URL(url).host,ACCESS_TEAM:'demo.cloudflareaccess.com',ACCESS_AUD:'test',INVITED_EMAIL:'owner@example.invalid'};
 assert.equal((await edge.fetch(req,env)).status,503);
 assert.equal((await edge.fetch(req,{...env,MAINTENANCE:'0'})).status,403);
});
