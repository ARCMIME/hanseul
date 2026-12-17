# HanSeul (한슬) — 3D Hangul-Syllable Quantum Programming Language

[![Live Playground](https://img.shields.io/badge/%E2%96%B6%20Live%203D%20Playground-arcmime.github.io%2Fhanseul-00C853?style=for-the-badge)](https://arcmime.github.io/hanseul/)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB.svg)](https://www.python.org/)
[![Google Stim](https://img.shields.io/badge/Backend-Google%20Stim%201.16-34A853.svg)](https://github.com/quantumlib/Stim)
[![IBM Qiskit Cross-Verified](https://img.shields.io/badge/Cross--Verified-IBM%20Qiskit%202.6.3-6929C4.svg)](tests/test_qiskit_cross_verify.py)
[![Language](https://img.shields.io/badge/Docs-%F0%9F%87%B0%F0%9F%87%B7%20%ED%95%9C%EA%B5%AD%EC%96%B4%20README-FF6B6B.svg)](README.ko.md)

> **What if a single Hangul syllable (`Initial × Medial × Final`) acted as a 3-axis quantum gate packet `[Qubit × Single-Qubit Gate × Entanglement/Measurement]`?**

<p align="center">
  <a href="https://arcmime.github.io/hanseul/">
    <img src="docs/preview.png" alt="HanSeul 3D Quantum Playground Preview" width="920" />
  </a>
  <br/>
  <em>👆 Click the image above to launch the zero-install <strong>Live 3D Bloch Sphere Playground</strong> at <a href="https://arcmime.github.io/hanseul/">https://arcmime.github.io/hanseul/</a></em>
</p>

**HanSeul (한슬 — Hangul + Wisdom)** is an experimental, ultra-compact quantum circuit Domain-Specific Language (DSL), transpiler, statevector simulator, interactive 3D Bloch sphere playground, and **Google Stim** 1,000,000-qubit QEC backend.

* **Live Web Playground:** 👉 **[https://arcmime.github.io/hanseul/](https://arcmime.github.io/hanseul/)** *(or open [`playground/hanseul_playground.html`](playground/hanseul_playground.html) offline)*
* **Bell State in 3 syllables:** `간 -> 깅, 닝`
* **5-Qubit Surface Code X-Stabilizer in 6 syllables:** `막 -> 민 -> 믿 -> 밀 -> 망 -> 믜`

---

## Credits, Origin & Literary Inspiration

### Author & AI Collaboration Disclosure
* **Original Concept & Project Creator:** **ARCMIME**
* **Implementation & Engineering Collaboration:** Honestly and transparently co-engineered with **Google Gemini 4 Neon Ultra Max** (architecture formalization, v0.2/v0.3 parsers, OpenQASM 3.0 / Qiskit / Google Stim backends, 3D Bloch sphere web playground, automated test suites, and token benchmarks).

> **Author's Note (ARCMIME):**
> *"I created this with the sincere hope that a new chapter in the origins of quantum computing programming languages might begin with the language of Korea. I humbly hope this contributes even a tiny speck of help. Thank you, King Sejong the Great."*

### Literary Inspiration — Korean Modernist Poet Yi Sang (이상, 1910–1937)
HanSeul draws conceptual inspiration not only from King Sejong's featural Hangul script and Cheon-Ji-In philosophy, but also from Korea's pioneering avant-garde poet and architect **Yi Sang (김해경, 1910–1937)** — a writer who wove relativity, matrix geometry, multidimensional space, and quantum-like superposition into Korean literature nearly a century ago.

#### Brief Timeline of Yi Sang (1910–1937)
* **1910.09.23** — Born in Seoul (birth name Kim Hae-gyeong).
* **1929** — Graduated at the top of his class in Architecture from Gyeongseong Higher Technical School (predecessor to Seoul National University's College of Engineering) and worked as an architectural engineer.
* **1931** — Published the series *Three-Dimensional Angle Blueprint: Notes on Lines* (`삼차각설계도: 선에 관한 각서`) in *Joseon and Architecture*, incorporating contemporary physics — light speed, expanding universe cosmology, and atomic rearrangement — into poetic form.
* **1932** — Published *Infinite Hexahedral Architecture* (`건축무한육면각체`), exploring recursive 4-dimensional spatial superposition (first use of the pen name "Yi Sang").
* **1934** — Serialized his landmark modernist poem *Crow's Eye View* (`오감도`) in *Joseon JoongAng Ilbo*, playing with mirrored numbers, observers, and superposed states.
* **1936–1937** — Published the short story *Wings* (`날개`, 1936); passed away in Tokyo on April 17, 1937 at age 26.

#### Selected Quantum & Multidimensional Excerpts
* **On transcending classical limits** (*Notes on Lines 1*, 1931):
  > *"If light is certain to flee at 300,000 kilometers per second, there is surely no law forbidding human invention from fleeing at 600,000 kilometers per second."*
* **On cosmic expansion & atomic identity** (*Notes on Lines 5*, 1931):
  > *"O you who fear the expanding universe, live in the past; flee faster than light into the future."*
  > *"An atom is an atom is an atom is an atom."*
* **On recursive 4D spatial superposition** (*Infinite Hexahedral Architecture*, 1932):
  > *"A square inside a square inside a square inside a square."*
* **On simultaneous superposition before observation** (*Crow's Eye View, Poem No. 1*, 1934):
  > *"Thirteen children rush down a road... The thirteen children are gathered only as frightening children and frightened children."*
  *(Simultaneously holding opposing states prior to collapse — echoed in HanSeul's syllable superposition and qubit lattice.)*

---

## Core Architecture: 3D Hangul Syllable Mapping

Every Korean Hangul syllable block is mathematically a Cartesian product of three orthogonal components (`0xAC00 + (Cho × 21 + Jung) × 28 + Jong`). HanSeul maps these three axes directly onto quantum circuit execution in strict order **`[Medial (Single Gate) → Final (Entanglement or Measurement)]`**:

| Hangul Axis | Quantum Role | Specification |
| :--- | :--- | :--- |
| **Initial (초성)** | **Subject Qubit ID** | 15 symmetric local slots: `ㄱ(q0), ㄴ(q1), ㄷ(q2), ㄹ(q3), ㅁ(q4), ㅂ(q5), ㅅ(q6), ㅈ(q7), ㅊ(q8), ㅋ(q9), ㅌ(q10), ㅍ(q11), ㅎ(q12), ㄲ(q13), ㅆ(q14)` *(excluding `ㅇ` reserved for measurement, and `ㄸ/ㅃ/ㅉ` unavailable as Unicode finals)* |
| **Medial (중성)** | **Single-Qubit Gate** | `ㅣ`=`I`, `ㅢ`=`RESET`, `ㅡ`=`X`, `ㅓ`=`Z`, `ㅕ`=`Y`, `ㅏ`=`H`, `ㅑ`=`H→Z`, `ㅗ/ㅛ`=`S/S†`, `ㅜ/ㅠ`=`T/T†`, `ㅐ/ㅔ/ㅚ(θ)`=`RX/RY/RZ(θ)` |
| **Final (종성)** | **2Q Entanglement / Measurement** | Empty = single gate only; `ㅇ` = `MEASURE`; any other slot consonant = `CNOT(Initial → Final)` |

### Quick Syntax Examples

```text
# 1. Bell State (3 syllables -> H(q0), CNOT(q0->q1), Measure q0 & q1)
간 -> 깅, 닝

# 2. 3-Qubit Bit-Flip Quantum Error Correction (100% Bloch vector recovery)
게(0.8) -> 괴(1.1) -> 긴 -> 긷 -> 그 -> 긴 -> 긷 -> ㄴㄷ:그 -> 깅, 닝, 딩

# 3. 5-Qubit Surface Code X-Stabilizer Kernel (v0.2 & v0.3)
막 -> 민 -> 믿 -> 밀 -> 망 -> 믜
```

```text
# 4. HanSeul v0.3: 1,000,000 Qubits (500,000 Bell Pairs) + 0.1% Physical Noise
모듈 벨쌍(ㄱ, ㄴ):
    간
    노이즈X(0.001) ㄱ
    노이즈X(0.001) ㄴ
    깅, 닝

레지스터 q[1000000]
반복 i = 0..499999:
    @벨쌍(q[2*i], q[2*i+1])
```

---

## Reproducible Benchmarks

### 1. Real LLM Token Compression (`tiktoken` `o200k_base` GPT-4o & `cl100k_base` GPT-4)
Measured directly via `python benchmarks/token_benchmark.py` (comments stripped for fair comparison):

| Quantum Circuit | Chars (HS / QASM3 / Qiskit) | `o200k` Tokens (HS / QASM3 / Qiskit) | `cl100k` Tokens (HS / QASM3 / Qiskit) | Savings vs QASM3 (`o200k`) | Savings vs Qiskit (`o200k`) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Bell State (2Q)** | **9** / 124 / 265 | **7** / 62 / 101 | **8** / 62 / 103 | **-88.7%** | **-93.1%** |
| **GHZ State (3Q)** | **17** / 160 / 294 | **13** / 81 / 117 | **14** / 81 / 119 | **-84.0%** | **-88.9%** |
| **Surface Code X-Stabilizer (5Q)** | **26** / 168 / 304 | **13** / 89 / 127 | **20** / 89 / 129 | **-85.4%** | **-89.8%** |
| **Quantum Teleportation (3Q)** | **47** / 252 / 420 | **34** / 140 / 182 | **45** / 140 / 184 | **-75.7%** | **-81.3%** |
| **Grover 2Q Search** | **58** / 211 / 349 | **35** / 116 / 154 | **46** / 116 / 156 | **-69.8%** | **-77.3%** |
| **3Q Bit-Flip QEC** | **48** / 240 / 362 | **41** / 133 / 167 | **47** / 133 / 169 | **-69.2%** | **-75.4%** |
| **v0.3 1M Qubits Macro (with noise)** | **103** / 184 / 185 | **83** / 91 / 76 | **99** / 91 / 78 | **-8.8%** | **+9.2%** *(see note)* |

> **Honest Engineering Finding:** Across all 6 core quantum circuit kernels, HanSeul achieves **69%–89% real token reduction vs. OpenQASM 3.0** and **75%–93% vs. Qiskit** even on English-centric BPE tokenizers. However, on macro scaffolding (`레지스터`, `반복`, `노이즈X` in v0.3), English-biased BPE splits multi-syllable Korean keywords into extra byte tokens — demonstrating that HanSeul shines brightest as a **compact micro-kernel IR** or with a **syllable-aware custom tokenizer**.

### 2. Google Stim Execution & Scaling Benchmarks (v0.3)
Measured on a local desktop CPU (`Python 3.13.2`, `stim 1.16.0`, `numpy 2.2.1`):

| Benchmark | Physical Qubits | Total Ops | Mode | Compile Time | Sampling Time | Verification Result |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| `examples_v3/bell_1m.hs` | **1,000,000** | **3,000,000** | `flip` (`FlipSimulator`) | **0.3789 s** | **0.0297 s** (8 shots = 8M meas) | Bell mismatch rate ≈ 0.20% (exact match to 2 × 0.1% `X_ERROR`) |
| `examples_v3/bell_10k_tableau.hs` | **10,000** | 20,000 | `tableau` | < 0.10 s | < 0.35 s (32 shots) | **0 mismatches** across 5,000 Bell pairs |
| `examples_v3/surface_code_grid.hs` | **181** (5 rounds) | 3,840 | `tableau` | **0.0064 s** | **0.0014 s** (256 shots) | Noiseless syndromes = **0.00%**; 0.5% `Z_ERROR` detection = **5.50%** |

### 3. External Engine Cross-Verification (IBM Qiskit 2.6.3 + Qiskit Aer + `openqasm3`)
Verified via `tests/test_qiskit_cross_verify.py`:
* **Strict OpenQASM 3.0 & Qiskit Execution:** All 7 canonical v0.2 circuits (Bell, GHZ, Teleportation with dynamic `if_else`, Grover, 3Q QEC, 20Q Modular, 5Q Surface Code) parse cleanly via official `openqasm3.parser` & `qiskit.qasm3.loads`, and every generated Qiskit Python script executes cleanly under Qiskit 2.6.3.
* **Exact Unitary Fidelity (`1e-12`):** Complex statevector inner-product fidelity $|\langle \psi_{\text{HanSeul}} | \psi_{\text{Qiskit}} \rangle|^2 = 1.000000000000$ across all pure unitary test circuits.
* **Dynamic Circuit Cross-Check (`AerSimulator`):** Measurement distributions across all circuits — including mid-circuit conditional Teleportation — match IBM's `AerSimulator` within statistical sampling variance.
* **v0.3 Virtual QASM3 AST:** All v0.3 loop-preserved OpenQASM 3.0 outputs (`bell_1m.hs`, `surface_code_grid.hs`, `bell_10k_tableau.hs`) validate against the official `openqasm3` reference parser.

---

## Honest Scope & Limitations

HanSeul is **not** intended to replace industrial SDKs like IBM Qiskit, Google Cirq, or Stim in production workflows. Instead, it is an open-source research and educational experiment with clear strengths and known trade-offs:

* **Where HanSeul excels:** Ultra-compact quantum circuit shorthand (5–10× shorter kernels), interactive quantum education & Bloch sphere visualization, and research into compressed intermediate representations (IR) for AI-assisted quantum circuit synthesis.
* **Known limitations:** Higher initial cognitive learning curve for manual debugging on large arbitrary circuits; current general-purpose LLMs have zero pre-training exposure to HanSeul (requiring few-shot prompting or fine-tuning); hardware-specific gate optimization still relies on downstream OpenQASM 3.0 / Qiskit / Stim toolchains.

---

## Project Structure (v0.2 Preserved + v0.3 Scalable Layer)

```text
hanseul/
├── hanseul/                    # v0.2 Core: parser, OpenQASM 3.0 & Qiskit transpiler, NumPy statevector simulator
├── hanseul_v3/                 # v0.3 Scalable Layer: 1D/2D grids, loops, noise, O(1) virtual QASM3, Google Stim engine
├── playground/                 # Interactive zero-dependency web playground (SVG circuits + 3D Bloch spheres)
│   ├── src/                    # Modular JS/CSS sources
│   ├── build.py                # Bundles single HTML & syncs docs/index.html
│   └── hanseul_playground.html # Standalone offline playground
├── docs/
│   └── index.html              # GitHub Pages deployment entry point (auto-synced from playground/build.py)
├── examples/                   # v0.2 example circuits (Bell, GHZ, Teleport, Grover, 3Q QEC, 20Q Modular)
├── examples_v3/                # v0.3 large-scale circuits (1M-qubit Bell, 10K Tableau, 181Q 2D Surface Code)
├── benchmarks/
│   └── token_benchmark.py      # Reproducible tiktoken LLM token compression benchmark
├── tests/
│   ├── test_hanseul.py         # v0.2 unit & fidelity tests (10 tests)
│   └── test_hanseul_v3.py      # v0.3 virtual QASM3 & Google Stim scaling tests (6 tests)
├── HanSeul_Whitepaper_v0.2.md  # v0.2 Formal Specification Whitepaper (Korean)
└── HanSeul_Whitepaper_v0.3.md  # v0.3 Two-Tier & Google Stim Whitepaper (Korean)
```

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run all 16 automated tests (v0.2 + v0.3 including 1M-qubit Stim benchmark)
python -m unittest discover -s tests -v

# 3. Run v0.2 CLI (Statevector simulation + OpenQASM 3.0 + Qiskit output)
python -m hanseul.cli examples/teleport.hs --qasm --qiskit --shots 1024

# 4. Run v0.3 CLI on 1,000,000 qubits & 2D Surface Code via Google Stim
python -m hanseul_v3.cli examples_v3/bell_1m.hs --qasm --stim --shots 8
python -m hanseul_v3.cli examples_v3/surface_code_grid.hs --stim --shots 256

# 5. Reproduce LLM token benchmark
python benchmarks/token_benchmark.py

# 6. Rebuild offline playground & GitHub Pages (docs/index.html)
python playground/build.py
```

### Deploying the Live Playground on GitHub Pages
1. Push this repository to GitHub.
2. Go to **Settings → Pages → Build and deployment**.
3. Select **Source: Deploy from a branch**, Branch: **`main`**, Folder: **`/docs`**, then click **Save**.
4. Your interactive 3D Bloch sphere HanSeul Playground will go live at `https://<username>.github.io/<repo>/`.

---

## License

MIT License © 2026 **ARCMIME**. See [`LICENSE`](LICENSE) for details.
