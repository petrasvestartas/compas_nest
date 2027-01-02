"""2D nesting for COMPAS with the engines of OpenNest."""

import os
from importlib.metadata import PackageNotFoundError
from importlib.metadata import version

__author__ = ["Petras Vestartas"]
__copyright__ = "Petras Vestartas"
__license__ = "MIT License"
__email__ = "petrasvestartas@gmail.com"

try:
    __version__ = version("compas_nest")
except PackageNotFoundError:
    __version__ = "0.0.0"

HERE = os.path.dirname(__file__)
HOME = os.path.abspath(os.path.join(HERE, "../../"))
DATA = os.path.abspath(os.path.join(HOME, "data"))
DOCS = os.path.abspath(os.path.join(HOME, "docs"))
TEMP = os.path.abspath(os.path.join(HOME, "temp"))

from .datastructures import nest_geo  # noqa: E402
from .datastructures import nest_sheets  # noqa: E402
from .result import nest_result  # noqa: E402
from .checking import check_cuts  # noqa: E402
from .checking import check_result  # noqa: E402
from .checking import finding  # noqa: E402
from .collision import collision_solve  # noqa: E402
from .collision import opennest_collision  # noqa: E402
from .constructive import constructive_solve  # noqa: E402
from .constructive import opennest_constructive  # noqa: E402
from .files import read_polygons  # noqa: E402
from .labels import part_labels  # noqa: E402
from .mesh_unrolling import mesh_unroll  # noqa: E402
from .mesh_unrolling import mesh_unroll_result  # noqa: E402
from .nfp import nfp_solve  # noqa: E402
from .nfp import opennest  # noqa: E402
from .cutting import cut_lines  # noqa: E402
from .cutting import cut_result  # noqa: E402
from .offset import offset_geo  # noqa: E402
from .offset import offset_polyline  # noqa: E402
from .offset import offset_sheets  # noqa: E402
from .pack import pack  # noqa: E402
from .text import text_to_polylines  # noqa: E402
from .toolpath import tool_move  # noqa: E402
from .toolpath import tool_path  # noqa: E402
from .unrolling import unroll  # noqa: E402
from .unrolling import unroll_result  # noqa: E402

__all__ = [
    "HOME",
    "DATA",
    "DOCS",
    "TEMP",
    "nest_geo",
    "nest_sheets",
    "nest_result",
    "opennest_collision",
    "collision_solve",
    "opennest",
    "nfp_solve",
    "opennest_constructive",
    "constructive_solve",
    "cut_lines",
    "cut_result",
    "check_cuts",
    "check_result",
    "finding",
    "part_labels",
    "read_polygons",
    "mesh_unroll",
    "mesh_unroll_result",
    "offset_polyline",
    "offset_geo",
    "offset_sheets",
    "pack",
    "text_to_polylines",
    "tool_move",
    "tool_path",
    "unroll",
    "unroll_result",
]
