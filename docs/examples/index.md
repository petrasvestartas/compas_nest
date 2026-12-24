---
hide: [toc]
---

# Examples

Click a picture for the script. [All examples with data](../files/compas_nest_examples.zip) are one download; they need
`compas_nest` and [COMPAS Desktop](../installation.md#the-viewer).

## Start

<div class="gallery" markdown>

<div markdown>

[![First nest](../images/16_first_nest_small.png){ loading=lazy }](16_first_nest.md)

**[First nest](16_first_nest.md)**<br>Two kinds of parts, one sheet, one solver.

</div>

<div markdown>

[![Three solvers](../images/17_three_solvers_small.png){ loading=lazy }](17_three_solvers.md)

**[Three solvers](17_three_solvers.md)**<br>The same job with all three solvers.

</div>

<div markdown>

[![Any angle](../images/01_collision_viewer_small.png){ loading=lazy }](01_collision_viewer.md)

**[Any angle](01_collision_viewer.md)**<br>`opennest_collision` turns parts to any angle.

</div>

<div markdown>

[![Steps of 45 degrees](../images/02_nfp_viewer_small.png){ loading=lazy }](02_nfp_viewer.md)

**[Steps of 45 degrees](02_nfp_viewer.md)**<br>`opennest` turns parts in steps, `rotations=8` per turn.

</div>

<div markdown>

[![Mirrored parts](../images/11_constructive_small.png){ loading=lazy }](11_constructive.md)

**[Mirrored parts](11_constructive.md)**<br>`opennest_constructive` keeps to the angles you allow and may mirror parts.

</div>

</div>

## Parts and sheets

<div class="gallery" markdown>

<div markdown>

[![Parts in holes](../images/19_nest_in_holes_small.png){ loading=lazy }](19_nest_in_holes.md)

**[Parts in holes](19_nest_in_holes.md)**<br>Small parts go into the holes of larger ones, and into the holes of those.

</div>

<div markdown>

[![Offcuts](../images/20_offcuts_small.png){ loading=lazy }](20_offcuts.md)

**[Offcuts](20_offcuts.md)**<br>Sheets can have any outline.

</div>

<div markdown>

[![Grain](../images/21_grain_small.png){ loading=lazy }](21_grain.md)

**[Grain](21_grain.md)**<br>`rotations=2` allows only half turns, so the grain keeps its direction.

</div>

<div markdown>

[![Rotation limits](../images/09_rotation_limits_small.png){ loading=lazy }](09_rotation_limits.md)

**[Rotation limits](09_rotation_limits.md)**<br>Every part can have its own limit: 1 = as drawn, 4 = quarter turns, none = the setting of the solver.

</div>

<div markdown>

[![Parts in a given order](../images/10_input_order_small.png){ loading=lazy }](10_input_order.md)

**[Parts in a given order](10_input_order.md)**<br>The numbers are the order of the list.

</div>

<div markdown>

[![Longer than the sheet](../images/12_diagonal_small.png){ loading=lazy }](12_diagonal.md)

**[Longer than the sheet](12_diagonal.md)**<br>The beam is longer than the sheet.

</div>

<div markdown>

[![Panels of a mesh](../images/18_mesh_panels_small.png){ loading=lazy }](18_mesh_panels.md)

**[Panels of a mesh](18_mesh_panels.md)**<br>The faces of a COMPAS mesh are laid flat, nested, and go back to their place in the model.

</div>

<div markdown>

[![Curved surfaces](../images/25_unroll_small.png){ loading=lazy }](25_unroll.md)

**[Curved surfaces](25_unroll.md)**<br>`unroll` lays surfaces that bend in one direction flat, here a cross vault.

</div>

</div>

## Marks and cutting

<div class="gallery" markdown>

<div markdown>

[![Drill points and marks](../images/05_attributes_small.png){ loading=lazy }](05_attributes.md)

**[Drill points and marks](05_attributes.md)**<br>Geometry attached to a part moves with it.

</div>

<div markdown>

[![Labels](../images/15_labels_small.png){ loading=lazy }](15_labels.md)

**[Labels](15_labels.md)**<br>`part_labels` finds a place for a name on every part, clear of edges and holes.

</div>

<div markdown>

[![Labels and cutting lines](../images/22_labels_and_cuts_small.png){ loading=lazy }](22_labels_and_cuts.md)

**[Labels and cutting lines](22_labels_and_cuts.md)**<br>Names to engrave and lines to cut, saved in one COMPAS JSON file.

</div>

<div markdown>

[![Cutting lines](../images/13_cut_lines_small.png){ loading=lazy }](13_cut_lines.md)

**[Cutting lines](13_cut_lines.md)**<br>`cut_lines` cuts an edge that two parts share only once.

</div>

<div markdown>

[![Tidy layouts](../images/14_tidy_small.png){ loading=lazy }](14_tidy.md)

**[Tidy layouts](14_tidy.md)**<br>All solvers finish with loose parts edge to edge and equal parts in pairs.

</div>

<div markdown>

[![Text](../images/08_text_small.png){ loading=lazy }](08_text.md)

**[Text](08_text.md)**<br>`text_to_polylines` writes single lines for laser, pen or mill.

</div>

</div>

## Watch the solver

<div class="gallery" markdown>

<div markdown>

[![Watch opennest](../images/03_nfp_animated_small.png){ loading=lazy }](03_nfp_animated.md)

**[Watch opennest](03_nfp_animated.md)**<br>`start` runs the solve in the background, `animate` draws the best layout so far.

</div>

<div markdown>

[![Watch opennest_collision](../images/04_collision_dataset_small.png){ loading=lazy }](04_collision_dataset.md)

**[Watch opennest_collision](04_collision_dataset.md)**<br>The strips start out overlapping and are pushed apart, until all 48 lie on one sheet.

</div>

<div markdown>

[![Snapshots](../images/23_snapshots_small.png){ loading=lazy }](23_snapshots.md)

**[Snapshots](23_snapshots.md)**<br>`snapshot` gives the layout of a running solve at any time.

</div>

</div>

## Rows

<div class="gallery" markdown>

<div markdown>

[![Rows by count](../images/06_pack_array_small.png){ loading=lazy }](06_pack_array.md)

**[Rows by count](06_pack_array.md)**<br>`pack` does not nest.

</div>

<div markdown>

[![Rows by width](../images/07_pack_distance_small.png){ loading=lazy }](07_pack_distance.md)

**[Rows by width](07_pack_distance.md)**<br>`pack` fills a row up to `max_width`.

</div>

</div>

## With compas_wood

<div class="gallery" markdown>

<div markdown>

[![Timber joints](../images/24_timber_joints_small.png){ loading=lazy }](24_timber_joints.md)

**[Timber joints](24_timber_joints.md)**<br>`compas_wood` cuts finger joints into the plates of a folding, `compas_nest` nests the plates.

</div>

</div>
