# LunaOS Lua 5.4 Complete API Reference

Verified directly against `os/luna_core/luna_bridge.c` and `os/luna_core/luna_gfx.h`.
All colors are 24-bit RGB hex integers (e.g., `0x3DF5FF`).

## `luna.gfx` — 2D RGB565 Renderer & 2.5D Raycaster

- `luna.gfx.screen("top" | "bottom")` — Select draw target.
- `luna.gfx.set_resolution(w, h)` — Set top screen logical resolution (`240, 160` default 2× upscaled, or `480, 320` native HD 1:1).
- `luna.gfx.width() -> int`, `luna.gfx.height() -> int` — Current target dimensions.
- `luna.gfx.clear([rgb24])` — Fill current screen (default `0x0B1026`).
- `luna.gfx.camera([x], [y])` — Set 2D camera offset (default `0, 0`).
- `luna.gfx.shake([intensity])` — Trigger decaying screen shake (default `3`).
- `luna.gfx.pixel(x, y, rgb24)`
- `luna.gfx.line(x0, y0, x1, y1, rgb24)`
- `luna.gfx.rect(x, y, w, h, rgb24)` / `luna.gfx.fill_rect(x, y, w, h, rgb24)`
- `luna.gfx.rrect(x, y, w, h, radius, rgb24)` — Filled rounded rectangle.
- `luna.gfx.vgrad(x, y, w, h, top_rgb24, bot_rgb24)` — Vertical color gradient fill.
- `luna.gfx.blend_rect(x, y, w, h, rgb24, [alpha])` — Alpha-blended rectangle (`alpha`: `0..255` integer or `0.0..1.0` float, default `128`).
- `luna.gfx.circle(cx, cy, r, rgb24)` / `luna.gfx.fill_circle(cx, cy, r, rgb24)`
- `luna.gfx.circle_grad(cx, cy, r, inner_rgb24, outer_rgb24, [alpha])` — Radial gradient glow circle (`alpha`: `0..255` or `0.0..1.0`, default `255`).
- `luna.gfx.tri(x0, y0, x1, y1, x2, y2, rgb24)` / `luna.gfx.fill_tri(x0, y0, x1, y1, x2, y2, rgb24)`
- `luna.gfx.text(str, x, y, [rgb24], [scale])` — Built-in 5×7 pixel font (defaults: `0xFFFFFF`, `scale = 1`).
- `luna.gfx.sprite_new(w, h, palette_tbl, pixels_str) -> id`
  - Max `96` sprites (`LUNA_MAX_SPRITES`).
  - `palette_tbl`: table mapping `0..15` (or 1-based `1..16`) to RGB24 hex colors.
  - `pixels_str`: `w * h` characters using `'0'-'9'`, `'A'-'F'` (palette index) and `'.'` (transparent).
- `luna.gfx.sprite(id, x, y, [scale], [flip_x], [flip_y])` — Integer-scaled sprite draw.
- `luna.gfx.scale_sprite(id, x, y, sx, [sy], [flip_x], [flip_y], [tint_rgb24], [tint_alpha])` — Float-scaled sprite draw with optional hit-flash/tint (`tint_alpha`: `0..255` or `0.0..1.0`, default `0`).
- `luna.gfx.raycast_world(map_tbl, map_w, map_h, px, py, pang, fov, view_y0, view_h, [muzzle_light])` — C-accelerated textured 2.5D DDA raycaster (`map_tbl` can be 1D `map_w * map_h` or 2D `[y][x]`, max `4096` cells).
- `luna.gfx.raycast_sprite(spr_id, wx, wy, px, py, pang, fov, view_y0, view_h, [scale], [y_off], [hit_flash])` — Depth-buffered 3D billboard sprite in the raycast viewport.

## `luna.ui` — LVGL v9.2.2 Touchscreen Widget Bridge

Default screen is `"bottom"` (`320×240`). Pass `parent = panel_id` to nest widgets inside a panel.

- `luna.ui.clear([screen])` — Clear `"bottom"` (default), `"top"`, or `"both"` and release Lua callbacks.
- `luna.ui.set_bg(rgb24, [screen])` — Set background color.
- `luna.ui.panel({ parent, screen, x, y, w, h, bg, border, border_w, radius, scrollable, on_click }) -> id`
- `luna.ui.label({ parent, screen, text, x, y, color, font_size, align }) -> id`
  - `font_size`: `12`, `14`, `16`, or `20`. `align`: `"left"`, `"center"`, `"right"`.
- `luna.ui.button({ parent, screen, text, x, y, w, h, bg, text_color, radius, on_click }) -> id`
- `luna.ui.bar({ parent, screen, x, y, w, h, min, max, value, color, bg }) -> id`
- `luna.ui.slider({ parent, screen, x, y, w, h, min, max, value, on_change }) -> id` (`on_change(val)` receives integer value).
- `luna.ui.set_text(id, str)`
- `luna.ui.set_value(id, val)`
- `luna.ui.set_bg_color(id, rgb24)`
- `luna.ui.set_visible(id, bool)`
- `luna.ui.scroll_to_y(id, y, [anim])` / `luna.ui.scroll_to_view(id, [anim])` / `luna.ui.get_scroll_y(id) -> int`
- `luna.ui.toast(title, [subtitle], [accent_rgb24])` — Auto-dismissing floating notification banner.

## `luna.input` — Controls, Touch & Hall Lid Sensor

Button names (case-insensitive): `"up"`, `"down"`, `"left"`, `"right"`, `"a"`, `"b"`, `"x"`, `"y"`, `"l"`, `"r"`, `"start"`, `"select"`, `"home"`.

- `luna.input.pressed(btn) -> bool`
- `luna.input.just_pressed(btn) -> bool`
- `luna.input.released(btn) -> bool`
- `luna.input.stick("left" | "right") -> x, y` (floats in `[-1.0, 1.0]`)
- `luna.input.touch() -> pressed, x, y` (`0..319`, `0..239` on bottom screen)
- `luna.input.lid_open() -> bool` (DRV5032 Hall sensor)

## `luna.audio` — 4-Channel Chiptune & SFX Synth (22.05 kHz)

- `luna.audio.beep(freq_hz, duration_ms, [wave], [vol])`
  - `wave`: `"square"` (default), `"triangle"`, `"saw"`, `"noise"`. `vol`: `0.0..1.0` (default `0.4`).
- `luna.audio.sfx(name)` — Presets: `"click"`, `"laser"`, `"hit"`, `"explosion"`, `"powerup"`, `"achievement"`, `"dash"`.
- `luna.audio.set_volume(0..100)` / `luna.audio.get_volume() -> int`

## `luna.ach` — Persistent Achievements

- `luna.ach.unlock(id, [title], [desc]) -> bool` — Persists to disk/SD; returns `true` on first unlock and shows gold toast + fanfare. **Do not start `id` with `luna_`.**
- `luna.ach.progress(id, cur, max)` — Updates progress; auto-unlocks when `cur >= max`.
- `luna.ach.list() -> table` — Array of `{ id, title, desc, unlocked, cur, max }`.

## `luna.sys` — System & Lifecycle

- `luna.sys.fps() -> number`
- `luna.sys.mem_kb() -> int`
- `luna.sys.ticks_ms() -> int`
- `luna.sys.launch_game(game_id)`
- `luna.sys.exit_to_launcher()`
- `luna.sys.list_games() -> table`
- `luna.sys.platform() -> string`
- `luna.sys.battery() -> int`
- `luna.sys.wifi() -> bool`, `luna.sys.set_wifi(bool)`
- `luna.sys.set_brightness(10..100)`, `luna.sys.get_brightness() -> int`
- `luna.sys.boot_tab() -> string`
