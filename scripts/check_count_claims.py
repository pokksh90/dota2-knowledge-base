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

第 456 轮再扩：清单名之外的「全局计数」也纳入——N 条定理/推理（inferences）、N 条公理/底层机制
与 rules N 条（rules）、N 条对位/克制/counter（matchups）、N 条装备（items）、N 套通用模板
（builds）、N 套英雄专属（hero_builds），并新增两处数据源 meta：matchups.mechanism_note 与
items.source_note。口径补四条：
  - 这些计数的「主人」由名词本身唯一决定（FIXED_OWNER），不经板块名回溯，因此不会 UNRESOLVED
  - 操作词（同步/复核/改写/回填…）把 N 变成「被动过的子集」而不是总数：前缀 10 字内或后文 16 字内
    出现操作词/理由（如「10 条 counter/countered_by 理由改写为…」「复核 10 件装备」）算 skipped_op
  - 「（+2 条定理）」没有中文增量动词，只有加号：数字前一个字符是 +／＋ 也算增量
  - 轮次头与时刻标记认阿拉伯数字也认中文数字（第432轮 / 第一百八十一轮），否则 mechanism_note
    里用中文数字写的轮次段继承不到日期，整段会被当成活口径
不进扫描：「N 个英雄」「N 件」「127 套」这类不带清单名词的裸数（按值反查会误认），以及
「N 个英雄」——它常是子集（「14 个英雄只有 4 条边」「3 个英雄的情境位」），不是人口总数。

第 457 轮再改两处：
  - 新增一族带数据源的回溯计数：「N 条数据缺口」→ data/skill_plan_audit.json 的 data_gaps 条数（主人固定为 data_gaps）。
    「N 条断言」这类审计器自述仍不扫：脚本里没有可枚举的断言清单，「审计器新增 12 条断言」
    是增量（DELTA 词「新增」已拦），纳进来只会把不可复算的增量当主张。
  - 抽出 build_report() 供 scripts/quality_audit.py 直接 import 调用（同一份实现，不复制正则）：
    审计报告里恒有一条 count_claims 汇总 info；UNTAGGED / UNRESOLVED 非空时逐条升为 warn。

第 496 轮：给 --write-report 增加 write_report(report, path=None, reader=None, label=None)：
写入 JSON 与结尾换行后重新读取文本、json.loads 解析并先把内存报告规范化为 JSON 形状再逐值比较；
成功 0，写后读取异常、解析失败或对象不一致返回 1（保留已写文件），写入本身 OSError 返回 2
（不自动创建目录）；诊断只用稳定相对标签 data/count_claim_report.json 与异常类型名。main() 先判
--selftest 返回（不读数据、不写报告），普通模式仍恒 0，--write-report 的非零校验码覆盖 0。
selftest() 在临时目录跑五条用例：回读成功与坏目录写入返 2、注入 reader 抛 PermissionError 返 1
且文件完整、注入改值返 1、坏 JSON 返 1、OrderedDict 与列表嵌套按 JSON 形状回读成功。

第 498 轮：自检里的路径卫生断言从 `td not in out` 的朴素子串判断改为本脚本 _path_leaks(text, paths)
的路径词边界口径（与 quality_audit._path_leaks 第 497 轮一致：针后遇字母/数字/下划线/连字符/点/反斜杠
视为更长名字跳过，斜杠与分隔符/结尾命中；针前遇路径名字符跳过），并新增一条正负用例：同名前缀
兄弟目录与嵌在更长路径尾部的同名片段不命中，子路径与带分隔符的精确路径仍命中；自检五条→六条。

用法：python3 scripts/check_count_claims.py [--all] [--write-report]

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

第 515 轮：三类写报告失败与实际 write_report() 输出此前只做空表断言，补一条 write-report-failure-channel-turns-red-on-injected-report-line 用例：
把 out2/out3/out4/out5/out_x 合并成真实失败诊断通道，先断言干净通道对三针为空表，再按同前缀拼接含 REPORT_REL 与临时目录/仓库根的失败诊断注入行，
断言单针命中 [td]/[ROOT] 且双针按传入针序返回 [ROOT, td] 或 [td, ROOT]；自检十条→十一条。
"""
import json
import os
import re
import sys
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORT_REL = 'data/count_claim_report.json'

# 自指条目：数自己所在清单的那一条（见定理 a-count-inside-the-entry-it-counts-is-off-by-one-forever）
SELF_INDEX = {'teamfight.checks': 1, 'support_vision.checks': 1}

CLAIM = re.compile(r'(?<![第补加增减删])(\d+)\s*条\s*(判定类\s*)?(checks|principles|branches|combos|objectives|timings)')
CLAIM2 = re.compile(r'(?<![第补加增减删])(?<![\w.])(checks|principles|branches|combos|objectives|timings)\s*(?:现为|现有|共|有|原为|初为|为)?\s*(\d+)\s*(?:条|套)')
CLAIM_SUIT_AFTER = re.compile(r'(?<![第补加增减删])(\d+)\s*套\s*combos')
CLAIM_SUIT_BEFORE = re.compile(r'combos\s*(?:共|有)?\s*(\d+)\s*套')
BLOCK_TOKEN = re.compile(r'(decisions|teamfight|support_vision|laning|draft|objectives|timings)')
STAMP = re.compile(r'第\s*(?:\d+|[一二三四五六七八九十百零两]+)\s*轮(?!起)|第[一二三四五六七八九十]+批')
ROUND_HEAD = re.compile(r'第\s*(?:\d+|[一二三四五六七八九十百零两]+)\s*轮(?!起)')
NAME_STAMP = re.compile(r'第\s*\d+\s*轮|当时')
DELTA = re.compile(r'(补充|新增|新补|追加|补|加|增|添|删|减)\s*$')
BLOCKS = ('laning', 'teamfight', 'support_vision', 'draft', 'decisions')
# 第456轮：名词即主人（全局计数），不需要板块名回溯
FIXED_OWNER = {'inferences': 'inferences', 'rules': 'rules', 'matchups': 'matchups',
               'items': 'items', 'builds': 'builds', 'hero_builds': 'hero_builds',
               'data_gaps': 'data_gaps'}
FAMILY_B = (
    ('inferences', re.compile(r'(\d+)\s*条\s*(?:定理|推理)')),
    ('inferences', re.compile(r'(\d+)\s*条\s*可回溯推导')),
    ('rules', re.compile(r'(\d+)\s*条\s*(?:公理|底层机制)')),
    ('rules', re.compile(r'(?<![\w.])rules\s*(?:仍为|仍|现为|为|共|有)?\s*(\d+)\s*条')),
    ('matchups', re.compile(r'(\d+)\s*条\s*(?:英雄\s*)?(?:counter|克制|对位)')),
    ('items', re.compile(r'(\d+)\s*(?:条|件)\s*装备')),
    ('builds', re.compile(r'(\d+)\s*套\s*通用(?:模板|出装)')),
    ('hero_builds', re.compile(r'(\d+)\s*套\s*(?:英雄专属|英雄出装)')),
    ('data_gaps', re.compile(r'(\d+)\s*条\s*数据缺口')),
)
OPS = re.compile(r'(同步|复核|核对|回填|扫描|抽检|比对|复查|改写|修正|更新)\s*(?:了)?\s*$')
OP_AFTER = re.compile(r'(countered_by|理由|reason|改写|已改|改成|改为)')


def load(name):
    with open(os.path.join(ROOT, 'data', name), encoding='utf-8') as f:
        return json.load(f)


def load_extra():
    mu = load('matchups.json')
    it = load('items.json')
    hb = load('hero_builds.json')
    with open(os.path.join(ROOT, 'data', 'rules.json'), encoding='utf-8') as f:
        rules = json.load(f)
    with open(os.path.join(ROOT, 'data', 'skill_plan_audit.json'), encoding='utf-8') as f:
        spa = json.load(f)
    return mu, it, hb, rules, spa


def actual_counts(t, inf, ex):
    mu, it, hb, rules, spa = ex
    a = OrderedDict()
    for block in BLOCKS:
        for key, v in t[block].items():
            if isinstance(v, list) and key in ('checks', 'principles', 'branches', 'combos'):
                a['%s.%s' % (block, key)] = len(v)
    a['objectives'] = len(t['objectives'])
    a['timings'] = len(t['timings'])
    a['inferences'] = len(inf['inferences'])
    a['rules'] = len(rules['principles'])
    a['matchups'] = len(mu['matchups'])
    a['items'] = len(it['items'])
    a['builds'] = len(it['builds'])
    a['hero_builds'] = len(hb['heroes'])
    a['data_gaps'] = len(spa.get('data_gaps') or [])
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
    if kind in FIXED_OWNER:
        return FIXED_OWNER[kind]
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


def collect_sources(t, inf, ix, readme_text, ex):
    """返回 [(源名, 路径, 字符串, 是否段落头规则)]。"""
    mu, it, hb, rules, _spa = ex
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
    items.append(('matchups', 'meta.mechanism_note', mu['meta']['mechanism_note'], True))
    items.append(('items', 'meta.source_note', it['meta']['source_note'], True))
    return items


def build_report():
    """算出计数主张报告（dict）与主张明细（list），不写盘、不打印；供 main 与 quality_audit 共用。"""
    t = load('tactics.json')
    inf = load('inference.json')
    with open(os.path.join(ROOT, 'index.json'), encoding='utf-8') as f:
        ix = json.load(f)
    with open(os.path.join(ROOT, 'README.md'), encoding='utf-8') as f:
        readme_text = f.read()
    ex = load_extra()
    a = actual_counts(t, inf, ex)

    claims = []
    unresolved = []
    by_source = OrderedDict((k, 0) for k in ('tactics', 'inference', 'index', 'readme', 'matchups', 'items'))
    skipped_quoted = 0
    skipped_delta = 0
    skipped_op = 0
    name_claims = []
    for name, path, s, head_rule in collect_sources(t, inf, ix, readme_text, ex):
        found = []
        for m in CLAIM.finditer(s):
            found.append((m.start(), m.end(), m.group(0), int(m.group(1)), bool(m.group(2)), m.group(3)))
        for m in CLAIM_SUIT_AFTER.finditer(s):
            found.append((m.start(), m.end(), m.group(0), int(m.group(1)), False, 'combos'))
        for m in CLAIM_SUIT_BEFORE.finditer(s):
            if any(abs(m.start() - f[0]) < 12 for f in found):
                continue
            found.append((m.start(), m.end(), m.group(0), int(m.group(1)), False, 'combos'))
        for kind, rx in FAMILY_B:
            for m in rx.finditer(s):
                found.append((m.start(), m.end(), m.group(0), int(m.group(1)), False, kind))
        for m in CLAIM2.finditer(s):
            if any(f[0] <= m.start() < f[1] or m.start() <= f[0] < m.end() for f in found):
                continue
            found.append((m.start(), m.end(), m.group(0), int(m.group(2)), '判定类' in s[max(0, m.start() - 12):m.start()], m.group(1)))
        for pos, end, text, n, scoped, kind in sorted(found):
            if quoted(s, pos):
                skipped_quoted += 1
                continue
            # 增量词与数字可以隔着空格：「新增 8 条 checks」「补 2 条 timings」不是总数
            pre10 = s[max(0, pos - 10):pos]
            if DELTA.search(pre10) or (pos > 0 and s[pos - 1] in '+＋'):
                skipped_delta += 1
                continue
            if kind in FIXED_OWNER and (OPS.search(pre10) or OP_AFTER.search(s[end:end + 16])):
                skipped_op += 1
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
    report = {'actual': a, 'claim_count': len(claims), 'skipped_quoted': skipped_quoted, 'skipped_delta': skipped_delta, 'skipped_op': skipped_op,
              'claims_by_source': by_source, 'counts': counts,
              'untagged': [c for c in claims if c['status'] == 'UNTAGGED'],
              'unresolved': [list(u) for u in unresolved],
              'name_claims': name_claims}
    return report, claims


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
    path = path or os.path.join(ROOT, 'data', 'count_claim_report.json')
    label = label or REPORT_REL
    base = os.path.dirname(os.path.abspath(path))
    try:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write('\n')
    except OSError as e:
        print('check_count_claims: 写报告失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 2
    if reader is None:
        def reader(p):
            with open(p, encoding='utf-8') as f:
                return f.read()
    try:
        raw = reader(path)
    except Exception as e:  # noqa: BLE001
        print('check_count_claims: 写后校验读取失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    try:
        reread = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print('check_count_claims: 写后校验解析失败：%s (%s: %s)' % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    expected = json.loads(json.dumps(report, ensure_ascii=False))
    if reread != expected:
        print('check_count_claims: 写后校验不一致：%s' % label)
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
    """临时目录内验证 write_report() 的 0/1/2 返回码与诊断口径，不读真实数据、不写真实报告。"""
    import contextlib
    import io
    import tempfile

    results = []
    emitted = []

    def record(name, ok):
        results.append((name, ok))
        line = 'check_count_claims: selftest %s %s' % ('PASS' if ok else 'FAIL', name)
        emitted.append(line)
        print(line)

    def capture(report, path=None, reader=None, label=None):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = write_report(report, path=path, reader=reader, label=label)
        return rc, buf.getvalue()

    sample = {'claim_count': 1, 'counts': {'OK': 1, 'SNAPSHOT': 0, 'UNTAGGED': 0},
              'untagged': [], 'unresolved': []}
    with tempfile.TemporaryDirectory() as td:
        good = os.path.join(td, 'cc.json')
        rc, out = capture(sample, path=good)
        raw = open(good, encoding='utf-8').read()
        bad_dir = os.path.join(td, 'missing-dir', 'cc.json')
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
                            reader=lambda _p: json.dumps({'claim_count': 2}))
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

        ordered = os.path.join(td, 'ordered.json')
        ordered_sample = OrderedDict([
            ('actual', OrderedDict([('inferences', 688), ('counts', OrderedDict([('OK', 129)]))])),
            ('claims_by_source', OrderedDict([('tactics', 46), ('readme', 67)])),
            ('unresolved', [['readme', 'README.md', 'x', 1]]),
        ])
        rc6, out6 = capture(ordered_sample, path=ordered)
        record('write-report-ordered-mapping-report-roundtrips-as-json-object',
               rc6 == 0 and out6 == ''
               and json.loads(open(ordered, encoding='utf-8').read())
               == json.loads(json.dumps(ordered_sample, ensure_ascii=False)))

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
        sibling_probe = 'sibling ' + sibling + '/cc.json ok'
        child_probe = 'child ' + os.path.join(td, 'sub', 'cc.json')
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
        rendered = "\n".join(emitted + ['check_count_claims: selftest 11/11 passed'])
        td_line = 'check_count_claims: selftest PASS fake-case at ' + os.path.join(td, 'x.json')
        root_line = 'check_count_claims: selftest PASS fake-case at ' + os.path.join(ROOT, 'README.md')
        record('selftest-output-omits-repo-root-and-temp-abs-path',
               _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == []
               and _path_leaks(rendered + '\n' + td_line, (ROOT, td, os.path.abspath(td))) == [td]
               and _path_leaks(rendered + '\n' + root_line, (ROOT, td, os.path.abspath(td))) == [ROOT]
               and all(ln.startswith('check_count_claims: selftest ') for ln in emitted))
        record('output-hygiene-guard-turns-red-on-injected-rendered-needle-order',
               _path_leaks(rendered + '\n' + td_line + '\n' + root_line,
                           (ROOT, td, os.path.abspath(td))) == [ROOT, td]
               and _path_leaks(rendered + '\n' + td_line + '\n' + root_line,
                               (td, ROOT, os.path.abspath(td))) == [td, ROOT]
               and _path_leaks(rendered, (ROOT, td, os.path.abspath(td))) == [])
        # 第515轮：三类写报告失败输出只做空表断言，补一条沿真实失败诊断通道拼接注入行的正向探针。
        fail_channel = '\n'.join([out2, out3, out4, out5, out_x])
        injected_report_line = ('check_count_claims: 写后校验读取失败：%s (PermissionError: denied %s)'
                                % (REPORT_REL, os.path.join(td, 'x.json')))
        injected_root_line = ('check_count_claims: 写后校验不一致：%s (at %s)'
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
    print('check_count_claims: selftest %d/%d passed'
          % (len(results) - fails, len(results)))
    return 0 if fails == 0 else 1


def main():
    if '--selftest' in sys.argv:
        return selftest()
    report, claims = build_report()
    counts = report['counts']
    by_source = report['claims_by_source']
    skipped_quoted = report['skipped_quoted']
    skipped_delta = report['skipped_delta']
    skipped_op = report['skipped_op']
    name_claims = report['name_claims']
    unresolved = report['unresolved']
    lengths = (len(claims), counts['OK'], counts['SNAPSHOT'], counts['UNTAGGED'], len(unresolved), skipped_quoted, skipped_delta, skipped_op, len(name_claims))
    wrc = 0
    if '--write-report' in sys.argv:
        wrc = write_report(report)
    if '--all' in sys.argv:
        for c in claims:
            print(c['status'], c['file'], c['path'], '|', c['claim'], '→', c['owner'], c['actual'])
    for c in report['untagged']:
        print('UNTAGGED', c['file'], c['path'], '|', c['claim'], '→ 现', c['actual'], '::', c['context'])
    for u in unresolved:
        print('UNRESOLVED', u[0], u[1], '|', u[2])
    print('claims %d: OK %d / SNAPSHOT %d / UNTAGGED %d / UNRESOLVED %d (quoted skipped %d, delta skipped %d, op skipped %d, name claims %d)' % lengths)
    print('by source: ' + ', '.join('%s %d' % (k, v) for k, v in by_source.items()))
    return wrc if wrc else 0


if __name__ == '__main__':
    sys.exit(main())
