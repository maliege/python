"""
Korsmeyer-Peppas Doğrulama Scripti
====================================
Bilinen k ve n değerleriyle sentetik dissolüsyon verisi üretir,
hem doğrusal (log-log) hem de doğrusal olmayan regresyon ile
parametre tahmini yapar. Sonuçları, kendi uygulamanızı doğrulamak
için referans olarak kullanabilirsiniz.

Model: Mt/M∞ (%) = k * t^n
"""

import numpy as np
import pandas as pd
from scipy.optimize import curve_fit
from scipy import stats

# -------------------------------------------------------------------
# 1. MODEL
# -------------------------------------------------------------------
def kp_model(t, k, n):
    """Korsmeyer-Peppas: Mt/M∞ = k * t^n  (yüzde cinsinden)"""
    return k * np.power(t, n)


# -------------------------------------------------------------------
# 2. SENTETİK VERİ ÜRETİMİ
# -------------------------------------------------------------------
def generate_synthetic(k_true, n_true, t_points, noise_pct=2.0, seed=42):
    """
    k_true, n_true : gerçek parametreler
    t_points       : zaman noktaları (dakika)
    noise_pct      : gürültü düzeyi (% olarak; örn 2.0 → ±%2 gauss gürültü)
    """
    rng = np.random.default_rng(seed)
    Mt_clean = kp_model(t_points, k_true, n_true)
    # Heteroskedastik değil — sabit standart sapmalı gauss gürültü
    noise = rng.normal(0, noise_pct, size=len(t_points))
    Mt_noisy = Mt_clean + noise
    # Negatif değerleri kırpmayı tercih edebilirsiniz; biz korumayı tercih ediyoruz
    return Mt_noisy


# -------------------------------------------------------------------
# 3. FIT FONKSİYONLARI
# -------------------------------------------------------------------
def fit_loglog_linear(t, Mt):
    """
    Doğrusal regresyon: log(Mt) = log(k) + n*log(t)
    t=0 ve Mt<=0 noktalarını atar.
    """
    mask = (t > 0) & (Mt > 0)
    log_t = np.log(t[mask])
    log_Mt = np.log(Mt[mask])
    res = stats.linregress(log_t, log_Mt)
    n = res.slope
    k = np.exp(res.intercept)
    return {
        "method": "log-log linear",
        "k": k,
        "n": n,
        "R2": res.rvalue ** 2,
        "n_stderr": res.stderr,
        "n_points_used": int(mask.sum()),
    }


def fit_nonlinear(t, Mt, p0=(10.0, 0.5)):
    """
    Doğrusal olmayan en küçük kareler — orijinal denklemde.
    t=0 noktasını da kullanabilir (k * 0^n = 0).
    """
    popt, pcov = curve_fit(kp_model, t, Mt, p0=p0, maxfev=10000)
    k, n = popt
    residuals = Mt - kp_model(t, *popt)
    ss_res = np.sum(residuals ** 2)
    ss_tot = np.sum((Mt - np.mean(Mt)) ** 2)
    r2 = 1 - ss_res / ss_tot
    perr = np.sqrt(np.diag(pcov))
    # Düzeltilmiş AIC
    n_obs = len(t)
    k_par = 2  # k ve n
    aic = n_obs * np.log(ss_res / n_obs) + 2 * k_par
    return {
        "method": "nonlinear LS",
        "k": k,
        "n": n,
        "R2": r2,
        "k_stderr": perr[0],
        "n_stderr": perr[1],
        "AIC": aic,
        "n_points_used": int(n_obs),
    }


# -------------------------------------------------------------------
# 4. %60 KURALI
# -------------------------------------------------------------------
def apply_60pct_rule(t, Mt):
    """Mt/M∞ ≤ %60 olan noktaları döner (Peppas önerisi)."""
    mask = Mt <= 60.0
    return t[mask], Mt[mask], mask


# -------------------------------------------------------------------
# 5. TEST SENARYOLARI
# -------------------------------------------------------------------
# Tipik dissolüsyon örnekleme zamanları (dakika)
T_POINTS = np.array([0, 5, 10, 15, 30, 45, 60, 90, 120, 180, 240])

# Üç farklı taşınım mekanizması — silindirik geometri sınırları
SCENARIOS = {
    "Fickian (n=0.45)":      {"k": 9.57, "n": 0.45},  # difüzyon kontrollü
    "Anomalous (n=0.65)":    {"k": 4.20, "n": 0.65},  # hibrit
    "Case-II (n=0.89)":      {"k": 1.48, "n": 0.89},  # şişme/erezyon
}


def run_scenario(name, k_true, n_true, noise_pct=2.0, seed=42):
    print("=" * 72)
    print(f"SENARYO: {name}")
    print(f"Gerçek parametreler:  k = {k_true:.4f},  n = {n_true:.4f}")
    print("=" * 72)

    Mt = generate_synthetic(k_true, n_true, T_POINTS, noise_pct=noise_pct, seed=seed)
    df = pd.DataFrame({"t_min": T_POINTS, "release_pct": Mt.round(3)})
    print("\nSentetik veri:")
    print(df.to_string(index=False))

    # %60 kuralı
    t60, Mt60, _ = apply_60pct_rule(T_POINTS, Mt)

    print("\n--- TÜM VERİ ÜZERİNDE FIT ---")
    r1 = fit_loglog_linear(T_POINTS, Mt)
    r2 = fit_nonlinear(T_POINTS, Mt)
    _print_result(r1, k_true, n_true)
    _print_result(r2, k_true, n_true)

    print("\n--- %60 KURALI UYGULANMIŞ FIT ---")
    if len(t60) >= 3:
        r3 = fit_loglog_linear(t60, Mt60)
        r4 = fit_nonlinear(t60, Mt60)
        _print_result(r3, k_true, n_true)
        _print_result(r4, k_true, n_true)
    else:
        print("  %60 altında yeterli nokta yok.")

    return df


def _print_result(r, k_true, n_true):
    dk = (r["k"] - k_true) / k_true * 100
    dn = (r["n"] - n_true) / n_true * 100
    print(
        f"  [{r['method']:18s}]  "
        f"k = {r['k']:7.4f} ({dk:+5.1f}%)  "
        f"n = {r['n']:6.4f} ({dn:+5.1f}%)  "
        f"R² = {r['R2']:.5f}  "
        f"({r['n_points_used']} nokta)"
    )


# -------------------------------------------------------------------
# 6. ANA ÇALIŞTIRMA
# -------------------------------------------------------------------
if __name__ == "__main__":
    all_data = {}
    for name, p in SCENARIOS.items():
        df = run_scenario(name, p["k"], p["n"])
        all_data[name] = df
        print()

    # CSV kaydı — kendi uygulamanıza ve DDSolver'a vermek için
    out = pd.DataFrame({"t_min": T_POINTS})
    for name, df in all_data.items():
        col = name.split(" ")[0].lower()  # fickian, anomalous, case-ii
        out[f"release_{col}_pct"] = df["release_pct"].values
    out.to_csv("kp_reference_data.csv", index=False)
    print("=" * 72)
    print("CSV kaydedildi: kp_reference_data.csv")
    print("Bu dosyayı kendi uygulamanıza ve DDSolver'a verip karşılaştırın.")