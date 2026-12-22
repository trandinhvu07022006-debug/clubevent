import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.ts";
const host="club.example";
const run=(request,fetch)=>worker.fetch(request,{PUBLIC_HOST:host,VPC_SERVICE:{fetch}});
const req=(path,options)=>new Request("https://"+host+path,options);
test("multipart, authentication, query, proxy headers and cookies",async()=>{
 const form=new FormData(); form.set("file",new Blob(["music"]),"sample.txt");
 const r=await run(req("/upload/?page=2",{method:"POST",body:form,headers:{"X-Forwarded-For":"fake","Cookie":"session=test","Authorization":"Bearer synthetic"}}),async q=>{
 assert.equal(q.url,"http://club.example/upload/?page=2"); assert.equal(q.method,"POST"); assert.equal(await (await q.formData()).get("file").text(),"music");
 assert.equal(q.headers.get("X-Forwarded-For"),null); assert.equal(q.headers.get("Cookie"),"session=test");assert.equal(q.headers.get("Authorization"),"Bearer synthetic");assert.equal(q.redirect,"manual");
 return new Response(null,{status:302,headers:[["Set-Cookie","a=1"],["Set-Cookie","b=2"],["Location","/done"]]});});
 assert.equal(r.status,302);assert.equal(r.headers.get("location"),"https://club.example/done");assert.equal(r.headers.getSetCookie().length,2);
});
test("preserve origin errors",async()=>{for(const status of [400,401,403,404,409,422,429,500,503])assert.equal((await run(req("/"),()=>new Response("origin",{status}))).status,status)});
test("interrupted transaction once",async()=>{let calls=0;const r=await run(req("/tickets/",{method:"POST",headers:{Accept:"text/html"}}),()=>{calls++;throw Error()});assert.equal(calls,1);assert.equal(r.status,503);assert.equal((await r.json()).error,"outcome_unknown")});
test("offline negotiation",async()=>{for(const path of ["/events/1","/api/v1/user","/nested/api/chat"]){const r=await run(req(path,{headers:{Accept:"text/html"}}),()=>{throw Error()});assert.equal(r.status,503);assert.equal(r.headers.get("cache-control"),"no-store");assert.match(r.headers.get("content-type"),path.includes("api")?/json/:/html/)}});
test("denies another host and offsite redirect",async()=>{assert.equal((await run(new Request("https://else.example/"),()=>assert.fail())).status,421);assert.equal((await run(req("/"),()=>Response.redirect("https://else.example"))).status,502)});