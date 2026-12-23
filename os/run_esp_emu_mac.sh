#!/usr/bin/env bash
# LUNACADE — One-Command Real ESP32-S3 Chip Emulator Launcher (esp-emu)
# Boots the real compiled ESP-IDF v5.4.1 Xtensa LX7 binary (ROM + Bootloader +
# FreeRTOS SMP + 8 MB Octal PSRAM + SPIFFS /lua + LVGL v9.2.2 + Lua 5.4.7).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FIRMWARE="$SCRIPT_DIR/esp32s3/prebuilt/lunacade-esp32s3-flash.bin"
BOARD_CFG="$SCRIPT_DIR/esp32s3/esp-emu/board.json"

# Locate esp-emu in PATH or ~/.local/bin
ESP_EMU_BIN=""
if command -v esp-emu >/dev/null 2>&1; then
    ESP_EMU_BIN="$(command -v esp-emu)"
elif [ -x "$HOME/.local/bin/esp-emu" ]; then
    ESP_EMU_BIN="$HOME/.local/bin/esp-emu"
fi

if [ -z "$ESP_EMU_BIN" ]; then
    echo "================================================================"
    echo "  Espressif esp-emu is not installed yet on this Mac."
    echo "================================================================"
    echo ""
    echo "Install the official Espressif ESP32-S3 emulator (Apple Silicon / Linux):"
    echo ""
    echo "  curl -fsSL https://raw.githubusercontent.com/espressif/esp-emulator/main/install.sh | sh"
    echo ""
    echo "Then re-run this script:"
    echo "  ./run_esp_emu_mac.sh"
    echo ""
    exit 1
fi

if [ ! -f "$FIRMWARE" ]; then
    echo "Error: Prebuilt flash image not found at: $FIRMWARE"
    echo "Build it with ESP-IDF v5.4.1:"
    echo "  cd esp32s3 && idf.py set-target esp32s3 build merge-bin -o prebuilt/lunacade-esp32s3-flash.bin"
    exit 1
fi

echo "================================================================"
echo "  Booting REAL ESP32-S3-N16R8 Firmware in Espressif esp-emu"
echo "  Firmware : $FIRMWARE"
echo "  Board    : $BOARD_CFG (PCA9555 @ 0x20, TSC2007 @ 0x48)"
echo "  PSRAM    : 8 MB Octal | Flash: 16 MB (SPIFFS /lua included)"
echo "  Press Ctrl+C to stop."
echo "================================================================"
echo ""

exec "$ESP_EMU_BIN" \
    --chip esp32s3 \
    --firmware "$FIRMWARE" \
    --psram-size 8M \
    --cosim-board "$BOARD_CFG" \
    "$@"
