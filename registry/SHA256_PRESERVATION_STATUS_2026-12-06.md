# SHA-256 preservation work — status report

Date: 6 December 2026
Account: wezzo72
Central register: https://github.com/wezzo72/OS-Barran-Dodger-Bitcoin-Archive-2026

## Completed in this session

Actual SHA-256 digests were calculated from the exact bytes fetched from GitHub's base64 file-content response, after decoding those bytes. A deterministic preservation ID was assigned as WR- followed by the first 16 uppercase hexadecimal characters of the SHA-256 digest. The source documents were read only and were not modified.

- One flagship PDF recorded in registry/SHA256_REGISTER_001.csv (commit 941a29796e2c0d9f276e8edc6046e54d5bddf8c9).
- Eight Barrandodger documents recorded in registry/SHA256_REGISTER_003_BARRANDODGER_CORE.csv (commit 7375528f5bf5d49fd61d0af409a0797832232d1d).
- Six further Barrandodger documents recorded in registry/SHA256_REGISTER_004_BARRANDODGER_CORE.csv (commit 3cc0dcceb849f227acf6d6a124fac346665d41b1).

**Total exact-file SHA-256 fingerprints recorded: 15.**

## Important distinction

The earlier inventory/summary lists 49,825 file entries across 18 public repositories using GitHub tree metadata. That inventory is not a SHA-256 content register. Only the 15 files listed in the SHA256_REGISTER CSV files above have had their exact file bytes fetched and SHA-256 hashed in this session.

## Bitcoin timestamp status

No new OpenTimestamps (.ots) receipts were created or verified in this session. GitHub Actions did not run because GitHub reported the account was locked due to a billing issue. No payment or upgrade is required for the SHA-256 calculations completed here. OpenTimestamps public calendars are described by the OpenTimestamps project as free and requiring no registration or API key; however, creating and preserving receipts still requires a working client or browser interaction and must be separately completed and verified.

## Scope not yet covered

- The remaining files in the 18 public repositories have not yet been SHA-256 hashed.
- Three private repositories are not included in the public-tree inventory: bd-press-editions, barrandododger-creative-discovery, and golden-witness-preservation.
- The inventory represents current default-branch trees, not all historical Git revisions.

Preservation principle: PRESERVATION FIRST. EXAMINATION SECOND. CONCLUSION LAST.
