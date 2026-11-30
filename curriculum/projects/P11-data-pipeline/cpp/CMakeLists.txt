cmake_minimum_required(VERSION 3.25)
project(p11_data_pipeline LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 23)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(MSVC)
  add_compile_options(/W4 /permissive- /utf-8)
else()
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

add_library(p11_datapipe
  src/pipeline.cpp
)
target_include_directories(p11_datapipe PUBLIC include)

add_executable(p11_pipeline src/main.cpp)
target_link_libraries(p11_pipeline PRIVATE p11_datapipe)

add_executable(p11_tests tests/test_pipeline.cpp)
target_link_libraries(p11_tests PRIVATE p11_datapipe)

add_executable(p11_bench tools/bench.cpp)
target_link_libraries(p11_bench PRIVATE p11_datapipe)

set_target_properties(p11_pipeline p11_tests p11_bench PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
)

enable_testing()
get_filename_component(P11_PROJECT_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/.." ABSOLUTE)
add_test(
  NAME p11_pipeline_and_replay
  COMMAND p11_tests "${P11_PROJECT_ROOT}/cases" "${P11_PROJECT_ROOT}/expected"
  WORKING_DIRECTORY "${P11_PROJECT_ROOT}"
)
