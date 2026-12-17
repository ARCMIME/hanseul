"""HanSeul (한슬) v0.3 — Two-Tier Scalable Quantum DSL & Google Stim Backend.

Keeps v0.2 completely untouched while adding macro-scale registers, 2D grids,
loops, physical hardware noise models, O(1) virtual OpenQASM 3.0 compilation,
and ultra-fast Google Stim simulation up to 1,000,000+ qubits.
"""

from .ir import (
    CallStmt,
    GridDecl,
    LoopStmt,
    ModuleDefV3,
    NoiseStmt,
    ProgramV3,
    RegDecl,
    SyllableStmt,
    VirtualStats,
)
from .parser import parse_v3
from .stim_backend import StimResult, compile_stim, run_stim
from .virtual import analyze_virtual, transpile_qasm3_virtual

__all__ = [
    "CallStmt",
    "GridDecl",
    "LoopStmt",
    "ModuleDefV3",
    "NoiseStmt",
    "ProgramV3",
    "RegDecl",
    "StimResult",
    "SyllableStmt",
    "VirtualStats",
    "analyze_virtual",
    "compile_stim",
    "parse_v3",
    "run_stim",
    "transpile_qasm3_virtual",
]
