# QGIS OSM to CAD Digitizer (Seamless Master) 🚀

![QGIS Plugin](icon.png)

**QGIS OSM to CAD Digitizer** is a powerful QGIS plugin designed to automate the extraction, processing, and visualization of city road networks and buildings. By combining OpenStreetMap (OSM) data with OpenCV-based computer vision for satellite imagery analysis, this plugin generates high-performance, seamless, and CAD-ready vector geometries.

---

## 🇹🇷 Türkçe (Turkish)

### Özellikler
- **Otomatik Genişlik Tespiti (OpenCV):** Uydu görüntülerini tarayarak yolların gerçek genişliklerini piksel analizi ile tespit eder.
- **Kusursuz (Seamless) Geometri Birleştirme:** Yollara atanan buffer (tampon) bölgelerini topolojik hatalara mahal vermeden (`makeValid` ve `unaryUnion` kullanarak) tek bir bütüne çevirir. Kavşak içlerindeki karmaşık çizgileri silerek, yolları CAD programlarına aktarılmaya hazır, tek parça ve temiz bir ağ olarak çizer.
- **OSM Entegrasyonu:** Ekranda görünen çalışma alanını algılar ve Overpass API aracılığıyla saniyeler içinde bina ve yol verilerini indirir.
- **Dinamik Geri Dönüş (Fallback) Algoritması:** Karmaşık geometrilerde veya GEOS motorunun çöktüğü durumlarda, iteratif (döngüsel) birleştirme kullanarak hatasız çizim garantisi sunar.

### Kurulum
1. `satellite_aligner` klasörünü QGIS eklentiler dizinine (`~/.local/share/QGIS/QGIS3/profiles/default/python/plugins` veya Windows'ta `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins`) kopyalayın.
2. QGIS'i açın, `Eklentileri Yönet ve Kur` menüsünden eklentiyi aktifleştirin.
3. OpenCV kütüphanesinin (`cv2`) Python ortamınızda kurulu olduğundan emin olun.

---

## 🇬🇧 English

### Features
- **Automated Width Detection (OpenCV):** Scans satellite imagery and detects the real-world widths of roads using pixel gradient analysis.
- **Seamless Geometry Dissolve:** Generates seamless and fully dissolved road boundaries. By resolving topological errors via `makeValid` and recursive combining algorithms, it eliminates internal junction lines to produce CAD-ready clean networks.
- **OSM Integration:** Automatically captures the current map canvas extent and fetches corresponding buildings and highway networks via the Overpass API in seconds.
- **Dynamic Fallback Engine:** Features a robust error-handling geometry engine. If the standard GEOS `unaryUnion` fails on complex multipolygons, the iterative `combine` method guarantees complete and whole polygons.

### Installation
1. Copy the `satellite_aligner` folder to your QGIS plugins directory (`~/.local/share/QGIS/QGIS3/profiles/default/python/plugins` or `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins` on Windows).
2. Open QGIS and enable the plugin via `Manage and Install Plugins`.
3. Ensure that the OpenCV library (`cv2`) is installed in your QGIS Python environment.

---
**Disclaimer / Uyarı:** This tool relies on external API (Overpass) stability and clear satellite imagery for computer vision operations.
