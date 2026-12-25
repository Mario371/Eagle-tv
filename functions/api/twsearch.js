/* Eagle TV Twitch search (Ed, 2026-12-25): type anything, see
   real Twitch results inside Eagle TV, tap to play in Twitch's
   own official embedded player — same idea as YouTube search.
   No Twitch app/secret: this Cloudflare Pages Function asks
   Twitch's own public web GraphQL (the same endpoint and public
   web Client-Id twitch.tv itself uses in every visitor's
   browser; it is not a secret and grants no account access)
   for matching live streams + channels, and returns only
   titles/thumbnails/logins/viewer counts as JSON. Playback is
   always the official player.twitch.tv embed — nothing is
   extracted, downloaded or re-streamed.
   Optional upgrade: if TWITCH_CLIENT_ID + TWITCH_CLIENT_SECRET
   are ever set in Cloudflare Pages settings, the official
   Helix API is used instead (secret stays in Cloudflare, never
   in this repo). CORS is open so the Netlify/GitHub Pages
   backups can use the same endpoint. */
const WEB_CLIENT_ID = 'kimne78kx3ncx6brgo4mv6wki5h1ko'; // Twitch web public id
function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: {
      'Content-Type': 'application/json; charset=utf-8',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'public, s-maxage=120, max-age=60'
    }
  });
}
const QUERY = 'query($q:String!){' +
  'searchStreams(userQuery:$q,first:20){edges{node{title viewersCount ' +
  'previewImageURL(width:320,height:180) game{displayName} ' +
  'broadcaster{displayName login profileImageURL(width:70)}}}} ' +
  'searchUsers(userQuery:$q,first:20){edges{node{displayName login ' +
  'profileImageURL(width:70) followers{totalCount} ' +
  'stream{title viewersCount previewImageURL(width:320,height:180) ' +
  'game{displayName}}}}}}';
function fromGraphQL(data) {
  const byLogin = new Map();
  const streams = (((data || {}).searchStreams || {}).edges || []);
  for (const e of streams) {
    const n = e && e.node, b = n && n.broadcaster;
    if (!b || !b.login) continue;
    byLogin.set(b.login.toLowerCase(), {
      login: b.login.toLowerCase(),
      name: b.displayName || b.login,
      title: n.title || '',
      game: (n.game && n.game.displayName) || '',
      viewers: n.viewersCount || 0,
      live: true,
      thumb: n.previewImageURL || '',
      avatar: b.profileImageURL || '',
      followers: 0
    });
  }
  const users = (((data || {}).searchUsers || {}).edges || []);
  for (const e of users) {
    const n = e && e.node;
    if (!n || !n.login) continue;
    const key = n.login.toLowerCase();
    const followers = (n.followers && n.followers.totalCount) || 0;
    const existing = byLogin.get(key);
    if (existing) { existing.followers = followers; continue; }
    byLogin.set(key, {
      login: key,
      name: n.displayName || n.login,
      title: n.stream ? (n.stream.title || '') : '',
      game: n.stream && n.stream.game ? (n.stream.game.displayName || '') : '',
      viewers: n.stream ? (n.stream.viewersCount || 0) : 0,
      live: !!n.stream,
      thumb: n.stream ? (n.stream.previewImageURL || '') : '',
      avatar: n.profileImageURL || '',
      followers: followers
    });
  }
  return Array.from(byLogin.values()).sort((a, b) =>
    (b.live - a.live) ||
    (a.live ? b.viewers - a.viewers : b.followers - a.followers)
  ).slice(0, 24);
}
async function viaGraphQL(q) {
  const res = await fetch('https://gql.twitch.tv/gql', {
    method: 'POST',
    headers: {
      'Client-Id': WEB_CLIENT_ID,
      'Content-Type': 'application/json',
      'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) ' +
        'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36',
      'Origin': 'https://www.twitch.tv',
      'Referer': 'https://www.twitch.tv/search?term=' + encodeURIComponent(q)
    },
    body: JSON.stringify({ query: QUERY, variables: { q: q } })
  });
  if (!res.ok) throw new Error('twitch http ' + res.status);
  const body = await res.json();
  if (!body || !body.data) throw new Error('twitch no data');
  return fromGraphQL(body.data);
}
async function viaHelix(q, env) {
  const tokenRes = await fetch('https://id.twitch.tv/oauth2/token', {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: 'client_id=' + encodeURIComponent(env.TWITCH_CLIENT_ID) +
      '&client_secret=' + encodeURIComponent(env.TWITCH_CLIENT_SECRET) +
      '&grant_type=client_credentials'
  });
  if (!tokenRes.ok) throw new Error('helix token ' + tokenRes.status);
  const token = (await tokenRes.json()).access_token;
  const headers = {
    'Client-Id': env.TWITCH_CLIENT_ID,
    'Authorization': 'Bearer ' + token
  };
  const [chRes, stRes] = await Promise.all([
    fetch('https://api.twitch.tv/helix/search/channels?query=' +
      encodeURIComponent(q) + '&first=20', { headers: headers }),
    fetch('https://api.twitch.tv/helix/search/categories?query=' +
      encodeURIComponent(q) + '&first=1', { headers: headers })
  ]);
  if (!chRes.ok) throw new Error('helix search ' + chRes.status);
  const chans = (await chRes.json()).data || [];
  return chans.map(c => ({
    login: (c.broadcaster_login || '').toLowerCase(),
    name: c.display_name || c.broadcaster_login || '',
    title: c.title || '',
    game: c.game_name || '',
    viewers: 0,
    live: !!c.is_live,
    thumb: c.thumbnail_url || '',
    avatar: c.thumbnail_url || '',
    followers: 0
  })).filter(r => r.login)
    .sort((a, b) => b.live - a.live).slice(0, 24);
}
export async function onRequestGet(context) {
  const url = new URL(context.request.url);
  const q = (url.searchParams.get('q') || '').trim().slice(0, 100);
  if (!q) return json({ error: 'empty query', results: [] }, 400);

  const cache = (typeof caches !== 'undefined' && caches.default) || null;
  const cacheKey = new Request(url.toString());
  if (cache) {
    try {
      const hit = await cache.match(cacheKey);
      if (hit) return hit;
    } catch (e) { /* cache is best-effort */ }
  }

  const env = context.env || {};
  let results = null, source = 'graphql';
  try {
    if (env.TWITCH_CLIENT_ID && env.TWITCH_CLIENT_SECRET) {
      source = 'helix';
      results = await viaHelix(q, env);
    } else {
      results = await viaGraphQL(q);
    }
  } catch (e) {
    if (source === 'helix') {
      try { source = 'graphql'; results = await viaGraphQL(q); }
      catch (e2) { /* fall through */ }
    }
  }
  if (!results) return json({ error: 'twitch search failed', results: [] }, 502);
  if (!results.length) return json({ error: 'no results', results: [] }, 502);

  const response = json({ q: q, source: source, results: results });
  if (cache) {
    try { context.waitUntil(cache.put(cacheKey, response.clone())); } catch (e) {}
  }
  return response;
}
