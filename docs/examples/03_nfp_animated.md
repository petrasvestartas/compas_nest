# 03 · Watch the NFP engine

`start` runs the solve on a background thread and returns a handle.
[`animate`][compas_nest.viewer.animate] asks the handle for the best layout so far and draws it. Parts without a place
yet lie below the sheets, outside the first view. Closing the window ends the solve and saves the best layout.

The engine shows a new layout only when it is better than the last one, so with 48 parts there are pauses. The
recording leaves them out.

![Watch the NFP engine](../images/03_nfp_animated.gif)

```python
--8<-- "examples/03_nfp_animated.py"
```
