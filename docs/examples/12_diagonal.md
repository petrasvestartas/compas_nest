# 12 · Parts that only fit diagonally

A part can be longer than the sheet and still fit, if it is turned. This one is 1250 x 100 and the sheet 1200 x 800. It
fits at angles between about 22 and 35 degrees, and not at 0, 45 or 90.

- `opennest` finds the place with its default settings: `smart_rotations` adds angles that fit the shape. Here it is
  28.3 degrees.
- With `smart_rotations=False`, one of the steps must fit. `rotations=8` has steps of 45 degrees and leaves the part
  out, `rotations=12` has a step at 30 degrees.
- The same holds for a part with its own limit: `rotations=12` in `add_part` works. The solver tries at most 8 angles
  of a part at each place, so with many steps, such as 36, it can miss the right one.
- `opennest_collision` turns parts to any angle and also finds the place. `opennest_constructive` needs a fitting step or
  a list of angles.

Parts without a place are in `result.placements` with `sheet_id` -1. Compare `len(result.placed)` with the number of
parts to notice them.

![Parts that only fit diagonally](../images/12_diagonal.png)

```python
--8<-- "examples/12_diagonal.py"
```
