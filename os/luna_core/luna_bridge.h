#ifndef LUNA_BRIDGE_H
#define LUNA_BRIDGE_H

#include "lua.h"
#include "luna_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    luna_hal_t         *hal;
    luna_input_state_t *input;
    float               fps;
    int                 brightness;
    char                boot_tab[32];
    char                pending_launch[128];
    bool                pending_exit_to_launcher;
} luna_ctx_t;

void luna_bridge_init_achievements(const char *save_dir);
void luna_bridge_register(lua_State *L, luna_ctx_t *ctx);

#ifdef __cplusplus
}
#endif

#endif /* LUNA_BRIDGE_H */
