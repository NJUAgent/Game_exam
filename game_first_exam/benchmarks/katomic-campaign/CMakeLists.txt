# SPDX-License-Identifier: GPL-2.0-or-later
cmake_minimum_required(VERSION 3.16)
project(katomic_bridge LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_AUTOMOC ON)

find_package(Qt5 5.15 REQUIRED COMPONENTS Widgets)
find_package(KF5Config REQUIRED)
find_package(KF5I18n REQUIRED)
find_package(KF5ConfigWidgets REQUIRED)
find_package(KF5KDEGames REQUIRED)

set(KATOMIC_SOURCE "${CMAKE_CURRENT_SOURCE_DIR}" CACHE PATH "Extracted KAtomic source")
file(WRITE "${CMAKE_CURRENT_BINARY_DIR}/katomic_debug.h" [=[
#include <QLoggingCategory>
inline const QLoggingCategory &KATOMIC_LOG()
{
    static const QLoggingCategory category("org.kde.kdegames.katomic");
    return category;
}
]=])
add_executable(katomic-bridge bridge.cpp
    "${KATOMIC_SOURCE}/src/fielditem.cpp" "${KATOMIC_SOURCE}/src/levelset.cpp"
    "${KATOMIC_SOURCE}/src/molecule.cpp" "${KATOMIC_SOURCE}/src/playfield.cpp")
target_include_directories(katomic-bridge PRIVATE "${KATOMIC_SOURCE}/src" "${CMAKE_CURRENT_BINARY_DIR}")
target_link_libraries(katomic-bridge PRIVATE Qt5::Widgets KF5KDEGames KF5::ConfigCore KF5::I18n)
