# LunaOS Lua 5.4 Developer API Reference

Every LunaOS system app and game is a Lua 5.4 script implementing three optional global lifecycle hooks:

```lua
function init()        -- Called once when the app/game loads
end

function update(dt)    -- Called at 60 Hz with delta time in seconds
end

function draw()        -- Called after update(dt) to render top/bottom graphics
end
```

Scripts run in a **sandboxed Lua 5.4 VM** (`base`, `table`, `string`, `math`, `utf8`). If a script throws a syntax or runtime error, LunaOS catches it safely, displays an on-screen diagnostic dialog, and lets the player press **HOME** or **A** to return to the Launcher without rebooting FreeRTOS.

---

## 1. `luna.gfx` — Fast 60 fps 2D RGB565 Renderer

Top screen logical resolution is **240×160** (crisp 2× nearest-neighbor scaled to **480×320**). Bottom screen direct resolution is **320×240**. All colors are 24-bit hex integers (e.g. `0x3DF5FF`).

- `luna.gfx.screen("top" | "bottom")` — Select target screen.
- `luna.gfx.width()`, `luna.gfx.height()` — Current target dimensions.
- `luna.gfx.clear(rgb24)` — Fill screen with color.
- `luna.gfx.pixel(x, y, rgb24)`
- `luna.gfx.line(x0, y0, x1, y1, rgb24)`
- `luna.gfx.rect(x, y, w, h, rgb24)` / `luna.gfx.fill_rect(x, y, w, h, rgb24)`
- `luna.gfx.circle(cx, cy, r, rgb24)` / `luna.gfx.fill_circle(cx, cy, r, rgb24)`
- `luna.gfx.tri(x0, y0, x1, y1, x2, y2, rgb24)` / `luna.gfx.fill_tri(...)`
- `luna.gfx.text(str, x, y, rgb24, [scale])` — Built-in crisp 5×7 pixel font.
- `luna.gfx.sprite_new(w, h, palette_tbl, pixels_str) -> id` — Define a pixel-art sprite (`.` = transparent, `0-9`/`A-F` = palette index).
- `luna.gfx.sprite(id, x, y, [scale], [flip_x], [flip_y])` — Draw sprite.
- `luna.gfx.camera(x, y)` — Set 2D camera offset.
- `luna.gfx.shake(intensity)` — Trigger decaying screen shake.

---

## 2. `luna.ui` — LVGL v9 Dual-Display Widget Bridge

All widgets are real **LVGL v9.2.2** objects with hardware touch hit-testing and dark-theme styling. Default screen is `"bottom"` (320×240 touchscreen).

- `luna.ui.clear([screen])` — Remove all widgets on `"bottom"`, `"top"`, or `"both"` and release Lua callback refs.
- `luna.ui.set_bg(rgb24, [screen])` — Set screen background color.
- `luna.ui.panel({ parent, screen, x, y, w, h, bg, border, border_w, radius }) -> id`
- `luna.ui.label({ parent, screen, text, x, y, color, font_size, align }) -> id` (`font_size`: 12, 14, 16, or 20; `align`: `"left"`, `"center"`, `"right"`).
- `luna.ui.button({ parent, screen, text, x, y, w, h, bg, text_color, radius, on_click }) -> id`
- `luna.ui.bar({ parent, screen, x, y, w, h, min, max, value, color, bg }) -> id`
- `luna.ui.slider({ parent, screen, x, y, w, h, min, max, value, on_change }) -> id`
- `luna.ui.set_text(id, str)` — Update label or button text.
- `luna.ui.set_value(id, val)` — Update bar or slider value.
- `luna.ui.set_bg_color(id, rgb24)` — Change widget background color.
- `luna.ui.set_visible(id, bool)` — Show/hide widget.
- `luna.ui.toast(title, subtitle, [accent_rgb24])` — Display floating LVGL notification banner on the top layer (auto-dismisses after 3.2 s).

---

## 3. `luna.input` — Buttons, Analog Sticks, Touch & Hall Sensor

Button names: `"up"`, `"down"`, `"left"`, `"right"`, `"a"`, `"b"`, `"x"`, `"y"`, `"l"`, `"r"`, `"start"`, `"select"`, `"home"`.

- `luna.input.pressed(btn) -> bool`
- `luna.input.just_pressed(btn) -> bool`
- `luna.input.released(btn) -> bool`
- `luna.input.stick("left" | "right") -> x, y` (floats in `[-1.0, 1.0]`)
- `luna.input.touch() -> pressed, x, y` (bottom screen coordinates `0..319`, `0..239`)
- `luna.input.lid_open() -> bool` (DRV5032 Hall sensor)

---

## 4. `luna.audio` — 4-Channel Chiptune & SFX Synth

- `luna.audio.beep(freq_hz, duration_ms, [wave], [vol])` — `wave`: `"square"`, `"triangle"`, `"saw"`, `"noise"`.
- `luna.audio.sfx(name)` — Presets: `"click"`, `"laser"`, `"hit"`, `"explosion"`, `"powerup"`, `"achievement"`, `"dash"`.
- `luna.audio.set_volume(0..100)` / `luna.audio.get_volume() -> int`

---

## 5. `luna.ach` — Persistent Achievements

- `luna.ach.unlock(id, title, desc) -> bool` — Unlocks trophy, persists to disk/SD, and triggers a gold LVGL toast + fanfare SFX on first unlock.
- `luna.ach.progress(id, cur, max)` — Updates progress; auto-unlocks when `cur >= max`.
- `luna.ach.list() -> table` — Returns array of `{ id, title, desc, unlocked, cur, max }`.

---

## 6. `luna.sys` — System & Lifecycle

- `luna.sys.fps() -> number`
- `luna.sys.mem_kb() -> int` (Lua GC heap usage in KB)
- `luna.sys.ticks_ms() -> int`
- `luna.sys.launch_game(game_id)`
- `luna.sys.exit_to_launcher()`
- `luna.sys.list_games() -> table`
- `luna.sys.platform() -> string`
- `luna.sys.battery() -> int`, `luna.sys.wifi() -> bool`, `luna.sys.set_wifi(bool)`
- `luna.sys.set_brightness(10..100)`, `luna.sys.get_brightness() -> int`