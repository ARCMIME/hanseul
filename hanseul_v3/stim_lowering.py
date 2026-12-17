"""AST-to-Stim gate lowering, op coalescing & O(1)-probed affine loop vectorization."""

from __future__ import annotations

import re
from typing import Optional

import numpy as np

from hanseul.spec import VOWEL_TO_GATE, HanSeulError, decompose_syllable
from .index_expr import resolve_target_id
from .ir import (
    CLIFFORD_VOWEL_GATES,
    CallStmt,
    LoopStmt,
    NoiseStmt,
    ProgramV3,
    StmtV3,
    SyllableStmt,
)

_SYL_RE = re.compile(r"^([가-힣])(?:\(([^)]+)\))?$")
_GATE_TO_STIM: dict[str, str] = {
    "X": "X", "Y": "Y", "Z": "Z", "H": "H", "S": "S", "SDG": "S_DAG", "RESET": "R",
}
StimOp = tuple[str, Optional[float], list[int]]


def uses_var(stmts: tuple[StmtV3, ...], var: str) -> bool:
    """Return True if loop variable `var` is referenced anywhere inside `stmts`."""
    pat = re.compile(rf"\b{re.escape(var)}\b")
    for st in stmts:
        if isinstance(st, LoopStmt):
            if st.var != var and uses_var(st.body, var):
                return True
        elif isinstance(st, CallStmt):
            if any(pat.search(a) for a in st.args):
                return True
        elif isinstance(st, NoiseStmt):
            if any(pat.search(t) for t in st.targets):
                return True
    return False


def eval_flat_ops(
    stmts: tuple[StmtV3, ...],
    prog: ProgramV3,
    slot_env: Optional[dict[str, int]],
    loop_vars: dict[str, int],
) -> list[StimOp]:
    """Lower non-loop HanSeul v0.3 statements into raw Stim `(gate, prob, targets)` tuples."""
    ops: list[StimOp] = []
    for st in stmts:
        if isinstance(st, CallStmt):
            mdef = prog.modules[st.module_name]
            sub_env = {
                p: resolve_target_id(arg, prog, slot_env, loop_vars)
                for p, arg in zip(mdef.params, st.args)
            }
            ops.extend(eval_flat_ops(mdef.body, prog, sub_env, loop_vars))
        elif isinstance(st, NoiseStmt):
            tgts = [resolve_target_id(t, prog, slot_env, loop_vars) for t in st.targets]
            ops.append((st.kind, st.prob, tgts))
        elif isinstance(st, SyllableStmt):
            m = _SYL_RE.match(st.token)
            assert m is not None
            cho, jung, jong = decompose_syllable(m.group(1))
            gate = VOWEL_TO_GATE[jung]
            q_cho = resolve_target_id(cho, prog, slot_env, loop_vars)

            if st.controls:
                if len(st.controls) != 1 or gate not in {"X", "Z"}:
                    raise HanSeulError(f"Stim 백엔드는 클리포드 게이트만 지원합니다: {''.join(st.controls)}:{st.token}")
                q_ctrl = resolve_target_id(st.controls[0], prog, slot_env, loop_vars)
                ops.append(("CX" if gate == "X" else "CZ", None, [q_ctrl, q_cho]))
                continue

            if gate not in CLIFFORD_VOWEL_GATES:
                raise HanSeulError(
                    f"Stim 백엔드는 비클리포드 게이트 '{st.token}'({gate})를 실행할 수 없습니다. "
                    "가상 OpenQASM 3.0 변환(--qasm) 또는 v0.2 상태벡터 시뮬레이터를 사용해 주세요."
                )
            if gate == "HZ":
                ops.append(("H", None, [q_cho]))
                ops.append(("Z", None, [q_cho]))
            elif gate != "I":
                ops.append((_GATE_TO_STIM[gate], None, [q_cho]))
            if jong == "ㅇ":
                ops.append(("M", None, [q_cho]))
            elif jong != "":
                q_jong = resolve_target_id(jong, prog, slot_env, loop_vars)
                ops.append(("CX", None, [q_cho, q_jong]))
        elif isinstance(st, LoopStmt):
            raise HanSeulError("내부 오류: 중첩 반복문은 계층 컴파일러에서 처리되어야 합니다.")
    return ops


def coalesce_ops(ops: list[StimOp]) -> list[StimOp]:
    """Merge adjacent ops with identical `(gate, prob)` when their targets are disjoint."""
    merged: list[StimOp] = []
    for name, prob, tgts in ops:
        if merged and merged[-1][0] == name and merged[-1][1] == prob:
            prev_tgts = merged[-1][2]
            if not set(prev_tgts).intersection(tgts):
                prev_tgts.extend(tgts)
                continue
        merged.append((name, prob, list(tgts)))
    return merged


def format_stim_line(name: str, prob: Optional[float], targets: list[int] | np.ndarray, ind: str) -> str:
    head = f"{name}({prob})" if prob is not None else name
    t_str = " ".join(map(str, targets.tolist() if isinstance(targets, np.ndarray) else targets))
    return f"{ind}{head} {t_str}"


def try_vectorize_loop(
    loop: LoopStmt,
    prog: ProgramV3,
    slot_env: Optional[dict[str, int]],
    loop_vars: dict[str, int],
    ind: str,
) -> Optional[list[str]]:
    """O(1)-probed affine vectorization for large disjoint loops (500K+ iterations in ~0.1s)."""
    if loop.count < 2 or any(isinstance(st, LoopStmt) for st in loop.body):
        return None
    ops0 = coalesce_ops(eval_flat_ops(loop.body, prog, slot_env, {**loop_vars, loop.var: loop.start}))
    ops1 = coalesce_ops(eval_flat_ops(loop.body, prog, slot_env, {**loop_vars, loop.var: loop.start + 1}))
    ops_end = coalesce_ops(eval_flat_ops(loop.body, prog, slot_env, {**loop_vars, loop.var: loop.end}))
    if len(ops0) != len(ops1) or len(ops0) != len(ops_end):
        return None

    q0 = {q for _, _, ts in ops0 for q in ts}
    q1 = {q for _, _, ts in ops1 for q in ts}
    if not q0.isdisjoint(q1):
        return None
    span0 = max(q0) - min(q0) if q0 else 0
    step_span = (min(q1) - min(q0)) if (q0 and q1) else 0
    if len(ops0) > 1 and abs(step_span) <= span0:
        return None

    n = loop.count
    idx = np.arange(n, dtype=np.int64)[:, None]
    out_lines: list[str] = []
    for (n0, p0, t0), (n1, p1, t1), (ne, pe, te) in zip(ops0, ops1, ops_end):
        if (n0, p0) != (n1, p1) or (n0, p0) != (ne, pe) or len(t0) != len(t1) or len(t0) != len(te):
            return None
        base = np.asarray(t0, dtype=np.int64)
        stride = np.asarray(t1, dtype=np.int64) - base
        if not np.array_equal(base + (n - 1) * stride, np.asarray(te, dtype=np.int64)):
            return None
        flat = (base[None, :] + idx * stride[None, :]).ravel()
        out_lines.append(format_stim_line(n0, p0, flat, ind))
    return out_lines
