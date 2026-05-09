# -*- coding: utf-8 -*-
"""
Satellite Aligner QGIS Plugin
Aligns road and building data to satellite imagery using image processing.
"""

def classFactory(iface):
    from .plugin import SatelliteAlignerPlugin
    return SatelliteAlignerPlugin(iface)
