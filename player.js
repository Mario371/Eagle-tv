/* player.js — hls.js wiring, play/stop, quality, audio, CC, aspect, recovery ladder, PiP, sleep. Depends on boot.js + bus.js. */
(function (root) {
  "use strict";
  var video=document.getElementById("v"),wrap=document.getElementById("playerWrap");
  if(!video||!wrap)return;
  var HLS_URL="https://cdn.jsdelivr.net/npm/hls.js@1.7.5/dist/hls.min.js";
  var HLS_SRI="sha384-OYXwUsBNRex9vwWB4Qxhv5BJQXmysScivKT6Q/AC3xiCOcczxtUcVMrTZ4DbM7M2";
  var HLS_FALLBACK="https://unpkg.com/hls.js@1.7.5/dist/hls.min.js";
  var state={hls:null,current:null,manualLevel:-1,aspectFill:false,ccOn:false,sleepTimer:null,sleepMode:"off"};