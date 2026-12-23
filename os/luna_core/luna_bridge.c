#include "luna_bridge.h"
#include "luna_gfx.h"
#include "luna_ui.h"
#include "luna_audio.h"
#include "lauxlib.h"
#include "lualib.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>

#define LUNA_MAX_ACH 32

typedef struct {
    char id[48];
    char title[64];
    char desc[96];
    int  unlocked;
    int  cur;
    int  max;
} luna_ach_t;

static luna_ctx_t *g_ctx = NULL;
static luna_ach_t  g_achs[LUNA_MAX_ACH];
static int         g_ach_count = 0;
static char        g_ach_path[256] = {0};

static int find_ach(const char *id) {
    for (int i = 0; i < g_ach_count; i++) {
        if (strcmp(g_achs[i].id, id) == 0) return i;
    }
    return -1;
}

static void save_achievements(void) {
    if (!g_ach_path[0]) return;
    FILE *f = fopen(g_ach_path, "w");
    if (!f) return;
    for (int i = 0; i < g_ach_count; i++) {
        fprintf(f, "%s|%d|%d|%d|%s|%s\n",
                g_achs[i].id, g_achs[i].unlocked, g_achs[i].cur, g_achs[i].max,
                g_achs[i].title, g_achs[i].desc);
    }
    fclose(f);
}

static void ensure_default_achievements(void) {
    struct { const char *id; const char *title; const char *desc; int max; } defs[] = {
        {"first_blood",        "FIRST CONTACT",    "Destroy your first enemy in Lunar Drifter",  1},
        {"dash_master",        "HYPER DRIFTER",    "Trigger a Hyper-Dash maneuver",              1},
        {"nova_blast",         "SUPERNOVA",        "Unleash a Nova Bomb shockwave",              1},
        {"wave_3",             "ORBIT SURVIVOR",   "Reach Wave 3 in Lunar Drifter",              3},
        {"obby_first_cp",      "CHECKPOINT REACHED!", "Reach Checkpoint 2 in Luna Obby",           1},
        {"obby_bounce_king",   "SKY HIGH!",        "Launch off a Spring Bounce Pad in Luna Obby",  1},
        {"obby_wall_ninja",    "WALL-JUMP NINJA",  "Pull off a parkour wall-jump in Luna Obby",    1},
        {"obby_champion",      "OBBY CHAMPION!",   "Reach the Stage 8 Victory Summit in Luna Obby",1},
        {"doom_first_kill",    "FIRST BLOOD",      "Eliminate your first zombie in Luna Doom",     1},
        {"doom_boomstick",     "LOCKED & LOADED",  "Pick up a Weapon Crate in Luna Doom",          1},
        {"doom_wave_3",        "DEAD SECTOR SURVIVOR", "Reach Wave 3 in Luna Doom",                1},
        {"doom_slayer",        "ZOMBIE SLAYER",    "Eliminate 25 zombies in Luna Doom",           25},
    };
    for (size_t i = 0; i < sizeof(defs)/sizeof(defs[0]); i++) {
        if (find_ach(defs[i].id) < 0 && g_ach_count < LUNA_MAX_ACH) {
            luna_ach_t *a = &g_achs[g_ach_count++];
            snprintf(a->id, sizeof(a->id), "%s", defs[i].id);
            snprintf(a->title, sizeof(a->title), "%s", defs[i].title);
            snprintf(a->desc, sizeof(a->desc), "%s", defs[i].desc);
            a->unlocked = 0;
            a->cur = 0;
            a->max = defs[i].max;
        }
    }
}

void luna_bridge_init_achievements(const char *save_dir) {
    g_ach_count = 0;
    if (save_dir && save_dir[0]) {
        snprintf(g_ach_path, sizeof(g_ach_path), "%s/achievements.dat", save_dir);
    } else {
        g_ach_path[0] = '\0';
    }

    if (g_ach_path[0]) {
        FILE *f = fopen(g_ach_path, "r");
        if (f) {
            char line[256];
            while (fgets(line, sizeof(line), f) && g_ach_count < LUNA_MAX_ACH) {
                char *nl = strchr(line, '\n');
                if (nl) *nl = '\0';
                char *p1 = strchr(line, '|'); if (!p1) continue; *p1++ = '\0';
                char *p2 = strchr(p1, '|');   if (!p2) continue; *p2++ = '\0';
                char *p3 = strchr(p2, '|');   if (!p3) continue; *p3++ = '\0';
                char *p4 = strchr(p3, '|');   if (!p4) continue; *p4++ = '\0';
                char *p5 = strchr(p4, '|');   if (!p5) continue; *p5++ = '\0';
                luna_ach_t *a = &g_achs[g_ach_count++];
                snprintf(a->id, sizeof(a->id), "%.47s", line);
                a->unlocked = atoi(p1);
                a->cur = atoi(p2);
                a->max = atoi(p3);
                snprintf(a->title, sizeof(a->title), "%s", p4);
                snprintf(a->desc, sizeof(a->desc), "%s", p5);
            }
            fclose(f);
        }
    }
    /* Drop stale entries saved by games that are no longer installed
       (ids starting with "luna_" belonged to a removed platformer). */
    {
        int w = 0;
        for (int i = 0; i < g_ach_count; i++) {
            if (strncmp(g_achs[i].id, "luna_", 5) == 0) continue;
            if (w != i) g_achs[w] = g_achs[i];
            w++;
        }
        g_ach_count = w;
    }
    ensure_default_achievements();
}

/* ---------- Helper table readers ---------- */
static int tbl_int(lua_State *L, int idx, const char *key, int def) {
    lua_getfield(L, idx, key);
    int v = lua_isnumber(L, -1) ? (int)lua_tointeger(L, -1) : def;
    lua_pop(L, 1);
    return v;
}

static uint32_t tbl_u32(lua_State *L, int idx, const char *key, uint32_t def) {
    lua_getfield(L, idx, key);
    uint32_t v = lua_isnumber(L, -1) ? (uint32_t)lua_tointeger(L, -1) : def;
    lua_pop(L, 1);
    return v;
}

static const char *tbl_str(lua_State *L, int idx, const char *key, const char *def) {
    lua_getfield(L, idx, key);
    const char *s = lua_isstring(L, -1) ? lua_tostring(L, -1) : def;
    lua_pop(L, 1);
    return s;
}

static bool tbl_bool(lua_State *L, int idx, const char *key, bool def) {
    lua_getfield(L, idx, key);
    bool v = lua_isnil(L, -1) ? def : (lua_toboolean(L, -1) != 0);
    lua_pop(L, 1);
    return v;
}

static int parse_screen_str(const char *s, int def) {
    if (!s) return def;
    if (strcmp(s, "top") == 0) return 0;
    if (strcmp(s, "bottom") == 0) return 1;
    if (strcmp(s, "both") == 0) return -1;
    return def;
}

static uint32_t parse_btn_name(const char *name) {
    if (!name) return 0;
    if (strcmp(name, "up") == 0 || strcmp(name, "UP") == 0) return LUNA_BTN_UP;
    if (strcmp(name, "down") == 0 || strcmp(name, "DOWN") == 0) return LUNA_BTN_DOWN;
    if (strcmp(name, "left") == 0 || strcmp(name, "LEFT") == 0) return LUNA_BTN_LEFT;
    if (strcmp(name, "right") == 0 || strcmp(name, "RIGHT") == 0) return LUNA_BTN_RIGHT;
    if (strcmp(name, "a") == 0 || strcmp(name, "A") == 0) return LUNA_BTN_A;
    if (strcmp(name, "b") == 0 || strcmp(name, "B") == 0) return LUNA_BTN_B;
    if (strcmp(name, "x") == 0 || strcmp(name, "X") == 0) return LUNA_BTN_X;
    if (strcmp(name, "y") == 0 || strcmp(name, "Y") == 0) return LUNA_BTN_Y;
    if (strcmp(name, "l") == 0 || strcmp(name, "L") == 0) return LUNA_BTN_L;
    if (strcmp(name, "r") == 0 || strcmp(name, "R") == 0) return LUNA_BTN_R;
    if (strcmp(name, "start") == 0 || strcmp(name, "START") == 0) return LUNA_BTN_START;
    if (strcmp(name, "select") == 0 || strcmp(name, "SELECT") == 0) return LUNA_BTN_SELECT;
    if (strcmp(name, "home") == 0 || strcmp(name, "HOME") == 0) return LUNA_BTN_HOME;
    return 0;
}

/* ==================== luna.gfx ==================== */
static int l_gfx_screen(lua_State *L) {
    const char *s = luaL_checkstring(L, 1);
    luna_gfx_set_screen(strcmp(s, "bottom") == 0 ? LUNA_SCREEN_BOTTOM : LUNA_SCREEN_TOP);
    return 0;
}
static int l_gfx_clear(lua_State *L) {
    luna_gfx_clear((uint32_t)luaL_optinteger(L, 1, 0x0B1026));
    return 0;
}
static int l_gfx_pixel(lua_State *L) {
    luna_gfx_pixel((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2), (uint32_t)luaL_checkinteger(L, 3));
    return 0;
}
static int l_gfx_line(lua_State *L) {
    luna_gfx_line((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                  (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                  (uint32_t)luaL_checkinteger(L, 5));
    return 0;
}
static int l_gfx_rect(lua_State *L) {
    luna_gfx_rect((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                  (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                  (uint32_t)luaL_checkinteger(L, 5));
    return 0;
}
static int l_gfx_fill_rect(lua_State *L) {
    luna_gfx_fill_rect((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                       (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                       (uint32_t)luaL_checkinteger(L, 5));
    return 0;
}
static int l_gfx_circle(lua_State *L) {
    luna_gfx_circle((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                    (int)luaL_checknumber(L, 3), (uint32_t)luaL_checkinteger(L, 4));
    return 0;
}
static int l_gfx_fill_circle(lua_State *L) {
    luna_gfx_fill_circle((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                         (int)luaL_checknumber(L, 3), (uint32_t)luaL_checkinteger(L, 4));
    return 0;
}
static int l_gfx_tri(lua_State *L) {
    luna_gfx_tri((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                 (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                 (int)luaL_checknumber(L, 5), (int)luaL_checknumber(L, 6),
                 (uint32_t)luaL_checkinteger(L, 7));
    return 0;
}
static int l_gfx_fill_tri(lua_State *L) {
    luna_gfx_fill_tri((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                      (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                      (int)luaL_checknumber(L, 5), (int)luaL_checknumber(L, 6),
                      (uint32_t)luaL_checkinteger(L, 7));
    return 0;
}
static int l_gfx_text(lua_State *L) {
    const char *s = luaL_checkstring(L, 1);
    int x = (int)luaL_checknumber(L, 2);
    int y = (int)luaL_checknumber(L, 3);
    uint32_t col = (uint32_t)luaL_optinteger(L, 4, 0xFFFFFF);
    int scale = (int)luaL_optinteger(L, 5, 1);
    luna_gfx_text(s, x, y, col, scale);
    return 0;
}
static int l_gfx_sprite_new(lua_State *L) {
    int w = (int)luaL_checkinteger(L, 1);
    int h = (int)luaL_checkinteger(L, 2);
    luaL_checktype(L, 3, LUA_TTABLE);
    const char *pixels = luaL_checkstring(L, 4);

    uint32_t pal[16] = {0};
    for (int i = 0; i < 16; i++) {
        lua_rawgeti(L, 3, i + 1);
        if (lua_isinteger(L, -1)) pal[i] = (uint32_t)lua_tointeger(L, -1);
        lua_pop(L, 1);
        /* Also allow 0-indexed palette keys */
        lua_pushinteger(L, i);
        lua_gettable(L, 3);
        if (lua_isinteger(L, -1)) pal[i] = (uint32_t)lua_tointeger(L, -1);
        lua_pop(L, 1);
    }
    int id = luna_gfx_sprite_new(w, h, pal, pixels);
    lua_pushinteger(L, id);
    return 1;
}
static int l_gfx_sprite(lua_State *L) {
    int id = (int)luaL_checkinteger(L, 1);
    int x  = (int)luaL_checknumber(L, 2);
    int y  = (int)luaL_checknumber(L, 3);
    int scale = (int)luaL_optinteger(L, 4, 1);
    bool fx = lua_toboolean(L, 5) != 0;
    bool fy = lua_toboolean(L, 6) != 0;
    luna_gfx_sprite_draw(id, x, y, scale, fx, fy);
    return 0;
}
static int l_gfx_camera(lua_State *L) {
    luna_gfx_camera((int)luaL_optnumber(L, 1, 0), (int)luaL_optnumber(L, 2, 0));
    return 0;
}
static int l_gfx_shake(lua_State *L) {
    luna_gfx_shake((int)luaL_optinteger(L, 1, 3));
    return 0;
}
static int l_gfx_set_resolution(lua_State *L) {
    int w = (int)luaL_checkinteger(L, 1);
    int h = (int)luaL_checkinteger(L, 2);
    luna_gfx_set_resolution(w, h);
    return 0;
}
static int l_gfx_rrect(lua_State *L) {
    luna_gfx_rrect((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                   (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                   (int)luaL_checknumber(L, 5), (uint32_t)luaL_checkinteger(L, 6));
    return 0;
}
static int l_gfx_vgrad(lua_State *L) {
    luna_gfx_vgrad((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                   (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                   (uint32_t)luaL_checkinteger(L, 5), (uint32_t)luaL_checkinteger(L, 6));
    return 0;
}
static int parse_alpha_arg(lua_State *L, int idx, int def_val) {
    if (lua_isnoneornil(L, idx)) return def_val;
    if (!lua_isinteger(L, idx)) {
        double v = luaL_checknumber(L, idx);
        if (v > 0.0 && v <= 1.0) return (int)(v * 255.0 + 0.5);
        return (int)v;
    }
    return (int)lua_tointeger(L, idx);
}
static int l_gfx_blend_rect(lua_State *L) {
    int a = parse_alpha_arg(L, 6, 128);
    luna_gfx_blend_rect((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                        (int)luaL_checknumber(L, 3), (int)luaL_checknumber(L, 4),
                        (uint32_t)luaL_checkinteger(L, 5), a);
    return 0;
}
static int l_gfx_circle_grad(lua_State *L) {
    int a = parse_alpha_arg(L, 6, 255);
    luna_gfx_circle_grad((int)luaL_checknumber(L, 1), (int)luaL_checknumber(L, 2),
                         (int)luaL_checknumber(L, 3),
                         (uint32_t)luaL_checkinteger(L, 4),
                         (uint32_t)luaL_checkinteger(L, 5), a);
    return 0;
}
static int l_gfx_scale_sprite(lua_State *L) {
    int id = (int)luaL_checkinteger(L, 1);
    int x  = (int)luaL_checknumber(L, 2);
    int y  = (int)luaL_checknumber(L, 3);
    float sx = (float)luaL_checknumber(L, 4);
    float sy = (float)luaL_optnumber(L, 5, sx);
    bool fx = lua_toboolean(L, 6) != 0;
    bool fy = lua_toboolean(L, 7) != 0;
    uint32_t tint = (uint32_t)luaL_optinteger(L, 8, 0xFFFFFF);
    int tint_a = parse_alpha_arg(L, 9, 0);
    luna_gfx_scale_sprite(id, x, y, sx, sy, fx, fy, tint, tint_a);
    return 0;
}
static int l_gfx_raycast_world(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE);
    int map_w = (int)luaL_checkinteger(L, 2);
    int map_h = (int)luaL_checkinteger(L, 3);
    float px  = (float)luaL_checknumber(L, 4);
    float py  = (float)luaL_checknumber(L, 5);
    float pang = (float)luaL_checknumber(L, 6);
    float fov  = (float)luaL_checknumber(L, 7);
    int view_y0 = (int)luaL_checkinteger(L, 8);
    int view_h  = (int)luaL_checkinteger(L, 9);
    float muzzle = (float)luaL_optnumber(L, 10, 0.0);

    if (map_w <= 0 || map_h <= 0 || map_w * map_h > 4096) return 0;
    uint8_t map_buf[4096];
    memset(map_buf, 0, (size_t)(map_w * map_h));

    lua_rawgeti(L, 1, 1);
    bool is_2d = lua_istable(L, -1);
    lua_pop(L, 1);

    if (is_2d) {
        for (int y = 0; y < map_h; y++) {
            lua_rawgeti(L, 1, y + 1);
            if (lua_istable(L, -1)) {
                for (int x = 0; x < map_w; x++) {
                    lua_rawgeti(L, -1, x + 1);
                    map_buf[y * map_w + x] = (uint8_t)lua_tointeger(L, -1);
                    lua_pop(L, 1);
                }
            }
            lua_pop(L, 1);
        }
    } else {
        int n = map_w * map_h;
        for (int i = 0; i < n; i++) {
            lua_rawgeti(L, 1, i + 1);
            map_buf[i] = (uint8_t)lua_tointeger(L, -1);
            lua_pop(L, 1);
        }
    }

    luna_gfx_raycast_world(map_buf, map_w, map_h, px, py, pang, fov, view_y0, view_h, muzzle);
    return 0;
}
static int l_gfx_raycast_sprite(lua_State *L) {
    int spr_id = (int)luaL_checkinteger(L, 1);
    float wx   = (float)luaL_checknumber(L, 2);
    float wy   = (float)luaL_checknumber(L, 3);
    float px   = (float)luaL_checknumber(L, 4);
    float py   = (float)luaL_checknumber(L, 5);
    float pang = (float)luaL_checknumber(L, 6);
    float fov  = (float)luaL_checknumber(L, 7);
    int view_y0 = (int)luaL_checkinteger(L, 8);
    int view_h  = (int)luaL_checkinteger(L, 9);
    float scale = (float)luaL_optnumber(L, 10, 1.0);
    float y_off = (float)luaL_optnumber(L, 11, 0.0);
    int hit_flash = parse_alpha_arg(L, 12, 0);
    luna_gfx_raycast_sprite(spr_id, wx, wy, px, py, pang, fov, view_y0, view_h, scale, y_off, hit_flash);
    return 0;
}
static int l_gfx_width(lua_State *L)  { lua_pushinteger(L, luna_gfx_width());  return 1; }
static int l_gfx_height(lua_State *L) { lua_pushinteger(L, luna_gfx_height()); return 1; }

static const luaL_Reg g_gfx_funcs[] = {
    {"screen",      l_gfx_screen},
    {"clear",       l_gfx_clear},
    {"pixel",       l_gfx_pixel},
    {"line",        l_gfx_line},
    {"rect",        l_gfx_rect},
    {"fill_rect",   l_gfx_fill_rect},
    {"circle",      l_gfx_circle},
    {"fill_circle", l_gfx_fill_circle},
    {"tri",         l_gfx_tri},
    {"fill_tri",    l_gfx_fill_tri},
    {"text",        l_gfx_text},
    {"sprite_new",  l_gfx_sprite_new},
    {"sprite",      l_gfx_sprite},
    {"camera",      l_gfx_camera},
    {"shake",       l_gfx_shake},
    {"width",       l_gfx_width},
    {"height",         l_gfx_height},
    {"set_resolution", l_gfx_set_resolution},
    {"rrect",          l_gfx_rrect},
    {"vgrad",          l_gfx_vgrad},
    {"blend_rect",     l_gfx_blend_rect},
    {"circle_grad",    l_gfx_circle_grad},
    {"scale_sprite",   l_gfx_scale_sprite},
    {"raycast_world",  l_gfx_raycast_world},
    {"raycast_sprite", l_gfx_raycast_sprite},
    {NULL, NULL}
};

/* ==================== luna.ui ==================== */
static int l_ui_clear(lua_State *L) {
    const char *scr = luaL_optstring(L, 1, "bottom");
    luna_ui_clear(parse_screen_str(scr, 1));
    return 0;
}
static int l_ui_set_bg(lua_State *L) {
    uint32_t col = (uint32_t)luaL_checkinteger(L, 1);
    const char *scr = luaL_optstring(L, 2, "bottom");
    luna_ui_set_bg(col, parse_screen_str(scr, 1));
    return 0;
}
static int l_ui_panel(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE);
    int parent = tbl_int(L, 1, "parent", -1);
    int scr    = parse_screen_str(tbl_str(L, 1, "screen", "bottom"), 1);
    int x      = tbl_int(L, 1, "x", 0);
    int y      = tbl_int(L, 1, "y", 0);
    int w      = tbl_int(L, 1, "w", 100);
    int h      = tbl_int(L, 1, "h", 60);
    uint32_t bg     = tbl_u32(L, 1, "bg", 0x131B3A);
    uint32_t border = tbl_u32(L, 1, "border", 0x263566);
    int bw     = tbl_int(L, 1, "border_w", 1);
    int rad    = tbl_int(L, 1, "radius", 8);
    bool scrollable = tbl_bool(L, 1, "scrollable", false);
    int cb_ref = LUA_NOREF;
    lua_getfield(L, 1, "on_click");
    if (lua_isfunction(L, -1)) {
        cb_ref = luaL_ref(L, LUA_REGISTRYINDEX);
    } else {
        lua_pop(L, 1);
    }
    lua_pushinteger(L, luna_ui_create_panel_ex(parent, scr, x, y, w, h, bg, border, bw, rad, scrollable, cb_ref));
    return 1;
}
static int l_ui_scroll_to_y(lua_State *L) {
    int id = (int)luaL_checkinteger(L, 1);
    int y  = (int)luaL_checkinteger(L, 2);
    bool anim = lua_isnoneornil(L, 3) ? true : (lua_toboolean(L, 3) != 0);
    luna_ui_scroll_to_y(id, y, anim);
    return 0;
}
static int l_ui_scroll_to_view(lua_State *L) {
    int id = (int)luaL_checkinteger(L, 1);
    bool anim = lua_isnoneornil(L, 2) ? true : (lua_toboolean(L, 2) != 0);
    luna_ui_scroll_to_view(id, anim);
    return 0;
}
static int l_ui_get_scroll_y(lua_State *L) {
    lua_pushinteger(L, luna_ui_get_scroll_y((int)luaL_checkinteger(L, 1)));
    return 1;
}
static int l_ui_label(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE);
    int parent = tbl_int(L, 1, "parent", -1);
    int scr    = parse_screen_str(tbl_str(L, 1, "screen", "bottom"), 1);
    const char *txt = tbl_str(L, 1, "text", "");
    int x      = tbl_int(L, 1, "x", 0);
    int y      = tbl_int(L, 1, "y", 0);
    uint32_t col = tbl_u32(L, 1, "color", 0xF8FAFC);
    int fsz    = tbl_int(L, 1, "font_size", 14);
    const char *al_s = tbl_str(L, 1, "align", "left");
    int align = (strcmp(al_s, "center") == 0) ? 1 : ((strcmp(al_s, "right") == 0) ? 2 : 0);
    lua_pushinteger(L, luna_ui_create_label(parent, scr, txt, x, y, col, fsz, align));
    return 1;
}
static int l_ui_button(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE);
    int parent = tbl_int(L, 1, "parent", -1);
    int scr    = parse_screen_str(tbl_str(L, 1, "screen", "bottom"), 1);
    const char *txt = tbl_str(L, 1, "text", "Button");
    int x      = tbl_int(L, 1, "x", 0);
    int y      = tbl_int(L, 1, "y", 0);
    int w      = tbl_int(L, 1, "w", 100);
    int h      = tbl_int(L, 1, "h", 34);
    uint32_t bg = tbl_u32(L, 1, "bg", 0x3DF5FF);
    uint32_t tc = tbl_u32(L, 1, "text_color", 0x0B1026);
    int rad    = tbl_int(L, 1, "radius", 8);
    int cb_ref = LUA_NOREF;
    lua_getfield(L, 1, "on_click");
    if (lua_isfunction(L, -1)) {
        cb_ref = luaL_ref(L, LUA_REGISTRYINDEX);
    } else {
        lua_pop(L, 1);
    }
    lua_pushinteger(L, luna_ui_create_button(parent, scr, txt, x, y, w, h, bg, tc, rad, cb_ref));
    return 1;
}
static int l_ui_bar(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE);
    int parent = tbl_int(L, 1, "parent", -1);
    int scr    = parse_screen_str(tbl_str(L, 1, "screen", "bottom"), 1);
    int x      = tbl_int(L, 1, "x", 0);
    int y      = tbl_int(L, 1, "y", 0);
    int w      = tbl_int(L, 1, "w", 120);
    int h      = tbl_int(L, 1, "h", 12);
    int min_v  = tbl_int(L, 1, "min", 0);
    int max_v  = tbl_int(L, 1, "max", 100);
    int val    = tbl_int(L, 1, "value", 50);
    uint32_t col = tbl_u32(L, 1, "color", 0x3DF5FF);
    uint32_t bg  = tbl_u32(L, 1, "bg", 0x1E294B);
    lua_pushinteger(L, luna_ui_create_bar(parent, scr, x, y, w, h, min_v, max_v, val, col, bg));
    return 1;
}
static int l_ui_slider(lua_State *L) {
    luaL_checktype(L, 1, LUA_TTABLE);
    int parent = tbl_int(L, 1, "parent", -1);
    int scr    = parse_screen_str(tbl_str(L, 1, "screen", "bottom"), 1);
    int x      = tbl_int(L, 1, "x", 0);
    int y      = tbl_int(L, 1, "y", 0);
    int w      = tbl_int(L, 1, "w", 180);
    int h      = tbl_int(L, 1, "h", 10);
    int min_v  = tbl_int(L, 1, "min", 0);
    int max_v  = tbl_int(L, 1, "max", 100);
    int val    = tbl_int(L, 1, "value", 50);
    int cb_ref = LUA_NOREF;
    lua_getfield(L, 1, "on_change");
    if (lua_isfunction(L, -1)) {
        cb_ref = luaL_ref(L, LUA_REGISTRYINDEX);
    } else {
        lua_pop(L, 1);
    }
    lua_pushinteger(L, luna_ui_create_slider(parent, scr, x, y, w, h, min_v, max_v, val, cb_ref));
    return 1;
}
static int l_ui_set_text(lua_State *L) {
    luna_ui_set_text((int)luaL_checkinteger(L, 1), luaL_checkstring(L, 2));
    return 0;
}
static int l_ui_set_value(lua_State *L) {
    luna_ui_set_value((int)luaL_checkinteger(L, 1), (int)luaL_checkinteger(L, 2));
    return 0;
}
static int l_ui_set_bg_color(lua_State *L) {
    luna_ui_set_bg_color((int)luaL_checkinteger(L, 1), (uint32_t)luaL_checkinteger(L, 2));
    return 0;
}
static int l_ui_set_visible(lua_State *L) {
    luna_ui_set_visible((int)luaL_checkinteger(L, 1), lua_toboolean(L, 2) != 0);
    return 0;
}
static int l_ui_toast(lua_State *L) {
    const char *t = luaL_checkstring(L, 1);
    const char *s = luaL_optstring(L, 2, "");
    uint32_t col  = (uint32_t)luaL_optinteger(L, 3, 0x3DF5FF);
    luna_ui_toast(t, s, col);
    return 0;
}

static const luaL_Reg g_ui_funcs[] = {
    {"clear",        l_ui_clear},
    {"set_bg",       l_ui_set_bg},
    {"panel",        l_ui_panel},
    {"scroll_to_y",  l_ui_scroll_to_y},
    {"scroll_to_view", l_ui_scroll_to_view},
    {"get_scroll_y", l_ui_get_scroll_y},
    {"label",        l_ui_label},
    {"button",       l_ui_button},
    {"bar",          l_ui_bar},
    {"slider",       l_ui_slider},
    {"set_text",     l_ui_set_text},
    {"set_value",    l_ui_set_value},
    {"set_bg_color", l_ui_set_bg_color},
    {"set_visible",  l_ui_set_visible},
    {"toast",        l_ui_toast},
    {NULL, NULL}
};

/* ==================== luna.input ==================== */
static int l_in_pressed(lua_State *L) {
    uint32_t b = parse_btn_name(luaL_checkstring(L, 1));
    lua_pushboolean(L, g_ctx && g_ctx->input && (g_ctx->input->buttons & b) != 0);
    return 1;
}
static int l_in_just_pressed(lua_State *L) {
    uint32_t b = parse_btn_name(luaL_checkstring(L, 1));
    bool jp = g_ctx && g_ctx->input && ((g_ctx->input->buttons & b) != 0) && ((g_ctx->input->prev_buttons & b) == 0);
    lua_pushboolean(L, jp);
    return 1;
}
static int l_in_released(lua_State *L) {
    uint32_t b = parse_btn_name(luaL_checkstring(L, 1));
    bool rel = g_ctx && g_ctx->input && ((g_ctx->input->buttons & b) == 0) && ((g_ctx->input->prev_buttons & b) != 0);
    lua_pushboolean(L, rel);
    return 1;
}
static int l_in_stick(lua_State *L) {
    const char *which = luaL_optstring(L, 1, "left");
    if (!g_ctx || !g_ctx->input) { lua_pushnumber(L, 0); lua_pushnumber(L, 0); return 2; }
    if (strcmp(which, "right") == 0) {
        lua_pushnumber(L, g_ctx->input->rx);
        lua_pushnumber(L, g_ctx->input->ry);
    } else {
        lua_pushnumber(L, g_ctx->input->lx);
        lua_pushnumber(L, g_ctx->input->ly);
    }
    return 2;
}
static int l_in_touch(lua_State *L) {
    if (!g_ctx || !g_ctx->input) {
        lua_pushboolean(L, 0); lua_pushinteger(L, 0); lua_pushinteger(L, 0); return 3;
    }
    lua_pushboolean(L, g_ctx->input->touch_pressed);
    lua_pushinteger(L, g_ctx->input->touch_x);
    lua_pushinteger(L, g_ctx->input->touch_y);
    return 3;
}
static int l_in_lid_open(lua_State *L) {
    lua_pushboolean(L, g_ctx && g_ctx->input ? g_ctx->input->lid_open : true);
    return 1;
}

static const luaL_Reg g_input_funcs[] = {
    {"pressed",      l_in_pressed},
    {"just_pressed", l_in_just_pressed},
    {"released",     l_in_released},
    {"stick",        l_in_stick},
    {"touch",        l_in_touch},
    {"lid_open",     l_in_lid_open},
    {NULL, NULL}
};

/* ==================== luna.audio ==================== */
static int l_audio_beep(lua_State *L) {
    float freq = (float)luaL_checknumber(L, 1);
    int   ms   = (int)luaL_checkinteger(L, 2);
    const char *w = luaL_optstring(L, 3, "square");
    float vol  = (float)luaL_optnumber(L, 4, 0.4);
    luna_wave_t wt = LUNA_WAVE_SQUARE;
    if (strcmp(w, "triangle") == 0) wt = LUNA_WAVE_TRIANGLE;
    else if (strcmp(w, "saw") == 0) wt = LUNA_WAVE_SAW;
    else if (strcmp(w, "noise") == 0) wt = LUNA_WAVE_NOISE;
    luna_audio_beep(freq, ms, wt, vol);
    return 0;
}
static int l_audio_sfx(lua_State *L) {
    luna_audio_sfx(luaL_checkstring(L, 1));
    return 0;
}
static int l_audio_set_vol(lua_State *L) {
    luna_audio_set_volume((int)luaL_checkinteger(L, 1));
    return 0;
}
static int l_audio_get_vol(lua_State *L) {
    lua_pushinteger(L, luna_audio_get_volume());
    return 1;
}

static const luaL_Reg g_audio_funcs[] = {
    {"beep",       l_audio_beep},
    {"sfx",        l_audio_sfx},
    {"set_volume", l_audio_set_vol},
    {"get_volume", l_audio_get_vol},
    {NULL, NULL}
};

/* ==================== luna.ach ==================== */
static int l_ach_unlock(lua_State *L) {
    const char *id    = luaL_checkstring(L, 1);
    const char *title = luaL_optstring(L, 2, id);
    const char *desc  = luaL_optstring(L, 3, "Achievement unlocked!");
    int idx = find_ach(id);
    if (idx < 0 && g_ach_count < LUNA_MAX_ACH) {
        idx = g_ach_count++;
        snprintf(g_achs[idx].id, sizeof(g_achs[idx].id), "%s", id);
        g_achs[idx].max = 1;
    }
    if (idx >= 0) {
        snprintf(g_achs[idx].title, sizeof(g_achs[idx].title), "%s", title);
        snprintf(g_achs[idx].desc, sizeof(g_achs[idx].desc), "%s", desc);
        if (!g_achs[idx].unlocked) {
            g_achs[idx].unlocked = 1;
            g_achs[idx].cur = g_achs[idx].max;
            save_achievements();
            char banner[96];
            snprintf(banner, sizeof(banner), "TROPHY: %s", g_achs[idx].title);
            luna_ui_toast(banner, g_achs[idx].desc, 0xFACC15);
            luna_audio_sfx("achievement");
            lua_pushboolean(L, 1);
            return 1;
        }
    }
    lua_pushboolean(L, 0);
    return 1;
}
static int l_ach_progress(lua_State *L) {
    const char *id = luaL_checkstring(L, 1);
    int cur = (int)luaL_checkinteger(L, 2);
    int max = (int)luaL_checkinteger(L, 3);
    int idx = find_ach(id);
    if (idx < 0 && g_ach_count < LUNA_MAX_ACH) {
        idx = g_ach_count++;
        snprintf(g_achs[idx].id, sizeof(g_achs[idx].id), "%s", id);
        snprintf(g_achs[idx].title, sizeof(g_achs[idx].title), "%s", id);
        snprintf(g_achs[idx].desc, sizeof(g_achs[idx].desc), "%s", "");
        g_achs[idx].unlocked = 0;
    }
    if (idx >= 0) {
        g_achs[idx].cur = cur;
        g_achs[idx].max = max > 0 ? max : 1;
        if (cur >= g_achs[idx].max && !g_achs[idx].unlocked) {
            g_achs[idx].unlocked = 1;
            char banner[96];
            snprintf(banner, sizeof(banner), "TROPHY: %s", g_achs[idx].title);
            luna_ui_toast(banner, g_achs[idx].desc, 0xFACC15);
            luna_audio_sfx("achievement");
        }
        save_achievements();
    }
    return 0;
}
static int l_ach_list(lua_State *L) {
    lua_newtable(L);
    for (int i = 0; i < g_ach_count; i++) {
        lua_newtable(L);
        lua_pushstring(L, g_achs[i].id);       lua_setfield(L, -2, "id");
        lua_pushstring(L, g_achs[i].title);    lua_setfield(L, -2, "title");
        lua_pushstring(L, g_achs[i].desc);     lua_setfield(L, -2, "desc");
        lua_pushboolean(L, g_achs[i].unlocked);lua_setfield(L, -2, "unlocked");
        lua_pushinteger(L, g_achs[i].cur);     lua_setfield(L, -2, "cur");
        lua_pushinteger(L, g_achs[i].max);     lua_setfield(L, -2, "max");
        lua_rawseti(L, -2, i + 1);
    }
    return 1;
}

static const luaL_Reg g_ach_funcs[] = {
    {"unlock",   l_ach_unlock},
    {"progress", l_ach_progress},
    {"list",     l_ach_list},
    {NULL, NULL}
};

/* ==================== luna.sys ==================== */
static int l_sys_fps(lua_State *L) {
    lua_pushnumber(L, g_ctx ? g_ctx->fps : 60.0);
    return 1;
}
static int l_sys_mem_kb(lua_State *L) {
    int kb = lua_gc(L, LUA_GCCOUNT, 0);
    lua_pushinteger(L, kb);
    return 1;
}
static int l_sys_ticks_ms(lua_State *L) {
    uint32_t ms = (g_ctx && g_ctx->hal && g_ctx->hal->get_ticks_ms) ? g_ctx->hal->get_ticks_ms() : 0;
    lua_pushinteger(L, (lua_Integer)ms);
    return 1;
}
static int l_sys_launch_game(lua_State *L) {
    const char *id = luaL_checkstring(L, 1);
    if (g_ctx) {
        snprintf(g_ctx->pending_launch, sizeof(g_ctx->pending_launch), "%s", id);
    }
    return 0;
}
static int l_sys_exit_to_launcher(lua_State *L) {
    (void)L;
    if (g_ctx) g_ctx->pending_exit_to_launcher = true;
    return 0;
}
static int l_sys_list_games(lua_State *L) {
    lua_newtable(L);

    lua_newtable(L);
    lua_pushstring(L, "luna_obby");               lua_setfield(L, -2, "id");
    lua_pushstring(L, "LUNA OBBY");               lua_setfield(L, -2, "title");
    lua_pushstring(L, "Parkour Obby - 8 Stages"); lua_setfield(L, -2, "genre");
    lua_pushstring(L, "v1.0 - 100% Lua 5.4");     lua_setfield(L, -2, "meta");
    lua_rawseti(L, -2, 1);

    lua_newtable(L);
    lua_pushstring(L, "luna_doom");               lua_setfield(L, -2, "id");
    lua_pushstring(L, "LUNA DOOM");               lua_setfield(L, -2, "title");
    lua_pushstring(L, "3D Zombie Raycaster");     lua_setfield(L, -2, "genre");
    lua_pushstring(L, "v1.0 - 100% Lua 5.4");     lua_setfield(L, -2, "meta");
    lua_rawseti(L, -2, 2);

    lua_newtable(L);
    lua_pushstring(L, "lunar_drifter");           lua_setfield(L, -2, "id");
    lua_pushstring(L, "LUNAR DRIFTER");           lua_setfield(L, -2, "title");
    lua_pushstring(L, "Twin-Stick Space Arcade"); lua_setfield(L, -2, "genre");
    lua_pushstring(L, "v1.0 - 100% Lua 5.4");     lua_setfield(L, -2, "meta");
    lua_rawseti(L, -2, 3);

    return 1;
}
static int l_sys_platform(lua_State *L) {
    const char *p = (g_ctx && g_ctx->hal && g_ctx->hal->get_platform) ? g_ctx->hal->get_platform() : "LunaOS";
    lua_pushstring(L, p);
    return 1;
}
static int l_sys_battery(lua_State *L) {
    lua_pushinteger(L, (g_ctx && g_ctx->input) ? g_ctx->input->battery_pct : 100);
    return 1;
}
static int l_sys_wifi(lua_State *L) {
    lua_pushboolean(L, (g_ctx && g_ctx->input) ? g_ctx->input->wifi_connected : true);
    return 1;
}
static int l_sys_set_wifi(lua_State *L) {
    bool en = lua_toboolean(L, 1) != 0;
    if (g_ctx && g_ctx->input) g_ctx->input->wifi_connected = en;
    return 0;
}
static int l_sys_set_brightness(lua_State *L) {
    int pct = (int)luaL_checkinteger(L, 1);
    if (pct < 10) pct = 10;
    if (pct > 100) pct = 100;
    if (g_ctx) {
        g_ctx->brightness = pct;
        if (g_ctx->hal && g_ctx->hal->set_brightness) g_ctx->hal->set_brightness((uint8_t)pct);
    }
    return 0;
}
static int l_sys_get_brightness(lua_State *L) {
    lua_pushinteger(L, g_ctx ? g_ctx->brightness : 85);
    return 1;
}
static int l_sys_boot_tab(lua_State *L) {
    lua_pushstring(L, (g_ctx && g_ctx->boot_tab[0]) ? g_ctx->boot_tab : "games");
    return 1;
}

static const luaL_Reg g_sys_funcs[] = {
    {"fps",              l_sys_fps},
    {"mem_kb",           l_sys_mem_kb},
    {"ticks_ms",         l_sys_ticks_ms},
    {"launch_game",      l_sys_launch_game},
    {"exit_to_launcher", l_sys_exit_to_launcher},
    {"list_games",       l_sys_list_games},
    {"platform",         l_sys_platform},
    {"battery",          l_sys_battery},
    {"wifi",             l_sys_wifi},
    {"set_wifi",         l_sys_set_wifi},
    {"set_brightness",   l_sys_set_brightness},
    {"get_brightness",   l_sys_get_brightness},
    {"boot_tab",         l_sys_boot_tab},
    {NULL, NULL}
};

void luna_bridge_register(lua_State *L, luna_ctx_t *ctx) {
    g_ctx = ctx;

    lua_newtable(L); /* luna */

    luaL_newlib(L, g_gfx_funcs);   lua_setfield(L, -2, "gfx");
    luaL_newlib(L, g_ui_funcs);    lua_setfield(L, -2, "ui");
    luaL_newlib(L, g_input_funcs); lua_setfield(L, -2, "input");
    luaL_newlib(L, g_audio_funcs); lua_setfield(L, -2, "audio");
    luaL_newlib(L, g_ach_funcs);   lua_setfield(L, -2, "ach");
    luaL_newlib(L, g_sys_funcs);   lua_setfield(L, -2, "sys");

    lua_setglobal(L, "luna");
}
