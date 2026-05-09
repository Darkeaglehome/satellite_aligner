# -*- coding: utf-8 -*-
"""
Satellite Aligner - Main Plugin Class
"""

import os
from qgis.PyQt.QtWidgets import QAction
from qgis.PyQt.QtGui import QIcon
from .dialog import SatelliteAlignerDialog


class SatelliteAlignerPlugin:
    """QGIS Plugin main class."""

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.dialog = None
        self.action = None

    def initGui(self):
        """Add plugin to QGIS menu and toolbar."""
        icon_path = os.path.join(self.plugin_dir, 'icon.png')
        self.action = QAction(
            QIcon(icon_path),
            "Satellite Aligner",
            self.iface.mainWindow()
        )
        self.action.triggered.connect(self.run)
        self.action.setToolTip(
            "Align road and building data to satellite imagery"
        )
        self.iface.addPluginToVectorMenu("Satellite Aligner", self.action)
        self.iface.addToolBarIcon(self.action)

    def unload(self):
        """Remove plugin from QGIS."""
        self.iface.removePluginVectorMenu("Satellite Aligner", self.action)
        self.iface.removeToolBarIcon(self.action)
        if self.dialog:
            self.dialog.close()
            self.dialog = None

    def run(self):
        """Open the dialog."""
        if self.dialog is None:
            self.dialog = SatelliteAlignerDialog(
                self.iface, self.iface.mainWindow()
            )
        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
