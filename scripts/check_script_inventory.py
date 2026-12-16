# -*- coding: utf-8 -*-
"""check_script_inventory.py — 软检查：README「目录结构」的 scripts/ 清单是否与磁盘一致。

README 的目录树是手写的：scripts/ 后缀一多，目录树里的脚本清单就会悄悄落后。
第460轮把它当成待办记下来；第461轮给它一个检查器，让「清单」从口头约定变成可验证契约。

做法：
  1. 只认 README 的「## 目录结构」小节里那一个围栏代码块；
  2. 在该块里找 `scripts/` 那一行，往下读它的子行（`    ├──` / `    └──` 缩进层），
     用正则抽文件名（仅 `*.py` / `*.sh`，带子目录路径或额外说明不算）；
  3. 与 `scripts/` 目录实际列出的 `*.py` / `*.sh`（忽略 `__pycache__` 这类目录）双向比对：
     - undocumented：磁盘上有、目录树没登记；
     - ghost：目录树登记了、磁盘上没有（改名或删脚本后留下的幽灵）。
  4. 通过也报分母（登记数、实际数），免得空清单也全绿。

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
REPORT = os.path.join(ROOT, "data", "script_inventory_report.json")
SECTION = "## 目录结构"
TREE_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_]+\.(?:py|sh))\b")
SCRIPT_EXTS = (".py", ".sh")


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


def documented_scripts(text):
    """从 README 目录树的 scripts/ 子树里抽文件名（只认 scripts/ 下一层的子行）。"""
    _body, block = _section_block(text)
    if block is None:
        return [], "no-tree-block"
    lines = block.splitlines()
    start = None
    for k, ln in enumerate(lines):
        stripped = ln.strip().lstrip("│├└─ ").strip()
        if stripped.startswith("scripts/") or stripped == "scripts":
            start = k
            break
    if start is None:
        return [], "no-scripts-node"
    names = []
    # 子行缩进比 scripts/ 那一行深；遇到回到同级或更浅的行就停。
    for ln in lines[start + 1:]:
        if not ln.strip():
            continue
        m = TREE_ENTRY_RE.match(ln)
        if not m:
            break
        name = m.group(1)
        if name not in names:
            names.append(name)
    return names, None


def actual_scripts(path=SCRIPTS_DIR):
    """scripts/ 目录里的实际脚本（只列文件，目录如 __pycache__ 不算）。"""
    if not os.path.isdir(path):
        return []
    out = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        if os.path.isfile(full) and name.endswith(SCRIPT_EXTS):
            out.append(name)
    return out


def build_report():
    """返回报告 dict（不写盘、不打印）。"""
    with open(README, encoding="utf-8") as f:
        text = f.read()
    doc, err = documented_scripts(text)
    act = actual_scripts()
    undocumented = [n for n in act if n not in doc]
    ghost = [n for n in doc if n not in act]
    report = {
        "generated_by": "scripts/check_script_inventory.py",
        "readme": "README.md",
        "section": SECTION + " / scripts/",
        "parse_error": err,
        "documented": doc,
        "actual": act,
        "undocumented": undocumented,
        "ghost": ghost,
        "ok": (err is None and not undocumented and not ghost),
        "counts": {
            "documented": len(doc),
            "actual": len(act),
            "undocumented": len(undocumented),
            "ghost": len(ghost),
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
        "script_inventory: README 目录树登记 %d 支 / scripts/ 实际 %d 支；未登记 %d、幽灵 %d%s"
        % (
            c["documented"],
            c["actual"],
            c["undocumented"],
            c["ghost"],
            "" if report["ok"] else "  ← 不一致",
        )
    )
    if report["parse_error"]:
        print("  parse_error:", report["parse_error"])
    for n in report["undocumented"]:
        print("  未登记:", n)
    for n in report["ghost"]:
        print("  幽灵条目:", n)
    return 0


if __name__ == "__main__":
    sys.exit(main())