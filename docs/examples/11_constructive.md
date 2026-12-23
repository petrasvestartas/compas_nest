# 11 · Part-by-part engine

`opennest_constructive` places parts only at the angles you allow, here 0 and 180 degrees, and may mirror them. The
letter R shows which parts are turned or mirrored. All sheets must be equal rectangles. Allow mirrored parts only if both sides of the material are the same.

![Part-by-part engine](../images/11_constructive.png)

```python
--8<-- "examples/11_constructive.py"
```
