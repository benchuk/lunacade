#ifndef LUNA_RUNTIME_H
#define LUNA_RUNTIME_H

#include <stdint.h>
#include <stdbool.h>
#include "luna_hal.h"

#ifdef __cplusplus
extern "C" {
#endif

bool luna_runtime_init(luna_hal_t *hal, luna_input_state_t *input, const char *boot_tab);
void luna_runtime_shutdown(void);

bool luna_runtime_launch_launcher(void);
bool luna_runtime_launch_game(const char *game_id);

void luna_runtime_step(float dt_sec, uint32_t dt_ms);

int  luna_runtime_get_mem_kb(void);
float luna_runtime_get_fps(void);
bool luna_runtime_in_game(void);

#ifdef __cplusplus
}
#endif

#endif /* LUNA_RUNTIME_H */
