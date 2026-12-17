// HanSeul v0.2 JS Engine: Unicode Jamo parser + OpenQASM 3.0 & Qiskit transpilers
const HANGUL_BASE = 0xAC00, HANGUL_END = 0xD7A3;
const CHOSEONG = ["ㄱ","ㄲ","ㄴ","ㄷ","ㄸ","ㄹ","ㅁ","ㅂ","ㅃ","ㅅ","ㅆ","ㅇ","ㅈ","ㅉ","ㅊ","ㅋ","ㅌ","ㅍ","ㅎ"];
const JUNGSEONG = ["ㅏ","ㅐ","ㅑ","ㅒ","ㅓ","ㅔ","ㅕ","ㅖ","ㅗ","ㅘ","ㅙ","ㅚ","ㅛ","ㅜ","ㅝ","ㅞ","ㅟ","ㅠ","ㅡ","ㅢ","ㅣ"];
const JONGSEONG = ["","ㄱ","ㄲ","ㄳ","ㄴ","ㄵ","ㄶ","ㄷ","ㄹ","ㄺ","ㄻ","ㄼ","ㄽ","ㄾ","ㄿ","ㅀ","ㅁ","ㅂ","ㅄ","ㅅ","ㅆ","ㅇ","ㅈ","ㅊ","ㅋ","ㅌ","ㅍ","ㅎ"];

const QUBIT_CONSONANTS = ["ㄱ","ㄴ","ㄷ","ㄹ","ㅁ","ㅂ","ㅅ","ㅈ","ㅊ","ㅋ","ㅌ","ㅍ","ㅎ","ㄲ","ㅆ"];
const CONSONANT_TO_QUBIT = Object.fromEntries(QUBIT_CONSONANTS.map((c, i) => [c, i]));
const VOWEL_TO_GATE = {
  "ㅣ":"I","ㅢ":"RESET","ㅡ":"X","ㅓ":"Z","ㅕ":"Y","ㅏ":"H","ㅑ":"HZ",
  "ㅗ":"S","ㅛ":"SDG","ㅜ":"T","ㅠ":"TDG","ㅐ":"RX","ㅔ":"RY","ㅚ":"RZ"
};
const PARAM_GATES = new Set(["RX", "RY", "RZ"]);

function isHangul(ch) {
  if (!ch || ch.length !== 1) return false;
  const code = ch.charCodeAt(0);
  return code >= HANGUL_BASE && code <= HANGUL_END;
}

function decomposeSyllable(ch) {
  if (!isHangul(ch)) throw new Error(`완성형 한글 음절이 아닙니다: '${ch}'`);
  const code = ch.charCodeAt(0) - HANGUL_BASE;
  return [CHOSEONG[Math.floor(code / 588)], JUNGSEONG[Math.floor((code % 588) / 28)], JONGSEONG[code % 28]];
}

function evalAngle(expr) {
  const cleaned = expr.trim().replaceAll("π", "pi");
  if (!/^[0-9eEpiTAU.+\-*/()\s]+$/i.test(cleaned)) {
    throw new Error(`허용되지 않는 회전 각도 수식입니다: '${expr}'`);
  }
  const jsExpr = cleaned.replace(/\bpi\b/g, "Math.PI").replace(/\btau\b/g, "(2*Math.PI)").replace(/\be\b/g, "Math.E");
  let val;
  try { val = Function(`"use strict"; return (${jsExpr});`)(); } catch {
    throw new Error(`회전 각도 계산 오류: '${expr}'`);
  }
  if (typeof val !== "number" || !Number.isFinite(val)) throw new Error(`유효한 실수 각도가 아닙니다: '${expr}'`);
  return val;
}

function splitTopLevel(text, sep) {
  const parts = [];
  let buf = "", depth = 0;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (ch === "(") depth++;
    else if (ch === ")") depth = Math.max(0, depth - 1);
    if (depth === 0 && text.slice(i, i + sep.length) === sep) {
      if (buf.trim()) parts.push(buf.trim());
      buf = "";
      i += sep.length - 1;
      continue;
    }
    buf += ch;
  }
  if (buf.trim()) parts.push(buf.trim());
  return parts;
}

function resolveQubit(tok, env) {
  const t = tok.trim();
  if (env && t in env) return env[t];
  if (t in CONSONANT_TO_QUBIT) return CONSONANT_TO_QUBIT[t];
  const qm = /^q(\d+)$/.exec(t);
  if (qm) return parseInt(qm[1], 10);
  throw new Error(`알 수 없는 큐비트 식별자입니다: '${t}'`);
}

function parseSyllable(token, env, controls = []) {
  const m = /^([가-힣])(?:\(([^)]+)\))?$/.exec(token);
  if (!m) throw new Error(`해석할 수 없는 한슬 연산입니다: '${token}'`);
  const [, syl, angleExpr] = m;
  const [cho, jung, jong] = decomposeSyllable(syl);
  if (!(cho in CONSONANT_TO_QUBIT)) throw new Error(`초성 '${cho}'(음절 '${syl}')은 큐비트 슬롯으로 쓸 수 없습니다.`);
  if (!(jung in VOWEL_TO_GATE)) throw new Error(`중성 '${jung}'(음절 '${syl}')은 정의되지 않은 게이트 모음입니다.`);
  const qubit = resolveQubit(cho, env);
  const gate = VOWEL_TO_GATE[jung];
  let angle = null;
  if (PARAM_GATES.has(gate)) {
    if (!angleExpr) throw new Error(`회전 게이트 '${syl}'(${gate})에는 각도 파라미터가 필요합니다. 예: ${syl}(pi/2)`);
    angle = evalAngle(angleExpr);
  } else if (angleExpr) {
    throw new Error(`고정 게이트 '${syl}'(${gate})에는 각도 파라미터를 붙일 수 없습니다.`);
  }

  const ops = [];
  if (controls.length > 0) {
    if (controls.includes(qubit)) throw new Error(`제어 큐비트와 대상 큐비트가 중복됩니다: '${token}'`);
    if (jong !== "") throw new Error(`다중 제어 구문('${token}') 대상 음절에는 종성을 붙일 수 없습니다.`);
    if (gate === "I" || gate === "RESET") throw new Error(`다중 제어 구문에서는 '${gate}' 연산을 적용할 수 없습니다.`);
    if (gate === "HZ") {
      ops.push({ kind: "ctrl", gate: "H", controls, target: qubit, angle: null, source: token });
      ops.push({ kind: "ctrl", gate: "Z", controls, target: qubit, angle: null, source: token });
    } else {
      ops.push({ kind: "ctrl", gate, controls, target: qubit, angle, source: token });
    }
    return ops;
  }

  if (gate === "RESET") ops.push({ kind: "reset", qubit, source: syl });
  else if (gate === "HZ") {
    ops.push({ kind: "single", gate: "H", target: qubit, angle: null, source: syl });
    ops.push({ kind: "single", gate: "Z", target: qubit, angle: null, source: syl });
  } else if (gate !== "I") {
    ops.push({ kind: "single", gate, target: qubit, angle, source: token });
  }

  if (jong === "") return ops;
  if (jong === "ㅇ") {
    ops.push({ kind: "measure", qubit, cbit: qubit, source: syl });
    return ops;
  }
  if (!(jong in CONSONANT_TO_QUBIT)) throw new Error(`종성 '${jong}'(음절 '${syl}')은 유효한 타깃 또는 'ㅇ'이 아닙니다.`);
  const target = resolveQubit(jong, env);
  if (target === qubit) throw new Error(`자기 자신과의 CNOT 얽힘은 물리적으로 불가능합니다: '${syl}'`);
  ops.push({ kind: "ctrl", gate: "X", controls: [qubit], target, angle: null, source: syl });
  return ops;
}

function parseConditionCbit(ch, env) {
  if (ch in CONSONANT_TO_QUBIT) return resolveQubit(ch, env);
  if (isHangul(ch)) {
    const [cho, jung, jong] = decomposeSyllable(ch);
    if (jong !== "ㅇ" || jung !== "ㅣ") throw new Error(`조건식 대상 '${ch}'은 순수 관측 표기(깅, 닝 등) 또는 자음이어야 합니다.`);
    return resolveQubit(cho, env);
  }
  throw new Error(`올바르지 않은 조건식 큐비트입니다: '${ch}'`);
}

function parseAtom(atom, modules, env, stack, tokens) {
  atom = atom.trim();
  if (!atom) return [];
  const cm = /^@([가-힣a-zA-Z_][\w가-힣]*)\s*\(([^)]+)\)$/.exec(atom);
  if (cm) {
    const [, name, argStr] = cm;
    const args = argStr.split(",").map(s => s.trim()).filter(Boolean);
    if (!(name in modules)) throw new Error(`정의되지 않은 모듈 호출입니다: '@${name}'`);
    if (stack.includes(name)) throw new Error(`모듈 재귀 호출은 지원되지 않습니다: '${name}'`);
    const mdef = modules[name];
    if (args.length !== mdef.params.length) throw new Error(`모듈 '${name}'의 인자 개수가 일치하지 않습니다.`);
    const subEnv = {};
    mdef.params.forEach((p, idx) => { subEnv[p] = resolveQubit(args[idx], env); });
    return parseLines(mdef.bodyLines, modules, subEnv, [...stack, name], tokens);
  }
  const im = /^(!?)([가-힣ㄱ-ㅎ])이면\s+(.+)$/.exec(atom);
  if (im) {
    const [, neg, condCh, bodyExpr] = im;
    const cbit = parseConditionCbit(condCh, env);
    const expected = neg === "!" ? 0 : 1;
    const body = [];
    for (const s of splitTopLevel(bodyExpr, "->"))
      for (const p of splitTopLevel(s, ",")) body.push(...parseAtom(p, modules, env, stack, tokens));
    return [{ kind: "if", cbit, expected, body, source: atom }];
  }
  const ctrlm = /^([ㄱ-ㅎ]+):(.+)$/.exec(atom);
  if (ctrlm) {
    const controls = [...ctrlm[1]].map(c => resolveQubit(c, env));
    if (new Set(controls).size !== controls.length) throw new Error(`제어 큐비트가 중복되었습니다: '${atom}'`);
    const targetExpr = ctrlm[2].trim();
    const ops = parseSyllable(targetExpr, env, controls);
    tokens.push({ raw: atom, kind: "ctrl", controls, ops });
    return ops;
  }
  const ops = parseSyllable(atom, env);
  const syl = atom[0];
  const [cho, jung, jong] = decomposeSyllable(syl);
  tokens.push({ raw: atom, kind: "syllable", syl, cho, jung, jong, qubit: resolveQubit(cho, env), ops });
  return ops;
}

function parseLines(lines, modules, env, stack, tokens) {
  const ops = [];
  for (const raw of lines) {
    const line = raw.split("#")[0].trim();
    if (!line) continue;
    for (const step of splitTopLevel(line, "->"))
      for (const atom of splitTopLevel(step, ","))
        ops.push(...parseAtom(atom, modules, env, stack, tokens));
  }
  return ops;
}

function parseHanSeul(source) {
  const modules = {}, topLines = [], lines = source.split(/\r?\n/);
  for (let i = 0; i < lines.length; ) {
    const stripped = lines[i].split("#")[0].trim();
    const hm = /^모듈\s+([가-힣a-zA-Z_][\w가-힣]*)\s*\(([^)]+)\)\s*:\s*$/.exec(stripped);
    if (hm) {
      const [, name, pStr] = hm;
      const params = pStr.split(",").map(s => s.trim()).filter(Boolean);
      for (const p of params) if (!(p in CONSONANT_TO_QUBIT)) throw new Error(`유효하지 않은 모듈 매개변수: '${p}'`);
      const bodyLines = [];
      i++;
      while (i < lines.length) {
        const nxt = lines[i];
        if (!nxt.trim() || nxt.trimStart().startsWith("#")) { i++; continue; }
        if (nxt[0] === " " || nxt[0] === "\t") { bodyLines.push(nxt.trim()); i++; } else break;
      }
      if (!bodyLines.length) throw new Error(`모듈 '${name}'의 본문이 비어 있습니다.`);
      modules[name] = { name, params, bodyLines };
      continue;
    }
    topLines.push(lines[i]);
    i++;
  }
  const tokens = [];
  const ops = parseLines(topLines, modules, null, [], tokens);
  let maxQ = -1, maxC = -1;
  const visit = (op) => {
    if (op.kind === "single") maxQ = Math.max(maxQ, op.target);
    else if (op.kind === "ctrl") maxQ = Math.max(maxQ, op.target, ...op.controls);
    else if (op.kind === "measure") { maxQ = Math.max(maxQ, op.qubit); maxC = Math.max(maxC, op.cbit); }
    else if (op.kind === "reset") maxQ = Math.max(maxQ, op.qubit);
    else if (op.kind === "if") { maxC = Math.max(maxC, op.cbit); op.body.forEach(visit); }
  };
  ops.forEach(visit);
  return { ops, tokens, numQubits: maxQ + 1, numCbits: maxC + 1 };
}

if (typeof module !== "undefined") {
  module.exports = { parseHanSeul, decomposeSyllable, QUBIT_CONSONANTS, VOWEL_TO_GATE };
}
