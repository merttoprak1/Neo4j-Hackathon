/* KITWISE stage: the scroll engine. One passive scroll listener and one requestAnimationFrame loop that
   runs only while something moves. Each frame reads every position first, then writes transform, opacity
   and a few custom properties; nothing it writes changes the layout.
   - scenes: the [data-scene] section in the middle of the screen sets html[data-scene] (ink, paper or
     signal) and the colours cross over;
   - the HUD: reading progress (bar, rail, percent) and the chapter you are in, "03 / 06 Pipeline";
   - pinned chapters on wide screens: the hero kit comes apart, the live report grows into place, the
     pipeline runs sideways, and the four answers stack (their scroll progress is eased, so it has weight);
   - parallax: [data-depth] layers move against their section; [data-fill] bars fill as they come up;
   - reveals, split headings and rolling counters start when they enter the screen;
   - on the checkers: the bench counter rolls to the nodes a kit touches, the parts take the status of
     their checks and the TESTED stamp comes down.
   Under prefers-reduced-motion nothing is pinned or eased and everything shows in its final place. */
(function () {
  "use strict";

  var root = document.documentElement;
  var reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var wide = window.matchMedia ? window.matchMedia("(min-width: 900px) and (min-height: 620px)") : null;
  var PARTS = {
    lens: ["lens", "adapter"], battery: ["battery"], charging: ["charger"], memory_card: ["card"],
    processor: ["cpu"], memory: ["ram"], graphics: ["gpu"], storage: ["storage"], cooling: ["cooler"],
    "case": ["case"], power: ["psu"]
  };
  var STRIP = "0\n1\n2\n3\n4\n5\n6\n7\n8\n9\n0\n1\n2\n3\n4\n5\n6\n7\n8\n9\n0";
  var HERO_X = [-7, 6, -4];
  var pinned = false, raf = 0, last = 0, topbarH = 66;
  var hero = null, live = null, track = null, stack = null;
  var scenes = [], chapters = [], depths = [], fills = [];
  var eased = {}, hudText = {}, sceneNow = null, shownReport = null;
  var odoWatch = null, revealWatch = null;

  function all(selector, scope) {
    return Array.prototype.slice.call((scope || document).querySelectorAll(selector));
  }

  function clamp(value, low, high) {
    return Math.max(low, Math.min(high, value));
  }

  function easeOut(t) {
    return 1 - Math.pow(1 - t, 3);
  }

  function shown(node) {
    return !!node && node.getClientRects().length > 0;
  }

  function pad(value, size) {
    var text = String(value);
    while (text.length < size) { text = "0" + text; }
    return text;
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text != null) { node.textContent = text; }
    return node;
  }

  function num(node, name) {
    return Number(node.getAttribute("data-" + name)) || 0;
  }

  /* Ease a scroll progress towards its target; reports whether it still moves. */
  function ease(name, target, dt) {
    var state = eased[name] || (eased[name] = { v: target });
    if (reduced) { state.v = target; return state; }
    state.v += (target - state.v) * (1 - Math.pow(0.84, dt * 60));
    if (Math.abs(target - state.v) < 0.0004) { state.v = target; }
    state.moving = state.v !== target;
    return state;
  }

  function setText(id, text) {
    var node;
    if (hudText[id] === text) { return; }
    hudText[id] = text;
    node = document.getElementById(id);
    if (node) { node.textContent = text; }
  }

  /* ------------------------------------------------------------ counters */
  function formatCount(text) {
    return /^\d{4,}$/.test(text) ? Number(text).toLocaleString("en-US") : text;
  }

  /* Rebuild a number as reels, one per digit; they spin through ten and stop on it, left to right. */
  function setOdo(node, value) {
    var text = formatCount(String(value).trim());
    var face = el("span", "odo");
    var count = (text.match(/\d/g) || []).length;
    var index = 0;
    if (!text || (node.__odo === text && node.querySelector(".odo"))) { return; }
    node.__odo = text;
    face.setAttribute("aria-hidden", "true");
    text.split("").forEach(function (ch) {
      var cell, strip;
      if (!/\d/.test(ch)) {
        face.appendChild(el("span", "odo-sym", ch));
        return;
      }
      cell = el("span", "odo-cell");
      strip = el("span", "odo-strip", STRIP);
      strip.style.setProperty("--to", String(10 + Number(ch)));
      strip.style.setProperty("--odo-d", (index * 70) + "ms");
      strip.style.setProperty("--odo-t", (950 + index * 170 + (count > 4 ? 0 : 120)) + "ms");
      index += 1;
      cell.appendChild(strip);
      face.appendChild(cell);
    });
    node.textContent = "";
    node.appendChild(el("span", "visually-hidden", text));
    node.appendChild(face);
    if (odoWatch) {
      odoWatch.observe(face);
    } else {
      face.classList.add("is-rolled");
    }
  }

  /* app.js writes plain numbers into some counters (the graph sizes); turn them back into reels. */
  function keepOdo(node) {
    setOdo(node, node.textContent);
    new MutationObserver(function () {
      if (!node.querySelector(".odo")) { setOdo(node, node.textContent); }
    }).observe(node, { childList: true });
  }

  /* ------------------------------------------------------------ reveals */
  function reveal(node) {
    if (revealWatch) { revealWatch.observe(node); } else { node.classList.add("is-in"); }
  }

  function splitHeadings() {
    all("[data-split]:not(.split)").forEach(function (node) {
      var words = node.textContent.trim().split(/\s+/);
      node.textContent = "";
      words.forEach(function (word, i) {
        var outer = el("span", "w");
        var inner = el("span", null, word);
        inner.style.setProperty("--i", String(i));
        outer.appendChild(inner);
        if (i) { node.appendChild(document.createTextNode(" ")); }
        node.appendChild(outer);
      });
      node.classList.add("split");
      reveal(node);
    });
  }

  function markReveals() {
    var targets = all(".page-section, .pipe-step, .page-body > .callout, .info-card, .guide-steps .step, .legal-section, " +
      ".faq details, .metric, .duo-card, .tech-grid li, .footer-grid > *, .cta-row, .empty-state");
    all(".footer-mark").forEach(reveal);
    targets.forEach(function (node) {
      var parent = node.parentElement;
      var index = targets.filter(function (other) { return other.parentElement === parent; }).indexOf(node);
      node.setAttribute("data-reveal", "");
      node.style.setProperty("--rd", (Math.min(index, 5) * 0.08).toFixed(2) + "s");
      reveal(node);
    });
  }

  /* ------------------------------------------------------------ layout */
  function setup() {
    var node = document.querySelector(".scene-hero");
    if (node) {
      hero = { section: node, lines: all(".mega .ln > span", node), parts: all(".xp", node), labels: all(".xc", node) };
    }
    node = document.querySelector(".scene-live");
    if (node) {
      live = { section: node, pin: node.querySelector(".pin"), stage: node.querySelector(".live-stage"),
        card: node.querySelector(".live-card"), rows: all(".marquee-row", node), fit: 1 };
    }
    node = document.querySelector(".scene-track");
    if (node) {
      track = { section: node, pin: node.querySelector(".pin"), list: document.getElementById("track"),
        meter: node.querySelector(".track-meter i"), dist: 0 };
      track.cards = all(".track-card", track.list);
    }
    node = document.getElementById("stack");
    if (node) {
      stack = { cards: all(".stack-card", node) };
      stack.cards.forEach(function (card, i) {
        card.style.setProperty("--i", String(i));
        card.__face = card.querySelector(".stack-face");
      });
    }
    scenes = all("[data-scene]");
    depths = all("[data-depth]");
    fills = all("[data-fill]");
  }

  function startOf(scene) {
    var rect = scene.section.getBoundingClientRect();
    var pinH = window.innerHeight - topbarH;
    scene.start = rect.top + window.scrollY - topbarH;
    scene.len = Math.max(1, rect.height - pinH);
  }

  function clearInline(nodes, props) {
    nodes.forEach(function (node) { props.forEach(function (prop) { node.style[prop] = ""; }); });
  }

  function measure() {
    var bar = document.getElementById("topbar");
    topbarH = bar ? bar.offsetHeight : 66;
    chapters = all("[data-chapter], .page-section, .legal-section").filter(function (node) {
      return !node.closest("[hidden]");
    });
    pinned = !reduced && !!wide && wide.matches;
    root.classList.toggle("can-pin", pinned);
    if (track && track.cards.length) {
      track.list.style.transform = "";
      track.dist = 0;
      track.section.style.height = "";
      if (pinned && shown(track.section)) {
        track.dist = Math.max(0, Math.round(track.cards[track.cards.length - 1].getBoundingClientRect().right + 14 -
          (root.clientWidth - (parseFloat(window.getComputedStyle(track.pin).paddingRight) || 0))));
        track.section.style.height = (window.innerHeight - topbarH + track.dist) + "px";
      }
    }
    if (live && live.card) {
      live.fit = pinned ? clamp((live.pin.clientHeight - live.stage.offsetTop - 30) / Math.max(1, live.card.offsetHeight), 0.5, 1) : 1;
    }
    [hero, live, track].forEach(function (scene) {
      if (scene && shown(scene.section)) { startOf(scene); }
    });
    if (!pinned) {
      if (hero) { clearInline(hero.lines, ["translate"]); clearInline(hero.parts.concat(hero.labels), ["transform", "opacity"]); }
      if (live && live.card) { clearInline([live.card], ["transform"]); }
    }
    kick();
  }

  var measureTimer = 0;
  function measureSoon() {
    window.clearTimeout(measureTimer);
    measureTimer = window.setTimeout(measure, 80);
  }

  /* ------------------------------------------------------------ the frame */
  function readScene(vh) {
    var found = null;
    scenes.forEach(function (node) {
      var rect;
      if (found || !shown(node)) { return; }
      rect = node.getBoundingClientRect();
      if (rect.top <= vh * 0.5 && rect.bottom > vh * 0.5) { found = node.getAttribute("data-scene"); }
    });
    return found;
  }

  function readChapter(vh) {
    var list = chapters.filter(shown);
    var index = 0;
    var zero;
    if (!list.length) { return null; }
    list.forEach(function (node, i) {
      if (node.getBoundingClientRect().top <= vh * 0.55) { index = i; }
    });
    zero = list[0].hasAttribute("data-zero") ? 0 : 1;
    return {
      no: pad(index + zero, 2),
      total: pad(list.length - 1 + zero, 2),
      name: list[index].getAttribute("data-chapter") || ((list[index].querySelector("h2") || {}).textContent || "")
    };
  }

  function writeHero(p) {
    var apart = Math.min(1, p * 1.25);
    hero.lines.forEach(function (line, i) {
      line.style.translate = (HERO_X[i % HERO_X.length] * p).toFixed(2) + "vw 0";
    });
    hero.parts.forEach(function (part) {
      var k = 1 - easeOut(apart);
      part.style.transform = "translate(" + (num(part, "x") * k).toFixed(1) + "px," + (num(part, "y") * k).toFixed(1) +
        "px) rotate(" + (num(part, "r") * k).toFixed(2) + "deg)";
    });
    hero.labels.forEach(function (label, i) {
      label.style.opacity = clamp((p - 0.26 - i * 0.055) / 0.12, 0, 1).toFixed(3);
    });
  }

  function writeLive(p) {
    var e = easeOut(clamp(p / 0.55, 0, 1));
    if (pinned) {
      live.card.style.transform = "translate3d(0," + ((1 - e) * 12).toFixed(2) + "vh,0) scale(" +
        ((0.7 + 0.3 * e) * live.fit).toFixed(4) + ") rotate(" + (-5 * (1 - e)).toFixed(2) + "deg)";
    }
    live.rows.forEach(function (row, i) {
      row.style.transform = "translate3d(" + (i ? -38 + p * 30 : -p * 30).toFixed(2) + "%,0,0)";
    });
  }

  function writeStack(vh) {
    var tops = stack.cards.map(function (card) { return card.getBoundingClientRect().top; });
    var height = stack.cards[0].offsetHeight || 1;
    var cover = stack.cards.map(function (card, i) {
      var rest = topbarH + vh * 0.03 + i * 28;
      return i ? clamp(1 - (tops[i] - rest) / height, 0, 1) : 0;
    });
    stack.cards.forEach(function (card, i) {
      var depth = 0;
      var j;
      for (j = i + 1; j < cover.length; j += 1) { depth += cover[j]; }
      card.style.transform = depth ? "scale(" + (1 - 0.045 * depth).toFixed(4) + ")" : "";
      if (card.__face) { card.__face.style.setProperty("--dim", Math.min(0.42, 0.15 * depth).toFixed(3)); }
    });
  }

  function frame(now) {
    var dt = last ? clamp((now - last) / 1000, 0.001, 0.05) : 0.016;
    var vh = window.innerHeight;
    var y = window.scrollY;
    var range = root.scrollHeight - vh;
    var pct = range > 0 ? clamp(y / range, 0, 1) : 0;
    var moving = false;
    var box;
    var scene = readScene(vh);
    var chapter = readChapter(vh);
    var state;
    raf = 0;
    last = now;

    if (scene !== sceneNow) {
      sceneNow = scene;
      if (scene) { root.setAttribute("data-scene", scene); } else { root.removeAttribute("data-scene"); }
    }
    document.getElementById("hud-bar").style.transform = "scaleX(" + pct.toFixed(4) + ")";
    document.getElementById("hud-fill").style.transform = "scaleY(" + pct.toFixed(4) + ")";
    setText("hud-pct", pad(Math.round(pct * 100), 3));
    if (chapter) {
      setText("hud-no", chapter.no);
      setText("hud-total", chapter.total);
      setText("hud-name", chapter.name);
    }

    if (hero && pinned && shown(hero.section)) {
      state = ease("hero", clamp((y - hero.start) / hero.len, 0, 1), dt);
      moving = moving || state.moving;
      writeHero(state.v);
    }
    if (live && !reduced && shown(live.section)) {
      if (pinned) {
        state = ease("live", clamp((y - live.start) / live.len, 0, 1), dt);
      } else {
        box = live.section.getBoundingClientRect();
        state = ease("live", clamp((vh - box.top) / (vh + box.height), 0, 1), dt);
      }
      moving = moving || state.moving;
      writeLive(state.v);
    }
    if (track && pinned && track.dist && shown(track.section)) {
      state = ease("track", clamp((y - track.start) / track.len, 0, 1), dt);
      moving = moving || state.moving;
      track.list.style.transform = "translate3d(" + (-state.v * track.dist).toFixed(1) + "px,0,0)";
      if (track.meter) { track.meter.style.transform = "scaleX(" + state.v.toFixed(4) + ")"; }
    }
    if (stack && !reduced && shown(stack.cards[0])) {
      writeStack(vh);
    }
    depths.forEach(function (node) {
      var box = node.parentElement.getBoundingClientRect();
      if (reduced || box.bottom < -200 || box.top > vh + 200) { return; }
      node.style.transform = "translate3d(0," + (-(box.top + box.height / 2 - vh / 2) * num(node, "depth")).toFixed(1) + "px,0)";
    });
    fills.forEach(function (node) {
      var box = node.getBoundingClientRect();
      var fill = reduced ? 1 : clamp((vh * 0.96 - box.top) / (vh * 0.5), 0, 1);
      if (node.__fill !== fill && box.bottom > 0 && box.top < vh * 1.2) {
        node.__fill = fill;
        node.style.setProperty("--fill", fill.toFixed(3));
      }
    });
    if (moving) { kick(); }
  }

  function kick() {
    if (!raf) { raf = window.requestAnimationFrame(frame); }
  }

  /* ------------------------------------------------------------ the checkers */
  /* The tag behind each part label is as long as its text. */
  function fitTags() {
    all(".bp-tag").forEach(function (tag) {
      var text = tag.querySelector("text");
      var rect = tag.querySelector("rect");
      if (text && rect && text.getComputedTextLength) {
        rect.setAttribute("width", String(Math.ceil(text.getComputedTextLength() + 28)));
      }
    });
  }

  function storeNodes() {
    var text = (document.getElementById("store-badge-text") || {}).textContent || "";
    var match = text.replace(/,/g, "").match(/(\d+)\s*nodes/);
    return match ? Number(match[1]) : null;
  }

  function showReport() {
    var bench = document.getElementById("bench-hero");
    var verdict = document.getElementById("verdict");
    var count = (document.getElementById("graph-count") || {}).textContent || "";
    var match = count.replace(/,/g, "").match(/(\d+)\s*nodes/);
    var channels = verdict ? all(".ch[data-requirement]", verdict) : [];
    var key = channels.map(function (ch) { return ch.className + ch.getAttribute("data-requirement"); }).join("|") + count;
    all(".plate-cell dd", verdict || document).forEach(function (cell) { setOdo(cell, cell.textContent); });
    if (!bench || !channels.length || key === shownReport) { return; }
    shownReport = key;
    all(".bp[data-part]", bench).forEach(function (part) { part.setAttribute("class", "bp"); });
    channels.forEach(function (ch) {
      var status = (ch.className.match(/st-(\w+)/) || [])[1] || "";
      (PARTS[ch.getAttribute("data-requirement")] || []).forEach(function (name) {
        var part = bench.querySelector('.bp[data-part="' + name + '"]');
        if (part) { part.setAttribute("class", "bp st-" + status); }
      });
    });
    bench.classList.add("has-report");
    if (match) {
      setOdo(document.getElementById("bench-num"), match[1]);
      document.getElementById("bench-label").textContent = "nodes this kit touches · of " +
        (storeNodes() ? formatCount(String(storeNodes())) : "the") + " in the graph";
    }
    bench.classList.remove("is-stamping");
    void bench.offsetWidth;
    bench.classList.add("is-stamping");
    measureSoon();
  }

  function watchCheckers() {
    var verdict = document.getElementById("verdict");
    var preview = document.getElementById("home-preview");
    var badge = document.getElementById("store-badge-text");
    var benchNum = document.getElementById("bench-num");
    if (benchNum) { setOdo(benchNum, benchNum.textContent); }
    if (verdict) {
      new MutationObserver(function () { window.setTimeout(showReport, 0); }).observe(verdict, { childList: true });
    }
    if (preview) {
      new MutationObserver(function () {
        all(".pv-stat strong", preview).forEach(function (cell) { setOdo(cell, cell.textContent); });
        measureSoon();
      }).observe(preview, { childList: true });
    }
    if (badge && benchNum) {
      new MutationObserver(function () {
        var bench = document.getElementById("bench-hero");
        if (storeNodes() && bench && !bench.classList.contains("has-report")) { setOdo(benchNum, storeNodes()); }
      }).observe(badge, { childList: true, characterData: true, subtree: true });
    }
  }

  /* ------------------------------------------------------------ start */
  function start() {
    root.classList.add("kinetic");
    if ("IntersectionObserver" in window) {
      odoWatch = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) { return; }
          odoWatch.unobserve(entry.target);
          window.requestAnimationFrame(function () { entry.target.classList.add("is-rolled"); });
        });
      }, { threshold: 0.3 });
      revealWatch = new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          if (!entry.isIntersecting) { return; }
          revealWatch.unobserve(entry.target);
          entry.target.classList.add("is-in");
        });
      }, { rootMargin: "0px 0px -9% 0px", threshold: 0 });
    }
    setup();
    splitHeadings();
    markReveals();
    all("[data-odo]").forEach(keepOdo);
    watchCheckers();
    fitTags();
    measure();
    window.addEventListener("scroll", kick, { passive: true });
    window.addEventListener("resize", measureSoon);
    window.addEventListener("hashchange", function () { window.setTimeout(measure, 60); });
    if (wide && wide.addEventListener) { wide.addEventListener("change", measure); }
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () { fitTags(); measure(); });
    }
    new MutationObserver(measureSoon).observe(document.getElementById("main") || document.body,
      { subtree: true, attributes: true, attributeFilter: ["hidden"] });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
}());
