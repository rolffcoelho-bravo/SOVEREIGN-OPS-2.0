# arXiv Submission Guide — SOVEREIGN OPS 2.0

## Pre-Submission Checklist

- [x] Paper compiles with zero warnings (13 pages, pdflatex)
- [x] All figures embedded as PDF vector graphics (no raster dependencies)
- [x] Bibliography inline (`thebibliography` environment — no .bib/.bbl needed)
- [x] Standard `article` document class (no custom .cls or .sty)
- [x] Figure paths flattened for arXiv's flat directory structure
- [x] Submission package: `arxiv_submission.zip` (108 KB)

## Package Contents

| File | Description |
|---|---|
| `darp_paper.tex` | Main source (figure paths flattened to current directory) |
| `darp_architecture.pdf` | Fig. 1: DARP 10-gate architecture |
| `sees_pipeline.pdf` | Fig. 2: SEES evidence synthesis pipeline |
| `airy_vs_haar_jsd.pdf` | Fig. 3: Airy vs Haar JSD bar chart |
| `cdtv_transfer_matrix.pdf` | Fig. 4: Pre-SACP CDTV transfer heatmap |
| `sacp_threshold_compression.pdf` | Fig. 5: SACP threshold landscape |
| `sacp_regime_analysis.pdf` | Fig. 6: SACP regime partitioning |

## Step-by-Step Upload

### 1. Create an arXiv Account (if you don't have one)

Go to https://arxiv.org/user/register and register. You'll need:
- An institutional email (preferred) or any valid email
- Wait for approval (can take 1–2 business days for new accounts)

### 2. Start a New Submission

1. Go to https://arxiv.org/submit
2. Click **"Start New Submission"**
3. Accept the submission terms

### 3. Choose Categories

**Primary category:** `cs.LG` (Machine Learning)

**Cross-list categories** (select all that apply):
- `cs.AI` (Artificial Intelligence)
- `cs.CR` (Cryptography and Security) — for the defense/cybersecurity sector
- `stat.ML` (Machine Learning — Statistics)
- `eess.SP` (Signal Processing) — for the wavelet analysis

### 4. Upload Source Files

1. Select **"Upload Files"**
2. Upload `arxiv_submission.zip` (the zip I prepared — 108 KB)
3. arXiv will auto-detect `darp_paper.tex` as the main file
4. Click **"Process"** — arXiv will compile it with their TeX system
5. **Preview the PDF** — verify all 6 figures render and all 13 pages look correct

If compilation fails:
- arXiv uses TeX Live 2023 — same as what compiled locally
- The paper uses only standard packages: `amsmath`, `amssymb`, `booktabs`, `hyperref`, `cleveref`, `graphicx`, `xcolor`, `geometry`, `enumitem`, `tabularx`
- No custom fonts or special dependencies

### 5. Fill in Metadata

**Title:**
```
Domain-Aware Reliability Protocol (DARP): Abstention-First Anomaly Detection with Sector-Adaptive Calibration Across Four Critical Infrastructure Sectors
```

**Authors:**
```
Rodolfo Pereira
```

**Affiliation:**
```
ShockBridge Pulse Research Lab
```

**Abstract:** Copy from the paper's `\begin{abstract}` block (the one starting with "Mission-critical telemetry systems...")

**Comments:**
```
13 pages, 6 figures, 7 tables. Code and data: https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0
```

**DOI:** (leave blank — the paper hasn't been published in a journal yet)

**Journal-ref:** (leave blank)

**Report-no:** (leave blank)

### 6. Submit

1. Review the preview one final time
2. Click **"Submit"**
3. You'll receive an email with a temporary arXiv ID (e.g., `2612.XXXXX`)
4. The paper enters a moderation queue (usually 1–2 business days)
5. Once approved, it goes live at `https://arxiv.org/abs/2612.XXXXX`

### 7. After Submission

**Update the repository with the arXiv ID:**

Once you have the arXiv ID, update:
- `README.md`: add an arXiv badge
  ```markdown
  [![arXiv](https://img.shields.io/badge/arXiv-2612.XXXXX-b31b1b.svg)](https://arxiv.org/abs/2612.XXXXX)
  ```
- `CITATION.cff`: add the arXiv identifier
- `.zenodo.json`: add arXiv as a related identifier
- `paper/darp_paper.tex`: optionally add arXiv ID in a footnote on page 1

**Update Zenodo:**
- Push the v2.0.0 tag to trigger Zenodo archival
- Link the arXiv preprint to the Zenodo record

## Tips

- **Timing:** Submit early in the week (Mon–Wed) for faster moderation
- **Category:** `cs.LG` is the most appropriate primary — the paper is fundamentally about machine learning methodology applied cross-domain
- **Revisions:** You can update the paper after submission by uploading a new version at any time
- **License:** arXiv defaults to their own license; for Apache 2.0 compatibility, select **CC BY 4.0** when prompted

## Suggested Title Variants (if the full title is too long)

Short:
```
DARP: Abstention-First Cross-Sector Anomaly Detection with Sector-Adaptive Calibration
```

Medium:
```
Domain-Aware Reliability Protocol for Cross-Sector Anomaly Detection with Airy Wavelet Analysis and Conformal Prediction
```
