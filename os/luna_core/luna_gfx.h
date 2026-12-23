#ifndef LUNA_GFX_H
#define LUNA_GFX_H

#include <stdint.h>
#include <stdbool.h>
#include "luna_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

#define LUNA_MAX_SPRITES 96

typedef enum {
    LUNA_SCREEN_TOP = 0,
    LUNA_SCREEN_BOTTOM = 1
} luna_screen_t;

void luna_gfx_init(luna_hal_t *hal);
void luna_gfx_reset_sprites(void);

void luna_gfx_set_screen(luna_screen_t scr);
luna_screen_t luna_gfx_get_screen(void);
void luna_gfx_set_resolution(int w, int h);
int  luna_gfx_width(void);
int  luna_gfx_height(void);

void luna_gfx_camera(int x, int y);
void luna_gfx_shake(int intensity);
void luna_gfx_tick_shake(void);

void luna_gfx_clear(uint32_t rgb24);
void luna_gfx_pixel(int x, int y, uint32_t rgb24);
void luna_gfx_line(int x0, int y0, int x1, int y1, uint32_t rgb24);
void luna_gfx_rect(int x, int y, int w, int h, uint32_t rgb24);
void luna_gfx_fill_rect(int x, int y, int w, int h, uint32_t rgb24);
void luna_gfx_rrect(int x, int y, int w, int h, int r, uint32_t rgb24);
void luna_gfx_vgrad(int x, int y, int w, int h, uint32_t top_col, uint32_t bot_col);
void luna_gfx_blend_rect(int x, int y, int w, int h, uint32_t rgb24, int alpha);
void luna_gfx_circle(int cx, int cy, int r, uint32_t rgb24);
void luna_gfx_fill_circle(int cx, int cy, int r, uint32_t rgb24);
void luna_gfx_circle_grad(int cx, int cy, int r, uint32_t inner_col, uint32_t outer_col, int alpha);
void luna_gfx_tri(int x0, int y0, int x1, int y1, int x2, int y2, uint32_t rgb24);
void luna_gfx_fill_tri(int x0, int y0, int x1, int y1, int x2, int y2, uint32_t rgb24);
void luna_gfx_text(const char *str, int x, int y, uint32_t rgb24, int scale);

/* Sprite API: pixels is a string of w*h characters ('0'-'9', 'A'-'F', '.'=transparent) */
int  luna_gfx_sprite_new(int w, int h, const uint32_t *palette16, const char *pixels);
void luna_gfx_sprite_draw(int id, int x, int y, int scale, bool flip_x, bool flip_y);
void luna_gfx_scale_sprite(int id, int x, int y, float scale_x, float scale_y,
                           bool flip_x, bool flip_y, uint32_t tint, int tint_alpha);

/* C-accelerated textured 2.5D raycaster (up to full 480x320 native resolution) */
void luna_gfx_raycast_world(const uint8_t *map, int map_w, int map_h,
                            float px, float py, float pang, float fov,
                            int view_y0, int view_h, float muzzle_light);
void luna_gfx_raycast_sprite(int spr_id, float wx, float wy,
                             float px, float py, float pang, float fov,
                             int view_y0, int view_h,
                             float scale, float y_off, int hit_flash);

/* Present top screen: 1:1 direct flush in 480x320 mode, or 2x upscale in 240x160 mode */
void luna_gfx_present_top(void);
bool luna_gfx_top_dirty(void);
void luna_gfx_clear_top_dirty(void);

#ifdef __cplusplus
}
#endif

#endif /* LUNA_GFX_H */
