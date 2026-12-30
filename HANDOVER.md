# HANDOVER — ROOT Reference Guide — agent-optimised (agent)

## Status: verified migration complete for declared scope

- Pinned upstream: https://github.com/root-project/root @ `5a24534344ecfc010308504c07caa97495aa58d6`.
- Nift: certified v4.24.0, binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`, no core modifications.
- Verification: 0 API issues after agent template optimisation: 1961/1961 pages, 24069/24069 members/signatures, 12811/12811 docs, 0 broken links/anchors; API negative controls 4/4 detected.
- Performance (local host, NOT Linode-certified): Publication-only architecture matches faithful pipeline (Doxygen extraction stage identical: 7.04 s); agent output trims chrome/minifies assets. Local faithful medians: cold 4.438 s, no-change 0.272 s, single compound 0.307 s, template 1.289 s; agent evidence re-certified after template trim.
- Evidence files: `verification/` (committed reports) and campaign `evidence/provenance.json`, `evidence/benchmarks_*.json`, `evidence/incremental_tests.json`.

## Entry points

- Preparation/publication scripts are under `scripts/` (see README reproduce commands).
- `mode.json` distinguishes faithful vs agent-optimised repository.
- `source/upstream.json` records pinned revision and scope.

## Current limitations / handover notes

- All published timings in this campaign are local exploratory measurements. No Linode instance was provisioned; estimated Linode expenditure for this campaign is US$0.00. A future round should repeat the benchmark matrix on a Linode per campaign protocol.
- Generated output and upstream source can be recreated from the pinned revision; large outputs are gitignored.
- See `investigation/KNOWN-DIVERGENCES.md` for explicit scope boundaries and divergences.
- Do not modify Nift core; report any core issue with a minimal reproduction separately.
