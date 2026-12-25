/* Eagle TV podcast search (Ed, 2026-12-25): free podcasts inside
   the Radio tab. Discovery uses Apple's public iTunes Search API
   (no key, no account). Eagle TV only returns show details and
   the publisher's own RSS feed address — episodes and audio come
   from the publisher (see podfeed.js), never copied or re-hosted.
   CORS is open so the Netlify/GitHub Pages backups can use the
   same endpoint. */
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
const COUNTRIES = { en: 'GB', sq: 'AL', it: 'IT', de: 'DE', fr: 'FR', es: 'ES', tr: 'TR' };
async function search(term, country) {
  const target = 'https://itunes.apple.com/search?term=' +
    encodeURIComponent(term) +
    '&media=podcast&entity=podcast&limit=30&country=' + country;
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 10000);
  try {
    const res = await fetch(target, {
      headers: { 'Accept': 'application/json', 'User-Agent': 'Mozilla/5.0 (compatible; EagleTV/1.0; +https://eagle-tv.pages.dev/)', 'Accept-Language': 'en-GB,en;q=0.9' },
      signal: ctrl.signal,
      cf: { cacheTtl: 0, cacheEverything: false }
    });
    if (!res.ok) throw new Error('itunes http ' + res.status);
    const data = await res.json();
    return (data.results || [])
      .filter(r => r && r.feedUrl && /^https?:\/\//i.test(r.feedUrl))
      .map(r => ({
        id: String(r.collectionId || r.trackId || r.feedUrl),
        title: r.collectionName || r.trackName || 'Podcast',
        author: r.artistName || '',
        genre: r.primaryGenreName || '',
        country: r.country || '',
        artwork: r.artworkUrl600 || r.artworkUrl100 || '',
        feedUrl: r.feedUrl,
        episodes: r.trackCount || 0
      }));
  } finally {
    clearTimeout(timer);
  }
}
export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const q = (url.searchParams.get('q') || '').trim().slice(0, 100);
  if (!q) return json({ error: 'empty query', results: [] }, 400);
  const lang = (url.searchParams.get('lang') || 'en').slice(0, 2).toLowerCase();
  const country = COUNTRIES[lang] || 'GB';
  try {
    let results = await search(q, country);
    if (!results.length && country !== 'GB') {
      try { results = await search(q, 'GB'); } catch (e) { /* keep empty */ }
    }
    if (!results.length) return json({ error: 'no results', results: [] }, 404);
    return json({ q: q, results: results });
  } catch (e) {
    return json({ error: 'search failed', results: [] }, 502);
  }
}
