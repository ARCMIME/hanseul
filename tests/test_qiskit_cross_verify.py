"""External cross-verification against official IBM Qiskit & OpenQASM 3.0 parsers.

Verifies:
  1. Every v0.2 transpiled OpenQASM 3.0 output parses via `qiskit.qasm3.loads`.
  2. Every v0.2 transpiled Qiskit Python script executes cleanly via `exec()`.
  3. Exact unitary Statevector fidelity (to 1e-12) between HanSeul NumPy and Qiskit.
  4. Measurement probability agreement via Qiskit BasicSimulator (including Teleportation).
  5. Every v0.3 virtual OpenQASM 3.0 loop program parses via `openqasm3.parser.parse`.
"""

from __future__ import annotations

import contextlib
import io
import unittest
from pathlib import Path

import numpy as np

from hanseul import parse, simulate, transpile_qasm3, transpile_qiskit
from hanseul_v3 import parse_v3, transpile_qasm3_virtual

try:
    from qiskit import qasm3 as qk_qasm3
    from qiskit.providers.basic_provider import BasicSimulator
    from qiskit.quantum_info import Statevector
    import openqasm3.parser as oq3_parser

    HAS_QISKIT = True
except ImportError:  # pragma: no cover - optional external verifier
    HAS_QISKIT = False

try:
    from qiskit_aer import AerSimulator

    HAS_AER = True
except ImportError:  # pragma: no cover - optional dynamic circuit simulator
    HAS_AER = False

ROOT = Path(__file__).resolve().parent.parent
EX_V2 = ROOT / "examples"
EX_V3 = ROOT / "examples_v3"


@unittest.skipUnless(HAS_QISKIT, "Requires qiskit + qiskit-qasm3-import for external cross-check")
class TestQiskitExternalCrossVerification(unittest.TestCase):
    def test_all_v2_examples_qasm3_and_qiskit_exec(self) -> None:
        sim = AerSimulator() if HAS_AER else BasicSimulator()
        cases = [
            ("bell", (EX_V2 / "bell.hs").read_text(encoding="utf-8")),
            ("ghz", (EX_V2 / "ghz.hs").read_text(encoding="utf-8")),
            ("teleport", (EX_V2 / "teleport.hs").read_text(encoding="utf-8")),
            ("grover_2q", (EX_V2 / "grover_2q.hs").read_text(encoding="utf-8")),
            ("qec_3q", (EX_V2 / "error_correction_3q.hs").read_text(encoding="utf-8")),
            ("modular_20q", (EX_V2 / "modular_scale.hs").read_text(encoding="utf-8")),
            ("surface_5q", "막 -> 민 -> 믿 -> 밀 -> 망 -> 믜"),
        ]
        for name, src in cases:
            with self.subTest(circuit=name):
                prog = parse(src)
                qasm_str = transpile_qasm3(prog)
                qk_str = transpile_qiskit(prog)

                # 1. Strict OpenQASM 3.0 AST + IBM Qiskit importer
                oq3_parser.parse(qasm_str)
                qc_from_qasm = qk_qasm3.loads(qasm_str)
                self.assertEqual(qc_from_qasm.num_qubits, prog.num_qubits)

                # 2. Direct Python execution of generated Qiskit script
                ns: dict = {}
                with contextlib.redirect_stdout(io.StringIO()):
                    exec(qk_str, ns)
                qc_from_py = ns["qc"]
                self.assertEqual(qc_from_py.num_qubits, prog.num_qubits)
                self.assertEqual(len(qc_from_py.data), len(qc_from_qasm.data))

                # 3. Statistical probability cross-check for circuits <= 12 qubits
                has_dynamic_if = any(inst.operation.name == "if_else" for inst in qc_from_qasm.data)
                if prog.num_qubits <= 12 and (HAS_AER or not has_dynamic_if):
                    shots = 16000
                    hs_res = simulate(prog, shots=shots, seed=123)
                    qk_counts = sim.run(qc_from_qasm, shots=shots, seed_simulator=123).result().get_counts()
                    # Qiskit bitstring is little-endian (c[n-1]...c[0]); HanSeul is c[0]...c[n-1]
                    qk_probs = {k[::-1]: v / shots for k, v in qk_counts.items()}
                    hs_probs = {k: v / shots for k, v in hs_res.counts.items()}
                    all_keys = set(qk_probs) | set(hs_probs)
                    max_diff = max(abs(qk_probs.get(k, 0.0) - hs_probs.get(k, 0.0)) for k in all_keys)
                    self.assertLess(max_diff, 0.025, f"{name}: max prob diff {max_diff:.4f}")

    def test_exact_unitary_statevector_agreement_1e12(self) -> None:
        """Compare complex amplitudes to 1e-12 on pure unitary circuits (no measurement)."""
        unitary_cases = [
            ("bell_unitary", "간"),
            ("ghz_unitary", "간 -> 닏"),
            ("grover_unitary", "가, 나 -> ㄱ:너 -> 가, 나 -> 그, 느 -> ㄱ:너 -> 그, 느 -> 가, 나"),
            ("qec_3q_unitary", "게(0.8) -> 괴(1.1) -> 긴 -> 긷 -> 그 -> 긴 -> 긷 -> ㄴㄷ:그"),
            ("rotations_unitary", "개(0.6) -> 게(1.1) -> 괴(0.4) -> 간 -> 노 -> 누 -> 닏 -> ㄱㄴ:드"),
        ]
        for name, src in unitary_cases:
            with self.subTest(unitary=name):
                prog = parse(src)
                hs_vec = simulate(prog, shots=1).statevector
                assert hs_vec is not None

                qc = qk_qasm3.loads(transpile_qasm3(prog))
                qk_vec = np.asarray(Statevector.from_instruction(qc).data, dtype=np.complex128)
                # Convert Qiskit little-endian basis index to HanSeul big-endian index
                n = prog.num_qubits
                perm = [int(f"{i:0{n}b}"[::-1], 2) for i in range(1 << n)]
                qk_be = qk_vec[perm]

                fidelity = float(abs(np.vdot(hs_vec, qk_be)) ** 2)
                self.assertAlmostEqual(fidelity, 1.0, places=12)

    def test_v3_virtual_openqasm3_reference_parser(self) -> None:
        """All v0.3 virtual loop OpenQASM 3.0 outputs must parse cleanly in official openqasm3."""
        for fname in ("bell_1m.hs", "surface_code_grid.hs", "bell_10k_tableau.hs"):
            with self.subTest(example=fname):
                src = (EX_V3 / fname).read_text(encoding="utf-8")
                qasm = transpile_qasm3_virtual(parse_v3(src))
                ast_node = oq3_parser.parse(qasm)
                self.assertGreater(len(ast_node.statements), 0)


if __name__ == "__main__":
    unittest.main()
