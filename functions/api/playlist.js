/* Eagle TV own-playlist link fetch (build 244, Ed 2026-12-26).
   Some playlist sites send no CORS header, so the browser cannot
   read the link directly. This function fetches it once,
   server-side, and returns the text. The URL is never stored
   or logged by this code. Safeguards: https only, private /
   local / metadata hosts blocked (also on redirects), 5 MB
   cap, timeout, content must look like an M3U/stream. */
const MAX_BYTES = 5 * 1024 * 1024;
function fail(msg, status) {
  return new Response(JSON.stringify({ error: msg }), {
    status: status || 400,
    headers: { 'Content-Type': 'application/json', 'Access-Control-Allow-Origin': '*', 'Cache-Control': 'no-store' }
  });
}
function hostBlocked(hostname) {
  const h = String(hostname || '').toLowerCase().replace(/^\[|\]$/g, '');
  if (!h || h === 'localhost' || h.endsWith('.local') || h.endsWith('.internal') ||
      h === 'metadata.google.internal') return true;
  const v4 = h.match(/^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$/);
  if (v4) {
    const a = +v4[1], b = +v4[2];
    if (a === 0 || a === 10 || a === 127 || a >= 224) return true;
    if (a === 169 && b === 254) return true;               /* link-local / cloud metadata */
    if (a === 172 && b >= 16 && b <= 31) return true;
    if (a === 192 && b === 168) return true;
    if (a === 100 && b >= 64 && b <= 127) return true;     /* CGNAT */
    if (a === 198 && (b === 18 || b === 19)) return true;  /* benchmarking */
    return false;
  }
  if (h.includes(':')) { /* IPv6 literal */
    if (h === '::1' || h.startsWith('fe8') || h.startsWith('fe9') ||
        h.startsWith('fea') || h.startsWith('feb') ||
        h.startsWith('fc') || h.startsWith('fd') || h.startsWith('::ffff:')) return true;
  }
  return false;
}
function validUrl(raw) {
  let u;
  try { u = new URL(String(raw || '')); } catch (e) { return null; }
  if (u.protocol === 'http:') u.protocol = 'https:';
  if (u.protocol !== 'https:') return null;
  if (u.username || u.password) return null;
  if (hostBlocked(u.hostname)) return null;
  return u;
}
export async function onRequestOptions() {
  return new Response(null, { headers: {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'POST,OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type' } });
}
export async function onRequestPost(context) {
  let body;
  try { body = await context.request.json(); } catch (e) { return fail('bad request'); }
  let url = validUrl(body && body.url);
  if (!url) return fail('link not allowed');
  let resp = null;
  for (let hop = 0; hop < 4; hop++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => { try { ctl.abort(); } catch (e) {} }, 12000);
    try {
      resp = await fetch(url.href, {
        redirect: 'manual',
        signal: ctl.signal,
        headers: { 'User-Agent': 'EagleTV playlist fetch', 'Accept': 'application/vnd.apple.mpegurl, audio/mpegurl, text/plain, */*' }
      });
    } catch (e) {
      clearTimeout(timer);
      return fail('could not reach that link', 502);
    }
    clearTimeout(timer);
    if (resp.status >= 300 && resp.status < 400) {
      const loc = resp.headers.get('location');
      if (!loc) return fail('link redirected nowhere', 502);
      url = validUrl(new URL(loc, url.href).href);
      if (!url) return fail('link redirected somewhere not allowed');
      continue;
    }
    break;
  }
  if (!resp || !resp.ok) return fail('link answered with error ' + (resp ? resp.status : '?'), 502);
  const declared = parseInt(resp.headers.get('content-length') || '0', 10);
  if (declared > MAX_BYTES) return fail('playlist is too large', 413);
  let text = '';
  try {
    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let total = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      total += value.byteLength;
      if (total > MAX_BYTES) { try { await reader.cancel(); } catch (e) {} return fail('playlist is too large', 413); }
      text += decoder.decode(value, { stream: true });
    }
    text += decoder.decode();
  } catch (e) {
    return fail('could not read that link', 502);
  }
  if (!/^\s*#EXTM3U/i.test(text) && !/#EXTINF/i.test(text) && !/#EXT-X-/i.test(text)) {
    return fail('that link is not an M3U playlist', 422);
  }
  return new Response(text, { headers: {
    'Content-Type': 'text/plain; charset=utf-8',
    'Access-Control-Allow-Origin': '*',
    'Cache-Control': 'no-store' } });
}
