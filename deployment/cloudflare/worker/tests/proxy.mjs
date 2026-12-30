import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.ts";

const host = "club.example";
const run = (request, fetch) => worker.fetch(request, {
  PUBLIC_HOST: host,
  VPC_SERVICE: { fetch },
});
const req = (path, options) => new Request("https://" + host + path, options);

test("multipart, authentication, query, redirect and cookies", async () => {
  const form = new FormData();
  form.set("file", new Blob(["music"]), "sample.txt");
  const request = req("/upload/?page=2", {
    method: "POST",
    body: form,
    headers: {
      "X-Forwarded-For": "fake",
      Cookie: "session=test",
      Authorization: "Bearer synthetic",
    },
  });
  const result = await run(request, async forwarded => {
    assert.equal(forwarded.url, "http://club.example/upload/?page=2");
    assert.equal(forwarded.method, "POST");
    const payload = await forwarded.formData();
    assert.equal(await payload.get("file").text(), "music");
    assert.equal(forwarded.headers.get("X-Forwarded-For"), null);
    assert.equal(forwarded.headers.get("Cookie"), "session=test");
    assert.equal(forwarded.headers.get("Authorization"), "Bearer synthetic");
    assert.equal(forwarded.redirect, "manual");
    return new Response(null, {
      status: 302,
      headers: [["Set-Cookie", "a=1"], ["Set-Cookie", "b=2"], ["Location", "/done"]],
    });
  });
  assert.equal(result.status, 302);
  assert.equal(result.headers.get("location"), "https://club.example/done");
  assert.deepEqual(result.headers.getSetCookie(), ["a=1", "b=2"]);
  assert.match(result.headers.get("cache-control"), /no-store/);
});

test("use edge address and HTTPS, discard supplied forwarding chain", async () => {
  const request = req("/event/?item=a&item=b", { headers: {
    "CF-Connecting-IP": "2001:db8::5",
    "X-Forwarded-For": "192.0.2.1",
    "X-Forwarded-Host": "invalid.example",
    "X-Forwarded-Proto": "http",
    Forwarded: "proto=http",
    "X-Real-IP": "192.0.2.2",
  }});
  const response = await run(request, forwarded => {
    assert.equal(forwarded.url, "http://club.example/event/?item=a&item=b");
    assert.equal(forwarded.headers.get("X-Forwarded-For"), "2001:db8::5");
    assert.equal(forwarded.headers.get("X-Real-IP"), "2001:db8::5");
    assert.equal(forwarded.headers.get("X-Forwarded-Proto"), "https");
    assert.equal(forwarded.headers.has("Forwarded"), false);
    assert.equal(forwarded.headers.has("X-Forwarded-Host"), false);
    return new Response("ok");
  });
  assert.equal(response.status, 200);
});

test("preserve application errors and security headers", async () => {
  for (const status of [400, 401, 403, 404, 409, 422, 429, 500, 503]) {
    const result = await run(req("/"), () => new Response("origin", {
      status, headers: {"Content-Security-Policy": "default-src 'self'"},
    }));
    assert.equal(result.status, status);
    assert.equal(await result.text(), "origin");
    assert.equal(result.headers.get("content-security-policy"), "default-src 'self'");
  }
});

test("interrupted writes are never retried", async () => {
  for (const method of ["POST", "PATCH", "PUT", "DELETE"]) {
    let calls = 0;
    const result = await run(req("/tickets/", {method, headers: {Accept: "text/html"}}), () => {
      calls++;
      throw new Error("disconnected after commit");
    });
    assert.equal(calls, 1);
    assert.equal(result.status, 503);
    assert.equal((await result.json()).error, "outcome_unknown");
  }
});

test("offline navigation and JSON APIs", async () => {
  for (const path of ["/events/1", "/api/v1/user", "/nested/api/chat"]) {
    const result = await run(req(path, {headers: {Accept: "text/html"}}), () => {
      throw new Error("origin offline");
    });
    assert.equal(result.status, 503);
    assert.equal(result.headers.get("cache-control"), "no-store");
    assert.equal(result.headers.get("retry-after"), "30");
    assert.match(result.headers.get("content-type"), path.includes("api") ? /json/ : /html/);
  }
});

test("maintenance does not contact the origin, HEAD has no body", async () => {
  let calls = 0;
  const result = await worker.fetch(req("/health/", {method: "HEAD"}), {
    PUBLIC_HOST: host, MAINTENANCE: "1",
    VPC_SERVICE: {fetch() { calls++; return new Response("unexpected"); }},
  });
  assert.equal(calls, 0);
  assert.equal(result.status, 503);
  assert.equal(result.body, null);
});

test("deny another host and offsite redirect", async () => {
  const wrongHost = await run(new Request("https://else.example/"), () => assert.fail());
  assert.equal(wrongHost.status, 421);
  for (const location of ["https://else.example", "//else.example", "javascript:void(0)"]) {
    const response = await run(req("/"), () => new Response(null, {
      status: 307, headers: {Location: location},
    }));
    assert.equal(response.status, 502);
  }
});

test("release diagnostics stay on the laptop", async () => {
  const response = await worker.fetch(req("/__kmg_version__/"), {
    PUBLIC_HOST: host,
    VPC_SERVICE: {fetch() { throw new Error("origin must not be called"); }},
  });
  assert.equal(response.status, 404);
  assert.equal(response.headers.get("cache-control"), "no-store");
});

test("deadline interrupts a stalled origin exactly once and a new GET recovers", async () => {
  for (const method of ["GET", "POST"]) {
    let attempts = 0;
    const result = await worker.fetch(req("/api/v1/status", {method}), {
      PUBLIC_HOST: host, ORIGIN_TIMEOUT_MS: "100",
      VPC_SERVICE: {fetch() { attempts++; return new Promise(() => {}); }},
    });
    assert.equal(attempts, 1);
    assert.equal(result.status, 503);
    assert.equal(result.headers.get("Retry-After"), "30");
    assert.equal((await result.json()).error, method === "GET" ? "origin_unavailable" : "outcome_unknown");
  }
  assert.equal((await run(req("/"), () => new Response("ready"))).status, 200);
});

test("version metadata stays local and invalid paths fail closed", async () => {
  for (const path of ["/health/version/", "/__kmg_version__", "/health/%76ersion/"]) {
    const response = await run(req(path), () => assert.fail());
    assert.equal(response.status, 404);
  }
  assert.equal((await run(req("/%zz"), () => assert.fail())).status, 400);
});

test("static, media and Unicode paths retain response metadata and session context", async () => {
  for (const path of ["/static/app.css", "/media/thumb.png", "/sukien/?q=âm+nhạc"]) {
    const request = req(path, {headers: {"X-CSRFToken": "synthetic", "User-Agent": "Mobile"}});
    const result = await run(request, incoming => {
      assert.equal(incoming.headers.get("X-CSRFToken"), "synthetic");
      assert.equal(incoming.headers.get("User-Agent"), "Mobile");
      assert.equal(new URL(incoming.url).search, new URL(request.url).search);
      return new Response("data", {headers: {"Content-Type": "application/octet-stream"}});
    });
    assert.equal(result.headers.get("Cache-Control"), "private, no-store");
    assert.equal(await result.text(), "data");
  }
});

test("application bad gateway is distinguishable from an interrupted transport", async () => {
  const response = await run(req("/"), () => new Response("upstream", {status: 502}));
  assert.equal(response.status, 502);
  assert.equal(await response.text(), "upstream");
});

test("a new opaque request ID correlates the response even on interruption", async () => {
  const ids = new Set();
  for (const down of [false, true]) {
    let id;
    const response = await run(req("/", {headers: {"X-Request-ID": "caller"}}), request => {
      id = request.headers.get("X-Request-ID");
      if (down) throw new Error("offline");
      return new Response("ok");
    });
    assert.match(id, /^[a-f0-9-]{36}$/);
    assert.equal(response.headers.get("X-Request-ID"), id);
    ids.add(id);
  }
  assert.equal(ids.size, 2);
});

test("streaming responses remain readable after headers", async () => {
  const {readable, writable} = new TransformStream();
  const response = await run(req("/stream/"), () => new Response(readable));
  const writer = writable.getWriter();
  const text = response.text();
  await writer.write(new TextEncoder().encode("KMG âm nhạc"));
  await writer.close();
  assert.equal(await text, "KMG âm nhạc");
});
