# incense-canon — The Incense Canon: Classical Chinese Incense Formulas, Structured

[中文说明](README.zh-CN.md)

An open dataset and Agent Skill for historical Chinese incense making
(hexiang): **1,178 classical formulas** transcribed and structured from
public-domain incense treatises, with original text, ingredient entities,
dynasty-aware unit conversions, processing notes, and safety grading.

## What is inside

| Asset | Count | Notes |
|---|---|---|
| Classical formulas (`resources/formulas/formula-database.jsonl`) | 1,178 | Song–Ming dynasty sources: *Chen's Incense Formulary* (《陈氏香谱》), *Xiang Cheng* (《香乘》), Hong Chu's *Xiang Pu* (《香谱》), *Zunsheng Bajian* (《遵生八笺》), and related texts |
| Deep formula profiles (`resources/formulas/fangpu/fangpu-core.jsonl`) | 654 (120 hand-curated + 534 auto-assembled) | 12-section profiles: source, original text, ingredients, conversion basis, process steps, modern scaling specs (100g/500g/1000g), variant tree, evidence grade |
| Ingredient entities | 1,374 | Normalized from 1,518 literal terms; 153 historical aliases merged |
| Ingredient cards | 41 curated | Materia-medica processing vs. incense-specific processing vs. in-formula handling, kept strictly separate |
| Capability cards (`references/capabilities/`) | 35 | Routing cards for formula lookup, ingredient lookup, unit conversion, scaling, claim verification, and more |
| Tooling (`tools/evolve.py`) | — | Per-question verification ledger: dual-source web check + local corpus scan + guard receipt before answering |

Every formula carries its **original classical text**, source
volume/position where known, and a
**safety grade** — 67 formulas containing banned ingredients (e.g. lead
powder, cinnabar, realgar, aconite) are explicitly flagged `banned`,
92 are `restricted`. Historical weights are converted with
dynasty-specific metrology (e.g. Song 1 liang = 40g, Ming 1 liang =
36.9g); vague measures ("a pinch", "one coin-scrape") are never
force-converted.


## Dataset at a glance

| Breakdown | Counts |
|---|---|
| By dynasty | Ming 619 · Song 527 · unattributed 32 |
| By source book | 《香乘》566 · 《陈氏香谱》430 · 《遵生八笺》53 · 洪刍《香谱》50 · 《居家必用事类全集》36 · others 43 |
| By safety grade | safe 1,019 · restricted 92 · banned 67 |
| Original classical text | all 1,178 formulas carry it (4 are method-only entries with no ingredient list) |

Counts are checked on every push by `tools/validate.py` in GitHub Actions.
To cite this dataset, see `CITATION.cff`.

## Why this exists

Classical incense knowledge survives mostly as unstructured scans and
second-hand reposts, where doses drift by 10× between editions and
toxic ingredients are copied without warning. This project treats the
treatises as data: transcribe verbatim, keep variants side by side
without adjudicating, convert units with cited basis, and grade safety
explicitly — so both humans and AI agents can answer from evidence
instead of impression.

## Using it as an Agent Skill

Copy this folder into your agent's skills directory (any tool that
loads `SKILL.md`-format skills, e.g. Claude Code `~/.claude/skills/`),
then ask in natural language, for example:

- "Which Song-dynasty seal-incense formulas contain agarwood?"
- "How is costus root processed to remove its odor?"
- "Scale this formula to 500g."
- "Is it true that agarwood must be honey-processed? Check the sources."

The skill requires dual-domain external verification plus a local
corpus scan before answering (`tools/evolve.py`), and writes verified
findings back into local ledgers (`resources/reference/accumulated.md`,
`verification-log.md`, shipped as blank templates).

You can also use the data directly: both JSONL files are plain,
documented in `resources/formulas/fangpu/fangpu-schema.md`.

## Data notes & scope

- Classical source texts are public domain; the structuring,
  conversion, annotation, and tooling are MIT-licensed (see `LICENSE`).
- This open edition contains **classical formulas only**. Modern
  commercial formulas, web-collected recipes, product catalogs, and
  market-price data from the maintainer's private workspace are not
  included.
- Formula and ingredient content is in Chinese, as in the sources;
  translating classical terms would distort them. This README and
  file layout are in English for accessibility.
- This is historical-text organization and craft reference, **not
  medical advice**. Flagged formulas must not be produced as directed.

## Maintainer

HaoXuan (浩玄) — primary maintainer. Issues and corrections with
source citations are welcome; variant readings are kept side by side
rather than overwritten.

## Search the dataset

```bash
python3 tools/search.py 沉香 --safe-only   # formulas containing agarwood, safe only
python3 tools/search.py --name 印香         # by formula name or alias
python3 tools/search.py --text 鹅梨         # search original classical text
python3 tools/search.py --dynasty 宋        # by dynasty
```
> ⚠️ Historical reference only, not medical advice. See [DISCLAIMER.md](DISCLAIMER.md).
