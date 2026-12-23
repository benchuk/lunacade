# LUNACADE Build Journal — 3D KiCad Models, SPICE Verification & Clamshell Enclosure (2026-12-23)

Before writing a single line of firmware or ordering prototype PCBs, we completed a full virtual verification pass of LUNACADE Rev 0.1 across three tracks: populated 3D PCB models in KiCad, `ngspice` circuit simulations, and a 3D-printable clamshell enclosure with studio renders in Blender.

---

## 1. Populated 3D Component Models in KiCad

Bare PCBs look flat in 3D view and hide mechanical clearance risks. We wrote a reproducible VRML 2.0 generator (`hardware/build_3d_models.py`) producing 23 dimensionally accurate 3D models (`hardware/3d-models/*.wrl`) for every populated footprint on both boards:
- `ESP32-S3-WROOM-1` (shield can + meander WiFi antenna), USB-C receptacle, push-push microSD cage, 24-pin and 40-pin ZIF FPC connectors, JST-PH headers, 15 tactile switches, slide switch, gull-wing & QFN ICs, ferrite power inductor, SMA diode, and 0603 passives/LEDs.
- Attached via portable `${KIPRJMOD}/../3d-models/<name>.wrl` paths (73 footprints on `lunacade-main`, 9 on `lunacade-top`) so the projects open identically in KiCad 10 on macOS.
- Re-verified with `kicad-cli pcb drc`: **0 errors, 0 unconnected items** on both boards.
- High-res raytraced renders saved in `hardware/renders/lunacade-*-populated-*.png`.

---

## 2. SPICE Circuit Simulations (`ngspice 44.2`)

Full report and netlists live in `hardware/simulations/SIMULATION-REPORT.md` and `hardware/simulations/plots/`. Simulating before fab immediately paid off by catching **two real-world Rev 0.1 issues**:

| # | Subcircuit | Measured Result | Verdict |
|---|---|---|---|
| 01 | USB-C / LiPo Load-Sharing (`SS34` + `AO3401A`) | `0.020 µA` back-feed (zero). With `R_GPD = 100 kΩ`, `SS34` reverse leakage holds `VBUS` at `2.53 V` on unplug, causing a `2.96 V` body-diode dip. Swapping `R_GPD` to `10 kΩ` fixes it cleanly (`3.64 V` min / `3.65 V` steady). | **Fix in Rev 0.2** (`R_GPD` → `10 kΩ`) |
| 02 | 3.3 V Buck-Boost WiFi TX Pulse (`200→900 mA`) | `-25.8 mV` droop (`3.274 V` min), zero ringing (even with 50% DC-bias derated `Cout`). | **PASS** (4× margin) |
| 03 | 20 kHz Backlight PWM (`AO3400A`) | `22.4 / 44.5 / 70.9 mA` @ 3.7 V; worst-case MOSFET power `0.50 mW`. Recommend ≤70% duty cap on USB power. | **PASS** |
| 04 | Battery Sense Divider + ADC1 Filter (`100k/100k + 100nF`) | `-76.0 dB` at 100 kHz (`15.3 µVpp` ripple, 52× below 12-bit LSB), `21 µA` quiescent drain. | **PASS** |
| 05 | 20 MHz i80 `TOP_WR` Over 120 mm Hinge FFC | `0 Ω` rings to `+4.88 V / -1.58 V` (exceeds ST7796S Abs Max). Adding `33–47 Ω` source termination brings edges to `3.39 V / -0.09 V` with >21 ns timing margin. | **Fix in Rev 0.2** (`33–47 Ω` series R) |

---

## 3. Clamshell Enclosure (STLs) & Blender Product Renders

Using the exact board outlines, M2 standoff coordinates, displays, and control locations from `hardware/build_main.py` and `hardware/build_top.py`, we modeled the full clamshell handheld in Blender 4.3.2 (`enclosure/lunacade.blend`, `enclosure/README.md`):
- **Closed footprint:** `150.0 × 94.0 × 26.5 mm` (`97.9 mm` depth including rear hollow hinge barrel).
- **6 watertight 3D-printable STLs** in `enclosure/stl/`: bottom shell, bottom cover, top outer lid, top bezel, full buttons set (D-pad, ABXY, Start/Home/Select, L/R shoulders), and dual PSP-style thumbstick caps.
- **4 Cycles studio showcase renders** in `enclosure/renders/`:
  1. `01_hero_open_3quarter.png` — Open 130° hero shot with both displays illuminated
  2. `02_closed_clamshell.png` — Closed pocketable clamshell with outer LUNACADE crescent logo
  3. `03_exploded_assembly.png` — 10-layer isometric exploded assembly
  4. `04_cutaway_internals.png` — Translucent cutaway verifying PCB, battery, hinge FFC, and display clearances

---

## Next Steps
1. Apply the two SPICE-discovered Rev 0.2 schematic/PCB tweaks (`R_GPD = 10 kΩ` and `33–47 Ω` series resistors on i80 lines) if Ben signs off on the mechanical layout.
2. Print an initial enclosure fit-check shell and move into LunaOS / firmware + PC simulator development.
