cmake_minimum_required(VERSION 3.20)
project(stone_monkey LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
  set(CMAKE_BUILD_TYPE RelWithDebInfo CACHE STRING "" FORCE)
endif()

# Debug tools may change game state directly, so release builds leave them out:
#   cmake -B build-release -DCMAKE_BUILD_TYPE=Release -DSM_DEBUG_TOOLS=OFF
option(SM_DEBUG_TOOLS "Build the F1 debug panel and the scripted screenshot mode" ON)

# Pinned versions. Change them only on purpose.
#   vendored in third_party/: nlohmann/json 3.12.0, doctest 2.5.3, Tileson 1.4.0
include(FetchContent)
set(FETCHCONTENT_QUIET OFF)
set(BUILD_EXAMPLES OFF CACHE BOOL "" FORCE)
set(BUILD_GAMES OFF CACHE BOOL "" FORCE)
FetchContent_Declare(raylib GIT_REPOSITORY https://github.com/raysan5/raylib.git GIT_TAG 6.0 GIT_SHALLOW TRUE)
FetchContent_MakeAvailable(raylib)
set_property(DIRECTORY ${raylib_SOURCE_DIR} PROPERTY EXCLUDE_FROM_ALL ON)   # do not install its headers with the game

set(WARN $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-Wall -Wextra>)

# ---- logic: no window, no raylib
file(GLOB LOGIC_SOURCES CONFIGURE_DEPENDS src/logic/*.cpp)
add_library(sm_logic STATIC ${LOGIC_SOURCES})
target_include_directories(sm_logic PUBLIC src/logic)
target_include_directories(sm_logic SYSTEM PUBLIC third_party)
target_compile_options(sm_logic PRIVATE ${WARN})

# ---- the game
file(GLOB PRESENTATION_SOURCES CONFIGURE_DEPENDS src/presentation/*.cpp)
add_executable(stone_monkey src/main.cpp ${PRESENTATION_SOURCES})
target_include_directories(stone_monkey PRIVATE src src/presentation)
target_link_libraries(stone_monkey PRIVATE sm_logic raylib)
target_compile_options(stone_monkey PRIVATE ${WARN} $<$<CXX_COMPILER_ID:GNU,Clang,AppleClang>:-Wno-missing-field-initializers>)
target_compile_definitions(stone_monkey PRIVATE SM_SOURCE_DIR="${CMAKE_SOURCE_DIR}")

if(SM_DEBUG_TOOLS)
  FetchContent_Declare(imgui GIT_REPOSITORY https://github.com/ocornut/imgui.git GIT_TAG v1.92.9b GIT_SHALLOW TRUE)
  FetchContent_Declare(rlimgui GIT_REPOSITORY https://github.com/raylib-extras/rlImGui.git GIT_TAG 5c17e70e98ae9f50ca94bdcad0e3b3536b46a203)
  FetchContent_MakeAvailable(imgui rlimgui)   # neither has a CMakeLists.txt, so this only downloads them
  add_library(sm_imgui STATIC
    ${imgui_SOURCE_DIR}/imgui.cpp ${imgui_SOURCE_DIR}/imgui_draw.cpp ${imgui_SOURCE_DIR}/imgui_tables.cpp
    ${imgui_SOURCE_DIR}/imgui_widgets.cpp ${rlimgui_SOURCE_DIR}/rlImGui.cpp)
  target_include_directories(sm_imgui SYSTEM PUBLIC ${imgui_SOURCE_DIR} ${rlimgui_SOURCE_DIR})
  target_compile_definitions(sm_imgui PUBLIC NO_FONT_AWESOME)
  target_link_libraries(sm_imgui PUBLIC raylib)
  file(GLOB DEBUG_SOURCES CONFIGURE_DEPENDS src/debug/*.cpp)
  target_sources(stone_monkey PRIVATE ${DEBUG_SOURCES})
  target_compile_definitions(stone_monkey PRIVATE SM_DEBUG_TOOLS)
  target_link_libraries(stone_monkey PRIVATE sm_imgui)
endif()

# ---- the content checker runs with every build
add_executable(check_content tests/check_content.cpp)
target_link_libraries(check_content PRIVATE sm_logic)
if(NOT CMAKE_CROSSCOMPILING)   # a checker built for another system cannot run here: check with a native build instead
  add_custom_target(content ALL COMMAND check_content ${CMAKE_SOURCE_DIR} COMMENT "Checking content")
  add_dependencies(stone_monkey content)
endif()
if(WIN32)                       # no console window behind the game
  set_target_properties(stone_monkey PROPERTIES WIN32_EXECUTABLE ON)
  if(NOT MSVC)
    target_link_options(stone_monkey PRIVATE -Wl,--subsystem,windows)   # some toolchains (zig) ignore the property
  endif()
endif()

# ---- tests
enable_testing()
file(GLOB TEST_SOURCES CONFIGURE_DEPENDS tests/test_*.cpp)
add_executable(sm_tests ${TEST_SOURCES})
target_link_libraries(sm_tests PRIVATE sm_logic)
target_compile_options(sm_tests PRIVATE ${WARN})
target_compile_definitions(sm_tests PRIVATE SM_SOURCE_DIR="${CMAKE_SOURCE_DIR}")
add_test(NAME content COMMAND check_content ${CMAKE_SOURCE_DIR})
add_test(NAME rules COMMAND sm_tests)
find_package(Python3 COMPONENTS Interpreter)
if(Python3_FOUND)
  add_test(NAME economy_totals COMMAND Python3::Interpreter ${CMAKE_SOURCE_DIR}/tools/economy.py --check-totals $<TARGET_FILE:check_content>)
  add_test(NAME economy_setups COMMAND Python3::Interpreter ${CMAKE_SOURCE_DIR}/tools/economy.py --check-setups)
  add_test(NAME economy_traits COMMAND Python3::Interpreter ${CMAKE_SOURCE_DIR}/tools/economy.py --check-traits)
  add_test(NAME economy_audit COMMAND Python3::Interpreter ${CMAKE_SOURCE_DIR}/tools/economy.py --audit)
endif()

# ---- a folder that can be copied to another computer
install(TARGETS stone_monkey RUNTIME DESTINATION .)
install(DIRECTORY data assets DESTINATION .)
install(DIRECTORY maps DESTINATION . FILES_MATCHING PATTERN "*.tmj")
