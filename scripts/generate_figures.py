#!/usr/bin/env python3
"""Generate publication-quality figures for SOVEREIGN-OPS-2.0.

Produces PDF and PNG figures at journal standard (Nature / IEEE style):
  1. DARP 10-Gate Architecture: multi-phase flowchart with gradient fills
  2. SEES Evidence Fusion Pipeline: layered composition with data flow
  3. Airy vs Haar JSD: grouped bars with ratio annotations + inset radar
  4. CDTV Transfer Heatmap: dual-panel (pre/post SACP) annotated heatmap
  5. SACP Threshold Compression: waterfall/paired bars with arrow annotations
  6. SACP Regime Partitioning: multi-panel: distribution + thresholds + pie
  7. DARP Gate Progress: horizontal Gantt-style with phase groupings
  8. Methodology Comparison: radar chart + feature matrix

Usage:
    python -I scripts/generate_figures.py [--output-dir figures]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Final

import matplotlib
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FuncFormatter

matplotlib.use("Agg")  # headless rendering

# ═══════════════════════════════════════════════════════════════════
# Design System: Journal-grade palette (colorblind-safe, WCAG AA)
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

# Sector palette (colorblind-safe: Blue/Green/Orange/Purple)
SECT_AERO: Final = "#1565c0"  # Aerospace: deep blue
SECT_ENRG: Final = "#2e7d32"  # Energy: forest green
SECT_FIN: Final = "#e65100"  # Financial: burnt orange
SECT_CYB: Final = "#6a1b9a"  # Cyber: deep purple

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

            # Gate box: white with colored left accent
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
        "Domain-Aware Reliability Protocol (DARP): 10-Gate Framework",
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

    # Pipeline stages: per-pillar widths (P4 wider to fit Bel formula)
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
            "P4: Dempster-Shafer",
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

        # Title: line 1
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
        # Title: line 2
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

        # Formula: centred in lower region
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
        "Spectral-Entropic Evidence Synthesis (SEES): Four-Pillar Pipeline",
        ha="center",
        va="center",
        fontsize=8.5,
        fontstyle="italic",
        color=GRAY_500,
        family="serif",
    )

    _save(fig, "sees_pipeline", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 3: Airy vs Haar JSD: Multi-panel
# ═══════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════
# Figure 4: CDTV Transfer Heatmap: Dual Panel (pre/post SACP)
# ═══════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════
# Figure 5: SACP Threshold Compression
# ═══════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════
# Figure 6: SACP Regime Analysis: Multi-panel
# ═══════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════
# Figure 7: Gate Progress: Horizontal Gantt-style
# ═══════════════════════════════════════════════════════════════════


def fig_gate_progress(output_dir: Path) -> None:
    """Horizontal bars showing gate completion with phase groupings."""
    gates = [
        ("G0: Schema Definition", 1.0, SECT_AERO),
        ("G1: Source Verification", 1.0, SECT_AERO),
        ("G2: Quality Profiling", 1.0, SECT_AERO),
        ("G3: Airy Wavelet Analysis", 1.0, SECT_ENRG),
        ("G4: Rényi Entropy", 1.0, SECT_ENRG),
        ("G5: SEES Fusion", 1.0, SECT_ENRG),
        ("G6: CUSUM Detection", 1.0, SECT_FIN),
        ("G7: PAM Clustering", 1.0, SECT_FIN),
        ("G8: ASRD Adaptation", 1.0, SECT_FIN),
        ("G9: CDTV Validation", 1.0, SECT_CYB),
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

    # Phase brackets: positioned well clear of the 100% bar end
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
        # Phase label: far right, no overlap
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
        "DARP Gate Completion Status: All 10 Gates Passed",
        fontsize=10,
        fontweight="bold",
        pad=10,
    )

    _save(fig, "gate_progress", output_dir)


# ═══════════════════════════════════════════════════════════════════
# Figure 8: Methodology Comparison Radar
# ═══════════════════════════════════════════════════════════════════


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
    fig_gate_progress(args.output_dir)
    print(f"\nAll figures saved to {args.output_dir}/")


if __name__ == "__main__":
    main()
