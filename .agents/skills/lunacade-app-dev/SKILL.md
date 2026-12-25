---
name: lunacade-app-dev
description: Develop, test, and debug Lua 5.4 games and apps for the LUNACADE dual-screen clamshell handheld (LunaOS). Use when creating a new LUNACADE game or utility app, editing files under games/, using the luna.* Lua API (gfx, ui, input, audio, ach, sys), or testing apps in the LunaOS desktop simulator.
---

# LUNACADE App & Game Development (LunaOS)

Build dual-screen Lua 5.4 apps and games for **LUNACADE** (ESP32-S3-WROOM-1-N16R8 + Desktop SDL2 Simulator).

## 1. Platform & Dual-Screen Architecture

| Display | Resolution | Primary API | Role |
|---|---|---|---|
| **Top Screen** (`3.5"` ST7796S) | `240×160` default (2× crisp upscale to `480×320`) **or** native `480×320` HD via `luna.gfx.set_resolution(480, 320)` | `luna.gfx.*` | 60 fps 2D RGB565 game canvas, sprites, gradients, 2.5D raycaster |
| **Bottom Screen** (`3.2"` ILI9341 Touch) | `320×240` direct | `luna.ui.*` (LVGL v9.2.2) or `luna.gfx.screen("bottom")` | Touch HUD, menus, inventory, virtual controls, settings, utility UI |

## 2. Where Apps Live & How to Register Them

- Every app/game is a **single self-contained Lua 5.4 script** at:
  ```
  games/<app_id>/main.lua
  ```
  Use lowercase `snake_case` for `<app_id>` (for example, `games/star_miner/main.lua`).
- **Rapid iteration (no C rebuild needed):** pass `--launch <app_id>` to the desktop simulator.
- **Adding to the Home Screen Launcher:** register the app in `os/luna_core/luna_bridge.c` inside `l_sys_list_games()` (`id`, `title`, `genre`, `meta`) and rebuild the simulator or ESP32-S3 firmware.
- On the ESP32-S3 target, the firmware build stages `games/` into SPIFFS at `/lua/games/<app_id>/main.lua`.

## 3. Lifecycle & Sandbox Rules

Implement up to three global hooks:

```lua
function init()       -- Called once on load: set resolution, create sprites, build bottom LVGL UI
end

function update(dt)   -- Called at 60 Hz with delta time in seconds
end

function draw()       -- Called after update(dt) to draw top (and optionally bottom) luna.gfx
end
```

Critical runtime constraints (from `os/luna_core/luna_runtime.c` and `luna_bridge.c`):
- **Sandboxed Lua 5.4 (`LUA_32BITS`):** only `base`, `table`, `string`, `math`, `utf8`, and global `luna.*` are available. There is **no** `io`, `os`, `package`, `debug`, or `require()` — keep each app self-contained in `main.lua`.
- **Safe error catching:** syntax/runtime errors are caught by LunaOS and shown on screen without rebooting the OS.
- **Clamp `dt`:** use `dt = math.min(dt, 0.05)` so physics stays stable across frame spikes.
- **Memory discipline (ESP32-S3):** avoid creating temporary tables or concatenating strings every frame in `update()`/`draw()`. Pre-create sprites and LVGL widgets in `init()`. Check heap usage with `luna.sys.mem_kb()`.
- **HOME button:** `HOME` (`Esc` in simulator) is intercepted by LunaOS to return to the Launcher; do not bind core gameplay to `HOME`.
- **Resource limits:**
  - `LUNA_MAX_SPRITES = 96` (16-color palette `0–9`/`A–F`, `.` = transparent).
  - `LUNA_MAX_ACH = 32` total across the OS.
  - **Achievement ID gotcha:** never prefix an achievement `id` with `luna_` — `luna_bridge.c` prunes legacy IDs starting with `luna_` on startup. Prefix IDs with your short app slug instead (e.g., `miner_first_ore`).

## 4. Dual-Screen Design Best Practices

1. **Choose Top Resolution Intentionally:**
   - Call `luna.gfx.set_resolution(480, 320)` in `init()` for crisp HD graphics, detailed HUDs, or 2.5D raycasting.
   - Leave the default `240×160` for chunky retro pixel-art games (automatically 2× scaled cleanly).
2. **Build Bottom LVGL Widgets Once:**
   - In `init()` (or on screen-state changes after `luna.ui.clear("bottom")`), create panels, labels, buttons, bars, and sliders via `luna.ui.*` and store their integer IDs.
   - Inside `update(dt)`, only call `luna.ui.set_text()`, `luna.ui.set_value()`, `luna.ui.set_bg_color()`, or `luna.ui.set_visible()` when values actually change. **Never recreate LVGL widgets every frame.**
3. **Controls & Ergonomics:**
   - Support both `D-Pad` (`up`/`down`/`left`/`right`) and `Left Analog Stick` (`luna.input.stick("left")` with a `~0.2` deadzone) for movement.
   - Use `A` for primary action/confirm, `B` for cancel/secondary, `X`/`Y` and `L`/`R` for extra abilities, `START` for pause, and bottom-screen LVGL buttons for quick actions (mute BGM, restart, powers, mode switch).
   - Optionally check `luna.input.lid_open()` to auto-pause when the clamshell closes.
4. **Audio:**
   - Use `luna.audio.sfx("click"|"laser"|"hit"|"explosion"|"powerup"|"achievement"|"dash")` for instant feedback and `luna.audio.beep(freq, ms, wave, vol)` on a step timer for lightweight chiptune BGM. Provide a mute toggle button on the bottom screen.

## 5. Build, Run & Verify in the Simulator

### Build Simulator (once)
- **macOS:** `brew install cmake sdl2` then `cd os && ./run_mac.sh`
- **Linux:**
  ```bash
  cmake -S os/simulator -B /tmp/lunacade-sim-build -G Ninja -DCMAKE_BUILD_TYPE=Release
  cmake --build /tmp/lunacade-sim-build -j
  ```

### Run Your App Interactively
```bash
/tmp/lunacade-sim-build/lunacade-sim \
  --lua-root os/lua --games-root games --launch <app_id>
```

### Headless Automated Smoke Test & Screenshot Verification
Always run a headless smoke test after creating or editing an app:
```bash
/tmp/lunacade-sim-build/lunacade-sim --headless \
  --lua-root os/lua --games-root games \
  --launch <app_id> --frames 60 \
  --screenshot /tmp/<app_id>_verify.png
```
Verify:
1. Exit code is `0` and stderr has **no** `[LunaOS] Lua error` lines.
2. Inspect `/tmp/<app_id>_verify.png` to confirm both the top screen (`480×320` or `240×160`) and bottom LVGL screen (`320×240`) render cleanly with readable contrast and zero clipped or overlapping widgets.

## 6. Reference Files

- Complete verified `luna.*` API signatures and defaults: [references/api.md](references/api.md)
- Ready-to-copy dual-screen Lua 5.4 starter template: [references/starter-template.lua](references/starter-template.lua)
- Existing reference games in this repo: `games/lunar_drifter/main.lua`, `games/luna_obby/main.lua`, `games/luna_doom/main.lua`, and system launcher `os/lua/system/launcher.lua`.
