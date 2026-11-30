const MODEL = process.env.GEMINI_MODEL || 'gemini-flash-latest';
const APP_ORIGIN = 'https://ronda.radargear.tech';
const requestsByIp = new Map();
let lastRateLimitCleanup = 0;

function respond(res, status, payload) {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(JSON.stringify(payload));
}

module.exports = async function gemini(req, res) {
  if (req.method !== 'POST') return respond(res, 405, { error: 'Usá POST para enviar un mensaje.' });
  const origin = req.headers.origin;
  if (!origin || origin !== APP_ORIGIN || req.headers.host !== new URL(APP_ORIGIN).host) {
    return respond(res, 403, { error: 'El chat está disponible desde ronda.radargear.tech.' });
  }
  if (!process.env.GEMINI_API_KEY) return respond(res, 503, { error: 'El chat aún no está configurado. Falta definir GEMINI_API_KEY en el servidor.' });

  let body = req.body;
  if (typeof body === 'string') {
    try { body = JSON.parse(body); } catch { return respond(res, 400, { error: 'El mensaje no tiene un formato válido.' }); }
  }
  const message = typeof body?.message === 'string' ? body.message.trim() : '';
  if (!message || message.length > 4000) return respond(res, 400, { error: 'El mensaje debe tener entre 1 y 4000 caracteres.' });
  const history = Array.isArray(body?.history) ? body.history.slice(-12).flatMap(item => {
    const role = item?.role === 'model' ? 'model' : item?.role === 'user' ? 'user' : '';
    const text = typeof item?.text === 'string' ? item.text.trim().slice(0, 4000) : '';
    return role && text ? [{ role, parts: [{ text }] }] : [];
  }) : [];

  const now = Date.now();
  if (now - lastRateLimitCleanup > 60_000) {
    for (const [ip, entry] of requestsByIp) if (now - entry.startedAt > 60_000) requestsByIp.delete(ip);
    lastRateLimitCleanup = now;
  }
  const ip = String(req.headers['x-forwarded-for'] || 'unknown').split(',')[0].trim();
  const rate = requestsByIp.get(ip) || { startedAt: now, count: 0 };
  if (now - rate.startedAt >= 60_000) { rate.startedAt = now; rate.count = 0; }
  if (rate.count >= 20) return respond(res, 429, { error: 'Llegaste al límite de 20 mensajes por minuto. Esperá un momento y volvé a intentar.' });
  rate.count += 1;
  requestsByIp.set(ip, rate);

  try {
    const upstream = await fetch(`https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(MODEL)}:generateContent`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'x-goog-api-key': process.env.GEMINI_API_KEY },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: 'Sos el asistente integrado de Ronda, un cliente para crear y ejecutar solicitudes HTTP. Respondé en español salvo que el usuario escriba en otro idioma. No afirmes que podés ver el espacio de trabajo: solo recibís los mensajes de esta conversación.' }] },
        contents: [...history, { role: 'user', parts: [{ text: message }] }],
        generationConfig: { maxOutputTokens: 1200 }
      }),
      signal: AbortSignal.timeout(45000)
    });
    const result = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      const message = upstream.status === 429 ? 'Gemini alcanzó el límite de uso. Probá de nuevo más tarde.' : 'Gemini no pudo responder. Revisá la configuración del servicio e intentá de nuevo.';
      return respond(res, upstream.status === 429 ? 429 : 502, { error: message });
    }
    const answer = result.candidates?.[0]?.content?.parts?.map(part => part.text || '').join('').trim();
    if (!answer) return respond(res, 502, { error: 'Gemini devolvió una respuesta vacía. Probá con otro mensaje.' });
    return respond(res, 200, { answer });
  } catch {
    return respond(res, 502, { error: 'No se pudo conectar con Gemini. Revisá tu conexión e intentá de nuevo.' });
  }
};
