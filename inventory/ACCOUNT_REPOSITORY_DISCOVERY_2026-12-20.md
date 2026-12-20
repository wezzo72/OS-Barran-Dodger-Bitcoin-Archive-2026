# GitHub account repository discovery — 20 December 2026

Owner: wezzo72
Discovery source: connected GitHub account repository listing in ChatGPT.
Observed repositories: 25.
This is an account-access inventory snapshot, not a content-hash inventory. Repository visibility and completeness of private-repository access must be rechecked by the automated scanner using GH_ARCHIVE_TOKEN.

| # | Repository |
|---:|---|
| 1 | Backup |
| 2 | pdf-archive |
| 3 | Barrandodger |
| 4 | New |
| 5 | barran-dodger-archive |
| 6 | barrandodger-rebuild |
| 7 | barran-dodger-ministry |
| 8 | Myaidrive |
| 9 | -church-of-barran-dodger |
| 10 | bd-press-editions |
| 11 | barrandodger-creative-discovery |
| 12 | golden-witness-publishing-house |
| 13 | golden-witness-preservation |
| 14 | urgent-barran-dodger-appeal |
| 15 | OS-Barran-Dodger-Bitcoin-Archive-2026 |
| 16 | THE-WITNESS-REMAINS-COMPLETE-WORKS-LIBRARY |
| 17 | witness-remains-books |
| 18 | barran-dodger-full-mirror |
| 19 | wezzo72.github.io |
| 20 | witness-remains-kronos |
| 21 | the-witness-remains-blockchain-registry |
| 22 | gods-witness-remains-static |
| 23 | the-witness-remains-ministry |
| 24 | gods-witness-remains |
| 25 | barran-book-ark |

## Audit notes

- The prior scanner's static list contained 21 repositories.
- The four additional repositories absent from that list were gods-witness-remains-static, the-witness-remains-ministry, gods-witness-remains, and barran-book-ark.
- The preservation scanner has now been changed to discover owned repositories dynamically rather than relying on that static list.
- Without the dedicated GH_ARCHIVE_TOKEN Actions secret, the workflow falls back to public repository discovery; private repositories may therefore remain inaccessible.
- This list records the 25 repositories returned in the connected-account inventory at the time of inspection. It does not establish that all repository contents have been downloaded, hashed, timestamped or verified.
