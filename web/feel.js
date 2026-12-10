/* KITWISE feel: the hand on the bench. Physics instead of fixed keyframes.
   - magnetic: the main buttons lean towards the pointer and their label leans further; let go, and a
     damped spring (stiffness 320, damping 20, integrated each frame) brings them back with a small overshoot;
   - tilt: cards under the pointer turn a few degrees on the same springs, with a light that follows it;
   - roll: the words of links and buttons roll up to a copy of themselves on hover;
   - the opening: once a visit, a short self-test count, then the page lifts like a curtain and the hero
     takes its place in order; on later pages the hero is choreographed without the count;
   - curtains: going to another view or page, a panel wipes up, the page changes under it, and it wipes away.
   Pointer effects only where the pointer is fine and can hover. Nothing moves under prefers-reduced-motion. */
(function () {
  "use strict";

  var root = document.documentElement;
  var reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var fine = !!(window.matchMedia && window.matchMedia("(hover: hover) and (pointer: fine)").matches);
  var STIFFNESS = 320, DAMPING = 20;
  var LABELS = { home: "KITWISE", check: "Camera bench", pc: "PC bench", how: "How it works", guide: "Guide",
    about: "About", legal: "Fine print" };
  var springs = [], raf = 0, last = 0, tiltCard = null;

  function $(id) {
    return document.getElementById(id);
  }

  function all(selector, scope) {
    return Array.prototype.slice.call((scope || document).querySelectorAll(selector));
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text != null) { node.textContent = text; }
    return node;
  }

  function clamp(value, low, high) {
    return Math.max(low, Math.min(high, value));
  }

  function pad(value, size) {
    var text = String(value);
    while (text.length < size) { text = "0" + text; }
    return text;
  }

  /* The same routes as app.js: which view a hash opens. */
  function routeOf(hash) {
    var match;
    if (/^#kit=/.test(hash) || hash === "#paste" || hash === "#/check") {
      return "check";
    }
    match = /^#\/(how|guide|about|legal)$/.exec(hash);
    return match ? match[1] : "home";
  }

  /* ------------------------------------------------------------ springs */
  function spring(apply) {
    return { x: 0, y: 0, vx: 0, vy: 0, tx: 0, ty: 0, live: false, apply: apply };
  }

  function pull(state, tx, ty) {
    state.tx = tx;
    state.ty = ty;
    if (!state.live) {
      state.live = true;
      springs.push(state);
    }
    if (!raf) {
      last = 0;
      raf = window.requestAnimationFrame(step);
    }
  }

  function step(now) {
    var dt = last ? Math.min(0.034, (now - last) / 1000) : 0.016;
    last = now;
    raf = 0;
    springs = springs.filter(function (s) {
      var rest;
      s.vx += (STIFFNESS * (s.tx - s.x) - DAMPING * s.vx) * dt;
      s.vy += (STIFFNESS * (s.ty - s.y) - DAMPING * s.vy) * dt;
      s.x += s.vx * dt;
      s.y += s.vy * dt;
      rest = Math.abs(s.tx - s.x) < 0.02 && Math.abs(s.ty - s.y) < 0.02 && Math.abs(s.vx) < 0.05 && Math.abs(s.vy) < 0.05;
      if (rest) {
        s.x = s.tx;
        s.y = s.ty;
        s.vx = 0;
        s.vy = 0;
        s.live = false;
      }
      s.apply(s.x, s.y);
      return !rest;
    });
    if (springs.length) {
      raf = window.requestAnimationFrame(step);
    }
  }

  /* ------------------------------------------------------------ magnetic buttons */
  function magnetic(node) {
    var label = node.querySelector(".cta-title, .roll");
    var box = null;
    var state = spring(function (x, y) {
      node.style.transform = x || y ? "translate3d(" + x.toFixed(2) + "px," + y.toFixed(2) + "px,0)" : "";
      if (label) {
        label.style.translate = x || y ? (x * 0.4).toFixed(2) + "px " + (y * 0.4).toFixed(2) + "px" : "";
      }
    });
    node.addEventListener("pointerenter", function () {
      var rect = node.getBoundingClientRect();
      box = { x: rect.left - state.x + rect.width / 2, y: rect.top - state.y + rect.height / 2, w: rect.width, h: rect.height };
    });
    node.addEventListener("pointermove", function (event) {
      if (!box) { return; }
      pull(state, clamp((event.clientX - box.x) * 0.3, -18, 18), clamp((event.clientY - box.y) * 0.42, -14, 14));
    });
    node.addEventListener("pointerleave", function () {
      box = null;
      pull(state, 0, 0);
    });
  }

  /* ------------------------------------------------------------ tilting cards */
  function tiltOf(card) {
    if (!card.__tilt) {
      card.__tilt = spring(function (x, y) {
        card.style.transform = x || y ? "perspective(900px) rotateX(" + y.toFixed(2) + "deg) rotateY(" + x.toFixed(2) + "deg)" : "";
      });
    }
    return card.__tilt;
  }

  function onTilt(event) {
    var card = event.target && event.target.closest ? event.target.closest("[data-tilt]") : null;
    var rect, nx, ny;
    if (card !== tiltCard) {
      if (tiltCard) { pull(tiltOf(tiltCard), 0, 0); }
      tiltCard = card;
    }
    if (!card) { return; }
    rect = card.getBoundingClientRect();
    nx = clamp((event.clientX - rect.left) / rect.width, 0, 1) - 0.5;
    ny = clamp((event.clientY - rect.top) / rect.height, 0, 1) - 0.5;
    pull(tiltOf(card), nx * 12, -ny * 10);
    card.style.setProperty("--gx", ((nx + 0.5) * 100).toFixed(1) + "%");
    card.style.setProperty("--gy", ((ny + 0.5) * 100).toFixed(1) + "%");
  }

  /* ------------------------------------------------------------ rolling words */
  function rollWords() {
    all(".nav-link, .nav-cta, .btn-xl, .site-footer nav a, .link-arrow, .cta-title").forEach(function (node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        var text = child.nodeType === 3 ? child.nodeValue.trim() : "";
        var roll, copy;
        if (!text) { return; }
        roll = el("span", "roll");
        copy = el("span", null, text);
        copy.setAttribute("aria-hidden", "true");
        roll.appendChild(el("span", null, text));
        roll.appendChild(copy);
        node.replaceChild(roll, child);
      });
    });
  }

  /* ------------------------------------------------------------ curtains */
  function cover(word, then) {
    var curtain = $("curtain");
    $("curtain-word").textContent = word;
    curtain.classList.remove("is-leaving");
    void curtain.offsetWidth;
    curtain.classList.add("is-covering");
    window.setTimeout(then, 540);
  }

  function uncover() {
    var curtain = $("curtain");
    curtain.classList.add("is-leaving");
    curtain.classList.remove("is-covering");
    root.classList.remove("is-curtained");
    window.setTimeout(function () { curtain.classList.remove("is-leaving"); }, 720);
  }

  function isPage(url) {
    return /\/(index\.html)?$/.test(url.pathname) || /\/pc(\.html)?$/.test(url.pathname);
  }

  function onLink(event) {
    var link = event.target && event.target.closest ? event.target.closest("a[href]") : null;
    var url, word, from, to;
    if (!link || event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey ||
        event.altKey || link.target || link.hasAttribute("download")) {
      return;
    }
    try {
      url = new URL(link.href, window.location.href);
    } catch (error) {
      return;
    }
    if (url.origin !== window.location.origin || !isPage(url)) {
      return;
    }
    if (url.pathname === window.location.pathname && url.search === window.location.search) {
      /* The same page: only a change of view gets a curtain; app.js does the rest. */
      if ((url.hash && !/^#(\/|kit=|paste$)/.test(url.hash)) || document.body.getAttribute("data-domain") === "pc") {
        return;
      }
      from = routeOf(String(window.location.hash || ""));
      to = routeOf(url.hash);
      if (from === to) {
        return;
      }
      event.preventDefault();
      cover(LABELS[to], function () {
        window.location.hash = url.hash || "#/";
        window.setTimeout(uncover, 90);
      });
      return;
    }
    event.preventDefault();
    word = /\/pc(\.html)?$/.test(url.pathname) ? LABELS.pc : LABELS[routeOf(url.hash)];
    try {
      window.sessionStorage.setItem("kitwise-curtain", word);
    } catch (error) {
      /* the next page simply opens without the curtain */
    }
    cover(word, function () { window.location.href = url.href; });
  }

  /* ------------------------------------------------------------ the opening */
  function count(done) {
    var num = $("intro-num");
    var bar = $("intro-bar");
    var begin = 0;
    function tick(now) {
      var p, e;
      begin = begin || now;
      p = clamp((now - begin) / 1100, 0, 1);
      e = p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
      num.textContent = pad(Math.round(e * 100), 3);
      bar.style.transform = "scaleX(" + e.toFixed(4) + ")";
      if (p < 1) {
        window.requestAnimationFrame(tick);
      } else {
        window.setTimeout(done, 180);
      }
    }
    window.requestAnimationFrame(tick);
  }

  function opening() {
    var intro = $("intro");
    if (root.classList.contains("is-intro") && intro) {
      count(function () {
        intro.classList.add("is-lifting");
        root.classList.add("is-ready");
        window.setTimeout(function () {
          root.classList.remove("is-intro");
          intro.classList.remove("is-lifting");
        }, 950);
      });
    } else if (root.classList.contains("is-curtained")) {
      $("curtain-word").textContent = root.getAttribute("data-curtain") || "KITWISE";
      window.setTimeout(function () {
        root.classList.add("is-ready");
        uncover();
      }, 140);
    } else {
      window.requestAnimationFrame(function () {
        window.requestAnimationFrame(function () { root.classList.add("is-ready"); });
      });
    }
  }

  function start() {
    rollWords();
    if (reduced) {
      root.classList.add("is-ready");
      return;
    }
    opening();
    document.addEventListener("click", onLink);
    window.addEventListener("pageshow", function (event) {
      if (event.persisted) {
        $("curtain").classList.remove("is-covering", "is-leaving");
        root.classList.remove("is-curtained");
      }
    });
    if (fine) {
      all(".magnetic").forEach(magnetic);
      document.addEventListener("pointermove", onTilt, { passive: true });
      document.addEventListener("pointerleave", function () {
        if (tiltCard) { pull(tiltOf(tiltCard), 0, 0); }
        tiltCard = null;
      });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
}());
