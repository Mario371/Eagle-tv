# Eagle TV 🦅 — Free TV Channels & Radio From Around the World

Watch free public TV channels and listen to free radio stations from
around the world. No subscription, no account, no ads — just free
channels and radio, updated daily.

**▶ Watch now:** https://eagle-tv.netlify.app/

**📺 Weaker/older TVs (Lite):** https://eagle-tv.netlify.app/lite.html

**Backup link (GitHub Pages):** https://mario371.github.io/Eagle-tv/

## Website files

- `index.html` contains the page structure.
- `styles.css` contains the page styles.
- `bootstrap.js` applies the saved theme and TV settings before the page loads.
- `app.js` contains the player and channel features.
- `assets/` contains images used by the player.

Keep these files together when deploying or sharing the full website.

## What you get

- **12,800+ free TV channels and radio stations** in country drop-downs,
  or browse by category (News, Sport, Movies, Kids, Music…)
- **▶ YouTube Live** — official broadcaster live streams embedded
  with YouTube's own player; tap the ▶ YouTube Live button in the
  player controls (or open the ▶ YouTube Live group) and pick one
  (TV on the left, Radio on the right) with flags, logos and search
- **✓ Verified tier** — Albanian, Kosovo, Italy and UK channels, plus
  Albania/Kosovo/Italy/UK/Montenegro radio, proven live on the daily
  check carry a Verified badge; Channel Up/Down zap sticks to verified
  channels by default (footer Zap: Stable/All toggle), while search,
  roulette and number jump reach every channel
- **Radio that plays** — priority-country stations are picked per country,
  HTTPS-first (browsers block plain-HTTP radio), health-checked daily,
  and proven-dead stations are hidden until they recover
- **TV guide** — Now/Next under the player and a **G** guide grid in
  24 countries including Albanian, Kosovo, Montenegro, Italy, UK,
  Germany, France, Spain and the United States
- **Backup streams** — duplicate copies of a channel merge into one entry;
  if the main stream fails, the player tries a backup automatically
- **Health checks** — dead Albanian/Kosovo channels and dead
  priority-country radio stations are hidden until they recover;
  dead-channel auto-skip and auto-reconnect everywhere else
- **Favourites, recently watched, pinned countries, continue watching**
  and country memory (opens where you left off, no IP lookup, nothing
  sent anywhere)
- **12 themes** including Classic Gold, Daylight Studio, Adriatic Dusk,
  Velvet Opera, High-Contrast, Synthwave and System auto light/dark
- **Live Signal info** (resolution, fps, bitrate, buffer), Cinema/dim,
  Fit/Fill, Picture-in-Picture, 🏖️ Holidays (destinations and
  public holidays by country), lock-screen controls,
  sleep timer, share channel links, and paste/upload your own M3U
- **Lite page** for weaker TV browsers — simple, light, with favourites,
  Surprise, Last channel, sleep timer and soft-picture controls.
  Known weak TVs are sent there automatically

## Remote / keyboard shortcuts

| Key | Action |
| --- | --- |
| Channel Up/Down | Zap previous/next channel |
| B | Back to last channel |
| 0–9 + Enter | Jump to channel number in country |
| R | Roulette — random channel |
| F | Favourite current channel |
| S | Search |
| Space | Play/pause |
| I | Live Signal info |
| G | TV guide grid |
| M | Mute |
| D | Cinema/dim |
| U | Local/UTC clock |
| Arrows + Enter | Remote navigation |
| Esc | Cancel / close |

## Free and clean

Eagle TV merges only openly playable free streams from public lists
([iptv-org](https://github.com/iptv-org/iptv),
[Free-TV](https://github.com/Free-TV/IPTV) and radio-browser.info).
Premium, geo-blocked, tokenised/signed, FAST-app scraper and
header-locked streams are filtered out automatically on every rebuild.
No premium content, no reselling, no ads.

## Use the playlist in any IPTV app

Paste this link into any IPTV player app (Add playlist / Load from URL):

```
https://raw.githubusercontent.com/Mario371/eagle-tv/main/eagle-tv.m3u
```

The link never changes — the contents are replaced inside. The playlist
and TV guide rebuild themselves daily at 05:00 UTC. Refresh the playlist
in your app to get the latest channels.

## Make it yours

- `blocked.txt` — write a channel name (one per line) to remove it.
- `extra.txt` — add your own channel: `Channel Name | https://stream-link`

Edits apply on the next daily rebuild.

## Support

Eagle TV is free. If it helps you, you can support it here:
https://buymeacoffee.com/eagletv
