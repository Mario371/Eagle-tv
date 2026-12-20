import urllib.request, re

SOURCES = [
    ("Albanian", "https://iptv-org.github.io/iptv/languages/sqi.m3u"),
    ("Kosovo", "https://iptv-org.github.io/iptv/countries/xk.m3u"),
    ("Albanian", "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_albania.m3u8"),
    ("Italy", "https://iptv-org.github.io/iptv/countries/it.m3u"),
    ("UK", "https://iptv-org.github.io/iptv/countries/uk.m3u"),
    ("Montenegro", "https://iptv-org.github.io/iptv/countries/me.m3u"),
]

# Premium-looking and geo-blocked channels are removed automatically.
BLOCKED = re.compile(
    r"\b(Sky Cinema|Sky Sport|Sky Crime|Sky Documentaries|Sky Investigation|"
    r"Sky Serie|Sky Arte|Sky Primafila|Eurosport|Discovery Channel|"
    r"Cartoon Network|Nickelodeon|Nick Jr|Comedy Central|Zona DAZN|Disney Channel)\b",
    re.I,
)

# Ed's own lists (plain text files in this repo):
#   blocked.txt - one channel name per line to REMOVE (partial name is fine)
#   extra.txt   - your own channels, format:  Channel Name | https://stream-link
import os
my_blocked = []
if os.path.exists("blocked.txt"):
    my_blocked = [l.strip().lower() for l in open("blocked.txt", encoding="utf-8") if l.strip() and not l.startswith("#")]

seen, entries = set(), []
for group, url in SOURCES:
    data = urllib.request.urlopen(url, timeout=60).read().decode("utf-8", "ignore")
    lines = [l.strip() for l in data.splitlines() if l.strip() and not l.startswith("#EXTM3U")]
    i = 0
    while i < len(lines):
        if lines[i].startswith("#EXTINF"):
            block = [lines[i]]; i += 1
            while i < len(lines) and lines[i].startswith("#"):
                block.append(lines[i]); i += 1
            if i < len(lines):
                stream = lines[i]; i += 1
                name = block[0].rsplit(",", 1)[-1].strip()
                if stream in seen or BLOCKED.search(name) or "[Geo-blocked]" in name or any(b in name.lower() for b in my_blocked):
                    continue
                seen.add(stream)
                if 'group-title="' in block[0]:
                    block[0] = re.sub(r'group-title="[^"]*"', f'group-title="{group}"', block[0])
                else:
                    block[0] = block[0].replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{group}"', 1)
                entries.append("\n".join(block + [stream]))
        else:
            i += 1

if os.path.exists("extra.txt"):
    for line in open("extra.txt", encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "|" not in line:
            continue
        name, stream = [p.strip() for p in line.split("|", 1)]
        if stream and stream not in seen:
            seen.add(stream)
            entries.insert(0, f'#EXTINF:-1 group-title="My Channels",{name}\n{stream}')

with open("eagle-tv.m3u", "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n" + "\n".join(entries) + "\n")
print(f"Wrote {len(entries)} channels")
