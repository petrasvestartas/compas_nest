---
hide: [toc]
---

# Kerf and fabrication

Sixteen timber plates of the Annen arch on two sheets. Their edges are slanted, so the tool of 16 mm leans: its path, the room it needs, and a check before cutting.

[![Kerf and fabrication: the script in VS Code and its result in COMPAS Desktop](../images/26_fabrication.png){ .wide loading=lazy }![Kerf and fabrication](../images/26_fabrication_tall.png){ .tall loading=lazy }](../images/26_fabrication.png)

[Download the script](../files/26_fabrication.py){ .md-button download="26_fabrication.py" } It reads a file from [all examples with data](../files/compas_nest_examples.zip).

```python title="26_fabrication.py"
--8<-- "examples/26_fabrication.py"
```

- A plate is given by its lower and its upper face. `tool_path` makes the way of the tool, for a machine with five axes; every frame is a tip of the tool with its direction. Pink: the tips, seen from above.
- `room` is what you nest: larger than the plate where the leaning tool goes further away from it.
- The check names the inside corners that a round tool cannot reach. It is geometry only. Tabs, speed and clamps are yours; make a test cut first.
- For upright edges [`cut_lines`](../api/compas_nest.cutting.md) gives the path.

Research: IBOIS, EPFL ([Annen](https://www.epfl.ch/labs/ibois/techtransfers/ongoing-projects/annen-head-office/)).
