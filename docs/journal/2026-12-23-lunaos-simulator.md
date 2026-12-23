# Dev Journal — Building LunaOS (FreeRTOS + LVGL v9 + Lua 5.4) & The Dual-Screen Mac Simulator

**Date:** December 23, 2026  
**Project:** LUNACADE Custom Dual-Screen Handheld Console (`2bitornot2bit.com`)

---

## Why FreeRTOS + LVGL v9 + Lua 5.4?

Before writing a single line of firmware, we needed an OS architecture that does two things well on an **ESP32-S3-N16R8** (240 MHz dual-core, 512 KB internal SRAM, 8 MB Octal PSRAM) without a dedicated GPU:

1. **Make the entire OS GUI and every game scriptable in Lua 5.4** so developers (and readers!) can drop a `.lua` file onto the console and immediately build buttons, menus, and 60 fps games.
2. **Run identically on hardware and on a Mac/Linux desktop simulator** so we can design, playtest, and iterate on the OS UI and games long before the first PCBs arrive from JLCPCB.

### The Hybrid Dual-Display Rendering Split
- **Top 3.5" Display (480×320 RGB565, 8-bit i80 parallel DMA):** Games draw to a crisp `240×160` logical framebuffer (`76.8 KB` — fits entirely inside fast internal SRAM!) via `luna.gfx.*`, which is nearest-neighbor 2× scaled to `480×320`. That cuts CPU pixel fill work by 4× and holds a locked **60+ fps** with sprites, starfields, particles, and screen shake.
- **Bottom 3.2" Touchscreen (320×240 RGB565, SPI 40 MHz DMA):** Runs real **LVGL v9.2.2** widgets (`luna.ui.*`) with partial dirty-rectangle flushing. Buttons, sliders, progress bars, and floating achievement toasts only redraw the small rectangles that change (~2–6 ms over SPI).
- **Dual-Core FreeRTOS SMP Partitioning:**
  - **Core 1:** Dedicated to the Lua 5.4.7 VM (`LUA_32BITS`) and LVGL v9 compositor at 60 Hz.
  - **Core 0:** Handles 125 Hz I2C/ADC input polling (`PCA9555` + `TSC2007` + `ADC1` joysticks + `DRV5032` Hall lid sensor), 22.05 kHz I2S DMA audio (`MAX98357A`), and WiFi/USB-C sideloading.

---

## Verified Simulator Screenshots

All four screenshots below were captured directly from the compiled C99 + SDL2 + LVGL v9.2.2 + Lua 5.4.7 simulator (`lunacade-sim`, 998 KB release binary, zero compiler warnings).

### 1. 100% Lua Launcher — Games Tab
![LunaOS Launcher Games Tab](../../os/screenshots/01_launcher_games.png)
*Top screen: animated starfield, crescent moon emblem, and live game hero preview (`luna.gfx`). Bottom screen: real LVGL v9 navigation tabs, game card, and touchable PLAY button (`luna.ui`). Lua heap footprint: **75 KB**.*

### 2. Playable Arcade Game — LUNAR DRIFTER (100% Lua)
![Lunar Drifter Gameplay](../../os/screenshots/02_lunar_drifter_gameplay.png)
*Active twin-stick space shooter gameplay at 62 FPS with **68 KB** Lua RAM: pixel-art starfighter, enemy drones, cruisers, asteroids, plasma bolts, live bottom LVGL tactical HUD (Hull & Nova bars + touchable NOVA BOMB / SHIELD / PAUSE / EXIT buttons), and a live gold LVGL **TROPHY: FIRST CONTACT** toast banner triggered by `luna.ach.unlock()`.*

### 3. Hardware & Controls Tester
![Hardware and Controls Tester](../../os/screenshots/03_controls_tester.png)
*Live telemetry verifying both dual-axis analog sticks (visual crosshairs + X/Y coordinates), all 13 PCA9555 buttons, live bottom touchscreen coordinates (`TOUCH: PRESSED (168, 124)`), Hall lid sensor state, and audio synth testing.*

### 4. System Settings & Architecture Overview
![LunaOS System Settings](../../os/screenshots/04_achievements_settings.png)
*Real LVGL v9 sliders hooked directly to the 4-channel audio synthesizer volume (`luna.audio.set_volume`) and display backlight PWM (`luna.sys.set_brightness`), plus live system telemetry.*

---

## Benchmarks & Footprint Notes

| Metric | Measured Value | Notes |
|---|---|---|
| **Simulator Binary Size** | 998 KB (Release) | Includes full Lua 5.4.7 + LVGL v9.2.2 + LunaOS core + SDL2 chrome |
| **Lua Heap (Launcher)** | 74–76 KB | Out of 8 MB PSRAM — <1% utilization |
| **Lua Heap (Lunar Drifter)** | 68 KB | Sprites, enemies, particles, HUD bindings |
| **Frame Rate** | 60+ FPS | Locked 16 ms frame pacing |
| **Compiler Warnings** | 0 | `-Wall -Wextra` across `luna_core` and `sim_main.c` |

---

## Next Steps
- Build and run `os/run_mac.sh` (macOS) to playtest **LUNAR DRIFTER** and test all virtual controls/touch/audio interactively.
- Once Rev 0.1 PCBs arrive, flash `os/esp32s3/` with `idf.py build flash` and run the exact same Lua scripts on real silicon!