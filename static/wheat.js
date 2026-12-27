(function () {
  "use strict";

  const DURATION_MS = 1200;
  const GOLD_SHADES = [
    "#FCE28B",
    "#F8D86A",
    "#F5C542",
    "#E5A93C",
    "#D4922A",
    "#C97E22",
  ];

  const reducedMotion = () =>
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let canvas = null;
  let ctx = null;
  let rafId = null;
  let startTime = 0;
  let grains = [];
  let vw = 0;
  let vh = 0;

  function ensureCanvas() {
    if (canvas) return canvas;
    canvas = document.createElement("canvas");
    canvas.id = "wheat-canvas";
    canvas.setAttribute("aria-hidden", "true");
    canvas.style.cssText =
      "position:fixed;inset:0;width:100vw;height:100vh;pointer-events:none;z-index:9999;display:none;";
    document.body.appendChild(canvas);
    ctx = canvas.getContext("2d");
    return canvas;
  }

  function resizeCanvas() {
    ensureCanvas();
    const dpr = Math.max(1, window.devicePixelRatio || 1);
    vw = window.innerWidth;
    vh = window.innerHeight;
    canvas.width = Math.round(vw * dpr);
    canvas.height = Math.round(vh * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  function rand(min, max) {
    return min + Math.random() * (max - min);
  }

  function spawnGrains() {
    const isPhone = vw <= 760;
    const count = isPhone ? 35 : 70;
    const list = [];
    for (let i = 0; i < count; i++) {
      const length = rand(isPhone ? 10 : 12, isPhone ? 20 : 26);
      const width = length * rand(0.32, 0.44);
      list.push({
        x: rand(-60, vw * 0.9),
        y: rand(-40, vh + 40),
        vx: rand(vw * 0.42, vw * 0.95),
        vy: rand(-vh * 0.16, vh * 0.24),
        wobbleAmp: rand(10, 32),
        wobbleFreq: rand(2.5, 5.5),
        wobblePhase: rand(0, Math.PI * 2),
        angle: rand(0, Math.PI * 2),
        spin: rand(-5.2, 5.2),
        length,
        width,
        color: GOLD_SHADES[Math.floor(Math.random() * GOLD_SHADES.length)],
        delay: rand(0, 0.16),
      });
    }
    return list;
  }

  function drawGrain(g) {
    const halfL = g.length * 0.5;
    const halfW = g.width * 0.5;

    ctx.save();
    ctx.translate(g.x, g.y);
    ctx.rotate(g.angle);

    // Tapered golden wheat kernel silhouette
    ctx.beginPath();
    ctx.moveTo(-halfL, 0);
    ctx.quadraticCurveTo(0, -halfW * 1.45, halfL, 0);
    ctx.quadraticCurveTo(0, halfW * 1.45, -halfL, 0);
    ctx.closePath();
    ctx.fillStyle = g.color;
    ctx.fill();

    // Subtle warm center crease line
    ctx.beginPath();
    ctx.moveTo(-halfL * 0.72, 0);
    ctx.quadraticCurveTo(0, -halfW * 0.12, halfL * 0.72, 0);
    ctx.strokeStyle = "rgba(92, 50, 12, 0.42)";
    ctx.lineWidth = Math.max(0.9, g.width * 0.1);
    ctx.lineCap = "round";
    ctx.stroke();

    // Soft specular highlight along upper edge
    ctx.beginPath();
    ctx.moveTo(-halfL * 0.5, -halfW * 0.35);
    ctx.quadraticCurveTo(0, -halfW * 0.72, halfL * 0.45, -halfW * 0.3);
    ctx.strokeStyle = "rgba(255, 250, 224, 0.55)";
    ctx.lineWidth = Math.max(0.8, g.width * 0.12);
    ctx.stroke();

    ctx.restore();
  }

  function stop() {
    if (rafId !== null) {
      cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (ctx && canvas) {
      ctx.clearRect(0, 0, vw, vh);
      canvas.style.display = "none";
    }
  }

  function frame(now) {
    const elapsedMs = now - startTime;
    const progress = elapsedMs / DURATION_MS;

    if (progress >= 1) {
      stop();
      return;
    }

    // Smooth fade in (0..0.12) and gentle fade out (0.65..1.0)
    let alpha = 1;
    if (progress < 0.12) {
      alpha = progress / 0.12;
    } else if (progress > 0.65) {
      alpha = Math.max(0, 1 - (progress - 0.65) / 0.35);
    }

    ctx.clearRect(0, 0, vw, vh);
    ctx.globalAlpha = alpha;

    const dtSec = Math.min(0.05, (elapsedMs - (frame._prevMs || 0)) / 1000);
    frame._prevMs = elapsedMs;
    const tSec = elapsedMs / 1000;

    for (let i = 0; i < grains.length; i++) {
      const g = grains[i];
      if (progress < g.delay) continue;
      g.x += g.vx * dtSec;
      g.y += g.vy * dtSec + Math.sin(tSec * g.wobbleFreq + g.wobblePhase) * g.wobbleAmp * dtSec;
      g.angle += g.spin * dtSec;
      drawGrain(g);
    }

    ctx.globalAlpha = 1;
    rafId = requestAnimationFrame(frame);
  }

  function startTransition() {
    if (reducedMotion()) return;
    stop();
    resizeCanvas();
    grains = spawnGrains();
    frame._prevMs = 0;
    startTime = performance.now();
    canvas.style.display = "block";
    rafId = requestAnimationFrame(frame);
  }

  function bindTabs() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", startTransition);
    });
    window.addEventListener("resize", () => {
      if (rafId !== null) resizeCanvas();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", bindTabs);
  } else {
    bindTabs();
  }
})();
