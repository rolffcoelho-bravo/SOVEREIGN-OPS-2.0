# arXiv Submission Guide — First-Time Upload

> **Purpose:** Step-by-step instructions to submit the DARP paper to arXiv.
> Written for a first-time arXiv submitter.

---

## Overview

arXiv is a free, open-access preprint server. Uploading your paper there:

- Makes the research immediately citable (arXiv ID: `2612.XXXXX`)
- Establishes priority (timestamp of submission is public)
- Is standard practice before peer review — most CS/ML/Stats papers appear on arXiv first
- Does NOT prevent later journal submission (arXiv is a preprint, not a publication)

**Timeline:** First submissions require manual moderation (12–24 hours).
Subsequent submissions are usually faster.

---

## Before You Start

### What you need

| Item | Location | Status |
|------|----------|--------|
| Flattened `.tex` file | `arxiv_submission/darp_paper.tex` | Ready |
| All figure PDFs (8 figures) | `arxiv_submission/*.pdf` | Ready |
| ORCID (optional but recommended) | [orcid.org](https://orcid.org) | Create if you don't have one |

### What arXiv expects

- **Single flat directory** — no subdirectories (already done)
- **LaTeX source** — arXiv compiles it on their servers (they do NOT accept only a PDF)
- **All figures included** as PDF/PNG/EPS in the same directory
- **No `\include` or `\input` to external files** — everything in one `.tex` (already flattened)
- **Standard packages only** — arXiv's TeX Live covers all packages in the paper

### Verify the submission compiles locally

```bash
cd arxiv_submission/
pdflatex darp_paper.tex
pdflatex darp_paper.tex   # run twice for references
```

If it compiles cleanly, arXiv will compile it too.

---

## Step-by-Step Submission

### Step 1 — Create an arXiv Account

1. Go to [arxiv.org/user/register](https://arxiv.org/user/register)
2. Fill in:
   - **Name:** Rodolfo Pereira
   - **Affiliation:** ShockBridge Pulse Research Lab
   - **Email:** Use your institutional or professional email
   - **ORCID:** Add if you have one (links your publications)
3. Confirm your email
4. **First-time endorsement:** arXiv may require endorsement for new submitters.
   - Most categories auto-endorse if your email domain is recognised
   - If not, you can request endorsement from someone who has published in your chosen category
   - Endorsement is a one-time requirement

### Step 2 — Prepare the Upload Package

Create a ZIP of the submission directory:

```bash
cd arxiv_submission/
zip ../darp_arxiv_submission.zip \
  darp_paper.tex \
  airy_vs_haar_jsd.pdf \
  cdtv_transfer_matrix.pdf \
  darp_architecture.pdf \
  gate_progress.pdf \
  methodology_comparison.pdf \
  sacp_regime_analysis.pdf \
  sacp_threshold_compression.pdf \
  sees_pipeline.pdf
```

**What goes in:**
- `darp_paper.tex` — the flattened LaTeX source
- All 8 figure PDF files

**What does NOT go in:**
- `.aux`, `.log`, `.out` files (arXiv generates these)
- `darp_paper.pdf` (arXiv compiles its own PDF)
- Any `.bbl` file (unless you use BibTeX — in this paper, references are inline)

### Step 3 — Start the Submission

1. Log in at [arxiv.org](https://arxiv.org)
2. Click **Submit** (top navigation bar) or go to [arxiv.org/submit](https://arxiv.org/submit)
3. You'll go through several screens:

#### Screen 1: Type & Category

| Field | Value |
|-------|-------|
| **Submission type** | New submission |
| **Primary category** | `cs.LG` (Machine Learning) |
| **Cross-list categories** | `stat.ML` (Statistics — Machine Learning), `cs.AI` (Artificial Intelligence) |

> **Why `cs.LG`:** The paper presents a novel computational methodology
> for anomaly detection with machine learning components (wavelets,
> conformal prediction, Dempster-Shafer). This is the standard category
> for ML methodology papers.

#### Screen 2: Upload Files

1. Click **Upload Files**
2. Upload the ZIP file you created in Step 2
3. arXiv will unpack it and show you the file list
4. Verify all 8 figure PDFs and the `.tex` file are listed
5. Click **Process** — arXiv compiles the paper
6. **Check the generated PDF carefully:**
   - All figures render correctly
   - Tables are not cut off
   - Page count is correct
   - No compilation warnings in the log

#### Screen 3: Metadata

Fill in the metadata exactly:

| Field | Value |
|-------|-------|
| **Title** | Domain-Aware Reliability Protocol: A Gated Framework for Cross-Sector Anomaly Detection via Spectral-Entropic Evidence Synthesis |
| **Authors** | Rodolfo Pereira |
| **Affiliation** | ShockBridge Pulse Research Lab |
| **Abstract** | Copy from the paper's `\begin{abstract}` block |
| **Comments** | 25 pages, 8 figures, 882 tests. Software: https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0 |
| **DOI** | Leave blank (add the Zenodo DOI later via metadata update) |
| **Journal-ref** | Leave blank (this is a preprint) |
| **Report-no** | Leave blank |

> **Important:** The abstract field is plain text — strip all LaTeX commands
> (`\textbf{}`, `\emph{}`, `\alpha`, etc.) and use Unicode or ASCII equivalents.

#### Screen 4: License

| Field | Value |
|-------|-------|
| **License** | CC BY 4.0 (Creative Commons Attribution) |

> CC BY 4.0 is the standard choice for research papers. It allows anyone to
> share and adapt the work as long as they give credit. This does NOT affect
> the Apache 2.0 license on the software — they are separate.

#### Screen 5: Preview & Submit

1. Review the generated PDF one more time
2. Check all metadata fields
3. Click **Submit**

### Step 4 — Wait for Moderation

- **First submission:** Manual moderation takes 12–24 hours (sometimes up to 3 business days)
- You'll receive an email when the paper is accepted or if changes are requested
- Once accepted, the paper gets an arXiv ID: `2612.XXXXX`
- It appears in the daily listings the next business day

### Step 5 — After Acceptance

Once your paper is live:

1. **Copy the arXiv ID** (e.g., `2612.01234`)
2. **Update the README** with the arXiv badge:
   ```markdown
   [![arXiv](https://img.shields.io/badge/arXiv-2612.XXXXX-b31b1b.svg)](https://arxiv.org/abs/2612.XXXXX)
   ```
3. **Update the GitHub Release** description to include the arXiv link
4. **Update `CITATION.cff`** to include the arXiv URL
5. **Update the Zenodo metadata** (if already deposited) to link to the arXiv preprint

---

## Common Issues & Solutions

### "Missing figure" error

arXiv's compiler can't find a figure. Check that:
- Figure filenames in `\includegraphics{}` match exactly (case-sensitive)
- All PDFs are in the same directory as the `.tex` file (no subdirectories)

### "Package not found" error

arXiv uses a specific TeX Live version. If a package is missing:
- Check [arxiv.org/help/faq](https://info.arxiv.org/help/faq/index.html) for supported packages
- Replace exotic packages with standard alternatives

### Abstract formatting rejected

arXiv's abstract field is plain text. If you get formatting errors:
- Remove all LaTeX commands from the abstract
- Replace `$\alpha$` with `alpha`, `$\beta$` with `beta`, etc.
- Use `>=` instead of `$\geq$`

### Endorsement required

If arXiv asks for endorsement:
- An arXiv user who has published in `cs.LG` or `stat.ML` can endorse you
- Ask a colleague, supervisor, or collaborator who has arXiv publications
- Endorsement is a one-time process — once endorsed, all future submissions are automatic

---

## Updating the Paper Later

arXiv allows unlimited revisions after publication:

1. Go to [arxiv.org/user](https://arxiv.org/user)
2. Find your submission
3. Click **Replace** (not "New submission")
4. Upload the updated ZIP
5. Add a brief note in the **Comments** field (e.g., "v2: added SACP results")

The arXiv ID stays the same. The version number increments (v1 → v2).
Previous versions remain accessible.

---

## Quick Reference

| Action | URL |
|--------|-----|
| Create account | [arxiv.org/user/register](https://arxiv.org/user/register) |
| Submit paper | [arxiv.org/submit](https://arxiv.org/submit) |
| Check status | [arxiv.org/user](https://arxiv.org/user) |
| Help & FAQ | [info.arxiv.org/help](https://info.arxiv.org/help/) |
| TeX Live packages | [arxiv.org/help/faq](https://info.arxiv.org/help/faq/index.html) |
| Endorsement info | [arxiv.org/help/endorsement](https://info.arxiv.org/help/endorsement.html) |
