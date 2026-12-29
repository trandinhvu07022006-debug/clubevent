import manifest from "./routes.json" with {type:"json"};
const host="kmg.vudz.workers.dev";
const assets=new Set(manifest.assets);
const exact=new Set(manifest.routes.filter(s=>!s.includes("<")).map(s=>"/"+s));
const dynamic=manifest.routes.filter(s=>s.includes("<")).map(s=>new RegExp("^/"+s.replaceAll(".","\\.").replace(/<int:\w+>/g,"[0-9]+").replace(/<slug:\w+>/g,"[A-Za-z0-9_-]+").replace(/<(?:str:)?\w+>/g,"[A-Za-z0-9_.:-]+")+"$"));
function unavailable(req,id){
  const headers={"Cache-Control":"private, no-store","X-Request-ID":id,"Retry-After":"30"};
  if(req.method==="HEAD" || !req.headers.get("Accept")?.includes("text/html"))
    return new Response(null,{status:503,headers});
  const hint=req.method==="GET" ? "Vui lòng thử lại sau 30 giây." :
    "Chưa xác định được kết quả yêu cầu. Hãy kiểm tra trạng thái trước khi gửi lại để tránh thao tác trùng.";
  headers["Content-Type"]="text/html; charset=utf-8";
  headers["Content-Security-Policy"]="default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'";
  return new Response(`<!doctype html><html lang="vi"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>KMG · Tạm mất kết nối</title>
    <style>body{font:18px/1.6 system-ui;color:#163932;max-width:36em;margin:12vh auto;padding:1rem}a{color:#146852}</style>
    <main><strong>KMG Club</strong><h1>Tạm mất kết nối</h1><p>${hint}</p><a href="/">Về trang chủ</a><p><small>Mã yêu cầu ${id}</small></p></main></html>`,{status:503,headers});
}
export default {
 async fetch(req,env){
  const id=crypto.randomUUID(),url=new URL(req.url),path=url.pathname;
  const reject=status=>new Response(null,{status,headers:{"X-Request-ID":id,"Cache-Control":"private, no-store"}});
  if(url.origin!=="https://"+host)return reject(421);
  if(path==="/troly/huan-luyen/")return new Response(req.method==="HEAD"?null:"\ufeff<!doctype html>\n<html lang=\"vi\">\n<head>\n  <meta charset=\"utf-8\">\n  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n  <title>Ch\u1ee9c n\u0103ng gi\u1edbi h\u1ea1n \u00b7 KMG</title>\n</head>\n<body>\n  <main>\n    <h1>Ch\u1ee9c n\u0103ng n\u00e0y b\u1ecb gi\u1edbi h\u1ea1n tr\u00ean b\u1ea3n demo</h1>\n    <p>Ch\u1ecdn trang ch\u1ee7 ho\u1eb7c l\u1ecbch s\u1ef1 ki\u1ec7n \u0111\u1ec3 ti\u1ebfp t\u1ee5c.</p>\n    <nav aria-label=\"\u0110i\u1ec1u h\u01b0\u1edbng\"><a href=\"/\">Trang ch\u1ee7</a> \u00b7 <a href=\"/lich/\">L\u1ecbch s\u1ef1 ki\u1ec7n</a></nav>\n  </main>\n</body>\n</html>\n",{status:403,headers:{"Content-Type":"text/html; charset=utf-8","Cache-Control":"no-store","Content-Security-Policy":"default-src 'none'; frame-ancestors 'none'","X-Request-ID":id}});
  const cookie=env.KMG_DEMO_PROFILE==="qa" ? /^__Host-kmg65qa_(session|csrf)=/ : /^__Host-kmg_(session|csrf)=/;
  const asset=assets.has(path);
  if(!asset && !exact.has(path) && !dynamic.some(re=>re.test(path)))return reject(404);
  if(!["HEAD","GET"].includes(req.method)){
   if(asset||!["POST","PUT","PATCH","DELETE","OPTIONS"].includes(req.method))return reject(405);
   if(Number(req.headers.get("Content-Length"))>2097152)return reject(413);
   const type=req.headers.get("Content-Type")?.split(";")[0].toLowerCase();
   if(type&&!["application/x-www-form-urlencoded","application/json","multipart/form-data"].includes(type))return reject(415);
  }
  const headers=new Headers({"X-Request-ID":id,"X-KMG-Client":req.headers.get("CF-Connecting-IP")||"127.0.0.1"});
  for(const k of ["Accept","Accept-Language","User-Agent","Origin","Referer","Content-Type","X-CSRFToken","X-Requested-With","HX-Request","Idempotency-Key","If-None-Match","If-Modified-Since","Range"]){
   if(req.headers.has(k))headers.set(k,req.headers.get(k));
  }
  if(!asset){
   const pairs=(req.headers.get("Cookie")||"").split(";").map(s=>s.trim()).filter(s=>cookie.test(s));
   if(pairs.length)headers.set("Cookie",pairs.join("; "));
  }
  url.protocol="http:";
  let upstream;
  try {
   upstream=await env.FULL_APP.fetch(new Request(url,{method:req.method,body:req.body,headers,redirect:"manual",signal:AbortSignal.timeout(45000),duplex:"half"}));
  }catch{return unavailable(req,id)}
  if(upstream.headers.get("X-KMG-Application")!=="access-c")return unavailable(req,id);
  const out=new Headers(upstream.headers);
  out.delete("X-KMG-Application");out.delete("Set-Cookie");out.delete("Server");
  for(const value of (upstream.headers.getSetCookie?.() ?? upstream.headers.getAll("Set-Cookie"))){
   if(cookie.test(value)&&!asset){
    if(!/;\s*Secure(?:;|$)/i.test(value)||/;\s*Domain=/i.test(value))return reject(502);
    out.append("Set-Cookie",value);
   }
  }
  if(out.has("Location")){
   let dest;
   try{dest=new URL(out.get("Location"),url)}catch{return reject(502)}
   if(dest.host!==host||!["http:","https:"].includes(dest.protocol)||dest.username||dest.password)return reject(502);
   dest.protocol="https:";
   out.set("Location",dest.href);
  }
  out.set("Cache-Control",asset&&upstream.status===200?"public, max-age=3600":"private, no-store");
  out.set("X-Request-ID",id);out.set("X-KMG-Trace",id);
  out.set("Referrer-Policy","same-origin");
  out.set("X-Content-Type-Options","nosniff");
  return new Response(upstream.body,{status:upstream.status,headers:out});
 }
};

