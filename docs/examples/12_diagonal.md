---
hide: [toc]
---

# Longer than the sheet

The beam is longer than the sheet. With `smart_rotations=True`, `opennest` finds the angle at which it fits.

[![Longer than the sheet: the script in VS Code and its result in COMPAS Desktop](../images/12_diagonal.png){ .wide loading=lazy }![Longer than the sheet](../images/12_diagonal_tall.png){ .tall loading=lazy }](../images/12_diagonal.png)

[Download the script](../files/12_diagonal.py){ .md-button download="12_diagonal.py" }

```python title="12_diagonal.py"
--8<-- "examples/12_diagonal.py"
```

??? note "More"
    Without it, and with an own limit of the part, only the steps count: with `rotations=12` it fits at 30 degrees, with `rotations=8` it stays out. `opennest_collision` finds the angle as well, `opennest_constructive` needs a fitting step or a list of angles. Parts without a place are in `result.unplaced`.
