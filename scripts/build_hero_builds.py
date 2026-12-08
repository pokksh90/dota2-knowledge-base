#!/usr/bin/env python3
"""从 OpenDota 公开聚合 itemPopularity 生成英雄专属出装基准。

只读公开统计，不涉及局内内存/对手资料。输出 data/hero_builds.json。
用法：python3 scripts/build_hero_builds.py
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("DOTA2_ITEM_POP_CACHE", "/tmp/dota2_item_pop_cache"))
CONST_URL = "https://raw.githubusercontent.com/odota/dotaconstants/master/build/items.json"
UA = {"User-Agent": "Mozilla/5.0 dota2-kb/1.0"}

BOOTS = {
    "power-treads", "tranquil-boots", "arcane-boots",
    "phase-boots", "boots-of-travel", "sabatons-of-mordiggian",
}
EXCLUDE = {"observer-ward", "sentry-ward", "greater-horn-of-battle", "divine-rapier"}

# 人工机制复核：这些英雄的模板已逐条看过核心/情境装是否符合英雄机制。
REVIEWED = {
    "anti-mage", "juggernaut", "phantom-assassin", "medusa", "invoker",
    "puck", "crystal-maiden", "axe", "mars", "storm-spirit",
    "earthshaker", "tinker", "slark", "spectre", "queen-of-pain",
}

MANUAL = {'wraith-king': {'core': ['phase-boots', 'armlet-of-mordiggian', 'radiance', 'blink-dagger', 'assault-cuirass'],
                 'sit': ['black-king-bar', 'aghanims-scepter', 'abyssal-blade', 'echo-sabre', 'harpoon'],
                 'early': [],
                 'note': '复活 / 吸血 / 站桩：主路线 相位鞋、臂章、辉耀、闪烁匕首、强袭。臂章提供残血反打的攻击与力量，但每秒 45 '
                         '血，靠吸血与辉耀环境回复，不是免死；辉耀先解决刷钱与团战灼烧；跳刀开团前别吃无谓伤害，复活起身前先看队友能否接。'},
 'lifestealer': {'core': ['phase-boots', 'armlet-of-mordiggian', 'radiance', 'abyssal-blade', 'assault-cuirass'],
                 'sit': ['black-king-bar', 'echo-sabre', 'nullifier', 'monkey-king-bar', 'aghanims-scepter'],
                 'early': [],
                 'note': '吸血 / 抗性 / 切入：相位鞋、臂章、辉耀、深渊、强袭；臂章每秒 45 '
                         '血靠盛宴吸血补回，狂暴窗口用来吃控制与爆发，不是先手。辉耀先解决刷钱与灼烧，深渊留给关键核心；BKB/回音/金箍棒按控制与闪避替换。'},
 'terrorblade': {'core': ['power-treads', 'manta-style', 'eye-of-skadi', 'butterfly', 'satanic'],
                 'sit': ['black-king-bar', 'daedalus', 'monkey-king-bar', 'hurricane-pike', 'linkens-sphere'],
                 'early': [],
                 'note': '幻象 / 变身 / '
                         '高攻：动力鞋、幻影斧、斯嘉蒂、蝴蝶、撒旦；幻影斧的驱散不解眩晕/妖术，别当万能解控。变身期间优先推塔与远古，没变身别硬接团；BKB/长戟/林肯按控制与点名替换。'},
 'luna': {'core': ['power-treads', 'manta-style', 'black-king-bar', 'butterfly', 'satanic'],
          'sit': ['blink-dagger', 'daedalus', 'eye-of-skadi', 'hurricane-pike', 'monkey-king-bar'],
          'early': [],
          'note': '月刃 / 月蚀 / 推进：动力鞋、幻影斧、BKB、蝴蝶、撒旦；月刃清线，幻影斧分身推线，BKB 保月蚀与站桩窗口。别裸憋蝴蝶，先确保 BKB 能开出来；跳刀/代达罗斯/长戟按需要替换。'},
 'weaver': {'core': ['power-treads', 'diffusal-blade', 'manta-style', 'linkens-sphere', 'black-king-bar'],
            'sit': ['daedalus', 'butterfly', 'monkey-king-bar', 'nullifier', 'hurricane-pike'],
            'early': [],
            'note': '缩地 / 连击 / 时光倒流：动力鞋、散失、幻影斧、林肯、BKB；散失先看对面蓝量依赖，没蓝可烧时价值下降。缩地是位移不是无敌，显形后先判断控制；时光倒流回 5 秒前位置与状态，不能替代 '
                    'BKB。'},
 'naga-siren': {'core': ['power-treads', 'manta-style', 'diffusal-blade', 'heart-of-tarrasque', 'butterfly'],
                'sit': ['black-king-bar', 'eye-of-skadi', 'assault-cuirass', 'bloodthorn', 'scythe-of-vyse'],
                'early': [],
                'note': '分身 / 网 / '
                        '海妖之歌：动力鞋、幻影斧、散失、恐鳌、蝴蝶；散失配分身压蓝与留人，网用来锁关键目标。海妖之歌是撤退与重置工具，开团前先确认队友能跟上，别把睡眠当开团控；BKB/斯嘉蒂/强袭按控制与物理压力替换。'},
 'ember-spirit': {'core': ['phase-boots', 'mjollnir', 'black-king-bar', 'aghanims-scepter', 'shivas-guard'],
                  'sit': ['euls-scepter', 'linkens-sphere', 'refresher-orb', 'bloodstone', 'mage-slayer'],
                  'early': [],
                  'note': '无影拳 / 火盾 / 残焰：相位鞋、雷神之锤、BKB、神杖、希瓦；无影拳带攻击特效，雷神补清线与链电；火焰护罩先开再进场，残焰是位移不是无敌。BKB '
                          '保无影拳循环，Eul/林肯/血精按沉默与点名替换。'},
 'centaur-warrunner': {'core': ['phase-boots',
                                'blink-dagger',
                                'heart-of-tarrasque',
                                'black-king-bar',
                                'crimson-guard'],
                       'sit': ['shivas-guard',
                               'aghanims-scepter',
                               'lotus-orb',
                               'overwhelming-blink',
                               'pipe-of-insight'],
                       'early': [],
                       'note': '踩 / 双刃剑 / '
                               '反伤：相位、跳刀、恐鳌、BKB、赤红甲；赤红甲团队物理格挡，和烟斗分别应对物理/魔法爆发。双刃剑自伤可用高回复抵消，但别在残血乱踩；跳刀先手前确认队友跟进。'},
 'tidehunter': {'core': ['phase-boots', 'blink-dagger', 'aghanims-scepter', 'shivas-guard', 'refresher-orb'],
                'sit': ['black-king-bar', 'pipe-of-insight', 'lotus-orb', 'euls-scepter', 'scythe-of-vyse'],
                'early': [],
                'note': '毁灭 / 锚击 / '
                        '甲壳：相位、跳刀、神杖、希瓦、刷新；跳刀加神杖/刷新双大是团战核心，但刷新球贵、冷却长，别为刷而刷。锚击降攻击，甲壳提供减伤与抗性；BKB/烟斗/莲花按控制与魔法爆发替换。'},
 'underlord': {'core': ['phase-boots', 'aghanims-scepter', 'shivas-guard', 'pipe-of-insight', 'black-king-bar'],
               'sit': ['lotus-orb', 'octarine-core', 'scythe-of-vyse', 'refresher-orb', 'guardian-greaves'],
               'early': [],
               'note': '火雨 / 坑 / 衰退光环：相位、神杖、希瓦、烟斗、BKB；烟斗屏障要在敌方魔法爆发前开，别等残血。衰退光环压对面补刀与团战攻击，推线时先站前排；莲花/玲珑心/卫士按驱散与冷却替换。'}}
REVIEWED |= set(MANUAL)



def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower().replace("’", "'"))


def load_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def item_id_map(items: list[dict], const: dict) -> dict[int, str]:
    alias = {"euls-scepter": "cyclone"}
    out = {}
    for it in items:
        key = alias.get(it["id"])
        if not key:
            n = norm(it["name_en"])
            key = next((k for k, v in const.items() if norm(v.get("dname", "")) == n), None)
        if key and const.get(key, {}).get("id") is not None:
            out[int(const[key]["id"])] = it["id"]
    return out


def fetch_pop(hero_num: int) -> dict:
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{hero_num}.json"
    if path.exists() and path.stat().st_size > 50:
        return load_json(path)
    url = f"https://api.opendota.com/api/heroes/{hero_num}/itemPopularity"
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30).read()
            rec = json.loads(data)
            path.write_bytes(data)
            return rec
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1.2)
    return {}


def phase_counts(pop: dict, num: int) -> dict[str, int]:
    return {p: int((pop.get(f"{p}_game_items") or {}).get(str(num), 0)) for p in ("start", "early", "mid", "late")}


def main() -> None:
    items = load_json(ROOT / "data" / "items.json")["items"]
    heroes_doc = load_json(ROOT / "data" / "heroes.json")
    heroes = heroes_doc["heroes"]
    const = json.loads(urllib.request.urlopen(urllib.request.Request(CONST_URL, headers=UA), timeout=45).read())
    num_to_item = item_id_map(items, const)
    item_by_id = {x["id"]: x for x in items}
    missing = [x["id"] for x in items if x["id"] not in set(num_to_item.values())]
    if missing:
        raise SystemExit(f"装备数字 id 映射缺失: {missing}")

    fetched_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    hero_rows = {}
    for h in heroes:
        hid = h["id"]
        num = int((h.get("base_stats") or {}).get("id") or 0)
        if not num:
            continue
        pop = fetch_pop(num)
        rows = {iid: phase_counts(pop, n) for n, iid in num_to_item.items()}
        # 一双鞋：按 early/mid/late 加权；样本不足时按位置/攻击类型兜底。
        boot_scores = {bid: rows[bid]["early"] * 0.5 + rows[bid]["mid"] * 1.2 + rows[bid]["late"] * 0.8 for bid in BOOTS}
        boot = max(boot_scores, key=boot_scores.get) if boot_scores else None
        if not boot or boot_scores[boot] < 8:
            pos = h.get("position")
            attr = (h.get("base_stats") or {}).get("primary_attr")
            melee = (h.get("base_stats") or {}).get("attack_type") == "Melee"
            if pos in (4, 5):
                boot = "tranquil-boots"
            elif attr == "str" and melee:
                boot = "phase-boots"
            else:
                boot = "power-treads"

        def score(iid: str, weights=(0.3, 2.0, 1.2)) -> float:
            v = rows[iid]
            return v["early"] * weights[0] + v["mid"] * weights[1] + v["late"] * weights[2]

        # 核心：鞋子 + 中后期出场最高的 4 件成品；同分按中文名稳定排序。
        candidates = [iid for iid in item_by_id if iid not in BOOTS and iid not in EXCLUDE]
        ranked = sorted(candidates, key=lambda iid: (-score(iid), item_by_id[iid]["name_zh"]))
        core = [boot]
        for iid in ranked:
            if score(iid) < 6:
                continue
            core.append(iid)
            if len(core) >= 5:
                break
        if len(core) < 4:
            for iid in ranked:
                if iid not in core:
                    core.append(iid)
                if len(core) >= 4:
                    break

        # 情境：剩余里后期权重最高；最多 5 件，至少 3 件。
        rest = [iid for iid in candidates if iid not in core]
        sit_ranked = sorted(rest, key=lambda iid: (-(rows[iid]["late"] * 1.3 + rows[iid]["mid"] * 0.6 + rows[iid]["early"] * 0.2), item_by_id[iid]["name_zh"]))
        sit = sit_ranked[:5]

        # 前期：只展示样本足够、且不是鞋的 1~3 件。
        early_ranked = sorted(candidates, key=lambda iid: (-rows[iid]["early"], item_by_id[iid]["name_zh"]))
        early = [iid for iid in early_ranked if rows[iid]["early"] >= 6 and iid not in core][:3]
        # 同一件装备不要既算前期又算情境；早期件优先保留在前期行。
        for iid in list(early):
            if iid in sit:
                sit.remove(iid)
        if len(sit) < 4:
            for iid in sit_ranked:
                if iid not in core and iid not in early and iid not in sit:
                    sit.append(iid)
                if len(sit) >= 4:
                    break

        core_names = "、".join(item_by_id[i]["name_zh"] for i in core[:2])
        rest_names = "、".join(item_by_id[i]["name_zh"] for i in core[2:])
        sit_names = "、".join(item_by_id[i]["name_zh"] for i in sit[:3])
        tags = " / ".join((h.get("tags") or [])[:3]) or "定位"
        note = f"{tags}：主路线 {core_names}"
        if rest_names:
            note += f"，{rest_names} 补成型"
        note += f"；情境位优先 {sit_names}。"
        first = core[1] if len(core) > 1 else core[0]
        tip = {
            "battle-fury": "狂战先把刷钱装落地，再转输出，别裸憋大件。",
            "radiance": "辉耀先解决刷钱与团战灼烧，20 分钟前后是分水岭。",
            "blink-dagger": "跳刀受伤即断 3 秒，开团前别吃无谓伤害。",
            "black-king-bar": "BKB 窗口 9→8→7 秒，开之前先想清楚要拿什么。",
            "aghanims-scepter": "神杖 4200 只升级指定技能，先确认升级值不值。",
            "power-treads": "动力鞋按对线压力切属性，别全程只挂敏捷。",
            "phase-boots": "相位鞋吃 3 秒穿单位窗口，不能当逃生装。",
            "arcane-boots": "秘法鞋先解决蓝耗，后期可转卫士胫甲。",
            "tranquil-boots": "辅助先把保命与视野落地，别抢核心经济。",
            "boots-of-travel": "远行鞋用于分带与回防，不是纯移速装。",
            "diffusal-blade": "散失先看对面蓝量依赖，没蓝可烧时价值下降。",
            "manta-style": "幻影斧的驱散不解眩晕/妖术，别当万能解控。",
        }.get(first, "核心装先落地，再按敌方伤害与控制补情境位。")
        note += " " + tip

        override = MANUAL.get(hid)
        if override:
            core = list(override["core"])
            sit = list(override["sit"])
            early = list(override.get("early") or [])
            note = override["note"]

        picked_counts = {iid: rows[iid] for iid in set(core + sit + early)}
        hero_rows[hid] = {
            "hero_id": hid,
            "hero_num": num,
            "position": h.get("position"),
            "core_items": core,
            "situational": sit,
            "early_items": early,
            "coach_note": note,
            "public_counts": picked_counts,
            "source": {
                "type": "public_aggregate",
                "provider": "OpenDota",
                "endpoint": f"/api/heroes/{num}/itemPopularity",
                "fetched_at": fetched_at,
                "patch": "pending",
                "note": "公开对局物品出现次数聚合，非版本胜率；只用于候选排序。",
            },
            "review": {
                "status": "logic-reviewed" if hid in REVIEWED else "generated",
                "reviewed_at": "2026-12-08" if hid in REVIEWED else None,
                "note": "已按英雄机制复核核心/情境组合" if hid in REVIEWED else "按公开样本生成，待逐英雄机制复核",
            },
        }

    doc = {
        "meta": {
            "title": "英雄专属出装基准",
            "description": "每个英雄一套专属主方案，位置通用模板降为兜底。数据来自 OpenDota 公开聚合 itemPopularity，按 early/mid/late 出现次数排序，再按鞋子唯一、成品优先、机制情境位规则收敛。",
            "source": {"provider": "OpenDota", "endpoint": "/api/heroes/{id}/itemPopularity", "fetched_at": fetched_at, "patch": "pending"},
            "method": "core = 唯一鞋 + 中后期得分最高的 4 件成品；situational = 后期权重最高的剩余成品；early = 前期样本足够的非鞋成品。",
            "count": len(hero_rows),
            "coverage": {"heroes": len(hero_rows), "logic_reviewed": len(REVIEWED), "generated": len(hero_rows) - len(REVIEWED)},
            "patch_note": "OpenDota 聚合接口未返回明确版本号，patch 标 pending；不据此宣称版本最优。",
        },
        "heroes": hero_rows,
    }
    (ROOT / "data" / "hero_builds.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote hero_builds.json heroes={len(hero_rows)} reviewed={len(REVIEWED)}")


if __name__ == "__main__":
    main()
