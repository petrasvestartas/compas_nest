---
hide: [toc]
---

# Rotation limits

Every part can have its own limit: 1 = as drawn, 4 = quarter turns, none = the setting of the solver.

[![Rotation limits: the script in VS Code and its result in COMPAS Desktop](../images/09_rotation_limits.png){ .wide loading=lazy }![Rotation limits](../images/09_rotation_limits_tall.png){ .tall loading=lazy }](../images/09_rotation_limits.png)

[Download the script](../files/09_rotation_limits.py){ .md-button download="09_rotation_limits.py" } It reads a file from [all examples with data](../files/compas_nest_examples.zip).

```python title="09_rotation_limits.py"
--8<-- "examples/09_rotation_limits.py"
```

??? note "More"
    The limits hold in all three solvers. Two things can give a part without a limit an angle between the steps: `smart_rotations=True`, and a part that fits on no sheet at any of the steps ([diagonal parts](12_diagonal.md)).
