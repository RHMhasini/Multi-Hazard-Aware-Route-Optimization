from scripts.c2_dashboard import MAP_ROUTES
from src.road_network.c2_api import screening_counts


def test_restored_ways_and_gaps_have_different_units():
    rows=[dict(kind="access_filter",way=str(w),decision="repaired",edge_ids=[str(w)+"a",str(w)+"b"])
          for w in range(4)]
    rows += [dict(kind="snap",way="0",decision="repaired"),dict(kind="bridge",decision="rejected")]
    stats=screening_counts(rows)
    assert stats["restored_ways"]==4 and stats["restored_edges"]==8
    assert stats["candidates"]==2 and stats["rejected"]==1
    assert stats["repaired_gaps"]==stats["gaps_on_restored_ways"]==1


def test_dashboard_only_exposes_map_and_review():
    assert "/api/boundaries" in MAP_ROUTES
    for area in ("province","Ratnapura","Kegalle"):
        assert f"/api/v4/{area}" in MAP_ROUTES
        assert f"/api/v4-map/{area}" in MAP_ROUTES
    assert MAP_ROUTES.isdisjoint({"/api/v2/fixture","/api/experiment/simulation","/api/v5/province",
                                  "/api/v2/province/recovery.json"})
