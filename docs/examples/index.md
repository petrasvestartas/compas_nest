# Examples

Each script prepares parts and sheets, runs a solver, shows the result in COMPAS Desktop, and writes the placed
geometry to `data/output/`: JSON with everything, OBJ with outlines and holes.

1. [Collision engine](01_collision_viewer.md): parts and a sheet with holes
2. [NFP engine](02_nfp_viewer.md): the same with `opennest`
3. [Watch the NFP engine](03_nfp_animated.md): layouts while the solve runs
4. [Watch the collision engine](04_collision_dataset.md): 48 parts, one sheet after the other
5. [Attributes](05_attributes.md): geometry that moves with a part
6. [Pack by count](06_pack_array.md): parts in rows, a fixed number per row
7. [Pack by width](07_pack_distance.md): parts in rows up to a given width
8. [Text](08_text.md): engraving text as polylines
9. [Rotation limits per part](09_rotation_limits.md): fixed, limited and free parts in one nest
10. [Parts in a fixed order](10_input_order.md): `input_order` on and off
11. [Part-by-part engine](11_constructive.md): given angles and mirrored parts
12. [Parts that only fit diagonally](12_diagonal.md): a part that is longer than the sheet
13. [Cut lines](13_cut_lines.md): cut the shared lines of touching parts only once
14. [Tidy layouts](14_tidy.md): the same nest without and with the tidy finish
15. [Labels](15_labels.md): a name on every nested part

In COMPAS Desktop, the tree on the right has a group for the sheets and one for the parts of each sheet. Click a part in
the tree or in the drawing to select it.

To run the scripts you need a copy of the repository, `compas_nest`, and
[COMPAS Desktop](../installation.md#the-viewer):

```bash
git clone https://github.com/petrasvestartas/compas_nest.git
python compas_nest/examples/01_collision_viewer.py
```
