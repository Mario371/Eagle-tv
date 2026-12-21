import json
import os
import re
import sys
import tempfile
import urllib.parse
import urllib.request
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

# Eagle TV: free public channels from around the world, grouped by country.
# Geo-blocked and premium-looking channels are removed automatically.
# The finished playlist is validated in memory before eagle-tv.m3u is replaced.
# If validation fails, the previous playlist is left untouched and this script
# exits non-zero, so the daily GitHub workflow fails visibly instead of
# committing a broken or collapsed playlist.
SOURCES = [
    ("Kosovo", "https://iptv-org.github.io/iptv/countries/xk.m3u"),
    ("Albanian", "https://iptv-org.github.io/iptv/languages/sqi.m3u"),
    ("Albanian", "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_albania.m3u8"),
    (None, "https://iptv-org.github.io/iptv/index.country.m3u"),  # whole world, group = country
]
RADIO_URL = (
    "https://de1.api.radio-browser.info/json/stations/search"
    "?hidebroken=true&order=clickcount&reverse=true&limit=12000"
)
PRIORITY = [
    "My Channels", "Albanian", "Kosovo", "Italy", "UK", "Montenegro",
    "📻 Radio Albania", "📻 Radio Kosovo", "📻 Radio Italy",
    "📻 Radio UK", "📻 Radio Montenegro",
]
REQUIRED_GROUPS = [g for g in PRIORITY if g != "My Channels"]
RADIO_PREFIX = "📻 Radio "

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
    "📻 Radio Albania": 5,
    "📻 Radio Kosovo": 1,
    "📻 Radio Italy": 10,
    "📻 Radio UK": 10,
    "📻 Radio Montenegro": 1,
}
# A new build must retain at least these fractions of the previous playlist.
RELATIVE_FLOORS = {
    "total": 0.85,
    "tv": 0.85,
    "radio": 0.80,
    "groups": 0.85,
}
PRIORITY_RELATIVE_FLOOR = 0.50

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


def is_blocked(name, group=""):
    text = f"{group} {name}"
    return bool(
        BLOCKED.search(text)
        or BEIN_BLOCKED.search(text)
        or GEO_BLOCKED.search(text)
        or ADULT_BLOCKED.search(text)
    )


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


def _clean_group(group):
    group = (group or "").strip().replace('"', "").replace("\n", " ")
    if group == "United Kingdom":
        group = "UK"
    return group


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
        name = block[0].rsplit(",", 1)[-1].strip()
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


def _entry_text(group, name, url, block=None):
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
        return "\n".join(lines + [url])
    return f'#EXTINF:-1 group-title="{group}",{name}\n{url}'


def accept_candidate(candidate, seen, my_blocked, stats):
    group = _clean_group(candidate.get("group"))
    name = (candidate.get("name") or "").strip()
    url = (candidate.get("url") or "").strip()
    if not group or not name:
        stats["malformed"] += 1
        return None
    if not valid_stream_url(url):
        stats["invalid_url"] += 1
        return None
    if url in seen:
        stats["duplicate"] += 1
        return None
    if is_blocked(name, group) or any(b in name.lower() for b in my_blocked):
        stats["blocked"] += 1
        return None
    seen.add(url)
    return Entry(group, name, url, _entry_text(group, name, url, candidate.get("block")))


def playlist_stats(entries):
    groups = Counter(entry.group for entry in entries)
    radio = sum(count for group, count in groups.items() if group.startswith(RADIO_PREFIX))
    return {
        "total": len(entries),
        "tv": len(entries) - radio,
        "radio": radio,
        "groups": len(groups),
        "group_counts": dict(groups),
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
    for entry in entries:
        if entry.url in seen:
            duplicates += 1
        seen.add(entry.url)
        if not entry.group.strip() or not entry.name.strip() or not entry.text.startswith("#EXTINF"):
            malformed += 1
        if not valid_stream_url(entry.url):
            invalid_urls += 1
        if is_blocked(entry.name, entry.group):
            leaks.append(f"{entry.group}: {entry.name}")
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
    entries = [
        Entry(c["group"], c["name"], c["url"], _entry_text(c["group"], c["name"], c["url"], c["block"]))
        for c in candidates
    ]
    if not entries:
        return None
    stats = playlist_stats(entries)
    stats["malformed"] = malformed
    return stats


def fetch_text(url):
    return urllib.request.urlopen(url, timeout=90).read().decode("utf-8", "ignore")


def fetch_radio():
    request = urllib.request.Request(RADIO_URL, headers={"User-Agent": "EagleTV/1.0"})
    return json.loads(urllib.request.urlopen(request, timeout=90).read().decode("utf-8", "ignore"))


def load_my_blocked(base_dir):
    path = base_dir / "blocked.txt"
    if not path.exists():
        return []
    return [
        line.strip().lower()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def build_entries(base_dir, source_fetcher=fetch_text, radio_fetcher=fetch_radio):
    my_blocked = load_my_blocked(base_dir)
    seen = set()
    by_group = {}
    stats = Counter()

    def add(entry):
        if entry is not None:
            by_group.setdefault(entry.group, []).append(entry)
            stats["accepted"] += 1

    for forced, url in SOURCES:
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
            add(accept_candidate(candidate, seen, my_blocked, stats))
        print(f"Source {forced or 'World'}: accepted {stats['accepted'] - before}")

    # Radio: free public stations from radio-browser.info, top stations per country.
    try:
        stations = radio_fetcher()
        per_country = Counter()
        before = stats["accepted"]
        for station in stations:
            country = (station.get("country") or "").strip()
            country = {
                "The United Kingdom Of Great Britain And Northern Ireland": "UK",
                "The United States Of America": "USA",
            }.get(country, country)
            name = (station.get("name") or "").strip().replace(",", " ")
            stream = (station.get("url_resolved") or station.get("url") or "").strip()
            if not country or not name:
                stats["malformed"] += 1
                continue
            if per_country[country] >= 30:
                continue
            entry = accept_candidate(
                {"group": f"{RADIO_PREFIX}{country}", "name": f"📻 {name}", "url": stream},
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
                {"group": "My Channels", "name": name, "url": stream},
                seen,
                my_blocked,
                stats,
            ))

    order = [g for g in PRIORITY if g in by_group] + sorted(
        g for g in by_group if g not in PRIORITY
    )
    entries = []
    for group in order:
        entries.extend(by_group[group])
    return entries, stats


def render_playlist(entries):
    return "#EXTM3U\n" + "\n".join(entry.text for entry in entries) + "\n"


def build_playlist(base_dir=None, source_fetcher=fetch_text, radio_fetcher=fetch_radio,
                   absolute_floors=None):
    base_dir = Path(base_dir) if base_dir is not None else Path(__file__).resolve().parent
    output_path = base_dir / "eagle-tv.m3u"
    previous = previous_playlist_stats(output_path)

    entries, removal_stats = build_entries(base_dir, source_fetcher, radio_fetcher)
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

    print(
        "Removed before publish: "
        f"malformed={removal_stats['malformed']} "
        f"invalid_url={removal_stats['invalid_url']} "
        f"duplicate={removal_stats['duplicate']} "
        f"blocked={removal_stats['blocked']} "
        f"source_failed={removal_stats['source_failed']}"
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
    return stats


def main():
    try:
        build_playlist()
    except PlaylistValidationError:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
