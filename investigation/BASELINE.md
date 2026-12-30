# Baseline — ROOT Reference Guide — agent-optimised (agent)

- Upstream repository: https://github.com/root-project/root
- Pinned commit: `5a24534344ecfc010308504c07caa97495aa58d6`
- Upstream technology: Doxygen XML -> compact JSON -> flat Nift templates; minified CSS/JS; reduced chrome
- Licence/rights: ROOT LGPL-2.1-or-later; experiment tooling Apache-2.0.
- Source model: Same retained semantic Doxygen XML extraction and compact deterministic API contexts; agent templates remove breadcrumb/footer chrome and minify CSS/JS, lowering HTML payload while preserving all symbols/members/docs.
- Corpus counts: 1961 compounds, 24,069 members, 12,811 doc probes, 1970 pages.
- Nift version: v4.24.0 (certified release; binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`)

## Reproduction boundary

Generation/verification commands are listed in the repository README. Upstream source is acquired at the pinned commit and never modified. Outputs, generated contexts and local toolchains are gitignored. Where upstream generators are retained (Doxygen XML for C++, MkDocs baseline for CMS comparison), their role and measured cost are documented in the campaign report.

## Verification evidence

0 API issues after agent template optimisation: 1961/1961 pages, 24069/24069 members/signatures, 12811/12811 docs, 0 broken links/anchors; API negative controls 4/4 detected.

## Benchmark evidence (local workstation; not Linode-certified)

Publication-only architecture matches faithful pipeline (Doxygen extraction stage identical: 7.04 s); agent output trims chrome/minifies assets. Local faithful medians: cold 4.438 s, no-change 0.272 s, single compound 0.307 s, template 1.289 s; agent evidence re-certified after template trim.
