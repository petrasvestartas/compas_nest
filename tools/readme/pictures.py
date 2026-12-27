"""Nests a data set of the README and draws the sheets.

python tools/readme/pictures.py steel_parts        # writes docs/images/readme/steel_parts.svg
"""

import json
import sys
import time
from math import ceil
from pathlib import Path

from compas.data import json_load
from compas.geometry import Polyline

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest import opennest_collision
from compas_nest import opennest_constructive

ROOT = Path(__file__).parent.parent.parent
SOLVERS = {
    "cardboard_shell": opennest(spacing=5),
    "steel_parts": opennest(spacing=4),
    "strips": opennest_collision(iterations=10000, seed=1),
    "gaskets": opennest_collision(spacing=3),
    "furniture": opennest_constructive(spacing=8, sheet_spacing=10, time_budget_secs=30),
    "kitchen": opennest_constructive(spacing=4, sheet_spacing=10, rotations=4, time_budget_secs=20),
}
WIDTH, HEIGHT, BORDER, GAP = 1200, 900, 36, 28


def polyline(points):
    return Polyline([[x, y, 0] for x, y in [*points, points[0]]])


def read(name):
    """Parts and the size of the sheet."""
    parts = nest_geo()

    if name == "strips":
        for strip in json_load(ROOT / "data" / "elements_strips.json"):
            parts.add_part(strip)

        return parts, (510, 635)

    data = json.loads((ROOT / "data" / f"{name}.json").read_text())

    for part in data["parts"]:
        parts.add_part(
            polyline(part["outline"]), holes=[polyline(hole) for hole in part.get("holes", [])]
        )

    return parts, data["sheets"][0][2]


def draw(sheets, width, height):
    """The used sheets, as large as they go on the canvas."""

    def scale(columns):
        rows = ceil(len(sheets) / columns)
        across = (WIDTH - 2 * BORDER - (columns - 1) * GAP) / columns / width

        return min(across, (HEIGHT - 2 * BORDER - (rows - 1) * GAP) / rows / height)

    columns = max(range(1, len(sheets) + 1), key=scale)
    rows, size = ceil(len(sheets) / columns), scale(columns)
    left = (WIDTH - columns * width * size - (columns - 1) * GAP) / 2
    top = (HEIGHT - rows * height * size - (rows - 1) * GAP) / 2
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}">',
        '<rect width="1200" height="900" fill="#f4f4f4"/>',
    ]

    for i, parts in enumerate(sheets):
        x0 = left + i % columns * (width * size + GAP)
        y0 = top + i // columns * (height * size + GAP) + height * size
        lines.append(
            f'<rect x="{x0:.1f}" y="{y0 - height * size:.1f}" width="{width * size:.1f}" height="{height * size:.1f}" fill="#fff" stroke="#b8b8b8" stroke-width="2"/>'
        )
        lines.append(
            '<g fill="#010101" fill-rule="evenodd" stroke="#fff" stroke-width="2.6" stroke-linejoin="round">'
        )

        for rings in parts:
            path = "".join(
                "M"
                + "L".join(f"{x0 + x * size:.1f} {y0 - y * size:.1f}" for x, y, _ in ring[:-1])
                + "Z"
                for ring in rings
            )
            lines.append(f'<path d="{path}"/>')

        lines.append("</g>")

    return "\n".join([*lines, "</svg>", ""])


def main(name):
    parts, (width, height) = read(name)
    solver = SOLVERS[name]
    solver.verbose = False
    start = time.perf_counter()
    result = solver.solve(
        parts, nest_sheets.from_size(width, height, count=1 if name == "strips" else None)
    )
    seconds = time.perf_counter() - start
    sheets = []

    for sheet in result.placed_polylines():
        corner = result.sheets.sheets[sheet["sheet_id"]]["outline"][0]
        rings = [[part["outline"], *part["holes"]] for part in sheet["parts"]]
        sheets.append(
            [[ring.translated([-corner.x, -corner.y, 0]) for ring in part] for part in rings]
        )

    (ROOT / "docs" / "images" / "readme" / f"{name}.svg").write_text(draw(sheets, width, height))
    print(
        f"{name}: {len(result.placed)} of {len(parts.parts)} parts, {len(sheets)} sheets, {seconds:.1f} s"
    )

    return result


if __name__ == "__main__":
    for name in sys.argv[1:] or SOLVERS:
        main(name)
