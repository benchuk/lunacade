# LUNACADE: Master Plan

> Open-source clamshell handheld for AI-made Lua arcade games.
> Version **0.2**, 2026-12-16. Status: draft for Ben's review.
> All prices are **estimates** (USD, small quantity, Dec 2026). Check them during the BOM phase. No AliExpress links appear here yet; each listing will be checked before it goes into the BOM.

## Changelog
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
| Direct display FPC through the hinge | 0 | No extra part | Display FPC tails are short and not designed for hinge flex. **Rejected** |

**Recommendation:** v1 uses a **standard 24-pin 0.5 mm FFC** routed through a **hollow hinge barrel as a U/rolling loop** (the FFC wraps ~180°+ around the hinge axis with a bend radius ≥3–4 mm, so folding changes the loop's position rather than creasing it). Test ≥10,000 open/close cycles early on a printed hinge rig.
- **Fallback:** a custom dynamic flex from JLCPCB if the FFC fatigues.
- Keep the hinge axis coincident with the FFC loop centerline. Add strain relief clamps on both boards.

### 7.3 Hinge mechanics
- **Selected (Rev 0.1):** **100% 3D-printed snap-in compliant click-detent hinge** built directly into the clamshell knuckles—zero external hinge hardware. Two flush PETG split-fork axle pins (`lunacade-hinge-pins.stl`) key into the bottom knuckles and snap into the top lid detent bores with crisp click-stops at **0° (closed)** and **130° (open)**.
- The central hinge barrel is hollow (**Ø 10.8 mm outer / Ø 7.2 mm inner**) to route the 24-pin 0.5 mm FFC in a gentle rolling C-loop with 5.25 mm clearance to each snap-in pin tip.
- Clamshell close: small printed latches or magnets hold it closed.

### 7.4 Lid sensor
- A **hall-effect switch** on the bottom main board near the hinge + a **small magnet** in the top half.
- Closing → interrupt → LunaOS pauses the game, turns off both backlights and enters light sleep. Opening → wake.
- Uses an RTC-capable GPIO so it can wake from deep sleep.

## 8. LunaOS

### 8.1 Base
- **ESP-IDF 5.x + FreeRTOS**. Portable C core ("luna-core") across ESP32 and desktop via a thin HAL.
- UI: our own tiny UI on the same gfx engine (LVGL v9 fallback).

### 8.2 Boot & partitions
- ROM bootloader (unbrickable) → 2nd stage → **ota_0 / ota_1** slots with rollback → LunaOS.
- 16 MB flash: 2× 3 MB app slots + ~9 MB LittleFS "/sys" (system assets, games, saves, themes). microSD "/sd" optional.
- Recovery (Home + power): USB MSC + flash screen on the bottom display.

### 8.3 Process model
- **One game at a time.** The launcher lives on the bottom screen. When a game starts, the launcher is hidden/suspended; the top screen shows the game, and the bottom screen shows the game's bottom canvas **or** a default "now playing" panel (game cover, achievements progress, clock).
- **Home** opens the system overlay **on the bottom screen** (Resume / Save & Quit / Settings / Achievements) while the top keeps the paused game frame.
- Core 1: Lua VM + rasterizing. Core 0: WiFi/USB/audio/display DMA completion.
- Sandbox: no `io`/`os.execute`/`loadlib`/`debug`. Saves only via `luna.save`. Network only with a manifest permission. Watchdog hook + memory cap.

### 8.4 Game lifecycle (Lua)
```lua
function _init() end
function _update(dt) end    -- fixed 60 Hz
function _draw() end        -- draw both screens here (use gfx.screen)
function _pause() end
function _resume() end
function _quit() end
function _touch(ev) end     -- optional: ev = {x, y, state="down"|"move"|"up"} on bottom screen
function _lid(closed) end   -- optional: lid closed/opened
```

### 8.5 Display compositor (two surfaces)
- **TOP surface:** game-owned. Default 240×160 RGB565, upscaled 2× while streaming to the i80 bus by DMA (line-doubling from strip buffers in internal SRAM). Hi-res 480×320 optional.
- **BOTTOM surface:** owned by the OS (launcher/menus) **or** by the game if it calls `gfx.screen("bottom")` and declares `"bottom_screen": true` in its manifest. 320×240 RGB565. Dirty-rectangle tracking; only changed areas go over SPI.
- When a game doesn't use the bottom, the OS draws the default panel there.
- System overlays (toasts for achievements, volume, battery low) appear on the bottom screen, or on the top as a small banner if the lid is... always open while playing.
- Present order per frame: render → top DMA transfer (async) → bottom dirty rects (async) → swap.

### 8.6 Graphics API draft (`gfx`)
Coordinates are relative to the **current screen target**. Top default 240×160, bottom 320×240.
```lua
gfx.screen(target?)                 -- "top" (default) | "bottom"; returns current target if nil
gfx.screensize() -> w, h            -- size of current target
gfx.cls(color?)
gfx.pixel(x, y, color)              gfx.getpixel(x, y) -> color
gfx.line(x1, y1, x2, y2, color)
gfx.rect(x, y, w, h, color)         gfx.rectfill(x, y, w, h, color)
gfx.rrect(x, y, w, h, r, color)     gfx.rrectfill(x, y, w, h, r, color)
gfx.circ(x, y, r, color)            gfx.circfill(x, y, r, color)
gfx.ellipse(x, y, rx, ry, color, fill?)
gfx.tri(x1,y1, x2,y2, x3,y3, color) gfx.trifill(x1,y1, x2,y2, x3,y3, color)
gfx.poly(points, color, fill?)
gfx.text(str, x, y, color, font?, align?)   gfx.textwidth(str, font?) -> w
gfx.image(img, x, y, opts?)         -- opts: {flipx, flipy, scale, angle, sx, sy, sw, sh, alpha}
gfx.sprite(sheet, index, x, y, opts?)
gfx.map(tilemap, cx, cy, sx, sy, cw, ch)
gfx.clip(x, y, w, h)  gfx.camera(x, y)  gfx.color(r, g, b) -> color
gfx.pal(i, color)     gfx.blend(mode)    -- "none" | "alpha" | "add"
gfx.mode("lo" | "hi")               -- top only: 240x160 x2 or native 480x320
img = gfx.load("sprites.png")
img = gfx.new(w, h)   gfx.target(img | nil)
```
Example (DS-style):
```lua
function _draw()
  gfx.screen("top");    gfx.cls(1); draw_world()
  gfx.screen("bottom"); gfx.cls(0); draw_minimap(); draw_inventory()
end
```

### 8.7 Input, audio, save, system
```lua
input.down(btn)  input.pressed(btn)  input.released(btn)
-- btn: "up","down","left","right","a","b","x","y","l","r","start","select"
input.stick(1|2) -> x, y
input.touch() -> x, y, touched       -- bottom screen resistive touch (320x240 coords), nil if no touch hw
input.rumble(ms)                     -- no-op unless hardware option fitted

audio.load("jump.wav") -> sfx     audio.play(sfx, {vol, pitch, loop}) -> voice
audio.stop(voice)  audio.music("theme.mod" | "theme.ogg", {loop})  audio.volume(v)
audio.tone(ch, freq, dur, wave)   -- built-in chiptune synth, 8 voices @ 22.05 kHz

save.set(key, value)  save.get(key, default)  save.flush()
ach.unlock("first_blood")  ach.progress("coins_100", 37)
sys.time() sys.ms() sys.fps() sys.battery() -> pct, charging   sys.lid() -> closed
net.get(url, cb) / net.post(url, body, cb)    -- manifest permission "net"
leaderboard.submit("score", n)  leaderboard.top("score", 10, cb)
```

### 8.8 Game package format (`.luna`)
- Zip containing `main.lua`, `manifest.json`, `icon.png` (64×64), `cover.png` (480×320, shown on the **top** screen while browsing in the launcher), `assets/`, `achievements.json`.
- manifest example: `{"id":"com.ben.spacecat","name":"Space Cat","version":"1.0.2","api":2,"author":"ben","res":"lo","bottom_screen":false,"touch":false,"permissions":[],"min_os":"0.3"}`
- Size cap ~4 MB (v1). Store-signed (ed25519); sideloaded packages are flagged "dev".

### 8.9 USB protocol (flash + sideload)
- Composite USB (TinyUSB): **CDC-ACM** carries "LunaLink" (SLIP + CRC32 framed). Commands: `hello, info, ls, push, rm, run, stop, log, screenshot [top|bottom|both], reboot, ota-*`. **MSC** in recovery only.
- OS flashing fallback: ROM USB-Serial/JTAG via WebSerial/esptool page.

### 8.10 Store client & OTA
- WiFi setup on the bottom screen with an on-screen keyboard (touch or D-pad), or via USB (`luna wifi`).
- Store app on the bottom screen; the selected game's cover/screenshots/trailer GIF show on the top screen.
- OS OTA: signed images, A/B with rollback.

## 9. Launcher / OS UI (inspired by ref-02…05), now on the bottom screen

- **Bottom screen = control center.**
  - **Icon grid launcher** (ref-02): 4×3 grid of rounded icons with a selection ring. Bottom bar: sort/filter, dock (Store, Settings, Achievements, Gallery, Files), menu.
  - Navigation: D-pad/stick + A/B, **and touch** (tap to select/launch, swipe to scroll pages).
- **Top screen = showcase.** While browsing, it shows the selected game's cover art / wallpaper / preview (as in ref-01/05), plus the status bar. During a game it shows the game.
- **Per-game context menu** (ref-03) on the bottom screen: Launch ▸, Achievements, Game settings, Update, Remove (red). The top screen shows that game's cover.
- **Achievements** (ref-04): defined in `achievements.json`. Games call `ach.unlock` / `ach.progress`. Grid of locked/unlocked badges with "05/64" progress on the bottom screen; the unlocked badge toast can appear on the top screen briefly.
- **Status bar** (ref-05): WiFi, battery + charging, clock, USB/dev mode, downloads. Shown on the top screen (as in ref-05) and mirrored compactly on the bottom.
- **Themes & wallpapers** (ref-05): JSON + PNGs; built-ins (Moonlight dark, Paper light, Arcade neon, Pastel); from the store or sideloaded. Wallpapers apply to the top screen; the bottom gets matching UI colors.
- **Enclosure color variants:** printable parts (top shell, top bezel, hinge covers, bottom shell, bottom faceplate, D-pad, ABXY caps, stick caps, shoulders) in mixed filament colors; 3MF presets for multi-material printers.
- Settings: WiFi, brightness (top/bottom separately), volume, sleep timer, lid behavior, touch calibration, theme, time, storage, OS update, developer mode.

## 10. PC simulator
- Same luna-core C compiled with **SDL2**.
- Window shows a **clamshell skin** (render from CAD) with the **top screen (480×320)** and **bottom screen (320×240)**. Mouse on the bottom screen = touch. Keys: L = toggle lid (tests sleep/pause).
- Keyboard + gamepad input. Modes: `luna run ./mygame` (hot reload), full-OS mode (launcher, store client).
- Extras: frame stepping, perf overlay per screen, "device speed" throttle, screenshot/GIF of both screens.
- Later: Emscripten web build for the store website.

## 11. SDK & CLI (`luna`)
- `luna new <name> [--template platformer|shooter|puzzle|ds-dual]`, `luna run`, `luna push`, `luna log`, `luna shot [--screen top|bottom|both]`, `luna pack`, `luna lint`, `luna publish`, `luna flash`, `luna wifi`.
- API docs, C stubs, LuaLS stubs and AI skill docs are all generated from `api/luna_api.yaml`.

## 12. AI skill + MCP server
- Skill: API reference (incl. dual-screen usage), guide, rules (240×160 top, 320×240 bottom optional, 60 fps budget, memory caps), example games (incl. 2 DS-style), pitfalls.
- MCP tools: `create_game`, `write_file`/`read_file`/`list_files`, `run_in_simulator` (returns logs, errors, FPS and **screenshots of both screens**), `lint_game`, `generate_sprite`, `generate_sfx`, `push_to_device`, `device_logs`, `device_screenshot`, `pack_game`, `publish_game` (user confirmation), `api_docs`.
- Headless simulator for CI/MCP with scripted inputs (incl. touch and lid events).

## 13. Store backend (outline)
- TypeScript or Go API, Postgres, Cloudflare R2 for packages/images, OAuth for developers, device tokens.
- Upload → automated checks (manifest, size, lint, headless smoke test, API checks) → review → store signature → publish.
- Catalog, versions, ratings, achievements sync, leaderboards, featured, moderation.
- Device API: `GET /v1/catalog?since=`, `GET /v1/games/{id}`, `GET /v1/games/{id}/download`, `POST /v1/achievements`, `GET /v1/os/latest`.

## 14. Repository structure (monorepo)
```
lunacade/
  README.md  PLAN.md  LICENSE-*
  branding/
  docs/ journal/ reference/ api/
  hardware/ kicad/ (main board, top adapter board)  bom/  sim/  mech/ (hinge, FFC routing tests)
  enclosure/ freecad/ stl/ 3mf/ renders/
  os/ core/ port-esp32s3/ port-sdl/ lua/
  sdk/ cli/ templates/ examples/ stubs/
  ai/ skill/ mcp-server/
  store/ backend/ web/
  tools/ flasher-web/ asset-tools/
```

## 15. Milestones

**Phase 0: Plan & identity**
- [x] Requirements, chip choice, architecture
- [x] Name (approved) + logo
- [x] Ben's decisions: fold v1, two screens
- [ ] Ben confirms screen defaults / touch

**Phase 1: Hardware v0.1 (PCB)**
- [ ] Bench spike: ESP32-S3 DevKit + 3.5" ST7796 i80 (top) + 3.2" ST7789 SPI (bottom) + touch → measure fps on both, WiFi + audio concurrent
- [ ] Hinge rig: printed hinge + 24-pin FFC rolling loop → 10k cycle test
- [ ] Schematic: main board (bottom) + top adapter board; power, USB-C, audio, sticks, expander, touch, hall, SD
- [ ] Layout both boards; JLC BOM/CPL; DRC/ERC
- [ ] Order boards (**with Ben's approval**)

**Phase 2: Enclosure v0.1 (clamshell)**
- [ ] FreeCAD clamshell around both boards; hollow hinge barrel + FFC channel; hinge covers
- [ ] Print + fit test; open/close feel; lid magnet alignment
- [ ] Renders (Blender) + color variants

**Phase 3: LunaOS MVP**
- [ ] luna-core gfx with screen targets + two-surface compositor; SDL simulator with clamshell skin
- [ ] ESP32-S3 port: i80 top DMA + 2× upscale, SPI bottom dirty rects, touch, hall lid, input, audio, LittleFS
- [ ] Launcher on bottom screen, showcase on top, context menu, settings, status bar
- [ ] LunaLink USB sideload + CLI

**Phase 4: Ecosystem**
- [ ] AI skill + MCP server; 10 example games (incl. DS-style dual-screen)
- [ ] Store backend + device store client; OTA
- [ ] Achievements, themes, leaderboards

**Phase 5: Launch**
- [ ] Docs site, build guide, blog post + YouTube video, open-source release

## 16. Risks

| Risk | Impact | Mitigation |
|---|---|---|
| Lua + software rendering too slow at 60 fps on top while bottom UI runs | High | 240×160 canvas, C primitives, 2× DMA upscale, bottom dirty rects, perf budget in sim |
| S3 GPIO shortage with 2 displays + touch | Med | Expanders (TCA9555), I2C touch controller, shared RST, SD on SPI |
| S3 struggles with two screens → need P4+C6 | Med | Phase 1 spike as a gate; board split keeps most of the design reusable |
| **FFC fatigue in the hinge** | **High** | Rolling-loop routing, ≥3–4 mm radius, cycle test early, custom dynamic flex fallback |
| Hinge feel / durability of printed parts | Med | PETG printed flat along prongs (100% infill), replaceable snap-in detent pins, 0.20 mm clearance |
| AliExpress display variants (pinouts/drivers/touch) | Med | Choose common FPC pinouts, verify listings, solder jumpers, buy spares |
| Analog sticks drift / footprint varies | Med | FPC breakouts; calibration in Settings |
| USB composite + WiFi + PSRAM interplay | Low/Med | Spike early |
| Store moderation / malicious games | Med | Sandbox, signing, review |
| Battery safety | High | Protected cells, thermal limits, NTC, docs |
| Cost creep from dual screen + hinge | Med | Resistive touch, standard FFC, shared parts, batch assembly |
| Scope is large | High | Phases; simulator-first OS |

## 17. Open questions for Ben (prioritized)
1. **Screen defaults:** top 3.5" 480×320 + bottom 3.2" 320×240 (4:3). OK?
2. **Bottom touch:** resistive by default (cheap). Keep, drop, or upgrade to capacitive?
3. Target quantity: one-off DIY kits or a small batch (20–50 PCBA)?
4. Headphone jack and rumble in v1, or skip?
5. Store hosting (Cloudflare vs Firebase) and domain (not checked yet).

Resolved: name LUNACADE ✔ · folding v1 ✔ · two screens ✔.
