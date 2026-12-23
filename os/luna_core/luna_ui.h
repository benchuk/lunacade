#ifndef LUNA_UI_H
#define LUNA_UI_H

#include <stdint.h>
#include <stdbool.h>
#include "luna_hal.h"
#include "lua.h"

#ifdef __cplusplus
extern "C" {
#endif

#define LUNA_UI_MAX_WIDGETS 128

void luna_ui_init(luna_hal_t *hal, luna_input_state_t *input);
void luna_ui_bind_lua(lua_State *L);
void luna_ui_unbind_lua(void);

void luna_ui_clear(int screen); /* 0=top, 1=bottom, -1=both */
void luna_ui_set_bg(uint32_t rgb24, int screen);

int  luna_ui_create_panel(int parent_id, int screen, int x, int y, int w, int h,
                          uint32_t bg, uint32_t border, int border_w, int radius);
int  luna_ui_create_panel_ex(int parent_id, int screen, int x, int y, int w, int h,
                             uint32_t bg, uint32_t border, int border_w, int radius,
                             bool scrollable, int lua_cb_ref);
int  luna_ui_create_label(int parent_id, int screen, const char *text, int x, int y,
                          uint32_t color, int font_size, int align);
int  luna_ui_create_button(int parent_id, int screen, const char *text, int x, int y, int w, int h,
                           uint32_t bg, uint32_t text_color, int radius, int lua_cb_ref);
int  luna_ui_create_bar(int parent_id, int screen, int x, int y, int w, int h,
                        int min_v, int max_v, int val, uint32_t color, uint32_t bg);
int  luna_ui_create_slider(int parent_id, int screen, int x, int y, int w, int h,
                           int min_v, int max_v, int val, int lua_cb_ref);

void luna_ui_set_text(int id, const char *text);
void luna_ui_set_value(int id, int val);
void luna_ui_set_bg_color(int id, uint32_t rgb24);
void luna_ui_set_visible(int id, bool visible);

void luna_ui_toast(const char *title, const char *subtitle, uint32_t accent_rgb24);
void luna_ui_show_error(const char *title, const char *msg);

/* Vertical scrolling helpers (scrollable panels) */
void luna_ui_scroll_to_y(int id, int y, bool anim);
void luna_ui_scroll_to_view(int id, bool anim); /* scroll parents so widget id is visible */
int  luna_ui_get_scroll_y(int id);
void luna_ui_wheel_scroll(int screen, int x, int y, int dy); /* mouse wheel at point; dy>0 scrolls up */

void luna_ui_tick(uint32_t dt_ms);

#ifdef __cplusplus
}
#endif

#endif /* LUNA_UI_H */
