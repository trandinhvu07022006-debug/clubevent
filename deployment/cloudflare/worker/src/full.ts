import { createRemoteJWKSet, jwtVerify } from 'jose';
import origin from './index.ts';

const host = 'kmg-presentation-v7351.vudz.workers.dev';
import paths from './full-paths.json' with { type: 'json' };

const routes = paths.map(path => new RegExp('^/' + path
  .replaceAll('.', '\\.')
  .replace(/<int:\w+>/g, '[0-9]+')
  .replace(/<slug:\w+>/g, '[A-Za-z0-9_-]+')
  .replace(/<(?:str:)?\w+>/g, '[A-Za-z0-9_.:-]+') + '$'));
const jwks = new Map<string, ReturnType<typeof createRemoteJWKSet>>();
export function routeStatus(request: Request): number {
  const url = new URL(request.url);
  if (url.protocol !== 'https:' || url.host !== host) return 421;
  const path = url.pathname;
  const asset = /^\/static\/(?:[A-Za-z0-9_-]+\/)*[A-Za-z0-9_.-]+\.(?:css|js|woff2?|ttf|png|svg|ico|webp|jpe?g|gif|json|map)$/i.test(path);
  if (!asset && !routes.some(route => route.test(path))) return 404;
  if (['HEAD','GET'].includes(request.method)) return 200;
  if (asset || !['POST','PUT','PATCH','DELETE','OPTIONS'].includes(request.method)) return 405;
  if (Number(request.headers.get('content-length')) > 2097152) return 413;
  const type = request.headers.get('content-type')?.split(';')[0].trim().toLowerCase();
  return !type || ['application/x-www-form-urlencoded','application/json','multipart/form-data'].includes(type) ? 200 : 415;
}
type Env = Parameters<typeof origin.fetch>[1] & { ACCESS_TEAM?: string; ACCESS_AUD?: string; INVITED_EMAIL?: string };
export default {
  async fetch(request: Request, env: Env) {
    const deny = (status: number) => new Response(null,{status,headers:{'Cache-Control':'private, no-store'}});
    const code=routeStatus(request);
    if (code !== 200) return deny(code);
    if (env.MAINTENANCE !== '0') return deny(503);
    if (env.PUBLIC_HOST !== host || !env.ACCESS_TEAM || !/^[a-z0-9-]+\.cloudflareaccess\.com$/.test(env.ACCESS_TEAM)
        || !env.ACCESS_AUD || !env.INVITED_EMAIL) return deny(503);
    const token=request.headers.get('Cf-Access-Jwt-Assertion');
    if (!token) return deny(403);
    const issuer='https://'+env.ACCESS_TEAM;
    if (!jwks.has(issuer)) jwks.set(issuer,createRemoteJWKSet(new URL(issuer+'/cdn-cgi/access/certs')));
    try {
      const {payload}=await jwtVerify(token,jwks.get(issuer)!,{issuer,audience:env.ACCESS_AUD,algorithms:['RS256'],requiredClaims:['exp','email','sub']});
      if (typeof payload.email !== 'string' || payload.email.toLowerCase() !== env.INVITED_EMAIL.toLowerCase()) return deny(403);
    } catch { return deny(403); }
    const headers = new Headers(request.headers);
    const cookies = (headers.get('Cookie') || '').split(';').map(c => c.trim()).filter(c => /^(kmggreen_session|kmggreen_csrf)=/.test(c));
    headers.delete('Authorization');
    headers.delete('Cookie');
    if (cookies.length) headers.set('Cookie',cookies.join('; '));
    return origin.fetch(new Request(request,{headers}),env);
  }
};


