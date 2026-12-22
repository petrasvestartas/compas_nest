"""The package as a whole: public names, type stubs, data, and the code in the documentation."""

import importlib
import importlib.metadata
import importlib.util
import inspect
import re
from pathlib import Path

import compas
import pytest
from compas.data import json_dump
from compas.data import json_dumps
from compas.data import json_load
from compas.data import json_loads
from compas.geometry import Frame
from compas.geometry import Point
from compas.geometry import Polyline

import compas_nest
from compas_nest import nest_geo
from compas_nest import nest_sheets
from compas_nest import opennest_constructive

ROOT = Path(__file__).parent.parent
PAGES = [ROOT / "README.md", *sorted((ROOT / "docs").rglob("*.md"))]


def blocks():
    for page in PAGES:
        for i, code in enumerate(re.findall(r"^```python\n(.*?)^```", page.read_text(encoding="utf-8"), re.S | re.M)):
            if "8<--" not in code:
                yield pytest.param(code, id="{}-{}".format(page.relative_to(ROOT).as_posix(), i))


@pytest.mark.parametrize("code", list(blocks()))
def test_code_in_the_documentation(code, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    if "compas_nest.viewer" in code:
        monkeypatch.setattr("compas_nest.viewer.show", lambda *args, **kwargs: None)
        monkeypatch.setattr("compas_nest.viewer.animate", lambda *args, **kwargs: None)
    exec(compile(code, "documentation", "exec"), {"__name__": "__main__"})


@pytest.mark.skipif(not (ROOT / "docs").exists(), reason="the source distribution has no docs")
def test_every_public_name_has_documentation():
    api = "\n".join(page.read_text(encoding="utf-8") for page in PAGES if page.parent.name == "api")
    for name in compas_nest.__all__:
        value = getattr(compas_nest, name)
        if not callable(value):
            continue
        assert "::: compas_nest.{}\n".format(name) in api + "\n", name
        assert inspect.getdoc(value), name
        for member, function in inspect.getmembers(value, inspect.isfunction):
            if not member.startswith("_"):
                assert inspect.getdoc(function), "{}.{}".format(name, member)


def test_every_parameter_is_documented():
    for name in ("opennest", "opennest_collision", "opennest_constructive", "nest_geo", "nest_sheets", "nest_result"):
        cls = getattr(compas_nest, name)
        section = inspect.getdoc(cls).split("Parameters\n----------\n")[1]
        documented = re.findall(r"^(\w+)$", section, re.M)
        assert sorted(documented) == sorted(set(inspect.signature(cls.__init__).parameters) - {"self"}), name


@pytest.mark.parametrize("name", ["_nfp_nest", "_nest_physics", "_constructive"])
def test_stubs_match_the_compiled_modules(name):
    module = importlib.import_module("compas_nest." + name)
    stub = (Path(compas_nest.__file__).parent / (name + ".pyi")).read_text(encoding="utf-8")
    names = set(re.findall(r"^(?:class|def) (\w+)", stub, re.M))
    assert names == {n for n in dir(module) if not n.startswith("__")}
    for n in names:
        members = [m for m in dir(getattr(module, n)) if not m.startswith("_")] if inspect.isclass(getattr(module, n)) else []
        assert all("def {}(".format(m) in stub for m in members), n


def test_metadata():
    assert (Path(compas_nest.__file__).parent / "py.typed").exists()
    assert importlib.metadata.version("compas_nest") == compas_nest.__version__
    assert compas.__version__.startswith("3.")


@pytest.fixture
def result():
    square = Polyline([[0, 0, 0], [30, 0, 0], [30, 20, 0], [0, 20, 0], [0, 0, 0]])
    hole = Polyline([[5, 5, 0], [9, 5, 0], [9, 9, 0], [5, 9, 0], [5, 5, 0]])
    geo = nest_geo(name="parts")
    geo.add_part(square, holes=[hole], copies=3, rotations=2, attributes=[Point(1, 2, 0), Frame.worldXY()])
    return opennest_constructive(time_budget_secs=0, restarts=1, verbose=False).solve(geo, nest_sheets.from_size(100, 50))


def test_data_round_trip(result, tmp_path):
    result.name = "job"
    path = tmp_path / "result.json"
    json_dump(result, path)
    for copy in (json_loads(json_dumps(result)), json_load(path), result.copy()):
        assert type(copy) is type(result)
        assert copy.name == "job"
        assert copy.geo.name == "parts"
        assert json_dumps(copy.__data__) == json_dumps(result.__data__)
        assert copy.geo.parts[0]["rotations"] == 2
        assert [p["outline"] for g in copy.placed_polylines() for p in g["parts"]] == [p["outline"] for g in result.placed_polylines() for p in g["parts"]]
    sheets = nest_sheets.from_size(10, 5, count=2)
    assert json_loads(json_dumps(sheets)).__data__ == sheets.__data__


def test_copy_is_independent(result):
    copy = result.copy()
    copy.geo.parts[0]["outline"].points[0].x = 7
    copy.placements[0]["tx"] = -1
    assert result.geo.parts[0]["outline"].points[0].x == 0
    assert result.placements[0]["tx"] != -1


def test_scene_groups(result):
    # needs no viewer
    from compas.scene import Scene

    from compas_nest.viewer import add_result

    scene = Scene("Test")
    nest = add_result(scene, result, nest_sheets.from_size(100, 50, count=3))
    assert [child.name for child in nest.children] == ["Sheets", "Parts on sheet 1"]
    assert [child.name for child in nest.children[0].children] == ["Sheet 1"]  # only those in use
    assert [child.name for child in nest.children[1].children] == ["Part 1"] * 3
    assert [child.name for child in nest.children[1].children[0].children] == ["outline", "hole 1", "attribute", "attribute"]


def test_viewer_is_optional(result):
    if importlib.util.find_spec("compas_desktop"):
        pytest.skip("COMPAS Desktop is installed")
    from compas.scene import Scene

    from compas_nest.viewer import show

    with pytest.raises(ImportError, match="COMPAS Desktop"):
        show(Scene("Test"))
