/* KITWISE bench light: the strip at the top of the camera and PC checkers.
   - A small WebGL shader draws light moving over the bench like caustics through water, with film grain;
     the pointer ripples it, and a ring of light runs out when a report lands.
   - The kit is drawn apart (line art); each part takes the status of its check when a report arrives.
   - A big counter shows the whole graph's nodes, then counts down to the nodes this kit touches,
     through a liquid distortion that settles.
   Reads only the page (no API calls). Static when the reader prefers reduced motion; plain when WebGL is off. */
(function () {
  "use strict";

  var hero = document.getElementById("bench-hero");
  if (!hero) {
    return;
  }
  var canvas = hero.querySelector(".bench-canvas");
  var num = document.getElementById("bench-num");
  var label = document.getElementById("bench-label");
  var liquid = document.getElementById("liquid-map");
  var reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var PARTS = {
    lens: ["lens", "adapter"], battery: ["battery"], charging: ["charger"], memory_card: ["card"],
    processor: ["cpu"], memory: ["ram"], graphics: ["gpu"], storage: ["storage"], cooling: ["cooler"],
    "case": ["case"], power: ["psu"]
  };
  var gl = null, program = null, uniforms = {}, colors = { base: [0.8, 0.84, 0.82], light: [1, 1, 1] };
  var mouse = { x: -9999, y: -9999, amp: 0 }, pulse = 0, epoch = performance.now(), visible = true, raf = 0;
  var shown = null, lastFrame = 0;

  var VERTEX = "attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }";
  var FRAGMENT = [
    "precision mediump float;",
    "uniform vec2 uRes; uniform float uTime; uniform vec2 uMouse; uniform float uAmp; uniform float uPulse;",
    "uniform vec3 uBase; uniform vec3 uLight;",
    "float hash(vec2 q) { return fract(sin(dot(q, vec2(127.1, 311.7))) * 43758.5453); }",
    /* the classic tileable water caustic: a few iterations of a sin/cos warp */
    "float caustic(vec2 q, float t) {",
    "  vec2 i = q; float c = 1.0; float inten = 0.005;",
    "  for (int n = 0; n < 4; n++) {",
    "    float tt = t * (1.0 - (3.5 / float(n + 1)));",
    "    i = q + vec2(cos(tt - i.x) + sin(tt + i.y), sin(tt - i.y) + cos(tt + i.x));",
    "    c += 1.0 / length(vec2(q.x / (sin(i.x + tt) / inten), q.y / (cos(i.y + tt) / inten)));",
    "  }",
    "  c /= 4.0; c = 1.17 - pow(c, 1.4);",
    "  return pow(abs(c), 8.0);",
    "}",
    "void main() {",
    "  vec2 frag = gl_FragCoord.xy;",
    "  vec2 q = frag / 140.0 - vec2(250.0, 250.0);",
    "  vec2 d = frag - uMouse; float dist = length(d);",
    "  q += normalize(d + 0.001) * sin(dist * 0.055 - uTime * 5.0) * 0.12 * uAmp * exp(-dist * 0.0065);",
    "  vec2 c0 = uRes * vec2(0.62, 0.5); float dc = length(frag - c0);",
    "  float ring = uPulse * exp(-abs(dc - (1.0 - uPulse) * uRes.x * 0.7) * 0.018);",
    "  float k = caustic(q, uTime * 0.32);",
    "  float k2 = caustic(frag / 260.0 - vec2(243.0, 251.0), uTime * 0.21);",
    "  vec3 col = mix(uBase, uLight, clamp(k * 0.8 + k2 * 0.35 + ring * 0.55, 0.0, 1.0));",
    "  col += (hash(frag + fract(uTime * 7.0) * 61.0) - 0.5) * 0.045;",
    "  vec2 uv = frag / uRes;",
    "  float v = smoothstep(1.15, 0.15, length((uv - vec2(0.62, 0.5)) * vec2(1.0, 1.6)));",
    "  gl_FragColor = vec4(mix(uBase, col, 0.45 + 0.55 * v), 1.0);",
    "}"
  ].join("\n");

  function rgb(value) {
    var hex = String(value || "").trim().replace("#", "");
    if (hex.length === 3) { hex = hex.replace(/./g, "$&$&"); }
    if (!/^[0-9a-f]{6}$/i.test(hex)) { return null; }
    return [0, 2, 4].map(function (i) { return parseInt(hex.slice(i, i + 2), 16) / 255; });
  }

  function readColors() {
    var style = getComputedStyle(hero);
    colors.base = rgb(style.getPropertyValue("--hero-base")) || colors.base;
    colors.light = rgb(style.getPropertyValue("--hero-light")) || colors.light;
  }

  function setupGL() {
    var vs, fs, buffer, location;
    try {
      gl = canvas.getContext("webgl", { antialias: false, alpha: false, preserveDrawingBuffer: false });
    } catch (error) {
      gl = null;
    }
    if (!gl) {
      hero.classList.add("no-gl");
      return;
    }
    function shader(type, source) {
      var s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      return s;
    }
    vs = shader(gl.VERTEX_SHADER, VERTEX);
    fs = shader(gl.FRAGMENT_SHADER, FRAGMENT);
    program = gl.createProgram();
    gl.attachShader(program, vs);
    gl.attachShader(program, fs);
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      gl = null;
      hero.classList.add("no-gl");
      return;
    }
    gl.useProgram(program);
    buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
    location = gl.getAttribLocation(program, "p");
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location, 2, gl.FLOAT, false, 0, 0);
    ["uRes", "uTime", "uMouse", "uAmp", "uPulse", "uBase", "uLight"].forEach(function (name) {
      uniforms[name] = gl.getUniformLocation(program, name);
    });
  }

  function resize() {
    var ratio = Math.min(window.devicePixelRatio || 1, 1.5);
    var w = Math.max(1, Math.round(hero.clientWidth * ratio));
    var h = Math.max(1, Math.round(hero.clientHeight * ratio));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    if (gl) { gl.viewport(0, 0, w, h); }
  }

  function draw(now) {
    var t = (now - epoch) / 1000;
    if (!gl) { return; }
    gl.uniform2f(uniforms.uRes, canvas.width, canvas.height);
    gl.uniform1f(uniforms.uTime, reduced ? 12.0 : t);
    gl.uniform2f(uniforms.uMouse, mouse.x, mouse.y);
    gl.uniform1f(uniforms.uAmp, mouse.amp);
    gl.uniform1f(uniforms.uPulse, pulse);
    gl.uniform3fv(uniforms.uBase, colors.base);
    gl.uniform3fv(uniforms.uLight, colors.light);
    gl.drawArrays(gl.TRIANGLES, 0, 6);
  }

  /* About 30 frames a second is plenty for slow light, and kinder to laptop batteries. */
  function loop(now) {
    raf = 0;
    if (now - lastFrame >= 32) {
      lastFrame = now;
      mouse.amp *= 0.92;
      pulse = Math.max(0, pulse - 0.024);
      draw(now);
    }
    if (visible && !reduced && !document.hidden) {
      raf = window.requestAnimationFrame(loop);
    }
  }

  function wake() {
    if (!raf && gl) { raf = window.requestAnimationFrame(loop); }
  }

  /* Liquid distortion on the counter and the drawing, from strong to none. */
  function settle(ms) {
    var began = performance.now();
    if (!liquid || reduced) { return; }
    hero.classList.add("is-liquid");
    (function step(now) {
      var p = Math.min(1, (now - began) / ms);
      liquid.setAttribute("scale", String(Math.round(34 * Math.pow(1 - p, 2.2))));
      if (p < 1) {
        window.requestAnimationFrame(step);
      } else {
        hero.classList.remove("is-liquid");
      }
    }(began));
  }

  function countTo(value, ms) {
    var from = Number(num.textContent) || 0;
    var began = performance.now();
    if (reduced || from === value) {
      num.textContent = String(value);
      return;
    }
    (function step(now) {
      var p = Math.min(1, (now - began) / ms);
      var eased = 1 - Math.pow(1 - p, 3);
      num.textContent = String(Math.round(from + (value - from) * eased));
      if (p < 1) { window.requestAnimationFrame(step); }
    }(began));
  }

  function storeNodes() {
    var text = (document.getElementById("store-badge-text") || {}).textContent || "";
    var match = text.replace(/,/g, "").match(/(\d+)\s*nodes/);
    return match ? Number(match[1]) : null;
  }

  /* Paint each drawn part with the status of its check, then count down to this kit's nodes. */
  function showReport() {
    var verdict = document.getElementById("verdict");
    var channels = verdict ? Array.prototype.slice.call(verdict.querySelectorAll(".ch[data-requirement]")) : [];
    var count = (document.getElementById("graph-count") || {}).textContent || "";
    var match = count.replace(/,/g, "").match(/(\d+)\s*nodes/);
    var key = channels.map(function (ch) { return ch.className + ch.getAttribute("data-requirement"); }).join("|") + count;
    if (!channels.length || key === shown) { return; }
    shown = key;
    Array.prototype.forEach.call(hero.querySelectorAll(".bp[data-part]"), function (part) {
      part.setAttribute("class", "bp");
    });
    channels.forEach(function (ch) {
      var status = (ch.className.match(/st-(\w+)/) || [])[1] || "";
      (PARTS[ch.getAttribute("data-requirement")] || []).forEach(function (name) {
        var part = hero.querySelector('.bp[data-part="' + name + '"]');
        if (part) { part.setAttribute("class", "bp st-" + status); }
      });
    });
    hero.classList.add("has-report");
    if (match) {
      countTo(Number(match[1]), 900);
      label.textContent = "nodes this kit touches · of " + (storeNodes() || "the") + " in the graph";
    }
    pulse = 1;
    settle(1100);
    wake();
  }

  function start() {
    var verdict = document.getElementById("verdict");
    var results = document.getElementById("results");
    var badge = document.getElementById("store-badge-text");
    readColors();
    setupGL();
    resize();
    draw(performance.now());
    wake();
    if (window.ResizeObserver) {
      new ResizeObserver(function () { resize(); draw(performance.now()); }).observe(hero);
    }
    if (window.IntersectionObserver) {
      new IntersectionObserver(function (entries) {
        visible = entries[0].isIntersecting;
        wake();
      }).observe(hero);
    }
    document.addEventListener("visibilitychange", wake);
    hero.addEventListener("pointermove", function (event) {
      var box = canvas.getBoundingClientRect();
      var ratio = canvas.width / Math.max(1, box.width);
      mouse.x = (event.clientX - box.left) * ratio;
      mouse.y = (box.bottom - event.clientY) * ratio;
      mouse.amp = Math.min(1, mouse.amp + 0.18);
      wake();
    });
    new MutationObserver(function () { readColors(); draw(performance.now()); })
      .observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
    if (window.matchMedia) {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () { readColors(); wake(); });
    }
    if (badge) {
      new MutationObserver(function () {
        var nodes = storeNodes();
        if (nodes && !hero.classList.contains("has-report")) { countTo(nodes, 700); settle(800); }
      }).observe(badge, { childList: true, characterData: true, subtree: true });
    }
    if (verdict) {
      new MutationObserver(function () { window.setTimeout(showReport, 0); }).observe(verdict, { childList: true });
    }
    if (results) {
      new MutationObserver(function () {
        hero.classList.toggle("is-scanning", results.classList.contains("is-busy"));
      }).observe(results, { attributes: true, attributeFilter: ["class"] });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
}());
