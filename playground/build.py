"""Bundle modular playground/src/* files into a self-contained single HTML file."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
OUT = ROOT / "hanseul_playground.html"

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>한슬 (HanSeul) v0.2 — 인터랙티브 양자 플레이그라운드</title>
<style>
{styles}
</style>
</head>
<body>
<div class="shell">
  <header class="topbar">
    <div class="brand">
      <div class="brand-logo">한</div>
      <div>
        <h1>한슬 (HanSeul) v0.2 양자 플레이그라운드</h1>
        <div class="brand-sub">한글 초·중·종성 3차원 양자 회로 DSL · 실시간 시뮬레이터 &amp; QASM/Qiskit 변환기</div>
      </div>
    </div>
    <div id="stats-badge" class="stats-badge">큐비트 0 · 연산 0</div>
  </header>

  <nav id="preset-bar" class="preset-bar" aria-label="예제 프리셋"></nav>

  <section class="card">
    <div class="card-head">
      <h2 class="card-title">✍️ 한슬 코드 에디터 <span class="muted">(입력 즉시 실시간 변환·시뮬레이션)</span></h2>
      <div class="controls-row">
        <select id="shots-select" title="측정 횟수 (Shots)">
          <option value="256">256 shots</option>
          <option value="1024">1,024 shots</option>
          <option value="2048" selected>2,048 shots</option>
          <option value="4096">4,096 shots</option>
        </select>
        <button id="btn-resample" class="action-btn">🎲 다시 측정</button>
      </div>
    </div>
    <textarea id="code-input" spellcheck="false" placeholder="예: 간 -> 깅, 닝"></textarea>
    <div id="error-box" class="error-box" hidden></div>
    <div id="jamo-strip" class="jamo-strip" title="각 한글 음절의 초성(큐비트) · 중성(게이트) · 종성(얽힘/관측) 실시간 분해"></div>
    <div id="palette-bar" class="palette-bar" title="클릭하여 커서 위치에 삽입"></div>
  </section>

  <section class="card">
    <div class="card-head">
      <h2 class="card-title">⚡ 실시간 양자 회로도 (Quantum Circuit)</h2>
      <span class="muted">하단에 원본 한슬 음절이 매핑됩니다</span>
    </div>
    <div id="circuit-mount" class="circuit-wrap"></div>
  </section>

  <div class="grid-2">
    <section class="card">
      <div class="card-head">
        <h2 class="card-title">🌐 3D 블로흐 구 (Bloch Spheres)</h2>
        <span class="muted">마우스 드래그로 3D 회전 · 최종 관측 직전 상태</span>
      </div>
      <div id="bloch-mount" class="bloch-grid"></div>
    </section>

    <section class="card">
      <div class="card-head">
        <div class="tabs-bar">
          <button class="tab-btn active" data-tab="hist">📊 측정 확률</button>
          <button class="tab-btn" data-tab="qasm">OpenQASM 3.0</button>
          <button class="tab-btn" data-tab="qiskit">Qiskit Python</button>
          <button class="tab-btn" data-tab="guide">📖 문법 가이드</button>
        </div>
        <button id="btn-copy" class="action-btn">코드 복사</button>
      </div>
      <div id="tab-hist" class="tab-pane"></div>
      <div id="tab-qasm" class="tab-pane" hidden><pre id="code-qasm" class="code-out"></pre></div>
      <div id="tab-qiskit" class="tab-pane" hidden><pre id="code-qiskit" class="code-out"></pre></div>
      <div id="tab-guide" class="tab-pane" hidden></div>
    </section>
  </div>
</div>
<script>
{scripts}
</script>
</body>
</html>
"""


def build() -> Path:
    styles = (SRC / "styles.css").read_text(encoding="utf-8")
    js_order = ["engine.js", "transpiler.js", "simulator.js", "circuit.js", "bloch.js", "app.js"]
    scripts = "\n\n".join((SRC / name).read_text(encoding="utf-8") for name in js_order)
    html = HTML_TEMPLATE.format(styles=styles, scripts=scripts)
    OUT.write_text(html, encoding="utf-8")
    docs_out = ROOT.parent / "docs" / "index.html"
    docs_out.parent.mkdir(parents=True, exist_ok=True)
    docs_out.write_text(html, encoding="utf-8")
    return OUT


if __name__ == "__main__":
    out = build()
    print(f"Built {out} ({out.stat().st_size:,} bytes)")
