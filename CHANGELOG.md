# Changelog

## Unreleased — feature freeze

- 🐛 Build 290 hidden favourite/search fix (Ed iPhone,
  2026-12-29: Radio Popullore missing from Radio
  Albania, search and favourites, while a shared link
  still played it; Albania showed 32 available and
  2 browser-blocked): the station was still in the
  live playlist, green-dot verified. A failed play on
  Ed's phone had marked it browser-blocked on that
  device for 7 days, and Hide broken then hid its card
  everywhere, including favourites and exact search,
  so there was no way to retry it and clear the mark.
  Hide broken now tidies only the normal
  country/category lists; favourites, recent and
  search results still show the card with its
  "Didn't play here" badge, and playing it
  successfully clears the mark as before. Main player
  only; Lite untouched.

- 📝 Build 289 Eagle Info/README wording check (Ed,
  2026-12-28: has anything changed in Eagle Info, does
  the wording change automatically?): the Eagle Info
  ticker text is fixed wording, it does not update
  itself. Checked after the PiP removal and Cast
  changes: no Picture in Picture wording remained in
  Eagle Info or the README, and Cast/Cinema wording is
  current. Fixed stale wording found: the ticker said
  18 languages in six languages (it is 19), the page
  said the playlist updates daily (it is every
  3 hours), and the README still claimed 12,800+
  channels, daily checks and a daily 05:00 rebuild —
  now thousands of channels, checks/rebuilds every
  3 hours (including System Status in all 19
  languages), green-dot wording, and Cast in More
  listed.
  Main player wording only; no behaviour changed.

- 🐛 Build 288 duplicate Cast fix (Ed, 2026-12-28:
  two casts, one in the picture and one as a button;
  Ed approved taking the one in the picture): the
  on-picture one is the browser's own native-controls
  cast/AirPlay icon, not a second Eagle button — Eagle
  has only the one Cast button, in More. The video now
  carries `controlslist="noremoteplayback"` and CSS
  hiding the native overlay-cast / wireless-picker
  icons, so only the More Cast button shows. AirPlay
  stays allowed (`x-webkit-airplay="allow"`, remote
  playback not disabled) so the More Cast picker still
  works. Main player only. Note: Safari/iOS may ignore
  the controlslist hint and CSS pseudo-elements, so
  Apple's own icon may still appear on iPhone — Ed's
  phone is the final check.

- 🐛 Build 287 volume-down never mutes fix (Ed iPhone
  and TV, 2026-12-28: volume lowers but does not mute):
  Eagle has separate sound sources (main channel,
  presenter, drums, podcast, device voice) and muting
  only the channel left the others audible; picking a
  radio station also forced unmuted/full volume, undoing
  the viewer's mute, and phone-remote volume-down
  unmuted before lowering so zero was never silent.
  Now bottom of the radio slider and remote volume-down
  to zero are a real mute, master mute follows the main
  player and silences presenter/drums/podcast/device
  voice together, and station switches keep the viewer's
  mute/volume. Main player only.

- 🐛 Build 286 stale Home Screen app fix (Ed iPhone,
  2026-12-28: reopened the Home Screen app after build
  285 and Picture in Picture was still showing): there
  is no service worker; iOS was resuming/caching the old
  page without revalidating, and the repo had no cache
  headers. New `_headers` makes Cloudflare/Netlify serve
  the player pages and manifest with
  `Cache-Control: no-cache, must-revalidate`, and the
  main player now checks the served page tag when the
  app returns to the front, reloading once if a newer
  build is live — never while a channel is playing, so
  background radio is not interrupted. One fresh open of
  the new link is still needed to leave the pre-286
  cached copy behind. Main player check; headers also
  cover Lite, remote and manifest.

- 🗑️ Build 285 Picture in Picture removed completely
  (Ed, 2026-12-28: "Can we just remove picture in
  picture completely?"): the PiP button, its handler,
  messages, translations and mini-bar hooks are gone
  from the main player, and the embed permission no
  longer grants PiP. Cast and Full Screen are
  unchanged. Main player only (Lite never had PiP).

- 🐛 Build 284 Picture in Picture follow-up (Ed iPhone,
  build 283: "could not start in this browser" with a TV
  channel playing): the tap no longer gates on
  webkitSupportsPresentationMode / pictureInPictureEnabled,
  which report false in contexts where the PiP methods still
  exist. Both APIs are now tried by method presence,
  synchronously in the tap, with same-tap fallback. Root
  cause found: iOS blocks PiP completely in Home Screen
  standalone web apps (WebKit bug 303885), and Eagle is
  standalone (manifest display:standalone +
  apple-mobile-web-app-capable), so from the Home Screen
  icon PiP can never start — the button now says plainly
  to open Eagle TV in Safari, where PiP works. Video also
  carries webkit-playsinline. Main player only.

- 🐛 Build 283 Picture in Picture fix (Ed iPhone: PiP does
  not work): the tap tried the standard PiP API first and
  never fell back to Apple's webkit presentation mode if it
  rejected, and the webkit call was made without checking
  support, so Safari could silently refuse with no message.
  On WebKit (iPhone/iPad/Safari) the webkit mode is now
  tried first, synchronously inside the tap, with the
  standard API as fallback (first choice elsewhere); radio /
  no-picture streams get a plain message instead of silence;
  a silent webkit refusal is detected and explained (keep
  the TV channel playing; iPhone Settings > General >
  Picture in Picture on); pressed state follows the real
  PiP state. Main player only (Lite has no PiP button).

- 🐛 Build 282 Cast tap fix (Ed iPhone: tap did nothing,
  no search): Cast tap was gated on the last availability
  flag, so a stale/missed AirPlay availability event made
  it silently do nothing, and one picker failing never
  fell back to the other. A tap now always tries the
  AirPlay picker when the browser has one (the picker
  itself searches), falls back to Remote Playback, shows
  "Looking for your TV…", and explains no-TV/AirPlay/Wi-Fi
  if neither opens. Video element explicitly allows
  AirPlay; media-loaded check uses the build 277 flag +
  srcObject; Cast pressed state follows the real wireless
  state. Main player only (Lite has no Cast button).
  Note: iPhone Cast is AirPlay only — the TV must support
  AirPlay, have it switched on, and share the Wi-Fi;
  Chromecast-only TVs will not appear from an iPhone.

- 📻 Shake The Radio added to Radio USA (Ed,
  2026-12-28, approved exception to the feature freeze):
  Miami/Florida community station, variety / classic
  rock / hits-pop (Pop & Hits folder, MP3 192 kbps
  stereo, CORS for Eagle's origin, token-free), checked
  live 2026-12-28. Sensimedia Dancehall added to
  Radio USA the same evening (Los Angeles dancehall/
  reggae, Reggae & Dancehall folder, MP3 192 kbps
  stereo, CORS *, token-free), checked live 2026-12-28.
  Shyrick Dancehall Radio added to Radio USA the same
  evening (St. Louis, Missouri dancehall/reggae, Reggae
  & Dancehall folder, MP3 128 kbps stereo, CORS *,
  token-free), checked live 2026-12-28.

- 🐛 Build 281 radio resume fix (Ed, phone call): radio
  paused 10+ seconds (call, lock screen, pause button,
  horoscope) now rejoins live on resume — same station
  reloaded fresh at the live edge instead of replaying
  the stale buffer while the browser sped up to catch
  up (the weird fast sound). Short pauses still resume
  from buffer. Playback rate pinned to 1 for radio.
  Main + Lite.

- 🔁 extra.txt replacement (Ed, 2026-12-28, approved
  exception to the feature freeze so Ed can upgrade
  stations himself): a country line in `extra.txt` whose
  name matches a station/channel already in that same
  country folder now replaces it — Ed's HTTPS link becomes
  the main stream (e.g. stereo over mono), the old stream
  is kept only as a backup if his link stops, and no
  duplicate entry is published. A rejected line (duplicate
  link, tokenised, blocked) or a plain-HTTP line never
  deletes/replaces a working stream; a sister station
  (talkSPORT 2) never matches. Ed's primary also stays
  primary through duplicate merging and the health check
  while it is live. Plain add/replace/delete instructions
  are now written at the top of `extra.txt` for Ed to
  read before pasting a new line. An optional trailing
  `| logo https://picture-link` field on any extra.txt
  line sets the station/channel logo/photo (HTTPS only;
  a bad/dead picture falls back to the old logo or none).

- 📝 extra.txt country filing (Ed, 2026-12-28, approved
  exception to the feature freeze so Ed can add stations
  himself): `Name | URL | Country | radio` files in that
  country's radio folder, `| tv` in its TV folder, with an
  optional category after that (`| pop`, `| news`, ...;
  missing/invalid auto-detects). A radio-only category
  implies radio, a TV-only one implies TV, and a plain
  audio link (.mp3/.aac/...) with just a country goes to
  radio. Old lines still work: `Name | URL` and
  `Name | URL | sport` stay in My Channels. Hand-typed
  country spellings join the existing folder. Power 95
  Bermuda is the worked example, now in Radio Bermuda.

- 📻 MIX 96.9 FM added to Radio Barbados (Ed,
  2026-12-28, approved exception to the feature freeze):
  Barbados pop station (Pop & Hits folder, MP3 128 kbps
  stereo, CORS *, token-free), checked live 2026-12-28.
  Radio Barbados previously had only VOB 92.9 FM and
  HOTT 95.3 FM. Mix 106 added to Radio Bermuda the same
  morning (Pop & Hits folder, MP3 160 kbps stereo,
  CORS *, token-free), checked live 2026-12-28.

- 📺 Free-TV master list added as a source behind all
  existing filters (Ed, 2026-12-27), after iptv-org so
  existing copies win. Only green-dot verified CORS
  channels publish from Free-TV — no geo/no-CORS
  country-only Free-TV entries, and unverified Free-TV
  backup copies are stripped too; VOD and non-country
  shelves (News/Business/Weather/Documentaries/Music)
  are skipped, and FAST copies are rejected by the
  clean filter as usual. Deliberate jmp2/Free-TV
  rejections no longer trip the clean-filter priority
  guard (they were failing the update job). Curated
  backups now survive duplicate merging, so LBC's MP3
  backup really publishes behind its AAC primary.

- 🚫 All jmp2.uk redirectors blocked in the builder's
  FAST filter (Ed, 2026-12-27): ~960 Pluto jmp2.uk/plu-
  channels plus Samsung TV Plus /stvp- and Roku /rok-
  copies removed, primary and backup alike, same policy
  as pluto.tv (FAST-app streams, no usable CORS for
  Eagle). Non-Pluto channels that merely had a jmp2
  copy as backup (Love Nature, Euronews English,
  ducktv) keep their real stream and logo, and Amagi
  playout channels that play openly stay.

- 📻 LBC News and Hot Hits UK added to Radio UK (Ed,
  2026-12-27, approved exception to the feature freeze):
  LBC News is Global's rolling-news station, separate
  from main LBC (News & Talk folder, AAC 48 kbps,
  CORS *, token-free); Hot Hits UK is a UK online
  Top 40/dance/R&B station (Pop & Hits folder,
  MP3 192 kbps, CORS *, token-free, song titles in
  its stream metadata). Both checked live 2026-12-27.
  Main LBC upgraded the same evening to Global's stereo
  AAC stream as primary, with the previous mono MP3 kept
  as its backup stream (curated stations can now carry
  backups, checked like primaries). Heart Colchester,
  Radio Essex and Actual Radio also added to Radio UK
  (Pop & Hits folder) the same evening; Ed's pasted
  Radio Essex link was dead (lander page, no audio), so
  the station's current Aiir stream is listed instead
  (MP3 256 kbps). Radio Dielli added to Radio Albania
  (Pop & Hits folder, MP3 128 kbps, CORS *) the same
  evening. Capital UK and Capital Anthems added to
  Radio UK (Pop & Hits folder, Global MP3 128 kbps,
  CORS *); the misfiled Capital Anthems copy under
  Radio Mexico is blocked. Big Hits Radio added to
  Radio UK (Oldies & Classics folder, MP3 128 kbps,
  CORS *) the same evening. All Hit Radio added to
  Radio UK (Pop & Hits folder, MP3, CORS *) the same
  evening. All checked live 2026-12-27.

- 📻 Radio Vala Rinore 94.7, Radio Nacional 93.6 and
  Pri Radio added (Ed, 2026-12-27, approved exception
  to the feature freeze): Vala Rinore (Pristina, Kosovo,
  pop/Top 40, Radio Kosovo, Pop & Hits folder, official
  logo, secure stream from the station's own site player,
  128 kbps MP3, CORS *, token-free; Ed's pasted HTTP link
  would be blocked by browsers inside Eagle's HTTPS page);
  Radio Nacional 93.6 (Tirana, Albania, news/talk, Radio
  Albania, station's Zeno MP3 stream) and Pri Radio
  (Tirana, pop, Radio Albania, Pop & Hits folder,
  128 kbps MP3, CORS *). All checked live 2026-12-27.
  No logos for the two Albanian stations: Nacional's
  official icon is hotlink-blocked and Pri's site is
  bot-walled, so the eagle badge shows instead of a
  broken image.

- 🐛 Build 280 screensaver fix (Ed, TV): DVD eagle moved
  too slow and shook. Motion is now time-based
  (115×86 px/s) instead of 1.7px/frame, so slow TV
  frame rates no longer crawl; logo size cached (no
  per-frame layout read), translate3d compositing,
  lighter static shadow, bounce reflects overshoot.
  Reduced-motion static and never-over-playing-TV
  behaviour unchanged.

- 🐛 Build 279 bug-hunt fixes (feature freeze, no new
  features): Serbian translations un-nested from Urdu in
  11 dictionaries (YouTube/Twitch/Podcasts/Status/Remote/
  Accessibility/Report/Share now Serbian, not English);
  Radio Sport/Kids/Faith category folders no longer show
  TV channels; Teletext digit typing no longer stolen by
  channel-number jump; Home clears stale mini player and
  B returns after Home; YouTube/Twitch switch clears old
  overlay/EPG/mini/controls; shared radio links open Radio
  tab; horoscope close restarts standby rotation and stops
  audio on every close path, wide rail no longer defaults
  to Aries; fatal error no longer unpauses a viewer-paused
  channel; LG/Samsung Back closes Settings/own/More; Stats
  hash uses grp; spoken-guide-off confirmation not cut off;
  Teletext footer labels escaped; quote-aware EXTINF name
  parsing (main+Lite, comma names/groups); own-playlist
  user exemption kept; Lite starts on HTTPS backup, Surprise
  never plays ineligible pick, search on input; remote D-pad
  LTR in RTL; builder health outage guard counts only probed
  streams, HTTPS never demoted below HTTP primary, HTTP
  backups no longer block strike-out, geo primary no longer
  mis-marked nocors, comma channel names kept, news links
  scheme-checked; stats/remote functions reject null body.

- 🚨 Build 278 urgent playback fix (Ed, iPhone): after build
  277 "all other channels won't play". iPhone/iPad now use
  native HLS instead of hls.js ManagedMediaSource (MMS
  attach/detach on switch left the next channel unable to
  start); desktop/Android/TV keep hls.js. Channel switch no
  longer nulls srcObject or calls v.load() under the new
  attach (Home still fully empties, cosy returns). Standby
  never pauses the video element. Emptied-element native
  errors are ignored as teardown artefacts. A canplay kick
  restarts playback if iOS swallowed the first play() during
  a switch (never after a user pause or during horoscope
  audio). Horoscope written card and Home cosy kept.

- 🚨 Build 277 urgent playback fix (Ed screenshot, iPhone):
  TV/radio would not play — Aastha UK selected, programme
  line shown, but cosy picture stayed and nothing started.
  Cause: build 273 trusted the `src` attribute, but hls.js
  on iPhone (ManagedMediaSource) attaches via
  `video.srcObject` with no `src` attribute, so standby
  thought nothing was loaded, paused playback on 'play'
  and kept the cosy picture up. Fix: explicit
  `__eagleMediaLoaded` flag + token set by play() at tap,
  cleared by teardownPlayer() (which also clears
  srcObject); standby/cosy/controls/poster/horoscope
  pause-resume/voice-stop all use flag-or-src-or-srcObject.
  Late 'emptied' from a previous channel can no longer
  kill the new one; Home still returns to cosy.

- ✨ Build 276 (Ed, Android report): Horoscope now opens a
  written card — sign, dates, date and the full reading —
  with sound only from its Listen button. Choosing a sign no
  longer starts audio. While horoscope audio plays, TV/radio
  pauses first (never two sounds together); stopping, ending
  or closing the card resumes the same channel if still
  loaded. Labels in 19 languages; card is keyboard/screen-
  reader accessible with Escape/Close returning focus.

- 📻 Build 275 fix: LBC guide lookup now resolves curated
  eagle.* ids and lbc/talksport/1xtra aliases, guide fetch is
  cache-busted per 3-hour rebuild, LBC slogan prefix is stripped
  from stream text, and the radio line wraps instead of
  truncating mid-word.

- 📻 On now / Now playing (Ed/Claude, 2026-12-27, build 274):
  radio footer shows one small line under the station name.
  Guide schedule wins ("On now: Paul Brand · until 12:00" for
  LBC, talkSPORT, BBC Radio 1Xtra and other radio in the 24
  country guide files — builder now matches radio entries too,
  stricter than TV so a TV channel never lends its schedule to
  a same-named station). Otherwise the stream's own song text
  ("Now playing: …", read by a small Cloudflare function with
  an Eagle-playlist allowlist, junk/ad-marker filtering and a
  64 KB cap; ~45% of Albanian/Kosovo radio sends a real song).
  No data = line hidden completely, stations look as before.
  Polls every 30s only while playing; late replies from a
  previous station are ignored. Labels in 19 languages;
  About explains song titles pass through Eagle and are not
  stored. Misfiled Brazilian "93 FM" removed from Radio
  Albania (verified live: Rádio 93 FM 93.1, Portuguese titles).

- 🏠 Home black screen fixed (Ed, 2026-12-27, build 273):
  after playing a channel, tapping Home could leave a
  black screen instead of the cosy standby picture.
  Cause: the standby check trusted `video.currentSrc`,
  which iPhone Safari can keep pointing at the old
  channel after teardown/`emptied`, so the picture
  never showed. Standby now checks the `src` attribute
  (removed synchronously on teardown; set by both
  native playback and hls.js). Claude's controls idea
  adapted with a guard: native video controls hide
  only when there is truly no source (standby/Home)
  and return on loadstart/play/playing/loadeddata, so
  a playing channel never loses fullscreen/seek and a
  late `emptied` from the previous channel cannot hide
  the new channel's controls.

- ❄️ Header snowflakes moved (Ed, 2026-12-27, build 272,
  Claude advice): festive banner snowflakes now sit to
  the right of the "Eagle TV" name and behind the banner
  text, so the name stays easy to read on phone and TV.

- 🧹 More menu polish (Ed, 2026-12-27, build 271,
  Claude advice): Less shows one ▲ only (the icon; the
  word is just "Less"); Horoscope uses the gold line
  sparkle from the news card instead of the ✨ emoji,
  with the same 46px height and gold border as News,
  Cinema and Cast; the Santa sleigh hides while More
  is open so it never runs behind Cast.

- 🧹 More menu lined up (Ed, 2026-12-27, build 270,
  Claude advice): every More item is an equal half, two
  per row, same size and border as Settings/More.
  Horoscope has its ✨ and sign-changing lives inside
  Horoscope (tap opens the sign picker; choosing a sign
  pins and plays it) — the tiny pencil button is gone.
  "Simple version for older TVs" moved into Settings
  (set once, not used daily). Less shows ▲ so it clearly
  means close. News button checked: with home-screen
  news off it still opens Teletext, and upsetting
  stories are skipped there and in Listen too.

- 🧹 Final Settings fixes (Ed, 2026-12-27, build 269,
  Claude advice): plain duplicate "News on home screen"
  line removed (switch button only); "Channel changing"
  and "Show all channels again" lined up full width with
  the other buttons; System Status full width;
  Accessibility text cut to two short sentences in 19
  languages; Santa sleigh hidden while Settings is open;
  Large text wraps with nothing cut off.

- 🧹 Shorter Settings (Ed, 2026-12-27, build 268, Claude
  advice): Language, Large text, Spoken guide, Subtitles
  and News first. Phone remote, Report or ask, About,
  System Status and Shortcuts fold behind tap-to-open
  headings. Phones hide QR codes and keyboard shortcuts.
  System Status is three totals plus updated time only.
  About is a few short lines, supervise-children said
  once. Report says a free GitHub account is needed, in
  19 languages. Stats drops the green dot (person outline
  + number only) so it cannot clash with green-dot
  channels.

- 🧹 Simpler Settings (Ed, 2026-12-27, build 267, Claude
  advice): plainer words in all 19 languages — "Channel
  changing: Stable/All", "🚫 Hide broken channels" (monkey
  gone) and "↺ Show all channels again" (clears this
  device's didn't-play marks; favourites/settings kept).
  Every Settings button is now the same width and text
  size, one per row. QR codes (Share, Report, phone
  remote) show only on TVs and computers — a phone cannot
  scan its own screen — while the links/buttons stay on
  phones.

- 🔥 Cosy picture comes alive (Ed, 2026-12-27, build 266,
  Claude advice): the news-off fireplace picture now has a
  calm animation inside it — fire flicker in the fireplace,
  snow falling outside the window panes, tree lights gently
  twinkling, all on the measured spots of the artwork so
  they stay in the picture at any size. Slow and gentle,
  never shaking, never over text or controls. Reduced-motion
  and weak-device viewers keep the still picture, and the
  plain January room gets the fire only — no snow, no tree
  lights. Pauses when the picture is not showing.

- 🧹 Duplicate prompt + YouTube tab name (Ed, 2026-12-27,
  build 265): with home-screen news off, "Select a channel"
  showed twice — above the cosy fireplace picture and again
  in gold below it. The gold line below is now hidden when
  it exactly repeats the poster's own line, so loading and
  error messages still show. The YouTube tab now visibly
  says "YouTube" instead of "Live", in the main tabs and
  the Cinema sidebar alike (the ● LIVE indicator is
  unchanged).

- 📰 News safety + Claude final check (Ed, 2026-12-27, build
  264): home-screen news is OFF for everybody by default —
  Settings switch "News on home screen" turns it on, remembered
  per device; upsetting stories are skipped in Teletext too. Builder
  flags sexual-violence/child-abuse/suicide/graphic stories in
  all 19 languages (headline + summary) and standby/Listen skip
  them; war/killed/dead/attack stay. About/Eagle Info now say
  YouTube/Twitch/own playlist are outside Eagle's list and may
  show adult material. Star and radio-control labels in 19
  languages with channel names; channel cards no longer nest a
  button inside a button role. "Live" tab renamed "YouTube",
  P101 removed from the home screen (Teletext pages keep their
  numbers), plainer broken-channel wording, and the festive
  header's small lines are bigger. News off shows a calm cosy
  fireplace picture (festive scene in season, plain cosy room
  after) with Select a channel and nothing else; Horoscope
  moved to More so it works with news off, Listen/Mute only
  appear with news.

- 🔇 Gold mute icon (Ed, 2026-12-27, build 263, Claude
  advice): the Mute button's emoji is replaced by Claude's
  drawn gold speaker-with-X — same on every phone and TV,
  matching the gear, ☰ and share dots. The icon shows the
  action: speaker+X for Mute, speaker with sound waves
  (white on the red button) for Unmute, so the state is
  clear at a glance. Labels unchanged in all 19 languages.
  The radio volume speaker is the same drawn icon too.

- 🟢 Stats without the box (Ed, 2026-12-27, build 262, Claude
  advice): Stats is no longer a button — just a centred line
  under Settings and More, green dot + person outline + number,
  no box, border or background, and it cannot catch a tap.
  Still shown only when 2 or more are watching, with
  "Watching now" read out in all 19 languages.

- 🟢 Stats person outline (Ed, 2026-12-27, build 261, Claude
  advice): the 👤 emoji is replaced by a clean person-outline
  drawing — the same on every phone and TV, matching the
  share dots and gear. Still just green dot + person + number,
  shown only when 2 or more are watching, with "Watching now"
  as its label in all 19 languages.

- ⚙️☰ Settings and More as equal halves (Ed, 2026-12-27,
  build 260, Claude advice): Settings and More now fill the
  whole row as two equal halves, edges lined up with the
  TV/Radio tabs above, same height, pill shape and border,
  small gap between the rows. Settings gets a proper gear
  (the old icon looked like brightness) and More gets three
  lines, which cannot be confused with the share dots. LIVE,
  Stats and the round share button keep a slim row below the
  halves while something plays, so the halves never shrink;
  More-open tools wrap below that, and radio share stays
  beside the star. Labels unchanged in all 19 languages.

- 🔗 Round share button (Ed, 2026-12-27, build 259, Claude
  advice adapted): the big "Share this channel" pill is gone.
  One round connected-dots share button sits next to the star
  in the radio footer, and at the end of the tools row
  (LIVE · Settings · More · share) for TV — moved, never
  duplicated. "Share this channel" stays as its label in all
  19 languages for the spoken guide. On iPhone/iPad the radio
  speaker and volume slider are hidden because iOS ignores
  web-page volume (side buttons own it); desktop, Android and
  TVs keep the slider because it works there. Phone-remote
  cursor stays blocked from Share. Bonus fix found while
  checking the 19 labels: the Serbian dictionary was nested
  inside Urdu by a missing brace, so Serbian fell back to
  English — now all 19 languages really apply.

- 🇦🇱 TV Apollon and Vizion Plus removed (Ed, 2026-12-27,
  build 258): Apollon's only stream needs a token key (403
  without it, and tokens die when changed) and Vizion Plus's
  Tring stream only allows its own website in a browser, so
  neither can honestly play in Eagle. No clean alternative
  exists for either; both are blocked by name in the builder
  so upstream copies cannot drift back in.

- 🟢👤 Stats only when 2+ watching (Ed, 2026-12-27,
  build 257, Claude advice Ed chose): the Stats button now
  shows "🟢 👤 number" — the person icon says the number
  means people without reading or relying on colour — and
  only appears when 2 or more people are watching. A lonely
  "1" or an unknown count shows nothing. Localised
  "Watching now" accessible label in all 19 languages;
  privacy unchanged.

- 🟢 Stats is just a green dot and a number (Ed, 2026-12-27,
  build 256): Ed picked the simplest example — the Stats
  button now shows only "🟢 1", the number watching now, with
  a localised "Watching now" accessible label in all 19
  languages. The five-tile panel, other numbers and labels
  are gone. Privacy unchanged: anonymous heartbeat, no
  cookies, no IP or personal data, channel name hashed.

- 📊 Stats shows only numbers (Ed, 2026-12-27, build 255):
  the Stats panel is now five big figures with tiny labels —
  watching now, this channel, TV channels, radio stations and
  countries — in all 19 languages. No sentences, no channel
  names. Privacy unchanged: anonymous heartbeat, no cookies,
  no IP or personal data, channel name hashed before sending.

- ⏰ Verified check every 3 hours (Ed, 2026-12-27, build
  254): the full playlist health check now runs with the
  3-hourly news update instead of only 05:00 daily, so dead
  channels drop and recovered ones return within hours.
  Soft-failure strikes raised 2 -> 8 (~24 hours at 3-hourly)
  so channels do not flap on one bad moment; hard-dead
  (404/410/DNS) still goes at once, badge/grace windows and
  probe-outage guards unchanged.

- 🟢 Green dot means browser-playable (Ed, 2026-12-27, build
  253): some green-dot channels still did not load — the probe
  only checked a server answered, but hls.js also needs CORS
  on the manifest, variant, segment and key. Sample of the
  verified list: 20/316 TV manifests had no usable CORS (e.g.
  Pluto via jmp2.uk). The builder now probes with Eagle's
  Origin and follows variant + segment (+ key); HLS without
  CORS is published without the green dot like geo-alive and
  counted as browser_blocked_nocors in status.json. Native
  MP3/AAC/MP4 needs no CORS and is unaffected. In the player,
  a channel that fails on a device after its backups is
  remembered there for 7 days, loses its dot and stays hidden
  while Hide failed is on (Reset channel marks clears it).

- 🌍 Hide country-only channels by country (Ed, 2026-12-27,
  build 252): geo-alive channels (alive, no green dot, may only
  play in their own country) no longer load for nothing abroad.
  By default they show only when the channel's country matches
  the viewer's likely country from the device timezone
  (Intl timeZone -> country; no GPS, location or IP lookup),
  falling back to the device language region, then the
  language's home country; unknown viewer country hides them.
  Settings switch "Show country-only channels" (all 19
  languages, remembered per device) shows them all.
  Green-dot verified channels always show; favourites, recent
  and the viewer's own playlist are never hidden. Hidden from
  browse, categories, search, guide, zap, roulette, Try-next
  and number jump. Lite gets the same logic (English button).
  Simulation on the live 9,530 list: Europe/London hides all
  262 no-dot channels (no UK country-only channels exist, so
  only green dots show); Europe/Tirane shows Albania's 2
  (Alpo TV, TV 7 Albania) and hides 260.

- 🟢 Green dot instead of "✓ Verified" (Ed, 2026-12-27, build
  251): verified-working channels now show a small green dot
  beside the channel name instead of the text badge — tidier,
  nothing over the picture. The dot carries a localised
  "Verified working" title/aria-label in all 19 languages and
  Settings About explains "A green dot means the channel is
  verified working" in all 19. Zap Stable wording updated to
  green-dot channels. Geo-alive channels still get no dot.
  Main player only; Lite never showed the badge.

- ⚡ Faster verified-only probing (build 250): two-phase
  HTTPS-only probing (backups only when the first stream is not
  live/geo, HTTP never probed since it cannot publish), 96
  workers, and duplicate-primary protection so shared backup
  streams can never fail validation and lose the whole build.

- ✅ Verified-only playlist (Ed, 2026-12-27, build 249): Ed
  clarified — fewer channels that actually work beats thousands
  loading for nothing, delete non-working completely. Every
  candidate is now probed in GitHub Actions on every build
  (parallel, 64 workers) and the published playlist contains
  ONLY: proven-working channels (live HTTPS today, or probed
  live within 8 days and not since proven dead — one timeout
  never wipes a working channel, two dead probes or one
  hard-dead 404/410/DNS sweep does) plus geo-alive channels
  (403/451: alive, may play in their own country, published
  without the ✓ badge and counted separately, never claimed
  verified). Dead, unverified, 401/429/SSL-uncertain and
  HTTP-only channels are deleted from the published playlist
  and return automatically when a later build probes them
  working. status.json now reports proven_working, geo_alive
  and unpublished_unverified counts. Collapse floors adjusted
  for the deliberate shrink; probe-outage guard publishes
  grace-state entries only if under 35% of streams answer.

- 🧹 Dead channels cleaned up properly (Ed, 2026-12-27, build
  248): the health check only probed ~625 priority channels, so
  the other ~12,100 were never checked and dead ones loaded for
  nothing. Now priority groups probe daily and every other
  channel joins a rotating sweep in GitHub Actions — a third of
  the list per day, whole playlist checked every 3 days.
  Hard-dead streams (404/410 or DNS gone, double-probed, every
  backup dead too) hide on one sweep; soft-dead (5xx, timeout,
  connection refused) hide after 2 consecutive dead sweeps
  (was 3). Geo-blocked/restricted answers (401/403/451/429)
  are never punished — they may play in their own country.
  Hidden channels return automatically when they recover.
  Live HTTPS channels earn the ✓ Verified badge in every
  country now (badge persists between sweeps), so Stable zap
  works worldwide. Probe-outage guards: a group losing over
  half its probed channels, or a sweep where under 35% of
  streams answer at all, hides nothing that run.
  Player: 2,118 HTTP-only channels (1,844 TV + 274 radio) can
  never play on the HTTPS page, so they no longer show in
  country/category/guide lists and zap, roulette and Try-next
  skip them (main + Lite). They stay in the M3U for IPTV apps
  and in favourites/recent/own playlist. No channel deleted
  from the playlist by this build; the sweep removes proven
  dead from the next daily builds.

- 🗂️ TV categories sorted properly (Ed, 2026-12-27, build
  247): same scored filing as radio build 246. iptv-org's raw
  29 folders (486 channels in several at once, 1,128 untagged,
  English-only labels) become one primary folder per channel:
  Sport, News, Movies, Series, Kids & Family, Music,
  Documentary, Faith, Comedy, Lifestyle, Culture & Education,
  Business, Weather, Classic, Shopping, Entertainment and
  More TV, labels in all 19 languages, Sport first. Weak
  upstream tags lose to a clear name (MTV and visual-radio TV
  to Music, Gospel to Faith); untagged Polsat Sport and ABC
  News Albania file correctly; South Park stays out of Kids.
  Movies split by language (Ed): a folder for every language
  present, even one channel — Movies · English (107),
  India (44), Português, Español, Русский, Français, فارسی,
  Italiano and every smaller language, own language first,
  unknown/International in Movies · Other. Music stays
  together whatever the language. Category folders show
  HTTPS channels only (HTTP is browser-blocked here, same as
  radio); country lists are unchanged and no channel was
  lost (12,766 before and after). Curated TV additions
  (extra.txt optional third field) must carry a valid folder
  or it is auto-detected from the name, so future channels
  land in the right folder automatically. Adult filter
  unchanged.

- 🗂️ Radio categories sorted properly (Ed, 2026-12-27, build
  246): builder categorisation is now scored (exact tag strong,
  keyword-in-tag weaker, name strong) instead of first-match,
  so one incidental tag no longer misfiles a station. Sport
  must clearly win over news/talk; "public radio" no longer
  puts Heart/Gold in News & Talk and BBC World Service leaves
  Folk & World. New 🪩 Disco & Funk folder; Dance renamed
  House, Dance & Electronic; Reggae renamed Reggae &
  Dancehall (reggaeton stays Latin, never reggae). 571 radio
  stations re-filed, none lost. Curated additions must carry
  a valid category folder or it is auto-detected from the
  name/tags, so future stations land in the right folder
  automatically on every rebuild.

- 📻 talkSPORT + talkSPORT 2 radio added (Ed, 2026-12-27):
  the link Ed pasted was the talkSPORT TV channel on LG
  Channels via Wurl, already dead (404). talkSPORT TV only
  lives inside FAST apps (Samsung/LG/Rakuten/Roku) and on
  YouTube, with no free public stream, so no TV replacement
  was added. Instead both UK radio stations join Radio UK
  (35 → 37) via News Broadcasting's own token-free AAC
  streams, audio checked live, permanent curated entries.
  The misfiled tokenised "Talksport" copy in Radio Uganda
  is removed and blocked permanently in the builder. The
  clean filter now also rejects *.wurl.com and
  *.transmit.live (Wurl FAST delivery, same as the already
  rejected wurl.tv), removing 45 FAST-scraper entries
  including the dead talkSPORT/TalkTV TV copies; total
  12,808 → 12,764.

- 🛟 Buffer cushion (build 245, Ed asked 2026-12-27): radio
  and TV now play about a minute behind live, like Global
  Player, so a weak connection has a reserve before it can
  cut out. HLS (TV + HLS radio) starts ~55 seconds behind the
  live edge where the stream's window allows (short windows
  fall back towards live) and buffers 60–90 seconds ahead;
  no extra start wait, because that minute already exists on
  the server and downloads in seconds. Native HLS (iPhone)
  steps back into the same cushion once at start. Catch-up
  returns to the cushion point, not the raw edge, and playback
  never speeds up to eat the reserve. Honest limit: plain
  MP3/AAC radio cannot seek back in a live stream, so it
  preloads as much as browser/server allow and starts at
  once rather than waiting a silent minute. Weak-device
  tier keeps its small buffers; Lite untouched.

- 📻 KISS UK + BBC Radio 1Xtra added (Ed, 2026-12-26):
  both free UK stations were missing from Radio UK. KISS
  (the old Kiss 100, not Kenya's Kiss 100) joins via Bauer's
  token-free MP3 stream (112 kbps, checked live); BBC Radio
  1Xtra via the BBC's free 320k HLS audio (CORS *, segments
  checked live). Both are permanent curated entries, so they
  survive every daily rebuild. KISSTORY was deliberately not
  added: its stream only works with a special key that can
  stop working at any time. Radio UK 33 → 35.

- 📂 Single stream link loads as one channel (build 244, Ed
  pasted a Bluesky .m3u8 2026-12-26): some pasted links are
  one channel's HLS stream, not a channel list, and found
  0 channels. Now a stream manifest (EXT-X-STREAM-INF /
  TARGETDURATION / segments) loads as one channel in
  My Channels, named from the link (e.g. Bluesky Live),
  playing through the normal HLS path. A direct .m3u8 link
  that blocks reading (CORS) is still added as one channel
  to try, with a plain note it may not play. Channel lists
  unchanged. Also: a channel-list link the site blocks
  (no CORS, e.g. apsattv) is fetched once through Eagle's
  own function (https only, private/local/metadata hosts
  blocked, 5 MB cap, must look like M3U, link not stored);
  direct loading is tried first and the success message
  says when Eagle fetched it. Drawer privacy wording
  updated honestly. Main player only; Lite untouched.

- 📂 Own playlist Load always answers (build 243, Ed reported
  2026-12-26): pressing Load my link could look like nothing
  happened — empty/invalid links were silent and errors only
  showed far from the drawer. Now every press answers in the
  drawer: loading, success with channel count, or a plain
  reason (paste a full link, web page not a playlist, no
  channels found, site blocked reading it/CORS, http:// link
  blocked by the browser, error code, or timeout), with
  Eagle channels unchanged on failure. Pasted forms are
  tidied: missing https://, quotes/text around the link, and
  GitHub blob page links become the raw playlist link;
  http:// links try their https:// version. Enter in the
  box loads too. Playlist still stays on the device, not
  uploaded. Main player only; Lite untouched.

- 🛡️ Child safety, no adult channels (build 242, Ed asked
  2026-12-26): the daily builder now hard-filters adult
  channels by name in English and the other Eagle languages,
  and drops anything iptv-org categorises as adult/xxx even
  with an innocent name. Removed from the list now: Pluto TV
  Adult Animation, Music Box Sexy and Sex Sound Radio.
  Adult-contemporary music (Stingray Pop Adult) and false
  friends (La Sexta, Sky News Extra, hardcore dance radio)
  stay. Settings About and Eagle Info say in all 19
  languages: no adult channels, parents please supervise —
  normal channels may show late-night films. No warning
  popups. Lite benefits from the same cleaned playlist.

- 📺 Guide inside the country (build 241, Ed asked
  2026-12-26): Guide is out of More. Opening a TV country's
  channels now shows a 📺 Guide button at the top of that
  country's list, opening that country's guide directly —
  no going to More as an extra step. Shown only for the 24
  countries with guide data, so there is never a dead
  button; radio countries and Categories have none. The G
  shortcut and the Cinema sidebar Guide still open the
  guide for the channel playing. Button label in all 19
  languages. Main player only; Lite untouched.

- 📺 Guide opens on your channel's country (build 240, Ed
  reported 2026-12-26): pressing Guide while on a UK channel
  or LBC radio showed the Albanian guide, because the guide
  fell back to pinned/last-watched country. Now it opens on
  the current channel's country first (radio too), then the
  country being browsed, last watched, pinned/own country,
  then UK — Albanian is never forced. A country dropdown
  inside the guide switches between all 24 guide countries,
  with country names and labels in the UI language; a
  current country with no guide data says so plainly and
  still lets you switch. Main player only; Lite has no
  guide and is untouched.

- 📰 Standby headline time removed (build 239, Ed asked
  2026-12-26): the standby news source line now shows the
  source name only (e.g. AL JAZEERA), with no time after it.
  Teletext pages keep their times. Main player only; Lite
  untouched.

- 🦅 No eagle over the picture (build 238, Ed asked
  2026-12-26): the red eagle overlay is removed everywhere
  over picture/content — TV, radio, standby/news (clock
  uncovered), YouTube/Twitch, fullscreen and Cinema. The
  eagle stays in the header, the radio station badge, the
  standby poster, screensaver, lock-screen artwork, favicon
  and install icons. Dead overlay CSS/JS removed. Main
  player only; Lite had no overlay and is untouched.

- 🦅 Eagle head in the radio badge (build 237, Ed asked
  2026-12-26): in radio mode the red eagle head moves from
  the top-right of the picture into the round station badge
  next to the station name, replacing the generic radio
  image. A station's own logo still shows there when it has
  one. TV mode keeps the eagle overlay on the picture as
  before. Main player only; Lite untouched.

- 🦅 Red eagle logo, background removed (build 236, Ed asked
  2026-12-26): Ed supplied the eagle with its background
  removed; the same artwork was extracted cleanly at high
  resolution as a transparent logo (no navy square, no white
  halo, stray mark gone). It now shows on the picture
  overlay, standby poster, header, Cinema sidebar,
  screensaver, lock-screen artwork, favicon and install
  icons, plus Lite and the phone remote. Main player, Lite
  and remote; playlist untouched.

- ❄️ Snow outside the windows (build 235, Ed asked
  2026-12-26): gentle snow now falls outside the windows in
  the radio artwork — the small centre window behind the tree
  and the three big right-hand panes — clipped inside each
  pane so flakes never drift over the room or controls.
  Same calm rules as the fire and tree lights: pauses when
  radio pauses or the page hides, off for reduced-motion and
  weak-device lite tier. No buttons or settings. Main
  player; Lite untouched.

- 🔥 Living fireplace and tree lights (build 234, Ed asked
  2026-12-26): the fire in the radio artwork now flickers
  gently and the Christmas tree lights twinkle softly, both
  anchored to the artwork itself so they stay in place at
  phone and TV sizes and crops. Calm and subtle, inside the
  picture only, pauses when radio pauses or the page hides,
  off for reduced-motion and weak-device lite tier. No
  buttons or settings. Main player; Lite untouched.

- 🌴 Reggae radio section (build 233, Ed asked
  2026-12-26): Radio → Categories now has its own Reggae
  section (label in all 19 languages), instead of reggae
  stations being scattered through Folk & World, Chill,
  Hip-Hop and Rock. The builder now recognises true reggae
  by name or by reggae-family tags being at least half a
  station's tags — reggaeton never counts, and a lone
  reggae tag on an eclectic station does not pull it in —
  so the section survives every daily rebuild. Eighteen
  top healthy HTTPS reggae stations from Radio Browser
  (each probed live, in their own country groups) join
  the curated extra-radio list, giving 33 stations in the
  section today. Country listings unchanged; other
  categories preserved. Main player; Lite untouched.

- 📻 Radio Shkodra added to Radio Albania (Ed asked,
  2026-12-26): RTSH's Shkodra radio was in neither Eagle
  nor Radio Browser. Its free public HLS stream on the
  RTSH OTT CDN (no token, checked playing live) joins the
  builder's curated extra-radio list, so it survives every
  daily rebuild, and it is in the live playlist now.
  Search Shkodra in Radio. Radio Ulqini was checked the
  same day — FM and social pages only, no public stream
  anywhere — so it was not added rather than adding a
  dead entry. Main and Lite both get Shkodra via the
  shared playlist; nothing else changed.

- 📻 LBC radio added to Radio UK (Ed asked, 2026-12-26):
  LBC is free to listen to in the UK, but Radio Browser
  only lists it over plain HTTP, which browsers block on
  the HTTPS player, so it never made the list. The builder
  now carries a small curated extra-radio list with LBC's
  verified free HTTPS stream, added on every daily rebuild
  (dedupe keeps exactly one copy), and it is in the live
  playlist now. Search LBC in Radio. Main and Lite both
  get it via the shared playlist; nothing else changed.

- ⚡ News language switch speed (build 232): Ed reported the
  news held too long after changing language in Settings.
  The shard fetch now starts the moment the language changes
  (it used to wait for the full-page translate walk), a
  non-English shard renders as soon as it lands instead of
  also waiting for the bigger English shard (Horoscope/
  Football merge in the background), shards are cached in
  page memory for 15 minutes and deduped so switching back
  is instant, the old language's headline leaves the screen
  at once (unless Listen is reading it), and a slower older
  fetch can no longer overwrite a newer switch. Main only;
  Lite untouched.

- 📊 Stats fix (build 231): heartbeat now always goes to
  the main Cloudflare address, so Stats works from the
  backup hosts too (Ed's phone was on GitHub Pages,
  where /api/stats does not exist).

- 📊 Stats button (build 230): small button in the player
  shows how many are watching this channel now and Eagle
  TV in total, via a Cloudflare Pages Function heartbeat.
  No cookies, no IP addresses or personal data stored —
  random id in page memory, channel name hashed, entries
  expire in 75 seconds. Counts are approximate per
  Cloudflare location. Remote-focusable, 19 languages.
  Main only; Lite untouched.

- 🇷🇸 Serbian, 19th language (build 228): full UI and
  phone-remote translation (Latin script), auto-detected
  from the device with manual picker (Srpski), Serbia
  channels first, Serbian news (Blic, Danas, B92 plus
  Sport/Biznis/Tehnologija/Kultura sections) and free
  presenters sr-RS Sophie/Nicholas with Serbian speech
  preparation. Eagle Info/About now say 19 languages.
  Main only; Lite untouched.

- 🎧 Continuous quiet drums (build 227): Ed asked Claude,
  who advised against build 226's fade to silence (it draws
  attention and could sound like the news ended). Same
  original drums melody, now a seamless 14s loop with the
  last 2s crossfaded into the first 2s — continuous, no
  silence gap, no hard cut. Low steady level in the player
  (50%, ducking to 20% under the presenter, who stays
  full), fading out once only when the bulletin stops.
  No slider. Main only; Lite untouched.

- 🎧 Softer drums loop (build 226): Ed asked for the
  standby/Listen drums to fade slowly to silence and back
  instead of cutting at the loop point, and a bit softer.
  Same exact drums MP3, now with a 2.5s fade-in and 2.5s
  fade-out baked in and level lowered (player 65% → 55%,
  ducking to ~25% under the presenter, who stays full).
  No slider. Main only; Lite untouched.

- ℹ️ Eagle Info + About, 18 languages (build 225): final
  wording pass after Urdu and Report-or-ask. The Eagle Info
  ticker now rotates short phrases in all 18 languages:
  free with no account, 18 languages auto from the device
  (change in Settings), own-country channels first, Listen
  presenters in your language, phone remote, Share Eagle
  TV, spoken guide/large text/subtitles, and Report or ask
  in Settings — no repeats or walls of text. Settings About
  says the same concisely in each language. Lite untouched.

- 🐞 Report or ask (build 224): Ed approved extending the
  Report panel. Settings now offers Problem / Question /
  Request choice buttons in all 18 languages; the tappable
  GitHub link and the TV QR code follow the choice live, so
  the QR always encodes the chosen prefilled form
  ([Problem]/[Question]/[Request] title prefixes with
  matching body prompts, coarse device + playlist version
  only). Public-on-GitHub warning kept, nothing auto-sent,
  phone-remote cursor still blocked inside Settings. Lite
  untouched.

- 🌍 Urdu, 18th language (build 223): Ed approved Urdu
  after Polish. Full Urdu UI in the main player and phone
  remote (every translation key, parity-checked vs English),
  auto-detected from the device language and pickable in
  Settings (اردو), right-to-left like Arabic (letter-spacing
  off so letters join; video, ticker scroll and phone
  cursor stay physical LTR); Pakistani channels sorted top
  via device region (ur→PK). Urdu news shard
  (shards/news-ur.json) from BBC اردو, DW اردو and جیو اردو
  with کھیل/کاروبار/ٹیکنالوجی/ثقافت sections, presenters
  ur-PK-UzmaNeural (female) and ur-PK-AsadNeural (male),
  verified in Microsoft's live edge voice list, and Urdu
  speech prep. Lite untouched. NOTE: workflow git-add lines
  still need shards/news-ur.json added (browser edit) so the
  shard persists between Actions runs.

- 🌍 Polish, 17th language (build 222): Ed approved Polish
  after Portuguese. Full Polish UI in the main player and
  phone remote (every translation key, parity-checked vs
  English), auto-detected from the device language and
  pickable in Settings (Polski), left-to-right; Polish
  channels sorted top via device region (pl→PL). Polish
  news shard (shards/news-pl.json) from TVN24, Polsat News
  and DW Polski with Sport/Biznes/Technologia/Kultura
  sections, presenters pl-PL-ZofiaNeural (female) and
  pl-PL-MarekNeural (male), verified in Microsoft's live
  edge voice list, and Polish speech prep. Lite untouched.
  NOTE: workflow git-add lines still need
  shards/news-pl.json added (browser edit) so the shard
  persists between Actions runs.

- 🌍 Portuguese, 16th language (build 221): Ed approved
  Portuguese after Hindi. Full European Portuguese UI in the
  main player and phone remote (every translation key,
  parity-checked vs English), auto-detected from the device
  language and pickable in Settings (Português),
  left-to-right; Portuguese channels sorted top via device
  region (pt→PT). Portuguese news shard
  (shards/news-pt.json) from RTP Notícias, DW Português and
  Euronews português with Desporto/Economia/Tecnologia/
  Cultura sections, presenters pt-PT-RaquelNeural (female)
  and pt-PT-DuarteNeural (male), verified in Microsoft's
  live edge voice list, and Portuguese speech prep. Lite
  untouched. NOTE: workflow git-add lines still need
  shards/news-pt.json added (browser edit) so the shard
  persists between Actions runs.

- 🌍 Hindi, 15th language (build 220): Ed approved Hindi
  after Japanese. Full Hindi UI in the main player and phone
  remote (every translation key, parity-checked vs English),
  auto-detected from the device language and pickable in
  Settings (हिन्दी), left-to-right; Indian channels sorted
  top via device region (hi→IN). Hindi news shard
  (shards/news-hi.json) from BBC हिन्दी, DW हिन्दी and
  आज तक with खेल/व्यवसाय/तकनीक/संस्कृति sections,
  presenters hi-IN-SwaraNeural (female) and
  hi-IN-MadhurNeural (male), verified in Microsoft's live
  edge voice list, and Hindi speech prep. Lite untouched.
  NOTE: workflow git-add lines still need
  shards/news-hi.json added (browser edit) so the shard
  persists between Actions runs.

- 🌍 Japanese, 14th language (build 219): Ed approved
  Japanese after Chinese. Full Japanese UI in the main
  player and phone remote (every translation key,
  parity-checked vs English), auto-detected from the device
  language and pickable in Settings (日本語), left-to-right;
  Japanese channels sorted top via device region (ja→JP).
  Japanese news shard (shards/news-ja.json) from
  NHKニュース, BBCニュース日本語 and 朝日新聞 with
  スポーツ/経済/テクノロジー/文化 sections, presenters
  ja-JP-NanamiNeural (female) and ja-JP-KeitaNeural (male),
  verified in Microsoft's live edge voice list, and Japanese
  speech prep. Lite untouched. NOTE: workflow git-add lines
  still need shards/news-ja.json added (browser edit) so the
  shard persists between Actions runs.

- 🌍 Chinese Simplified, 13th language (build 218): Ed
  approved Chinese after Belarusian. Full Simplified Chinese
  UI in the main player and phone remote (every translation
  key, parity-checked vs English), auto-detected from the
  device language and pickable in Settings (中文（简体）),
  left-to-right; Chinese channels sorted top via device
  region (zh→CN). Chinese news shard (shards/news-zh.json)
  from BBC中文, 德国之声中文 and 自由亚洲电台 with
  体育/经济/科技/文化 sections, presenters
  zh-CN-XiaoxiaoNeural (female) and zh-CN-YunxiNeural
  (male), verified in Microsoft's live edge voice list, and
  Chinese speech prep (percent spoken first, 百分之…). Lite
  untouched. NOTE: workflow git-add lines still need
  shards/news-zh.json added (browser edit) so the shard
  persists between Actions runs.

- 🌍 Belarusian, 12th language (build 217): Ed approved
  Belarusian after Ukrainian. Full Belarusian UI in the main
  player and phone remote (every translation key,
  parity-checked vs English), auto-detected from the device
  language and pickable in Settings (Беларуская),
  left-to-right; Belarusian channels sorted top via device
  region (be→BY added). Belarusian news shard
  (shards/news-be.json) from Радыё Свабода, Наша Ніва and
  Белсат with Спорт/Эканоміка/Тэхналогіі/Культура sections
  and Belarusian speech prep. Honest presenter note:
  Microsoft's free edge-tts voice list has NO Belarusian
  (be-BY) voice at all, so no presenter MP3s are faked with
  a neighbouring language — Listen uses the device voice
  where available; spoken guide be-BY, subtitles prefer
  Belarusian. Lite untouched. NOTE: workflow git-add lines
  still need shards/news-be.json added (browser edit) so the
  shard persists between Actions runs.

- 🌍 Ukrainian, 11th language (build 216): Ed approved
  Ukrainian after Romanian. Full Ukrainian UI in the main
  player and phone remote (every translation key,
  parity-checked vs English), auto-detected from the device
  language and pickable in Settings (Українська),
  left-to-right; Ukrainian channels already sorted top via
  device region. Ukrainian news shard (shards/news-uk.json)
  from BBC News Україна, DW українською and Укрінформ with
  Спорт/Економіка/Технології/Культура sections, free edge-tts
  presenters Polina (female) and Ostap (male), Ukrainian
  speech prep. Spoken guide uk-UA, subtitles prefer
  Ukrainian. Lite untouched. NOTE: workflow git-add lines
  still need shards/news-uk.json added (browser edit) so the
  shard persists between Actions runs.

- 🌍 Romanian, 10th language (build 215): Ed approved Romanian
  after Russian. Full Romanian UI in the main player and phone
  remote (every translation key, parity-checked vs English),
  auto-detected from the device language and pickable in
  Settings (Română), left-to-right; Romanian channels already
  sorted top via device region. Romanian news shard
  (shards/news-ro.json) from Digi24, HotNews and Euronews
  România with Sport/Economie/Tehnologie/Cultură sections,
  free edge-tts presenters Alina (female) and Emil (male),
  Romanian speech prep. Spoken guide ro-RO, subtitles prefer
  Romanian. Lite untouched. NOTE: workflow git-add lines still
  need shards/news-ro.json added (browser edit) so the shard
  persists between Actions runs.

- 🌍 Russian, 9th language (build 214): Ed asked about Russian
  after Arabic. Full Russian UI in the main player and phone
  remote (every translation key, parity-checked vs English),
  auto-detected from the device language and pickable in
  Settings (Русский), left-to-right; Russian channels already
  sorted top via device region. Russian news shard
  (shards/news-ru.json) from BBC Russian, DW Russian and
  Meduza with Sport/Economy/Technology/Culture sections,
  free edge-tts presenters Svetlana (female) and Dmitry
  (male), Russian speech prep. Spoken guide ru-RU, subtitles
  prefer Russian. Lite untouched. NOTE: workflow git-add
  lines still need shards/news-ru.json added (browser edit)
  so the shard persists between Actions runs.

- 📤 Share Eagle TV (build 213): Ed spotted he could share a
  channel but not Eagle TV itself. Settings now has Share
  Eagle TV in all 8 languages (Arabic RTL included); tapping
  it opens options: labelled QR code to scan (distinct from
  phone-remote/report QRs), Copy link, Share via apps
  (native share sheet for WhatsApp/messages, copy fallback),
  and readable eagle-tv.pages.dev link text. Shares the clean
  main link only, never ?new= or a channel. Channel share
  unchanged; phone-remote cursor blocked. Lite untouched.

- 🔒 Licence protection (build 212): Ed chose keep public,
  protect licence. Repo and site stay public and free to watch;
  LICENSE is now all-rights-reserved for Eagle TV from
  26 December 2026 (personal viewing/playlist use permitted,
  copying/modifying/redistributing/reselling code, design,
  name or logo needs written permission). Earlier MIT versions
  remain MIT — not revoked. Streams/logos belong to owners,
  third-party notices (hls.js) preserved. Short © notice in
  Settings About in all 8 languages. Lite untouched.

- 🌍 Arabic, 8th language (build 211): Ed asked about someone
  from Arabia — Saudi channels already sorted top, but the
  writing was English. Full Arabic UI in the main player and
  phone remote (every translation key, no English gaps except
  proper names), auto-detected from the device language and
  pickable in Settings (العربية), with right-to-left layout:
  Arabic letter-spacing removed so letters join, video /
  Eagle Info ticker scroll / snow / phone cursor kept
  physical LTR. Arabic news shard (Al Jazeera, BBC Arabic,
  France 24 Arabic + sport/business/technology/culture
  sections) with free edge-tts presenters ar-SA-ZariyahNeural
  (female) and ar-SA-HamedNeural (male) and Arabic speech
  prep; audio appears after the next 3-hourly build, English
  news is the fallback until then. Spoken guide and
  subtitles-always-on prefer Arabic. Report panel Arabic;
  GitHub template stays English. Lite untouched.

- 🐞 Report a problem (build 210): Ed asked how visitors can
  report problems; Claude suggested a Google Form, but Ed has
  no Google account in use, so it goes to GitHub instead.
  Settings gains a Report a problem panel (7 languages) with
  a QR code and a tappable button + short readable link
  (github.com/Mario371/Eagle-tv/issues), both opening a
  prefilled GitHub new-issue form: what-went-wrong choices to
  delete, channel, what happened, coarse device type +
  browser family only (no personal data, IP or location) and
  playlist version when known. Nothing is sent automatically
  — the visitor edits and presses Submit on GitHub — and the
  panel warns reports are public and not to include names,
  passwords or contact details. The QR is clearly labelled
  "For TV only … not the phone-remote QR code above": on a
  phone the button is tapped directly, no scanning your own
  phone. The local QR generator now covers versions 1-20
  (was 1-6) so the longer prefilled URL fits; versions 1-6
  are unchanged, and generated codes were verified by
  decoding them in tests. The phone-remote cursor cannot
  activate the report link (inside Settings, outside link).
  Lite untouched.

- 💬 Subtitles always on (build 209): Ed asked about deaf
  viewers. Honest answer: sign language comes from the
  broadcaster, Eagle cannot add an interpreter — said in
  Settings in 7 languages. New switch in Settings ->
  Accessibility, OFF by default, sharing the remembered CC
  preference: when on, subtitles turn themselves on on every
  channel/video that provides them, viewer's language first
  (else first track), reapplied on zap, backup stream and
  late-arriving tracks. Pressing CC turns them off for that
  channel only; the next channel gets them again. Headlines
  and Teletext already give deaf viewers the news in writing.
  Lite untouched.

- ♿ Spoken guide + Large text (build 208): from Claude's
  accessibility review, Ed approved both, optional and OFF by
  default, per device, 7 languages. A tidy “🔊 Spoken guide”
  button under the picture is the first focus on TV/keyboard
  load, so a blind person's first OK turns it on and it speaks
  its confirmation (browsers block sound before the first press,
  so it cannot announce itself first — said honestly in
  Settings). On a phone it is a real named button for
  VoiceOver/TalkBack. It hides once the guide is on, or after
  the first tab/channel use (remembered; returning viewers with
  history never see it), and Settings always has both switches.
  When on, the device voice speaks the focused button/channel
  and Loading / Playing / “This channel isn't working”
  (debounced, previous speech cancelled; V repeats, X stops,
  Mute stops; no-TTS browsers get an honest message).
  Presenters unchanged, nothing speaks on first open. Large
  text enlarges UI writing with wrapping (no cut-off) and
  selection gets a filled gold background plus outline. Lite
  untouched.

- 👋 First-visit hint + clearer Simple wording (build 207):
  from Claude's first-time-visitor review, Ed approved two
  small things only (no auto-open TV, Twitch/YouTube stay as
  equal tabs). A one-line “Press TV to choose a channel” hint
  (7 languages) shows below the picture on first visit only,
  until the first tab/channel use, then never again
  (localStorage; returning viewers with recent history and
  shared #channel= links never see it). Nothing pressed/open
  at start preserved. Everywhere the main player said Lite it
  now says “Simple version for older TVs” (7 languages):
  More button, banner with link still to lite.html, toggle
  messages and Eagle Info ticker. Lite page itself untouched.

- 📱 Phone remote safety batch (build 206): from Claude's review,
  Ed approved. Pairing now needs “Allow this phone?” Yes/No on
  the TV (No focused by default, 60 seconds = No; phone shows
  waiting/denied/busy in 7 languages). One phone at a time;
  Settings shows Phone connected with Disconnect. TV accepts
  only an allowlist of remote commands, clamps cursor/scroll/seek
  numbers, caps search text at 120 plain-text characters. The
  phone cursor/OK cannot activate own-playlist upload/paste,
  settings changes, share/install or outside links/support.
  TV sends seekable state; phone greys out ±10s on live/
  non-seekable (honest toast remains as backstop). Lite untouched.

- 📱 Phone remote full screen + ±10s (build 205): Ed playing
  YouTube could not press its fullscreen/fast-forward with the
  Eagle pointer (cross-origin iframe — no page can click inside
  it); normal TV remote could. Phone remote now has ⏪ −10s,
  ⛶ Full screen and +10s ⏩ buttons (labels/note in 7 languages).
  TV fullscreens the player container (YouTube/Twitch/TV/radio);
  native fullscreen needs a gesture on the TV, so if the browser
  refuses a phone command it falls back to CSS full screen
  (player fills TV, sides/ticker hidden, cursor still above,
  Back leaves it first). YouTube seek/play-pause/mute/volume go
  through its official IFrame API (enablejsapi=1 already set),
  currentTime tracked while paired, rapid ±10s presses stack.
  Twitch/live seek is an honest on-screen message, not a fake
  jump; recordings/podcasts seek the media element. Clicking the
  picture with the pointer now toggles play/pause and never
  focuses the iframe, so keys cannot get trapped inside
  YouTube/Twitch. Lite untouched.

- 📱 Phone remote links + QR (build 204): Settings > Phone
  remote now shows both links as readable text (TV:
  eagle-tv.pages.dev, phone: eagle-tv.pages.dev/remote.html)
  plus a locally generated QR code (no external service).
  Before starting it opens the remote page; after Start it
  encodes remote.html?code=NNNNNN, so scanning with the phone
  camera opens the remote with the code prefilled and connects
  automatically. Panel labels in all 7 languages. Remote
  cursor is now a smaller plain gold arrow (34px) with the
  round circle/glow ring removed, still clearly visible.
  Lite untouched.

- 📱 Phone remote search routing (build 203): Ed typing on the
  phone for YouTube saw only 'Clear search' in the side rail, no
  Search button — phone search filled the main channel box,
  which hid the YouTube/Twitch search box. Phone remote now has
  a clear 🔍 Search button (keyboard Enter/Search key too), and
  the TV routes the text to the open tab: YouTube search +
  results when YouTube is open, Twitch likewise, otherwise main
  channel search. Cinema rail search input shrinks so the
  Search button stays visible/reachable on one row. Lite
  untouched.

- 📱 Phone remote stabilise (build 202): Ed's cursor showed and
  moved but felt shaky. Air mouse now low-pass filtered (EMA
  alpha 0.25), tremor deadzone, sensitivity 24→18px/degree;
  touchpad deltas smoothed (alpha 0.35, residual flushed on
  lift). TV cursor no longer jumps per network packet: packets
  move a target, displayed cursor glides to it via
  requestAnimationFrame lerp (transform), packets coalesce per
  frame, click/scroll act at the target so no action lag.
  Simulated jitter SD down ~71%. Lite untouched.

- 📱 Phone remote cursor/air-mouse fix (build 201): Ed paired,
  arrows worked, but no cursor showed and air mouse did nothing.
  Root cause: the snow-behind-content `body>*:not(…)` rule
  out-specified the cursor's `position:fixed`, leaving it in page
  flow. Cursor now appends to `<html>`, is excluded from that
  rule, is big gold with a ring, z-index max, appears centre
  screen on pairing and on any touchpad/air/click/scroll, stays
  15s. Touchpad drag amplified with acceleration, faster pump,
  coalescing keeps accumulated delta. Air mouse calibrates to
  current pose, sensitivity up, wrap-safe, live phone status
  (waiting permission / moving / no sensor data after 3s) with
  'point phone at TV and move your wrist'. Lite untouched.

- 📱 Phone remote (build 200): Settings > Phone remote shows a
  6-digit pairing code (5 min); phone opens remote.html and pairs.
  Arrows/OK/Back/Home/CH±/volume/mute/play-pause, phone-keyboard
  search, touchpad cursor (drag/tap-click/flick-scroll) and air
  mouse (DeviceOrientation, iOS permission). Relay via free
  PubNub demo pub/sub (Pages Function cache relay in
  functions/api/remote.js proved not shared across isolates
  live, kept unused; KV binding would be the upgrade). No
  payment, no dashboard tap. Normal TV remote untouched;
  Lite untouched.

- 🖱️ Magic Remote wheel, third approach + focus trap (build
  199): Ed's LG wheel still did nothing (builds 197/198), and
  ArrowUp could escape to the TV browser address bar / strand
  him mid-list unable to get back to the first channel. The LG
  browser wheel apparently only scrolls the main document, so
  Cinema's document is scrollable again via a tall invisible
  spacer (height synced to the right rail's scroll range),
  while the centre stage (header/player/tools), left menu and
  right rail are all position:fixed — nothing visually moves
  except the rail list, preserving the build 193 lock. Window
  scrollY and rail scrollTop sync both ways with a loop guard;
  the wheel handler no longer preventDefaults in Cinema (JS
  routing is only a fallback if nothing moved within ~60ms),
  and Settings/News/Guide keep their own scroll with the rail
  sync paused while open. No visible document scrollbar;
  phone/fullscreen/ticker untouched; playing a channel no
  longer scrolls the document (which would yank the rail to
  the top). Focus trap: Cinema starts with focus inside the
  page, first arrow lands on the first rail/menu item, Up/Down
  walk sequentially through rail/menu/panel items (pin/
  favourite skipped) so Up reaches the first channel with the
  rail scrolling back to the top, and at every edge focus
  stays inside the page — never the browser chrome, never
  wrapping to the end. Settings > System Status gains a tiny
  'Last wheel: none / deltaY x' diagnostic line. Lite
  untouched. Ed's LG is the test.

- 🖱️ Magic Remote wheel, second attempt (build 198): Ed's LG
  wheel still did nothing with the pointer over the countries
  list. Likely webOS causes fixed together: direct scrollTop
  only (smooth scrollBy is a no-op on some webOS), Cinema
  rails/panels are overflow-y:scroll regions (LG: wheel scrolls
  content on hover) with discreet thin scrollbars, window
  capture wheel listener so no overlay can swallow the notch,
  pointer-coordinate routing plus right-rail fallback in
  Cinema, minimum 90px notch step (tiny deltaY values were
  invisible), scroll containers tagged tabindex=-1, and
  decorative layers (snow, Santa, ticker, ambilight, toast)
  forced pointer-events:none over the rails while rails stay
  pointer-events:auto. Centre stays locked; D-pad, touch and
  clicks untouched; Lite untouched. Ed's LG is the test.

- 🖱️ Magic Remote wheel scrolling (build 197): Ed's LG remote
  centre wheel did nothing in Cinema because the page is locked
  and the cursor sits over the centre picture. Wheel notches now
  route to the scrollable region under the pointer (left menu,
  right rail, Settings overlay, News/Guide bodies), else an open
  panel, else the focused element's scrollable ancestor, else
  the right rail/channel list in Cinema — centre stays locked,
  preventDefault only when something actually scrolled. One LG
  notch maps to ~120px (3 rows); line/page delta modes and
  legacy mousewheel/DOMMouseScroll (older webOS) are handled and
  de-duped against the standard wheel event; small trackpad
  deltas pass through. PageUp/PageDown scroll the open panel or
  focused list by a page, and keep their channel-zap job when
  nothing scrollable is focused (LG channel rocker). Touch
  scroll, D-pad and clicks untouched; Lite untouched. Honest
  limit: if a TV browser sends no wheel events to web pages at
  all, no page code can see the wheel — Ed's LG is the test.

- 📺 4K sharpen pass + automatic per-TV quality tiers (build
  196): no setting, no button — the TV picks its own tier from
  screen size x devicePixelRatio (4K >=3000px wide, Full HD
  >=1600px, HD/weaker below; matchMedia resolution cross-check).
  Wide Cinema writing is crisper (optimizeLegibility, antialiased,
  larger rail/header/ticker type, 4K tier a step larger again),
  blur/text-shadows reduced (radio footer and Liquid Glass
  lighter on TV, HD tier drops backdrop blur entirely), logos
  render high-quality at a larger size in the rail, player border
  is a crisp 1px, and ambilight sampling follows the tier
  (64x36 / 48x27 / 32x18). The cosy festive radio picture stays
  inline at 960x540 for phones/weaker TVs; Full HD and 4K tiers
  lazily fetch the same scene sharpened to 1920x1080
  (radio-wall-1920.b64.txt) the first time radio shows. Honest
  limit: many LG browsers report 1920 CSS width even on a 4K
  panel, so they land in Full HD and still get the sharpened
  artwork/writing; channels stay at broadcaster resolution.
  Centre lock, Santa off TV/on phone, still Eagle Info on TV
  preserved; Lite untouched.

- 🎅 Santa off TVs, on phones only (build 195): Ed's decision
  after testing build 194 on the LG. Santa is hidden completely
  at the wide/Cinema TV breakpoint and the reserved 56px flight
  lane is removed, so the centre player regains that space and
  the Settings overlay bottom is restored. Santa is unchanged
  on phones. Eagle Info stays still/fading on Cinema and
  scrolling on phone; centre lock, header, side scrolling and
  faint Cinema snow preserved. Lite untouched.

- 🎅 Santa straight flight + still Eagle Info on Cinema (build
  194): Ed's LG still showed Santa hiding and shaking, and the
  scrolling Eagle Info writing hurt his eyes. Santa now flies
  one pure smooth horizontal line — all bob, gallop, banner
  wave, rotation and glow pulse removed everywhere — inside a
  reserved clear 56px lane above the ticker in Cinema, sized
  to fit whole so the locked centre/tools cannot hide it.
  Eagle Info on wide/Cinema no longer scrolls at all: one
  message at a time, static, cross-fading on opacity only
  every ~8 seconds, no edge mask. Phone keeps the scrolling
  ticker, slowed to ~40px/s. Snow falls straight with no
  rotation and far fewer, fainter flakes on wide TVs. Centre
  lock, header and side scrolling from build 193 preserved;
  Lite untouched.

- 📺 Cinema centre lock + smoother Santa/ticker (build 193): on wide
  TVs the page itself no longer scrolls — header stays visible
  compact at the top, the player is locked in the centre and flexes
  to the space left, and only the left menu / right rail scroll.
  Settings opens as a scrollable overlay between the sides. Santa's
  bob/gallop/banner wave are gentler with no drop-shadow repaint,
  and the Eagle Info ticker loops on an integer pixel width at a
  calmer constant speed. Phone Broadcast and Lite unchanged.

- 🏷️ Playlist version (build 192): the builder's status.json now
  carries a build_id (successful-build stamp plus a short hash of
  the published entries, e.g. 20261226-0500-a1b2c3), and the
  Settings System Status card shows "Playlist version: …" in all
  7 languages when the file is present — so anyone can tell
  whether they are seeing the latest playlist or an old cached
  one. Missing status file stays graceful. No other changes;
  main player + builder only, Lite untouched. Feature freeze:
  stability from here.

- 📊 System Status in Settings (build 191): a small card inside
  Settings only (main screen stays clean) showing real figures —
  TV channels, radio stations and countries & territories counted
  from the playlist the device actually loaded, ● Healthy once it
  loads, in all 7 languages with locale-formatted numbers. The
  builder now writes a tiny status.json after each validated
  publish (build time, counts, added/removed vs the previous
  list; failure never breaks the playlist, workflow commits it),
  and the card fetches it lazily when Settings first opens to
  show the last successful build time, new channels added and
  removed as separate lines, and an honest priority-channel
  health summary (passed / temporarily failing / awaiting
  confirmation, from the streams actually probed). Until that
  file exists — or if it goes stale — it honestly says rebuilt
  daily at 05:00 UTC. A visitor's own playlist never overwrites
  the Eagle figures. Main player only, Lite untouched.

- 🧹 Gemini-review polish (build 189): the Eagle Info ticker
  now fades at both edges of its scrolling window, so letters
  soften in and out instead of being hard-cut against the badge
  and screen edge (loop, overflow and non-interactive behaviour
  unchanged; reduced-motion keeps its crisp ellipsis). Settings
  and More are one tidy equal-width pair aligned under the tab
  row, with the empty space beside them left empty — an empty
  player message no longer pushes them to the right, and a real
  message takes its own row above them. Snow is softer still
  (opacity .10) so flakes crowd the Eagle TV title less; snow
  still sits behind all content to 6 January and Santa behind
  content above the ticker to 4 January. The gap below Select
  a channel is intentional: tabs start closed and nothing is
  pressed at start (Ed), so no channel list opens by itself.
  Ambilight, Liquid Glass, watchdog, removals, tabs toggle,
  favourites, own playlist TV only, radio/Podcasts and the
  playlist unchanged. Main player only, Lite untouched.

- 🧹 Review tidy-up (build 188): the TV / Radio / Twitch /
  YouTube Live pills now stay on one tidy row at every width
  (on phones they share the row in proportion to their labels,
  so YouTube Live no longer wraps taller than the rest), and
  Settings / More line up with them. Santa's banner no longer
  repeats the header greeting — the header keeps Merry
  Christmas / Happy New Year and the sleigh now carries a
  short different greeting (Ho ho ho! / Best wishes — Eagle
  TV) in all 7 languages; snow still ends 6 January and
  Santa 4 January, no new toggle. Eagle Info ticker is
  explicitly non-interactive (never blocks taps or D-pad
  focus) and truncates with an ellipsis under reduced-motion
  instead of clipping; the normal smooth loop is unchanged.
  Mute already swapped to Unmute in 7 languages — its red
  active state is now ringed as well. Ambilight, Liquid
  Glass, watchdog, nothing pressed at start, removals, tabs
  toggle, favourites, own playlist TV only, radio/Podcasts
  and the playlist unchanged. Main player only, Lite
  untouched.

- 🫧 Liquid Glass theme (Ed, build 187; idea adapted, not
  pasted): a 13th theme in Settings → Theme — deep navy
  background with soft blue/purple glow, frosted translucent
  panels and channel cards, blue accent, specular top edge,
  rounder corners. Classic Gold stays the default and all 12
  existing themes are unchanged; theme names are not localised,
  so "Liquid Glass" shows the same in all 7 languages. Blur is
  only on a few large panels (guide, settings, mini bar);
  cards use translucent fill so weaker TVs stay smooth, and
  Lite mode strips blur/shadow as before. Nothing over the
  video; snow behind content, ambilight, watchdog, nothing
  pressed at start, removals, tabs, radio/Podcasts and the
  playlist unchanged. Main player only, Lite untouched.

- 🌈 Ambilight glow (Ed, build 186; StreamOS idea adapted,
  not pasted): while a TV channel plays on wide screens
  (desktop / Cinema / LG, 900px+), a soft blurred glow of the
  picture's own colours sits behind and around the player —
  never over the picture, buttons or text, and it takes no
  layout space. Off on phones (battery), radio, standby,
  YouTube/Twitch, fullscreen and reduced-motion. No new
  button. Listen + Mute, watchdog, removals, banner, zoom
  lock, Santa, Eagle Info, tabs, favourites, own playlist
  TV only, radio, Podcasts and playlist unchanged. Main
  player only, Lite untouched.

- 🧹 Standby Tap headline and progress bar removed (Ed,
  build 185): the visible "Tap headline to read" text and
  the moving progress bar are gone completely. Tapping the
  headline still opens the article, and the headline timing
  and presenter-voice sync keep working in the background.
  Listen + Mute, watchdog, removals, banner, zoom lock,
  Santa, Eagle Info, tabs, favourites, own playlist TV
  only, radio, Podcasts and playlist unchanged. Main
  player only, Lite untouched.

- 🧹 Standby headline counter removed (Ed, build 184): the
  "3 / 75" counter beside the standby progress bar is gone
  completely — no counter anywhere on the standby screen.
  Headlines, presenter voice and their sync, Tap headline,
  progress bar, Listen + Mute, watchdog, removals, banner,
  zoom lock, Santa, Eagle Info, tabs, favourites, own
  playlist TV only, radio, Podcasts and playlist unchanged.
  Main player only, Lite untouched.

- 🎙️ Standby headlines synced to the presenter (Ed, build
  183): the headlines were moving faster than the voice, so
  the speaker ended up two stories behind the screen. While
  Listen with music is reading, the headline on screen is
  now held exactly where it is — the rotation timer, a
  pending fade, returning to the page and a news/language
  refresh can no longer move it — and screen and voice move
  to the next headline together only when the presenter
  finishes the current one. The silent standby cycle is a
  little slower too (9 seconds, was 7.5). Listen + Mute,
  drums ducking, no slider, nothing auto-starts, watchdog,
  removals, banner, zoom lock, Santa, Eagle Info, tabs,
  favourites, own playlist TV only, radio, Podcasts and
  playlist unchanged. Main player only, Lite untouched.

- 📋 Playlist builder sensible bits (Ed, build 182; Gemini + Grok
  ideas, adapted not pasted): radio now only picks stations whose
  Radio Browser last check passed with no SSL error
  (`lastcheckok=1`, `ssl_error=0`, `hidebroken=true`,
  `url_resolved`, clickcount/votes ordering, HTTPS-first); dead
  logos are cleaned with bounded rotating HEAD checks and fall back
  through duplicate copies' logos, the radio favicon and the
  iptv-org logos API (HTTPS only, exact `tvg-id` preserved);
  health-probed channels are only hidden after 3 consecutive daily
  dead verdicts (`health-strikes.json`, committed by the daily
  workflow), so a temporary hiccup never wipes a channel; backup
  streams prefer HTTPS then HLS; published entries carry minimal
  attributes only. Skipped: gzip/country slices, duplicate Alt
  entries (backups already merged) and third-party EPG URL tags.
  All countries equal, free/legal filters, blocked/extra,
  backups/dedupe/sorting and the daily 05:00 UTC rebuild preserved;
  a collapsed build still never replaces the good playlist.
  Builder/playlist only — player and Lite untouched.

- 🗂️ More starts unpressed (Ed, build 181): starting the
  app could show the Less button already pressed with the
  More row open. Fresh load (and PWA resume) now starts
  clean — More closed with its More label unpressed,
  Settings, News and Guide closed, and no tab pressed
  (a shared #channel= link still opens its tab). The
  self-healing watchdog repair never opens More; only a
  real tap toggles it. Self-healing, removals, banner,
  Listen + Mute, zoom lock, Santa, Eagle Info, tabs,
  favourites, own playlist TV only, radio, Preview
  deleted, Podcasts and playlist unchanged. Main player
  only, Lite untouched.

- 🛡️ Self-healing button watchdog (Ed, build 180): an
  invisible watchdog now checks the key buttons (TV,
  Radio, Twitch, YouTube, Settings, More, News, Guide,
  Listen, Mute, Home) and panels every few seconds and
  on every tap, and quietly repairs broken styles or
  classes — panels forced fixed/visible/tappable when
  open, snow/Santa/ticker never blocking taps, buttons
  never left disabled. If a tap changes nothing, a
  delegated fallback performs the toggle once, never
  double-toggling. Script errors trigger the same safe
  repair. No diagnostics UI, no personal data, nothing
  sent anywhere, no reload loop. Removals stay gone;
  no tab pressed at start, banner, Listen + Mute, zoom
  lock, Santa, Eagle Info, tabs, favourites, own
  playlist TV only, radio, Preview deleted, Podcasts
  and playlist unchanged. Main player only, Lite
  untouched.

- 📰 News button fixed (Ed, build 179): pressing News
  lit the button gold but the Teletext panel never
  appeared. The snow-behind-content rule
  (`body>*:not(.snowflake):not(#eagleSanta)…`) out-specified
  the panel's own `#newsPanel` rule, turning the fixed
  slide-over into relative in-flow content at the very
  bottom of the page. Fixed overlays and panels are now
  excluded from that rule, so News/Teletext (pages
  100–112, T shortcut, Close/Escape/Back) opens over
  the page again — and the Guide panel, Eagle Info
  ticker, back-to-top and mini bar are properly fixed
  again too. Standby headlines were never broken.
  Removals (Sleep, Holidays, Quiz, Fit/Fill,
  Diagnostics, Sudoku) stay gone; no tab pressed at
  start, full-width festive banner, Listen + Mute,
  zoom lock, Santa, Eagle Info, tabs, favourites,
  own playlist TV only, radio, Preview deleted,
  Podcasts and playlist unchanged. Main player only,
  Lite untouched.

- 🗑️ Sleep and Holidays removed (Ed, build 178): the
  Sleep timer is gone from the main player — the
  "Sleep Off" button in More, the radio player's 🌙
  button and the podcast sleep button, with their
  timers, labels in all 7 languages and CSS. The
  Holidays button and its slide-over panel are gone
  too, with the destinations/public-holidays code
  (Wikivoyage/Nager.Date), labels in all 7 languages,
  its Back/Escape panel entry and its saved country/tab
  keys cleared on load. The Christmas "Happy Holidays"
  greeting stays. More and Settings open clean with no
  dead buttons. No tab pressed at start, full-width
  festive banner and safe area, Listen + Mute, zoom
  lock, Santa greeting banner, Eagle Info, tabs above
  Settings/More, favourites inside tabs, own playlist
  TV only, radio, removals, Preview deleted and
  Podcasts unchanged; Quiz, Fit/Fill, Sudoku and
  Diagnostics stay gone. Main player only, Lite
  untouched (Lite keeps its own sleep timer).

- 🗑️ Quiz and Fit/Fill removed (Ed, build 177): the
  Quiz button in More is gone completely — button,
  panel, questions and labels in all 7 languages,
  timer/score code and its Back/Escape panel entry.
  The Fit/Fill picture button is gone too; the picture
  always uses the default fit (whole picture shown).
  Saved best score, saved picture mode (and the old
  Sudoku key) cleared on load. More opens clean with no
  dead buttons. No tab pressed at start, full-width
  festive banner and safe area, Listen + Mute, zoom
  lock, Santa greeting banner, Eagle Info, tabs above
  Settings/More, favourites inside tabs, own playlist
  TV only, radio, removals, Preview deleted and
  Podcasts unchanged; Sudoku and Diagnostics stay gone.
  Main player only, Lite untouched.

- 🗑️ Diagnostics removed (Ed, build 176): the Settings
  Diagnostics button still was not working on his phone,
  so it is gone completely — button, panel, Run checks,
  safe fixes, Copy/Share report, Send to GitHub, labels
  in all 7 languages and the on-device error capture that
  only fed it. Saved error list cleared on load. Settings
  opens clean with no dead button. No tab pressed at
  start, full-width festive banner and safe area,
  Listen + Mute, zoom lock, Santa greeting banner,
  Eagle Info, tabs above Settings/More, favourites inside
  tabs, own playlist TV only, radio, removals, Preview
  deleted, Podcasts and Quiz unchanged, Sudoku stays
  gone. Main player only, Lite untouched.

- 🩺 Diagnostics button fix (Ed, build 175): the Settings
  Diagnostics button had stopped responding on his phone.
  It was appended at the very bottom of Settings, under
  About/Shortcuts near the fixed Eagle Info ticker, with
  only a direct tap listener. It now sits at the top of
  Settings, stays there if Settings children are rebuilt
  or moved, and taps are handled by a capture-phase
  delegated listener that beats outside-click closers.
  The panel is explicitly pointer-active when open and
  inert when closed. Open/close/toggle, Run checks, safe
  fixes, Copy/Share report and Send to GitHub all tested
  with a simulated tap. No tab pressed at start, banner,
  Listen + Mute, zoom lock, Santa, Eagle Info, tabs,
  favourites inside tabs, own playlist TV only, radio,
  removals, Preview deleted, Podcasts and Quiz unchanged,
  Sudoku stays gone. Diagnostics shows build 175. Main
  player only, Lite untouched.

- 🗂️ No tab pressed at start (Ed, build 174): fresh load
  now starts on the standby/Home screen with TV, Radio,
  Twitch and YouTube all closed and unpressed — no list
  open. Pressing a tab opens it; pressing the same tab
  again hides it, and a closed tab no longer keeps a gold
  outline. A shared #channel= deep link still opens its
  TV/Radio tab as before. Full-width festive banner and
  safe area, Listen + Mute, zoom lock, Santa, Eagle Info,
  Settings/More below tabs, favourites inside tabs, own
  playlist TV only, radio, removals, Preview deleted,
  Podcasts and Quiz unchanged, Sudoku stays gone.
  Diagnostics shows build 174. Main player only, Lite
  untouched.

- 🎄 Wider top festive banner (Ed, build 173): the small
  centred banner looked silly, so it now stretches near
  full width on phones (same side margins as Home/Support,
  same compact 42px height) with slightly larger title,
  greeting, tagline and tree. Desktop/Cinema banner is
  proportionally wider too (up to 720px, same 64px
  height); New Year art stays the same size as Christmas.
  Safe-area top fix, banner dates, Home/Support,
  Listen + Mute, zoom lock, Santa, Eagle Info, tabs,
  favourites, own playlist TV only, radio, removals,
  Preview deleted, Podcasts and Quiz unchanged, Sudoku
  stays gone. Diagnostics shows build 173. Main player
  only, Lite untouched.

- 🎄 Top festive banner safe area (Ed, build 172): in the
  home-screen app the banner was clipped behind the iPhone
  status bar (it showed fine in the browser). Festive header
  top padding now adds env(safe-area-inset-top) on phone,
  desktop and Cinema, so the whole banner sits below the
  status bar with no extra gap in the browser. Banner size
  and dates, Home/Support, Listen + Mute, zoom lock, Santa,
  Eagle Info, tabs, favourites, own playlist TV only, radio,
  removals, Preview deleted, Podcasts, Quiz unchanged,
  Sudoku stays gone. Diagnostics shows build 172. Main
  player only, Lite untouched.

- 🔇 Listen Mute button (Ed, build 171): turning his phone
  volume right down still left the presenter audible, so
  one simple Mute button now sits beside Listen with music
  (all 7 languages, 🔊 Mute / 🔇 Unmute, red while muted).
  Mute instantly sets muted=true and volume 0 on both the
  presenter and the exact drums — completely silent —
  and Unmute restores the fixed balanced levels. No
  slider/equalizer; normal media audio, Stop stops both,
  no earpiece route, no device-voice fallback. Zoom lock,
  Santa banner, Eagle Info, tabs, favourites inside each
  tab, own playlist TV only, radio clarity, removals,
  Preview deleted, Podcasts, festive header, snow and
  Quiz unchanged, Sudoku stays gone. Diagnostics shows
  build 171. Main player only, Lite untouched.

- 🔊 Simple Listen sound, no slider (Ed, build 170): he
  asked why Listen needs an equalizer at all — it should
  just be the voice with music inside, with the sound
  following the phone or TV volume. The Volume slider is
  removed completely (the Balance slider was already gone),
  along with its labels, CSS and saved choice. Presenter
  and exact drums are normal media audio again under the
  playback session at fixed balanced levels — presenter
  full, drums 65% ducking to about 29% under the voice —
  so phone/TV media volume controls them like a channel,
  and Stop stops both. No earpiece route and no
  device-voice fallback. Listen with music, zoom lock,
  Santa banner, Eagle Info, tabs, favourites inside each
  tab, own playlist TV only, radio clarity, removals,
  Preview deleted, Podcasts, festive header, snow and
  Quiz unchanged, Sudoku stays gone. Diagnostics shows
  build 170. Main player only, Lite untouched.

- 🎚️ One Listen slider only (Ed, build 169): his photo
  showed the Balance and Volume sliders squeezed on one
  row, labels overlapping (Music louder / Volume) with two
  confusing white knobs, and he said the first Balance
  slider does nothing while Volume works. Balance slider
  removed completely — labels, CSS and saved choice gone —
  leaving one clear full-width Volume row (Volume % and
  its slider, saved value kept, zero still truly silent).
  Balanced default levels stay in code: presenter full,
  drums 65% ducking to about 29% under the voice. Listen
  with music, zoom lock, Santa banner, Eagle Info, tabs,
  favourites, own playlist TV only, radio clarity,
  removals, Preview deleted, Podcasts, festive header,
  snow and Quiz unchanged, Sudoku stays gone. Diagnostics
  shows build 169. Main player only, Lite untouched.

- 🔍 No page zoom (Ed, build 168): his photo showed the
  page pinch-zoomed into a broken layout, and he does not
  want to zoom in or out. The viewport now locks scale
  (maximum-scale=1, user-scalable=no), touch-action allows
  vertical scrolling and slider movement only, iOS pinch
  gestures and multi-touch moves are stopped, double-tap
  zoom is prevented outside controls, and horizontal
  overflow is clipped. Sliders, buttons, vertical scroll
  and video fullscreen keep working. Listen volume and
  balance, Santa banner, Eagle Info, tabs, favourites,
  own playlist TV only, radio clarity, removals, Preview
  deleted, Podcasts, festive header, snow and Quiz
  unchanged, Sudoku stays gone. Diagnostics shows
  build 168. Main player only, Lite untouched.

- 🔊 Listen master Volume slider with true mute (Ed,
  build 167): he still could not mute the presenter
  completely with the phone, so a small Volume slider
  (0-100, saved on this device) now sits by Listen with
  music next to the balance slider. Presenter and drums
  both pass through one master gain, so sliding to zero
  is truly silent in code whatever the phone volume
  does, with a muted speaker icon and labels in all
  7 languages; Left/Right remote keys adjust the focused
  slider. Web Audio ambient session and no earpiece
  route kept, balance slider kept. Santa banner, Eagle
  Info, tabs, favourites, own playlist TV only, radio
  clarity, removals, Preview deleted, Podcasts, festive
  header, snow and Quiz unchanged, Sudoku stays gone.
  Diagnostics shows build 167 and the Listen volume.
  Main player only, Lite untouched.

- 🔊 Presenter and drums follow the phone sound properly
  (Ed, build 166): he could still hear the presenter with
  the phone sound turned completely off, because an audio
  element is media playback on iPhone and the silent switch
  does not govern it. The presenter MP3s and the exact
  drums now play through Web Audio under the ambient
  session, which the silent switch and phone volume do
  govern, down to silent at zero. The earpiece button and
  call-volume route are removed completely, saved earpiece
  choices are cleared, and the device-voice fallback and
  its voice picker are gone so nothing can bypass the
  phone sound; a headline with no presenter MP3 is skipped
  quietly. Listen with music, the balance slider, Santa
  banner, Eagle Info, tabs, favourites, own playlist TV
  only, radio clarity, removals, Preview deleted, Podcasts,
  festive header, snow and Quiz unchanged, Sudoku stays
  gone. Diagnostics shows build 166 and the audio route.
  Main player only, Lite untouched.

- 🔊 Presenter voice obeys the phone volume (Ed):
  turning the phone sound to zero still left the
  presenter talking. The presenter and drums are plain
  audio elements, which iOS does not govern with the
  old ambient session, so the side buttons were
  adjusting a different volume from the voice; a saved
  Earpiece choice also used call volume, which cannot
  go fully to zero. Loudspeaker (the default) now uses
  the same playback session as TV and radio, so the
  phone volume buttons turn voice and music down to
  silent at zero and back up again. A previously saved
  Earpiece choice is reset once to Loudspeaker, and
  the Earpiece button now warns plainly, in all 7
  languages, that call volume may not go fully to
  zero; tapping Earpiece again is remembered as
  before. Balance slider, Listen with music, Santa
  banner, Eagle Info, tabs, favourites, own playlist
  TV only, radio clarity, removals, Preview deleted,
  Podcasts, festive header, snow and Quiz unchanged,
  Sudoku stays gone. Diagnostics shows build 165.
  Main player only, Lite untouched.

- 🎧 Listen and Music are one button now (Ed): the
  standby button says Listen with music (all 7
  languages) and one press starts the news presenters
  and the exact drums together, drums at 65% ducking
  to about 29% under the voice; pressing Stop stops
  both. The separate Music button is gone, nothing
  auto-starts on first open, the loudspeaker/earpiece
  toggle stays beside it, and playing a channel stops
  both. A small balance slider sits by the button —
  Voice louder, Balanced, Music louder (all 7
  languages), Balanced in the middle keeping today's
  levels exactly — saved on the device and adjusting
  presenter and drums live while playing. Santa
  banner, Eagle Info, tabs, favourites, own playlist
  TV only, radio clarity, removals, Preview deleted,
  Podcasts, festive header, snow and Quiz unchanged,
  Sudoku stays gone. Diagnostics shows build 164.
  Main player only, Lite untouched.

- 🎅 Santa now trails a greeting banner (Ed): a pretty
  red-and-gold ribbon waves gently behind the sleigh,
  attached by ropes, saying Merry Christmas & Happy
  Holidays in the chosen language (all 7, reusing the
  festive greetings), switching to Happy New Year with
  the year from 1 to 4 January. The words are
  counter-flipped while Santa turns round off-screen, so
  they read correctly flying both ways and never appear
  mirrored. Santa himself stays the same size; the whole
  thing is still behind everything above Eagle Info,
  never over the picture, buttons or text, and never
  catches taps. Same season, 1 December to 4 January
  inclusive, reduced-motion and Lite never get it,
  pauses when hidden or fullscreen. Eagle Info, tabs,
  favourites, own playlist TV only, radio clarity,
  removals, Preview deleted, Podcasts, festive header,
  snow and Quiz unchanged, Sudoku stays gone.
  Diagnostics shows build 163. Main player only, Lite
  untouched.

- 🎅 Gemini Santa drawing adapted (Ed brought Gemini's
  code to check): only the SVG drawing was borrowed — gold
  Santa with white beard and sack in a red sleigh, pulled
  by three gold reindeer with antlers, red harness collars
  and tiny warm lights, with gentle bobbing, galloping and
  glowing lights. No whole-page styles came with it: no
  page reset, no starfield sky, no locked scrolling, and
  every class and gradient is scoped to Eagle TV. About
  240px wide on phones and up to 340px on wide screens,
  still behind everything above Eagle Info, never over
  the picture, buttons or text, and never catching taps.
  Same season, 1 December to 4 January inclusive,
  reduced-motion and Lite never get it, pauses when
  hidden or fullscreen, slow crossing, disappears, then
  returns the other way. Eagle Info, tabs, favourites,
  own playlist TV only, radio clarity, removals, Preview
  deleted, Podcasts, festive banner, snow and Quiz
  unchanged, Sudoku stays gone. Diagnostics shows
  build 162. Main player only, Lite untouched.

- 🎅 Bigger, clearer Santa sleigh (Ed said the first one
  looked like an ant): replaced with a larger elegant gold
  silhouette — Santa in his sleigh with sack and gifts,
  pulled by three reindeer with antlers, red harness and
  tiny warm lights — about 220–240px wide on phones and
  up to 300px on wide screens, still behind everything
  above Eagle Info, never over the picture, buttons or
  text, and never catching taps. Same season, 1 December
  to 4 January inclusive, reduced-motion and Lite never
  get it, pauses when hidden or fullscreen, slow crossing,
  disappears, then returns the other way. Eagle Info,
  tabs, favourites, own playlist TV only, radio clarity,
  removals, Preview deleted, Podcasts, festive banner,
  snow and Quiz unchanged, Sudoku stays gone. Diagnostics
  shows build 161. Main player only, Lite untouched.

- 🎅 Santa sleigh in the empty background (Ed): a small
  Santa with reindeer and sleigh now flies slowly across
  the empty background space above Eagle Info, disappears,
  pauses, then comes back the other way. It sits behind
  everything like the snow — never over the picture,
  buttons, cards or text, never catches taps, and takes
  no layout space so nothing shifts. Seasonal only,
  1 December to 4 January inclusive (until people come
  back), off from 5 January when it removes itself; reduced-motion and Lite never
  get it, and it pauses when the tab is hidden or the
  player is fullscreen. Eagle Info ticker, tabs above
  Settings/More, favourites inside each tab, own playlist
  TV only, radio play/pause clarity, Surprise me, channel
  count and Live only removed, Preview deleted, Podcasts,
  festive banner, snow and Quiz unchanged, Sudoku stays
  gone. Diagnostics shows build 160. Main player only,
  Lite untouched.

- ℹ️ Bottom ticker is Eagle Info now (Ed): the label reads
  EAGLE INFO instead of EAGLE NEWS, and the scrolling text
  no longer shows news headlines. It rotates short messages
  about Eagle TV itself in the UI language (all 7): free TV
  and radio from around the world, no account, no ads from
  Eagle TV, TV/Radio/Twitch/YouTube in one place, YouTube
  and Twitch search inside, favourites inside each tab,
  podcasts in Radio, Listen news presenters, press the same
  tab again to hide/show, own playlist in TV, Lite for
  weaker TVs, the Support button, and some channels may not
  play in every country. Same smooth ticker size, speed,
  loop and bottom position. Standby headlines, Listen
  presenters and Teletext stay news as before; the
  horoscope shard still loads for the wide rail. Tabs above
  Settings/More, favourites inside each tab, own playlist
  TV only, radio play/pause clarity, Surprise me, channel
  count and Live only removed, Preview deleted, Podcasts,
  festive banner and Quiz unchanged, Sudoku stays gone.
  Diagnostics shows build 159. Main player only, Lite
  untouched.

- 🔀 Tabs moved above Settings/More (Ed): the TV, Radio,
  Twitch and YouTube Live tab row now sits directly under
  the player/standby on phones, with Settings and More in
  the row below it; Share this channel stays in that row
  when something is playing, and the now/guide/signal
  lines stay below it. In the Cinema/wide left menu the
  four tabs stay in the same order with Settings and More
  directly below them, then Guide and Search; the centre
  tabs stay hidden in Cinema so there are no duplicate
  tab rows. Four-tab order, favourites inside each tab,
  own playlist TV only, tab press-again hide/show, radio
  play/pause clarity, Surprise me, channel count and
  Live only removed, Preview deleted, Podcasts, ticker,
  festive banner and Quiz unchanged, Sudoku stays gone.
  Diagnostics shows build 158. Main player only, Lite
  untouched.

- 📂 Use your own playlist is TV only, and Favourites is
  no longer a main tab (Ed): the main tabs are now TV,
  Radio, Twitch and YouTube Live, in that order, one tidy
  row on phones and the same four in the Cinema left
  menu; pressing the active tab still hides/shows its
  list. Favourite TV channels and recently watched TV
  live inside TV, favourite radio stations and recently
  played radio inside Radio (Podcasts stays in Radio),
  and saved YouTube/Twitch favourites and recents sit as
  closed groups under their search boxes, so nothing
  saved is lost; each pair stays closed until pressed.
  Use your own playlist shows only in TV — hidden in
  Radio and every other tab with no empty gap, on phone
  and in the Cinema right rail; Search channels, the
  radio list and Podcasts stay, and TV keeps the own
  playlist working as before. Radio play/pause clarity,
  Surprise me removed, channel count and Live only
  removed, Preview deleted, ticker, festive banner and
  Quiz unchanged, Sudoku stays gone. Diagnostics shows
  build 157. Main player only, Lite untouched.

- 📻 Radio play/pause made clear (Ed's phone photo: the
  gold circle showed only a faint yellow ball, so pause
  was invisible): the theme rule that painted the icon
  gold on gold is fixed — play triangle and pause bars
  are now large dark-navy SVG icons inside the gold
  circle, previous/next are clear white SVG skip icons
  instead of faint emoji squares, and the podcast
  play/pause and mini-player buttons use the same dark
  SVG icons. Radio layout unchanged. Surprise me,
  channel count and Live only stay removed,
  YouTube/Twitch stay search-only, Preview stays
  deleted, Podcasts, ticker, festive banner and Quiz
  unchanged, Sudoku stays gone. Diagnostics shows
  build 156. Main player only, Lite untouched.

- 🎲 Surprise me button removed (Ed: take it off): the big
  red button is gone from the channel controls and from
  the Cinema left menu, with its labels in all 7
  languages. Use your own playlist is now a tidy
  full-width button under the search box on phones, with
  no empty gap. The hidden R roulette shortcut still
  works. Channel count and Live only stay removed,
  YouTube/Twitch stay search-only, Preview stays
  deleted, Podcasts, ticker, festive banner and Quiz
  unchanged, Sudoku stays gone. Diagnostics shows
  build 155. Main player only, Lite untouched.

- 🧹 YouTube/Twitch tabs decluttered (Ed's phone photo:
  YouTube Live was open but 12,811 channels, Search
  channels, Surprise me and Use your own playlist still
  sat above Search YouTube): while the YouTube Live or
  Twitch tab is open, the main channel controls, install
  hint, Countries/Categories toggle and channel list hide
  — only that tab's search and results show, with no
  empty gap, on phone and in the Cinema right rail.
  TV/Radio/Favourites keep their normal controls and
  list, switching back restores them, and pressing the
  active tab still hides/shows its panel. The big
  channel-count display (12,811 channels) is removed
  altogether — the line now reads Select a channel
  until something plays, and hides in the search tabs
  unless a playing title is showing. The YouTube
  Live only toggle is removed too; YouTube search,
  results, pasted-link play and Twitch search work as
  before. Diagnostics shows build 154. Main player
  only, Lite untouched.

- 👋 Welcome Preview removed (Ed: it started/appeared on
  another iPhone without anything being pressed): the
  first-visit Welcome card, its Preview button and presenter
  preview, and the Settings Welcome preview replay are gone,
  so nothing speaks or plays on first open. Standby headlines
  still cycle silently, Listen presenters and standby music
  still start only when pressed, and the old saved welcome
  key is cleared on load. The builder no longer writes the
  welcome preview lines/audio into the news shards (presenter
  headlines and voice samples are untouched). Diagnostics
  shows build 153. Main player only, Lite untouched.

- ⚙️ Footer clutter hidden inside Settings (Ed's phone
  photo: the long description, Shortcuts paragraph and
  News voices selectors were still showing at the bottom
  even though Settings exists): the footer no longer
  appears in the page flow on phone or Cinema, with no
  empty gap. The real News voices control moved into
  Settings, now clearly labelled ♀ Female presenter and
  ♂ Male presenter before each Auto selector, with saved
  choices preserved. About Eagle TV and Shortcuts & help
  are tidy full-width sections at the bottom of Settings,
  headings in all 7 languages, and their text still
  follows the chosen language. No duplicate controls;
  language, theme, zap, hide-failed, reset, welcome and
  Diagnostics stay in Settings, and Back/Escape still
  closes the panel. Diagnostics shows build 152. Main
  player only, Lite untouched.

- ▶️ YouTube Official broadcaster live streams list removed
  (Ed's phone photo: the 17 channels are mostly dead, he
  would rather search himself): the YouTube Live tab is now
  search-only like Twitch — Search YouTube bar, Search,
  Live only toggle, results and pasted-link play, all inside
  Eagle TV through YouTube's own player. The 17 official
  entries no longer join the main channel list or main
  search, the live-check updated text and LIVE NOW / Not
  live now card badges are gone, and the builder no longer
  runs the 3-hourly youtubeLive check (news and presenter
  shards are untouched). Saved YouTube favourites and
  recently watched still play from their saved entries.
  Welcome wording now says search YouTube and Twitch, in
  all 7 languages. Diagnostics shows build 151. Main
  player only, Lite untouched.

- 📰 Eagle News ticker a little bigger and smooth (Ed: it
  froze/juddered while moving on his phone): height
  38px → 43px plus safe-area, headline text 15px → 17px,
  label 13px → 14px, with body/mini-bar/back-to-top and
  sidebar/rail offsets moved up to match so nothing is
  covered. The old ticker animated one huge duplicated
  text strip for a fixed 90 seconds; it now loops two
  identical measured copies by exactly one copy width
  with a composited translate3d animation at a constant
  speed, pauses only when the tab is hidden, the ticker
  is off-screen/fullscreen or reduced-motion is on, and
  swaps in refreshed headlines (checked half-hourly)
  without jumping back to the start. Diagnostics shows
  build 150. Main player only, Lite untouched.

- 🔀 Main tabs toggle open/closed (Ed): pressing TV, Radio,
  Favourites, YouTube Live or Twitch opens it as before;
  pressing the same tab again hides its list/panel below
  (channels, search, groups, Podcasts, official/search
  panels) while playback keeps playing and the player,
  standby, Home, Support, Settings, More and tabs stay
  visible with no empty gap; pressing it again shows it
  back exactly as it was, search text and open groups
  preserved. The active tab is gold when open and a gold
  outline when closed, in the phone tab row and the Cinema
  left menu alike; in Cinema the right rail hides and the
  player takes the width. Back/Escape or the S search
  shortcut reopens a closed list. Diagnostics shows
  build 149. Main player only, Lite untouched.

- 🧹 History/logo strip below the tabs removed (Ed's phone
  photo: the row of recent channel cards under Twitch was
  pushing everything down): the channel-logo row under
  TV/Radio/Favourites/YouTube Live/Twitch is gone on phone
  and wide/Cinema layouts, with no empty gap left.
  Favourites and Recently watched stay inside the
  Favourites tab, B last channel and history recording are
  unchanged. Diagnostics shows build 148. Main player
  only, Lite untouched.

- 🎙️ Podcasts inside Radio (Ed approved; not a new main tab):
  a Podcasts button next to Countries/Categories in the Radio
  tab, closed until pressed. Search free podcasts by name or
  topic (Apple's public iTunes Search API via the new
  `/api/podsearch` Cloudflare function, no key or account),
  category chips (News, Comedy, Sport, True Crime, History,
  Business), tap a show for its episodes from the publisher's
  own RSS feed (`/api/podfeed`, with SSRF/size/timeout guards),
  tap an episode to play it inside Eagle TV straight from the
  publisher — nothing downloaded, copied or re-hosted, and
  episodes may contain the publisher's ads. Premium player:
  play/pause, back/forward 30 seconds, seek bar, speed
  0.75–2×, sleep timer, favourite shows/episodes, recently
  played and resume-where-you-left-off, all saved on the
  device only, plus lock-screen controls and a mini bar when
  the panel is closed. Labels in all seven languages; Back
  closes the panel; Cinema rail and phone both work.
  Search and episode feeds are fetched live every time
  (no-store, cache-busted), newest episodes first, with a
  Refresh button on each show; favourite shows store only
  the show/feed identity, so new episodes appear by
  themselves. Diagnostics shows build 147. Main player
  only, Lite untouched.

- 🎄🎆 Festive banner artwork bug fixed (Ed's phone photo:
  giant 2026 fireworks filling the Christmas banner): the
  New Year year/fireworks art was showing in Christmas mode
  because a general festive-art rule overrode its hide rule,
  and with no size limit it stretched across the banner.
  Christmas mode now shows only the snowy Eagle TV title,
  tree and Christmas greeting; New Year mode shows only the
  title, year/fireworks and New Year greeting. Both remain
  the same compact strip (264×42px phone, 380×64px larger
  screens) with artwork locked inside. Dates, midnight
  switch and seven languages unchanged; Diagnostics shows
  build 146. Main player only, Lite untouched.

- 🎄🎆 Festive/New Year banner made a compact phone strip
  (Ed: still big on his phone): on phones the banner is now a
  fixed 264×42px strip instead of stretching full-width, with
  smaller title, tree/year art, greeting and tagline; larger
  screens keep a sensible 380×64px banner and the Cinema
  player gets the saved height back. Christmas and New Year
  remain exactly the same size, dates/midnight switch and
  seven languages unchanged. Diagnostics now shows build 145
  so the loaded build can be confirmed. Main player only,
  Lite untouched.

- 🎄🎆 Festive/New Year banner shrunk again (Ed: still too
  big): banner height, title, tree/year art, greeting, tagline
  and padding cut by roughly another 40% on Cinema, phone and
  mid widths, with the saved height given back to the Cinema
  player. Christmas and New Year banners are exactly the same
  size at every width — only the tree versus year/fireworks
  art and the greeting text differ. Dates, midnight switch,
  seven languages and everything else unchanged; main player
  only, Lite untouched.

- 🎆 New Year banner switch (Ed's idea): the half-size festive
  banner stays Merry Christmas & Happy Holidays with the tree
  through 31 December, then at midnight 1 January it switches —
  without reloading an open page — to the same banner with the
  tree replaced by the big new year (dynamic, e.g. 2027),
  static fireworks and confetti, and "Happy New Year {year}"
  in all seven UI languages through 2 January. From 3 January
  the banner hides and the normal header returns; background
  snow keeps its 1 Dec–6 Jan rule. Same half size on Cinema,
  phone and mid widths, nothing over the picture, reduced-
  motion safe. Main player only, Lite untouched.

- 🎄 Festive banner resized to about half (Ed: too big, same
  design smaller): banner height, title, tree, greeting, tagline
  and padding roughly halved on Cinema, phone and mid widths
  (centred, max 760px wide on larger screens, still readable),
  and the Cinema player height restored by the space saved.
  Seasonal dates, seven-language greeting and everything else
  unchanged; main player only, Lite untouched.

- 🎄 Festive banner (Ed's idea, rebuilt to match his approved
  picture): wide premium navy banner with big gold 3D-style
  Eagle TV letters under thick white snow caps, a detailed
  decorated Christmas tree (star, baubles, lights, snow, gifts)
  on the right, elegant script "Merry Christmas & Happy
  Holidays" in all seven UI languages, FREE TV & RADIO FROM
  AROUND THE WORLD below, snowflakes and a snow ground. Shows
  automatically 1 December–2 January inclusive (local date),
  then hides itself from 3 January; the background snow keeps
  its own 1 Dec–6 Jan rule behind all content. Wide Cinema
  shows the banner across the top of the centre/player column
  (not tiny in the left menu; sidebar brand hides so the title
  never appears twice, player height adjusts), phone Broadcast
  is full-width, Home/Support sit in their own row below.
  Static, no animation, nothing over the playing picture, no
  extra button. Cinema/Broadcast/Lite, Twitch search-only,
  Quiz, Diagnostics and daily updates preserved; main player
  only, Lite untouched.

- 🟣 Popular Twitch list removed entirely (Ed's photo showed it
  twice on the phone Twitch tab, and he does not want it at
  all): the curated popular group is gone from the Twitch tab,
  the main list and main search. The Twitch tab is now just the
  Search Twitch bar and button, real search results, and
  exact-name/link play in Twitch's official player. Saved
  Twitch favourites and recently watched still play. YouTube's
  Official broadcaster group was checked, appears once, and
  stays. Cinema/Broadcast/Lite, Quiz and everything else
  preserved; main player only, Lite untouched.

- 🧩 Sudoku removed (Ed does not understand the game): More
  button, panel, generator/UI code, styles and labels in all
  seven languages gone; Back-panel list updated; any saved
  Sudoku game key is cleaned on load, other settings untouched.
  Quiz stays fully, with its countdown and seven languages.
  Welcome preview never mentioned Sudoku, so presenter audio
  is unchanged. Main player only, Lite untouched.

- 🎬 Cinema layout for wide screens (Ed approved Option 1 after
  seeing mockups): strong TVs/computers (1280px+, landscape) get
  a slim left menu, huge central 16:9 player and a right rail
  holding the real search, YouTube/Twitch boxes,
  Countries/Categories toggle and closed channel groups. Phones
  and smaller screens keep Broadcast exactly as before (tabs
  under the player, cards below); weaker TVs still go to Lite.
  Nothing is copied: the actual list nodes move into the rail
  and back on resize, so playback, search text and the open
  group survive. Centre tabs/logo row hide in Cinema (left menu
  presses the real tabs, gold when active) so no duplicates;
  weather/horoscope tuck under the left menu on very wide
  screens, still lazy-loaded. Fullscreen, Back, ticker, standby
  news/presenters, radio, guide, Teletext, Holidays, Quiz,
  Diagnostics and daily updates preserved. Main player
  only, Lite untouched.

- 🩺 Diagnostics / Report a problem inside Settings (Ed approved):
  plain checks for version, host, device/browser, screen, language,
  connection, playlist and channel count, current tab/channel,
  player state, HLS support, storage and last captured error;
  Run checks tests the channel-list file, news headlines, presenter
  voices and YouTube/Twitch search with ✓/✕ results. Safe fixes:
  clear stuck search, reload channel list, reset channel marks
  (with confirmation; favourites/settings kept) and reload Eagle
  TV fresh. A report preview can be copied, shared, or opened as a
  prefilled public GitHub issue the person submits themselves —
  nothing is sent automatically, and no name, email, location,
  favourites, search words, stream links or own-playlist details
  are included. Last ~10 errors are kept on the device only with
  links removed. All seven languages; main player only, Lite
  untouched.

- 🟣 Popular Twitch channels now start closed (Ed's photo: the
  list stayed open). It is a proper group header like every
  other group — press to open, and it opens while typing/
  searching so suggestions show; real Twitch search results
  still show straight away. Entering the Twitch or YouTube
  tab also resets Popular Twitch / Official YouTube Live to
  closed, so nothing stays open unless pressed or searched.

- 🎯 ChatGPT-review sensible bits (Ed approved): weather and
  horoscope side panels now load lazily — nothing is fetched for
  them until the wide-screen rail (>=1400px) is actually visible
  and the browser is idle, so phones and normal TVs start faster;
  ticker and standby news untouched. One strong gold focus ring
  on every interactive stop for TV remotes, and Back/Escape
  reliably closes only the topmost open panel (Guide, News,
  Holidays, Quiz, Sudoku, Settings, own-playlist, More) through
  its own close button, TV Back keys included. Plain ad wording
  in the footer and YouTube/Twitch notes, all seven languages:
  Eagle TV has no ads; YouTube and Twitch play in their own
  players, which may show their own ads

- 🧹 Grok-review sensible fixes (Ed approved): a channel that
  fails after its backup stream no longer auto-hops to another
  channel — it says it didn't play and offers one Try next
  button (all seven languages). The More tool row now works at
  every width, TV included: Guide, News, Fit, Sleep, Cinema,
  Holidays, Quiz, Sudoku, Picture in picture and Lite sit behind
  More, while Home, Settings and the tabs stay visible. Dead
  YouTube panel code and the duplicate footer Support link
  removed (header Support stays). The ● LIVE badge is no longer
  a remote stop until Catch up to LIVE actually does something.
  Own-playlist wording now says plainly it is outside Eagle
  TV's list, your responsibility, and stays on your device.
  Ticker, snow, standby news, welcome preview, sidebar and
  radio player untouched

- 🟣 Twitch tab next to YouTube Live, with real search like
  YouTube: type anything and matching live streams and channels
  show inside Eagle TV as thumbnail cards (live badge, viewers,
  game), tap to play in Twitch's own official player, never
  extracted. Results come from Eagle TV's own /api/twsearch
  Cloudflare function asking Twitch's public web search — no
  Twitch account or secret key; pasting a twitch.tv link plays
  it straight away, and popular channels (Kai Cenat, Ibai,
  Ninja, xQc, shroud, pokimane and more) plus exact-name play
  remain as fallback. Favourites, recently watched and Home
  work as with YouTube; labels in all seven languages

- 🔍 Search trap fix (Ed's LG): playing a channel puts its link
  in the address bar, and reloading that link filled the search
  box with the channel name — filtering every other channel away
  (one channel left, in Countries and Categories alike) with no
  obvious way back on a TV remote. Links and reloads now never
  fill or restore search, a gold ✕ Clear search button appears
  beside the search box whenever it has text (every language),
  and pressing Home, a TV/Radio/Favourites/YouTube tab or
  Countries/Categories clears the search and brings all channels
  back. Recently watched only shows in the Favourites tab again
  once search is clear. Radio-theme matching also no longer uses
  a regex feature older TV browsers lack, a render error in one
  browse mode now falls back to Countries/plain list instead of
  leaving a stale one-channel list, a truncated playlist fetch
  can never replace the full list, and loading your own playlist
  shows a 🦅 Back to Eagle TV channels recovery button

- 📺 Fullscreen picture centring on TVs: on Ed's LG the wide-screen
  sidebar padding leaked into fullscreen, shifting the picture
  right, cropping the right side and leaving a thin coloured line
  at the left edge. Fullscreen now removes the page padding and
  fixed sidebar/rail/ticker bars, fills the screen exactly and
  centres the picture (old 4:3 films get even black bars both
  sides); Fit/Fill picture shape still works as before

- ▶ YouTube autoplay: tapping a search result, a YouTube Live
  channel or a pasted YouTube link now starts playing by itself —
  no second press inside YouTube's player. iPhones refuse unmuted
  autoplay in an embedded player, so there it starts muted for a
  moment and Eagle TV turns the sound on straight away through
  YouTube's own player controls; if a browser still refuses, a
  small "Tap for sound" button appears instead of silent video.
  Desktop/Android/TV browsers start with sound directly

- 📻 Radio playback fix: radio stations (MP3/AAC streams, not
  HLS) were being handed to the HLS engine, which cannot play
  them and needs CORS most stations do not send — so stations
  failed even though they were alive. Radio now plays natively
  in the player (HLS radio still uses the HLS engine), a fresh
  station never starts muted, the radio play button restarts
  the station after a failure, and old "didn't play" marks from
  the broken engine are cleared once

- ▶ YouTube search now stays inside Eagle TV: type in the
  YouTube tab (Search, or Live only) and the results show right
  there — tap one and it plays in the Eagle screen through
  YouTube's own embedded player, never extracted and with no
  API key in the page. Pasting a YouTube link plays here too.
  Results come from Eagle TV's own search endpoint on Cloudflare
  (the backup links use the same endpoint), with public
  Invidious instances as a fallback; only if every source fails
  does it offer opening YouTube itself. In every language

- 📻 Premium radio player: navy/gold glass footer inside the
  radio picture with the station logo in a gold ring, station
  name with country and theme, a gold waveform equalizer,
  previous/play/next, favourite star, sleep timer and volume —
  tidy two rows on a phone, one row on bigger screens

- 📻 Radio themes: in the Radio tab, Categories now groups the
  stations we already have by theme/mood — Chill & Ambient,
  Jazz & Blues, Classical, Sport, News & Talk, Dance &
  Electronic, Hip-Hop & R&B, Rock, Oldies & Classics, Folk &
  World, Kids & Family, Faith, Pop & Hits and More radio —
  in every language, ✓ Verified stations first. No new
  stations added: the builder tags each station from Radio
  Browser's own tags on the daily update, and only HTTPS
  stations join a theme, so nothing plain-HTTP (which the
  browser would block) is offered. Countries view unchanged

- 🗂️ Layout: TV / Radio / Favourites / YouTube Live tabs sit
  directly under Settings/More, near the screen — before the
  channel logo row, the channel count and search, so nothing
  pushes them low down the page. The All tab is gone (it
  duplicated TV): YouTube Live takes its place as its own tab
  with the official broadcaster live streams, TV is the
  default tab, and the duplicate YouTube Live button in More
  is removed. Searching looks across TV, Radio, Favourites
  and YouTube Live from any tab; clearing the search returns
  to the chosen tab. The Continue watching banner is gone
  (too much writing), and the logo row and count line are
  tidier and more compact. No duplicate Favourites folder in
  the list: Favourites and Recently watched live together
  inside the Favourites tab only, both open when you press it.
  The YouTube tab shows the YouTube play logo + Live instead
  of writing YouTube Live (full name kept for screen readers)
  The YouTube tab has its own search box (search all of
  YouTube, or live-only results, opening YouTube's own
  results page), and the 17 live channels are checked
  every 3 hours with the news and marked ● LIVE NOW /
  Not live now on their cards

- 🎮 Quiz + Sudoku in the More row: premium gold-glass panels
  that open over the page without stopping playback. Quiz is
  10 shuffled questions a round (geography incl. capitals,
  history, general — 200+ in the bank, fresh every round,
  score + best score kept on the device). Sudoku generates a
  fresh puzzle every game (Easy/Medium/Hard, always one right
  answer) with number pad, Check, Hint, Erase and the game
  remembered on the device. Labels, questions and answers
  in every language, following the device/UI language —
  switching language mid-round keeps your place, score
  and countdown. Each quiz question has a 15-second
  countdown bar; running out of time reveals the
  right answer

- 🎵 Standby music is now Ed's exact chosen drums-groove MP3
  (example 1), looping — replacing the WebAudio recreation that
  sounded like different drums. Still off by default, fixed at
  65% behind the voice, ducking to about 29% while a presenter
  speaks. The MP3 ships as shards/standby-drums.txt (base64,
  decoded in the browser, fetched lazily/on idle) so the main
  page stays light. Plus Home and Settings swapped: Home now
  sits at the top where Settings was, Settings in the player
  row where Home was — same buttons, same panels

- 🕐 Duplicate top clock removed (the time already shows
  inside the screen): Settings now sits at the top where the
  clock was, Home stays first in the player row, and Lite
  moved into the More area — everything still reachable,
  nothing else changed

- ✨ Eagle TV Lite premium but light: gold-glass pill buttons and
  channel cards, decluttered — Normal picture, Contrast/Brightness
  steppers and Search/Clear buttons removed (Soft picture now
  toggles soft/normal, search runs as you type). Favourites,
  Surprise, Last channel, Sleep and Soft picture kept; still
  plain ES5 with no effects, fast on weaker TVs

- 🏠 Home button by Settings: stops the channel, radio or
  YouTube Live and returns straight to the first news standby
  screen (Listen and standby music there) — no leaving the app
  and coming back in. Premium gold pill, label in every language

- ⚙️ Settings button by More: language, theme, zap mode,
  hide-failed, reset marks and Welcome preview now open in a
  panel under the player — no scrolling to the footer (the
  sidebar Settings opens it too). Plus a floating ↑ button
  that follows the scroll and returns to the top

- ✨ Premium utility buttons: More/Less, YouTube Live, Guide,
  News, Fit/Fill, Sleep, Cinema, Holidays, Picture in picture
  and Cast are now gold-icon glass pills instead of emoji
  buttons; pressed/on states turn gold. Same buttons, same
  labels in every language, nothing else changed

- 🗂️ Groups start closed: countries, categories, TV/radio groups
  and favourites/recently watched no longer open by themselves —
  everything starts tidy and a group only opens when pressed,
  one at a time. Searching shows the matching groups with their
  counts, ready to press

- ☁️ Main link moved to Cloudflare Pages:
  https://eagle-tv.pages.dev/ (Lite:
  https://eagle-tv.pages.dev/lite.html) — free, with much
  bigger limits than Netlify, whose credits paused deploys.
  Netlify (https://eagle-tv.netlify.app/) and GitHub Pages
  (https://mario371.github.io/Eagle-tv/) stay as backups.
  Same Eagle TV, same daily updates, nothing else changed

- 📺 Tap-to-zap arrows: the big square Ch-/Ch+ buttons inside
  the playing picture are now small, slim premium ‹ › arrows
  at the sides, like a normal TV; tap behaviour and auto-hide
  are unchanged

- 🦅 Eagle stage layout: left sidebar (CH rocker, Surprise,
  Favourites, TV, Radio, Guide, Search, Settings) on wide
  screens, weather + horoscope side panels on very wide
  screens (weather city from device timezone, tap to change —
  no GPS/IP location), a news ticker along the bottom and a
  channel-logo row under the player. Everything existing is
  preserved; sidebar buttons press the real controls

- 🗂️ All / TV / Radio / Favourites tabs above the list: one
  section at a time (TV shows TV countries, Radio shows radio
  countries, Favourites shows saved channels), remembered per
  device; searching switches back to All, and opening one
  country/group closes the others so the page stays tidy

- 📺 Tap-to-zap: tapping the playing picture briefly shows
  Ch-/Ch+ inside it (auto-hides after 3 seconds, no permanent
  extra buttons); tapping them changes channel with the same
  stable-aware zap as Channel Up/Down. Native video controls
  and the radio footer are untouched

- 🦅 Restored the full Eagle TV player (the 23 Dec version)
  after an experimental replacement left the main page with
  no channels; playlist and Lite were untouched

- 🔊 Presenter/music follow the phone volume and silent
  switch: Loudspeaker now uses the iOS `ambient` audio
  session (loudspeaker route, obeys silent + phone volume)
  instead of `playback`, which ignored silent and used the
  separate media volume, so the presenter kept talking with
  the phone turned right down. Earpiece uses
  `play-and-record` (earpiece route, side buttons set its
  volume; iOS has no earpiece mode that also obeys silent,
  so earpiece ignores the silent switch). Picking a
  TV/radio/YouTube channel, or stopping the
  presenter/music/welcome, restores the normal media
  session so channels are never left silenced or earpieced

- 🎵 Standby music fixed level: no volume slider — the phone
  volume controls voice and music together, music sits behind
  the voice at about 65% of full level and ducks further
  while a presenter speaks

- 🐛 Fix standby footer overflow: the news card now grows the
  player area instead of spilling over the channel count, so
  Listen / Loudspeaker / Horoscope / Music wrap onto their own
  fully visible, tappable row in every language (Music was
  half-hidden under "12,734 kanal" in German). Count labels
  ("12,734 Kanäle", "2 gespeichert") and the signal pill now
  re-translate when switching language instead of staying in
  the previous one. Standby/Teletext buttons get clean gold
  SVG icons (speaker, headphones, sparkle, music note, stop)
  instead of emoji

- 👋 Welcome Preview in every language: the full six-line
  presenter script is now translated into Albanian, Italian,
  German, French, Spanish and Turkish, pre-rendered by each
  language's native presenter pair into its news shard, and
  the card/buttons/text follow the UI/device language
  (English fallback if a shard is missing)

- 🐛 Fix empty YouTube Live panel: the panel now carries its
  own fallback list of all 17 channels and pre-renders on load,
  so it shows even if the main script fails before defining
  its list (header/note only, empty list on iPhone)

- 🐛 Fix blank player: missing comma in the YouTube Live list
  crashed the main script, so no channels showed

- ▶ YouTube Live expanded with popular official live channels:
  ABC News, NBC News, GB News, Channel 4 News, NASA and
  Lofi Girl (verified live and embeddable; BBC skipped as its
  embed is geo/unreliable in the UK)

- ▶ Top News added to YouTube Live (panel + group, 17 entries):
  Top News has no separate official YouTube channel — its
  programmes and live streams are on the official Top Channel
  Albania channel — so the Top News entry plays that same
  official live embed, easy to find by name

- ▶ YouTube Live button in the player controls (where the Signal
  button was): opens its own panel listing the official
  broadcaster embeds (Top Channel, Top News, TV Klan, RTSH, Syri TV, TËVË 1,
  Euronews, Sky News, FRANCE 24, DW News, Al Jazeera English) so
  they are easy to find; tapping one plays it. The ▶ YouTube Live
  group in the channel list stays too

- 🔊 iPhone loudspeaker fix: Listen presenters, horoscope,
  welcome preview and standby music now ask iOS for a playback
  audio session (`navigator.audioSession.type = 'playback'`
  where supported) on tap, play at full volume and inline, so
  the voices come out of the loudspeaker instead of the earpiece.
  A 🔊 Loudspeaker / 👂 Earpiece toggle next to Listen (standby
  and Teletext) switches between the playback session and
  handing routing back to iOS (`'auto'` — a web page cannot
  force the earpiece itself); the choice is remembered on that
  device, loudspeaker by default

- 📶 Signal button removed from the player controls (Ed
  doesn't use it) — the live signal pill is still there on the
  **I** keyboard shortcut for anyone who wants it

- 🌍 Multilingual news: headlines on screen and the two
  presenters now follow the device/UI language — Albanian,
  Italian, German, French, Spanish and Turkish each get native
  reputable RSS sources (main + Sport/Business/Technology/
  Culture sections) in shards/news-<lang>.json with matching
  neural presenter voices, refreshed every 3 hours like English.
  English stays the fallback; horoscope and football merge in
  from the English shard

- 🏖️ Holidays panel now has two tabs: **Destinations** (popular
  cities and places to visit for the searched country, from
  Wikivoyage — free, no key, no booking or ads, each place links
  to its Wikivoyage guide) and **Public holidays** (the existing
  upcoming-holidays list). Country and tab are remembered on
  that device

- 🏖️ Holidays tab replaces the duplicate written Full Screen
  button in the player controls (Full Screen stays on the video's
  own controls): search/pick a country and see its upcoming public
  holidays, country remembered on that device

- 🔮 Horoscope sign pinning fixed: no sign pinned on a device no
  longer defaults to Aries — the standby 🔮 button opens a 12-sign
  picker, tapping a sign pins it on that device only and reads it,
  the button is labelled with the pinned sign (📌 first in the
  picker and on Teletext P107), and a ✎ button changes it. Listen
  on P107 reads the pinned sign only

- ⚽ Teletext P112 Football: Premier League, La Liga, Serie A,
  Bundesliga, Ligue 1 and Champions League — fixtures, finished
  results, live scores refreshing every minute while the page is
  open, and last-5 form chips (W/D/L, home/away) per team

- 📰 News now refreshes every 3 hours (headlines, sections,
  horoscope and presenter audio only — channels still rebuild
  once a day at 05:00 UTC)

- 🔮 Horoscope is read separately: a 🔮 Horoscope button on
  the standby screen reads your remembered sign on its own, and
  Listen on Teletext P107 reads the chosen sign only — it is no
  longer forced into the end of the news bulletin

- 🔊 Presenters no longer say "Source: ..." after every
  headline — the source stays shown on screen and in Teletext,
  the spoken bulletin is just headline and summary

- 🎚️ Presenter mix polish: both newsreader voices re-rendered
  with a gentler, more natural delivery (slightly slower, softer,
  natural pauses between headline and summary, spoken-friendly
  text) and played a little lower, while the standby music now
  stays clearly audible underneath the voice instead of
  disappearing — voice on top, music below, both hearable. Several British
  neural voices were auditioned in the daily build; the female
  and male candidates sounded near-identical, so the original
  presenters stay with the warmer delivery

- 👋 Welcome greeting: first-time visitors get a Welcome card on
  the standby screen with a ▶ Preview what we're about button —
  both presenters introduce Eagle TV (free TV & radio from around
  the world, daily updates, how to start, optional Support) from
  pre-rendered neural MP3s with the words shown as text; dismissing
  remembers the choice and a footer 👋 Welcome preview button
  replays it any time

- 🔊 Listen spoken news: standby news and Teletext can read the
  bulletin aloud with two proper newsreader presenters — the
  daily build pre-renders every headline as a neural MP3 (female
  presenter for the main headlines, male presenter for Sport and
  Technology, alternating the other sections), headline, summary
  and source, moving to the next headline by itself; the device
  voice is only a fallback when no MP3 exists, and a 🎙️ News
  voices picker in the footer lists every fallback voice on the
  device for each presenter, remembered with a spoken preview;
  standby music ducks under the voice and any channel stops it
- Country order is personal now: pinned countries first in pin
  order, then last-watched, then the device language's region
  country, then alphabetical — Albanian is no longer forced to
  the top or opened for everyone
- Fix: Countries/Categories toggle froze after auto language —
  the language observer now translates only newly added nodes
  instead of the whole page on every clock tick/render, and the
  active browse button is highlighted gold

- Hide failed: daily proven-dead hiding extended to Italy, UK and
  Montenegro TV (50% kept guard per group; HTTP/uncertain kept), plus
  a persisted Hide failed toggle in the main player footer that hides
  channels marked dead/failed on this device, in all player languages
- Auto language: main player writing follows the phone/TV browser
  language (Albanian, Italian, German, French, Spanish, Turkish;
  English fallback), with a manual Language picker in the footer
  and ?lang=sq style test override
- Cast button in the player controls: AirPlay picker on Apple
  devices and Remote Playback (Chromecast etc.) where the browser
  supports it; it only appears when a real TV target is available

- Standby music is now Ed's chosen drums groove: kick, snare, hats
  and shaker over warm bass and soft chords, recreated in the
  browser (no audio file), quiet, off by default, and it stops when
  toggled off or any channel — including YouTube Live — plays
- Category browsing: Countries/Categories toggle above the channel
  list (News, Sport, Movies, Kids, Music and more across all
  countries), tagged daily from iptv-org categories
- Official YouTube Live group: broadcasters' own live streams
  embedded with YouTube's player (Top Channel, TV Klan, RTSH, Syri TV,
  TËVË 1, Euronews, Sky News, FRANCE 24, DW News, Al Jazeera English);
  nothing is extracted, and some only go live for shows

- Standby news cycle: Teletext headlines rotate on the pre-play screen
  until a channel or radio station plays (reduced-motion
  visitors see one static headline). Tapping the standby screen no
  longer stops the cycle — only actually playing a channel does.
  Tapping a headline opens the full article in a new tab
  (“Tap headline to read” hint); the cycle pauses while the article
  is in front and resumes on return. Optional ♪ Music toggle plays
  a quiet ambient loop generated in the browser (no audio file);
  off by default, stops when toggled off or a channel plays
- Teletext sections: Sport (P108), Business (P109), Technology
  (P110) and Entertainment (P111) from public RSS, updated daily;
  standby cycle runs main news → Sport → Business → Technology →
  Entertainment, with the section shown in the standby header

- Radio fix: Albania/Kosovo/Italy/UK/Montenegro stations fetched per
  country, picked HTTPS-first using Radio Browser health fields,
  probed daily with proven-dead stations hidden and live HTTPS
  stations Verified-badged (Montenegro radio 2 → 20 playable)
- Seasonal snow now runs 1 December to 6 January only and switches itself
  off automatically (Lite never had snow)
- Recently watched count now reads “0 recent” instead of “0 saved”
- Feature freeze from 23 December 2026: daily playlist/guide updates keep
  running unattended while real-world use is watched; fixes only

## v1.0 — 23 December 2026

First proper release of Eagle TV.

- Main player: https://eagle-tv.netlify.app/ (Lite: https://eagle-tv.netlify.app/lite.html)
- Backup player (GitHub Pages): https://mario371.github.io/Eagle-tv/

- Free TV channels and radio stations from around the world in one web player,
  plus a Lite page for weaker smart TVs
- 12,800+ entries, rebuilt daily at 05:00 UTC from public lists
  (iptv-org, Free-TV, Radio Browser); same playlist link every day
- Clean-stream filter: premium, geo-blocked, tokenised, FAST-scraper and
  header-locked streams removed; no ads, no reselling
- ✓ Verified tier with stable channel zapping
- TV guide (Now/Next + grid) for 24 countries
- Backup streams, dead-channel auto-skip, auto-reconnect
- Albanian/Kosovo health check hiding dead channels until they recover
- Favourites, pinned countries, recently watched, country memory
- 12 themes including Daylight, Adriatic, High-Contrast and System auto
- Remote/keyboard controls: Channel zap, B last channel, number jump,
  R roulette, F favourite, S search, Space play/pause, I signal info,
  G guide, M mute, D cinema, U clock
- Live Signal info pill, lock-screen controls, share channel links,
  own M3U paste/upload
