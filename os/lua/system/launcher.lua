-- LunaOS v0.2 — 100% Lua Console Home Screen
-- Top screen (240x160 2x -> 480x320): luna.gfx real-time canvas + status bar
-- Bottom screen (320x240): luna.ui real LVGL v9 5-tab touchscreen hub

local tabs = { "home", "store", "trophies", "tester", "settings" }
local tab_meta = {
  home     = { label = "HOME",     x = 4,   w = 50 },
  store    = { label = "STORE",    x = 57,  w = 54 },
  trophies = { label = "TROPHIES", x = 114, w = 72 },
  tester   = { label = "TESTER",   x = 189, w = 56 },
  settings = { label = "SETTINGS", x = 248, w = 68 },
}

local store_catalog = {
  { id = "pixel_racer", title = "PIXEL RACER",  genre = "Racing",    size = "38 KB", price = "FREE",  paid = false },
  { id = "dungeon_bit", title = "DUNGEON BIT",  genre = "Roguelike", size = "54 KB", price = "$1.99", paid = true  },
  { id = "synth_beat",  title = "SYNTH BEAT",   genre = "Rhythm",    size = "41 KB", price = "FREE",  paid = false },
  { id = "moon_chess",  title = "MOON CHESS",   genre = "Board",     size = "29 KB", price = "$0.99", paid = true  },
}

local active_tab = "home"
local selected_game = 1 -- 1 = luna_obby, 2 = luna_doom, 3 = lunar_drifter
local trophy_page = 1   -- 1 = Luna Obby, 2 = Luna Doom, 3 = Lunar Drifter
local t = 0
local stars = {}

-- Top-screen preview sprites
local spr = {}

-- Store & OTA animation state
local dl_active = false
local dl_progress = 0
local dl_title = ""
local ota_checking = false
local ota_progress = 0
local ota_status = "Up to Date (Wi-Fi OTA Ready)"

-- Dynamic LVGL widget handles
local tester_touch_lbl = -1
local tester_lid_lbl = -1
local vol_lbl = -1
local bri_lbl = -1
local wifi_btn = -1
local ota_lbl = -1
local store_bar = -1
local store_lbl = -1
local home_list = -1        -- scrollable HOME game list container
local home_cards = {}       -- card panel ids (one per installed game)
local home_scroll_y = 0     -- preserved list scroll offset across rebuilds
local home_scroll_anim = false
local stick_nav = 0         -- left-stick vertical nav latch (-1 up, 0 idle, 1 down)

local function init_stars()
  stars = {}
  local seed = 42
  local function rand()
    seed = (seed * 1103515245 + 12345) % 2147483648
    return seed / 2147483648
  end
  for i = 1, 52 do
    stars[i] = {
      x = rand() * 240,
      y = 16 + rand() * 144,
      spd = 10 + rand() * 26,
      col = (i % 5 == 0) and 0x3DF5FF or ((i % 3 == 0) and 0x8B5CF6 or 0x64748B)
    }
  end
end

local function make_sprites()
  -- Lunar Drifter starfighter (12x8)
  spr.ship = luna.gfx.sprite_new(12, 8, {
    [1] = 0x3DF5FF, [2] = 0xFFFFFF, [3] = 0x8B5CF6, [4] = 0xEC4899
  },
    "..11........" ..
    "..1111......" ..
    "44112211...." ..
    "44312221111." ..
    "44312221111." ..
    "44112211...." ..
    "..1111......" ..
    "..11........"
  )

  -- Lunar Drifter drone (10x8)
  spr.drone = luna.gfx.sprite_new(10, 8, {
    [1] = 0xFF4D6D, [2] = 0xFACC15, [3] = 0x7C3AED
  },
    "..111111.." ..
    ".11333311." ..
    "1132222311" ..
    "1321111231" ..
    "1321111231" ..
    "1132222311" ..
    ".11333311." ..
    "..11..11.."
  )

  -- Luna Obby Runner (12x14)
  local pal_obby = {
    [1] = 0x3DF5FF, [2] = 0x0EA5E9, [3] = 0x1E293B,
    [4] = 0xFEF08A, [5] = 0xFFE4C4, [6] = 0xEC4899, [7] = 0xFFFFFF
  }
  spr.obby_jump = luna.gfx.sprite_new(12, 14, pal_obby,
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

local select_home_game -- forward declaration
local build_bottom_ui -- forward declaration

-- Select a game on HOME, preserving the list scroll offset and scrolling the card into view
select_home_game = function(idx, anim)
  if home_list >= 0 then home_scroll_y = luna.ui.get_scroll_y(home_list) end
  selected_game = idx
  home_scroll_anim = anim and true or false
  build_bottom_ui()
end

local function switch_tab(id)
  if id == "games" then id = "home" end
  if active_tab ~= id then
    active_tab = id
    build_bottom_ui()
  end
end

build_bottom_ui = function()
  luna.ui.clear("bottom")
  luna.ui.set_bg(0x0B1026, "bottom")
  tester_touch_lbl = -1
  tester_lid_lbl = -1
  vol_lbl = -1
  bri_lbl = -1
  wifi_btn = -1
  ota_lbl = -1
  store_bar = -1
  store_lbl = -1
  home_list = -1
  home_cards = {}

  -- 5-Tab Top Navigation Bar (fits cleanly across 320px)
  for _, id in ipairs(tabs) do
    local m = tab_meta[id]
    local is_act = (id == active_tab)
    luna.ui.button({
      screen = "bottom",
      text = m.label,
      x = m.x, y = 6, w = m.w, h = 26,
      bg = is_act and 0x3DF5FF or 0x162044,
      text_color = is_act and 0x0B1026 or 0x94A3B8,
      radius = 6,
      on_click = function()
        if active_tab ~= id then
          luna.audio.sfx("click")
          active_tab = id
          build_bottom_ui()
        end
      end
    })
  end

  if active_tab == "home" then
    local games = luna.sys.list_games()
    local accents = { 0x22C55E, 0xFF5A36, 0xEC4899 }
    local short_genre = { "Parkour 8-Stage", "3D Zombie FPS", "Space Arcade" }

    -- Vertical scrollable list between the tab bar (ends y=32) and the footer (starts y=198)
    local LIST_X, LIST_Y, LIST_W, LIST_H = 6, 36, 308, 159
    local CARD_X, CARD_W, CARD_H, CARD_GAP, CARD_PAD = 2, 296, 50, 6, 3
    home_list = luna.ui.panel({
      screen = "bottom", x = LIST_X, y = LIST_Y, w = LIST_W, h = LIST_H,
      bg = 0x0B1026, border = 0x0B1026, border_w = 0, radius = 6,
      scrollable = true
    })
    home_cards = {}

    for idx, g in ipairs(games) do
      local is_sel = (idx == selected_game)
      local cy = CARD_PAD + (idx - 1) * (CARD_H + CARD_GAP)
      local accent = accents[idx] or 0x3DF5FF
      local card = luna.ui.panel({
        parent = home_list,
        screen = "bottom", x = CARD_X, y = cy, w = CARD_W, h = CARD_H,
        bg = is_sel and 0x18254D or 0x111833,
        border = is_sel and accent or 0x26335E,
        border_w = is_sel and 2 or 1,
        radius = 8,
        on_click = function()
          if selected_game ~= idx then
            luna.audio.sfx("click")
            select_home_game(idx, false)
          end
        end
      })
      home_cards[idx] = card

      -- Colored left accent stripe (bright + wide when selected)
      luna.ui.panel({
        parent = card, x = 5, y = is_sel and 6 or 9, w = is_sel and 5 or 4, h = is_sel and 34 or 28,
        bg = accent, border = accent, border_w = 0, radius = 2
      })

      luna.ui.label({ parent = card, text = g.title, x = 18, y = 5,
                      color = is_sel and 0xFFFFFF or accent, font_size = 14 })
      luna.ui.label({ parent = card, text = short_genre[idx] or g.genre, x = 18, y = 27,
                      color = 0x94A3B8, font_size = 12 })

      if is_sel then
        luna.ui.button({
          parent = card,
          text = "PLAY NOW",
          x = CARD_W - 114, y = 8, w = 100, h = 30,
          bg = accent,
          text_color = 0x0B1026,
          radius = 6,
          on_click = function()
            luna.audio.sfx("powerup")
            luna.sys.launch_game(g.id)
          end
        })
      else
        luna.ui.button({
          parent = card, text = "VIEW", x = CARD_W - 130, y = 9, w = 52, h = 28,
          bg = 0x1E293B, text_color = 0xE2E8F0, radius = 6,
          on_click = function()
            luna.audio.sfx("click")
            select_home_game(idx, false)
          end
        })
        luna.ui.button({
          parent = card, text = "PLAY", x = CARD_W - 72, y = 9, w = 58, h = 28,
          bg = accent, text_color = 0x0B1026, radius = 6,
          on_click = function()
            luna.audio.sfx("powerup")
            luna.sys.launch_game(g.id)
          end
        })
      end
    end

    -- Keep the scroll position across rebuilds, then glide to the selected card
    if home_scroll_y > 0 then luna.ui.scroll_to_y(home_list, home_scroll_y, false) end
    if home_cards[selected_game] then
      -- Card-aligned scrolling: never leave a sliver of a card under the tab bar.
      -- Games 1-2 -> top of list; later games -> previous card aligned to the top,
      -- so the selected card sits second with its neighbours visible above/below.
      local target = 0
      if selected_game >= 3 then target = (selected_game - 2) * (CARD_H + CARD_GAP) end
      luna.ui.scroll_to_y(home_list, target, home_scroll_anim)
    end
    home_scroll_anim = false

    -- Bottom Quick Footer Bar
    local foot = luna.ui.panel({
      screen = "bottom", x = 8, y = 198, w = 304, h = 34,
      bg = 0x111833, border = 0x26335E, border_w = 1, radius = 8
    })
    luna.ui.label({ parent = foot, text = string.format("%d Installed  |  SPIFFS 1.9MB", #games), x = 10, y = 9, color = 0x94A3B8, font_size = 12 })

    luna.ui.button({
      screen = "bottom", text = "STORE", x = 184, y = 201, w = 60, h = 28,
      bg = 0x8B5CF6, text_color = 0xFFFFFF, radius = 6,
      on_click = function()
        luna.audio.sfx("click")
        active_tab = "store"
        build_bottom_ui()
      end
    })
    luna.ui.button({
      screen = "bottom", text = "UPDATE", x = 248, y = 201, w = 60, h = 28,
      bg = 0x162044, text_color = 0x3DF5FF, radius = 6,
      on_click = function()
        luna.audio.sfx("click")
        active_tab = "settings"
        build_bottom_ui()
      end
    })

  elseif active_tab == "store" then
    for i, item in ipairs(store_catalog) do
      local ry = 38 + (i - 1) * 40
      local row = luna.ui.panel({
        screen = "bottom", x = 8, y = ry, w = 304, h = 36,
        bg = 0x131B3A, border = 0x26335E, border_w = 1, radius = 8
      })
      luna.ui.label({ parent = row, text = item.title, x = 10, y = 4, color = 0xFFFFFF, font_size = 14 })
      luna.ui.label({ parent = row, text = item.genre .. "  •  " .. item.size, x = 10, y = 20, color = 0x94A3B8, font_size = 12 })

      -- Price / FREE badge
      luna.ui.label({
        parent = row,
        text = item.price,
        x = 186, y = 10,
        color = item.paid and 0xFACC15 or 0x22C55E,
        font_size = 14
      })

      luna.ui.button({
        screen = "bottom",
        text = item.paid and "BUY" or "GET",
        x = 248, y = ry + 5, w = 58, h = 26,
        bg = item.paid and 0xFACC15 or 0x22C55E,
        text_color = 0x0B1026,
        radius = 6,
        on_click = function()
          luna.audio.sfx("powerup")
          dl_active = true
          dl_progress = 0
          dl_title = item.title
          if store_lbl >= 0 then
            luna.ui.set_text(store_lbl, "Downloading " .. item.title .. "...")
          end
          luna.ui.toast("LUNA STORE OTA", "Coming soon! Sideload .luna via USB-C today.", 0x8B5CF6)
        end
      })
    end

    -- Download / OTA status footer
    local sfoot = luna.ui.panel({
      screen = "bottom", x = 8, y = 200, w = 304, h = 34,
      bg = 0x111833, border = 0x8B5CF6, border_w = 1, radius = 8
    })
    store_lbl = luna.ui.label({
      parent = sfoot,
      text = dl_active and ("Downloading " .. dl_title .. "...") or "Wi-Fi OTA Preview  |  USB-C Sideload OK",
      x = 10, y = 4, color = 0x3DF5FF, font_size = 12
    })
    store_bar = luna.ui.bar({
      parent = sfoot, x = 10, y = 20, w = 282, h = 7,
      min = 0, max = 100, value = math.floor(dl_progress),
      color = 0x3DF5FF, bg = 0x1E293B
    })

  elseif active_tab == "trophies" then
    local list = luna.ach.list()
    local unl = 0
    for _, a in ipairs(list) do if a.unlocked then unl = unl + 1 end end

    -- Overall summary bar
    local sum = luna.ui.panel({
      screen = "bottom", x = 8, y = 38, w = 304, h = 28,
      bg = 0x131B3A, border = 0xFACC15, border_w = 1, radius = 6
    })
    luna.ui.label({ parent = sum, text = string.format("TROPHIES: %d / %d", unl, #list), x = 10, y = 6, color = 0xFACC15, font_size = 12 })
    luna.ui.bar({
      parent = sum, x = 136, y = 9, w = 156, h = 10,
      min = 0, max = math.max(1, #list), value = unl,
      color = 0xFACC15, bg = 0x1E293B
    })

    -- Filter 4 trophies per game (1 = Luna Obby, 2 = Luna Doom, 3 = Lunar Drifter)
    local page_list = {}
    for _, a in ipairs(list) do
      local is_obby = (string.sub(a.id, 1, 5) == "obby_")
      local is_doom = (string.sub(a.id, 1, 5) == "doom_")
      if (trophy_page == 1 and is_obby) or
         (trophy_page == 2 and is_doom) or
         (trophy_page == 3 and not is_obby and not is_doom) then
        page_list[#page_list + 1] = a
      end
    end
    for slot = 0, 3 do
      local a = page_list[slot + 1]
      if a then
        local ry = 70 + slot * 32
        local row = luna.ui.panel({
          screen = "bottom", x = 8, y = ry, w = 304, h = 28,
          bg = a.unlocked and 0x18264A or 0x111833,
          border = a.unlocked and 0xFACC15 or 0x26335E,
          border_w = 1, radius = 6
        })
        luna.ui.label({
          parent = row,
          text = (a.unlocked and "[*] " or "[ ] ") .. a.title,
          x = 8, y = 6,
          color = a.unlocked and 0xFACC15 or 0x94A3B8,
          font_size = 12
        })
        luna.ui.label({
          parent = row,
          text = a.unlocked and "UNLOCKED" or string.format("%d/%d", a.cur, a.max),
          x = 232, y = 6,
          color = a.unlocked and 0x22C55E or 0x64748B,
          font_size = 12
        })
      end
    end

    -- 3-Game filter toggle buttons
    local tbtns = {
      { p = 1, txt = "OBBY",  x = 8,   col = 0x22C55E, tc = 0x0B1026 },
      { p = 2, txt = "DOOM",  x = 111, col = 0xEF4444, tc = 0xFFFFFF },
      { p = 3, txt = "DRIFT", x = 214, col = 0xEC4899, tc = 0xFFFFFF },
    }
    for _, tb in ipairs(tbtns) do
      local pg = tb.p
      luna.ui.button({
        screen = "bottom", text = tb.txt, x = tb.x, y = 202, w = 98, h = 30,
        bg = (trophy_page == pg) and tb.col or 0x162044,
        text_color = (trophy_page == pg) and tb.tc or 0x94A3B8,
        radius = 6,
        on_click = function()
          luna.audio.sfx("click")
          trophy_page = pg
          build_bottom_ui()
        end
      })
    end

  elseif active_tab == "tester" then
    local pad = luna.ui.panel({
      screen = "bottom", x = 8, y = 38, w = 304, h = 136,
      bg = 0x131B3A, border = 0x8B5CF6, border_w = 2, radius = 10
    })
    luna.ui.label({ parent = pad, text = "HARDWARE & CONTROLS TESTER", x = 12, y = 8, color = 0x3DF5FF, font_size = 14 })
    luna.ui.label({ parent = pad, text = "Move sticks & press buttons to verify", x = 12, y = 28, color = 0x94A3B8, font_size = 12 })
    luna.ui.label({ parent = pad, text = "live telemetry on the top display.", x = 12, y = 44, color = 0x94A3B8, font_size = 12 })
    tester_touch_lbl = luna.ui.label({ parent = pad, text = "TOUCH: idle (tap anywhere)", x = 12, y = 74, color = 0xFACC15, font_size = 14 })
    tester_lid_lbl   = luna.ui.label({ parent = pad, text = "HALL LID SENSOR: OPEN", x = 12, y = 100, color = 0x22C55E, font_size = 12 })

    luna.ui.button({
      screen = "bottom", text = "TEST AUDIO SFX", x = 8, y = 184, w = 148, h = 44,
      bg = 0xEC4899, text_color = 0xFFFFFF, radius = 8,
      on_click = function()
        luna.audio.sfx("achievement")
        luna.ui.toast("AUDIO TEST", "4-Channel I2S Synth OK", 0xEC4899)
      end
    })
    luna.ui.button({
      screen = "bottom", text = "BACK TO HOME", x = 164, y = 184, w = 148, h = 44,
      bg = 0x162044, text_color = 0x3DF5FF, radius = 8,
      on_click = function()
        luna.audio.sfx("click")
        active_tab = "home"
        build_bottom_ui()
      end
    })

  elseif active_tab == "settings" then
    local vol = luna.audio.get_volume()
    local bri = luna.sys.get_brightness()
    local wifi_on = luna.sys.wifi()

    -- Sliders panel
    local sp = luna.ui.panel({
      screen = "bottom", x = 8, y = 38, w = 304, h = 82,
      bg = 0x131B3A, border = 0x26335E, border_w = 1, radius = 8
    })
    vol_lbl = luna.ui.label({ parent = sp, text = string.format("Audio Volume: %d%%", vol), x = 12, y = 6, color = 0xE2E8F0, font_size = 12 })
    luna.ui.slider({
      parent = sp, x = 12, y = 24, w = 278, h = 10,
      min = 0, max = 100, value = vol,
      on_change = function(v)
        luna.audio.set_volume(v)
        if vol_lbl >= 0 then luna.ui.set_text(vol_lbl, string.format("Audio Volume: %d%%", v)) end
      end
    })
    bri_lbl = luna.ui.label({ parent = sp, text = string.format("Backlight: %d%%", bri), x = 12, y = 44, color = 0xE2E8F0, font_size = 12 })
    luna.ui.slider({
      parent = sp, x = 12, y = 62, w = 278, h = 10,
      min = 10, max = 100, value = bri,
      on_change = function(v)
        luna.sys.set_brightness(v)
        if bri_lbl >= 0 then luna.ui.set_text(bri_lbl, string.format("Backlight: %d%%", v)) end
      end
    })

    -- Wi-Fi Toggle & Check OS Update buttons
    wifi_btn = luna.ui.button({
      screen = "bottom",
      text = wifi_on and "Wi-Fi: ON (Home)" or "Wi-Fi: OFF",
      x = 8, y = 126, w = 148, h = 34,
      bg = wifi_on and 0x22C55E or 0x334155,
      text_color = wifi_on and 0x0B1026 or 0xE2E8F0,
      radius = 8,
      on_click = function()
        luna.audio.sfx("click")
        local nw = not luna.sys.wifi()
        luna.sys.set_wifi(nw)
        build_bottom_ui()
        luna.ui.toast("WI-FI RADIO", nw and "Connected to HomeNet (2.4 GHz)" or "Wi-Fi radio turned OFF", nw and 0x22C55E or 0x94A3B8)
      end
    })

    luna.ui.button({
      screen = "bottom",
      text = "CHECK OS UPDATE",
      x = 164, y = 126, w = 148, h = 34,
      bg = 0x3DF5FF, text_color = 0x0B1026, radius = 8,
      on_click = function()
        luna.audio.sfx("powerup")
        if not luna.sys.wifi() then
          ota_status = "Enable Wi-Fi to check OTA"
          if ota_lbl >= 0 then luna.ui.set_text(ota_lbl, "OTA: " .. ota_status) end
          luna.ui.toast("OTA UPDATE", "Turn on Wi-Fi to check for updates.", 0xFF4D6D)
        else
          ota_checking = true
          ota_progress = 0
          ota_status = "Checking OTA server..."
          if ota_lbl >= 0 then luna.ui.set_text(ota_lbl, "OTA: Checking...") end
        end
      end
    })

    -- Device & Firmware Info Card
    local info = luna.ui.panel({
      screen = "bottom", x = 8, y = 166, w = 304, h = 66,
      bg = 0x111833, border = 0x3DF5FF, border_w = 1, radius = 8
    })
    luna.ui.label({ parent = info, text = "ESP32-S3-N16R8  |  LunaOS v0.2", x = 10, y = 6, color = 0x3DF5FF, font_size = 12 })
    luna.ui.label({ parent = info, text = "FreeRTOS SMP  •  LVGL v9.2  •  Lua 5.4", x = 10, y = 24, color = 0x94A3B8, font_size = 12 })
    ota_lbl = luna.ui.label({ parent = info, text = "OTA: " .. ota_status, x = 10, y = 42, color = 0x22C55E, font_size = 12 })
  end
end

function init()
  init_stars()
  make_sprites()

  local bt = luna.sys.boot_tab()
  if bt == "games" then bt = "home" end
  if tab_meta[bt] then active_tab = bt end
  build_bottom_ui()
end

function update(dt)
  t = t + dt
  for i = 1, #stars do
    local s = stars[i]
    s.x = s.x - s.spd * dt
    if s.x < 0 then s.x = 240 end
  end

  -- Shoulder L/R switches between all 5 tabs
  if luna.input.just_pressed("r") then
    luna.audio.sfx("click")
    for i, id in ipairs(tabs) do
      if id == active_tab then
        active_tab = tabs[(i % #tabs) + 1]
        build_bottom_ui()
        break
      end
    end
  elseif luna.input.just_pressed("l") then
    luna.audio.sfx("click")
    for i, id in ipairs(tabs) do
      if id == active_tab then
        active_tab = tabs[((i - 2) % #tabs) + 1]
        build_bottom_ui()
        break
      end
    end
  end

  -- Home tab vertical list: D-Pad / Left Stick Up & Down selection, A/Start launch
  if active_tab == "home" then
    local games = luna.sys.list_games()
    local n = #games
    local _, ly = luna.input.stick("left")
    local stick_dir = 0
    if ly > 0.6 then stick_dir = 1 elseif ly < -0.6 then stick_dir = -1
    elseif math.abs(ly) < 0.3 then stick_nav = 0 end
    local stick_step = 0
    if stick_dir ~= 0 and stick_dir ~= stick_nav then
      stick_nav = stick_dir
      stick_step = stick_dir
    end

    if n > 0 and (luna.input.just_pressed("down") or stick_step == 1) then
      luna.audio.sfx("click")
      select_home_game((selected_game % n) + 1, true)
    elseif n > 0 and (luna.input.just_pressed("up") or stick_step == -1) then
      luna.audio.sfx("click")
      select_home_game(((selected_game - 2) % n) + 1, true)
    elseif luna.input.just_pressed("a") or luna.input.just_pressed("start") then
      local g = games[selected_game]
      if g then
        luna.audio.sfx("powerup")
        luna.sys.launch_game(g.id)
      end
    end
  end

  -- Store download bar animation
  if dl_active then
    dl_progress = dl_progress + dt * 55
    if dl_progress >= 100 then
      dl_progress = 100
      dl_active = false
      if store_lbl >= 0 then
        luna.ui.set_text(store_lbl, "Store Preview: Sideload .luna via USB-C")
      end
    end
    if store_bar >= 0 then luna.ui.set_value(store_bar, math.floor(dl_progress)) end
  end

  -- OTA update check animation
  if ota_checking then
    ota_progress = ota_progress + dt * 80
    if ota_progress >= 100 then
      ota_checking = false
      ota_status = "LunaOS v0.2 is up to date"
      if ota_lbl >= 0 then luna.ui.set_text(ota_lbl, "OTA: " .. ota_status) end
      luna.ui.toast("OS UPDATE", "LunaOS v0.2 is up to date (Wi-Fi OTA Ready)", 0x22C55E)
    end
  end

  -- Live Tester tab labels
  if active_tab == "tester" then
    local tp, tx, ty = luna.input.touch()
    if tester_touch_lbl >= 0 then
      if tp then
        luna.ui.set_text(tester_touch_lbl, string.format("TOUCH: X=%d  Y=%d", tx, ty))
      else
        luna.ui.set_text(tester_touch_lbl, "TOUCH: idle (tap anywhere)")
      end
    end
    if tester_lid_lbl >= 0 then
      local open = luna.input.lid_open()
      luna.ui.set_text(tester_lid_lbl, open and "HALL LID SENSOR: OPEN" or "HALL LID SENSOR: CLOSED (SLEEP)")
    end
  end
end

local function draw_status_bar()
  luna.gfx.fill_rect(0, 0, 240, 15, 0x0F1733)
  luna.gfx.fill_rect(0, 15, 240, 1, 0x1E3A5F)
  luna.gfx.text("LUNACADE", 6, 4, 0x3DF5FF, 1)
  luna.gfx.text("v0.2", 58, 4, 0x8B5CF6, 1)

  -- Live Wi-Fi signal bars
  local wifi_on = luna.sys.wifi()
  local wx = 148
  local wcol = wifi_on and 0x22C55E or 0x475569
  luna.gfx.fill_rect(wx,      9, 2, 3, wcol)
  luna.gfx.fill_rect(wx + 3,  6, 2, 6, wcol)
  luna.gfx.fill_rect(wx + 6,  3, 2, 9, wcol)
  if not wifi_on then
    luna.gfx.line(wx - 1, 3, wx + 8, 12, 0xFF4D6D)
  end

  -- Battery icon + percentage
  local bat = luna.sys.battery()
  local bx = 166
  luna.gfx.rect(bx, 3, 18, 9, 0x94A3B8)
  luna.gfx.fill_rect(bx + 18, 5, 2, 5, 0x94A3B8)
  local bw = math.floor((bat / 100) * 14)
  luna.gfx.fill_rect(bx + 2, 5, bw, 5, bat > 25 and 0x22C55E or 0xFF4D6D)
  luna.gfx.text(string.format("%d%%", bat), 190, 4, 0xE2E8F0, 1)

  -- Live FPS
  luna.gfx.text(string.format("%d", math.floor(luna.sys.fps() + 0.5)), 222, 4, 0x64748B, 1)
end

local function draw_stick(cx, cy, r, x, y, label)
  luna.gfx.circle(cx, cy, r, 0x334155)
  luna.gfx.line(cx - r, cy, cx + r, cy, 0x1E293B)
  luna.gfx.line(cx, cy - r, cx, cy + r, 0x1E293B)
  local px = math.floor(cx + x * (r - 4))
  local py = math.floor(cy + y * (r - 4))
  luna.gfx.fill_circle(px, py, 4, 0x3DF5FF)
  luna.gfx.text(label, cx - 18, cy + r + 4, 0x94A3B8, 1)
end

local function draw_luna_obby_preview()
  -- Vibrant sky-tower parkour obby diorama inside y=16..159
  luna.gfx.fill_rect(0, 16, 240, 42, 0x1D4ED8)
  luna.gfx.fill_rect(0, 58, 240, 44, 0x2563EB)
  luna.gfx.fill_rect(0, 102, 240, 40, 0x38BDF8)

  -- Drifting clouds
  for i = 0, 3 do
    local cx = math.floor((i * 72 - t * 18) % 280) - 20
    local cy = 54 + (i % 2) * 14
    luna.gfx.fill_circle(cx, cy, 5, 0xFFFFFF)
    luna.gfx.fill_circle(cx + 7, cy - 2, 7, 0xFFFFFF)
    luna.gfx.fill_circle(cx + 14, cy, 5, 0xFFFFFF)
  end

  -- Distant geometric obby towers
  local tcols = { 0x06B6D4, 0xEC4899, 0xFACC15, 0x22C55E, 0x8B5CF6 }
  for i = 1, 5 do
    local tx = 14 + (i - 1) * 48
    local ty = 78 + (i % 3) * 14
    luna.gfx.fill_rect(tx, ty, 16, 66, 0x1E3A8A)
    luna.gfx.fill_rect(tx, ty, 16, 3, tcols[i])
  end

  -- Rainbow floating obby blocks
  local blocks = {
    { 12,  118, 36, 12, 0x06B6D4 },
    { 64,  106, 34, 12, 0xEC4899 },
    { 114, 96,  36, 12, 0xFACC15 },
    { 168, 108, 56, 12, 0x22C55E },
  }
  for _, b in ipairs(blocks) do
    luna.gfx.fill_rect(b[1] + 2, b[2] + 3, b[3], b[4], 0x0F172A)
    luna.gfx.fill_rect(b[1], b[2], b[3], b[4], b[5])
    luna.gfx.fill_rect(b[1] + 1, b[2] + 1, b[3] - 2, 2, 0xFFFFFF)
    luna.gfx.rect(b[1], b[2], b[3], b[4], 0x0F172A)
  end

  -- Spring bounce pad on pink block
  luna.gfx.fill_rect(72, 101, 18, 5, 0xFACC15)
  luna.gfx.fill_rect(74, 101, 14, 2, 0x22C55E)

  -- Neon Green Checkpoint Flag on green block
  luna.gfx.fill_rect(198, 84, 2, 24, 0xFFFFFF)
  local wave = math.floor(math.sin(t * 7) * 1.5)
  luna.gfx.fill_tri(200, 84, 214, 89 + wave, 200, 95, 0x22C55E)

  -- Floating diamond gems
  local gbob = math.floor(math.sin(t * 5) * 2.5)
  luna.gfx.sprite(spr.gem, 128, 76 + gbob, 1)
  luna.gfx.sprite(spr.gem, 178, 88 - gbob, 1)

  -- Animated Obby Runner leaping across the rainbow blocks!
  local phase = (t * 0.85) % 1.0
  local rx = math.floor(24 + phase * 155)
  local arc = math.abs(math.sin(phase * 6.28318))
  local ry = math.floor(100 - arc * 34)
  luna.gfx.fill_circle(rx - 4, ry + 11, 2, 0x3DF5FF)
  luna.gfx.fill_circle(rx - 9, ry + 13, 1, 0xFFFFFF)
  luna.gfx.sprite(spr.obby_jump, rx, ry, 1)

  -- Title Banner with shadow
  luna.gfx.text("LUNA OBBY", 15, 25, 0x0F172A, 2)
  luna.gfx.text("LUNA OBBY", 14, 24, 0x3DF5FF, 2)
  luna.gfx.text("8-STAGE PARKOUR | 60FPS LUA", 14, 44, 0xFACC15, 1)

  -- Bottom prompt bar
  luna.gfx.fill_rect(0, 142, 240, 18, 0x0B1026)
  luna.gfx.text("< D-PAD >  SELECT    [A] PLAY", 28, 147, 0x22C55E, 1)
end

local function draw_luna_doom_preview()
  -- Depth-shaded bunker hallway ceiling & floor
  luna.gfx.fill_rect(0, 16, 240, 64, 0x111524)
  luna.gfx.fill_rect(0, 80, 240, 62, 0x1E293B)
  -- Perspective receding corridor walls
  for d = 0, 5 do
    local inset = d * 16
    local top_y = 18 + d * 8
    local bot_y = 138 - d * 8
    local wall_h = bot_y - top_y
    local col = (d % 2 == 0) and 0x334155 or 0x475569
    luna.gfx.fill_rect(inset, top_y, 16, wall_h, col)
    luna.gfx.fill_rect(240 - inset - 16, top_y, 16, wall_h, col)
    -- Caution & crimson hazard trim
    luna.gfx.fill_rect(inset, bot_y - 10, 16, 4, (d % 2 == 0) and 0xFACC15 or 0xEF4444)
    luna.gfx.fill_rect(240 - inset - 16, bot_y - 10, 16, 4, (d % 2 == 0) and 0xFACC15 or 0xEF4444)
  end
  -- Dark hallway center backwall with glowing cyan tech pillar
  luna.gfx.fill_rect(96, 66, 48, 28, 0x0B1026)
  luna.gfx.fill_rect(116, 68, 8, 24, 0x3DF5FF)

  -- Animated glowing green zombie silhouette advancing in hallway
  local bob = math.floor(math.sin(t * 6) * 2)
  local zx, zy = 108, 66 + bob
  luna.gfx.fill_rect(zx + 6, zy, 12, 10, 0x22C55E)      -- head
  luna.gfx.fill_rect(zx + 8, zy + 3, 2, 2, 0xFF2A55)    -- red eyes
  luna.gfx.fill_rect(zx + 14, zy + 3, 2, 2, 0xFF2A55)
  luna.gfx.fill_rect(zx + 3, zy + 10, 18, 16, 0x334155) -- torso
  luna.gfx.fill_rect(zx, zy + 11, 4, 10, 0x22C55E)      -- arms
  luna.gfx.fill_rect(zx + 20, zy + 11, 4, 10, 0x22C55E)
  luna.gfx.fill_rect(zx + 5, zy + 26, 5, 10, 0x1E293B)  -- legs
  luna.gfx.fill_rect(zx + 14, zy + 26, 5, 10, 0x1E293B)

  -- First-person bobbing shotgun & periodic muzzle flash
  local gbob = math.floor(math.sin(t * 5) * 3)
  local gx, gy = 120 + gbob, 142
  local flash = ((math.floor(t * 4) % 5) == 0)
  if flash then
    luna.gfx.fill_circle(gx, gy - 32, 13, 0xFF6B00)
    luna.gfx.fill_circle(gx, gy - 32, 7,  0xFACC15)
  end
  luna.gfx.fill_rect(gx - 10, gy - 28, 8, 18, 0x475569)
  luna.gfx.fill_rect(gx + 2,  gy - 28, 8, 18, 0x475569)
  luna.gfx.fill_rect(gx - 12, gy - 12, 24, 12, 0x92400E)

  -- Title banner
  luna.gfx.text("LUNA DOOM", 12, 22, 0xEF4444, 2)
  luna.gfx.text("3D ZOMBIE RAYCASTER", 12, 40, 0xFACC15, 1)

  luna.gfx.fill_rect(0, 142, 240, 18, 0x0F1733)
  luna.gfx.text("< D-PAD >  SELECT    [A] PLAY", 28, 147, 0xFACC15, 1)
end

local function draw_lunar_drifter_preview()
  luna.gfx.text("LUNAR", 14, 24, 0x3DF5FF, 2)
  luna.gfx.text("DRIFTER", 14, 44, 0xEC4899, 2)
  luna.gfx.text("TWIN-STICK SPACE ARCADE", 14, 66, 0xE2E8F0, 1)

  local sy = math.floor(96 + math.sin(t * 3.0) * 8)
  luna.gfx.sprite(spr.ship, 34, sy, 2)
  local bx = math.floor((t * 140) % 110)
  luna.gfx.fill_rect(58 + bx, sy + 6, 12, 2, 0x3DF5FF)
  luna.gfx.fill_rect(82 + ((bx + 50) % 100), sy + 6, 8, 2, 0xFACC15)
  luna.gfx.sprite(spr.drone, 168, math.floor(80 + math.cos(t * 2.5) * 10), 2)
  luna.gfx.sprite(spr.drone, 198, math.floor(104 + math.sin(t * 2.2) * 8), 2)

  luna.gfx.fill_rect(0, 142, 240, 18, 0x0F1733)
  luna.gfx.text("< D-PAD >  SELECT    [A] PLAY", 28, 147, 0xFACC15, 1)
end

function draw()
  luna.gfx.screen("top")
  luna.gfx.clear(0x0B1026)

  -- Animated starfield for space/system tabs
  if not (active_tab == "home" and (selected_game == 1 or selected_game == 2)) then
    for i = 1, #stars do
      local s = stars[i]
      luna.gfx.pixel(math.floor(s.x), math.floor(s.y), s.col)
    end
  end

  if active_tab == "home" then
    if selected_game == 1 then
      draw_luna_obby_preview()
    elseif selected_game == 2 then
      draw_luna_doom_preview()
    else
      draw_lunar_drifter_preview()
    end

  elseif active_tab == "store" then
    luna.gfx.text("LUNA STORE", 14, 24, 0x3DF5FF, 2)
    luna.gfx.text("INDIE LUA GAMES - FREE & PAID", 14, 44, 0xFACC15, 1)

    -- Featured store spotlight card
    luna.gfx.fill_rect(12, 60, 216, 56, 0x131B3A)
    luna.gfx.rect(12, 60, 216, 56, 0x8B5CF6)
    luna.gfx.text("FEATURED UPCOMING", 20, 68, 0x8B5CF6, 1)
    luna.gfx.text("PIXEL RACER FREE | DUNGEON $1.99", 20, 82, 0xFFFFFF, 1)
    luna.gfx.text("Wi-Fi OTA installs to SPIFFS /lua", 20, 96, 0x94A3B8, 1)

    luna.gfx.fill_rect(12, 126, 216, 24, 0x111833)
    luna.gfx.rect(12, 126, 216, 24, 0x22C55E)
    local wtxt = luna.sys.wifi() and "WIFI OTA READY | USB-C SIDELOAD" or "WIFI OFF | USB-C SIDELOAD READY"
    luna.gfx.text(wtxt, 22, 134, luna.sys.wifi() and 0x22C55E or 0xFACC15, 1)

  elseif active_tab == "trophies" then
    local list = luna.ach.list()
    local unl = 0
    for _, a in ipairs(list) do if a.unlocked then unl = unl + 1 end end
    luna.gfx.text("TROPHY VAULT", 14, 24, 0xFACC15, 2)
    luna.gfx.text(string.format("%d / %d ACHIEVEMENTS UNLOCKED", unl, #list), 14, 48, 0xE2E8F0, 1)
    luna.gfx.rect(14, 64, 150, 12, 0x3DF5FF)
    local fill = math.floor((unl / math.max(1, #list)) * 146)
    if fill > 0 then luna.gfx.fill_rect(16, 66, fill, 8, 0xFACC15) end
    -- Pixel trophy cup icon on right
    luna.gfx.fill_rect(188, 34, 26, 18, 0xFACC15)
    luna.gfx.rect(182, 37, 6, 10, 0xF59E0B)
    luna.gfx.rect(214, 37, 6, 10, 0xF59E0B)
    luna.gfx.fill_rect(198, 52, 6, 12, 0xF59E0B)
    luna.gfx.fill_rect(190, 64, 22, 6, 0xFACC15)

    luna.gfx.text("LUNA OBBY:       4 Trophies", 14, 88,  0x22C55E, 1)
    luna.gfx.text("LUNA DOOM:       4 Trophies", 14, 104, 0xEF4444, 1)
    luna.gfx.text("LUNAR DRIFTER:   4 Trophies", 14, 120, 0xEC4899, 1)
    luna.gfx.text("Saved persistently on flash/SD.", 14, 138, 0x94A3B8, 1)

  elseif active_tab == "tester" then
    local lx, ly = luna.input.stick("left")
    local rx, ry = luna.input.stick("right")
    draw_stick(46, 64, 24, lx, ly, "L-STK")
    draw_stick(194, 64, 24, rx, ry, "R-STK")

    local btns = {
      {"UP", 98, 28}, {"DN", 98, 54}, {"LT", 82, 41}, {"RT", 114, 41},
      {"A", 142, 48}, {"B", 132, 58}, {"X", 132, 38}, {"Y", 122, 48},
      {"L", 82, 74},  {"R", 142, 74}, {"ST", 104, 74}, {"SL", 122, 74},
      {"HM", 112, 92}
    }
    local map_name = {
      UP="up", DN="down", LT="left", RT="right",
      A="a", B="b", X="x", Y="y", L="l", R="r", ST="start", SL="select", HM="home"
    }
    for _, b in ipairs(btns) do
      local pr = luna.input.pressed(map_name[b[1]])
      luna.gfx.fill_rect(b[2], b[3], 15, 11, pr and 0x3DF5FF or 0x162044)
      luna.gfx.rect(b[2], b[3], 15, 11, pr and 0xFFFFFF or 0x334155)
      luna.gfx.text(b[1], b[2] + 2, b[3] + 2, pr and 0x0B1026 or 0x94A3B8, 1)
    end
    luna.gfx.text(string.format("L(%.2f,%.2f)  R(%.2f,%.2f)", lx, ly, rx, ry), 14, 126, 0x3DF5FF, 1)
    luna.gfx.text(luna.input.lid_open() and "HALL LID: OPEN" or "HALL LID: CLOSED", 14, 142, 0x22C55E, 1)

  elseif active_tab == "settings" then
    luna.gfx.text("LUNAOS SYSTEM", 14, 24, 0x3DF5FF, 2)
    luna.gfx.text("CHIP: ESP32-S3-N16R8 (16M/8M)", 14, 48, 0xFFFFFF, 1)
    luna.gfx.text("RTOS: FreeRTOS SMP | LVGL v9.2", 14, 62, 0xE2E8F0, 1)
    luna.gfx.text("VM:   Lua 5.4.7 Sandboxed", 14, 76, 0xE2E8F0, 1)
    luna.gfx.text("WIFI: " .. (luna.sys.wifi() and "CONNECTED (HomeNet)" or "DISABLED"), 14, 94, luna.sys.wifi() and 0x22C55E or 0xFF4D6D, 1)
    luna.gfx.text("OTA:  " .. ota_status, 14, 108, 0xFACC15, 1)
    luna.gfx.text(string.format("VOL: %d%%   BRI: %d%%   MEM: %dKB",
      luna.audio.get_volume(), luna.sys.get_brightness(), luna.sys.mem_kb()), 14, 134, 0x8B5CF6, 1)
  end

  -- Persistent top status bar drawn last so it always stays crisp on top
  draw_status_bar()
end
