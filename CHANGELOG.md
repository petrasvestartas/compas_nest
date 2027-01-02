# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## Unreleased

## [0.11.0] 2027-01-02

Engines of OpenNest 2.114.

### Added

* `mesh_unroll`: meshes laid flat in pieces without overlaps, edges fold or are cut. Limits for faces, angle, stretch and sheet, labels for the
  sides to join, boundary first flattening for smooth pieces, and
  straight strips, curved strips or blocks: `shape="best"` finds what needs the fewest sheets.
  `shape="stripes"` cuts even stripes through the mesh, along tubes, round them, diagonally or along guides. `flaps` adds flaps to glue or rivet.

### Changed

* The build takes the lists of its sources from OpenNest.
* `opennest_constructive`: much faster with outlines of many points, so more parts find a place in the same time.

## [0.10.0] 2026-12-28

Engines of OpenNest 2.113.

### Added

* `tool_path`: the path of a leaning tool along slanted edges, for a machine with five axes, and the room it needs on the sheet.
* `check_cuts(paths=...)`: does the leaning tool damage a neighbour.
* `viewer.add_tool_moves`.

### Changed

* Example "Kerf and fabrication" shows the timber plates of the Annen arch, with their slanted edges, instead of a kitchen.

### Fixed

* `opennest_collision`: a sheet the search did without stays empty, and with `fit_mode=3` parts that are left over go into the holes of the
  placed ones. Both save sheets.

## [0.9.2] 2026-12-28

The first version on PyPI with the changes of 0.9.0. The versions 0.9.0 and 0.9.1 are not there: their tests did not pass on every system.

### Added

* `nest_geo.from_file`, `nest_sheets.from_file` and `read_polygons`: outlines with holes from OBJ, PLY and JSON files.
* Example "From drawing to cutting": kerf, grain, tool path, numbers to engrave and a check, for a kitchen.

### Changed

* The first example of the readme reads its sheet and parts from OBJ files.
* Fewer examples: 14 instead of 25.

### Fixed

* The package for Windows builds again.
* `snapshot` of a running `opennest` never shows parts of the solve before.

## [0.9.0] 2026-12-27

### Added

* `opennest(any_sheet_order=True)` also tries the largest sheets first. Off, as before, sheets are filled in the order you added them.
* `opennest(attempts=...)`: complete searches from different orders of the parts; the best layout is kept.
* `fewer_sheets` in all three solvers, on by default: with up to about 13 parts on each of several equal sheets, a search after the solve finds which parts
  share a sheet, and then moves all parts at once onto one sheet fewer. It takes typically 40 seconds more, at most about two minutes.
* `kerf` in all three solvers: room for the width of the cut. `cut_lines` then gives the path of the tool, and parts keep the size they were drawn with.
* `grain` and `not_opposite` of `nest_geo.add_part`, `grain` of `nest_sheets.add_sheet` and `from_size`: parts lie with their grain along that of the sheet.
* `check_cuts(result)` says what would go wrong when the nest is cut, with the place and a sentence for each: parts closer than the kerf, edges and corners the
  tool does not reach, parts over the edge or against the grain, engravings outside a part, a kerf that is set twice. The same check as in Grasshopper and Rhino.
* `messages` of `nest_result`: parts left out, a spacing raised to the kerf, holes and notches that are too narrow for it.
* The first example of the readme loads its sheet and parts from files: `examples/first_nest`.
* Five data sets for larger nests in `data`: a cardboard shell, steel parts, gaskets, furniture and kitchen cabinets. `tools/readme/pictures.py` nests and draws them.

### Changed

* `rotations=n` of `opennest` is an exact limit, except with `smart_rotations=True`: a part gets only steps of 360 / `n`, as in C# and C++. A part that
  fits at none of them is left out. For an angle at which it fits, for example a diagonal, set `smart_rotations=True`.
* `opennest` makes three searches where it made one, and one for more than 1000 parts. Layouts are denser and differ from those before; `attempts=1` is faster.
* The search behind `exact_fit` ends after a fixed amount of work, not by the clock: the same seed gives the same layout, also on a busy computer. It takes
  typically a few seconds, up to about 23 seconds for a large job on a busy computer, and at most as long again as `time_budget_secs`, when that is given. It also takes a layout with less sheet area or a larger rest, and tries one sheet less.
* `time_budget_secs` of `opennest_constructive` is None by default: 10 seconds for each solve, and the search of `fewer_sheets` on top. A number holds for both.
* `rotations` of `opennest` and `opennest_constructive` is 0 by default, no limit: steps of 45 degrees as before, and any angle in the search of `fewer_sheets`.
  For only the steps set `rotations=8`.
* All steps of a solve are now those of the OpenNest core, the same as in C#, C++ and the plug-ins.
* Sheets with holes or that are no rectangles: all three solvers find most layouts without waste, and parts lie round the corners of a hole too.
* `opennest_collision` needs about a sixth less time for the same layouts. When all parts fit one sheet it goes on for a larger rest, which takes about three times as long.

## [0.8.0] 2026-12-26

### Changed

* `opennest` searches wider with `placement_type=1`, unless the order is strict: about one point denser in the same time. The same seed gives another layout than before.
* A sheet that is too small for `sheet_spacing`, or has a hole that cannot be grown by it, is left out and a warning names it. The other sheets keep their numbers.
  Before, one such sheet could stop the solve. A `ValueError` comes only when no sheet is left.
* `rotations=0` of `opennest` and `opennest_constructive`, and `num_rotations=0` of `opennest_collision`, leave the angles to the solver, as in C# and C++.
  Before, two solvers did not turn the parts and the third one stopped with an error. 1 still means not turned.
* The tidy step fills free places: parts of the emptiest sheet, and parts left out, go where they fit on other sheets. With a loose order parts only go to
  earlier sheets, with a strict order none changes its sheet. `opennest_constructive` now also tidies layouts with `input_order`.
* Boost is no longer part of the engines. Layouts of `opennest(mode=0)`, and of `opennest_constructive` with parts in holes, can differ slightly.

### Fixed

* Angles of parts with a rotation limit are exact. Before, `opennest` and `opennest_collision` were off by up to some hundred-thousandths of a degree.
* `opennest` with a `sheet_spacing` below half of `spacing`: parts could reach over sheet holes and inward corners of the sheet, in all versions so far.
  `offset_sheets` with a negative distance made sheet holes too small at the corners, for every solver.
* `opennest` with a strict order sometimes left a sheet empty, or a part out, although the part fits there.
* On some round sheets `opennest_collision` did not end and `opennest_constructive` stopped with an error.
* With `mode=0` and exact outlines, finely drawn parts could overlap by up to about 0.01.

## [0.7.0] 2026-12-25

### Changed

* `nest_sheets.from_size` without `count` gives as many sheets as the parts need. Before, it was one sheet and the other parts were left
  out: write `count=1` for that. A number stays a limit.
* `time_budget_secs` of `opennest_constructive` is 10 seconds, not 60, and the solver takes all of it.
* `layout_search` of `opennest_constructive` is on, as in Grasshopper and C#: tighter layouts. Before, it was off.
* `restarts` of `opennest_constructive` is 0: until the time is over. Before, it ended after 4 constructions. The old behaviour is
  `opennest_constructive(time_budget_secs=60, layout_search=False, restarts=4)`.
* The library for outlines, Clipper2, is 2.0.1 instead of 1.4.0. The same seed can give another layout than before.

### Added

* `add_sheet(..., count=None)`: as many of this sheet as the parts need. The copies lie to the right of the given sheets.
* `sheets` of a result: the sheets of the layout, with these copies.
* `thin_outlines` of `opennest`: search with fewer points on circles and free curves, as the Grasshopper components do. Off by default, so layouts stay the same.

### Fixed

* A round sheet or sheet hole smaller than the margin vanishes when it is offset inwards. Before, it could come back larger.
* Rare outlines on which Clipper2 used up all memory or crashed now run through.

## [0.6.4] 2026-12-24

### Changed

* `opennest_collision` makes 4 instead of 12 attempts per iteration: the same density in less than half of the processor time (engine of OpenNest 2.109.6). The same seed gives another layout than before.

### Fixed

* The tidy step keeps the rotation limit of every part. In rare layouts a part limited to half turns got a quarter turn.

## [0.6.3] 2026-12-24

### Changed

* `opennest_collision` needs about 30 % less processor time for the same layouts (engine of OpenNest 2.109.5).

### Fixed

* `opennest_collision` could leave two parts overlapping by a few thousandths of a unit on long strips.
* The tidy step could push a sharp corner slightly into a very long neighbour. The same seed now gives the same layout on a busy computer too.

## [0.6.2] 2026-12-24

### Changed

* `cut_lines` cuts every part all around, also with `sheets=...`. Before, lines on the edge of a sheet were left out. `sheet_edge` of the
  result is now always 0.

## [0.6.1] 2026-12-24

### Fixed

* `opennest_collision` with sheets of a curved outline and more parts than fit could stop with "could not use the outlines (code 1)".
  It now places what fits.
* The viewer shows parts that were laid flat from 3D in large units. Rounding left their points a hair uneven, and the viewer stopped with
  "All planar-region boundaries must be coplanar".

## [0.6.0] 2026-12-24

### Added

* `unroll` lays curved surfaces flat: cylinders, cones and every other `NurbsSurface` that bends in one direction only, together with planar faces.
  Faces that share an edge stay in one piece where they can lie flat. The result has outlines, holes and creases as polylines, ready for
  `nest_geo.add_part`, and the measured error of length and area. Needs no geometry backend.
* `opennest_constructive` takes sheets of any shape, also different ones. They are filled in their order.
* `use_holes` in `opennest_constructive`. False = holes of parts stay empty.
* Example 25: a cross vault laid flat and nested.

### Changed

* `opennest` and `opennest_constructive` fill the holes of parts better, several parts to a hole. Jobs with such holes can take longer in `opennest`.
* `opennest_collision` puts jobs that nearly fit one sheet on one sheet more often. With `iterations`, the same `seed` gives the same layout with
  any number of processor cores.
* Example 04: all 48 strips on one sheet, with 10000 iterations and without spacing.
* The engines are those of OpenNest 2.109.

### Fixed

* `opennest_collision` with `fit_mode=3`: an error inside the solver could end Python when a small part was left over.

## [0.5.1] 2026-12-23

### Added

* `exact_fit`, on by default in all three solvers: when parts are left out, or more sheets are used than their area asks for, a second search looks
  for parts that fill a sheet exactly. In `opennest_collision` and `opennest_constructive` it takes at most a tenth of the time of the solve,
  between 0.25 and 3 seconds.

### Changed

* `opennest_collision(num_rotations=1)` does not turn parts.

### Fixed

* `snapshot` right after `start` could show the layout of the solve before, and `opennest_collision` left out the parts of earlier sheets.
* `snapshot` could be empty for a moment when the engine of `opennest_collision` or `opennest_constructive` had just ended.

## [0.5.0] 2026-12-23

### Added

* Nine more examples: first nest, three solvers side by side, panels of a mesh, parts in holes, offcuts, grain, labels with cutting lines, snapshots,
  timber joints of compas_wood.
  Every example page shows the script in VS Code beside its result in COMPAS Desktop.
* `input_order` takes "off", "loose" and "strict", in `opennest` and new in `opennest_constructive`. With "strict" no part goes to an earlier sheet
  than the part before it. True is still "loose", False is "off".

### Changed

* `compas_nest.viewer`: the layout fills the view again when the window changes, until you move the view, and stays clear of the axes. Shared cutting lines are pink.
* The engines are the current ones of OpenNest (after 2.106). Pairs and the tidy finish of `opennest` no longer cost placed parts when time is short.

### Fixed

* `compas_nest.viewer`: in a window that is higher than wide, or that gets its size late, the layout was cut off.

## [0.4.0] 2026-12-23

### Added

* `part_labels` finds a place for a name or number inside every nested part, and returns frame, angle, height and strokes.
  `add_result(..., labels=...)` draws them white on the parts.

### Changed

* All three solvers finish with a tidy layout: loose parts edge to edge, equal parts in pairs. The finish never needs more sheets.
  `opennest` also joins equal parts in pairs before the search; with `time_budget_secs` this takes a sixth of the time. Layouts differ from before; `tidy=False` gives the old ones.
* The engines are the current ones of OpenNest (OpenNest 2.103).

## [0.3.3] 2026-12-23

### Changed

* `opennest_collision` and `opennest_constructive`: outlines grown by the spacing have far fewer points, and parts end up between 1 and 1.02 times the
  spacing apart. Layouts with a spacing can differ from before.

### Fixed

* `opennest` and `opennest_collision` keep the spacing in models drawn in metres or inches.
* `opennest(use_holes=False)` had no effect. Parts now stay out of the holes of other parts.

## [0.3.2] 2026-12-23

### Added

* A running `opennest_constructive` solve has `snapshot` and `progress` like the other two solvers, so `animate` can
  show it. With `layout_search=True` and a time limit, a first plain layout is there after a fraction of a second when
  the sheets leave some room.

### Changed

* The engines are the current ones of OpenNest (dbf7e04, the code of OpenNest 2.100).

## [0.3.0] 2026-12-23

### Added

* `cut_lines` turns parts that touch into cutting lines in which every shared line comes once, joined to as few polylines
  as possible. It takes the result of any solver, or polylines, and returns a `cut_result` with the lines, the length and
  the number of starts before and after. With `sheets`, lines on the sheet edge are left out.
* `add_cut_lines` in `compas_nest.viewer` shows the shared lines on the parts, or the cutting lines alone.
* Example 13: cut lines.

### Changed

* The engines are the current ones of OpenNest (f619d1a, the code of OpenNest 2.99).
* `opennest` is much faster with round and curved parts: jobs with discs, rings and frames that took minutes now take
  seconds. The layouts are the same as before.

## [0.2.2] 2026-12-23

### Changed

* `compas_nest.viewer` draws all parts black with white edges, on light grey sheets with a black outline. Geometry attached
  to parts is white. `PART_COLORS` is gone, use `PART_COLOR`.
* `color` of `add_result` is one colour for all parts. It no longer accepts a function.

### Added

* `animate` has the option `color` for the parts.

## [0.2.0] 2026-12-23

This release needs COMPAS 3. For COMPAS 2, use `pip install "compas_nest<0.2"`. The page "Migration from 0.1" of
the documentation shows what to change.

### Changed: check these when you update

* Needs `compas>=3.0,<4` and Python 3.12 or newer.
* `compas_nest.viewer.animate` shows the solve in COMPAS Desktop instead of compas_viewer.
* The engines are the current ones of OpenNest. The same input gives other layouts than before.
* `spacing` of `opennest_collision` works. Before, it had no effect. If you used `offset_geo` to get a distance, use
  either that or `spacing`, not both.
* `sheet_spacing` is now the same as `spacing` when you do not set it. For `opennest` it was 0. Set `sheet_spacing=0` to
  let parts touch the sheet edge.
* `opennest_collision` keeps parts inside sheets that are not rectangular. Before, it only looked at the bounding box.
* `opennest_collision` uses all sheets by default (`fit_mode=0`). Before, it filled one sheet and left the other parts
  unplaced. Set `fit_mode=1` to get that back.
* `opennest` uses exact outlines and tries several angles at every place (`exact_nfp` and `try_all_rotations` are
  `True`). This packs tighter and takes longer: about 20 instead of 0.6 seconds for the 48 parts of example 03 with 10
  generations. Set both to `False` for the old speed.
* A part that fits on no sheet at any step of `rotations` gets an angle at which it fits. Before, it was left out. Parts
  with their own limit and `rotations=1` are not affected.
* `opennest` stops after 30 generations without improvement. Set `stagnation=0` to always run all generations.
* An engine runs one solve at a time. A second `start` before the first solve has ended raises a `RuntimeError`.
* Input that an engine cannot use raises a `ValueError` that names the part or sheet.
* `offset_geo` keeps the rotation limits of the parts. Before, it dropped them.
* `rotation_limit` of `opennest` has no effect. It is still accepted.

### Added

* `opennest_constructive`: places parts one after another, only at the angles you allow, and can mirror them.
* `opennest`: `input_order` (keep the order of the parts), `placement_type=3` (bottom left), `stagnation`,
  `smart_rotations`, `rotation_tilt`, `exact_voids`, `simplified_search`, `extended_search`.
* `opennest_collision`: `sheet_spacing`, `n_threads`, `fit_mode=2` and `3`, `part_holes_mode=2`.
* `nest_result.overlaps`: pairs of overlapping parts in a layout of the collision engine. `solve` warns about them.
* `compas_nest.viewer`: `add_result` puts a layout into a COMPAS scene, with filled parts in one colour per kind or
  only outlines. `show` opens it in COMPAS Desktop.
* Type hints for all functions (`py.typed`).
* Examples for rotation limits per part, parts in a fixed order, the new solver, and parts that only fit diagonally.
* Pages for migration, contributing and the license. Every example has a picture from COMPAS Desktop.
* `invoke` tasks and `uv.lock` for development.

### Fixed

* `opennest` places parts that are longer than the sheet and only fit diagonally
  ([OpenNest #11](https://github.com/petrasvestartas/OpenNest/issues/11)).
* Distances are also kept for parts far from the origin and for parts drawn in metres.
* `text_to_polylines` draws letters such as "ß" and "ä".

### Removed

* `nest_sheets.to_arrays`, and the functions of the compiled modules `_nest_physics`, `_nfp_nest` and `_clipper`.
  They were internal.
* `requirements-dev.txt`, `requirements-docs.txt`, `environment.yml` and the scripts in `bash/`. Use `uv sync` and `invoke`.

## [0.1.1]

### Added

* `nest_geo` and `nest_sheets` COMPAS `Data` containers (replicating the OpenNest C# `nest_geo` / `nest_sheets`).
* `opennest_collision` wrapper around the physics / overlap-relaxation engine (`np_nest`), with a non-blocking `start()` + `collision_solve` handle for live animation.
* `opennest` wrapper around the NFP + genetic-algorithm engine (`nfp_nest`).
* `nest_result` with world-placed geometry grouped per sheet and `to_json()` (placed polylines + transformations) serialization.
* nanobind C++ bindings `_nest_physics`, `_nfp_nest`, and `_clipper` (Clipper2 offsetting).
* `opennest.start()` + `nfp_solve` handle for live NFP animation.
* `offset_geo` / `offset_sheets` / `offset_polyline` — Clipper2 clearance offsetting (elements grow, sheets shrink); `nest_result.placed_polylines(geo=...)` to render original parts after solving on offset geometry.
* `pack` — simple grid/array layout (no solving) returning a `nest_result`.
* `text_to_polylines` — single-stroke text from the OpenNest XML fonts (`regular` / `bold`).
* `nest_result.to_obj()` — placed outlines + holes as OBJ; examples save JSON + OBJ.
* compas_viewer examples (top view, grouped scene, live animation, real 48-element dataset) and pytest smoke tests.

### Changed

* Version is now derived from git via setuptools-scm (every push publishes a `0.1.1.postN`; tag `vX.Y.Z` for a release).
