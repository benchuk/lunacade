# LUNACADE 3D Clamshell Enclosure & Product Renders (Rev 0.1)

Open-source, home-3D-printable clamshell enclosure for the **LUNACADE** dual-screen handheld console, designed around the exact **Rev 0.1 KiCad PCBs** (`lunacade-main` 144 × 88 mm and `lunacade-top` 74 × 38 mm).

---

## Overall Mechanical Dimensions

| Parameter | Dimension | Notes |
|---|---|---|
| **Closed Footprint (W × D)** | **150.0 × 94.0 mm** | 97.9 mm depth including rear hinge barrel protrusion |
| **Closed Thickness (H)** | **26.5 mm** | Bottom half 17.0 mm + Top lid 9.5 mm |
| **Open Footprint (at 130°)** | **~150 × 180 mm** | Ergonomic viewing angle for dual-screen play |
| **Main PCB Cavity** | **145.6 × 89.6 mm** | Fits 144 × 88 mm Main PCB with 0.8 mm perimeter clearance |
| **PCB Mounting** | **6× M2 bosses** | Matches Main PCB holes `H1..H6` (4 corners + 2 bottom-center) |
| **Top Adapter Mounting** | **4× M2 bosses** | Matches Top Adapter PCB holes `H1..H4` (74 × 38 mm) |
| **Bottom Display Window** | **67.0 × 50.5 mm** | Frames 3.2" IPS 320×240 (4:3) with resistive touch |
| **Top Display Window** | **75.0 × 50.5 mm** | Frames 3.5" IPS 480×320 (3:2) |
| **Battery Bay** | **80 × 50 × 6.0 mm** | Fits 3000 mAh 605080 LiPo pouch + 8 Ω 28×16 mm speaker |
| **Hollow Hinge Barrel** | **Ø 10.8 mm outer / Ø 7.2 mm inner** | Routes 24-pin 0.5 mm FFC rolling loop + two metal torque hinges |

---

## Controls & Port Alignment (Matched to `lunacade-main`)

- **Left Side**: Recessed classic cross **D-Pad** (`SW2..SW5`) + low-profile **PSP-style analog thumbstick** (`J7`)
- **Right Side**: 4× domed **ABXY** buttons (`SW6..SW9`) with LUNACADE accent rings + right low-profile **PSP-style analog thumbstick** (`J8`)
- **Lower Deck**: **Start**, **Home**, and **Select** low-profile buttons (`SW12..SW14`) + 5-slot acoustic speaker grille
- **Rear Shoulders**: Contoured **L** and **R** shoulder triggers (`SW10..SW11`) flanking the central hollow hinge
- **Perimeter Ports**: Front-center **USB-C** charging/flashing port (`J1`), right-edge **microSD** slot (`J2`), left-edge **power slide switch** (`SW1`)

---

## 3D-Printable STL Inventory (`stl/`)

All STLs are exported in **exact millimeters** (1 unit = 1 mm) and verified watertight for PrusaSlicer, OrcaSlicer, and Bambu Studio.

| File | Dimensions (mm) | Triangles | Recommended Print Orientation & Notes |
|---|---|---|---|
| `lunacade-bottom-shell.stl` | 150.0 × 97.9 × 20.9 | 3,998 | Print **top-deck face down** on smooth/textured PEI sheet; tree supports only under rear hinge knuckles & USB-C/SD cutouts. |
| `lunacade-bottom-cover.stl` | 150.0 × 94.0 × 3.2 | 1,414 | Print **flat outer-face down**; **zero supports needed**. Secures with 6× M2×6 mm countersunk screws. |
| `lunacade-top-lid-outer.stl` | 150.0 × 97.9 × 14.4 | 1,318 | Print **outer lid face down**; light supports only under the center hinge barrel. |
| `lunacade-top-bezel.stl` | 148.0 × 92.0 × 2.2 | 784 | Print **flat face down**; **zero supports needed**. Snap-fits / glues into top lid over 3.5" IPS panel. |
| `lunacade-buttons-set.stl` | 134.0 × 85.2 × 7.6 | 3,698 | Contains D-Pad, ABXY, Start/Select/Home, and L/R triggers. Split to objects in slicer; print at **0.12–0.16 mm** layer height. |
| `lunacade-thumbstick-caps.stl` | 123.2 × 15.2 × 5.9 | 636 | Left & right concave low-profile thumbstick caps. Print in matte **PLA/PETG** or **95A TPU** for extra thumb grip. |

### Recommended 3D Print Settings
- **Nozzle**: 0.4 mm (0.2 mm optional for ultra-crisp buttons)
- **Layer Height**: 0.16 mm (shells) / 0.12 mm (buttons & thumbstick caps)
- **Perimeters / Walls**: 3–4 walls (1.2–1.6 mm) for strong hinge knuckles
- **Infill**: 20% Gyroid (40% modifier around hinge knuckles)
- **Material**: **PETG** (recommended for durability & heat resistance near LiPo/USB-C) or **Matte PLA+** (Deep Midnight Navy `#0F1733` shell, Charcoal buttons, Cyan/Violet/Magenta accent filaments)

---

## Hinge & FFC Ribbon Assembly

1. Insert the two metallic **friction torque hinge barrels** (Ø 5.8 mm) into the left and right outer knuckles of `lunacade-bottom-shell` and engage them with the central knuckle of `lunacade-top-lid-outer`.
2. Thread the **24-pin 0.5 mm pitch FFC cable** (150 mm length, reverse/same-side per connector orientation) in a gentle **rolling C-loop** through the Ø 7.2 mm hollow center bore of the top lid knuckle so the ribbon flexes without kinking through 0°–160° lid travel.
3. Seat the 3.5" IPS panel into `lunacade-top-lid-outer`, plug its 40-pin FPC into `lunacade-top` `J2`, connect the 24-pin hinge FFC to `J1`, and snap on `lunacade-top-bezel`.
4. Drop the buttons, thumbstick caps, 3.2" bottom IPS module, and `lunacade-main` PCB into `lunacade-bottom-shell`, connect the 3000 mAh LiPo (`J4`) and 8 Ω speaker (`J5`), and fasten `lunacade-bottom-cover` with 6× M2 screws.

---

## Blender Scene & Product Renders

- **Master Scene**: `lunacade.blend` (Blender 4.3, Cycles CPU, studio 3-point lighting, rigged `HingePivot` empty)
- **Reproducible Generator**: `build_blender_scene.py` & `make_textures.py`
- **Rendered Showcase Illustrations (`renders/`)**:
  1. `01_hero_open_3quarter.png` — Hero 3/4 product shot (open at 130°, both screens illuminated)
  2. `02_closed_clamshell.png` — Closed pocketable clamshell showing the LUNACADE lid emblem and perimeter ports
  3. `03_exploded_assembly.png` — 10-layer isometric exploded view of every enclosure and electronic component
  4. `04_cutaway_internals.png` — Translucent ghosted shell X-ray view verifying internal PCB, battery, hinge FFC, and display clearances
