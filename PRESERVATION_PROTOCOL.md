# Universal preservation registry

This repository is the central index for non-destructive, cross-repository preservation. Source repositories are read-only: this workflow never writes to them, and never edits, renames, deletes, or replaces source files.

## Setup
1. Open repository **Settings → Secrets and variables → Actions**.
2. Add a repository secret named `GH_PAT` with read-only Contents and Metadata access to every repository to scan. Never paste the token into ChatGPT, code, issues, or commits.
3. Open **Actions → Universal preservation inventory → Run workflow**.

The workflow runs weekly and can also be started manually. It inventories repositories owned by `wezzo72` that the token can read, downloads exact raw file bytes, calculates SHA-256, creates stable preservation IDs, and submits OpenTimestamps receipts. It writes only to this central registry.

## Outputs
- `registry/MASTER_PRESERVATION_REGISTER.csv`
- `registry/MASTER_PRESERVATION_REGISTER.jsonl` (append-only run history)
- `registry/RUN_REPORT.md`
- `proofs/` (separate .ots timestamp receipts)

A timestamp is **pending** until its proof is upgraded and independently verified. The workflow does not claim that a pending receipt is a confirmed Bitcoin transaction. It does not spend Bitcoin.

## Verification
Install OpenTimestamps Client and run `ots verify path/to/receipt.ots`. First hash the original file with SHA-256 and compare it to the matching register row. A timestamp proves a cryptographic commitment existed by the anchored time; it does not alone prove authorship or the truth of the file.

Large or rate-limited repositories may need repeated runs. Any incomplete tree, inaccessible file, or failure is recorded in the report. The token's access scope defines what can be discovered.
