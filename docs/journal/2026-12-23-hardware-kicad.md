# 2026-12-23 — LUNACADE Hardware Design in KiCad (Rev 0.1)

**Milestone:** Complete Rev 0.1 hardware architecture, conflict-free pinout, verified LCSC + AliExpress BOM, and two ERC/DRC-clean KiCad 9/10 projects (`lunacade-main` and `lunacade-top`) ready for review and JLCPCB prototyping.

---

## 1. Two-Board Clamshell Architecture

Following Ben's v0.2 master plan, LUNACADE splits its electronics across two boards linked through a hollow clamshell hinge by a **24-pin 0.5 mm Type-A FFC** routed in a rolling loop:

1. **`lunacade-main` (Bottom Half — 144 × 88 mm, 4-Layer JLCPCB Stackup)**
   - **Layers:** `F.Cu` (Components & vertical routing) / `In1.Cu` (Solid GND plane) / `In2.Cu` (Solid 3V3 plane) / `B.Cu` (Horizontal signal highways).
   - **MCU:** `ESP32-S3-WROOM-1-N16R8` (C2913202 — 16 MB Flash, 8 MB Octal PSRAM, WiFi 4 + BLE, native USB 1.1 OTG). Placed near the top-right edge with a dedicated 4-layer **WiFi antenna keepout** cutout.
   - **Power Path:** USB-C 16-pin (`TYPE-C-31-M-12`, 5.1 kΩ CC1/CC2, `USBLC6-2SC6` ESD) → `TP4056` 1 A LiPo charger + `AO3401A` P-MOSFET / `SS34` Schottky load-sharing power path → `MSK12C02` power switch → `TPS63020` (>2 A buck-boost 3.3 V regulator with 1.5 µH inductor). Using a true **buck-boost** instead of a plain buck keeps the 3.3 V rail rock-solid from 4.2 V all the way down to 3.0 V LiPo cutoff, even during WiFi TX + dual-screen backlight peaks (~910 mA peak, ~300 mA typical).
   - **Controls:** `PCA9555PWR` 16-bit I2C I/O expander (`0x20`) handles all 13 gameplay/system buttons (D-Pad, ABXY, L/R, Start, Select, Home) plus `TOUCH_INT`, `TOP_LCD_CS`, and shared `LCD_RST`. Its active-low `IO_INT` connects to RTC-capable `GPIO10`. Dual PSP-2000 analog sticks connect to 4× **ADC1** pins (`GPIO1, 2, 4, 5`).
   - **Bottom Display & Touch:** 3.2" IPS 320×240 SPI display + 4-wire resistive touch via `TSC2007IPWR` (I2C @ `0x48`), with local `AO3400A` PWM backlight dimming.
   - **Audio, Storage & Lid Sensor:** `MAX98357A` I2S 3.2 W Class-D amp → 8 Ω JST-PH speaker; `TF-01A` push-push microSD on shared SPI3 with dedicated `SD_CS`; `DRV5032` Hall-effect lid switch on RTC-capable `GPIO7` for automatic sleep/wake when folding the lid.

2. **`lunacade-top` (Top Lid — 74 × 38 mm, 2-Layer JLCPCB)**
   - Bridges the 24-pin 0.5 mm hinge FFC (`ZX-0.5FPC-2H-QFX24P`) directly to the 40-pin 0.5 mm FPC (`FPC-05F-40PH20`) of the 3.5" IPS 480×320 ST7796S 8-bit 8080 parallel display.
   - Includes local `AO3400A` low-side PWM backlight MOSFET, 10 Ω current limiter fed from `VBAT_SYS`, bulk/ceramic decoupling on 3V3 and VBAT_SYS, 4× M2 mounting holes, and a silkscreen alignment box for the lid-sensor neodymium magnet.

---

## 2. Engineering Pitfalls Explicitly Avoided

- **ESP32-S3-N16R8 Octal PSRAM Conflict:** `GPIO35`, `GPIO36`, and `GPIO37` are internally occupied by the 8 MB Octal PSRAM on the N16R8 module. All three are strictly marked `no_connect` in the schematic and left unconnected on the PCB.
- **ESP32-S3 ADC2 vs. WiFi Conflict:** ADC2 cannot be read reliably while WiFi is active. All 5 analog channels (Left X/Y, Right X/Y, and Battery Voltage Divider) are assigned exclusively to **ADC1** (`GPIO1, 2, 4, 5, 6`).
- **Strapping Pin Safety:** `GPIO0` has a 10 kΩ pull-up + BOOT button; `GPIO45` (`BOT_BL_PWM`) and `GPIO46` (`I2S_DOUT`) both carry 10 kΩ pull-downs so they stay reliably LOW at boot.
- **20 MHz Parallel Bus Across the Hinge:** On the 24-pin FFC, the 20 MHz `TOP_WR` strobe (pin 15) is flanked by `GND` on pins 14 and 16, and the 8-bit data bus is split into two 4-bit nibbles separated by `GND` on pin 9, with outer `GND` shields on pins 1 and 24.

---

## 3. Automated Verification Results (`kicad-cli 9.0.2`)

| Board | Layers & Size | ERC Errors | DRC Errors | Unconnected Items | Notes |
|---|---|---:|---:|---:|---|
| `lunacade-main` | 4-Layer, 144 × 88 mm | **0** | **0** | **0** | 74/74 signal nets routed; solid GND & 3V3 inner planes; 10 minor silkscreen/courtyard warnings |
| `lunacade-top` | 2-Layer, 74 × 38 mm | **0** | **0** | **0** | 0 warnings; solid B.Cu GND plane; non-crossing 12-line i80 bus channel |

*(Note: ERC may report benign `footprint_link_issues` warnings on a machine where the stock KiCad footprint libraries are not installed; these clear automatically when the project is opened in KiCad with the standard libraries available, e.g. KiCad 10 on macOS.)*

---

## 4. BOM Cost Summary (Verified LCSC + AliExpress)

- **JLCPCB / LCSC Board Electronics (Main + Top):** ~$14.43 (5×) / ~$10.35 (50×)
- **Off-Board AliExpress Parts (2× IPS displays, 3000 mAh LiPo, 2× PSP sticks, speaker, 24P FFC, hinges, M2 hardware, magnet):** ~$27.05 (5×) / ~$21.20 (50×)
- **JLCPCB PCBs + Amortized PCBA + 3D-Printed Case:** ~$8.50 (5×) / ~$5.00 (50×)
- **Total Estimated Unit Cost:** **~$49.98 @ 5 units** / **~$36.55 @ 50+ units** (right on target with PLAN.md v0.2!).

---

## 5. Saved Blog & Video Assets

All high-resolution renders are saved in `hardware/renders/`:
- `lunacade-main-sch.pdf` & `lunacade-main-sch.png`
- `lunacade-top-sch.pdf` & `lunacade-top-sch.png`
- `lunacade-main-3d-top.png` & `lunacade-main-3d-bottom.png` (3D raytraced board renders)
- `lunacade-top-3d.png`
- `lunacade-main-pcb-top.png`, `lunacade-main-pcb-bottom.png`, `lunacade-top-pcb.png` (2D copper SVG→PNG exports)

**Next Step:** Review `hardware/` in KiCad 10, confirm display FPC pinout against the exact ordered AliExpress sample panels, and then move into FreeCAD enclosure design!
