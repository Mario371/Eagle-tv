/* clock.js — header clock, independent script. Local or UTC, toggles on click. */
(function () {
  "use strict";
  var el=document.getElementById("eagleClock");
  if(!el||el.dataset.eagleClockReady==='1')return;
  el.dataset.eagleClockReady='1';
  var LS="eagleTvClockUtc";
  var showUtc=false;
  try{showUtc=localStorage.getItem(LS)==='1';}catch(e){}