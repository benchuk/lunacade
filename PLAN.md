# LUNACADE: Master Plan

> Open-source clamshell handheld for AI-made Lua arcade games.
> Version **0.2**, 2026-12-16. Status: draft for Ben's review.
> All prices are **estimates** (USD, small quantity, Dec 2026). Check them during the BOM phase. No AliExpress links appear here yet; each listing will be checked before it goes into the BOM.

## Changelog
- **Hardware Rev 0.2 (2026-12-24):** Both SPICE-flagged fixes implemented in KiCad (`R6` = `10 kΩ` `C25804`; `R22–R31` = 10× `47 Ω` `C23182` on ESP32-S3-driven i80 lines), 0 ERC / 0 DRC / 0 unconnected pads on both boards, and JLCPCB fab package exported under `hardware/fab/rev02/`.
- **v0.2 (2026-12-16, evening): Ben's decisions**
  - **Name LUNACADE approved.**
  - **v1 MUST fold.** It is a clamshell like the reference images; the non-folding "slab" option is dropped.
  - **v1 has TWO screens.** The top screen shows the game; the bottom screen is for operating the device (launcher, menus, achievements, settings, store). Games may optionally use the bottom screen, like a DS.
  - Chip re-evaluated for two displays: **ESP32-S3 stays the recommendation** (§4).
  - New screen defaults: top 3.5" 480×320, bottom 3.2" 320×240 with resistive touch (§5).
  - New hinge + interconnect design, updated layout, BOM, architecture diagram, two-surface OS compositor, dual-screen sim, milestones and risks (§5–§8, §10, §15–§16).
  - **Default production assumption:** JLCPCB assembly with LCSC parts, kept hand-solderable where cheap.
- v0.1 (2026-12-16, afternoon): first plan (single screen, slab-first).

---

## 1. Vision

A pocket console that anyone can **build** (JLCPCB-assembled PCBs + AliExpress parts + a home-printed case), **program** (Lua, a tiny API, a desktop simulator) and **fill with games** (made with AI through our skill + MCP server, shared through our store).

Design pillars:
1. **Cheap.** Target about $40–45 in parts for one unit, and about $33–37 at 50+ units (dual screen + hinge).
2. **Open.** Hardware, OS, SDK, simulator, store and tools are all open source.
3. **Fun to make games for.** A fantasy-console-sized API (PICO-8 / TIC-80 / Playdate style), so an AI or a 12-year-old can ship a game in an evening.
4. **Looks and folds like the reference.** A DS/Thor-style clamshell: folding is the "cool part". The game plays on the top screen, and the device is operated on the bottom screen.

Reference images (from Ben): docs/reference/ref-01…05: clamshell overview, bottom-half close-up, launcher context menu, achievements screen, color variants/themes.

## 2. Requirements

| # | Requirement | Priority |
|---|---|---|
| R1 | Runs Lua games, **one at a time**, managed by our OS | Must |
| R2 | 2D drawing API: sprites/images, pixel, line, rect, circle, triangle, polygon, text, clip, camera, palette; plus input, audio, save data, timers, (optional) network | Must |
| R2b | Games can optionally draw on the **bottom screen** too (DS-style), via a screen target in the API | Should |
| R3 | WiFi (store downloads, OTA, achievements sync). BT optional | Must |
| R4 | USB-C: charging **and** data (flash OS, sideload games, serial console) | Must |
| R5 | Rechargeable LiPo, onboard charger, battery gauge | Must |
| R6 | Controls: 2× analog stick, D-pad, ABXY, L/R shoulders, Start/Select (Menu), Home, Back, power. Optional bottom touch | Must |
| R7 | Speaker + headphone (optional) | Must / Nice |
| R8 | 3D-printable case (FDM, no supports where possible), multiple filament colors | Must |
| R9 | All parts available on AliExpress; PCB built by JLCPCB (LCSC parts) or PCBWay | Must |
| R10 | PC simulator running the same OS + games (both screens) | Must |
| R11 | SDK + CLI (new, run, pack, sideload, publish) | Must |
| R12 | AI skill + MCP server for building games | Must |
| R13 | Game store (browse, download, update, publish) | Must |
| R14 | **Foldable clamshell in v1** with a lid sensor (Ben, 2026-12-16) | **Must** |
| R15 | Achievements, themes/wallpapers, launcher with context menu, **launcher/menus on the bottom screen** | Must |
| R16 | Fully open source (HW + SW + docs) | Must |

## 3. System architecture

```mermaid
flowchart LR
  subgraph Device["LUNACADE device (ESP32-S3, clamshell, 2 screens)"]
    BOOT["ROM bootloader<br/>(USB DFU/serial)"] --> OSB["LunaOS bootloader<br/>(2nd stage + OTA slots)"]
    OSB --> OS["LunaOS (ESP-IDF + FreeRTOS)"]
    OS --> LAUNCH["Launcher UI<br/>(grid, menus, settings,<br/>store, achievements)"]
    OS --> VM["Game sandbox<br/>Lua 5.4 VM"]
    VM --> API["luna.* API<br/>gfx.screen TOP/BOTTOM<br/>input / touch / audio / save / net / ach"]
    LAUNCH --> COMP["Display compositor<br/>TOP surface 480x320<br/>BOTTOM surface 320x240"]
    API --> COMP
    COMP --> HAL["HAL: 2 displays, touch, input,<br/>lid hall sensor, audio, storage,<br/>power, wifi, usb"]
    HAL --> TOP[("Top half: top LCD 3.5in<br/>via i80 8-bit over FFC hinge")]
    HAL --> BOT[("Bottom half: main board<br/>bottom LCD 3.2in SPI + touch<br/>sticks, buttons, amp, battery, USB-C")]
  end
  subgraph PC["Developer PC"]
    SIM["Simulator<br/>(same C core + SDL2,<br/>clamshell skin, both screens)"]
    CLI["luna CLI<br/>new · run · pack · push · publish"]
    MCP["MCP server<br/>(for AI agents)"]
    SKILL["AI skill<br/>(API docs + rules + examples)"]
    SKILL --> MCP --> CLI
    CLI --> SIM
  end
  subgraph Cloud["LUNACADE Store"]
    STORE["Store API<br/>(catalog, packages, auth,<br/>achievements, reviews)"]
    CDN[("Object storage / CDN<br/>.luna packages")]
    WEB["Store website"]
  end
  CLI -- "USB CDC (sideload) / WiFi" --> OS
  CLI -- "publish" --> STORE
  OS -- "HTTPS (WiFi)" --> STORE
  STORE --> CDN
  WEB --> STORE
```

## 4. Chip choice (re-evaluated for two displays)

Workload with two screens:
- Lua 5.4, software 2D rasterizer.
- **Top:** game canvas 240×160, upscaled 2× to 480×320, ideally 60 fps. A full frame is 300 KB.
- **Bottom:** a 320×240 OS surface for the launcher/menus. It needs about 10–30 fps for animations and is mostly static, so dirty-rectangle updates are enough. A full frame is 150 KB.
- Plus audio mixing, WiFi + TLS, USB.

### 4.1 Bandwidth budget (ESP32-S3)
| Path | Realistic throughput | 300 KB top frame | 150 KB bottom frame |
|---|---|---|---|
| i80 8-bit parallel, GDMA, ~20 MHz WR | ~15–20 MB/s | **~15–20 ms → 50–60 fps** | ~8–10 ms |
| SPI @ 80 MHz | ~8–10 MB/s | ~30–38 ms → ~26–33 fps | ~15–19 ms → 50+ fps |
| SPI @ 40 MHz | ~4–5 MB/s | ~60 ms → ~16 fps | ~30–37 ms → ~27–33 fps |

Options for driving two panels on the S3:
1. **Top on i80 8-bit parallel, bottom on SPI3 with its own bus** (recommended).
   - Each screen has an independent DMA channel, so the bottom UI never steals game frame time.
   - The hinge carries the parallel bus: 8 data + WR + DC + CS + RST + BL (PWM) + 3V3/GND + NC spares ≈ **20–22 conductors**. A 24-pin 0.5 mm FFC works.
2. Both panels on the i80 bus with separate CS, shared through the hinge.
   - Fewer wires across the hinge, but it needs board-to-board muxing in the bottom, and the transfers serialize. It is also awkward because the bottom panel must be i80-capable.
   - Not worth it.
3. Both on SPI with separate CS (shared bus). The cheapest wiring across the hinge (~10 wires) but the slowest. Use it only as a fallback if the parallel FFC proves problematic.

**Memory:** 8 MB octal PSRAM holds:
- top game canvas 75 KB (RGB565 240×160) or 150 KB (hi-res 480×320)
- top DMA line/strip buffers in internal SRAM for 2× upscale (~2 × 480 × 16 lines × 2 B ≈ 30 KB)
- bottom surface 150 KB + optional game-owned bottom canvas 150 KB
- Lua heap cap ~3–4 MB, assets, audio buffers
- Plenty of headroom.

### 4.2 Comparison
| Option | CPU | RAM | Two-display path | USB | WiFi | Est. cost* | Verdict |
|---|---|---|---|---|---|---|---|
| **ESP32-S3** (WROOM-1 N16R8) | 2× LX7 @240 MHz, SIMD | 512 KB + **8 MB octal PSRAM** | i80 8-bit (top) + SPI3 (bottom), independent DMA | **USB 1.1 FS OTG** (CDC/MSC) + ROM USB-Serial/JTAG | WiFi 4 + BLE | **~$3.5–4.5** module | **Recommended** |
| ESP32-P4 + ESP32-C6 | 2× RISC-V @360–400 MHz, PPA 2D accel | 768 KB + 16–32 MB PSRAM | MIPI-DSI (2 lanes) + parallel/SPI, very fast | USB 2.0 HS OTG | Via C6 only (SDIO/SPI) | ~$8–12 chips + C6 RF parts; likely **4-layer PCB**, more complex routing; combo modules cost more | Technically the most comfortable, but about **+$6–10 per unit** in parts + PCB. Cheap 3.x" MIPI-DSI panels are rare on AliExpress, so we'd still use parallel/SPI panels. **Fallback / future "LUNACADE Pro"** if the S3 spike fails |
| RP2350 + CYW43439/RM2 | 2× M33 @150 MHz | 520 KB + optional QSPI PSRAM | PIO can make 2 buses | USB 1.1 | Extra module | ~$5–6 total | Less PSRAM bandwidth, WiFi module adds cost/pins; no gain over S3 |
| ESP32-C6 / C3 | 1× RISC-V @160 MHz | ≤512 KB, little/no PSRAM | SPI only | No OTG | Yes | ~$2 | Not enough RAM for 2 surfaces + Lua + TLS. Rejected |
| ESP32 classic | 2× LX6 | +4 MB QSPI PSRAM | SPI | **No native USB** | Yes | ~$3 | No USB device mode. Rejected |

*Estimates for 1–10 units. P4/C6 module pricing varies widely.

**Recommendation: ESP32-S3-WROOM-1-N16R8** (16 MB flash, 8 MB octal PSRAM), with the **top screen on the i80 8-bit parallel bus and the bottom screen on a separate SPI bus**.
- It meets the frame-rate targets for both screens with independent DMA.
- It keeps native USB OTG for sideload/flashing, a pre-certified WiFi module, and LCSC/JLCPCB availability.
- It is the cheapest option that "works well". Estimated MCU cost is ~$4. The P4+C6 alternative would add roughly $6–10 and PCB complexity.
- **Gate:** Phase 1 spike measures both panels together (top 60 fps game + bottom UI animation + WiFi download + audio). If it fails, move to P4+C6. The rest of the design (boards, FFC, case) is largely reusable.
- Pins: it fits (see §6.3). Octal PSRAM occupies GPIO33–37; about 33 GPIOs remain, and buttons + resistive touch go through expanders/ADCs on I2C.

Lua VM: **Lua 5.4** (MIT), compiled with 32-bit ints / float numbers (LUA_32BITS) for the S3 FPU, custom allocator in PSRAM with a memory cap. LuaJIT has no Xtensa JIT; Luau is a possible later option.

## 5. Displays (defaults Ben can change)

### 5.1 Top screen (game)
- **Default: 3.5" IPS 480×320 (3:2), ST7796S, 8080 8-bit parallel** (many AliExpress 3.5" modules expose i80 on a 40-pin FPC; choose a bare-panel/FPC variant or remove the breakout). No touch.
- Module outline of a typical 3.5" panel is ~85 × 56 mm, which fits a ~150 mm wide lid with bezels.
- Game canvas **240×160** scaled 2× (crisp pixels). Optional native 480×320 hi-res mode.
- Alternatives: 4.0" 480×320 (+$2–3, bigger lid), 3.2" 320×240 (cheaper, but only 1× scale → 320×240 canvas).

### 5.2 Bottom screen (operating)
- **Default: 3.2" IPS 320×240 (4:3), ST7789V/ILI9341, SPI**, with a **resistive touch** overlay. This matches the 4:3 bottom screen in ref-01/02.
- Typical 3.2" module outline is ~56 × 77 mm (portrait) → mounted landscape ~77 × 56 mm. It fits between the left stick/D-pad and the ABXY/right stick, as in the reference.
- Alternative: 3.5" 480×320 (bigger UI, ~+$3, less space around controls).

### 5.3 Bottom touch: is it worth it?
| Option | Est. extra cost | Pros | Cons |
|---|---|---|---|
| No touch | 0 | Cheapest | Launcher/store only with sticks/D-pad (fine, like a console) |
| **Resistive** (default) | ~$0.5–1.5 | Cheap, stylus/finger, works with gloves, simple 4-wire analog | Needs pressure, lower clarity, wears |
| Capacitive (GT911/FT6336, I2C) | ~$1.5–3 | Phone-like feel, multi-touch | Costs more; glass; some panels need specific controllers |

**Default: resistive touch** on the bottom screen, read by a cheap I2C resistive controller (**TSC2007 / TSC2046**) so it uses no extra ADC pins. The UI stays fully usable without touch (D-pad/stick + A/B), so touch is an enhancement and a nice fit for the store/keyboard. Ben can drop it or upgrade to capacitive.

## 6. Hardware

### 6.1 Preliminary BOM (estimates, 1 unit, dual screen + fold)

| Block | Part (suggested) | Source | Est. USD |
|---|---|---|---|
| MCU | ESP32-S3-WROOM-1-N16R8 | LCSC (JLC assembly) | 4.00 |
| Top display | 3.5" IPS 480×320 ST7796S, 8080 parallel, FPC | AliExpress | 8.50 |
| Bottom display | 3.2" IPS 320×240 ST7789V SPI + resistive touch | AliExpress | 6.00 |
| Touch controller | TSC2007 (I2C) | LCSC | 0.80 |
| Battery | 3.7 V LiPo ~2500 mAh flat with protection PCM, JST-PH 2.0 | AliExpress | 4.50 |
| Charger | TP4056 + load-sharing P-MOSFET (or BQ24074) | LCSC | 0.40–2.00 |
| 3.3 V rail | Buck(-boost) ≥1 A (two backlights + WiFi) | LCSC | 0.50–1.50 |
| Battery gauge | ADC divider (default) or MAX17048 | LCSC | 0.05–1.20 |
| Audio | MAX98357A I2S amp + 1–2× 8 Ω speaker (stereo optional, 2nd MAX98357A) | LCSC + AliExpress | 2.00–3.00 |
| Analog sticks ×2 | Joy-Con replacement / PSP-style sticks (Hall-effect optional) | AliExpress | 2.50–6.00 |
| Buttons | SMD tact switches + shoulder switches | LCSC | 1.20 |
| I/O expander | TCA9555 (16-bit I2C) for buttons | LCSC | 0.40 |
| Lid sensor | Hall switch (e.g. DRV5032 / AH3572 class) + small neodymium magnet | LCSC + AliExpress | 0.30 |
| Storage | microSD push-push socket | LCSC | 0.25 |
| USB | USB-C 16-pin + CC resistors + ESD | LCSC | 0.40 |
| Interconnect | **24-pin 0.5 mm FFC** (opposite or same side contacts as needed), 2× FFC connectors | AliExpress + LCSC | 0.80 |
| Hinge | 100% 3D-printed snap-in click-detent hinge (compliant PETG split pins, 0°/130° detents) | Printed w/ case | 0.00 |
| Misc | Passives, LEDs, etc. | LCSC | 1.00 |
| PCBs | **Main board (bottom) + top adapter board (top)**, 2-layer | JLCPCB | 2.00–3.00 (5 sets) |
| Assembly | JLC PCBA for 2 boards, amortised | JLCPCB | 3.00–7.00 |
| Enclosure | ~120–160 g PLA/PETG (2 halves + hinge covers) | Home printer | 2.00 |
| Hardware | M2 screws + heat-set inserts | AliExpress | 1.00 |
| **Total** | | | **≈ $42–50 per unit at 5 pcs, ≈ $34–40 at 50+** |

Compared with v0.1 (single screen, slab): **+$8–12**, from the second screen + touch, the FFC, the hinge hardware, a second PCB and slightly more assembly.

### 6.2 Physical layout & dimensions (approximate, to confirm in CAD)
- **Closed:** ~150 (W) × 95 (D) × 24–28 (H) mm.
- **Open:** ~150 (W) × 185 (D) mm, opening angle ~135–155°.
- **Top half:** top 3.5" display + **top adapter board** (FFC connector → panel FPC connector, backlight driver transistor, optional top speakers) + magnet for the lid sensor. No MCU.
- **Bottom half:**
  - **main board**: MCU, power, USB-C, audio, expanders, bottom 3.2" display connector, FFC connector to the top, hall sensor
  - controls, battery (under the board or behind it), speakers at the bottom-left/right slots (ref-02), microSD
- **USB-C:** on the bottom edge of the bottom half, center (as in the reference), reachable when closed.
- **Power button:** side of the bottom half. **Volume:** optional side buttons.
- **microSD:** side slot of the bottom half.

### 6.3 Rough GPIO budget (ESP32-S3 N16R8, dual screen)
- Top LCD i80: D0–D7, WR, DC, CS (+RST shared with bottom or expander) = 11; top backlight PWM = 1
- Bottom LCD SPI: SCK, MOSI, CS, DC = 4; bottom backlight PWM = 1
- Touch TSC2007 on I2C (shared) (+INT 1)
- I2C bus (expander, touch, gauge) = 2
- I2S amp: 3
- microSD SDMMC 1-bit = 3 (or SPI shared with bottom LCD)
- Sticks: 4× ADC1
- Hall lid sensor: 1 (RTC GPIO for wake)
- USB D+/D− = 2; BOOT = 1; power button = 1
- **Total ≈ 35 → tight.** Levers:
  - share LCD RST via the expander
  - put the bottom backlight on the expander or a fixed resistor + enable
  - microSD on the bottom SPI bus
  - Buttons on the TCA9555 (its INT wakes the CPU).
  This will be finalized in the schematic phase.

### 6.4 Power
- USB-C 5 V → charger with power-path → 3.3 V rail.
- Two backlights: ~60–80 mA (top) + ~40–60 mA (bottom). The OS dims/turns off the bottom backlight when idle.
- Estimate: ~280–330 mA active → 2500 mAh ≈ **7–8 h** (estimate).
- Closing the lid → hall sensor → screens off → light sleep (game paused) → deep sleep after a timeout.

### 6.5 Production default
- **JLCPCB assembly with LCSC parts** is the default.
- Keep it hand-solderable where cheap: SMD passives ≥0603, modules/connectors with accessible pads, ICs in SOIC/QFN-with-exposed-pad only where needed, and FPC connectors that are hand-solderable (0.5 mm pitch with side tabs).
- Displays, sticks, battery, speakers, FFC and hinge are plugged/assembled by hand.

## 7. Hinge + interconnect (v1 folds)

### 7.1 Signals across the hinge
| Signal | Count |
|---|---|
| i80 data D0–D7 | 8 |
| WR, DC, CS, RST | 4 |
| Backlight LED+ (or PWM-switched) / LED− | 2 |
| 3V3 (panel logic), GND (several, interleaved for signal integrity) | 4–6 |
| Optional: speaker pair if speakers are in the lid | 0–2 |
| **Total** | **~20–22** |

### 7.2 Cable options
| Option | Cost (est.) | Pros | Cons |
|---|---|---|---|
| **Standard AliExpress FFC, 24-pin, 0.5 mm pitch** (default) | ~$0.2–0.5 + connectors | Very cheap, widely available, fine pitch | Standard polyester FFC is rated for limited flex cycles. **Must be routed as a rolling loop** inside the hinge so it bends gently, not sharply |
| Custom JLCPCB/PCBWay **flex PCB** (polyimide, rolled copper) | ~$10–30 per 5–10 pcs | Designed for dynamic flex, can add stiffeners, ground pours | Cost, lead time, custom design |