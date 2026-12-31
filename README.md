# ROOT Reference Guide — agent-optimised — Nift migration (agent)

**Operation Hadron Banana · unofficial Nift Labs experiment · primary Nift v4.25.0; v4.24.0 compatibility retained**  
_Nift binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`; no Nift core changes._  
Not affiliated with, authorised by, sponsored by or endorsed by CERN or the upstream project.

## Pinned inputs and licences

- Upstream: https://github.com/root-project/root @ `5a24534344ecfc010308504c07caa97495aa58d6`
- Stack: Doxygen XML -> compact JSON -> flat Nift templates; minified CSS/JS; reduced chrome
- Rights: ROOT LGPL-2.1-or-later; experiment tooling Apache-2.0.
- See `ATTRIBUTION.md`, `source/upstream.json`, `investigation/BASELINE.md` and `LICENSE`.

## Architecture

Same retained semantic Doxygen XML extraction and compact deterministic API contexts; agent templates remove breadcrumb/footer chrome and minify CSS/JS, lowering HTML payload while preserving all symbols/members/docs.

- Routes/corpus: Base 11-module subset: 1,926 compounds / 1,935 API pages with Doxygen 1.9.8; expanded 20-module scope: 2,999 compounds, 33,717 members, 3,008 pages.
- Verification: Round 2 base: 0 issues; expanded scope: 2,999 pages and 33,717 members/signatures verified with one known broken TOC anchor classTLatex.html#L15; negative controls 4/4 with clean recheck.
- Performance (agent, Round 2 Linode raw samples; no 95% CI; local Round 1 archive in campaign evidence): Round 2 Linode (raw samples, no 95% CI): base publication-only cold 9.55-9.83 s; no-change approx 0.24 s (0 pages); edit approx 0.63 s; template edit 2.90-2.97 s; expanded extract+prepare 10.22 s + build 3.76 s = 13.98 s from 15.70 s / 112 MB Doxygen XML. Agent keeps reduced chrome/minified assets.

## Reproduce

```sh
pip install -r requirements.txt   # Python-Markdown/pymdownx/PyYAML/bs4/lxml as needed
Same as faithful with mode.json=agent.
```

Generated contexts and output trees are gitignored. Upstream source is fetched at the pinned revision; see `investigation/BASELINE.md`.

## Known limitations

- Round 2 benchmarks were measured on a temporary Linode g6-dedicated-4 as raw samples without 95% CI; Round 1 local measurements are archived. See campaign `evidence/round2/` and `HANDOVER.md`. Expanded ROOT Reference has one known TOC anchor; Open Data batch maintenance differs on 2-3 of 31,671 routes for batches >=10. No generated output is committed.
- This is an experimental migration of the stated scope, not a claim of complete upstream replacement (see `investigation/KNOWN-DIVERGENCES.md`).
- No official CERN endorsement or production deployment is implied.

## Licence

Experiment tooling/templates Apache-2.0. Upstream content and scientific data remain under upstream terms/notices.

## Round 3
See `ROUND3.md` and `verification/` for Round 3 exact-reconciliation, zero-defect verification and Linode raw-sample results. Live report: https://lab.nift.dev/sites/cern/.


## Round 5

See [ROUND5.md](ROUND5.md) for Round 5 performance, exact 1–25,000 operation certification, task runner and browser results.

## Round 5.1

See [ROUND5.1.md](ROUND5.1.md) for the Round 5.1 performance, task-graph and verification changes.

## Round 6

See [ROUND6.md](ROUND6.md) for the Round 6 optimisation, adaptive maintenance and certification work.
