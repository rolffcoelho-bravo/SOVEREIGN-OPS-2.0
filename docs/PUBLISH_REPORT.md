> **Historical document.** It records the project state when it was written and is superseded where it conflicts with [CORRECTIONS.md](../CORRECTIONS.md) and the real-data results in [results/darp_real_validation.md](../results/darp_real_validation.md) (14 December 2026).

# GitHub publication record

The user explicitly requested that the G0 project be available in GitHub as
well as in local files. This document records the publication action separately
from the original local G0 verification.

Target: https://github.com/rolffcoelho-bravo/SOVEREIGN-OPS-2.0

Repository visibility: public. The private `SOVEREIGN-CORE-2.0` repository is
not part of this change. The first public commit contains the G0 foundation
only. Dataset files, secrets, model artifacts, and local dependency environments
are excluded by `.gitignore` and the reviewed commit file list.

Verification: compare the Git commit SHA in the publication tool output with
the remote `main` branch SHA. GitHub Actions result must be checked separately;
the presence of a workflow file is not a successful hosted run.

The source code remains PENDING_OWNER_SELECTION for a repository licence.
Publishing a repository does not grant permission to distribute the ESA v2
dataset or to claim the broader product is implemented.
