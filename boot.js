/* boot.js — theme + lite detection, must run before first paint. Plain ES5. */
(function () {
  "use strict";
  var themes = {
    classic: "#0b1020", daylight: "#f4f1ea", adriatic: "#0d1d24", velvet: "#180b0e",
    contrast: "#050505", synthwave: "#100e1d", midnight: "#000000", retro: "#161210",
    teletext: "#000814", nordic: "#141920", phosphor: "#060d08"
  };
  var choice = "classic";
  try { choice = localStorage.getItem("eagleTvTheme") || "classic"; } catch (e) { }
  if (choice !== "system" && !Object.hasOwnProperty.call(themes, choice)) choice = "classic";
  var t = choice;
  if (choice === "system") {
    var light = false;
    try { light = !!(window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches); } catch (e) { }
    t = light ? "daylight" : "classic";
  }
  document.documentElement.setAttribute("data-theme", t);
  document.documentElement.setAttribute("data-theme-choice", choice);
  var m = document.querySelector('meta[name="theme-color"]);
  if (m) m.setAttribute("content", themes[t]);
  window.__eagleTheme = { choice: choice, active: t, themes: themes };

  /* Lite mode: ?lite=1 or #lite turns it on, ?lite=0 off, JVC/Vestel TVs auto. */
  var lite = null;
  function param(src) {
    var m = /(?:^|[*?&#;])lite(?:=([^&#;]*))?(?=$|[*&#;])/.exec(src || "");
    if (!m) return null;
    var v = (m[1] == null ? "1" : m[1]).toLowerCase();
    return !(v === "0" || v === "false" || v === "off" || v === "no");
  }
  try { lite = param(location.search); } catch (e) { }
  if (lite === null) { try { lite = param(location.hash); } catch (e) { } }
  if (lite === null) {
    try {
      var saved = localStorage.getItem("eagleTvLite");
      if (saved === "1") lite = true; else if (saved === "0") lite = false;
    } catch (e) { }
  }
  var ua = "";
  try { ua = navigator.userAgent || ""; } catch (e) { }
  var weakTv = /jvc|vestel|netrange|vewd|opera[ ]?tv|hbbtv/i.test(ua);
  if (lite === null) lite = weakTv;
  lite = !!lite;
  if (lite && weakTv && !/[*?&#;]full(?:=1|=true)?(?=$|[*&#;])/.test((location.search || "") + (location.hash || ""))) {
    try { location.replace("lite.html"); return; } catch (e) { }
  }
  window.__eagleLite = lite;
  var root = document.documentElement;
  try { root.setAttribute("data-lite", lite ? "1" : "0"); } catch (e) { }
  try {
    if (root.classList) {
      if (lite) root.classList.add("eagle-lite"); else root.classList.remove("eagle-lite");
    }
  } catch (e) { }
  try { localStorage.setItem("eagleTvLite", lite ? "1" : "0"); } catch (e) { }
  if (window.Bus) Bus.on("theme:change", function (next) {
    if (!themes[next]) return;
    document.documentElement.setAttribute("data-theme", next);
    document.documentElement.setAttribute("data-theme-choice", next);
    var mm = document.querySelector('meta[name="theme-color"]);
    if (mm) mm.setAttribute("content", themes[next]);
    try { localStorage.setItem("eagleTvTheme", next); } catch (e) { }
  });
})();