import gzip
import html as html_lib
from email.utils import parsedate_to_datetime
import socket
import ssl
import urllib.error
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
import os
import re
import sys
import tempfile
import urllib.parse
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Eagle TV: free public channels from around the world, grouped by country.
# Run 82 (2026-12-27) failed at publish: a queued run built on a stale
# commit and clashed with the previous run's bot commit. The workflow
# now syncs to latest main before building and retries publishing
# with a rebase where this run's generated files win.
# Geo-blocked and premium-looking channels are removed automatically.
# The finished playlist is validated in memory before eagle-tv.m3u is replaced.
# If validation fails, the previous playlist is left untouched and this script
# exits non-zero, so the daily GitHub workflow fails visibly instead of
# committing a broken or collapsed playlist.
# Source provenance (Ed, 2026-12-22): every published entry carries an
# internal eagle-source attribute (iptv-org / free-tv / radio-browser /
# user) so a broken feed can be traced to its origin in seconds. Backup
# streams carry aligned eagle-backup-source values. Ordinary IPTV apps
# ignore both attributes; nothing visible changes for viewers.
# Verified tier (Ed, 2026-12-22; worldwide sweep 2026-12-27):
# priority streams are probed on each rebuild and every other
# channel on a rotating sweep; an entry with a live HTTPS stream
# carries eagle-verified="1" so the player can badge it and
# default Channel zap to stable channels. Ordinary IPTV apps
# ignore the attribute.
# Radio fix (Ed, 2026-12-23): priority-country radio (Albania, Kosovo,
# Italy, UK, Montenegro) is fetched per country instead of relying on
# the global click-count list, which starved small countries; stations
# are picked HTTPS-first using Radio Browser health fields, then probed
# daily like Albanian TV — proven-dead stations are hidden until they
# recover and live HTTPS stations carry the Verified badge.
SOURCES = [
    ("Kosovo", "https://iptv-org.github.io/iptv/countries/xk.m3u", "iptv-org"),
    ("Albanian", "https://iptv-org.github.io/iptv/languages/sqi.m3u", "iptv-org"),
    ("Albanian", "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_albania.m3u8", "free-tv"),
    (None, "https://iptv-org.github.io/iptv/index.country.m3u", "iptv-org"),  # whole world, group = country
    # Free-TV master list (Ed, 2026-12-27), behind every existing
    # filter (clean/FAST/adult/blocked) and AFTER iptv-org so a
    # channel iptv-org already supplies keeps its iptv-org copy.
    # Only green-dot verified CORS channels publish from Free-TV:
    # apply_health_check drops a Free-TV-primary entry that has
    # no badge, so no geo/no-CORS country-only Free-TV entries.
    # VOD and non-country groups are skipped in build_entries.
    (None, "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8", "free-tv"),
]
KNOWN_SOURCES = {"iptv-org", "free-tv", "radio-browser", "user", "unknown"}
# Category browsing (Ed, 2026-12-23): iptv-org's category playlist is
# matched by stream URL / tvg-id and stored as eagle-category, which
# ordinary IPTV apps ignore. Failure never breaks the playlist.
CATEGORY_URL = "https://iptv-org.github.io/iptv/index.category.m3u"
RADIO_URL = (
    "https://de1.api.radio-browser.info/json/stations/search"
    "?hidebroken=true&order=clickcount&reverse=true&limit=12000"
)
# Priority radio countries are fetched per country (label -> ISO code):
# the global click-count list gave Montenegro 2 stations and Kosovo 8
# (none playable in a browser), while per-country queries return far
# better material. Limit 300 gives the HTTPS-first picker plenty to
# choose the top 30 from; small countries simply return everything.
RADIO_PRIORITY_COUNTRIES = {
    "Albania": "AL",
    "Kosovo": "XK",
    "Italy": "IT",
    "UK": "GB",
    "Montenegro": "ME",
}
RADIO_PRIORITY_URL = (
    "https://de1.api.radio-browser.info/json/stations/search"
    "?hidebroken=true&order=clickcount&reverse=true&limit=300&countrycode={code}"
)
RADIO_PER_COUNTRY = 30
# Curated extra radio (Ed, 2026-12-26): free stations Radio Browser
# only lists over plain HTTP, which browsers block on the HTTPS
# player, so the HTTPS-first picker never reaches them. Each entry
# here is a verified free HTTPS stream added to its radio group on
# every rebuild (LBC: AAC 48 kbps stereo primary with the MP3
# 48 kbps mono stream kept as backup, CORS *, checked live
# 2026-12-26/27; Ed approved the AAC upgrade 2026-12-27).
# Dedupe in build_entries keeps exactly one copy if Radio Browser
# later lists a playable HTTPS version itself. Every entry needs
# a "category" folder (see _curated_category): a missing/invalid
# one is auto-detected from the name, so future additions land
# in the right folder with no manual sorting.
EXTRA_RADIO_STATIONS = [
    {"group": "📻 Radio UK", "name": "📻 LBC",
     "url": "https://media-ssl.musicradio.com/LBCLondon",
     "backups": ["https://media-ice.musicradio.com/LBCLondonMP3Low"],
     "category": "news-talk"},
    # KISS UK + BBC Radio 1Xtra (Ed, 2026-12-26): both free UK
    # stations missing from the Radio Browser pick. KISS (the old
    # Kiss 100) is Bauer's token-free MP3 (112 kbps, checked live
    # 2026-12-26; not Kenya's Kiss 100, a different station).
    # KISSTORY is deliberately NOT listed: its stream only works
    # with an skey token that can stop working at any time.
    # 1Xtra is the BBC's free HLS audio (320k, CORS *, segments
    # checked live 2026-12-26).
    {"group": "📻 Radio UK", "name": "📻 KISS UK",
     "url": "https://live-bauerkiss.sharp-stream.com/kiss100.mp3",
     "category": "pop",
     "logo": "https://cdn-profiles.tunein.com/s6004/images/logod.png"},
    {"group": "📻 Radio UK", "name": "📻 BBC Radio 1Xtra",
     "url": "https://as-hls-ww-live.akamaized.net/pool_92079267/"
            "live/ww/bbc_1xtra/bbc_1xtra.isml/"
            "bbc_1xtra-audio=320000.norewind.m3u8",
     "category": "hiphop",
     "logo": "https://cdn-profiles.tunein.com/s20277/images/logod.png"},
    # talkSPORT + talkSPORT 2 (Ed, 2026-12-27): free UK sport
    # radio. The stream Ed pasted was the talkSPORT TV channel
    # on LG Channels via Wurl, now 404 — talkSPORT TV only
    # lives inside FAST apps (Samsung/LG/Rakuten/Roku) and on
    # YouTube, with no free public stream of its own, so no
    # TV replacement is listed. The radio streams are News
    # Broadcasting's own (radio.talksport.com/stream redirects
    # to the first), AAC, token-free, audio checked live
    # 2026-12-27. A misfiled tokenised copy in Radio Uganda
    # is blocked in is_blocked below.
    {"group": "📻 Radio UK", "name": "📻 talkSPORT",
     "url": "https://talksport.live.stream.broadcasting.news/stream",
     "category": "sport",
     "logo": "https://upload.wikimedia.org/wikipedia/en/9/9d/"
             "Talksport_logo.png"},
    {"group": "📻 Radio UK", "name": "📻 talkSPORT 2",
     "url": "https://talksport.live.stream.broadcasting.news/stream2",
     "category": "sport",
     "logo": "https://upload.wikimedia.org/wikipedia/en/9/9d/"
             "Talksport_logo.png"},
    # Radio Shkodra (Ed, 2026-12-26): RTSH's Shkodra radio is not
    # in Radio Browser at all; this is its free public HLS stream
    # on the RTSH OTT CDN (AAC, CORS *, no token, checked live
    # 2026-12-26). Radio Ulqini was checked the same day and has
    # no public stream anywhere — FM and social pages only — so
    # it is deliberately not listed here.
    {"group": "📻 Radio Albania", "name": "📻 Radio Shkodra",
     "url": "https://edgecdnal1.albtvott.com/radioshkodra/index.m3u8",
     "category": "news-talk",
     "logo": "https://i0.wp.com/www.rtsh-shkodra.live/wp-content/"
             "uploads/2023/08/cropped-SHKODRA-150-%C3%97-150-px-1.png"
             "?fit=180%2C180&ssl=1"},
    # Radio Vala Rinore 94.7 (Ed, 2026-12-27, approved
    # exception to the feature freeze): Pristina, Kosovo,
    # Albanian pop/Top 40. Not in Radio Browser. Ed pasted
    # the station's HTTP Shoutcast link (browsers block HTTP
    # inside Eagle's HTTPS page); this is the secure stream
    # from the station's own site player (radiovalarinore.com),
    # 128 kbps MP3, CORS *, token-free, checked live
    # 2026-12-27. Logo is the official site icon from
    # radiovalarinore.com.
    {"group": "📻 Radio Kosovo", "name": "📻 Radio Vala Rinore 94.7",
     "url": "https://stream.rcast.net/61253",
     "category": "pop",
     "logo": "https://radiovalarinore.com/wp-content/uploads/"
             "2023/11/cropped-RVR_Logo_2010_Clear_BG.png"},
    # Radio Nacional 93.6 + Pri Radio (Ed, 2026-12-27, same
    # approved freeze exception): Tirana, Albania. Neither
    # stream is in the published playlist (the Radio
    # Nacional entries already there are Argentina's).
    # Nacional is the station's Zeno stream (MP3, token-free
    # at the listed address; Zeno redirects to a short-lived
    # signed host, so never hard-code the redirect target.
    # It answers 401 to a bare "Mozilla/5.0" user-agent but
    # 200 to real browsers and to the health-check probe,
    # checked live 2026-12-27). Its official site icon is
    # hotlink-blocked (403), so no logo rather than a broken
    # image. Pri Radio is its AsuraHosting Shoutcast stream
    # (128 kbps MP3, CORS *, icy-name "Pri Radio", site
    # priradio.net, checked live 2026-12-27); the official
    # site is bot-walled, so no logo either.
    {"group": "📻 Radio Albania", "name": "📻 Radio Nacional 93.6",
     "url": "https://stream.zeno.fm/vkqjn43uuptuv",
     "category": "news-talk"},
    {"group": "📻 Radio Albania", "name": "📻 Pri Radio",
     "url": "https://a1.asurahosting.com:8780/radio.mp3",
     "category": "pop"},
    # Radio Dielli (Ed, 2026-12-27, same approved freeze
    # exception): Albanian pop station, pasted by Ed.
    # MP3 128 kbps, CORS *, token-free, icy-name
    # "www.RadioDielli.com", checked live 2026-12-27.
    # Not in the published playlist.
    {"group": "📻 Radio Albania", "name": "📻 Radio Dielli",
     "url": "https://radiodielli.synology.me/listen/radiodielli/radio.mp3",
     "category": "pop"},
    # LBC News + Hot Hits UK (Ed, 2026-12-27, approved
    # exception to the feature freeze): both pasted by Ed
    # from streamurl.link and checked live 2026-12-27.
    # LBC News is Global's UK rolling-news station, separate
    # from main LBC above (AAC 48 kbps, CORS *, token-free,
    # icy-name "LBC News UK"). Hot Hits UK is a UK online
    # Top 40/dance/R&B station (MP3 192 kbps, CORS *,
    # token-free, icy-name "Hot Hits UK", song titles in
    # its metadata). Neither was in the published playlist.
    {"group": "📻 Radio UK", "name": "📻 LBC News",
     "url": "https://media-ssl.musicradio.com/LBCNewsUK",
     "category": "news-talk"},
    {"group": "📻 Radio UK", "name": "📻 Hot Hits UK",
     "url": "https://443-1.autopo.st/54/stream.mp3",
     "category": "pop"},
    # Heart Colchester + Radio Essex + Actual Radio (Ed,
    # 2026-12-27, same approved freeze exception, pasted
    # from streamurl.link). Heart Colchester is Global's
    # Heart Essex Colchester stream (MP3 128 kbps, CORS *,
    # icy-name "Heart Essex - Colchester"). Ed's Radio
    # Essex link (playoutonestreaming.com/proxy/essex) is
    # dead — it returns a lander page, no audio — so this
    # is the station's current Aiir stream from Radio
    # Browser (MP3 256 kbps, CORS *, icy-name "Radio
    # Essex - HQ Stream"; Aiir redirects to a short-lived
    # signed host, so never hard-code the redirect target).
    # Actual Radio is the Essex online station (MP3
    # 128 kbps, CORS *, icy-name "Actual Radio"). All
    # checked live 2026-12-27; none was in the playlist.
    {"group": "📻 Radio UK", "name": "📻 Heart Colchester",
     "url": "https://media-ssl.musicradio.com/HeartColchesterMP3",
     "category": "pop"},
    {"group": "📻 Radio UK", "name": "📻 Radio Essex",
     "url": "https://stream.aiir.com/ujzy590c3stvv",
     "category": "pop"},
    {"group": "📻 Radio UK", "name": "📻 Actual Radio",
     "url": "https://securestreams.autopo.st:1174/stream",
     "category": "pop"},
    # Capital UK + Capital Anthems (Ed, 2026-12-27, same
    # approved freeze exception): Global's UK pop stations,
    # MP3 128 kbps, CORS *, token-free, icy-names "Capital
    # UK" / "Capital Anthems", checked live 2026-12-27.
    # Capital UK was missing from the playlist (Radio
    # Browser lists only its plain-HTTP copy); Capital
    # Anthems was misfiled under Radio Mexico — that copy
    # is blocked in is_blocked below.
    {"group": "📻 Radio UK", "name": "📻 Capital UK",
     "url": "https://media-ssl.musicradio.com/CapitalUKMP3",
     "category": "pop"},
    {"group": "📻 Radio UK", "name": "📻 Capital Anthems",
     "url": "https://media-ssl.musicradio.com/CapitalAnthemsMP3",
     "category": "pop"},
    # Big Hits Radio (Ed, 2026-12-27, same approved freeze
    # exception): UK oldies/pop online station, pasted by
    # Ed. MP3 128 kbps, CORS *, token-free, checked live
    # 2026-12-27. Not in the published playlist.
    {"group": "📻 Radio UK", "name": "📻 Big Hits Radio",
     "url": "https://listen2.streamaudio.co/stream/bighitsradiouk",
     "category": "oldies"},
    # All Hit Radio (Ed, 2026-12-27, same approved freeze
    # exception): UK pop online station, pasted by Ed.
    # MP3, CORS *, token-free, checked live 2026-12-27.
    {"group": "📻 Radio UK", "name": "📻 All Hit Radio",
     "url": "https://streaming.broadcast.radio/all-hit-radio",
     "category": "pop"},
    # MIX 96.9 FM (Ed, 2026-12-28, approved exception to
    # the feature freeze): Barbados pop station, pasted by
    # Ed. MP3 128 kbps stereo, CORS for Eagle's origin,
    # token-free, icy-name "MIX 96.9 FM Barbados", checked
    # live 2026-12-28. Not in the published playlist
    # (Radio Barbados had only VOB 92.9 and HOTT 95.3).
    {"group": "📻 Radio Barbados", "name": "📻 MIX 96.9 FM",
     "url": "https://a4.asurahosting.com:6900/radio.mp3",
     "category": "pop"},
    # Mix 106 (Ed, 2026-12-28, same approved freeze
    # exception): Bermuda pop station, pasted by Ed.
    # MP3 160 kbps stereo, CORS *, token-free, checked
    # live 2026-12-28 (stream sends no icy-name/title).
    # Not in the published playlist (Radio Bermuda had
    # only Magic 102.7 FM and CRCB Internet Radio).
    {"group": "📻 Radio Bermuda", "name": "📻 Mix 106",
     "url": "https://edward-gecko.radioca.st/stream",
     "category": "pop"},
    # Shake The Radio (Ed, 2026-12-28, same approved freeze
    # exception): Miami/Florida, USA community station,
    # variety / classic rock / hits-pop (not reggae), pasted
    # by Ed. MP3 192 kbps stereo, CORS reflects Eagle's
    # origin, token-free, icy-name "Shake The Radio",
    # checked live 2026-12-28. Not in the published
    # playlist. Group is the established "Radio USA" label
    # (the United States radio folder).
    {"group": "📻 Radio USA", "name": "📻 Shake The Radio",
     "url": "https://s5.radio.co/s876cba693/listen",
     "category": "pop",
     "logo": "https://cdn-profiles.tunein.com/s232255/images/logod.png"},
    # Sensimedia Dancehall (Ed, 2026-12-28, same approved
    # freeze exception): Los Angeles, California, USA
    # dancehall/reggae station, pasted by Ed. MP3 192 kbps
    # stereo, CORS *, token-free, icy-name "Sensimedia
    # Dancehall Radio", icy-genre "Reggae Dancehall",
    # checked live 2026-12-28. Not in the published
    # playlist.
    {"group": "📻 Radio USA", "name": "📻 Sensimedia Dancehall",
     "url": "https://sensidancehall.radioca.st/",
     "category": "reggae",
     "logo": "https://cdn-profiles.tunein.com/s96736/images/logod.png"},
    # Shyrick Dancehall Radio (Ed, 2026-12-28, same
    # approved freeze exception): St. Louis, Missouri, USA
    # Jamaican dancehall/reggae station, pasted by Ed.
    # MP3 128 kbps stereo, CORS *, token-free, icy-name
    # "SHYRICK ENTERTAINMENT LLC Stream", icy-genre
    # "REGGAE", checked live 2026-12-28 (GET plays; HEAD
    # answers 400, builder probe is a GET and says live).
    # Not in the published playlist.
    {"group": "📻 Radio USA", "name": "📻 Shyrick Dancehall Radio",
     "url": "https://shyrick.radioca.st/stream",
     "category": "reggae"},
    # Reggae section fillers (Ed, 2026-12-26): top healthy HTTPS
    # true-reggae stations from Radio Browser (tag search, every
    # stream probed live 2026-12-26, reggaeton excluded) so the
    # new Reggae category is worthwhile from day one. Each keeps
    # its own country group; category "reggae" puts it in the
    # Reggae section. Dedupe above keeps one copy if the daily
    # top-30 pick later includes the same station.
    {"group": "📻 Radio France", "name": "📻 La Grosse Radio Reggae",
     "url": "https://hd.lagrosseradio.info/lagrosseradio-reggae-192.mp3",
     "category": "reggae"},
    {"group": "📻 Radio Brazil", "name": "📻 Radio Reggae Brasil",
     "url": "https://casthttps.suaradionanet.net/13805/stream",
     "category": "reggae"},
    {"group": "📻 Radio Jamaica", "name": "📻 Alpha Boys School Radio",
     "url": "https://alphaboys-live.streamguys1.com/alphaboys.mp3",
     "category": "reggae"},
    {"group": "📻 Radio France", "name": "📻 OUI FM Reggae",
     "url": "https://ouifmganja.ice.infomaniak.ch/ouifmganja-128.mp3",
     "category": "reggae"},
    {"group": "📻 Radio USA", "name": "📻 Roots Rock Reggae Hawaii",
     "url": "https://ice25.securenetsystems.net/RRRH",
     "category": "reggae"},
    {"group": "📻 Radio France", "name": "📻 Reggae.fr",
     "url": "https://listen.radioking.com/radio/50473/stream/87415",
     "category": "reggae"},
    {"group": "📻 Radio France", "name": "📻 Nova Reggae",
     "url": "https://nova-reggae.ice.infomaniak.ch/nova-reggae-128.mp3",
     "category": "reggae"},
    {"group": "📻 Radio USA", "name": "📻 Cool & Deadly Reggae FM",
     "url": "https://a13.asurahosting.com/listen/"
            "coolanddeadlyreggae.com/radio.mp3",
     "category": "reggae",
     "logo": "https://coolanddeadlyreggae.com/assets/djs/station-logo.png"},
    {"group": "📻 Radio France", "name": "📻 King Dub Radio",
     "url": "https://stream.rcast.net/66555",
     "category": "reggae"},
    {"group": "📻 Radio France", "name": "📻 Hotmix Reggae",
     "url": "https://streaming.hotmixradio.com/hotmix-reggae-en-mp3",
     "category": "reggae",
     "logo": "https://cdn.hotmixradio.com/hotmix-reggae-en-mp3.jpg"},
    {"group": "📻 Radio France", "name": "📻 Générations Dancehall",
     "url": "https://generations-dancehall.ice.infomaniak.ch/"
            "generations-dancehall.aac",
     "category": "reggae"},
    {"group": "📻 Radio Italy", "name": "📻 Rasta Nation Radio",
     "url": "https://a8.asurahosting.com/listen/bex_beat_radio/radio.mp3",
     "category": "reggae"},
    {"group": "📻 Radio Zimbabwe", "name": "📻 Reggae Ambassadors Radio",
     "url": "https://stream.zeno.fm/mvtbzpenhzzuv",
     "category": "reggae"},
    {"group": "📻 Radio UK", "name": "📻 Back A Bush Radio",
     "url": "https://backabushradio.com/stream",
     "category": "reggae",
     "logo": "https://backabushradio.com/icons/icon-512.png"},
    {"group": "📻 Radio USA", "name": "📻 Reggae Global Radio",
     "url": "https://ice42.securenetsystems.net/RGRADIO",
     "category": "reggae"},
    {"group": "📻 Radio USA", "name": "📻 Simply Irie",
     "url": "https://s6.autopo.st/proxy/simplyradio5?mp=/stream",
     "category": "reggae",
     "logo": "https://simplyradio.com/images/simplyradio-logo.png"},
    {"group": "📻 Radio UK", "name": "📻 Tuffbong Reggae Radio",
     "url": "https://s6.citrus3.com:11108/stream",
     "category": "reggae",
     "logo": "https://tuffbong-reggae-radio.web.app/apple-touch-icon.png"},
    {"group": "📻 Radio France", "name": "📻 Radio Dub's",
     "url": "https://a1.asurahosting.com/listen/radio_dubs/radio.mp3",
     "category": "reggae",
     "logo": "https://radiodubs.com/icon-512-v2.png"},
]
PRIORITY = [
    "My Channels", "Albanian", "Kosovo", "Italy", "UK", "Montenegro",
    "📻 Radio Albania", "📻 Radio Kosovo", "📻 Radio Italy",
    "📻 Radio UK", "📻 Radio Montenegro",
]
REQUIRED_GROUPS = [g for g in PRIORITY if g != "My Channels"]
RADIO_PREFIX = "📻 Radio "

# 📺 EPG (TV guide) Now/Next + guide grid. Sources are free and refreshed
# daily: Open-EPG country files, except the United States, where the
# Open-EPG file is ~320 MB of XML; the guide named in iptv-org's own
# playlist header (epg.kanya.io, keyed by iptv-org ids) matches well at a
# fraction of the size. Kosovo has no guide file of its own, so it uses
# the Albania file, which carries RTK/RTV21 etc. Countries were added
# 2026-12-22 only where a live probe matched a worthwhile share of Eagle
# channels with current programmes (Montenegro 1/2, Germany 76/165,
# France 76/184, Spain 39/272, Portugal 9/30, Netherlands 43/144,
# Poland 54/111, Turkiye 55/140, United States 316/1245, Romania 92/203,
# Serbia 19/30, Greece 19/65, Bulgaria 19/36, Croatia 8/17, Hungary
# 31/87, Sweden 27/116, Belgium 17/40, Austria 14/84, Switzerland 15/25,
# Canada 27/205). Low-match countries (Ireland, Denmark, Norway, Ukraine,
# Bosnia, North Macedonia) were left out rather than showing a near-empty
# guide. Guide JSON is written to epg/*.json during the same daily run;
# the player fetches one small file lazily per country.
# EPG trouble must never break the playlist: on any failure the previous
# guide file is kept and a warning is logged.
EPG_SOURCES = {
    "al": "https://www.open-epg.com/files/albania.xml.gz",
    "it": "https://www.open-epg.com/files/italy.xml.gz",
    "gb": "https://www.open-epg.com/files/unitedkingdom.xml.gz",
    "me": "https://www.open-epg.com/files/montenegro.xml.gz",
    "de": "https://www.open-epg.com/files/germany.xml.gz",
    "fr": "https://www.open-epg.com/files/france.xml.gz",
    "es": "https://www.open-epg.com/files/spain.xml.gz",
    "pt": "https://www.open-epg.com/files/portugal.xml.gz",
    "nl": "https://www.open-epg.com/files/netherlands.xml.gz",
    "pl": "https://www.open-epg.com/files/poland.xml.gz",
    "tr": "https://www.open-epg.com/files/turkey.xml.gz",
    "us": "https://epg.kanya.io/us/guide.xml.gz",
    "ro": "https://www.open-epg.com/files/romania.xml.gz",
    "rs": "https://www.open-epg.com/files/serbia.xml.gz",
    "gr": "https://www.open-epg.com/files/greece.xml.gz",
    "bg": "https://www.open-epg.com/files/bulgaria.xml.gz",
    "hr": "https://www.open-epg.com/files/croatia.xml.gz",
    "hu": "https://www.open-epg.com/files/hungary.xml.gz",
    "se": "https://www.open-epg.com/files/sweden.xml.gz",
    "be": "https://www.open-epg.com/files/belgium.xml.gz",
    "at": "https://www.open-epg.com/files/austria.xml.gz",
    "ch": "https://www.open-epg.com/files/switzerland.xml.gz",
    "ca": "https://www.open-epg.com/files/canada.xml.gz",
}
EPG_GROUPS = {  # playlist group -> guide code (Kosovo rides on Albania)
    "Albanian": "al",
    "Kosovo": "xk",
    "Italy": "it",
    "UK": "gb",
    "Montenegro": "me",
    "Germany": "de",
    "France": "fr",
    "Spain": "es",
    "Portugal": "pt",
    "Netherlands": "nl",
    "Poland": "pl",
    "Turkiye": "tr",
    "United States": "us",
    "Romania": "ro",
    "Serbia": "rs",
    "Greece": "gr",
    "Bulgaria": "bg",
    "Croatia": "hr",
    "Hungary": "hu",
    "Sweden": "se",
    "Belgium": "be",
    "Austria": "at",
    "Switzerland": "ch",
    "Canada": "ca",
}
# Radio groups whose country guide file also carries radio schedules
# (build 274, Ed/Claude 2026-12-27): the same Open-EPG files used for
# the TV guide contain e.g. LBC.uk, TalkSport.uk and BBCRadio1Xtra.uk
# with today's real listings. Albanian/Kosovo radio publishes no
# schedule in any free guide (the Albania file is TV-only), so those
# stations stay honestly blank for "On now" and rely on the stream's
# own now-playing song text instead. No hand-typed timetables.
EPG_RADIO_GROUPS = {
    "📻 Radio Albania": "al",
    "📻 Radio Kosovo": "xk",
    "📻 Radio Italy": "it",
    "📻 Radio UK": "gb",
    "📻 Radio Montenegro": "me",
    "📻 Radio Germany": "de",
    "📻 Radio France": "fr",
    "📻 Radio Spain": "es",
    "📻 Radio Portugal": "pt",
    "📻 Radio The Netherlands": "nl",
    "📻 Radio Poland": "pl",
    "📻 Radio USA": "us",
    "📻 Radio Romania": "ro",
    "📻 Radio Serbia": "rs",
    "📻 Radio Greece": "gr",
    "📻 Radio Bulgaria": "bg",
    "📻 Radio Croatia": "hr",
    "📻 Radio Hungary": "hu",
    "📻 Radio Sweden": "se",
    "📻 Radio Belgium": "be",
    "📻 Radio Austria": "at",
    "📻 Radio Switzerland": "ch",
    "📻 Radio Canada": "ca",
}
EPG_GROUP_SOURCE = {code: code for code in EPG_GROUPS.values()}
EPG_GROUP_SOURCE["xk"] = "al"  # Kosovo rides on the Albania guide file
# Matched-channel floors: below these a guide is treated as collapsed.
EPG_FLOORS = {
    "al": 10, "xk": 3, "it": 35, "gb": 25, "me": 1, "de": 35, "fr": 35,
    "es": 18, "pt": 4, "nl": 20, "pl": 25, "tr": 25, "us": 150,
    "ro": 45, "rs": 9, "gr": 9, "bg": 9, "hr": 4, "hu": 15, "se": 13,
    "be": 8, "at": 7, "ch": 7, "ca": 13,
}
# Guide-size guard: a single absurd country file must never stall the
# player. Current files are ~20-250 KB; 1 MB is a generous ceiling.
EPG_MAX_BYTES = 1_000_000
EPG_WARN_BYTES = 500_000

# Absolute floors protect a first run (or a missing/corrupt previous playlist).
# Relative thresholds below protect normal daily rebuilds from source collapse.
# Verified-only publishing (Ed, 2026-12-27, build 249): the
# playlist intentionally shrinks to channels proven working, so
# floors guard against collapse to near-nothing, not against the
# deliberate removal of unverified/dead channels. The probe-
# answered guard in apply_health_check is the real outage check.
ABSOLUTE_FLOORS = {
    "total": 1500,
    "tv": 1000,
    "radio": 250,
    "groups": 40,
    "Albanian": 5,
    "Kosovo": 2,
    "Italy": 25,
    "UK": 25,
    "Montenegro": 1,
    "📻 Radio Albania": 8,
    "📻 Radio Kosovo": 2,
    "📻 Radio Italy": 8,
    "📻 Radio UK": 8,
    "📻 Radio Montenegro": 5,
}
# A new build must retain at least these fractions of the previous playlist.
RELATIVE_FLOORS = {
    "total": 0.20,
    "tv": 0.20,
    "radio": 0.20,
    "groups": 0.40,
}
PRIORITY_RELATIVE_FLOOR = 0.25

# Backup streams + health check (Ed, 2026-12-22; sweep Ed,
# 2026-12-27). Duplicate copies of the same channel are merged
# into one entry; extra stream URLs ride in an eagle-backup
# EXTINF attribute (URL-encoded, pipe-separated) so the M3U stays
# valid for ordinary IPTV apps, which simply ignore it, while the
# Eagle TV players try backups before auto-skipping.
# Every candidate is health-probed in GitHub Actions on every
# rebuild and ONLY proven-working (or geo-alive, counted
# separately) channels are published (build 249). Before this
# only ~625 priority channels were probed and the other ~12,100
# were never checked — dead ones loaded for nothing.
HEALTH_GROUPS = ("Albanian", "Kosovo", "Italy", "UK", "Montenegro")
RADIO_HEALTH_GROUPS = tuple(
    f"📻 Radio {label}" for label in RADIO_PRIORITY_COUNTRIES
)
# Priority groups (daily-probed since build 182; now all are).
VERIFIED_GROUPS = HEALTH_GROUPS + RADIO_HEALTH_GROUPS
HEALTH_SWEEP_DAYS = 1  # every candidate probed every build
HEALTH_TIMEOUT_SECONDS = 4
HEALTH_WORKERS = 192  # build 253: deeper CORS/segment probe
MAX_BACKUP_STREAMS = 3
# Strike counter: soft-dead (5xx/timeout/connection) channels are
# hidden after this many consecutive dead sweeps; hard-dead
# (404/410/DNS gone, double-probed) hide on one sweep. Restricted
# or geo-blocked answers (401/403/451/429) are never struck.
# Counts + last-live dates persist in health-strikes.json (the
# daily workflow commits it back).
HEALTH_STRIKE_LIMIT = 8  # build 254: 3-hourly checks, ~24h of soft failures before unpublishing (no flapping)
HEALTH_STRIKES_FILE = "health-strikes.json"
# Verified badge freshness: a stream probed live keeps its badge
# for this many days. Publish grace is longer, so one timeout
# never wipes a channel that was working days ago: it is only
# unpublished after HEALTH_STRIKE_LIMIT dead probes or when the
# grace expires.
HEALTH_VERIFIED_DAYS = 4
HEALTH_GRACE_DAYS = 8
# Dead-logo cleanup: bounded HEAD checks on unique logo URLs,
# rotating through the full set over successive daily builds so
# no build hammers thousands of image hosts. Only a definitive
# 404/410 removes a logo; timeouts/403s keep it. A dead logo falls
# back to the next duplicate copy's logo (or the radio favicon), and
# is dropped entirely when no fallback exists. Never breaks a build.
LOGO_CHECK_MAX = 1200
LOGO_CHECK_WORKERS = 32
LOGO_CHECK_TIMEOUT_SECONDS = 3
# Probe-outage guards: a group that would lose over half its
# probed entries hides nothing, and if under this share of all
# probed streams answer at all, the probe itself is distrusted.
HEALTH_MIN_KEPT_FRACTION = 0.5
HEALTH_MIN_ANSWERED_FRACTION = 0.35

# Premium-looking brands. Keep this targeted: free public/FAST channels that merely
# share a word (e.g. Sky News, Blue Sky TV, Kan Bet radio) must not be removed.
BLOCKED = re.compile(r"""(?ix)
    (?<!\w)(?:
        Sky\s+(?:Cinema|Sports?|Crime|Documentaries|Investigation|Serie|Arte|Primafila)\b
        | SkyShowtime\b
        | Eurosport\b
        | Discovery\s+Channel\b
        | Cartoon\s+Network\b
        | Adult\s+Swim\b
        | Nickelodeon\b
        | Nick\s+Jr\.?\b
        | Comedy\s+Central\b
        | Zona\s+DAZN\b
        | Disney\s+(?:Channel|Jr\.?|Junior)\b
        | BabyTV\b
        | BBC\s+Earth\b
        | Star\s+Movies\b
        | Warner\s+(?:TV|Channel)\b
        | TLC\b
        | AMC\s+Break\b
        | NFL\s+Network\b
        | HBO\b
        | Cinemax\b
        | Showtime\b
        | Starz\b
        | DAZN\b
        | Premier\s+Sports\b
        | TNT\s+Sports\b
        | BT\s+Sport\b
        | Netflix\b
        | Amazon\s+Prime\b
        | (?:Paramount|Apple\s+TV)\+(?!\w)
    )
""")
# beIN is case-sensitive in its normal branding; this avoids matching ordinary
# phrases such as "be in ..." while catching beIN/beINSPORTS/BEIN variants.
BEIN_BLOCKED = re.compile(
    r"\bbeIN\b|\bbeIN(?=[A-Z0-9])|\bBEIN\b"
    r"|(?i:\bbe\s+in\s+(?:sports?|movies?|series|connect|drama|gourmet)\b)"
)
# Some premium-looking channels hide behind ordinary names but are served
# from a /bein/ stream path (Ed, 2026-12-23: Cartoonito MENA, Food Network
# EMEA, HGTV Arabia, National Geographic Middle East/Wild and Travel
# Channel EMEA). Block that path too, with two free exceptions that happen
# to be carried on the same CDN path: JeemTV and Baraem.
BEIN_PATH_BLOCKED = re.compile(r"/bein(?:/|_|-|$)", re.I)
BEIN_PATH_FREE_EXCEPTIONS = ("jeemtv", "jeem tv", "baraem")
# Labels appear as [Geo-blocked], [Not 24/7;Geo-blocked], [geo blocked], etc.
GEO_BLOCKED = re.compile(r"geo[\s_-]*blocked", re.I)
# Child safety (Ed, 2026-12-26, build 242): Eagle carries no adult
# channels. Hard filter on channel/group names, in English and the other
# Eagle languages where the word is unambiguous. Deliberately does not
# remove every use of "adult": adult-contemporary music (Stingray Pop
# Adult) stays, as do false friends like La Sexta / Sextavision (Spanish
# "sixth"), Sky News Extra and hardcore dance music.
ADULT_BLOCKED = re.compile(
    r"(?i)(?:\bxxx\b|\bporn\w*|\berot\w+|éroti\w+"
    r"|\bplayboy\b|\bhustler\b|\bpenthouse\b|\bbrazzers\b|\bonlyfans\b"
    r"|\bhentai\b|\bfetish\b|\bsoftcore\b|\bbdsm\b|\bmilf\b|\bcamgirl\w*"
    r"|\bstrip\s*club\b|\bstriptease\b|\bnude\b|\bnudity\b"
    r"|\bsex\b(?!\s+education\b)|\bsexy\b|\b18\s*\+|\+18\b"
    r"|\badult\w*\s+(?:animation|entertainment|movies?|films?|channels?|tv|content|only)\b"
    r"|\bpara\s+adultos\b|\bsolo\s+adulti\b|\bza\s+odrasle\b|\bpër\s+të\s+rritur\b"
    r"|yetişkin|взросл|доросл|эротик|еротик|порно|\bсекс\b"
    r"|إباحي|فحش|بالغان|अश्लील|वयस्क|成人|色情|アダルト|성인|음란"
    r"|^\s*adult\s*$)"
)
# iptv-org category names that mean adult content even when the channel
# name itself looks innocent; such entries are dropped in apply_categories.
ADULT_CATEGORIES = {"xxx", "adult", "erotic", "erotica", "porn", "pornography"}
EXTINF_RE = re.compile(r"^#EXTINF:-?\d+(?:\.\d+)?(?:\s+.*)?,(.+)$")
GROUP_RE = re.compile(r'group-title="([^"]*)"')


class PlaylistValidationError(RuntimeError):
    pass


@dataclass
class Entry:
    group: str
    name: str
    url: str
    text: str
    backups: tuple = ()
    source: str = "unknown"
    backup_sources: tuple = ()
    verified: bool = False
    # Ordered logo fallback chain (own logo, duplicate copies' logos,
    # radio favicon); internal only, never rendered as-is.
    logo_candidates: tuple = ()


def is_blocked(name, group="", urls=()):
    # TV Apollon + Vizion Plus (Ed, 2026-12-27, build 258):
    # Apollon's only stream needs a token key (403 without it;
    # tokens die when changed, same reason Kisstory was left
    # out) and Vizion Plus's Tring stream only allows its own
    # website in a browser (CORS ACAO https://www.vizionplus.tv
    # on master, variant and segment), so neither can honestly
    # play in Eagle. No clean alternative exists for either.
    # Blocked by name so upstream copies cannot drift back in.
    compact_name = re.sub(r"[^a-z0-9]", "", (name or "").lower())
    if compact_name.startswith(("tvapollon", "apollontv")) or \
            compact_name == "apollon" or "vizionplus" in compact_name:
        return True
    # Misfiled talkSPORT (Ed, 2026-12-27): Radio Browser lists
    # the UK station under Uganda with an ad-tracking tokenised
    # URL. The real UK stations are curated in
    # EXTRA_RADIO_STATIONS, so the Uganda copy is always dropped.
    if (group or "").strip().lower() == "📻 radio uganda" and \
            "talksport" in re.sub(r"[^a-z]", "", (name or "").lower()):
        return True
    # Misfiled 93 FM (build 274): Radio Browser lists a Brazilian
    # station (icy-name "Rádio 93 FM 93.1 MHz", Portuguese song
    # titles) under Radio Albania. Verified live 2026-12-27.
    # Block that exact stream in that group only; a genuine
    # Albanian 93 FM on another stream could still be added.
    if (group or "").strip().lower() == "📻 radio albania" and \
            compact_name == "93fm":
        _urls = (urls,) if isinstance(urls, str) else tuple(urls or ())
        if any("stream.zeno.fm/nxlpc8voddftv" in (u or "") for u in _urls):
            return True
    # Misfiled Capital Anthems (Ed, 2026-12-27): Radio Browser
    # lists the UK station under Mexico ("CAPITAL ANTHEMS UK:
    # The Songs Capital Made Famous - Londres Inglaterra",
    # same Global stream). The real UK station is curated in
    # EXTRA_RADIO_STATIONS, so the Mexico copy is always
    # dropped — otherwise it also blocks the curated entry
    # as a duplicate URL.
    if (group or "").strip().lower() == "📻 radio mexico" and \
            "capitalanthems" in compact_name:
        return True
    text = f"{group} {name}"
    if (
        BLOCKED.search(text)
        or BEIN_BLOCKED.search(text)
        or GEO_BLOCKED.search(text)
        or ADULT_BLOCKED.search(text)
    ):
        return True
    normalised_name = re.sub(r"\s+", " ", (name or "").strip().lower())
    if normalised_name.startswith(BEIN_PATH_FREE_EXCEPTIONS):
        return False
    if isinstance(urls, str):
        urls = (urls,)
    return any(
        BEIN_PATH_BLOCKED.search(urllib.parse.urlparse(url or "").path)
        for url in urls
    )


# Clean-stream filter (Ed, 2026-12-22): Eagle TV only carries streams that
# play openly. Rejected: FAST-app scraper hosts (Pluto/Samsung/Rakuten/...),
# tokenised/signed URLs (the kind that expire), and entries that need a
# spoofed referrer/cookie/user-agent header to play. Plain HTTP streams are
# deliberately KEPT for TV apps (see scheme_counts). The token rules are
# value-aware after auditing the live playlist: short static keys are common
# on legitimate free streams (CCTV auth=testpub,
# key=txiptv, radio sid=<station id>, /proxy/ radio hosting, /session/1/
# numbering) and must not be rejected; long/high-entropy values, signed-CDN
# parameters and embedded JWTs are the expiring kind.
FAST_SCRAPER_HOSTS = (
    "pluto.tv", "plutotv.net", "samsung.wurl.com", "samsungtvplus",
    "rakuten.tv", "xiaomi.tv", "tubitv.com", "tubi.io", "plex.tv",
    "plex.direct", "roku.com", "distro.tv", "xumo.com", "lgchannels",
    "vidaa.tv", "whaletvplus", "tclchannels",
    # Wurl is the FAST platforms' own delivery CDN (samsung/roku/plex/
    # xumo .wurl.tv) — same scraper streams, different suffix. Amagi
    # playout hosts are deliberately not listed: they also carry
    # broadcasters' own openly-listed free channels.
    # *.wurl.com/master/... is the same FAST delivery (LG/Samsung/
    # Rakuten/Vizio channel scrapes; the talkSPORT TV copy Ed
    # pasted 2026-12-27 was one, already 404) and *.transmit.live
    # is Wurl's other delivery domain — both rejected like wurl.tv.
    "wurl.tv", "wurl.com", "transmit.live",
    # jmp2.uk is iptv-org's redirector into the FAST platforms'
    # own CDNs (/plu- Pluto ~960 channels, /stvp- Samsung TV
    # Plus, /rok- Roku; Ed, 2026-12-27). All of it is rejected,
    # primary and backup alike: a non-Pluto channel that merely
    # has a jmp2 copy as a duplicate (Love Nature, Euronews
    # English, ducktv) keeps its real stream and logo — only
    # the jmp2 copy/backup is dropped at accept time. Amagi
    # playout hosts stay unlisted (see above), so platform-
    # tagged Amagi channels that play openly (samsung/rakuten
    # in the subdomain, amagi.tv host) are kept.
    "jmp2.uk",
)
# Signed-CDN / session parameters that are tokenised at any value length.
_STRONG_TOKEN_PARAMS = {
    "hdnts", "hdnea", "awsaccesskeyid", "auth_key", "hdauth", "av_vauth",
}
# Parameters that are only tokenised when the value looks signed (long).
_WEAK_TOKEN_PARAMS = {"token", "auth", "key", "session", "sid", "st", "hash", "acl"}
_SIGNATURE_PARAMS = {"sig", "sign", "signature", "hmac"}
_EXPIRY_PARAMS = {"e", "exp", "expires"}
_JWT_RE = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")
# Header-locked entries declare the spoofed header in the playlist:
#   #EXTVLCOPT:http-referrer=... / http-referer= / http-cookie= /
#   http-user-agent=...
#   #EXTHTTP:{"Referer":"...","Cookie":"...","User-Agent":"..."}
_HEADER_LOCKED_RE = re.compile(
    r"^#EXTVLCOPT:http-(?:referrer|referer|cookie|user-agent)\b"
    r'|^#EXTHTTP:.*"(?:referrer|referer|cookie|user-agent)"\s*:',
    re.I,
)
# /proxy/ and /relay/ are legitimate radio hosting and /session/<n>/ is
# plain numbering, so they are not rejected; DRM/auth endpoints are.
_TOKEN_PATH_RE = re.compile(r"/(?:token|auth|drm|widevine|fairplay)(?:/|\.|$)", re.I)
# Sanity guards: if the clean filter ever rejects a huge share of the
# playlist (or of Albanian/Kosovo), upstream has probably changed shape —
# fail the build and keep the previous playlist instead of gutting it.
CLEAN_MAX_REJECTED_FRACTION = 0.20
CLEAN_PRIORITY_MAX_REJECTED_FRACTION = 0.25


def _host_matches(hostname, patterns):
    host = (hostname or "").lower()
    return any(
        host == p or host.endswith("." + p) if "." in p else p in host
        for p in patterns
    )


def classify_clean_stream(url, block=None):
    """Return 'fast-host', 'tokenized' or 'header-locked' if the stream is
    not openly playable, else None. HTTP alone is never a reason."""
    if block:
        for line in block[1:]:
            if _HEADER_LOCKED_RE.match(line.strip()):
                return "header-locked"
    try:
        parsed = urllib.parse.urlparse(url)
    except (ValueError, UnicodeError):
        return None  # valid_stream_url() handles invalid URLs separately
    if _host_matches(parsed.hostname, FAST_SCRAPER_HOSTS):
        return "fast-host"
    if parsed.username or parsed.password:
        return "tokenized"  # embedded credentials
    if _JWT_RE.search(f"{parsed.path}?{parsed.query}"):
        return "tokenized"
    if _TOKEN_PATH_RE.search(parsed.path):
        return "tokenized"
    params = {}
    for key, value in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True):
        params.setdefault(key.lower(), []).append(value)
    for key, values in params.items():
        longest = max((len(v) for v in values), default=0)
        if key in _STRONG_TOKEN_PARAMS or key.startswith("x-amz-"):
            return "tokenized"
        if key == "policy" and longest >= 24:
            return "tokenized"  # CloudFront signed policy
        if key in _SIGNATURE_PARAMS and longest >= 16:
            return "tokenized"
        if key in _WEAK_TOKEN_PARAMS and longest >= 24:
            return "tokenized"
        if ("token" in key or "auth" in key) and longest >= 24:
            return "tokenized"
        # Session/token params under compound names (playsessionid,
        # wssession, RadioJar rj-tok). Cache-busters and region/language
        # params (nocache, cb, t, _, ver, region...) are not matched.
        if "session" in key and longest >= 16:
            return "tokenized"
        if (key == "tok" or key.endswith("-tok")) and longest >= 16:
            return "tokenized"
        # Akamai-style compound values: st=...~exp=...~acl=...~hmac=...
        if any("~exp=" in v or "~hmac=" in v for v in values):
            return "tokenized"
    # Expiry timestamp + a signature-ish companion (e.g. Rutube e=...&s=...)
    if params.keys() & _EXPIRY_PARAMS:
        for key in ("s", "sig", "signature", "hash", "hmac"):
            if any(len(v) >= 16 for v in params.get(key, [])):
                return "tokenized"
    return None


def valid_stream_url(url):
    if not url or any(ch.isspace() or ord(ch) < 32 for ch in url):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        # Accessing .port raises ValueError for an invalid/out-of-range port.
        _ = parsed.port
    except (ValueError, UnicodeError):
        return False
    return parsed.scheme.lower() in {"http", "https"} and bool(parsed.hostname)


GROUP_ALIASES = {
    "uk": "UK",
    "gb": "UK",  # display group stays UK; GB is the ISO/EPG code
    "united kingdom": "UK",
    "great britain": "UK",
    "united kingdom of great britain and northern ireland": "UK",
    "the united kingdom of great britain and northern ireland": "UK",
    "usa": "United States",
    "united states of america": "United States",
    "the united states of america": "United States",
    # Free-TV master group spellings (2026-12-27) mapped onto the
    # established iptv-org country groups.
    "korea": "South Korea",
    "turkey": "Turkiye",
    "trinidad": "Trinidad and Tobago",
    "日本 / japan": "Japan",
}



def _extinf_split(line):
    """Split EXTINF at first comma outside quotes -> (head, name)."""
    in_q = False
    for i, ch in enumerate(line):
        if ch == '"':
            in_q = not in_q
        elif ch == "," and not in_q:
            return line[:i], line[i + 1:]
    return line, ""

def _extinf_name(line):
    return _extinf_split(line)[1]

def _collapse_space(value):
    return re.sub(r"\s+", " ", (value or "").replace('"', "")).strip()


def _clean_group(group):
    group = _collapse_space(group)
    prefix = ""
    if group.startswith(RADIO_PREFIX.strip()):
        # Normalise any radio prefix spacing/casing to the canonical prefix.
        rest = re.sub(r"^📻\s*Radio\s+", "", group, flags=re.I)
        if rest != group:
            prefix, group = RADIO_PREFIX, rest
    group = GROUP_ALIASES.get(group.casefold(), group)
    if prefix and group == "United States":
        group = "USA"  # established radio label; avoids breaking pins/favourites
    return prefix + group


def _fallback_tvg_id(group, name, url):
    """Deterministic ID for entries with no upstream tvg-id.

    Based on normalised group + name + stream URL, so it is stable across
    daily rebuilds while the channel identity/stream stay the same, and
    unique where the same channel name appears on different streams.
    Existing upstream tvg-ids are never rewritten.
    """
    clean_name = re.sub(r"^📻\s*", "", _collapse_space(name))
    slug = unicodedata.normalize("NFKD", clean_name)
    slug = "".join(ch for ch in slug if not unicodedata.combining(ch)).lower()
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")[:48].strip("-") or "channel"
    digest = hashlib.sha256(
        f"{_clean_group(group).casefold()}\n{clean_name.casefold()}\n{url.strip()}".encode("utf-8")
    ).hexdigest()[:10]
    return f"eagle.{slug}.{digest}"


def parse_m3u(text, forced_group=None):
    """Parse raw candidates, returning (candidates, malformed_count).

    A candidate is a dict with group/name/url/block. Filtering, duplicate
    removal and URL validation happen in accept_candidate(), so the same
    parser can also measure the previous published playlist.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines and lines[0].startswith("#EXTM3U"):
        lines = lines[1:]

    candidates = []
    malformed = 0
    i = 0
    while i < len(lines):
        if not lines[i].startswith("#EXTINF"):
            # Orphan stream/metadata lines cannot be published safely.
            malformed += 1
            i += 1
            continue

        block = [lines[i]]
        i += 1
        while i < len(lines) and lines[i].startswith("#"):
            block.append(lines[i])
            i += 1

        if i >= len(lines):
            malformed += 1
            break
        stream = lines[i].strip()
        i += 1

        match = EXTINF_RE.match(block[0])
        # Attribute quotes must be balanced; otherwise players may parse the
        # name/group differently from this builder.
        if not match or block[0].count('"') % 2:
            malformed += 1
            continue
        name = _collapse_space(_extinf_name(block[0]))
        group_match = GROUP_RE.search(block[0])
        group = _clean_group(forced_group or (group_match.group(1) if group_match else ""))
        if not group:
            group = "International"
        if not name:
            malformed += 1
            continue
        candidates.append(
            {"group": group, "name": name, "url": stream, "block": block}
        )
    return candidates, malformed


TVG_ID_RE = re.compile(r'tvg-id="([^"]*)"')


BACKUP_ATTR_RE = re.compile(r'\s*eagle-backup="[^"]*"')
SOURCE_ATTR_RE = re.compile(r'\s*eagle-source="[^"]*"')
BACKUP_SOURCE_ATTR_RE = re.compile(r'\s*eagle-backup-source="[^"]*"')
SOURCE_VALUE_RE = re.compile(r'eagle-source="([^"]*)"')
VERIFIED_ATTR_RE = re.compile(r'\s*eagle-verified="[^"]*"')
VERIFIED_VALUE_RE = re.compile(r'eagle-verified="([^"]*)"')


def _clean_source(value):
    value = (value or "").strip().lower()
    return value if value in KNOWN_SOURCES else "unknown"


def _source_attrs(source, backup_sources=()):
    attrs = f' eagle-source="{_clean_source(source)}"'
    if backup_sources:
        attrs += ' eagle-backup-source="' + "|".join(
            _clean_source(x) for x in backup_sources) + '"'
    return attrs


def _verified_attr(verified):
    # "nocors" (build 253): alive HLS the browser cannot fetch
    # (no CORS) — no green dot, player hides it by default even
    # in its own country, unlike geo-alive.
    if verified == "nocors":
        return ' eagle-verified="nocors"'
    return ' eagle-verified="1"' if verified else ""


def _backup_attr(backups):
    encoded = "|".join(urllib.parse.quote(u, safe="") for u in backups)
    return f' eagle-backup="{encoded}"' if encoded else ""


LOGO_ATTR_RE = re.compile(r'\s*tvg-logo="[^"]*"')
LOGO_VALUE_RE = re.compile(r'tvg-logo="([^"]*)"')


def _clean_logo(value):
    """A publishable logo URL: HTTPS only (the player is HTTPS, so an
    HTTP logo is mixed content), no quotes/spaces that could break
    the EXTINF line. Anything else becomes "" (no logo)."""
    logo = _collapse_space(value)
    if not logo.lower().startswith("https://"):
        return ""
    if any(ch in logo for ch in '"<> \t'):
        return ""
    return logo


def _entry_logo(entry):
    match = LOGO_VALUE_RE.search(entry.text.splitlines()[0]) if entry.text else None
    return _clean_logo(match.group(1)) if match else ""


def _set_entry_logo(entry, logo):
    """Entry text with tvg-logo set to logo (or removed when empty)."""
    lines = entry.text.splitlines()
    lines[0] = LOGO_ATTR_RE.sub("", lines[0])
    if logo:
        lines[0] = re.sub(
            r"^(#EXTINF:-?\d+(?:\.\d+)?)",
            lambda m: m.group(1) + f' tvg-logo="{logo}"',
            lines[0],
            count=1,
        )
    entry.text = "\n".join(lines)
    return entry


def _entry_text(group, name, url, block=None, backups=(), source="unknown", backup_sources=(), verified=False, category="", logo=""):
    group = _clean_group(group)
    name = _collapse_space(name)
    if block:
        lines = list(block)
        if 'group-title="' in lines[0]:
            lines[0] = GROUP_RE.sub(f'group-title="{group}"', lines[0], count=1)
        else:
            lines[0] = re.sub(
                r"^(#EXTINF:-?\d+(?:\.\d+)?)",
                rf'\1 group-title="{group}"',
                lines[0],
                count=1,
            )
        # Trim/collapse whitespace inside known metadata attributes.
        for attr in ("tvg-name", "tvg-logo", "tvg-id"):
            lines[0] = re.sub(
                rf'{attr}="([^"]*)"',
                lambda m, a=attr: f'{a}="{_collapse_space(m.group(1))}"',
                lines[0],
                count=1,
            )
        # Logo fallback chain starts here: keep a clean HTTPS logo from
        # the source block, else use the candidate's logo (radio
        # favicon), else publish no logo rather than a broken one.
        logo_match = LOGO_VALUE_RE.search(lines[0])
        existing_logo = _clean_logo(logo_match.group(1)) if logo_match else ""
        chosen_logo = existing_logo or _clean_logo(logo)
        lines[0] = LOGO_ATTR_RE.sub("", lines[0])
        if chosen_logo:
            lines[0] = re.sub(
                r"^(#EXTINF:-?\d+(?:\.\d+)?)",
                lambda m: m.group(1) + f' tvg-logo="{chosen_logo}"',
                lines[0],
                count=1,
            )
        id_match = TVG_ID_RE.search(lines[0])
        if not id_match or not id_match.group(1).strip():
            fallback = _fallback_tvg_id(group, name, url)
            if id_match:
                lines[0] = TVG_ID_RE.sub(f'tvg-id="{fallback}"', lines[0], count=1)
            else:
                lines[0] = re.sub(
                    r"^(#EXTINF:-?\d+(?:\.\d+)?)",
                    rf'\1 tvg-id="{fallback}"',
                    lines[0],
                    count=1,
                )
        # Normalise the display name after the final comma.
        head, _tail = _extinf_split(lines[0])
        lines[0] = f"{head},{name}"
        lines[0] = BACKUP_SOURCE_ATTR_RE.sub("", lines[0])
        lines[0] = BACKUP_ATTR_RE.sub("", lines[0])
        lines[0] = SOURCE_ATTR_RE.sub("", lines[0])
        lines[0] = VERIFIED_ATTR_RE.sub("", lines[0])
        lines[0] = re.sub(r'\s*eagle-category="[^"]*"', "", lines[0])
        lines[0] = re.sub(
            r"^(#EXTINF:-?\d+(?:\.\d+)?)",
            lambda m: m.group(1) + _backup_attr(backups)
            + _source_attrs(source, backup_sources)
            + _verified_attr(verified)
            + (f' eagle-category="{category}"' if category else ""),
            lines[0],
            count=1,
        )
        # Minimal attributes (Grok sensible bits): publish only
        # tvg-id/tvg-name/tvg-logo/group-title plus Eagle's own tags,
        # and drop upstream side lines (#EXTVLCOPT etc. — header-locked
        # streams are already filtered out). Exact upstream tvg-id
        # format is preserved untouched for guide matching.
        head, _tail = _extinf_split(lines[0])
        if True:
            kept = re.sub(
                r'\s([a-zA-Z][a-zA-Z0-9_-]*)="[^"]*"',
                lambda m: m.group(0) if m.group(1) in (
                    "tvg-id", "tvg-name", "tvg-logo", "group-title")
                or m.group(1).startswith("eagle-") else "",
                head,
            )
            lines[0] = f"{kept},{name}"
        return "\n".join([lines[0], url])
    fallback = _fallback_tvg_id(group, name, url)
    clean_logo = _clean_logo(logo)
    return (
        f'#EXTINF:-1 tvg-id="{fallback}"'
        f'{" tvg-logo=\"" + clean_logo + "\"" if clean_logo else ""}'
        f'{_backup_attr(backups)}'
        f'{_source_attrs(source, backup_sources)}{_verified_attr(verified)}'
        f'{" eagle-category=\"" + category + "\"" if category else ""} '
        f'group-title="{group}",{name}\n{url}'
    )


def accept_candidate(candidate, seen, my_blocked, stats):
    group = _clean_group(candidate.get("group"))
    name = _collapse_space(candidate.get("name"))
    url = (candidate.get("url") or "").strip()
    if not group or not name:
        stats["malformed"] += 1
        return None
    if not valid_stream_url(url):
        stats["invalid_url"] += 1
        return None
    clean_reason = classify_clean_stream(url, candidate.get("block"))
    if clean_reason:
        stats[f"clean_{clean_reason}"] += 1
        if group in HEALTH_GROUPS:
            # jmp2.uk rejections are a deliberate, Ed-approved
            # removal (2026-12-27), and Pluto copies are a
            # large share of the UK source list (65 of 170), so
            # they must not trip the priority distrust guard
            # below. They still count in the clean totals and
            # are printed like every other priority rejection.
            # Free-TV master rejections are likewise expected
            # (its Italy shelf alone is 440 channels with many
            # FAST copies) and must not trip the guard either.
            if candidate.get("source") != "free-tv" and not _host_matches(
                    urllib.parse.urlparse(url).hostname, ("jmp2.uk",)):
                stats[f"clean_priority_{group}"] += 1
            print(f"Clean filter: rejecting {group} channel {name!r} ({clean_reason})")
        return None
    if url in seen:
        stats["duplicate"] += 1
        return None
    if is_blocked(name, group, url) or any(b in name.lower() for b in my_blocked):
        stats["blocked"] += 1
        return None
    seen.add(url)
    source = _clean_source(candidate.get("source"))
    # Curated backups (Ed, 2026-12-27): a station may carry
    # fallback streams (e.g. LBC's MP3 behind its AAC primary).
    # Each backup passes the same clean/blocked checks as a
    # primary and is marked seen so it cannot also publish as
    # a duplicate station elsewhere.
    backups = []
    for backup in candidate.get("backups") or ():
        backup = (backup or "").strip()
        if (not backup or backup == url or backup in seen
                or backup in backups
                or not valid_stream_url(backup)
                or classify_clean_stream(backup, candidate.get("block"))
                or is_blocked(name, group, backup)):
            continue
        backups.append(backup)
        seen.add(backup)
    backups = tuple(backups[:3])
    backup_sources = (source,) * len(backups)
    entry = Entry(group, name, url,
                  _entry_text(group, name, url, candidate.get("block"),
                              backups=backups,
                              source=source,
                              backup_sources=backup_sources,
                              category=_collapse_space(
                                  candidate.get("category")).lower(),
                              logo=candidate.get("logo") or ""),
                  backups=backups,
                  source=source,
                  backup_sources=backup_sources)
    logo = _entry_logo(entry)
    entry.logo_candidates = (logo,) if logo else ()
    return entry


def playlist_stats(entries):
    groups = Counter(entry.group for entry in entries)
    radio = sum(count for group, count in groups.items() if group.startswith(RADIO_PREFIX))
    return {
        "total": len(entries),
        "tv": len(entries) - radio,
        "radio": radio,
        "groups": len(groups),
        "group_counts": dict(groups),
        "source_counts": dict(Counter(
            _clean_source(getattr(entry, "source", "unknown"))
            for entry in entries)),
        "verified_counts": dict(Counter(
            entry.group for entry in entries
            if getattr(entry, "verified", False))),
    }


# 📊 System Status (Ed, 2026-12-26): tiny status.json written beside
# the playlist after a validated publish, so Settings can show real
# figures (counts, build time, added/removed vs the previous list)
# instead of illustrative ones. Failure never breaks the playlist.
STATUS_FILE = "status.json"
_COUNTRY_ALIASES = {
    "albanian": "albania",
    "usa": "united states",
    "united states of america": "united states",
    "uk": "united kingdom",
    "great britain": "united kingdom",
    "united kingdom of great britain and northern ireland": "united kingdom",
    "brunei darussalam": "brunei",
    "cabo verde": "cape verde",
    "coted ivoire": "ivory coast",
    "czechia": "czech republic",
    "iran islamic republic of": "iran",
    "islamic republic of iran": "iran",
    "republic of korea": "south korea",
    "democratic peoples republic of korea": "north korea",
    "republic of moldova": "moldova",
    "russian federation": "russia",
    "syrian arab republic": "syria",
    "taiwan republic of china": "taiwan",
    "türkiye": "turkiye",
    "united republic of tanzania": "tanzania",
    "bolivarian republic of venezuela": "venezuela",
    "state of palestine": "palestine",
    "holy see": "vatican city",
    "lao peoples democratic republic": "laos",
    "lao people's democratic republic": "laos",
    "republic of north macedonia": "north macedonia",
    "republic of the congo": "congo",
    "democratic republic of the congo": "dr congo",
}
_NON_COUNTRY_GROUPS = {"international", "my channels", "other", "undefined", ""}


def country_key(group):
    """Normalised country identity for a TV or radio group label."""
    name = group or ""
    if name.startswith(RADIO_PREFIX):
        name = name[len(RADIO_PREFIX):]
    name = re.sub(r"\s+", " ", name).strip().casefold()
    name = re.sub(r"^the\s+", "", name)
    name = name.replace(",", "")
    name = _COUNTRY_ALIASES.get(name, name)
    return "" if name in _NON_COUNTRY_GROUPS else name


def playlist_countries(entries):
    return len({key for key in (country_key(e.group) for e in entries) if key})


def _entry_key(group, name, url):
    return (group or "", re.sub(r"^📻\s*", "", name or "").strip(), url or "")


def previous_playlist_keys(path):
    if not path.exists():
        return None
    try:
        candidates, _malformed = parse_m3u(
            path.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return None
    keys = {_entry_key(c["group"], c["name"], c["url"]) for c in candidates}
    return keys or None


def write_status(base_dir, entries, stats, previous_keys, now=None,
                 removal_stats=None):
    """Write status.json for the just-published playlist. Caller wraps
    in try/except: a status failure must never undo the publish."""
    now = now or datetime.now(timezone.utc)
    utc = now.astimezone(timezone.utc)
    keys = {_entry_key(e.group, e.name, e.url) for e in entries}
    # Build ID (build 192): human-readable successful-build stamp
    # plus a short hash of the published entries, so anyone can
    # tell at a glance whether they see the latest playlist or an
    # old cached one. Deterministic for a given build + content.
    digest = hashlib.sha256(
        "\n".join(sorted("\x1f".join(key) for key in keys))
        .encode("utf-8")).hexdigest()[:6]
    payload = {
        "built_at": utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "build_id": utc.strftime("%Y%m%d-%H%M") + "-" + digest,
        "total": stats["total"],
        "tv": stats["tv"],
        "radio": stats["radio"],
        "countries": playlist_countries(entries),
        "healthy": True,
    }
    if previous_keys:
        payload["added"] = len(keys - previous_keys)
        payload["removed"] = len(previous_keys - keys)
    if removal_stats and removal_stats.get("health_probed"):
        payload["health"] = {
            "scope": "verified-only",
            "probed": removal_stats["health_probed"],
            "passed": removal_stats.get("health_passed", 0),
            "temporarily_failing": removal_stats.get("health_failing", 0),
            "awaiting_confirmation": removal_stats.get("health_awaiting", 0),
            "hidden_dead": removal_stats.get("health_hidden", 0),
            "hidden_hard_dead": removal_stats.get("health_hidden_hard", 0),
            "verified": removal_stats.get("health_verified_total", 0),
            "proven_working": removal_stats.get("health_proven", 0),
            "geo_alive": removal_stats.get("health_geo", 0),
            "browser_blocked_nocors": removal_stats.get(
                "health_nocors", 0),
            "unpublished_unverified": removal_stats.get(
                "health_unpublished", 0),
        }
    _atomic_write_text(
        Path(base_dir) / STATUS_FILE,
        json.dumps(payload, ensure_ascii=False, indent=1) + "\n")
    print(f"Status: {payload}")
    return payload


def validate_entries(entries, previous_stats=None, absolute_floors=None):
    """Raise PlaylistValidationError if entries are unsafe to publish."""
    floors = dict(ABSOLUTE_FLOORS if absolute_floors is None else absolute_floors)
    errors = []
    stats = playlist_stats(entries)

    seen = set()
    duplicates = 0
    malformed = 0
    invalid_urls = 0
    leaks = []
    clean_leaks = []
    for entry in entries:
        if entry.url in seen:
            duplicates += 1
        seen.add(entry.url)
        if not entry.group.strip() or not entry.name.strip() or not entry.text.startswith("#EXTINF"):
            malformed += 1
        if not valid_stream_url(entry.url):
            invalid_urls += 1
        for backup in entry.backups:
            if not valid_stream_url(backup) or backup == entry.url:
                invalid_urls += 1
        if is_blocked(entry.name, entry.group, (entry.url,) + tuple(entry.backups)):
            leaks.append(f"{entry.group}: {entry.name}")
        source_match = SOURCE_VALUE_RE.search(entry.text or "")
        if (not source_match
                or _clean_source(source_match.group(1)) != _clean_source(entry.source)
                or len(entry.backup_sources) != len(entry.backups)):
            malformed += 1
        verified_match = VERIFIED_VALUE_RE.search(entry.text or "")
        if bool(getattr(entry, "verified", False)) != bool(
                verified_match and verified_match.group(1) == "1"):
            malformed += 1
        if getattr(entry, "verified", False) and (
                not entry.url.lower().startswith("https://")):
            malformed += 1
        block = entry.text.splitlines()[:-1] if entry.text else []
        for stream in (entry.url,) + tuple(entry.backups):
            reason = classify_clean_stream(stream, block)
            if reason:
                clean_leaks.append(f"{entry.group}: {entry.name} ({reason})")
                break
    if duplicates:
        errors.append(f"{duplicates} duplicate stream URL(s) remain")
    if malformed:
        errors.append(f"{malformed} malformed entr{'y' if malformed == 1 else 'ies'} remain")
    if invalid_urls:
        errors.append(f"{invalid_urls} non-http(s)/invalid stream URL(s) remain")
    if leaks:
        errors.append(
            "premium/adult/geo-blocked leak(s) remain: " + "; ".join(leaks[:10])
        )
    if clean_leaks:
        errors.append(
            "clean-stream leak(s) remain: " + "; ".join(clean_leaks[:10])
        )

    for key in ("total", "tv", "radio", "groups"):
        floor = floors.get(key, 0)
        if stats[key] < floor:
            errors.append(f"{key} count {stats[key]} is below absolute floor {floor}")

    for group in REQUIRED_GROUPS:
        count = stats["group_counts"].get(group, 0)
        floor = floors.get(group, 1)
        if count < floor:
            errors.append(f"required group {group!r} has {count}, below floor {floor}")

    if previous_stats and previous_stats.get("total", 0) >= 1000:
        for key, fraction in RELATIVE_FLOORS.items():
            previous = previous_stats.get(key, 0)
            minimum = int(previous * fraction)
            if stats[key] < minimum:
                errors.append(
                    f"{key} count collapsed from {previous} to {stats[key]} "
                    f"(minimum {minimum}, {fraction:.0%} of previous)"
                )
        previous_groups = previous_stats.get("group_counts", {})
        for group in REQUIRED_GROUPS:
            previous = previous_groups.get(group, 0)
            if previous:
                minimum = max(1, int(previous * PRIORITY_RELATIVE_FLOOR))
                count = stats["group_counts"].get(group, 0)
                if count < minimum:
                    errors.append(
                        f"required group {group!r} collapsed from {previous} to {count} "
                        f"(minimum {minimum})"
                    )

    if errors:
        raise PlaylistValidationError("; ".join(errors))
    return stats


def previous_playlist_stats(path):
    if not path.exists():
        return None
    try:
        candidates, malformed = parse_m3u(path.read_text(encoding="utf-8", errors="ignore"))
    except OSError:
        return None
    entries = []
    for c in candidates:
        m = SOURCE_VALUE_RE.search(c["block"][0]) if c.get("block") else None
        source = _clean_source(m.group(1)) if m else "unknown"
        entries.append(Entry(
            c["group"], c["name"], c["url"],
            _entry_text(c["group"], c["name"], c["url"], c["block"],
                        source=source),
            source=source))
    if not entries:
        return None
    stats = playlist_stats(entries)
    stats["malformed"] = malformed
    return stats


def fetch_text(url):
    return urllib.request.urlopen(url, timeout=90).read().decode("utf-8", "ignore")


def _fetch_radio_url(url):
    request = urllib.request.Request(url, headers={"User-Agent": "EagleTV/1.0"})
    return json.loads(urllib.request.urlopen(request, timeout=90).read().decode("utf-8", "ignore"))


def fetch_radio():
    """Global station list plus per-country priority fetches.

    Priority stations come first, tagged with their Eagle country label,
    and the global copies of those countries are dropped so selection
    uses the richer per-country material. If a per-country fetch fails,
    that country's global stations are kept as the fallback.
    """
    stations = _fetch_radio_url(RADIO_URL)
    priority = []
    fetched_codes = set()
    for label, code in RADIO_PRIORITY_COUNTRIES.items():
        try:
            country_stations = _fetch_radio_url(
                RADIO_PRIORITY_URL.format(code=code))
        except Exception as exc:
            print(f"radio priority fetch {label} failed ({exc}) — "
                  "falling back to global list", file=sys.stderr)
            continue
        if not country_stations:
            print(f"radio priority fetch {label} returned nothing — "
                  "falling back to global list", file=sys.stderr)
            continue
        fetched_codes.add(code)
        for station in country_stations:
            tagged = dict(station)
            tagged["_eagle_country"] = label
            priority.append(tagged)
        print(f"Radio priority {label}: {len(country_stations)} candidates")
    rest = [
        station for station in stations
        if (station.get("countrycode") or "").upper() not in fetched_codes
    ]
    return priority + rest


_RADIO_CODEC_RANK = {"MP3": 0, "AAC": 1, "AAC+": 2, "OGG": 3, "OPUS": 3}


def _radio_stream(station):
    return (station.get("url_resolved") or station.get("url") or "").strip()


def _radio_unhealthy(station):
    """Radio Browser health fields (Ed, 2026-12-25): only stations
    whose last check passed (lastcheckok == 1) with no SSL error
    (ssl_error == 0) get picked. A live count that day showed this
    strict rule drops only a handful of extra stations versus the
    old lenient one, and every country keeps its top-30 slots."""
    if station.get("lastcheckok") != 1:
        return True
    if station.get("ssl_error"):
        return True
    return False


def _radio_sort_key(station):
    """HTTPS first (browsers block plain HTTP on the HTTPS player),
    then healthy, browser-friendly codec, popular, recently checked."""
    stream = _radio_stream(station)
    lastcheck = station.get("lastchecktime") or ""
    try:
        checked = datetime.fromisoformat(
            lastcheck.replace("Z", "+00:00")).timestamp()
    except (ValueError, AttributeError):
        checked = 0
    return (
        0 if stream.lower().startswith("https://") else 1,
        0 if station.get("lastcheckok") == 1 else 1,
        _RADIO_CODEC_RANK.get((station.get("codec") or "").upper(), 4),
        -(station.get("clickcount") or 0),
        -(station.get("votes") or 0),
        -checked,
    )


# Radio themes (Ed, 2026-12-25): group the stations we already have
# by theme/mood — no new stations, and never a plain-HTTP stream the
# browser would block. Radio Browser tags decide the theme; the
# station name is the fallback. Stored as eagle-category="<key>",
# which ordinary IPTV apps ignore; the player turns keys into
# localised theme names (Chill & Ambient, Jazz & Blues, ...).
# Order is the tie-break only (specific genres first, generic
# pop/news last); the score in _radio_theme decides. Keywords are
# matched against Radio Browser tags (exact tag = strong, keyword
# inside a tag = weaker) and the station name. Weak/generic words
# that used to misfile stations are deliberately absent: "public
# radio" put Heart 80s/Gold/Heart Dance in News & Talk, and the
# name word "world" put BBC World Service in Folk & World.
RADIO_THEMES = [
    ("sport", ("sport", "sports", "football", "soccer", "calcio",
               "futbol", "fútbol", "deporte", "deportes", "esporte",
               "basketball", "tennis", "cricket", "rugby", "racing",
               "motorsport", "formula 1", "baseball", "hockey",
               "golf", "boxing", "mma", "ufc", "espn", "talksport")),
    # Reggae & Dancehall: decided by _is_reggae_station below, so
    # a station that merely carries a reggae tag among many
    # (BBC 6 Music, KEXP) stays in its real theme and reggaeton
    # never counts as reggae (it is Latin, under folk-world).
    ("reggae", ("reggae", "dancehall", "rocksteady")),
    ("disco", ("disco", "funk", "boogie", "italo disco",
               "nu disco", "disco funk")),
    ("dance", ("dance", "electronic", "house", "deep house",
               "tech house", "techno", "trance", "edm", "electro",
               "dubstep", "drum and bass", "dnb", "garage",
               "hardstyle", "hardcore", "rave", "ibiza", "minimal", "club",
               "progressive", "amapiano", "bass music")),
    ("hiphop", ("hip hop", "hip-hop", "rap", "rnb", "r&b", "soul",
                "urban", "grime", "trap")),
    ("jazz", ("jazz", "blues", "swing", "bossa", "bossa nova",
              "smooth jazz")),
    ("classical", ("classical", "opera", "baroque", "symphony",
                   "orchestral")),
    ("rock", ("rock", "metal", "punk", "alternative", "indie",
              "grunge", "emo", "classic rock", "hard rock")),
    ("chill", ("chillout", "chill", "ambient", "lounge", "relax",
               "meditation", "mantra", "yoga", "sleep", "spa",
               "downtempo", "lofi", "lo-fi", "easy listening",
               "new age", "birdsong", "nature sounds")),
    ("folk-world", ("folk", "world music", "country", "latin",
                    "salsa", "merengue", "cumbia", "bachata",
                    "reggaeton", "tropical", "ethnic",
                    "traditional", "bollywood", "celtic",
                    "flamenco", "tango", "afrobeat",
                    "african music", "balkan", "americana",
                    "bluegrass")),
    ("faith", ("religious", "gospel", "christian", "islam",
               "islamic", "quran", "holy quran", "church",
               "spiritual", "worship", "catholic", "evangelical",
               "adhan", "muslim", "buddhist", "hindu")),
    ("kids", ("kids", "children", "childrens", "family", "baby")),
    ("oldies", ("oldies", "retro", "classic hits", "golden",
                "evergreen", "schlager", "nostalgia",
                "golden oldies")),
    ("pop", ("pop", "hits", "top 40", "chart", "charts",
             "adult contemporary", "hot ac", "k-pop", "kpop")),
    ("news-talk", ("news", "talk", "speech", "politics",
                   "current affairs", "noticias", "nachrichten",
                   "news talk", "comedy")),
]

# Decade tags/names are oldies evidence, but weak: a pop station
# tagged only "1980s" (Heart 80s) must not outscore its pop tag.
_RADIO_DECADE_WORDS = ("1960s", "1970s", "1980s", "1990s", "2000s",
                       "60s", "70s", "80s", "90s")

# Name words too generic to score from the name alone (they still
# score as exact Radio Browser tags).
_RADIO_NAME_WEAK = {"family", "golden", "latin", "traditional",
                    "spiritual", "urban", "chart", "charts", "club"}

# Known stations whose tags/name mislead, by normalised name
# (lowercase, punctuation stripped). Checked before scoring.
RADIO_CATEGORY_OVERRIDES = {
    "bbc world service": "news-talk",
    "bbc arabic": "news-talk",
    "bbc radio 5 live": "sport",
    "bbc radio 5 live sports extra": "sport",
    "heart 80s": "oldies",
    "heart 90s": "oldies",
    "heart dance": "dance",
    "gold": "oldies",
    "magic radio uk": "pop",
    "smooth christmas": "pop",
    "magic christmas uk": "pop",
    "liquid dnb": "dance",
    "birdsong radio": "chill",
    "classic fm christmas": "classical",
    "worldwide fm": "jazz",
    "rte radio 1": "news-talk",
    "rté radio 1": "news-talk",
}


_REGGAE_TAGS = {
    "reggae", "roots reggae", "dub", "dub reggae", "dancehall",
    "ska", "ragga", "rocksteady", "lovers rock",
}


def _is_reggae_station(station):
    """True reggae (Ed, 2026-12-26): reggae/dancehall/rocksteady
    in the name (word match, so reggaeton does not count), or
    reggae-family tags making up at least half the station's
    tags. A lone reggae tag on an eclectic station is not enough.
    """
    name = " " + re.sub(
        r"[^a-z0-9&+ -]+", " ",
        (station.get("name") or "").lower()) + " "
    if re.search(r"(?<![a-z0-9])(reggae|dancehall|rocksteady)"
                 r"(?![a-z0-9])", name):
        return True
    tags = [t.strip().lower()
            for t in (station.get("tags") or "").split(",") if t.strip()]
    if not tags:
        return False
    family = sum(1 for t in tags if t in _REGGAE_TAGS)
    return family > 0 and family * 2 >= len(tags)


def _radio_word_in(word, hay):
    return re.search(r"(?<![a-z0-9])" + re.escape(word) +
                     r"(?![a-z0-9])", hay) is not None


def _radio_theme(station):
    """Theme key for a Radio Browser station, or "" if unknown.

    Scored, not first-match (Ed, 2026-12-27): an exact tag is
    strong evidence (4), a keyword inside a longer tag weaker
    (2, e.g. "classic rock" -> rock, "local news" -> news), a
    name keyword strong (3). A station needs 3+ to join a
    folder, so one incidental tag among many cannot misfile it
    and generic stations stay in More radio.
    """
    raw_name = (station.get("name") or "").strip()
    plain = re.sub(r"\s+", " ", re.sub(
        r"[^a-z0-9&+ à-ÿ-]+", " ", raw_name.lower())).strip()
    plain = plain.replace("📻", "").strip()
    if plain in RADIO_CATEGORY_OVERRIDES:
        return RADIO_CATEGORY_OVERRIDES[plain]
    if _is_reggae_station(station):
        return "reggae"
    tags = [t.strip().lower()
            for t in (station.get("tags") or "").split(",") if t.strip()]
    name_hay = " " + re.sub(r"[^a-z0-9&+ -]+", " ",
                            raw_name.lower()) + " "
    # Keyword-stuffed names (DJ chart spam listing every genre)
    # carry no signal; only their tags count.
    if len(raw_name) > 90:
        name_hay = " "
    scores = {}
    for key, words in RADIO_THEMES:
        if key == "reggae":
            continue  # decided above; a stray tag must not pull it in
        score = 0
        for word in words:
            if word in tags:
                score += 4
            elif any(_radio_word_in(word, " " + tag + " ")
                     for tag in tags):
                score += 2
            if _radio_word_in(word, name_hay):
                score += 2 if word in _RADIO_NAME_WEAK else 3
        if key == "oldies":
            for word in _RADIO_DECADE_WORDS:
                if word in tags or _radio_word_in(word, name_hay):
                    score += 3 if score == 0 else 1
                    break
        if score:
            scores[key] = score
    if not scores:
        return ""
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    best_key, best_score = ranked[0]
    # Sport must clearly win: general stations often carry one
    # sports tag beside news/talk (ADN, Blu Radio, ZBS) and are
    # not sport stations. A sport name, or a clear margin over
    # the runner-up (Radio Marca, talkSPORT), still qualifies.
    if best_key == "sport" and len(ranked) > 1 and \
            best_score - ranked[1][1] < 2 and not any(
                _radio_word_in(w, name_hay)
                for w in dict(RADIO_THEMES)["sport"]):
        best_key, best_score = ranked[1]
    return best_key if best_score >= 3 else ""


def _curated_category(station):
    """Folder for a curated EXTRA_RADIO_STATIONS entry.

    Future additions (Ed, 2026-12-27): whatever Ed adds must land
    straight in its correct category folder automatically. Give
    each curated entry a "category" from RADIO_THEMES (sport,
    reggae, disco, dance, hiphop, jazz, classical, rock, chill,
    folk-world, faith, kids, oldies, pop, news-talk). If it is
    missing or not a real folder, the folder is auto-detected
    from the station name (and "tags" if supplied) with the same
    scoring as Radio Browser stations — no manual sorting, and
    it survives every daily rebuild either way.
    """
    cat = (station.get("category") or "").strip().lower()
    if cat in {key for key, _ in RADIO_THEMES}:
        return cat
    detected = _radio_theme({
        "name": station.get("name", ""),
        "tags": station.get("tags", ""),
    })
    if not detected:
        print(f"curated radio {station.get('name')!r}: no valid "
              f"category and none detected — More radio",
              file=sys.stderr)
    return detected


def load_my_blocked(base_dir):
    path = base_dir / "blocked.txt"
    if not path.exists():
        return []
    return [
        line.strip().lower()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


# ------------------------------------------------- backups + health ----
_IDENTITY_QUALITY = {"hd", "fhd", "uhd", "4k", "8k", "sd", "hevc", "h264"}
_IDENTITY_COUNTRY_TOKENS = {
    "Albanian": {"albania", "albanian"},
    "Kosovo": {"kosovo"},
    "Italy": {"italy", "italian"},
    "UK": {"uk"},
    "Montenegro": {"montenegro"},
}


def _identity_name(name, group):
    """Normalised channel name for duplicate detection. Quality tags,
    parentheticals, circled symbols (e.g. the Free-TV Ⓢ mark) and a
    trailing country word are dropped; regional words are kept, so
    Rai 3 Friuli and ABC TV NSW stay separate channels."""
    text = "".join(ch for ch in (name or "") if unicodedata.category(ch) != "So")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    tokens = [
        t for t in re.split(r"[^a-z0-9]+", text)
        if t and t not in _IDENTITY_QUALITY and not re.fullmatch(r"\d{3,4}p", t)
    ]
    country_tokens = _IDENTITY_COUNTRY_TOKENS.get(group, set())
    while tokens and tokens[-1] in country_tokens:
        tokens.pop()
    return "".join(tokens)


def _channel_identity(entry):
    """Same-channel key, or None when merging would be guesswork.

    Upstream tvg-id (feed suffix stripped) + normalised name merges e.g.
    A2 CNN / A2 CNN Albania and SD/HD copies, while regional feeds with
    different names stay separate. Without an upstream tvg-id, only radio
    and Ed's priority countries merge on name alone.
    """
    match = TVG_ID_RE.search(entry.text.splitlines()[0]) if entry.text else None
    tvg_id = match.group(1).strip().lower() if match else ""
    if tvg_id and not tvg_id.startswith("eagle."):
        return (entry.group, "tvg", tvg_id.split("@", 1)[0],
                _identity_name(entry.name, entry.group))
    if entry.group.startswith(RADIO_PREFIX) or entry.group in (
        "Albanian", "Kosovo", "Italy", "UK", "Montenegro",
    ):
        return (entry.group, "name", _identity_name(entry.name, entry.group))
    return None


def _with_streams(entry, streams, verified=None):
    """Entry with streams[0] as primary and the rest as backups, keeping
    the first-seen name/logo/tvg-id metadata. Streams are (url, source)
    pairs so provenance follows whichever copy becomes primary."""
    pairs = [(u, _clean_source(src)) if isinstance((u, src), tuple) else (u, "unknown")
             for u, src in [(x if isinstance(x, tuple) else (x, "unknown"))
                            for x in streams]]
    primary, source = pairs[0]
    backups = tuple(u for u, _ in pairs[1:1 + MAX_BACKUP_STREAMS])
    backup_sources = tuple(src for _, src in pairs[1:1 + MAX_BACKUP_STREAMS])
    lines = entry.text.splitlines()
    lines[0] = BACKUP_SOURCE_ATTR_RE.sub("", lines[0])
    lines[0] = BACKUP_ATTR_RE.sub("", lines[0])
    lines[0] = SOURCE_ATTR_RE.sub("", lines[0])
    lines[0] = VERIFIED_ATTR_RE.sub("", lines[0])
    lines[0] = re.sub(
        r"^(#EXTINF:-?\d+(?:\.\d+)?)",
        lambda m: m.group(1) + _backup_attr(backups)
        + _source_attrs(source, backup_sources)
        + _verified_attr(entry.verified if verified is None else verified),
        lines[0],
        count=1,
    )
    stored_verified = entry.verified if verified is None else verified
    return Entry(entry.group, entry.name, primary,
                 "\n".join(lines[:-1] + [primary]), backups,
                 source, backup_sources,
                 bool(stored_verified) and stored_verified != "nocors",
                 entry.logo_candidates)


def merge_duplicate_channels(entries, stats):
    """Merge duplicate copies of the same channel into one entry with
    backup streams. HTTPS is preferred as primary (browsers block plain
    HTTP on the HTTPS player); source order breaks ties."""
    merged = []
    by_identity = {}

    def entry_streams(entry):
        # Curated backups (e.g. LBC's MP3 behind its AAC primary)
        # are part of the entry and must survive merging; dropping
        # them here silently lost LBC's backup in the published
        # playlist (checked live 2026-12-28).
        return [(entry.url, entry.source)] + list(zip(
            entry.backups,
            entry.backup_sources or ("unknown",) * len(entry.backups)))

    for entry in entries:
        identity = _channel_identity(entry)
        if identity is None or identity not in by_identity:
            if identity is not None:
                by_identity[identity] = len(merged)
            merged.append([entry, entry_streams(entry)])
            continue
        slot = merged[by_identity[identity]]
        for pair in entry_streams(entry):
            if pair[0] not in [u for u, _ in slot[1]]:
                slot[1].append(pair)
                stats["backup_stream"] += 1
        # Logo fallback chain: every duplicate copy's logo is a
        # candidate, in source order, so a copy with no logo (or a
        # dead one, caught later) can fall back to a sibling's.
        for logo in entry.logo_candidates or ((_entry_logo(entry),)
                                              if _entry_logo(entry) else ()):
            if logo and logo not in slot[0].logo_candidates:
                slot[0].logo_candidates = slot[0].logo_candidates + (logo,)
    result = []
    for entry, streams in merged:
        if len(streams) > 1:
            # Prefer HTTPS, then HLS (.m3u8 adapts quality and is
            # what the player handles best), then source order.
            streams = sorted(
                streams,
                key=lambda pair: (
                    0 if pair[0].lower().startswith("https://") else 1,
                    # Ed's own primary (extra.txt replacement /
                    # curated) stays primary over an HLS backup:
                    # he chose that stream, e.g. a stereo upgrade
                    # replacing a mono HLS copy (2026-12-28).
                    0 if (getattr(entry, "source", "") == "user"
                          and pair[0] == entry.url) else 1,
                    0 if ".m3u8" in pair[0].lower().split("?", 1)[0] else 1,
                    streams.index(pair)),
            )
            stats["merged_duplicate"] += 1
        merged_entry = _with_streams(entry, streams)
        if not _entry_logo(merged_entry) and merged_entry.logo_candidates:
            _set_entry_logo(merged_entry, merged_entry.logo_candidates[0])
        result.append(merged_entry)
    return result


# Build 253 (Ed): a green dot must mean "plays in a browser",
# not merely "a server answered". hls.js fetches HLS manifests,
# variant playlists, segments and keys with fetch/XHR, so every
# one needs CORS allowing Eagle's origin; a manifest that
# answers 200 without Access-Control-Allow-Origin loads for
# nothing on LG/Chromium (sample 2026-12-27: 20/316 verified TV
# manifests had no usable CORS, e.g. Pluto via jmp2.uk sending
# ACAO http://pluto.tv). Native <video>/<audio> streams (MP3,
# AAC, MP4) need no CORS and are not penalised for lacking it.
EAGLE_ORIGIN = "https://eagle-tv.pages.dev"


def _cors_allows_eagle(headers):
    value = (headers.get("Access-Control-Allow-Origin") or "").strip()
    return value == "*" or value == EAGLE_ORIGIN


def _probe_fetch(url, timeout, read_bytes):
    """(status-or-error-kind, headers, body, final_url)."""
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "Mozilla/5.0 EagleTV/1.0 health-check",
                 "Origin": EAGLE_ORIGIN,
                 "Range": f"bytes=0-{read_bytes - 1}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return (response.status, response.headers,
                    response.read(read_bytes), response.geturl())
    except urllib.error.HTTPError as exc:
        return exc.code, exc.headers, b"", url
    except (ssl.SSLError, ssl.CertificateError):
        return "uncertain", {}, b"", url
    except urllib.error.URLError as exc:
        if isinstance(getattr(exc, "reason", None), socket.gaierror):
            return "hard", {}, b"", url
        return "soft", {}, b"", url
    except (socket.timeout, TimeoutError, ConnectionError, OSError):
        return "soft", {}, b"", url
    except Exception:
        return "uncertain", {}, b"", url


def _status_verdict(status):
    if isinstance(status, str):
        return status
    if 200 <= status < 300:
        return "live"
    if status in (404, 410):
        return "hard"
    if status >= 500:
        return "soft"
    if status in (403, 451):
        return "geo"
    return "uncertain"


def _hls_child_verdict(url, timeout, depth):
    """Follow one HLS level: variant playlist then a segment
    (and a key when the playlist names one). Every level must
    answer 2xx WITH CORS for Eagle, exactly as hls.js needs."""
    status, headers, body, final = _probe_fetch(url, timeout, 65536)
    verdict = _status_verdict(status)
    if verdict != "live":
        return verdict
    if not _cors_allows_eagle(headers):
        return "nocors"
    if depth <= 0 or b"#EXTM3U" not in body[:512]:
        return "live"
    text = body.decode("utf-8", "ignore")
    lines = [line.strip() for line in text.splitlines()
             if line.strip() and not line.startswith("#")]
    if not lines:
        return "soft"  # empty playlist: nothing to play
    # Last entry is the freshest segment; for a master playlist
    # it is a variant. Either way it must load in the browser.
    child = urllib.parse.urljoin(final, lines[-1])
    verdict = _hls_child_verdict(child, timeout, depth - 1)
    if verdict != "live":
        return verdict
    keys = re.findall(r'#EXT-X-KEY:[^\n]*URI="([^"]+)"', text)
    if keys:
        kstatus, kheaders, _kbody, _kfinal = _probe_fetch(
            urllib.parse.urljoin(final, keys[0]), timeout, 512)
        kverdict = _status_verdict(kstatus)
        if kverdict != "live":
            return kverdict
        if not _cors_allows_eagle(kheaders):
            return "nocors"
    return "live"


def _probe_once(url, timeout):
    """One probe attempt: 'live' (browser-playable: for HLS the
    manifest, a variant and a segment all answer 2xx with CORS
    allowing Eagle), 'nocors' (alive but hls.js cannot fetch
    it — published without the green dot, like geo-alive),
    'hard' (404/410 or DNS gone), 'soft' (5xx/timeout/refused),
    'geo' (403/451: alive, may play in its own country) or
    'uncertain' (401/429/SSL — not proven working)."""
    status, headers, body, final = _probe_fetch(url, timeout, 65536)
    verdict = _status_verdict(status)
    if verdict != "live":
        return verdict
    is_hls = (b"#EXTM3U" in body[:512]
              or ".m3u8" in url.lower().split("?", 1)[0]
              or ".mpd" in url.lower().split("?", 1)[0])
    if not is_hls:
        return "live"  # native media: no CORS needed
    if not _cors_allows_eagle(headers):
        return "nocors"
    if b"#EXTM3U" not in body[:512]:
        return "live"  # DASH manifest with CORS; segments vary
    text = body.decode("utf-8", "ignore")
    lines = [line.strip() for line in text.splitlines()
             if line.strip() and not line.startswith("#")]
    if not lines:
        return "soft"
    child = urllib.parse.urljoin(final, lines[-1])
    return _hls_child_verdict(child, timeout, 2)


# Weakest evidence wins when two attempts disagree, so one flaky
# answer never hides a channel.
_PROBE_RANK = {"live": 0, "geo": 1, "nocors": 2, "uncertain": 3,
               "soft": 4, "hard": 5}


def probe_stream(url, timeout=HEALTH_TIMEOUT_SECONDS):
    """'live', 'geo', 'nocors', 'hard', 'soft' or 'uncertain'.
    A hard verdict needs two hard attempts; soft-dead gets one
    attempt per build and the strike/grace rules protect
    channels from a single timeout."""
    result = _probe_once(url, timeout)
    if result == "hard":
        second = _probe_once(url, timeout)
        if _PROBE_RANK[second] < _PROBE_RANK[result]:
            result = second
    return result


def _normalise_probe(result):
    """Accept legacy prober verdicts ('dead') as soft-dead."""
    return {"dead": "soft"}.get(result, result if result in _PROBE_RANK
                                 else "uncertain")


def load_health_state(base_dir):
    """Persisted health state (strikes, verified, geo) from
    health-strikes.json: {"strikes": {url: count},
    "verified": {url: last-live date}, "geo": {url: last
    geo-blocked date}}. Legacy formats still load. A
    missing/corrupt file means a fresh start — never a broken
    build."""
    path = Path(base_dir) / HEALTH_STRIKES_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}, {}, {}
    if not isinstance(data, dict):
        return {}, {}, {}
    raw_strikes = data.get("strikes") if isinstance(
        data.get("strikes"), dict) else data
    raw_verified = data.get("verified") if isinstance(
        data.get("verified"), dict) else {}
    raw_geo = data.get("geo") if isinstance(
        data.get("geo"), dict) else {}
    strikes = {}
    for url, count in raw_strikes.items():
        if isinstance(url, str) and url.startswith(("http://", "https://")) \
                and isinstance(count, int) and count > 0:
            strikes[url] = min(count, HEALTH_STRIKE_LIMIT)
    verified = {}
    for url, day in raw_verified.items():
        if isinstance(url, str) and url.startswith("https://") \
                and isinstance(day, str):
            try:
                datetime.strptime(day, "%Y-%m-%d")
            except ValueError:
                continue
            verified[url] = day
    geo = {}
    for url, day in raw_geo.items():
        if isinstance(url, str) and url.startswith("https://") \
                and isinstance(day, str):
            try:
                datetime.strptime(day, "%Y-%m-%d")
            except ValueError:
                continue
            geo[url] = day
    return strikes, verified, geo


def load_health_strikes(base_dir):
    return load_health_state(base_dir)[0]


def save_health_strikes(base_dir, strikes, verified=None, geo=None):
    """Atomically persist health state; failure only warns (the
    playlist is already published and must not be undone)."""
    path = Path(base_dir) / HEALTH_STRIKES_FILE
    payload = json.dumps(
        {"strikes": {url: strikes[url] for url in sorted(strikes)
                     if strikes[url] > 0},
         "verified": {url: verified[url] for url in sorted(verified or {})},
         "geo": {url: geo[url] for url in sorted(geo or {})}},
        ensure_ascii=False, indent=1, sort_keys=True) + "\n"
    try:
        _atomic_write_text(path, payload)
    except OSError as exc:
        print(f"health strikes save failed ({exc}) — counts reset next run",
              file=sys.stderr)


def _sweep_bucket(url):
    return int(hashlib.sha1(url.encode("utf-8")).hexdigest(), 16) \
        % HEALTH_SWEEP_DAYS


def apply_health_check(entries, stats, prober=probe_stream, strikes=None,
                       verified_state=None, geo_state=None, today=None):
    """Verified-only publishing (Ed, 2026-12-27, build 249).

    Every candidate (except Ed's own My Channels) is probed in
    GitHub Actions on every build, in parallel. An entry is
    published ONLY if it is proven working or honestly accounted
    for:
    - PROVEN: a live HTTPS stream today, or one probed live
      within HEALTH_GRACE_DAYS and not since proven dead (one
      timeout never wipes a working channel; two consecutive
      dead probes, or one hard-dead 404/410/DNS sweep, does).
      Proven entries carry the ✓ Verified badge while the last
      live answer is within HEALTH_VERIFIED_DAYS.
    - GEO-ALIVE: HTTPS stream answering 403/451 today (or within
      grace): alive but geo-blocked from the probe, may play in
      its own country. Published WITHOUT the Verified badge and
      counted separately — never claimed as verified working.
      Build 253: HLS that answers but without CORS for Eagle
      (manifest, variant, segment or key) is the same tier —
      alive, but hls.js cannot fetch it, so no green dot.
    Everything else is NOT published: dead, soft-failing beyond
    grace, 401/429/SSL-uncertain, never-probed-live, and
    HTTP-only streams (they cannot play in the browser anyway).
    Unpublished channels return automatically when a later build
    probes them live/geo — upstream still lists them; they are
    deleted from the published playlist, not from existence.

    Probe-outage guard: if under HEALTH_MIN_ANSWERED_FRACTION of
    probed streams answer at all, today's verdicts are distrusted
    and only grace-state (previously proven/geo) entries publish,
    with no strikes counted.
    """
    today = today or datetime.now(timezone.utc).date()
    stats["health_sweep_bucket"] = 0
    targets = [e for e in entries if e.group != "My Channels"]
    # Two-phase HTTPS-only probing keeps the all-candidate check
    # inside the Actions timeout: HTTP streams can never publish
    # (browser-blocked) so they are not probed, and backup streams
    # are only probed when the entry's first HTTPS stream is not
    # live (build 253: a geo/no-CORS primary still gets its
    # backups probed — one may be browser-playable and earn the
    # green dot). Unprobed backups keep their grace state.
    def https_streams(entry):
        return [u for u in (entry.url,) + entry.backups
                if u.lower().startswith("https://")]
    phase1 = []
    seen_urls = set()
    for entry in targets:
        streams = https_streams(entry)
        if streams and streams[0] not in seen_urls:
            seen_urls.add(streams[0])
            phase1.append(streams[0])
    statuses = {}
    if phase1:
        with ThreadPoolExecutor(max_workers=HEALTH_WORKERS) as pool:
            statuses = {url: _normalise_probe(result) for url, result
                        in zip(phase1, pool.map(prober, phase1))}
    phase2 = []
    for entry in targets:
        streams = https_streams(entry)
        if streams and statuses.get(streams[0]) != "live":
            for url in streams[1:]:
                if url not in seen_urls:
                    seen_urls.add(url)
                    phase2.append(url)
    if phase2:
        with ThreadPoolExecutor(max_workers=HEALTH_WORKERS) as pool:
            statuses.update({url: _normalise_probe(result)
                             for url, result
                             in zip(phase2, pool.map(prober, phase2))})
    urls = phase1 + phase2
    for entry in targets:
        for url in (entry.url,) + entry.backups:
            statuses.setdefault(url, "uncertain")

    answered = sum(1 for u in urls
                   if statuses.get(u) in ("live", "geo", "nocors", "uncertain"))
    probe_distrusted = bool(
        len(urls) >= 1000
        and answered < len(urls) * HEALTH_MIN_ANSWERED_FRACTION)
    if probe_distrusted:
        print(f"Health check: only {answered}/{len(urls)} probed streams "
              "answered at all — distrusting probe, publishing "
              "grace-state entries only", file=sys.stderr)

    def stream_rank(url):
        https = url.lower().startswith("https://")
        # HTTPS always outranks HTTP: HTTP is mixed-content-blocked
        # in the player, so a soft-failing HTTPS stream must never
        # be demoted below an unprobed HTTP backup.
        base = {"live": 0, "geo": 1, "nocors": 2, "uncertain": 3,
                "soft": 4, "hard": 5}.get(statuses[url], 6)
        tier = base if https else base + 10
        hls = 0 if ".m3u8" in url.lower().split("?", 1)[0] else 1
        return (tier, hls)

    previous_strikes = dict(strikes) if strikes is not None else {}
    previous_verified = dict(verified_state) if verified_state else {}
    previous_geo = dict(geo_state) if geo_state else {}
    all_urls = set()
    for entry in entries:
        all_urls.add(entry.url)
        all_urls.update(entry.backups)
    new_strikes = {url: count for url, count in previous_strikes.items()
                   if url in all_urls}
    grace_cutoff = (today - timedelta(days=HEALTH_GRACE_DAYS)).isoformat()
    badge_cutoff = (today - timedelta(days=HEALTH_VERIFIED_DAYS)).isoformat()
    new_verified = {url: day for url, day in previous_verified.items()
                    if url in all_urls and day >= grace_cutoff}
    new_geo = {url: day for url, day in previous_geo.items()
               if url in all_urls and day >= grace_cutoff}
    if not probe_distrusted:
        for url in urls:
            status = statuses[url]
            https = url.lower().startswith("https://")
            if status in ("hard", "soft"):
                new_strikes[url] = min(
                    previous_strikes.get(url, 0) + 1, HEALTH_STRIKE_LIMIT)
            elif status in ("live", "geo", "nocors"):
                new_strikes.pop(url, None)
            if status == "live" and https:
                new_verified[url] = today.isoformat()
                new_geo.pop(url, None)
            elif status in ("geo", "nocors") and https:
                # Alive but not browser-proven here (geo-blocked
                # or no CORS): grace state, never verified.
                new_geo[url] = today.isoformat()

    result = []
    used_primaries = set()
    for entry in entries:
        if entry.group == "My Channels":
            result.append(entry)
            used_primaries.add(entry.url)
            continue
        pairs = [(entry.url, entry.source)] + list(
            zip(entry.backups,
                entry.backup_sources or ("unknown",) * len(entry.backups)))
        # Within the same health tier Ed's own primary wins
        # (extra.txt replacement / curated): a live stereo
        # upgrade must not be demoted below a live HLS backup
        # it replaced. A dead/geo extra still falls back to a
        # live old stream, because tier ranks first.
        ordered = sorted(
            pairs,
            key=lambda pair: (
                stream_rank(pair[0])[0],
                0 if (entry.source == "user"
                      and pair[0] == entry.url) else 1,
                stream_rank(pair[0])[1],
                pairs.index(pair)),
        )
        https_pairs = [(u, s) for u, s in pairs
                       if u.lower().startswith("https://")]
        stats["health_probed"] += 1
        proven_today = any(statuses[u] == "live" for u, _ in https_pairs)
        geo_today = any(statuses[u] in ("geo", "nocors") for u, _ in https_pairs)
        nocors_today = any(statuses[u] == "nocors" for u, _ in https_pairs)
        judged = https_pairs or pairs
        all_hard = all(statuses[u] == "hard" for u, _ in judged)
        all_dead = all(statuses[u] in ("hard", "soft") for u, _ in judged)
        struck_out = all_dead and all(
            new_strikes.get(u, 0) >= HEALTH_STRIKE_LIMIT for u, _ in judged)
        grace_proven = any(previous_verified.get(u, "") >= grace_cutoff
                           for u, _ in https_pairs)
        grace_geo = any(previous_geo.get(u, "") >= grace_cutoff
                        for u, _ in https_pairs)
        if any(statuses[u] == "live" for u, _ in pairs):
            stats["health_passed"] += 1
        elif all_dead:
            stats["health_failing"] += 1
        else:
            stats["health_awaiting"] += 1
        if probe_distrusted:
            publish = grace_proven or grace_geo
            proven = grace_proven
        else:
            proven = proven_today or (
                grace_proven and not all_hard and not struck_out)
            publish = proven or geo_today or (
                grace_geo and not all_hard and not struck_out)
        if not publish:
            stats["health_unpublished"] += 1
            if all_hard:
                stats["health_hidden_hard"] += 1
            if all_dead:
                stats["health_hidden"] += 1
            continue
        # Two entries can share a backup stream; reordering must
        # never give two published entries the same primary URL
        # (validation rejects duplicates and the whole build
        # would be lost). Rotate to the next unused stream, or
        # drop the later duplicate entry.
        fresh = [pair for pair in ordered if pair[0] not in used_primaries]
        if not fresh:
            stats["health_unpublished"] += 1
            continue
        if fresh[0] != ordered[0]:
            ordered = fresh + [pair for pair in ordered
                               if pair not in fresh]
        primary = ordered[0][0]
        used_primaries.add(primary)
        badge = bool(
            primary.lower().startswith("https://")
            and (statuses[primary] == "live"
                 or (previous_verified.get(primary, "") >= badge_cutoff
                     and statuses[primary] == "soft")))
        # Free-TV (Ed, 2026-12-27): only green-dot verified
        # CORS channels publish from Free-TV. A Free-TV-primary
        # entry without the badge (geo-alive, no-CORS, or
        # grace-only) is unpublished — no country-only
        # Free-TV entries. An entry whose primary copy came
        # from iptv-org/radio/curated still publishes on its
        # own merits, but an unverified Free-TV copy in its
        # backups is stripped, so no Free-TV stream reaches
        # the playlist without the badge either.
        if ordered[0][1] == "free-tv" and not badge:
            used_primaries.discard(primary)
            stats["health_unpublished"] += 1
            stats["health_free_tv_unverified"] += 1
            continue

        def badge_for(url):
            return bool(
                url.lower().startswith("https://")
                and (statuses[url] == "live"
                     or (previous_verified.get(url, "") >= badge_cutoff
                         and statuses[url] == "soft")))

        ordered = [ordered[0]] + [
            pair for pair in ordered[1:]
            if pair[1] != "free-tv" or badge_for(pair[0])]
        if proven:
            stats["health_proven"] += 1
        else:
            stats["health_geo"] += 1
        primary_nocors = statuses[primary] == "nocors"
        if primary_nocors and not badge:
            stats["health_nocors"] += 1
        if badge:
            stats[f"verified_{entry.group}"] += 1
        result.append(_with_streams(entry, ordered,
            verified=badge or ("nocors" if primary_nocors else False)))
    stats["health_verified_total"] = sum(
        1 for entry in result if entry.verified)
    print(f"Health check: probed {stats['health_probed']} entries, "
          f"passed {stats['health_passed']}, "
          f"failing {stats['health_failing']}, "
          f"awaiting {stats['health_awaiting']}; "
          f"published proven {stats['health_proven']} "
          f"(badge {stats['health_verified_total']}), "
          f"geo-alive {stats['health_geo']} "
          f"(no-CORS {stats['health_nocors']}), "
          f"unpublished {stats['health_unpublished']} "
          f"(dead {stats['health_hidden']}, "
          f"hard {stats['health_hidden_hard']})")
    if strikes is not None:
        strikes.clear()
        strikes.update(new_strikes)
    if verified_state is not None:
        verified_state.clear()
        verified_state.update(new_verified)
    if geo_state is not None:
        geo_state.clear()
        geo_state.update(new_geo)
    # Verified radio first within each priority radio group; TV
    # order is untouched so channel numbers stay stable.
    group_order = {}
    for entry in result:
        group_order.setdefault(entry.group, len(group_order))
    return sorted(
        result,
        key=lambda entry: (
            group_order[entry.group],
            0 if entry.group not in RADIO_HEALTH_GROUPS
            or entry.verified else 1,
        ),
    )



LOGOS_API_URL = "https://iptv-org.github.io/api/logos.json"


def apply_logos_api(entries, stats, source_fetcher=fetch_text):
    """iptv-org logos API fallback (Grok sensible bits, 2026-12-25).

    Entries whose exact upstream tvg-id has an in-use HTTPS logo in
    the API gain it as a fallback candidate (feed-specific logos
    first); entries with no logo at all adopt it. The exact tvg-id
    format is preserved — matching only, never rewriting ids.
    Failure never breaks the playlist."""
    try:
        logos = json.loads(source_fetcher(LOGOS_API_URL))
    except Exception as exc:
        print(f"logos API fetch failed ({exc}) — no logo fallback",
              file=sys.stderr)
        return entries
    by_channel = {}
    for item in logos if isinstance(logos, list) else []:
        if not isinstance(item, dict) or not item.get("in_use"):
            continue
        logo = _clean_logo(item.get("url") or "")
        channel = (item.get("channel") or "").strip()
        if not logo or not channel:
            continue
        feed = (item.get("feed") or "").strip()
        width = item.get("width") or 0
        by_channel.setdefault(channel, []).append(
            (0 if feed else 1, feed, -width if isinstance(width, int) else 0,
             logo))
    added = 0
    for entry in entries:
        if entry.group.startswith(RADIO_PREFIX):
            continue
        match = TVG_ID_RE.search(entry.text.splitlines()[0]) if entry.text else None
        tvg_id = match.group(1).strip() if match else ""
        if not tvg_id or tvg_id.startswith("eagle."):
            continue
        channel, _, feed = tvg_id.partition("@")
        options = sorted(
            by_channel.get(channel, []),
            key=lambda o: (0 if feed and o[1] == feed else 1, o[0], o[2]),
        )
        for _feed_rank, _feed, _width, logo in options:
            if logo not in entry.logo_candidates:
                entry.logo_candidates = entry.logo_candidates + (logo,)
        if not _entry_logo(entry) and entry.logo_candidates:
            _set_entry_logo(entry, entry.logo_candidates[0])
            added += 1
            stats["logo_api_added"] += 1
    print(f"Logos API: filled {added} missing logos")
    return entries


def _logo_alive(url, timeout=LOGO_CHECK_TIMEOUT_SECONDS):
    """True (alive), False (definitively dead: 404/410) or None
    (uncertain — keep). HEAD first; hosts that refuse HEAD get one
    bounded range GET. Never raises."""
    for method, headers in (
            ("HEAD", {}),
            ("GET", {"Range": "bytes=0-0"})):
        request = urllib.request.Request(
            url, method=method,
            headers={"User-Agent": "EagleTV/1.0 logo-check", **headers})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                response.read(64)
                return True if 200 <= response.status < 400 else None
        except urllib.error.HTTPError as exc:
            if exc.code in (404, 410):
                return False
            if method == "HEAD" and exc.code in (403, 405, 501):
                continue
            return None
        except Exception:
            return None
    return None


def apply_logo_check(entries, stats, checker=_logo_alive,
                     max_checks=LOGO_CHECK_MAX, rotation=None):
    """Remove definitively dead logos, falling back through each
    entry's logo candidates. Bounded: at most max_checks unique logo
    URLs per build, rotating by day so the whole set is covered over
    successive builds. Checker trouble never breaks the build."""
    unique = []
    seen_logos = set()
    for entry in entries:
        for logo in entry.logo_candidates or ((_entry_logo(entry),)
                                              if _entry_logo(entry) else ()):
            if logo and logo not in seen_logos:
                seen_logos.add(logo)
                unique.append(logo)
    if not unique or checker is None:
        return entries
    if len(unique) > max_checks:
        if rotation is None:
            rotation = datetime.now(timezone.utc).date().toordinal()
        start = (rotation * max_checks) % len(unique)
        rotated = unique[start:] + unique[:start]
        to_check = rotated[:max_checks]
    else:
        to_check = unique
    try:
        with ThreadPoolExecutor(max_workers=LOGO_CHECK_WORKERS) as pool:
            results = dict(zip(to_check, pool.map(checker, to_check)))
    except Exception as exc:
        print(f"logo check failed ({exc}) — logos kept", file=sys.stderr)
        return entries
    dead = {url for url, alive in results.items() if alive is False}
    stats["logo_checked"] += len(to_check)
    stats["logo_dead"] += len(dead)
    if not dead:
        print(f"Logo check: {len(to_check)} checked, none dead")
        return entries
    for entry in entries:
        current = _entry_logo(entry)
        if current not in dead:
            continue
        fallback = next(
            (logo for logo in entry.logo_candidates
             if logo and logo not in dead), "")
        _set_entry_logo(entry, fallback)
        if fallback:
            stats["logo_replaced"] += 1
        else:
            stats["logo_removed"] += 1
    print(f"Logo check: {len(to_check)} checked, {len(dead)} dead, "
          f"{stats['logo_replaced']} replaced, "
          f"{stats['logo_removed']} removed")
    return entries



# TV themes (Ed, 2026-12-27, build 247): same scored filing as
# radio (build 246). iptv-org's category playlist used to be
# copied raw — 29 folders, 486 channels in several at once,
# 1,128 untagged (Polsat Sport, ABC News Albania) and English-
# only labels. Now every TV channel gets ONE primary folder:
# iptv-org category is strong evidence, channel-name keywords
# (several languages) are strong too, weak/generic iptv tags
# (general, entertainment, family, public) lose to a clear
# name. Stored as eagle-category="<key>"; the player turns
# keys into localised folder names in all 19 languages.
# Order is the tie-break (specific first, general last).
TV_THEMES = [
    ("sport", ("sport", "sports", "football", "soccer", "calcio",
               "futbol", "fútbol", "deporte", "deportes", "esporte",
               "desporto", "basketball", "tennis", "cricket",
               "rugby", "racing", "motorsport", "formula 1",
               "baseball", "hockey", "golf", "boxing", "mma",
               "ufc", "espn", "esports", "e-sports", "olympic",
               "premier league", "serie a", "bundesliga",
               "la liga", "champions league", "grand prix",
               "motogp", "athletics", "volleyball", "handball",
               "snooker", "darts", "talksport", "sporti", "bike",
               "cycling", "bmx",
               "спорт", "спортивний", "رياضة", "खेल")),
    ("news", ("news", "noticias", "notizie", "nachrichten",
              "actualités", "actualites", "haber", "lajme",
              "lajmi", "vesti", "vijesti", "новини", "новости",
              "euronews", "cnn", "sky news", "bbc news",
              "al jazeera", "france 24", "dw news", "breaking",
              "أخبار", "समाचार", "haberler", "info tv")),
    ("movies", ("movie", "movies", "cinema", "cine", "film",
                "films", "filme", "filmy", "кино", "سينما",
                "hollywood", "cineplex", "movieplex")),
    ("series", ("series", "serie", "serien", "telenovela",
                "novela", "sitcom", "drama series", "serial",
                "сериал", "مسلسلات")),
    ("kids", ("kids", "children", "childrens", "cartoon",
              "cartoons", "animation", "anime", "crianças",
              "niños", "bambini", "kinder", "enfants", "çocuk",
              "fëmijë", "дети", "мульт", "baby", "junior",
              "yoyo", "cartoon network", "boomerang",
              "nickelodeon", "disney junior", "أطفال")),
    ("music", ("music", "musica", "música", "musique", "musik",
               "müzik", "muzik", "muzyka", "музыка", "موسيقى",
               "mtv", "vh1", "vevo", "stingray", "concert",
               "jazz", "rock tv", "pop tv", "dance tv",
               "radio tv", "kiss tv", "music tv", "radio", "house",
               "dance", "hip hop", "reggae", "disco", "jazz tv")),
    ("documentary", ("documentary", "documentaries",
                     "documental", "documentario",
                     "national geographic", "nat geo",
                     "discovery", "history", "planet",
                     "wildlife", "nature", "science",
                     "smithsonian", "animal planet",
                     "документальный", "وثائقي", "storia", "histoire",
                     "historia", "geschichte")),
    ("faith", ("gospel", "quran", "koran", "christian",
               "islam", "islamic", "catholic", "church",
               "mosque", "temple", "spiritual", "worship",
               "god tv", "jesus", "christ", "bible", "hindu",
               "buddhist", "allah", "ministry", "evangelical",
               "pentecostal", "adventist", "shalom",
               "peace tv", "huda", "religious", "faith",
               "религия", "دينية", "धर्म")),
    ("comedy", ("comedy", "comedia", "comédie", "komedi",
                "stand-up", "funny", "humor", "humour",
                "комедия")),
    ("lifestyle", ("lifestyle", "cooking", "food", "kitchen",
                   "chef", "recipe", "travel", "viajes",
                   "viaggi", "reise", "voyage", "turismo",
                   "tourism", "garden", "health", "fitness",
                   "yoga", "fashion", "beauty", "fishing",
                   "hunting", "outdoor", "auto", "cars",
                   "motor", "relax", "spa", "home tv")),
    ("culture", ("culture", "cultura", "kultur", "education",
                 "educational", "escuela", "school",
                 "university", "arte", "arts", "theatre",
                 "theater", "books", "learning", "learn",
                 "культура", "ثقافة")),
    ("business", ("business", "bloomberg", "cnbc", "finance",
                  "financial", "economy", "economic",
                  "markets", "stock", "money", "ekonomi",
                  "wirtschaft", "бизнес")),
    ("weather", ("weather", "meteo", "clima", "wetter",
                 "météo", "tiempo", "погода")),
    ("classic", ("classic", "classics", "retro", "oldies",
                 "nostalgia", "vintage", "golden oldies")),
    ("shopping", ("shop", "shopping", "home shopping", "qvc",
                  "hsn", "teleshopping", "store tv")),
    ("entertainment", ("entertainment", "reality", "variety",
                       "show tv", "shows", "drama")),
    ("general", ()),
]

# iptv-org category -> (Eagle folder, evidence weight). Strong
# specific categories weigh 6; weak/generic ones (general,
# entertainment, family, public) weigh little so a clear
# channel name wins — e.g. a "general" Gospel TV goes to
# Faith, an "entertainment" Live Music goes to Music.
TV_CATEGORY_MAP = {
    "sports": ("sport", 6), "news": ("news", 6),
    "movies": ("movies", 6), "series": ("series", 6),
    "kids": ("kids", 6), "animation": ("kids", 4),
    "music": ("music", 6), "documentary": ("documentary", 6),
    "science": ("documentary", 5), "religious": ("faith", 6),
    "comedy": ("comedy", 5), "lifestyle": ("lifestyle", 5),
    "cooking": ("lifestyle", 6), "travel": ("lifestyle", 6),
    "auto": ("lifestyle", 5), "outdoor": ("lifestyle", 5),
    "relax": ("lifestyle", 4), "culture": ("culture", 5),
    "education": ("culture", 5), "business": ("business", 6),
    "weather": ("weather", 6), "classic": ("classic", 4),
    "shop": ("shopping", 6), "legislative": ("news", 4),
    "entertainment": ("entertainment", 3),
    "family": ("entertainment", 3),
    "interactive": ("entertainment", 2),
    "public": ("general", 2), "general": ("general", 1),
}

# Legacy/raw keys accepted from curated additions and old
# playlists, mapped to the current folder keys.
TV_CATEGORY_ALIASES = {
    "sports": "sport", "religious": "faith", "shop": "shopping",
    "animation": "kids", "cooking": "lifestyle",
    "travel": "lifestyle", "education": "culture",
    "science": "documentary", "legislative": "news",
}

# Known channels whose name/tags mislead, by normalised name.
TV_CATEGORY_OVERRIDES = {
    "euronews": "news", "bbc world news": "news",
    "rai yoyo": "kids", "baby tv": "kids",
    "cartoon network": "kids", "nat geo": "documentary",
    "national geographic": "documentary",
    "animal planet": "documentary", "discovery": "documentary",
    "history": "documentary", "mtv": "music", "vh1": "music",
}


def _tv_theme(name, iptv_cats=(), tags=""):
    """Primary TV folder key for a channel (scored, build 247).

    iptv-org categories weigh per TV_CATEGORY_MAP; each name
    keyword hit weighs 4 (capped per folder); curated tags
    weigh like name keywords. Needs 3+ to leave General, so
    one weak hint cannot misfile a general channel.
    """
    raw = (name or "").strip()
    plain = re.sub(r"\s+", " ", re.sub(
        r"[^a-z0-9&+ à-ÿа-яёіїєґ\u0600-\u06ff\u0900-\u097f-]+",
        " ", raw.lower())).strip()
    plain = re.sub(r"\b\d{3,4}p\b", "", plain).strip()
    if plain in TV_CATEGORY_OVERRIDES:
        return TV_CATEGORY_OVERRIDES[plain]
    if plain.startswith("e!") or plain.startswith("e entertainment"):
        return "entertainment"
    scores = {}
    for cat in iptv_cats or ():
        mapped = TV_CATEGORY_MAP.get((cat or "").strip().lower())
        if mapped:
            key, weight = mapped
            scores[key] = scores.get(key, 0) + weight
    hay = " " + re.sub(r"[^\w&+ -]+", " ", raw.lower(),
                       flags=re.UNICODE) + " "
    tag_hay = " " + re.sub(r"[^\w&+ -]+", " ",
                           (tags or "").lower(),
                           flags=re.UNICODE) + " "
    if len(raw) > 90:
        hay = " "  # keyword-stuffed names carry no signal
    for key, words in TV_THEMES:
        hits = 0
        for word in words:
            if _radio_word_in(word, hay) or \
                    _radio_word_in(word, tag_hay):
                hits += 1
        if hits:
            scores[key] = scores.get(key, 0) + min(hits, 2) * 4
            # Definitive name words beat a generic upstream tag:
            # Maxcine Kids is Kids not Movies, eSports is Sport
            # not Kids/animation, Gospel/Quran is Faith.
            if any(_radio_word_in(w, hay) for w in
                   ("kids", "cartoon", "esports", "gospel",
                    "quran", "koran")) and key in (
                    "kids", "sport", "faith"):
                scores[key] += 3
    if not scores:
        return "general"
    order = {key: i for i, (key, _) in enumerate(TV_THEMES)}
    ranked = sorted(scores.items(),
                    key=lambda kv: (-kv[1], order[kv[0]]))
    best_key, best_score = ranked[0]
    return best_key if best_score >= 3 else "general"


def _curated_tv_category(channel):
    """Folder for a curated TV addition (extra.txt / future
    EXTRA_TV_CHANNELS). A valid \"category\" (current key or
    legacy alias) is kept; a missing/invalid one is
    auto-detected from the name/tags with the same scoring,
    so whatever Ed adds lands straight in its folder."""
    cat = (channel.get("category") or "").strip().lower()
    cat = TV_CATEGORY_ALIASES.get(cat, cat)
    if cat in {key for key, _ in TV_THEMES}:
        return cat
    detected = _tv_theme(channel.get("name", ""),
                         tags=channel.get("tags", ""))
    if detected == "general":
        print(f"curated TV {channel.get('name')!r}: no valid "
              f"category and none detected — General",
              file=sys.stderr)
    return detected


# extra.txt country filing (Ed, 2026-12-28): Ed wants to add
# stations himself and have each land in its country folder.
# Simple, backward-compatible shapes, one per line:
#   Name | URL                     -> My Channels (old way)
#   Name | URL | sport             -> My Channels, Sport (old way)
#   Name | URL | Bermuda | radio   -> Radio Bermuda
#   Name | URL | Bermuda | pop     -> Radio Bermuda, Pop & Hits
#   Name | URL | Italy             -> Italy (TV; audio links
#                                     like .mp3 go to Radio Italy)
#   Name | URL | Italy | tv | news -> Italy, News
#   Any shape + | logo https://picture-link
#                                  -> optional logo/photo
# The category is always optional: missing/invalid auto-detects
# from the name, same as curated additions.
# Replacement (Ed, 2026-12-28): a country line whose name
# matches a station/channel already in that same country
# folder REPLACES it — Ed's link becomes the main stream
# (e.g. a stereo upgrade over a mono copy), the old stream
# is kept only as a backup if Ed's link ever stops, and no
# duplicate entry is published. HTTPS only: a plain-HTTP
# line can never replace a working HTTPS stream.
_EXTRA_AUDIO_EXTS = {".mp3", ".aac", ".m4a", ".ogg", ".oga",
                     ".opus", ".flac", ".wav"}


def _extra_is_audio(url):
    path = urllib.parse.urlparse(url or "").path.lower()
    return any(path.endswith(ext) for ext in _EXTRA_AUDIO_EXTS)


def _extra_country(raw, known_groups=()):
    """Canonical country label for an extra.txt country field.

    Reuses an existing group spelling when one matches (so
    "bermuda" joins "Bermuda", not a second folder), applies
    the usual aliases (UK, USA, ...), and title-cases a
    plain lower/upper-case name Ed typed by hand."""
    country = _collapse_space(raw)
    country = re.sub(r"^📻\s*", "", country)
    country = re.sub(r"^radio\s+", "", country, flags=re.I)
    if not country:
        return ""
    for group in known_groups:
        label = group[len(RADIO_PREFIX):] \
            if group.startswith(RADIO_PREFIX) else group
        if label.casefold() == country.casefold():
            return label
    country = _clean_group(country)
    if country.islower() or country.isupper():
        country = country.title()
    return country


def _extra_identity(name, group):
    """Same-station key for extra.txt replacement: normalised
    name tokens with quality tags, a leading/trailing "radio"
    and a trailing country name dropped, so Ed's
    "Power 95 Bermuda" matches the existing "Power 95" in
    Radio Bermuda. Numbers are kept, so a sister station
    (talkSPORT 2, Power 96) never matches."""
    label = group[len(RADIO_PREFIX):] \
        if group.startswith(RADIO_PREFIX) else group

    def tokens(value):
        text = "".join(ch for ch in (value or "")
                       if unicodedata.category(ch) != "So")
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text
                       if not unicodedata.combining(ch)).lower()
        text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
        return [t for t in re.split(r"[^a-z0-9]+", text)
                if t and t not in _IDENTITY_QUALITY
                and not re.fullmatch(r"\d{3,4}p", t)]

    name_tokens = tokens(name)
    country_tokens = tokens(label)
    if country_tokens and len(name_tokens) > len(country_tokens) \
            and name_tokens[-len(country_tokens):] == country_tokens:
        name_tokens = name_tokens[:-len(country_tokens)]
    if len(name_tokens) > 1 and name_tokens[0] == "radio":
        name_tokens = name_tokens[1:]
    if len(name_tokens) > 1 and name_tokens[-1] == "radio":
        name_tokens = name_tokens[:-1]
    return "".join(name_tokens)


def parse_extra_candidate(line, known_groups=()):
    """One extra.txt line -> accept_candidate() dict, or None
    if malformed. See the shapes above _EXTRA_AUDIO_EXTS."""
    parts = [part.strip() for part in line.split("|")]
    if not 2 <= len(parts) <= 6 or not parts[0] or not parts[1]:
        return None
    # Optional logo/photo (Ed, 2026-12-28): a trailing
    # "| logo https://picture-link" field on any shape.
    # HTTPS only (see _clean_logo); a bad/dead logo simply
    # falls back to the existing logo or none, it can never
    # break the station line itself.
    logo = ""
    kept = parts[:2]
    for part in parts[2:]:
        match = re.fullmatch(r"logo[\s=]+(\S+)", part, flags=re.I)
        if match:
            logo = logo or _clean_logo(match.group(1))
        elif part.lower() == "logo":
            return None  # "logo" with no picture link: malformed
        else:
            kept.append(part)
    parts = kept
    if len(parts) > 5:
        return None
    name, stream = parts[0], parts[1]
    third = parts[2] if len(parts) > 2 else ""
    tv_keys = {key for key, _ in TV_THEMES}
    radio_keys = {key for key, _ in RADIO_THEMES}
    # Old way: no third field, or a lone TV category third.
    if not third or (len(parts) == 3 and TV_CATEGORY_ALIASES.get(
            third.lower(), third.lower()) in tv_keys):
        return {"group": "My Channels", "name": name, "url": stream,
                "source": "user", "logo": logo,
                "category": _curated_tv_category(
                    {"name": name, "category": third})}
    country = _extra_country(third, known_groups)
    if not country:
        return None
    rest = [part.lower().replace(" ", "-") for part in parts[3:]]
    kind = ""
    category = ""
    if rest and rest[0] in ("radio", "tv"):
        kind = rest[0]
        category = rest[1] if len(rest) > 1 else ""
    elif rest:
        category = rest[0]
        # A radio-only folder (pop, reggae, ...) means radio,
        # a TV-only folder (news, movies, ...) means TV, and
        # a shared one (sport, kids, faith) follows the link.
        if category in radio_keys and category not in tv_keys:
            kind = "radio"
        elif category in tv_keys and category not in radio_keys:
            kind = "tv"
    if not kind:
        kind = "radio" if _extra_is_audio(stream) else "tv"
    if kind == "radio":
        if not name.startswith("📻"):
            name = f"📻 {name}"
        return {"group": f"{RADIO_PREFIX}{country}", "name": name,
                "url": stream, "source": "user", "logo": logo,
                "category": _curated_category(
                    {"name": name, "category": category,
                     "tags": category.replace("-", " ")})}
    return {"group": country, "name": name, "url": stream,
            "source": "user", "logo": logo,
            "category": _curated_tv_category(
                {"name": name, "category": category})}


def apply_categories(entries, source_fetcher=fetch_text):
    """Tag TV entries with ONE primary eagle-category folder
    (build 247): iptv-org categories + scored name keywords
    via _tv_theme. Adult-category entries are still dropped
    (build 242). If the category fetch fails, name scoring
    alone still files every channel — never untagged."""
    try:
        candidates, _ = parse_m3u(source_fetcher(CATEGORY_URL))
    except Exception as exc:
        print(f"category fetch failed ({exc}) — name scoring only",
              file=sys.stderr)
        candidates = []
    by_url, by_tvg = {}, {}
    for c in candidates:
        cat = (c.get("group") or "").strip().lower()
        if not cat or cat == "undefined":
            continue
        by_url.setdefault(c["url"], set()).add(cat)
        m = TVG_ID_RE.search((c.get("block") or [""])[0])
        if m:
            by_tvg.setdefault(m.group(1).strip().lower().split("@")[0], set()).add(cat)
    tagged = 0
    kept = []
    adult_dropped = []
    for e in entries:
        if e.group.startswith(RADIO_PREFIX):
            kept.append(e)
            continue  # radio keeps its theme tag
        cats = set(by_url.get(e.url, ()))
        for b in e.backups:
            cats |= by_url.get(b, set())
        m = TVG_ID_RE.search(e.text.splitlines()[0]) if e.text else None
        if m:
            cats |= by_tvg.get(m.group(1).strip().lower().split("@")[0], set())
        if cats & ADULT_CATEGORIES:
            adult_dropped.append(f"{e.group}: {e.name}")
            continue
        kept.append(e)
        # A curated preset folder (extra.txt) is authoritative
        # after validation; everything else is scored.
        preset = re.search(r'eagle-category="([^"]*)"',
                           e.text.splitlines()[0]) if e.text else None
        preset_cat = (preset.group(1).strip().lower()
                      if preset else "")
        preset_cat = TV_CATEGORY_ALIASES.get(preset_cat, preset_cat)
        if getattr(e, "source", "") == "user" and preset_cat in {
                key for key, _ in TV_THEMES}:
            folder = preset_cat
        else:
            folder = _tv_theme(e.name, cats)
        attr = f' eagle-category="{folder}"'
        lines = e.text.splitlines()
        lines[0] = re.sub(r' eagle-category="[^"]*"', "", lines[0])
        lines[0] = re.sub(r"^(#EXTINF:-?\d+(?:\.\d+)?)", r"\1" + attr, lines[0], count=1)
        e.text = "\n".join(lines)
        tagged += 1
    if adult_dropped:
        print(f"Child safety: dropped {len(adult_dropped)} adult-category "
              f"entries: {adult_dropped}")
    print(f"Categories: tagged {tagged}/{len(kept)} entries")
    return kept


def build_entries(base_dir, source_fetcher=fetch_text, radio_fetcher=fetch_radio,
                  health_prober=probe_stream, strike_state=None,
                  verified_state=None, geo_state=None,
                  logo_checker=_logo_alive):
    my_blocked = load_my_blocked(base_dir)
    seen = set()
    by_group = {}
    stats = Counter()

    def add(entry):
        if entry is not None:
            by_group.setdefault(entry.group, []).append(entry)
            stats["accepted"] += 1

    for forced, url, source in SOURCES:
        try:
            data = source_fetcher(url)
        except Exception as exc:
            print("skip", url, exc)
            stats["source_failed"] += 1
            continue
        candidates, malformed = parse_m3u(data, forced)
        stats["malformed"] += malformed
        before = stats["accepted"]
        for candidate in candidates:
            candidate["source"] = source
            # Free-TV master (Ed, 2026-12-27): no VOD, and no
            # non-country shelves (News/Business/Weather/...)
            # that would duplicate channels outside their
            # country group. Country groups only; FAST copies
            # are rejected by the clean filter as usual.
            if source == "free-tv" and forced is None and (
                    candidate["group"].casefold().startswith("vod")
                    or candidate["group"].casefold() in (
                        "business", "weather")
                    or candidate["group"].casefold().startswith((
                        "news", "documentaries", "music"))):
                stats["free_tv_skipped_group"] += 1
                continue
            add(accept_candidate(candidate, seen, my_blocked, stats))
        print(f"Source {forced or 'World'}: accepted {stats['accepted'] - before}")

    # Radio: free public stations from radio-browser.info. Priority
    # countries arrive as richer per-country fetches (see fetch_radio);
    # every country keeps its top stations picked HTTPS-first with
    # Radio Browser health fields, so browser-playable stations win
    # the per-country slots over popular-but-blocked HTTP ones.
    try:
        stations = sorted(radio_fetcher(), key=_radio_sort_key)
        per_country = Counter()
        before = stats["accepted"]
        for station in stations:
            country = station.get("_eagle_country") or _collapse_space(
                station.get("country"))
            country = {
                "The United Kingdom Of Great Britain And Northern Ireland": "UK",
                "The United States Of America": "USA",
            }.get(country, country)
            name = _collapse_space((station.get("name") or "").replace(",", " "))
            stream = _radio_stream(station)
            if not country or not name:
                stats["malformed"] += 1
                continue
            if _radio_unhealthy(station):
                stats["radio_unhealthy"] += 1
                continue
            if per_country[country] >= RADIO_PER_COUNTRY:
                continue
            entry = accept_candidate(
                {"group": f"{RADIO_PREFIX}{country}", "name": f"📻 {name}",
                 "url": stream, "source": "radio-browser",
                 "category": _radio_theme(station),
                 "logo": station.get("favicon") or ""},
                seen,
                my_blocked,
                stats,
            )
            if entry is not None:
                per_country[country] += 1
                add(entry)
        print(
            "Radio countries:", len(per_country),
            "stations:", stats["accepted"] - before,
        )
    except Exception as exc:
        print("radio skip", exc)
        stats["source_failed"] += 1

    # Curated extra radio stations (see EXTRA_RADIO_STATIONS): added
    # after the Radio Browser pick so they survive every daily
    # rebuild without taking a top-30 slot from another station.
    # If Radio Browser already delivered a playable HTTPS copy of
    # the same station, that copy wins and no duplicate is added;
    # a plain-HTTP copy (blocked in the browser) is replaced.
    for station in EXTRA_RADIO_STATIONS:
        group = station["group"]
        key = _identity_name(station["name"], group)
        # Prefix match, but a numbered sister station is not the
        # same station: an existing "talkSPORT 2" must not stop
        # curated "talkSPORT" being added (and vice versa).
        existing = [
            entry for entry in by_group.get(group, [])
            if (ident := _identity_name(entry.name, group)) == key
            or (ident.startswith(key)
                and not ident[len(key):len(key) + 1].isdigit())
        ]
        https_existing = [entry for entry in existing
                          if entry.url.lower().startswith("https://")]
        if https_existing:
            # Radio Browser copy wins, but the curated folder is
            # authoritative (Ed, 2026-12-27): retag it so e.g. a
            # reggae filler can never drift out of Reggae.
            cat = _curated_category(station)
            if cat:
                for entry in https_existing:
                    entry.text = re.sub(
                        r' eagle-category="[^"]*"', "", entry.text,
                        count=1)
                    entry.text = entry.text.replace(
                        ' group-title=',
                        f' eagle-category="{cat}" group-title=', 1)
            continue
        for entry in existing:
            by_group[group].remove(entry)
            stats["accepted"] -= 1
        add(accept_candidate(
            {"group": group, "name": station["name"],
             "url": station["url"], "source": "user",
             "backups": station.get("backups") or (),
             "category": _curated_category(station),
             "logo": station.get("logo", "")},
            seen,
            my_blocked,
            stats,
        ))

    # Ed's own channels first. They go through the same clean/safety checks;
    # anything malformed, duplicate, non-http(s) or premium-looking is logged
    # in the removal counts rather than published.
    extra_path = base_dir / "extra.txt"
    if extra_path.exists():
        for line in extra_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            # Name | URL [| Country [| radio/tv/category
            # [| category]]] — see parse_extra_candidate.
            # Known groups are passed so a hand-typed country
            # joins the existing folder spelling.
            candidate = parse_extra_candidate(line, by_group.keys())
            if candidate is None:
                stats["malformed"] += 1
                continue
            entry = accept_candidate(candidate, seen, my_blocked,
                                     stats)
            if entry is None:
                # Rejected (duplicate link, tokenised, blocked,
                # malformed): whatever Eagle already has stays
                # exactly as it was — a bad extra line can
                # never delete a working station.
                continue
            if entry.group != "My Channels" and \
                    entry.url.lower().startswith("https://"):
                key = _extra_identity(entry.name, entry.group)
                existing = [
                    old for old in by_group.get(entry.group, [])
                    if key and _extra_identity(old.name,
                                               old.group) == key
                ]
                if existing:
                    # Replacement: Ed's link is the main stream,
                    # the replaced copies ride behind it as
                    # backups only, so if his link stops the
                    # station falls back instead of vanishing,
                    # and no duplicate entry is published.
                    streams = [(entry.url, entry.source)]
                    logos = list(entry.logo_candidates)
                    for old in existing:
                        old_streams = [(old.url, old.source)] + list(
                            zip(old.backups,
                                old.backup_sources
                                or ("unknown",) * len(old.backups)))
                        for pair in old_streams:
                            if pair[0] not in [u for u, _ in streams]:
                                streams.append(pair)
                        for logo in old.logo_candidates:
                            if logo and logo not in logos:
                                logos.append(logo)
                        by_group[entry.group].remove(old)
                        stats["accepted"] -= 1
                    entry = _with_streams(entry, streams)
                    entry.logo_candidates = tuple(logos)
                    if not _entry_logo(entry) and logos:
                        _set_entry_logo(entry, logos[0])
                    stats["extra_replaced"] += len(existing)
                    print(f"extra.txt: {entry.name!r} in "
                          f"{entry.group} replaces "
                          f"{len(existing)} existing copy/copies")
            add(entry)

    # Clean-filter sanity guard: a sudden mass rejection means upstream
    # changed shape (e.g. every URL gained a token), not that Eagle TV
    # should lose a fifth of its channels overnight. Fail the build and
    # keep the previous playlist.
    clean_rejected = sum(
        stats[f"clean_{reason}"]
        for reason in ("fast-host", "tokenized", "header-locked")
    )
    considered = stats["accepted"] + clean_rejected
    if considered and clean_rejected > considered * CLEAN_MAX_REJECTED_FRACTION:
        raise PlaylistValidationError(
            f"clean filter rejected {clean_rejected}/{considered} streams "
            f"(over {CLEAN_MAX_REJECTED_FRACTION:.0%}) — distrusting filter, "
            "keeping existing playlist"
        )
    for group in HEALTH_GROUPS:
        removed = stats[f"clean_priority_{group}"]
        kept = len(by_group.get(group, []))
        if removed > max(2, (kept + removed) * CLEAN_PRIORITY_MAX_REJECTED_FRACTION):
            raise PlaylistValidationError(
                f"clean filter rejected {removed} {group} channels "
                f"(kept {kept}) — distrusting filter, keeping existing playlist"
            )

    order = [g for g in PRIORITY if g in by_group] + sorted(
        g for g in by_group if g not in PRIORITY
    )
    entries = []
    for group in order:
        entries.extend(by_group[group])
    entries = merge_duplicate_channels(entries, stats)
    if health_prober is not None:
        if strike_state is None:
            strike_state, verified_state, geo_state = load_health_state(base_dir)
        entries = apply_health_check(entries, stats, health_prober,
                                     strikes=strike_state,
                                     verified_state=verified_state,
                                     geo_state=geo_state)
    entries = apply_logos_api(entries, stats, source_fetcher)
    if logo_checker is not None:
        entries = apply_logo_check(entries, stats, logo_checker)
    entries = apply_categories(entries, source_fetcher)
    return entries, stats


def render_playlist(entries):
    return "#EXTM3U\n" + "\n".join(entry.text for entry in entries) + "\n"



# ---------------------------------------------------------------- EPG ----
ATTR_RE = re.compile(r'([a-zA-Z0-9_-]+)="([^"]*)"')
_QUALITY_TOKENS = {"hd", "fhd", "uhd", "4k", "8k", "sd", "hevc", "h264", "aac"}


def epg_norm_name(value):
    """Cleaned name for guide matching. Keeps 'tv'/'radio' (dropping them
    collides e.g. Rai 2 with Rai Radio 2); strips quality tags, resolution
    and parentheticals, and a trailing guide country suffix like '.al'."""
    text = unicodedata.normalize("NFKD", value or "")
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    text = re.sub(r"\.(al|xk|it|uk|gb|me|de|fr|es|pt|nl|pl|tr|us|ro|rs|gr|bg|hr|hu|se|be|at|ch|ca)\b", " ", text)
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    text = re.sub(r"\b\d{3,4}p\b", " ", text)
    tokens = [t for t in re.split(r"[^a-z0-9]+", text) if t and t not in _QUALITY_TOKENS]
    return "".join(tokens)


def epg_strip_feed(tvg_id):
    """iptv-org ids look like 'RTSH1.al@SD'; guide ids are 'RTSH1.al'."""
    return (tvg_id or "").strip().lower().split("@", 1)[0]


def _parse_xmltv_dt(value):
    match = re.match(
        r"^(\d{4})(\d{2})(\d{2})(\d{2})(\d{2})(\d{2})\s*([+-]\d{4}|Z)?$",
        (value or "").strip(),
    )
    if not match:
        return None
    year, month, day, hour, minute, second, tz = match.groups()
    offset = 0
    if tz and tz != "Z":
        sign = 1 if tz[0] == "+" else -1
        offset = sign * (int(tz[1:3]) * 60 + int(tz[3:5]))
    try:
        naive = datetime(int(year), int(month), int(day),
                         int(hour), int(minute), int(second))
    except ValueError:
        return None
    return (naive - timedelta(minutes=offset)).replace(tzinfo=timezone.utc)


def fetch_epg_bytes(url):
    request = urllib.request.Request(url, headers={"User-Agent": "EagleTV/1.0"})
    raw = urllib.request.urlopen(request, timeout=90).read()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.GzipFile(fileobj=io.BytesIO(raw)).read()
    return raw


def index_xmltv(xml_bytes, window_start, window_end):
    """Return (slots_by_id, ids_by_norm_name, ids_by_stem, names_by_id)."""
    root = ET.fromstring(xml_bytes)
    names_by_id = {}
    for channel in root.findall("channel"):
        cid = (channel.attrib.get("id") or "").strip().lower()
        if not cid:
            continue
        names = [el.text.strip() for el in channel.findall("display-name")
                 if el.text and el.text.strip()]
        if names:
            names_by_id[cid] = names
    slots_by_id = {}
    for programme in root.findall("programme"):
        cid = (programme.attrib.get("channel") or "").strip().lower()
        start = _parse_xmltv_dt(programme.attrib.get("start", ""))
        stop = _parse_xmltv_dt(programme.attrib.get("stop", ""))
        title_el = programme.find("title")
        title = (title_el.text or "").strip() if title_el is not None else ""
        if not cid or not start or not stop or stop <= start or not title:
            continue
        if stop <= window_start or start >= window_end:
            continue
        slots_by_id.setdefault(cid, []).append(
            {"s": start.isoformat(), "e": stop.isoformat(), "t": title}
        )
    for cid, slots in slots_by_id.items():
        seen = set()
        unique = []
        for slot in sorted(slots, key=lambda x: (x["s"], x["e"], x["t"])):
            key = (slot["s"], slot["e"], slot["t"])
            if key not in seen:
                seen.add(key)
                unique.append(slot)
        slots_by_id[cid] = unique
    ids_by_name = {}
    for cid, names in names_by_id.items():
        if cid not in slots_by_id:
            continue
        for name in names:
            norm = epg_norm_name(name)
            if norm:
                ids_by_name.setdefault(norm, set()).add(cid)
    ids_by_stem = {}
    for cid in slots_by_id:
        stem = re.sub(r"\.[a-z]{2,3}$", "", cid)
        if stem and stem != cid:
            ids_by_stem.setdefault(stem, set()).add(cid)
    return slots_by_id, ids_by_name, ids_by_stem, names_by_id


# Curated radio guide ids (build 274): stations Ed asked for by name,
# verified in the UK guide file 2026-12-27. Keyed by cleaned name so
# the curated EXTRA_RADIO_STATIONS entries (eagle.* tvg-ids) match.
EPG_RADIO_CURATED = {
    "lbc": "lbc.uk",
    "talksport": "talksport.uk",
    "bbcradio1xtra": "bbcradio1xtra.uk",
}
# Guide entries that are plainly TV must never lend their schedule to a
# radio station that happens to share a name (e.g. MyMusic.al TV is
# not My Music Radio; Gold.al TV is not Top Gold Radio).
_EPG_TVISH = re.compile(
    r"(?i)(?:\btv\b|television|cinema|movies?|films?|channel)")


def match_epg_slots(entry, index, radio=False):
    """Exact stripped tvg-id, then unique stem, then unique cleaned name.

    Radio (build 274) is stricter: curated ids first, then a unique
    cleaned-name match whose guide entry is not plainly a TV channel.
    A wrong schedule is worse than a blank line."""
    slots_by_id, ids_by_name, ids_by_stem, names_by_id = index
    if radio:
        norm = epg_norm_name(entry.name)
        curated = EPG_RADIO_CURATED.get(norm)
        if curated and curated in slots_by_id:
            return norm, slots_by_id[curated]
        if len(norm) < 3:
            return None, None
        candidates = ids_by_name.get(norm, set())
        if len(candidates) != 1:
            return None, None
        cid = next(iter(candidates))
        display = " ".join(names_by_id.get(cid, []))
        if _EPG_TVISH.search(cid) or _EPG_TVISH.search(display):
            return None, None
        return norm, slots_by_id[cid]
    attrs = dict(ATTR_RE.findall(entry.text.splitlines()[0])) if entry.text else {}
    tvg_id = epg_strip_feed(attrs.get("tvg-id", ""))
    if tvg_id and tvg_id in slots_by_id:
        return tvg_id, slots_by_id[tvg_id]
    if tvg_id:
        stem = re.sub(r"\.[a-z]{2,3}$", "", tvg_id)
        candidates = ids_by_stem.get(stem, set())
        if len(candidates) == 1:
            cid = next(iter(candidates))
            return tvg_id, slots_by_id[cid]
    for raw_name in (attrs.get("tvg-name", ""), entry.name):
        norm = epg_norm_name(raw_name)
        if not norm:
            continue
        candidates = ids_by_name.get(norm, set())
        if len(candidates) == 1:
            cid = next(iter(candidates))
            return (tvg_id or norm), slots_by_id[cid]
    return None, None


def _previous_epg_count(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return len(data) if isinstance(data, dict) else 0
    except (OSError, ValueError):
        return 0


def _atomic_write_text(path, text):
    fd, temp_name = tempfile.mkstemp(prefix=".epg-", suffix=".json", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
        os.replace(temp_name, path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise


def update_epg(base_dir, entries, epg_fetcher=fetch_epg_bytes, now=None):
    """Write epg/<code>.json for every EPG_GROUPS country. Never raises:
    guide trouble keeps the
    previous guide file and must not stop the playlist publishing."""
    base_dir = Path(base_dir)
    now = now or datetime.now(timezone.utc)
    window_start = now - timedelta(hours=2)
    window_end = now + timedelta(hours=26)  # ~28h of schedule from build
    by_group = {}
    for entry in entries:
        code = EPG_GROUPS.get(entry.group) or EPG_RADIO_GROUPS.get(entry.group)
        if code:
            by_group.setdefault(code, []).append(entry)
    # Fetch/index the needed sources in parallel (bounded: some country
    # XML files are tens of MB). A source failure is stored, not raised,
    # so one bad country never blocks the others or the playlist.
    needed_sources = sorted({EPG_GROUP_SOURCE[code] for code in by_group})
    indexes = {}
    source_errors = {}

    def _load_source(source):
        return index_xmltv(
            epg_fetcher(EPG_SOURCES[source]), window_start, window_end
        )

    if needed_sources:
        with ThreadPoolExecutor(max_workers=min(4, len(needed_sources))) as pool:
            futures = {pool.submit(_load_source, src): src
                       for src in needed_sources}
            for future, source in futures.items():
                try:
                    indexes[source] = future.result()
                except Exception as exc:
                    source_errors[source] = exc
    results = {}
    for code, group_entries in sorted(by_group.items()):
        out_path = base_dir / "epg" / f"{code}.json"
        try:
            source = EPG_GROUP_SOURCE[code]
            if source in source_errors:
                raise source_errors[source]
            guide = {}
            matched = 0
            for entry in group_entries:
                key, slots = match_epg_slots(
                    entry, indexes[source],
                    radio=entry.group in EPG_RADIO_GROUPS)
                if key and slots:
                    guide[key] = slots
                    matched += 1
            previous = _previous_epg_count(out_path)
            floor = EPG_FLOORS.get(code, 1)
            if matched < floor or (previous and matched < previous * 0.5):
                print(
                    f"EPG {code}: only {matched}/{len(group_entries)} matched "
                    f"(floor {floor}, previous {previous}) — keeping previous guide",
                    file=sys.stderr,
                )
                results[code] = {"matched": matched, "total": len(group_entries),
                                 "kept_previous": True}
                continue
            rendered_guide = (
                json.dumps(guide, ensure_ascii=False, separators=(",", ":")) + "\n"
            )
            size = len(rendered_guide.encode("utf-8"))
            if size > EPG_MAX_BYTES:
                print(
                    f"EPG {code}: guide would be {size} bytes "
                    f"(max {EPG_MAX_BYTES}) — keeping previous guide",
                    file=sys.stderr,
                )
                results[code] = {"matched": matched,
                                 "total": len(group_entries),
                                 "kept_previous": True, "bytes": size}
                continue
            if size > EPG_WARN_BYTES:
                print(f"EPG {code}: warning, guide is {size} bytes",
                      file=sys.stderr)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            _atomic_write_text(out_path, rendered_guide)
            print(f"EPG {code}: {matched}/{len(group_entries)} channels, "
                  f"{len(guide)} guide entries, {size} bytes")
            results[code] = {"matched": matched, "total": len(group_entries),
                             "entries": len(guide), "bytes": size}
        except Exception as exc:  # guide failure never breaks the playlist
            print(f"EPG {code}: failed ({exc}) — keeping previous guide",
                  file=sys.stderr)
            results[code] = {"matched": 0, "total": len(group_entries),
                             "kept_previous": True, "error": str(exc)}
    return results


# 📰 Teletext World News: public RSS headlines trimmed at build time into
# one tiny shards/news.json, so TVs never fetch/parse XML or hit CORS.
# Failure keeps the previous shard and never breaks the playlist.
NEWS_SOURCES = [
    (102, "BBC World", "https://feeds.bbci.co.uk/news/world/rss.xml"),
    (103, "Al Jazeera", "https://www.aljazeera.com/xml/rss/all.xml"),
    (104, "The Guardian", "https://www.theguardian.com/world/rss"),
    (105, "DW", "https://rss.dw.com/rdf/rss-en-all"),
    (106, "Sky News", "https://feeds.skynews.com/feeds/rss/world.xml"),
]
# Section pages: two public RSS sources each, merged and deduped.
NEWS_SECTIONS = [
    (108, "Sport", [("BBC Sport", "https://feeds.bbci.co.uk/sport/rss.xml"),
                    ("Guardian Sport", "https://www.theguardian.com/sport/rss")]),
    (109, "Business", [("BBC Business", "https://feeds.bbci.co.uk/news/business/rss.xml"),
                       ("Guardian Business", "https://www.theguardian.com/business/rss")]),
    (110, "Technology", [("BBC Technology", "https://feeds.bbci.co.uk/news/technology/rss.xml"),
                         ("Guardian Technology", "https://www.theguardian.com/technology/rss")]),
    (111, "Entertainment", [("BBC Entertainment", "https://feeds.bbci.co.uk/news/entertainment_and_arts/rss.xml"),
                            ("Guardian Culture", "https://www.theguardian.com/culture/rss")]),
]
NEWS_MAX_BYTES = 180_000
HOROSCOPE_SIGNS = ["Aries","Taurus","Gemini","Cancer","Leo","Virgo","Libra","Scorpio","Sagittarius","Capricorn","Aquarius","Pisces"]
HOROSCOPE_DATES = {"Aries":"21 Mar–19 Apr","Taurus":"20 Apr–20 May","Gemini":"21 May–20 Jun","Cancer":"21 Jun–22 Jul","Leo":"23 Jul–22 Aug","Virgo":"23 Aug–22 Sep","Libra":"23 Sep–22 Oct","Scorpio":"23 Oct–21 Nov","Sagittarius":"22 Nov–21 Dec","Capricorn":"22 Dec–19 Jan","Aquarius":"20 Jan–18 Feb","Pisces":"19 Feb–20 Mar"}

def _news_clean(value, limit):
    text = re.sub(r"<[^>]+>", " ", html_lib.unescape(str(value or "")))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit].rstrip() + ("…" if len(text) > limit else "")

def _news_time(value):
    value = str(value or "").strip()
    for parser in (lambda v: parsedate_to_datetime(v),
                   lambda v: datetime.fromisoformat(v.replace("Z", "+00:00"))):
        try:
            dt = parser(value)
            if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
            return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        except Exception:
            pass
    return ""


# 📰 Gentle standby filter (build 264, Claude/Ed): sexual violence,
# child abuse, suicide/self-harm and graphic violence are flagged
# gentle=False — skipped on the home-screen standby cycle and its
# Listen presenter and Teletext too (Claude/Ed superseded).
# War/killed/dead/attack stay, or normal news disappears. Lists are
# phrases/stems (* = any ending) per language; English also checked
# in every shard. Drafted translations, not native-verified.
GENTLE_TERMS = {
 "en": ["rape","raped","rapist","sexual abuse","sexual assault","sexual violence","child abuse","child sexual","paedophil*","pedophil*","grooming","suicide","self-harm","self harm","behead*","dismember*","tortur*","massacre*","mutilat*","active shooter"],
 "sq": ["përdhun*","abuzim seksual","abuzim i fëmijëve","abuzimi i fëmijëve","pedofil*","vetëvras*","vetëdëmt*","prerje koke","tortur*","masakr*"],
 "it": ["stupr*","violenza sessuale","abusi sessuali","abuso sessuale","abusi sui minori","pedofil*","suicid*","autolesion*","decapit*","tortur*","massacr*"],
 "de": ["vergewaltig*","kindesmissbrauch","missbrauch von kindern","sexueller missbrauch","sexuelle gewalt","pädophil*","suizid","selbstmord","selbstverletz*","enthaupt*","folter*","massaker"],
 "fr": ["viol","violée","violées","agression sexuelle","abus sexuel","abus sur mineur","pédophil*","suicid*","automutil*","décapit*","tortur*","massacre"],
 "es": ["violación","violada","violadas","violado","agresión sexual","abuso sexual","abuso infantil","pederast*","pedófil*","suicid*","autolesion*","decapit*","descuartiz*","tortur*","masacre"],
 "tr": ["tecavüz","cinsel istismar","cinsel saldırı","çocuk istismarı","pedofil*","intihar","kendine zarar","kafa kesme","işkence","katliam"],
 "ar": ["اغتصاب","اعتداء جنسي","عنف جنسي","إساءة للأطفال","اعتداء على الأطفال","انتحار","إيذاء النفس","قطع رأس","تعذيب","مجزرة"],
 "ru": ["изнасилован*","сексуальное насилие","сексуального насилия","жестокое обращение с детьми","педофил*","самоубийств*","самоповрежд*","обезглавл*","пытк*","резня"],
 "ro": ["viol","agresiune sexuală","abuz sexual","abuz asupra copiilor","pedofil*","sinucid*","automutil*","decapit*","tortur*","masacr*"],
 "uk": ["зґвалтуван*","сексуальне насильство","сексуального насильства","жорстоке поводження з дітьми","педофіл*","самогубств*","самоушкодж*","обезголовл*","катуван*","різанина"],
 "be": ["згвалтаван*","сэксуальны гвалт","жорсткае абыходжанне з дзецьмі","педафіл*","самагубств*","самапашкодж*","абезгалоўл*","катаван*","разня"],
 "zh": ["强奸","性侵犯","性虐待","虐待儿童","儿童性","恋童癖","自杀","自残","斩首","酷刑","屠杀"],
 "ja": ["強姦","レイプ","性的虐待","性的暴行","児童虐待","小児性愛","自殺","自傷","斬首","拷問","虐殺"],
 "hi": ["बलात्कार","यौन शोषण","यौन हिंसा","बाल शोषण","पीडोफाइल","आत्महत्या","आत्म-हानि","सिर कलम","यातना","नरसंहार"],
 "pt": ["estupr*","abuso sexual","violência sexual","abuso infantil","pedófil*","suicíd*","automutil*","decapit*","esquartej*","tortur*","massacre"],
 "pl": ["zgwałc*","przemoc seksualna","wykorzystywanie seksualne","krzywdzenie dzieci","pedofil*","samobój*","samookalecz*","dekapitac*","tortur*","masakr*"],
 "ur": ["عصمت دری","جنسی زیادتی","جنسی تشدد","بچوں سے زیادتی","خودکشی","خود کو نقصان","سر قلم","اذیت","قتل عام"],
 "sr": ["silovanj*","seksualno zlostavljanje","zlostavljanje dece","pedofil*","samoubistv*","samopovređivanj*","odrubljivanje glave","mučenj*","masakr*"],
}
def _gentle_norm(text):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))
def gentle_ok(title, summary, lang="en"):
    """False when a story is too distressing for the home screen."""
    text = _gentle_norm(f"{title} {summary}")
    terms = list(GENTLE_TERMS.get(lang) or []) + list(GENTLE_TERMS["en"])
    for term in terms:
        t = _gentle_norm(term)
        if t.endswith("*"):
            if re.search(r"(?<!\w)" + re.escape(t[:-1]), text):
                return False
        elif " " in t or not t.isascii():
            if t in text:
                return False
        elif re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", text):
            return False
    return True
def flag_gentle_pages(pages, lang="en"):
    flagged = 0
    for page in (pages or {}).values():
        for item in (page.get("items") or []):
            ok = gentle_ok(item.get("title"), item.get("summary"), lang)
            item["gentle"] = ok
            flagged += 0 if ok else 1
    return flagged

def parse_news_feed(xml_bytes, source, limit=8):
    root = ET.fromstring(xml_bytes)
    items = []
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        fields = {}
        for child in node:
            tag = child.tag.rsplit("}", 1)[-1]
            if tag == "link" and child.get("href"):
                fields.setdefault("link", child.get("href"))
            elif child.text and child.text.strip():
                fields.setdefault(tag, child.text.strip())
        title = _news_clean(fields.get("title"), 140)
        if not title:
            continue
        items.append({
            "title": title,
            "summary": _news_clean(fields.get("description") or fields.get("summary") or "", 220),
            "source": source,
            "time": _news_time(fields.get("pubDate") or fields.get("published") or fields.get("updated") or fields.get("date")),
            "link": (str(fields.get("link") or "")[:300] if str(fields.get("link") or "").lower().startswith(("http://","https://")) else ""),
        })
        if len(items) >= limit:
            break
    return items

def fetch_news_bytes(url):
    req = urllib.request.Request(url, headers={"User-Agent": "EagleTV/1.0 (+https://eagle-tv.pages.dev)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read(2_000_000)

def fetch_horoscope(fetcher=fetch_news_bytes):
    """Daily horoscopes (free horoscope-app-api, no key) for P107."""
    def load(sign):
        url = "https://horoscope-app-api.vercel.app/api/v1/get-horoscope/daily?sign=" + sign + "&day=TODAY"
        data = json.loads(fetcher(url).decode("utf-8", "replace"))
        d = data.get("data") or {}
        text = _news_clean(d.get("horoscope"), 700)
        if not text:
            raise ValueError("empty horoscope")
        return {"sign": sign, "dates": HOROSCOPE_DATES[sign], "text": text,
                "date": str(d.get("date") or "")[:10]}
    signs = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = {pool.submit(load, sign): sign for sign in HOROSCOPE_SIGNS}
        for fut, sign in futs.items():
            try:
                signs.append(fut.result())
            except Exception as exc:
                print(f"Horoscope {sign}: failed ({exc})")
    order = {sign: i for i, sign in enumerate(HOROSCOPE_SIGNS)}
    signs.sort(key=lambda x: order[x["sign"]])
    return signs



def fetch_news_sections(news_fetcher=fetch_news_bytes):
    """Sport/Business/Technology/Entertainment pages (108-111).

    Each section merges two RSS sources, dedupes by title, newest
    first, top 10. A failed source never sinks its section, and a
    failed section is simply absent (caller keeps the previous page).
    """
    def load(spec):
        page, title, sources = spec
        items, seen = [], set()
        for name, url in sources:
            try:
                for item in parse_news_feed(news_fetcher(url), name):
                    key = item["title"].lower().strip()
                    if key and key not in seen:
                        seen.add(key); items.append(item)
            except Exception as exc:
                print(f"News {name}: failed ({exc})")
        items.sort(key=lambda i: i.get("time") or "", reverse=True)
        return page, title, items[:10]
    pages = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {pool.submit(load, spec): spec for spec in NEWS_SECTIONS}
        for fut, spec in futures.items():
            try:
                page, title, items = fut.result()
                if items:
                    pages[str(page)] = {"title": title, "items": items}
                else:
                    print(f"News {title}: no items")
            except Exception as exc:
                print(f"News {spec[1]}: failed ({exc})")
    return pages


# ⚽ Football P112 (Ed, 2026-12-23): Premier League + Champions
# League, La Liga, Serie A, Bundesliga, Ligue 1 + Champions
# League from ESPN's public scoreboard (free, no key, CORS * so
# the player can also refresh live every 60s). The shard carries fixtures, finished
# results and last-5 form (W/D/L, home/away) per ESPN team; the
# player live-refreshes scores on top and falls back to this shard.
FOOTBALL_ESPN = [("eng.1", "Premier League"), ("esp.1", "La Liga"),
                 ("ita.1", "Serie A"), ("ger.1", "Bundesliga"),
                 ("fra.1", "Ligue 1"), ("uefa.champions", "Champions League")]
FOOTBALL_TSDB = []  # Ed final: England/Spain/Italy/Germany/France + UCL only

def _espn_score(c):
    sc = c.get("score")
    if isinstance(sc, dict):
        return sc.get("displayValue")
    return sc

def _espn_match(ev, league):
    comp = (ev.get("competitions") or [{}])[0]
    cs = comp.get("competitors") or []
    home = next((c for c in cs if c.get("homeAway") == "home"), cs[0] if cs else {})
    away = next((c for c in cs if c.get("homeAway") == "away"), cs[1] if len(cs) > 1 else {})
    st = ((ev.get("status") or {}).get("type") or {})
    return {
        "league": league,
        "home": ((home.get("team") or {}).get("shortDisplayName") or (home.get("team") or {}).get("displayName") or "?"),
        "away": ((away.get("team") or {}).get("shortDisplayName") or (away.get("team") or {}).get("displayName") or "?"),
        "homeId": (home.get("team") or {}).get("id"),
        "awayId": (away.get("team") or {}).get("id"),
        "hs": _espn_score(home), "as": _espn_score(away),
        "date": ev.get("date") or "",
        "state": st.get("state") or "pre",
        "detail": st.get("shortDetail") or "",
        "clock": (ev.get("status") or {}).get("displayClock") or "",
    }

def _team_form(fetcher, code, team_id):
    """Last 5 finished results for one team: [{r: W/D/L, ha: H/A}]."""
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/teams/{team_id}/schedule"
    data = json.loads(fetcher(url).decode("utf-8", "replace"))
    done = []
    for ev in data.get("events") or []:
        comp = (ev.get("competitions") or [{}])[0]
        if ((comp.get("status") or {}).get("type") or {}).get("state") != "post":
            continue
        cs = comp.get("competitors") or []
        me = next((c for c in cs if str((c.get("team") or {}).get("id")) == str(team_id)), None)
        op = next((c for c in cs if c is not me), None)
        if not me or not op:
            continue
        try:
            mine, theirs = int(_espn_score(me)), int(_espn_score(op))
        except (TypeError, ValueError):
            continue
        done.append((ev.get("date") or "", {
            "r": "W" if mine > theirs else ("D" if mine == theirs else "L"),
            "ha": "H" if me.get("homeAway") == "home" else "A",
        }))
    done.sort(key=lambda x: x[0])
    return [f for _d, f in done[-5:]]

def _football_bytes(url):
    # ESPN 403s the EagleTV user-agent; a plain browser UA works.
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; EagleTV/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read(2_000_000)

def fetch_football(fetcher=None, now=None):
    """P112 matches with form. Never raises; [] on total failure."""
    fetcher = fetcher or _football_bytes
    now = now or datetime.now(timezone.utc)
    matches = []
    form_jobs = {}  # (code, team_id) -> [match dicts needing home/away form]
    for code, league in FOOTBALL_ESPN:
        seen, evs = set(), []
        for suffix in ("", "?dates=" + now.strftime("%Y%m%d"),
                       "?dates=" + (now - timedelta(days=1)).strftime("%Y%m%d")):
            try:
                url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{code}/scoreboard{suffix}"
                data = json.loads(fetcher(url).decode("utf-8", "replace"))
                for ev in data.get("events") or []:
                    if ev.get("id") not in seen:
                        seen.add(ev.get("id")); evs.append(ev)
            except Exception as exc:
                print(f"Football {league}: scoreboard failed ({exc})")
        ms = [_espn_match(ev, league) for ev in evs]
        ms.sort(key=lambda m: m["date"])
        finished = [m for m in ms if m["state"] == "post"][-10:]
        upcoming = [m for m in ms if m["state"] != "post"][:12]
        for m in finished + upcoming:
            matches.append(m)
            for side in ("home", "away"):
                tid = m.pop(side + "Id", None)
                if tid:
                    form_jobs.setdefault((code, tid), []).append((m, side))
    if form_jobs:
        def load_form(job):
            (code, tid), targets = job
            try:
                form = _team_form(fetcher, code, tid)
            except Exception:
                form = []
            for m, side in targets:
                if form:
                    m[side + "Form"] = form
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(load_form, list(form_jobs.items())[:72]))
    for league_id, league in FOOTBALL_TSDB:
        for kind in ("eventsnextleague", "eventspastleague"):
            try:
                url = f"https://www.thesportsdb.com/api/v1/json/123/{kind}.php?id={league_id}"
                data = json.loads(fetcher(url).decode("utf-8", "replace"))
                for ev in (data.get("events") or [])[:5]:
                    hs, as_ = ev.get("intHomeScore"), ev.get("intAwayScore")
                    matches.append({
                        "league": league,
                        "home": ev.get("strHomeTeam") or "?",
                        "away": ev.get("strAwayTeam") or "?",
                        "hs": hs, "as": as_,
                        "date": (ev.get("dateEvent") or "") + "T" + (ev.get("strTime") or "00:00:00") + "Z",
                        "state": "post" if hs is not None else "pre",
                        "detail": ev.get("strStatus") or "",
                        "clock": "",
                    })
            except Exception as exc:
                print(f"Football {league}: failed ({exc})")
    matches.sort(key=lambda m: (m["league"], m["date"]))
    return matches

def update_news(base_dir, news_fetcher=fetch_news_bytes, now=None):
    """Write shards/news.json. Never raises; keeps previous on failure."""
    out = Path(base_dir) / "shards" / "news.json"
    def load(spec):
        page, name, url = spec
        return page, name, parse_news_feed(news_fetcher(url), name)
    pages, ok = {}, 0
    previous = {}
    if out.exists():
        try:
            previous = (json.loads(out.read_text(encoding="utf-8")).get("pages") or {})
        except Exception:
            previous = {}
    try:
        sections = fetch_news_sections(news_fetcher)
    except Exception as exc:
        print(f"News sections: failed ({exc})"); sections = {}
    # A section that fails today keeps yesterday's page rather than vanishing.
    for page, _title, _sources in NEWS_SECTIONS:
        if str(page) not in sections and previous.get(str(page), {}).get("items"):
            sections[str(page)] = previous[str(page)]
    try:
        horoscope = fetch_horoscope(news_fetcher)
    except Exception as exc:
        print(f"Horoscope: failed ({exc})"); horoscope = []
    try:
        football = fetch_football(now=now)
    except Exception as exc:
        print(f"Football: failed ({exc})"); football = []
    if not football and previous.get("112", {}).get("matches"):
        football = previous["112"]["matches"]
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(load, spec): spec for spec in NEWS_SOURCES}
        for fut, spec in futures.items():
            try:
                page, name, items = fut.result()
                if items:
                    pages[str(page)] = {"title": name, "items": items}; ok += 1
                else:
                    print(f"News {name}: no items")
            except Exception as exc:
                print(f"News {spec[1]}: failed ({exc})")
    total = sum(len(v["items"]) for v in pages.values())
    if ok < 3 or total < 20:
        print(f"News: only {ok} sources/{total} items — keeping previous headlines")
        if (len(horoscope) >= 10 or sections or football) and out.exists():
            try:
                payload = json.loads(out.read_text(encoding="utf-8"))
                if len(horoscope) >= 10:
                    payload.setdefault("pages", {})["107"] = {"title": "Horoscope", "signs": horoscope}
                payload.setdefault("pages", {}).update(sections)
                if football:
                    payload["pages"]["112"] = {"title": "Football", "matches": football}
                flag_gentle_pages(payload["pages"], "en")
                payload["pages"] = dict(sorted(payload["pages"].items()))
                rendered = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
                if len(rendered.encode()) <= NEWS_MAX_BYTES:
                    _atomic_write_text(out, rendered)
                    print(f"News merge: horoscope {len(horoscope)} signs, sections {sorted(sections)} -> shards/news.json")
                    return {"ok": ok, "total": total, "kept_previous": False, "horoscope": len(horoscope), "sections": sorted(sections)}
            except Exception as exc:
                print(f"News merge: failed ({exc})")
        return {"ok": ok, "total": total, "kept_previous": True}
    mixed = [item for v in pages.values() for item in v["items"]]
    mixed.sort(key=lambda i: i.get("time") or "", reverse=True)
    pages["101"] = {"title": "World News", "items": mixed[:10]}
    if len(horoscope) >= 10:
        pages["107"] = {"title": "Horoscope", "signs": horoscope}
    pages.update(sections)
    if football:
        pages["112"] = {"title": "Football", "matches": football}
    flagged = flag_gentle_pages(pages, "en")
    print(f"News gentle filter: {flagged} flagged, skipped standby/Teletext/Listen")
    payload = {"updated": (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
               "pages": dict(sorted(pages.items()))}
    rendered = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if len(rendered.encode()) > NEWS_MAX_BYTES:
        print("News: shard too large — keeping previous")
        return {"ok": ok, "total": total, "kept_previous": True}
    out.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(out, rendered)
    section_total = sum(len(v["items"]) for v in sections.values())
    print(f"News: {ok} sources, {total} headlines + {section_total} section headlines "
          f"({', '.join(sorted(sections))}), {len(rendered.encode())} bytes -> shards/news.json")
    return {"ok": ok, "total": total, "kept_previous": False, "sections": sorted(sections)}


# 🌍 Multilingual news (Ed, 2026-12-23): headlines on screen and
# presenter voices in the device/UI language. English stays in
# shards/news.json (with horoscope and football); each
# other UI language gets shards/news-<lang>.json from native,
# reputable public RSS feeds, refreshed on the same 3-hour cycle.
# Smaller than English (3 sources x6, sections x6) to keep the
# 3-hourly presenter-audio renders sane. Horoscope/football are
# merged from the English shard by the player.
NEWS_LANGS = {
    "sq": {
        "world": "Lajme nga Bota",
        "sources": [(102, "RTSH", "https://rtsh.al/feed/"),
                    (103, "Euronews Shqip", "https://euronews.al/feed/"),
                    (104, "Telegrafi", "https://telegrafi.com/feed/")],
        "sections": [(108, "Sporti", [("Euronews Sport", "https://euronews.al/category/sport/feed/")]),
                     (109, "Ekonomia", [("Euronews Ekonomi", "https://euronews.al/category/ekonomia/feed/")]),
                     (110, "Teknologjia", [("Euronews Teknologji", "https://euronews.al/category/teknologji/feed/")]),
                     (111, "Kultura", [("Telegrafi Magazina", "https://telegrafi.com/category/magazina/feed/")])],
        "voices": {"female": "sq-AL-AnilaNeural", "male": "sq-AL-IlirNeural"},
        "welcome": ("Mirë se vini në Eagle TV News. Ja titujt e sotëm nga e gjithë bota.",
                    "Dhe më vonë, sporti, me rezultatet më të fundit."),
    },
    "it": {
        "world": "Notizie dal Mondo",
        "sources": [(102, "ANSA", "https://www.ansa.it/sito/notizie/topnews/topnews_rss.xml"),
                    (103, "Corriere", "https://xml2.corriereobjects.it/rss/homepage.xml"),
                    (104, "La Repubblica", "https://www.repubblica.it/rss/homepage/rss2.0.xml")],
        "sections": [(108, "Sport", [("ANSA Sport", "https://www.ansa.it/sito/notizie/sport/sport_rss.xml")]),
                     (109, "Economia", [("ANSA Economia", "https://www.ansa.it/sito/notizie/economia/economia_rss.xml")]),
                     (110, "Tecnologia", [("ANSA Tecnologia", "https://www.ansa.it/sito/notizie/tecnologia/tecnologia_rss.xml")]),
                     (111, "Cultura", [("ANSA Cultura", "https://www.ansa.it/sito/notizie/cultura/cultura_rss.xml")])],
        "voices": {"female": "it-IT-ElsaNeural", "male": "it-IT-GiuseppeNeural"},
        "welcome": ("Benvenuti a Eagle TV News. Ecco i titoli di oggi da tutto il mondo.",
                    "E più tardi, lo sport, con gli ultimi risultati."),
    },
    "de": {
        "world": "Weltnachrichten",
        "sources": [(102, "Tagesschau", "https://www.tagesschau.de/xml/rss2/"),
                    (103, "DW Deutsch", "https://rss.dw.com/rdf/rss-de-all"),
                    (104, "Spiegel", "https://www.spiegel.de/schlagzeilen/index.rss")],
        "sections": [(108, "Sport", [("Sportschau", "https://www.sportschau.de/index~rss2.xml")]),
                     (109, "Wirtschaft", [("Handelsblatt", "https://www.handelsblatt.com/contentexport/feed/schlagzeilen")]),
                     (110, "Technologie", [("Heise", "https://www.heise.de/rss/heise.rdf")]),
                     (111, "Kultur", [("Spiegel Kultur", "https://www.spiegel.de/kultur/index.rss")])],
        "voices": {"female": "de-DE-KatjaNeural", "male": "de-DE-ConradNeural"},
        "welcome": ("Willkommen bei Eagle TV News. Hier sind die heutigen Schlagzeilen aus aller Welt.",
                    "Und später der Sport, mit den neuesten Ergebnissen."),
    },
    "fr": {
        "world": "Actualités du Monde",
        "sources": [(102, "France 24", "https://www.france24.com/fr/rss"),
                    (103, "Le Monde", "https://www.lemonde.fr/rss/une.xml"),
                    (104, "Franceinfo", "https://www.francetvinfo.fr/titres.rss")],
        "sections": [(108, "Sport", [("L'Équipe", "https://www.lequipe.fr/rss/actu_rss.xml")]),
                     (109, "Économie", [("Les Échos", "https://www.lesechos.fr/rss/rss_une.xml")]),
                     (110, "Technologie", [("Numerama", "https://www.numerama.com/feed/")]),
                     (111, "Culture", [("Franceinfo Culture", "https://www.francetvinfo.fr/culture.rss")])],
        "voices": {"female": "fr-FR-DeniseNeural", "male": "fr-FR-HenriNeural"},
        "welcome": ("Bienvenue sur Eagle TV News. Voici les titres d'aujourd'hui du monde entier.",
                    "Et plus tard, le sport, avec les derniers résultats."),
    },
    "es": {
        "world": "Noticias del Mundo",
        "sources": [(102, "El País", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/portada"),
                    (103, "RTVE", "https://api2.rtve.es/rss/temas_noticias.xml"),
                    (104, "El Mundo", "https://e00-elmundo.uecdn.es/elmundo/rss/portada.xml")],
        "sections": [(108, "Deportes", [("Marca", "https://e00-marca.uecdn.es/rss/portada.xml")]),
                     (109, "Economía", [("Cinco Días", "https://cincodias.elpais.com/seccion/rss/mercados/")]),
                     (110, "Tecnología", [("Xataka", "https://www.xataka.com/feedburner.xml")]),
                     (111, "Cultura", [("El País Cultura", "https://feeds.elpais.com/mrss-s/pages/ep/site/elpais.com/section/cultura/portada")])],
        "voices": {"female": "es-ES-ElviraNeural", "male": "es-ES-AlvaroNeural"},
        "welcome": ("Bienvenidos a Eagle TV News. Estos son los titulares de hoy de todo el mundo.",
                    "Y más tarde, el deporte, con los últimos resultados."),
    },
    "tr": {
        "world": "Dünya Haberleri",
        "sources": [(102, "TRT Haber", "https://www.trthaber.com/sondakika_articles.rss"),
                    (103, "Anadolu", "https://www.aa.com.tr/tr/rss/default?cat=guncel"),
                    (104, "NTV", "https://www.ntv.com.tr/son-dakika.rss")],
        "sections": [(108, "Spor", [("Hürriyet Spor", "https://www.hurriyet.com.tr/rss/spor")]),
                     (109, "Ekonomi", [("NTV Ekonomi", "https://www.ntv.com.tr/ekonomi.rss")]),
                     (110, "Teknoloji", [("Webtekno", "https://www.webtekno.com/rss.xml")]),
                     (111, "Kültür", [("Hürriyet Kelebek", "https://www.hurriyet.com.tr/rss/kelebek")])],
        "voices": {"female": "tr-TR-EmelNeural", "male": "tr-TR-AhmetNeural"},
        "welcome": ("Eagle TV News'e hoş geldiniz. İşte dünyanın dört bir yanından bugünün manşetleri.",
                    "Ve daha sonra spor, en son sonuçlarla."),
    },
    # Build 211 (Ed, 2026-12-26): Arabic, 8th language. Feeds checked
    # 2026-12-26: Al Jazeera Arabic + BBC Arabic live in feed indexes
    # (100% 48h success); France 24 Arabic follows its /<lang>/rss
    # pattern. Builder keeps previous shard if <2 sources answer, and
    # the player falls back to English news, so a dead feed is safe.
    "ar": {
        "world": "أخبار العالم",
        "sources": [(102, "الجزيرة", "https://www.aljazeera.net/aljazeerarss/a7c186be-1baa-4bd4-9d80-a84db769f779/73d0e1b4-532f-45ef-b135-bfdff8b8cab9"),
                    (103, "بي بي سي عربي", "https://feeds.bbci.co.uk/arabic/rss.xml"),
                    (104, "فرانس 24", "https://www.france24.com/ar/rss")],
        "sections": [(108, "رياضة", [("بي بي سي رياضة", "https://feeds.bbci.co.uk/arabic/sports/rss.xml")]),
                     (109, "اقتصاد", [("بي بي سي اقتصاد", "https://feeds.bbci.co.uk/arabic/business/rss.xml")]),
                     (110, "تكنولوجيا", [("بي بي سي علوم وتكنولوجيا", "https://feeds.bbci.co.uk/arabic/scienceandtech/rss.xml")]),
                     (111, "ثقافة", [("فرانس 24 ثقافة", "https://www.france24.com/ar/culture/rss")])],
        "voices": {"female": "ar-SA-ZariyahNeural", "male": "ar-SA-HamedNeural"},
        "welcome": ("مرحباً بكم في أخبار Eagle TV. إليكم عناوين اليوم من حول العالم.",
                    "وبعد قليل، الرياضة، مع أحدث النتائج."),
    },
    # Build 214 (Ed, 2026-12-26): Russian, 9th language. Feeds
    # checked 2026-12-26 in feed indexes: BBC Russian + Meduza
    # (100% 48h success), DW Russian rss-ru-news listed/tested;
    # Euronews Russian via FeedBurner. Sections follow DW/Euronews
    # patterns + Meduza articles (culture) — builder keeps previous
    # shard if <2 sources answer, player falls back to English.
    "ru": {
        "world": "Мировые новости",
        "sources": [(102, "Би-би-си Русская служба", "https://feeds.bbci.co.uk/russian/rss.xml"),
                    (103, "DW на русском", "https://rss.dw.com/xml/rss-ru-news"),
                    (104, "Медуза", "https://meduza.io/rss/all")],
        "sections": [(108, "Спорт", [("Euronews Спорт", "https://feeds.feedburner.com/euronews/ru/sport/"),
                                      ("DW Спорт", "https://rss.dw.com/xml/rss-ru-sport")]),
                     (109, "Экономика", [("Euronews Экономика", "https://feeds.feedburner.com/euronews/ru/business/"),
                                          ("DW Экономика", "https://rss.dw.com/xml/rss-ru-eco")]),
                     (110, "Технологии", [("Euronews Технологии", "https://feeds.feedburner.com/euronews/ru/sci-tech/"),
                                           ("DW Наука", "https://rss.dw.com/xml/rss-ru-sci")]),
                     (111, "Культура", [("Медуза Статьи", "https://meduza.io/rss/articles"),
                                         ("Euronews Культура", "https://feeds.feedburner.com/euronews/ru/culture/")])],
        "voices": {"female": "ru-RU-SvetlanaNeural", "male": "ru-RU-DmitryNeural"},
        "welcome": ("Добро пожаловать в новости Eagle TV. Вот сегодняшние заголовки со всего мира.",
                    "А позже — спорт, с последними результатами."),
    },
    # Build 215 (Ed, 2026-12-26): Romanian, 10th language. Digi24
    # RSS exact URL index-verified (feeder/rssatom, 153 entries);
    # HotNews + Euronews Romania feeds feed-verified in indexes
    # (Inkline 2026-10-17) — exact /feed paths follow their
    # WordPress pattern; local curl was blocked by the egress
    # proxy for .ro domains, so first Actions run is the live
    # check. Section feeds follow Digi24 category patterns with
    # a second Romanian source each. Builder keeps previous
    # shard if <2 sources answer, player falls back to English.
    "ro": {
        "world": "Știri din lume",
        "sources": [(102, "Digi24", "https://www.digi24.ro/rss"),
                    (103, "HotNews", "https://www.hotnews.ro/feed"),
                    (104, "Euronews România", "https://www.euronews.ro/feed")],
        "sections": [(108, "Sport", [("Digi24 Sport", "https://www.digi24.ro/rss/sport"),
                                      ("GSP", "https://www.gsp.ro/rss")]),
                     (109, "Economie", [("Digi24 Economie", "https://www.digi24.ro/rss/economie"),
                                         ("Profit.ro", "https://www.profit.ro/rss")]),
                     (110, "Tehnologie", [("Digi24 Sci Tech", "https://www.digi24.ro/rss/sci-tech"),
                                           ("Go4it", "https://www.go4it.ro/feed")]),
                     (111, "Cultură", [("Digi24 Magazin", "https://www.digi24.ro/rss/magazin"),
                                        ("HotNews Cultură", "https://www.hotnews.ro/category/cultura/feed")])],
        "voices": {"female": "ro-RO-AlinaNeural", "male": "ro-RO-EmilNeural"},
        "welcome": ("Bine ați venit la știrile Eagle TV. Iată titlurile de astăzi din toată lumea.",
                    "Și mai târziu, sportul, cu cele mai recente rezultate."),
    },
    # Build 216 (Ed, 2026-12-26): Ukrainian, 11th language.
    # Verified 2026-12-26: Ukrinform + section feeds (XSPORT,
    # Ekonomichna Pravda, Mezha, Life Pravda) answered 200 by
    # curl with real RSS; DW Ukrainian rss-ukr-all checked by
    # Feeder ~1h before; BBC Ukrainian follows the BBC World
    # Service feeds.bbci.co.uk/<service>/rss.xml pattern (local
    # curl blocked by egress proxy). Builder keeps previous
    # shard if <2 sources answer, player falls back to English.
    "uk": {
        "world": "Світові новини",
        "sources": [(102, "BBC News Україна", "https://feeds.bbci.co.uk/ukrainian/rss.xml"),
                    (103, "DW українською", "https://rss.dw.com/rdf/rss-ukr-all"),
                    (104, "Укрінформ", "https://www.ukrinform.ua/rss/block-lastnews")],
        "sections": [(108, "Спорт", [("XSPORT", "https://xsport.ua/rss")]),
                     (109, "Економіка", [("Економічна правда", "https://www.epravda.com.ua/rss/")]),
                     (110, "Технології", [("Межа", "https://mezha.media/feed/")]),
                     (111, "Культура", [("Life Pravda", "https://life.pravda.com.ua/rss/")])],
        "voices": {"female": "uk-UA-PolinaNeural", "male": "uk-UA-OstapNeural"},
        "welcome": ("Ласкаво просимо до новин Eagle TV. Ось сьогоднішні заголовки з усього світу.",
                    "А пізніше — спорт, з останніми результатами."),
    },
    # Build 217 (Ed, 2026-12-26): Belarusian, 12th language.
    # Feeds fixed 2026-12-26: Svaboda API RSS is empty (0 items),
    # Nasha Niva/Belsat /feed did not answer in Actions (<2
    # sources, no shard). Hrodna.life + Budzma verified live
    # Belarusian RSS with items locally; Nasha kept as third.
    # Builder keeps previous shard if <2 sources answer,
    # player falls back to English.
    # VOICES: Microsoft's live edge voice list (309 voices,
    # checked 2026-12-26) has NO be-BY voice at all — no
    # Sviatlana/Dzmitry exists. Honest fallback: voices None,
    # no presenter MP3s are faked with a neighbouring language;
    # Listen uses the device voice (be-BY) where available.
    "be": {
        "world": "Сусветныя навіны",
        "sources": [(102, "Hrodna.life", "https://hrodna.life/feed"),
                    (103, "Будзьма беларусамі", "https://budzma.org/feed"),
                    (104, "Наша Ніва", "https://nashaniva.com/feed")],
        "sections": [(108, "Спорт", [("Белсат Спорт", "https://belsat.eu/category/sport/feed"),
                                      ("Наша Ніва Спорт", "https://nashaniva.com/category/sport/feed")]),
                     (109, "Эканоміка", [("Белсат Эканоміка", "https://belsat.eu/category/ekanomika/feed"),
                                          ("Наша Ніва Эканоміка", "https://nashaniva.com/category/ekanomika/feed")]),
                     (110, "Тэхналогіі", [("Белсат Тэхналогіі", "https://belsat.eu/category/tehnalogii/feed"),
                                           ("Наша Ніва Тэхналогіі", "https://nashaniva.com/category/tehnalogii/feed")]),
                     (111, "Культура", [("Белсат Культура", "https://belsat.eu/category/kultura/feed"),
                                         ("Наша Ніва Культура", "https://nashaniva.com/category/kultura/feed")])],
        "voices": {"female": None, "male": None},
        "welcome": ("Сардэчна запрашаем у навіны Eagle TV. Вось сённяшнія загалоўкі з усяго свету.",
                    "А пазней — спорт, з апошнімі вынікамі."),
    },
    # Build 218 (Ed, 2026-12-26): Chinese Simplified, 13th.
    # Feeds: BBC 中文简体 exact URL index-verified (Inoreader
    # 48h 100% success, 121 posts/week), DW中文 rss-chi-all
    # catalog-verified, 自由亚洲电台 curl 200 and parsed real
    # items locally. BBC/DW hosts blocked by local egress
    # proxy. Section feeds are category-pattern guesses;
    # builder drops dead sections safely.
    # Voices verified in Microsoft live edge list 2026-12-26.
    "zh": {
        "world": "世界新闻",
        "sources": [(102, "BBC中文", "https://feeds.bbci.co.uk/zhongwen/simp/rss.xml"),
                    (103, "德国之声中文", "https://rss.dw.com/rdf/rss-chi-all"),
                    (104, "自由亚洲电台", "https://www.rfa.org/mandarin/rss")],
        "sections": [(108, "体育", [("BBC中文体育", "https://feeds.bbci.co.uk/zhongwen/simp/sport/rss.xml"),
                                     ("德国之声体育", "https://rss.dw.com/rdf/rss-chi-sports")]),
                     (109, "经济", [("BBC中文经济", "https://feeds.bbci.co.uk/zhongwen/simp/business/rss.xml"),
                                     ("德国之声经济", "https://rss.dw.com/rdf/rss-chi-eco")]),
                     (110, "科技", [("BBC中文科技", "https://feeds.bbci.co.uk/zhongwen/simp/science/rss.xml"),
                                     ("德国之声科技", "https://rss.dw.com/rdf/rss-chi-sci")]),
                     (111, "文化", [("BBC中文文化", "https://feeds.bbci.co.uk/zhongwen/simp/culture/rss.xml"),
                                     ("德国之声文化", "https://rss.dw.com/rdf/rss-chi-cul")])],
        "voices": {"female": "zh-CN-XiaoxiaoNeural", "male": "zh-CN-YunxiNeural"},
        "welcome": ("欢迎收听Eagle TV新闻。这是今天来自世界各地的头条新闻。",
                    "稍后是体育新闻，带来最新赛果。"),
    },
    # Build 219 (Ed, 2026-12-26): Japanese, 14th language.
    # Feeds verified 2026-12-26: NHK主要 cat0 and 朝日新聞
    # headlines curl 200 and parsed real items locally;
    # BBCニュース日本語 exact URL index-verified (Inoreader
    # 48h 100%, 111 posts/week; bbci host blocked by local
    # egress proxy). Sections curl-verified: 朝日スポーツ/
    # 科学/文化 rdf + NHK経済 cat4 / スポーツ cat6 /
    # 科学・文化 cat2, all parsed locally.
    # Voices verified in Microsoft live edge list 2026-12-26.
    "ja": {
        "world": "世界ニュース",
        "sources": [(102, "NHKニュース", "https://www.nhk.or.jp/rss/news/cat0.xml"),
                    (103, "BBCニュース日本語", "https://feeds.bbci.co.uk/japanese/rss.xml"),
                    (104, "朝日新聞", "https://www.asahi.com/rss/asahi/newsheadlines.rdf")],
        "sections": [(108, "スポーツ", [("朝日スポーツ", "https://www.asahi.com/rss/asahi/sports.rdf"),
                                          ("NHKスポーツ", "https://www.nhk.or.jp/rss/news/cat6.xml")]),
                     (109, "経済", [("NHK経済", "https://www.nhk.or.jp/rss/news/cat4.xml")]),
                     (110, "テクノロジー", [("朝日科学", "https://www.asahi.com/rss/asahi/science.rdf"),
                                              ("NHK科学・文化", "https://www.nhk.or.jp/rss/news/cat2.xml")]),
                     (111, "文化", [("朝日文化", "https://www.asahi.com/rss/asahi/culture.rdf"),
                                     ("NHK科学・文化", "https://www.nhk.or.jp/rss/news/cat2.xml")])],
        "voices": {"female": "ja-JP-NanamiNeural", "male": "ja-JP-KeitaNeural"},
        "welcome": ("Eagle TVニュースへようこそ。今日の世界各地の見出しです。",
                    "このあとはスポーツ、最新結果をお伝えします。"),
    },
    # Build 220 (Ed, 2026-12-26): Hindi, 15th language.
    # Feeds: आज तक curl 200 and parsed real items locally;
    # BBC हिन्दी + DW हिन्दी exact URLs follow the BBC World
    # Service / DW rdf patterns (aggregator-indexed; hosts
    # blocked by local egress proxy). Section feeds are
    # category-pattern guesses; builder drops dead sections.
    # Voices verified in Microsoft live edge list 2026-12-26.
    "hi": {
        "world": "विश्व समाचार",
        "sources": [(102, "BBC हिन्दी", "https://feeds.bbci.co.uk/hindi/rss.xml"),
                    (103, "DW हिन्दी", "https://rss.dw.com/rdf/rss-hin-all"),
                    (104, "आज तक", "https://www.aajtak.in/rss")],
        "sections": [(108, "खेल", [("BBC हिन्दी खेल", "https://feeds.bbci.co.uk/hindi/sport/rss.xml"),
                                     ("DW हिन्दी खेल", "https://rss.dw.com/rdf/rss-hin-sports")]),
                     (109, "व्यवसाय", [("BBC हिन्दी व्यवसाय", "https://feeds.bbci.co.uk/hindi/business/rss.xml"),
                                         ("DW हिन्दी अर्थ", "https://rss.dw.com/rdf/rss-hin-eco")]),
                     (110, "तकनीक", [("BBC हिन्दी तकनीक", "https://feeds.bbci.co.uk/hindi/science/rss.xml"),
                                       ("DW हिन्दी विज्ञान", "https://rss.dw.com/rdf/rss-hin-sci")]),
                     (111, "संस्कृति", [("BBC हिन्दी संस्कृति", "https://feeds.bbci.co.uk/hindi/culture/rss.xml"),
                                         ("DW हिन्दी संस्कृति", "https://rss.dw.com/rdf/rss-hin-cul")])],
        "voices": {"female": "hi-IN-SwaraNeural", "male": "hi-IN-MadhurNeural"},
        "welcome": ("Eagle TV समाचार में आपका स्वागत है। ये हैं आज दुनिया भर की सुर्खियाँ।",
                    "और बाद में खेल, ताज़ा परिणामों के साथ।"),
    },
    # Build 221 (Ed, 2026-12-26): Portuguese, 16th language.
    # Feeds: RTP Notícias exact URL index-verified (Inoreader
    # 48h 100%, 1063 posts/week; economia section likewise);
    # DW Português + Euronews português follow DW rdf /
    # Euronews patterns (hosts blocked by local egress
    # proxy). Section feeds RTP category pattern.
    # Voices verified in Microsoft live edge list 2026-12-26.
    "pt": {
        "world": "Notícias do mundo",
        "sources": [(102, "RTP Notícias", "https://www.rtp.pt/noticias/rss"),
                    (103, "DW Português", "https://rss.dw.com/rdf/rss-por-all"),
                    (104, "Euronews português", "https://pt.euronews.com/rss")],
        "sections": [(108, "Desporto", [("RTP Desporto", "https://www.rtp.pt/noticias/rss/desporto")]),
                     (109, "Economia", [("RTP Economia", "https://www.rtp.pt/noticias/rss/economia")]),
                     (110, "Tecnologia", [("RTP Tecnologia", "https://www.rtp.pt/noticias/rss/tecnologia")]),
                     (111, "Cultura", [("RTP Cultura", "https://www.rtp.pt/noticias/rss/cultura")])],
        "voices": {"female": "pt-PT-RaquelNeural", "male": "pt-PT-DuarteNeural"},
        "welcome": ("Bem-vindo às notícias Eagle TV. Eis as manchetes de hoje de todo o mundo.",
                    "E mais tarde, desporto, com os resultados mais recentes."),
    },
    # Build 222 (Ed, 2026-12-26): Polish, 17th language.
    # Feeds: TVN24 najnowsze.xml exact URL index-verified
    # (Inoreader 48h 100%, 885 posts/week); Polsat News feed
    # fetched by checkrss Nov 2026, /rss/wszystkie.xml path is
    # the site pattern; DW Polski follows DW rdf pattern
    # (hosts blocked by local egress proxy). Section feeds
    # TVN24 category pattern.
    # Voices verified in Microsoft live edge list 2026-12-26.
    "pl": {
        "world": "Wiadomości ze świata",
        "sources": [(102, "TVN24", "https://www.tvn24.pl/najnowsze.xml"),
                    (103, "Polsat News", "https://www.polsatnews.pl/rss/wszystkie.xml"),
                    (104, "DW Polski", "https://rss.dw.com/rdf/rss-pol-all")],
        "sections": [(108, "Sport", [("TVN24 Sport", "https://www.tvn24.pl/sport.xml")]),
                     (109, "Biznes", [("TVN24 Biznes", "https://www.tvn24.pl/biznes.xml")]),
                     (110, "Technologia", [("TVN24 Technologia", "https://www.tvn24.pl/technologie.xml")]),
                     (111, "Kultura", [("TVN24 Kultura", "https://www.tvn24.pl/kultura.xml")])],
        "voices": {"female": "pl-PL-ZofiaNeural", "male": "pl-PL-MarekNeural"},
        "welcome": ("Witamy w wiadomościach Eagle TV. Oto dzisiejsze nagłówki z całego świata.",
                    "A później sport, z najnowszymi wynikami."),
    },
    # Build 223 (Ed, 2026-12-26): Urdu, 18th language (RTL).
    # Feeds: BBC اردو + DW اردو exact URLs follow BBC World
    # Service / DW rdf patterns (aggregator-indexed; hosts
    # blocked by local egress proxy); جیو اردو RSS answered
    # 200 locally but its XML is malformed for the strict
    # parser, so BBC/DW carry the shard if Geo fails.
    # Section feeds are category-pattern guesses.
    # Voices verified in Microsoft live edge list 2026-12-26.
    "ur": {
        "world": "عالمی خبریں",
        "sources": [(102, "BBC اردو", "https://feeds.bbci.co.uk/urdu/rss.xml"),
                    (103, "DW اردو", "https://rss.dw.com/rdf/rss-urd-all"),
                    (104, "جیو اردو", "https://urdu.geo.tv/rss")],
        "sections": [(108, "کھیل", [("BBC اردو کھیل", "https://feeds.bbci.co.uk/urdu/sport/rss.xml"),
                                      ("DW اردو کھیل", "https://rss.dw.com/rdf/rss-urd-sports")]),
                     (109, "کاروبار", [("BBC اردو کاروبار", "https://feeds.bbci.co.uk/urdu/business/rss.xml"),
                                         ("DW اردو معیشت", "https://rss.dw.com/rdf/rss-urd-eco")]),
                     (110, "ٹیکنالوجی", [("BBC اردو ٹیکنالوجی", "https://feeds.bbci.co.uk/urdu/science/rss.xml"),
                                           ("DW اردو سائنس", "https://rss.dw.com/rdf/rss-urd-sci")]),
                     (111, "ثقافت", [("BBC اردو ثقافت", "https://feeds.bbci.co.uk/urdu/culture/rss.xml"),
                                      ("DW اردو ثقافت", "https://rss.dw.com/rdf/rss-urd-cul")])],
        "voices": {"female": "ur-PK-UzmaNeural", "male": "ur-PK-AsadNeural"},
        "welcome": ("Eagle TV خبروں میں خوش آمدید۔ یہ آج دنیا بھر کی سرخیاں ہیں۔",
                    "اور بعد میں کھیل، تازہ نتائج کے ساتھ۔"),
    },
    # Build 228 (Ed, 2026-12-26): Serbian, 19th language.
    # Feeds curl-verified 2026-12-26: Blic Vesti, Danas and
    # B92 Info RSS all 200 and parsed; Nova.rs section feeds
    # (sport/biznis/kultura) 200; Benchmark RSS 200 for tech.
    # Voices sr-RS-SophieNeural / sr-RS-NicholasNeural in
    # Microsoft edge voice list.
    "sr": {
        "world": "Vesti iz sveta",
        "sources": [(102, "Blic", "https://www.blic.rs/rss/Vesti"),
                    (103, "Danas", "https://www.danas.rs/feed/"),
                    (104, "B92", "https://www.b92.net/info/rss/vesti.xml")],
        "sections": [(108, "Sport", [("Nova Sport", "https://nova.rs/sport/feed/")]),
                     (109, "Biznis", [("Nova Biznis", "https://nova.rs/vesti/biznis/feed/")]),
                     (110, "Tehnologija", [("Benchmark", "https://www.benchmark.rs/rss")]),
                     (111, "Kultura", [("Nova Kultura", "https://nova.rs/kultura/feed/")])],
        "voices": {"female": "sr-RS-SophieNeural", "male": "sr-RS-NicholasNeural"},
        "welcome": ("Dobrodošli u vesti Eagle TV. Evo današnjih naslova iz celog sveta.",
                    "A kasnije sport, sa najnovijim rezultatima."),
    },
}
NEWS_LANG_MAX_BYTES = 90_000

def update_news_lang(base_dir, lang, news_fetcher=fetch_news_bytes, now=None):
    """Write shards/news-<lang>.json. Never raises; keeps previous."""
    spec = NEWS_LANGS[lang]
    out = Path(base_dir) / "shards" / f"news-{lang}.json"
    previous = {}
    if out.exists():
        try:
            previous = (json.loads(out.read_text(encoding="utf-8")).get("pages") or {})
        except Exception:
            previous = {}
    def load_source(src):
        page, name, url = src
        return page, name, parse_news_feed(news_fetcher(url), name, limit=6)
    def load_section(sec):
        page, title, sources = sec
        items, seen = [], set()
        for name, url in sources:
            try:
                for item in parse_news_feed(news_fetcher(url), name, limit=6):
                    key = item["title"].lower().strip()
                    if key and key not in seen:
                        seen.add(key); items.append(item)
            except Exception as exc:
                print(f"News {lang} {name}: failed ({exc})")
        items.sort(key=lambda i: i.get("time") or "", reverse=True)
        return page, title, items[:6]
    pages, ok = {}, 0
    with ThreadPoolExecutor(max_workers=7) as pool:
        futs = [pool.submit(load_source, src) for src in spec["sources"]]
        sec_futs = [pool.submit(load_section, sec) for sec in spec["sections"]]
        for fut, src in zip(futs, spec["sources"]):
            try:
                page, name, items = fut.result()
                if items:
                    pages[str(page)] = {"title": name, "items": items}; ok += 1
                else:
                    print(f"News {lang} {name}: no items")
            except Exception as exc:
                print(f"News {lang} {src[1]}: failed ({exc})")
        sections = {}
        for fut in sec_futs:
            try:
                page, title, items = fut.result()
                if items:
                    sections[str(page)] = {"title": title, "items": items}
            except Exception as exc:
                print(f"News {lang} section: failed ({exc})")
    for page, _title, _srcs in spec["sections"]:
        if str(page) not in sections and previous.get(str(page), {}).get("items"):
            sections[str(page)] = previous[str(page)]
    total = sum(len(v["items"]) for v in pages.values())
    if ok < 2 or total < 10:
        print(f"News {lang}: only {ok} sources/{total} items — keeping previous shard")
        return {"lang": lang, "ok": ok, "total": total, "kept_previous": True}
    mixed = [item for v in pages.values() for item in v["items"]]
    mixed.sort(key=lambda i: i.get("time") or "", reverse=True)
    pages["101"] = {"title": spec["world"], "items": mixed[:10]}
    pages.update(sections)
    flagged = flag_gentle_pages(pages, lang)
    print(f"News {lang} gentle filter: {flagged} flagged")
    payload = {"updated": (now or datetime.now(timezone.utc)).astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
               "lang": lang, "pages": dict(sorted(pages.items()))}
    rendered = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if len(rendered.encode()) > NEWS_LANG_MAX_BYTES:
        print(f"News {lang}: shard too large — keeping previous")
        return {"lang": lang, "ok": ok, "total": total, "kept_previous": True}
    out.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(out, rendered)
    section_total = sum(len(v["items"]) for v in sections.values())
    print(f"News {lang}: {ok} sources, {total} headlines + {section_total} section "
          f"headlines ({', '.join(sorted(sections))}), {len(rendered.encode())} bytes "
          f"-> shards/news-{lang}.json")
    return {"lang": lang, "ok": ok, "total": total, "kept_previous": False,
            "sections": sorted(sections)}

def update_all_news(base_dir, news_fetcher=fetch_news_bytes, now=None):
    """English shard + one native shard per UI language."""
    result = update_news(base_dir, news_fetcher, now)
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = {pool.submit(update_news_lang, base_dir, lang, news_fetcher, now): lang
                for lang in NEWS_LANGS}
        for fut, lang in futs.items():
            try:
                fut.result()
            except Exception as exc:
                print(f"News {lang}: failed ({exc}) — previous shard kept")
    return result

# 🎙️ Listen presenters: device speechSynthesis sounded robotic on
# Ed's iPhone, so the daily build pre-renders each headline as a
# neural MP3 (edge-tts, free, no key): Sonia reads the main
# headlines, Ryan reads Sport/Technology — the same two-presenter
# split as the player. Files live in shards/audio/, named by a hash
# of voice+text so unchanged headlines are reused, and each news
# item gains an "audio" path. The player plays the MP3 first and
# only falls back to the device voice when no MP3 exists. Failure
# here never breaks the playlist or the news shard.
NEWS_VOICES = {"female": "en-GB-SoniaNeural", "male": "en-GB-RyanNeural"}
# Auditioned in Actions 23 Dec: Sonia/Libby/Maisie and Ryan/Thomas
# render near-identical en-GB audio, so Sonia + Ryan stay as the
# newsreader pair; the win is warmer, lower, slower delivery.
# Gentler delivery than the first render: a touch slower, slightly
# lower pitch and softer volume reads less robotic and leaves room
# for the standby music underneath (Ed's mix note, 23 Dec).
NEWS_VOICE_STYLE = {
    "female": {"rate": "-10%", "pitch": "-8Hz", "volume": "-8%"},
    "male": {"rate": "-9%", "pitch": "-5Hz", "volume": "-8%"},
    "female-low": {"rate": "-12%", "pitch": "-10Hz", "volume": "-8%"},
    "male-low": {"rate": "-10%", "pitch": "-6Hz", "volume": "-8%"},
}
AUDIO_STYLE_VERSION = "v4-speech-prep"
VOICE_TEST_LINE = ("Good evening, and welcome to Eagle TV News. "
                   "Here are today's headlines, from around the world... "
                   "And later, the sport, with all the latest results.")
VOICE_TEST_CANDIDATES = {
    "sonia": ("en-GB-SoniaNeural", "female"),
    "libby": ("en-GB-LibbyNeural", "female"),
    "maisie": ("en-GB-MaisieNeural", "female"),
    "ryan": ("en-GB-RyanNeural", "male"),
    "thomas": ("en-GB-ThomasNeural", "male"),
    "aria": ("en-US-AriaNeural", "female"),
    "jenny": ("en-US-JennyNeural", "female"),
    "guy": ("en-US-GuyNeural", "male"),
    "christopher": ("en-US-ChristopherNeural", "male"),
    "natasha": ("en-AU-NatashaNeural", "female"),
    "william": ("en-AU-WilliamNeural", "male"),
    "sonia-low": ("en-GB-SoniaNeural", "female-low"),
    "ryan-low": ("en-GB-RyanNeural", "male-low"),
}

def _presenter_for(page):
    return "male" if str(page) in ("108", "110") else "female"

_SPEECH_WORDS = {"en": ("and", "percent"), "sq": ("dhe", "për qind"),
                 "it": ("e", "per cento"), "de": ("und", "Prozent"),
                 "fr": ("et", "pour cent"), "es": ("y", "por ciento"),
                 "tr": ("ve", "yüzde"), "ar": ("و", "بالمئة"),
                 "ru": ("и", "процентов"),
                 "ro": ("și", "la sută"),
                 "uk": ("і", "відсотків"),
                 "be": ("і", "працэнтаў"),
                 "zh": ("和", "百分之"),
                 "ja": ("と", "パーセント"),
                 "hi": ("और", "प्रतिशत"),
                 "pt": ("e", "por cento"),
                 "pl": ("i", "procent"),
                 "ur": ("اور", "فیصد"),
                 "sr": ("i", "odsto")}

# Spoken currency / decimal words per UI language (plural, singular).
_SPEECH_CURRENCY = {
    "en": {"£": ("pounds", "pound"), "€": ("euros", "euro"), "$": ("dollars", "dollar")},
    "sq": {"£": ("paund", "paund"), "€": ("euro", "euro"), "$": ("dollarë", "dollar")},
    "it": {"£": ("sterline", "sterlina"), "€": ("euro", "euro"), "$": ("dollari", "dollaro")},
    "de": {"£": ("Pfund", "Pfund"), "€": ("Euro", "Euro"), "$": ("Dollar", "Dollar")},
    "fr": {"£": ("livres", "livre"), "€": ("euros", "euro"), "$": ("dollars", "dollar")},
    "es": {"£": ("libras", "libra"), "€": ("euros", "euro"), "$": ("dólares", "dólar")},
    "tr": {"£": ("sterlin", "sterlin"), "€": ("euro", "euro"), "$": ("dolar", "dolar")},
    "ar": {"£": ("جنيهات", "جنيه"), "€": ("يورو", "يورو"), "$": ("دولارات", "دولار")},
    "ru": {"£": ("фунтов", "фунт"), "€": ("евро", "евро"), "$": ("долларов", "доллар")},
    "ro": {"£": ("lire sterline", "liră sterlină"), "€": ("euro", "euro"), "$": ("dolari", "dolar")},
    "uk": {"£": ("фунтів", "фунт"), "€": ("євро", "євро"), "$": ("доларів", "долар")},
    "be": {"£": ("фунтаў", "фунт"), "€": ("еўра", "еўра"), "$": ("долараў", "долар")},
    "zh": {"£": ("英镑", "英镑"), "€": ("欧元", "欧元"), "$": ("美元", "美元")},
    "ja": {"£": ("ポンド", "ポンド"), "€": ("ユーロ", "ユーロ"), "$": ("ドル", "ドル")},
    "hi": {"£": ("पाउंड", "पाउंड"), "€": ("यूरो", "यूरो"), "$": ("डॉलर", "डॉलर")},
    "pt": {"£": ("libras", "libra"), "€": ("euros", "euro"), "$": ("dólares", "dólar")},
    "pl": {"£": ("funtów", "funt"), "€": ("euro", "euro"), "$": ("dolarów", "dolar")},
    "ur": {"£": ("پاؤنڈ", "پاؤنڈ"), "€": ("یورو", "یورو"), "$": ("ڈالر", "ڈالر")},
    "sr": {"£": ("funti", "funta"), "€": ("evra", "evro"), "$": ("dolara", "dolar")},
}
_SPEECH_DECIMAL = {"en": "point", "sq": "pikë", "it": "virgola", "de": "Komma",
                   "fr": "virgule", "es": "coma", "tr": "virgül", "ar": "فاصلة", "ru": "запятая",
                   "ro": "virgulă", "uk": "кома", "be": "коска", "zh": "点", "ja": "点", "hi": "दशमलव", "pt": "vírgula", "pl": "przecinek", "ur": "اعشاریہ", "sr": "zarez"}
_SPEECH_SCALE = {  # £1.5m / €2bn style suffixes
    "en": {"k": "thousand", "m": "million", "bn": "billion"},
    "sq": {"k": "mijë", "m": "milionë", "bn": "miliardë"},
    "it": {"k": "mila", "m": "milioni", "bn": "miliardi"},
    "de": {"k": "Tausend", "m": "Millionen", "bn": "Milliarden"},
    "fr": {"k": "mille", "m": "millions", "bn": "milliards"},
    "es": {"k": "mil", "m": "millones", "bn": "mil millones"},
    "tr": {"k": "bin", "m": "milyon", "bn": "milyar"},
    "ar": {"k": "ألف", "m": "مليون", "bn": "مليار"},
    "ru": {"k": "тысяч", "m": "миллионов", "bn": "миллиардов"},
    "ro": {"k": "mii", "m": "milioane", "bn": "miliarde"},
    "uk": {"k": "тисяч", "m": "мільйонів", "bn": "мільярдів"},
    "be": {"k": "тысяч", "m": "мільёнаў", "bn": "мільярдаў"},
    "zh": {"k": "千", "m": "百万", "bn": "十亿"},
    "ja": {"k": "千", "m": "百万", "bn": "十億"},
    "hi": {"k": "हज़ार", "m": "मिलियन", "bn": "अरब"},
    "pt": {"k": "mil", "m": "milhões", "bn": "mil milhões"},
    "pl": {"k": "tysięcy", "m": "milionów", "bn": "miliardów"},
    "ur": {"k": "ہزار", "m": "ملین", "bn": "ارب"},
    "sr": {"k": "hiljada", "m": "miliona", "bn": "milijardi"},
}

def _expand_abbreviations(text, lang):
    """Expand only abbreviations whose meaning is safe in context."""
    if lang == "en":
        # St = Saint only before a capitalised name (St Albans, St. Paul);
        # Street only after a capitalised word at a clause end (Downing St.).
        text = re.sub(r"\bSt\.?\s+(?=[A-Z][a-z])", "Saint ", text)
        text = re.sub(r"(?<=\w{2})\s+St\.(?=\s*(?:[,.;:!?]|$))", " Street", text)
        text = re.sub(r"\bDr\.?\s+(?=[A-Z])", "Doctor ", text)
        text = re.sub(r"\bProf\.?\s+(?=[A-Z])", "Professor ", text)
        text = re.sub(r"\bMr\.?\s+(?=[A-Z])", "Mister ", text)
        text = re.sub(r"\bMrs\.?\s+(?=[A-Z])", "Missus ", text)
        text = re.sub(r"\bMs\.?\s+(?=[A-Z])", "Miz ", text)
        text = re.sub(r"(?<=\w{2})\s+Jr\.?(?=\s*(?:[,.;:!?]|$))", " Junior", text)
        text = re.sub(r"(?<=\w{2})\s+Sr\.?(?=\s*(?:[,.;:!?]|$))", " Senior", text)
        text = re.sub(r"\bNo\.\s*(?=\d)", "number ", text)
        text = re.sub(r"\bapprox\.\s*", "approximately ", text, flags=re.I)
        text = re.sub(r"\be\.g\.\s*", "for example, ", text, flags=re.I)
        text = re.sub(r"\bi\.e\.\s*", "that is, ", text, flags=re.I)
        text = re.sub(r"\betc\.", "et cetera", text, flags=re.I)
        text = re.sub(r"\bvs\.?\s+", "versus ", text, flags=re.I)
        text = re.sub(r"\bdept\.\s*", "department ", text, flags=re.I)
        text = re.sub(r"\bgovt\.?\b", "government", text, flags=re.I)
    elif lang == "sq":
        text = re.sub(r"\bDr\.?\s+(?=[A-ZËÇ])", "Doktor ", text)
        text = re.sub(r"\bp\.sh\.\s*", "për shembull, ", text, flags=re.I)
        text = re.sub(r"\betj\.", "e të tjera", text, flags=re.I)
    elif lang == "it":
        text = re.sub(r"\bDott\.\s+(?=[A-Z])", "Dottore ", text)
        text = re.sub(r"\bSig\.ra\s+(?=[A-Z])", "Signora ", text)
        text = re.sub(r"\bSig\.\s+(?=[A-Z])", "Signor ", text)
        text = re.sub(r"\bca\.\s*(?=\d)", "circa ", text, flags=re.I)
        text = re.sub(r"\becc\.", "eccetera", text, flags=re.I)
    elif lang == "de":
        text = re.sub(r"\bDr\.\s+(?=[A-ZÄÖÜ])", "Doktor ", text)
        text = re.sub(r"\bca\.\s*(?=\d)", "circa ", text, flags=re.I)
        text = re.sub(r"\bbzw\.\s*", "beziehungsweise ", text, flags=re.I)
        text = re.sub(r"\bz\.B\.\s*", "zum Beispiel, ", text)
    elif lang == "fr":
        text = re.sub(r"\bDr\.?\s+(?=[A-ZÀ-Þ])", "Docteur ", text)
        text = re.sub(r"\bMme\.?\s+(?=[A-ZÀ-Þ])", "Madame ", text)
        text = re.sub(r"\bM\.\s+(?=[A-ZÀ-Þ])", "Monsieur ", text)
        text = re.sub(r"\benv\.\s*(?=\d)", "environ ", text, flags=re.I)
    elif lang == "es":
        text = re.sub(r"\bDr\.?\s+(?=[A-ZÁÉÍÓÚÑ])", "Doctor ", text)
        text = re.sub(r"\bDra\.?\s+(?=[A-ZÁÉÍÓÚÑ])", "Doctora ", text)
        text = re.sub(r"\bSra\.?\s+(?=[A-ZÁÉÍÓÚÑ])", "Señora ", text)
        text = re.sub(r"\bSr\.?\s+(?=[A-ZÁÉÍÓÚÑ])", "Señor ", text)
        text = re.sub(r"\baprox\.\s*", "aproximadamente ", text, flags=re.I)
    elif lang == "tr":
        text = re.sub(r"\bDr\.?\s+(?=[A-ZÇĞİÖŞÜ])", "Doktor ", text)
        text = re.sub(r"\bSn\.\s+(?=[A-ZÇĞİÖŞÜ])", "Sayın ", text)
        text = re.sub(r"\bvb\.", "ve benzeri", text, flags=re.I)
    elif lang == "ar":
        # د. = Doctor before a name; م.م / هـ style dates left to voice.
        text = re.sub(r"(?<!\w)د\.\s*(?=[\u0600-\u06FF])", "الدكتور ", text)
        text = re.sub(r"(?<!\w)أ\.\s*(?=[\u0600-\u06FF])", "الأستاذ ", text)
    elif lang == "ru":
        text = re.sub(r"(?<!\w)г\.\s*(?=[А-ЯЁ])", "город ", text)
        text = re.sub(r"(?<!\w)ул\.\s*(?=[А-ЯЁ])", "улица ", text)
        text = re.sub(r"(?<!\w)проф\.\s*(?=[А-ЯЁ])", "профессор ", text, flags=re.I)
        text = re.sub(r"(?<!\w)д-р\s+(?=[А-ЯЁ])", "доктор ", text, flags=re.I)
        text = re.sub(r"(?<!\w)т\.\s*е\.\s*", "то есть, ", text, flags=re.I)
        text = re.sub(r"(?<!\w)т\.\s*д\.", "и так далее", text, flags=re.I)
        text = re.sub(r"(?<!\w)млн\b", "миллионов", text, flags=re.I)
        text = re.sub(r"(?<!\w)млрд\b", "миллиардов", text, flags=re.I)
        text = re.sub(r"(?<!\w)тыс\.", "тысяч", text, flags=re.I)
        text = re.sub(r"(?<!\w)руб\.", "рублей", text, flags=re.I)
    elif lang == "ro":
        text = re.sub(r"\bDr\.?\s+(?=[A-ZĂÂÎȘȚ])", "Doctor ", text, flags=re.I)
        text = re.sub(r"\bProf\.?\s+(?=[A-ZĂÂÎȘȚ])", "Profesor ", text, flags=re.I)
        text = re.sub(r"\bDl\.?\s+(?=[A-ZĂÂÎȘȚ])", "Domnul ", text, flags=re.I)
        text = re.sub(r"\bDna\.?\s+(?=[A-ZĂÂÎȘȚ])", "Doamna ", text, flags=re.I)
        text = re.sub(r"\bnr\.\s*(?=\d)", "numărul ", text, flags=re.I)
        text = re.sub(r"\bstr\.\s+(?=[A-ZĂÂÎȘȚ])", "strada ", text, flags=re.I)
        text = re.sub(r"\bjud\.\s+(?=[A-ZĂÂÎȘȚ])", "județul ", text, flags=re.I)
        text = re.sub(r"\baprox\.\s*", "aproximativ ", text, flags=re.I)
        text = re.sub(r"\bex\.\s*", "de exemplu, ", text, flags=re.I)
        text = re.sub(r"\betc\.", "și așa mai departe", text, flags=re.I)
        text = re.sub(r"(?<!\w)mil\.", "milioane", text, flags=re.I)
        text = re.sub(r"(?<!\w)mld\.", "miliarde", text, flags=re.I)
    elif lang == "uk":
        text = re.sub(r"(?<!\w)м\.\s*(?=[А-ЯІЇЄҐ])", "місто ", text)
        text = re.sub(r"(?<!\w)вул\.\s*(?=[А-ЯІЇЄҐ])", "вулиця ", text, flags=re.I)
        text = re.sub(r"(?<!\w)проф\.\s*(?=[А-ЯІЇЄҐ])", "професор ", text, flags=re.I)
        text = re.sub(r"(?<!\w)д-р\s+(?=[А-ЯІЇЄҐ])", "доктор ", text, flags=re.I)
        text = re.sub(r"(?<!\w)т\.\s*д\.", "і так далі", text, flags=re.I)
        text = re.sub(r"(?<!\w)млн\b", "мільйонів", text, flags=re.I)
        text = re.sub(r"(?<!\w)млрд\b", "мільярдів", text, flags=re.I)
        text = re.sub(r"(?<!\w)тис\.", "тисяч", text, flags=re.I)
        text = re.sub(r"(?<!\w)грн\b", "гривень", text, flags=re.I)
    elif lang == "be":
        text = re.sub(r"(?<!\w)г\.\s*д\.", "і гэтак далей", text, flags=re.I)
        text = re.sub(r"(?<!\w)г\.\s*(?=[А-ЯІЎ])", "горад ", text)
        text = re.sub(r"(?<!\w)вул\.\s*(?=[А-ЯІЎ])", "вуліца ", text, flags=re.I)
        text = re.sub(r"(?<!\w)праф\.\s*(?=[А-ЯІЎ])", "прафесар ", text, flags=re.I)
        text = re.sub(r"(?<!\w)д-р\s+(?=[А-ЯІЎ])", "доктар ", text, flags=re.I)
        text = re.sub(r"(?<!\w)млн\b", "мільёнаў", text, flags=re.I)
        text = re.sub(r"(?<!\w)млрд\b", "мільярдаў", text, flags=re.I)
        text = re.sub(r"(?<!\w)тыс\.", "тысяч", text, flags=re.I)
        text = re.sub(r"(?<!\w)руб\.", "рублёў", text, flags=re.I)
    elif lang == "zh":
        text = re.sub(r"(?<!\w)etc\.", "等等", text, flags=re.I)
        text = re.sub(r"(?<!\w)GDP(?![A-Za-z])", "国内生产总值", text)
        text = re.sub(r"(?<!\w)AI(?![A-Za-z])", "人工智能", text)
    elif lang == "ja":
        text = text.replace("％", "%")
        text = re.sub(r"(?<!\w)etc\.", "など", text, flags=re.I)
        text = re.sub(r"(?<!\w)GDP(?![A-Za-z])", "国内総生産", text)
        text = re.sub(r"(?<!\w)AI(?![A-Za-z])", "人工知能", text)
    elif lang == "hi":
        text = re.sub(r"(?<!\w)etc\.", "आदि", text, flags=re.I)
        text = re.sub(r"(?<!\w)GDP(?![A-Za-z])", "सकल घरेलू उत्पाद", text)
        text = re.sub(r"(?<!\w)AI(?![A-Za-z])", "कृत्रिम बुद्धिमत्ता", text)
        text = re.sub(r"(?<!\w)रु\.", "रुपये", text)
        text = re.sub(r"(?<!\w)डॉ\.", "डॉक्टर", text)
        text = re.sub(r"(?<!\w)प्रो\.", "प्रोफ़ेसर", text)
    elif lang == "pt":
        text = re.sub(r"(?<!\w)Dr\.(?=\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", "doutor", text)
        text = re.sub(r"(?<!\w)Dra\.(?=\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", "doutora", text)
        text = re.sub(r"(?<!\w)Prof\.(?=\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", "professor", text)
        text = re.sub(r"(?<!\w)Sr\.(?=\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", "senhor", text)
        text = re.sub(r"(?<!\w)Sra\.(?=\s*[A-ZÁÉÍÓÚÂÊÔÃÕÇ])", "senhora", text)
        text = re.sub(r"(?<!\w)n\.º", "número", text, flags=re.I)
        text = re.sub(r"(?<!\w)aprox\.", "aproximadamente", text, flags=re.I)
        text = re.sub(r"(?<!\w)etc\.", "etcétera", text, flags=re.I)
    elif lang == "pl":
        text = re.sub(r"(?<!\w)dr\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ])", "doktor ", text, flags=re.I)
        text = re.sub(r"(?<!\w)prof\.(?=\s*[A-ZĄĆĘŁŃÓŚŹŻ])", "profesor", text, flags=re.I)
        text = re.sub(r"(?<!\w)ul\.(?=\s*[A-ZĄĆĘŁŃÓŚŹŻ])", "ulica", text, flags=re.I)
        text = re.sub(r"(?<!\w)nr\b", "numer", text, flags=re.I)
        text = re.sub(r"(?<!\w)ok\.", "około", text, flags=re.I)
        text = re.sub(r"(?<!\w)mln\b", "milionów", text, flags=re.I)
        text = re.sub(r"(?<!\w)mld\b", "miliardów", text, flags=re.I)
        text = re.sub(r"(?<!\w)tys\.", "tysięcy", text, flags=re.I)
        text = re.sub(r"(?<!\w)zł\b", "złotych", text, flags=re.I)
        text = re.sub(r"(?<!\w)itd\.", "i tak dalej", text, flags=re.I)
    elif lang == "ur":
        text = re.sub(r"(?<!\w)etc\.", "وغیرہ", text, flags=re.I)
        text = re.sub(r"(?<!\w)GDP(?![A-Za-z])", "مجموعی ملکی پیداوار", text)
        text = re.sub(r"(?<!\w)AI(?![A-Za-z])", "مصنوعی ذہانت", text)
    elif lang == "sr":
        text = re.sub(r"(?<!\w)dr\.?\s+(?=[A-ZČĆŽŠĐ])", "doktor ", text, flags=re.I)
        text = re.sub(r"(?<!\w)prof\.(?=\s*[A-ZČĆŽŠĐ])", "profesor", text, flags=re.I)
        text = re.sub(r"(?<!\w)g\.(?=\s*[A-ZČĆŽŠĐ])", "gospodin", text, flags=re.I)
        text = re.sub(r"(?<!\w)gđa\.(?=\s*[A-ZČĆŽŠĐ])", "gospođa", text, flags=re.I)
        text = re.sub(r"(?<!\w)ul\.(?=\s*[A-ZČĆŽŠĐ])", "ulica", text, flags=re.I)
        text = re.sub(r"(?<!\w)br\.(?=\s*\d)", "broj", text, flags=re.I)
        text = re.sub(r"(?<!\w)itd\.", "i tako dalje", text, flags=re.I)
        text = re.sub(r"(?<!\w)npr\.", "na primer,", text, flags=re.I)
        text = re.sub(r"(?<!\w)mil\.", "miliona", text, flags=re.I)
        text = re.sub(r"(?<!\w)mlrd\.", "milijardi", text, flags=re.I)
        text = re.sub(r"(?<!\w)din\b", "dinara", text, flags=re.I)
    return text

def _clean_speech(text, lang="en"):
    """Make headline text sound spoken, not read off a page."""
    and_word, percent_word = _SPEECH_WORDS.get(lang, _SPEECH_WORDS["en"])
    currency = _SPEECH_CURRENCY.get(lang, _SPEECH_CURRENCY["en"])
    scale = _SPEECH_SCALE.get(lang, _SPEECH_SCALE["en"])
    text = html_lib.unescape(str(text))
    text = re.sub(r"https?://\S+|www\.\S+", "", text)
    text = _expand_abbreviations(text, lang)
    # Currency before/after the amount, with optional k/m/bn scale.
    def _money(m):
        sym, num, suf = m.group(1), m.group(2), (m.group(3) or "").lower()
        plural, singular = currency[sym]
        word = singular if num in ("1", "1.0", "1,0") and not suf else plural
        num = num.replace(".", "\ue000")
        return num + (" " + scale[suf] if suf else "") + " " + word
    text = re.sub(r"([£€$])\s*(\d[\d.,]*\d|\d)(?:\s*(bn|m|k)(?![a-z]))?", _money, text, flags=re.I)
    def _money_after(m):
        num, sym = m.group(1), m.group(2)
        plural, singular = currency[sym]
        return num.replace(".", "\ue000") + " " + (singular if num in ("1", "1.0", "1,0") else plural)
    text = re.sub(r"(\d[\d.,]*\d|\d)\s*([£€$])", _money_after, text)
    text = text.replace("&", " " + and_word + " ").replace("|", ", ")
    if lang == "zh":  # Chinese speaks percent first: 百分之五
        text = re.sub(r"(\d+(?:[.,]\d+)?)\s*%", percent_word + r"\1", text)
    else:
        text = re.sub(r"(\d+(?:[.,]\d+)?)\s*%", r"\1 " + percent_word, text)
    if lang in ("tr", "ar"):  # Turkish/Arabic write %5 / ٪٥, spoken percent-first in text order
        text = text.replace("٪", "%")
        text = re.sub(r"%(\d+(?:[.,]\d+)?)", r"\1 " + percent_word, text)
    if lang == "ar":
        text = text.replace("٫", ".")  # Arabic decimal separator -> spoken فاصلة below
    # Decimals spoken naturally; grouped thousands (1,250) are left for
    # the voice, which reads them correctly. Dates/versions (a.b.c) stay.
    dec = _SPEECH_DECIMAL.get(lang, "point")
    text = re.sub(r"(?<!\d)(?<!\d\.)(\d+)\.(\d+)(?!\.\d)(?!\d)",
                  lambda m: m.group(1) + " " + dec + " " + m.group(2), text)
    if lang != "en":  # comma decimals in most other UI languages
        text = re.sub(r"(?<!\d)(\d+),(\d{1,2})(?!\d)",
                      lambda m: m.group(1) + " " + dec + " " + m.group(2), text)
    text = text.replace("\ue000", ".")
    # Brackets/quotes become pauses, not spoken symbols; meaning kept.
    text = re.sub(r"\s*[\(\[\{]\s*", ", ", text)
    text = re.sub(r"\s*[\)\]\}]\s*", ", ", text)
    text = re.sub(r"[“”«»„]", "", text)
    text = re.sub(r"(?<=\s)'([^']{2,})'(?=[\s,.;:!?]|$)", r"\1", text)
    text = text.replace("…", "...").replace("—", ", ").replace("–", " - ")
    text = re.sub(r"\s*;\s*", ", ", text)
    text = re.sub(r"([!?.,])\1+", r"\1", text)  # !! ?? .. -> single
    text = re.sub(r"\s*,\s*(?:,\s*)+", ", ", text)
    text = re.sub(r"\s+([,.;:!?])", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip(" -–—,;")
    return text

def _add_breath(text, threshold=120):
    """Insert one ellipsis breath near the middle of a long clause."""
    if len(text) <= threshold or "..." in text:
        return text
    mid = len(text) // 2
    best = None
    for m in re.finditer(r",\s+|\s+-\s+", text):
        if 40 < m.start() < len(text) - 40:
            if best is None or abs(m.start() - mid) < abs(best.start() - mid):
                best = m
    if best is None:
        return text
    return text[:best.start()].rstrip(" ,-") + "... " + text[best.end():].lstrip()

def _speech_text(title, summary, source=None, lang="en"):
    """Mirror the player's spoken text: title and summary only.

    The source stays on screen / in Teletext but is NOT spoken
    (Ed, 2026-12-23: no "Source: ..." after every headline).
    Ellipses give the neural voice a natural breath between the
    headline and the summary instead of running them together.
    """
    parts = []
    if title:
        parts.append(_add_breath(_clean_speech(title, lang), 110).rstrip("."))
    if summary:
        sm = _add_breath(_clean_speech(summary, lang), 170)
        if len(sm) > 260:
            sm = re.sub(r"\s+\S*$", "", sm[:257]) + "…"
        parts.append(sm.rstrip("."))
    return "... ".join(parts) + "." if parts else ""


def render_news_audio(base_dir):
    """Pre-render neural MP3s for every headline in shards/news.json.

    Never raises. Items whose render fails simply get no "audio"
    field and the player falls back to the device voice for them.
    """
    import asyncio
    audio_dir = Path(base_dir) / "shards" / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    # English shard plus one native shard per UI language; jobs are
    # collected across ALL shards before pruning, so no language's
    # MP3s are deleted as "stale" by another language's render.
    shard_specs = [("en", Path(base_dir) / "shards" / "news.json", NEWS_VOICES)]
    for lang, spec in NEWS_LANGS.items():
        if not spec["voices"].get("female"):
            # No free neural voice exists for this language
            # (Belarusian, build 217): no presenter MP3s, the
            # player falls back to the device voice. Never fake
            # it with a neighbouring language's voice.
            print(f"News audio {lang}: no presenter voice — device voice fallback")
            continue
        shard_specs.append((lang, Path(base_dir) / "shards" / f"news-{lang}.json",
                            spec["voices"]))
    payloads = []  # (lang, shard path, payload)
    for lang, shard, _voices in shard_specs:
        if not shard.exists():
            continue
        try:
            payloads.append((lang, shard, json.loads(shard.read_text(encoding="utf-8"))))
        except Exception as exc:
            print(f"News audio {lang}: shard unreadable ({exc}) — skipping")
    if not payloads:
        print("News audio: no news shard — skipping")
        return {"rendered": 0, "reused": 0, "failed": 0}
    voices_by_lang = {lang: voices for lang, _p, voices in shard_specs}
    jobs = {}   # filename -> (voice, text, presenter)
    targets = []  # (item dict, filename)
    for lang, _shard, payload in payloads:
        voices = voices_by_lang[lang]
        for page, pg in (payload.get("pages") or {}).items():
            presenter = _presenter_for(page)
            voice = voices[presenter]
            entries = []
            for it in pg.get("items") or []:
                entries.append((it, _speech_text(it.get("title"), it.get("summary"), it.get("source"), lang)))
            for sign in pg.get("signs") or []:
                entries.append((sign, _speech_text(sign.get("sign"), sign.get("text"), "Daily horoscope", lang)))
            for item, text in entries:
                if not text:
                    item.pop("audio", None)
                    continue
                name = hashlib.sha1((AUDIO_STYLE_VERSION + "|" + voice + "|" + text).encode("utf-8")).hexdigest()[:16] + ".mp3"
                jobs.setdefault(name, (voice, text, presenter))
                targets.append((item, name))
    for slug, (voice, presenter) in VOICE_TEST_CANDIDATES.items():
        name = "voice-test-" + slug + ".mp3"
        jobs.setdefault(name, (voice, VOICE_TEST_LINE, presenter))
    # Per-language presenter samples so Ed can judge pronunciation:
    # shards/audio/voice-test-<lang>-female.mp3 / -male.mp3.
    for lang, spec in NEWS_LANGS.items():
        if not spec["voices"].get("female"):
            continue
        female_line, male_line = spec["welcome"]
        jobs.setdefault(f"voice-test-{lang}-female.mp3",
                        (spec["voices"]["female"], female_line, "female"))
        jobs.setdefault(f"voice-test-{lang}-male.mp3",
                        (spec["voices"]["male"], male_line, "male"))
    todo = {n: v for n, v in jobs.items()
            if not (audio_dir / n).exists() or (audio_dir / n).stat().st_size < 1000}
    rendered = failed = 0
    if todo:
        try:
            import edge_tts
        except Exception as exc:
            print(f"News audio: edge-tts unavailable ({exc}) — device voice fallback")
            todo = {}
            failed = len(jobs)
        if todo:
            async def render_one(sem, name, voice, text, presenter):
                async with sem:
                    for attempt in range(2):
                        tmp = audio_dir / ("." + name + ".tmp")
                        try:
                            style = NEWS_VOICE_STYLE[presenter]
                            comm = edge_tts.Communicate(text, voice, **style)
                            await asyncio.wait_for(comm.save(str(tmp)), timeout=90)
                            if tmp.stat().st_size < 1000:
                                raise ValueError("audio too small")
                            os.replace(tmp, audio_dir / name)
                            return True
                        except Exception as exc:
                            try:
                                tmp.unlink()
                            except OSError:
                                pass
                            if attempt == 1:
                                print(f"News audio {name}: failed ({exc})")
                            else:
                                await asyncio.sleep(2)
                    return False
            async def render_all():
                sem = asyncio.Semaphore(8)
                return await asyncio.gather(*[
                    render_one(sem, n, v, t, pr) for n, (v, t, pr) in todo.items()])
            results = asyncio.run(render_all())
            rendered = sum(1 for r in results if r)
            failed = len(results) - rendered
    reused = len(jobs) - len(todo)
    keep = set()
    for item, name in targets:
        if (audio_dir / name).exists() and (audio_dir / name).stat().st_size >= 1000:
            item["audio"] = "shards/audio/" + name
            keep.add(name)
        else:
            item.pop("audio", None)
    keep.update(n for n in jobs if n.startswith("voice-test-")
                and (audio_dir / n).exists() and (audio_dir / n).stat().st_size >= 1000)
    for old in audio_dir.glob("*.mp3"):
        if old.name not in keep:
            try:
                old.unlink()
            except OSError:
                pass
    for _lang, shard, payload in payloads:
        rendered_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        _atomic_write_text(shard, rendered_json)
    print(f"News audio: {rendered} rendered, {reused} reused, {failed} failed, "
          f"{len(keep)} MP3s in shards/audio/")
    return {"rendered": rendered, "reused": reused, "failed": failed}


def scheme_counts(entries):
    """HTTPS hygiene audit counts (streams + logos).

    Policy: plain http:// streams stay in the playlist. They are ~21% of
    entries and many play fine in TV apps / native players; blindly
    dropping them would gut the list, and blindly rewriting to https://
    would break hosts without TLS. The web player instead treats an
    http stream failing on the https page as browser-blocked
    (mixed content), not dead. Logos are already https-only or empty.
    """
    counts = {"stream_https": 0, "stream_http": 0, "stream_other": 0,
              "logo_https": 0, "logo_http": 0, "logo_empty": 0}
    for entry in entries:
        scheme = entry.url.split(":", 1)[0].lower() if ":" in entry.url else ""
        counts["stream_" + scheme if scheme in ("https", "http")
               else "stream_other"] += 1
        logo = ""
        if entry.text:
            match = re.search(r'tvg-logo="([^"]*)"', entry.text)
            logo = match.group(1).strip() if match else ""
        if not logo:
            counts["logo_empty"] += 1
        elif logo.lower().startswith("https://"):
            counts["logo_https"] += 1
        elif logo.lower().startswith("http://"):
            counts["logo_http"] += 1
        else:
            counts["logo_empty"] += 1
    return counts


def format_sanity_summary(stats, schemes, epg_results=None):
    """One-line broadcast-ops summary for the daily build log."""
    counts = stats.get("group_counts", {})
    priority = " ".join(
        f"{code}={counts.get(group, 0)}"
        for code, group in (("AL", "Albanian"), ("XK", "Kosovo"),
                            ("IT", "Italy"), ("GB", "UK"), ("ME", "Montenegro"))
    )
    if epg_results is None:
        epg = "failed"
    else:
        parts = []
        for code in ("al", "xk", "it", "gb"):
            result = epg_results.get(code)
            if not result:
                parts.append(f"{code}=missing")
            elif result.get("kept_previous"):
                parts.append(f"{code}=kept-previous")
            else:
                parts.append(f"{code}={result.get('matched', 0)}/{result.get('total', 0)}")
        epg = " ".join(parts)
    return (
        f"SANITY SUMMARY total={stats.get('total', 0)} tv={stats.get('tv', 0)} "
        f"radio={stats.get('radio', 0)} groups={stats.get('groups', 0)} "
        f"priority[{priority}] http_streams={schemes.get('stream_http', 0)} "
        f"https_streams={schemes.get('stream_https', 0)} epg[{epg}]"
    )


def build_playlist(base_dir=None, source_fetcher=fetch_text, radio_fetcher=fetch_radio,
                   absolute_floors=None, epg_fetcher=fetch_epg_bytes,
                   health_prober=probe_stream):
    base_dir = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
    output_path = base_dir / "eagle-tv.m3u"
    previous = previous_playlist_stats(output_path)
    previous_keys = previous_playlist_keys(output_path)

    strike_state, verified_state, geo_state = load_health_state(base_dir)
    entries, removal_stats = build_entries(
        base_dir, source_fetcher, radio_fetcher, health_prober,
        strike_state=strike_state, verified_state=verified_state,
        geo_state=geo_state)
    try:
        stats = validate_entries(entries, previous, absolute_floors)
    except PlaylistValidationError as exc:
        print(
            "VALIDATION FAILED — keeping existing eagle-tv.m3u unchanged: " + str(exc),
            file=sys.stderr,
        )
        raise

    rendered = render_playlist(entries)
    # Final rendered-text sanity check: it must parse back to the same count.
    reparsed, malformed = parse_m3u(rendered)
    if malformed or len(reparsed) != len(entries):
        message = (
            f"rendered playlist reparse mismatch: {len(reparsed)} entries, "
            f"{malformed} malformed, expected {len(entries)}"
        )
        print("VALIDATION FAILED — keeping existing eagle-tv.m3u unchanged: " + message,
              file=sys.stderr)
        raise PlaylistValidationError(message)

    schemes = scheme_counts(entries)
    print(
        "HTTPS hygiene: "
        f"streams https={schemes['stream_https']} http={schemes['stream_http']} "
        f"other={schemes['stream_other']}; logos https={schemes['logo_https']} "
        f"http={schemes['logo_http']} empty={schemes['logo_empty']} "
        "(http streams kept for TV apps; web player marks mixed-content "
        "failures browser-blocked, not dead)"
    )
    print(
        "Removed before publish: "
        f"malformed={removal_stats['malformed']} "
        f"invalid_url={removal_stats['invalid_url']} "
        f"duplicate={removal_stats['duplicate']} "
        f"blocked={removal_stats['blocked']} "
        f"source_failed={removal_stats['source_failed']}"
    )
    print(
        "Clean filter rejected: "
        f"fast-host={removal_stats['clean_fast-host']} "
        f"tokenized={removal_stats['clean_tokenized']} "
        f"header-locked={removal_stats['clean_header-locked']} "
        "(http streams kept for TV apps)"
    )
    print(
        "Provenance: " + " ".join(
            f"{k}={v}" for k, v in sorted(stats.get("source_counts", {}).items()))
    )
    print(
        "Backups/health: "
        f"merged_duplicates={removal_stats['merged_duplicate']} "
        f"backup_streams={removal_stats['backup_stream']} "
        f"health_hidden={removal_stats['health_hidden']} "
        f"strike_kept={removal_stats['health_strike_kept']} "
        f"radio_unhealthy={removal_stats['radio_unhealthy']}"
    )
    print(
        "Logos: "
        f"api_added={removal_stats['logo_api_added']} "
        f"checked={removal_stats['logo_checked']} "
        f"dead={removal_stats['logo_dead']} "
        f"replaced={removal_stats['logo_replaced']} "
        f"removed={removal_stats['logo_removed']}"
    )
    print(
        f"Verified tier: total={removal_stats.get('health_verified_total', 0)} "
        + " ".join(
            f"{group}={stats.get('verified_counts', {}).get(group, 0)}/"
            f"{stats['group_counts'].get(group, 0)}"
            for group in VERIFIED_GROUPS)
    )
    if previous:
        print(
            "Validation passed: "
            f"total {previous['total']} -> {stats['total']}, "
            f"TV {previous['tv']} -> {stats['tv']}, "
            f"radio {previous['radio']} -> {stats['radio']}, "
            f"groups {previous['groups']} -> {stats['groups']}"
        )
    else:
        print(
            "Validation passed (no previous playlist): "
            f"total={stats['total']} TV={stats['tv']} "
            f"radio={stats['radio']} groups={stats['groups']}"
        )
    for group in REQUIRED_GROUPS:
        print(group, stats["group_counts"].get(group, 0))

    # Atomic replace only after every check above has passed.
    fd, temp_name = tempfile.mkstemp(prefix=".eagle-tv-", suffix=".m3u", dir=base_dir)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(rendered)
        os.replace(temp_name, output_path)
    except BaseException:
        try:
            os.unlink(temp_name)
        except OSError:
            pass
        raise

    # Strike counts persist only once a validated playlist has
    # published, so a failed build never counts towards hiding.
    save_health_strikes(base_dir, strike_state, verified_state, geo_state)
    try:
        write_status(base_dir, entries, stats, previous_keys,
                     removal_stats=removal_stats)
    except Exception as exc:
        print(f"Status write failed ({exc}) — playlist already published",
              file=sys.stderr)
    print(f"Wrote {stats['total']} channels in {stats['groups']} countries/groups")
    # TV guide for the main countries; failures keep the old guide and
    # never undo the playlist publish above.
    epg_results = None
    try:
        epg_results = update_epg(base_dir, entries, epg_fetcher)
    except Exception as exc:
        print(f"EPG update failed ({exc}) — playlist already published",
              file=sys.stderr)
    try:
        update_all_news(base_dir)
    except Exception as exc:
        print(f"News update failed ({exc}) — playlist already published", file=sys.stderr)
    try:
        render_news_audio(base_dir)
    except Exception as exc:
        print(f"News audio failed ({exc}) — device voice fallback", file=sys.stderr)
    print(format_sanity_summary(stats, schemes, epg_results))
    return stats


def update_news_only(base_dir=None):
    """News + presenter audio only (Ed, 2026-12-23: fresh headlines
    every 3 hours). No playlist/EPG rebuild, so it is quick and
    cannot disturb the channels. Failures keep the previous shard."""
    base_dir = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
    try:
        update_all_news(base_dir)
    except Exception as exc:
        print(f"News update failed ({exc}) — previous headlines kept", file=sys.stderr)
    try:
        render_news_audio(base_dir)
    except Exception as exc:
        print(f"News audio failed ({exc}) — device voice fallback", file=sys.stderr)
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--news-only" in argv:
        return update_news_only()
    try:
        build_playlist()
    except PlaylistValidationError:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
