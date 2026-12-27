from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest

sheets = nest_sheets.from_file("sheet.obj")
parts = nest_geo.from_file("parts.obj")

solver = opennest(spacing=4, verbose=False)
result = solver.solve(parts, sheets)

for part in result.placements:
    print(
        part["sheet_id"],
        part["tx"],
        part["ty"],
        part["angle"],
    )
