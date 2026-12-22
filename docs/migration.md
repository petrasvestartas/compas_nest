# Migration from 0.1

Version 0.2 needs Python 3.12 and COMPAS 3. If you cannot update yet, use `pip install "compas_nest<0.2"`.

Classes and functions have the same names as before, and scripts for 0.1 usually still run. Check these points, because
results can differ.

## Distances

`spacing` of `opennest_collision` had no effect in 0.1, so scripts used `offset_geo` and `offset_sheets`. Now the solver
keeps the distances itself. Use one or the other, not both.

```python
from compas_nest import nest_geo, nest_sheets, opennest_collision
from compas.geometry import Polyline

geo = nest_geo()
geo.add_part(Polyline([[0, 0, 0], [30, 0, 0], [30, 20, 0], [0, 20, 0], [0, 0, 0]]), copies=6)
sheets = nest_sheets.from_size(100, 100)

# 0.1: opennest_collision().solve(offset_geo(geo, 0.5), offset_sheets(sheets, 0.5))
result = opennest_collision(spacing=1.0).solve(geo, sheets)
```

`sheet_spacing` is the distance to the sheet edge. It is now the same as `spacing` if you do not set it. In 0.1 it was 0
for `opennest`. Set `sheet_spacing=0` if parts may touch the edge.

## Number of sheets

`opennest_collision` now uses all sheets. In 0.1 it filled one sheet and left the other parts unplaced. Set `fit_mode=1`
to get that back.

## Speed and quality of `opennest`

The solver now uses exact outlines, tries several angles at every place and also tries angles that fit the shape of a
part. Layouts are tighter and take longer. For the 48 parts of example 03 and 10 generations it is 72 instead of 0.6
seconds, with 29 instead of 22 parts on the first sheet. These settings give the old behaviour:

```python
from compas_nest import opennest

solver = opennest(exact_nfp=False, try_all_rotations=False, smart_rotations=False, sheet_spacing=0)
```

With `exact_nfp=True`, `try_all_rotations=True` and `smart_rotations=False` it is 17 seconds and 31 parts.

`opennest` also stops after 30 generations without improvement. Set `stagnation=0` to always run all generations.

## Angles

With `smart_rotations=True`, the default, parts can have angles other than the steps of 360 / `rotations`. Set it to
`False` if only the steps are allowed, or give the parts their own limit with `geo.add_part(..., rotations=4)`.

## Errors

- Input that a solver cannot use raises a `ValueError` that names the part or sheet.
- A solver runs one solve at a time. A second `start` before the first solve has ended raises a `RuntimeError`.

## Viewer

[`animate`][compas_nest.viewer.animate] now uses COMPAS Desktop instead of compas_viewer. See
[Installation](installation.md#the-viewer).

## Removed

- `nest_sheets.to_arrays`, and the functions of the compiled modules `_nest_physics`, `_nfp_nest` and `_clipper`. They
  were internal.
