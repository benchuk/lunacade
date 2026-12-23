#include "luna_gfx.h"
#include <stdlib.h>
#include <string.h>
#include <math.h>
#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#endif

typedef struct {
    int w;
    int h;
    uint16_t *pixels;
    uint8_t  *mask;   /* 1 = opaque, 0 = transparent */
} luna_sprite_t;

static luna_hal_t *g_hal = NULL;
static uint16_t g_top_logical[LUNA_TOP_LOGICAL_W * LUNA_TOP_LOGICAL_H];
static luna_screen_t g_active_screen = LUNA_SCREEN_TOP;
static int  g_top_w = LUNA_TOP_LOGICAL_W;
static int  g_top_h = LUNA_TOP_LOGICAL_H;
static bool g_top_dirty = false;

static int g_cam_x = 0;
static int g_cam_y = 0;
static int g_shake_mag = 0;
static int g_shake_ox = 0;
static int g_shake_oy = 0;
static uint32_t g_rng = 0x1337C0DEu;

static luna_sprite_t g_sprites[LUNA_MAX_SPRITES];
static int g_sprite_count = 0;

/* Raycaster 64x64 procedural textures (4 wall + floor + ceiling) & depth buffer */
#define TEX_SIZE 64
#define TEX_MASK 63
#define NUM_WALL_TEX 4
static uint16_t *g_tex_wall[NUM_WALL_TEX] = {NULL, NULL, NULL, NULL};
static uint16_t *g_tex_floor = NULL;
static uint16_t *g_tex_ceil  = NULL;
static bool      g_tex_ready = false;
static float     g_zbuf[LUNA_TOP_W];

/* Compact 5x7 ASCII font (chars 32..126), 5 column bytes per glyph (LSB = top row) */
static const uint8_t g_font5x7[95][5] = {
    {0x00,0x00,0x00,0x00,0x00}, /* ' ' */
    {0x00,0x00,0x5F,0x00,0x00}, /* '!' */
    {0x00,0x07,0x00,0x07,0x00}, /* '"' */
    {0x14,0x7F,0x14,0x7F,0x14}, /* '#' */
    {0x24,0x2A,0x7F,0x2A,0x12}, /* '$' */
    {0x23,0x13,0x08,0x64,0x62}, /* '%' */
    {0x36,0x49,0x55,0x22,0x50}, /* '&' */
    {0x00,0x05,0x03,0x00,0x00}, /* ''' */
    {0x00,0x1C,0x22,0x41,0x00}, /* '(' */
    {0x00,0x41,0x22,0x1C,0x00}, /* ')' */
    {0x14,0x08,0x3E,0x08,0x14}, /* '*' */
    {0x08,0x08,0x3E,0x08,0x08}, /* '+' */
    {0x00,0x50,0x30,0x00,0x00}, /* ',' */
    {0x08,0x08,0x08,0x08,0x08}, /* '-' */
    {0x00,0x60,0x60,0x00,0x00}, /* '.' */
    {0x20,0x10,0x08,0x04,0x02}, /* '/' */
    {0x3E,0x51,0x49,0x45,0x3E}, /* '0' */
    {0x00,0x42,0x7F,0x40,0x00}, /* '1' */
    {0x42,0x61,0x51,0x49,0x46}, /* '2' */
    {0x21,0x41,0x45,0x4B,0x31}, /* '3' */
    {0x18,0x14,0x12,0x7F,0x10}, /* '4' */
    {0x27,0x45,0x45,0x45,0x39}, /* '5' */
    {0x3C,0x4A,0x49,0x49,0x30}, /* '6' */
    {0x01,0x71,0x09,0x05,0x03}, /* '7' */
    {0x36,0x49,0x49,0x49,0x36}, /* '8' */
    {0x06,0x49,0x49,0x29,0x1E}, /* '9' */
    {0x00,0x36,0x36,0x00,0x00}, /* ':' */
    {0x00,0x56,0x36,0x00,0x00}, /* ';' */
    {0x08,0x14,0x22,0x41,0x00}, /* '<' */
    {0x14,0x14,0x14,0x14,0x14}, /* '=' */
    {0x00,0x41,0x22,0x14,0x08}, /* '>' */
    {0x02,0x01,0x51,0x09,0x06}, /* '?' */
    {0x32,0x49,0x79,0x41,0x3E}, /* '@' */
    {0x7E,0x11,0x11,0x11,0x7E}, /* 'A' */
    {0x7F,0x49,0x49,0x49,0x36}, /* 'B' */
    {0x3E,0x41,0x41,0x41,0x22}, /* 'C' */
    {0x7F,0x41,0x41,0x22,0x1C}, /* 'D' */
    {0x7F,0x49,0x49,0x49,0x41}, /* 'E' */
    {0x7F,0x09,0x09,0x09,0x01}, /* 'F' */
    {0x3E,0x41,0x49,0x49,0x7A}, /* 'G' */
    {0x7F,0x08,0x08,0x08,0x7F}, /* 'H' */
    {0x00,0x41,0x7F,0x41,0x00}, /* 'I' */
    {0x20,0x40,0x41,0x3F,0x01}, /* 'J' */
    {0x7F,0x08,0x14,0x22,0x41}, /* 'K' */
    {0x7F,0x40,0x40,0x40,0x40}, /* 'L' */
    {0x7F,0x02,0x0C,0x02,0x7F}, /* 'M' */
    {0x7F,0x04,0x08,0x10,0x7F}, /* 'N' */
    {0x3E,0x41,0x41,0x41,0x3E}, /* 'O' */
    {0x7F,0x09,0x09,0x09,0x06}, /* 'P' */
    {0x3E,0x41,0x51,0x21,0x5E}, /* 'Q' */
    {0x7F,0x09,0x19,0x29,0x46}, /* 'R' */
    {0x46,0x49,0x49,0x49,0x31}, /* 'S' */
    {0x01,0x01,0x7F,0x01,0x01}, /* 'T' */
    {0x3F,0x40,0x40,0x40,0x3F}, /* 'U' */
    {0x1F,0x20,0x40,0x20,0x1F}, /* 'V' */
    {0x3F,0x40,0x38,0x40,0x3F}, /* 'W' */
    {0x63,0x14,0x08,0x14,0x63}, /* 'X' */
    {0x07,0x08,0x70,0x08,0x07}, /* 'Y' */
    {0x61,0x51,0x49,0x45,0x43}, /* 'Z' */
    {0x00,0x7F,0x41,0x41,0x00}, /* '[' */
    {0x02,0x04,0x08,0x10,0x20}, /* '\' */
    {0x00,0x41,0x41,0x7F,0x00}, /* ']' */
    {0x04,0x02,0x01,0x02,0x04}, /* '^' */
    {0x40,0x40,0x40,0x40,0x40}, /* '_' */
    {0x00,0x01,0x02,0x04,0x00}, /* '`' */
    {0x20,0x54,0x54,0x54,0x78}, /* 'a' */
    {0x7F,0x48,0x44,0x44,0x38}, /* 'b' */
    {0x38,0x44,0x44,0x44,0x20}, /* 'c' */
    {0x38,0x44,0x44,0x48,0x7F}, /* 'd' */
    {0x38,0x54,0x54,0x54,0x18}, /* 'e' */
    {0x08,0x7E,0x09,0x01,0x02}, /* 'f' */
    {0x0C,0x52,0x52,0x52,0x3E}, /* 'g' */
    {0x7F,0x08,0x04,0x04,0x78}, /* 'h' */
    {0x00,0x44,0x7D,0x40,0x00}, /* 'i' */
    {0x20,0x40,0x44,0x3D,0x00}, /* 'j' */
    {0x7F,0x10,0x28,0x44,0x00}, /* 'k' */
    {0x00,0x41,0x7F,0x40,0x00}, /* 'l' */
    {0x7C,0x04,0x18,0x04,0x78}, /* 'm' */
    {0x7C,0x08,0x04,0x04,0x78}, /* 'n' */
    {0x38,0x44,0x44,0x44,0x38}, /* 'o' */
    {0x7C,0x14,0x14,0x14,0x08}, /* 'p' */
    {0x08,0x14,0x14,0x18,0x7C}, /* 'q' */
    {0x7C,0x08,0x04,0x04,0x08}, /* 'r' */
    {0x48,0x54,0x54,0x54,0x20}, /* 's' */
    {0x04,0x3F,0x44,0x40,0x20}, /* 't' */
    {0x3C,0x40,0x40,0x20,0x7C}, /* 'u' */
    {0x1C,0x20,0x40,0x20,0x1C}, /* 'v' */
    {0x3C,0x40,0x30,0x40,0x3C}, /* 'w' */
    {0x44,0x28,0x10,0x28,0x44}, /* 'x' */
    {0x0C,0x50,0x50,0x50,0x3C}, /* 'y' */
    {0x44,0x64,0x54,0x4C,0x44}, /* 'z' */
    {0x00,0x08,0x36,0x41,0x00}, /* '{' */
    {0x00,0x00,0x7F,0x00,0x00}, /* '|' */
    {0x00,0x41,0x36,0x08,0x00}, /* '}' */
    {0x08,0x04,0x08,0x10,0x08}, /* '~' */
};

static inline uint32_t xorshift32(void) {
    uint32_t x = g_rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    g_rng = x;
    return x;
}

static inline uint16_t *active_buf(int *w, int *h) {
    if (g_active_screen == LUNA_SCREEN_TOP) {
        *w = g_top_w;
        *h = g_top_h;
        g_top_dirty = true;
        if (g_top_w == LUNA_TOP_W && g_top_h == LUNA_TOP_H) {
            return g_hal ? g_hal->top_fb : NULL;
        }
        return g_top_logical;
    } else {
        *w = LUNA_BOT_W;
        *h = LUNA_BOT_H;
        return g_hal ? g_hal->bot_fb : NULL;
    }
}

static inline void put_px_raw(uint16_t *buf, int bw, int bh, int x, int y, uint16_t c) {
    if (x >= 0 && x < bw && y >= 0 && y < bh) {
        buf[y * bw + x] = c;
    }
}

static inline uint16_t blend565(uint16_t dst, uint16_t src, int alpha) {
    if (alpha <= 0) return dst;
    if (alpha >= 255) return src;
    int inv = 255 - alpha;
    int dr = (dst >> 11) & 31, dg = (dst >> 5) & 63, db = dst & 31;
    int sr = (src >> 11) & 31, sg = (src >> 5) & 63, sb = src & 31;
    int r = (dr * inv + sr * alpha + 127) / 255;
    int g = (dg * inv + sg * alpha + 127) / 255;
    int b = (db * inv + sb * alpha + 127) / 255;
    return (uint16_t)((r << 11) | (g << 5) | b);
}

static inline uint16_t shade565(uint16_t c, int shade256, int warm_boost) {
    int r = (c >> 11) & 31;
    int g = (c >> 5) & 63;
    int b = c & 31;
    r = (r * shade256) >> 8;
    g = (g * shade256) >> 8;
    b = (b * shade256) >> 8;
    if (warm_boost > 0) {
        r += (warm_boost >> 3);
        g += (warm_boost >> 3);
        b += (warm_boost >> 5);
    }
    if (r > 31) r = 31;
    if (g > 63) g = 63;
    if (b > 31) b = 31;
    return (uint16_t)((r << 11) | (g << 5) | b);
}

static inline uint16_t rgb_clamp_565(int r, int g, int b) {
    if (r < 0) r = 0; else if (r > 255) r = 255;
    if (g < 0) g = 0; else if (g > 255) g = 255;
    if (b < 0) b = 0; else if (b > 255) b = 255;
    return (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

static inline uint32_t tex_hash(int x, int y, uint32_t seed) {
    uint32_t h = ((uint32_t)x * 374761393u + (uint32_t)y * 668265263u) ^ seed;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}

static uint16_t *alloc_tex64(void) {
    size_t sz = TEX_SIZE * TEX_SIZE * sizeof(uint16_t);
#ifdef ESP_PLATFORM
    uint16_t *p = (uint16_t *)heap_caps_malloc(sz, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!p) p = (uint16_t *)heap_caps_malloc(sz, MALLOC_CAP_8BIT);
    return p;
#else
    return (uint16_t *)malloc(sz);
#endif
}

static void ensure_raycast_textures(void) {
    if (g_tex_ready) return;
    for (int i = 0; i < NUM_WALL_TEX; i++) {
        g_tex_wall[i] = alloc_tex64();
        if (!g_tex_wall[i]) return;
    }
    g_tex_floor = alloc_tex64();
    g_tex_ceil  = alloc_tex64();
    if (!g_tex_floor || !g_tex_ceil) return;

    for (int y = 0; y < TEX_SIZE; y++) {
        for (int x = 0; x < TEX_SIZE; x++) {
            int n1 = (int)(tex_hash(x, y, 0x11A5u) & 31) - 16;
            int n2 = (int)(tex_hash(x >> 1, y >> 1, 0x77C3u) & 31) - 16;

            /* Texture 1 (idx 0): Riveted Steel Bunker Wall */
            {
                int r = 74 + (n1 >> 2) + (n2 >> 2);
                int g = 84 + (n1 >> 2) + (n2 >> 2);
                int b = 102 + (n1 >> 2) + (n2 >> 2);
                int brush = (int)(tex_hash(x, 0, 0x551u) & 15) - 8;
                r += brush; g += brush; b += brush;
                if (y < 5 || y > 58) { r -= 18; g -= 18; b -= 16; }
                if (y == 5 || y == 58) { r += 26; g += 28; b += 32; }
                if (x == 0 || x == 31 || x == 32 || y == 31 || y == 32) {
                    r -= 38; g -= 40; b -= 44;
                } else if (x == 1 || x == 33 || y == 33) {
                    r += 22; g += 24; b += 26;
                }
                int lx = x & 31, ly = y & 31;
                if ((lx >= 4 && lx <= 6 && ly >= 4 && ly <= 6) ||
                    (lx >= 25 && lx <= 27 && ly >= 4 && ly <= 6) ||
                    (lx >= 4 && lx <= 6 && ly >= 25 && ly <= 27) ||
                    (lx >= 25 && lx <= 27 && ly >= 25 && ly <= 27)) {
                    if (lx == 4 || lx == 25 || ly == 4 || ly == 25) { r += 48; g += 52; b += 56; }
                    else if (lx == 6 || lx == 27 || ly == 6 || ly == 27) { r -= 32; g -= 34; b -= 36; }
                    else { r += 18; g += 20; b += 22; }
                }
                if (y > 46) {
                    int grime = (y - 46) * 2;
                    r += (grime >> 2);
                    g -= (grime >> 1);
                    b -= grime;
                }
                g_tex_wall[0][y * TEX_SIZE + x] = rgb_clamp_565(r, g, b);
            }

            /* Texture 2 (idx 1): Biohazard Caution Concrete & Hazard Stripe */
            {
                int r = 104 + (n1 >> 1) + (n2 >> 2);
                int g = 106 + (n1 >> 1) + (n2 >> 2);
                int b = 100 + (n1 >> 1) + (n2 >> 2);
                int bx = (y < 32) ? x : ((x + 32) & 63);
                if (y == 0 || y == 16 || y == 48 || bx == 0) {
                    r -= 32; g -= 32; b -= 30;
                }
                if (y == 22 || y == 41) {
                    r = 40; g = 44; b = 50;
                } else if (y == 21 || y == 42) {
                    r = 155; g = 160; b = 168;
                } else if (y >= 23 && y <= 40) {
                    int diag = ((x + y) >> 3) & 1;
                    if (diag == 0) {
                        r = 238 + (n1 >> 2);
                        g = 186 + (n1 >> 2);
                        b = 20  + (n1 >> 3);
                    } else {
                        r = 28 + (n1 >> 3);
                        g = 30 + (n1 >> 3);
                        b = 34 + (n1 >> 3);
                    }
                    if (y == 23) { r += 18; g += 18; b += 12; }
                    if (y == 40) { r -= 24; g -= 24; b -= 18; }
                }
                g_tex_wall[1][y * TEX_SIZE + x] = rgb_clamp_565(r, g, b);
            }

            /* Texture 3 (idx 2): Crimson Lab Bulkhead with Vents & Glowing LEDs */
            {
                int r = 138 + (n1 >> 2);
                int g = 34  + (n1 >> 3);
                int b = 42  + (n1 >> 3);
                if (x < 6 || x > 57 || y < 6 || y > 57) {
                    r = 48 + (n1 >> 3); g = 52 + (n1 >> 3); b = 62 + (n1 >> 3);
                    if (x == 6 || x == 57 || y == 6 || y == 57) { r += 26; g += 26; b += 30; }
                }
                if (x >= 14 && x <= 49 && y >= 22 && y <= 46) {
                    if ((y % 4) == 0 || (y % 4) == 1) {
                        r = 22; g = 18; b = 24;
                    } else {
                        r = 62; g = 66; b = 76;
                    }
                    if (x == 14 || x == 49 || y == 22 || y == 46) {
                        r = 16; g = 14; b = 18;
                    }
                }
                int d1 = (x - 18) * (x - 18) + (y - 13) * (y - 13);
                int d2 = (x - 45) * (x - 45) + (y - 13) * (y - 13);
                if (d1 <= 5) { r = 255; g = 75; b = 85; }
                else if (d1 <= 14) { r += 55; g += 15; b += 15; }
                if (d2 <= 5) { r = 255; g = 195; b = 55; }
                else if (d2 <= 14) { r += 45; g += 35; b += 10; }
                g_tex_wall[2][y * TEX_SIZE + x] = rgb_clamp_565(r, g, b);
            }

            /* Texture 4 (idx 3): High-Tech Cyber Pillar with Cyan Conduit Strips */
            {
                int r = 34 + (n1 >> 3);
                int g = 46 + (n1 >> 3);
                int b = 68 + (n1 >> 3);
                if (x < 4 || x > 59) { r -= 14; g -= 16; b -= 20; }
                else if (x == 4 || x == 59) { r += 36; g += 44; b += 58; }
                if (y < 8 || y > 55 || (y >= 29 && y <= 34)) {
                    r += 16; g += 20; b += 28;
                    if (y == 8 || y == 55 || y == 29 || y == 34) { r -= 24; g -= 28; b -= 34; }
                }
                int dist_c = abs(x - 20);
                int dist_c2 = abs(x - 43);
                int dmin = dist_c < dist_c2 ? dist_c : dist_c2;
                if (y >= 10 && y <= 53 && !(y >= 29 && y <= 34)) {
                    if (dmin <= 1) {
                        r = 165; g = 250; b = 255;
                    } else if (dmin == 2) {
                        r = 45; g = 215; b = 248;
                    } else if (dmin <= 4) {
                        r += 12; g += 55; b += 78;
                    }
                    if ((y & 7) == 0 && dmin <= 2) {
                        r -= 45; g -= 75; b -= 75;
                    }
                }
                g_tex_wall[3][y * TEX_SIZE + x] = rgb_clamp_565(r, g, b);
            }

            /* Floor Texture: Dark Industrial Steel Deck Plates */
            {
                int r = 40 + (n1 >> 3);
                int g = 45 + (n1 >> 3);
                int b = 56 + (n1 >> 3);
                if (x == 0 || y == 0 || x == 32 || y == 32) {
                    r = 18; g = 20; b = 26;
                } else if (x == 1 || y == 1 || x == 33 || y == 33) {
                    r += 14; g += 16; b += 18;
                } else {
                    int tx = x & 7, ty = y & 7;
                    if ((tx == ty && tx >= 2 && tx <= 5) ||
                        (tx + ty == 7 && tx >= 2 && tx <= 5)) {
                        r += 11; g += 13; b += 16;
                    }
                }
                g_tex_floor[y * TEX_SIZE + x] = rgb_clamp_565(r, g, b);
            }

            /* Ceiling Texture: Bunker Ceiling Panels with Soft Overhead Light Strip */
            {
                int r = 24 + (n1 >> 4);
                int g = 28 + (n1 >> 4);
                int b = 40 + (n1 >> 4);
                if (x < 4 || x > 59 || y < 4 || y > 59) {
                    r = 38; g = 44; b = 58;
                } else if (x == 4 || x == 59 || y == 4 || y == 59) {
                    r = 14; g = 16; b = 22;
                } else if (x >= 22 && x <= 41 && y >= 27 && y <= 36) {
                    int edge = (x == 22 || x == 41 || y == 27 || y == 36);
                    if (edge) { r = 68; g = 88; b = 104; }
                    else      { r = 135; g = 180; b = 205; }
                }
                g_tex_ceil[y * TEX_SIZE + x] = rgb_clamp_565(r, g, b);
            }
        }
    }
    g_tex_ready = true;
}

void luna_gfx_init(luna_hal_t *hal) {
    g_hal = hal;
    memset(g_top_logical, 0, sizeof(g_top_logical));
    g_active_screen = LUNA_SCREEN_TOP;
    g_top_w = LUNA_TOP_LOGICAL_W;
    g_top_h = LUNA_TOP_LOGICAL_H;
    g_top_dirty = true;
    g_cam_x = 0;
    g_cam_y = 0;
    g_shake_mag = 0;
    g_shake_ox = 0;
    g_shake_oy = 0;
    luna_gfx_reset_sprites();
}

void luna_gfx_reset_sprites(void) {
    for (int i = 0; i < g_sprite_count; i++) {
        free(g_sprites[i].pixels);
        free(g_sprites[i].mask);
        g_sprites[i].pixels = NULL;
        g_sprites[i].mask = NULL;
        g_sprites[i].w = 0;
        g_sprites[i].h = 0;
    }
    g_sprite_count = 0;
}

void luna_gfx_set_screen(luna_screen_t scr) { g_active_screen = scr; }
luna_screen_t luna_gfx_get_screen(void) { return g_active_screen; }

void luna_gfx_set_resolution(int w, int h) {
    if (w >= LUNA_TOP_W && h >= LUNA_TOP_H) {
        g_top_w = LUNA_TOP_W;
        g_top_h = LUNA_TOP_H;
    } else {
        g_top_w = LUNA_TOP_LOGICAL_W;
        g_top_h = LUNA_TOP_LOGICAL_H;
    }
    g_top_dirty = true;
}

int luna_gfx_width(void) {
    return (g_active_screen == LUNA_SCREEN_TOP) ? g_top_w : LUNA_BOT_W;
}

int luna_gfx_height(void) {
    return (g_active_screen == LUNA_SCREEN_TOP) ? g_top_h : LUNA_BOT_H;
}

void luna_gfx_camera(int x, int y) {
    g_cam_x = x;
    g_cam_y = y;
}

void luna_gfx_shake(int intensity) {
    if (intensity > g_shake_mag) g_shake_mag = intensity;
}

void luna_gfx_tick_shake(void) {
    if (g_shake_mag > 0) {
        int span = g_shake_mag * 2 + 1;
        g_shake_ox = (int)(xorshift32() % (uint32_t)span) - g_shake_mag;
        g_shake_oy = (int)(xorshift32() % (uint32_t)span) - g_shake_mag;
        g_shake_mag--;
    } else {
        g_shake_ox = 0;
        g_shake_oy = 0;
    }
}

void luna_gfx_clear(uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    int n = bw * bh;
    for (int i = 0; i < n; i++) buf[i] = c;
}

void luna_gfx_pixel(int x, int y, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;
    put_px_raw(buf, bw, bh, x - g_cam_x + g_shake_ox, y - g_cam_y + g_shake_oy, luna_rgb24_to_565(rgb24));
}

void luna_gfx_line(int x0, int y0, int x1, int y1, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    x0 = x0 - g_cam_x + g_shake_ox;
    y0 = y0 - g_cam_y + g_shake_oy;
    x1 = x1 - g_cam_x + g_shake_ox;
    y1 = y1 - g_cam_y + g_shake_oy;

    int dx = abs(x1 - x0), sx = x0 < x1 ? 1 : -1;
    int dy = -abs(y1 - y0), sy = y0 < y1 ? 1 : -1;
    int err = dx + dy;
    for (;;) {
        put_px_raw(buf, bw, bh, x0, y0, c);
        if (x0 == x1 && y0 == y1) break;
        int e2 = 2 * err;
        if (e2 >= dy) { err += dy; x0 += sx; }
        if (e2 <= dx) { err += dx; y0 += sy; }
    }
}

void luna_gfx_fill_rect(int x, int y, int w, int h, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || w <= 0 || h <= 0) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    int x0 = x - g_cam_x + g_shake_ox;
    int y0 = y - g_cam_y + g_shake_oy;
    int x1 = x0 + w;
    int y1 = y0 + h;
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > bw) x1 = bw;
    if (y1 > bh) y1 = bh;
    for (int py = y0; py < y1; py++) {
        uint16_t *row = &buf[py * bw];
        for (int px = x0; px < x1; px++) row[px] = c;
    }
}

void luna_gfx_rect(int x, int y, int w, int h, uint32_t rgb24) {
    if (w <= 0 || h <= 0) return;
    luna_gfx_fill_rect(x, y, w, 1, rgb24);
    luna_gfx_fill_rect(x, y + h - 1, w, 1, rgb24);
    luna_gfx_fill_rect(x, y, 1, h, rgb24);
    luna_gfx_fill_rect(x + w - 1, y, 1, h, rgb24);
}

void luna_gfx_rrect(int x, int y, int w, int h, int r, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || w <= 0 || h <= 0) return;
    if (r < 0) r = 0;
    if (r > w / 2) r = w / 2;
    if (r > h / 2) r = h / 2;
    if (r == 0) { luna_gfx_fill_rect(x, y, w, h, rgb24); return; }

    uint16_t c = luna_rgb24_to_565(rgb24);
    int x0 = x - g_cam_x + g_shake_ox;
    int y0 = y - g_cam_y + g_shake_oy;
    int r2 = r * r;

    for (int dy = 0; dy < h; dy++) {
        int py = y0 + dy;
        if (py < 0 || py >= bh) continue;
        int inset = 0;
        if (dy < r) {
            int cy = r - dy;
            int dx = (int)sqrtf((float)(r2 - cy * cy));
            inset = r - dx;
        } else if (dy >= h - r) {
            int cy = dy - (h - 1 - r);
            int dx = (int)sqrtf((float)(r2 - cy * cy));
            inset = r - dx;
        }
        int rx0 = x0 + inset;
        int rx1 = x0 + w - inset;
        if (rx0 < 0) rx0 = 0;
        if (rx1 > bw) rx1 = bw;
        uint16_t *row = &buf[py * bw];
        for (int px = rx0; px < rx1; px++) row[px] = c;
    }
}

void luna_gfx_vgrad(int x, int y, int w, int h, uint32_t top_col, uint32_t bot_col) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || w <= 0 || h <= 0) return;

    int x0 = x - g_cam_x + g_shake_ox;
    int y0 = y - g_cam_y + g_shake_oy;
    int x1 = x0 + w;
    if (x0 < 0) x0 = 0;
    if (x1 > bw) x1 = bw;
    if (x0 >= x1) return;

    int tr = (int)((top_col >> 16) & 0xFF);
    int tg = (int)((top_col >> 8) & 0xFF);
    int tb = (int)(top_col & 0xFF);
    int br = (int)((bot_col >> 16) & 0xFF);
    int bg = (int)((bot_col >> 8) & 0xFF);
    int bb = (int)(bot_col & 0xFF);
    int denom = (h > 1) ? (h - 1) : 1;

    int sy_start = (y0 < 0) ? -y0 : 0;
    int sy_end   = (y0 + h > bh) ? (bh - y0) : h;
    for (int sy = sy_start; sy < sy_end; sy++) {
        int r = tr + ((br - tr) * sy) / denom;
        int g = tg + ((bg - tg) * sy) / denom;
        int b = tb + ((bb - tb) * sy) / denom;
        uint16_t c = (uint16_t)(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
        uint16_t *row = &buf[(y0 + sy) * bw];
        for (int px = x0; px < x1; px++) row[px] = c;
    }
}

void luna_gfx_blend_rect(int x, int y, int w, int h, uint32_t rgb24, int alpha) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || w <= 0 || h <= 0 || alpha <= 0) return;
    if (alpha >= 255) { luna_gfx_fill_rect(x, y, w, h, rgb24); return; }

    uint16_t src = luna_rgb24_to_565(rgb24);
    int x0 = x - g_cam_x + g_shake_ox;
    int y0 = y - g_cam_y + g_shake_oy;
    int x1 = x0 + w;
    int y1 = y0 + h;
    if (x0 < 0) x0 = 0;
    if (y0 < 0) y0 = 0;
    if (x1 > bw) x1 = bw;
    if (y1 > bh) y1 = bh;

    int sr = (src >> 11) & 31;
    int sg = (src >> 5) & 63;
    int sb = src & 31;
    int inv = 255 - alpha;

    for (int py = y0; py < y1; py++) {
        uint16_t *row = &buf[py * bw];
        for (int px = x0; px < x1; px++) {
            uint16_t dst = row[px];
            int r = (((dst >> 11) & 31) * inv + sr * alpha + 127) / 255;
            int g = (((dst >> 5) & 63)  * inv + sg * alpha + 127) / 255;
            int b = ((dst & 31)         * inv + sb * alpha + 127) / 255;
            row[px] = (uint16_t)((r << 11) | (g << 5) | b);
        }
    }
}

void luna_gfx_circle(int cx, int cy, int r, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || r < 0) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    cx = cx - g_cam_x + g_shake_ox;
    cy = cy - g_cam_y + g_shake_oy;
    int x = r, y = 0, err = 1 - r;
    while (x >= y) {
        put_px_raw(buf, bw, bh, cx + x, cy + y, c);
        put_px_raw(buf, bw, bh, cx + y, cy + x, c);
        put_px_raw(buf, bw, bh, cx - y, cy + x, c);
        put_px_raw(buf, bw, bh, cx - x, cy + y, c);
        put_px_raw(buf, bw, bh, cx - x, cy - y, c);
        put_px_raw(buf, bw, bh, cx - y, cy - x, c);
        put_px_raw(buf, bw, bh, cx + y, cy - x, c);
        put_px_raw(buf, bw, bh, cx + x, cy - y, c);
        y++;
        if (err < 0) err += 2 * y + 1;
        else { x--; err += 2 * (y - x + 1); }
    }
}

void luna_gfx_fill_circle(int cx, int cy, int r, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || r < 0) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    cx = cx - g_cam_x + g_shake_ox;
    cy = cy - g_cam_y + g_shake_oy;
    int r2 = r * r;
    for (int dy = -r; dy <= r; dy++) {
        int py = cy + dy;
        if (py < 0 || py >= bh) continue;
        int dx = (int)sqrtf((float)(r2 - dy * dy));
        int x0 = cx - dx; if (x0 < 0) x0 = 0;
        int x1 = cx + dx; if (x1 >= bw) x1 = bw - 1;
        uint16_t *row = &buf[py * bw];
        for (int px = x0; px <= x1; px++) row[px] = c;
    }
}

void luna_gfx_circle_grad(int cx, int cy, int r, uint32_t inner_col, uint32_t outer_col, int alpha) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || r <= 0 || alpha <= 0) return;

    cx = cx - g_cam_x + g_shake_ox;
    cy = cy - g_cam_y + g_shake_oy;

    int ir = (int)((inner_col >> 16) & 0xFF);
    int ig = (int)((inner_col >> 8) & 0xFF);
    int ib = (int)(inner_col & 0xFF);
    int or_ = (int)((outer_col >> 16) & 0xFF);
    int og = (int)((outer_col >> 8) & 0xFF);
    int ob = (int)(outer_col & 0xFF);

    int r2 = r * r;
    float inv_r = 1.0f / (float)r;
    bool soft_glow = (alpha < 255);

    for (int dy = -r; dy <= r; dy++) {
        int py = cy + dy;
        if (py < 0 || py >= bh) continue;
        int max_dx = (int)sqrtf((float)(r2 - dy * dy));
        int x0 = cx - max_dx; if (x0 < 0) x0 = 0;
        int x1 = cx + max_dx; if (x1 >= bw) x1 = bw - 1;
        uint16_t *row = &buf[py * bw];
        int dy2 = dy * dy;
        for (int px = x0; px <= x1; px++) {
            int dx = px - cx;
            float t = sqrtf((float)(dx * dx + dy2)) * inv_r;
            if (t > 1.0f) t = 1.0f;
            int cr = ir + (int)((float)(or_ - ir) * t);
            int cg = ig + (int)((float)(og - ig) * t);
            int cb = ib + (int)((float)(ob - ib) * t);
            uint16_t c = (uint16_t)(((cr & 0xF8) << 8) | ((cg & 0xFC) << 3) | (cb >> 3));
            if (soft_glow) {
                int a = (int)((float)alpha * (1.0f - t));
                if (a > 0) row[px] = blend565(row[px], c, a);
            } else {
                row[px] = c;
            }
        }
    }
}

void luna_gfx_tri(int x0, int y0, int x1, int y1, int x2, int y2, uint32_t rgb24) {
    luna_gfx_line(x0, y0, x1, y1, rgb24);
    luna_gfx_line(x1, y1, x2, y2, rgb24);
    luna_gfx_line(x2, y2, x0, y0, rgb24);
}

static void swap_int(int *a, int *b) { int t = *a; *a = *b; *b = t; }

void luna_gfx_fill_tri(int x0, int y0, int x1, int y1, int x2, int y2, uint32_t rgb24) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    x0 = x0 - g_cam_x + g_shake_ox; y0 = y0 - g_cam_y + g_shake_oy;
    x1 = x1 - g_cam_x + g_shake_ox; y1 = y1 - g_cam_y + g_shake_oy;
    x2 = x2 - g_cam_x + g_shake_ox; y2 = y2 - g_cam_y + g_shake_oy;

    if (y0 > y1) { swap_int(&y0, &y1); swap_int(&x0, &x1); }
    if (y1 > y2) { swap_int(&y1, &y2); swap_int(&x1, &x2); }
    if (y0 > y1) { swap_int(&y0, &y1); swap_int(&x0, &x1); }

    int total_h = y2 - y0;
    if (total_h == 0) return;

    for (int i = 0; i < total_h; i++) {
        bool second_half = (i > y1 - y0) || (y1 == y0);
        int seg_h = second_half ? (y2 - y1) : (y1 - y0);
        if (seg_h == 0) continue;
        float alpha = (float)i / (float)total_h;
        float beta  = (float)(i - (second_half ? (y1 - y0) : 0)) / (float)seg_h;
        int ax = x0 + (int)((float)(x2 - x0) * alpha);
        int bx = second_half ? (x1 + (int)((float)(x2 - x1) * beta))
                             : (x0 + (int)((float)(x1 - x0) * beta));
        if (ax > bx) swap_int(&ax, &bx);
        int py = y0 + i;
        if (py < 0 || py >= bh) continue;
        if (ax < 0) ax = 0;
        if (bx >= bw) bx = bw - 1;
        uint16_t *row = &buf[py * bw];
        for (int px = ax; px <= bx; px++) row[px] = c;
    }
}

void luna_gfx_text(const char *str, int x, int y, uint32_t rgb24, int scale) {
    if (!str) return;
    if (scale < 1) scale = 1;
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;
    uint16_t c = luna_rgb24_to_565(rgb24);
    int cx = x - g_cam_x + g_shake_ox;
    int cy = y - g_cam_y + g_shake_oy;

    for (const char *p = str; *p; p++) {
        unsigned char ch = (unsigned char)*p;
        if (ch == '\n') {
            cx = x - g_cam_x + g_shake_ox;
            cy += 8 * scale;
            continue;
        }
        if (ch < 32 || ch > 126) ch = '?';
        const uint8_t *glyph = g_font5x7[ch - 32];
        for (int col = 0; col < 5; col++) {
            uint8_t bits = glyph[col];
            for (int row = 0; row < 7; row++) {
                if (bits & (1u << row)) {
                    for (int sy = 0; sy < scale; sy++) {
                        for (int sx = 0; sx < scale; sx++) {
                            put_px_raw(buf, bw, bh, cx + col * scale + sx, cy + row * scale + sy, c);
                        }
                    }
                }
            }
        }
        cx += 6 * scale;
    }
}

static int hex_nibble(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return 10 + (c - 'A');
    if (c >= 'a' && c <= 'f') return 10 + (c - 'a');
    return -1;
}

int luna_gfx_sprite_new(int w, int h, const uint32_t *palette16, const char *pixels) {
    if (g_sprite_count >= LUNA_MAX_SPRITES || w <= 0 || h <= 0 || !pixels) return -1;
    int n = w * h;
    uint16_t *px = (uint16_t *)calloc((size_t)n, sizeof(uint16_t));
    uint8_t  *mk = (uint8_t *)calloc((size_t)n, sizeof(uint8_t));
    if (!px || !mk) { free(px); free(mk); return -1; }

    int idx = 0;
    for (const char *p = pixels; *p && idx < n; p++) {
        if (*p == ' ' || *p == '\n' || *p == '\r' || *p == '\t') continue;
        if (*p == '.' || *p == '_') {
            mk[idx] = 0;
            idx++;
        } else {
            int pal = hex_nibble(*p);
            if (pal >= 0 && pal < 16) {
                px[idx] = luna_rgb24_to_565(palette16[pal]);
                mk[idx] = 1;
            }
            idx++;
        }
    }

    int id = g_sprite_count++;
    g_sprites[id].w = w;
    g_sprites[id].h = h;
    g_sprites[id].pixels = px;
    g_sprites[id].mask = mk;
    return id;
}

void luna_gfx_sprite_draw(int id, int x, int y, int scale, bool flip_x, bool flip_y) {
    if (id < 0 || id >= g_sprite_count) return;
    if (scale < 1) scale = 1;
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;

    luna_sprite_t *sp = &g_sprites[id];
    int dx0 = x - g_cam_x + g_shake_ox;
    int dy0 = y - g_cam_y + g_shake_oy;

    for (int sy = 0; sy < sp->h; sy++) {
        int src_y = flip_y ? (sp->h - 1 - sy) : sy;
        for (int sx = 0; sx < sp->w; sx++) {
            int src_x = flip_x ? (sp->w - 1 - sx) : sx;
            int si = src_y * sp->w + src_x;
            if (!sp->mask[si]) continue;
            uint16_t col = sp->pixels[si];
            for (int py = 0; py < scale; py++) {
                for (int px = 0; px < scale; px++) {
                    put_px_raw(buf, bw, bh, dx0 + sx * scale + px, dy0 + sy * scale + py, col);
                }
            }
        }
    }
}

void luna_gfx_scale_sprite(int id, int x, int y, float scale_x, float scale_y,
                           bool flip_x, bool flip_y, uint32_t tint, int tint_alpha) {
    if (id < 0 || id >= g_sprite_count) return;
    if (scale_x <= 0.01f || scale_y <= 0.01f) return;
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf) return;

    luna_sprite_t *sp = &g_sprites[id];
    int dst_w = (int)((float)sp->w * scale_x + 0.5f);
    int dst_h = (int)((float)sp->h * scale_y + 0.5f);
    if (dst_w <= 0 || dst_h <= 0) return;

    int dx0 = x - g_cam_x + g_shake_ox;
    int dy0 = y - g_cam_y + g_shake_oy;
    int py0 = dy0 < 0 ? 0 : dy0;
    int py1 = (dy0 + dst_h > bh) ? bh : (dy0 + dst_h);
    int px0 = dx0 < 0 ? 0 : dx0;
    int px1 = (dx0 + dst_w > bw) ? bw : (dx0 + dst_w);
    if (px0 >= px1 || py0 >= py1) return;

    uint16_t tint565 = luna_rgb24_to_565(tint);
    int step_x = (sp->w << 16) / dst_w;
    int step_y = (sp->h << 16) / dst_h;

    for (int py = py0; py < py1; py++) {
        int sy = ((py - dy0) * step_y) >> 16;
        if (sy >= sp->h) sy = sp->h - 1;
        if (flip_y) sy = sp->h - 1 - sy;
        const uint16_t *srow = &sp->pixels[sy * sp->w];
        const uint8_t  *mrow = &sp->mask[sy * sp->w];
        uint16_t *drow = &buf[py * bw];

        int fx = (px0 - dx0) * step_x;
        for (int px = px0; px < px1; px++, fx += step_x) {
            int sx = fx >> 16;
            if (sx >= sp->w) sx = sp->w - 1;
            if (flip_x) sx = sp->w - 1 - sx;
            if (!mrow[sx]) continue;
            uint16_t c = srow[sx];
            if (tint_alpha > 0) c = blend565(c, tint565, tint_alpha);
            drow[px] = c;
        }
    }
}

void luna_gfx_raycast_world(const uint8_t *map, int map_w, int map_h,
                            float px, float py, float pang, float fov,
                            int view_y0, int view_h, float muzzle_light) {
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || !map || map_w <= 0 || map_h <= 0 || view_h <= 0) return;

    ensure_raycast_textures();
    if (!g_tex_ready) return;

    int y_start = view_y0 < 0 ? 0 : view_y0;
    int y_end   = (view_y0 + view_h > bh) ? bh : (view_y0 + view_h);
    if (y_start >= y_end) return;

    float dir_x = cosf(pang);
    float dir_y = sinf(pang);
    float plane_len = tanf(fov * 0.5f);
    float plane_x = -dir_y * plane_len;
    float plane_y =  dir_x * plane_len;

    float mid_y = (float)view_y0 + (float)view_h * 0.5f;
    float proj_scale = (float)view_h * 0.96f;
    float pos_z = 0.5f * proj_scale;

    float ray_dir_x0 = dir_x - plane_x;
    float ray_dir_y0 = dir_y - plane_y;
    float ray_dir_x1 = dir_x + plane_x;
    float ray_dir_y1 = dir_y + plane_y;
    float inv_bw = 1.0f / (float)bw;

    /* 1. Textured perspective ceiling + floor casting (fixed-point per scanline) */
    for (int y = y_start; y < y_end; y++) {
        float dy = (float)y + 0.5f - mid_y;
        bool is_floor = (dy >= 0.0f);
        float ady = fabsf(dy);
        if (ady < 0.5f) ady = 0.5f;
        float row_dist = pos_z / ady;

        float fog = 1.0f / (1.0f + row_dist * 0.16f);
        float warm = 0.0f;
        if (muzzle_light > 0.01f) {
            float boost = muzzle_light / (0.65f + row_dist * 0.50f);
            fog += boost * 0.55f;
            warm = boost * 90.0f;
        }
        int shade256 = (int)(fog * 256.0f);
        if (shade256 < 26) shade256 = 26;
        if (shade256 > 340) shade256 = 340;
        int warm_i = (int)warm;

        float step_x = row_dist * (ray_dir_x1 - ray_dir_x0) * inv_bw;
        float step_y = row_dist * (ray_dir_y1 - ray_dir_y0) * inv_bw;
        float fx = px + row_dist * ray_dir_x0;
        float fy = py + row_dist * ray_dir_y0;

        int32_t tx_fp = (int32_t)(fx * 64.0f * 65536.0f);
        int32_t ty_fp = (int32_t)(fy * 64.0f * 65536.0f);
        int32_t sx_fp = (int32_t)(step_x * 64.0f * 65536.0f);
        int32_t sy_fp = (int32_t)(step_y * 64.0f * 65536.0f);

        const uint16_t *tex = is_floor ? g_tex_floor : g_tex_ceil;
        uint16_t *row = &buf[y * bw];
        for (int x = 0; x < bw; x++) {
            int tx = (tx_fp >> 16) & TEX_MASK;
            int ty = (ty_fp >> 16) & TEX_MASK;
            row[x] = shade565(tex[(ty << 6) | tx], shade256, warm_i);
            tx_fp += sx_fp;
            ty_fp += sy_fp;
        }
    }

    /* 2. Full-width 480-column DDA textured wall raycaster */
    for (int x = 0; x < bw; x++) {
        float cam_x = 2.0f * ((float)x + 0.5f) * inv_bw - 1.0f;
        float rdx = dir_x + plane_x * cam_x;
        float rdy = dir_y + plane_y * cam_x;

        int mx = (int)floorf(px);
        int my = (int)floorf(py);

        float delta_x = (fabsf(rdx) < 1e-6f) ? 1e30f : fabsf(1.0f / rdx);
        float delta_y = (fabsf(rdy) < 1e-6f) ? 1e30f : fabsf(1.0f / rdy);

        int step_x, step_y;
        float side_x, side_y;
        if (rdx < 0.0f) {
            step_x = -1;
            side_x = (px - (float)mx) * delta_x;
        } else {
            step_x = 1;
            side_x = ((float)mx + 1.0f - px) * delta_x;
        }
        if (rdy < 0.0f) {
            step_y = -1;
            side_y = (py - (float)my) * delta_y;
        } else {
            step_y = 1;
            side_y = ((float)my + 1.0f - py) * delta_y;
        }

        int hit = 0;
        int side = 0;
        for (int iter = 0; iter < 48; iter++) {
            if (side_x < side_y) {
                side_x += delta_x;
                mx += step_x;
                side = 0;
            } else {
                side_y += delta_y;
                my += step_y;
                side = 1;
            }
            if (mx < 0 || mx >= map_w || my < 0 || my >= map_h) {
                hit = 1;
                break;
            }
            uint8_t cell = map[my * map_w + mx];
            if (cell > 0) {
                hit = cell;
                break;
            }
        }

        float perp_dist = (side == 0) ? (side_x - delta_x) : (side_y - delta_y);
        if (perp_dist < 0.06f) perp_dist = 0.06f;
        if (x < LUNA_TOP_W) g_zbuf[x] = perp_dist;

        int line_h = (int)(proj_scale / perp_dist);
        int raw_start = (int)mid_y - line_h / 2;
        int raw_end   = raw_start + line_h;
        int draw_start = raw_start < y_start ? y_start : raw_start;
        int draw_end   = raw_end > y_end ? y_end : raw_end;
        if (draw_start >= draw_end) continue;

        float wall_x = (side == 0) ? (py + perp_dist * rdy) : (px + perp_dist * rdx);
        wall_x -= floorf(wall_x);
        int tex_x = (int)(wall_x * (float)TEX_SIZE) & TEX_MASK;
        if ((side == 0 && rdx > 0.0f) || (side == 1 && rdy < 0.0f)) {
            tex_x = TEX_SIZE - 1 - tex_x;
        }

        int tid = (hit - 1) % NUM_WALL_TEX;
        if (tid < 0) tid = 0;
        const uint16_t *wtex = g_tex_wall[tid];

        float fog = 1.0f / (1.0f + perp_dist * 0.13f);
        if (side == 1) fog *= 0.76f;
        float warm = 0.0f;
        if (muzzle_light > 0.01f) {
            float boost = muzzle_light / (0.55f + perp_dist * 0.42f);
            fog += boost * 0.65f;
            warm = boost * 115.0f;
        }
        int shade256 = (int)(fog * 256.0f);
        if (shade256 < 32) shade256 = 32;
        if (shade256 > 360) shade256 = 360;
        int warm_i = (int)warm;

        int32_t v_step = (TEX_SIZE << 16) / (line_h > 0 ? line_h : 1);
        int32_t v_pos  = (draw_start - raw_start) * v_step;

        uint16_t *col_ptr = &buf[draw_start * bw + x];
        for (int y = draw_start; y < draw_end; y++) {
            int tex_y = (v_pos >> 16) & TEX_MASK;
            v_pos += v_step;
            *col_ptr = shade565(wtex[(tex_y << 6) | tex_x], shade256, warm_i);
            col_ptr += bw;
        }
    }
}

void luna_gfx_raycast_sprite(int spr_id, float wx, float wy,
                             float px, float py, float pang, float fov,
                             int view_y0, int view_h,
                             float scale, float y_off, int hit_flash) {
    if (spr_id < 0 || spr_id >= g_sprite_count) return;
    int bw, bh;
    uint16_t *buf = active_buf(&bw, &bh);
    if (!buf || view_h <= 0) return;

    luna_sprite_t *sp = &g_sprites[spr_id];
    if (sp->w <= 0 || sp->h <= 0) return;

    float dir_x = cosf(pang);
    float dir_y = sinf(pang);
    float plane_len = tanf(fov * 0.5f);
    float plane_x = -dir_y * plane_len;
    float plane_y =  dir_x * plane_len;

    float dx = wx - px;
    float dy = wy - py;

    float det = plane_x * dir_y - dir_x * plane_y;
    if (fabsf(det) < 1e-6f) return;
    float inv_det = 1.0f / det;

    float transform_x = inv_det * (dir_y * dx - dir_x * dy);
    float transform_y = inv_det * (-plane_y * dx + plane_x * dy);
    if (transform_y <= 0.16f || transform_y > 18.0f) return;

    int y_start = view_y0 < 0 ? 0 : view_y0;
    int y_end   = (view_y0 + view_h > bh) ? bh : (view_y0 + view_h);
    float mid_y = (float)view_y0 + (float)view_h * 0.5f;
    float proj_scale = (float)view_h * 0.96f;

    int screen_x = (int)(((float)bw * 0.5f) * (1.0f + transform_x / transform_y));
    int spr_h = (int)((proj_scale / transform_y) * scale);
    int spr_w = (int)((float)spr_h * ((float)sp->w / (float)sp->h));
    if (spr_h <= 1 || spr_w <= 1) return;

    int v_shift = (int)((proj_scale / transform_y) * y_off);
    int raw_y0 = (int)mid_y - spr_h / 2 + v_shift;
    int raw_y1 = raw_y0 + spr_h;
    int dy0 = raw_y0 < y_start ? y_start : raw_y0;
    int dy1 = raw_y1 > y_end ? y_end : raw_y1;

    int raw_x0 = screen_x - spr_w / 2;
    int raw_x1 = raw_x0 + spr_w;
    int dx0 = raw_x0 < 0 ? 0 : raw_x0;
    int dx1 = raw_x1 > bw ? bw : raw_x1;
    if (dx0 >= dx1 || dy0 >= dy1) return;

    float fog = 1.0f / (1.0f + transform_y * 0.12f);
    int shade256 = (int)(fog * 256.0f);
    if (shade256 < 44) shade256 = 44;
    if (shade256 > 256) shade256 = 256;

    int32_t u_step = (sp->w << 16) / spr_w;
    int32_t v_step = (sp->h << 16) / spr_h;
    uint16_t white565 = 0xFFFFu;

    for (int sx = dx0; sx < dx1; sx++) {
        if (sx < LUNA_TOP_W && transform_y >= g_zbuf[sx]) continue;
        int tx = ((sx - raw_x0) * u_step) >> 16;
        if (tx < 0) tx = 0;
        if (tx >= sp->w) tx = sp->w - 1;

        int32_t v_pos = (dy0 - raw_y0) * v_step;
        uint16_t *col_ptr = &buf[dy0 * bw + sx];
        for (int sy = dy0; sy < dy1; sy++) {
            int ty = v_pos >> 16;
            v_pos += v_step;
            if (ty >= sp->h) ty = sp->h - 1;
            int idx = ty * sp->w + tx;
            if (sp->mask[idx]) {
                uint16_t c = shade565(sp->pixels[idx], shade256, 0);
                if (hit_flash > 0) c = blend565(c, white565, hit_flash);
                *col_ptr = c;
            }
            col_ptr += bw;
        }
    }
}

void luna_gfx_present_top(void) {
    if (!g_hal || !g_hal->top_fb) return;
    uint16_t *dst = g_hal->top_fb;
    if (g_top_w != LUNA_TOP_W || g_top_h != LUNA_TOP_H) {
        for (int y = 0; y < LUNA_TOP_LOGICAL_H; y++) {
            const uint16_t *src_row = &g_top_logical[y * LUNA_TOP_LOGICAL_W];
            uint16_t *dst_row0 = &dst[(y * 2) * LUNA_TOP_W];
            uint16_t *dst_row1 = &dst[(y * 2 + 1) * LUNA_TOP_W];
            for (int x = 0; x < LUNA_TOP_LOGICAL_W; x++) {
                uint16_t c = src_row[x];
                dst_row0[x * 2]     = c;
                dst_row0[x * 2 + 1] = c;
                dst_row1[x * 2]     = c;
                dst_row1[x * 2 + 1] = c;
            }
        }
    }
    if (g_hal->flush_top) {
        g_hal->flush_top(0, 0, LUNA_TOP_W - 1, LUNA_TOP_H - 1, dst);
    }
}

bool luna_gfx_top_dirty(void) { return g_top_dirty; }
void luna_gfx_clear_top_dirty(void) { g_top_dirty = false; }
