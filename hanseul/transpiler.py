"""HanSeul v0.2 transpilers: OpenQASM 3.0 and Qiskit Python code generation."""

from __future__ import annotations

import math

from .spec import (
    ControlledGateOp,
    IfOp,
    MeasureOp,
    Op,
    Program,
    ResetOp,
    SingleGateOp,
)


def _fmt_angle(angle: float) -> str:
    """Format radian angles cleanly (recognizing common rational multiples of pi)."""
    ratio = angle / math.pi
    for denom in (1, 2, 3, 4, 6, 8):
        numer = round(ratio * denom)
        if abs(ratio - numer / denom) < 1e-12:
            if numer == 0:
                return "0"
            sign = "-" if numer < 0 else ""
            an = abs(numer)
            if denom == 1:
                return f"{sign}pi" if an == 1 else f"{sign}{an}*pi"
            return f"{sign}pi/{denom}" if an == 1 else f"{sign}{an}*pi/{denom}"
    return f"{angle:.8g}"


def _qasm3_op(op: Op, indent: str = "") -> list[str]:
    if isinstance(op, SingleGateOp):
        g = op.gate.lower()
        if op.angle is not None:
            return [f"{indent}{g}({_fmt_angle(op.angle)}) q[{op.target}];"]
        return [f"{indent}{g} q[{op.target}];"]

    if isinstance(op, ControlledGateOp):
        n_ctrl = len(op.controls)
        qargs = ", ".join(f"q[{c}]" for c in op.controls) + f", q[{op.target}]"
        if op.gate == "X" and n_ctrl == 1:
            return [f"{indent}cx {qargs};"]
        if op.gate == "X" and n_ctrl == 2:
            return [f"{indent}ccx {qargs};"]
        if op.gate == "Z" and n_ctrl == 1:
            return [f"{indent}cz {qargs};"]
        g = op.gate.lower()
        mod = "ctrl @ " if n_ctrl == 1 else f"ctrl({n_ctrl}) @ "
        if op.angle is not None:
            return [f"{indent}{mod}{g}({_fmt_angle(op.angle)}) {qargs};"]
        return [f"{indent}{mod}{g} {qargs};"]

    if isinstance(op, MeasureOp):
        return [f"{indent}c[{op.cbit}] = measure q[{op.qubit}];"]

    if isinstance(op, ResetOp):
        return [f"{indent}reset q[{op.qubit}];"]

    if isinstance(op, IfOp):
        cond_val = "true" if op.expected else "false"
        lines = [f"{indent}if (c[{op.cbit}] == {cond_val}) {{"]
        for sub in op.body:
            lines.extend(_qasm3_op(sub, indent + "    "))
        lines.append(f"{indent}}}")
        return lines

    raise TypeError(f"Unsupported IR op: {op!r}")


def transpile_qasm3(program: Program) -> str:
    """Transpile a HanSeul Program IR into OpenQASM 3.0 source code."""
    lines = [
        "OPENQASM 3.0;",
        'include "stdgates.inc";',
    ]
    if program.num_qubits > 0:
        lines.append(f"qubit[{program.num_qubits}] q;")
    if program.num_cbits > 0:
        lines.append(f"bit[{program.num_cbits}] c;")
    lines.append("")
    for op in program.ops:
        lines.extend(_qasm3_op(op))
    return "\n".join(lines) + "\n"


def _qiskit_angle(angle: float) -> str:
    return _fmt_angle(angle).replace("pi", "np.pi")


def _qiskit_op(op: Op, indent: str = "") -> list[str]:
    if isinstance(op, SingleGateOp):
        g = op.gate.lower()
        if op.angle is not None:
            return [f"{indent}qc.{g}({_qiskit_angle(op.angle)}, {op.target})"]
        return [f"{indent}qc.{g}({op.target})"]

    if isinstance(op, ControlledGateOp):
        n_ctrl = len(op.controls)
        if op.gate == "X" and n_ctrl == 1:
            return [f"{indent}qc.cx({op.controls[0]}, {op.target})"]
        if op.gate == "X" and n_ctrl == 2:
            return [f"{indent}qc.ccx({op.controls[0]}, {op.controls[1]}, {op.target})"]
        if op.gate == "X" and n_ctrl > 2:
            return [f"{indent}qc.mcx({list(op.controls)}, {op.target})"]
        if op.gate == "Z" and n_ctrl == 1:
            return [f"{indent}qc.cz({op.controls[0]}, {op.target})"]
        if op.gate == "H" and n_ctrl == 1:
            return [f"{indent}qc.ch({op.controls[0]}, {op.target})"]
        if op.gate in {"RX", "RY", "RZ"} and n_ctrl == 1 and op.angle is not None:
            return [f"{indent}qc.c{op.gate.lower()}({_qiskit_angle(op.angle)}, {op.controls[0]}, {op.target})"]
        # Generic multi-controlled gate via standard Gate.control(n)
        gate_cls = {
            "Y": "YGate()",
            "Z": "ZGate()",
            "H": "HGate()",
            "S": "SGate()",
            "SDG": "SdgGate()",
            "T": "TGate()",
            "TDG": "TdgGate()",
            "RX": f"RXGate({_qiskit_angle(op.angle or 0.0)})",
            "RY": f"RYGate({_qiskit_angle(op.angle or 0.0)})",
            "RZ": f"RZGate({_qiskit_angle(op.angle or 0.0)})",
        }[op.gate]
        qlist = list(op.controls) + [op.target]
        return [f"{indent}qc.append({gate_cls}.control({n_ctrl}), {qlist})"]

    if isinstance(op, MeasureOp):
        return [f"{indent}qc.measure({op.qubit}, {op.cbit})"]

    if isinstance(op, ResetOp):
        return [f"{indent}qc.reset({op.qubit})"]

    if isinstance(op, IfOp):
        lines = [f"{indent}with qc.if_test((qc.clbits[{op.cbit}], {op.expected})):"]
        for sub in op.body:
            lines.extend(_qiskit_op(sub, indent + "    "))
        return lines

    raise TypeError(f"Unsupported IR op: {op!r}")


def transpile_qiskit(program: Program) -> str:
    """Transpile a HanSeul Program IR into runnable Qiskit 1.x/2.x Python code."""
    lines = [
        "import numpy as np",
        "from qiskit import QuantumCircuit",
        "from qiskit.circuit.library import (",
        "    HGate, RXGate, RYGate, RZGate, SdgGate, SGate, TdgGate, TGate, YGate, ZGate,",
        ")",
        "",
        f"qc = QuantumCircuit({program.num_qubits}, {program.num_cbits})",
    ]
    for op in program.ops:
        lines.extend(_qiskit_op(op))
    lines.append("")
    lines.append("print(qc.draw())")
    return "\n".join(lines) + "\n"
