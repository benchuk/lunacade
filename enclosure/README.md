# LUNACADE 3D Clamshell Enclosure & Product Renders (Rev 0.1)

Open-source, home-3D-printable clamshell enclosure for the **LUNACADE** dual-screen handheld console, designed around the exact **Rev 0.1 KiCad PCBs** (`lunacade-main` 144 × 88 mm and `lunacade-top` 74 × 38 mm) with a **100% 3D-printed snap-in click-detent hinge** (zero external hinge hardware).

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
| **Hollow Click-Detent Hinge** | **Ø 10.8 mm outer / Ø 7.2 mm inner** | 100% 3D-printed snap-in split-fork detent pins (0° closed / 130° open) + central 24-pin 0.5 mm FFC rolling C-loop |

---

## Controls & Port Alignment (Matched to `lunacade-main`)

- **Left Side**: Recessed classic cross **D-Pad** (`SW2..SW5`) + low-profile **PSP-style analog thumbstick** (`J7`)
- **Right Side**: 4× domed **ABXY** buttons (`SW6..SW9`) with LUNACADE accent rings + right low-profile **PSP-style analog thumbstick** (`J8`)
- **Lower Deck**: **Start**, **Home**, and **Select** low-profile buttons (`SW12..SW14`) + 5-slot acoustic speaker grille
- **Rear Shoulders**: Contoured **L** and **R** shoulder triggers (`SW10..SW11`) flanking the central hollow hinge
- **Perimeter Ports**: Front-center **USB-C** charging/flashing port (`J1`), right-edge **microSD** slot (`J2`), left-edge **power slide switch** (`SW1`)

---

## 3D-Printable STL Inventory (`stl/`)

All **7 STLs** are exported in **exact millimeters** (1 unit = 1 mm) and verified **100% watertight** (0 non-manifold edges) for PrusaSlicer, OrcaSlicer, and Bambu Studio.

| File | Dimensions (mm) | Triangles | Recommended Print Orientation & Notes |
|---|---|---|---|
| `lunacade-bottom-shell.stl` | 150.00 × 97.90 × 20.90 | 4,264 | Print **top-deck face down** on smooth/textured PEI sheet; tree supports only under rear hinge knuckles & USB-C/SD cutouts. Features keyed anti-rotation hinge bores + flush outer cap recesses. |
| `lunacade-bottom-cover.stl` | 150.00 × 94.00 × 3.20 | 1,414 | Print **flat outer-face down**; **zero supports needed**. Secures with 6× M2×6 mm countersunk screws. |
| `lunacade-top-lid-outer.stl` | 150.00 × 97.90 × 14.40 | 1,856 | Print **outer lid face down**; light supports only under the center hinge barrel. Integrates Ø 7.2 mm hollow FFC chamber and 0° / 130° radial click-detent grooves. |
| `lunacade-top-bezel.stl` | 148.00 × 92.00 × 2.20 | 784 | Print **flat face down**; **zero supports needed**. Snap-fits / glues into top lid over 3.5" IPS panel. |
| `lunacade-buttons-set.stl` | 134.00 × 85.20 × 7.60 | 3,698 | Contains D-Pad, ABXY, Start/Select/Home, and L/R triggers. Split to objects in slicer; print at **0.12–0.16 mm** layer height. |
| `lunacade-thumbstick-caps.stl` | 123.20 × 15.20 × 5.90 | 636 | Left & right concave low-profile thumbstick caps. Print in matte **PLA/PETG** or **95A TPU** for extra thumb grip. |
| `lunacade-hinge-pins.stl` | 60.00 × 8.40 × 8.40 | 1,064 | Pair of mirrored **snap-in compliant click-detent split axle pins** (each 18.6 mm long × Ø 8.4 mm flush cap, 0.20 mm radial clearance). Split to objects in slicer and **print flat on the keyed shank side in PETG** (0.12–0.16 mm layers, 100% infill / 4+ perimeters) so layer lines run along the compliant spring prongs for maximum snap-fit fatigue life. |

### Recommended 3D Print Settings
- **Nozzle**: 0.4 mm (0.2 mm optional for ultra-crisp buttons)
- **Layer Height**: 0.16 mm (shells) / 0.12 mm (buttons, thumbstick caps, and hinge pins)
- **Perimeters / Walls**: 3–4 walls (1.2–1.6 mm) for strong hinge knuckles; **100% infill** on `lunacade-hinge-pins.stl`
- **Infill**: 20% Gyroid (40% modifier around hinge knuckles)
- **Material**: **PETG strongly recommended** (required for compliant click-detent spring life on the snap-in hinge pins and heat resistance near LiPo/USB-C); Matte PLA+ works for cosmetic outer parts (Deep Midnight Navy `#0F1733` shell, Charcoal/Slate buttons & hinge pins, Cyan/Violet/Magenta accent filaments)
- **Print Clearances**: 0.20 mm radial clearance on keyed bores & bearing surfaces; 0.25 mm axial clearance between knuckles

---

## Hinge & FFC Ribbon Assembly (100% 3D-Printed Snap-In Click-Detent)

1. **Thread the FFC first:** Route the **24-pin 0.5 mm pitch FFC cable** (150 mm length, Type-A same-side) in a gentle **rolling C-loop** through the **Ø 7.2 mm hollow center chamber** of `lunacade-top-lid-outer` so the ribbon flexes smoothly without kinking through 0°–130°+ lid travel.
2. **Align the knuckles:** Seat the central knuckle of `lunacade-top-lid-outer` between the left and right outer knuckles of `lunacade-bottom-shell`.
3. **Snap in the printed detent pins:** Align the dual anti-rotation flats on each PETG split axle pin (`lunacade-hinge-pins.stl`) with the keyed bores of `lunacade-bottom-shell` and press firmly from the outside until the chamfered barbed tip **clicks** behind the internal Ø 7.2 mm FFC chamber step. The Ø 8.4 mm cap seats **100% flush** inside the outer knuckle recess—zero exposed metal hardware, and 5.25 mm clearance on each side of the 12.5 mm FFC ribbon.
4. **Verify click-detents:** Open and close the lid a few times to bed in the PETG compliant split-fork prongs; the lid snaps cleanly into **0° (closed)** and **130° (open)**.
5. **Finish electronics:** Seat the 3.5" IPS panel into `lunacade-top-lid-outer`, plug its 40-pin FPC into `lunacade-top` `J2`, connect the 24-pin hinge FFC to `J1`, and snap on `lunacade-top-bezel`. Drop the buttons, thumbstick caps, 3.2" bottom IPS module, and `lunacade-main` PCB into `lunacade-bottom-shell`, connect the 3000 mAh LiPo (`J4`) and 8 Ω speaker (`J5`), and fasten `lunacade-bottom-cover` with 6× M2 screws.

---

## Blender Scene & Product Renders

- **Master Scene**: `lunacade.blend` (Blender 4.3, Cycles CPU, studio 3-point lighting, rigged `HingePivot` empty)
- **Reproducible Generator**: `build_blender_scene.py` & `make_textures.py` (uses current clean 3-game HD LunaOS captures)
- **Rendered Showcase Illustrations (`renders/`)**:
  1. `01_hero_open_3quarter.png` — Hero 3/4 product shot (open at 130°, both screens illuminated, flush 3D-printed hinge)
  2. `02_closed_clamshell.png` — Closed pocketable clamshell showing the LUNACADE lid emblem and perimeter ports
  3. `03_exploded_assembly.png` — 10-layer isometric exploded view including the pair of 3D-printed snap-in detent hinge pins
  4. `04_cutaway_internals.png` — Translucent ghosted shell X-ray view verifying internal PCB, battery, snap-in detent pins, hollow FFC rolling C-loop, and display clearances
