/* KITWISE PC page. Every request stays on this origin. The graph decides; this file only shows it. */
(function () {
  "use strict";

  /* graph.js loads after this file and reads these columns: parts, chips, specs, then the board. */
  window.KitwiseGraphColumns = [
    ["Cpu", "Memory", "Gpu", "Storage", "Cooler", "Psu", "Case"],
    ["GpuChip", "CpuGeneration"],
    ["Socket", "Chipset", "MemoryType", "FormFactor", "PsuFormFactor", "StorageInterface"],
    ["Motherboard"]
  ];

  var EXAMPLE = [
    "Ryzen 7 7800X3D, boxed, never overclocked. $320",
    "MSI MAG B550 Tomahawk motherboard, BIOS updated. $90",
    "G.Skill Trident Z5 RGB 32GB (2x16GB) DDR5-6000 CL30. $85",
    "NVIDIA GeForce RTX 4070 Super Founders Edition, like new. $480"
  ].join("\n---\n");
  var REQ_LABELS = {
    processor: "Processor", memory: "RAM", graphics: "Graphics", storage: "Storage",
    cooling: "Cooling", "case": "Case", power: "Power"
  };
  var REQ_ICONS = {
    processor: "cpu", memory: "ram", graphics: "gpu", storage: "drive", cooling: "fan", "case": "tower", power: "plug"
  };
  var KIND_ICONS = {
    motherboard: "board", cpu: "cpu", memory: "ram", gpu: "gpu", storage: "drive", cooler: "fan", "case": "tower",
    psu: "plug"
  };
  /* Line drawings in the page's sprite (#d-...), one per kind of part. */
  var KIND_DRAWINGS = {
    motherboard: "board", cpu: "cpu", memory: "ram", gpu: "gpu", storage: "storage", cooler: "cooler", "case": "case",
    psu: "psu"
  };
  var STATUS = {
    OK: { icon: "check-circle", word: "OK" },
    WARN: { icon: "alert", word: "Warning" },
    MISSING: { icon: "x-circle", word: "Missing" },
    UNKNOWN: { icon: "help", word: "Unknown" }
  };
  var VERDICT_ICONS = { READY: "check-circle", NEEDS_PARTS: "wrench", UNKNOWN: "help", NO_BODY: "board" };
  var VERDICT_WORDS = { READY: "Ready", NEEDS_PARTS: "Needs parts", UNKNOWN: "Unknown", NO_BODY: "No motherboard" };
  var OUTCOMES = {
    fits: { word: "Fits", tone: "yes", icon: "check" },
    incompatible: { word: "Won't fit", tone: "no", icon: "x" },
    unknown: { word: "Still unknown", tone: "maybe", icon: "help" }
  };
  var CAVEAT_TAGS = {
    integrated_graphics: "Built-in graphics",
    bios_updated_per_listing: "BIOS updated (per listing)",
    mounting_kit_per_listing: "Mounting kit included (per listing)",
    too_many_modules: "More sticks than slots",
    radiator_fit_unknown: "Radiator fit unknown"
  };
  var THEME_KEY = "kitwise-theme";
  var EMPTY_GRAPH = { nodes: [], edges: [] };
  var SVG_NS = document.querySelector(".icon-sprite").namespaceURI;
  var state = { report: null, source: null, evidence: {}, kitInfo: {}, nextEvidence: 1 };

  /* ------------------------------------------------------------ small helpers */

  function $(id) { return document.getElementById(id); }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text != null) { node.textContent = text; }
    return node;
  }

  function icon(name, className) {
    var svg = document.createElementNS(SVG_NS, "svg");
    var use = document.createElementNS(SVG_NS, "use");
    svg.setAttribute("class", "icon" + (className ? " " + className : ""));
    svg.setAttribute("aria-hidden", "true");
    use.setAttribute("href", "#i-" + name);
    svg.appendChild(use);
    return svg;
  }

  function drawing(name) {
    var svg = document.createElementNS(SVG_NS, "svg");
    var use = document.createElementNS(SVG_NS, "use");
    svg.setAttribute("class", "drawing");
    svg.setAttribute("viewBox", "0 0 64 44");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    use.setAttribute("href", "#d-" + name);
    svg.appendChild(use);
    return svg;
  }

  function withIcon(node, name, text) {
    node.appendChild(icon(name));
    node.appendChild(document.createTextNode(text));
    return node;
  }

  function button(className, iconName, text, attrs) {
    var node = el("button", className);
    node.type = "button";
    if (iconName) { node.appendChild(icon(iconName)); }
    node.appendChild(document.createTextNode(text));
    Object.keys(attrs || {}).forEach(function (key) { node.setAttribute(key, attrs[key]); });
    return node;
  }

  function money(amount) {
    var value = Math.round(Number(amount) || 0);
    return "$" + value.toLocaleString("en-US");
  }

  function moneyRange(low, high) {
    var a = Math.round(Number(low) || 0);
    var b = Math.round(Number(high) || 0);
    return a === b ? money(a) : money(a) + "\u2013" + money(b).slice(1);
  }

  function plural(count, one, many) { return count + " " + (count === 1 ? one : many); }

  function getJSON(url, options) {
    if (window.KitwiseDemo) {
      return window.KitwiseDemo.getJSON(url, options);
    }
    return fetch(url, options).then(function (response) {
      return response.json().then(function (payload) {
        if (!response.ok) {
          throw new Error((payload && payload.error && payload.error.message) || ("HTTP " + response.status));
        }
        return payload;
      });
    });
  }

  function postJSON(url, payload) {
    return getJSON(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  function toast(message) {
    var host = $("toast");
    host.textContent = message;
    host.classList.add("show");
    window.setTimeout(function () { host.classList.remove("show"); }, 2200);
  }

  /* ------------------------------------------------------------ theme */

  function currentTheme() {
    var set = document.documentElement.getAttribute("data-theme");
    if (set === "dark" || set === "light") { return set; }
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function loadTheme() {
    var saved = null;
    try { saved = window.localStorage.getItem(THEME_KEY); } catch (error) { saved = null; }
    if (saved === "dark" || saved === "light") { document.documentElement.setAttribute("data-theme", saved); }
  }

  function toggleTheme() {
    var next = currentTheme() === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try { window.localStorage.setItem(THEME_KEY, next); } catch (error) { /* not remembered */ }
  }

  function setMenu(open) {
    $("topbar").classList.toggle("is-open", open);
    $("menu-toggle").setAttribute("aria-expanded", open ? "true" : "false");
    $("menu-toggle").setAttribute("aria-label", open ? "Close menu" : "Open menu");
  }

  /* ------------------------------------------------------------ states */

  function showError(error) {
    $("empty-state").hidden = true;
    $("report").hidden = true;
    $("error-alert").hidden = false;
    $("error-text").textContent = error && error.message ? error.message :
      "Can't reach the local KITWISE server. Is python -m kitwise serve still running?";
  }

  function selectTab(name) {
    ["kits", "paste"].forEach(function (tab) {
      var on = tab === name;
      $("tab-" + tab).setAttribute("aria-selected", on ? "true" : "false");
      $("tab-" + tab).tabIndex = on ? 0 : -1;
      $("panel-" + tab).hidden = !on;
    });
  }

  /* ------------------------------------------------------------ evidence and graph */

  function drawGraph(highlight) {
    var graph = (state.report && state.report.graph) || EMPTY_GRAPH;
    var count = (graph.nodes || []).length;
    $("graph-count").textContent = plural(count, "node", "nodes") + " · " +
      plural((graph.edges || []).length, "relationship", "relationships") + " from data/pc.rl";
    $("show-whole-kit").disabled = !highlight;
    if (window.KitwiseGraph) { window.KitwiseGraph.render($("graph-svg"), graph, highlight || null); }
  }

  function pathText(segment) {
    var nodes = segment.nodes || [];
    var parts = nodes.length ? [nodes[0].name] : [];
    (segment.rels || []).forEach(function (rel, index) {
      var target = nodes[index + 1] ? nodes[index + 1].name : "";
      parts.push(rel.forward ? "-" + rel.type + "→ " + target : "←" + rel.type + "- " + target);
    });
    return parts.join(" ");
  }

  function evidenceButton(segments) {
    var kept = (segments || []).filter(function (segment) { return segment && (segment.nodes || []).length; });
    var id;
    if (!kept.length) { return null; }
    id = "e" + state.nextEvidence++;
    state.evidence[id] = kept;
    return button("btn btn-ghost btn-sm", "route", "Show graph path", {
      "data-evidence": id, title: kept.map(pathText).join("\n")
    });
  }

  function showEvidence(id) {
    var segments = state.evidence[id];
    if (!segments || !window.KitwiseGraph) { return; }
    drawGraph(window.KitwiseGraph.highlightFromEvidence(state.report.graph, segments));
    $("graph-view").scrollIntoView({ behavior: "smooth", block: "center" });
  }

  /* ------------------------------------------------------------ report */

  function statusChip(status) {
    var meta = STATUS[status] || { icon: "help", word: status || "" };
    var chip = el("span", "status st-" + status);
    chip.appendChild(icon(meta.icon));
    chip.appendChild(document.createTextNode(meta.word));
    return chip;
  }

  function cardHead(host, iconName, title, sub) {
    var head = el("div", "card-head");
    var text = el("div");
    var heading = el("h2");
    heading.appendChild(icon(iconName));
    heading.appendChild(document.createTextNode(title));
    text.appendChild(heading);
    if (sub) { text.appendChild(el("p", "card-sub", sub)); }
    head.appendChild(text);
    host.appendChild(head);
  }

  /* One cell of the spec plate under the readout. */
  function plateCell(label, value, note, extra) {
    var cell = el("div", "plate-cell" + (extra ? " " + extra : ""));
    cell.appendChild(el("dt", null, label));
    cell.appendChild(el("dd", null, value));
    if (note) { cell.appendChild(el("small", null, note)); }
    return cell;
  }

  function allRequirements(report) {
    return (report.bodies || []).reduce(function (all, body) { return all.concat(body.requirements || []); }, []);
  }

  function renderVerdict(report) {
    var host = $("verdict");
    var cost = report.cost || {};
    var verdict = report.verdict || "";
    var head = el("div", "ro-head");
    var main = el("div", "ro-main");
    var readout = el("div", "ro-window st-" + verdict);
    var words = el("div");
    var plate = el("dl", "plate");
    var reqs = allRequirements(report);
    var fixes = (report.fixes || []).length;
    var list, working;
    host.className = "card verdict st-" + verdict;
    host.textContent = "";
    head.appendChild(el("p", "eyebrow", (report.kit && report.kit.name) || "Your listings"));
    head.appendChild(el("span", "chip-soft", "Checked in the graph"));
    if (!cost.complete) { head.appendChild(el("span", "chip-soft", "Not final: unknowns or unpriced listings")); }
    host.appendChild(head);
    readout.setAttribute("aria-hidden", "true");
    readout.appendChild(el("span", "lamp st-" + verdict));
    readout.appendChild(el("span", "ro-word", (VERDICT_WORDS[verdict] || verdict).toUpperCase()));
    main.appendChild(readout);
    words.appendChild(el("p", "verdict-label visually-hidden", VERDICT_WORDS[verdict] || verdict));
    words.appendChild(el("h2", "verdict-headline", report.headline || ""));
    main.appendChild(words);
    host.appendChild(main);
    plate.appendChild(plateCell("Listed", money(cost.listed_total_usd), plural((report.listings || []).length, "listing", "listings") +
      (cost.unpriced_listings ? " · " + cost.unpriced_listings + " unpriced" : "")));
    plate.appendChild(plateCell("To complete", moneyRange(cost.fixes_low_usd, cost.fixes_high_usd),
      fixes ? plural(fixes, "part", "parts") + " to buy" : "Nothing to buy"));
    plate.appendChild(plateCell("Estimated", moneyRange(cost.estimated_low_usd, cost.estimated_high_usd),
      cost.complete ? "Build total" : "Not final", "is-total"));
    if (Number(cost.avoidable_spend_usd) > 0) {
      plate.appendChild(plateCell("Avoidable", money(cost.avoidable_spend_usd), "Spent on parts that won't work", "is-avoid"));
    }
    host.appendChild(plate);
    if (reqs.length) {
      list = el("ol", "channels");
      working = reqs.filter(function (req) { return req.status === "OK" || req.status === "WARN"; }).length;
      list.setAttribute("aria-label", working + " of " + reqs.length + " checks work");
      (report.bodies || []).forEach(function (board) {
        (board.requirements || []).forEach(function (req, index) {
          var item = el("li", "ch st-" + req.status);
          item.setAttribute("data-requirement", req.requirement || "");
          item.title = (REQ_LABELS[req.requirement] || req.requirement) + ": " + ((STATUS[req.status] || {}).word || req.status);
          item.appendChild(el("span", "ch-code", "CH" + (index + 1)));
          item.appendChild(el("span", "lamp st-" + req.status));
          item.appendChild(el("span", "ch-name", REQ_LABELS[req.requirement] || req.requirement));
          list.appendChild(item);
        });
      });
      list.appendChild(el("li", "ch-sum", working + " of " + reqs.length + " work"));
      host.appendChild(list);
    }
    host.style.animation = "none";
    void host.offsetWidth;
    host.style.animation = "";
  }

  function renderRequirement(requirement, index) {
    var row = el("div", "req st-" + requirement.status);
    var head = el("div", "req-head");
    var label = el("span", "req-name");
    var proof = evidenceButton(requirement.evidence);
    var foot, callout, text, fix = requirement.fix;
    head.appendChild(el("span", "ch-code", "CH" + (index + 1)));
    label.appendChild(document.createTextNode(REQ_LABELS[requirement.requirement] || requirement.requirement));
    head.appendChild(label);
    head.appendChild(statusChip(requirement.status));
    row.appendChild(head);
    row.appendChild(el("p", "req-detail", requirement.detail || ""));
    (requirement.caveats || []).forEach(function (caveat) {
      if (CAVEAT_TAGS[caveat]) { row.appendChild(withIcon(el("span", "tag"), "info", CAVEAT_TAGS[caveat])); }
    });
    if (requirement.fix && requirement.fix.label) {
      callout = el("div", "fix-callout");
      text = el("p", "fix-text");
      callout.appendChild(drawing(KIND_DRAWINGS[fix.kind] || "board"));
      text.appendChild(el("small", null, "Cheapest fix"));
      text.appendChild(el("span", "fix-name", fix.name || fix.label));
      if (fix.name && fix.label) { text.appendChild(el("span", "fix-why", fix.label)); }
      callout.appendChild(text);
      callout.appendChild(el("span", "price", moneyRange(requirement.fix.used_price_low_usd, requirement.fix.used_price_high_usd) + (requirement.fix.price_basis === "estimate" ? " est." : "")));
      row.appendChild(callout);
    }
    if (proof) {
      foot = el("div", "req-foot");
      foot.appendChild(proof);
      row.appendChild(foot);
    }
    return row;
  }

  function renderBodies(report) {
    var host = $("bodies");
    host.textContent = "";
    (report.bodies || []).forEach(function (board) {
      var card = el("article", "card body-card");
      var head = el("div", "body-head");
      var title = el("div", "body-title");
      var mark = el("span", "body-icon");
      var text = el("div");
      var grid = el("div", "req-grid");
      var reqs = board.requirements || [];
      var attention = reqs.filter(function (req) { return req.status !== "OK"; }).length;
      mark.setAttribute("aria-hidden", "true");
      mark.appendChild(drawing("board"));
      text.appendChild(el("h3", null, board.name || "Motherboard"));
      text.appendChild(el("p", null, plural(reqs.length, "check", "checks") + " · " + (attention ? attention + " need attention" : "all clear")));
      title.appendChild(mark);
      title.appendChild(text);
      head.appendChild(title);
      card.appendChild(head);
      reqs.forEach(function (requirement, index) { grid.appendChild(renderRequirement(requirement, index)); });
      card.appendChild(grid);
      host.appendChild(card);
    });
  }

  function actionRow(iconName, tone, title, sub, text, art) {
    var row = el("li", "row");
    var mark = el("span", "row-icon" + (tone ? " " + tone : ""));
    var body = el("div", "row-body");
    mark.appendChild(art ? drawing(art) : icon(iconName));
    if (sub) { body.appendChild(el("p", "row-sub", sub)); }
    body.appendChild(el("p", "row-title", title || ""));
    if (text) { body.appendChild(el("p", "row-text", text)); }
    row.appendChild(mark);
    row.appendChild(body);
    return { row: row, body: body };
  }

  function renderFixes(report) {
    var host = $("fixes");
    var fixes = report.fixes || [];
    var list = el("ul", "rows");
    var total = el("div", "total-row");
    host.textContent = "";
    host.hidden = fixes.length === 0;
    if (!fixes.length) { return; }
    cardHead(host, "cart", "Cheapest fixes", "Each fix fits the parts listed and the fixes before it");
    fixes.forEach(function (fix) {
      var item = actionRow(KIND_ICONS[fix.kind] || "cart", "", fix.name, null, fix.label, KIND_DRAWINGS[fix.kind]);
      item.row.appendChild(el("span", "price", moneyRange(fix.used_price_low_usd, fix.used_price_high_usd) + (fix.price_basis === "estimate" ? " est." : "")));
      list.appendChild(item.row);
    });
    host.appendChild(list);
    total.appendChild(el("span", null, "To complete the build"));
    total.appendChild(el("span", "price", moneyRange((report.cost || {}).fixes_low_usd, (report.cost || {}).fixes_high_usd)));
    host.appendChild(total);
    host.appendChild(el("p", "card-sub", ((report.prices || {}).note || "") +
      " \u201cest.\u201d marks a range estimated from new prices."));
  }

  function renderIncompatible(report) {
    var host = $("wont-work");
    var items = report.incompatible_items || [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) { return; }
    cardHead(host, "x-circle", "Won't work", "No motherboard in these listings can use these");
    items.forEach(function (item) {
      var ids = item.listing_ids || [];
      var built = actionRow(KIND_ICONS[item.kind] || "x-circle", "c-missing", item.name,
        ids.length ? (ids.length === 1 ? "Listing " : "Listings ") + ids.join(", ") : null, item.detail, KIND_DRAWINGS[item.kind]);
      var proof = evidenceButton(item.evidence);
      var actions;
      if (proof) {
        actions = el("div", "row-actions");
        actions.appendChild(proof);
        built.body.appendChild(actions);
      }
      list.appendChild(built.row);
    });
    host.appendChild(list);
  }

  function whatIfTable(rows) {
    var table = el("table", "what-if");
    var head = el("tr");
    var tbody = el("tbody");
    var thead = el("thead");
    table.appendChild(el("caption", "visually-hidden", "What happens for each possible version"));
    head.appendChild(el("th", null, "If it's…"));
    head.appendChild(el("th", null, "In this build"));
    thead.appendChild(head);
    table.appendChild(thead);
    rows.forEach(function (row) {
      var tr = el("tr");
      var name = el("th", null, row.name || "");
      var cell = el("td");
      var meta = OUTCOMES[row.outcome] || OUTCOMES.unknown;
      var badge = el("span", "fit " + meta.tone);
      name.scope = "row";
      badge.appendChild(icon(meta.icon));
      badge.appendChild(document.createTextNode(meta.word));
      cell.appendChild(badge);
      tr.appendChild(name);
      tr.appendChild(cell);
      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    return table;
  }

  function renderUnknowns(report) {
    var host = $("ask-seller");
    var items = report.unknowns || [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) { return; }
    cardHead(host, "message", "Ask the seller", "KITWISE does not guess: these need an answer first");
    items.forEach(function (item) {
      var sub = (item.listing_id ? "Listing " + item.listing_id + " · " : "") + "“" + (item.text || "") + "”";
      var built = actionRow("help", "c-unknown", item.ask_seller, sub, null);
      var actions = el("div", "row-actions");
      actions.appendChild(button("btn btn-soft btn-sm", "copy", "Copy question", { "data-copy-text": item.ask_seller || "" }));
      built.body.appendChild(actions);
      if (item.what_if && item.what_if.length) { built.body.appendChild(whatIfTable(item.what_if)); }
      if (item.id && item.reason === "ambiguous" && (item.candidates || []).length) {
        var choices = el("div", "row-actions");
        built.body.appendChild(el("p", "row-text", "Select the version the seller confirms."));
        item.candidates.forEach(function (candidate) {
          choices.appendChild(button("btn btn-soft btn-sm seller-choice", "check", candidate.name, {
            "data-seller-mention": item.id, "data-seller-text": item.text, "data-seller-product": candidate.product_id
          }));
        });
        built.body.appendChild(choices);
      }
      if ((item.did_you_mean || []).length) {
        var dym = el("div", "dym");
        dym.appendChild(el("p", "dym-title", "Did you mean"));
        item.did_you_mean.forEach(function (suggestion) {
          var line = el("div", "dym-item");
          line.appendChild(el("span", "chip", suggestion.name + "?"));
          dym.appendChild(line);
        });
        built.body.appendChild(dym);
      }
      list.appendChild(built.row);
    });
    host.appendChild(list);
  }

  function renderSuggestions(report) {
    var host = $("suggestions");
    var items = report.verdict === "NO_BODY" ? (report.body_suggestions || []) : [];
    var list = el("ul", "rows");
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) { return; }
    cardHead(host, "board", "Motherboards that fit these parts", "The cheapest boards the graph finds");
    items.forEach(function (item) {
      var note = "Fits all " + plural(Number(item.fitting_parts) || 0, "listed part", "listed parts") +
        (item.bios_update ? " · may need a BIOS update" : "");
      var built = actionRow("board", "", item.body_name, note, null);
      built.row.appendChild(el("span", "price", "~" + moneyRange(item.used_price_low_usd, item.used_price_high_usd)));
      list.appendChild(built.row);
    });
    host.appendChild(list);
  }

  function renderReport(report) {
    state.report = report;
    state.evidence = {};
    $("empty-state").hidden = true;
    $("error-alert").hidden = true;
    $("report").hidden = false;
    renderVerdict(report);
    renderBodies(report);
    renderFixes(report);
    renderIncompatible(report);
    renderUnknowns(report);
    renderSuggestions(report);
    drawGraph(null);
  }

  /* ------------------------------------------------------------ kits and paste */

  function paintKit(card, report) {
    card.setAttribute("data-verdict", report.verdict);
    card.querySelector(".kit-meta").textContent = card.getAttribute("data-count") + " · " +
      (VERDICT_WORDS[report.verdict] || report.verdict);
  }

  function selectKit(id, choices) {
    var url = "/api/pc/kits/" + encodeURIComponent(id) + "/evaluate";
    var request = choices && choices.length ? postJSON(url, { confirmations: choices }) : getJSON(url);
    state.source = { kind: "kit", id: id, choices: choices || [] };
    if (window.history && window.history.replaceState) { window.history.replaceState(null, "", "#kit=" + id); }
    Array.prototype.forEach.call(document.querySelectorAll(".kit-card"), function (card) {
      var selected = card.getAttribute("data-kit-id") === id;
      card.setAttribute("aria-pressed", selected ? "true" : "false");
      if (selected && window.matchMedia("(max-width: 1099px)").matches) {
        $("kit-list").scrollTop = card.offsetTop;
      }
    });
    return request.then(renderReport).catch(showError);
  }

  function renderKits(rows) {
    var host = $("kit-list");
    host.textContent = "";
    (rows || []).forEach(function (kit) {
      var card = el("button", "kit-card");
      var holder = el("span", "kit-icon");
      card.type = "button";
      card.setAttribute("data-kit-id", kit.kit_id);
      card.setAttribute("data-count", plural(Number(kit.listings) || 0, "listing", "listings"));
      card.setAttribute("aria-pressed", "false");
      holder.setAttribute("aria-hidden", "true");
      holder.appendChild(icon("tower"));
      card.appendChild(holder);
      card.appendChild(el("span", "kit-name", kit.name));
      card.appendChild(el("span", "kit-blurb", kit.blurb));
      card.appendChild(el("span", "kit-meta", card.getAttribute("data-count")));
      host.appendChild(card);
    });
    /* The server answers one request at a time: fill the verdict badges in order. */
    (rows || []).reduce(function (chain, kit) {
      return chain.then(function () {
        return getJSON("/api/pc/kits/" + encodeURIComponent(kit.kit_id) + "/evaluate").then(function (report) {
          paintKit(host.querySelector('[data-kit-id="' + kit.kit_id + '"]'), report);
        }, function () { return null; });
      });
    }, Promise.resolve());
  }

  function checkPasted(choices) {
    var text = $("listings-input").value;
    if (!text.trim()) {
      toast("Paste at least one listing first.");
      return Promise.resolve();
    }
    state.source = { kind: "paste", text: text, choices: choices || [] };
    return postJSON("/api/pc/evaluate", { text: text, confirmations: choices || [] }).then(function (payload) {
      renderReport(payload.report);
    }).catch(showError);
  }

  function confirmChoice(target) {
    var choice = {
      mention_id: target.getAttribute("data-seller-mention"),
      text: target.getAttribute("data-seller-text"),
      product_id: target.getAttribute("data-seller-product")
    };
    var source = state.source || {};
    var choices = (source.choices || []).filter(function (item) { return item.mention_id !== choice.mention_id; });
    choices.push(choice);
    if (source.kind === "kit") { return selectKit(source.id, choices); }
    return checkPasted(choices);
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { toast("Copied"); }, function () { toast(text); });
    } else {
      toast(text);
    }
  }

  function onClick(event) {
    var target = event.target.closest ? event.target.closest("button") : null;
    if (!target) { return; }
    if (target.id === "theme-toggle") { toggleTheme(); return; }
    if (target.id === "menu-toggle") { setMenu(!$("topbar").classList.contains("is-open")); return; }
    if (target.id === "tab-kits" || target.id === "tab-paste") { selectTab(target.id.slice(4)); return; }
    if (target.id === "load-example") { $("listings-input").value = EXAMPLE; return; }
    if (target.id === "check-pasted") { checkPasted([]); return; }
    if (target.id === "show-whole-kit") { drawGraph(null); return; }
    if (target.classList.contains("kit-card")) { selectKit(target.getAttribute("data-kit-id"), []); return; }
    if (target.hasAttribute("data-evidence")) { showEvidence(target.getAttribute("data-evidence")); return; }
    if (target.hasAttribute("data-seller-mention")) { confirmChoice(target); return; }
    if (target.hasAttribute("data-copy-text")) { copyText(target.getAttribute("data-copy-text")); }
  }

  function boot() {
    loadTheme();
    document.addEventListener("click", onClick);
    getJSON("/api/pc/health").then(function (health) {
      var text = health.store + " · Relate " + health.relate_version + " · " +
        Number(health.nodes).toLocaleString("en-US") + " nodes · read-only";
      $("store-badge-text").textContent = text;
      document.querySelectorAll("[data-store-text]").forEach(function (node) { node.textContent = text; });
      document.querySelectorAll(".store-pill").forEach(function (node) { node.classList.add("is-live"); });
    }).catch(function (error) {
      $("store-badge-text").textContent = window.KitwiseDemo ? "Demo reports unavailable" : "PC store not open";
      showError(error);
    });
    getJSON("/api/pc/kits").then(function (rows) {
      var wanted = /^#kit=([a-z0-9-]{1,40})$/.exec(window.location.hash || "");
      renderKits(rows);
      /* "/pc#kit=pc-c" opens that demo build: a link that shows one verdict. */
      if (wanted && (rows || []).some(function (kit) { return kit.kit_id === wanted[1]; })) {
        selectKit(wanted[1], []);
      } else if (window.KitwiseDemo && rows.some(function (kit) { return kit.kit_id === "pc-e"; })) {
        selectKit("pc-e", []);
      }
    }).catch(showError);
  }

  document.addEventListener("DOMContentLoaded", boot);
}());
