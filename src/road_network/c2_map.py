"""Compact district road geometry for the local Leaflet canvas."""
from pathlib import Path
import json
import gzip
from functools import lru_cache
import os
import threading
from tempfile import NamedTemporaryFile

V2 = Path(__file__).resolve().parents[2] / "data/processed/c2_experiment/v2"
SCOPES = ("Ratnapura", "Kegalle", "province")
_lock = threading.Lock()


def pack(folder):
    # Index nodes once. Collapse reciprocal geometry only when both edge IDs exist.
    nodes, indices, edges, pairs = [], {}, [], {}
    def node(node_id, point):
        if node_id not in indices:
            indices[node_id] = len(nodes)
            nodes.append([node_id, point[0], point[1], 0])
        return indices[node_id]

    with (folder/"network.geojson").open("rb") as source:
        for line in source:
            if not line.startswith(b'{"type":"Feature",'):
                continue
            feature = json.loads(line.strip().rstrip(b","))
            props = feature["properties"]
            a,b = feature["geometry"]["coordinates"]
            u = node(props["source"],a)
            v = node(props["target"],b)
            direction = props.get("oneway_normalized","forward")
            key = props["edge_key"]
            method = props.get("repair_type","") if props.get("is_repaired") else ""
            if direction=="bidirectional" and (v,u,key) in pairs:
                edges[pairs.pop((v,u,key))][-1]=props["road_id"]
                continue
            if direction=="bidirectional":
                pairs[u,v,key]=len(edges)
            nodes[u][3]+=1
            nodes[v][3]+=1
            edges.append([u,v,props.get("highway","road"),props.get("name",""),props.get("ref",""),
                          props.get("length"),props.get("maxspeed",""),direction,
                          props["road_id"],method,props.get("osmid",""),None])
    summary=json.loads((folder/"summary.json").read_text())
    if len(nodes)!=summary["after"]["nodes"] or sum(1+int(e[-1] is not None) for e in edges)!=summary["after"]["edges"]:
        raise ValueError("Road map does not match V2 export")
    events=json.loads((folder/"events.json").read_text())
    return dict(nodes=nodes,edges=edges,stats=summary["after"],candidates=summary.get("previous_candidates",len(events)),decisions=summary.get("decisions"),
                marked_ends=summary.get("classification",{}).get("marked_dead_end",0),
                repairs=summary.get("new_gap_repairs",sum(e["status"]=="repaired" for e in events)))


def map_cache(scope,version="v2"):
    if scope not in SCOPES or version not in ("v2","v3"):
        raise ValueError("Unknown district")
    folder=V2.parent/version/scope
    target=folder/"district_map.json.gz"
    with _lock:
        inputs=[Path(__file__),*(folder/name for name in ("network.geojson","events.json","summary.json"))]
        if not target.exists() or max(f.stat().st_mtime_ns for f in inputs)>target.stat().st_mtime_ns:
            content=pack(folder)
            with NamedTemporaryFile(dir=folder,delete=False) as f:
                temp=Path(f.name)
            try:
                with gzip.open(temp,"wb",compresslevel=2) as f:
                    f.write(json.dumps(content,separators=(",",":"),ensure_ascii=False).encode("utf8"))
                os.replace(temp,target)
            finally:
                temp.unlink(missing_ok=True)
    return target

def recovery_examples():
    folder = V2 / "province"
    path = map_cache("province")
    samples = folder / "recovery.json"
    summary = folder / "summary.json"
    return _examples(path, samples, summary, tuple(f.stat().st_mtime_ns for f in (path, samples, summary)))


@lru_cache(maxsize=1)
def _examples(path, samples, summary, version):
    """Reconstruct the isolated four-node context from the original unedited network."""
    info = json.loads(summary.read_text(encoding="utf8"))
    trial = info.get("recovery")
    rows = json.loads(samples.read_text(encoding="utf8"))
    if (not trial or info["changed_edges"] or len(rows) != trial["trials"]
            or sum(r["restored"] for r in rows) != trial["after"]):
        raise ValueError("Different network or test run")
    with gzip.open(path, "rt", encoding="utf8") as stream:
        data = json.load(stream)
    nodes = data["nodes"]
    wanted = {r[k] for r in rows for k in ("u", "v")}
    adjacent = {i:set() for i in wanted}
    for a,b,*_ in data["edges"]:
        u,v = nodes[a][0],nodes[b][0]
        if u in wanted:
            adjacent[u].add(v)
        if v in wanted:
            adjacent[v].add(u)
    context = wanted.union(*adjacent.values())
    coords = {n:[lat,lon] for n,lon,lat,_ in nodes if n in context}
    for index,row in enumerate(rows,1):
        u,v = row["u"],row["v"]
        if v not in adjacent[u] or len(adjacent[u])!=2 or len(adjacent[v])!=2:
            raise ValueError("Unexpected recovery geometry")
        a, = adjacent[u]-{v}
        b, = adjacent[v]-{u}
        row.update(index=index, points=[coords[k] for k in (a,u,v,b)])
    return rows
