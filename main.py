"""CLI entry point for Lab 05 JFET Analyzer.

Examples:
  python main.py transfer --idss 8 --vp -4
  python main.py self-bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
  python main.py self-bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
  python main.py demo
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.jfet_model import format_transfer_table, shockley_id, transfer_curve
from src.self_bias import format_qpoint, solve_self_bias


def cmd_transfer(args: argparse.Namespace) -> int:
    points = transfer_curve(args.idss, args.vp, step_v=args.step)
    print(f"Transfer Characteristic (N-channel JFET)")
    print(f"Inputs: IDSS={args.idss} mA, VP={args.vp} V, step={args.step} V")
    print()
    print(format_transfer_table(points))

    # also show J1/J2/J3 style spot checks
    for vgs in [0.0, args.vp, -2.0]:
        r = shockley_id(args.idss, args.vp, vgs)
        label = {0.0: "J1 check", args.vp: "J2 check", -2.0: "J3 check"}.get(vgs, "check")
        print(f"\n{label}: VGS={vgs:g} V -> ID={r.id_ma:.4f} mA ({r.status})")

    if args.plot:
        plot_transfer(points, args.idss, args.vp, Path(args.out))
    return 0


def plot_transfer(points, idss_ma: float, vp_v: float, out_path: Path) -> None:
    import matplotlib.pyplot as plt

    xs = [p.vgs_v for p in points]
    ys = [p.id_ma for p in points]
    plt.figure(figsize=(7, 4.5))
    plt.plot(xs, ys, marker="o", linewidth=1.8, markersize=3.5, label="Shockley curve")
    plt.title(f"JFET Transfer Characteristic (IDSS={idss_ma:g} mA, VP={vp_v:g} V)")
    plt.xlabel("VGS (V)")
    plt.ylabel("ID (mA)")
    plt.grid(True, alpha=0.3)
    plt.axvline(vp_v, color="gray", linestyle="--", linewidth=1, label=f"VP = {vp_v:g} V")
    plt.axhline(idss_ma, color="gray", linestyle=":", linewidth=1, label=f"IDSS = {idss_ma:g} mA")
    plt.legend()
    plt.tight_layout()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out_path, dpi=150)
    plt.close()
    print(f"\nSaved plot: {out_path}")


def cmd_self_bias(args: argparse.Namespace) -> int:
    result = solve_self_bias(args.vdd, args.rd, args.rs, args.idss, args.vp)
    print(format_qpoint(result, vdd_v=args.vdd, rd_kohm=args.rd, rs_kohm=args.rs, idss_ma=args.idss, vp_v=args.vp))

    # Show manual-check helper values
    if result.status != "invalid":
        print("\nManual check helpers:")
        print(f"  VGS = -ID*RS = -({result.idq_ma:.4f} mA)*({args.rs} kOhm) = {(-result.idq_ma*args.rs):.4f} V")
        print(f"  VDS = VDD - ID*(RD+RS) = {args.vdd} - ({result.idq_ma:.4f})*({args.rd + args.rs}) = {result.vdsq_v:.4f} V")
        print(f"  Shockley ID = IDSS*(1-VGS/VP)^2 = {args.idss}*(1-({result.vgsq_v:.4f}/{args.vp}))^2 = {args.idss * (1 - (result.vgsq_v/args.vp))**2:.4f} mA")
    return 0


def cmd_demo(_: argparse.Namespace) -> int:
    # Runs the key lab cases and saves the plot.
    print("=== DEMO: Transfer (IDSS=8 mA, VP=-4 V) ===")
    points = transfer_curve(8.0, -4.0, step_v=0.5)
    print(format_transfer_table(points))
    for vgs, name in [(0.0, "J1"), (-4.0, "J2"), (-2.0, "J3")]:
        r = shockley_id(8.0, -4.0, vgs)
        print(f"{name}: VGS={vgs:g} V -> ID={r.id_ma:.4f} mA ({r.status})")
    plot_transfer(transfer_curve(8.0, -4.0, step_v=0.1), 8.0, -4.0, Path("outputs/transfer_curve.png"))

    print("\n=== DEMO: Self-bias J4 (VDD=15V, RD=2k, RS=1k) ===")
    r4 = solve_self_bias(15.0, 2.0, 1.0, 8.0, -4.0)
    print(format_qpoint(r4, vdd_v=15.0, rd_kohm=2.0, rs_kohm=1.0, idss_ma=8.0, vp_v=-4.0))

    print("\n=== DEMO: Self-bias J5 (VDD=6V, RD=2k, RS=1k) ===")
    r5 = solve_self_bias(6.0, 2.0, 1.0, 8.0, -4.0)
    print(format_qpoint(r5, vdd_v=6.0, rd_kohm=2.0, rs_kohm=1.0, idss_ma=8.0, vp_v=-4.0))

    print("\n=== DEMO: Invalid input J6 (VP >= 0) ===")
    try:
        solve_self_bias(15.0, 2.0, 1.0, 8.0, 4.0)
    except ValueError as e:
        print(f"Rejected as expected: {e}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="N-channel JFET Transfer + Self-Bias analyzer (Lab 05)")
    sub = p.add_subparsers(dest="command", required=True)

    t = sub.add_parser("transfer", help="Compute/plot transfer characteristic")
    t.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    t.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative for N-channel")
    t.add_argument("--step", type=float, default=0.1, help="VGS step in V (default 0.1)")
    t.add_argument("--out", default="outputs/transfer_curve.png", help="Output plot path")
    t.add_argument("--no-plot", dest="plot", action="store_false", help="Do not save plot")
    t.set_defaults(plot=True, func=cmd_transfer)

    s = sub.add_parser("self-bias", help="Solve self-bias Q-point")
    s.add_argument("--vdd", type=float, required=True, help="VDD in V")
    s.add_argument("--rd", type=float, required=True, help="RD in kOhm")
    s.add_argument("--rs", type=float, required=True, help="RS in kOhm")
    s.add_argument("--idss", type=float, required=True, help="IDSS in mA")
    s.add_argument("--vp", type=float, required=True, help="VP (VGS(off)) in V, negative")
    s.set_defaults(func=cmd_self_bias)

    d = sub.add_parser("demo", help="Run lab demo cases (J1-J6) and save plot")
    d.set_defaults(func=cmd_demo)

    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
