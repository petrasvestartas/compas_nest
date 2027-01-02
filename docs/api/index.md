# API reference

Everything below can be imported from `compas_nest`, except the viewer.

- [Data structures](compas_nest.datastructures.md): `nest_geo` for parts, `nest_sheets` for sheets
- [Tool path](compas_nest.toolpath.md): `tool_path`, a leaning tool along slanted edges
- [Files](compas_nest.files.md): `read_polygons`, outlines with holes from OBJ, PLY and JSON files
- [OpenNest engine](compas_nest.nfp.md): `opennest`, `nfp_solve`
- [Collision engine](compas_nest.collision.md): `opennest_collision`, `collision_solve`
- [Part-by-part engine](compas_nest.constructive.md): `opennest_constructive`, `constructive_solve`
- [Running solve](compas_nest.handle.md): what `start` returns: progress, layouts so far, cancel
- [Result](compas_nest.result.md): `nest_result`, with placements, transformations, JSON and OBJ files
- [Offset](compas_nest.offset.md): `offset_geo`, `offset_sheets`, `offset_polyline`
- [Unroll a mesh](compas_nest.mesh_unroll.md): `mesh_unroll`, `mesh_unroll_result`, meshes laid flat in pieces
- [Unroll](compas_nest.unroll.md): `unroll`, `unroll_result`, curved surfaces laid flat
- [Pack](compas_nest.pack.md): `pack`, parts in rows without nesting
- [Cutting lines](compas_nest.cutting.md): `cut_lines`, `cut_result`, shared lines of touching parts cut once
- [Check before cutting](compas_nest.checking.md): `check_cuts`, `check_result`, `finding`, what would go wrong with your kerf
- [Labels](compas_nest.labels.md): `part_labels`, a name or number on every nested part
- [Text](compas_nest.text.md): `text_to_polylines`, engraving font
- [Viewer](compas_nest.viewer.md): `add_result`, `add_cut_lines`, `show` and `animate` in `compas_nest.viewer`, for COMPAS Desktop
- [Dictionaries](compas_nest.types.md): the keys of parts, sheets and placements
