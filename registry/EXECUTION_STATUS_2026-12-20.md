# Execution status — 20 December 2026

## Completed repository changes

The following additive changes have been committed to the central repository:

1. Dynamic repository discovery in scripts/preserve_repositories.py. It uses the authenticated owner-repository endpoint when GH_ARCHIVE_TOKEN is configured, and the public owner-repository endpoint otherwise. The old fixed 21-name list has been removed.
2. The scanner excludes generated website/ and reports/ outputs from recursively hashing its own generated outputs in the central repository.
3. scripts/capture_website.py adds a bounded, same-host crawler for gods-witness-remains.grok.me. It stores content-addressed snapshots, records SHA-256, and writes JSONL/CSV registers and explicit capture exceptions. Limits: 2,500 URLs and 50 MiB per resource.
4. scripts/generate_reports.py adds six PDF exports based on the actual JSONL registers.
5. .github/workflows/preserve.yml installs OpenTimestamps and ReportLab, runs website capture, repository scanning and PDF generation, and commits the resulting archive outputs. Push triggers ignore registry/, proofs/, website/ and reports/ to avoid output-trigger loops.
6. inventory/ACCOUNT_REPOSITORY_DISCOVERY_2026-12-20.md records the 25 repositories returned by the connected GitHub account inventory.
7. README.md documents the new workflow and its limitations.

## Current verified state

- Repositories returned by the connected GitHub account listing: 25.
- Previous scanner list: 21 hardcoded names.
- Four additional repositories now covered by dynamic discovery: gods-witness-remains-static, the-witness-remains-ministry, gods-witness-remains, barran-book-ark.
- Historical status register still reports 15 exact-file SHA-256 fingerprints and zero verified Bitcoin timestamp proofs as of 6 December 2026.
- No new content hashes, OTS receipts, verified Bitcoin proofs, website snapshots or PDFs are claimed by these code commits alone.

## Workflow execution status

Push-triggered Actions runs 8–13 on 20 December 2026 are recorded as failed. The jobs endpoint returned failed jobs with no step summaries; the job-log endpoint returned NOT_FOUND, so the exact failure cause for these attempts cannot be confirmed from the available evidence. Runs 14 and 15 were queued when this status was written. No successful run has yet been observed.

The previous 6 December status report attributed earlier Actions failures to a GitHub billing lock. That is a historical report, not independent confirmation of the cause of the 20 December failures.

## Outstanding dependencies and limitations

- A successful GitHub Actions run is required to execute the crawler, calculate new file hashes, submit OTS receipts, verify proofs and generate the PDFs.
- Private repositories require a valid GH_ARCHIVE_TOKEN Actions secret with suitable repository read access. Do not put the token in chat.
- The scanner currently covers the default branch of each discovered repository. It retains versions observed across successful runs, but a full traversal of every historical Git commit, branch and tag remains outstanding.
- The website crawler can only preserve reachable same-host pages and resources returned to it; dynamic content, login-gated pages, external assets and oversized resources may remain uncaptured. Exceptions are recorded.
- No paid services or upgrades were used or authorised.

Preservation principle: PRESERVATION FIRST. EXAMINATION SECOND. CONCLUSION LAST.


### Follow-up Actions check

After this status file was first created, runs 14 and 15 also completed with failure on 20 December 2026. Their job records likewise contain no step summaries or log URL, and the log download endpoint did not provide a log artifact for the inspected failed jobs. Thus all eight push-triggered runs 8–15 observed during this implementation attempt failed before any actionable step-level output was available. This is strong evidence of an Actions execution/account-level blocker, but the precise billing or policy cause remains unconfirmed by the accessible run metadata. No preservation scan was executed by those runs.


## Historical manifest reconciliation: The Imperial Reckoning

The commit 07c4d336a682ba97bf5da9ac07a0c4845b9cb403 was inspected directly. It adds the manifest at publications/2026-12-13/THE_WITNESS_REMAINS_IMPERIAL_RECKONING_SHA256_MANIFEST.json. The manifest records a 39,859-byte PDF and SHA-256 d59cd105f51cda5c9681489d594fa91ffc6b1e0876ded6c2374b93ebee841f40, with status PDF_CREATED; SHA256_CALCULATED; MANIFEST_PUBLISHED; OPENTIMESTAMPS_PENDING.

The current publications/2026-12-13 directory listing contains only that JSON manifest. The named PDF binary is not present in that directory. The central repository's proofs/ directory is also absent from the current GitHub contents listing. Therefore the historical digest is preserved as a manifest claim, but the PDF bytes cannot presently be fetched from this repository to independently reproduce the digest, and no OTS receipt or Bitcoin verification can be confirmed from this repository state. This is a retrieval/verification gap, not evidence that the recorded digest is incorrect.
