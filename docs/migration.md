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

The solver now uses exact outlines and tries several angles at every place. Layouts are tighter and take longer. For the
48 parts of example 03 and 10 generations it is about 20 instead of 0.6 seconds, with about 30 instead of 22 parts on
the first sheet. These settings give the old behaviour:

```python
from compas_nest import opennest

solver = opennest(exact_nfp=False, try_all_rotations=False, sheet_spacing=0)
```

`smart_rotations=True` also tries angles that fit the shape of a part. It is off by default, because it takes much longer
and helps little. Six jobs with 10 generations and two seeds each:

| Job | Time, off | Time, on | Sheets, off | Sheets, on | Length used on the last sheet |
|---|---|---|---|---|---|
| 48 parts of example 03 | 19 s | 99 s | 2 | 2 | 15 % shorter |
| 37 parts of example 09 | 2.0 s | 5.9 s | 1 | 1 | 3 % shorter |
| 48 mixed parts | 0.2 s | 0.2 s | 2 | 2 | the same |
| The same, drawn at odd angles | 0.2 s | 0.2 s | 2 | 2 | 4 % shorter |
| 31 long parts | 0.1 s | 0.1 s | 3 | 3 | the same |
| 12 parts of example 10 | 0.1 s | 0.1 s | 3 | 2 or 3 | |

`opennest` also stops after 30 generations without improvement. Set `stagnation=0` to always run all generations.

## Angles

Parts turn in steps of 360 / `rotations`, as before. New is that a part that fits on no sheet at any of these steps gets
an angle at which it fits. In 0.1 it was left out. If only the steps are allowed, give the part its own limit with
`geo.add_part(..., rotations=4)`.

## Errors

- Input that a solver cannot use raises a `ValueError` that names the part or sheet.
- A solver runs one solve at a time. A second `start` before the first solve has ended raises a `RuntimeError`.

## Viewer

[`animate`][compas_nest.viewer.animate] now uses COMPAS Desktop instead of compas_viewer, and fills the parts in one colour per kind. See
[Installation](installation.md#the-viewer).

## Removed

- `nest_sheets.to_arrays`, and the functions of the compiled modules `_nest_physics`, `_nfp_nest` and `_clipper`. They
  were internal.
