#!/usr/bin/env python3
"""
LUNACADE Rev 0.1 - SPICE Simulation Runner & Publication Chart Generator
Runs all 5 ngspice netlists and generates 6 high-resolution English PNG plots
in plots/ suitable for 2bitornot2bit.com blog posts and YouTube videos.
"""

import os
import subprocess
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

SIM_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(SIM_DIR, "data")
PLOT_DIR = os.path.join(SIM_DIR, "plots")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(PLOT_DIR, exist_ok=True)

# LUNACADE brand-inspired clean dark engineering theme
BG_DARK = "#0B1020"
PANEL_BG = "#121A30"
GRID_COL = "#243052"
TEXT_MAIN = "#EDF2FF"
TEXT_MUTED = "#9AA8C7"
CYAN = "#3DF5FF"
VIOLET = "#A855F7"
MAGENTA = "#F43F8E"
AMBER = "#FBBF24"
GREEN = "#34D399"
RED = "#F87171"

plt.rcParams.update({
    "figure.facecolor": BG_DARK,
    "axes.facecolor": PANEL_BG,
    "axes.edgecolor": "#2E3D66",
    "axes.labelcolor": TEXT_MAIN,
    "axes.titlecolor": TEXT_MAIN,
    "xtick.color": TEXT_MUTED,
    "ytick.color": TEXT_MUTED,
    "text.color": TEXT_MAIN,
    "grid.color": GRID_COL,
    "grid.linestyle": "--",
    "grid.alpha": 0.6,
    "legend.facecolor": "#0F1629",
    "legend.edgecolor": "#2E3D66",
    "legend.labelcolor": TEXT_MAIN,
    "font.family": "DejaVu Sans",
    "font.size": 10,
})


def run_ngspice_all():
    circuits = [
        "01_power_path_load_share.cir",
        "02_3v3_wifi_transient.cir",
        "03_backlight_pwm.cir",
        "04_vbatt_adc_filter.cir",
        "05_i80_ffc_signal_integrity.cir",
    ]
    for cir in circuits:
        path = os.path.join(SIM_DIR, cir)
        res = subprocess.run(["ngspice", "-b", path], capture_output=True, text=True, cwd=SIM_DIR)
        if res.returncode != 0:
            raise RuntimeError(f"ngspice failed on {cir}: {res.stderr}")
    print(f"Ran {len(circuits)} ngspice simulations successfully.")


def load_dat(filename):
    return np.loadtxt(os.path.join(DATA_DIR, filename), skiprows=1)


def style_ax(ax, title=None, xlabel=None, ylabel=None):
    ax.grid(True, which="both", linestyle="--", alpha=0.45)
    if title:
        ax.set_title(title, fontsize=11.5, fontweight="bold", pad=8)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


# ---------------------------------------------------------------------------
# Plot 01: USB-C / LiPo Load-Sharing Power Path
# ---------------------------------------------------------------------------
def plot_01():
    d = load_dat("01_power_path.dat")
    t = d[:, 0] * 1e3  # ms
    vbus_100k, vsys_100k, ibat_100k = d[:, 1], d[:, 2], d[:, 3] * 1e3  # mA
    vbus_10k, vsys_10k, ibat_10k = d[:, 4], d[:, 5], d[:, 6] * 1e3

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.2), sharex=True,
                                   gridspec_kw={"height_ratios": [1.35, 1.0]})
    fig.suptitle("LUNACADE SPICE 01 — USB-C / LiPo Load-Sharing Power Path (SS34 + AO3401A)",
                 fontsize=13.5, fontweight="bold", y=0.97)

    # Shaded USB state regions
    for ax in (ax1, ax2):
        ax.axvspan(0, 5, color=CYAN, alpha=0.05)
        ax.axvspan(5, 10, color=AMBER, alpha=0.06)
        ax.axvspan(10, 15, color=CYAN, alpha=0.05)
        ax.axvline(5.0, color=TEXT_MUTED, lw=1.0, ls=":")
        ax.axvline(10.0, color=TEXT_MUTED, lw=1.0, ls=":")

    ax1.plot(t, vbus_10k, color=TEXT_MUTED, lw=1.2, ls="--", alpha=0.8, label="VBUS_5V (10 kΩ pulldown)")
    ax1.plot(t, vsys_100k, color=AMBER, lw=2.0, label="VBAT_SYS — Rev 0.1 (R_GPD = 100 kΩ)")
    ax1.plot(t, vsys_10k, color=CYAN, lw=2.2, label="VBAT_SYS — Rev 0.2 Fix (R_GPD = 10 kΩ)")
    ax1.axhline(1.8, color=RED, lw=1.4, ls="--", label="TPS63020 Min Vin (1.8 V)")

    ax1.text(2.5, 5.15, "USB-C PLUGGED IN", ha="center", va="bottom", color=CYAN, fontsize=9, fontweight="bold")
    ax1.text(7.5, 5.15, "USB UNPLUGGED (LiPo)", ha="center", va="bottom", color=AMBER, fontsize=9, fontweight="bold")
    ax1.text(12.5, 5.15, "USB-C REPLUGGED", ha="center", va="bottom", color=CYAN, fontsize=9, fontweight="bold")

    ax1.annotate("100 kΩ + SS34 leakage:\ndips to 2.96 V (body diode)",
                 xy=(5.23, 2.963), xytext=(5.55, 2.38),
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.4),
                 color=AMBER, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=AMBER, alpha=0.9))

    ax1.annotate("10 kΩ pulldown:\nsmooth 3.64 V min (no dip!)",
                 xy=(5.15, 3.64), xytext=(6.8, 4.35),
                 arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.4),
                 color=CYAN, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=CYAN, alpha=0.9))

    ax1.set_ylim(1.4, 5.55)
    style_ax(ax1, title="System Rail (VBAT_SYS) & USB Bus Voltage Under 400 mA Load", ylabel="Voltage (V)")
    ax1.legend(loc="lower left", fontsize=8.5, ncol=2)

    ax2.plot(t, ibat_100k, color=AMBER, lw=1.8, alpha=0.85, label="I_BAT — Rev 0.1 (100 kΩ)")
    ax2.plot(t, ibat_10k, color=GREEN, lw=2.0, label="I_BAT — Rev 0.2 (10 kΩ)")
    ax2.axhline(0, color=TEXT_MUTED, lw=0.9, ls="-")
    ax2.annotate("Zero back-feed into LiPo:\n|I_BAT| = 0.020 µA (< 1 µA)",
                 xy=(2.5, 0), xytext=(1.0, 180),
                 arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.4),
                 color=GREEN, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=GREEN, alpha=0.9))
    ax2.set_ylim(-40, 470)
    style_ax(ax2, title="LiPo Battery Current (Positive = Discharging, Negative = Back-Feed)",
             xlabel="Time (ms)", ylabel="Battery Current (mA)")
    ax2.legend(loc="upper right", fontsize=9)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(PLOT_DIR, "01_power_path_load_share.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Plot 02: 3.3 V Buck-Boost Transient Under ESP32-S3 WiFi TX Burst
# ---------------------------------------------------------------------------
def plot_02():
    d = load_dat("02_3v3_transient.dat")
    t = d[:, 0] * 1e3  # ms
    v_nom, v_der, iload, il = d[:, 1], d[:, 2], d[:, 3] * 1e3, d[:, 4] * 1e3

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7.0), sharex=True,
                                   gridspec_kw={"height_ratios": [1.35, 1.0]})
    fig.suptitle("LUNACADE SPICE 02 — TPS63020 3.3 V Buck-Boost Under ESP32-S3 WiFi TX Burst",
                 fontsize=13.5, fontweight="bold", y=0.97)

    ax1.axhspan(3.20, 3.40, color=GREEN, alpha=0.08, label="Target Window (±100 mV: 3.20–3.40 V)")
    ax1.axhline(3.30, color=TEXT_MUTED, lw=1.0, ls=":")
    ax1.axhline(3.20, color=AMBER, lw=1.2, ls="--", alpha=0.8)
    ax1.axhline(3.40, color=AMBER, lw=1.2, ls="--", alpha=0.8)
    ax1.axhline(3.00, color=RED, lw=1.4, ls="--", label="ESP32-S3 Min Operating Voltage (3.00 V)")

    ax1.plot(t, v_nom, color=CYAN, lw=2.3, label="3V3 Rail — Nominal Cout (2×22 µF + 10 µF = 54 µF)")
    ax1.plot(t, v_der, color=MAGENTA, lw=1.8, ls="--", label="3V3 Rail — DC-Bias Derated Cout (27 µF eff.)")

    # Find exact min/max
    m_burst = (t >= 1.0) & (t <= 3.0)
    idx_min = np.where(m_burst)[0][np.argmin(v_nom[m_burst])]
    m_post = (t > 3.0) & (t <= 4.5)
    idx_max = np.where(m_post)[0][np.argmax(v_nom[m_post])]

    ax1.annotate(f"Droop: -25.8 mV\n(Vmin = {v_nom[idx_min]:.3f} V)\n4× better than ±100 mV target",
                 xy=(t[idx_min], v_nom[idx_min]), xytext=(1.35, 3.07),
                 arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.4),
                 color=CYAN, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=CYAN, alpha=0.9))

    ax1.annotate(f"Release overshoot: +25.8 mV\n(Vmax = {v_nom[idx_max]:.3f} V)",
                 xy=(t[idx_max], v_nom[idx_max]), xytext=(3.28, 3.36),
                 arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.4),
                 color=GREEN, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=GREEN, alpha=0.9))

    ax1.set_ylim(2.96, 3.45)
    style_ax(ax1, title="3.3 V Output Rail Response (L1 = 1.5 µH, f_sw = 2.4 MHz)", ylabel="Output Voltage (V)")
    ax1.legend(loc="lower right", fontsize=8.8)

    ax2.plot(t, iload, color=AMBER, lw=2.2, label="Load Current (200 mA → 900 mA WiFi TX + Dual LCD + Audio)")
    ax2.plot(t, il, color=VIOLET, lw=1.8, ls="--", label="Avg Inductor Current I_L (TPS63020)")
    ax2.set_ylim(0, 1080)
    style_ax(ax2, title="ESP32-S3 WiFi TX Current Step (2 ms Burst, 10 µs Edges)",
             xlabel="Time (ms)", ylabel="Current (mA)")
    ax2.legend(loc="upper right", fontsize=9)

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(PLOT_DIR, "02_3v3_wifi_transient.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Plot 03: Backlight PWM MOSFET Driver (AO3400A)
# ---------------------------------------------------------------------------
def plot_03():
    d = load_dat("03_backlight_pwm.dat")
    t = d[:, 0] * 1e6  # us
    m = (t >= 50) & (t <= 155)
    tm = t[m] - 50.0  # 0..105 us (2 cycles)

    pwm50 = d[m, 1]
    g37_50 = d[m, 2]
    d37_50 = d[m, 3]
    i37_25, i37_50, i37_80 = d[m, 4]*1e3, d[m, 5]*1e3, d[m, 6]*1e3
    i42_25, i42_50, i42_80 = d[m, 7]*1e3, d[m, 8]*1e3, d[m, 9]*1e3

    fig = plt.figure(figsize=(11.5, 7.2))
    gs = GridSpec(2, 2, figure=fig, height_ratios=[1.1, 1.0], width_ratios=[1.35, 1.0])
    fig.suptitle("LUNACADE SPICE 03 — 20 kHz LCD Backlight PWM MOSFET Driver (AO3400A)",
                 fontsize=13.5, fontweight="bold", y=0.97)

    # Top-left: LED current waveforms at 3.7V
    ax1 = fig.add_subplot(gs[0, 0])
    ax1.plot(tm, i37_25, color=VIOLET, lw=1.8, label="25% Duty (Avg 22.4 mA)")
    ax1.plot(tm, i37_50, color=CYAN, lw=2.0, label="50% Duty (Avg 44.5 mA)")
    ax1.plot(tm, i37_80, color=GREEN, lw=2.0, label="80% Duty (Avg 70.9 mA)")
    ax1.set_ylim(-8, 125)
    style_ax(ax1, title="LED String Current at VBAT_SYS = 3.7 V (Nominal LiPo)",
             xlabel="Time (µs)", ylabel="LED Current (mA)")
    ax1.legend(loc="upper right", fontsize=8.5)

    # Bottom-left: Gate & Drain switching edges (zoomed on 50% duty @ 3.7V)
    ax2 = fig.add_subplot(gs[1, 0])
    ax2.plot(tm, pwm50, color=TEXT_MUTED, lw=1.4, ls="--", label="TOP_BL_PWM (ESP32 GPIO41, 3.3 V)")
    ax2.plot(tm, g37_50, color=CYAN, lw=2.0, label="AO3400A Gate (after 100 Ω R_G)")
    ax2.plot(tm, d37_50, color=AMBER, lw=2.0, label="AO3400A Drain (V_DS_on ≈ 4.5 mV)")
    ax2.set_xlim(0, 60)
    ax2.set_ylim(-0.3, 4.1)
    style_ax(ax2, title="Clean 20 kHz Switching Waveforms (50% Duty, 3.7 V)",
             xlabel="Time (µs)", ylabel="Voltage (V)")
    ax2.legend(loc="upper right", fontsize=8.3)

    # Right column (spanning both rows): Bar comparison of Avg & Peak LED current at 3.7V vs 4.2V
    ax3 = fig.add_subplot(gs[:, 1])
    duties = np.array([25, 50, 80])
    x = np.arange(len(duties))
    w = 0.34
    # Exact 2.00 full PWM periods (55..155 us) for true cycle-averaged current
    m2 = (t >= 55.0) & (t <= 155.0)
    avg_37 = [np.mean(d[m2, 4]*1e3), np.mean(d[m2, 5]*1e3), np.mean(d[m2, 6]*1e3)]
    avg_42 = [np.mean(d[m2, 7]*1e3), np.mean(d[m2, 8]*1e3), np.mean(d[m2, 9]*1e3)]

    b1 = ax3.bar(x - w/2, avg_37, width=w, color=CYAN, alpha=0.9, label="Avg LED Current @ 3.7 V")
    b2 = ax3.bar(x + w/2, avg_42, width=w, color=MAGENTA, alpha=0.9, label="Avg LED Current @ 4.2 V")
    ax3.axhline(120, color=RED, lw=1.4, ls="--", label="Typical 3.5-in Panel Max Avg (120 mA)")

    for bars, col in [(b1, CYAN), (b2, MAGENTA)]:
        for bar in bars:
            h = bar.get_height()
            ax3.text(bar.get_x() + bar.get_width()/2, h + 2.2, f"{h:.1f}",
                     ha="center", va="bottom", fontsize=9, fontweight="bold", color=col)

    ax3.set_xticks(x)
    ax3.set_xticklabels(["25% Duty", "50% Duty", "80% Duty"], fontsize=10)
    ax3.set_ylim(0, 145)
    style_ax(ax3, title="Average Backlight Current vs Duty Cycle\n(R_LIM = 10 Ω, Vf ≈ 3.0 V)",
             ylabel="Average LED Current (mA)")
    ax3.legend(loc="upper left", fontsize=8.5)

    ax3.text(0.5, 0.72,
             "Worst-Case MOSFET Power\n(4.2 V, 80% Duty):\nP_avg = 0.50 mW\n(SOT-23 thermal limit: 1.4 W)\n→ Zero heating!",
             transform=ax3.transAxes, ha="center", va="top", fontsize=9, fontweight="bold",
             color=GREEN, bbox=dict(boxstyle="round,pad=0.4", fc=BG_DARK, ec=GREEN, alpha=0.92))

    fig.tight_layout(rect=[0, 0, 1, 0.94])
    out = os.path.join(PLOT_DIR, "03_backlight_pwm.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Plot 04: Battery Sense Divider & ADC1 Anti-Aliasing Filter
# ---------------------------------------------------------------------------
def plot_04():
    d_ac = load_dat("04_vbatt_ac.dat")
    f = d_ac[:, 0]
    mag = d_ac[:, 1]
    d_tr = load_dat("04_vbatt_tran.dat")
    t = d_tr[:, 0] * 1e3  # ms
    vbat_tr, vadc_tr = d_tr[:, 1], d_tr[:, 2]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.4))
    fig.suptitle("LUNACADE SPICE 04 — Battery Sense Divider (100 kΩ / 100 kΩ) & 100 nF ADC1 Filter",
                 fontsize=13.5, fontweight="bold", y=0.97)

    # Left: Bode magnitude
    ax1.semilogx(f, mag, color=CYAN, lw=2.4, label="Filter Magnitude |H(jω)|")
    ax1.axhline(-6.02, color=TEXT_MUTED, lw=1.0, ls=":", label="DC Divider Gain (-6.02 dB = 0.5×)")
    ax1.axvline(31.83, color=AMBER, lw=1.3, ls="--", label="Cutoff f_-3dB = 31.8 Hz")
    ax1.axvline(100e3, color=MAGENTA, lw=1.3, ls="--", label="100 kHz Switching Ripple")

    ax1.scatter([31.83, 100e3], [-9.03, -75.96], color=[AMBER, MAGENTA], s=55, zorder=5)
    ax1.annotate("f_-3dB = 31.6 Hz\n(-9.03 dB abs)",
                 xy=(31.83, -9.03), xytext=(120, -18),
                 arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.4),
                 color=AMBER, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=AMBER, alpha=0.9))

    ax1.annotate("100 kHz Ripple:\n-76.0 dB abs\n(-69.9 dB rel. to DC!)",
                 xy=(100e3, -75.96), xytext=(800, -72),
                 arrowprops=dict(arrowstyle="->", color=MAGENTA, lw=1.4),
                 color=MAGENTA, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=MAGENTA, alpha=0.9))

    ax1.set_xlim(0.1, 1e6)
    ax1.set_ylim(-98, 2)
    style_ax(ax1, title="AC Frequency Response (Bode Magnitude)",
             xlabel="Frequency (Hz)", ylabel="Gain (dB)")
    ax1.legend(loc="lower left", fontsize=8.3)

    # Right: Transient step + ripple rejection
    # Downsample slightly for crisp plotting of high-freq envelope
    ax2.plot(t, vbat_tr, color=AMBER, lw=0.8, alpha=0.85, label="VBAT Input (3.0→4.2 V + 100 mVpp 100 kHz)")
    ax2.plot(t, vadc_tr, color=CYAN, lw=2.3, label="VBATT_ADC (GPIO6 / ADC1_CH5)")

    ax2.annotate("τ = R_th·C = 5.0 ms\n99% settled in 23 ms",
                 xy=(15, 1.5 + 0.6*(1 - np.exp(-10/5))), xytext=(18, 1.55),
                 arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.4),
                 color=CYAN, fontsize=9, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=CYAN, alpha=0.9))

    ax2.text(0.97, 0.56,
             "Settled Ripple: 15.3 µVpp\n(vs 0.8 mV 12-bit ADC LSB)\nQuiescent Drain @ 4.2 V:\n21.0 µA (3000 mAh → >16 yr!)",
             transform=ax2.transAxes, ha="right", va="center", fontsize=8.8, fontweight="bold",
             color=GREEN, bbox=dict(boxstyle="round,pad=0.35", fc=BG_DARK, ec=GREEN, alpha=0.92))

    ax2.set_xlim(0, 40)
    ax2.set_ylim(1.2, 4.55)
    style_ax(ax2, title="Transient Step & 100 kHz Ripple Rejection",
             xlabel="Time (ms)", ylabel="Voltage (V)")
    ax2.legend(loc="upper left", fontsize=8.3)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out = os.path.join(PLOT_DIR, "04_vbatt_adc_filter.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Plot 05: 20 MHz i80 8-Bit Parallel Bus Over 120 mm Hinge FFC
# ---------------------------------------------------------------------------
def plot_05():
    d = load_dat("05_i80_ffc.dat")
    t = d[:, 0] * 1e9  # ns
    v_clk, v0, v22, v33, v47 = d[:, 1], d[:, 2], d[:, 3], d[:, 4], d[:, 5]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 5.5), gridspec_kw={"width_ratios": [1.35, 1.0]})
    fig.suptitle("LUNACADE SPICE 05 — 20 MHz i80 TOP_WR Over 120 mm Hinge FFC (Z₀ ≈ 75.6 Ω)",
                 fontsize=13.5, fontweight="bold", y=0.97)

    # Left: Full 2-cycle waveform comparison
    m = (t >= 5) & (t <= 120)
    ax1.axhline(3.6, color=RED, lw=1.3, ls="--", label="ST7796S Abs Max (+3.6 V / -0.3 V)")
    ax1.axhline(-0.3, color=RED, lw=1.3, ls="--")
    ax1.axhline(3.3, color=TEXT_MUTED, lw=0.8, ls=":")
    ax1.axhline(0.0, color=TEXT_MUTED, lw=0.8, ls=":")

    ax1.plot(t[m], v0[m], color=RED, lw=1.7, alpha=0.9, label="0 Ω Undamped (Peak 4.88 V / -1.58 V)")
    ax1.plot(t[m], v22[m], color=AMBER, lw=1.9, label="22 Ω Series Damping (Peak 4.00 V / -0.70 V)")
    ax1.plot(t[m], v33[m], color=VIOLET, lw=1.9, label="33 Ω Series Damping (Peak 3.68 V / -0.38 V)")
    ax1.plot(t[m], v47[m], color=CYAN, lw=2.3, label="47 Ω Matched (Peak 3.39 V / -0.09 V)")

    ax1.set_xlim(5, 120)
    ax1.set_ylim(-1.95, 5.35)
    style_ax(ax1, title="20 MHz TOP_WR at ST7796S Receiver (120 mm FFC + 5 pF Load)",
             xlabel="Time (ns)", ylabel="Receiver Voltage (V)")
    ax1.legend(loc="upper right", fontsize=8.1)

    # Right: Zoomed rising edge (57..76 ns) showing ringing & 10-90% rise time
    mz = (t >= 57) & (t <= 76)
    ax2.axhline(3.6, color=RED, lw=1.3, ls="--")
    ax2.axhline(3.3, color=TEXT_MUTED, lw=0.8, ls=":")
    ax2.plot(t[mz], v_clk[mz], color=TEXT_MUTED, lw=1.2, ls=":", label="ESP32-S3 Ideal Drive (2 ns edge)")
    ax2.plot(t[mz], v0[mz], color=RED, lw=1.8, label="0 Ω (+1.58 V overshoot!)")
    ax2.plot(t[mz], v22[mz], color=AMBER, lw=1.9, label="22 Ω (+0.70 V overshoot)")
    ax2.plot(t[mz], v33[mz], color=VIOLET, lw=1.9, label="33 Ω (+0.38 V overshoot)")
    ax2.plot(t[mz], v47[mz], color=CYAN, lw=2.4, label="47 Ω (+0.09 V, t_r = 1.78 ns)")

    ax2.annotate("FAIL: +1.58 V\nStresses ESD clamps!",
                 xy=(62.9, 4.88), xytext=(65.5, 4.55),
                 arrowprops=dict(arrowstyle="->", color=RED, lw=1.4),
                 color=RED, fontsize=8.8, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=RED, alpha=0.9))

    ax2.annotate("PASS: 47 Ω matches Z₀\n(25 + 47 = 72 Ω ≈ 75.6 Ω)\nClean edge, >15 ns margin!",
                 xy=(64.0, 3.39), xytext=(64.5, 1.35),
                 arrowprops=dict(arrowstyle="->", color=CYAN, lw=1.4),
                 color=CYAN, fontsize=8.6, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.3", fc=BG_DARK, ec=CYAN, alpha=0.9))

    ax2.set_xlim(57, 76)
    ax2.set_ylim(-0.3, 5.25)
    style_ax(ax2, title="Zoomed Rising Edge — Transmission-Line Matching",
             xlabel="Time (ns)", ylabel="Receiver Voltage (V)")
    ax2.legend(loc="lower right", fontsize=8.0)

    fig.tight_layout(rect=[0, 0, 1, 0.93])
    out = os.path.join(PLOT_DIR, "05_i80_ffc_signal_integrity.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


# ---------------------------------------------------------------------------
# Plot 06: Master 2x3 SPICE Summary Dashboard Poster
# ---------------------------------------------------------------------------
def plot_dashboard():
    d1 = load_dat("01_power_path.dat")
    d2 = load_dat("02_3v3_transient.dat")
    d3 = load_dat("03_backlight_pwm.dat")
    d4_ac = load_dat("04_vbatt_ac.dat")
    d5 = load_dat("05_i80_ffc.dat")

    fig = plt.figure(figsize=(15.5, 9.2))
    gs = GridSpec(2, 3, figure=fig, hspace=0.36, wspace=0.26)
    fig.suptitle("LUNACADE Rev 0.1 — Hardware SPICE Verification Dashboard (ngspice 44.2)",
                 fontsize=16, fontweight="bold", y=0.975, color=CYAN)

    # Panel 1: Power Path
    ax1 = fig.add_subplot(gs[0, 0])
    t1 = d1[:, 0] * 1e3
    ax1.plot(t1, d1[:, 2], color=AMBER, lw=1.7, label="100 kΩ (Rev 0.1: 2.96 V dip)")
    ax1.plot(t1, d1[:, 5], color=CYAN, lw=2.0, label="10 kΩ (Rev 0.2: 3.64 V min)")
    ax1.axhline(1.8, color=RED, lw=1.2, ls="--", label="TPS63020 Min (1.8 V)")
    ax1.set_ylim(1.5, 5.1)
    style_ax(ax1, title="1. USB-C / LiPo Power Path", xlabel="Time (ms)", ylabel="VBAT_SYS (V)")
    ax1.legend(loc="lower right", fontsize=7.6)

    # Panel 2: 3.3V WiFi Transient
    ax2 = fig.add_subplot(gs[0, 1])
    t2 = d2[:, 0] * 1e3
    ax2.axhspan(3.20, 3.40, color=GREEN, alpha=0.08)
    ax2.axhline(3.20, color=AMBER, lw=1.0, ls="--")
    ax2.axhline(3.40, color=AMBER, lw=1.0, ls="--")
    ax2.plot(t2, d2[:, 1], color=CYAN, lw=2.0, label="3V3 Rail (-25.8 mV droop)")
    ax2.set_ylim(3.15, 3.45)
    style_ax(ax2, title="2. 3.3 V WiFi TX Burst (200→900 mA)", xlabel="Time (ms)", ylabel="3V3 Rail (V)")
    ax2.legend(loc="lower right", fontsize=7.8)

    # Panel 3: Backlight PWM
    ax3 = fig.add_subplot(gs[0, 2])
    t3 = d3[:, 0] * 1e6
    m3 = (t3 >= 50) & (t3 <= 155)
    ax3.plot(t3[m3] - 50, d3[m3, 4]*1e3, color=VIOLET, lw=1.5, label="25% (22.4 mA avg)")
    ax3.plot(t3[m3] - 50, d3[m3, 5]*1e3, color=CYAN, lw=1.7, label="50% (44.5 mA avg)")
    ax3.plot(t3[m3] - 50, d3[m3, 6]*1e3, color=GREEN, lw=1.7, label="80% (70.9 mA avg)")
    ax3.set_ylim(-5, 120)
    style_ax(ax3, title="3. 20 kHz Backlight PWM (3.7 V)", xlabel="Time (µs)", ylabel="LED Current (mA)")
    ax3.legend(loc="upper right", fontsize=7.6)

    # Panel 4: VBATT ADC Bode
    ax4 = fig.add_subplot(gs[1, 0])
    ax4.semilogx(d4_ac[:, 0], d4_ac[:, 1], color=CYAN, lw=2.1, label="100 kΩ/100 kΩ + 100 nF")
    ax4.axvline(31.83, color=AMBER, lw=1.1, ls="--", label="f_-3dB = 31.6 Hz")
    ax4.axvline(100e3, color=MAGENTA, lw=1.1, ls="--", label="100 kHz: -76.0 dB")
    ax4.set_xlim(0.1, 1e6)
    ax4.set_ylim(-95, 0)
    style_ax(ax4, title="4. VBATT ADC1 Anti-Aliasing Filter", xlabel="Frequency (Hz)", ylabel="Gain (dB)")
    ax4.legend(loc="lower left", fontsize=7.6)

    # Panel 5: i80 FFC Signal Integrity
    ax5 = fig.add_subplot(gs[1, 1])
    t5 = d5[:, 0] * 1e9
    m5 = (t5 >= 57) & (t5 <= 76)
    ax5.axhline(3.6, color=RED, lw=1.2, ls="--", label="ST7796S Abs Max (3.6 V)")
    ax5.plot(t5[m5], d5[m5, 2], color=RED, lw=1.6, label="0 Ω (+1.58 V FAIL)")
    ax5.plot(t5[m5], d5[m5, 3], color=AMBER, lw=1.6, label="22 Ω (+0.70 V)")
    ax5.plot(t5[m5], d5[m5, 5], color=CYAN, lw=2.1, label="47 Ω (+0.09 V PASS)")
    ax5.set_xlim(57, 76)
    ax5.set_ylim(-0.3, 5.2)
    style_ax(ax5, title="5. 20 MHz TOP_WR Over 120 mm FFC", xlabel="Time (ns)", ylabel="RX Voltage (V)")
    ax5.legend(loc="lower right", fontsize=7.5)

    # Panel 6: Pass/Fail & Rev 0.2 Action Summary Card
    ax6 = fig.add_subplot(gs[1, 2])
    ax6.axis("off")
    ax6.set_facecolor(PANEL_BG)
    summary_text = (
        "SPICE VERIFICATION SCORECARD\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "01. Power Path Load-Share   [PASS*]\n"
        "    • Back-feed: 0.020 µA (Zero!)\n"
        "    • 100k → 2.96 V dip; 10k → 3.64 V\n\n"
        "02. 3.3 V WiFi TX Transient  [PASS]\n"
        "    • Droop: -25.8 mV (target <100 mV)\n"
        "    • 27 µF derated: -25.9 mV (PASS)\n\n"
        "03. 20 kHz Backlight PWM     [PASS]\n"
        "    • Avg LED: 22–104 mA (safe)\n"
        "    • AO3400A loss: 0.50 mW (cool!)\n\n"
        "04. VBATT ADC1 Filter        [PASS]\n"
        "    • f_-3dB: 31.6 Hz | 100kHz: -70 dB\n"
        "    • Quiescent drain: 21.0 µA @ 4.2 V\n\n"
        "05. 20 MHz i80 FFC Bus    [FIX REC]\n"
        "    • 0 Ω rings to 4.88 V (over-spec!)\n"
        "    • Add 33–47 Ω series R → 3.39 V\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "Rev 0.2 Tweaks: R_GPD=10k, R_ser=33-47Ω"
    )
    ax6.text(0.03, 0.96, summary_text, transform=ax6.transAxes,
             va="top", ha="left", family="DejaVu Sans Mono", fontsize=8.3,
             color=TEXT_MAIN,
             bbox=dict(boxstyle="round,pad=0.55", fc=PANEL_BG, ec=CYAN, lw=1.4))

    fig.subplots_adjust(left=0.055, right=0.985, top=0.90, bottom=0.075)
    out = os.path.join(PLOT_DIR, "lunacade_spice_dashboard.png")
    fig.savefig(out, dpi=180)
    plt.close(fig)
    return out


if __name__ == "__main__":
    run_ngspice_all()
    outputs = [
        plot_01(),
        plot_02(),
        plot_03(),
        plot_04(),
        plot_05(),
        plot_dashboard(),
    ]
    for p in outputs:
        print("Generated:", p)
