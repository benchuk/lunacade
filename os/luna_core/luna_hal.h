#ifndef LUNA_HAL_H
#define LUNA_HAL_H

#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Physical display dimensions */
#define LUNA_TOP_W          480
#define LUNA_TOP_H          320
#define LUNA_TOP_LOGICAL_W  240
#define LUNA_TOP_LOGICAL_H  160

#define LUNA_BOT_W          320
#define LUNA_BOT_H          240

#define LUNA_AUDIO_RATE     22050

/* Button bitmask (matches PCA9555 Rev 0.1 pinout order) */
typedef enum {
    LUNA_BTN_UP     = (1u << 0),
    LUNA_BTN_DOWN   = (1u << 1),
    LUNA_BTN_LEFT   = (1u << 2),
    LUNA_BTN_RIGHT  = (1u << 3),
    LUNA_BTN_A      = (1u << 4),
    LUNA_BTN_B      = (1u << 5),
    LUNA_BTN_X      = (1u << 6),
    LUNA_BTN_Y      = (1u << 7),
    LUNA_BTN_L      = (1u << 8),
    LUNA_BTN_R      = (1u << 9),
    LUNA_BTN_START  = (1u << 10),
    LUNA_BTN_SELECT = (1u << 11),
    LUNA_BTN_HOME   = (1u << 12)
} luna_btn_t;

typedef struct {
    uint32_t buttons;       /* Current frame button bitmask */
    uint32_t prev_buttons;  /* Previous frame button bitmask */
    float    lx, ly;        /* Left stick:  [-1.0, 1.0] */
    float    rx, ry;        /* Right stick: [-1.0, 1.0] */
    bool     touch_pressed; /* Bottom screen touch active */
    int16_t  touch_x;       /* 0..319 */
    int16_t  touch_y;       /* 0..239 */
    bool     lid_open;      /* DRV5032 Hall sensor */
    uint8_t  battery_pct;   /* 0..100 */
    bool     wifi_connected;
} luna_input_state_t;

typedef struct {
    uint16_t *top_fb;       /* 480x320 RGB565 */
    uint16_t *bot_fb;       /* 320x240 RGB565 */
    const char *lua_root;   /* Directory containing system/ (launcher.lua) */
    const char *games_root; /* Directory containing <game_id>/main.lua (NULL => <lua_root>/games) */
    const char *save_dir;   /* Directory for achievements/settings persistence */
    uint32_t (*get_ticks_ms)(void);
    void (*set_brightness)(uint8_t pct);
    const char *(*get_platform)(void);
    void (*flush_top)(int x1, int y1, int x2, int y2, const uint16_t *pixels);
    void (*flush_bot)(int x1, int y1, int x2, int y2, const uint16_t *pixels);
} luna_hal_t;

static inline uint16_t luna_rgb24_to_565(uint32_t rgb) {
    uint16_t r = (uint16_t)((rgb >> 16) & 0xFF);
    uint16_t g = (uint16_t)((rgb >> 8) & 0xFF);
    uint16_t b = (uint16_t)(rgb & 0xFF);
    return (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

#ifdef __cplusplus
}
#endif

#endif /* LUNA_HAL_H */
