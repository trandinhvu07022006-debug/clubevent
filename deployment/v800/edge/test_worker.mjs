import assert from "node:assert/strict";
import {test} from "node:test";
import worker from "./worker.mjs";

const HOST = "https://kmg-v8.vudz.workers.dev";
function app(headers = {}, status = 200, body = "ok") {
  const seen = [];
  return {seen, APP: {fetch: async req => {
    seen.push(req);
    const h = new Headers({"X-KMG-Application": "v800"});
    for (const [k, v] of Object.entries(headers)) for (const x of [v].flat()) h.append(k, x);
    return new Response(status === 302 ? null : body, {status, headers: h});
  }}};
}

test("gives the app the real client address and nothing a visitor can forge", async () => {
  const env = app();
  await worker.fetch(new Request(HOST + "/", {headers: {"CF-Connecting-IP": "203.0.113.9", "X-KMG-Client": "127.0.0.1",
    "X-Forwarded-For": "127.0.0.1", "Cookie": "a=1; __Host-kmgv8_session=s"}}), env);
  const got = env.seen[0].headers;
  assert.equal(got.get("X-KMG-Client"), "203.0.113.9");
  assert.equal(got.get("X-Forwarded-For"), null);
  assert.equal(got.get("Cookie"), "__Host-kmgv8_session=s");
});

test("internal paths and other hosts never reach the app", async () => {
  const env = app();
  assert.equal((await worker.fetch(new Request(HOST + "/__v800__/"), env)).status, 404);
  assert.equal((await worker.fetch(new Request("https://kmg.vudz.workers.dev/"), env)).status, 421);
  assert.equal((await worker.fetch(new Request(HOST + "/", {headers: {"Content-Length": "99999999"}}), env)).status, 413);
  assert.equal(env.seen.length, 0);
});

test("a stopped or foreign origin gives a readable 503", async () => {
  const down = {APP: {fetch: async () => { throw new Error("x"); }}};
  const foreign = {APP: {fetch: async () => new Response("other program")}};
  for (const env of [down, foreign]) {
    const res = await worker.fetch(new Request(HOST + "/", {headers: {Accept: "text/html"}}), env);
    assert.equal(res.status, 503);
    assert.match(await res.text(), /Tạm mất kết nối/);
  }
});

test("redirects stay on this site and only own cookies come back", async () => {
  const ok = await worker.fetch(new Request(HOST + "/a/"), app({Location: "/b/", "Set-Cookie":
    ["__Host-kmgv8_csrf=1; Secure; Path=/", "other=1"]}, 302));
  assert.equal(ok.headers.get("Location"), HOST + "/b/");
  assert.deepEqual(ok.headers.getSetCookie(), ["__Host-kmgv8_csrf=1; Secure; Path=/"]);
  assert.equal(ok.headers.get("X-KMG-Application"), null);
  const bad = await worker.fetch(new Request(HOST + "/a/"), app({Location: "https://evil.example/"}, 302));
  assert.equal(bad.status, 502);
});
