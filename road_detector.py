# -*- coding: utf-8 -*-
"""
Automatic road width detection using OpenCV image processing.
Measures road pixel width from satellite imagery via cross-section analysis.
"""

import numpy as np
import math

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False


class RoadWidthDetector:
    """
    Detects road width from satellite imagery.
    Performs cross-section profile analysis at given points.
    """

    def __init__(self):
        self.last_width_pixels = None
        self.last_width_meters = None
        self.debug_image = None

    def is_available(self):
        return CV2_AVAILABLE

    def analyze_road_at_point(self, image_array, point_x, point_y,
                               search_radius=60, angle_deg=0):
        """
        Measure road width at the given pixel coordinate.

        Args:
            image_array: numpy array (BGR or RGB)
            point_x, point_y: pixel coordinates in the image
            search_radius: analysis radius in pixels
            angle_deg: road direction angle (degrees)

        Returns:
            dict: width_pixels, confidence, road_color, profile
        """
        if not CV2_AVAILABLE:
            return None

        h, w = image_array.shape[:2]

        # Convert to BGR if needed
        if image_array.shape[2] == 4:
            img = cv2.cvtColor(image_array, cv2.COLOR_RGBA2BGR)
        else:
            img = image_array.copy()

        # Extract ROI
        x1 = max(0, point_x - search_radius)
        y1 = max(0, point_y - search_radius)
        x2 = min(w, point_x + search_radius)
        y2 = min(h, point_y + search_radius)
        roi = img[y1:y2, x1:x2]

        if roi.size == 0:
            return None

        # Road detection: grayscale + blur + edge detection
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)

        # Draw perpendicular profile across road
        cx = point_x - x1
        cy = point_y - y1

        angle_rad = math.radians(angle_deg + 90)  # perpendicular to road
        dx = math.cos(angle_rad)
        dy = math.sin(angle_rad)

        profile = []
        positions = []
        for i in range(-search_radius, search_radius):
            px = int(cx + dx * i)
            py = int(cy + dy * i)
            if 0 <= px < roi.shape[1] and 0 <= py < roi.shape[0]:
                profile.append(int(gray[py, px]))
                positions.append(i)

        if len(profile) < 10:
            return None

        profile_arr = np.array(profile, dtype=np.float32)
        width_pixels, confidence = self._detect_width_from_profile(
            profile_arr, positions
        )

        # Debug visualization
        debug = roi.copy()
        cv2.circle(debug, (cx, cy), 4, (0, 255, 0), -1)
        self.debug_image = debug

        # Average road color
        road_color = self._get_road_color(roi, cx, cy, width_pixels // 2)

        return {
            "width_pixels": width_pixels,
            "confidence": confidence,
            "road_color": road_color,
            "profile": list(zip(positions, [int(p) for p in profile])),
            "angle_deg": angle_deg
        }

    def _detect_width_from_profile(self, profile, positions):
        """
        Detect road width from intensity profile.
        Roads appear as homogeneous (low variance) regions.
        """
        if len(profile) < 10:
            return 0, 0.0

        p_min = profile.min()
        p_max = profile.max()
        if p_max - p_min < 10:
            return 0, 0.0

        norm = (profile - p_min) / (p_max - p_min)

        # Compute local variance - low variance = road surface
        window = 5
        local_var = np.array([
            np.var(norm[max(0, i - window):i + window])
            for i in range(len(norm))
        ])

        threshold = np.percentile(local_var, 30)
        road_mask = local_var < threshold

        # Find the longest contiguous road segment
        best_start, best_end, best_len = 0, 0, 0
        curr_start, curr_len = 0, 0
        in_road = False

        for i, is_road in enumerate(road_mask):
            if is_road:
                if not in_road:
                    curr_start = i
                    in_road = True
                curr_len += 1
                if curr_len > best_len:
                    best_len = curr_len
                    best_start = curr_start
                    best_end = i
            else:
                in_road = False
                curr_len = 0

        if best_len < 4:
            return 0, 0.0

        width_pixels = abs(positions[best_end] - positions[best_start])
        confidence = min(1.0, best_len / 20.0)

        return max(4, width_pixels), round(confidence, 2)

    def _get_road_color(self, roi, cx, cy, half_width):
        """Return average color of the road region."""
        hw = max(2, half_width)
        x1 = max(0, cx - hw)
        x2 = min(roi.shape[1], cx + hw)
        y1 = max(0, cy - 3)
        y2 = min(roi.shape[0], cy + 3)
        patch = roi[y1:y2, x1:x2]
        if patch.size == 0:
            return (128, 128, 128)
        mean = patch.mean(axis=(0, 1))
        return tuple(int(v) for v in mean[:3])

    def detect_from_qgis_canvas(self, iface, map_point, road_angle_deg=0):
        """
        Capture the QGIS map canvas and measure road width at a point.

        Args:
            iface: QGIS iface object
            map_point: QgsPointXY - map coordinate
            road_angle_deg: road direction angle (degrees)

        Returns:
            dict: measurement results including width in meters
        """
        if not CV2_AVAILABLE:
            return {"error": "OpenCV not installed"}

        canvas = iface.mapCanvas()

        # Capture canvas as image
        from qgis.PyQt.QtGui import QImage, QPainter

        img = QImage(canvas.size(), QImage.Format_ARGB32)
        painter = QPainter(img)
        canvas.render(painter)
        painter.end()

        # QImage -> numpy array
        img = img.convertToFormat(QImage.Format_RGBA8888)
        ptr = img.bits()
        ptr.setsize(img.byteCount())
        arr = np.frombuffer(ptr, dtype=np.uint8).reshape(
            img.height(), img.width(), 4
        ).copy()

        # Convert map coordinate to pixel coordinate
        transform = canvas.getCoordinateTransform()
        screen_point = transform.transform(map_point)
        px = int(screen_point.x())
        py = int(screen_point.y())

        # Perform measurement
        result = self.analyze_road_at_point(arr, px, py,
                                             angle_deg=road_angle_deg)
        if result is None:
            return {"error": "Measurement failed"}

        # Convert pixels to meters
        scale = canvas.scale()
        dpi = 96
        meter_per_pixel = (scale * 0.0254) / dpi
        width_m = result["width_pixels"] * meter_per_pixel

        result["width_meters"] = round(width_m, 1)
        result["map_scale"] = scale
        result["pixel_x"] = px
        result["pixel_y"] = py

        self.last_width_pixels = result["width_pixels"]
        self.last_width_meters = width_m

        return result

    def batch_detect_road_layer(self, iface, road_layer,
                                  sample_count=10, road_angle_field=None):
        """
        Automatically measure road width at sample points along a road layer.

        Args:
            road_layer: QgsVectorLayer
            sample_count: number of features to sample
            road_angle_field: optional field name containing angle info

        Returns:
            list of dicts: measurement results per segment
        """
        results = []
        features = list(road_layer.getFeatures())

        step = max(1, len(features) // sample_count)
        sampled = features[::step][:sample_count]

        for feat in sampled:
            geom = feat.geometry()
            if geom is None or geom.isEmpty():
                continue

            centroid = geom.centroid().asPoint()

            # Calculate road angle from geometry
            angle = 0.0
            if road_angle_field and feat.fields().indexOf(road_angle_field) >= 0:
                angle = float(feat[road_angle_field] or 0)
            else:
                angle = self._calc_geometry_angle(geom)

            res = self.detect_from_qgis_canvas(iface, centroid, angle)
            if "error" not in res:
                res["feature_id"] = feat.id()
                results.append(res)

        return results

    def _calc_geometry_angle(self, geom):
        """Calculate the general direction angle of a line geometry."""
        try:
            line = geom.asPolyline()
            if not line or len(line) < 2:
                mline = geom.asMultiPolyline()
                if mline and len(mline[0]) >= 2:
                    line = mline[0]
                else:
                    return 0.0
            p1 = line[0]
            p2 = line[-1]
            dx = p2.x() - p1.x()
            dy = p2.y() - p1.y()
            return math.degrees(math.atan2(dy, dx))
        except Exception:
            return 0.0
