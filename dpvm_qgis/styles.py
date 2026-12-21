"""Layer styles. Each style is a function(layer) -> None."""
from qgis.core import (QgsCategorizedSymbolRenderer, QgsField, QgsFillSymbol,
                       QgsGraduatedSymbolRenderer, QgsPalLayerSettings,
                       QgsRendererCategory, QgsRendererRange, QgsSymbol,
                       QgsVectorLayerSimpleLabeling)
from qgis.PyQt.QtCore import QVariant
from qgis.PyQt.QtGui import QColor

TEMPORAL_FIELD = "first_seen_date"


def _sym(layer, color, opacity=0.75):
    s = QgsSymbol.defaultSymbol(layer.geometryType())
    s.setColor(QColor(color))
    s.setOpacity(opacity)
    return s


def _graduated(layer, field, bands):
    ranges = [QgsRendererRange(lo, hi, _sym(layer, c), lab) for lo, hi, c, lab in bands]
    layer.setRenderer(QgsGraduatedSymbolRenderer(field, ranges))


def _categorized(layer, field, cats):
    cs = [QgsRendererCategory(v, _sym(layer, c), lab) for v, c, lab in cats]
    cs.append(QgsRendererCategory(None, _sym(layer, "#999999"), "n/a"))
    layer.setRenderer(QgsCategorizedSymbolRenderer(field, cs))


def confidence(layer):
    _graduated(layer, "confidence", [
        (0.0, 0.5, "#d73027", "< 0.5"), (0.5, 0.9, "#fdae61", "0.5 – 0.9"),
        (0.9, 1.01, "#1a9850", "≥ 0.9")])


def first_seen(layer):
    _graduated(layer, "first_seen", [
        (0, 2010, "#440154", "≤ 2010"), (2011, 2014, "#3b528b", "2011–2014"),
        (2015, 2018, "#21908d", "2015–2018"), (2019, 2022, "#5dc863", "2019–2022"),
        (2023, 2100, "#fde725", "≥ 2023")])


def power_class(layer):
    _categorized(layer, "power_class", [
        ("P1", "#fee5d9", "P1 0–9 kWp"), ("P2", "#fcae91", "P2 9–36"),
        ("P3", "#fb6a4a", "P3 36–100"), ("P4", "#de2d26", "P4 100–250"),
        ("P5", "#a50f15", "P5 > 250")])


def n_sources(layer):
    _graduated(layer, "n_sources", [
        (0, 1, "#d73027", "1 source"), (2, 2, "#fdae61", "2 sources"),
        (3, 99, "#1a9850", "3+ sources")])


def canopy(layer):
    _categorized(layer, "is_canopy", [(True, "#1f78b4", "Canopy"), (False, "#e08214", "Other")])


STYLES = {
    "Confidence": confidence,
    "First seen (year)": first_seen,
    "Power class": power_class,
    "Number of sources": n_sources,
    "Canopies": canopy,
}


def set_labels(layer, on):
    if not on:
        layer.setLabelsEnabled(False)
        return
    s = QgsPalLayerSettings()
    s.fieldName = "round(\"kwp\",1) || ' kWp'"
    s.isExpression = True
    layer.setLabeling(QgsVectorLayerSimpleLabeling(s))
    layer.setLabelsEnabled(True)


def set_time_slider(layer, on):
    """Temporal Controller on first_seen (a year integer -> virtual date field)."""
    from qgis.core import QgsVectorLayerTemporalProperties
    if layer.fields().indexFromName(TEMPORAL_FIELD) < 0:
        layer.addExpressionField("make_date(\"first_seen\", 1, 1)",
                                 QgsField(TEMPORAL_FIELD, QVariant.Date))
    p = layer.temporalProperties()
    p.setMode(QgsVectorLayerTemporalProperties.ModeFeatureDateTimeInstantFromField)
    p.setStartField(TEMPORAL_FIELD)
    p.setIsActive(bool(on))
