/* Eagle TV radio now-playing song text (build 274, Ed/Claude
   2026-12-27). Browsers cannot read ICY metadata (it is interleaved
   in the audio bytes), so this function reads only the first
   metadata block of the station being played and returns the song
   title. The station link passes through Eagle once per poll and
   is never stored or logged by this code.

   Anti-proxy safeguards, same pattern as functions/api/playlist.js:
   - the URL must be a stream in Eagle's own published playlist
     (allowlist fetched from eagle-tv.m3u, cached briefly), so this
     cannot be used as a general-purpose proxy;
   - https only (http upgraded), private/local/metadata/CGNAT hosts
     blocked including on redirects (max 3 hops, revalidated);
   - no credentials in the URL; ~6s timeout; ~64 KB read cap;
   - audio content-types only; title length capped, junk denylisted.
   Every failure answers {title:null} quietly — the player simply
   hides the line. Titles are untrusted text: the player renders
   them with textContent only. */
const MAX_BYTES = 64 * 1024;
const PLAYLIST_URL = 'https://eagle-tv.pages.dev/eagle-tv.m3u';
const ALLOWLIST_TTL_MS = 10 * 60 * 1000;
const TITLE_CACHE_TTL_MS = 20 * 1000;
let allowlistCache = { at: 0, urls: null, promise: null };
const titleCache = new Map(); /* url -> {at, title} */

function json(obj, status) {
  return new Response(JSON.stringify(obj), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'private, max-age=20'
    }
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
    if (a === 169 && b === 254) return true;
    if (a === 172 && b >= 16 && b <= 31) return true;
    if (a === 192 && b === 168) return true;
    if (a === 100 && b >= 64 && b <= 127) return true;
    if (a === 198 && (b === 18 || b === 19)) return true;
    return false;
  }
  if (h.includes(':')) {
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
/* Normalised allowlist key: scheme/host/path, query dropped (stream
   tokens and listener ids in the query change; the path is the
   station). The fetch itself still uses the full requested URL. */
function allowKey(u) {
  return u.hostname.toLowerCase() + u.pathname.replace(/\/+$/, '');
}
async function loadAllowlist() {
  const now = Date.now();
  if (allowlistCache.urls && now - allowlistCache.at < ALLOWLIST_TTL_MS)
    return allowlistCache.urls;
  if (allowlistCache.promise) return allowlistCache.promise;
  allowlistCache.promise = (async () => {
    try {
      const ctl = new AbortController();
      const timer = setTimeout(() => { try { ctl.abort(); } catch (e) {} }, 8000);
      const resp = await fetch(PLAYLIST_URL, {
        signal: ctl.signal,
        headers: { 'User-Agent': 'EagleTV now-playing allowlist' }
      });
      clearTimeout(timer);
      if (!resp.ok) throw new Error('playlist ' + resp.status);
      const text = await resp.text();
      const urls = new Set();
      for (const line of text.split(/\r?\n/)) {
        const t = line.trim();
        if (/^https?:\/\//i.test(t)) {
          const u = validUrl(t);
          if (u) urls.add(allowKey(u));
        }
        const bm = t.match(/eagle-backup="([^"]*)"/i);
        if (bm) {
          for (const part of bm[1].split('|')) {
            try {
              const u = validUrl(decodeURIComponent(part));
              if (u) urls.add(allowKey(u));
            } catch (e) {}
          }
        }
      }
      if (urls.size < 100) throw new Error('allowlist too small');
      allowlistCache = { at: Date.now(), urls, promise: null };
      return urls;
    } catch (e) {
      allowlistCache.promise = null;
      return allowlistCache.urls; /* stale allowlist beats none */
    }
  })();
  return allowlistCache.promise;
}
/* Junk titles stations send instead of songs: ad markers, silence
   loops, placeholders, URLs, pure slogans. Showing any of these
   would look broken, so they answer null and the line stays hidden. */
function cleanTitle(raw) {
  let t = String(raw || '').replace(/\s+/g, ' ').trim();
  if (!t) return null;
  t = t.replace(/\.(mp3|aac|m4a|ogg|wav|flac)$/i, '').trim();
  t = t.replace(/\s*[\(\[]?\s*(official\s+(video|audio|music\s+video|hd)|lyric\s+video|hd|4k)\s*[\)\]]?\s*$/i, '').trim();
  t = t.replace(/^[-–—|·•\s]+|[-–—|·•\s]+$/g, '').trim();
  if (t.length < 3 || t.length > 120) return null;
  if (!/[a-zA-ZÀ-ÿĀ-ſƀ-ɏЀ-ӿ԰-֏֐-׿؀-ۿऀ-ॿ฀-๿぀-ヿ一-鿿가-힯]/.test(t)) return null;
  if (/https?:\/\/|www\.|\.(com|net|org|fm|al|co\.uk)\b/i.test(t)) return null;
  if (/^(stop|start)\s+adbreak/i.test(t)) return null;
  if (/adbreak|advert|commercial\s+break/i.test(t)) return null;
  if (/hour\s+of\s+silence|silence\s+loop/i.test(t)) return null;
  if (/^[_.\-–—|·•*\s]+$/.test(t)) return null;
  if (/^(unknown|untitled|no\s+title|stream\s*title|now\s+playing|live|radio)$/i.test(t)) return null;
  if (/best\s+shows|shows\s+of\s+the\s+week|listen\s+live|your\s+.*\bradio\b/i.test(t)) return null;
  t = t.replace(/^leading britain'?s conversation\s*[-–—|:]\s*/i, '').trim();
  if (t.length < 3) return null;
  return t;
}
async function fetchTitle(url) {
  let u = url;
  let resp = null;
  for (let hop = 0; hop < 4; hop++) {
    const ctl = new AbortController();
    const timer = setTimeout(() => { try { ctl.abort(); } catch (e) {} }, 6000);
    try {
      resp = await fetch(u.href, {
        redirect: 'manual',
        signal: ctl.signal,
        headers: {
          'User-Agent': 'EagleTV now-playing',
          'Icy-MetaData': '1',
          'Accept': 'audio/*'
        }
      });
    } catch (e) {
      clearTimeout(timer);
      return null;
    }
    clearTimeout(timer);
    if (resp.status >= 300 && resp.status < 400) {
      const loc = resp.headers.get('location');
      if (!loc) return null;
      u = validUrl(new URL(loc, u.href).href);
      if (!u) return null;
      continue;
    }
    break;
  }
  if (!resp || !resp.ok || !resp.body) return null;
  const type = (resp.headers.get('content-type') || '').toLowerCase();
  if (type && !/^(audio\/|application\/(ogg|x-ogg|octet-stream))/.test(type)) {
    try { await resp.body.cancel(); } catch (e) {}
    return null;
  }
  const metaint = parseInt(resp.headers.get('icy-metaint') || '0', 10);
  if (!metaint || metaint < 256 || metaint > MAX_BYTES) {
    try { await resp.body.cancel(); } catch (e) {}
    return null; /* no ICY metadata: HLS or plain stream, stay blank */
  }
  /* Read only up to the end of the first metadata block. */
  const need = metaint + 1 + 255 * 16;
  let buf = new Uint8Array(0);
  try {
    const reader = resp.body.getReader();
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      const merged = new Uint8Array(buf.length + value.byteLength);
      merged.set(buf); merged.set(value, buf.length);
      buf = merged;
      if (buf.length >= need || buf.length > MAX_BYTES) {
        try { await reader.cancel(); } catch (e) {}
        break;
      }
    }
  } catch (e) {
    if (!buf.length) return null;
  }
  if (buf.length <= metaint) return null;
  const metaLen = buf[metaint] * 16;
  if (!metaLen || buf.length < metaint + 1 + Math.min(metaLen, 16)) return null;
  const metaBytes = buf.slice(metaint + 1, metaint + 1 + metaLen);
  let meta = '';
  try { meta = new TextDecoder('utf-8', { fatal: true }).decode(metaBytes); }
  catch (e) { meta = new TextDecoder('windows-1252').decode(metaBytes); }
  /* Titles can contain apostrophes ("Leading Britain's
     Conversation - Paul Brand"), so match up to the ;StreamUrl=
     separator or the end of the block, not the first quote. */
  const m = meta.match(/StreamTitle='(.*?)';(?:StreamUrl=|$)/s) ||
            meta.match(/StreamTitle='([^']*)'/);
  if (!m) return null;
  return cleanTitle(m[1]);
}
export async function onRequestOptions() {
  return new Response(null, { headers: {
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'POST,OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type' } });
}
export async function onRequestPost(context) {
  let body;
  try { body = await context.request.json(); } catch (e) { return json({ title: null }); }
  const url = validUrl(body && body.url);
  if (!url) return json({ title: null });
  /* HLS carries no ICY song text; never fetch playlists here. */
  if (/\.m3u8$/i.test(url.pathname)) return json({ title: null });
  const allow = await loadAllowlist();
  if (!allow || !allow.has(allowKey(url))) return json({ title: null });
  const key = url.href;
  const hit = titleCache.get(key);
  if (hit && Date.now() - hit.at < TITLE_CACHE_TTL_MS)
    return json({ title: hit.title });
  let title = null;
  try { title = await fetchTitle(url); } catch (e) { title = null; }
  /* Slogan repeat: title that is just the station name again. */
  const station = String((body && body.station) || '').replace(/^📻\s*/, '').trim().toLowerCase();
  if (title && station && title.toLowerCase() === station) title = null;
  if (titleCache.size > 500) titleCache.clear();
  titleCache.set(key, { at: Date.now(), title });
  return json({ title });
}
