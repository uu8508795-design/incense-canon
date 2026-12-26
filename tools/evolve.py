# -*- coding: utf-8 -*-
"""古法香学专家 · 逐问进化引擎。

同时支持项目模式（<项目>/_tools/evolve.py）与客户技能模式
（<技能>/tools/evolve.py）。每次实质问答必须依次执行：

    begin -> search -> complete -> guard

complete 强制校验两个不同域名的外部来源、本地检索记录、知识处置结果，
成功后生成防篡改回执并回写本地文件。项目模式还会轻量同步编译源、
发布版、已安装技能，并重建离线系统。
"""
from __future__ import print_function

import argparse
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path
try:
    from urllib.parse import urlparse
except ImportError:  # pragma: no cover
    from urlparse import urlparse


SCRIPT = Path(__file__).resolve()
PROJECT_MODE = SCRIPT.parent.name == "_tools"
ROOT = SCRIPT.parent.parent

if PROJECT_MODE:
    KB = ROOT / "04_知识库"
    EVO = KB / "_进化"
    ACC = EVO / "知识增量.md"
    VER = EVO / "核证档案.md"
    LEDGER = EVO / "问答台账.jsonl"
    PENDING = EVO / "待完成问答.json"
    DASH = EVO / "进化看板.json"
    BUNDLE_REF = ROOT / "03_仓颉蒸馏" / "books" / "gufa-xiangxue" / ".cangjie" / "capabilities" / "resources" / "reference"
    RELEASE_ROOT = ROOT / "06_发布版" / "gufa-xiangxue"
    RELEASE_REF = RELEASE_ROOT / "resources" / "reference"
    LOCAL_ROOTS = [KB, ROOT / "02_清洗资料"]
else:
    SKILL_ROOT = ROOT
    KB = SKILL_ROOT / "resources"
    EVO = KB / "evolution"
    ACC = KB / "reference" / "accumulated.md"
    VER = KB / "reference" / "verification-log.md"
    LEDGER = EVO / "question-ledger.jsonl"
    PENDING = EVO / "pending-question.json"
    DASH = EVO / "dashboard.json"
    BUNDLE_REF = None
    RELEASE_ROOT = SKILL_ROOT
    RELEASE_REF = KB / "reference"
    LOCAL_ROOTS = [KB, SKILL_ROOT / "references"]

URL_RE = re.compile(r"^https?://", re.I)
NO_NEW_VALUES = {"无", "无新增", "本次无新增", "none", "no-new"}
TEXT_SUFFIXES = {".md", ".txt", ".json", ".jsonl", ".yaml", ".yml", ".html"}
MAX_SCAN_BYTES = 12 * 1024 * 1024


def now_iso():
    return datetime.datetime.now().isoformat(timespec="seconds")


def today_iso():
    return datetime.date.today().isoformat()


def read(path):
    path = Path(path)
    if not path.exists():
        return ""
    return io.open(str(path), encoding="utf-8", errors="replace").read()


def write(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with io.open(str(path), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(value)


def append(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with io.open(str(path), "a", encoding="utf-8", newline="\n") as handle:
        handle.write(value)


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    write(tmp, json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    os.replace(str(tmp), str(path))


def load_json(path, default=None):
    try:
        return json.loads(read(path))
    except Exception:
        return default


def split_pipe(value):
    return [part.strip() for part in (value or "").split("|") if part.strip()]


def ensure_dirs():
    EVO.mkdir(parents=True, exist_ok=True)
    ACC.parent.mkdir(parents=True, exist_ok=True)
    if not ACC.exists():
        write(ACC, "# 知识增量（只增不改）\n\n> 每次问答新增且经核证的知识。\n")
    if not VER.exists():
        write(VER, "# 核证档案（只增不改）\n\n> 外部说法与本地证据的核证结果。\n")
    if not LEDGER.exists():
        write(LEDGER, "")


def ledger_rows():
    ensure_dirs()
    rows = []
    for line in read(LEDGER).splitlines():
        line = line.strip().lstrip("\ufeff")
        if not line:
            continue
        try:
            item = json.loads(line)
            if isinstance(item, dict):
                rows.append(item)
        except Exception:
            rows.append({"status": "invalid", "raw": line[:300]})
    return rows


def save_pending(value):
    if value is None:
        try:
            PENDING.unlink()
        except FileNotFoundError:
            pass
    else:
        atomic_json(PENDING, value)


def get_pending(required=True):
    value = load_json(PENDING)
    if required and not isinstance(value, dict):
        raise ValueError("没有待完成问答，请先执行 begin。")
    return value


def make_id():
    return "EV-%s-%s" % (datetime.datetime.now().strftime("%Y%m%d-%H%M%S"), uuid.uuid4().hex[:6])


def url_host(url):
    try:
        host = (urlparse(url).hostname or "").lower().strip(".")
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def source_domain(host):
    """把子域归并到来源主域，避免 a.example.com/b.example.com 冒充两来源。"""
    parts = (host or "").split(".")
    if len(parts) < 2:
        return host
    multi_suffixes = {"com.cn", "net.cn", "org.cn", "gov.cn", "edu.cn", "co.uk", "org.uk", "ac.uk",
                      "com.au", "net.au", "org.au", "co.jp", "co.kr"}
    suffix2 = ".".join(parts[-2:])
    if suffix2 in multi_suffixes and len(parts) >= 3:
        return ".".join(parts[-3:])
    return suffix2


def validate_web(urls):
    clean, errors = [], []
    for url in urls:
        if not URL_RE.match(url):
            errors.append("不是 HTTP(S) 链接：%s" % url)
            continue
        host = url_host(url)
        if not host or "." not in host:
            errors.append("链接域名无效：%s" % url)
            continue
        clean.append(url)
    hosts = sorted(set(source_domain(url_host(url)) for url in clean if url_host(url)))
    if len(clean) < 2:
        errors.append("外部来源不足 2 条")
    if len(hosts) < 2:
        errors.append("外部来源必须来自至少 2 个不同域名")
    return clean, hosts, errors


def safe_rel(path, base):
    if not path:
        return "none"
    try:
        return str(Path(path).resolve().relative_to(Path(base).resolve())).replace("\\", "/")
    except Exception:
        return str(Path(path).resolve())


def iter_local_files():
    seen = set()
    # 台账/待办自身不能作为“本地知识命中”，否则问题文本会命中 pending，
    # 形成假核库证据。
    skip = {"runs", "snapshots", "_shots", "_archive", "__pycache__", ".git",
            "_staging_v31", "_进化", "evolution"}
    for root in LOCAL_ROOTS:
        if not root.exists():
            continue
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            if any(part in skip for part in path.parts):
                continue
            try:
                if path.stat().st_size > MAX_SCAN_BYTES:
                    continue
            except OSError:
                continue
            key = str(path.resolve()).lower()
            if key not in seen:
                seen.add(key)
                yield path


def snippet(text, index, term, width=90):
    start = max(0, index - width)
    end = min(len(text), index + len(term) + width)
    return re.sub(r"\s+", " ", text[start:end]).strip()


def cmd_begin(args):
    ensure_dirs()
    old = get_pending(required=False)
    if isinstance(old, dict) and old.get("status") == "open":
        print("拒绝开新单：上一问尚未闭环：%s｜%s" % (old.get("id"), old.get("q")))
        print("请先 complete，或执行 abandon --id %s --reason ..." % old.get("id"))
        return 2
    item = {
        "schema": 2, "id": args.id or make_id(), "status": "open",
        "date": args.date or today_iso(), "started_at": now_iso(),
        "q": args.q.strip(), "local_searches": [],
    }
    save_pending(item)
    print(item["id"])
    return 0


def cmd_search(args):
    item = get_pending()
    if args.id and args.id != item.get("id"):
        print("问答编号不匹配。待完成：%s" % item.get("id"))
        return 2
    terms = split_pipe(args.terms) or [item.get("q", "")]
    hits, scanned = [], 0
    for path in iter_local_files():
        scanned += 1
        text = read(path)
        low = text.lower()
        for term in terms:
            pos = low.find(term.lower())
            if pos >= 0:
                base = next((root for root in LOCAL_ROOTS if str(path.resolve()).lower().startswith(str(root.resolve()).lower())), ROOT)
                hits.append({"path": safe_rel(path, base), "root": Path(base).name,
                             "term": term, "snippet": snippet(text, pos, term)})
                break
        if len(hits) >= args.limit:
            break
    item.setdefault("local_searches", []).append({
        "at": now_iso(), "terms": terms, "scanned": scanned, "hits": hits,
    })
    save_pending(item)
    print("本地检索：扫描 %d 个文件，命中 %d 个。" % (scanned, len(hits)))
    for hit in hits:
        print("- [%s] %s｜%s" % (hit["root"], hit["path"], hit["snippet"][:180]))
    if not hits:
        print("- 本地未命中；已保留真实检索记录，不得把未命中写成库内已有。")
    return 0


def has_local_search(item):
    return any(isinstance(x, dict) and x.get("scanned", 0) > 0 for x in (item.get("local_searches") or []))


def markdown_block(item):
    local_parts = []
    for search in item.get("local_searches") or []:
        for hit in search.get("hits") or []:
            local_parts.append("%s/%s" % (hit.get("root"), hit.get("path")))
    local = "；".join(dict.fromkeys(local_parts)) or "本地检索未命中（已执行）"
    web_with_notes = []
    notes = item.get("web_notes") or []
    for index, url in enumerate(item.get("web") or []):
        note = notes[index] if index < len(notes) else ""
        web_with_notes.append("%s（%s）" % (url, note))
    return (
        "\n### %s｜%s\n- **来源问题**：%s\n- **新增**：%s\n- **依据**：%s\n"
        "- **外部来源**：%s\n- **本地核验**：%s\n- **问答回执**：%s\n"
    ) % ((item.get("tag") or item.get("q") or "知识增量")[:60], item.get("date"),
         item.get("q"), item.get("new"), item.get("basis"), "；".join(web_with_notes),
         local, item.get("receipt"))


def write_jsonl_candidate(name, item):
    path = EVO / name
    payload = {
        "date": item.get("date"), "question": item.get("q"), "knowledge": item.get("new"),
        "basis": item.get("basis"), "web": item.get("web"), "receipt": item.get("receipt"),
        "status": "待复核" if item.get("confidence") == "待考" else "已核证",
    }
    append(path, json.dumps(payload, ensure_ascii=False) + "\n")
    return path


def resolve_knowledge_target(target_file):
    if not target_file:
        return EVO / "知识手册增量.md"
    rel = Path(target_file)
    if rel.is_absolute() or ".." in rel.parts:
        raise ValueError("target-file 只能是知识库内的相对路径。")
    base = KB if PROJECT_MODE else KB / "reference" / "knowledge"
    path = (base / rel).resolve()
    if not str(path).lower().startswith(str(base.resolve()).lower()):
        raise ValueError("target-file 越界。")
    return path


def write_new_knowledge(item, target_file=""):
    new_value = (item.get("new") or "").strip()
    if new_value.lower() in NO_NEW_VALUES:
        return None
    target, block = item.get("target"), markdown_block(item)
    if target == "accumulated":
        append(ACC, block); return ACC
    if target == "verification":
        number = 1 + len(re.findall(r"^## V-", read(VER), re.M))
        append(VER, "\n## V-%03d · %s（%s）\n%s" % (number, item.get("q", "")[:50], item.get("date"), block))
        return VER
    if target == "market":
        path = (KB / "行情_香材市场参考_2026.md") if PROJECT_MODE else (KB / "reference" / "market-price-reference.md")
        append(path, block); return path
    if target == "knowledge":
        path = resolve_knowledge_target(target_file); append(path, block); return path
    if target == "formula":
        return write_jsonl_candidate("候选方库.jsonl" if PROJECT_MODE else "formula-inbox.jsonl", item)
    if target == "material":
        return write_jsonl_candidate("候选香材.jsonl" if PROJECT_MODE else "material-inbox.jsonl", item)
    if target == "processing":
        return write_jsonl_candidate("候选炮制.jsonl" if PROJECT_MODE else "processing-inbox.jsonl", item)
    raise ValueError("存在新增知识时 target 不能是 none。")


def canonical_receipt(item):
    data = {key: item.get(key) for key in (
        "id", "date", "q", "web", "web_hosts", "web_notes", "local_searches", "new", "basis", "target", "confidence"
    )}
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:20]


def merge_section_union(values):
    blocks, order, head = {}, [], ""
    pattern = re.compile(r"(?m)^(#{2,4}\s+.+)$")
    for value in values:
        if not value.strip():
            continue
        parts = pattern.split(value.replace("\r\n", "\n"))
        if parts[0].strip() and not head:
            head = parts[0].rstrip()
        for index in range(1, len(parts), 2):
            title = parts[index].strip()
            body = (parts[index] + parts[index + 1]).rstrip() + "\n"
            if title not in blocks:
                blocks[title] = body
                order.append(title)
    prefix = head + ("\n\n" if head else "")
    return prefix + "\n".join(blocks[key].rstrip() for key in order).rstrip() + "\n"


def installed_skill_roots():
    roots = []
    for parent in (Path.home() / ".workbuddy" / "skills", Path.home() / ".claude" / "skills"):
        candidate = parent / "gufa-xiangxue"
        if candidate.exists():
            roots.append(candidate)
    return roots


def sync_incremental():
    if not PROJECT_MODE:
        return 0
    destinations = [BUNDLE_REF, RELEASE_REF]
    for skill in installed_skill_roots():
        destinations.append(skill / "resources" / "reference")
    for src, name in ((ACC, "accumulated.md"), (VER, "verification-log.md")):
        paths = [src] + [dst / name for dst in destinations]
        merged = merge_section_union([read(path) for path in paths if Path(path).exists()])
        for path in paths:
            write(path, merged)
    market = KB / "行情_香材市场参考_2026.md"
    if market.exists():
        targets = [BUNDLE_REF / "market-price-reference.md", RELEASE_REF / "market-price-reference.md"]
        for skill in installed_skill_roots():
            targets.append(skill / "resources" / "reference" / "market-price-reference.md")
        for target in targets:
            write(target, read(market))
    return 0


def build_dashboard():
    rows = ledger_rows()
    modern = [row for row in rows if row.get("schema") == 2 and row.get("status") == "complete"]
    def parse_entries(text, marker):
        entries, current = [], None
        for line in text.splitlines():
            if line.startswith(marker):
                if current:
                    entries.append(current)
                title = line[len(marker):].strip()
                date_value = (re.findall(r"20\d{2}-\d{2}-\d{2}", title) or [""])[0]
                current = {"t": title, "b": [], "date": date_value, "d": date_value}
            elif current is not None:
                current["b"].append(line)
        if current:
            entries.append(current)
        for entry in entries:
            entry["b"] = "\n".join(entry["b"]).strip()
            if not entry["date"]:
                entry["date"] = (re.findall(r"20\d{2}-\d{2}-\d{2}", entry["b"]) or [""])[0]
                entry["d"] = entry["date"]
        return entries

    acc_items = parse_entries(read(ACC), "### ")[-80:]
    ver_items = parse_entries(read(VER), "## V-")[-50:]
    dash = {
        "updated": today_iso(),
        "counts": {"acc": len(re.findall(r"^### ", read(ACC), re.M)),
                   "ver": len(re.findall(r"^## V-", read(VER), re.M)),
                   "q": len(modern), "web": len(modern), "legacy": len(rows) - len(modern)},
        "ledger": [{"d": row.get("date"), "q": row.get("q"), "w": row.get("web"),
                    "n": row.get("new"), "receipt": row.get("receipt")} for row in modern[-80:]],
        "timeline": [], "acc": acc_items, "ver": ver_items,
    }
    by_date = {}
    for row in modern:
        by_date[row.get("date") or ""] = by_date.get(row.get("date") or "", 0) + 1
    dash["timeline"] = [{"d": key, "n": by_date[key]} for key in sorted(by_date) if key]
    atomic_json(DASH, dash)
    print("进化看板：完整事务 %d｜历史记录 %d" % (len(modern), len(rows) - len(modern)))
    return dash


def refresh_local_outputs():
    if not PROJECT_MODE:
        return
    sync_incremental()
    build_dashboard()
    builder = ROOT / "_tools" / "build_workbench.py"
    if builder.exists():
        result = subprocess.run([sys.executable, str(builder)], cwd=str(ROOT))
        if result.returncode:
            raise RuntimeError("离线系统重建失败，退出码 %d" % result.returncode)


def cmd_complete(args):
    item = get_pending()
    if args.id and args.id != item.get("id"):
        print("问答编号不匹配。待完成：%s" % item.get("id")); return 2
    if not has_local_search(item):
        print("拒绝完成：尚未执行本地 search。"); return 2
    urls, hosts, errors = validate_web(split_pipe(args.web))
    web_notes = split_pipe(args.web_notes)
    if len(web_notes) != len(urls) or any(len(note) < 4 for note in web_notes):
        errors.append("每个外部链接都必须有一条实质性核验摘要（--web-notes，顺序对应）")
    if errors:
        print("拒绝完成：" + "；".join(errors)); return 2
    new_value = (args.new or "").strip()
    no_new = new_value.lower() in NO_NEW_VALUES
    if not new_value:
        print("拒绝完成：--new 必须写新增知识，确无新增时写“无新增”。"); return 2
    if no_new and args.target != "none":
        print("拒绝完成：无新增时 --target 必须为 none。"); return 2
    if not no_new and args.target == "none":
        print("拒绝完成：有新增知识时必须选择结构化回写目标。"); return 2
    item.update({
        "completed_at": now_iso(), "status": "complete", "web": urls, "web_hosts": hosts,
        "web_notes": web_notes,
        "new": new_value, "basis": args.basis.strip(), "tag": args.tag or "",
        "target": args.target, "confidence": args.confidence,
        "answer_summary": (args.answer_summary or "").strip(),
    })
    item["receipt"] = canonical_receipt(item)
    try:
        written = write_new_knowledge(item, args.target_file)
        item["written_to"] = safe_rel(written, ROOT) if written else "none"
        append(LEDGER, json.dumps(item, ensure_ascii=False) + "\n")
        save_pending(None)
    except Exception as exc:
        print("完成失败，待办仍保留：%s" % exc); return 3
    try:
        refresh_local_outputs()
    except Exception as exc:
        # 问答事实与知识回写已经安全落盘，不因展示层重建失败制造重复台账；
        # 留下脏标记供 publish/check 处理。
        atomic_json(EVO / "release-dirty.json", {"at": now_iso(), "id": item["id"], "error": str(exc)})
        print("警告：问答已闭环，但展示/发布刷新失败，已标记待发布：%s" % exc)
    print("完成：%s｜回执 %s｜回写 %s" % (item["id"], item["receipt"], item["written_to"]))
    return 0


def cmd_guard(args):
    pending = get_pending(required=False)
    if isinstance(pending, dict) and pending.get("status") == "open":
        print("门禁失败：仍有未完成问答 %s" % pending.get("id")); return 2
    rows = ledger_rows()
    matches = [row for row in rows if row.get("schema") == 2 and row.get("status") == "complete"
               and (not args.id or row.get("id") == args.id)]
    if not matches:
        print("门禁失败：没有找到完整问答回执。"); return 2
    row = matches[-1]
    _, hosts, errors = validate_web(row.get("web") or [])
    if (errors or len(row.get("web_notes") or []) != len(row.get("web") or []) or
            not has_local_search(row) or not row.get("receipt")):
        print("门禁失败：记录不完整。" + "；".join(errors)); return 2
    if canonical_receipt(row) != row.get("receipt"):
        print("门禁失败：回执校验不一致，记录可能被修改。"); return 2
    print("门禁通过：%s｜回执 %s｜外部 %d 域｜本地检索 %d 次" % (
        row.get("id"), row.get("receipt"), len(hosts), len(row.get("local_searches") or [])))
    return 0


def cmd_abandon(args):
    item = get_pending()
    if args.id and args.id != item.get("id"):
        print("问答编号不匹配。"); return 2
    item.update({"status": "abandoned", "completed_at": now_iso(), "reason": args.reason.strip()})
    append(LEDGER, json.dumps(item, ensure_ascii=False) + "\n")
    save_pending(None)
    print("已明确终止：%s" % item.get("id")); return 0


def validate_row(row):
    problems = []
    if row.get("schema") != 2:
        return ["历史格式（不纳入新门禁）"]
    if row.get("status") == "abandoned":
        return [] if row.get("reason") else ["终止记录缺少原因"]
    if row.get("status") != "complete":
        problems.append("状态不是 complete")
    _, _, web_errors = validate_web(row.get("web") or [])
    problems.extend(web_errors)
    if len(row.get("web_notes") or []) != len(row.get("web") or []):
        problems.append("外部来源缺少逐条核验摘要")
    if not has_local_search(row):
        problems.append("没有真实本地检索")
    if not row.get("new"):
        problems.append("没有新增知识处置结论")
    if not row.get("receipt") or canonical_receipt(row) != row.get("receipt"):
        problems.append("回执缺失或不一致")
    return problems


def cmd_check(args):
    problems = []
    pending = get_pending(required=False)
    if isinstance(pending, dict) and pending.get("status") == "open":
        problems.append("存在未闭环问答：%s" % pending.get("id"))
    rows = ledger_rows()
    modern = [row for row in rows if row.get("schema") == 2]
    invalid = []
    for row in modern:
        errors = validate_row(row)
        if errors:
            invalid.append((row.get("id", "?"), errors))
    if invalid:
        problems.append("新格式问答中有 %d 条不完整" % len(invalid))
    dirty = EVO / "release-dirty.json"
    print("进化门禁：新闭环 %d｜历史记录 %d｜待办 %s" % (
        len(modern), len(rows) - len(modern), "有" if pending else "无"))
    for qid, errors in invalid[:10]:
        print("- %s：%s" % (qid, "；".join(errors)))
    for problem in problems:
        print("[缺口] " + problem)
    if dirty.exists():
        print("[提示] 问答闭环有效，但离线展示/发布产物待刷新：%s" % read(dirty).strip())
    if not problems:
        print("[通过] 所有新制度问答均具备双来源、本地检索、知识处置和有效回执。")
    return 1 if args.strict and problems else 0


def cmd_status(_args=None):
    rows = ledger_rows()
    modern = [row for row in rows if row.get("schema") == 2 and row.get("status") == "complete"]
    pending = get_pending(required=False)
    print("模式：%s" % ("项目" if PROJECT_MODE else "客户技能"))
    print("知识增量：%d 条｜核证：%d 条｜完整问答：%d｜历史记录：%d" % (
        len(re.findall(r"^### ", read(ACC), re.M)), len(re.findall(r"^## V-", read(VER), re.M)),
        len(modern), len(rows) - len(modern)))
    print("待完成：%s" % ((pending.get("id") + "｜" + pending.get("q", "")) if isinstance(pending, dict) else "无"))
    return 0


def cmd_record(args):
    if not get_pending(required=False):
        rc = cmd_begin(argparse.Namespace(q=args.q, id="", date=args.date))
        if rc: return rc
    pending = get_pending()
    if not has_local_search(pending):
        rc = cmd_search(argparse.Namespace(id=pending.get("id"), terms=args.terms or args.q, limit=8))
        if rc: return rc
    has_new = args.new and args.new.lower() not in NO_NEW_VALUES
    return cmd_complete(argparse.Namespace(
        id=pending.get("id"), web=args.web, new=args.new or "无新增",
        web_notes="|".join("兼容记录：%s" % url_host(url) for url in split_pipe(args.web)),
        basis=args.basis or "见本地与外部检索", tag=args.tag,
        target=args.file if has_new else "none", target_file="", confidence="已核证",
        answer_summary="兼容 record 命令"))


def cmd_sync(_args=None):
    if not PROJECT_MODE:
        print("客户技能模式无需跨目录同步，知识已直接写入当前技能。"); return 0
    sync_incremental(); build_dashboard()
    print("累计知识、行情、看板已同步到 Bundle、发布版和已安装技能。"); return 0


def cmd_rebuild(_args=None):
    if not PROJECT_MODE:
        print("客户技能模式不含离线系统构建链；本地知识已立即生效。"); return 0
    refresh_local_outputs(); return 0


def cmd_publish(args):
    if not PROJECT_MODE:
        print("publish 仅限项目维护者。"); return 2
    refresh_local_outputs()
    scripts = ["inject_release_resources.py", "sync_installed.py"]
    if not args.no_pack:
        scripts.append("pack_release_v31.py")
    venv_candidates = [
        Path.home() / ".workbuddy" / "binaries" / "python" / "envs" / "default" / "Scripts" / "python.exe",
        Path.home() / ".workbuddy" / "binaries" / "python" / "envs" / "default" / "bin" / "python",
    ]
    rich_python = next((str(path) for path in venv_candidates if path.exists()), sys.executable)
    for name in scripts:
        python_bin = rich_python if name == "inject_release_resources.py" else sys.executable
        result = subprocess.run([python_bin, str(ROOT / "_tools" / name)], cwd=str(ROOT))
        if result.returncode:
            print("发布失败：%s 返回 %d" % (name, result.returncode)); return result.returncode
    try:
        (EVO / "release-dirty.json").unlink()
    except FileNotFoundError:
        pass
    print("发布闭环完成：资源注入、安装端同步%s。" % ("、安装包重建" if not args.no_pack else "")); return 0


def main():
    parser = argparse.ArgumentParser(description="古法香学专家 · 逐问进化引擎")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("begin"); p.add_argument("--q", required=True); p.add_argument("--id", default=""); p.add_argument("--date", default=""); p.set_defaults(func=cmd_begin)
    p = sub.add_parser("search"); p.add_argument("--id", default=""); p.add_argument("--terms", required=True); p.add_argument("--limit", type=int, default=12); p.set_defaults(func=cmd_search)
    p = sub.add_parser("complete"); p.add_argument("--id", default=""); p.add_argument("--web", required=True); p.add_argument("--web-notes", required=True, help="与 URL 顺序对应的核验摘要，用 | 分隔"); p.add_argument("--new", required=True); p.add_argument("--basis", required=True); p.add_argument("--tag", default=""); p.add_argument("--target", required=True, choices=["none", "accumulated", "verification", "market", "knowledge", "formula", "material", "processing"]); p.add_argument("--target-file", default=""); p.add_argument("--confidence", default="已核证", choices=["已核证", "待考"]); p.add_argument("--answer-summary", default=""); p.set_defaults(func=cmd_complete)
    p = sub.add_parser("guard"); p.add_argument("--id", default=""); p.set_defaults(func=cmd_guard)
    p = sub.add_parser("abandon"); p.add_argument("--id", default=""); p.add_argument("--reason", required=True); p.set_defaults(func=cmd_abandon)
    p = sub.add_parser("status"); p.set_defaults(func=cmd_status)
    p = sub.add_parser("check"); p.add_argument("--strict", action="store_true"); p.set_defaults(func=cmd_check)
    p = sub.add_parser("record"); p.add_argument("--q", required=True); p.add_argument("--web", required=True); p.add_argument("--new", default=""); p.add_argument("--basis", default=""); p.add_argument("--tag", default=""); p.add_argument("--file", default="accumulated", choices=["accumulated", "verification"]); p.add_argument("--date", default=""); p.add_argument("--terms", default=""); p.set_defaults(func=cmd_record)
    p = sub.add_parser("sync"); p.set_defaults(func=cmd_sync)
    p = sub.add_parser("dashboard"); p.set_defaults(func=lambda _a: (build_dashboard() and 0))
    p = sub.add_parser("rebuild"); p.set_defaults(func=cmd_rebuild)
    p = sub.add_parser("publish"); p.add_argument("--no-pack", action="store_true"); p.set_defaults(func=cmd_publish)

    args = parser.parse_args()
    if not args.cmd:
        return cmd_status(args)
    return args.func(args) or 0


if __name__ == "__main__":
    sys.exit(main())
