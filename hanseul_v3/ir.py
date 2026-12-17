"""Compact AST / Intermediate Representation for HanSeul v0.3."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union

from hanseul.spec import HanSeulError

CLIFFORD_VOWEL_GATES: frozenset[str] = frozenset({"I", "RESET", "X", "Y", "Z", "H", "HZ", "S", "SDG"})

NOISE_TO_STIM: dict[str, tuple[str, int]] = {
    "노이즈": ("DEPOLARIZE1", 1),
    "노이즈X": ("X_ERROR", 1),
    "노이즈Z": ("Z_ERROR", 1),
    "노이즈Y": ("Y_ERROR", 1),
    "노이즈2": ("DEPOLARIZE2", 2),
}


@dataclass(frozen=True)
class RegDecl:
    """1D qubit register declaration: `레지스터 q[1000000]`."""
    name: str
    size: int
    offset: int


@dataclass(frozen=True)
class GridDecl:
    """2D qubit grid declaration: `격자 d[10, 10]`."""
    name: str
    rows: int
    cols: int
    offset: int

    @property
    def size(self) -> int:
        return self.rows * self.cols


@dataclass(frozen=True)
class SyllableStmt:
    """Single Hangul syllable or controlled gate atom (reuses v0.2 semantics)."""
    token: str
    controls: tuple[str, ...] = ()


@dataclass(frozen=True)
class NoiseStmt:
    """Physical hardware noise channel: `노이즈(0.001) ㄱ` or `노이즈2(0.005) ㄱ, ㄴ`."""
    kind: str  # Stim gate name: DEPOLARIZE1, X_ERROR, Z_ERROR, Y_ERROR, DEPOLARIZE2
    prob: float
    targets: tuple[str, ...]
    source: str = ""


@dataclass(frozen=True)
class CallStmt:
    """Module invocation: `@벨쌍(q[2*i], q[2*i+1])`."""
    module_name: str
    args: tuple[str, ...]
    source: str = ""


@dataclass(frozen=True)
class LoopStmt:
    """Structured loop: `반복 i = 0..499999:` (inclusive bounds)."""
    var: str
    start: int
    end: int
    body: tuple["StmtV3", ...]

    @property
    def count(self) -> int:
        return max(0, self.end - self.start + 1)


StmtV3 = Union[SyllableStmt, NoiseStmt, CallStmt, LoopStmt]


@dataclass(frozen=True)
class ModuleDefV3:
    """Reusable micro-kernel definition (`모듈 이름(ㄱ, ㄴ, ...):`)."""
    name: str
    params: tuple[str, ...]
    body: tuple[StmtV3, ...]


@dataclass(frozen=True)
class ProgramV3:
    """Parsed HanSeul v0.3 program preserving compact loop & grid hierarchy."""
    regs: dict[str, RegDecl] = field(default_factory=dict)
    grids: dict[str, GridDecl] = field(default_factory=dict)
    modules: dict[str, ModuleDefV3] = field(default_factory=dict)
    body: tuple[StmtV3, ...] = ()
    total_qubits: int = 0

    def lookup_ref_offset(self, name: str) -> Union[RegDecl, GridDecl]:
        if name in self.regs:
            return self.regs[name]
        if name in self.grids:
            return self.grids[name]
        raise HanSeulError(f"선언되지 않은 레지스터/격자입니다: {name!r}")


@dataclass(frozen=True)
class VirtualStats:
    """O(1) virtual static analysis summary (scales cleanly to 1,000,000+ qubits)."""
    total_qubits: int
    total_single_gates: int
    total_two_qubit_gates: int
    total_multi_ctrl_gates: int
    total_measurements: int
    total_resets: int
    total_noise_ops: int
    clifford_compatible: bool
    non_clifford_reasons: tuple[str, ...]
    recommended_backend: str

    @property
    def total_ops(self) -> int:
        return (
            self.total_single_gates
            + self.total_two_qubit_gates
            + self.total_multi_ctrl_gates
            + self.total_measurements
            + self.total_resets
            + self.total_noise_ops
        )
