(() => {
  const canvas = document.getElementById("milo-canvas");
  const ctx = canvas?.getContext("2d");
  if (!ctx) {
    console.warn("Milo illustration: 2D canvas is unavailable. Showing the static artwork.");
    return;
  }

  const stage = canvas.closest(".milo-playground");
  const counter = stage.querySelector("#milo-gem-counter");
  const readout = stage.querySelector("#milo-action-readout");
  const playback = stage.querySelector("[data-milo-mode='auto']");
  const buttons = [...stage.querySelectorAll("[data-milo-mode]:not([data-milo-mode='auto'])")];
  const actions = ["dig", "collect", "run", "push"];
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const durations = { dig: 1.9, collect: 2, run: 1.7, push: 2.1 };
  const outline = "#0b171f";
  let action = "dig";
  let elapsed = 0;
  let gems = 0;
  let collected = false;
  let sequence = -1;
  let playing = false;
  let inView = false;
  let frame = 0;
  let lastTime = 0;

  const clamp = (n) => Math.max(0, Math.min(1, n));
  const ramp = (n, from, to) => clamp((n - from) / (to - from));
  const ease = (n) => n * n * (3 - 2 * n);
  const mix = (a, b, n) => a + (b - a) * n;

  function polygon(points, fill, stroke) {
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (const point of points.slice(1)) ctx.lineTo(...point);
    ctx.closePath();
    ctx.fillStyle = fill;
    ctx.fill();
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.stroke();
    }
  }

  function line(points, color, width = 2) {
    ctx.beginPath();
    ctx.moveTo(...points[0]);
    for (const point of points.slice(1)) ctx.lineTo(...point);
    ctx.strokeStyle = color;
    ctx.lineWidth = width;
    ctx.stroke();
  }

  function ellipse(x, y, rx, ry, color, stroke) {
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
    if (stroke) {
      ctx.strokeStyle = stroke;
      ctx.stroke();
    }
  }

  function rounded(x, y, w, h, r, color) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
    ctx.fillStyle = color;
    ctx.strokeStyle = outline;
    ctx.fill();
    ctx.stroke();
  }

  function drawMilo(x, y, stride, bob, lean, swing, holdingGem) {
    ellipse(x, y, 26, 4, "#10191e80");
    ctx.save();
    ctx.translate(x, y - bob);
    ctx.rotate(lean);
    ctx.lineWidth = 2;

    for (const side of [-1, 1]) {
      ctx.save();
      ctx.translate(side * 7, -24);
      ctx.rotate(stride * side);
      rounded(-6, 0, 12, 18, 4, side === -1 ? "#b08a51" : "#dcb574");
      rounded(-6, 15, 17, 9, 3, side === -1 ? "#2b3c46" : "#445b63");
      ctx.restore();
    }
    rounded(-17, -51, 33, 29, 8, "#317478");
    line([[-10, -47], [-7, -27]], "#e7b975", 4);
    line([[7, -47], [5, -27]], "#d4a25f", 4);
    rounded(-16, -27, 31, 6, 2, "#78543c");
    rounded(-3, -28, 8, 7, 2, "#dab47a");

    ellipse(0, -60, 16, 16, "#ecb385", outline);
    polygon([[-15, -59], [-7, -53], [9, -54], [15, -60], [17, -49], [7, -43], [-5, -44], [-14, -50]], "#975a3b", outline);
    line([[-8, -51], [1, -53], [10, -51]], "#6d422e");
    ellipse(8, -60, 2.4, 3, outline);
    ellipse(14, -56, 4, 3, "#efb886");
    ellipse(-1, -69, 19, 13, "#d28a54", outline);
    line([[-14, -73], [-8, -77], [1, -78]], "#f1bd82");
    rounded(-21, -68, 42, 5, 2, "#935e3f");
    rounded(-23, -64, 47, 4, 2, "#e6a970");
    ellipse(13, -72, 7, 6, "#e8bf77", outline);
    polygon([[11, -76], [16, -75], [18, -71], [14, -68], [9, -71]], "#76c6ac");
    line([[11, -74], [15, -74]], "#d2ecd3", 1);

    ctx.translate(6, -44);
    ctx.rotate(swing);
    ctx.lineWidth = 2;
    rounded(-4, -4, 23, 9, 4, "#3c8589");
    ellipse(17, 0, 5, 5, "#805537", outline);
    if (holdingGem) {
      drawGem(20, -10, .56);
    } else if (action !== "push") {
      rounded(15, -26, 4, 35, 2, "#bc8959");
      polygon([[3, -22], [12, -28], [23, -29], [31, -23], [21, -24], [12, -23]], "#a5bbc0", outline);
      line([[12, -26], [21, -27]], "#d1ddda", 1);
    }
    ctx.restore();
  }

  function drawGem(x, y, scale = 1) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(scale, scale);
    polygon([[-7, -17], [7, -17], [15, -5], [0, 17], [-15, -5]], "#e0b35e", outline);
    polygon([[-7, -17], [7, -17], [9, -5], [-9, -5]], "#ffe6a8");
    polygon([[-9, -5], [0, 17], [0, -5]], "#f6d17d");
    polygon([[9, -5], [15, -5], [0, 17]], "#b38644");
    line([[-15, -5], [15, -5]], "#a57539", 1);
    ctx.restore();
  }

  function drawBoulder(x, y, angle) {
    ellipse(x, y, 28, 5, "#10191e85");
    ctx.save();
    ctx.translate(x, y - 23);
    ctx.rotate(angle);
    ctx.lineWidth = 2;
    polygon([[-26, 1], [-17, -22], [8, -25], [24, -15], [28, 8], [16, 20], [-11, 22]], "#4c6068", outline);
    polygon([[-17, -22], [8, -25], [24, -15], [-4, -13], [-24, 4]], "#71828a");
    polygon([[8, 3], [24, -15], [28, 8], [16, 20], [-11, 22]], "#354953");
    line([[-5, -15], [-1, -8], [2, 1], [-5, 13]], "#9aabb1", 1.5);
    line([[2, 1], [13, -4]], "#9aabb1", 1.5);
    ctx.restore();
  }

  function drawEarth(x, y, height) {
    polygon([[x - 22, y], [x - 22, y - height + 7], [x - 13, y - height],
      [x + 6, y - height + 3], [x + 19, y - height - 1], [x + 23, y]], "#78553e", outline);
    if (height > 15) {
      line([[x - 16, y - height + 7], [x - 9, y - height + 5], [x + 12, y - height + 9]], "#b48761", 2);
      line([[x - 15, y - 8], [x - 7, y - 10], [x + 14, y - 5]], "#976b4b", 2);
    }
  }

  function drawFloor(w, y) {
    ctx.fillStyle = "#142129";
    ctx.fillRect(0, y, w, 54);
    line([[0, y], [w, y]], "#758792", 2);
    for (let x = (w % 52) / 2 - 52; x < w; x += 52) {
      ctx.fillStyle = "#243640";
      ctx.fillRect(x + 2, y + 3, 48, 42);
      line([[x + 6, y + 8], [x + 46, y + 8], [x + 46, y + 40]], "#4a606b", 1);
      line([[x + 14, y + 14], [x + 38, y + 35]], "#526772");
      line([[x + 38, y + 14], [x + 14, y + 35]], "#526772");
    }
  }

  let width = 0;
  let height = 0;
  let scale = 1;

  function render() {
    if (!width || !height) return;
    ctx.setTransform(canvas.width / width, 0, 0, canvas.height / height, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.scale(scale, scale);
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    const w = width / scale;
    const ground = height / scale - 48;
    const center = w / 2;
    const reach = Math.min(w * .28, 235);
    const p = clamp(elapsed / durations[action]);
    let x = center - reach;
    let stride = 0;
    let bob = 0;
    let lean = 0;
    let swing = -.28;
    let holdingGem = false;

    drawFloor(w, ground);
    if (action === "push") {
      const slide = ease(ramp(p, .12, .9));
      const travel = Math.min(reach, 130) * slide;
      x = center - 54 + travel;
      lean = .17;
      swing = -.1;
      stride = Math.sin(slide * 20) * .26;
      drawBoulder(center + travel, ground, travel / 25);
    } else if (action === "run") {
      const run = ease(ramp(p, 0, .94));
      const pace = Math.sin(run * Math.PI);
      x = mix(center - reach, center + reach, run);
      stride = Math.sin(run * 34) * .68 * pace;
      bob = Math.abs(stride) * 12;
      lean = .14 * pace;
      swing += stride * .45;
    } else if (action === "collect") {
      const approach = ease(ramp(p, 0, .58));
      x = mix(x, center + 10, approach);
      stride = Math.sin(approach * 21) * .45 * Math.sin(approach * Math.PI);
      holdingGem = p >= .58;
      if (!holdingGem) drawGem(center + 40, ground - 19);
      swing = holdingGem ? mix(-.28, -1.1, ease(ramp(p, .58, .77))) : -.28;
    } else {
      const approach = ease(ramp(p, 0, .44));
      x = mix(x, center - 37, approach);
      stride = Math.sin(approach * 17) * .4 * Math.sin(approach * Math.PI);
      swing = -.28 - 1.3 * ease(ramp(p, .44, .61)) + 2.1 * ease(ramp(p, .61, .74)) - .8 * ease(ramp(p, .79, 1));
      drawEarth(center + 20, ground, mix(40, 8, ease(ramp(p, .72, .82))));
      const chip = ramp(p, .72, .94);
      if (chip > 0 && chip < 1) {
        ctx.globalAlpha = 1 - chip;
        for (let i = 0; i < 5; i++) {
          const cx = center + 10 + (i - 2) * 21 * chip;
          const cy = ground - 23 - (14 + i * 4) * Math.sin(chip * Math.PI) + 21 * chip;
          polygon([[cx - 3, cy], [cx + 1, cy - 3], [cx + 4, cy + 2]], "#c28e66");
        }
        ctx.globalAlpha = 1;
      }
    }
    drawMilo(x, ground, stride, bob, lean, swing, holdingGem);
  }

  function resize() {
    const bounds = canvas.getBoundingClientRect();
    width = bounds.width;
    height = bounds.height;
    if (!width || !height) return;
    // Draw in cave units, but use the actual displayed aspect ratio and pixel density.
    scale = Math.min(height / 230, width / 320);
    const density = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * density);
    canvas.height = Math.round(height * density);
    render();
  }

  function formatCount() {
    counter.textContent = new Intl.NumberFormat(document.documentElement.lang, { numberingSystem: "latn" }).format(gems);
  }

  function updatePlayback() {
    playback.hidden = reduced.matches;
    const sequencePlaying = sequence >= 0 && playing;
    playback.dataset.playing = String(sequencePlaying);
    playback.textContent = sequence < 0 ? tr("k035", "Play all")
      : sequencePlaying ? tr("ui.pauseAnimation", "Pause") : tr("ui.resumeAnimation", "Resume");
    formatCount();
  }

  function collectGem() {
    if (action !== "collect" || collected || elapsed < durations.collect * .58) return;
    collected = true;
    gems += 1;
    formatCount();
    if (sequence < 0) readout.textContent = `${tr("ux.gems", "Gems")}: ${counter.textContent}`;
  }

  function syncFrame() {
    if (playing && inView && !document.hidden) {
      if (!frame) frame = requestAnimationFrame(tick);
    } else {
      cancelAnimationFrame(frame);
      frame = 0;
      lastTime = 0;
    }
  }

  function begin(next) {
    action = next;
    elapsed = reduced.matches ? durations[action] : 0;
    collected = false;
    lastTime = 0;
    playing = !reduced.matches;
    buttons.forEach((button) => { button.dataset.active = String(button.dataset.miloMode === action); });
    collectGem();
    render();
    syncFrame();
  }

  function tick(now) {
    frame = 0;
    if (lastTime) elapsed += Math.min((now - lastTime) / 1000, .05);
    lastTime = now;
    collectGem();
    render();
    if (elapsed >= durations[action]) {
      if (sequence >= 0 && sequence + 1 < actions.length) {
        begin(actions[++sequence]);
        return;
      }
      playing = false;
      sequence = -1;
      updatePlayback();
    }
    syncFrame();
  }

  function stop() {
    sequence = -1;
    playing = false;
    updatePlayback();
    syncFrame();
  }

  buttons.forEach((button) => {
    button.disabled = false;
    button.addEventListener("click", () => {
      stop();
      readout.textContent = button.textContent;
      begin(button.dataset.miloMode);
    });
  });
  playback.addEventListener("click", () => {
    if (sequence >= 0) {
      playing = !playing;
      updatePlayback();
      syncFrame();
    } else {
      sequence = 0;
      begin(actions[0]);
      updatePlayback();
    }
  });
  canvas.hidden = false;
  stage.querySelector(".milo-still").hidden = true;
  resize();
  new ResizeObserver(resize).observe(canvas);
  new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
    syncFrame();
  }).observe(canvas);
  document.addEventListener("visibilitychange", syncFrame);
  document.addEventListener("gemrift:lang", updatePlayback);
  reduced.addEventListener("change", stop);
  updatePlayback();
})();
