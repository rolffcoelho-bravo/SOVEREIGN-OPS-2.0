#!/usr/bin/env python3
"""Generate publication-quality figures for SOVEREIGN-OPS-2.0.

Produces PDF and PNG figures for the scientific paper and README:
  1. DARP 10-Gate Architecture (flowchart)
  2. SACP Regime Partitioning (VIX z-score regime distribution)
  3. Airy vs Haar JSD Comparison (bar chart)
  4. CDTV Transfer Matrix (heatmap, pre- and post-SACP)
  5. SACP Threshold Compression (before/after bar chart)
  6. SEES Evidence Fusion Pipeline (schematic)
  7. DARP Gated Progress (horizontal bars)
  8. Methodology Comparison Matrix (heatmap)

Usage:
    python -I scripts/generate_figures.py [--output-dir figures]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Final

import matplotlib
import matplotlib.colors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import FancyBboxPatch

matplotlib.use("Agg")  # headless rendering

# ---------------------------------------------------------------------------
# Design system — cohesive palette (colorblind-safe, WCAG AA)
# ---------------------------------------------------------------------------
SLATE: Final = "#1e293b"
STONE_600: Final = "#57534e"
BLUE_600: Final = "#2563eb"
BLUE_400: Final = "#60a5fa"
EMERALD_500: Final = "#10b981"
AMBER_500: Final = "#f59e0b"
ROSE_500: Final = "#f43f5e"
VIOLET_500: Final = "#8b5cf6"
CYAN_500: Final = "#06b6d4"
GRAY_100: Final = "#f3f4f6"
GRAY_200: Final = "#e5e7eb"
GRAY_300: Final = "#d1d5db"
GRAY_400: Final = "#9ca3af"
GRAY_700: Final = "#374151"
WHITE: Final = "#ffffff"
BG_LIGHT: Final = "#fafafa"

# Sector palette
SECT_AERO: Final = "#1565c0"
SECT_ENRG: Final = "#2e7d32"
SECT_FIN: Final = "#e65100"
SECT_CYB: Final = "#6a1b9a"

# Regime palette
REGIME_CALM: Final = "#43a047"
REGIME_ELEV: Final = "#fdd835"
REGIME_STRESS: Final = "#ff9800"
REGIME_CRISIS: Final = "#e53935"

PASS_GREEN: Final = "#0d904f"  # noqa: S105
FAIL_RED: Final = "#d32f2f"

# Categorical palette (8 hues, colorblind-safe ordering)
CAT_PALETTE: Final = [
    BLUE_600,
    EMERALD_500,
    AMBER_500,
    ROSE_500,
    VIOLET_500,
    CYAN_500,
    "#d97706",
    "#6366f1",
]

EVIDENCE: Final = Path(__file__).resolve().parent.parent / "evidence"


def _apply_style(fig: Figure) -> None:
    """Apply publication typography and layout to a figure."""
    for ax in fig.get_axes():
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(GRAY_300)
        ax.spines["bottom"].set_color(GRAY_300)
        ax.tick_params(colors=GRAY_700, labelsize=9)
        ax.xaxis.label.set_color(GRAY_700)
        ax.yaxis.label.set_color(GRAY_700)
        ax.title.set_color(SLATE)


def _save(fig: Figure, name: str, output_dir: Path) -> None:
    """Save figure as PDF (paper) + PNG (README/web)."""
    for fmt in ("pdf", "png"):
        path = output_dir / f"{name}.{fmt}"
        fig.savefig(
            path,
            format=fmt,
            dpi=300,
            bbox_inches="tight",
            facecolor=WHITE,
            edgecolor="none",
        )
    plt.close(fig)
    print(f"  ✓ {name}.pdf / .png")


# ---------------------------------------------------------------------------
# Figure 1: DARP 10-Gate Architecture
# ---------------------------------------------------------------------------


def fig_darp_architecture(output_dir: Path) -> None:
    """Flowchart of the DARP 10-gate development framework."""
    fig, ax = plt.subplots(figsize=(16, 5))
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 5)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)

    phases = [
        (
            "Phase I\nData Integrity",
            [("G0", "Schema"), ("G1", "Source"), ("G2", "Hash")],
            "#e3f2fd",
            SECT_AERO,
        ),
        (
            "Phase II\nSpectral Analysis",
            [("G3", "Wavelet"), ("G4", "Entropy"), ("G5", "SEES")],
            "#e8f5e9",
            SECT_ENRG,
        ),
        (
            "Phase III\nTemporal Tracking",
            [("G6", "CUSUM"), ("G7", "PAM"), ("G8", "ASRD")],
            "#fff3e0",
            SECT_FIN,
        ),
        ("Phase IV\nTransfer Validation", [("G9", "CDTV")], "#f3e5f5", SECT_CYB),
    ]

    gw = 1.2  # gate box width
    gs = 0.15  # gap between gate boxes inside a phase
    phase_pad = 0.25  # padding inside phase box
    phase_gap = 0.25  # gap between phase boxes

    x = 0.1
    for idx, (phase_name, gates, bg_color, border_color) in enumerate(phases):
        w = len(gates) * gw + (len(gates) - 1) * gs + 2 * phase_pad
        rect = FancyBboxPatch(
            (x, 0.5),
            w,
            3.8,
            boxstyle="round,pad=0.15",
            facecolor=bg_color,
            edgecolor=border_color,
            linewidth=1.5,
        )
        ax.add_patch(rect)
        ax.text(
            x + w / 2,
            4.0,
            phase_name,
            ha="center",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=border_color,
        )
        for i, (gate_id, gate_name) in enumerate(gates):
            gx = x + phase_pad + i * (gw + gs)
            gate_rect = FancyBboxPatch(
                (gx, 1.0),
                gw,
                2.2,
                boxstyle="round,pad=0.1",
                facecolor=WHITE,
                edgecolor=border_color,
                linewidth=1.0,
            )
            ax.add_patch(gate_rect)
            ax.text(
                gx + gw / 2,
                2.5,
                gate_id,
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold",
                color=border_color,
            )
            ax.text(
                gx + gw / 2, 1.5, gate_name, ha="center", va="center", fontsize=8, color=GRAY_700
            )
        if idx < len(phases) - 1:
            ax.annotate(
                "",
                xy=(x + w + 0.2, 2.4),
                xytext=(x + w, 2.4),
                arrowprops={"arrowstyle": "->", "color": GRAY_400, "lw": 1.5},
            )
        x += w + phase_gap

    ax.set_title(
        "DARP: Domain-Aware Reliability Protocol — 10-Gate Architecture",
        fontsize=13,
        fontweight="bold",
        pad=10,
        color=SLATE,
    )
    _save(fig, "darp_architecture", output_dir)


# ---------------------------------------------------------------------------
# Figure 2: SACP Regime Analysis (3-panel)
# ---------------------------------------------------------------------------


def fig_sacp_regimes(output_dir: Path) -> None:
    """VIX z-score regime distribution, per-regime thresholds, and Hill indices."""
    sacp_path = EVIDENCE / "sacp" / "sacp_validation_summary.json"
    with open(sacp_path) as f:
        sacp = json.load(f)

    regimes = sacp["regime_partition"]
    labels = regimes["labels"]
    counts = [regimes["counts"][lbl] for lbl in labels]
    fractions = [regimes["fractions"][lbl] for lbl in labels]
    thresholds = [sacp["regime_thresholds"].get(lbl, 0) for lbl in labels]
    hills = [sacp["regime_hill_indices"].get(lbl, 0) for lbl in labels]
    colors = [REGIME_CALM, REGIME_ELEV, REGIME_STRESS, REGIME_CRISIS]

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))

    # (a) Regime distribution
    ax = axes[0]
    bars = ax.bar(labels, counts, color=colors, edgecolor=WHITE, linewidth=1.2)
    for bar, frac in zip(bars, fractions, strict=False):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 10,
            f"{100 * frac:.1f}%",
            ha="center",
            va="bottom",
            fontsize=9,
            fontweight="bold",
            color=SLATE,
        )
    ax.set_ylabel("Sample Count")
    ax.set_title("(a) VIX Regime Distribution", fontweight="bold", color=SLATE)
    ax.set_facecolor(BG_LIGHT)
    ax.grid(axis="y", color=GRAY_200, linewidth=0.5)

    # (b) Per-regime thresholds
    ax = axes[1]
    bars = ax.bar(labels, thresholds, color=colors, edgecolor=WHITE, linewidth=1.2)
    ax.axhline(y=1.3089, color=SECT_AERO, linestyle="--", linewidth=1, alpha=0.7, label="ESA thr.")
    ax.axhline(y=1.5084, color=SECT_ENRG, linestyle="--", linewidth=1, alpha=0.7, label="EDP thr.")
    ax.axhline(
        y=1.4093,
        color=SECT_CYB,
        linestyle="--",
        linewidth=1,
        alpha=0.7,
        label="CICIDS thr.",
    )
    for bar, thr in zip(bars, thresholds, strict=False):
        if thr > 0:
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.05,
                f"{thr:.2f}",
                ha="center",
                va="bottom",
                fontsize=8,
                fontweight="bold",
                color=SLATE,
            )
    ax.set_ylabel("Conformal Threshold")
    ax.set_title("(b) Per-Regime Thresholds", fontweight="bold", color=SLATE)
    ax.legend(fontsize=7, loc="upper left")
    ax.set_facecolor(BG_LIGHT)
    ax.grid(axis="y", color=GRAY_200, linewidth=0.5)

    # (c) Hill tail indices
    ax = axes[2]
    hills_display = [min(h, 15) for h in hills]
    bars = ax.bar(labels, hills_display, color=colors, edgecolor=WHITE, linewidth=1.2)
    ax.axhline(
        y=sacp["mean_infrastructure_alpha"],
        color=GRAY_700,
        linestyle="--",
        linewidth=1.5,
        label=f"Infra. mean α={sacp['mean_infrastructure_alpha']:.1f}",
    )
    for bar, h, _hd in zip(bars, hills, hills_display, strict=False):
        label = f"{h:.1f}" if h < 15 else f"{h:.0f}+"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.2,
            label,
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color=SLATE,
        )
    ax.set_ylabel("Hill Tail Index (α)")
    ax.set_title("(c) Tail-Index Characterisation", fontweight="bold", color=SLATE)
    ax.legend(fontsize=8)
    ax.set_facecolor(BG_LIGHT)
    ax.grid(axis="y", color=GRAY_200, linewidth=0.5)

    fig.suptitle(
        "SACP: Sector-Adaptive Calibration Protocol — FRED Market Data",
        fontsize=13,
        fontweight="bold",
        y=1.02,
        color=SLATE,
    )
    fig.tight_layout()
    _save(fig, "sacp_regime_analysis", output_dir)


# ---------------------------------------------------------------------------
# Figure 3: Airy vs Haar JSD Comparison
# ---------------------------------------------------------------------------


def fig_jsd_comparison(output_dir: Path) -> None:
    """Grouped bar chart comparing Airy and Haar wavelet spectral sensitivity."""
    orig_path = EVIDENCE / "real_fred" / "validation_summary.json"
    with open(orig_path) as f:
        orig = json.load(f)

    sectors = ["FRED\n(Real Data)", "ESA-AD v2", "EDP-SCADA v2", "CICIDS-2017"]
    airy_jsds = [orig["fred_airy_jsd"], 0.3494, 0.3296, 0.1532]
    haar_jsds = [orig["fred_haar_jsd"], 0.1930, 0.1874, 0.1322]
    ratios = [a / max(h, 1e-10) for a, h in zip(airy_jsds, haar_jsds, strict=False)]
    sector_colors = [SECT_FIN, SECT_AERO, SECT_ENRG, SECT_CYB]

    x = np.arange(len(sectors))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(
        x - width / 2,
        airy_jsds,
        width,
        label="Airy Wavelet (GMW β=3, γ=3)",
        color=BLUE_600,
        edgecolor=WHITE,
        linewidth=1,
    )
    ax.bar(
        x + width / 2,
        haar_jsds,
        width,
        label="Haar Wavelet",
        color=GRAY_400,
        edgecolor=WHITE,
        linewidth=1,
    )

    for i, r in enumerate(ratios):
        y_max = max(airy_jsds[i], haar_jsds[i])
        ax.text(
            x[i],
            y_max + 0.015,
            f"{r:.2f}×",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
            color=sector_colors[i],
        )

    ax.axvspan(-0.5, 0.5, alpha=0.08, color=SECT_FIN)
    ax.text(
        0,
        max(airy_jsds[0], haar_jsds[0]) + 0.045,
        "REAL DATA",
        ha="center",
        va="bottom",
        fontsize=8,
        fontweight="bold",
        color=SECT_FIN,
        style="italic",
    )

    ax.set_ylabel("Jensen-Shannon Divergence (JSD)")
    ax.set_title(
        "Airy vs Haar Wavelet Spectral Sensitivity Across Domains", fontweight="bold", color=SLATE
    )
    ax.set_xticks(x)
    ax.set_xticklabels(sectors)
    ax.legend(loc="upper right")
    ax.set_facecolor(BG_LIGHT)
    ax.grid(axis="y", color=GRAY_200, linewidth=0.5)
    ax.set_ylim(0, max(airy_jsds) * 1.3)

    _apply_style(fig)
    fig.tight_layout()
    _save(fig, "airy_vs_haar_jsd", output_dir)


# ---------------------------------------------------------------------------
# Figure 4: CDTV Transfer Matrix (Pre/Post SACP)
# ---------------------------------------------------------------------------


def fig_cdtv_heatmap(output_dir: Path) -> None:
    """Side-by-side CDTV pillar heatmaps: before and after SACP calibration."""
    domains = ["FRED", "ESA", "EDP", "CICIDS"]
    domain_colors = [SECT_FIN, SECT_AERO, SECT_ENRG, SECT_CYB]

    # Pre-SACP: from evidence/real_fred
    pre_sacp = np.array(
        [
            [5, 4, 4, 4],  # FRED
            [4, 5, 5, 4],  # ESA
            [4, 5, 5, 5],  # EDP
            [4, 4, 5, 5],  # CICIDS
        ],
        dtype=float,
    )

    # Post-SACP: from evidence/sacp
    post_sacp = np.array(
        [
            [5, 5, 4, 4],  # FRED (SACP) — ESA now 5/5
            [5, 5, 4, 4],  # ESA
            [4, 4, 5, 4],  # EDP
            [4, 4, 4, 5],  # CICIDS
        ],
        dtype=float,
    )

    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, data, title in [
        (axes[0], pre_sacp, "(a) Before SACP"),
        (axes[1], post_sacp, "(b) After SACP"),
    ]:
        # Custom: 4=partial(amber), 5=full(green)
        ax.imshow(data, cmap="RdYlGn", vmin=3, vmax=5, aspect="equal")
        ax.set_xticks(range(4))
        ax.set_yticks(range(4))
        ax.set_xticklabels(domains, fontsize=9)
        ax.set_yticklabels(domains, fontsize=9)
        for i in range(4):
            for j in range(4):
                val = int(data[i, j])
                color = WHITE if val == 5 else "black"
                verdict = "✓" if val == 5 else "△"
                ax.text(
                    j,
                    i,
                    f"{verdict}\n{val}/5",
                    ha="center",
                    va="center",
                    fontsize=10,
                    fontweight="bold",
                    color=color,
                )
        ax.set_title(title, fontweight="bold", fontsize=11, color=SLATE)
        for tick, c in zip(ax.get_xticklabels(), domain_colors, strict=False):
            tick.set_color(c)
            tick.set_fontweight("bold")
        for tick, c in zip(ax.get_yticklabels(), domain_colors, strict=False):
            tick.set_color(c)
            tick.set_fontweight("bold")

    fig.suptitle(
        "CDTV Cross-Domain Transfer Validation Matrix",
        fontsize=13,
        fontweight="bold",
        color=SLATE,
        y=1.02,
    )
    fig.subplots_adjust(wspace=0.4)
    _save(fig, "cdtv_transfer_matrix", output_dir)


# ---------------------------------------------------------------------------
# Figure 5: SACP Threshold Compression
# ---------------------------------------------------------------------------


def fig_threshold_compression(output_dir: Path) -> None:
    """Horizontal bar: uncalibrated vs SACP thresholds vs infrastructure."""
    sacp_path = EVIDENCE / "sacp" / "sacp_validation_summary.json"
    with open(sacp_path) as f:
        sacp = json.load(f)
    orig_path = EVIDENCE / "real_fred" / "validation_summary.json"
    with open(orig_path) as f:
        orig = json.load(f)

    fig, ax = plt.subplots(figsize=(10, 5))
    domain_labels = [
        "FRED\n(uncalibrated)",
        "FRED\n(SACP calm)",
        "FRED\n(SACP effective)",
        "ESA-AD v2",
        "EDP-SCADA v2",
        "CICIDS-2017",
    ]
    thresholds = [
        orig["fred_conformal_threshold"],
        sacp["regime_thresholds"]["calm"],
        sacp["sacp_effective_threshold"],
        1.3089,
        1.5084,
        1.4093,
    ]
    colors = [
        "#ffcdd2",
        REGIME_CALM,
        SECT_FIN,
        SECT_AERO,
        SECT_ENRG,
        SECT_CYB,
    ]
    bars = ax.barh(
        domain_labels, thresholds, color=colors, edgecolor=WHITE, linewidth=1.2, height=0.6
    )
    for bar, thr in zip(bars, thresholds, strict=False):
        ax.text(
            thr + 0.05,
            bar.get_y() + bar.get_height() / 2,
            f"{thr:.4f}",
            va="center",
            fontsize=9,
            fontweight="bold",
            color=SLATE,
        )

    ax.axvspan(1.2, 1.8, alpha=0.1, color=PASS_GREEN)
    ax.text(
        1.5,
        -0.6,
        "Convergence\nZone",
        ha="center",
        va="top",
        fontsize=8,
        color=PASS_GREEN,
        fontweight="bold",
        style="italic",
    )

    ax.annotate(
        "",
        xy=(sacp["sacp_effective_threshold"], 1.5),
        xytext=(orig["fred_conformal_threshold"], 0.5),
        arrowprops={
            "arrowstyle": "->",
            "color": FAIL_RED,
            "lw": 2,
            "connectionstyle": "arc3,rad=-0.2",
        },
    )
    ax.text(
        2.3,
        1.2,
        f"SACP\n{sacp['sacp_compression_ratio']:.1f}× compression",
        fontsize=9,
        color=FAIL_RED,
        fontweight="bold",
        ha="center",
    )

    ax.set_xlabel("Conformal Decision Threshold")
    ax.set_title(
        "SACP Threshold Normalisation: Financial → Infrastructure Convergence",
        fontweight="bold",
        color=SLATE,
    )
    ax.set_facecolor(BG_LIGHT)
    ax.grid(axis="x", color=GRAY_200, linewidth=0.5)
    ax.invert_yaxis()

    _apply_style(fig)
    fig.tight_layout()
    _save(fig, "sacp_threshold_compression", output_dir)


# ---------------------------------------------------------------------------
# Figure 6: SEES Evidence Fusion Pipeline
# ---------------------------------------------------------------------------


def fig_sees_pipeline(output_dir: Path) -> None:
    """Schematic of the 3-pillar SEES evidence fusion with Dempster-Shafer."""
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)

    pillars = [
        ("Pillar 1\nAiry Wavelet\nSpectral\nDivergence", BLUE_600, 1.0),
        ("Pillar 2\nRényi\nEntropy\nDivergence", SECT_ENRG, 4.0),
        ("Pillar 3\nConformal\nPrediction\nSets", SECT_CYB, 7.0),
    ]
    for label, color, x_pos in pillars:
        rect = FancyBboxPatch(
            (x_pos, 1.5),
            2.0,
            2.2,
            boxstyle="round,pad=0.1",
            facecolor=color,
            edgecolor="none",
            linewidth=1.5,
            alpha=0.85,
        )
        ax.add_patch(rect)
        ax.text(
            x_pos + 1.0,
            2.6,
            label,
            ha="center",
            va="center",
            fontsize=8,
            fontweight="bold",
            color=WHITE,
        )

    fusion_rect = FancyBboxPatch(
        (9.5, 1.0),
        2.0,
        2.8,
        boxstyle="round,pad=0.15",
        facecolor="#ff6f00",
        edgecolor="none",
        linewidth=2,
    )
    ax.add_patch(fusion_rect)
    ax.text(
        10.5,
        2.8,
        "Dempster–Shafer\nFusion",
        ha="center",
        va="center",
        fontsize=9,
        fontweight="bold",
        color=WHITE,
    )
    ax.text(
        10.5,
        1.8,
        "SEES\nScore",
        ha="center",
        va="center",
        fontsize=10,
        fontweight="bold",
        color=WHITE,
    )

    for x_start in [3.0, 6.0, 9.0]:
        ax.annotate(
            "",
            xy=(min(x_start + 0.5, 9.5), 2.4),
            xytext=(x_start, 2.4),
            arrowprops={"arrowstyle": "->", "color": GRAY_400, "lw": 1.5},
        )

    ax.set_title(
        "SEES: Spectral-Entropic Evidence Synthesis Pipeline",
        fontsize=13,
        fontweight="bold",
        pad=10,
        color=SLATE,
    )
    _save(fig, "sees_pipeline", output_dir)


# ---------------------------------------------------------------------------
# Figure 7: DARP Gate Progress (bar chart)
# ---------------------------------------------------------------------------


def fig_gate_progress(output_dir: Path) -> None:
    """Horizontal bar chart showing gate progression with test counts."""
    gates = ["G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9"]
    tests = [38, 72, 110, 169, 199, 365, 410, 548, 802, 882]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.barh(
        gates[::-1], tests[::-1], color=EMERALD_500, height=0.6, edgecolor=WHITE, linewidth=0.5
    )
    for bar_obj, t in zip(bars, tests[::-1], strict=False):
        ax.text(
            bar_obj.get_width() + 5,
            bar_obj.get_y() + bar_obj.get_height() / 2,
            f"{t} tests",
            va="center",
            ha="left",
            fontsize=9,
            color=GRAY_700,
            fontweight="medium",
        )

    ax.set_xlabel("Cumulative Test Count", fontsize=10, fontweight="medium")
    ax.set_title(
        "DARP Gated Development Progress — All 10 Gates Complete",
        fontsize=14,
        fontweight="bold",
        pad=15,
        color=SLATE,
    )
    ax.set_xlim(0, max(tests) * 1.2)

    _apply_style(fig)
    _save(fig, "gate_progress", output_dir)


# ---------------------------------------------------------------------------
# Figure 8: Methodology Comparison Matrix
# ---------------------------------------------------------------------------


def fig_methodology_comparison(output_dir: Path) -> None:
    """Heatmap comparing DARP statistical approach vs. standard practices."""
    methods = [
        "Significance Testing",
        "FWER Control",
        "Effect Size",
        "Bootstrap CI",
        "Rank Stability",
        "Cryptographic Provenance",
        "Domain Isolation",
        "Abstention-Aware Eval",
        "Cross-Domain Transfer",
        "Sector-Adaptive Calibration",
    ]
    approaches = ["Standard\nPractice", "Advanced\nML Eval", "DARP\n(This Work)"]
    # 0=absent, 1=partial, 2=full
    matrix = np.array(
        [
            [2, 2, 2],  # Significance
            [0, 1, 2],  # FWER
            [0, 2, 2],  # Effect size
            [0, 1, 2],  # Bootstrap CI
            [0, 0, 2],  # Rank stability
            [0, 0, 2],  # Crypto provenance
            [0, 0, 2],  # Domain isolation
            [0, 0, 2],  # Abstention-aware
            [0, 0, 2],  # Cross-domain transfer (CDTV)
            [0, 0, 2],  # Sector-adaptive calibration (SACP)
        ]
    )

    fig, ax = plt.subplots(figsize=(8, 7))
    cmap = matplotlib.colors.ListedColormap([GRAY_200, AMBER_500, EMERALD_500])
    bounds = [-0.5, 0.5, 1.5, 2.5]
    norm = matplotlib.colors.BoundaryNorm(bounds, cmap.N)
    ax.imshow(matrix, cmap=cmap, norm=norm, aspect="auto")

    ax.set_xticks(range(len(approaches)))
    ax.set_xticklabels(approaches, fontsize=10, fontweight="medium")
    ax.set_yticks(range(len(methods)))
    ax.set_yticklabels(methods, fontsize=9)

    labels_map = {0: "—", 1: "partial", 2: "✓"}
    for i in range(len(methods)):
        for j in range(len(approaches)):
            color = WHITE if matrix[i, j] >= 1 else GRAY_400
            ax.text(
                j,
                i,
                labels_map[matrix[i, j]],
                ha="center",
                va="center",
                fontsize=10,
                fontweight="bold",
                color=color,
            )

    ax.set_title(
        "Methodological Comparison — DARP vs. Standard Approaches",
        fontsize=13,
        fontweight="bold",
        pad=15,
        color=SLATE,
    )
    legend_elements = [
        mpatches.Patch(facecolor=GRAY_200, label="Absent", edgecolor=GRAY_300),
        mpatches.Patch(facecolor=AMBER_500, label="Partial"),
        mpatches.Patch(facecolor=EMERALD_500, label="Full Support"),
    ]
    ax.legend(
        handles=legend_elements,
        loc="upper left",
        bbox_to_anchor=(0, -0.08),
        ncol=3,
        fontsize=9,
        frameon=False,
    )
    ax.tick_params(top=True, bottom=False, labeltop=True, labelbottom=False)
    for edge in ["top", "bottom", "left", "right"]:
        ax.spines[edge].set_visible(False)
    ax.set_xticks([x - 0.5 for x in range(1, len(approaches))], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, len(methods))], minor=True)
    ax.grid(which="minor", color=WHITE, linewidth=2)
    ax.tick_params(which="minor", size=0)

    fig.tight_layout()
    _save(fig, "methodology_comparison", output_dir)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SOVEREIGN-OPS figures")
    parser.add_argument("--output-dir", default="figures", help="Output directory for figures")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    generators = [
        ("DARP Architecture", fig_darp_architecture),
        ("SACP Regime Analysis", fig_sacp_regimes),
        ("JSD Comparison", fig_jsd_comparison),
        ("CDTV Transfer Matrix", fig_cdtv_heatmap),
        ("Threshold Compression", fig_threshold_compression),
        ("SEES Pipeline", fig_sees_pipeline),
        ("Gate Progress", fig_gate_progress),
        ("Methodology Comparison", fig_methodology_comparison),
    ]

    for name, func in generators:
        print(f"  Generating {name}...", end=" ", flush=True)
        func(output_dir)
        print("done")

    print(f"\n  {len(generators)} figures saved to {output_dir}/")
    print("  Formats: PDF (publication) + PNG (web/readme)")


if __name__ == "__main__":
    main()
