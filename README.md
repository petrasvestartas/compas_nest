# compas_nest

2D nesting for [COMPAS](https://compas.dev): places irregular parts on sheets with little waste, with the solvers of
[OpenNest](https://github.com/petrasvestartas/OpenNest).

![A shell of hexagonal panels comes apart, its panels are nested on one sheet and go back](https://raw.githubusercontent.com/petrasvestartas/compas_nest/main/docs/images/shell_to_sheet.gif)

## Install

```bash
pip install compas_nest
```

COMPAS 3, Python 3.12 or newer, on Windows (x64), macOS and Linux (x86_64).

## Example

```python
from compas.geometry import Polyline
from compas_nest import nest_geo, nest_sheets, opennest

geo = nest_geo()
geo.add_part(Polyline([[0, 0, 0], [20, 0, 0], [0, 10, 0], [0, 0, 0]]), copies=30)

sheets = nest_sheets()
sheets.add_sheet(Polyline([[0, 0, 0], [100, 0, 0], [100, 50, 0], [0, 50, 0], [0, 0, 0]]))

result = opennest(spacing=1.0, sheet_spacing=2.0).solve(geo, sheets)
result.to_json("result.json")  # placed outlines, holes and transformations
```

**[Documentation](https://petrasvestartas.github.io/compas_nest/)**

## License

[MIT](https://github.com/petrasvestartas/compas_nest/blob/main/LICENSE). Methods and libraries it builds on:
[CREDITS.md](https://github.com/petrasvestartas/compas_nest/blob/main/CREDITS.md).
