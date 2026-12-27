from compas.geometry import Frame
from compas.geometry import Polyline
from compas.geometry import Transformation
from compas.scene import Scene
from compas_wood import joinery_solver_elements
from compas_wood import load_dataset
from shapely import Polygon
from shapely import union_all

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_collision
from compas_nest.viewer import add_result
from compas_nest.viewer import show

# compas_wood cuts finger joints into the plates of a folding
name = "type_plates_name_side_to_side_edge_outofplane_folding"
bottoms, tops, _ = load_dataset(name)
plates, joints = joinery_solver_elements(
    bottoms, tops, search_type=0, joint_volume_ext=[0, 0, -20]
)

# seen from above, a part is both faces and the slanted edges
parts = nest_geo()

for plate in plates:
    pair = plate.bottom_outlines, plate.top_outlines
    frame = Frame.from_points(*pair[0][0].points[:3])
    lay = Transformation.from_frame_to_frame(frame, Frame.worldXY())
    below, above = [[r.transformed(lay) for r in face] for face in pair]
    shapes = []

    for face in (below, above):
        rings = [[point[:2] for point in ring] for ring in face]
        shapes.append(Polygon(rings[0], rings[1:]))

    for a, b in zip(below, above):
        for s, t in zip(a.lines, b.lines):
            corners = [s.start, s.end, t.end, t.start]
            edge = Polygon([point[:2] for point in corners])
            shapes.append(edge.convex_hull)

    shape = union_all(shapes, grid_size=0.001)
    outline, *holes = [
        Polyline([[x, y, 0] for x, y in ring.coords])
        for ring in (shape.exterior, *shape.interiors)
    ]
    parts.add_part(outline, holes=holes)

sheets = nest_sheets.from_size(1000, 600, count=2)

solver = opennest_collision(spacing=3, fit_mode=2)
result = solver.solve(parts, sheets)

scene = Scene()
add_result(scene, result, sheets)
show(scene)
