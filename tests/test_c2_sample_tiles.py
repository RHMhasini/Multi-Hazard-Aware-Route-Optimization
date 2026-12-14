from pathlib import Path
import shapely as sh
import pytest
from src.road_network import c2_sample_tiles as tiles
from src.road_network.c2_qgis_export import boundaries, frame


def test_fixed_tiles(monkeypatch):
    bounds = boundaries(Path(__file__).resolve().parents[1]/"data/raw")
    rows = tiles.propose(bounds)
    assert all(r["geometry"].area == pytest.approx(4e6) for r in rows)
    assert rows[-1]["proposed_role"] == "independent_test"
    monkeypatch.setattr(tiles, "CENTRES", tiles.CENTRES[:1]*2)
    with pytest.raises(ValueError, match="overlapping"):
        tiles.propose(bounds)


def test_context_without_clip():
    square = sh.box(0,0,10,10)
    roads = frame([dict(geometry=sh.LineString([(x,5), (x+2,5)])) for x in [1,9,12,30]])
    out = tiles.subset(roads, square, square.buffer(5))
    assert out.context_only.tolist() == [False, False, True]
    assert out.boundary_intersecting.tolist() == [False, True, False]
    assert not out.boundary_clipped.any() and out.geometry.iloc[1].equals(roads.geometry.iloc[1])
