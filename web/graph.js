/* KITWISE graph view. Deterministic layout: no physics, no randomness, no library. */
(function () {
  "use strict";

  var COLUMNS = window.KitwiseGraphColumns || [
    ["Lens", "Battery", "Charger", "MemoryCard"],
    ["Adapter"],
    ["Mount", "SensorFormat", "BatteryStandard", "CardFormat", "SpeedClass"],
    ["Body"]
  ];
  var ROLE_ORDER = { kit: 0, fix: 1, reference: 2 };
  var ROLE_WORDS = { kit: "in kit", fix: "to buy", reference: "reference" };
  var TYPE_WORDS = { Body: "Camera body", Lens: "Lens", Adapter: "Adapter", Mount: "Mount",
    SensorFormat: "Sensor format", Battery: "Battery", Charger: "Charger", BatteryStandard: "Battery type",
    MemoryCard: "Memory card", CardFormat: "Card format", SpeedClass: "Speed class", Motherboard: "Motherboard",
    Cpu: "Processor", Memory: "RAM", Gpu: "Graphics card", GpuChip: "GPU chip", Psu: "Power supply", Case: "Case",
    Cooler: "CPU cooler", Storage: "Drive", Socket: "Socket", Chipset: "Chipset", CpuGeneration: "CPU generation",
    MemoryType: "RAM type", FormFactor: "Board size", PsuFormFactor: "PSU size", StorageInterface: "Drive port" };
  var BOX_W = 220, BOX_H = 40, NAME_MAX = 30, NAME_ROOM = BOX_W - 26;
  var LABEL_TRIES = [0.5, 0.4, 0.6, 0.3, 0.7];

  var COLUMN_OF = {};
  COLUMNS.forEach(function (labels, column) {
    labels.forEach(function (label) { COLUMN_OF[label] = column; });
  });

  function columnOf(label) {
    return COLUMN_OF[label] == null ? 2 : COLUMN_OF[label];
  }

  function labelRank(label) {
    var rank = COLUMNS[columnOf(label)].indexOf(label);
    return rank === -1 ? 99 : rank;
  }

  function roleRank(role) { return ROLE_ORDER[role] == null ? 9 : ROLE_ORDER[role]; }

  function compareText(left, right) {
    var a = String(left || ""), b = String(right || "");
    return a < b ? -1 : a > b ? 1 : 0;
  }

  function edgeKey(source, type, target) { return source + "\0" + type + "\0" + target; }

  function shortName(name) {
    var text = String(name || "");
    return text.length <= NAME_MAX ? text : text.slice(0, NAME_MAX - 1).replace(/\s+$/, "") + "…";
  }

  /* Pure and deterministic: four columns by label, then label order, role, name. */
  function layout(graph) {
    var groups = [[], [], [], []];
    var placed = [];
    var maxRows = 0;
    ((graph && graph.nodes) || []).forEach(function (node) {
      groups[columnOf(node.label)].push(node);
    });
    groups.forEach(function (group, column) {
      group.sort(function (a, b) {
        return (labelRank(a.label) - labelRank(b.label)) ||
          (roleRank(a.role) - roleRank(b.role)) ||
          compareText(a.name, b.name);
      });
      group.forEach(function (node, row) {
        placed.push({
          key: node.key, name: node.name, label: node.label, role: node.role,
          column: column, row: row,
          x: 24 + column * 268,
          y: 24 + row * 56
        });
      });
      maxRows = Math.max(maxRows, group.length);
    });
    return {
      nodes: placed,
      edges: ((graph && graph.edges) || []).map(function (edge) {
        return {
          source: edge.source, target: edge.target, type: edge.type,
          key: edgeKey(edge.source, edge.type, edge.target)
        };
      }),
      width: 24 + 3 * 268 + BOX_W + 24,
      height: maxRows ? 24 + (maxRows - 1) * 56 + BOX_H + 24 : 80
    };
  }

  /* Evidence segment nodes map by label + name; rels[i] joins mapped nodes i and i+1. */
  function highlightFromEvidence(graph, segments) {
    var nodeKeys = new Set(), edgeKeys = new Set();
    var byIdentity = {}, knownEdges = {};
    ((graph && graph.nodes) || []).forEach(function (node) {
      byIdentity[node.label + "\0" + node.name] = node.key;
    });
    ((graph && graph.edges) || []).forEach(function (edge) {
      knownEdges[edgeKey(edge.source, edge.type, edge.target)] = true;
    });
    (segments || []).forEach(function (segment) {
      if (!segment) {
        return;
      }
      var mapped = (segment.nodes || []).map(function (node) {
        var key = node ? byIdentity[node.label + "\0" + node.name] || null : null;
        if (key) {
          nodeKeys.add(key);
        }
        return key;
      });
      (segment.rels || []).forEach(function (rel, index) {
        var start = mapped[index], end = mapped[index + 1], key;
        if (!rel || !start || !end) {
          return;
        }
        key = rel.forward ? edgeKey(start, rel.type, end) : edgeKey(end, rel.type, start);
        if (knownEdges[key]) {
          edgeKeys.add(key);
        }
      });
    });
    return { nodeKeys: nodeKeys, edgeKeys: edgeKeys };
  }

  function svgEl(svg, name, attrs) {
    var node = document.createElementNS(svg.namespaceURI, name);
    Object.keys(attrs || {}).forEach(function (key) {
      node.setAttribute(key, String(attrs[key]));
    });
    return node;
  }

  function cubic(t, x0, y0, x1, y1, x2, y2, x3, y3) {
    var u = 1 - t;
    return {
      x: u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x3,
      y: u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y3
    };
  }

  /* Cubic Bézier from the side of the source box that faces the target. */
  function curve(source, target) {
    var x1, y1, x2, y2, span, c1x, c1y, c2x, c2y;
    if (source.column !== target.column) {
      x1 = source.column < target.column ? source.x + BOX_W : source.x;
      x2 = source.column < target.column ? target.x : target.x + BOX_W;
      y1 = source.y + BOX_H / 2;
      y2 = target.y + BOX_H / 2;
      span = Math.max(40, Math.abs(x2 - x1) * 0.45);
      c1x = x1 + (x2 >= x1 ? span : -span);
      c1y = y1;
      c2x = x2 - (x2 >= x1 ? span : -span);
      c2y = y2;
    } else {
      x1 = source.x + BOX_W / 2;
      x2 = target.x + BOX_W / 2;
      y1 = source.y <= target.y ? source.y + BOX_H : source.y;
      y2 = source.y <= target.y ? target.y : target.y + BOX_H;
      span = Math.max(24, Math.abs(y2 - y1) * 0.45);
      c1x = x1 + 36;
      c1y = y1 + (y2 >= y1 ? span : -span);
      c2x = x2 + 36;
      c2y = y2 - (y2 >= y1 ? span : -span);
    }
    return {
      d: "M " + x1 + " " + y1 + " C " + c1x + " " + c1y + " " + c2x + " " + c2y + " " + x2 + " " + y2,
      pts: [x1, y1, c1x, c1y, c2x, c2y, x2, y2]
    };
  }

  function overlaps(a, b) { return a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h; }

  /* Centre of the 16px gap above (dir 0) or below (dir 1) the row that holds y. */
  function gapY(y, dir) { return 24 + (Math.floor((y - 24) / 56) + dir) * 56 - 8; }

  /* Try the curve first. Beside a "TO BUY" badge, the nearest clear gap may be off the curve. */
  function placeLabel(pts, width, taken) {
    var j, ys, box;
    var points = LABEL_TRIES.map(function (t) { return cubic.apply(null, [t].concat(pts)); });
    var mid = points[0];
    points.push({ x: mid.x - width / 2, y: mid.y }, { x: mid.x + width / 2, y: mid.y });
    for (var p of points) {
      ys = [p.y, gapY(p.y, 0), gapY(p.y, 1)];
      for (j = 0; j < ys.length; j += 1) {
        box = { x: p.x - width / 2, y: ys[j] - 8, w: width, h: 16 };
        if (!taken.some(function (other) { return overlaps(box, other); })) {
          taken.push(box);
          return { x: p.x, y: ys[j] };
        }
      }
    }
    return mid;
  }

  function hasKey(set, key) { return !!(set && typeof set.has === "function" && set.has(key)); }

  function showDetail(svg, node) {
    var host = document.getElementById("graph-detail"), memo = svg.__kitwise, strong;
    if (memo) {
      Object.keys(memo.nodes).forEach(function (key) {
        memo.nodes[key].classList.toggle("is-selected", key === node.key);
      });
    }
    if (!host) { return; }
    host.textContent = "";
    strong = document.createElement("strong");
    strong.textContent = node.name;
    host.appendChild(strong);
    host.appendChild(document.createTextNode(" · " + node.label + " · " + (ROLE_WORDS[node.role] || node.role)));
  }

  function syncEdgeList(svg, graph) {
    var section = svg.closest ? svg.closest("#graph-view") : null;
    var list = section ? section.querySelector("#graph-edge-list") : null;
    var names = {};
    if (!list) { return; }
    (graph.nodes || []).forEach(function (node) { names[node.key] = node.name; });
    list.textContent = "";
    (graph.edges || []).forEach(function (edge) {
      var item = document.createElement("li");
      item.textContent = (names[edge.source] || edge.source) + " " + edge.type + " " + (names[edge.target] || edge.target);
      list.appendChild(item);
    });
  }

  /* Trim a name further only when the browser measures it wider than the box. */
  function fitName(text, full) {
    var base = shortName(full).replace(/…$/, "");
    if (typeof text.getComputedTextLength !== "function" || !text.getComputedTextLength()) { return; }
    while (base.length > 6 && text.getComputedTextLength() > NAME_ROOM) {
      base = base.slice(0, -1).replace(/\s+$/, "");
      text.textContent = base + "…";
    }
  }

  function addMarker(svg, defs, id, extra) {
    var marker = svgEl(svg, "marker", {
      id: id, viewBox: "0 0 10 10", refX: 9, refY: 5,
      markerWidth: 9, markerHeight: 9, orient: "auto", markerUnits: "userSpaceOnUse"
    });
    marker.appendChild(svgEl(svg, "path", { d: "M 0 1 L 9 5 L 0 9 z", "class": "arrow-head" + extra }));
    defs.appendChild(marker);
  }

  /* Edge line + hit area; its label lives in a top layer so nodes never cover it. */
  function buildEdge(svg, edge, source, target, names, taken) {
    var shape = curve(source, target);
    var group = svgEl(svg, "g", {
      "class": "kw-edge", tabindex: 0,
      "aria-label": names[edge.source] + " " + edge.type + " " + names[edge.target]
    });
    var labelWidth = Math.round(edge.type.length * 5.8 + 14);
    var spot = placeLabel(shape.pts, labelWidth, taken);
    var label = svgEl(svg, "g", {
      "class": "edge-label", "aria-hidden": "true",
      transform: "translate(" + Math.round(spot.x) + " " + Math.round(spot.y) + ")"
    });
    var text = svgEl(svg, "text", { y: 3.5, "text-anchor": "middle" });
    text.textContent = edge.type;
    label.appendChild(svgEl(svg, "rect", { x: -labelWidth / 2, y: -8, width: labelWidth, height: 16, rx: 8 }));
    label.appendChild(text);
    group.appendChild(svgEl(svg, "path", { d: shape.d, "class": "edge-hit" }));
    group.appendChild(svgEl(svg, "path", { d: shape.d, "class": "edge-line", "marker-end": "url(#kw-arrow)" }));
    ["mouseenter", "focus"].forEach(function (name) {
      group.addEventListener(name, function () { label.classList.add("is-on"); });
    });
    ["mouseleave", "blur"].forEach(function (name) {
      group.addEventListener(name, function () { label.classList.remove("is-on"); });
    });
    return { group: group, label: label };
  }

  function buildNode(svg, node, index) {
    var rx = node.role === "reference" ? 20 : 9;
    var role = node.role || "kit";
    var group = svgEl(svg, "g", {
      "class": "kw-node label-" + node.label + " role-" + role +
        (role === "fix" ? " is-fix" : "") + (role === "reference" ? " is-reference" : ""),
      tabindex: 0,
      transform: "translate(" + node.x + " " + node.y + ")",
      "aria-label": node.name + ", " + node.label + ", " + (ROLE_WORDS[role] || role)
    });
    var title = svgEl(svg, "title");
    var clip = svgEl(svg, "clipPath", { id: "kw-clip-" + index });
    var inner = svgEl(svg, "g", { "clip-path": "url(#kw-clip-" + index + ")" });
    var caption = svgEl(svg, "text", { "class": "node-type", x: 16, y: 15 });
    var name = svgEl(svg, "text", { "class": "node-name", x: 16, y: 31 });
    var badge, badgeText;
    title.textContent = node.name + " · " + node.label;
    caption.textContent = TYPE_WORDS[node.label] || node.label;
    name.textContent = shortName(node.name);
    clip.appendChild(svgEl(svg, "rect", { width: BOX_W, height: BOX_H, rx: rx }));
    inner.appendChild(svgEl(svg, "rect", { "class": "node-fill", width: BOX_W, height: BOX_H }));
    inner.appendChild(svgEl(svg, "rect", { "class": "node-bar", width: 6, height: BOX_H }));
    group.appendChild(title);
    group.appendChild(clip);
    group.appendChild(inner);
    group.appendChild(caption);
    group.appendChild(name);
    group.appendChild(svgEl(svg, "rect", { "class": "node-stroke", width: BOX_W, height: BOX_H, rx: rx }));
    if (role === "fix") {
      badge = svgEl(svg, "g", { "class": "buy-badge", transform: "translate(" + (BOX_W - 60) + " -8)" });
      badgeText = svgEl(svg, "text", { x: 26, y: 11, "text-anchor": "middle" });
      badgeText.textContent = "TO BUY";
      badge.appendChild(svgEl(svg, "rect", { width: 52, height: 16, rx: 8 }));
      badge.appendChild(badgeText);
      group.appendChild(badge);
    }
    group.addEventListener("click", function () { showDetail(svg, node); });
    group.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        showDetail(svg, node);
      }
    });
    return { group: group, name: name };
  }

  /* Toggle classes on the drawn graph; no redraw needed when only the highlight changes. */
  function applyHighlight(svg, highlight) {
    var memo = svg.__kitwise;
    var nodeKeys = highlight && highlight.nodeKeys, edgeKeys = highlight && highlight.edgeKeys;
    var active = !!((nodeKeys && nodeKeys.size) || (edgeKeys && edgeKeys.size));
    if (!memo) { return; }
    svg.classList.toggle("has-highlight", active);
    Object.keys(memo.nodes).forEach(function (key) {
      var on = hasKey(nodeKeys, key);
      memo.nodes[key].classList.toggle("highlighted", on);
      memo.nodes[key].classList.toggle("dimmed", active && !on);
    });
    Object.keys(memo.edges).forEach(function (key) {
      var group = memo.edges[key];
      var on = hasKey(edgeKeys, key);
      group.classList.toggle("highlighted", on);
      group.classList.toggle("dimmed", active && !on);
      memo.labels[key].classList.toggle("highlighted", on);
      group.querySelector(".edge-line").setAttribute("marker-end", on ? "url(#kw-arrow-hl)" : "url(#kw-arrow)");
      if (on) { memo.layers.edges.appendChild(group); }
    });
  }

  function render(svg, graph, highlight) {
    var data = graph || { nodes: [], edges: [] };
    var laid = layout(data);
    var byKey = {}, names = {}, nameFits = [], taken = [];
    var memo, defs;
    var nodeCount = (data.nodes || []).length;
    var edgeCount = (data.edges || []).length;
    if (!svg) { return laid; }
    if (svg.__kitwise && svg.__kitwise.graph === data) {
      applyHighlight(svg, highlight);
      return svg.__kitwise.laid;
    }
    svg.textContent = "";
    svg.setAttribute("viewBox", "0 0 " + laid.width + " " + laid.height);
    svg.setAttribute("width", "100%");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", nodeCount ?
      "Graph of " + nodeCount + " nodes and " + edgeCount + " relationships for this kit" :
      "Nothing to draw yet.");
    defs = svgEl(svg, "defs");
    addMarker(svg, defs, "kw-arrow", "");
    addMarker(svg, defs, "kw-arrow-hl", " hl");
    svg.appendChild(defs);
    memo = { graph: data, laid: laid, nodes: {}, edges: {}, labels: {}, layers: {} };
    ["edges", "nodes", "labels"].forEach(function (name) {
      memo.layers[name] = svg.appendChild(svgEl(svg, "g", { "class": "layer-" + name }));
    });
    laid.nodes.forEach(function (node) {
      byKey[node.key] = node;
      names[node.key] = node.name;
      taken.push({ x: node.x, y: node.y, w: BOX_W, h: BOX_H });
      if (node.role === "fix") { taken.push({ x: node.x + BOX_W - 60, y: node.y - 8, w: 52, h: 16 }); }
    });
    laid.edges.forEach(function (edge) {
      var source = byKey[edge.source], target = byKey[edge.target], built;
      if (!source || !target) { return; }
      built = buildEdge(svg, edge, source, target, names, taken);
      memo.edges[edge.key] = built.group;
      memo.labels[edge.key] = built.label;
      memo.layers.edges.appendChild(built.group);
      memo.layers.labels.appendChild(built.label);
    });
    laid.nodes.forEach(function (node, index) {
      var built = buildNode(svg, node, index);
      memo.nodes[node.key] = built.group;
      memo.layers.nodes.appendChild(built.group);
      nameFits.push([built.name, node.name]);
    });
    svg.__kitwise = memo;
    nameFits.forEach(function (pair) { fitName(pair[0], pair[1]); });
    applyHighlight(svg, highlight);
    syncEdgeList(svg, data);
    return laid;
  }

  window.KitwiseGraph = {
    layout: layout,
    render: render,
    highlightFromEvidence: highlightFromEvidence
  };
}());
