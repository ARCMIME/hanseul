"""Safe angle expression evaluation and top-level token splitting for HanSeul."""

from __future__ import annotations

import ast
import math

from .spec import HanSeulError


def eval_angle(expr: str) -> float:
    """Safely evaluate angle expressions like 'pi/4', '-3*π/8', '0.73'."""
    cleaned = expr.strip().replace("π", "pi")
    try:
        tree = ast.parse(cleaned, mode="eval")
    except SyntaxError as exc:
        raise HanSeulError(f"올바르지 않은 회전 각도 수식입니다: {expr!r}") from exc

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.Name) and node.id in {"pi", "tau", "e"}:
            return float(getattr(math, node.id))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            val = _eval(node.operand)
            return val if isinstance(node.op, ast.UAdd) else -val
        if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
        ):
            lval, rval = _eval(node.left), _eval(node.right)
            if isinstance(node.op, ast.Add):
                return lval + rval
            if isinstance(node.op, ast.Sub):
                return lval - rval
            if isinstance(node.op, ast.Mult):
                return lval * rval
            if isinstance(node.op, ast.Div):
                return lval / rval
            if isinstance(node.op, ast.Pow):
                return lval ** rval
        raise HanSeulError(f"각도 수식에서 허용되지 않는 구문입니다: {expr!r}")

    return _eval(tree)


def split_top_level(text: str, sep: str) -> list[str]:
    """Split text by sep while ignoring separators inside parentheses."""
    parts: list[str] = []
    buf: list[str] = []
    depth = 0
    i = 0
    n = len(text)
    slen = len(sep)
    while i < n:
        ch = text[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if depth == 0 and text[i : i + slen] == sep:
            part = "".join(buf).strip()
            if part:
                parts.append(part)
            buf = []
            i += slen
            continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts
