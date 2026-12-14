#!/usr/bin/env python3
"""Generate publication-quality figures for SOVEREIGN-OPS-2.0.

Produces the SEES pipeline diagram (PDF and PNG).  It contains no
empirical results.

The result figures of releases up to 2.1.4 were removed with the withdrawn
results (see CORRECTIONS.md).

Usage:
    uv run --locked --with matplotlib python scripts/generate_figures.py [--output-dir figures]
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Final

import matplotlib
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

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
PILLAR4: Final = "#6a1b9a"  # Fourth SEES pillar: deep purple

SECT_AERO_LIGHT: Final = "#bbdefb"
SECT_ENRG_LIGHT: Final = "#c8e6c9"
SECT_FIN_LIGHT: Final = "#ffe0b2"
PILLAR4_LIGHT: Final = "#e1bee7"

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
# SEES Evidence Fusion Pipeline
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
            PILLAR4,
            PILLAR4_LIGHT,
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
        color=PILLAR4,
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
# Main
# ═══════════════════════════════════════════════════════════════════


def main() -> None:
    """Generate the SEES pipeline diagram."""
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
    fig_sees_pipeline(args.output_dir)
    print(f"\nAll figures saved to {args.output_dir}/")


if __name__ == "__main__":
    main()
