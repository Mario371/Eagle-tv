/* channels.js — list render, search, pin, fav, dead/verified marks. Depends on boot.js + bus.js + i18n.js. */
(function (root) {
  "use strict";
  var LS_FAV="eagleTvFav",LS_PIN="eagleTvPin",LS_DEAD="eagleTvDead";
  var listEl=document.getElementById("list"),searchEl=document.getElementById("q");
  if(!listEl)return;
  var channels=[],favs=loadSet(LS_FAV),pins=loadSet(LS_PIN),deads=loadDead();