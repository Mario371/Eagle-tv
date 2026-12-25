# Eagle TV Rewrite Plan
## Goal
Split the 526 KB monolith into a ~25 KB shell + lazy-loaded shards. First paint drops from 526 KB to ~25 KB. A full watching session lands around 130 KB instead of 550 KB.
## Phase 1 — Module extraction (Week 1)
- boot.js — theme + lite detection, plain ES5, runs before first paint
- bus.js — pub/sub event bus replacing scattered globals
- clock.js — header clock, crash-proof independence
- i18n.js — language detection + shard loader, English inlined
- player.js — hls.js wiring, recovery ladder, quality/audio/CC
- channels.js — list render, search, pin, fav, dead marks
## Phase 2 — Data sharding (Week 2)
- shards/lang-XX.json per language (sq, it, de, fr, es, tr)
- Channel playlist fetched as JSON, not inlined
- Welcome audio moved to per-language shards
## Phase 3 — Service worker (Week 3)
- Cache shell + last-used playlist for offline TV use
- Stale-while-revalidate for channel data
## Phase 4 — Virtualization (Week 4)
- Virtual scrolling for channel lists on low-end devices
## Phase 5 — Lite lifeboat (Week 5)
- lite.html untouched — ultra-simple ES5 page stays as-is
- All modules degrade gracefully when lite mode is on
## Migration
Nothing breaks mid-flight. Each phase is independently deployable.
