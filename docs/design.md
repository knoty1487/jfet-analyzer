# Lab 05 — Design (JFET Analyzer)

## Problem Statement
โปรแกรมนี้ช่วยนักศึกษาไฟฟ้าปี 2 วิเคราะห์ N-channel JFET แบบ DC เพื่อคำนวณ Transfer Characteristic และจุดทำงาน Self-Bias ได้อย่างตรวจสอบย้อนกลับได้ ผู้ใช้ป้อนพารามิเตอร์ IDSS, VP, VGS, VDD, RD, RS (หน่วย mA, V, kΩ) แล้วโปรแกรมแสดงกราฟ `I_D-V_GS` และค่า `IDQ, VGSQ, VDSQ` พร้อมสถานะ/คำเตือน เมื่ออินพุตหรือผลลัพธ์อยู่นอกช่วงที่สมการ Shockley ใช้ได้ โปรแกรมต้องไม่แสดงผลปลอมว่าใช้งานได้

## Scope
- N-channel JFET 1 ตัว
- DC Transfer Characteristic (Shockley) และ DC Self-Bias
- รูปแบบใช้งาน: Python CLI + กราฟ matplotlib

## Functional Requirements (FR)
- **FR-01 (Transfer Input/Output):** โปรแกรมต้องรับ `IDSS` (mA) และ `VP` (V, ต้อง < 0) แล้วสร้างชุดข้อมูล `VGS` กับ `I_D` เพื่อแสดงตารางและกราฟ transfer curve
- **FR-02 (Shockley Calculation):** เมื่อ `VP <= VGS <= 0` โปรแกรมต้องคำนวณ `I_D = IDSS * (1 - VGS/VP)^2` และคืนค่า `I_D` (mA); เมื่อ `VGS <= VP` ต้องคืนค่า cutoff (`I_D ~ 0 mA`)
- **FR-03 (Self-Bias Q-point):** โปรแกรมต้องรับ `VDD, RD, RS, IDSS, VP` แล้วคำนวณ `VGS = -ID*RS` ร่วมกับ Shockley เพื่อคืน `IDQ, VGSQ, VDSQ` พร้อมสถานะ
- **FR-04 (Validation/Warning):** โปรแกรมต้องปฏิเสธ input ที่ผิด (เช่น `VP >= 0`, `IDSS <= 0`, `VGS > 0`) และต้องแสดง warning เมื่อ `VDS < VGS - VP` (ไม่เข้าเงื่อนไข saturation)

## Non-functional Requirements (NFR)
- **NFR-01 (Units):** ทุก input/output ต้องระบุหน่วยชัดเจน และใช้ระบบหน่วยสอดคล้องกัน (mA, kΩ, V)
- **NFR-02 (Reproducibility):** ผู้ใช้สามารถรันคำสั่งตาม README แล้วได้ผลซ้ำได้บนเครื่องที่มี Python + matplotlib
- **NFR-03 (No false success):** กรณี input ผิดหรือโมเดลไม่ครอบคลุมต้องไม่รายงานเป็นผลสำเร็จปกติ

## Acceptance Criteria
- **AC-01:** Input `IDSS=8 mA, VP=-4 V, VGS=0 V` -> Expected `I_D = 8.0000 mA` (status valid)
- **AC-02:** Input `IDSS=8 mA, VP=-4 V, VGS=-4 V` -> Expected `I_D = 0.0000 mA` (cutoff)
- **AC-03:** Input `IDSS=8 mA, VP=-4 V, VGS=-2 V` -> Expected `I_D = 2.0000 mA` (Shockley)
- **AC-04:** Input `VDD=15 V, RD=2 kΩ, RS=1 kΩ, IDSS=8 mA, VP=-4 V` -> ได้ Q-point ที่ `VP <= VGSQ <= 0` และ `VDSQ >= VGSQ - VP` (valid saturation)
- **AC-05:** Input `VDD=6 V` (ที่เหลือเหมือน AC-04) -> โปรแกรมต้องแสดง warning ว่าไม่ผ่านเงื่อนไข saturation / model not applicable
- **AC-06:** Input `VP=4 V` หรือ `VGS=1 V` -> โปรแกรมต้อง reject พร้อมข้อความ error ที่เหมาะสม

## Out-of-Scope
- AC small-signal/gain analysis
- MOSFET/BJT
- Web UI/Flask, ngspice, GUI ซับซ้อน
- Animation, auto report export

## Input / Output Contract

| Name | Meaning | Unit | Allowed range / rule |
|---|---|---:|---|
| IDSS | drain current at VGS=0 | mA | > 0 |
| VP (VGS(off)) | pinch-off voltage | V | < 0 (N-channel) |
| VGS | gate-source voltage | V | <= 0 for valid model; > 0 rejected |
| VDD | drain supply | V | > 0 |
| RD | drain resistor | kΩ | >= 0 |
| RS | source resistor | kΩ | > 0 (self-bias) |

**Output contract**
- Transfer: `VGS (V), ID (mA), status, message`
- Self-bias: `IDQ (mA), VGSQ (V), VS (V), VD (V), VDSQ (V), region, status, message`
- Status values: `valid`, `cutoff`, `warning`, `invalid`
- Error case: raise/print clear error; no fake numeric success

## Architecture / Data Flow

```mermaid
flowchart LR
    A[User Input<br/>CLI arguments] --> B[Validate<br/>units/ranges]
    B -->|invalid| E[Error / Rejected<br/>no fake result]
    B -->|valid transfer| C1[Transfer Model<br/>jfet_model.py<br/>Shockley + loop]
    B -->|valid self-bias| C2[Self-Bias Solver<br/>self_bias.py<br/>quadratic + physical root]
    C1 --> D[Results<br/>Table + Plot PNG<br/>ID vs VGS]
    C2 --> F{Region check<br/>VDS >= VGS-VP?}
    F -->|yes| G[Valid Q-point<br/>IDQ,VGSQ,VDSQ]
    F -->|no| H[WARNING<br/>model not applicable]
    G --> I[Student Verify<br/>manual calc + cases]
    H --> I
    D --> I
```

## Module Responsibilities
- `src/jfet_model.py`: ตรวจพารามิเตอร์ JFET, คำนวณ Shockley ทีละจุด, สร้างลิสต์จุด transfer curve (ใช้ loop)
- `src/self_bias.py`: แก้สมการ self-bias (quadratic), เลือก physical root (`VP <= VGS <= 0`), คำนวณ `VDS`, ตรวจ saturation แล้วคืนสถานะ valid/warning/invalid
- `main.py`: รับ CLI input, เรียกโมดูล, แสดงตาราง/ผล, บันทึกกราฟ `outputs/transfer_curve.png`
- `docs/validation.md`: บันทึกผลรันเทียบการคำนวณมือ

## Design Decision / Approval
Design reviewed and approved by me.

เหตุผลที่เลือกโครงสร้างนี้: แยก transfer กับ self-bias ออกเป็นคนละโมดูลเพื่อทดสอบและ debug ทีละส่วนได้ (ตรงกับ Step 5/6) ใช้ CLI ง่าย ไม่เพิ่ม dependency นอกจาก matplotlib และกำหนด status/warning ชัดเจนเพื่อลดโอกาสรายงานผลผิดเป็น success
