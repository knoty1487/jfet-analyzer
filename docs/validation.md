# Lab 05 — Validation (JFET Analyzer)

## Test environment
- Python: 3.15.2
- matplotlib: 3.11.2
- OS: Windows
- Command used: `python main.py demo`

## Manual reference calculations

### Transfer (J3) — Shockley equation
Given: `IDSS = 8 mA`, `VP = -4 V`, `VGS = -2 V` (valid because `-4 <= -2 <= 0`)

Formula: `ID = IDSS * (1 - VGS/VP)^2`

Substitution:
- `VGS/VP = (-2) / (-4) = 0.5`
- `1 - VGS/VP = 1 - 0.5 = 0.5`
- `(0.5)^2 = 0.25`
- `ID = 8 * 0.25 = 2.0 mA`

Expected: **ID = 2.0000 mA**

### Self-bias (J4) — physical root selection
Given: `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V`

Self-bias: `VGS = -ID*RS = -ID*1 = -ID` (mA*kΩ = V)
Shockley: `ID = 8*(1 - VGS/VP)^2 = 8*(1 - (-ID)/(-4))^2 = 8*(1 - ID/4)^2`

Expand:
- `ID = 8*(1 - ID/2 + ID^2/16) = 8 - 4*ID + ID^2/2`
- `ID^2/2 - 5*ID + 8 = 0`
- `ID^2 - 10*ID + 16 = 0`
- `(ID - 2)(ID - 8) = 0` => roots `ID = 2 mA` or `ID = 8 mA`

Physical root check:
- `ID=2 mA -> VGS = -2 V` which is inside `VP <= VGS <= 0` (`-4 <= -2 <= 0`) ✅
- `ID=8 mA -> VGS = -8 V` which is outside range (`-8 < -4`) ❌ reject (not physical)

Therefore choose **IDQ = 2 mA, VGSQ = -2 V**.

DC voltages:
- `VS = IDQ*RS = 2*1 = 2 V`
- `VD = VDD - IDQ*RD = 15 - 2*2 = 11 V`
- `VDSQ = VD - VS = 11 - 2 = 9 V` (also `VDD - IDQ*(RD+RS)=15-6=9 V`)

Saturation check (N-channel): `VDS >= VGS - VP` ?
- `9 >= (-2) - (-4)` => `9 >= 2` ✅ valid saturation

## Test cases

| Case | Input | Expected (manual/reference) | Observed (program) | PASS/FAIL |
|---|---|---|---|---|
| J1 Transfer | IDSS=8 mA, VP=-4 V, VGS=0 V | ID = 8.0000 mA, valid | ID=8.0000 mA (valid) | PASS |
| J2 Cutoff | IDSS=8 mA, VP=-4 V, VGS=-4 V (=VP) | ID ≈ 0.0000 mA, cutoff | ID=0.0000 mA (cutoff) | PASS |
| J3 Transfer | IDSS=8 mA, VP=-4 V, VGS=-2 V | ID = 2.0000 mA (Shockley) | ID=2.0000 mA (valid) | PASS |
| J4 Self-bias | VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V | IDQ=2 mA, VGSQ=-2 V, VDSQ=9 V, saturation valid (physical root ID=2, reject ID=8) | IDQ=2.0000 mA, VGSQ=-2.0000 V, VS=2.0000 V, VD=11.0000 V, VDSQ=9.0000 V, check 9.0000>=2.0000, valid | PASS |
| J5 Low VDD | Same as J4 but VDD=6 V | Q-point math gives same IDQ/VGSQ but VDSQ=0 V; saturation check 0 >= 2 fails -> WARNING/model not applicable | IDQ=2.0000 mA, VGSQ=-2.0000 V, VDSQ=0.0000 V, check 0.0000>=2.0000, warning not-saturation | PASS |
| J6 Invalid input | VP=+4 V (invalid for N-channel) or VGS>0 | Reject with clear error (no fake result) | Rejected: `VP (VGS(off)) must be < 0 V for an N-channel JFET in this lab` | PASS |

## Notes
- J1-J3 verify the transfer model (Shockley + cutoff boundary).
- J4-J5 verify self-bias solving and operating-region check. J5 shows the program warns instead of claiming a valid Q-point when saturation condition fails.
- J6 verifies input validation / model limit handling.
- The plot `outputs/transfer_curve.png` was generated from real computed points (not hand-drawn/mock).
