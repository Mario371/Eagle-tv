/* Eagle TV phone-remote relay (build 200, Ed 2026-12-26).
   Free polling relay in a Pages Function — no Durable Object
   binding, no dashboard tap, no payment. Session state lives in
   the isolate memory + Cache API (same-colo; phone and TV at
   home normally share a colo). Only button/cursor/search-text
   commands travel; no personal data. Code expires in 5 minutes
   unpaired; paired session expires after 30 min without a
   command. Normal TV remote is untouched — phone is extra. */
const mem = globalThis.__eagleRemoteMem || (globalThis.__eagleRemoteMem = new Map());
const CODE_TTL = 5 * 60 * 1000;
const IDLE_TTL = 30 * 60 * 1000;
function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' }
  });
}
export async function onRequestOptions() {
  return new Response(null, { headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Methods': 'POST,OPTIONS', 'Access-Control-Allow-Headers': 'Content-Type' } });
}
function key(code) { return 'https://eagle-remote.internal/s/' + code; }
async function load(code) {
  const now = Date.now();
  let s = mem.get(code) || null;
  if (!s) {
    try {
      const hit = await caches.default.match(key(code));
      if (hit) s = await hit.json();
    } catch (e) { /* cache unavailable */ }
  }
  if (s) {
    const dead = (!s.paired && now - s.created > CODE_TTL) ||
      (s.paired && now - (s.lastCmd || s.created) > IDLE_TTL);
    if (dead) { await drop(code); return null; }
    mem.set(code, s);
  }
  return s;
}
async function save(code, s) {
  mem.set(code, s);
  try {
    await caches.default.put(key(code), new Response(JSON.stringify(s), {
      headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=1800' }
    }));
  } catch (e) { /* memory copy still serves this isolate */ }
}
async function drop(code) {
  mem.delete(code);
  try { await caches.default.delete(key(code)); } catch (e) {}
}
const ALLOWED = new Set(['up','down','left','right','ok','back','home','chup','chdown','volup','voldown','mute','playpause','search','cursor','click','scroll','disconnect','ping']);
function cleanCmd(c) {
  if (!c || typeof c !== 'object' || !ALLOWED.has(c.t)) return null;
  const out = { t: c.t };
  if (c.t === 'search') out.text = String(c.text || '').slice(0, 100);
  if (c.t === 'cursor' || c.t === 'scroll') {
    out.dx = Math.max(-2000, Math.min(2000, +c.dx || 0));
    out.dy = Math.max(-2000, Math.min(2000, +c.dy || 0));
  }
  return out;
}
export async function onRequestPost(context) {
  let body;
  try { body = await context.request.json(); } catch (e) { return json({ error: 'bad json' }, 400); }
  if (!body || typeof body !== 'object') return json({ error: 'bad json' }, 400);
  const action = body.action;
  const code = String(body.code || '');
  if (!/^\d{6}$/.test(code)) return json({ error: 'bad code' }, 400);
  const now = Date.now();

  if (action === 'create') {
    const token = String(body.token || '');
    if (!/^[a-f0-9]{32,64}$/.test(token)) return json({ error: 'bad token' }, 400);
    const existing = await load(code);
    if (existing && existing.token !== token) return json({ error: 'code in use, retry' }, 409);
    const s = existing || { token, created: now, paired: false, lastCmd: now, seq: 0, cmds: [] };
    await save(code, s);
    return json({ ok: true, expiresIn: CODE_TTL });
  }

  if (action === 'pair') {
    /* Rate limit pairing guesses per IP (best effort, cache-backed). */
    const ip = context.request.headers.get('cf-connecting-ip') || 'unknown';
    const rlKey = 'https://eagle-remote.internal/rl/' + encodeURIComponent(ip);
    let tries = 0;
    try {
      const hit = await caches.default.match(rlKey);
      if (hit) tries = (await hit.json()).n || 0;
    } catch (e) {}
    if (tries >= 20) return json({ error: 'too many tries, wait a minute' }, 429);
    const s = await load(code);
    if (!s || s.paired) {
      try {
        await caches.default.put(rlKey, new Response(JSON.stringify({ n: tries + 1 }), {
          headers: { 'Content-Type': 'application/json', 'Cache-Control': 'max-age=60' }
        }));
      } catch (e) {}
      return json({ error: s ? 'already paired' : 'code not found or expired' }, 404);
    }
    s.paired = true; s.lastCmd = now;
    await save(code, s);
    return json({ ok: true, token: s.token });
  }

  const s = await load(code);
  if (!s) return json({ error: 'session expired' }, 404);
  if (String(body.token || '') !== s.token) return json({ error: 'bad token' }, 403);

  if (action === 'cmd') {
    const cmd = cleanCmd(body.cmd);
    if (!cmd) return json({ error: 'bad command' }, 400);
    if (cmd.t === 'disconnect') { await drop(code); return json({ ok: true, disconnected: true }); }
    s.seq += 1;
    s.cmds.push({ seq: s.seq, cmd });
    if (s.cmds.length > 100) s.cmds = s.cmds.slice(-100);
    s.lastCmd = now;
    await save(code, s);
    return json({ ok: true, seq: s.seq });
  }
  if (action === 'poll') {
    const after = +body.after || 0;
    const cmds = s.cmds.filter(c => c.seq > after);
    return json({ ok: true, paired: !!s.paired, seq: s.seq, cmds });
  }
  if (action === 'disconnect') { await drop(code); return json({ ok: true }); }
  return json({ error: 'unknown action' }, 400);
}
