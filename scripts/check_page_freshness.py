# -*- coding: utf-8 -*-
"""check_page_freshness.py — 软检查：docs/index.html 内联的 DATA 是否与现源一致。

页面是构建产物：docs/build.py 把 data/ 的十余个 JSON、index.json 的 meta 与
quality_report.json 一起内联成单文件 docs/index.html。数据改了、页没重建，页面上
还是旧版本号、旧条数、旧质量条，而且不会报任何错——这份过期只能靠比对发现。

做法（第458轮）：
  1. 直接 import docs/build.py 的 build_payload()，拿到「按现源此刻会生成的载荷」，
     不在这里抄第二份 payload 结构（抄一份就会在 build.py 改字段时静默漂移）。
  2. 从仓库里已提交的 docs/index.html 里解出内联的 DATA 对象。
  3. 递归逐叶比对，只忽略一个路径：meta.generated_at（每次构建取当前时间，必然不同）。
  4. 通过也在报告里报分母：比了多少个顶层键、多少个叶值，免得「空比对」也全绿。

第459轮：把仓库外的发布副本 ../dota2-kb-site/index.html 也纳进来——它不在 git 里，
每轮靠手工 cp 同步，忘了复制就会停在上一版而且没人报错。副本是逐字节部署物，所以按
SHA256 与仓库里的 docs/index.html 比（不解析载荷：改一个空格载荷仍相等，但部署物已经
不是构建产物）；副本不存在时记 present=false 并在汇总行写「未见」，不当作通过。
报告新增 site_copy 字段，不进页面内联载荷。

第465轮：比对的只是站点目录里的 index.html 一个文件，同目录其它文件此前完全不进报告——
而 ../dota2-kb-site/ 里实际还躺着旧的 build.py 与 template.html（不在 git），谁要在该目录
执行旧 build.py，就会用旧模板覆盖刚同步好的发布副本。本轮让 site_copy 再列出同一目录里
除 index.html 以外的普通文件（extras 名单，按名字排序，目录不存在时为空），由
quality_audit 写进汇总 info 与 counts，只报不判错：这些文件不参与副本字节比对、不归 git 管，
名字与字节都不作评价，只把「目录里还有别的东西」摆到报告里。extras 仍不进页面内联载荷。

第468轮：extras 名单只有名字与个数，读的人看不出它们和仓库里 docs/ 同名文件是什么关系——
本轮给每个额外文件补 extras_detail（按名字排序的逐件记录）：name / bytes / sha256 / kind
（docs/ 下存在同名文件时记 docs-shadow，否则记 orphan）/ docs_path / docs_bytes / docs_sha256 /
same_as_docs（与 docs/<同名> 逐字节相同为 true、不同为 false，docs/ 无同名时为 null）。
只做文件名与字节的静态比对，不调用 git、不评价该不该删，也不改 page_freshness 的 ok 与退出码；
quality_audit 把同名数与其中字节不同数写进汇总 info 与 counts 两键。extras_detail 同样不进页面载荷。

第474轮：extras_detail 的 docs-shadow 与 orphan 两个分支此前只有真实副本里的两个 docs-shadow
样例经过，orphan 分支没有真实样例，只能靠读代码相信它。本轮把 classify_extra 与 site_copy_report
的目录参数化（默认仍指真实副本与 docs/），新增 selftest() 在临时目录里跑八条用例：同名同字节、
同名异字节、无同名单文件、index.html 与子目录不进 extras、缺 index.html 时 extras 仍照常枚举、
副本与仓库页同/异字节、副本目录不存在、仓库页缺失；临时目录跑完即删，不碰真实仓库与发布副本。
--selftest 只打印逐例 PASS/FAIL 与汇总，不写任何报告。

第477轮：--selftest 原来只测 classify_extra 与 site_copy_report 的副本分类/状态分支，
compare() 的逐叶比对在真实页与现源一致时只走到全等路径——类型不等、仅页有键、仅源有键、
值不同、列表长度不等提前返回不计叶值、忽略路径先于类型判断、嵌套列表路径与叶值分母都没有样例。
本轮在同一个 selftest() 里直接调用 compare() 再跑八条纯内存用例（不落盘、不改报告），与原有
八条合计十六条：完全相等且忽略 generated_at、标量值不同、类型不等不继续下钻、缺键归
missing-in-page、多键归 extra-in-page、列表长度不等只报一条 length 且叶值为零、忽略路径连
类型不等与叶值都跳过、嵌套列表值差异路径与叶值数；逐例 PASS/FAIL，16/16 才返回 0。

第479轮：第477轮给 compare() 补的八条自检仍只覆盖单个差异，多个差异同时出现时按
排序键与列表下标输出的顺序、不同 kind 混排时的叶值累计，以及 excerpt() 在超过
MAX_EXCERPT 时的截断与字符串不加引号口径都没有样例；build_report() 的缺页、
找不到 DATA 标记与坏 JSON 三个早退分支也只在真实页上走过全等路径，没有临时夹具。
本轮再补八条用例：多差异按根键排序与列表下标输出且叶值分母正确、缺键/长度/类型/
值差混排时只把实际比较到的标量计叶值、短标量 excerpt 口径、长字符串不加引号并按
上限截断、结构值按 JSON 文本截断、缺页分支、缺标记分支与坏 JSON 分支。为让后三条
能在临时目录演练，build_report() 新增可选 page_path / site_copy / site_dir / docs_dir
参数（默认 None 仍指真实页面与发布副本，生产调用不变）；selftest 仍不读真实页面、
不写报告，合计二十四条。

第480轮：第479轮让 build_report() 能接收临时页面与副本路径，但解析成功路径仍只走过真实页，
临时副本 same/stale 与 extras 分类是否原样透传进报告、page_chars 是否按字符数返回、
畸形 UTF-8 页面与页面路径是目录时的早退分支都没有样例。本轮给 build_report() 再增加
可选 payload 参数（默认 None 仍调用 docs/build.py 的 build_payload()，生产调用不变），
让自检能在不读真实数据的前提下走通解析成功路径；追加八条用例：成功解析的 page_chars
按字符数计且版本/顶层键/叶值正确、注入载荷制造两处差异、临时副本 same 透传、stale
透传、extras_detail 三件分类透传、畸形 UTF-8 页面的 unparsable-page、解析成功但副本
目录缺失时 present=false、页面路径是目录时的 unparsable-page。合计三十二条，仍不读
真实页面、不写报告、不改 counts 键或 info 条数。

第482轮：第479轮给 build_report() 补的多差异自检最多只有四处，超长差异列表在报告里的
截断边界没有样例——compare() 本身返回全部差异，build_report() 写报告时把 diffs 截到
前 200 条，而 diff_count 与 leaf_count 仍按全量计；缺页与不可解析两条早退路径不返回
page_chars，只有解析成功路径才有该键。本轮追加八条用例：compare() 对 205 个标量差异
返回全部 205 条且按字典序、200 处差异全部保留、201 处截到 200 条且计数仍为 201、
205 处截到 200 条时头部保留与首尾路径、截断不影响 ok / version / top_keys / leaf_count
汇总、缺页早退无 page_chars 键、非法页早退无 page_chars 键；合计四十条，仍不读真实页面、
不写报告、不改 counts 键或 info 条数。

第486轮补 --selftest 输出路径卫生断言：四十条用例只打印逐例 PASS/FAIL 与汇总，输出里
不应出现真实仓库绝对路径或本次临时目录绝对路径；追加两条用例对既有结果行与汇总行
拼出的文本做字符串检查，合计四十二条，仍不读真实页面、不写报告、不改 counts 键或 info 条数。

第493轮：给 --write-report 的写入加写后重读校验（write_report()：写入后重新读取并解析 JSON、
与会话内 report 逐值比较；成功返 0、写后读取/解析失败或内容不一致返 1、写入失败返 2，
诊断只带稳定相对标签与异常类型名，不泄露临时路径）。main() 在 --write-report 非零时
直接返回该退出码；普通运行仍恒 exit 0。selftest 原地追加三条：临时文件写入后带换行
并可回读相等且坏目录写入返 2、注入 reader 抛 PermissionError 时返 1 且已写文件完整保留、
注入 reader 返回改值 JSON 或坏 JSON 时分别报不一致与解析失败并返 1；合计四十五条。

输出报告：--write-report 写 data/page_freshness_report.json；普通运行与写入校验成功时
exit 0（软检查），写入失败返回 2、写后重读校验失败返回 1。
差异以 warn 形式在 quality_audit.py 里出现，不判 error、不改退出码。

第 498 轮：本脚本自检里的路径卫生断言从内联子串判断改为 _path_leaks(text, paths) 的路径词边界口径
（与 quality_audit._path_leaks 第 497 轮一致：针后遇字母/数字/下划线/连字符/点/反斜杠视为更长名字跳过，
斜杠与分隔符/结尾命中；针前遇路径名字符跳过），并新增一条正负用例：同名前缀兄弟目录与嵌在更长
路径尾部的同名片段不命中，子路径与带分隔符的精确路径仍命中；自检四十五条→四十六条。

用法：python3 scripts/check_page_freshness.py [--write-report|--selftest]

第 499 轮：新增本地 _exception_summary(exc, base=None)，把仓库根、base 目录与异常自带的绝对
filename/filename2 换成 <file> 占位符并把多行异常压成单行（与 quality_audit 第 491 轮同口径）；
build_report() 的 unparsable-page 诊断改用它（base 取页面所在目录），不再把含绝对路径的
str(e) 截进报告 diffs；write_report() 三行失败诊断也在异常类型名后追加该摘要。自检追加一条：
目录型页面的 IsADirectoryError 摘要含 <file> 且不含临时目录，SyntaxError 摘要压成单行，
写后读取的多行 PermissionError 输出仍单行且路径干净；自检四十六条→四十七条。

第 501 轮：给本地 _path_leaks 补一条自检用例（用例名 path-hygiene-guard-dedupes-needles-and-resumes-scan）：
逆序文本配正序针表且混入重复针与空串时，返回表仍严格按传入针序去重；同一段文本先被同名前缀
兄弟目录与嵌入路径尾部边界拒绝后，扫描从下一位置继续并在后续合法子路径处命中。自检四十七条→四十八条。

第 505 轮：给既有的整段自检输出路径卫生断言补一条注入路径正向探针用例
（output-hygiene-guard-turns-red-on-injected-repo-and-temp-paths）：把仓库根与临时目录嵌进
selftest 风格文本，断言 _path_leaks 严格返回 [ROOT] 与 [td]，并用 rendered 对
(ROOT, td, os.path.abspath(td)) 三重针再确认干净输出返回空表，避免恒空守卫让原断言空转；
自检四十八条→四十九条，仍不读真实页面、不写真实报告。

第 507 轮：把第505轮的独立 "probe " 注入文本改拼进与实际记录行同格式的 rendered 通道
（root_line 含 ROOT/README.md、temp_line 含 td/x.json），并追加一条
output-hygiene-guard-turns-red-on-injected-record-needle-order 用例：同一段 rendered
同时拼 temp_line 与 root_line，按 (ROOT, td, abspath(td)) 针表断言返回 [ROOT, td]、
按 (td, ROOT, abspath(td)) 断言返回 [td, ROOT]，原 rendered 对三针仍为空表；
自检四十九条→五十条，仍不读真实页面、不写真实报告。

第 547 轮：site_copy_report() 原来用 os.path.exists(site_copy) 与 os.path.exists(repo_page)
判断副本页与仓库页是否存在；若该路径是目录，exists 为真后会继续调用 sha256_file()，在
IsADirectoryError 上崩掉整份 build_report()，而不是把目录当作「没有这份页面文件」。本轮
两处都改为 os.path.isfile()：副本页是目录时按 present=false 走五键布局且照常枚举 extras，
仓库页是目录时按无 repo 指纹的八键布局记 same=false。selftest 追加两条目录边界用例：
directory-copy-page-treated-as-absent 与 directory-repo-page-treated-as-missing，
自检五十条→五十二条，仍不读真实页面、不写真实报告。
"""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT = os.path.join(ROOT, "data", "page_freshness_report.json")
REPORT_REL = "data/page_freshness_report.json"
IGNORED = [("meta", "generated_at")]
MAX_EXCERPT = 120
# 发布副本在仓库外（同级目录 dota2-kb-site），不归 git 管；报告里只写相对路径。
SITE_COPY_REL = "../dota2-kb-site/index.html"
SITE_COPY = os.path.join(os.path.dirname(ROOT), "dota2-kb-site", "index.html")
SITE_DIR = os.path.dirname(SITE_COPY)
SITE_DIR_REL = "../dota2-kb-site"
SITE_PAGE_NAME = "index.html"
# 仓库里的 docs/ 目录：extras 里的文件若与它同名，按字节与它比一下（不调 git，只看磁盘）。
DOCS_DIR = os.path.join(ROOT, "docs")
DOCS_REL = "docs"


def sha256_file(path):
    """按字节算 SHA256（副本是逐字节部署物，不能解析成 JSON 比载荷）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def classify_extra(name, site_dir=None, docs_dir=None):
    """给副本目录里的额外文件定性：与 docs/ 同名记 docs-shadow（并记字节是否相同），否则记 orphan。"""
    site_dir = site_dir or SITE_DIR
    docs_dir = docs_dir or DOCS_DIR
    extra_path = os.path.join(site_dir, name)
    item = {
        "name": name,
        "bytes": os.path.getsize(extra_path),
        "sha256": sha256_file(extra_path),
        "kind": "orphan",
        "docs_path": None,
        "docs_bytes": None,
        "docs_sha256": None,
        "same_as_docs": None,
    }
    docs_same = os.path.join(docs_dir, name)
    if os.path.isfile(docs_same):
        item["kind"] = "docs-shadow"
        item["docs_path"] = DOCS_REL + "/" + name
        item["docs_bytes"] = os.path.getsize(docs_same)
        item["docs_sha256"] = sha256_file(docs_same)
        item["same_as_docs"] = item["docs_sha256"] == item["sha256"]
    return item


def site_copy_report(repo_page, site_copy=None, site_dir=None, docs_dir=None):
    """发布副本与仓库页的逐字节对比状态：absent / same / stale；另列同目录额外文件及分类。"""
    site_copy = site_copy or SITE_COPY
    site_dir = site_dir or SITE_DIR
    docs_dir = docs_dir or DOCS_DIR
    info = {"path": SITE_COPY_REL, "dir": SITE_DIR_REL, "present": False, "extras": []}
    if os.path.isdir(site_dir):
        info["extras"] = sorted(
            n for n in os.listdir(site_dir)
            if n != SITE_PAGE_NAME and os.path.isfile(os.path.join(site_dir, n))
        )
    info["extras_detail"] = [classify_extra(n, site_dir=site_dir, docs_dir=docs_dir) for n in info["extras"]]
    if not os.path.isfile(site_copy):
        return info
    info["present"] = True
    info["site_sha256"] = sha256_file(site_copy)
    info["site_bytes"] = os.path.getsize(site_copy)
    if os.path.isfile(repo_page):
        info["repo_sha256"] = sha256_file(repo_page)
        info["repo_bytes"] = os.path.getsize(repo_page)
        info["same"] = info["repo_sha256"] == info["site_sha256"]
    else:
        info["same"] = False
    return info


def load_builder():
    """按文件路径加载 docs/build.py（docs 不是包，不能常规 import）。"""
    path = os.path.join(ROOT, "docs", "build.py")
    spec = importlib.util.spec_from_file_location("dota2_kb_docs_build", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read_page_payload(path):
    """从单文件页面里解出 `const DATA = {...};` 的 JSON 对象。"""
    with open(path, encoding="utf-8") as f:
        html = f.read()
    marker = "const DATA = "
    i = html.find(marker)
    if i < 0:
        raise ValueError("页面里找不到 `const DATA = ` 标记")
    j = html.index("{", i + len(marker))
    obj, _end = json.JSONDecoder().raw_decode(html[j:])
    return obj, len(html)


def excerpt(v):
    s = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
    return s if len(s) <= MAX_EXCERPT else s[:MAX_EXCERPT] + "…"


def compare(page, fresh):
    """逐叶比对，返回 (diffs, leaf_count)。忽略 IGNORED 里的路径。"""
    diffs = []
    leaves = [0]

    def ignored(path):
        return any(tuple(path) == ig for ig in IGNORED)

    def walk(a, b, path):
        if ignored(path):
            return
        if type(a) is not type(b):
            diffs.append({"path": "/".join(path), "kind": "type",
                          "page": type(a).__name__, "fresh": type(b).__name__})
            return
        if isinstance(a, dict):
            for k in sorted(set(a) | set(b)):
                if k not in a:
                    diffs.append({"path": "/".join(path + [k]), "kind": "missing-in-page",
                                  "page": None, "fresh": excerpt(b[k])})
                elif k not in b:
                    diffs.append({"path": "/".join(path + [k]), "kind": "extra-in-page",
                                  "page": excerpt(a[k]), "fresh": None})
                else:
                    walk(a[k], b[k], path + [k])
            return
        if isinstance(a, list):
            if len(a) != len(b):
                diffs.append({"path": "/".join(path), "kind": "length",
                              "page": len(a), "fresh": len(b)})
                return
            for idx, (u, v) in enumerate(zip(a, b)):
                walk(u, v, path + [str(idx)])
            return
        leaves[0] += 1
        if a != b:
            diffs.append({"path": "/".join(path), "kind": "value",
                          "page": excerpt(a), "fresh": excerpt(b)})

    walk(page, fresh, [])
    return diffs, leaves[0]


def build_report(page_path=None, site_copy=None, site_dir=None, docs_dir=None, payload=None):
    """只算不写盘不打印；quality_audit.py 直接 import 本函数取报告。

    page_path / site_copy / site_dir / docs_dir 供 --selftest 在临时目录演练缺页与坏页分支，
    payload 供 --selftest 注入现源载荷以走通解析成功路径；默认 None 仍指真实页面、
    发布副本、docs/ 与 build_payload()，生产调用不变。
    """
    page_path = page_path or os.path.join(ROOT, "docs", "index.html")
    report = {
        "generated_by": "scripts/check_page_freshness.py",
        "page": "docs/index.html",
        "ok": False,
        "diff_count": 0,
        "top_keys": 0,
        "leaf_count": 0,
        "ignored": ["/".join(p) for p in IGNORED],
        "diffs": [],
        "version": None,
        "site_copy": site_copy_report(page_path, site_copy=site_copy,
                                      site_dir=site_dir, docs_dir=docs_dir),
    }
    if not os.path.exists(page_path):
        report["diffs"] = [{"path": "", "kind": "missing-page", "page": None, "fresh": None}]
        report["diff_count"] = 1
        return report
    try:
        page, page_chars = read_page_payload(page_path)
    except Exception as e:  # noqa: BLE001
        report["diffs"] = [{"path": "", "kind": "unparsable-page",
                            "page": "%s: %s" % (type(e).__name__, _exception_summary(e, os.path.dirname(os.path.abspath(page_path)))[:80]), "fresh": None}]
        report["diff_count"] = 1
        return report

    fresh = payload if payload is not None else load_builder().build_payload()
    diffs, leaves = compare(page, fresh)
    report.update({
        "page_chars": page_chars,
        "ok": not diffs,
        "diff_count": len(diffs),
        "top_keys": len(fresh),
        "leaf_count": leaves,
        "diffs": diffs[:200],
        "version": (fresh.get("meta") or {}).get("version"),
    })
    return report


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
        print("check_page_freshness: 写报告失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 2
    if reader is None:
        def reader(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    try:
        raw = reader(path)
    except Exception as e:  # noqa: BLE001
        print("check_page_freshness: 写后校验读取失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    try:
        reread = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print("check_page_freshness: 写后校验解析失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    if reread != report:
        print("check_page_freshness: 写后校验不一致：%s" % label)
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
    """用临时目录跑分类/副本比对与目录边界用例，再直接调用 compare()/build_report() 跑逐叶比对、解析成功路径、截断边界与早退分支用例，第493轮追加三条写后重读校验用例，第547轮追加两条目录页面用例，共五十二条，不碰仓库与真实发布副本。"""
    cases = []

    def check(name, cond):
        cases.append((name, bool(cond)))

    def w(path, data):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data)

    with tempfile.TemporaryDirectory(prefix="pf-selftest-") as td:
        site = os.path.join(td, "site")
        docs = os.path.join(td, "docs")
        repo_page = os.path.join(td, "repo-index.html")
        w(repo_page, b"<html>repo</html>")
        w(os.path.join(docs, "template.html"), b"same")
        w(os.path.join(docs, "build.py"), b"old-content")
        w(os.path.join(site, "template.html"), b"same")
        w(os.path.join(site, "build.py"), b"new-content-longer")
        w(os.path.join(site, "orphan.txt"), b"orphan-only")
        w(os.path.join(site, "index.html"), b"<html>repo</html>")
        w(os.path.join(site, "b.txt"), b"b")
        w(os.path.join(site, "a.txt"), b"a")
        os.makedirs(os.path.join(site, "nested"), exist_ok=True)

        it = classify_extra("template.html", site_dir=site, docs_dir=docs)
        check("shadow-same-bytes", it["kind"] == "docs-shadow" and it["same_as_docs"] is True
              and it["docs_path"] == "docs/template.html" and it["docs_bytes"] == 4
              and it["docs_sha256"] == it["sha256"] and it["bytes"] == 4)

        it = classify_extra("build.py", site_dir=site, docs_dir=docs)
        check("shadow-differs-bytes", it["kind"] == "docs-shadow" and it["same_as_docs"] is False
              and it["docs_bytes"] == 11 and it["bytes"] == 18
              and it["docs_sha256"] != it["sha256"])

        it = classify_extra("orphan.txt", site_dir=site, docs_dir=docs)
        check("orphan-keeps-docs-fields-null", it["kind"] == "orphan"
              and it["docs_path"] is None and it["docs_bytes"] is None
              and it["docs_sha256"] is None and it["same_as_docs"] is None
              and it["bytes"] == 11)

        sc = site_copy_report(repo_page, site_copy=os.path.join(site, "index.html"),
                              site_dir=site, docs_dir=docs)
        check("extras-sorted-no-index-no-dir", sc["present"] is True and sc.get("same") is True
              and sc["extras"] == ["a.txt", "b.txt", "build.py", "orphan.txt", "template.html"]
              and "nested" not in sc["extras"] and "index.html" not in sc["extras"]
              and [d["name"] for d in sc["extras_detail"]] == sc["extras"])

        os.remove(os.path.join(site, "index.html"))
        sc = site_copy_report(repo_page, site_copy=os.path.join(site, "index.html"),
                              site_dir=site, docs_dir=docs)
        check("extras-listed-when-page-missing", sc["present"] is False
              and sc["extras"] == ["a.txt", "b.txt", "build.py", "orphan.txt", "template.html"]
              and "same" not in sc)

        w(os.path.join(site, "index.html"), b"<html>stale</html>")
        sc = site_copy_report(repo_page, site_copy=os.path.join(site, "index.html"),
                              site_dir=site, docs_dir=docs)
        check("stale-copy-detected", sc["present"] is True and sc.get("same") is False
              and sc["site_bytes"] == 18 and sc["repo_bytes"] == 17
              and sc["site_sha256"] != sc["repo_sha256"])

        missing = os.path.join(td, "missing-site")
        sc = site_copy_report(repo_page, site_copy=os.path.join(missing, "index.html"),
                              site_dir=missing, docs_dir=docs)
        check("absent-dir-gives-empty-extras", sc["present"] is False
              and sc["extras"] == [] and sc["extras_detail"] == [])

        sc = site_copy_report(os.path.join(td, "no-repo-page.html"),
                              site_copy=os.path.join(site, "index.html"),
                              site_dir=site, docs_dir=docs)
        check("repo-page-missing-marks-same-false", sc["present"] is True
              and sc.get("same") is False and sc["site_bytes"] == 18
              and "repo_sha256" not in sc)

        dir_site = os.path.join(td, "dir-site")
        os.makedirs(os.path.join(dir_site, "index.html"), exist_ok=True)
        w(os.path.join(dir_site, "x.txt"), b"x")
        sc = site_copy_report(repo_page, site_copy=os.path.join(dir_site, "index.html"),
                              site_dir=dir_site, docs_dir=docs)
        check("directory-copy-page-treated-as-absent", sc["present"] is False
              and list(sc) == ["path", "dir", "present", "extras", "extras_detail"]
              and sc["extras"] == ["x.txt"]
              and [d["name"] for d in sc["extras_detail"]] == ["x.txt"])

        repo_dir = os.path.join(td, "repo-dir")
        os.makedirs(repo_dir, exist_ok=True)
        sc = site_copy_report(repo_dir, site_copy=os.path.join(site, "index.html"),
                              site_dir=site, docs_dir=docs)
        check("directory-repo-page-treated-as-missing", sc["present"] is True
              and sc.get("same") is False and "repo_sha256" not in sc
              and "repo_bytes" not in sc and sc["site_bytes"] == 18)

    # compare() 逐叶比对分支（第477轮）：纯内存，不落盘、不读真实页面。
    d, l = compare(
        {"meta": {"version": "1", "generated_at": "old"}, "nums": [1, 2],
         "nested": {"flag": True, "text": "x"}},
        {"meta": {"version": "1", "generated_at": "new"}, "nums": [1, 2],
         "nested": {"flag": True, "text": "x"}},
    )
    check("compare-identical-ignores-generated-at", d == [] and l == 5)

    d, l = compare({"v": "a", "same": 1}, {"v": "b", "same": 1})
    check("compare-value-diff-is-one-leaf",
          d == [{"path": "v", "kind": "value", "page": "a", "fresh": "b"}] and l == 2)

    d, l = compare({"x": {"k": 1}}, {"x": 2})
    check("compare-type-mismatch-does-not-descend",
          d == [{"path": "x", "kind": "type", "page": "dict", "fresh": "int"}] and l == 0)

    d, l = compare({"a": 1}, {"a": 1, "b": {"c": 2}})
    check("compare-missing-in-page-subtree-not-counted",
          d == [{"path": "b", "kind": "missing-in-page", "page": None, "fresh": '{"c": 2}'}]
          and l == 1)

    d, l = compare({"a": 1, "z": [1, 2]}, {"a": 1})
    check("compare-extra-in-page-subtree-not-counted",
          d == [{"path": "z", "kind": "extra-in-page", "page": "[1, 2]", "fresh": None}]
          and l == 1)

    d, l = compare({"arr": [1, 2]}, {"arr": [1, 2, 3]})
    check("compare-list-length-mismatch-returns-early",
          d == [{"path": "arr", "kind": "length", "page": 2, "fresh": 3}] and l == 0)

    d, l = compare({"meta": {"generated_at": 123}}, {"meta": {"generated_at": "x"}})
    check("compare-ignored-path-skips-type-and-leaf", d == [] and l == 0)

    d, l = compare({"items": [{"n": 1}, {"n": 2}]}, {"items": [{"n": 1}, {"n": 3}]})
    check("compare-nested-list-path-and-leaf-count",
          d == [{"path": "items/1/n", "kind": "value", "page": "2", "fresh": "3"}] and l == 2)

    # 第479轮：多差异排序、excerpt 截断与 build_report 缺页/坏页早退分支（后三条只在临时目录）。
    d, l = compare(
        {"z": 1, "a": {"m": [1, 2], "b": "x"}, "arr": [{"k": 1}, {"k": 2}]},
        {"z": 2, "a": {"m": [1, 9], "b": "y"}, "arr": [{"k": 1}, {"k": 3}]},
    )
    check("compare-multi-diff-dict-key-and-list-order",
          [x["path"] for x in d] == ["a/b", "a/m/1", "arr/1/k", "z"]
          and [x["kind"] for x in d] == ["value", "value", "value", "value"] and l == 6)

    d, l = compare(
        {"b": {"x": 1}, "m": [1, 2], "t": 1, "z": 1},
        {"a": 1, "b": {"x": 1}, "m": [1], "t": "1", "z": 2},
    )
    check("compare-mixed-kinds-sorted-and-leaf-accounting",
          [(x["path"], x["kind"]) for x in d]
          == [("a", "missing-in-page"), ("m", "length"), ("t", "type"), ("z", "value")]
          and l == 2)

    check("excerpt-short-scalars-formatting",
          excerpt("short") == "short" and excerpt(3) == "3"
          and excerpt(True) == "true" and excerpt(None) == "null")

    long_str = "汉" * (MAX_EXCERPT + 30)
    e = excerpt(long_str)
    check("excerpt-long-string-unquoted-truncated",
          len(e) == MAX_EXCERPT + 1 and e.endswith("…")
          and e == long_str[:MAX_EXCERPT] + "…" and '"' not in e)

    big = {"k": "v" * (MAX_EXCERPT + 50)}
    e = excerpt(big)
    check("excerpt-structured-value-truncated",
          len(e) == MAX_EXCERPT + 1 and e.endswith("…")
          and e == json.dumps(big, ensure_ascii=False)[:MAX_EXCERPT] + "…")

    missing_site = os.path.join(td, "no-site-build")
    r = build_report(page_path=os.path.join(td, "missing-build-page.html"),
                     site_copy=os.path.join(missing_site, "index.html"),
                     site_dir=missing_site, docs_dir=docs)
    check("build-report-missing-page",
          r["ok"] is False and r["diff_count"] == 1 and r["top_keys"] == 0
          and r["leaf_count"] == 0
          and r["diffs"] == [{"path": "", "kind": "missing-page", "page": None, "fresh": None}]
          and r["site_copy"]["present"] is False and r["site_copy"]["extras"] == [])

    bad_marker = os.path.join(td, "page-no-marker.html")
    w(bad_marker, b"<html><body>no payload here</body></html>")
    r = build_report(page_path=bad_marker,
                     site_copy=os.path.join(missing_site, "index.html"),
                     site_dir=missing_site, docs_dir=docs)
    check("build-report-page-missing-marker",
          r["ok"] is False and r["diff_count"] == 1
          and r["diffs"][0]["kind"] == "unparsable-page"
          and r["diffs"][0]["path"] == "" and r["diffs"][0]["fresh"] is None
          and r["diffs"][0]["page"].startswith("ValueError: ")
          and "找不到" in r["diffs"][0]["page"] and r["version"] is None)

    bad_json = os.path.join(td, "page-bad-json.html")
    w(bad_json, b"<html><script>const DATA = {broken;</script></html>")
    r = build_report(page_path=bad_json,
                     site_copy=os.path.join(missing_site, "index.html"),
                     site_dir=missing_site, docs_dir=docs)
    check("build-report-page-invalid-json",
          r["ok"] is False and r["diff_count"] == 1
          and r["diffs"][0]["kind"] == "unparsable-page"
          and r["diffs"][0]["page"].startswith("JSONDecodeError: ")
          and r["top_keys"] == 0 and r["version"] is None)

    # 第480轮：build_report() 解析成功路径、site_copy 透传、page_chars 与畸形 UTF-8 早退（八条）。
    br_docs = os.path.join(td, "br-docs")
    br_site = os.path.join(td, "br-site")
    w(os.path.join(br_docs, "shadow-same.txt"), b"same")
    w(os.path.join(br_docs, "shadow-diff.txt"), b"old")
    w(os.path.join(br_site, "shadow-same.txt"), b"same")
    w(os.path.join(br_site, "shadow-diff.txt"), b"newer")
    w(os.path.join(br_site, "orphan.bin"), b"orphan")
    os.makedirs(os.path.join(br_site, "nested"), exist_ok=True)
    page_body = '前言 汉字\n<script>const DATA = {"meta":{"version":"9.9.9"},"x":1};</script>\n'
    valid_page = os.path.join(td, "br-valid.html")
    w(valid_page, page_body.encode("utf-8"))
    w(os.path.join(br_site, "index.html"), page_body.encode("utf-8"))
    payload_same = {"meta": {"version": "9.9.9"}, "x": 1}
    r_same = build_report(page_path=valid_page,
                          site_copy=os.path.join(br_site, "index.html"),
                          site_dir=br_site, docs_dir=br_docs, payload=payload_same)
    check("build-report-valid-page-chars-version",
          r_same["ok"] is True and r_same["diff_count"] == 0
          and r_same["version"] == "9.9.9" and r_same["top_keys"] == 2
          and r_same["leaf_count"] == 2 and r_same["page_chars"] == len(page_body)
          and r_same["page_chars"] < os.path.getsize(valid_page))

    r_diff = build_report(page_path=valid_page,
                          site_copy=os.path.join(br_site, "index.html"),
                          site_dir=br_site, docs_dir=br_docs,
                          payload={"meta": {"version": "9.9.10"}, "x": 2})
    check("build-report-diff-through-injected-payload",
          r_diff["ok"] is False and r_diff["diff_count"] == 2
          and r_diff["version"] == "9.9.10" and r_diff["leaf_count"] == 2
          and [(d["path"], d["kind"]) for d in r_diff["diffs"]]
          == [("meta/version", "value"), ("x", "value")])

    sc = r_same["site_copy"]
    check("build-report-site-copy-same-passthrough",
          sc["present"] is True and sc.get("same") is True
          and sc["site_bytes"] == os.path.getsize(valid_page)
          and sc["repo_bytes"] == os.path.getsize(valid_page)
          and sc["site_sha256"] == sc["repo_sha256"]
          and sc["extras"] == ["orphan.bin", "shadow-diff.txt", "shadow-same.txt"])

    w(os.path.join(br_site, "index.html"), b"stale copy\n")
    r_stale = build_report(page_path=valid_page,
                           site_copy=os.path.join(br_site, "index.html"),
                           site_dir=br_site, docs_dir=br_docs, payload=payload_same)
    sc = r_stale["site_copy"]
    check("build-report-site-copy-stale-passthrough",
          r_stale["ok"] is True and sc["present"] is True and sc.get("same") is False
          and sc["site_bytes"] == 11 and sc["site_bytes"] != sc["repo_bytes"]
          and sc["site_sha256"] != sc["repo_sha256"])

    by_name = {d["name"]: d for d in r_same["site_copy"]["extras_detail"]}
    check("build-report-extras-classification-passthrough",
          [d["name"] for d in r_same["site_copy"]["extras_detail"]]
          == ["orphan.bin", "shadow-diff.txt", "shadow-same.txt"]
          and by_name["shadow-same.txt"]["kind"] == "docs-shadow"
          and by_name["shadow-same.txt"]["same_as_docs"] is True
          and by_name["shadow-same.txt"]["docs_path"] == "docs/shadow-same.txt"
          and by_name["shadow-diff.txt"]["kind"] == "docs-shadow"
          and by_name["shadow-diff.txt"]["same_as_docs"] is False
          and by_name["shadow-diff.txt"]["bytes"] == 5
          and by_name["shadow-diff.txt"]["docs_bytes"] == 3
          and by_name["orphan.bin"]["kind"] == "orphan"
          and by_name["orphan.bin"]["same_as_docs"] is None
          and by_name["orphan.bin"]["docs_path"] is None)

    bad_utf8 = os.path.join(td, "page-bad-utf8.html")
    w(bad_utf8, b"<html>\xff\xfe const DATA = {};</html>")
    r = build_report(page_path=bad_utf8,
                     site_copy=os.path.join(missing_site, "index.html"),
                     site_dir=missing_site, docs_dir=br_docs, payload=payload_same)
    check("build-report-malformed-utf8-page",
          r["ok"] is False and r["diff_count"] == 1
          and r["diffs"][0]["kind"] == "unparsable-page"
          and r["diffs"][0]["path"] == ""
          and r["diffs"][0]["page"].startswith("UnicodeDecodeError: ")
          and r["diffs"][0]["fresh"] is None
          and r["top_keys"] == 0 and r["version"] is None)

    r_no_site = build_report(page_path=valid_page,
                             site_copy=os.path.join(missing_site, "index.html"),
                             site_dir=missing_site, docs_dir=br_docs, payload=payload_same)
    check("build-report-absent-site-copy-parsed",
          r_no_site["ok"] is True and r_no_site["page_chars"] == len(page_body)
          and r_no_site["site_copy"]["present"] is False
          and r_no_site["site_copy"]["extras"] == []
          and r_no_site["site_copy"]["extras_detail"] == [])

    page_dir = os.path.join(td, "page-path-is-dir")
    os.makedirs(page_dir, exist_ok=True)
    r = build_report(page_path=page_dir,
                     site_copy=os.path.join(missing_site, "index.html"),
                     site_dir=missing_site, docs_dir=br_docs, payload=payload_same)
    check("build-report-page-path-directory",
          r["ok"] is False and r["diff_count"] == 1
          and r["diffs"][0]["kind"] == "unparsable-page"
          and r["diffs"][0]["page"].startswith("IsADirectoryError: ")
          and r["top_keys"] == 0 and r["version"] is None)

    # 第482轮：超过 200 处差异的截断边界与早退路径无 page_chars 口径（八条）。
    a_many = {"k%03d" % i: 0 for i in range(205)}
    b_many = {"k%03d" % i: 1 for i in range(205)}
    d_many, l_many = compare(a_many, b_many)
    check("compare-over-200-returns-all-diffs",
          len(d_many) == 205 and l_many == 205
          and all(x["kind"] == "value" for x in d_many))

    check("compare-over-200-sorted-key-order",
          [x["path"] for x in d_many] == ["k%03d" % i for i in range(205)]
          and d_many[0]["page"] == "0" and d_many[-1]["fresh"] == "1")

    def many_page(n):
        obj = {"meta": {"version": "9.9.9"}}
        for i in range(n):
            obj["k%03d" % i] = 0
        body = '<script>const DATA = %s;</script>' % json.dumps(
            obj, ensure_ascii=False, separators=(",", ":"))
        path = os.path.join(td, "br-many-%d.html" % n)
        w(path, body.encode("utf-8"))
        return path

    def many_fresh(n):
        obj = {"meta": {"version": "9.9.9"}}
        for i in range(n):
            obj["k%03d" % i] = 1
        return obj

    many_site = os.path.join(td, "no-many-site")
    r200 = build_report(page_path=many_page(200),
                        site_copy=os.path.join(many_site, "index.html"),
                        site_dir=many_site, docs_dir=br_docs, payload=many_fresh(200))
    check("build-report-200-diffs-kept-all",
          r200["ok"] is False and r200["diff_count"] == 200
          and len(r200["diffs"]) == 200 and r200["leaf_count"] == 201
          and r200["top_keys"] == 201)

    r201 = build_report(page_path=many_page(201),
                        site_copy=os.path.join(many_site, "index.html"),
                        site_dir=many_site, docs_dir=br_docs, payload=many_fresh(201))
    check("build-report-201-diffs-truncated-to-200",
          r201["ok"] is False and r201["diff_count"] == 201
          and len(r201["diffs"]) == 200 and r201["leaf_count"] == 202
          and r201["diffs"][-1]["path"] == "k199")

    r205 = build_report(page_path=many_page(205),
                        site_copy=os.path.join(many_site, "index.html"),
                        site_dir=many_site, docs_dir=br_docs, payload=many_fresh(205))
    paths205 = [x["path"] for x in r205["diffs"]]
    check("build-report-205-diffs-truncation-head-tail",
          len(r205["diffs"]) == 200 and paths205[0] == "k000"
          and paths205[-1] == "k199" and "k200" not in paths205
          and all(x["kind"] == "value" for x in r205["diffs"]))

    check("build-report-truncation-keeps-full-counts-summary",
          r205["ok"] is False and r205["diff_count"] == 205
          and r205["leaf_count"] == 206 and r205["top_keys"] == 206
          and r205["version"] == "9.9.9")

    r_early_missing = build_report(
        page_path=os.path.join(td, "missing-build-page.html"),
        site_copy=os.path.join(many_site, "index.html"),
        site_dir=many_site, docs_dir=br_docs, payload=many_fresh(1))
    check("build-report-missing-page-omits-page-chars",
          r_early_missing["ok"] is False and "page_chars" not in r_early_missing
          and r_early_missing["diff_count"] == 1
          and r_early_missing["diffs"][0]["kind"] == "missing-page")

    r_early_bad = build_report(page_path=bad_marker,
                               site_copy=os.path.join(many_site, "index.html"),
                               site_dir=many_site, docs_dir=br_docs,
                               payload=many_fresh(1))
    check("build-report-unparsable-page-omits-page-chars",
          r_early_bad["ok"] is False and "page_chars" not in r_early_bad
          and r_early_bad["diff_count"] == 1
          and r_early_bad["diffs"][0]["kind"] == "unparsable-page")

    rendered = "\n".join(
        ["check_page_freshness: selftest %s %s" % ("PASS" if ok else "FAIL", name) for name, ok in cases]
        + ["check_page_freshness: selftest %d/%d passed" % (sum(1 for _, ok in cases if ok), len(cases))]
    )
    # 第493轮追加三条：--write-report 写后重读校验与写入/读取失败分支（全部用临时路径与注入 reader）。
    import contextlib
    import io

    def _capture_write(report, path=None, reader=None, label=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = write_report(report, path=path, reader=reader, label=label)
        return rc, buf.getvalue()

    sample = {"ok": True, "version": "9.9.9", "items": [1, "汉"], "site_copy": {"present": True}}
    p_ok = os.path.join(td, "pf-report-ok.json")
    rc_ok, out_ok = _capture_write(sample, path=p_ok)
    raw_ok = open(p_ok, encoding="utf-8").read()
    bad_dir_path = os.path.join(td, "no-such-dir-493", "pf-report.json")
    rc_bad, out_bad = _capture_write(sample, path=bad_dir_path)
    check("write-report-roundtrip-with-newline-and-write-failure-code",
          rc_ok == 0 and raw_ok.endswith("\n") and json.loads(raw_ok) == sample
          and rc_bad == 2 and "写报告失败" in out_bad and "FileNotFoundError" in out_bad
          and _path_leaks(out_bad, (td,)) == [] and "no-such-dir-493" not in out_bad)

    p_r = os.path.join(td, "pf-report-read-fail.json")

    def boom_reader(_p):
        raise PermissionError("denied " + td)

    rc_r, out_r = _capture_write(sample, path=p_r, reader=boom_reader, label="data/page_freshness_report.json")
    raw_r = open(p_r, encoding="utf-8").read()
    check("write-report-reread-oserror-returns-1-and-keeps-file",
          rc_r == 1 and raw_r.endswith("\n") and json.loads(raw_r) == sample
          and "写后校验读取失败" in out_r and "PermissionError" in out_r
          and "data/page_freshness_report.json" in out_r
          and out_r.count("\n") == 1 and _path_leaks(out_r, (td, ROOT)) == [])

    p_m = os.path.join(td, "pf-report-mismatch.json")
    rc_m, out_m = _capture_write(
        sample, path=p_m, reader=lambda _p: json.dumps({"ok": False}), label="data/page_freshness_report.json")
    p_c = os.path.join(td, "pf-report-corrupt.json")
    rc_c, out_c = _capture_write(
        sample, path=p_c, reader=lambda _p: "{not-json", label="data/page_freshness_report.json")
    check("write-report-mismatch-and-corrupt-reread-return-1",
          rc_m == 1 and "写后校验不一致" in out_m and "data/page_freshness_report.json" in out_m
          and _path_leaks(out_m, (td,)) == []
          and rc_c == 1 and "写后校验解析失败" in out_c and "JSONDecodeError" in out_c
          and _path_leaks(out_c, (td,)) == []
          and json.loads(open(p_m, encoding="utf-8").read()) == sample
          and json.loads(open(p_c, encoding="utf-8").read()) == sample)

    check("selftest-output-omits-repo-root", _path_leaks(rendered, (ROOT,)) == [])
    check("selftest-output-omits-temp-abs-path",
          _path_leaks(rendered, (td, os.path.abspath(td))) == [])

    # 第505轮追加一条：对整段输出卫生断言所用守卫做注入路径正向探针，证明它不是恒空守卫。
    # 第507轮：探针改拼与实际记录行同格式的 rendered 通道，并补双针保序用例。
    root_line = "check_page_freshness: selftest PASS fake-case at " + os.path.join(ROOT, "README.md")
    temp_line = "check_page_freshness: selftest PASS fake-case at " + os.path.join(td, "x.json")
    check("output-hygiene-guard-turns-red-on-injected-repo-and-temp-paths",
          _path_leaks(rendered + "\n" + root_line, (ROOT,)) == [ROOT]
          and _path_leaks(rendered + "\n" + temp_line, (td, os.path.abspath(td))) == [td]
          and _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == [])
    check("output-hygiene-guard-turns-red-on-injected-record-needle-order",
          _path_leaks(rendered + "\n" + temp_line + "\n" + root_line,
                      (ROOT, td, os.path.abspath(td))) == [ROOT, td]
          and _path_leaks(rendered + "\n" + temp_line + "\n" + root_line,
                          (td, ROOT, os.path.abspath(td))) == [td, ROOT]
          and _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == [])

    p_x = os.path.join(td, "pf-report-multi.json")

    def multi_reader(_p):
        raise PermissionError("first line\ndenied " + td + " and " + os.path.join(td, "sub", "x.html"))

    rc_x, out_x = _capture_write(sample, path=p_x, reader=multi_reader,
                                 label="data/page_freshness_report.json")
    abs_td = os.path.abspath(td)
    fake_mod = os.path.join(td, "pkg", "mod.py")
    syn = SyntaxError("invalid syntax\nat " + fake_mod, (fake_mod, 1, 1, "x\n", 1, 2))
    summ = _exception_summary(syn, td)
    r_dir = build_report(page_path=page_dir,
                         site_copy=os.path.join(missing_site, "index.html"),
                         site_dir=missing_site, docs_dir=br_docs, payload=payload_same)
    page_msg = r_dir["diffs"][0]["page"] if r_dir["diffs"] else ""
    check("exception-summary-scrubs-paths-collapses-lines-and-sanitizes-unparsable-page",
          rc_x == 1 and out_x.count("\n") == 1 and "<file>" in out_x
          and "PermissionError: first line denied <file>" in out_x
          and "\n" not in summ and "<file>" in summ and "invalid syntax at <file>" in summ
          and page_msg.startswith("IsADirectoryError: ") and "<file>" in page_msg
          and _path_leaks(summ, (td, abs_td, ROOT)) == []
          and _path_leaks(out_x, (td, abs_td, ROOT)) == []
          and _path_leaks(page_msg, (td, abs_td, ROOT)) == [])

    sibling = td + "-extra"
    check("path-hygiene-guard-uses-word-boundaries",
          td in sibling
          and _path_leaks("at " + sibling + "/leaf.html", (td,)) == []
          and _path_leaks("at " + os.path.join(td, "sub", "leaf.html"), (td,)) == [td]
          and _path_leaks('path "' + td + '" end', (td,)) == [td]
          and _path_leaks("at /data" + td, (td,)) == [])
    order_501 = "/needle-order-501-b then /needle-order-501-a then /needle-order-501-b"
    late_501 = ("at " + sibling + "/leaf.html then at /data" + td
                + " then at " + os.path.join(td, "sub", "leaf.html"))
    check("path-hygiene-guard-dedupes-needles-and-resumes-scan",
          _path_leaks(order_501, ("/needle-order-501-a", "/needle-order-501-b",
                                  "/needle-order-501-a", "")) == ["/needle-order-501-a", "/needle-order-501-b"]
          and _path_leaks(late_501, (td,)) == [td])

    passed = 0
    for name, ok in cases:
        print("check_page_freshness: selftest %s %s" % ("PASS" if ok else "FAIL", name))
        passed += 1 if ok else 0
    print("check_page_freshness: selftest %d/%d passed" % (passed, len(cases)))
    return 0 if passed == len(cases) else 1


def main():
    if "--selftest" in sys.argv:
        return selftest()
    report = build_report()
    if "--write-report" in sys.argv:
        wrc = write_report(report)
        if wrc:
            return wrc
    print("page_freshness: %s %s (version %s): %d top keys, %d leaves compared, %d diffs"
          % (report["page"], "FRESH" if report["ok"] else "STALE",
             report.get("version"), report["top_keys"], report["leaf_count"], report["diff_count"]))
    for d in report["diffs"][:20]:
        print("  DIFF %s %s | page=%s | fresh=%s" % (d["kind"], d["path"], d["page"], d["fresh"]))
    sc = report.get("site_copy") or {}
    if not sc.get("present"):
        print("site_copy: %s ABSENT (not compared)" % sc.get("path", SITE_COPY_REL))
    else:
        print("site_copy: %s %s (%d bytes, sha256 %s)"
              % (sc["path"], "SAME" if sc.get("same") else "STALE",
                 sc.get("site_bytes", 0), (sc.get("site_sha256") or "")[:12]))
    extras = sc.get("extras") or []
    if extras:
        print("site_copy: %s 目录另有 %d 个额外文件不在比对内：%s"
              % (sc.get("dir", SITE_DIR_REL), len(extras), ", ".join(extras)))
    detail = sc.get("extras_detail") or []
    if detail:
        shadow = [d for d in detail if d.get("kind") == "docs-shadow"]
        shadow_diff = [d for d in shadow if d.get("same_as_docs") is False]
        shadow_same = [d for d in shadow if d.get("same_as_docs") is True]
        orphans = [d["name"] for d in detail if d.get("kind") == "orphan"]
        print("site_copy: 额外文件分类：与 docs/ 同名 %d 个（字节不同 %d、相同 %d）、无同名 %d 个"
              % (len(shadow), len(shadow_diff), len(shadow_same), len(orphans)))
    return 0


if __name__ == "__main__":
    sys.exit(main())