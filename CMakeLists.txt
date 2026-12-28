cmake_minimum_required(VERSION 3.15...3.27)

project(nest_wrapper LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
if(NOT CMAKE_BUILD_TYPE)
    set(CMAKE_BUILD_TYPE Release)
endif()

# Static-link the MSVC runtime so the wheels carry no VC++ redistributable dependency.
if(POLICY CMP0091)
    cmake_policy(SET CMP0091 NEW)
endif()
if(MSVC)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
    add_compile_options(/Zm1000)
endif()

# GCC on Linux shares inline variables between all libraries of a process. Every module has an engine in itself, and another
# version of it may be loaded beside: without this they write into each other's state.
if(CMAKE_CXX_COMPILER_ID STREQUAL "GNU" AND NOT WIN32)
    add_compile_options($<$<COMPILE_LANGUAGE:CXX>:-fno-gnu-unique>)
endif()

# ---------------------------------------------------------------------------
# OpenNest C++ engine sources — the SAME source tree as the OpenNest repo, vendored as a git submodule
# (external/nest -> github.com/petrasvestartas/OpenNest). The engines live under src/cpp there, so compas_nest
# always builds the exact engine OpenNest ships; updating = bumping the submodule. No CGAL/Boost/Eigen
# download — the engines are self-contained.
# ---------------------------------------------------------------------------
set(NEST_DIR "${CMAKE_CURRENT_SOURCE_DIR}/external/nest")
set(PHYSICS_DIR "${NEST_DIR}/src/cpp/collision")
set(NFP_DIR "${NEST_DIR}/src/cpp/nfp")
set(THIRD_PARTY_DIR "${NEST_DIR}/src/cpp/third_party")
set(CONSTRUCTIVE_DIR "${NEST_DIR}/src/cpp/constructive")
set(CORE_DIR "${NEST_DIR}/src/cpp/core")

if(NOT EXISTS "${PHYSICS_DIR}/nest_physics_capi.cpp")
    message(FATAL_ERROR
        "OpenNest C++ sources not found at ${NEST_DIR}. "
        "Initialise the submodule: git submodule update --init --recursive")
endif()

# ---------------------------------------------------------------------------
# Python + nanobind
# ---------------------------------------------------------------------------
if(NOT SKBUILD)
    message(WARNING "This CMake file is meant to be driven by scikit-build-core "
                    "(pip install). Running it directly is unlikely to work.")
endif()

find_package(Python 3.12
    REQUIRED COMPONENTS Interpreter Development.Module
    OPTIONAL_COMPONENTS Development.SABIModule)

find_package(nanobind CONFIG REQUIRED)

# ---------------------------------------------------------------------------
# Shared by all modules: Clipper2 and the OpenNest geometry helpers
# ---------------------------------------------------------------------------
add_library(nest_geometry STATIC
    "${THIRD_PARTY_DIR}/clipper2/clipper.engine.cpp"
    "${THIRD_PARTY_DIR}/clipper2/clipper.offset.cpp"
    "${THIRD_PARTY_DIR}/clipper2/clipper.rectclip.cpp"
    "${CORE_DIR}/clearance.cpp"
    "${CORE_DIR}/ring_math.cpp"
    "${CORE_DIR}/sheet_layout.cpp"
    "${CORE_DIR}/tidy_layout.cpp")
set_target_properties(nest_geometry PROPERTIES POSITION_INDEPENDENT_CODE ON CXX_VISIBILITY_PRESET hidden)
target_include_directories(nest_geometry PUBLIC "${NFP_DIR}" "${THIRD_PARTY_DIR}" "${CORE_DIR}" "${PHYSICS_DIR}" "${CONSTRUCTIVE_DIR}/include")
if(MSVC)
    target_compile_definitions(nest_geometry PUBLIC _USE_MATH_DEFINES)
    target_compile_options(nest_geometry PUBLIC /wd4244 /wd4267 /wd4305)
else()
    target_compile_options(nest_geometry PRIVATE -O3)
endif()

# The solve of the OpenNest core with the NFP and the part-by-part engine, linked into each of the three solver modules: an engine holds one solve
# only, so solves of different solvers can run side by side.
add_library(nfp_engine STATIC
    "${NFP_DIR}/capi/nfp_nest_capi.cpp"
    "${NFP_DIR}/GeometryUtil.cpp"
    "${NFP_DIR}/NfpWorker.cpp"
    "${NFP_DIR}/GeneticAlgorithm.cpp"
    "${NFP_DIR}/NestingEngine.cpp"
    "${NFP_DIR}/NestingContext.cpp"
    "${CORE_DIR}/engines.cpp"
    "${CORE_DIR}/kerf.cpp"
    "${CORE_DIR}/nest_grain.cpp"
    "${CORE_DIR}/nest_job.cpp"
    "${CORE_DIR}/nest_kerf.cpp"
    "${CORE_DIR}/nest_report.cpp"
    "${CORE_DIR}/nest_solve.cpp"
    "${CORE_DIR}/pack_together.cpp"
    "${CORE_DIR}/sheet_groups.cpp"
    "${CORE_DIR}/fewer_sheets.cpp"
    "${CORE_DIR}/full_sheets.cpp"
    "${CORE_DIR}/constructive_fill.cpp"
    "${CONSTRUCTIVE_DIR}/capi.cpp"
    "${CONSTRUCTIVE_DIR}/engine.cpp"
    "${CONSTRUCTIVE_DIR}/geometry.cpp")
target_compile_definitions(nfp_engine PRIVATE ON_LINKED_ENGINES)
# for the modules too: Windows would look for the functions of the part-by-part engine in a DLL
target_compile_definitions(nfp_engine PUBLIC NC_BUILD)
set_target_properties(nfp_engine PROPERTIES POSITION_INDEPENDENT_CODE ON CXX_VISIBILITY_PRESET hidden)
target_link_libraries(nfp_engine PUBLIC nest_geometry)
if(MSVC)
    target_compile_options(nfp_engine PRIVATE /permissive- /bigobj)
else()
    target_compile_options(nfp_engine PRIVATE -O3)
    # as in the OpenNest build, so that a layout is the same on every processor
    file(GLOB CORE_SOURCES CONFIGURE_DEPENDS "${CORE_DIR}/*.cpp")
    set_source_files_properties(${CORE_SOURCES} PROPERTIES COMPILE_OPTIONS "-ffp-contract=off")
endif()

# nest_module(<name> <engine source>...): binding src/<name>.cpp plus the engine it wraps
find_package(Threads REQUIRED)
function(nest_module name)
    # a domain of its own: the class Job of the three solvers is the same C++ type
    nanobind_add_module(${name} STABLE_ABI NB_STATIC NB_DOMAIN compas_nest${name} src/${name}.cpp ${ARGN})
    target_link_libraries(${name} PRIVATE nest_geometry Threads::Threads)
    if(NOT MSVC)
        target_compile_options(${name} PRIVATE -O3)
        # Warnings for our own code only, the engines have their own build
        set_source_files_properties(src/${name}.cpp PROPERTIES COMPILE_OPTIONS "-Wall;-Wextra")
    endif()
    install(TARGETS ${name} LIBRARY DESTINATION compas_nest)
endfunction()

# Collision engine: header-only solver, pulled in by its C API
nest_module(_nest_physics "${PHYSICS_DIR}/nest_physics_capi.cpp")
target_link_libraries(_nest_physics PRIVATE nfp_engine)

# NFP engine, and the cutting lines, labels and check before cutting of its library
nest_module(_nfp_nest
    "${CORE_DIR}/check_cuts.cpp"
    "${CORE_DIR}/cut_lines.cpp"
    "${CORE_DIR}/part_labels.cpp"
    "${CORE_DIR}/tool_path.cpp"
    "${CORE_DIR}/tool_path_capi.cpp"
    "${CORE_DIR}/tool_room.cpp")
target_link_libraries(_nfp_nest PRIVATE nfp_engine)

# Part-by-part engine
nest_module(_constructive)
target_link_libraries(_constructive PRIVATE nfp_engine)

# Curved surfaces laid flat
nest_module(_unroll
    "${CORE_DIR}/nurbs_surface.cpp"
    "${CORE_DIR}/surface_develop.cpp"
    "${CORE_DIR}/unroll.cpp")

# Outlines with holes out of files
nest_module(_files
    "${CORE_DIR}/drawing.cpp"
    "${CORE_DIR}/mesh_faces.cpp"
    "${CORE_DIR}/mesh_file.cpp"
    "${CORE_DIR}/oriented_box.cpp"
    "${CORE_DIR}/plates.cpp"
    "${CORE_DIR}/polygon_file.cpp"
    "${CORE_DIR}/quick_hull3.cpp")
