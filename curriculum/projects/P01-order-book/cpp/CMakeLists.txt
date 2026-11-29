cmake_minimum_required(VERSION 3.25)
project(p01_order_book LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(MSVC)
  add_compile_options(/W4 /permissive- /utf-8)
else()
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

add_library(p01_orderbook
  src/engine.cpp
  src/replay.cpp
)
target_include_directories(p01_orderbook PUBLIC include)

add_executable(p01_replay src/main.cpp)
target_link_libraries(p01_replay PRIVATE p01_orderbook)

add_executable(p01_tests tests/test_engine.cpp)
target_link_libraries(p01_tests PRIVATE p01_orderbook)

add_executable(p01_bench tools/bench.cpp)
target_link_libraries(p01_bench PRIVATE p01_orderbook)

set_target_properties(p01_replay p01_tests p01_bench PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
)

enable_testing()
get_filename_component(P01_PROJECT_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
add_test(
  NAME p01_engine_and_replay
  COMMAND p01_tests "${P01_PROJECT_ROOT}/cases" "${P01_PROJECT_ROOT}/expected"
  WORKING_DIRECTORY "${P01_PROJECT_ROOT}"
)
