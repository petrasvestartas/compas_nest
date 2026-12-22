# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## Unreleased

This release needs COMPAS 3. For COMPAS 2, use `pip install "compas_nest<0.2"`.

### Changed: check these when you update

* Needs `compas>=3,<4`. The viewer helper needs compas_viewer 3 and with it Python 3.12.
* The engines are the current ones of OpenNest. The same input gives other layouts than before.
* `spacing` of `opennest_collision` works. Before, it had no effect. If you used `offset_geo` to get a distance, use
  either that or `spacing`, not both.
* `sheet_spacing` is now the same as `spacing` when you do not set it. For `opennest` it was 0. Set `sheet_spacing=0` to
  let parts touch the sheet edge.
* `opennest_collision` keeps parts inside sheets that are not rectangular. Before, it only looked at the bounding box.
* `opennest_collision` uses all sheets by default (`fit_mode=0`). Before, it filled one sheet and left the other parts
  unplaced. Set `fit_mode=1` to get that back.
* `opennest` uses exact outlines and tries several angles at every place (`exact_nfp=True`, `try_all_rotations=True`).
  This packs tighter and takes longer: 17 instead of 0.6 seconds for the 48 parts of example 03 with 10 generations. Set
  both to `False` for the old speed.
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
* Wheels for Python 3.9, 3.10 and 3.11, next to the one for 3.12 and newer.
* Type hints for all functions (`py.typed`).
* Examples for rotation limits per part, parts in a fixed order, and the new solver.

### Fixed

* Distances are kept exactly for parts far from the origin and for parts drawn in metres.
* `text_to_polylines` draws letters such as "ß" and "ä".
* `bash/install.sh` found neither the engine sources nor the classes it checks for.

### Removed

* `nest_sheets.to_arrays`, and the functions of the compiled modules `_nest_physics` and `_nfp_nest` that the solvers
  used. They were internal.
* `requirements-dev.txt` and `requirements-docs.txt`. Use `pip install --group dev` or `--group docs`.

## 0.1.1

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
