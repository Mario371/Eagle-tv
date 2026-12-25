
/* ⚡ Show the true Lite state immediately, before the main script loads. */
(function(){var on=window.__eagleLite===true||document.documentElement.getAttribute('data-lite')==='1';var b=document.getElementById('liteBtn');if(b){b.textContent=on?'⚡ Lite: On':'⚡ Lite: Off';b.setAttribute('aria-pressed',on?'true':'false');}})();

;

// 🕐 Header clock — independent script immediately after the header so an
// error in the main player script can never stop the clock appearing.
(function(){
  var el=document.getElementById('eagleClock');
  if(!el||el.dataset.eagleClockReady==='1')return;
  el.dataset.eagleClockReady='1';
  var LS_CLOCK='eagleTvClockUtc';
  var showUtc=false;
  try{showUtc=localStorage.getItem(LS_CLOCK)==='1';}catch(e){}
  function pad2(n){return String(n).padStart(2,'0');}
  function fmt(useUtc){
    var now=new Date();
    try{
      var f=new Intl.DateTimeFormat(useUtc?'en-GB':undefined,{timeZone:useUtc?'UTC':undefined,hour:'2-digit',minute:'2-digit',hour12:false});
      return f.format(now);
    }catch(e){
      return pad2(useUtc?now.getUTCHours():now.getHours())+':'+pad2(useUtc?now.getUTCMinutes():now.getMinutes());
    }
  }
  function render(){
    el.textContent='🕐 '+fmt(showUtc)+(showUtc?' UTC':'');
    el.setAttribute('aria-pressed',showUtc?'true':'false');
    el.setAttribute('aria-label',showUtc?('Clock showing UTC time '+fmt(true)+'. Playlist rebuilds 05:00 UTC. Activate to switch to local time.'):('Clock showing local time '+fmt(false)+'. Activate to switch to UTC.'));
    el.title=showUtc?'Showing UTC (playlist rebuilds 05:00 UTC) — tap for local time':('Showing local time ('+fmt(true)+' UTC; playlist rebuilds 05:00 UTC) — tap for UTC');
  }
  el.addEventListener('click',function(){
    showUtc=!showUtc;
    try{localStorage.setItem(LS_CLOCK,showUtc?'1':'0');}catch(e){}
    render();
  });
  render();
  var msToNextMinute=(60-new Date().getSeconds())*1000+50;
  setTimeout(function(){render();setInterval(render,60000);},msToNextMinute);
})();

;

(function(){
  function click(id){var el=document.getElementById(id);if(el)el.click();}
  var menuBtn=document.getElementById('siteMenuBtn'),nav=document.getElementById('siteNav');
  function menuSet(open){
    if(!menuBtn||!nav)return;
    nav.classList.toggle('open',!!open);
    menuBtn.setAttribute('aria-expanded',open?'true':'false');
    menuBtn.setAttribute('aria-label',open?(menuBtn.dataset.menuCloseLabel||'Close site menu'):(menuBtn.dataset.menuOpenLabel||'Open site menu'));
    menuBtn.textContent=open?'✕':'☰';
  }
  if(menuBtn)menuBtn.addEventListener('click',function(){menuSet(!nav.classList.contains('open'));});
  var returnHomeBtn=document.getElementById('returnHomeBtn');
  if(returnHomeBtn){
    var syncReturnHome=function(){returnHomeBtn.hidden=window.scrollY<320;};
    window.addEventListener('scroll',syncReturnHome,{passive:true});
    syncReturnHome();
    returnHomeBtn.addEventListener('click',function(){
      var reduceMotion=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      window.scrollTo({top:0,behavior:reduceMotion?'auto':'smooth'});
    });
  }
  if(nav){
    nav.querySelectorAll('a').forEach(function(link){link.addEventListener('click',function(){menuSet(false);});});
    [['navGuideBtn','guideBtn'],['navNewsBtn','newsBtn'],['mobileNews','newsBtn']].forEach(function(pair){
      var btn=document.getElementById(pair[0]);if(btn)btn.addEventListener('click',function(){click(pair[1]);menuSet(false);});
    });
  }else{
    var mobileNews=document.getElementById('mobileNews');
    if(mobileNews)mobileNews.addEventListener('click',function(){click('newsBtn');});
  }
  document.addEventListener('keydown',function(e){
    if(e.key==='Escape'&&nav&&nav.classList.contains('open')){menuSet(false);menuBtn.focus();}
  });
  var prev=document.getElementById('mobilePrev'),next=document.getElementById('mobileNext');
  if(prev)prev.addEventListener('click',function(){if(typeof window.mediaZap==='function')window.mediaZap(-1);});
  if(next)next.addEventListener('click',function(){if(typeof window.mediaZap==='function')window.mediaZap(1);});
  ['mobilePip','mobileAspect','mobileCinema','mobileShare'].forEach(function(id){
    var target={mobilePip:'pipBtn',mobileAspect:'aspectBtn',mobileCinema:'cinemaBtn',mobileShare:'shareBtn'}[id];
    var btn=document.getElementById(id);if(btn)btn.addEventListener('click',function(){click(target);});
  });
  var aspect=document.getElementById('aspectBtn'),mobileAspect=document.getElementById('mobileAspect');
  if(aspect&&mobileAspect){
    var syncAspect=function(){mobileAspect.textContent=aspect.getAttribute('aria-pressed')==='true'?'Fill':'Fit';};
    syncAspect();aspect.addEventListener('click',syncAspect);
  }
  var cinema=document.getElementById('cinemaBtn'),mobileCinema=document.getElementById('mobileCinema');
  if(cinema&&mobileCinema){
    var syncCinema=function(){mobileCinema.textContent=cinema.getAttribute('aria-pressed')==='true'?'Cinema: On':'Cinema';};
    syncCinema();cinema.addEventListener('click',syncCinema);
  }
  var fullscreen=document.getElementById('mobileFullscreen');
  if(fullscreen)fullscreen.addEventListener('click',function(){
    var wrap=document.getElementById('playerWrap'),video=document.getElementById('v');
    if(document.fullscreenElement){document.exitFullscreen().catch(function(err){var msg=document.getElementById('playerMsg');if(msg)msg.textContent='Could not exit full screen: '+err.message;});return;}
    if(wrap&&wrap.requestFullscreen){
      var result=wrap.requestFullscreen();
      if(result&&result.catch)result.catch(function(err){var msg=document.getElementById('playerMsg');if(msg)msg.textContent='Full screen is unavailable: '+err.message;});
    }else if(video&&video.webkitEnterFullscreen)video.webkitEnterFullscreen();
    else{var msg=document.getElementById('playerMsg');if(msg)msg.textContent='Full screen is not supported by this browser.';}
  });
  var video=document.getElementById('v'),pause=document.getElementById('mobilePause');
  if(video&&pause){
    var syncPause=function(){var paused=video.paused||video.ended;pause.textContent=paused?'▶ Play':'⏸ Pause';pause.setAttribute('aria-label',paused?'Play playback':'Pause playback');};
    pause.addEventListener('click',function(){
      if(video.paused||video.ended){var result=video.play();if(result&&result.catch)result.catch(function(err){var msg=document.getElementById('playerMsg');if(msg)msg.textContent='Playback could not start: '+err.message;});}
      else video.pause();
    });
    ['play','playing','pause','ended','emptied'].forEach(function(event){video.addEventListener(event,syncPause);});
    syncPause();
  }
})();

;

/* 🎨 Theme picker: quiet footer control, remembered on this device. */
(function(){
  var sel=document.getElementById('themeSel');if(!sel)return;
  var colors={classic:'#0b1020',daylight:'#f4f1ea',adriatic:'#0d1d24',velvet:'#180b0e',contrast:'#050505',synthwave:'#100e1d',midnight:'#000000',retro:'#161210',teletext:'#000814',nordic:'#141920',phosphor:'#060d08'};
  var currentChoice='classic';
  function resolve(choice){
    if(choice!=='system')return choice;
    var light=false;
    try{light=!!(window.matchMedia&&window.matchMedia('(prefers-color-scheme: light)').matches);}catch(e){}
    return light?'daylight':'classic';
  }
  function apply(choice,save){
    if(choice!=='system'&&!Object.prototype.hasOwnProperty.call(colors,choice))choice='classic';
    currentChoice=choice;
    var t=resolve(choice);
    document.documentElement.dataset.theme=t;
    document.documentElement.dataset.themeChoice=choice;
    sel.value=choice;
    var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute('content',colors[t]);
    if(save){try{localStorage.setItem('eagleTvTheme',choice);}catch(e){}}
  }
  apply(document.documentElement.dataset.themeChoice||document.documentElement.dataset.theme||'classic',false);
  sel.addEventListener('change',function(){apply(sel.value,true);});
  try{
    var mq=window.matchMedia?window.matchMedia('(prefers-color-scheme: light)'):null;
    if(mq){
      var onSystemChange=function(){if(currentChoice==='system')apply('system',false);};
      if(mq.addEventListener)mq.addEventListener('change',onSystemChange);
      else if(mq.addListener)mq.addListener(onSystemChange);
    }
  }catch(e){}
})();

;

const DEFAULT="https://raw.githubusercontent.com/Mario371/eagle-tv/main/eagle-tv.m3u";
const DEFAULT_SOURCES=["./eagle-tv.m3u",DEFAULT];
const shareIdCache=new WeakMap();
let liteMode=window.__eagleLite===true||document.documentElement.getAttribute('data-lite')==='1';
const LITE_CARD_CAP=60,LITE_SEARCH_BUDGET=180;
let channels=[],group="All",hls=null,channelFilter="all";
try{const savedFilter=localStorage.getItem("eagleTvChannelFilter");if(["all","tv","radio","favorites"].includes(savedFilter))channelFilter=savedFilter;}catch(e){}
const v=document.getElementById('v'),list=document.getElementById('list'),now=document.getElementById('now');
// 📻 Radio footer: controls the same player element (no second audio)
const rf=document.getElementById('radioFooter'),rfName=document.getElementById('rfName'),rfSub=document.getElementById('rfSub'),rfPlay=document.getElementById('rfPlay'),rfEq=document.getElementById('rfEq'),rfVolume=document.getElementById('rfVolume'),rfSleep=document.getElementById('rfSleep'),tvSleepBtn=document.getElementById('tvSleepBtn');
let currentIsRadio=false,currentItem=null,previousItem=null;
function rfSync(){
  const playing=!v.paused&&!v.ended;
  rfPlay.textContent=playing?"❚❚":"▶";
  rfPlay.setAttribute('aria-label',playing?"Pause radio":"Play radio");
  rfEq.classList.toggle('paused',!playing);
  if(document.activeElement!==rfVolume)rfVolume.value=v.muted?0:v.volume;
}
rfPlay.onclick=()=>{if(v.paused)v.play().catch(()=>{});else{cancelFallback();v.pause();}};
rfVolume.oninput=()=>{const val=Number(rfVolume.value);v.volume=val;v.muted=val===0;if(typeof sleepBaseVolume!=='undefined'&&sleepEndAt){sleepBaseVolume=val;sleepBaseMuted=val===0;}};
['play','pause','ended','volumechange'].forEach(ev=>v.addEventListener(ev,rfSync));
function rfShow(ch,isRadio){
  currentIsRadio=isRadio;
  rf.classList.toggle('show',isRadio);
  if(tvSleepBtn)tvSleepBtn.classList.toggle('hide',isRadio);
  now.style.display=isRadio?"none":"";
  if(isRadio){
    rfName.textContent=ch.name.replace(/^📻\s*/,"");
    const g=(ch.grp||"").replace(/^📻\s*/,"").trim();
    rfSub.textContent=g?g.toUpperCase():"LIVE RADIO";
    rfSync();
  }
}
// ⭐ Favourites, 🕐 Recently Watched, 🎲 Surprise me, 🌍 flags, 📱 install hint
const LS_FAV="eagleTvFavourites",LS_REC="eagleTvRecent",LS_HINT="eagleTvInstallHintDismissed",LS_DEAD="eagleTvDeadChannels",SS_BLOCKED="eagleTvBrowserBlocked";
const reducedMotion=!!(window.matchMedia&&window.matchMedia("(prefers-reduced-motion: reduce)").matches);
function scrollBehavior(){return reducedMotion?"auto":"smooth";}
const DEAD_MS=24*60*60*1000;
let deadMap=(()=>{try{const x=JSON.parse(localStorage.getItem(LS_DEAD)||"{}");return x&&typeof x==="object"&&!Array.isArray(x)?x:{}}catch(e){return{}}})();
let playGeneration=0,currentGeneration=0,handledFatalGeneration=0,hasPlayedCurrent=false,currentWasFallback=false,fallbackState=null,expectedSwitchPause=false,currentTriedStreams=new Set();
function streamUrlOf(ch){return (ch&&(ch.activeUrl||ch.url))||"";}
function allStreamsOf(ch){const list=[ch&&ch.url,...((ch&&ch.backups)||[])].filter(Boolean);return [...new Set(list)];}
// 🏷️ Source provenance (internal only): iptv-org / free-tv / radio-browser
// / user, tagged by the builder in eagle-source. Follows the active
// stream, so a backup copy reports its own origin in diagnostics.
const KNOWN_SOURCES=['iptv-org','free-tv','radio-browser','user','unknown'];
function cleanSource(x){const v=String(x||'').trim().toLowerCase();return KNOWN_SOURCES.includes(v)?v:'unknown';}
function sourceOf(ch){
  if(!ch)return 'unknown';
  const active=streamUrlOf(ch);
  const idx=(ch.backups||[]).indexOf(active);
  if(idx>=0&&ch.backupSources&&ch.backupSources[idx])return cleanSource(ch.backupSources[idx]);
  return cleanSource(ch.source);
}
let currentCodecInfo='';
let userPausedCurrent=false,connectionOffline=(typeof navigator!=='undefined'&&navigator.onLine===false),connectionGraceUntil=0,offlineResume=null,reconnectTimer=null;
let sleepEndAt=0,sleepChoice=0,sleepTimer=null,sleepBaseVolume=1,sleepBaseMuted=false,sleepFading=false;
let teardownSuppressUntil=0,lastDiagnostic=null,lastPlayerKind="none";
// 💬 Subtitles preference, remembered per device (default off until chosen)
let ccOn=false;try{ccOn=localStorage.getItem('eagleTvCc')==='1';}catch(e){}
function pruneDead(){const cutoff=Date.now()-DEAD_MS;let changed=false;Object.keys(deadMap).forEach(id=>{if(!deadMap[id]||deadMap[id]<cutoff){delete deadMap[id];changed=true;}});const ids=Object.keys(deadMap);if(ids.length>1000){ids.sort((a,b)=>deadMap[a]-deadMap[b]).slice(0,ids.length-1000).forEach(id=>delete deadMap[id]);changed=true;}if(changed)saveDead();}
function saveDead(){try{localStorage.setItem(LS_DEAD,JSON.stringify(deadMap))}catch(e){}}
function isDead(ch){if(!ch)return false;const t=deadMap[shareIdOf(ch)];return !!t&&t>=Date.now()-DEAD_MS;}
function markDead(ch){if(!ch)return;deadMap[shareIdOf(ch)]=Date.now();pruneDead();saveDead();refreshDeadCards();}
function clearDead(ch){if(!ch)return;const id=shareIdOf(ch);let changed=false;if(deadMap[id]){delete deadMap[id];saveDead();changed=true;}if(blockedMap[id]){delete blockedMap[id];saveBlocked();changed=true;}if(changed)refreshDeadCards();}
// Browser-blocked (likely CORS / mixed-content) is kept separately from
// dead: session-only, 2 hours, honest "Didn't play here" badge. The stream
// may be alive in a TV app even though this browser cannot play it.
const BLOCKED_MS=2*60*60*1000;
let blockedMap=(()=>{try{const x=JSON.parse(sessionStorage.getItem(SS_BLOCKED)||"{}");return x&&typeof x==="object"&&!Array.isArray(x)?x:{}}catch(e){return{}}})();
function saveBlocked(){try{sessionStorage.setItem(SS_BLOCKED,JSON.stringify(blockedMap))}catch(e){}}
function pruneBlocked(){const cutoff=Date.now()-BLOCKED_MS;let changed=false;Object.keys(blockedMap).forEach(id=>{if(!blockedMap[id]||blockedMap[id]<cutoff){delete blockedMap[id];changed=true;}});if(changed)saveBlocked();}
function isBlocked(ch){if(!ch)return false;const t=blockedMap[shareIdOf(ch)];return !!t&&t>=Date.now()-BLOCKED_MS;}
function isUnavailable(ch){return isDead(ch)||isBlocked(ch);}
// ✅ Verified tier: builder tags live-HTTPS Albanian/Kosovo/Italy/UK
// channels (eagle-verified), and a channel that plays successfully on
// this device earns a local verified mark too. Channel zap defaults to
// Stable (verified, not dead, not browser-blocked); the footer toggle
// switches to All. Search, roulette and number jump always reach all.
const LS_VERIFIED="eagleTvVerifiedChannels",LS_ZAPMODE="eagleTvZapMode";
const VERIFIED_MS=30*24*60*60*1000;
let verifiedMap=(()=>{try{const x=JSON.parse(localStorage.getItem(LS_VERIFIED)||"{}");return x&&typeof x==="object"&&!Array.isArray(x)?x:{}}catch(e){return{}}})();
let zapStable=true;try{zapStable=localStorage.getItem(LS_ZAPMODE)!=="all";}catch(e){}
function saveVerified(){try{localStorage.setItem(LS_VERIFIED,JSON.stringify(verifiedMap))}catch(e){}}
function pruneVerified(){const cutoff=Date.now()-VERIFIED_MS;let changed=false;Object.keys(verifiedMap).forEach(id=>{if(!verifiedMap[id]||verifiedMap[id]<cutoff){delete verifiedMap[id];changed=true;}});const ids=Object.keys(verifiedMap);if(ids.length>1000){ids.sort((a,b)=>verifiedMap[a]-verifiedMap[b]).slice(0,ids.length-1000).forEach(id=>delete verifiedMap[id]);changed=true;}if(changed)saveVerified();}
function isVerified(ch){if(!ch)return false;if(ch.verified)return true;const t=verifiedMap[shareIdOf(ch)];return !!t&&t>=Date.now()-VERIFIED_MS;}
function refreshVerifiedCards(){document.querySelectorAll('.ch[data-share-id]').forEach(card=>{const on=card.dataset.verified==='1'||(!!verifiedMap[card.dataset.shareId]&&verifiedMap[card.dataset.shareId]>=Date.now()-VERIFIED_MS);card.classList.toggle('verified',on);});}
function markVerifiedLocal(ch){if(!ch||isVerified(ch))return;verifiedMap[shareIdOf(ch)]=Date.now();pruneVerified();saveVerified();refreshVerifiedCards();}
pruneVerified();
// __VERIFIED_PURE_START__
function zapUnavailableFor(items,current,stableMode,isVer,isUnav){
  if(!stableMode)return isUnav;
  const radioOf=c=>!!c&&(((c.grp||"").startsWith("📻"))||String(c.name||"").startsWith("📻"));
  const pool=(items||[]).filter(c=>current&&c.grp===current.grp&&radioOf(c)===radioOf(current));
  const anyStable=pool.some(c=>!(c===current||(c.url===current.url&&c.name===current.name))&&isVer(c)&&!isUnav(c));
  if(!anyStable)return isUnav;
  return c=>isUnav(c)||!isVer(c);
}
// __VERIFIED_PURE_END__
function zapModeSync(){const b=document.getElementById('zapModeBtn');if(!b)return;b.textContent=zapStable?'✓ Zap: Stable':'Zap: All';b.setAttribute('aria-pressed',zapStable?'true':'false');}
(function(){const b=document.getElementById('zapModeBtn');if(b)b.onclick=()=>{zapStable=!zapStable;try{localStorage.setItem(LS_ZAPMODE,zapStable?'stable':'all');}catch(e){}zapModeSync();const msg=document.getElementById('resetMarksMsg');if(msg)msg.textContent=zapStable?'Channel zap sticks to ✓ Verified channels.':'Channel zap goes through every channel.';};zapModeSync();})();
let hideFailed=true;try{hideFailed=localStorage.getItem('eagleHideFailed')!=="off";}catch(e){}
function hideFailedSync(){document.body.classList.toggle('hideFailed',hideFailed);const b=document.getElementById('hideFailedBtn');if(b){b.textContent=hideFailed?'🙈 Hide failed: On':'Hide failed: Off';b.setAttribute('aria-pressed',hideFailed?'true':'false');}}
(function(){const b=document.getElementById('hideFailedBtn');if(b)b.onclick=()=>{hideFailed=!hideFailed;try{localStorage.setItem('eagleHideFailed',hideFailed?'on':'off');}catch(e){}hideFailedSync();};hideFailedSync();})();
function markBlocked(ch){if(!ch)return;blockedMap[shareIdOf(ch)]=Date.now();pruneBlocked();saveBlocked();refreshDeadCards();}
function clearBlocked(ch){if(!ch)return;const id=shareIdOf(ch);if(blockedMap[id]){delete blockedMap[id];saveBlocked();refreshDeadCards();}}
pruneBlocked();
function formatCount(items,label){const dead=items.filter(isDead).length;const blocked=items.filter(c=>!isDead(c)&&isBlocked(c)).length;const alive=items.length-dead-blocked;const notes=[];if(dead)notes.push(dead+" didn't play");if(blocked)notes.push(blocked+" browser-blocked");return notes.length?alive+" available · "+notes.join(" · "):items.length+" "+label;}
function updateDeadCounts(){document.querySelectorAll('details.country').forEach(det=>{if(det._matchItems&&det._countEl)det._countEl.textContent=formatCount(det._matchItems,det._countLabel||"channels");});}
function refreshDeadCards(){document.querySelectorAll('.ch[data-share-id]').forEach(card=>{const dead=!!deadMap[card.dataset.shareId]&&deadMap[card.dataset.shareId]>=Date.now()-DEAD_MS;const blocked=!dead&&!!blockedMap[card.dataset.shareId]&&blockedMap[card.dataset.shareId]>=Date.now()-BLOCKED_MS;card.classList.toggle('dead',dead);card.classList.toggle('blocked',blocked);const badge=card.querySelector('.deadBadge');if(badge)badge.textContent=blocked?"Didn't play here":"Didn't play";});updateDeadCounts();}
function cancelFallback(){fallbackState=null;}
// ↺ Reset channel marks: clears only dead (24h) + browser-blocked (session)
// marks on this device. Favourites, recent, pins and settings are untouched.
function resetChannelMarks(){
  pruneDead();pruneBlocked();
  const cleared=new Set([...Object.keys(deadMap),...Object.keys(blockedMap)]).size;
  deadMap={};blockedMap={};
  try{localStorage.removeItem(LS_DEAD);}catch(e){}
  try{sessionStorage.removeItem(SS_BLOCKED);}catch(e){}
  cancelFallback();
  if(typeof prewarmCancel==='function')prewarmCancel();
  refreshDeadCards();
  const msg=document.getElementById('resetMarksMsg');
  if(msg)msg.textContent=cleared?('Cleared '+cleared+' channel mark'+(cleared===1?'':'s')+'.'):'No channel marks to clear.';
  return cleared;
}
(function(){const b=document.getElementById('resetMarksBtn');if(b)b.onclick=resetChannelMarks;})();
pruneDead();
function lsGet(k){try{const x=JSON.parse(localStorage.getItem(k)||"[]");return Array.isArray(x)?x.filter(i=>i&&i.name&&i.url):[]}catch(e){return[]}}
function lsSet(k,val){try{localStorage.setItem(k,JSON.stringify(val))}catch(e){}}
let favourites=lsGet(LS_FAV),recent=lsGet(LS_REC),currentKey=null;
// 📌 Pinned countries (per device, separate TV/radio, no duplicates)
const LS_PIN="eagleTvPinnedCountries";
let pinnedCountries=(()=>{try{const x=JSON.parse(localStorage.getItem(LS_PIN)||"{}");const clean=a=>Array.isArray(a)?[...new Set(a.filter(g=>typeof g==="string"&&g))]:[];return{tv:clean(x&&x.tv),radio:clean(x&&x.radio)}}catch(e){return{tv:[],radio:[]}}})();
let preserveOpenGroups=null;
// 🌍 Country memory (per device, NO IP lookup, no third party): remember
// the last country/group watched or opened and expand it next visit
// Pinned countries sit on top in pin order, a
// shared-channel link wins and does not overwrite the memory, and the
// page never auto-scrolls past the player/continue bar.
const LS_LAST_GROUP="eagleTvLastCountry";
let lastGroup="";try{lastGroup=localStorage.getItem(LS_LAST_GROUP)||"";}catch(e){}
let countryMemoryRestored=false;
function rememberGroup(g){
  if(!g||typeof g!=="string")return;
  lastGroup=g;
  try{localStorage.setItem(LS_LAST_GROUP,g);}catch(e){}
}
const pinTypeOf=g=>g.startsWith("📻")?"radio":"tv";
const isPinned=g=>pinnedCountries[pinTypeOf(g)].includes(g);
// First-visit order (Ed, 2026-12-23): nobody gets Albanian forced on
// them. Pinned countries first in pin order, then last-watched
// memory, then the device language's region country if sensible,
// then alphabetical. Existing pins/memory are untouched.
function deviceRegionGroup(gs){
  try{
    const langs=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language||""];
    const byCode=code=>gs.find(g=>FLAG_MAP[normCountry(g)]===code)||null;
    const langHome={sq:"AL",it:"IT",de:"DE",fr:"FR",es:"ES",tr:"TR",pt:"PT",nl:"NL",pl:"PL",ro:"RO",el:"GR",bg:"BG",hr:"HR",hu:"HU",sv:"SE",da:"DK",nb:"NO",nn:"NO",no:"NO",fi:"FI",cs:"CZ",sk:"SK",sl:"SI",sr:"RS",bs:"BA",mk:"MK",uk:"UA",ru:"RU",zh:"CN",ja:"JP",ko:"KR",hi:"IN",id:"ID",vi:"VN",th:"TH",fa:"IR",ur:"PK",bn:"BD"};
    for(const raw of langs){
      const parts=String(raw||"").split("-").filter(Boolean);
      if(!parts.length)continue;
      const region=parts.slice(1).find(x=>/^[A-Za-z]{2}$/.test(x));
      if(region){const hit=byCode(region.toUpperCase());if(hit)return hit;continue;}
      const home=langHome[parts[0].toLowerCase()];
      if(home){const hit=byCode(home);if(hit)return hit;}
    }
  }catch(e){}
  return null;
}
function orderWithPins(gs){
  if(!gs.length)return gs;
  const pins=pinnedCountries[pinTypeOf(gs[0])].filter(g=>gs.includes(g));
  const head=[...pins];
  if(lastGroup&&gs.includes(lastGroup)&&!head.includes(lastGroup))head.push(lastGroup);
  if(gs.includes("My Channels")&&!head.includes("My Channels"))head.push("My Channels");
  const region=deviceRegionGroup(gs);
  if(region&&!head.includes(region))head.push(region);
  const key=g=>g.replace(/^[^\p{L}\p{N}]+/u,"");
  const rest=gs.filter(g=>!head.includes(g)).sort((a,b)=>key(a).localeCompare(key(b)));
  return [...head,...rest];
}
function defaultOpenGroup(gs,restoreGroup){
  if(restoreGroup&&gs.includes(restoreGroup))return restoreGroup;
  const pins=pinnedCountries[pinTypeOf(gs[0]||"")].filter(g=>gs.includes(g));
  if(pins.length)return pins[0];
  return deviceRegionGroup(gs);
}
function togglePin(g){
  const type=pinTypeOf(g),list=pinnedCountries[type];
  pinnedCountries[type]=list.includes(g)?list.filter(x=>x!==g):[...list,g];
  try{localStorage.setItem(LS_PIN,JSON.stringify(pinnedCountries))}catch(e){}
  preserveOpenGroups=new Set([...document.querySelectorAll('details.country[data-group][open]')].map(d=>d.dataset.group));
  render();
  const btn=[...document.querySelectorAll('.pinBtn')].find(b=>b.dataset.group===g);
  if(btn)btn.focus();
}
// ▶️ Continue watching: quiet prompt on fresh load only, never autoplay
let continueDismissed=false;
function continueSync(){
  const bar=document.getElementById('continueBar');if(!bar)return;
  const item=recent&&recent[0];
  const hasDeepLink=!!(location.hash&&location.hash.includes('channel='));
  if(continueDismissed||currentItem||hasDeepLink||!item){bar.classList.remove('show');return;}
  const btn=document.getElementById('continueBtn');
  const isRadioItem=(item.grp||'').startsWith('📻')||String(item.name||'').startsWith('📻');
  btn.textContent='▶ Continue '+(isRadioItem?'listening':'watching')+': '+String(item.name||'').replace(/^📻\s*/,'')+'?';
  btn.title='Tap to play '+(item.name||'');
  bar.classList.add('show');
}
(function(){
  const btn=document.getElementById('continueBtn'),dismiss=document.getElementById('continueDismiss');
  if(btn)btn.onclick=()=>{
    const saved=recent&&recent[0];if(!saved)return;
    continueDismissed=true;continueSync();
    const fresh=channels.find(c=>keyOf(c)===keyOf(saved))||channels.find(c=>c.url===saved.url&&c.name===saved.name);
    play(fresh||saved);
  };
  if(dismiss)dismiss.onclick=()=>{continueDismissed=true;continueSync();};
})();
let favBackupMsg="",favPasteOpen=false;
const keyOf=c=>c.url+"|"+c.name;
const isFav=c=>favourites.some(f=>keyOf(f)===keyOf(c));
function refreshStars(){document.querySelectorAll('.ch').forEach(card=>{const b=card.querySelector('.favBtn');if(!b)return;const on=favourites.some(f=>keyOf(f)===card.dataset.key);b.textContent=on?"⭐":"☆";b.classList.toggle('on',on);b.title=on?"Remove from My Favourites":"Add to My Favourites";});}
function markPlayingByKey(){if(!currentKey)return;document.querySelectorAll('.ch').forEach(e=>{if(e.dataset.key===currentKey)e.classList.add('playing')});}
// 📺 Channel overlay (zap / number jump / B / any play): number inside
// its country + name + group, top-left corner of the player, fades
// after 2.5s. Reconnects of the same channel don't re-show it.
let chanOverlayTimer=null;
function chanNumberOf(ch){
  try{
    const pool=channelsByGroup().get(ch.grp)||[];
    const i=pool.findIndex(c=>keyOf(c)===keyOf(ch));
    return i>=0?i+1:null;
  }catch(e){return null;}
}
function chanOverlayShow(ch){
  const box=document.getElementById('chanOverlay');if(!box||!ch)return;
  const num=chanNumberOf(ch);
  document.getElementById('chanOverlayNum').textContent=num?String(num):'';
  document.getElementById('chanOverlayName').textContent=cleanItemName(ch.name);
  document.getElementById('chanOverlayGroup').textContent=cleanItemName(ch.grp||'');
  box.classList.add('show');
  if(chanOverlayTimer)clearTimeout(chanOverlayTimer);
  chanOverlayTimer=setTimeout(()=>{chanOverlayTimer=null;box.classList.remove('show');},2500);
}
function toggleFav(c){
  if(isFav(c))favourites=favourites.filter(f=>keyOf(f)!==keyOf(c));
  else favourites.unshift({name:c.name,grp:c.grp,url:c.url,logo:c.logo||"",tvgId:c.tvgId||"",tvgName:c.tvgName||"",backups:(c.backups||[]).slice(0,3),source:cleanSource(c.source),backupSources:(c.backupSources||[]).slice(0,3),verified:!!c.verified,category:c.category||"",youtube:c.youtube||""});
  lsSet(LS_FAV,favourites);renderTop();channelSummarySync();refreshStars();markPlayingByKey();
}
function addRecent(c){
  recent=[{name:c.name,grp:c.grp,url:c.url,logo:c.logo||"",tvgId:c.tvgId||"",tvgName:c.tvgName||"",backups:(c.backups||[]).slice(0,3),verified:!!c.verified,category:c.category||"",youtube:c.youtube||""},...recent.filter(r=>keyOf(r)!==keyOf(c))].slice(0,12);
  lsSet(LS_REC,recent);renderTop();
}
function makeCard(c,number){
  const d=document.createElement('div');d.className='ch'+(isDead(c)?' dead':(isBlocked(c)?' blocked':''))+(isVerified(c)?' verified':'');d.dataset.key=keyOf(c);d.dataset.shareId=shareIdOf(c);if(c.verified)d.dataset.verified='1';
  if(number)d.dataset.number=String(number);
  d.tabIndex=0;d.setAttribute('role','button');d.setAttribute('aria-label','Play '+(number?number+'. ':'')+c.name);const _origin=prewarmOriginOf(c.url);if(_origin)d.dataset.origin=_origin;
  d.innerHTML="<span class='chNum' aria-hidden='true'></span><span class='chLogoWrap' aria-hidden='true'><span class='chLogoFallback'></span></span><div class='chMain'><div class='chName'></div><div class='g'></div><span class='verifiedBadge' title='Known to play: passed the daily check or played on this device'>✓ Verified</span><span class='deadBadge'>"+(isBlocked(c)&&!isDead(c)?"Didn't play here":"Didn't play")+"</span></div><button type='button' class='favBtn' aria-label='Favourite'></button>";
  const isRadio=(c.grp||"").startsWith("📻")||c.name.startsWith("📻");
  d.querySelector('.chLogoFallback').textContent=flagFor(c.grp)||(isRadio?"📻":"📺");
  if(!liteMode&&c.logo&&/^https?:\/\//i.test(c.logo)){
    const img=document.createElement('img');img.className='chLogo';img.alt="";img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';
    img.onerror=()=>img.remove();img.src=c.logo;d.querySelector('.chLogoWrap').appendChild(img);
  }
  d.querySelector('.chNum').textContent=number?String(number):"";d.querySelector('.chName').textContent=c.name;d.querySelector('.g').textContent=c.grp;
  const b=d.querySelector('.favBtn'),on=isFav(c);
  b.textContent=on?"⭐":"☆";b.classList.toggle('on',on);
  b.title=on?"Remove from My Favourites":"Add to My Favourites";
  b.onclick=e=>{e.stopPropagation();toggleFav(c);};
  d.onclick=()=>play(c,d);
  d.onkeydown=e=>{if(e.target.closest('.favBtn'))return;if(e.key==='Enter'||e.key===' '){e.preventDefault();play(c,d);}};
  return d;
}
function topSection(title,items,emptyText,q,withBackup,countLabel){
  const shown=q?items.filter(c=>c.name.toLowerCase().includes(q)||(c.grp||"").toLowerCase().includes(q)):items;
  if(q&&!shown.length)return null;
  const det=document.createElement('details');det.className='country topSec';det.open=true;
  const sum=document.createElement('summary');
  sum.innerHTML="<span></span><span class='count'></span>";
  sum.children[0].textContent=title;
  sum.children[1].textContent=formatCount(shown,countLabel||"saved");det._matchItems=shown;det._countEl=sum.children[1];det._countLabel=countLabel||"saved";
  det.appendChild(sum);
  const grid=document.createElement('div');grid.className='grid';
  if(shown.length){
    let shownCount=0;
    const fillTop=()=>{
      const cap=liteMode?LITE_CARD_CAP:shown.length;
      shown.slice(shownCount,shownCount+cap).forEach(c=>grid.appendChild(makeCard(c)));
      shownCount=Math.min(shown.length,shownCount+cap);
      if(shownCount<shown.length){
        const more=document.createElement('button');more.type='button';more.className='showMoreBtn';
        more.textContent='Show more ('+(shown.length-shownCount)+' more)';
        more.onclick=()=>{more.remove();fillTop();};
        grid.appendChild(more);
      }
    };
    fillTop();
  }
  else{const d=document.createElement('div');d.className='emptyNote';d.textContent=emptyText;grid.appendChild(d);}
  det.appendChild(grid);
  if(withBackup)det.appendChild(favBackupEl());
  return det;
}
function renderTop(){
  const wrap=document.getElementById('topSections');if(!wrap)return;
  const q=(document.getElementById('q').value||"").toLowerCase().trim();
  wrap.innerHTML="";
  wrap.hidden=channelFilter==="tv"||channelFilter==="radio";
  if(wrap.hidden)return;
  const fav=topSection("⭐ My favourites",favourites,"No saved channels yet — star any channel to keep it here.",q,true);
  if(fav)wrap.appendChild(fav);
  if(channelFilter!=="favorites"){
    const rec=topSection("🕐 Recently watched",recent,"Nothing here yet.",q,false,"recent");
    if(rec)wrap.appendChild(rec);
  }
  markPlayingByKey();
}
function isNewsChannel(c){
  return !(c.grp||"").startsWith("📻")&&!String(c.name||"").startsWith("📻")&&(c.category||"").split("|").includes("news");
}
let eagleInfoSignature="";
function renderEagleInfo(){
  const section=document.getElementById('eagleInfoStrip'),carousel=document.getElementById('eagleInfoCarousel');
  if(!section||!carousel)return;
  const items=channels.filter(isNewsChannel).slice(0,16);
  section.hidden=!items.length;
  const signature=items.map(c=>c.name+"|"+c.url).join("\n");
  if(signature===eagleInfoSignature)return;
  eagleInfoSignature=signature;
  if(!items.length){carousel.innerHTML="";return;}
  carousel.innerHTML="";
  items.forEach(c=>{
    const tile=document.createElement('button');tile.type='button';tile.className='eagleInfoTile';
    tile.setAttribute('aria-label','Play '+c.name+' from '+c.grp);tile.title=c.name+' — '+c.grp;
    const logoWrap=document.createElement('span');logoWrap.className='eagleInfoLogo';
    const fallback=document.createElement('span');fallback.className='eagleInfoFallback';fallback.textContent='📰';
    logoWrap.appendChild(fallback);
    if(c.logo&&/^https?:\/\//i.test(c.logo)){
      const img=document.createElement('img');img.alt='';img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';
      img.onload=()=>{fallback.hidden=true;};img.onerror=()=>img.remove();img.src=c.logo;logoWrap.appendChild(img);
    }
    const name=document.createElement('span');name.className='eagleInfoName';name.textContent=c.name;
    tile.appendChild(logoWrap);tile.appendChild(name);
    tile.addEventListener('click',()=>play(c,null));
    carousel.appendChild(tile);
  });
}
function channelSummarySync(){
  const summary=document.getElementById('channelSummary');if(!summary)return;
  const items=channelFilter==="favorites"?favourites:channels.filter(c=>{
    const radio=(c.grp||"").startsWith("📻")||String(c.name||"").startsWith("📻");
    return channelFilter==="all"||(channelFilter==="radio"&&radio)||(channelFilter==="tv"&&!radio);
  });
  const countries=new Set(items.map(c=>String(c.grp||"").replace(/^📻\s*/,"").trim()).filter(g=>g&&g!=="▶ YouTube Live"));
  const copy=window.__eagleChannelFilterCopy||{};
  const count=items.length.toLocaleString("en-GB"),countryCount=countries.size.toLocaleString("en-GB");
  if(channelFilter==="favorites"){
    summary.textContent=(count==="1"&&copy.favoriteSingle?copy.favoriteSingle:copy.favorites||"{count} saved favourites").replace("{count}",count);
  }else{
    const template=count==="1"&&countryCount==="1"&&copy.loadedSingle
      ?copy.loadedSingle:(copy.loaded||"Loaded {channels} channels from {countries} countries");
    summary.textContent=template.replace("{channels}",count).replace("{countries}",countryCount);
  }
}
// 🌍 Country flags
const FLAG_ALIASES={"bonaire":"BQ","republic of the congo":"CG","ascension and tristan da cunha saint helena":"SH","brunei darussalam":"BN","coted ivoire":"CI","dutch part sint maarten":"SX","saint vincent and the grenadines":"VC","uk":"GB","united kingdom":"GB","great britain":"GB","usa":"US","united states of america":"US","albanian":"AL","kosovo":"XK","turkiye":"TR","turkey":"TR","czech republic":"CZ","south korea":"KR","republic of korea":"KR","korea":"KR","north korea":"KP","democratic peoples republic of korea":"KP","ivory coast":"CI","cote divoire":"CI","russia":"RU","russian federation":"RU","iran":"IR","islamic republic of iran":"IR","syria":"SY","syrian arab republic":"SY","laos":"LA","lao peoples democratic republic":"LA","vietnam":"VN","viet nam":"VN","moldova":"MD","republic of moldova":"MD","palestine":"PS","state of palestine":"PS","taiwan":"TW","taiwan republic of china":"TW","hong kong":"HK","macao":"MO","macau":"MO","reunion":"RE","venezuela":"VE","bolivarian republic of venezuela":"VE","bolivia":"BO","tanzania":"TZ","united republic of tanzania":"TZ","congo":"CG","democratic republic of the congo":"CD","congo kinshasa":"CD","congo brazzaville":"CG","micronesia":"FM","vatican":"VA","holy see":"VA","brunei":"BN","cape verde":"CV","cabo verde":"CV","eswatini":"SZ","swaziland":"SZ","timor leste":"TL","east timor":"TL","sao tome and principe":"ST","saint helena":"SH","us virgin islands":"VI","virgin islands":"VI","falkland islands malvinas":"FK","cocos keeling islands":"CC","cocos islands":"CC","north macedonia":"MK","republic of north macedonia":"MK","macedonia":"MK","united states minor outlying islands":"UM","us outlying islands":"UM","myanmar":"MM","burma":"MM","netherlands":"NL","holland":"NL"};
function normCountry(s){
  return (s||"").replace("📻","").trim().toLowerCase()
    .normalize("NFD").replace(/[\u0300-\u036f]/g,"")
    .replace(/^radio\s+/,"").replace(/^the\s+/,"")
    .replace(/&/g," and ").replace(/['’.,-]/g," ")
    .replace(/\bst\b/g,"saint").replace(/\s+/g," ").trim();
}
const FLAG_MAP=(()=>{const m={};
  try{const dn=new Intl.DisplayNames(["en"],{type:"region"});
    "AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG UM US UY UZ VA VC VE VG VI VN VU WF WS YE YT ZA ZM ZW XK".split(" ")
    .forEach(code=>{try{const n=normCountry(dn.of(code));if(n&&!m[n])m[n]=code;}catch(e){}});
  }catch(e){}
  Object.assign(m,FLAG_ALIASES);return m;})();
function flagFor(group){
  const code=FLAG_MAP[normCountry(group)];
  if(!code)return "";
  return [...code].map(ch=>String.fromCodePoint(0x1F1E6+ch.charCodeAt(0)-65)).join("");
}
// 🎰 Channel Roulette (R): random TV or radio, avoiding didn't-play marks
// __ROULETTE_PURE_START__
function roulettePick(items,current,unavailable,rand){
  const pool=(items||[]).filter(c=>c&&!(unavailable&&unavailable(c)));
  if(!pool.length)return null;
  const choices=pool.length>1&&current?pool.filter(c=>c!==current&&!(c.url===current.url&&c.name===current.name)):pool;
  const r=typeof rand==='function'?rand():Math.random();
  return choices[Math.min(choices.length-1,Math.max(0,Math.floor(r*choices.length)))]||null;
}
// __ROULETTE_PURE_END__
function channelRoulette(){
  const pick=roulettePick(channels,currentItem,isUnavailable);
  if(!pick){
    const text=channels.length?"Every channel here didn't play today — try again tomorrow 🎰":"Channels are still loading — try roulette again in a moment 🎰";
    now.textContent=text;document.getElementById('playerMsg').textContent=text;return;
  }
  play(pick);
}
// 🎲 Surprise me — random TV channel
document.getElementById('surprise').onclick=()=>{
  const tv=channels.filter(c=>!c.grp.startsWith("📻")&&!c.name.startsWith("📻")&&!isUnavailable(c));
  if(!tv.length){now.textContent=channels.length?"Every TV channel here didn't play today — try again tomorrow 🎲":"Channels are still loading — try Surprise me again in a moment 🎲";return;}
  play(tv[Math.floor(Math.random()*tv.length)]);
};
// 📱 Add-to-home-screen hint
(function(){
  const hint=document.getElementById('installHint');if(!hint)return;
  let dismissed=false;try{dismissed=localStorage.getItem(LS_HINT)==="1"}catch(e){}
  const standalone=(window.matchMedia&&window.matchMedia("(display-mode: standalone)").matches)||navigator.standalone;
  if(dismissed||standalone)return;
  const ua=navigator.userAgent||"";
  const txt=document.getElementById('installText');
  if(/iphone|ipad|ipod/i.test(ua))txt.textContent="📱 Install Eagle TV · Share → Add to Home Screen.";
  else if(/android/i.test(ua))txt.textContent="📱 Install Eagle TV · ⋮ menu → Install app.";
  else txt.textContent="📱 Install Eagle TV · browser menu → Add to Home Screen.";
  hint.style.display="flex";
  document.getElementById('installDismiss').onclick=()=>{hint.style.display="none";try{localStorage.setItem(LS_HINT,"1")}catch(e){}};
  let deferred=null;
  window.addEventListener("beforeinstallprompt",e=>{e.preventDefault();deferred=e;
    const btn=document.getElementById('installBtn');btn.style.display="inline-block";
    btn.onclick=async()=>{hint.style.display="none";try{localStorage.setItem(LS_HINT,"1")}catch(err){} if(deferred){deferred.prompt();deferred=null;}};
  });
})();

renderTop();
continueSync();

// 📺 EPG Now/Next + guide grid (guide files built daily, fetched lazily per country)
const EPG_GROUPS={"Albanian":"al","Kosovo":"xk","Italy":"it","UK":"gb","Montenegro":"me","Germany":"de","France":"fr","Spain":"es","Portugal":"pt","Netherlands":"nl","Poland":"pl","Turkiye":"tr","United States":"us","Romania":"ro","Serbia":"rs","Greece":"gr","Bulgaria":"bg","Croatia":"hr","Hungary":"hu","Sweden":"se","Belgium":"be","Austria":"at","Switzerland":"ch","Canada":"ca"};
const EPG_TTL_MS=15*60*1000;
const epgCache=new Map(); // code -> {at, promise}
let epgTimer=null;
function epgNormName(value){
  return (value||"").normalize("NFKD").replace(/[\u0300-\u036f]/g,"").toLowerCase()
    .replace(/\.(al|xk|it|uk|gb|me|de|fr|es|pt|nl|pl|tr|us|ro|rs|gr|bg|hr|hu|se|be|at|ch|ca)\b/g," ")
    .replace(/\([^)]*\)|\[[^\]]*\]/g," ")
    .replace(/\b\d{3,4}p\b/g," ")
    .split(/[^a-z0-9]+/).filter(t=>t&&!["hd","fhd","uhd","4k","8k","sd","hevc","h264","aac"].includes(t)).join("");
}
function epgCodeFor(ch){
  if(!ch)return null;
  if((ch.grp||"").startsWith("📻")||(ch.name||"").startsWith("📻"))return null;
  return EPG_GROUPS[ch.grp]||null;
}
function epgValidMap(map){
  return !!map&&typeof map==="object"&&!Array.isArray(map)&&Object.keys(map).length>0;
}
function epgSnapshotRead(code){
  try{
    const raw=sessionStorage.getItem("eagleTvEpgSnapshot:"+code);
    if(!raw)return null;
    const saved=JSON.parse(raw);
    return saved&&epgValidMap(saved.map)?saved.map:null;
  }catch(e){return null;}
}
function epgSnapshotSave(code,map){
  try{sessionStorage.setItem("eagleTvEpgSnapshot:"+code,JSON.stringify({at:Date.now(),map:map}));}catch(e){}
}
function epgLoad(code){
  const hit=epgCache.get(code);
  if(hit&&Date.now()-hit.at<EPG_TTL_MS)return hit.promise;
  const promise=fetch("./epg/"+code+".json",{cache:"no-store"}).then(r=>{
    if(!r.ok)throw new Error("epg "+r.status);
    return r.json();
  }).then(map=>{
    if(!epgValidMap(map))throw new Error("epg shape");
    epgSnapshotSave(code,map);
    return map;
  }).catch(()=>{
    // Last-known-good guide for this session: a CDN/rebuild hiccup must
    // not blank Now/Next. Silent; next load retries the network.
    epgCache.delete(code);
    return epgSnapshotRead(code);
  });
  epgCache.set(code,{at:Date.now(),promise});
  return promise;
}
function epgSlotsFor(map,ch){
  if(!map||!ch)return null;
  const id=(ch.tvgId||"").trim().toLowerCase().split("@")[0];
  if(id&&Array.isArray(map[id]))return map[id];
  for(const raw of [ch.tvgName,ch.name]){
    const key=epgNormName(raw);
    if(key&&Array.isArray(map[key]))return map[key];
  }
  return null;
}
function epgNowNext(slots,nowMs){
  if(!Array.isArray(slots))return null;
  const now=typeof nowMs==="number"?nowMs:Date.now();
  for(let i=0;i<slots.length;i++){
    const s=Date.parse(slots[i].s),e=Date.parse(slots[i].e);
    if(!Number.isNaN(s)&&!Number.isNaN(e)&&s<=now&&now<e)
      return {now:slots[i],next:slots[i+1]||null};
  }
  return null;
}
function epgUkTime(iso){
  const d=new Date(iso);
  if(Number.isNaN(d.getTime()))return "";
  try{
    return new Intl.DateTimeFormat("en-GB",{timeZone:"Europe/London",hour:"2-digit",minute:"2-digit",hour12:false}).format(d);
  }catch(e){return "";}
}
function epgClear(){
  if(epgTimer){clearTimeout(epgTimer);epgTimer=null;}
  const el=document.getElementById('epgNow');
  if(el){el.textContent="";el.classList.remove('show');}
}
function epgRender(ch,gen,map){
  if(gen!==playGeneration||currentItem!==ch)return;
  const el=document.getElementById('epgNow');if(!el)return;
  const nn=epgNowNext(epgSlotsFor(map,ch));
  if(!nn||!nn.now||!nn.now.t){epgClear();return;}
  const win=epgUkTime(nn.now.s)+"–"+epgUkTime(nn.now.e)+" UK";
  el.textContent="";
  const nowSpan=document.createElement('span');
  nowSpan.textContent="📺 Now: "+nn.now.t+" ("+win+")";
  el.appendChild(nowSpan);
  if(nn.next&&nn.next.t){
    const nextSpan=document.createElement('span');nextSpan.className='epgNext';
    nextSpan.textContent=" · Next: "+nn.next.t+" ("+epgUkTime(nn.next.s)+" UK)";
    el.appendChild(nextSpan);
  }
  el.classList.add('show');
  // Refresh at the programme boundary (or each minute, whichever first)
  if(epgTimer)clearTimeout(epgTimer);
  const boundary=Date.parse(nn.now.e)-Date.now()+1000;
  const delay=Math.max(1000,Math.min(boundary,60000));
  epgTimer=setTimeout(()=>{if(gen===playGeneration&&currentItem===ch)epgRender(ch,gen,map);},delay);
}
function epgShow(ch,gen){
  epgClear();
  const code=epgCodeFor(ch);
  if(!code)return;
  epgLoad(code).then(map=>{
    if(!map)return;
    epgRender(ch,gen,map);
  });
}
// Old favourites/recent saved before tvg-id was kept: re-resolve from list
function resolveSavedTvg(){
  const fix=item=>{
    if(!item)return;
    const match=channels.find(c=>keyOf(c)===keyOf(item))||
      channels.find(c=>c.name===item.name&&c.grp===item.grp);
    if(!match)return;
    if(!item.tvgId){item.tvgId=match.tvgId||"";item.tvgName=match.tvgName||"";}
    if(!item.source||item.source==='unknown')item.source=cleanSource(match.source);
    if(match.verified)item.verified=true;
    if((!item.backups||!item.backups.length)&&match.backups&&match.backups.length){
      item.backups=match.backups.slice(0,3);
      item.backupSources=(match.backupSources||[]).slice(0,3);
    }
  };
  favourites.forEach(fix);recent.forEach(fix);
}
function parse(text,fallbackSource){
  const out=[];let name="",grp="",logo="",tvgId="",tvgName="",backups=[],source="unknown",backupSources=[],verified=false,category="";
  for(const line of text.split(/\r?\n/)){
    if(line.startsWith("#EXTINF")){
      name=line.split(",").slice(1).join(",").trim();
      const m=line.match(/group-title="([^"]*)"/);grp=m?m[1]:"Other";
      const lm=line.match(/tvg-logo="([^"]*)"/i);logo=lm?lm[1].trim():"";
      const im=line.match(/tvg-id="([^"]*)"/i);tvgId=im?im[1].trim():"";
      const nm=line.match(/tvg-name="([^"]*)"/i);tvgName=nm?nm[1].trim():"";
      // 🛟 Backup streams merged by the builder (duplicate copies of the
      // same channel). Ordinary IPTV apps ignore this attribute.
      const bm=line.match(/eagle-backup="([^"]*)"/i);
      backups=bm?bm[1].split("|").map(x=>{try{return decodeURIComponent(x);}catch(e){return "";}}).filter(x=>/^https?:\/\//i.test(x)).slice(0,3):[];
      const sm=line.match(/eagle-source="([^"]*)"/i);
      source=sm?cleanSource(sm[1]):cleanSource(fallbackSource);
      const bsm=line.match(/eagle-backup-source="([^"]*)"/i);
      backupSources=bsm?bsm[1].split("|").map(cleanSource).slice(0,backups.length):[];
      while(backupSources.length<backups.length)backupSources.push('unknown');
      verified=/eagle-verified="1"/i.test(line);
      const cm=line.match(/eagle-category="([^"]*)"/i);category=cm?cm[1].trim().toLowerCase():"";
    }else if(line.trim()&&!line.startsWith("#")&&name){
      out.push({name,grp,url:line.trim(),logo,tvgId,tvgName,backups,source,backupSources,verified,category});name="";logo="";tvgId="";tvgName="";backups=[];source="unknown";backupSources=[];verified=false;category="";
    }
  }return out;
}

// 🛟 Stability: clean tear-down, browser-blocked classification, diagnostics
function teardownPlayer(){
  if(hls){
    const old=hls;hls=null;
    try{old.stopLoad();}catch(e){}
    try{old.detachMedia();}catch(e){}
    try{old.destroy();}catch(e){}
  }
  teardownSuppressUntil=Date.now()+350;
  try{v.pause();}catch(e){}
  try{
    const src=v.currentSrc||v.getAttribute('src')||"";
    if(src.startsWith('blob:')){try{URL.revokeObjectURL(src);}catch(e){}}
  }catch(e){}
  try{v.querySelectorAll('source').forEach(el=>el.remove());}catch(e){}
  try{v.removeAttribute('src');}catch(e){}
  try{v.load();}catch(e){}
}
function isMixedContent(ch){
  try{return location.protocol==='https:'&&/^http:\/\//i.test(streamUrlOf(ch));}catch(e){return false;}
}
// 🎞️ Codec gate: only skip when the HLS manifest explicitly names codecs
// and EVERY level is provably undecodable here (MediaSource + canPlayType
// both say no). Unknown/absent codec info never skips — the stream gets
// its normal chance, so no working channel is lost to a guess.
// __CODEC_PURE_START__
function codecListOfLevel(level){
  if(!level)return '';
  const attrs=level.attrs||{};
  const raw=attrs.CODECS||attrs.codecs||level.codecs||
    [level.videoCodec,level.audioCodec].filter(Boolean).join(',');
  return String(raw||'').trim();
}
function codecMime(codecs){
  const list=String(codecs||'').split(',').map(x=>x.trim()).filter(Boolean);
  if(!list.length)return '';
  const video=list.some(c=>/^(avc[13]|hvc1|hev1|av01|vp0?9|vp8|mp4v)/i.test(c));
  return (video?'video/mp4':'audio/mp4')+'; codecs="'+list.join(', ')+'"';
}
function codecVerdict(levels,isSupported){
  const explicit=(levels||[]).map(codecListOfLevel).filter(Boolean);
  if(!explicit.length)return {verdict:'unknown',codecs:''};
  const unique=[...new Set(explicit)];
  // Any supported OR unknown level keeps the stream: ABR/backup/error
  // handling deals with the rest. Only all-provably-unsupported skips.
  if(unique.some(c=>isSupported(c)!==false))
    return {verdict:'ok',codecs:unique.join(' | ')};
  return {verdict:'incompatible',codecs:unique.join(' | ')};
}
// __CODEC_PURE_END__
function codecSupportedHere(codecs){
  const mime=codecMime(codecs);
  if(!mime)return null;
  let sawApi=false;
  try{
    const MS=window.MediaSource||window.ManagedMediaSource;
    if(MS&&typeof MS.isTypeSupported==='function'){
      sawApi=true;
      if(MS.isTypeSupported(mime))return true;
    }
  }catch(e){}
  try{
    if(v&&typeof v.canPlayType==='function'){
      sawApi=true;
      if(v.canPlayType(mime))return true;
    }
  }catch(e){}
  return sawApi?false:null;
}
function classifyFailure(ch,info){
  info=info||{};
  if(isMixedContent(ch))return{kind:'browser-blocked',reason:'mixed-content: http stream on https page'};
  const details=String(info.details||"");
  if(info.source==='codec-gate')
    return{kind:'browser-blocked',reason:'unsupported codec in this browser: '+(info.codec||details||'unknown')};
  if(details==='NotSupportedError'||/media error 4\b/.test(details))
    return{kind:'browser-blocked',reason:'unsupported codec/container in this browser: '+details};
  const code=(info.responseCode===undefined||info.responseCode===null)?null:Number(info.responseCode);
  const loadDetails=['manifestLoadError','levelLoadError','fragLoadError','keyLoadError','audioTrackLoadError'];
  if(info.source==='hls'&&loadDetails.includes(details)&&(code===null||code===0||Number.isNaN(code))){
    // No HTTP status reached the page: consistent with CORS, DNS or TLS
    // refusal. Likely browser-blocked, not proven dead.
    return{kind:'browser-blocked',reason:'likely CORS/browser-blocked: '+details+' with no HTTP status'};
  }
  if(info.source==='hls'&&/cors/i.test(String(info.message||""))){
    return{kind:'browser-blocked',reason:'likely CORS/browser-blocked: '+details};
  }
  return{kind:'dead',reason:info.reason||details||info.source||'playback failed'};
}
function redactStreamUrl(url){
  try{
    const u=new URL(url);
    const path=u.pathname.split('/').map(seg=>{
      if(seg.length>28||/token|auth|key|sig|session/i.test(seg))return '[redacted]';
      return seg;
    }).join('/');
    return u.protocol+'//'+u.host+path;
  }catch(e){return '[unparseable stream URL]';}
}
function diagnosticText(d){
  if(!d)return "";
  const lines=[
    'Eagle TV stream diagnostic',
    'Time: '+d.time,
    'Channel: '+d.name,
    'Group/country: '+d.group,
    'tvg-id: '+(d.tvgId||'(none)'),
    'Stream: '+d.stream,
    'Source: '+(d.source||'unknown'),
    'Verified: '+(d.verified?'yes':'no'),
    'Codec: '+(d.codec||'(unknown)'),
    'Classification: '+d.classification,
    'Reason: '+d.reason,
    'Error: '+d.error,
    'Player: '+d.player,
    'Online: '+d.online,
    'Page protocol: '+d.pageProtocol,
    'Browser: '+d.ua
  ];
  return lines.join('\n');
}
function setDiagnostic(ch,classification,info){
  info=info||{};
  lastDiagnostic={
    time:new Date().toISOString(),
    name:ch?cleanItemName(ch.name):'(none)',
    group:ch?(ch.grp||'(none)'):'(none)',
    tvgId:ch?(ch.tvgId||''):'',
    stream:ch?redactStreamUrl(streamUrlOf(ch)):'(none)',
    source:ch?sourceOf(ch):'unknown',
    verified:ch?isVerified(ch):false,
    codec:(info&&info.codec)||currentCodecInfo||'',
    classification:classification?classification.kind:'unknown',
    reason:classification?classification.reason:'',
    error:[info.source,info.type,info.details,(info.responseCode!==undefined&&info.responseCode!==null)?('HTTP '+info.responseCode):'',info.message].filter(Boolean).join(' / ')||'(none)',
    player:lastPlayerKind,
    online:String(navigator.onLine),
    pageProtocol:location.protocol,
    ua:navigator.userAgent||''
  };
  const btn=document.getElementById('diagBtn');
  if(btn)btn.classList.add('show');
}
function clearDiagnostic(){
  lastDiagnostic=null;
  const btn=document.getElementById('diagBtn');
  if(btn)btn.classList.remove('show');
}
async function copyDiagnostic(){
  const text=diagnosticText(lastDiagnostic);
  const msg=document.getElementById('playerMsg');
  if(!text)return;
  try{
    if(navigator.clipboard&&navigator.clipboard.writeText){
      await navigator.clipboard.writeText(text);
    }else{
      const ta=document.createElement('textarea');
      ta.value=text;ta.style.position='fixed';ta.style.opacity='0';
      document.body.appendChild(ta);ta.select();
      const ok=document.execCommand&&document.execCommand('copy');
      ta.remove();
      if(!ok)throw new Error('copy failed');
    }
    if(msg)msg.textContent='📋 Stream info copied.';
  }catch(e){
    if(msg)msg.textContent='Could not copy stream info in this browser.';
  }
}
function ytFrameRemove(){const f=document.getElementById('ytFrame');if(f)f.remove();}
function play(ch,el,opts){
  opts=opts||{};
  /* TV/radio/YouTube are normal media: restore the playback
     session so a presenter/music session (ambient/earpiece)
     never silences or earpieces a channel. */
  if(window.__eagleMediaAudio)window.__eagleMediaAudio();
  if(ch&&ch.youtube){
    teardownPlayer();cancelFallback();
    if(!opts.fallback&&!opts.reconnect&&currentItem&&keyOf(currentItem)!==keyOf(ch))previousItem=currentItem;
    currentItem=ch;currentKey=keyOf(ch);
    document.querySelectorAll('.ch').forEach(e=>e.classList.remove('playing'));
    if(el)el.classList.add('playing');
    markPlayingByKey();addRecent(ch);shareSync();
    document.getElementById('radioWall').style.display="none";rfShow(ch,false);
    const poster=document.getElementById('prePlayPoster');if(poster)poster.classList.add('hide');if(window.__eagleStopStandbyMusic)window.__eagleStopStandbyMusic();
    ytFrameRemove();
    const f=document.createElement('iframe');f.id='ytFrame';
    f.src=ch.url;f.title=ch.name;
    f.setAttribute('allow','autoplay; encrypted-media; picture-in-picture; fullscreen');
    f.setAttribute('allowfullscreen','');
    f.style.cssText='position:absolute;inset:0;width:100%;height:100%;border:0;z-index:3;background:#000';
    document.getElementById('playerWrap').appendChild(f);
    now.textContent="▶ "+ch.name;
    document.getElementById('playerMsg').textContent="Official YouTube live stream — if it is not live right now, YouTube shows the next/upcoming stream.";
    window.scrollTo({top:0,behavior:scrollBehavior()});
    return;
  }
  ytFrameRemove();
  // 🛟 Saved favourites/recent may predate backup streams: borrow the
  // current playlist copy's backups for the same channel.
  if((!ch.backups||!ch.backups.length)&&typeof channels!=="undefined"&&channels.length){
    const canonical=channels.find(c=>shareIdOf(c)===shareIdOf(ch))||
      channels.find(c=>c.name===ch.name&&c.grp===ch.grp);
    if(canonical&&canonical.backups&&canonical.backups.length){
      ch.backups=canonical.backups.slice();
      ch.backupSources=(canonical.backupSources||[]).slice(0,3);
    }
    if(canonical&&(!ch.source||ch.source==='unknown'))ch.source=cleanSource(canonical.source);
  }
  currentCodecInfo='';
  ch.activeUrl=opts.streamUrl||(opts.reconnect?streamUrlOf(ch):ch.url);
  currentTriedStreams=new Set(opts.triedStreams||[ch.activeUrl]);
  continueDismissed=true;continueSync();
  if(!opts.fallback&&!opts.reconnect&&typeof idleWake==='function')idleWake();
  const playIsRadio=(ch.grp||"").startsWith("📻")||ch.name.startsWith("📻");
  // Sleep timer is shared TV/radio: switching channel/type keeps it running.
  if(reconnectTimer){clearTimeout(reconnectTimer);reconnectTimer=null;}
  if(!opts.reconnect){offlineResume=null;if(!connectionOffline)connectionStatusSet("");}
  if(!opts.fallback&&!opts.reconnect)clearDiagnostic();
  if(opts.reconnect){/* keep fallback state for the same selection */}
  else if(!opts.fallback)fallbackState=null;
  else if(opts.fallbackState)fallbackState=opts.fallbackState;
  const gen=++playGeneration;currentGeneration=gen;
  hasPlayedCurrent=false;currentWasFallback=opts.reconnect?currentWasFallback:!!opts.fallback;
  userPausedCurrent=false;
  expectedSwitchPause=!v.paused&&!v.ended;
  setTimeout(()=>{if(gen===playGeneration)expectedSwitchPause=false;},1000);
  document.querySelectorAll('.ch').forEach(e=>e.classList.remove('playing'));
  if(el)el.classList.add('playing');
  // ↩ B last-channel history, tracked in the real play flow (TV + radio,
  // zap, roulette, Surprise, favourites, shared links all come through
  // here). Auto-skip fallback and reconnect deliberately do NOT update
  // it: B should return to the channel before the one that failed, never
  // poison the toggle with the dead channel itself. Pressing B plays the
  // previous item through this same path, so it toggles both ways.
  if(!opts.fallback&&!opts.reconnect&&currentItem&&keyOf(currentItem)!==keyOf(ch))previousItem=currentItem;
  currentItem=ch;currentKey=keyOf(ch);
  if(!opts.reconnect)chanOverlayShow(ch);
  if(!opts.shared)rememberGroup(ch.grp);
  if(!opts.fallback&&!opts.reconnect)addRecent(ch);
  markPlayingByKey();
  shareSync();mediaSet(ch,(ch.grp||"").startsWith("📻")||ch.name.startsWith("📻"));
  epgShow(ch,gen);
  tuneStart(gen,opts.tuneMessage,!!opts.fallback&&!opts.reconnect);
  if(opts.preserveStarted){hasPlayedCurrent=true;tuneStartedGen=gen;tuneHide();}
  if(connectionOffline||navigator.onLine===false){
    offlineResume={item:ch,gen:gen,hadPlayed:!!opts.preserveStarted};
    connectionStatusSet("📶 Connection lost — waiting to reconnect…");
  }
  now.textContent="▶ "+ch.name;
  const isRadio=playIsRadio;
  document.getElementById('radioWall').style.display=isRadio?"block":"none";
  rfShow(ch,isRadio);
  if(typeof liveSync==='function')liveSync();
  if(typeof aspectSync==='function')aspectSync();
  if(typeof qualityCcReset==='function')qualityCcReset();
  miniSet(ch,isRadio);
  document.getElementById('playerWrap').style.minHeight=isRadio?"300px":"";
  const startPlayback=()=>{
  if(gen!==playGeneration)return;
  if(typeof opts.volume==='number'){try{v.volume=opts.volume;}catch(e){}}
  if(typeof opts.muted==='boolean')v.muted=opts.muted;
  const playPromise=v.play();
  if(playPromise&&playPromise.then)playPromise.then(()=>{if(gen===playGeneration&&typeof tuneMarkStarted==='function')tuneMarkStarted(gen);}).catch(()=>{});
  if(playPromise&&playPromise.catch)playPromise.catch(err=>{
    if(gen!==playGeneration)return;
    if(err&&err.name==='AbortError')return;
    if(err&&err.name==='NotAllowedError'){
      cancelFallback();tuneHide();
      now.textContent="▶ Found "+ch.name+" — press play";
      document.getElementById('playerMsg').textContent="Press play to start "+cleanItemName(ch.name)+".";
      if(el)el.scrollIntoView({behavior:scrollBehavior(),block:'center'});
      return;
    }
    if(err&&err.name==='NotSupportedError')handleFatal(gen,{source:'play-promise',details:err.name,message:err.message||''});
  });
  if(opts.noScroll){}
  else if(!opts.shared)window.scrollTo({top:0,behavior:scrollBehavior()});
  else if(playPromise&&playPromise.then)playPromise.then(()=>{if(gen===playGeneration)window.scrollTo({top:0,behavior:scrollBehavior()});}).catch(()=>{});
  };
  teardownPlayer();
  const attachSource=()=>{
    if(gen!==playGeneration)return false;
    // Playback engine order: hls.js first wherever MSE is supported, so
    // desktop/TV browsers keep the quality picker, subtitle tracks and
    // live-edge catch-up even if they also claim native HLS support.
    // Native HLS is used where MSE is unavailable (iPhone Safari), and as
    // the fallback if hls.js could not load.
    if(window.Hls&&Hls.isSupported()){
      lastPlayerKind='hls.js '+(Hls.version||'1.7.5');
      const connCap=(typeof currentConnectionCap==='function')?currentConnectionCap():0;
      const instance=new Hls({subtitleDisplay:ccOn,
        // Start cautiously on data-saver/slow links; ABR can climb
        // within the cap once real throughput is measured.
        abrEwmaDefaultEstimate:connCap&&connCap<=360?300000:(connCap&&connCap<=480?700000:(connCap?1500000:500000)),
        capLevelToPlayerSize:true,
        ...(liteMode?{maxBufferLength:12,maxMaxBufferLength:24,backBufferLength:0}:{})});hls=instance;
      const onTracks=()=>{if(gen===playGeneration&&hls===instance){qualitySync();ccSync();audioSync();}};
      const onManifest=(event,data)=>{
        if(gen!==playGeneration||hls!==instance)return;
        onTracks();
        const levels=(data&&data.levels)||instance.levels||[];
        const gate=codecVerdict(levels,codecSupportedHere);
        if(gate.codecs)currentCodecInfo=gate.codecs;
        if(gate.verdict==='incompatible'&&!hasPlayedCurrent){
          try{instance.stopLoad();}catch(e){}
          handleFatal(gen,{source:'codec-gate',details:'unsupported codec',
            codec:gate.codecs,
            message:'This browser cannot decode '+gate.codecs});
        }
      };
      if(Hls.Events.MANIFEST_PARSED)instance.on(Hls.Events.MANIFEST_PARSED,onManifest);
      if(Hls.Events.LEVEL_SWITCHED)instance.on(Hls.Events.LEVEL_SWITCHED,onTracks);
      if(Hls.Events.SUBTITLE_TRACKS_UPDATED)instance.on(Hls.Events.SUBTITLE_TRACKS_UPDATED,onTracks);
      if(Hls.Events.SUBTITLE_TRACK_SWITCH)instance.on(Hls.Events.SUBTITLE_TRACK_SWITCH,onTracks);
      if(Hls.Events.AUDIO_TRACKS_UPDATED)instance.on(Hls.Events.AUDIO_TRACKS_UPDATED,onTracks);
      if(Hls.Events.AUDIO_TRACK_SWITCHED)instance.on(Hls.Events.AUDIO_TRACK_SWITCHED,onTracks);
      const recovery={network:0,media:0};
      instance.on(Hls.Events.ERROR,(event,data)=>{
        if(gen!==playGeneration||hls!==instance||!data||!data.fatal)return;
        if(isConnectionSuppressed())return; // viewer connection drop: not a dead channel
        const types=(window.Hls&&Hls.ErrorTypes)||{};
        if(data.type===types.NETWORK_ERROR&&recovery.network<1){recovery.network++;try{instance.startLoad();return;}catch(e){}}
        if(data.type===types.MEDIA_ERROR&&recovery.media<1){recovery.media++;try{instance.recoverMediaError();return;}catch(e){}}
        handleFatal(gen,{
          source:'hls',type:data.type,details:data.details,
          responseCode:data.response?data.response.code:undefined,
          message:data.error&&data.error.message?data.error.message:''
        });
      });
      instance.loadSource(streamUrlOf(ch));instance.attachMedia(v);
      return true;
    }
    lastPlayerKind=v.canPlayType('application/vnd.apple.mpegurl')?'native HLS':'native (no HLS support detected)';
    v.src=streamUrlOf(ch);
    return true;
  };
  // Wait for the pinned hls.js script when this browser could use it
  // (MSE present), or when native HLS cannot play the stream at all.
  // iPhone Safari has no MSE, so it goes straight to native HLS.
  const msePossible=!!(window.MediaSource||window.ManagedMediaSource);
  const needsHlsScript=!(window.Hls&&Hls.isSupported())&&(msePossible||!v.canPlayType('application/vnd.apple.mpegurl'));
  if(needsHlsScript&&window.__eagleHlsReady){
    // Pinned hls.js (or its fallback CDN) is still loading: wait for it
    // rather than handing the browser a stream it cannot parse.
    window.__eagleHlsReady.then(()=>{
      if(gen!==playGeneration)return;
      if(!(window.Hls&&Hls.isSupported())&&!v.canPlayType('application/vnd.apple.mpegurl')){
        setDiagnostic(ch,{kind:'browser-blocked',reason:'hls.js failed to load from both CDNs'},{source:'hls-script'});
      }
      attachSource();
      startPlayback();
    });
    if(!opts.noScroll&&!opts.shared)window.scrollTo({top:0,behavior:scrollBehavior()});
    return;
  }
  attachSource();

  startPlayback();
}
function handleFatal(gen,info){
  if(gen!==playGeneration||handledFatalGeneration===gen||!currentItem)return;
  if(isConnectionSuppressed()){
    if(!offlineResume&&!userPausedCurrent&&!v.ended)
      offlineResume={item:currentItem,gen:gen,hadPlayed:hasPlayedCurrent||tuneStartedGen===gen};
    connectionStatusSet("📶 Connection lost — waiting to reconnect…");
    return;
  }
  handledFatalGeneration=gen;
  const failed=currentItem;
  // 🛟 Backup stream first: a duplicate copy of the same channel gets its
  // chance before any dead/browser-blocked mark or auto-skip.
  const backup=allStreamsOf(failed).find(u=>!currentTriedStreams.has(u));
  if(backup){
    const tried=new Set(currentTriedStreams);tried.add(backup);
    play(failed,null,{fallback:true,fallbackState:fallbackState,noScroll:true,
      streamUrl:backup,triedStreams:tried,
      tuneMessage:"Main stream didn't play — trying backup stream…"});
    return;
  }
  const isRadio=(failed.grp||"").startsWith("📻")||failed.name.startsWith("📻");
  const classification=classifyFailure(failed,info);
  setDiagnostic(failed,classification,info);
  if(classification.kind==='browser-blocked')markBlocked(failed);
  else markDead(failed);
  let state=fallbackState;
  if(!state||state.group!==failed.grp||state.isRadio!==isRadio){
    state={group:failed.grp,isRadio:isRadio,tried:new Set(),skips:0};
  }
  state.tried.add(shareIdOf(failed));
  const startIdx=channels.findIndex(c=>shareIdOf(c)===shareIdOf(failed));
  let next=null;
  if(state.skips<3&&channels.length){
    // Prefer a ✓ Verified neighbour in Stable mode, then any available.
    for(const verifiedOnly of (zapStable?[true,false]:[false])){
      for(let step=1;step<=channels.length&&!next;step++){
        const idx=startIdx>=0?(startIdx+step)%channels.length:step-1;
        const cand=channels[idx];
        const candRadio=(cand.grp||"").startsWith("📻")||cand.name.startsWith("📻");
        if(cand.grp!==state.group||candRadio!==state.isRadio)continue;
        if(state.tried.has(shareIdOf(cand))||isUnavailable(cand))continue;
        if(verifiedOnly&&!isVerified(cand))continue;
        next=cand;
      }
      if(next)break;
    }
  }
  if(!next){
    fallbackState=null;
    const failMsg=classification.kind==='browser-blocked'
      ?"This browser couldn't play that one — try another "+(isRadio?"station":"channel")+" or country"
      :"Couldn't play — try another "+(isRadio?"station":"channel")+" or country";
    tuneShowError(failMsg);
    now.textContent=failMsg;
    return;
  }
  state.skips++;state.tried.add(shareIdOf(next));fallbackState=state;
  play(next,null,{fallback:true,fallbackState:state,noScroll:true,tuneMessage:(classification.kind==='browser-blocked'?"That one didn't play here — trying ":"That one's offline — trying ")+cleanItemName(next.name)+"…"});
}
let groupCacheFor=null,groupCache=null;
function channelsByGroup(){
  if(groupCacheFor===channels&&groupCache)return groupCache;
  const map=new Map();
  channels.forEach(c=>{if(!map.has(c.grp))map.set(c.grp,[]);map.get(c.grp).push(c);});
  groupCacheFor=channels;groupCache=map;return map;
}
function orderedGroups(){
  return [...channelsByGroup().keys()];
}
// ▶ Official YouTube Live (Ed, 2026-12-23): broadcasters' own live
// streams embedded with YouTube's player — never extracted. Some are
// 24/7, others only live for shows; YouTube shows what's on.
const YOUTUBE_LIVE=[
 ["Top Channel","UCyny-dfYPbE-CjAkzkZqF8A","general"],
 ["Top News","UCyny-dfYPbE-CjAkzkZqF8A","news"],
 ["TV Klan","UCQFOH34LO3V_SEIVRs-ZNqw","general"],
 ["RTSH","UCpiewjt_Bvzkebn6l1hwWOg","general"],
 ["Syri TV","UCrhOdWxeea0IF_H7jV4y7tQ","news"],
 ["TËVË 1","UCm7xhcX-x1Yi3E0WYy4RiZQ","general"],
 ["Euronews","UCSrZ3UV4jOidv8ppoVuvW9Q","news"],
 ["Sky News","UCoMdktPbSTixAyNGwb-UYkQ","news"],
 ["FRANCE 24","UCCCPCZNChQdGa9EkATeye4g","news"],
 ["DW News","UCknLrEdhRCp1aegoMqRaCZg","news"],
 ["Al Jazeera English","UCNye-wNBqNL5ZzHSJj3l8Bg","news"],
 ["ABC News","UCBi2mrWuNuyYy4gbM6fU18Q","news"],
 ["NBC News","UCeY0bbntWzzVIaj2z3QigXg","news"],
 ["GB News","UC0vn8ISa4LKMunLbzaXLnOQ","news"],
 ["Channel 4 News","UCTrQ7HXWRRxr7OsOtodr2_w","news"],
 ["NASA","UCLA_DiR1FfKNvjuUpBHmylQ","science"],
 ["Lofi Girl","UCSJ4gkVC6NrvII8umztf0Ow","music"]
].map(([name,id,category])=>({name:name+" (YouTube Live)",grp:"▶ YouTube Live",
  url:"https://www.youtube.com/embed/live_stream?channel="+id+"&autoplay=1&playsinline=1&rel=0",
  logo:"",tvgId:"",tvgName:"",backups:[],source:"unknown",backupSources:[],
  verified:true,category,youtube:id}));
window.__eagleYouTubeLive=YOUTUBE_LIVE;
let browseMode="countries";
try{browseMode=localStorage.getItem("eagleTvBrowseMode")==="categories"?"categories":"countries";}catch(e){}
function channelFilterSync(){
  const copy=window.__eagleChannelFilterCopy;
  const labels=copy&&copy.labels;
  document.querySelectorAll('#channelFilters [data-channel-filter]').forEach(btn=>{
    btn.setAttribute('aria-pressed',btn.dataset.channelFilter===channelFilter?'true':'false');
    if(labels&&labels[btn.dataset.channelFilter])btn.textContent=labels[btn.dataset.channelFilter];
  });
}
document.querySelectorAll('#channelFilters [data-channel-filter]').forEach(btn=>{
  btn.addEventListener('click',()=>{
    channelFilter=btn.dataset.channelFilter;
    try{localStorage.setItem("eagleTvChannelFilter",channelFilter);}catch(e){}
    channelFilterSync();
    render();
  });
});
channelFilterSync();
function browseSync(){
  const a=document.getElementById('browseCountries'),b=document.getElementById('browseCategories');
  if(a)a.setAttribute('aria-pressed',browseMode==="countries"?'true':'false');
  if(b)b.setAttribute('aria-pressed',browseMode==="categories"?'true':'false');
  [[a,"countries"],[b,"categories"]].forEach(([el,m])=>{if(!el)return;const on=browseMode===m;
    el.style.fontWeight=on?'800':'400';el.style.background=on?'#E5B84B':'';
    el.style.color=on?'#0B0F19':'';el.style.borderColor=on?'#E5B84B':'';});
}
(function(){
  const a=document.getElementById('browseCountries'),b=document.getElementById('browseCategories');
  const set=m=>{browseMode=m;try{localStorage.setItem("eagleTvBrowseMode",m);}catch(e){}browseSync();render();};
  if(a)a.onclick=()=>set("countries");
  if(b)b.onclick=()=>set("categories");
  browseSync();
})();
const CATEGORY_ICONS={general:"📺",news:"📰",sports:"⚽",movies:"🎬",series:"🍿",kids:"🧸",music:"🎵",entertainment:"🎭",documentary:"🌍",education:"🎓",comedy:"😂",lifestyle:"🏡",cooking:"🍳",travel:"✈️",business:"💼",weather:"🌦️",science:"🔬",culture:"🎨",family:"👨‍👩‍👧",animation:"✏️",classic:"📼",religious:"🕊️",legislative:"🏛️",shop:"🛍️",auto:"🚗",outdoor:"🏕️",public:"📡",relax:"🌿"};
function render(){
  const q=document.getElementById('q').value.toLowerCase().trim();
  channelSummarySync();
  renderEagleInfo();
  const favoritesOnly=channelFilter==="favorites";
  const browseToggle=document.getElementById('browseToggle');
  if(browseToggle)browseToggle.hidden=favoritesOnly;
  renderTop();
  if(favoritesOnly){
    list.hidden=true;
    preserveOpenGroups=null;
    markPlayingByKey();
    return;
  }
  list.hidden=false;
  list.innerHTML="";
  const isRadio=g=>g.startsWith("📻");
  const byGroup=channelsByGroup();
  const hasSharedLink=!!(location.hash&&location.hash.includes('channel='));
  const restoreGroup=(!q&&!countryMemoryRestored&&!hasSharedLink&&lastGroup&&byGroup.has(lastGroup))?lastGroup:null;
  let liteSearchBudget=LITE_SEARCH_BUDGET;
  const catMap=new Map();
  if(browseMode==="categories"){
    channels.forEach(c=>{
      if(isRadio(c.grp||""))return;
      const cats=(c.category||"").split("|").filter(Boolean);
      (cats.length?cats:["general"]).forEach(cat=>{
        const label=(CATEGORY_ICONS[cat]||"📺")+" "+cat.charAt(0).toUpperCase()+cat.slice(1);
        if(!catMap.has(label))catMap.set(label,[]);
        catMap.get(label).push(c);
      });
    });
  }
  const countryGroups=orderWithPins(orderedGroups().filter(g=>!isRadio(g)));
  const tvGroups=browseMode==="categories"
    ? [...catMap.keys()].sort((a,b)=>(catMap.get(b).length-catMap.get(a).length))
    :countryGroups;
  const groupSections=channelFilter==="tv"
    ?[["📺 TV Channels",tvGroups]]
    :channelFilter==="radio"
      ?[["📻 Radio Stations",orderWithPins(orderedGroups().filter(isRadio))]]
      :[["📺 TV Channels",tvGroups],["📻 Radio Stations",orderWithPins(orderedGroups().filter(isRadio))]];
  groupSections.forEach(([title,gs])=>{
    const visible=gs.filter(g=>{const ig=catMap.get(g)||byGroup.get(g)||[];return !q||ig.some(c=>c.name.toLowerCase().includes(q)||g.toLowerCase().includes(q));});
    if(!visible.length)return;
    const col=document.createElement('div');
    const h=document.createElement('div');h.textContent=title;
    h.style.cssText="font-size:24px;font-weight:800;margin:22px 4px 12px";
    col.appendChild(h);list.appendChild(col);
    const colAppend=el=>col.appendChild(el);
    visible.forEach(g=>{
    const inGroup=catMap.get(g)||byGroup.get(g)||[];
    const matches=q?inGroup.filter(c=>c.name.toLowerCase().includes(q)||g.toLowerCase().includes(q)):inGroup;
    const numberOf=new Map(inGroup.map((c,i)=>[c,i+1]));
    if(q&&!matches.length)return;
    const det=document.createElement('details');det.className='country'+(isPinned(g)?' pinned':'');det.dataset.group=g;
    if(preserveOpenGroups&&preserveOpenGroups.has(g))det.open=true;
    else if(q){
      if(!liteMode)det.open=true;
      else if(liteSearchBudget>0){det.open=true;liteSearchBudget-=Math.min(matches.length,LITE_CARD_CAP);}
    }
    else if(browseMode==="categories"?g.endsWith(" News"):(!countryMemoryRestored&&g===defaultOpenGroup(gs,restoreGroup)))det.open=true;
    const sum=document.createElement('summary');
    sum.innerHTML="<span></span><span class='count'></span>";
    const fl=flagFor(g);sum.children[0].textContent=(fl?fl+" ":"")+g;
    sum.children[1].textContent=formatCount(matches,"channels");det._matchItems=matches;det._countEl=sum.children[1];det._countLabel="channels";
    const pin=document.createElement('button');pin.type='button';pin.className='pinBtn'+(isPinned(g)?' on':'');pin.dataset.group=g;
    pin.textContent='📌';pin.setAttribute('aria-pressed',isPinned(g)?'true':'false');
    pin.setAttribute('aria-label',(isPinned(g)?'Unpin ':'Pin ')+g.replace(/^📻\s*/,''));
    pin.title=isPinned(g)?'Pinned — tap to unpin':'Pin to top';
    pin.onclick=e=>{e.preventDefault();e.stopPropagation();togglePin(g);};if(browseMode==='categories')pin.style.display='none';
    pin.onkeydown=e=>{if(e.key==='Enter'||e.key===' ')e.stopPropagation();};
    sum.appendChild(pin);
    det.appendChild(sum);
    const grid=document.createElement('div');grid.className='grid';
    let filledCount=0;
    const fill=()=>{
      if(grid.dataset.filled)return;grid.dataset.filled="1";
      const cap=liteMode?LITE_CARD_CAP:400;
      matches.slice(filledCount,filledCount+cap).forEach(c=>{grid.appendChild(makeCard(c,numberOf.get(c)));});
      filledCount=Math.min(matches.length,filledCount+cap);
      if(filledCount<matches.length){
        if(liteMode){
          const more=document.createElement('button');more.type='button';more.className='showMoreBtn';
          more.textContent='Show more ('+(matches.length-filledCount)+' more)';
          more.onclick=()=>{more.remove();grid.dataset.filled="";fill();};
          grid.appendChild(more);
        }else{
          const d=document.createElement('div');d.className='ch';d.textContent="Showing first 400 of "+matches.length+" — search to narrow it down";grid.appendChild(d);
        }
      }
    };
    if(det.open)fill();
    det.addEventListener('toggle',()=>{
      if(!det.open)return;
      fill();
      const qNow=(document.getElementById('q').value||"").trim();
      if(countryMemoryRestored&&!qNow)rememberGroup(g);
    });
    det.appendChild(grid);
    colAppend(det);
    });
  });
  const anyMatch=!q||channels.some(c=>c.name.toLowerCase().includes(q)||(c.grp||"").toLowerCase().includes(q))||
    favourites.some(c=>c.name.toLowerCase().includes(q)||(c.grp||"").toLowerCase().includes(q))||
    recent.some(c=>c.name.toLowerCase().includes(q)||(c.grp||"").toLowerCase().includes(q));
  if(q&&channels.length&&!anyMatch){
    const empty=document.createElement('div');empty.className='emptySearch';empty.setAttribute('role','status');
    const msg=document.createElement('div');msg.textContent="No matching channels — try clearing search";empty.appendChild(msg);
    const clear=document.createElement('button');clear.type='button';clear.className='clearSearchBtn';clear.textContent="Clear search";
    clear.onclick=()=>{const input=document.getElementById('q');input.value="";render();input.focus();};
    empty.appendChild(clear);list.appendChild(empty);
  }
  preserveOpenGroups=null;
  if(channels.length)countryMemoryRestored=true;
  markPlayingByKey();
}
function groups(){}
function renderFallback(){
  // Last-resort plain list: channels must never vanish because a fancy
  // render step hit a browser quirk. No share-id/dead-mark dependencies.
  list.innerHTML="";
  const groups=new Map();
  channels.forEach(c=>{const g=c.grp||"Other";if(!groups.has(g))groups.set(g,[]);groups.get(g).push(c);});
  const allNames=[...groups.keys()];
  const names=[...orderWithPins(allNames.filter(g=>!g.startsWith("📻"))),
               ...orderWithPins(allNames.filter(g=>g.startsWith("📻")))];
  names.forEach(g=>{
    const items=groups.get(g);
    const det=document.createElement('details');det.className='country';
    const fbRestore=(!(location.hash||'').includes('channel=')&&lastGroup&&groups.has(lastGroup))?lastGroup:null;
    if(g===defaultOpenGroup(names,fbRestore))det.open=true;
    const sum=document.createElement('summary');sum.textContent=g+" — "+items.length.toLocaleString("en-GB")+" channels";det.appendChild(sum);
    const grid=document.createElement('div');grid.className='grid';
    items.slice(0,400).forEach((c,i)=>{
      const b=document.createElement('button');b.type='button';b.className='ch';b.textContent=(i+1)+'. '+c.name;
      b.onclick=()=>{try{play(c,b);}catch(e){try{v.src=c.url;const p=v.play();if(p&&p.catch)p.catch(()=>{});}catch(_){}}};
      grid.appendChild(b);
    });
    det.appendChild(grid);list.appendChild(det);
  });
}
function loadText(text,label){
  const parsed=parse(text||"",label?'user':'unknown');
  if(!parsed.length)return 0;
  channels=label?parsed:parsed.concat(YOUTUBE_LIVE);
  try{resolveSavedTvg();}catch(e){}
  try{
    render();
    if(channels.length&&channelFilter==="all"&&!list.children.length)renderFallback();
  }catch(e){
    try{renderFallback();}catch(_){}
  }
  now.textContent="Select a channel";
  try{resolveSharedLink();}catch(e){}
  if(label)document.getElementById('ownStatus').textContent=label+": "+channels.length.toLocaleString("en-GB")+" channels loaded.";
  return channels.length;
}
let loadGeneration=0;
async function fetchPlaylistText(url){
  let controller=null,timer=null;
  try{
    if(typeof AbortController!=="undefined"){
      controller=new AbortController();
      timer=setTimeout(()=>{try{controller.abort();}catch(e){}},15000);
    }
  }catch(e){controller=null;}
  try{
    const opts={cache:"no-store"};
    if(controller)opts.signal=controller.signal;
    const r=await fetch(url,opts);
    if(!r.ok)throw new Error("fetch failed "+r.status);
    return await r.text();
  }finally{
    if(timer)clearTimeout(timer);
  }
}
async function load(url){
  const gen=++loadGeneration;
  now.textContent="Loading channels…";
  try{
    const text=await fetchPlaylistText(url);
    if(gen!==loadGeneration)return;
    if(!loadText(text))throw new Error("no channels");
  }catch(e){
    if(gen===loadGeneration)now.textContent="Could not load that link. Check it and try again.";
  }
}
async function loadDefault(){
  const gen=++loadGeneration;
  now.textContent="Loading channels…";
  // Same-site copy first (GitHub Pages serves eagle-tv.m3u beside this
  // page), raw GitHub second. One blocked/slow source must not leave
  // the player with no channels.
  for(const url of DEFAULT_SOURCES){
    try{
      const text=await fetchPlaylistText(url);
      if(gen!==loadGeneration)return;
      if(loadText(text))return;
    }catch(e){
      if(gen!==loadGeneration)return;
    }
  }
  if(gen!==loadGeneration)return;
  now.textContent="Could not load channels. Check your connection, then tap Retry. ";
  const retry=document.createElement('button');
  retry.type='button';retry.textContent='↻ Retry channels';
  retry.onclick=()=>loadDefault();
  now.appendChild(retry);
}
try{
  const qInput=document.getElementById('q');
  if(qInput&&!(location.hash||'').includes('channel='))qInput.value="";
}catch(e){}
loadDefault();
let searchDebounce=null;
document.getElementById('q').oninput=()=>{
  if(!liteMode){render();return;}
  if(searchDebounce)clearTimeout(searchDebounce);
  searchDebounce=setTimeout(render,250);
};
document.getElementById('loadOwn').onclick=()=>{
  const u=document.getElementById('own').value.trim();
  if(u)load(u);
};
document.getElementById('ownFileLabel').onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();document.getElementById('ownFile').click();}};
document.getElementById('ownFile').onchange=async e=>{
  const file=e.target.files&&e.target.files[0];e.target.value="";
  if(!file)return;
  const status=document.getElementById('ownStatus');
  status.textContent="Reading "+file.name+" on this device…";
  try{
    const count=loadText(await file.text(),file.name);
    if(!count)status.textContent="No channels found in "+file.name+" — please choose an M3U playlist file. Your Eagle TV channels are unchanged.";
  }catch(err){
    status.textContent="Could not read "+file.name+" — please try another M3U file. Your Eagle TV channels are unchanged.";
  }
};
// Picture in Picture for the existing player. Full Screen lives on
// the video's own controls (top corner) — no duplicate button here.
const playerMsg=document.getElementById('playerMsg');
document.getElementById('pipBtn').onclick=async()=>{
  playerMsg.textContent="";
  if(!v.src&&!hls){playerMsg.textContent="Pick a channel first, then tap Picture in Picture.";return;}
  try{
    if(document.pictureInPictureElement)await document.exitPictureInPicture();
    else if(document.pictureInPictureEnabled&&v.requestPictureInPicture)await v.requestPictureInPicture();
    else if(v.webkitSetPresentationMode)v.webkitSetPresentationMode(v.webkitPresentationMode==="picture-in-picture"?"inline":"picture-in-picture");
    else playerMsg.textContent="Picture in Picture is not available in this browser.";
  }catch(e){playerMsg.textContent="Picture in Picture could not start in this browser.";}
};
// 📺 Cast to TV: AirPlay picker on Apple devices, Remote Playback
// (Chromecast etc.) elsewhere. The button only appears when the
// browser reports a real target — never a fake button.
(function(){
  const btn=document.getElementById('castBtn');if(!btn)return;
  let airplay=false,remote=false;
  const sync=()=>{btn.hidden=!(airplay||remote);};
  if(window.WebKitPlaybackTargetAvailabilityEvent&&v.webkitShowPlaybackTargetPicker){
    v.addEventListener('webkitplaybacktargetavailabilitychanged',e=>{airplay=e.availability==='available';sync();});
  }
  if(v.remote&&typeof v.remote.watchAvailability==='function'&&typeof v.remote.prompt==='function'){
    v.remote.watchAvailability(a=>{remote=!!a;sync();}).catch(()=>{remote=false;sync();});
  }
  btn.onclick=async()=>{
    playerMsg.textContent="";
    if(!v.src&&!hls){playerMsg.textContent="Pick a channel first, then tap Cast.";return;}
    try{
      if(airplay&&v.webkitShowPlaybackTargetPicker)v.webkitShowPlaybackTargetPicker();
      else if(remote)await v.remote.prompt();
      else playerMsg.textContent="No TV found to cast to — check it is on the same Wi-Fi.";
    }catch(e){
      if(e&&e.name==='NotFoundError')playerMsg.textContent="No TV found to cast to — check it is on the same Wi-Fi.";
      else if(!(e&&e.name==='AbortError'))playerMsg.textContent="Cast could not start here.";
    }
  };
})();
// ⌨️ Spatial arrow-key / TV-remote navigation: Left/Right move across
// TV list -> player tools -> radio list by on-screen position, Up/Down
// move to the nearest control above/below. Typing fields and <select>
// Up/Down keep their native behaviour; Escape steps back predictably.
function remoteFocusables(){
  return [...document.querySelectorAll('.ch[tabindex="0"],details.country summary,button:not(.favBtn):not(:disabled),.uploadBtn,select,a[href]')]
    .filter(el=>el.getClientRects().length&&getComputedStyle(el).visibility!=='hidden');
}
// __SPATIAL_PURE_START__
function spatialScore(cur,cand,dir){
  const cx=cur.left+cur.width/2,cy=cur.top+cur.height/2;
  const tx=cand.left+cand.width/2,ty=cand.top+cand.height/2;
  let primary,cross;
  if(dir==='ArrowRight'){if(tx<=cx+4)return Infinity;primary=Math.max(0,cand.left-cur.right);cross=Math.abs(ty-cy);}
  else if(dir==='ArrowLeft'){if(tx>=cx-4)return Infinity;primary=Math.max(0,cur.left-cand.right);cross=Math.abs(ty-cy);}
  else if(dir==='ArrowDown'){if(ty<=cy+4)return Infinity;primary=Math.max(0,cand.top-cur.bottom);cross=Math.abs(tx-cx);}
  else{if(ty>=cy-4)return Infinity;primary=Math.max(0,cur.top-cand.bottom);cross=Math.abs(tx-cx);}
  return primary+cross*2.5;
}
// __SPATIAL_PURE_END__
function focusRemote(el){
  if(!el)return;
  el.focus();
  try{el.scrollIntoView({block:'nearest',inline:'nearest',behavior:scrollBehavior()});}catch(e){}
}
document.addEventListener('keydown',e=>{
  const t=e.target;
  const typing=t&&t.matches&&t.matches('input,textarea,[contenteditable="true"]');
  if(e.key==='Escape'){
    if(typing||(t&&t.matches&&t.matches('select'))||t===v)return; // native behaviour
    if(document.body.classList.contains('eagleCinema'))return; // cinema handler restores
    const det=t&&t.closest?t.closest('details.country'):null;
    if(det){
      const sum=det.querySelector('summary');
      if(t===sum&&det.open){det.open=false;focusRemote(sum);e.preventDefault();}
      else if(t!==sum){focusRemote(sum);e.preventDefault();}
      return;
    }
    if(t&&t.closest&&t.closest('#playerTools')){
      const playing=document.querySelector('.ch.playing');
      focusRemote(playing&&playing.getClientRects().length?playing:document.querySelector('#list details.country summary'));
      e.preventDefault();
    }
    return;
  }
  if(!['ArrowDown','ArrowUp','ArrowRight','ArrowLeft'].includes(e.key))return;
  if(t&&t.matches&&t.matches('select')&&!['ArrowLeft','ArrowRight'].includes(e.key))return;
  if(typing||t===v)return;
  const items=remoteFocusables();
  if(!items.length)return;
  let current=document.activeElement;
  if(current&&current.classList&&current.classList.contains('favBtn'))current=current.closest('.ch');
  if(!items.includes(current)){
    e.preventDefault();
    focusRemote(e.key==='ArrowUp'||e.key==='ArrowLeft'?items[items.length-1]:items[0]);
    return;
  }
  const cur=current.getBoundingClientRect();
  let best=null,bestScore=Infinity;
  items.forEach(el=>{
    if(el===current)return;
    // A summary and its pin button overlap; don't treat parent/child as neighbours.
    if(el.contains(current)||current.contains(el))return;
    const score=spatialScore(cur,el.getBoundingClientRect(),e.key);
    if(score<bestScore){bestScore=score;best=el;}
  });
  if(!best){
    // Edge of the screen: hand off between zones instead of getting stuck.
    const tools=[...document.querySelectorAll('#playerTools button:not(:disabled),#playerTools select')].filter(el=>el.getClientRects().length);
    const cols=[...document.querySelectorAll('#list > div')];
    const inTools=current.closest&&current.closest('#playerTools');
    const colIndex=cols.findIndex(c=>c.contains(current));
    if(e.key==='ArrowLeft'&&colIndex===0)best=tools[tools.length-1];
    else if(e.key==='ArrowRight'&&colIndex>0)best=tools[0];
    else if(inTools&&(e.key==='ArrowLeft'||e.key==='ArrowRight')){
      const col=cols[e.key==='ArrowLeft'?0:cols.length-1];
      if(col)best=col.querySelector('details.country summary,.ch[tabindex="0"]');
    }
    else if(e.key==='ArrowDown'||e.key==='ArrowUp'){
      const i=items.indexOf(current),forward=e.key==='ArrowDown';
      best=items[(i+(forward?1:-1)+items.length)%items.length];
    }
  }
  if(best){e.preventDefault();focusRemote(best);}
});


// 🦅 Tuning overlay, 📱 Media Session, 📤 Share this channel
const tuneOverlay=document.getElementById('tuneOverlay'),tuneText=document.getElementById('tuneText'),shareBtn=document.getElementById('shareBtn');
let tuneDelay=null,tuneTimeout=null,tuneErrorTimer=null,tuneBufferDelay=null,tuneWatch=null,tuneLastTime=null,tuneLastAdvanceAt=0,tuneStartedGen=0;
function cleanItemName(x){return (x||"").replace(/^📻\s*/,"").trim();}
function tuneClearTimers(){if(tuneDelay)clearTimeout(tuneDelay);if(tuneTimeout)clearTimeout(tuneTimeout);if(tuneErrorTimer)clearTimeout(tuneErrorTimer);if(tuneBufferDelay)clearTimeout(tuneBufferDelay);if(tuneWatch)clearInterval(tuneWatch);tuneDelay=null;tuneTimeout=null;tuneErrorTimer=null;tuneBufferDelay=null;tuneWatch=null;}
function tuneHide(){tuneClearTimers();tuneOverlay.classList.remove('show','error');tuneOverlay.style.display='none';}
function tuneMarkStarted(gen){
  if(gen!==playGeneration)return;
  tuneStartedGen=gen;hasPlayedCurrent=true;expectedSwitchPause=false;userPausedCurrent=false;
  if(!connectionOffline)connectionStatusSet("");
  if(currentItem)clearDead(currentItem);
  if(currentItem)markVerifiedLocal(currentItem);
  if(typeof clearDiagnostic==='function')clearDiagnostic();
  if(currentWasFallback&&currentItem)addRecent(currentItem);
  currentWasFallback=false;cancelFallback();tuneHide();syncHashToCurrent();
}
function tuneMarkProgress(){
  const t=Number(v.currentTime)||0;
  if(tuneLastTime===null){tuneLastTime=t;tuneLastAdvanceAt=Date.now();return false;}
  if(t<=tuneLastTime+0.05)return false;
  tuneLastTime=t;tuneLastAdvanceAt=Date.now();
  if(!currentItem||v.paused||v.ended)return true;
  if(!tuneOverlay.classList.contains('error'))tuneMarkStarted(playGeneration);
  return true;
}
function tuneStartWatch(){
  if(tuneWatch)return;
  tuneWatch=setInterval(()=>{
    if(!currentItem||v.paused||v.ended){
      if(!tuneOverlay.classList.contains('error'))tuneHide();
      return;
    }
    if(tuneStartedGen===playGeneration||hasPlayedCurrent){if(!tuneOverlay.classList.contains('error'))tuneHide();return;}
    if(!v.paused&&v.readyState>=2){tuneMarkStarted(playGeneration);return;}
    tuneMarkProgress();
  },400);
}
function tuneShowError(message){
  tuneClearTimers();
  tuneText.textContent=message||"Couldn't play this one — try another channel";
  tuneOverlay.style.display='';tuneOverlay.classList.add('show','error');
  tuneErrorTimer=setTimeout(tuneHide,5000);
}
function tuneError(){if(currentItem)handleFatal(currentGeneration,{source:'tuning',details:'tuning error'});}
function tuneStart(gen,message,immediate){
  tuneClearTimers();tuneStartedGen=0;tuneOverlay.style.display='';
  tuneLastTime=null;tuneLastAdvanceAt=Date.now();
  tuneOverlay.classList.remove('show','error');
  tuneText.textContent=message||"🦅 Tuning in…";
  tuneStartWatch();
  if(immediate&&tuneStartedGen!==gen)tuneOverlay.classList.add('show');
  else tuneDelay=setTimeout(()=>{
    if(gen!==playGeneration||!currentItem||hasPlayedCurrent||tuneStartedGen===gen)return;
    if(!v.paused&&v.readyState>=2){tuneMarkStarted(gen);return;}
    if(tuneMarkProgress())return;
    tuneOverlay.style.display='';tuneOverlay.classList.add('show');tuneStartWatch();
  },400);
  tuneTimeout=setTimeout(()=>{
    if(gen!==playGeneration||!currentItem||hasPlayedCurrent||tuneStartedGen===gen||v.paused||v.ended)return;
    if(!v.paused&&v.readyState>=2){tuneMarkStarted(gen);return;}
    if(tuneMarkProgress())return;
    if(isConnectionSuppressed())return; // reconnect reload will restart tuning
    if(v.readyState<2)handleFatal(gen,{source:'timeout',details:'no playback within 20s'});
  },20000);
}
function tuneBuffering(){
  // Decisive rule: centre spinner is only for first tuning-in. Once this
  // selection has started, waiting/stalled must never cover the picture
  // again (iOS fires these spuriously and currentTime can look frozen on
  // live streams even while video is playing).
  if(tuneStartedGen===playGeneration||hasPlayedCurrent){tuneHide();return;}
  if(currentItem&&!v.paused&&v.readyState>=2)tuneMarkStarted(playGeneration);
}
['waiting','stalled'].forEach(ev=>v.addEventListener(ev,tuneBuffering));
v.addEventListener('timeupdate',()=>{if(currentItem&&!v.paused&&v.readyState>=2)tuneMarkStarted(playGeneration);else tuneMarkProgress();});
v.addEventListener('playing',()=>{tuneLastTime=Number(v.currentTime)||0;tuneLastAdvanceAt=Date.now();tuneMarkStarted(playGeneration);});
['canplay','canplaythrough','loadeddata'].forEach(ev=>v.addEventListener(ev,()=>{if(currentItem&&!v.paused&&v.readyState>=2)tuneMarkStarted(playGeneration);else if(hasPlayedCurrent)tuneHide();}));
v.addEventListener('play',()=>{userPausedCurrent=false;});
v.addEventListener('pause',()=>{
  if(expectedSwitchPause){expectedSwitchPause=false;return;}
  userPausedCurrent=true;
  if(offlineResume){offlineResume=null;connectionStatusSet("");}
  cancelFallback();
  if(!tuneOverlay.classList.contains('error'))tuneHide();
});
v.addEventListener('ended',()=>{cancelFallback();tuneHide();});
v.addEventListener('error',()=>{
  if(!currentItem)return;
  if(Date.now()<teardownSuppressUntil)return; // our own tear-down clearing src
  if(v.error&&v.error.code===1)return; // MEDIA_ERR_ABORTED: user/switch abort
  handleFatal(currentGeneration,{source:'native',details:'media error '+(v.error?v.error.code:'?'),message:v.error&&v.error.message?v.error.message:''});
});

function mediaSync(){
  try{
    if('mediaSession' in navigator)navigator.mediaSession.playbackState=v.ended?'none':(v.paused?'paused':'playing');
  }catch(e){}
}
function mediaSet(ch,isRadio){
  try{
    if(!('mediaSession' in navigator)||typeof MediaMetadata==='undefined')return;
    const artwork=[];
    if(ch.logo&&/^https:\/\//i.test(ch.logo))artwork.push({src:ch.logo,sizes:'512x512'});
    const eagleImg=document.querySelector('#eagleMark img');
    if(eagleImg&&eagleImg.src)artwork.push({src:eagleImg.src,sizes:'512x512',type:'image/jpeg'});
    const metadata={
      title:cleanItemName(ch.name)||'Eagle TV',
      artist:'Eagle TV',
      album:cleanItemName(ch.grp)||(isRadio?'Radio':'TV'),
      artwork:artwork
    };
    try{navigator.mediaSession.metadata=new MediaMetadata(metadata);}
    catch(e){metadata.artwork=[];navigator.mediaSession.metadata=new MediaMetadata(metadata);}
    const handlers={
      play:()=>{v.play().catch(()=>{});},
      pause:()=>{cancelFallback();v.pause();},
      stop:()=>{cancelFallback();v.pause();try{v.currentTime=0;}catch(e){} mediaSync();},
      previoustrack:()=>mediaZap(-1),
      nexttrack:()=>mediaZap(1)
    };
    Object.keys(handlers).forEach(action=>{
      try{navigator.mediaSession.setActionHandler(action,handlers[action]);}catch(e){}
    });
    mediaSync();
  }catch(e){}
}
['play','playing','pause','ended','emptied'].forEach(ev=>v.addEventListener(ev,mediaSync));

function shareIdOf(ch){
  if(ch&&typeof ch==='object'&&shareIdCache.has(ch))return shareIdCache.get(ch);
  const text=(ch.url||"")+"\n"+(ch.name||"")+"\n"+(ch.grp||"");
  let h1=0x811c9dc5,h2=0x01000193;
  for(let i=0;i<text.length;i++){
    const code=text.charCodeAt(i);
    h1=Math.imul(h1^code,0x01000193)>>>0;
    h2=Math.imul(h2^(code+((i%251)+1)),0x85ebca6b)>>>0;
    h2=(h2^(h2>>>13))>>>0;
  }
  const id=h1.toString(16).padStart(8,'0')+h2.toString(16).padStart(8,'0');
  if(ch&&typeof ch==='object')shareIdCache.set(ch,id);
  return id;
}
function shareUrlOf(ch){
  return location.origin+location.pathname+'#channel='+shareIdOf(ch)+'&name='+encodeURIComponent(cleanItemName(ch.name))+'&group='+encodeURIComponent(cleanItemName(ch.grp));
}
function shareSync(){shareBtn.classList.toggle('show',!!currentItem);}
function syncHashToCurrent(){
  if(!currentItem||!window.history||!history.replaceState)return;
  const hash='#channel='+shareIdOf(currentItem)+'&name='+encodeURIComponent(cleanItemName(currentItem.name))+'&group='+encodeURIComponent(cleanItemName(currentItem.grp));
  if(location.hash===hash)return;
  try{
    history.replaceState(null,'',location.pathname+location.search+hash);
    pendingShare=parseSharedHash();sharedResolvedId=pendingShare?pendingShare.id:'';
  }catch(e){}
}
async function copyShareLink(url){
  if(navigator.clipboard&&navigator.clipboard.writeText){
    await navigator.clipboard.writeText(url);return true;
  }
  const ta=document.createElement('textarea');
  ta.value=url;ta.setAttribute('readonly','');ta.style.position='fixed';ta.style.opacity='0';
  document.body.appendChild(ta);ta.select();
  let ok=false;
  try{ok=document.execCommand('copy');}catch(e){}
  ta.remove();return ok;
}
let shareToastTimer=null;
function showShareToast(text){
  const el=document.getElementById('shareToast');if(!el)return;
  el.textContent=text;el.classList.add('show');
  if(shareToastTimer)clearTimeout(shareToastTimer);
  shareToastTimer=setTimeout(()=>el.classList.remove('show'),2600);
}
shareBtn.onclick=async()=>{
  if(!currentItem)return;
  const url=shareUrlOf(currentItem);
  const title='Eagle TV — '+cleanItemName(currentItem.name);
  const text='Watch/listen to '+cleanItemName(currentItem.name)+' on Eagle TV';
  const msg=document.getElementById('playerMsg');
  if(navigator.share){
    try{await navigator.share({title:title,text:text,url:url});return;}
    catch(e){if(e&&e.name==='AbortError')return;}
  }
  try{
    const copied=await copyShareLink(url);msg.textContent=copied?'Share link copied.':'Could not copy the share link in this browser.';showShareToast(copied?'🔗 Link copied':'Could not copy link');
  }catch(e){msg.textContent='Could not copy the share link in this browser.';showShareToast('Could not copy link');}
};
function parseSharedHash(){
  const hash=(location.hash||'').replace(/^#/,'');
  if(!hash)return null;
  const params=new URLSearchParams(hash);
  const id=params.get('channel');
  if(!id)return null;
  return {id:id,name:params.get('name')||'',group:params.get('group')||''};
}
let pendingShare=parseSharedHash(),sharedResolvedId='';
function resolveSharedLink(){
  if(!pendingShare||!channels.length)return false;
  if(sharedResolvedId===pendingShare.id)return true;
  const item=channels.find(c=>shareIdOf(c)===pendingShare.id);
  const msg=document.getElementById('playerMsg');
  if(!item){
    if(pendingShare.name){
      const q=document.getElementById('q');
      q.value=pendingShare.name;render();
      msg.textContent='That shared channel is not in today’s list — showing closest matches.';
      now.textContent='Shared channel not found.';
    }else{
      msg.textContent='That shared channel is not in today’s list.';
    }
    return false;
  }
  sharedResolvedId=pendingShare.id;
  const q=document.getElementById('q');
  q.value=cleanItemName(item.name);render();
  let card=null;
  document.querySelectorAll('.ch').forEach(el=>{if(el.dataset.key===keyOf(item))card=el;});
  if(card){
    card.classList.add('sharedFound');
    setTimeout(()=>card.classList.remove('sharedFound'),6000);
  }
  msg.textContent='Shared channel found: '+cleanItemName(item.name);
  play(item,card,{shared:true});
  return true;
}
window.addEventListener('hashchange',()=>{
  pendingShare=parseSharedHash();sharedResolvedId='';
  continueSync();
  resolveSharedLink();
});
shareSync();
const diagBtn=document.getElementById('diagBtn');if(diagBtn)diagBtn.onclick=copyDiagnostic;

// 🔴 Live catch-up, 🖼️ Fit/Fill, ⭐ Favourites backup
const liveBtn=document.getElementById('liveBtn'),aspectBtn=document.getElementById('aspectBtn');
const LS_ASPECT='eagleTvAspectMode';
let aspectMode='fit';
try{aspectMode=localStorage.getItem(LS_ASPECT)==='fill'?'fill':'fit';}catch(e){}
function itemIsRadio(ch){return !!ch&&(((ch.grp||"").startsWith("📻"))||((ch.name||"").startsWith("📻")));}
function liveTarget(){
  // Returns {target,threshold} for a live stream, or null for radio/VOD/no edge.
  if(!currentItem||itemIsRadio(currentItem)||v.ended)return null;
  if(hls){
    const pos=hls.liveSyncPosition;
    if(typeof pos==='number'&&Number.isFinite(pos)&&pos>0)
      return {target:pos,threshold:12}; // liveSyncPosition already sits a few segments behind the edge
    return null; // hls.js reports no live sync point for VOD
  }
  try{
    const seek=v.seekable;
    if(!seek||!seek.length)return null;
    const start=seek.start(seek.length-1),end=seek.end(seek.length-1);
    if(!Number.isFinite(end)||end<=0)return null;
    const liveWindow=v.duration===Infinity||start>0.5;
    if(!liveWindow)return null; // finite VOD: seekable starts at 0
    return {target:Math.max(start,end-3),threshold:20,edge:end};
  }catch(e){return null;}
}
function liveBehindState(info,currentTime){
  if(!info||typeof currentTime!=='number'||!Number.isFinite(currentTime))return null;
  const behind=info.target-currentTime;
  return {behind:behind,isBehind:behind>info.threshold};
}
function liveSync(){
  if(!liveBtn)return;
  const info=liveTarget();
  const state=info?liveBehindState(info,Number(v.currentTime)):null;
  if(!info||!state){liveBtn.classList.remove('show','behind');liveBtn.disabled=true;return;}
  liveBtn.classList.add('show');
  liveBtn.classList.toggle('behind',state.isBehind);
  liveBtn.disabled=!state.isBehind;
  if(state.isBehind){
    const secs=Math.round(state.behind);
    const label=secs>=60?Math.floor(secs/60)+'m '+(secs%60)+'s':secs+'s';
    liveBtn.textContent='⏩ Catch up to LIVE';
    liveBtn.title='You are about '+label+' behind live — tap to jump back to real time';
    liveBtn.setAttribute('aria-label','Catch up to live, about '+label+' behind');
  }else{
    liveBtn.textContent='● LIVE';
    liveBtn.title='You are watching live';
    liveBtn.setAttribute('aria-label','Watching live');
  }
}
if(liveBtn)liveBtn.onclick=()=>{
  const info=liveTarget();
  if(!info)return;
  try{v.currentTime=info.target;}catch(e){return;}
  userPausedCurrent=false;
  const p=v.play();if(p&&p.catch)p.catch(()=>{});
  const msg=document.getElementById('playerMsg');
  if(msg)msg.textContent='⏩ Back to live.';
  setTimeout(liveSync,300);
};
['play','playing','pause','seeked','loadedmetadata','durationchange','ended','emptied'].forEach(ev=>v.addEventListener(ev,liveSync));
setInterval(liveSync,2000);
function aspectSync(){
  if(!aspectBtn)return;
  const radio=itemIsRadio(currentItem);
  aspectBtn.style.display=radio?'none':'';
  const fill=aspectMode==='fill'&&!radio;
  aspectBtn.textContent=fill?'🖼️ Fill':'🖼️ Fit';
  aspectBtn.setAttribute('aria-pressed',fill?'true':'false');
  aspectBtn.title=fill?'Picture shape: Fill crops to fill the screen — tap for Fit (whole picture)':'Picture shape: Fit shows the whole picture — tap for Fill (crop to fill the screen)';
  // Radio wallpaper is a separate element and is never touched here.
  v.style.objectFit=fill?'cover':'contain';
  v.style.height=fill?'min(56vh,56.25vw)':'';
}
if(aspectBtn)aspectBtn.onclick=()=>{
  aspectMode=aspectMode==='fill'?'fit':'fill';
  try{localStorage.setItem(LS_ASPECT,aspectMode);}catch(e){}
  aspectSync();
  const msg=document.getElementById('playerMsg');
  if(msg)msg.textContent=aspectMode==='fill'?'🖼️ Fill: picture cropped to fill the screen.':'🖼️ Fit: whole picture shown.';
};
aspectSync();liveSync();

// ⚙️ Quality picker (hls.js levels only) + 💬 CC subtitles toggle
// __QUALITY_CC_PURE_START__
function qualityLevelLabel(level,index){
  if(!level)return 'Level '+(index+1);
  const h=Number(level.height)||0;
  const kbps=level.bitrate?Math.round(level.bitrate/1000):0;
  if(h>0)return h+'p'+(kbps?' · '+kbps+' kbps':'');
  if(kbps>0)return kbps+' kbps';
  return 'Level '+(index+1);
}
function isCaptionKind(kind){return kind==='subtitles'||kind==='captions';}
// Connection-aware quality: data-saver / slow networks cap Auto quality.
// Returns max height (0 = no cap). User cap and connection cap combine
// by taking the lower of the two.
function connectionQualityCap(saveData,effectiveType){
  const t=String(effectiveType||'').toLowerCase();
  if(t==='slow-2g'||t==='2g')return 360;
  if(saveData&&t==='3g')return 480;
  if(saveData||t==='3g')return 720;
  return 0;
}
function effectiveQualityCap(userCap,connCap){
  const caps=[Number(userCap)||0,Number(connCap)||0].filter(c=>c>0);
  return caps.length?Math.min(...caps):0;
}
function qualityCapIndex(levels,capHeight){
  if(!Array.isArray(levels)||!levels.length||!(capHeight>0))return -1;
  let best=-1,bestScore=-1,lowest=-1,lowestScore=Infinity;
  levels.forEach((l,i)=>{
    const h=Number(l&&l.height)||0,br=Number(l&&l.bitrate)||0;
    const score=(h||9999)*10000000+br;
    if(score<lowestScore){lowestScore=score;lowest=i;}
    if(h>0&&h<=capHeight&&score>bestScore){bestScore=score;best=i;}
  });
  return best>=0?best:lowest;
}
function qualityCapHeights(levels){
  const hs=[...new Set((levels||[]).map(l=>Number(l&&l.height)||0).filter(h=>h>0))];
  return hs.sort((a,b)=>b-a);
}
function audioTrackLabel(track,index){
  if(!track)return 'Audio '+(index+1);
  const lang=String(track.lang||track.language||'').trim();
  let langName='';
  if(lang){
    try{langName=new Intl.DisplayNames(['en'],{type:'language'}).of(lang.split('-')[0])||'';}catch(e){}
  }
  const name=String(track.name||track.label||'').trim();
  const parts=[];
  if(langName&&name.toLowerCase()!==langName.toLowerCase())parts.push(langName);
  if(name)parts.push(name);
  if(!parts.length&&lang)parts.push(lang.toUpperCase());
  return parts.length?parts.join(' · '):('Audio '+(index+1));
}
function prewarmOriginOf(url){
  try{
    const u=new URL(String(url||''));
    return u.protocol==='https:'?u.origin:'';
  }catch(e){return '';}
}
function prewarmAllowed(origin,saveData,seenCount,cap){
  return !!origin&&!saveData&&seenCount<cap;
}
// __QUALITY_CC_PURE_END__
let qualitySig='',ccAppliedSig='',audioSig='';
// Remembered quality cap (max height, 0 = Auto with no cap). The picker
// sets a cap rather than fixing one exact level, so Auto still adapts
// underneath it and the choice carries across channels/devices visits.
let qualityCapHeight=0;
try{qualityCapHeight=Math.max(0,parseInt(localStorage.getItem('eagleTvQualityCap')||'0',10)||0);}catch(e){}
function currentConnectionCap(){
  try{
    const c=navigator.connection||{};
    return connectionQualityCap(!!c.saveData,c.effectiveType);
  }catch(e){return 0;}
}
function qualityApplyCap(){
  if(!hls||!Array.isArray(hls.levels)||hls.levels.length<2)return;
  const cap=effectiveQualityCap(qualityCapHeight,currentConnectionCap());
  try{
    hls.autoLevelCapping=qualityCapIndex(hls.levels,cap);
    if(cap>0&&typeof hls.currentLevel==='number'&&hls.currentLevel>=0){
      const cur=hls.levels[hls.currentLevel];
      if(cur&&(Number(cur.height)||0)>cap)hls.nextLevel=hls.autoLevelCapping;
    }
  }catch(e){}
}
function qualityCcReset(){
  qualitySig='';ccAppliedSig='';
  const sel=document.getElementById('qualitySel'),cc=document.getElementById('ccBtn'),audio=document.getElementById('audioSel');
  audioSig='';
  if(sel){sel.classList.remove('show','manual');sel.innerHTML='<option value="0">⚙️ Quality: Auto</option>';sel.value='0';}
  if(cc)cc.classList.remove('show');
  if(audio){audio.classList.remove('show');audio.innerHTML='<option value="0">🔊 Audio</option>';}
}
function qualitySync(){
  const sel=document.getElementById('qualitySel');
  if(!sel)return;
  // Native HLS (iPhone) exposes no level list: picker stays hidden there.
  const levels=(hls&&Array.isArray(hls.levels))?hls.levels:[];
  if(!currentItem||itemIsRadio(currentItem)||levels.length<2){
    sel.classList.remove('show');return;
  }
  qualityApplyCap();
  const heights=qualityCapHeights(levels);
  const connCap=currentConnectionCap();
  const sig=heights.join('|')+'#'+qualityCapHeight+'#'+connCap;
  if(sig!==qualitySig){
    qualitySig=sig;
    sel.innerHTML='';
    const auto=document.createElement('option');auto.value='0';sel.appendChild(auto);
    heights.forEach(h=>{
      const o=document.createElement('option');o.value=String(h);
      o.textContent='⚙️ Up to '+h+'p';sel.appendChild(o);
    });
    // If remembered cap is not offered here, keep it selected as a
    // temporary option so the preference is not silently lost.
    if(qualityCapHeight>0&&!heights.includes(qualityCapHeight)){
      const o=document.createElement('option');o.value=String(qualityCapHeight);
      o.textContent='⚙️ Up to '+qualityCapHeight+'p';sel.appendChild(o);
    }
    sel.value=String(qualityCapHeight);
  }
  const autoOpt=sel.querySelector('option[value="0"]');
  if(autoOpt){
    const cur=(typeof hls.currentLevel==='number'&&levels[hls.currentLevel])?qualityLevelLabel(levels[hls.currentLevel],hls.currentLevel).split(' · ')[0]:'';
    autoOpt.textContent='⚙️ Quality: Auto'+(connCap?' (data saver, max '+connCap+'p)':'')+(cur?' · '+cur:'');
  }
  sel.classList.toggle('manual',qualityCapHeight>0);
  sel.title=qualityCapHeight>0
    ?'Quality cap remembered: Auto up to '+qualityCapHeight+'p on every channel'
    :'Quality: Auto adapts to your connection; choose “Up to …” to cap it on every channel';
  sel.classList.add('show');
}
function nativeCaptionTracks(){
  try{return Array.from(v.textTracks||[]).filter(t=>isCaptionKind(t.kind));}catch(e){return[];}
}
function ccAvailable(){
  if(!currentItem||itemIsRadio(currentItem))return false;
  if(hls)return Array.isArray(hls.subtitleTracks)&&hls.subtitleTracks.length>0;
  return nativeCaptionTracks().length>0;
}
function ccApply(){
  if(hls){
    try{
      hls.subtitleDisplay=ccOn;
      if(ccOn&&hls.subtitleTracks&&hls.subtitleTracks.length&&hls.subtitleTrack<0)hls.subtitleTrack=0;
      if(!ccOn)hls.subtitleTrack=-1;
    }catch(e){}
    return;
  }
  const tracks=nativeCaptionTracks();
  tracks.forEach((t,i)=>{try{t.mode=(ccOn&&i===0)?'showing':'hidden';}catch(e){}});
}
function ccSync(){
  const btn=document.getElementById('ccBtn');
  if(!btn)return;
  if(!ccAvailable()){btn.classList.remove('show');return;}
  btn.classList.add('show');
  btn.setAttribute('aria-pressed',ccOn?'true':'false');
  btn.textContent=ccOn?'CC On':'CC';
  btn.title=ccOn?'Subtitles on — tap to turn off':'Subtitles available — tap to turn on';
  // Apply the remembered preference once per new track set, so a viewer's
  // own change in the native controls is not fought every few seconds.
  const sig=(currentItem?keyOf(currentItem):'')+'|'+(hls?('hls'+hls.subtitleTracks.length):('nat'+nativeCaptionTracks().length));
  if(sig!==ccAppliedSig){ccAppliedSig=sig;ccApply();}
}
// 🔊 Audio language switcher: hidden unless the stream really carries
// more than one audio track (hls.js audioTracks, or native audioTracks
// where the browser exposes them, e.g. some Safari/LG builds).
function audioTracksList(){
  if(!currentItem||itemIsRadio(currentItem))return [];
  if(hls)return Array.isArray(hls.audioTracks)?hls.audioTracks:[];
  try{return v.audioTracks?Array.from(v.audioTracks):[];}catch(e){return [];}
}
function audioCurrentIndex(tracks){
  if(hls&&typeof hls.audioTrack==='number'&&hls.audioTrack>=0)return hls.audioTrack;
  const i=tracks.findIndex(t=>t&&t.enabled);
  return i>=0?i:0;
}
function audioSync(){
  const sel=document.getElementById('audioSel');
  if(!sel)return;
  const tracks=audioTracksList();
  if(tracks.length<2){sel.classList.remove('show');audioSig='';return;}
  const labels=tracks.map((t,i)=>audioTrackLabel(t,i));
  const sig=(currentItem?keyOf(currentItem):'')+'|'+labels.join('|');
  if(sig!==audioSig){
    audioSig=sig;
    sel.innerHTML='';
    labels.forEach((label,i)=>{
      const o=document.createElement('option');o.value=String(i);
      o.textContent='🔊 '+label;sel.appendChild(o);
    });
  }
  sel.value=String(audioCurrentIndex(tracks));
  sel.classList.add('show');
}
// ⚡ Channel-zap pre-warm: after resting 250ms on a focused/hovered card,
// preconnect to that stream's origin only (DNS+TLS warm-up). No HEAD, no
// fetch of the stream, deduped and capped, skipped on data-saver.
const PREWARM_CAP=24,prewarmSeen=new Map();
let prewarmTimer=null,prewarmCard=null;
function prewarmOrigin(origin){
  const saveData=!!(navigator.connection&&navigator.connection.saveData);
  if(prewarmSeen.has(origin)||!prewarmAllowed(origin,saveData,prewarmSeen.size,PREWARM_CAP))return;
  const link=document.createElement('link');
  link.rel='preconnect';link.href=origin;link.crossOrigin='anonymous';
  link.dataset.eaglePrewarm='1';
  document.head.appendChild(link);
  prewarmSeen.set(origin,link);
}
function prewarmSchedule(card){
  if(liteMode)return;
  if(!card||!card.dataset||!card.dataset.origin)return;
  if(prewarmCard===card&&prewarmTimer)return;
  prewarmCancel();
  prewarmCard=card;
  prewarmTimer=setTimeout(()=>{
    prewarmTimer=null;
    if(prewarmCard===card)prewarmOrigin(card.dataset.origin);
  },250);
}
function prewarmCancel(){
  if(prewarmTimer)clearTimeout(prewarmTimer);
  prewarmTimer=null;prewarmCard=null;
}
document.addEventListener('focusin',e=>{
  const card=e.target&&e.target.closest?e.target.closest('.ch'):null;
  if(card)prewarmSchedule(card);
});
document.addEventListener('focusout',e=>{
  const card=e.target&&e.target.closest?e.target.closest('.ch'):null;
  if(card&&card===prewarmCard&&!(e.relatedTarget&&card.contains(e.relatedTarget)))prewarmCancel();
});
document.addEventListener('mouseover',e=>{
  const card=e.target&&e.target.closest?e.target.closest('.ch'):null;
  if(card)prewarmSchedule(card);
});
document.addEventListener('mouseout',e=>{
  const card=e.target&&e.target.closest?e.target.closest('.ch'):null;
  if(card&&card===prewarmCard&&!(e.relatedTarget&&card.contains(e.relatedTarget)))prewarmCancel();
});
(function(){
  const sel=document.getElementById('qualitySel'),btn=document.getElementById('ccBtn');
  if(sel)sel.onchange=()=>{
    qualityCapHeight=Math.max(0,parseInt(sel.value,10)||0);
    try{localStorage.setItem('eagleTvQualityCap',String(qualityCapHeight));}catch(e){}
    if(hls){try{hls.currentLevel=-1;}catch(e){}} // Auto, under the cap
    qualitySig='';qualitySync();
    const msg=document.getElementById('playerMsg');
    if(msg)msg.textContent=qualityCapHeight>0
      ?'⚙️ Quality cap remembered: Auto up to '+qualityCapHeight+'p on every channel.'
      :'⚙️ Quality: Auto — adjusts to your connection.';
  };
  try{
    if(navigator.connection&&navigator.connection.addEventListener){
      navigator.connection.addEventListener('change',()=>{qualitySig='';qualitySync();});
    }
  }catch(e){}
  if(btn)btn.onclick=()=>{
    ccOn=!ccOn;
    try{localStorage.setItem('eagleTvCc',ccOn?'1':'0');}catch(e){}
    ccAppliedSig='';ccSync();ccApply();
    const msg=document.getElementById('playerMsg');
    if(msg)msg.textContent=ccOn?'💬 Subtitles on.':'💬 Subtitles off.';
  };
  const audio=document.getElementById('audioSel');
  if(audio)audio.onchange=()=>{
    const idx=parseInt(audio.value,10);
    if(Number.isNaN(idx))return;
    const tracks=audioTracksList();
    if(hls){try{hls.audioTrack=idx;}catch(e){}}
    else tracks.forEach((t,i)=>{try{t.enabled=i===idx;}catch(e){}});
    const msg=document.getElementById('playerMsg');
    if(msg)msg.textContent='🔊 Audio: '+audioTrackLabel(tracks[idx],idx)+'.';
    setTimeout(audioSync,300);
  };
  ['loadedmetadata','loadeddata','canplay'].forEach(ev=>v.addEventListener(ev,()=>{ccSync();audioSync();}));
  try{
    if(v.audioTracks&&v.audioTracks.addEventListener){
      v.audioTracks.addEventListener('addtrack',audioSync);
      v.audioTracks.addEventListener('removetrack',audioSync);
      v.audioTracks.addEventListener('change',audioSync);
    }
  }catch(e){}
  try{
    if(v.textTracks&&v.textTracks.addEventListener){
      v.textTracks.addEventListener('addtrack',ccSync);
      v.textTracks.addEventListener('removetrack',ccSync);
    }
  }catch(e){}
})();
setInterval(()=>{qualitySync();ccSync();audioSync();},3000);

// ⭐ Favourites export / import (device-only, no account, no server)
// __FAV_BACKUP_PURE_START__
function sanitizeFavItem(x){
  if(!x||typeof x!=='object'||Array.isArray(x))return null;
  const name=typeof x.name==='string'?x.name.trim().slice(0,300):'';
  const url=typeof x.url==='string'?x.url.trim().slice(0,2000):'';
  if(!name||!/^https?:\/\//i.test(url))return null;
  const logo=(typeof x.logo==='string'&&/^https?:\/\//i.test(x.logo.trim()))?x.logo.trim().slice(0,2000):'';
  return {
    name:name,
    grp:(typeof x.grp==='string'&&x.grp.trim())?x.grp.trim().slice(0,200):'Other',
    url:url,
    logo:logo,
    tvgId:typeof x.tvgId==='string'?x.tvgId.trim().slice(0,300):'',
    tvgName:typeof x.tvgName==='string'?x.tvgName.trim().slice(0,300):'',
    backups:(Array.isArray(x.backups)?x.backups:[])
      .filter(u=>typeof u==='string'&&/^https?:\/\//i.test(u.trim()))
      .map(u=>u.trim().slice(0,2000)).slice(0,3),
    source:cleanSource(x.source),
    verified:x.verified===true,
    backupSources:(Array.isArray(x.backupSources)?x.backupSources:[])
      .map(cleanSource).slice(0,3)
  };
}
function parseFavBackup(text){
  let data;
  try{data=JSON.parse(String(text||''));}catch(e){throw new Error('not-json');}
  const list=Array.isArray(data)?data:(data&&Array.isArray(data.favourites)?data.favourites:(data&&Array.isArray(data.items)?data.items:null));
  if(!list)throw new Error('no-list');
  if(list.length>1000)throw new Error('too-many');
  const seen=new Set(),out=[];
  list.forEach(x=>{
    const item=sanitizeFavItem(x);
    if(!item)return;
    const k=item.url+'|'+item.name;
    if(seen.has(k))return;
    seen.add(k);out.push(item);
  });
  return {items:out,skipped:list.length-out.length};
}
function favBackupText(items){
  return JSON.stringify({app:'Eagle TV',type:'favourites',version:1,exportedAt:new Date().toISOString(),favourites:items.map(sanitizeFavItem).filter(Boolean)},null,2);
}
// __FAV_BACKUP_PURE_END__
function favBackupSetMsg(text){favBackupMsg=text||'';const el=document.querySelector('.favBackupStatus');if(el)el.textContent=favBackupMsg;}
function importFavouritesText(text){
  let parsed;
  try{parsed=parseFavBackup(text);}
  catch(e){
    favBackupSetMsg(e&&e.message==='too-many'
      ?'That backup has too many favourites (over 1,000) — nothing was changed.'
      :'That backup could not be read — please use an Eagle TV favourites file or code. Your favourites are unchanged.');
    return;
  }
  if(!parsed.items.length){
    favBackupSetMsg('No usable favourites found in that backup — your favourites are unchanged.');
    return;
  }
  const have=new Set(favourites.map(keyOf));
  const fresh=parsed.items.filter(item=>!have.has(keyOf(item)));
  const dupes=parsed.items.length-fresh.length;
  if(fresh.length){
    favourites=favourites.concat(fresh); // merge, never replace
    lsSet(LS_FAV,favourites);
  }
  favPasteOpen=false;
  const bits=[];
  bits.push(fresh.length?('⭐ Added '+fresh.length+' favourite'+(fresh.length===1?'':'s')+'.'):'⭐ Those favourites are already here — nothing new to add.');
  if(dupes&&fresh.length)bits.push(dupes+' already saved.');
  if(parsed.skipped)bits.push(parsed.skipped+' unreadable entr'+(parsed.skipped===1?'y was':'ies were')+' skipped.');
  favBackupMsg=bits.join(' ');
  renderTop();refreshStars();markPlayingByKey();
}
function favBackupEl(){
  const box=document.createElement('div');box.className='favBackup';
  const title=document.createElement('div');title.className='favBackupTitle';title.textContent='⭐ Back up favourites';
  const note=document.createElement('div');note.className='favBackupNote';
  note.textContent='Saved on this device. Export a backup, then import it on another screen. Importing adds — never replaces.';
  const row=document.createElement('div');row.className='favBackupRow';
  const exportBtn=document.createElement('button');exportBtn.type='button';exportBtn.textContent='⬇️ Export file';
  const copyBtn=document.createElement('button');copyBtn.type='button';copyBtn.textContent='📋 Copy code';
  const importLabel=document.createElement('label');importLabel.className='uploadBtn';importLabel.tabIndex=0;importLabel.textContent='⬆️ Import file';
  const fileInput=document.createElement('input');fileInput.type='file';fileInput.accept='.json,.txt,application/json,text/plain';fileInput.style.display='none';
  importLabel.appendChild(fileInput);
  const pasteBtn=document.createElement('button');pasteBtn.type='button';pasteBtn.textContent='📥 Paste code';
  row.append(exportBtn,copyBtn,importLabel,pasteBtn);
  const pasteBox=document.createElement('div');pasteBox.className='favBackupPaste'+(favPasteOpen?' show':'');
  const ta=document.createElement('textarea');ta.placeholder='Paste your Eagle TV favourites code here…';ta.setAttribute('aria-label','Paste favourites backup code');
  const pasteImport=document.createElement('button');pasteImport.type='button';pasteImport.textContent='Import pasted code';
  pasteBox.append(ta,pasteImport);
  const status=document.createElement('div');status.className='favBackupStatus';status.setAttribute('aria-live','polite');status.textContent=favBackupMsg;
  box.append(title,note,row,pasteBox,status);
  const emptyMsg='No favourites to back up yet — tap the ☆ star on a channel first.';
  exportBtn.onclick=()=>{
    if(!favourites.length){favBackupSetMsg(emptyMsg);return;}
    try{
      const blob=new Blob([favBackupText(favourites)],{type:'application/json'});
      const url=URL.createObjectURL(blob);
      const a=document.createElement('a');a.href=url;a.download='eagle-tv-favourites.json';
      document.body.appendChild(a);a.click();a.remove();
      setTimeout(()=>URL.revokeObjectURL(url),4000);
      favBackupSetMsg('⬇️ Backup file saved with '+favourites.length+' favourite'+(favourites.length===1?'':'s')+'. Keep it safe — import it on any device.');
    }catch(e){favBackupSetMsg('Export did not work in this browser — try 📋 Copy code instead.');}
  };
  copyBtn.onclick=async()=>{
    if(!favourites.length){favBackupSetMsg(emptyMsg);return;}
    try{
      const ok=await copyShareLink(favBackupText(favourites));
      favBackupSetMsg(ok?('📋 Backup code copied ('+favourites.length+' favourite'+(favourites.length===1?'':'s')+'). Paste it somewhere safe, then use 📥 Paste code on the other device.'):'Copy did not work in this browser — try ⬇️ Export file instead.');
    }catch(e){favBackupSetMsg('Copy did not work in this browser — try ⬇️ Export file instead.');}
  };
  importLabel.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();fileInput.click();}};
  fileInput.onchange=async()=>{
    const file=fileInput.files&&fileInput.files[0];fileInput.value='';
    if(!file)return;
    if(file.size>2*1024*1024){favBackupSetMsg('That file is too big to be a favourites backup — your favourites are unchanged.');return;}
    try{importFavouritesText(await file.text());}
    catch(e){favBackupSetMsg('That file could not be read — your favourites are unchanged.');}
  };
  pasteBtn.onclick=()=>{
    favPasteOpen=!favPasteOpen;
    pasteBox.classList.toggle('show',favPasteOpen);
    if(favPasteOpen)ta.focus();
  };
  pasteImport.onclick=()=>{
    if(!ta.value.trim()){favBackupSetMsg('Paste your backup code in the box first.');return;}
    importFavouritesText(ta.value);
  };
  return box;
}



// 📶 Auto-reconnect after a viewer connection drop + 🌙 radio sleep timer
function connectionStatusSet(text){
  const el=document.getElementById('connectionStatus');if(!el)return;
  el.textContent=text||"";
  el.classList.toggle('show',!!text);
}
function isConnectionSuppressed(){
  return connectionOffline||navigator.onLine===false||Date.now()<connectionGraceUntil;
}
window.addEventListener('offline',()=>{
  connectionOffline=true;
  if(reconnectTimer){clearTimeout(reconnectTimer);reconnectTimer=null;}
  if(currentItem&&!userPausedCurrent&&!v.ended){
    offlineResume={item:currentItem,gen:playGeneration,hadPlayed:hasPlayedCurrent||tuneStartedGen===playGeneration};
    connectionStatusSet("📶 Connection lost — waiting to reconnect…");
  }else{
    offlineResume=null;
  }
});
window.addEventListener('online',()=>{
  connectionOffline=false;
  connectionGraceUntil=Date.now()+750; // ignore stale errors from the dropped stream
  if(reconnectTimer)clearTimeout(reconnectTimer);
  reconnectTimer=setTimeout(()=>{ // debounce repeated Wi-Fi flaps
    reconnectTimer=null;
    if(connectionOffline||navigator.onLine===false)return;
    const resume=offlineResume;offlineResume=null;
    if(!resume||resume.item!==currentItem||userPausedCurrent||v.ended){
      connectionStatusSet("");
      return;
    }
    connectionStatusSet("📶 Connection restored — resuming…");
    play(resume.item,null,{reconnect:true,noScroll:true,preserveStarted:!!resume.hadPlayed,
      volume:v.volume,muted:v.muted,tuneMessage:"📶 Connection restored — resuming…"});
  },700);
});
function sleepRender(){
  const buttons=[rfSleep,tvSleepBtn].filter(Boolean);
  if(!buttons.length)return;
  if(!sleepEndAt){
    buttons.forEach(b=>{b.textContent=b===tvSleepBtn?"🌙 Sleep Off":"🌙 Off";b.classList.remove('on');b.setAttribute('aria-label',"Sleep timer off. Tap to set 15 minutes");});
    return;
  }
  const remain=Math.max(0,sleepEndAt-Date.now());
  const label=remain>60000?Math.ceil(remain/60000)+"m":"0:"+String(Math.ceil(remain/1000)).padStart(2,'0');
  buttons.forEach(b=>{b.textContent="🌙 "+label;b.classList.add('on');b.setAttribute('aria-label',"Sleep timer "+label+" left. Tap to change or turn off");});
}
function sleepRestoreVolume(){
  try{v.volume=sleepBaseVolume;}catch(e){}
  v.muted=sleepBaseMuted;
  sleepFading=false;
  if(typeof rfSync==='function')rfSync();
}
function sleepCancel(restore=true){
  if(sleepTimer){clearInterval(sleepTimer);sleepTimer=null;}
  const wasFading=sleepFading;
  sleepEndAt=0;sleepChoice=0;
  if(restore&&wasFading)sleepRestoreVolume();else sleepFading=false;
  sleepRender();
}
function sleepFinish(){
  if(sleepTimer){clearInterval(sleepTimer);sleepTimer=null;}
  sleepEndAt=0;sleepChoice=0;
  userPausedCurrent=true;
  offlineResume=null;
  try{v.pause();}catch(e){}
  sleepRestoreVolume(); // next play starts at normal volume again
  sleepRender();
  const msg=document.getElementById('playerMsg');
  if(msg)msg.textContent="🌙 Sleep timer finished — paused.";
}
function sleepTick(){
  if(!sleepEndAt)return;
  const remain=sleepEndAt-Date.now();
  if(remain<=0){sleepFinish();return;}
  if(remain<=30000){
    sleepFading=true;
    try{v.volume=Math.max(0,Math.min(1,sleepBaseVolume*(remain/30000)));}catch(e){}
    // iPhone Safari may ignore programmatic volume; pause at zero still works.
  }
  sleepRender();
}
function sleepSet(minutes){
  if(sleepTimer){clearInterval(sleepTimer);sleepTimer=null;}
  if(sleepFading)sleepRestoreVolume();
  if(!minutes){sleepEndAt=0;sleepChoice=0;sleepRender();return;}
  sleepBaseVolume=v.volume;sleepBaseMuted=v.muted;sleepFading=false;
  sleepChoice=minutes;sleepEndAt=Date.now()+minutes*60*1000;
  sleepTimer=setInterval(sleepTick,250);
  sleepRender();
}
function sleepCycle(){
  if(sleepChoice===15)sleepSet(30);
  else if(sleepChoice===30)sleepSet(60);
  else if(sleepChoice===60)sleepSet(0);
  else sleepSet(15);
}
if(rfSleep)rfSleep.onclick=sleepCycle;
if(tvSleepBtn)tvSleepBtn.onclick=sleepCycle;
v.addEventListener('volumechange',()=>{if(sleepEndAt&&!sleepFading){sleepBaseVolume=v.volume;sleepBaseMuted=v.muted;}});
sleepRender();

// 📍 Mini now-playing bar (adapted from Claude's snippet): real current item,
// shown only while the main player is scrolled out of view.
const miniNow=document.getElementById('miniNow'),miniNowMain=document.getElementById('miniNowMain'),
  miniNowName=document.getElementById('miniNowName'),miniNowSub=document.getElementById('miniNowSub'),
  miniNowPlay=document.getElementById('miniNowPlay'),miniNowLogo=document.getElementById('miniNowLogo'),
  miniNowFallback=document.getElementById('miniNowFallback'),playerWrapEl=document.getElementById('playerWrap');
let miniItem=null,miniIsRadio=false,playerInView=true;
function miniClean(x){return (x||"").replace(/^📻\s*/,"").trim();}
function miniSet(ch,isRadio){
  miniItem=ch;miniIsRadio=!!isRadio;
  miniNowName.textContent=miniClean(ch.name)||"Now playing";
  miniNowFallback.textContent=flagFor(ch.grp)||(miniIsRadio?"📻":"📺");
  miniNowLogo.style.display="none";miniNowLogo.removeAttribute('src');
  if(!liteMode&&ch.logo&&/^https?:\/\//i.test(ch.logo)){
    miniNowLogo.onload=()=>{miniNowLogo.style.display="block";};
    miniNowLogo.onerror=()=>{miniNowLogo.style.display="none";miniNowLogo.removeAttribute('src');};
    miniNowLogo.referrerPolicy='no-referrer';miniNowLogo.src=ch.logo;
  }
  miniSync();
}
function miniInFullscreenOrPip(){
  return !!(document.fullscreenElement||document.webkitFullscreenElement||document.pictureInPictureElement||v.webkitPresentationMode==="picture-in-picture");
}
function miniSync(){
  const playing=!v.paused&&!v.ended;
  const group=miniItem?miniClean(miniItem.grp).toUpperCase():"";
  const state=v.ended?"ENDED":(playing?"● LIVE":"❚❚ PAUSED");
  miniNowSub.textContent=group?state+" · "+group:state;
  miniNowPlay.textContent=playing?"❚❚":"▶";
  miniNowPlay.setAttribute('aria-label',playing?"Pause":(v.ended?"Play again":"Play"));
  const show=!!miniItem&&!playerInView&&!miniInFullscreenOrPip();
  miniNow.classList.toggle('show',show);
  document.body.classList.toggle('miniNowOn',show);
}
function miniPlayerVisibility(){
  const r=playerWrapEl.getBoundingClientRect();
  playerInView=r.bottom>0&&r.top<window.innerHeight;
  miniSync();
}
if('IntersectionObserver' in window){
  new IntersectionObserver(entries=>{playerInView=entries[0].isIntersecting;miniSync();},{threshold:0}).observe(playerWrapEl);
}else{
  window.addEventListener('scroll',miniPlayerVisibility,{passive:true});
  window.addEventListener('resize',miniPlayerVisibility);
}
miniNowMain.onclick=()=>{playerWrapEl.scrollIntoView({behavior:scrollBehavior(),block:'start'});};
miniNowPlay.onclick=e=>{
  e.stopPropagation();
  if(v.paused||v.ended)v.play().catch(()=>{});else{cancelFallback();v.pause();}
};
['play','playing','pause','ended'].forEach(ev=>v.addEventListener(ev,miniSync));
document.addEventListener('fullscreenchange',miniSync);
document.addEventListener('webkitfullscreenchange',miniSync);
v.addEventListener('enterpictureinpicture',miniSync);
v.addEventListener('leavepictureinpicture',miniSync);
v.addEventListener('webkitpresentationmodechanged',miniSync);
miniSync();

// 🔆 Screen wake lock while live TV is playing (silent fallback)
let wakeLockSentinel=null,wakeLockToken=0;
function wakeLockWanted(){
  return !!(currentItem&&!currentIsRadio&&!v.paused&&!v.ended&&document.visibilityState==='visible');
}
async function wakeLockSync(){
  const token=++wakeLockToken;
  if(!wakeLockWanted()){
    const held=wakeLockSentinel;wakeLockSentinel=null;
    if(held){try{await held.release();}catch(e){}}
    return;
  }
  if(wakeLockSentinel||!navigator.wakeLock||typeof navigator.wakeLock.request!=='function')return;
  try{
    const sentinel=await navigator.wakeLock.request('screen');
    if(token!==wakeLockToken||!wakeLockWanted()){try{await sentinel.release();}catch(e){}return;}
    wakeLockSentinel=sentinel;
    sentinel.addEventListener('release',()=>{if(wakeLockSentinel===sentinel)wakeLockSentinel=null;});
  }catch(e){/* unsupported / not allowed — stay silent */}
}
['play','playing','pause','ended','emptied'].forEach(ev=>v.addEventListener(ev,wakeLockSync));
document.addEventListener('visibilitychange',wakeLockSync);

// 👁️ Return-from-background health check: browsers suspend hidden tabs,
// so on return verify the stream is really alive instead of assuming.
// Respects a deliberate pause (including lock-screen pause while away).
let hiddenSnapshot=null,returnHealthTimer=null;
function snapshotBeforeHide(){
  if(!currentItem){hiddenSnapshot=null;return;}
  hiddenSnapshot={gen:playGeneration,item:currentItem,at:Date.now(),
    time:Number(v.currentTime)||0,
    wasPlaying:!v.paused&&!v.ended&&!userPausedCurrent};
}
function healthCheckOnReturn(){
  const snap=hiddenSnapshot;hiddenSnapshot=null;
  wakeLockSync();
  if(!snap||!snap.wasPlaying||!currentItem||currentItem!==snap.item)return;
  if(snap.gen!==playGeneration||userPausedCurrent||connectionOffline||navigator.onLine===false)return;
  const gen=playGeneration,item=currentItem,startTime=Number(v.currentTime)||0;
  // Fell far behind live while away: jump back to real time.
  if(typeof liveTarget==='function'){
    const info=liveTarget();
    const state=info&&typeof liveBehindState==='function'?liveBehindState(info,startTime):null;
    if(info&&state&&state.isBehind){try{v.currentTime=info.target;}catch(e){}}
  }
  if(v.ended||v.error){
    play(item,null,{reconnect:true,noScroll:true,preserveStarted:true,volume:v.volume,muted:v.muted,tuneMessage:"📶 Resuming…"});
    return;
  }
  if(v.paused){const p=v.play();if(p&&p.catch)p.catch(()=>{});}
  if(returnHealthTimer)clearTimeout(returnHealthTimer);
  returnHealthTimer=setTimeout(()=>{
    returnHealthTimer=null;
    if(gen!==playGeneration||currentItem!==item||userPausedCurrent)return;
    if(connectionOffline||navigator.onLine===false||document.visibilityState!=='visible')return;
    const advanced=(Number(v.currentTime)||0)>startTime+0.25;
    if(!advanced&&(v.paused||v.ended||v.error||v.readyState<3)){
      // Zombie player: frozen/dead after backgrounding. Reload the same
      // channel/station; this is not marked dead and does not auto-skip.
      play(item,null,{reconnect:true,noScroll:true,preserveStarted:true,volume:v.volume,muted:v.muted,tuneMessage:"📶 Resuming…"});
    }
  },1800);
}
document.addEventListener('visibilitychange',()=>{
  if(document.visibilityState==='hidden')snapshotBeforeHide();
  else healthCheckOnReturn();
});
window.addEventListener('pagehide',()=>{snapshotBeforeHide();wakeLockSync();});
window.addEventListener('pageshow',e=>{if(e.persisted)healthCheckOnReturn();});


// ⏮️⏭️ Media-session previous/next: zap within same country/type,
// wrapping around and skipping channels marked didn't-play on this device.
// __ZAP_PURE_START__
function zapNeighbour(items,current,dir,unavailable){
  if(!items||!items.length||!current)return null;
  const radioOf=c=>!!c&&(((c.grp||"").startsWith("📻"))||String(c.name||"").startsWith("📻"));
  const pool=items.filter(c=>c.grp===current.grp&&radioOf(c)===radioOf(current));
  if(pool.length<2)return null;
  let idx=pool.findIndex(c=>c===current||(c.url===current.url&&c.name===current.name));
  if(idx<0)idx=dir>0?-1:0;
  for(let step=1;step<=pool.length;step++){
    const cand=pool[(idx+dir*step%pool.length+pool.length)%pool.length];
    if(cand===current||(cand.url===current.url&&cand.name===current.name))continue;
    if(unavailable&&unavailable(cand))continue;
    return cand;
  }
  return null;
}
// __ZAP_PURE_END__
function mediaZap(dir){
  if(!currentItem)return;
  const unavailable=zapUnavailableFor(channels,currentItem,zapStable,isVerified,isUnavailable);
  const next=zapNeighbour(channels,currentItem,dir,unavailable);
  if(next)play(next,null,{noScroll:true});
}
// ↩ B: back to the last channel/station, toggling between the two like a
// proper remote's Last/Recall button. Works across TV and radio.
function lastChannelBack(){
  const msg=document.getElementById('playerMsg');
  if(!previousItem||!currentItem||keyOf(previousItem)===keyOf(currentItem)){
    if(msg)msg.textContent='↩ No last channel yet — play another channel or station first, then press B.';
    return;
  }
  const target=previousItem;
  play(target,null,{noScroll:true});
  if(msg)msg.textContent='↩ Back to '+cleanItemName(target.name)+' — press B again to return.';
}

// 🔢 Channel-number jump (0–9): numbers are positions inside one
// country/group, exactly as shown on the channel cards — type 12 for
// the 12th channel in that country. The group is the one being
// browsed (focused card/summary), else the playing channel's group,
// else your first country (pinned / last-watched / device region). Big digits show in the player corner only, briefly;
// Enter jumps at once, Esc cancels, Backspace deletes a digit, and
// it commits by itself after ~1.2s. Adapted into the real play flow,
// so B/zap history updates exactly like a tapped channel.
// __NUMJUMP_START__
function numJumpGroupName(groups,currentGroup,focusedGroup){
  const gs=Array.isArray(groups)?groups:[];
  if(focusedGroup&&gs.includes(focusedGroup))return focusedGroup;
  if(currentGroup&&gs.includes(currentGroup))return currentGroup;
  return gs[0]||null;
}
function numJumpTarget(items,groupName,digits){
  const pool=(items||[]).filter(c=>c&&c.grp===groupName);
  const text=String(digits==null?'':digits);
  const n=/^[0-9]{1,4}$/.test(text)?parseInt(text,10):0;
  if(!groupName||!pool.length)return{ok:false,reason:'empty',number:n,count:pool.length,group:groupName||null,item:null};
  if(!n||n>pool.length)return{ok:false,reason:'range',number:n,count:pool.length,group:groupName,item:null};
  return{ok:true,reason:'ok',number:n,count:pool.length,group:groupName,item:pool[n-1]};
}
let numJumpBuffer='',numJumpTimer=null,numJumpGroup=null;
function numJumpEls(){return{box:document.getElementById('numJump'),digits:document.getElementById('numJumpDigits'),group:document.getElementById('numJumpGroup')};}
function numJumpShow(digits,sub){
  const el=numJumpEls();if(!el.box)return;
  if(el.digits)el.digits.textContent=digits;
  if(el.group)el.group.textContent=sub||'';
  el.box.classList.add('show');el.box.setAttribute('aria-hidden','false');
}
function numJumpHide(){
  const el=numJumpEls();if(!el.box)return;
  el.box.classList.remove('show');el.box.setAttribute('aria-hidden','true');
}
function numJumpClear(){
  if(numJumpTimer){clearTimeout(numJumpTimer);numJumpTimer=null;}
  numJumpBuffer='';numJumpGroup=null;numJumpHide();
}
function numJumpFlash(digits,sub){
  numJumpShow(digits,sub);
  if(numJumpTimer)clearTimeout(numJumpTimer);
  numJumpTimer=setTimeout(()=>{numJumpTimer=null;numJumpHide();},1600);
}
function numJumpResolveGroup(){
  let focused=null;
  try{
    const det=document.activeElement&&document.activeElement.closest?document.activeElement.closest('details.country[data-group]'):null;
    if(det&&det.dataset)focused=det.dataset.group||null;
  }catch(e){}
  return numJumpGroupName(orderWithPins(orderedGroups().filter(g=>!g.startsWith('📻'))),currentItem?currentItem.grp:null,focused);
}
function numJumpCommit(){
  const digits=numJumpBuffer,group=numJumpGroup;
  if(numJumpTimer){clearTimeout(numJumpTimer);numJumpTimer=null;}
  numJumpBuffer='';numJumpGroup=null;
  const msg=document.getElementById('playerMsg');
  if(!digits){numJumpHide();return;}
  if(!channels.length){
    numJumpFlash(digits,'Channels still loading…');
    if(msg)msg.textContent='🔢 Channels are still loading — try the number again in a moment.';
    return;
  }
  const r=numJumpTarget(channels,group,digits);
  if(!r.ok){
    const label=cleanItemName(r.group||group||'this country');
    numJumpFlash(digits,'No channel '+digits+' in '+label);
    if(msg)msg.textContent=r.count?('🔢 No channel '+digits+' in '+label+' — it has '+r.count+' channels, type 1 to '+r.count+'.'):('🔢 No channels in '+label+' to jump to.');
    return;
  }
  numJumpHide();
  play(r.item,null,{noScroll:true});
  if(msg)msg.textContent='🔢 '+cleanItemName(r.group)+' '+r.number+': '+cleanItemName(r.item.name);
}
function numJumpDigit(d){
  if(typeof idleWake==='function')idleWake();
  if(!numJumpBuffer)numJumpGroup=numJumpResolveGroup();
  if(numJumpBuffer.length>=4)numJumpBuffer='';
  numJumpBuffer+=d;
  const label=numJumpGroup?cleanItemName(numJumpGroup):'Channels loading…';
  numJumpShow(numJumpBuffer,label+' · Enter to jump · Esc cancel');
  if(numJumpTimer)clearTimeout(numJumpTimer);
  numJumpTimer=setTimeout(numJumpCommit,1200);
}
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey)return;
  if(typeof dvdShowing!=='undefined'&&dvdShowing)return;
  const t=e.target;
  if(t&&t.matches&&t.matches('input,textarea,select,[contenteditable="true"]'))return;
  if(/^[0-9]$/.test(e.key||'')){
    if(e.repeat)return;
    e.preventDefault();e.stopPropagation();numJumpDigit(e.key);return;
  }
  if(!numJumpBuffer)return;
  if(e.key==='Enter'){e.preventDefault();e.stopPropagation();numJumpCommit();}
  else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();numJumpClear();
    const msg=document.getElementById('playerMsg');if(msg)msg.textContent='🔢 Number jump cancelled.';}
  else if(e.key==='Backspace'){
    e.preventDefault();e.stopPropagation();
    numJumpBuffer=numJumpBuffer.slice(0,-1);
    if(!numJumpBuffer)numJumpClear();
    else numJumpDigitRefresh();
  }
  else if(e.key!=='Shift')numJumpClear();
},true);
function numJumpDigitRefresh(){
  const label=numJumpGroup?cleanItemName(numJumpGroup):'Channels loading…';
  numJumpShow(numJumpBuffer,label+' · Enter to jump · Esc cancel');
  if(numJumpTimer)clearTimeout(numJumpTimer);
  numJumpTimer=setTimeout(numJumpCommit,1200);
}
// __NUMJUMP_END__


// 📶 Live Signal pill (I key only — button removed at Ed's request): actual playing resolution,
// frame rate when the browser/HLS level exposes it, bitrate and buffer
// ahead. Sits in the utility area under the player — never over the
// picture. Native HLS (iPhone Safari) has no level bitrate, so that
// part is simply left out rather than guessed. Choice is remembered.
const LS_SIGNAL='eagleTvSignalInfo';
let signalOn=false;try{signalOn=localStorage.getItem(LS_SIGNAL)==='1';}catch(e){}
let signalTimer=null,signalStalledAt=0,signalFrames=null,signalFramesAt=0;
function signalBufferAhead(){
  try{
    const t=Number(v.currentTime)||0,b=v.buffered;
    for(let i=0;i<b.length;i++){if(t>=b.start(i)-0.25&&t<=b.end(i))return Math.max(0,b.end(i)-t);}
    for(let i=0;i<b.length;i++){if(b.start(i)>t)return 0;}
  }catch(e){}
  return 0;
}
function signalFps(level){
  if(level&&Number(level.frameRate)>0)return Math.round(Number(level.frameRate));
  try{
    if(typeof v.getVideoPlaybackQuality==='function'){
      const q=v.getVideoPlaybackQuality(),frames=Number(q&&q.totalVideoFrames),at=Date.now();
      let fps=null;
      if(signalFrames!==null&&frames>=signalFrames&&at>signalFramesAt&&!v.paused)
        fps=Math.round((frames-signalFrames)*1000/(at-signalFramesAt));
      signalFrames=frames;signalFramesAt=at;
      return fps&&fps>0&&fps<=120?fps:null;
    }
  }catch(e){}
  return null;
}
function signalUpdate(){
  const pill=document.getElementById('signalPill'),dot=document.getElementById('signalDot'),
        text=document.getElementById('signalText');
  if(!pill||!dot||!text)return;
  pill.classList.toggle('show',signalOn);
  if(!signalOn)return;
  if(!currentItem){dot.className='amber';text.textContent=(window.__eagleI18n&&window.__eagleI18n.signalPick)||'Signal — pick a channel';return;}
  const level=(hls&&Array.isArray(hls.levels)&&hls.currentLevel>=0)?hls.levels[hls.currentLevel]:null;
  const w=Number(v.videoWidth)||(level&&Number(level.width))||0;
  const h=Number(v.videoHeight)||(level&&Number(level.height))||0;
  const parts=[];
  if(currentIsRadio)parts.push('Radio');
  else if(h)parts.push(h+'p'+(w?' ('+w+'×'+h+')':''));
  const fps=currentIsRadio?null:signalFps(level);
  if(fps)parts.push(fps+' fps');
  let bps=level&&Number(level.bitrate)>0?Number(level.bitrate):0;
  if(!bps&&hls&&Number(hls.bandwidthEstimate)>0)bps=Number(hls.bandwidthEstimate);
  if(bps)parts.push(bps>=1000000?(bps/1000000).toFixed(1)+' Mb/s':Math.round(bps/1000)+' kb/s');
  const buf=signalBufferAhead();
  parts.push('buffer '+buf.toFixed(1)+'s');
  if(!hls)parts.push('native HLS');
  const stalled=Date.now()-signalStalledAt<4000;
  let state='green',word='Locked';
  if(connectionOffline||navigator.onLine===false||buf<2&&!v.paused){state='red';word='Weak';}
  else if(stalled||v.paused||v.readyState<3||buf<5){state='amber';word=v.paused?'Paused':'Buffering';}
  dot.className=state;
  text.textContent=word+' · '+parts.join(' · ');
}
function signalSet(on){
  signalOn=!!on;
  try{localStorage.setItem(LS_SIGNAL,signalOn?'1':'0');}catch(e){}
  signalFrames=null;
  if(signalTimer){clearInterval(signalTimer);signalTimer=null;}
  if(signalOn)signalTimer=setInterval(signalUpdate,1000);
  signalUpdate();
}
['waiting','stalled'].forEach(ev=>v.addEventListener(ev,()=>{signalStalledAt=Date.now();if(signalOn)signalUpdate();}));
['playing','canplay'].forEach(ev=>v.addEventListener(ev,()=>{signalStalledAt=0;if(signalOn)signalUpdate();}));
signalSet(signalOn);

// 📺 Guide grid (G / Guide button): slide-over Now & Next timeline for
// the current country, using the same daily EPG files as the Now/Next
// line (Albanian, Kosovo, UK, Italy). Other countries get a plain
// no-guide message. Clicking a channel/programme plays it. Esc closes.
let guideOpen=false,guideTimer=null,guideReturnFocus=null,guideSeq=0;
function guideGroupName(){
  const g=numJumpResolveGroup();
  if(g&&EPG_GROUPS[g])return g;
  return orderWithPins(orderedGroups().filter(x=>!x.startsWith('📻'))).find(x=>EPG_GROUPS[x])||g||'UK';
}
function guideClose(){
  guideOpen=false;guideSeq++;
  if(guideTimer){clearInterval(guideTimer);guideTimer=null;}
  const panel=document.getElementById('guidePanel'),btn=document.getElementById('guideBtn');
  if(panel){panel.classList.remove('open');panel.setAttribute('aria-hidden','true');}
  if(btn)btn.setAttribute('aria-pressed','false');
  if(guideReturnFocus&&document.contains(guideReturnFocus))guideReturnFocus.focus();
  guideReturnFocus=null;
}
function guidePlay(ch){guideClose();play(ch,null,{noScroll:true});}
function guideRender(groupName,map){
  const msg=document.getElementById('guideMsg'),grid=document.getElementById('guideGrid'),
        title=document.getElementById('guideTitle'),sub=document.getElementById('guideSub');
  if(!msg||!grid)return;
  const label=cleanItemName(groupName);
  if(title)title.textContent='📺 '+label+' Guide';
  const pool=channels.filter(c=>c.grp===groupName);
  const nowMs=Date.now(),winStart=nowMs-30*60*1000,winEnd=nowMs+150*60*1000,span=winEnd-winStart;
  const rows=[];
  pool.forEach((ch,idx)=>{
    const slots=epgSlotsFor(map,ch);if(!Array.isArray(slots))return;
    const progs=slots.filter(sl=>{const a=Date.parse(sl.s),b=Date.parse(sl.e);return !Number.isNaN(a)&&!Number.isNaN(b)&&b>winStart&&a<winEnd;});
    if(progs.length)rows.push({ch:ch,idx:idx,progs:progs});
  });
  if(sub)sub.textContent='Now & Next · UK time · '+rows.length.toLocaleString('en-GB')+' of '+pool.length.toLocaleString('en-GB')+' channels with guide';
  grid.textContent='';
  if(!rows.length){
    msg.style.display='block';
    msg.textContent='No guide programmes for '+label+' right now. The channels still play as normal — tap G again later.';
    return;
  }
  msg.style.display='none';
  const scroll=document.createElement('div');scroll.className='guideScroll';
  const inner=document.createElement('div');inner.className='guideInner';
  const ruler=document.createElement('div');ruler.className='guideRuler';
  const firstTick=Math.ceil(winStart/(30*60*1000))*(30*60*1000);
  for(let t=firstTick;t<=winEnd;t+=30*60*1000){
    const tick=document.createElement('span');tick.className='guideTick';
    tick.style.left=((t-winStart)/span*100)+'%';
    tick.textContent=epgUkTime(new Date(t).toISOString());
    ruler.appendChild(tick);
  }
  inner.appendChild(ruler);
  rows.forEach(row=>{
    const r=document.createElement('div');r.className='guideRow';
    const nameBtn=document.createElement('button');nameBtn.type='button';nameBtn.className='guideChan';
    if(currentItem&&keyOf(currentItem)===keyOf(row.ch))nameBtn.classList.add('playing');
    nameBtn.textContent=(row.idx+1)+'. '+cleanItemName(row.ch.name);
    const nn=epgNowNext(epgSlotsFor(map,row.ch),nowMs);
    if(nn&&nn.now){const sm=document.createElement('small');sm.textContent='Now: '+nn.now.t;nameBtn.appendChild(sm);}
    nameBtn.title='Play '+cleanItemName(row.ch.name);
    nameBtn.onclick=()=>guidePlay(row.ch);
    r.appendChild(nameBtn);
    const track=document.createElement('div');track.className='guideTrack';
    row.progs.forEach(sl=>{
      const a=Date.parse(sl.s),b=Date.parse(sl.e);
      const left=Math.max(0,(a-winStart)/span*100),right=Math.min(100,(b-winStart)/span*100);
      if(right-left<1.5)return;
      const pb=document.createElement('button');pb.type='button';
      pb.className='guideProg'+(a<=nowMs&&nowMs<b?' nowProg':'');
      pb.style.left=left+'%';pb.style.width=(right-left)+'%';
      const bold=document.createElement('b');bold.textContent=sl.t||'Programme';
      const when=document.createElement('span');when.textContent=epgUkTime(sl.s)+'–'+epgUkTime(sl.e);
      pb.appendChild(bold);pb.appendChild(when);
      pb.title=(sl.t||'Programme')+' · '+epgUkTime(sl.s)+'–'+epgUkTime(sl.e)+' UK — tap to play '+cleanItemName(row.ch.name);
      pb.onclick=()=>guidePlay(row.ch);
      track.appendChild(pb);
    });
    r.appendChild(track);inner.appendChild(r);
  });
  const line=document.createElement('div');line.className='guideNowLine';
  // Line sits inside the track area (after the 168px/128px name column):
  // position it with calc so it tracks the ruler at any width.
  const nameW=window.innerWidth<=640?128:168;
  line.style.left='calc('+nameW+'px + (100% - '+nameW+'px) * '+((nowMs-winStart)/span)+')';
  inner.appendChild(line);
  scroll.appendChild(inner);grid.appendChild(scroll);
}
function guideShow(){
  const panel=document.getElementById('guidePanel'),btn=document.getElementById('guideBtn'),
        msg=document.getElementById('guideMsg'),grid=document.getElementById('guideGrid'),
        title=document.getElementById('guideTitle'),sub=document.getElementById('guideSub');
  if(!panel)return;
  guideReturnFocus=document.activeElement;
  guideOpen=true;
  panel.classList.add('open');panel.setAttribute('aria-hidden','false');
  if(btn)btn.setAttribute('aria-pressed','true');
  const closeBtn=document.getElementById('guideClose');if(closeBtn)closeBtn.focus();
  const groupName=guideGroupName(),label=cleanItemName(groupName);
  const code=EPG_GROUPS[groupName]||null;
  if(title)title.textContent='📺 '+label+' Guide';
  if(grid)grid.textContent='';
  if(!channels.length){
    if(msg){msg.style.display='block';msg.textContent='Channels are still loading — try the guide again in a moment.';}
    return;
  }
  if(!code){
    if(sub)sub.textContent='Now & Next · UK time';
    if(msg){msg.style.display='block';msg.textContent='No TV guide for '+label+' yet — guide data covers 24 countries including Albanian, Kosovo, UK, Italy, Montenegro, Germany, France, Spain and the United States. Channels still play as normal.';}
    return;
  }
  if(msg){msg.style.display='block';msg.textContent='Loading '+label+' guide…';}
  const seq=++guideSeq;
  const load=()=>{
    epgLoad(code).then(map=>{
      if(!guideOpen||seq!==guideSeq)return;
      if(!map){
        if(msg){msg.style.display='block';msg.textContent='Guide for '+label+' could not load right now. Channels still play as normal.';}
        return;
      }
      guideRender(groupName,map);
    });
  };
  load();
  if(guideTimer)clearInterval(guideTimer);
  guideTimer=setInterval(()=>{if(guideOpen&&seq===guideSeq)load();},60000);
}
function guideToggle(){if(guideOpen)guideClose();else guideShow();}
(function(){
  const b=document.getElementById('guideBtn'),c=document.getElementById('guideClose');
  if(b)b.onclick=guideToggle;
  if(c)c.onclick=guideClose;
})();
document.addEventListener('keydown',e=>{
  if(guideOpen&&e.key==='Escape'){e.preventDefault();e.stopPropagation();guideClose();}
},true);

// 🧊 Frozen-segment watchdog: if playback time stops moving for ~13s
// while supposedly playing (visible + online), one soft reconnect first;
// only if it stays frozen does the existing fallback take over. The centre
// spinner is never shown for a selection that already started.
let stallGen=0,stallLastTime=null,stallLastAdvanceAt=Date.now(),stallSoftTried=false,stallSoftKey="",stallSoftAt=0;
setInterval(()=>{
  const nowMs=Date.now(),t=Number(v.currentTime)||0;
  if(!currentItem||!hasPlayedCurrent||v.paused||v.ended||userPausedCurrent||
     document.visibilityState!=='visible'||connectionOffline||navigator.onLine===false){
    stallLastTime=t;stallLastAdvanceAt=nowMs;return;
  }
  if(stallGen!==playGeneration){
    stallGen=playGeneration;stallLastTime=t;stallLastAdvanceAt=nowMs;
    // A native soft-reload creates a new generation for the same item:
    // remember the soft try so a still-frozen stream escalates instead
    // of reconnecting forever.
    stallSoftTried=!!(stallSoftKey&&stallSoftKey===shareIdOf(currentItem)&&nowMs-stallSoftAt<90000);
    if(!stallSoftTried)stallSoftKey="";
    return;
  }
  if(stallLastTime===null||t>stallLastTime+0.25||t<stallLastTime-1){ // advance or seek
    stallLastTime=t;stallLastAdvanceAt=nowMs;
    if(stallSoftTried){stallSoftTried=false;stallSoftKey="";} // recovered
    return;
  }
  if(nowMs-stallLastAdvanceAt<13000)return;
  const gen=playGeneration,item=currentItem;
  if(!stallSoftTried){
    stallSoftTried=true;stallSoftKey=shareIdOf(item);stallSoftAt=nowMs;
    stallLastAdvanceAt=nowMs;stallLastTime=t;
    document.getElementById('playerMsg').textContent="Picture froze — reconnecting…";
    if(hls){try{hls.startLoad(-1);}catch(e){}}
    else play(item,null,{reconnect:true,noScroll:true,preserveStarted:true,volume:v.volume,muted:v.muted,tuneMessage:"📶 Reconnecting…"});
    return;
  }
  stallSoftTried=false;stallSoftKey="";stallLastAdvanceAt=nowMs;
  handleFatal(gen,{source:'stall-watchdog',details:'playback time frozen after soft reconnect'});
},1000);

// 🌙 Cinema mode (adapted from Gemini's dim idea)
const cinemaBtn=document.getElementById('cinemaBtn');
const LS_CINEMA='eagleTvCinemaMode';
function cinemaSet(on,save=true){
  document.body.classList.toggle('eagleCinema',!!on);
  cinemaBtn.setAttribute('aria-pressed',on?'true':'false');
  cinemaBtn.textContent=on?'🌙 Cinema: On':'🌙 Cinema: Off';
  cinemaBtn.title=on?'Cinema mode on — tap to restore the page':'Dim everything around the player';
  if(save){try{localStorage.setItem(LS_CINEMA,on?'1':'0');}catch(e){}}
}
cinemaBtn.onclick=()=>cinemaSet(!document.body.classList.contains('eagleCinema'));
document.addEventListener('click',e=>{
  if(!document.body.classList.contains('eagleCinema'))return;
  if(e.target.closest('header,.controls,#installHint,#topSections,#list,footer')){
    e.preventDefault();e.stopPropagation();cinemaSet(false);
  }
},true);
document.addEventListener('keydown',e=>{
  if(e.key==='Escape'&&document.body.classList.contains('eagleCinema'))cinemaSet(false);
});
// 📀 DVD screensaver: after 5 minutes paused/idle, or listening to radio
// with no interaction. Never while TV is playing. Any tap/key/mouse wakes.
const dvdSaver=document.getElementById('dvdSaver'),dvdLogo=document.getElementById('dvdLogo');
const DVD_IDLE_MS=5*60*1000,DVD_COLOURS=['#f5c542','#ff4d5e','#4ade80','#38bdf8','#c084fc','#fb923c','#f8fafc'];
let idleLastActivity=Date.now(),dvdShowing=false,dvdRaf=0,dvdX=40,dvdY=40,dvdVX=1.7,dvdVY=1.35,dvdColour=0,dvdSuppressClickUntil=0,lastMouseActivity=0;
(function(){const src=document.querySelector('#eagleMark img'),img=document.getElementById('dvdLogoImg');if(src&&img)img.src=src.src;})();
function dvdSetColour(){if(dvdLogo)dvdLogo.style.setProperty('--dvdColor',DVD_COLOURS[dvdColour%DVD_COLOURS.length]);}
function dvdStep(){
  if(!dvdShowing||reducedMotion)return;
  const maxX=Math.max(0,window.innerWidth-dvdLogo.offsetWidth),maxY=Math.max(0,window.innerHeight-dvdLogo.offsetHeight);
  dvdX+=dvdVX;dvdY+=dvdVY;let bounced=false;
  if(dvdX<=0){dvdX=0;dvdVX=Math.abs(dvdVX);bounced=true;}else if(dvdX>=maxX){dvdX=maxX;dvdVX=-Math.abs(dvdVX);bounced=true;}
  if(dvdY<=0){dvdY=0;dvdVY=Math.abs(dvdVY);bounced=true;}else if(dvdY>=maxY){dvdY=maxY;dvdVY=-Math.abs(dvdVY);bounced=true;}
  if(bounced){dvdColour++;dvdSetColour();}
  dvdLogo.style.transform='translate('+dvdX+'px,'+dvdY+'px)';
  dvdRaf=requestAnimationFrame(dvdStep);
}
function dvdShow(){
  if(liteMode||dvdShowing||document.visibilityState!=='visible')return;
  dvdShowing=true;dvdSaver.classList.add('show');dvdSaver.classList.toggle('static',reducedMotion);dvdSetColour();
  if(!reducedMotion){
    dvdX=Math.max(0,Math.min(dvdX,window.innerWidth-dvdLogo.offsetWidth));
    dvdY=Math.max(0,Math.min(dvdY,window.innerHeight-dvdLogo.offsetHeight));
    cancelAnimationFrame(dvdRaf);dvdRaf=requestAnimationFrame(dvdStep);
  }
}
function dvdHide(){
  if(!dvdShowing)return;
  dvdShowing=false;dvdSaver.classList.remove('show');cancelAnimationFrame(dvdRaf);
}
function idleWake(){idleLastActivity=Date.now();dvdHide();}
function idleEligible(){
  if(document.visibilityState!=='visible')return false;
  if(currentItem&&!currentIsRadio&&!v.paused&&!v.ended)return false;
  return true;
}
setInterval(()=>{
  const nowMs=Date.now();
  if(dvdShowing){if(!idleEligible()){dvdHide();idleLastActivity=nowMs;}return;}
  if(!idleEligible()){idleLastActivity=nowMs;return;}
  if(nowMs-idleLastActivity>=DVD_IDLE_MS)dvdShow();
},1000);
['pointerdown','touchstart','wheel'].forEach(ev=>document.addEventListener(ev,e=>{
  if(dvdShowing){e.preventDefault();e.stopPropagation();dvdSuppressClickUntil=Date.now()+500;idleWake();return;}
  idleLastActivity=Date.now();
},true));
document.addEventListener('click',e=>{
  if(Date.now()<dvdSuppressClickUntil){e.preventDefault();e.stopPropagation();}
},true);
document.addEventListener('keydown',e=>{
  if(dvdShowing){e.preventDefault();e.stopPropagation();idleWake();return;}
  idleLastActivity=Date.now();
},true);
document.addEventListener('mousemove',()=>{
  const nowMs=Date.now();
  if(dvdShowing){idleWake();return;}
  if(nowMs-lastMouseActivity>1000){lastMouseActivity=nowMs;idleLastActivity=nowMs;}
},true);
window.addEventListener('resize',()=>{if(dvdShowing&&!reducedMotion){dvdX=Math.max(0,Math.min(dvdX,window.innerWidth-dvdLogo.offsetWidth));dvdY=Math.max(0,Math.min(dvdY,window.innerHeight-dvdLogo.offsetHeight));}});

// ⌨️ Channel zap + B last channel · F favourite · S search · Space play/pause · M mute · D Cinema · U clock local/UTC · R roulette · I signal · G guide (never while typing)
document.addEventListener('keydown',e=>{
  if(e.ctrlKey||e.metaKey||e.altKey)return;
  const t=e.target;
  if(t&&t.matches&&t.matches('input,textarea,select,[contenteditable="true"]'))return;
  // 📺 Channel Up/Down zap: same prev/next as lock-screen buttons
  // (same country/type, wrapping, skipping didn't-play marks).
  // Arrow keys still only move the gold focus — unchanged.
  if(e.key==='ChannelUp'||e.key==='PageUp'||e.key==='['){e.preventDefault();mediaZap(-1);return;}
  if(e.key==='ChannelDown'||e.key==='PageDown'||e.key===']'){e.preventDefault();mediaZap(1);return;}
  if(e.repeat)return;
  const key=String(e.key||'').toLowerCase();
  if(typeof guideOpen!=='undefined'&&guideOpen&&(e.key===' '||e.key==='Spacebar'||key==='f'||key==='s'))return;
  if(e.key===' '||e.key==='Spacebar'){
    // Space play/pause — but never steal it from buttons, links, cards
    // or summaries, where Space already activates the focused control,
    // nor from the video element's own native controls.
    if(t===v||(t&&t.closest&&t.closest('button,a,summary,.ch,.uploadBtn,[role="button"]')))return;
    if(!currentItem)return;
    e.preventDefault();
    if(v.paused||v.ended){const pr=v.play();if(pr&&pr.catch)pr.catch(()=>{});}
    else{cancelFallback();v.pause();}
    const msg=document.getElementById('playerMsg');
    if(msg)msg.textContent=(v.paused?'⏸ Paused ':'▶ Playing ')+cleanItemName(currentItem.name);
  }else if(key==='f'){
    e.preventDefault();
    const msg=document.getElementById('playerMsg');
    if(!currentItem){if(msg)msg.textContent='⭐ Pick a channel first, then press F to favourite it.';return;}
    const wasFav=isFav(currentItem);
    toggleFav(currentItem);
    if(msg)msg.textContent=wasFav?('☆ Removed '+cleanItemName(currentItem.name)+' from My Favourites.'):('⭐ Added '+cleanItemName(currentItem.name)+' to My Favourites.');
  }else if(key==='s'){
    e.preventDefault();
    const q=document.getElementById('q');
    if(q){q.scrollIntoView({behavior:scrollBehavior(),block:'center'});q.focus({preventScroll:true});q.select();}
  }else if(key==='b'){
    e.preventDefault();lastChannelBack();
  }else if(key==='m'){
    v.muted=!v.muted;
    document.getElementById('playerMsg').textContent=v.muted?'🔇 Muted':'🔊 Sound on';
  }else if(key==='d'){
    cinemaSet(!document.body.classList.contains('eagleCinema'));
  }else if(key==='u'){
    const clock=document.getElementById('eagleClock');
    if(clock)clock.click();
  }else if(key==='r'){
    channelRoulette();
  }else if(key==='i'){
    signalSet(!signalOn);
  }else if(key==='g'){
    guideToggle();
  }
});
try{cinemaSet(localStorage.getItem(LS_CINEMA)==='1',false);}catch(e){cinemaSet(false,false);}
// ⚡ Lite toggle: visible in header, remembered per device, ?lite=1 link works
function liteSync(){
  const btn=document.getElementById('liteBtn');if(!btn)return;
  btn.textContent=liteMode?'⚡ Lite: On':'⚡ Lite: Off';
  btn.setAttribute('aria-pressed',liteMode?'true':'false');
  btn.title=liteMode?'Lite mode on — tap for full Eagle TV':'Lite mode for weaker TVs: fewer effects, faster lists';
}
function liteSet(on){
  liteMode=!!on;window.__eagleLite=liteMode;
  document.documentElement.setAttribute('data-lite',liteMode?'1':'0');
  try{if(document.documentElement.classList)document.documentElement.classList[liteMode?'add':'remove']('eagle-lite');}catch(e){}
  try{localStorage.setItem('eagleTvLite',liteMode?'1':'0');}catch(e){}
  if(liteMode){
    document.querySelectorAll('.snowflake').forEach(el=>el.remove());
    if(typeof prewarmCancel==='function')prewarmCancel();
    if(typeof dvdHide==='function')dvdHide();
  }
  liteSync();
  if(channels.length)render();else renderTop();
  const msg=document.getElementById('playerMsg');
  if(msg)msg.textContent=liteMode?'⚡ Lite mode on — faster on weaker TVs.':'⚡ Lite mode off — full Eagle TV.';
}
(function(){const btn=document.getElementById('liteBtn');if(btn)btn.onclick=()=>liteSet(!liteMode);liteSync();})();

;

// Seasonal snow: 1 December to 6 January only, then it switches itself off.
(function(){var now=new Date(),m=now.getMonth(),d=now.getDate();if(!((m===11&&d>=1)||(m===0&&d<=6)))return;if(window.__eagleLite===true)return;try{if(document.documentElement.getAttribute('data-lite')==='1')return;}catch(e){}try{if(document.documentElement.classList&&document.documentElement.classList.contains('eagle-lite'))return;}catch(e){}try{if(/[?&#;]lite(?:=1|=true|=on)?(?=$|[&#;])/.test((location.search||'')+(location.hash||'')))return;}catch(e){}if(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches)return;for(var i=0;i<36;i++){var f=document.createElement('div');f.className='snowflake';f.textContent='❄';f.style.left=Math.random()*100+'vw';f.style.fontSize=(8+Math.random()*10)+'px';f.style.opacity=.18+Math.random()*.38;f.style.animationDuration=(7+Math.random()*9)+'s';f.style.animationDelay=(-Math.random()*12)+'s';document.body.appendChild(f);}try{var end=new Date(now.getFullYear()+(m===11?1:0),0,7,0,0,0,0);setTimeout(function(){document.querySelectorAll('.snowflake').forEach(function(el){el.remove();});},Math.max(0,end-now));}catch(e){}})();

;

(function(){
  var tools=document.getElementById('playerTools'),more=document.getElementById('moreBtn');
  var ownToggle=document.getElementById('ownToggle'),ownDrawer=document.getElementById('ownDrawer');
  function setMore(open){if(!tools||!more)return;tools.classList.toggle('more-open',!!open);more.setAttribute('aria-expanded',open?'true':'false');more.textContent=open?'⋯ Less':'⋯ More';}
  if(more)more.addEventListener('click',function(){setMore(!tools.classList.contains('more-open'));});
  function setOwn(open,focus){if(!ownDrawer||!ownToggle)return;ownDrawer.hidden=!open;ownDrawer.classList.toggle('open',!!open);ownToggle.setAttribute('aria-expanded',open?'true':'false');ownToggle.textContent=open?'📂 Hide your playlist':'📂 Use your own playlist';if(open&&focus){var i=document.getElementById('own');if(i)i.focus();}}
  if(ownToggle)ownToggle.addEventListener('click',function(){setOwn(ownDrawer.hidden,true);});
  document.addEventListener('keydown',function(e){
    if(e.key!=='Escape')return;
    if(ownDrawer&&!ownDrawer.hidden&&ownDrawer.contains(document.activeElement)){setOwn(false);ownToggle.focus();}
    else if(tools&&tools.classList.contains('more-open')){setMore(false);if(more)more.focus();}
  });
  window.addEventListener('resize',function(){if(window.innerWidth>720)setMore(false);});
})();

;

(function(){
  var poster=document.getElementById('prePlayPoster'),sub=document.getElementById('pppSub'),v=document.getElementById('v');
  if(!poster||!v)return;
  try{var rec=JSON.parse(localStorage.getItem('eagleTvRecent')||'[]');if(rec&&rec[0]&&rec[0].name&&sub)sub.textContent='Last watched: '+rec[0].name;}catch(e){}
  function hide(){if(v.currentSrc||v.getAttribute('src'))poster.classList.add('hide');}
  v.addEventListener('play',hide);v.addEventListener('playing',hide);v.addEventListener('loadeddata',hide);
})();

;

(function(){
  var v=document.getElementById('v');if(!v)return;
  function on(){document.body.classList.add('eaglePlaying');}
  function off(){if(v.paused||v.ended)document.body.classList.remove('eaglePlaying');}
  v.addEventListener('playing',on);v.addEventListener('play',on);
  v.addEventListener('pause',off);v.addEventListener('ended',off);
})();

;

/* 🌍 News language: same detection as the UI language (which loads
   later), so standby/Teletext fetch the native shard first:
   shards/news-<lang>.json, English shards/news.json fallback.
   Horoscope (107) and Football (112) merge in from English. */
(function(){
  var LANGS=["en","sq","it","de","fr","es","tr"];
  function norm(x){x=String(x||"").toLowerCase().split("-")[0];return LANGS.indexOf(x)>=0?x:null;}
  window.__eagleUiLang=function(){
    if(window.__eagleLang&&norm(window.__eagleLang))return window.__eagleLang;
    try{var q=new URLSearchParams(location.search).get("lang");if(norm(q))return norm(q);}catch(e){}
    try{var saved=localStorage.getItem("eagleTvLang");
      if(saved&&saved!=="auto"&&norm(saved))return norm(saved);}catch(e){}
    var list=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language];
    for(var i=0;i<list.length;i++){var n=norm(list[i]);if(n)return n;}
    return "en";
  };
  function fetchJson(url){
    return fetch(url,{cache:"no-cache"}).then(function(r){
      if(!r.ok)throw new Error(r.status);return r.json();});
  }
  window.__eagleLoadNews=function(){
    var lang=window.__eagleUiLang();
    if(lang==="en")return fetchJson("./shards/news.json");
    return Promise.all([
      fetchJson("./shards/news-"+lang+".json").catch(function(){return null;}),
      fetchJson("./shards/news.json").catch(function(){return null;})
    ]).then(function(parts){
      var native=parts[0],en=parts[1];
      if(!native||!native.pages||!native.pages["101"])return en;
      if(en&&en.pages){
        ["107","112"].forEach(function(pg){
          if(!native.pages[pg]&&en.pages[pg])native.pages[pg]=en.pages[pg];});
        if(en.welcome&&!native.welcome)native.welcome=en.welcome;
      }
      return native;
    });
  };
})();

;

/* 📰 Teletext World News (T / News button): build-time headlines from
   shards/news.json. Audio keeps playing — radio companion. */
(function(){
  var panel=document.getElementById('newsPanel'),btn=document.getElementById('newsBtn'),
      closeBtn=document.getElementById('newsClose'),content=document.getElementById('newsContent'),
      msg=document.getElementById('newsMsg'),foot=document.getElementById('newsFoot'),
      pageNo=document.getElementById('newsPageNo'),title=document.getElementById('newsTitle'),
      clock=document.getElementById('newsClock');
  if(!panel||!btn)return;
  var data=null,page='100',open=false,typed='',typedTimer=0;
  var labels={'100':'Index','101':'World','102':'BBC','103':'Al Jazeera','104':'Guardian','105':'DW','106':'Sky','107':'Horoscope','108':'Sport','109':'Business','110':'Technology','111':'Entertainment','112':'Football'};
  var BASE_LABELS=JSON.parse(JSON.stringify(labels));
  function applyShardLabels(){
    labels=JSON.parse(JSON.stringify(BASE_LABELS));
    if(!data||!data.pages)return;
    ['101','102','103','104','105','106','108','109','110','111'].forEach(function(pg){
      var t=data.pages[pg]&&data.pages[pg].title;
      if(t)labels[pg]=t.length>16?t.slice(0,15)+'…':t;
    });
  }
  function esc(x){return String(x||'').replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
  function tick(){var d=new Date();clock.textContent=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');}
  function when(t){if(!t)return'';var d=new Date(t);if(isNaN(d))return'';return d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});}
  function renderFoot(){
    foot.innerHTML=Object.keys(labels).map(function(p){
      return '<button type="button" data-page="'+p+'" class="'+(p===page?'on':'')+'">'+p+' '+labels[p]+'</button>';
    }).join('');
    Array.prototype.forEach.call(foot.querySelectorAll('button'),function(b){
      b.onclick=function(){show(b.dataset.page);};
    });
    var on=foot.querySelector('button.on');
    if(on)foot.scrollLeft=Math.max(0,on.offsetLeft-(foot.clientWidth-on.offsetWidth)/2);
  }
  function show(p,scrollReading){
    if(window.__eagleNewsVoice&&(window.__eagleNewsVoice.isTeletext()||window.__eagleNewsVoice.isHoroscope())&&!window.__eagleVoiceDriving)window.__eagleNewsVoice.stop();
    page=labels[p]?p:'100';pageNo.textContent='P'+page;tick();renderFoot();
    if(!data){title.textContent='World News';msg.textContent='Loading headlines…';msg.style.display='block';content.innerHTML='';return;}
    msg.style.display='none';
    if(page==='100'){
      title.textContent='News Index';
      content.innerHTML='<div class="newsIndex">'+Object.keys(labels).slice(1).map(function(p){
        var pg=data.pages[p];return '<button type="button" data-page="'+p+'"><b>'+p+'</b>'+esc(pg?pg.title:labels[p])+'</button>';
      }).join('')+'</div><p class="newsMeta">Updated '+esc(when(data.updated))+' · Type a page number or use arrows</p>';
      Array.prototype.forEach.call(content.querySelectorAll('button'),function(b){b.onclick=function(){show(b.dataset.page);};});
      return;
    }
    var pg=data.pages[page];
    title.textContent=pg?pg.title:labels[page];
    if(page==='107'){
      if(!pg||!pg.signs||!pg.signs.length){content.innerHTML='<p>No horoscope on this page right now.</p>';return;}
      var saved='';try{saved=localStorage.getItem('eagle_horoscope_sign')||'';}catch(e){}
      /* No sign pinned on this device = no default. Never fall back
         to Aries; the visitor picks their own sign and
         it is pinned in this device's localStorage only. */
      var sel=pg.signs.filter(function(x){return x.sign===saved;})[0]||null;
      var ordered=sel?[sel].concat(pg.signs.filter(function(x){return x.sign!==sel.sign;})):pg.signs;
      content.innerHTML='<div class="signGrid">'+ordered.map(function(x){
        return '<button type="button" data-sign="'+esc(x.sign)+'" aria-pressed="'+(sel&&x.sign===sel.sign?'true':'false')+'" class="'+(sel&&x.sign===sel.sign?'on':'')+'">'+(sel&&x.sign===sel.sign?'📌 ':'')+esc(x.sign)+'<small>'+esc(x.dates)+'</small></button>';
      }).join('')+'</div>'+(sel
        ?'<article class="newsItem horoReading"><h3>'+esc(sel.sign)+' · '+esc(sel.dates)+'</h3><p class="horoText">'+esc(sel.text)+'</p><div class="newsMeta"><b>Daily horoscope</b>'+(sel.date?' · '+esc(sel.date):'')+'</div></article>'
        :'<article class="newsItem horoReading"><h3>Pick your sign</h3><p class="horoText">Tap your sign above. It stays pinned on this device, and Listen will read that sign.</p></article>');
      Array.prototype.forEach.call(content.querySelectorAll('.signGrid button'),function(b){b.onclick=function(){try{localStorage.setItem('eagle_horoscope_sign',b.dataset.sign);}catch(e){}if(window.__eagleStandbyNews&&window.__eagleStandbyNews.refreshHoroscopeButton)window.__eagleStandbyNews.refreshHoroscopeButton();show('107',true);};});
      var body=document.getElementById('newsBody'),art=content.querySelector('.horoReading');
      if(scrollReading&&art){
        var top=body.scrollTop+art.getBoundingClientRect().top-body.getBoundingClientRect().top-10;
        try{body.scrollTo({top:top,behavior:'smooth'});}catch(e){body.scrollTop=top;}
      }else body.scrollTop=0;
      return;
    }
    if(page==='112'){fbStart();return;}
    clearInterval(fbTimer);
    if(!pg||!pg.items||!pg.items.length){content.innerHTML='<p>No headlines on this page right now.</p>';return;}
    content.innerHTML=pg.items.map(function(it){
      return '<article class="newsItem"><h3>'+esc(it.title)+'</h3>'+(it.summary?'<p>'+esc(it.summary)+'</p>':'')+
        '<div class="newsMeta"><b>'+esc(it.source)+'</b>'+(it.time?' · '+esc(when(it.time)):'')+'</div></article>';
    }).join('');
    document.getElementById('newsBody').scrollTop=0;
  }
  var fbTimer=0,fbLive=null;
  function fbChips(form){
    if(!form||!form.length)return '';
    return '<span class="fbForm">'+form.map(function(f){
      return '<span class="fbChip '+esc(f.r)+'" title="'+esc(f.r)+' ('+(f.ha==='H'?'home':'away')+')">'+esc(f.r)+'<small>'+esc(f.ha)+'</small></span>';
    }).join('')+'</span>';
  }
  function fbWhen(m){
    var d=new Date(m.date);
    if(m.state==='in')return 'LIVE '+(m.clock||'');
    if(m.state==='post')return 'Full time · '+d.toLocaleDateString([],{weekday:'short',day:'numeric',month:'short'});
    return d.toLocaleDateString([],{weekday:'short',day:'numeric',month:'short'})+' · '+d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});
  }
  function renderFootball(matches,note){
    if(page!=='112'||!open)return;
    title.textContent='Football';
    if(!matches||!matches.length){content.innerHTML='<p>No football scores right now.</p>';return;}
    var order=['Premier League','La Liga','Serie A','Bundesliga','Ligue 1','Champions League'],html='';
    order.forEach(function(lg){
      var ms=matches.filter(function(m){return m.league===lg;});
      if(!ms.length)return;
      ms.sort(function(a,b){return String(a.date).localeCompare(String(b.date));});
      html+='<div class="fbLeague">'+esc(lg)+'</div>'+ms.map(function(m){
        var score=(m.hs==null||m.as==null)?'v':esc(m.hs)+' – '+esc(m.as);
        return '<article class="fbMatch"><div class="fbRow"><span class="fbTeam">'+esc(m.home)+' '+fbChips(m.homeForm)+'</span>'+
          '<span class="fbScore'+(m.state==='in'?' live':'')+'">'+score+'</span>'+
          '<span class="fbTeam away">'+fbChips(m.awayForm)+' '+esc(m.away)+'</span></div>'+
          '<div class="fbWhen">'+esc(fbWhen(m))+'</div></article>';
      }).join('');
    });
    content.innerHTML=html+'<p class="newsMeta">'+esc(note||'')+'</p>';
  }
  function fbShardMatches(){
    var pg=data&&data.pages&&data.pages['112'];
    return (pg&&pg.matches)||[];
  }
  function fbLiveFetch(){
    if(page!=='112'||!open)return;
    var leagues=[['eng.1','Premier League'],['esp.1','La Liga'],['ita.1','Serie A'],['ger.1','Bundesliga'],['fra.1','Ligue 1'],['uefa.champions','Champions League']];
    var shard=fbShardMatches(),formByTeam={};
    shard.forEach(function(m){
      if(m.homeForm)formByTeam[m.home]=m.homeForm;
      if(m.awayForm)formByTeam[m.away]=m.awayForm;
    });
    Promise.all(leagues.map(function(L){
      return fetch('https://site.api.espn.com/apis/site/v2/sports/soccer/'+L[0]+'/scoreboard')
        .then(function(r){if(!r.ok)throw new Error(r.status);return r.json();})
        .then(function(j){
          return (j.events||[]).map(function(ev){
            var comp=(ev.competitions||[{}])[0],cs=comp.competitors||[];
            var home=cs.filter(function(c){return c.homeAway==='home';})[0]||cs[0]||{};
            var away=cs.filter(function(c){return c.homeAway==='away';})[0]||cs[1]||{};
            function nm(c){return (c.team&&(c.team.shortDisplayName||c.team.displayName))||'?';}
            function sc(c){return (c.score&&typeof c.score==='object')?c.score.displayValue:c.score;}
            var st=(ev.status&&ev.status.type)||{};
            var m={league:L[1],home:nm(home),away:nm(away),hs:sc(home),as:sc(away),
              date:ev.date||'',state:st.state||'pre',clock:(ev.status&&ev.status.displayClock)||''};
            if(formByTeam[m.home])m.homeForm=formByTeam[m.home];
            if(formByTeam[m.away])m.awayForm=formByTeam[m.away];
            return m;
          });
        }).catch(function(){return null;});
    })).then(function(parts){
      if(page!=='112'||!open)return;
      var live=[],failed=0;
      parts.forEach(function(x){if(x===null)failed++;else live=live.concat(x);});
      if(!live.length){renderFootball(shard,'Scores from the last update · live refresh unavailable');return;}
      /* Keep finished results from the shard that live no longer lists. */
      var keys={};live.forEach(function(m){keys[m.home+'|'+m.away]=1;});
      shard.forEach(function(m){if(m.state==='post'&&!keys[m.home+'|'+m.away])live.push(m);});
      fbLive=live;
      renderFootball(live,'Live scores · updates every minute · form: last 5 (H home, A away)');
    });
  }
  function fbStart(){
    clearInterval(fbTimer);
    renderFootball(fbLive||fbShardMatches(),'Live scores · updates every minute · form: last 5 (H home, A away)');
    fbLiveFetch();
    fbTimer=setInterval(fbLiveFetch,60000);
  }
  function load(force){
    if(data&&!force){show(page);return;}
    show(page);
    window.__eagleLoadNews().then(function(j){
      if(!j||!j.pages)throw new Error('empty');
      data=j;applyShardLabels();show(page==='100'?'101':page);
    }).catch(function(){
      msg.style.display='block';msg.textContent='News could not load right now. Channels and radio still play as normal.';content.innerHTML='';
    });
  }
  document.addEventListener('eagle-lang-change',function(){data=null;if(open)load(true);});
  function setOpen(on){
    open=!!on;panel.classList.toggle('open',open);panel.setAttribute('aria-hidden',open?'false':'true');
    btn.setAttribute('aria-pressed',open?'true':'false');
    if(open){load();var f=foot.querySelector('button.on')||closeBtn;if(f)f.focus();}
    else {clearInterval(fbTimer);if(window.__eagleNewsVoice&&(window.__eagleNewsVoice.isTeletext()||window.__eagleNewsVoice.isHoroscope()))window.__eagleNewsVoice.stop();btn.focus();}
  }
  var listenBtn=document.getElementById('newsListenBtn');
  if(listenBtn)listenBtn.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();if(window.__eagleNewsVoice)window.__eagleNewsVoice.toggleTeletext();});
  window.__eagleTeletext={
    isOpen:function(){return open;},
    page:function(){return page;},
    items:function(){
      if(!data)return null;
      if(page==='107'){var pg=data.pages['107'];if(!pg||!pg.signs||!pg.signs.length)return[];
        var saved='';try{saved=localStorage.getItem('eagle_horoscope_sign')||'';}catch(e){}
        var sel=pg.signs.filter(function(x){return x.sign===saved;})[0]||null;
        if(!sel)return[];
        return[{title:sel.sign+' · '+sel.dates,summary:sel.text,source:'Daily horoscope',audio:sel.audio,sign:sel.sign}];}
      if(page==='112'){var ms=(fbLive||fbShardMatches());
        return ms.slice(0,20).map(function(m){
          var score=(m.hs==null||m.as==null)?'versus':m.hs+' , '+m.as;
          return {title:m.league+'. '+m.home+' '+score+' '+m.away,summary:fbWhen(m)};
        });}
      var pg2=data.pages[page];return (pg2&&pg2.items)||[];
    },
    showPage:function(p){window.__eagleVoiceDriving=true;try{show(p);}finally{window.__eagleVoiceDriving=false;}},
    highlight:function(i){
      var arts=content.querySelectorAll('.newsItem');
      Array.prototype.forEach.call(arts,function(a,j){a.classList.toggle('speaking',j===i);});
      if(arts[i]){try{arts[i].scrollIntoView({block:'nearest',behavior:'smooth'});}catch(e){}}
    },
    clearHighlight:function(){Array.prototype.forEach.call(content.querySelectorAll('.newsItem.speaking'),function(a){a.classList.remove('speaking');});}
  };
  btn.onclick=function(){setOpen(!open);};
  closeBtn.onclick=function(){setOpen(false);};
  document.addEventListener('keydown',function(e){
    var t=e.target,typing=t&&t.matches&&t.matches('input,textarea,select,[contenteditable="true"]');
    if(typing||e.ctrlKey||e.metaKey||e.altKey)return;
    if(open){
      if(e.key==='Escape'){e.preventDefault();e.stopPropagation();setOpen(false);return;}
      if(/^[0-9]$/.test(e.key)){
        e.preventDefault();e.stopPropagation();typed+=e.key;pageNo.textContent='P'+typed;
        clearTimeout(typedTimer);
        if(typed.length===3){var p=typed;typed='';show(p);}
        else typedTimer=setTimeout(function(){typed='';show(page);},1400);
        return;
      }
      if(e.key==='ArrowRight'||e.key==='ArrowLeft'){
        var keys=Object.keys(labels),i=keys.indexOf(page);
        i=(i+(e.key==='ArrowRight'?1:-1)+keys.length)%keys.length;
        e.preventDefault();show(keys[i]);return;
      }
      return;
    }
    if(String(e.key||'').toLowerCase()==='t'&&!e.repeat){e.preventDefault();setOpen(true);}
  },true);
  setInterval(function(){if(open)tick();},30000);
})();

;

/* Standby news cycle: rotates Teletext headlines on the pre-play
   poster, stops the moment anything plays, resumes on standby
   (stream ended). Reduced-motion visitors get one static headline. */
(function(){
  var poster=document.getElementById('prePlayPoster'),v=document.getElementById('v');
  if(!poster||!v)return;
  var box=document.createElement('div');box.id='standbyNews';
  box.innerHTML='<div class="snHead"><span>🦅 Eagle TV</span><span class="snSection">P101 World News</span><span class="snClock"></span></div>'+
    '<div class="snBody"><a class="snHeadline" target="_blank" rel="noopener noreferrer"></a><p class="snSummary"></p><div class="snMeta"></div></div>'+
    '<div class="snFoot"><span class="snHint">Tap headline to read ↗</span><span class="snSelect">Select a channel below</span><span class="snBar"><i></i></span><span class="snCount"></span><button type="button" class="snListen eagleListenBtn" aria-pressed="false" aria-label="Listen to the news bulletin">Listen</button><button type="button" class="snSpeaker eagleSpeakerBtn" aria-pressed="true" aria-label="Loudspeaker on — tap for earpiece" title="Loudspeaker / earpiece">Loudspeaker</button><button type="button" class="snHoro" aria-pressed="false" aria-haspopup="true" aria-expanded="false" aria-label="Pick your horoscope sign">Horoscope</button><button type="button" class="snHoroChange" hidden aria-label="Change your pinned horoscope sign" title="Change sign">✎</button><button type="button" class="snMusic" aria-pressed="false" aria-label="Play standby music">Music</button></div><div class="snSignPicker" hidden><div class="snSignTitle">Pick your sign — pinned on this device</div><div class="snSignGrid"></div></div>';
  poster.appendChild(box);
  var body=box.querySelector('.snBody'),head=box.querySelector('.snHeadline'),
      sum=box.querySelector('.snSummary'),meta=box.querySelector('.snMeta'),
      clock=box.querySelector('.snClock'),bar=box.querySelector('.snBar'),
      count=box.querySelector('.snCount'),hint=box.querySelector('.snHint'),
      musicBtn=box.querySelector('.snMusic'),listenBtn=box.querySelector('.snListen'),speakerBtn=box.querySelector('.snSpeaker'),horoBtn=box.querySelector('.snHoro'),horoChangeBtn=box.querySelector('.snHoroChange'),signPicker=box.querySelector('.snSignPicker'),signGrid=box.querySelector('.snSignGrid'),signTitle=box.querySelector('.snSignTitle'),sectionEl=box.querySelector('.snSection');
  var items=[],signs=[],idx=0,timer=0,active=false,loaded=false;
  var reduced=false;
  try{reduced=!!(window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches);}catch(e){}
  function when(t){if(!t)return'';var d=new Date(t);if(isNaN(d))return'';return d.toLocaleTimeString([],{hour:'2-digit',minute:'2-digit'});}
  function tickClock(){var d=new Date();clock.textContent=String(d.getHours()).padStart(2,'0')+':'+String(d.getMinutes()).padStart(2,'0');}
  function safeLink(u){
    try{var x=new URL(String(u||''));return (x.protocol==='https:'||x.protocol==='http:')?x.href:'';}
    catch(e){return '';}
  }
  function render(){
    if(!items.length)return;
    var it=items[idx%items.length];
    if(sectionEl)sectionEl.textContent='P'+(it._page||'101')+' '+(it._section||'World News');
    head.textContent=it.title||'';
    var link=safeLink(it.link);
    if(link){
      head.href=link;
      head.setAttribute('aria-label',(it.title||'Headline')+' — read the full article (opens in a new tab)');
      hint.style.display='';
    }else{
      head.removeAttribute('href');head.removeAttribute('aria-label');
      hint.style.display='none';
    }
    sum.textContent=it.summary||'';
    sum.style.display=it.summary?'':'none';
    meta.innerHTML='';
    var b=document.createElement('b');b.textContent=it.source||'World News';meta.appendChild(b);
    if(it.time)meta.appendChild(document.createTextNode(' · '+when(it.time)));
    count.textContent=(idx%items.length+1)+' / '+items.length;
    tickClock();
    bar.classList.remove('run');
    if(!reduced&&active){void bar.offsetWidth;bar.classList.add('run');}
  }
  function advance(){
    if(reduced){render();return;}
    body.classList.add('fade');
    setTimeout(function(){idx=(idx+1)%items.length;render();body.classList.remove('fade');},460);
  }

  /* Quiet standby music: Ed's chosen drums groove (example 1),
     recreated with WebAudio — kick, snare, hats and shaker over warm
     bass and soft chords, so there is no audio file and no licence
     to worry about. Off by default; browsers require a tap first. */
  /* iPhone loudspeaker / earpiece + phone volume (Ed, 2026-12-23):
     The old 'playback' session ignored the silent switch and
     used the separate media volume, so the presenter kept
     talking with the phone volume/silent fully down.
     Loudspeaker (default) now uses 'ambient': iOS routes it to
     the loudspeaker AND it obeys the silent switch and the
     phone (ringer) volume, like other non-essential sound.
     Earpiece uses 'play-and-record': iOS routes it to the
     earpiece receiver and the side buttons set its (call)
     volume — but iOS gives no earpiece category that also
     obeys the silent switch, so earpiece ignores silent.
     That trade-off is an iOS limit, not a page choice.
     TV/radio channels restore 'playback' (see play()), and
     stopping presenter/music/welcome restores it too, so a
     channel underneath is never left silenced or earpieced.
     Choice is remembered on this device. Supported on newer
     iOS Safari; harmless where unsupported. */
  var SPEAKER_LABEL={en:['Loudspeaker','Earpiece'],sq:['Altoparlant','Dëgjuese'],
    it:['Altoparlante','Auricolare'],de:['Lautsprecher','Hörer'],
    fr:['Haut-parleur','Écouteur'],es:['Altavoz','Auricular'],tr:['Hoparlör','Ahize']};
  function audioRoute(){
    var r='';try{r=localStorage.getItem('eagleAudioRoute')||'';}catch(e){}
    return r==='earpiece'?'earpiece':'speaker';
  }
  function setAudioSession(type){
    try{if(navigator.audioSession)navigator.audioSession.type=type;}catch(e){}
  }
  /* Presenter/music/welcome session for the chosen route. */
  window.__eaglePlaybackAudio=function(){
    setAudioSession(audioRoute()==='earpiece'?'play-and-record':'ambient');
  };
  /* Normal media session for TV/radio/YouTube channels. */
  window.__eagleMediaAudio=function(){setAudioSession('playback');};
  /* Back to media once nothing presenter-like is sounding. */
  window.__eagleRestoreMediaAudio=function(){
    if(musicOn||window.__eagleVoiceOn||window.__eagleWelcomeOn)return;
    setAudioSession('playback');
  };
  function syncSpeakerBtns(){
    var ear=audioRoute()==='earpiece';
    var L=SPEAKER_LABEL[window.__eagleLang]||SPEAKER_LABEL.en;
    Array.prototype.forEach.call(document.querySelectorAll('.eagleSpeakerBtn'),function(b){
      b.setAttribute('aria-pressed',ear?'false':'true');
      b.textContent=b.id==='newsSpeakerBtn'?'':(ear?L[1]:L[0]);
      b.setAttribute('aria-label',ear?(L[1]+' — tap for '+L[0].toLowerCase()):(L[0]+' — tap for '+L[1].toLowerCase()));
      b.title=L[0]+' / '+L[1];
    });
  }
  window.__eagleSyncSpeakerBtns=syncSpeakerBtns;
  function toggleSpeaker(){
    var next=audioRoute()==='earpiece'?'speaker':'earpiece';
    try{localStorage.setItem('eagleAudioRoute',next);}catch(e){}
    if(musicOn||window.__eagleVoiceOn||window.__eagleWelcomeOn)
      window.__eaglePlaybackAudio();
    syncSpeakerBtns();
  }
  if(speakerBtn)speakerBtn.addEventListener('click',function(e){
    e.preventDefault();e.stopPropagation();toggleSpeaker();
  });
  var newsSpeakerBtn=document.getElementById('newsSpeakerBtn');
  if(newsSpeakerBtn)newsSpeakerBtn.addEventListener('click',function(e){
    e.preventDefault();e.stopPropagation();toggleSpeaker();
  });
  document.addEventListener('eagle-lang-change',syncSpeakerBtns);
  syncSpeakerBtns();
  var AC=window.AudioContext||window.webkitAudioContext;
  var musicOn=false,actx=null,master=null,musicTimers=[],musicNodes=[],noiseBuf=null,barIdx=0,ducked=false;
  var STEP=60/100/4; /* 100 BPM, sixteenth notes, as in the example */
  /* C – Am – F – G, one bar each: warm and forward-moving. */
  var BARS=[
    {bass:65.41,chord:[261.63,329.63,392.00]},
    {bass:55.00,chord:[220.00,261.63,329.63]},
    {bass:43.65,chord:[174.61,220.00,261.63]},
    {bass:49.00,chord:[196.00,246.94,293.66]}
  ];
  function musicLater(fn,ms){musicTimers.push(setTimeout(fn,ms));}
  function track(o){musicNodes.push(o);o.onended=function(){var k=musicNodes.indexOf(o);if(k>=0)musicNodes.splice(k,1);};}
  function env(g,t,peak,decay){
    g.gain.setValueAtTime(0.0001,t);
    g.gain.exponentialRampToValueAtTime(peak,t+0.008);
    g.gain.exponentialRampToValueAtTime(0.0001,t+decay);
  }
  function kick(t){
    var o=actx.createOscillator(),g=actx.createGain();
    o.type='sine';
    o.frequency.setValueAtTime(150,t);
    o.frequency.exponentialRampToValueAtTime(48,t+0.12);
    env(g,t,0.55,0.24);
    o.connect(g);g.connect(master);o.start(t);o.stop(t+0.26);track(o);
  }
  function noise(t,peak,decay,type,freq){
    var src=actx.createBufferSource(),g=actx.createGain(),fl=actx.createBiquadFilter();
    src.buffer=noiseBuf;fl.type=type;fl.frequency.value=freq;
    env(g,t,peak,decay);
    src.connect(fl);fl.connect(g);g.connect(master);
    src.start(t);src.stop(t+decay+0.05);track(src);
  }
  function snare(t){noise(t,0.20,0.16,'bandpass',1800);noise(t,0.07,0.09,'highpass',3500);}
  function hat(t,open){noise(t,open?0.055:0.04,open?0.16:0.05,'highpass',7500);}
  function shaker(t){noise(t,0.028,0.09,'bandpass',5200);}
  function bassNote(t,freq){
    var o=actx.createOscillator(),g=actx.createGain(),fl=actx.createBiquadFilter();
    o.type='triangle';o.frequency.value=freq;
    fl.type='lowpass';fl.frequency.value=420;
    env(g,t,0.20,0.34);
    o.connect(fl);fl.connect(g);g.connect(master);
    o.start(t);o.stop(t+0.38);track(o);
  }
  function chordStab(t,freqs){
    freqs.forEach(function(f){
      var o=actx.createOscillator(),g=actx.createGain(),fl=actx.createBiquadFilter();
      o.type='triangle';o.frequency.value=f;
      fl.type='lowpass';fl.frequency.value=1600;
      env(g,t,0.035,0.55);
      o.connect(fl);fl.connect(g);g.connect(master);
      o.start(t);o.stop(t+0.6);track(o);
    });
  }
  function scheduleBar(t,bar){
    var b=BARS[bar%BARS.length];
    for(var step=0;step<16;step++){
      var st=t+step*STEP;
      if(step===0||step===7||step===10)kick(st);
      if(step===4||step===12)snare(st);
      if(step%2===0)hat(st,step===14);
      if(step%2===1)shaker(st);
      if(step===0||step===7||step===10) bassNote(st,b.bass*(step===10?1.5:1));
      if(step===0||step===10)chordStab(st,b.chord);
    }
  }
  function musicLoop(){
    if(!musicOn||!actx)return;
    var barDur=STEP*16,t=actx.currentTime+0.06;
    scheduleBar(t,barIdx);barIdx++;
    musicLater(musicLoop,barDur*1000);
  }
  /* Fixed music level (Ed, 2026-12-23): no volume slider —
     the phone volume controls voice and music together, with
     music sitting behind the voice at about 65% of full level,
     ducking further while a presenter speaks. */
  try{localStorage.removeItem('eagleMusicVolume');}catch(e){}
  function musicGain(){return 0.65*(ducked?0.45:1);}
  function applyMusicGain(sec){
    if(!actx||!master||!musicOn)return;
    var t=actx.currentTime;
    try{master.gain.cancelScheduledValues(t);
    master.gain.setValueAtTime(Math.max(master.gain.value,0.0001),t);
    master.gain.exponentialRampToValueAtTime(musicGain(),t+(sec||0.25));}catch(e){}
  }
  function syncMusicBtn(){
    if(!musicBtn)return;
    musicBtn.setAttribute('aria-pressed',musicOn?'true':'false');
    musicBtn.setAttribute('aria-label',musicOn?'Stop standby music':'Play standby music');
    musicBtn.textContent=musicOn?'Music on':'Music';
  }
  function startMusic(){
    if(musicOn||!AC)return;
    window.__eaglePlaybackAudio();
    try{
      if(!actx){
        actx=new AC();
        master=actx.createGain();master.gain.value=0.0001;
        master.connect(actx.destination);
        noiseBuf=actx.createBuffer(1,actx.sampleRate,actx.sampleRate);
        var d=noiseBuf.getChannelData(0);
        for(var i=0;i<d.length;i++)d[i]=Math.random()*2-1;
      }
      if(actx.state==='suspended')actx.resume();
      musicOn=true;syncMusicBtn();
      var t=actx.currentTime;
      master.gain.cancelScheduledValues(t);
      master.gain.setValueAtTime(Math.max(master.gain.value,0.0001),t);
      master.gain.exponentialRampToValueAtTime(musicGain(),t+0.8);
      barIdx=0;musicLoop();
    }catch(e){musicOn=false;syncMusicBtn();}
  }
  function stopMusic(){
    if(!musicOn&&!actx){syncMusicBtn();return;}
    musicOn=false;syncMusicBtn();
    musicTimers.forEach(clearTimeout);musicTimers=[];
    if(actx&&master){
      var t=actx.currentTime;
      try{
        master.gain.cancelScheduledValues(t);
        master.gain.setValueAtTime(Math.max(master.gain.value,0.0001),t);
        master.gain.exponentialRampToValueAtTime(0.0001,t+0.45);
      }catch(e){}
      var nodes=musicNodes.slice();musicNodes=[];
      setTimeout(function(){nodes.forEach(function(o){try{o.stop();}catch(e){}});},520);
      setTimeout(function(){window.__eagleRestoreMediaAudio();},600);
    }
  }
  window.__eagleStopStandbyMusic=stopMusic;
  window.__eagleDuckStandbyMusic=function(on){
    ducked=!!on;
applyMusicGain(0.4);
  };
  /* Pinned horoscope sign: saved per device in localStorage, so
     everyone gets their own sign. No sign pinned = the horoscope
     button opens the 12-sign picker instead of reading Aries. */
  var ZODIAC=['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces'];
  var PICK_LABEL={en:'Pick your sign — pinned on this device',sq:'Zgjidh shenjën tënde — ruhet në këtë pajisje',it:'Scegli il tuo segno — salvato su questo dispositivo',de:'Wähle dein Sternzeichen — auf diesem Gerät gespeichert',fr:'Choisis ton signe — enregistré sur cet appareil',es:'Elige tu signo — guardado en este dispositivo',tr:'Burcunu seç — bu cihazda saklanır'};
  function pinnedSign(){
    var saved='';try{saved=localStorage.getItem('eagle_horoscope_sign')||'';}catch(e){}
    return ZODIAC.indexOf(saved)>=0?saved:'';
  }
  function updateHoroBtn(){
    var sign=pinnedSign();
    if(horoBtn){
      horoBtn.textContent=sign?sign:'Horoscope';
      horoBtn.setAttribute('aria-label',sign?'Listen to your '+sign+' horoscope':'Pick your horoscope sign');
      horoBtn.title=sign?sign+' pinned on this device':'Pick your sign';
    }
    if(horoChangeBtn)horoChangeBtn.hidden=!sign;
    if(window.__eagleNewsVoice&&window.__eagleNewsVoice.refreshLabels)window.__eagleNewsVoice.refreshLabels();
  }
  function renderSignPicker(){
    if(!signGrid)return;
    if(signTitle)signTitle.textContent=PICK_LABEL[window.__eagleLang]||PICK_LABEL.en;
    var sign=pinnedSign();
    if(!signs.length){signGrid.innerHTML='<span style="color:#94A3B8;font-weight:700">Loading signs…</span>';return;}
    var ordered=sign?signs.filter(function(x){return x.sign===sign;}).concat(signs.filter(function(x){return x.sign!==sign;})):signs;
    signGrid.innerHTML='';
    ordered.forEach(function(x){
      var b=document.createElement('button');
      b.type='button';b.dataset.sign=x.sign;
      b.className=(x.sign===sign?'on':'');
      b.setAttribute('aria-pressed',x.sign===sign?'true':'false');
      b.textContent=(x.sign===sign?'📌 ':'')+x.sign;
      var sm=document.createElement('small');sm.textContent=x.dates||'';b.appendChild(sm);
      b.addEventListener('click',function(e){
        e.preventDefault();e.stopPropagation();
        try{localStorage.setItem('eagle_horoscope_sign',x.sign);}catch(err){}
        closeSignPicker();updateHoroBtn();
        if(window.__eagleNewsVoice)window.__eagleNewsVoice.toggleHoroscope();
      });
      signGrid.appendChild(b);
    });
  }
  function openSignPicker(){
    if(!signPicker)return;
    renderSignPicker();
    signPicker.hidden=false;
    if(horoBtn)horoBtn.setAttribute('aria-expanded','true');
    clearInterval(timer);timer=0;bar.classList.remove('run');
    var first=signGrid&&signGrid.querySelector('button');
    if(first)first.focus();
  }
  function closeSignPicker(){
    if(signPicker)signPicker.hidden=true;
    if(horoBtn)horoBtn.setAttribute('aria-expanded','false');
  }
  if(horoChangeBtn)horoChangeBtn.addEventListener('click',function(e){
    e.preventDefault();e.stopPropagation();
    if(signPicker&&!signPicker.hidden){closeSignPicker();return;}
    openSignPicker();
  });
  if(listenBtn)listenBtn.addEventListener('click',function(e){
    e.preventDefault();e.stopPropagation();
    if(window.__eagleNewsVoice)window.__eagleNewsVoice.toggleStandby();
  });
  if(horoBtn)horoBtn.addEventListener('click',function(e){
    e.preventDefault();e.stopPropagation();
    if(window.__eagleNewsVoice&&window.__eagleNewsVoice.isHoroscope()){window.__eagleNewsVoice.toggleHoroscope();return;}
    if(!pinnedSign()){
      if(signPicker&&!signPicker.hidden)closeSignPicker();else openSignPicker();
      return;
    }
    closeSignPicker();
    if(window.__eagleNewsVoice)window.__eagleNewsVoice.toggleHoroscope();
  });
  window.__eagleStandbyNews={
    items:function(){return items;},
    horoscope:function(){
      if(!signs.length)return null;
      var sign=pinnedSign();if(!sign)return null;
      var sel=signs.filter(function(x){return x.sign===sign;})[0]||null;
      if(!sel)return null;
      return {title:sel.sign+' · '+sel.dates,summary:sel.text,audio:sel.audio,sign:sel.sign};
    },
    pinnedSign:pinnedSign,
    signs:function(){return signs;},
    refreshHoroscopeButton:updateHoroBtn,
    index:function(){return idx;},
    isActive:function(){return active;},
    showAt:function(i){if(!items.length)return;idx=((i%items.length)+items.length)%items.length;render();},
    pauseRotation:function(){clearInterval(timer);timer=0;bar.classList.remove('run');},
    resumeRotation:function(){if(active&&!reduced&&items.length>1&&!document.hidden&&!timer){render();timer=setInterval(advance,7500);}}
  };
  if(musicBtn){
    if(!AC){musicBtn.style.display='none';}
    musicBtn.addEventListener('click',function(e){
      e.preventDefault();e.stopPropagation();
      if(musicOn)stopMusic();else startMusic();
    });
  }
  function hasSrc(){return !!(v.currentSrc||v.getAttribute('src'));}
  function start(){
    if(!loaded||!items.length||active)return;
    if(hasSrc()&&!v.paused&&!v.ended)return;
    active=true;poster.classList.remove('hide');poster.classList.add('newsOn');
    poster.removeAttribute('aria-hidden');
    render();
    if(!reduced&&items.length>1&&!document.hidden)timer=setInterval(advance,7500);
  }
  function stop(){
    /* Only a real channel/radio stream stops the cycle. Tapping the
       standby screen can make the empty <video> fire 'play' with no
       source at all — that must never hide the news. */
    if(!hasSrc()){try{v.pause();}catch(e){}if(!active)start();return;}
    active=false;clearInterval(timer);timer=0;stopMusic();if(window.__eagleNewsVoice&&(window.__eagleNewsVoice.isStandby()||window.__eagleNewsVoice.isHoroscope()))window.__eagleNewsVoice.stop();
    poster.classList.remove('newsOn');poster.classList.add('hide');
    poster.setAttribute('aria-hidden','true');
    bar.classList.remove('run');
  }
  function load(force){
    if(loaded&&!force)return;loaded=true;
    window.__eagleLoadNews().then(function(j){
      if(!j||!j.pages)throw new Error('empty');
      var seen={},out=[];
      /* Standby order: main news first, then Sport, Business,
         Technology and Entertainment, then the deeper main-source
         pages. Deduped by headline throughout. */
      ['101','108','109','110','111','102','103','104','105','106'].forEach(function(pg){
        var page=j&&j.pages&&j.pages[pg];
        ((page&&page.items)||[]).forEach(function(it){
          var key=String(it.title||'').toLowerCase().trim();
          if(!key||seen[key])return;seen[key]=1;
          it._page=pg;it._section=(page&&page.title)||'World News';
          out.push(it);
        });
      });
      items=out;signs=(j&&j.pages&&j.pages['107']&&j.pages['107'].signs)||[];
      idx=0;updateHoroBtn();
      if(signPicker&&!signPicker.hidden)renderSignPicker();
      if(items.length){if(active)render();else start();}
    }).catch(function(){/* keep the plain poster */});
  }
  document.addEventListener('eagle-lang-change',function(){load(true);});
  v.addEventListener('play',stop);
  v.addEventListener('playing',stop);
  v.addEventListener('loadeddata',function(){if(hasSrc()&&!v.paused)stop();});
  /* Standby taps land on the poster, never on the empty video's native
     controls underneath, so the cycle keeps running. The one exception
     is the headline itself: tapping it opens the full article in a new
     tab. The cycle is not stopped — while the article tab is in front,
     visibilitychange pauses the timer, and it resumes on return. */
  poster.addEventListener('click',function(e){
    var a=(e.target&&e.target.closest)?e.target.closest('a.snHeadline[href]'):null;
    if(a){e.stopPropagation();return;}
    if(e.target&&e.target.closest&&e.target.closest('.snMusic,.snListen,.snSpeaker,.snHoro,.snHoroChange,.snSignPicker')){e.stopPropagation();return;}
    e.preventDefault();e.stopPropagation();if(!active)start();
  });
  v.addEventListener('ended',start);
  v.addEventListener('emptied',function(){if(!v.currentSrc)start();});
  document.addEventListener('visibilitychange',function(){
    if(document.hidden){clearInterval(timer);timer=0;bar.classList.remove('run');if(musicOn){musicTimers.forEach(clearTimeout);musicTimers=[];if(actx&&actx.state==='running')actx.suspend();}}
    else{if(musicOn&&actx){if(actx.state==='suspended')actx.resume();musicLoop();}if(active&&!reduced&&items.length>1){render();timer=setInterval(advance,7500);}}
  });
  updateHoroBtn();
  load();
})();

;

/* 🔊 Listen: spoken news bulletin for anyone who cannot read the
   screen. The daily build pre-renders each headline as a neural
   MP3 (Sonia main, Ryan Sport/Technology) because device voices
   sounded robotic; the player plays that MP3 first and only falls
   back to the device's speechSynthesis voice when no MP3 exists.
   Reads headline and summary (source stays on screen), then next
   headline on its own. Standby music ducks under the voice; any
   channel stops it. */
(function(){
  var synth=window.speechSynthesis;
  var LABELS={en:["Listen","Stop listening","Listen to the news bulletin","Stop listening to the news","Source","🎙️ News voices ","♀ Female presenter","♂ Male presenter","Auto","Horoscope","Stop horoscope","Listen to your horoscope","Stop horoscope"],
    sq:["Dëgjo","Ndalo dëgjimin","Dëgjo buletinin e lajmeve","Ndalo dëgjimin e lajmeve","Burimi","🎙️ Zërat e lajmeve ","♀ Prezantuesja","♂ Prezantuesi","Auto","Horoskopi","Ndalo horoskopin","Dëgjo horoskopin tënd","Ndalo horoskopin"],
    it:["Ascolta","Ferma ascolto","Ascolta il notiziario","Ferma l'ascolto delle notizie","Fonte","🎙️ Voci notizie ","♀ Presentatrice","♂ Presentatore","Auto","Oroscopo","Ferma oroscopo","Ascolta il tuo oroscopo","Ferma oroscopo"],
    de:["Anhören","Anhören stoppen","Nachrichten anhören","Nachrichten-Anhören stoppen","Quelle","🎙️ Nachrichtenstimmen ","♀ Sprecherin","♂ Sprecher","Auto","Horoskop","Horoskop stoppen","Dein Horoskop anhören","Horoskop stoppen"],
    fr:["Écouter","Arrêter l'écoute","Écouter le bulletin d'actualités","Arrêter l'écoute des actualités","Source","🎙️ Voix des actualités ","♀ Présentatrice","♂ Présentateur","Auto","Horoscope","Arrêter l'horoscope","Écouter ton horoscope","Arrêter l'horoscope"],
    es:["Escuchar","Dejar de escuchar","Escuchar el boletín de noticias","Dejar de escuchar las noticias","Fuente","🎙️ Voces de noticias ","♀ Presentadora","♂ Presentador","Auto","Horóscopo","Parar horóscopo","Escucha tu horóscopo","Parar horóscopo"],
    tr:["Dinle","Dinlemeyi durdur","Haber bültenini dinle","Haberleri dinlemeyi durdur","Kaynak","🎙️ Haber sesleri ","♀ Kadın sunucu","♂ Erkek sunucu","Otomatik","Burç","Burcu durdur","Burcunu dinle","Burcu durdur"]};
  var TARGET={en:"en-GB",sq:"sq-AL",it:"it-IT",de:"de-DE",fr:"fr-FR",es:"es-ES",tr:"tr-TR"};
  var mode=null,gen=0,gapTimer=0,horoFrom=null;
  function labels(){return LABELS[window.__eagleLang]||LABELS.en;}
  function sync(){
    var L=labels();
    Array.prototype.forEach.call(document.querySelectorAll('.eagleListenBtn'),function(b){
      var mine=(mode==='standby'&&b.classList.contains('snListen'))||(mode==='teletext'&&b.id==='newsListenBtn')||(mode==='horoscope'&&horoFrom==='teletext'&&b.id==='newsListenBtn');
      b.setAttribute('aria-pressed',mine?'true':'false');
      b.textContent=mine?L[1]:L[0];
      b.setAttribute('aria-label',mine?L[3]:L[2]);
    });
    var pinned='';try{pinned=localStorage.getItem('eagle_horoscope_sign')||'';}catch(e){}
    if(['Aries','Taurus','Gemini','Cancer','Leo','Virgo','Libra','Scorpio','Sagittarius','Capricorn','Aquarius','Pisces'].indexOf(pinned)<0)pinned='';
    Array.prototype.forEach.call(document.querySelectorAll('.snHoro'),function(b){
      var mine=(mode==='horoscope'&&horoFrom==='standby');
      b.setAttribute('aria-pressed',mine?'true':'false');
      b.textContent=mine?L[10]:(pinned?pinned:L[9]);
      b.setAttribute('aria-label',mine?L[12]:(pinned?L[11]+' ('+pinned+')':L[11]));
    });
  }
  var FEMALE=/\bfemale\b|samantha|karen|moira|tessa|fiona|serena|kate|susan|hazel|sonia|libby|mia|aria|jenny|ana|zira|catherine|allison|ava|emma|joanna|salli|amy|nicole|alice|federica|elsa|isabella|anna|katja|amala|audrey|am\u00e9lie|amelie|virginie|denise|monica|paulina|elvira|yelda|emel|sevim/i;
  var MALE=/\bmale\b|daniel|arthur|ryan|thomas|george|david|mark|guy|christopher|eric|brian|matthew|james|oliver|luca|cosimo|stefan|yannick|conrad|henri|jorge|diego|alvaro|\u00e1lvaro|cem|ahmet/i;
  function genderOf(v){var n=String((v&&v.name)||'');if(FEMALE.test(n))return 'female';if(MALE.test(n))return 'male';return '';}
  function allVoices(){try{return synth.getVoices()||[];}catch(e){return[];}}
  function savedVoice(key){
    var id='';try{id=localStorage.getItem(key)||'';}catch(e){}
    if(!id)return null;
    var vs=allVoices();
    for(var i=0;i<vs.length;i++)if(vs[i].voiceURI===id||vs[i].name===id)return vs[i];
    return null;
  }
  function scoreVoice(v,gender,exclude){
    var target=TARGET[window.__eagleLang]||"en-GB",prefix=target.split('-')[0];
    var vl=String(v.lang||'').replace('_','-'),name=String(v.name||''),score=0;
    if(vl.toLowerCase()===target.toLowerCase())score+=100;
    else if(vl.toLowerCase().split('-')[0]===prefix)score+=60;
    else if(prefix!=='en'&&vl.toLowerCase()==='en-gb')score+=10;
    else return -1;
    if(/natural|neural|enhanced|premium/i.test(name))score+=50;
    if(/google/i.test(name))score+=40;
    if(/microsoft/i.test(name)&&/natural|neural|online/i.test(name))score+=35;
    if(/siri/i.test(name))score+=30;
    if(v.localService)score+=5;
    if(v.default)score+=2;
    var g=genderOf(v);
    if(gender&&g===gender)score+=80;
    else if(gender&&g&&g!==gender)score-=80;
    if(exclude&&v===exclude)score-=200;
    return score;
  }
  function pickVoice(gender,exclude){
    if(!synth)return null;
    var manual=savedVoice(gender==='male'?'eagleVoiceMale':'eagleVoiceFemale');
    if(manual)return manual;
    var best=null,bestScore=-1;
    allVoices().forEach(function(v){
      var score=scoreVoice(v,gender,exclude);
      if(score>bestScore){bestScore=score;best=v;}
    });
    return bestScore>=0?best:null;
  }
  /* Two presenters, like Ed's examples 3 (female, friendly) and 4
     (male, warm): she reads the main headlines, he reads Sport,
     and they alternate the other sections. If the device only has
     one usable voice, both fall back to it (slight pitch change). */
  function presenterFor(page){
    if(page==='108'||page==='110')return 'male';
    return 'female';
  }
  function voiceFor(page){
    var gender=presenterFor(page);
    var other=pickVoice(gender==='male'?'female':'male');
    var mine=pickVoice(gender,other);
    if(!mine)mine=other;
    return {voice:mine,gender:gender,same:!!(mine&&other&&mine===other)};
  }
  function textFor(it){
    var L=labels(),parts=[];
    if(it.title)parts.push(String(it.title).trim());
    if(it.summary){var sm=String(it.summary).trim();if(sm.length>260)sm=sm.slice(0,257).replace(/\s+\S*$/,'')+'…';parts.push(sm);}
    /* Source stays on screen, never spoken (Ed, 2026-12-23). */
    return parts.join('. ').replace(/\.\./g,'.');
  }
  var audioEl=null;
  function stopAudio(){
    if(audioEl){try{audioEl.pause();audioEl.removeAttribute('src');audioEl.load();}catch(e){}audioEl=null;}
  }
  function speak(it,myGen,done,page){
    /* Pre-rendered neural presenter MP3 first; device voice only
       as fallback (missing file, load error or blocked play). */
    if(it&&it.audio){
      var finished=false;
      function finish(){if(finished)return;finished=true;stopAudio();if(myGen===gen&&mode)done();}
      function fallback(){if(finished)return;finished=true;stopAudio();speakDevice(it,myGen,done,page);}
      try{
        stopAudio();
        if(window.__eaglePlaybackAudio)window.__eaglePlaybackAudio();
        audioEl=new Audio('./'+it.audio);audioEl.volume=1;audioEl.muted=false;
        audioEl.playsInline=true;audioEl.setAttribute('playsinline','');
        audioEl.setAttribute('webkit-playsinline','');
        audioEl.preload='auto';
        audioEl.onended=finish;
        audioEl.onerror=fallback;
        var pr=audioEl.play();
        if(pr&&pr.catch)pr.catch(fallback);
        return;
      }catch(e){fallback();return;}
    }
    speakDevice(it,myGen,done,page);
  }
  function speakDevice(it,myGen,done,page){
    if(!synth){if(myGen===gen&&mode)done();return;}
    var u=new SpeechSynthesisUtterance(textFor(it));
    var p=voiceFor(page||it._page||'101'),voice=p.voice;
    if(voice){u.voice=voice;u.lang=voice.lang;}
    else u.lang=TARGET[window.__eagleLang]||"en-GB";
    u.rate=0.92;u.pitch=p.same?(p.gender==='male'?0.85:1.05):1;u.volume=1;
    var finished=false;
    function finish(){if(finished)return;finished=true;if(myGen===gen&&mode)done();}
    u.onend=finish;
    u.onerror=function(e){if(e&&(e.error==='interrupted'||e.error==='canceled'))return;finish();};
    try{synth.speak(u);}catch(e){finish();}
  }
  function later(fn,ms,myGen){gapTimer=setTimeout(function(){if(myGen===gen&&mode)fn();},ms);}
  function standbyStep(myGen){
    var sb=window.__eagleStandbyNews;if(!sb)return stop();
    var items=sb.items();
    if(!items||!items.length||!sb.isActive())return stop();
    var it=items[sb.index()%items.length];
    speak(it,myGen,function(){
      later(function(){sb.showAt(sb.index()+1);standbyStep(myGen);},650,myGen);
    });
  }
  /* Horoscope (107) is read separately, never forced into the news bulletin. */
  var PAGE_ORDER=['101','108','109','110','111','102','103','104','105','106'];
  function teletextStep(myGen,i){
    var tt=window.__eagleTeletext;if(!tt||!tt.isOpen())return stop();
    if(tt.page()==='100'){tt.showPage('101');i=0;}
    var items=tt.items();
    if(items===null){later(function(){teletextStep(myGen,0);},600,myGen);return;}
    if(!items.length||i>=items.length){
      if(tt.page()==='112')return stop(); /* football read on its own */
      var next=PAGE_ORDER[(PAGE_ORDER.indexOf(tt.page())+1)%PAGE_ORDER.length];
      tt.showPage(next);
      later(function(){teletextStep(myGen,0);},350,myGen);return;
    }
    tt.highlight(i);
    speak(items[i],myGen,function(){later(function(){teletextStep(myGen,i+1);},650,myGen);},tt.page());
  }
  function horoscopeStep(myGen){
    var it=null;
    if(horoFrom==='teletext'){
      var tt=window.__eagleTeletext;
      if(tt&&tt.isOpen()&&tt.page()==='107'){var its=tt.items();it=its&&its[0];tt.highlight(0);}
    }else if(window.__eagleStandbyNews){
      var sb=window.__eagleStandbyNews;sb.pauseRotation();it=sb.horoscope();
    }
    if(!it)return stop();
    speak(it,myGen,function(){stop();},'107');
  }
  function start(m){
    if(window.__eaglePlaybackAudio)window.__eaglePlaybackAudio();
    stop(true);
    mode=m;window.__eagleVoiceOn=true;var myGen=++gen;
    try{synth.cancel();}catch(e){}
    if(window.__eagleDuckStandbyMusic)window.__eagleDuckStandbyMusic(true);
    sync();
    if(m==='standby'){
      var sb=window.__eagleStandbyNews;if(sb)sb.pauseRotation();
      standbyStep(myGen);
    }else if(m==='horoscope')horoscopeStep(myGen);
    else teletextStep(myGen,0);
  }
  function stop(keepMode){
    gen++;clearTimeout(gapTimer);
    var was=mode;if(!keepMode)mode=null;
    stopAudio();
    if(synth){try{synth.cancel();}catch(e){}}
    if(window.__eagleDuckStandbyMusic)window.__eagleDuckStandbyMusic(false);
    if((was==='standby'||(was==='horoscope'&&horoFrom==='standby'))&&window.__eagleStandbyNews)window.__eagleStandbyNews.resumeRotation();
    if(!keepMode){horoFrom=null;window.__eagleVoiceOn=false;
      if(window.__eagleRestoreMediaAudio)window.__eagleRestoreMediaAudio();}
    if(window.__eagleTeletext)window.__eagleTeletext.clearHighlight();
    sync();
  }
  window.__eagleNewsVoice={
    toggleStandby:function(){if(mode==='standby')stop();else start('standby');},
    toggleTeletext:function(){
      if(mode==='teletext'||mode==='horoscope'){stop();return;}
      var tt=window.__eagleTeletext;
      if(tt&&tt.page()==='107'){horoFrom='teletext';start('horoscope');}
      else start('teletext');
    },
    toggleHoroscope:function(){
      if(mode==='horoscope'){stop();return;}
      horoFrom='standby';start('horoscope');
    },
    stop:function(){stop();},
    isStandby:function(){return mode==='standby';},
    isTeletext:function(){return mode==='teletext';},
    isHoroscope:function(){return mode==='horoscope';},
    refreshLabels:function(){sync();}
  };
  if(!synth){
    /* No device voice: Listen still works from the pre-rendered
       MP3s; only the fallback voice picker is skipped. */
    var v0=document.getElementById('v');
    if(v0){var onPlay0=function(){if((v0.currentSrc||v0.getAttribute('src'))&&mode)stop();};
      v0.addEventListener('play',onPlay0);v0.addEventListener('playing',onPlay0);}
    if(window.__eagleStopStandbyMusic){
      var origStop0=window.__eagleStopStandbyMusic;
      window.__eagleStopStandbyMusic=function(){if(mode)stop();origStop0();};
    }
    sync();
    return;
  }
  /* 🎙️ Voice picker: every voice on this device, for each
     presenter. Auto picks the best female/male voice for the
     player language; a manual pick is remembered and previewed. */
  var voiceLabel=null,voiceSels={};
  function buildVoicePicker(){
    var foot=document.querySelector('footer');if(!foot)return;
    var L=labels();
    if(!voiceLabel){
      voiceLabel=document.createElement('label');voiceLabel.id='voicePicker';voiceLabel.style.marginLeft='8px';
      voiceLabel.appendChild(document.createTextNode(L[5]));
      ['female','male'].forEach(function(g){
        var sel=document.createElement('select');
        sel.id=g==='female'?'voiceFemaleSel':'voiceMaleSel';
        sel.setAttribute('aria-label',g==='female'?L[6]:L[7]);
        sel.style.cssText='font-size:13px;padding:6px 9px;border-radius:999px;border:1px solid var(--controlBorder,#334);background:var(--surface2,rgba(255,255,255,.06));color:var(--text,#fff);cursor:pointer;max-width:190px;margin-left:4px';
        sel.addEventListener('change',function(){
          try{if(sel.value)localStorage.setItem(g==='female'?'eagleVoiceFemale':'eagleVoiceMale',sel.value);
              else localStorage.removeItem(g==='female'?'eagleVoiceFemale':'eagleVoiceMale');}catch(e){}
          if(!mode){ /* preview the chosen presenter */
            try{synth.cancel();}catch(e){}
            if(window.__eaglePlaybackAudio)window.__eaglePlaybackAudio();
            var u=new SpeechSynthesisUtterance('Good evening, and welcome to Eagle TV News.');
            var v=pickVoice(g);if(v){u.voice=v;u.lang=v.lang;}
            u.rate=0.95;u.volume=1;try{synth.speak(u);}catch(e){}
          }
        });
        voiceSels[g]=sel;voiceLabel.appendChild(sel);
      });
      foot.appendChild(voiceLabel);
    }
    voiceLabel.firstChild.textContent=L[5];
    var target=(TARGET[window.__eagleLang]||'en-GB').toLowerCase(),prefix=target.split('-')[0];
    var vs=allVoices().slice().sort(function(a,b){
      function rank(v){var vl=String(v.lang||'').replace('_','-').toLowerCase();
        return vl===target?0:(vl.split('-')[0]===prefix?1:2);}
      return rank(a)-rank(b)||String(a.name).localeCompare(String(b.name));
    });
    ['female','male'].forEach(function(g){
      var sel=voiceSels[g];if(!sel)return;
      sel.setAttribute('aria-label',g==='female'?L[6]:L[7]);
      var saved='';try{saved=localStorage.getItem(g==='female'?'eagleVoiceFemale':'eagleVoiceMale')||'';}catch(e){}
      sel.innerHTML='';
      var auto=document.createElement('option');auto.value='';
      auto.textContent=(g==='female'?'♀ ':'♂ ')+L[8];sel.appendChild(auto);
      vs.forEach(function(v){
        var op=document.createElement('option');op.value=v.voiceURI||v.name;
        op.textContent=v.name+' ('+v.lang+')';sel.appendChild(op);
      });
      sel.value=saved;
      if(sel.value!==saved)sel.value='';
    });
  }
  buildVoicePicker();
  if(synth.addEventListener)synth.addEventListener('voiceschanged',buildVoicePicker);
  var v=document.getElementById('v');
  if(v){var onPlay=function(){if((v.currentSrc||v.getAttribute('src'))&&mode)stop();};
    v.addEventListener('play',onPlay);v.addEventListener('playing',onPlay);}
  /* YouTube Live play stops standby music — stop the voice too. */
  if(window.__eagleStopStandbyMusic){
    var origStop=window.__eagleStopStandbyMusic;
    window.__eagleStopStandbyMusic=function(){if(mode)stop();origStop();};
  }
  document.addEventListener('visibilitychange',function(){
    if(!mode)return;
    if(audioEl){try{if(document.hidden)audioEl.pause();else audioEl.play();}catch(e){}}
    if(synth){try{if(document.hidden)synth.pause();else synth.resume();}catch(e){}}
  });
  sync();
})();

;

/* 🏖️ Holidays: destinations (Wikivoyage) + public holidays (Nager.Date),
   both free, no key, no booking/ads. Country search/picker, country and
   tab remembered per device. Playback keeps running underneath. */
(function(){
"use strict";
var btn=document.getElementById('holidaysBtn'),panel=document.getElementById('holPanel');
if(!btn||!panel)return;
var closeBtn=document.getElementById('holClose'),search=document.getElementById('holSearch'),
    countriesEl=document.getElementById('holCountries'),msg=document.getElementById('holMsg'),
    listEl=document.getElementById('holList'),
    tabDest=document.getElementById('holTabDest'),tabPublic=document.getElementById('holTabPublic');
var API='https://date.nager.at/api/v3';
var WV='https://en.wikivoyage.org/w/api.php';
/* Nager country name -> Wikivoyage page title where they differ. */
var WV_TITLE={US:'United States of America',CZ:'Czech Republic',KR:'South Korea',KP:'North Korea',
  RU:'Russia',IR:'Iran',SY:'Syria',LA:'Laos',VN:'Vietnam',MD:'Moldova',PS:'Palestinian territories',
  TW:'Taiwan',HK:'Hong Kong',MO:'Macau',BN:'Brunei',VA:'Vatican City',CV:'Cape Verde',
  SZ:'Eswatini',TL:'East Timor',MK:'North Macedonia',GB:'United Kingdom',TR:'Turkey',
  BO:'Bolivia',VE:'Venezuela',TZ:'Tanzania',CD:'Democratic Republic of the Congo',CG:'Republic of the Congo'};
var countries=null,current=null,open=false,seq=0,destCache={};
var tab='dest';
try{tab=localStorage.getItem('eagleHolidayTab')==='public'?'public':'dest';}catch(e){}
function dict(){return window.__eagleI18n||{};}
function esc(t){return String(t==null?'':t).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function flag(code){
  if(!/^[A-Z]{2}$/.test(code))return'🏳️';
  return String.fromCodePoint(0x1F1E6+code.charCodeAt(0)-65,0x1F1E6+code.charCodeAt(1)-65);
}
function savedCountry(){try{return localStorage.getItem('eagleHolidayCountry')||'';}catch(e){return'';}}
function deviceCountry(){
  var langs=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language||''];
  for(var i=0;i<langs.length;i++){
    var m=String(langs[i]||'').match(/[-_]([A-Za-z]{2})\b/);
    if(m)return m[1].toUpperCase();
  }
  return'GB';
}
function countryName(code){
  var n=code;
  if(countries)countries.forEach(function(c){if(c.countryCode===code)n=c.name;});
  return n;
}
function renderCountries(filter){
  if(!countries)return;
  var q=(filter||'').trim().toLowerCase(),shown=0,html='';
  countries.forEach(function(c){
    if(q&&c.name.toLowerCase().indexOf(q)<0&&c.countryCode.toLowerCase()!==q)return;
    if(!q&&shown>=24&&c.countryCode!==current)return;
    shown++;
    html+='<button type="button" data-code="'+esc(c.countryCode)+'"'+(c.countryCode===current?' class="on" aria-pressed="true"':' aria-pressed="false"')+'>'+flag(c.countryCode)+' '+esc(c.name)+'</button>';
  });
  countriesEl.innerHTML=html||'<span style="opacity:.8;font-weight:700">—</span>';
}
function syncTabs(){
  var d=tab==='dest';
  tabDest.classList.toggle('on',d);tabPublic.classList.toggle('on',!d);
  tabDest.setAttribute('aria-selected',d?'true':'false');
  tabPublic.setAttribute('aria-selected',d?'false':'true');
}
function fmtDate(iso){
  var d=new Date(iso+'T12:00:00');
  try{return d.toLocaleDateString(undefined,{weekday:'short',day:'numeric',month:'short',year:'numeric'});}
  catch(e){return iso;}
}
function soonLabel(iso){
  var today=new Date();today.setHours(0,0,0,0);
  var d=new Date(iso+'T00:00:00');
  var days=Math.round((d-today)/86400000),t=dict();
  if(days===0)return t.holToday||'Today';
  if(days===1)return t.holTomorrow||'Tomorrow';
  if(days>1&&days<=60)return (t.holInDays||'in {n} days').replace('{n}',days);
  return'';
}
function loadPublic(code,my){
  var t=dict();
  msg.textContent=t.holLoading||'Loading holidays…';listEl.innerHTML='';
  var now=new Date(),year=now.getFullYear();
  var todayIso=now.getFullYear()+'-'+String(now.getMonth()+1).padStart(2,'0')+'-'+String(now.getDate()).padStart(2,'0');
  function get(y){
    return fetch(API+'/PublicHolidays/'+y+'/'+encodeURIComponent(code))
      .then(function(r){if(!r.ok)throw new Error(r.status);return r.json();});
  }
  Promise.all([get(year),get(year+1).catch(function(){return[];})]).then(function(parts){
    if(my!==seq)return;
    var all=parts[0].concat(parts[1]).filter(function(h){return h&&h.date>=todayIso;})
      .sort(function(a,b){return a.date<b.date?-1:1;});
    var seen={},rows=[];
    all.forEach(function(h){
      var k=h.date+'|'+(h.name||h.localName);
      if(seen[k])return;seen[k]=1;rows.push(h);
    });
    rows=rows.slice(0,30);
    if(!rows.length){msg.textContent=dict().holNone||'No upcoming public holidays found.';return;}
    msg.textContent=flag(code)+' '+countryName(code);
    listEl.innerHTML=rows.map(function(h){
      var local=(h.localName&&h.localName!==h.name)?'<small>'+esc(h.localName)+'</small>':'';
      var soon=soonLabel(h.date);
      return '<div class="holItem"><div class="holDate">'+esc(fmtDate(h.date))+'</div>'
        +'<div class="holName">'+esc(h.name||h.localName)+local+'</div>'
        +(soon?'<div class="holSoon">'+esc(soon)+'</div>':'')+'</div>';
    }).join('');
  }).catch(function(){
    if(my!==seq)return;
    msg.textContent=dict().holFail||'Could not load holidays — check your connection and try again.';
  });
}
/* --- Destinations from Wikivoyage "Cities" + "Other destinations" --- */
function cleanWiki(t){
  return String(t||'')
    .replace(/\{\{[^{}]*\}\}/g,'')
    .replace(/\[\[[^\]|]*\|([^\]]*)\]\]/g,'$1')
    .replace(/\[\[([^\]]*)\]\]/g,'$1')
    .replace(/\x27+/g,'').replace(/&nbsp;/g,' ')
    .replace(/\s+/g,' ').trim();
}
function parsePlaces(wikitext,kind,limit){
  var out=[];
  String(wikitext||'').split('\n').forEach(function(line){
    if(out.length>=limit||!/^\*[^*]/.test(line))return;
    var m=line.match(/name=\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/)||line.match(/\[\[([^\]|]+)(?:\|([^\]]+))?\]\]/);
    if(!m)return;
    var page=m[1].trim(),name=(m[2]||m[1]).trim();
    if(/^(File|Image|Category):/i.test(page))return;
    var rest=line.slice(line.indexOf(']]')+2);
    var tplEnd=rest.indexOf('}}');
    if(tplEnd>=0&&rest.slice(0,tplEnd).indexOf('|')>=0)rest=rest.slice(tplEnd+2);
    rest=rest.replace(/^\s*\([^)]*\)\s*/,'');
    var dm=line.match(/\}\}\s*[—–-]\s*(.+)$/)||rest.match(/[—–-]\s*(.+)$/);
    var desc=dm?cleanWiki(dm[1]):'';
    if(desc.length>180)desc=desc.slice(0,177).replace(/\s+\S*$/,'')+'…';
    out.push({name:name,page:page,desc:desc,kind:kind});
  });
  return out;
}
function wvFetch(params){
  var q=Object.keys(params).map(function(k){return k+'='+encodeURIComponent(params[k]);}).join('&');
  return fetch(WV+'?'+q+'&format=json&origin=*')
    .then(function(r){if(!r.ok)throw new Error(r.status);return r.json();});
}
function loadDest(code,my){
  var t=dict();
  msg.textContent=t.holDestLoading||'Loading destinations…';listEl.innerHTML='';
  function render(places){
    if(my!==seq)return;
    if(!places.length){msg.textContent=dict().holDestNone||'No destinations found for this country yet.';return;}
    var d=dict();
    msg.textContent=flag(code)+' '+countryName(code);
    listEl.innerHTML=places.map(function(pl){
      var kind=pl.kind==='city'?(d.holCity||'City'):(d.holPlace||'Place to visit');
      var url='https://en.wikivoyage.org/wiki/'+encodeURIComponent(pl.page.replace(/ /g,'_'));
      return '<div class="destItem"><span class="destKind">'+esc(kind)+'</span>'
        +'<div class="destName"><a href="'+esc(url)+'" target="_blank" rel="noopener noreferrer">'+esc(pl.name)+' ↗</a></div>'
        +(pl.desc?'<div class="destDesc">'+esc(pl.desc)+'</div>':'')+'</div>';
    }).join('')
      +'<div class="holCredit">'+esc(d.holPlacesFrom||'Places from')
      +' <a href="https://en.wikivoyage.org" target="_blank" rel="noopener noreferrer">Wikivoyage</a></div>';
  }
  if(destCache[code]){render(destCache[code]);return;}
  var title=WV_TITLE[code]||countryName(code);
  function section(wt,name){
    var re=new RegExp('^==+[^=\\n]*'+name+'[^=\\n]*==+\\s*$','mi'),m=re.exec(wt);
    if(!m)return'';
    var rest=wt.slice(m.index+m[0].length);
    var nx=rest.search(/^==[^=].*==\s*$/m);
    return nx>=0?rest.slice(0,nx):rest;
  }
  wvFetch({action:'parse',page:title,prop:'wikitext',redirects:'1'}).then(function(data){
    var wt=data&&data.parse&&data.parse.wikitext&&data.parse.wikitext['*'];
    if(!wt)throw new Error('no-page');
    var places=[],seen={};
    parsePlaces(section(wt,'Cities'),'city',8)
      .concat(parsePlaces(section(wt,'Other destinations'),'place',6))
      .forEach(function(pl){
        var k=pl.name.toLowerCase();if(seen[k])return;seen[k]=1;places.push(pl);
      });
    if(!places.length)throw new Error('no-places');
    destCache[code]=places;
    render(places);
  }).catch(function(){
    if(my!==seq)return;
    msg.textContent=dict().holDestFail||'Could not load destinations — check your connection and try again.';
  });
}
function loadCountry(code){
  current=code;
  try{localStorage.setItem('eagleHolidayCountry',code);}catch(e){}
  renderCountries(search.value);
  var my=++seq;
  if(tab==='public')loadPublic(code,my);else loadDest(code,my);
}
function setTab(next){
  if(tab===next)return;
  tab=next;
  try{localStorage.setItem('eagleHolidayTab',tab);}catch(e){}
  syncTabs();
  if(current)loadCountry(current);
}
function loadCountries(){
  if(countries)return Promise.resolve();
  return fetch(API+'/AvailableCountries')
    .then(function(r){if(!r.ok)throw new Error(r.status);return r.json();})
    .then(function(list){
      countries=(list||[]).filter(function(c){return c&&c.countryCode&&c.name;})
        .sort(function(a,b){return a.name.localeCompare(b.name);});
      var first=savedCountry()||deviceCountry();
      countries.sort(function(a,b){
        if(a.countryCode===first)return-1;
        if(b.countryCode===first)return 1;
        return a.name.localeCompare(b.name);
      });
    });
}
function setOpen(on){
  open=on;
  panel.classList.toggle('open',on);
  panel.setAttribute('aria-hidden',on?'false':'true');
  btn.setAttribute('aria-pressed',on?'true':'false');
  if(on){
    syncTabs();
    var t=dict();
    if(!current)msg.textContent=t.holPick||'Pick a country to see its destinations.';
    loadCountries().then(function(){
      renderCountries(search.value);
      if(!current){
        var pick=savedCountry()||deviceCountry();
        var exists=countries.some(function(c){return c.countryCode===pick;});
        loadCountry(exists?pick:'GB');
      }
    }).catch(function(){
      msg.textContent=dict().holFail||'Could not load holidays — check your connection and try again.';
    });
    try{search.focus({preventScroll:true});}catch(e){}
  }
}
btn.addEventListener('click',function(){setOpen(!open);});
closeBtn.addEventListener('click',function(){setOpen(false);btn.focus();});
tabDest.addEventListener('click',function(){setTab('dest');});
tabPublic.addEventListener('click',function(){setTab('public');});
search.addEventListener('input',function(){renderCountries(search.value);});
countriesEl.addEventListener('click',function(e){
  var b=e.target.closest?e.target.closest('button[data-code]'):null;
  if(b)loadCountry(b.getAttribute('data-code'));
});
document.addEventListener('keydown',function(e){
  if(open&&e.key==='Escape'){e.preventDefault();setOpen(false);btn.focus();}
});
syncTabs();
})();

;

/* 🌍 Auto language: browser language first, manual picker in footer,
   ?lang=sq override. English fallback. Main player only. */
(function(){
"use strict";
var T={
en:{tagline:"FREE TV & RADIO FROM AROUND THE WORLD",support:"☕ Support",liteOff:"⚡ Lite: Off",liteOn:"⚡ Lite: On",select:"Select a channel",selectBelow:"Select a channel below",search:"Search channels…",surprise:"🎲 Surprise me",own:"📂 Use your own playlist",ownHide:"📂 Hide your playlist",ownPh:"Paste your own M3U link…",loadLink:"Load my link",upload:"📂 Upload M3U file",ownNote:"Your own playlist file stays on this device — it is not uploaded anywhere.",countries:"🌍 Countries",categories:"🗂️ Categories",share:"📤 Share this channel",more:"⋯ More",signal:"📶 Signal",signalPick:"Signal — pick a channel",youtube:"▶ YouTube Live",ytSub:"Official broadcaster live streams",ytNote:"Some channels are live only for shows — YouTube shows what is on.",guide:"📺 Guide",news:"📰 News",fit:"🖼️ Fit",fill:"🖼️ Fill",quality:"⚙️ Quality: Auto",audio:"🔊 Audio",sleepOff:"🌙 Sleep Off",cinemaOff:"🌙 Cinema: Off",cinemaOn:"🌙 Cinema: On",holidays:"🏖️ Holidays",holSub:"Destinations & public holidays by country",holSearch:"Search countries…",holPick:"Pick a country to see its destinations.",holLoading:"Loading holidays…",holFail:"Could not load holidays — check your connection and try again.",holNone:"No upcoming public holidays found.",holToday:"Today",holTomorrow:"Tomorrow",holInDays:"in {n} days",holDest:"🏖️ Destinations",holPublic:"📅 Public holidays",holDestLoading:"Loading destinations…",holDestFail:"Could not load destinations — check your connection and try again.",holDestNone:"No destinations found for this country yet.",holCity:"City",holPlace:"Place to visit",holPlacesFrom:"Places from",pip:"Picture in picture",cast:"📺 Cast",copyInfo:"📋 Copy stream info",install:"Install",fav:"⭐ My favourites",recent:"🕐 Recently watched",noFav:"No saved channels yet — star any channel to keep it here.",nothing:"Nothing here yet.",guideTitle:"📺 TV Guide",guideSub:"Now & Next · UK time",close:"✕ Close",loadingGuide:"Loading guide…",worldNews:"World News",loadingNews:"Loading headlines…",footer:"Eagle TV is a player for free public streams. Channels stream from the broadcasters. Playlist updates daily. ",supportFooter:"🎄 Support Eagle TV ☕",zapStable:"✓ Zap: Stable",zapAll:"Zap: All",resetMarks:"↺ Reset channel marks",hideFailedOn:"🙈 Hide failed: On",hideFailedOff:"Hide failed: Off",theme:"🎨 Theme ",language:"🌍 Language ",auto:"Auto",tuning:"🦅 Tuning in…",liveRadio:"LIVE RADIO",radio:"Radio",nowPlaying:"Now playing",tapHeadline:"Tap headline to read ↗",music:"Music",musicOn:"Music on",listen:"Listen",listenStop:"Stop listening",listenAria:"Listen to the news bulletin",stopListenAria:"Stop listening to the news",sourceWord:"Source",channels:"channels",saved:"saved",recentWord:"recent",shortcuts:"⌨️ Shortcuts: Arrow keys move · Enter play · Channel ↑/↓ zap · 0–9 channel number · B last channel · F favourite · S search · Space play/pause · M mute · D Cinema · G TV guide · T News · Esc back"},
sq:{tagline:"TV & RADIO FALAS NGA E GJITHË BOTA",support:"☕ Mbështet",liteOff:"⚡ Lite: Fikur",liteOn:"⚡ Lite: Ndezur",select:"Zgjidh një kanal",selectBelow:"Zgjidh një kanal më poshtë",search:"Kërko kanale…",surprise:"🎲 Më befaso",own:"📂 Përdor listën tënde",ownHide:"📂 Fshih listën tënde",ownPh:"Ngjit lidhjen tënde M3U…",loadLink:"Ngarko lidhjen time",upload:"📂 Ngarko skedar M3U",ownNote:"Skedari yt qëndron në këtë pajisje — nuk ngarkohet askund.",countries:"🌍 Shtetet",categories:"🗂️ Kategoritë",share:"📤 Ndaj këtë kanal",more:"⋯ Më shumë",signal:"📶 Sinjali",signalPick:"Sinjali — zgjidh një kanal",youtube:"▶ YouTube Live",ytSub:"Transmetime zyrtare live nga transmetuesit",ytNote:"Disa kanale janë live vetëm për emisione — YouTube tregon çfarë po transmetohet.",guide:"📺 Guida",news:"📰 Lajme",fit:"🖼️ Përshtat",fill:"🖼️ Mbush",quality:"⚙️ Cilësia: Auto",audio:"🔊 Audio",sleepOff:"🌙 Gjumi: Fikur",cinemaOff:"🌙 Kinema: Fikur",cinemaOn:"🌙 Kinema: Ndezur",holidays:"🏖️ Festat",holSub:"Destinacionet & festat zyrtare sipas shtetit",holSearch:"Kërko shtete…",holPick:"Zgjidh një shtet për të parë destinacionet.",holLoading:"Duke ngarkuar festat…",holFail:"Festet nuk u ngarkuan — kontrollo lidhjen dhe provo përsëri.",holNone:"Nuk u gjet asnjë festë e ardhshme.",holToday:"Sot",holTomorrow:"Nesër",holInDays:"pas {n} ditësh",holDest:"🏖️ Destinacionet",holPublic:"📅 Festat zyrtare",holDestLoading:"Duke ngarkuar destinacionet…",holDestFail:"Destinacionet nuk u ngarkuan — kontrollo lidhjen dhe provo përsëri.",holDestNone:"Ende pa destinacione për këtë shtet.",holCity:"Qytet",holPlace:"Vend për vizitë",holPlacesFrom:"Vende nga",pip:"Foto në foto",cast:"📺 Transmeto në TV",copyInfo:"📋 Kopjo info",install:"Instalo",fav:"⭐ Të preferuarat e mia",recent:"🕐 Të shikuara së fundi",noFav:"Ende pa kanale të ruajtura — yll çdo kanal për ta mbajtur këtu.",nothing:"Ende asgjë këtu.",guideTitle:"📺 Guida TV",guideSub:"Tani & Më pas · ora UK",close:"✕ Mbyll",loadingGuide:"Duke ngarkuar guidën…",worldNews:"Lajme nga Bota",loadingNews:"Duke ngarkuar titujt…",footer:"Eagle TV është luajtës për transmetime publike falas. Kanalet transmetohen nga vetë transmetuesit. Lista përditësohet çdo ditë. ",supportFooter:"🎄 Mbështet Eagle TV ☕",zapStable:"✓ Zap: Stabil",zapAll:"Zap: Të gjithë",resetMarks:"↺ Rivendos shenjat",hideFailedOn:"🙈 Fshih të dështuara: Ndezur",hideFailedOff:"Fshih të dështuara: Fikur",theme:"🎨 Tema ",language:"🌍 Gjuha ",auto:"Auto",tuning:"🦅 Duke u lidhur…",liveRadio:"RADIO LIVE",radio:"Radio",nowPlaying:"Duke luajtur tani",tapHeadline:"Prek titullin për të lexuar ↗",music:"Muzikë",musicOn:"Muzika ndezur",listen:"Dëgjo",listenStop:"Ndalo dëgjimin",listenAria:"Dëgjo buletinin e lajmeve",stopListenAria:"Ndalo dëgjimin e lajmeve",sourceWord:"Burimi",channels:"kanale",saved:"të ruajtura",recentWord:"të fundit",shortcuts:"⌨️ Shkurtore: Shigjetat lëvizin · Enter luaj · Kanali ↑/↓ zap · 0–9 numri i kanalit · B kanali i fundit · F i preferuar · S kërko · Space luaj/pauzë · M hesht · D Kinema · G Guida TV · T Lajme · Esc mbrapa"},
it:{tagline:"TV & RADIO GRATIS DA TUTTO IL MONDO",support:"☕ Sostieni",liteOff:"⚡ Lite: Off",liteOn:"⚡ Lite: On",select:"Seleziona un canale",selectBelow:"Seleziona un canale sotto",search:"Cerca canali…",surprise:"🎲 Sorprendimi",own:"📂 Usa la tua playlist",ownHide:"📂 Nascondi playlist",ownPh:"Incolla il tuo link M3U…",loadLink:"Carica il mio link",upload:"📂 Carica file M3U",ownNote:"Il tuo file resta su questo dispositivo — non viene caricato da nessuna parte.",countries:"🌍 Paesi",categories:"🗂️ Categorie",share:"📤 Condividi canale",more:"⋯ Altro",signal:"📶 Segnale",signalPick:"Segnale — scegli un canale",youtube:"▶ YouTube Live",ytSub:"Dirette ufficiali delle emittenti",ytNote:"Alcuni canali sono in diretta solo per i programmi — YouTube mostra cosa c'è.",guide:"📺 Guida",news:"📰 Notizie",fit:"🖼️ Adatta",fill:"🖼️ Riempi",quality:"⚙️ Qualità: Auto",audio:"🔊 Audio",sleepOff:"🌙 Sleep Off",cinemaOff:"🌙 Cinema: Off",cinemaOn:"🌙 Cinema: On",holidays:"🏖️ Festività",holSub:"Destinazioni & festività per Paese",holSearch:"Cerca Paesi…",holPick:"Scegli un Paese per vedere le destinazioni.",holLoading:"Caricamento festività…",holFail:"Festività non caricate — controlla la connessione e riprova.",holNone:"Nessuna festività in arrivo.",holToday:"Oggi",holTomorrow:"Domani",holInDays:"tra {n} giorni",holDest:"🏖️ Destinazioni",holPublic:"📅 Festività",holDestLoading:"Caricamento destinazioni…",holDestFail:"Destinazioni non caricate — controlla la connessione e riprova.",holDestNone:"Nessuna destinazione trovata per questo Paese.",holCity:"Città",holPlace:"Luogo da visitare",holPlacesFrom:"Luoghi da",pip:"Picture in picture",cast:"📺 Trasmetti",copyInfo:"📋 Copia info",install:"Installa",fav:"⭐ I miei preferiti",recent:"🕐 Visti di recente",noFav:"Nessun canale salvato — metti la stella a un canale per tenerlo qui.",nothing:"Ancora niente qui.",guideTitle:"📺 Guida TV",guideSub:"Ora & Dopo · ora UK",close:"✕ Chiudi",loadingGuide:"Caricamento guida…",worldNews:"Notizie dal Mondo",loadingNews:"Caricamento titoli…",footer:"Eagle TV è un lettore per streaming pubblici gratuiti. I canali arrivano dalle emittenti. Playlist aggiornata ogni giorno. ",supportFooter:"🎄 Sostieni Eagle TV ☕",zapStable:"✓ Zap: Stabile",zapAll:"Zap: Tutti",resetMarks:"↺ Azzera segni",hideFailedOn:"🙈 Nascondi falliti: On",hideFailedOff:"Nascondi falliti: Off",theme:"🎨 Tema ",language:"🌍 Lingua ",auto:"Auto",tuning:"🦅 Sintonizzazione…",liveRadio:"RADIO LIVE",radio:"Radio",nowPlaying:"In riproduzione",tapHeadline:"Tocca il titolo per leggere ↗",music:"Musica",musicOn:"Musica on",listen:"Ascolta",listenStop:"Ferma ascolto",listenAria:"Ascolta il notiziario",stopListenAria:"Ferma l'ascolto delle notizie",sourceWord:"Fonte",channels:"canali",saved:"salvati",recentWord:"recenti",shortcuts:"⌨️ Scorciatoie: Frecce · Invio play · Canale ↑/↓ zap · 0–9 numero canale · B ultimo canale · F preferito · S cerca · Spazio play/pausa · M muto · D Cinema · G Guida TV · T Notizie · Esc indietro"},
de:{tagline:"KOSTENLOSES TV & RADIO AUS ALLER WELT",support:"☕ Unterstützen",liteOff:"⚡ Lite: Aus",liteOn:"⚡ Lite: An",select:"Kanal auswählen",selectBelow:"Kanal unten auswählen",search:"Kanäle suchen…",surprise:"🎲 Überrasch mich",own:"📂 Eigene Playlist nutzen",ownHide:"📂 Playlist ausblenden",ownPh:"Eigenen M3U-Link einfügen…",loadLink:"Meinen Link laden",upload:"📂 M3U-Datei hochladen",ownNote:"Deine Playlist-Datei bleibt auf diesem Gerät — sie wird nirgends hochgeladen.",countries:"🌍 Länder",categories:"🗂️ Kategorien",share:"📤 Kanal teilen",more:"⋯ Mehr",signal:"📶 Signal",signalPick:"Signal — Kanal auswählen",youtube:"▶ YouTube Live",ytSub:"Offizielle Live-Streams der Sender",ytNote:"Manche Sender sind nur für Sendungen live — YouTube zeigt, was läuft.",guide:"📺 Guide",news:"📰 Nachrichten",fit:"🖼️ Einpassen",fill:"🖼️ Füllen",quality:"⚙️ Qualität: Auto",audio:"🔊 Audio",sleepOff:"🌙 Sleep Aus",cinemaOff:"🌙 Kino: Aus",cinemaOn:"🌙 Kino: An",holidays:"🏖️ Feiertage",holSub:"Reiseziele & Feiertage nach Land",holSearch:"Länder suchen…",holPick:"Wähle ein Land, um seine Reiseziele zu sehen.",holLoading:"Feiertage werden geladen…",holFail:"Feiertage konnten nicht geladen werden — Verbindung prüfen und erneut versuchen.",holNone:"Keine kommenden Feiertage gefunden.",holToday:"Heute",holTomorrow:"Morgen",holInDays:"in {n} Tagen",holDest:"🏖️ Reiseziele",holPublic:"📅 Feiertage",holDestLoading:"Reiseziele werden geladen…",holDestFail:"Reiseziele konnten nicht geladen werden — Verbindung prüfen und erneut versuchen.",holDestNone:"Keine Reiseziele für dieses Land gefunden.",holCity:"Stadt",holPlace:"Sehenswürdigkeit",holPlacesFrom:"Orte von",pip:"Bild im Bild",cast:"📺 Übertragen",copyInfo:"📋 Info kopieren",install:"Installieren",fav:"⭐ Meine Favoriten",recent:"🕐 Zuletzt gesehen",noFav:"Noch keine gespeicherten Kanäle — Stern setzen, um ihn hier zu behalten.",nothing:"Noch nichts hier.",guideTitle:"📺 TV-Guide",guideSub:"Jetzt & Danach · UK-Zeit",close:"✕ Schließen",loadingGuide:"Guide wird geladen…",worldNews:"Weltnachrichten",loadingNews:"Schlagzeilen werden geladen…",footer:"Eagle TV ist ein Player für kostenlose öffentliche Streams. Kanäle kommen von den Sendern. Playlist täglich aktualisiert. ",supportFooter:"🎄 Eagle TV unterstützen ☕",zapStable:"✓ Zap: Stabil",zapAll:"Zap: Alle",resetMarks:"↺ Markierungen zurücksetzen",hideFailedOn:"🙈 Fehlgeschlagene ausblenden: An",hideFailedOff:"Fehlgeschlagene ausblenden: Aus",theme:"🎨 Thema ",language:"🌍 Sprache ",auto:"Auto",tuning:"🦅 Einstellen…",liveRadio:"LIVE-RADIO",radio:"Radio",nowPlaying:"Läuft jetzt",tapHeadline:"Schlagzeile tippen zum Lesen ↗",music:"Musik",musicOn:"Musik an",listen:"Anhören",listenStop:"Anhören stoppen",listenAria:"Nachrichten anhören",stopListenAria:"Nachrichten-Anhören stoppen",sourceWord:"Quelle",channels:"Kanäle",saved:"gespeichert",recentWord:"zuletzt",shortcuts:"⌨️ Shortcuts: Pfeile · Enter Play · Kanal ↑/↓ Zap · 0–9 Kanalnummer · B letzter Kanal · F Favorit · S Suche · Leertaste Play/Pause · M Stumm · D Kino · G TV-Guide · T Nachrichten · Esc zurück"},
fr:{tagline:"TV & RADIO GRATUITES DU MONDE ENTIER",support:"☕ Soutenir",liteOff:"⚡ Lite : Off",liteOn:"⚡ Lite : On",select:"Choisir une chaîne",selectBelow:"Choisir une chaîne ci-dessous",search:"Rechercher des chaînes…",surprise:"🎲 Surprends-moi",own:"📂 Utiliser ma playlist",ownHide:"📂 Masquer ma playlist",ownPh:"Coller votre lien M3U…",loadLink:"Charger mon lien",upload:"📂 Envoyer un fichier M3U",ownNote:"Votre fichier reste sur cet appareil — il n'est envoyé nulle part.",countries:"🌍 Pays",categories:"🗂️ Catégories",share:"📤 Partager la chaîne",more:"⋯ Plus",signal:"📶 Signal",signalPick:"Signal — choisir une chaîne",youtube:"▶ YouTube Live",ytSub:"Directs officiels des diffuseurs",ytNote:"Certaines chaînes ne sont en direct que pour des émissions — YouTube montre ce qui passe.",guide:"📺 Guide",news:"📰 Actualités",fit:"🖼️ Ajuster",fill:"🖼️ Remplir",quality:"⚙️ Qualité : Auto",audio:"🔊 Audio",sleepOff:"🌙 Veille Off",cinemaOff:"🌙 Cinéma : Off",cinemaOn:"🌙 Cinéma : On",holidays:"🏖️ Jours fériés",holSub:"Destinations & jours fériés par pays",holSearch:"Rechercher des pays…",holPick:"Choisissez un pays pour voir ses destinations.",holLoading:"Chargement des jours fériés…",holFail:"Impossible de charger — vérifiez votre connexion et réessayez.",holNone:"Aucun jour férié à venir.",holToday:"Aujourd'hui",holTomorrow:"Demain",holInDays:"dans {n} jours",holDest:"🏖️ Destinations",holPublic:"📅 Jours fériés",holDestLoading:"Chargement des destinations…",holDestFail:"Impossible de charger les destinations — vérifiez votre connexion et réessayez.",holDestNone:"Aucune destination trouvée pour ce pays.",holCity:"Ville",holPlace:"Lieu à visiter",holPlacesFrom:"Lieux de",pip:"Image dans l'image",cast:"📺 Diffuser",copyInfo:"📋 Copier les infos",install:"Installer",fav:"⭐ Mes favoris",recent:"🕐 Récemment regardé",noFav:"Aucune chaîne enregistrée — mettez une étoile pour la garder ici.",nothing:"Rien ici pour l'instant.",guideTitle:"📺 Guide TV",guideSub:"Maintenant & Ensuite · heure UK",close:"✕ Fermer",loadingGuide:"Chargement du guide…",worldNews:"Actualités du Monde",loadingNews:"Chargement des titres…",footer:"Eagle TV est un lecteur de flux publics gratuits. Les chaînes viennent des diffuseurs. Playlist mise à jour chaque jour. ",supportFooter:"🎄 Soutenir Eagle TV ☕",zapStable:"✓ Zap : Stable",zapAll:"Zap : Tout",resetMarks:"↺ Réinitialiser les marques",hideFailedOn:"🙈 Masquer les échecs : On",hideFailedOff:"Masquer les échecs : Off",theme:"🎨 Thème ",language:"🌍 Langue ",auto:"Auto",tuning:"🦅 Réglage…",liveRadio:"RADIO EN DIRECT",radio:"Radio",nowPlaying:"En cours",tapHeadline:"Toucher le titre pour lire ↗",music:"Musique",musicOn:"Musique on",listen:"Écouter",listenStop:"Arrêter l'écoute",listenAria:"Écouter le bulletin d'actualités",stopListenAria:"Arrêter l'écoute des actualités",sourceWord:"Source",channels:"chaînes",saved:"enregistrées",recentWord:"récentes",shortcuts:"⌨️ Raccourcis : Flèches · Entrée lecture · Chaîne ↑/↓ zap · 0–9 numéro · B dernière chaîne · F favori · S recherche · Espace lecture/pause · M muet · D Cinéma · G Guide TV · T Actualités · Échap retour"},
es:{tagline:"TV Y RADIO GRATIS DE TODO EL MUNDO",support:"☕ Apoyar",liteOff:"⚡ Lite: Off",liteOn:"⚡ Lite: On",select:"Selecciona un canal",selectBelow:"Selecciona un canal abajo",search:"Buscar canales…",surprise:"🎲 Sorpréndeme",own:"📂 Usa tu lista",ownHide:"📂 Ocultar tu lista",ownPh:"Pega tu enlace M3U…",loadLink:"Cargar mi enlace",upload:"📂 Subir archivo M3U",ownNote:"Tu archivo se queda en este dispositivo — no se sube a ningún sitio.",countries:"🌍 Países",categories:"🗂️ Categorías",share:"📤 Compartir canal",more:"⋯ Más",signal:"📶 Señal",signalPick:"Señal — elige un canal",youtube:"▶ YouTube Live",ytSub:"Directos oficiales de las emisoras",ytNote:"Algunos canales solo emiten en directo para programas — YouTube muestra lo que hay.",guide:"📺 Guía",news:"📰 Noticias",fit:"🖼️ Ajustar",fill:"🖼️ Rellenar",quality:"⚙️ Calidad: Auto",audio:"🔊 Audio",sleepOff:"🌙 Sleep Off",cinemaOff:"🌙 Cine: Off",cinemaOn:"🌙 Cine: On",holidays:"🏖️ Festivos",holSub:"Destinos y festivos por país",holSearch:"Buscar países…",holPick:"Elige un país para ver sus destinos.",holLoading:"Cargando festivos…",holFail:"No se pudieron cargar — revisa tu conexión e inténtalo de nuevo.",holNone:"Sin festivos próximos.",holToday:"Hoy",holTomorrow:"Mañana",holInDays:"en {n} días",holDest:"🏖️ Destinos",holPublic:"📅 Festivos",holDestLoading:"Cargando destinos…",holDestFail:"No se pudieron cargar los destinos — revisa tu conexión e inténtalo de nuevo.",holDestNone:"Sin destinos para este país todavía.",holCity:"Ciudad",holPlace:"Lugar para visitar",holPlacesFrom:"Lugares de",pip:"Imagen en imagen",cast:"📺 Enviar a TV",copyInfo:"📋 Copiar info",install:"Instalar",fav:"⭐ Mis favoritos",recent:"🕐 Vistos recientemente",noFav:"Aún no hay canales guardados — marca uno con estrella para guardarlo aquí.",nothing:"Aún nada aquí.",guideTitle:"📺 Guía TV",guideSub:"Ahora y Después · hora UK",close:"✕ Cerrar",loadingGuide:"Cargando guía…",worldNews:"Noticias del Mundo",loadingNews:"Cargando titulares…",footer:"Eagle TV es un reproductor de streams públicos gratuitos. Los canales vienen de las emisoras. Lista actualizada a diario. ",supportFooter:"🎄 Apoyar Eagle TV ☕",zapStable:"✓ Zap: Estable",zapAll:"Zap: Todos",resetMarks:"↺ Restablecer marcas",hideFailedOn:"🙈 Ocultar fallidos: On",hideFailedOff:"Ocultar fallidos: Off",theme:"🎨 Tema ",language:"🌍 Idioma ",auto:"Auto",tuning:"🦅 Sintonizando…",liveRadio:"RADIO EN VIVO",radio:"Radio",nowPlaying:"Reproduciendo ahora",tapHeadline:"Toca el titular para leer ↗",music:"Música",musicOn:"Música on",listen:"Escuchar",listenStop:"Dejar de escuchar",listenAria:"Escuchar el boletín de noticias",stopListenAria:"Dejar de escuchar las noticias",sourceWord:"Fuente",channels:"canales",saved:"guardados",recentWord:"recientes",shortcuts:"⌨️ Atajos: Flechas · Enter reproducir · Canal ↑/↓ zap · 0–9 número · B último canal · F favorito · S buscar · Espacio reproducir/pausa · M silencio · D Cine · G Guía TV · T Noticias · Esc atrás"},
tr:{tagline:"DÜNYANIN HER YERİNDEN ÜCRETSİZ TV & RADYO",support:"☕ Destekle",liteOff:"⚡ Lite: Kapalı",liteOn:"⚡ Lite: Açık",select:"Bir kanal seç",selectBelow:"Aşağıdan bir kanal seç",search:"Kanal ara…",surprise:"🎲 Beni şaşırt",own:"📂 Kendi listeni kullan",ownHide:"📂 Listeni gizle",ownPh:"M3U bağlantını yapıştır…",loadLink:"Bağlantımı yükle",upload:"📂 M3U dosyası yükle",ownNote:"Dosyan bu cihazda kalır — hiçbir yere yüklenmez.",countries:"🌍 Ülkeler",categories:"🗂️ Kategoriler",share:"📤 Kanalı paylaş",more:"⋯ Daha fazla",signal:"📶 Sinyal",signalPick:"Sinyal — bir kanal seç",youtube:"▶ YouTube Live",ytSub:"Yayıncıların resmi canlı yayınları",ytNote:"Bazı kanallar yalnızca programlar için canlı — YouTube ne olduğunu gösterir.",guide:"📺 Rehber",news:"📰 Haberler",fit:"🖼️ Sığdır",fill:"🖼️ Doldur",quality:"⚙️ Kalite: Otomatik",audio:"🔊 Ses",sleepOff:"🌙 Uyku Kapalı",cinemaOff:"🌙 Sinema: Kapalı",cinemaOn:"🌙 Sinema: Açık",holidays:"🏖️ Tatiller",holSub:"Ülkeye göre destinasyonlar & resmi tatiller",holSearch:"Ülke ara…",holPick:"Destinasyonları görmek için bir ülke seç.",holLoading:"Tatiller yükleniyor…",holFail:"Tatiller yüklenemedi — bağlantını kontrol edip tekrar dene.",holNone:"Yaklaşan resmi tatil bulunamadı.",holToday:"Bugün",holTomorrow:"Yarın",holInDays:"{n} gün sonra",holDest:"🏖️ Destinasyonlar",holPublic:"📅 Resmi tatiller",holDestLoading:"Destinasyonlar yükleniyor…",holDestFail:"Destinasyonlar yüklenemedi — bağlantını kontrol edip tekrar dene.",holDestNone:"Bu ülke için henüz destinasyon bulunamadı.",holCity:"Şehir",holPlace:"Gezilecek yer",holPlacesFrom:"Yerler:",pip:"Resim içinde resim",cast:"📺 TV'ye gönder",copyInfo:"📋 Bilgiyi kopyala",install:"Yükle",fav:"⭐ Favorilerim",recent:"🕐 Son izlenenler",noFav:"Henüz kayıtlı kanal yok — burada tutmak için yıldızla.",nothing:"Henüz burada bir şey yok.",guideTitle:"📺 TV Rehberi",guideSub:"Şimdi & Sonra · UK saati",close:"✕ Kapat",loadingGuide:"Rehber yükleniyor…",worldNews:"Dünya Haberleri",loadingNews:"Manşetler yükleniyor…",footer:"Eagle TV ücretsiz kamu yayınları için bir oynatıcıdır. Kanallar yayıncılardan gelir. Liste her gün güncellenir. ",supportFooter:"🎄 Eagle TV'yi destekle ☕",zapStable:"✓ Zap: Kararlı",zapAll:"Zap: Tümü",resetMarks:"↺ İşaretleri sıfırla",hideFailedOn:"🙈 Başarısızları gizle: Açık",hideFailedOff:"Başarısızları gizle: Kapalı",theme:"🎨 Tema ",language:"🌍 Dil ",auto:"Otomatik",tuning:"🦅 Ayarlanıyor…",liveRadio:"CANLI RADYO",radio:"Radyo",nowPlaying:"Şimdi çalıyor",tapHeadline:"Okumak için manşete dokun ↗",music:"Müzik",musicOn:"Müzik açık",listen:"Dinle",listenStop:"Dinlemeyi durdur",listenAria:"Haber bültenini dinle",stopListenAria:"Haberleri dinlemeyi durdur",sourceWord:"Kaynak",channels:"kanal",saved:"kayıtlı",recentWord:"son",shortcuts:"⌨️ Kısayollar: Ok tuşları · Enter oynat · Kanal ↑/↓ zap · 0–9 kanal numarası · B son kanal · F favori · S ara · Boşluk oynat/duraklat · M sessiz · D Sinema · G TV Rehberi · T Haberler · Esc geri"}
};
var LANGS=["en","sq","it","de","fr","es","tr"];
function norm(x){x=String(x||"").toLowerCase().split("-")[0];return LANGS.indexOf(x)>=0?x:null;}
function detect(){
 try{var q=new URLSearchParams(location.search).get("lang");if(norm(q))return{lang:norm(q),choice:norm(q)};}catch(e){}
 try{var saved=localStorage.getItem("eagleTvLang");if(saved&&saved!=="auto"&&norm(saved))return{lang:norm(saved),choice:norm(saved)};if(saved==="auto")return{lang:autoLang(),choice:"auto"};}catch(e){}
 return{lang:autoLang(),choice:"auto"};
}
function autoLang(){
 var list=(navigator.languages&&navigator.languages.length)?navigator.languages:[navigator.language];
 for(var i=0;i<list.length;i++){var n=norm(list[i]);if(n)return n;}
 return "en";
}
var state=detect(),lang=state.lang,d=T[lang]||T.en;
window.__eagleLang=lang;
function setText(el,txt){if(el&&txt&&el.textContent!==txt)el.textContent=txt;}
function byId(id){return document.getElementById(id);}
function applyStatic(){
 document.documentElement.lang=lang;
 var sub=document.querySelector(".brand .sub");setText(sub,d.tagline);
 var sup=document.querySelector('header a[href*="buymeacoffee"]');setText(sup,d.support);
 var lite=byId("liteBtn");if(lite)setText(lite,lite.getAttribute("aria-pressed")==="true"?d.liteOn:d.liteOff);
 setText(byId("pppSub"),d.select);
 var now=byId("now");if(now&&/^(Select a channel|Zgjidh|Seleziona|Kanal auswählen|Choisir|Selecciona|Bir kanal)/.test(now.textContent.trim()))setText(now,d.select);
 setText(byId("tuneText"),d.tuning);
 var q=byId("q");if(q)q.placeholder=d.search;
 setText(byId("surprise"),d.surprise);
 var ownT=byId("ownToggle");if(ownT)setText(ownT,ownT.getAttribute("aria-expanded")==="true"?d.ownHide:d.own);
 var own=byId("own");if(own)own.placeholder=d.ownPh;
 setText(byId("loadOwn"),d.loadLink);setText(byId("ownFileLabel"),d.upload);setText(byId("ownStatus"),d.ownNote);
 setText(byId("browseCountries"),d.countries);setText(byId("browseCategories"),d.categories);
 var navCopy={
  en:{watch:"Watch",browse:"Browse channels",about:"About",home:"Home",menu:"Open site menu",close:"Close site menu"},
  sq:{watch:"Shiko",browse:"Shfleto kanalet",about:"Rreth nesh",home:"Kreu",menu:"Hap menunë",close:"Mbyll menunë"},
  it:{watch:"Guarda",browse:"Sfoglia i canali",about:"Chi siamo",home:"Inizio",menu:"Apri il menu",close:"Chiudi il menu"},
  de:{watch:"Ansehen",browse:"Kanäle entdecken",about:"Über uns",home:"Start",menu:"Menü öffnen",close:"Menü schließen"},
  fr:{watch:"Regarder",browse:"Parcourir les chaînes",about:"À propos",home:"Accueil",menu:"Ouvrir le menu",close:"Fermer le menu"},
  es:{watch:"Ver",browse:"Explorar canales",about:"Acerca de",home:"Inicio",menu:"Abrir menú",close:"Cerrar menú"},
  tr:{watch:"İzle",browse:"Kanallara göz at",about:"Hakkında",home:"Ana sayfa",menu:"Menüyü aç",close:"Menüyü kapat"}
 }[lang]||{watch:"Watch",browse:"Browse channels",about:"About",home:"Home",menu:"Open site menu",close:"Close site menu"};
 setText(byId("navWatch"),navCopy.watch);setText(byId("navBrowse"),navCopy.browse);setText(byId("navAbout"),navCopy.about);
 setText(byId("returnHomeLabel"),navCopy.home);
 var returnHomeBtn=byId("returnHomeBtn");if(returnHomeBtn)returnHomeBtn.setAttribute("aria-label",navCopy.home);
 setText(byId("navGuideBtn"),d.guide);setText(byId("navNewsBtn"),d.news);
 setText(byId("mobileNews"),d.news);
 var menuBtn=byId("siteMenuBtn");if(menuBtn){menuBtn.dataset.menuOpenLabel=navCopy.menu;menuBtn.dataset.menuCloseLabel=navCopy.close;menuBtn.setAttribute("aria-label",menuBtn.getAttribute("aria-expanded")==="true"?navCopy.close:navCopy.menu);}
 setText(byId("shareBtn"),d.share);setText(byId("moreBtn"),d.more);
 setText(byId("guideBtn"),d.guide);setText(byId("newsBtn"),d.news);
 Array.prototype.forEach.call(document.querySelectorAll(".eagleListenBtn"),function(b){
   var on=b.getAttribute("aria-pressed")==="true";
   setText(b,on?d.listenStop:d.listen);
   b.setAttribute("aria-label",on?d.stopListenAria:d.listenAria);});
 window.__eagleI18n=d;
 var filterCopy={
  en:{labels:{all:"All",tv:"TV",radio:"Radio",favorites:"⭐ Favourites"},group:"Filter channels",loaded:"Loaded {channels} channels from {countries} countries",loadedSingle:"Loaded {channels} channel from {countries} country",favorites:"{count} saved favourites",favoriteSingle:"{count} saved favourite"},
  sq:{labels:{all:"Të gjitha",tv:"TV",radio:"Radio",favorites:"⭐ Të preferuarat"},group:"Filtro kanalet",loaded:"U ngarkuan {channels} kanale nga {countries} shtete",loadedSingle:"U ngarkua {channels} kanal nga {countries} shtet",favorites:"{count} kanale të preferuara",favoriteSingle:"{count} kanal i preferuar"},
  it:{labels:{all:"Tutti",tv:"TV",radio:"Radio",favorites:"⭐ Preferiti"},group:"Filtra canali",loaded:"Caricati {channels} canali da {countries} paesi",loadedSingle:"Caricato {channels} canale da {countries} paese",favorites:"{count} preferiti salvati",favoriteSingle:"{count} preferito salvato"},
  de:{labels:{all:"Alle",tv:"TV",radio:"Radio",favorites:"⭐ Favoriten"},group:"Kanäle filtern",loaded:"{channels} Kanäle aus {countries} Ländern geladen",loadedSingle:"{channels} Kanal aus {countries} Land geladen",favorites:"{count} gespeicherte Favoriten",favoriteSingle:"{count} gespeicherter Favorit"},
  fr:{labels:{all:"Tout",tv:"TV",radio:"Radio",favorites:"⭐ Favoris"},group:"Filtrer les chaînes",loaded:"{channels} chaînes chargées depuis {countries} pays",loadedSingle:"{channels} chaîne chargée depuis {countries} pays",favorites:"{count} favoris enregistrés",favoriteSingle:"{count} favori enregistré"},
  es:{labels:{all:"Todo",tv:"TV",radio:"Radio",favorites:"⭐ Favoritos"},group:"Filtrar canales",loaded:"Se cargaron {channels} canales de {countries} países",loadedSingle:"Se cargó {channels} canal de {countries} país",favorites:"{count} favoritos guardados",favoriteSingle:"{count} favorito guardado"},
  tr:{labels:{all:"Tümü",tv:"TV",radio:"Radyo",favorites:"⭐ Favoriler"},group:"Kanalları filtrele",loaded:"{countries} ülkeden {channels} kanal yüklendi",loadedSingle:"{countries} ülkeden {channels} kanal yüklendi",favorites:"{count} kayıtlı favori",favoriteSingle:"{count} kayıtlı favori"}
 }[lang]||{labels:{all:"All",tv:"TV",radio:"Radio",favorites:"⭐ Favourites"},group:"Filter channels",loaded:"Loaded {channels} channels from {countries} countries",loadedSingle:"Loaded {channels} channel from {countries} country",favorites:"{count} saved favourites",favoriteSingle:"{count} saved favourite"};
 window.__eagleChannelFilterCopy=filterCopy;
 var filterGroup=byId("channelFilters");if(filterGroup)filterGroup.setAttribute("aria-label",filterCopy.group);
 if(typeof window.channelFilterSync==="function")window.channelFilterSync();
 if(typeof window.channelSummarySync==="function")window.channelSummarySync();
 var asp=byId("aspectBtn");if(asp&&/Fit|Fill|Përshtat|Mbush|Adatta|Riempi|Einpassen|Füllen|Ajuster|Remplir|Ajustar|Rellenar|Sığdır|Doldur/.test(asp.textContent))setText(asp,asp.getAttribute("aria-pressed")==="true"?d.fill:d.fit);
 var qs=byId("qualitySel");if(qs&&qs.options[0])qs.options[0].textContent=d.quality;
 var as=byId("audioSel");if(as&&as.options[0]&&/Audio|Ses/.test(as.options[0].textContent))as.options[0].textContent=d.audio;
 var sl=byId("tvSleepBtn");if(sl&&/Off|Fikur|Aus|Kapalı/.test(sl.textContent))setText(sl,d.sleepOff);
 var cin=byId("cinemaBtn");if(cin)setText(cin,cin.getAttribute("aria-pressed")==="true"?d.cinemaOn:d.cinemaOff);
 setText(byId("youtubeBtn"),d.youtube);setText(byId("ytTitle"),d.youtube);setText(byId("ytSub"),d.ytSub);setText(byId("ytNote"),d.ytNote);setText(byId("ytClose"),d.close);setText(byId("holidaysBtn"),d.holidays);setText(byId("holTitle"),d.holidays);setText(byId("holSub"),d.holSub);setText(byId("holClose"),d.close);setText(byId("holTabDest"),d.holDest);setText(byId("holTabPublic"),d.holPublic);var hs=byId("holSearch");if(hs)hs.placeholder=d.holSearch;setText(byId("pipBtn"),d.pip);setText(byId("castBtn"),d.cast);
 setText(byId("diagBtn"),d.copyInfo);setText(byId("installBtn"),d.install);
 setText(byId("guideTitle"),d.guideTitle);setText(byId("guideSub"),d.guideSub);
 setText(byId("guideClose"),d.close);setText(byId("newsClose"),d.close);
 var gm=byId("guideMsg");if(gm&&/Loading guide|Duke ngarkuar|Caricamento|wird geladen|Chargement|Cargando|yükleniyor/.test(gm.textContent))setText(gm,d.loadingGuide);
 setText(byId("newsTitle"),d.worldNews);
 var nm=byId("newsMsg");if(nm&&/Loading headlines|Duke ngarkuar|Caricamento|werden geladen|Chargement|Cargando|yükleniyor/.test(nm.textContent))setText(nm,d.loadingNews);
 setText(byId("rfName"),byId("rfName")&&byId("rfName").textContent==="Radio"?d.radio:byId("rfName")&&byId("rfName").textContent);
 var rfSub=byId("rfSub");if(rfSub&&rfSub.textContent==="LIVE RADIO")setText(rfSub,d.liveRadio);
 var mn=byId("miniNowName");if(mn&&mn.textContent==="Now playing")setText(mn,d.nowPlaying);
 var zap=byId("zapModeBtn");if(zap)setText(zap,zap.getAttribute("aria-pressed")==="true"?d.zapStable:d.zapAll);
 setText(byId("resetMarksBtn"),d.resetMarks);
 var hf=byId("hideFailedBtn");if(hf)setText(hf,hf.getAttribute("aria-pressed")==="true"?d.hideFailedOn:d.hideFailedOff);
 var foot=document.querySelector("footer");
 if(foot){
   if(foot.firstChild&&foot.firstChild.nodeType===3&&foot.firstChild.textContent!==d.footer)foot.firstChild.textContent=d.footer;
   var fs=foot.querySelector('a[href*="buymeacoffee"]');setText(fs,d.supportFooter);
   var sc=foot.querySelector("div:last-child");if(sc&&sc.textContent!==d.shortcuts&&/Shortcuts|Shkurtore|Scorciatoie|Raccourcis|Atajos|Kısayollar/.test(sc.textContent))sc.textContent=d.shortcuts;
   var tp=byId("themePicker");if(tp&&tp.firstChild&&tp.firstChild.textContent!==d.theme)tp.firstChild.textContent=d.theme;
 }
 translateDynamic(document.body);
}
function phraseMap(){
 var m={},en=T.en;
 Object.keys(en).forEach(function(k){if(en[k]&&d[k])m[en[k]]=d[k];});
 /* also map other languages back so switching works without reload */
 LANGS.forEach(function(l){Object.keys(T[l]).forEach(function(k){if(T[l][k]&&d[k])m[T[l][k]]=d[k];});});
 return m;
}
function translateDynamic(root){
 if(!root||lang==="en")return;
 var m=phraseMap();
 var walker=document.createTreeWalker(root,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
   var p=n.parentNode;if(!p||/SCRIPT|STYLE|TEXTAREA/.test(p.nodeName))return NodeFilter.FILTER_REJECT;
   return NodeFilter.FILTER_ACCEPT;}});
 var nodes=[];while(walker.nextNode())nodes.push(walker.currentNode);
 nodes.forEach(function(n){
   var raw=n.textContent,trim=raw.trim();if(!trim)return;
   if(m[trim]){var nt=raw.replace(trim,m[trim]);if(nt!==raw)n.textContent=nt;return;}
   var words=function(k){return LANGS.map(function(l){return T[l][k];}).filter(Boolean).map(function(w){return w.replace(/[.*+?^${}()|[\]\\]/g,"\\$&");}).join("|");};
   var out=trim
     .replace(new RegExp("^([\\d.,\\s]+)\\s+(?:"+words("channels")+")$"),"$1 "+d.channels)
     .replace(new RegExp("^([\\d.,\\s]+)\\s+(?:"+words("saved")+")$"),"$1 "+d.saved)
     .replace(new RegExp("^([\\d.,\\s]+)\\s+(?:"+words("recentWord")+")$"),"$1 "+d.recentWord);
   if(out!==trim)n.textContent=raw.replace(trim,out);
 });
}
function buildPicker(){
 var foot=document.querySelector("footer");if(!foot||byId("langSel"))return;
 var label=document.createElement("label");label.id="langPicker";label.style.marginLeft="8px";
 label.appendChild(document.createTextNode(d.language));
 var sel=document.createElement("select");sel.id="langSel";sel.setAttribute("aria-label","Eagle TV language");
 sel.style.cssText="font-size:13px;padding:6px 9px;border-radius:999px;border:1px solid var(--controlBorder,#334);background:var(--surface2,rgba(255,255,255,.06));color:var(--text,#fff);cursor:pointer;max-width:190px";
 [["auto",d.auto+" ("+autoLang().toUpperCase()+")"],["en","English"],["sq","Shqip"],["it","Italiano"],["de","Deutsch"],["fr","Français"],["es","Español"],["tr","Türkçe"]].forEach(function(o){
   var op=document.createElement("option");op.value=o[0];op.textContent=o[1];sel.appendChild(op);});
 sel.value=state.choice;
 sel.addEventListener("change",function(){
   try{localStorage.setItem("eagleTvLang",sel.value);}catch(e){}
   state.choice=sel.value;lang=sel.value==="auto"?autoLang():sel.value;d=T[lang]||T.en;window.__eagleLang=lang;
   label.firstChild.textContent=d.language;applyStatic();
   try{document.dispatchEvent(new Event("eagle-lang-change"));}catch(e){}
 });
 label.appendChild(sel);foot.appendChild(label);
}
function init(){
 buildPicker();applyStatic();
 /* Only translate newly added nodes. A full-page re-translate on every
    mutation (clock tick, standby cycle, channel render) froze taps,
    including the Countries/Categories toggle. */
 var pending=[],timer=0;
 var obs=new MutationObserver(function(records){
   if(lang==="en")return;
   records.forEach(function(r){r.addedNodes.forEach(function(n){if(n.nodeType===1)pending.push(n);});});
   if(!pending.length||timer)return;
   timer=setTimeout(function(){timer=0;var nodes=pending;pending=[];obs.disconnect();
     nodes.forEach(function(n){if(n.isConnected)translateDynamic(n);});
     obs.observe(document.body,{childList:true,subtree:true});},200);
 });
 obs.observe(document.body,{childList:true,subtree:true});
}
if(document.readyState==="loading")document.addEventListener("DOMContentLoaded",init);else init();
})();

;

/* 👋 Welcome greeting: shown once per device on the standby screen.
   Preview plays both presenters from pre-rendered neural MP3s in
   the UI language's news shard (native presenter pair; English
   shards/news.json fallback); the words appear as text
   while they speak, and stay as the fallback if audio is missing.
   Dismissing remembers the choice; the footer button replays it. */
(function(){
  var poster=document.getElementById('prePlayPoster'),v=document.getElementById('v');
  if(!poster)return;
  var WELCOME_STR={"en": {"title": "Welcome", "sub": "Free TV & radio from around the world. Listen to a quick preview of what we are about — our two presenters will tell you.", "preview": "▶ Preview what we're about", "stop": "⏹ Stop preview", "got": "Got it, thanks", "f": "♀ Presenter", "m": "♂ Presenter", "replay": "👋 Welcome preview"}, "sq": {"title": "Mirë se vini", "sub": "Televizion dhe radio falas nga e gjithë bota. Dëgjoni një prezantim të shkurtër se çfarë jemi — dy prezantuesit tanë do t'jua tregojnë.", "preview": "▶ Prezantimi: çfarë jemi", "stop": "⏹ Ndalo prezantimin", "got": "E kuptova, faleminderit", "f": "♀ Prezantuese", "m": "♂ Prezantues", "replay": "👋 Prezantimi i mirëseardhjes"}, "it": {"title": "Benvenuti", "sub": "TV e radio gratuite da tutto il mondo. Ascoltate una breve anteprima di chi siamo: ve la racconteranno i nostri due presentatori.", "preview": "▶ Anteprima: chi siamo", "stop": "⏹ Ferma l'anteprima", "got": "Ho capito, grazie", "f": "♀ Presentatrice", "m": "♂ Presentatore", "replay": "👋 Anteprima di benvenuto"}, "de": {"title": "Willkommen", "sub": "Kostenloses Fernsehen und Radio aus aller Welt. Hören Sie eine kurze Vorschau, wer wir sind — unsere beiden Moderatoren erzählen es Ihnen.", "preview": "▶ Vorschau: wer wir sind", "stop": "⏹ Vorschau stoppen", "got": "Verstanden, danke", "f": "♀ Moderatorin", "m": "♂ Moderator", "replay": "👋 Willkommensvorschau"}, "fr": {"title": "Bienvenue", "sub": "TV et radio gratuites du monde entier. Écoutez un aperçu rapide de qui nous sommes — nos deux présentateurs vont vous le raconter.", "preview": "▶ Aperçu : qui nous sommes", "stop": "⏹ Arrêter l'aperçu", "got": "Compris, merci", "f": "♀ Présentatrice", "m": "♂ Présentateur", "replay": "👋 Aperçu de bienvenue"}, "es": {"title": "Bienvenidos", "sub": "TV y radio gratuitas de todo el mundo. Escuchad una vista previa rápida de quiénes somos: os lo contarán nuestros dos presentadores.", "preview": "▶ Vista previa: quiénes somos", "stop": "⏹ Detener la vista previa", "got": "Entendido, gracias", "f": "♀ Presentadora", "m": "♂ Presentador", "replay": "👋 Vista previa de bienvenida"}, "tr": {"title": "Hoş geldiniz", "sub": "Dünyanın her yerinden ücretsiz TV ve radyo. Kim olduğumuza dair kısa bir önizleme dinleyin — iki sunucumuz size anlatacak.", "preview": "▶ Önizleme: biz kimiz", "stop": "⏹ Önizlemeyi durdur", "got": "Anladım, teşekkürler", "f": "♀ Sunucu", "m": "♂ Sunucu", "replay": "👋 Hoş geldiniz önizlemesi"}};
  var FALLBACKS={"en": [{"presenter": "female", "text": "Welcome to Eagle TV! It's free TV and radio, from all around the world, all in one place. There's no sign-up, and nothing to pay. And every single day, thousands of channels and radio stations are checked and updated, so your list is always fresh."}, {"presenter": "male", "text": "Browse by country, or switch to Categories to find news, sport, films, music, kids and more across every country. Radio is here too, by country, for music, sport and news wherever you are."}, {"presenter": "female", "text": "You will also find official YouTube Live channels from broadcasters, a TV guide showing what is on now and next, and our Teletext pages with world news, sport, business, technology, entertainment and your daily horoscope."}, {"presenter": "male", "text": "Tap Listen and the two of us will read the headlines to you. Star your favourites, pin your countries to the top, and enjoy the quiet standby music while the news cycles on screen."}, {"presenter": "female", "text": "Watch your way: cast to your TV, use Cinema mode to dim everything around the picture, choose from twelve themes, or bring your own playlist. And if your TV is an older, weaker model, our Lite page keeps it simple and fast."}, {"presenter": "male", "text": "Eagle TV is free for everyone. If you enjoy it, the Support button helps keep it going, but only if you wish. Pick a channel below, and happy watching!"}], "sq": [{"presenter": "female", "text": "Mirë se vini në Eagle TV! Është televizion dhe radio falas, nga e gjithë bota, të gjitha në një vend. Nuk ka regjistrim dhe asgjë për të paguar. Dhe çdo ditë, mijëra kanale dhe stacione radio kontrollohen dhe përditësohen, kështu që lista juaj është gjithmonë e freskët."}, {"presenter": "male", "text": "Mund të shfletoni sipas vendit. Ose kaloni te Kategoritë dhe gjeni lajme, sport, filma, muzikë, programe për fëmijë dhe më shumë, nga çdo vend. Edhe radio është këtu, sipas vendit, kështu që kudo që të jeni, ka muzikë, sport dhe lajme për të dëgjuar."}, {"presenter": "female", "text": "Do të gjeni edhe kanale zyrtare YouTube Live nga vetë transmetuesit. Ka një udhëzues televiziv që tregon çfarë po transmetohet tani dhe çfarë vjen më pas. Dhe faqet tona të Teletextit ju sjellin lajme nga bota, sport, ekonomi, teknologji, argëtim dhe madje horoskopin tuaj të përditshëm."}, {"presenter": "male", "text": "Shtypni Dëgjo dhe ne të dy do t'ju lexojmë titujt. Shënoni të preferuarat tuaja, vendosni vendet tuaja në krye dhe shijoni muzikën e qetë të sfondit, ndërsa lajmet rrotullohen në ekran."}, {"presenter": "female", "text": "Shikoni si të doni. Transmetoni në televizorin tuaj. Përdorni modalitetin Cinema për të errësuar gjithçka rreth figurës. Zgjidhni nga dymbëdhjetë tema, ose sillni listën tuaj. Dhe nëse televizori juaj është një model më i vjetër dhe më i dobët, faqja jonë Lite e mban atë të thjeshtë dhe të shpejtë."}, {"presenter": "male", "text": "Eagle TV është falas për të gjithë. Nëse ju pëlqen, butoni Mbështetje ndihmon ta mbajmë në punë, por vetëm nëse dëshironi. Zgjidhni një kanal më poshtë... dhe shikim të këndshëm!"}], "it": [{"presenter": "female", "text": "Benvenuti su Eagle TV! È TV e radio gratuite, da tutto il mondo, tutto in un unico posto. Non serve registrarsi e non c'è nulla da pagare. E ogni giorno migliaia di canali e stazioni radio vengono controllati e aggiornati, così la vostra lista è sempre fresca."}, {"presenter": "male", "text": "Potete sfogliare per paese. Oppure passate alle Categorie e trovate notizie, sport, film, musica, programmi per bambini e molto altro, da ogni paese. C'è anche la radio, per paese, così ovunque siate ci sono musica, sport e notizie da ascoltare."}, {"presenter": "female", "text": "Troverete anche canali ufficiali YouTube Live delle stesse emittenti. C'è una guida TV che mostra cosa c'è ora e cosa viene dopo. E le nostre pagine Teletext vi portano notizie dal mondo, sport, economia, tecnologia, spettacolo e persino il vostro oroscopo quotidiano."}, {"presenter": "male", "text": "Toccate Ascolta e noi due vi leggeremo i titoli. Segnate i vostri preferiti, fissate i vostri paesi in alto e godetevi la tranquilla musica di sottofondo, mentre le notizie scorrono sullo schermo."}, {"presenter": "female", "text": "Guardate come volete. Trasmettete sulla vostra TV. Usate la modalità Cinema per oscurare tutto intorno all'immagine. Scegliete tra dodici temi, o portate la vostra playlist. E se la vostra TV è un modello più vecchio e debole, la nostra pagina Lite la mantiene semplice e veloce."}, {"presenter": "male", "text": "Eagle TV è gratuita per tutti. Se vi piace, il pulsante Supporto aiuta a mantenerla attiva, ma solo se lo desiderate. Scegliete un canale qui sotto... e buona visione!"}], "de": [{"presenter": "female", "text": "Willkommen bei Eagle TV! Das ist kostenloses Fernsehen und Radio, aus aller Welt, alles an einem Ort. Keine Anmeldung, und nichts zu bezahlen. Und jeden Tag werden Tausende von Kanälen und Radiosendern geprüft und aktualisiert, damit Ihre Liste immer frisch ist."}, {"presenter": "male", "text": "Sie können nach Land stöbern. Oder wechseln Sie zu den Kategorien und finden Sie Nachrichten, Sport, Filme, Musik, Kinderprogramme und mehr, aus jedem Land. Auch Radio ist hier, nach Land, sodass es überall Musik, Sport und Nachrichten zum Hören gibt."}, {"presenter": "female", "text": "Sie finden auch offizielle YouTube-Live-Kanäle der Sender selbst. Es gibt eine Programmübersicht, die zeigt, was jetzt läuft und was als Nächstes kommt. Und unsere Teletext-Seiten bringen Ihnen Weltnachrichten, Sport, Wirtschaft, Technologie, Unterhaltung und sogar Ihr tägliches Horoskop."}, {"presenter": "male", "text": "Tippen Sie auf Anhören, und wir beide lesen Ihnen die Schlagzeilen vor. Markieren Sie Ihre Favoriten, heften Sie Ihre Länder oben an und genießen Sie die ruhige Hintergrundmusik, während die Nachrichten auf dem Bildschirm durchlaufen."}, {"presenter": "female", "text": "Schauen Sie, wie Sie möchten. Übertragen Sie auf Ihren Fernseher. Nutzen Sie den Cinema-Modus, um alles um das Bild herum abzudunkeln. Wählen Sie aus zwölf Designs, oder bringen Sie Ihre eigene Playlist mit. Und wenn Ihr Fernseher ein älteres, schwächeres Modell ist, hält unsere Lite-Seite alles einfach und schnell."}, {"presenter": "male", "text": "Eagle TV ist kostenlos für alle. Wenn es Ihnen gefällt, hilft der Support-Button, es am Laufen zu halten, aber nur wenn Sie möchten. Wählen Sie unten einen Kanal... und viel Spaß beim Schauen!"}], "fr": [{"presenter": "female", "text": "Bienvenue sur Eagle TV ! C'est la TV et la radio gratuites, du monde entier, tout au même endroit. Aucune inscription, et rien à payer. Et chaque jour, des milliers de chaînes et de stations de radio sont vérifiées et mises à jour, pour que votre liste reste toujours fraîche."}, {"presenter": "male", "text": "Vous pouvez parcourir par pays. Ou passez aux Catégories et trouvez actualités, sport, films, musique, programmes pour enfants et bien plus, de tous les pays. La radio est là aussi, par pays, alors où que vous soyez, il y a de la musique, du sport et des infos à écouter."}, {"presenter": "female", "text": "Vous trouverez aussi des chaînes officielles YouTube Live des diffuseurs eux-mêmes. Il y a un guide TV qui montre ce qui passe maintenant et ce qui vient ensuite. Et nos pages Télétexte vous apportent l'actualité mondiale, le sport, l'économie, la technologie, le divertissement et même votre horoscope du jour."}, {"presenter": "male", "text": "Touchez Écouter, et nous vous lirons les titres à deux. Marquez vos favoris, épinglez vos pays en haut et profitez de la douce musique de fond, pendant que les infos défilent à l'écran."}, {"presenter": "female", "text": "Regardez comme vous voulez. Diffusez sur votre téléviseur. Utilisez le mode Cinéma pour assombrir tout autour de l'image. Choisissez parmi douze thèmes, ou apportez votre propre playlist. Et si votre téléviseur est un modèle plus ancien et moins puissant, notre page Lite le garde simple et rapide."}, {"presenter": "male", "text": "Eagle TV est gratuit pour tout le monde. Si vous l'aimez, le bouton Soutien aide à le faire vivre, mais seulement si vous le souhaitez. Choisissez une chaîne ci-dessous... et bon visionnage !"}], "es": [{"presenter": "female", "text": "¡Bienvenidos a Eagle TV! Es TV y radio gratuitas, de todo el mundo, todo en un solo lugar. No hay registro y nada que pagar. Y cada día se comprueban y actualizan miles de canales y emisoras de radio, para que vuestra lista esté siempre fresca."}, {"presenter": "male", "text": "Podéis explorar por país. O cambiad a Categorías y encontrad noticias, deporte, películas, música, programas infantiles y mucho más, de todos los países. La radio también está aquí, por país, así que estéis donde estéis hay música, deporte y noticias para escuchar."}, {"presenter": "female", "text": "También encontraréis canales oficiales de YouTube Live de las propias emisoras. Hay una guía de TV que muestra qué hay ahora y qué viene después. Y nuestras páginas de Teletexto os traen noticias del mundo, deporte, economía, tecnología, entretenimiento e incluso vuestro horóscopo diario."}, {"presenter": "male", "text": "Tocad Escuchar y los dos os leeremos los titulares. Marcad vuestros favoritos, fijad vuestros países arriba y disfrutad de la tranquila música de fondo, mientras las noticias pasan por la pantalla."}, {"presenter": "female", "text": "Mirad como queráis. Transmitid a vuestro televisor. Usad el modo Cine para oscurecer todo alrededor de la imagen. Elegid entre doce temas, o traed vuestra propia lista. Y si vuestro televisor es un modelo más antiguo y débil, nuestra página Lite lo mantiene sencillo y rápido."}, {"presenter": "male", "text": "Eagle TV es gratis para todos. Si os gusta, el botón de Apoyo ayuda a mantenerlo en marcha, pero solo si lo deseáis. Elegid un canal abajo... ¡y feliz visionado!"}], "tr": [{"presenter": "female", "text": "Eagle TV'ye hoş geldiniz! Dünyanın her yerinden ücretsiz TV ve radyo, hepsi tek bir yerde. Kayıt yok ve ödenecek hiçbir şey yok. Ve her gün binlerce kanal ve radyo istasyonu kontrol edilip güncelleniyor, böylece listeniz her zaman taze kalıyor."}, {"presenter": "male", "text": "Ülkeye göre gezinebilirsiniz. Ya da Kategorilere geçip her ülkeden haber, spor, film, müzik, çocuk programları ve daha fazlasını bulabilirsiniz. Radyo da burada, ülkeye göre; nerede olursanız olun dinleyecek müzik, spor ve haber var."}, {"presenter": "female", "text": "Yayıncıların kendisinden resmi YouTube Live kanallarını da bulacaksınız. Şu anda ne olduğunu ve sırada ne olduğunu gösteren bir TV rehberi var. Teletext sayfalarımız ise size dünya haberleri, spor, ekonomi, teknoloji, eğlence ve hatta günlük burcunuzu getiriyor."}, {"presenter": "male", "text": "Dinle'ye dokunun, ikimiz size manşetleri okuyalım. Favorilerinizi işaretleyin, ülkelerinizi en üste sabitleyin ve haberler ekranda dönerken sakin arka plan müziğinin keyfini çıkarın."}, {"presenter": "female", "text": "Nasıl isterseniz öyle izleyin. Televizyonunuza aktarın. Görüntünün etrafındaki her şeyi karartmak için Sinema modunu kullanın. On iki temadan birini seçin ya da kendi listenizi getirin. Televizyonunuz daha eski ve zayıf bir modelse, Lite sayfamız her şeyi basit ve hızlı tutar."}, {"presenter": "male", "text": "Eagle TV herkes için ücretsiz. Beğenirseniz, Destek düğmesi onu ayakta tutmaya yardımcı olur, ama yalnızca isterseniz. Aşağıdan bir kanal seçin... ve iyi seyirler!"}]};
  function uiLang(){try{return (window.__eagleUiLang&&window.__eagleUiLang())||'en';}catch(e){return 'en';}}
  function str(){return WELCOME_STR[uiLang()]||WELCOME_STR.en;}
  function fallback(){return FALLBACKS[uiLang()]||FALLBACKS.en;}
  var card=document.createElement('div');card.id='welcomeCard';
  card.setAttribute('role','dialog');card.setAttribute('aria-label','Welcome to Eagle TV');
  card.innerHTML='<div class="wcInner"><div class="wcHead">🦅 Eagle TV</div>'+
    '<div class="wcTitle">Welcome</div>'+
    '<p class="wcSub">Free TV &amp; radio from around the world. Listen to a quick preview of what we are about — our two presenters will tell you.</p>'+
    '<div class="wcLines" aria-live="polite"></div>'+
    '<div class="wcFoot"><button type="button" class="wcBtn primary wcPreview" aria-pressed="false">▶ Preview what we\'re about</button>'+
    '<button type="button" class="wcBtn wcDismiss">Got it, thanks</button></div></div>';
  poster.appendChild(card);
  var linesBox=card.querySelector('.wcLines'),previewBtn=card.querySelector('.wcPreview'),
      dismissBtn=card.querySelector('.wcDismiss');
  var lines=null,linesLang=null,audio=null,playing=false,gen=0;
  function seen(){try{return localStorage.getItem('eagleWelcomeSeen')==='1';}catch(e){return false;}}
  function remember(){try{localStorage.setItem('eagleWelcomeSeen','1');}catch(e){}}
  function applyStr(){var t=str();card.querySelector('.wcTitle').textContent=t.title;card.querySelector('.wcSub').textContent=t.sub;dismissBtn.textContent=t.got;if(!playing)previewBtn.textContent=t.preview;var r=document.getElementById('welcomeReplayBtn');if(r)r.textContent=t.replay;}
  function show(){applyStr();card.classList.add('show');}
  function stopAudio(){
    gen++;playing=false;window.__eagleWelcomeOn=false;
    if(window.__eagleRestoreMediaAudio)window.__eagleRestoreMediaAudio();
    if(audio){try{audio.pause();}catch(e){}audio=null;}
    if(window.__eagleDuckStandbyMusic)window.__eagleDuckStandbyMusic(false);
    previewBtn.textContent=str().preview;
    previewBtn.setAttribute('aria-pressed','false');
    Array.prototype.forEach.call(linesBox.children,function(el){el.classList.remove('on');});
  }
  function hide(rememberIt){stopAudio();card.classList.remove('show');if(rememberIt)remember();}
  function renderLines(){
    linesBox.innerHTML='';
    (lines||fallback()).forEach(function(line){
      var p=document.createElement('p');p.className='wcLine';
      var b=document.createElement('b');b.textContent=line.presenter==='male'?str().m:str().f;
      p.appendChild(b);p.appendChild(document.createTextNode(line.text||''));
      linesBox.appendChild(p);
    });
  }
  function playFrom(i,myGen){
    if(myGen!==gen)return;
    var list=lines||fallback();
    if(i>=list.length){stopAudio();return;}
    Array.prototype.forEach.call(linesBox.children,function(el,k){el.classList.toggle('on',k===i);});
    var src=list[i].audio;
    if(!src){playFrom(i+1,myGen);return;}
    if(window.__eaglePlaybackAudio)window.__eaglePlaybackAudio();
    audio=new Audio(src);audio.volume=1;audio.muted=false;
    audio.playsInline=true;audio.setAttribute('playsinline','');
    audio.setAttribute('webkit-playsinline','');
    audio.onended=function(){playFrom(i+1,myGen);};
    audio.onerror=function(){playFrom(i+1,myGen);};
    var pr=audio.play();
    if(pr&&pr.catch)pr.catch(function(){playFrom(i+1,myGen);});
  }
  function preview(){
    if(window.__eaglePlaybackAudio)window.__eaglePlaybackAudio();
    if(playing){stopAudio();return;}
    linesBox.classList.add('show');
    var start=function(){
      renderLines();linesBox.classList.add('show');
      playing=true;window.__eagleWelcomeOn=true;gen++;
      previewBtn.textContent=str().stop;
      previewBtn.setAttribute('aria-pressed','true');
      if(window.__eagleDuckStandbyMusic)window.__eagleDuckStandbyMusic(true);
      playFrom(0,gen);
    };
    applyStr();
    var lang=uiLang();
    if(lines&&linesLang===lang){start();return;}
    var load=function(url){return fetch(url,{cache:'no-cache'}).then(function(r){
      if(!r.ok)throw new Error(r.status);return r.json();});};
    var native=(lang==='en')?Promise.resolve(null):
      load('./shards/news-'+lang+'.json').catch(function(){return null;});
    native.then(function(j){
      if(j&&j.welcome&&j.welcome.length){lines=j.welcome;linesLang=lang;start();return null;}
      return load('./shards/news.json').then(function(en){
        lines=(en&&en.welcome&&en.welcome.length&&lang==='en')?en.welcome:fallback();
        linesLang=lang;start();
      });
    }).catch(function(){lines=fallback();linesLang=lang;start();});
  }
  previewBtn.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();preview();});
  dismissBtn.addEventListener('click',function(e){e.preventDefault();e.stopPropagation();hide(true);});
  card.addEventListener('click',function(e){e.stopPropagation();});
  if(v){var onPlay=function(){if(v.currentSrc||v.getAttribute('src'))hide(true);};
    v.addEventListener('play',onPlay);v.addEventListener('playing',onPlay);}
  document.addEventListener('keydown',function(e){
    if(e.key==='Escape'&&card.classList.contains('show'))hide(true);
  });
  /* Footer replay, for anyone who dismissed it or wants it again. */
  var foot=document.querySelector('footer');
  if(foot){
    var replay=document.createElement('button');
    replay.type='button';replay.id='welcomeReplayBtn';
    replay.textContent=str().replay;
    replay.title='Hear the Eagle TV welcome greeting from our two presenters';
    replay.addEventListener('click',function(){
      show();
      try{poster.scrollIntoView({behavior:'smooth',block:'center'});}catch(e){}
      preview();
    });
    foot.appendChild(replay);
  }
  if(!seen())show();
})();

;

/* ▶ YouTube Live button (where Signal was, Ed 2026-12-23): opens a
   separate panel listing the same official broadcaster embeds as
   the ▶ YouTube Live group (kept too); tapping one plays it through
   the normal play() flow. Playback keeps running underneath. */
(function(){
"use strict";
var btn=document.getElementById('youtubeBtn'),panel=document.getElementById('ytPanel');
if(!btn||!panel)return;
var closeBtn=document.getElementById('ytClose'),listEl=document.getElementById('ytList'),open=false;
function esc(t){return String(t==null?'':t).replace(/[&<>"']/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
var FALLBACK=[["Top Channel", "UCyny-dfYPbE-CjAkzkZqF8A", "general"],["Top News", "UCyny-dfYPbE-CjAkzkZqF8A", "news"],["TV Klan", "UCQFOH34LO3V_SEIVRs-ZNqw", "general"],["RTSH", "UCpiewjt_Bvzkebn6l1hwWOg", "general"],["Syri TV", "UCrhOdWxeea0IF_H7jV4y7tQ", "news"],["TËVË 1", "UCm7xhcX-x1Yi3E0WYy4RiZQ", "general"],["Euronews", "UCSrZ3UV4jOidv8ppoVuvW9Q", "news"],["Sky News", "UCoMdktPbSTixAyNGwb-UYkQ", "news"],["FRANCE 24", "UCCCPCZNChQdGa9EkATeye4g", "news"],["DW News", "UCknLrEdhRCp1aegoMqRaCZg", "news"],["Al Jazeera English", "UCNye-wNBqNL5ZzHSJj3l8Bg", "news"],["ABC News", "UCBi2mrWuNuyYy4gbM6fU18Q", "news"],["NBC News", "UCeY0bbntWzzVIaj2z3QigXg", "news"],["GB News", "UC0vn8ISa4LKMunLbzaXLnOQ", "news"],["Channel 4 News", "UCTrQ7HXWRRxr7OsOtodr2_w", "news"],["NASA", "UCLA_DiR1FfKNvjuUpBHmylQ", "science"],["Lofi Girl", "UCSJ4gkVC6NrvII8umztf0Ow", "music"]].map(function(e){return{name:e[0]+' (YouTube Live)',grp:'▶ YouTube Live',url:'https://www.youtube.com/embed/live_stream?channel='+e[1]+'&autoplay=1&playsinline=1&rel=0',logo:'',tvgId:'',tvgName:'',backups:[],source:'unknown',backupSources:[],verified:true,category:e[2],youtube:e[1]};});
function getChans(){try{if(window.__eagleYouTubeLive&&window.__eagleYouTubeLive.length)return window.__eagleYouTubeLive;}catch(e){}try{if(typeof YOUTUBE_LIVE!=='undefined'&&YOUTUBE_LIVE&&YOUTUBE_LIVE.length)return YOUTUBE_LIVE;}catch(e){}return FALLBACK;}
function render(){
  var chans=getChans();
  listEl.innerHTML=chans.map(function(ch,i){
    var name=ch.name.replace(/ \(YouTube Live\)$/,'');
    return '<button type="button" data-yt="'+i+'"><span class="ytPlay" aria-hidden="true">▶</span><span>'+esc(name)+'<small>YouTube Live</small></span></button>';
  }).join('');
}
function setOpen(on){
  open=!!on;
  panel.classList.toggle('open',open);
  panel.setAttribute('aria-hidden',open?'false':'true');
  btn.setAttribute('aria-pressed',open?'true':'false');
  if(open){render();if(closeBtn)closeBtn.focus();}
}
render();
btn.addEventListener('click',function(){setOpen(!open);});
if(closeBtn)closeBtn.addEventListener('click',function(){setOpen(false);btn.focus();});
listEl.addEventListener('click',function(e){
  var b=e.target&&e.target.closest?e.target.closest('button[data-yt]'):null;
  if(!b)return;
  var ch=getChans()[Number(b.getAttribute('data-yt'))]||null;
  if(!ch)return;
  setOpen(false);
  if(typeof play==='function')play(ch,null);
  var tools=document.getElementById('playerTools');
  if(tools)try{tools.scrollIntoView({behavior:'smooth',block:'center'});}catch(err){}
});
document.addEventListener('keydown',function(e){
  if(open&&e.key==='Escape'){e.preventDefault();e.stopPropagation();setOpen(false);btn.focus();}
},true);
})();
