# LUNACADE Dev Log — Real ESP32-S3 Chip Emulation with Espressif `esp-emulator`

**Date:** December 23, 2026  
**Milestone:** Compiled real **ESP-IDF v5.4.1** firmware for `ESP32-S3-WROOM-1-N16R8` (16 MB Flash, 8 MB Octal PSRAM), packed `/lua` into a real 2 MB SPIFFS flash partition, booted the exact Xtensa LX7 flash image inside Espressif's official **`esp-emu v1.6.0`**, and captured a real 320×240 SPI3 ILI9341 screenshot from the emulated chip.

---

## Why Both a Simulator AND a Chip Emulator?

- **SDL2 Desktop Simulator (`os/simulator/`):** Instant feedback loop (sub-second compile, interactive mouse/keyboard thumbsticks, 60 fps audio) for rapidly building LunaOS Lua apps and games.
- **Espressif `esp-emulator` (`esp-emu v1.6.0`):** Runs the **exact same binary (`lunacade-esp32s3-flash.bin`)** that we will flash onto the physical LUNACADE Rev 0.1 PCB — executing the real `ESP-ROM:esp32s3-20210327` mask ROM, 2nd-stage bootloader, Octal PSRAM memory test, dual-core FreeRTOS SMP scheduler, SPIFFS VFS, and real `esp_lcd` 8-bit `i80` + SPI3 DMA controllers.

---

## Real ESP-IDF v5.4.1 Build & Memory Numbers

Built with `idf.py -B /tmp/lunaos-idf-build set-target esp32s3 build merge-bin` (0 errors):

### 16 MB Flash Partition Table (`os/esp32s3/partitions.csv`)

| Partition | Type / SubType | Offset | Size | Purpose |
|---|---|---|---|---|
| `nvs` | data / nvs | `0x009000` | 24 KB | System settings & Wi-Fi calibration |
| `phy_init` | data / phy | `0x00F000` | 4 KB | RF PHY init data |
| `factory` | app / factory | `0x010000` | **4 MB** | LunaOS firmware (`699 KB` used — **83% free**) |
| `storage` | data / spiffs | `0x410000` | **2 MB** | Mounted at `/lua` (`30.4 KB` used: `launcher.lua` + `lunar_drifter/main.lua`) |

- **App binary (`lunaos_esp32s3.bin`):** `699 KB` (`0xae8e0` bytes)
- **Merged flash image (`os/esp32s3/prebuilt/lunacade-esp32s3-flash.bin`):** `6.1 MB` (`0x610000` bytes)
- **Static memory (`idf.py size`):**
  - Flash Code (`.text`): `472,678 B`
  - Flash Data (`.rodata`): `151,016 B`
  - DIRAM (internal SRAM): `230,003 B` / `341,760 B` (**67.3%**, leaving `111.7 KB` free before heap allocations)
  - IRAM: `16,383 B` / `16,384 B`
- **Live runtime heap (after booting FreeRTOS SMP + LVGL v9.2.2 + Lua 5.4.7 + Launcher):**
  - **Internal SRAM free:** `102 KB`
  - **8 MB Octal PSRAM free:** `7,731 KB` / `8,192 KB` (framebuffers `top_fb` 300 KB at `0x3c0b119c` and `bot_fb` 150 KB at `0x3c0fd1a0` live cleanly in Octal PSRAM)

---

## Verified Real Xtensa LX7 Boot Log (`esp-emu v1.6.0`)

Excerpt from `os/esp32s3/esp-emu/boot-log.txt`:

```text
ESP-ROM:esp32s3-20210327
Build:Mar 27 2021
rst:0x1 (POWERON),boot:0x8 (SPI_FAST_FLASH_BOOT)
I (3) boot: ESP-IDF v5.4.1 2nd stage bootloader
I (4) boot.esp32s3: SPI Flash Size : 16MB
I (58) esp_psram: Found 8MB PSRAM device
I (58) esp_psram: Speed: 80MHz
I (58) cpu_start: Multicore app
I (147) esp_psram: SPI SRAM memory test OK
I (155) cpu_start: Pro cpu start user code
I (155) cpu_start: cpu freq: 240000000 Hz
I (158) lunaos_main:   LUNACADE — LunaOS v0.1 (FreeRTOS SMP + LVGL v9 + Lua 5.4)
I (158) lunaos_main: Octal PSRAM   : 8189 / 8192 KB free
I (197) luna_hal: SPIFFS /lua mounted: 30371 / 1920401 bytes used
I (197) luna_hal:   /lua/games/lunar_drifter/main.lua
I (197) luna_hal:   /lua/system/launcher.lua
I (243) luna_hal: I2C PCA9555 @ 0x20 online (LCD_RST pulsed, TOP_CS asserted)
I (283) luna_hal: Top ST7796S (i80 8-bit 480x320) panel init sequence sent (RGB565, MADCTL=0x28)
I (323) luna_hal: Bottom ILI9341 (SPI3 320x240) panel init sequence sent (RGB565, MADCTL=0x28)
I (323) luna_hal: I2S0 audio online (MAX98357A @ 22050 Hz mono)
I (324) luna_hal: Framebuffers allocated: top=0x3c0b119c (300 KB), bot=0x3c0fd1a0 (150 KB)
I (324) lunaos_main: Input poll task running on Core 0 (125 Hz)
I (324) lunaos_main: Audio I2S task running on Core 0 (22.05 kHz)
I (324) lunaos_main: Starting LunaOS Runtime (Lua 5.4.7 + LVGL v9.2.2) on Core 1
I (367) lunaos_main: Launcher loaded cleanly from /lua/system/launcher.lua!
I (3775) lunaos_main: [HEARTBEAT] frame=120 t=3747ms | top_i80_flushes=120 bot_spi_flushes=6 | SRAM=102KB PSRAM=7731KB
```

---

## Real Emulated SPI3 Display Capture

Using `esp-emu --cosim-tcp 127.0.0.1:5591` together with Espressif's `cosim-tcp.py lcd-view --cs 3 --dc 11`, we captured the actual RGB565 SPI3 DMA stream clocked out by the emulated ESP32-S3's `esp_lcd` driver for the bottom 320×240 ILI9341 touchscreen:

![Real ESP32-S3 LVGL v9 + Lua 5.4 Launcher captured from esp-emu](../../os/screenshots/05_esp_emulator_esp32s3.png)

Notice two hardware-level wins proven directly by the telemetry:
1. **Top 8-bit `i80` parallel LCD (`ST7796S`):** Completed **120 full-screen DMA flushes** cleanly with zero Guru Meditation errors or watchdogs.
2. **Bottom SPI3 LCD (`ILI9341`):** LVGL v9 flushed **6 dirty-rectangle strips** (55 SPI transfers) to render the complete Launcher UI and then sent **zero redundant SPI transfers** while idle — confirming our dual-screen bandwidth budget before ordering a single PCB.

---

## Running on macOS

```bash
# Install esp-emu once:
curl -fsSL https://raw.githubusercontent.com/espressif/esp-emulator/main/install.sh | sh

# Boot LUNACADE's real ESP32-S3 flash image:
cd os && ./run_esp_emu_mac.sh
```
