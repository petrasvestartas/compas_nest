# 10 · Parts in a fixed order

The same twelve parts are nested twice. The number cut out of each part is its place in the list.

- **Above**, `input_order=False`: the engine chooses the order. Two sheets are enough.
- **Below**, `input_order=True`: parts are placed in the order of the list. This takes three sheets.

Both use `smart_rotations=True`. Without it, the first layout also takes three sheets.

With the fixed order, a new sheet is only started when the next part in the list fits on no earlier sheet. A later part
may still go back and fill a gap on an earlier sheet, so a sheet can hold parts with higher numbers than the next one.
That is intended: it saves material. If each sheet must hold only consecutive parts, nest them sheet by sheet.

![Parts in a fixed order](../images/10_input_order.png)

```python
--8<-- "examples/10_input_order.py"
```
