# LunaOS — Dual-Screen Handheld OS & Clamshell Simulator

**LunaOS** is the open-source operating system and Lua 5.4 game/GUI platform for the **LUNACADE** dual-screen clamshell handheld console (ESP32-S3-WROOM-1-N16R8).

Every bit of the user interface (5-tab Console Home Screen: Game Selector, Luna Store preview, Trophies Vault, Hardware Tester, Settings/Wi-Fi/OTA) and every game (**LUNA OBBY**, **LUNA DOOM**, & **LUNAR DRIFTER**) is written in **100% Lua 5.4**, backed by a portable C99 bridge over **LVGL v9.2.2** (widgets, touch, dual displays) and a fast 60 fps **RGB565 2D pixel blitter**. The exact same C99 core and Lua scripts run identically on:
- **ESP32-S3-N16R8** (FreeRTOS SMP via ESP-IDF v5.x, `esp_lcd` 8-bit i80 + SPI DMA)
- **macOS & Linux Desktop Simulator** (SDL2 Clamshell Simulator with live virtual joysticks, buttons, touchscreen, Hall lid sensor, and 4-channel audio synth)

---

## Architecture

| Layer | Technology | Role |
|---|---|---|
| **RTOS / Host** | FreeRTOS SMP (ESP-IDF v5.x) / SDL2 | Core 1: Lua VM + LVGL render loop; Core 0: I2C/ADC polling, I2S DMA audio, WiFi/USB-C |
| **Graphics & UI** | LVGL v9.2.2 (MIT) + RGB565 Blitter | Bottom 320×240 touchscreen widgets (`luna.ui.*`) + Top 480×320 (2× crisp 240×160) 60 fps canvas (`luna.gfx.*`) |
| **Scripting VM** | Lua 5.4.7 (`LUA_32BITS`, MIT) | Sandboxed VM per app/game; syntax/runtime errors caught cleanly without crashing the OS |
| **Audio** | 4-Channel Retro Synth (22.05 kHz) | Square, triangle, saw, noise + built-in SFX presets -> I2S `MAX98357A` / SDL2 Audio |

---

## Directory Structure

```
os/
├── third_party/           # Vendored open-source dependencies (Lua 5.4.7 + LVGL v9.2.2)
├── luna_core/             # Portable C99 OS core shared by ESP32-S3 & Desktop Simulator
│   ├── lv_conf.h          # LVGL v9.2.2 RGB565 dual-display configuration
│   ├── luna_hal.h         # Hardware Abstraction Layer interface
│   ├── luna_gfx.c/.h      # Fast 2D RGB565 renderer + 5x7 font + pixel-art sprites
│   ├── luna_ui.c/.h       # LVGL v9 C↔Lua widget bridge + touch + toast overlay
│   ├── luna_audio.c/.h    # 4-channel retro chiptune/SFX synthesizer
│   ├── luna_bridge.c/.h   # Registers luna.gfx / ui / input / audio / ach / sys
│   └── luna_runtime.c/.h  # Sandboxed Lua 5.4 VM lifecycle + HOME button intercept
├── simulator/             # Interactive 960x820 Dual-Screen SDL2 Clamshell Simulator
├── esp32s3/               # ESP-IDF v5.x FreeRTOS SMP firmware target (Rev 0.1 pinout)
├── lua/
│   └── system/launcher.lua             # 100% Lua Console Home Screen (5 tabs: Home, Store, Trophies, Tester, Settings)
├── screenshots/           # Verified simulator screenshots for the 2bitornot2bit blog
├── run_mac.sh             # One-command macOS build & launch script
├── README.md
└── LUA-API.md             # Developer reference for LunaOS Lua APIs
```

The Lua games live in a top-level `games/` folder **beside** `os/` at the repository root:

```
.
├── os/                                 # LunaOS (C core, simulator, ESP32-S3 firmware, system Lua)
└── games/                              # Lua games loaded by luna.sys.launch_game(id)
    ├── luna_obby/main.lua              # 100% Lua 8-Stage Parkour Obby (Double-Jump, Wall-Jump, Dash)
    ├── luna_doom/main.lua              # 100% Lua 2.5D DDA Raycasting Zombie Shooter (4 Weapons, 3D Sprites)
    └── lunar_drifter/main.lua          # 100% Lua Twin-Stick Arcade Space Shooter
```

The simulator finds the games folder automatically (`<lua_root>/games` if it exists, otherwise `<lua_root>/../../games`), or you can pass `--games-root <dir>` explicitly. `run_mac.sh` passes `--games-root "${SCRIPT_DIR}/../games"`. On the ESP32-S3, the firmware build stages `os/lua/system/` and `games/` together into the SPIFFS image, so on the device they appear as `/lua/system/launcher.lua` and `/lua/games/<id>/main.lua`.

---

## Quick Start — macOS (Apple Silicon / Intel)

Install build dependencies once via Homebrew:
```bash
brew install cmake sdl2
```

Build and launch the interactive LUNACADE Clamshell Simulator:
```bash
./run_mac.sh
```

---

## Quick Start — Linux

```bash
sudo apt-get install cmake ninja-build pkg-config libsdl2-dev zlib1g-dev
cmake -S simulator -B /tmp/lunacade-sim-build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/lunacade-sim-build -j
/tmp/lunacade-sim-build/lunacade-sim --lua-root ./lua --games-root ../games
```

### Headless Screenshot Mode (CI / Blog Automation)
```bash
/tmp/lunacade-sim-build/lunacade-sim --headless \
  --launch luna_doom --demo-input luna_doom \
  --frames 63 --screenshot screenshots/12_luna_doom_gameplay.png
```

---

## Real ESP32-S3 Chip Emulation (`esp-emulator`)

In addition to the fast SDL2 desktop simulator, LunaOS ships with a **prebuilt real ESP32-S3-N16R8 flash image** (`esp32s3/prebuilt/lunacade-esp32s3-flash.bin`) compiled with **ESP-IDF v5.4.1** that boots inside Espressif's official **`esp-emu`** Xtensa LX7 chip emulator — executing the real ESP32-S3 mask ROM, 2nd-stage bootloader, dual-core FreeRTOS SMP, 8 MB Octal PSRAM, 2 MB SPIFFS `/lua` partition, LVGL v9.2.2, Lua 5.4.7 VM, and real `esp_lcd` i80 + SPI3 DMA transfers.

### One-Command Launch on macOS (No ESP-IDF Install Required)
```bash
# Install Espressif esp-emu once (Apple Silicon / Linux):
curl -fsSL https://raw.githubusercontent.com/espressif/esp-emulator/main/install.sh | sh

# Boot the real compiled ESP32-S3 LunaOS firmware:
./run_esp_emu_mac.sh
```

### Capturing the Emulated SPI3 Bottom Display (320×240 ILI9341)
`esp-emu` exposes the emulated SPI3 bus (`CS=GPIO3`, `DC=GPIO11`) over `--cosim-tcp`. Using Espressif's `cosim-tcp.py lcd-view`, you can capture live PNG frames directly from the emulated ESP32-S3's `esp_lcd` SPI3 DMA output:
```bash
./run_esp_emu_mac.sh --cosim-tcp 127.0.0.1:5591 &
python3 /path/to/esp-emulator/tools/cosim-tcp.py 5591 lcd-view --cs 3 --dc 11 --out lcd.png
```
See `esp32s3/esp-emu/board.json` and the verified boot transcript in `esp32s3/esp-emu/boot-log.txt`.

---

## Building for ESP32-S3 Hardware (ESP-IDF v5.x)

```bash
cd esp32s3
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/cu.usbmodem* flash monitor
```
Hardware pinout in `esp32s3/main/board_pins.h` matches `hardware/PINOUT.md` (Rev 0.1) pin-for-pin, keeping `GPIO35–37` strictly unused for Octal PSRAM and all analog sticks on `ADC1`.

---

## Simulator Controls Map

| LUNACADE Control | Keyboard | Mouse |
|---|---|---|
| **Bottom Touchscreen** | — | Click / drag inside bottom 320×240 screen |
| **Left Analog Stick** | `W / A / S / D` | Click & drag left thumbstick |
| **Right Analog Stick** | `T / F / G / H` | Click & drag right thumbstick |
| **D-Pad** | `Arrow Keys` | Click D-Pad arms |
| **A / B / X / Y** | `Z / X / C / V` or `J / K / U / I` | Click face buttons |
| **L / R Shoulders** | `Q / E` | Click hinge shoulder buttons |
| **START / SELECT** | `Enter` / `Tab` | Click pill buttons |
| **HOME (Return to OS)** | `Esc` | Click violet HOME pill |
| **Hall Lid Sensor** | `H` | Click `LID: OPEN` pill on top bezel |
| **Save PNG Screenshot** | `F12` | Saves `lunacade_screenshot.png` |