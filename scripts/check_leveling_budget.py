# -*- coding: utf-8 -*-
"""check_leveling_budget.py — 校验 skill_plan 的 then 与 order 点数是否自洽。

audit_skill_plans.py 只查「then 里有 MARK、预算等式 a+b=c=14、含 18 级、pending 4~6、why 长度」，
不校验 then 里每个等级段到底给了哪个技能、加了几档，也不校验
「order 已花点数 + then 声明档位」是否越档。
第 393 轮 lion 的 then 曾在 9 级与 13 级两次把妖术写「满级」，合计 5 档，就是这类漏网。

本脚本只读，只对带 MARK 的 strict 套做三项判定：
  L1 等级覆盖：MARK 之前的加点段，等级标记须严格递增且不重不漏覆盖 9~14
  L2 归属唯一：每段里第一个出现的技能中文名（ability_base.name_zh，去空格与标点后比对）即本段加点对象
  L3 档位不越界：order 次数 + 本段跨过的等级数 不得超过该技能的 cap_of；
     合计应为 6 点（总数 14），给 18 级第三档的必须是那条只到 2 档的技能；
     4 档技能数不等于 3 的记为变体（部分英雄有 4 条基础，属结构差异，不判错）

用法：python3 scripts/check_leveling_budget.py [--write-report]

第 495 轮：给 --write-report 增加 write_report(report, path=None, reader=None, label=None)：
写入 JSON 与结尾换行后重新读取文本、json.loads 解析并与内存报告逐值比较；成功 0，
写后读取异常、解析失败或对象不一致返回 1（保留已写文件），写入本身 OSError 返回 2
（不自动创建目录）；诊断只用稳定相对标签 data/leveling_budget_report.json 与异常类型名，
不输出临时路径或仓库根。main() 先判 --selftest（不读数据、不写报告），普通运行沿用
1 error / 0 无错，--write-report 的写后校验非零码覆盖普通返回码。
selftest() 在临时目录跑五条用例：写入并回读相等且带结尾换行、坏目录写入返 2 且不报成功、
注入 reader 抛 PermissionError 返 1 且已写文件完整、注入改值 JSON 与坏 JSON 分别返 1、
含元组的报告按 JSON 形状规范化后比较（元组经落盘重读会变成数组，不能直接与内存元组判等）。

第 498 轮：自检里的路径卫生断言从 `td not in out` 的朴素子串判断改为本脚本 _path_leaks(text, paths)
的路径词边界口径（与 quality_audit._path_leaks 第 497 轮一致：针后遇字母/数字/下划线/连字符/点/反斜杠
视为更长名字跳过，斜杠与分隔符/结尾命中；针前遇路径名字符跳过），并新增一条正负用例：同名前缀
兄弟目录与嵌在更长路径尾部的同名片段不命中，子路径与带分隔符的精确路径仍命中；自检五条→六条。

第 499 轮：新增本地 _exception_summary(exc, base=None)，把仓库根、base 目录与异常自带的绝对
filename/filename2 换成 <file> 占位符并把多行异常压成单行（与 quality_audit 第 491 轮同口径），
write_report() 的写报告失败/写后校验读取失败/解析失败三行诊断在异常类型名后追加该摘要，
base 取目标报告所在目录；自检追加一条：SyntaxError 绝对文件名与含临时目录的多行
PermissionError 均被替换并压成一行，write_report 输出仍单行且不含临时目录/仓库根，自检六条→七条。

第 501 轮：给本地 _path_leaks 补一条自检用例（用例名 path-hygiene-guard-dedupes-needles-and-resumes-scan）：
逆序文本配正序针表且混入重复针与空串时，返回表仍严格按传入针序去重；同一段文本先被同名前缀
兄弟目录与嵌入路径尾部边界拒绝后，扫描从下一位置继续并在后续合法子路径处命中。自检七条→八条。

第 504 轮：补齐 --selftest 全量输出的路径卫生自检（用例名 selftest-output-omits-repo-root-and-temp-abs-path）：record() 同步收集逐条输出行，末尾把既有八条用例行、预期 9/9 汇总行与审计成功行（若有）合并后，交给本地 _path_leaks 对仓库根、临时目录 td 与其 abspath 三针校验为空表，并用含 td 与仓库根的注入文本证明守卫会报非空、断言逐例行均以本脚本相对前缀开头；报告相对标签保持非绝对路径，自检八条→九条。

第 506 轮：把第504轮整段输出用例里的独立注入探针改为拼接实际 rendered 记录行通道（td_line / root_line 拼到 rendered 末尾再断言 [td] / [ROOT]），并追加 output-hygiene-guard-turns-red-on-injected-rendered-needle-order 用例：同一条 rendered 依次拼入临时目录与仓库根记录行时，按 (ROOT, td, abspath(td)) 针表返回 [ROOT, td]、按 (td, ROOT, abspath(td)) 返回 [td, ROOT]，原 rendered 仍为空表；自检九条→十条。

第 511 轮：把 main() 里的加点预算计算抽成只算不写盘、不打印的 build_report(hb=None, ab=None, hbase=None)：
三个可选参数供自检注入已解析夹具（分别对应 hero_builds.heroes、ability_base.abilities 与 hero_base.heroes），
默认 None 仍读取真实 data/*.json；返回值与 data/leveling_budget_report.json 同形，errors/variants 直接按 JSON 的
数组形状返回（main 打印错误行时再转回 tuple 保持原输出）；main() 改为调用 build_report() 后打印摘要、错误与变体，
--write-report 仍走 write_report()；selftest() 追加 build-report-shapes-report-without-printing-or-writing 用例，
用缺等级覆盖的 strict then 夹具断言 checked_strict/error_count/errors 形状且调用无标准输出，自检十条→十一条。


第 515 轮：三类写报告失败与实际 write_report() 输出此前只做空表断言，补一条 write-report-failure-channel-turns-red-on-injected-report-line 用例：
把 out2/out3/out4/out5/out_x 合并成真实失败诊断通道，先断言干净通道对三针为空表，再按同前缀拼接含 REPORT_REL 与临时目录/仓库根的失败诊断注入行，
断言单针命中 [td]/[ROOT] 且双针按传入针序返回 [ROOT, td] 或 [td, ROOT]；自检十一条→十二条。

第 546 轮：build_report() 的变体档位表原先按 `{s: total[s] for s in total if total[s]}` 输出，而 total 的键来自
`set(names) | set(order_cnt)`，迭代顺序受 Python 进程 hash seed 影响，同一份数据在不同进程可生成不同键序的
variants 档位表；write_report() 的逐值比较对 dict 键序不敏感，quality_audit 的收尾漂移比较也是对象相等，均无法
发现键序漂移。本轮改为 `for s in sorted(total)` 按技能 id 字典序稳定生成，并在自检追加一条
build-report-sorts-variant-tier-keys 用例：用槽位顺序与字典序相反的夹具验证变体档位表键严格升序且报告零错误；
自检十二条→十三条。quality_audit 第 546 轮同步把档位表键严格升序、键与 slug/desc 无首尾空白、desc 计数为
无前导零 ASCII 数字纳入只读语义契约。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_REL = 'data/leveling_budget_report.json'
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from audit_skill_plans import cap_of  # 口径与审计脚本一致，不另建版本

MARK = '15~17 级 3 点结构性不可用'
LEVEL = re.compile(r'(\d+)(?:[~～](\d+))?\s*级')
NORM = re.compile(r'[^0-9A-Za-z\u4e00-\u9fff]+')


def load(name):
    with open(os.path.join(ROOT, 'data', name), encoding='utf-8') as f:
        return json.load(f)


def norm(s):
    return NORM.sub('', s)


def segments(then):
    """按等级标记切段，返回 [(lo, hi, 段文本)]；段文本不含标记本身。"""
    marks = [(m.start(), m.group(0), int(m.group(1)), int(m.group(2) or m.group(1)))
             for m in LEVEL.finditer(then)]
    out = []
    for i, (pos, token, lo, hi) in enumerate(marks):
        start = pos + len(token)
        end = marks[i + 1][0] if i + 1 < len(marks) else len(then)
        out.append((lo, hi, then[start:end]))
    return out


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
    """写报告后重读并核对：0=成功、1=写后读取/解析失败或内容不一致、2=写入失败。"""
    path = path or os.path.join(ROOT, 'data', 'leveling_budget_report.json')
    label = label or REPORT_REL
    base = os.path.dirname(os.path.abspath(path))
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write('\n')
    except OSError as e:
        print('check_leveling_budget: 写报告失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 2
    if reader is None:
        def reader(p):
            with open(p, encoding='utf-8') as f:
                return f.read()
    try:
        raw = reader(path)
    except Exception as e:  # noqa: BLE001
        print('check_leveling_budget: 写后校验读取失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    try:
        reread = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print('check_leveling_budget: 写后校验解析失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    expected = json.loads(json.dumps(report, ensure_ascii=False))
    if reread != expected:
        print('check_leveling_budget: 写后校验不一致：%s' % label)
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


def build_report(hb=None, ab=None, hbase=None):
    """算出加点预算报告（dict），不写盘、不打印；供 main 与 quality_audit 共用。

    hb/ab/hbase 为已解析夹具（分别对应 hero_builds.heroes、ability_base.abilities 与
    hero_base.heroes）；默认 None 仍读取真实 data/*.json。errors/variants 按 JSON 数组形状返回。
    """
    if hb is None:
        hb = load('hero_builds.json')['heroes']
    if ab is None:
        ab = load('ability_base.json')['abilities']
    if hbase is None:
        hbase = load('hero_base.json')['heroes']

    errors, variants = [], []
    checked = 0
    for slug in sorted(hb):
        plan = hb[slug].get('skill_plan')
        if not plan or MARK not in plan['then']:
            continue
        checked += 1
        slots = hbase[slug]['abilities']
        names = {}
        for s in slots:
            n = (ab.get(s) or {}).get('name_zh')
            if n:
                names[s] = norm(n)
        order_cnt = {}
        for o in plan['order']:
            order_cnt[o['skill']] = order_cnt.get(o['skill'], 0) + 1

        then = plan['then']
        prefix = then[:then.index(MARK)]

        # L1：只认严格递增的等级标记（正文里回溯「X 级拿到」的小数字不计）
        cover, segs, last = [], [], 8
        for lo, hi, txt in segments(prefix):
            if lo > 14:
                break
            if lo < 9 or lo <= last:
                continue
            segs.append((lo, hi, txt))
            cover.extend(range(lo, hi + 1))
            last = hi
        if cover != list(range(9, 15)):
            errors.append((slug, 'L1', '等级覆盖 %s' % cover))
            continue

        # L2：段内最早出现的技能名
        inc, ok = {}, True
        for lo, hi, txt in segs:
            body = norm(txt)
            hit, best = None, 10 ** 6
            for s, n in names.items():
                p = body.find(n) if n else -1
                if p != -1 and p < best:
                    best, hit = p, s
            if hit is None:
                errors.append((slug, 'L2', '段内找不到技能名：%s' % txt[:36]))
                ok = False
                break
            inc[hit] = inc.get(hit, 0) + (hi - lo + 1)
        if not ok:
            continue

        total = {s: order_cnt.get(s, 0) + inc.get(s, 0) for s in set(names) | set(order_cnt)}

        # L3a：越档（基础最多 4 档、3 档技能最多 3 档）
        over = [(s, total[s], cap_of(ab.get(s) or {})) for s in total
                if total[s] > 4 or (total[s] > 3 and cap_of(ab.get(s) or {}) == 3)]
        for s, got, cap in over:
            errors.append((slug, 'L3', '越档 %s：order %d + then %d = %d，cap %d'
                            % (s, order_cnt.get(s, 0), inc.get(s, 0), got, cap)))
        if over:
            continue
        if sum(inc.values()) != 6 or sum(total.values()) != 14:
            errors.append((slug, 'L3', '加点合计 inc %d / total %d' % (sum(inc.values()), sum(total.values()))))
            continue

        # L3b：18 级第三档必须给那条 2 档技能
        tail = then[then.index(MARK) + len(MARK):]
        if '第三点给' in tail:
            frag = norm(tail.split('第三点给', 1)[1].split('（')[0])
        else:
            frag = norm(tail.split('18 级', 1)[-1].split('（')[0])
        cands = [(frag.find(names[s]), s) for s in names if names.get(s) and frag.find(names[s]) != -1]
        hit = min(cands)[1] if cands else None
        n2 = [s for s, v in total.items() if v == 2]
        if n2 and hit and hit not in n2:
            errors.append((slug, 'L3', '18 级第三档给了 %s，但 2 档技能是 %s' % (hit, n2)))
        if len([s for s, v in total.items() if v == 4]) != 3:
            variants.append((slug, '4档技能 %d 个' % len([s for s, v in total.items() if v == 4]),
                             {s: total[s] for s in sorted(total) if total[s]}))

    return {'checked_strict': checked, 'error_count': len(errors),
            'errors': [list(e) for e in errors], 'variant_count': len(variants),
            'variants': [[a, b, c] for a, b, c in variants]}


def selftest():
    """临时目录内验证 write_report() 的 0/1/2 返回码与诊断口径，不读真实数据、不写真实报告。"""
    import contextlib
    import io
    import tempfile

    results = []
    emitted = []

    def record(name, ok):
        results.append((name, ok))
        line = 'check_leveling_budget: selftest %s %s' % ('PASS' if ok else 'FAIL', name)
        emitted.append(line)
        print(line)

    def capture(report, path=None, reader=None, label=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = write_report(report, path=path, reader=reader, label=label)
        return rc, buf.getvalue()

    sample = {'checked_strict': 1, 'error_count': 0, 'errors': [],
              'variant_count': 0, 'variants': []}
    with tempfile.TemporaryDirectory() as td:
        good = os.path.join(td, 'leveling.json')
        rc, out = capture(sample, path=good)
        raw = open(good, encoding='utf-8').read()
        bad_dir = os.path.join(td, 'missing-dir', 'leveling.json')
        rc2, out2 = capture(sample, path=bad_dir)
        record('write-report-roundtrip-with-newline-and-write-failure-code',
               rc == 0 and out == '' and raw.endswith('\n') and json.loads(raw) == sample
               and rc2 == 2 and '写报告失败' in out2 and 'FileNotFoundError' in out2
               and REPORT_REL in out2 and _path_leaks(out2, (td,)) == [] and out2.count('\n') == 1
               and not os.path.exists(bad_dir))

        keep = os.path.join(td, 'keep.json')

        def boom(_p):
            raise PermissionError('denied ' + td)

        rc3, out3 = capture(sample, path=keep, reader=boom)
        raw3 = open(keep, encoding='utf-8').read()
        record('write-report-reread-oserror-returns-1-and-keeps-file',
               rc3 == 1 and raw3.endswith('\n') and json.loads(raw3) == sample
               and '写后校验读取失败' in out3 and 'PermissionError' in out3
               and REPORT_REL in out3 and out3.count('\n') == 1
               and _path_leaks(out3, (td, ROOT)) == [])

        mis = os.path.join(td, 'mis.json')
        rc4, out4 = capture(sample, path=mis,
                            reader=lambda _p: json.dumps({'checked_strict': 2}))
        record('write-report-mismatch-returns-1-and-keeps-file',
               rc4 == 1 and '写后校验不一致' in out4 and REPORT_REL in out4
               and out4.count('\n') == 1 and _path_leaks(out4, (td,)) == []
               and json.loads(open(mis, encoding='utf-8').read()) == sample)

        corrupt = os.path.join(td, 'corrupt.json')
        rc5, out5 = capture(sample, path=corrupt, reader=lambda _p: '{not-json')
        record('write-report-corrupt-reread-returns-1-and-keeps-file',
               rc5 == 1 and '写后校验解析失败' in out5 and 'JSONDecodeError' in out5
               and REPORT_REL in out5 and out5.count('\n') == 1 and _path_leaks(out5, (td,)) == []
               and json.loads(open(corrupt, encoding='utf-8').read()) == sample)

        tup = os.path.join(td, 'tuple.json')
        tuple_sample = {'errors': [('hero', 'L1', 'msg')],
                        'variants': [('hero', '4档技能 1 个', {'a': 4})]}
        rc6, out6 = capture(tuple_sample, path=tup)
        record('write-report-tuple-report-roundtrips-as-json-list',
               rc6 == 0 and out6 == ''
               and json.loads(open(tup, encoding='utf-8').read())
               == json.loads(json.dumps(tuple_sample, ensure_ascii=False)))

        p_x = os.path.join(td, 'multi.json')

        def multi_reader(_p):
            raise PermissionError('first line\ndenied ' + td + ' and ' + os.path.join(td, 'sub', 'x.json'))

        rc_x, out_x = capture(sample, path=p_x, reader=multi_reader)
        abs_td = os.path.abspath(td)
        fake_mod = os.path.join(td, 'pkg', 'mod.py')
        syn = SyntaxError('invalid syntax\nat ' + fake_mod, (fake_mod, 1, 1, 'x\n', 1, 2))
        summ = _exception_summary(syn, td)
        record('exception-summary-scrubs-absolute-paths-and-collapses-lines',
               rc_x == 1 and out_x.count('\n') == 1 and '<file>' in out_x
               and 'PermissionError: first line denied <file>' in out_x
               and '\n' not in summ and '<file>' in summ and 'invalid syntax at <file>' in summ
               and _path_leaks(summ, (td, abs_td, ROOT)) == []
               and _path_leaks(out_x, (td, abs_td, ROOT)) == [])

        sibling = td + '-extra'
        sibling_probe = 'sibling ' + sibling + '/leveling.json ok'
        child_probe = 'child ' + os.path.join(td, 'sub', 'leveling.json')
        exact_probe = 'path "' + td + '" end'
        embed_probe = 'embedded /data' + td
        record('path-hygiene-guard-uses-word-boundaries',
               td in sibling_probe and _path_leaks(sibling_probe, (td,)) == []
               and _path_leaks(child_probe, (td,)) == [td]
               and _path_leaks(exact_probe, (td,)) == [td]
               and _path_leaks(embed_probe, (td,)) == [])
        order_501 = '/needle-order-501-b then /needle-order-501-a then /needle-order-501-b'
        late_501 = 'at ' + sibling + '/x.json then at /data' + td + ' then at ' + os.path.join(td, 'sub', 'x.json')
        record('path-hygiene-guard-dedupes-needles-and-resumes-scan',
               _path_leaks(order_501, ('/needle-order-501-a', '/needle-order-501-b',
                                       '/needle-order-501-a', '')) == ['/needle-order-501-a', '/needle-order-501-b']
               and _path_leaks(late_501, (td,)) == [td])
        hb_fix = {'h_fixture': {'skill_plan': {'then': MARK + ' 18 级', 'order': []}}}
        buf_br = io.StringIO()
        with contextlib.redirect_stdout(buf_br):
            rep_br = build_report(hb=hb_fix, ab={}, hbase={'h_fixture': {'abilities': []}})
        record('build-report-shapes-report-without-printing-or-writing',
               buf_br.getvalue() == ''
               and rep_br == {'checked_strict': 1, 'error_count': 1,
                              'errors': [['h_fixture', 'L1', '等级覆盖 []']],
                              'variant_count': 0, 'variants': []})
        # 第546轮：槽位顺序 z/a/m/b/y 故意与字典序相反，变体档位表键必须按技能 id 升序稳定输出。
        hb_sort = {'z-hero': {'skill_plan': {
            'then': '9 级 泽 10 级 阿 11 级 玛 12 级 贝 13 级 忆 14 级 泽 '
                    + MARK + ' 18 级第三档给玛',
            'order': [{'skill': 'z_skill'}, {'skill': 'z_skill'},
                      {'skill': 'a_skill'}, {'skill': 'a_skill'}, {'skill': 'a_skill'},
                      {'skill': 'm_skill'}, {'skill': 'b_skill'}, {'skill': 'y_skill'}],
        }}}
        names_sort = {'z_skill': '泽', 'a_skill': '阿', 'm_skill': '玛',
                      'b_skill': '贝', 'y_skill': '忆'}
        ab_sort = {k: {'name_zh': v, 'mana_cost': ['1', '2', '3', '4']}
                   for k, v in names_sort.items()}
        hbase_sort = {'z-hero': {'abilities': list(names_sort)}}
        rep_sort = build_report(hb=hb_sort, ab=ab_sort, hbase=hbase_sort)
        tiers_sort = rep_sort['variants'][0][2] if rep_sort['variants'] else {}
        record('build-report-sorts-variant-tier-keys',
               rep_sort['error_count'] == 0 and rep_sort['variant_count'] == 1
               and list(tiers_sort) == ['a_skill', 'b_skill', 'm_skill', 'y_skill', 'z_skill']
               and sum(tiers_sort.values()) == 14)
        rendered = "\n".join(emitted + ['check_leveling_budget: selftest 13/13 passed'])
        td_line = 'check_leveling_budget: selftest PASS fake-case at ' + os.path.join(td, 'x.json')
        root_line = 'check_leveling_budget: selftest PASS fake-case at ' + os.path.join(ROOT, 'README.md')
        record('selftest-output-omits-repo-root-and-temp-abs-path',
               _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == []
               and _path_leaks(rendered + '\n' + td_line, (ROOT, td, os.path.abspath(td))) == [td]
               and _path_leaks(rendered + '\n' + root_line, (ROOT, td, os.path.abspath(td))) == [ROOT]
               and all(ln.startswith('check_leveling_budget: selftest ') for ln in emitted))
        record('output-hygiene-guard-turns-red-on-injected-rendered-needle-order',
               _path_leaks(rendered + '\n' + td_line + '\n' + root_line,
                           (ROOT, td, os.path.abspath(td))) == [ROOT, td]
               and _path_leaks(rendered + '\n' + td_line + '\n' + root_line,
                               (td, ROOT, os.path.abspath(td))) == [td, ROOT]
               and _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == [])
        # 第515轮：三类写报告失败输出只做空表断言，补一条沿真实失败诊断通道拼接注入行的正向探针。
        fail_channel = '\n'.join([out2, out3, out4, out5, out_x])
        injected_report_line = ('check_leveling_budget: 写后校验读取失败：%s (PermissionError: denied %s)'
                                % (REPORT_REL, os.path.join(td, 'x.json')))
        injected_root_line = ('check_leveling_budget: 写后校验不一致：%s (at %s)'
                              % (REPORT_REL, os.path.join(ROOT, 'README.md')))
        injected_both = fail_channel + '\n' + injected_report_line + '\n' + injected_root_line
        record('write-report-failure-channel-turns-red-on-injected-report-line',
               _path_leaks(fail_channel, (ROOT, td, os.path.abspath(td))) == []
               and _path_leaks(fail_channel + '\n' + injected_report_line,
                               (ROOT, td, os.path.abspath(td))) == [td]
               and _path_leaks(fail_channel + '\n' + injected_root_line,
                               (ROOT, td, os.path.abspath(td))) == [ROOT]
               and _path_leaks(injected_both, (ROOT, td, os.path.abspath(td))) == [ROOT, td]
               and _path_leaks(injected_both, (td, ROOT, os.path.abspath(td))) == [td, ROOT])
    fails = sum(1 for _, ok in results if not ok)
    print('check_leveling_budget: selftest %d/%d passed'
          % (len(results) - fails, len(results)))
    return 0 if fails == 0 else 1


def main():
    if '--selftest' in sys.argv:
        return selftest()
    report = build_report()
    wrc = 0
    if '--write-report' in sys.argv:
        wrc = write_report(report)
    for e in report['errors']:
        print('E', tuple(e))
    for v in report['variants']:
        print('V', v[0], v[1])
    print('checked %d strict, errors %d, variants %d'
          % (report['checked_strict'], report['error_count'], report['variant_count']))
    rc = 1 if report['errors'] else 0
    return wrc if wrc else rc


if __name__ == '__main__':
    sys.exit(main())
