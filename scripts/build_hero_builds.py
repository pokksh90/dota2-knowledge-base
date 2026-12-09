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
    "guardian-greaves",
}
EXCLUDE = {"observer-ward", "sentry-ward", "greater-horn-of-battle", "divine-rapier"}

# 人工机制复核：这些英雄的模板已逐条看过核心/情境装是否符合英雄机制。
REVIEW_DATES = {
    "pudge": "2026-12-09", "lion": "2026-12-09", "windranger": "2026-12-09",
    "rubick": "2026-12-09", "witch-doctor": "2026-12-09", "ogre-magi": "2026-12-09",
    "legion-commander": "2026-12-09", "shadow-shaman": "2026-12-09",
    "spirit-breaker": "2026-12-09", "sand-king": "2026-12-09",
}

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
MANUAL.update({
 'shadow-fiend': {'core': ['power-treads', 'black-king-bar', 'blink-dagger', 'manta-style', 'satanic'],
                  'sit': ['daedalus', 'butterfly', 'silver-edge', 'eye-of-skadi', 'hurricane-pike'],
                  'early': ['bottle'],
                  'note': '影压 / 魂之挽歌 / 支配死灵：动力鞋、BKB、跳刀、幻影斧、撒旦；BKB 先保证魂之挽歌与影压不被打断，跳刀负责找角度，幻影斧只做驱散与属性，不解眩晕/妖术；撒旦提供跳进去后的站桩。代达罗斯/蝴蝶/银影/斯嘉蒂/长戟按敌方阵容替换。'},
 'drow-ranger': {'core': ['power-treads', 'manta-style', 'hurricane-pike', 'black-king-bar', 'butterfly'],
                 'sit': ['daedalus', 'silver-edge', 'satanic', 'aghanims-scepter', 'eye-of-skadi'],
                 'early': [],
                 'note': '霜冻之箭 / 精准光环 / 射手天赋：动力鞋、幻影斧、飓风长戟、BKB、蝴蝶；长戟把近身目标推走并拉开射程，幻影斧做驱散，BKB 防冲脸，蝴蝶补闪避。代达罗斯/银影/撒旦/神杖/斯嘉蒂按需要替换；射手天赋在 300 内有敌英雄时失效，别贴脸站。'},
 'sven': {'core': ['power-treads', 'echo-sabre', 'blink-dagger', 'black-king-bar', 'daedalus'],
          'sit': ['harpoon', 'satanic', 'monkey-king-bar', 'assault-cuirass', 'mask-of-madness'],
          'early': [],
          'note': '风暴之拳 / 巨力挥舞 / 神之力量：动力鞋、回音战刃、跳刀、BKB、代达罗斯；回音给双击窗口，跳刀接风暴之拳，BKB 保神之力量输出。疯狂面具会自沉默，放在情境位，开了之后不能立刻接风暴之拳；鱼叉/撒旦/金箍棒/强袭按需要替换。'},
 'templar-assassin': {'core': ['power-treads', 'blink-dagger', 'desolator', 'black-king-bar', 'daedalus'],
                      'sit': ['hurricane-pike', 'butterfly', 'monkey-king-bar', 'linkens-sphere', 'aghanims-scepter'],
                      'early': [],
                      'note': '折光 / 隐匿 / 灵能之刃：动力鞋、跳刀、黯灭、BKB、代达罗斯；折光按伤害实例吸伤，跳刀加隐匿破甲打爆发，黯灭先减甲，BKB 保进场。长戟/蝴蝶/金箍棒/林肯/神杖按控制和闪避替换；折光不是无敌，连续小伤害会快速耗尽层数。'},
 'sniper': {'core': ['power-treads', 'mjollnir', 'hurricane-pike', 'black-king-bar', 'daedalus'],
            'sit': ['silver-edge', 'aghanims-scepter', 'monkey-king-bar', 'satanic', 'eye-of-skadi'],
            'early': [],
            'note': '榴霰弹 / 瞄准 / 暗杀：动力鞋、雷神之锤、飓风长戟、BKB、代达罗斯；雷神补清线与攻速，长戟推开近身目标并拉开射程，BKB 防冲脸。银影/神杖/金箍棒/撒旦/斯嘉蒂按需要替换；已经合成长戟后不要再单买原力法杖，避免重复功能。'},
 'phantom-lancer': {'core': ['power-treads', 'diffusal-blade', 'manta-style', 'heart-of-tarrasque', 'butterfly'],
                    'sit': ['aghanims-scepter', 'eye-of-skadi', 'bloodthorn', 'abyssal-blade', 'orchid-malevolence'],
                    'early': [],
                    'note': '灵魂之矛 / 神行百变 / 并列：动力鞋、散失、幻影斧、恐鳌、蝴蝶；散失压蓝，幻影斧与并列一起铺幻象，恐鳌和蝴蝶保本体。神杖/斯嘉蒂/血棘/深渊/紫怨按需要替换；紫怨不是 PL 的主成型件，需要沉默才放情境位。'},
 'chaos-knight': {'core': ['power-treads', 'armlet-of-mordiggian', 'manta-style', 'black-king-bar', 'heart-of-tarrasque'],
                  'sit': ['echo-sabre', 'blink-dagger', 'assault-cuirass', 'eye-of-skadi', 'overwhelming-blink'],
                  'early': [],
                  'note': '混乱之箭 / 实相裂隙 / 混沌之军：动力鞋、臂章、幻影斧、BKB、恐鳌；臂章提供力量与攻击，扣血可靠混沌一击吸血部分补回，幻影斧和混沌之军一起铺幻象，实相裂隙先减甲。回音/跳刀/强袭/斯嘉蒂/压倒性闪烁按需要替换；紫怨/血棘不是 CK 的主路线。'},
 'huskar': {'core': ['power-treads', 'armlet-of-mordiggian', 'black-king-bar', 'satanic', 'heart-of-tarrasque'],
            'sit': ['aghanims-scepter', 'assault-cuirass', 'blink-dagger', 'heavens-halberd', 'hurricane-pike'],
            'early': [],
            'note': '沸血之矛 / 狂战士之血 / 牺牲：动力鞋、臂章、BKB、撒旦、恐鳌；低血量时狂战士之血给攻速/魔抗/回复，臂章每秒 45 血用来维持低血量窗口，扣血不致死；BKB 保输出，撒旦主动吸血。神杖/强袭/跳刀/天堂/长戟按需要替换；别在没 BKB 时先手跳进去。'},
 'outworld-destroyer': {'core': ['power-treads', 'witch-blade', 'blink-dagger', 'black-king-bar', 'scythe-of-vyse'],
                        'sit': ['force-staff', 'hurricane-pike', 'refresher-orb', 'linkens-sphere', 'aeon-disk'],
                        'early': ['meteor-hammer'],
                        'note': '奥术天球 / 星体禁锢 / 神智之蚀：动力鞋、巫术之刃、跳刀、BKB、羊刀；奥术天球按剩余魔法打纯粹伤害，巫术之刃补攻速与粘人，跳刀接星体禁锢/神智之蚀，羊刀先手。原力/长戟/刷新/林肯/永恒之盘按需要替换；星体禁锢期间目标无敌，别把队友的爆发打空。'},
 'necrophos': {'core': ['boots-of-travel', 'radiance', 'shivas-guard', 'black-king-bar', 'heart-of-tarrasque'],
               'sit': ['aghanims-scepter', 'blink-dagger', 'euls-scepter', 'pipe-of-insight', 'lotus-orb', 'octarine-core'],
               'early': [],
               'note': '死亡脉冲 / 幽魂护罩 / 死神镰刀：远行鞋、辉耀、希瓦、BKB、恐鳌；辉耀先解决刷钱与灼烧，希瓦补甲与减速，BKB 防魔法爆发，恐鳌补持续回复。神杖/跳刀/尤尔/烟斗/莲花/玲珑心按需要替换；幽魂护罩是虚无状态，期间不能普攻，且受到魔法伤害增加，别在敌方魔法爆发时硬开。'},
})

MANUAL.update({'ursa': {'core': ['phase-boots', 'blink-dagger', 'battle-fury', 'black-king-bar', 'abyssal-blade'],
          'sit': ['monkey-king-bar', 'aghanims-scepter', 'diffusal-blade', 'nullifier', 'linkens-sphere'],
          'early': [],
          'note': '熊战士靠怒意狂击叠层打近身持续伤害：相位鞋追人，跳刀接震撼大地开团，狂战斧只解决刷钱与清线，不是团战伤害件；黑皇杖 '
                  '防被风筝和控制，深渊补硬控与斩杀。若对线被压或需要更早接团，可先跳刀+黑皇杖，再补狂战；散失/神杖/金箍棒/否决/林肯按蓝量依赖、闪避、驱散与点名替换。激怒是减伤与抗性窗口，不是无敌。'},
 'troll-warlord': {'core': ['power-treads', 'battle-fury', 'sange-and-yasha', 'black-king-bar', 'aghanims-scepter'],
                   'sit': ['blink-dagger', 'monkey-king-bar', 'satanic', 'abyssal-blade', 'manta-style'],
                   'early': [],
                   'note': '巨魔战将靠热忱叠攻速，狂战斧是刷钱件，散夜对剑提供移速与状态抗性，黑皇杖 保战斗专注期间的输出，神杖偏团战强化。对面闪避或 '
                           '幽魂权杖/吹风时，情境优先金箍棒/否决；需要单点锁死换深渊，残局站桩换撒旦。战斗专注不是无敌，别在没 黑皇杖 时硬吃控制。'},
 'faceless-void': {'core': ['power-treads', 'battle-fury', 'manta-style', 'aghanims-scepter', 'black-king-bar'],
                   'sit': ['eye-of-skadi', 'butterfly', 'mjollnir', 'linkens-sphere', 'monkey-king-bar'],
                   'early': [],
                   'note': '虚空假面靠时间漫游躲技能、时间锁定的额外伤害与时间结界创造输出窗口：动力鞋、狂战斧刷钱，幻影斧做驱散与属性，黑皇杖 '
                           '防结界外控制，神杖作为后期强化件。狂战不是每局必出，若前期必须接团可先跳刀/散失；斯嘉蒂/蝴蝶/雷神/林肯/金箍棒按减速、闪避、清线与点名替换。时间漫游不是无敌，结界内先确认队友能跟上。'},
 'monkey-king': {'core': ['power-treads', 'black-king-bar', 'aghanims-scepter', 'radiance', 'eye-of-skadi'],
                 'sit': ['echo-sabre', 'diffusal-blade', 'witch-blade', 'harpoon', 'nullifier'],
                 'early': [],
                 'note': '齐天大圣靠叠加被动后的强化攻击与乾坤一击打爆发：动力鞋、黑皇杖 '
                         '保团战站桩，神杖强化大招，辉耀是刷钱/灼烧分支，斯嘉蒂补减速与属性。若对线优、需要更早打架，可用回音战刃/散失之刃替换辉耀，回音双击更快叠被动；鱼叉/否决/深渊按拉人、驱散与锁定位替换。辉耀不是每局必出，别为刷而刷。'},
 'gyrocopter': {'core': ['power-treads', 'manta-style', 'black-king-bar', 'daedalus', 'satanic'],
                'sit': ['force-staff', 'hurricane-pike', 'blink-dagger', 'aghanims-scepter', 'butterfly'],
                'early': [],
                'note': '矮人直升机靠火箭弹幕与追踪导弹打前期爆发，中后期用高射火炮/大招打团：动力鞋、幻影斧驱散并补属性，黑皇杖 '
                        '保弹幕与大招施放，代达罗斯与撒旦负责成型输出和站桩。原力法杖/飓风长戟/跳刀是保命与位移情境位，不占主输出格；神杖/蝴蝶按需要替换。弹幕要贴身，别在没 黑皇杖 时先手冲后排。'},
 'clinkz': {'core': ['power-treads', 'desolator', 'daedalus', 'aghanims-scepter', 'black-king-bar'],
            'sit': ['hurricane-pike', 'force-staff', 'linkens-sphere', 'monkey-king-bar', 'nullifier'],
            'early': [],
            'note': '克林克兹靠灼热之箭与骨隐步找角度，黯灭减甲后一套爆发：动力鞋、黯灭、黑皇杖 防控制、神杖/代达罗斯补输出。原力法杖与飓风长戟功能重叠，实战二选一；需要沉默时再另补紫怨/血棘，否决用于驱散 '
                    '幽魂权杖/吹风，金箍棒对闪避。骨隐步是隐身与移速，不是无敌，开雾/真眼/粉都能破。'},
 'meepo': {'core': ['power-treads', 'sange-and-yasha', 'aghanims-scepter', 'blink-dagger', 'diffusal-blade'],
           'sit': ['eye-of-skadi', 'butterfly', 'scythe-of-vyse', 'black-king-bar', 'orchid-malevolence'],
           'early': [],
           'note': '米波靠分则能成与地缚多线包夹，克隆集中爆发：动力鞋、散夜对剑提供移速与状态抗性，神杖强化克隆，跳刀接地缚，散失压蓝留人。多个米波同时掘地是主要爆发，别让本体单独被先手；黑皇杖 '
                   '只保本体，不保所有克隆。斯嘉蒂/蝴蝶/羊刀/紫怨按减速、闪避与单点控制替换。'},
 'broodmother': {'core': ['power-treads', 'manta-style', 'orchid-malevolence', 'black-king-bar', 'butterfly'],
                 'sit': ['bloodthorn', 'eye-of-skadi', 'blink-dagger', 'diffusal-blade', 'nullifier'],
                 'early': [],
                 'note': '育母蜘蛛靠织网在网内机动与回血、蜘蛛幼体推塔：动力鞋、紫怨先手沉默，黑皇杖 保本体，幻影斧驱散并推线，蝴蝶补闪避。小蜘蛛怕范围伤害，黑皇杖 '
                         '保不住小蜘蛛；血棘是紫怨升级，斯嘉蒂/跳刀/散失/否决按减速、切入、压蓝与驱散替换。织网内外移动差异大，推塔前先铺网。'},
 'morphling': {'core': ['power-treads', 'manta-style', 'butterfly', 'black-king-bar', 'eye-of-skadi'],
               'sit': ['satanic', 'daedalus', 'blink-dagger', 'ethereal-blade', 'hurricane-pike'],
               'early': [],
               'note': '变体精灵靠属性转换在敏捷/力量间切换，波浪形态与自适应打击打爆发：动力鞋、幻影斧驱散，黑皇杖 '
                       '防控制，斯嘉蒂/蝴蝶补属性与生存。虚灵之刃是爆发分支，但公开样本极少，只列情境位；需要秒人时再换。撒旦/代达罗斯/跳刀/长戟按吸血、爆发、切入与位移替换。虚灵期间目标不能普攻但受魔法伤害增加，别把自己也送进去。'},
 'riki': {'core': ['power-treads', 'diffusal-blade', 'manta-style', 'black-king-bar', 'butterfly'],
          'sit': ['aghanims-scepter', 'eye-of-skadi', 'nullifier', 'abyssal-blade', 'daedalus'],
          'early': ['bottle'],
          'note': '力丸靠烟幕的沉默/失明与背刺打后排，散失压蓝留人：动力鞋、散失、幻影斧、黑皇杖 '
                  '防控制爆发、蝴蝶补闪避。神杖是情境强化，不占主成型；斯嘉蒂/否决/深渊/代达罗斯按减速、驱散、锁定位与爆发替换。烟幕不是硬控，真眼/粉/扫描能破隐身，进场前先确认对方反隐。'}})

MANUAL.update({
 'pudge': {'core': ['phase-boots', 'blink-dagger', 'aghanims-scepter', 'black-king-bar', 'shivas-guard'],
           'sit': ['heart-of-tarrasque', 'lotus-orb', 'euls-scepter', 'aeon-disk', 'force-staff'],
           'early': [],
           'note': '钩子 / 肉盾 / 先手：相位鞋、跳刀、神杖、黑皇杖、希瓦。钩中后先看队友能否接，跳刀用于补位与逃生，不是每次先手；神杖扩腐烂范围并压回复，黑皇杖保跳大与腐烂输出。对面高物理换恐鳌/莲花，缺解控换尤尔/永恒之盘，救人可换原力。'},
 'lion': {'core': ['tranquil-boots', 'blink-dagger', 'force-staff', 'glimmer-cape', 'aether-lens'],
          'sit': ['aeon-disk', 'euls-scepter', 'aghanims-scepter', 'ghost-scepter', 'black-king-bar'],
          'early': [],
          'note': '双控 / 抽蓝 / 单体爆发：静谧之靴、跳刀、原力、微光、以太。跳刀接裂地尖刺与妖术，先手前先确认队友能跟；原力与微光优先保核心，不是自己逃生专用。对面强开换永恒之盘/幽魂，需要反手驱散换尤尔/神杖，黑皇杖只在你必须站前施法时补。'},
 'windranger': {'core': ['power-treads', 'blink-dagger', 'black-king-bar', 'diffusal-blade', 'daedalus'],
                'sit': ['silver-edge', 'hurricane-pike', 'force-staff', 'mjollnir', 'aeon-disk'],
                'early': [],
                'note': '强力击 / 风步 / 集中火力：动力鞋、跳刀、黑皇杖、散失、代达罗斯。束缚击命中后开集中火力，散失补减速与压蓝，代达罗斯抬单点爆发。对面高闪避换金箍棒，需要破被动换银影，缺位移换长戟/原力；风步是闪避与加速，不是无敌。'},
 'rubick': {'core': ['arcane-boots', 'blink-dagger', 'aether-lens', 'force-staff', 'aghanims-scepter'],
            'sit': ['aeon-disk', 'glimmer-cape', 'ghost-scepter', 'lotus-orb', 'black-king-bar'],
            'early': [],
            'note': '偷技能 / 反手 / 控制：秘法鞋、跳刀、以太、原力、神杖。神杖让偷来的技能更强，但先有跳刀与以太保证施法距离；偷到关键团控再进场，别为偷技能站到第一排。对面点控多换永恒之盘/微光，需要解状态换尤尔，林肯只挡单体指向。'},
 'witch-doctor': {'core': ['arcane-boots', 'glimmer-cape', 'blink-dagger', 'aghanims-scepter', 'black-king-bar'],
                  'sit': ['solar-crest', 'aeon-disk', 'force-staff', 'ghost-scepter', 'ristuls-devotion'],
                  'early': [],
                  'note': '治疗 / 控制 / 持续爆发：秘法鞋、微光、跳刀、神杖、黑皇杖。死亡守卫是引导，开大前先确认控制交完；黑皇杖保引导，微光与巫毒疗法保队友。对面强物理换炎阳/永恒之盘，需要救人换原力，后期可补瑞斯托。'},
 'ogre-magi': {'core': ['arcane-boots', 'blink-dagger', 'aghanims-scepter', 'black-king-bar', 'scythe-of-vyse'],
               'sit': ['glimmer-cape', 'force-staff', 'lotus-orb', 'heart-of-tarrasque', 'solar-crest'],
               'early': [],
               'note': '多重施法 / 肉 / 控制：秘法鞋、跳刀、神杖、黑皇杖、羊刀。神杖把火焰爆轰变成多目标，跳刀接眩晕；黑皇杖保证进场不被秒，羊刀补硬控。对面物理多换恐鳌/炎阳，缺救人换微光/原力，莲花可反制单体指向。'},
 'legion-commander': {'core': ['phase-boots', 'blink-dagger', 'blade-mail', 'black-king-bar', 'aghanims-scepter'],
                      'sit': ['assault-cuirass', 'silver-edge', 'nullifier', 'daedalus', 'overwhelming-blink'],
                      'early': [],
                      'note': '决斗 / 反伤 / 滚雪球：相位鞋、跳刀、刃甲、黑皇杖、神杖。跳刀决斗前先开刃甲与黑皇杖，目标优先能秒的脆皮或关键核；神杖延长决斗并让队友集火。跳刀受伤会断，开团前别吃无谓伤害；对面高护甲换强袭，需要破坏被动换银影。'},
 'shadow-shaman': {'core': ['arcane-boots', 'blink-dagger', 'aether-lens', 'force-staff', 'glimmer-cape'],
                   'sit': ['black-king-bar', 'aeon-disk', 'euls-scepter', 'refresher-orb', 'aghanims-scepter'],
                   'early': [],
                   'note': '锁人 / 推塔 / 群蛇：秘法鞋、跳刀、以太、原力、微光。跳刀接妖术与枷锁是稳定单体控，群蛇守卫用于推塔与封路；原力/微光保队友，不是自己先手后的逃生。对面强开换黑皇杖/永恒之盘，需要反手驱散换尤尔，后期可补刷新。'},
 'spirit-breaker': {'core': ['phase-boots', 'drum-of-endurance', 'shadow-blade', 'black-king-bar', 'aghanims-scepter'],
                    'sit': ['silver-edge', 'assault-cuirass', 'heart-of-tarrasque', 'shivas-guard', 'lotus-orb'],
                    'early': [],
                    'note': '全图先手 / 连环控：相位鞋、战鼓、暗影之刃、黑皇杖、神杖。冲刺给视野与先手，撞到后接巨力重击与大招；战鼓与暗影之刃补移速与切入，后期升银影拿破坏被动，黑皇杖防进场被控。神杖让重击击退连锁，适合多目标；对面高护甲换强袭，需要保命换恐鳌/希瓦。'},
 'sand-king': {'core': ['phase-boots', 'blink-dagger', 'aghanims-scepter', 'black-king-bar', 'shivas-guard'],
               'sit': ['octarine-core', 'heart-of-tarrasque', 'euls-scepter', 'linkens-sphere', 'overwhelming-blink'],
               'early': ['bottle'],
               'note': '埋沙 / 掘地穿刺 / 地震：相位鞋、跳刀、神杖、黑皇杖、希瓦。跳刀接掘地穿刺与地震是主开团，神杖强化地震波数；黑皇杖保引导，希瓦补护甲与减速。对线先魔瓶保证蓝量；需要减冷却换玲珑心，需要留人换尤尔，怕沉默时优先黑皇杖。'}})


REVIEW_DATES.update({
    "abaddon": "2026-12-09",
    "zeus": "2026-12-09",
    "magnus": "2026-12-09",
    "skywrath-mage": "2026-12-09",
    "silencer": "2026-12-09",
    "ancient-apparition": "2026-12-09",
    "dragon-knight": "2026-12-09",
    "lich": "2026-12-09",
    "vengeful-spirit": "2026-12-09",
    "undying": "2026-12-09",
})

MANUAL.update({'abaddon': {'core': ['phase-boots', 'radiance', 'blink-dagger', 'aghanims-scepter', 'shivas-guard'],
             'sit': ['manta-style', 'black-king-bar', 'octarine-core', 'bloodthorn', 'assault-cuirass'],
             'early': [],
             'note': '续航 / 驱散 / '
                     '前排：相位鞋、辉耀、跳刀、神杖、希瓦。回光返照启动即强驱散，并把受到的伤害转为治疗，低血会自动触发；无光之盾先给要进场的人，盾破的伤害会回到周围敌人。辉耀负责刷钱与团战灼烧，跳刀用来补位开盾，不是每波都先手；神杖让迷雾缠绕覆盖目标周围单位。对面魔法爆发高换黑皇杖，需要幻象/驱散换幻影斧，压冷却换玲珑心；紫怨升级血棘留给需要沉默的局，强袭补团队攻速与护甲。'},
 'zeus': {'core': ['arcane-boots', 'aghanims-scepter', 'aghanims-shard', 'refresher-orb', 'octarine-core'],
          'sit': ['kaya', 'aeon-disk', 'force-staff', 'black-king-bar', 'blink-dagger'],
          'early': ['bottle'],
          'note': '全图爆发 / '
                  '法术核心：秘法鞋、魔瓶、神杖、魔晶、刷新、玲珑心。雷神之怒打全图，刷新给双大；神杖给雷云，能在任意位置持续补雷击；魔晶给闪电之手，普攻带弧形闪电，但别为了普攻放弃站位。慧光补法强与回蓝，玲珑心压冷却；没位移时优先永恒之盘/原力，黑皇杖只防必须站前输出的局。宙斯怕冲脸，跳刀是进攻向情境，不是保命替代。'},
 'magnus': {'core': ['power-treads', 'blink-dagger', 'black-king-bar', 'echo-sabre', 'refresher-orb'],
            'sit': ['aghanims-scepter', 'aghanims-shard', 'linkens-sphere', 'harpoon', 'shivas-guard'],
            'early': ['bottle'],
            'note': '先手 / 团控 / '
                    '增益：动力鞋、跳刀、黑皇杖、回音战刃、刷新。两极反转把敌人拖到面前并眩晕，跳刀是主开团；回音给双击与留人，黑皇杖保跳大，刷新打双大但贵且冷却长。授予力量给核心，巨角冲撞可把人带回；魔晶提升冲撞距离并追加撞树伤害，神杖与林肯按需要替换。'},
 'skywrath-mage': {'core': ['arcane-boots', 'rod-of-atos', 'blink-dagger', 'force-staff', 'aghanims-shard'],
                   'sit': ['ghost-scepter', 'glimmer-cape', 'euls-scepter', 'scythe-of-vyse', 'aghanims-scepter'],
                   'early': ['null-talisman'],
                   'note': '单体爆发 / 减速 / '
                           '法阵：秘法鞋、阿托斯、跳刀、原力、魔晶。上古封印先封技能，再叠奥法鹰隼与神秘之耀；阿托斯定住保证法阵命中，原力/微光保命，跳刀找角度。魔晶让奥法鹰隼分裂成三枚，神杖让神秘之耀在附近额外落点；对面强开换幽魂/永恒之盘，需要驱散换尤尔。'},
 'silencer': {'core': ['arcane-boots', 'force-staff', 'glimmer-cape', 'pavise', 'refresher-orb'],
              'sit': ['aghanims-scepter', 'solar-crest', 'hurricane-pike', 'octarine-core', 'aghanims-shard'],
              'early': ['null-talisman'],
              'note': '法伤 / 反手 / '
                      '全局沉默：秘法鞋、原力、微光、铁盾、刷新。全领域静默封全图施法，刷新打双沉默；遗言在目标施法后触发，奥术诅咒惩罚连续施法。原力/微光/铁盾优先保核心，不是自己先手；神杖让全领域静默附带奥术诅咒，魔晶让智慧之刃弹射并多偷智力。对面物理多换炎阳，需要驱散换长戟/玲珑心。'},
 'ancient-apparition': {'core': ['arcane-boots', 'glimmer-cape', 'force-staff', 'blink-dagger', 'aghanims-shard'],
                        'sit': ['rod-of-atos', 'solar-crest', 'pavise', 'aeon-disk', 'ghost-scepter'],
                        'early': [],
                        'note': '全图斩杀 / 减疗 / '
                                '控制：秘法鞋、微光、原力、跳刀、魔晶。冰晶爆轰先手封回复，寒霜诅咒期间低血即死；冰涡叠法伤，阿托斯是保证冰爆落点的情境位。跳刀只为找施法角度，别站第一排；魔晶让冰爆冻结命中敌人。对面物理换炎阳/铁盾，强开换永恒/幽魂。'},
 'dragon-knight': {'core': ['power-treads', 'blink-dagger', 'black-king-bar', 'aghanims-shard', 'aghanims-scepter'],
                   'sit': ['octarine-core', 'overwhelming-blink', 'orchid-malevolence', 'shivas-guard', 'radiance'],
                   'early': ['soul-ring'],
                   'note': '推进 / 肉盾 / '
                           '先手：动力鞋、跳刀、黑皇杖、魔晶、神杖。神杖把古龙形态提升一级，黑龙获得自由移动与更高加成；魔晶解锁火球，给持续区域伤害，变身后施法距离更远；黑皇杖保变身站桩。灵魂之戒先解决变身前蓝耗，别拿来抵消致命伤害。跳刀接神龙摆尾开团，玲珑心压大招冷却，压倒性闪烁是后期升级；对面高物理换希瓦/强袭，需要单点沉默换紫怨。'},
 'lich': {'core': ['tranquil-boots', 'aghanims-shard', 'blink-dagger', 'glimmer-cape', 'aghanims-scepter'],
          'sit': ['force-staff', 'aeon-disk', 'solar-crest', 'ghost-scepter', 'refresher-orb'],
          'early': [],
          'note': '护盾 / 减速 / '
                  '反手：静谧鞋、魔晶、跳刀、微光、神杖。冰霜魔盾减普攻并持续减速周围敌人，可给建筑；魔晶给冰柱，持续减速并可被连环霜冻弹射或承接冰霜魔盾；神杖让阴邪凝视变范围并允许引导中放其他技能。跳刀接凝视/大招，微光与原力保队友；大招怕分散，尽量在兵线/英雄密集时放。'},
 'vengeful-spirit': {'core': ['power-treads', 'aghanims-scepter', 'pavise', 'force-staff', 'glimmer-cape'],
                     'sit': ['solar-crest', 'black-king-bar', 'hurricane-pike', 'lotus-orb', 'aghanims-shard'],
                     'early': [],
                     'note': '光环 / 换位 / '
                             '反手：动力鞋、神杖、铁盾、原力、微光。复仇光环给全队攻击力，移形换位把被切的核心换出来，或把敌人换进来；神杖强化光环并在死亡时留下强幻象，魔晶让魔法箭多弹一次。原力/铁盾/微光先保队友，别把换位只当逃生；黑皇杖只在你必须进场换人时补，长戟用于拉开射程，炎阳/莲花按物理与驱散替换。'},
 'undying': {'core': ['phase-boots', 'blink-dagger', 'aghanims-shard', 'aghanims-scepter', 'black-king-bar'],
             'sit': ['octarine-core', 'shivas-guard', 'glimmer-cape', 'lotus-orb', 'heart-of-tarrasque'],
             'early': ['soul-ring'],
             'note': '前排 / 偷力量 / '
                     '墓碑：相位鞋、跳刀、魔晶、神杖、黑皇杖。腐朽偷力量，墓碑持续产僵尸，血肉傀儡放大伤害与治疗；魔晶让队友躲进墓碑，神杖提升腐朽偷取。跳刀把墓碑放到后排或封路，黑皇杖保放墓碑与站桩；灵魂之戒先解决蓝耗。对面高物理换希瓦/恐鳌，需要冷却换玲珑心，救人换微光/莲花。'}})


REVIEW_DATES.update(
{'lina': '2026-12-09',
 'dazzle': '2026-12-09',
 'hoodwink': '2026-12-09',
 'techies': '2026-12-09',
 'bristleback': '2026-12-09',
 'venomancer': '2026-12-09',
 'viper': '2026-12-09',
 'mirana': '2026-12-09',
 'grimstroke': '2026-12-09',
 'night-stalker': '2026-12-09'}
)

MANUAL.update(
{'lina': {'core': ['boots-of-travel', 'yasha-and-kaya', 'aghanims-scepter', 'black-king-bar', 'blink-dagger'],
          'sit': ['force-staff', 'hurricane-pike', 'shivas-guard', 'daedalus', 'scythe-of-vyse'],
          'early': ['bottle', 'null-talisman'],
          'note': '法核/右键双线：远行鞋、慧夜对剑、神杖、黑皇杖、跳刀。慧夜对剑同时给智力、敏捷、技能增强、施法速度与移速，配合炽魂在技能间穿插普攻；神杖解锁腾焰斗篷，8 秒内给自由移动、30% 技能增强与 40% '
                  '魔抗，是法系路线的核心生存件。跳刀先手光击阵，黑皇杖保神灭斩施法窗口；需要单点秒杀换羊刀，纯右键补代达罗斯/飓风长戟，对面物理多换希瓦；别在法强和物理两条线上各买一半。'},
 'dazzle': {'core': ['arcane-boots', 'holy-locket', 'blink-dagger', 'glimmer-cape', 'force-staff'],
            'sit': ['aeon-disk', 'solar-crest', 'guardian-greaves', 'octarine-core', 'aghanims-scepter'],
            'early': [],
            'note': '治疗/保人：秘法鞋、圣洁吊坠、跳刀、微光、原力。圣洁吊坠的被动治疗增强与充能瞬回直接放大暗影波，配合薄葬把被切核心拖过爆发窗口；跳刀用于把薄葬或暗影波给到最远的核心，微光/原力补位。薄葬不是无敌，提前给、别等血条见底；对面强开换永恒之盘，团队续航换炎阳/卫士胫甲，神杖让暗影波弹敌人并治疗周围友军，属于后期情境。'},
 'hoodwink': {'core': ['arcane-boots', 'essence-distiller', 'blink-dagger', 'force-staff', 'glimmer-cape'],
              'sit': ['scythe-of-vyse', 'euls-scepter', 'aeon-disk', 'aghanims-scepter', 'aghanims-shard'],
              'early': [],
              'note': '游击/控制：秘法鞋、精之灵器、跳刀、原力、微光。精之灵器补护甲、魔量和回蓝，灵魂释放可给队友回血，也可埋地或挂敌人提供真实视野，配合密林奔走与野地奇袭先手；跳刀/原力调狙击与野地奇袭角度，微光保命。羊刀把单抓变稳定必杀，尤尔解沉默并留人，永恒之盘防反手；不要把跳刀当每波先手，先确认树线站位和队友能跟上。'},
 'techies': {'core': ['arcane-boots', 'pavise', 'force-staff', 'glimmer-cape', 'consecrated-wraps'],
             'sit': ['solar-crest', 'octarine-core', 'scythe-of-vyse', 'euls-scepter', 'black-king-bar'],
             'early': [],
             'note': '远程消耗/爆破：秘法鞋、铁盾、原力、微光、圣化护服。圣化护服给魔抗、生命和受伤触发的全伤害护盾，补工程师被切入后的生存；铁盾只挡物理，别拿它当魔法保命。原力/微光负责拉开距离，炎阳与玲珑心拉高技能频率，羊刀/尤尔补控制；先保证自己不被秒，再谈埋雷与输出。'},
 'bristleback': {'core': ['power-treads', 'aghanims-shard', 'sange-and-yasha', 'lotus-orb', 'heart-of-tarrasque'],
                 'sit': ['black-king-bar', 'assault-cuirass', 'aghanims-scepter', 'blade-mail', 'consecrated-wraps'],
                 'early': ['bracer', 'soul-ring'],
                 'note': '肉盾/反伤：动力鞋、魔晶、散夜对剑、莲花、恐鳌之心。魔晶给毛团，向目标地点打出鼻液叠加与针刺扫射，补远程先手与叠层；钢毛后背的减伤要求先转身再吃技能，散夜对剑给力量、状态抗性与移速，莲花反弹指向性控制，恐鳌之心把持续回复拉满。对面法系爆发高换黑皇杖/圣化护服，需要团队攻速换强袭，刃甲针对高物理爆发；不要先手追深，保持背朝敌人。'},
 'venomancer': {'core': ['arcane-boots', 'force-staff', 'spirit-vessel', 'glimmer-cape', 'solar-crest'],
                'sit': ['aghanims-scepter', 'guardian-greaves', 'blink-dagger', 'pavise', 'lotus-orb'],
                'early': [],
                'note': '毒伤/推进：秘法鞋、灵魂之瓮、原力、微光、炎阳纹章。灵魂之瓮把持续伤害转成减疗，配合毒刺与瘟疫守卫压回复；原力/微光保命，炎阳补团队护甲与闪避。神杖让恶性瘟疫减魔抗并在传播时保留初始伤害，属于后期团战升级；魔晶让瘴气路径生成瘟疫守卫，是抓人向情境。对面物理多换铁盾/莲花，需要团队续航换卫士胫甲。'},
 'viper': {'core': ['power-treads', 'force-staff', 'hurricane-pike', 'manta-style', 'black-king-bar'],
           'sit': ['eye-of-skadi', 'blink-dagger', 'linkens-sphere', 'butterfly', 'mage-slayer'],
           'early': ['wraith-band'],
           'note': '远程毒耗：动力鞋、原力、飓风长戟、幻影斧、黑皇杖。原力先解决位移，飓风长戟再把射程转成推拉；毒伤与减速要求站住输出，幻影斧解减速和致盲并给分身，黑皇杖防控制。斯嘉蒂之眼负责粘人与减疗，林肯防单体先手，蝴蝶/法师克星按物理或法系威胁补；别只堆攻速不管魔抗。'},
 'mirana': {'core': ['arcane-boots', 'essence-distiller', 'euls-scepter', 'aghanims-scepter', 'force-staff'],
            'sit': ['blink-dagger', 'pavise', 'solar-crest', 'guardian-greaves', 'lotus-orb'],
            'early': [],
            'note': '游走/先手：秘法鞋、精之灵器、尤尔、神杖、原力。神杖让月神之箭沿飞行路径触发群星风暴，并在命中后再落一次，长箭从单控变成开团爆发；精之灵器补护甲和回蓝，并提供视野与回血，尤尔解状态并保证箭的定位。原力/跳刀调角度，微光/铁盾保命；需要团队续航换卫士胫甲，后期羊刀补控制，原力可升飓风长戟。'},
 'grimstroke': {'core': ['arcane-boots', 'blink-dagger', 'aghanims-scepter', 'glimmer-cape', 'aeon-disk'],
                'sit': ['scythe-of-vyse', 'aether-lens', 'force-staff', 'octarine-core', 'aghanims-shard'],
                'early': [],
                'note': '团控/反手：秘法鞋、跳刀、神杖、微光、永恒之盘。绝笔与墨涌负责清线和团战控制，跳刀找角度，微光/盘保自己被切；神杖的暗绘复制敌方核心，幻象带减益免疫与高魔抗，是后期团战放大器。魔晶让墨涌给友军基础驱散、增伤并治疗，优先于纯法强；羊刀/以太/原力按控制距离替换，别把神杖当第一件。'},
 'night-stalker': {'core': ['phase-boots', 'blink-dagger', 'black-king-bar', 'echo-sabre', 'nullifier'],
                   'sit': ['abyssal-blade', 'harpoon', 'overwhelming-blink', 'assault-cuirass', 'aghanims-shard'],
                   'early': ['bracer', 'soul-ring'],
                   'note': '夜间压制：相位鞋、跳刀、黑皇杖、回音战刃、否决坠饰。白天弱，入夜前把线推好并提前占位；跳刀接虚空与伤残恐惧先手，回音给爆发，否决驱散吹风/绿杖/微光。魔晶把虚空扩成范围控制，黑皇杖防反手；对面物理多换强袭/希瓦，需要留人补深渊/鱼叉，压倒性闪烁提供位移与控制。'}}
)


REVIEW_DATES.update(
{'omniknight': '2026-12-09',
 'jakiro': '2026-12-09',
 'disruptor': '2026-12-09',
 'nyx-assassin': '2026-12-09',
 'slardar': '2026-12-09',
 'natures-prophet': '2026-12-09',
 'primal-beast': '2026-12-09',
 'dark-willow': '2026-12-09',
 'warlock': '2026-12-09',
 'dawnbreaker': '2026-12-09'}
)

MANUAL.update(
{'omniknight': {'core': ['arcane-boots', 'holy-locket', 'force-staff', 'glimmer-cape', 'lotus-orb'],
                'sit': ['blink-dagger', 'aghanims-scepter', 'aghanims-shard', 'pipe-of-insight', 'aeon-disk'],
                'early': ['magic-wand', 'bracer'],
                'note': '治疗/保人：秘法鞋、圣洁吊坠、原力、微光、莲花。圣洁吊坠提高治疗输出，主动给目标受治疗增强并瞬回，直接放大洗礼；莲花给护甲/回蓝，回音护盾先基础驱散再反弹单体指向技能，但不是免控。原力/微光保被切核心，跳刀把洗礼或守护天使送到最远位置；神杖让守护天使全图并影响建筑，魔晶让洗礼延迟再触发 '
                        '65% 威力（以技能库为准），团队魔抗换烟斗，反手换永恒之盘。'},
 'jakiro': {'core': ['arcane-boots', 'force-staff', 'euls-scepter', 'glimmer-cape', 'aghanims-shard'],
            'sit': ['aghanims-scepter', 'blink-dagger', 'aether-lens', 'pavise', 'aeon-disk'],
            'early': ['magic-wand'],
            'note': 'AOE/控制：秘法鞋、原力、尤尔、微光、魔晶。魔晶让液态火与液态冰都不耗蓝且不再共享冷却，能同时维持攻速与移速双减速，是四号位最划算的中期升级；尤尔用于先手/解状态，原力与微光保命。神杖把烈焰焚身改为纯粹伤害并在边缘加冰墙，属于后期质变，不抢核心；以太延距离，铁盾/永恒之盘按对面物理与强开替换。冰封路径有成形延迟，先手前确认队友能接。'},
 'disruptor': {'core': ['arcane-boots', 'blink-dagger', 'glimmer-cape', 'pavise', 'force-staff'],
               'sit': ['aghanims-scepter', 'aghanims-shard', 'euls-scepter', 'solar-crest', 'aeon-disk'],
               'early': ['magic-wand'],
               'note': '团控/反手：秘法鞋、跳刀、微光、铁盾、原力。核心是跳刀接动能力场与静态风暴；力场 1 '
                       '秒成形，先手要算敌人走出半径的时间。魔晶让风雷之击可对地潜伏并附着第一个进入范围的敌人，补先手与视野；神杖让静态风暴锁物品，后期团战质变。微光/铁盾/原力保 0 '
                       '甲身板，尤尔解沉默并留人，炎阳给团队攻速护甲。别把恶念瞥视当稳定伤害，它主要拉回 4 秒前位置。'},
 'nyx-assassin': {'core': ['tranquil-boots', 'essence-distiller', 'blink-dagger', 'consecrated-wraps', 'euls-scepter'],
                  'sit': ['aghanims-shard', 'aeon-disk', 'force-staff', 'lotus-orb', 'aghanims-scepter'],
                  'early': ['null-talisman', 'magic-wand'],
                  'note': '抓单/破法核：静谧、精之灵器、跳刀、圣化护服、尤尔。精之灵器补护甲和回蓝，灵魂释放可给队友回血或挂敌人真实视野；圣化护服补魔抗与受伤触发的全伤害护盾，解决跳进去被爆发秒的问题。跳刀接穿刺，尤尔解状态并保证第二段控制；魔晶减少复仇冷却并给开局极速与无视地形，是抓单升级。神杖在当前技能库未标具体升级，先按情境位、不进核心；永恒之盘/原力/莲花按反手与点名替换。'},
 'slardar': {'core': ['power-treads', 'blink-dagger', 'aghanims-shard', 'black-king-bar', 'nullifier'],
             'sit': ['aghanims-scepter', 'assault-cuirass', 'harpoon', 'heart-of-tarrasque', 'euls-scepter'],
             'early': ['bracer', 'soul-ring'],
             'note': '减甲先手：动力鞋、跳刀、魔晶、BKB、否决。魔晶让鱼人碎击直接给命中目标挂短时间侵蚀雾霭，跳进去就能同时减甲和真视，是本轮最优先的中期件；BKB '
                     '保先手不被反控，否决驱散吹风/绿杖/微光并阻止风筝。神杖扩大水洼并给额外回血/护甲/状态抗性，属于河道阵地升级；强袭放大减甲，鱼叉补留人，恐鳌拉续航，尤尔解状态。深海重击每 3 次攻击触发，别和碎颅锤重复投资。'},
 'natures-prophet': {'core': ['power-treads', 'mjollnir', 'black-king-bar', 'hurricane-pike', 'daedalus'],
                     'sit': ['satanic', 'butterfly', 'aghanims-scepter', 'monkey-king-bar', 'bloodthorn'],
                     'early': ['magic-wand', 'null-talisman'],
                     'note': '全图带线核心：动力鞋、雷神、BKB、飓风长戟、代达罗斯。雷神补清线与链电，配合树人推线；长戟给射程、敏捷和推拉，别和原力法杖重复占格。BKB '
                             '保传送后的输出窗口，代达罗斯放大高攻；神杖让自然之怒缠绕所有命中目标，是团战质变，属于后期情境。撒旦/蝴蝶按物理对拼，金箍棒破闪避，血棘补沉默与反制。树人怕 AOE，带线前先看敌方清线能力。'},
 'primal-beast': {'core': ['phase-boots', 'blink-dagger', 'black-king-bar', 'shivas-guard', 'heart-of-tarrasque'],
                  'sit': ['aghanims-scepter', 'armlet-of-mordiggian', 'linkens-sphere', 'consecrated-wraps', 'euls-scepter'],
                  'early': ['bottle', 'soul-ring', 'bracer'],
                  'note': '开团肉核：相位、跳刀、BKB、希瓦、恐鳌。跳刀接突/砸先手，BKB 保捶的 2.3 '
                          '秒引导；希瓦补护甲、智力和范围减速，恐鳌把血量与咤的减速抗性一起拉高。神杖让咤按层数放出带破坏的弹道，是后期团战放大器；臂章/圣化护服提高残血反打，尤尔解状态，林肯按点名替换。魔晶在当前技能库未标具体升级，暂不进核心；踏期间被缴械，别在没控制时硬踩。'},
 'dark-willow': {'core': ['tranquil-boots', 'essence-distiller', 'blink-dagger', 'euls-scepter', 'glimmer-cape'],
                 'sit': ['consecrated-wraps', 'aeon-disk', 'aghanims-scepter', 'aghanims-shard', 'force-staff'],
                 'early': ['magic-wand'],
                 'note': '连控/爆发辅助：静谧、精之灵器、跳刀、尤尔、微光。精之灵器补护甲/回蓝，灵魂释放给队友回血或挂敌人真视，配合荆棘迷宫与诅咒王冠的连控；跳刀找迷宫/王冠角度，尤尔解状态并接第二段。魔晶让诅咒王冠倒计时结束生成荆棘且被驱散也触发，是连控闭环；神杖让暗影之境每次攻击都保留额外伤害且不脱离隐身。圣化护服/永恒之盘防强开，原力补位。290 '
                         '移速，先站位再交控。'},
 'warlock': {'core': ['arcane-boots', 'pavise', 'solar-crest', 'force-staff', 'glimmer-cape'],
             'sit': ['aghanims-scepter', 'blink-dagger', 'refresher-orb', 'aether-lens', 'ristuls-devotion'],
             'early': ['magic-wand', 'bloodslinger'],
             'note': '治疗/团控：秘法鞋、铁盾、炎阳、原力、微光。铁盾/炎阳先保核心并给团队护甲攻速，原力/微光防强开；秘法鞋解决剧变与暗言术蓝耗。神杖把混乱之祭从单地狱火变双地狱火，是后期团战质变；刷新球可再打一套，但 165 '
                     '秒大招空窗要先算。以太延暗言术/致命连接距离，瑞斯托给团队吸血光环。剧变需持续引导，别在没保护时站桩。'},
 'dawnbreaker': {'core': ['phase-boots', 'harpoon', 'aghanims-shard', 'black-king-bar', 'assault-cuirass'],
                 'sit': ['blink-dagger', 'nullifier', 'abyssal-blade', 'heart-of-tarrasque', 'shivas-guard'],
                 'early': ['soul-ring', 'bracer'],
                 'note': '治疗型三号位：相位、鱼叉、魔晶、BKB、强袭。魔晶让星破天惊期间获得减益免疫、魔抗和自由移动，是进场打三段的关键；鱼叉由回音升级，直接占核心格，别再买回音；它补攻速、连击与拉人。BKB '
                         '保大招引导后的落地窗口，强袭给团队攻速并放大熠熠生辉的物理输出。跳刀补先手，否决/深渊处理绿杖与免控核心，恐鳌拉持续回复。天光现世引导不可取消，落地前先确认队友能接。'}}
)

REVIEWED |= set(MANUAL)




REVIEW_DATES.update(
{'void-spirit': '2026-12-09',
 'razor': '2026-12-09',
 'kunkka': '2026-12-09',
 'snapfire': '2026-12-09',
 'bounty-hunter': '2026-12-09',
 'ringmaster': '2026-12-09',
 'pugna': '2026-12-09',
 'death-prophet': '2026-12-09',
 'tiny': '2026-12-09',
 'kez': '2026-12-09'}
)

MANUAL.update(
{'void-spirit': {'core': ['power-treads', 'mage-slayer', 'aghanims-shard', 'black-king-bar', 'witch-blade'],
                 'sit': ['manta-style', 'aghanims-scepter', 'eye-of-skadi', 'octarine-core', 'linkens-sphere'],
                 'early': ['bottle', 'wraith-band'],
                 'note': '机动法核：动力鞋、法师克星、魔晶、BKB、巫术之刃。太虚之径会攻击沿途所有敌人，命中型装备收益高；法师克星压法伤，巫术之刃给护甲/智力与命中减速；魔晶给残阴第二道观察路径与真视，补先手视野；BKB '
                         '保切入不被沉默/硬控。幻影斧作驱散与分身，神杖让共鸣脉冲沉默，斯嘉蒂/玲珑心/林肯按减速、冷却与点名替换。残阴要预判越线，异化相位不是无敌。'},
 'razor': {'core': ['power-treads', 'manta-style', 'sange-and-yasha', 'black-king-bar', 'satanic'],
           'sit': ['blink-dagger', 'butterfly', 'linkens-sphere', 'nullifier', 'assault-cuirass'],
           'early': ['bottle', 'wraith-band'],
           'note': '偷攻击/持续物理：动力鞋、幻影斧、散夜对剑、BKB、撒旦。静电连接可边走边打，链接 10 秒，散夜给移速与状态抗性，BKB '
                   '保住链接窗口，撒旦把偷来的攻击转成续航；幻影斧驱散并分身，别把分身当第二个静电连接。风暴之眼优先打被链接目标并叠减甲，强袭继续放大物理与减甲；蝴蝶/林肯/否决/跳刀按闪避、点名、驱散与切入替换。0 甲怕物理爆发，先确认 '
                   'BKB/撒旦能开出来。'},
 'kunkka': {'core': ['phase-boots', 'black-king-bar', 'aghanims-scepter', 'daedalus', 'shivas-guard'],
            'sit': ['heart-of-tarrasque', 'blade-mail', 'silver-edge', 'scythe-of-vyse', 'blink-dagger'],
            'early': ['bottle', 'bracer'],
            'note': '溅射团控：相位、BKB、神杖、代达罗斯、希瓦。潮汐使者一次溅射可暴击，代达罗斯是主要物理放大；神杖把幽灵船变成舰队，团战覆盖更大；希瓦补护甲与范围减速，BKB '
                    '保贴脸打潮汐使者。恐鳌拉血量，刃甲在血量高时反打，银影/羊刀/跳刀按隐身、先手与单点替换。洪流有 1.6 秒延迟，先 X 标记或等队友控再交。'},
 'snapfire': {'core': ['boots-of-travel', 'blink-dagger', 'aghanims-shard', 'yasha-and-kaya', 'black-king-bar'],
              'sit': ['shivas-guard', 'refresher-orb', 'scythe-of-vyse', 'aether-lens', 'force-staff'],
              'early': ['bottle', 'soul-ring', 'bracer'],
              'note': '爆发/控制：远行鞋、跳刀、魔晶、慧夜对剑、BKB。魔晶让龙炎饼干治疗目标并在落点追加一记蜥蜴绝吻，是核心质变；慧夜对剑同时放大技能与霹雳铁手的攻速/移速收益；跳刀找饼干与蜥蜴绝吻角度，BKB 保 5.5 秒引导。希瓦补 1 '
                      '甲身板与范围减速，刷新打第二套，羊刀/以太/原力按单点、距离与救人替换。蜥蜴绝吻有最小射程和转向惩罚，别贴脸开大。'},
 'bounty-hunter': {'core': ['tranquil-boots', 'spirit-vessel', 'euls-scepter', 'essence-distiller', 'force-staff'],
                   'sit': ['blink-dagger', 'drum-of-endurance', 'aghanims-shard', 'lotus-orb', 'heavens-halberd'],
                   'early': ['magic-wand'],
                   'note': '游走视野：静谧、灵魂之瓮、尤尔、精之灵器、原力。追踪给真视与易伤，尤尔把目标吹起接飞镖/破隐；灵魂之瓮压治疗，精之灵器补护甲/回蓝，灵魂释放可给队友回血或挂敌人真视；原力保被切核心。魔晶让暗影步可给友军，是救人升级；跳刀/战鼓/莲花/天堂按先手、团队与物理压制替换。自身脆，破隐前先确认对面真视与反手。'},
 'ringmaster': {'core': ['arcane-boots', 'blink-dagger', 'glimmer-cape', 'euls-scepter', 'essence-distiller'],
                'sit': ['force-staff', 'aghanims-scepter', 'aeon-disk', 'aether-lens', 'pavise'],
                'early': ['magic-wand', 'bloodslinger'],
                'note': '强控/救人：秘法鞋、跳刀、微光、尤尔、精之灵器。奇观轮要预判敌人面向，跳刀接轮/鞭击；逃生技把友军装箱，配微光/原力形成两层救人；精之灵器补 1 '
                        '甲身板与回蓝，灵魂释放可提前埋地做视野；尤尔解状态并接第二段控制。神杖给逃生技充能并在开箱放匕首，是后期救人质变；永恒之盘/以太/铁盾按强开、距离与物理压力替换。驯兽术要引导，先确认对面打断。'},
 'pugna': {'core': ['arcane-boots', 'aether-lens', 'glimmer-cape', 'blink-dagger', 'black-king-bar'],
           'sit': ['aghanims-shard', 'aghanims-scepter', 'aeon-disk', 'euls-scepter', 'octarine-core'],
           'early': ['null-talisman', 'magic-wand'],
           'note': '法系推进/克施法：秘法鞋、以太、微光、跳刀、BKB。幽冥爆轰对建筑 65%，是推塔主轴；衰老先手把目标变虚无并放大魔法伤害，接爆轰/生命汲取；BKB 保 10 '
                   '秒汲取不被打断，微光补魔抗与隐身。魔晶让生命汲取可对幽冥守卫施放并折射到周围英雄，是团战升级；神杖给任意技能额外充能，永恒之盘/尤尔/玲珑心按强开、解状态与冷却替换。生命汲取对友军会让自己吃等量魔法伤害，但不致死。'},
 'death-prophet': {'core': ['boots-of-travel', 'euls-scepter', 'black-king-bar', 'shivas-guard', 'blink-dagger'],
                   'sit': ['aghanims-scepter', 'aeon-disk', 'scythe-of-vyse', 'octarine-core', 'consecrated-wraps'],
                   'early': ['bottle', 'null-talisman'],
                   'note': '推进/持续团战：远行鞋、尤尔、BKB、希瓦、跳刀。驱使恶灵 40 秒，物理伤害并按 25% 回血，拆塔时先逼控制；尤尔解状态/留人，BKB '
                           '保开大窗口，希瓦补护甲与范围减速，跳刀接沉默先手。神杖让吸魂巫术偷攻速并附加最大生命伤害，是打物理核的后期升级；圣化护服/永恒之盘/羊刀/玲珑心按爆发、强开、单点与冷却替换。大招 125~145 '
                           '秒空窗，别在第一波没摸到塔时交。'},
 'tiny': {'core': ['power-treads', 'blink-dagger', 'harpoon', 'black-king-bar', 'daedalus'],
          'sit': ['silver-edge', 'assault-cuirass', 'satanic', 'heart-of-tarrasque', 'abyssal-blade'],
          'early': ['bottle', 'soul-ring'],
          'note': '爆发/推塔：动力鞋、跳刀、鱼叉、BKB、代达罗斯。山崩接投掷是主爆发，鱼叉把目标拉进山崩范围并补攻速/连击；抓树让攻击带 300 射程与溅射，代达罗斯暴击可放大溅射，BKB '
                  '保连招不被断。银影破被动/隐身，强袭补攻速护甲，撒旦/恐鳌拉续航，深渊处理免控核心。长大减 35% 攻速，别裸堆攻速；投掷对减益免疫只能施放、不能搬运/伤害。'},
 'kez': {'core': ['power-treads', 'desolator', 'aghanims-scepter', 'black-king-bar', 'daedalus'],
         'sit': ['blink-dagger', 'linkens-sphere', 'monkey-king-bar', 'eye-of-skadi', 'satanic'],
         'early': ['wraith-band', 'magic-wand'],
         'note': '双形态敏捷核心：动力鞋、黯灭、神杖、BKB、代达罗斯。黯灭减甲放大长刀叠加流血与普攻；神杖让切换后首个技能不连坐对面武器冷却，是连招核心；BKB '
                 '保进场，代达罗斯放大暴击与流血。跳刀/林肯/金箍棒/斯嘉蒂/撒旦按切入、点名、闪避、减速与续航替换；魔晶让长刀刺中吸血、背刺眩晕，是抓单升级。双钗招架只挡指定方向，别当无敌。'}}
)

REVIEWED |= set(MANUAL)


REVIEW_DATES.update({
 'arc-warden': '2026-12-09',
 'batrider': '2026-12-09',
 'winter-wyvern': '2026-12-09',
 'marci': '2026-12-09',
 'bloodseeker': '2026-12-09',
 'lycan': '2026-12-09',
 'tusk': '2026-12-09',
 'timbersaw': '2026-12-09',
 'shadow-demon': '2026-12-09',
 'beastmaster': '2026-12-09',
})

MANUAL.update(
{'arc-warden': {'core': ['boots-of-travel', 'mjollnir', 'orchid-malevolence', 'aghanims-shard', 'blink-dagger'],
                'sit': ['bloodthorn', 'hurricane-pike', 'manta-style', 'black-king-bar', 'scythe-of-vyse'],
                'early': ['bottle', 'wraith-band'],
                'note': '分身/磁场/全球：远行鞋、雷神之锤、紫怨、魔晶、跳刀。复制体可独立使用基础技能与物品且冷却分开，所以雷神/紫怨/跳刀能形成双份压力；魔晶给复制体奥术/急速/隐身神符，落地即能打一套且不触发神符灌注。磁场给攻速并对场外攻击闪避，乱流只打落单目标，先逼对手分散。血棘是紫怨升级，长戟/幻影斧/BKB/羊刀按驱散、保命与单点替换；本体与复制体都怕被集火，别把分身当第二条命。'},
 'batrider': {'core': ['tranquil-boots', 'blink-dagger', 'black-king-bar', 'force-staff', 'drum-of-endurance'],
              'sit': ['aghanims-scepter', 'witch-blade', 'aether-lens', 'linkens-sphere', 'consecrated-wraps'],
              'early': ['bottle', 'null-talisman'],
              'note': '先手/拉人/飞行：静谧、跳刀、BKB、原力、战鼓。粘性燃油叠满后放大蝙蝠的后续伤害并压转身，火焰飞行穿地形找角度，燃烧枷锁拖回目标；跳刀/原力负责进场与退场，BKB '
                      '防被秒控，战鼓给团队追击。神杖可多抓一名附近友军，属于后期团战升级；巫术之刃、以太、林肯、圣化护服按输出、距离、点名与魔法爆发替换。枷锁会被传送/闪烁打断，拉人前先确认队友能接。'},
 'winter-wyvern': {'core': ['power-treads', 'blink-dagger', 'force-staff', 'glimmer-cape', 'aeon-disk'],
                   'sit': ['aether-lens', 'refresher-orb', 'linkens-sphere', 'lotus-orb', 'consecrated-wraps'],
                   'early': ['bloodslinger'],
                   'note': '治疗/控制/保人：动力鞋、跳刀、原力、微光、永恒之盘。极寒之拥把友军冻住并阻隔一切物理伤害，但目标是静止的，别用它躲魔法爆发；碎裂冲击打目标周围而不是目标本身，寒冬诅咒先驱散再冻结，附近敌人转而攻击被冻队友。跳刀找诅咒角度，微光/原力/永恒之盘形成多层救人，以太/刷新/林肯/莲花/圣化护服按距离、双大、点名与魔抗替换。诅咒期间只有寒冬飞龙或她控制的单位能伤害被冻目标。'},
 'marci': {'core': ['phase-boots', 'black-king-bar', 'blink-dagger', 'pavise', 'solar-crest'],
           'sit': ['abyssal-blade', 'nullifier', 'aghanims-scepter', 'glimmer-cape', 'aghanims-shard'],
           'early': ['bottle', 'helm-of-the-dominator'],
           'note': '机动/爆发/护人：相位、BKB、跳刀、铁盾、炎阳。护卫术被动给吸血与攻击，套给友军时共享 75% 加成并生成共用护盾，玛西打英雄可回填护盾；回身踢可带友军并给 25% '
                   '移速，怒拳破是短打窗口，连段间有 1.5 秒不能普攻，别在这段硬追。BKB '
                   '保进场，铁盾/炎阳保队友；深渊、否决、神杖、微光、魔晶按控制、驱散、沉默脉冲、救人、先手替换。神杖会弱驱散自身并让技能脉冲沉默，魔晶让回身踢可对敌人施放。'},
 'bloodseeker': {'core': ['phase-boots', 'mjollnir', 'black-king-bar', 'aghanims-shard', 'blink-dagger'],
                 'sit': ['manta-style', 'butterfly', 'aghanims-scepter', 'abyssal-blade', 'sange-and-yasha'],
                 'early': ['magic-wand', 'wraith-band'],
                 'note': '攻速/全球/反隐：相位、雷神、BKB、魔晶、跳刀。血怒以每秒失血换攻速与技能增强，魔晶让血怒中的攻击附加目标最大生命纯粹伤害；焦渴按敌人缺失生命给移速，低于 25% '
                         '还给视野与真视；割裂按移动距离结算，跳刀先手后逼对方不能跑。雷神补刷钱与链电，BKB '
                         '防被控，幻影斧只做驱散与属性，蝴蝶/神杖/深渊/散夜按闪避、双割裂、免控与状态抗性替换。血怒持续掉血，残血别硬开。'},
 'lycan': {'core': ['power-treads', 'aghanims-shard', 'assault-cuirass', 'black-king-bar', 'nullifier'],
           'sit': ['aghanims-scepter', 'blink-dagger', 'harpoon', 'scythe-of-vyse', 'armlet-of-mordiggian'],
           'early': ['helm-of-the-dominator', 'wraith-band'],
           'note': '召唤/推进/变身：动力鞋、魔晶、强袭、BKB、否决。野性驱使同时加狼人与所有受控单位，狼群猎手靠受控单位叠标记打额外伤害并回血；变身给 550 '
                   '移速与暴击且不被减速，拆塔时先开。魔晶增加精灵狼并给相位/闪避/攻速主动，统御头盔是前期拿野怪节奏，强袭放大召唤物攻速。神杖饿狼撕咬让友军获得变身并计入狼群猎手，跳刀/鱼叉/羊刀/臂章按切入、留人、单点与力量替换；变身 '
                   'CD 长，别为空塔交。'},
 'tusk': {'core': ['phase-boots', 'blink-dagger', 'euls-scepter', 'black-king-bar', 'aghanims-scepter'],
          'sit': ['force-staff', 'aeon-disk', 'solar-crest', 'lotus-orb', 'consecrated-wraps'],
          'early': [],
          'note': '控制/先手/护盾：相位、跳刀、尤尔、BKB、神杖。寒冰碎片落地生成障碍，雪球可带友军并随卷入人数增加伤害/眩晕，摔角行家让敌人被普攻时吃额外物理，海象神拳把目标打浮空。跳刀接雪球/碎片，尤尔解状态并做第二段控制，BKB '
                  '保连招，神杖给海象飞踢做位移/救人。原力、永恒之盘、炎阳、莲花、圣化护服按救人、强开、团队与魔抗替换。雪球被打断会落地，先看对面打断。'},
 'timbersaw': {'core': ['phase-boots', 'kaya-and-sange', 'black-king-bar', 'blink-dagger', 'shivas-guard'],
               'sit': ['heart-of-tarrasque', 'scythe-of-vyse', 'euls-scepter', 'aghanims-scepter', 'lotus-orb'],
               'early': ['soul-ring', 'bracer'],
               'note': '肉/法伤/克制高甲：相位、散慧对剑、BKB、跳刀、希瓦。活性护甲按受攻击叠甲与回血，英雄攻击 4 '
                       '倍；死亡旋风削主属性，砍树还能加伤，伐木锯链必须挂树，锯齿飞轮按目标缺失生命加深减速并持续耗蓝。散慧对剑同时给力量、智力、法伤、回蓝与法力消耗降低，是伐木机最顺的混合升级；BKB '
                       '防被控，希瓦补甲与减速。恐鳌、羊刀、尤尔、神杖、莲花按持续回复、单点、解状态、护盾与驱散替换；没树时锯链不能用。'},
 'shadow-demon': {'core': ['arcane-boots', 'blink-dagger', 'aether-lens', 'aghanims-scepter', 'pavise'],
                  'sit': ['aeon-disk', 'glimmer-cape', 'solar-crest', 'force-staff', 'consecrated-wraps'],
                  'early': [],
                  'note': '干扰/净化/幻象：秘法、跳刀、以太、神杖、铁盾。崩裂禁锢放逐目标并在回归时生成两个受控幻象，可对友军用于救人；暗影剧毒按层数 1/2/4/8/16 '
                          '倍结算，散播把目标所受伤害分享给周围；邪恶净化驱散增益并减速，伤害在结束时结算。以太拉距离，跳刀找禁锢/净化角度，神杖给净化破坏与充能，铁盾挡物理。永恒之盘/微光/炎阳/原力/圣化护服按强开、救人、团队与魔抗替换；禁锢期间目标不可选中，别把队友爆发打空。'},
 'beastmaster': {'core': ['arcane-boots', 'black-king-bar', 'blink-dagger', 'aghanims-scepter', 'assault-cuirass'],
                 'sit': ['refresher-orb', 'nullifier', 'scythe-of-vyse', 'orchid-malevolence', 'pipe-of-insight'],
                 'early': ['helm-of-the-dominator', 'bottle'],
                 'note': '召唤/光环/控制：秘法、BKB、跳刀、神杖、强袭。野性之斧会让兽王和其单位对该目标伤害加深，召唤物与野性之心提供持续物理压力；原始咆哮清出通道、击退并给兽王与召唤物加速。秘法撑蓝，跳刀先手，BKB '
                         '保咆哮，神杖/强袭放大团战与召唤物输出。刷新球打双咆哮，否决/羊刀/紫怨/烟斗按驱散、单点、沉默与魔法爆发替换。没有召唤物时兽王输出明显下降，推塔前先补召唤。'}}
)

REVIEWED |= set(MANUAL)

REVIEW_DATES.update({
 'doom': '2026-12-09',
 'alchemist': '2026-12-09',
 'oracle': '2026-12-09',
 'keeper-of-the-light': '2026-12-09',
 'enigma': '2026-12-09',
 'io': '2026-12-09',
 'enchantress': '2026-12-09',
 'phoenix': '2026-12-09',
 'muerta': '2026-12-09',
 'dark-seer': '2026-12-09',
})

MANUAL.update(
{'doom': {'core': ['phase-boots', 'blink-dagger', 'black-king-bar', 'shivas-guard', 'aghanims-shard'],
          'sit': ['radiance', 'aghanims-scepter', 'overwhelming-blink', 'heart-of-tarrasque', 'refresher-orb'],
          'early': ['bracer'],
          'note': '末日/禁疗/肉核：相位、跳刀、BKB、希瓦、魔晶。吞噬魔晶给充能并能吃远古，野怪技能额外 15% 范围与 40% 技能增强，是中期节奏点；末日弱驱散并禁疗，阎刃 0.66 秒眩晕可断引导，焦土跟随自身。跳刀受伤即断 3 秒，开团前别吃无谓伤害；辉耀/神杖/压倒性闪烁/恐鳌/刷新按刷钱、破坏光环、先手与双大替换。神杖让末日带破坏并扩散给周围友军。'},
 'alchemist': {'core': ['phase-boots', 'radiance', 'blink-dagger', 'black-king-bar', 'aghanims-scepter'],
               'sit': ['assault-cuirass', 'abyssal-blade', 'overwhelming-blink', 'orchid-malevolence', 'bloodthorn'],
               'early': ['soul-ring'],
               'note': '刷钱/变身/养A：相位、辉耀、跳刀、BKB、神杖。灵魂之戒补酸雾与变身前蓝量，辉耀约 20 分钟决定刷钱曲线；化学狂暴降攻击间隔并回血，变身 0.35 秒可躲弹道/眩晕。神杖给队友并叠攻击与贪魔金钱，优先给最吃神杖的队友；强袭/深渊/压倒性闪烁/紫怨/血棘按物理、免控、先手与沉默替换。不稳定化合物蓄满 5 秒，过 5.5 秒自爆。'},
 'oracle': {'core': ['arcane-boots', 'blink-dagger', 'aether-lens', 'glimmer-cape', 'ghost-scepter'],
            'sit': ['aeon-disk', 'force-staff', 'aghanims-scepter', 'solar-crest', 'holy-locket'],
            'early': [],
            'note': '治疗/净化/保人：秘法、跳刀、以太、微光、幽魂。虚妄之诺强驱散并延迟结算，结束治疗 +100%，先贴涤罪之焰/天命之雨再给大；命运敕令缴械并 +100% 魔抗，可保队友也可限制物理核；气运之末对友军只驱散。卫士胫甲是秘法鞋的团队升级，需要群体回复时替换秘法，不双列；永恒之盘/原力/神杖/炎阳/圣洁吊坠按强开、救人、距离与治疗增幅替换。'},
 'keeper-of-the-light': {'core': ['boots-of-travel', 'octarine-core', 'force-staff', 'spirit-vessel', 'orchid-malevolence'],
                         'sit': ['scythe-of-vyse', 'black-king-bar', 'aghanims-scepter', 'glimmer-cape', 'euls-scepter'],
                         'early': [],
                         'note': '回蓝/清线/全球：远行鞋、玲珑心、原力、灵魂之瓮、紫怨。查克拉回蓝并减基础技能冷却，冲击波蓄力越久越痛，灵魂形态让灵魂单独施法并治疗友军；致盲击退并降命中，灵光牵引。远行鞋负责分带回防，玲珑心压冷却，原力/微光/以太保人。羊刀/BKB/神杖/微光/尤尔按单点、法系爆发、治疗与解状态替换；神杖具体升级当前技能库未标清，保留为公开后期样本位，未核清前不当必出。'},
 'enigma': {'core': ['tranquil-boots', 'blink-dagger', 'black-king-bar', 'aghanims-scepter', 'aghanims-shard'],
            'sit': ['shivas-guard', 'octarine-core', 'refresher-orb', 'spirit-vessel', 'linkens-sphere'],
            'early': ['drum-of-endurance'],
            'note': '团控/召唤/黑洞：静谧、跳刀、BKB、神杖、魔晶。魔晶延长憎恶眩晕并在每次眩晕于目标身边生成虚灵，是中期控场升级；恶魔召唤虚灵攻击 6 次分裂并回满，午夜凋零按当前生命 4/6/8/10%。跳刀 BKB 保黑洞 4 秒引导，神杖给黑洞按最大生命每秒伤害与 1000 范围牵引；希瓦/玲珑心/刷新/灵魂之瓮/林肯按护甲、冷却、双大、反治疗与点名替换。战鼓前期给团队移速攻速。'},
 'io': {'core': ['tranquil-boots', 'aghanims-scepter', 'black-king-bar', 'shivas-guard', 'aghanims-shard'],
        'sit': ['mjollnir', 'satanic', 'daedalus', 'scythe-of-vyse', 'euls-scepter'],
        'early': ['helm-of-the-dominator', 'soul-ring'],
        'note': '连接/传送/增益：静谧、神杖、BKB、希瓦、魔晶。羁绊按艾欧回复的 55/75/95/115% 传递给友军，魔晶让羁绊触碰敌人造成伤害并按伤害回复生命；幽魂撞英雄爆炸，神杖每秒被动生成幽魂并减速；降临 12 秒后返回，传送前先确认队友落点。过载同时给艾欧与羁绊友军攻速/技能增强/最大生命回复。雷神/撒旦/代达罗斯/羊刀/尤尔按输出、续航、单点与解状态替换。'},
 'enchantress': {'core': ['power-treads', 'aghanims-scepter', 'hurricane-pike', 'solar-crest', 'drum-of-endurance'],
                 'sit': ['black-king-bar', 'blink-dagger', 'assault-cuirass', 'glimmer-cape', 'pavise'],
                 'early': ['bloodslinger'],
                 'note': '魅惑/推进/远程：动力鞋、神杖、飓风长戟、炎阳、战鼓。魅惑对英雄减速并给自身与受控单位 +50~200 攻击距离，神杖可同时控制多个非英雄；推进按距离最多 +20% 伤害且对幻象双倍，不可侵犯降攻速 110/160/210，自然之助群体治疗。原力与长戟同链，只保留长戟；战鼓给推进与团队攻速，炎阳/铁盾保核心。BKB/跳刀/强袭/微光/铁盾按控制、先手、物理与救人替换。'},
 'phoenix': {'core': ['tranquil-boots', 'shivas-guard', 'spirit-vessel', 'aghanims-shard', 'pavise'],
             'sit': ['solar-crest', 'refresher-orb', 'aeon-disk', 'scythe-of-vyse', 'aghanims-scepter'],
             'early': ['bracer'],
             'note': '治疗/AOE/重生：静谧、希瓦、灵魂之瓮、魔晶、铁盾。魔晶同时让烈日炙烤可在超新星期间施放、烈火精灵变充能；超新星 6 秒后爆炸并满血满蓝、刷新全部技能，非英雄/幻象只打 25% 恒星生命。烈日炙烤每秒耗 5% 生命、按目标最大生命增伤/治疗，消逝之光按自身缺失生命打周围。希瓦/炎阳/刷新/永恒之盘/羊刀/神杖按护甲、团队、双大、强开、单点与共生替换。'},
 'muerta': {'core': ['power-treads', 'mjollnir', 'mask-of-madness', 'hurricane-pike', 'black-king-bar'],
            'sit': ['blink-dagger', 'daedalus', 'silver-edge', 'satanic', 'monkey-king-bar'],
            'early': ['falcon-blade', 'null-talisman'],
            'note': '远程/混伤/虚无：动力鞋、雷神、疯狂面具、飓风长戟、BKB。越界 8 秒把攻击转魔法并获得 70/85/100% 基础攻击加成，虚无中可攻击虚无目标；神枪在手可对第二目标再射一枪；幽魂子弹把敌人虚无 2.25 秒并加深魔法伤害，弹无虚发跳弹恐惧。猎鹰战刃补前期 200 血/1.8 回蓝/14 攻，是占线过渡；原力与长戟同链，只保留长戟。跳刀/代达罗斯/银影/撒旦/金箍棒按切入、暴击、破被动、续航与闪避替换；开疯狂面具前先确认不需要交技能。'},
 'dark-seer': {'core': ['arcane-boots', 'shivas-guard', 'blink-dagger', 'aghanims-shard', 'black-king-bar'],
               'sit': ['aghanims-scepter', 'scythe-of-vyse', 'linkens-sphere', 'octarine-core', 'aeon-disk'],
               'early': ['helm-of-the-dominator', 'null-talisman'],
               'note': '加速/幻象/团控：秘法、希瓦、跳刀、魔晶、BKB。真空聚拢并打断，离子外壳给召唤物/队友烫周围，奔腾给 550 移速与相位并免疫减速，魔晶在身后留减速伤害路径；复制之墙生成 70/80/90% 攻击、200% 承伤的敌方幻象，普通一拳按 3 秒移动距离最多 400 伤害/1.25 秒眩晕。统御头盔前期拿野怪配合离子外壳，希瓦/跳刀/BKB 保团战；神杖/羊刀/林肯/玲珑心/永恒之盘按幻象、单点、点名、冷却与强开替换。'}}
)

REVIEW_DATES.update({'clockwerk': '2026-12-09',
 'bane': '2026-12-09',
 'pangolier': '2026-12-09',
 'earth-spirit': '2026-12-09',
 'elder-titan': '2026-12-09',
 'largo': '2026-12-09',
 'leshrac': '2026-12-09',
 'treant-protector': '2026-12-09',
 'brewmaster': '2026-12-09',
 'visage': '2026-12-09'})

MANUAL.update(
{'clockwerk': {'core': ['tranquil-boots', 'essence-distiller', 'blink-dagger', 'force-staff', 'euls-scepter'],
               'sit': ['black-king-bar', 'aeon-disk', 'glimmer-cape', 'solar-crest', 'aghanims-shard'],
               'early': [],
               'note': '先手/齿轮/钩爪：静谧、精之灵器、跳刀、原力、尤尔。弹幕冲击持续 10.5 秒、每 0.7 秒打断并眩晕，被控后仍继续；能量齿轮困人，撞轮掉血掉蓝并把 50% 烧蓝转成伤害，齿轮被打 2 次会碎；照明火箭给全球 6 秒视野；钩爪 '
                       '1.2~1.6 '
                       '秒眩晕并把自己拉过去。精之灵器补甲/蓝/回蓝并可给队友或敌人挂持续效果，静谧撑续航；跳刀与钩爪双先手，原力把敌人顶进齿轮或救队友，尤尔解状态/留人。BKB/永恒之盘/微光/炎阳/魔晶按免控、强开、救人、团队攻速与机动替换；魔晶对应喷气背包，但技能库未标获取来源，先按样本位不写成必出。'},
 'bane': {'core': ['arcane-boots', 'aghanims-scepter', 'aether-lens', 'blink-dagger', 'ghost-scepter'],
          'sit': ['glimmer-cape', 'force-staff', 'aeon-disk', 'pavise', 'aghanims-shard'],
          'early': [],
          'note': '单体控制/削攻/睡：秘法、神杖、以太、跳刀、幽魂。虚弱降 55~70% 攻击力与 30% 施法距离，并造成 '
                  '12~30/秒纯粹伤害；蚀脑造成纯粹伤害并回血，魔晶把它变成范围技能但次级目标治疗降低；噩梦首秒无敌，目标被直接攻击会把睡眠转移给攻击者；魔爪持续 4.75~5.75 秒、每 0.5 秒造成 70~150 纯粹伤害并按目标最大魔法 '
                  '5%/秒抽蓝，神杖降冷却并生成两个同样施放魔爪的幻象、伤害不叠加。秘法/以太撑蓝和距离，跳刀/幽魂保引导；微光/原力/永恒之盘/铁盾/魔晶按救人、强开、物理爆发与范围蚀脑替换。'},
 'pangolier': {'core': ['power-treads', 'diffusal-blade', 'blink-dagger', 'aghanims-shard', 'aghanims-scepter'],
               'sit': ['shivas-guard', 'octarine-core', 'linkens-sphere', 'refresher-orb', 'nullifier'],
               'early': ['bottle'],
               'note': '机动/群控/物理：动力鞋、散失、跳刀、魔晶、神杖。虚张声势冲 575~800 并刺 4 次，每次 25~100 且只吃 60% 物品威力；甲盾冲击命中英雄给 60~240 全伤害护盾 6 秒；幸运一击 17% 概率减 '
                       '35~140 攻速与 2~8 甲；地雷滚滚 10~12 秒、按 80% 攻击力造成伤害、1.2 秒眩晕，同目标要等上次眩晕结束才会再晕。魔晶对应卷土重来：减益免疫、80% '
                       '魔抗、可转向，能在地雷滚滚中暂停并接甲盾冲击；技能库未标获取来源，按公开 mid 67 放核心。散失烧蓝配合四次刺击，跳刀/神杖扩先手；希瓦/玲珑心/林肯/刷新/否决按护甲、冷却、点名、双大与驱散替换。'},
 'earth-spirit': {'core': ['power-treads', 'spirit-vessel', 'black-king-bar', 'kaya-and-sange', 'shivas-guard'],
                  'sit': ['aghanims-scepter', 'octarine-core', 'refresher-orb', 'blink-dagger', 'linkens-sphere'],
                  'early': ['bottle'],
                  'note': '游走/控制/力量法核：动力鞋、灵魂之瓮、BKB、散慧对剑、希瓦。巨石冲击击飞 500~800、对残岩 2000，撞人造成 110~320 伤害并减速 40%；巨石翻滚伤害 60~90 + 100% '
                          '力量，经过残岩距离翻倍、速度 1600，眩晕 0.3~0.9 秒再延长同值；地磁之握拉残岩或友军，路径沉默 2.3~3.5 秒；磁化 40/80/120 每秒、持续 6 '
                          '秒，残岩爆炸会刷新。灵魂之瓮反治疗，散慧对剑给力量/法伤/减速抗，希瓦补甲与光环；魔晶/神杖/玲珑心/刷新/跳刀按冷却、团战、双磁化与先手替换。'},
 'elder-titan': {'core': ['tranquil-boots', 'drum-of-endurance', 'aghanims-scepter', 'solar-crest', 'pavise'],
                 'sit': ['glimmer-cape', 'force-staff', 'euls-scepter', 'lotus-orb', 'aghanims-shard'],
                 'early': ['bracer'],
                 'note': '减甲/团控/光环：静谧、战鼓、神杖、炎阳、铁盾。回音重踏引导 1.7 秒，睡 2~4.4 秒，超过 100~250 伤害会提前唤醒；灵体游魂穿人 50 伤害，每伤害一个单位回归时给攻击与移速，英雄给 17~80 攻击与 '
                         '4~7% 移速；自然秩序削 40~100% 基础护甲（以本体为中心）与基础魔抗（以游魂为中心）；裂地 2.7182 秒后按最大生命 34/42/50% 造成一半魔法一半物理并减速 '
                         '40~50%。神杖让游魂每碰一名英雄给减益免疫与魔抗（具体秒数技能库未解析），战鼓/炎阳/铁盾撑团队与保人；微光/原力/尤尔/莲花/魔晶按救人、位移、解状态、反弹与自然秩序叠层替换。'},
 'largo': {'core': ['phase-boots', 'aghanims-shard', 'kaya-and-sange', 'meteor-hammer', 'black-king-bar'],
           'sit': ['lotus-orb', 'aghanims-scepter', 'linkens-sphere', 'shivas-guard', 'scythe-of-vyse'],
           'early': ['soul-ring', 'bracer'],
           'note': '治疗/拉人/乐曲增益：相位、魔晶、散慧对剑、陨星锤、BKB。动人之舐拉敌人 235~325、友军 375，并做弱驱散，击杀或驱散后给 2.5~10 生命恢复 8 秒；蛙力千钧 4~7 跳、每跳 36~72 伤害与 0.1 秒眩晕、30% '
                   '减速；灵呱一闪降 15% 魔耗，5 秒内回响 25~40% 伤害，只在 2000 距离内生效，每次耗蓝还会缩短 0.5 秒；两栖狂想曲期间被缴械但可用物品，按节拍弹 3 首曲子，4~6 层律动给 2~4 '
                   '甲。魔晶让安可的增益也给自己，神杖每拍可弹两首；莲花/林肯/希瓦/羊刀按救人、点名、护甲与单点替换。'},
 'leshrac': {'core': ['arcane-boots', 'blink-dagger', 'kaya-and-sange', 'black-king-bar', 'bloodstone'],
             'sit': ['shivas-guard', 'veil-of-discord', 'euls-scepter', 'scythe-of-vyse', 'overwhelming-blink'],
             'early': ['bottle'],
             'note': '法系 AOE/推进/持续输出：秘法、跳刀、散慧对剑、BKB、血精石。撕裂大地 0.35 秒后造成 1.7 秒眩晕，魔晶会在同点重复；恶魔敕令 40 次纯粹爆炸并打建筑，周围敌人越少单体吃得越多；闪电风暴跳 5~11 次、75% '
                     '减速；脉冲新星 80/130/180 每秒且每秒耗 20/40/60 '
                     '蓝。散慧对剑给法伤/力量/减速抗，血精石给法术吸血与技能易伤光环；秘法/魔瓶撑蓝，跳刀先手。希瓦/纷争/尤尔/羊刀/压倒性闪烁按护甲、易伤、解状态、单点与超距先手替换；神杖具体升级未在技能库标清，不当必出。'},
 'treant-protector': {'core': ['arcane-boots', 'blink-dagger', 'force-staff', 'essence-distiller', 'pavise'],
                      'sit': ['aghanims-scepter', 'solar-crest', 'euls-scepter', 'lotus-orb', 'refresher-orb'],
                      'early': [],
                      'note': '保人/视野/团控：秘法、跳刀、原力、精之灵器、铁盾。自然卷握藤蔓持续 9~12 秒、35~80 每秒、25~40% 减速；寄生种子由攻击触发，缠绕并缴械 0.75~1.5 秒，2 次脉冲最多治 5 名友军、按伤害 '
                              '10~25% 转化；活体护甲持续 12 秒，60~120 格挡每次被打降 20，低于 10 的伤害不触发，并每秒回 4~13；疯狂生长 3~5 秒缠绕、95 '
                              '每秒，穿减益免疫但目标获得减益免疫会挣脱。跳刀/原力先手或救人，精之灵器补甲/蓝与持续回复；神杖/炎阳/尤尔/莲花/刷新按变大推进、团队攻速、解状态、反弹与双大替换。'},
 'brewmaster': {'core': ['phase-boots', 'aghanims-scepter', 'blink-dagger', 'assault-cuirass', 'refresher-orb'],
                'sit': ['black-king-bar', 'aeon-disk', 'spirit-vessel', 'orchid-malevolence', 'octarine-core'],
                'early': ['bracer'],
                'note': '分身/团控/酒：相位、神杖、跳刀、强袭、刷新。雷霆一击 400 半径、20~50% 移速与攻速减速；余烬佳酿 24~36% 减速，受到魔法或纯粹伤害会被点燃并延长 3 秒，总燃烧 '
                        '75~300；醉拳可切大地/狂风/烈火，施法后浸酒 5 秒、威力 150%，再施法延 2 秒，结束后大醉 9 秒；元素分离 16~24 '
                        '秒，三元素任一存活即可重生，大地继承光环与真视、烈火有相位。神杖提升元素等级并让分身开场浸酒、可提前结束，具体等级差技能库未解析。跳刀/强袭/刷新保先手与双分身，BKB/永恒之盘/灵魂之瓮/紫怨/玲珑心按免控、强开、反治疗、沉默与冷却替换。'},
 'visage': {'core': ['tranquil-boots', 'drum-of-endurance', 'aghanims-shard', 'assault-cuirass', 'aghanims-scepter'],
            'sit': ['orchid-malevolence', 'bloodthorn', 'scythe-of-vyse', 'pipe-of-insight', 'black-king-bar'],
            'early': ['null-talisman'],
            'note': '召唤/爆发/肉：静谧、战鼓、魔晶、强袭、神杖。黄泉颤抖吸 12~30% 移速与 40~70 攻速，分给维萨吉和 900 内佣兽；灵魂超度在 1800 内英雄受伤超过 100 时积能，最多 3~6 层，20 基础 +70/层；陵卫斗篷 '
                    '4 层、每层减 8~20%，最高 32~80%，佣兽共享；佣兽 450~750 血、25~75 攻、430 移速，石像 6 秒无敌并 375 范围眩晕。魔晶让本体也能石像化，6 秒无敌并回 25% '
                    '生命；神杖强化静如古墓的移速/攻击/隐身。战鼓/强袭放大佣兽物理，紫怨/血棘/羊刀/烟斗/BKB 按沉默、单点、魔法防御与免控替换。'}}
)

REVIEW_DATES.update({'chen': '2026-12-09', 'lone-druid': '2026-12-09'})

MANUAL.update({
 'chen': {
     'core': ['guardian-greaves', 'solar-crest', 'pavise', 'pipe-of-insight', 'vladmirs-offering'],
     'sit': ['aghanims-scepter', 'force-staff', 'glimmer-cape', 'drum-of-endurance', 'aghanims-shard'],
     'early': ['bloodslinger', 'arcane-boots'],
     'note': '召唤/治疗/全球：卫士胫甲、炎阳、铁盾、烟斗、弗拉基米尔祭品。秘法鞋是卫士胫甲组件，只占一个核心鞋位；祭品 1200 光环给陈的召唤物 +20% 吸血/+18% 攻击力/+1 甲，配合神力恩泽回复与炎阳/铁盾保人。赎罪降攻并给友军攻速，神圣劝化控野怪/小兵、对自身施放可全球召回，上帝之手全球先大治疗再持续 10 秒。神杖把上帝之手改为持续施法并给附近友军减益免疫/魔抗（具体秒数技能库未解析），魔晶可劝化远古、数量随大招 1/2/3。BKB/强袭/微光/原力/战鼓按魔法爆发、物理、救人、位移与团队节奏替换。'},
 'lone-druid': {
     'core': ['power-treads', 'mjollnir', 'aghanims-scepter', 'black-king-bar', 'silver-edge'],
     'sit': ['blink-dagger', 'butterfly', 'monkey-king-bar', 'aghanims-shard', 'abyssal-blade'],
     'early': ['orb-of-corrosion'],
     'note': '召唤熊/推塔/肉：动力鞋、雷神、神杖、BKB、银影。雷神放熊身上补攻速与链电，神杖让本体/熊转移装备（6 秒 CD，商店附近免冷却），银影给破被动与切入；熊灵 1500 血、25% 魔抗、可带装备，死亡反噬本体 20% 最大生命，离本体 1100 外不能攻击。缠绕之根 5 层触发 1.2~2.4 秒缠绕，灵魂链接共享移速/吸血，真熊形态 +甲/+血/+攻。魔晶野蛮咆哮加弱驱散并给友军移速/攻速，且在本体与熊之间复制；深渊主动穿减益免疫补硬控，跳刀/蝴蝶/金箍棒按切入、闪避与必中替换，散失/斯嘉蒂按蓝量依赖与减速替换。'},
})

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
            "black-king-bar": "黑皇杖 窗口 9→8→7 秒，开之前先想清楚要拿什么。",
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
                "reviewed_at": REVIEW_DATES.get(hid, "2026-12-08") if hid in REVIEWED else None,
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
