# -*- coding: utf-8 -*-
"""check_script_inventory.py — 软检查：README「目录结构」的目录树清单是否与磁盘一致。

README 的目录树是手写的：文件一多，目录树里的清单就会悄悄落后。
第460轮把 scripts/ 清单当成待办记下来；第461轮给它一个检查器；
第462轮把同一套双向比对扩到 data/ 子树（只认 *.json，含脚本生成的报告）；
第463轮再把同一套比对扩到 docs/ 与 schema/ 子树（docs/ 含 .nojekyll 与 README.md）。
第464轮补查目录树每一行的行尾注释：文件行必须有 `#` 注释，且注释里标了「生成物」的行
必须写出一个真实存在 scripts/ 里的生成脚本名（只查注释里能被机器判定的这一半）。
第466轮再把比对补到仓库根顶层：目录树顶行（行首 `├──` / `└──`）里的 `*.md` / `*.json`
文件（README.md、index.json、backlog.json）与仓库根目录实际的普通 `*.md` / `*.json` 双向比对，
点文件（如 .gitignore）不在口径内；四棵子树之外多一个「顶层文件」分区。
第467轮再补仓库根顶层目录：目录树顶行以 `/` 结尾的目录节点行（docs/、schema/、data/、scripts/）
与仓库根实际存在的非点目录双向比对（隐藏目录如 .git、以及 __pycache__ 这类工具目录不在口径内），
四棵子树的节点行本身是否有对应目录、目录有没有多出未登记的，都由这个「顶层目录」分区回答。
第471轮给行尾注释加职责前缀检查：注释必须以 `职责：` 开头且职责在前缀词表内（说明、索引、进度、
配置、模板、契约、构建、维护、采集、发布、数据、生成物、软检查、审计、收尾同步），
缺前缀与未知前缀分列两个清单，只判前缀词表成员、不判角色与文件是否匹配。
第472轮补查 README「质量审计与软检查（口径说明）」的口径表与「**必须按这个顺序跑**」命令块正文里
提到的 `scripts/` 脚本名，与目录树注释职责为 审计／软检查／收尾同步 的三类实际脚本双向比对：
提到但磁盘没有记幽灵、三类脚本在这两处都没出现记未提及、出现在这两处但职责不属三类记角色不符；
只认带 `scripts/` 前缀的 `*.py` / `*.sh` 路径，`docs/build.py` 等非 scripts/ 路径不在口径内。
第473轮给职责前缀补作用域检查：先前只判前缀在十五词词表内，任何文件行写任何角色都能通过；
本轮按目录树把文件行归入 顶层文件、docs/、schema/、data/、scripts/ 五个作用域，每个作用域声明
允许的职责前缀集合（SCOPE_ROLES），前缀在词表内但不属该作用域允许集合的记入 prefix_scope_invalid
（附文件名、前缀、作用域），仍只判结构不判角色与文件真实职责是否相符。
第475轮把口径说明小节里表格行与围栏命令块之外的说明正文也纳入脚本名扫描：正文里带 `scripts/`
前缀的脚本名只用于幽灵与角色不符核对（正文里提到不存在的脚本、或提到职责不属三类的脚本都会报），
不计入口径表与命令块那两份「已提及」集合去满足未提及检查，另以 prose_mentioned / prose_only 分列。
第476轮给 runbook 分区补 --selftest 自检：runbook 检查过去只在真实 README 上跑，围栏跳过、表格行跳过、
仅正文不能顶替未提及、正文幽灵与正文角色不符这些分支都没有回归保护；本轮新增可注入 README 文本的夹具
用例，并把 _runbook_partition() 的实际脚本清单参数化（默认仍取真实 scripts/ 目录），
自检在内存里跑八条用例、不读仓库文件、不碰真实报告，也不改报告字段或 counts 键数。

做法：
  1. 只认 README 的「## 目录结构」小节里那一个围栏代码块；
  2. 在该块里分别找 `docs/`、`schema/`、`data/`、`scripts/` 节点行，往下读各自的子行，
     按各子树的后缀白名单/名字正则抽文件名（scripts/ 认 *.py/*.sh，data/ 与 schema/ 认 *.json，
     docs/ 认 *.html/*.py/*.md 与点文件 .nojekyll）；顶层文件只认行首顶格的 `├──` / `└──` 行里
     以 *.md / *.json 结尾的名字（目录行与点文件不算）；
  3. 与对应目录实际列出的普通文件（按后缀过滤，忽略 `__pycache__` 这类目录）
     分别双向比对：
     - undocumented：磁盘上有、目录树没登记；
     - ghost：目录树登记了、磁盘上没有（改名或删文件后留下的幽灵）。
  4. 四个子树与顶层文件分区各报各的分母（登记数、实际数）与差集，免得一组通过被读成整棵树通过；
  5. 再扫同一围栏块里的文件行（按行首字形剥掉树线、按 `#` 拆成名字与注释）：
     - 没有 `#` 或注释为空的行记入 uncommented；
     - data/ 子树里注释含「生成物」的行必须在注释里写出 `*.py` / `*.sh` 脚本名、
       且在 scripts/ 实际清单内，否则记入 generated_missing_script；
     - 注释必须以 `前缀：` 开头且前缀在 ROLE_PREFIXES 词表内：没有冒号前缀记入 prefix_missing，
       前缀不在词表记入 prefix_unknown（第471轮）。
     注释文字准不准、列对齐好不好看不判，只判「有没有注释」「生成物有没有写对脚本名」
     与「职责前缀是否在词表内」；第473轮再判前缀是否属于该文件行所在作用域允许集合。
  6. 第472轮扩到 README 口径说明：从「## 质量审计与软检查（口径说明）」里的表格行与
     「**必须按这个顺序跑**」下方围栏代码块正文抽带 `scripts/` 前缀的 `*.py` / `*.sh` 名字，
     与目录树注释职责属于 审计／软检查／收尾同步 的实际脚本双向比对（未提及、幽灵、角色不符）；
     第475轮再把该小节表格行与围栏代码块之外的说明正文里同样形状的脚本名抽出来，
     只并入幽灵与角色不符的核对范围，不计入满足未提及检查的已提及集合；
     第476轮给这一分区加 --selftest，夹具文本注入内存跑八条用例，不读写仓库文件与报告。

输出报告：--write-report 写 data/script_inventory_report.json。普通运行恒 exit 0（软检查），
--write-report 写入失败返回 2、写后重读/解析失败或内容不一致返回 1；
未登记 / 幽灵条目以 warn 形式在 quality_audit.py 里出现，不判 error、不改退出码。

第486轮补 --selftest 输出路径卫生断言：runbook 自检只打印逐例 PASS/FAIL 与内存夹具
标签，输出里不应出现真实仓库绝对路径或 README 绝对路径、也不应出现斜杠路径；
追加三条用例检查已记录的逐例结果行，合计十一条，仍不读真实 README、不写报告、
不改报告字段与 counts 键。

第494轮给 --write-report 补 write_report() 写后重读校验：写入后重读文本、json.loads 解析并与内存报告逐值比较，
成功返回 0，写后读取异常/解析失败/内容不一致返回 1（保留已写文件），写入本身 OSError 返回 2；
诊断只用稳定相对标签 data/script_inventory_report.json 与异常类型名；main 透传非零返回码。
自检原地追加三条写后重读用例，合计十四条，仍不读真实 README、不写真实报告、不改报告字段与 counts 键数。

第 498 轮：本脚本自检里的路径卫生断言从内联子串判断改为 _path_leaks(text, paths) 的路径词边界口径
（与 quality_audit._path_leaks 第 497 轮一致：针后遇字母/数字/下划线/连字符/点/反斜杠视为更长名字跳过，
斜杠与分隔符/结尾命中；针前遇路径名字符跳过），并新增一条正负用例：同名前缀兄弟目录与嵌在更长
路径尾部的同名片段不命中，子路径与带分隔符的精确路径仍命中；自检十四条→十五条。

用法：python3 scripts/check_script_inventory.py [--write-report|--selftest]

第 499 轮：新增本地 _exception_summary(exc, base=None)，把仓库根、base 目录与异常自带的绝对
filename/filename2 换成 <file> 占位符并把多行异常压成单行（与 quality_audit 第 491 轮同口径），
write_report() 的写报告失败/写后校验读取失败/解析失败三行诊断在异常类型名后追加该摘要，
写失败按目标文件所在目录、写后失败按报告路径所在目录取 base，输出仍只带相对标签与占位符；
自检追加一条：SyntaxError 绝对文件名与含临时目录的多行 PermissionError 均被替换并压成一行，
write_report 捕获的多行异常输出仍单行且不含临时目录/仓库根；自检十五条→十六条。

第 501 轮：给本地 _path_leaks 补一条自检用例（用例名 path-hygiene-guard-dedupes-needles-and-resumes-scan）：
逆序文本配正序针表且混入重复针与空串时，返回表仍严格按传入针序去重；同一段文本先被同名前缀
兄弟目录与嵌入路径尾部边界拒绝后，扫描从下一位置继续并在后续合法子路径处命中。自检十六条→十七条。

第 505 轮：给既有的整段自检输出路径卫生断言补一条注入路径正向探针用例
（output-hygiene-guard-turns-red-on-injected-repo-and-readme-paths）：把仓库根与 README
绝对路径分别嵌进 selftest 风格文本，断言 _path_leaks 严格返回 [ROOT] 与 [README]，并用
emitted_text 对 (ROOT, README) 双重针再确认干净输出返回空表，避免恒空守卫让原断言空转；
自检十七条→十八条，仍不读真实 README、不写真实报告。

第 507 轮：把第505轮的独立 "probe " 注入文本改拼进与实际记录行同格式的 emitted_text 通道
（root_line 含 ROOT/x.py、readme_line 含 README），并追加一条
output-hygiene-guard-turns-red-on-injected-record-needle-order 用例：同一段 emitted_text
先拼仓库根记录行再拼 README 记录行，按 (ROOT, README) 针表断言返回 [ROOT, README]、
按 (README, ROOT) 断言返回 [README, ROOT]，原 emitted_text 仍为空表；自检十八条→十九条，
仍不读真实 README、不写真实报告。
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
README = os.path.join(ROOT, "README.md")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")
DATA_DIR = os.path.join(ROOT, "data")
DOCS_DIR = os.path.join(ROOT, "docs")
SCHEMA_DIR = os.path.join(ROOT, "schema")
REPORT = os.path.join(ROOT, "data", "script_inventory_report.json")
REPORT_REL = "data/script_inventory_report.json"
SECTION = "## 目录结构"
RUNBOOK_SECTION = "## 质量审计与软检查（口径说明）"
RUNBOOK_CMD_ANCHOR = "**必须按这个顺序跑**"
TREE_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.(?:py|sh))\b")
DATA_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.json)\b")
DOCS_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.(?:html|py|md)|\.nojekyll)\b")
SCHEMA_ENTRY_RE = re.compile(r"^[\s│|├└─-]*([A-Za-z0-9_-]+\.json)\b")
SCRIPT_EXTS = (".py", ".sh")
DATA_EXTS = (".json",)
DOCS_EXTS = (".html", ".py", ".md", ".nojekyll")
SCHEMA_EXTS = (".json",)
TOP_EXTS = (".md", ".json")
TOP_ENTRY_RE = re.compile(r"^[├└]──\s+([A-Za-z0-9_][A-Za-z0-9._-]*)(?=\s|$)")
TOP_DIR_RE = re.compile(r"^[├└]──\s+([A-Za-z0-9_][A-Za-z0-9._-]*)/(?=\s|$)")
LEAD_GLYPH_RE = re.compile(r"^[\s│|├└─-]+")
FILE_TOKEN_RE = re.compile(r"^\.?[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*$")
GEN_SCRIPT_RE = re.compile(r"[A-Za-z0-9_-]+\.(?:py|sh)\b")
PREFIX_RE = re.compile(r"^([^：\s]+)：")
ROLE_PREFIXES = (
    "说明",
    "索引",
    "进度",
    "配置",
    "模板",
    "契约",
    "构建",
    "维护",
    "采集",
    "发布",
    "数据",
    "生成物",
    "软检查",
    "审计",
    "收尾同步",
)
RUNBOOK_ROLES = ("审计", "软检查", "收尾同步")
RUNBOOK_SCRIPT_RE = re.compile(r"scripts/([A-Za-z0-9_-]+\.(?:py|sh))\b")
SCOPE_ROLES = {
    "top": ("说明", "索引", "进度"),
    "docs": ("配置", "说明", "生成物", "构建", "模板"),
    "schema": ("契约",),
    "data": ("数据", "生成物"),
    "scripts": ("构建", "维护", "采集", "发布", "软检查", "审计", "收尾同步"),
}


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


def documented_top(text):
    """从 README 目录树顶层（行首 ├── / └──）抽仓库根文件名（只认 *.md 与 *.json，目录行跳过）。"""
    _body, block = _section_block(text)
    if block is None:
        return [], "no-tree-block"
    names = []
    for ln in block.splitlines():
        m = TOP_ENTRY_RE.match(ln)
        if not m:
            continue
        name = m.group(1)
        if not name.endswith(TOP_EXTS):
            continue
        if name not in names:
            names.append(name)
    return names, None


def documented_top_dirs(text):
    """从 README 目录树顶层（行首 ├── / └──）抽根层目录名（以 / 结尾的目录节点行）。"""
    _body, block = _section_block(text)
    if block is None:
        return [], "no-tree-block"
    names = []
    for ln in block.splitlines():
        m = TOP_DIR_RE.match(ln)
        if not m:
            continue
        name = m.group(1)
        if name not in names:
            names.append(name)
    return names, None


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


def actual_top_dirs(path=ROOT):
    """仓库根实际存在的非点目录（隐藏目录 .git 与 __pycache__ 这类工具目录不算）。"""
    if not os.path.isdir(path):
        return []
    out = []
    for name in sorted(os.listdir(path)):
        full = os.path.join(path, name)
        if not os.path.isdir(full):
            continue
        if name.startswith(".") or name == "__pycache__":
            continue
        out.append(name)
    return out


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


def _top_partition(text):
    """仓库根目录顶层文件的比对分区（README.md / index.json / backlog.json，只认 *.md 与 *.json）。"""
    doc, err = documented_top(text)
    act = _actual_files(ROOT, TOP_EXTS)
    undocumented, ghost = _diff(doc, act)
    return {
        "section": SECTION + " / 顶层文件",
        "parse_error": err,
        "documented": doc,
        "actual": act,
        "undocumented": undocumented,
        "ghost": ghost,
        "ok": (err is None and not undocumented and not ghost),
    }


def _top_dirs_partition(text):
    """仓库根顶层目录的比对分区（docs/、schema/、data/、scripts/，只认非点目录）。"""
    doc, err = documented_top_dirs(text)
    act = actual_top_dirs()
    undocumented, ghost = _diff(doc, act)
    return {
        "section": SECTION + " / 顶层目录",
        "parse_error": err,
        "documented": doc,
        "actual": act,
        "undocumented": undocumented,
        "ghost": ghost,
        "ok": (err is None and not undocumented and not ghost),
    }


def _annotations(text):
    """扫目录树围栏块里的文件行：注释有无、职责前缀词表、生成物是否写明真实脚本名。"""
    _body, block = _section_block(text)
    if block is None:
        return {
            "section": SECTION + " / 行尾注释",
            "parse_error": "no-tree-block",
            "entries": 0,
            "commented": 0,
            "uncommented": [],
            "prefixed": 0,
            "prefix_missing": [],
            "prefix_unknown": [],
            "prefix_scope_invalid": [],
            "prefix_counts": {},
            "generated": 0,
            "generated_named": 0,
            "generated_missing_script": [],
            "ok": False,
        }
    scripts = set(actual_scripts())
    data_doc, _derr = documented_data(text)
    data_names = set(data_doc)
    entries = []
    uncommented = []
    prefix_missing = []
    prefix_unknown = []
    prefix_scope_invalid = []
    prefix_counts = {}
    generated = []
    missing = []
    scope = None
    for ln in block.splitlines():
        if not ln.strip():
            continue
        mdir = TOP_DIR_RE.match(ln)
        if mdir:
            scope = mdir.group(1)
        elif TOP_ENTRY_RE.match(ln):
            scope = "top"
        if "#" in ln:
            head, comment = ln.split("#", 1)
            comment = comment.strip()
        else:
            head, comment = ln, None
        token = LEAD_GLYPH_RE.sub("", head).strip()
        if not token or token.endswith("/"):
            continue
        if not FILE_TOKEN_RE.match(token):
            continue
        entries.append(token)
        if not comment:
            uncommented.append(token)
            continue
        m = PREFIX_RE.match(comment)
        if not m:
            prefix_missing.append(token)
        elif m.group(1) not in ROLE_PREFIXES:
            prefix_unknown.append({"file": token, "prefix": m.group(1)})
        else:
            prefix = m.group(1)
            prefix_counts[prefix] = prefix_counts.get(prefix, 0) + 1
            allowed = SCOPE_ROLES.get(scope, ())
            if prefix not in allowed:
                prefix_scope_invalid.append({"file": token, "prefix": prefix, "scope": scope})
        if token in data_names and "生成物" in comment:
            generated.append(token)
            mm = GEN_SCRIPT_RE.search(comment)
            if not mm or mm.group(0) not in scripts:
                missing.append(token)
    prefixed = len(entries) - len(uncommented) - len(prefix_missing) - len(prefix_unknown)
    return {
        "section": SECTION + " / 行尾注释",
        "parse_error": None,
        "entries": len(entries),
        "commented": len(entries) - len(uncommented),
        "uncommented": uncommented,
        "prefixed": prefixed,
        "prefix_missing": prefix_missing,
        "prefix_unknown": prefix_unknown,
        "prefix_scope_invalid": prefix_scope_invalid,
        "prefix_counts": {k: prefix_counts[k] for k in sorted(prefix_counts)},
        "generated": len(generated),
        "generated_named": len(generated) - len(missing),
        "generated_missing_script": missing,
        "ok": (
            not uncommented
            and not missing
            and not prefix_missing
            and not prefix_unknown
            and not prefix_scope_invalid
        ),
    }


def _runbook_mentions(text):
    """从 README 口径说明的表格行与「必须按这个顺序跑」命令块正文抽 scripts/ 脚本名。"""
    i = text.find(RUNBOOK_SECTION)
    if i < 0:
        return [], "no-runbook-section"
    j = text.find("\n## ", i + len(RUNBOOK_SECTION))
    section = text[i:j if j > 0 else len(text)]
    anchor = section.find(RUNBOOK_CMD_ANCHOR)
    if anchor < 0:
        return [], "no-command-anchor"
    table_part = section[:anchor]
    rows = [ln for ln in table_part.splitlines() if ln.lstrip().startswith("|")]
    if len(rows) < 2:
        return [], "no-runbook-table"
    m = re.search(r"```[^\n]*\n(.*?)```", section[anchor:], re.S)
    if not m:
        return [], "no-command-block"
    block = m.group(1)
    lines = rows + block.splitlines()
    names = []
    for ln in lines:
        for mm in RUNBOOK_SCRIPT_RE.finditer(ln):
            name = mm.group(1)
            if name not in names:
                names.append(name)
    return names, None


def _runbook_prose_mentions(text):
    """抽 README 口径说明小节里表格行与围栏代码块之外说明正文中的 scripts/ 脚本名。"""
    i = text.find(RUNBOOK_SECTION)
    if i < 0:
        return [], "no-runbook-section"
    j = text.find("\n## ", i + len(RUNBOOK_SECTION))
    section = text[i:j if j > 0 else len(text)]
    anchor = section.find(RUNBOOK_CMD_ANCHOR)
    if anchor < 0:
        return [], "no-command-anchor"
    names = []
    in_fence = False
    for ln in section.splitlines():
        stripped = ln.lstrip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or stripped.startswith("|"):
            continue
        for mm in RUNBOOK_SCRIPT_RE.finditer(ln):
            name = mm.group(1)
            if name not in names:
                names.append(name)
    return names, None


def _annotated_script_roles(text):
    """目录树文件行里带合法职责前缀的脚本名 -> 职责。缺注释/前缀的留给 annotations 分区报。"""
    _body, block = _section_block(text)
    if block is None:
        return {}, "no-tree-block"
    roles = {}
    for ln in block.splitlines():
        if "#" not in ln:
            continue
        head, comment = ln.split("#", 1)
        token = LEAD_GLYPH_RE.sub("", head).strip()
        if not token or token.endswith("/") or not FILE_TOKEN_RE.match(token):
            continue
        m = PREFIX_RE.match(comment.strip())
        if m and m.group(1) in ROLE_PREFIXES:
            roles[token] = m.group(1)
    return roles, None


def _runbook_partition(text, actual=None):
    """口径表与收尾命令块正文提到的 scripts/ 脚本名 vs 职责属运行手册三类的实际脚本；
    说明正文另抽一份，只并入幽灵与角色核对、不满足未提及检查。"""
    mentioned, err = _runbook_mentions(text)
    prose, prose_err = _runbook_prose_mentions(text)
    if err is None and prose_err is not None:
        err = prose_err
    roles, role_err = _annotated_script_roles(text)
    if err is None and role_err is not None:
        err = role_err
    if actual is None:
        actual = actual_scripts()
    else:
        actual = list(actual)
    expected = sorted(n for n in actual if roles.get(n) in RUNBOOK_ROLES)
    prose_only = [n for n in prose if n not in mentioned]
    all_mentioned = list(mentioned)
    for n in prose:
        if n not in all_mentioned:
            all_mentioned.append(n)
    missing = [n for n in expected if n not in mentioned]
    ghost = [n for n in all_mentioned if n not in actual]
    role_mismatch = [
        {"file": n, "role": roles.get(n)}
        for n in all_mentioned
        if n in actual and roles.get(n) not in RUNBOOK_ROLES
    ]
    return {
        "section": RUNBOOK_SECTION + " / 口径表、命令块与说明正文",
        "parse_error": err,
        "expected": expected,
        "mentioned": mentioned,
        "prose_mentioned": prose,
        "prose_only": prose_only,
        "all_mentioned": all_mentioned,
        "missing": missing,
        "ghost": ghost,
        "role_mismatch": role_mismatch,
        "ok": (err is None and not missing and not ghost and not role_mismatch),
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
    top_part = _top_partition(text)
    top_dirs_part = _top_dirs_partition(text)
    anno_part = _annotations(text)
    runbook_part = _runbook_partition(text)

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
        "top": top_part,
        "top_dirs": top_dirs_part,
        "annotations": anno_part,
        "runbook": runbook_part,
        "ok": (
            err is None
            and not undocumented
            and not ghost
            and data_part["ok"]
            and docs_part["ok"]
            and schema_part["ok"]
            and top_part["ok"]
            and top_dirs_part["ok"]
            and anno_part["ok"]
            and runbook_part["ok"]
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
            "top_documented": len(top_part["documented"]),
            "top_actual": len(top_part["actual"]),
            "top_undocumented": len(top_part["undocumented"]),
            "top_ghost": len(top_part["ghost"]),
            "top_dirs_documented": len(top_dirs_part["documented"]),
            "top_dirs_actual": len(top_dirs_part["actual"]),
            "top_dirs_undocumented": len(top_dirs_part["undocumented"]),
            "top_dirs_ghost": len(top_dirs_part["ghost"]),
            "annotations_entries": anno_part["entries"],
            "annotations_uncommented": len(anno_part["uncommented"]),
            "annotations_prefixed": anno_part["prefixed"],
            "annotations_prefix_missing": len(anno_part["prefix_missing"]),
            "annotations_prefix_unknown": len(anno_part["prefix_unknown"]),
            "annotations_prefix_scope_invalid": len(anno_part["prefix_scope_invalid"]),
            "annotations_generated": anno_part["generated"],
            "annotations_generated_missing_script": len(anno_part["generated_missing_script"]),
            "runbook_expected": len(runbook_part["expected"]),
            "runbook_mentioned": len(runbook_part["mentioned"]),
            "runbook_missing": len(runbook_part["missing"]),
            "runbook_ghost": len(runbook_part["ghost"]),
            "runbook_role_mismatch": len(runbook_part["role_mismatch"]),
        },
    }
    return report


def _selftest_fixture(roles, table=(), command=(), prose_before="", fence="", prose_after=""):
    """内存里的最小 README 夹具：目录树脚本行带职责前缀，口径表两行起，命令块在锚点后。"""
    lines = [SECTION, "", "```", "├── scripts/"]
    keys = list(roles.keys())
    for i, name in enumerate(keys):
        branch = "└──" if i == len(keys) - 1 else "├──"
        lines.append("%s %s        # %s：自检夹具" % (branch, name, roles[name]))
    lines += ["```", "", RUNBOOK_SECTION, ""]
    if prose_before:
        lines += [prose_before, ""]
    lines += ["| 脚本 | 说明 |", "| --- | --- |"]
    for name in table:
        lines.append("| `scripts/%s` | 自检夹具 |" % name)
    lines += ["", RUNBOOK_CMD_ANCHOR, "", "```bash"]
    for name in command:
        lines.append("python3 scripts/%s --write-report" % name)
    lines += ["```", ""]
    if fence:
        lines += [fence, ""]
    if prose_after:
        lines += [prose_after, ""]
    return "\n".join(lines) + "\n"


def _selftest_check(case, text, actual, checks, emitted=None):
    part = _runbook_partition(text, actual=actual)
    bad = []
    for key, expected in checks.items():
        if part.get(key) != expected:
            bad.append("%s: %r != %r" % (key, part.get(key), expected))
    if bad:
        line = "check_script_inventory: selftest FAIL %s (%s)" % (case, "; ".join(bad))
        if emitted is not None:
            emitted.append(line)
        print(line)
        return False
    line = "check_script_inventory: selftest PASS %s" % case
    if emitted is not None:
        emitted.append(line)
    print(line)
    return True


def _exception_summary(exc, base=None):
    """异常诊断单行文本：把仓库根、base 与异常绝对文件名替换为 <file> 占位符并压成一行。"""
    text = str(exc)
    roots = [ROOT]
    if base:
        roots.append(os.path.abspath(base))
    for attr in ("filename", "filename2"):
        val = getattr(exc, attr, None)
        if isinstance(val, str) and os.path.isabs(val):
            roots.append(val)
    for p in sorted({p for p in roots if p}, key=len, reverse=True):
        text = text.replace(p, "<file>")
    return " ".join(text.splitlines())


def write_report(report, path=None, reader=None, label=None):
    """写报告后重读并核对：0=成功、1=写后读取/解析失败或内容不一致、2=写入失败。

    reader 可注入（默认按 UTF-8 读回文本），让读取失败分支不必依赖权限或 chmod；
    label 只用稳定的仓库相对标签，诊断不携带临时绝对路径。
    """
    path = path or REPORT
    label = label or REPORT_REL
    base = os.path.dirname(os.path.abspath(path))
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
    except OSError as e:
        print("check_script_inventory: 写报告失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 2
    if reader is None:
        def reader(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    try:
        raw = reader(path)
    except Exception as e:  # noqa: BLE001
        print("check_script_inventory: 写后校验读取失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    try:
        reread = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print("check_script_inventory: 写后校验解析失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    if reread != report:
        print("check_script_inventory: 写后校验不一致：%s" % label)
        return 1
    return 0


def _path_leaks(text, paths):
    """按路径词边界返回 text 中命中的路径针（按传入顺序去重，空值跳过；被边界拒绝的出现
    不会终止扫描，会从下一位置继续查找）；与 quality_audit._path_leaks 同口径。"""
    def _name_char(ch):
        return ch.isalnum() or ch in "_-."

    out = []
    for p in paths:
        if not p or p in out:
            continue
        start = 0
        while True:
            i = text.find(p, start)
            if i < 0:
                break
            before = text[i - 1] if i > 0 else ""
            after = text[i + len(p)] if i + len(p) < len(text) else ""
            left_ok = (not before) or not _name_char(before)
            right_ok = (not after) or not (_name_char(after) or after == "\\")
            if left_ok and right_ok:
                out.append(p)
                break
            start = i + 1
    return out


def selftest():
    """用内存夹具跑 runbook 分区的八条用例，第494轮追加三条 write_report 写后重读校验用例，共十四条；不读真实 README、不写真实报告。"""
    roles = {
        "quality_audit.py": "审计",
        "check_script_inventory.py": "软检查",
        "sync_site.py": "收尾同步",
        "fetch_data.py": "采集",
    }
    actual = list(roles.keys())
    base = [ "quality_audit.py", "check_script_inventory.py" ]
    results = []
    emitted = []

    def run_case(case, text, actual, checks):
        return _selftest_check(case, text, actual, checks, emitted=emitted)

    # 1. 基线：表 + 命令块覆盖三支运行手册脚本，正文只提已在命令块里的 sync_site
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py", "check_script_inventory.py"],
        command=["sync_site.py"],
        prose_before="说明：`scripts/sync_site.py` 是收尾唯一写文件的脚本。",
    )
    results.append(run_case("baseline-ok", text, actual, {
        "parse_error": None,
        "mentioned": ["quality_audit.py", "check_script_inventory.py", "sync_site.py"],
        "prose_mentioned": ["sync_site.py"],
        "prose_only": [],
        "all_mentioned": ["quality_audit.py", "check_script_inventory.py", "sync_site.py"],
        "missing": [], "ghost": [], "role_mismatch": [], "ok": True,
    }))

    # 2. 表格行与命令块里的脚本不进正文清单
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py", "sync_site.py"],
        command=["check_script_inventory.py"],
    )
    results.append(run_case("table-entries-not-prose", text, actual, {
        "prose_mentioned": [], "prose_only": [],
        "missing": [], "ghost": [], "role_mismatch": [], "ok": True,
    }))

    # 3. 围栏代码块内的脚本名整段跳过（既不算正文，也不当幽灵或角色不符）
    fence = "```text\n历史命令：scripts/ghost_inside.py 与 scripts/fetch_data.py\n```"
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py"],
        command=["check_script_inventory.py", "sync_site.py"],
        fence=fence,
        prose_after="说明：`scripts/quality_audit.py` 已在表内。",
    )
    results.append(run_case("fenced-block-skipped", text, actual, {
        "prose_mentioned": ["quality_audit.py"], "prose_only": [],
        "ghost": [], "role_mismatch": [], "ok": True,
    }))

    # 4. 围栏开关正常翻转：围栏前与围栏后的正文都能抽到，围栏内不抽
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py", "check_script_inventory.py"],
        command=["sync_site.py"],
        prose_before="先提 `scripts/sync_site.py`。",
        fence="```\nscripts/totally_inside.py\n```",
        prose_after="再提 `scripts/check_script_inventory.py`。",
    )
    results.append(run_case("prose-before-and-after-fence", text, actual, {
        "prose_mentioned": ["sync_site.py", "check_script_inventory.py"],
        "prose_only": [],
        "ghost": [], "ok": True,
    }))

    # 5. 正文提到不存在的脚本：进 ghost、prose_only 与 all_mentioned
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py", "check_script_inventory.py"],
        command=["sync_site.py"],
        prose_after="旧说明：`scripts/removed_tool.py`。",
    )
    results.append(run_case("prose-ghost-detected", text, actual, {
        "prose_mentioned": ["removed_tool.py"],
        "prose_only": ["removed_tool.py"],
        "all_mentioned": ["quality_audit.py", "check_script_inventory.py", "sync_site.py", "removed_tool.py"],
        "ghost": ["removed_tool.py"], "role_mismatch": [], "ok": False,
    }))

    # 6. 正文提到职责不属三类的实际脚本：进 role_mismatch
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py", "check_script_inventory.py"],
        command=["sync_site.py"],
        prose_after="采集脚本 `scripts/fetch_data.py` 不参与报告生成。",
    )
    results.append(run_case("prose-role-mismatch-detected", text, actual, {
        "prose_mentioned": ["fetch_data.py"], "prose_only": ["fetch_data.py"],
        "ghost": [],
        "role_mismatch": [{"file": "fetch_data.py", "role": "采集"}],
        "ok": False,
    }))

    # 7. 只在正文出现的脚本不能顶替未提及检查：missing 与 prose_only 同时列出
    text = _selftest_fixture(
        roles,
        table=["quality_audit.py", "sync_site.py"],
        command=["sync_site.py"],
        prose_after="软检查 `scripts/check_script_inventory.py` 还会读目录树。",
    )
    results.append(run_case("prose-only-not-enough-for-coverage", text, actual, {
        "mentioned": ["quality_audit.py", "sync_site.py"],
        "prose_mentioned": ["check_script_inventory.py"],
        "prose_only": ["check_script_inventory.py"],
        "all_mentioned": ["quality_audit.py", "sync_site.py", "check_script_inventory.py"],
        "missing": ["check_script_inventory.py"], "ghost": [], "role_mismatch": [], "ok": False,
    }))

    # 8. 缺少口径说明小节：报 parse_error 而不是空清单通过
    text = "## 目录结构\n\n```\n├── scripts/\n└── quality_audit.py        # 审计：夹具\n```\n"
    results.append(run_case("missing-runbook-section", text, actual, {
        "parse_error": "no-runbook-section",
        "mentioned": [], "prose_mentioned": [], "prose_only": [],
        "all_mentioned": [], "ghost": [], "role_mismatch": [], "ok": False,
    }))

    emitted_text = "\n".join(emitted)

    def check_plain(name, cond):
        ok = bool(cond)
        results.append(ok)
        print("check_script_inventory: selftest %s %s" % ("PASS" if ok else "FAIL", name))

    check_plain("selftest-output-omits-repo-root", _path_leaks(emitted_text, (ROOT,)) == [])
    check_plain("selftest-output-omits-readme-abs-path", _path_leaks(emitted_text, (README,)) == [])
    check_plain("selftest-output-uses-relative-case-labels",
                all(ln.startswith("check_script_inventory: selftest ") and "/" not in ln
                    for ln in emitted))
    # 第505轮追加一条：对整段输出卫生断言所用守卫做注入路径正向探针，证明它不是恒空守卫。
    # 第507轮：探针改拼与实际记录行同格式的 emitted_text 通道，并补双针保序用例。
    root_line = "check_script_inventory: selftest PASS fake-case at " + os.path.join(ROOT, "x.py")
    readme_line = "check_script_inventory: selftest PASS fake-case at " + README
    check_plain("output-hygiene-guard-turns-red-on-injected-repo-and-readme-paths",
                _path_leaks(emitted_text + "\n" + root_line, (ROOT,)) == [ROOT]
                and _path_leaks(emitted_text + "\n" + readme_line, (README,)) == [README]
                and _path_leaks(emitted_text, (ROOT, README)) == [])
    check_plain("output-hygiene-guard-turns-red-on-injected-record-needle-order",
                _path_leaks(emitted_text + "\n" + root_line + "\n" + readme_line, (ROOT, README)) == [ROOT, README]
                and _path_leaks(emitted_text + "\n" + root_line + "\n" + readme_line, (README, ROOT)) == [README, ROOT]
                and _path_leaks(emitted_text, (ROOT, README)) == [])

    def _capture_write(report, **kw):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = write_report(report, **kw)
        return rc, buf.getvalue()

    with tempfile.TemporaryDirectory(prefix="si-selftest-") as td:
        sample = {"ok": True, "counts": {"a": 1}, "items": ["x", "汉"]}
        p_ok = os.path.join(td, "si-report-ok.json")
        rc_ok, out_ok = _capture_write(sample, path=p_ok)
        with open(p_ok, encoding="utf-8") as f:
            raw_ok = f.read()
        bad_dir_path = os.path.join(td, "no-such-dir-494", "si-report.json")
        rc_bad, out_bad = _capture_write(sample, path=bad_dir_path)
        check_plain("write-report-roundtrip-with-newline-and-write-failure-code",
                    rc_ok == 0 and raw_ok.endswith("\n") and json.loads(raw_ok) == sample
                    and rc_bad == 2 and "写报告失败" in out_bad and "FileNotFoundError" in out_bad
                    and _path_leaks(out_bad, (td,)) == [] and "no-such-dir-494" not in out_bad)

        p_r = os.path.join(td, "si-report-read-fail.json")

        def boom_reader(_p):
            raise PermissionError("denied " + td)

        rc_r, out_r = _capture_write(sample, path=p_r, reader=boom_reader, label=REPORT_REL)
        with open(p_r, encoding="utf-8") as f:
            raw_r = f.read()
        check_plain("write-report-reread-oserror-returns-1-and-keeps-file",
                    rc_r == 1 and raw_r.endswith("\n") and json.loads(raw_r) == sample
                    and "写后校验读取失败" in out_r and "PermissionError" in out_r
                    and REPORT_REL in out_r and out_r.count("\n") == 1
                    and _path_leaks(out_r, (td, ROOT)) == [])

        p_m = os.path.join(td, "si-report-mismatch.json")
        rc_m, out_m = _capture_write(sample, path=p_m,
                                     reader=lambda _p: json.dumps({"ok": False}), label=REPORT_REL)
        p_c = os.path.join(td, "si-report-corrupt.json")
        rc_c, out_c = _capture_write(sample, path=p_c,
                                     reader=lambda _p: "{not-json", label=REPORT_REL)
        check_plain("write-report-mismatch-and-corrupt-reread-return-1",
                    rc_m == 1 and "写后校验不一致" in out_m and REPORT_REL in out_m
                    and _path_leaks(out_m, (td,)) == []
                    and rc_c == 1 and "写后校验解析失败" in out_c and "JSONDecodeError" in out_c
                    and _path_leaks(out_c, (td,)) == []
                    and json.loads(open(p_m, encoding="utf-8").read()) == sample
                    and json.loads(open(p_c, encoding="utf-8").read()) == sample)

        p_x = os.path.join(td, "si-report-multi.json")

        def multi_reader(_p):
            raise PermissionError("first line\ndenied " + td + " and " + os.path.join(td, "sub", "x.py"))

        rc_x, out_x = _capture_write(sample, path=p_x, reader=multi_reader, label=REPORT_REL)
        abs_td = os.path.abspath(td)
        fake_mod = os.path.join(td, "pkg", "mod.py")
        syn = SyntaxError("invalid syntax\nat " + fake_mod, (fake_mod, 1, 1, "x\n", 1, 2))
        summ = _exception_summary(syn, td)
        check_plain("exception-summary-scrubs-absolute-paths-and-collapses-lines",
                    rc_x == 1 and out_x.count("\n") == 1 and "<file>" in out_x
                    and "PermissionError: first line denied <file>" in out_x
                    and "\n" not in summ and "<file>" in summ and "invalid syntax at <file>" in summ
                    and _path_leaks(summ, (td, abs_td, ROOT)) == []
                    and _path_leaks(out_x, (td, abs_td, ROOT)) == [])

        sibling = td + "-extra"
        check_plain("path-hygiene-guard-uses-word-boundaries",
                    td in sibling
                    and _path_leaks("at " + sibling + "/x.py", (td,)) == []
                    and _path_leaks("at " + os.path.join(td, "sub", "x.py"), (td,)) == [td]
                    and _path_leaks('path "' + td + '" end', (td,)) == [td]
                    and _path_leaks("at /data" + td, (td,)) == [])
        order_501 = "/needle-order-501-b then /needle-order-501-a then /needle-order-501-b"
        late_501 = ("at " + sibling + "/x.py then at /data" + td
                    + " then at " + os.path.join(td, "sub", "x.py"))
        check_plain("path-hygiene-guard-dedupes-needles-and-resumes-scan",
                    _path_leaks(order_501, ("/needle-order-501-a", "/needle-order-501-b",
                                            "/needle-order-501-a", "")) == ["/needle-order-501-a", "/needle-order-501-b"]
                    and _path_leaks(late_501, (td,)) == [td])

    passed = sum(1 for r in results if r)
    print("check_script_inventory: selftest %d/%d passed" % (passed, len(results)))
    return 0 if passed == len(results) else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    report = build_report()
    wrc = 0
    if "--write-report" in sys.argv:
        wrc = write_report(report)
    c = report["counts"]
    print(
        "script_inventory: README 目录树 scripts/ 登记 %d 支 / 实际 %d 支（未登记 %d、幽灵 %d）；"
        "data/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）；"
        "docs/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）；"
        "schema/ 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）；"
        "顶层文件 登记 %d 份 / 实际 %d 份（未登记 %d、幽灵 %d）；"
        "顶层目录 登记 %d 个 / 实际 %d 个（未登记 %d、幽灵 %d）；"
        "文件行 %d 行（未注释 %d；职责前缀 %d/%d、缺前缀 %d、未知前缀 %d、作用域不符 %d；生成物 %d 条、缺脚本名 %d）；"
        "口径表与命令块提及脚本 %d 支 / 应提及 %d 支（未提及 %d、幽灵 %d、角色不符 %d）%s"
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
            c["top_documented"],
            c["top_actual"],
            c["top_undocumented"],
            c["top_ghost"],
            c["top_dirs_documented"],
            c["top_dirs_actual"],
            c["top_dirs_undocumented"],
            c["top_dirs_ghost"],
            c["annotations_entries"],
            c["annotations_uncommented"],
            c["annotations_prefixed"],
            c["annotations_entries"],
            c["annotations_prefix_missing"],
            c["annotations_prefix_unknown"],
            c["annotations_prefix_scope_invalid"],
            c["annotations_generated"],
            c["annotations_generated_missing_script"],
            c["runbook_mentioned"],
            c["runbook_expected"],
            c["runbook_missing"],
            c["runbook_ghost"],
            c["runbook_role_mismatch"],
            "" if report["ok"] else "  ← 不一致",
        )
    )
    if report["parse_error"]:
        print("  scripts parse_error:", report["parse_error"])
    for n in report["undocumented"]:
        print("  scripts 未登记:", n)
    for n in report["ghost"]:
        print("  scripts 幽灵条目:", n)
    for key, label in (("data", "data"), ("docs", "docs"), ("schema", "schema"), ("top", "顶层"), ("top_dirs", "顶层目录")):
        part = report[key]
        if part["parse_error"]:
            print("  %s parse_error:" % label, part["parse_error"])
        for n in part["undocumented"]:
            print("  %s 未登记:" % label, n)
        for n in part["ghost"]:
            print("  %s 幽灵条目:" % label, n)
    for n in report["annotations"]["uncommented"]:
        print("  缺少行尾注释:", n)
    for n in report["annotations"]["generated_missing_script"]:
        print("  生成物未写真实脚本名:", n)
    for n in report["annotations"]["prefix_missing"]:
        print("  注释缺少职责前缀:", n)
    for n in report["annotations"]["prefix_unknown"]:
        print("  注释职责前缀不在词表:", n["file"], "→", n["prefix"])
    for n in report["annotations"]["prefix_scope_invalid"]:
        print("  注释职责前缀不在该作用域允许集合:", n["file"], "→", n["prefix"], "(", n["scope"], ")")
    if report["runbook"]["parse_error"]:
        print("  runbook parse_error:", report["runbook"]["parse_error"])
    for n in report["runbook"]["missing"]:
        print("  口径表与命令块未提及:", n)
    for n in report["runbook"]["ghost"]:
        print("  口径表与命令块幽灵脚本:", n)
    for n in report["runbook"]["role_mismatch"]:
        print("  口径表与命令块角色不符:", n["file"], "→", n["role"])
    return wrc


if __name__ == "__main__":
    sys.exit(main())