"""Context layers (read from public services)."""
from qgis.core import QgsFillSymbol, QgsProject, QgsVectorLayer

BDTOPO_BUILDINGS = (
    "pagingEnabled='true' restrictToRequestBBOX='1' srsname='EPSG:4326' "
    "typename='BDTOPO_V3:batiment' url='https://data.geopf.fr/wfs/ows' version='auto'")


def add_buildings():
    """BD TOPO buildings (IGN WFS), outline only, loaded for the visible extent only."""
    layer = QgsVectorLayer(BDTOPO_BUILDINGS, "BD TOPO buildings (IGN)", "WFS")
    if not layer.isValid():
        raise RuntimeError("IGN WFS unreachable.")
    layer.renderer().setSymbol(QgsFillSymbol.createSimple({
        "color": "0,0,0,0", "outline_color": "#444444", "outline_width": "0.2"}))
    QgsProject.instance().addMapLayer(layer)
    return layer
