---
hide: [toc]
---

# From drawing to cutting

68 panels of a kitchen on four boards. The grain runs along the board, one cut lies between two panels: 31 % less to cut.

[![From drawing to cutting: the script in VS Code and its result in COMPAS Desktop](../images/26_fabrication.png){ .wide loading=lazy }![From drawing to cutting](../images/26_fabrication_tall.png){ .tall loading=lazy }](../images/26_fabrication.png)

[Download the script](../files/26_fabrication.py){ .md-button download="26_fabrication.py" } It reads a file from [all examples with data](../files/compas_nest_examples.zip).

```python title="26_fabrication.py"
--8<-- "examples/26_fabrication.py"
```

- `kerf` is the full width of the cut. The lines of `cut_lines` are the middle of the cut: set the kerf offset of your cutting software to 0.
- `opennest` lays parts exactly one cut apart. `opennest_collision` leaves small gaps: use `cut_lines(result, tolerance=0.5)`.
- The check is geometry only. Tabs, speed and clamps are yours; make a test cut first.
