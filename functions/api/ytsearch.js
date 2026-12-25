/* Eagle TV YouTube search (Ed, 2026-12-25): search results inside
   Eagle TV, tap to play in YouTube's own embedded player.
   No API key, no extraction/download: this Cloudflare Pages
   Function only reads YouTube's public search-results page
   server-side and returns titles/thumbnails/video IDs as JSON.
   Playback is always the official youtube.com/embed player.
   CORS is open so the Netlify/GitHub Pages backups can use the
   same endpoint; if it ever fails the player falls back to
   public Invidious instances, then honestly offers opening
   YouTube itself. */
function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'public, s-maxage=300, max-age=60'
    }
  });
}
function textOf(node) {
  if (!node) return '';
  if (node.simpleText) return node.simpleText;
  if (Array.isArray(node.runs)) return node.runs.map(r => r.text || '').join('');
  return '';
}
function collect(node, out, seen) {
  if (!node || typeof node !== 'object' || out.length >= 24) return;
  if (Array.isArray(node)) { for (const x of node) collect(x, out, seen); return; }
  const v = node.videoRenderer;
  if (v && v.videoId && !seen.has(v.videoId)) {
    seen.add(v.videoId);
    const badges = (v.badges || []).map(b =>
      (b.metadataBadgeRenderer && b.metadataBadgeRenderer.label) || '');
    const overlays = (v.thumbnailOverlays || []).map(o =>
      (o.thumbnailOverlayTimeStatusRenderer &&
       o.thumbnailOverlayTimeStatusRenderer.style) || '');
    const watching = /watching/i.test(textOf(v.viewCountText));
    const live = badges.indexOf('LIVE') >= 0 || overlays.indexOf('LIVE') >= 0 || watching;
    const thumbs = (v.thumbnail && v.thumbnail.thumbnails) || [];
    out.push({
      id: v.videoId,
      title: textOf(v.title) || 'YouTube video',
      channel: textOf(v.ownerText) || textOf(v.longBylineText) || '',
      duration: live ? '' : textOf(v.lengthText),
      live: live,
      thumb: thumbs.length ? thumbs[thumbs.length - 1].url
        : 'https://i.ytimg.com/vi/' + v.videoId + '/hqdefault.jpg'
    });
  }
  for (const k of Object.keys(node)) collect(node[k], out, seen);
}
export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const q = (url.searchParams.get('q') || '').trim().slice(0, 100);
  const liveOnly = url.searchParams.get('live') === '1';
  if (!q) return json({ error: 'empty query', results: [] }, 400);

  const cache = (typeof caches !== 'undefined' && caches.default) || null;
  const cacheKey = new Request(url.toString());
  if (cache) {
    try {
      const hit = await cache.match(cacheKey);
      if (hit) return hit;
    } catch (e) { /* cache is best-effort */ }
  }

  const target = 'https://www.youtube.com/results?search_query=' +
    encodeURIComponent(q) + '&hl=en&gl=GB' +
    (liveOnly ? '&sp=EgJAAQ%3D%3D' : '');
  let html = '';
  try {
    const res = await fetch(target, {
      headers: {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) ' +
          'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36',
        'Accept-Language': 'en-GB,en;q=0.9',
        'Cookie': 'CONSENT=YES+cb.20240101-01-p0.en+FX+100; SOCS=CAI'
      },
      cf: { cacheTtl: 300, cacheEverything: false }
    });
    if (!res.ok) return json({ error: 'youtube http ' + res.status, results: [] }, 502);
    html = await res.text();
  } catch (e) {
    return json({ error: 'fetch failed', results: [] }, 502);
  }

  const marker = 'var ytInitialData = ';
  const start = html.indexOf(marker);
  if (start < 0) return json({ error: 'no results data', results: [] }, 502);
  const end = html.indexOf(';</script>', start);
  let data;
  try {
    data = JSON.parse(html.slice(start + marker.length, end));
  } catch (e) {
    return json({ error: 'results parse failed', results: [] }, 502);
  }
  let results = [];
  collect(data, results, new Set());
  if (liveOnly) results = results.filter(r => r.live);
  if (!results.length) return json({ error: 'no results', results: [] }, 502);

  const response = json({ q: q, liveOnly: liveOnly, results: results });
  if (cache) {
    try { context.waitUntil(cache.put(cacheKey, response.clone())); } catch (e) {}
  }
  return response;
}
