"""Build the QGIS layer from a FeatureCollection; stats; export."""
import json
import os
import tempfile
from collections import Counter

from qgis.core import (QgsFeatureRequest, QgsProject, QgsVectorFileWriter, QgsVectorLayer)

from . import config

LAYER_PROP = "dpvm_layer"   # custom property marking our layers


def add_layer(fc, name=None, replace=None):
    """Add the downloaded features as a layer. If `replace` (a previous DPVM layer still in
    the project) is given, the new layer takes its place in the layer tree and it is removed."""
    name = name or "DPVM %s" % config.RELEASE
    fd, path = tempfile.mkstemp(suffix=".geojson", prefix="dpvm_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"type": "FeatureCollection", "features": fc["features"]}, f)
    src = QgsVectorLayer(path, name, "ogr")
    if not src.isValid():
        raise RuntimeError("Could not read downloaded GeoJSON: " + path)
    layer = src.materialize(QgsFeatureRequest())
    layer.setName(name)
    layer.setCustomProperty(LAYER_PROP, True)
    project = QgsProject.instance()
    node = None
    if replace is not None:
        try:
            node = project.layerTreeRoot().findLayer(replace.id())
        except RuntimeError:   # C++ object already deleted
            node = None
    if node is not None:
        parent = node.parent()
        index = parent.children().index(node)
        project.addMapLayer(layer, False)
        parent.insertLayer(index, layer)
        project.removeMapLayer(replace.id())
    else:
        project.addMapLayer(layer)
    return layer


def stats_text(fc):
    feats = [f["properties"] for f in fc["features"]]
    n = len(feats)
    if not n:
        return "No installation."
    kwp = sum(p.get("kwp") or 0 for p in feats)
    pc = Counter(p.get("power_class") or "n/a" for p in feats)
    conf = sum(1 for p in feats if (p.get("confidence") or 0) >= 0.9)
    lines = ["%d installations, %.1f MWp (est.)" % (n, kwp / 1000.0),
             "confidence ≥ 0.9: %d (%.0f%%)" % (conf, 100.0 * conf / n),
             "power: " + ", ".join("%s %d" % (k, pc[k]) for k in sorted(pc))]
    return "\n".join(lines)


def export_gpkg(layer, path):
    opts = QgsVectorFileWriter.SaveVectorOptions()
    opts.driverName = "GPKG"
    opts.layerName = "dpvm_%s" % config.RELEASE.replace(".", "_")
    res = QgsVectorFileWriter.writeAsVectorFormatV3(
        layer, path, QgsProject.instance().transformContext(), opts)
    if res[0] != QgsVectorFileWriter.NoError:
        raise RuntimeError(res[1])
