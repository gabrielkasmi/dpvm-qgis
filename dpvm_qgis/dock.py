from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import (QCheckBox, QComboBox, QDockWidget, QDoubleSpinBox,
                                 QFormLayout, QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                                 QLineEdit, QPushButton, QScrollArea, QSizePolicy, QSpinBox,
                                 QVBoxLayout, QWidget)

from . import config, styles


class DpvmDock(QDockWidget):
    def __init__(self, parent=None):
        super().__init__("DeepPVMapper", parent)
        self.setObjectName("DpvmDock")
        w = QWidget()
        lay = QVBoxLayout(w)

        # --- area ---
        area = QGroupBox("1. Area")
        g = QGridLayout(area)
        self.btn_extent = QPushButton("Canvas extent")
        self.btn_rect = QPushButton("Draw rectangle")
        self.btn_layer = QPushButton("From layer selection")
        for b_ in (self.btn_extent, self.btn_rect, self.btn_layer):
            b_.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.btn_layer.setToolTip("Selected features of the active polygon layer "
                                  "(all its features if none selected)")
        g.addWidget(self.btn_extent, 0, 0)
        g.addWidget(self.btn_rect, 0, 1)
        g.addWidget(self.btn_layer, 1, 0, 1, 2)
        self.codes = QLineEdit()
        self.codes.setPlaceholderText("Commune / département")
        self.codes.setToolTip("Names or codes, comma-separated (e.g. saint denis 93, bouches du rhone, 34172). Used when filled in "
                              "(clear the field to use the map area instead).")
        g.addWidget(self.codes, 2, 0, 1, 2)
        self.area_label = QLabel("No area chosen yet (default: canvas extent).")
        self.area_label.setWordWrap(True)
        g.addWidget(self.area_label, 3, 0, 1, 2)
        lay.addWidget(area)

        # --- filters ---
        flt = QGroupBox("2. Filters")
        fl = QFormLayout(flt)
        fl.setRowWrapPolicy(QFormLayout.WrapLongRows)
        fl.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.min_conf = QDoubleSpinBox()
        self.min_conf.setRange(0, 1)
        self.min_conf.setSingleStep(0.1)
        self.validated_only = QCheckBox("Validated only")
        self.min_kwp = QDoubleSpinBox()
        self.max_kwp = QDoubleSpinBox()
        for sp in (self.min_kwp, self.max_kwp):
            sp.setRange(0, 100000)
            sp.setDecimals(1)
            sp.setSuffix(" kWp")
            sp.setSpecialValueText("any")
        self.first_min = QSpinBox()
        self.first_max = QSpinBox()
        for s_ in (self.first_min, self.first_max):
            s_.setRange(0, 2030)
            s_.setSpecialValueText("any")
        self.canopy = QComboBox()
        self.canopy.addItems(["Both", "Canopies only", "Exclude canopies"])
        fl.addRow("Min confidence", self.min_conf)
        fl.addRow(self.validated_only)
        fl.addRow("Installed capacity ≥", self.min_kwp)
        fl.addRow("Installed capacity ≤", self.max_kwp)
        fl.addRow("First seen ≥", self.first_min)
        fl.addRow("First seen ≤", self.first_max)
        fl.addRow("Canopies", self.canopy)
        lay.addWidget(flt)
        note = QLabel("Large areas are loaded in several calls, up to %s installations "
                      "(enough for any département)." % format(config.MAX_TOTAL, ","))
        note.setWordWrap(True)
        lay.addWidget(note)

        # --- display ---
        disp = QGroupBox("3. Display")
        dl = QFormLayout(disp)
        dl.setRowWrapPolicy(QFormLayout.WrapLongRows)
        dl.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.style = QComboBox()
        self.style.addItems(list(styles.STYLES))
        self.labels = QCheckBox("Label with kWp")
        self.timeslider = QCheckBox("Time slider (first seen)")
        self.timeslider.setToolTip("Uses the QGIS Temporal Controller on the first-seen year")
        dl.addRow("Colour by", self.style)
        dl.addRow(self.labels)
        dl.addRow(self.timeslider)
        lay.addWidget(disp)

        self.replace = QCheckBox("Replace the previous layer")
        self.replace.setChecked(True)
        lay.addWidget(self.replace)
        self.btn_load = QPushButton("Load installations")
        lay.addWidget(self.btn_load)
        self.status = QLabel("")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)
        self.stats = QLabel("")
        self.stats.setWordWrap(True)
        lay.addWidget(self.stats)

        # --- extras ---
        extra = QGroupBox("Tools")
        el = QVBoxLayout(extra)
        self.btn_export = QPushButton("Export GeoPackage")
        self.btn_buildings = QPushButton("Add buildings (BD TOPO)")
        el.addWidget(self.btn_export)
        el.addWidget(self.btn_buildings)
        lay.addWidget(extra)

        data = QLabel("Data: DeepPVMapper %s, ODbL-1.0 — deeppvmapper.fr" % config.RELEASE)
        data.setWordWrap(True)
        lay.addWidget(data)
        lay.addStretch()
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setMinimumWidth(280)
        sa.setWidget(w)
        self.setWidget(sa)

    def filters(self):
        canopy = {0: None, 1: True, 2: False}[self.canopy.currentIndex()]
        return {
            "p_min_confidence": self.min_conf.value() or None,
            "p_validated_only": self.validated_only.isChecked() or None,
            "p_min_kwp": self.min_kwp.value() or None,
            "p_max_kwp": self.max_kwp.value() or None,
            "p_min_first_seen": self.first_min.value() or None,
            "p_max_first_seen": self.first_max.value() or None,
            "p_canopy": canopy,
        }
