"""Generate publication-quality Airy vs Haar JSD comparison figure.

Two panels: (a) bar chart of JSD by sector, (b) radar chart of Airy/Haar ratio.
White background, academic styling, matching Figure 3.
"""

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

# ── Academic style ──────────────────────────────────────────────
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.labelsize": 9,
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "legend.fontsize": 8,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#333333",
        "axes.linewidth": 0.6,
        "grid.linewidth": 0.4,
        "grid.alpha": 0.3,
    }
)

C_AIRY = "#3B82F6"
C_HAAR = "#D1D5DB"

# Data from paper Table 3
sectors = ["Aerospace\n(ESA)", "Energy\n(EDP)", "Defence\n(CICIDS)", "Financial\n(FRED)"]
sectors_short = ["Aero", "Energy", "Defence", "Financial"]
airy_jsd = [0.349, 0.330, 0.153, 0.073]
haar_jsd = [0.193, 0.187, 0.132, 0.029]
ratios = [1.81, 1.76, 1.16, 2.54]

fig = plt.figure(figsize=(7.16, 3.2))
gs = GridSpec(
    1,
    2,
    figure=fig,
    wspace=0.35,
    left=0.08,
    right=0.95,
    top=0.88,
    bottom=0.15,
    width_ratios=[1.3, 1],
)

# ── (a) Bar chart ───────────────────────────────────────────────
ax_a = fig.add_subplot(gs[0, 0])
x = np.arange(len(sectors))
width = 0.32

bars_airy = ax_a.bar(
    x - width / 2,
    airy_jsd,
    width,
    label=r"Airy ($\beta\!=\!3, \gamma\!=\!3$)",
    color=C_AIRY,
    edgecolor="white",
    linewidth=0.5,
    zorder=3,
)
bars_haar = ax_a.bar(
    x + width / 2,
    haar_jsd,
    width,
    label="Haar",
    color=C_HAAR,
    edgecolor="white",
    linewidth=0.5,
    zorder=3,
)

for i, (ratio, airy_val) in enumerate(zip(ratios, airy_jsd, strict=False)):
    ax_a.annotate(
        f"{ratio:.2f}$\\times$",
        xy=(x[i] - width / 2, airy_val),
        xytext=(0, 4),
        textcoords="offset points",
        ha="center",
        va="bottom",
        fontsize=7.5,
        fontweight="bold",
        color="#1D4ED8",
    )

ax_a.set_ylabel("Jensen-Shannon Divergence")
ax_a.set_title("(a)  Spectral Discrimination by Sector", fontweight="bold", pad=6)
ax_a.set_xticks(x)
ax_a.set_xticklabels(sectors, fontsize=7.5)
ax_a.legend(loc="upper right", framealpha=0.9, edgecolor="#cccccc")
ax_a.grid(True, axis="y", alpha=0.2)
ax_a.set_axisbelow(True)
ax_a.set_ylim(0, max(airy_jsd) * 1.2)

# ── (b) Radar chart ─────────────────────────────────────────────
ax_b = fig.add_subplot(gs[0, 1], polar=True)

angles = np.linspace(0, 2 * np.pi, len(sectors_short), endpoint=False).tolist()
ratios_plot = ratios + [ratios[0]]
angles_plot = angles + [angles[0]]

ax_b.plot(angles_plot, ratios_plot, "o-", color=C_AIRY, linewidth=1.5, markersize=5, zorder=3)
ax_b.fill(angles_plot, ratios_plot, alpha=0.15, color=C_AIRY)

ax_b.set_xticks(angles)
ax_b.set_xticklabels(sectors_short, fontsize=8)
ax_b.set_ylim(0, 3.0)
ax_b.set_yticks([1.0, 1.5, 2.0, 2.5])
ax_b.set_yticklabels(
    ["1$\\times$", "1.5$\\times$", "2$\\times$", "2.5$\\times$"], fontsize=7, color="#666666"
)
ax_b.set_title("(b)  Airy/Haar Ratio", fontweight="bold", pad=12)

# Reference circle at 1x
theta_ref = np.linspace(0, 2 * np.pi, 100)
ax_b.plot(theta_ref, [1.0] * 100, "--", color="#999999", linewidth=0.6, alpha=0.5)

out_path = "figures/airy_vs_haar_jsd.pdf"
fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
print(f"Saved: {out_path}")

out_png = "figures/airy_vs_haar_jsd.png"
fig.savefig(out_png, dpi=200, bbox_inches="tight", facecolor="white")
print(f"Saved: {out_png}")
