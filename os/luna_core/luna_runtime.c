#include "luna_runtime.h"
#include "luna_bridge.h"
#include "luna_gfx.h"
#include "luna_ui.h"
#include "luna_audio.h"
#include "lua.h"
#include "lauxlib.h"
#include "lualib.h"
#include <stdio.h>
#include <string.h>

static luna_ctx_t g_ctx;
static lua_State *g_L = NULL;
static bool g_in_game = false;
static bool g_in_error = false;
static float g_fps_acc = 0.0f;
static int   g_fps_frames = 0;

static void close_lua(void) {
    luna_ui_unbind_lua();
    if (g_L) {
        lua_close(g_L);
        g_L = NULL;
    }
}

static void open_sandboxed_lua(void) {
    close_lua();
    luna_ui_clear(-1);
    luna_gfx_reset_sprites();
    luna_gfx_set_resolution(LUNA_TOP_LOGICAL_W, LUNA_TOP_LOGICAL_H);
    luna_gfx_camera(0, 0);

    g_L = luaL_newstate();
    /* Open safe standard libraries (sandboxed: no io/os/package.loadlib) */
    luaL_requiref(g_L, "_G", luaopen_base, 1); lua_pop(g_L, 1);
    luaL_requiref(g_L, LUA_TABLIBNAME, luaopen_table, 1); lua_pop(g_L, 1);
    luaL_requiref(g_L, LUA_STRLIBNAME, luaopen_string, 1); lua_pop(g_L, 1);
    luaL_requiref(g_L, LUA_MATHLIBNAME, luaopen_math, 1); lua_pop(g_L, 1);
    luaL_requiref(g_L, LUA_UTF8LIBNAME, luaopen_utf8, 1); lua_pop(g_L, 1);

    luna_ui_bind_lua(g_L);
    luna_bridge_register(g_L, &g_ctx);
}

static void handle_lua_error(const char *stage, const char *err) {
    fprintf(stderr, "[LunaOS] Lua error (%s): %s\n", stage, err ? err : "(null)");
    g_in_error = true;
    luna_gfx_set_screen(LUNA_SCREEN_TOP);
    luna_gfx_set_resolution(LUNA_TOP_LOGICAL_W, LUNA_TOP_LOGICAL_H);
    luna_gfx_camera(0, 0);
    luna_gfx_clear(0x1A0B14);
    luna_gfx_text("LUNAOS SANDBOX CAUGHT ERROR", 12, 16, 0xFF4D6D, 1);
    luna_gfx_text(stage, 12, 32, 0xFACC15, 1);
    luna_gfx_text("RTOS & OS kernel still healthy.", 12, 52, 0x94A3B8, 1);
    luna_gfx_text("Press HOME to return to Launcher.", 12, 68, 0x3DF5FF, 1);
    luna_gfx_present_top();
    luna_ui_show_error("LUA SANDBOX ERROR", err);
}

static bool load_script(const char *full_path, bool is_game) {
    g_in_error = false;
    g_in_game = is_game;
    open_sandboxed_lua();

    if (luaL_dofile(g_L, full_path) != LUA_OK) {
        const char *err = lua_tostring(g_L, -1);
        handle_lua_error("load", err);
        lua_pop(g_L, 1);
        return false;
    }

    lua_getglobal(g_L, "init");
    if (lua_isfunction(g_L, -1)) {
        if (lua_pcall(g_L, 0, 0, 0) != LUA_OK) {
            const char *err = lua_tostring(g_L, -1);
            handle_lua_error("init()", err);
            lua_pop(g_L, 1);
            return false;
        }
    } else {
        lua_pop(g_L, 1);
    }
    return true;
}

bool luna_runtime_init(luna_hal_t *hal, luna_input_state_t *input, const char *boot_tab) {
    memset(&g_ctx, 0, sizeof(g_ctx));
    g_ctx.hal = hal;
    g_ctx.input = input;
    g_ctx.fps = 60.0f;
    g_ctx.brightness = 85;
    if (boot_tab && boot_tab[0]) {
        snprintf(g_ctx.boot_tab, sizeof(g_ctx.boot_tab), "%s", boot_tab);
    } else {
        snprintf(g_ctx.boot_tab, sizeof(g_ctx.boot_tab), "games");
    }

    luna_audio_init();
    luna_gfx_init(hal);
    luna_ui_init(hal, input);
    luna_bridge_init_achievements(hal->save_dir);

    return luna_runtime_launch_launcher();
}

void luna_runtime_shutdown(void) {
    close_lua();
}

bool luna_runtime_launch_launcher(void) {
    char path[512];
    snprintf(path, sizeof(path), "%s/system/launcher.lua", g_ctx.hal->lua_root);
    return load_script(path, false);
}

bool luna_runtime_launch_game(const char *game_id) {
    char path[512];
    if (strstr(game_id, ".lua")) {
        snprintf(path, sizeof(path), "%s/%s", g_ctx.hal->lua_root, game_id);
    } else if (g_ctx.hal->games_root && g_ctx.hal->games_root[0]) {
        /* Desktop: top-level games/ beside os/ (or an explicit --games-root) */
        snprintf(path, sizeof(path), "%s/%s/main.lua", g_ctx.hal->games_root, game_id);
    } else {
        /* Legacy layout / fallback: <lua_root>/games/<id>/main.lua */
        snprintf(path, sizeof(path), "%s/games/%s/main.lua", g_ctx.hal->lua_root, game_id);
    }
    return load_script(path, true);
}

void luna_runtime_step(float dt_sec, uint32_t dt_ms) {
    g_fps_acc += dt_sec;
    g_fps_frames++;
    if (g_fps_acc >= 0.5f) {
        g_ctx.fps = (float)g_fps_frames / g_fps_acc;
        g_fps_acc = 0.0f;
        g_fps_frames = 0;
    }

    /* Global HOME button intercept: exit game or error screen cleanly */
    bool home_jp = ((g_ctx.input->buttons & LUNA_BTN_HOME) != 0) &&
                   ((g_ctx.input->prev_buttons & LUNA_BTN_HOME) == 0);
    if (home_jp && (g_in_game || g_in_error)) {
        luna_audio_sfx("click");
        luna_runtime_launch_launcher();
        return;
    }
    if (g_in_error) {
        bool a_jp = ((g_ctx.input->buttons & LUNA_BTN_A) != 0) &&
                    ((g_ctx.input->prev_buttons & LUNA_BTN_A) == 0);
        if (a_jp) {
            luna_runtime_launch_launcher();
            return;
        }
        luna_ui_tick(dt_ms);
        return;
    }

    /* Handle deferred transitions requested from Lua callbacks */
    if (g_ctx.pending_exit_to_launcher) {
        g_ctx.pending_exit_to_launcher = false;
        luna_runtime_launch_launcher();
        return;
    }
    if (g_ctx.pending_launch[0]) {
        char target[128];
        snprintf(target, sizeof(target), "%s", g_ctx.pending_launch);
        g_ctx.pending_launch[0] = '\0';
        luna_runtime_launch_game(target);
        return;
    }

    /* Tick LVGL (processes touch events & Lua button/slider callbacks) */
    luna_ui_tick(dt_ms);

    /* Re-check transitions triggered during LVGL click callbacks */
    if (g_ctx.pending_exit_to_launcher) {
        g_ctx.pending_exit_to_launcher = false;
        luna_runtime_launch_launcher();
        return;
    }
    if (g_ctx.pending_launch[0]) {
        char target[128];
        snprintf(target, sizeof(target), "%s", g_ctx.pending_launch);
        g_ctx.pending_launch[0] = '\0';
        luna_runtime_launch_game(target);
        return;
    }

    luna_gfx_tick_shake();

    if (g_L) {
        lua_getglobal(g_L, "update");
        if (lua_isfunction(g_L, -1)) {
            lua_pushnumber(g_L, dt_sec);
            if (lua_pcall(g_L, 1, 0, 0) != LUA_OK) {
                const char *err = lua_tostring(g_L, -1);
                handle_lua_error("update(dt)", err);
                lua_pop(g_L, 1);
                return;
            }
        } else {
            lua_pop(g_L, 1);
        }

        lua_getglobal(g_L, "draw");
        if (lua_isfunction(g_L, -1)) {
            if (lua_pcall(g_L, 0, 0, 0) != LUA_OK) {
                const char *err = lua_tostring(g_L, -1);
                handle_lua_error("draw()", err);
                lua_pop(g_L, 1);
                return;
            }
        } else {
            lua_pop(g_L, 1);
        }
    }

    if (luna_gfx_top_dirty()) {
        luna_gfx_present_top();
        luna_gfx_clear_top_dirty();
    }
}

int luna_runtime_get_mem_kb(void) {
    return g_L ? lua_gc(g_L, LUA_GCCOUNT, 0) : 0;
}

float luna_runtime_get_fps(void) {
    return g_ctx.fps;
}

bool luna_runtime_in_game(void) {
    return g_in_game;
}
