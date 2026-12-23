/**
 * LUNACADE Dual-Screen Clamshell Desktop Simulator (SDL2 + LVGL v9 + Lua 5.4)
 * Builds cleanly on macOS (Apple Silicon / Intel) and Linux.
 */
#include <SDL.h>
#include <zlib.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include <sys/stat.h>

#include "luna_hal.h"
#include "luna_runtime.h"
#include "luna_ui.h"
#include "luna_audio.h"

#define WIN_W 960
#define WIN_H 820

/* Display positions inside the 960x820 clamshell window */
#define TOP_X 240
#define TOP_Y 58
#define BOT_X 320
#define BOT_Y 468

/* Interactive control centers */
#define LSTK_X 188
#define LSTK_Y 536
#define RSTK_X 772
#define RSTK_Y 672
#define STK_R  44

#define DPAD_X 188
#define DPAD_Y 672

#define ABXY_X 772
#define ABXY_Y 540

static uint32_t g_win_buf[WIN_W * WIN_H];
static uint16_t g_top_fb[LUNA_TOP_W * LUNA_TOP_H];
static uint16_t g_bot_fb[LUNA_BOT_W * LUNA_BOT_H];

static luna_input_state_t g_input;
static uint8_t g_brightness = 85;
static uint32_t g_sim_ticks = 0;
static bool g_headless_clock = false;

/* Compact 5x7 font for simulator chrome labels */
static const uint8_t g_sim_font[95][5] = {
    {0x00,0x00,0x00,0x00,0x00},{0x00,0x00,0x5F,0x00,0x00},{0x00,0x07,0x00,0x07,0x00},
    {0x14,0x7F,0x14,0x7F,0x14},{0x24,0x2A,0x7F,0x2A,0x12},{0x23,0x13,0x08,0x64,0x62},
    {0x36,0x49,0x55,0x22,0x50},{0x00,0x05,0x03,0x00,0x00},{0x00,0x1C,0x22,0x41,0x00},
    {0x00,0x41,0x22,0x1C,0x00},{0x14,0x08,0x3E,0x08,0x14},{0x08,0x08,0x3E,0x08,0x08},
    {0x00,0x50,0x30,0x00,0x00},{0x08,0x08,0x08,0x08,0x08},{0x00,0x60,0x60,0x00,0x00},
    {0x20,0x10,0x08,0x04,0x02},{0x3E,0x51,0x49,0x45,0x3E},{0x00,0x42,0x7F,0x40,0x00},
    {0x42,0x61,0x51,0x49,0x46},{0x21,0x41,0x45,0x4B,0x31},{0x18,0x14,0x12,0x7F,0x10},
    {0x27,0x45,0x45,0x45,0x39},{0x3C,0x4A,0x49,0x49,0x30},{0x01,0x71,0x09,0x05,0x03},
    {0x36,0x49,0x49,0x49,0x36},{0x06,0x49,0x49,0x29,0x1E},{0x00,0x36,0x36,0x00,0x00},
    {0x00,0x56,0x36,0x00,0x00},{0x08,0x14,0x22,0x41,0x00},{0x14,0x14,0x14,0x14,0x14},
    {0x00,0x41,0x22,0x14,0x08},{0x02,0x01,0x51,0x09,0x06},{0x32,0x49,0x79,0x41,0x3E},
    {0x7E,0x11,0x11,0x11,0x7E},{0x7F,0x49,0x49,0x49,0x36},{0x3E,0x41,0x41,0x41,0x22},
    {0x7F,0x41,0x41,0x22,0x1C},{0x7F,0x49,0x49,0x49,0x41},{0x7F,0x09,0x09,0x09,0x01},
    {0x3E,0x41,0x49,0x49,0x7A},{0x7F,0x08,0x08,0x08,0x7F},{0x00,0x41,0x7F,0x41,0x00},
    {0x20,0x40,0x41,0x3F,0x01},{0x7F,0x08,0x14,0x22,0x41},{0x7F,0x40,0x40,0x40,0x40},
    {0x7F,0x02,0x0C,0x02,0x7F},{0x7F,0x04,0x08,0x10,0x7F},{0x3E,0x41,0x41,0x41,0x3E},
    {0x7F,0x09,0x09,0x09,0x06},{0x3E,0x41,0x51,0x21,0x5E},{0x7F,0x09,0x19,0x29,0x46},
    {0x46,0x49,0x49,0x49,0x31},{0x01,0x01,0x7F,0x01,0x01},{0x3F,0x40,0x40,0x40,0x3F},
    {0x1F,0x20,0x40,0x20,0x1F},{0x3F,0x40,0x38,0x40,0x3F},{0x63,0x14,0x08,0x14,0x63},
    {0x07,0x08,0x70,0x08,0x07},{0x61,0x51,0x49,0x45,0x43},{0x00,0x7F,0x41,0x41,0x00},
    {0x02,0x04,0x08,0x10,0x20},{0x00,0x41,0x41,0x7F,0x00},{0x04,0x02,0x01,0x02,0x04},
    {0x40,0x40,0x40,0x40,0x40},{0x00,0x01,0x02,0x04,0x00},{0x20,0x54,0x54,0x54,0x78},
    {0x7F,0x48,0x44,0x44,0x38},{0x38,0x44,0x44,0x44,0x20},{0x38,0x44,0x44,0x48,0x7F},
    {0x38,0x54,0x54,0x54,0x18},{0x08,0x7E,0x09,0x01,0x02},{0x0C,0x52,0x52,0x52,0x3E},
    {0x7F,0x08,0x04,0x04,0x78},{0x00,0x44,0x7D,0x40,0x00},{0x20,0x40,0x44,0x3D,0x00},
    {0x7F,0x10,0x28,0x44,0x00},{0x00,0x41,0x7F,0x40,0x00},{0x7C,0x04,0x18,0x04,0x78},
    {0x7C,0x08,0x04,0x04,0x78},{0x38,0x44,0x44,0x44,0x38},{0x7C,0x14,0x14,0x14,0x08},
    {0x08,0x14,0x14,0x18,0x7C},{0x7C,0x08,0x04,0x04,0x08},{0x48,0x54,0x54,0x54,0x20},
    {0x04,0x3F,0x44,0x40,0x20},{0x3C,0x40,0x40,0x20,0x7C},{0x1C,0x20,0x40,0x20,0x1C},
    {0x3C,0x40,0x30,0x40,0x3C},{0x44,0x28,0x10,0x28,0x44},{0x0C,0x50,0x50,0x50,0x3C},
    {0x44,0x64,0x54,0x4C,0x44},{0x00,0x08,0x36,0x41,0x00},{0x00,0x00,0x7F,0x00,0x00},
    {0x00,0x41,0x36,0x08,0x00},{0x08,0x04,0x08,0x10,0x08}
};

/* ---------- Minimal Zlib-based PNG Writer (zero libpng dependency!) ---------- */
static void write_be32(uint8_t *p, uint32_t v) {
    p[0] = (uint8_t)((v >> 24) & 0xFF);
    p[1] = (uint8_t)((v >> 16) & 0xFF);
    p[2] = (uint8_t)((v >> 8)  & 0xFF);
    p[3] = (uint8_t)(v & 0xFF);
}

static void write_png_chunk(FILE *f, const char type[4], const uint8_t *data, uint32_t len) {
    uint8_t hdr[8];
    write_be32(hdr, len);
    memcpy(hdr + 4, type, 4);
    fwrite(hdr, 1, 8, f);
    if (len > 0) fwrite(data, 1, len, f);
    uLong crc = crc32(0L, Z_NULL, 0);
    crc = crc32(crc, (const Bytef *)type, 4);
    if (len > 0) crc = crc32(crc, data, len);
    uint8_t crc_b[4];
    write_be32(crc_b, (uint32_t)crc);
    fwrite(crc_b, 1, 4, f);
}

static bool save_png_argb8888(const char *path, const uint32_t *argb, int w, int h) {
    size_t raw_len = (size_t)h * (size_t)(1 + w * 3);
    uint8_t *raw = (uint8_t *)malloc(raw_len);
    if (!raw) return false;
    for (int y = 0; y < h; y++) {
        uint8_t *row = raw + (size_t)y * (size_t)(1 + w * 3);
        row[0] = 0; /* filter None */
        for (int x = 0; x < w; x++) {
            uint32_t px = argb[y * w + x];
            row[1 + x * 3 + 0] = (uint8_t)((px >> 16) & 0xFF);
            row[1 + x * 3 + 1] = (uint8_t)((px >> 8)  & 0xFF);
            row[1 + x * 3 + 2] = (uint8_t)(px & 0xFF);
        }
    }
    uLongf zlen = compressBound((uLong)raw_len);
    uint8_t *zbuf = (uint8_t *)malloc(zlen);
    if (!zbuf || compress2(zbuf, &zlen, raw, (uLong)raw_len, 6) != Z_OK) {
        free(raw); free(zbuf); return false;
    }
    free(raw);

    FILE *f = fopen(path, "wb");
    if (!f) { free(zbuf); return false; }
    static const uint8_t sig[8] = {137,80,78,71,13,10,26,10};
    fwrite(sig, 1, 8, f);
    uint8_t ihdr[13];
    write_be32(ihdr + 0, (uint32_t)w);
    write_be32(ihdr + 4, (uint32_t)h);
    ihdr[8] = 8; ihdr[9] = 2; ihdr[10] = 0; ihdr[11] = 0; ihdr[12] = 0;
    write_png_chunk(f, "IHDR", ihdr, 13);
    write_png_chunk(f, "IDAT", zbuf, (uint32_t)zlen);
    write_png_chunk(f, "IEND", NULL, 0);
    fclose(f);
    free(zbuf);
    return true;
}

/* ---------- 2D Chrome Drawing Helpers ---------- */
static inline uint32_t rgb(uint32_t hex) { return 0xFF000000u | (hex & 0xFFFFFFu); }

static void draw_rect(int x, int y, int w, int h, uint32_t hex) {
    uint32_t c = rgb(hex);
    int x0 = x < 0 ? 0 : x, y0 = y < 0 ? 0 : y;
    int x1 = x + w > WIN_W ? WIN_W : x + w;
    int y1 = y + h > WIN_H ? WIN_H : y + h;
    for (int py = y0; py < y1; py++) {
        uint32_t *row = &g_win_buf[py * WIN_W];
        for (int px = x0; px < x1; px++) row[px] = c;
    }
}

static void draw_round_rect(int x, int y, int w, int h, int r, uint32_t fill, uint32_t border) {
    uint32_t cf = rgb(fill), cb = rgb(border);
    int r2 = r * r;
    int ri = (r > 2) ? (r - 2) : 0;
    int ri2 = ri * ri;
    for (int dy = 0; dy < h; dy++) {
        int py = y + dy;
        if (py < 0 || py >= WIN_H) continue;
        for (int dx = 0; dx < w; dx++) {
            int px = x + dx;
            if (px < 0 || px >= WIN_W) continue;
            int cx = (dx < r) ? (r - dx) : ((dx >= w - r) ? (dx - (w - r - 1)) : 0);
            int cy = (dy < r) ? (r - dy) : ((dy >= h - r) ? (dy - (h - r - 1)) : 0);
            int d2 = cx * cx + cy * cy;
            if (cx > 0 && cy > 0) {
                if (d2 > r2) continue;
                g_win_buf[py * WIN_W + px] = (d2 >= ri2) ? cb : cf;
            } else {
                bool is_b = (dx < 2 || dx >= w - 2 || dy < 2 || dy >= h - 2);
                g_win_buf[py * WIN_W + px] = is_b ? cb : cf;
            }
        }
    }
}

static void draw_circle(int cx, int cy, int r, uint32_t fill, uint32_t border) {
    uint32_t cf = rgb(fill), cb = rgb(border);
    int r2 = r * r;
    int ri2 = (r - 2) * (r - 2);
    for (int dy = -r; dy <= r; dy++) {
        int py = cy + dy;
        if (py < 0 || py >= WIN_H) continue;
        for (int dx = -r; dx <= r; dx++) {
            int px = cx + dx;
            if (px < 0 || px >= WIN_W) continue;
            int d2 = dx * dx + dy * dy;
            if (d2 <= r2) {
                g_win_buf[py * WIN_W + px] = (d2 >= ri2) ? cb : cf;
            }
        }
    }
}

static void draw_text(const char *s, int x, int y, uint32_t hex, int scale) {
    uint32_t c = rgb(hex);
    int cx = x;
    for (; *s; s++) {
        unsigned char ch = (unsigned char)*s;
        if (ch < 32 || ch > 126) ch = '?';
        const uint8_t *g = g_sim_font[ch - 32];
        for (int col = 0; col < 5; col++) {
            for (int row = 0; row < 7; row++) {
                if (g[col] & (1u << row)) {
                    for (int sy = 0; sy < scale; sy++) {
                        for (int sx = 0; sx < scale; sx++) {
                            int px = cx + col * scale + sx;
                            int py = y + row * scale + sy;
                            if (px >= 0 && px < WIN_W && py >= 0 && py < WIN_H)
                                g_win_buf[py * WIN_W + px] = c;
                        }
                    }
                }
            }
        }
        cx += 6 * scale;
    }
}

static void blit_rgb565(const uint16_t *src, int sw, int sh, int dx, int dy, bool dim) {
    float bri = (float)g_brightness / 100.0f;
    if (dim) bri *= 0.25f;
    for (int y = 0; y < sh; y++) {
        uint32_t *dst_row = &g_win_buf[(dy + y) * WIN_W + dx];
        const uint16_t *src_row = &src[y * sw];
        for (int x = 0; x < sw; x++) {
            uint16_t p = src_row[x];
            uint32_t r = (uint32_t)(((p >> 11) & 0x1F) * 255 / 31);
            uint32_t g = (uint32_t)(((p >> 5)  & 0x3F) * 255 / 63);
            uint32_t b = (uint32_t)((p & 0x1F) * 255 / 31);
            if (bri < 0.99f) {
                r = (uint32_t)(r * bri);
                g = (uint32_t)(g * bri);
                b = (uint32_t)(b * bri);
            }
            dst_row[x] = 0xFF000000u | (r << 16) | (g << 8) | b;
        }
    }
}

static void render_clamshell(void) {
    /* Studio backdrop */
    draw_rect(0, 0, WIN_W, WIN_H, 0x060913);

    /* ---------- TOP LID ---------- */
    draw_round_rect(180, 14, 600, 390, 20, 0x0F1733, 0x263566);
    draw_text("LUNACADE", 204, 28, 0x3DF5FF, 2);

    /* Live telemetry badge */
    char badge[64];
    snprintf(badge, sizeof(badge), "%2d FPS | LUA %d KB",
             (int)(luna_runtime_get_fps() + 0.5f), luna_runtime_get_mem_kb());
    draw_round_rect(396, 24, 178, 24, 6, 0x080D1F, 0x1E294B);
    draw_text(badge, 410, 32, 0x94A3B8, 1);

    /* Hall Lid toggle pill */
    uint32_t lid_col = g_input.lid_open ? 0x22C55E : 0xFACC15;
    draw_round_rect(612, 24, 144, 24, 6, g_input.lid_open ? 0x0C261D : 0x2B2108, lid_col);
    draw_text(g_input.lid_open ? "LID: OPEN [H]" : "LID: CLOSED", 626, 32, lid_col, 1);

    /* Top Display bezel + 480x320 framebuffer */
    draw_round_rect(TOP_X - 4, TOP_Y - 4, LUNA_TOP_W + 8, LUNA_TOP_H + 8, 6, 0x050814, 0x3DF5FF);
    blit_rgb565(g_top_fb, LUNA_TOP_W, LUNA_TOP_H, TOP_X, TOP_Y, !g_input.lid_open);
    if (!g_input.lid_open) {
        draw_round_rect(TOP_X + 120, TOP_Y + 132, 240, 56, 8, 0x0B1026, 0xFACC15);
        draw_text("HALL LID CLOSED", TOP_X + 150, TOP_Y + 146, 0xFACC15, 2);
        draw_text("ESP32-S3 DEEP SLEEP", TOP_X + 182, TOP_Y + 170, 0x94A3B8, 1);
    }

    /* ---------- HINGE BAR + L/R SHOULDERS ---------- */
    draw_round_rect(144, 408, 672, 30, 12, 0x162044, 0x263566);
    bool l_on = (g_input.buttons & LUNA_BTN_L) != 0;
    bool r_on = (g_input.buttons & LUNA_BTN_R) != 0;
    draw_round_rect(156, 412, 88, 22, 6, l_on ? 0x3DF5FF : 0x0B1026, l_on ? 0xFFFFFF : 0x3DF5FF);
    draw_text("L [Q]", 184, 419, l_on ? 0x0B1026 : 0xE2E8F0, 1);
    draw_round_rect(716, 412, 88, 22, 6, r_on ? 0x3DF5FF : 0x0B1026, r_on ? 0xFFFFFF : 0x3DF5FF);
    draw_text("R [E]", 744, 419, r_on ? 0x0B1026 : 0xE2E8F0, 1);

    /* Status LEDs */
    draw_circle(438, 423, 5, 0x3DF5FF, 0xFFFFFF); draw_text("PWR", 448, 420, 0x94A3B8, 1);
    draw_circle(486, 423, 5, 0x22C55E, 0xFFFFFF); draw_text("WIFI", 496, 420, 0x94A3B8, 1);
    draw_circle(540, 423, 5, 0xFACC15, 0xFFFFFF); draw_text("CHG", 550, 420, 0x94A3B8, 1);

    /* ---------- BOTTOM CONTROL DECK ---------- */
    draw_round_rect(56, 442, 848, 326, 24, 0x0F1733, 0x263566);

    /* Bottom Touchscreen bezel + 320x240 LVGL framebuffer */
    draw_round_rect(BOT_X - 4, BOT_Y - 4, LUNA_BOT_W + 8, LUNA_BOT_H + 8, 6, 0x050814, 0x8B5CF6);
    blit_rgb565(g_bot_fb, LUNA_BOT_W, LUNA_BOT_H, BOT_X, BOT_Y, !g_input.lid_open);
    draw_text("3.2\" LVGL v9 TOUCHSCREEN", BOT_X + 86, BOT_Y - 16, 0x8B5CF6, 1);

    /* Left Analog Stick */
    bool l_moved = (fabsf(g_input.lx) > 0.05f || fabsf(g_input.ly) > 0.05f);
    draw_circle(LSTK_X, LSTK_Y, STK_R, 0x080D1F, l_moved ? 0x3DF5FF : 0x263566);
    draw_circle(LSTK_X, LSTK_Y, STK_R - 14, 0x0B1026, 0x162044);
    int lkx = LSTK_X + (int)(g_input.lx * 24.0f);
    int lky = LSTK_Y + (int)(g_input.ly * 24.0f);
    draw_circle(lkx, lky, 20, l_moved ? 0x1E3A5F : 0x1E294B, l_moved ? 0x3DF5FF : 0x64748B);
    draw_circle(lkx, lky, 10, 0x0F1733, l_moved ? 0x3DF5FF : 0x334155);
    draw_text("L-STICK (WASD)", LSTK_X - 42, LSTK_Y + 50, 0x94A3B8, 1);

    /* D-Pad */
    bool u_on = (g_input.buttons & LUNA_BTN_UP) != 0;
    bool d_on = (g_input.buttons & LUNA_BTN_DOWN) != 0;
    bool lf_on = (g_input.buttons & LUNA_BTN_LEFT) != 0;
    bool rt_on = (g_input.buttons & LUNA_BTN_RIGHT) != 0;
    draw_round_rect(DPAD_X - 16, DPAD_Y - 46, 32, 32, 6, u_on ? 0x3DF5FF : 0x162044, u_on ? 0xFFFFFF : 0x334155);
    draw_round_rect(DPAD_X - 16, DPAD_Y + 14, 32, 32, 6, d_on ? 0x3DF5FF : 0x162044, d_on ? 0xFFFFFF : 0x334155);
    draw_round_rect(DPAD_X - 46, DPAD_Y - 16, 32, 32, 6, lf_on ? 0x3DF5FF : 0x162044, lf_on ? 0xFFFFFF : 0x334155);
    draw_round_rect(DPAD_X + 14, DPAD_Y - 16, 32, 32, 6, rt_on ? 0x3DF5FF : 0x162044, rt_on ? 0xFFFFFF : 0x334155);
    draw_rect(DPAD_X - 15, DPAD_Y - 15, 30, 30, 0x162044);
    draw_circle(DPAD_X, DPAD_Y, 8, 0x0B1026, 0x263566);
    draw_text("U", DPAD_X - 3, DPAD_Y - 34, u_on ? 0x0B1026 : 0x94A3B8, 1);
    draw_text("D", DPAD_X - 3, DPAD_Y + 26, d_on ? 0x0B1026 : 0x94A3B8, 1);
    draw_text("L", DPAD_X - 33, DPAD_Y - 3, lf_on ? 0x0B1026 : 0x94A3B8, 1);
    draw_text("R", DPAD_X + 27, DPAD_Y - 3, rt_on ? 0x0B1026 : 0x94A3B8, 1);
    draw_text("D-PAD (ARROWS)", DPAD_X - 42, DPAD_Y + 54, 0x94A3B8, 1);

    /* A / B / X / Y Diamond */
    struct { int x, y; const char *lbl; uint32_t col; luna_btn_t btn; } face[4] = {
        { ABXY_X + 34, ABXY_Y,      "A", 0x3DF5FF, LUNA_BTN_A },
        { ABXY_X,      ABXY_Y + 34, "B", 0xEC4899, LUNA_BTN_B },
        { ABXY_X,      ABXY_Y - 34, "X", 0x8B5CF6, LUNA_BTN_X },
        { ABXY_X - 34, ABXY_Y,      "Y", 0xFACC15, LUNA_BTN_Y },
    };
    for (int i = 0; i < 4; i++) {
        bool on = (g_input.buttons & face[i].btn) != 0;
        draw_circle(face[i].x, face[i].y, 20, on ? face[i].col : 0x162044, on ? 0xFFFFFF : face[i].col);
        draw_text(face[i].lbl, face[i].x - 5, face[i].y - 6, on ? 0x0B1026 : face[i].col, 2);
    }
    draw_text("A/B/X/Y (Z/X/C/V)", ABXY_X - 50, ABXY_Y + 60, 0x94A3B8, 1);

    /* Right Analog Stick */
    bool r_moved = (fabsf(g_input.rx) > 0.05f || fabsf(g_input.ry) > 0.05f);
    draw_circle(RSTK_X, RSTK_Y, STK_R, 0x080D1F, r_moved ? 0xEC4899 : 0x263566);
    draw_circle(RSTK_X, RSTK_Y, STK_R - 14, 0x0B1026, 0x162044);
    int rkx = RSTK_X + (int)(g_input.rx * 24.0f);
    int rky = RSTK_Y + (int)(g_input.ry * 24.0f);
    draw_circle(rkx, rky, 20, r_moved ? 0x3D1432 : 0x1E294B, r_moved ? 0xEC4899 : 0x64748B);
    draw_circle(rkx, rky, 10, 0x0F1733, r_moved ? 0xEC4899 : 0x334155);
    draw_text("R-STICK (TFGH)", RSTK_X - 42, RSTK_Y + 50, 0x94A3B8, 1);

    /* SELECT / HOME / START pills */
    bool sel_on = (g_input.buttons & LUNA_BTN_SELECT) != 0;
    bool hom_on = (g_input.buttons & LUNA_BTN_HOME) != 0;
    bool sta_on = (g_input.buttons & LUNA_BTN_START) != 0;
    draw_round_rect(334, 722, 82, 26, 12, sel_on ? 0x3DF5FF : 0x162044, sel_on ? 0xFFFFFF : 0x334155);
    draw_text("SELECT", 356, 731, sel_on ? 0x0B1026 : 0xE2E8F0, 1);
    draw_round_rect(438, 722, 84, 26, 12, hom_on ? 0x8B5CF6 : 0x1E1644, hom_on ? 0xFFFFFF : 0x8B5CF6);
    draw_text("HOME", 468, 731, 0xFFFFFF, 1);
    draw_round_rect(544, 722, 82, 26, 12, sta_on ? 0x3DF5FF : 0x162044, sta_on ? 0xFFFFFF : 0x334155);
    draw_text("START", 570, 731, sta_on ? 0x0B1026 : 0xE2E8F0, 1);

    /* Footer shortcut legend */
    draw_round_rect(56, 776, 848, 32, 8, 0x0B1026, 0x1E294B);
    draw_text("WASD: L-Stick | Arrows: D-Pad | Z/X/C/V or J/K/U/I: A/B/X/Y | T/F/G/H: R-Stick | Q/E: L/R | Enter: Start | Esc: Home | F12: Shot",
              88, 788, 0x94A3B8, 1);
}

/* ---------- HAL Callbacks ---------- */
static uint32_t hal_get_ticks_ms(void) {
    return g_headless_clock ? g_sim_ticks : SDL_GetTicks();
}
static void hal_set_brightness(uint8_t pct) { g_brightness = pct; }
static const char *hal_get_platform(void) {
#ifdef __APPLE__
    return "macOS SDL2 Sim";
#else
    return "Linux SDL2 Sim";
#endif
}

static void audio_cb(void *userdata, Uint8 *stream, int len) {
    (void)userdata;
    luna_audio_mix((int16_t *)stream, (size_t)(len / 2));
}

static bool pt_in_rect(int px, int py, int x, int y, int w, int h) {
    return px >= x && px < x + w && py >= y && py < y + h;
}
static bool pt_in_circle(int px, int py, int cx, int cy, int r) {
    int dx = px - cx, dy = py - cy;
    return (dx * dx + dy * dy) <= r * r;
}

static bool dir_exists(const char *p) {
    struct stat st;
    return stat(p, &st) == 0 && S_ISDIR(st.st_mode);
}

int main(int argc, char **argv) {
    const char *lua_root = NULL;
    const char *boot_tab = "home";
    const char *launch_game = NULL;
    const char *screenshot_path = NULL;
    const char *demo_input = NULL;
    int max_frames = -1;

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--lua-root") == 0 && i + 1 < argc) lua_root = argv[++i];
        else if (strcmp(argv[i], "--tab") == 0 && i + 1 < argc) boot_tab = argv[++i];
        else if (strcmp(argv[i], "--launch") == 0 && i + 1 < argc) launch_game = argv[++i];
        else if (strcmp(argv[i], "--screenshot") == 0 && i + 1 < argc) screenshot_path = argv[++i];
        else if (strcmp(argv[i], "--demo-input") == 0 && i + 1 < argc) demo_input = argv[++i];
        else if (strcmp(argv[i], "--frames") == 0 && i + 1 < argc) max_frames = atoi(argv[++i]);
    }

    /* Auto-detect lua_root if not passed */
    const char *candidates[] = { "../lua", "../../lua", "./lua", "os/lua" };
    if (!lua_root) {
        for (size_t i = 0; i < sizeof(candidates)/sizeof(candidates[0]); i++) {
            if (dir_exists(candidates[i])) { lua_root = candidates[i]; break; }
        }
        if (!lua_root) lua_root = "../lua";
    }

    /* Games live in the top-level games/ folder beside os/.
       --games-root <dir> overrides; otherwise use <lua_root>/games if it exists
       (legacy layout), else <lua_root>/../../games (repo root, next to os/). */
    const char *games_root = NULL;
    static char games_buf_a[600], games_buf_b[600];
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--games-root") == 0 && i + 1 < argc) games_root = argv[++i];
    }
    if (!games_root) {
        snprintf(games_buf_a, sizeof(games_buf_a), "%s/games", lua_root);
        snprintf(games_buf_b, sizeof(games_buf_b), "%s/../../games", lua_root);
        if (dir_exists(games_buf_a)) games_root = games_buf_a;
        else if (dir_exists(games_buf_b)) games_root = games_buf_b;
        else games_root = games_buf_a;
    }
    printf("[Sim] lua-root: %s | games-root: %s\n", lua_root, games_root);

    bool headless = (max_frames > 0 && screenshot_path != NULL);
    g_headless_clock = headless;

    Uint32 sdl_flags = SDL_INIT_VIDEO | (headless ? 0 : SDL_INIT_AUDIO);
    if (SDL_Init(sdl_flags) != 0) {
        fprintf(stderr, "SDL_Init failed: %s\n", SDL_GetError());
        return 1;
    }

    SDL_Window *win = NULL;
    SDL_Renderer *ren = NULL;
    SDL_Texture *tex = NULL;
    SDL_AudioDeviceID adev = 0;

    if (!headless) {
        win = SDL_CreateWindow("LUNACADE — LunaOS Clamshell Simulator",
                               SDL_WINDOWPOS_CENTERED, SDL_WINDOWPOS_CENTERED,
                               WIN_W, WIN_H, SDL_WINDOW_SHOWN);
        if (!win) {
            fprintf(stderr, "SDL_CreateWindow failed: %s\n", SDL_GetError());
            SDL_Quit();
            return 1;
        }
        ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_ACCELERATED | SDL_RENDERER_PRESENTVSYNC);
        if (!ren) ren = SDL_CreateRenderer(win, -1, SDL_RENDERER_SOFTWARE);
        tex = SDL_CreateTexture(ren, SDL_PIXELFORMAT_ARGB8888, SDL_TEXTUREACCESS_STREAMING, WIN_W, WIN_H);

        SDL_AudioSpec want, have;
        SDL_zero(want);
        want.freq = LUNA_AUDIO_RATE;
        want.format = AUDIO_S16SYS;
        want.channels = 1;
        want.samples = 512;
        want.callback = audio_cb;
        adev = SDL_OpenAudioDevice(NULL, 0, &want, &have, 0);
        if (adev) SDL_PauseAudioDevice(adev, 0);
    }

    memset(&g_input, 0, sizeof(g_input));
    g_input.lid_open = true;
    g_input.battery_pct = 94;
    g_input.wifi_connected = true;

    luna_hal_t hal;
    memset(&hal, 0, sizeof(hal));
    hal.top_fb = g_top_fb;
    hal.bot_fb = g_bot_fb;
    hal.lua_root = lua_root;
    hal.games_root = games_root;
    hal.save_dir = "/tmp";
    hal.get_ticks_ms = hal_get_ticks_ms;
    hal.set_brightness = hal_set_brightness;
    hal.get_platform = hal_get_platform;

    luna_runtime_init(&hal, &g_input, boot_tab);
    if (launch_game) {
        luna_runtime_launch_game(launch_game);
    }

    bool running = true;
    int drag_mode = 0; /* 0=none, 1=touch, 2=lstick, 3=rstick */
    uint32_t mouse_btns = 0;
    uint32_t last_ms = hal_get_ticks_ms();
    int frame = 0;

    while (running) {
        g_input.prev_buttons = g_input.buttons;

        SDL_Event ev;
        while (SDL_PollEvent(&ev)) {
            if (ev.type == SDL_QUIT) {
                running = false;
            } else if (ev.type == SDL_KEYDOWN && !ev.key.repeat) {
                if (ev.key.keysym.sym == SDLK_h) {
                    g_input.lid_open = !g_input.lid_open;
                } else if (ev.key.keysym.sym == SDLK_F12) {
                    save_png_argb8888("lunacade_screenshot.png", g_win_buf, WIN_W, WIN_H);
                    printf("[Sim] Saved lunacade_screenshot.png\n");
                }
            } else if (ev.type == SDL_MOUSEBUTTONDOWN && ev.button.button == SDL_BUTTON_LEFT) {
                int mx = ev.button.x, my = ev.button.y;
                if (pt_in_rect(mx, my, BOT_X, BOT_Y, LUNA_BOT_W, LUNA_BOT_H)) {
                    drag_mode = 1;
                    g_input.touch_pressed = true;
                    g_input.touch_x = (int16_t)(mx - BOT_X);
                    g_input.touch_y = (int16_t)(my - BOT_Y);
                } else if (pt_in_circle(mx, my, LSTK_X, LSTK_Y, STK_R + 12)) {
                    drag_mode = 2;
                } else if (pt_in_circle(mx, my, RSTK_X, RSTK_Y, STK_R + 12)) {
                    drag_mode = 3;
                } else if (pt_in_rect(mx, my, 612, 24, 144, 24)) {
                    g_input.lid_open = !g_input.lid_open;
                }
            } else if (ev.type == SDL_MOUSEWHEEL) {
                /* Mouse wheel over the bottom touchscreen scrolls LVGL scrollable lists */
                int wx = 0, wy = 0;
                SDL_GetMouseState(&wx, &wy);
                if (pt_in_rect(wx, wy, BOT_X, BOT_Y, LUNA_BOT_W, LUNA_BOT_H)) {
                    float wy_amt = ev.wheel.preciseY;
                    if (ev.wheel.direction == SDL_MOUSEWHEEL_FLIPPED) wy_amt = -wy_amt;
                    /* SDL: +Y = wheel away (scroll up); LVGL: +dy scrolls toward the top */
                    luna_ui_wheel_scroll(1, wx - BOT_X, wy - BOT_Y, (int)(wy_amt * 36.0f));
                }
            } else if (ev.type == SDL_MOUSEBUTTONUP && ev.button.button == SDL_BUTTON_LEFT) {
                drag_mode = 0;
                g_input.touch_pressed = false;
                mouse_btns = 0;
            }
        }

        /* Poll live mouse position for held virtual buttons / sticks / touch */
        int mx = 0, my = 0;
        Uint32 mb = SDL_GetMouseState(&mx, &my);
        bool mdown = (mb & SDL_BUTTON(SDL_BUTTON_LEFT)) != 0;
        mouse_btns = 0;
        float mlx = 0, mly = 0, mrx = 0, mry = 0;

        if (mdown) {
            if (drag_mode == 1) {
                int tx = mx - BOT_X, ty = my - BOT_Y;
                if (tx < 0) { tx = 0; } if (tx >= LUNA_BOT_W) { tx = LUNA_BOT_W - 1; }
                if (ty < 0) { ty = 0; } if (ty >= LUNA_BOT_H) { ty = LUNA_BOT_H - 1; }
                g_input.touch_pressed = true;
                g_input.touch_x = (int16_t)tx;
                g_input.touch_y = (int16_t)ty;
            } else if (drag_mode == 2) {
                float dx = (float)(mx - LSTK_X) / 28.0f, dy = (float)(my - LSTK_Y) / 28.0f;
                float m = sqrtf(dx * dx + dy * dy);
                if (m > 1.0f) { dx /= m; dy /= m; }
                mlx = dx; mly = dy;
            } else if (drag_mode == 3) {
                float dx = (float)(mx - RSTK_X) / 28.0f, dy = (float)(my - RSTK_Y) / 28.0f;
                float m = sqrtf(dx * dx + dy * dy);
                if (m > 1.0f) { dx /= m; dy /= m; }
                mrx = dx; mry = dy;
            } else {
                if (pt_in_rect(mx, my, 156, 412, 88, 22)) mouse_btns |= LUNA_BTN_L;
                if (pt_in_rect(mx, my, 716, 412, 88, 22)) mouse_btns |= LUNA_BTN_R;
                if (pt_in_rect(mx, my, DPAD_X - 16, DPAD_Y - 46, 32, 32)) mouse_btns |= LUNA_BTN_UP;
                if (pt_in_rect(mx, my, DPAD_X - 16, DPAD_Y + 14, 32, 32)) mouse_btns |= LUNA_BTN_DOWN;
                if (pt_in_rect(mx, my, DPAD_X - 46, DPAD_Y - 16, 32, 32)) mouse_btns |= LUNA_BTN_LEFT;
                if (pt_in_rect(mx, my, DPAD_X + 14, DPAD_Y - 16, 32, 32)) mouse_btns |= LUNA_BTN_RIGHT;
                if (pt_in_circle(mx, my, ABXY_X + 34, ABXY_Y, 22)) mouse_btns |= LUNA_BTN_A;
                if (pt_in_circle(mx, my, ABXY_X, ABXY_Y + 34, 22)) mouse_btns |= LUNA_BTN_B;
                if (pt_in_circle(mx, my, ABXY_X, ABXY_Y - 34, 22)) mouse_btns |= LUNA_BTN_X;
                if (pt_in_circle(mx, my, ABXY_X - 34, ABXY_Y, 22)) mouse_btns |= LUNA_BTN_Y;
                if (pt_in_rect(mx, my, 334, 722, 82, 26)) mouse_btns |= LUNA_BTN_SELECT;
                if (pt_in_rect(mx, my, 438, 722, 84, 26)) mouse_btns |= LUNA_BTN_HOME;
                if (pt_in_rect(mx, my, 544, 722, 82, 26)) mouse_btns |= LUNA_BTN_START;
            }
        }

        /* Keyboard polling */
        const Uint8 *ks = SDL_GetKeyboardState(NULL);
        uint32_t kb = 0;
        if (ks[SDL_SCANCODE_UP])     kb |= LUNA_BTN_UP;
        if (ks[SDL_SCANCODE_DOWN])   kb |= LUNA_BTN_DOWN;
        if (ks[SDL_SCANCODE_LEFT])   kb |= LUNA_BTN_LEFT;
        if (ks[SDL_SCANCODE_RIGHT])  kb |= LUNA_BTN_RIGHT;
        if (ks[SDL_SCANCODE_Z] || ks[SDL_SCANCODE_J]) kb |= LUNA_BTN_A;
        if (ks[SDL_SCANCODE_X] || ks[SDL_SCANCODE_K]) kb |= LUNA_BTN_B;
        if (ks[SDL_SCANCODE_C] || ks[SDL_SCANCODE_U]) kb |= LUNA_BTN_X;
        if (ks[SDL_SCANCODE_V] || ks[SDL_SCANCODE_I]) kb |= LUNA_BTN_Y;
        if (ks[SDL_SCANCODE_Q])      kb |= LUNA_BTN_L;
        if (ks[SDL_SCANCODE_E])      kb |= LUNA_BTN_R;
        if (ks[SDL_SCANCODE_RETURN]) kb |= LUNA_BTN_START;
        if (ks[SDL_SCANCODE_TAB])    kb |= LUNA_BTN_SELECT;
        if (ks[SDL_SCANCODE_ESCAPE]) kb |= LUNA_BTN_HOME;

        float klx = (ks[SDL_SCANCODE_D] ? 1.0f : 0.0f) - (ks[SDL_SCANCODE_A] ? 1.0f : 0.0f);
        float kly = (ks[SDL_SCANCODE_S] ? 1.0f : 0.0f) - (ks[SDL_SCANCODE_W] ? 1.0f : 0.0f);
        float krx = (ks[SDL_SCANCODE_H] ? 1.0f : 0.0f) - (ks[SDL_SCANCODE_F] ? 1.0f : 0.0f);
        float kry = (ks[SDL_SCANCODE_G] ? 1.0f : 0.0f) - (ks[SDL_SCANCODE_T] ? 1.0f : 0.0f);

        g_input.buttons = kb | mouse_btns;
        g_input.lx = (drag_mode == 2) ? mlx : klx;
        g_input.ly = (drag_mode == 2) ? mly : kly;
        g_input.rx = (drag_mode == 3) ? mrx : krx;
        g_input.ry = (drag_mode == 3) ? mry : kry;

        /* Optional scripted demo inputs for automated screenshot verification */
        if (demo_input) {
            if (strcmp(demo_input, "gameplay") == 0) {
                g_input.lx = 0.45f;
                g_input.ly = sinf((float)frame * 0.08f) * 0.65f;
                g_input.rx = 0.95f;
                g_input.ry = -0.15f;
                g_input.buttons = LUNA_BTN_A;
                if (frame == 35) g_input.buttons |= LUNA_BTN_B;
            } else if (strcmp(demo_input, "luna_obby") == 0) {
                g_input.lx = 0.0f;
                g_input.ly = 0.0f;
                g_input.buttons = (frame >= 8) ? LUNA_BTN_RIGHT : 0;
                /* Hop cleanly across Stage 1 rainbow blocks, grabbing gems & double-jumping toward CP2 */
                if ((frame >= 24 && frame <= 38) ||
                    (frame >= 54 && frame <= 68) ||
                    (frame >= 86 && frame <= 100) ||
                    (frame >= 118 && frame <= 130)) {
                    g_input.buttons |= LUNA_BTN_A;
                }
                if (frame == 136) {
                    g_input.buttons |= LUNA_BTN_A; /* mid-air double jump with cyan sparkles */
                }
            } else if (strcmp(demo_input, "home_obby") == 0) {
                g_input.lx = 0.0f;
                g_input.ly = 0.0f;
                g_input.buttons = 0; /* LUNA OBBY is the first entry in the vertical list */
            } else if (strcmp(demo_input, "home_doom") == 0) {
                g_input.lx = 0.0f;
                g_input.ly = 0.0f;
                /* Vertical list: one DOWN press moves LUNA OBBY -> LUNA DOOM,
                   and the list smoothly scrolls so the selected LUNA DOOM card is in view */
                g_input.buttons = (frame == 12) ? LUNA_BTN_DOWN : 0;
            } else if (strcmp(demo_input, "luna_doom") == 0) {
                g_input.lx = 0.0f;
                g_input.ly = 0.0f;
                g_input.buttons = 0;
                /* Walk down opening corridor, grab Shotgun crate, then fire a blast at advancing zombies */
                if (frame >= 5 && frame <= 55) {
                    g_input.buttons |= LUNA_BTN_UP;
                }
                if (frame >= 60 && frame <= 65) {
                    g_input.buttons |= LUNA_BTN_A;
                }
            } else if (strcmp(demo_input, "tester") == 0) {
                g_input.lx = 0.72f;
                g_input.ly = -0.48f;
                g_input.rx = -0.60f;
                g_input.ry = 0.55f;
                g_input.buttons = LUNA_BTN_A | LUNA_BTN_X | LUNA_BTN_UP | LUNA_BTN_Y;
                g_input.touch_pressed = true;
                g_input.touch_x = 168;
                g_input.touch_y = 124;
            }
        }

        uint32_t dt_ms = 16;
        if (headless) {
            g_sim_ticks += 16;
        } else {
            uint32_t now = SDL_GetTicks();
            dt_ms = now - last_ms;
            if (dt_ms < 1) dt_ms = 1;
            if (dt_ms > 50) dt_ms = 50;
            last_ms = now;
        }

        luna_runtime_step((float)dt_ms / 1000.0f, dt_ms);
        render_clamshell();

        if (!headless && ren && tex) {
            SDL_UpdateTexture(tex, NULL, g_win_buf, WIN_W * (int)sizeof(uint32_t));
            SDL_RenderClear(ren);
            SDL_RenderCopy(ren, tex, NULL, NULL);
            SDL_RenderPresent(ren);
            SDL_Delay(1);
        }

        frame++;
        if (max_frames > 0 && frame >= max_frames) {
            if (screenshot_path) {
                if (save_png_argb8888(screenshot_path, g_win_buf, WIN_W, WIN_H)) {
                    printf("[Sim] Saved screenshot: %s (%d frames)\n", screenshot_path, frame);
                } else {
                    fprintf(stderr, "[Sim] Failed to save screenshot: %s\n", screenshot_path);
                }
            }
            running = false;
        }
    }

    luna_runtime_shutdown();
    if (adev) SDL_CloseAudioDevice(adev);
    if (tex) SDL_DestroyTexture(tex);
    if (ren) SDL_DestroyRenderer(ren);
    if (win) SDL_DestroyWindow(win);
    SDL_Quit();
    return 0;
}
