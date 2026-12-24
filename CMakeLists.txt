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

# ---------------------------------------------------------------------------
# OpenNest C++ engine sources — the SAME source tree as the OpenNest repo, vendored as a git submodule
# (external/nest -> github.com/petrasvestartas/OpenNest). The engines live under src/ there, so compas_nest
# always builds the exact engine OpenNest ships; updating = bumping the submodule. No CGAL/Boost/Eigen
# download — the engines are self-contained.
# ---------------------------------------------------------------------------
set(NEST_DIR "${CMAKE_CURRENT_SOURCE_DIR}/external/nest")
set(PHYSICS_DIR "${NEST_DIR}/src/nest_physics_cpp")
set(NFP_DIR "${NEST_DIR}/src/opennest_cpp")
set(CONSTRUCTIVE_DIR "${NEST_DIR}/src/nest_constructive_cpp")
set(CORE_DIR "${NEST_DIR}/src/opennest_core")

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
    "${NFP_DIR}/src/clipper2/clipper.engine.cpp"
    "${NFP_DIR}/src/clipper2/clipper.offset.cpp"
    "${NFP_DIR}/src/clipper2/clipper.rectclip.cpp"
    "${CORE_DIR}/clearance.cpp"
    "${CORE_DIR}/ring_math.cpp"
    "${CORE_DIR}/sheet_layout.cpp"
    "${CORE_DIR}/tidy_layout.cpp")
set_target_properties(nest_geometry PROPERTIES POSITION_INDEPENDENT_CODE ON CXX_VISIBILITY_PRESET hidden)
target_include_directories(nest_geometry PUBLIC "${NFP_DIR}/src" "${CORE_DIR}")
if(MSVC)
    target_compile_definitions(nest_geometry PUBLIC _USE_MATH_DEFINES)
    target_compile_options(nest_geometry PUBLIC /wd4244 /wd4267 /wd4305)
else()
    target_compile_options(nest_geometry PRIVATE -O3)
endif()

# NFP engine with genetic algorithm
add_library(nfp_engine STATIC
    "${NFP_DIR}/src/capi/nfp_nest_capi.cpp"
    "${NFP_DIR}/src/GeometryUtil.cpp"
    "${NFP_DIR}/src/MinkowskiConvolution.cpp"
    "${NFP_DIR}/src/NfpWorker.cpp"
    "${NFP_DIR}/src/GeneticAlgorithm.cpp"
    "${NFP_DIR}/src/NestingEngine.cpp"
    "${NFP_DIR}/src/NestingContext.cpp")
set_target_properties(nfp_engine PROPERTIES POSITION_INDEPENDENT_CODE ON CXX_VISIBILITY_PRESET hidden)
target_include_directories(nfp_engine PRIVATE "${NFP_DIR}/third_party/boost_min")
target_link_libraries(nfp_engine PUBLIC nest_geometry)
if(NOT MSVC)
    target_compile_options(nfp_engine PRIVATE -O3)
endif()

# nest_module(<name> <engine source>...): binding src/<name>.cpp plus the engine it wraps
find_package(Threads REQUIRED)
function(nest_module name)
    nanobind_add_module(${name} STABLE_ABI NB_STATIC src/${name}.cpp ${ARGN})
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
target_include_directories(_nest_physics PRIVATE "${PHYSICS_DIR}")

# NFP engine, and the cutting lines and labels of its library
nest_module(_nfp_nest
    "${CORE_DIR}/cut_lines.cpp"
    "${CORE_DIR}/part_labels.cpp")
target_link_libraries(_nfp_nest PRIVATE nfp_engine)

# The NFP engine once more, as a second search of the other two engines. A module of its own keeps it apart from a
# solve of _nfp_nest that runs at the same time: the engine holds one solve only.
nest_module(_exact_fit "${CORE_DIR}/nest_job.cpp")
target_link_libraries(_exact_fit PRIVATE nfp_engine)

# Part-by-part engine
nest_module(_constructive
    "${CONSTRUCTIVE_DIR}/capi.cpp"
    "${CONSTRUCTIVE_DIR}/engine.cpp"
    "${CONSTRUCTIVE_DIR}/geometry.cpp"
    "${CORE_DIR}/nest_job.cpp")
target_link_libraries(_constructive PRIVATE nfp_engine)
target_include_directories(_constructive PRIVATE "${CONSTRUCTIVE_DIR}/include" "${NFP_DIR}/third_party/boost_min")
target_compile_definitions(_constructive PRIVATE NC_BUILD)
if(MSVC)
    target_compile_options(_constructive PRIVATE /permissive- /bigobj)
endif()

# Curved surfaces laid flat
nest_module(_unroll
    "${CORE_DIR}/nurbs_surface.cpp"
    "${CORE_DIR}/surface_develop.cpp"
    "${CORE_DIR}/unroll.cpp")
