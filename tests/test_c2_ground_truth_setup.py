import pytest
import pyogrio
import shapely as sh
from src.road_network import c2_ground_truth_setup as gt
from src.road_network.c2_qgis_export import frame
from src.road_network.c2_dataset_validation import checksum


def test_no_overwrite_and_separation(tmp_path):
    path, stage = tmp_path/"manual.gpkg", tmp_path/"stage.gpkg"
    config = dict(tile_size=2000)
    tile = frame([dict(tile_id="01", tile_name="A", proposed_role="calibration", geometry=sh.box(0,0,5,5))])
    line = sh.LineString([(1,1),(2,2)])
    refs = frame([dict(gt_feature_id="one", reference_status="unverified", geometry=line)])
    candidates = frame([dict(candidate_id="test", endpoint_u="1", endpoint_v="2", distance_m=1.,
                            heading_deviation_deg=0., automated_status="needs_review", geometry=line)])
    layers = gt.initial_layers([refs], candidates, tile)
    assert gt.prepare(path, stage, config, False, layers) == ("absent", [])
    state, inventory = gt.prepare(path, stage, config, True, layers)
    assert state == "initialized" and [r["features"] for r in inventory] == [1,0,0,1,1]
    gt.publish(stage, path)
    reviews = pyogrio.read_dataframe(path, layer="candidate_reviews")
    assert reviews.review_status.iloc[0] == "unreviewed" and reviews.reviewer.isna().all()
    # Simulate an editor adding an observation to the empty layer.
    note = frame([dict(gt_id="manual", remarks="retain me", geometry=sh.Point(1,2))])
    data = gt.blank(gt.DEFECT)
    for key in data.columns:
        if key not in note:
            note[key] = None
    pyogrio.write_dataframe(note[data.columns], path, layer="ground_truth_defects", append=True)
    before = checksum(path)
    for flag in [True,False]:
        assert gt.prepare(path, stage, config, flag, layers)[0] == "preserved"
    with pytest.raises(ValueError, match="mismatch"):
        gt.prepare(path, stage, {}, True, layers)
    stage.write_bytes(b"late writer")
    with pytest.raises(FileExistsError):
        gt.publish(stage, path)
    assert before == checksum(path)
    assert pyogrio.read_dataframe(path, layer="ground_truth_defects").remarks.iloc[0] == "retain me"


def test_analysis_refresh_never_replaces_editor_file(tmp_path):
    from scripts.c2_prepare_qgis_dataset import refresh
    derived, published = tmp_path/"stage", tmp_path/"v1"
    for folder in (derived, published):
        (folder/"ground_truth").mkdir(parents=True)
        (folder/"ground_truth"/gt.WORKSPACE).write_text(folder.name)
    (derived/"analysis.gpkg").write_text("derived")
    (derived/gt.WORKSPACE).write_text("staged")
    refresh(derived, published)
    assert (published/"ground_truth"/gt.WORKSPACE).read_text() == "v1"
    assert (published/"analysis.gpkg").read_text() == "derived"
    assert not (published/gt.WORKSPACE).exists()
