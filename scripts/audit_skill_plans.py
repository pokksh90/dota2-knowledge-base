# -*- coding: utf-8 -*-
"""audit_skill_plans.py — 抽查 data/hero_builds.json 里 skill_plan 的一致性与字段完整性。

只读检查，不改任何数据文件；`--write-report` 会把结果写成 data/skill_plan_audit.json。

分两层：
  硬错（error，全部 126 套都要求满足）
    A 结构：恰好 7 个子键且键序固定；status/confidence 取值合法
    B order：8 条；level 依次 1..8；技能存在于 ability_base 且属于该英雄槽位；单技能出现次数不超过其可加点档位
    D talents：4 条；层级为 10/15/20/25；pick 存在于 talents.json 本英雄该层；text_zh 与源文件逐字一致；confidence 合法
    F pending 非空字符串、caveat <= 900 字符
  约定检查（只对第 351 轮之后的新格式：then 里带「15~17 级 3 点结构性不可用」）
    C 去重技能满级档位之和 == 15；then 含「18 级」
    E pending 4~6 条；order.why >= 40、talents.why >= 40、talents.swap_when >= 20
  旧格式（第 351 轮前）没有结构性说明、pending 允许 3 条，计入 legacy 统计，不判错。

第 496 轮：给 --write-report 增加 write_report(report, path=None, reader=None, label=None)：
写入 JSON 与结尾换行后重新读取文本、json.loads 解析并先把内存报告规范化为 JSON 形状再逐值比较；
成功 0，写后读取异常、解析失败或对象不一致返回 1（保留已写文件），写入本身 OSError 返回 2
（不自动创建目录）；诊断只用稳定相对标签 data/skill_plan_audit.json 与异常类型名，成功行也只写
相对标签。main() 先判 --selftest 返回（不读数据、不写报告），普通模式保留 1 error / 0 无错，
--write-report 的校验非零码覆盖普通返回码。selftest() 在临时目录跑五条用例：回读成功与坏目录写入返 2、
注入 reader 抛 PermissionError 返 1 且文件完整、注入改值返 1、坏 JSON 返 1、嵌套报告按 JSON 形状回读成功。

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

第 511 轮：把 main() 里的 skill_plan 审计计算抽成只算不写盘、不打印的 build_report(hb=None, ab=None, ta=None, hbase=None)：
四个可选参数供自检注入已解析夹具（默认 None 仍读取真实 hero_builds/ability_base/talents/hero_base），返回与 data/skill_plan_audit.json 同形的 dict；
main() 改为调用 build_report() 后按报告字段打印摘要、前 40 条错误与前 20 条警告，--write-report 仍走 write_report()；
selftest() 追加 build-report-shapes-report-without-printing-or-writing 用例，传入缺键 skill_plan 夹具断言返回报告形状、计数与 errors 明细且调用无标准输出，自检十条→十一条。

第 515 轮：三类写报告失败与实际 write_report() 输出此前只做空表断言，补一条 write-report-failure-channel-turns-red-on-injected-report-line 用例：
把 out2/out3/out4/out5/out_x 合并成真实失败诊断通道，先断言干净通道对三针为空表，再按同前缀拼接含 REPORT_REL 与临时目录/仓库根的失败诊断注入行，
断言单针命中 [td]/[ROOT] 且双针按传入针序返回 [ROOT, td] 或 [td, ROOT]；自检十一条→十二条。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_REL = 'data/skill_plan_audit.json'
KEYS = ['status', 'confidence', 'caveat', 'order', 'then', 'talents', 'pending']
CONF = {'verified', 'reasoned', 'assumption'}
TIERS = [10, 15, 20, 25]
MARK = '15~17 级 3 点结构性不可用'
BUDGET = re.compile(r'三基础\s*(\d+)\s*点\s*\+\s*终极技\s*(\d+)\s*点\s*=\s*(\d+)')
NUM = re.compile(r'^\d+(\.\d+)?$')


def load(name):
    with open(os.path.join(ROOT, 'data', name), encoding='utf-8') as f:
        return json.load(f)


def stages(v):
    """返回单个数值表达的档数：list，或 / 分隔且每段纯数字的字符串；其余记 0。"""
    if isinstance(v, list):
        return len([x for x in v if x not in (None, False, '')])
    if isinstance(v, str) and '/' in v:
        segs = [s.strip() for s in v.split('/')]
        if segs and all(NUM.match(s) for s in segs):
            return len(segs)
    return 0


def cap_of(ab):
    """技能可加点档位 = min(mana_cost / cooldown / attrib 各值档数)，封顶 4、下限 1；全无列表返回 0。"""
    lens = []
    for f in ('mana_cost', 'cooldown'):
        n = stages(ab.get(f))
        if n:
            lens.append(n)
    for a in (ab.get('attrib') or []):
        n = stages(a.get('value'))
        if n:
            lens.append(n)
    if not lens:
        return 0
    return max(1, min(4, min(lens)))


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
    path = path or os.path.join(ROOT, 'data', 'skill_plan_audit.json')
    label = label or REPORT_REL
    base = os.path.dirname(os.path.abspath(path))
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write('\n')
    except OSError as e:
        print('audit_skill_plans: 写报告失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 2
    if reader is None:
        def reader(p):
            with open(p, encoding='utf-8') as f:
                return f.read()
    try:
        raw = reader(path)
    except Exception as e:  # noqa: BLE001
        print('audit_skill_plans: 写后校验读取失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    try:
        reread = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print('audit_skill_plans: 写后校验解析失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    expected = json.loads(json.dumps(report, ensure_ascii=False))
    if reread != expected:
        print('audit_skill_plans: 写后校验不一致：%s' % label)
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


def build_report(hb=None, ab=None, ta=None, hbase=None):
    """算出 skill_plan 审计报告（dict），不写盘、不打印；供 main 与 quality_audit 共用。

    hb/ab/ta/hbase 为已解析夹具（分别对应 hero_builds 文档、ability_base.abilities、
    talents.heroes 与 hero_base.heroes）；默认 None 仍读取真实 data/*.json。
    """
    if hb is None:
        hb = load('hero_builds.json')
    if ab is None:
        ab = load('ability_base.json')['abilities']
    if ta is None:
        ta = load('talents.json')['heroes']
    if hbase is None:
        hbase = load('hero_base.json')['heroes']

    errors, warns, legacy, gaps = [], [], [], []
    strict_n = 0
    for slug in sorted(hb['heroes']):
        plan = hb['heroes'][slug].get('skill_plan')
        if not plan:
            continue
        if list(plan.keys()) != KEYS:
            errors.append((slug, 'keys', str(list(plan.keys()))))
            continue
        if plan['confidence'] not in CONF:
            errors.append((slug, 'confidence', str(plan['confidence'])))
        if len(plan['caveat']) > 900:
            errors.append((slug, 'caveat', str(len(plan['caveat']))))

        order = plan['order']
        if len(order) != 8:
            errors.append((slug, 'order.len', str(len(order))))
        levels = [o['level'] for o in order]
        if levels != list(range(1, 9)):
            errors.append((slug, 'order.levels', str(levels)))

        slots = set(hbase.get(slug, {}).get('abilities') or [])
        seen, cnt = [], {}
        for o in order:
            sk = o['skill']
            cnt[sk] = cnt.get(sk, 0) + 1
            if sk not in ab:
                errors.append((slug, 'order.skill.missing', sk))
                continue
            if slots and sk not in slots:
                errors.append((slug, 'order.skill.not-in-slots', sk))
            if sk not in seen:
                seen.append(sk)
        for sk, n in cnt.items():
            cap = cap_of(ab[sk]) if sk in ab else 0
            if cap == 0:
                # 无成长数组（单值/Hidden）：档位无法从数据源核实，只登记为数据缺口，不判越级
                gaps.append((slug, sk))
            elif n > cap:
                errors.append((slug, 'order.over-level', '%s %d>%d' % (sk, n, cap)))

        th = plan['then']
        is_strict = MARK in th
        if is_strict:
            strict_n += 1
            # C2 点数预算算术：「三基础 a 点 + 终极技 b 点 = c」必须自洽且落到 14（8 点 order + then 6 点）
            m = BUDGET.search(th)
            if m:
                a, b, c = (int(x) for x in m.groups())
                if a + b != c or c != 14:
                    errors.append((slug, 'then.budget-math', '%d+%d=%d' % (a, b, c)))
            else:
                errors.append((slug, 'then.no-budget-math', ''))
            if '18 级' not in th:
                errors.append((slug, 'then.no-lv18', ''))
            if not (4 <= len(plan['pending']) <= 6):
                errors.append((slug, 'pending.len', str(len(plan['pending']))))
            for o in order:
                if len(o['why']) < 40:
                    warns.append((slug, 'order.why.short', '%s %d' % (o['skill'], len(o['why']))))
        else:
            legacy.append(slug)

        tl = plan['talents']
        if len(tl) != 4:
            errors.append((slug, 'talents.len', str(len(tl))))
        if [t['level'] for t in tl] != TIERS:
            errors.append((slug, 'talents.levels', str([t['level'] for t in tl])))
        src = {lv['level']: lv['options'] for lv in ta.get(slug, {}).get('levels', [])}
        for t in tl:
            o = {x['name']: x for x in src.get(t['level'], [])}.get(t['pick'])
            if o is None:
                errors.append((slug, 'talents.pick.missing', '%d %s' % (t['level'], t['pick'])))
                continue
            if t['text_zh'] != o.get('text_zh'):
                errors.append((slug, 'talents.text_zh', '%d %s' % (t['level'], t['pick'])))
            if t.get('confidence') not in CONF:
                errors.append((slug, 'talents.confidence', str(t.get('confidence'))))
            if is_strict and len(t['why']) < 40:
                warns.append((slug, 'talents.why.short', '%d %d' % (t['level'], len(t['why']))))
            if is_strict and len(t['swap_when']) < 20:
                warns.append((slug, 'talents.swap.short', '%d %d' % (t['level'], len(t['swap_when']))))

        if any((not isinstance(x, str)) or not x.strip() for x in plan['pending']):
            errors.append((slug, 'pending.empty', ''))

    return {
        'checked': strict_n + len(legacy),
        'strict_convention': strict_n,
        'legacy_convention': len(legacy),
        'legacy_heroes': legacy,
        'data_gaps': [{'hero': a, 'skill': b} for a, b in gaps],
        'errors': [{'hero': a, 'check': b, 'detail': c} for a, b, c in errors],
        'warnings': [{'hero': a, 'check': b, 'detail': c} for a, b, c in warns],
        'counts': {'heroes': len(hb['heroes']), 'plans': strict_n + len(legacy)},
    }


def selftest():
    """临时目录内验证 write_report() 的 0/1/2 返回码与诊断口径，不读真实数据、不写真实报告。"""
    import contextlib
    import io
    import tempfile

    results = []
    emitted = []

    def record(name, ok):
        results.append((name, ok))
        line = 'audit_skill_plans: selftest %s %s' % ('PASS' if ok else 'FAIL', name)
        emitted.append(line)
        print(line)

    def capture(report, path=None, reader=None, label=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = write_report(report, path=path, reader=reader, label=label)
        return rc, buf.getvalue()

    sample = {'checked': 126, 'strict_convention': 121, 'legacy_convention': 5,
              'data_gaps': [], 'errors': [], 'warnings': [], 'counts': {'heroes': 127}}
    with tempfile.TemporaryDirectory() as td:
        good = os.path.join(td, 'spa.json')
        rc, out = capture(sample, path=good)
        raw = open(good, encoding='utf-8').read()
        bad_dir = os.path.join(td, 'missing-dir', 'spa.json')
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
                            reader=lambda _p: json.dumps({'checked': 125}))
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

        nested = os.path.join(td, 'nested.json')
        nested_sample = {'legacy_heroes': ['beastmaster', 'claw'],
                         'data_gaps': [{'hero': 'beastmaster', 'skill': 'x'}],
                         'errors': [{'hero': 'a', 'check': 'keys', 'detail': '[]'}],
                         'counts': {'heroes': 127, 'plans': 126}}
        rc6, out6 = capture(nested_sample, path=nested)
        record('write-report-nested-report-roundtrips-as-json-object',
               rc6 == 0 and out6 == ''
               and json.loads(open(nested, encoding='utf-8').read())
               == json.loads(json.dumps(nested_sample, ensure_ascii=False)))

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
        sibling_probe = 'sibling ' + sibling + '/spa.json ok'
        child_probe = 'child ' + os.path.join(td, 'sub', 'spa.json')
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
        hb_fix = {'heroes': {'h_fixture': {'skill_plan': {'status': 'ok'}}}}
        buf_br = io.StringIO()
        with contextlib.redirect_stdout(buf_br):
            rep_br = build_report(hb=hb_fix, ab={}, ta={}, hbase={})
        record('build-report-shapes-report-without-printing-or-writing',
               buf_br.getvalue() == ''
               and rep_br == {
                   'checked': 0, 'strict_convention': 0, 'legacy_convention': 0,
                   'legacy_heroes': [], 'data_gaps': [],
                   'errors': [{'hero': 'h_fixture', 'check': 'keys', 'detail': "['status']"}],
                   'warnings': [], 'counts': {'heroes': 1, 'plans': 0},
               })
        rendered = "\n".join(emitted + ['audit_skill_plans: selftest 12/12 passed', 'report -> ' + REPORT_REL])
        td_line = 'audit_skill_plans: selftest PASS fake-case at ' + os.path.join(td, 'x.json')
        root_line = 'audit_skill_plans: selftest PASS fake-case at ' + os.path.join(ROOT, 'README.md')
        record('selftest-output-omits-repo-root-and-temp-abs-path',
               _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == []
               and not os.path.isabs(REPORT_REL)
               and _path_leaks(rendered + '\n' + td_line, (ROOT, td, os.path.abspath(td))) == [td]
               and _path_leaks(rendered + '\n' + root_line, (ROOT, td, os.path.abspath(td))) == [ROOT]
               and all(ln.startswith('audit_skill_plans: selftest ') for ln in emitted))
        record('output-hygiene-guard-turns-red-on-injected-rendered-needle-order',
               _path_leaks(rendered + '\n' + td_line + '\n' + root_line,
                           (ROOT, td, os.path.abspath(td))) == [ROOT, td]
               and _path_leaks(rendered + '\n' + td_line + '\n' + root_line,
                               (td, ROOT, os.path.abspath(td))) == [td, ROOT]
               and _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == [])
        # 第515轮：三类写报告失败输出只做空表断言，补一条沿真实失败诊断通道拼接注入行的正向探针。
        fail_channel = '\n'.join([out2, out3, out4, out5, out_x])
        injected_report_line = ('audit_skill_plans: 写后校验读取失败：%s (PermissionError: denied %s)'
                                % (REPORT_REL, os.path.join(td, 'x.json')))
        injected_root_line = ('audit_skill_plans: 写后校验不一致：%s (at %s)'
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
    print('audit_skill_plans: selftest %d/%d passed'
          % (len(results) - fails, len(results)))
    return 0 if fails == 0 else 1


def main():
    if '--selftest' in sys.argv:
        return selftest()
    report = build_report()
    print('checked %d plans (strict %d / legacy %d): %d errors, %d warnings, %d data gaps'
          % (report['checked'], report['strict_convention'], report['legacy_convention'],
             len(report['errors']), len(report['warnings']), len(report['data_gaps'])))
    for e in report['errors'][:40]:
        print('  ERR', e['hero'], e['check'], e['detail'])
    for w in report['warnings'][:20]:
        print('  WARN', w['hero'], w['check'], w['detail'])

    wrc = 0
    if '--write-report' in sys.argv:
        wrc = write_report(report)
        if wrc == 0:
            print('report ->', REPORT_REL)
    return wrc if wrc else (1 if report['errors'] else 0)


if __name__ == '__main__':
    sys.exit(main())
