-- LUNA OBBY — 100% Lua 5.4 Parkour Obby Game for LunaOS
-- Top screen (240x160 2x -> 480x320): Vibrant 60fps sky-tower obstacle course
-- Bottom screen (320x240): Live LVGL v9 HUD with stage progress bar, timer, deaths & touch controls

-- ==================== CONSTANTS & PHYSICS ====================
local GRAVITY       = 560.0
local MAX_FALL      = 260.0
local MAX_SPEED     = 115.0
local GROUND_ACCEL  = 850.0
local AIR_ACCEL     = 620.0
local GROUND_FRIC   = 900.0
local AIR_FRIC      = 180.0
local JUMP_VEL      = -205.0
local JUMP2_VEL     = -190.0
local BOUNCE_VEL    = -310.0
local WALL_SLIDE_V  = 42.0
local WALL_JUMP_VX  = 135.0
local WALL_JUMP_VY  = -210.0
local DASH_SPEED    = 240.0
local DASH_DUR      = 0.13
local COYOTE_MAX    = 0.10
local JBUF_MAX      = 0.10
local VOID_Y        = 198.0
local COURSE_END_X  = 2640.0

local STAGE_NAMES = {
  "RAINBOW STONES",
  "SKY GLIDERS",
  "LAVA FLOOR HOP",
  "SPRING BOUNCE",
  "CRUMBLE BRIDGE",
  "WALL-JUMP TOWER",
  "LASER GAUNTLET",
  "VICTORY SUMMIT",
}

local RAINBOW = {
  0x06B6D4, -- cyan
  0xEC4899, -- magenta
  0xFACC15, -- yellow
  0x22C55E, -- lime
  0xF97316, -- orange
  0x8B5CF6, -- violet
}

-- ==================== GAME STATE ====================
local t = 0
local run_time = 0
local deaths = 0
local gems_collected = 0
local total_gems = 0
local paused = false
local victory = false
local bgm_on = true
local current_stage = 1
local respawn_timer = 0
local banner_text = ""
local banner_sub = ""
local banner_timer = 0
local banner_col = 0x22C55E

local cam_x = 0
local cam_y = 0

-- Player state
local p = {
  x = 24, y = 96, w = 10, h = 14,
  vx = 0, vy = 0,
  dir = 1,
  grounded = false,
  coyote = 0,
  jbuf = 0,
  dbl_avail = true,
  dash_avail = true,
  dash_t = 0,
  dash_dir = 1,
  wall_dir = 0, -- -1 = touching left wall, 1 = touching right wall
  wall_coyote = 0,
  wall_coyote_dir = 0,
  spin_t = 0,
  anim_t = 0,
  riding_plat = nil, -- moving platform the player is currently standing on
  spawn_x = 24,
  spawn_y = 96,
}

-- World entities
local platforms = {}
local springs = {}
local lavas = {}
local lasers = {}
local checkpoints = {}
local gems = {}
local particles = {}
local ghosts = {}
local clouds = {}
local bg_towers = {}

-- Sprites
local spr = {}

-- Bottom LVGL HUD handles
local ui = {
  stage_lbl = -1,
  stage_name_lbl = -1,
  prog_bar = -1,
  prog_pct_lbl = -1,
  time_lbl = -1,
  deaths_lbl = -1,
  gems_lbl = -1,
  bgm_btn = -1,
  pause_btn = -1,
}
local hud_accum = 0

-- ==================== 2-VOICE CHIPTUNE BGM ====================
-- Energetic parkour synth melody (square) + bouncy octave bass (triangle)
local BGM_STEP = 0.145
local bgm_accum = 0
local bgm_idx = 1

local BGM_MEL = {
  523, 659, 784, 0,   880, 784, 659, 523,
  587, 740, 880, 0,   988, 880, 740, 587,
  659, 784, 1046, 0,  988, 880, 784, 659,
  784, 0,   659, 587, 523, 0,   659, 0,
}
local BGM_BASS = {
  131, 262, 131, 262, 165, 330, 165, 330,
  147, 294, 147, 294, 196, 392, 196, 392,
  131, 262, 165, 330, 175, 349, 196, 392,
  196, 392, 147, 294, 131, 262, 196, 131,
}

local function update_bgm(dt)
  if not bgm_on or paused or victory then return end
  bgm_accum = bgm_accum + dt
  if bgm_accum >= BGM_STEP then
    bgm_accum = bgm_accum - BGM_STEP
    local m = BGM_MEL[bgm_idx]
    local b = BGM_BASS[bgm_idx]
    if m and m > 0 then
      luna.audio.beep(m, 110, "square", 0.13)
    end
    if b and b > 0 then
      luna.audio.beep(b, 120, "triangle", 0.21)
    end
    bgm_idx = (bgm_idx % #BGM_MEL) + 1
  end
end

-- ==================== PIXEL-ART SPRITES ====================
local function make_sprites()
  -- Blocky Obby Runner (12x14) — neon cyan hoodie, bright visor, magenta sneakers
  local pal = {
    [1] = 0x3DF5FF, -- cyan hoodie
    [2] = 0x0EA5E9, -- darker cyan
    [3] = 0x1E293B, -- dark visor/pants
    [4] = 0xFEF08A, -- bright visor gleam
    [5] = 0xFFE4C4, -- face
    [6] = 0xEC4899, -- magenta shoes/trim
    [7] = 0xFFFFFF, -- white highlight
  }

  spr.idle = luna.gfx.sprite_new(12, 14, pal,
    "...111111..." ..
    "..17711111.." ..
    "..13333331.." ..
    "..13445531.." ..
    "..15555551.." ..
    "...666666..." ..
    "..11111111.." ..
    ".1211771121." ..
    ".1211111121." ..
    "..23333332.." ..
    "...33..33..." ..
    "...33..33..." ..
    "..666..666.." ..
    "............"
  )

  spr.run1 = luna.gfx.sprite_new(12, 14, pal,
    "...111111..." ..
    "..17711111.." ..
    "..13333331.." ..
    "..13445531.." ..
    "..15555551.." ..
    "...666666..." ..
    ".111111111.." ..
    "12.11771121." ..
    "...111111.2." ..
    "...333333..." ..
    "..33....33.." ..
    ".666....33.." ..
    "........666." ..
    "............"
  )

  spr.run2 = luna.gfx.sprite_new(12, 14, pal,
    "...111111..." ..
    "..17711111.." ..
    "..13333331.." ..
    "..13445531.." ..
    "..15555551.." ..
    "...666666..." ..
    "..111111111." ..
    ".12117711.21" ..
    ".2.111111..." ..
    "...333333..." ..
    "....3333...." ..
    "...33..33..." ..
    "..666..666.." ..
    "............"
  )

  spr.jump = luna.gfx.sprite_new(12, 14, pal,
    "...111111.1." ..
    "..177111112." ..
    "..13333331.." ..
    "..13445531.." ..
    "..15555551.." ..
    ".1.666666..." ..
    ".211111111.." ..
    "..11177112.." ..
    "...111111..." ..
    "..333..333.." ..
    ".666....33.." ..
    "........666." ..
    "............" ..
    "............"
  )

  spr.spin = luna.gfx.sprite_new(12, 14, pal,
    "............" ..
    "....1771...." ..
    "..11711111.." ..
    ".1713333161." ..
    ".1134455311." ..
    ".1611111171." ..
    ".1116666111." ..
    "..11333311.." ..
    "...661166..." ..
    "....1771...." ..
    "............" ..
    "............" ..
    "............" ..
    "............"
  )

  spr.wall = luna.gfx.sprite_new(12, 14, pal,
    "...111111..." ..
    "..17711111.." ..
    "..13333331.." ..
    "..13445531.." ..
    "..15555551.." ..
    "...666666.1." ..
    "..111111112." ..
    "..11177112.." ..
    "..1111111..." ..
    "...33333...." ..
    "..33..333..." ..
    ".666...666.." ..
    "............" ..
    "............"
  )

  -- Floating Diamond Gem (8x10)
  spr.gem = luna.gfx.sprite_new(8, 10, {
    [1] = 0x3DF5FF, [2] = 0xFFFFFF, [3] = 0x0284C7
  },
    "...11..." ..
    "..1221.." ..
    ".122113." ..
    "12111113" ..
    "11111133" ..
    ".111133." ..
    "..1133.." ..
    "...33..." ..
    "........" ..
    "........"
  )
end

-- ==================== PARTICLES & FX ====================
local function spawn_burst(x, y, col, count, spd)
  for i = 1, count do
    local ang = (i / count) * 6.28318 + (t * 3.7)
    local s = spd * (0.45 + ((i * 37) % 10) / 14.0)
    particles[#particles + 1] = {
      x = x, y = y,
      vx = math.cos(ang) * s,
      vy = math.sin(ang) * s - 25,
      col = col,
      life = 0.25 + ((i * 19) % 10) * 0.03,
      max_life = 0.55,
      sz = (i % 3 == 0) and 3 or 2,
    }
  end
end

local function show_banner(title, sub, col)
  banner_text = title
  banner_sub = sub or ""
  banner_col = col or 0x22C55E
  banner_timer = 2.0
end

-- ==================== COURSE BUILDER (8 CHECKPOINTED STAGES) ====================
local function add_plat(x, y, w, h, col, kind, extra)
  local pl = {
    x = x, y = y, bx = x, by = y,
    w = w, h = h,
    col = col,
    kind = kind or "solid", -- "solid", "move", "crumble", "wall"
    mx = (extra and extra.mx) or 0,
    my = (extra and extra.my) or 0,
    spd = (extra and extra.spd) or 1.6,
    phase = (extra and extra.phase) or 0,
    dx = 0, dy = 0,
    -- crumble state
    state = "idle", -- "idle", "shaking", "gone"
    timer = 0,
  }
  platforms[#platforms + 1] = pl
  return pl
end

local function add_spring(x, y)
  springs[#springs + 1] = { x = x, y = y, w = 20, h = 6, anim = 0 }
end

local function add_lava(x, y, w, h)
  lavas[#lavas + 1] = { x = x, y = y, w = w, h = h }
end

local function add_laser(x, y, w, h, kind, extra)
  lasers[#lasers + 1] = {
    x = x, y = y, bx = x, by = y,
    w = w, h = h,
    kind = kind, -- "pulse" or "sweep"
    period = (extra and extra.period) or 2.4,
    phase = (extra and extra.phase) or 0,
    mx = (extra and extra.mx) or 0,
    spd = (extra and extra.spd) or 2.0,
    active = true,
    warn = false,
  }
end

local function add_cp(stage, x, y)
  checkpoints[#checkpoints + 1] = {
    stage = stage,
    x = x, y = y,
    reached = (stage == 1),
    anim = 0,
  }
end

local function add_gem(x, y)
  gems[#gems + 1] = { x = x, y = y, taken = false, phase = x * 0.05 }
end

local function build_course()
  platforms = {}
  springs = {}
  lavas = {}
  lasers = {}
  checkpoints = {}
  gems = {}
  particles = {}
  ghosts = {}

  -- Parallax clouds & distant floating geometric obby towers
  clouds = {}
  for i = 1, 10 do
    clouds[i] = { x = (i - 1) * 48, y = 14 + (i % 3) * 18, r = 7 + (i % 3) * 3, spd = 5 + (i % 3) * 3 }
  end
  bg_towers = {}
  for i = 1, 14 do
    bg_towers[i] = {
      x = (i - 1) * 42 + 8,
      y = 58 + (i % 4) * 16,
      w = 14 + (i % 3) * 6,
      h = 100,
      col = RAINBOW[((i - 1) % #RAINBOW) + 1],
    }
  end

  -- ===== STAGE 1: RAINBOW STEPPING STONES (x = 0..396) =====
  add_plat(0, 118, 72, 16, 0x06B6D4, "solid")
  add_cp(1, 28, 118)

  add_plat(98,  112, 34, 14, 0xEC4899, "solid")
  add_gem(111, 94)

  add_plat(158, 102, 34, 14, 0xFACC15, "solid")
  add_gem(171, 84)

  add_plat(218, 92,  34, 14, 0x22C55E, "solid")
  add_gem(231, 74)

  add_plat(278, 106, 36, 14, 0xF97316, "solid")
  add_gem(292, 88)

  -- Checkpoint 2 Pad
  add_plat(340, 106, 56, 16, 0x8B5CF6, "solid")
  add_cp(2, 366, 106)

  -- ===== STAGE 2: MOVING SKY PLATFORMS (x = 396..774) =====
  add_plat(422, 106, 38, 11, 0x3DF5FF, "move", { mx = 26, spd = 1.6, phase = 0 })
  add_gem(452, 84)

  add_plat(508, 96, 34, 14, 0xEC4899, "solid")
  add_gem(521, 78)

  add_plat(566, 98, 36, 11, 0x22C55E, "move", { my = -26, spd = 1.8, phase = 0.7 })
  add_gem(580, 62)

  add_plat(626, 78, 38, 11, 0xFACC15, "move", { mx = 28, spd = 1.9, phase = 1.4 })
  add_gem(656, 58)

  -- Checkpoint 3 Pad
  add_plat(718, 86, 56, 16, 0x06B6D4, "solid")
  add_cp(3, 744, 86)

  -- ===== STAGE 3: LAVA FLOOR HOP (x = 774..1184) =====
  add_lava(790, 118, 326, 16)
  add_plat(802,  106, 28, 12, 0xFACC15, "solid")
  add_gem(812, 88)
  add_plat(856,  98,  28, 12, 0x3DF5FF, "solid")
  add_gem(866, 80)
  add_plat(908,  106, 28, 12, 0x22C55E, "solid")
  add_gem(918, 88)
  add_plat(962,  96,  28, 12, 0xEC4899, "solid")
  add_gem(972, 78)
  add_plat(1018, 106, 28, 12, 0x8B5CF6, "solid")
  add_gem(1028, 88)
  add_plat(1072, 96,  30, 12, 0x3DF5FF, "solid")
  add_gem(1083, 78)

  -- Checkpoint 4 Pad
  add_plat(1128, 106, 56, 16, 0x22C55E, "solid")
  add_cp(4, 1154, 106)

  -- ===== STAGE 4: SPRING BOUNCE PADS (x = 1184..1592) =====
  add_plat(1208, 114, 34, 14, 0xF97316, "solid")
  add_spring(1215, 108)
  add_gem(1248, 66)

  add_plat(1276, 58, 44, 14, 0x3DF5FF, "solid")
  add_gem(1294, 40)

  add_plat(1348, 66, 34, 14, 0xEC4899, "solid")
  add_gem(1361, 48)

  add_plat(1406, 118, 36, 14, 0x8B5CF6, "solid")
  add_spring(1414, 112)
  add_gem(1446, 68)

  add_plat(1470, 66, 40, 14, 0xFACC15, "solid")
  add_gem(1486, 48)

  -- Checkpoint 5 Pad
  add_plat(1536, 78, 56, 16, 0xEC4899, "solid")
  add_cp(5, 1562, 78)

  -- ===== STAGE 5: CRUMBLING / DISAPPEARING BLOCKS (x = 1592..2012) =====
  add_plat(1618, 78, 30, 12, 0xF97316, "crumble")
  add_gem(1629, 60)
  add_plat(1674, 74, 30, 12, 0xF97316, "crumble")
  add_gem(1685, 56)
  add_plat(1730, 78, 30, 12, 0xF97316, "crumble")
  add_gem(1741, 60)

  add_plat(1786, 86, 34, 14, 0x22C55E, "solid") -- safe breather
  add_gem(1799, 68)

  add_plat(1844, 80, 30, 12, 0xF97316, "crumble")
  add_gem(1855, 62)
  add_plat(1900, 74, 30, 12, 0xF97316, "crumble")
  add_gem(1911, 56)

  -- Checkpoint 6 Pad
  add_plat(1956, 110, 58, 16, 0xFACC15, "solid")
  add_cp(6, 1982, 110)

  -- ===== STAGE 6: WALL-JUMP TOWER (x = 2014..2240) =====
  -- Chimney floor so player can never fall out while learning wall-jumps
  add_plat(2014, 118, 96, 16, 0x8B5CF6, "solid")
  -- Left neon wall (entry gap y=90..118 below it!)
  add_plat(2042, 18, 12, 72, 0x3DF5FF, "wall")
  -- Right neon wall (inner chimney width = 2098 - 2054 = 44px)
  add_plat(2098, 22, 12, 96, 0xEC4899, "wall")
  -- Helpful kickoff spring at bottom of chimney
  add_spring(2066, 112)
  add_gem(2072, 82)
  add_gem(2072, 52)
  add_gem(2072, 24)

  -- Top exit platform beside right wall
  add_plat(2110, 26, 48, 14, 0x22C55E, "solid")
  add_gem(2130, 8)

  -- Checkpoint 7 Pad
  add_plat(2184, 56, 56, 16, 0x3DF5FF, "solid")
  add_cp(7, 2210, 56)

  -- ===== STAGE 7: SWEEPING LASER BEAMS (x = 2240..2580) =====
  add_plat(2264, 56, 58, 14, 0x8B5CF6, "solid")
  -- Vertical pulsing laser gate
  add_laser(2291, 18, 4, 38, "pulse", { period = 2.4, phase = 0.0 })
  add_gem(2274, 38)

  add_plat(2348, 62, 38, 11, 0x3DF5FF, "move", { mx = 26, spd = 1.8, phase = 0.5 })
  add_gem(2376, 42)

  add_plat(2434, 58, 68, 14, 0xEC4899, "solid")
  -- Low sweeping laser bar to hop over
  add_laser(2442, 48, 6, 10, "sweep", { mx = 50, spd = 2.2, phase = 0.0 })
  add_gem(2464, 32)

  -- Final launch pad with spring to Victory Summit
  add_plat(2524, 68, 34, 14, 0xFACC15, "solid")
  add_spring(2531, 62)

  -- ===== STAGE 8: VICTORY SUMMIT (x = 2580..2720) =====
  add_plat(2580, 34, 130, 18, 0xFACC15, "solid")
  add_cp(8, 2612, 34)
  add_gem(2650, 16)
  add_gem(2666, 16)

  total_gems = #gems
end

-- ==================== PLAYER RESET & RESPAWN ====================
local function respawn_at_checkpoint(count_death)
  if count_death then
    deaths = deaths + 1
    luna.audio.beep(180, 120, "saw", 0.35)
    luna.audio.beep(120, 140, "noise", 0.25)
    luna.gfx.shake(4.0)
    spawn_burst(p.x + p.w * 0.5, p.y + p.h * 0.5, 0xFF4D6D, 12, 95)
    respawn_timer = 0.25
  else
    respawn_timer = 0
  end

  p.x = p.spawn_x
  p.y = p.spawn_y
  p.vx = 0
  p.vy = 0
  p.grounded = false
  p.coyote = 0
  p.jbuf = 0
  p.dbl_avail = true
  p.dash_avail = true
  p.dash_t = 0
  p.wall_dir = 0
  p.wall_coyote = 0
  p.spin_t = 0
  p.riding_plat = nil

  -- Restore any crumbled blocks so player never spawns into missing bridge
  for _, pl in ipairs(platforms) do
    if pl.kind == "crumble" then
      pl.state = "idle"
      pl.timer = 0
    end
  end
end

local function reset_game()
  run_time = 0
  deaths = 0
  gems_collected = 0
  paused = false
  victory = false
  current_stage = 1
  respawn_timer = 0
  banner_timer = 0
  bgm_idx = 1
  bgm_accum = 0

  build_course()

  p.spawn_x = 24
  p.spawn_y = 98
  respawn_at_checkpoint(false)
  cam_x = 0
  cam_y = 0
  show_banner("LUNA OBBY", "STAGE 1: RAINBOW STONES", 0x3DF5FF)
end

-- ==================== BOTTOM SCREEN LVGL HUD ====================
local function format_time(sec)
  local mins = math.floor(sec / 60)
  local rem = sec - mins * 60
  return string.format("%02d:%04.1f", mins, rem)
end

local function update_hud()
  if ui.stage_lbl < 0 then return end
  local pct = math.max(0, math.min(100, math.floor((p.x / COURSE_END_X) * 100 + 0.5)))
  if victory then pct = 100 end

  luna.ui.set_text(ui.stage_lbl, string.format("STAGE %d / 8", current_stage))
  luna.ui.set_text(ui.stage_name_lbl, STAGE_NAMES[current_stage] or "OBBY")
  luna.ui.set_value(ui.prog_bar, pct)
  luna.ui.set_text(ui.prog_pct_lbl, string.format("%d%%", pct))
  luna.ui.set_text(ui.time_lbl, "TIME  " .. format_time(run_time))
  luna.ui.set_text(ui.deaths_lbl, string.format("DEATHS  %d", deaths))
  luna.ui.set_text(ui.gems_lbl, string.format("GEMS  %d/%d", gems_collected, total_gems))
end

local function build_hud()
  luna.ui.clear("bottom")
  luna.ui.set_bg(0x0B1026, "bottom")

  -- Header Bar
  local hdr = luna.ui.panel({
    screen = "bottom", x = 8, y = 8, w = 304, h = 34,
    bg = 0x131B3A, border = 0x3DF5FF, border_w = 2, radius = 8
  })
  luna.ui.label({ parent = hdr, text = "LUNA OBBY", x = 10, y = 7, color = 0x3DF5FF, font_size = 16 })
  ui.stage_lbl = luna.ui.label({ parent = hdr, text = "STAGE 1 / 8", x = 200, y = 9, color = 0xFACC15, font_size = 14 })

  -- Course Progress Panel
  local prog = luna.ui.panel({
    screen = "bottom", x = 8, y = 48, w = 304, h = 44,
    bg = 0x111833, border = 0x8B5CF6, border_w = 1, radius = 8
  })
  ui.stage_name_lbl = luna.ui.label({ parent = prog, text = "RAINBOW STONES", x = 10, y = 5, color = 0xE2E8F0, font_size = 12 })
  ui.prog_pct_lbl = luna.ui.label({ parent = prog, text = "0%", x = 262, y = 5, color = 0x22C55E, font_size = 12 })
  ui.prog_bar = luna.ui.bar({
    parent = prog, x = 10, y = 24, w = 282, h = 12,
    min = 0, max = 100, value = 0,
    color = 0x22C55E, bg = 0x1E293B
  })

  -- Stats Card (Timer, Deaths, Gems, Controls)
  local stats = luna.ui.panel({
    screen = "bottom", x = 8, y = 98, w = 304, h = 76,
    bg = 0x111833, border = 0x26335E, border_w = 1, radius = 8
  })
  ui.time_lbl   = luna.ui.label({ parent = stats, text = "TIME  00:00.0", x = 12, y = 8,  color = 0x3DF5FF, font_size = 14 })
  ui.deaths_lbl = luna.ui.label({ parent = stats, text = "DEATHS  0",    x = 170, y = 8, color = 0xFF4D6D, font_size = 14 })
  ui.gems_lbl   = luna.ui.label({ parent = stats, text = "GEMS  0/28",   x = 12, y = 30, color = 0xFACC15, font_size = 14 })
  luna.ui.label({ parent = stats, text = "A:JUMP x2 | B:DASH | WALL:SLIDE", x = 12, y = 54, color = 0x94A3B8, font_size = 12 })

  -- 4 Tactile Touch Buttons (y=182, h=48)
  luna.ui.button({
    screen = "bottom", text = "CHECKPT", x = 8, y = 182, w = 80, h = 48,
    bg = 0x8B5CF6, text_color = 0xFFFFFF, radius = 8,
    on_click = function()
      if victory then
        reset_game()
        update_hud()
      else
        luna.audio.sfx("click")
        respawn_at_checkpoint(false)
        show_banner("CHECKPOINT", "RESPAWNED AT STAGE " .. current_stage, 0x8B5CF6)
      end
    end
  })

  ui.pause_btn = luna.ui.button({
    screen = "bottom", text = "PAUSE", x = 94, y = 182, w = 68, h = 48,
    bg = 0x162044, text_color = 0xFACC15, radius = 8,
    on_click = function()
      luna.audio.sfx("click")
      paused = not paused
      luna.ui.set_text(ui.pause_btn, paused and "RESUME" or "PAUSE")
    end
  })

  ui.bgm_btn = luna.ui.button({
    screen = "bottom", text = bgm_on and "BGM ON" or "BGM OFF", x = 168, y = 182, w = 72, h = 48,
    bg = bgm_on and 0x22C55E or 0x334155, text_color = 0x0B1026, radius = 8,
    on_click = function()
      luna.audio.sfx("click")
      bgm_on = not bgm_on
      luna.ui.set_text(ui.bgm_btn, bgm_on and "BGM ON" or "BGM OFF")
    end
  })

  luna.ui.button({
    screen = "bottom", text = "HOME", x = 246, y = 182, w = 66, h = 48,
    bg = 0xFF4D6D, text_color = 0xFFFFFF, radius = 8,
    on_click = function()
      luna.audio.sfx("click")
      luna.sys.exit_to_launcher()
    end
  })
end

-- ==================== AABB HELPER ====================
local function aabb(ax, ay, aw, ah, bx, by, bw, bh)
  return ax < bx + bw and ax + aw > bx and ay < by + bh and ay + ah > by
end

-- ==================== LIFECYCLE: INIT ====================
function init()
  luna.gfx.set_resolution(480, 320)
  make_sprites()
  reset_game()
  build_hud()
  update_hud()
end

-- ==================== LIFECYCLE: UPDATE ====================
function update(dt)
  if dt > 0.05 then dt = 0.05 end
  t = t + dt

  if luna.input.just_pressed("home") then
    luna.audio.sfx("click")
    luna.sys.exit_to_launcher()
    return
  end

  if luna.input.just_pressed("start") then
    luna.audio.sfx("click")
    if victory then
      reset_game()
      update_hud()
      return
    else
      paused = not paused
      if ui.pause_btn >= 0 then
        luna.ui.set_text(ui.pause_btn, paused and "RESUME" or "PAUSE")
      end
    end
  end

  -- Clouds drift gently
  for _, cl in ipairs(clouds) do
    cl.x = cl.x - cl.spd * dt
    if cl.x < -30 then cl.x = 270 end
  end

  -- Update particles & dash afterimages
  for i = #particles, 1, -1 do
    local pt = particles[i]
    pt.x = pt.x + pt.vx * dt
    pt.y = pt.y + pt.vy * dt
    pt.vy = pt.vy + 220 * dt
    pt.life = pt.life - dt
    if pt.life <= 0 then table.remove(particles, i) end
  end
  for i = #ghosts, 1, -1 do
    ghosts[i].life = ghosts[i].life - dt
    if ghosts[i].life <= 0 then table.remove(ghosts, i) end
  end

  if banner_timer > 0 then banner_timer = banner_timer - dt end

  if paused then return end

  if victory then
    -- Celebratory fireworks!
    if math.floor(t * 4) ~= math.floor((t - dt) * 4) then
      local fx = cam_x + 40 + ((math.floor(t * 97) % 160))
      local fy = cam_y + 20 + ((math.floor(t * 53) % 55))
      local fcol = RAINBOW[(math.floor(t * 7) % #RAINBOW) + 1]
      spawn_burst(fx, fy, fcol, 14, 90)
    end
    if luna.input.just_pressed("a") then
      luna.audio.sfx("powerup")
      reset_game()
      update_hud()
    end
    return
  end

  update_bgm(dt)
  run_time = run_time + dt

  -- Brief smooth respawn freeze
  if respawn_timer > 0 then
    respawn_timer = respawn_timer - dt
    return
  end

  -- 1. Update Moving & Crumbling Platforms
  for _, pl in ipairs(platforms) do
    if pl.kind == "move" then
      local old_x, old_y = pl.x, pl.y
      local s = 0.5 - 0.5 * math.cos(t * pl.spd + pl.phase)
      pl.x = pl.bx + pl.mx * s
      pl.y = pl.by + pl.my * s
      pl.dx = pl.x - old_x
      pl.dy = pl.y - old_y
      -- Carry the rider with the platform in the SAME frame it moves (no 1-frame lag),
      -- so a rising platform never pushes up into the player's feet.
      if p.riding_plat == pl and p.grounded then
        p.x = p.x + pl.dx
        p.y = pl.y - p.h
      end
    elseif pl.kind == "crumble" then
      if pl.state == "shaking" then
        pl.timer = pl.timer + dt
        if pl.timer >= 0.55 then
          pl.state = "gone"
          pl.timer = 0
          spawn_burst(pl.x + pl.w * 0.5, pl.y + pl.h * 0.5, 0xF97316, 8, 65)
          luna.audio.beep(200, 60, "noise", 0.20)
        end
      elseif pl.state == "gone" then
        pl.timer = pl.timer + dt
        if pl.timer >= 2.5 then
          pl.state = "idle"
          pl.timer = 0
        end
      end
    end
  end

  -- 2. Update Springs & Lasers
  for _, sp in ipairs(springs) do
    if sp.anim > 0 then sp.anim = math.max(0, sp.anim - dt * 4) end
  end
  for _, ls in ipairs(lasers) do
    if ls.kind == "pulse" then
      local ph = (t + ls.phase) % ls.period
      local on_t = ls.period * 0.45
      local warn_t = ls.period * 0.16
      ls.active = (ph < on_t)
      ls.warn = (ph >= ls.period - warn_t)
    elseif ls.kind == "sweep" then
      local s = 0.5 - 0.5 * math.cos(t * ls.spd + ls.phase)
      ls.x = ls.bx + ls.mx * s
      ls.active = true
      ls.warn = false
    end
  end

  -- 3. Player Input (D-Pad + Left Analog Stick)
  local lx, _ = luna.input.stick("left")
  local move_in = 0
  if luna.input.pressed("left") or lx < -0.25 then move_in = -1
  elseif luna.input.pressed("right") or lx > 0.25 then move_in = 1 end

  local jump_pressed = luna.input.just_pressed("a") or luna.input.just_pressed("up")
  local jump_held = luna.input.pressed("a") or luna.input.pressed("up")
  local dash_pressed = luna.input.just_pressed("b") or luna.input.just_pressed("r")

  if jump_pressed then p.jbuf = JBUF_MAX else p.jbuf = math.max(0, p.jbuf - dt) end
  if p.grounded then p.coyote = COYOTE_MAX else p.coyote = math.max(0, p.coyote - dt) end
  if p.wall_dir ~= 0 then
    p.wall_coyote = 0.10
    p.wall_coyote_dir = p.wall_dir
  else
    p.wall_coyote = math.max(0, p.wall_coyote - dt)
  end

  if move_in ~= 0 then p.dir = move_in end

  -- Air-Dash (B or R)
  if dash_pressed and p.dash_avail and p.dash_t <= 0 then
    p.dash_avail = false
    p.dash_t = DASH_DUR
    p.dash_dir = (move_in ~= 0) and move_in or p.dir
    p.vx = p.dash_dir * DASH_SPEED
    p.vy = 0
    luna.audio.sfx("dash")
    spawn_burst(p.x + p.w * 0.5, p.y + p.h * 0.5, 0x3DF5FF, 8, 70)
  end

  if p.dash_t > 0 then
    p.dash_t = p.dash_t - dt
    p.vx = p.dash_dir * DASH_SPEED
    p.vy = 0
    ghosts[#ghosts + 1] = { x = p.x, y = p.y, dir = p.dir, life = 0.18 }
  else
    -- Horizontal Acceleration & Friction
    local acc = p.grounded and GROUND_ACCEL or AIR_ACCEL
    local fric = p.grounded and GROUND_FRIC or AIR_FRIC
    if move_in ~= 0 then
      p.vx = p.vx + move_in * acc * dt
      if p.vx > MAX_SPEED then p.vx = MAX_SPEED end
      if p.vx < -MAX_SPEED then p.vx = -MAX_SPEED end
    else
      if p.vx > 0 then p.vx = math.max(0, p.vx - fric * dt)
      elseif p.vx < 0 then p.vx = math.min(0, p.vx + fric * dt) end
    end

    -- Jump / Wall-Jump / Double-Jump
    if p.jbuf > 0 then
      if p.coyote > 0 then
        -- Ground / Coyote Jump
        p.vy = JUMP_VEL
        p.grounded = false
        p.coyote = 0
        p.jbuf = 0
        luna.audio.beep(440, 75, "square", 0.24)
        spawn_burst(p.x + p.w * 0.5, p.y + p.h, 0xFFFFFF, 5, 45)
      elseif p.wall_coyote > 0 and not p.grounded then
        -- Wall-Jump!
        local normal = -p.wall_coyote_dir
        p.vx = normal * WALL_JUMP_VX
        p.vy = WALL_JUMP_VY
        p.dir = normal
        p.wall_coyote = 0
        p.wall_dir = 0
        p.jbuf = 0
        p.dbl_avail = true
        p.dash_avail = true
        luna.audio.beep(587, 85, "square", 0.26)
        spawn_burst(p.x + p.w * 0.5, p.y + p.h * 0.5, 0xEC4899, 8, 70)
        luna.ach.unlock("obby_wall_ninja", "WALL-JUMP NINJA", "Pull off a parkour wall-jump in Luna Obby")
      elseif p.dbl_avail then
        -- Mid-Air Double Jump!
        p.vy = JUMP2_VEL
        p.dbl_avail = false
        p.jbuf = 0
        p.spin_t = 0.28
        luna.audio.beep(660, 85, "square", 0.26)
        spawn_burst(p.x + p.w * 0.5, p.y + p.h, 0x3DF5FF, 10, 75)
      end
    end

    -- Variable jump height cut
    if not jump_held and p.vy < -85 then
      p.vy = p.vy * 0.82
    end

    -- Gravity & Wall-Slide cap
    p.vy = p.vy + GRAVITY * dt
    if p.wall_dir ~= 0 and not p.grounded and p.vy > WALL_SLIDE_V then
      p.vy = WALL_SLIDE_V
      if math.floor(t * 25) ~= math.floor((t - dt) * 25) then
        particles[#particles + 1] = {
          x = (p.wall_dir > 0) and (p.x + p.w) or p.x,
          y = p.y + 8,
          vx = -p.wall_dir * 20, vy = -15,
          col = 0xFFFFFF, life = 0.16, max_life = 0.16, sz = 2,
        }
      end
    end
    if p.vy > MAX_FALL then p.vy = MAX_FALL end
  end

  if p.spin_t > 0 then p.spin_t = p.spin_t - dt end

  -- 5. Horizontal Move + Collision
  p.x = p.x + p.vx * dt
  if p.x < 2 then p.x = 2; p.vx = 0 end
  p.wall_dir = 0

  for _, pl in ipairs(platforms) do
    if pl.kind ~= "crumble" or pl.state ~= "gone" then
      if aabb(p.x, p.y, p.w, p.h, pl.x, pl.y, pl.w, pl.h) then
        -- Feet resting on (or within 4 px of) this platform's top while not moving up:
        -- this is a vertical landing, never push the player sideways off the edge.
        local landing_on_top = (p.vy >= 0) and (p.y + p.h <= pl.y + 4)
        if landing_on_top then
          -- resolved by the vertical collision step below
        elseif p.vx > 0 then
          p.x = pl.x - p.w
          p.vx = 0
          if pl.kind == "wall" then p.wall_dir = 1 end
        elseif p.vx < 0 then
          p.x = pl.x + pl.w
          p.vx = 0
          if pl.kind == "wall" then p.wall_dir = -1 end
        end
      end
    end
  end

  -- Also detect wall-touch when pressing toward a neon wall
  if p.wall_dir == 0 and not p.grounded then
    for _, pl in ipairs(platforms) do
      if pl.kind == "wall" then
        if aabb(p.x + 1, p.y + 2, p.w, p.h - 4, pl.x, pl.y, pl.w, pl.h) then
          p.wall_dir = 1
        elseif aabb(p.x - 1, p.y + 2, p.w, p.h - 4, pl.x, pl.y, pl.w, pl.h) then
          p.wall_dir = -1
        end
      end
    end
  end

  -- 6. Vertical Move + Collision
  local prev_y = p.y
  p.y = p.y + p.vy * dt
  p.grounded = false
  p.riding_plat = nil

  for _, pl in ipairs(platforms) do
    if pl.kind ~= "crumble" or pl.state ~= "gone" then
      if aabb(p.x, p.y, p.w, p.h, pl.x, pl.y, pl.w, pl.h) then
        -- Bonk the underside only if the player genuinely approached from BELOW.
        local hit_from_below = (p.vy < 0) and (prev_y >= pl.y + pl.h - 4)
        if hit_from_below then
          p.y = pl.y + pl.h
          p.vy = 0
        else
          -- Falling onto the top, or a rising platform catching the player from below.
          p.y = pl.y - p.h
          p.vy = 0
          p.grounded = true
          p.dbl_avail = true
          p.dash_avail = true
          if pl.kind == "move" then
            p.riding_plat = pl
          elseif pl.kind == "crumble" and pl.state == "idle" then
            pl.state = "shaking"
            pl.timer = 0
          end
        end
      end
    end
  end

  -- Animation timer
  if p.grounded and math.abs(p.vx) > 8 then
    p.anim_t = p.anim_t + dt * 10
  else
    p.anim_t = 0
  end

  -- 7. Spring Bounce Pads
  for _, sp in ipairs(springs) do
    if aabb(p.x, p.y, p.w, p.h, sp.x, sp.y - 2, sp.w, sp.h + 2) and p.vy >= -20 then
      p.vy = BOUNCE_VEL
      p.grounded = false
      p.dbl_avail = true
      p.dash_avail = true
      sp.anim = 1.0
      luna.audio.beep(320, 60, "triangle", 0.35)
      luna.audio.beep(640, 110, "square", 0.28)
      spawn_burst(sp.x + sp.w * 0.5, sp.y, 0xFACC15, 10, 85)
      luna.ach.unlock("obby_bounce_king", "SKY HIGH!", "Launch off a Spring Bounce Pad in Luna Obby")
    end
  end

  -- 8. Collect Gems
  for _, g in ipairs(gems) do
    if not g.taken and aabb(p.x, p.y, p.w, p.h, g.x, g.y, 8, 10) then
      g.taken = true
      gems_collected = gems_collected + 1
      luna.audio.beep(880, 55, "square", 0.22)
      luna.audio.beep(1175, 70, "square", 0.22)
      spawn_burst(g.x + 4, g.y + 5, 0x3DF5FF, 6, 60)
    end
  end

  -- 9. Checkpoints & Summit Victory
  for _, cp in ipairs(checkpoints) do
    if aabb(p.x, p.y, p.w, p.h, cp.x - 8, cp.y - 26, 20, 28) then
      if not cp.reached then
        cp.reached = true
        cp.anim = 1.0
        current_stage = math.max(current_stage, cp.stage)
        p.spawn_x = cp.x - 4
        p.spawn_y = cp.y - p.h - 2
        p.dash_avail = true
        p.dbl_avail = true

        if cp.stage == 8 then
          victory = true
          luna.audio.sfx("achievement")
          spawn_burst(cp.x, cp.y - 16, 0xFACC15, 22, 110)
          show_banner("OBBY CHAMPION!", "TIME " .. format_time(run_time) .. " | DEATHS " .. deaths, 0xFACC15)
          luna.ach.unlock("obby_champion", "OBBY CHAMPION!", "Reach the Stage 8 Victory Summit in Luna Obby")
          update_hud()
        else
          luna.audio.sfx("powerup")
          spawn_burst(cp.x, cp.y - 14, 0x22C55E, 14, 85)
          show_banner(string.format("CHECKPOINT %d/8!", cp.stage), STAGE_NAMES[cp.stage], 0x22C55E)
          if cp.stage >= 2 then
            luna.ach.unlock("obby_first_cp", "CHECKPOINT REACHED!", "Reach Checkpoint 2 in Luna Obby")
          end
        end
      end
    end
  end

  -- 10. Hazards: Lava, Active Lasers, Void Fall
  local hit_hazard = (p.y > VOID_Y)
  if not hit_hazard then
    for _, lv in ipairs(lavas) do
      if aabb(p.x + 1, p.y + 2, p.w - 2, p.h - 2, lv.x, lv.y + 2, lv.w, lv.h - 2) then
        hit_hazard = true
        break
      end
    end
  end
  if not hit_hazard then
    for _, ls in ipairs(lasers) do
      if ls.active and aabb(p.x + 1, p.y + 1, p.w - 2, p.h - 2, ls.x, ls.y, ls.w, ls.h) then
        hit_hazard = true
        break
      end
    end
  end
  if hit_hazard then
    respawn_at_checkpoint(true)
    update_hud()
    return
  end

  -- 11. Smooth Camera Tracking (X and Y)
  local target_cx = p.x - 86
  if target_cx < 0 then target_cx = 0 end
  if target_cx > COURSE_END_X - 150 then target_cx = COURSE_END_X - 150 end
  cam_x = cam_x + (target_cx - cam_x) * math.min(1, dt * 8.0)

  local target_cy = p.y - 84
  if target_cy < -34 then target_cy = -34 end
  if target_cy > 22 then target_cy = 22 end
  cam_y = cam_y + (target_cy - cam_y) * math.min(1, dt * 6.0)

  -- 12. Throttled Bottom LVGL HUD Update (10 Hz)
  hud_accum = hud_accum + dt
  if hud_accum >= 0.10 then
    hud_accum = 0
    update_hud()
  end
end

-- ==================== RENDERING ====================

-- ==================== NATIVE 480x320 HD RENDERING ====================
local function draw_sky_background_hd()
  -- Rich Neon Twilight Sky Gradient (480x320)
  luna.gfx.vgrad(0, 0,   480, 150, 0x0C1538, 0x1D4ED8)
  luna.gfx.vgrad(0, 150, 480, 170, 0x1D4ED8, 0x38BDF8)

  -- Glowing Sky Sun/Moon Halo
  luna.gfx.circle_grad(392, 68, 56, 0x3DF5FF, 0x1D4ED8, 95)
  luna.gfx.circle_grad(392, 68, 22, 0xFFFFFF, 0x7DD3FC, 255)

  -- Soft Shaded Drifting Sky Clouds
  for _, cl in ipairs(clouds) do
    local cx = math.floor(cl.x * 2)
    local cy = math.floor(cl.y * 2)
    local r  = cl.r * 2
    luna.gfx.fill_circle(cx, cy + 3, r, 0x93C5FD)
    luna.gfx.fill_circle(cx + r, cy, r + 2, 0x93C5FD)
    luna.gfx.fill_circle(cx + r * 2, cy + 3, r, 0x93C5FD)
    luna.gfx.fill_circle(cx, cy, r, 0xFFFFFF)
    luna.gfx.fill_circle(cx + r, cy - 4, r + 2, 0xFFFFFF)
    luna.gfx.fill_circle(cx + r * 2, cy, r, 0xE0F2FE)
  end

  -- Parallax Cyberpunk Obby Skyline with Glowing Windows
  for idx, tw in ipairs(bg_towers) do
    local sx = math.floor(((tw.x - cam_x * 0.18) % 300) * 2) - 48
    local sy = math.floor((tw.y - cam_y * 0.15) * 2)
    local w2, h2 = tw.w * 2, tw.h * 2
    luna.gfx.vgrad(sx, sy, w2, h2, 0x1E3A8A, 0x0F172A)
    luna.gfx.fill_rect(sx, sy, w2, 6, tw.col)
    luna.gfx.blend_rect(sx - 2, sy, w2 + 4, 14, tw.col, 55)
    luna.gfx.rect(sx, sy, w2, h2, 0x3B82F6)
    -- Lit tower windows
    for wy = sy + 14, sy + h2 - 14, 14 do
      for wx = sx + 6, sx + w2 - 10, 10 do
        if ((wx + wy + idx * 7) % 3) ~= 0 then
          luna.gfx.fill_rect(wx, wy, 5, 7, ((wy + idx) % 2 == 0) and 0x3DF5FF or 0xFDE047)
        end
      end
    end
  end
end

function draw()
  luna.gfx.screen("top")
  luna.gfx.camera(0, 0)
  draw_sky_background_hd()

  local cx0, cy0 = cam_x, cam_y
  local function sx(wx) return math.floor((wx - cx0) * 2) end
  local function sy(wy) return math.floor((wy - cy0) * 2) end

  -- Draw Lava Pools (glowing magma gradient + rising embers)
  for _, lv in ipairs(lavas) do
    if lv.x + lv.w > cx0 - 16 and lv.x < cx0 + 256 then
      local x, y, w, h = sx(lv.x), sy(lv.y), lv.w * 2, lv.h * 2
      luna.gfx.blend_rect(x, y - 10, w, 12, 0xF97316, 75)
      luna.gfx.vgrad(x, y, w, h, 0xF97316, 0x991B1B)
      luna.gfx.fill_rect(x, y, w, 5, 0xFACC15)
      for bx = lv.x + 4, lv.x + lv.w - 8, 16 do
        local bob = math.floor(math.sin(t * 6 + bx * 0.2) * 4)
        luna.gfx.circle_grad(sx(bx) + 6, y + 4 + bob, 7, 0xFEF08A, 0xEF4444, 210)
      end
    end
  end

  -- Draw Platforms (Glossy Beveled 2x HD Blocks with Neon Underside Glow)
  for _, pl in ipairs(platforms) do
    if pl.x + pl.w > cx0 - 16 and pl.x < cx0 + 256 then
      if pl.kind ~= "crumble" or pl.state ~= "gone" then
        local ox = 0
        if pl.kind == "crumble" and pl.state == "shaking" then
          ox = (math.floor(t * 45) % 2 == 0) and -2 or 2
        end
        local x = sx(pl.x + ox)
        local y = sy(pl.y)
        local w = pl.w * 2
        local h = pl.h * 2

        -- Soft neon underside glow + drop shadow
        luna.gfx.blend_rect(x - 2, y + h, w + 4, 8, pl.col, 65)
        luna.gfx.blend_rect(x + 4, y + 6, w, h, 0x050814, 130)
        -- Glossy rounded block body
        luna.gfx.rrect(x, y, w, h, 4, pl.col)
        -- Bright specular top bevel & subtle bottom shade
        luna.gfx.fill_rect(x + 3, y + 2, w - 6, 5, 0xFFFFFF)
        luna.gfx.blend_rect(x + 2, y + h - 6, w - 4, 5, 0x050814, 95)
        luna.gfx.rect(x, y, w, h, 0x0F172A)

        if pl.kind == "crumble" then
          luna.gfx.line(x + 12, y + 6, x + 22, y + h - 4, 0x7C2D12)
          luna.gfx.line(x + 36, y + 6, x + 46, y + h - 4, 0x7C2D12)
        elseif pl.kind == "move" then
          luna.gfx.fill_rect(x + 8, y + h - 8, w - 16, 4, 0x0F172A)
          luna.gfx.fill_rect(x + 12, y + h - 7, w - 24, 2, 0x3DF5FF)
        elseif pl.kind == "wall" then
          for wy = y + 14, y + h - 18, 26 do
            luna.gfx.fill_rect(x + 6, wy, w - 12, 5, 0xFFFFFF)
          end
        end
      end
    end
  end

  -- Draw Spring Bounce Pads (2x HD)
  for _, sp in ipairs(springs) do
    if sp.x + sp.w > cx0 - 16 and sp.x < cx0 + 256 then
      local lift = math.floor(sp.anim * 8)
      local x, y, w = sx(sp.x), sy(sp.y), sp.w * 2
      luna.gfx.vgrad(x + 6, y + 4 - lift, w - 12, 8 + lift, 0xCBD5E1, 0x475569)
      luna.gfx.rrect(x, y - lift, w, 8, 3, 0xFACC15)
      luna.gfx.fill_rect(x + 4, y - lift + 1, w - 8, 3, 0x4ADE80)
      luna.gfx.rect(x, y - lift, w, 8, 0x0F172A)
    end
  end

  -- Draw Glowing Lasers (2x HD)
  for _, ls in ipairs(lasers) do
    if ls.x + ls.w > cx0 - 16 and ls.x < cx0 + 256 then
      local x, y, w, h = sx(ls.x), sy(ls.y), ls.w * 2, ls.h * 2
      luna.gfx.rrect(x - 4, y - 8, w + 8, 8, 2, 0x334155)
      if ls.active then
        luna.gfx.blend_rect(x - 4, y, w + 8, h, 0xFF0055, 95)
        luna.gfx.fill_rect(x, y, w, h, 0xFF0055)
        luna.gfx.fill_rect(x + 2, y, math.max(2, w - 4), h, 0xFFFFFF)
      elseif ls.warn and (math.floor(t * 20) % 2 == 0) then
        luna.gfx.fill_rect(x + 2, y, math.max(2, w - 4), h, 0xFACC15)
      end
    end
  end

  -- Draw Checkpoints & Stage 8 Golden Trophy (2x HD)
  for _, cp in ipairs(checkpoints) do
    if cp.x > cx0 - 24 and cp.x < cx0 + 264 then
      local x, y = sx(cp.x), sy(cp.y)
      luna.gfx.vgrad(x, y - 48, 4, 48, 0xFFFFFF, 0x94A3B8)
      luna.gfx.rrect(x - 8, y - 6, 20, 6, 2, cp.reached and 0x22C55E or 0x64748B)
      local wave = math.floor(math.sin(t * 7 + cp.stage) * 3)
      local fcol = cp.reached and 0x22C55E or 0x8B5CF6
      if cp.stage == 8 then fcol = 0xFACC15 end
      luna.gfx.fill_tri(x + 4, y - 48, x + 30, y - 38 + wave, x + 4, y - 26, fcol)
      luna.gfx.text(tostring(cp.stage), x - 2, y - 62, 0xFFFFFF, 1)

      if cp.stage == 8 then
        local tx, ty = x + 72, y - 44
        luna.gfx.circle_grad(tx + 18, ty + 16, 30, 0xFEF08A, 0xF59E0B, 85)
        luna.gfx.vgrad(tx, ty, 36, 24, 0xFEF08A, 0xD97706)
        luna.gfx.rect(tx - 8, ty + 4, 8, 14, 0xF59E0B)
        luna.gfx.rect(tx + 36, ty + 4, 8, 14, 0xF59E0B)
        luna.gfx.fill_rect(tx + 12, ty + 24, 12, 12, 0xF59E0B)
        luna.gfx.rrect(tx + 4, ty + 36, 28, 8, 2, 0xFACC15)
      end
    end
  end

  -- Draw Floating Diamond Gems (with radial sparkle halo)
  for _, g in ipairs(gems) do
    if not g.taken and g.x > cx0 - 12 and g.x < cx0 + 252 then
      local bob = math.sin(t * 5 + g.phase) * 2.5
      local gx, gy = sx(g.x), sy(g.y + bob)
      luna.gfx.circle_grad(gx + 8, gy + 8, 13, 0x3DF5FF, 0x0284C7, 75)
      luna.gfx.sprite(spr.gem, gx, gy, 2)
    end
  end

  -- Draw Translucent Dash Afterimage Ghosts
  for _, gh in ipairs(ghosts) do
    luna.gfx.blend_rect(sx(gh.x), sy(gh.y), p.w * 2, p.h * 2, 0x3DF5FF, 110)
  end

  -- Draw Player Sprite (crisp 2x HD)
  if respawn_timer <= 0 then
    local pspr = spr.idle
    if p.spin_t > 0 then
      pspr = spr.spin
    elseif p.wall_dir ~= 0 and not p.grounded then
      pspr = spr.wall
    elseif not p.grounded then
      pspr = spr.jump
    elseif math.abs(p.vx) > 8 then
      pspr = (math.floor(p.anim_t) % 2 == 0) and spr.run1 or spr.run2
    end
    luna.gfx.sprite(pspr, sx(p.x - 1), sy(p.y), 2, p.dir < 0, false)
  end

  -- Draw Particles
  for _, pt in ipairs(particles) do
    luna.gfx.fill_rect(sx(pt.x), sy(pt.y), pt.sz * 2, pt.sz * 2, pt.col)
  end

  -- ==================== HD GLASS TOP OVERLAYS (480x320) ====================
  luna.gfx.blend_rect(0, 0, 480, 26, 0x080D1F, 215)
  luna.gfx.fill_rect(0, 25, 480, 2, 0x3DF5FF)
  luna.gfx.text(string.format("STAGE %d/8", current_stage), 12, 9, 0xFACC15, 1)
  luna.gfx.text("TIME " .. format_time(run_time), 122, 9, 0x3DF5FF, 1)
  luna.gfx.text(string.format("GEMS %d", gems_collected), 278, 9, 0x22C55E, 1)
  luna.gfx.text(string.format("DEATHS %d", deaths), 382, 9, 0xFF4D6D, 1)

  if banner_timer > 0 or victory then
    luna.gfx.blend_rect(54, 42, 372, 50, 0x050814, 220)
    luna.gfx.rect(54, 42, 372, 50, banner_col)
    luna.gfx.text(banner_text, 72, 51, banner_col, 1)
    luna.gfx.text(banner_sub,  72, 71, 0xFFFFFF, 1)
  end

  if victory then
    luna.gfx.blend_rect(88, 246, 304, 44, 0x050814, 225)
    luna.gfx.rect(88, 246, 304, 44, 0x22C55E)
    luna.gfx.text("PRESS [A] TO PLAY AGAIN", 168, 264, 0x22C55E, 1)
  elseif paused then
    luna.gfx.blend_rect(124, 118, 232, 82, 0x050814, 225)
    luna.gfx.rect(124, 118, 232, 82, 0xFACC15)
    luna.gfx.text("PAUSED", 204, 134, 0xFACC15, 2)
    luna.gfx.text("PRESS START TO RESUME", 174, 170, 0xE2E8F0, 1)
  end
end
