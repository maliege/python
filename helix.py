import numpy as np
import matplotlib.pyplot as plt
from matplotlib.widgets import Slider, Button
import argparse


def parameters_from_dimensions(d_alt, d_ust, yukseklik, t_max):
    """Alt/üst çap ve yükseklikten doğrusal heliks parametrelerini üretir."""
    if t_max <= 0:
        raise ValueError("t_max 0'dan büyük olmalıdır.")
    if d_alt <= 0 or d_ust < 0:
        raise ValueError("Çap değerleri negatif olamaz ve alt çap pozitif olmalıdır.")
    if yukseklik <= 0:
        raise ValueError("Yükseklik 0'dan büyük olmalıdır.")

    R = d_alt / 2.0
    a = (d_alt - d_ust) / (2.0 * t_max)
    c = yukseklik / t_max
    return R, a, c


def dimensions_from_parameters(R, a, c, t_max):
    """Mevcut parametrelerden alt/üst çap ve yüksekliği hesaplar."""
    r_ust = max(0.0, R - a * t_max)
    d_alt = 2.0 * R
    d_ust = 2.0 * r_ust
    yukseklik = c * t_max
    return d_alt, d_ust, yukseklik


def exponential_k_from_diameters(d_alt, d_ust, t_max):
    """Üstel heliks için hedef üst çapa ulaşacak k değerini hesaplar."""
    if t_max <= 0:
        raise ValueError("t_max 0'dan büyük olmalıdır.")
    if d_alt <= 0:
        raise ValueError("d_alt 0'dan büyük olmalıdır.")
    if d_ust <= 0:
        raise ValueError("Üstel model için d_ust 0'dan büyük olmalıdır.")
    if d_ust > d_alt:
        raise ValueError("d_ust, d_alt değerinden büyük olamaz.")

    return -np.log(d_ust / d_alt) / t_max


def compute_helices(t, R=10.0, a=0.15, k=0.05, b=2.0, c=0.5, t_max=50.0, pitch_mode='constant', pitch_factor=0.0):
    """
    pitch_mode: 'constant' (sabit pitch), 'linear' (doğrusal artış), 'exponential' (üstel artış)
    pitch_factor: pitch değişim oranı (0'dan bağımsız ise değişim yok)
    """
    if pitch_mode == 'constant' or abs(pitch_factor) < 1e-6:
        z_base = c * t
    elif pitch_mode == 'linear':
        z_base = c * (t + pitch_factor * t ** 2 / (2 * t_max))
    elif pitch_mode == 'exponential':
        if abs(pitch_factor) > 1e-6:
            z_base = (c * t_max / pitch_factor) * (np.exp(pitch_factor * t / t_max) - 1)
        else:
            z_base = c * t
    else:
        z_base = c * t

    # 1. Doğrusal Daralan Heliks (Konik)
    # r(t) = R - at (Sıfırın altına düşmemesi için clip kullanıldı)
    r_linear = np.maximum(0, R - a * t)
    x1 = r_linear * np.cos(b * t)
    y1 = r_linear * np.sin(b * t)
    z1 = z_base

    # 2. Üstel Daralan Heliks
    # r(t) = R * e^(-kt)
    r_exponential = R * np.exp(-k * t)
    x2 = r_exponential * np.cos(b * t)
    y2 = r_exponential * np.sin(b * t)
    z2 = z_base

    return x1, y1, z1, x2, y2, z2


def set_3d_limits(ax, x, y, z):
    # Sabit skalalar: X:40 (-20 ile 20), Y:40 (-20 ile 20), Z:120 (0 ile 120)
    ax.set_xlim(-20, 20)
    ax.set_ylim(-20, 20)
    ax.set_zlim(0, 120)


def draw_helices(t_max=50.0, points=1000, R=10.0, a=0.15, k=0.05, b=2.0, c=0.5, ortho=False, pitch_mode='constant', pitch_factor=0.0):
    # Parametreler
    t = np.linspace(0, t_max, points)  # Zaman/Adım parametresi
    x1, y1, z1, x2, y2, z2 = compute_helices(t, R=R, a=a, k=k, b=b, c=c, t_max=t_max, pitch_mode=pitch_mode, pitch_factor=pitch_factor)

    # Görselleştirme
    fig = plt.figure(figsize=(14, 6))

    # Sol Grafik: Doğrusal Daralma
    ax1 = fig.add_subplot(121, projection='3d')
    ax1.plot(x1, y1, z1, label='Doğrusal Daralma (Konik)', color='teal', lw=2)
    ax1.set_title("Doğrusal Daralan Heliks")
    set_3d_limits(ax1, x1, y1, z1)
    if ortho:
        ax1.set_proj_type('ortho')
    ax1.legend()

    # Sağ Grafik: Üstel Daralma
    ax2 = fig.add_subplot(122, projection='3d')
    ax2.plot(x2, y2, z2, label='Üstel Daralma', color='crimson', lw=2)
    ax2.set_title("Üstel Daralan Heliks")
    set_3d_limits(ax2, x2, y2, z2)
    if ortho:
        ax2.set_proj_type('ortho')
    ax2.legend()

    d_alt, d_ust, yukseklik = dimensions_from_parameters(R, a, c, t_max)
    fig.suptitle(
        f"Alt çap={d_alt:.2f}, Üst çap={d_ust:.2f}, Yükseklik={yukseklik:.2f}",
        fontsize=11,
    )

    plt.tight_layout(rect=[0, 0, 1, 0.95])
    plt.show()


def draw_helices_interactive(t_max=50.0, points=1000, R=10.0, a=0.15, k=0.05, b=2.0, c=0.5, pitch_mode='linear', pitch_factor=0.0):
    d_alt_init, d_ust_init, yukseklik_init = dimensions_from_parameters(R, a, c, t_max)
    if d_ust_init > 0:
        k = exponential_k_from_diameters(d_alt_init, d_ust_init, t_max)
    t = np.linspace(0, t_max, points)
    x1, y1, z1, x2, y2, z2 = compute_helices(t, R=R, a=a, k=k, b=b, c=c, t_max=t_max, pitch_mode=pitch_mode, pitch_factor=pitch_factor)

    fig = plt.figure(figsize=(14, 8))
    ax1 = fig.add_subplot(121, projection='3d')
    ax2 = fig.add_subplot(122, projection='3d')
    fig.subplots_adjust(bottom=0.44)

    line1, = ax1.plot(x1, y1, z1, label='Doğrusal Daralma (Konik)', color='teal', lw=2)
    line2, = ax2.plot(x2, y2, z2, label='Üstel Daralma', color='crimson', lw=2)

    ax1.set_title("Doğrusal Daralan Heliks")
    ax2.set_title("Üstel Daralan Heliks")
    set_3d_limits(ax1, x1, y1, z1)
    set_3d_limits(ax2, x2, y2, z2)
    ax1.legend()
    ax2.legend()

    slider_color = 'lightgoldenrodyellow'
    ax_tmax = fig.add_axes([0.12, 0.35, 0.76, 0.025], facecolor=slider_color)
    ax_d_alt = fig.add_axes([0.12, 0.31, 0.76, 0.025], facecolor=slider_color)
    ax_d_ust = fig.add_axes([0.12, 0.27, 0.76, 0.025], facecolor=slider_color)
    ax_h = fig.add_axes([0.12, 0.23, 0.76, 0.025], facecolor=slider_color)
    ax_b = fig.add_axes([0.12, 0.19, 0.76, 0.025], facecolor=slider_color)
    ax_pitch = fig.add_axes([0.12, 0.11, 0.76, 0.025], facecolor=slider_color)

    s_tmax = Slider(ax_tmax, 't_max', 10.0, 200.0, valinit=t_max)
    s_d_alt = Slider(ax_d_alt, 'D_alt', 1.0, 60.0, valinit=d_alt_init)
    s_d_ust = Slider(ax_d_ust, 'D_ust', 0.1, 60.0, valinit=max(0.1, d_ust_init))
    s_h = Slider(ax_h, 'Yukseklik', 1.0, 300.0, valinit=yukseklik_init)
    s_b = Slider(ax_b, 'b', 0.1, 10.0, valinit=b)
    s_pitch = Slider(ax_pitch, 'Pitch oranı', -2.0, 2.0, valinit=pitch_factor)

    info_text = fig.text(0.12, 0.07, '', fontsize=10)
    pitch_mode_text = fig.text(0.12, 0.04, f'Pitch modu: {pitch_mode}', fontsize=9, style='italic')

    def refresh_info(R_local, a_local, c_local, d_alt_local, d_ust_local, h_local, k_local, pitch_factor_local):
        info_text.set_text(
            (
                f"R={R_local:.3f}, a={a_local:.3f}, c={c_local:.3f}, k={k_local:.3f}, pitch={pitch_factor_local:.3f}  |  "
                f"Alt çap={d_alt_local:.2f}, Üst çap={d_ust_local:.2f}, Yükseklik={h_local:.2f}"
            )
        )

    def update(_):
        d_alt_local = s_d_alt.val
        d_ust_local = min(s_d_ust.val, d_alt_local)
        if d_ust_local != s_d_ust.val:
            s_d_ust.set_val(d_ust_local)
            return

        R_local, a_local, c_local = parameters_from_dimensions(
            d_alt_local,
            d_ust_local,
            s_h.val,
            s_tmax.val,
        )
        k_local = exponential_k_from_diameters(d_alt_local, d_ust_local, s_tmax.val)

        t_local = np.linspace(0, s_tmax.val, points)
        x1_u, y1_u, z1_u, x2_u, y2_u, z2_u = compute_helices(
            t_local,
            R=R_local,
            a=a_local,
            k=k_local,
            b=s_b.val,
            c=c_local,
            t_max=s_tmax.val,
            pitch_mode=pitch_mode,
            pitch_factor=s_pitch.val,
        )
        line1.set_data(x1_u, y1_u)
        line1.set_3d_properties(z1_u)
        line2.set_data(x2_u, y2_u)
        line2.set_3d_properties(z2_u)
        set_3d_limits(ax1, x1_u, y1_u, z1_u)
        set_3d_limits(ax2, x2_u, y2_u, z2_u)
        refresh_info(R_local, a_local, c_local, d_alt_local, d_ust_local, s_h.val, k_local, s_pitch.val)
        fig.canvas.draw_idle()

    s_tmax.on_changed(update)
    s_d_alt.on_changed(update)
    s_d_ust.on_changed(update)
    s_h.on_changed(update)
    s_b.on_changed(update)
    s_pitch.on_changed(update)

    reset_ax = fig.add_axes([0.78, 0.06, 0.10, 0.04])
    reset_button = Button(reset_ax, 'Reset', color=slider_color, hovercolor='0.9')

    ortho_ax = fig.add_axes([0.67, 0.06, 0.10, 0.04])
    ortho_button = Button(ortho_ax, 'Perspektif', color='lightblue', hovercolor='0.9')
    ortho_state = [False]

    def reset(_):
        s_tmax.reset()
        s_d_alt.reset()
        s_d_ust.reset()
        s_h.reset()
        s_b.reset()
        s_pitch.reset()

    def toggle_ortho(_):
        ortho_state[0] = not ortho_state[0]
        if ortho_state[0]:
            ax1.set_proj_type('ortho')
            ax2.set_proj_type('ortho')
            ortho_button.label.set_text('Ortografik')
        else:
            ax1.set_proj_type('persp')
            ax2.set_proj_type('persp')
            ortho_button.label.set_text('Perspektif')
        fig.canvas.draw_idle()

    reset_button.on_clicked(reset)
    ortho_button.on_clicked(toggle_ortho)
    update(None)
    plt.show()


def parse_args():
    parser = argparse.ArgumentParser(description="Helix parametrelerini değiştirerek çizim yapar.")
    parser.add_argument("--t-max", type=float, default=50.0, help="Maksimum zaman/adım (varsayılan: 50)")
    parser.add_argument("--points", type=int, default=1000, help="Nokta sayısı (varsayılan: 1000)")
    parser.add_argument("--R", type=float, default=10.0, help="Başlangıç yarıçapı (varsayılan: 10)")
    parser.add_argument("--a", type=float, default=0.15, help="Doğrusal daralma katsayısı (varsayılan: 0.15)")
    parser.add_argument("--k", type=float, default=0.05, help="Üstel daralma katsayısı (varsayılan: 0.05)")
    parser.add_argument("--b", type=float, default=2.0, help="Dönüş hızı (varsayılan: 2.0)")
    parser.add_argument("--c", type=float, default=0.5, help="Yükselme hızı (varsayılan: 0.5)")
    parser.add_argument("--d-alt", type=float, default=None, help="Alt çap (R/a/c yerine kullanılabilir)")
    parser.add_argument("--d-ust", type=float, default=None, help="Üst çap (R/a/c yerine kullanılabilir)")
    parser.add_argument("--height", type=float, default=None, help="Yükseklik (R/a/c yerine kullanılabilir)")
    parser.add_argument(
        "--match-exp-upper",
        action="store_true",
        help="Üstel heliksin üst çapını --d-ust ile aynı yapacak k değerini otomatik hesaplar",
    )
    parser.add_argument(
        "--ortho",
        action="store_true",
        help="Ortografik projeksiyon kullan (perspektif yerine)",
    )
    parser.add_argument(
        "--pitch-mode",
        type=str,
        choices=['constant', 'linear', 'exponential'],
        default='constant',
        help="Tur yüksekliği değişim modu (varsayılan: constant)",
    )
    parser.add_argument(
        "--pitch-factor",
        type=float,
        default=0.0,
        help="Pitch değişim oranı (varsayılan: 0)",
    )
    parser.add_argument("--static", action="store_true", help="Slider arayüzü olmadan tek seferlik çizim yapar")
    args = parser.parse_args()

    if args.points < 2:
        parser.error("--points en az 2 olmalıdır.")
    if args.t_max <= 0:
        parser.error("--t-max 0'dan büyük olmalıdır.")

    dim_args = [args.d_alt, args.d_ust, args.height]
    dim_provided = [v is not None for v in dim_args]
    if any(dim_provided) and not all(dim_provided):
        parser.error("--d-alt, --d-ust ve --height birlikte verilmelidir.")
    if args.d_alt is not None:
        if args.d_alt <= 0:
            parser.error("--d-alt 0'dan büyük olmalıdır.")
        if args.d_ust < 0:
            parser.error("--d-ust negatif olamaz.")
        if args.d_ust > args.d_alt:
            parser.error("--d-ust, --d-alt değerinden büyük olamaz.")
        if args.height <= 0:
            parser.error("--height 0'dan büyük olmalıdır.")
    if args.match_exp_upper and args.d_alt is None:
        parser.error("--match-exp-upper kullanımı için --d-alt, --d-ust ve --height birlikte verilmelidir.")

    return args

if __name__ == "__main__":
    cli_args = parse_args()
    R, a, c, k = cli_args.R, cli_args.a, cli_args.c, cli_args.k
    if cli_args.d_alt is not None:
        R, a, c = parameters_from_dimensions(
            cli_args.d_alt,
            cli_args.d_ust,
            cli_args.height,
            cli_args.t_max,
        )
        if cli_args.match_exp_upper and cli_args.d_ust > 0:
            k = exponential_k_from_diameters(cli_args.d_alt, cli_args.d_ust, cli_args.t_max)

    if cli_args.static:
        draw_helices(
            t_max=cli_args.t_max,
            points=cli_args.points,
            R=R,
            a=a,
            k=k,
            b=cli_args.b,
            c=c,
            ortho=cli_args.ortho,
            pitch_mode=cli_args.pitch_mode,
            pitch_factor=cli_args.pitch_factor,
        )
    else:
        draw_helices_interactive(
            t_max=cli_args.t_max,
            points=cli_args.points,
            R=R,
            a=a,
            k=k,
            b=cli_args.b,
            c=c,
            pitch_mode='linear',
            pitch_factor=cli_args.pitch_factor,
        )