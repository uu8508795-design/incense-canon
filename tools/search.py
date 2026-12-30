#!/usr/bin/env python3
"""Search the incense-canon formula database.

Usage:
  python3 tools/search.py 沉香            # formulas containing an ingredient
  python3 tools/search.py --name 鹅梨     # formulas by name
  python3 tools/search.py --dynasty 宋    # formulas by dynasty
  python3 tools/search.py --safe-only 麝香
"""
import argparse, json, pathlib, sys

DB = pathlib.Path(__file__).resolve().parent.parent / "resources/formulas/formula-database.jsonl"

def load():
    return [json.loads(l) for l in DB.read_text(encoding="utf-8").splitlines() if l.strip()]

def main():
    ap = argparse.ArgumentParser(description="Search classical incense formulas")
    ap.add_argument("keyword", nargs="?", default="", help="ingredient keyword")
    ap.add_argument("--name", default="", help="match formula name")
    ap.add_argument("--dynasty", default="", help="match dynasty")
    ap.add_argument("--text", default="", help="match original classical text")
    ap.add_argument("--safe-only", action="store_true", help="only safety_status=safe")
    ap.add_argument("--limit", type=int, default=20)
    a = ap.parse_args()
    rows = load()
    hits = []
    for r in rows:
        if a.safe_only and r.get("safety_status") != "safe":
            continue
        if a.name and a.name not in (r.get("方名","") + r.get("别名","")):
            continue
        if a.dynasty and a.dynasty not in (r.get("朝代", "") + r.get("年代", "")):
            continue
        if a.text and a.text not in (r.get("原文","") + r.get("方名","")):
            continue
        if a.keyword and not any(a.keyword in m.get("名", "") for m in r.get("香材", [])):
            continue
        hits.append(r)
    for r in hits[: a.limit]:
        ings = "、".join(m.get("名", "") for m in r.get("香材", [])[:8])
        print(f"{r.get('方名','')} | {r.get('年代','')} | {r.get('原始来源','')} | {r.get('safety_status','')} | {ings}")
    print(f"\n{len(hits)} formulas matched (showing {min(len(hits), a.limit)})", file=sys.stderr)

if __name__ == "__main__":
    main()
