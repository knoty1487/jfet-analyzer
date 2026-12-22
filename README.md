# JFET Analyzer → FET Q-Point Analyzer (Lab 05 + Lab 06)

Label: ENG29 2121 งานเดี่ยว ต่อยอดจาก Lab 05 เป็น **Lab 06 Web UI — FET Bias & Q-Point Analyzer**

## Lab 06 — เว็บวิเคราะห์ FET Bias & Q-Point (ใหม่)

รองรับ N-channel 3 ตระกูล (JFET / d-MOSFET / e-MOSFET) และวงจรไบอัสครบ **EE01–EE09** พร้อมกราฟ Transfer+Bias intersection, DC Drain Load Line, วงจร SVG และการเตือน cutoff/region

**วิธีเปิดระบบ:**

```bash
cd jfet-analyzer
python -m pip install flask matplotlib numpy
python app.py
# เปิดเบราว์เซอร์ที่ http://127.0.0.1:5006
```

- เลือกกรณี EE01–EE09 จาก dropdown → แก้พารามิเตอร์ (หน่วย V, kΩ, mA, mA/V²) → ค่าผลลัพธ์/สมการ/สถานะ/วงจร/กราฟอัปเดตสด
- Chart.js ถูกเก็บไว้ใน `static/vendor/` จึงใช้งานได้แม้ออฟไลน์
- หลักฐานการใช้งาน Web UI จริง: [`screenshots/lab06/`](screenshots/lab06/) (12 ภาพ ครอบคลุม EE01–EE09, warning, cutoff, sensitivity)
- รายงานตรวจสอบสมการ กราฟ ความไวพารามิเตอร์ และคำตอบสรุป: [`docs/lab06_validation.md`](docs/lab06_validation.md)

โครงสร้างที่เพิ่มสำหรับ Lab 06:

```text
├─ app.py                       # Flask server + /api/analyze
├─ src/fet_model.py             # ตัวแก้สมการ EE01–EE09 + จุดกราฟ + ตรวจ region
├─ templates/index.html         # หน้า Web UI
├─ static/style.css             # styling
├─ static/app.js                # UI logic + schematic SVG + Chart.js
├─ static/vendor/chart.umd.min.js
├─ docs/lab06_validation.md     # หลักฐานวิศวกรรม + คำตอบสรุป Lab 06
└─ screenshots/lab06/           # หลักฐานจากหน้าเว็บจริง
```

---

## Lab 05 — N-channel JFET Transfer & Self-Bias (เดิม)

โปรเจกต์นี้เป็นงานเดี่ยว Lab 05 (ENG29 2121) สำหรับวิเคราะห์ **N-channel JFET แบบ DC** 2 ส่วน:
- **Transfer Characteristic** ด้วยสมการ Shockley
- **Self-Bias DC Q-point** พร้อมตรวจเงื่อนไข saturation

> ขอบเขต Lab 05: N-channel JFET, DC เท่านั้น (ไม่รวม AC small-signal) — ส่วน MOSFET และเว็บแอปถูกเพิ่มใน Lab 06 ด้านบน

## Project structure

```text
jfet-analyzer/
├─ docs/
│  ├─ ideas.md          # Step 1-2: Before AI + AI Review
│  ├─ design.md         # Step 3-4: requirements, contract, diagram, approval
│  └─ validation.md     # Step 7: manual calc + test cases
├─ src/
│  ├─ jfet_model.py     # Transfer characteristic (Shockley)
│  └─ self_bias.py      # Self-bias Q-point solver
├─ outputs/
│  └─ transfer_curve.png
├─ screenshots/         # Screenshots of deliverables/evidence
├─ main.py              # CLI entry point
└─ README.md
```

## Requirements

- Python 3.10+ (tested with Python 3.15.2)
- matplotlib

Install dependency:

```bash
python -m pip install matplotlib
```

## Units convention

ใช้หน่วยให้สอดคล้องกันทั้งโปรแกรม:
- Current: `mA`
- Voltage: `V`
- Resistance: `kΩ`

หมายเหตุ: `mA × kΩ = V`

## How to run

### 1) Transfer characteristic (plot + table)

```bash
python main.py transfer --idss 8 --vp -4
```

ตัวเลือก:
- `--step 0.1` (ค่าเริ่มต้น 0.1 V)
- `--out outputs/transfer_curve.png`
- `--no-plot`

### 2) Self-bias Q-point (valid case J4)

```bash
python main.py self-bias --vdd 15 --rd 2 --rs 1 --idss 8 --vp -4
```

### 3) Self-bias low-VDD case (warning case J5)

```bash
python main.py self-bias --vdd 6 --rd 2 --rs 1 --idss 8 --vp -4
```

### 4) Run demo (J1-J6 summary + save plot)

```bash
python main.py demo
```

## Example output

### Transfer (J1/J2/J3 spot checks)

```text
J1 check: VGS=0 V -> ID=8.0000 mA (valid)
J2 check: VGS=-4 V -> ID=0.0000 mA (cutoff)
J3 check: VGS=-2 V -> ID=2.0000 mA (valid)
```

### Self-bias J4 (valid saturation)

```text
IDQ  = 2.0000 mA
VGSQ = -2.0000 V
VDSQ = 9.0000 V
Check saturation: VDS >= VGS - VP ?  9.0000 >= 2.0000
Status: valid
```

### Self-bias J5 (model not applicable)

```text
VDSQ = 0.0000 V
Check saturation: VDS >= VGS - VP ?  0.0000 >= 2.0000
Status: warning
WARNING: VDS < VGS - VP (not in saturation). Shockley self-bias result is NOT reliable as a Q-point.
```

## Model / validation notes

- Shockley equation: `I_D = I_DSS * (1 - V_GS/V_P)^2`
- Valid transfer range used: `V_P <= V_GS <= 0` and `V_P < 0` (N-channel)
- `V_GS <= V_P` is treated as cutoff (`I_D ~ 0`)
- `V_GS > 0` is rejected (outside this lab scope)
- Self-bias: `V_GS = -I_D * R_S`, `V_DS = V_DD - I_D*(R_D + R_S)`
- Solver selects the **physical root** only (`V_P <= V_GS <= 0`)
- Saturation check: `V_DS >= V_GS - V_P`; if not satisfied, program returns warning (not fake success)

See detailed manual calculations and test cases in `docs/validation.md`.
