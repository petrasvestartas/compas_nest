# 09 · Rotation limits per part

Three groups of parts share one sheet. Each part can have its own limit, set with `rotations` in
[`nest_geo.add_part`][compas_nest.nest_geo.add_part]:

- **fixed**, marked 1, `rotations=1`: stays as drawn, for example because of the wood grain
- **limited**, marked 4, `rotations=4`: quarter turns only
- **free**, no number, no limit: uses the `rotations` of the solver, here 12 steps of 30 degrees

The script checks the angle of every placed part. The other two solvers respect the limits in the same way.

Two things can give a free part an angle between the steps: `smart_rotations=True`, and a part that fits on no sheet at
any of the steps ([example 12](12_diagonal.md)). Parts with their own limit never get other angles.

![Rotation limits per part](../images/09_rotation_limits.png)

```python
--8<-- "examples/09_rotation_limits.py"
```
