import json
import os
import re

from qgis.core import (Qgis, QgsCoordinateReferenceSystem, QgsCoordinateTransform,
                       QgsGeometry, QgsProject, QgsWkbTypes)
from qgis.gui import QgsMapToolExtent
from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtGui import QColor, QIcon
from qgis.PyQt.QtWidgets import QAction, QApplication, QFileDialog

from . import api, config, context, layer, styles
from .dock import DpvmDock

WGS84 = QgsCoordinateReferenceSystem("EPSG:4326")
SIMPLIFY_DEG = 0.00005   # ~5 m, only for polygons coming from a project layer


class DpvmPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.canvas = iface.mapCanvas()
        self.action = None
        self.dock = None
        self.area = None        # {"p_geojson": ...} or {"p_insee": [...], "p_dpt": [...]}
        self.area_name = ""
        self.area_is_canvas = False   # canvas extent is re-read at every load
        self.area_zoom = False        # zoom to results (commune/département, project layer)
        self.tool = None
        self.last_layer = None
        self.last_fc = None

    # --- lifecycle ---
    def initGui(self):
        icon = QIcon(os.path.join(os.path.dirname(__file__), "icon.svg"))
        self.action = QAction(icon, "DeepPVMapper", self.iface.mainWindow())
        self.action.triggered.connect(self.toggle)
        self.iface.addToolBarIcon(self.action)
        self.iface.addPluginToMenu("&DeepPVMapper", self.action)
        self.dock = DpvmDock(self.iface.mainWindow())
        self.iface.addDockWidget(Qt.RightDockWidgetArea, self.dock)
        self.dock.hide()
        d = self.dock
        d.btn_extent.clicked.connect(self.use_canvas_extent)
        d.btn_rect.clicked.connect(self.start_rect)
        d.btn_layer.clicked.connect(self.use_layer_selection)
        d.btn_load.clicked.connect(self.load)
        d.btn_export.clicked.connect(self.export)
        d.btn_buildings.clicked.connect(self.add_buildings)
        d.style.currentTextChanged.connect(self.restyle)
        d.labels.toggled.connect(self.restyle)
        d.timeslider.toggled.connect(self.restyle)

    def unload(self):
        self.iface.removeToolBarIcon(self.action)
        self.iface.removePluginMenu("&DeepPVMapper", self.action)
        self.iface.removeDockWidget(self.dock)
        self.dock.deleteLater()

    def toggle(self):
        self.dock.setVisible(not self.dock.isVisible())

    def _say(self, msg, level=None):
        self.dock.status.setText(msg)
        if level is not None:
            self.iface.messageBar().pushMessage("DeepPVMapper", msg, level=level)

    # --- area ---
    def _set_geom_area(self, geom, crs, label, simplify=False, canvas=False, zoom=False):
        g = QgsGeometry(geom)
        g.transform(QgsCoordinateTransform(crs, WGS84, QgsProject.instance()))
        if simplify:
            g = g.simplify(SIMPLIFY_DEG)
        g = g.makeValid() if not g.isGeosValid() else g
        if QgsWkbTypes.geometryType(g.wkbType()) != QgsWkbTypes.PolygonGeometry:
            raise ValueError("The area must be a polygon.")
        self.dock.codes.clear()
        self.area = {"p_geojson": json.loads(g.asJson(7))}
        self.area_name = label
        self.area_is_canvas = canvas
        self.area_zoom = zoom
        self.dock.area_label.setText("Area: " + label + (" (re-read at each load)" if canvas else ""))

    def use_canvas_extent(self):
        self._set_geom_area(QgsGeometry.fromRect(self.canvas.extent()),
                            self.canvas.mapSettings().destinationCrs(), "canvas extent",
                            canvas=True)

    def start_rect(self):
        self.tool = QgsMapToolExtent(self.canvas)
        self.tool.extentChanged.connect(lambda r: self._set_geom_area(
            QgsGeometry.fromRect(r), self.canvas.mapSettings().destinationCrs(),
            "drawn rectangle"))
        self.canvas.setMapTool(self.tool)
        self._say("Drag a rectangle on the map.")

    def use_layer_selection(self):
        lyr = self.iface.activeLayer()
        if lyr is None or lyr.geometryType() != QgsWkbTypes.PolygonGeometry:
            self._say("Select a polygon layer in the Layers panel first.", Qgis.Warning)
            return
        feats = lyr.selectedFeatures() or list(lyr.getFeatures())
        if not feats:
            self._say("The layer is empty.", Qgis.Warning)
            return
        geom = QgsGeometry.unaryUnion([f.geometry() for f in feats])
        self._set_geom_area(geom, lyr.crs(), "%d feature(s) of '%s'" % (len(feats), lyr.name()),
                            simplify=True, zoom=True)

    INSEE_RE = re.compile(r"^(\d{5}|2[AB]\d{3})$")
    DPT_RE = re.compile(r"^(\d{2,3}|2[AB])$")

    def resolve_codes(self):
        """Parse the codes/names field into an area. Départements: local fuzzy match; communes: IGN geocoder."""
        tokens = [t.strip() for t in re.split(r"[;,]", self.dock.codes.text()) if t.strip()]
        inses, dpts, labels = [], [], []
        for t in tokens:
            u = t.upper()
            if self.INSEE_RE.match(u):
                inses.append(u)
                labels.append(u)
            elif self.DPT_RE.match(u):
                dpts.append(u)
                labels.append("dpt " + u)
            else:
                hit = api.lookup_name(t)
                if hit is None:
                    raise ValueError("Unknown commune or département: '%s'" % t)
                kind, code, label = hit
                (inses if kind == "insee" else dpts).append(code)
                labels.append(label)
        if inses and dpts:
            raise ValueError("Use either communes or départements, not both.")
        area = {}
        if dpts:
            area["p_dpt"] = dpts
        if inses:
            area["p_insee"] = inses
        self.area = area
        self.area_name = ", ".join(labels)
        self.area_is_canvas = False
        self.area_zoom = True
        self.dock.area_label.setText("Area: " + self.area_name)

    # --- load / restyle ---
    def load(self):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            if self.dock.codes.text().strip():
                self.resolve_codes()
            elif self.area is None or self.area_is_canvas:
                self.use_canvas_extent()
            def progress(n):
                self.dock.status.setText("Loading… %s installations" % format(n, ","))
                QApplication.processEvents()
                return True
            fc = api.get_detections(self.area, self.dock.filters(), progress)
            n = len(fc.get("features", []))
            self.last_fc = fc
            msg = "%d installations loaded." % n
            if n:
                old = self._current_layer() if self.dock.replace.isChecked() else None
                name = "DPVM %s — %s" % (config.RELEASE, self.area_name)
                self.last_layer = layer.add_layer(fc, name, replace=old)
                if self.area_zoom:
                    self.zoom_to(self.last_layer)
                self.restyle()
            if fc.get("truncated"):
                msg += " Capped at %s: narrow the area or filters." % format(config.MAX_TOTAL, ",")
                self._say(msg, Qgis.Warning)
            else:
                self._say(msg)
            self.dock.stats.setText(layer.stats_text(fc))
        except Exception as e:  # noqa: BLE001
            self._say("Error: %s" % e, Qgis.Critical)
        finally:
            QApplication.restoreOverrideCursor()

    def zoom_to(self, lyr):
        """Zoom the canvas on a layer (so results for a commune/département are visible)."""
        ext = lyr.extent()
        if ext.isNull() or ext.isEmpty():
            return
        ct = QgsCoordinateTransform(lyr.crs(), self.canvas.mapSettings().destinationCrs(),
                                    QgsProject.instance())
        ext = ct.transformBoundingBox(ext)
        ext.scale(1.1)
        self.canvas.setExtent(ext)
        self.canvas.refresh()

    def _current_layer(self):
        lyr = self.iface.activeLayer()
        if lyr is not None and lyr.customProperty(layer.LAYER_PROP):
            return lyr
        try:
            if self.last_layer is not None and self.last_layer.isValid():
                return self.last_layer
        except RuntimeError:
            self.last_layer = None
        return None

    def restyle(self, *_):
        lyr = self._current_layer()
        if lyr is None:
            return
        styles.STYLES[self.dock.style.currentText()](lyr)
        styles.set_labels(lyr, self.dock.labels.isChecked())
        styles.set_time_slider(lyr, self.dock.timeslider.isChecked())
        lyr.triggerRepaint()

    # --- tools ---
    def export(self):
        lyr = self._current_layer()
        if lyr is None:
            self._say("Load installations first.", Qgis.Warning)
            return
        path, _ = QFileDialog.getSaveFileName(self.iface.mainWindow(), "Export GeoPackage",
                                              "dpvm.gpkg", "GeoPackage (*.gpkg)")
        if not path:
            return
        try:
            layer.export_gpkg(lyr, path)
            self._say("Exported to %s" % path, Qgis.Success)
        except Exception as e:  # noqa: BLE001
            self._say("Export failed: %s" % e, Qgis.Critical)

    def add_buildings(self):
        try:
            context.add_buildings()
            self._say("BD TOPO buildings added (loaded for the visible extent: zoom in).")
        except Exception as e:  # noqa: BLE001
            self._say(str(e), Qgis.Critical)
