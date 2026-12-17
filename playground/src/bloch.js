// Interactive 3D Bloch Sphere Canvas Renderer (Mouse-Draggable Projection)
let blochYaw = 0.62;
let blochPitch = 0.34;

function project3D(x, y, z, cx, cy, R) {
  // Quantum Bloch convention: z up, x toward front-left, y toward front-right
  const cosY = Math.cos(blochYaw), sinY = Math.sin(blochYaw);
  const cosP = Math.cos(blochPitch), sinP = Math.sin(blochPitch);
  const xr = x * cosY - y * sinY;
  const yr = x * sinY + y * cosY;
  const zr = z * cosP - xr * sinP;
  const depth = xr * cosP + z * sinP;
  return { px: cx + yr * R, py: cy - zr * R, depth };
}

function drawBlochCanvas(canvas, vec) {
  const dpr = window.devicePixelRatio || 1;
  const size = 156;
  canvas.width = size * dpr;
  canvas.height = size * dpr;
  canvas.style.width = `${size}px`;
  canvas.style.height = `${size}px`;
  const ctx = canvas.getContext("2d");
  ctx.scale(dpr, dpr);
  const cx = size / 2, cy = size / 2, R = 52;

  ctx.clearRect(0, 0, size, size);

  // Subtle sphere glow gradient
  const grad = ctx.createRadialGradient(cx - 16, cy - 16, 6, cx, cy, R);
  grad.addColorStop(0, "rgba(56, 189, 248, 0.16)");
  grad.addColorStop(1, "rgba(15, 23, 42, 0.65)");
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.fillStyle = grad;
  ctx.fill();
  ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
  ctx.lineWidth = 1.2;
  ctx.stroke();

  // Equator & prime meridian rings
  const drawRing = (pts, stroke) => {
    ctx.beginPath();
    pts.forEach((p, idx) => {
      const pr = project3D(p[0], p[1], p[2], cx, cy, R);
      if (idx === 0) ctx.moveTo(pr.px, pr.py); else ctx.lineTo(pr.px, pr.py);
    });
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1;
    ctx.stroke();
  };
  const eq = [], merX = [], merY = [];
  for (let i = 0; i <= 48; i++) {
    const a = (i / 48) * Math.PI * 2;
    eq.push([Math.cos(a), Math.sin(a), 0]);
    merX.push([Math.cos(a), 0, Math.sin(a)]);
    merY.push([0, Math.cos(a), Math.sin(a)]);
  }
  drawRing(eq, "rgba(148, 163, 184, 0.28)");
  drawRing(merX, "rgba(148, 163, 184, 0.14)");
  drawRing(merY, "rgba(148, 163, 184, 0.14)");

  // Coordinate axes
  const axes = [
    [[0,0,-1],[0,0,1], "|0⟩", "|1⟩", "#38bdf8"],
    [[-1,0,0],[1,0,0], "|+⟩", "", "#94a3b8"],
    [[0,-1,0],[0,1,0], "|+i⟩", "", "#94a3b8"],
  ];
  ctx.font = "600 10px ui-monospace, Consolas, monospace";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  for (const [a, b, lblPos, lblNeg, col] of axes) {
    const p1 = project3D(a[0], a[1], a[2], cx, cy, R);
    const p2 = project3D(b[0], b[1], b[2], cx, cy, R);
    ctx.beginPath();
    ctx.moveTo(p1.px, p1.py);
    ctx.lineTo(p2.px, p2.py);
    ctx.strokeStyle = "rgba(148, 163, 184, 0.25)";
    ctx.lineWidth = 1;
    ctx.stroke();
    if (lblPos) {
      const lp = project3D(b[0]*1.24, b[1]*1.24, b[2]*1.24, cx, cy, R);
      ctx.fillStyle = col;
      ctx.fillText(lblPos, lp.px, lp.py);
    }
    if (lblNeg) {
      const ln = project3D(a[0]*1.24, a[1]*1.24, a[2]*1.24, cx, cy, R);
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(lblNeg, ln.px, ln.py);
    }
  }

  // State vector arrow (or entanglement core dot if r ~ 0)
  const origin = project3D(0, 0, 0, cx, cy, R);
  const tip = project3D(vec.x, vec.y, vec.z, cx, cy, R);
  const entangled = vec.r < 0.98;
  const arrowCol = entangled ? "#34d399" : "#38bdf8";

  if (vec.r > 0.05) {
    ctx.beginPath();
    ctx.moveTo(origin.px, origin.py);
    ctx.lineTo(tip.px, tip.py);
    ctx.strokeStyle = arrowCol;
    ctx.lineWidth = 2.6;
    ctx.lineCap = "round";
    ctx.stroke();
  }
  ctx.beginPath();
  ctx.arc(tip.px, tip.py, entangled ? 5.5 : 4.5, 0, Math.PI * 2);
  ctx.fillStyle = entangled ? "#34d399" : "#f472b6";
  ctx.shadowColor = arrowCol;
  ctx.shadowBlur = 10;
  ctx.fill();
  ctx.shadowBlur = 0;
}

function renderBlochPanel(container, blochList) {
  if (!blochList || !blochList.length) {
    container.innerHTML = `<div class="empty-msg">시뮬레이션 결과가 있으면 각 큐비트의 3D 블로흐 구가 표시됩니다.</div>`;
    return;
  }
  container.innerHTML = "";
  const canvases = [];
  for (const vec of blochList) {
    const ch = QUBIT_CONSONANTS[vec.qubit] || `q${vec.qubit}`;
    const entangled = vec.r < 0.98;
    const card = document.createElement("div");
    card.className = "bloch-card";
    card.innerHTML = `
      <div class="bloch-head">
        <span class="bloch-name">${ch} (q${vec.qubit})</span>
        <span class="bloch-badge ${entangled ? "entangled" : "pure"}">${entangled ? `얽힘 r=${vec.r.toFixed(2)}` : "순수 상태"}</span>
      </div>
      <canvas class="bloch-canvas" title="드래그하여 3D 회전"></canvas>
      <div class="bloch-coords">x:${vec.x.toFixed(2)} y:${vec.y.toFixed(2)} z:${vec.z.toFixed(2)}</div>
    `;
    const cv = card.querySelector("canvas");
    drawBlochCanvas(cv, vec);
    canvases.push({ cv, vec });
    container.appendChild(card);
  }

  let dragging = false, lx = 0, ly = 0;
  const redrawAll = () => canvases.forEach(({ cv, vec }) => drawBlochCanvas(cv, vec));
  canvases.forEach(({ cv }) => {
    cv.addEventListener("pointerdown", e => { dragging = true; lx = e.clientX; ly = e.clientY; cv.setPointerCapture(e.pointerId); });
    cv.addEventListener("pointermove", e => {
      if (!dragging) return;
      blochYaw += (e.clientX - lx) * 0.014;
      blochPitch = Math.max(-1.4, Math.min(1.4, blochPitch + (e.clientY - ly) * 0.014));
      lx = e.clientX; ly = e.clientY;
      redrawAll();
    });
    cv.addEventListener("pointerup", () => { dragging = false; });
  });
}
