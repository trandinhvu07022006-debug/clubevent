// Fixed responses only. No filesystem, database or upstream access.
import http from "node:http";
http.createServer((req,res)=>{
  res.setHeader("Cache-Control","no-store");
  res.setHeader("X-KMG-Fixture","phase01");
  if(req.url === "/health/"){res.setHeader("Content-Type","application/json");res.end('{"ok":true}');return}
  if(req.url === "/redirect/"){res.writeHead(302,{Location:"/event/1","Set-Cookie":["one=1; Secure; HttpOnly","two=2; Secure"]});res.end();return}
  if(req.url === "/denied/"){res.writeHead(403);res.end("Forbidden");return}
  if(req.url === "/application-error/"){res.writeHead(500);res.end("Fixture application error");return}
  if(req.method!=="GET"&&req.method!=="HEAD"){res.writeHead(405);res.end();return}
  res.setHeader("Content-Type","text/plain; charset=utf-8");
  res.end("KMG • Môi trường thử nghiệm kết nối");
}).listen(19873,"127.0.0.1");