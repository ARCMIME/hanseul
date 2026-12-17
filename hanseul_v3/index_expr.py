"""Safe integer index expression evaluation & bracket-aware splitting for v0.3."""

from __future__ import annotations

import ast
import re
from typing import Optional

from hanseul.spec import CONSONANT_TO_QUBIT, HanSeulError
from .ir import ProgramV3

_REF_1D_RE = re.compile(r"^([가-힣a-zA-Z_][\w가-힣]*)\s*\[\s*([^,\]]+)\s*\]$")
_REF_2D_RE = re.compile(r"^([가-힣a-zA-Z_][\w가-힣]*)\s*\[\s*([^,\]]+)\s*,\s*([^,\]]+)\s*\]$")
_QID_RE = re.compile(r"^q(\d+)$")


def split_top_level_v3(text: str, sep: str) -> list[str]:
    """Split `text` by `sep` outside both `(...)` and `[...]` brackets."""
    parts: list[str] = []
    buf: list[str] = []
    paren = bracket = 0
    i, slen, n = 0, len(sep), len(text)
    while i < n:
        ch = text[i]
        if ch == "(":
            paren += 1
        elif ch == ")":
            paren = max(0, paren - 1)
        elif ch == "[":
            bracket += 1
        elif ch == "]":
            bracket = max(0, bracket - 1)
        if paren == 0 and bracket == 0 and text[i : i + slen] == sep:
            parts.append("".join(buf).strip())
            buf.clear()
            i += slen
            continue
        buf.append(ch)
        i += 1
    parts.append("".join(buf).strip())
    return parts


def eval_int_expr(expr: str, loop_vars: dict[str, int]) -> int:
    """Safely evaluate integer index expressions like `2*i+1`, `r+1`, `c`."""
    try:
        tree = ast.parse(expr.strip(), mode="eval")
    except SyntaxError as exc:
        raise HanSeulError(f"올바르지 않은 인덱스 수식입니다: {expr!r}") from exc

    def _ev(node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int):
            return int(node.value)
        if isinstance(node, ast.Name) and node.id in loop_vars:
            return loop_vars[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            val = _ev(node.operand)
            return val if isinstance(node.op, ast.UAdd) else -val
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.FloorDiv)):
            lv, rv = _ev(node.left), _ev(node.right)
            if isinstance(node.op, ast.Add):
                return lv + rv
            if isinstance(node.op, ast.Sub):
                return lv - rv
            if isinstance(node.op, ast.Mult):
                return lv * rv
            return lv // rv
        raise HanSeulError(f"인덱스 수식에서 지원하지 않는 구문입니다: {expr!r}")

    return _ev(tree)


def resolve_target_id(
    token: str,
    prog: ProgramV3,
    slot_env: Optional[dict[str, int]],
    loop_vars: dict[str, int],
) -> int:
    """Resolve a consonant, `qN`, `reg[expr]`, or `grid[r, c]` into a global qubit ID."""
    t = token.strip()
    if slot_env and t in slot_env:
        return slot_env[t]
    if t in CONSONANT_TO_QUBIT:
        return CONSONANT_TO_QUBIT[t]
    qm = _QID_RE.match(t)
    if qm:
        return int(qm.group(1))
    m2 = _REF_2D_RE.match(t)
    if m2:
        name, r_expr, c_expr = m2.groups()
        grid = prog.grids.get(name)
        if grid is None:
            raise HanSeulError(f"선언되지 않은 2D 격자입니다: {name!r}")
        r = eval_int_expr(r_expr, loop_vars)
        c = eval_int_expr(c_expr, loop_vars)
        if not (0 <= r < grid.rows and 0 <= c < grid.cols):
            raise HanSeulError(f"격자 범위 초과: {name}[{r}, {c}] (크기 {grid.rows}x{grid.cols})")
        return grid.offset + r * grid.cols + c
    m1 = _REF_1D_RE.match(t)
    if m1:
        name, i_expr = m1.groups()
        reg = prog.regs.get(name)
        if reg is None:
            raise HanSeulError(f"선언되지 않은 1D 레지스터입니다: {name!r}")
        idx = eval_int_expr(i_expr, loop_vars)
        if not (0 <= idx < reg.size):
            raise HanSeulError(f"레지스터 범위 초과: {name}[{idx}] (크기 {reg.size})")
        return reg.offset + idx
    raise HanSeulError(f"해석할 수 없는 큐비트 참조입니다: {token!r}")
