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
# Verified tier (Ed, 2026-12-22): Albanian/Kosovo/Italy/UK streams are
# probed on each rebuild; an entry with a live HTTPS stream carries
# eagle-verified="1" so the player can badge it and default Channel zap
# to stable channels. Ordinary IPTV apps ignore the attribute.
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
ABSOLUTE_FLOORS = {
    "total": 5000,
    "tv": 4000,
    "radio": 1000,
    "groups": 100,
    "Albanian": 10,
    "Kosovo": 3,
    "Italy": 50,
    "UK": 50,
    "Montenegro": 1,
    "📻 Radio Albania": 15,
    "📻 Radio Kosovo": 3,
    "📻 Radio Italy": 15,
    "📻 Radio UK": 15,
    "📻 Radio Montenegro": 10,
}
# A new build must retain at least these fractions of the previous playlist.
RELATIVE_FLOORS = {
    "total": 0.85,
    "tv": 0.85,
    "radio": 0.80,
    "groups": 0.85,
}
PRIORITY_RELATIVE_FLOOR = 0.50

# Backup streams + Albanian/Kosovo health check (Ed, 2026-12-22). Duplicate
# copies of the same channel are merged into one entry; extra stream URLs
# ride in an eagle-backup EXTINF attribute (URL-encoded, pipe-separated) so
# the M3U stays valid for ordinary IPTV apps, which simply ignore it, while
# the Eagle TV players try backups before auto-skipping. Only Albanian and
# Kosovo, Italy, UK and Montenegro TV streams are health-probed daily:
# entries whose every stream is proven dead are hidden until they recover
# (50% kept guard per group). HTTP, restricted (401/403/451)
# and otherwise uncertain streams are always kept.
HEALTH_GROUPS = ("Albanian", "Kosovo", "Italy", "UK", "Montenegro")
# Priority radio groups get the same daily probe-and-hide treatment:
# proven-dead stations are hidden until they recover. HTTP stations
# that answer live are kept (they play in IPTV apps) but never verified.
RADIO_HEALTH_GROUPS = tuple(
    f"📻 Radio {label}" for label in RADIO_PRIORITY_COUNTRIES
)
HIDE_DEAD_GROUPS = HEALTH_GROUPS + RADIO_HEALTH_GROUPS
# Verified tier: these groups are probed every rebuild and live HTTPS
# entries are tagged eagle-verified="1". Only HIDE_DEAD_GROUPS entries
# are ever hidden as dead.
VERIFIED_GROUPS = HEALTH_GROUPS + RADIO_HEALTH_GROUPS
HEALTH_TIMEOUT_SECONDS = 6
HEALTH_WORKERS = 16
MAX_BACKUP_STREAMS = 3
# Probe-outage guard: if a group would keep less than this share of its
# entries, the probe itself is distrusted and nothing is hidden.
HEALTH_MIN_KEPT_FRACTION = 0.5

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
# Explicit adult categories/content. This deliberately does not remove every
# use of the word "adult" (for example adult-contemporary radio).
ADULT_BLOCKED = re.compile(
    r"(?i)(?:\bxxx\b|\bporn(?:o|ography)?\b|\berotic(?:a)?\b"
    r"|\badult\s+(?:entertainment|movies?|films?|channels?|tv)\b|^\s*adult\s*$)"
)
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


def is_blocked(name, group="", urls=()):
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
# on legitimate free streams (TV Apollon's 13-char token, CCTV auth=testpub,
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
    "wurl.tv",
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
}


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
        name = _collapse_space(block[0].rsplit(",", 1)[-1])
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
    return ' eagle-verified="1"' if verified else ""


def _backup_attr(backups):
    encoded = "|".join(urllib.parse.quote(u, safe="") for u in backups)
    return f' eagle-backup="{encoded}"' if encoded else ""


def _entry_text(group, name, url, block=None, backups=(), source="unknown", backup_sources=(), verified=False, category=""):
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
        head, sep, _tail = lines[0].rpartition(",")
        if sep:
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
        return "\n".join(lines + [url])
    fallback = _fallback_tvg_id(group, name, url)
    return (
        f'#EXTINF:-1 tvg-id="{fallback}"{_backup_attr(backups)}'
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
    return Entry(group, name, url,
                 _entry_text(group, name, url, candidate.get("block"),
                             source=source,
                             category=_collapse_space(
                                 candidate.get("category")).lower()),
                 source=source)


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
                entry.group not in VERIFIED_GROUPS
                or not entry.url.lower().startswith("https://")):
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
    """Radio Browser health fields: an explicitly failed last check, or
    an HTTPS stream with a known SSL error, never gets picked. Missing
    fields (older records) are not treated as failures."""
    if station.get("lastcheckok") == 0:
        return True
    if _radio_stream(station).lower().startswith("https://") \
            and station.get("ssl_error"):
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
        -checked,
    )


# Radio themes (Ed, 2026-12-25): group the stations we already have
# by theme/mood — no new stations, and never a plain-HTTP stream the
# browser would block. Radio Browser tags decide the theme; the
# station name is the fallback. Stored as eagle-category="<key>",
# which ordinary IPTV apps ignore; the player turns keys into
# localised theme names (Chill & Ambient, Jazz & Blues, ...).
RADIO_THEMES = [
    ("chill", ("chillout", "chill", "ambient", "lounge", "relax",
               "meditation", "mantra", "yoga", "sleep", "spa",
               "downtempo", "lofi", "lo-fi", "easy listening",
               "new age")),
    ("jazz", ("jazz", "blues", "swing", "bossa")),
    ("classical", ("classical", "opera", "baroque", "symphony")),
    ("sport", ("sport", "football", "soccer")),
    ("news-talk", ("news", "talk", "speech", "information",
                   "public radio", "politics")),
    ("dance", ("dance", "electronic", "house", "techno", "trance",
               "edm", "disco", "club", "electro", "drum and bass",
               "dubstep")),
    ("hiphop", ("hip hop", "hip-hop", "rap", "rnb", "r&b", "soul",
                "funk", "urban")),
    ("rock", ("rock", "metal", "punk", "alternative", "indie")),
    ("oldies", ("oldies", "retro", "classic hits", "golden",
                "evergreen", "schlager", "1960s", "1970s", "1980s",
                "1990s", "60s", "70s", "80s", "90s")),
    ("folk-world", ("folk", "world", "country", "latin", "salsa",
                    "reggae", "ethnic", "traditional", "bollywood",
                    "celtic", "flamenco")),
    ("kids", ("kids", "children", "family", "baby")),
    ("faith", ("religious", "gospel", "christian", "islam", "quran",
               "church", "spiritual", "worship")),
    ("pop", ("pop", "hits", "top 40", "chart", "adult contemporary",
             "hot ac", "variety", "entertainment")),
]


def _radio_theme(station):
    """Theme key for a Radio Browser station, or "" if unknown."""
    hay = " " + re.sub(
        r"[^a-z0-9&+ -]+", " ",
        f"{station.get('tags') or ''} {station.get('name') or ''}".lower(),
    ) + " "
    for key, words in RADIO_THEMES:
        for word in words:
            if re.search(r"(?<![a-z0-9])" + re.escape(word) +
                         r"(?![a-z0-9])", hay):
                return key
    return ""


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
    return Entry(entry.group, entry.name, primary,
                 "\n".join(lines[:-1] + [primary]), backups,
                 source, backup_sources,
                 entry.verified if verified is None else verified)


def merge_duplicate_channels(entries, stats):
    """Merge duplicate copies of the same channel into one entry with
    backup streams. HTTPS is preferred as primary (browsers block plain
    HTTP on the HTTPS player); source order breaks ties."""
    merged = []
    by_identity = {}
    for entry in entries:
        identity = _channel_identity(entry)
        if identity is None or identity not in by_identity:
            if identity is not None:
                by_identity[identity] = len(merged)
            merged.append([entry, [(entry.url, entry.source)]])
            continue
        slot = merged[by_identity[identity]]
        if entry.url not in [u for u, _ in slot[1]]:
            slot[1].append((entry.url, entry.source))
            stats["backup_stream"] += 1
    result = []
    for entry, streams in merged:
        if len(streams) > 1:
            streams = sorted(
                streams,
                key=lambda pair: (0 if pair[0].lower().startswith("https://") else 1,
                                  streams.index(pair)),
            )
            stats["merged_duplicate"] += 1
        result.append(_with_streams(entry, streams))
    return result


def _probe_once(url, timeout):
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "EagleTV/1.0 health-check",
                 "Range": "bytes=0-2047"},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response.read(2048)
            return "live" if 200 <= response.status < 300 else "uncertain"
    except urllib.error.HTTPError as exc:
        if exc.code in (404, 410):
            return "dead"
        if exc.code >= 500:
            return "dead"
        # 401/403/451/429 and friends: restricted or rate-limited, not
        # proven dead — the channel may play fine for viewers.
        return "uncertain"
    except (ssl.SSLError, ssl.CertificateError):
        return "uncertain"
    except (urllib.error.URLError, socket.timeout, TimeoutError,
            ConnectionError, OSError):
        return "dead"
    except Exception:
        return "uncertain"


def probe_stream(url, timeout=HEALTH_TIMEOUT_SECONDS):
    """'live', 'dead' or 'uncertain'. A dead verdict needs two failed
    attempts, so one transient drop never hides a channel."""
    result = _probe_once(url, timeout)
    if result == "dead":
        result = _probe_once(url, timeout)
    return result


def apply_health_check(entries, stats, prober=probe_stream):
    """Probe Verified-tier streams (priority TV and priority radio).

    Entries with a live HTTPS stream are tagged verified. Albanian,
    Kosovo, Italy, UK, Montenegro and priority-radio entries whose
    every stream is proven dead are hidden until they recover. Streams are ordered live-HTTPS-first so a
    working browser-playable backup becomes the primary. Sanity guard:
    if hiding would lose more than half of a hide-dead group, distrust
    the probe and hide nothing there (verified tags from streams that
    did answer live still stand). Verified radio stations are listed
    first in their group so the playable ones are what viewers tap.
    """
    targets = [e for e in entries if e.group in VERIFIED_GROUPS]
    if not targets:
        return entries
    urls = []
    for entry in targets:
        for url in (entry.url,) + entry.backups:
            if url not in urls:
                urls.append(url)
    with ThreadPoolExecutor(max_workers=HEALTH_WORKERS) as pool:
        statuses = dict(zip(urls, pool.map(prober, urls)))
    def stream_rank(url):
        # Live HTTPS (plays in the browser) first, then uncertain HTTPS,
        # then live/uncertain HTTP (IPTV apps only), dead last.
        https = url.lower().startswith("https://")
        return {("live", True): 0, ("uncertain", True): 1,
                ("live", False): 2, ("uncertain", False): 3}.get(
                    (statuses[url], https), 4)

    hidden_by_group = Counter()
    kept_by_group = Counter()
    verified_by_group = Counter()
    decisions = {}
    for entry in targets:
        pairs = [(entry.url, entry.source)] + list(
            zip(entry.backups,
                entry.backup_sources or ("unknown",) * len(entry.backups)))
        ordered = sorted(
            pairs,
            key=lambda pair: (stream_rank(pair[0]), pairs.index(pair)),
        )
        verified = bool(ordered) and stream_rank(ordered[0][0]) == 0
        if (entry.group in HIDE_DEAD_GROUPS
                and all(statuses[u] == "dead" for u, _ in pairs)):
            decisions[id(entry)] = None
            hidden_by_group[entry.group] += 1
        else:
            decisions[id(entry)] = _with_streams(entry, ordered,
                                                 verified=verified)
            kept_by_group[entry.group] += 1
            if verified:
                verified_by_group[entry.group] += 1
                stats[f"verified_{entry.group}"] += 1
    distrusted = set()
    for group in HIDE_DEAD_GROUPS:
        total = hidden_by_group[group] + kept_by_group[group]
        if total and kept_by_group[group] < total * HEALTH_MIN_KEPT_FRACTION:
            distrusted.add(group)
            print(
                f"Health check {group}: probe would hide "
                f"{hidden_by_group[group]}/{total} — distrusting probe, "
                "keeping every channel",
                file=sys.stderr,
            )
    result = []
    for entry in entries:
        if entry.group not in VERIFIED_GROUPS:
            result.append(entry)
            continue
        decision = decisions[id(entry)]
        if decision is None:
            if entry.group in distrusted:
                # Keep the channel; it has no live stream, so no
                # verified tag either.
                result.append(_with_streams(
                    entry,
                    [(entry.url, entry.source)] + list(zip(
                        entry.backups,
                        entry.backup_sources
                        or ("unknown",) * len(entry.backups))),
                    verified=False))
            else:
                stats["health_hidden"] += 1
                print(f"Health check: hiding dead {entry.group} channel "
                      f"{entry.name!r} until it recovers")
        else:
            result.append(decision)
    for group in VERIFIED_GROUPS:
        if group in distrusted:
            print(f"Health check {group}: kept all "
                  f"{kept_by_group[group] + hidden_by_group[group]} "
                  "(probe distrusted), "
                  f"verified {verified_by_group[group]}")
        elif group in HIDE_DEAD_GROUPS:
            print(f"Health check {group}: kept {kept_by_group[group]}, "
                  f"hid {hidden_by_group[group]} dead, "
                  f"verified {verified_by_group[group]}")
        else:
            print(f"Verified probe {group}: "
                  f"{verified_by_group[group]}/{kept_by_group[group]} "
                  "live HTTPS")
    # Verified (proven-playable) radio first within each priority radio
    # group; TV order is untouched so channel numbers stay stable.
    group_order = {}
    for entry in result:
        group_order.setdefault(entry.group, len(group_order))
    return sorted(
        result,
        key=lambda entry: (
            group_order[entry.group],
            0 if entry.group not in RADIO_HEALTH_GROUPS or entry.verified else 1,
        ),
    )


def apply_categories(entries, source_fetcher=fetch_text):
    """Tag entries with eagle-category from iptv-org categories."""
    try:
        candidates, _ = parse_m3u(source_fetcher(CATEGORY_URL))
    except Exception as exc:
        print(f"category fetch failed ({exc}) — no category tags", file=sys.stderr)
        return entries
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
    for e in entries:
        if e.group.startswith(RADIO_PREFIX):
            continue  # radio keeps its theme tag
        cats = set(by_url.get(e.url, ()))
        for b in e.backups:
            cats |= by_url.get(b, set())
        m = TVG_ID_RE.search(e.text.splitlines()[0]) if e.text else None
        if m:
            cats |= by_tvg.get(m.group(1).strip().lower().split("@")[0], set())
        if not cats:
            continue
        attr = ' eagle-category="' + "|".join(sorted(cats)[:4]) + '"'
        lines = e.text.splitlines()
        lines[0] = re.sub(r' eagle-category="[^"]*"', "", lines[0])
        lines[0] = re.sub(r"^(#EXTINF:-?\d+(?:\.\d+)?)", r"\1" + attr, lines[0], count=1)
        e.text = "\n".join(lines)
        tagged += 1
    print(f"Categories: tagged {tagged}/{len(entries)} entries")
    return entries


def build_entries(base_dir, source_fetcher=fetch_text, radio_fetcher=fetch_radio,
                  health_prober=probe_stream):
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
                 "category": _radio_theme(station)},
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

    # Ed's own channels first. They go through the same clean/safety checks;
    # anything malformed, duplicate, non-http(s) or premium-looking is logged
    # in the removal counts rather than published.
    extra_path = base_dir / "extra.txt"
    if extra_path.exists():
        for line in extra_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "|" not in line:
                stats["malformed"] += 1
                continue
            name, stream = [part.strip() for part in line.split("|", 1)]
            add(accept_candidate(
                {"group": "My Channels", "name": name, "url": stream,
                 "source": "user"},
                seen,
                my_blocked,
                stats,
            ))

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
        entries = apply_health_check(entries, stats, health_prober)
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
    """Return (slots_by_id, ids_by_norm_name, ids_by_stem)."""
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
    return slots_by_id, ids_by_name, ids_by_stem


def match_epg_slots(entry, index):
    """Exact stripped tvg-id, then unique stem, then unique cleaned name."""
    slots_by_id, ids_by_name, ids_by_stem = index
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
        code = EPG_GROUPS.get(entry.group)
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
                key, slots = match_epg_slots(entry, indexes[source])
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
            "link": str(fields.get("link") or "")[:300],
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
# shards/news.json (with horoscope, football and welcome); each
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
AUDIO_STYLE_VERSION = "v3-warmer-gb"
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

# 👋 Welcome greeting: both presenters introduce Eagle TV on a
# visitor's first visit. Pre-rendered like the headlines so every
# device hears the same proper voices; text ships in the shard as
# the fallback transcript.
WELCOME_LINES = [
    {"presenter": "female", "text": "Welcome to Eagle TV! It's free TV and radio, from all around the world, all in one place. There's no sign-up, and nothing to pay. And every single day, thousands of channels and radio stations are checked and updated, so your list is always fresh."},
    {"presenter": "male", "text": "You can browse by country. Or, switch to Categories, and find news, sport, films, music, kids and more, across every country. Radio is here too, by country, so wherever you are, there's music, sport and news to listen to."},
    {"presenter": "female", "text": "You'll also find official YouTube Live channels from the broadcasters themselves. There's a TV guide, showing what's on now, and what's on next. And our Teletext pages bring you world news, sport, business, technology, entertainment, and even your daily horoscope."},
    {"presenter": "male", "text": "Tap Listen, and the two of us will read the headlines to you. Star your favourites, pin your countries to the top, and enjoy the quiet standby music, while the news cycles on screen."},
    {"presenter": "female", "text": "Watch your way. Cast to your TV. Use Cinema mode, to dim everything around the picture. Choose from twelve themes, or bring your own playlist. And if your TV is an older, weaker model, our Lite page keeps it simple, and fast."},
    {"presenter": "male", "text": "Eagle TV is free, for everyone. If you enjoy it, the Support button helps keep it going, but only if you wish. Pick a channel below... and happy watching!"},
]

# Same welcome script in every other UI language, read by that
# language's native presenter pair into its own news shard.
WELCOME_LINES_I18N = {
    "sq": [
        {"presenter": "female", "text": "Mirë se vini në Eagle TV! Është televizion dhe radio falas, nga e gjithë bota, të gjitha në një vend. Nuk ka regjistrim dhe asgjë për të paguar. Dhe çdo ditë, mijëra kanale dhe stacione radio kontrollohen dhe përditësohen, kështu që lista juaj është gjithmonë e freskët."},
        {"presenter": "male", "text": "Mund të shfletoni sipas vendit. Ose kaloni te Kategoritë dhe gjeni lajme, sport, filma, muzikë, programe për fëmijë dhe më shumë, nga çdo vend. Edhe radio është këtu, sipas vendit, kështu që kudo që të jeni, ka muzikë, sport dhe lajme për të dëgjuar."},
        {"presenter": "female", "text": "Do të gjeni edhe kanale zyrtare YouTube Live nga vetë transmetuesit. Ka një udhëzues televiziv që tregon çfarë po transmetohet tani dhe çfarë vjen më pas. Dhe faqet tona të Teletextit ju sjellin lajme nga bota, sport, ekonomi, teknologji, argëtim dhe madje horoskopin tuaj të përditshëm."},
        {"presenter": "male", "text": "Shtypni Dëgjo dhe ne të dy do t'ju lexojmë titujt. Shënoni të preferuarat tuaja, vendosni vendet tuaja në krye dhe shijoni muzikën e qetë të sfondit, ndërsa lajmet rrotullohen në ekran."},
        {"presenter": "female", "text": "Shikoni si të doni. Transmetoni në televizorin tuaj. Përdorni modalitetin Cinema për të errësuar gjithçka rreth figurës. Zgjidhni nga dymbëdhjetë tema, ose sillni listën tuaj. Dhe nëse televizori juaj është një model më i vjetër dhe më i dobët, faqja jonë Lite e mban atë të thjeshtë dhe të shpejtë."},
        {"presenter": "male", "text": "Eagle TV është falas për të gjithë. Nëse ju pëlqen, butoni Mbështetje ndihmon ta mbajmë në punë, por vetëm nëse dëshironi. Zgjidhni një kanal më poshtë... dhe shikim të këndshëm!"},
    ],
    "it": [
        {"presenter": "female", "text": "Benvenuti su Eagle TV! È TV e radio gratuite, da tutto il mondo, tutto in un unico posto. Non serve registrarsi e non c'è nulla da pagare. E ogni giorno migliaia di canali e stazioni radio vengono controllati e aggiornati, così la vostra lista è sempre fresca."},
        {"presenter": "male", "text": "Potete sfogliare per paese. Oppure passate alle Categorie e trovate notizie, sport, film, musica, programmi per bambini e molto altro, da ogni paese. C'è anche la radio, per paese, così ovunque siate ci sono musica, sport e notizie da ascoltare."},
        {"presenter": "female", "text": "Troverete anche canali ufficiali YouTube Live delle stesse emittenti. C'è una guida TV che mostra cosa c'è ora e cosa viene dopo. E le nostre pagine Teletext vi portano notizie dal mondo, sport, economia, tecnologia, spettacolo e persino il vostro oroscopo quotidiano."},
        {"presenter": "male", "text": "Toccate Ascolta e noi due vi leggeremo i titoli. Segnate i vostri preferiti, fissate i vostri paesi in alto e godetevi la tranquilla musica di sottofondo, mentre le notizie scorrono sullo schermo."},
        {"presenter": "female", "text": "Guardate come volete. Trasmettete sulla vostra TV. Usate la modalità Cinema per oscurare tutto intorno all'immagine. Scegliete tra dodici temi, o portate la vostra playlist. E se la vostra TV è un modello più vecchio e debole, la nostra pagina Lite la mantiene semplice e veloce."},
        {"presenter": "male", "text": "Eagle TV è gratuita per tutti. Se vi piace, il pulsante Supporto aiuta a mantenerla attiva, ma solo se lo desiderate. Scegliete un canale qui sotto... e buona visione!"},
    ],
    "de": [
        {"presenter": "female", "text": "Willkommen bei Eagle TV! Das ist kostenloses Fernsehen und Radio, aus aller Welt, alles an einem Ort. Keine Anmeldung, und nichts zu bezahlen. Und jeden Tag werden Tausende von Kanälen und Radiosendern geprüft und aktualisiert, damit Ihre Liste immer frisch ist."},
        {"presenter": "male", "text": "Sie können nach Land stöbern. Oder wechseln Sie zu den Kategorien und finden Sie Nachrichten, Sport, Filme, Musik, Kinderprogramme und mehr, aus jedem Land. Auch Radio ist hier, nach Land, sodass es überall Musik, Sport und Nachrichten zum Hören gibt."},
        {"presenter": "female", "text": "Sie finden auch offizielle YouTube-Live-Kanäle der Sender selbst. Es gibt eine Programmübersicht, die zeigt, was jetzt läuft und was als Nächstes kommt. Und unsere Teletext-Seiten bringen Ihnen Weltnachrichten, Sport, Wirtschaft, Technologie, Unterhaltung und sogar Ihr tägliches Horoskop."},
        {"presenter": "male", "text": "Tippen Sie auf Anhören, und wir beide lesen Ihnen die Schlagzeilen vor. Markieren Sie Ihre Favoriten, heften Sie Ihre Länder oben an und genießen Sie die ruhige Hintergrundmusik, während die Nachrichten auf dem Bildschirm durchlaufen."},
        {"presenter": "female", "text": "Schauen Sie, wie Sie möchten. Übertragen Sie auf Ihren Fernseher. Nutzen Sie den Cinema-Modus, um alles um das Bild herum abzudunkeln. Wählen Sie aus zwölf Designs, oder bringen Sie Ihre eigene Playlist mit. Und wenn Ihr Fernseher ein älteres, schwächeres Modell ist, hält unsere Lite-Seite alles einfach und schnell."},
        {"presenter": "male", "text": "Eagle TV ist kostenlos für alle. Wenn es Ihnen gefällt, hilft der Support-Button, es am Laufen zu halten, aber nur wenn Sie möchten. Wählen Sie unten einen Kanal... und viel Spaß beim Schauen!"},
    ],
    "fr": [
        {"presenter": "female", "text": "Bienvenue sur Eagle TV ! C'est la TV et la radio gratuites, du monde entier, tout au même endroit. Aucune inscription, et rien à payer. Et chaque jour, des milliers de chaînes et de stations de radio sont vérifiées et mises à jour, pour que votre liste reste toujours fraîche."},
        {"presenter": "male", "text": "Vous pouvez parcourir par pays. Ou passez aux Catégories et trouvez actualités, sport, films, musique, programmes pour enfants et bien plus, de tous les pays. La radio est là aussi, par pays, alors où que vous soyez, il y a de la musique, du sport et des infos à écouter."},
        {"presenter": "female", "text": "Vous trouverez aussi des chaînes officielles YouTube Live des diffuseurs eux-mêmes. Il y a un guide TV qui montre ce qui passe maintenant et ce qui vient ensuite. Et nos pages Télétexte vous apportent l'actualité mondiale, le sport, l'économie, la technologie, le divertissement et même votre horoscope du jour."},
        {"presenter": "male", "text": "Touchez Écouter, et nous vous lirons les titres à deux. Marquez vos favoris, épinglez vos pays en haut et profitez de la douce musique de fond, pendant que les infos défilent à l'écran."},
        {"presenter": "female", "text": "Regardez comme vous voulez. Diffusez sur votre téléviseur. Utilisez le mode Cinéma pour assombrir tout autour de l'image. Choisissez parmi douze thèmes, ou apportez votre propre playlist. Et si votre téléviseur est un modèle plus ancien et moins puissant, notre page Lite le garde simple et rapide."},
        {"presenter": "male", "text": "Eagle TV est gratuit pour tout le monde. Si vous l'aimez, le bouton Soutien aide à le faire vivre, mais seulement si vous le souhaitez. Choisissez une chaîne ci-dessous... et bon visionnage !"},
    ],
    "es": [
        {"presenter": "female", "text": "¡Bienvenidos a Eagle TV! Es TV y radio gratuitas, de todo el mundo, todo en un solo lugar. No hay registro y nada que pagar. Y cada día se comprueban y actualizan miles de canales y emisoras de radio, para que vuestra lista esté siempre fresca."},
        {"presenter": "male", "text": "Podéis explorar por país. O cambiad a Categorías y encontrad noticias, deporte, películas, música, programas infantiles y mucho más, de todos los países. La radio también está aquí, por país, así que estéis donde estéis hay música, deporte y noticias para escuchar."},
        {"presenter": "female", "text": "También encontraréis canales oficiales de YouTube Live de las propias emisoras. Hay una guía de TV que muestra qué hay ahora y qué viene después. Y nuestras páginas de Teletexto os traen noticias del mundo, deporte, economía, tecnología, entretenimiento e incluso vuestro horóscopo diario."},
        {"presenter": "male", "text": "Tocad Escuchar y los dos os leeremos los titulares. Marcad vuestros favoritos, fijad vuestros países arriba y disfrutad de la tranquila música de fondo, mientras las noticias pasan por la pantalla."},
        {"presenter": "female", "text": "Mirad como queráis. Transmitid a vuestro televisor. Usad el modo Cine para oscurecer todo alrededor de la imagen. Elegid entre doce temas, o traed vuestra propia lista. Y si vuestro televisor es un modelo más antiguo y débil, nuestra página Lite lo mantiene sencillo y rápido."},
        {"presenter": "male", "text": "Eagle TV es gratis para todos. Si os gusta, el botón de Apoyo ayuda a mantenerlo en marcha, pero solo si lo deseáis. Elegid un canal abajo... ¡y feliz visionado!"},
    ],
    "tr": [
        {"presenter": "female", "text": "Eagle TV'ye hoş geldiniz! Dünyanın her yerinden ücretsiz TV ve radyo, hepsi tek bir yerde. Kayıt yok ve ödenecek hiçbir şey yok. Ve her gün binlerce kanal ve radyo istasyonu kontrol edilip güncelleniyor, böylece listeniz her zaman taze kalıyor."},
        {"presenter": "male", "text": "Ülkeye göre gezinebilirsiniz. Ya da Kategorilere geçip her ülkeden haber, spor, film, müzik, çocuk programları ve daha fazlasını bulabilirsiniz. Radyo da burada, ülkeye göre; nerede olursanız olun dinleyecek müzik, spor ve haber var."},
        {"presenter": "female", "text": "Yayıncıların kendisinden resmi YouTube Live kanallarını da bulacaksınız. Şu anda ne olduğunu ve sırada ne olduğunu gösteren bir TV rehberi var. Teletext sayfalarımız ise size dünya haberleri, spor, ekonomi, teknoloji, eğlence ve hatta günlük burcunuzu getiriyor."},
        {"presenter": "male", "text": "Dinle'ye dokunun, ikimiz size manşetleri okuyalım. Favorilerinizi işaretleyin, ülkelerinizi en üste sabitleyin ve haberler ekranda dönerken sakin arka plan müziğinin keyfini çıkarın."},
        {"presenter": "female", "text": "Nasıl isterseniz öyle izleyin. Televizyonunuza aktarın. Görüntünün etrafındaki her şeyi karartmak için Sinema modunu kullanın. On iki temadan birini seçin ya da kendi listenizi getirin. Televizyonunuz daha eski ve zayıf bir modelse, Lite sayfamız her şeyi basit ve hızlı tutar."},
        {"presenter": "male", "text": "Eagle TV herkes için ücretsiz. Beğenirseniz, Destek düğmesi onu ayakta tutmaya yardımcı olur, ama yalnızca isterseniz. Aşağıdan bir kanal seçin... ve iyi seyirler!"},
    ],
}

def _presenter_for(page):
    return "male" if str(page) in ("108", "110") else "female"

_SPEECH_WORDS = {"en": ("and", "percent"), "sq": ("dhe", "për qind"),
                 "it": ("e", "per cento"), "de": ("und", "Prozent"),
                 "fr": ("et", "pour cent"), "es": ("y", "por ciento"),
                 "tr": ("ve", "yüzde")}

def _clean_speech(text, lang="en"):
    """Make headline text sound spoken, not read off a page."""
    and_word, percent_word = _SPEECH_WORDS.get(lang, _SPEECH_WORDS["en"])
    text = re.sub(r"https?://\S+|www\.\S+", "", str(text))
    text = text.replace("&", " " + and_word + " ").replace("|", ", ")
    text = re.sub(r"\b(\d+)\s*%", r"\1 " + percent_word, text)
    if lang == "tr":  # Turkish writes %5, spoken "yüzde 5"
        text = re.sub(r"%(\d+)", percent_word + r" \1", text)
    text = re.sub(r"\s+", " ", text).strip(" -–—")
    return text

def _speech_text(title, summary, source=None, lang="en"):
    """Mirror the player's spoken text: title and summary only.

    The source stays on screen / in Teletext but is NOT spoken
    (Ed, 2026-12-23: no "Source: ..." after every headline).
    Ellipses give the neural voice a natural breath between the
    headline and the summary instead of running them together.
    """
    parts = []
    if title:
        parts.append(_clean_speech(title, lang).rstrip("."))
    if summary:
        sm = _clean_speech(summary, lang)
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
    for lang, _shard, payload in payloads:
        welcome = WELCOME_LINES if lang == "en" else WELCOME_LINES_I18N.get(lang)
        if not welcome:
            continue
        payload["welcome"] = [dict(line) for line in welcome]
        for line in payload["welcome"]:
            voice = voices_by_lang[lang][line["presenter"]]
            name = hashlib.sha1((AUDIO_STYLE_VERSION + "|" + voice + "|" + line["text"]).encode("utf-8")).hexdigest()[:16] + ".mp3"
            jobs.setdefault(name, (voice, line["text"], line["presenter"]))
            targets.append((line, name))
    for slug, (voice, presenter) in VOICE_TEST_CANDIDATES.items():
        name = "voice-test-" + slug + ".mp3"
        jobs.setdefault(name, (voice, VOICE_TEST_LINE, presenter))
    # Per-language presenter samples so Ed can judge pronunciation:
    # shards/audio/voice-test-<lang>-female.mp3 / -male.mp3.
    for lang, spec in NEWS_LANGS.items():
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

    entries, removal_stats = build_entries(base_dir, source_fetcher, radio_fetcher,
                                           health_prober)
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
        f"health_hidden={removal_stats['health_hidden']}"
    )
    print(
        "Verified tier: " + " ".join(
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
        update_youtube_live(base_dir)
    except Exception as exc:
        print(f"YouTube live check failed ({exc}) — playlist already published",
              file=sys.stderr)
    try:
        render_news_audio(base_dir)
    except Exception as exc:
        print(f"News audio failed ({exc}) — device voice fallback", file=sys.stderr)
    print(format_sanity_summary(stats, schemes, epg_results))
    return stats


# ▶ YouTube Live status (Ed, 2026-12-25): the 17 official broadcaster
# channels in the player's YouTube tab. Checked with the news every
# 3 hours so cards can be marked ● LIVE NOW / Not live now instead of
# people tapping channels that are off air. A channel's /live page
# carries "isLive":true only while it is actually broadcasting.
# Unknown (consent wall, network) keeps the previous status; failure
# never breaks the playlist or news.
YOUTUBE_LIVE_IDS = [
    "UCyny-dfYPbE-CjAkzkZqF8A",  # Top Channel / Top News
    "UCQFOH34LO3V_SEIVRs-ZNqw",  # TV Klan
    "UCpiewjt_Bvzkebn6l1hwWOg",  # RTSH
    "UCrhOdWxeea0IF_H7jV4y7tQ",  # Syri TV
    "UCm7xhcX-x1Yi3E0WYy4RiZQ",  # TËVË 1
    "UCSrZ3UV4jOidv8ppoVuvW9Q",  # Euronews
    "UCoMdktPbSTixAyNGwb-UYkQ",  # Sky News
    "UCCCPCZNChQdGa9EkATeye4g",  # FRANCE 24
    "UCknLrEdhRCp1aegoMqRaCZg",  # DW News
    "UCNye-wNBqNL5ZzHSJj3l8Bg",  # Al Jazeera English
    "UCBi2mrWuNuyYy4gbM6fU18Q",  # ABC News
    "UCeY0bbntWzzVIaj2z3QigXg",  # NBC News
    "UC0vn8ISa4LKMunLbzaXLnOQ",  # GB News
    "UCTrQ7HXWRRxr7OsOtodr2_w",  # Channel 4 News
    "UCLA_DiR1FfKNvjuUpBHmylQ",  # NASA
    "UCSJ4gkVC6NrvII8umztf0Ow",  # Lofi Girl
]


def fetch_youtube_live_page(channel_id):
    req = urllib.request.Request(
        f"https://www.youtube.com/channel/{channel_id}/live",
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124.0 Safari/537.36",
            "Accept-Language": "en-GB,en;q=0.9",
            "Cookie": "CONSENT=YES+cb; SOCS=CAI",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", "ignore")


def youtube_live_status(html_text):
    """True = broadcasting now, False = page loaded, not live,
    None = could not tell (consent wall / odd page)."""
    if not html_text or "consent.youtube" in html_text:
        return None
    if '"isLive":true' in html_text or '"isLiveNow":true' in html_text:
        return True
    if "ytInitialData" in html_text or "ytInitialPlayerResponse" in html_text:
        return False
    return None


def update_youtube_live(base_dir, fetcher=fetch_youtube_live_page, now=None):
    """Merge live statuses into shards/news.json as "youtubeLive"
    (that shard is already committed by both workflow jobs, so no
    workflow change is needed). Never raises; keeps previous
    statuses for channels that could not be checked this time."""
    out = Path(base_dir) / "shards" / "news.json"
    payload = {}
    previous = {}
    try:
        payload = json.loads(out.read_text(encoding="utf-8"))
        previous = payload.get("youtubeLive", {}).get("live", {})
    except Exception:
        payload, previous = {}, {}
    live = dict(previous)
    known = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        pages = pool.map(
            lambda cid: (cid, _safe_fetch(fetcher, cid)), YOUTUBE_LIVE_IDS
        )
        for cid, page in pages:
            status = youtube_live_status(page) if page else None
            if status is not None:
                live[cid] = status
                known += 1
    if not known and previous:
        print("YouTube live check: nothing could be checked — previous kept")
        return previous
    checked = (now or datetime.now(timezone.utc)).isoformat()
    payload["youtubeLive"] = {"checked": checked, "live": live}
    out.parent.mkdir(parents=True, exist_ok=True)
    _atomic_write_text(
        out, json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    )
    on = sum(1 for v in live.values() if v)
    print(f"YouTube live check: {on}/{len(live)} live ({known} checked) "
          f"-> shards/news.json")
    return live


def _safe_fetch(fetcher, channel_id):
    try:
        return fetcher(channel_id)
    except Exception:
        return None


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
        update_youtube_live(base_dir)
    except Exception as exc:
        print(f"YouTube live check failed ({exc}) — previous kept", file=sys.stderr)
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
