/* oliverneal.dev
   Plays the films that are on screen, stops them when asked, and counts visits without cookies.
   With this file missing every page still works: the films are still pictures. */
(function () {
  "use strict";

  /* ---------- films ---------- */
  var KEY = "motion";
  var calm = matchMedia("(prefers-reduced-motion: reduce)");
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  var thrifty = navigator.connection && navigator.connection.saveData;
  var moving = saved ? saved === "on" : !calm.matches && !thrifty;

  /* AV1 looks cleaner at the same size. Use it only where the machine says it can play it smoothly. */
  var av1 = false, ready = Promise.resolve();
  if (navigator.mediaCapabilities && navigator.mediaCapabilities.decodingInfo) {
    ready = navigator.mediaCapabilities.decodingInfo({ type: "file", video: {
      contentType: 'video/mp4; codecs="av01.0.12M.10"', width: 1600, height: 1232, bitrate: 1500000, framerate: 60
    } }).then(function (can) { av1 = can.supported && can.smooth; }, function () {});
  }
  var frames = [].slice.call(document.querySelectorAll("[data-film]"));

  /* The smallest file that still fills the frame. */
  function source(el) {
    var box = el.getBoundingClientRect(), wide = el.classList.contains("film") ? Math.max(box.width, box.height * 1.6) : box.width;
    var need = wide * Math.min(window.devicePixelRatio || 1, 2);
    var sizes = (av1 ? el.dataset.av1 : el.dataset.mp4).split(" ").map(Number);
    var pick = sizes[sizes.length - 1];
    for (var i = 0; i < sizes.length; i++) if (sizes[i] >= need * 0.8) { pick = sizes[i]; break; }
    return el.dataset.film + "-" + pick + (av1 ? ".av1.mp4" : ".mp4") + "?v=" + el.dataset.v;
  }

  /* Opening a game keeps its film running: the page being left hands over the moment it had reached and a picture of it,
     and the page being opened shows that picture until its own copy of the film is ready to go on from there. */
  var CARRY = "carry", held = null;
  try { held = JSON.parse(sessionStorage.getItem(CARRY)); sessionStorage.removeItem(CARRY); } catch (e) {}
  if (held && Date.now() - held.at < 8000) {
    var to = document.querySelector('.hero [data-film="' + held.film + '"]');
    if (to) {
      var still = new Image();
      still.alt = ""; still.className = "held"; still.src = held.shot;
      to.appendChild(still);
      to.from = held.time;
    }
  }
  function hand(game) {
    var el = document.querySelector('[data-film][data-game="' + game + '"]'), v = el && el.querySelector("video.on");
    if (!v || !(seen.get(el) > 0)) return;
    try {
      var c = document.createElement("canvas");
      c.width = Math.min(v.videoWidth, 1280); c.height = Math.round(c.width * v.videoHeight / v.videoWidth);
      c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
      sessionStorage.setItem(CARRY, JSON.stringify({ film: el.dataset.film, time: v.currentTime, shot: c.toDataURL("image/jpeg", 0.9), at: Date.now() }));
    } catch (e) {}
  }

  function play(el) {
    var v = el.querySelector("video");
    if (!v) {
      v = document.createElement("video");
      v.muted = true; v.loop = true; v.playsInline = true;
      v.setAttribute("muted", ""); v.setAttribute("playsinline", "");
      v.setAttribute("aria-hidden", "true"); v.tabIndex = -1;
      v.disablePictureInPicture = true;
      v.addEventListener("playing", function () {
        v.classList.add("on");
        var h = el.querySelector(".held");
        if (h) setTimeout(function () { h.remove(); }, 80);
      }, { once: true });
      v.src = source(el);
      if (el.from) v.currentTime = el.from;
      el.appendChild(v);
    }
    var p = v.play();
    if (p) p.catch(function () {});
  }
  function stop(el) {
    var v = el.querySelector("video");
    if (v) v.pause();
  }

  var seen = new Map();
  function settle() {
    frames.forEach(function (el) {
      if (moving && (seen.get(el) || 0) > 0.2 && !document.hidden) play(el); else stop(el);
    });
  }
  if ("IntersectionObserver" in window && frames.length) {
    var watch = new IntersectionObserver(function (list) {
      list.forEach(function (e) { seen.set(e.target, e.intersectionRatio); });
      settle();
    }, { threshold: [0, 0.2, 0.5] });
    ready.then(function () { frames.forEach(function (el) { watch.observe(el); }); });
    document.addEventListener("visibilitychange", settle);
  }

  var buttons = [].slice.call(document.querySelectorAll("[data-motion]"));
  function label() {
    buttons.forEach(function (b) {
      b.hidden = !frames.length;
      b.textContent = moving ? "Pause motion" : "Play motion";
    });
  }
  buttons.forEach(function (b) {
    b.addEventListener("click", function () {
      moving = !moving;
      try { localStorage.setItem(KEY, moving ? "on" : "off"); } catch (e) {}
      label(); settle();
    });
  });
  label();

  /* ---------- the privacy page's opt-out ---------- */
  function skipped() { try { return localStorage.getItem("skipgc") === "t"; } catch (e) { return false; } }
  var out = document.querySelector("[data-optout]");
  if (out) {
    var press = out.querySelector("button"), note = out.querySelector("[role=status]");
    var say = function () {
      press.textContent = skipped() ? "Count me again" : "Don’t count me";
      note.textContent = skipped() ? "You are not being counted in this browser." : "";
    };
    out.hidden = false;
    press.addEventListener("click", function () {
      try {
        if (skipped()) localStorage.removeItem("skipgc");
        else localStorage.setItem("skipgc", "t");
      } catch (e) { note.textContent = "This browser won’t let a site keep that setting."; return; }
      say();
    });
    say();
  }

  /* ---------- visits: GoatCounter, no cookies, nothing about who you are ---------- */
  if (!skipped()) {
    var gc = document.createElement("script");
    gc.async = true;
    gc.src = "https://gc.zgo.at/count.js";
    gc.setAttribute("data-goatcounter", "https://oliverneal04.goatcounter.com/count");
    document.head.appendChild(gc);
  }

  function count(path, title) {
    if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: path, title: title, event: true });
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a");
    var href = a && a.getAttribute("href");
    if (!href || href.charAt(0) === "#") return;
    if (a.dataset.game && !e.ctrlKey && !e.metaKey && !e.shiftKey) hand(a.dataset.game);
    if (/cv\.pdf$/i.test(href)) count("cv-download", "Downloaded " + href.split("/").pop());
    else if (/itch\.io\/./i.test(href)) count("play-itch", "Play: " + href.split("/").pop());
    else if (/github\.com\/OliverNealDev\/./i.test(href)) count("view-source", "Source on GitHub: " + href.split("/")[4]);
    else if (a.dataset.game) count("open-breakdown", "Opened " + a.dataset.game);
    else if (a.protocol === "mailto:") count("email", "Email address clicked");
  });
})();
