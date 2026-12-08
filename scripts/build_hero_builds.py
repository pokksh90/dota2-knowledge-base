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
