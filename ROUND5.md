# Round 5 — Precision, Performance and Final Certification

Official Nift **v4.25.0** is now the primary runtime; v4.24.0 remains as a compatibility configuration (`.nift/config.v424.json`). The declarative task graph is in `.nift/config.v425.json` and active `.nift/config.json` (also `scripts/enable_v425_tasks.sh` / `scripts/enable_v424_config.sh`). Tasks expose clean, incremental, verification, recovery and repository-specific maintenance operations.

All code changes and verification were rerun on the isolated Round 5 Linode g6-dedicated-4 host (4 vCPU/8 GB); raw evidence is in the campaign `evidence/round5/` archive and in `benchmarks/`/`verification/`. The canonical report is generated from `r5-manifest.json`.

## Published results

- Base compounds **1,925**, expanded **2,999**; pages 1,934/3,008; final verification **0 issues** both variants for base and expanded; negative controls detected for both scopes.
- Retained-XML complete cold: **4.20 s base / 6.37 s expanded**; preparation 3.59/5.43 s; native Nift builds **0.61 s / 0.94 s**.
- Fresh Doxygen 1.9.8 XML extraction: 9.77 s base / 14.62 s expanded (single-run boundary); complete source-to-site (XML+publication) 13.98/21.00 s.
- No-change 0.18/0.26 s; API JSON edit 0.56/0.78 s; template rebuild 0.90/1.37 s.
- Round 5 validates a non-DOM Doxygen map pass against lxml parser maps and parallelises API context construction. The old 1,926 claim is not reproducible under pinned Doxygen 1.9.8; Doxygen 1.15 produced 1,961 pages with different synthetic STL inventory. See `ROUND5.md` details and campaign manifest.

## Honest gaps

Expanded retained-XML cold misses &lt;5 s; full source-to-site includes Doxygen extraction and is reported separately.

## Variant

This repository is the agent-optimised variant. Verification and benchmark evidence for both variants is retained in `verification/` and the campaign archive.
