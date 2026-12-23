cmake_minimum_required(VERSION 3.16)
project(lunacade_sim C)

set(CMAKE_C_STANDARD 99)
set(CMAKE_C_STANDARD_REQUIRED ON)

set(OS_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/..")
set(LUA_DIR "${OS_ROOT}/third_party/lua-5.4.7/src")
set(LVGL_DIR "${OS_ROOT}/third_party/lvgl")
set(CORE_DIR "${OS_ROOT}/luna_core")

# ---------- Lua 5.4 Static Library ----------
file(GLOB LUA_SOURCES "${LUA_DIR}/*.c")
list(FILTER LUA_SOURCES EXCLUDE REGEX ".*(lua|luac|onelua)\\.c$")

add_library(lua54 STATIC ${LUA_SOURCES})
target_include_directories(lua54 PUBLIC "${LUA_DIR}")
target_compile_definitions(lua54 PUBLIC LUA_32BITS=1)
if(UNIX AND NOT APPLE)
    target_compile_definitions(lua54 PUBLIC LUA_USE_POSIX)
elseif(APPLE)
    target_compile_definitions(lua54 PUBLIC LUA_USE_MACOSX)
endif()

# ---------- LVGL v9 Static Library ----------
file(GLOB_RECURSE LVGL_SOURCES "${LVGL_DIR}/src/*.c")
add_library(lvgl STATIC ${LVGL_SOURCES})
target_include_directories(lvgl PUBLIC "${LVGL_DIR}" "${CORE_DIR}")
target_compile_definitions(lvgl PUBLIC LV_CONF_INCLUDE_SIMPLE=1)

# ---------- LunaOS Portable Core ----------
add_library(luna_core STATIC
    "${CORE_DIR}/luna_gfx.c"
    "${CORE_DIR}/luna_ui.c"
    "${CORE_DIR}/luna_audio.c"
    "${CORE_DIR}/luna_bridge.c"
    "${CORE_DIR}/luna_runtime.c"
)
target_include_directories(luna_core PUBLIC "${CORE_DIR}")
target_link_libraries(luna_core PUBLIC lua54 lvgl m)
target_compile_options(luna_core PRIVATE -Wall -Wextra -Wno-unused-parameter)

# ---------- SDL2 & Zlib ----------
find_package(ZLIB REQUIRED)
find_package(SDL2 QUIET)
if(NOT SDL2_FOUND)
    find_package(PkgConfig REQUIRED)
    pkg_check_modules(SDL2 REQUIRED sdl2)
endif()

# ---------- LUNACADE Clamshell Simulator ----------
add_executable(lunacade-sim sim_main.c)
target_link_libraries(lunacade-sim PRIVATE luna_core ZLIB::ZLIB m)
if(TARGET SDL2::SDL2)
    target_link_libraries(lunacade-sim PRIVATE SDL2::SDL2)
else()
    target_include_directories(lunacade-sim PRIVATE ${SDL2_INCLUDE_DIRS})
    target_link_libraries(lunacade-sim PRIVATE ${SDL2_LIBRARIES})
endif()
target_compile_options(lunacade-sim PRIVATE -Wall -Wextra -Wno-unused-parameter)
