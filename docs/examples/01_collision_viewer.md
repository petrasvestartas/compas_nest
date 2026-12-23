---
hide: [toc]
---

# Any angle

`opennest_collision` turns parts to any angle. Parts and sheets can have holes. `to_json` saves the layout.

[![Any angle: the script in VS Code and its result in COMPAS Desktop](../images/01_collision_viewer.png){ .wide loading=lazy }![Any angle](../images/01_collision_viewer_tall.png){ .tall loading=lazy }](../images/01_collision_viewer.png)

[Download the script](../files/01_collision_viewer.py){ .md-button download="01_collision_viewer.py" }

```python title="01_collision_viewer.py"
--8<-- "examples/01_collision_viewer.py"
```

??? note "More"
    To draw the parts in another colour, or only their outlines, use `color` and `fill` of [`add_result`][compas_nest.viewer.add_result].
