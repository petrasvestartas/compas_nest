---
hide: [toc]
---

# Cutting lines

[`cut_lines`](../api/compas_nest.cutting.md) cuts an edge that two parts share only once. Pink on the left: the shared edges.

[![Cutting lines: the script in VS Code and its result in COMPAS Desktop](../images/13_cut_lines.png){ .wide loading=lazy }![Cutting lines](../images/13_cut_lines_tall.png){ .tall loading=lazy }](../images/13_cut_lines.png)

[Download the script](../files/13_cut_lines.py){ .md-button download="13_cut_lines.py" }

```python title="13_cut_lines.py"
--8<-- "examples/13_cut_lines.py"
```

- Nest with `spacing=0`, and with `sheet_spacing=0` to use the sheet edge as well.
- `opennest` places parts so that they really touch. `opennest_collision` leaves small gaps: use
  `cut_lines(result, tolerance=0.5)` for outlines in millimetres.
- With `sheets=...`, lines on the edge of a sheet are left out. Do that only if the sheet edge is good enough as the edge
  of a part.
- `cut_lines` also takes polylines from anywhere else.

!!! warning "Before you cut"
    A cut has a width, the kerf. On a shared line each part loses half of it: for exact sizes, nest with a distance. Parts can
    move when they are cut loose, so use tabs or hold the sheet down.
