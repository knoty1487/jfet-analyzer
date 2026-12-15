"""Self-bias DC operating-point solver for N-channel JFET.

Units convention (used consistently across the project):
- current: mA
- voltage: V
- resistance: kOhm
(mA * kOhm = V)

Circuit (self-bias):
- VGS = -ID * RS   (gate grounded through RG, IG ~ 0)
- VDS = VDD - ID * (RD + RS)

Shockley (saturation/pinch-off model, N-channel, VP < 0):
- ID = IDSS * (1 - VGS/VP)^2, valid when VP <= VGS <= 0
- Saturation condition (idealized): VDS >= VGS - VP
"""

from __future__ import annotations

from dataclasses import dataclass
import math

from .jfet_model import validate_jfet_params


@dataclass
class QPointResult:
    idq_ma: float
    vgsq_v: float
    vdsq_v: float
    vs_v: float
    vd_v: float
    status: str  # valid | warning | invalid
    message: str
    region: str


def _solve_quadratic_id(idss_ma: float, vp_v: float, rs_kohm: float) -> list[float]:
    """Solve ID = IDSS*(1 - (-ID*RS)/VP)^2 => ID = IDSS*(1 + ID*RS/VP)^2.

    Returns real roots (may be empty).
    """
    # a*ID^2 + b*ID + c = 0 where
    # a = IDSS*(RS/VP)^2
    # b = 2*IDSS*(RS/VP) - 1
    # c = IDSS
    a_coeff = rs_kohm / vp_v  # negative when VP < 0
    a = idss_ma * (a_coeff ** 2)
    b = 2 * idss_ma * a_coeff - 1
    c = idss_ma

    if abs(a) < 1e-15:
        # Degenerate (should not happen for valid RS,VP)
        if abs(b) < 1e-15:
            return []
        return [-c / b]

    disc = b * b - 4 * a * c
    if disc < -1e-9:
        return []
    if abs(disc) < 1e-12:
        return [-b / (2 * a)]
    sqrt_disc = math.sqrt(max(0.0, disc))
    return [(-b + sqrt_disc) / (2 * a), (-b - sqrt_disc) / (2 * a)]


def solve_self_bias(
    vdd_v: float,
    rd_kohm: float,
    rs_kohm: float,
    idss_ma: float,
    vp_v: float,
) -> QPointResult:
    """Solve N-channel JFET self-bias Q-point.

    Returns a QPointResult with status/message. "valid" means the selected root
    is physically in-range and satisfies the ideal saturation condition.
    "warning" means a mathematical/physical root was found but the saturation
    model assumption is not satisfied (model not applicable).
    "invalid" means inputs or result are not physically usable.
    """
    validate_jfet_params(idss_ma, vp_v)
    if vdd_v <= 0:
        raise ValueError("VDD must be > 0 V")
    if rd_kohm < 0 or rs_kohm <= 0:
        raise ValueError("RD must be >= 0 kOhm and RS must be > 0 kOhm for self-bias")

    roots = _solve_quadratic_id(idss_ma, vp_v, rs_kohm)
    candidates: list[dict[str, float]] = []
    for id_ma in roots:
        vgs_v = -id_ma * rs_kohm
        vs_v = id_ma * rs_kohm
        vd_v = vdd_v - id_ma * rd_kohm
        vds_v = vd_v - vs_v
        # physical range for this Shockley model
        if id_ma < -1e-9:
            continue
        if vgs_v < vp_v - 1e-9 or vgs_v > 1e-9:
            continue
        candidates.append({
            "idq_ma": id_ma,
            "vgsq_v": vgs_v,
            "vdsq_v": vds_v,
            "vs_v": vs_v,
            "vd_v": vd_v,
        })

    if not candidates:
        return QPointResult(
            idq_ma=float("nan"),
            vgsq_v=float("nan"),
            vdsq_v=float("nan"),
            vs_v=float("nan"),
            vd_v=float("nan"),
            status="invalid",
            message="No physical root found in range VP <= VGS <= 0.",
            region="none",
        )

    # Choose the root closest to mid-range (and physically valid). Usually one root.
    chosen = min(candidates, key=lambda c: abs(c["vgsq_v"] - vp_v / 2))

    idq = chosen["idq_ma"]
    vgsq = chosen["vgsq_v"]
    vdsq = chosen["vdsq_v"]
    vs = chosen["vs_v"]
    vd = chosen["vd_v"]

    saturation_limit = vgsq - vp_v  # VDS must be >= VGS - VP
    if vdsq + 1e-9 < saturation_limit:
        return QPointResult(
            idq_ma=idq,
            vgsq_v=vgsq,
            vdsq_v=vdsq,
            vs_v=vs,
            vd_v=vd,
            status="warning",
            message=(
                "WARNING: VDS < VGS - VP (not in saturation). "
                "Shockley self-bias result is NOT reliable as a Q-point."
            ),
            region="not-saturation",
        )

    return QPointResult(
        idq_ma=idq,
        vgsq_v=vgsq,
        vdsq_v=vdsq,
        vs_v=vs,
        vd_v=vd,
        status="valid",
        message="Valid Q-point in saturation (ideal Shockley model).",
        region="saturation",
    )


def format_qpoint(result: QPointResult, *, vdd_v: float, rd_kohm: float, rs_kohm: float, idss_ma: float, vp_v: float) -> str:
    lines = [
        "Self-Bias Q-Point (N-channel JFET)",
        f"Inputs: VDD={vdd_v} V, RD={rd_kohm} kOhm, RS={rs_kohm} kOhm, IDSS={idss_ma} mA, VP={vp_v} V",
        "-" * 60,
    ]
    if math.isnan(result.idq_ma):
        lines.append(f"Status: {result.status}")
        lines.append(result.message)
        return "\n".join(lines)

    lines.extend([
        f"IDQ  = {result.idq_ma:.4f} mA",
        f"VGSQ = {result.vgsq_v:.4f} V",
        f"VS   = {result.vs_v:.4f} V",
        f"VD   = {result.vd_v:.4f} V",
        f"VDSQ = {result.vdsq_v:.4f} V",
        f"Check saturation: VDS >= VGS - VP ?  {result.vdsq_v:.4f} >= {result.vgsq_v - vp_v:.4f}",
        f"Region: {result.region}",
        f"Status: {result.status}",
        result.message,
    ])
    return "\n".join(lines)
