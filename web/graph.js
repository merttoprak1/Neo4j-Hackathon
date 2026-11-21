/* Deterministic kit graph. No physics, no randomness, no library. */
(function () {
  "use strict";

  var COLUMNS = [
    ["Lens", "Battery", "Charger", "MemoryCard"],
    ["Adapter"],
    ["Mount", "SensorFormat", "BatteryStandard", "CardFormat", "SpeedClass"],
    ["Body"]
  ];
  var ROLE_ORDER = { kit: 0, fix: 1, reference: 2 };
  var ROLE_WORDS = { kit: "in kit", fix: "to buy", reference: "reference" };
  var BOX_W = 220;
  var BOX_H = 40;

  function columnOf(label) {
    var index;
    for (index = 0; index < COLUMNS.length; index += 1) {
      if (COLUMNS[index].indexOf(label) !== -1) {
        return index;
      }
    }
    return 2;
  }

  function labelRank(label) {
    var column = COLUMNS[columnOf(label)];
    var rank = column.indexOf(label);
    return rank === -1 ? 99 : rank;
  }

  function compareText(left, right) {
    var a = String(left || "");
    var b = String(right || "");
    if (a < b) {
      return -1;
    }
    if (a > b) {
      return 1;
    }
    return 0;
  }

  function edgeKey(source, type, target) {
    return source + "\0" + type + "\0" + target;
  }

  function shortName(name) {
    var text = String(name || "");
    if (text.length <= 30) {
      return text;
    }
    return text.slice(0, 30);
  }

  function layout(graph) {
    var sourceNodes = graph && graph.nodes ? graph.nodes.slice() : [];
    var sourceEdges = graph && graph.edges ? graph.edges.slice() : [];
    var groups = [[], [], [], []];
    var placed = [];
    var maxRows = 0;
    sourceNodes.forEach(function (node) {
      groups[columnOf(node.label)].push(node);
    });
    groups.forEach(function (group, column) {
      group.sort(function (a, b) {
        var byLabel = labelRank(a.label) - labelRank(b.label);
        if (byLabel) {
          return byLabel;
        }
        var byRole = (ROLE_ORDER[a.role] == null ? 9 : ROLE_ORDER[a.role]) -
          (ROLE_ORDER[b.role] == null ? 9 : ROLE_ORDER[b.role]);
        if (byRole) {
          return byRole;
        }
        return compareText(a.name, b.name);
      });
      group.forEach(function (node, row) {
        placed.push({
          key: node.key,
          name: node.name,
          label: node.label,
          role: node.role,
          column: column,
          row: row,
          x: 24 + column * 268,
          y: 24 + row * 56
        });
      });
      if (group.length > maxRows) {
        maxRows = group.length;
      }
    });
    return {
      nodes: placed,
      edges: sourceEdges.map(function (edge) {
        return {
          source: edge.source,
          target: edge.target,
          type: edge.type,
          key: edgeKey(edge.source, edge.type, edge.target)
        };
      }),
      width: 24 + 3 * 268 + BOX_W + 24,
      height: maxRows ? 24 + (maxRows - 1) * 56 + BOX_H + 24 : 80
    };
  }

  function highlightFromEvidence(graph, segments) {
    var nodeKeys = new Set();
    var edgeKeys = new Set();
    var byIdentity = {};
    var knownEdges = {};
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
        if (!node) {
          return null;
        }
        var key = byIdentity[node.label + "\0" + node.name] || null;
        if (key) {
          nodeKeys.add(key);
        }
        return key;
      });
      (segment.rels || []).forEach(function (rel, index) {
        var start = mapped[index];
        var end = mapped[index + 1];
        var source;
        var target;
        var key;
        if (!rel || !start || !end) {
          return;
        }
        source = rel.forward ? start : end;
        target = rel.forward ? end : start;
        key = edgeKey(source, rel.type, target);
        if (knownEdges[key]) {
          edgeKeys.add(key);
        }
      });
    });
    return { nodeKeys: nodeKeys, edgeKeys: edgeKeys };
  }

  function svgEl(svg, name) {
    return document.createElementNS(svg.namespaceURI, name);
  }

  function cubic(t, x0, y0, x1, y1, x2, y2, x3, y3) {
    var u = 1 - t;
    return {
      x: u * u * u * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t * t * t * x3,
      y: u * u * u * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t * t * t * y3
    };
  }

  function curve(source, target) {
    var horizontal = source.column !== target.column;
    var x1;
    var y1;
    var x2;
    var y2;
    var span;
    var c1x;
    var c1y;
    var c2x;
    var c2y;
    var mid;
    if (horizontal) {
      if (source.column < target.column) {
        x1 = source.x + BOX_W;
        x2 = target.x;
      } else {
        x1 = source.x;
        x2 = target.x + BOX_W;
      }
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
      c1x = x1;
      c1y = y1 + (y2 >= y1 ? span : -span);
      c2x = x2;
      c2y = y2 - (y2 >= y1 ? span : -span);
    }
    mid = cubic(0.5, x1, y1, c1x, c1y, c2x, c2y, x2, y2);
    return {
      d: "M " + x1 + " " + y1 + " C " + c1x + " " + c1y + " " + c2x + " " + c2y + " " + x2 + " " + y2,
      mx: mid.x,
      my: mid.y
    };
  }

  function hasKey(set, key) {
    return !!(set && typeof set.has === "function" && set.has(key));
  }

  function showDetail(node) {
    var host = document.getElementById("graph-detail");
    if (!host) {
      return;
    }
    host.textContent = node.name + " · " + node.label + " · " + (ROLE_WORDS[node.role] || node.role);
  }

  function syncEdgeList(svg, graph) {
    var section = svg.closest ? svg.closest("#graph-view") : null;
    var list = section ? section.querySelector("#graph-edge-list") : null;
    var names = {};
    if (!list) {
      return;
    }
    (graph.nodes || []).forEach(function (node) {
      names[node.key] = node.name;
    });
    list.textContent = "";
    (graph.edges || []).forEach(function (edge) {
      var item = document.createElement("li");
      item.textContent = (names[edge.source] || edge.source) + " " + edge.type + " " +
        (names[edge.target] || edge.target);
      list.appendChild(item);
    });
  }

  function render(svg, graph, highlight) {
    var laid = layout(graph || { nodes: [], edges: [] });
    var byKey = {};
    var nodeHits = highlight && highlight.nodeKeys && highlight.nodeKeys.size;
    var edgeHits = highlight && highlight.edgeKeys && highlight.edgeKeys.size;
    var active = !!(nodeHits || edgeHits);
    var nodeCount = (graph && graph.nodes ? graph.nodes.length : 0);
    var edgeCount = (graph && graph.edges ? graph.edges.length : 0);
    var defs;
    var marker;
    var head;
    if (!svg) {
      return laid;
    }
    while (svg.firstChild) {
      svg.removeChild(svg.firstChild);
    }
    svg.setAttribute("viewBox", "0 0 " + laid.width + " " + laid.height);
    svg.setAttribute("width", "100%");
    svg.setAttribute("role", "img");
    svg.setAttribute("aria-label", nodeCount ?
      "Graph of " + nodeCount + " nodes and " + edgeCount + " relationships for this kit" :
      "Nothing to draw yet.");
    defs = svgEl(svg, "defs");
    marker = svgEl(svg, "marker");
    marker.setAttribute("id", "graph-arrow");
    marker.setAttribute("viewBox", "0 0 10 10");
    marker.setAttribute("refX", "9");
    marker.setAttribute("refY", "5");
    marker.setAttribute("markerWidth", "7");
    marker.setAttribute("markerHeight", "7");
    marker.setAttribute("orient", "auto");
    head = svgEl(svg, "path");
    head.setAttribute("d", "M 0 0 L 10 5 L 0 10 z");
    head.setAttribute("class", "arrow-head");
    marker.appendChild(head);
    defs.appendChild(marker);
    svg.appendChild(defs);
    laid.nodes.forEach(function (node) {
      byKey[node.key] = node;
    });
    laid.edges.forEach(function (edge) {
      var source = byKey[edge.source];
      var target = byKey[edge.target];
      var shape;
      var group;
      var path;
      var label;
      var on = hasKey(highlight && highlight.edgeKeys, edge.key);
      if (!source || !target) {
        return;
      }
      shape = curve(source, target);
      group = svgEl(svg, "g");
      group.setAttribute("class", "edge" + (on ? " highlighted" : active ? " dimmed" : ""));
      group.setAttribute("tabindex", "0");
      path = svgEl(svg, "path");
      path.setAttribute("d", shape.d);
      path.setAttribute("marker-end", "url(#graph-arrow)");
      label = svgEl(svg, "text");
      label.setAttribute("class", "edge-label");
      label.setAttribute("x", String(Math.round(shape.mx)));
      label.setAttribute("y", String(Math.round(shape.my) - 6));
      label.setAttribute("text-anchor", "middle");
      label.textContent = edge.type;
      group.appendChild(path);
      group.appendChild(label);
      svg.appendChild(group);
    });
    laid.nodes.forEach(function (node, index) {
      var on = hasKey(highlight && highlight.nodeKeys, node.key);
      var group = svgEl(svg, "g");
      var clip = svgEl(svg, "clipPath");
      var clipRect = svgEl(svg, "rect");
      var inner = svgEl(svg, "g");
      var fill = svgEl(svg, "rect");
      var bar = svgEl(svg, "rect");
      var name = svgEl(svg, "text");
      var stroke = svgEl(svg, "rect");
      var title = svgEl(svg, "title");
      var rx = node.role === "reference" ? "20" : "8";
      group.setAttribute("class", "node role-" + (node.role || "kit") +
        (node.role === "fix" ? " is-fix" : "") +
        (node.role === "reference" ? " is-reference" : "") +
        (on ? " highlighted" : active ? " dimmed" : ""));
      group.setAttribute("tabindex", "0");
      group.setAttribute("transform", "translate(" + node.x + " " + node.y + ")");
      group.setAttribute("aria-label", node.name + ", " + node.label);
      title.textContent = node.name + " · " + node.label;
      clip.setAttribute("id", "graph-clip-" + index);
      clipRect.setAttribute("width", String(BOX_W));
      clipRect.setAttribute("height", String(BOX_H));
      clipRect.setAttribute("rx", rx);
      clip.appendChild(clipRect);
      inner.setAttribute("clip-path", "url(#graph-clip-" + index + ")");
      fill.setAttribute("class", "node-fill");
      fill.setAttribute("width", String(BOX_W));
      fill.setAttribute("height", String(BOX_H));
      fill.setAttribute("rx", rx);
      bar.setAttribute("class", "node-bar bar-" + node.label);
      bar.setAttribute("width", "6");
      bar.setAttribute("height", String(BOX_H));
      name.setAttribute("class", "node-name");
      name.setAttribute("x", "14");
      name.setAttribute("y", "25");
      name.textContent = shortName(node.name);
      inner.appendChild(fill);
      inner.appendChild(bar);
      inner.appendChild(name);
      if (node.role === "fix") {
        var badge = svgEl(svg, "g");
        var badgeBox = svgEl(svg, "rect");
        var badgeText = svgEl(svg, "text");
        badge.setAttribute("class", "buy-badge");
        badge.setAttribute("transform", "translate(158 -16)");
        badgeBox.setAttribute("width", "62");
        badgeBox.setAttribute("height", "16");
        badgeBox.setAttribute("rx", "8");
        badgeText.setAttribute("x", "31");
        badgeText.setAttribute("y", "12");
        badgeText.setAttribute("text-anchor", "middle");
        badgeText.textContent = "to buy";
        badge.appendChild(badgeBox);
        badge.appendChild(badgeText);
        group.appendChild(badge);
      }
      stroke.setAttribute("class", "node-stroke");
      stroke.setAttribute("width", String(BOX_W));
      stroke.setAttribute("height", String(BOX_H));
      stroke.setAttribute("rx", rx);
      group.appendChild(title);
      group.appendChild(clip);
      group.appendChild(inner);
      group.appendChild(stroke);
      group.addEventListener("click", function () {
        showDetail(node);
      });
      group.addEventListener("keydown", function (event) {
        if (event.key === "Enter") {
          event.preventDefault();
          showDetail(node);
        }
      });
      svg.appendChild(group);
    });
    syncEdgeList(svg, graph || { nodes: [], edges: [] });
    return laid;
  }

  window.KitwiseGraph = {
    layout: layout,
    render: render,
    highlightFromEvidence: highlightFromEvidence
  };
}());
