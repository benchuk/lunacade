-- LUNA DOOM: DEAD SECTOR (480x320 Native HD Edition)
-- C-accelerated 480-column textured 2.5D DDA Raycaster + Z-buffered HD sprites + shaded FP weapons
-- Top screen: Native 480x320 RGB565 (1:1 pixel-for-pixel on ST7796S)
-- Bottom screen: LVGL v9 Tactical Doom HUD with 4 touch weapon selectors

local W, H    = 480, 320
local VIEW_Y0 = 26
local VIEW_H  = H - VIEW_Y0 -- 294px 3D viewport
local HALF_H  = VIEW_Y0 + math.floor(VIEW_H / 2) -- horizon y = 173
local FOV     = 1.16 -- ~66.5 deg horizontal FOV

-- 2 = Biohazard Hazard Wall (steel + yellow/black caution stripe)
-- 3 = Crimson Lab Wall (dark industrial red)
-- 4 = Neon Tech Pillar / Doorframe (navy + cyan energy core)
local MAP_W, MAP_H = 16, 16
local MAP = {
  {1,1,1,1,1,1,2,2,2,2,1,1,1,1,1,1},
  {1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1},
  {1,0,0,0,0,0,0,4,0,0,0,0,0,3,0,1},
  {1,0,0,3,0,0,0,0,0,0,0,0,0,0,0,1},
  {1,0,0,0,0,2,0,0,0,0,2,0,0,0,0,1},
  {1,1,0,0,1,1,0,0,0,0,1,1,0,0,1,1},
  {2,0,0,0,0,0,0,4,0,4,0,0,0,0,0,2},
  {2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2},
  {2,0,0,0,0,0,0,0,0,0,0,0,0,0,0,2},
  {2,0,0,0,0,0,0,4,0,4,0,0,0,0,0,2},
  {1,1,0,0,1,1,0,0,0,0,1,1,0,0,1,1},
  {1,0,0,0,0,3,0,0,0,0,3,0,0,0,0,1},
  {1,0,0,4,0,0,0,0,0,0,0,0,0,2,0,1},
  {1,0,0,0,0,0,0,3,0,0,0,0,0,0,0,1},
  {1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1},
  {1,1,1,1,1,1,2,2,2,2,1,1,1,1,1,1},
}

local function is_wall(mx, my)
  if mx < 1 or my < 1 or mx > MAP_W or my > MAP_H then return 1 end
  return MAP[my][mx]
end

local function can_occupy(x, y, r)
  return is_wall(math.floor(x - r) + 1, math.floor(y - r) + 1) == 0
     and is_wall(math.floor(x + r) + 1, math.floor(y - r) + 1) == 0
     and is_wall(math.floor(x - r) + 1, math.floor(y + r) + 1) == 0
     and is_wall(math.floor(x + r) + 1, math.floor(y + r) + 1) == 0
end

local function move_zombie(z, vx, vy)
  local r = 0.30
  local moved = false
  if vx ~= 0 and can_occupy(z.x + vx, z.y, r) then
    z.x = z.x + vx
    moved = true
  end
  if vy ~= 0 and can_occupy(z.x, z.y + vy, r) then
    z.y = z.y + vy
    moved = true
  end
  return moved
end

-- ==================== PRECOMPUTED SHADED WALL PALETTES ====================
-- WALL_PAL[tile][side][shade] where side=1 (bright N/S), side=2 (dim E/W), shade=1..6 (near..far)

-- ==================== HIGH-DETAIL 24x24 SHADED C SPRITES ====================
local SPR_ID = {}

local function make_hd_sprites()
  -- 1. SHAMBLER ZOMBIE (24x24: shaded necrotic green, glowing red eyes, exposed ribs, torn jacket)
  local shambler_pal = {
    [1] = 0x14532D, -- dark necrotic green
    [2] = 0x22C55E, -- mid zombie green
    [3] = 0x86EFAC, -- specular skull highlight
    [4] = 0xFF2A55, -- glowing red eyes / blood
    [5] = 0x7F1D1D, -- dried blood
    [6] = 0x1E293B, -- dark torn jacket
    [7] = 0x334155, -- jacket midtone
    [8] = 0x64748B, -- jacket highlight
    [9] = 0xE2E8F0, -- exposed bone / ribs
    [10]= 0x0F172A, -- boots / outline
    [11]= 0xFACC15, -- eye core spark
  }
  local shambler_px = table.concat({
    "........11111111........",
    ".......1223332221.......",
    "......123332222221......",
    "......122222221121......",
    "......124B4224B421......",
    "......122422224221......",
    "......112211122211......",
    ".......1259595221.......",
    "........11555511........",
    "....1116667777666111....",
    "...123267879978762321...",
    "..12221677599577612221..",
    ".12321.6769559676.12321.",
    ".1221..6767997676..1221.",
    ".141...6667557666...141.",
    ".......6666666666.......",
    ".......1666116661.......",
    ".......1676..6761.......",
    "......1676....6761......",
    "......1666....6661......",
    "......1661....1661......",
    ".....1AAA1....1AAA1.....",
    ".....1AAA1....1AAA1.....",
    "....1AAAA1....1AAAA1....",
  })
  SPR_ID.shambler = luna.gfx.sprite_new(24, 24, shambler_pal, shambler_px)

  -- 2. RUNNER ZOMBIE (24x24: fast crimson mutant, hunched claws, glowing yellow eyes, toxic veins)
  local runner_pal = {
    [1] = 0x450A0A, -- deep shadow crimson
    [2] = 0x991B1B, -- dark muscle red
    [3] = 0xEF4444, -- bright mutant red
    [4] = 0xFCA5A5, -- highlight flesh
    [5] = 0xFACC15, -- glowing yellow eyes
    [6] = 0xFFFFFF, -- teeth / eye core
    [7] = 0xFF6B00, -- glowing orange veins
    [8] = 0x1F2937, -- dark tattered pants
    [9] = 0x374151, -- pants highlight
    [10]= 0x0F172A, -- claws / boots
  }
  local runner_px = table.concat({
    ".........111111.........",
    "........12344321........",
    ".......1234333221.......",
    ".......1256525651.......",
    ".......1232222321.......",
    ".......1126161611.......",
    "........11222211........",
    "....1122237337322211....",
    "..12343212337321234321..",
    ".123321..127321..123321.",
    "1A321....123721....123A1",
    "1A1......122321......1A1",
    ".........189981.........",
    "........18988981........",
    ".......1898..8981.......",
    "......1888....8881......",
    ".....1881......1881.....",
    "....1231........1321....",
    "....121..........121....",
    "...1AA1..........1AA1...",
    "...1AA1..........1AA1...",
    "..1AAA1..........1AAA1..",
    "........................",
    "........................",
  })
  SPR_ID.runner = luna.gfx.sprite_new(24, 24, runner_pal, runner_px)

  -- 3. BRUTE JUGGERNAUT (24x24: heavy violet/gunmetal armor, horned visor, glowing magenta core)
  local brute_pal = {
    [1] = 0x1E1B4B, -- deep shadow indigo
    [2] = 0x4C1D95, -- dark armor violet
    [3] = 0x7C3AED, -- bright armor violet
    [4] = 0xC4B5FD, -- specular armor trim
    [5] = 0x3DF5FF, -- glowing cyan visor
    [6] = 0xEC4899, -- plasma core magenta
    [7] = 0xF5D0FE, -- core white-pink
    [8] = 0x334155, -- heavy gunmetal
    [9] = 0x64748B, -- gunmetal highlight
    [10]= 0x0F172A, -- black outline / boots
  }
  local brute_px = table.concat({
    "....11............11....",
    "...1431..111111..1341...",
    "...132112344443211231...",
    "....1223333333333221....",
    ".....12555555555521.....",
    ".....12555122155521.....",
    "..11112222222222221111..",
    ".1433389988888899833341.",
    "143322898866668898223341",
    "132222888677776888222231",
    "132211888677776888112231",
    "1221..898866668898..1221",
    "1891..889888888988..1981",
    "1881..188888888881..1881",
    "1AA1...1234444321...1AA1",
    ".......1233113321.......",
    "......12331..13321......",
    ".....12321....12321.....",
    ".....18981....18981.....",
    ".....18881....18881.....",
    "....1AAAA1....1AAAA1....",
    "....1AAAA1....1AAAA1....",
    "...1AAAAA1....1AAAAA1...",
    "........................",
  })
  SPR_ID.brute = luna.gfx.sprite_new(24, 24, brute_pal, brute_px)

  -- 4. WEAPON CRATE (20x20)
  local crate_pal = {
    [1] = 0x0F172A, [2] = 0x1E293B, [3] = 0x334155,
    [4] = 0xFACC15, [5] = 0xFEF08A, [6] = 0xFF6B00, [7] = 0x3DF5FF,
  }
  local crate_px = table.concat({
    "....................",
    "....................",
    "..1111111111111111..",
    ".154444444444444451.",
    ".142222222222222241.",
    ".142333333333333241.",
    ".142322227722223241.",
    ".142322777777223241.",
    ".142327766667723241.",
    ".142322777777223241.",
    ".142322227722223241.",
    ".142333333333333241.",
    ".142222222222222241.",
    ".154444444444444451.",
    "..1111111111111111..",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
  })
  SPR_ID.crate = luna.gfx.sprite_new(20, 20, crate_pal, crate_px)

  -- 5. AMMO BOX (20x20)
  local ammo_pal = {
    [1] = 0x0F172A, [2] = 0x14532D, [3] = 0x16A34A,
    [4] = 0x4ADE80, [5] = 0xFACC15, [6] = 0xFEF08A,
  }
  local ammo_px = table.concat({
    "....................",
    "....................",
    ".....1111111111.....",
    "....143333333341....",
    "..1111111111111111..",
    ".143333333333333341.",
    ".132222222222222231.",
    ".132652652652652231.",
    ".132552552552552231.",
    ".132552552552552231.",
    ".132222222222222231.",
    ".133333333333333331.",
    ".122222222222222221.",
    "..1111111111111111..",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
  })
  SPR_ID.ammo = luna.gfx.sprite_new(20, 20, ammo_pal, ammo_px)

  -- 6. MEDKIT (20x20)
  local med_pal = {
    [1] = 0x1E293B, [2] = 0xCBD5E1, [3] = 0xF8FAFC,
    [4] = 0xFFFFFF, [5] = 0xDC2626, [6] = 0xFF4D6D,
  }
  local med_px = table.concat({
    "....................",
    "....................",
    "......11111111......",
    ".....1233333321.....",
    "..1111111111111111..",
    ".144444444444444431.",
    ".143333356533333321.",
    ".143333356533333321.",
    ".143335556555333321.",
    ".143336666666333321.",
    ".143335555555333321.",
    ".143333355533333321.",
    ".143333355533333321.",
    ".132222222222222221.",
    "..1111111111111111..",
    "....................",
    "....................",
    "....................",
    "....................",
    "....................",
  })
  SPR_ID.med = luna.gfx.sprite_new(20, 20, med_pal, med_px)
end

local WEAPONS = {
  { id = 1, name = "PISTOL",  short = "1:PISTOL", dmg = 18, pellets = 1, spread = 0.02, rate = 0.25, max_ammo = -1, color = 0x94A3B8, flash = 0xFACC15, splash = 0.0 },
  { id = 2, name = "SHOTGUN", short = "2:SHOTGN", dmg = 14, pellets = 5, spread = 0.14, rate = 0.60, max_ammo = 40, color = 0xEA580C, flash = 0xFF6B00, splash = 0.0 },
  { id = 3, name = "PULSE",   short = "3:PULSE",  dmg = 14, pellets = 1, spread = 0.04, rate = 0.11, max_ammo = 120,color = 0x3DF5FF, flash = 0x3DF5FF, splash = 0.0 },
  { id = 4, name = "PLASMA",  short = "4:PLASMA", dmg = 65, pellets = 1, spread = 0.02, rate = 0.75, max_ammo = 30, color = 0xEC4899, flash = 0xE879F9, splash = 1.9 },
}

-- ==================== GAME STATE ====================
local player = {}
local zombies = {}
local pickups = {}
local particles = {}
local zbuf = {}
local wave = 1
local kills = 0
local game_over = false
local paused = false
local bgm_on = true
local t = 0
local banner_txt = ""
local banner_col = 0x3DF5FF
local banner_timer = 0
local hurt_flash = 0
local hit_marker = 0
local wave_delay = 0
local rng_state = 133742

-- Doom-style heavy E-minor metal chiptune BGM
local bgm_timer = 0
local bgm_step = 0
local BGM_STEP_DUR = 0.115
local BGM_MEL = {
  165, 0, 165, 196,  165, 0, 220, 0,
  165, 0, 165, 233,  220, 0, 196, 165,
  165, 0, 165, 196,  165, 0, 247, 0,
  233, 220, 196, 0,  147, 165, 0, 0,
}
local BGM_BASS = {
  82, 82, 82, 98,   82, 82, 110, 82,
  82, 82, 82, 117,  110, 82, 98, 82,
  82, 82, 82, 98,   82, 82, 123, 82,
  117, 110, 98, 82, 73, 82, 82, 0,
}

-- LVGL Bottom HUD handles
local ui = {
  wave_lbl = -1, kills_lbl = -1,
  hp_lbl = -1, hp_bar = -1,
  wep_lbl = -1, ammo_lbl = -1,
  wep_btns = { -1, -1, -1, -1 },
  pause_btn = -1, bgm_btn = -1,
}

local function rand()
  rng_state = (rng_state * 1103515245 + 12345) % 2147483648
  return rng_state / 2147483648
end

local function show_banner(txt, col, dur)
  banner_txt = txt
  banner_col = col or 0x3DF5FF
  banner_timer = dur or 2.2
end

-- ==================== AUDIO SFX ====================
local function sfx_shoot(wid)
  if wid == 1 then
    luna.audio.beep(260, 45, "noise", 0.36)
    luna.audio.beep(420, 35, "square", 0.25)
  elseif wid == 2 then
    luna.audio.beep(115, 130, "noise", 0.55)
    luna.audio.beep(160, 90, "saw", 0.40)
  elseif wid == 3 then
    luna.audio.beep(880, 38, "saw", 0.28)
    luna.audio.beep(520, 30, "square", 0.22)
  elseif wid == 4 then
    luna.audio.beep(320, 140, "saw", 0.45)
    luna.audio.beep(140, 160, "triangle", 0.48)
  end
end

local function update_bgm(dt)
  if not bgm_on or paused or game_over then return end
  bgm_timer = bgm_timer + dt
  if bgm_timer >= BGM_STEP_DUR then
    bgm_timer = bgm_timer - BGM_STEP_DUR
    bgm_step = (bgm_step % #BGM_MEL) + 1
    local m = BGM_MEL[bgm_step]
    local b = BGM_BASS[bgm_step]
    if m > 0 then luna.audio.beep(m, 95, "saw", 0.13) end
    if b > 0 then luna.audio.beep(b, 105, "triangle", 0.22) end
  end
end

-- ==================== SPAWNING ====================
local SPAWN_POINTS = {
  { x = 13.5, y = 7.5 }, { x = 13.5, y = 9.5 },
  { x = 8.5,  y = 2.5 }, { x = 8.5,  y = 14.5 },
  { x = 3.5,  y = 2.5 }, { x = 13.5, y = 2.5 },
  { x = 3.5,  y = 14.5},{ x = 13.5, y = 14.5 },
}

local function spawn_zombie(kind, x, y)
  local z = {
    kind = kind,
    x = x, y = y,
    bob = rand() * 6.28,
    hit_t = 0,
    atk_cd = 0.4,
    dead = false,
  }
  if kind == "shambler" then
    z.hp = 30; z.max_hp = 30; z.spd = 1.15; z.dmg = 10; z.rad = 0.34
  elseif kind == "runner" then
    z.hp = 20; z.max_hp = 20; z.spd = 2.10; z.dmg = 8;  z.rad = 0.30
  else
    z.hp = 90; z.max_hp = 90; z.spd = 0.85; z.dmg = 18; z.rad = 0.42
  end
  zombies[#zombies + 1] = z
end

local function spawn_pickup(kind, x, y, wep_id)
  pickups[#pickups + 1] = {
    kind = kind, -- "weapon", "ammo", "med"
    x = x, y = y,
    wep_id = wep_id or 2,
    bob = rand() * 6.28,
  }
end

local function spawn_wave(w)
  wave = w
  if w == 1 then
    -- Dramatic opening sightline: zombies visibly down the starting corridor!
    spawn_zombie("shambler", 7.2, 8.1)
    spawn_zombie("runner",   8.6, 8.9)
    spawn_zombie("shambler", 11.2, 7.6)
    spawn_zombie("shambler", 11.5, 9.2)
    spawn_zombie("runner",   8.5, 4.2)
    spawn_zombie("brute",    12.5, 8.5)
    show_banner("SECTOR 1 - GRAB SHOTGUN AHEAD!", 0xFACC15, 2.8)
  else
    local count = 5 + w * 2
    for i = 1, count do
      local sp = SPAWN_POINTS[((i + w) % #SPAWN_POINTS) + 1]
      local jx, jy = sp.x, sp.y
      for _ = 1, 6 do
        local tx = sp.x + (rand() - 0.5) * 0.8
        local ty = sp.y + (rand() - 0.5) * 0.8
        if can_occupy(tx, ty, 0.32) then
          jx, jy = tx, ty
          break
        end
      end
      local r = rand()
      local kind = "shambler"
      if r > 0.78 or (w >= 2 and i == count) then kind = "brute"
      elseif r > 0.45 then kind = "runner" end
      spawn_zombie(kind, jx, jy)
    end
    spawn_pickup("ammo", 8.5, 8.5)
    spawn_pickup("med",  4.5, 8.5)
    show_banner(string.format("WAVE %d INCOMING!", w), 0xFF4D6D, 2.6)
    luna.audio.sfx("powerup")
    if w >= 3 then
      luna.ach.unlock("doom_wave_3", "DEAD SECTOR SURVIVOR", "Reach Wave 3 in Luna Doom")
    end
  end
end

-- ==================== BOTTOM LVGL TACTICAL HUD ====================
local function update_bottom_hud()
  local wdef = WEAPONS[player.wep]
  if ui.wave_lbl >= 0 then luna.ui.set_text(ui.wave_lbl, string.format("WAVE %d", wave)) end
  if ui.kills_lbl >= 0 then luna.ui.set_text(ui.kills_lbl, string.format("KILLS: %d", kills)) end
  if ui.hp_lbl >= 0 then luna.ui.set_text(ui.hp_lbl, string.format("HEALTH  %d%%", math.max(0, math.floor(player.hp)))) end
  if ui.hp_bar >= 0 then luna.ui.set_value(ui.hp_bar, math.max(0, math.floor(player.hp))) end
  if ui.wep_lbl >= 0 then luna.ui.set_text(ui.wep_lbl, "WEAPON: " .. wdef.name) end
  if ui.ammo_lbl >= 0 then
    local atxt = (wdef.max_ammo < 0) and "AMMO: INF" or string.format("AMMO: %d / %d", player.ammo[player.wep], wdef.max_ammo)
    luna.ui.set_text(ui.ammo_lbl, atxt)
  end
  for i = 1, 4 do
    local bid = ui.wep_btns[i]
    if bid >= 0 then
      local unlocked = player.unlocked[i]
      local active = (player.wep == i)
      local txt
      if not unlocked then
        txt = WEAPONS[i].short .. " [LOCK]"
      elseif WEAPONS[i].max_ammo < 0 then
        txt = WEAPONS[i].short .. " [INF]"
      else
        txt = string.format("%s [%d]", WEAPONS[i].short, player.ammo[i])
      end
      luna.ui.set_text(bid, txt)
      if active then
        luna.ui.set_bg_color(bid, WEAPONS[i].color)
      elseif unlocked then
        luna.ui.set_bg_color(bid, 0x1E293B)
      else
        luna.ui.set_bg_color(bid, 0x0F172A)
      end
    end
  end
  if ui.pause_btn >= 0 then luna.ui.set_text(ui.pause_btn, paused and "RESUME" or "PAUSE") end
  if ui.bgm_btn >= 0 then luna.ui.set_text(ui.bgm_btn, bgm_on and "BGM ON" or "BGM OFF") end
end

local function select_weapon(id)
  if id >= 1 and id <= 4 and player.unlocked[id] then
    if player.wep ~= id then
      player.wep = id
      player.recoil = 10
      luna.audio.sfx("click")
      update_bottom_hud()
    end
  else
    luna.audio.beep(140, 50, "square", 0.2)
  end
end

local function reset_game()
  player = {
    x = 2.4, y = 8.5,
    ang = 0.0,
    hp = 100, max_hp = 100,
    wep = 1,
    unlocked = { true, false, false, false },
    ammo = { -1, 0, 0, 0 },
    fire_cd = 0,
    muzzle_t = 0,
    recoil = 0,
    bob_t = 0,
    bob_amt = 0,
  }
  zombies = {}
  pickups = {}
  particles = {}
  kills = 0
  game_over = false
  paused = false
  hurt_flash = 0
  hit_marker = 0
  wave_delay = 0
  rng_state = 133742

  -- Glowing weapon crates & supplies placed across the bunker
  spawn_pickup("weapon", 5.0,  8.5, 2) -- Shotgun crate right down opening corridor!
  spawn_pickup("weapon", 8.5,  3.2, 3) -- Pulse Rifle in North Lab
  spawn_pickup("weapon", 12.5, 13.0,4) -- Plasma Cannon in South-East Vault
  spawn_pickup("ammo",   8.5,  13.5)
  spawn_pickup("med",    3.2,  3.2)

  spawn_wave(1)
  update_bottom_hud()
end

local function build_bottom_ui()
  luna.ui.clear("bottom")
  luna.ui.set_bg(0x0B0F1E, "bottom")

  -- Header Bar
  local hdr = luna.ui.panel({
    screen = "bottom", x = 8, y = 6, w = 304, h = 30,
    bg = 0x161224, border = 0xEF4444, border_w = 2, radius = 8
  })
  luna.ui.label({ parent = hdr, text = "LUNA DOOM", x = 10, y = 6, color = 0xEF4444, font_size = 14 })
  ui.wave_lbl  = luna.ui.label({ parent = hdr, text = "WAVE 1", x = 130, y = 6, color = 0x3DF5FF, font_size = 14 })
  ui.kills_lbl = luna.ui.label({ parent = hdr, text = "KILLS: 0", x = 216, y = 6, color = 0xFACC15, font_size = 14 })

  -- Health & Active Weapon Panel
  local stat = luna.ui.panel({
    screen = "bottom", x = 8, y = 42, w = 304, h = 62,
    bg = 0x111833, border = 0x26335E, border_w = 1, radius = 8
  })
  ui.hp_lbl = luna.ui.label({ parent = stat, text = "HEALTH  100%", x = 10, y = 6, color = 0x22C55E, font_size = 12 })
  ui.hp_bar = luna.ui.bar({
    parent = stat, x = 10, y = 22, w = 282, h = 11,
    min = 0, max = 100, value = 100, color = 0x22C55E, bg = 0x1E293B
  })
  ui.wep_lbl  = luna.ui.label({ parent = stat, text = "WEAPON: PISTOL", x = 10, y = 40, color = 0x3DF5FF, font_size = 12 })
  ui.ammo_lbl = luna.ui.label({ parent = stat, text = "AMMO: INF", x = 186, y = 40, color = 0xFACC15, font_size = 12 })

  -- 4 Interactive Touch Weapon Buttons (2x2 Grid)
  local pos = {
    { x = 8,   y = 110 },
    { x = 164, y = 110 },
    { x = 8,   y = 148 },
    { x = 164, y = 148 },
  }
  for i = 1, 4 do
    local idx = i
    ui.wep_btns[i] = luna.ui.button({
      screen = "bottom",
      text = WEAPONS[i].short,
      x = pos[i].x, y = pos[i].y, w = 148, h = 34,
      bg = (i == 1) and WEAPONS[1].color or 0x0F172A,
      text_color = 0xFFFFFF,
      radius = 7,
      on_click = function()
        select_weapon(idx)
      end
    })
  end

  -- Bottom Utility Row
  luna.ui.button({
    screen = "bottom", text = "RESTART", x = 8, y = 192, w = 72, h = 38,
    bg = 0x1E293B, text_color = 0xFACC15, radius = 7,
    on_click = function()
      luna.audio.sfx("click")
      reset_game()
    end
  })
  ui.pause_btn = luna.ui.button({
    screen = "bottom", text = "PAUSE", x = 85, y = 192, w = 72, h = 38,
    bg = 0x1E293B, text_color = 0x3DF5FF, radius = 7,
    on_click = function()
      luna.audio.sfx("click")
      paused = not paused
      update_bottom_hud()
    end
  })
  ui.bgm_btn = luna.ui.button({
    screen = "bottom", text = "BGM ON", x = 162, y = 192, w = 72, h = 38,
    bg = 0x1E293B, text_color = 0x22C55E, radius = 7,
    on_click = function()
      luna.audio.sfx("click")
      bgm_on = not bgm_on
      update_bottom_hud()
    end
  })
  luna.ui.button({
    screen = "bottom", text = "HOME", x = 239, y = 192, w = 73, h = 38,
    bg = 0x3B1838, text_color = 0xEC4899, radius = 7,
    on_click = function()
      luna.audio.sfx("click")
      luna.sys.exit_to_launcher()
    end
  })
end

-- ==================== COMBAT & SHOOTING ====================
local function spawn_sparks(sx, sy, col, count)
  for i = 1, count do
    particles[#particles + 1] = {
      x = sx + (rand() - 0.5) * 22,
      y = sy + (rand() - 0.5) * 22,
      vx = (rand() - 0.5) * 180,
      vy = (rand() - 0.6) * 160,
      col = col,
      life = 0.22 + rand() * 0.18,
    }
  end
end

local function has_los(x0, y0, x1, y1)
  local dx, dy = x1 - x0, y1 - y0
  local dist = math.sqrt(dx * dx + dy * dy)
  local steps = math.max(1, math.floor(dist * 6))
  for i = 1, steps do
    local f = i / steps
    local mx = math.floor(x0 + dx * f) + 1
    local my = math.floor(y0 + dy * f) + 1
    if is_wall(mx, my) ~= 0 then return false end
  end
  return true
end

local function damage_zombie(z, dmg, dir_x, dir_y, knock)
  z.hp = z.hp - dmg
  z.hit_t = 0.14
  if knock > 0 then
    move_zombie(z, dir_x * knock, dir_y * knock)
  end
  if z.hp <= 0 and not z.dead then
    z.dead = true
    kills = kills + 1
    luna.audio.sfx("explosion")
    if kills == 1 then
      luna.ach.unlock("doom_first_kill", "FIRST BLOOD", "Eliminate your first zombie in Luna Doom")
    end
    luna.ach.progress("doom_slayer", kills, 25)
    -- Brutes always drop supplies or next locked weapon!
    if z.kind == "brute" then
      local next_locked = nil
      for wid = 2, 4 do
        if not player.unlocked[wid] then next_locked = wid; break end
      end
      if next_locked then
        spawn_pickup("weapon", z.x, z.y, next_locked)
      elseif rand() < 0.5 then
        spawn_pickup("med", z.x, z.y)
      else
        spawn_pickup("ammo", z.x, z.y)
      end
    elseif rand() < 0.25 then
      spawn_pickup(rand() < 0.65 and "ammo" or "med", z.x, z.y)
    end
    update_bottom_hud()
  end
end

local function fire_weapon()
  local wdef = WEAPONS[player.wep]
  if wdef.max_ammo > 0 and player.ammo[player.wep] <= 0 then
    -- Auto fallback to Pistol when out of ammo
    player.wep = 1
    show_banner("OUT OF AMMO - SWITCHED TO PISTOL", 0xFACC15, 1.6)
    update_bottom_hud()
    wdef = WEAPONS[1]
  end

  if wdef.max_ammo > 0 then
    player.ammo[player.wep] = player.ammo[player.wep] - 1
    update_bottom_hud()
  end

  player.fire_cd = wdef.rate
  player.muzzle_t = 0.085
  player.recoil = (player.wep == 2 or player.wep == 4) and 13 or 7
  sfx_shoot(player.wep)
  if player.wep == 2 or player.wep == 4 then luna.gfx.shake(3) end

  local any_hit = false
  for p = 1, wdef.pellets do
    local pang = player.ang + (rand() - 0.5) * wdef.spread
    local rdx = math.cos(pang)
    local rdy = math.sin(pang)
    local best_z = nil
    local best_dist = 999.0

    for i = 1, #zombies do
      local z = zombies[i]
      if not z.dead then
        local vx = z.x - player.x
        local vy = z.y - player.y
        local proj = vx * rdx + vy * rdy
        if proj > 0.2 and proj < best_dist then
          local perp = math.abs(vx * (-rdy) + vy * rdx)
          local hit_rad = z.rad + (wdef.id == 4 and 0.22 or 0.12)
          if perp < hit_rad and has_los(player.x, player.y, z.x, z.y) then
            best_dist = proj
            best_z = z
          end
        end
      end
    end

    if best_z then
      any_hit = true
      local knock = (wdef.id == 2) and 0.22 or ((wdef.id == 4) and 0.30 or 0.06)
      damage_zombie(best_z, wdef.dmg, rdx, rdy, knock)
      spawn_sparks(240, HALF_H, wdef.id == 4 and 0xE879F9 or 0xEF4444, 5)
      if wdef.splash > 0 then
        for j = 1, #zombies do
          local oz = zombies[j]
          if oz ~= best_z and not oz.dead then
            local sdx, sdy = oz.x - best_z.x, oz.y - best_z.y
            if sdx * sdx + sdy * sdy <= wdef.splash * wdef.splash then
              damage_zombie(oz, 35, rdx, rdy, 0.20)
            end
          end
        end
      end
    end
  end

  if any_hit then
    hit_marker = 0.14
    luna.audio.beep(1150, 25, "square", 0.18)
  end
end

-- ==================== LIFECYCLE ====================
function init()
  luna.gfx.set_resolution(480, 320)
  make_hd_sprites()
  build_bottom_ui()
  reset_game()
end

local function move_player(dx, dy)
  local pad = 0.26
  if can_occupy(player.x + dx, player.y, pad) then
    player.x = player.x + dx
  end
  if can_occupy(player.x, player.y + dy, pad) then
    player.y = player.y + dy
  end
end

function update(dt)
  if dt > 0.05 then dt = 0.05 end
  t = t + dt

  if luna.input.just_pressed("home") then
    luna.sys.exit_to_launcher()
    return
  end
  if luna.input.just_pressed("start") then
    if game_over then
      reset_game()
    else
      paused = not paused
      update_bottom_hud()
    end
    return
  end

  update_bgm(dt)
  if paused then return end

  if game_over then
    if luna.input.just_pressed("a") then reset_game() end
    return
  end

  if banner_timer > 0 then banner_timer = banner_timer - dt end
  if hurt_flash > 0 then hurt_flash = hurt_flash - dt end
  if hit_marker > 0 then hit_marker = hit_marker - dt end
  if player.fire_cd > 0 then player.fire_cd = player.fire_cd - dt end
  if player.muzzle_t > 0 then player.muzzle_t = player.muzzle_t - dt end
  if player.recoil > 0 then player.recoil = math.max(0, player.recoil - dt * 42) end

  -- Controls: D-Pad + Dual Analog Sticks + Shoulders
  local lx, ly = luna.input.stick("left")
  local rx, _  = luna.input.stick("right")
  local sprint = luna.input.pressed("x") and 1.45 or 1.0
  local move_spd = 3.2 * sprint
  local turn_spd = 2.5

  local turn = 0
  if luna.input.pressed("left")  then turn = turn - 1 end
  if luna.input.pressed("right") then turn = turn + 1 end
  if math.abs(rx) > 0.15 then turn = turn + rx end
  player.ang = player.ang + turn * turn_spd * dt

  local fwd = 0
  if luna.input.pressed("up")   then fwd = fwd + 1 end
  if luna.input.pressed("down") then fwd = fwd - 1 end
  if math.abs(ly) > 0.15 then fwd = fwd - ly end -- stick up is negative Y

  local strafe = 0
  if luna.input.pressed("l") then strafe = strafe - 1 end
  if luna.input.pressed("r") then strafe = strafe + 1 end
  if math.abs(lx) > 0.15 then strafe = strafe + lx end

  local cos_a = math.cos(player.ang)
  local sin_a = math.sin(player.ang)
  local mx = (cos_a * fwd - sin_a * strafe) * move_spd * dt
  local my = (sin_a * fwd + cos_a * strafe) * move_spd * dt
  if math.abs(mx) > 0.0001 or math.abs(my) > 0.0001 then
    move_player(mx, my)
    player.bob_t = player.bob_t + dt * (9.5 * sprint)
    player.bob_amt = math.min(1.0, player.bob_amt + dt * 6)
  else
    player.bob_amt = math.max(0.0, player.bob_amt - dt * 5)
  end

  -- Cycle weapon with B
  if luna.input.just_pressed("b") then
    local nxt = player.wep
    for _ = 1, 4 do
      nxt = (nxt % 4) + 1
      if player.unlocked[nxt] then
        select_weapon(nxt)
        break
      end
    end
  end

  -- Fire weapon with A
  if luna.input.pressed("a") and player.fire_cd <= 0 then
    fire_weapon()
  end

  -- Pickups check
  for i = #pickups, 1, -1 do
    local p = pickups[i]
    p.bob = p.bob + dt * 4.5
    local dx, dy = p.x - player.x, p.y - player.y
    if dx * dx + dy * dy < 0.55 * 0.55 then
      if p.kind == "weapon" then
        local wid = p.wep_id
        local wdef = WEAPONS[wid]
        local bonus = (wid == 2 and 16) or (wid == 3 and 48) or 12
        player.unlocked[wid] = true
        player.ammo[wid] = math.min(wdef.max_ammo, player.ammo[wid] + bonus)
        player.wep = wid
        show_banner(wdef.name .. " ACQUIRED! (+" .. bonus .. ")", wdef.color, 2.5)
        luna.audio.sfx("powerup")
        luna.ach.unlock("doom_boomstick", "LOCKED & LOADED", "Pick up a Weapon Crate in Luna Doom")
      elseif p.kind == "ammo" then
        for wid = 2, 4 do
          if player.unlocked[wid] then
            local add = (wid == 2 and 8) or (wid == 3 and 24) or 6
            player.ammo[wid] = math.min(WEAPONS[wid].max_ammo, player.ammo[wid] + add)
          end
        end
        show_banner("+AMMO RESUPPLY!", 0x22C55E, 1.8)
        luna.audio.sfx("powerup")
      elseif p.kind == "med" then
        player.hp = math.min(player.max_hp, player.hp + 35)
        show_banner("+35 HEALTH MEDKIT!", 0x22C55E, 1.8)
        luna.audio.sfx("powerup")
      end
      table.remove(pickups, i)
      update_bottom_hud()
    end
  end

  -- Update zombies
  local alive_count = 0
  for i = #zombies, 1, -1 do
    local z = zombies[i]
    if z.dead then
      table.remove(zombies, i)
    else
      alive_count = alive_count + 1
      z.bob = z.bob + dt * (z.spd * 5.0)
      if z.hit_t > 0 then z.hit_t = z.hit_t - dt end
      if z.atk_cd > 0 then z.atk_cd = z.atk_cd - dt end

      local dx = player.x - z.x
      local dy = player.y - z.y
      local dist = math.sqrt(dx * dx + dy * dy)
      if dist > 0.62 then
        local vx = (dx / dist) * z.spd * dt
        local vy = (dy / dist) * z.spd * dt
        -- Simple separation from other zombies
        for j = 1, #zombies do
          local oz = zombies[j]
          if oz ~= z and not oz.dead then
            local sx, sy = z.x - oz.x, z.y - oz.y
            local d2 = sx * sx + sy * sy
            if d2 > 0.0001 and d2 < 0.45 then
              vx = vx + sx * 0.9 * dt
              vy = vy + sy * 0.9 * dt
            end
          end
        end
        local moved = move_zombie(z, vx, vy)
        if not moved then
          -- Blocked by a wall/pillar: steer perpendicular to walk cleanly around corners
          local side = ((i % 2 == 0) and 1 or -1)
          local px = (-dy / dist) * z.spd * dt * side
          local py = ( dx / dist) * z.spd * dt * side
          if not move_zombie(z, px, py) then
            move_zombie(z, -px, -py)
          end
        end
      else
        -- Zombie bite attack!
        if z.atk_cd <= 0 then
          z.atk_cd = 0.85
          player.hp = player.hp - z.dmg
          hurt_flash = 0.25
          luna.gfx.shake(5)
          luna.audio.sfx("hit")
          update_bottom_hud()
          if player.hp <= 0 then
            player.hp = 0
            game_over = true
            luna.audio.sfx("explosion")
            update_bottom_hud()
          end
        end
      end
    end
  end

  -- Wave completion check
  if alive_count == 0 and not game_over then
    wave_delay = wave_delay + dt
    if wave_delay == dt then
      show_banner(string.format("WAVE %d CLEARED!", wave), 0x22C55E, 1.8)
    end
    if wave_delay >= 2.0 then
      wave_delay = 0
      spawn_wave(wave + 1)
      update_bottom_hud()
    end
  end

  -- Particles
  for i = #particles, 1, -1 do
    local p = particles[i]
    p.x = p.x + p.vx * dt
    p.y = p.y + p.vy * dt
    p.vy = p.vy + 180 * dt
    p.life = p.life - dt
    if p.life <= 0 then table.remove(particles, i) end
  end
end


-- ==================== C-ACCELERATED 480x320 HD RENDERER ====================
local function draw_billboards_hd()
  local list = {}
  for i = 1, #pickups do
    local p = pickups[i]
    local dx, dy = p.x - player.x, p.y - player.y
    local sid = (p.kind == "weapon") and SPR_ID.crate or ((p.kind == "ammo") and SPR_ID.ammo or SPR_ID.med)
    list[#list + 1] = {
      d2 = dx * dx + dy * dy, x = p.x, y = p.y,
      sid = sid, scale = 0.56, y_off = 0.30, flash = 0, z = nil,
    }
  end
  for i = 1, #zombies do
    local z = zombies[i]
    if not z.dead then
      local dx, dy = z.x - player.x, z.y - player.y
      local sid = (z.kind == "brute") and SPR_ID.brute or ((z.kind == "runner") and SPR_ID.runner or SPR_ID.shambler)
      local sc  = (z.kind == "brute") and 1.08 or ((z.kind == "runner") and 0.88 or 0.96)
      local yof = (z.kind == "brute") and 0.02 or 0.06
      local fl  = (z.hit_t > 0) and 210 or 0
      list[#list + 1] = {
        d2 = dx * dx + dy * dy, x = z.x, y = z.y,
        sid = sid, scale = sc, y_off = yof, flash = fl, z = z,
      }
    end
  end

  table.sort(list, function(a, b) return a.d2 > b.d2 end)

  local dir_x = math.cos(player.ang)
  local dir_y = math.sin(player.ang)
  local plane_len = math.tan(FOV * 0.5)
  local plane_x = -dir_y * plane_len
  local plane_y =  dir_x * plane_len
  local inv_det = 1.0 / (plane_x * dir_y - dir_x * plane_y)

  for i = 1, #list do
    local o = list[i]
    luna.gfx.raycast_sprite(o.sid, o.x, o.y, player.x, player.y, player.ang, FOV,
                            VIEW_Y0, VIEW_H, o.scale, o.y_off, o.flash)
    -- Crisp floating HP bar above damaged zombies
    if o.z and o.z.hp < o.z.max_hp then
      local dx, dy = o.x - player.x, o.y - player.y
      local tx = inv_det * (dir_y * dx - dir_x * dy)
      local ty = inv_det * (-plane_y * dx + plane_x * dy)
      if ty > 0.35 and ty < 9.0 then
        local sx = math.floor((W * 0.5) * (1.0 + tx / ty))
        local spr_h = math.floor((VIEW_H * 0.96 / ty) * o.scale)
        local by = math.floor(HALF_H - spr_h * 0.5 + (VIEW_H * 0.96 / ty) * o.y_off) - 10
        local bw = math.max(22, math.min(64, math.floor(spr_h * 0.48)))
        if sx > bw and sx < W - bw and by > VIEW_Y0 + 2 and by < H - 10 then
          local frac = math.max(0, o.z.hp / o.z.max_hp)
          luna.gfx.blend_rect(sx - math.floor(bw / 2) - 1, by - 1, bw + 2, 6, 0x050814, 190)
          luna.gfx.fill_rect(sx - math.floor(bw / 2), by, math.floor(bw * frac), 4, 0xFF2A55)
        end
      end
    end
  end
end

-- ==================== HD FIRST-PERSON WEAPON VIEWMODELS (480x320) ====================
local function draw_weapon_viewmodel()
  local bob_x = math.floor(math.sin(player.bob_t) * 10 * player.bob_amt)
  local bob_y = math.floor(math.abs(math.cos(player.bob_t)) * 8 * player.bob_amt)
  local rec_y = math.floor(player.recoil * 2.2)
  local cx = 240 + bob_x
  local by = H + bob_y + rec_y
  local wid = player.wep
  local wdef = WEAPONS[wid]

  -- Layered radial muzzle-flash bloom behind barrel
  if player.muzzle_t > 0 then
    local fy = by - (wid == 2 and 92 or (wid == 4 and 98 or 84))
    local r_out = (wid == 4 and 54 or (wid == 2 and 46 or 30))
    luna.gfx.circle_grad(cx, fy, r_out, wdef.flash, 0x000000, 175)
    luna.gfx.circle_grad(cx, fy, math.floor(r_out * 0.55), 0xFFFFFF, wdef.flash, 235)
  end

  if wid == 1 then
    -- TACTICAL PISTOL (shaded brushed steel slide + ergonomic grip + tritium sights)
    luna.gfx.vgrad(cx - 18, by - 36, 36, 36, 0x1E293B, 0x0F172A) -- grip
    luna.gfx.fill_rect(cx - 14, by - 30, 28, 22, 0x0B1120)
    luna.gfx.vgrad(cx - 15, by - 80, 30, 50, 0x64748B, 0x334155) -- slide
    luna.gfx.vgrad(cx - 11, by - 78, 22, 16, 0xCBD5E1, 0x64748B) -- top specular
    luna.gfx.fill_rect(cx - 13, by - 58, 26, 3, 0x0F172A)        -- slide serration
    luna.gfx.fill_rect(cx - 13, by - 52, 26, 3, 0x0F172A)
    luna.gfx.fill_rect(cx - 6,  by - 85, 12, 6, 0x1E293B)        -- rear sight
    luna.gfx.fill_rect(cx - 3,  by - 84, 6,  4, 0x3DF5FF)        -- glowing tritium dot
    luna.gfx.rect(cx - 15, by - 80, 30, 50, 0x0F172A)
  elseif wid == 2 then
    -- COMBAT SHOTGUN (twin-barrel steel + walnut stock + brass receiver)
    luna.gfx.vgrad(cx - 26, by - 88, 22, 56, 0x64748B, 0x1E293B) -- left barrel
    luna.gfx.vgrad(cx + 4,  by - 88, 22, 56, 0x64748B, 0x1E293B) -- right barrel
    luna.gfx.vgrad(cx - 21, by - 85, 10, 48, 0xE2E8F0, 0x475569) -- left specular
    luna.gfx.vgrad(cx + 9,  by - 85, 10, 48, 0xE2E8F0, 0x475569) -- right specular
    luna.gfx.fill_rect(cx - 26, by - 88, 22, 4, 0x0F172A)        -- left bore rim
    luna.gfx.fill_rect(cx + 4,  by - 88, 22, 4, 0x0F172A)        -- right bore rim
    luna.gfx.fill_rect(cx - 4,  by - 92, 8,  6, 0xFACC15)        -- gold bead sight
    luna.gfx.vgrad(cx - 30, by - 38, 60, 38, 0xB45309, 0x451A03) -- walnut stock
    luna.gfx.vgrad(cx - 22, by - 32, 44, 16, 0xFACC15, 0xA16207) -- brass receiver
    luna.gfx.rect(cx - 30, by - 38, 60, 38, 0x291103)
  elseif wid == 3 then
    -- PULSE RIFLE (sci-fi alloy shroud + dual glowing cyan magnetic rails)
    luna.gfx.vgrad(cx - 32, by - 72, 64, 72, 0x334155, 0x0F172A) -- main chassis
    luna.gfx.vgrad(cx - 20, by - 92, 40, 26, 0x475569, 0x1E293B) -- barrel shroud
    luna.gfx.vgrad(cx - 8,  by - 88, 16, 60, 0xA5F3FC, 0x0284C7) -- central energy rail
    luna.gfx.blend_rect(cx - 12, by - 88, 24, 58, 0x3DF5FF, 60)  -- rail glow
    luna.gfx.fill_rect(cx - 26, by - 54, 8, 30, 0x3DF5FF)        -- left capacitor
    luna.gfx.fill_rect(cx + 18, by - 54, 8, 30, 0x3DF5FF)        -- right capacitor
    for k = 0, 3 do
      luna.gfx.fill_rect(cx - 18, by - 82 + k * 8, 8, 3, 0x0F172A)
      luna.gfx.fill_rect(cx + 10, by - 82 + k * 8, 8, 3, 0x0F172A)
    end
    luna.gfx.rect(cx - 32, by - 72, 64, 72, 0x0284C7)
  else
    -- PLASMA CANNON (heavy violet BFG with pulsing radial plasma reactor core)
    luna.gfx.vgrad(cx - 48, by - 68, 96, 68, 0x334155, 0x0F172A) -- heavy hull
    luna.gfx.vgrad(cx - 34, by - 94, 68, 30, 0x6D28D9, 0x2E1065) -- accelerator muzzle
    luna.gfx.fill_rect(cx - 44, by - 60, 12, 44, 0x1E1B4B)
    luna.gfx.fill_rect(cx + 32, by - 60, 12, 44, 0x1E1B4B)
    local pulse = 18 + math.floor(math.sin(t * 9) * 3)
    luna.gfx.circle_grad(cx, by - 54, pulse + 10, 0xEC4899, 0x1E1B4B, 140)
    luna.gfx.circle_grad(cx, by - 54, pulse,      0xFFFFFF, 0xEC4899, 255)
    luna.gfx.rect(cx - 48, by - 68, 96, 68, 0xA855F7)
  end

  -- Crisp HD Center Crosshair + Hit-Marker
  local ccol = (hit_marker > 0) and 0xFF2A55 or 0x3DF5FF
  luna.gfx.fill_rect(230, HALF_H, 7, 2, ccol)
  luna.gfx.fill_rect(244, HALF_H, 7, 2, ccol)
  luna.gfx.fill_rect(240, HALF_H - 9, 2, 7, ccol)
  luna.gfx.fill_rect(240, HALF_H + 4, 2, 7, ccol)
  luna.gfx.fill_rect(240, HALF_H, 2, 2, 0xFFFFFF)
  if hit_marker > 0 then
    luna.gfx.line(231, HALF_H - 9, 237, HALF_H - 3, 0xFACC15)
    luna.gfx.line(250, HALF_H - 9, 244, HALF_H - 3, 0xFACC15)
    luna.gfx.line(231, HALF_H + 10, 237, HALF_H + 4, 0xFACC15)
    luna.gfx.line(250, HALF_H + 10, 244, HALF_H + 4, 0xFACC15)
  end
end

-- ==================== TOP-RIGHT HD MINI-RADAR & GLASS HUD ====================
local function draw_miniradar()
  local rx, ry, rs = 396, 34, 76
  luna.gfx.blend_rect(rx, ry, rs, rs, 0x050814, 195)
  luna.gfx.rect(rx, ry, rs, rs, 0x3DF5FF)
  local ox, oy = rx + 6, ry + 6
  for y = 1, MAP_H do
    for x = 1, MAP_W do
      local c = MAP[y][x]
      if c ~= 0 then
        local wc = (c == 2 and 0x78716C) or (c == 3 and 0x7F1D1D) or (c == 4 and 0x0369A1) or 0x334155
        luna.gfx.fill_rect(ox + (x - 1) * 4, oy + (y - 1) * 4, 4, 4, wc)
      end
    end
  end
  for i = 1, #pickups do
    local p = pickups[i]
    luna.gfx.fill_rect(ox + math.floor(p.x * 4) - 1, oy + math.floor(p.y * 4) - 1, 3, 3, 0xFACC15)
  end
  for i = 1, #zombies do
    local z = zombies[i]
    if not z.dead then
      luna.gfx.fill_rect(ox + math.floor(z.x * 4) - 1, oy + math.floor(z.y * 4) - 1, 4, 4, 0xFF2A55)
    end
  end
  local px = ox + math.floor(player.x * 4)
  local py = oy + math.floor(player.y * 4)
  luna.gfx.line(px, py, px + math.floor(math.cos(player.ang - 0.5) * 11), py + math.floor(math.sin(player.ang - 0.5) * 11), 0x0EA5E9)
  luna.gfx.line(px, py, px + math.floor(math.cos(player.ang + 0.5) * 11), py + math.floor(math.sin(player.ang + 0.5) * 11), 0x0EA5E9)
  luna.gfx.fill_circle(px, py, 2, 0x3DF5FF)
end

local function draw_top_hud()
  luna.gfx.vgrad(0, 0, W, VIEW_Y0, 0x11182E, 0x080C18)
  luna.gfx.fill_rect(0, VIEW_Y0 - 2, W, 2, 0xEF4444)

  -- HP Bar + value
  local hp_col = player.hp > 50 and 0x22C55E or (player.hp > 25 and 0xFACC15 or 0xFF2A55)
  luna.gfx.text("HP", 10, 9, 0x94A3B8, 1)
  luna.gfx.rrect(28, 7, 74, 12, 3, 0x1E293B)
  local hp_w = math.floor(70 * math.max(0, player.hp) / 100)
  if hp_w > 0 then luna.gfx.rrect(30, 9, hp_w, 8, 2, hp_col) end
  luna.gfx.text(tostring(math.floor(player.hp)), 108, 9, hp_col, 1)

  -- Active Weapon Badge
  local wdef = WEAPONS[player.wep]
  local atxt = (wdef.max_ammo < 0) and "INF" or tostring(player.ammo[player.wep])
  luna.gfx.rrect(148, 5, 162, 16, 4, 0x162038)
  luna.gfx.rect(148, 5, 162, 16, wdef.color)
  luna.gfx.text(wdef.name .. "  AMMO:" .. atxt, 156, 9, wdef.color, 1)

  -- Wave & Kills
  luna.gfx.text(string.format("WAVE %d   KILLS %d", wave, kills), 326, 9, 0x3DF5FF, 1)

  -- Floating notification banner
  if banner_timer > 0 then
    luna.gfx.blend_rect(22, 36, 358, 26, 0x050814, 215)
    luna.gfx.rect(22, 36, 358, 26, banner_col)
    luna.gfx.text(banner_txt, 32, 45, banner_col, 1)
  end

  -- Soft translucent red hurt vignette
  if hurt_flash > 0 then
    local a = math.min(150, math.floor(hurt_flash * 420))
    luna.gfx.blend_rect(0, VIEW_Y0, W, 14, 0xFF1E42, a)
    luna.gfx.blend_rect(0, H - 14, W, 14, 0xFF1E42, a)
    luna.gfx.blend_rect(0, VIEW_Y0, 14, VIEW_H, 0xFF1E42, a)
    luna.gfx.blend_rect(W - 14, VIEW_Y0, 14, VIEW_H, 0xFF1E42, a)
  end

  if paused then
    luna.gfx.blend_rect(120, 118, 240, 82, 0x050814, 225)
    luna.gfx.rect(120, 118, 240, 82, 0x3DF5FF)
    luna.gfx.text("PAUSED", 204, 134, 0x3DF5FF, 2)
    luna.gfx.text("PRESS START TO RESUME", 176, 168, 0xE2E8F0, 1)
  elseif game_over then
    luna.gfx.blend_rect(96, 100, 288, 116, 0x050814, 232)
    luna.gfx.rect(96, 100, 288, 116, 0xEF4444)
    luna.gfx.text("YOU DIED!", 186, 118, 0xEF4444, 2)
    luna.gfx.text(string.format("WAVE %d  |  KILLS %d", wave, kills), 174, 154, 0xFACC15, 1)
    luna.gfx.text("PRESS [A] TO RETRY", 186, 182, 0x3DF5FF, 1)
  end
end

function draw()
  luna.gfx.screen("top")

  local mlight = (player.muzzle_t > 0) and (player.muzzle_t / 0.085) or 0.0
  luna.gfx.raycast_world(MAP, MAP_W, MAP_H, player.x, player.y, player.ang, FOV,
                         VIEW_Y0, VIEW_H, mlight)

  draw_billboards_hd()

  -- Sparks / blood particles
  for i = 1, #particles do
    local p = particles[i]
    luna.gfx.fill_rect(math.floor(p.x), math.floor(p.y), 4, 4, p.col)
  end

  draw_weapon_viewmodel()
  draw_miniradar()
  draw_top_hud()
end
