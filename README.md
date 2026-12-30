# ROOT Reference Guide — agent-optimised — Nift migration (agent)

**Operation Hadron Banana · unofficial Nift Labs experiment · certified Nift v4.24.0**  
_Nift binary SHA-256 `43f8c7767b05923360f1ea9abf7c6754eb75179188ad608fa379af79aa637b92`; no Nift core changes._  
Not affiliated with, authorised by, sponsored by or endorsed by CERN or the upstream project.

## Pinned inputs and licences

- Upstream: https://github.com/root-project/root @ `5a24534344ecfc010308504c07caa97495aa58d6`
- Stack: Doxygen XML -> compact JSON -> flat Nift templates; minified CSS/JS; reduced chrome
- Rights: ROOT LGPL-2.1-or-later; experiment tooling Apache-2.0.
- See `ATTRIBUTION.md`, `source/upstream.json`, `investigation/BASELINE.md` and `LICENSE`.

## Architecture

Same retained semantic Doxygen XML extraction and compact deterministic API contexts; agent templates remove breadcrumb/footer chrome and minify CSS/JS, lowering HTML payload while preserving all symbols/members/docs.

- Routes/corpus: 1961 compounds, 24,069 members, 12,811 doc probes, 1970 pages.
- Verification: 0 API issues after agent template optimisation: 1961/1961 pages, 24069/24069 members/signatures, 12811/12811 docs, 0 broken links/anchors; API negative controls 4/4 detected.
- Performance (agent, local workstation, **not Linode-certified**): Publication-only architecture matches faithful pipeline (Doxygen extraction stage identical: 7.04 s); agent output trims chrome/minifies assets. Local faithful medians: cold 4.438 s, no-change 0.272 s, single compound 0.307 s, template 1.289 s; agent evidence re-certified after template trim.

## Reproduce

```sh
pip install -r requirements.txt   # Python-Markdown/pymdownx/PyYAML/bs4/lxml as needed
Same as faithful with mode.json=agent.
```

Generated contexts and output trees are gitignored. Upstream source is fetched at the pinned revision; see `investigation/BASELINE.md`.

## Known limitations

- Benchmarks were measured on a local Linux workstation, not a dedicated Linode; they are exploratory comparisons, not statistically certified Linode publication results. See campaign `evidence/provenance.json` and `HANDOVER.md`.
- This is an experimental migration of the stated scope, not a claim of complete upstream replacement (see `investigation/KNOWN-DIVERGENCES.md`).
- No official CERN endorsement or production deployment is implied.

## Licence

Experiment tooling/templates Apache-2.0. Upstream content and scientific data remain under upstream terms/notices.
