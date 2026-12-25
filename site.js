/* oliverneal.dev
   Plays the films that are on screen, stops them when asked, and counts visits without cookies.
   With this script missing every page still works: the films are still pictures.
   build.py writes it into each page, leaving out the parts between marks that a page has no use for. */

/*<carry>*/
/* Opening a game keeps its film running: the page being left hands over the moment it had reached and a picture of it,
   and the page being opened shows that picture until its own copy of the film is ready to go on from there. */
(function () {
  function take() {
    var held = null;
    try { held = JSON.parse(sessionStorage.getItem("carry")); sessionStorage.removeItem("carry"); } catch (e) {}
    if (!held || Date.now() - held.at > 8000) return;
    var to = document.querySelector('.hero [data-film="' + held.film + '"]');
    if (!to) return;
    var still = new Image();
    still.alt = ""; still.className = "held"; still.decoding = "sync"; still.src = held.shot;
    to.appendChild(still);
    to.from = held.time;
  }
  /* A page made ready before it was asked for has nothing to take until it's opened. */
  if (document.prerendering) document.addEventListener("prerenderingchange", take, { once: true });
  else take();
})();
/*</carry>*/

/*<films>*/
(function () {
  "use strict";
  var KEY = "motion";
  var calm = matchMedia("(prefers-reduced-motion: reduce)");
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  var thrifty = navigator.connection && navigator.connection.saveData;
  var moving = saved ? saved === "on" : !calm.matches && !thrifty;
  var frames = [].slice.call(document.querySelectorAll("[data-film]"));

  /* AV1 is the smallest, HEVC the next, and H.264 plays anywhere. Use the first that this machine says it can play smoothly. */
  var kind = "mp4", ends = { av1: ".av1.mp4", hevc: ".hevc.mp4", mp4: ".mp4" };
  function can(codec) {
    return navigator.mediaCapabilities.decodingInfo({ type: "file", video: {
      contentType: 'video/mp4; codecs="' + codec + '"', width: 1600, height: 1232, bitrate: 1500000, framerate: 60
    } }).then(function (c) { return c.supported && c.smooth; }, function () { return false; });
  }
  var pieces = window.MediaSource && MediaSource.isTypeSupported && MediaSource.isTypeSupported('video/mp4; codecs="av01.0.12M.10"');
  var ready = Promise.resolve();
  if (navigator.mediaCapabilities && navigator.mediaCapabilities.decodingInfo) {
    ready = can("av01.0.12M.10").then(function (yes) {
      if (yes && pieces) kind = "av1";
      else return can("hvc1.2.4.L153.B0").then(function (yes) { if (yes) kind = "hevc"; });
    });
  }

  /* The smallest file that still fills the frame. A width with a + is only for a frame it covers completely,
     and one with an x is no smaller as HEVC, so it's H.264. */
  function source(el) {
    var box = el.getBoundingClientRect(), dpr = Math.min(window.devicePixelRatio || 1, 2), film = el.classList.contains("film");
    var img = el.querySelector("img"), shape = img ? img.getAttribute("width") / img.getAttribute("height") : 1.6;
    var need = (film ? Math.max(box.width, box.height * 1.6) : box.width) * dpr * 0.8;
    var full = (film ? Math.max(box.width, box.height * shape) : box.width) * dpr;
    var as = el.dataset[kind] && !el.plain ? kind : "mp4", sizes = el.dataset[as].split(" "), pick;
    for (var i = 0; i < sizes.length; i++) {
      pick = parseInt(sizes[i], 10);
      if (pick >= (sizes[i].slice(-1) === "+" ? full : need)) break;
    }
    if (sizes[Math.min(i, sizes.length - 1)].slice(-1) === "x") as = "mp4";
    return el.dataset.film + "-" + pick + ends[as] + "?v=" + el.dataset.v;
  }

  /* The longer films are cut into one-second pieces, with a list of them at the front of the file. Each is fetched a few seconds
     ahead of being shown and no further, so passing a half-minute film doesn't cost all of it. At the end it carries on from the start. */
  function feed(v, el, url) {
    var ms = new MediaSource(), sb, list = [], queue = [], long = 0, file = 0, at = 0, laps = 0, lead = 5, busy = true, from = el.from || 0;

    /* Fetches part of the file, handing it over as it arrives. */
    function get(a, b, take) {
      return fetch(url, { headers: { Range: "bytes=" + a + "-" + b } }).then(function (r) {
        if (r.status !== 206) throw 0;
        var body = r.body.getReader();
        return (function next() {
          return body.read().then(function (part) { if (!part.done) { take(part.value); return next(); } });
        })();
      });
    }
    /* Anything wrong, and this film goes on as an ordinary file. */
    function lose() {
      if (!el.feed) return;
      el.feed = null; el.plain = true;
      if (long && v.currentTime) el.from = v.currentTime % long;
      whole(v, el);
    }
    function add(data) { queue.push(data); at += data.length; flow(); }
    function flow() {
      if (!el.feed || sb.updating) return;
      try { if (queue.length) sb.appendBuffer(queue.shift()); else more(); } catch (e) { lose(); }
    }

    /* The list: where each piece begins, in bytes and in seconds. Gives back where the first one is. */
    function read(data) {
      var d = new DataView(data.buffer, data.byteOffset, data.length), p = 0, n, q, scale;
      while (d.getUint32(p + 4) !== 0x73696478) p += d.getUint32(p);   /* "sidx" */
      file = p + d.getUint32(p); scale = d.getUint32(p + 16);
      q = p + (d.getUint8(p + 8) ? 36 : 28); n = d.getUint16(q + 2);
      for (q += 4; n--; q += 12) {
        list.push({ at: file, t: long });
        file += d.getUint32(q) & 0x7fffffff; long += d.getUint32(q + 4) / scale;
      }
      el.lasts = long;
      return list[0].at;
    }

    function more() {
      if (busy || !el.feed || v.paused || sb.updating || queue.length) return;
      var b = sb.buffered, any = b.length, end = any ? b.end(any - 1) : from, now = any ? v.currentTime : from;
      if (any && now - b.start(0) > 12) return sb.remove(0, now - 6);
      if (end - now > lead) return;
      if (at >= file) { laps++; at = list[0].at; sb.timestampOffset = laps * long; }
      var to = file, want = end - laps * long + 2;
      for (var i = 0; i < list.length; i++) if (list[i].at > at && list[i].t >= want) { to = list[i].at; break; }
      busy = true;
      get(at, to - 1, add).then(function () { busy = false; flow(); }).catch(lose);
    }
    el.feed = more;

    ms.addEventListener("sourceopen", function () {
      if (sb) return;
      try { sb = ms.addSourceBuffer('video/mp4; codecs="av01.0.12M.10"'); } catch (e) { return lose(); }
      sb.addEventListener("updateend", flow);
      sb.addEventListener("error", lose);
      v.addEventListener("timeupdate", more);
      if (from) v.addEventListener("loadedmetadata", function () { v.currentTime = from; }, { once: true });
      v.addEventListener("waiting", function () { if (v.currentTime > from + 1) lead = 12; more(); });   /* a slow line: keep more in hand */
      /* The list first, then the film: from its start, or from the last whole picture before the moment being carried on from. Those come every five seconds. */
      var head = new Uint8Array(0);
      function open(part) {
        if (list.length) return from || add(part.subarray(0, file - at));
        var all = new Uint8Array(head.length + part.length);
        all.set(head); all.set(part, head.length); head = all;
        if (head.length < 4096) return;
        var first = read(head);
        ms.duration = 1e6;   /* it goes round for as long as it's watched */
        add(head.subarray(0, from ? first : file));
        if (from) at = list[Math.min(Math.floor(from / 5) * 5, list.length - 1)].at;
      }
      get(0, from ? 4095 : parseInt(url.split("-").pop(), 10) * 220, open).then(function () { busy = false; flow(); }).catch(lose);
    });
    v.src = URL.createObjectURL(ms);
  }
  function whole(v, el) {
    v.src = source(el);
    if (el.from) v.currentTime = el.from;
    if (moving && (seen.get(el) || 0) > 0.2) v.play().catch(function () {});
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
      v.addEventListener("error", function () {   /* said it could play it, and couldn't */
        if (kind === "mp4") return;
        kind = "mp4"; el.feed = null; whole(v, el);
      });
      if (kind === "av1" && el.dataset.pieces !== undefined) feed(v, el, source(el));
      else whole(v, el);
      el.appendChild(v);
    }
    var p = v.paused && v.play();
    if (p) p.catch(function () {});
    if (el.feed) el.feed();
  }
  function stop(el) {
    var v = el.querySelector("video");
    if (v && !v.paused) v.pause();
  }

  var seen = new Map(), wait = 0;
  function settle() {
    wait = 0;
    frames.forEach(function (el) {
      if (moving && (seen.get(el) || 0) > 0.2 && !document.hidden) play(el); else stop(el);
    });
  }
  if ("IntersectionObserver" in window && frames.length) {
    var begun = false;
    var watch = new IntersectionObserver(function (list) {
      list.forEach(function (e) { seen.set(e.target, e.intersectionRatio); });
      /* A film that only flies past in a fast scroll is never fetched. */
      if (!begun) { begun = true; settle(); }
      else if (!wait) wait = setTimeout(settle, 80);
    }, { threshold: [0, 0.2, 0.5] });
    /* The opening picture comes before any film. */
    var first = document.querySelector(".hero [data-film] img");
    if (first && !first.complete) ready = Promise.all([ready, new Promise(function (go) {
      first.addEventListener("load", go); first.addEventListener("error", go); setTimeout(go, 4000);
    })]);
    ready.then(function () { frames.forEach(function (el) { watch.observe(el); }); });
    document.addEventListener("visibilitychange", settle);
    window.addEventListener("pageshow", function (e) { if (e.persisted) settle(); });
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

  /* Hand the film over to the page being opened. */
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a[data-game]");
    if (!a || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var el = document.querySelector('[data-film][data-game="' + a.dataset.game + '"]'), v = el && el.querySelector("video.on");
    if (!v || !(seen.get(el) > 0)) return;
    try {
      var c = document.createElement("canvas");
      c.width = Math.min(v.videoWidth, 1280); c.height = Math.round(c.width * v.videoHeight / v.videoWidth);
      c.getContext("2d").drawImage(v, 0, 0, c.width, c.height);
      sessionStorage.setItem("carry", JSON.stringify({ film: el.dataset.film, time: v.currentTime % (el.lasts || 1e9), shot: c.toDataURL("image/jpeg", 0.9), at: Date.now() }));
    } catch (e) {}
  });
})();
/*</films>*/

(function () {
  "use strict";

  /* ---------- the next page, made ready as a link is reached for ----------
     Chrome and Edge draw it ahead of time, or fetch it if the machine is short of room. Elsewhere it's fetched, so it only has to be drawn.
     The rules go in from here and not in the page, because Safari's engine reads them too and can crash on them. */
  if ("prerendering" in document) {
    var any = [{ where: { and: [{ href_matches: "/*.html" }, { not: { selector_matches: "[href^='#']" } }] }, eagerness: "moderate" }];
    var rules = document.createElement("script");
    rules.type = "speculationrules";
    rules.textContent = JSON.stringify({ prerender: any, prefetch: any });
    document.head.appendChild(rules);
  } else {
    var had = {};
    var reach = function (e) {
      var a = e.target.closest && e.target.closest("a[href]");
      if (!a || a.origin !== location.origin || !/(\/|\.html)$/.test(a.pathname) || a.pathname === location.pathname || had[a.pathname]) return;
      had[a.pathname] = 1;
      fetch(a.pathname).catch(function () {});
    };
    document.addEventListener("mouseover", reach, { passive: true });
    document.addEventListener("touchstart", reach, { passive: true });
  }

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

  /* ---------- visits: GoatCounter, no cookies, nothing about who you are ----------
     Only once the page is up, and only if it was really opened: a page made ready in advance isn't a visit yet. */
  function visit() {
    if (skipped()) return;
    var gc = document.createElement("script");
    gc.async = true;
    gc.src = "https://gc.zgo.at/count.js";
    gc.setAttribute("data-goatcounter", "https://oliverneal04.goatcounter.com/count");
    document.head.appendChild(gc);
  }
  function up() {
    if (document.readyState === "complete") setTimeout(visit, 0);
    else window.addEventListener("load", function () { setTimeout(visit, 0); });
  }
  if (document.prerendering) document.addEventListener("prerenderingchange", up, { once: true });
  else up();

  function count(path, title) {
    if (window.goatcounter && window.goatcounter.count) window.goatcounter.count({ path: path, title: title, event: true });
  }
  document.addEventListener("click", function (e) {
    var a = e.target.closest && e.target.closest("a");
    var href = a && a.getAttribute("href");
    if (!href || href.charAt(0) === "#") return;
    if (/cv\.pdf$/i.test(href)) count("cv-download", "Downloaded " + href.split("/").pop());
    else if (/itch\.io\/[^#]+$/i.test(href)) count("play-itch", "Play: " + href.split("/").pop());
    else if (/github\.com\/OliverNealDev\/./i.test(href)) count("view-source", "Source on GitHub: " + href.split("/")[4]);
    else if (a.dataset.game) count("open-breakdown", "Opened " + a.dataset.game);
    else if (a.protocol === "mailto:") count("email", "Email address clicked");
  });
})();
