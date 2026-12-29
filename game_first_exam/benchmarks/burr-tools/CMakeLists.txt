cmake_minimum_required(VERSION 3.18)
project(burr_tools_bridge LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
find_package(Threads REQUIRED)
find_package(ZLIB REQUIRED)
set(MANIFOLD_PAR OFF CACHE BOOL "" FORCE)
set(MANIFOLD_TEST OFF CACHE BOOL "" FORCE)
set(MANIFOLD_CROSS_SECTION OFF CACHE BOOL "" FORCE)
set(BUILD_SHARED_LIBS OFF CACHE BOOL "" FORCE)
add_subdirectory("${MANIFOLD_SOURCE}" manifold EXCLUDE_FROM_ALL)

set(src "${BURR_SOURCE}/src")
# Use the same core source list as the pinned upstream build, without building its GUI or solvers.
file(STRINGS "${BURR_SOURCE}/meson.build" entries REGEX "^  'src/(tools|halfedge|lib)/[^']+\\.cpp',?$")
set(core)
foreach(entry IN LISTS entries)
    string(REGEX REPLACE "^  '([^']+)'.*$" "\\1" file "${entry}")
    if(file MATCHES "^src/(halfedge|lib)/" OR file MATCHES "/(fileexists|gzstream|xml)\\.cpp$")
        list(APPEND core "${BURR_SOURCE}/${file}")
    endif()
endforeach()
list(REMOVE_DUPLICATES core)
add_executable(burr-bridge bridge.cpp ${core}
    "${src}/uicore/camera.cpp" "${src}/uicore/vecmath.cpp"
    "${src}/uicore/scenemesh.cpp" "${src}/uicore/vectorexport.cpp"
    "${src}/uicore/palette.cpp" "${src}/uicore/shapecolours.cpp" "${src}/uicore/okhsl.cpp")
target_include_directories(burr-bridge PRIVATE "${src}")
# Some upstream headers rely on newer libstdc++ including size_t transitively.
target_compile_options(burr-bridge PRIVATE -include stddef.h)
target_link_libraries(burr-bridge PRIVATE manifold ZLIB::ZLIB Threads::Threads)
