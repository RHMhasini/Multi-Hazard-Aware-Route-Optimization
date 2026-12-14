"""Streaming I/O for the flat, scalar GraphML used by the C2 extractor."""
import csv
from contextlib import ExitStack
import hashlib
import json
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape, quoteattr

import networkx as nx

from scripts.export_roads_geojson import is_motor_accessible
from .c2_road_identification import ORIGINAL, BASELINE, line_points

PREFIX = "c2_sabaragamuwa_"
GRAPH = PREFIX + "road_network_v1.graphml"
ROADS = PREFIX + "roads_v1.geojson"
IDS = PREFIX + "road_ids_v1.csv"
PHYSICAL = PREFIX + "physical_segments_v1.geojson"
MAPPING = "c2_segment_road_mapping_v1.csv"
META = "c2_dataset_metadata_v1.json"
FLAGS = ("in_largest_weak_component", "motor_vehicle_access_status",
         "included_in_current_visualization")
MAP_FIELDS = "segment_id road_id source target edge_key osmid direction pairing_status".split()
FIELDS = [*MAP_FIELDS, *ORIGINAL, *"highway name length maxspeed oneway_normalized source_lat source_lon target_lat target_lon bridge tunnel layer access motor_vehicle vehicle geometry_source".split(),
          *BASELINE, *FLAGS]
ADDED = {*BASELINE, *ORIGINAL, *FLAGS, "segment_id", "road_id", "pairing_status"}
TYPES = {"string": str, "boolean": lambda s: {"true": True, "false": False}[s.lower()],
         "long": int, "int": int, "float": float, "double": float}


def read_graph(path):
    # NetworkX's standard reader materializes the complete XML tree. Release each
    # record immediately so even the enriched export fits on a laptop.
    graph = nx.MultiDiGraph()
    keys = {}
    parent = None
    for event, el in ET.iterparse(path, events=("start", "end")):
        tag = el.tag.rsplit("}", 1)[-1]
        if event == "start":
            if tag == "graph":
                if el.get("edgedefault") != "directed" or parent is not None:
                    raise ValueError("Expected one directed graph")
                parent = el
            continue
        if tag == "key":
            keys[el.attrib["id"]] = (el.attrib["attr.name"], TYPES[el.attrib["attr.type"]])
        elif tag in ("node", "edge", "graph"):
            attrs = {}
            for child in el:
                name, convert = keys[child.attrib["key"]]
                attrs[name] = convert(child.text or "")
            if tag == "graph":
                graph.graph.update(attrs)
                continue
            if tag == "node":
                node = el.attrib["id"]
                if node in graph:
                    raise ValueError(f"Duplicate node {node}")
                graph.add_node(node, **attrs)
            else:
                u, v, k = (el.attrib[f] for f in ("source", "target", "id"))
                if u not in graph or v not in graph or graph.has_edge(u, v, k):
                    raise ValueError(f"Invalid or duplicate edge {(u,v,k)}")
                graph.add_edge(u, v, key=k, **attrs)
            parent.remove(el)
    return graph


def scalar(value):
    return str(value).lower() if isinstance(value, bool) else str(value)


def write_graph(graph, path):
    types = {str: "string", bool: "boolean", int: "long", float: "double"}
    keys = {}
    for scope, records in (("graph", [graph.graph]), ("node", graph.nodes.values()),
                           ("edge", graph.edges.values())):
        keys[scope] = {}
        for record in records:
            for name, value in record.items():
                if name not in keys[scope]:
                    keys[scope][name] = (f"{scope[0]}{len(keys[scope])}", types[type(value)])

    def data(scope, attrs):
        return "".join(f'<data key="{keys[scope][name][0]}">{escape(scalar(value))}</data>'
                       for name, value in attrs.items())

    with path.open("w", encoding="utf8", newline="\n") as out:
        out.write('<graphml xmlns="http://graphml.graphdrawing.org/xmlns">\n')
        for scope, fields in keys.items():
            for name, (key, kind) in fields.items():
                out.write(f'<key id="{key}" for="{scope}" attr.name={quoteattr(name)} attr.type="{kind}"/>\n')
        out.write('<graph edgedefault="directed">\n' + data("graph", graph.graph))
        for n, attrs in graph.nodes(data=True):
            out.write(f'<node id={quoteattr(str(n))}>{data("node", attrs)}</node>\n')
        for u, v, k, attrs in graph.edges(keys=True, data=True):
            out.write(f'<edge source={quoteattr(str(u))} target={quoteattr(str(v))} '
                      f'id={quoteattr(str(k))}>{data("edge", attrs)}</edge>\n')
        out.write("</graph></graphml>\n")


def fingerprint(graph):
    """Record order is preserved by this writer. Hash every original scalar."""
    hashes = {name: hashlib.sha256() for name in
              ("node_ids", "node_attributes", "endpoints_and_keys", "direction", "edge_attributes")}
    for n, attrs in graph.nodes(data=True):
        hashes["node_ids"].update(repr(n).encode())
        hashes["node_attributes"].update(repr(attrs).encode())
    for u, v, k, d in graph.edges(keys=True, data=True):
        hashes["endpoints_and_keys"].update(repr((u, v, k)).encode())
        hashes["direction"].update(repr(tuple(d.get(x) for x in
            ("oneway", "oneway_osm", "oneway_normalized", "direction_source"))).encode())
        hashes["edge_attributes"].update(repr({k:v for k,v in d.items() if k not in ADDED}).encode())
    return dict(nodes=len(graph), directed_edges=graph.number_of_edges(), graph_attributes=graph.graph.copy(),
                **{name:h.hexdigest() for name,h in hashes.items()})


def annotate(graph):
    components = list(nx.weakly_connected_components(graph))
    largest = max(components, key=len)
    motor = visible = main = 0
    for u, v, d in graph.edges(data=True):
        eligible = is_motor_accessible(d.get("highway"), d)
        inside = u in largest and v in largest
        explicit = str(d.get("motor_vehicle", "")).lower() == "yes"
        d.update(in_largest_weak_component=inside,
                 motor_vehicle_access_status=("excluded_by_filter" if not eligible else
                                              "explicit_yes" if explicit else "unknown"),
                 included_in_current_visualization=eligible and inside)
        motor += eligible
        main += inside
        visible += eligible and inside
    return dict(weak_components=len(components), strong_components=nx.number_strongly_connected_components(graph),
                largest_component_edges=main, motor_filter_edges=motor, visualization_edges=visible)


def xy(graph, n):
    d = graph.nodes[n]
    return [float(d["x"]), float(d["y"])]


def records(graph):
    for u, v, k, d in graph.edges(keys=True, data=True):
        start, end = xy(graph, u), xy(graph, v)
        props = dict(d, source=str(u), target=str(v), edge_key=str(k), osmid=d["original_osmid"],
                     source_lon=start[0], source_lat=start[1], target_lon=end[0], target_lat=end[1],
                     direction="ascending" if str(u) < str(v) else "descending" if u != v else "loop")
        geometry = props.pop("geometry", None)
        props["geometry_source"] = "original" if geometry else "endpoints"
        points = [list(p) for p in line_points(geometry)] if geometry else [start, end]
        yield props, dict(type="LineString", coordinates=points)


def feature(identifier, props, geometry):
    return dict(type="Feature", id=identifier, properties=props, geometry=geometry)


def physical_records(records_iter):
    pending = {}
    for props, geom in records_iter:
        sid = props["segment_id"]
        ids = [props["road_id"]]
        if props["pairing_status"] == "paired":
            if sid not in pending:
                pending[sid] = ids[0]
                continue
            ids.append(pending.pop(sid))
        yield feature(sid, dict(segment_id=sid, road_ids=sorted(ids), osmid=props["osmid"],
                                pairing_status=props["pairing_status"],
                                geometry_source=props["geometry_source"], dataset_version="v1"), geom)
    if pending:
        raise ValueError("Unmatched paired segments")


HEADER = '{"type":"FeatureCollection","features":[\n'
FOOTER = ']}\n'


def write_features(out, items):
    out.write(HEADER)
    separator = ""
    for item in items:
        out.write(separator + json.dumps(item, ensure_ascii=False, allow_nan=False, separators=(",", ":")))
        separator = ",\n"
    out.write("\n" + FOOTER)


def export(graph, folder):
    write_graph(graph, folder / GRAPH)
    with ExitStack() as stack:
        def output(name):
            return stack.enter_context((folder / name).open("w", encoding="utf8", newline=""))
        writers = []
        for name, fields in ((IDS, FIELDS), (MAPPING, MAP_FIELDS)):
            writer = csv.DictWriter(output(name), fields, extrasaction="ignore")
            writer.writeheader()
            writers.append(writer)

        def directed():
            for props, geom in records(graph):
                for writer in writers:
                    writer.writerow(props)
                yield feature(props["road_id"], props, geom)

        write_features(output(ROADS), directed())
        write_features(output(PHYSICAL), physical_records(records(graph)))
