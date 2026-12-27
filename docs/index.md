# compas_nest

**2D nesting for the [COMPAS](https://compas.dev) framework.**

![A shell of hexagonal panels comes apart, its panels are nested on one sheet and go back](images/shell_to_sheet.gif)

`compas_nest` places irregular parts on sheets with little waste. Parts and sheets can have holes, small parts can go
into the holes of larger ones, and sheets can have any outline. The solvers are the C++ engines of
[OpenNest](https://github.com/petrasvestartas/OpenNest), bound to Python with
[nanobind](https://github.com/wjakob/nanobind).

## Which solver

| | [`opennest`][compas_nest.opennest] | [`opennest_collision`][compas_nest.opennest_collision] | [`opennest_constructive`][compas_nest.opennest_constructive] |
|---|---|---|---|
| How it works | No-fit polygons and a genetic algorithm | Lets parts overlap, then pushes them apart | Places part after part, tries many orders |
| Angles | Steps, for example 8 per turn | Any angle | Steps, or a list of angles |
| Sheets | Any outline, holes | Any outline, holes | Any outline, holes; different ones are filled in their order |
| Overlaps | None | Rare; `result.overlaps` counts them | None |
| Keeps the order of the parts | `input_order="loose"` or `"strict"` | No | `input_order="loose"` or `"strict"` |
| Mirrored parts | No | No | `mirror=True` |
| Shows layouts while it runs | Yes | Yes | Yes |
| Grasshopper component | OpenNest2 | OpenNestCollision | OpenNestConstructive |

Start with `opennest`. If all parts have to go on one tight sheet, try `opennest_collision` as well.

## What all solvers have in common

- **Files.** `nest_geo.from_file("parts.obj")` and `nest_sheets.from_file("sheet.obj")` read outlines with holes from OBJ, PLY and
  JSON files. See [files](api/compas_nest.files.md).
- **Sheets.** `nest_sheets.from_size(100, 50)` gives as many sheets as the parts need, `count=3` at most three. A result knows
  its `sheets`.
- **Distances.** `spacing` is the smallest distance between two parts, `sheet_spacing` the smallest distance to the
  edge and the holes of a sheet. Without `sheet_spacing`, the edge gets the same distance as the parts. A sheet that is too
  small for it is left out, and a warning names it.
- **Rotation limits.** `geo.add_part(outline, rotations=1)` keeps a part as drawn, `rotations=2` allows half turns,
  `rotations=4` quarter turns. Parts without a limit follow the settings of the solver. See
  [rotation limits](examples/09_rotation_limits.md).
- **Kerf and grain.** `kerf` leaves room for the width of the cut, and `cut_lines` gives the path of the tool. Parts and
  sheets can have a `grain`. `check_cuts` says what would go wrong when the nest is cut. See [grain](examples/21_grain.md)
  and [cutting lines](examples/13_cut_lines.md).
- **Fewer sheets.** With few parts on each of several equal sheets, a search after the solve tries to save a sheet. It takes
  typically 40 seconds more; `fewer_sheets=False` turns it off.
- **Units.** Lengths are in the unit of your outlines, whatever it is: millimetres, metres or inches. The outlines are
  not changed, only moved and turned. Angles in results are in radians.
- **Curved surfaces.** `unroll` lays cylinders, cones and other surfaces that bend in one direction flat, before the
  nest. See [curved surfaces](examples/25_unroll.md).
- **Attributes.** Points, lines or text attached to a part move with it. See [drill points and marks](examples/05_attributes.md).

## Pages

- [Installation](installation.md): the package and the viewer
- [Migration from 0.1](migration.md): what to change in existing scripts
- [Examples](examples/index.md): short scripts, each with a picture of its result
- [API reference](api/index.md): all classes and functions
- [Contributing](contributing.md): build, test and release
