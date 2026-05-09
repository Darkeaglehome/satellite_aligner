"""
QGIS Satellite Aligner - Kurulum scripti
Bu script eklentiyi QGIS plugins klasörüne kopyalar ve OpenCV kurar.
"""
import os, sys, shutil, subprocess

PLUGIN_NAME = "satellite_aligner"
SRC = os.path.dirname(os.path.abspath(__file__))

# QGIS plugins klasörünü bul
APPDATA = os.environ.get("APPDATA", "")
QGIS_PROFILES = os.path.join(APPDATA, "QGIS", "QGIS3", "profiles")

target = None
if os.path.isdir(QGIS_PROFILES):
    for profile in os.listdir(QGIS_PROFILES):
        candidate = os.path.join(QGIS_PROFILES, profile, "python", "plugins", PLUGIN_NAME)
        target = candidate
        break

if not target:
    print("QGIS profil klasörü bulunamadı.")
    print(f"Lütfen {SRC} klasörünü QGIS plugins klasörüne manuel kopyalayın.")
    sys.exit(1)

# Kopyala
print(f"Hedef: {target}")
if os.path.exists(target):
    shutil.rmtree(target)
shutil.copytree(SRC, target)
print(f"✅ Eklenti kopyalandı: {target}")

# OpenCV kur
print("\nOpenCV kuruluyor...")
try:
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "opencv-python", "pillow"],
        check=True
    )
    print("✅ OpenCV kuruldu")
except Exception as e:
    print(f"⚠ OpenCV kurulamadı: {e}")
    print("Manuel olarak şu komutu çalıştırın:")
    print("  pip install opencv-python pillow")

print("\n🚀 QGIS'i yeniden başlatın ve")
print("   Eklentiler > Eklentileri Yönet > Satellite Aligner'ı etkinleştirin.")
