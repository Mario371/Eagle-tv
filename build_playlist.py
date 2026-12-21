import urllib.request, re, os
# Eagle TV: free public channels from around the world, grouped by country.
# Geo-blocked and premium-looking channels are removed automatically.
SOURCES = [
    ("Kosovo", "https://iptv-org.github.io/iptv/countries/xk.m3u"),
    ("Albanian", "https://iptv-org.github.io/iptv/languages/sqi.m3u"),
    ("Albanian", "https://raw.githubusercontent.com/Free-TV/IPTV/master/playlists/playlist_albania.m3u8"),
    (None, "https://iptv-org.github.io/iptv/index.country.m3u"),  # whole world, group = country
]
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
def is_blocked(name):
    return bool(BLOCKED.search(name) or BEIN_BLOCKED.search(name) or GEO_BLOCKED.search(name))
my_blocked=[]
if os.path.exists("blocked.txt"):
    my_blocked=[l.strip().lower() for l in open("blocked.txt",encoding="utf-8") if l.strip() and not l.startswith("#")]
seen=set(); by_group={}
def add(group,block,stream):
    if stream in seen: return
    seen.add(stream)
    if 'group-title="' in block[0]:
        block[0]=re.sub(r'group-title="[^"]*"',f'group-title="{group}"',block[0])
    else:
        block[0]=block[0].replace("#EXTINF:-1",f'#EXTINF:-1 group-title="{group}"',1)
    by_group.setdefault(group,[]).append("\n".join(block+[stream]))
for forced,url in SOURCES:
    try:
        data=urllib.request.urlopen(url,timeout=90).read().decode("utf-8","ignore")
    except Exception as e:
        print("skip",url,e); continue
    lines=[l.strip() for l in data.splitlines() if l.strip() and not l.startswith("#EXTM3U")]
    i=0
    while i<len(lines):
        if lines[i].startswith("#EXTINF"):
            block=[lines[i]]; i+=1
            while i<len(lines) and lines[i].startswith("#"):
                block.append(lines[i]); i+=1
            if i<len(lines):
                stream=lines[i]; i+=1
                name=block[0].rsplit(",",1)[-1].strip()
                if is_blocked(name) or any(b in name.lower() for b in my_blocked):
                    continue
                m=re.search(r'group-title="([^"]*)"',block[0])
                group=forced or (m.group(1) if m and m.group(1) else "International")
                if group=="United Kingdom": group="UK"
                add(group,block,stream)
        else:
            i+=1

# --- Radio: free public stations from radio-browser.info, top stations per country ---
try:
    import json, urllib.request as _u
    req=_u.Request("https://de1.api.radio-browser.info/json/stations/search?hidebroken=true&order=clickcount&reverse=true&limit=12000",headers={"User-Agent":"EagleTV/1.0"})
    stations=json.loads(_u.urlopen(req,timeout=90).read().decode("utf-8","ignore"))
    per={}
    for st in stations:
        country=(st.get("country") or "").strip()
        country={"The United Kingdom Of Great Britain And Northern Ireland":"UK","The United States Of America":"USA"}.get(country,country)
        name=(st.get("name") or "").strip().replace(","," ")
        stream=(st.get("url_resolved") or st.get("url") or "").strip()
        if not country or not name or not stream.startswith("http"): continue
        if per.get(country,0)>=30: continue
        if is_blocked(name) or any(b in name.lower() for b in my_blocked): continue
        per[country]=per.get(country,0)+1
        add(f"📻 Radio {country}",[f'#EXTINF:-1 group-title="📻 Radio {country}"'],stream) if False else None
        # add() rewrites group-title; pass proper block
        if stream not in seen:
            seen.add(stream)
            by_group.setdefault(f"📻 Radio {country}",[]).append(f'#EXTINF:-1 group-title="📻 Radio {country}",📻 {name}\n{stream}')
    print("Radio countries:",len(per),"stations:",sum(per.values()))
except Exception as e:
    print("radio skip",e)

# Ed's own channels first
extra=[]
if os.path.exists("extra.txt"):
    for line in open("extra.txt",encoding="utf-8"):
        line=line.strip()
        if not line or line.startswith("#") or "|" not in line: continue
        name,stream=[p.strip() for p in line.split("|",1)]
        if stream and stream not in seen:
            seen.add(stream); extra.append(f'#EXTINF:-1 group-title="My Channels",{name}\n{stream}')
if extra: by_group["My Channels"]=extra
PRIORITY=["My Channels","Albanian","Kosovo","Italy","UK","Montenegro","📻 Radio Albania","📻 Radio Kosovo","📻 Radio Italy","📻 Radio UK","📻 Radio Montenegro"]
order=[g for g in PRIORITY if g in by_group]+sorted(g for g in by_group if g not in PRIORITY)
entries=[]
for g in order: entries+=by_group[g]
with open("eagle-tv.m3u","w",encoding="utf-8") as f:
    f.write("#EXTM3U\n"+"\n".join(entries)+"\n")
print(f"Wrote {len(entries)} channels in {len(order)} countries/groups")
for g in order[:10]: print(g,len(by_group[g]))
