// Crisp SVG Quantum Circuit Diagram Renderer with Hangul Syllable Annotations
const GATE_STYLES = {
  H:     { fill: "#0ea5e9", stroke: "#38bdf8", text: "#f0f9ff" },
  X:     { fill: "#ea580c", stroke: "#fb923c", text: "#fff7ed" },
  Y:     { fill: "#d97706", stroke: "#fbbf24", text: "#fffbeb" },
  Z:     { fill: "#7c3aed", stroke: "#a78bfa", text: "#f5f3ff" },
  S:     { fill: "#6d28d9", stroke: "#c4b5fd", text: "#f5f3ff" },
  SDG:   { fill: "#5b21b6", stroke: "#c4b5fd", text: "#f5f3ff" },
  T:     { fill: "#4f46e5", stroke: "#818cf8", text: "#eef2ff" },
  TDG:   { fill: "#4338ca", stroke: "#818cf8", text: "#eef2ff" },
  RX:    { fill: "#c2410c", stroke: "#fdba74", text: "#fff7ed" },
  RY:    { fill: "#b45309", stroke: "#fcd34d", text: "#fffbeb" },
  RZ:    { fill: "#6d28d9", stroke: "#ddd6fe", text: "#f5f3ff" },
  RESET: { fill: "#be123c", stroke: "#fb7185", text: "#fff1f2" },
};

function shortGateLabel(op) {
  if (op.kind === "reset") return "|0⟩";
  const g = op.gate === "SDG" ? "S†" : op.gate === "TDG" ? "T†" : op.gate;
  if (op.angle != null) {
    const ratio = op.angle / Math.PI;
    const nice = Math.abs(ratio - Math.round(ratio * 4) / 4) < 1e-6 && ratio !== 0
      ? `${(Math.round(ratio * 4) / 4).toString().replace("0.5","π/2").replace("0.25","π/4").replace("0.75","3π/4").replace(/^1$/,"π")}`
      : op.angle.toFixed(2);
    return `${g}(${nice})`;
  }
  return g;
}

function opQubits(op) {
  if (op.kind === "single") return [op.target];
  if (op.kind === "ctrl") return [...op.controls, op.target];
  if (op.kind === "measure" || op.kind === "reset") return [op.qubit];
  if (op.kind === "if") return Array.from(new Set(op.body.flatMap(opQubits)));
  return [];
}

function renderCircuitSVG(prog) {
  const nQ = prog.numQubits;
  if (nQ === 0) {
    return `<div class="empty-msg">한슬 코드를 입력하면 실시간 양자 회로도가 여기에 그려집니다.</div>`;
  }

  // Pack ops into columns (greedy ASAP layer scheduling)
  const columns = [];
  const flatOps = prog.ops;
  for (const op of flatOps) {
    const qs = opQubits(op);
    const minQ = Math.min(...qs), maxQ = Math.max(...qs);
    // Find earliest column where span [minQ..maxQ] is free and after all previous deps
    let colIdx = columns.length;
    for (let c = columns.length - 1; c >= 0; c--) {
      const col = columns[c];
      const conflict = col.some(item => {
        const is = opQubits(item);
        const imin = Math.min(...is), imax = Math.max(...is);
        const overlap = !(maxQ < imin || minQ > imax);
        const shared = qs.some(q => is.includes(q));
        return overlap || shared || item.kind === "if" || op.kind === "if";
      });
      if (conflict) break;
      colIdx = c;
    }
    if (colIdx === columns.length) columns.push([]);
    columns[colIdx].push(op);
  }

  const leftPad = 78, colW = 68, rowH = 54, topPad = 26, bottomPad = 42;
  const width = Math.max(460, leftPad + columns.length * colW + 40);
  const height = topPad + nQ * rowH + bottomPad;

  const esc = s => String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
  const parts = [`<svg class="circuit-svg" viewBox="0 0 ${width} ${height}" width="${width}" height="${height}" xmlns="http://www.w3.org/2000/svg">`];

  // Qubit wires + Hangul labels
  for (let q = 0; q < nQ; q++) {
    const y = topPad + q * rowH + rowH / 2;
    const ch = QUBIT_CONSONANTS[q] || "";
    const label = ch ? `${ch} (q${q})` : `q${q}`;
    parts.push(`<line x1="${leftPad}" y1="${y}" x2="${width - 20}" y2="${y}" stroke="#334155" stroke-width="2" />`);
    parts.push(`<text x="${leftPad - 12}" y="${y + 5}" text-anchor="end" fill="#cbd5e1" font-size="13" font-weight="600" font-family="ui-monospace,Consolas,monospace">${esc(label)}</text>`);
  }

  const drawSingleBox = (cx, cy, label, style, condTag = "") => {
    const bw = label.length > 4 ? 54 : 36, bh = 32;
    parts.push(`<rect x="${cx - bw/2}" y="${cy - bh/2}" width="${bw}" height="${bh}" rx="7" fill="${style.fill}" stroke="${style.stroke}" stroke-width="1.8" />`);
    parts.push(`<text x="${cx}" y="${cy + 4.5}" text-anchor="middle" fill="${style.text}" font-size="${label.length > 4 ? 10 : 13}" font-weight="700" font-family="ui-monospace,Consolas,monospace">${esc(label)}</text>`);
    if (condTag) {
      parts.push(`<text x="${cx}" y="${cy - bh/2 - 5}" text-anchor="middle" fill="#fb7185" font-size="10" font-weight="700">${esc(condTag)}</text>`);
    }
  };

  const drawOp = (op, cx, condTag = "") => {
    if (op.kind === "single" || op.kind === "reset") {
      const q = op.kind === "reset" ? op.qubit : op.target;
      const cy = topPad + q * rowH + rowH / 2;
      const style = GATE_STYLES[op.kind === "reset" ? "RESET" : op.gate] || GATE_STYLES.H;
      drawSingleBox(cx, cy, shortGateLabel(op), style, condTag);
    } else if (op.kind === "measure") {
      const cy = topPad + op.qubit * rowH + rowH / 2;
      parts.push(`<rect x="${cx - 18}" y="${cy - 16}" width="36" height="32" rx="7" fill="#065f46" stroke="#34d399" stroke-width="1.8" />`);
      parts.push(`<path d="M ${cx - 10} ${cy + 6} A 10 10 0 0 1 ${cx + 10} ${cy + 6}" fill="none" stroke="#a7f3d0" stroke-width="1.8" />`);
      parts.push(`<line x1="${cx}" y1="${cy + 6}" x2="${cx + 8}" y2="${cy - 7}" stroke="#ecfdf5" stroke-width="2" stroke-linecap="round" />`);
      parts.push(`<text x="${cx}" y="${cy + 27}" text-anchor="middle" fill="#34d399" font-size="9.5" font-family="ui-monospace,monospace">c[${op.cbit}]</text>`);
    } else if (op.kind === "ctrl") {
      const allQ = [...op.controls, op.target];
      const yMin = topPad + Math.min(...allQ) * rowH + rowH / 2;
      const yMax = topPad + Math.max(...allQ) * rowH + rowH / 2;
      const color = op.gate === "Z" ? "#a78bfa" : "#34d399";
      parts.push(`<line x1="${cx}" y1="${yMin}" x2="${cx}" y2="${yMax}" stroke="${color}" stroke-width="2.4" />`);
      for (const c of op.controls) {
        const cy = topPad + c * rowH + rowH / 2;
        parts.push(`<circle cx="${cx}" cy="${cy}" r="6" fill="${color}" stroke="#0b0e17" stroke-width="1.5" />`);
      }
      const ty = topPad + op.target * rowH + rowH / 2;
      if (op.gate === "X") {
        parts.push(`<circle cx="${cx}" cy="${ty}" r="13" fill="#0b0e17" stroke="${color}" stroke-width="2.2" />`);
        parts.push(`<line x1="${cx - 8}" y1="${ty}" x2="${cx + 8}" y2="${ty}" stroke="${color}" stroke-width="2.2" />`);
        parts.push(`<line x1="${cx}" y1="${ty - 8}" x2="${cx}" y2="${ty + 8}" stroke="${color}" stroke-width="2.2" />`);
      } else if (op.gate === "Z" && op.controls.length === 1) {
        parts.push(`<circle cx="${cx}" cy="${ty}" r="6" fill="${color}" stroke="#0b0e17" stroke-width="1.5" />`);
      } else {
        drawSingleBox(cx, ty, shortGateLabel(op), GATE_STYLES[op.gate] || GATE_STYLES.Z, condTag);
      }
    } else if (op.kind === "if") {
      const tag = `c[${op.cbit}]==${op.expected}`;
      op.body.forEach(sub => drawOp(sub, cx, tag));
    }
  };

  columns.forEach((col, cIdx) => {
    const cx = leftPad + cIdx * colW + colW / 2;
    const labels = Array.from(new Set(col.map(o => o.source).filter(Boolean))).join(",");
    col.forEach(op => drawOp(op, cx));
    if (labels) {
      parts.push(`<text x="${cx}" y="${height - 14}" text-anchor="middle" fill="#94a3b8" font-size="11.5" font-weight="600">${esc(labels)}</text>`);
    }
  });

  parts.push("</svg>");
  return parts.join("");
}
