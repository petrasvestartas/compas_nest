# compas_nest

**Fits your parts onto as few sheets as possible, in Python.** For [COMPAS](https://compas.dev), with the solvers of [OpenNest](https://github.com/petrasvestartas/OpenNest).

[<img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/support.png" alt="Support me on Ko-fi" height="60">](https://ko-fi.com/petrasvestartas)

**Start with:** [Install](#install) · [First nest](#first-nest) · [Show the result](#show-the-result)<br>**Read more:** [Documentation](https://petrasvestartas.github.io/compas_nest/) · [Examples](https://petrasvestartas.github.io/compas_nest/examples/) · [Changes](https://petrasvestartas.github.io/compas_nest/changelog/)

## Three solvers

<table>
<tr><th colspan="2">opennest</th></tr>
<tr align="center">
<td width="50%"><img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/readme/cardboard_shell.svg" alt="Cardboard shell, 56 plates"><br><b>Cardboard shell</b><br>56 plates, 2 sheets, 1 s</td>
<td width="50%"><img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/readme/steel_parts.svg" alt="Steel parts, 71 parts"><br><b>Steel parts</b><br>71 parts, 1 sheet, 2 s</td>
</tr>
<tr><th colspan="2">opennest_collision</th></tr>
<tr align="center">
<td width="50%"><img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/readme/strips.svg" alt="Curved strips, 48 strips"><br><b>Curved strips</b><br>48 strips, 1 sheet, 66 s</td>
<td width="50%"><img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/readme/gaskets.svg" alt="Gaskets, 53 gaskets"><br><b>Gaskets</b><br>53 gaskets, 1 sheet, 24 s</td>
</tr>
<tr><th colspan="2">opennest_constructive</th></tr>
<tr align="center">
<td width="50%"><img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/readme/furniture.svg" alt="Plywood furniture, 33 parts"><br><b>Plywood furniture</b><br>33 parts, 1 sheet, 30 s</td>
<td width="50%"><img src="https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/readme/kitchen.svg" alt="Kitchen cabinets, 68 panels"><br><b>Kitchen cabinets</b><br>68 panels, 4 boards, 20 s</td>
</tr>
</table>

Times on a Lenovo Legion Pro 7 (Intel Core i9-13900HX, 32 GB), Ubuntu 26.04. `opennest_constructive` uses all the time it is given.

Small parts also go into the openings of large ones. [The settings of these pictures](https://github.com/petrasvestartas/compas_nest/blob/main/tools/readme/pictures.py)

## Install

For Python 3.12 and newer and COMPAS 3, on Windows, Mac and Linux.

```sh
pip install compas_nest
```

For COMPAS 2: `pip install "compas_nest<0.2"`. Coming from version 0.1: [what to change](https://petrasvestartas.github.io/compas_nest/migration/).

## First nest

It nests the steel parts of the picture. Save [sheet.json](https://github.com/petrasvestartas/compas_nest/blob/main/examples/first_nest/sheet.json) and [parts.json](https://github.com/petrasvestartas/compas_nest/blob/main/examples/first_nest/parts.json) next to your script:

```python
from compas import json_load

from compas_nest import opennest

sheets = json_load("sheet.json")
parts = json_load("parts.json")

solver = opennest(spacing=4, verbose=False)
result = solver.solve(parts, sheets)

for part in result.placements:
    print(
        part["sheet_id"],
        part["tx"],
        part["ty"],
        part["angle"],
    )
```

To make such files, fill `nest_sheets` and `nest_geo` with outlines and holes and save them with `compas.json_dump`:

```python
from compas import json_dump
from compas.geometry import Polyline

from compas_nest import nest_geo

square = [[0, 0, 0], [9, 0, 0], [9, 9, 0], [0, 9, 0], [0, 0, 0]]

parts = nest_geo()
parts.add_part(Polyline(square), copies=30)

json_dump(parts, "parts.json")
```

Other solvers: `opennest_collision`, `opennest_constructive`.

## Show the result

In [COMPAS Desktop](https://github.com/compas-dev/compas_desktop), see [how to install it](https://petrasvestartas.github.io/compas_nest/installation/#the-viewer):

```py
from compas.scene import Scene
from compas_nest.viewer import add_result, show

scene = Scene()
add_result(scene, result, sheets)
show(scene)
```

Or keep it as a file, with the outlines, holes and transformations:

```py
result.to_json("result.json")
```

## License

[MIT](https://github.com/petrasvestartas/compas_nest/blob/main/LICENSE), by Petras Vestartas.
