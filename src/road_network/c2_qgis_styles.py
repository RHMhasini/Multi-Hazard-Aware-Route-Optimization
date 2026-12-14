"""Generate portable QGIS symbology without requiring a QGIS installation."""
from xml.etree import ElementTree as ET

DEFECTS = "missing_connection undershoot missing_junction disconnected_fragment legitimate_dead_end cul_de_sac boundary_artifact grade_separated_crossing access_restricted uncertain other".split()
STYLES = {
    "road_network": ("Line", "", ["#bababa"]),
    "road_nodes": ("Marker", "", ["#424242"]),
    "dangling_endpoints": ("Marker", "", ["#ff8800"]),
    "candidate_endpoints": ("Marker", "endpoint_role", {"u":"#1389cc", "v":"#cc168c"}),
    "topology_candidates": ("Line", "automated_status", {"eligible":"#179654", "needs_review":"#fa9300", "rejected":"#e12a36"}),
    "disconnected_components": ("Line", "", ["#872cbd"]),
    "sample_tiles": ("Fill", "", ["#0355bd"]),
    "ground_truth_defects": ("Marker", "defect_type", dict(zip(DEFECTS,
        "#e31a1c #ff7f00 #a65628 #984ea3 #33a02c #b2df8a #377eb8 #6a3d9a #b15928 #777777 #222222".split()))),
    "ground_truth_connections": ("Line", "", ["#008837"]),
    "verified_reference_roads": ("Line", "reference_status", {"unverified":"#929292","verified":"#007b65","":"#dd8c00"}),
}


def write_styles(folder):
    folder.mkdir(exist_ok=True)
    for name, (kind, field, colors) in STYLES.items():
        root = ET.Element("qgis", version="3.44.0", styleCategories="Symbology|Labeling|Rendering")
        if name == "road_nodes":
            root.attrib.update(hasScaleBasedVisibilityFlag="1", minScale="15000", maxScale="0")
        renderer = ET.SubElement(root, "renderer-v2", type="categorizedSymbol" if field else "singleSymbol", attr=field)
        if field:
            cats = ET.SubElement(renderer, "categories")
            for i, value in enumerate(colors):
                ET.SubElement(cats, "category", value=value, label=value or "Other", symbol=str(i), render="true", type="string")
        symbols = ET.SubElement(renderer, "symbols")
        for i, color in enumerate(colors.values() if field else colors):
            symbol = ET.SubElement(symbols, "symbol", type=kind.lower(), name=str(i), alpha="1")
            layer = ET.SubElement(symbol, "layer", {"class":"Simple"+kind, "enabled":"1"})
            opts = ET.SubElement(layer, "Option", type="Map")
            if kind == "Marker":
                props = dict(color=color, size="0.7" if name == "road_nodes" else "2.5",
                             name="diamond" if name == "candidate_endpoints" else "circle", outline_style="no")
            elif kind == "Fill":
                props = dict(style="no", outline_color=color, outline_width="0.7")
            else:
                props = dict(line_color=color, line_width="0.3" if name == "road_network" else "0.8",
                             line_style="dash" if name == "topology_candidates" else "solid")
            for key, value in props.items():
                ET.SubElement(opts, "Option", name=key, type="QString", value=value)
        if kind == "Fill":
            root.set("labelsEnabled", "1")
            settings = ET.SubElement(ET.SubElement(root, "labeling", type="simple"), "settings")
            ET.SubElement(settings, "text-style", fieldName="tile_id", isExpression="0", fontSize="12")
        path = folder / (name+".qml")
        ET.indent(root)
        ET.ElementTree(root).write(path, encoding="utf-8", xml_declaration=True)
        ET.parse(path)
