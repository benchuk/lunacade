# LUNACADE Hardware Design (Rev 0.1)

Open-source dual-screen clamshell handheld console designed for JLCPCB assembly (with hand-solder-friendly footprints where practical) and off-the-shelf AliExpress parts.

## Architecture Overview

LUNACADE splits its electronics across two PCBs connected through a hollow clamshell hinge via a 24-pin 0.5 mm FFC ribbon cable (routed in a rolling loop):

1. **`lunacade-main/` — Main Board (Bottom Half, 144 × 88 mm, 4-Layer JLCPCB Stackup)**
   - **MCU:** `ESP32-S3-WROOM-1-N16R8` (Dual-core LX7 240 MHz, 16 MB Flash, 8 MB Octal PSRAM, WiFi 4 + BLE, native USB 1.1 OTG).
   - **Power Path & Regulation:** USB-C (5 V with 5.1 kΩ CC1/CC2 & `USBLC6-2SC6` ESD) → `TP4056` 1 A LiPo charger + `AO3401A`/`SS34` load-sharing power path → `TPS63020` high-efficiency buck-boost 3.3 V (>2 A) regulator → solid 3.3 V rail across the full 3.0–4.2 V LiPo discharge curve.
   - **Bottom Display & Touch:** 3.2" IPS 320×240 (ST7789V/ILI9341) on SPI3 + 4-wire resistive touch via `TSC2007` (I2C @ `0x48`).
   - **Controls:** `PCA9555` 16-bit I2C I/O expander (`0x20`) handling D-Pad (4), ABXY (4), L/R shoulders (2), Start, Select, Home, plus `TOUCH_INT`, `TOP_LCD_CS`, and `LCD_RST`. Dual analog sticks connected to 4× ESP32-S3 **ADC1** channels (never ADC2, avoiding WiFi conflicts).
   - **Audio:** `MAX98357A` I2S 3.2 W Class-D mono amplifier → JST-PH 2-pin 8 Ω speaker.
   - **Storage:** Push-push microSD socket (`TF-01A`) sharing SPI3 with dedicated `SD_CS`.
   - **Lid Sensor:** `DRV5032` Hall-effect switch on RTC-capable `GPIO7` for automatic sleep/wake when folding the clamshell.
   - **Hinge Interconnect:** 24-pin 0.5 mm FFC connector carrying the 8-bit i80 parallel bus to the top screen with interleaved GND shields.

2. **`lunacade-top/` — Top Display Adapter Board (Top Lid, 70 × 28 mm, 2-Layer JLCPCB)**
   - **Hinge Interconnect:** 24-pin 0.5 mm FFC connector matching `lunacade-main` pin-for-pin.
   - **Top Display Interface:** 40-pin 0.5 mm FPC connector (`FPC-05F-40PH20`) for the 3.5" IPS 480×320 ST7796S 8-bit 8080 parallel panel.
   - **Backlight Driver:** Local `AO3400A` N-MOSFET low-side PWM switch driven from `TOP_BL_PWM` with `VBAT_SYS` power feed and current-limiting resistor.
   - **Decoupling & Mechanical:** Bulk + ceramic decoupling on 3V3 and VBAT_SYS, 4× M2 mounting holes, and silkscreen alignment target for the lid-sensor neodymium magnet.

## Power Budget Estimate

| Subsystem | Typical Active | Peak |
|---|---|---|
| ESP32-S3-WROOM-1 (240 MHz + WiFi TX) | 110 mA | 380 mA |
| Top 3.5" IPS LCD + Backlight (75% PWM) | 75 mA | 100 mA |
| Bottom 3.2" IPS LCD + Backlight (50% PWM) | 45 mA | 70 mA |
| MAX98357A Audio Amp + 8 Ω Speaker | 50 mA | 300 mA |
| PCA9555 + TSC2007 + DRV5032 + Sticks + SD | 20 mA | 60 mA |
| **Total (at 3.3 V / VBAT_SYS)** | **~300 mA** | **~910 mA** |

- **Regulator headroom:** `TPS63020` delivers up to 2.0 A continuous (>2.5 A peak) at 3.3 V from 3.0–4.2 V LiPo (>90% efficiency).
- **Estimated battery life (3000 mAh LiPo):** ~8–9 hours active gameplay; >2 weeks in deep sleep (lid closed).

## Signal Integrity & Layout Notes

- **ESP32-S3 Antenna Keepout:** Placed at the top-right perimeter edge with copper poured out under the PCB antenna on all 4 layers.
- **4-Layer Stackup (`lunacade-main`):** `F.Cu` (Signals + Top Components) / `In1.Cu` (Solid GND Plane) / `In2.Cu` (3V3 + VBAT_SYS Power) / `B.Cu` (Signals + Bottom Passives).
- **USB Differential Pair:** `USB_D+` and `USB_D-` routed short and matched from `TYPE-C-31-M-12` through `USBLC6-2SC6` ESD array to `GPIO19/20`.
- **i80 Parallel Bus through FFC:** `TOP_WR` (20 MHz strobe) is flanked by GND pins (14 and 16) on the 24-pin FFC, and data nibbles D0–D3 / D4–D7 are separated by GND (pin 9) to minimize crosstalk across the hinge.

## Directory Contents

- `PINOUT.md` — Complete ESP32-S3-N16R8, PCA9555, and 24-pin FFC pinout tables.
- `BOM.md` & `BOM.csv` — Verified JLCPCB/LCSC SMT/THT BOM + verified AliExpress off-board parts list.
- `lunacade-main/` — KiCad 9/10 project, multi-block schematic, and 4-layer PCB.
- `lunacade-top/` — KiCad 9/10 project, schematic, and 2-layer PCB.
- `renders/` — Exported schematic PDFs, PNG previews, and PCB top/bottom renders.
