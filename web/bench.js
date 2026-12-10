/* KITWISE under the ice. One full-screen WebGL canvas behind the page draws a frozen surface:
   cracked ice (a warped Voronoi field), frost, light moving through the water below (caustics) and film
   grain, brighter towards the bottom. The kit lies under the ice: its drawing is rendered to a texture and
   bent by the water, so it wobbles and catches the light. The pointer ripples the water; a ring of light
   runs out when a report lands.
   Also here: the opening count (99 to 0), the depth ruler on the right, and on the checkers the big counter,
   the ring and the parts that take the status of their checks. Reads only the page; no API calls.
   Static under prefers-reduced-motion; without WebGL the CSS gradient stays and the drawings show as SVG. */
(function () {
  "use strict";

  var canvas = document.getElementById("ice");
  var sprite = document.querySelector(".icon-sprite");
  if (!canvas || !sprite) {
    return;
  }
  var SVG_NS = sprite.namespaceURI;
  var root = document.documentElement;
  var reduced = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  var PARTS = {
    lens: ["lens", "adapter"], battery: ["battery"], charging: ["charger"], memory_card: ["card"],
    processor: ["cpu"], memory: ["ram"], graphics: ["gpu"], storage: ["storage"], cooling: ["cooler"],
    "case": ["case"], power: ["psu"]
  };
  var gl = null, uniforms = {}, texture = null, hasObject = false, objectEl = null;
  var colors = { deep: [0.1, 0.3, 0.24], mid: [0.24, 0.53, 0.44], light: [0.8, 0.93, 0.88] };
  var mouse = { x: -9999, y: -9999, amp: 0 }, pulse = 0, epoch = performance.now(), lastFrame = 0, raf = 0;
  var scale = 1, shown = null, rasterTimer = 0;

  var VERTEX = "attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }";
  var FRAGMENT = [
    "#ifdef GL_FRAGMENT_PRECISION_HIGH",
    "precision highp float;",
    "#else",
    "precision mediump float;",
    "#endif",
    "uniform vec2 uRes; uniform float uTime; uniform vec2 uMouse; uniform float uAmp; uniform float uPulse;",
    "uniform float uScroll; uniform vec3 uDeep; uniform vec3 uMid; uniform vec3 uLight;",
    "uniform sampler2D uObj; uniform vec4 uObjRect; uniform float uHasObj;",
    "float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }",
    "vec2 hash2(vec2 p) { return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), dot(p, vec2(269.5, 183.3)))) * 43758.5453); }",
    "float noise(vec2 p) {",
    "  vec2 i = floor(p); vec2 f = fract(p); vec2 u = f * f * (3.0 - 2.0 * f);",
    "  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);",
    "}",
    "float fbm(vec2 p) {",
    "  float v = 0.0; float a = 0.5;",
    "  for (int i = 0; i < 5; i++) { v += a * noise(p); p = p * 2.03 + 1.7; a *= 0.5; }",
    "  return v;",
    "}",
    /* distance to the nearest crack: the second-nearest minus the nearest Voronoi site */
    "float edges(vec2 p) {",
    "  vec2 n = floor(p); vec2 f = fract(p); float d1 = 8.0; float d2 = 8.0;",
    "  for (int j = -1; j <= 1; j++) { for (int i = -1; i <= 1; i++) {",
    "    vec2 g = vec2(float(i), float(j)); vec2 r = g + hash2(n + g) - f; float d = dot(r, r);",
    "    if (d < d1) { d2 = d1; d1 = d; } else if (d < d2) { d2 = d; }",
    "  } }",
    "  return sqrt(d2) - sqrt(d1);",
    "}",
    /* the classic tileable water caustic */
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
    "  vec2 d = frag - uMouse; float dist = length(d);",
    "  vec2 rip = normalize(d + 0.001) * sin(dist * 0.045 - uTime * 4.5) * uAmp * exp(-dist * 0.005) * 7.0;",
    "  vec2 c0 = uRes * vec2(0.5, 0.45); float dc = length(frag - c0);",
    "  float ring = uPulse * exp(-abs(dc - (1.0 - uPulse) * uRes.x * 0.8) * 0.012);",
    "  vec2 p = (frag + rip + vec2(0.0, uScroll * 0.35)) / uRes.y;",
    "  vec2 warp = vec2(fbm(p * 1.4 + 3.0), fbm(p * 1.4 + 9.0)) - 0.5;",
    "  float frost = fbm(p * 1.3 + warp);",
    "  float speck = fbm(p * 16.0 - 4.0);",
    /* light through the water: a soft web of cells that drifts */
    "  vec2 wq = p * 3.0 + warp * 1.2 + vec2(uTime * 0.03, -uTime * 0.02);",
    "  float web = 1.0 - smoothstep(0.0, 0.14, edges(wq));",
    "  float web2 = 1.0 - smoothstep(0.0, 0.10, edges(wq * 1.9 + 4.0 + vec2(-uTime * 0.02, uTime * 0.025)));",
    /* the ice itself: a few long, sharp fractures, only in places */
    "  float cr = (1.0 - smoothstep(0.0, 0.012, edges(p * 1.7 + 13.0))) * smoothstep(0.48, 0.66, fbm(p * 1.1 + 21.0));",
    "  float cr2 = (1.0 - smoothstep(0.0, 0.008, edges(p * 4.3 + 2.0))) * smoothstep(0.55, 0.7, fbm(p * 1.7 + 5.0)) * 0.6;",
    "  float k = caustic(frag / 230.0 - vec2(250.0) + rip * 0.01, uTime * 0.25);",
    "  vec2 uv = frag / uRes;",
    "  float glow = 1.0 - smoothstep(0.0, 1.15, length((uv - vec2(0.5, -0.08)) * vec2(0.9, 1.25)));",
    "  vec3 col = mix(uDeep, uMid, smoothstep(0.2, 0.8, frost));",
    "  col = mix(col, uLight, glow * 0.62);",
    "  col = mix(col, uLight, smoothstep(0.55, 0.85, frost) * 0.32);",
    "  col = mix(col, uLight, (web * 0.3 + web2 * 0.16) * (0.5 + 0.5 * frost));",
    "  col = mix(col, uLight, clamp(k * 0.3, 0.0, 0.4));",
    "  col += (speck - 0.5) * 0.08;",
    "  float crack = cr + cr2;",
    "  col = mix(col, vec3(1.0), crack * 0.5);",
    "  col = mix(col, uLight, ring * 0.5);",
    "  if (uHasObj > 0.5) {",
    "    vec2 bend = (vec2(fbm(p * 5.0 + uTime * 0.12), fbm(p * 5.0 + 7.0 - uTime * 0.1)) - 0.5) * 16.0 + rip * 1.8 + vec2(k * 6.0, -k * 4.0);",
    "    vec2 ou = (frag + bend - uObjRect.xy) / uObjRect.zw;",
    "    if (ou.x > 0.0 && ou.x < 1.0 && ou.y > 0.0 && ou.y < 1.0) {",
    "      vec4 o = texture2D(uObj, ou);",
    "      col = mix(col, o.rgb, o.a * (0.85 - crack * 0.3));",
    "    }",
    "  }",
    "  col += (hash(frag + fract(uTime * 7.0) * 61.0) - 0.5) * 0.075;",
    "  gl_FragColor = vec4(col, 1.0);",
    "}"
  ].join("\n");

  function all(selector, scope) {
    return Array.prototype.slice.call((scope || document).querySelectorAll(selector));
  }

  function rgb(value) {
    var hex = String(value || "").trim().replace("#", "");
    if (hex.length === 3) { hex = hex.replace(/./g, "$&$&"); }
    if (!/^[0-9a-f]{6}$/i.test(hex)) { return null; }
    return [0, 2, 4].map(function (i) { return parseInt(hex.slice(i, i + 2), 16) / 255; });
  }

  function readColors() {
    var style = getComputedStyle(root);
    colors.deep = rgb(style.getPropertyValue("--ice-deep")) || colors.deep;
    colors.mid = rgb(style.getPropertyValue("--ice-mid")) || colors.mid;
    colors.light = rgb(style.getPropertyValue("--ice-light")) || colors.light;
  }

  /* ------------------------------------------------------------ WebGL */
  function setupGL() {
    var program, buffer, location;
    try {
      gl = canvas.getContext("webgl", { antialias: false, alpha: false, preserveDrawingBuffer: false });
    } catch (error) {
      gl = null;
    }
    if (!gl) { return; }
    function shader(type, source) {
      var s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      return s;
    }
    program = gl.createProgram();
    gl.attachShader(program, shader(gl.VERTEX_SHADER, VERTEX));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      gl = null;
      return;
    }
    gl.useProgram(program);
    buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
    location = gl.getAttribLocation(program, "p");
    gl.enableVertexAttribArray(location);
    gl.vertexAttribPointer(location, 2, gl.FLOAT, false, 0, 0);
    ["uRes", "uTime", "uMouse", "uAmp", "uPulse", "uScroll", "uDeep", "uMid", "uLight", "uObj", "uObjRect", "uHasObj"]
      .forEach(function (name) { uniforms[name] = gl.getUniformLocation(program, name); });
    texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.uniform1i(uniforms.uObj, 0);
    root.classList.add("gl-on");
  }

  function resize() {
    scale = Math.min(window.devicePixelRatio || 1, 1) * 0.85;
    var w = Math.max(1, Math.round(window.innerWidth * scale));
    var h = Math.max(1, Math.round(window.innerHeight * scale));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    if (gl) { gl.viewport(0, 0, w, h); }
  }

  function draw(now) {
    var rect;
    if (!gl) { return; }
    gl.uniform2f(uniforms.uRes, canvas.width, canvas.height);
    gl.uniform1f(uniforms.uTime, reduced ? 14.0 : (now - epoch) / 1000);
    gl.uniform2f(uniforms.uMouse, mouse.x, mouse.y);
    gl.uniform1f(uniforms.uAmp, mouse.amp);
    gl.uniform1f(uniforms.uPulse, pulse);
    gl.uniform1f(uniforms.uScroll, window.scrollY * scale);
    gl.uniform3fv(uniforms.uDeep, colors.deep);
    gl.uniform3fv(uniforms.uMid, colors.mid);
    gl.uniform3fv(uniforms.uLight, colors.light);
    if (hasObject && objectEl && objectEl.getClientRects().length) {
      rect = objectEl.getBoundingClientRect();
      gl.uniform4f(uniforms.uObjRect, rect.left * scale, (window.innerHeight - rect.bottom) * scale,
        Math.max(1, rect.width * scale), Math.max(1, rect.height * scale));
      gl.uniform1f(uniforms.uHasObj, 1);
    } else {
      gl.uniform1f(uniforms.uHasObj, 0);
    }
    gl.drawArrays(gl.TRIANGLES, 0, 6);
  }

  /* About 30 frames a second: slow light needs no more, and laptops thank you. */
  function loop(now) {
    raf = 0;
    if (now - lastFrame >= 32) {
      lastFrame = now;
      mouse.amp *= 0.93;
      pulse = Math.max(0, pulse - 0.02);
      draw(now);
    }
    if (!reduced && !document.hidden) {
      raf = window.requestAnimationFrame(loop);
    }
  }

  function wake() {
    if (gl && !raf) { raf = window.requestAnimationFrame(loop); }
  }

  /* ------------------------------------------------------------ the kit under the ice */
  function statusColor(status) {
    var style = getComputedStyle(root);
    var names = { OK: "--lamp-ok", WARN: "--lamp-warn", MISSING: "--lamp-missing", UNKNOWN: "--lamp-unknown" };
    return names[status] ? style.getPropertyValue(names[status]).trim() : "#f3fffa";
  }

  /* Draw the page's drawing (without its labels) into the texture the shader bends. An SVG drawn as an
     image can't see the page's CSS or sprite, so the symbols are copied in and colours written out. */
  function rasterize() {
    var box, ratio, clone, defs, needed = {}, xml, url, image;
    objectEl = all("[data-under-ice]").filter(function (node) { return node.getClientRects().length; })[0] || null;
    if (!gl || !objectEl) {
      hasObject = false;
      return;
    }
    box = objectEl.getBoundingClientRect();
    ratio = Math.min(window.devicePixelRatio || 1, 2);
    clone = objectEl.cloneNode(true);
    all(".callout, .bp-tag", clone).forEach(function (node) { node.parentNode.removeChild(node); });
    defs = document.createElementNS(SVG_NS, "defs");
    all("use", clone).forEach(function (use) { needed[use.getAttribute("href")] = true; });
    Object.keys(needed).forEach(function (href) {
      var symbol = sprite.querySelector(href);
      if (symbol) { defs.appendChild(symbol.cloneNode(true)); }
    });
    clone.insertBefore(defs, clone.firstChild);
    all(".axis, .leader, .bench-axis", clone).forEach(function (line) {
      line.setAttribute("stroke", "rgba(240,255,249,0.5)");
      line.setAttribute("stroke-width", "1");
      line.setAttribute("stroke-dasharray", line.classList.contains("leader") ? "none" : "6 5");
      line.setAttribute("fill", "none");
    });
    all("use", clone).forEach(function (use) {
      var part = use.closest ? use.closest(".bp") : null;
      var status = part ? ((part.getAttribute("class") || "").match(/st-(\w+)/) || [])[1] : null;
      use.setAttribute("stroke", statusColor(status));
      use.setAttribute("fill", "none");
      use.setAttribute("stroke-linecap", "round");
      use.setAttribute("stroke-linejoin", "round");
      if (status === "MISSING") { use.setAttribute("stroke-dasharray", "5 4"); }
      if (status === "UNKNOWN") { use.setAttribute("stroke-dasharray", "1.5 3.5"); }
    });
    clone.removeAttribute("class");
    clone.setAttribute("width", String(Math.round(box.width * ratio)));
    clone.setAttribute("height", String(Math.round(box.height * ratio)));
    xml = new XMLSerializer().serializeToString(clone);
    url = URL.createObjectURL(new Blob([xml], { type: "image/svg+xml" }));
    image = new Image();
    image.onload = function () {
      var paper = document.createElement("canvas");
      var ctx;
      paper.width = Math.max(1, Math.round(box.width * ratio));
      paper.height = Math.max(1, Math.round(box.height * ratio));
      ctx = paper.getContext("2d");
      ctx.filter = "blur(" + Math.round(7 * ratio) + "px)";
      ctx.globalAlpha = 0.55;
      ctx.drawImage(image, 0, 0, paper.width, paper.height);
      ctx.filter = "none";
      ctx.globalAlpha = 1;
      ctx.drawImage(image, 0, 0, paper.width, paper.height);
      URL.revokeObjectURL(url);
      gl.bindTexture(gl.TEXTURE_2D, texture);
      gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, paper);
      hasObject = true;
      draw(performance.now());
      wake();
    };
    image.src = url;
  }

  function rasterizeSoon() {
    window.clearTimeout(rasterTimer);
    rasterTimer = window.setTimeout(rasterize, 120);
  }

  /* ------------------------------------------------------------ liquid type, counts */
  function settle(ms, nodes) {
    var map = document.getElementById("liquid-map");
    var began = performance.now();
    if (!map || reduced) { return; }
    nodes.forEach(function (node) { node.classList.add("liquid-in"); });
    (function step(now) {
      var p = Math.min(1, (now - began) / ms);
      map.setAttribute("scale", String(Math.round(40 * Math.pow(1 - p, 2.2))));
      if (p < 1) {
        window.requestAnimationFrame(step);
      } else {
        nodes.forEach(function (node) { node.classList.remove("liquid-in"); });
      }
    }(began));
  }

  function countTo(node, value, ms, done) {
    var from = Number(node.textContent) || 0;
    var began = performance.now();
    if (reduced || from === value) {
      node.textContent = String(value);
      if (done) { done(); }
      return;
    }
    (function step(now) {
      var p = Math.min(1, (now - began) / ms);
      node.textContent = String(Math.round(from + (value - from) * (1 - Math.pow(1 - p, 3))));
      if (p < 1) {
        window.requestAnimationFrame(step);
      } else if (done) {
        done();
      }
    }(began));
  }

  /* The opening: 99 counts down to 0 over the ice, then the page settles in through the water. */
  function opening() {
    var loader = document.getElementById("loader");
    var num = document.getElementById("loader-num");
    if (!root.classList.contains("is-loading") || !loader || !num) {
      return;
    }
    countTo(num, 0, 1500, function () {
      loader.classList.add("is-done");
      root.classList.remove("is-loading");
      pulse = 1;
      settle(1200, all(".hero h1, .page-head h1, .bench-num").filter(function (n) { return n.getClientRects().length; }));
      window.setTimeout(function () { loader.style.display = "none"; }, 600);
      wake();
    });
  }

  /* ------------------------------------------------------------ the depth ruler */
  function buildRuler() {
    var ruler = document.getElementById("ruler");
    var marks;
    if (!ruler) { return; }
    marks = all("[data-ruler]").filter(function (node) { return node.getClientRects().length && !node.hidden; });
    ruler.textContent = "";
    marks.forEach(function (node, index) {
      var link = document.createElement("a");
      var name = document.createElement("span");
      link.href = "#";
      name.className = "ruler-name";
      name.textContent = node.getAttribute("data-ruler");
      link.appendChild(name);
      link.appendChild(document.createTextNode(String(index).padStart(2, "0")));
      link.setAttribute("aria-label", node.getAttribute("data-ruler"));
      link.addEventListener("click", function (event) {
        event.preventDefault();
        node.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
      });
      link.__target = node;
      ruler.appendChild(link);
    });
    markRuler();
  }

  function markRuler() {
    var ruler = document.getElementById("ruler");
    var links = ruler ? Array.prototype.slice.call(ruler.children) : [];
    var current = null;
    links.forEach(function (link) {
      if (link.__target.getBoundingClientRect().top < window.innerHeight * 0.4) { current = link; }
    });
    links.forEach(function (link) { link.classList.toggle("is-current", link === (current || links[0])); });
  }

  /* Label tapes take the width of their text, whatever the font. */
  function fitTags() {
    all(".bp-tag, .exploded .callout").forEach(function (tag) {
      var text = tag.querySelector("text");
      var rect = tag.querySelector("rect");
      var pad = tag.classList.contains("callout") ? 14 : 28;
      if (text && rect && text.getComputedTextLength && text.getComputedTextLength()) {
        rect.setAttribute("width", String(Math.ceil(text.getComputedTextLength() + pad)));
      }
    });
  }

  /* ------------------------------------------------------------ the checkers */
  function storeNodes() {
    var text = (document.getElementById("store-badge-text") || {}).textContent || "";
    var match = text.replace(/,/g, "").match(/(\d+)\s*nodes/);
    return match ? Number(match[1]) : null;
  }

  function showReport() {
    var hero = document.getElementById("bench-hero");
    var verdict = document.getElementById("verdict");
    var num = document.getElementById("bench-num");
    var label = document.getElementById("bench-label");
    var channels = verdict ? all(".ch[data-requirement]", verdict) : [];
    var count = (document.getElementById("graph-count") || {}).textContent || "";
    var match = count.replace(/,/g, "").match(/(\d+)\s*nodes/);
    var key = channels.map(function (ch) { return ch.className + ch.getAttribute("data-requirement"); }).join("|") + count;
    if (!hero || !channels.length || key === shown) { return; }
    shown = key;
    all(".bp[data-part]", hero).forEach(function (part) { part.setAttribute("class", "bp"); });
    channels.forEach(function (ch) {
      var status = (ch.className.match(/st-(\w+)/) || [])[1] || "";
      (PARTS[ch.getAttribute("data-requirement")] || []).forEach(function (name) {
        var part = hero.querySelector('.bp[data-part="' + name + '"]');
        if (part) { part.setAttribute("class", "bp st-" + status); }
      });
    });
    hero.classList.add("has-report");
    if (match && num) {
      countTo(num, Number(match[1]), 1000);
      label.textContent = "nodes this kit touches · of " + (storeNodes() || "the") + " in the graph";
    }
    hero.classList.remove("is-ringing");
    void hero.offsetWidth;
    hero.classList.add("is-ringing");
    window.setTimeout(function () { hero.classList.remove("is-ringing"); }, 1600);
    pulse = 1;
    settle(1100, [num, hero.querySelector(".bench-parts")].filter(Boolean));
    rasterize();
    buildRuler();
    wake();
  }

  function start() {
    var verdict = document.getElementById("verdict");
    var badge = document.getElementById("store-badge-text");
    var main = document.getElementById("main");
    var num = document.getElementById("bench-num");
    readColors();
    setupGL();
    resize();
    draw(performance.now());
    wake();
    opening();
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () { fitTags(); rasterizeSoon(); });
    } else {
      fitTags();
      rasterizeSoon();
    }
    buildRuler();
    window.addEventListener("resize", function () { resize(); rasterizeSoon(); buildRuler(); draw(performance.now()); });
    window.addEventListener("scroll", function () { markRuler(); if (reduced) { draw(performance.now()); } }, { passive: true });
    window.addEventListener("hashchange", function () { window.setTimeout(function () { rasterizeSoon(); buildRuler(); }, 60); });
    document.addEventListener("visibilitychange", wake);
    window.addEventListener("pointermove", function (event) {
      mouse.x = event.clientX * scale;
      mouse.y = (window.innerHeight - event.clientY) * scale;
      mouse.amp = Math.min(1, mouse.amp + 0.12);
      wake();
    }, { passive: true });
    new MutationObserver(function () { readColors(); rasterizeSoon(); draw(performance.now()); })
      .observe(root, { attributes: true, attributeFilter: ["data-theme"] });
    if (window.matchMedia) {
      window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", function () { readColors(); wake(); });
    }
    if (main) {
      new MutationObserver(function () { rasterizeSoon(); buildRuler(); })
        .observe(main, { subtree: true, attributes: true, attributeFilter: ["hidden"] });
    }
    if (badge && num) {
      new MutationObserver(function () {
        var nodes = storeNodes();
        var hero = document.getElementById("bench-hero");
        if (nodes && hero && !hero.classList.contains("has-report")) { countTo(num, nodes, 700); }
      }).observe(badge, { childList: true, characterData: true, subtree: true });
    }
    if (verdict) {
      new MutationObserver(function () { window.setTimeout(showReport, 0); }).observe(verdict, { childList: true });
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
}());
