# Eagle TV 🦅 — Free TV Channels & Radio From Around the World

Watch free public TV channels and listen to free radio stations from
around the world: Albanian, Kosovo, Italy, UK, Montenegro and 180+
countries, merged from the [iptv-org](https://github.com/iptv-org/iptv)
and [Free-TV](https://github.com/Free-TV/IPTV) public lists, plus free
radio from radio-browser.info. Premium-looking and geo-blocked channels
are filtered out automatically, as are tokenised/signed stream links,
FAST-app scraper streams and channels that need a spoofed
referrer/user-agent header — only openly playable free streams stay.
No subscription, no account.

## Watch in your browser

https://mario371.github.io/Eagle-tv/

Pick a country drop-down (TV on the left, Radio on the right), tap a
channel, and it plays. You can also paste your own M3U link.

Duplicate copies of the same channel are merged into one entry with backup
streams (the Eagle TV players try a backup automatically if the main stream
fails), and Albanian/Kosovo channels are health-checked on each rebuild —
channels proven dead are hidden until they recover. Albanian, Kosovo, Italy
and UK channels that answer live over HTTPS on the daily check carry a
**✓ Verified** badge in the web player (a channel that plays on your device
earns the badge there too), and Channel Up/Down zap sticks to Verified
channels by default — the footer **Zap: Stable/All** toggle switches that,
while search, roulette and number jump always reach every channel. Each entry also carries
an internal source tag (iptv-org / Free-TV / radio-browser / your own
`extra.txt`) so a broken feed can be traced to its origin; ordinary IPTV
apps ignore it. In the web player, a stream whose codec the browser
provably cannot decode is skipped to its backup or the next channel instead
of spinning.

Channels in 24 countries — Albanian, Kosovo, Italy, UK, Montenegro,
Germany, France, Spain, Portugal, Netherlands, Poland, Turkiye, United
States, Romania, Serbia, Greece, Bulgaria, Croatia, Hungary, Sweden,
Belgium, Austria, Switzerland and Canada — show a TV guide **Now / Next**
line under the player and a **G** guide grid when guide data is available
(guide data from [Open-EPG](https://www.open-epg.com), US guide from the
source named in iptv-org's playlist header, refreshed with the daily
rebuild).

## Use the playlist in any IPTV app

Paste this link into any IPTV player app (Add playlist / Load from URL):

```
https://raw.githubusercontent.com/Mario371/eagle-tv/main/eagle-tv.m3u
```

The link never changes. The playlist rebuilds itself daily at 05:00 UTC.
Refresh the playlist in your app to get the latest channels.

## Make it yours

- `blocked.txt` — write a channel name (one per line) to remove it.
- `extra.txt` — add your own channel: `Channel Name | https://stream-link`

## Support

Eagle TV is free. If it helps you, you can support it here:
https://buymeacoffee.com/chummystau2
