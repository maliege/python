"""
Autodesk Fusion 360 - Heliks Çizici
====================================
Bu script'i Fusion 360'ın Script & Add-Ins (Shift+S) menüsünden çalıştırın.

İki farklı heliks türü oluşturur:
  1. Doğrusal Daralan (Konik) Heliks  -> Ayrı bir sketch üzerine
  2. Üstel Daralan Heliks              -> Ayrı bir sketch üzerine

Parametreler:
  D_ALT    : Alt (başlangıç) çap (mm)
  D_UST    : Üst (bitiş) çap (mm)
  YUKSEKLIK: Toplam yükseklik (mm)
  DONME    : Toplam dönme sayısı (tur)
  POINTS   : Eğri üzerindeki nokta sayısı (kalite)
"""

import adsk.core
import adsk.fusion
import math

# ── Kullanıcı Parametreleri ──────────────────────────────────────────────────
D_ALT     = 20.0    # Alt çap (mm)
D_UST     =  5.0    # Üst çap (mm)
YUKSEKLIK = 25.0    # Yükseklik (mm)
DONME     =  5.0    # Dönme sayısı (tur)
POINTS    = 200     # Nokta sayısı (artırdıkça eğri daha pürüzsüz olur)
# ────────────────────────────────────────────────────────────────────────────


def _compute_points_linear(d_alt, d_ust, yukseklik, donme, points):
    """Doğrusal daralan heliks için (x, y, z) noktaları üretir (mm cinsinden)."""
    coords = []
    for i in range(points):
        t = i / (points - 1)                 # 0..1
        angle = 2 * math.pi * donme * t
        r = (d_alt / 2.0) * (1 - t) + (d_ust / 2.0) * t   # lineer interpolasyon
        x = r * math.cos(angle)
        y = r * math.sin(angle)
        z = yukseklik * t
        coords.append((x, y, z))
    return coords


def _compute_points_exponential(d_alt, d_ust, yukseklik, donme, points):
    """Üstel daralan heliks için (x, y, z) noktaları üretir (mm cinsinden)."""
    if d_ust <= 0:
        d_ust = 0.01   # sıfıra bölmeyi önle
    k = math.log(d_alt / d_ust)              # e^(-k) * d_alt/2 = d_ust/2 olacak şekilde
    coords = []
    for i in range(points):
        t = i / (points - 1)
        angle = 2 * math.pi * donme * t
        r = (d_alt / 2.0) * math.exp(-k * t)
        x = r * math.cos(angle)
        y = r * math.sin(angle)
        z = yukseklik * t
        coords.append((x, y, z))
    return coords


def _mm_to_cm(val):
    """Fusion 360 iç birimi cm'dir; mm → cm dönüşümü."""
    return val / 10.0


def _add_spline_to_sketch(sketch, coords_mm):
    """
    Verilen (x, y, z) koordinat listesinden (mm) Fusion sketch'ine
    fitted spline ekler ve oluşan SketchFittedSpline nesnesini döner.
    """
    points = adsk.core.ObjectCollection.create()
    for x, y, z in coords_mm:
        pt = adsk.core.Point3D.create(
            _mm_to_cm(x),
            _mm_to_cm(y),
            _mm_to_cm(z),
        )
        points.add(pt)

    spline = sketch.sketchCurves.sketchFittedSplines.add(points)
    return spline


def run(context):
    ui = None
    try:
        app    = adsk.core.Application.get()
        ui     = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)

        if not design:
            ui.messageBox("Lütfen önce bir Fusion 360 tasarımı açın.")
            return

        root = design.rootComponent

        # ── Doğrusal Heliks ─────────────────────────────────────────────────
        sketch_lin = root.sketches.add(root.xYConstructionPlane)
        sketch_lin.name = "Heliks - Doğrusal Daralan"

        coords_lin = _compute_points_linear(D_ALT, D_UST, YUKSEKLIK, DONME, POINTS)
        _add_spline_to_sketch(sketch_lin, coords_lin)

        # ── Üstel Heliks ────────────────────────────────────────────────────
        sketch_exp = root.sketches.add(root.xYConstructionPlane)
        sketch_exp.name = "Heliks - Üstel Daralan"

        coords_exp = _compute_points_exponential(D_ALT, D_UST, YUKSEKLIK, DONME, POINTS)
        _add_spline_to_sketch(sketch_exp, coords_exp)

        ui.messageBox(
            f"İki heliks başarıyla oluşturuldu!\n\n"
            f"  Alt çap   : {D_ALT} mm\n"
            f"  Üst çap   : {D_UST} mm\n"
            f"  Yükseklik : {YUKSEKLIK} mm\n"
            f"  Dönme     : {DONME} tur\n"
            f"  Nokta sayısı: {POINTS}"
        )

    except Exception as e:
        if ui:
            ui.messageBox(f"Hata: {str(e)}")
