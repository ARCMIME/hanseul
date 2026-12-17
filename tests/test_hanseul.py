"""Comprehensive test suite for HanSeul v0.2 parser, transpiler, and simulator."""

from __future__ import annotations

import ast
import math
import unittest
from pathlib import Path

import numpy as np

from hanseul import (
    HanSeulError,
    decompose_syllable,
    parse,
    simulate,
    transpile_qasm3,
    transpile_qiskit,
    verify_teleportation_fidelity,
)

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


class TestHanSeulV02(unittest.TestCase):
    def test_unicode_jamo_decomposition(self) -> None:
        self.assertEqual(decompose_syllable("간"), ("ㄱ", "ㅏ", "ㄴ"))
        self.assertEqual(decompose_syllable("깅"), ("ㄱ", "ㅣ", "ㅇ"))
        self.assertEqual(decompose_syllable("닏"), ("ㄴ", "ㅣ", "ㄷ"))
        self.assertEqual(decompose_syllable("더"), ("ㄷ", "ㅓ", ""))
        self.assertEqual(decompose_syllable("드"), ("ㄷ", "ㅡ", ""))

    def test_bell_state(self) -> None:
        src = (EXAMPLES_DIR / "bell.hs").read_text(encoding="utf-8")
        prog = parse(src)
        self.assertEqual(prog.num_qubits, 2)
        self.assertEqual(prog.num_cbits, 2)

        qasm = transpile_qasm3(prog)
        self.assertIn("h q[0];", qasm)
        self.assertIn("cx q[0], q[1];", qasm)
        self.assertIn("c[0] = measure q[0];", qasm)
        self.assertIn("c[1] = measure q[1];", qasm)

        # Verify generated Qiskit Python is syntactically valid
        ast.parse(transpile_qiskit(prog))

        res = simulate(prog, shots=4096, seed=100)
        probs = res.probabilities()
        self.assertEqual(set(probs.keys()), {"00", "11"})
        self.assertAlmostEqual(probs["00"], 0.5, delta=0.03)
        self.assertAlmostEqual(probs["11"], 0.5, delta=0.03)

    def test_ghz_3qubit(self) -> None:
        src = (EXAMPLES_DIR / "ghz.hs").read_text(encoding="utf-8")
        prog = parse(src)
        res = simulate(prog, shots=4096, seed=101)
        probs = res.probabilities()
        self.assertEqual(set(probs.keys()), {"000", "111"})
        self.assertAlmostEqual(probs["000"], 0.5, delta=0.03)
        self.assertAlmostEqual(probs["111"], 0.5, delta=0.03)

    def test_quantum_teleportation_exact_fidelity(self) -> None:
        """Verify 100.000000% quantum state teleportation across diverse input states."""
        input_states = [
            ("basis |0>", ""),
            ("basis |1>", "그"),
            ("plus |+>", "가"),
            ("minus |->", "갸"),
            ("phase |i+>", "가 -> 고"),
            ("arbitrary Ry+Rz", "게(0.73) -> 괴(1.19)"),
            ("arbitrary Rx+Ry+T", "개(1.23) -> 게(-0.87) -> 구"),
        ]
        teleport_core = "낟 -> 긴 -> 강, 닝 -> 닝이면 드 -> 깅이면 더 -> 딩"

        for label, prep_src in input_states:
            with self.subTest(state=label):
                prep_prog = parse(prep_src) if prep_src else parse("")
                full_src = f"{prep_src} -> {teleport_core}" if prep_src else teleport_core
                full_prog = parse(full_src)

                fidelity = verify_teleportation_fidelity(
                    prep_ops=prep_prog.ops,
                    teleport_program=full_prog,
                    target_qubit=2,
                    trials=120,
                    seed=2026,
                )
                self.assertAlmostEqual(fidelity, 1.0, places=10)

        # Also validate teleport.hs file transpilation (QASM 3.0 + Qiskit syntax)
        file_prog = parse((EXAMPLES_DIR / "teleport.hs").read_text(encoding="utf-8"))
        qasm = transpile_qasm3(file_prog)
        self.assertIn("if (c[1] == true)", qasm)
        self.assertIn("if (c[0] == true)", qasm)
        ast.parse(transpile_qiskit(file_prog))

    def test_grover_2qubit_search(self) -> None:
        src = (EXAMPLES_DIR / "grover_2q.hs").read_text(encoding="utf-8")
        prog = parse(src)
        res = simulate(prog, shots=1024, seed=7)
        self.assertEqual(res.counts, {"11": 1024})
        ast.parse(transpile_qiskit(prog))

    def test_toffoli_ccx_and_interference(self) -> None:
        # H -> Z -> H == X: |0> -> |1> with 100% probability
        res_hzh = simulate(parse("가 -> 거 -> 가 -> 깅"), shots=512, seed=1)
        self.assertEqual(res_hzh.counts, {"1": 512})

        # Toffoli CCX(0, 1, 2): 110 -> 111
        res_ccx1 = simulate(parse("그, 느 -> ㄱㄴ:드 -> 깅, 닝, 딩"), shots=512, seed=2)
        self.assertEqual(res_ccx1.counts, {"111": 512})

        # Toffoli CCX(0, 1, 2) with only control 0 active: 100 -> 100
        res_ccx0 = simulate(parse("그 -> ㄱㄴ:드 -> 깅, 닝, 딩"), shots=512, seed=3)
        self.assertEqual(res_ccx0.counts, {"100": 512})

    def test_parameterized_rotations_and_reset(self) -> None:
        # Ry(pi/2)|0> = |+>, then Reset (ㅢ) brings it back to |0> with 100% prob
        prog = parse("게(pi/2) -> 긔 -> 깅")
        res = simulate(prog, shots=512, seed=9)
        self.assertEqual(res.counts, {"0": 512})

        # Exact unitary check for Rx(pi/3)
        unitary = parse("개(pi/3)")
        sim = simulate(unitary, shots=64, seed=10)
        assert sim.statevector is not None
        expected = np.array([math.cos(math.pi / 6), -1j * math.sin(math.pi / 6)])
        np.testing.assert_allclose(sim.statevector, expected, atol=1e-12)

    def test_modular_scaling_beyond_15_qubits(self) -> None:
        src = (EXAMPLES_DIR / "modular_scale.hs").read_text(encoding="utf-8")
        prog = parse(src)
        self.assertEqual(prog.num_qubits, 20)
        qasm = transpile_qasm3(prog)
        self.assertIn("qubit[20] q;", qasm)
        self.assertIn("h q[18];", qasm)
        self.assertIn("cx q[18], q[19];", qasm)
        ast.parse(transpile_qiskit(prog))

    def test_3qubit_bitflip_error_correction(self) -> None:
        """Verify 100.000000% recovery of arbitrary quantum state under any single bit-flip error."""
        prep_src = "게(0.8) -> 괴(1.1)"
        prep_prog = parse(prep_src)

        for err_label, err_gate, expected_syndrome in [
            ("no error", "", "00"),
            ("q0 bit-flip (그)", "그", "11"),
            ("q1 bit-flip (느)", "느", "10"),
            ("q2 bit-flip (드)", "드", "01"),
        ]:
            with self.subTest(error=err_label):
                mid = f"-> {err_gate} " if err_gate else ""
                full_prog = parse(f"{prep_src} -> 긴 -> 긷 {mid}-> 긴 -> 긷 -> ㄴㄷ:그 -> 깅, 닝, 딩")
                fidelity = verify_teleportation_fidelity(
                    prep_ops=prep_prog.ops,
                    teleport_program=full_prog,
                    target_qubit=0,
                    trials=30,
                    seed=77,
                )
                self.assertAlmostEqual(fidelity, 1.0, places=10)

                # Verify syndrome bits (c[1], c[2]) pinpoint the exact faulty qubit 100% of the time
                res = simulate(full_prog, shots=256, seed=77)
                for bitstr in res.counts:
                    self.assertEqual(bitstr[1:], expected_syndrome)

    def test_semantic_error_guards(self) -> None:
        # Self-entanglement (v0.1 bug '난') must be rejected!
        with self.assertRaises(HanSeulError):
            parse("난")
        # 'ㅇ' as choseong (reserved for measurement) must be rejected!
        with self.assertRaises(HanSeulError):
            parse("아")
        # Missing angle on parameterized gate must be rejected!
        with self.assertRaises(HanSeulError):
            parse("게")
        # Extra angle on non-parameterized gate must be rejected!
        with self.assertRaises(HanSeulError):
            parse("가(pi/2)")
        # Non-neutral syllable in condition ('강이면') must be rejected!
        with self.assertRaises(HanSeulError):
            parse("강이면 더")


if __name__ == "__main__":
    unittest.main(verbosity=2)
