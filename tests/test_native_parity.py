"""The engine library must give what the former Python code gave (kept in tests/reference)."""

import importlib.util
import math
import pathlib
import random

import pytest
from compas.geometry import Polyline

import compas_nest
from compas_nest import nest_geo


def reference(name):
    path = pathlib.Path(__file__).parent / "reference" / (name + ".py")
    spec = importlib.util.spec_from_file_location("reference_" + name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def rings():
    rnd = random.Random(4)
    yield [(0, 0), (100, 0), (100, 60), (0, 60)]
    yield [(0, 0), (0, 60), (100, 60), (100, 0)]
    yield [(0, 0), (80, 0), (80, 20), (20, 20), (20, 90), (0, 90)]
    yield [(0, 0), (10, 0), (20, 0)]
    yield [(0, 0), (10, 0)]
    for _ in range(100):
        n, turn, size = rnd.randint(4, 40), rnd.choice((-1, 1)), rnd.uniform(5, 500)
        cx, cy = rnd.uniform(-1000, 1000), rnd.uniform(-1000, 1000)
        angles = [turn * 2 * math.pi * (i + 0.8 * rnd.random()) / n for i in range(n)]
        yield [(cx + size * r * math.cos(a), cy + size * r * math.sin(a)) for a in angles for r in [rnd.uniform(0.4, 1)]]


def closed(ring):
    return Polyline([[x, y, 0.0] for x, y in ring] + [[ring[0][0], ring[0][1], 0.0]])


@pytest.mark.parametrize("options", [{}, {"columns": 1}, {"columns": 0}, {"columns": 7, "gap_x": -2, "gap_y": 0}, {"max_width": 900}, {"max_width": 0}])
def test_pack(options):
    geo = nest_geo()
    for i, ring in enumerate(rings()):
        geo.add_part(closed(ring), copies=1 + i % 4)
    new, old = compas_nest.pack(geo, **options), reference("pack").pack(geo, **options)
    assert new.n_sheets == old.n_sheets
    assert new.placements == old.placements


def test_pack_nothing():
    assert compas_nest.pack(nest_geo()).placements == []


def test_offset():
    # The old code rounded its input and output to 0.01 units, so it gets the same shapes 1e5 times larger, on the grid used now.
    zoom = 1e5
    old = reference("offset").offset_polyline
    compared = 0
    for ring in rings():
        large = closed([(x * zoom, y * zoom) for x, y in ring])
        for distance in (-30, -2, -0.5, 0.004, 0.5, 5, 40):
            a, b = old(large, distance * zoom), compas_nest.offset_polyline(closed(ring), distance)
            assert (a is None) == (b is None), (ring, distance)
            if a is None:
                continue
            assert len(a.points) == len(b.points)
            assert abs(_area(a) / zoom**2 - _area(b)) <= 1e-4 * _length(b), (ring, distance)
            assert _area(b) > 0
            compared += 1
    assert compared > 400


@pytest.mark.parametrize("font", ["regular", "bold"])
def test_text(font):
    # The engine holds the glyphs with arcs already cut into segments, to 5 decimals of an em; where an arc is a
    # multiple of 15 degrees long the count can differ by one.
    old = reference("text")
    letters = [c for c in old._font(font) if c != "\0"]
    odd = 0
    for text in letters + ["Sheet 12\nline 2", "Žalia ąčę €5", "日本", "", "\n\nA"]:
        a, b = old.text_to_polylines(text, 7.5, font), compas_nest.text_to_polylines(text, 7.5, font)
        assert len(a) == len(b), text
        for p, q in zip(a, b):
            assert math.dist(p.points[0], q.points[0]) < 1e-4 and math.dist(p.points[-1], q.points[-1]) < 1e-4, text
            assert abs(_length(p) - _length(q)) < 0.05, text
            if len(p.points) != len(q.points):
                assert abs(len(p.points) - len(q.points)) == 1, text
                odd += 1
            else:
                assert all(math.dist(u, v) < 1e-4 for u, v in zip(p.points, q.points)), text
    assert odd < 10


def _area(p):
    q = p.points
    return 0.5 * sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(q, q[1:]))


def _length(p):
    return sum(math.dist(a, b) for a, b in zip(p.points, p.points[1:]))
