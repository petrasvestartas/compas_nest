# 01 · Collision engine

Four kinds of parts, one with a hole, go on a sheet with a hole. `opennest_collision` turns parts to any angle.

Parts are filled in one colour per kind. To choose the colours yourself, or to draw only the outlines, use `color` and
`fill` of [`add_result`][compas_nest.viewer.add_result].

![Collision engine](../images/01_collision_viewer.png)

```python
--8<-- "examples/01_collision_viewer.py"
```
