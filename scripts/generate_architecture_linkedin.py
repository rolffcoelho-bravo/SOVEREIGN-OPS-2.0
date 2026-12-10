"""Generate LinkedIn-optimised DARP architecture figure.

Compact layout for LinkedIn posts/newsletters.
Dark professional theme with ShockBridge Pulse branding.
"""

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# ── LinkedIn newsletter cover (16:9 native, no stretching) ─────
WIDTH_PX, HEIGHT_PX = 1280, 720
DPI = 150
fig_w = WIDTH_PX / DPI
fig_h = HEIGHT_PX / DPI

# ── Dark professional palette ───────────────────────────────────
BG = "#0D1117"
CARD_BG = "#161B22"
BORDER_LIGHT = "#30363D"
TEXT_PRIMARY = "#E6EDF3"
TEXT_SECONDARY = "#8B949E"
TEXT_MUTED = "#6E7681"

# Phase colors
PHASE_COLORS = {
    "I": {"fill": "#1A2744", "border": "#388BFD", "text": "#58A6FF"},
    "II": {"fill": "#1A3324", "border": "#3FB950", "text": "#56D364"},
    "III": {"fill": "#3D2800", "border": "#D29922", "text": "#E3B341"},
    "IV": {"fill": "#2D1A3D", "border": "#A371F7", "text": "#BC8CFF"},
}

# Gate data
PHASES = [
    {
        "num": "I",
        "title": "Data Integrity",
        "gates": [
            ("G0", "Schema"),
            ("G1", "Source"),
            ("G2", "Quality"),
        ],
    },
    {
        "num": "II",
        "title": "Spectral Analysis",
        "gates": [
            ("G3", "Airy CWT"),
            ("G4", "Renyi"),
            ("G5", "SEES"),
        ],
    },
    {
        "num": "III",
        "title": "Temporal Tracking",
        "gates": [
            ("G6", "CUSUM"),
            ("G7", "PAM"),
            ("G8", "ASRD"),
        ],
    },
    {
        "num": "IV",
        "title": "Transfer",
        "gates": [
            ("G9", "CDTV"),
        ],
    },
]

plt.rcParams.update(
    {
        "font.family": "sans-serif",
        "font.sans-serif": ["DejaVu Sans", "Helvetica", "Arial"],
        "text.color": TEXT_PRIMARY,
    }
)

fig, ax = plt.subplots(figsize=(fig_w, fig_h), facecolor=BG)
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.set_aspect("auto")
ax.axis("off")
fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

# ── Title ───────────────────────────────────────────────────────
ax.text(
    0.5,
    0.92,
    "Domain-Aware Reliability Protocol (DARP)",
    ha="center",
    va="center",
    fontsize=18,
    fontweight="bold",
    color=TEXT_PRIMARY,
)
ax.text(
    0.5,
    0.85,
    "10-Gate Governance Framework for Cross-Sector Operational Assurance",
    ha="center",
    va="center",
    fontsize=10,
    color=TEXT_SECONDARY,
)

# ── Draw phases ─────────────────────────────────────────────────
phase_x_starts = [0.06, 0.28, 0.50, 0.80]
phase_widths = [0.20, 0.20, 0.28, 0.14]
phase_y = 0.20
phase_h = 0.55

for i, phase in enumerate(PHASES):
    px = phase_x_starts[i]
    pw = phase_widths[i]
    colors = PHASE_COLORS[phase["num"]]

    # Phase background
    rect = FancyBboxPatch(
        (px, phase_y),
        pw,
        phase_h,
        boxstyle="round,pad=0.012",
        facecolor=colors["fill"],
        edgecolor=colors["border"],
        linewidth=1.5,
        alpha=0.9,
    )
    ax.add_patch(rect)

    # Phase label
    ax.text(
        px + pw / 2,
        phase_y + phase_h - 0.06,
        f"Phase {phase['num']}",
        ha="center",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=colors["text"],
    )
    ax.text(
        px + pw / 2,
        phase_y + phase_h - 0.12,
        phase["title"],
        ha="center",
        va="center",
        fontsize=8,
        color=colors["text"],
        alpha=0.85,
    )

    # Gates
    n_gates = len(phase["gates"])
    gate_total_w = pw - 0.04
    gate_w = gate_total_w / max(n_gates, 1) - 0.01
    gate_h = 0.28
    gate_y = phase_y + 0.08

    for j, (gate_id, gate_label) in enumerate(phase["gates"]):
        gx = px + 0.02 + j * (gate_w + 0.01)

        # Gate card
        gate_rect = FancyBboxPatch(
            (gx, gate_y),
            gate_w,
            gate_h,
            boxstyle="round,pad=0.008",
            facecolor=CARD_BG,
            edgecolor=colors["border"],
            linewidth=1.0,
            alpha=0.8,
        )
        ax.add_patch(gate_rect)

        # Gate ID
        ax.text(
            gx + gate_w / 2,
            gate_y + gate_h * 0.62,
            gate_id,
            ha="center",
            va="center",
            fontsize=14,
            fontweight="bold",
            color=TEXT_PRIMARY,
        )

        # Gate label
        ax.text(
            gx + gate_w / 2,
            gate_y + gate_h * 0.25,
            gate_label,
            ha="center",
            va="center",
            fontsize=7,
            color=TEXT_SECONDARY,
        )

    # Arrow between phases
    if i < len(PHASES) - 1:
        arrow_x = px + pw + 0.005
        arrow_end = phase_x_starts[i + 1] - 0.005
        ax.annotate(
            "",
            xy=(arrow_end, phase_y + phase_h / 2),
            xytext=(arrow_x, phase_y + phase_h / 2),
            arrowprops={
                "arrowstyle": "->,head_width=0.15,head_length=0.08",
                "color": TEXT_MUTED,
                "lw": 1.2,
            },
        )

# ── Bottom: sector badges ──────────────────────────────────────
sectors = [
    ("ESA", "Aerospace"),
    ("EDP SCADA", "Energy"),
    ("FRED", "Financial"),
    ("CICIDS", "Defence"),
]
badge_y = 0.06
badge_w = 0.12
badge_h = 0.08
badge_start = 0.5 - (len(sectors) * (badge_w + 0.025)) / 2

for k, (code, label) in enumerate(sectors):
    bx = badge_start + k * (badge_w + 0.025)
    badge = FancyBboxPatch(
        (bx, badge_y),
        badge_w,
        badge_h,
        boxstyle="round,pad=0.005",
        facecolor=CARD_BG,
        edgecolor=BORDER_LIGHT,
        linewidth=0.7,
    )
    ax.add_patch(badge)
    ax.text(
        bx + badge_w / 2,
        badge_y + badge_h * 0.58,
        code,
        ha="center",
        va="center",
        fontsize=7.5,
        fontweight="bold",
        color=TEXT_PRIMARY,
    )
    ax.text(
        bx + badge_w / 2,
        badge_y + badge_h * 0.18,
        label,
        ha="center",
        va="center",
        fontsize=5.5,
        color=TEXT_MUTED,
    )

# ── Branding ────────────────────────────────────────────────────
ax.text(
    0.97,
    0.02,
    "ShockBridge Pulse",
    ha="right",
    va="bottom",
    fontsize=6,
    color=TEXT_MUTED,
    alpha=0.6,
)

# ── Save ────────────────────────────────────────────────────────
out = "figures/darp_architecture_linkedin.png"
fig.savefig(out, dpi=DPI, bbox_inches="tight", pad_inches=0.02, facecolor=BG)
print(f"Saved: {out} ({WIDTH_PX}x{HEIGHT_PX}px)")

plt.close()
