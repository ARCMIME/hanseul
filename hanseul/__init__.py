"""HanSeul (한슬) v0.2 Quantum DSL — parser, transpiler, and simulator."""

from .parser import parse
from .simulator import SimulationResult, simulate, verify_teleportation_fidelity
from .spec import (
    HanSeulError,
    IfOp,
    MeasureOp,
    Program,
    ResetOp,
    SingleGateOp,
    ControlledGateOp,
    decompose_syllable,
)
from .transpiler import transpile_qasm3, transpile_qiskit

__all__ = [
    "ControlledGateOp",
    "HanSeulError",
    "IfOp",
    "MeasureOp",
    "Program",
    "ResetOp",
    "SimulationResult",
    "SingleGateOp",
    "decompose_syllable",
    "parse",
    "simulate",
    "transpile_qasm3",
    "transpile_qiskit",
    "verify_teleportation_fidelity",
]
