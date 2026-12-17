"""O(1) Virtual Circuit Analyzer & Compact Structured OpenQASM 3.0 Transpiler.

Analyzes and compiles 1,000,000+ qubit HanSeul v0.3 programs in milliseconds
by preserving structured `for` loops instead of unrolling every qubit into RAM.
"""

from __future__ import annotations

import re

from hanseul.spec import VOWEL_TO_GATE, HanSeulError, decompose_syllable
from .ir import (
    CLIFFORD_VOWEL_GATES,
    CallStmt,
    LoopStmt,
    NoiseStmt,
    ProgramV3,
    StmtV3,
    SyllableStmt,
    VirtualStats,
)

_REF_1D_RE = re.compile(r"^([가-힣a-zA-Z_][\w가-힣]*)\s*\[\s*([^,\]]+)\s*\]$")
_REF_2D_RE = re.compile(r"^([가-힣a-zA-Z_][\w가-힣]*)\s*\[\s*([^,\]]+)\s*,\s*([^,\]]+)\s*\]$")
_SYL_RE = re.compile(r"^([가-힣])(?:\(([^)]+)\))?$")


def analyze_virtual(prog: ProgramV3) -> VirtualStats:
    """Compute exact gate/qubit/Clifford statistics in O(|AST|) without unrolling."""
    single = two_q = multi_q = meas = resets = noise = 0
    non_clifford: list[str] = []

    def _walk(stmts: tuple[StmtV3, ...], mult: int, stack: tuple[str, ...]) -> None:
        nonlocal single, two_q, multi_q, meas, resets, noise
        for st in stmts:
            if isinstance(st, LoopStmt):
                if st.count > 0:
                    _walk(st.body, mult * st.count, stack)
            elif isinstance(st, CallStmt):
                if st.module_name not in prog.modules:
                    raise HanSeulError(f"정의되지 않은 모듈 호출입니다: '@{st.module_name}'")
                if st.module_name in stack:
                    raise HanSeulError(f"모듈 재귀 호출은 지원되지 않습니다: '{st.module_name}'")
                mdef = prog.modules[st.module_name]
                if len(st.args) != len(mdef.params):
                    raise HanSeulError(f"모듈 '{st.module_name}'의 인자 개수가 일치하지 않습니다.")
                _walk(mdef.body, mult, (*stack, st.module_name))
            elif isinstance(st, NoiseStmt):
                noise += mult
            elif isinstance(st, SyllableStmt):
                m = _SYL_RE.match(st.token)
                assert m is not None
                syl = m.group(1)
                _, jung, jong = decompose_syllable(syl)
                gate = VOWEL_TO_GATE[jung]

                if st.controls:
                    if len(st.controls) == 1 and gate in {"X", "Z"}:
                        two_q += mult
                    else:
                        multi_q += mult
                        non_clifford.append(f"다중제어/비클리포드({''.join(st.controls)}:{st.token})")
                    continue

                if gate not in CLIFFORD_VOWEL_GATES:
                    non_clifford.append(f"비클리포드 게이트({st.token}→{gate})")

                if gate == "RESET":
                    resets += mult
                elif gate == "HZ":
                    single += 2 * mult
                elif gate != "I":
                    single += mult

                if jong == "ㅇ":
                    meas += mult
                elif jong != "":
                    two_q += mult

    _walk(prog.body, 1, ())
    clifford_ok = len(non_clifford) == 0
    if clifford_ok:
        if prog.total_qubits <= 16_000:
            backend = "Stim Tableau (정밀 클리포드 시뮬레이션)"
        else:
            backend = "Stim FlipSimulator (O(N) 초대규모 노이즈/오류 시뮬레이션)"
    elif prog.total_qubits <= 16:
        backend = "HanSeul v0.2 상태벡터 시뮬레이터 (임의 회전 정밀 계산)"
    else:
        backend = "OpenQASM 3.0 가상 컴파일 (실제 양자 하드웨어 전송용)"

    return VirtualStats(
        total_qubits=prog.total_qubits,
        total_single_gates=single,
        total_two_qubit_gates=two_q,
        total_multi_ctrl_gates=multi_q,
        total_measurements=meas,
        total_resets=resets,
        total_noise_ops=noise,
        clifford_compatible=clifford_ok,
        non_clifford_reasons=tuple(dict.fromkeys(non_clifford)),
        recommended_backend=backend,
    )


def _format_qasm_target(token: str, prog: ProgramV3, slot_map: dict[str, str]) -> str:
    t = token.strip()
    if t in slot_map:
        return slot_map[t]
    m2 = _REF_2D_RE.match(t)
    if m2:
        name, r_e, c_e = m2.groups()
        g = prog.grids.get(name)
        if g is None:
            raise HanSeulError(f"선언되지 않은 격자입니다: {name!r}")
        idx = f"({r_e.strip()}) * {g.cols} + ({c_e.strip()})"
        return f"q[{g.offset} + {idx}]" if g.offset else f"q[{idx}]"
    m1 = _REF_1D_RE.match(t)
    if m1:
        name, i_e = m1.groups()
        r = prog.regs.get(name)
        if r is None:
            raise HanSeulError(f"선언되지 않은 레지스터입니다: {name!r}")
        return f"q[{r.offset} + ({i_e.strip()})]" if r.offset else f"q[{i_e.strip()}]"
    return f"q[{t}]"


def transpile_qasm3_virtual(prog: ProgramV3) -> str:
    """Emit compact structured OpenQASM 3.0 preserving `for` loops (scales to 1M+ qubits)."""
    stats = analyze_virtual(prog)
    lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
        f"// HanSeul v0.3 Virtual Compilation: {stats.total_qubits:,} qubits, {stats.total_ops:,} ops",
        f"qubit[{prog.total_qubits}] q;",
    ]
    if stats.total_measurements > 0:
        lines.append(f"bit[{prog.total_qubits}] c;")
    lines.append("")

    def _emit_stmts(stmts: tuple[StmtV3, ...], slot_map: dict[str, str], ind: str) -> None:
        for st in stmts:
            if isinstance(st, LoopStmt):
                # Map Korean loop variable names cleanly to valid QASM identifiers
                qvar = f"i_{st.var}" if not st.var.isascii() else st.var
                lines.append(f"{ind}for int {qvar} in [{st.start}:{st.end}] {{")
                _emit_stmts(st.body, slot_map, ind + "    ")
                lines.append(f"{ind}}}")
            elif isinstance(st, CallStmt):
                mdef = prog.modules[st.module_name]
                sub_map = {
                    p: _format_qasm_target(arg, prog, slot_map)
                    for p, arg in zip(mdef.params, st.args)
                }
                lines.append(f"{ind}// @{st.module_name}({', '.join(st.args)})")
                _emit_stmts(mdef.body, sub_map, ind)
            elif isinstance(st, NoiseStmt):
                tgts = ", ".join(_format_qasm_target(t, prog, slot_map) for t in st.targets)
                lines.append(f"{ind}// [noise] {st.kind}({st.prob}) {tgts};")
            elif isinstance(st, SyllableStmt):
                m = _SYL_RE.match(st.token)
                assert m is not None
                syl, angle = m.groups()
                cho, jung, jong = decompose_syllable(syl)
                gate = VOWEL_TO_GATE[jung]
                q_cho = _format_qasm_target(cho, prog, slot_map)
                if st.controls:
                    ctrls = [_format_qasm_target(c, prog, slot_map) for c in st.controls]
                    qa = ", ".join([*ctrls, q_cho])
                    if gate == "X" and len(ctrls) == 1:
                        lines.append(f"{ind}cx {qa};")
                    elif gate == "X" and len(ctrls) == 2:
                        lines.append(f"{ind}ccx {qa};")
                    elif gate == "Z" and len(ctrls) == 1:
                        lines.append(f"{ind}cz {qa};")
                    else:
                        g_low = gate.lower()
                        mod = "ctrl @ " if len(ctrls) == 1 else f"ctrl({len(ctrls)}) @ "
                        lines.append(f"{ind}{mod}{g_low}({angle}) {qa};" if angle else f"{ind}{mod}{g_low} {qa};")
                    continue
                if gate == "RESET":
                    lines.append(f"{ind}reset {q_cho};")
                elif gate == "HZ":
                    lines.append(f"{ind}h {q_cho};")
                    lines.append(f"{ind}z {q_cho};")
                elif gate != "I":
                    g_low = gate.lower()
                    lines.append(f"{ind}{g_low}({angle}) {q_cho};" if angle else f"{ind}{g_low} {q_cho};")
                if jong == "ㅇ":
                    lines.append(f"{ind}c[{q_cho[2:-1]}] = measure {q_cho};")
                elif jong != "":
                    q_jong = _format_qasm_target(jong, prog, slot_map)
                    lines.append(f"{ind}cx {q_cho}, {q_jong};")

    _emit_stmts(prog.body, {}, "")
    return "\n".join(lines)
