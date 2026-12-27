import { offline } from "./offline.ts";

interface Environment {
  PUBLIC_HOST: string;
  VPC_SERVICE: { fetch(request: Request): Promise<Response> };
  MAINTENANCE?: string;
  ORIGIN_TIMEOUT_MS?: string;
}

export default {
  async fetch(request: Request, env: Environment): Promise<Response> {
    // Replace caller-supplied identifiers before forwarding. Keep the same ID on transport errors.
    const requestId = crypto.randomUUID();
    const response = await proxy(request, env, requestId);
    response.headers.set("X-Request-ID", requestId);
    return response;
  }
};

async function proxy(request: Request, env: Environment, requestId: string): Promise<Response> {
  const url = new URL(request.url);
  if (url.protocol !== "https:" || url.host !== env.PUBLIC_HOST) {
    return new Response(null, {status: 421});
  }
  let path: string;
  try {
    path = decodeURIComponent(url.pathname).replace(/\/{2,}/g, "/");
  } catch {
    return new Response(null, {status: 400, headers: {"Cache-Control": "no-store"}});
  }
  if (/^\/(?:__kmg_version__|health\/version)\/?$/.test(path)) {
    return new Response(null, {status: 404, headers: {"Cache-Control": "no-store"}});
  }
  if (env.MAINTENANCE === "1") return offline(request);
  const headers = new Headers(request.headers);
  const hopHeaders = (headers.get("connection") || "").toLowerCase().split(",").map(v => v.trim());
  for (const key of [...headers.keys()]) {
    if (/^(cf-|x-forwarded-|forwarded$|host$|x-real-ip$|true-client-ip$|proxy-|connection$|keep-alive$|te$|trailer$|transfer-encoding$|upgrade$)/i.test(key) || hopHeaders.includes(key)) headers.delete(key);
  }
  headers.set("X-Request-ID", requestId);
  headers.set("X-Forwarded-Proto", "https");
  const client = request.headers.get("CF-Connecting-IP");
  if (client) {
    headers.set("X-Real-IP", client);
    headers.set("X-Forwarded-For", client);
  }
  url.protocol = "http:";
  const options: RequestInit & {duplex: string} = {method: request.method, body: request.body, headers, redirect: "manual", duplex: "half"};
  let response: Response;
  // Bound time to headers, leaving successful streaming responses intact.
  const configured = Number(env.ORIGIN_TIMEOUT_MS);
  const timeout = Number.isInteger(configured) && configured >= 100 && configured <= 120000
    ? configured : 60000;
  const controller = new AbortController();
  const deadline = setTimeout(() => controller.abort(), timeout);
  try {
    const expired = new Promise<never>((_, reject) => {
      controller.signal.addEventListener("abort", () => reject(new Error("Origin timeout")), {once: true});
    });
    const outbound = new Request(url, {...options, signal: controller.signal});
    response = await Promise.race([env.VPC_SERVICE.fetch(outbound), expired]);
  } catch {
    return offline(request);
  } finally {
    clearTimeout(deadline);
  }
  // Keep application errors visible. Only classify verified transport failures here.
  const result = new Response(response.body, response);
  result.headers.set("Cache-Control", "private, no-store");
  const location = result.headers.get("Location");
  if (location && response.status >= 300 && response.status < 400) {
    let destination: URL;
    try { destination = new URL(location, url); } catch { return new Response(null, {status: 502}); }
    if (destination.host !== env.PUBLIC_HOST || !["http:", "https:"].includes(destination.protocol) || destination.username || destination.password) return new Response(null, {status: 502});
    destination.protocol = "https:";
    result.headers.set("Location", destination.href);
  }
  return result;
}
