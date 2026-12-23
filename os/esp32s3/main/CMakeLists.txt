set(OS_ROOT "${CMAKE_CURRENT_LIST_DIR}/../..")
set(LUA_DIR "${OS_ROOT}/third_party/lua-5.4.7/src")
set(LVGL_DIR "${OS_ROOT}/third_party/lvgl")
set(CORE_DIR "${OS_ROOT}/luna_core")

file(GLOB LUA_SRCS "${LUA_DIR}/*.c")
list(FILTER LUA_SRCS EXCLUDE REGEX ".*(lua|luac|onelua)\\.c$")
file(GLOB_RECURSE LVGL_SRCS "${LVGL_DIR}/src/*.c")

idf_component_register(
    SRCS
        "app_main.c"
        "hal_esp32s3.c"
        "${CORE_DIR}/luna_gfx.c"
        "${CORE_DIR}/luna_ui.c"
        "${CORE_DIR}/luna_audio.c"
        "${CORE_DIR}/luna_bridge.c"
        "${CORE_DIR}/luna_runtime.c"
        ${LUA_SRCS}
        ${LVGL_SRCS}
    INCLUDE_DIRS
        "."
        "${CORE_DIR}"
        "${LUA_DIR}"
        "${LVGL_DIR}"
    REQUIRES
        driver
        esp_lcd
        esp_adc
        esp_timer
        esp_psram
        spi_flash
        freertos
        spiffs
        nvs_flash
)

target_compile_definitions(${COMPONENT_LIB} PRIVATE
    LUA_32BITS=1
    LV_CONF_INCLUDE_SIMPLE=1
)

# Silence benign warnings in vendored Lua 5.4 / LVGL v9 sources
target_compile_options(${COMPONENT_LIB} PRIVATE
    -Wno-unused-function
    -Wno-unused-variable
    -Wno-format-truncation
)

# Stage os/lua/system/ + the top-level games/ (repo root, beside os/) into one SPIFFS tree:
#   <stage>/system/launcher.lua  -> /lua/system/launcher.lua
#   <stage>/games/<id>/main.lua  -> /lua/games/<id>/main.lua
set(LUNACADE_REPO_ROOT "${OS_ROOT}/..")
set(LUNACADE_SPIFFS_STAGE "${CMAKE_CURRENT_BINARY_DIR}/spiffs_lua_stage")
add_custom_target(lunacade_stage_spiffs ALL
    COMMAND ${CMAKE_COMMAND} -E rm -rf "${LUNACADE_SPIFFS_STAGE}"
    COMMAND ${CMAKE_COMMAND} -E make_directory "${LUNACADE_SPIFFS_STAGE}"
    COMMAND ${CMAKE_COMMAND} -E copy_directory "${OS_ROOT}/lua/system" "${LUNACADE_SPIFFS_STAGE}/system"
    COMMAND ${CMAKE_COMMAND} -E copy_directory "${LUNACADE_REPO_ROOT}/games" "${LUNACADE_SPIFFS_STAGE}/games"
    COMMENT "Staging os/lua/system + top-level games/ for the SPIFFS /lua partition"
    VERBATIM
)

# Pack the staged tree into SPIFFS 'storage' partition
spiffs_create_partition_image(storage "${LUNACADE_SPIFFS_STAGE}" FLASH_IN_PROJECT DEPENDS lunacade_stage_spiffs)
