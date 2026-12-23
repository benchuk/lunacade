-- LUNAR DRIFTER — 100% Lua 5.4 Arcade Space Shooter for LunaOS
-- Top screen:  240x160 (2x scaled to 480x320) 60fps retro arcade action
-- Bottom screen: Live LVGL v9 tactical HUD + interactive touch buttons

local W, H = 240, 160
local player = { x = 38, y = 80, hp = 100, max_hp = 100, fire_cd = 0, dash_t = 0, dash_cd = 0, inv_t = 0, rapid_t = 0 }
local bullets = {}
local enemies = {}
local particles = {}
local powerups = {}
local stars = {}

local score = 0
local best_score = 0
local wave = 1
local kills = 0
local nova_charge = 80
local nova_ring = 0
local paused = false
local game_over = false
local spawn_t = 0.25
local elapsed = 0

-- Sprite IDs
local spr_ship = -1
local spr_scout = -1
local spr_cruiser = -1
local spr_rock = -1

-- Bottom LVGL HUD handles
local h_score = -1
local h_wave = -1
local h_hp_bar = -1
local h_nova_bar = -1
local h_status = -1

local function spawn_particles(x, y, col, n)
  for i = 1, n do
    local a = (i / n) * math.pi * 2 + (elapsed * 3.1)
    local spd = 25 + ((i * 37) % 65)
    particles[#particles + 1] = {
      x = x, y = y,
      vx = math.cos(a) * spd,
      vy = math.sin(a) * spd,
      life = 0.25 + ((i % 4) * 0.08),
      col = col
    }
  end
end

local function trigger_nova()
  if paused or game_over then return end
  if nova_charge < 50 then
    luna.audio.sfx("click")
    return
  end
  nova_charge = 0
  nova_ring = 4
  luna.gfx.shake(5)
  luna.audio.sfx("explosion")
  luna.ach.unlock("nova_blast", "SUPERNOVA", "Unleash a Nova Bomb shockwave")
  for i = #enemies, 1, -1 do
    local e = enemies[i]
    spawn_particles(e.x, e.y, 0xEC4899, 10)
    score = score + 100
    kills = kills + 1
    table.remove(enemies, i)
  end
end

local function trigger_shield()
  if paused or game_over then return end
  if player.hp < player.max_hp then
    player.hp = math.min(player.max_hp, player.hp + 25)
    player.inv_t = 1.0
    luna.audio.sfx("powerup")
    luna.ui.toast("SHIELD BOOST", "+25 Hull Integrity Restored", 0x22C55E)
  end
end


-- 2-Voice Synthwave Space Shooter BGM (Arp Lead + Driving Bass)
local bgm_on = true
local bgm_timer = 0
local bgm_step = 1
local h_bgm_btn = -1
local BGM_STEP_SEC = 0.130
local BGM_LEAD = {
  440, 523, 659, 880, 784, 659, 523, 659,
  440, 523, 659, 880, 784, 659, 587, 523,
  349, 440, 523, 698, 659, 523, 440, 523,
  392, 494, 587, 784, 659, 587, 494, 392,
  294, 349, 440, 587, 523, 440, 349, 440,
  330, 415, 494, 659, 587, 494, 415, 494,
  440, 523, 659, 880, 988, 880, 784, 659,
  587, 659, 784, 659, 523, 494, 440, 0,
}
local BGM_BASS = {
  110, 0,   110, 110, 110, 0,   131, 0,
  110, 0,   110, 110, 98,  0,   110, 0,
  87,  0,   87,  87,  87,  0,   110, 0,
  98,  0,   98,  98,  98,  0,   123, 0,
  73,  0,   73,  73,  87,  0,   110, 0,
  82,  0,   82,  82,  104, 0,   123, 0,
  110, 0,   110, 110, 131, 0,   165, 0,
  147, 0,   131, 0,   123, 0,   110, 0,
}

local function update_bgm(dt)
  if not bgm_on or paused or game_over then return end
  bgm_timer = bgm_timer + dt
  if bgm_timer >= BGM_STEP_SEC then
    bgm_timer = bgm_timer - BGM_STEP_SEC
    local lead = BGM_LEAD[bgm_step]
    local bass = BGM_BASS[bgm_step]
    if lead and lead > 0 then
      luna.audio.beep(lead, 105, "square", 0.13)
    end
    if bass and bass > 0 then
      luna.audio.beep(bass, 115, "triangle", 0.22)
    end
    bgm_step = (bgm_step % #BGM_LEAD) + 1
  end
end

local function build_hud()
  luna.ui.clear("bottom")
  luna.ui.set_bg(0x0B1026, "bottom")

  -- Header strip
  local hdr = luna.ui.panel({ screen = "bottom", x = 8, y = 6, w = 304, h = 44, bg = 0x131B3A, border = 0x3DF5FF, border_w = 1, radius = 8 })
  h_score = luna.ui.label({ parent = hdr, text = "SCORE: 0", x = 10, y = 6, color = 0x3DF5FF, font_size = 16 })
  h_wave  = luna.ui.label({ parent = hdr, text = "WAVE 1", x = 228, y = 8, color = 0xFACC15, font_size = 14 })
  h_status = luna.ui.label({ parent = hdr, text = "TACTICAL HUD ACTIVE", x = 10, y = 26, color = 0x94A3B8, font_size = 12 })

  -- Bars panel
  local bars = luna.ui.panel({ screen = "bottom", x = 8, y = 56, w = 304, h = 76, bg = 0x131B3A, border = 0x263566, border_w = 1, radius = 8 })
  luna.ui.label({ parent = bars, text = "HULL INTEGRITY", x = 12, y = 6, color = 0x22C55E, font_size = 12 })
  h_hp_bar = luna.ui.bar({ parent = bars, x = 12, y = 23, w = 280, h = 12, min = 0, max = 100, value = 100, color = 0x22C55E, bg = 0x1E294B })

  luna.ui.label({ parent = bars, text = "NOVA BOMB CHARGE (X OR TAP)", x = 12, y = 41, color = 0xEC4899, font_size = 12 })
  h_nova_bar = luna.ui.bar({ parent = bars, x = 12, y = 57, w = 280, h = 12, min = 0, max = 100, value = 80, color = 0xEC4899, bg = 0x1E294B })

  -- Interactive Touch Action Buttons
  luna.ui.button({
    screen = "bottom", text = "NOVA BOMB", x = 8, y = 140, w = 148, h = 42,
    bg = 0xEC4899, text_color = 0xFFFFFF, radius = 8,
    on_click = trigger_nova
  })
  luna.ui.button({
    screen = "bottom", text = "SHIELD +25", x = 164, y = 140, w = 148, h = 42,
    bg = 0x22C55E, text_color = 0x0B1026, radius = 8,
    on_click = trigger_shield
  })
  luna.ui.button({
    screen = "bottom", text = "PAUSE", x = 8, y = 190, w = 96, h = 40,
    bg = 0x1E294B, text_color = 0xE2E8F0, radius = 8,
    on_click = function()
      paused = not paused
      luna.audio.sfx("click")
    end
  })
  h_bgm_btn = luna.ui.button({
    screen = "bottom", text = "BGM ON", x = 110, y = 190, w = 96, h = 40,
    bg = 0x162044, text_color = 0xFACC15, radius = 8,
    on_click = function()
      bgm_on = not bgm_on
      luna.ui.set_text(h_bgm_btn, bgm_on and "BGM ON" or "BGM OFF")
      luna.audio.sfx("click")
    end
  })
  luna.ui.button({
    screen = "bottom", text = "HOME", x = 212, y = 190, w = 100, h = 40,
    bg = 0x8B5CF6, text_color = 0xFFFFFF, radius = 8,
    on_click = function()
      luna.audio.sfx("click")
      luna.sys.exit_to_launcher()
    end
  })
end

local function spawn_enemy(kind, x, y)
  local hp = (kind == 2) and 4 or ((kind == 3) and 3 or 1)
  local spd = (kind == 1) and (48 + wave * 6) or ((kind == 2) and (26 + wave * 4) or 34)
  enemies[#enemies + 1] = {
    kind = kind,
    x = x or (W + 10),
    y = y or (18 + ((math.floor(elapsed * 97 + #enemies * 41)) % 124)),
    hp = hp,
    spd = spd,
    phase = #enemies * 1.3,
    flash = 0
  }
end

local function reset_game()
  player = { x = 36, y = 80, hp = 100, max_hp = 100, fire_cd = 0, dash_t = 0, dash_cd = 0, inv_t = 0.5, rapid_t = 0 }
  bullets = {}
  enemies = {}
  particles = {}
  powerups = {}
  score = 0
  wave = 1
  kills = 0
  nova_charge = 80
  nova_ring = 0
  paused = false
  game_over = false
  spawn_t = 0.35
  elapsed = 0

  -- Seed initial wave enemies so action starts right away
  spawn_enemy(1, 185, 42)
  spawn_enemy(1, 212, 92)
  spawn_enemy(2, 228, 66)
  spawn_enemy(3, 198, 128)
end

function init()
  luna.gfx.set_resolution(480, 320)

  local pal = {
    [1] = 0x3DF5FF, -- neon cyan trim
    [2] = 0xFFFFFF, -- specular white
    [3] = 0x8B5CF6, -- royal violet
    [4] = 0xEC4899, -- hot plasma pink
    [5] = 0xFACC15, -- gold cockpit/core
    [6] = 0xF97316, -- solar orange
    [7] = 0x475569, -- dark steel hull
    [8] = 0x94A3B8, -- light steel highlight
    [9] = 0x0284C7, -- deep thruster blue
    [10]= 0x1E293B, -- hull shadow
    [11]= 0xDC2626, -- crimson armor
  }

  -- High-Detail 16x12 Shaded Starfighter
  spr_ship = luna.gfx.sprite_new(16, 12, pal,
    "....11.........." ..
    "...1281........." ..
    "..188891........" ..
    ".178889911......" ..
    "657822211111...." ..
    "52482255222111.." ..
    "52482255222111.." ..
    "657822211111...." ..
    ".178889911......" ..
    "..188891........" ..
    "...1281........." ..
    "....11.........."
  )

  -- High-Detail 12x12 Shaded Scout Interceptor
  spr_scout = luna.gfx.sprite_new(12, 12, pal,
    "....4444...." ..
    "...433334..." ..
    "..43233334.." ..
    ".4335225334." ..
    "433525525334" ..
    "433333333334" ..
    "433333333334" ..
    ".4333333334." ..
    "..434..434.." ..
    ".434....434." ..
    ".44......44." ..
    "............"
  )

  -- High-Detail 14x12 Shaded Heavy Cruiser
  spr_cruiser = luna.gfx.sprite_new(14, 12, pal,
    "...66666666..." ..
    "..6555555556.." ..
    ".65B555555B56." ..
    "65BB422224BB56" ..
    "655B425524B556" ..
    "65555555555556" ..
    "65555555555556" ..
    "655B425524B556" ..
    "65BB422224BB56" ..
    ".65B555555B56." ..
    "..6555555556.." ..
    "...66666666..."
  )

  -- High-Detail 12x12 Shaded Asteroid
  spr_rock = luna.gfx.sprite_new(12, 12, pal,
    "...A7777A..." ..
    "..A788877A.." ..
    ".A78877A77A." ..
    "A7877AA7877A" ..
    "A777777777AA" ..
    "A77A7777777A" ..
    "A7AA7788777A" ..
    "A777778777AA" ..
    ".A777777A7A." ..
    "..A77777AA.." ..
    "...AAAAAA..." ..
    "............"
  )

  stars = {}
  math.randomseed(421337)
  for i = 1, 110 do
    local layer = (i % 3) + 1
    stars[i] = {
      x = math.random(0, 239),
      y = math.random(13, 158),
      spd = (layer == 1 and 10) or (layer == 2 and 24) or 48,
      sz = (layer == 3) and 2 or 1,
      col = (i % 6 == 0) and 0x3DF5FF or ((i % 4 == 0) and 0xC4B5FD or ((layer == 3) and 0xFFFFFF or ((layer == 2) and 0xCBD5E1 or 0x64748B)))
    }
  end

  build_hud()
  reset_game()
end

function update(dt)
  if luna.input.just_pressed("start") then
    if game_over then
      reset_game()
      luna.audio.sfx("powerup")
    else
      paused = not paused
      luna.audio.sfx("click")
    end
  end

  if paused or game_over then
    if game_over and luna.input.just_pressed("a") then
      reset_game()
      luna.audio.sfx("powerup")
    end
    return
  end

  elapsed = elapsed + dt
  update_bgm(dt)

  -- Scroll stars
  for _, s in ipairs(stars) do
    s.x = s.x - s.spd * dt
    if s.x < 0 then s.x = W end
  end

  -- Movement (Left Stick + D-Pad)
  local lx, ly = luna.input.stick("left")
  if luna.input.pressed("left")  then lx = -1 end
  if luna.input.pressed("right") then lx = 1 end
  if luna.input.pressed("up")    then ly = -1 end
  if luna.input.pressed("down")  then ly = 1 end

  -- Hyper-dash (B or R)
  if player.dash_cd > 0 then player.dash_cd = player.dash_cd - dt end
  if player.dash_t > 0 then player.dash_t = player.dash_t - dt end
  if player.inv_t > 0 then player.inv_t = player.inv_t - dt end
  if player.rapid_t > 0 then player.rapid_t = player.rapid_t - dt end

  if (luna.input.just_pressed("b") or luna.input.just_pressed("r")) and player.dash_cd <= 0 then
    player.dash_t = 0.16
    player.dash_cd = 0.9
    player.inv_t = 0.25
    luna.audio.sfx("dash")
    spawn_particles(player.x, player.y + 3, 0x3DF5FF, 8)
    luna.ach.unlock("dash_master", "HYPER DRIFTER", "Trigger a Hyper-Dash maneuver")
  end

  if luna.input.just_pressed("x") then
    trigger_nova()
  end

  local speed = (player.dash_t > 0) and 210 or 96
  player.x = math.max(6, math.min(W - 18, player.x + lx * speed * dt))
  player.y = math.max(14, math.min(H - 12, player.y + ly * speed * dt))

  -- Twin-stick aiming or A button auto-fire
  local rx, ry = luna.input.stick("right")
  local aim_mag = math.sqrt(rx * rx + ry * ry)
  local firing = luna.input.pressed("a") or (aim_mag > 0.25)

  if player.fire_cd > 0 then player.fire_cd = player.fire_cd - dt end
  if firing and player.fire_cd <= 0 then
    local dx, dy = 1.0, 0.0
    if aim_mag > 0.25 then dx, dy = rx / aim_mag, ry / aim_mag end
    bullets[#bullets + 1] = { x = player.x + 9, y = player.y + 3, vx = dx * 210, vy = dy * 210, col = 0x3DF5FF }
    if player.rapid_t > 0 then
      bullets[#bullets + 1] = { x = player.x + 9, y = player.y + 1, vx = dx * 200, vy = (dy - 0.15) * 200, col = 0xFACC15 }
      bullets[#bullets + 1] = { x = player.x + 9, y = player.y + 5, vx = dx * 200, vy = (dy + 0.15) * 200, col = 0xFACC15 }
    end
    player.fire_cd = (player.rapid_t > 0) and 0.11 or 0.16
    luna.audio.sfx("laser")
  end

  -- Update bullets
  for i = #bullets, 1, -1 do
    local b = bullets[i]
    b.x = b.x + b.vx * dt
    b.y = b.y + b.vy * dt
    if b.x < -4 or b.x > W + 4 or b.y < -4 or b.y > H + 4 then
      table.remove(bullets, i)
    end
  end

  -- Spawn enemies
  spawn_t = spawn_t - dt
  if spawn_t <= 0 and #enemies < 9 then
    local r = (math.floor(elapsed * 13) + kills) % 10
    local kind = (r == 0) and 2 or ((r <= 3) and 3 or 1)
    spawn_enemy(kind)
    spawn_t = math.max(0.42, 1.05 - wave * 0.08)
  end

  -- Update enemies & collisions
  for i = #enemies, 1, -1 do
    local e = enemies[i]
    e.x = e.x - e.spd * dt
    if e.kind == 1 then
      e.y = e.y + math.sin(elapsed * 3.5 + e.phase) * 32 * dt
    end
    if e.flash > 0 then e.flash = e.flash - dt end

    -- Check bullet hits
    local dead = false
    for j = #bullets, 1, -1 do
      local b = bullets[j]
      if math.abs(b.x - (e.x + 4)) < 7 and math.abs(b.y - (e.y + 3)) < 6 then
        table.remove(bullets, j)
        e.hp = e.hp - 1
        e.flash = 0.08
        spawn_particles(b.x, b.y, 0xFACC15, 4)
        if e.hp <= 0 then
          dead = true
          score = score + ((e.kind == 2) and 250 or 100)
          if score > best_score then best_score = score end
          kills = kills + 1
          nova_charge = math.min(100, nova_charge + 12)
          luna.gfx.shake(3)
          luna.audio.sfx("explosion")
          spawn_particles(e.x + 4, e.y + 4, (e.kind == 2) and 0xF97316 or 0xEC4899, 10)
          if kills == 1 then
            luna.ach.unlock("first_blood", "FIRST CONTACT", "Destroy your first enemy in Lunar Drifter")
          end
          if kills % 5 == 0 then
            powerups[#powerups + 1] = { x = e.x, y = e.y, kind = (kills % 10 == 0) and "shield" or "rapid" }
          end
          local new_wave = 1 + math.floor(kills / 6)
          if new_wave > wave then
            wave = new_wave
            luna.ach.progress("wave_3", wave, 3)
            luna.ui.toast("WAVE " .. wave, "Hostile density increasing!", 0x8B5CF6)
          end
          break
        else
          luna.audio.sfx("hit")
        end
      end
    end

    if dead then
      table.remove(enemies, i)
    elseif e.x < -12 then
      table.remove(enemies, i)
    elseif player.inv_t <= 0 and math.abs((player.x + 5) - (e.x + 4)) < 8 and math.abs((player.y + 3) - (e.y + 3)) < 6 then
      player.hp = math.max(0, player.hp - 20)
      player.inv_t = 0.8
      luna.gfx.shake(5)
      luna.audio.sfx("hit")
      spawn_particles(player.x + 5, player.y + 3, 0xFF4D6D, 10)
      table.remove(enemies, i)
      if player.hp <= 0 then
        game_over = true
        luna.audio.sfx("explosion")
      end
    end
  end

  -- Update powerups
  for i = #powerups, 1, -1 do
    local p = powerups[i]
    p.x = p.x - 28 * dt
    if math.abs(p.x - player.x) < 10 and math.abs(p.y - player.y) < 10 then
      if p.kind == "shield" then
        player.hp = math.min(player.max_hp, player.hp + 25)
      else
        player.rapid_t = 6.0
      end
      luna.audio.sfx("powerup")
      table.remove(powerups, i)
    elseif p.x < -8 then
      table.remove(powerups, i)
    end
  end

  -- Update particles & nova ring
  for i = #particles, 1, -1 do
    local p = particles[i]
    p.x = p.x + p.vx * dt
    p.y = p.y + p.vy * dt
    p.life = p.life - dt
    if p.life <= 0 then table.remove(particles, i) end
  end
  if nova_ring > 0 then
    nova_ring = nova_ring + 260 * dt
    if nova_ring > 260 then nova_ring = 0 end
  end

  -- Sync LVGL Bottom HUD
  luna.ui.set_text(h_score, string.format("SCORE: %05d  BEST: %05d", score, best_score))
  luna.ui.set_text(h_wave, "WAVE " .. wave)
  luna.ui.set_value(h_hp_bar, player.hp)
  luna.ui.set_value(h_nova_bar, math.floor(nova_charge))
  if player.rapid_t > 0 then
    luna.ui.set_text(h_status, "TRIPLE PLASMA OVERDRIVE!")
  elseif nova_charge >= 50 then
    luna.ui.set_text(h_status, "NOVA BOMB READY [PRESS X]")
  else
    luna.ui.set_text(h_status, string.format("KILLS: %d  |  FPS: %d", kills, math.floor(luna.sys.fps() + 0.5)))
  end
end


function draw()
  luna.gfx.screen("top")

  -- Deep Space Nebula Gradient (Native 480x320)
  luna.gfx.vgrad(0, 0, 480, 320, 0x030614, 0x0F1738)

  -- Soft Cosmic Nebula Clouds
  luna.gfx.circle_grad(115, 92,  95, 0x7C3AED, 0x030614, 42)
  luna.gfx.circle_grad(355, 228, 110, 0x0284C7, 0x030614, 46)
  luna.gfx.circle_grad(275, 76,  68, 0xEC4899, 0x030614, 30)

  -- Detailed Shaded Crescent Planet with Atmosphere Glow
  luna.gfx.circle_grad(392, 74, 46, 0x38BDF8, 0x060B20, 85)
  luna.gfx.circle_grad(392, 74, 32, 0x60A5FA, 0x1E294B, 255)
  luna.gfx.fill_circle(404, 66, 26, 0x070C20)

  -- 3-Layer Crisp Starfield across all 480x320
  for _, s in ipairs(stars) do
    local sx = math.floor(s.x * 2) % 480
    local sy = math.floor(s.y * 2) % 320
    if s.sz == 2 then
      luna.gfx.fill_rect(sx, sy, 2, 2, s.col)
    else
      luna.gfx.pixel(sx, sy, s.col)
    end
  end

  -- Nova Shockwave Ring (luminous dual-ring bloom)
  if nova_ring > 0 then
    local cx = math.floor((player.x + 5) * 2)
    local cy = math.floor((player.y + 3) * 2)
    local nr = math.floor(nova_ring * 2)
    luna.gfx.circle(cx, cy, nr, 0xEC4899)
    luna.gfx.circle(cx, cy, math.max(1, nr - 2), 0xF5D0FE)
    luna.gfx.circle(cx, cy, math.max(1, nr - 6), 0x3DF5FF)
  end

  -- Glowing Powerups
  for _, p in ipairs(powerups) do
    local px, py = math.floor(p.x * 2), math.floor(p.y * 2)
    local col = (p.kind == "shield") and 0x22C55E or 0xFACC15
    luna.gfx.circle_grad(px, py, 16, col, 0x050814, 130)
    luna.gfx.circle_grad(px, py, 8,  0xFFFFFF, col, 255)
    luna.gfx.circle(px, py, 12, 0xFFFFFF)
  end

  -- Enemies (High-Detail 2x HD Sprites with Hit Flash)
  for _, e in ipairs(enemies) do
    local ex, ey = math.floor(e.x * 2) - 4, math.floor(e.y * 2) - 4
    local sp = (e.kind == 2) and spr_cruiser or ((e.kind == 3) and spr_rock or spr_scout)
    if e.kind == 2 then
      luna.gfx.circle_grad(ex + 28, ey + 12, 12, 0xF97316, 0x050814, 120)
    end
    luna.gfx.scale_sprite(sp, ex, ey, 2.0, 2.0, false, false, 0xFFFFFF, (e.flash > 0) and 210 or 0)
  end

  -- Luminous Laser Bolts
  for _, b in ipairs(bullets) do
    local bx, by = math.floor(b.x * 2), math.floor(b.y * 2)
    luna.gfx.blend_rect(bx - 2, by - 2, 16, 8, b.col, 95)
    luna.gfx.rrect(bx, by, 12, 4, 2, b.col)
    luna.gfx.fill_rect(bx + 2, by + 1, 8, 2, 0xFFFFFF)
  end

  -- Player Starfighter + Glowing Engine Thruster + Dash Ghost
  local px, py = math.floor(player.x * 2) - 4, math.floor(player.y * 2) - 4
  if player.dash_t > 0 then
    luna.gfx.scale_sprite(spr_ship, px - 18, py, 2.0, 2.0, false, false, 0x3DF5FF, 160)
  end
  if player.inv_t <= 0 or (math.floor(elapsed * 20) % 2 == 0) then
    local flick = 10 + (math.floor(elapsed * 30) % 5)
    luna.gfx.circle_grad(px - 2, py + 12, flick + 5, 0x3DF5FF, 0x050814, 140)
    luna.gfx.circle_grad(px,     py + 12, flick - 2, 0xFFFFFF, 0xF97316, 230)
    luna.gfx.scale_sprite(spr_ship, px, py, 2.0, 2.0, false, false, 0xFFFFFF, 0)
  end

  -- Particles (bright glowing sparks)
  for _, p in ipairs(particles) do
    local ptx, pty = math.floor(p.x * 2), math.floor(p.y * 2)
    luna.gfx.fill_rect(ptx, pty, 4, 4, p.col)
  end

  -- Sleek Translucent 480x320 Glass Top HUD
  luna.gfx.blend_rect(0, 0, 480, 24, 0x050814, 210)
  luna.gfx.fill_rect(0, 23, 480, 2, 0x3DF5FF)
  luna.gfx.text(string.format("SCORE %06d", score), 12, 8, 0x3DF5FF, 1)
  luna.gfx.text(string.format("WAVE %d", wave), 178, 8, 0xFACC15, 1)
  luna.gfx.text("SHIELD", 268, 8, 0x22C55E, 1)
  luna.gfx.rrect(316, 6, 136, 12, 3, 0x1E293B)
  local hpw = math.floor((player.hp / player.max_hp) * 132)
  if hpw > 0 then
    luna.gfx.rrect(318, 8, hpw, 8, 2, (player.hp > 30) and 0x22C55E or 0xFF4D6D)
  end

  if paused then
    luna.gfx.blend_rect(128, 118, 224, 80, 0x050814, 225)
    luna.gfx.rect(128, 118, 224, 80, 0x3DF5FF)
    luna.gfx.text("PAUSED", 204, 146, 0x3DF5FF, 2)
  elseif game_over then
    luna.gfx.blend_rect(96, 102, 288, 112, 0x1A0B14, 232)
    luna.gfx.rect(96, 102, 288, 112, 0xFF4D6D)
    luna.gfx.text("GAME OVER", 186, 122, 0xFF4D6D, 2)
    luna.gfx.text("PRESS A OR START TO RETRY", 162, 168, 0xE2E8F0, 1)
  end
end
