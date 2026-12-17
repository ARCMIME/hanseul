"""HanSeul v0.2 specification: Unicode Jamo decomposition, tables, and IR."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Union

HANGUL_BASE = 0xAC00
HANGUL_END = 0xD7A3

CHOSEONG = (
    "ㄱ", "ㄲ", "ㄴ", "ㄷ", "ㄸ", "ㄹ", "ㅁ", "ㅂ", "ㅃ",
    "ㅅ", "ㅆ", "ㅇ", "ㅈ", "ㅉ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ",
)
JUNGSEONG = (
    "ㅏ", "ㅐ", "ㅑ", "ㅒ", "ㅓ", "ㅔ", "ㅕ", "ㅖ", "ㅗ", "ㅘ", "ㅙ",
    "ㅚ", "ㅛ", "ㅜ", "ㅝ", "ㅞ", "ㅟ", "ㅠ", "ㅡ", "ㅢ", "ㅣ",
)
JONGSEONG = (
    "", "ㄱ", "ㄲ", "ㄳ", "ㄴ", "ㄵ", "ㄶ", "ㄷ", "ㄹ", "ㄺ", "ㄻ",
    "ㄼ", "ㄽ", "ㄾ", "ㄿ", "ㅀ", "ㅁ", "ㅂ", "ㅄ", "ㅅ", "ㅆ", "ㅇ",
    "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ",
)

# 15 symmetric qubit consonants (valid in both Choseong & Jongseong, excluding ㅇ)
QUBIT_CONSONANTS = (
    "ㄱ", "ㄴ", "ㄷ", "ㄹ", "ㅁ", "ㅂ", "ㅅ",
    "ㅈ", "ㅊ", "ㅋ", "ㅌ", "ㅍ", "ㅎ", "ㄲ", "ㅆ",
)
CONSONANT_TO_QUBIT: dict[str, int] = {c: i for i, c in enumerate(QUBIT_CONSONANTS)}
QUBIT_TO_CONSONANT: dict[int, str] = {i: c for i, c in enumerate(QUBIT_CONSONANTS)}

MEASURE_JONGSEONG = "ㅇ"

# Jungseong (vowel) -> gate identifier
VOWEL_TO_GATE: dict[str, str] = {
    "ㅣ": "I",
    "ㅢ": "RESET",
    "ㅡ": "X",
    "ㅓ": "Z",
    "ㅕ": "Y",
    "ㅏ": "H",
    "ㅑ": "HZ",
    "ㅗ": "S",
    "ㅛ": "SDG",
    "ㅜ": "T",
    "ㅠ": "TDG",
    "ㅐ": "RX",
    "ㅔ": "RY",
    "ㅚ": "RZ",
}

PARAMETERIZED_GATES = frozenset({"RX", "RY", "RZ"})


class HanSeulError(ValueError):
    """Syntax or semantic error in HanSeul v0.2 source code."""


def is_hangul_syllable(ch: str) -> bool:
    return len(ch) == 1 and HANGUL_BASE <= ord(ch) <= HANGUL_END


def decompose_syllable(ch: str) -> tuple[str, str, str]:
    """Decompose a single Hangul syllable into (choseong, jungseong, jongseong)."""
    if not is_hangul_syllable(ch):
        raise HanSeulError(f"완성형 한글 음절이 아닙니다: {ch!r}")
    code = ord(ch) - HANGUL_BASE
    cho = code // 588
    jung = (code % 588) // 28
    jong = code % 28
    return CHOSEONG[cho], JUNGSEONG[jung], JONGSEONG[jong]


@dataclass(frozen=True)
class SingleGateOp:
    gate: str  # I, X, Y, Z, H, S, SDG, T, TDG, RX, RY, RZ
    target: int
    angle: Optional[float] = None
    source: str = ""


@dataclass(frozen=True)
class ControlledGateOp:
    gate: str  # X, Y, Z, H, S, SDG, T, TDG, RX, RY, RZ
    controls: tuple[int, ...]
    target: int
    angle: Optional[float] = None
    source: str = ""


@dataclass(frozen=True)
class MeasureOp:
    qubit: int
    cbit: int
    source: str = ""


@dataclass(frozen=True)
class ResetOp:
    qubit: int
    source: str = ""


Op = Union[SingleGateOp, ControlledGateOp, MeasureOp, ResetOp, "IfOp"]


@dataclass(frozen=True)
class IfOp:
    cbit: int
    expected: int  # 1 or 0
    body: tuple[Op, ...]
    source: str = ""


@dataclass
class Program:
    ops: list[Op] = field(default_factory=list)
    num_qubits: int = 0
    num_cbits: int = 0

    def recompute_registers(self) -> None:
        max_q = -1
        max_c = -1

        def visit(op: Op) -> None:
            nonlocal max_q, max_c
            if isinstance(op, SingleGateOp):
                max_q = max(max_q, op.target)
            elif isinstance(op, ControlledGateOp):
                max_q = max(max_q, op.target, *op.controls)
            elif isinstance(op, MeasureOp):
                max_q = max(max_q, op.qubit)
                max_c = max(max_c, op.cbit)
            elif isinstance(op, ResetOp):
                max_q = max(max_q, op.qubit)
            elif isinstance(op, IfOp):
                max_c = max(max_c, op.cbit)
                for sub in op.body:
                    visit(sub)

        for op in self.ops:
            visit(op)

        self.num_qubits = max_q + 1 if max_q >= 0 else 0
        self.num_cbits = max_c + 1 if max_c >= 0 else 0
