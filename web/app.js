/* KITWISE page. Every request stays on this origin. The graph decides; this file only shows it. */
(function () {
  "use strict";

  var EXAMPLE_LISTINGS = [
    "Canon EOS R6 body, battery and charger included, $1,100",
    "Canon RF 50mm f/1.8 STM $140",
    "SanDisk Extreme PRO 128GB SDXC $20"
  ];
  var REQ_LABELS = { lens: "Lens", battery: "Battery", charging: "Charging", memory_card: "Memory card" };
  var REQ_ICONS = { lens: "lens", battery: "battery", charging: "plug", memory_card: "card" };
  var KIND_LABELS = {
    body: "Body", lens: "Lens", adapter: "Adapter", battery: "Battery",
    charger: "Charger", memory_card: "MemoryCard"
  };
  var KIND_WORDS = {
    body: "body", lens: "lens", adapter: "adapter", battery: "battery",
    charger: "charger", memory_card: "memory card"
  };
  var KIND_ICONS = {
    body: "camera", lens: "lens", adapter: "link", battery: "battery",
    charger: "plug", memory_card: "card"
  };
  /* Line drawings in the page's sprite (#d-...), one per kind of part. */
  var KIND_DRAWINGS = {
    body: "body", lens: "lens", adapter: "adapter", battery: "battery",
    charger: "charger", memory_card: "card"
  };
  var STATUS = {
    OK: { icon: "check-circle", word: "OK" },
    WARN: { icon: "alert", word: "Warning" },
    MISSING: { icon: "x-circle", word: "Missing" },
    UNKNOWN: { icon: "help", word: "Unknown" }
  };
  var VERDICT_ICONS = { READY: "check-circle", NEEDS_PARTS: "wrench", UNKNOWN: "help", NO_BODY: "camera" };
  var VERDICT_WORDS = { READY: "Ready", NEEDS_PARTS: "Needs parts", UNKNOWN: "Unknown", NO_BODY: "No body" };
  var OUTCOMES = {
    fits: { word: "Fits", tone: "yes", icon: "check" },
    fits_with_kit_adapter: { word: "Fits with your adapter", tone: "yes", icon: "check" },
    needs_adapter: { word: "Needs an adapter", tone: "maybe", icon: "link" },
    incompatible: { word: "Won't fit", tone: "no", icon: "x" },
    is_a_body: { word: "Is a body", tone: "no", icon: "camera" }
  };
  var CAVEAT_TAGS = {
    crop_mode: "Crop mode",
    af_limited: "Limited autofocus",
    manual_focus_only: "Manual focus only",
    af_p_limited: "AF-P: limited",
    limited_battery: "Limited camera functions"
  };
  var PARSER_LABELS = { rules: "Rules", gemini: "Gemini" };
  var LINK_ONLY_MESSAGE = "Paste the listing's text (title and description), not its link — KITWISE works offline.";
  var OFFLINE_MESSAGE = "Can't reach the local KITWISE server. Is python -m kitwise serve still running?";
  var EMPTY_GRAPH = { nodes: [], edges: [] };
  var THEME_KEY = "kitwise-theme";
  var BUSY_DELAY_MS = 150;
  var SVG_NS = document.querySelector(".icon-sprite").namespaceURI;
  var VIEW_TITLES = {
    home: "KITWISE · Check used camera kits and PC builds before you buy",
    check: "Check a kit · KITWISE",
    how: "How it works · KITWISE",
    about: "About · KITWISE",
    legal: "Disclaimer & privacy · KITWISE",
    guide: "Guide · KITWISE"
  };

  var state = {
    cards: [],
    nextId: 1,
    parser: "rules",
    report: null,
    reportGen: 0,
    parsed: null,
    mode: "kit",
    selectedKit: null,
    loading: false,
    timer: null,
    busyTimer: null,
    toastTimer: null,
    editing: null,
    checkGen: 0,
    evidence: {},
    facts: {},
    fresh: {},
    kitInfo: {},
    kitIds: [],
    lastRun: null,
    view: null,
    renderedHidden: false
  };

  /* ------------------------------------------------------------ small helpers */

  function $(id) {
    return document.getElementById(id);
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text != null) {
      node.textContent = text;
    }
    return node;
  }

  function icon(name, className) {
    var svg = document.createElementNS(SVG_NS, "svg");
    var use = document.createElementNS(SVG_NS, "use");
    svg.setAttribute("class", "icon" + (className ? " " + className : ""));
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    use.setAttribute("href", "#i-" + name);
    svg.appendChild(use);
    return svg;
  }

  function drawing(name, className) {
    var svg = document.createElementNS(SVG_NS, "svg");
    var use = document.createElementNS(SVG_NS, "use");
    svg.setAttribute("class", "drawing" + (className ? " " + className : ""));
    svg.setAttribute("viewBox", "0 0 64 44");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    use.setAttribute("href", "#d-" + name);
    svg.appendChild(use);
    return svg;
  }

  function withIcon(node, name, text) {
    node.appendChild(icon(name));
    if (text != null) {
      node.appendChild(el("span", null, text));
    }
    return node;
  }

  function button(className, iconName, text, attrs) {
    var node = el("button", className);
    node.type = "button";
    if (iconName) {
      node.appendChild(icon(iconName));
    }
    if (text != null) {
      node.appendChild(el("span", "btn-text", text));
    }
    Object.keys(attrs || {}).forEach(function (key) {
      node.setAttribute(key, attrs[key]);
    });
    return node;
  }

  function money(amount) {
    var rounded = Math.round(Number(amount) || 0);
    var sign = rounded < 0 ? "-" : "";
    var digits = String(Math.abs(rounded));
    return sign + "$" + digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }

  function priceNote(report) {
    var prices = report.prices || {};
    return el("p", "card-sub", (prices.note || "") + " \u201cest.\u201d marks a range estimated from new prices.");
  }

  function moneyRange(low, high) {
    var a = Math.round(Number(low) || 0);
    var b = Math.round(Number(high) || 0);
    return a === b ? money(a) : money(a) + "\u2013" + money(b).slice(1);
  }

  function plural(count, one, many) {
    return count + " " + (count === 1 ? one : many);
  }

  function verdictLabel(verdict) {
    if (verdict === "NEEDS_PARTS") {
      return "NEEDS PARTS";
    }
    if (verdict === "NO_BODY") {
      return "NO BODY";
    }
    return verdict || "";
  }

  function unique(values) {
    var seen = {};
    var out = [];
    (values || []).forEach(function (value) {
      if (!value || seen[value]) {
        return;
      }
      seen[value] = true;
      out.push(value);
    });
    return out;
  }

  function reduceMotion() {
    return !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }

  function isLinkOnly(text) {
    var scheme = "http" + "s?:\\/\\/";
    var pattern = new RegExp("^\\s*(?:(?:" + scheme + "|www\\.)\\S+\\s*)+$", "i");
    return text.trim() !== "" && pattern.test(text);
  }

  function splitBlocks(text) {
    return String(text || "").split(/^\s*-{3,}\s*$/m).map(function (block) {
      return block.trim();
    }).filter(Boolean);
  }

  function getJSON(url, options) {
    if (window.KitwiseDemo) {
      return window.KitwiseDemo.getJSON(url, options);
    }
    return fetch(url, options).then(function (response) {
      return response.json().then(function (body) {
        if (!response.ok) {
          var message = body && body.error && body.error.message;
          throw new Error(message || ("Request failed (" + response.status + ")"));
        }
        return body;
      }, function () {
        throw new Error("The response was not JSON.");
      });
    }, function () {
      throw new Error(OFFLINE_MESSAGE);
    });
  }

  function postJSON(url, payload) {
    return getJSON(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  function setHash(value) {
    if (state.view !== "check") {
      return;
    }
    try {
      window.history.replaceState(null, "", "#" + value);
    } catch (error) {
      /* Deep links are a convenience only. */
    }
  }

  function toast(message, iconName) {
    var host = $("toast");
    host.textContent = "";
    host.appendChild(icon(iconName || "check"));
    host.appendChild(el("span", null, message));
    host.classList.add("is-on");
    window.clearTimeout(state.toastTimer);
    state.toastTimer = window.setTimeout(function () {
      host.classList.remove("is-on");
    }, 1800);
  }

  function replay(node) {
    node.style.animation = "none";
    void node.offsetWidth;
    node.style.animation = "";
  }

  function countUp(node, value) {
    var target = Math.round(Number(value) || 0);
    var start = null;
    if (reduceMotion() || target === 0 || !window.requestAnimationFrame) {
      node.textContent = money(target);
      return;
    }
    node.textContent = money(0);
    function step(now) {
      var t;
      if (start === null) {
        start = now;
      }
      t = Math.min(1, (now - start) / 650);
      node.textContent = money(target * (1 - Math.pow(1 - t, 3)));
      if (t < 1) {
        window.requestAnimationFrame(step);
      }
    }
    window.requestAnimationFrame(step);
  }

  /* ------------------------------------------------------------ theme */

  function currentTheme() {
    var set = document.documentElement.getAttribute("data-theme");
    if (set === "dark" || set === "light") {
      return set;
    }
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function labelThemeButton() {
    var next = currentTheme() === "dark" ? "light" : "dark";
    $("theme-toggle").setAttribute("aria-label", "Switch to " + next + " theme");
    $("theme-toggle").title = "Switch to " + next + " theme";
  }

  function loadTheme() {
    var saved = null;
    try {
      saved = window.localStorage.getItem(THEME_KEY);
    } catch (error) {
      saved = null;
    }
    if (saved === "dark" || saved === "light") {
      document.documentElement.setAttribute("data-theme", saved);
    }
    labelThemeButton();
  }

  function toggleTheme() {
    var next = currentTheme() === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try {
      window.localStorage.setItem(THEME_KEY, next);
    } catch (error) {
      /* Theme just won't be remembered. */
    }
    labelThemeButton();
  }

  /* ------------------------------------------------------------ result states */

  function lockInputs(locked) {
    document.querySelectorAll("[data-lock]").forEach(function (node) {
      node.disabled = locked;
    });
  }

  function setBusy(busy) {
    var results = $("results");
    state.loading = busy;
    lockInputs(busy);
    window.clearTimeout(state.busyTimer);
    state.busyTimer = null;
    results.setAttribute("aria-busy", busy ? "true" : "false");
    if (!busy) {
      results.classList.remove("is-busy");
      $("loading").hidden = true;
      return;
    }
    $("error-alert").hidden = true;
    if ($("graph-view").classList.contains("is-expanded")) {
      setExpanded(false);
    }
    /* Fast answers render instantly; the skeleton only appears if the graph takes a moment. */
    state.busyTimer = window.setTimeout(function () {
      state.busyTimer = null;
      if (!state.loading) {
        return;
      }
      results.classList.add("is-busy");
      if ($("report").hidden) {
        $("empty-state").hidden = true;
        $("loading").hidden = false;
      }
    }, BUSY_DELAY_MS);
  }

  function showError(error) {
    setBusy(false);
    $("error-text").textContent = (error && error.message) || "The request failed.";
    $("error-alert").hidden = false;
    $("loading").hidden = true;
    $("empty-state").hidden = true;
    $("report").hidden = !state.report;
  }

  function showEmpty() {
    $("report").hidden = true;
    $("empty-state").hidden = false;
    $("error-alert").hidden = true;
    $("loading").hidden = true;
    replay($("empty-state"));
  }

  /* ------------------------------------------------------------ tabs, health, parsers */

  function selectTab(name, focusPanel) {
    var kits = name === "kits";
    var tabKits = $("tab-kits");
    var tabPaste = $("tab-paste");
    var current;
    tabKits.setAttribute("aria-selected", kits ? "true" : "false");
    tabPaste.setAttribute("aria-selected", kits ? "false" : "true");
    tabKits.tabIndex = kits ? 0 : -1;
    tabPaste.tabIndex = kits ? -1 : 0;
    $("panel-kits").hidden = !kits;
    $("panel-paste").hidden = kits;
    document.querySelector(".segmented").setAttribute("data-active", kits ? "kits" : "paste");
    if (!kits) {
      setHash("paste");
    } else if (state.mode === "kit" && state.selectedKit) {
      setHash("kit=" + state.selectedKit);
    }
    if (!focusPanel) {
      return;
    }
    if (kits) {
      current = document.querySelector('.kit-card[aria-pressed="true"]') || document.querySelector(".kit-card");
      if (current) {
        current.focus();
      }
    } else {
      $(window.KitwiseDemo ? "demo-setup" : "listings-input").focus();
    }
  }

  function renderHealth(health) {
    var text = (health.store || "data/kitwise.rl") + " · Relate " + (health.relate_version || "") +
      " · " + health.nodes + " nodes · " + health.relationships + " relationships · read-only";
    $("store-badge-text").textContent = text;
    document.querySelectorAll("[data-store-text]").forEach(function (node) {
      node.textContent = text;
    });
    document.querySelectorAll(".store-pill").forEach(function (node) {
      node.classList.add("is-live");
    });
    document.querySelectorAll("[data-health]").forEach(function (node) {
      var value = health[node.getAttribute("data-health")];
      if (value != null) {
        node.textContent = String(value);
      }
    });
  }

  function parserLabel(name) {
    return PARSER_LABELS[name] || (name.charAt(0).toUpperCase() + name.slice(1));
  }

  /* Known parsers first, then any other one the server reports. */
  function renderParsers(parsers) {
    var select = $("parser-select");
    var names = Object.keys(PARSER_LABELS).concat(Object.keys(parsers || {}).filter(function (name) {
      return !PARSER_LABELS[name];
    }));
    select.textContent = "";
    names.forEach(function (name) {
      var info = parsers[name] || { available: false, reason: "unavailable" };
      var option = document.createElement("option");
      option.value = name;
      option.disabled = !info.available;
      if (name === "rules") {
        option.textContent = info.available ? "Rules (offline)" : "Rules (" + info.reason + ")";
      } else if (name === "gemini" && info.available) {
        option.textContent = "Gemini + rules (recommended)";
      } else {
        option.textContent = info.available ? parserLabel(name) : parserLabel(name) + " (" + info.reason + ")";
      }
      select.appendChild(option);
    });
    /* With a Gemini key the page reads with Gemini by default; otherwise with the offline rules. */
    select.value = parsers.gemini && parsers.gemini.available ? "gemini" : "rules";
    state.parser = select.value || "rules";
    updatePrivacy();
  }

  function updatePrivacy() {
    var note = $("privacy-note");
    var name = state.parser;
    if (name === "gemini") {
      note.hidden = false;
      note.textContent = "Listing text is sent to Google Gemini to pick out the items; the graph still decides. " +
        "On Gemini's free tier, Google may use the text to improve its products.";
    } else {
      note.hidden = true;
      note.textContent = "";
    }
  }

  /* ------------------------------------------------------------ demo kits */

  function markSelectedKit() {
    document.querySelectorAll(".kit-card").forEach(function (card) {
      var on = state.mode === "kit" && card.getAttribute("data-kit-id") === state.selectedKit;
      card.setAttribute("aria-pressed", on ? "true" : "false");
      if (on && window.matchMedia("(max-width: 1099px)").matches) {
        $("kit-list").scrollTop = card.offsetTop;
      }
    });
  }

  function paintKitCard(card) {
    var id = card.getAttribute("data-kit-id");
    var info = state.kitInfo[id];
    var meta = card.querySelector(".kit-meta");
    var holder = card.querySelector(".kit-icon");
    var chip;
    meta.textContent = "";
    meta.appendChild(el("span", null, card.getAttribute("data-count")));
    if (!info) {
      return;
    }
    card.setAttribute("data-verdict", info.verdict);
    holder.textContent = "";
    holder.appendChild(icon(VERDICT_ICONS[info.verdict] || "camera"));
    meta.appendChild(el("span", null, "·"));
    chip = el("span", "mini-status st-" + info.verdict);
    chip.appendChild(icon(VERDICT_ICONS[info.verdict] || "help"));
    chip.appendChild(document.createTextNode(VERDICT_WORDS[info.verdict] || info.verdict));
    meta.appendChild(chip);
    meta.appendChild(el("span", null, "·"));
    meta.appendChild(el("span", "money", moneyRange(info.total, info.totalHigh) + (info.complete ? "" : "+")));
  }

  function rememberKit(id, report) {
    var card = document.querySelector('.kit-card[data-kit-id="' + id + '"]');
    var cost = report.cost || {};
    state.kitInfo[id] = {
      verdict: report.verdict,
      total: cost.estimated_low_usd,
      totalHigh: cost.estimated_high_usd,
      complete: !!cost.complete
    };
    if (card) {
      paintKitCard(card);
    }
  }

  function renderKits(rows) {
    var host = $("kit-list");
    var kits = (rows || []).slice().sort(function (a, b) {
      return String(a.kit_id).localeCompare(String(b.kit_id));
    });
    host.textContent = "";
    state.kitIds = kits.map(function (kit) { return kit.kit_id; });
    kits.forEach(function (kit) {
      var card = el("button", "kit-card");
      var holder = el("span", "kit-icon");
      var count = Number(kit.listings) || 0;
      card.type = "button";
      card.setAttribute("data-lock", "1");
      card.setAttribute("data-kit-id", kit.kit_id);
      card.setAttribute("data-count", plural(count, "listing", "listings"));
      card.setAttribute("aria-pressed", "false");
      holder.setAttribute("aria-hidden", "true");
      holder.appendChild(icon("camera"));
      card.appendChild(holder);
      card.appendChild(el("span", "kit-name", kit.name));
      card.appendChild(el("span", "kit-blurb", kit.blurb));
      card.appendChild(el("span", "kit-meta"));
      card.disabled = state.loading;
      host.appendChild(card);
      paintKitCard(card);
    });
    markSelectedKit();
  }

  /* Fill each kit card's verdict badge, one request at a time (the server is single-threaded). */
  function prefetchKits() {
    state.kitIds.reduce(function (chain, id) {
      return chain.then(function () {
        if (state.kitInfo[id]) {
          return null;
        }
        return getJSON("/api/kits/" + encodeURIComponent(id) + "/evaluate").then(function (report) {
          rememberKit(id, report);
        }, function () {
          return null;
        });
      });
    }, Promise.resolve());
  }

  function revealResults() {
    if (window.matchMedia && window.matchMedia("(max-width: 1099px)").matches) {
      $("results").scrollIntoView({ block: "start", behavior: reduceMotion() ? "auto" : "smooth" });
    }
  }

  function selectKit(id, fromUser, choices) {
    var gen = state.checkGen + 1;
    var url = "/api/kits/" + encodeURIComponent(id) + "/evaluate";
    var request;
    if (state.timer) {
      window.clearTimeout(state.timer);
      state.timer = null;
    }
    state.checkGen = gen;
    state.mode = "kit";
    state.selectedKit = id;
    state.lastRun = function () { selectKit(id, fromUser, choices); };
    markSelectedKit();
    setHash("kit=" + id);
    setBusy(true);
    request = choices ? postJSON(url, { confirmations: choices }) : getJSON(url);
    return request.then(function (report) {
      if (gen !== state.checkGen) {
        return;
      }
      state.report = report;
      state.reportGen = gen;
      state.parsed = null;
      if (!choices || !choices.length) {
        rememberKit(id, report);
      }
      renderReport(report);
      if (choices) {
        focusVerdict();
      } else if (fromUser) {
        revealResults();
      }
    }).catch(function (error) {
      if (gen !== state.checkGen) {
        return;
      }
      showError(error);
    }).then(function () {
      if (gen === state.checkGen) {
        setBusy(false);
        applyCardFacts();
      }
    });
  }

  /* ------------------------------------------------------------ pasted listings */

  function scheduleCheck() {
    if (state.timer) {
      window.clearTimeout(state.timer);
    }
    state.checkGen += 1;
    state.timer = window.setTimeout(function () {
      state.timer = null;
      runCheck();
    }, 400);
  }

  function checkNow() {
    var choices = state.mode === "paste" ? currentConfirmations() : [];
    if (state.timer) {
      window.clearTimeout(state.timer);
      state.timer = null;
    }
    runCheck(choices);
  }

  function showLinkOnly(show) {
    $("link-only").hidden = !show;
    if (show) {
      $("link-only-text").textContent = LINK_ONLY_MESSAGE;
    }
  }

  function addTexts(texts) {
    var added = 0;
    var sawLink = false;
    texts.forEach(function (text) {
      var block = String(text || "").trim();
      if (!block) {
        return;
      }
      if (isLinkOnly(block)) {
        sawLink = true;
        return;
      }
      state.cards.push({ id: state.nextId, text: block, open: false });
      state.fresh[state.nextId] = true;
      state.nextId += 1;
      added += 1;
    });
    if (sawLink) {
      showLinkOnly(true);
    } else if (added) {
      showLinkOnly(false);
    }
    if (!added) {
      return 0;
    }
    state.editing = null;
    scheduleCheck();
    renderCards();
    $("paste-zone").classList.remove("flash");
    void $("paste-zone").offsetWidth;
    $("paste-zone").classList.add("flash");
    toast(added === 1 ? "Listing added — checking the kit" : added + " listings added — checking the kit", "plus");
    return added;
  }

  function addFromBox() {
    var input = $("listings-input");
    if (!input.value.trim()) {
      input.focus();
      return;
    }
    addTexts(splitBlocks(input.value));
    input.value = "";
  }

  function renderCards() {
    var host = $("listing-cards");
    var has = state.cards.length > 0;
    host.textContent = "";
    state.cards.forEach(function (card, index) {
      host.appendChild(buildCard(card, index));
    });
    state.fresh = {};
    $("paste-empty").hidden = has;
    $("paste-actions").hidden = !has;
    applyCardFacts();
  }

  function buildEditor(article, card, index) {
    var editor = el("textarea", "lc-editor");
    var actions = el("div", "lc-editor-actions");
    var save = button("btn btn-primary btn-sm", "check", "Save", { "data-action": "save", "data-lock": "1" });
    var cancel = button("btn btn-ghost btn-sm", null, "Cancel", { "data-action": "cancel", "data-lock": "1" });
    editor.value = card.text;
    editor.rows = 7;
    editor.setAttribute("aria-label", "Edit listing " + (index + 1));
    save.disabled = state.loading;
    cancel.disabled = state.loading;
    actions.appendChild(save);
    actions.appendChild(cancel);
    article.appendChild(editor);
    article.appendChild(actions);
  }

  function buildCard(card, index) {
    var article = el("article", "listing-card" + (state.fresh[card.id] ? " is-new" : ""));
    var head = el("div", "lc-head");
    var tools = el("div", "lc-tools");
    var lines = card.text.split(/\n/);
    var longText = lines.length > 3 || card.text.length > 220;
    article.setAttribute("data-card-id", String(card.id));
    head.appendChild(el("span", "lc-num", String(index + 1)));
    head.appendChild(el("h3", "lc-title", "Listing " + (index + 1)));
    article.appendChild(head);
    if (state.editing === card.id) {
      buildEditor(article, card, index);
      return article;
    }
    tools.appendChild(button("icon-btn", "edit", null, {
      "data-action": "edit", "data-lock": "1", "aria-label": "Edit listing " + (index + 1), title: "Edit"
    }));
    tools.appendChild(button("icon-btn", "x", null, {
      "data-action": "remove", "data-lock": "1", "aria-label": "Remove listing " + (index + 1), title: "Remove"
    }));
    tools.querySelectorAll("button").forEach(function (node) {
      node.disabled = state.loading;
    });
    head.appendChild(tools);
    article.appendChild(el("pre", "lc-text" + (longText && !card.open ? " is-clamped" : ""), card.text));
    if (longText) {
      article.appendChild(button("link-btn lc-more", card.open ? "collapse" : "expand", card.open ? "Show less" : "Show all", {
        "data-action": "toggle-text", "aria-expanded": card.open ? "true" : "false"
      }));
    }
    article.appendChild(el("div", "lc-facts"));
    return article;
  }

  function cardArticle(id) {
    return document.querySelector('.listing-card[data-card-id="' + id + '"]');
  }

  function itemChip(name, kind) {
    var chip = el("span", "chip label-" + (KIND_LABELS[kind] || "Other"));
    var dot = el("span", "dot");
    dot.setAttribute("aria-hidden", "true");
    chip.appendChild(dot);
    chip.appendChild(document.createTextNode(name || "Item"));
    if (kind) {
      chip.appendChild(el("span", "kind", KIND_WORDS[kind] || kind));
    }
    return chip;
  }

  function unresolvedChip(text) {
    var chip = el("span", "chip dashed");
    chip.appendChild(icon("help"));
    chip.appendChild(document.createTextNode(text || ""));
    chip.title = "Not matched to one catalog product";
    return chip;
  }

  function priceChip(price) {
    if (price == null) {
      return el("span", "chip no-price", "no price found — cost will be marked not final");
    }
    return el("span", "chip price-chip", money(price));
  }

  function multiBodyNote() {
    var note = el("p", "lc-note");
    note.appendChild(icon("info"));
    note.appendChild(el("span", null,
      "This looks like more than one listing — paste them one at a time for accurate prices and accessories."));
    return note;
  }

  function applyCardFacts() {
    var pending = state.timer !== null || (state.loading && state.mode === "paste");
    state.cards.forEach(function (card) {
      var article = cardArticle(card.id);
      var listing = state.facts[card.id];
      var facts;
      var old;
      if (!article || state.editing === card.id) {
        return;
      }
      facts = article.querySelector(".lc-facts");
      old = article.querySelector(".lc-note");
      if (old) {
        old.remove();
      }
      facts.textContent = "";
      if (!listing) {
        if (pending) {
          facts.appendChild(el("span", "sk-inline"));
          facts.appendChild(el("span", "hint", "Reading…"));
        }
        return;
      }
      facts.appendChild(priceChip(listing.price_usd));
      (listing.offers || []).forEach(function (offer) {
        facts.appendChild(itemChip(offer.name || offer.product_id, offer.kind));
      });
      (listing.unresolved || []).forEach(function (mention) {
        facts.appendChild(unresolvedChip(mention.text));
      });
      if (!(listing.offers || []).length && !(listing.unresolved || []).length) {
        facts.appendChild(el("span", "hint", "No camera parts recognized"));
      }
      if ((listing.offers || []).filter(function (offer) { return offer.kind === "body"; }).length >= 2) {
        article.appendChild(multiBodyNote());
      }
    });
  }

  function runCheck(choices, moveFocus) {
    var gen;
    var ids;
    state.mode = "paste";
    state.selectedKit = null;
    markSelectedKit();
    if (!state.cards.length) {
      state.checkGen += 1;
      state.report = null;
      state.parsed = null;
      setBusy(false);
      showEmpty();
      return;
    }
    gen = state.checkGen + 1;
    state.checkGen = gen;
    state.lastRun = function () { runCheck(choices, moveFocus); };
    ids = state.cards.map(function (card) { return card.id; });
    setBusy(true);
    applyCardFacts();
    postJSON("/api/evaluate", {
      listings: state.cards.map(function (card) { return card.text; }),
      parser: state.parser,
      confirmations: choices || []
    }).then(function (body) {
      if (gen !== state.checkGen) {
        return;
      }
      state.parsed = body.parsed || [];
      state.report = body.report;
      state.reportGen = gen;
      ((body.report && body.report.listings) || []).forEach(function (listing, index) {
        if (ids[index] != null) {
          state.facts[ids[index]] = listing;
        }
      });
      renderReport(body.report);
      if (moveFocus) {
        focusVerdict();
      }
    }).catch(function (error) {
      if (gen !== state.checkGen) {
        return;
      }
      showError(error);
    }).then(function () {
      if (gen === state.checkGen) {
        setBusy(false);
        applyCardFacts();
      }
    });
  }

  function clearAll() {
    if (state.timer) {
      window.clearTimeout(state.timer);
      state.timer = null;
    }
    state.cards = [];
    state.facts = {};
    state.editing = null;
    state.checkGen += 1;
    showLinkOnly(false);
    setBusy(false);
    renderCards();
    if (state.mode === "paste") {
      state.report = null;
      state.parsed = null;
      showEmpty();
    }
    $("listings-input").focus();
  }

  function loadExample() {
    state.cards = EXAMPLE_LISTINGS.map(function (text) {
      var card = { id: state.nextId, text: text, open: false };
      state.fresh[state.nextId] = true;
      state.nextId += 1;
      return card;
    });
    state.facts = {};
    state.editing = null;
    $("listings-input").value = "";
    showLinkOnly(false);
    scheduleCheck();
    renderCards();
  }

  function removeCard(card) {
    state.cards = state.cards.filter(function (item) { return item !== card; });
    delete state.facts[card.id];
  }

  function onCardClick(event) {
    var article = event.target.closest(".listing-card");
    var action = event.target.closest("[data-action]");
    var name;
    var card;
    var value;
    var editor;
    if (!article || !action || action.disabled) {
      return;
    }
    card = state.cards.filter(function (item) {
      return String(item.id) === article.getAttribute("data-card-id");
    })[0];
    if (!card) {
      return;
    }
    name = action.getAttribute("data-action");
    if (name === "remove") {
      removeCard(card);
      if (state.editing === card.id) {
        state.editing = null;
      }
      scheduleCheck();
      renderCards();
      toast("Listing removed", "trash");
    } else if (name === "edit") {
      state.editing = card.id;
      renderCards();
      editor = cardArticle(card.id).querySelector("textarea");
      if (editor) {
        editor.focus();
      }
    } else if (name === "cancel") {
      state.editing = null;
      renderCards();
    } else if (name === "save") {
      value = article.querySelector("textarea").value.trim();
      state.editing = null;
      if (!value) {
        removeCard(card);
      } else if (isLinkOnly(value)) {
        showLinkOnly(true);
        removeCard(card);
      } else if (value !== card.text) {
        card.text = value;
        delete state.facts[card.id];
      }
      scheduleCheck();
      renderCards();
    } else if (name === "toggle-text") {
      card.open = !card.open;
      renderCards();
    }
  }

  function onCardKeydown(event) {
    var article;
    var target = null;
    if (!event.target.classList.contains("lc-editor")) {
      return;
    }
    article = event.target.closest(".listing-card");
    if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
      target = article.querySelector('[data-action="save"]');
    } else if (event.key === "Escape") {
      target = article.querySelector('[data-action="cancel"]');
    }
    if (target) {
      event.preventDefault();
      target.click();
    }
  }

  /* ------------------------------------------------------------ evidence and graph */

  function evidenceAria(segment) {
    var nodes = segment.nodes || [];
    var rels = segment.rels || [];
    var parts = [];
    if (!nodes.length) {
      return "";
    }
    parts.push(nodes[0].name);
    rels.forEach(function (rel, index) {
      var next = nodes[index + 1];
      if (!rel || !next) {
        return;
      }
      if (rel.forward) {
        parts.push(rel.type);
        parts.push(next.name);
      } else {
        parts.push(rel.type + " from " + next.name);
      }
    });
    return parts.join(", ");
  }

  function renderStrip(segment) {
    var strip = el("div", "evidence-strip");
    var nodes = segment.nodes || [];
    var rels = segment.rels || [];
    strip.setAttribute("role", "img");
    strip.setAttribute("aria-label", evidenceAria(segment));
    nodes.forEach(function (node, index) {
      var chip;
      var dot;
      var rel;
      if (index > 0) {
        rel = rels[index - 1] || {};
        strip.appendChild(el("span", "evidence-rel", rel.forward ? "—" + rel.type + "→" : "←" + rel.type + "—"));
      }
      chip = el("span", "chip label-" + (node.label || ""));
      dot = el("span", "dot");
      dot.setAttribute("aria-hidden", "true");
      chip.appendChild(dot);
      chip.appendChild(document.createTextNode(node.name || ""));
      strip.appendChild(chip);
    });
    return strip;
  }

  function stashEvidence(segments) {
    var id = String(state.nextId);
    state.nextId += 1;
    state.evidence[id] = segments || [];
    return id;
  }

  /* A "Show graph path" toggle plus its hidden evidence panel. */
  function evidenceBlock(evidence, title) {
    var segments = (evidence || []).filter(function (segment) {
      return segment && segment.nodes && segment.nodes.length;
    });
    var id;
    var panel;
    var toggle;
    if (!segments.length) {
      return null;
    }
    id = stashEvidence(segments);
    panel = el("div", "evidence");
    toggle = button("link-btn path-toggle", "route", "Show graph path", {
      "aria-expanded": "false",
      "aria-controls": "evidence-" + id,
      "data-evidence-id": id,
      "data-path-title": title
    });
    panel.id = "evidence-" + id;
    panel.hidden = true;
    segments.forEach(function (segment) {
      panel.appendChild(renderStrip(segment));
    });
    return { toggle: toggle, panel: panel };
  }

  function setHint(title) {
    var hint = $("graph-hint");
    var line = el("span");
    hint.textContent = "";
    hint.appendChild(icon("route"));
    hint.appendChild(line);
    hint.classList.toggle("is-active", !!title);
    if (title) {
      line.appendChild(document.createTextNode("Showing the path behind "));
      line.appendChild(el("strong", null, title));
      line.appendChild(document.createTextNode(". Everything else is dimmed."));
    } else {
      line.appendChild(document.createTextNode("Tip: press "));
      line.appendChild(el("strong", null, "Show graph path"));
      line.appendChild(document.createTextNode(" on any check to light up the exact path behind it."));
    }
  }

  function drawGraph(highlight) {
    var svg = $("graph-svg");
    var graph = state.report && state.report.graph ? state.report.graph : EMPTY_GRAPH;
    var count = (graph.nodes || []).length;
    var edges = (graph.edges || []).length;
    var empty = count === 0;
    var active = !!(highlight && ((highlight.nodeKeys && highlight.nodeKeys.size) ||
      (highlight.edgeKeys && highlight.edgeKeys.size)));
    $("graph-empty").hidden = !empty;
    svg.hidden = empty;
    $("show-whole-kit").hidden = empty;
    $("show-whole-kit").disabled = !active;
    $("graph-count").hidden = empty;
    $("graph-count").textContent = plural(count, "node", "nodes") + " · " +
      plural(edges, "relationship", "relationships") + " · from data/kitwise.rl";
    if (window.KitwiseGraph) {
      window.KitwiseGraph.render(svg, empty ? EMPTY_GRAPH : graph, empty ? null : (highlight || null));
    }
  }

  function closePaths() {
    document.querySelectorAll(".path-toggle").forEach(function (toggle) {
      var panel = $(toggle.getAttribute("aria-controls"));
      var owner = toggle.closest(".req, .row");
      toggle.setAttribute("aria-expanded", "false");
      toggle.querySelector(".btn-text").textContent = "Show graph path";
      if (panel) {
        panel.hidden = true;
      }
      if (owner) {
        owner.classList.remove("is-active");
      }
    });
    setHint(null);
  }

  function openPath(toggle) {
    var expanded = toggle.getAttribute("aria-expanded") === "true";
    var panel = $(toggle.getAttribute("aria-controls"));
    var owner = toggle.closest(".req, .row");
    var evidence;
    closePaths();
    if (expanded) {
      drawGraph(null);
      return;
    }
    toggle.setAttribute("aria-expanded", "true");
    toggle.querySelector(".btn-text").textContent = "Hide graph path";
    if (panel) {
      panel.hidden = false;
    }
    if (owner) {
      owner.classList.add("is-active");
    }
    evidence = state.evidence[toggle.getAttribute("data-evidence-id")] || [];
    if (window.KitwiseGraph && state.report) {
      drawGraph(window.KitwiseGraph.highlightFromEvidence(state.report.graph, evidence));
    }
    setHint(toggle.getAttribute("data-path-title"));
    $("graph-view").scrollIntoView({ block: "nearest", behavior: reduceMotion() ? "auto" : "smooth" });
  }

  function setExpanded(on) {
    var card = $("graph-view");
    var scrim = document.querySelector(".scrim");
    card.classList.toggle("is-expanded", on);
    $("graph-expand").setAttribute("aria-pressed", on ? "true" : "false");
    $("graph-expand").setAttribute("aria-label", on ? "Close full-screen graph" : "Expand graph");
    document.body.style.overflow = on ? "hidden" : "";
    if (on && !scrim) {
      scrim = el("div", "scrim");
      scrim.addEventListener("click", function () { setExpanded(false); });
      document.body.appendChild(scrim);
    } else if (!on && scrim) {
      scrim.remove();
    }
  }

  /* ------------------------------------------------------------ report */

  function statusChip(status) {
    var meta = STATUS[status] || { icon: "help", word: status || "" };
    var chip = el("span", "status st-" + status);
    chip.appendChild(icon(meta.icon));
    chip.appendChild(document.createTextNode(meta.word));
    return chip;
  }

  function cardHead(host, iconName, title, sub, tools) {
    var head = el("div", "card-head");
    var text = el("div");
    var heading = el("h2");
    var box;
    heading.appendChild(icon(iconName));
    heading.appendChild(document.createTextNode(title));
    text.appendChild(heading);
    if (sub) {
      text.appendChild(el("p", "card-sub", sub));
    }
    head.appendChild(text);
    if (tools) {
      box = el("div", "card-tools");
      box.appendChild(tools);
      head.appendChild(box);
    }
    host.appendChild(head);
  }

  function renderReport(report) {
    state.renderedHidden = state.view !== "check";
    $("empty-state").hidden = true;
    $("error-alert").hidden = true;
    $("loading").hidden = true;
    $("report").hidden = false;
    $("graph-detail").textContent = "";
    state.evidence = {};
    renderVerdict(report);
    renderBodies(report);
    renderFixes(report);
    renderIncompatible(report);
    renderUnknowns(report);
    renderConfirmations(report);
    renderSuggestions(report);
    renderRead(report);
    setHint(null);
    drawGraph(null);
  }

  function focusVerdict() {
    var headline = $("verdict").querySelector(".verdict-headline");
    headline.tabIndex = -1;
    headline.focus({ preventScroll: true });
  }

  function allRequirements(report) {
    return (report.bodies || []).reduce(function (all, body) {
      return all.concat(body.requirements || []);
    }, []);
  }

  /* One cell of the spec plate under the readout: a label, a value, a note. */
  function plateCell(label, value, note, extra) {
    var cell = el("div", "plate-cell" + (extra ? " " + extra : ""));
    cell.appendChild(el("dt", null, label));
    cell.appendChild(el("dd", null, value));
    if (note) {
      cell.appendChild(el("small", null, note));
    }
    return cell;
  }

  /* One lamp per check, numbered like the channels of a tester. */
  function channelStrip(report) {
    var list = el("ol", "channels");
    var reqs = allRequirements(report);
    var working = reqs.filter(function (req) {
      return req.status === "OK" || req.status === "WARN";
    }).length;
    var many = (report.bodies || []).length > 1;
    list.setAttribute("aria-label", working + " of " + reqs.length + " checks work");
    (report.bodies || []).forEach(function (body) {
      (body.requirements || []).forEach(function (req, index) {
        var name = REQ_LABELS[req.requirement] || req.requirement;
        var item = el("li", "ch st-" + req.status);
        item.setAttribute("data-requirement", req.requirement || "");
        item.title = (many ? (body.name || "") + " · " : "") + name + ": " + ((STATUS[req.status] || {}).word || req.status);
        item.appendChild(el("span", "ch-code", "CH" + (index + 1)));
        item.appendChild(el("span", "lamp st-" + req.status));
        item.appendChild(el("span", "ch-name", name));
        list.appendChild(item);
      });
    });
    list.appendChild(el("li", "ch-sum", working + " of " + reqs.length + " work"));
    return list;
  }

  function renderVerdict(report) {
    var host = $("verdict");
    var cost = report.cost || {};
    var kit = report.kit || {};
    var verdict = report.verdict || "";
    var head = el("div", "ro-head");
    var main = el("div", "ro-main");
    var readout = el("div", "ro-window st-" + verdict);
    var words = el("div");
    var plate = el("dl", "plate");
    var reqs = allRequirements(report);
    var listings = (report.listings || []).length;
    var unpriced = Number(cost.unpriced_listings) || 0;
    var fixes = (report.fixes || []).length;
    host.className = "card verdict st-" + verdict;
    host.textContent = "";
    head.appendChild(el("p", "eyebrow", kit.name ? kit.name : "Your listings"));
    head.appendChild(el("span", "chip-soft", "Checked in the graph"));
    if (!cost.complete) {
      head.appendChild(el("span", "chip-soft", "Not final: unknowns or unpriced listings"));
    }
    host.appendChild(head);
    readout.setAttribute("aria-hidden", "true");
    readout.appendChild(el("span", "lamp st-" + verdict));
    readout.appendChild(el("span", "ro-word", verdictLabel(verdict)));
    main.appendChild(readout);
    words.appendChild(el("p", "verdict-label visually-hidden", verdictLabel(verdict)));
    words.appendChild(el("h2", "verdict-headline", report.headline || ""));
    main.appendChild(words);
    host.appendChild(main);
    plate.appendChild(plateCell("Listed", money(cost.listed_total_usd),
      plural(listings, "listing", "listings") + (unpriced ? " · " + unpriced + " unpriced" : "")));
    plate.appendChild(plateCell("To complete", moneyRange(cost.fixes_low_usd, cost.fixes_high_usd),
      fixes ? plural(fixes, "part", "parts") + " to buy" : "Nothing to buy"));
    plate.appendChild(plateCell("Estimated", moneyRange(cost.estimated_low_usd, cost.estimated_high_usd),
      cost.complete ? "Kit total" : "Not final", "is-total"));
    if (Number(cost.avoidable_spend_usd) > 0) {
      plate.appendChild(plateCell("Avoidable", money(cost.avoidable_spend_usd), "Spent on parts that won't work", "is-avoid"));
    }
    host.appendChild(plate);
    if (reqs.length) {
      host.appendChild(channelStrip(report));
    }
    replay(host);
  }

  function renderBodies(report) {
    var host = $("bodies");
    host.textContent = "";
    (report.bodies || []).forEach(function (body) {
      var card = el("article", "card body-card");
      var head = el("div", "body-head");
      var title = el("div", "body-title");
      var mark = el("span", "body-icon");
      var text = el("div");
      var grid = el("div", "req-grid");
      var reqs = body.requirements || [];
      var attention = reqs.filter(function (req) { return req.status !== "OK"; }).length;
      mark.setAttribute("aria-hidden", "true");
      mark.appendChild(drawing("body"));
      text.appendChild(el("h3", null, body.name || "Body"));
      text.appendChild(el("p", null, plural(reqs.length, "check", "checks") + " · " +
        (attention ? attention + " need attention" : "all clear")));
      title.appendChild(mark);
      title.appendChild(text);
      head.appendChild(title);
      card.appendChild(head);
      reqs.forEach(function (requirement, index) {
        grid.appendChild(renderRequirement(requirement, index, body));
      });
      card.appendChild(grid);
      host.appendChild(card);
    });
  }

  function fixCallout(fix) {
    var callout = el("div", "fix-callout");
    var text = el("p", "fix-text");
    callout.appendChild(drawing(KIND_DRAWINGS[fix.kind] || "card"));
    text.appendChild(el("small", null, "Cheapest fix"));
    text.appendChild(el("span", "fix-name", fix.name || fix.label));
    if (fix.name && fix.label) {
      text.appendChild(el("span", "fix-why", fix.label));
    }
    callout.appendChild(text);
    if (fix.used_price_usd != null) {
      callout.appendChild(el("span", "price", moneyRange(fix.used_price_low_usd, fix.used_price_high_usd) + (fix.price_basis === "estimate" ? " est." : "")));
    }
    return callout;
  }

  function renderRequirement(requirement, index, body) {
    var name = REQ_LABELS[requirement.requirement] || requirement.requirement;
    var row = el("div", "req st-" + requirement.status);
    var head = el("div", "req-head");
    var label = el("span", "req-name");
    var caveats = requirement.caveats || [];
    var tags = [];
    var block = evidenceBlock(requirement.evidence, name + " · " + (body.name || "body"));
    var foot;
    row.style.setProperty("--i", String(index));
    row.setAttribute("data-requirement", requirement.requirement || "");
    head.appendChild(el("span", "ch-code", "CH" + (index + 1)));
    label.appendChild(document.createTextNode(name));
    head.appendChild(label);
    head.appendChild(statusChip(requirement.status));
    row.appendChild(head);
    row.appendChild(el("p", "req-detail", requirement.detail || ""));
    if (requirement.requirement === "memory_card" &&
        (caveats.indexOf("too_slow_for_4k") !== -1 || caveats.indexOf("speed_unknown") !== -1)) {
      tags.push(["sparkles", "4K video" + (requirement.required_speed_4k ? " " + requirement.required_speed_4k : "")]);
    }
    caveats.forEach(function (caveat) {
      if (CAVEAT_TAGS[caveat]) {
        tags.push(["info", CAVEAT_TAGS[caveat]]);
      }
    });
    tags.forEach(function (tag) {
      row.appendChild(withIcon(el("span", "tag"), tag[0], tag[1]));
    });
    if (requirement.fix && requirement.fix.label) {
      row.appendChild(fixCallout(requirement.fix));
    }
    if (block) {
      foot = el("div", "req-foot");
      foot.appendChild(block.toggle);
      row.appendChild(foot);
      row.appendChild(block.panel);
    }
    return row;
  }

  function actionRow(iconName, tone, title, sub, text, art) {
    var row = el("li", "row");
    var mark = el("span", "row-icon" + (tone ? " " + tone : ""));
    var bodyText = el("div", "row-body");
    mark.appendChild(art ? drawing(art) : icon(iconName));
    if (sub) {
      bodyText.appendChild(el("p", "row-sub", sub));
    }
    bodyText.appendChild(el("p", "row-title", title || ""));
    if (text) {
      bodyText.appendChild(el("p", "row-text", text));
    }
    row.appendChild(mark);
    row.appendChild(bodyText);
    return { row: row, body: bodyText };
  }

  function renderFixes(report) {
    var host = $("fixes");
    var fixes = report.fixes || [];
    var cost = report.cost || {};
    var list = el("ul", "rows");
    var total = el("div", "total-row");
    var lines;
    host.textContent = "";
    host.hidden = fixes.length === 0;
    if (!fixes.length) {
      return;
    }
    lines = ["KITWISE shopping list"].concat(fixes.map(function (fix) {
      return "- " + fix.label;
    })).concat(["To complete: about " + moneyRange(cost.fixes_low_usd, cost.fixes_high_usd),
      (report.prices || {}).note || ""]);
    cardHead(host, "cart", "Cheapest fixes", "The cheapest way to complete this kit",
      button("btn btn-soft btn-sm", "copy", "Copy list", { "data-copy-text": lines.join("\n") }));
    fixes.forEach(function (fix) {
      var item = actionRow(KIND_ICONS[fix.kind] || "cart", "", fix.name, null, fix.label, KIND_DRAWINGS[fix.kind]);
      if (fix.used_price_usd != null) {
        item.row.appendChild(el("span", "price", moneyRange(fix.used_price_low_usd, fix.used_price_high_usd) + (fix.price_basis === "estimate" ? " est." : "")));
      }
      list.appendChild(item.row);
    });
    host.appendChild(list);
    total.appendChild(el("span", null, "To complete the kit"));
    total.appendChild(el("span", "price", moneyRange(cost.fixes_low_usd, cost.fixes_high_usd)));
    host.appendChild(total);
    host.appendChild(priceNote(report));
  }

  function renderIncompatible(report) {
    var host = $("wont-work");
    var items = report.incompatible_items || [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) {
      return;
    }
    cardHead(host, "x-circle", "Won't work", "Nothing in this kit can use these");
    items.forEach(function (item) {
      var ids = item.listing_ids || [];
      var sub = ids.length ? (ids.length === 1 ? "Listing " : "Listings ") + ids.join(", ") : null;
      var built = actionRow(KIND_ICONS[item.kind] || "x-circle", "c-missing", item.name, sub, item.detail, KIND_DRAWINGS[item.kind]);
      var block = evidenceBlock(item.evidence, item.name || "this item");
      var actions;
      if (block) {
        actions = el("div", "row-actions");
        actions.appendChild(block.toggle);
        built.body.appendChild(actions);
        built.body.appendChild(block.panel);
      }
      list.appendChild(built.row);
    });
    host.appendChild(list);
  }

  function fitsAny(suggestion) {
    return (suggestion.fit || []).some(function (fit) {
      return fit && fit.outcome === "fits";
    });
  }

  function outcomeBadge(outcome, bodyName) {
    var meta = OUTCOMES[outcome] || { word: outcome || "", tone: "no", icon: "help" };
    var badge = el("span", "fit " + meta.tone);
    badge.appendChild(icon(meta.icon));
    badge.appendChild(document.createTextNode(meta.word + (bodyName ? " " + bodyName : "")));
    return badge;
  }

  function didYouMean(suggestions) {
    var dym = el("div", "dym");
    dym.appendChild(el("p", "dym-title", "Did you mean"));
    suggestions.forEach(function (suggestion) {
      var line = el("div", "dym-item");
      line.appendChild(el("span", "chip", suggestion.name + "?"));
      (suggestion.fit || []).forEach(function (fit) {
        line.appendChild(outcomeBadge(fit.outcome, fit.body_name));
      });
      dym.appendChild(line);
    });
    return dym;
  }

  function renderUnknowns(report) {
    var host = $("ask-seller");
    var items = report.unknowns || [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) {
      return;
    }
    cardHead(host, "message", "Ask the seller");
    items.forEach(function (item) {
      var sub = (item.listing_id ? "Listing " + item.listing_id + " · " : "") + "“" + (item.text || "") + "”";
      var built = actionRow("help", "c-unknown", item.ask_seller, sub, null);
      var actions = el("div", "row-actions");
      var suggestions = (item.did_you_mean || []).slice().sort(function (a, b) {
        return (fitsAny(a) ? 0 : 1) - (fitsAny(b) ? 0 : 1);
      });
      actions.appendChild(button("btn btn-soft btn-sm", "copy", "Copy question", {
        "data-copy-text": item.ask_seller || ""
      }));
      built.body.appendChild(actions);
      if (item.what_if && item.what_if.length) {
        built.body.appendChild(renderWhatIf(item.what_if));
      }
      if (item.id && item.candidates && item.candidates.length) {
        var choices = el("div", "row-actions");
        built.body.appendChild(el("p", "row-text", "Select the version the seller confirms."));
        item.candidates.forEach(function (candidate) {
          choices.appendChild(button("btn btn-soft btn-sm seller-choice", "check", candidate.name, {
            "aria-label": "Confirm " + candidate.name,
            "data-seller-mention": item.id,
            "data-seller-text": item.text,
            "data-seller-product": candidate.product_id,
            "data-lock": ""
          }));
        });
        built.body.appendChild(choices);
      }
      if (suggestions.length) {
        built.body.appendChild(didYouMean(suggestions));
      }
      list.appendChild(built.row);
    });
    host.appendChild(list);
  }

  function renderConfirmations(report) {
    var host = $("seller-confirmations");
    var choices = report.confirmations || [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = choices.length === 0;
    if (!choices.length) {
      return;
    }
    cardHead(host, "check", "Seller confirmations");
    choices.forEach(function (choice) {
      var row = actionRow("check", "", choice.name, "Listing " + choice.listing_id + " · “" + choice.text + "”");
      var actions = el("div", "row-actions");
      actions.appendChild(button("btn btn-ghost btn-sm", "x", "Clear confirmation", {
        "aria-label": "Clear confirmation for " + choice.name,
        "data-seller-mention": choice.mention_id,
        "data-lock": ""
      }));
      row.body.appendChild(actions);
      list.appendChild(row.row);
    });
    host.appendChild(list);
  }

  function currentConfirmations() {
    if (!state.report || state.reportGen !== state.checkGen) {
      return [];
    }
    return (state.report.confirmations || []).map(function (choice) {
      return { mention_id: choice.mention_id, text: choice.text, product_id: choice.product_id };
    });
  }

  function changeConfirmation(control) {
    var mention = control.getAttribute("data-seller-mention");
    var product = control.getAttribute("data-seller-product");
    var choices;
    if (state.loading || state.timer || state.reportGen !== state.checkGen) {
      return;
    }
    choices = currentConfirmations().filter(function (choice) {
      return choice.mention_id !== mention;
    });
    if (product) {
      choices.push({ mention_id: mention, text: control.getAttribute("data-seller-text"), product_id: product });
    }
    if (state.mode === "kit") {
      selectKit(state.selectedKit, false, choices);
    } else {
      runCheck(choices, true);
    }
  }

  function renderWhatIf(rows) {
    var bodies = [];
    var byProduct = [];
    var seenBody = {};
    var seenProduct = {};
    var table = el("table", "what-if");
    var thead = el("thead");
    var tbody = el("tbody");
    var head = el("tr");
    rows.forEach(function (row) {
      if (!seenBody[row.body_id]) {
        seenBody[row.body_id] = true;
        bodies.push(row);
      }
      if (!seenProduct[row.product_id]) {
        seenProduct[row.product_id] = { name: row.name, cells: {} };
        byProduct.push(seenProduct[row.product_id]);
      }
      seenProduct[row.product_id].cells[row.body_id] = row.outcome;
    });
    table.appendChild(el("caption", "visually-hidden", "What happens for each possible version"));
    head.appendChild(el("th", null, "If it's…"));
    bodies.forEach(function (body) {
      head.appendChild(el("th", null, "On " + (body.body_name || "")));
    });
    thead.appendChild(head);
    table.appendChild(thead);
    byProduct.forEach(function (product) {
      var tr = el("tr");
      var nameCell = el("th", null, product.name || "");
      nameCell.scope = "row";
      tr.appendChild(nameCell);
      bodies.forEach(function (body) {
        var cell = el("td");
        var outcome = product.cells[body.body_id];
        if (outcome) {
          cell.appendChild(outcomeBadge(outcome, ""));
        }
        tr.appendChild(cell);
      });
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    return table;
  }

  function renderSuggestions(report) {
    var host = $("suggestions");
    var items = report.verdict === "NO_BODY" ? (report.body_suggestions || []) : [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) {
      return;
    }
    cardHead(host, "camera", "Bodies that would use these lenses", "Ranked by the graph");
    items.forEach(function (item) {
      var count = Number(item.usable_lenses) || 0;
      var direct = (item.direct_lens_ids || []).length;
      var adapted = (item.adapter_lens_ids || []).length;
      var parts = [];
      var built;
      if (direct) {
        parts.push(direct + " direct");
      }
      if (adapted) {
        parts.push(adapted + " with an adapter");
      }
      built = actionRow("camera", "", item.body_name || "Body",
        count + " usable " + (count === 1 ? "lens" : "lenses") + (parts.length ? " · " + parts.join(", ") : ""), null);
      built.row.appendChild(el("span", "price", "~" + moneyRange(item.used_price_low_usd, item.used_price_high_usd)));
      list.appendChild(built.row);
    });
    host.appendChild(list);
  }

  /* What an AI reading added (a name it resolved) or ignored (words not in the listing). */
  function appendLlmNotes(block, notes) {
    var list;
    if (!notes || (!(notes.read_as || []).length && !(notes.ignored || []).length)) {
      return;
    }
    list = el("ul", "llm-notes");
    (notes.read_as || []).forEach(function (note) {
      var line = el("li");
      line.appendChild(icon("sparkles"));
      line.appendChild(el("span", null, "AI read “" + note.text + "” as " + (note.product_name || note.name) +
        ". The graph confirmed it is a catalog product."));
      list.appendChild(line);
    });
    (notes.ignored || []).forEach(function (text) {
      var line = el("li", "is-ignored");
      line.appendChild(icon("x-circle"));
      line.appendChild(el("span", null, "Ignored “" + text + "”: the AI named it, but the listing doesn't contain it."));
      list.appendChild(line);
    });
    block.appendChild(list);
  }

  /* A lens the rules parser read by its focal length and aperture and the camera sold with it. */
  function appendReadAs(block, notes) {
    var list;
    if (!(notes || []).length) {
      return;
    }
    list = el("ul", "llm-notes");
    notes.forEach(function (note) {
      var line = el("li");
      line.appendChild(icon("info"));
      line.appendChild(el("span", null, "Read “" + note.text + "” as " + note.product_name +
        ": the only catalog lens with that focal length and aperture that mounts on the " + note.body_name +
        ". Confirm the exact model with the seller."));
      list.appendChild(line);
    });
    block.appendChild(list);
  }

  function metaLine(label, values) {
    var line = el("span");
    line.appendChild(el("b", null, label + ": "));
    line.appendChild(document.createTextNode(values.length ? values.join(", ") : "none"));
    return line;
  }

  function renderRead(report) {
    var host = $("what-read-body");
    var listings = report.listings || [];
    var parsers = unique(listings.map(function (listing) { return listing.parser || "rules"; }));
    host.textContent = "";
    $("what-read-sub").textContent = plural(listings.length, "listing", "listings") +
      (parsers.length ? " · " + parsers.join(", ") + " parser" : "");
    listings.forEach(function (listing) {
      var block = el("div", "read-block");
      var head = el("div", "read-head");
      var tags = el("div", "read-tags");
      var meta = el("div", "read-meta");
      var includes = unique((listing.offers || []).reduce(function (all, offer) {
        return all.concat(offer.includes || []);
      }, []));
      head.appendChild(el("h3", null, (listing.listing_id ? listing.listing_id + " · " : "") + (listing.title || "Listing")));
      head.appendChild(priceChip(listing.price_usd));
      head.appendChild(el("span", "parser-badge", listing.parser || "rules"));
      block.appendChild(head);
      (listing.offers || []).forEach(function (offer) {
        tags.appendChild(itemChip(offer.name || "Item", offer.kind));
      });
      (listing.unresolved || []).forEach(function (mention) {
        tags.appendChild(unresolvedChip(mention.text));
      });
      if (tags.childNodes.length) {
        block.appendChild(tags);
      }
      meta.appendChild(metaLine("Includes", includes));
      meta.appendChild(metaLine("Excluded", listing.excluded || []));
      block.appendChild(meta);
      appendReadAs(block, listing.read_as);
      appendLlmNotes(block, listing.llm_notes);
      host.appendChild(block);
    });
  }

  /* ------------------------------------------------------------ copy */

  function copyText(text, trigger) {
    function done() {
      var label = trigger.querySelector(".btn-text");
      var previous = label ? label.textContent : "";
      if (trigger.classList.contains("copy-btn")) {
        trigger.classList.add("is-done");
        window.setTimeout(function () { trigger.classList.remove("is-done"); }, 1400);
      } else if (label && previous !== "Copied") {
        label.textContent = "Copied";
        window.setTimeout(function () { label.textContent = previous; }, 1400);
      }
      toast("Copied to clipboard", "check");
    }
    function fallback() {
      var area = document.createElement("textarea");
      var ok = false;
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      try {
        ok = document.execCommand("copy");
      } catch (error) {
        ok = false;
      }
      area.remove();
      if (ok) {
        done();
      } else {
        toast("Couldn't copy — select the text instead", "alert");
      }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else {
      fallback();
    }
  }

  function onCopyClick(event) {
    var trigger = event.target.closest("[data-copy-target], [data-copy-text]");
    var source;
    if (!trigger) {
      return;
    }
    if (trigger.hasAttribute("data-copy-text")) {
      copyText(trigger.getAttribute("data-copy-text"), trigger);
      return;
    }
    source = $(trigger.getAttribute("data-copy-target"));
    if (source) {
      copyText(source.textContent.trim(), trigger);
    }
  }

  /* ------------------------------------------------------------ pages */

  function routeOf(hash) {
    var match;
    if (/^#kit=/.test(hash) || hash === "#paste" || hash === "#/check") {
      return "check";
    }
    match = /^#\/(how|guide|about|legal)$/.exec(hash);
    return match ? match[1] : "home";
  }

  function setMenu(open) {
    $("topbar").classList.toggle("is-open", open);
    $("menu-toggle").setAttribute("aria-expanded", open ? "true" : "false");
    $("menu-toggle").setAttribute("aria-label", open ? "Close menu" : "Open menu");
  }

  function showView(name, moveFocus) {
    var previous = state.view;
    var view = document.querySelector('[data-view="' + name + '"]');
    var heading;
    state.view = name;
    document.querySelectorAll("[data-view]").forEach(function (node) {
      node.hidden = node.getAttribute("data-view") !== name;
    });
    document.querySelectorAll("[data-nav]").forEach(function (link) {
      if (link.getAttribute("data-nav") === name) {
        link.setAttribute("aria-current", "page");
      } else {
        link.removeAttribute("aria-current");
      }
    });
    document.title = VIEW_TITLES[name] || VIEW_TITLES.home;
    setMenu(false);
    if (previous !== name) {
      replay(view);
      window.scrollTo(0, 0);
    }
    /* A report drawn while this page was hidden could not measure its graph labels: draw it again. */
    if (name === "check" && state.renderedHidden && state.report) {
      $("graph-svg").__kitwise = null;
      renderReport(state.report);
      applyCardFacts();
    }
    if (moveFocus) {
      heading = view.querySelector("h1");
      if (heading) {
        heading.focus({ preventScroll: true });
      }
    }
  }

  function onRoute() {
    var hash = String(window.location.hash || "");
    var route = routeOf(hash);
    var wanted = readHash();
    showView(route, true);
    if (route !== "check") {
      return;
    }
    if (wanted.kit && state.kitIds.indexOf(wanted.kit) !== -1) {
      selectTab("kits");
      if (wanted.kit !== state.selectedKit || state.mode !== "kit") {
        selectKit(wanted.kit, true);
      }
    } else if (wanted.paste) {
      selectTab("paste", true);
    }
  }

  /* The home page shows one real report, straight from the graph. */
  function renderPreview(report) {
    var host = $("home-preview");
    var cost = report.cost || {};
    var reqs = allRequirements(report);
    var focus = reqs.filter(function (req) { return req.fix && (req.evidence || []).length; })[0] || reqs[0];
    var head = el("div", "pv-head");
    var live = el("span", "pv-live");
    var verdict = el("div", "pv-verdict st-" + report.verdict);
    var badge = el("span", "verdict-badge pv-badge");
    var words = el("div");
    var stats = el("div", "pv-stats");
    var open = el("a", "btn btn-soft btn-sm pv-open");
    host.textContent = "";
    live.appendChild(el("span", "live-dot"));
    live.appendChild(document.createTextNode(window.KitwiseDemo ? "Relate demo report" : "Live from the graph"));
    head.appendChild(live);
    head.appendChild(el("span", "pv-kit", (report.kit && report.kit.name) || "Demo kit"));
    host.appendChild(head);
    badge.setAttribute("aria-hidden", "true");
    badge.className = "ro-window pv-badge st-" + report.verdict;
    badge.appendChild(el("span", "lamp st-" + report.verdict));
    badge.appendChild(el("span", "ro-word", verdictLabel(report.verdict)));
    words.appendChild(el("p", "verdict-label visually-hidden", verdictLabel(report.verdict)));
    words.appendChild(el("p", "pv-headline", report.headline || ""));
    verdict.appendChild(badge);
    verdict.appendChild(words);
    host.appendChild(verdict);
    [["Listed", cost.listed_total_usd, cost.listed_total_usd], ["To complete", cost.fixes_low_usd, cost.fixes_high_usd],
      ["Estimated", cost.estimated_low_usd, cost.estimated_high_usd]]
      .forEach(function (pair, index) {
        var tile = el("div", "pv-stat" + (index === 2 ? " is-total" : ""));
        tile.appendChild(el("span", null, pair[0]));
        tile.appendChild(el("strong", null, moneyRange(pair[1], pair[2])));
        stats.appendChild(tile);
      });
    host.appendChild(stats);
    if (focus && focus.fix && focus.fix.label) {
      host.appendChild(fixCallout(focus.fix));
    }
    if (focus && (focus.evidence || []).length) {
      host.appendChild(el("p", "pv-why", "Why: the " + (REQ_LABELS[focus.requirement] || "").toLowerCase() + " path in the graph"));
      host.appendChild(renderStrip(focus.evidence[0]));
    }
    open.href = "#kit=" + ((report.kit && report.kit.id) || "kit-b");
    open.appendChild(el("span", null, "Open this kit"));
    open.appendChild(icon("arrow-right"));
    host.appendChild(open);
  }

  function loadPreview() {
    return getJSON("/api/kits/kit-b/evaluate").then(renderPreview, function () {
      $("home-preview").textContent = "";
      $("home-preview").appendChild(el("p", "muted", "The live example will appear once the local graph answers."));
    });
  }

  /* ------------------------------------------------------------ boot */

  function readHash() {
    var hash = String(window.location.hash || "");
    var match = /^#kit=([a-z0-9-]{1,40})$/.exec(hash);
    if (match) {
      return { kit: match[1], paste: false };
    }
    return { kit: null, paste: hash === "#paste" };
  }

  function bindTabs() {
    var tablist = document.querySelector('[role="tablist"]');
    $("tab-kits").addEventListener("click", function () { selectTab("kits"); });
    $("tab-paste").addEventListener("click", function () { selectTab("paste"); });
    tablist.addEventListener("keydown", function (event) {
      var next = null;
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        next = event.target === $("tab-kits") ? $("tab-paste") : $("tab-kits");
      } else if (event.key === "Home") {
        next = $("tab-kits");
      } else if (event.key === "End") {
        next = $("tab-paste");
      }
      if (next) {
        event.preventDefault();
        next.focus();
        next.click();
      }
    });
    document.querySelectorAll("[data-goto]").forEach(function (node) {
      node.addEventListener("click", function () {
        selectTab(node.getAttribute("data-goto"), true);
      });
    });
  }

  function bindPaste() {
    var input = $("listings-input");
    $("add-listing").addEventListener("click", addFromBox);
    $("check-kit").addEventListener("click", checkNow);
    $("clear-all").addEventListener("click", clearAll);
    $("load-example").addEventListener("click", loadExample);
    $("listing-cards").addEventListener("click", onCardClick);
    $("listing-cards").addEventListener("keydown", onCardKeydown);
    input.addEventListener("paste", function (event) {
      var text = event.clipboardData ? event.clipboardData.getData("text") : "";
      if (input.value.trim() !== "" || !text || !text.trim()) {
        return;
      }
      event.preventDefault();
      addTexts(splitBlocks(text));
      input.value = "";
    });
    input.addEventListener("keydown", function (event) {
      if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
        event.preventDefault();
        addFromBox();
      }
    });
    input.addEventListener("input", function () {
      if (!input.value.trim()) {
        showLinkOnly(false);
      }
    });
    $("parser-select").addEventListener("change", function (event) {
      state.parser = event.target.value;
      updatePrivacy();
      if (state.mode === "paste" && state.cards.length) {
        scheduleCheck();
        applyCardFacts();
      }
    });
  }

  function bindResults() {
    $("kit-list").addEventListener("click", function (event) {
      var card = event.target.closest(".kit-card");
      if (!card || card.disabled) {
        return;
      }
      selectKit(card.getAttribute("data-kit-id"), true);
    });
    $("results").addEventListener("click", function (event) {
      var toggle = event.target.closest(".path-toggle");
      var confirmation = event.target.closest("[data-seller-mention]");
      if (toggle) {
        openPath(toggle);
      } else if (confirmation) {
        changeConfirmation(confirmation);
      }
    });
    $("show-whole-kit").addEventListener("click", function () {
      closePaths();
      drawGraph(null);
      $("graph-detail").textContent = "";
    });
    $("graph-expand").addEventListener("click", function () {
      setExpanded(!$("graph-view").classList.contains("is-expanded"));
    });
    $("retry").addEventListener("click", function () {
      if (state.lastRun) {
        state.lastRun();
      } else {
        window.location.reload();
      }
    });
    document.addEventListener("click", onCopyClick);
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && $("graph-view").classList.contains("is-expanded")) {
        setExpanded(false);
        $("graph-expand").focus();
      } else if (event.key === "Escape" && $("topbar").classList.contains("is-open")) {
        setMenu(false);
        $("menu-toggle").focus();
      }
    });
    $("theme-toggle").addEventListener("click", toggleTheme);
    window.addEventListener("hashchange", onRoute);
    $("menu-toggle").addEventListener("click", function () {
      setMenu(!$("topbar").classList.contains("is-open"));
    });
    document.addEventListener("click", function (event) {
      var target = event.target.closest("[data-scroll]");
      var section = target ? $(target.getAttribute("data-scroll")) : null;
      if (section) {
        section.scrollIntoView({ block: "start", behavior: reduceMotion() ? "auto" : "smooth" });
      }
    });
  }

  /* Show Ctrl instead of the Mac command key on other systems. */
  function setModifierKey() {
    var platform = String((navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "");
    if (!/mac|iphone|ipad/i.test(platform)) {
      document.querySelectorAll("[data-mod-key]").forEach(function (node) {
        node.textContent = "Ctrl";
      });
    }
  }

  function boot() {
    var start = readHash();
    showView(routeOf(String(window.location.hash || "")), false);
    setModifierKey();
    loadTheme();
    bindTabs();
    if (!window.KitwiseDemo) {
      bindPaste();
    }
    bindResults();
    renderCards();
    document.querySelector(".segmented").setAttribute("data-active", "kits");
    getJSON("/api/health").then(renderHealth).catch(function (error) {
      $("store-badge-text").textContent = window.KitwiseDemo ? "Demo reports unavailable" : "Local graph unavailable";
      showError(error);
    });
    /* The PC parts graph lives in its own store; its node count fills the home page band. */
    getJSON("/api/pc/health").then(function (health) {
      document.querySelectorAll("[data-pc-health]").forEach(function (node) {
        var value = health[node.getAttribute("data-pc-health")];
        if (value != null) {
          node.textContent = String(value);
        }
      });
    }).catch(function () { /* the PC store is optional */ });
    if (!window.KitwiseDemo) {
      getJSON("/api/parsers").then(renderParsers).catch(showError);
    }
    getJSON("/api/kits").then(function (kits) {
      var known = start.kit && kits.some(function (kit) { return kit.kit_id === start.kit; });
      renderKits(kits);
      if (start.paste) {
        state.mode = "paste";
        selectTab("paste");
        showEmpty();
        return loadPreview().then(prefetchKits);
      }
      return selectKit(known ? start.kit : "kit-b").then(loadPreview).then(prefetchKits);
    }).catch(showError);
  }

  boot();
}());
