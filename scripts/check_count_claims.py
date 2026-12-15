# -*- coding: utf-8 -*-
"""check_count_claims.py — 计数类快照软检查：把「N 条 checks」「N 条 principles」等与现行条数比对。

第 453 轮发现：按「第 N 条」做的条号扫描抓不到计数（计数里没有「第」），两处自指错数
（teamfight.checks 13 对 14、support_vision.checks 15 对 16）就是这样漏掉的。
本脚本是 soft check：只打 info，不判 error，恒以 0 退出，作为 quality_audit 的补充。

第 455 轮扩扫：范围从 tactics/inference 的数据字段扩到 index（modules[].note、
version_scope.mechanism / note）与 README.md，口径补三条：
  - 增量词与数字之间可以隔着空格（「新增 8 条 checks」「补 2 条 timings」）：
    单字符否定后行断言看不见，统一在找到主张后用 DELTA 正则回看 10 字，命中算 skipped_delta
  - 时刻窗口前 200 字不够时，对「多段文档」（README、version_scope.note、index 模块 note）
    再看所在段落起首 60 字里有没有轮次/批次标记——轮次记录段整段都是历史快照
  - name 字段单独判：name 是自己那一句，不借 200 字窗口，只有 name 自己写着
    「第 NNN 轮」或「当时」才算带时刻；只写「第X批」不算（批次是审计代号，不是时间限定）

口径：
  - 事实来源：data/tactics.json 各板块数组长度；data/inference.json 条数
  - 认这些形状（前面紧跟「第」的条号不算）：
      N 条 (判定类 )? (checks|principles|branches|combos|objectives|timings)
      combos (共|有) N 套 / N 套 combos
  - 「判定类 checks」= 该数组长度减去自指条目（teamfight 1 条、support_vision 1 条，
    即名字里写着「第 N 条为本索引自身 / 本审计记录自身」的那条）
  - 引文（「…」／“…”里的计数）是证据不是主张，跳过（同 452 轮口径）
  - 与现行条数不一致的，按是否带时刻/批次标记分：
      SNAPSHOT  带标记 → 历史快照，写下时是对的，不算错
      UNTAGGED  不带标记 → 需人读：要么把数改成现行值，要么补「当时」「第 NNN 轮时」限定
    「第 NNN 轮起」是起点不是时刻，不算标记（正是本脚本要抓的那类活口径）
  - 归属：板块 note 与各条 note 先用路径所在板块（note 里顺手提别板块名的情况很多，
    路径不会把别人的数认成自己的）；推断类条目看前文里最近的、对得上该 kind 的板块名
    （先 160 字，再放宽到 400 字），再看后文 40 字、整串唯一板块名；多段文档最后看
    整条轮次记录块里唯一对得上 kind 的板块名；都没有记 UNRESOLVED（不猜）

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
ROUND_HEAD = re.compile(r'第\s*\d+\s*轮(?!起)')
NAME_STAMP = re.compile(r'第\s*\d+\s*轮|当时')
DELTA = re.compile(r'(补充|新增|新补|追加|补|加|增|添|删|减)\s*$')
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
    # 2) 推断类条目没有路径板块：前文里最近的、对得上该 kind 的板块名
    #    （第455轮：先取前 160 字；没有再放宽到 400 字并跳过对不上 kind 的板块名——
    #     「objectives 结构簇与 14 条 principles」里 objectives.principles 不存在，要越过它）
    hits = list(BLOCK_TOKEN.finditer(before[-160:]))
    if hits and (hits[-1].group(1) + '.' + kind) in a:
        return hits[-1].group(1) + '.' + kind
    hits = list(BLOCK_TOKEN.finditer(before[-400:]))
    for h in reversed(hits):
        if (h.group(1) + '.' + kind) in a:
            return h.group(1) + '.' + kind
    # 3) 后文 40 字里的板块名（「13 条 checks：teamfight.principles 第 1 条…」这种清单名写在冒号后）
    hits = list(BLOCK_TOKEN.finditer(after[:40]))
    for h in hits:
        if (h.group(1) + '.' + kind) in a:
            return h.group(1) + '.' + kind
    # 4) 最后：整串里只出现过一个板块名才认
    toks = set(m.group(1) for m in BLOCK_TOKEN.finditer(before))
    if len(toks) == 1:
        t0 = list(toks)[0]
        if (t0 + '.' + kind) in a:
            return t0 + '.' + kind
    return None


def paragraphs(s):
    """段落边界列表 [(start, end)]，段间以 \n\n 分隔。"""
    out = []
    i = 0
    n = len(s)
    while i < n:
        j = s.find('\n\n', i)
        if j == -1:
            j = n
        out.append((i, j))
        i = j + 2
    return out


def block_of(s, pos):
    """所在「轮次记录块」的起止：往上退到以轮次/批次标记开头的段落，往下扩到下一个这样的段落前。
    返回 (start, end)。没有轮次段落头时返回所在段落本身。"""
    ps = paragraphs(s)
    k = 0
    for idx, (a0, b0) in enumerate(ps):
        if a0 <= pos < b0:
            k = idx
            break
    k0 = k
    while k0 > 0 and not ROUND_HEAD.match(s[ps[k0][0]:ps[k0][0] + 24]):
        k0 -= 1
    k1 = k
    while k1 + 1 < len(ps) and not ROUND_HEAD.match(s[ps[k1 + 1][0]:ps[k1 + 1][0] + 24]):
        k1 += 1
    return ps[k0][0], ps[k1][1]


def tagged_at(s, pos, head_rule):
    """该主张是否带时刻：前 200 字里有轮次/批次标记；
    多段文档再看所在轮次记录块（块首段以「第 NNN 轮」开头，其后无标记的续段属于同一轮，
    整块都是历史快照）。"""
    if STAMP.search(s[max(0, pos - 200):pos]):
        return True
    if head_rule:
        a0, _ = block_of(s, pos)
        if ROUND_HEAD.match(s[a0:a0 + 24]):
            return True
    return False


def collect_sources(t, inf, ix, readme_text):
    """返回 [(源名, 路径, 字符串, 是否段落头规则)]。"""
    items = []
    for name, obj in (('tactics', t), ('inference', inf)):
        for path, s in walk(obj):
            if path.endswith('.meta') or '.meta.' in path:
                continue
            items.append((name, path, s, False))
    for m in ix.get('modules', []):
        if m.get('note'):
            items.append(('index', 'modules[%s].note' % m['file'], m['note'], True))
    vs = ix['meta']['version_scope']
    items.append(('index', 'version_scope.mechanism', vs['mechanism'], False))
    items.append(('index', 'version_scope.note', vs['note'], True))
    items.append(('readme', 'README.md', readme_text, True))
    return items


def main():
    t = load('tactics.json')
    inf = load('inference.json')
    with open(os.path.join(ROOT, 'index.json'), encoding='utf-8') as f:
        ix = json.load(f)
    with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as f:
        readme_text = f.read()
    a = actual_counts(t, inf)

    claims = []
    unresolved = []
    by_source = OrderedDict((k, 0) for k in ('tactics', 'inference', 'index', 'readme'))
    skipped_quoted = 0
    skipped_delta = 0
    name_claims = []
    for name, path, s, head_rule in collect_sources(t, inf, ix, readme_text):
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
            found.append((m.start(), m.end(), m.group(0), int(m.group(2)), '判定类' in s[max(0, m.start() - 12):m.start()], m.group(1)))
        for pos, end, text, n, scoped, kind in sorted(found):
            if quoted(s, pos):
                skipped_quoted += 1
                continue
            # 增量词与数字可以隔着空格：「新增 8 条 checks」「补 2 条 timings」不是总数
            if DELTA.search(s[max(0, pos - 10):pos]):
                skipped_delta += 1
                continue
            owner = owner_of(kind, path, s[:pos], a, s[end:end + 40])
            if owner is None and scoped and kind == 'checks':
                # 带范围词的计数若推不出归属，看是否只有一个板块的判定类条数等于 n（不唯一就不认）
                cands = [o for o in a if o.endswith('.checks') and a[o] - SELF_INDEX.get(o, 0) == n]
                if len(cands) == 1:
                    owner = cands[0]
            if owner is None and head_rule:
                # 轮次记录块内：整块只对上一个板块名（对得上该 kind）才认
                a0, b0 = block_of(s, pos)
                cands = sorted(set(b for b in BLOCK_TOKEN.findall(s[a0:b0]) if (b + '.' + kind) in a))
                if len(cands) == 1:
                    owner = cands[0] + '.' + kind
            if owner is None:
                unresolved.append((name, path, text, n))
                continue
            act = a[owner]
            if scoped and kind == 'checks':
                act = act - SELF_INDEX.get(owner, 0)
            is_name = path.endswith('.name')
            if is_name:
                tagged = bool(NAME_STAMP.search(s))
            else:
                tagged = tagged_at(s, pos, head_rule)
            status = 'OK' if n == act else ('SNAPSHOT' if tagged else 'UNTAGGED')
            c = {'file': name, 'path': path, 'claim': text, 'n': n, 'scope': '判定类' if scoped else '',
                 'owner': owner, 'actual': act, 'status': status,
                 'context': s[max(0, pos - 60):end + 30].replace('\n', ' ')}
            claims.append(c)
            by_source[name] += 1
            if is_name:
                name_claims.append({'path': path, 'claim': text, 'n': n, 'owner': owner, 'actual': act, 'status': status})

    counts = OrderedDict((k, 0) for k in ('OK', 'SNAPSHOT', 'UNTAGGED'))
    for c in claims:
        counts[c['status']] += 1
    report = {'actual': a, 'claim_count': len(claims), 'skipped_quoted': skipped_quoted, 'skipped_delta': skipped_delta,
              'claims_by_source': by_source, 'counts': counts,
              'untagged': [c for c in claims if c['status'] == 'UNTAGGED'],
              'unresolved': [list(u) for u in unresolved],
              'name_claims': name_claims}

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
    print('claims %d: OK %d / SNAPSHOT %d / UNTAGGED %d / UNRESOLVED %d (quoted skipped %d, delta skipped %d, name claims %d)' % (
        len(claims), counts['OK'], counts['SNAPSHOT'], counts['UNTAGGED'], len(unresolved), skipped_quoted, skipped_delta, len(name_claims)))
    print('by source: ' + ', '.join('%s %d' % (k, v) for k, v in by_source.items()))
    return 0


if __name__ == '__main__':
    sys.exit(main())