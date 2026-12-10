/* KITWISE motion. Three small, functional movements, like an instrument on a bench:
   - self-test: when a report arrives, the channel lamps blink once in order and settle;
   - continuity test: when a path is shown, the graph lights it one wire at a time;
   - strip readout: the printed path under a check appears link by link.
   Loaded in the head, so it also sets the opening flags before the page paints.
   Off when the reader prefers reduced motion (html.motion is never set). */
(function () {
  "use strict";

  var STEP_MS = 180;
  var reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  if (reduced) {
    return;
  }
  document.documentElement.classList.add("motion");

  /* The opening (feel.js runs it): the self-test count once a visit, or the curtain still down when
     the last page left through one. If stage.js and feel.js never start, everything is shown in place
     after four seconds (html.is-static drops every hidden starting state). */
  var html = document.documentElement;
  var first = true;
  var curtain = "";
  try {
    first = !window.sessionStorage.getItem("kitwise-opened");
    window.sessionStorage.setItem("kitwise-opened", "1");
    curtain = window.sessionStorage.getItem("kitwise-curtain") || "";
    window.sessionStorage.removeItem("kitwise-curtain");
  } catch (error) {
    first = false;
  }
  if (curtain) {
    html.classList.add("is-curtained");
    html.setAttribute("data-curtain", curtain);
  } else if (first) {
    html.classList.add("is-intro");
  }
  window.setTimeout(function () {
    html.classList.remove("is-intro", "is-curtained");
    html.classList.add("is-ready");
    if (!html.classList.contains("kinetic")) {
      html.classList.add("is-static");
    }
  }, 4000);

  function all(selector, root) {
    return Array.prototype.slice.call((root || document).querySelectorAll(selector));
  }

  function restart(node, name, ms) {
    node.classList.remove(name);
    void node.offsetWidth;
    node.classList.add(name);
    window.setTimeout(function () { node.classList.remove(name); }, ms);
  }

  /* The lamps blink once, channel by channel, then show the real status. */
  function selfTest(verdict) {
    all(".channels", verdict).forEach(function (strip) { restart(strip, "is-selftest", 1100); });
    all(".ro-window", verdict).forEach(function (readout) { restart(readout, "is-selftest", 600); });
  }

  /* Light the highlighted path in the graph from left to right, one wire after the other. */
  function traceGraph(svg) {
    var edges = all(".kw-edge.highlighted", svg);
    var nodes = all(".kw-node.highlighted", svg);
    var items = edges.concat(nodes).map(function (node) {
      var box = node.getBBox ? node.getBBox() : { x: 0 };
      return { node: node, x: box.x };
    }).sort(function (a, b) { return a.x - b.x; });
    if (!edges.length) {
      return;
    }
    items.forEach(function (item, index) {
      var line = item.node.querySelector(".edge-line");
      item.node.style.setProperty("--step", String(Math.floor(index / 2)));
      if (line && line.getTotalLength) {
        item.node.style.setProperty("--len", String(Math.ceil(line.getTotalLength())));
      }
    });
    restart(svg, "is-tracing", Math.ceil(items.length / 2) * STEP_MS + 500);
  }

  /* The path strip under a check prints link by link. */
  function traceStrip(panel) {
    all(".evidence-strip > *", panel).forEach(function (link, index) {
      link.style.setProperty("--step", String(index));
    });
    restart(panel, "is-tracing", 1600);
  }

  function start() {
    var verdict = document.getElementById("verdict");
    var svg = document.getElementById("graph-svg");
    var pending = false;
    if (verdict) {
      new MutationObserver(function () {
        if (verdict.querySelector(".channels, .ro-window")) {
          selfTest(verdict);
        }
      }).observe(verdict, { childList: true });
    }
    if (svg) {
      new MutationObserver(function (records) {
        var ours = records.every(function (record) { return record.target === svg; });
        if (ours || pending || !svg.classList.contains("has-highlight")) {
          return;
        }
        pending = true;
        window.requestAnimationFrame(function () {
          pending = false;
          traceGraph(svg);
        });
      }).observe(svg, { subtree: true, attributes: true, attributeFilter: ["class"] });
    }
    new MutationObserver(function (records) {
      records.forEach(function (record) {
        var panel = record.target;
        if (panel.classList && panel.classList.contains("evidence") && !panel.hidden) {
          traceStrip(panel);
        }
      });
    }).observe(document.body, { subtree: true, attributes: true, attributeFilter: ["hidden"] });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
}());
