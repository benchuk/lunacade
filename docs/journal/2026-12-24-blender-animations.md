# 2026-12-24 — LUNACADE Realistic Blender Animations & Studio Stills

## Summary
Built a photorealistic Blender product-visualization scene of the LUNACADE clamshell enclosure (3D-printed click-detent hinge, 24-pin FFC ribbon, clean LunaOS / LUNA OBBY screens) and produced **3 animation clips** and **4 studio stills** for the blog post and YouTube video. All work lives in `enclosure/animation/` and was done on a copy of the enclosure scene (`lunacade_base.blend`); the original enclosure files were not modified.

## Files
| Path | Description |
|---|---|
| `enclosure/animation/build_animations.py` | Scene builder + renderer (Blender 4.3, headless) |
| `enclosure/animation/lunacade_animated.blend` | Master file with 3 scenes: `Shot01_Clamshell_Hinge`, `Shot02_Exploded_Assembly`, `Shot03_Hero_Turntable` |
| `enclosure/animation/stills/` | 4 × 1920×1080 studio stills (metadata stripped) |
| `enclosure/animation/videos/` | 3 × 1280×720 H.264 clips |
| `enclosure/animation/frames/shot0{1,2,3}_*/` | Rendered PNG frame sequences (every 2nd frame) |
| `enclosure/animation/previews/` | 1280×720 check frames used during look development |

## Scene & Shaders
- **Shell materials (FDM PETG):** Principled BSDF with procedural Z-band wave texture for fine print layer lines, fine noise bump, roughness variation (~0.28–0.78 depending on part), slight coat. Navy shell, darker navy, slate shoulder buttons, charcoal buttons, matte rubber stick.
- **Bezel:** glossy black with clear coat (roughness 0.14).
- **Screens:** emissive glossy IPS look; top screen shows the LUNA OBBY game (`textures/screen_top_game.png`, emission 1.35), bottom screen shows the LunaOS home menu (`textures/screen_bottom_os.png`, emission 1.25). Lid carries the LUNACADE crescent-moon logo decal (`textures/lid_logo_decal.png`).
- **FFC ribbon:** translucent amber Kapton shader with 24 copper-trace bands; the ribbon mesh flexes with the hinge angle through shape keys driven by the `HingePivot` rotation.
- **Studio:** seamless cyclorama, 4-light area rig (warm key softbox, cool fill, cyan and violet rim lights), AgX view transform, exposure −0.10, Cycles on CPU.

## Animation Clips
| Clip | Scene | Content | Frames (rendered) | Output |
|---|---|---|---|---|
| `videos/01_lid_open_close.mp4` | Shot01 (120 frames @ 24 fps) | Lid opens to ~130° with camera move, holds, closes | 60 (step 2) | 1280×720, 18 fps, 3.33 s |
| `videos/02_exploded_assembly.mp4` | Shot02 (144 frames @ 24 fps) | Exploded assembly: shell halves, PCBs, screens, buttons, hinge separate and reassemble | 72 (step 2) | 1280×720, 18 fps, 4.00 s |
| `videos/03_hero_turntable.mp4` | Shot03 (120 frames @ 24 fps) | Open console, lid fixed at 130°, camera orbits 360° at radius 385 mm with gentle height bob | 60 (step 2) | 1280×720, 18 fps, 3.33 s |

All three clips: H.264 High profile (level 3.1), yuv420p, CRF 18, `+faststart`.
Encode command (run from `enclosure/animation/`):
```bash
ffmpeg -framerate 18 -pattern_type glob -i 'frames/shot03_turntable/frame_*.png' \
  -c:v libx264 -preset medium -crf 18 -pix_fmt yuv420p -movflags +faststart \
  videos/03_hero_turntable.mp4
```
Note: the clips are 1280×720 (not 1080p) to keep CPU render time reasonable; stills are full 1920×1080.

Shot 03 was interrupted after 33 frames (0001–0065). The remaining 27 frames (0067–0119) were rendered with identical settings (1280×720, 16 samples, step 2) using a small helper that skips existing frames, `/workspace/gamepad-scratch/render_shot03_missing.py`.

## Studio Stills (1920×1080, 96 samples)
| Still | Content |
|---|---|
| `stills/still_01_hero_open.png` | Hero shot, console open, both screens lit |
| `stills/still_02_hinge_ffc_closeup.png` | Close-up of the printed hinge and the FFC ribbon (68 mm lens) |
| `stills/still_03_exploded_assembly.png` | Exploded assembly view |
| `stills/still_04_closed_clamshell.png` | Closed clamshell, lid logo visible |

The Blender render metadata chunks (`eXIf`, `oFFs`, `pHYs`) were removed from all 4 stills without changing pixels. The screens and decal use only original LUNACADE / LunaOS artwork (no third-party characters).

## How to Re-render
```bash
cd /workspace/gamepad-project/enclosure/animation
# Rebuild the master .blend (overwrites lunacade_animated.blend)
blender -b --python build_animations.py -- --mode build
# Re-render the 4 studio stills
blender -b --python build_animations.py -- --mode stills
# Render a clip's frames (shot 1, 2 or 3); note: this re-renders every frame in the range
blender -b --python build_animations.py -- --mode render --shot 3 --samples 16 --step 2
```
Then encode with the ffmpeg command above (swap the frames folder and output name for shots 1 and 2).
