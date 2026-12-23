# 13 · Cut lines

Parts that touch share edges. Cut one by one, every shared edge is cut twice. [`cut_lines`](../api/compas_nest.cutting.md)
returns polylines in which it comes once, joined so that the laser starts as few times as possible. Here that saves 46 %
of the cutting length: 1358 instead of 2499, and 16 starts instead of 22.

- Nest with `spacing=0`, and with `sheet_spacing=0` to use the sheet edge as well. `rotations=4` suits parts with right
  angles.
- `opennest` places parts so that they really touch. `opennest_collision` leaves small gaps: use
  `cut_lines(result, tolerance=0.5)` for outlines in millimetres.
- Two parts can share an edge, so sharing saves at most half of the length. The rest here comes from the sheet edge.
  Curved parts rarely share anything.
- With `sheets=...`, lines on the edge of a sheet are left out. Do that only if the sheet edge is good enough as the edge
  of a part.

!!! warning "Before you cut"
    - A cut has a width, the kerf. On a shared line each part loses half of it, and the machine cannot compensate for that.
      For exact sizes, nest with a distance and cut every part on its own.
    - Parts can move when they are cut loose, and the next cut on a shared line is then wrong. Use tabs, or hold the sheet
      down.

On the left the parts with the shared lines in orange, on the right only what is cut:

![Parts with shared lines, and the cut lines alone](../images/13_cut_lines.png)

```python
--8<-- "examples/13_cut_lines.py"
```

`cut_lines` also takes polylines from anywhere else. Closed ones are outlines and holes, open ones are lines to cut:

```python
from compas.geometry import Polyline

from compas_nest import cut_lines

squares = [Polyline([[x, 0, 0], [x + 10, 0, 0], [x + 10, 10, 0], [x, 10, 0], [x, 0, 0]]) for x in (0, 10, 20)]
cut = cut_lines(squares)
print(cut.length_before, cut.length_after)  # 120.0 100.0
print(cut.starts_before, cut.starts_after)  # 3 2
```
