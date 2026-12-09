/* KITWISE motion: the page is set like print.
   Rules draw across, headlines are set word by word, section labels type out, numbers count up,
   reports print like a slip, and each new graph draws itself. It runs in <head> on both pages
   (index.html and pc.html), so nothing flashes before it starts.
   Nothing moves when the reader asks for reduced motion, and nothing is hidden without this script:
   every hidden starting state in styles.css sits under html.motion, which only this file sets. */
(function () {
  "use strict";

  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !("IntersectionObserver" in window) || !window.requestAnimationFrame) {
    return;
  }
  document.documentElement.classList.add("motion");

  /* What rises into view, and what draws its top rule, as the page scrolls. */
  var REVEAL = [
    ".section-head", ".grid-label", ".problem-card", ".feature", ".step", ".verdict-card", ".cta-band",
    ".stats-band > div", ".page-hero > :not(.eyebrow)", ".pipe-step", ".page-section > h2", ".page-section > p",
    ".info-card", ".tech-grid li", ".faq", ".legal-section", ".limit-list li", ".callout", ".table-wrap"
  ];
  var RULES = [".section", ".cta-band", ".problem-card", ".feature", ".step", ".verdict-card", ".info-card", ".tech-grid li"];
  var STAGGERED = [".problem-grid", ".feature-grid", ".steps", ".verdict-grid", ".stats-band", ".tech-grid", ".info-grid"];

  function all(selector, scope) {
    return Array.prototype.slice.call((scope || document).querySelectorAll(selector));
  }

  /* The headline, set word by word: each word rises from behind its own baseline. */
  function setWords(heading) {
    var index = 0;
    var words;
    function walk(node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        if (child.nodeType === 3) {
          var fragment = document.createDocumentFragment();
          child.textContent.split(/(\s+)/).forEach(function (part) {
            var outer;
            var inner;
            if (!part) {
              return;
            }
            if (/^\s+$/.test(part)) {
              fragment.appendChild(document.createTextNode(part));
              return;
            }
            outer = document.createElement("span");
            inner = document.createElement("span");
            outer.className = "w";
            inner.textContent = part;
            inner.style.setProperty("--w", String(index));
            index += 1;
            outer.appendChild(inner);
            fragment.appendChild(outer);
          });
          node.replaceChild(fragment, child);
        } else if (child.nodeType === 1 && child.tagName.toLowerCase() !== "svg") {
          walk(child);
        }
      });
    }
    walk(heading);
    heading.style.setProperty("--words", String(index));
    heading.classList.add("is-set");
    /* Each word rises inside a mask; once the last one is up, descenders and italic overhangs come out.
       A view shown again replays the rise, so the masks come back when it starts. */
    words = heading.querySelectorAll(".w > span");
    heading.addEventListener("animationstart", function (event) {
      if (event.animationName === "word-up") {
        heading.classList.remove("is-done");
      }
    });
    heading.addEventListener("animationend", function (event) {
      if (event.target === words[words.length - 1]) {
        heading.classList.add("is-done");
      }
    });
  }

  /* A list the page fills in later comes in item by item, the first time only. */
  function staggerOnce(host) {
    var observer = new MutationObserver(function () {
      if (!host.children.length) {
        return;
      }
      Array.prototype.forEach.call(host.children, function (child, index) {
        child.style.setProperty("--i", String(index));
      });
      host.classList.add("is-listed");
      observer.disconnect();
    });
    observer.observe(host, { childList: true });
  }

  /* Each new graph draws itself: nodes appear column by column, left to right, then every
     relationship is drawn along its own length. graph.js redraws only for a new report; showing a
     path just toggles classes, so this runs once per report. Returns the draw function, so a report
     that unfolds later (see stageReports) can draw its graph when the graph comes into view. */
  function watchGraph(svg) {
    var timer = null;
    function xOf(node) {
      var match = /translate\(([-\d.]+)/.exec(node.getAttribute("transform") || "");
      return match ? Math.round(parseFloat(match[1])) : 0;
    }
    function draw() {
      var nodes = all(".kw-node", svg);
      var columns = [];
      if (!nodes.length || !svg.getClientRects().length) {
        return;
      }
      nodes.forEach(function (node) {
        if (columns.indexOf(xOf(node)) < 0) {
          columns.push(xOf(node));
        }
      });
      columns.sort(function (a, b) { return a - b; });
      nodes.forEach(function (node) {
        node.style.setProperty("--col", String(columns.indexOf(xOf(node))));
      });
      all(".kw-edge .edge-line", svg).forEach(function (path) {
        var start = /M\s*([-\d.]+)/.exec(path.getAttribute("d") || "");
        var startX = start ? parseFloat(start[1]) : 0;
        var column = 0;
        columns.forEach(function (x, index) {
          if (x <= startX) {
            column = index;
          }
        });
        path.style.setProperty("--len", String(Math.ceil(path.getTotalLength())));
        path.style.setProperty("--col", String(column));
      });
      svg.classList.remove("is-drawing");
      void svg.getBoundingClientRect();
      svg.classList.add("is-drawing");
      window.clearTimeout(timer);
      timer = window.setTimeout(function () {
        svg.classList.remove("is-drawing");
      }, 350 + columns.length * 160 + 1100);
    }
    new MutationObserver(draw).observe(svg, { childList: true });
    return draw;
  }

  /* "$1,265" counts up from $0; ranges such as "$83–123" stay as they are. */
  function countMoney(node) {
    var match = /^\$([\d,]+)$/.exec(node.textContent.trim());
    var target = match ? parseInt(match[1].replace(/,/g, ""), 10) : 0;
    var start = null;
    var written;
    if (!target) {
      return;
    }
    written = "$0";
    node.textContent = written;
    function frame(now) {
      var t;
      if (node.textContent !== written) {
        return;
      }
      if (start === null) {
        start = now;
      }
      t = Math.min(1, (now - start) / 900);
      written = "$" + Math.round(t === 1 ? target : target * (1 - Math.pow(2, -10 * t))).toLocaleString("en-US");
      node.textContent = written;
      if (t < 1) {
        window.requestAnimationFrame(frame);
      }
    }
    window.requestAnimationFrame(frame);
  }

  function make(tag, className, text) {
    var node = document.createElement(tag);
    if (className) {
      node.className = className;
    }
    if (text) {
      node.textContent = text;
    }
    return node;
  }

  /* Showing a report. Instead of the report appearing at once, KITWISE shows the four steps it really
     takes, with real figures (listings, nodes and relationships, the verdict), then the report unfolds
     section by section: the verdict prints, the checks follow, the graph draws itself, and the fixes
     and questions come last. It plays when the checker first opens with a report, when a demo kit is
     clicked, and when listings are added or checked in "Paste listings". Editing a pasted listing and
     confirming a seller's answer update the report in place. */
  var STEPS = [
    "Reading the listings",
    "Matching each mention to one catalog product",
    "Walking the graph",
    "Deciding the verdict"
  ];
  /* Pacing: each step of the check slip, the pause on the finished slip, and when each report
     section comes in after it (verdict, checks, graph, fixes, the rest). */
  var STEP_MS = 700;
  var PAUSE_MS = 600;
  var UNFOLD_MS = [0, 460, 1050, 1600, 1950];
  /* If no check starts this long after the slip reaches "Walking the graph" (a link-only paste, say),
     the slip steps aside. */
  var GIVE_UP_MS = 2500;

  function stageReports(drawGraph) {
    var list = document.getElementById("kit-list");
    var results = document.getElementById("results");
    var report = document.getElementById("report");
    var verdict = document.getElementById("verdict");
    var errorAlert = document.getElementById("error-alert");
    var input = document.getElementById("listings-input");
    var cards = document.getElementById("listing-cards");
    var checkView = document.querySelector('[data-view="check"]');
    var store = window.location.pathname.indexOf("/pc") === 0 ? "data/pc.rl" : "data/kitwise.rl";
    var timers = [];
    var run = 0;
    var panel = null;
    if (!results || !report || !verdict) {
      return;
    }

    function later(fn, ms) {
      timers.push(window.setTimeout(fn, ms));
    }

    function busy() {
      return results.getAttribute("aria-busy") === "true";
    }

    function reset() {
      timers.forEach(window.clearTimeout);
      timers = [];
      results.classList.remove("is-staging");
      Array.prototype.forEach.call(report.children, function (section) {
        section.classList.remove("kw-wait", "kw-in");
      });
      if (panel && panel.parentNode) {
        panel.parentNode.removeChild(panel);
      }
      panel = null;
    }

    function buildPanel(title, listings) {
      var head = make("p", "stage-head");
      var steps = make("ol", "stage-steps");
      var bar = make("div", "stage-bar");
      panel = make("div", "stage card");
      panel.setAttribute("role", "status");
      head.appendChild(make("span", null, "Checking"));
      head.appendChild(make("span", null, store));
      panel.appendChild(head);
      panel.appendChild(make("p", "stage-title", title));
      STEPS.forEach(function (words, index) {
        var step = make("li", "stage-step");
        var done = make("span", "stage-done");
        step.appendChild(make("span", "stage-no", "0" + (index + 1)));
        step.appendChild(make("span", "stage-what", words));
        done.innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-check"></use></svg>';
        done.appendChild(make("span", "stage-fact", index === 0 && listings ? listings : ""));
        step.appendChild(done);
        steps.appendChild(step);
      });
      bar.appendChild(make("span"));
      panel.appendChild(steps);
      panel.appendChild(bar);
      results.insertBefore(panel, results.firstChild);
    }

    /* A demo kit opened from a link: its name and listing count come in as soon as the list marks it. */
    function refreshFromKit() {
      var kit = selectedKit();
      var first = panel && panel.querySelector(".stage-step .stage-fact");
      if (!panel || !panel.hasAttribute("data-kit") || !kit.found) {
        return;
      }
      panel.querySelector(".stage-title").textContent = kit.title;
      if (first && !first.textContent && kit.listings) {
        first.textContent = kit.listings;
      }
    }

    function setStep(index, state, fact) {
      var step = panel && panel.querySelectorAll(".stage-step")[index];
      if (!step) {
        return;
      }
      refreshFromKit();
      step.classList.remove("is-active");
      step.classList.add(state);
      if (fact) {
        step.querySelector(".stage-fact").textContent = fact;
      }
      if (state === "is-done") {
        panel.querySelector(".stage-bar span").style.transform = "scaleX(" + ((index + 1) / STEPS.length) + ")";
      }
    }

    /* Once the report is in, the slip takes its real name and figures from it. */
    function fillFromReport() {
      var name = verdict.querySelector(".verdict-top .eyebrow");
      var listed = /\d+\s+listings?/.exec(verdict.textContent);
      var first = panel && panel.querySelector(".stage-step .stage-fact");
      if (!panel) {
        return;
      }
      if (name && name.textContent) {
        panel.querySelector(".stage-title").textContent = name.textContent;
      }
      if (first && !first.textContent && listed) {
        first.textContent = listed[0];
      }
    }

    function unfold(mine) {
      var sections = Array.prototype.slice.call(report.children);
      sections.forEach(function (section) {
        section.classList.add("kw-wait");
      });
      panel.classList.add("is-leaving");
      later(function () {
        if (mine !== run) {
          return;
        }
        if (panel && panel.parentNode) {
          panel.parentNode.removeChild(panel);
        }
        panel = null;
        results.classList.remove("is-staging");
        sections.forEach(function (section, index) {
          later(function () {
            if (mine !== run) {
              return;
            }
            section.classList.remove("kw-wait");
            section.classList.add("kw-in");
            if (section === verdict) {
              all(".stat-value", verdict).forEach(countMoney);
            }
            if (section.id === "graph-view" && drawGraph) {
              drawGraph();
            }
          }, UNFOLD_MS[Math.min(index, UNFOLD_MS.length - 1)] + Math.max(0, index - UNFOLD_MS.length + 1) * 200);
        });
        later(function () {
          if (mine === run) {
            sections.forEach(function (section) {
              section.classList.remove("kw-in");
            });
          }
        }, UNFOLD_MS[UNFOLD_MS.length - 1] + sections.length * 200 + 900);
      }, 420); /* .stage.is-leaving in styles.css */
    }

    /* options: title, listings (the first step's figure, if known now), waitForRender (a new report is
       on its way, as opposed to one already on the page). */
    function stage(options) {
      var mine;
      var arrived = !options.waitForRender;
      var waiting = null;
      var watcher;
      reset();
      run += 1;
      mine = run;
      buildPanel(options.title, options.listings);
      if (options.kit) {
        panel.setAttribute("data-kit", "");
        later(refreshFromKit, 150);
      }
      results.classList.add("is-staging");
      setStep(0, "is-active");
      watcher = new MutationObserver(function () {
        if (mine !== run) {
          watcher.disconnect();
          return;
        }
        if (errorAlert && !errorAlert.hidden) {
          watcher.disconnect();
          reset();
          return;
        }
        if (verdict.children.length) {
          arrived = true;
          watcher.disconnect();
          if (waiting) {
            waiting();
          }
        }
      });
      watcher.observe(verdict, { childList: true });
      if (errorAlert) {
        watcher.observe(errorAlert, { attributes: true, attributeFilter: ["hidden"] });
      }
      later(function () {
        var pasted = cards ? cards.querySelectorAll(".listing-card").length : 0;
        setStep(0, "is-done", !options.listings && pasted ? pasted + (pasted === 1 ? " listing" : " listings") : "");
        setStep(1, "is-active");
      }, STEP_MS);
      later(function () { setStep(1, "is-done"); setStep(2, "is-active"); }, STEP_MS * 2);
      later(function () {
        var since = Date.now();
        var sawBusy = false;
        function finish() {
          var count = document.getElementById("graph-count");
          var label = verdict.querySelector(".verdict-label");
          waiting = null;
          fillFromReport();
          setStep(2, "is-done", count ? count.textContent : "");
          setStep(3, "is-active");
          later(function () {
            if (mine !== run) {
              return;
            }
            setStep(3, "is-done", label ? label.textContent : "");
            later(function () {
              if (mine === run) {
                unfold(mine);
              }
            }, PAUSE_MS);
          }, STEP_MS);
        }
        function check() {
          if (mine !== run || arrived) {
            return;
          }
          if (busy()) {
            sawBusy = true;
          } else if (sawBusy || Date.now() - since > GIVE_UP_MS) {
            watcher.disconnect();
            reset();
            return;
          }
          later(check, 250);
        }
        if (arrived) {
          finish();
        } else {
          waiting = finish;
          later(check, 250);
        }
      }, STEP_MS * 3);
    }

    function selectedKit() {
      var card = list && list.querySelector('.kit-card[aria-pressed="true"]');
      var meta = card && card.querySelector(".kit-meta");
      var listed = meta && /\d+\s+listings?/.exec(meta.textContent);
      return {
        found: !!(card && card.querySelector(".kit-name")),
        title: card && card.querySelector(".kit-name") ? card.querySelector(".kit-name").textContent : "",
        listings: listed ? listed[0] : ""
      };
    }

    function pasted() {
      stage({ title: "Your listings", listings: "", waitForRender: true });
    }

    /* A paste or an added listing starts a check only if it adds cards (a bare link does not). */
    function pastedIfCardsChange() {
      var changed = false;
      var watch = new MutationObserver(function () {
        changed = true;
      });
      watch.observe(cards, { childList: true, subtree: true });
      window.setTimeout(function () {
        watch.disconnect();
        if (changed) {
          pasted();
        }
      }, 80);
    }

    /* The checker's first showing with a report: the camera page's check view the first time it opens
       (its demo kit loads while the home page is up), or the PC page opened on a demo build link. */
    function firstOpen() {
      var kit;
      if (window.location.hash === "#paste") {
        return;
      }
      kit = selectedKit();
      stage({ title: kit.title, listings: kit.listings, kit: true, waitForRender: !verdict.children.length || busy() });
    }
    if (checkView) {
      if (!checkView.hidden) {
        firstOpen();
      } else {
        var viewWatcher = new MutationObserver(function () {
          if (!checkView.hidden) {
            viewWatcher.disconnect();
            firstOpen();
          }
        });
        viewWatcher.observe(checkView, { attributes: true, attributeFilter: ["hidden"] });
      }
    } else if (/^#kit=/.test(window.location.hash)) {
      firstOpen();
    }

    /* A click in the demo list. Capture: this runs before the page's own handler starts the request. */
    if (list) {
      list.addEventListener("click", function (event) {
        var card = event.target.closest && event.target.closest(".kit-card");
        var meta = card && card.querySelector(".kit-meta");
        var listed = meta && /\d+\s+listings?/.exec(meta.textContent);
        if (card && !card.disabled) {
          stage({
            title: card.querySelector(".kit-name") ? card.querySelector(".kit-name").textContent : "Demo kit",
            listings: listed ? listed[0] : "",
            waitForRender: true
          });
        }
      }, true);
    }

    /* "Paste listings": a paste or an added listing (camera page), and the Check buttons. The same
       conditions as the page's own handlers, so the slip only runs when a check will. */
    if (input) {
      input.addEventListener("paste", function (event) {
        var text = event.clipboardData ? event.clipboardData.getData("text") : "";
        if (cards && !input.value.trim() && text && text.trim()) {
          pastedIfCardsChange();
        }
      }, true);
      input.addEventListener("keydown", function (event) {
        if (cards && (event.metaKey || event.ctrlKey) && event.key === "Enter" && input.value.trim()) {
          pastedIfCardsChange();
        }
      }, true);
    }
    [
      ["add-listing", function () { return cards && input && input.value.trim(); }, pastedIfCardsChange],
      ["load-example", function () { return !!cards; }, pastedIfCardsChange],
      ["check-kit", function () { return cards && cards.querySelector(".listing-card"); }, pasted],
      ["check-pasted", function () { return input && input.value.trim(); }, pasted]
    ].forEach(function (entry) {
      var button = document.getElementById(entry[0]);
      if (button) {
        button.addEventListener("click", function () {
          if (!button.disabled && entry[1]()) {
            entry[2]();
          }
        }, true);
      }
    });
  }

  /* A number counts up from zero. If the page rewrites it meanwhile (live store counts), the page wins. */
  function countUp(node) {
    var target = parseInt(node.textContent.replace(/[^\d]/g, ""), 10);
    var start = null;
    var written;
    if (!target) {
      return;
    }
    written = "0";
    node.textContent = written;
    function frame(now) {
      var t;
      if (node.textContent !== written) {
        return;
      }
      if (start === null) {
        start = now;
      }
      t = Math.min(1, (now - start) / 1500);
      written = String(t === 1 ? target : Math.round(target * (1 - Math.pow(2, -10 * t))));
      node.textContent = written;
      if (t < 1) {
        window.requestAnimationFrame(frame);
      }
    }
    window.requestAnimationFrame(frame);
  }

  /* The live report prints once its content arrives; then the graph path walks in, node by node. */
  function watchPreview(preview) {
    new MutationObserver(function () {
      if (!preview.querySelector(".pv-head")) {
        return;
      }
      all(".evidence-strip > *", preview).forEach(function (piece, index) {
        piece.style.setProperty("--i", String(index));
      });
      preview.classList.remove("is-printed");
      void preview.offsetWidth;
      preview.classList.add("is-printed");
    }).observe(preview, { childList: true });
  }

  function start() {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) {
          return;
        }
        entry.target.classList.add("is-in");
        all("[data-count]", entry.target).concat(entry.target.hasAttribute("data-count") ? [entry.target] : [])
          .forEach(countUp);
        observer.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.12 });

    STAGGERED.forEach(function (selector) {
      all(selector).forEach(function (group) {
        Array.prototype.forEach.call(group.children, function (child, index) {
          child.style.setProperty("--rv-i", String(index));
        });
      });
    });
    all(REVEAL.join(",")).forEach(function (node) {
      node.classList.add("rv");
    });
    all(RULES.join(",")).forEach(function (node) {
      node.classList.add("rv-line");
    });
    all(".stats-band strong").forEach(function (node) {
      node.setAttribute("data-count", "");
    });
    all(".rv, .rv-line").forEach(function (node) {
      observer.observe(node);
    });

    all(".hero h1, .page-head h1").forEach(setWords);
    all("#home-preview").forEach(watchPreview);
    all("#kit-list").forEach(staggerOnce);
    all("#graph-svg").forEach(function (svg) {
      stageReports(watchGraph(svg));
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
})();
