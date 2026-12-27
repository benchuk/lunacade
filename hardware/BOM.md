# LUNACADE Verified Bill of Materials (Rev 0.2)

All LCSC part numbers below are verified against LCSC / JLCPCB Basic & Extended libraries, and all AliExpress links are verified regular product URLs.

## 1. JLCPCB SMT / THT Components (Main + Top Boards)

| Board | Ref | Part / Description | Package | Qty | LCSC Part # | JLCPCB Tier | Est. (5×) | Est. (50×) |
|---|---|---|---|---:|---|---|---:|---:|
| Main | `U1` | **ESP32-S3-WROOM-1-N16R8** (16MB Flash / 8MB Octal PSRAM) | Module-41P | 1 | **C2913202** | Extended | $4.10 | $3.50 |
| Main | `U2` | **PCA9555PWR** (16-bit I2C I/O Expander) | TSSOP-24 | 1 | **C2864778** | Extended | $0.55 | $0.38 |
| Main | `U3` | **TSC2007IPWR** (I2C 4-Wire Resistive Touch Controller) | TSSOP-16 | 1 | **C38398** | Extended | $0.95 | $0.68 |
| Main | `U4` | **MAX98357AETE+T** (I2S 3.2W Class-D Mono Amp) | TQFN-16 | 1 | **C910544** | Extended | $1.85 | $1.35 |
| Main | `U5` | **TP4056-42-ESOP8** (1A Linear LiPo Charger) | ESOP-8 | 1 | **C16581** | Basic | $0.18 | $0.11 |
| Main | `U6` | **TPS63020DSJR** (High-Eff 3.3V >2A Buck-Boost) | VSON-10 | 1 | **C15483** | Extended | $1.90 | $1.35 |
| Main | `U7` | **USBLC6-2SC6** (USB 2.0 ESD Protection) | SOT-23-6 | 1 | **C7519** | Basic | $0.14 | $0.08 |
| Main | `U8` | **DRV5032AJDBZR** (Ultra-Low-Power Hall Lid Switch) | SOT-23-3 | 1 | **C266120** | Extended | $0.55 | $0.38 |
| Main | `J1` | **TYPE-C-31-M-12** (USB-C 16-Pin Receptacle) | SMD-16P | 1 | **C165948** | Basic | $0.22 | $0.14 |
| Main | `J2` | **TF-01A** (microSD Push-Push Socket) | SMD | 1 | **C91145** | Extended | $0.32 | $0.22 |
| Main + Top | `J3`, `J1` | **ZX-0.5FPC-2H-QFX24P** (24-Pin 0.5mm FFC Hinge) | FPC-24P | 2 | **C19191113** | Extended | $0.70 | $0.44 |
| Top | `J2` | **FPC-05F-40PH20** (40-Pin 0.5mm Top LCD FPC) | FPC-40P | 1 | **C2856812** | Extended | $0.45 | $0.28 |
| Main | `J4, J5` | **S2B-PH-SM4-TB** (JST-PH 2-Pin SMD: Battery + Speaker) | PH-2P-SMD | 2 | **C295747** | Extended | $0.36 | $0.22 |
| Main | `SW1` | **MSK12C02** (Power Slide Switch) | SMD-7P | 1 | **C431540** | Basic | $0.14 | $0.09 |
| Main | `SW2–16` | **TS-1187A-B-A-B** (Tactile Switches: D-Pad, ABXY, L/R, Sys) | 5.1×5.1mm | 15 | **C318884** | Basic | $0.60 | $0.35 |
| Main | `Q1` | **AO3401A** (P-MOSFET Power-Path Load Sharing) | SOT-23-3 | 1 | **C15127** | Basic | $0.08 | $0.05 |
| Main + Top | `Q2`, `Q1` | **AO3400A** (N-MOSFET Backlight PWM Switches) | SOT-23-3 | 2 | **C20917** | Basic | $0.14 | $0.08 |
| Main | `D1` | **SS34** (3A Schottky Power-Path Diode) | SMA | 1 | **C84635** | Basic | $0.09 | $0.05 |
| Main | `L1` | **ASPIAIG-F4020-1R5M-T** (1.5 µH 4 A Shielded Inductor) | 4020 SMD | 1 | **C2045707** | Extended | $0.35 | $0.22 |
| Main | `D2, D3` | Red (`C2286`) + Green (`C72043`) Status LEDs | 0603 | 2 | **C2286 / C72043** | Basic | $0.04 | $0.02 |
| Main + Top | `R*, C*` | 0603 Basic Passives (5.1k `C23186`, 10k `C25804` incl. Rev 0.2 `R6` gate pulldown, **47Ω `C23182` ×10 Rev 0.2 `R22–R31` i80 damping**, 4.7k `C23162`, 1.2k `C22765`, 56k `C23206`, 100k `C25803`, 1k `C21190`, 10Ω `C22859`; 100nF `C14663`, 1µF `C15849`, 10µF `C19702`, 22µF `C59461`) | 0603 | 63 | Basic Set | Basic | $0.74 | $0.37 |
| **Subtotal** | | **Board Electronics (Main + Top)** | | | | | **$14.45** | **$10.36** |

---

## 2. Off-Board Components (AliExpress — Verified Listings)

| Item | Qty | Est. (5×) | Est. (50×) | Verified AliExpress Link |
|---|---:|---:|---:|---|
| 3.5" IPS 480×320 ST7796S Parallel LCD (Top) | 1 | $8.50 | $7.20 | https://www.aliexpress.com/item/32634751390.html |
| 3.2" IPS 320×240 SPI + Resistive Touch LCD (Bottom) | 1 | $6.50 | $5.40 | https://www.aliexpress.com/item/1005010394764626.html |
| 3.7 V 3000 mAh LiPo Battery w/ PCM & JST-PH 2.0 | 1 | $4.80 | $3.80 | https://www.aliexpress.com/item/1005008218024646.html |
| PSP-2000 3D Analog Thumbsticks (Pair) | 2 | $2.80 | $2.00 | https://www.aliexpress.com/item/1005009566435970.html |
| 8 Ω 1 W / 2 W Mini Speaker w/ 2-Pin JST | 1 | $1.50 | $1.00 | https://www.aliexpress.com/item/1005008790522171.html |
| 24-Pin 0.5 mm FFC Ribbon Cable (100–150 mm, Type-A) | 1 | $0.45 | $0.25 | https://www.aliexpress.com/item/1005007639281386.html |
| M2 Brass Heat-Set Inserts (8× per unit) | 1 | $0.50 | $0.30 | https://www.aliexpress.com/item/1005010346659209.html |
| M2 Hex Socket Screws (8× per unit) | 1 | $0.40 | $0.25 | https://www.aliexpress.com/item/1005006419395125.html |
| N52 Neodymium Magnet (Lid Hall Sensor) | 1 | $0.20 | $0.10 | https://www.aliexpress.com/item/1005010128459580.html |
| **Subtotal** | | **$25.65** | **$20.30** | |

---

## 3. Total Estimated Unit Cost

| Cost Bucket | 5-Unit Prototype Run | 50-Unit Small Batch |
|---|---:|---:|
| Electronics (LCSC / JLCPCB Parts) | $14.43 | $10.35 |
| Off-Board Parts (AliExpress) | $25.65 | $20.30 |
| JLCPCB PCBs (4L Main + 2L Top) + PCBA Setup Amortized | $6.50 | $3.20 |
| 3D-Printed Enclosure + Snap-In Click-Detent Hinge (~140 g PETG/PLA at home) | $2.00 | $1.80 |
| **Total per LUNACADE Unit** | **~$48.60** | **~$35.66** |

> **Hinge Note:** The clamshell hinge is **100% 3D-printed** as part of the enclosure (integrated 0°/130° radial click-detent bores + snap-in compliant PETG split axle pins in `enclosure/stl/lunacade-hinge-pins.stl`). **Zero external hinge hardware** is required.
