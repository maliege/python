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
HELIX_TYPE   = 'linear'     # 'linear' | 'exponential'
# ────────────────────────────────────────────────────────────────────────────

_CMD_ID = 'helixDialogCommand'
_handlers = []


class _HelixCommandExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        app = adsk.core.Application.get()
        ui = app.userInterface

        try:
            design = adsk.fusion.Design.cast(app.activeProduct)
            if not design:
                ui.messageBox('Lütfen önce bir Fusion 360 tasarımı açın.')
                return

            inputs = args.command.commandInputs

            plane_in = adsk.core.SelectionCommandInput.cast(inputs.itemById('plane'))
            if plane_in.selectionCount < 1:
                ui.messageBox('Lütfen bir düzlem veya planar yüz seçin.')
                return

            d_alt = adsk.core.ValueCommandInput.cast(inputs.itemById('dAlt')).value * 10.0
            d_ust = adsk.core.ValueCommandInput.cast(inputs.itemById('dUst')).value * 10.0
            yukseklik = adsk.core.ValueCommandInput.cast(inputs.itemById('yukseklik')).value * 10.0
            donme = adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById('donme')).value
            points = adsk.core.IntegerSpinnerCommandInput.cast(inputs.itemById('points')).value
            pitch_factor = adsk.core.FloatSpinnerCommandInput.cast(inputs.itemById('pitchFactor')).value

            helix_type = adsk.core.DropDownCommandInput.cast(inputs.itemById('helixType')).selectedItem.name
            pitch_mode = adsk.core.DropDownCommandInput.cast(inputs.itemById('pitchMode')).selectedItem.name

            if d_alt <= 0 or d_ust <= 0:
                ui.messageBox("Alt ve üst çap değerleri 0'dan büyük olmalıdır.")
                return

            if yukseklik <= 0:
                ui.messageBox("Yükseklik 0'dan büyük olmalıdır.")
                return

            if points < 2:
                ui.messageBox('Nokta sayısı en az 2 olmalıdır.')
                return

            root = design.rootComponent
            target_plane = plane_in.selection(0).entity
            sketch = root.sketches.add(target_plane)

            if helix_type == 'linear':
                sketch.name = 'Heliks - Doğrusal Daralan'
                coords = _compute_points_linear(
                    d_alt,
                    d_ust,
                    yukseklik,
                    donme,
                    points,
                    pitch_mode=pitch_mode,
                    pitch_factor=pitch_factor,
                )
            else:
                sketch.name = 'Heliks - Üstel Daralan'
                coords = _compute_points_exponential(
                    d_alt,
                    d_ust,
                    yukseklik,
                    donme,
                    points,
                    pitch_mode=pitch_mode,
                    pitch_factor=pitch_factor,
                )

            _add_spline_to_sketch(sketch, coords)

            ui.messageBox(
                f"Heliks başarıyla oluşturuldu!\n\n"
                f"  Heliks tipi   : {helix_type}\n"
                f"  Alt çap       : {d_alt} mm\n"
                f"  Üst çap       : {d_ust} mm\n"
                f"  Baz yükseklik : {yukseklik} mm\n"
                f"  Dönme         : {donme} tur\n"
                f"  Nokta sayısı  : {points}\n"
                f"  Pitch modu    : {pitch_mode}\n"
                f"  Pitch oranı   : {pitch_factor}"
            )

        except Exception as e:
            ui.messageBox(f'Hata: {str(e)}')


class _HelixCommandDestroyHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        adsk.terminate()


class _HelixCommandCreatedHandler(adsk.core.CommandCreatedEventHandler):
    def __init__(self):
        super().__init__()

    def notify(self, args):
        app = adsk.core.Application.get()
        ui = app.userInterface

        try:
            design = adsk.fusion.Design.cast(app.activeProduct)
            if not design:
                ui.messageBox('Lütfen önce bir Fusion 360 tasarımı açın.')
                return

            cmd = args.command
            inputs = cmd.commandInputs

            plane_in = inputs.addSelectionInput('plane', 'Plane', 'Düzlem veya planar yüz seçin')
            plane_in.addSelectionFilter('ConstructionPlanes')
            plane_in.addSelectionFilter('PlanarFaces')
            plane_in.setSelectionLimits(1, 1)
            plane_in.addSelection(design.rootComponent.xYConstructionPlane)

            inputs.addValueInput('dAlt', 'Alt çap', 'mm', adsk.core.ValueInput.createByString(f'{D_ALT} mm'))
            inputs.addValueInput('dUst', 'Üst çap', 'mm', adsk.core.ValueInput.createByString(f'{D_UST} mm'))
            inputs.addValueInput('yukseklik', 'Yükseklik', 'mm', adsk.core.ValueInput.createByString(f'{YUKSEKLIK} mm'))

            inputs.addFloatSpinnerCommandInput('donme', 'Revolutions', '', 0.01, 10000.0, 0.1, DONME)
            inputs.addIntegerSpinnerCommandInput('points', 'Resolution', 2, 5000, 1, POINTS)

            pitch_mode_dd = inputs.addDropDownCommandInput(
                'pitchMode',
                'Pitch mode',
                adsk.core.DropDownStyles.TextListDropDownStyle,
            )
            pitch_mode_items = pitch_mode_dd.listItems
            pitch_mode_items.add('constant', PITCH_MODE == 'constant')
            pitch_mode_items.add('linear', PITCH_MODE == 'linear')
            pitch_mode_items.add('exponential', PITCH_MODE == 'exponential')

            inputs.addFloatSpinnerCommandInput('pitchFactor', 'Pitch factor', '', -100.0, 100.0, 0.05, PITCH_FACTOR)

            helix_type_dd = inputs.addDropDownCommandInput(
                'helixType',
                'Helix type',
                adsk.core.DropDownStyles.TextListDropDownStyle,
            )
            helix_items = helix_type_dd.listItems
            helix_items.add('linear', HELIX_TYPE == 'linear')
            helix_items.add('exponential', HELIX_TYPE == 'exponential')

            on_execute = _HelixCommandExecuteHandler()
            cmd.execute.add(on_execute)
            _handlers.append(on_execute)

            on_destroy = _HelixCommandDestroyHandler()
            cmd.destroy.add(on_destroy)
            _handlers.append(on_destroy)

        except Exception as e:
            ui.messageBox(f'Hata: {str(e)}')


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
    app = adsk.core.Application.get()
    ui = None
    try:
        ui = app.userInterface
        design = adsk.fusion.Design.cast(app.activeProduct)

        if not design:
            ui.messageBox("Lütfen önce bir Fusion 360 tasarımı açın.")
            return

        cmd_def = ui.commandDefinitions.itemById(_CMD_ID)
        if cmd_def:
            cmd_def.deleteMe()

        cmd_def = ui.commandDefinitions.addButtonDefinition(
            _CMD_ID,
            'Helix',
            'Heliks parametrelerini girip çizim oluşturur.',
        )

        on_created = _HelixCommandCreatedHandler()
        cmd_def.commandCreated.add(on_created)
        _handlers.append(on_created)

        cmd_def.execute()
        adsk.autoTerminate(False)

    except Exception as e:
        if ui:
            ui.messageBox(f"Hata: {str(e)}")


def stop(context):
    app = adsk.core.Application.get()
    ui = app.userInterface if app else None
    try:
        if ui:
            cmd_def = ui.commandDefinitions.itemById(_CMD_ID)
            if cmd_def:
                cmd_def.deleteMe()
    except Exception:
        pass

    try:
        adsk.terminate()
    except Exception:
        pass

    try:
        _handlers.clear()
    except Exception:
        pass
