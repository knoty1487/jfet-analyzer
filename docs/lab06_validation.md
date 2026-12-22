# Lab 06 — Engineering Validation & Evidence

**Repository:** https://github.com/knoty1487/jfet-analyzer (ต่อยอดจาก Lab 05 เดิม)
**Web app:** `python app.py` → http://127.0.0.1:5006
**Units:** `V`, `kΩ`, `mA`, `K` ในหน่วย `mA/V²` (สอดคล้องกัน: `mA × kΩ = V`)

---

## 1. Device & Bias Coverage (EE01–EE09)

ทุกกรณีรองรับใน Web UI และคำนวณจาก `POST /api/analyze` (`src/fet_model.py`) ผลจากหน้าเว็บจริง:

| Case | Device / Bias | VDD | อื่น ๆ | IDQ (mA) | VGSQ (V) | VDSQ (V) | Status | หลักฐาน screenshot |
|---|---|---:|---|---:|---:|---:|---|---|
| EE01 | JFET Fixed | 16 | RD=2, VGG=−2, IDSS=8, VP=−4 | 2 | −2 | 12 | VALID | `screenshots/lab06/02_EE01_jfet_fixed.png` |
| EE02 | JFET Self-Bias | 15 | RD=2, RS=1, IDSS=8, VP=−4 | 2 | −2 | 9 | VALID | `screenshots/lab06/01_EE02_full.png` |
| EE03 | JFET Voltage Divider | 15 | RD=1, RS=1, R1=400, R2=100 | 4.127 | −1.127 | 6.746 | VALID | `screenshots/lab06/03_EE03_jfet_divider.png` |
| EE04 | d-MOSFET Fixed | 15 | RD=0.5, VGG=+1, IDSS=8, VP=−4 | 12.5 | +1 | 8.75 | VALID | `screenshots/lab06/04_EE04_dmos_fixed.png` |
| EE05 | d-MOSFET Self-Bias | 15 | RD=1, RS=0.5, IDSS=8, VP=−4 | 3.0557 | −1.5279 | 10.416 | VALID | `screenshots/lab06/05_EE05_dmos_self.png` |
| EE06 | d-MOSFET Voltage Divider | 15 | RD=0.5, RS=0.2, R1=400, R2=100 | 11.266 | +0.7468 | 7.1138 | VALID | `screenshots/lab06/06_EE06_dmos_divider.png` |
| EE07 | e-MOSFET Fixed | 15 | RD=2, VGG=+4, VT=2, K=1 | 4 | +4 | 7 | VALID | `screenshots/lab06/07_EE07_emos_fixed.png` |
| EE08 | e-MOSFET Voltage Divider | 15 | RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5 | 2 | +4 | 10 | VALID | `screenshots/lab06/08_EE08_emos_divider.png` |
| EE09 | e-MOSFET Drain-Feedback | 12 | RD=2, RG=10000 (gate→drain), VT=2, K=1 | 4 | +4 | 4 | VALID | `screenshots/lab06/09_EE09_emos_feedback.png` |

`RG` ไม่ส่งผลต่อ DC Q-point โดยตรงเพราะ `IG ≈ 0` (ใช้เชื่อม gate กับ node ที่กำหนด VGS) แต่มีบทบาทกำหนดเส้นทาง DC ของ gate ในแต่ละวงจร

---

## 2. Equation Consistency (Input → Expected → Observed → PASS/FAIL)

ตรวจด้วยการคำนวณมือเทียบผล Web UI ครบทั้ง 3 ตระกูลFET (และอีก 3 กรณีเสริม):

| Case / Input | Expected (คำนวณมือ) | Observed (Web UI) | Result |
|---|---|---|---|
| **EE02** JFET Self-Bias: `VDD=15, RD=2, RS=1, IDSS=8, VP=−4` | `VGS=−ID`; `ID=8(1−ID/4)^2` → `2t²+t−1=0, t=0.5` → `IDQ=2 mA, VGSQ=−2 V`; `VD=11, VS=2, VDS=9 V`; `VDS ≥ VGS−VP = 2 V` | `IDQ=2, VGSQ=−2, VDSQ=9`, `VG=0, VS=2, VD=11`, `valid` | **PASS** |
| **EE03** JFET Divider: `VDD=15, RD=1, RS=1, IDSS=8, VP=−4, R1=400, R2=100` | `VG=15×100/500=3 V`; `ID=(7−ID)²/2` → `ID²−16ID+49=0` → ราก `4.127` หรือ `11.873`; ราก `11.873` ให้ `VGS=−8.873 < VP` **ปฏิเสธ** → `IDQ=4.127 mA, VGSQ=−1.127 V, VDSQ=6.746 V` | `IDQ=4.127, VGSQ=−1.127, VDSQ=6.746`, `VG=3, VS=4.127, VD=10.873`, `valid` | **PASS** |
| **EE04** d-MOSFET Fixed: `VDD=15, RD=0.5, VGG=+1, IDSS=8, VP=−4` | `VGS=+1 V` (d-MOSFET อนุญาต VGS บวก); `ID=8(1−1/(−4))²=8(1.25)²=12.5 mA`; `VDS=15−12.5×0.5=8.75 V ≥ VGS−VP=5 V` | `IDQ=12.5, VGSQ=1, VDSQ=8.75`, `valid` | **PASS** |
| **EE07** e-MOSFET Fixed: `VDD=15, RD=2, VGG=+4, VT=2, K=1` | `VGS=4>VT=2`; `ID=1(4−2)²=4 mA`; `VD=15−4×2=7 V`; `VDS=7 ≥ VGS−VT=2 V` | `IDQ=4, VGSQ=4, VDSQ=7`, `valid` | **PASS** |
| **EE08** e-MOSFET Divider: `VDD=15, RD=2, RS=0.5, R1=200, R2=100, VT=2, K=0.5` | `VG=5 V`; `ID=0.5(3−0.5ID)²` → `ID²−20ID+36=0` → ราก `2` หรือ `18`; `18` ให้ `VGS=−4≤VT` **ปฏิเสธ** → `IDQ=2 mA, VGSQ=4 V, VDSQ=10 V` | `IDQ=2, VGSQ=4, VDSQ=10`, `VG=5, VS=1, VD=11`, `valid` | **PASS** |
| **EE09** e-MOSFET Feedback: `VDD=12, RD=2, VT=2, K=1` | `VGS=VD=12−2ID`; `ID=(10−2ID)²` → `4ID²−41ID+100=0` → ราก `4` หรือ `6.25`; `6.25` ให้ `VGS=−0.5≤VT` **ปฏิเสธ** → `IDQ=4 mA, VGSQ=4 V, VDSQ=4 V ≥ 2 V` | `IDQ=4, VGSQ=4, VDSQ=4`, `VG=VD=4`, `valid` | **PASS** |

---

## 3. Graphical Q-point Consistency (ER-04)

ตรวจจากข้อมูลชุดเดียวกันที่ส่งกลับไปวาดบน Chart.js (ทุกกรณี EE01–EE09 ผ่าน):

- **Transfer + Bias intersection:** เส้น `Device transfer curve` (`VGS–ID` ตาม Shockley หรือ square-law) ตัดเส้น `Bias relation line` ที่ `(VGSQ, IDQ)` ตรงกับตัวเลขที่แสดง
  - ตัวอย่าง EE03: ที่ `VGSQ=−1.127017 V` เส้น bias `(3−VGS)/1 = 4.127017 mA` = ค่า Shockley `8(1−(−1.127017)/(−4))² = 4.127017 mA`
  - Fixed bias (EE01/EE04/EE07): เส้น bias เป็นเส้นตั้งที่ `VGS=VG` และตัด transfer ที่ `IDQ`
  - Feedback (EE09): bias line `ID=(VDD−VGS)/RD` ตัด transfer ที่ `(4 V, 4 mA)`
- **DC Drain Load Line:** เส้น `ID=(VDD−VDS)/(RD+RS)` จุด `(VDSQ, IDQ)` อยู่บนเส้นทุกกรณี
  - ตัวอย่าง EE02: `VDS=15−2×(2+1)=9 V` ที่ `ID=2 mA` และ `VD−VS=11−2=9 V` ตรงกัน
  - ตัวอย่าง EE09: `VDS=12−4×2=4 V` ที่ `ID=4 mA` ตรงกับ `VG=VD=VGS=4 V`

หลักฐาน: screenshot ทุกไฟล์ใน `screenshots/lab06/` แสดงกราฟ 2 อันพร้อมจุด Q ที่คำนวณจริง

---

## 4. Parameter Sensitivity (Input → Expected → Observed → PASS/FAIL)

| การเปลี่ยนค่า | ทิศทางที่คาด (เหตุผลทางวิศวกรรม) | Observed (Web UI) | Result |
|---|---|---|---|
| **EE02 `RS`: 1 → 2 kΩ** (`01_EE02_full.png` → `12_EE02_sensitivity_RS2.png`) | เส้น bias `ID=(0−VGS)/RS` คล้อยลง (ความชัน −1 → −0.5 mA/V), negative feedback แรงขึ้น → `IDQ` ลด, `VGSQ` เป็นลบมากขึ้น, `VDSQ` สูงขึ้น | `IDQ: 2 → 1.219 mA`, `VGSQ: −2 → −2.438 V`, `VDSQ: 9 → 10.123 V` | **PASS** |
| **EE07 `VGG`: 4 → 1 V** (`11_EE07_cutoff_VGG1.png`) | `VGS=VGG=1 V ≤ VT=2 V` → e-MOSFET ตัดการนำ (cutoff) `ID≈0`, `VDS=VDD=15 V` | `status=cutoff`, `IDQ=0`, `VGSQ=1`, `VDSQ=15`, ข้อความอธิบาย VT | **PASS** |
| **EE02 `VDD`: 15 → 6 V** (`10_EE02_warning_low_VDD.png`) | จุดตัด transfer/bias ไม่เปลี่ยน (`IDQ=2 mA`) เพราะไม่ขึ้นกับ VDD แต่ load line ขยับ → `VDS=6−2×3=0 V < VGS−VP=2 V` ต้องเตือนว่าโมเดล saturation ใช้ไม่ได้ | `status=warning`, `IDQ=2, VGSQ=−2, VDSQ=0`, ข้อความ `Region warning: VDS=0.0 V < VGS-VP=2.0 V` | **PASS** |

---

## 5. Model Limits & Warnings (ER-02 / ER-06)

ระบบ **ไม่ประกาศ VALID** เมื่อเงื่อนไขไม่ครบ:

| กรณี | ผล / สถานะ | เหตุผลทางอิเล็กทรอนิกส์ |
|---|---|---|
| `EE02, VDD=6 V` | `WARNING / Not reliable` | `VDS=0 V < VGS−VP=2 V` → อยู่ใน ohmic/triode ไม่ใช่ saturation สมการ Shockley ที่ใช้สมมติฐาน pinched-off channel จึงยืนยัน Q ไม่ได้ |
| `EE07, VGG=1 V` | `CUTOFF` | `VGS=1 V ≤ VT=2 V` → ไม่มี inverse layer, `ID≈0 mA` (ห้ามใช้ Shockley แทน e-MOSFET) |
| `EE01, VGG=+1 V` | `INVALID INPUT` | N-JFET ต้องไม่ให้ gate-forward bias (`VGS>0`) เพราะ PN รอยต่อ gate–channel จะนำไฟฟ้า เกินขอบเขตโมเดล |
| `EE08, R1=100, R2=100` | `WARNING / Not reliable` | `VG=7.5 V` ทำให้ `VGS≈5.099 V, ID≈4.802 mA, VDS≈2.995 V < VGS−VT≈3.099 V` → ออกจาก saturation |
| `EE02, VDD=3 V` | `WARNING / Not reliable` | `VDS=−3 V` (เป็นไปไม่ได้ทางฟิสิกส์สำหรับวงจรนี้) พร้อมข้อความเตือนว่า input ไม่สมเหตุสมผล |

---

## 6. คำตอบสรุปการเรียนรู้ (Lab 06)

1. **จุดตัด Transfer Characteristic กับ Bias Line ให้ผลทางวิศวกรรมอะไร?**
   คือจุดทำงาน DC `(VGSQ, IDQ)` ที่อุปกรณ์ (สมการ_transfer) ให้กระแสเท่ากับที่วงจรไบอัสจ่าย/กำหนดได้พอดีในเวลาเดียวกัน ถ้าไม่มีจุดตัดที่เป็น physical root (เช่น รากที่ `VGS<VP` หรือ `VGS≤VT`) วงจรจะอยู่ใน cutoff หรือใช้โมเดลไม่ได้

2. **ทำไม e-MOSFET ต้องพิจารณา `VT` และ gate bias ต่างจาก JFET?**
   JFET/d-MOSFET เป็น depletion device ที่มี channel เดิมอยู่แล้ว แม้ `VGS=0` ก็ยังนำ (`ID=IDSS`) และใช้ Shockley อ้างอิง `VP<0` ส่วน e-MOSFET ไม่มี channel เดิม ต้องสร้าง inversion channel ด้วย `VGS>VT` จึงใช้ `ID=K(VGS−VT)²` และ `VGS≤VT` คือ cutoff นอกจากนี้ gate ของ MOSFET แยกฉนวนด้วย oxide ทำให้ `IG≈0` และรองรับ `VGS` บวกได้โดยไม่ forward-bias gate เหมือน PN junction ของ JFET

3. **การเปลี่ยน `RS` ส่งผลต่อเส้น bias และ Q อย่างไร?**
   ใน Self-Bias/Divider `VGS = VG − ID·RS` → เส้น bias บนแกน `VGS–ID` มีความชัน `−1/RS` (mA/V) เมื่อ `RS` เพิ่ม เส้นคล้อยลง เกิด negative feedback ที่แรงขึ้น ทำให้ `IDQ` ลด, `VGSQ` เป็นลบมากขึ้น และ `VDSQ = VDD − IDQ(RD+RS)` สูงขึ้น (ยกเว้นกรณีที่ไปตก region warning)

4. **Feedback Bias กับ Self-Bias ต่างกันอย่างไรในการกำหนด `VGS`?**
   Self-Bias กำหนด `VG≈0` (gate ลงกราวด์ผ่าน RG) แล้วให้ `VGS = −ID·RS` หรือใช้ `RS` สร้างแรงดัน source เอง ส่วน Drain-Feedback (EE09) ต่อ gate เข้ากับ drain ผ่าน RG และ source ลงกราวด์ (RS=0) ทำให้ `VGS = VG ≈ VD = VDD − ID·RD` คือ Q ถูกกำหนดจากแรงดัน drain ที่ลดลงตามกระแสเอง ไม่ได้มาจากแรงดันที่ source

5. **ทำไมผล Q จากสมการเดียวอาจไม่ใช่ Q ที่ใช้งานได้จริง?**
   เพราะสมการ transfer/square-law ตั้งสมมติฐานว่าอุปกรณ์อยู่ใน saturation ต้องตรวจเพิ่มว่า `VDS ≥ VGS−VP` (JFET/d-MOSFET) หรือ `VDS ≥ VGS−VT` (e-MOSFET) ด้วย ถ้า `VDD` ต่ำหรือ `RD/RS` ใหญ่เกินไป จุดตัดทางคณิตศาสตร์อาจให้ `VDS` ต่ำจน device อยู่ใน ohmic/triode (หรือ `VDS<0`) ทำให้กระแสจริงไม่เป็นไปตามสมการที่ใช้ นอกจากนี้ยังต้องปฏิเสธรากที่อยู่นอกช่วง physical (`VGS>0` ใน JFET, `VGS<VP` หรือ `VGS≤VT`) และแจ้ง cutoff/invalid แทนการรายงาน SUCCESS ปลอม

---

## 7. วิธีเปิดระบบและแหล่งหลักฐาน

```bash
cd jfet-analyzer
python -m pip install flask matplotlib numpy
python app.py
# เปิด http://127.0.0.1:5006
```

- หน้าเว็บ: เลือกกรณี EE01–EE09 → แก้พารามิเตอร์ (มีหน่วยกำกับ) → ผลคำนวณ สมการ สถานะ วงจร SVG และกราฟ 2 อันอัปเดตสด
- หลักฐานจาก Web UI จริง: `screenshots/lab06/01_EE02_full.png` … `12_EE02_sensitivity_RS2.png`
- หลักฐาน Lab 05 (CLI + transfer curve): `screenshots/` และ `docs/validation.md`
