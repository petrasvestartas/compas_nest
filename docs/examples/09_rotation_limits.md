# 09 · Rotation limits per part

Three groups of parts share one sheet. Each part can have its own limit, set with `rotations` in
[`nest_geo.add_part`][compas_nest.nest_geo.add_part]:

- **fixed** (red), `rotations=1`: stays as drawn, for example because of the wood grain
- **limited** (blue), `rotations=4`: quarter turns only
- **free** (grey), no limit: uses the `rotations` of the solver, here 12 steps of 30 degrees

The script checks the angle of every placed part. The other two solvers respect the limits in the same way.

`smart_rotations=False` keeps the free parts on the 30 degree steps. With `True`, the default, the solver would also try
angles that fit the shape of a free part. Parts with their own limit never get other angles.

![Rotation limits per part](../images/09_rotation_limits.png)

```python
--8<-- "examples/09_rotation_limits.py"
```
