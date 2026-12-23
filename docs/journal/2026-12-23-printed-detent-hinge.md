# 2026-12-23 — 100% 3D-Printed Snap-In Click-Detent Hinge Redesign

## Decision
Ben reviewed the AliExpress BOM and decided to eliminate the external mini clamshell hinges in favor of a **100% 3D-printed snap-in click-detent hinge** integrated cleanly into the LUNACADE clamshell enclosure (Option A) — flush from the outside, zero exposed metal hardware, and lower BOM cost.

## Mechanical Redesign (`enclosure/build_blender_scene.py`)
- **Central Hollow FFC Barrel (kept intact):** `lunacade-top-lid-outer` retains its **Ø 10.8 mm outer / Ø 7.2 mm inner** hollow center chamber (`X ∈ [-12.6, +12.6] mm`) so the 12.5 mm wide **24-pin 0.5 mm FFC ribbon** still routes in a gentle rolling C-loop with 5.25 mm clearance to each pin tip.
- **Integrated 0° / 130° Click-Detent Grooves:** Both ends of the top lid knuckle (`X ∈ [±12.6, ±18.0] mm`, Ø 6.4 mm bearing bore for 0.20 mm radial clearance) have radial detent grooves machined at **0° (closed)** and **130° (open)**.
- **Keyed Anti-Rotation Bottom Knuckles:** Left & right outer knuckles on `lunacade-bottom-shell` (`X ∈ [±18.25, ±30.0] mm`) feature dual-flat keyed bores (0.20 mm clearance) plus a **Ø 8.8 mm × 1.5 mm** outer counterbore recess so the pin caps sit **100% flush**.
- **New Printable Part — `enclosure/stl/lunacade-hinge-pins.stl`:** Pair of mirrored snap-in compliant split-fork axle pins (Ø 8.4 mm flush cap, dual-flat anti-rotation shank, 1.2 mm compliant spring slot with stress-relief hole, radial detent cam lobes, and chamfered barbed retention tips that snap behind the internal Ø 7.2 mm chamber step). Print flat in **PETG** at 0.12–0.16 mm / 100% infill for spring fatigue life.

## Verification & Assets
- **7 Watertight STLs exported in exact mm** (0 non-manifold edges across all 7 files).
- **Updated Screen Textures (`enclosure/make_textures.py`):** Replaced placeholder renders with pixel-exact 2× upscaled captures from current clean 3-game HD LunaOS screenshots (`15_luna_obby_hd.png` on top, `13_home_screen_3games.png` on bottom).
- **4 Cycles Showcase PNGs re-rendered** (`01_hero_open_3quarter.png` through `04_cutaway_internals.png`) with all Blender `tEXt` metadata chunks stripped.
- **Updated BOM (`hardware/BOM.md`, `hardware/BOM.csv`):** Removed external hinge line item; Off-Board subtotal dropped to **$25.65 (5×) / $20.30 (50×)** and Total Unit Cost dropped to **~$48.58 (5×) / ~$35.65 (50×)**.
