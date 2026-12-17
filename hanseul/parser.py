"""HanSeul v0.2 parser: syllables, controlled gates, feed-forward, and modules."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .expr import eval_angle, split_top_level
from .spec import (
    CONSONANT_TO_QUBIT,
    MEASURE_JONGSEONG,
    PARAMETERIZED_GATES,
    VOWEL_TO_GATE,
    ControlledGateOp,
    HanSeulError,
    IfOp,
    MeasureOp,
    Op,
    Program,
    ResetOp,
    SingleGateOp,
    decompose_syllable,
    is_hangul_syllable,
)

_MODULE_HEADER_RE = re.compile(r"^모듈\s+([가-힣a-zA-Z_][\w가-힣]*)\s*\(([^)]+)\)\s*:\s*$")
_CALL_RE = re.compile(r"^@([가-힣a-zA-Z_][\w가-힣]*)\s*\(([^)]+)\)$")
_IF_RE = re.compile(r"^(!?)([가-힣ㄱ-ㅎ])이면\s+(.+)$")
_CTRL_RE = re.compile(r"^([ㄱ-ㅎ]+):(.+)$")
_SYLLABLE_RE = re.compile(r"^([가-힣])(?:\(([^)]+)\))?$")
_QINDEX_RE = re.compile(r"^q(\d+)$")


@dataclass
class _ModuleDef:
    name: str
    params: list[str]
    body_lines: list[str]


def _resolve_qubit(token: str, env: Optional[dict[str, int]]) -> int:
    tok = token.strip()
    if env is not None and tok in env:
        return env[tok]
    if tok in CONSONANT_TO_QUBIT:
        return CONSONANT_TO_QUBIT[tok]
    qm = _QINDEX_RE.match(tok)
    if qm:
        return int(qm.group(1))
    raise HanSeulError(f"알 수 없는 큐비트 식별자입니다: {tok!r}")


def _parse_syllable(
    token: str,
    env: Optional[dict[str, int]],
    controls: tuple[int, ...] = (),
) -> list[Op]:
    m = _SYLLABLE_RE.match(token)
    if not m:
        raise HanSeulError(f"해석할 수 없는 한슬 연산입니다: {token!r}")

    syl, angle_expr = m.group(1), m.group(2)
    cho, jung, jong = decompose_syllable(syl)

    if cho not in CONSONANT_TO_QUBIT:
        raise HanSeulError(
            f"초성 '{cho}'(음절 '{syl}')은 큐비트 슬롯으로 사용할 수 없습니다. "
            f"(허용: {', '.join(CONSONANT_TO_QUBIT)})"
        )
    if jung not in VOWEL_TO_GATE:
        raise HanSeulError(f"중성 '{jung}'(음절 '{syl}')은 정의되지 않은 게이트 모음입니다.")

    qubit = _resolve_qubit(cho, env)
    gate = VOWEL_TO_GATE[jung]
    angle: Optional[float] = None

    if gate in PARAMETERIZED_GATES:
        if angle_expr is None:
            raise HanSeulError(f"회전 게이트 '{syl}'({gate})에는 각도 파라미터가 필요합니다. 예: {syl}(pi/2)")
        angle = eval_angle(angle_expr)
    elif angle_expr is not None:
        raise HanSeulError(f"고정 게이트 '{syl}'({gate})에는 각도 파라미터를 붙일 수 없습니다.")

    ops: list[Op] = []

    if controls:
        if qubit in controls:
            raise HanSeulError(f"제어 큐비트와 대상 큐비트가 중복됩니다: {token!r}")
        if jong != "":
            raise HanSeulError(f"다중 제어 구문('{token}')의 대상 음절에는 종성을 붙일 수 없습니다.")
        if gate in {"I", "RESET"}:
            raise HanSeulError(f"다중 제어 구문에서는 '{gate}' 연산을 적용할 수 없습니다.")
        if gate == "HZ":
            ops.append(ControlledGateOp("H", controls, qubit, source=token))
            ops.append(ControlledGateOp("Z", controls, qubit, source=token))
        else:
            ops.append(ControlledGateOp(gate, controls, qubit, angle=angle, source=token))
        return ops

    # Step 1: single-qubit gate from Jungseong
    if gate == "RESET":
        ops.append(ResetOp(qubit, source=syl))
    elif gate == "HZ":
        ops.append(SingleGateOp("H", qubit, source=syl))
        ops.append(SingleGateOp("Z", qubit, source=syl))
    elif gate != "I":
        ops.append(SingleGateOp(gate, qubit, angle=angle, source=token))

    # Step 2: entanglement or measurement from Jongseong
    if jong == "":
        return ops
    if jong == MEASURE_JONGSEONG:
        ops.append(MeasureOp(qubit=qubit, cbit=qubit, source=syl))
        return ops
    if jong not in CONSONANT_TO_QUBIT:
        raise HanSeulError(f"종성 '{jong}'(음절 '{syl}')은 유효한 타깃 큐비트 또는 관측 기호('ㅇ')가 아닙니다.")

    target = _resolve_qubit(jong, env)
    if target == qubit:
        raise HanSeulError(
            f"자기 자신과의 CNOT 얽힘은 물리적으로 불가능합니다: '{syl}' (초성 '{cho}' == 종성 '{jong}')"
        )
    ops.append(ControlledGateOp("X", controls=(qubit,), target=target, source=syl))
    return ops


def _parse_condition_cbit(cond_ch: str, env: Optional[dict[str, int]]) -> int:
    if cond_ch in CONSONANT_TO_QUBIT:
        return _resolve_qubit(cond_ch, env)
    if is_hangul_syllable(cond_ch):
        cho, jung, jong = decompose_syllable(cond_ch)
        if jong != MEASURE_JONGSEONG or jung != "ㅣ":
            raise HanSeulError(
                f"조건식 대상 '{cond_ch}'은 순수 관측 표기(예: 깅, 닝) 또는 자음(ㄱ, ㄴ)이어야 합니다."
            )
        return _resolve_qubit(cho, env)
    raise HanSeulError(f"올바르지 않은 조건식 큐비트입니다: {cond_ch!r}")


def _parse_atom(
    atom: str,
    modules: dict[str, _ModuleDef],
    env: Optional[dict[str, int]],
    call_stack: tuple[str, ...],
) -> list[Op]:
    atom = atom.strip()
    if not atom:
        return []

    # Module invocation: @벨쌍(q0, q1)
    cm = _CALL_RE.match(atom)
    if cm:
        name = cm.group(1)
        raw_args = [a.strip() for a in cm.group(2).split(",") if a.strip()]
        if name not in modules:
            raise HanSeulError(f"정의되지 않은 모듈 호출입니다: '@{name}'")
        if name in call_stack:
            raise HanSeulError(f"모듈 재귀 호출은 지원되지 않습니다: '{name}'")
        mdef = modules[name]
        if len(raw_args) != len(mdef.params):
            raise HanSeulError(
                f"모듈 '{name}'은 {len(mdef.params)}개의 큐비트 인자가 필요하지만 {len(raw_args)}개가 전달되었습니다."
            )
        sub_env = {param: _resolve_qubit(arg, env) for param, arg in zip(mdef.params, raw_args)}
        return _parse_lines(mdef.body_lines, modules, sub_env, call_stack + (name,))

    # Classical feed-forward: 닝이면 드 / !닝이면 드
    im = _IF_RE.match(atom)
    if im:
        neg, cond_ch, body_expr = im.group(1), im.group(2), im.group(3)
        cbit = _parse_condition_cbit(cond_ch, env)
        expected = 0 if neg == "!" else 1
        body_ops: list[Op] = []
        for sub in split_top_level(body_expr, "->"):
            for par in split_top_level(sub, ","):
                body_ops.extend(_parse_atom(par, modules, env, call_stack))
        return [IfOp(cbit=cbit, expected=expected, body=tuple(body_ops), source=atom)]

    # Multi-control gate: ㄱ:너 / ㄱㄴ:드 / ㄱ:뇌(pi/2)
    ctrl_m = _CTRL_RE.match(atom)
    if ctrl_m:
        ctrl_chars, target_expr = ctrl_m.group(1), ctrl_m.group(2).strip()
        controls = tuple(_resolve_qubit(ch, env) for ch in ctrl_chars)
        if len(set(controls)) != len(controls):
            raise HanSeulError(f"제어 큐비트가 중복 지정되었습니다: {atom!r}")
        return _parse_syllable(target_expr, env, controls=controls)

    return _parse_syllable(atom, env)


def _parse_lines(
    lines: list[str],
    modules: dict[str, _ModuleDef],
    env: Optional[dict[str, int]],
    call_stack: tuple[str, ...],
) -> list[Op]:
    ops: list[Op] = []
    for raw in lines:
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        for step in split_top_level(line, "->"):
            for atom in split_top_level(step, ","):
                ops.extend(_parse_atom(atom, modules, env, call_stack))
    return ops


def parse(source: str) -> Program:
    """Parse HanSeul v0.2 source code into a validated Program IR."""
    modules: dict[str, _ModuleDef] = {}
    top_lines: list[str] = []
    lines = source.splitlines()
    i = 0

    while i < len(lines):
        raw = lines[i]
        stripped = raw.split("#", 1)[0].strip()
        hm = _MODULE_HEADER_RE.match(stripped)
        if hm:
            name = hm.group(1)
            params = [p.strip() for p in hm.group(2).split(",") if p.strip()]
            for p in params:
                if p not in CONSONANT_TO_QUBIT:
                    raise HanSeulError(f"모듈 '{name}'의 매개변수 '{p}'은 유효한 자음 슬롯이 아닙니다.")
            body: list[str] = []
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if nxt.strip() == "" or nxt.lstrip().startswith("#"):
                    i += 1
                    continue
                if nxt[0] in (" ", "\t"):
                    body.append(nxt.strip())
                    i += 1
                else:
                    break
            if not body:
                raise HanSeulError(f"모듈 '{name}'의 본문이 비어 있습니다.")
            modules[name] = _ModuleDef(name=name, params=params, body_lines=body)
            continue

        top_lines.append(raw)
        i += 1

    prog = Program(ops=_parse_lines(top_lines, modules, env=None, call_stack=()))
    prog.recompute_registers()
    return prog
