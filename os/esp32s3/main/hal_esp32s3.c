#include "board_pins.h"
#include "luna_hal.h"
#include "luna_audio.h"

#include <dirent.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/spi_master.h"
#include "driver/ledc.h"
#include "driver/i2s_std.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_lcd_panel_io.h"
#include "esp_lcd_panel_ops.h"
#include "esp_spiffs.h"
#include "esp_timer.h"
#include "esp_heap_caps.h"
#include "esp_log.h"

static const char *TAG = "luna_hal";

#define FLUSH_STRIP_ROWS 16

static esp_lcd_panel_io_handle_t g_top_io   = NULL;
static esp_lcd_panel_io_handle_t g_bot_io   = NULL;
static SemaphoreHandle_t         g_top_done = NULL;
static SemaphoreHandle_t         g_bot_done = NULL;
static uint16_t                 *g_dma_strip = NULL;

static i2c_master_bus_handle_t   g_i2c_bus  = NULL;
static i2c_master_dev_handle_t   g_pca_dev  = NULL;
static i2c_master_dev_handle_t   g_tsc_dev  = NULL;
static bool                      g_pca_ok   = false;
static bool                      g_i2c_warned = false;

static adc_oneshot_unit_handle_t g_adc1     = NULL;
static i2s_chan_handle_t         g_i2s_tx   = NULL;

static volatile uint32_t         g_top_flushes = 0;
static volatile uint32_t         g_bot_flushes = 0;

uint32_t lunacade_hal_get_top_flushes(void) { return g_top_flushes; }
uint32_t lunacade_hal_get_bot_flushes(void) { return g_bot_flushes; }

static bool IRAM_ATTR top_trans_done_cb(esp_lcd_panel_io_handle_t io, esp_lcd_panel_io_event_data_t *edata, void *user_ctx) {
    (void)io; (void)edata; (void)user_ctx;
    BaseType_t hp = pdFALSE;
    if (g_top_done) xSemaphoreGiveFromISR(g_top_done, &hp);
    return hp == pdTRUE;
}

static bool IRAM_ATTR bot_trans_done_cb(esp_lcd_panel_io_handle_t io, esp_lcd_panel_io_event_data_t *edata, void *user_ctx) {
    (void)io; (void)edata; (void)user_ctx;
    BaseType_t hp = pdFALSE;
    if (g_bot_done) xSemaphoreGiveFromISR(g_bot_done, &hp);
    return hp == pdTRUE;
}

static uint32_t esp_get_ticks_ms(void) {
    return (uint32_t)(esp_timer_get_time() / 1000ULL);
}

static const char *esp_get_platform(void) {
    return "ESP32-S3 FreeRTOS";
}

static void esp_set_brightness(uint8_t pct) {
    if (pct > 100) pct = 100;
    uint32_t duty = (pct * 255u) / 100u;
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_0);
    ledc_set_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1, duty);
    ledc_update_duty(LEDC_LOW_SPEED_MODE, LEDC_CHANNEL_1);
}

static void flush_window_be565(esp_lcd_panel_io_handle_t io, SemaphoreHandle_t done_sem,
                               int x1, int y1, int x2, int y2, const uint16_t *pixels) {
    if (!io || !g_dma_strip || !pixels) return;
    int w = x2 - x1 + 1;
    int h = y2 - y1 + 1;
    if (w <= 0 || h <= 0) return;

    uint8_t col_cmd[4] = { (uint8_t)(x1 >> 8), (uint8_t)(x1 & 0xFF), (uint8_t)(x2 >> 8), (uint8_t)(x2 & 0xFF) };
    uint8_t row_cmd[4] = { (uint8_t)(y1 >> 8), (uint8_t)(y1 & 0xFF), (uint8_t)(y2 >> 8), (uint8_t)(y2 & 0xFF) };
    if (esp_lcd_panel_io_tx_param(io, 0x2A, col_cmd, 4) != ESP_OK) return;
    if (esp_lcd_panel_io_tx_param(io, 0x2B, row_cmd, 4) != ESP_OK) return;

    int max_rows = (LUNA_TOP_W * FLUSH_STRIP_ROWS) / w;
    if (max_rows < 1) max_rows = 1;

    int y = 0;
    while (y < h) {
        int rows = h - y;
        if (rows > max_rows) rows = max_rows;
        int count = w * rows;
        const uint16_t *src = pixels + (y * w);
        for (int i = 0; i < count; i++) {
            uint16_t c = src[i];
            g_dma_strip[i] = (uint16_t)((c >> 8) | (c << 8));
        }
        int cmd = (y == 0) ? 0x2C : 0x3C;
        if (done_sem) xSemaphoreTake(done_sem, 0);
        esp_err_t err = esp_lcd_panel_io_tx_color(io, cmd, g_dma_strip, (size_t)count * sizeof(uint16_t));
        if (err != ESP_OK) break;
        if (done_sem) xSemaphoreTake(done_sem, pdMS_TO_TICKS(100));
        y += rows;
    }
}

static void esp_flush_top(int x1, int y1, int x2, int y2, const uint16_t *pixels) {
    flush_window_be565(g_top_io, g_top_done, x1, y1, x2, y2, pixels);
    g_top_flushes++;
}

static void esp_flush_bot(int x1, int y1, int x2, int y2, const uint16_t *pixels) {
    flush_window_be565(g_bot_io, g_bot_done, x1, y1, x2, y2, pixels);
    g_bot_flushes++;
}

static void init_lcd_panel_common(esp_lcd_panel_io_handle_t io, const char *name, uint8_t madctl) {
    if (!io) return;
    esp_lcd_panel_io_tx_param(io, 0x01, NULL, 0); /* SWRESET */
    vTaskDelay(pdMS_TO_TICKS(20));
    esp_lcd_panel_io_tx_param(io, 0x11, NULL, 0); /* SLPOUT */
    vTaskDelay(pdMS_TO_TICKS(20));
    uint8_t colmod = 0x55; /* 16-bit RGB565 */
    esp_lcd_panel_io_tx_param(io, 0x3A, &colmod, 1);
    esp_lcd_panel_io_tx_param(io, 0x36, &madctl, 1);
    esp_lcd_panel_io_tx_param(io, 0x29, NULL, 0); /* DISPON */
    ESP_LOGI(TAG, "%s panel init sequence sent (RGB565, MADCTL=0x%02X)", name, madctl);
}

static void mount_lua_spiffs(void) {
    esp_vfs_spiffs_conf_t conf = {
        .base_path = "/lua",
        .partition_label = "storage",
        .max_files = 8,
        .format_if_mount_failed = false
    };
    esp_err_t ret = esp_vfs_spiffs_register(&conf);
    if (ret != ESP_OK) {
        ESP_LOGE(TAG, "Failed to mount SPIFFS /lua (%s)", esp_err_to_name(ret));
        return;
    }
    size_t total = 0, used = 0;
    esp_spiffs_info(conf.partition_label, &total, &used);
    ESP_LOGI(TAG, "SPIFFS /lua mounted: %u / %u bytes used", (unsigned)used, (unsigned)total);

    DIR *dir = opendir("/lua");
    if (dir) {
        struct dirent *ent;
        while ((ent = readdir(dir)) != NULL) {
            ESP_LOGI(TAG, "  /lua/%s", ent->d_name);
        }
        closedir(dir);
    }
}

void lunacade_hal_init_hw(luna_hal_t *hal) {
    ESP_LOGI(TAG, "Initializing LUNACADE Rev 0.1 hardware peripherals...");

    /* 0. Mount SPIFFS /lua partition (contains system/launcher.lua + games/<id>/main.lua) */
    mount_lua_spiffs();

    /* Allocate internal DMA-capable strip buffer for RGB565 display transfers */
    g_dma_strip = (uint16_t *)heap_caps_malloc(LUNA_TOP_W * FLUSH_STRIP_ROWS * sizeof(uint16_t),
                                               MALLOC_CAP_DMA | MALLOC_CAP_INTERNAL);
    g_top_done = xSemaphoreCreateBinary();
    g_bot_done = xSemaphoreCreateBinary();

    /* 1. Backlight PWM (20 kHz LEDC on GPIO41 & GPIO45) */
    ledc_timer_config_t bl_timer = {
        .speed_mode = LEDC_LOW_SPEED_MODE,
        .duty_resolution = LEDC_TIMER_8_BIT,
        .timer_num = LEDC_TIMER_0,
        .freq_hz = 20000,
        .clk_cfg = LEDC_AUTO_CLK
    };
    ledc_timer_config(&bl_timer);
    ledc_channel_config_t ch_top = {
        .gpio_num = PIN_TOP_BL_PWM, .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_0, .timer_sel = LEDC_TIMER_0, .duty = 216
    };
    ledc_channel_config_t ch_bot = {
        .gpio_num = PIN_BOT_BL_PWM, .speed_mode = LEDC_LOW_SPEED_MODE,
        .channel = LEDC_CHANNEL_1, .timer_sel = LEDC_TIMER_0, .duty = 216
    };
    ledc_channel_config(&ch_top);
    ledc_channel_config(&ch_bot);

    /* 2. Shared I2C Bus (400 kHz: PCA9555 @ 0x20, TSC2007 @ 0x48) */
    i2c_master_bus_config_t i2c_cfg = {
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .i2c_port = I2C_NUM_0,
        .scl_io_num = PIN_I2C_SCL,
        .sda_io_num = PIN_I2C_SDA,
        .glitch_ignore_cnt = 7,
        .flags.enable_internal_pullup = true
    };
    if (i2c_new_master_bus(&i2c_cfg, &g_i2c_bus) == ESP_OK) {
        i2c_device_config_t pca_cfg = { .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = I2C_ADDR_PCA9555, .scl_speed_hz = 400000 };
        i2c_device_config_t tsc_cfg = { .dev_addr_length = I2C_ADDR_BIT_LEN_7, .device_address = I2C_ADDR_TSC2007, .scl_speed_hz = 400000 };
        i2c_master_bus_add_device(g_i2c_bus, &pca_cfg, &g_pca_dev);
        i2c_master_bus_add_device(g_i2c_bus, &tsc_cfg, &g_tsc_dev);

        /* Configure PCA9555: P0_0..P1_5 inputs, P1_6 (TOP_CS) & P1_7 (LCD_RST) outputs */
        uint8_t pca_dir[3] = { 0x06, 0xFF, 0x3F };
        if (i2c_master_transmit(g_pca_dev, pca_dir, 3, 25) == ESP_OK) {
            g_pca_ok = true;
            uint8_t rst_lo[3] = { 0x02, 0x00, 0x00 };
            uint8_t rst_hi[3] = { 0x02, 0x00, 0x80 };
            i2c_master_transmit(g_pca_dev, rst_lo, 3, 25);
            vTaskDelay(pdMS_TO_TICKS(10));
            i2c_master_transmit(g_pca_dev, rst_hi, 3, 25);
            vTaskDelay(pdMS_TO_TICKS(20));
            ESP_LOGI(TAG, "I2C PCA9555 @ 0x%02X online (LCD_RST pulsed, TOP_CS asserted)", I2C_ADDR_PCA9555);
        } else {
            ESP_LOGW(TAG, "I2C PCA9555 @ 0x%02X did not ACK (running headless/emulated without expander)", I2C_ADDR_PCA9555);
        }
    } else {
        ESP_LOGW(TAG, "I2C master bus init failed; continuing without I2C input");
    }

    /* 3. Top 3.5" ST7796S (8-bit Parallel i80 DMA @ 20 MHz) */
    esp_lcd_i80_bus_handle_t i80_bus = NULL;
    esp_lcd_i80_bus_config_t i80_cfg = {
        .clk_src = LCD_CLK_SRC_DEFAULT,
        .dc_gpio_num = PIN_TOP_DC,
        .wr_gpio_num = PIN_TOP_WR,
        .data_gpio_nums = {
            PIN_TOP_D0, PIN_TOP_D1, PIN_TOP_D2, PIN_TOP_D3,
            PIN_TOP_D4, PIN_TOP_D5, PIN_TOP_D6, PIN_TOP_D7
        },
        .bus_width = 8,
        .max_transfer_bytes = LUNA_TOP_W * FLUSH_STRIP_ROWS * sizeof(uint16_t),
        .psram_trans_align = 64,
        .sram_trans_align = 4
    };
    if (esp_lcd_new_i80_bus(&i80_cfg, &i80_bus) == ESP_OK) {
        esp_lcd_panel_io_i80_config_t top_io_cfg = {
            .cs_gpio_num = -1, /* Managed via PCA9555 P1_6 */
            .pclk_hz = 20 * 1000 * 1000,
            .trans_queue_depth = 4,
            .on_color_trans_done = top_trans_done_cb,
            .dc_levels = { .dc_idle_level = 0, .dc_cmd_level = 0, .dc_dummy_level = 0, .dc_data_level = 1 },
            .lcd_cmd_bits = 8,
            .lcd_param_bits = 8
        };
        if (esp_lcd_new_panel_io_i80(i80_bus, &top_io_cfg, &g_top_io) == ESP_OK) {
            init_lcd_panel_common(g_top_io, "Top ST7796S (i80 8-bit 480x320)", 0x28);
        }
    } else {
        ESP_LOGW(TAG, "esp_lcd i80 bus unavailable; top display disabled");
    }

    /* 4. Bottom 3.2" ILI9341 (SPI3 DMA @ 40 MHz) */
    spi_bus_config_t spi_cfg = {
        .sclk_io_num = PIN_SPI_SCK,
        .mosi_io_num = PIN_SPI_MOSI,
        .miso_io_num = PIN_SPI_MISO,
        .quadwp_io_num = -1,
        .quadhd_io_num = -1,
        .max_transfer_sz = LUNA_TOP_W * FLUSH_STRIP_ROWS * sizeof(uint16_t)
    };
    if (spi_bus_initialize(SPI3_HOST, &spi_cfg, SPI_DMA_CH_AUTO) == ESP_OK) {
        esp_lcd_panel_io_spi_config_t bot_io_cfg = {
            .dc_gpio_num = PIN_BOT_DC,
            .cs_gpio_num = PIN_BOT_CS,
            .pclk_hz = 40 * 1000 * 1000,
            .lcd_cmd_bits = 8,
            .lcd_param_bits = 8,
            .spi_mode = 0,
            .trans_queue_depth = 4,
            .on_color_trans_done = bot_trans_done_cb
        };
        if (esp_lcd_new_panel_io_spi((esp_lcd_spi_bus_handle_t)SPI3_HOST, &bot_io_cfg, &g_bot_io) == ESP_OK) {
            init_lcd_panel_common(g_bot_io, "Bottom ILI9341 (SPI3 320x240)", 0x28);
        }
    } else {
        ESP_LOGW(TAG, "SPI3 bus init failed; bottom display disabled");
    }

    /* 5. ADC1 (4 Joystick axes + VBATT) & Hall Lid Sensor */
    adc_oneshot_unit_init_cfg_t adc_cfg = { .unit_id = ADC_UNIT_1 };
    if (adc_oneshot_new_unit(&adc_cfg, &g_adc1) == ESP_OK) {
        adc_oneshot_chan_cfg_t ch_cfg = { .bitwidth = ADC_BITWIDTH_12, .atten = ADC_ATTEN_DB_12 };
        adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_0, &ch_cfg); /* LX */
        adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_1, &ch_cfg); /* LY */
        adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_3, &ch_cfg); /* RX */
        adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_4, &ch_cfg); /* RY */
        adc_oneshot_config_channel(g_adc1, ADC_CHANNEL_5, &ch_cfg); /* VBATT */
        ESP_LOGI(TAG, "ADC1 initialized (4 joystick axes + VBATT)");
    }

    gpio_config_t hall_cfg = {
        .pin_bit_mask = (1ULL << PIN_HALL_LID),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = GPIO_PULLUP_ENABLE
    };
    gpio_config(&hall_cfg);

    /* 6. I2S Audio (MAX98357A @ 22.05 kHz mono 16-bit) */
    i2s_chan_config_t chan_cfg = I2S_CHANNEL_DEFAULT_CONFIG(I2S_NUM_0, I2S_ROLE_MASTER);
    if (i2s_new_channel(&chan_cfg, &g_i2s_tx, NULL) == ESP_OK) {
        i2s_std_config_t std_cfg = {
            .clk_cfg = I2S_STD_CLK_DEFAULT_CONFIG(LUNA_AUDIO_RATE),
            .slot_cfg = I2S_STD_PHILIPS_SLOT_DEFAULT_CONFIG(I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO),
            .gpio_cfg = {
                .mclk = I2S_GPIO_UNUSED,
                .bclk = PIN_I2S_BCLK,
                .ws = PIN_I2S_LRCLK,
                .dout = PIN_I2S_DOUT,
                .din = I2S_GPIO_UNUSED
            }
        };
        if (i2s_channel_init_std_mode(g_i2s_tx, &std_cfg) == ESP_OK &&
            i2s_channel_enable(g_i2s_tx) == ESP_OK) {
            ESP_LOGI(TAG, "I2S0 audio online (MAX98357A @ %d Hz mono)", LUNA_AUDIO_RATE);
        } else {
            g_i2s_tx = NULL;
            ESP_LOGW(TAG, "I2S0 enable failed; audio muted");
        }
    }

    /* 7. Allocate PSRAM framebuffers (with internal SRAM fallback) and wire HAL struct */
    hal->top_fb = (uint16_t *)heap_caps_calloc(LUNA_TOP_W * LUNA_TOP_H, sizeof(uint16_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!hal->top_fb) {
        hal->top_fb = (uint16_t *)heap_caps_calloc(LUNA_TOP_W * LUNA_TOP_H, sizeof(uint16_t), MALLOC_CAP_8BIT);
    }
    hal->bot_fb = (uint16_t *)heap_caps_calloc(LUNA_BOT_W * LUNA_BOT_H, sizeof(uint16_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!hal->bot_fb) {
        hal->bot_fb = (uint16_t *)heap_caps_calloc(LUNA_BOT_W * LUNA_BOT_H, sizeof(uint16_t), MALLOC_CAP_8BIT);
    }
    ESP_LOGI(TAG, "Framebuffers allocated: top=%p (300 KB), bot=%p (150 KB)",
             (void *)hal->top_fb, (void *)hal->bot_fb);

    hal->lua_root = "/lua";
    hal->games_root = "/lua/games"; /* top-level games/ is staged into SPIFFS as /lua/games */
    hal->save_dir = "/lua";
    hal->get_ticks_ms = esp_get_ticks_ms;
    hal->set_brightness = esp_set_brightness;
    hal->get_platform = esp_get_platform;
    hal->flush_top = esp_flush_top;
    hal->flush_bot = esp_flush_bot;
}

static float read_axis(adc_channel_t ch) {
    if (!g_adc1) return 0.0f;
    int raw = 2048;
    if (adc_oneshot_read(g_adc1, ch, &raw) != ESP_OK) return 0.0f;
    float v = ((float)raw - 2048.0f) / 2048.0f;
    if (v > -0.08f && v < 0.08f) v = 0.0f;
    if (v < -1.0f) v = -1.0f;
    if (v > 1.0f)  v = 1.0f;
    return v;
}

void lunacade_hal_poll_input(luna_input_state_t *in) {
    if (g_pca_ok && g_pca_dev) {
        uint8_t reg = 0x00, raw_btn[2] = {0xFF, 0xFF};
        if (i2c_master_transmit_receive(g_pca_dev, &reg, 1, raw_btn, 2, 10) == ESP_OK) {
            uint16_t state = (uint16_t)(raw_btn[0] | ((uint16_t)raw_btn[1] << 8));
            in->buttons = ((uint32_t)(~state)) & 0x1FFFu;
            bool pen_down = ((state & PCA_P1_TOUCH_INT) == 0);
            in->touch_pressed = pen_down;
            if (pen_down && g_tsc_dev) {
                uint8_t cmd_x = 0xC0, cmd_y = 0xD0, bx[2] = {0}, by[2] = {0};
                if (i2c_master_transmit_receive(g_tsc_dev, &cmd_x, 1, bx, 2, 10) == ESP_OK &&
                    i2c_master_transmit_receive(g_tsc_dev, &cmd_y, 1, by, 2, 10) == ESP_OK) {
                    int rx12 = ((bx[0] << 4) | (bx[1] >> 4)) & 0xFFF;
                    int ry12 = ((by[0] << 4) | (by[1] >> 4)) & 0xFFF;
                    in->touch_x = (int16_t)((rx12 * LUNA_BOT_W) / 4096);
                    in->touch_y = (int16_t)((ry12 * LUNA_BOT_H) / 4096);
                }
            }
        } else if (!g_i2c_warned) {
            g_i2c_warned = true;
            ESP_LOGW(TAG, "PCA9555 poll NACK; suppressing further I2C poll warnings");
        }
    }

    in->lx = read_axis(ADC_CHANNEL_0);
    in->ly = read_axis(ADC_CHANNEL_1);
    in->rx = read_axis(ADC_CHANNEL_3);
    in->ry = read_axis(ADC_CHANNEL_4);
    in->lid_open = (gpio_get_level(PIN_HALL_LID) != 0);

    if (g_adc1) {
        int vbatt_raw = 3000;
        if (adc_oneshot_read(g_adc1, ADC_CHANNEL_5, &vbatt_raw) == ESP_OK && vbatt_raw > 100) {
            float vbat = ((float)vbatt_raw / 4095.0f) * 3.3f * 2.0f;
            int pct = (int)(((vbat - 3.3f) / (4.2f - 3.3f)) * 100.0f);
            if (pct < 0) pct = 0;
            if (pct > 100) pct = 100;
            in->battery_pct = (uint8_t)pct;
        } else {
            in->battery_pct = 100;
        }
    }
}

void lunacade_hal_audio_pump(void) {
    if (!g_i2s_tx) {
        vTaskDelay(pdMS_TO_TICKS(50));
        return;
    }
    int16_t buf[256];
    luna_audio_mix(buf, 256);
    size_t written = 0;
    i2s_channel_write(g_i2s_tx, buf, sizeof(buf), &written, pdMS_TO_TICKS(50));
}
