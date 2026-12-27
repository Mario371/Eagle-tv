/* Eagle TV "watching now" counter (build 230, Ed 2026-12-26).
   Privacy: no cookies, IP addresses are never read or stored,
   no personal data. The player sends a random session id kept
   only in page memory plus a hash of the channel name. Entries
   live in isolate memory + Cache API and expire after 75s.
   Counts are approximate (per Cloudflare location) — honest
   small numbers, not exact audience measurement. */
const mem = globalThis.__eagleStatsMem || (globalThis.__eagleStatsMem = new Map());
const TTL = 75 * 1000;
const KEY = 'https://eagle-stats.internal/presence';
function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' }
  });
}
export async function onRequestOptions() {
  return new Response(null, { headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST,OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type' } });
}
async function load() {
  const now = Date.now();
  try {
    const hit = await caches.default.match(KEY);
    if (hit) {
      const obj = await hit.json();
      for (const id of Object.keys(obj)) {
        const e = obj[id];
        if (e && now - e.ts < TTL && !mem.has(id)) mem.set(id, e);
      }
    }
  } catch (e) { /* memory copy still serves this isolate */ }
  for (const [id, e] of mem) if (now - e.ts >= TTL) mem.delete(id);
}
async function save() {
  try {
    const obj = {};
    for (const [id, e] of mem) obj[id] = e;
    await caches.default.put(KEY, new Response(JSON.stringify(obj), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=120' }
    }));
  } catch (e) { /* memory copy still serves this isolate */ }
}
export async function onRequestPost(context) {
  let body;
  try { body = await context.request.json(); } catch (e) { return json({ error: 'bad json' }, 400); }
  if (!body || typeof body !== 'object') return json({ error: 'bad json' }, 400);
  const id = String(body.id || '');
  const ch = String(body.ch || 'none');
  if (!/^[a-f0-9]{16,64}$/.test(id)) return json({ error: 'bad id' }, 400);
  if (!/^[a-z0-9]{1,64}$/.test(ch)) return json({ error: 'bad channel' }, 400);
  await load();
  if (mem.size < 5000 || mem.has(id)) mem.set(id, { ch, ts: Date.now() });
  await save();
  let channel = 0;
  if (ch !== 'none') for (const e of mem.values()) if (e.ch === ch) channel++;
  return json({ channel, total: mem.size });
}
