# -*- coding: utf-8 -*-
"""check_script_inventory.py — 软检查：README「目录结构」的目录树清单是否与磁盘一致。

README 的目录树是手写的：文件一多，目录树里的清单就会悄悄落后。
第460轮把 scripts/ 清单当成待办记下来；第461轮给它一个检查器；
第462轮把同一套双向比对扩到 data/ 子树（只认 *.json，含脚本生成的报告）；
第463轮再把同一套比对扩到 docs/ 与 schema/ 子树（docs/ 含 .nojekyll 与 README.md）。

做法：
  1. 只认 README 的「## 目录结构」小节里那一个围栏代码块；
  2. 在该块里分别找 `docs/`、`schema/`、`data/`、`scripts/` 节点行，往下读各自的子行，
     按各子树的后缀白名单/名字正则抽文件名（scripts/ 认 *.py/*.sh，data/ 与 schema/ 认 *.json，
     docs/ 认 *.html/*.py/*.md 与点文件 .nojekyll）；
  3. 与对应目录实际列出的普通文件（按后缀过滤，忽略 `__pycache__` 这类目录）
     分别双向比对：
     - undocumented：磁盘上有、目录树没登记；
     - ghost：目录树登记了、磁盘上没有（改名或删文件后留下的幽灵）。
  4. 四个子树各报各的分母（登记数、实际数）与差集，免得一组通过被读成整棵树通过。

输出报告：--write-report 写 data/script_inventory_report.json。恒 exit 0（软检查），
未登记 / 幽灵条目以 warn 形式在 quality_audit.py 里出现，不判 error、不改退出码。

用法：python3 scripts/check_script_inventory.py [--write-report]
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
DATA_DIR = os.path.join(ROOT, "data")
DOCS_DIR = os.path.join(ROOT, "docs")
SCHEMA_DIR = os.path.join(ROOT, "schema")
REPORT = os.path.join(ROOT, "data", "script_inventory_report.json")
SECTION = "## 目录结构"
TREE_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.(?:py|sh))\b")
DATA_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.json)\b")
DOCS_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.(?:html|py|md)|\.nojekyll)\b")
SCHEMA_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.json)\b")
SCRIPT_EXTS = (".py", ".sh")
DATA_EXTS = (".json",)
DOCS_EXTS = (".html", ".py", ".md", ".nojekyll")
SCHEMA_EXTS = (".json",)


def _section_block(text):
    """取出「## 目录结构」小节里的第一个围栏代码块（去围栏）。"""
    i = text.find(SECTION)
    if i < 0:
        return None, None
    j = text.find("\n## ", i + len(SECTION))
    body = text[i:j if j > 0 else len(text)]
    m = re.search(r"```[^\n]*\n(.*?)```", body, re.S)
    if not m:
        return body, None
    return body, m.group(1)


def _documented(text, node, entry_re):
    """从 README 目录树的 `<node>` 子树里抽文件名（只认该节点下一层的子行）。"""
    _body, block = _section_block(text)
    if block is None:
        return [], "no-tree-block"
    lines = block.splitlines()
    start = None
    for k, ln in enumerate(lines):
        stripped = ln.strip().lstrip("│├└─ ").strip()
        if stripped.startswith(node + "/") or stripped == node:
            start = k
            break
    if start is None:
        return [], "no-" + node.replace("/", "-") + "-node"
    names = []
    # 子行缩进比节点那一行深；遇到回到同级或更浅的行就停。
    for ln in lines[start + 1:]:
        if not ln.strip():
            continue
        m = entry_re.match(ln)
        if not m:
            break
        name = m.group(1)
        if name not in names:
            names.append(name)
    return names, None


def documented_scripts(text):
    """从 README 目录树的 scripts/ 子树里抽脚本名（只认 scripts/ 下一层的子行）。"""
    return _documented(text, "scripts", TREE_ENTRY_RE)


def documented_data(text):
    """从 README 目录树的 data/ 子树里抽数据文件名（只认 data/ 下一层的子行）。"""
    return _documented(text, "data", DATA_ENTRY_RE)


def documented_docs(text):
    """从 README 目录树的 docs/ 子树里抽文件名（含 .nojekyll 与 README.md）。"""
    return _documented(text, "docs", DOCS_ENTRY_RE)


def documented_schema(text):
    """从 README 目录树的 schema/ 子树里抽文件名（只认 schema/ 下一层的子行）。"""
    return _documented(text, "schema", SCHEMA_ENTRY_RE)


def _actual_files(path, exts):
    """目录里的实际文件（只列普通文件，目录如 __pycache__ 不算）。"""
    if not os.path.isdir(path):
        return []
    out = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        if os.path.isfile(full) and name.endswith(exts):
            out.append(name)
    return out


def actual_scripts(path=SCRIPTS_DIR):
    """scripts/ 目录里的实际脚本。"""
    return _actual_files(path, SCRIPT_EXTS)


def actual_data(path=DATA_DIR):
    """data/ 目录里的实际 json 文件（含脚本生成的报告，不区分源与产物）。"""
    return _actual_files(path, DATA_EXTS)


def actual_docs(path=DOCS_DIR):
    """docs/ 目录里的实际文件（含 .nojekyll 与 README.md）。"""
    return _actual_files(path, DOCS_EXTS)


def actual_schema(path=SCHEMA_DIR):
    """schema/ 目录里的实际 json 契约文件。"""
    return _actual_files(path, SCHEMA_EXTS)


def _diff(doc, act):
    undocumented = [n for n in act if n not in doc]
    ghost = [n for n in doc if n not in act]
    return undocumented, ghost


def _partition(text, node, entry_re, path, exts):
    """单个子树的比对分区：抽名 + 枚举 + 双向差集。"""
    doc, err = _documented(text, node, entry_re)
    act = _actual_files(path, exts)
    undocumented, ghost = _diff(doc, act)
    return {
        "section": SECTION + " / " + node + "/",
        "parse_error": err,
        "documented": doc,
        "actual": act,
        "undocumented": undocumented,
        "ghost": ghost,
        "ok": (err is None and not undocumented and not ghost),
    }


def build_report():
    """返回报告 dict（不写盘、不打印）。"""
    with open(README, encoding="utf-8") as f:
        text = f.read()
    doc, err = documented_scripts(text)
    act = actual_scripts()
    undocumented, ghost = _diff(doc, act)

    data_part = _partition(text, "data", DATA_ENTRY_RE, DATA_DIR, DATA_EXTS)
    docs_part = _partition(text, "docs", DOCS_ENTRY_RE, DOCS_DIR, DOCS_EXTS)
    schema_part = _partition(text, "schema", SCHEMA_ENTRY_RE, SCHEMA_DIR, SCHEMA_EXTS)

    report = {
        "generated_by": "scripts/check_script_inventory.py",
        "readme": "README.md",
        "section": SECTION + " / scripts/",
        "parse_error": err,
        "documented": doc,
        "actual": act,
        "undocumented": undocumented,
        "ghost": ghost,
        "data": data_part,
        "docs": docs_part,
        "schema": schema_part,
        "ok": (
            err is None
            and not undocumented
            and not ghost
            and data_part["ok"]
            and docs_part["ok"]
            and schema_part["ok"]
        ),
        "counts": {
            "documented": len(doc),
            "actual": len(act),
            "undocumented": len(undocumented),
            "ghost": len(ghost),
            "data_documented": len(data_part["documented"]),
            "data_actual": len(data_part["actual"]),
            "data_undocumented": len(data_part["undocumented"]),
            "data_ghost": len(data_part["ghost"]),
            "docs_documented": len(docs_part["documented"]),
            "docs_actual": len(docs_part["actual"]),
            "docs_undocumented": len(docs_part["undocumented"]),
            "docs_ghost": len(docs_part["ghost"]),
            "schema_documented": len(schema_part["documented"]),
            "schema_actual": len(schema_part["actual"]),
            "schema_undocumented": len(schema_part["undocumented"]),
            "schema_ghost": len(schema_part["ghost"]),
        },
    }
    return report


def main():
    report = build_report()
    if "--write-report" in sys.argv:
        with open(REPORT, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
    c = report["counts"]
    print(
        "script_inventory: README 目录树 scripts/ 登记 %d 支 / 实际 %d 支（未登记 %d、幽灵 %d）；"
        "data/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）；"
        "docs/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）；"
        "schema/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）%s"
        % (
            c["documented"],
            c["actual"],
            c["undocumented"],
            c["ghost"],
            c["data_documented"],
            c["data_actual"],
            c["data_undocumented"],
            c["data_ghost"],
            c["docs_documented"],
            c["docs_actual"],
            c["docs_undocumented"],
            c["docs_ghost"],
            c["schema_documented"],
            c["schema_actual"],
            c["schema_undocumented"],
            c["schema_ghost"],
            "" if report["ok"] else "  ← 不一致",
        )
    )
    if report["parse_error"]:
        print("  scripts parse_error:", report["parse_error"])
    for n in report["undocumented"]:
        print("  scripts 未登记:", n)
    for n in report["ghost"]:
        print("  scripts 幽灵条目:", n)
    for key, label in (("data", "data"), ("docs", "docs"), ("schema", "schema")):
        part = report[key]
        if part["parse_error"]:
            print("  %s parse_error:" % label, part["parse_error"])
        for n in part["undocumented"]:
            print("  %s 未登记:" % label, n)
        for n in part["ghost"]:
            print("  %s 幽灵条目:" % label, n)
    return 0


if __name__ == "__main__":
    sys.exit(main())