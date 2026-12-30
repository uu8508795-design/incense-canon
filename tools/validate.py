#!/usr/bin/env python3
"""Validate the incense-canon dataset. Run: python3 tools/validate.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []
def load_jsonl(rel):
    rows = []
    for i, line in enumerate((ROOT/rel).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            errors.append(f"{rel}:{i} invalid JSON: {e}")
    return rows
formulas = load_jsonl("resources/formulas/formula-database.jsonl")
fangpu = load_jsonl("resources/formulas/fangpu/fangpu-core.jsonl")
if len(formulas) != 1178:
    errors.append(f"formula count {len(formulas)} != 1178")
if len(fangpu) != 654:
    errors.append(f"fangpu count {len(fangpu)} != 654")
from collections import Counter
safety = Counter(r.get("safety_status") for r in formulas)
if safety != Counter({"safe": 1019, "restricted": 92, "banned": 67}):
    errors.append(f"safety counts changed: {dict(safety)} (update README/CHANGELOG if intentional)")
for i, r in enumerate(formulas, 1):
    for field in ("方名", "原始来源", "原文", "safety_status"):
        if not r.get(field):
            errors.append(f"formula line {i} missing {field}")
            break
method_only = sum(1 for r in formulas if not r.get("香材"))
if method_only != 4:
    errors.append(f"method-only entries without ingredients: {method_only} != 4")
entities = json.loads((ROOT/"resources/materials/material-entities.json").read_text(encoding="utf-8"))
if entities["totals"]["entities"] != 1374:
    errors.append("ingredient entity total != 1374")
cards = list((ROOT/"resources/materials/material-cards").glob("香材卡_*.md"))
if len(cards) != 41:
    errors.append(f"ingredient cards {len(cards)} != 41")
caps = list((ROOT/"references/capabilities").glob("*.md"))
if len(caps) != 35:
    errors.append(f"capability cards {len(caps)} != 35")
if errors:
    print("VALIDATION FAILED")
    print("\n".join(errors[:50]))
    sys.exit(1)
print(f"OK: {len(formulas)} formulas, {len(fangpu)} deep profiles, "
      f"safety {dict(safety)}, 1374 ingredient entities, 41 cards, 35 capability cards")
