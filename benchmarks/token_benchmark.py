"""Reproducible LLM Token & Compression Benchmark: HanSeul vs OpenQASM 3.0 vs Qiskit.

Measures exact character counts, line counts, and real OpenAI `tiktoken`
(`o200k_base` GPT-4o & `cl100k_base` GPT-4) token counts across canonical circuits.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import tiktoken

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from hanseul import parse, transpile_qasm3, transpile_qiskit
from hanseul_v3 import parse_v3, transpile_qasm3_virtual

CASES: list[tuple[str, str, str]] = [
    ("Bell State (2Q)", "v0.2", (ROOT / "examples" / "bell.hs").read_text(encoding="utf-8")),
    ("GHZ State (3Q)", "v0.2", (ROOT / "examples" / "ghz.hs").read_text(encoding="utf-8")),
    ("Quantum Teleportation (3Q)", "v0.2", (ROOT / "examples" / "teleport.hs").read_text(encoding="utf-8")),
    ("Grover 2Q Search |11>", "v0.2", (ROOT / "examples" / "grover_2q.hs").read_text(encoding="utf-8")),
    ("3Q Bit-Flip QEC", "v0.2", (ROOT / "examples" / "error_correction_3q.hs").read_text(encoding="utf-8")),
    ("Surface Code X-Stabilizer (5Q)", "v0.2", "막 -> 민 -> 믿 -> 밀 -> 망 -> 믜"),
    ("1,000,000Q Bell Pairs (v0.3)", "v0.3", (ROOT / "examples_v3" / "bell_1m.hs").read_text(encoding="utf-8")),
]


def _strip_comments(code: str) -> str:
    """Remove comments/blank lines for fair apples-to-apples syntax comparison."""
    out = []
    for line in code.splitlines():
        s = line.split("#", 1)[0].split("//", 1)[0].strip()
        if s:
            out.append(s)
    return "\n".join(out)


def run_benchmark() -> list[dict]:
    enc_o200k = tiktoken.get_encoding("o200k_base")
    enc_cl100k = tiktoken.get_encoding("cl100k_base")
    rows: list[dict] = []

    for name, ver, hs_raw in CASES:
        hs_clean = _strip_comments(hs_raw)
        if ver == "v0.2":
            prog = parse(hs_raw)
            qasm_clean = _strip_comments(transpile_qasm3(prog))
            qiskit_clean = _strip_comments(transpile_qiskit(prog))
        else:
            prog3 = parse_v3(hs_raw)
            qasm_clean = _strip_comments(transpile_qasm3_virtual(prog3))
            qiskit_clean = (
                "from qiskit import QuantumCircuit\n"
                "qc = QuantumCircuit(1000000, 1000000)\n"
                "for i in range(500000):\n"
                "    qc.h(2*i)\n"
                "    qc.cx(2*i, 2*i+1)\n"
                "    qc.measure(2*i, 2*i)\n"
                "    qc.measure(2*i+1, 2*i+1)"
            )

        hs_o200 = len(enc_o200k.encode(hs_clean))
        qasm_o200 = len(enc_o200k.encode(qasm_clean))
        qk_o200 = len(enc_o200k.encode(qiskit_clean))

        hs_cl100 = len(enc_cl100k.encode(hs_clean))
        qasm_cl100 = len(enc_cl100k.encode(qasm_clean))
        qk_cl100 = len(enc_cl100k.encode(qiskit_clean))

        rows.append(
            {
                "name": name,
                "version": ver,
                "chars": {"hanseul": len(hs_clean), "qasm3": len(qasm_clean), "qiskit": len(qiskit_clean)},
                "o200k": {"hanseul": hs_o200, "qasm3": qasm_o200, "qiskit": qk_o200},
                "cl100k": {"hanseul": hs_cl100, "qasm3": qasm_cl100, "qiskit": qk_cl100},
                "save_vs_qasm_o200k_pct": round((1.0 - hs_o200 / qasm_o200) * 100.0, 1),
                "save_vs_qiskit_o200k_pct": round((1.0 - hs_o200 / qk_o200) * 100.0, 1),
            }
        )
    return rows


if __name__ == "__main__":
    results = run_benchmark()
    print(json.dumps(results, ensure_ascii=False, indent=2))
