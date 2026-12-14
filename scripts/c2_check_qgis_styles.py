"""Optional smoke test with QGIS's own Python runtime, without opening the GUI."""
from pathlib import Path
import os
import sys

os.environ["QT_QPA_PLATFORM"] = "offscreen"
from qgis.core import QgsApplication, QgsVectorLayer, Qgis

folder = Path(sys.argv[1])
app = QgsApplication([], False)
app.initQgis()
print(Qgis.QGIS_VERSION)
for style in sorted((folder / "styles").glob("*.qml")):
    name = style.stem
    path = (folder/"ground_truth/c2_ground_truth_v1.gpkg" if name.startswith(("ground_truth", "verified"))
            else folder/"c2_topology_analysis_v1.gpkg")
    layer = QgsVectorLayer(str(path)+"|layername="+name, name, "ogr")
    if not layer.isValid() or layer.crs().authid() != "EPSG:5235":
        raise ValueError(str(path) + " " + name)
    message, ok = layer.loadNamedStyle(str(style))
    if not ok:
        raise ValueError(f"{name}: {message}")
    renderer = layer.renderer()
    if name == "sample_tiles" and not layer.labelsEnabled():
        raise ValueError("Tile labels disabled")
    if name == "topology_candidates" and len(renderer.categories()) != 3:
        raise ValueError("Missing candidate classes")
    print(name, layer.featureCount(), renderer.type())
    del layer
app.exitQgis()
