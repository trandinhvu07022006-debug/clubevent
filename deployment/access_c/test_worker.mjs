import test from "node:test";
import assert from "node:assert/strict";
import worker from "./worker.mjs";
const url="https://kmg.vudz.workers.dev/taikhoan/dangky/";
for (const profile of ["qa","online"]) {
  test("isolate session and CSRF for "+profile, async ()=>{
    const prefix=profile==="qa"?"__Host-kmg65qa_":"__Host-kmg_";
    const cookies=["__Host-kmg65qa_session=a","__Host-kmg_session=b","__Host-kmg65qa_csrf=c","__Host-kmg_csrf=d","other=0"];
    const expected=cookies.filter(c=>c.startsWith(prefix));
    let sent;
    const response=await worker.fetch(new Request(url,{headers:{Cookie:cookies.join("; ")}}),
      {KMG_DEMO_PROFILE:profile,FULL_APP:{fetch(req){
        sent=req.headers.get("Cookie");
        const headers=new Headers({"X-KMG-Application":"access-c"});
        for(const c of cookies) headers.append("Set-Cookie",c+"; Secure; Path=/");
        return new Response("ok",{headers});
      }}});
    assert.equal(response.status,200);
    assert.equal(sent,expected.join("; "));
    assert.deepEqual(response.headers.getSetCookie(),expected.map(c=>c+"; Secure; Path=/"));
  });
}
for (const method of ["GET","POST","HEAD"]) test("origin offline "+method,async()=>{
  let calls=0;
  const res=await worker.fetch(new Request(url,{method,headers:{Accept:"text/html"}}),
    {FULL_APP:{fetch(){calls++;throw Error("offline");}}});
  assert.equal(calls,1);
  assert.equal(res.status,503);
  assert.equal(res.headers.get("Retry-After"),"30");
  if(method==="HEAD") assert.equal(await res.text(),"");
  else assert.match(await res.text(),method==="POST"?/thao tác trùng/:/30 giây/);
});
