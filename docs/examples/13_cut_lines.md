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

- Nest with `spacing=0`, so that the parts touch.
- `opennest` places parts so that they really touch. `opennest_collision` leaves small gaps: use
  `cut_lines(result, tolerance=0.5)` for outlines in millimetres.
- For exact sizes give the solver the full width of the cut, for example `opennest(kerf=2)`: `cut_lines(result)` is then the path of the tool.
- Every part is cut all around, also where it lies on the edge of the sheet.
- `check_cuts(result, kerf=2)` says what would go wrong, in plain words: parts too near, edges and corners the tool does not reach, grain, kerf set twice.
- `cut_lines` also takes polylines from anywhere else.

!!! warning "Before you cut"
    Without `kerf`, each part loses half of the width of the cut on a shared line. With it, the laser software must not compensate
    a second time: set its kerf offset to 0. Parts can
    move when they are cut loose, so use tabs or hold the sheet down.
