const APP_ORIGIN = 'https://ronda.radargear.tech';
function json(res, status, message) {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(JSON.stringify({ error: message }));
}

function validateTarget(rawTarget) {
  if (!rawTarget) throw new Error('La URL del destino falta.');
  let target;
  try {
    target = new URL(rawTarget);
  } catch {
    throw new Error('La URL del destino no es válida.');
  }
  if (!['http:', 'https:'].includes(target.protocol)) {
    throw new Error('El gateway admite destinos HTTP y HTTPS.');
  }
  if (target.username || target.password) throw new Error('Quitá las credenciales de la URL y configuralas en Auth o Headers.');
  target.hash = '';
  return target;
}

async function readRequestBody(req) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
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
  const chunks = [];
  let size = 0;
  for await (const chunk of upstream.body) {
    const buffer = Buffer.from(chunk);
    size += buffer.length;
    chunks.push(buffer);
  }
  return Buffer.concat(chunks, size);
}

async function fetchUpstream(target, method, body, headers, followRedirects) {
  return fetch(target, {
    method,
    headers,
    body: ['GET', 'HEAD'].includes(method) ? undefined : body,
    redirect: followRedirects ? 'follow' : 'manual'
  });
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
    json(res, error.status || 502, error.message || 'No se pudo completar el request hacia la API.');
  }}

module.exports = handler;
module.exports.config = { api: { bodyParser: false }, maxDuration: 300 };
