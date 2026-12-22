# compas_nest

**2D nesting for the [COMPAS](https://compas.dev) framework.**

![Parts with three different rotation limits on one sheet](images/09_rotation_limits.png)

`compas_nest` places irregular parts on sheets with little waste. Parts and sheets can have holes, small parts can go
into the holes of larger ones, and sheets can have any outline. The solvers are the C++ engines of
[OpenNest](https://github.com/petrasvestartas/OpenNest), bound to Python with
[nanobind](https://github.com/wjakob/nanobind).

## Which solver

| | [`opennest`][compas_nest.opennest] | [`opennest_collision`][compas_nest.opennest_collision] | [`opennest_constructive`][compas_nest.opennest_constructive] |
|---|---|---|---|
| How it works | No-fit polygons and a genetic algorithm | Lets parts overlap, then pushes them apart | Places part after part, tries many orders |
| Angles | Steps, for example 8 per turn | Any angle | Steps, or a list of angles |
| Sheets | Any outline, holes | Any outline, holes | Equal upright rectangles, with equal holes |
| Overlaps | None | Rare; `result.overlaps` counts them | None |
| Keeps the order of the parts | `input_order=True` | No | No |
| Mirrored parts | No | No | `mirror=True` |
| Shows layouts while it runs | Yes | Yes | No |
| Grasshopper component | OpenNest2 | OpenNestCollision | OpenNest Constructive |

Start with `opennest`. If all parts have to go on one tight sheet, try `opennest_collision` as well.

## Three things every solver does

- **Distances.** `spacing` is the smallest distance between two parts, `sheet_spacing` the smallest distance to the
  edge and the holes of a sheet. Without `sheet_spacing`, the edge gets the same distance as the parts.
- **Rotation limits.** `geo.add_part(outline, rotations=1)` keeps a part as drawn, `rotations=2` allows half turns,
  `rotations=4` quarter turns. Parts without a limit follow the settings of the solver. See
  [example 09](examples/09_rotation_limits.md).
- **Attributes.** Points, lines or text attached to a part move with it. See [example 05](examples/05_attributes.md).

## Pages

- [Installation](installation.md): from PyPI or from source
- [Examples](examples/index.md): ten scripts with their pictures
- [API reference](api/index.md): all classes and functions
- [Changelog](changelog.md): what changed, and how to update from 0.1
- [Credits](credits.md): the work the engines build on
