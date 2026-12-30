# Baseline — ROOT Reference Guide — agent-optimised (agent)

- Upstream repository: https://github.com/root-project/root
- Pinned commit: `5a24534344ecfc010308504c07caa97495aa58d6`
- Upstream technology: Doxygen XML -> compact JSON -> flat Nift templates; minified CSS/JS; reduced chrome
- Licence/rights: ROOT LGPL-2.1-or-later; experiment tooling Apache-2.0.
- Source model: Same retained semantic Doxygen XML extraction and compact deterministic API contexts; agent templates remove breadcrumb/footer chrome and minify CSS/JS, lowering HTML payload while preserving all symbols/members/docs.
- Corpus counts: Base 11-module subset: 1,926 compounds / 1,935 API pages with Doxygen 1.9.8; expanded 20-module scope: 2,999 compounds, 33,717 members, 3,008 pages.
- Nift version: v4.24.0 (certified release; binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`)

## Reproduction boundary

Generation/verification commands are listed in the repository README. Upstream source is acquired at the pinned commit and never modified. Outputs, generated contexts and local toolchains are gitignored. Where upstream generators are retained (Doxygen XML for C++, MkDocs baseline for CMS comparison), their role and measured cost are documented in the campaign report.

## Verification evidence

Round 2 base: 0 issues; expanded scope: 2,999 pages and 33,717 members/signatures verified with one known broken TOC anchor classTLatex.html#L15; negative controls 4/4 with clean recheck.

## Benchmark evidence (temporary Linode Round 2 raw samples; R1 local in archive)

Round 2 Linode (raw samples, no 95% CI): base publication-only cold 9.55-9.83 s; no-change approx 0.24 s (0 pages); edit approx 0.63 s; template edit 2.90-2.97 s; expanded extract+prepare 10.22 s + build 3.76 s = 13.98 s from 15.70 s / 112 MB Doxygen XML. Agent keeps reduced chrome/minified assets.
