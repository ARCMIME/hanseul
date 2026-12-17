"""CLI runner for HanSeul v0.2 transpiler & simulator."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .parser import parse
from .simulator import simulate
from .transpiler import transpile_qasm3, transpile_qiskit


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="HanSeul (한슬) v0.2 Quantum DSL Transpiler & Simulator")
    ap.add_argument("source", help="Path to .hs file, or inline code with --inline")
    ap.add_argument("--inline", action="store_true", help="Treat source argument as inline HanSeul code")
    ap.add_argument("--qasm", action="store_true", help="Print generated OpenQASM 3.0 code")
    ap.add_argument("--qiskit", action="store_true", help="Print generated Qiskit Python code")
    ap.add_argument("--sim", action="store_true", help="Run built-in NumPy quantum simulator")
    ap.add_argument("--shots", type=int, default=1024, help="Number of simulation shots (default: 1024)")
    ap.add_argument("--seed", type=int, default=42, help="PRNG seed for reproducible simulation")
    args = ap.parse_args(argv)

    code = args.source if args.inline else Path(args.source).read_text(encoding="utf-8")
    program = parse(code)

    show_all = not (args.qasm or args.qiskit or args.sim)

    print(f"[HanSeul v0.2] Qubits: {program.num_qubits}, Classical bits: {program.num_cbits}, Ops: {len(program.ops)}")
    if args.qasm or show_all:
        print("\n=== OpenQASM 3.0 ===")
        print(transpile_qasm3(program).rstrip())
    if args.qiskit or show_all:
        print("\n=== Qiskit Python ===")
        print(transpile_qiskit(program).rstrip())
    if args.sim or show_all:
        print(f"\n=== Simulation ({args.shots} shots) ===")
        res = simulate(program, shots=args.shots, seed=args.seed)
        for bits, prob in sorted(res.probabilities().items()):
            cnt = res.counts[bits]
            bar = "#" * int(round(prob * 30))
            print(f"  |{bits}> : {cnt:5d} ({prob * 100:6.2f}%)  {bar}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
