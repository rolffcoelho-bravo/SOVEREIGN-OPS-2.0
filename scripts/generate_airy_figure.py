"""Generate publication-quality Airy wavelet analysis figure (4-panel).

White background, academic styling, suitable for IEEE two-column papers.
"""

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from scipy.signal import hilbert

# ── Academic style ──────────────────────────────────────────────
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 7.5,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.6,
        "grid.linewidth": 0.4,
        "grid.alpha": 0.3,
        "lines.linewidth": 1.2,
    }
)

# ── Colours (muted academic palette) ────────────────────────────
C_AIRY = "#2563EB"  # blue
C_HAAR = "#9CA3AF"  # grey
C_REAL = "#2563EB"  # blue (real part)
C_IMAG = "#F97316"  # orange (imaginary part)
C_ANOMALY = "#DC2626"  # red accent
C_BAR_AIRY = "#3B82F6"  # bar blue
C_BAR_HAAR = "#D1D5DB"  # bar grey


# ══════════════════════════════════════════════════════════════════
# Panel (a): Airy Wavelet Time Domain (GMW beta=3, gamma=3)
# ══════════════════════════════════════════════════════════════════
def gmw_time_domain(t, beta=3, gamma=3):
    """Generalised Morse Wavelet in time domain (analytic)."""
    # Frequency-domain definition, then IFFT for clean analytic signal
    N = len(t)
    dt = t[1] - t[0]
    omega = np.fft.rfftfreq(N, d=dt) * 2 * np.pi
    omega_pos = np.abs(omega)
    # Avoid division by zero
    with np.errstate(divide="ignore", invalid="ignore"):
        psi_hat = np.where(
            omega_pos > 0,
            omega_pos**beta * np.exp(-(omega_pos**gamma)),
            0.0,
        )
    # Normalise
    psi_hat = psi_hat / np.max(psi_hat)
    # IFFT
    psi_t = np.fft.irfft(psi_hat, n=N)
    # Centre
    psi_t = np.roll(psi_t, N // 2)
    return psi_t


# ══════════════════════════════════════════════════════════════════
# Panel (b): Frequency Response comparison
# ══════════════════════════════════════════════════════════════════
def gmw_freq_response(omega, beta=3, gamma=3):
    """GMW frequency response (normalised)."""
    resp = np.where(omega > 0, omega**beta * np.exp(-(omega**gamma)), 0.0)
    return resp / np.max(resp)


def haar_freq_response(omega):
    """Haar wavelet frequency response (magnitude of sinc-like)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        resp = np.where(
            omega > 0,
            np.abs(np.sin(omega / 2) / (omega / 2)) * np.abs(1 - np.exp(-1j * omega)),
            0.0,
        )
    resp = np.real(resp)
    return resp / np.max(resp) if np.max(resp) > 0 else resp


# ══════════════════════════════════════════════════════════════════
# Panel (c): Scalogram with anomaly
# ══════════════════════════════════════════════════════════════════
def generate_scalogram(n_time=200, n_scales=80):
    """Synthetic scalogram showing anomaly at t=2-3s."""
    t = np.linspace(0, 4, n_time)
    scales = np.logspace(-0.5, 1.5, n_scales)

    # Base: low-energy broadband noise
    rng = np.random.default_rng(42)
    scalogram = rng.exponential(0.05, size=(n_scales, n_time))

    # Normal regime: concentrated energy at mid-scales
    for i, s in enumerate(scales):
        centre = 0.3 * np.exp(-((s - 3.0) ** 2) / 2.0)
        scalogram[i, :] += centre

    # Anomaly: broadband energy burst at t=2-3s (indices ~100-150)
    t_start = int(2.0 / 4.0 * n_time)
    t_end = int(3.0 / 4.0 * n_time)
    for i, s in enumerate(scales):
        energy = 0.6 * np.exp(-((s - 5.0) ** 2) / 8.0) + 0.3
        scalogram[i, t_start:t_end] += energy * (1 + 0.2 * rng.standard_normal(t_end - t_start))

    return t, scales, np.clip(scalogram, 0, 1)


# ══════════════════════════════════════════════════════════════════
# Panel (d): Cross-sector JSD discrimination
# ══════════════════════════════════════════════════════════════════
# Real data from paper Table 3
sectors = ["Aerospace\n(ESA)", "Energy\n(EDP)", "Financial\n(FRED)", "Defence\n(CICIDS)"]
airy_jsd = [0.349, 0.330, 0.073, 0.153]
haar_jsd = [0.193, 0.187, 0.029, 0.132]
ratios = [1.81, 1.76, 2.54, 1.16]


# ══════════════════════════════════════════════════════════════════
# BUILD FIGURE
# ══════════════════════════════════════════════════════════════════
fig = plt.figure(figsize=(7.16, 5.8))  # IEEE two-column width
gs = GridSpec(
    2, 2, figure=fig, hspace=0.38, wspace=0.32, left=0.08, right=0.96, top=0.93, bottom=0.08
)

# ── (a) Time Domain ─────────────────────────────────────────────
ax_a = fig.add_subplot(gs[0, 0])
t_td = np.linspace(-8, 8, 2048)
psi = gmw_time_domain(t_td, beta=3, gamma=3)
# Create analytic signal for imaginary part via Hilbert
psi_analytic = hilbert(psi)

ax_a.plot(t_td, np.real(psi_analytic), color=C_REAL, label="Real part", linewidth=1.3)
ax_a.plot(
    t_td, np.imag(psi_analytic), color=C_IMAG, label="Imaginary part", linewidth=1.3, linestyle="--"
)
# Envelope
envelope = np.abs(psi_analytic)
ax_a.fill_between(t_td, -envelope, envelope, alpha=0.08, color=C_REAL)
ax_a.set_xlabel("Time (normalised)")
ax_a.set_ylabel("Amplitude")
ax_a.set_title("(a)  Airy Wavelet: Time Domain", fontweight="bold", pad=6)
ax_a.legend(loc="upper right", framealpha=0.9, edgecolor="#cccccc")
ax_a.set_xlim(-7, 7)
ax_a.grid(True, alpha=0.2)
ax_a.axhline(y=0, color="#999999", linewidth=0.4)

# ── (b) Frequency Response ──────────────────────────────────────
ax_b = fig.add_subplot(gs[0, 1])
omega = np.linspace(0, 8, 500)
airy_resp = gmw_freq_response(omega, beta=3, gamma=3)
haar_resp = haar_freq_response(omega)

ax_b.plot(
    omega, airy_resp, color=C_AIRY, label=r"Airy ($\beta\!=\!3, \gamma\!=\!3$)", linewidth=1.5
)
ax_b.plot(omega, haar_resp, color=C_HAAR, label="Haar", linewidth=1.3, linestyle="--")
ax_b.fill_between(omega, airy_resp, alpha=0.1, color=C_AIRY)
ax_b.set_xlabel(r"Angular frequency ($\omega$)")
ax_b.set_ylabel("Normalised magnitude")
ax_b.set_title("(b)  Frequency Response: Airy vs Haar", fontweight="bold", pad=6)
ax_b.legend(loc="upper right", framealpha=0.9, edgecolor="#cccccc")
ax_b.set_xlim(0, 8)
ax_b.set_ylim(0, 1.05)
ax_b.grid(True, alpha=0.2)

# ── (c) Scalogram ───────────────────────────────────────────────
ax_c = fig.add_subplot(gs[1, 0])
t_sc, scales_sc, scalo = generate_scalogram()

im = ax_c.pcolormesh(t_sc, scales_sc, scalo, cmap="YlOrRd", shading="auto", rasterized=True)
ax_c.set_yscale("log")
ax_c.set_xlabel("Time (s)")
ax_c.set_ylabel("Scale")
ax_c.set_title("(c)  Airy Scalogram with Anomaly Detection", fontweight="bold", pad=6)

# Anomaly annotation
ax_c.axvline(x=2.0, color=C_ANOMALY, linewidth=0.8, linestyle=":")
ax_c.axvline(x=3.0, color=C_ANOMALY, linewidth=0.8, linestyle=":")
ax_c.annotate(
    "ANOMALY",
    xy=(2.5, scales_sc[-1] * 0.7),
    fontsize=7.5,
    fontweight="bold",
    color=C_ANOMALY,
    ha="center",
    va="top",
    bbox=dict(
        boxstyle="round,pad=0.2", facecolor="white", edgecolor=C_ANOMALY, linewidth=0.8, alpha=0.9
    ),
)

cbar = fig.colorbar(im, ax=ax_c, fraction=0.046, pad=0.04)
cbar.set_label("|CWT|", fontsize=8)
cbar.ax.tick_params(labelsize=7)

# ── (d) Cross-Sector Discrimination ─────────────────────────────
ax_d = fig.add_subplot(gs[1, 1])
x = np.arange(len(sectors))
width = 0.32

bars_airy = ax_d.bar(
    x - width / 2,
    airy_jsd,
    width,
    label=r"Airy ($\beta\!=\!3, \gamma\!=\!3$)",
    color=C_BAR_AIRY,
    edgecolor="white",
    linewidth=0.5,
    zorder=3,
)
bars_haar = ax_d.bar(
    x + width / 2,
    haar_jsd,
    width,
    label="Haar",
    color=C_BAR_HAAR,
    edgecolor="white",
    linewidth=0.5,
    zorder=3,
)

# Ratio annotations
for i, (ratio, airy_val) in enumerate(zip(ratios, airy_jsd, strict=False)):
    ax_d.annotate(
        f"{ratio:.1f}$\\times$",
        xy=(x[i] - width / 2, airy_val),
        xytext=(0, 5),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=7.5,
        fontweight="bold",
        color=C_AIRY,
    )

ax_d.set_xlabel("")
ax_d.set_ylabel("Jensen-Shannon Divergence", labelpad=2)
ax_d.set_title("(d)  Airy vs Haar: Cross-Sector Discrimination", fontweight="bold", pad=6)
ax_d.set_xticks(x)
ax_d.set_xticklabels(sectors, fontsize=7.5)
ax_d.legend(loc="upper right", framealpha=0.9, edgecolor="#cccccc")
ax_d.grid(True, axis="y", alpha=0.2)
ax_d.set_axisbelow(True)
ax_d.set_ylim(0, max(airy_jsd) * 1.18)  # headroom for ratio labels

# Save
out_path = "figures/airy_wavelet_analysis.pdf"
fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
print(f"Saved: {out_path}")

# Also save PNG (white academic version, alongside the PDF)
# NOTE: docs/figures/airy_wavelet_analysis.png is the dark-themed version for README
out_png = "figures/airy_wavelet_analysis.png"
fig.savefig(out_png, dpi=200, bbox_inches="tight", facecolor="white")
print(f"Saved: {out_png}")
