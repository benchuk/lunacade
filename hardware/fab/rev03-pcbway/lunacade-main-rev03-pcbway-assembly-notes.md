# LUNACADE Main Board Rev 0.3 — PCBWay Turnkey PCBA Notes & Pre-Fabrication Engineering Audit

> **STOP / ENGINEERING HOLD — DO NOT FABRICATE REV 0.3 GERBERS AS-IS!**
>
> A rigorous pre-fabrication engineering audit uncovered **critical schematic, footprint, component-rating, and polarity blockers** in Rev 0.3. The files in this folder provide the **maximum-assembly PCBWay BOM & CPL** (85 of 85 board components factory-assembled, including `U1` `ESP32-S3-WROOM-1-N16R8`), with `D1/D2/D3` polarity and `U7/D3` BOM part numbers already corrected in the CSVs. **However, the KiCad schematic and PCB layout must be revised (Rev 0.4) before releasing Gerbers to PCBWay.**

---

## 1. Fabrication Package Contents (`hardware/fab/rev03-pcbway/`)

| File | Description |
|---|---|
| `lunacade-main-rev03-gerbers.zip` | Exact copy of Rev 0.3 4-layer Gerbers + Excellon drill from `rev03/` (untouched) |
| `lunacade-main-rev03-pcbway-bom.csv` | Full-assembly PCBWay BOM — **35 line items, 85 components** (80 SMD + 5 THT, including `U1`, `J6`, `J7`, `J8`) |
| `lunacade-main-rev03-pcbway-cpl.csv` | Verified 1:1 Pick-and-Place CPL (**85 rows**) with `D1/D2/D3` corrected to `180.0°` |
| `lunacade-main-rev03-pcbway-assembly-notes.md` | This document |

### Component Breakdown
- **Factory-assembled by PCBWay:** **85 components** (80 SMD + 5 THT: `J4`, `J5`, `J6`, `J7`, `J8` — note `J4/J5` footprint mismatch below).
- **Non-assembled mechanical PCB features:** **6× NPTH M2 mounting holes** (`H1–H6`, 2.2 mm drill).
- **Off-board / manual final assembly (Ben):**
  1. Top Display: 3.5" IPS 480×320 `ST7796S` 40-pin 0.5 mm FPC parallel LCD (`AliExpress 32634751390`) + 40-pin 0.5 mm FFC hinge extension cable/coupler
  2. Bottom Display: 3.2" IPS 320×240 `ILI9341` SPI + Resistive Touch LCD (`AliExpress 1005010394764626`)
  3. Battery: 3.7 V 3000 mAh LiPo cell w/ PCM & JST-PH 2.0 plug (plugs into `J4`)
  4. Analog Thumbsticks: 2× PSP-2000 3D analog thumbsticks (connect to `J7`/`J8`)
  5. Speaker: 8 Ω 1 W / 2 W mini speaker w/ JST-PH 2.0 plug (plugs into `J5`)
  6. Enclosure: 3D-printed clamshell housing + snap-in hinge pins
  7. Lid Magnet: N52 neodymium magnet (for `U8` `DRV5032`)
  8. Fasteners: 8× M2 brass heat-set inserts + 8× M2 hex socket screws

---

## 2. CRITICAL BLOCKERS (Must Fix in KiCad Before PCBWay Fabrication)

### B1. Wrong IC Packages & Pinouts on 4 Major ICs (`U6`, `U4`, `U3`, `U8`)
- **`U6` (`TPS63020DSJR`, `C15483`):** Official TI datasheet (`SLVS916I`) is a **14-pin VSON-14 (`DSJ`, 3×4 mm, 0.5 mm pitch) + Exposed Thermal Pad (PGND)**. Rev 0.3 schematic and PCB use a **10-pin 1.0 mm SOIC** with completely wrong pin numbers and no EP.
- **`U4` (`MAX98357AETE+T`, `C910544`):** Official ADI datasheet is a **16-pin TQFN (3×3 mm, 0.5 mm pitch, 4 pins/side) + Exposed Pad**, with `BCLK = Pin 16` and `LRCLK = Pin 14`. Rev 0.3 uses a **12-pin 0.95 mm SOIC** with `BCLK = Pin 5` and `LRCLK = Pin 6`.
- **`U3` (`TSC2007IPWR`, `C38398`):** Official TI datasheet (`SBAS405A`) TSSOP-16 is **0.65 mm pitch** with `PENIRQ = Pin 10`, `SDA = Pin 11`, `SCL = Pin 12`, `A1 = Pin 13`, `A0 = Pin 14`. Rev 0.3 PCB uses **0.95 mm pitch** (2.1 mm too long!) AND puts `PENIRQ/SDA/SCL` on pins `14/15/16` (`A0/NC/AUX`).
- **`U8` (`DRV5032AJDBZR`, `C266120`):** Official TI datasheet `DBZ` (SOT-23) is **Pin 1 = VCC, Pin 2 = OUT, Pin 3 = GND**. Rev 0.3 wires Pin 2 = GND and Pin 3 = `HALL_LID` (TO-92 pinout), shorting `OUT` to `GND`.

### B2. Synthetic / Physically Incompatible PCB Footprints (`U2`, `U5`, `J1`, `J2`, `J3`, `J4/J5`, `SW1`, `SW2–SW16`)
- **`U2` (`PCA9555PWR`, `C2864778`):** Real TSSOP-24 is **0.65 mm pitch**; Rev 0.3 PCB is **0.95 mm pitch** (3.3 mm too long!).
- **`U5` (`TP4056-42-ESOP8`, `C16581`):** Missing bottom Exposed Thermal Pad (EP). At 1 A charge from 5 V to 3.0 V (`P = 2.0 W`), ngspice thermal check gives `T_J ≈ 265 °C` without EP vs `115 °C` with EP + thermal vias.
- **`J1` (`TYPE-C-31-M-12`, `C165948`):** Rev 0.3 PCB has only 8 pads at 1.0 mm pitch and zero THT shield legs; real part has 16-pin 0.5 mm SMD layout + 4 THT shell tabs.
- **`J2` (`TF-01A`, `C91145`):** Rev 0.3 PCB has 9 pads in a straight row at 1.1 mm pitch with zero mechanical shell pads.
- **`J3` (`FPC-05F-40PH20`, `C2856812`):** Missing 2 side mechanical anchor/retention tabs (risk of ripping 0.28 mm signal pads off PCB on FFC insertion).
- **`J4, J5` (`WAFER-PH2.0-2PWB`, `C3029440`):** BOM part `C3029440` is **SMD Right-Angle**, while Rev 0.3 PCB has **2.0 mm THT drill holes**.
- **`SW1` (`MSK12C02`, `C431540`):** Rev 0.3 PCB has 3 symmetric 2.0 mm pads and no 4 mounting tabs; real `MSK12C02` has asymmetric pin spacing + 4 shield tabs.
- **`SW2–SW16` (`TS-1187A-B-A-B`, `C318884`):** Rev 0.3 PCB has 2 pads instead of 4 pads.

### B3. Component Rating & Schematic Failures
- **`SW1` (`MSK12C02`, `C431540`) Current Rating:** Rated for **50 mA max** on LCSC, but wired in series with the **1.5–2.0 A** `VBAT_RAW_SYS → VBAT_SYS` main power rail! Must switch `TPS63020 EN` (low-current signal) or use a ≥2 A power slide switch.
- **`R32` & `R21` (`10 Ω` 0603 `0.1 W`, `C22859`) Overheating on USB:** Verified via ngspice (`06_rev03_backlight_thermal.cir`): at `VBAT_SYS = 4.67 V` (USB-C plugged in) and 100% duty, `I_LED = 181.9 mA` and **`P_R32 = 330.9 mW` (3.3× over 0603 100 mW limit!)**; even at 4.2 V battery 100% duty, `P_R32 = 200.4 mW` (2.0× over). Upgrade to 1206 0.5 W or power LED anode from 3.3 V with a smaller resistor.
- **`U7` BOM Part Mismatch:** Rev 0.3 BOM had `C20615829` (`SRV05-4A`), which is NOT pass-through and would open-circuit `USB_D+`/`USB_D-`. Fixed in this PCBWay BOM to `C7519` (`USBLC6-2SC6`).
- **`J6` Bottom 3.2" LCD Connector Mismatch:** Schematic specifies 18-pin 2.54 mm, PCB builds 18-pin **2.0 mm** THT; neither matches a standard 14-pin 2.54 mm `ILI9341` SPI module nor an 18-pin 0.8 mm bare FPC.
- **Power Trace Widths:** `VBUS`, `VBAT`, `VBAT_RAW_SYS`, `VBAT_SYS`, `SW_L1`, `SW_L2` are routed with **0.14–0.22 mm** traces (IPC-2152 limit ~0.4–0.7 A for 10 °C rise). High-current & switching nodes need ≥0.8–1.5 mm copper pours.

---

## 3. Polarity, Rotation & Silkscreen Notes (PCBWay DFA)
- **`D1` (`SS34`), `D2` (`LED_RED`), `D3` (`LED_GRN`):** Rev 0.3 PCB wired Anode = Pad 1 (left) and Cathode = Pad 2 (right). Because standard EIA-481 0° tape-and-reel places Cathode on the left, **`D1`, `D2`, and `D3` have been rotated to `180.0°` in `lunacade-main-rev03-pcbway-cpl.csv`**.
- **Missing Silkscreen Polarity Markers:** **0 of 80 SMD footprints** on Rev 0.3 have Pin-1 dots or cathode bars on `F.SilkS`. Add Pin-1 dots and cathode bars in Rev 0.4 before releasing to PCBWay.
- **Via Annular Ring:** Current vias are `0.52 mm OD / 0.30 mm drill` (**0.11 mm annular ring**), slightly below PCBWay's standard **0.13 mm** (5 mil) target; increase via OD to `0.56–0.60 mm` in Rev 0.4.
- **Wi-Fi Antenna Keepout:** `U1` (`ESP32-S3-WROOM-1`) PCB antenna spans `y = 10.56..17.56 mm`, while `In1.Cu`/`In2.Cu` keepouts stop at `y = 15.0 mm` (2.5 mm overlap). Extend keepout to `y = 18.0 mm` (or move `U1` closer to top edge so antenna overhangs/clears completely).
