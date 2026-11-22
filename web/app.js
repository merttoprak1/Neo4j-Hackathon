/* Local kit page. Every request stays on this origin. The graph decides. */
(function () {
  "use strict";

  var EXAMPLE_LISTINGS = [
    "Canon EOS R6 body, battery and charger included, $1,100",
    "Canon RF 50mm f/1.8 STM $140",
    "SanDisk Extreme PRO 128GB SDXC $20"
  ];
  var REQ_LABELS = {
    lens: "Lens",
    battery: "Battery",
    charging: "Charging",
    memory_card: "Memory card"
  };
  var PARSER_LABELS = { rules: "Rules", anthropic: "Anthropic", openai: "OpenAI", ollama: "Ollama" };
  var LINK_ONLY_MESSAGE = "Paste the listing's text (title and description), not its link — KITWISE works offline.";

  var state = {
    cards: [],
    nextId: 1,
    parser: "rules",
    report: null,
    parsed: null,
    mode: "kit",
    selectedKit: null,
    loading: false,
    timer: null,
    editing: null,
    checkGen: 0,
    evidence: {}
  };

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

  function money(amount) {
    var rounded = Math.round(Number(amount) || 0);
    var sign = rounded < 0 ? "-" : "";
    var digits = String(Math.abs(rounded));
    return sign + "$" + digits.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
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

  function cap(word) {
    var text = String(word || "");
    if (!text) {
      return "";
    }
    return text.charAt(0).toUpperCase() + text.slice(1);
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
    });
  }

  function postJSON(url, payload) {
    return getJSON(url, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Accept": "application/json" },
      body: JSON.stringify(payload)
    });
  }

  function setBusy(busy) {
    state.loading = busy;
    document.getElementById("loading").hidden = !busy;
    document.querySelectorAll("[data-lock]").forEach(function (node) {
      node.disabled = busy;
    });
    if (busy) {
      document.getElementById("error-alert").hidden = true;
      document.getElementById("empty-state").hidden = true;
      document.getElementById("report").hidden = true;
    }
  }

  function showError(error) {
    var alert = document.getElementById("error-alert");
    setBusy(false);
    alert.hidden = false;
    alert.textContent = (error && error.message) || "The request failed.";
    document.getElementById("loading").hidden = true;
    if (state.report) {
      document.getElementById("report").hidden = false;
    } else {
      document.getElementById("report").hidden = true;
      document.getElementById("empty-state").hidden = true;
    }
  }

  function showEmpty() {
    document.getElementById("report").hidden = true;
    document.getElementById("empty-state").hidden = false;
    document.getElementById("error-alert").hidden = true;
    document.getElementById("loading").hidden = true;
  }

  function selectTab(name) {
    var kits = name === "kits";
    var tabKits = document.getElementById("tab-kits");
    var tabPaste = document.getElementById("tab-paste");
    tabKits.setAttribute("aria-selected", kits ? "true" : "false");
    tabPaste.setAttribute("aria-selected", kits ? "false" : "true");
    tabKits.tabIndex = kits ? 0 : -1;
    tabPaste.tabIndex = kits ? -1 : 0;
    document.getElementById("panel-kits").hidden = !kits;
    document.getElementById("panel-paste").hidden = kits;
  }

  function markSelectedKit() {
    document.querySelectorAll(".kit-card").forEach(function (card) {
      var on = state.mode === "kit" && card.getAttribute("data-kit-id") === state.selectedKit;
      card.setAttribute("aria-pressed", on ? "true" : "false");
    });
  }

  function renderHealth(health) {
    document.getElementById("store-badge").textContent =
      (health.store || "data/kitwise.rl") + " · Relate " + (health.relate_version || "") +
      " · " + health.nodes + " nodes · " + health.relationships + " relationships · read-only";
  }

  function renderParsers(parsers) {
    var select = document.getElementById("parser-select");
    select.textContent = "";
    Object.keys(PARSER_LABELS).forEach(function (name) {
      var info = parsers[name] || { available: false, reason: "unavailable" };
      var option = document.createElement("option");
      option.value = name;
      option.disabled = !info.available;
      option.textContent = info.available && name !== "rules" ?
        PARSER_LABELS[name] :
        (name === "rules" ? "Rules (offline)" : PARSER_LABELS[name] + " (" + info.reason + ")");
      if (name === "rules") {
        option.selected = true;
        option.textContent = info.available ? "Rules (offline)" : "Rules (" + info.reason + ")";
      }
      select.appendChild(option);
    });
    state.parser = select.value || "rules";
    updatePrivacy();
  }

  function updatePrivacy() {
    var note = document.getElementById("privacy-note");
    var name = state.parser;
    if (name === "ollama") {
      note.hidden = false;
      note.textContent = "Listing text stays on this machine and is sent only to local Ollama.";
    } else if (name === "anthropic" || name === "openai") {
      note.hidden = false;
      note.textContent = "Listing text will be sent to " + PARSER_LABELS[name] + ".";
    } else {
      note.hidden = true;
      note.textContent = "";
    }
  }

  function renderKits(rows) {
    var host = document.getElementById("kit-list");
    var kits = (rows || []).slice().sort(function (a, b) {
      return String(a.kit_id).localeCompare(String(b.kit_id));
    });
    host.textContent = "";
    kits.forEach(function (kit) {
      var button = document.createElement("button");
      var count = Number(kit.listings) || 0;
      button.type = "button";
      button.className = "kit-card";
      button.setAttribute("data-lock", "1");
      button.setAttribute("data-kit-id", kit.kit_id);
      button.setAttribute("aria-pressed", "false");
      button.appendChild(el("span", "kit-name", kit.name));
      button.appendChild(el("span", "kit-blurb", kit.blurb));
      button.appendChild(el("span", "kit-count", count + (count === 1 ? " listing" : " listings")));
      button.appendChild(el("span", "selected-flag", "Selected"));
      if (state.loading) {
        button.disabled = true;
      }
      host.appendChild(button);
    });
    markSelectedKit();
  }

  function scheduleCheck() {
    if (state.timer) {
      window.clearTimeout(state.timer);
    }
    state.timer = window.setTimeout(function () {
      state.timer = null;
      runCheck();
    }, 400);
  }

  function checkNow() {
    if (state.timer) {
      window.clearTimeout(state.timer);
      state.timer = null;
    }
    runCheck();
  }

  function addTexts(texts) {
    var added = false;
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
      state.nextId += 1;
      added = true;
    });
    var message = document.getElementById("link-only");
    if (sawLink) {
      message.hidden = false;
      message.textContent = LINK_ONLY_MESSAGE;
    } else if (added) {
      message.hidden = true;
    }
    if (!added) {
      return;
    }
    state.editing = null;
    renderCards();
    scheduleCheck();
  }

  function addFromBox() {
    var input = document.getElementById("listings-input");
    if (!input.value.trim()) {
      return;
    }
    addTexts(splitBlocks(input.value));
    input.value = "";
  }

  function renderCards() {
    var host = document.getElementById("listing-cards");
    host.textContent = "";
    state.cards.forEach(function (card, index) {
      host.appendChild(buildCard(card, index));
    });
    applyCardFacts();
  }

  function buildCard(card, index) {
    var article = el("article", "listing-card");
    var head = el("div", "card-head");
    var lines = card.text.split(/\n/);
    var preview = (card.open ? lines : lines.slice(0, 3)).join("\n");
    article.setAttribute("data-card-id", String(card.id));
    head.appendChild(el("h3", null, "Listing " + (index + 1)));
    if (state.editing === card.id) {
      article.appendChild(head);
      var editor = document.createElement("textarea");
      editor.value = card.text;
      editor.rows = 6;
      editor.setAttribute("aria-label", "Edit listing " + (index + 1));
      var actions = el("div", "row-actions");
      var save = el("button", "primary", "Save");
      var cancel = el("button", null, "Cancel");
      save.type = "button";
      cancel.type = "button";
      save.setAttribute("data-action", "save");
      cancel.setAttribute("data-action", "cancel");
      save.setAttribute("data-lock", "1");
      cancel.setAttribute("data-lock", "1");
      if (state.loading) {
        save.disabled = true;
        cancel.disabled = true;
      }
      actions.appendChild(save);
      actions.appendChild(cancel);
      article.appendChild(editor);
      article.appendChild(actions);
      return article;
    }
    var edit = el("button", null, "Edit");
    var remove = el("button", null, "✕");
    edit.type = "button";
    remove.type = "button";
    edit.setAttribute("data-action", "edit");
    remove.setAttribute("data-action", "remove");
    remove.setAttribute("aria-label", "Remove listing " + (index + 1));
    edit.setAttribute("data-lock", "1");
    remove.setAttribute("data-lock", "1");
    if (state.loading) {
      edit.disabled = true;
      remove.disabled = true;
    }
    head.appendChild(edit);
    head.appendChild(remove);
    article.appendChild(head);
    article.appendChild(el("pre", "listing-text", preview));
    if (lines.length > 3) {
      var toggle = el("button", null, card.open ? "show less" : "show all");
      toggle.type = "button";
      toggle.setAttribute("data-action", "toggle-text");
      article.appendChild(toggle);
    }
    article.appendChild(el("p", "price", "Checking price…"));
    article.appendChild(el("ul", "chips"));
    article.appendChild(el("p", "multi-note"));
    return article;
  }

  function cardArticle(id) {
    return document.querySelector('.listing-card[data-card-id="' + id + '"]');
  }

  function applyCardFacts() {
    state.cards.forEach(function (card, index) {
      var article = cardArticle(card.id);
      var listing = state.report && state.mode === "paste" && state.report.listings ?
        state.report.listings[index] : null;
      var price;
      var chips;
      var note;
      var bodies;
      if (!article || state.editing === card.id) {
        return;
      }
      price = article.querySelector(".price");
      chips = article.querySelector(".chips");
      note = article.querySelector(".multi-note");
      if (!listing) {
        return;
      }
      if (listing.price_usd == null) {
        price.textContent = "no price found — cost will be marked not final";
      } else {
        price.textContent = money(listing.price_usd);
      }
      chips.textContent = "";
      (listing.offers || []).forEach(function (offer) {
        var item = el("li", "chip");
        item.appendChild(document.createTextNode((offer.name || offer.product_id || "Item") + " "));
        item.appendChild(el("span", "kind", offer.kind || ""));
        chips.appendChild(item);
      });
      (listing.unresolved || []).forEach(function (mention) {
        chips.appendChild(el("li", "chip dashed", mention.text || ""));
      });
      bodies = (listing.offers || []).filter(function (offer) {
        return offer.kind === "body";
      });
      note.textContent = bodies.length >= 2 ?
        "This looks like more than one listing — paste them one at a time for accurate prices and accessories." :
        "";
    });
  }

  function runCheck() {
    var gen;
    state.mode = "paste";
    state.selectedKit = null;
    markSelectedKit();
    if (!state.cards.length) {
      state.report = null;
      state.parsed = null;
      showEmpty();
      return;
    }
    gen = state.checkGen + 1;
    state.checkGen = gen;
    setBusy(true);
    postJSON("/api/evaluate", {
      listings: state.cards.map(function (card) { return card.text; }),
      parser: state.parser
    }).then(function (body) {
      if (gen !== state.checkGen) {
        return;
      }
      state.parsed = body.parsed || [];
      state.report = body.report;
      renderReport(body.report);
      applyCardFacts();
    }).catch(function (error) {
      if (gen !== state.checkGen) {
        return;
      }
      showError(error);
    }).then(function () {
      if (gen === state.checkGen) {
        setBusy(false);
      }
    });
  }

  function selectKit(id) {
    var gen = state.checkGen + 1;
    state.checkGen = gen;
    state.mode = "kit";
    state.selectedKit = id;
    markSelectedKit();
    setBusy(true);
    return getJSON("/api/kits/" + encodeURIComponent(id) + "/evaluate").then(function (report) {
      if (gen !== state.checkGen) {
        return;
      }
      state.report = report;
      state.parsed = null;
      renderReport(report);
    }).catch(function (error) {
      if (gen !== state.checkGen) {
        return;
      }
      showError(error);
    }).then(function () {
      if (gen === state.checkGen) {
        setBusy(false);
      }
    });
  }

  function clearAll() {
    if (state.timer) {
      window.clearTimeout(state.timer);
      state.timer = null;
    }
    state.cards = [];
    state.editing = null;
    state.checkGen += 1;
    renderCards();
    document.getElementById("link-only").hidden = true;
    if (state.mode === "paste") {
      state.report = null;
      state.parsed = null;
      showEmpty();
    }
    setBusy(false);
  }

  function loadExample() {
    state.cards = EXAMPLE_LISTINGS.map(function (text) {
      var card = { id: state.nextId, text: text, open: false };
      state.nextId += 1;
      return card;
    });
    state.editing = null;
    document.getElementById("listings-input").value = "";
    document.getElementById("link-only").hidden = true;
    renderCards();
    scheduleCheck();
  }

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

  function drawGraph(highlight) {
    var svg = document.getElementById("graph-svg");
    var graph = state.report && state.report.graph ? state.report.graph : { nodes: [], edges: [] };
    var count = (graph.nodes || []).length;
    var edges = (graph.edges || []).length;
    var empty = count === 0;
    document.getElementById("graph-empty").hidden = !empty;
    svg.hidden = empty;
    document.getElementById("show-whole-kit").hidden = empty;
    document.getElementById("graph-count").hidden = empty;
    document.getElementById("graph-count").textContent = count + " nodes · " + edges + " relationships";
    if (window.KitwiseGraph) {
      window.KitwiseGraph.render(svg, empty ? { nodes: [], edges: [] } : graph, empty ? null : (highlight || null));
    }
  }

  function closePaths() {
    document.querySelectorAll(".path-toggle").forEach(function (button) {
      button.setAttribute("aria-expanded", "false");
      button.textContent = "Show graph path";
      if (button.nextElementSibling) {
        button.nextElementSibling.hidden = true;
      }
    });
  }

  function renderReport(report) {
    document.getElementById("empty-state").hidden = true;
    document.getElementById("error-alert").hidden = true;
    document.getElementById("report").hidden = false;
    document.getElementById("graph-detail").textContent = "";
    renderVerdict(report);
    renderBodies(report);
    renderFixes(report);
    renderIncompatible(report);
    renderUnknowns(report);
    renderSuggestions(report);
    renderRead(report);
    drawGraph(null);
  }

  function renderVerdict(report) {
    var host = document.getElementById("verdict");
    var cost = report.cost || {};
    var kit = report.kit || {};
    var row = el("dl", "cost-row");
    host.textContent = "";
    if (kit.name) {
      host.appendChild(el("p", "section-note", kit.name));
    }
    host.appendChild(el("span", "visually-hidden", "Status"));
    host.appendChild(el("p", "verdict-pill status-" + report.verdict, verdictLabel(report.verdict)));
    host.appendChild(el("h2", "headline", report.headline || ""));
    [
      ["Listed", cost.listed_total_usd],
      ["To complete", cost.fixes_total_usd],
      ["Estimated", cost.estimated_total_usd]
    ].forEach(function (pair) {
      var cell = el("div");
      cell.appendChild(el("dt", null, pair[0]));
      cell.appendChild(el("dd", null, money(pair[1])));
      row.appendChild(cell);
    });
    if (Number(cost.avoidable_spend_usd) > 0) {
      var avoid = el("div");
      avoid.appendChild(el("dt", null, "Avoidable"));
      avoid.appendChild(el("dd", null, money(cost.avoidable_spend_usd)));
      row.appendChild(avoid);
    }
    host.appendChild(row);
    if (!cost.complete) {
      host.appendChild(el("p", "not-final", "Not final: unknowns or unpriced listings."));
    }
  }

  function renderBodies(report) {
    var host = document.getElementById("bodies");
    host.textContent = "";
    (report.bodies || []).forEach(function (body) {
      var card = el("article", "body-card");
      card.appendChild(el("h3", null, body.name || "Body"));
      (body.requirements || []).forEach(function (requirement) {
        card.appendChild(renderRequirement(requirement));
      });
      host.appendChild(card);
    });
  }

  function renderRequirement(requirement) {
    var row = el("div", "req-row");
    var head = el("div", "req-head");
    var caveats = requirement.caveats || [];
    var strips = el("div", "evidence");
    var button = el("button", "path-toggle", "Show graph path");
    head.appendChild(el("span", null, REQ_LABELS[requirement.requirement] || requirement.requirement));
    head.appendChild(el("span", "status status-" + requirement.status, requirement.status || ""));
    if (requirement.requirement === "memory_card" &&
        (caveats.indexOf("too_slow_for_4k") !== -1 || caveats.indexOf("speed_unknown") !== -1)) {
      head.appendChild(el("span", "badge-4k", "4K video" +
        (requirement.required_speed_4k ? " " + requirement.required_speed_4k : "")));
    }
    row.appendChild(head);
    row.appendChild(el("p", null, requirement.detail || ""));
    if (requirement.fix && requirement.fix.label) {
      row.appendChild(el("p", null, "Cheapest fix: " + requirement.fix.label));
    }
    button.type = "button";
    button.setAttribute("aria-expanded", "false");
    button.setAttribute("data-evidence-id", stashEvidence(requirement.evidence || []));
    strips.hidden = true;
    (requirement.evidence || []).forEach(function (segment) {
      if (segment && segment.nodes) {
        strips.appendChild(renderStrip(segment));
      }
    });
    row.appendChild(button);
    row.appendChild(strips);
    row.setAttribute("data-requirement", requirement.requirement || "");
    return row;
  }

  function renderFixes(report) {
    var host = document.getElementById("fixes");
    var fixes = report.fixes || [];
    host.textContent = "";
    host.hidden = fixes.length === 0;
    if (!fixes.length) {
      return;
    }
    host.appendChild(el("h2", null, "Cheapest fixes"));
    var list = el("ul");
    fixes.forEach(function (fix) {
      list.appendChild(el("li", null, fix.label || ""));
    });
    host.appendChild(list);
  }

  function renderIncompatible(report) {
    var host = document.getElementById("wont-work");
    var items = report.incompatible_items || [];
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) {
      return;
    }
    host.appendChild(el("h2", null, "Won't work"));
    items.forEach(function (item) {
      var block = el("div", "subcard");
      var strips = el("div", "evidence");
      var button = el("button", "path-toggle", "Show graph path");
      var ids = item.listing_ids || [];
      if (ids.length) {
        block.appendChild(el("p", "section-note", (ids.length === 1 ? "Listing " : "Listings ") + ids.join(", ")));
      }
      block.appendChild(el("p", null, item.detail || ""));
      button.type = "button";
      button.setAttribute("aria-expanded", "false");
      button.setAttribute("data-evidence-id", stashEvidence(item.evidence || []));
      strips.hidden = true;
      (item.evidence || []).forEach(function (segment) {
        if (segment && segment.nodes) {
          strips.appendChild(renderStrip(segment));
        }
      });
      block.appendChild(button);
      block.appendChild(strips);
      host.appendChild(block);
    });
  }

  function fitsAny(suggestion) {
    return (suggestion.fit || []).some(function (fit) {
      return fit && fit.outcome === "fits";
    });
  }

  function renderUnknowns(report) {
    var host = document.getElementById("ask-seller");
    var items = report.unknowns || [];
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) {
      return;
    }
    host.appendChild(el("h2", null, "Ask the seller"));
    items.forEach(function (item) {
      var block = el("div", "subcard");
      var suggestions = (item.did_you_mean || []).slice().sort(function (a, b) {
        return (fitsAny(a) ? 0 : 1) - (fitsAny(b) ? 0 : 1);
      });
      block.appendChild(el("p", null, item.ask_seller || ""));
      if (item.listing_id) {
        block.appendChild(el("p", "section-note", "Listing " + item.listing_id));
      }
      if (item.what_if && item.what_if.length) {
        block.appendChild(renderWhatIf(item.what_if));
      }
      if (suggestions.length) {
        var list = el("ul");
        suggestions.forEach(function (suggestion) {
          var fits = suggestion.fit || [];
          if (!fits.length) {
            list.appendChild(el("li", null, "Did you mean " + suggestion.name + "?"));
            return;
          }
          fits.forEach(function (fit) {
            list.appendChild(el("li", null, "Did you mean " + suggestion.name + "? " +
              cap(fit.outcome) + " " + (fit.body_name || "")));
          });
        });
        block.appendChild(list);
      }
      host.appendChild(block);
    });
  }

  function renderWhatIf(rows) {
    var bodies = [];
    var byProduct = [];
    var seenBody = {};
    var seenProduct = {};
    var table = document.createElement("table");
    var head = document.createElement("tr");
    table.className = "what-if";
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
    head.appendChild(el("th", null, "Candidate"));
    bodies.forEach(function (body) {
      head.appendChild(el("th", null, body.body_name || ""));
    });
    table.appendChild(head);
    byProduct.forEach(function (product) {
      var tr = document.createElement("tr");
      tr.appendChild(el("th", null, product.name || ""));
      bodies.forEach(function (body) {
        tr.appendChild(el("td", null, product.cells[body.body_id] || ""));
      });
      table.appendChild(tr);
    });
    return table;
  }

  function renderSuggestions(report) {
    var host = document.getElementById("suggestions");
    var items = report.verdict === "NO_BODY" ? (report.body_suggestions || []) : [];
    host.textContent = "";
    host.hidden = items.length === 0;
    if (!items.length) {
      return;
    }
    host.appendChild(el("h2", null, "Bodies that would use these lenses"));
    var list = el("ul");
    items.forEach(function (item) {
      var count = Number(item.usable_lenses) || 0;
      list.appendChild(el("li", null, (item.body_name || "Body") + " (~" + money(item.used_price_usd) +
        "): " + count + " usable " + (count === 1 ? "lens" : "lenses")));
    });
    host.appendChild(list);
  }

  function renderRead(report) {
    var host = document.getElementById("what-read-body");
    host.textContent = "";
    (report.listings || []).forEach(function (listing) {
      var block = el("div", "read-block");
      var includes = unique((listing.offers || []).reduce(function (all, offer) {
        return all.concat(offer.includes || []);
      }, []));
      var chips = el("ul", "chips");
      block.appendChild(el("h3", null, (listing.listing_id ? listing.listing_id + " · " : "") + (listing.title || "Listing")));
      block.appendChild(el("p", null, listing.price_usd == null ?
        "no price found — cost will be marked not final" : money(listing.price_usd)));
      block.appendChild(el("span", "parser-badge", listing.parser || "rules"));
      (listing.offers || []).forEach(function (offer) {
        var item = el("li", "chip");
        item.appendChild(document.createTextNode((offer.name || "Item") + " "));
        item.appendChild(el("span", "kind", offer.kind || ""));
        chips.appendChild(item);
      });
      (listing.unresolved || []).forEach(function (mention) {
        chips.appendChild(el("li", "chip dashed", mention.text || ""));
      });
      block.appendChild(chips);
      block.appendChild(el("p", null, "includes: " + (includes.length ? includes.join(", ") : "none")));
      block.appendChild(el("p", null, "excluded: " + ((listing.excluded || []).length ? listing.excluded.join(", ") : "none")));
      host.appendChild(block);
    });
  }

  function openPath(button) {
    var expanded = button.getAttribute("aria-expanded") === "true";
    var panel = button.nextElementSibling;
    var evidence;
    closePaths();
    if (expanded) {
      drawGraph(null);
      return;
    }
    button.setAttribute("aria-expanded", "true");
    button.textContent = "Hide graph path";
    if (panel) {
      panel.hidden = false;
    }
    evidence = state.evidence[button.getAttribute("data-evidence-id")] || [];
    if (window.KitwiseGraph && state.report) {
      drawGraph(window.KitwiseGraph.highlightFromEvidence(state.report.graph, evidence));
    }
    document.getElementById("graph-view").scrollIntoView({ block: "nearest" });
  }

  function onCardClick(event) {
    var article = event.target.closest(".listing-card");
    var action = event.target.closest("[data-action]");
    var card;
    if (!article || !action) {
      return;
    }
    card = state.cards.filter(function (item) {
      return String(item.id) === article.getAttribute("data-card-id");
    })[0];
    if (!card) {
      return;
    }
    if (action.getAttribute("data-action") === "remove") {
      state.cards = state.cards.filter(function (item) { return item !== card; });
      if (state.editing === card.id) {
        state.editing = null;
      }
      renderCards();
      scheduleCheck();
    } else if (action.getAttribute("data-action") === "edit") {
      state.editing = card.id;
      renderCards();
      var editor = cardArticle(card.id).querySelector("textarea");
      if (editor) {
        editor.focus();
      }
    } else if (action.getAttribute("data-action") === "cancel") {
      state.editing = null;
      renderCards();
    } else if (action.getAttribute("data-action") === "save") {
      var value = article.querySelector("textarea").value.trim();
      state.editing = null;
      if (!value) {
        state.cards = state.cards.filter(function (item) { return item !== card; });
      } else if (isLinkOnly(value)) {
        document.getElementById("link-only").hidden = false;
        state.cards = state.cards.filter(function (item) { return item !== card; });
      } else {
        card.text = value;
      }
      renderCards();
      scheduleCheck();
    } else if (action.getAttribute("data-action") === "toggle-text") {
      card.open = !card.open;
      renderCards();
    }
  }

  function copyText(text, button) {
    var previous = button.textContent;
    function done() {
      button.textContent = "Copied";
      window.setTimeout(function () {
        button.textContent = previous;
      }, 1200);
    }
    function fallback() {
      var area = document.createElement("textarea");
      area.value = text;
      document.body.appendChild(area);
      area.select();
      document.execCommand("copy");
      area.remove();
      done();
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done, fallback);
    } else {
      fallback();
    }
  }

  function boot() {
    document.getElementById("tab-kits").addEventListener("click", function () { selectTab("kits"); });
    document.getElementById("tab-paste").addEventListener("click", function () { selectTab("paste"); });
    document.querySelector('[role="tablist"]').addEventListener("keydown", function (event) {
      var next;
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") {
        return;
      }
      next = event.target === document.getElementById("tab-kits") ?
        document.getElementById("tab-paste") : document.getElementById("tab-kits");
      next.focus();
      next.click();
    });
    document.getElementById("kit-list").addEventListener("click", function (event) {
      var button = event.target.closest(".kit-card");
      if (!button || button.disabled) {
        return;
      }
      selectKit(button.getAttribute("data-kit-id"));
    });
    document.getElementById("listing-cards").addEventListener("click", onCardClick);
    document.getElementById("results").addEventListener("click", function (event) {
      var button = event.target.closest(".path-toggle");
      if (button) {
        openPath(button);
      }
    });
    document.getElementById("show-whole-kit").addEventListener("click", function () {
      closePaths();
      drawGraph(null);
    });
    document.getElementById("add-listing").addEventListener("click", addFromBox);
    document.getElementById("check-kit").addEventListener("click", checkNow);
    document.getElementById("clear-all").addEventListener("click", clearAll);
    document.getElementById("load-example").addEventListener("click", loadExample);
    document.getElementById("listings-input").addEventListener("paste", function (event) {
      var input = event.currentTarget;
      var text = event.clipboardData ? event.clipboardData.getData("text") : "";
      if (input.value.trim() !== "" || !text || !text.trim()) {
        return;
      }
      event.preventDefault();
      addTexts(splitBlocks(text));
      input.value = "";
    });
    document.getElementById("listings-input").addEventListener("keydown", function (event) {
      if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
        event.preventDefault();
        addFromBox();
      }
    });
    document.getElementById("parser-select").addEventListener("change", function (event) {
      state.parser = event.target.value;
      updatePrivacy();
      if (state.mode === "paste" && state.cards.length) {
        scheduleCheck();
      }
    });
    document.getElementById("explore").addEventListener("click", function (event) {
      var button = event.target.closest("button[data-copy-target]");
      var pre;
      if (!button) {
        return;
      }
      pre = document.getElementById(button.getAttribute("data-copy-target"));
      if (pre) {
        copyText(pre.textContent.trim(), button);
      }
    });
    getJSON("/api/health").then(renderHealth).catch(showError);
    getJSON("/api/parsers").then(renderParsers).catch(showError);
    getJSON("/api/kits").then(function (kits) {
      renderKits(kits);
      return selectKit("kit-b");
    }).catch(showError);
  }

  boot();
}());
