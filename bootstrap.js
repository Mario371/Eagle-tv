
/* 🎨 Theme: apply the saved choice before first paint (no flash).
   Classic Gold is the default and stays visually unchanged. */
(function(){var themes={classic:'#0b1020',daylight:'#f4f1ea',adriatic:'#0d1d24',velvet:'#180b0e',contrast:'#050505',synthwave:'#100e1d',midnight:'#000000',retro:'#161210',teletext:'#000814',nordic:'#141920',phosphor:'#060d08'};var choice='classic';try{choice=localStorage.getItem('eagleTvTheme')||'classic';}catch(e){}if(choice!=='system'&&!Object.prototype.hasOwnProperty.call(themes,choice))choice='classic';var t=choice;if(choice==='system'){var light=false;try{light=!!(window.matchMedia&&window.matchMedia('(prefers-color-scheme: light)').matches);}catch(e){}t=light?'daylight':'classic';}document.documentElement.setAttribute('data-theme',t);document.documentElement.setAttribute('data-theme-choice',choice);var m=document.querySelector('meta[name="theme-color"]');if(m)m.setAttribute('content',themes[t]);})();

;

/* ⚡ Lite mode for weaker TVs (e.g. JVC): ?lite=1 or #lite turns it on,
   ?lite=0 turns it off, JVC/Vestel-type TVs get it automatically.
   Plain ES5 on purpose: weak TV browsers may lack URLSearchParams/dataset,
   and blocked storage must never cancel an explicit ?lite=1. */
(function(){
  var lite=null;
  function param(src){var m=/(?:^|[?&#;])lite(?:=([^&#;]*))?(?=$|[&#;])/.exec(src||'');if(!m)return null;var v=(m[1]==null?'1':m[1]).toLowerCase();return !(v==='0'||v==='false'||v==='off'||v==='no');}
  try{lite=param(location.search);}catch(e){}
  if(lite===null){try{lite=param(location.hash);}catch(e){}}
  if(lite===null){try{var saved=localStorage.getItem('eagleTvLite');if(saved==='1')lite=true;else if(saved==='0')lite=false;}catch(e){}}
  var ua='';try{ua=navigator.userAgent||'';}catch(e){}
  var weakTv=/jvc|vestel|netrange|vewd|opera[ ]?tv|hbbtv/i.test(ua);
  if(lite===null){lite=weakTv;}
  lite=!!lite;
  /* Weaker TVs get the separate ultra-simple ES5 page: this main page's
     modern code can leave them with no channels at all. ?lite=0 or
     ?full=1 is the escape hatch back to the full player. */
  if(lite&&weakTv&&!/[?&#;]full(?:=1|=true)?(?=$|[&#;])/.test((location.search||'')+(location.hash||''))){
    try{location.replace('lite.html');return;}catch(e){}
  }
  window.__eagleLite=lite;
  var root=document.documentElement;
  try{root.setAttribute('data-lite',lite?'1':'0');}catch(e){}
  try{if(root.classList){if(lite)root.classList.add('eagle-lite');else root.classList.remove('eagle-lite');}}catch(e){}
  try{localStorage.setItem('eagleTvLite',lite?'1':'0');}catch(e){}
})();

;

// Pinned hls.js 1.7.5 (the version @1 resolved to when pinned) with SRI.
// If the first CDN fails, load the identical file from a second CDN;
// native HLS (iPhone Safari) never needs this script.
window.__eagleHlsReady=new Promise(resolve=>{window.__eagleHlsDone=resolve;});
window.__eagleHlsFallback=function(){
  if(window.Hls){window.__eagleHlsDone();return;}
  if(window.__eagleHlsFallbackTried){window.__eagleHlsDone();return;}
  window.__eagleHlsFallbackTried=true;
  const sc=document.createElement('script');
  sc.src='https://unpkg.com/hls.js@1.7.5/dist/hls.min.js';
  sc.integrity='sha384-OYXwUsBNRex9vwWB4Qxhv5BJQXmysScivKT6Q/AC3xiCOcczxtUcVMrTZ4DbM7M2';
  sc.crossOrigin='anonymous';
  sc.onload=()=>window.__eagleHlsDone();
  sc.onerror=()=>window.__eagleHlsDone();
  document.head.appendChild(sc);
};
