"""Command-line interface for HanSeul v0.3 (Virtual QASM3 + Google Stim)."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from .parser import parse_v3
from .stim_backend import run_stim
from .virtual import analyze_virtual, transpile_qasm3_virtual


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="한슬 (HanSeul) v0.3 대규모 가상 변환기 & Google Stim 실행기")
    ap.add_argument("source", help=".hs 파일 경로 또는 --inline 한슬 코드")
    ap.add_argument("--inline", action="store_true", help="source를 직접 한슬 코드 문자열로 해석")
    ap.add_argument("--qasm", action="store_true", help="구조화된 가상 OpenQASM 3.0 출력")
    ap.add_argument("--stim", action="store_true", help="Google Stim 백엔드 컴파일 & 샘플링 실행")
    ap.add_argument("--mode", choices=["auto", "tableau", "flip"], default="auto", help="Stim 시뮬레이터 모드")
    ap.add_argument("--shots", type=int, default=64, help="Stim 샘플링 샷 수")
    ap.add_argument("--seed", type=int, default=42, help="난수 시드")
    ap.add_argument("--save-stim", type=str, default=None, help="생성된 .stim 회로 파일 저장 경로")
    args = ap.parse_args(argv)

    text = args.source if args.inline else Path(args.source).read_text(encoding="utf-8")
    prog = parse_v3(text)
    stats = analyze_virtual(prog)

    print("=== [한슬 v0.3 가상 정적 분석 리포트] ===")
    print(f"총 물리 큐비트     : {stats.total_qubits:,}")
    print(f"총 양자 연산 수    : {stats.total_ops:,} (단일 {stats.total_single_gates:,}, 2Q {stats.total_two_qubit_gates:,}, 다중 {stats.total_multi_ctrl_gates:,})")
    print(f"관측 / 리셋 / 노이즈: {stats.total_measurements:,} / {stats.total_resets:,} / {stats.total_noise_ops:,}")
    print(f"클리포드(Stim) 호환 : {'예' if stats.clifford_compatible else '아니오'}")
    if stats.non_clifford_reasons:
        print(f"비클리포드 요소    : {', '.join(stats.non_clifford_reasons)}")
    print(f"권장 실행 백엔드   : {stats.recommended_backend}")

    if args.qasm or not args.stim:
        print("\n=== [가상 OpenQASM 3.0 (루프 보존)] ===")
        print(transpile_qasm3_virtual(prog))

    if args.stim:
        res = run_stim(prog, shots=args.shots, mode=args.mode, seed=args.seed)
        print(f"\n=== [Google Stim 실행 결과 (모드: {res.mode})] ===")
        print(f"컴파일 시간   : {res.compile_sec:.4f}s")
        print(f"샘플링 시간   : {res.sample_sec:.4f}s ({res.shots} shots x {res.num_measurements:,} measurements)")
        if res.num_measurements > 0:
            ones_rate = float(np.mean(res.samples)) * 100.0
            print(f"전체 관측 1비율: {ones_rate:.4f}% (총 {int(np.sum(res.samples)):,} / {res.samples.size:,})")
            if res.num_measurements <= 32:
                unique, cnts = np.unique(res.samples.astype(np.uint8), axis=0, return_counts=True)
                order = np.argsort(-cnts)[:8]
                print("상위 비트열 분포:")
                for idx in order:
                    bits = "".join(str(int(b)) for b in unique[idx])
                    c = int(cnts[idx])
                    print(f"  |{bits}> : {c:5d} ({100.0 * c / res.shots:6.2f}%)")
        if args.save_stim:
            Path(args.save_stim).write_text(str(res.stim_circuit), encoding="utf-8")
            print(f"Stim 회로 저장 완료: {args.save_stim}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
