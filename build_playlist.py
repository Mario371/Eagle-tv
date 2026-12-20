import urllib.request, re

SOURCES = [
    ("Albanian", "https://iptv-org.github.io/iptv/languages/sqi.m3u"),
    ("Kosovo", "https://iptv-org.github.io/iptv/countries/xk.m3u"),
    ("Macedonia", "https://iptv-org.github.io/iptv/countries/mk.m3u"),
    ("Italy", "https://iptv-org.github.io/iptv/countries/it.m3u"),
    ("UK", "https://iptv-org.github.io/iptv/countries/uk.m3u"),
    ("Montenegro", "https://iptv-org.github.io/iptv/countries/me.m3u"),
]

# Premium-looking and geo-blocked channels are removed automatically.
# UK geo-blocked channels are kept: they are blocked outside the UK, Ed is in the UK.
BLOCKED = re.compile(
    r"\b(Sky Cinema|Sky Sport|Sky Crime|Sky Documentaries|Sky Investigation|"
    r"Sky Serie|Sky Arte|Sky Primafila|Eurosport|Discovery Channel|"
    r"Cartoon Network|Nickelodeon|Nick Jr|Comedy Central|Zona DAZN|Disney Channel)\b",
    re.I,
)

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
                if stream in seen or BLOCKED.search(name) or ("[Geo-blocked]" in name and group != "UK"):
                    continue
                seen.add(stream)
                if 'group-title="' in block[0]:
                    block[0] = re.sub(r'group-title="[^"]*"', f'group-title="{group}"', block[0])
                else:
                    block[0] = block[0].replace("#EXTINF:-1", f'#EXTINF:-1 group-title="{group}"', 1)
                entries.append("\n".join(block + [stream]))
        else:
            i += 1

with open("eagle-tv.m3u", "w", encoding="utf-8") as f:
    f.write("#EXTM3U\n" + "\n".join(entries) + "\n")
print(f"Wrote {len(entries)} channels")
