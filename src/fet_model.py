"""FET DC bias / Q-point calculations for Lab 06 (N-channel).

Units (consistent): V, kOhm, mA.  (mA * kOhm = V)
K for e-MOSFET: mA/V^2.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from math import sqrt
from typing import Any

CASES = {
    "EE01": {"device": "jfet", "bias": "fixed", "label": "JFET Fixed Bias"},
    "EE02": {"device": "jfet", "bias": "self", "label": "JFET Self-Bias"},
    "EE03": {"device": "jfet", "bias": "divider", "label": "JFET Voltage-Divider Bias"},
    "EE04": {"device": "dmos", "bias": "fixed", "label": "d-MOSFET Fixed Bias"},
    "EE05": {"device": "dmos", "bias": "self", "label": "d-MOSFET Self-Bias"},
    "EE06": {"device": "dmos", "bias": "divider", "label": "d-MOSFET Voltage-Divider Bias"},
    "EE07": {"device": "emos", "bias": "fixed", "label": "e-MOSFET Fixed Bias"},
    "EE08": {"device": "emos", "bias": "divider", "label": "e-MOSFET Voltage-Divider Bias"},
    "EE09": {"device": "emos", "bias": "feedback", "label": "e-MOSFET Drain-Feedback Bias"},
}

DEFAULTS = {
    "EE01": dict(vdd=16, rd=2, rs=0, rg=1000, r1=0, r2=0, idss=8, vp=-4, vt=2, k=1, vgg=-2),
    "EE02": dict(vdd=15, rd=2, rs=1, rg=1000, r1=0, r2=0, idss=8, vp=-4, vt=2, k=1, vgg=0),
    "EE03": dict(vdd=15, rd=1, rs=1, rg=1000, r1=400, r2=100, idss=8, vp=-4, vt=2, k=1, vgg=0),
    "EE04": dict(vdd=15, rd=0.5, rs=0, rg=1000, r1=0, r2=0, idss=8, vp=-4, vt=2, k=1, vgg=1),
    "EE05": dict(vdd=15, rd=1, rs=0.5, rg=1000, r1=0, r2=0, idss=8, vp=-4, vt=2, k=1, vgg=0),
    "EE06": dict(vdd=15, rd=0.5, rs=0.2, rg=1000, r1=400, r2=100, idss=8, vp=-4, vt=2, k=1, vgg=0),
    "EE07": dict(vdd=15, rd=2, rs=0, rg=1000, r1=0, r2=0, idss=8, vp=-4, vt=2, k=1, vgg=4),
    "EE08": dict(vdd=15, rd=2, rs=0.5, rg=1000, r1=200, r2=100, idss=8, vp=-4, vt=2, k=0.5, vgg=0),
    "EE09": dict(vdd=12, rd=2, rs=0, rg=10000, r1=0, r2=0, idss=8, vp=-4, vt=2, k=1, vgg=0),
}


def _f(v: float) -> float:
    return float(round(v + 1e-12, 6))


@dataclass
class Result:
    ok: bool
    status: str
    message: str
    device: str
    bias: str
    case: str
    idq_ma: float | None = None
    vgsq_v: float | None = None
    vdsq_v: float | None = None
    vg_v: float | None = None
    vs_v: float | None = None
    vd_v: float | None = None
    region: str = ""
    equation: str = ""
    bias_equation: str = ""
    checks: list[str] = None
    transfer_curve: list[dict[str, float]] = None
    bias_line: list[dict[str, float]] = None
    load_line: list[dict[str, float]] = None
    q_transfer: dict[str, float] | None = None
    q_load: dict[str, float] | None = None
    limits: dict[str, Any] = None

    def to_dict(self):
        d = asdict(self)
        for k in ("idq_ma", "vgsq_v", "vdsq_v", "vg_v", "vs_v", "vd_v"):
            if d[k] is not None:
                d[k] = _f(d[k])
        return d


def _err(case, device, bias, msg, **kw):
    return Result(ok=False, status="invalid", message=msg, device=device, bias=bias, case=case,
                  checks=[msg], transfer_curve=[], bias_line=[], load_line=[], limits={}, **kw)


def _shockley_id(idss, vp, vgs):
    return idss * (1 - vgs / vp) ** 2


def _emos_id(k, vt, vgs):
    if vgs <= vt:
        return 0.0
    return k * (vgs - vt) ** 2


def _solve_quadratic(a, b, c):
    if abs(a) < 1e-12:
        if abs(b) < 1e-12:
            return []
        return [-c / b]
    disc = b * b - 4 * a * c
    if disc < -1e-9:
        return []
    if abs(disc) < 1e-12:
        return [-b / (2 * a)]
    s = sqrt(max(0.0, disc))
    return [(-b + s) / (2 * a), (-b - s) / (2 * a)]


def _device_eq(device, idss, vp, vt, k):
    if device in ("jfet", "dmos"):
        return f"ID = IDSS(1 - VGS/VP)^2 = {idss:g}(1 - VGS/({vp:g}))^2"
    return f"ID = K(VGS - VT)^2 = {k:g}(VGS - {vt:g})^2  for VGS>VT, else 0"


def _bias_eq_text(bias, vdd, rd, rs, r1, r2, vg, vgg):
    if bias == "fixed":
        if rs > 1e-9:
            return f"Fixed bias: VG = {vg:g} V, VGS = VG - ID*RS = {vg:g} - ID*{rs:g}"
        return f"Fixed bias: VGS = VG = {vg:g} V (source grounded, RS=0 kΩ)"
    if bias == "self":
        return f"Self-bias: VG≈0 V, VGS = -ID*RS = -ID*{rs:g}"
    if bias == "divider":
        return f"Voltage divider: VG = VDD*R2/(R1+R2) = {vg:g} V, VGS = VG - ID*RS = {vg:g} - ID*{rs:g}"
    if bias == "feedback":
        return f"Drain-feedback (RG to drain, source grounded): VGS = VD = VDD - ID*RD = {vdd:g} - ID*{rd:g}"
    return ""


def _build_result(case, device, bias, p, ok, status, message, idq, vgsq, vds, vg, vs, vd, eq,
                  checks, roots, rejected, vdd, rd, rs, r1, r2, vg_node, idss, vp, vt, k, region=""):
    # transfer curve
    transfer = []
    if device in ("jfet", "dmos"):
        vgs_min = vp
        vgs_max = 0.0 if device == "jfet" else max(abs(vp) * 0.6, 2.0)
        # ensure q is visible
        if vgsq is not None:
            vgs_min = min(vgs_min, vgsq - 0.5)
            vgs_max = max(vgs_max, vgsq + 0.5)
        # clamp jfet positive
        if device == "jfet":
            vgs_max = min(vgs_max, 0.5)
        steps = 160
        for i in range(steps + 1):
            x = vgs_min + (vgs_max - vgs_min) * i / steps
            if device == "jfet" and x > 0:
                y = None
            elif x < vp:
                y = 0.0
            else:
                y = _shockley_id(idss, vp, x)
            transfer.append({"vgs": _f(x), "id": _f(y) if y is not None else None})
    else:
        vgs_min = 0.0
        vmax_candidate = max(vt + 5, (vgsq or vt) + 2, vdd)
        vgs_max = min(vmax_candidate, max(vdd, vt + 6))
        if vgsq is not None:
            vgs_max = max(vgs_max, vgsq + 1)
        steps = 160
        for i in range(steps + 1):
            x = vgs_min + (vgs_max - vgs_min) * i / steps
            y = _emos_id(k, vt, x)
            transfer.append({"vgs": _f(x), "id": _f(y)})

    # bias line
    bias_line = []
    if bias == "fixed" and rs <= 1e-9:
        vgs_line = vg_node if vg_node is not None else 0.0
        id_max = max((idq or 0) * 1.6, idss if device in ("jfet","dmos") else k * max((vgs_line - vt), 1) ** 2, 1)
        bias_line = [{"vgs": _f(vgs_line), "id": 0.0}, {"vgs": _f(vgs_line), "id": _f(id_max)}]
    elif bias in ("fixed", "self", "divider"):
        # VGS = VG - ID*RS => ID = (VG - VGS)/RS
        vg_b = 0.0 if bias == "self" else (vg_node if vg_node is not None else 0.0)
        if rs > 1e-9:
            # two points across plot range
            vgs_a = (vp if device in ("jfet", "dmos") else 0.0)
            if device == "jfet":
                vgs_b2 = max(0.5, vg_b + 0.5)
            elif device == "dmos":
                vgs_b2 = max((vgsq or 0) + 1, vg_b, abs(vp) * 0.5)
            else:
                vgs_b2 = max(vdd, (vgsq or vt) + 2, vg_b)
            for x in [vgs_a, vgs_b2]:
                y = (vg_b - x) / rs
                bias_line.append({"vgs": _f(x), "id": _f(y)})
        else:
            # RS=0 => vertical at VG
            id_max = max((idq or 0) * 1.6, 1)
            bias_line = [{"vgs": _f(vg_b), "id": 0.0}, {"vgs": _f(vg_b), "id": _f(id_max)}]
    elif bias == "feedback":
        # VGS = VDD - ID*RD (source grounded) => ID = (VDD - VGS)/RD
        if rd > 1e-9:
            vgs_a = 0.0
            vgs_b2 = max(vdd, (vgsq or 0) + 1)
            for x in [vgs_a, vgs_b2]:
                y = (vdd - x) / rd
                bias_line.append({"vgs": _f(x), "id": _f(y)})
        else:
            bias_line = []

    # load line (VDS vs ID)
    load_line = []
    denom = rd + rs
    if denom > 1e-9:
        id_sat = vdd / denom
        load_line = [{"vds": 0.0, "id": _f(id_sat)}, {"vds": _f(vdd), "id": 0.0}]
    else:
        load_line = [{"vds": _f(vdd), "id": 0.0}, {"vds": _f(vdd), "id": _f(max((idq or 0) * 1.5, 1))}]

    q_transfer = {"vgs": _f(vgsq), "id": _f(idq)} if (vgsq is not None and idq is not None) else None
    q_load = {"vds": _f(vds), "id": _f(idq)} if (vds is not None and idq is not None) else None

    limits = {"vdd": vdd, "rd": rd, "rs": rs, "r1": r1, "r2": r2, "idss": idss, "vp": vp, "vt": vt, "k": k, "vgg": p.get("vgg")}
    return Result(
        ok=ok, status=status, message=message, device=device, bias=bias, case=case,
        idq_ma=idq, vgsq_v=vgsq, vdsq_v=vds, vg_v=vg, vs_v=vs, vd_v=vd,
        region=region, equation=eq,
        bias_equation=_bias_eq_text(bias, vdd, rd, rs, r1, r2, vg_node if vg_node is not None else (vg or 0), p.get("vgg")),
        checks=checks, transfer_curve=transfer, bias_line=bias_line, load_line=load_line,
        q_transfer=q_transfer, q_load=q_load, limits=limits,
    )


def solve_case(case: str, params: dict[str, Any]) -> Result:
    if case not in CASES:
        return _err(case, "?", "?", f"Unknown case {case}")
    meta = CASES[case]
    device, bias = meta["device"], meta["bias"]
    p = {**DEFAULTS[case], **(params or {})}

    def g(name):
        try:
            return float(p.get(name, DEFAULTS[case][name]))
        except Exception:
            return float("nan")

    vdd, rd, rs, rg, r1, r2 = g("vdd"), g("rd"), g("rs"), g("rg"), g("r1"), g("r2")
    idss, vp, vt, k, vgg = g("idss"), g("vp"), g("vt"), g("k"), g("vgg")

    for name, val in [("VDD",vdd),("RD",rd),("RS",rs),("RG",rg),("R1",r1),("R2",r2),("IDSS",idss),("VP",vp),("VT",vt),("K",k),("VGG",vgg)]:
        if val != val:
            return _err(case, device, bias, f"{name} must be a number")
    if vdd <= 0: return _err(case, device, bias, "VDD must be > 0 V")
    if rd < 0 or rs < 0 or rg < 0 or r1 < 0 or r2 < 0:
        return _err(case, device, bias, "Resistances must be >= 0 kΩ")
    if device in ("jfet","dmos"):
        if idss <= 0: return _err(case, device, bias, "IDSS must be > 0 mA")
        if vp >= 0: return _err(case, device, bias, "VP (VGS(off)) must be < 0 V for N-channel JFET/d-MOSFET model")
    else:
        if k <= 0: return _err(case, device, bias, "K must be > 0 mA/V²")
        if vt < 0: return _err(case, device, bias, "VT should be >= 0 V for N-channel e-MOSFET")

    # gate node / relation
    vg = None
    if bias == "fixed":
        vg = vgg
    elif bias == "self":
        vg = 0.0
    elif bias == "divider":
        if (r1 + r2) <= 0:
            return _err(case, device, bias, "R1+R2 must be > 0 for voltage divider")
        vg = vdd * r2 / (r1 + r2)
    elif bias == "feedback":
        if rd <= 0: return _err(case, device, bias, "RD must be > 0 kΩ for drain-feedback bias")
        rs = 0.0
        vg = None
    else:
        return _err(case, device, bias, f"Unsupported bias {bias}")

    checks = []
    rejected = []
    roots = []

    if device in ("jfet","dmos"):
        if bias == "feedback":
            A, B = vdd, rd
        elif bias == "fixed":
            A, B = vg, rs
        elif bias == "self":
            A, B = 0.0, rs
        else:
            A, B = vg, rs
        C0 = 1 - A / vp
        C1 = B / vp
        qa = idss * (C1 ** 2)
        qb = idss * 2 * C0 * C1 - 1
        qc = idss * (C0 ** 2)
        for idc in _solve_quadratic(qa, qb, qc):
            vgs_c = A - B * idc
            roots.append((idc, vgs_c))
        eq = _device_eq(device, idss, vp, vt, k)
    else:
        if bias == "feedback":
            A, B = vdd, rd
        elif bias == "fixed":
            A, B = vg, rs
        elif bias == "self":
            A, B = 0.0, rs
        else:
            A, B = vg, rs
        D0 = A - vt
        qa = k * (B ** 2)
        qb = -2 * k * D0 * B - 1
        qc = k * (D0 ** 2)
        for idc in _solve_quadratic(qa, qb, qc):
            vgs_c = A - B * idc
            roots.append((idc, vgs_c))
        eq = _device_eq(device, idss, vp, vt, k)

    chosen = None
    for idc, vgs_c in roots:
        if idc < -1e-6:
            rejected.append(f"ID={_f(idc)} mA < 0")
            continue
        if device == "jfet":
            if vgs_c > 1e-6:
                rejected.append(f"VGS={_f(vgs_c)} V > 0 invalid for N-JFET")
                continue
            if vgs_c < vp - 1e-6:
                rejected.append(f"VGS={_f(vgs_c)} V < VP (below pinch-off)")
                continue
        elif device == "dmos":
            if vgs_c < vp - 1e-6:
                rejected.append(f"VGS={_f(vgs_c)} V < VP (below pinch-off)")
                continue
        else:
            if vgs_c <= vt + 1e-9:
                rejected.append(f"VGS={_f(vgs_c)} V <= VT (cutoff)")
                continue
        chosen = (max(idc, 0.0), vgs_c)
        break
    if chosen is None and roots:
        candidates = []
        for idc, vgs_c in roots:
            if idc < -1e-6: continue
            if device == "jfet" and (vgs_c > 1e-6 or vgs_c < vp - 1e-6): continue
            if device == "dmos" and (vgs_c < vp - 1e-6): continue
            if device == "emos" and (vgs_c <= vt + 1e-9): continue
            candidates.append((max(idc,0.0), vgs_c))
        if candidates:
            if device in ("jfet","dmos"):
                chosen = min(candidates, key=lambda x: abs(x[1] - vp/2))
            else:
                chosen = min(candidates, key=lambda x: abs(x[0] - (vt + 1)))

    if chosen is None:
        if device == "emos":
            if bias == "fixed":
                vgsq = vg - 0 * rs
            elif bias == "divider":
                vgsq = vg
            elif bias == "self":
                vgsq = 0.0
            elif bias == "feedback":
                vgsq = vdd
            else:
                vgsq = 0.0
            if vgsq <= vt + 1e-9:
                vs = 0.0; idq = 0.0; vd = vdd - idq*rd; vds = vd-vs
                msg = f"Cutoff: VGS={_f(vgsq)} V <= VT={vt} V => ID≈0 mA. No conducting Q-point."
                return _build_result(case,device,bias,p,True,"cutoff",msg,idq,vgsq,vds,vg if vg is not None else vgsq,vs,vd,eq,[msg]+rejected,roots,rejected,vdd,rd,rs,r1,r2,vg if vg is not None else vgsq,idss,vp,vt,k,"cutoff")
            msg = "No physical ON root found. " + (" ".join(rejected) if rejected else "")
            return _err(case,device,bias,msg)
        else:
            if bias == "fixed":
                vgs_fixed = vg - 0*rs
                if device=="jfet" and vgs_fixed > 0:
                    return _err(case,device,bias,f"VGS={_f(vgs_fixed)} V > 0 invalid for N-channel JFET (reverse-biased gate).")
                if vgs_fixed <= vp + 1e-9:
                    msg=f"Cutoff: VGS={_f(vgs_fixed)} V <= VP={vp} V => ID≈0 mA."
                    return _build_result(case,device,bias,p,True,"cutoff",msg,0.0,vgs_fixed,vdd,vg,0.0,vdd,eq,[msg],roots,rejected,vdd,rd,rs,r1,r2,vg,idss,vp,vt,k,"cutoff")
            msg = "No physical root found. " + (" | ".join(rejected) if rejected else "")
            return _err(case,device,bias,msg)

    idq, vgsq = chosen
    if idq < 0: idq = 0.0
    vs = idq * rs
    vd = vdd - idq * rd
    vds = vd - vs
    vg_node = vg if vg is not None else vd
    if bias == "feedback":
        vg_node = vd
        vgsq = vd - vs

    status = "valid"
    region = "saturation"
    msgs = []
    if device in ("jfet","dmos"):
        if device == "jfet" and vgsq > 1e-6:
            return _err(case,device,bias,f"Resulting VGS={_f(vgsq)} V > 0 invalid for N-channel JFET.")
        if vgsq < vp - 1e-6:
            status, region = "cutoff", "cutoff"
            msgs.append(f"VGS ({_f(vgsq)} V) < VP ({vp} V) => cutoff.")
        vds_min = vgsq - vp
        if vds < vds_min - 1e-6:
            status, region = "warning", "not-saturation"
            msgs.append(f"Region warning: VDS={_f(vds)} V < VGS-VP={_f(vds_min)} V. Shockley saturation model not reliable (ohmic/triode or invalid).")
        else:
            msgs.append(f"Saturation check OK: VDS={_f(vds)} V >= VGS-VP={_f(vds_min)} V.")
    else:
        if vgsq <= vt + 1e-9:
            status, region = "cutoff", "cutoff"
            msgs.append(f"VGS ({_f(vgsq)} V) <= VT ({vt} V) => cutoff.")
        else:
            vds_min = vgsq - vt
            if vds < vds_min - 1e-6:
                status, region = "warning", "not-saturation"
                msgs.append(f"Region warning: VDS={_f(vds)} V < VGS-VT={_f(vds_min)} V. Square-law saturation model not reliable (triode/ohmic).")
            else:
                msgs.append(f"Saturation check OK: VDS={_f(vds)} V >= VGS-VT={_f(vds_min)} V.")

    if vds < -1e-6:
        status, region = "warning", "invalid-operating-point"
        msgs.append(f"VDS negative ({_f(vds)} V): impossible for this circuit; check inputs.")
    if (rd + rs) > 1e-9 and idq > vdd / (rd + rs) + 1e-6:
        msgs.append("Note: ID exceeds VDD/(RD+RS) load-line limit.")

    message = " ".join(msgs) if msgs else "Q-point computed."
    return _build_result(case,device,bias,p,True,status,message,idq,vgsq,vds,vg_node,vs,vd,eq,msgs,roots,rejected,vdd,rd,rs,r1,r2,vg_node,idss,vp,vt,k,region)


def analyze(payload: dict[str, Any]) -> dict[str, Any]:
    case = str(payload.get("case", "EE02")).upper()
    params = payload.get("params") or payload
    res = solve_case(case, params)
    d = res.to_dict()
    d["label"] = CASES.get(case, {}).get("label", case)
    d["defaults"] = DEFAULTS.get(case, {})
    return d
