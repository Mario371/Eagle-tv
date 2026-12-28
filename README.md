# Eagle TV 🦅 — Free TV Channels & Radio From Around the World

Free public TV & radio player built from public lists
([iptv-org](https://github.com/iptv-org/iptv),
[Free-TV](https://github.com/Free-TV/IPTV) and Radio Browser).
No account, no ads from Eagle TV — works on phones and smart TV
browsers, updated daily.

<p align="center">
  <img src="docs/screenshots/tv.png" alt="Eagle TV on a TV / wide screen" width="720">
</p>

<p align="center">
  <img src="docs/screenshots/phone.png" alt="Eagle TV on a phone" width="260">
</p>

**▶ Watch now:** https://eagle-tv.pages.dev/

**📺 Weaker/older TVs (Lite):** https://eagle-tv.pages.dev/lite.html

**Backup links:** https://eagle-tv.netlify.app/ ·
https://mario371.github.io/Eagle-tv/ (GitHub Pages)

**☕ Support:** https://buymeacoffee.com/eagletv

## What you get

- **12,800+ free TV channels and radio stations** in country drop-downs,
  or browse by category (News, Sport, Movies, Kids, Music…)
- **▶ YouTube Live / Twitch** — search-only tabs: search by name —
  results play inside Eagle TV
  through each service's own embedded player; pasted links play too
- **✓ Verified tier** — channels proven live on the daily check carry a
  Verified badge; Channel Up/Down zap sticks to verified channels by
  default (Settings → Zap: Stable/All), while search, roulette and
  number jump reach every channel
- **Radio that plays** — priority-country stations are picked per country,
  HTTPS-first (browsers block plain-HTTP radio), only stations whose
  Radio Browser health check passed with no SSL error, health-checked
  daily, and stations proven dead three builds running are hidden
  until they recover (a one-day hiccup never removes a channel)
- **TV guide** — Now/Next under the player and a **G** guide grid in
  24 countries including Albanian, Kosovo, Montenegro, Italy, UK,
  Germany, France, Spain and the United States
- **Backup streams** — duplicate copies of a channel merge into one entry;
  if the main stream fails, the player tries a backup automatically
- **Health checks** — channels proven dead three daily builds running
  are hidden until they recover; dead logos are cleaned with
  fallbacks; dead-channel auto-skip and auto-reconnect everywhere else
- **Favourites, recently watched and pinned countries**
  and country memory (opens where you left off, no IP lookup, nothing
  sent anywhere)
- **13 themes** including Classic Gold, Liquid Glass, Daylight Studio,
  Adriatic Dusk, Velvet Opera, High-Contrast, Synthwave and System
  auto light/dark, plus an ambilight glow behind the picture on wide
  screens
- **Live Signal info** (resolution, fps, bitrate, buffer), Cinema/dim,
  Picture-in-Picture, lock-screen controls,
  share channel links, and paste/upload your own M3U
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
- `extra.txt` — add your own channel or station:
  `Name | https://stream-link | Country | radio` files a radio
  station in that country's radio folder (`| tv` for a TV
  channel; an optional category like `| pop` can follow).
  Without a country it goes in My Channels. If the name and
  country match a station already in Eagle, your link
  replaces it as the main stream (the old stream stays as a
  backup, no duplicate) — handy for a stereo upgrade.
  An optional `| logo https://picture-link` at the end of
  any line sets its logo/photo.
  Plain add/replace/delete instructions are written at the
  top of `extra.txt` itself.

Edits apply on the next rebuild (every 3 hours).

## Support

Eagle TV is free. If it helps you, you can support it here:
https://buymeacoffee.com/eagletv

## Licence

Eagle TV is free to watch for personal use. © 2026 Eagle TV
contributors, all rights reserved — please do not copy, modify,
redistribute or resell Eagle TV's code, design, name or logo without
written permission. Versions previously released under the MIT Licence
remain under MIT. Streams and channel logos belong to their owners;
third-party libraries keep their own licences. See [LICENSE](LICENSE).
