const APP_ORIGIN = 'https://ronda.radargear.tech';
const DEFAULT_ALLOWED_HOSTS = ['servicios-tst.lacaja.com.ar'];
const MAX_REQUEST_BYTES = 4 * 1024 * 1024;
const MAX_RESPONSE_BYTES = 4 * 1024 * 1024;
const REQUEST_TIMEOUT_MS = 8000;
const MAX_REDIRECTS = 5;

function allowedHosts() {
  const configured = (process.env.RONDA_PROXY_ALLOWED_HOSTS || '')
    .split(',')
    .map(host => host.trim().toLowerCase())
    .filter(Boolean);
  return new Set([...DEFAULT_ALLOWED_HOSTS, ...configured]);
}

function json(res, status, message) {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(JSON.stringify({ error: message }));
}

function validateTarget(rawTarget) {
  if (!rawTarget || rawTarget.length > 8192) throw new Error('La URL del destino falta o supera 8 KB.');
  let target;
  try {
    target = new URL(rawTarget);
  } catch {
    throw new Error('La URL del destino no es válida.');
  }
  if (target.protocol !== 'https:' || (target.port && target.port !== '443')) {
    throw new Error('El gateway solo admite destinos HTTPS en el puerto 443.');
  }
  if (target.username || target.password || target.hash) throw new Error('La URL no puede incluir credenciales ni fragmentos.');
  if (!allowedHosts().has(target.hostname.toLowerCase())) {
    throw new Error(`El host ${target.hostname} no está habilitado en el gateway de Ronda.`);
  }
  return target;
}

async function readRequestBody(req) {
  const declared = Number(req.headers['content-length'] || 0);
  if (declared > MAX_REQUEST_BYTES) throw Object.assign(new Error('El body supera el límite de 4 MiB.'), { status: 413 });
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_REQUEST_BYTES) throw Object.assign(new Error('El body supera el límite de 4 MiB.'), { status: 413 });
    chunks.push(chunk);
  }
  return size ? Buffer.concat(chunks, size) : undefined;
}

function forwardedRequestHeaders(req) {
  const blocked = new Set([
    'accept-encoding', 'connection', 'content-length', 'cookie', 'host',
    'keep-alive', 'origin', 'proxy-authenticate', 'proxy-authorization',
    'sec-fetch-dest', 'sec-fetch-mode', 'sec-fetch-site', 'sec-fetch-user',
    'te', 'trailer', 'transfer-encoding', 'upgrade', 'x-forwarded-for',
    'x-forwarded-host', 'x-forwarded-port', 'x-forwarded-proto',
    'x-ronda-follow-redirects', 'x-ronda-proxy-client',
    'x-ronda-target-cookie', 'x-ronda-target-url'
  ]);
  const headers = new Headers();
  for (const [name, value] of Object.entries(req.headers)) {
    const key = name.toLowerCase();
    if (blocked.has(key) || key.startsWith('x-vercel-') || value == null) continue;
    headers.set(name, Array.isArray(value) ? value.join(', ') : value);
  }
  const explicitCookie = req.headers['x-ronda-target-cookie'];
  if (explicitCookie) headers.set('Cookie', Array.isArray(explicitCookie) ? explicitCookie.join('; ') : explicitCookie);
  return headers;
}

function responseHeaders(res, upstream) {
  const blocked = new Set([
    'connection', 'content-encoding', 'content-length', 'keep-alive',
    'proxy-authenticate', 'proxy-authorization', 'set-cookie', 'te',
    'trailer', 'transfer-encoding', 'upgrade'
  ]);
  for (const [name, value] of upstream.headers) {
    if (!blocked.has(name.toLowerCase())) res.setHeader(name, value);
  }
}

async function readResponseBody(upstream) {
  if (!upstream.body) return Buffer.alloc(0);
  const reader = upstream.body.getReader();
  const chunks = [];
  let size = 0;
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    size += value.byteLength;
    if (size > MAX_RESPONSE_BYTES) {
      await reader.cancel();
      throw Object.assign(new Error('La respuesta supera el límite de 4 MiB del gateway.'), { status: 502 });
    }
    chunks.push(Buffer.from(value));
  }
  return Buffer.concat(chunks, size);
}

function redirectMethod(status, method) {
  if (status === 303 && method !== 'HEAD') return 'GET';
  if ((status === 301 || status === 302) && method === 'POST') return 'GET';
  return method;
}

async function fetchUpstream(target, method, body, headers, followRedirects) {
  const signal = AbortSignal.timeout(REQUEST_TIMEOUT_MS);
  let currentTarget = target;
  let currentMethod = method;
  let currentBody = body;
  for (let count = 0; ; count++) {
    const upstream = await fetch(currentTarget, {
      method: currentMethod,
      headers,
      body: ['GET', 'HEAD'].includes(currentMethod) ? undefined : currentBody,
      redirect: 'manual',
      signal
    });
    const location = upstream.headers.get('location');
    if (!followRedirects || ![301, 302, 303, 307, 308].includes(upstream.status) || !location) {
      return upstream;
    }
    if (count >= MAX_REDIRECTS) throw Object.assign(new Error('La API superó el límite de 5 redirects.'), { status: 502 });
    let nextTarget;
    try {
      nextTarget = validateTarget(new URL(location, currentTarget).href);
    } catch (error) {
      throw Object.assign(new Error(`Redirect bloqueado: ${error.message}`), { status: 502 });
    }
    if (nextTarget.origin !== currentTarget.origin) {
      headers.delete('Authorization');
      headers.delete('Cookie');
    }
    const nextMethod = redirectMethod(upstream.status, currentMethod);
    if (nextMethod !== currentMethod) {
      currentBody = undefined;
      for (const name of ['content-type', 'content-encoding', 'content-language', 'content-location', 'digest']) headers.delete(name);
    }
    currentTarget = nextTarget;
    currentMethod = nextMethod;
  }
}

async function handler(req, res) {
  const origin = req.headers.origin;
  const fetchSite = req.headers['sec-fetch-site'];
  const appClient = req.headers['x-ronda-proxy-client'] === 'ronda-web';
  if (req.headers.host !== new URL(APP_ORIGIN).host || (origin && origin !== APP_ORIGIN) || (fetchSite && fetchSite !== 'same-origin') || !appClient) {
    return json(res, 403, 'El gateway acepta requests iniciados desde Ronda en ronda.radargear.tech.');
  }
  const method = String(req.method || 'GET').toUpperCase();
  if (!['GET', 'HEAD', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS'].includes(method)) {
    return json(res, 405, 'El método no está habilitado en el gateway.');
  }
  let target;
  try {
    const rawTarget = typeof req.query?.url === 'string' ? req.query.url : req.headers['x-ronda-target-url'];
    target = validateTarget(Array.isArray(rawTarget) ? rawTarget[0] : rawTarget);
  } catch (error) {
    return json(res, 403, error.message);
  }
  let body;
  try {
    if (!['GET', 'HEAD'].includes(method)) body = await readRequestBody(req);
  } catch (error) {
    return json(res, error.status || 400, error.message);
  }
  try {
    const followRedirects = req.headers['x-ronda-follow-redirects'] !== 'false';
    const upstream = await fetchUpstream(target, method, body, forwardedRequestHeaders(req), followRedirects);
    const responseBody = method === 'HEAD' || [204, 304].includes(upstream.status)
      ? Buffer.alloc(0)
      : await readResponseBody(upstream);
    res.statusCode = upstream.status;
    res.setHeader('Cache-Control', 'no-store');
    responseHeaders(res, upstream);
    res.end(responseBody);
  } catch (error) {
    json(res, error.status || (error.name === 'TimeoutError' ? 504 : 502), error.name === 'TimeoutError'
      ? 'La API tardó más de 8 segundos en responder.'
      : error.message || 'No se pudo completar el request hacia la API.');
  }
}

module.exports = handler;
module.exports.config = { api: { bodyParser: false }, maxDuration: 10 };
