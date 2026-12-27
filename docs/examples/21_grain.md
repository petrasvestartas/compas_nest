---
hide: [toc]
---

# Grain

`rotations=2` allows only half turns, so the grain keeps its direction. The brackets turn freely.

[![Grain: the script in VS Code and its result in COMPAS Desktop](../images/21_grain.png){ .wide loading=lazy }![Grain](../images/21_grain_tall.png){ .tall loading=lazy }](../images/21_grain.png)

[Download the script](../files/21_grain.py){ .md-button download="21_grain.py" }

```python title="21_grain.py"
--8<-- "examples/21_grain.py"
```

For parts drawn in any direction: `add_part(outline, grain=30)` in degrees from X, and `add_sheet(outline, grain=90)`. The solver lays them along each other;
`not_opposite=True` forbids half turns.
