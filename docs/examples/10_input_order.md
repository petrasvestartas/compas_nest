---
hide: [toc]
---

# Parts in a given order

The numbers are the order of the list. Above the solver chooses, below `input_order=True` keeps the list.

[![Parts in a given order: the script in VS Code and its result in COMPAS Desktop](../images/10_input_order.png){ .wide loading=lazy }![Parts in a given order](../images/10_input_order_tall.png){ .tall loading=lazy }](../images/10_input_order.png)

[Download the script](../files/10_input_order.py){ .md-button download="10_input_order.py" } It reads a file from [all examples with data](../files/compas_nest_examples.zip).

```python title="10_input_order.py"
--8<-- "examples/10_input_order.py"
```

??? note "More"
    A new sheet is only started when the next part in the list fits on no earlier sheet. A later part may still fill a gap on an earlier sheet: it saves material.
