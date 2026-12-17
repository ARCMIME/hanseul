"""HanSeul v0.3 indentation-aware parser (macros + v0.2 syllable kernels)."""

from __future__ import annotations

import re

from hanseul.spec import (
    CONSONANT_TO_QUBIT,
    PARAMETERIZED_GATES,
    VOWEL_TO_GATE,
    HanSeulError,
    decompose_syllable,
)
from .index_expr import split_top_level_v3
from .ir import (
    NOISE_TO_STIM,
    CallStmt,
    GridDecl,
    LoopStmt,
    ModuleDefV3,
    NoiseStmt,
    ProgramV3,
    RegDecl,
    StmtV3,
    SyllableStmt,
)

_REG_RE = re.compile(r"^레지스터\s+([가-힣a-zA-Z_][\w가-힣]*)\s*\[\s*(\d+)\s*\]\s*$")
_GRID_RE = re.compile(r"^격자\s+([가-힣a-zA-Z_][\w가-힣]*)\s*\[\s*(\d+)\s*,\s*(\d+)\s*\]\s*$")
_MOD_RE = re.compile(r"^모듈\s+([가-힣a-zA-Z_][\w가-힣]*)\s*\(([^)]+)\)\s*:\s*$")
_LOOP_RE = re.compile(r"^반복\s+([가-힣a-zA-Z_][\w가-힣]*)\s*=\s*(-?\d+)\s*\.\.\s*(-?\d+)\s*:\s*$")
_NOISE_RE = re.compile(r"^(노이즈(?:2|X|Y|Z)?)\s*\(\s*([^)]+)\s*\)\s+(.+)$")
_CALL_RE = re.compile(r"^@([가-힣a-zA-Z_][\w가-힣]*)\s*\(([^)]+)\)\s*$")
_CTRL_RE = re.compile(r"^([ㄱ-ㅎ]+):(.+)$")
_SYL_RE = re.compile(r"^([가-힣])(?:\(([^)]+)\))?$")


def _validate_syllable(token: str, controls: tuple[str, ...]) -> None:
    m = _SYL_RE.match(token)
    if not m:
        raise HanSeulError(f"유효하지 않은 한슬 음절입니다: {token!r}")
    syl, angle = m.groups()
    cho, jung, jong = decompose_syllable(syl)
    if cho not in CONSONANT_TO_QUBIT:
        raise HanSeulError(f"초성 '{cho}'(음절 '{syl}')은 큐비트 슬롯으로 쓸 수 없습니다.")
    if jung not in VOWEL_TO_GATE:
        raise HanSeulError(f"중성 '{jung}'(음절 '{syl}')은 정의되지 않은 게이트입니다.")
    gate = VOWEL_TO_GATE[jung]
    if gate in PARAMETERIZED_GATES and not angle:
        raise HanSeulError(f"회전 게이트 '{syl}'({gate})에는 각도 파라미터가 필요합니다.")
    if gate not in PARAMETERIZED_GATES and angle:
        raise HanSeulError(f"고정 게이트 '{syl}'({gate})에는 각도 파라미터를 붙일 수 없습니다.")
    if controls:
        if cho in controls:
            raise HanSeulError(f"제어 큐비트와 대상 큐비트가 중복됩니다: {token!r}")
        if jong != "":
            raise HanSeulError(f"다중 제어 대상 음절에는 종성을 붙일 수 없습니다: {token!r}")
        return
    if jong not in ("", "ㅇ") and jong not in CONSONANT_TO_QUBIT:
        raise HanSeulError(f"종성 '{jong}'(음절 '{syl}')은 유효한 타깃 큐비트가 아닙니다.")
    if jong == cho:
        raise HanSeulError(f"자기 자신과의 CNOT 얽힘은 불가능합니다: '{syl}'")


def _parse_inline_stmts(line: str) -> list[StmtV3]:
    nm = _NOISE_RE.match(line)
    if nm:
        kw, p_str, tgt_str = nm.groups()
        stim_name, arity = NOISE_TO_STIM[kw]
        try:
            prob = float(p_str.strip())
        except ValueError as exc:
            raise HanSeulError(f"올바르지 않은 노이즈 확률입니다: {p_str!r}") from exc
        if not (0.0 <= prob <= 1.0):
            raise HanSeulError(f"노이즈 확률은 0.0~1.0 범위여야 합니다: {prob}")
        targets = tuple(t for t in split_top_level_v3(tgt_str, ",") if t)
        if len(targets) != arity:
            raise HanSeulError(f"'{kw}'는 정확히 {arity}개의 대상 큐비트가 필요합니다: {line!r}")
        return [NoiseStmt(kind=stim_name, prob=prob, targets=targets, source=line)]

    out: list[StmtV3] = []
    for step in split_top_level_v3(line, "->"):
        for atom in split_top_level_v3(step, ","):
            if not atom:
                continue
            cm = _CALL_RE.match(atom)
            if cm:
                mname, arg_str = cm.groups()
                args = tuple(a for a in split_top_level_v3(arg_str, ",") if a)
                out.append(CallStmt(module_name=mname, args=args, source=atom))
                continue
            ctm = _CTRL_RE.match(atom)
            if ctm:
                ctrls = tuple(ctm.group(1))
                for c in ctrls:
                    if c not in CONSONANT_TO_QUBIT:
                        raise HanSeulError(f"제어 자음 '{c}'은 유효하지 않습니다.")
                if len(set(ctrls)) != len(ctrls):
                    raise HanSeulError(f"제어 큐비트가 중복되었습니다: {atom!r}")
                tgt = ctm.group(2).strip()
                _validate_syllable(tgt, ctrls)
                out.append(SyllableStmt(token=tgt, controls=ctrls))
                continue
            _validate_syllable(atom, ())
            out.append(SyllableStmt(token=atom))
    return out


def _clean_lines(source: str) -> list[tuple[int, str]]:
    cleaned: list[tuple[int, str]] = []
    for raw in source.splitlines():
        no_comment = raw.split("#", 1)[0].rstrip()
        if not no_comment.strip():
            continue
        indent = len(no_comment) - len(no_comment.lstrip(" \t"))
        cleaned.append((indent, no_comment.strip()))
    return cleaned


def _parse_block(lines: list[tuple[int, str]], idx: int, base_indent: int) -> tuple[list[StmtV3], int]:
    stmts: list[StmtV3] = []
    n = len(lines)
    while idx < n:
        indent, text = lines[idx]
        if indent < base_indent:
            break
        if indent > base_indent:
            raise HanSeulError(f"예상치 못한 들여쓰기입니다: {text!r}")
        if base_indent == 0 and (_REG_RE.match(text) or _GRID_RE.match(text) or _MOD_RE.match(text)):
            break
        lm = _LOOP_RE.match(text)
        if lm:
            var, s_str, e_str = lm.groups()
            idx += 1
            if idx >= n or lines[idx][0] <= indent:
                raise HanSeulError(f"반복문 '{text}'의 본문이 비어 있습니다.")
            body, idx = _parse_block(lines, idx, lines[idx][0])
            stmts.append(LoopStmt(var=var, start=int(s_str), end=int(e_str), body=tuple(body)))
            continue
        stmts.extend(_parse_inline_stmts(text))
        idx += 1
    return stmts, idx


def parse_v3(source: str) -> ProgramV3:
    """Parse a HanSeul v0.3 program into a compact hierarchical IR."""
    lines = _clean_lines(source)
    regs: dict[str, RegDecl] = {}
    grids: dict[str, GridDecl] = {}
    modules: dict[str, ModuleDefV3] = {}
    body: list[StmtV3] = []
    next_offset = 0

    idx, n = 0, len(lines)
    while idx < n:
        indent, text = lines[idx]
        if indent != 0:
            raise HanSeulError(f"최상위 구문 들여쓰기 오류: {text!r}")
        rm = _REG_RE.match(text)
        if rm:
            name, sz = rm.group(1), int(rm.group(2))
            if sz <= 0 or name in regs or name in grids:
                raise HanSeulError(f"유효하지 않거나 중복된 레지스터 선언입니다: {text!r}")
            regs[name] = RegDecl(name=name, size=sz, offset=next_offset)
            next_offset += sz
            idx += 1
            continue
        gm = _GRID_RE.match(text)
        if gm:
            name, r, c = gm.group(1), int(gm.group(2)), int(gm.group(3))
            if r <= 0 or c <= 0 or name in regs or name in grids:
                raise HanSeulError(f"유효하지 않거나 중복된 격자 선언입니다: {text!r}")
            grids[name] = GridDecl(name=name, rows=r, cols=c, offset=next_offset)
            next_offset += r * c
            idx += 1
            continue
        mm = _MOD_RE.match(text)
        if mm:
            mname, p_str = mm.groups()
            params = tuple(p.strip() for p in p_str.split(",") if p.strip())
            for p in params:
                if p not in CONSONANT_TO_QUBIT:
                    raise HanSeulError(f"모듈 매개변수 '{p}'는 유효한 큐비트 자음이 아닙니다.")
            idx += 1
            if idx >= n or lines[idx][0] == 0:
                raise HanSeulError(f"모듈 '{mname}'의 본문이 비어 있습니다.")
            mbody, idx = _parse_block(lines, idx, lines[idx][0])
            modules[mname] = ModuleDefV3(name=mname, params=params, body=tuple(mbody))
            continue
        block, idx = _parse_block(lines, idx, 0)
        body.extend(block)

    max_bare = -1
    if next_offset == 0:
        def _scan(stmts: tuple[StmtV3, ...] | list[StmtV3]) -> None:
            nonlocal max_bare
            for st in stmts:
                if isinstance(st, SyllableStmt):
                    cho, _, jong = decompose_syllable(st.token[0])
                    max_bare = max(max_bare, CONSONANT_TO_QUBIT[cho])
                    for c in st.controls:
                        max_bare = max(max_bare, CONSONANT_TO_QUBIT[c])
                    if jong in CONSONANT_TO_QUBIT:
                        max_bare = max(max_bare, CONSONANT_TO_QUBIT[jong])
                elif isinstance(st, LoopStmt):
                    _scan(st.body)
        _scan(body)

    total_qubits = next_offset if next_offset > 0 else (max_bare + 1)
    return ProgramV3(regs=regs, grids=grids, modules=modules, body=tuple(body), total_qubits=total_qubits)
