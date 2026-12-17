// HanSeul v0.2 JS Transpilers: OpenQASM 3.0 & Qiskit Python
function fmtAngle(angle) {
  const ratio = angle / Math.PI;
  for (const d of [1, 2, 3, 4, 6, 8]) {
    const n = Math.round(ratio * d);
    if (Math.abs(ratio - n / d) < 1e-12) {
      if (n === 0) return "0";
      const s = n < 0 ? "-" : "", a = Math.abs(n);
      if (d === 1) return a === 1 ? `${s}pi` : `${s}${a}*pi`;
      return a === 1 ? `${s}pi/${d}` : `${s}${a}*pi/${d}`;
    }
  }
  return Number(angle.toPrecision(6)).toString();
}

function transpileQASM3(prog) {
  const out = ['OPENQASM 3.0;', 'include "stdgates.inc";'];
  if (prog.numQubits > 0) out.push(`qubit[${prog.numQubits}] q;`);
  if (prog.numCbits > 0) out.push(`bit[${prog.numCbits}] c;`);
  out.push("");
  const emit = (op, ind = "") => {
    if (op.kind === "single") {
      const g = op.gate.toLowerCase();
      out.push(op.angle != null ? `${ind}${g}(${fmtAngle(op.angle)}) q[${op.target}];` : `${ind}${g} q[${op.target}];`);
    } else if (op.kind === "ctrl") {
      const n = op.controls.length, qa = [...op.controls, op.target].map(i => `q[${i}]`).join(", ");
      if (op.gate === "X" && n === 1) out.push(`${ind}cx ${qa};`);
      else if (op.gate === "X" && n === 2) out.push(`${ind}ccx ${qa};`);
      else if (op.gate === "Z" && n === 1) out.push(`${ind}cz ${qa};`);
      else {
        const mod = n === 1 ? "ctrl @ " : `ctrl(${n}) @ `, g = op.gate.toLowerCase();
        out.push(op.angle != null ? `${ind}${mod}${g}(${fmtAngle(op.angle)}) ${qa};` : `${ind}${mod}${g} ${qa};`);
      }
    } else if (op.kind === "measure") out.push(`${ind}c[${op.cbit}] = measure q[${op.qubit}];`);
    else if (op.kind === "reset") out.push(`${ind}reset q[${op.qubit}];`);
    else if (op.kind === "if") {
      out.push(`${ind}if (c[${op.cbit}] == ${op.expected ? "true" : "false"}) {`);
      op.body.forEach(sub => emit(sub, ind + "    "));
      out.push(`${ind}}`);
    }
  };
  prog.ops.forEach(op => emit(op));
  return out.join("\n");
}

function transpileQiskit(prog) {
  const out = [
    "import numpy as np",
    "from qiskit import QuantumCircuit",
    "",
    `qc = QuantumCircuit(${prog.numQubits}, ${prog.numCbits})`,
  ];
  const qa = a => fmtAngle(a).replaceAll("pi", "np.pi");
  const emit = (op, ind = "") => {
    if (op.kind === "single") {
      const g = op.gate.toLowerCase();
      out.push(op.angle != null ? `${ind}qc.${g}(${qa(op.angle)}, ${op.target})` : `${ind}qc.${g}(${op.target})`);
    } else if (op.kind === "ctrl") {
      const n = op.controls.length;
      if (op.gate === "X" && n === 1) out.push(`${ind}qc.cx(${op.controls[0]}, ${op.target})`);
      else if (op.gate === "X" && n === 2) out.push(`${ind}qc.ccx(${op.controls[0]}, ${op.controls[1]}, ${op.target})`);
      else if (op.gate === "Z" && n === 1) out.push(`${ind}qc.cz(${op.controls[0]}, ${op.target})`);
      else if (op.gate === "H" && n === 1) out.push(`${ind}qc.ch(${op.controls[0]}, ${op.target})`);
      else if (["RX","RY","RZ"].includes(op.gate) && n === 1)
        out.push(`${ind}qc.c${op.gate.toLowerCase()}(${qa(op.angle)}, ${op.controls[0]}, ${op.target})`);
      else out.push(`${ind}# multi-ctrl ${op.gate} on [${op.controls.join(",")}] -> ${op.target}`);
    } else if (op.kind === "measure") out.push(`${ind}qc.measure(${op.qubit}, ${op.cbit})`);
    else if (op.kind === "reset") out.push(`${ind}qc.reset(${op.qubit})`);
    else if (op.kind === "if") {
      out.push(`${ind}with qc.if_test((qc.clbits[${op.cbit}], ${op.expected})):`);
      op.body.forEach(sub => emit(sub, ind + "    "));
    }
  };
  prog.ops.forEach(op => emit(op));
  out.push("", "print(qc.draw())");
  return out.join("\n");
}

if (typeof module !== "undefined") {
  module.exports = { transpileQASM3, transpileQiskit };
}
