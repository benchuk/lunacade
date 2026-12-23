/**
 * LunaOS FreeRTOS SMP Entry Point (ESP32-S3-WROOM-1-N16R8)
 * - Core 1: Lua 5.4.7 VM + LVGL v9.2.2 Dual-Display Compositor (60 Hz)
 * - Core 0: I2C/ADC Input Polling + I2S DMA Audio
 */
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_chip_info.h"
#include "esp_flash.h"
#include "esp_heap_caps.h"
#include "esp_log.h"
#include "nvs_flash.h"
#include "luna_hal.h"
#include "luna_runtime.h"

extern void lunacade_hal_init_hw(luna_hal_t *hal);
extern void lunacade_hal_poll_input(luna_input_state_t *in);
extern void lunacade_hal_audio_pump(void);
extern uint32_t lunacade_hal_get_top_flushes(void);
extern uint32_t lunacade_hal_get_bot_flushes(void);

static const char *TAG = "lunaos_main";
static luna_hal_t g_hal;
static luna_input_state_t g_input;

static void log_system_telemetry(void) {
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    uint32_t flash_sz = 0;
    esp_flash_get_size(NULL, &flash_sz);

    size_t int_free  = heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    size_t int_total = heap_caps_get_total_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
    size_t ps_free   = heap_caps_get_free_size(MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    size_t ps_total  = heap_caps_get_total_size(MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);

    ESP_LOGI(TAG, "============================================================");
    ESP_LOGI(TAG, "  LUNACADE — LunaOS v0.1 (FreeRTOS SMP + LVGL v9 + Lua 5.4)");
    ESP_LOGI(TAG, "============================================================");
    ESP_LOGI(TAG, "Chip: ESP32-S3 rev %d.%d | Cores: %d | Flash: %u MB",
             chip.revision / 100, chip.revision % 100, chip.cores,
             (unsigned)(flash_sz / (1024u * 1024u)));
    ESP_LOGI(TAG, "Internal SRAM : %u / %u KB free",
             (unsigned)(int_free / 1024u), (unsigned)(int_total / 1024u));
    ESP_LOGI(TAG, "Octal PSRAM   : %u / %u KB free",
             (unsigned)(ps_free / 1024u), (unsigned)(ps_total / 1024u));
}

static void input_poll_task(void *arg) {
    (void)arg;
    ESP_LOGI(TAG, "Input poll task running on Core %d (125 Hz)", xPortGetCoreID());
    TickType_t last = xTaskGetTickCount();
    for (;;) {
        lunacade_hal_poll_input(&g_input);
        vTaskDelayUntil(&last, pdMS_TO_TICKS(8));
    }
}

static void audio_i2s_task(void *arg) {
    (void)arg;
    ESP_LOGI(TAG, "Audio I2S task running on Core %d (22.05 kHz)", xPortGetCoreID());
    for (;;) {
        lunacade_hal_audio_pump();
    }
}

static void luna_main_task(void *arg) {
    (void)arg;
    ESP_LOGI(TAG, "Starting LunaOS Runtime (Lua 5.4.7 + LVGL v9.2.2) on Core %d", xPortGetCoreID());
    bool ok = luna_runtime_init(&g_hal, &g_input, "games");
    if (ok) {
        ESP_LOGI(TAG, "Launcher loaded cleanly from /lua/system/launcher.lua!");
    } else {
        ESP_LOGE(TAG, "Launcher failed to load (sandbox error screen active)");
    }

    TickType_t last = xTaskGetTickCount();
    uint32_t prev_ms = g_hal.get_ticks_ms();
    uint32_t frame = 0;

    for (;;) {
        uint32_t now_ms = g_hal.get_ticks_ms();
        uint32_t dt_ms = now_ms - prev_ms;
        if (dt_ms < 1) dt_ms = 1;
        if (dt_ms > 50) dt_ms = 50;
        prev_ms = now_ms;

        g_input.prev_buttons = g_input.buttons;
        luna_runtime_step((float)dt_ms / 1000.0f, dt_ms);
        frame++;

        if (frame == 1 || (frame % 30) == 0) {
            size_t int_free = heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT);
            size_t ps_free  = heap_caps_get_free_size(MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
            ESP_LOGI(TAG, "[HEARTBEAT] frame=%u t=%ums | top_i80_flushes=%u bot_spi_flushes=%u | SRAM=%uKB PSRAM=%uKB",
                     (unsigned)frame, (unsigned)now_ms,
                     (unsigned)lunacade_hal_get_top_flushes(),
                     (unsigned)lunacade_hal_get_bot_flushes(),
                     (unsigned)(int_free / 1024u),
                     (unsigned)(ps_free / 1024u));
        }

        vTaskDelayUntil(&last, pdMS_TO_TICKS(16)); /* ~60 Hz frame pacing */
    }
}

void app_main(void) {
    esp_err_t ret = nvs_flash_init();
    if (ret == ESP_ERR_NVS_NO_FREE_PAGES || ret == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        ESP_ERROR_CHECK(nvs_flash_erase());
        ret = nvs_flash_init();
    }
    ESP_ERROR_CHECK(ret);

    log_system_telemetry();

    g_input.lid_open = true;
    g_input.battery_pct = 100;
    g_input.wifi_connected = false;

    lunacade_hal_init_hw(&g_hal);

    /* Core 0: I/O & Audio DMA */
    xTaskCreatePinnedToCore(input_poll_task, "luna_input", 4096,  NULL, 4, NULL, 0);
    xTaskCreatePinnedToCore(audio_i2s_task,  "luna_audio", 4096,  NULL, 6, NULL, 0);

    /* Core 1: Dedicated Lua 5.4 VM + LVGL v9 Render Loop */
    xTaskCreatePinnedToCore(luna_main_task,  "luna_main",  20480, NULL, 5, NULL, 1);
}
