#include "luna_ui.h"
#include "lvgl.h"
#include "lauxlib.h"
#include <stdio.h>
#include <string.h>

typedef enum {
    WTYPE_NONE = 0,
    WTYPE_PANEL,
    WTYPE_LABEL,
    WTYPE_BUTTON,
    WTYPE_BAR,
    WTYPE_SLIDER
} luna_wtype_t;

typedef struct {
    lv_obj_t *obj;
    lv_obj_t *sub_label; /* for buttons */
    luna_wtype_t type;
    int screen;          /* 0=top, 1=bottom */
    int cb_ref;          /* LUA_NOREF or registry ref */
} luna_widget_t;

static luna_hal_t *g_hal = NULL;
static luna_input_state_t *g_input = NULL;
static lua_State *g_L = NULL;

static lv_display_t *g_top_disp = NULL;
static lv_display_t *g_bot_disp = NULL;
static lv_indev_t   *g_touch_indev = NULL;

/* Partial draw buffers (RGB565) */
static uint16_t g_top_draw_buf[LUNA_TOP_W * 40];
static uint16_t g_bot_draw_buf[LUNA_BOT_W * 40];

static bool g_top_ui_active = false;
static luna_widget_t g_widgets[LUNA_UI_MAX_WIDGETS];

/* Toast overlay on bottom display top layer */
static lv_obj_t *g_toast_panel = NULL;
static lv_obj_t *g_toast_title = NULL;
static lv_obj_t *g_toast_sub   = NULL;
static int g_toast_timer_ms    = 0;

static void flush_top_cb(lv_display_t *disp, const lv_area_t *area, uint8_t *px_map) {
    if (g_hal && g_hal->top_fb && g_top_ui_active) {
        const uint16_t *src = (const uint16_t *)px_map;
        int w = area->x2 - area->x1 + 1;
        for (int y = area->y1; y <= area->y2; y++) {
            memcpy(&g_hal->top_fb[y * LUNA_TOP_W + area->x1], src, (size_t)w * sizeof(uint16_t));
            src += w;
        }
        if (g_hal->flush_top) {
            g_hal->flush_top(area->x1, area->y1, area->x2, area->y2, (const uint16_t *)px_map);
        }
    }
    lv_display_flush_ready(disp);
}

static void flush_bot_cb(lv_display_t *disp, const lv_area_t *area, uint8_t *px_map) {
    if (g_hal && g_hal->bot_fb) {
        const uint16_t *src = (const uint16_t *)px_map;
        int w = area->x2 - area->x1 + 1;
        for (int y = area->y1; y <= area->y2; y++) {
            memcpy(&g_hal->bot_fb[y * LUNA_BOT_W + area->x1], src, (size_t)w * sizeof(uint16_t));
            src += w;
        }
        if (g_hal->flush_bot) {
            g_hal->flush_bot(area->x1, area->y1, area->x2, area->y2, (const uint16_t *)px_map);
        }
    }
    lv_display_flush_ready(disp);
}

static void touch_read_cb(lv_indev_t *indev, lv_indev_data_t *data) {
    (void)indev;
    if (!g_input) {
        data->state = LV_INDEV_STATE_RELEASED;
        return;
    }
    data->point.x = g_input->touch_x;
    data->point.y = g_input->touch_y;
    data->state = g_input->touch_pressed ? LV_INDEV_STATE_PRESSED : LV_INDEV_STATE_RELEASED;
}

static const lv_font_t *pick_font(int font_size) {
    if (font_size >= 19) return &lv_font_montserrat_20;
    if (font_size >= 15) return &lv_font_montserrat_16;
    if (font_size <= 12) return &lv_font_montserrat_12;
    return &lv_font_montserrat_14;
}

static lv_obj_t *resolve_parent(int parent_id, int screen) {
    if (parent_id >= 0 && parent_id < LUNA_UI_MAX_WIDGETS && g_widgets[parent_id].obj) {
        return g_widgets[parent_id].obj;
    }
    if (screen == 0) {
        g_top_ui_active = true;
        return lv_display_get_screen_active(g_top_disp);
    }
    return lv_display_get_screen_active(g_bot_disp);
}

static int alloc_widget_slot(void) {
    for (int i = 0; i < LUNA_UI_MAX_WIDGETS; i++) {
        if (g_widgets[i].type == WTYPE_NONE) {
            g_widgets[i].cb_ref = LUA_NOREF;
            return i;
        }
    }
    return -1;
}

static void btn_event_cb(lv_event_t *e) {
    if (!g_L) return;
    int id = (int)(intptr_t)lv_event_get_user_data(e);
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS) return;
    int ref = g_widgets[id].cb_ref;
    if (ref == LUA_NOREF) return;

    lua_rawgeti(g_L, LUA_REGISTRYINDEX, ref);
    if (lua_isfunction(g_L, -1)) {
        if (lua_pcall(g_L, 0, 0, 0) != LUA_OK) {
            const char *err = lua_tostring(g_L, -1);
            fprintf(stderr, "[LunaUI] on_click Lua error: %s\n", err ? err : "(unknown)");
            lua_pop(g_L, 1);
        }
    } else {
        lua_pop(g_L, 1);
    }
}

static void slider_event_cb(lv_event_t *e) {
    if (!g_L) return;
    int id = (int)(intptr_t)lv_event_get_user_data(e);
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS) return;
    int ref = g_widgets[id].cb_ref;
    if (ref == LUA_NOREF) return;

    int val = (int)lv_slider_get_value(g_widgets[id].obj);
    lua_rawgeti(g_L, LUA_REGISTRYINDEX, ref);
    if (lua_isfunction(g_L, -1)) {
        lua_pushinteger(g_L, val);
        if (lua_pcall(g_L, 1, 0, 0) != LUA_OK) {
            const char *err = lua_tostring(g_L, -1);
            fprintf(stderr, "[LunaUI] on_change Lua error: %s\n", err ? err : "(unknown)");
            lua_pop(g_L, 1);
        }
    } else {
        lua_pop(g_L, 1);
    }
}

void luna_ui_init(luna_hal_t *hal, luna_input_state_t *input) {
    g_hal = hal;
    g_input = input;
    memset(g_widgets, 0, sizeof(g_widgets));
    for (int i = 0; i < LUNA_UI_MAX_WIDGETS; i++) g_widgets[i].cb_ref = LUA_NOREF;

    lv_init();

    /* Top display (480x320 RGB565) */
    g_top_disp = lv_display_create(LUNA_TOP_W, LUNA_TOP_H);
    lv_display_set_color_format(g_top_disp, LV_COLOR_FORMAT_RGB565);
    lv_display_set_buffers(g_top_disp, g_top_draw_buf, NULL, sizeof(g_top_draw_buf), LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(g_top_disp, flush_top_cb);

    /* Bottom display (320x240 RGB565) - default for UI widgets */
    g_bot_disp = lv_display_create(LUNA_BOT_W, LUNA_BOT_H);
    lv_display_set_color_format(g_bot_disp, LV_COLOR_FORMAT_RGB565);
    lv_display_set_buffers(g_bot_disp, g_bot_draw_buf, NULL, sizeof(g_bot_draw_buf), LV_DISPLAY_RENDER_MODE_PARTIAL);
    lv_display_set_flush_cb(g_bot_disp, flush_bot_cb);
    lv_display_set_default(g_bot_disp);

    /* Style default screens dark navy */
    lv_obj_t *bot_scr = lv_display_get_screen_active(g_bot_disp);
    lv_obj_set_style_bg_color(bot_scr, lv_color_hex(0x0B1026), 0);
    lv_obj_set_style_bg_opa(bot_scr, LV_OPA_COVER, 0);
    lv_obj_remove_flag(bot_scr, LV_OBJ_FLAG_SCROLLABLE);

    /* Touch input device bound to bottom display */
    g_touch_indev = lv_indev_create();
    lv_indev_set_type(g_touch_indev, LV_INDEV_TYPE_POINTER);
    lv_indev_set_display(g_touch_indev, g_bot_disp);
    lv_indev_set_read_cb(g_touch_indev, touch_read_cb);

    /* Build persistent toast banner on bottom top layer */
    lv_obj_t *top_layer = lv_display_get_layer_top(g_bot_disp);
    g_toast_panel = lv_obj_create(top_layer);
    lv_obj_set_size(g_toast_panel, 288, 44);
    lv_obj_set_pos(g_toast_panel, 16, 6);
    lv_obj_set_style_bg_color(g_toast_panel, lv_color_hex(0x131B3A), 0);
    lv_obj_set_style_bg_opa(g_toast_panel, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(g_toast_panel, lv_color_hex(0x3DF5FF), 0);
    lv_obj_set_style_border_width(g_toast_panel, 2, 0);
    lv_obj_set_style_radius(g_toast_panel, 8, 0);
    lv_obj_set_style_pad_all(g_toast_panel, 4, 0);
    lv_obj_remove_flag(g_toast_panel, LV_OBJ_FLAG_SCROLLABLE);

    g_toast_title = lv_label_create(g_toast_panel);
    lv_obj_set_pos(g_toast_title, 6, 1);
    lv_obj_set_style_text_font(g_toast_title, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(g_toast_title, lv_color_hex(0x3DF5FF), 0);
    lv_label_set_text(g_toast_title, "");

    g_toast_sub = lv_label_create(g_toast_panel);
    lv_obj_set_pos(g_toast_sub, 6, 17);
    lv_obj_set_style_text_font(g_toast_sub, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(g_toast_sub, lv_color_hex(0xE2E8F0), 0);
    lv_label_set_text(g_toast_sub, "");

    lv_obj_add_flag(g_toast_panel, LV_OBJ_FLAG_HIDDEN);
    g_toast_timer_ms = 0;
}

void luna_ui_bind_lua(lua_State *L) {
    g_L = L;
}

void luna_ui_unbind_lua(void) {
    if (g_L) {
        for (int i = 0; i < LUNA_UI_MAX_WIDGETS; i++) {
            if (g_widgets[i].cb_ref != LUA_NOREF) {
                luaL_unref(g_L, LUA_REGISTRYINDEX, g_widgets[i].cb_ref);
                g_widgets[i].cb_ref = LUA_NOREF;
            }
        }
    }
    g_L = NULL;
}

void luna_ui_clear(int screen) {
    for (int i = 0; i < LUNA_UI_MAX_WIDGETS; i++) {
        if (g_widgets[i].type == WTYPE_NONE) continue;
        if (screen == -1 || g_widgets[i].screen == screen) {
            if (g_L && g_widgets[i].cb_ref != LUA_NOREF) {
                luaL_unref(g_L, LUA_REGISTRYINDEX, g_widgets[i].cb_ref);
            }
            g_widgets[i].obj = NULL;
            g_widgets[i].sub_label = NULL;
            g_widgets[i].type = WTYPE_NONE;
            g_widgets[i].cb_ref = LUA_NOREF;
        }
    }
    if (screen == -1 || screen == 1) {
        lv_obj_clean(lv_display_get_screen_active(g_bot_disp));
    }
    if (screen == -1 || screen == 0) {
        lv_obj_clean(lv_display_get_screen_active(g_top_disp));
        g_top_ui_active = false;
    }
}

void luna_ui_set_bg(uint32_t rgb24, int screen) {
    lv_obj_t *scr = (screen == 0) ? lv_display_get_screen_active(g_top_disp)
                                  : lv_display_get_screen_active(g_bot_disp);
    if (screen == 0) g_top_ui_active = true;
    lv_obj_set_style_bg_color(scr, lv_color_hex(rgb24), 0);
    lv_obj_set_style_bg_opa(scr, LV_OPA_COVER, 0);
}

int luna_ui_create_panel(int parent_id, int screen, int x, int y, int w, int h,
                         uint32_t bg, uint32_t border, int border_w, int radius) {
    return luna_ui_create_panel_ex(parent_id, screen, x, y, w, h, bg, border, border_w, radius, false, LUA_NOREF);
}

int luna_ui_create_panel_ex(int parent_id, int screen, int x, int y, int w, int h,
                            uint32_t bg, uint32_t border, int border_w, int radius,
                            bool scrollable, int lua_cb_ref) {
    int id = alloc_widget_slot();
    if (id < 0) return -1;
    lv_obj_t *parent = resolve_parent(parent_id, screen);
    lv_obj_t *obj = lv_obj_create(parent);
    lv_obj_set_pos(obj, x, y);
    lv_obj_set_size(obj, w, h);
    lv_obj_set_style_bg_color(obj, lv_color_hex(bg), 0);
    lv_obj_set_style_bg_opa(obj, LV_OPA_COVER, 0);
    lv_obj_set_style_border_color(obj, lv_color_hex(border), 0);
    lv_obj_set_style_border_width(obj, border_w, 0);
    lv_obj_set_style_radius(obj, radius, 0);
    lv_obj_set_style_pad_all(obj, 0, 0);
    if (scrollable) {
        /* Native LVGL vertical scrolling: touch drag, momentum, auto scrollbar */
        lv_obj_add_flag(obj, LV_OBJ_FLAG_SCROLLABLE);
        lv_obj_set_scroll_dir(obj, LV_DIR_VER);
        lv_obj_set_scrollbar_mode(obj, LV_SCROLLBAR_MODE_AUTO);
        lv_obj_remove_flag(obj, LV_OBJ_FLAG_SCROLL_ELASTIC);   /* no rubber-band jitter */
        lv_obj_set_style_width(obj, 3, LV_PART_SCROLLBAR);
        lv_obj_set_style_radius(obj, 2, LV_PART_SCROLLBAR);
        lv_obj_set_style_bg_opa(obj, LV_OPA_COVER, LV_PART_SCROLLBAR);
        lv_obj_set_style_pad_right(obj, 2, LV_PART_SCROLLBAR);
        lv_obj_set_style_pad_top(obj, 2, LV_PART_SCROLLBAR);
        lv_obj_set_style_pad_bottom(obj, 2, LV_PART_SCROLLBAR);
        /* Sleek cyan -> violet vertical gradient thumb */
        lv_obj_set_style_bg_color(obj, lv_color_hex(0x3DF5FF), LV_PART_SCROLLBAR);
        lv_obj_set_style_bg_grad_color(obj, lv_color_hex(0x8B5CF6), LV_PART_SCROLLBAR);
        lv_obj_set_style_bg_grad_dir(obj, LV_GRAD_DIR_VER, LV_PART_SCROLLBAR);
    } else {
        lv_obj_remove_flag(obj, LV_OBJ_FLAG_SCROLLABLE);
    }

    g_widgets[id].obj = obj;
    g_widgets[id].type = WTYPE_PANEL;
    g_widgets[id].screen = screen;
    if (lua_cb_ref != LUA_NOREF) {
        g_widgets[id].cb_ref = lua_cb_ref;
        lv_obj_add_flag(obj, LV_OBJ_FLAG_CLICKABLE);
        lv_obj_add_event_cb(obj, btn_event_cb, LV_EVENT_CLICKED, (void *)(intptr_t)id);
    }
    return id;
}

static lv_obj_t *widget_obj(int id) {
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS) return NULL;
    if (g_widgets[id].type == WTYPE_NONE) return NULL;
    return g_widgets[id].obj;
}

void luna_ui_scroll_to_y(int id, int y, bool anim) {
    lv_obj_t *o = widget_obj(id);
    if (!o) return;
    lv_obj_update_layout(o);
    lv_obj_scroll_to_y(o, y, anim ? LV_ANIM_ON : LV_ANIM_OFF);
}

void luna_ui_scroll_to_view(int id, bool anim) {
    lv_obj_t *o = widget_obj(id);
    if (!o) return;
    lv_obj_update_layout(o);
    lv_obj_scroll_to_view_recursive(o, anim ? LV_ANIM_ON : LV_ANIM_OFF);
}

int luna_ui_get_scroll_y(int id) {
    lv_obj_t *o = widget_obj(id);
    return o ? (int)lv_obj_get_scroll_y(o) : 0;
}

void luna_ui_wheel_scroll(int screen, int x, int y, int dy) {
    lv_display_t *d = (screen == 0) ? g_top_disp : g_bot_disp;
    if (!d) return;
    lv_point_t pt = { .x = x, .y = y };
    lv_obj_t *o = lv_indev_search_obj(lv_display_get_screen_active(d), &pt);
    while (o) {
        if (lv_obj_has_flag(o, LV_OBJ_FLAG_SCROLLABLE) &&
            (lv_obj_get_scroll_top(o) > 0 || lv_obj_get_scroll_bottom(o) > 0)) {
            lv_obj_scroll_by_bounded(o, 0, dy, LV_ANIM_ON);
            return;
        }
        o = lv_obj_get_parent(o);
    }
}

int luna_ui_create_label(int parent_id, int screen, const char *text, int x, int y,
                         uint32_t color, int font_size, int align) {
    int id = alloc_widget_slot();
    if (id < 0) return -1;
    lv_obj_t *parent = resolve_parent(parent_id, screen);
    lv_obj_t *lbl = lv_label_create(parent);
    lv_label_set_text(lbl, text ? text : "");
    lv_obj_set_style_text_color(lbl, lv_color_hex(color), 0);
    lv_obj_set_style_text_font(lbl, pick_font(font_size), 0);
    if (align == 1) {
        lv_obj_align(lbl, LV_ALIGN_TOP_MID, x, y);
    } else if (align == 2) {
        lv_obj_align(lbl, LV_ALIGN_TOP_RIGHT, x, y);
    } else {
        lv_obj_set_pos(lbl, x, y);
    }

    g_widgets[id].obj = lbl;
    g_widgets[id].type = WTYPE_LABEL;
    g_widgets[id].screen = screen;
    return id;
}

int luna_ui_create_button(int parent_id, int screen, const char *text, int x, int y, int w, int h,
                          uint32_t bg, uint32_t text_color, int radius, int lua_cb_ref) {
    int id = alloc_widget_slot();
    if (id < 0) return -1;
    lv_obj_t *parent = resolve_parent(parent_id, screen);
    lv_obj_t *btn = lv_button_create(parent);
    lv_obj_set_pos(btn, x, y);
    lv_obj_set_size(btn, w, h);
    lv_obj_set_style_bg_color(btn, lv_color_hex(bg), 0);
    lv_obj_set_style_bg_opa(btn, LV_OPA_COVER, 0);
    lv_obj_set_style_radius(btn, radius, 0);
    lv_obj_set_style_shadow_width(btn, 0, 0);
    lv_obj_set_style_pad_all(btn, 2, 0);

    lv_obj_t *lbl = lv_label_create(btn);
    lv_label_set_text(lbl, text ? text : "");
    lv_obj_set_style_text_color(lbl, lv_color_hex(text_color), 0);
    lv_obj_set_style_text_font(lbl, (h >= 34) ? &lv_font_montserrat_14 : &lv_font_montserrat_12, 0);
    lv_obj_center(lbl);

    g_widgets[id].obj = btn;
    g_widgets[id].sub_label = lbl;
    g_widgets[id].type = WTYPE_BUTTON;
    g_widgets[id].screen = screen;
    g_widgets[id].cb_ref = lua_cb_ref;

    if (lua_cb_ref != LUA_NOREF) {
        lv_obj_add_event_cb(btn, btn_event_cb, LV_EVENT_CLICKED, (void *)(intptr_t)id);
    }
    return id;
}

int luna_ui_create_bar(int parent_id, int screen, int x, int y, int w, int h,
                       int min_v, int max_v, int val, uint32_t color, uint32_t bg) {
    int id = alloc_widget_slot();
    if (id < 0) return -1;
    lv_obj_t *parent = resolve_parent(parent_id, screen);
    lv_obj_t *bar = lv_bar_create(parent);
    lv_obj_set_pos(bar, x, y);
    lv_obj_set_size(bar, w, h);
    lv_bar_set_range(bar, min_v, max_v);
    lv_bar_set_value(bar, val, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(bar, lv_color_hex(bg), LV_PART_MAIN);
    lv_obj_set_style_bg_opa(bar, LV_OPA_COVER, LV_PART_MAIN);
    lv_obj_set_style_bg_color(bar, lv_color_hex(color), LV_PART_INDICATOR);
    lv_obj_set_style_bg_opa(bar, LV_OPA_COVER, LV_PART_INDICATOR);
    lv_obj_set_style_radius(bar, h / 2, LV_PART_MAIN);
    lv_obj_set_style_radius(bar, h / 2, LV_PART_INDICATOR);

    g_widgets[id].obj = bar;
    g_widgets[id].type = WTYPE_BAR;
    g_widgets[id].screen = screen;
    return id;
}

int luna_ui_create_slider(int parent_id, int screen, int x, int y, int w, int h,
                          int min_v, int max_v, int val, int lua_cb_ref) {
    int id = alloc_widget_slot();
    if (id < 0) return -1;
    lv_obj_t *parent = resolve_parent(parent_id, screen);
    lv_obj_t *sld = lv_slider_create(parent);
    lv_obj_set_pos(sld, x, y);
    lv_obj_set_size(sld, w, h);
    lv_slider_set_range(sld, min_v, max_v);
    lv_slider_set_value(sld, val, LV_ANIM_OFF);
    lv_obj_set_style_bg_color(sld, lv_color_hex(0x1E294B), LV_PART_MAIN);
    lv_obj_set_style_bg_color(sld, lv_color_hex(0x3DF5FF), LV_PART_INDICATOR);
    lv_obj_set_style_bg_color(sld, lv_color_hex(0xEC4899), LV_PART_KNOB);

    g_widgets[id].obj = sld;
    g_widgets[id].type = WTYPE_SLIDER;
    g_widgets[id].screen = screen;
    g_widgets[id].cb_ref = lua_cb_ref;

    if (lua_cb_ref != LUA_NOREF) {
        lv_obj_add_event_cb(sld, slider_event_cb, LV_EVENT_VALUE_CHANGED, (void *)(intptr_t)id);
    }
    return id;
}

void luna_ui_set_text(int id, const char *text) {
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS || !g_widgets[id].obj) return;
    if (g_widgets[id].type == WTYPE_LABEL) {
        lv_label_set_text(g_widgets[id].obj, text ? text : "");
    } else if (g_widgets[id].type == WTYPE_BUTTON && g_widgets[id].sub_label) {
        lv_label_set_text(g_widgets[id].sub_label, text ? text : "");
    }
}

void luna_ui_set_value(int id, int val) {
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS || !g_widgets[id].obj) return;
    if (g_widgets[id].type == WTYPE_BAR) {
        lv_bar_set_value(g_widgets[id].obj, val, LV_ANIM_OFF);
    } else if (g_widgets[id].type == WTYPE_SLIDER) {
        lv_slider_set_value(g_widgets[id].obj, val, LV_ANIM_OFF);
    }
}

void luna_ui_set_bg_color(int id, uint32_t rgb24) {
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS || !g_widgets[id].obj) return;
    lv_obj_set_style_bg_color(g_widgets[id].obj, lv_color_hex(rgb24), 0);
}

void luna_ui_set_visible(int id, bool visible) {
    if (id < 0 || id >= LUNA_UI_MAX_WIDGETS || !g_widgets[id].obj) return;
    if (visible) lv_obj_remove_flag(g_widgets[id].obj, LV_OBJ_FLAG_HIDDEN);
    else         lv_obj_add_flag(g_widgets[id].obj, LV_OBJ_FLAG_HIDDEN);
}

void luna_ui_toast(const char *title, const char *subtitle, uint32_t accent_rgb24) {
    if (!g_toast_panel) return;
    lv_obj_set_style_border_color(g_toast_panel, lv_color_hex(accent_rgb24), 0);
    lv_obj_set_style_text_color(g_toast_title, lv_color_hex(accent_rgb24), 0);
    lv_label_set_text(g_toast_title, title ? title : "NOTIFICATION");
    lv_label_set_text(g_toast_sub, subtitle ? subtitle : "");
    lv_obj_remove_flag(g_toast_panel, LV_OBJ_FLAG_HIDDEN);
    g_toast_timer_ms = 3200;
}

void luna_ui_show_error(const char *title, const char *msg) {
    luna_ui_clear(1);
    luna_ui_set_bg(0x1A0B14, 1);
    int p = luna_ui_create_panel(-1, 1, 14, 24, 292, 192, 0x26101C, 0xFF4D6D, 2, 10);
    luna_ui_create_label(p, 1, title ? title : "LUA SANDBOX ERROR", 12, 10, 0xFF4D6D, 16, 0);
    lv_obj_t *lbl = lv_label_create(g_widgets[p].obj);
    lv_label_set_long_mode(lbl, LV_LABEL_LONG_WRAP);
    lv_obj_set_width(lbl, 268);
    lv_obj_set_pos(lbl, 12, 38);
    lv_obj_set_style_text_font(lbl, &lv_font_montserrat_12, 0);
    lv_obj_set_style_text_color(lbl, lv_color_hex(0xF8FAFC), 0);
    lv_label_set_text(lbl, msg ? msg : "Unknown Lua runtime error");
    luna_ui_create_label(p, 1, "Press HOME or A to return to Launcher", 12, 162, 0x94A3B8, 12, 0);
}

void luna_ui_tick(uint32_t dt_ms) {
    if (g_toast_timer_ms > 0) {
        g_toast_timer_ms -= (int)dt_ms;
        if (g_toast_timer_ms <= 0 && g_toast_panel) {
            lv_obj_add_flag(g_toast_panel, LV_OBJ_FLAG_HIDDEN);
            g_toast_timer_ms = 0;
        }
    }
    lv_tick_inc(dt_ms);
    lv_timer_handler();
}
