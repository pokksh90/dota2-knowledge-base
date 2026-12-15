#!/usr/bin/env python3
"""只读 Dota2 知识库，生成单文件静态浏览站。不会写入知识库目录。

默认读取本文件上级目录（仓库根）的 data/；独立站点目录可用 DOTA2_KB_DIR 指定知识库路径。
"""
from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path

SITE_DIR = Path(__file__).resolve().parent
KB_DIR = Path(os.environ.get("DOTA2_KB_DIR", SITE_DIR.parent))


def load(name: str):
    with (KB_DIR / "data" / name).open(encoding="utf-8") as f:
        return json.load(f)


def build_payload() -> dict:
    """读 data/ 与 index.json 组装页面载荷（不写盘、不取当前时间以外的副作用）。

    第458轮：抽出为独立函数，scripts/check_page_freshness.py 直接 import 同一份实现
    对比 docs/index.html 内联的 DATA，不另抄一份 payload 结构。
    """
    index = json.load((KB_DIR / "index.json").open(encoding="utf-8"))
    heroes_doc = load("heroes.json")
    hero_base = load("hero_base.json")
    ability_doc = load("ability_base.json")
    talent_doc = load("talents.json")
    item_doc = load("items.json")
    matchup_doc = load("matchups.json")
    inference_doc = load("inference.json")
    rules_doc = load("rules.json")
    tactics = load("tactics.json")
    patch_doc = load("patch_stats.json")
    matchup_stats = load("matchup_stats.json")
    neutral_doc = load("neutral_items.json")
    hero_build_doc = load("hero_builds.json")
    quality = load("quality_report.json")

    abilities = ability_doc.get("abilities", {})
    hero_abilities = hero_base.get("heroes", {})
    talents = talent_doc.get("heroes", {})
    patch_by_id = {h["id"]: h for h in patch_doc.get("heroes", [])}

    # 数字英雄 ID -> slug，用于把公开对位样本挂到克制记录上。
    num_to_slug = {}
    for h in heroes_doc["heroes"]:
        bs = h.get("base_stats") or {}
        if bs.get("id") is not None:
            num_to_slug[int(bs["id"])] = h["id"]

    sample_by_pair = {}
    for holder_id, rec in (matchup_stats.get("heroes") or {}).items():
        try:
            holder_num = int(holder_id)
        except ValueError:
            continue
        holder_slug = num_to_slug.get(holder_num)
        if not holder_slug:
            continue
        baseline = rec.get("baseline")
        for row in rec.get("vs", []):
            if len(row) < 3:
                continue
            opp_num, games, win_rate = row[0], row[1], row[2]
            opp_slug = num_to_slug.get(int(opp_num))
            if not opp_slug:
                continue
            sample_by_pair[(holder_slug, opp_slug)] = {
                "games": games,
                "win_rate": round(float(win_rate) * 100, 1),
                "baseline": round(float(baseline) * 100, 1) if baseline is not None else None,
            }

    hero_list = []
    for h in heroes_doc["heroes"]:
        hid = h["id"]
        patch = patch_by_id.get(hid)
        hb = hero_abilities.get(hid, {})
        keys = hb.get("abilities", [])
        compact_abilities = []
        for key in keys:
            a = abilities.get(key)
            if not a:
                continue
            compact_abilities.append({
                "key": a.get("key", key),
                "name_en": a.get("name_en", key),
                "name_zh": a.get("name_zh", ""),
                "desc": a.get("desc", ""),
                "desc_zh": a.get("desc_zh", ""),
                "scepter_zh": a.get("scepter_zh", ""),
                "shard_zh": a.get("shard_zh", ""),
                "behavior": a.get("behavior", ""),
                "dmg_type": a.get("dmg_type", ""),
                "bkbpierce": a.get("bkbpierce", ""),
                "mana_cost": a.get("mana_cost"),
                "cooldown": a.get("cooldown"),
                "attrib": a.get("attrib", []),
            })
        tal = talents.get(hid, {})
        hero_list.append({
            "id": hid,
            "name_zh": h.get("name_zh", hid),
            "name_en": h.get("name_en", hid),
            "position": h.get("position"),
            "lane": h.get("lane"),
            "roles": h.get("roles", []),
            "tags": h.get("tags", []),
            "coach_note": h.get("coach_note", ""),
            "strengths": h.get("strengths", []),
            "weaknesses": h.get("weaknesses", []),
            "aliases": h.get("aliases", []),
            "base_stats": h.get("base_stats") or {},
            "patch": {
                "win_rate": patch.get("win_rate") if patch else None,
                "pick_rate": patch.get("pick_rate") if patch else None,
                "tier": patch.get("tier") if patch else None,
                "rank": patch.get("rank") if patch else None,
                "picks": patch.get("picks") if patch else None,
                "delta_vs_50": patch.get("delta_vs_50") if patch else None,
            } if patch else None,
            "abilities": compact_abilities,
            "talents": tal.get("levels", []),
        })

    matchups = []
    for m in matchup_doc["matchups"]:
        row = dict(m)
        sample = sample_by_pair.get((m["hero_id"], m["target_id"]))
        if sample:
            row["sample"] = sample
        matchups.append(row)

    items = []
    for it in item_doc.get("items", []):
        row = dict(it)
        items.append(row)

    hero_ids = {h["id"] for h in hero_list}
    hero_builds = hero_build_doc.get("heroes", {})
    # 数据完整性守卫：不改文件，只在生成时报告。
    unknown = sorted({m["hero_id"] for m in matchups} - hero_ids | {m["target_id"] for m in matchups} - hero_ids)
    item_ids_set = {i["id"] for i in items}
    unknown_items = sorted({bid for b in item_doc.get("builds", []) for bid in b.get("core_items", []) + b.get("situational", []) if bid not in item_ids_set})
    unknown_hero_build_items = sorted({bid for b in hero_builds.values() for bid in (b.get("core_items", []) + b.get("situational", []) + b.get("early_items", [])) if bid not in item_ids_set})

    rel_counts = {"counter": 0, "countered_by": 0, "synergy": 0}
    basis_counts = {}
    for m in matchups:
        rel_counts[m.get("relation", "")] = rel_counts.get(m.get("relation", ""), 0) + 1
        basis_counts[m.get("basis", "")] = basis_counts.get(m.get("basis", ""), 0) + 1

    positions = {}
    for h in hero_list:
        positions[str(h.get("position"))] = positions.get(str(h.get("position")), 0) + 1

    unique_pairs = len({tuple(sorted((m["hero_id"], m["target_id"]))) for m in matchups})
    tactics_sections = [k for k in ("laning", "timings", "objectives", "teamfight", "draft", "decisions", "support_vision") if k in tactics]

    payload = {
        "meta": {
            "name": index.get("meta", {}).get("name", "Dota2 专业知识库"),
            "version": index.get("meta", {}).get("version", ""),
            "updated_at": index.get("meta", {}).get("updated_at", ""),
            "last_updated": index.get("meta", {}).get("last_updated", ""),
            "description": index.get("meta", {}).get("description", ""),
            "version_scope": index.get("meta", {}).get("version_scope", {}),
            "quality": index.get("meta", {}).get("quality", ""),
            "modules": index.get("modules", []),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "source": "本地知识库（只读生成）",
        },
        "counts": {
            "heroes": len(hero_list),
            "items": len(items),
            "matchups": len(matchups),
            "pairs": unique_pairs,
            "inferences": len(inference_doc.get("inferences", [])),
            "rules": len(rules_doc.get("principles", [])),
            "abilities": sum(len(h["abilities"]) for h in hero_list),
            "abilities_zh": sum(1 for h in hero_list for a in h["abilities"] if a.get("desc_zh")),
            "talents": sum(len(l.get("options", [])) for h in hero_list for l in h.get("talents", [])),
            "talents_zh": sum(1 for h in hero_list for l in h.get("talents", []) for o in l.get("options", []) if o.get("text_zh")),
            "neutral": sum(len(option.get("options", [])) for groups in neutral_doc.get("classes", {}).values() for option in groups),
            "tactics": len(tactics_sections),
            "hero_builds": len(hero_builds),
            "positions": positions,
            "relations": rel_counts,
            "basis": basis_counts,
        },
        "heroes": hero_list,
        "items": items,
        "builds": item_doc.get("builds", []),
        "heroBuilds": hero_builds,
        "heroBuildsMeta": hero_build_doc.get("meta", {}),
        "items_meta": item_doc.get("meta", {}),
        "matchups": matchups,
        "rules": rules_doc.get("principles", []),
        "inferences": inference_doc.get("inferences", []),
        "inference_meta": inference_doc.get("meta", {}),
        "tactics": tactics,
        "patch": patch_doc,
        "matchup_stats_meta": matchup_stats.get("meta", {}),
        "matchup_validation": matchup_stats.get("validation", {}),
        "neutral": neutral_doc,
        "quality": quality,
        "warnings": {"unknown_hero_refs": unknown, "unknown_build_items": unknown_items, "unknown_hero_build_items": unknown_hero_build_items},
    }

    return payload


def main() -> None:
    payload = build_payload()
    template = (SITE_DIR / "template.html").read_text(encoding="utf-8")
    js = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    js = js.replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    html = template.replace("__DATA_JSON__", js)
    (SITE_DIR / "index.html").write_text(html, encoding="utf-8")

    print(f"built {SITE_DIR / 'index.html'}")
    print(f"size {((SITE_DIR / 'index.html').stat().st_size / 1024 / 1024):.2f} MiB")
    c = payload["counts"]
    print(f"heroes={c['heroes']} items={c['items']} matchups={c['matchups']} pairs={c['pairs']} inferences={c['inferences']} rules={c['rules']}")
    w = payload["warnings"]
    if w["unknown_hero_refs"]:
        print("WARNING unknown hero refs", w["unknown_hero_refs"])
    if w["unknown_build_items"]:
        print("WARNING unknown build items", w["unknown_build_items"])
    if w["unknown_hero_build_items"]:
        print("WARNING unknown hero build items", w["unknown_hero_build_items"])


if __name__ == "__main__":
    main()
