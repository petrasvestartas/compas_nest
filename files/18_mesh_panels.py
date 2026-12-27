import math

from compas.datastructures import Mesh
from compas.geometry import Frame
from compas.geometry import PlanarRegion
from compas.geometry import Polyline
from compas.geometry import Transformation
from compas.scene import Scene

from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest
from compas_nest.viewer import EDGE_COLOR
from compas_nest.viewer import PART_COLOR
from compas_nest.viewer import add_result
from compas_nest.viewer import show

# a dome of triangles
points = [[0, 0, 0]]

for ring in (1, 2, 3):
    for i in range(6 * ring):
        a = math.tau * i / (6 * ring)
        x, y = 40 * ring * math.cos(a), 40 * ring * math.sin(a)
        points.append([x, y, 0])

dome = Mesh.from_points(points)

for vertex in dome.vertices():
    x, y, _ = dome.vertex_coordinates(vertex)
    dome.vertex_attribute(vertex, "z", 60 - (x**2 + y**2) / 250)

# lay every face flat, and nest
parts = nest_geo()
flat = []

for face in dome.faces():
    frame = dome.face_frame(face)
    lay = Transformation.from_frame_to_frame(frame, Frame.worldXY())
    flat.append(lay)
    corners = dome.face_coordinates(face)
    parts.add_part(Polyline([*corners, corners[0]]).transformed(lay))

sheets = nest_sheets.from_size(310, 310)
result = opennest(spacing=2).solve(parts, sheets)

# the nested parts go back to their place in the dome
scene = Scene()
add_result(scene, result, sheets)
model = scene.add_group("Dome")
model.transformation = Transformation.from_frame(Frame([450, 155, 0]))

for placement in result.placed:
    i = placement["part_index"]
    move = result.transformation(placement)
    nested = parts.parts[i]["outline"].transformed(move)
    back = nested.transformed((move * flat[i]).inverse())
    face = scene.add(PlanarRegion(back.points[:-1]), parent=model)
    face.color, face.boundarycolor = PART_COLOR, EDGE_COLOR

show(scene)
