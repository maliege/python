"""
Autodesk Fusion 360 - Heliks Çizici
====================================
Bu script'i Fusion 360'ın Script & Add-Ins (Shift+S) menüsünden çalıştırın.

İki farklı heliks türü oluşturur:
  1. Doğrusal Daralan (Konik) Heliks  -> Ayrı bir sketch üzerine
  2. Üstel Daralan Heliks              -> Ayrı bir sketch üzerine

Parametreler:
  D_ALT      : Alt (başlangıç) çap (mm)
  D_UST      : Üst (bitiş) çap (mm)
  YUKSEKLIK  : Taban pitch ile toplam yükseklik (mm)
  DONME      : Toplam dönme sayısı (tur)
  POINTS     : Eğri üzerindeki nokta sayısı (kalite)
  PITCH_MODE : 'constant' | 'linear' | 'exponential'
  PITCH_FACTOR: Pitch değişim oranı (pozitif: üste doğru artar, negatif: azalır)
"""

import adsk.core
import adsk.fusion
import math

# ── Kullanıcı Parametreleri ──────────────────────────────────────────────────
D_ALT        =  14.0        # Alt çap (mm)
D_UST        =   7.0        # Üst çap (mm)
YUKSEKLIK    = 120.0        # Baz (constant) durumda toplam yükseklik (mm)
DONME        =   5.0        # Dönme sayısı (tur)
POINTS       =  50          # Nokta sayısı (artırdıkça eğri daha pürüzsüz olur)
PITCH_MODE   = 'linear'     # 'constant' | 'linear' | 'exponential'
PITCH_FACTOR = -0.5         # Pozitif: pitch artar, negatif: pitch azalır
# ────────────────────────────────────────────────────────────────────────────


def _z_from_pitch_progress(t_norm, yukseklik, pitch_mode, pitch_factor):
    """
    t_norm: 0..1 aralığında normalize parametre.
    Not: Orijinal script ile aynı matematik korunur; linear/exponential modunda
    son Z değeri, factor'a göre baz yükseklikten farklı olabilir.
    """
    if pitch_mode == 'constant' or abs(pitch_factor) < 1e-9:
        return yukseklik * t_norm

    if pitch_mode == 'linear':
        return yukseklik * (t_norm + pitch_factor * (t_norm ** 2) / 2.0)

    if pitch_mode == 'exponential':
        return (yukseklik / pitch_factor) * (math.exp(pitch_factor * t_norm) - 1.0)

    return yukseklik * t_norm


def _compute_points_linear(d_alt, d_ust, yukseklik, donme, points, pitch_mode='constant', pitch_factor=0.0):
    """Doğrusal daralan heliks için (x, y, z) noktaları üretir (mm cinsinden)."""
    coords = []
    for i in range(points):
        t = i / (points - 1)                 # 0..1
        angle = 2 * math.pi * donme * t
        r = (d_alt / 2.0) * (1 - t) + (d_ust / 2.0) * t   # lineer interpolasyon
        x = r * math.cos(angle)
        y = r * math.sin(angle)
        z = _z_from_pitch_progress(t, yukseklik, pitch_mode, pitch_factor)
        coords.append((x, y, z))
    return coords


def _compute_points_exponential(d_alt, d_ust, yukseklik, donme, points, pitch_mode='constant', pitch_factor=0.0):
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
        z = _z_from_pitch_progress(t, yukseklik, pitch_mode, pitch_factor)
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

        coords_lin = _compute_points_linear(
            D_ALT,
            D_UST,
            YUKSEKLIK,
            DONME,
            POINTS,
            pitch_mode=PITCH_MODE,
            pitch_factor=PITCH_FACTOR,
        )
        _add_spline_to_sketch(sketch_lin, coords_lin)

        # ── Üstel Heliks ────────────────────────────────────────────────────
        sketch_exp = root.sketches.add(root.xYConstructionPlane)
        sketch_exp.name = "Heliks - Üstel Daralan"

        coords_exp = _compute_points_exponential(
            D_ALT,
            D_UST,
            YUKSEKLIK,
            DONME,
            POINTS,
            pitch_mode=PITCH_MODE,
            pitch_factor=PITCH_FACTOR,
        )
        _add_spline_to_sketch(sketch_exp, coords_exp)

        ui.messageBox(
            f"İki heliks başarıyla oluşturuldu!\n\n"
            f"  Alt çap       : {D_ALT} mm\n"
            f"  Üst çap       : {D_UST} mm\n"
            f"  Baz yükseklik : {YUKSEKLIK} mm\n"
            f"  Dönme         : {DONME} tur\n"
            f"  Nokta sayısı  : {POINTS}\n"
            f"  Pitch modu    : {PITCH_MODE}\n"
            f"  Pitch oranı   : {PITCH_FACTOR}"
        )

    except Exception as e:
        if ui:
            ui.messageBox(f"Hata: {str(e)}")
