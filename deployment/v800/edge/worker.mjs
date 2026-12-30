// Cầu nối HTTPS từ Internet tới bản trình diễn V8 trên máy của Câu lạc bộ, qua VPC Service và Tunnel.
const HOST = "kmg-v8.vudz.workers.dev";
const MAX_BODY = 25 * 1024 * 1024;
const OWN_COOKIE = /^__Host-kmgv8_(session|csrf)=/;
const FORWARDED = ["Accept", "Accept-Language", "User-Agent", "Origin", "Referer", "Content-Type", "X-CSRFToken",
  "X-Requested-With", "X-KMG-Actor", "If-None-Match", "If-Modified-Since", "Range"];

function unavailable(req, id) {
  const headers = {"Cache-Control": "no-store", "X-Request-ID": id, "Retry-After": "30"};
  if (req.method === "HEAD" || !req.headers.get("Accept")?.includes("text/html")) {
    return new Response(null, {status: 503, headers});
  }
  const hint = req.method === "GET" ? "Vui lòng thử lại sau ít phút." :
    "Chưa rõ yêu cầu vừa rồi đã được ghi nhận hay chưa. Hãy xem lại trạng thái trước khi gửi lần nữa.";
  headers["Content-Type"] = "text/html; charset=utf-8";
  headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'";
  return new Response(`<!doctype html><html lang="vi"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>KMG · Tạm mất kết nối</title>
<style>body{font:18px/1.6 system-ui;background:#14161f;color:#e8eaf6;max-width:36em;margin:12vh auto;padding:1rem}a{color:#9db0ff}</style>
<main><strong>KMG Club</strong><h1>Tạm mất kết nối</h1><p>${hint}</p><a href="/">Về trang chủ</a>
<p><small>Mã yêu cầu ${id}</small></p></main></html>`, {status: 503, headers});
}

export default {
  async fetch(req, env) {
    const id = crypto.randomUUID(), url = new URL(req.url);
    const reject = status => new Response(null, {status, headers: {"X-Request-ID": id, "Cache-Control": "no-store"}});
    if (url.host !== HOST) return reject(421);
    if (url.protocol !== "https:") {
      return new Response(null, {status: 301, headers: {Location: `https://${HOST}${url.pathname}${url.search}`}});
    }
    if (url.pathname.startsWith("/__")) return reject(404);
    if (!["GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"].includes(req.method)) return reject(405);
    if (Number(req.headers.get("Content-Length")) > MAX_BODY) return reject(413);
    const isStatic = url.pathname.startsWith("/static/");

    // Chỉ chuyển những header ứng dụng cần. Địa chỉ khách do Cloudflare cung cấp, không lấy từ phía khách.
    const headers = new Headers({"X-Request-ID": id, "X-KMG-Client": req.headers.get("CF-Connecting-IP") || "0.0.0.0"});
    for (const name of FORWARDED) if (req.headers.has(name)) headers.set(name, req.headers.get(name));
    if (!isStatic) {
      const cookies = (req.headers.get("Cookie") || "").split(";").map(c => c.trim()).filter(c => OWN_COOKIE.test(c));
      if (cookies.length) headers.set("Cookie", cookies.join("; "));
    }
    url.protocol = "http:";
    let upstream;
    try {
      upstream = await env.APP.fetch(new Request(url, {method: req.method, body: req.body, headers, redirect: "manual",
        signal: AbortSignal.timeout(60000), duplex: "half"}));
    } catch { return unavailable(req, id); }
    if (upstream.headers.get("X-KMG-Application") !== "v800") return unavailable(req, id);

    const out = new Headers(upstream.headers);
    for (const name of ["X-KMG-Application", "Server", "Set-Cookie"]) out.delete(name);
    if (!isStatic) {
      for (const cookie of upstream.headers.getSetCookie()) if (OWN_COOKIE.test(cookie)) out.append("Set-Cookie", cookie);
    }
    if (out.has("Location")) {
      let target;
      try { target = new URL(out.get("Location"), url); } catch { return reject(502); }
      if (target.host !== HOST || !["http:", "https:"].includes(target.protocol)) return reject(502);
      target.protocol = "https:";
      out.set("Location", target.href);
    }
    if (!isStatic && !out.has("Cache-Control")) out.set("Cache-Control", "private, no-store");
    out.set("X-Request-ID", id);
    out.set("X-Robots-Tag", "noindex, nofollow");
    return new Response(upstream.body, {status: upstream.status, headers: out});
  }
};
