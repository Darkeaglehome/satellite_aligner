# -*- coding: utf-8 -*-
import json
import urllib.request
import urllib.parse
import os
import numpy as np
import cv2
from qgis.PyQt.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, 
    QProgressBar, QTextEdit, QMessageBox, QCheckBox
)
from qgis.PyQt.QtCore import Qt, QVariant, QTimer
from qgis.PyQt.QtGui import QFont, QColor
from qgis.core import (
    QgsProject, QgsVectorLayer, QgsFeature, QgsGeometry, 
    QgsCoordinateReferenceSystem, QgsCoordinateTransform, 
    QgsSingleSymbolRenderer, QgsLineSymbol, QgsPointXY, QgsWkbTypes
)

class RoadWidthDetector:
    def __init__(self, image_path):
        self.img = cv2.imread(image_path)
        if self.img is not None:
            self.gray = cv2.cvtColor(self.img, cv2.COLOR_BGR2GRAY)

    def detect_width(self, p1_scr, p2_scr, px_per_meter):
        if self.img is None: return 10.0
        try:
            mx, my = (p1_scr.x() + p2_scr.x()) / 2, (p1_scr.y() + p2_scr.y()) / 2
            dx, dy = p2_scr.x() - p1_scr.x(), p2_scr.y() - p1_scr.y()
            length = np.sqrt(dx**2 + dy**2)
            if length < 5: return 10.0
            nx, ny = -dy / length, dx / length
            samples = []
            search_dist = 20 * px_per_meter
            for d in np.linspace(-search_dist, search_dist, 100):
                sx, sy = int(mx + nx * d), int(my + ny * d)
                if 0 <= sx < self.img.shape[1] and 0 <= sy < self.img.shape[0]:
                    samples.append(self.gray[sy, sx])
            if len(samples) < 20: return 10.0
            grad = np.abs(np.gradient(samples))
            peaks = np.where(grad > (np.max(grad) * 0.3))[0]
            if len(peaks) >= 2:
                center = len(samples) // 2
                l_p = peaks[peaks < center]; r_p = peaks[peaks > center]
                if len(l_p) > 0 and len(r_p) > 0:
                    w_px = r_p[np.argmax(grad[r_p])] - l_p[np.argmax(grad[l_p])]
                    detected = w_px / px_per_meter
                    if 6.0 <= detected <= 25.0: return detected
        except: pass
        return 10.0

class SatelliteAlignerDialog(QDialog):
    def __init__(self, iface, parent=None):
        super().__init__(parent)
        self.iface = iface
        self.setWindowTitle("OSM to CAD - Seamless Master V5")
        self.setMinimumSize(550, 650)
        self.setStyleSheet("QDialog { background-color: #f1f8fe; } QLabel { color: #01579b; font-weight: bold; } QTextEdit { background: #fff; color: #000; border: 1px solid #90caf9; font-family: 'Consolas'; } QPushButton { background-color: #0288d1; color: #fff; font-weight: bold; padding: 12px; border-radius: 6px; }")
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        title = QLabel("🚀 OSM & CV DIGITIZER (ULTRA)")
        title.setAlignment(Qt.AlignCenter); title.setFont(QFont("Segoe UI", 16, QFont.Bold))
        layout.addWidget(title)
        self.chk_dissolve = QCheckBox("Buffer'ı Birleştir (Dissolve Result)")
        self.chk_dissolve.setChecked(True)
        self.chk_dissolve.setStyleSheet("color: #01579b; font-weight: bold;")
        layout.addWidget(self.chk_dissolve)
        
        self.btn_digitize = QPushButton("🚀 START AUTOMATED DIGITIZATION")
        self.btn_digitize.clicked.connect(self._run_digitization)
        layout.addWidget(self.btn_digitize)
        self.log = QTextEdit(); self.log.setReadOnly(True); layout.addWidget(self.log)
        self.progress = QProgressBar(); self.progress.setVisible(False); layout.addWidget(self.progress)
        btn_close = QPushButton("Close"); btn_close.setStyleSheet("background: #546e7a;"); btn_close.clicked.connect(self.close); layout.addWidget(btn_close)

    def _run_digitization(self):
        self.btn_digitize.setEnabled(False); self.progress.setVisible(True); self.progress.setRange(0, 0); self.log.clear()
        self._log("Scaling to 1:5000..."); self.iface.mapCanvas().zoomScale(5000)
        QTimer.singleShot(600, self._capture_and_fetch)

    def _capture_and_fetch(self):
        try:
            temp_img = os.path.join(os.environ['TEMP'], 'qgis_cv_ref.png')
            self.iface.mapCanvas().saveAsImage(temp_img)
            self.cv_detector = RoadWidthDetector(temp_img)
            canvas = self.iface.mapCanvas(); extent = canvas.extent()
            x_to_w84 = QgsCoordinateTransform(canvas.mapSettings().destinationCrs(), QgsCoordinateReferenceSystem("EPSG:4326"), QgsProject.instance())
            wgs_extent = x_to_w84.transformBoundingBox(extent)
            bbox = f"{wgs_extent.yMinimum()},{wgs_extent.xMinimum()},{wgs_extent.yMaximum()},{wgs_extent.xMaximum()}"
            self._download_osm(bbox)
        except Exception as e: self._log(f"Error: {str(e)}"); self.btn_digitize.setEnabled(True)

    def _download_osm(self, bbox):
        url = "https://overpass-api.de/api/interpreter"
        query = f"[out:json][timeout:25];(way['highway']({bbox});way['building']({bbox}););out body;>;out skel qt;"
        try:
            data = urllib.parse.urlencode({'data': query}).encode('utf-8')
            req = urllib.request.Request(url, data=data, headers={'User-Agent': 'QGIS-SatelliteAligner/2.0'})
            with urllib.request.urlopen(req) as resp:
                self._process_osm_data(json.loads(resp.read().decode('utf-8')))
        except Exception as e: self._log(f"Fetch Error: {str(e)}"); self.btn_digitize.setEnabled(True)

    def _process_osm_data(self, data):
        elements = data.get('elements', [])
        nodes = {n['id']: (n['lon'], n['lat']) for n in elements if n['type'] == 'node'}
        ways = [w for w in elements if w['type'] == 'way']
        crs_3857 = QgsCoordinateReferenceSystem("EPSG:3857"); crs_w84 = QgsCoordinateReferenceSystem("EPSG:4326")
        x_to_3857 = QgsCoordinateTransform(crs_w84, crs_3857, QgsProject.instance())
        
        road_lines = []
        bld_feats = []
        widths = []
        px_per_m = 1.0 / self.iface.mapCanvas().mapSettings().mapUnitsPerPixel()
        
        for w in ways:
            tags = w.get('tags', {})
            pts_w84 = [QgsPointXY(nodes[nid][0], nodes[nid][1]) for nid in w.get('nodes', []) if nid in nodes]
            if len(pts_w84) < 2: continue
            geom = QgsGeometry.fromPolylineXY(pts_w84); geom.transform(x_to_3857)
            if 'highway' in tags:
                road_lines.append(geom)
                if len(widths) < 15:
                    p1s = self.iface.mapCanvas().getCoordinateTransform().transform(pts_w84[0])
                    p2s = self.iface.mapCanvas().getCoordinateTransform().transform(pts_w84[1])
                    widths.append(self.cv_detector.detect_width(p1s, p2s, px_per_m))
            elif 'building' in tags:
                bnd = geom.convertToType(QgsWkbTypes.LineGeometry, False)
                if bnd: f = QgsFeature(); f.setGeometry(bnd); bld_feats.append(f)

        f_width = np.mean(widths) if widths else 10.0
        self._log(f"Detected Width: {f_width:.2f}m"); half = f_width / 2.0
        
        # --- ULTIMATE DISSOLVE V5 (Safe Boundary Extraction) ---
        road_feats = []
        if road_lines:
            do_dissolve = self.chk_dissolve.isChecked()
            self._log(f"Processing {len(road_lines)} roads (Dissolve={do_dissolve})...")
            try:
                if do_dissolve:
                    polys = []
                    for g in road_lines:
                        if g:
                            buf = g.buffer(half, 8)
                            if buf and not buf.isEmpty():
                                polys.append(buf.makeValid())
                    
                    master_poly = QgsGeometry()
                    try:
                        master_poly = QgsGeometry.unaryUnion(polys)
                    except:
                        pass
                        
                    if master_poly is None or master_poly.isEmpty():
                        self._log("unaryUnion failed, trying iterative combine...")
                        if polys:
                            master_poly = polys[0]
                            for p in polys[1:]:
                                try:
                                    master_poly = master_poly.combine(p)
                                except: pass

                    if master_poly and not master_poly.isEmpty():
                        master_poly = master_poly.makeValid()
                        
                        if master_poly.isMultipart():
                            rings_lists = master_poly.asMultiPolygon()
                            for poly_rings in rings_lists:
                                for ring in poly_rings:
                                    if len(ring) >= 2:
                                        geom = QgsGeometry.fromPolylineXY(ring)
                                        f = QgsFeature(); f.setGeometry(geom); road_feats.append(f)
                        else:
                            poly_rings = master_poly.asPolygon()
                            for ring in poly_rings:
                                if len(ring) >= 2:
                                    geom = QgsGeometry.fromPolylineXY(ring)
                                    f = QgsFeature(); f.setGeometry(geom); road_feats.append(f)
                                    
                        if not road_feats:
                            # Fallback if asMultiPolygon() returned empty
                            road_bnd = master_poly.convertToType(QgsWkbTypes.LineGeometry, False)
                            if road_bnd and not road_bnd.isEmpty():
                                if road_bnd.isMultipart():
                                    for p in road_bnd.asGeometryCollection():
                                        f = QgsFeature(); f.setGeometry(QgsGeometry(p)); road_feats.append(f)
                                else:
                                    f = QgsFeature(); f.setGeometry(road_bnd); road_feats.append(f)
                else:
                    # No dissolve: just buffer each road and extract boundary separately
                    for g in road_lines:
                        try:
                            rb = g.buffer(half, 8).convertToType(QgsWkbTypes.LineGeometry, False)
                            f = QgsFeature(); f.setGeometry(rb); road_feats.append(f)
                        except: continue

            except Exception as e:
                self._log(f"Merge Error: {str(e)}")

            # --- FALLBACK (Always show something) ---
            if not road_feats:
                self._log("🔄 Fallback: Adding individual segments.")
                for g in road_lines:
                    try:
                        rb = g.buffer(half, 5).convertToType(QgsWkbTypes.LineGeometry, False)
                        f = QgsFeature(); f.setGeometry(rb); road_feats.append(f)
                    except: continue

        self._create_layer("CAD_Roads", road_feats, "black", 0.6)
        self._create_layer("CAD_Buildings", bld_feats, "black", 0.4)
        self._log(f"✅ DONE! Roads: {len(road_feats)}, Buildings: {len(bld_feats)}")
        QMessageBox.information(self, "Success", f"Digitization Complete!\nRoads: {len(road_feats)}")
        self.btn_digitize.setEnabled(True); self.progress.setVisible(False)

    def _create_layer(self, name, features, color, width):
        if not features: return
        l = QgsVectorLayer("LineString?crs=EPSG:3857", name, "memory")
        pr = l.dataProvider(); pr.addFeatures(features); l.updateExtents()
        sym = QgsLineSymbol.createSimple({'color': color, 'width': str(width), 'joinstyle': 'round', 'capstyle': 'round'})
        l.setRenderer(QgsSingleSymbolRenderer(sym))
        QgsProject.instance().addMapLayer(l); l.triggerRepaint()

    def _log(self, msg): self.log.append(msg); self.log.ensureCursorVisible()
