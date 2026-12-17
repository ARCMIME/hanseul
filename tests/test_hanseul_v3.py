"""Automated verification suite for HanSeul v0.3 (Virtual QASM3 + Google Stim)."""

from __future__ import annotations

import unittest
from pathlib import Path

import numpy as np

from hanseul.spec import HanSeulError
from hanseul_v3 import analyze_virtual, compile_stim, parse_v3, run_stim, transpile_qasm3_virtual

EXAMPLES_V3 = Path(__file__).resolve().parent.parent / "examples_v3"


class TestHanSeulV03(unittest.TestCase):
    def test_virtual_1m_qubits_o1_analysis_and_qasm3(self) -> None:
        src = (EXAMPLES_V3 / "bell_1m.hs").read_text(encoding="utf-8")
        prog = parse_v3(src)
        stats = analyze_virtual(prog)

        self.assertEqual(stats.total_qubits, 1_000_000)
        self.assertEqual(stats.total_single_gates, 500_000)
        self.assertEqual(stats.total_two_qubit_gates, 500_000)
        self.assertEqual(stats.total_measurements, 1_000_000)
        self.assertEqual(stats.total_noise_ops, 1_000_000)
        self.assertTrue(stats.clifford_compatible)

        qasm = transpile_qasm3_virtual(prog)
        self.assertIn("qubit[1000000] q;", qasm)
        self.assertIn("for int i in [0:499999] {", qasm)
        # Compact structured QASM stays under 30 lines even for 1M qubits!
        self.assertLess(len(qasm.splitlines()), 30)

    def test_stim_10k_qubits_exact_tableau_bell_pairs(self) -> None:
        src = (EXAMPLES_V3 / "bell_10k_tableau.hs").read_text(encoding="utf-8")
        prog = parse_v3(src)
        res = run_stim(prog, shots=32, mode="tableau", seed=42)

        self.assertEqual(res.mode, "tableau")
        self.assertEqual(res.num_qubits, 10_000)
        self.assertEqual(res.samples.shape, (32, 10_000))
        # Every single one of 5,000 Bell pairs across 32 shots must correlate 100% (0 mismatches!)
        mismatches = int(np.sum(res.samples[:, 0::2] != res.samples[:, 1::2]))
        self.assertEqual(mismatches, 0)
        # And outcomes must be ~50/50 random (not trivially all zeros)
        mean_val = float(np.mean(res.samples))
        self.assertTrue(0.45 < mean_val < 0.55)

    def test_stim_overlapping_ghz_chain_preserves_order(self) -> None:
        """Overlapping loop iterations (q[i], q[i+1]) must NOT be mis-reordered."""
        src = """
모듈 연결(ㄱ, ㄴ):
    긴
모듈 측정(ㄱ):
    깅
모듈 시작(ㄱ):
    가

레지스터 q[64]
@시작(q[0])
반복 i = 0..62:
    @연결(q[i], q[i+1])
반복 i = 0..63:
    @측정(q[i])
"""
        prog = parse_v3(src)
        res = run_stim(prog, shots=128, mode="tableau", seed=7)
        # In a 64-qubit GHZ state, every row must be all-0 or all-1!
        row_sums = np.sum(res.samples, axis=1)
        self.assertTrue(np.all((row_sums == 0) | (row_sums == 64)))
        self.assertGreater(int(np.sum(row_sums == 64)), 20)
        self.assertGreater(int(np.sum(row_sums == 0)), 20)

    def test_stim_2d_surface_code_syndrome_noiseless_vs_noisy(self) -> None:
        """5-syllable kernel (막 -> 민 -> 믿 -> 밀 -> 망 -> 믜) produces 0 syndromes cleanly, detects Z noise."""
        clean_src = """
모듈 초기중첩(ㄱ):
    가
모듈 X안정자(ㄱ, ㄴ, ㄷ, ㄹ, ㅁ):
    막 -> 민 -> 믿 -> 밀 -> 망 -> 믜

격자 d[6, 6]
격자 a[5, 5]

반복 r = 0..5:
    반복 c = 0..5:
        @초기중첩(d[r, c])

반복 라운드 = 0..2:
    반복 r = 0..4:
        반복 c = 0..4:
            @X안정자(d[r, c], d[r, c+1], d[r+1, c], d[r+1, c+1], a[r, c])
"""
        clean_prog = parse_v3(clean_src)
        clean_circuit = compile_stim(clean_prog)
        self.assertIn("REPEAT 3", str(clean_circuit))

        clean_res = run_stim(clean_prog, shots=64, mode="tableau", seed=11)
        # Zero noise => 100% of X-stabilizer syndrome measurements across 3 rounds MUST be 0!
        self.assertEqual(int(np.sum(clean_res.samples)), 0)

        # Now run the noisy 181-qubit 5-round Surface Code example -> syndromes must fire!
        noisy_src = (EXAMPLES_V3 / "surface_code_grid.hs").read_text(encoding="utf-8")
        noisy_res = run_stim(parse_v3(noisy_src), shots=64, mode="tableau", seed=11)
        self.assertEqual(noisy_res.num_qubits, 181)
        self.assertEqual(noisy_res.num_measurements, 5 * 81)
        self.assertGreater(int(np.sum(noisy_res.samples)), 50)

    def test_stim_1m_qubits_flip_simulator_benchmark(self) -> None:
        """Compile & simulate 1,000,000 qubits with physical X_ERROR(0.001) noise in Stim FlipSimulator."""
        src = (EXAMPLES_V3 / "bell_1m.hs").read_text(encoding="utf-8")
        prog = parse_v3(src)
        res = run_stim(prog, shots=8, mode="auto", seed=42)

        self.assertEqual(res.mode, "flip")
        self.assertEqual(res.num_qubits, 1_000_000)
        self.assertEqual(res.samples.shape, (8, 1_000_000))
        # Each Bell pair has two independent 0.1% X errors => pair parity mismatch rate ≈ 2 * 0.001 = 0.002!
        mismatch_rate = float(np.mean(res.samples[:, 0::2] != res.samples[:, 1::2]))
        self.assertTrue(0.0015 < mismatch_rate < 0.0025, f"Unexpected Bell mismatch rate: {mismatch_rate}")
        self.assertLess(res.compile_sec + res.sample_sec, 5.0)

    def test_non_clifford_guard_routes_to_virtual_qasm(self) -> None:
        src = """
모듈 회전(ㄱ):
    게(0.73) -> 깅
레지스터 q[1000]
반복 i = 0..999:
    @회전(q[i])
"""
        prog = parse_v3(src)
        stats = analyze_virtual(prog)
        self.assertFalse(stats.clifford_compatible)
        self.assertIn("OpenQASM 3.0", stats.recommended_backend)
        with self.assertRaises(HanSeulError):
            compile_stim(prog)


if __name__ == "__main__":
    unittest.main()
