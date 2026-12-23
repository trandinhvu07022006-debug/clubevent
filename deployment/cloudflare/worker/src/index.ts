import { offline } from "./offline.ts";

interface Environment {
  PUBLIC_HOST: string;
  VPC_SERVICE: { fetch(request: Request): Promise<Response> };
  MAINTENANCE?: string;
}

export default {
  async fetch(request: Request, env: Environment): Promise<Response> {
    const url = new URL(request.url);
    if (url.protocol !== "https:" || url.host !== env.PUBLIC_HOST) {
      return new Response(null, {status: 421});
    }
    if (url.pathname === "/__kmg_version__/") {
      return new Response(null, {status: 404, headers: {"Cache-Control": "no-store"}});
    }
    if (env.MAINTENANCE === "1") return offline(request);
    const headers = new Headers(request.headers);
    const hopHeaders = (headers.get("connection") || "").toLowerCase().split(",").map(v => v.trim());
    for (const key of [...headers.keys()]) {
      if (/^(cf-|x-forwarded-|forwarded$|host$|x-real-ip$|true-client-ip$|proxy-|connection$|keep-alive$|te$|trailer$|transfer-encoding$|upgrade$)/i.test(key) || hopHeaders.includes(key)) headers.delete(key);
    }
    headers.set("X-Forwarded-Proto", "https");
    const client = request.headers.get("CF-Connecting-IP");
    if (client) {
      headers.set("X-Real-IP", client);
      headers.set("X-Forwarded-For", client);
    }
    url.protocol = "http:";
    const options: RequestInit & {duplex: string} = {method: request.method, body: request.body, headers, redirect: "manual", duplex: "half"};
    let response: Response;
    try {
      response = await env.VPC_SERVICE.fetch(new Request(url, options));
    } catch {
      return offline(request);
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
};