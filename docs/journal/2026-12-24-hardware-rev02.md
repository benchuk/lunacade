# 2026-12-24 — Hardware Rev 0.2 & JLCPCB Fabrication Package

## Summary
Completed **LUNACADE Hardware Rev 0.2** in KiCad 9, resolving both SPICE-flagged Rev 0.1 findings while preserving 100% mechanical compatibility with the 3D-printed clamshell enclosure and printed click-detent hinge (board outlines `144 × 88 mm` and `74 × 38 mm`, mounting holes, and connector coordinates are untouched). A complete backup of Rev 0.1 remains preserved outside the repository.

## Hardware Changes
1. **Power-Path Gate Pulldown (`R6` / `R_GPD`):** Changed from `100 kΩ` (`C25803`) to `10 kΩ` (`C25804`, UNI-ROYAL `0603WAF1002T5E`, JLCPCB Basic, in stock). Eliminates the `SS34` Schottky reverse-leakage body-diode dip on USB-C unplug.
2. **20 MHz i80 Hinge FFC Series Damping (`R22–R31`):** Added 10× `47 Ω` 0603 ±1% series source-termination resistors (`C23182`, UNI-ROYAL `0603WAF470JT5E`, JLCPCB Basic, in stock) adjacent to `U1` (`ESP32-S3-WROOM-1-N16R8`) on all 10 ESP32-S3-driven parallel bus lines (`TOP_D0..D7`, `TOP_WR`, `TOP_DC`).
   - `TOP_LCD_CS` and `LCD_RST` are driven by the `PCA9555` I2C I/O expander (`U2`) at slow I2C rates and intentionally omit series resistors. There is no `RD` line on the 24-pin FFC.
3. **Revision & Silkscreen Updates:** Updated schematic title blocks, PCB title blocks, and front silkscreen on both `lunacade-main` and `lunacade-top` to **Rev 0.2**.
4. **Firmware Recommendation Retained:** Cap `TOP_BL_PWM` at ≤70% duty cycle when USB-C power is connected (`VBAT_SYS ≈ 4.67 V`) to keep backlight brightness and LED current uniform.

## Verification Results
- **KiCad 9 ERC & DRC:**
  - `lunacade-main`: **ERC = 0 errors** (24 missing-library footprint warnings), **DRC = 0 errors** (10 warnings), **0 unconnected pads** (84/84 nets routed).
  - `lunacade-top`: **ERC = 0 errors** (2 warnings), **DRC = 0 errors** (0 warnings), **0 unconnected pads**.
- **`ngspice` Re-Verification (5/5 PASS):**
  - Circuit 01 (`R_GPD = 10 kΩ`): `V_SYS_min = 3.639 V` (vs `2.963 V` in Rev 0.1), `VBUS_floor = 0.250 V` (vs `2.525 V`), `V_SYS_batt = 3.653 V`, `I_BAT` on USB = `0.000 mA`.
  - Circuit 05 (`47 Ω` series termination at 20 MHz over 120 mm FFC): `V_peak = 3.393 V` (+93 mV overshoot vs +1582 mV undamped), `V_trough = -0.093 V` (-93 mV undershoot vs -1580 mV undamped), `t_r = 1.76 ns` (strictly inside `ST7796S` -0.3 V to +3.6 V limits).

## JLCPCB Fabrication Package (`hardware/fab/rev02/`)
- `lunacade-main-rev02-gerbers.zip` (4-layer Gerbers + Excellon drills)
- `lunacade-main-rev02-jlcpcb-bom.csv` (51 line items)
- `lunacade-main-rev02-jlcpcb-cpl.csv` (83 placements)
- `lunacade-top-rev02-gerbers.zip` (2-layer Gerbers + Excellon drills)
- `lunacade-top-rev02-jlcpcb-bom.csv` (7 line items)
- `lunacade-top-rev02-jlcpcb-cpl.csv` (9 placements)
- `lunacade-main-rev02-preview.png` (metadata-stripped 3D top render)
