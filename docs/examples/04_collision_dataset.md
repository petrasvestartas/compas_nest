# 04 · Watch the collision engine

The same 48 parts with `opennest_collision`. The engine fills one sheet after the other: parts start out overlapping and are
pushed apart. More `iterations` and several starts (`n_starts`) pack tighter and take longer.

![Watch the collision engine](../images/04_collision_dataset.gif)

```python
--8<-- "examples/04_collision_dataset.py"
```
