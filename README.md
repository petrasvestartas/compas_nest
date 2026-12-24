# compas_nest

**Documentation: https://petrasvestartas.github.io/compas_nest/**

![A shell of hexagonal panels comes apart, its panels are nested on one sheet and go back](https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/shell_to_sheet.gif)

2D nesting for [COMPAS](https://compas.dev): place irregular parts on sheets with little waste. Parts and sheets can
have holes, and sheets can have any outline. The solvers are the C++ engines of
[OpenNest](https://github.com/petrasvestartas/OpenNest), the nesting plug-in for Rhino and Grasshopper.

## Three solvers

| Class | How it works | Use it for |
|---|---|---|
| `opennest` | No-fit polygons and a genetic algorithm | Most jobs. Parts never overlap. Can keep the order of the parts. |
| `opennest_collision` | Lets parts overlap, then pushes them apart | Parts that may turn to any angle, tight single sheets |
| `opennest_constructive` | Places part after part, tries many orders | A few fixed angles, mirrored parts |

All three take the same parts and sheets, a distance between parts, a distance to the sheet edge, and a rotation
limit per part.

## Install

```bash
pip install compas_nest
```

Needs COMPAS 3 and Python 3.12 or newer. There are wheels for Windows (x64), macOS (Intel and Apple silicon) and
Linux (x86_64). Results can be shown in [COMPAS Desktop](https://github.com/compas-dev/compas_desktop), see the
[installation page](https://petrasvestartas.github.io/compas_nest/installation/#the-viewer).

Coming from version 0.1? See the [migration notes](https://petrasvestartas.github.io/compas_nest/migration/). For
COMPAS 2, use `pip install "compas_nest<0.2"`.

## Quick start

```python
from compas.geometry import Polyline
from compas_nest import nest_geo, nest_sheets, opennest


def rect(x, y, w, h):
    return Polyline([[x, y, 0], [x + w, y, 0], [x + w, y + h, 0], [x, y + h, 0], [x, y, 0]])


geo = nest_geo()
geo.add_part(rect(0, 0, 20, 10), copies=3)
geo.add_part(rect(0, 0, 15, 15), holes=[rect(5, 5, 5, 5)], copies=2, rotations=1)  # rotations=1: never turned

sheets = nest_sheets()
sheets.add_sheet(rect(0, 0, 100, 100), holes=[rect(40, 40, 10, 10)])

result = opennest(spacing=1.0, sheet_spacing=2.0).solve(geo, sheets)

for sheet in result.placed_polylines():
    print("sheet", sheet["sheet_id"], "->", len(sheet["parts"]), "parts")

result.to_json("quickstart.json")  # placed outlines, holes and transformations
```

Curved shells can be nested too: `unroll` lays surfaces that bend in one direction flat.

More in the [examples](https://petrasvestartas.github.io/compas_nest/examples/) and the
[API reference](https://petrasvestartas.github.io/compas_nest/api/). To build from source, see
[Contributing](https://petrasvestartas.github.io/compas_nest/contributing/).

## License and credits

MIT, see [LICENSE](https://github.com/petrasvestartas/compas_nest/blob/main/LICENSE). The work this package builds on
is listed in [CREDITS.md](https://github.com/petrasvestartas/compas_nest/blob/main/CREDITS.md).
