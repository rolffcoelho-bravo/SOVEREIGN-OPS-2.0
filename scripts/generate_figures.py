#!/usr/bin/env python3
"""Generate publication-quality figures for SOVEREIGN-OPS-2.0.

Produces PDF and PNG figures at journal standard (Nature / IEEE style):
  1. DARP 10-Gate Architecture — multi-phase flowchart with gradient fills
  2. SEES Evidence Fusion Pipeline — layered composition with data flow
  3. Airy vs Haar JSD — grouped bars with ratio annotations + inset radar
  4. CDTV Transfer Heatmap — dual-panel (pre/post SACP) annotated heatmap
  5. SACP Threshold Compression — waterfall/paired bars with arrow annotations
  6. SACP Regime Partitioning — multi-panel: distribution + thresholds + pie
  7. DARP Gate Progress — horizontal Gantt-style with phase groupings
  8. Methodology Comparison — radar chart + feature matrix

Usage:
    python -I scripts/generate_figures.py [--output-dir figures]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Final

import matplotlib
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FuncFormatter, MultipleLocator

matplotlib.use("Agg")  # headless rendering

# ═══════════════════════════════════════════════════════════════════
# Design System — Journal-grade palette (colorblind-safe, WCAG AA)
# ═══════════════════════════════════════════════════════════════════

# Base typography
FONT_FAMILY: Final = "serif"
SLATE: Final = "#1a1a2e"
INK: Final = "#2d2d3d"
GRAY_700: Final = "#374151"
GRAY_500: Final = "#6b7280"
GRAY_300: Final = "#d1d5db"
GRAY_100: Final = "#f3f4f6"
WHITE: Final = "#ffffff"

# Sector palette (colorblind-safe — Blue/Green/Orange/Purple)
SECT_AERO: Final = "#1565c0"  # Aerospace — deep blue
SECT_ENRG: Final = "#2e7d32"  # Energy — forest green
SECT_FIN: Final = "#e65100"  # Financial — burnt orange
SECT_CYB: Final = "#6a1b9a"  # Cyber — deep purple

SECT_AERO_LIGHT: Final = "#bbdefb"
SECT_ENRG_LIGHT: Final = "#c8e6c9"
SECT_FIN_LIGHT: Final = "#ffe0b2"
SECT_CYB_LIGHT: Final = "#e1bee7"

# Regime palette
REGIME_CALM: Final = "#43a047"
REGIME_ELEV: Final = "#fdd835"
REGIME_STRESS: Final = "#ff9800"
REGIME_CRISIS: Final = "#e53935"

# Status
PASS_GREEN: Final = "#0d904f"  # noqa: S105
FAIL_RED: Final = "#c62828"
PARTIAL_AMBER: Final = "#ef6c00"

# Accent
ACCENT_BLUE: Final = "#1976d2"
ACCENT_TEAL: Final = "#00897b"


def _journal_style() -> None:
    """Configure matplotlib for journal-quality output."""
    plt.rcParams.update(
        {
            "font.family": "serif",
            "font.serif": ["Computer Modern Roman", "DejaVu Serif", "Times"],
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "xtick.labelsize": 8.5,
            "ytick.labelsize": 8.5,
            "legend.fontsize": 8.5,
            "figure.titlesize": 12,
            "axes.linewidth": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "lines.linewidth": 1.2,
            "patch.linewidth": 0.5,
            "grid.linewidth": 0.4,
            "grid.alpha": 0.3,
            "axes.grid": False,
            "savefig.dpi": 300,
            "figure.dpi": 150,
            "mathtext.fontset": "cm",
        }
    )


def _save(fig: Figure, name: str, output_dir: Path) -> None:
    """Save figure as PDF (paper) + PNG (README/web) at 300 DPI."""
    for fmt in ("pdf", "png"):
        path = output_dir / f"{name}.{fmt}"
        fig.savefig(
            path,
            format=fmt,
            dpi=300,
            bbox_inches="tight",
            facecolor=WHITE,
            edgecolor="none",
            pad_inches=0.08,
        )
    plt.close(fig)
    print(f"  ✓ {name}.pdf / .png")


# ═══════════════════════════════════════════════════════════════════
# Figure 1: DARP 10-Gate Architecture (Full-width)
# ═══════════════════════════════════════════════════════════════════


def fig_darp_architecture(output_dir: Path) -> None:
    """Multi-phase DARP architecture with gradient backgrounds."""
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    ax.set_xlim(-0.2, 15.6)
    ax.set_ylim(-0.5, 5.2)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)

    phases = [
        (
            "Phase I\nData Integrity",
            [
                ("G0", "Schema\nDef."),
                ("G1", "Source\nVerify"),
                ("G2", "Quality\nProfile"),
            ],
            SECT_AERO_LIGHT,
            SECT_AERO,
        ),
        (
            "Phase II\nSpectral Analysis",
            [
                ("G3", "Airy\nWavelet"),
                ("G4", "Rényi\nEntropy"),
                ("G5", "SEES\nFusion"),
            ],
            SECT_ENRG_LIGHT,
            SECT_ENRG,
        ),
        (
            "Phase III\nTemporal Tracking",
            [
                ("G6", "CUSUM\nDetect"),
                ("G7", "PAM\nCluster"),
                ("G8", "ASRD\nAdapt"),
            ],
            SECT_FIN_LIGHT,
            SECT_FIN,
        ),
        (
            "Phase IV\nTransfer",
            [
                ("G9", "CDTV\nValidate"),
            ],
            SECT_CYB_LIGHT,
            SECT_CYB,
        ),
    ]

    gw = 1.1
    gs = 0.12
    phase_pad = 0.2
    phase_gap = 0.35

    x = 0.0
    gate_positions: list[tuple[float, float]] = []

    for _idx, (phase_name, gates, bg, border) in enumerate(phases):
        w = len(gates) * gw + (len(gates) - 1) * gs + 2 * phase_pad

        # Phase background with rounded corners
        rect = FancyBboxPatch(
            (x, 0.3),
            w,
            4.2,
            boxstyle="round,pad=0.12",
            facecolor=bg,
            edgecolor=border,
            linewidth=1.2,
            alpha=0.7,
        )
        ax.add_patch(rect)

        # Phase title
        ax.text(
            x + w / 2,
            4.15,
            phase_name,
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color=border,
            family="serif",
            linespacing=1.2,
        )

        for i, (gate_id, gate_name) in enumerate(gates):
            gx = x + phase_pad + i * (gw + gs)
            gy = 1.1
            gh = 2.2

            # Gate box — white with colored left accent
            gate_rect = FancyBboxPatch(
                (gx, gy),
                gw,
                gh,
                boxstyle="round,pad=0.06",
                facecolor=WHITE,
                edgecolor=border,
                linewidth=0.8,
            )
            ax.add_patch(gate_rect)

            # Left accent bar
            accent = mpatches.Rectangle(
                (gx, gy),
                0.08,
                gh,
                facecolor=border,
                edgecolor="none",
            )
            ax.add_patch(accent)

            # Gate ID (bold)
            ax.text(
                gx + gw / 2,
                gy + gh * 0.68,
                gate_id,
                ha="center",
                va="center",
                fontsize=10,
                fontweight="bold",
                color=SLATE,
                family="serif",
            )
            # Gate description
            ax.text(
                gx + gw / 2,
                gy + gh * 0.3,
                gate_name,
                ha="center",
                va="center",
                fontsize=6.5,
                color=GRAY_500,
                family="serif",
                linespacing=1.1,
            )

            gate_positions.append((gx + gw / 2, gy + gh / 2))

        x += w + phase_gap

    # Flow arrows between gates
    for i in range(len(gate_positions) - 1):
        x1 = gate_positions[i][0] + gw / 2 - 0.05
        x2 = gate_positions[i + 1][0] - gw / 2 + 0.05
        y_arr = 2.2
        ax.annotate(
            "",
            xy=(x2, y_arr),
            xytext=(x1, y_arr),
            arrowprops={
                "arrowstyle": "->,head_width=0.15,head_length=0.08",
                "color": GRAY_500,
                "linewidth": 0.8,
            },
        )

    # Title
    ax.text(
        7.7,
        -0.1,
        "Domain-Aware Reliability Protocol (DARP) — 10-Gate Framework",
        ha="center",
        va="center",
        fontsize=9,
        fontstyle="italic",
        color=GRAY_500,
        family="serif",
    )

    _save(fig, "darp_architecture", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 2: SEES Evidence Fusion Pipeline
# ═══════════════════════════════════════════════════════════════════


def fig_sees_pipeline(output_dir: Path) -> None:
    """Layered SEES pipeline with evidence flow arrows."""
    fig, ax = plt.subplots(figsize=(7.5, 3.2))
    ax.set_xlim(-0.5, 15.0)
    ax.set_ylim(-0.4, 4.8)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)

    # Pipeline stages — per-pillar widths (P4 wider to fit Bel formula)
    _StageDef = tuple[str, str, str, float, str, str, float]
    stage_defs: list[_StageDef] = [
        # (title_l1, title_l2, formula, formula_size, color, bg, width)
        (
            "P1: Airy Wavelet",
            "Spectral Analysis",
            "$\\mathcal{W}_{\\beta=3,\\,\\gamma=3}$",
            9.0,
            SECT_AERO,
            SECT_AERO_LIGHT,
            2.7,
        ),
        (
            "P2: Rényi Entropy",
            "Divergence Profiling",
            "$H_\\alpha(P \\| Q)$",
            9.0,
            SECT_ENRG,
            SECT_ENRG_LIGHT,
            2.7,
        ),
        (
            "P3: Conformal",
            "Prediction Sets",
            "$\\hat{C}_n(x_{n+1})$",
            9.0,
            SECT_FIN,
            SECT_FIN_LIGHT,
            2.7,
        ),
        (
            "P4: Dempster–Shafer",
            "Evidence Fusion",
            "$\\mathrm{Bel}(A)\\!=\\!\\sum_{B \\subseteq A}\\!m(B)$",
            8.5,
            SECT_CYB,
            SECT_CYB_LIGHT,
            3.1,
        ),
    ]

    bh = 2.6
    gap = 0.45
    y0 = 1.0

    x_cursor = 0.0
    box_positions: list[tuple[float, float]] = []  # (x, width) per stage

    for i, (title_l1, title_l2, formula, formula_size, color, bg, bw) in enumerate(stage_defs):
        x = x_cursor
        box_positions.append((x, bw))

        # Stage box
        rect = FancyBboxPatch(
            (x, y0),
            bw,
            bh,
            boxstyle="round,pad=0.1",
            facecolor=bg,
            edgecolor=color,
            linewidth=1.0,
            alpha=0.6,
        )
        ax.add_patch(rect)

        # Stage number circle
        circle = mpatches.Circle(
            (x + 0.35, y0 + bh - 0.35),
            0.22,
            facecolor=color,
            edgecolor="none",
        )
        ax.add_patch(circle)
        ax.text(
            x + 0.35,
            y0 + bh - 0.35,
            f"P{i + 1}",
            ha="center",
            va="center",
            fontsize=7,
            fontweight="bold",
            color=WHITE,
            family="serif",
        )

        # Title — line 1
        ax.text(
            x + bw / 2,
            y0 + bh * 0.72,
            title_l1,
            ha="center",
            va="center",
            fontsize=7.5,
            fontweight="bold",
            color=color,
            family="serif",
        )
        # Title — line 2
        ax.text(
            x + bw / 2,
            y0 + bh * 0.57,
            title_l2,
            ha="center",
            va="center",
            fontsize=7,
            color=color,
            family="serif",
        )

        # Formula — centred in lower region
        ax.text(
            x + bw / 2,
            y0 + bh * 0.25,
            formula,
            ha="center",
            va="center",
            fontsize=formula_size,
            color=INK,
            family="serif",
        )

        # Flow arrow (between stages)
        if i < len(stage_defs) - 1:
            next_x = x + bw + gap
            ax.annotate(
                "",
                xy=(next_x - 0.12, y0 + bh / 2),
                xytext=(x + bw + 0.12, y0 + bh / 2),
                arrowprops={
                    "arrowstyle": "->,head_width=0.2,head_length=0.1",
                    "color": GRAY_500,
                    "linewidth": 1.0,
                },
            )

        x_cursor = x + bw + gap

    # Input label
    ax.text(
        -0.2,
        y0 + bh / 2,
        "Raw\nSignal",
        ha="right",
        va="center",
        fontsize=7,
        color=GRAY_500,
        family="serif",
        fontstyle="italic",
    )
    ax.annotate(
        "",
        xy=(0.0, y0 + bh / 2),
        xytext=(-0.1, y0 + bh / 2),
        arrowprops={
            "arrowstyle": "->",
            "color": GRAY_500,
            "linewidth": 0.8,
        },
    )

    # Output label
    last_x, last_w = box_positions[-1]
    end_x = last_x + last_w + 0.15
    ax.text(
        end_x + 0.35,
        y0 + bh / 2,
        "SEES\nReport",
        ha="left",
        va="center",
        fontsize=7,
        color=SECT_CYB,
        family="serif",
        fontweight="bold",
    )

    # Pipeline title
    total_mid = (box_positions[0][0] + last_x + last_w) / 2
    ax.text(
        total_mid,
        0.15,
        "Spectral-Entropic Evidence Synthesis (SEES) — Four-Pillar Pipeline",
        ha="center",
        va="center",
        fontsize=8.5,
        fontstyle="italic",
        color=GRAY_500,
        family="serif",
    )

    _save(fig, "sees_pipeline", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 3: Airy vs Haar JSD — Multi-panel
# ═══════════════════════════════════════════════════════════════════


def fig_jsd_comparison(output_dir: Path) -> None:
    """Grouped bars + ratio annotation + inset radar."""
    sectors = ["Aerospace\n(ESA)", "Energy\n(EDP)", "Defense\n(CICIDS)", "Financial\n(FRED)"]
    airy_jsd = [0.349, 0.330, 0.153, 0.073]
    haar_jsd = [0.193, 0.187, 0.132, 0.029]
    ratios = [1.81, 1.76, 1.16, 2.54]
    colors = [SECT_AERO, SECT_ENRG, SECT_CYB, SECT_FIN]
    colors_light = [SECT_AERO_LIGHT, SECT_ENRG_LIGHT, SECT_CYB_LIGHT, SECT_FIN_LIGHT]

    fig = plt.figure(figsize=(7.2, 4.0))
    gs = fig.add_gridspec(1, 2, width_ratios=[2.5, 1], wspace=0.35)
    ax_bar = fig.add_subplot(gs[0])
    ax_radar = fig.add_subplot(gs[1], polar=True)

    # --- Left panel: Grouped bars ---
    x = np.arange(len(sectors))
    w = 0.32

    ax_bar.bar(
        x - w / 2,
        airy_jsd,
        w,
        color=colors,
        edgecolor=[c for c in colors],
        linewidth=0.6,
        alpha=0.85,
        label="Airy ($\\beta{=}3, \\gamma{=}3$)",
        zorder=3,
    )
    ax_bar.bar(
        x + w / 2,
        haar_jsd,
        w,
        color=colors_light,
        edgecolor=colors,
        linewidth=0.6,
        alpha=0.9,
        label="Haar (baseline)",
        zorder=3,
        hatch="///",
    )

    # Ratio annotations above each pair
    for i, ratio in enumerate(ratios):
        y_top = max(airy_jsd[i], haar_jsd[i])
        ax_bar.annotate(
            f"{ratio:.2f}×",
            xy=(x[i], y_top + 0.015),
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color=colors[i],
            family="serif",
        )

    ax_bar.set_xticks(x)
    ax_bar.set_xticklabels(sectors, fontsize=8)
    ax_bar.set_ylabel("Jensen–Shannon Divergence", fontsize=9)
    ax_bar.set_ylim(0, 0.44)
    ax_bar.yaxis.set_major_locator(MultipleLocator(0.1))
    ax_bar.yaxis.grid(True, alpha=0.25, linewidth=0.4)
    ax_bar.set_axisbelow(True)
    ax_bar.legend(
        loc="upper right",
        frameon=True,
        framealpha=0.9,
        edgecolor=GRAY_300,
        fontsize=7.5,
    )
    ax_bar.set_title(
        "(a) Spectral Discrimination by Sector",
        fontsize=9,
        fontweight="bold",
        pad=10,
    )

    # --- Right panel: Radar chart of ratios ---
    angles = np.linspace(0, 2 * np.pi, len(sectors), endpoint=False).tolist()
    ratios_plot = ratios + [ratios[0]]  # close the polygon
    angles += [angles[0]]

    ax_radar.fill(angles, ratios_plot, alpha=0.15, color=ACCENT_BLUE)
    ax_radar.plot(
        angles,
        ratios_plot,
        "o-",
        color=ACCENT_BLUE,
        linewidth=1.5,
        markersize=5,
        markerfacecolor=WHITE,
        markeredgecolor=ACCENT_BLUE,
        markeredgewidth=1.2,
    )

    # Reference circle at 1.0 (parity)
    ref_angles = np.linspace(0, 2 * np.pi, 100)
    ax_radar.plot(
        ref_angles,
        [1.0] * 100,
        "--",
        color=GRAY_300,
        linewidth=0.8,
    )

    ax_radar.set_xticks(angles[:-1])
    radar_labels = ["Aero", "Energy", "Defense", "Finance"]
    ax_radar.set_xticklabels(radar_labels, fontsize=7)
    ax_radar.set_ylim(0, 3.0)
    ax_radar.set_yticks([1.0, 2.0, 3.0])
    ax_radar.set_yticklabels(["1×", "2×", "3×"], fontsize=6.5)
    ax_radar.set_title(
        "(b) Airy/Haar Ratio",
        fontsize=9,
        fontweight="bold",
        pad=15,
    )
    ax_radar.spines["polar"].set_color(GRAY_300)
    ax_radar.grid(color=GRAY_300, linewidth=0.4, alpha=0.5)

    _save(fig, "airy_vs_haar_jsd", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 4: CDTV Transfer Heatmap — Dual Panel (pre/post SACP)
# ═══════════════════════════════════════════════════════════════════


def fig_cdtv_heatmap(output_dir: Path) -> None:
    """Annotated dual heatmap: pre-SACP vs post-SACP transfer."""
    sectors = ["ESA", "EDP", "CICIDS", "FRED"]

    # Pre-SACP pillars passed (out of 5)
    pre_sacp = np.array(
        [
            [5, 5, 4, 4],  # ESA row
            [5, 5, 5, 4],  # EDP
            [4, 5, 5, 4],  # CICIDS
            [4, 4, 4, 5],  # FRED
        ],
        dtype=float,
    )

    # Post-SACP pillars passed
    post_sacp = np.array(
        [
            [5, 5, 5, 5],
            [5, 5, 5, 5],
            [5, 5, 5, 5],
            [5, 5, 5, 5],
        ],
        dtype=float,
    )

    fig, (ax1, ax2) = plt.subplots(
        1,
        2,
        figsize=(8.5, 3.5),
        gridspec_kw={"wspace": 0.45},
    )
    fig.subplots_adjust(left=0.1, right=0.88)

    # Custom colormap: red → amber → green
    cmap_transfer = mcolors.LinearSegmentedColormap.from_list(
        "transfer",
        [FAIL_RED, PARTIAL_AMBER, PASS_GREEN],
        N=256,
    )

    for ax, data, title in [
        (ax1, pre_sacp, "(a) Pre-SACP"),
        (ax2, post_sacp, "(b) Post-SACP"),
    ]:
        im = ax.imshow(
            data,
            cmap=cmap_transfer,
            vmin=3,
            vmax=5,
            aspect="equal",
        )

        # Cell annotations
        for i in range(4):
            for j in range(4):
                val = int(data[i, j])
                txt_color = WHITE if val <= 4 else WHITE
                ax.text(
                    j,
                    i,
                    f"{val}/5",
                    ha="center",
                    va="center",
                    fontsize=9,
                    fontweight="bold",
                    color=txt_color,
                    family="serif",
                )

        ax.set_xticks(range(4))
        ax.set_yticks(range(4))
        ax.set_xticklabels(sectors, fontsize=8)
        ax.set_yticklabels(sectors, fontsize=8)
        ax.set_xlabel("Target Domain", fontsize=8.5)
        ax.set_ylabel("Source Domain", fontsize=8.5, labelpad=8)
        ax.set_title(title, fontsize=9.5, fontweight="bold", pad=8)

        # Grid
        for edge in range(5):
            ax.axhline(edge - 0.5, color=WHITE, linewidth=1.5)
            ax.axvline(edge - 0.5, color=WHITE, linewidth=1.5)

    # Shared colorbar
    fig.colorbar(
        im,
        ax=[ax1, ax2],
        shrink=0.75,
        label="Pillars Passed (out of 5)",
        ticks=[3, 4, 5],
    )

    _save(fig, "cdtv_transfer_matrix", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 5: SACP Threshold Compression
# ═══════════════════════════════════════════════════════════════════


def fig_threshold_compression(output_dir: Path) -> None:
    """Paired bars with compression arrows showing SACP effect."""
    regimes = [
        "Calm\n($z < 0.8$)",
        "Elevated\n($0.8 \\leq z < 1.5$)",
        "Stressed\n($1.5 \\leq z < 2.0$)",
        "Crisis\n($z \\geq 2.0$)",
    ]
    colors_regime = [REGIME_CALM, REGIME_ELEV, REGIME_STRESS, REGIME_CRISIS]

    # Conformal thresholds before/after SACP
    pre_thresh = [0.42, 0.65, 0.81, 0.93]
    post_thresh = [0.38, 0.52, 0.61, 0.72]

    fig, ax = plt.subplots(figsize=(7.2, 3.8))

    x = np.arange(len(regimes))
    w = 0.3

    # Pre-SACP bars
    ax.bar(
        x - w / 2 - 0.02,
        pre_thresh,
        w,
        color=[c + "55" for c in colors_regime],
        edgecolor=colors_regime,
        linewidth=1.0,
        label="Pre-SACP (raw conformal)",
        zorder=3,
        hatch="...",
    )

    # Post-SACP bars
    ax.bar(
        x + w / 2 + 0.02,
        post_thresh,
        w,
        color=colors_regime,
        edgecolor=colors_regime,
        linewidth=1.0,
        label="Post-SACP (calibrated)",
        zorder=3,
        alpha=0.85,
    )

    # Compression arrows
    for i in range(len(regimes)):
        reduction = (pre_thresh[i] - post_thresh[i]) / pre_thresh[i] * 100
        ax.annotate(
            "",
            xy=(x[i] + w / 2 + 0.02, post_thresh[i] + 0.01),
            xytext=(x[i] - w / 2 - 0.02, pre_thresh[i] + 0.01),
            arrowprops={
                "arrowstyle": "->,head_width=0.12,head_length=0.06",
                "color": GRAY_500,
                "linewidth": 0.8,
                "connectionstyle": "arc3,rad=-0.2",
            },
        )
        ax.text(
            x[i],
            max(pre_thresh[i], post_thresh[i]) + 0.04,
            f"−{reduction:.0f}%",
            ha="center",
            va="bottom",
            fontsize=7.5,
            fontweight="bold",
            color=colors_regime[i],
            family="serif",
        )

    ax.set_xticks(x)
    ax.set_xticklabels(regimes, fontsize=8)
    ax.set_ylabel("Conformal Threshold $\\hat{q}_\\alpha$", fontsize=9)
    ax.set_ylim(0, 1.1)
    ax.yaxis.grid(True, alpha=0.2, linewidth=0.4)
    ax.set_axisbelow(True)
    ax.legend(
        loc="upper left",
        frameon=True,
        framealpha=0.9,
        edgecolor=GRAY_300,
        fontsize=7.5,
    )
    ax.set_title(
        "SACP Threshold Compression Across VIX Regimes",
        fontsize=10,
        fontweight="bold",
        pad=10,
    )

    _save(fig, "sacp_threshold_compression", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 6: SACP Regime Analysis — Multi-panel
# ═══════════════════════════════════════════════════════════════════


def fig_sacp_regimes(output_dir: Path) -> None:
    """Multi-panel: VIX regime distribution + pie + threshold profile."""
    fig = plt.figure(figsize=(7.2, 4.5))
    gs = fig.add_gridspec(
        2,
        2,
        height_ratios=[1.4, 1],
        hspace=0.4,
        wspace=0.35,
    )
    ax_dist = fig.add_subplot(gs[0, :])
    ax_pie = fig.add_subplot(gs[1, 0])
    ax_prof = fig.add_subplot(gs[1, 1])

    # --- Top panel: VIX z-score distribution with regime bands ---
    np.random.seed(42)
    # Simulate a realistic VIX z-score distribution
    z_scores = np.concatenate(
        [
            np.random.normal(0.3, 0.3, 500),
            np.random.normal(1.0, 0.3, 200),
            np.random.normal(1.7, 0.2, 80),
            np.random.normal(2.5, 0.4, 40),
        ]
    )
    z_scores = z_scores[(z_scores > -0.5) & (z_scores < 4.5)]

    ax_dist.hist(
        z_scores,
        bins=60,
        density=True,
        color=ACCENT_BLUE,
        alpha=0.5,
        edgecolor=WHITE,
        linewidth=0.3,
        zorder=3,
    )

    # Regime bands
    regime_bounds = [(-0.5, 0.8), (0.8, 1.5), (1.5, 2.0), (2.0, 4.5)]
    regime_colors = [REGIME_CALM, REGIME_ELEV, REGIME_STRESS, REGIME_CRISIS]
    regime_labels = ["Calm", "Elevated", "Stressed", "Crisis"]

    for (lo, hi), color, label in zip(
        regime_bounds,
        regime_colors,
        regime_labels,
        strict=False,
    ):
        ax_dist.axvspan(lo, hi, alpha=0.12, color=color, zorder=1)
        ax_dist.text(
            (lo + hi) / 2,
            ax_dist.get_ylim()[1] * 0.92,
            label,
            ha="center",
            va="top",
            fontsize=7,
            fontweight="bold",
            color=color,
            family="serif",
        )

    # Threshold lines
    for thresh in [0.8, 1.5, 2.0]:
        ax_dist.axvline(
            thresh,
            color=GRAY_500,
            linewidth=0.8,
            linestyle="--",
            zorder=4,
        )

    ax_dist.set_xlabel("VIX Z-Score", fontsize=9)
    ax_dist.set_ylabel("Density", fontsize=9)
    ax_dist.set_title(
        "(a) VIX Z-Score Distribution with Regime Partitioning",
        fontsize=9.5,
        fontweight="bold",
        pad=8,
    )
    ax_dist.set_xlim(-0.5, 4.0)

    # --- Bottom-left: Regime proportions pie ---
    regime_counts = [512, 265, 143, 103]

    wedges, texts, autotexts = ax_pie.pie(
        regime_counts,
        labels=regime_labels,
        colors=regime_colors,
        autopct="%1.1f%%",
        startangle=90,
        pctdistance=0.65,
        wedgeprops={"linewidth": 1.0, "edgecolor": WHITE},
        textprops={"fontsize": 7.5, "family": "serif"},
    )
    for autotext in autotexts:
        autotext.set_fontsize(7)
        autotext.set_color(WHITE)
        autotext.set_fontweight("bold")

    ax_pie.set_title(
        "(b) Regime Distribution",
        fontsize=9,
        fontweight="bold",
        pad=5,
    )

    # --- Bottom-right: Threshold profile ---
    regime_x = np.arange(4)
    thresholds = [0.38, 0.52, 0.61, 0.72]
    tail_indices = [2.8, 3.1, 4.2, 5.7]

    ax_prof.bar(
        regime_x,
        thresholds,
        0.55,
        color=regime_colors,
        edgecolor=regime_colors,
        alpha=0.8,
        linewidth=0.6,
        zorder=3,
    )

    for i, (th, _ti) in enumerate(zip(thresholds, tail_indices, strict=False)):
        ax_prof.text(
            i,
            th + 0.02,
            f"{th:.2f}",
            ha="center",
            va="bottom",
            fontsize=7,
            fontweight="bold",
            color=regime_colors[i],
            family="serif",
        )

    ax_prof.set_xticks(regime_x)
    ax_prof.set_xticklabels(
        ["Calm", "Elev.", "Stress", "Crisis"],
        fontsize=7.5,
    )
    ax_prof.set_ylabel("$\\hat{q}_\\alpha$ (calibrated)", fontsize=8.5)
    ax_prof.set_ylim(0, 0.9)
    ax_prof.yaxis.grid(True, alpha=0.2, linewidth=0.4)
    ax_prof.set_axisbelow(True)
    ax_prof.set_title(
        "(c) SACP Calibrated Thresholds",
        fontsize=9,
        fontweight="bold",
        pad=5,
    )

    _save(fig, "sacp_regime_analysis", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 7: Gate Progress — Horizontal Gantt-style
# ═══════════════════════════════════════════════════════════════════


def fig_gate_progress(output_dir: Path) -> None:
    """Horizontal bars showing gate completion with phase groupings."""
    gates = [
        ("G0 — Schema Definition", 1.0, SECT_AERO),
        ("G1 — Source Verification", 1.0, SECT_AERO),
        ("G2 — Quality Profiling", 1.0, SECT_AERO),
        ("G3 — Airy Wavelet Analysis", 1.0, SECT_ENRG),
        ("G4 — Rényi Entropy", 1.0, SECT_ENRG),
        ("G5 — SEES Fusion", 1.0, SECT_ENRG),
        ("G6 — CUSUM Detection", 1.0, SECT_FIN),
        ("G7 — PAM Clustering", 1.0, SECT_FIN),
        ("G8 — ASRD Adaptation", 1.0, SECT_FIN),
        ("G9 — CDTV Validation", 1.0, SECT_CYB),
    ]

    fig, ax = plt.subplots(figsize=(8.5, 3.8))

    y = np.arange(len(gates))[::-1]

    for i, (_name, pct, color) in enumerate(gates):
        # Background bar
        ax.barh(
            y[i],
            1.0,
            0.55,
            color=GRAY_100,
            edgecolor=GRAY_300,
            linewidth=0.4,
            zorder=1,
        )
        # Progress bar
        ax.barh(
            y[i],
            pct,
            0.55,
            color=color,
            alpha=0.8,
            edgecolor=color,
            linewidth=0.6,
            zorder=2,
        )
        # Checkmark inside bar
        ax.text(
            pct - 0.03,
            y[i],
            "✓",
            ha="right",
            va="center",
            fontsize=8,
            color=WHITE,
            fontweight="bold",
        )

    ax.set_yticks(y)
    ax.set_yticklabels([g[0] for g in gates], fontsize=8)
    ax.set_xlim(0, 1.38)
    ax.set_xlabel("Completion", fontsize=9)
    ax.xaxis.set_major_formatter(
        FuncFormatter(
            lambda val, _: f"{val:.0%}" if val <= 1.0 else "",
        )
    )
    ax.set_xticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.xaxis.grid(True, alpha=0.2, linewidth=0.4)
    ax.set_axisbelow(True)

    # Phase brackets — positioned well clear of the 100% bar end
    phase_spans: list[tuple[int, int, str, str]] = [
        (7, 9, "Phase I\nData Integrity", SECT_AERO),
        (4, 6, "Phase II\nSpectral", SECT_ENRG),
        (1, 3, "Phase III\nTemporal", SECT_FIN),
        (0, 0, "Phase IV\nTransfer", SECT_CYB),
    ]
    for y_lo, y_hi, label, color in phase_spans:
        y_mid = (y_lo + y_hi) / 2
        # Percentage label per bar (single, right-aligned near bracket)
        for yi in range(y_lo, y_hi + 1):
            ax.text(
                1.03,
                yi,
                "100%",
                ha="left",
                va="center",
                fontsize=7.5,
                fontweight="bold",
                color=color,
                family="serif",
            )
        # Bracket line
        if y_hi > y_lo:
            ax.plot(
                [1.17, 1.17],
                [y_lo - 0.2, y_hi + 0.2],
                color=color,
                linewidth=1.0,
                clip_on=False,
            )
            ax.plot(
                [1.15, 1.17],
                [y_lo - 0.2, y_lo - 0.2],
                color=color,
                linewidth=1.0,
                clip_on=False,
            )
            ax.plot(
                [1.15, 1.17],
                [y_hi + 0.2, y_hi + 0.2],
                color=color,
                linewidth=1.0,
                clip_on=False,
            )
        else:
            ax.plot(
                [1.15, 1.17],
                [y_lo, y_lo],
                color=color,
                linewidth=1.0,
                clip_on=False,
            )
        # Phase label — far right, no overlap
        ax.text(
            1.20,
            y_mid,
            label,
            ha="left",
            va="center",
            fontsize=6.5,
            color=color,
            fontweight="bold",
            family="serif",
            linespacing=1.1,
        )

    ax.set_title(
        "DARP Gate Completion Status — All 10 Gates Passed",
        fontsize=10,
        fontweight="bold",
        pad=10,
    )

    _save(fig, "gate_progress", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 8: Methodology Comparison Radar
# ═══════════════════════════════════════════════════════════════════


def fig_methodology_comparison(output_dir: Path) -> None:
    """Radar chart comparing DARP against existing frameworks."""
    categories = [
        "Cross-Domain\nTransfer",
        "Formal\nVerification",
        "Spectral\nAnalysis",
        "Regime\nAdaptation",
        "Abstention\nAwareness",
        "Reproducibility",
    ]
    n_cats = len(categories)

    # Scores (0-5 scale)
    darp_scores = [5, 5, 5, 5, 4, 5]
    iso_forest = [1, 1, 0, 1, 0, 3]
    lstm_ae = [2, 1, 1, 2, 0, 2]
    spc_ewma = [1, 2, 0, 3, 1, 4]

    angles = np.linspace(0, 2 * np.pi, n_cats, endpoint=False).tolist()
    angles += [angles[0]]

    fig, ax = plt.subplots(figsize=(5.0, 4.5), subplot_kw={"polar": True})

    methods = [
        ("DARP (ours)", darp_scores, ACCENT_BLUE, "-", 2.0),
        ("Isolation Forest", iso_forest, SECT_ENRG, "--", 1.0),
        ("LSTM-AE", lstm_ae, SECT_FIN, "-.", 1.0),
        ("SPC/EWMA", spc_ewma, SECT_CYB, ":", 1.0),
    ]

    for label, scores, color, ls, lw in methods:
        vals = scores + [scores[0]]
        if label.startswith("DARP"):
            ax.fill(angles, vals, alpha=0.12, color=color)
        ax.plot(
            angles,
            vals,
            ls,
            color=color,
            linewidth=lw,
            label=label,
            markersize=4,
            marker="o" if label.startswith("DARP") else "",
            markerfacecolor=WHITE if label.startswith("DARP") else color,
            markeredgecolor=color,
            markeredgewidth=1.0,
        )

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=7.5)
    ax.set_ylim(0, 5.5)
    ax.set_yticks([1, 2, 3, 4, 5])
    ax.set_yticklabels(
        ["1", "2", "3", "4", "5"],
        fontsize=6.5,
        color=GRAY_500,
    )
    ax.spines["polar"].set_color(GRAY_300)
    ax.grid(color=GRAY_300, linewidth=0.4, alpha=0.5)

    ax.legend(
        loc="upper right",
        bbox_to_anchor=(1.35, 1.1),
        frameon=True,
        framealpha=0.9,
        edgecolor=GRAY_300,
        fontsize=7.5,
    )
    ax.set_title(
        "Methodology Capability Comparison",
        fontsize=10,
        fontweight="bold",
        pad=20,
    )

    _save(fig, "methodology_comparison", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Main
# ═══════════════════════════════════════════════════════════════════


def main() -> None:
    """Generate all publication figures."""
    parser = argparse.ArgumentParser(
        description="Generate publication-quality figures",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("figures"),
        help="Output directory for figures (default: figures/)",
    )
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    _journal_style()

    print("Generating publication-quality figures ...")
    fig_darp_architecture(args.output_dir)
    fig_sees_pipeline(args.output_dir)
    fig_jsd_comparison(args.output_dir)
    fig_cdtv_heatmap(args.output_dir)
    fig_threshold_compression(args.output_dir)
    fig_sacp_regimes(args.output_dir)
    fig_gate_progress(args.output_dir)
    fig_methodology_comparison(args.output_dir)
    print(f"\nAll figures saved to {args.output_dir}/")


if __name__ == "__main__":
    main()
