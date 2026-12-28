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

[![Kerf and fabrication](../images/26_fabrication_small.png){ loading=lazy }](26_fabrication.md)

**[Kerf and fabrication](26_fabrication.md)**<br>Timber plates with slanted edges: the path of a leaning tool and a check.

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

## More

<div class="gallery" markdown>

<div markdown>

[![Drill points and marks](../images/05_attributes_small.png){ loading=lazy }](05_attributes.md)

**[Drill points and marks](05_attributes.md)**<br>Geometry attached to a part moves with it.

</div>

<div markdown>

[![Watch opennest](../images/03_nfp_animated_small.png){ loading=lazy }](03_nfp_animated.md)

**[Watch opennest](03_nfp_animated.md)**<br>`start` runs the solve in the background, `animate` draws the best layout so far.

</div>

<div markdown>

[![Timber joints](../images/24_timber_joints_small.png){ loading=lazy }](24_timber_joints.md)

**[Timber joints](24_timber_joints.md)**<br>`compas_wood` cuts finger joints into the plates of a folding, `compas_nest` nests the plates.

</div>

</div>
