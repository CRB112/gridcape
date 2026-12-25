cmake_minimum_required(VERSION 3.18)
project(gridcape LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Python COMPONENTS Interpreter Development.Module REQUIRED)
find_package(pybind11 CONFIG REQUIRED)

pybind11_add_module(_core src/python.cpp src/columns.cpp src/cape.cpp)
if(NOT MSVC)
  target_compile_options(_core PRIVATE -Wall -Wextra -Wno-unused-parameter)
endif()
install(TARGETS _core DESTINATION gridcape)
