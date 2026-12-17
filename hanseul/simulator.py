"""Exact NumPy statevector & shot simulator for HanSeul v0.2 (incl. feed-forward)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Optional

import numpy as np

from .spec import (
    ControlledGateOp,
    HanSeulError,
    IfOp,
    MeasureOp,
    Op,
    Program,
    ResetOp,
    SingleGateOp,
)

MAX_SIM_QUBITS = 16


def _gate_matrix(gate: str, angle: Optional[float] = None) -> np.ndarray:
    if gate == "I":
        return np.eye(2, dtype=np.complex128)
    if gate == "X":
        return np.array([[0, 1], [1, 0]], dtype=np.complex128)
    if gate == "Y":
        return np.array([[0, -1j], [1j, 0]], dtype=np.complex128)
    if gate == "Z":
        return np.array([[1, 0], [0, -1]], dtype=np.complex128)
    if gate == "H":
        s = 1.0 / math.sqrt(2.0)
        return np.array([[s, s], [s, -s]], dtype=np.complex128)
    if gate == "S":
        return np.array([[1, 0], [0, 1j]], dtype=np.complex128)
    if gate == "SDG":
        return np.array([[1, 0], [0, -1j]], dtype=np.complex128)
    if gate == "T":
        return np.array([[1, 0], [0, np.exp(1j * math.pi / 4.0)]], dtype=np.complex128)
    if gate == "TDG":
        return np.array([[1, 0], [0, np.exp(-1j * math.pi / 4.0)]], dtype=np.complex128)
    if gate == "RX":
        th = float(angle or 0.0) / 2.0
        return np.array(
            [[math.cos(th), -1j * math.sin(th)], [-1j * math.sin(th), math.cos(th)]],
            dtype=np.complex128,
        )
    if gate == "RY":
        th = float(angle or 0.0) / 2.0
        return np.array(
            [[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]],
            dtype=np.complex128,
        )
    if gate == "RZ":
        th = float(angle or 0.0) / 2.0
        return np.array(
            [[np.exp(-1j * th), 0], [0, np.exp(1j * th)]],
            dtype=np.complex128,
        )
    raise HanSeulError(f"시뮬레이터에서 지원하지 않는 게이트입니다: {gate}")


def _apply_unitary(
    state: np.ndarray,
    n_qubits: int,
    mat: np.ndarray,
    target: int,
    controls: tuple[int, ...] = (),
) -> np.ndarray:
    """Apply a 2x2 unitary to `target` conditioned on all `controls` == 1."""
    tensor = state.reshape((2,) * n_qubits)
    idx0: list[slice | int] = [slice(None)] * n_qubits
    idx1: list[slice | int] = [slice(None)] * n_qubits
    for c in controls:
        idx0[c] = 1
        idx1[c] = 1
    idx0[target] = 0
    idx1[target] = 1

    t0 = tuple(idx0)
    t1 = tuple(idx1)
    a = tensor[t0].copy()
    b = tensor[t1].copy()
    tensor[t0] = mat[0, 0] * a + mat[0, 1] * b
    tensor[t1] = mat[1, 0] * a + mat[1, 1] * b
    return tensor.reshape(-1)


def _measure_qubit(
    state: np.ndarray, n_qubits: int, qubit: int, rng: np.random.Generator
) -> tuple[int, np.ndarray]:
    tensor = state.reshape((2,) * n_qubits)
    idx0: list[slice | int] = [slice(None)] * n_qubits
    idx1: list[slice | int] = [slice(None)] * n_qubits
    idx0[qubit] = 0
    idx1[qubit] = 1
    t0, t1 = tuple(idx0), tuple(idx1)

    p0 = float(np.sum(np.abs(tensor[t0]) ** 2))
    p0 = min(max(p0, 0.0), 1.0)
    outcome = 0 if rng.random() < p0 else 1
    prob = p0 if outcome == 0 else (1.0 - p0)

    new_tensor = np.zeros_like(tensor)
    if outcome == 0:
        new_tensor[t0] = tensor[t0] / math.sqrt(max(prob, 1e-15))
    else:
        new_tensor[t1] = tensor[t1] / math.sqrt(max(prob, 1e-15))
    return outcome, new_tensor.reshape(-1)


def _reset_qubit(
    state: np.ndarray, n_qubits: int, qubit: int, rng: np.random.Generator
) -> np.ndarray:
    outcome, collapsed = _measure_qubit(state, n_qubits, qubit, rng)
    if outcome == 1:
        collapsed = _apply_unitary(collapsed, n_qubits, _gate_matrix("X"), qubit)
    return collapsed


def _exec_ops(
    ops: tuple[Op, ...] | list[Op],
    state: np.ndarray,
    cbits: list[int],
    n_qubits: int,
    rng: np.random.Generator,
) -> np.ndarray:
    for op in ops:
        if isinstance(op, SingleGateOp):
            state = _apply_unitary(state, n_qubits, _gate_matrix(op.gate, op.angle), op.target)
        elif isinstance(op, ControlledGateOp):
            state = _apply_unitary(
                state, n_qubits, _gate_matrix(op.gate, op.angle), op.target, op.controls
            )
        elif isinstance(op, MeasureOp):
            outcome, state = _measure_qubit(state, n_qubits, op.qubit, rng)
            cbits[op.cbit] = outcome
        elif isinstance(op, ResetOp):
            state = _reset_qubit(state, n_qubits, op.qubit, rng)
        elif isinstance(op, IfOp):
            if cbits[op.cbit] == op.expected:
                state = _exec_ops(op.body, state, cbits, n_qubits, rng)
    return state


def _has_mid_measurement_or_reset(ops: list[Op]) -> bool:
    return any(isinstance(op, (MeasureOp, ResetOp, IfOp)) for op in ops)


@dataclass
class SimulationResult:
    counts: dict[str, int]
    shots: int
    num_qubits: int
    num_cbits: int
    statevector: Optional[np.ndarray] = None  # exact statevector when purely unitary

    def probabilities(self) -> dict[str, float]:
        return {k: v / self.shots for k, v in sorted(self.counts.items())}


def simulate(program: Program, shots: int = 1024, seed: int = 42) -> SimulationResult:
    """Run exact statevector + shot simulation on a HanSeul Program."""
    n_q = program.num_qubits
    n_c = program.num_cbits
    if n_q > MAX_SIM_QUBITS:
        raise HanSeulError(
            f"로컬 상태벡터 시뮬레이터는 최대 {MAX_SIM_QUBITS}큐비트까지 지원합니다 (현재 {n_q}큐비트). "
            "대규모 회로는 QASM 3.0 / Qiskit 트랜스파일을 이용하세요."
        )
    if n_q == 0:
        return SimulationResult(counts={}, shots=shots, num_qubits=0, num_cbits=0)

    rng = np.random.default_rng(seed)

    # Purely unitary circuit: compute exact statevector once and sample
    if not _has_mid_measurement_or_reset(program.ops):
        state = np.zeros(1 << n_q, dtype=np.complex128)
        state[0] = 1.0
        state = _exec_ops(program.ops, state, [], n_q, rng)
        probs = np.abs(state) ** 2
        probs /= probs.sum()
        samples = rng.choice(1 << n_q, size=shots, p=probs)
        counts: dict[str, int] = {}
        for idx in samples:
            bits = format(int(idx), f"0{n_q}b")
            counts[bits] = counts.get(bits, 0) + 1
        return SimulationResult(
            counts=counts, shots=shots, num_qubits=n_q, num_cbits=n_c, statevector=state
        )

    # Dynamic circuit (mid-circuit measurements / resets / classical feed-forward)
    counts = {}
    for _ in range(shots):
        state = np.zeros(1 << n_q, dtype=np.complex128)
        state[0] = 1.0
        cbits = [0] * max(n_c, 1)
        _exec_ops(program.ops, state, cbits, n_q, rng)
        bitstr = "".join(str(b) for b in cbits[:n_c]) if n_c > 0 else ""
        counts[bitstr] = counts.get(bitstr, 0) + 1

    return SimulationResult(counts=counts, shots=shots, num_qubits=n_q, num_cbits=n_c)


def verify_teleportation_fidelity(
    prep_ops: list[Op], teleport_program: Program, target_qubit: int = 2, trials: int = 100, seed: int = 7
) -> float:
    """Measure exact worst-case fidelity |<psi|phi_target>|^2 across dynamic teleportation runs."""
    # Compute reference 1-qubit state |psi> on qubit 0
    rng = np.random.default_rng(seed)
    ref = np.array([1.0, 0.0], dtype=np.complex128)
    ref = _exec_ops(prep_ops, ref, [], 1, rng)

    # Strip final measurement on target_qubit to inspect exact post-correction quantum state
    trimmed_ops = [
        op
        for op in teleport_program.ops
        if not (isinstance(op, MeasureOp) and op.qubit == target_qubit)
    ]

    min_fidelity = 1.0
    n_q = teleport_program.num_qubits
    n_c = teleport_program.num_cbits
    for _ in range(trials):
        state = np.zeros(1 << n_q, dtype=np.complex128)
        state[0] = 1.0
        cbits = [0] * max(n_c, 1)
        state = _exec_ops(trimmed_ops, state, cbits, n_q, rng)

        # Reduced density matrix rho_target = Tr_{other}(|state><state|)
        tensor = state.reshape((2,) * n_q)
        axes = [i for i in range(n_q) if i != target_qubit]
        rho = np.tensordot(tensor, np.conj(tensor), axes=(axes, axes))
        fidelity = float(np.real(np.conj(ref) @ rho @ ref))
        min_fidelity = min(min_fidelity, fidelity)

    return min_fidelity
