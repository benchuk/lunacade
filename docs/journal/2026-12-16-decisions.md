# 2026-12-16 · Decisions: it folds, and it has two screens

*Build journal for the 2bitornot2bit blog post and YouTube video.*

## What Ben decided
- **LUNACADE** is the name. ✔
- **v1 must fold.** "Folding is the cool part." The non-folding slab idea is dropped.
- **Two screens.** The top screen is for the game. The bottom screen is for operating the device: launcher, menus, achievements, settings, store. Games may also use the bottom screen, DS-style.

## What changed in the plan (v0.2)
- **Chip stays ESP32-S3 (N16R8).** With two screens the S3 still works: the top screen runs on the 8-bit parallel (i80) bus at an estimated 50–60 fps for 480×320, and the bottom screen runs on its own SPI bus. The bottom UI is mostly static, so dirty-rectangle updates are enough. 8 MB PSRAM easily holds both surfaces. The ESP32-P4 + C6 would be more comfortable, but it costs about $6–10 more per unit, likely needs a 4-layer PCB and a second chip for WiFi, and cheap MIPI panels are rare on AliExpress. It stays as the fallback if the Phase 1 spike fails.
- **Screens (defaults):** top 3.5" IPS 480×320 (no touch). Bottom 3.2" IPS 320×240 (4:3) with **resistive touch** via a TSC2007 I2C controller. The UI also works fully with buttons.
- **Hinge:** a standard 24-pin 0.5 mm FFC (AliExpress) routed as a rolling loop through a hollow hinge barrel. *(Updated 2026-12-23: replaced external hinges with a 100% 3D-printed snap-in compliant PETG click-detent hinge with 0°/130° stops and flush outer caps.)* A custom JLCPCB dynamic flex is the fallback if the FFC wears out. A hall sensor + magnet detects the lid closing and puts the device to sleep.
- **Boards:** the main board is in the bottom half (MCU, power, USB-C on the bottom edge, battery, speakers, controls, bottom screen). A small adapter board in the top half connects the FFC to the top display.
- **OS:** a two-surface compositor. The API gains `gfx.screen("top"|"bottom")`, `input.touch()` and `_touch/_lid` callbacks. The launcher lives on the bottom screen; the top screen shows covers/wallpapers while browsing.
- **Cost:** about $42–50 per unit at 5 pcs, $34–40 at 50+ (estimate), up from ~$30–38 / $24–28 for the single-screen slab.
- **Production default:** JLCPCB assembly with LCSC parts, kept hand-solderable where cheap.

## Video ideas
- Side-by-side mock: single-screen slab vs folding dual-screen clamshell, and why folding won.
- Hinge test rig: FFC rolling loop, cycle counter.

## Next
1. Ben confirms screen sizes and touch.
2. Phase 1 spikes: dual-display FPS on an S3 devkit, and the hinge/FFC cycle rig.
