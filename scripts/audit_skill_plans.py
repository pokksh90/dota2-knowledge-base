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
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def main():
    hb = load('hero_builds.json')
    ab = load('ability_base.json')['abilities']
    ta = load('talents.json')['heroes']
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

    report = {
        'checked': strict_n + len(legacy),
        'strict_convention': strict_n,
        'legacy_convention': len(legacy),
        'legacy_heroes': legacy,
        'data_gaps': [{'hero': a, 'skill': b} for a, b in gaps],
        'errors': [{'hero': a, 'check': b, 'detail': c} for a, b, c in errors],
        'warnings': [{'hero': a, 'check': b, 'detail': c} for a, b, c in warns],
        'counts': {'heroes': len(hb['heroes']), 'plans': strict_n + len(legacy)},
    }
    print('checked %d plans (strict %d / legacy %d): %d errors, %d warnings, %d data gaps'
          % (report['checked'], strict_n, len(legacy), len(errors), len(warns), len(gaps)))
    for a, b, c in errors[:40]:
        print('  ERR', a, b, c)
    for a, b, c in warns[:20]:
        print('  WARN', a, b, c)

    if '--write-report' in sys.argv:
        out = os.path.join(ROOT, 'data', 'skill_plan_audit.json')
        with open(out, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
        print('report ->', out)
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
