# -*- coding: utf-8 -*-
"""check_count_claims.py — 计数类快照软检查：把「N 条 checks」「N 条 principles」等与现行条数比对。

第 453 轮发现：按「第 N 条」做的条号扫描抓不到计数（计数里没有「第」），两处自指错数
（teamfight.checks 13 对 14、support_vision.checks 15 对 16）就是这样漏掉的。
本脚本是 soft check：只打 info，不判 error，恒以 0 退出，作为 quality_audit 的补充。

口径：
  - 事实来源：data/tactics.json 各板块数组长度；data/inference.json 条数
  - 认这些形状（前面紧跟「第」的条号不算）：
      N 条 (判定类 )? (checks|principles|branches|combos|objectives|timings)
      combos (共|有) N 套 / N 套 combos
  - 「判定类 checks」= 该数组长度减去自指条目（teamfight 1 条、support_vision 1 条，
    即名字里写着「第 N 条为本索引自身 / 本审计记录自身」的那条）
  - 引文（「…」／“…”里的计数）是证据不是主张，跳过（同 452 轮口径）
  - 与现行条数不一致的，按是否带时刻/批次标记（第 NNN 轮 / 第 X 批，看该处往前 200 字）分：
      SNAPSHOT  带标记 → 历史快照，写下时是对的，不算错
      UNTAGGED  不带标记 → 需人读：要么把数改成现行值，要么补「当时」「第 NNN 轮时」限定
    「第 NNN 轮起」是起点不是时刻，不算标记（正是本脚本要抓的那类活口径）
  - 归属：板块 note 与各条 note 先用路径所在板块（note 里顺手提别板块名的情况很多，
    路径不会把别人的数认成自己的）；推断类条目看前文 70 字里最近的板块名，都没有记 UNRESOLVED

用法：python3 scripts/check_count_claims.py [--all] [--write-report]
"""
import json
import os
import re
import sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 自指条目：数自己所在清单的那一条（见定理 a-count-inside-the-entry-it-counts-is-off-by-one-forever）
SELF_INDEX = {'teamfight.checks': 1, 'support_vision.checks': 1}

CLAIM = re.compile(r'(?<![第补加增减删])(\d+)\s*条\s*(判定类\s*)?(checks|principles|branches|combos|objectives|timings)')
CLAIM2 = re.compile(r'(?<![第补加增减删])(?<![\w.])(checks|principles|branches|combos|objectives|timings)\s*(?:现为|现有|共|有|原为|初为|为)?\s*(\d+)\s*(?:条|套)')
CLAIM_SUIT_AFTER = re.compile(r'(?<![第补加增减删])(\d+)\s*套\s*combos')
CLAIM_SUIT_BEFORE = re.compile(r'combos\s*(?:共|有)?\s*(\d+)\s*套')
BLOCK_TOKEN = re.compile(r'(decisions|teamfight|support_vision|laning|draft|objectives|timings)')
STAMP = re.compile(r'第\s*\d+\s*轮(?!起)|第[一二三四五六七八九十]+批')
BLOCKS = ('laning', 'teamfight', 'support_vision', 'draft', 'decisions')


def load(name):
    with open(os.path.join(ROOT, 'data', name), encoding='utf-8') as f:
        return json.load(f)


def actual_counts(t, inf):
    a = OrderedDict()
    for block in BLOCKS:
        for key, v in t[block].items():
            if isinstance(v, list) and key in ('checks', 'principles', 'branches', 'combos'):
                a['%s.%s' % (block, key)] = len(v)
    a['objectives'] = len(t['objectives'])
    a['timings'] = len(t['timings'])
    a['inferences'] = len(inf['inferences'])
    return a


def walk(o, path=''):
    if isinstance(o, str):
        yield path, o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + '.' + k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + '[' + str(i) + ']')


def quoted(s, pos):
    """pos 是否落在「…」或“…”引文里。"""
    for a, b in (('「', '」'), ('“', '”')):
        depth = 0
        for ch in s[:pos]:
            if ch == a:
                depth += 1
            elif ch == b and depth:
                depth -= 1
        if depth:
            return True
    return False


def owner_of(kind, path, before, a, after=''):
    """推清单名；推不出返回 None（不猜）。"""
    segs = [s for s in path.replace('[', '.').replace(']', '').split('.') if s]
    path_block = next((s for s in segs if s in BLOCKS), None)
    if kind == 'combos':
        return 'draft.combos'
    if kind in ('objectives', 'timings'):
        return kind
    # 1) 路径所在板块优先
    if path_block and (path_block + '.' + kind) in a:
        return path_block + '.' + kind
    # 2) 推断类条目没有路径板块：取前文 160 字里最近的板块名
    hits = list(BLOCK_TOKEN.finditer(before[-160:]))
    if hits and (hits[-1].group(1) + '.' + kind) in a:
        return hits[-1].group(1) + '.' + kind
    # 3) 后文 40 字里的板块名（「13 条 checks：teamfight.principles 第 1 条…」这种清单名写在冒号后）
    hits = list(BLOCK_TOKEN.finditer(after[:40]))
    if hits and (hits[0].group(1) + '.' + kind) in a:
        return hits[0].group(1) + '.' + kind
    # 4) 最后：整串里只出现过一个板块名才认
    toks = set(m.group(1) for m in BLOCK_TOKEN.finditer(before))
    if len(toks) == 1:
        t0 = list(toks)[0]
        if (t0 + '.' + kind) in a:
            return t0 + '.' + kind
    return None


def main():
    t = load('tactics.json')
    inf = load('inference.json')
    a = actual_counts(t, inf)

    claims = []
    unresolved = []
    skipped_quoted = 0
    for name, obj in (('tactics', t), ('inference', inf)):
        for path, s in walk(obj):
            if path.endswith('.meta') or '.meta.' in path:
                continue
            found = []
            for m in CLAIM.finditer(s):
                found.append((m.start(), m.end(), m.group(0), int(m.group(1)), bool(m.group(2)), m.group(3)))
            for m in CLAIM_SUIT_AFTER.finditer(s):
                found.append((m.start(), m.end(), m.group(0), int(m.group(1)), False, 'combos'))
            for m in CLAIM_SUIT_BEFORE.finditer(s):
                if any(abs(m.start() - f[0]) < 12 for f in found):
                    continue
                found.append((m.start(), m.end(), m.group(0), int(m.group(1)), False, 'combos'))
            for m in CLAIM2.finditer(s):
                if any(f[0] <= m.start() < f[1] or m.start() <= f[0] < m.end() for f in found):
                    continue
                # 「补 3 条」「加 5 条」是增量不是总数：前 2 字里有 补/加/增/添 就跳过
                pre = s[max(0, m.start() - 4):m.start()]
                if any(ch in pre for ch in ('补', '加', '增', '添', '删', '减')):
                    continue
                found.append((m.start(), m.end(), m.group(0), int(m.group(2)), '判定类' in s[max(0, m.start() - 12):m.start()], m.group(1)))
            for pos, end, text, n, scoped, kind in sorted(found):
                if quoted(s, pos):
                    skipped_quoted += 1
                    continue
                owner = owner_of(kind, path, s[:pos], a, s[end:end + 40])
                if owner is None and scoped and kind == 'checks':
                    # 带范围词的计数若推不出归属，看是否只有一个板块的判定类条数等于 n（不唯一就不认）
                    cands = [o for o in a if o.endswith('.checks') and a[o] - SELF_INDEX.get(o, 0) == n]
                    if len(cands) == 1:
                        owner = cands[0]
                if owner is None:
                    unresolved.append((name, path, text, n))
                    continue
                act = a[owner]
                if scoped and kind == 'checks':
                    act = act - SELF_INDEX.get(owner, 0)
                tagged = bool(STAMP.search(s[max(0, pos - 200):pos]))
                claims.append({'file': name, 'path': path, 'claim': text, 'n': n, 'scope': '判定类' if scoped else '',
                               'owner': owner, 'actual': act, 'status': 'OK' if n == act else ('SNAPSHOT' if tagged else 'UNTAGGED'),
                               'context': s[max(0, pos - 60):end + 30].replace('\n', ' ')})

    counts = OrderedDict((k, 0) for k in ('OK', 'SNAPSHOT', 'UNTAGGED'))
    for c in claims:
        counts[c['status']] += 1
    report = {'actual': a, 'claim_count': len(claims), 'skipped_quoted': skipped_quoted, 'counts': counts,
              'untagged': [c for c in claims if c['status'] == 'UNTAGGED'],
              'unresolved': [list(u) for u in unresolved]}

    if '--write-report' in sys.argv:
        with open(os.path.join(ROOT, 'data', 'count_claim_report.json'), 'w', encoding='utf-8') as f:
            f.write(json.dumps(report, indent=2, ensure_ascii=False) + '\n')
    if '--all' in sys.argv:
        for c in claims:
            print(c['status'], c['file'], c['path'], '|', c['claim'], '→', c['owner'], c['actual'])
    for c in report['untagged']:
        print('UNTAGGED', c['file'], c['path'], '|', c['claim'], '→ 现', c['actual'], '::', c['context'])
    for u in unresolved:
        print('UNRESOLVED', u[0], u[1], '|', u[2])
    print('claims %d: OK %d / SNAPSHOT %d / UNTAGGED %d / UNRESOLVED %d (quoted skipped %d)' % (
        len(claims), counts['OK'], counts['SNAPSHOT'], counts['UNTAGGED'], len(unresolved), skipped_quoted))
    return 0


if __name__ == '__main__':
    sys.exit(main())