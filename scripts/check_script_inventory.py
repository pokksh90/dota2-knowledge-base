# -*- coding: utf-8 -*-
"""check_script_inventory.py — 软检查：README「目录结构」的 scripts/ 与 data/ 清单是否与磁盘一致。

README 的目录树是手写的：脚本或数据文件一多，目录树里的清单就会悄悄落后。
第460轮把 scripts/ 清单当成待办记下来；第461轮给它一个检查器；
第462轮把同一套双向比对扩到 data/ 子树（只认 *.json，含脚本生成的报告）。

做法：
  1. 只认 README 的「## 目录结构」小节里那一个围栏代码块；
  2. 在该块里分别找 `scripts/` 与 `data/` 两行，往下读各自的子行（缩进层），
     scripts/ 用正则抽 `*.py` / `*.sh`，data/ 用正则抽 `*.json`；
  3. 与 `scripts/`、`data/` 目录实际列出的普通文件（按后缀过滤，忽略 `__pycache__` 这类目录）
     分别双向比对：
     - undocumented：磁盘上有、目录树没登记；
     - ghost：目录树登记了、磁盘上没有（改名或删文件后留下的幽灵）。
  4. 两个子树各报各的分母（登记数、实际数）与差集，免得一组通过被读成整棵树通过。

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
REPORT = os.path.join(ROOT, "data", "script_inventory_report.json")
SECTION = "## 目录结构"
TREE_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_]+\.(?:py|sh))\b")
DATA_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_]+\.json)\b")
SCRIPT_EXTS = (".py", ".sh")
DATA_EXTS = (".json",)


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


def _diff(doc, act):
    undocumented = [n for n in act if n not in doc]
    ghost = [n for n in doc if n not in act]
    return undocumented, ghost


def build_report():
    """返回报告 dict（不写盘、不打印）。"""
    with open(README, encoding="utf-8") as f:
        text = f.read()
    doc, err = documented_scripts(text)
    act = actual_scripts()
    undocumented, ghost = _diff(doc, act)

    d_doc, d_err = documented_data(text)
    d_act = actual_data()
    d_undocumented, d_ghost = _diff(d_doc, d_act)
    data_ok = (d_err is None and not d_undocumented and not d_ghost)

    report = {
        "generated_by": "scripts/check_script_inventory.py",
        "readme": "README.md",
        "section": SECTION + " / scripts/",
        "parse_error": err,
        "documented": doc,
        "actual": act,
        "undocumented": undocumented,
        "ghost": ghost,
        "data": {
            "section": SECTION + " / data/",
            "parse_error": d_err,
            "documented": d_doc,
            "actual": d_act,
            "undocumented": d_undocumented,
            "ghost": d_ghost,
            "ok": data_ok,
        },
        "ok": (err is None and not undocumented and not ghost and data_ok),
        "counts": {
            "documented": len(doc),
            "actual": len(act),
            "undocumented": len(undocumented),
            "ghost": len(ghost),
            "data_documented": len(d_doc),
            "data_actual": len(d_act),
            "data_undocumented": len(d_undocumented),
            "data_ghost": len(d_ghost),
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
        "data/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）%s"
        % (
            c["documented"],
            c["actual"],
            c["undocumented"],
            c["ghost"],
            c["data_documented"],
            c["data_actual"],
            c["data_undocumented"],
            c["data_ghost"],
            "" if report["ok"] else "  ← 不一致",
        )
    )
    if report["parse_error"]:
        print("  scripts parse_error:", report["parse_error"])
    for n in report["undocumented"]:
        print("  scripts 未登记:", n)
    for n in report["ghost"]:
        print("  scripts 幽灵条目:", n)
    if report["data"]["parse_error"]:
        print("  data parse_error:", report["data"]["parse_error"])
    for n in report["data"]["undocumented"]:
        print("  data 未登记:", n)
    for n in report["data"]["ghost"]:
        print("  data 幽灵条目:", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())