"""JFET transfer characteristic model (N-channel, Shockley equation).

Units convention (used consistently across the project):
- current: mA
- voltage: V
- resistance: kOhm
(mA * kOhm = V)
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TransferResult:
    vgs_v: float
    id_ma: float
    status: str  # valid | cutoff | invalid
    message: str = ""


def validate_jfet_params(idss_ma: float, vp_v: float) -> None:
    """Validate JFET device parameters for this lab's N-channel model."""
    if idss_ma <= 0:
        raise ValueError("IDSS must be > 0 mA")
    if vp_v >= 0:
        raise ValueError("VP (VGS(off)) must be < 0 V for an N-channel JFET in this lab")


def shockley_id(idss_ma: float, vp_v: float, vgs_v: float) -> TransferResult:
    """Compute drain current using Shockley equation.

    ID = IDSS * (1 - VGS/VP)^2 for VP <= VGS <= 0
    ID ~= 0 for VGS <= VP (cutoff)
    VGS > 0 is outside this lab's model scope.
    """
    validate_jfet_params(idss_ma, vp_v)

    if vgs_v > 0:
        return TransferResult(
            vgs_v=vgs_v,
            id_ma=float("nan"),
            status="invalid",
            message="VGS > 0 V is outside this lab scope (do not apply Shockley equation).",
        )

    if vgs_v <= vp_v:
        return TransferResult(
            vgs_v=vgs_v,
            id_ma=0.0,
            status="cutoff",
            message="Cutoff region (VGS <= VP): ID is approximately 0 mA.",
        )

    # Valid Shockley region: VP < VGS <= 0
    id_ma = idss_ma * (1 - (vgs_v / vp_v)) ** 2
    return TransferResult(vgs_v=vgs_v, id_ma=id_ma, status="valid", message="Valid Shockley region.")


def transfer_curve(
    idss_ma: float,
    vp_v: float,
    vgs_start_v: float | None = None,
    vgs_stop_v: float = 0.0,
    step_v: float = 0.1,
) -> list[TransferResult]:
    """Generate transfer-curve points from vgs_start to vgs_stop (inclusive-ish)."""
    validate_jfet_params(idss_ma, vp_v)
    if step_v <= 0:
        raise ValueError("step_v must be > 0")

    start = vp_v if vgs_start_v is None else vgs_start_v
    if start > vgs_stop_v:
        raise ValueError("vgs_start must be <= vgs_stop")

    points: list[TransferResult] = []
    # Use index-based loop to avoid floating-point drift.
    n_steps = int(round((vgs_stop_v - start) / step_v))
    for i in range(n_steps + 1):
        vgs = start + i * step_v
        # Clamp tiny floating error around 0
        if abs(vgs) < 1e-12:
            vgs = 0.0
        # Do not go past stop due to rounding
        if vgs > vgs_stop_v + 1e-9:
            break
        points.append(shockley_id(idss_ma, vp_v, vgs))

    # Ensure exact stop point is included
    if not points or abs(points[-1].vgs_v - vgs_stop_v) > 1e-9:
        points.append(shockley_id(idss_ma, vp_v, vgs_stop_v))
    return points


def format_transfer_table(points: list[TransferResult]) -> str:
    lines = ["VGS (V)    ID (mA)    Status"]
    lines.append("-" * 34)
    for p in points:
        id_text = f"{p.id_ma:8.4f}" if p.status != "invalid" else "   nan  "
        lines.append(f"{p.vgs_v:7.2f}    {id_text}    {p.status}")
    return "\n".join(lines)
