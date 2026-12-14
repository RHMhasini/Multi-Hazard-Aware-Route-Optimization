"""Fixed OSM place anchors chosen before detecting candidates."""
import json
import math
import pyogrio
import shapely as sh
from .c2_qgis_export import PROJECT, frame, require

# place nodes in cache/sri-lanka-latest.osm.pbf, SHA-256 in the guide
CENTRES = [
    ("Ratnapura", "Ratnapura", "urban", 80.4022975, 6.6803691, 637897018),
    ("Kegalle", "Kegalle", "mixed urban/rural", 80.3454132, 7.2532006, 49374844),
    ("Balangoda", "Ratnapura", "rural/mountainous", 80.6985655, 6.6501434, 13738457427),
]
LAYERS = {"original_roads":"road_network", "original_nodes":"road_nodes",
          **{k:k for k in ("dangling_endpoints", "topology_candidates",
                           "candidate_endpoints", "disconnected_components")}}


def propose(bounds, size=2000., buffer=100.):
    require(math.isfinite(size) and size > 0 and math.isfinite(buffer) and buffer >= 0, "Tile dimensions")
    districts = bounds["district_boundaries"].set_index("district_name")
    province = bounds["province_boundary"].geometry.union_all()
    rows = []
    for i, (name, district, terrain, lon, lat, node) in enumerate(CENTRES, 1):
        x, y = PROJECT.transform(lon, lat, errcheck=True)
        h = size/2
        square = sh.box(x-h, y-h, x+h, y+h)
        require(province.covers(square) and districts.loc[district].geometry.covers(square), name)
        require(math.isclose(square.area, size**2) and all(square.disjoint(r["geometry"]) for r in rows),
                f"Invalid or overlapping tile {name}")
        rows.append(dict(tile_id=f"tile_{i:02}", tile_name=name, district=district,
                         proposed_terrain=terrain, centre_lon=lon, centre_lat=lat, centre_x_m=x,
                         centre_y_m=y, width_m=size, height_m=size, area_km2=square.area/1e6,
                         proposed_role="calibration" if i < 3 else "independent_test",
                         selection_status="proposed_pending_manual_confirmation", context_m=buffer,
                         selection_method="Fixed OSM place node before detection",
                         coordinate_source=f"https://www.openstreetmap.org/node/{node}", geometry=square))
    return rows


def subset(data, tile, context):
    # Full geometries avoid generating false endpoints at the study perimeter.
    selected = data[data.intersects(context)].copy()
    selected["in_tile"] = selected.intersects(tile)
    selected["fully_inside"] = selected.within(tile) & ~selected.intersects(tile.boundary)
    selected["boundary_intersecting"] = selected.intersects(tile.boundary)
    selected["context_only"] = ~selected.in_tile
    selected["boundary_clipped"] = False
    require((selected.in_tile == (selected.fully_inside | selected.boundary_intersecting)).all(), "Tile selection")
    return selected


def extract(main, row):
    square = row["geometry"]
    context = square.buffer(row["context_m"], join_style="mitre")
    layers = {"context_boundary": frame([dict(tile_id=row["tile_id"], buffer_m=row["context_m"], geometry=context)])}
    inventory = {}
    for name, original in LAYERS.items():
        data = pyogrio.read_dataframe(main, layer=original, bbox=context.bounds)
        selected = subset(data, square, context)
        layers[name] = selected
        inventory[name] = {k:int(selected[k].sum()) for k in
                           ("fully_inside", "in_tile", "context_only", "boundary_intersecting", "boundary_clipped")}
    def core(name):
        data = layers[name]
        return data[data.in_tile]
    roads, nodes = core("original_roads"), core("original_nodes")
    require(len(roads) and len(nodes), row["tile_name"])
    length = float(roads.intersection(square).length.sum()/1000)
    row.update(node_count=len(nodes), segment_count=len(roads),
               directed_edge_count=sum(len(json.loads(ids)) for ids in roads.road_ids),
               dangling_count=len(core("dangling_endpoints")), candidate_count=len(core("topology_candidates")),
               disconnected_component_count=int(core("disconnected_components").component_id.nunique()),
               branching_nodes=int((nodes.unique_degree >= 3).sum()), road_length_km=length,
               road_density=length/row["area_km2"])
    layers["tile_boundary"] = frame([row])
    return layers, inventory
