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
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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


def main():
    hb = load('hero_builds.json')['heroes']
    ab = load('ability_base.json')['abilities']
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
                             {s: total[s] for s in total if total[s]}))

    report = {'checked_strict': checked, 'error_count': len(errors), 'errors': errors,
              'variant_count': len(variants), 'variants': variants}
    if '--write-report' in sys.argv:
        with open(os.path.join(ROOT, 'data', 'leveling_budget_report.json'), 'w', encoding='utf-8') as f:
            f.write(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    for e in errors:
        print('E', e)
    for v in variants:
        print('V', v[0], v[1])
    print('checked %d strict, errors %d, variants %d' % (checked, len(errors), len(variants)))
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
