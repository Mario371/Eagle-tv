/* Eagle TV podcast episodes (Ed, 2026-12-25): reads a publisher's
   public podcast RSS feed server-side and returns episode details
   plus the publisher's own audio (enclosure) addresses. Eagle TV
   never downloads, copies or re-hosts episode audio — the player
   streams it straight from the publisher, ads and all.
   Protections: http/https only, no credentials, standard ports,
   no localhost/private hosts, redirects re-checked (max 3),
   10s timeout, response capped at 2 MB (newest episodes are at
   the top of podcast feeds), max 50 episodes. CORS is open so
   the Netlify/GitHub Pages backups can use the same endpoint. */
function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'no-store'
    }
  });
}
function hostBlocked(host) {
  const h = String(host || '').toLowerCase().replace(/^\[|\]$/g, '');
  if (!h || h === 'localhost' || h.endsWith('.local') || h.endsWith('.internal')) return true;
  if (/^\d{1,3}(\.\d{1,3}){3}$/.test(h)) {
    const p = h.split('.').map(Number);
    if (p[0] === 10 || p[0] === 127 || p[0] === 0) return true;
    if (p[0] === 172 && p[1] >= 16 && p[1] <= 31) return true;
    if (p[0] === 192 && p[1] === 168) return true;
    if (p[0] === 169 && p[1] === 254) return true;
    if (p[0] >= 224) return true;
  }
  if (h.includes(':')) return true; /* IPv6 literal: not needed for feeds */
  return false;
}
function safeFeedUrl(raw) {
  let u;
  try { u = new URL(raw); } catch (e) { return null; }
  if (u.protocol !== 'https:' && u.protocol !== 'http:') return null;
  if (u.username || u.password) return null;
  if (u.port && u.port !== '80' && u.port !== '443') return null;
  if (hostBlocked(u.hostname)) return null;
  return u;
}
async function fetchFeed(startUrl) {
  let url = startUrl;
  for (let hop = 0; hop <= 3; hop++) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), 10000);
    let res;
    try {
      res = await fetch(url.toString(), {
        redirect: 'manual',
        headers: {
          'Accept': 'application/rss+xml, application/xml, text/xml, */*',
          'User-Agent': 'EagleTV/1.0 (podcast player; +https://eagle-tv.pages.dev/)'
        },
        signal: ctrl.signal,
        cf: { cacheTtl: 0, cacheEverything: false }
      });
    } finally {
      clearTimeout(timer);
    }
    if (res.status >= 300 && res.status < 400) {
      const loc = res.headers.get('location');
      if (!loc || hop === 3) throw new Error('redirect');
      const next = safeFeedUrl(new URL(loc, url).toString());
      if (!next) throw new Error('redirect blocked');
      url = next;
      continue;
    }
    if (!res.ok) throw new Error('feed http ' + res.status);
    /* Read at most 2 MB: newest episodes sit at the top of the
       feed, so a capped read still gets them from huge feeds. */
    const CAP = 2 * 1024 * 1024;
    if (!res.body || !res.body.getReader) {
      const text = await res.text();
      return text.slice(0, CAP);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let out = '', size = 0;
    for (;;) {
      const chunk = await reader.read();
      if (chunk.done) break;
      size += chunk.value.byteLength;
      out += decoder.decode(chunk.value, { stream: true });
      if (size >= CAP) {
        try { await reader.cancel(); } catch (e) {}
        break;
      }
    }
    out += decoder.decode();
    return out;
  }
  throw new Error('redirect');
}
function decodeEntities(s) {
  return String(s || '')
    .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, '$1')
    .replace(/&lt;/g, '<').replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"').replace(/&apos;/g, "'")
    .replace(/&#(\d+);/g, (m, n) => {
      const c = parseInt(n, 10);
      return c > 0 && c < 0x110000 ? String.fromCodePoint(c) : '';
    })
    .replace(/&#x([0-9a-fA-F]+);/g, (m, n) => {
      const c = parseInt(n, 16);
      return c > 0 && c < 0x110000 ? String.fromCodePoint(c) : '';
    })
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&nbsp;/g, ' '); /* double-encoded &amp;nbsp; in some feeds */
}
function stripTags(s) {
  return decodeEntities(s).replace(/<[^>]*>/g, ' ').replace(/\s+/g, ' ').trim();
}
function tagText(block, names) {
  for (const name of names) {
    const re = new RegExp('<' + name + '(?:\\s[^>]*)?>([\\s\\S]*?)</' + name + '>', 'i');
    const m = block.match(re);
    if (m && m[1].trim()) return m[1];
  }
  return '';
}
function attrOf(tag, attr) {
  const m = String(tag || '').match(new RegExp(attr + '\\s*=\\s*["\']([^"\']*)["\']', 'i'));
  return m ? decodeEntities(m[1]) : '';
}
function durationSeconds(raw) {
  const s = String(raw || '').trim();
  if (!s) return 0;
  if (/^\d+$/.test(s)) return parseInt(s, 10);
  const parts = s.split(':').map(x => parseInt(x, 10));
  if (parts.some(isNaN)) return 0;
  return parts.reduce((acc, x) => acc * 60 + x, 0);
}
function parseFeed(xml) {
  const channelHead = xml.split(/<item[\s>]/i)[0] || '';
  const show = {
    title: stripTags(tagText(channelHead, ['title'])),
    author: stripTags(tagText(channelHead, ['itunes:author', 'author', 'managingEditor'])),
    language: stripTags(tagText(channelHead, ['language'])),
    artwork: ''
  };
  const imgTag = channelHead.match(/<itunes:image[^>]*>/i);
  if (imgTag) show.artwork = attrOf(imgTag[0], 'href');
  if (!show.artwork) {
    const imgBlock = channelHead.match(/<image>[\s\S]*?<url>([\s\S]*?)<\/url>/i);
    if (imgBlock) show.artwork = stripTags(imgBlock[1]);
  }
  const episodes = [];
  const itemRe = /<item(?:\s[^>]*)?>([\s\S]*?)<\/item>/gi;
  let m;
  while ((m = itemRe.exec(xml)) && episodes.length < 50) {
    const block = m[1];
    const enc = block.match(/<enclosure[^>]*>/i);
    if (!enc) continue;
    const audio = attrOf(enc[0], 'url');
    const type = attrOf(enc[0], 'type');
    if (!/^https:\/\//i.test(audio)) continue; /* HTTPS only: plays in the page */
    if (type && !/audio|mpeg|mp4|ogg/i.test(type)) continue;
    const title = stripTags(tagText(block, ['title'])) || 'Episode';
    const guid = stripTags(tagText(block, ['guid'])) || audio;
    const dateRaw = stripTags(tagText(block, ['pubDate', 'dc:date']));
    const date = dateRaw && !isNaN(Date.parse(dateRaw))
      ? new Date(dateRaw).toISOString() : '';
    let artwork = '';
    const epImg = block.match(/<itunes:image[^>]*>/i);
    if (epImg) artwork = attrOf(epImg[0], 'href');
    episodes.push({
      id: guid.slice(0, 300),
      title: title.slice(0, 300),
      date: date,
      duration: durationSeconds(stripTags(tagText(block, ['itunes:duration']))),
      description: stripTags(
        tagText(block, ['itunes:summary', 'description', 'content:encoded'])
      ).slice(0, 500),
      audio: audio,
      artwork: /^https:\/\//i.test(artwork) ? artwork : ''
    });
  }
  /* Newest first, always: feeds are not all ordered the same. */
  episodes.sort((a, b) => (b.date || '').localeCompare(a.date || ''));
  return { show: show, episodes: episodes };
}
export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const feed = safeFeedUrl((url.searchParams.get('feed') || '').slice(0, 500));
  if (!feed) return json({ error: 'bad feed address', episodes: [] }, 400);
  try {
    const xml = await fetchFeed(feed);
    if (!/<rss|<feed|<channel/i.test(xml.slice(0, 5000))) {
      return json({ error: 'not a podcast feed', episodes: [] }, 502);
    }
    const parsed = parseFeed(xml);
    if (!parsed.episodes.length) {
      return json({ error: 'no playable episodes', episodes: [] }, 404);
    }
    return json({ show: parsed.show, episodes: parsed.episodes });
  } catch (e) {
    return json({ error: 'feed failed', episodes: [] }, 502);
  }
}
