---
hide: [toc]
---

# Timber joints

`compas_wood` cuts finger joints into the plates of a folding, `compas_nest` nests the plates. It needs compas_wood 3 from GitHub, a download of about 1 GB.

[![Timber joints: the script in VS Code and its result in COMPAS Desktop](../images/24_timber_joints.png){ .wide loading=lazy }![Timber joints](../images/24_timber_joints_tall.png){ .tall loading=lazy }](../images/24_timber_joints.png)

[Download the script](../files/24_timber_joints.py){ .md-button download="24_timber_joints.py" }

```bash
pip install shapely "compas_wood @ git+https://github.com/petrasvestartas/compas_wood"
```

```python title="24_timber_joints.py"
--8<-- "examples/24_timber_joints.py"
```
