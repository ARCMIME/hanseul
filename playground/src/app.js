// HanSeul v0.2 Playground Controller
const PRESETS = [
  { id: "qec3", label: "🛡️ 3큐비트 오류 정정", code: "# 1. 보호할 원본 양자 상태 |ψ⟩ 준비 (ㄱ = q0)\n게(0.8) -> 괴(1.1)\n# 2. 오류 정정 인코딩 (3큐비트 분산 보호)\n긴 -> 긷\n# 3. 💥 하드웨어 오류 주입! (그=q0오류, 느=q1오류, 드=q2오류, 지우면=정상)\n그\n# 4. 자동 오류 복구 (디코딩 + 토폴리 다수결 치유)\n긴 -> 긷 -> ㄴㄷ:그\n# 5. 관측 (ㄱ 블로흐 구 = 원본 |ψ⟩ 100% 복원! ㄴ·ㄷ = 오류 위치 진단)\n깅, 닝, 딩" },
  { id: "surface5", label: "🧩 표면코드 안정자(5Q)", code: "# 100만 큐비트 오류 정정(Surface Code)의 5큐비트 핵심 X-안정자 커널\n# 데이터 4개(ㄱ,ㄴ,ㄷ,ㄹ)를 보조 큐비트(ㅁ)로 감시\n막 -> 민 -> 믿 -> 밀 -> 망" },
  { id: "bell", label: "벨 상태 (3음절)", code: "# q0(ㄱ) 중첩 후 q1(ㄴ)과 CNOT 얽힘 -> 동시 관측\n간 -> 깅, 닝" },
  { id: "teleport", label: "양자 순간이동", code: "# 0. q0(ㄱ)에 임의의 미지 상태 |ψ⟩ 준비\n게(0.73) -> 괴(1.19)\n# 1. q1(ㄴ)-q2(ㄷ) 얽힘 쌍 생성\n낟\n# 2. 벨 측정 (CNOT 후 H + 관측)\n긴 -> 강, 닝\n# 3. 관측 결과 기반 고전 피드백 보정\n닝이면 드 -> 깅이면 더\n# 4. q2(ㄷ) 최종 관측 (블로흐 구에서 복원 확인!)\n딩" },
  { id: "grover", label: "2큐비트 그로버", code: "# 목표 상태 |11⟩을 단 1회 반복으로 100% 탐색\n가, 나 -> ㄱ:너 -> 가, 나 -> 그, 느 -> ㄱ:너 -> 그, 느 -> 가, 나 -> 깅, 닝" },
  { id: "ghz", label: "3큐비트 GHZ", code: "# |000⟩과 |111⟩이 50:50으로 최대 얽힘\n간 -> 닏 -> 깅, 닝, 딩" },
  { id: "toffoli", label: "토폴리 (CCX)", code: "# q0=1, q1=1일 때만 q2(ㄷ) 비트 반전\n그, 느 -> ㄱㄴ:드 -> 깅, 닝, 딩" },
  { id: "bloch", label: "블로흐 3D 회전", code: "# 각 큐비트의 블로흐 벡터를 드래그해 확인해 보세요!\n게(pi/3) -> 괴(pi/4), 나 -> 노, 드" },
  { id: "scale20", label: "20큐비트 모듈", code: "# 모듈 지역 스코프로 15큐비트 이상 확장\n모듈 벨쌍(ㄱ, ㄴ):\n    간\n\n@벨쌍(q0, q1) -> @벨쌍(q18, q19)" },
];

const PALETTE = [
  { text: "가", hint: "H(q0)" },
  { text: "그", hint: "X(q0)" },
  { text: "거", hint: "Z(q0)" },
  { text: "고", hint: "S(q0)" },
  { text: "구", hint: "T(q0)" },
  { text: "간", hint: "H+CNOT(0→1)" },
  { text: "긴", hint: "CNOT(0→1)" },
  { text: "깅", hint: "측정(q0)" },
  { text: "ㄱ:너", hint: "CZ(0,1)" },
  { text: "ㄱㄴ:드", hint: "CCX(0,1→2)" },
  { text: "게(pi/2)", hint: "Ry(π/2)" },
  { text: "닝이면 드", hint: "피드백 X" },
];

const CHEATSHEET_HTML = `
<div class="cheat-grid">
  <div class="cheat-box">
    <h4>1. 초성 / 종성 (15개 대칭 큐비트 슬롯)</h4>
    <p><code>ㄱ</code>=q0, <code>ㄴ</code>=q1, <code>ㄷ</code>=q2, <code>ㄹ</code>=q3, <code>ㅁ</code>=q4, <code>ㅂ</code>=q5, <code>ㅅ</code>=q6, <code>ㅈ</code>=q7, <code>ㅊ</code>=q8, <code>ㅋ</code>=q9, <code>ㅌ</code>=q10, <code>ㅍ</code>=q11, <code>ㅎ</code>=q12, <code>ㄲ</code>=q13, <code>ㅆ</code>=q14</p>
    <p class="muted">※ 종성 <code>ㅇ</code>은 관측(Measure) 전용 기호이며, 종성에 다른 자음이 오면 <code>CNOT(초성 → 종성)</code>으로 실행됩니다.</p>
  </div>
  <div class="cheat-box">
    <h4>2. 중성 (단일 큐비트 게이트)</h4>
    <div class="vowel-tags">
      <span><code>ㅣ</code> I(유지)</span><span><code>ㅢ</code> Reset</span><span><code>ㅡ</code> X</span>
      <span><code>ㅓ</code> Z</span><span><code>ㅕ</code> Y</span><span><code>ㅏ</code> H</span>
      <span><code>ㅑ</code> H→Z</span><span><code>ㅗ</code> S</span><span><code>ㅛ</code> S†</span>
      <span><code>ㅜ</code> T</span><span><code>ㅠ</code> T†</span><span><code>ㅐ(θ)</code> Rx</span>
      <span><code>ㅔ(θ)</code> Ry</span><span><code>ㅚ(θ)</code> Rz</span>
    </div>
  </div>
  <div class="cheat-box">
    <h4>3. 흐름 · 다중 제어 · 모듈 확장</h4>
    <ul>
      <li><strong>순차 / 병렬:</strong> <code>-&gt;</code> (또는 줄바꿈) / <code>,</code></li>
      <li><strong>음절 내 실행 순서:</strong> 항상 <code>[중성 단일 게이트 → 종성 얽힘/관측]</code></li>
      <li><strong>다중 제어:</strong> <code>ㄱ:너</code> (CZ), <code>ㄱㄴ:드</code> (Toffoli CCX), <code>ㄱ:뇌(pi/2)</code> (CRz)</li>
      <li><strong>고전 피드백:</strong> <code>닝이면 드</code> (c[1]==1일 때 X), <code>!닝이면 드</code> (c[1]==0일 때)</li>
      <li><strong>대규모 확장:</strong> <code>모듈 이름(ㄱ, ㄴ):</code> 정의 후 <code>@이름(q18, q19)</code> 호출</li>
    </ul>
  </div>
</div>`;

let currentSeed = 42;
let activeTab = "hist";
let lastQasm = "";
let lastQiskit = "";

function renderInspector(tokens) {
  const el = document.getElementById("jamo-strip");
  if (!tokens.length) { el.innerHTML = `<span class="muted">음절 분석 결과가 여기에 표시됩니다.</span>`; return; }
  el.innerHTML = tokens.slice(0, 24).map(t => {
    if (t.kind === "ctrl") {
      return `<span class="jamo-pill ctrl"><b>${t.raw}</b><small>제어 q${t.controls.join(",")}</small></span>`;
    }
    const g = VOWEL_TO_GATE[t.jung] || "?";
    const fDesc = t.jong === "" ? "단일" : t.jong === "ㅇ" ? "관측" : `CX→q${CONSONANT_TO_QUBIT[t.jong]}`;
    return `<span class="jamo-pill"><b>${t.raw}</b><span class="c-cho">${t.cho}:q${t.qubit}</span><span class="c-jung">${t.jung}:${g}</span><span class="c-jong">${t.jong || "·"}:${fDesc}</span></span>`;
  }).join("");
}

function renderHistogram(sim) {
  const box = document.getElementById("tab-hist");
  if (sim.skipped) {
    box.innerHTML = `<div class="info-banner">${sim.message}</div>`;
    return;
  }
  const entries = Object.entries(sim.counts).sort((a, b) => a[0].localeCompare(b[0]));
  if (!entries.length) {
    box.innerHTML = `<div class="empty-msg">측정 결과가 없습니다.</div>`;
    return;
  }
  const maxPct = Math.max(...entries.map(([, c]) => c / sim.shots), 0.01);
  box.innerHTML = `<div class="hist-list">` + entries.map(([bits, count]) => {
    const pct = (count / sim.shots) * 100;
    const w = Math.max(2, (count / sim.shots / maxPct) * 100);
    return `
      <div class="hist-row">
        <span class="hist-bits">|${bits}⟩</span>
        <div class="hist-track"><div class="hist-bar" style="width:${w.toFixed(1)}%"></div></div>
        <span class="hist-val">${pct.toFixed(2)}% <small>(${count})</small></span>
      </div>`;
  }).join("") + `</div>`;
}

function runPlayground() {
  const code = document.getElementById("code-input").value;
  const shots = parseInt(document.getElementById("shots-select").value, 10);
  const errBox = document.getElementById("error-box");
  const stats = document.getElementById("stats-badge");

  try {
    const prog = parseHanSeul(code);
    errBox.hidden = true;
    stats.textContent = `큐비트 ${prog.numQubits} · 고전비트 ${prog.numCbits} · 연산 ${prog.ops.length}`;
    renderInspector(prog.tokens);
    document.getElementById("circuit-mount").innerHTML = renderCircuitSVG(prog);

    lastQasm = transpileQASM3(prog);
    lastQiskit = transpileQiskit(prog);
    document.getElementById("code-qasm").textContent = lastQasm;
    document.getElementById("code-qiskit").textContent = lastQiskit;

    const sim = simulateHanSeul(prog, shots, currentSeed);
    renderHistogram(sim);
    renderBlochPanel(document.getElementById("bloch-mount"), sim.bloch);
  } catch (err) {
    errBox.hidden = false;
    errBox.textContent = `⚠ ${err.message}`;
  }
}

function switchTab(name) {
  activeTab = name;
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b.dataset.tab === name));
  document.querySelectorAll(".tab-pane").forEach(p => { p.hidden = p.id !== `tab-${name}`; });
}

function initApp() {
  const presetBar = document.getElementById("preset-bar");
  const editor = document.getElementById("code-input");

  PRESETS.forEach((p, idx) => {
    const btn = document.createElement("button");
    btn.className = "preset-btn" + (idx === 0 ? " active" : "");
    btn.textContent = p.label;
    btn.onclick = () => {
      document.querySelectorAll(".preset-btn").forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      editor.value = p.code;
      runPlayground();
    };
    presetBar.appendChild(btn);
  });

  const pal = document.getElementById("palette-bar");
  PALETTE.forEach(item => {
    const btn = document.createElement("button");
    btn.className = "pal-btn";
    btn.innerHTML = `<b>${item.text}</b><small>${item.hint}</small>`;
    btn.onclick = () => {
      const start = editor.selectionStart, end = editor.selectionEnd;
      const before = editor.value.slice(0, start), after = editor.value.slice(end);
      const prefix = before.trim().length > 0 && !/[\s\n\->,]$/.test(before) ? " -> " : "";
      editor.value = before + prefix + item.text + after;
      const pos = (before + prefix + item.text).length;
      editor.focus();
      editor.setSelectionRange(pos, pos);
      runPlayground();
    };
    pal.appendChild(btn);
  });

  document.getElementById("tab-guide").innerHTML = CHEATSHEET_HTML;
  document.querySelectorAll(".tab-btn").forEach(b => b.addEventListener("click", () => switchTab(b.dataset.tab)));

  let timer = null;
  editor.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(runPlayground, 90); });
  document.getElementById("shots-select").addEventListener("change", runPlayground);
  document.getElementById("btn-resample").addEventListener("click", () => { currentSeed = (currentSeed * 1664525 + 1013904223) >>> 0; runPlayground(); });
  document.getElementById("btn-copy").addEventListener("click", async () => {
    const txt = activeTab === "qiskit" ? lastQiskit : lastQasm;
    try { await navigator.clipboard.writeText(txt); } catch {}
    const btn = document.getElementById("btn-copy");
    btn.textContent = "복사 완료!";
    setTimeout(() => { btn.textContent = "코드 복사"; }, 1200);
  });

  editor.value = PRESETS[0].code;
  runPlayground();
}

window.addEventListener("DOMContentLoaded", initApp);
