// Exact Statevector + Dynamic Measurement + Reduced Bloch Vector JS Simulator
const MAX_JS_QUBITS = 12;

function gateMatrix(gate, angle = 0) {
  const s = Math.SQRT1_2;
  switch (gate) {
    case "I": return [1,0, 0,0, 0,0, 1,0];
    case "X": return [0,0, 1,0, 1,0, 0,0];
    case "Y": return [0,0, 0,-1, 0,1, 0,0];
    case "Z": return [1,0, 0,0, 0,0, -1,0];
    case "H": return [s,0, s,0, s,0, -s,0];
    case "S": return [1,0, 0,0, 0,0, 0,1];
    case "SDG": return [1,0, 0,0, 0,0, 0,-1];
    case "T": return [1,0, 0,0, 0,0, s,s];
    case "TDG": return [1,0, 0,0, 0,0, s,-s];
    case "RX": { const c = Math.cos(angle/2), sn = Math.sin(angle/2); return [c,0, 0,-sn, 0,-sn, c,0]; }
    case "RY": { const c = Math.cos(angle/2), sn = Math.sin(angle/2); return [c,0, -sn,0, sn,0, c,0]; }
    case "RZ": { const c = Math.cos(angle/2), sn = Math.sin(angle/2); return [c,-sn, 0,0, 0,0, c,sn]; }
    default: throw new Error(`지원하지 않는 게이트: ${gate}`);
  }
}

function applyUnitary(re, im, nQ, mat, target, controls = []) {
  const size = 1 << nQ;
  const tBit = 1 << (nQ - 1 - target);
  let cMask = 0;
  for (const c of controls) cMask |= 1 << (nQ - 1 - c);
  const [m00r,m00i, m01r,m01i, m10r,m10i, m11r,m11i] = mat;

  for (let i = 0; i < size; i++) {
    if ((i & tBit) !== 0) continue;
    if ((i & cMask) !== cMask) continue;
    const j = i | tBit;
    const ar = re[i], ai = im[i], br = re[j], bi = im[j];
    re[i] = m00r*ar - m00i*ai + m01r*br - m01i*bi;
    im[i] = m00r*ai + m00i*ar + m01r*bi + m01i*br;
    re[j] = m10r*ar - m10i*ai + m11r*br - m11i*bi;
    im[j] = m10r*ai + m10i*ar + m11r*bi + m11i*br;
  }
}

function measureQubit(re, im, nQ, qubit, rand) {
  const size = 1 << nQ, bit = 1 << (nQ - 1 - qubit);
  let p0 = 0;
  for (let i = 0; i < size; i++) if ((i & bit) === 0) p0 += re[i]*re[i] + im[i]*im[i];
  p0 = Math.min(Math.max(p0, 0), 1);
  const outcome = rand() < p0 ? 0 : 1;
  const norm = 1 / Math.sqrt(Math.max(outcome === 0 ? p0 : 1 - p0, 1e-15));
  for (let i = 0; i < size; i++) {
    const isOne = (i & bit) !== 0 ? 1 : 0;
    if (isOne !== outcome) { re[i] = 0; im[i] = 0; }
    else { re[i] *= norm; im[i] *= norm; }
  }
  return outcome;
}

function computeBlochVectors(re, im, nQ) {
  const size = 1 << nQ, out = [];
  for (let q = 0; q < nQ; q++) {
    const bit = 1 << (nQ - 1 - q);
    let rho00 = 0, rho11 = 0, rho01r = 0, rho01i = 0;
    for (let i = 0; i < size; i++) {
      if ((i & bit) !== 0) continue;
      const j = i | bit;
      const ar = re[i], ai = im[i], br = re[j], bi = im[j];
      rho00 += ar*ar + ai*ai;
      rho11 += br*br + bi*bi;
      // rho_01 = sum_rest psi_0 * conj(psi_1)
      rho01r += ar*br + ai*bi;
      rho01i += ai*br - ar*bi;
    }
    const x = 2 * rho01r;
    const y = -2 * rho01i; // Tr(rho Y) = 2 Im(rho_10) = -2 Im(rho_01)
    const z = rho00 - rho11;
    const r = Math.min(1, Math.sqrt(x*x + y*y + z*z));
    out.push({ qubit: q, x, y, z, r, p0: rho00, p1: rho11 });
  }
  return out;
}

function makeRng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6D2B79F5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function execOps(ops, re, im, cbits, nQ, rand) {
  for (const op of ops) {
    if (op.kind === "single") applyUnitary(re, im, nQ, gateMatrix(op.gate, op.angle), op.target);
    else if (op.kind === "ctrl") applyUnitary(re, im, nQ, gateMatrix(op.gate, op.angle), op.target, op.controls);
    else if (op.kind === "measure") cbits[op.cbit] = measureQubit(re, im, nQ, op.qubit, rand);
    else if (op.kind === "reset") {
      if (measureQubit(re, im, nQ, op.qubit, rand) === 1) applyUnitary(re, im, nQ, gateMatrix("X"), op.qubit);
    } else if (op.kind === "if") {
      if (cbits[op.cbit] === op.expected) execOps(op.body, re, im, cbits, nQ, rand);
    }
  }
}

function simulateHanSeul(prog, shots = 1024, seed = 42) {
  const nQ = prog.numQubits, nC = prog.numCbits;
  if (nQ === 0) return { counts: {}, shots, bloch: [], skipped: false, message: "연산이 비어 있습니다." };
  if (nQ > MAX_JS_QUBITS) {
    return {
      counts: {}, shots, bloch: [], skipped: true,
      message: `브라우저 실시간 시뮬레이터는 최대 ${MAX_JS_QUBITS}큐비트까지 지원합니다 (현재 ${nQ}큐비트). 아래 OpenQASM 3.0 / Qiskit 변환 코드는 정상 생성되었습니다!`
    };
  }

  const rand = makeRng(seed);
  const size = 1 << nQ;
  const hasDynamic = prog.ops.some(op => op.kind === "measure" || op.kind === "reset" || op.kind === "if");

  // Capture Bloch spheres right before trailing final measurements (so Bell/Teleportation show pre-readout states!)
  let cut = prog.ops.length;
  while (cut > 0 && prog.ops[cut - 1].kind === "measure") cut--;
  const preRe = new Float64Array(size), preIm = new Float64Array(size);
  preRe[0] = 1;
  const preCbits = new Array(Math.max(nC, 1)).fill(0);
  execOps(prog.ops.slice(0, cut), preRe, preIm, preCbits, nQ, makeRng(seed + 17));
  const bloch = computeBlochVectors(preRe, preIm, nQ);

  const counts = {};
  if (!hasDynamic) {
    const probs = new Float64Array(size);
    let acc = 0;
    for (let i = 0; i < size; i++) { acc += preRe[i]*preRe[i] + preIm[i]*preIm[i]; probs[i] = acc; }
    for (let s = 0; s < shots; s++) {
      const r = rand() * acc;
      let lo = 0, hi = size - 1;
      while (lo < hi) { const mid = (lo + hi) >> 1; if (probs[mid] < r) lo = mid + 1; else hi = mid; }
      const bits = lo.toString(2).padStart(nQ, "0");
      counts[bits] = (counts[bits] || 0) + 1;
    }
    return { counts, shots, bloch, skipped: false, message: "" };
  }

  const re = new Float64Array(size), im = new Float64Array(size);
  const cbits = new Array(Math.max(nC, 1)).fill(0);
  for (let s = 0; s < shots; s++) {
    re.fill(0); im.fill(0); re[0] = 1; cbits.fill(0);
    execOps(prog.ops, re, im, cbits, nQ, rand);
    const key = nC > 0 ? cbits.slice(0, nC).join("") : "0";
    counts[key] = (counts[key] || 0) + 1;
  }
  return { counts, shots, bloch, skipped: false, message: "" };
}

if (typeof module !== "undefined") {
  module.exports = { simulateHanSeul, computeBlochVectors };
}
