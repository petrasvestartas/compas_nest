---
hide: [toc]
---

# Kerf and fabrication

Sixteen timber plates of the Annen arch on two sheets, for a tool of 16 mm: its path, a number on every plate, and a check before cutting.

[![Kerf and fabrication: the script in VS Code and its result in COMPAS Desktop](../images/26_fabrication.png){ .wide loading=lazy }![Kerf and fabrication](../images/26_fabrication_tall.png){ .tall loading=lazy }](../images/26_fabrication.png)

[Download the script](../files/26_fabrication.py){ .md-button download="26_fabrication.py" } It reads a file from [all examples with data](../files/compas_nest_examples.zip).

```python title="26_fabrication.py"
--8<-- "examples/26_fabrication.py"
```

- `kerf` is the full width of the cut. The lines of `cut_lines` are the middle of the cut: set the kerf offset of your cutting software to 0.
- The tool cuts upright, around the widest outline of a plate. The slanted edges are a second cut.
- The check names the inside corners that a round tool cannot reach. It is geometry only. Tabs, speed and clamps are yours; make a test cut first.

Research: IBOIS, EPFL ([Annen](https://www.epfl.ch/labs/ibois/techtransfers/ongoing-projects/annen-head-office/)).
