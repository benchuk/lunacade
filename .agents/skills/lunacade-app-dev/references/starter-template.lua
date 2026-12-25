-- LUNACADE Dual-Screen Starter App (Lua 5.4 / LunaOS)
-- Top screen:    480x320 native HD 60fps canvas (luna.gfx)
-- Bottom screen: 320x240 LVGL v9.2.2 touchscreen HUD (luna.ui)

local W, H = 480, 320
local player = { x = W * 0.5, y = H * 0.5, speed = 160 }
local score = 0
local last_score = -1
local paused = false
local muted = false
local elapsed = 0

-- LVGL widget handles (created once in init)
local h_score = -1
local h_status = -1
local h_pause_btn = -1
local h_mute_btn = -1

local function play_sfx(name)
  if not muted then
    luna.audio.sfx(name)
  end
end

local function build_bottom_ui()
  luna.ui.clear("bottom")
  luna.ui.set_bg(0x0B1026, "bottom")

  local header = luna.ui.panel({
    x = 8, y = 8, w = 304, h = 54,
    bg = 0x131B3A, border = 0x263566, radius = 10
  })
  luna.ui.label({
    parent = header, text = "MY LUNACADE APP",
    x = 12, y = 8, color = 0x3DF5FF, font_size = 16
  })
  h_score = luna.ui.label({
    parent = header, text = "SCORE: 0",
    x = 12, y = 30, color = 0xF8FAFC, font_size = 14
  })

  h_status = luna.ui.label({
    text = "Move: Stick / D-Pad   Action: A",
    x = 12, y = 78, color = 0x94A3B8, font_size = 14
  })

  h_pause_btn = luna.ui.button({
    text = "PAUSE", x = 12, y = 120, w = 142, h = 44,
    bg = 0x3DF5FF, text_color = 0x0B1026, radius = 10,
    on_click = function()
      paused = not paused
      luna.ui.set_text(h_pause_btn, paused and "RESUME" or "PAUSE")
      play_sfx("click")
    end
  })

  h_mute_btn = luna.ui.button({
    text = "SFX: ON", x = 166, y = 120, w = 142, h = 44,
    bg = 0x1E294B, text_color = 0xF8FAFC, radius = 10,
    on_click = function()
      muted = not muted
      luna.ui.set_text(h_mute_btn, muted and "SFX: OFF" or "SFX: ON")
    end
  })

  luna.ui.button({
    text = "EXIT TO LAUNCHER", x = 12, y = 180, w = 296, h = 44,
    bg = 0x334155, text_color = 0xF8FAFC, radius = 10,
    on_click = function()
      luna.sys.exit_to_launcher()
    end
  })
end

function init()
  luna.gfx.screen("top")
  luna.gfx.set_resolution(W, H)
  build_bottom_ui()
end

function update(dt)
  dt = math.min(dt, 0.05)

  -- Auto-pause if clamshell lid closes
  if not luna.input.lid_open() then
    paused = true
    return
  end

  if luna.input.just_pressed("start") then
    paused = not paused
    luna.ui.set_text(h_pause_btn, paused and "RESUME" or "PAUSE")
    play_sfx("click")
  end
  if paused then return end

  elapsed = elapsed + dt

  local sx, sy = luna.input.stick("left")
  local dx, dy = 0, 0
  if math.abs(sx) > 0.2 then dx = sx end
  if math.abs(sy) > 0.2 then dy = sy end
  if luna.input.pressed("left")  then dx = -1 end
  if luna.input.pressed("right") then dx = 1  end
  if luna.input.pressed("up")    then dy = -1 end
  if luna.input.pressed("down")  then dy = 1  end

  player.x = math.max(16, math.min(W - 16, player.x + dx * player.speed * dt))
  player.y = math.max(32, math.min(H - 16, player.y + dy * player.speed * dt))

  if luna.input.just_pressed("a") then
    score = score + 10
    play_sfx("powerup")
    if score == 10 then
      luna.ach.unlock("starter_first_pts", "FIRST POINTS", "Scored your first points")
    end
  end

  if score ~= last_score then
    last_score = score
    luna.ui.set_text(h_score, "SCORE: " .. tostring(score))
  end
end

function draw()
  luna.gfx.screen("top")
  luna.gfx.vgrad(0, 0, W, H, 0x0B1026, 0x1E1B4B)
  luna.gfx.fill_rect(0, 0, W, 22, 0x131B3A)
  luna.gfx.text("LUNACADE STARTER", 10, 7, 0x3DF5FF, 1)
  luna.gfx.text("SCORE " .. tostring(score), W - 96, 7, 0xFACC15, 1)

  luna.gfx.circle_grad(player.x, player.y, 20, 0x3DF5FF, 0x0B1026, 120)
  luna.gfx.fill_circle(player.x, player.y, 10, 0x3DF5FF)
  luna.gfx.circle(player.x, player.y, 10, 0xFFFFFF)

  if paused then
    luna.gfx.blend_rect(0, 0, W, H, 0x000000, 150)
    luna.gfx.text("PAUSED", W * 0.5 - 36, H * 0.5 - 8, 0xFFFFFF, 2)
  end
end
