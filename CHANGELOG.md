# Changelog

## Unreleased
- Dataset statistics in both READMEs (dynasty / source book / safety grade).
- `tools/validate.py` + GitHub Actions: counts, required fields and safety totals checked on every push.
- Search CLI: `--text` searches the original classical text (the old `--name 鹅梨` README example matched nothing; fixed).
- `CITATION.cff` for citing the dataset.

## v3.2.1 — 2026-12-27
- First public open-source release as **incense-canon** (MIT).
- 1,178 classical formulas (public-domain sources only), 654 deep formula profiles, 1,374 ingredient entities, 41 ingredient cards, 35 capability cards.
- Safety grading on every formula: 1,019 safe / 92 restricted / 67 banned.
- English README, examples, contribution guide.

## v3.2.1 (internal) — 2026-10-24
- Dataset and Agent Skill package completed: formula database, fangpu profiles, verification tooling (`tools/evolve.py`).
