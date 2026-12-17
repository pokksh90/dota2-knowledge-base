# Dota2 专业知识库（LLM 可消费 · 三层可回溯）

一份面向大语言模型（LLM）应用的**结构化刀塔（Dota 2）领域知识库**。全部内容为公开通用的游戏知识与可复现的逻辑推导，不包含任何个人数据、玩家隐私或非公开信息。

设计取向只有一条：**不堆结论，先给规则，再由规则推出结论**。每条结论都能讲清「为什么」。

---

## 三层架构

```
① 公理层  rules.json      对局结构与底层机制：目标与人数、地图建筑、成长体系、伤害计算、护甲/魔抗、经济经验、视野与先手
        ↓  纯逻辑推导
② 定理层  inference.json  由公理推出的洞察：每条含 前提 → 推导 → 结论 → 应用，并标注 confidence
        ↓  落地到具体对象
③ 应用层  heroes / items / matchups / tactics      英雄定位、装备出装、克制搭配、战术节奏
```

- **`confidence` 分级**：`verified`（公式确定、推导可数学验证）、`reasoned`（逻辑成立但含定性假设）、`assumption`（假设较强，需实测）。
- **为什么这样分层**：网上攻略给的是结论，无法判断对错。把结论反推回底层规则——能从公理推出的才可信；推不出的标为待验证。既能自证正确，也能推出攻略里没有的推论。

## 目录结构

```
├── README.md                 # 说明：项目说明、字段契约、审计口径与各轮记录
├── index.json                # 索引：版本、板块、条目数、数据源、状态
├── backlog.json              # 进度：完善进度清单与运行记录
├── docs/                     # 知识库静态站（GitHub Pages 可直接用 /docs）
│   ├── .nojekyll             # 配置：让 GitHub Pages 跳过 Jekyll 处理
│   ├── README.md             # 说明：静态站说明与重建方法
│   ├── index.html            # 生成物：单文件页面（由 docs/build.py 生成）
│   ├── build.py              # 构建：只读 knowledge-base JSON 重建页面
│   └── template.html         # 模板：页面模板
├── schema/
│   └── knowledge-schema.json # 契约：各数据文件的字段契约（JSON Schema）
├── data/
│   ├── rules.json            # 数据：① 公理层：65 条底层机制（对局结构+机制细节）
│   ├── inference.json        # 数据：② 定理层：724 条可回溯推导
│   ├── heroes.json           # 数据：③ 英雄与定位（含 aliases 绰号）
│   ├── items.json            # 数据：③ 装备与出装（含 counter_targets 装备→英雄克制）
│   ├── hero_builds.json      # 数据：③ 英雄专属出装基准（127/127，前期/核心/情境）
│   ├── matchups.json         # 数据：③ 克制与搭配（555 条）
│   ├── matchup_stats.json    # 数据：③ 对位公开统计（校验克制结论的弱证据，patch pending）
│   ├── patch_stats.json      # 数据：③ 当前版本公开胜率/强度分档（127 英雄）
│   ├── tactics.json          # 数据：③ 战术与节奏（含 3 人以上阵容连协）
│   ├── hero_base.json        # 数据：基础数据层：英雄属性 + 技能索引
│   ├── ability_base.json     # 数据：基础数据层：790 条技能明细
│   ├── item_base.json        # 数据：基础数据层：303 件道具价格与属性
│   ├── talents.json          # 数据：基础数据层：127 英雄 × 4 层 × 2 天赋
│   ├── neutral_items.json    # 数据：基础数据层：7.42 四级制中立装备 48 件
│   ├── count_claim_report.json # 生成物：check_count_claims.py 写出（计数主张体检，以报告为准）
│   ├── leveling_budget_report.json # 生成物：check_leveling_budget.py 写出（加点预算复核，以报告为准）
│   ├── page_freshness_report.json # 生成物：check_page_freshness.py 写出（页面与发布副本新鲜度，以报告为准）
│   ├── quality_report.json   # 生成物：quality_audit.py 写出（主审计结果，内联进页面，以报告为准）
│   ├── script_inventory_report.json # 生成物：check_script_inventory.py 写出（目录树与磁盘比对，以报告为准）
│   └── skill_plan_audit.json # 生成物：audit_skill_plans.py 写出（加点方案审查，以报告为准）
└── scripts/                  # 脚本全集以目录为准（本清单由 check_script_inventory.py 与目录比对）
    ├── add_new_heroes.py       # 维护：补齐较新英雄的英雄/基础属性/技能/天赋条目
    ├── audit_skill_plans.py    # 审计：加点方案一致性与字段审查（--selftest 在临时目录跑八条用例：五条 write_report 写后重读校验（回读成功与坏目录写入返 2、注入 reader 权限失败返 1 且保留文件、改值返 1、坏 JSON 返 1、嵌套对象按 JSON 形状回读）加第498轮路径边界用例与第499轮异常摘要净化用例（第499轮加本地 _exception_summary 并把异常摘要追加到三类写报告失败诊断）；第501轮再补一条路径针序去重与拒绝命中后继续扫描自检；第496轮给 --write-report 补 write_report() 写后重读解析比对、JSON 形状规范化、成功 0 / 写后校验失败 1 / 写入失败 2 与稳定相对标签诊断，补结尾换行且成功行只写相对标签，main 先判 --selftest 并保留普通模式有 error 返 1、无错返 0；不读真实数据、不写真实报告）
    ├── build_base_data.py      # 构建：从公开常量库重建基础数据层（可重复运行）
    ├── build_hero_builds.py    # 构建：从 OpenDota 公开聚合生成英雄专属出装基准
    ├── build_patch_stats.py    # 构建：从 OpenDota heroStats 重建当前版本胜率/分档
    ├── build_talents.py        # 构建：构建天赋树与中立装备数据
    ├── check_count_claims.py   # 软检查：正文计数主张 vs 现行条数（--selftest 在临时目录跑八条用例：五条 write_report 写后重读校验（回读成功与坏目录写入返 2、注入 reader 权限失败返 1 且保留文件、改值返 1、坏 JSON 返 1、OrderedDict 与二维列表按 JSON 形状回读）加第498轮路径边界用例与第499轮异常摘要净化用例（第499轮加本地 _exception_summary 并把异常摘要追加到三类写报告失败诊断）；第501轮再补一条路径针序去重与拒绝命中后继续扫描自检；第496轮给 --write-report 补 write_report() 写后重读解析比对、JSON 形状规范化、成功 0 / 写后校验失败 1 / 写入失败 2 与稳定相对标签诊断，main 先判 --selftest，普通软检查仍恒 0、--write-report 以非零校验码覆盖 0；不读真实数据、不写真实报告）
    ├── check_leveling_budget.py # 软检查：加点预算复核（--selftest 在临时目录跑八条用例：五条 write_report 写后重读校验（回读成功与坏目录写入返 2、注入 reader 权限失败返 1 且保留文件、改值与坏 JSON 返 1、含元组报告按 JSON 形状规范化后比较）加第498轮路径边界用例与第499轮异常摘要净化用例（第499轮加本地 _exception_summary 并把异常摘要追加到三类写报告失败诊断）；第501轮再补一条路径针序去重与拒绝命中后继续扫描自检；第495轮给 --write-report 补 write_report() 写后重读解析比对（比较前先把内存元组规范化为 JSON 数组）、成功 0 / 写后校验失败 1 / 写入失败 2 与稳定相对标签诊断，main 透传非零返回码，普通模式仍有 error 返 1、无错返 0；不读真实数据、不写真实报告）
    ├── check_page_freshness.py # 软检查：页面内联载荷与发布副本新鲜度（含副本目录额外文件名单及与 docs/ 同名/字节异同分类；--selftest 用临时目录自检 orphan 与 docs-shadow 两类分支，并用临时目录与内存夹具自检 compare()/excerpt()/build_report() 逐叶比对、解析成功路径、副本透传、差异截断边界与早退分支三十二项，再补仓库根与临时目录绝对路径不得进输出的两条，再补 write_report() 写后重读解析比对与写入失败 2、写后读取失败 1、改值/坏 JSON 返回 1 三条临时目录用例，第498轮路径边界与第499轮异常摘要净化用例并入后合计四十八条，第501轮再补一条路径针序去重与拒绝命中后继续扫描自检；第499轮新增本地 _exception_summary，把 build_report() 的 unparsable-page 诊断与三类写报告失败诊断改用净化摘要；--write-report 写后重读校验通过才返 0）
    ├── check_script_inventory.py # 软检查：README 目录树顶层文件、顶层目录与 scripts/、data/、docs/、schema/ 清单和磁盘一致，且文件行带注释、职责前缀在词表内、生成物写明生成脚本，另比对口径表与收尾命令块提到的脚本名（说明正文提到的脚本只并入幽灵与角色核对），且职责前缀须在所在子树允许范围内，并提供 --selftest 用内存夹具跑 runbook 分区八条用例并加三条输出路径卫生用例与三条 write_report() 写后重读校验用例，第498轮自检路径卫生断言改用本地 _path_leaks 词边界口径并追加一条正负边界用例，第499轮加本地 _exception_summary 校验用例，第501轮再补一条路径针序去重与拒绝命中后继续扫描自检，合计十七条（不读真实 README、不写真实报告）；第494轮给 --write-report 补 write_report() 写后重读解析比对、成功 0 / 写后读取或解析失败或内容不一致 1 / 写入失败 2 与稳定相对标签诊断，main 透传非零返回码
    ├── enrich_talents.py       # 维护：补全并校验英雄天赋数值与文案
    ├── fetch_data.py           # 采集：从公开 API 拉取数值并回填
    ├── fetch_matchup_stats.py  # 采集：抓取公开对位胜率，生成 matchup_stats
    ├── push_to_github.sh       # 发布：一键建仓/推送
    ├── quality_audit.py        # 审计：结构、引用、计数同步、README 版本与计数（主审计；第501轮给主审计路径卫生自检补拒绝命中后继续扫描用例，第500轮给自身 write_report 三类失败诊断也接入同文件 _exception_summary 净化摘要并补多分支自检，--selftest 惰性导入串联六支脚本自检、自身失败路径、路径卫生守卫负例与路径针前缀重叠命中集合顺序、同名前缀兄弟目录路径边界语义、其余六支脚本路径卫生断言词边界对齐与诊断异常摘要净化、真实缺失模块降级、临时 sys.path 坏模块文件降级、包导入与语法错误降级、异常摘要占位与单行、write_report 写后重读校验与七套用例总数汇总自检并复核八个哨兵文件只读）
    ├── resolve_talent_values.py # 维护：解析机制型天赋的数值增量
    └── sync_site.py           # 收尾同步：把 docs/index.html 复制到仓库外发布副本并写后核对两侧 SHA256（唯一写文件脚本，不重建页面；--selftest 在临时目录自检三态与写后不一致，并补非普通文件路径、不可读与写入失败六条边界，再补 --check 目录/断链符号链接与各失败诊断标签定位前缀八条，再补输出不含仓库根与临时绝对路径、诊断用 <tmp>/ 占位标签两条，再补写后重读源页/副本/新建失败与诊断单行四条，第498轮路径边界用例与第499轮异常摘要净化用例并入后合计三十一条，第501轮再补一条路径针序去重与拒绝命中后继续扫描自检，第499轮新增本地 _exception_summary 并给源页/副本不可读与写入失败诊断追加净化摘要，不碰仓库与副本）
```

## 板块说明

| 文件 | 内容 | 典型用途 |
|------|------|---------|
| `rules.json` | 对局结构（目标/人数/地图/建筑/成长/物品栏/神符肉山/死亡结算/BP）+ 机制细节（伤害公式、护甲魔抗、攻速、经济、经验、视野、先手博弈）；带 `values` 的为逐值核对条款 | 解释类问答的底层依据 |
| `inference.json` | 由公理推导的洞察（前提→推导→结论→应用） | 「为什么该这样打」的推理链 |
| `heroes.json` | 英雄定位 1-5、主/副定位、玩法要点 | 选人、阵容分析 |
| `items.json` | 装备分类、用途、分位置核心出装与情境选择；含 `counter_targets` 装备→英雄克制 | 出装建议、针对性出装 |
| `hero_builds.json` | 127 位英雄各自的专属出装基准：前期件、核心件、情境件与公开样本来源；通用模板仅兜底 | 英雄页出装、LLM 教练英雄专属建议 |
| `matchups.json` | 555 条英雄 counter / synergy，每条带机制依据 `basis` | 对位与 BP 分析 |
| `matchup_stats.json` | 127 英雄对各对手的公开样本量/胜率/相对自身基线 delta；`patch=pending`，仅作弱证据 | 校验机制克制结论 |
| `patch_stats.json` | 当前版本公开对局胜率/选取率与 S/A/B/C/D 分档；标注样本、窗口与补丁纯度 | 「这版本强不强 / 胜率多少」的统计参考 |
| `tactics.json` | 分线职责、关键时间点、地图目标、团战决策、辅助视野；`draft.combos` 含 3 人以上阵容连协（启动顺序、时间窗、BKB 边界与反制） | 战术节奏与阵容连协建议 |
| `hero_base.json` | 英雄基础属性（三围/血量/护甲/移速/视野）+ 技能 key 索引 | 数值查询、对线强度估算 |
| `ability_base.json` | 每个技能的伤害类型、蓝耗、冷却、是否穿透 BKB、关键数值 | 「这招能不能被 BKB/驱散挡」 |
| `item_base.json` | 道具价格、合成件、属性、主动效果 | 出装成本与属性对比 |
| `talents.json` | 每英雄 4 层 × 2 天赋，含脚本数值 `special_bonus_value` | 10/15/20/25 级加点与强度判断 |
| `neutral_items.json` | 7.42 四级制中立装备 T1–T4 候选池（4×4组×3件=48 件）与打造规则（疯狂石） | 中立装备选择与时间点 |

## 字段契约（摘要）

完整约束见 `schema/knowledge-schema.json`。

- **`id`**：稳定英文小写标识（如 `anti-mage`），供程序索引，**不可随意更改**。
- **`name_zh` / `name_en`**：中文名 / 英文名。
- **`aliases`**：常见中文绰号与英文缩写（如 `敌法`、`AM`、`火枪`），用于把玩家口语对上具体英雄 id。
- **`base_stats`**：基础属性快照，字段含义与 `hero_base.json` 一致。
- **`source`**：`official`（已核对权威源）、`stable`（稳定领域常识）、`pending`（待按当前版本核对）。
- **`counter_targets`**：`items.json` 内的装备→英雄克制数组，字段为 `hero_id` / `relation` / `reason` / `basis` / `source`；`basis` 与 `matchups.json` 的 8 类一致。
- **数值类字段**：来自公开常量库的数值标 `official`；动态统计（胜率、热度）核对前留空或省略，不填猜测值。

## 如何加载与使用

知识库是纯 JSON，任何语言都能读。建议不要在提示词里塞整库，而是**按当前场景检索几条拼进上下文**：

1. 启动时拉取全部 JSON，写入本地缓存，并用 `id` 建立索引（`heroById`、`itemById`）。
2. 按当前局面状态（阶段、阵容、经济等）取 top-k 相关条目。
3. 生成回答时附一条对应的 `inference` / `rules` 机制，让建议「讲得出依据」。

```js
const base = 'https://raw.githubusercontent.com/pokksh90/dota2-knowledge-base/main';
const heroes = await (await fetch(`${base}/data/heroes.json`)).json();
const heroById = Object.fromEntries(heroes.heroes.map(h => [h.id, h]));
const heroByAlias = {};  // 口语 → 英雄 id
heroes.heroes.forEach(h => h.aliases.forEach(a => (heroByAlias[a.toLowerCase()] = h.id)));

// 例：玩家说「虚空这把怎么打」，先解析成英雄 id，再取上下文
const hid = heroByAlias['虚空'];
const ctx = {
  hero: heroById[hid]?.coach_note,
  counters: matchups.matchups.filter(m => m.hero_id === hid).slice(0, 4),
};
```

## 数值核对（precision）

`rules.json` 里带 `values` 字段的条目是**逐值核对**过的硬条款，可用 `meta.sources` 回溯到具体 wiki 页面与补丁号（当前 7.42）。

已核对的核心数值（节选）：

| 主题 | 数值 |
|---|---|
| 肉山复活窗 | 8:00–11:00 / 7:00–10:00 / 6:00–9:00 / 5:00–8:00，下限 5:00 |
| 不朽之守护 | 拾取后 5 分钟失效；每次必掉 |
| 强化符 / 赏金符 | 6:00 首刷，之后每 2:00 / 每 4:00，基础 40 金 |
| 野怪刷新 | 1:00 首刷，之后每整分钟；堆叠收益 -20%，堆叠者得 30% |
| 补刀 / 反补 | 小兵 50%、英雄 25%、塔 10%；反补小兵对方仅得 50% 经验 |
| 兵线 | 0:00 起每 30s；旗手 2:00、攻城 5:00；每 7:30 升级（上限 30 次） |
| 击杀金钱 | 125 + 等级×8 + 连杀赏金 + 首杀 135 |
| 死亡损失 | 净值 / 40（只扣不可靠金钱） |
| 买活 | ⌊200 + 净值/13⌋，冷却 480s，下次复活 +25s |
| 复活时间 | 12s（1 级）→ 100s（25 级） |
| 视野 | 英雄 1800/800，小兵 750，上限 4000 |
| 攻速 / 移速 | 总攻速 20–700，移速 100–550 |
| 塔防（7.42） | 建筑 7s、小兵 3s；2 点能量、6 分钟充能、使用间隔 7s，拆建筑不再重置 |
| 背门保护 | 减伤 75%、每 0.1s 自愈 18 |
| 天赋 | 8 个，10/15/20/25 四级各二选一，不占技能点、不可重置 |
| 中立装备（7.42） | 四级制：0:00/15:00/30:00/50:00 解锁，65:00 疯狂石无上限；花费 5/10/10/14；每级 4 组×3 件、开局定死、每级 4 个选项；**不再由野怪掉落** |
| 观察者守卫 | 0 金、库存 2/4、补货 135s、视野 1600、持续 360s、赏金 +4 金/分 |
| 哨兵守卫 | 50 金（卖 25）、库存 3/8、补货 70s、真视 1050、持续 420s |
| 守卫拆除 | 英雄 2 下、非英雄 10 下；两守卫放置范围均 500 |
| 烟雾 | 50 金；1200 半径、50 秒、+25% 移速；免疫真视；攻击或进入敌方英雄/塔 1025 内破雾 |
| 痛苦魔方（7.42） | 15:00 首现；护盾 4000；反伤 15%+5%/次（上限 30%）；每死掉「大战号角」，第 2 次起掉魔晶 |
| 拉野 / 封野 | 堆叠窗口 XX:53–XX:55；兵线每 30s 一波，拉线窗口约 +15s；刷新框内有任何单位即不刷新 |

不含 `values` 的条目是纯逻辑规则（判断依据而非具体数字），补丁换代后只需重跑 `scripts/build_base_data.py` 与重核数值条款。

## 数据来源与核对原则

定位与机制类知识属稳定常识；权威数值取自公开常量库，可重复刷新：

- **dotaconstants**（公开的英雄/技能/道具常量库，由 Valve 官方本地化数据构建）：`hero_base.json`、`ability_base.json`、`item_base.json`
- OpenDota API：动态统计（胜率、出场率）；`patch_stats.json` 用 `/api/heroStats` 最近 7 天滚动窗口，补当前版本公开胜率/强度分档（7.42a/7.42 混合，非纯补丁）
- Builds Forge 7.42a Tier List：仅用于档位阈值与方向交叉核对，不作为数值主源

```bash
python3 scripts/build_base_data.py    # 重建基础数据层（需访问公开常量库）
python3 scripts/fetch_data.py         # 回填动态统计
python3 scripts/build_patch_stats.py  # 重建当前版本公开胜率/强度分档（OpenDota heroStats）
```

版本更新后重新运行即可刷新；基础数据不带任何统计口径，纯为「这个技能/道具本身是什么」。

## GitHub 托管与在线读取

仓库：https://github.com/pokksh90/dota2-knowledge-base （Public）

**raw 基址（地址固定，内容更新不改地址）**：

```
https://raw.githubusercontent.com/pokksh90/dota2-knowledge-base/main
```

- `.../main/index.json`
- `.../main/data/heroes.json`、`data/items.json`、`data/matchups.json`
- `.../main/data/rules.json`、`data/inference.json`、`data/tactics.json`
- `.../main/data/hero_base.json`、`data/ability_base.json`、`data/item_base.json`

**更新流程**：

```bash
git add -A && git commit -m "更新说明"
bash scripts/push_to_github.sh   # 需先在本地环境设置 GITHUB_TOKEN
```

第280轮：出装模板从 16 套收尾到 21 套，超额达成 20 套目标。新增 1 号位站桩后期核、2 号位机动控场法核、3 号位反伤纯肉盾、4 号位机动控制游走、5 号位团队团战辅助；每套含 variant/applies_to_tags/core_items/situational/coach_note/source，source 引用 rules/inference，标签均能在对应位置找到满足全部标签的英雄。页面按「位置 + 全部标签」自动匹配，未编造版本胜率，未新增未核实数值；审计 0 error / 0 warning / 1 info，静态站 2.83 MiB。

第281轮：按用户反馈把出装主线改为「英雄专属优先」。新增 `data/hero_builds.json`，127/127 英雄各一套「前期 / 核心 / 情境」方案；数据来自 OpenDota 公开聚合 `itemPopularity`，按唯一鞋、成品优先、中后期权重排序，版本口径标 `pending`，不冒充版本胜率或绝对最优。装备库补 `phase-boots` 相位鞋（1450，近战 +55 / 远程 +45 移速、+15 攻击、+4 甲、Phase 3 秒 CD8），items 73→74。英雄页优先展示专属方案，21 套通用模板降为仅兜底；15 套已做机制复核，112 套标 `generated` 待复核，下一轮继续逐英雄复核。

第282轮：英雄专属出装复核从 15 位扩到 25 位。逐条修正 10 套与英雄机制冲突的核心/情境组合：冥魂大帝去掉紫怨改臂章+辉耀+跳刀+强袭，噬魂鬼去掉幻影斧/散夜换臂章+深渊+强袭，恐怖利刃去掉原力法杖/长戟核心改蝴蝶+撒旦，露娜去掉疯狂面具改 BKB+蝴蝶+撒旦，编织者去掉灵魂之瓮改散失+林肯，娜迦海妖去掉紫怨改散失+恐鳌，灰烬之灵去掉灵魂之瓮改雷神+BKB+神杖+希瓦，半人马去掉统御改赤红甲，潮汐去掉法师克星改刷新，孽主去掉阿托斯改烟斗。装备库补臂章（2500，常驻 +15 攻击/+25 攻速/+6 甲/+5 回血；开启 +35 攻击/+25 力量/+4 甲、45 血/秒，扣血不致死），items 74→75。剩余 102 套仍标 `generated`，不把公开样本排序冒充版本最优。

第283轮：英雄专属出装复核从 25 位扩到 35 位。逐条修正 10 套与英雄机制冲突的核心/情境组合：影魔去掉原力法杖/长戟核心改 BKB+跳刀+幻影斧+撒旦，卓尔游侠去掉双推推核心改长戟+蝴蝶+BKB，斯温去掉疯狂面具核心改回音+跳刀+BKB+代达罗斯，圣堂刺客去掉双推推核心改黯灭+BKB+代达罗斯，狙击手去掉双推推核心改雷神+长戟+BKB+代达罗斯，幻影长矛手去掉紫怨核心改散失+幻影斧+恐鳌+蝴蝶，混沌骑士去掉紫怨/血棘主线改臂章+幻影斧+BKB+恐鳌，哈斯卡去掉双推推核心改臂章+BKB+撒旦+恐鳌，殁境神蚀者去掉推推核心改巫术之刃+跳刀+BKB+羊刀，瘟疫法师去掉幻影斧核心改辉耀+希瓦+BKB+恐鳌。未新增装备，items 仍 75；剩余 92 套仍标 `generated`，不把公开样本排序冒充版本最优。

第284轮：英雄专属出装复核从 35 位扩到 45 位。复核熊战士/巨魔战将/虚空假面/齐天大圣/矮人直升机/克林克兹/米波/育母蜘蛛/变体精灵/力丸 10 套：核心只改 2 处，矮人直升机把原力法杖移出主成型换撒旦，力丸把神杖移出主成型换蝴蝶；变体精灵把虚灵之刃补进情境位作为爆发分支。其余保留公开样本核心并补足技能循环、BKB/驱散边界与情境替换，未新增装备，items 仍 75；剩余 82 套仍标 `generated`，不把公开样本排序冒充版本最优。

第285轮：英雄专属出装复核从 45 位扩到 55 位。按当前公开对局选取率优先，复核帕吉/莱恩/风行者/拉比克/巫医/食人魔魔法师/军团指挥官/暗影萨满/裂魂人/沙王 10 套：裂魂人新增战鼓与暗影之刃，银影之刃移情境位；风行者原力法杖换代达罗斯，散失留核心；沙王神杖进核心；其余保留公开样本核心并补机制边界。新增战鼓（1625）与暗影之刃（3250），items 75→77；剩余 72 套仍标 `generated`，不把公开样本排序冒充版本最优。

第286轮：英雄专属出装复核从 55 位扩到 65 位。按当前公开对局选取率优先，复核亚巴顿/宙斯/马格纳斯/天怒法师/沉默术士/远古冰魄/龙骑士/巫妖/复仇之魂/不朽尸王 10 套：宙斯用魔晶闪电之手+刷新双大，龙骑士魔晶火球进核心，巫妖冰柱进核心，不朽尸王魔晶墓碑藏人进核心；亚巴顿神杖替换幻影斧核心，复仇之魂从 carry 件改回辅助保人。新增阿哈利姆魔晶（1400）、慧光（2000）、灵魂之戒（805）、无用挂件（505），items 77→81；剩余 62 套仍标 `generated`，不把公开样本排序冒充版本最优。

第288轮：英雄专属出装复核 75→85。按公开选取率优先复核全能骑士/杰奇洛/干扰者/司夜刺客/斯拉达/先知/原始兽/邪影芳灵/术士/破晓辰星 10 套：全能骑士改纯辅助（圣洁吊坠/莲花），杰奇洛魔晶进核心，干扰者魔晶补先手，司夜刺客精之灵器+圣化护服，斯拉达魔晶碎击挂侵蚀雾霭，先知修掉原力+长戟双占格，原始兽希瓦+恐鳌，邪影芳灵精之灵器+魔晶，术士双地狱火，破晓辰星魔晶进核心；剩余 42 套仍标 `generated`，不把公开样本排序冒充版本最优。

第289轮：英雄专属出装复核 85→95。按公开选取率优先复核虚无之灵/剃刀/昆卡/电炎绝手/赏金猎人/百戏大王/帕格纳/死亡先知/小小/凯 10 套：虚无之灵法师克星+魔晶+巫术之刃，剃刀散夜+幻影斧+撒旦，昆卡代达罗斯+希瓦+神杖，电炎绝手魔晶进核心，赏金猎人精之灵器+尤尔，百戏大王精之灵器+微光，帕格纳 BKB+以太+微光，死亡先知维持跳刀+希瓦，小小鱼叉替换回音避免双占格，凯黯灭+神杖+代达罗斯；未新增装备，items 仍 87；剩余 32 套仍标 `generated`，不把公开样本排序冒充版本最优。
第290轮：英雄专属出装复核 95→105。按公开选取率优先复核天穹守望者/蝙蝠骑士/寒冬飞龙/玛西/血魔/狼人/巨牙海民/伐木机/暗影恶魔/兽王 10 套：天穹守望者魔晶进核心，蝙蝠骑士战鼓进核心并去掉原力+长戟双占格，寒冬飞龙补圣化护服，玛西补魔晶，血魔魔晶进核心，狼人魔晶+强袭，巨牙海民补圣化护服，伐木机新增散慧对剑进核心，暗影恶魔补圣化护服，兽王补烟斗；新增散慧对剑 4000，items 87→88；剩余 22 套仍标 `generated`，不把公开样本排序冒充版本最优。

第291轮：英雄专属出装复核 105→115。按公开选取率优先复核末日使者/炼金术士/神谕者/光之守卫/谜团/艾欧/魅惑魔女/凤凰/穆尔塔/黑暗贤者 10 套：末日魔晶进核心，炼金补灵魂之戒，神谕把卫士胫甲移出情境避免与秘法鞋同链双占格，谜团魔晶进核心，艾欧魔晶进核心，魅惑魔女去掉原力只留飓风长戟，凤凰魔晶进核心，穆尔塔去掉原力并把疯狂面具进核心，黑暗贤者魔晶进核心且统御头盔转前期，光之守卫现行方案复核保留；新增猎鹰战刃（1125，+200 生命/+1.8 回蓝/+14 攻击），items 88→89；剩余 12 套仍标 `generated`，不把公开样本排序冒充版本最优。

第292轮：英雄专属出装复核 115→125。按公开选取率优先复核发条技师/祸乱之源/石鳞剑士/大地之灵/上古巨神/朗戈/拉席克/树精卫士/酒仙/维萨吉 10 套：发条精之灵器进核心并保留尤尔，祸乱之源确认秘法+神杖+以太+跳刀+幽魂，石鳞剑士魔晶进核心，大地之灵散慧对剑进核心并把魔瓶转前期，上古巨神改静谧+战鼓，朗戈魔晶进核心并把魂戒/护腕转前期，拉席克散慧对剑进核心，树精精之灵器进核心，酒仙补护腕前期，维萨吉战鼓+魔晶进核心；本轮未新增装备，items 仍 89；剩余 2 套（陈/独行德鲁伊）仍标 `generated`，不把公开样本排序冒充版本最优。

第293轮：英雄专属出装复核 125→127 收尾，127/127 完成。陈把秘法鞋与卫士胫甲同链双占核心改为卫士胫甲单鞋位，核心补弗拉基米尔祭品、情境补阿哈利姆魔晶；独行德鲁伊保留雷神/神杖/BKB/银影，情境补魔晶+深渊之刃、前期补腐蚀之球。新增弗拉基米尔祭品（2200，1200 光环 +20% 吸血/+18% 攻击力/+1 甲/+1 回蓝，非英雄吸血 12%）与腐蚀之球（880，+7 敏捷，普攻 -2 甲/减速 8~16%/-18% 生命回复），items 89→91。另质量审查改写风暴之灵/帕克/撼地者/水晶室女 4 条泛化 coach_note，修正撼地者神杖为强化图腾跳跃/分裂；不把公开样本排序当版本最优。

第294轮：英雄专属出装说明质量审查。127/127 复核完成后，从 `hero_builds.coach_note` 最短的 10 条入手，精修敌法师/斧王/斯拉克/半人马战行者/玛尔斯/美杜莎/幻影刺客/祈求者/主宰/幽鬼，长度 84~90 → 105~126 字；核心/情境/前期装备不变，`reviewed_at` 更新为 2026-12-09。补足重点：法术反制只反指向性、跳刀受伤 3 秒断、突袭不束缚减益免疫、双刃剑/反伤按力量、护身甲盾只挡正面/侧面、魔法盾 98% 先扣蓝、分裂箭次级不继承攻击特效、恩赐解脱为概率获得致命专注下一击必暴、每球减 0.3 秒祈唤 CD、剑刃风暴减益免疫+80% 魔抗、荒芜 350 无友军、折射减免前反弹。审计 0 error / 0 warning / 1 info，页面 0.9.22。

第295轮：质量审查补齐装备散件并继续精修最短说明。新增魔龙枪（2000，+15 敏捷/+10 力量/+130 射程仅远程/+25 仅近战，飓风长戟与深渊之刃组件）、风之杖（6800，+35 智力/+3 魔回/+25 移速，龙卷风 2.5 秒无敌/弱驱散/CD19）、影之灵龛（875，+2 全属性/+2 甲/+1 魔回，1500 集魂、8 秒 30 回血/25 伤害/CD10）、迈达斯之手（2200，+40 攻速，点非英雄 160 金钱、不可点远古）、宽容之靴（4225，+65 移速/+18 回血，主动 6 秒给 1200 内友军 +50 攻速/+15% 移速、前 1.5 秒免减速），items 91→96。同步精修恐怖利刃/修补匠/孽主/露娜/痛苦女王 5 条最短 `coach_note`，90~93→193~207 字，补倒影 250% 幻象承伤、再装填引导、火焰风暴/怨念深渊、月刃弹射/月蚀单体上限、暗影突袭/超声/魅魔距离吸血等边界；核心/情境装备不变。审计 0 error / 0 warning / 1 info，页面 0.9.23。

第297轮：质量审查继续精修 10 条最短英雄出装说明。精修玛尔斯/拉比克/风行者/幻影刺客/沙王/主宰/祈求者/帕吉/圣堂刺客/冥魂大帝，长度 105~113 → 197~223 字；核心/情境装备不变，`reviewed_at` 更新为 2026-12-09。补足重点：战神迅矛钉树/建筑/悬崖并眩晕、护身甲盾正面 40~70%/侧面 20~35% 且破坏失效、隔空取物滞空与落地眩晕、弱化能流失递减与削攻、束缚击身后无目标仅 0.6 秒、风行 100% 物理闪避非无敌、集中火力 -18% 攻击/75% 物品威力、窒碍短匕 50% 减速、恩赐解脱 17%/短匕 34% 概率获得致命专注、掘地穿刺神杖路径尾螫、地震 2 秒前摇与 12/16/20 波、剑刃风暴每秒伤害与 0.2 秒结算、治疗守卫 2~5%/秒、无敌斩 3~3.5 秒/1.4 倍频率、元素球减祈唤 CD、磁暴 60% 转伤且对吹起无效、肉钩打断持续施法、腐烂被沉默不关闭、折光整段吸收但生命移除无视、白骨护卫每英雄 2 点。审计 0 error / 0 warning / 1 info，页面 0.9.25。


第501轮：第七十批 quality-audit，主题是「六支收尾脚本本地的 `_path_leaks` 已实现按传入针序去重与拒绝命中后继续扫描，但各自自检只覆盖单针边界，缺少针序去重与先被拒绝后命中合法出现的回归用例：补齐六支与主审计的守卫行为测试，七套合计推到一百七十九条」。第497轮主审计 `_path_leaks` 已明确每个针按传入顺序独立扫描、被边界拒绝后从下一位置继续、结果按针序去重；第498轮把同口径本地副本推广到六支收尾脚本时，六支各自只有一条 `path-hygiene-guard-uses-word-boundaries` 单针用例，若后续把返回改成集合、按首次出现位置排序，或在第一次边界拒绝后直接停止扫描，这六条都抓不住。本轮在六支脚本的临时目录作用域内各追加一条 `path-hygiene-guard-dedupes-needles-and-resumes-scan`：先让 `/needle-order-501-b` 出现在 `/needle-order-501-a` 之前，再把 `("/needle-order-501-a", "/needle-order-501-b", "/needle-order-501-a", "")` 传入，断言返回严格等于 `["/needle-order-501-a", "/needle-order-501-b"]`（顺序由入参决定、重复针与空串被跳过）；再构造同一段文本依次包含 sibling 后缀、`/data` 嵌入前缀与末尾真实子路径，断言单针扫描两次被拒后仍返回 `[td]`。主审计在既有针序去重用例后追加一条 `hygiene-guard-resumes-after-rejected-boundary-hits`，并在 `_path_leaks` 文档串补明拒绝后继续扫描。六支脚本自检分别由十六条、七条、七条、七条、四十七条、三十条增至十七条、八条、八条、八条、四十八条、三十一条，主审计由五十八条增至五十九条，七套合计 `17+8+8+8+48+31+59=179` 条；实测 `quality_audit.py --selftest` 输出 `selftest-cases 179/179 cases passed across 7 suites`、`selftest-all 7/7 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 718→724，索引 718~723，全 confidence: verified）：六支本地路径守卫自检必须覆盖针序去重；必须覆盖拒绝命中后继续扫描到后续合法出现；新增用例必须留在临时目录与纯内存字符串并保持返回码、报告字段与 counts/info 不变；主审计须补单针拒绝恢复扫描用例；六支与主审计各加一条后七套分布为 `17/8/8/8/48/31/59` 合计 179 条；版本升至 0.9.229、页面叶值随六条定理增至 76,949。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.229，页面新鲜度差异 0 处、叶值 76,949 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第500轮：第六十九批 quality-audit，主题是「主审计自身 `write_report()` 的写报告失败、写后校验读取失败、写后校验解析失败三行诊断仍只打印稳定相对标签与异常类型名，与第499轮其余六支脚本周接入的净化异常摘要口径不一致：把摘要回接到主审计并补多分支自检，七套合计推到一百七十二条」。第491轮给 `quality_audit.py` 加了 `_exception_summary(exc, base=None)`，第499轮把同口径本地副本推广到其余六支收尾脚本，但主审计自己的 `write_report()` 仍停在第493轮：写入失败、写后读取失败与写后解析失败只输出 `<label> (<Type>)`，捕获到的 `e` 被闲置；目标路径为目录时 `IsADirectoryError` 消息带路径，注入的 `PermissionError` 可能含多行文本与临时目录或嵌套子路径，后续排查同样可能把临时绝对路径带进日志。本轮直接复用同文件既有 `_exception_summary()`（不新增模块、不改函数签名），在 `write_report()` 开头计算 `base = os.path.dirname(os.path.abspath(path))`，把这三行诊断改为 `<label> (<Type>: <摘要>)`：`ROOT`、目标报告目录与异常自带的绝对 `filename` / `filename2` 按长度降序去重替换为 `<file>`，再把多行压成空格连接的单行；写入失败仍返 2、读取失败与解析失败仍返 1，写后校验不一致行本来就打印比较结果而非异常，保持「写后校验不一致：<label>」精确形状不追加摘要。主审计 `selftest()` 在第493轮三条 `write_report()` 用例之后追加一条 `write-report-failure-diagnostics-use-sanitized-exception-summary`：在 `TemporaryDirectory` 内先注入消息含 `td` 与 `td/sub/x` 的多行 `PermissionError` 走读取失败分支，断言返 1、输出仅一行且含 `PermissionError: first line denied <file> and <file>/sub/x`；再把目标报告路径设为临时目录内已创建的目录触发 `IsADirectoryError`，断言返 2、单行且含 `IsADirectoryError: ` 与 `<file>`；最后注入坏 JSON 触发 `JSONDecodeError`，断言返 1、单行且含 `Expecting`；三份输出都交给 `_path_leaks` 对临时目录、其 `abspath` 与仓库根三针校验为空表。主审计自检由五十七条增至五十八条，其余六支脚本未改，七套合计 `16+7+7+7+47+30+58=172` 条；实测 `quality_audit.py --selftest` 输出 `16/16`、`7/7`、`7/7`、`7/7`、`47/47`、`30/30`、`58/58`、`selftest-cases 172/172 cases passed across 7 suites`、`selftest-all 7/7 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 712→718，索引 712~717，全 confidence: verified）：主审计自身三类写报告失败诊断必须复用同文件 `_exception_summary`；摘要 `base` 必须取目标报告路径所在目录而非写死数据目录；接入摘要不得改变 0/1/2 返回码与不一致行精确标签；自检必须覆盖目录写入、多行读取异常嵌套子路径与坏 JSON 解析失败三路并对输出做路径卫生断言；新增用例留在临时目录、不改 counts 与 info 并保持只读哨兵；六条用例并入后主审计五十八条、七套合计一百七十二条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.228，页面新鲜度差异 0 处、叶值 76,895 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第499轮：第六十八批 quality-audit，主题是「其余六支收尾脚本的异常诊断要么只打印异常类型名、要么直接截取原始 str(e)，与主审计第 491 轮的异常摘要占位口径不一致：把本地 `_exception_summary` 与对应自检推广到六支脚本」。第 491 轮只在 `scripts/quality_audit.py` 里加了 `_exception_summary(exc, base=None)`，把仓库根、base 与异常自带的绝对 `filename` / `filename2` 按长度从长到短替换为 `<file>` 并把换行压成单行；五支带 `write_report()` 的收尾脚本此前捕获了异常 `e` 却只打印 `type(e).__name__`，`check_page_freshness.py` 的 `build_report()` 更把 `str(e)[:80]` 直接写进 `unparsable-page` 差异，目录型页面的 `IsADirectoryError` 消息会把绝对路径带进报告与 `DIFF` 行；`sync_site.py` 的源页不可读、副本不可读与写入失败三处又完全没有输出异常原因。本轮给 `check_script_inventory.py`、`check_count_claims.py`、`audit_skill_plans.py`、`check_leveling_budget.py`、`check_page_freshness.py`、`sync_site.py` 各加一份本地 `_exception_summary(exc, base=None)`（与主审计同口径，不反向 import 以免惰性聚合形成循环）：先收集 `ROOT`、传入 `base` 的绝对路径与异常自带的绝对 `filename` / `filename2`，按长度降序去重后逐个替换为 `<file>`，最后按行拆分再以空格拼成单行。五支带 `write_report()` 的脚本把 `base` 取为目标报告路径的所在目录，写报告失败、写后校验读取失败、写后校验解析失败三行诊断由 `<label> (<Type>)` 改为 `<label> (<Type>: <摘要>)`，原有前缀、单行形状与 0/1/2 返回码不变；`check_page_freshness.py` 的 `unparsable-page` 字段改用页面所在目录为 `base` 的净化摘要再截前 80 字符，保留 `ValueError:` / `JSONDecodeError:` / `UnicodeDecodeError:` / `IsADirectoryError:` 类型前缀；`sync_site.py` 给源页不可读、副本不可读、写入失败三处 `OSError` 绑定异常变量并追加净化摘要，写后校验读取失败仍保持第 489 轮验收的精确单行占位标签不再追加。六支脚本各在既有临时目录作用域追加一条异常摘要用例：构造带绝对 filename 与换行的 `SyntaxError`，以及消息内含临时目录、换行与 `sub/x` 子路径的多行 `PermissionError`，走真实 `write_report()` 或 `sync_page()` 捕获输出，断言摘要含 `<file>`、输出只有一个换行、替换后不留临时目录且 `_path_leaks` 对临时目录、其绝对形式与仓库根三针均为空；新鲜度脚本还把同一断言扩到目录型页面的 `unparsable-page` 字段。六支自检分别扩为脚本清单十六条、计数主张七条、加点方案审查七条、加点预算七条、页面新鲜度四十七条、发布副本同步三十条，主审计自身仍五十七条，七套合计 `16+7+7+7+47+30+57=171` 条；实测 `quality_audit.py --selftest` 输出 `16/16 passed`、`7/7`、`7/7`、`7/7`、`47/47`、`30/30`、`57/57`、`selftest-cases 171/171 cases passed across 7 suites`、`7/7 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 706→712，索引 706~711，全 confidence: verified）：六支脚本必须共用同一套 `_exception_summary` 占位与压行口径；五支写报告脚本的三类失败诊断必须追加净化摘要且 base 取目标报告目录；新鲜度报告的 `unparsable-page` 必须先用页面目录净化再截断；同步脚本读写失败追加摘要而写后重读失败保持精确单行标签不变；异常摘要用例必须覆盖 SyntaxError 绝对 filename、多行异常压行与嵌套子路径替换并走真实输出链路；六条用例并入后七套合计一百七十一条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.227，页面新鲜度差异 0 处、叶值 76,841 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第498轮：第六十七批 quality-audit，主题是「六支收尾脚本自检的路径卫生断言仍用朴素子串判断，与主审计第 497 轮的词边界口径不一致：把本地 `_path_leaks` 与正负边界用例推广到全部六支，并把七套汇总推到一百六十五条」。第 497 轮只给 `scripts/quality_audit.py` 的 `_path_leaks` 补了左右路径词边界语义，其余六支收尾脚本（`check_script_inventory.py`、`check_count_claims.py`、`audit_skill_plans.py`、`check_leveling_budget.py`、`check_page_freshness.py`、`sync_site.py`）自检里仍写着 `td not in out`、`ROOT not in out` 或 `ROOT not in rendered` 一类朴素子串断言：一旦输出里出现同名前缀兄弟目录（`td` 后接 `-extra`）或嵌在更长路径尾部的同名片段（`/data` 加 `td`），这些断言会把实际上没有泄漏临时目录的输出判成失败。本轮在六支脚本里各加一份与主审计同口径的本地 `_path_leaks(text, paths)`（左边界只拒绝路径名字符，右边界拒绝字母/数字/下划线/连字符/点/反斜杠而放行正斜杠与常见分隔符及结尾，按传入针顺序去重并跳过空串；保留本地副本而不反向 import，避免惰性聚合的导入顺序成环），把自检里的全部路径卫生子串断言改为该守卫，并在既有 `TemporaryDirectory` 作用域内各追加一条 `path-hygiene-guard-uses-word-boundaries` 正负用例：兄弟目录文本与 `td` 成立朴素子串对照、守卫返回空表，嵌入尾部返回空表，子路径与引号分隔的精确路径返回 `[td]`。六支自检分别扩为脚本清单十五条、计数主张六条、加点方案审查六条、加点预算六条、页面新鲜度四十六条、发布副本同步二十九条，主审计自身仍五十七条，七套合计 `15+6+6+6+46+29+57=165` 条；实测 `quality_audit.py --selftest` 输出 `15/15 passed`、`6/6`、`6/6`、`6/6`、`46/46`、`29/29`、`57/57`、`selftest-cases 165/165 cases passed across 7 suites`、`7/7 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 700→706，索引 700~705，全 confidence: verified）：六支脚本路径卫生断言必须对齐词边界守卫；兄弟目录与嵌入尾部不得命中；子路径与带分隔符精确路径仍须命中且与负例绑在同一条用例；探针留在临时目录作用域内且保持只读；六条用例并入后七套合计一百六十五条；路径守卫对齐只改自检断言不改 write_report 返回码与报告行为。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.226，页面新鲜度差异 0 处、叶值 76,787 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第497轮：第六十六批 quality-audit，主题是「路径卫生守卫的朴素子串判断把同名前缀兄弟目录也当成泄漏：给 `_path_leaks` 补左右路径词边界语义并补六条自检」。此前 `_path_leaks(text, paths)` 只用 `p in text` 判断，路径针 `/tmp/foo` 会命中 `/tmp/foo-extra`、`/tmp/foo2`、`/tmp/foo_bak`、`/tmp/foo.py` 等同名前缀兄弟目录或文件，也会命中 `/data/tmp/foo` 这类嵌在更长路径尾部的同名片段；而真实临时目录与仓库根一旦紧邻兄弟目录就会误报。本轮给 `_path_leaks` 加入词边界：针后字符若为字母、数字、下划线、连字符、点或反斜杠则视为更长名字的延续而跳过，若为字符串结尾、正斜杠（子路径）或空白、引号、括号、冒号等分隔符则命中；针前字符若为路径名字符则跳过，避免把 `/data/tmp/foo` 当成 `/tmp/foo`，但空白、引号、括号、冒号与双斜杠后的路径仍命中。每个针按传入顺序独立扫描，某次出现被边界拒绝时从下一位置继续找，直到找到合法出现或扫描结束；返回结果仍按针顺序去重并跳过空串。`quality_audit.py` 主审计自检原地追加六条：兄弟连字符目录不命中父针、四种名字续写后缀（数字、下划线、点、字母）不命中、子路径与引号/括号/冒号等分隔符精确命中仍报、嵌在更长路径尾部不命中、兄弟针与真实路径并存时按针顺序只报真实命中、聚合输出里只含兄弟路径保持空表而含真实父路径子文件时变红；实测 `quality_audit.py --selftest` 输出 `57/57 passed`、`selftest-cases 159/159 cases passed across 7 suites`、`7/7 suites passed` 与 `readonly 8/8 sentinels unchanged`。**新增定理六条**（定理层 694→700，索引 694~699，全 confidence: verified）：同名前缀兄弟目录必须被右边界排除；收紧右边界后子路径与带分隔符精确路径仍须命中；左边界必须排除嵌在更长路径尾部的同名目录；逐次扫描与边界拒绝后继续查找且保持按针顺序去重；兄弟目录边界用例须走完整聚合输出链路同时验证兄弟保持干净与真实父路径变红；六条用例并入后主审计五十七条、七套合计一百五十九条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.225，页面新鲜度差异 0 处、叶值 76,733 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第496轮：第六十五批 quality-audit，主题是「写后重读校验只剩最后两支 --write-report 脚本：把 write_report()、五条临时目录自检与默认七套聚合补进 check_count_claims.py 和 audit_skill_plans.py」。`check_count_claims.py` 此前 `--write-report` 直接 `json.dumps(...)+'\n'` 写盘并恒返回 0；`audit_skill_plans.py` 用 `json.dump(...)` 写盘不带结尾换行、不重读，还打印 `report ->` 加仓库绝对路径。本轮两支各新增常量 `REPORT_REL`（`data/count_claim_report.json` / `data/skill_plan_audit.json`）与同口径 `write_report(report, path=None, reader=None, label=None)`：写入 JSON 后补结尾换行，按 UTF-8 重读文本、`json.loads` 解析，并先把内存报告用 `json.loads(json.dumps(report, ensure_ascii=False))` 规范化为 JSON 形状再逐值比较；成功返回 0，写后读取异常、解析失败或内容不一致返回 1 并保留已写文件，写入本身 OSError 返回 2 且不自动建目录；诊断只用固定前缀（`check_count_claims:` / `audit_skill_plans:`）、稳定相对标签与异常类型名，`audit_skill_plans` 的成功行 `report ->` 也只写相对标签且仅在 `wrc == 0` 时打印。两支 `main()` 首行先判 `--selftest` 返回，普通模式分别保留恒 0 与 1 error / 0 无错；`--write-report` 下按 `wrc if wrc else rc` 合并，写后校验失败码覆盖普通状态、校验通过时仍保留普通错误状态。两支各新增 `selftest()` 五条临时目录与注入 reader 用例（写入并回读相等且带结尾换行、坏目录写入返 2 且不建目录；注入 reader 抛 `PermissionError` 返 1 且文件完整；改值返 1；坏 JSON 返 1；计数主张的 OrderedDict 与二维列表、加点方案审查的嵌套列表与对象按 JSON 形状回读），实测各输出 `5/5 passed`。`quality_audit.py` 的 `_default_suite_specs()` 追加 `check_count_claims` 与 `audit_skill_plans` 惰性套件，默认自检由五套变七套（脚本清单、计数主张、加点方案审查、加点预算、页面新鲜度、发布副本同步、主审计自身），默认名单自检改名 `default-specs-seven-names-with-self-selftest` 并断言七组且末项仍是本脚本 `selftest`；实测 `quality_audit.py --selftest` 输出 `14/14`、`5/5`、`5/5`、`5/5`、`45/45`、`28/28`、`51/51`、`selftest-cases 153/153 cases passed across 7 suites`、`7/7 suites passed` 与 `readonly 8/8 sentinels unchanged`。**新增定理六条**（定理层 688→694，索引 688~693，全 confidence: verified）：计数主张报告的写后重读与 JSON 形状比较；加点方案审查补结尾换行且成功行只写相对标签；两支脚本的校验失败码覆盖普通返回码但校验通过时保留普通错误状态；两支各五条自检并入第七套后七套合计一百四十三条→一百五十三条；默认套件精确列七套且主审计自身仍在末位；两支自检仍先于数据加载返回、只在临时目录写文件且不碰真实报告。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.224，页面新鲜度差异 0 处、叶值 76,679 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第495轮：第六十四批 quality-audit，主题是「写后重读校验还没覆盖加点预算复核脚本，且真实报告里的元组会让朴素对象比较永远判不一致：把 write_report()、JSON 形状规范化、五条自检与第五套聚合接入补进 check_leveling_budget.py」。check_leveling_budget.py 的 --write-report 此前仍直接 open 写入 data/leveling_budget_report.json 后返回普通错误计数；本轮新增常量 REPORT_REL 与 write_report(report, path=None, reader=None, label=None)：写入 JSON 与结尾换行后按 UTF-8 重读文本、json.loads 解析，并先把内存报告用 json.loads(json.dumps(report, ensure_ascii=False)) 规范化为 JSON 形状再逐值比较；成功返回 0，写后读取异常、解析失败或内容不一致返回 1 并保留已写文件，写入本身 OSError 返回 2 且不自动创建目录；诊断只用稳定相对标签 data/leveling_budget_report.json 与异常类型名，形如 check_leveling_budget: 写报告失败：<label> (<Type>)、写后校验读取失败、写后校验解析失败、写后校验不一致：<label>，不输出临时路径或仓库根。main() 先判 --selftest 返回，普通模式有 error 仍返 1、无错返 0；--write-report 下先保存 wrc=write_report(report)，打印 E/V 与摘要后以 wrc 非零码覆盖普通返回码。实测首次朴素比较在真实报告上必报写后校验不一致并返 1（errors 与 variants 里的元组被 json.dump 写成数组、json.loads 读回为列表），按 JSON 形状规范化后真实 --write-report 返回 0。selftest() 在临时目录跑五条用例：write-report-roundtrip-with-newline-and-write-failure-code、write-report-reread-oserror-returns-1-and-keeps-file、write-report-mismatch-returns-1-and-keeps-file、write-report-corrupt-reread-returns-1-and-keeps-file、write-report-tuple-report-roundtrips-as-json-list，均捕获标准输出断言诊断单行、含相对标签与异常类型名且不含临时目录或仓库根。quality_audit.py 的 _default_suite_specs() 追加 check_leveling_budget 惰性套件，默认自检由四套变五套，原默认名单自检改为五组并断言本脚本 selftest 在末位；实测 check_leveling_budget.py --selftest 输出 5/5 passed，quality_audit.py --selftest 输出 5/5、51/51、selftest-cases 143/143 cases passed across 5 suites、5/5 suites passed 与 readonly 8/8 sentinels unchanged。**新增定理六条**（定理层 682→688，索引 682~687，全 confidence: verified）：加点预算报告写入同样必须写后重读解析并比较；含元组报告须先按 JSON 形状规范化再判等；--write-report 校验失败码覆盖普通错误计数、普通模式保留 1 error / 0 无错；写报告诊断只用相对标签与异常类型名；五条自检并入第五套聚合后五套合计一百三十八条→一百四十三条；自检仍先于 load 返回、只在临时目录写文件且不碰真实数据与报告。三项审计 0 error / 0 warning：audit_skill_plans.py 0 error / 0 warning / 数据缺口 3 条、check_leveling_budget.py 121 strict 0 error 1 变体；页面重建为 0.9.223，页面新鲜度差异 0 处、叶值 76,625 个（六条定理共五十五个叶值，较上轮 +55），发布副本由 sync_site.py 同轮同步且逐字节一致，计数主张 204 处。

第494轮：第六十三批 quality-audit，主题是「写后重读校验只覆盖两支脚本，其余 --write-report 写完仍直接报成功：把同口径 write_report() 与三类失败自检推广到脚本清单检查」。上一轮只给 `check_page_freshness.py` 与 `quality_audit.py` 补了写后重读，`check_script_inventory.py` 的 `--write-report` 仍是 `json.dump` 后直接返回；脚本清单报告会喂给主审计软检查，缓冲区截断、目录缺失、写后权限变化或落盘对象与内存 counts 不一致都会让上游继续拿残缺或旧报告判断。本轮在 `scripts/check_script_inventory.py` 新增常量 `REPORT_REL = "data/script_inventory_report.json"` 与 `write_report(report, path=None, reader=None, label=None)`：写入沿用 `json.dump(..., ensure_ascii=False, indent=2)` 后写结尾换行；写后默认按 UTF-8 重读、`json.loads` 解析并与内存报告逐值比较；成功返回 0，写后读取异常、解析失败或对象不一致返回 1（保留已写文件），写入本身 OSError 返回 2（不自动创建目录）；诊断只用稳定相对标签与异常类型名，形如 `check_script_inventory: 写报告失败：<label> (<Type>)`、`写后校验读取失败`、`写后校验解析失败`、`写后校验不一致：<label>`，不输出临时绝对路径；`main()` 在 `--write-report` 下把返回码保存为 `wrc` 并在摘要打印后返回，普通只读运行仍恒 0。docstring 追加第494轮段落并写明普通运行恒 exit 0、--write-report 写入失败 2 与写后校验失败 1；`selftest()` 十一条→十四条，在临时目录作用域末尾追加三条：`write-report-roundtrip-with-newline-and-write-failure-code`、`write-report-reread-oserror-returns-1-and-keeps-file`、`write-report-mismatch-and-corrupt-reread-return-1`，均通过捕获标准输出断言诊断单行、含相对标签与异常类型名且不含临时目录或仓库根；实测 `check_script_inventory.py --selftest` 输出 `14/14 passed`。**新增定理六条**（定理层 676→682，索引 676~681，全 `confidence: verified`）：脚本清单检查器的报告写入同样必须写后重读解析并与内存报告逐值比较；写后校验失败必须沿用 0/1/2 统一返回码且保留已写文件；写报告诊断只用稳定相对标签与异常类型名；main 必须把 write_report 的非零返回码透传为进程退出码；三条写后重读自检纳入后脚本清单自检十一条→十四条、四套合计一百三十五条→一百三十八条；写后重读自检仍先于报告构建返回、只在临时目录写文件且不碰真实报告。`quality_audit.py --selftest` 输出 `14/14 passed`、`selftest-cases 138/138 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.222，页面新鲜度差异 0 处、叶值 76,570 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第493轮：第六十二批 quality-audit，主题是「两支审计脚本的 --write-report 写完就报成功、不重读磁盘报告：把写后重读解析比对与写入/读取/不一致三类失败分支补进 write_report() 与自检」。此前 `check_page_freshness.py` 与 `quality_audit.py` 都是打开文件 `json.dump` 后直接打印摘要或返回，写入调用没抛异常就当成功；缓冲区截断、目录缺失、写后权限变化或落盘内容与内存对象不一致都没有样例。本轮在两支脚本各新增同口径 `write_report(report, path=None, reader=None, label=None)`：写入后重新读取文本、`json.loads` 解析并与内存中的 report 逐值比较；成功返回 0，写后读取异常或解析失败或内容不一致返回 1（保留已写文件），写入本身 OSError 返回 2；诊断只用稳定相对标签（`data/page_freshness_report.json` / `data/quality_report.json`）与异常类型名，不泄露临时路径或仓库根；`main()` 在 `--write-report` 下把非零返回码透传为进程退出码（quality_audit 仍打印报告 JSON）。两支脚本的自检各原地追加三条（临时目录写入后回读相等且带/不带结尾换行、坏目录写入返 2、注入 reader 抛 PermissionError 返 1 且文件完整、注入改值 JSON 与坏 JSON 分别报不一致与解析失败返 1），`check_page_freshness.py` 四十二条→四十五条、`quality_audit.py` 四十八条→五十一条，四套合计十一条加四十五条加二十八条加五十一条共一百三十五条，`quality_audit.py --selftest` 输出 `45/45 passed`、`51/51 passed`、`selftest-cases 135/135 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 670→676，索引 670~675，全 `confidence: verified`）：报告写入后须重读解析并与内存报告逐值比较才算写成功；写后读取失败返 1 并保留文件；写后解析失败或内容不一致返 1；写入失败返 2 且不自动新建目录；两支脚本的 main 须透传写后校验退出码；六条并入后新鲜度自检四十五条、主审计五十一条、四套合计一百三十五条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.221，页面新鲜度差异 0 处、叶值 76,516 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第492轮：第六十一批 quality-audit，主题是「路径卫生守卫只测过互不重叠的路径针：把路径针互为前缀时的命中集合与顺序补进主审计自检」。上一轮把路径卫生断言收拢成 `_path_leaks(text, paths)` 后，负例只覆盖互不相同的针，没有验证一个针恰为另一个针的前缀时的行为：短针是长针的前缀时，含长针文本必然同时含短针，若实现只保留最长针、按长度排序或反向推断，结果集合和顺序都会改变。本轮在 `scripts/quality_audit.py` 的 `_path_leaks` 文档串写明互为前缀的针各自独立命中，并在 `selftest()` 末尾原地追加六条：同一段含长针文本分别按短针在前、长针在前传针，断言返回表严格对应传入顺序的两针；文本只含短针时传长针在前、短针在后，断言只返回短针；多次出现长针且参数混有重复短针、空串与重复长针时，断言按首次出现顺序去重为短针后接长针；同一短前缀下两个兄弟长针在文本中逆序出现时，断言按传入顺序返回兄弟甲、公共短针、兄弟乙；构造打印长针路径并返回非零的假套件走完整聚合链路，断言输出上守卫按传入顺序恰好命中短针与长针且对仓库根返回空表。主审计自检四十二条→四十八条，四套合计十一条加四十二条加二十八条加四十八条共一百二十九条，`quality_audit.py --selftest` 输出 `48/48 passed`、`selftest-cases 129/129 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 664→670，索引 664~669，全 `confidence: verified`）：文本含长针时前缀重叠两针须按传入顺序同时报出；仅含短针时不得误报长针；重复针与空串并存时按首次出现顺序去重；同一短前缀下多个兄弟长针须全部命中并保持参数顺序；前缀重叠用例至少一条走完整聚合输出确认会变红；六条并入后主审计四十八条、四套合计一百二十九条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.220，页面新鲜度差异 0 处、叶值 76,462 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第491轮：第六十批 quality-audit，主题是「真实导入失败演练只覆盖单文件模块：把包导入与语法错误降级、异常摘要路径占位与单行折叠补进主审计自检」。上轮聚合器的真实坏模块夹具只有单文件 .py，没有经过包目录初始化和包内相对导入，也没有语法错误在编译阶段的 SyntaxError；更关键的是 ERROR 行原样打印 str(exc)，若异常文本带绝对路径或多行，会绕过路径卫生与单行诊断约定。本轮在 `scripts/quality_audit.py` 新增 `_exception_summary(exc, base=None)`：把仓库根、传入 base 与异常自带绝对 filename/filename2 替换为 `<file>` 并把换行压成空格，`_run_selftest_all()` 的逐套 ERROR 行统一改用它。自检末尾在临时目录追加六条：包 `__init__.py` 顶层抛 RuntimeError、包 `__init__.py` 相对导入子模块而子模块顶层抛 RuntimeError、非法语法 .py 的 SyntaxError、三类坏套件与好套件混跑的顺序与路径卫生、带绝对路径消息的 SyntaxError 与两行自定义异常的摘要占位/单行、finally 恢复 sys.path 与 sys.modules 并递归遍历临时目录确认无 __pycache__。主审计自检三十六条→四十二条，四套合计十一条加四十二条加二十八条加四十二条共一百二十三条，`quality_audit.py --selftest` 输出 `42/42 passed`、`selftest-cases 123/123 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 658→664，索引 658~663，全 `confidence: verified`）：真实导入演练须覆盖包初始化与子模块导入失败；须补语法错误模块；异常摘要须把绝对文件名替换为占位符；须折叠多行成单行；包与语法夹具须恢复 sys.path 并递归扫描嵌套 __pycache__；六条并入后主审计四十二条、四套合计一百二十三条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.219，页面新鲜度差异 0 处、叶值 76,408 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第490轮：第五十九批 quality-audit，主题是「路径卫生只有正向输出检查，没有证明守卫在含路径时会变红：把泄漏检测收拢为可复用守卫并用注入路径文本补负例」。第486轮起三支脚本与聚合器陆续追加了路径卫生用例，但全部是「当前输出里不含临时目录或仓库根」的内联子串判断：如果判断写反、漏传路径针，或实现恒定返回空列表，所有用例仍会全绿，守卫失效无法被发现。本轮在 `scripts/quality_audit.py` 中抽出 `_path_leaks(text, paths)`：按传入顺序返回文本中出现的路径针，跳过空值并去重；既有三处路径卫生断言（聚合诊断、真实缺失模块诊断、真实坏模块文件诊断）改用该守卫，保持原有判断语义。自检末尾在临时目录作用域内追加六条：含仓库根绝对路径的文本返回对应针；含临时目录绝对路径的文本返回对应针；同时含两个路径针且其中一个重复、参数里另含空串时返回按针顺序排列的两个针且无重复；干净诊断文本与空串返回空列表；构造打印临时绝对路径并返回非零的 `leaky_suite` 走完整聚合链路，断言汇总为 0/1 且整段输出上守卫返回非空并含该临时目录；干净 `good` 套件经同一链路输出上守卫返回空列表，正负两例使用同一组临时目录、绝对路径与仓库根三针。主审计自检三十条→三十六条，四套合计十一条加四十二条加二十八条加三十六条共一百一十七条，`quality_audit.py --selftest` 输出 `36/36 passed`、`selftest-cases 117/117 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 652→658，索引 652~657，全 `confidence: verified`）：路径卫生判断必须抽成可独立调用的泄漏检测守卫；从不报警的守卫与没有守卫等价，必须用含路径文本证明会变红；故意把临时绝对路径注入假套件输出后聚合捕获文本上的守卫须返回非空；守卫须按传入针顺序返回全部命中且去重；干净假套件经同一链路后守卫须返回空表；六条并入后主审计自检三十六条、四套合计一百一十七条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.218，页面新鲜度差异 0 处、叶值 76,354 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第489轮：第五十八批 quality-audit，主题是「发布副本同步的写后重读失败分支只有文档没有样例：把源页与副本写后重读抛错、新建后重读抛错与诊断占位行补进 sync_site 自检」。第478轮把写后校验读取失败定为返回 1，但 --selftest 里注入的 reader 都只在写前预读抛错（走返回 2），没有样例走到写后重读失败的返回 1 分支；写后两侧字节其实一致却读不到副本指纹、以及副本原本不存在新建后再重读失败这两条路径更没人把守。本轮在 `scripts/sync_site.py` 的 `selftest()` 末尾原地追加四条：`post-write-page-reread-error` 让源页在复制完成后第 3 次读取抛 `PermissionError`，断言返回 1、调用次数为 3、副本已是最新 src、诊断含 `写后校验读取失败：<tmp>/...` 且输出无 `synced`；`post-write-deploy-reread-error` 让副本在第 4 次读取抛错，断言即使两侧字节一致也返回 1 而非 0；`post-write-reread-error-after-create` 先删副本、在第 3 次调用让新建副本重读失败，断言返回 1 且新副本完整保留；`post-write-reread-diagnostic-exact-line` 断言三份捕获输出都以单行占位标签诊断结尾、失败字样各只出现一次且不含临时目录。三条新捕获并入 `captured_diag` 与既有路径卫生断言，`sync_site.py --selftest` 二十四条→二十八条，四套合计十一条加四十二条加二十八条加三十条共一百一十一条，`quality_audit.py --selftest` 输出 `30/30 passed`、`selftest-cases 111/111 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 646→652，索引 646~651，全 `confidence: verified`）：写后重读失败必须返回 1 而非 2 或 0；写后重读源页失败时副本已落盘也不得打印 synced；写后字节相等但读不到指纹不能算成功；新建副本后重读失败同样返回 1 并保留文件；三条写后重读诊断以单行占位标签收尾且只出现一次；四条并入后同步自检二十八条、四套合计一百一十一条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.217，页面新鲜度差异 0 处、叶值 76,300 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第488轮：第五十七批 quality-audit，主题是「真实导入演练只覆盖了模块名不存在，临时目录里的坏模块文件、缺属性与导入期异常都没人演练：把非 ModuleNotFoundError 降级与临时夹具卫生补进主审计自检」。第487轮用不存在的模块名走默认 importer，只证明查找阶段抛出 ModuleNotFoundError 时能逐套降级；当模块文件真实存在于临时 sys.path 时，失败会发生在模块顶层代码执行、读取 selftest 属性或调用 selftest 三个阶段，报错类型分别是 RuntimeError、AttributeError 与 TypeError，此前从未用真实文件走到。本轮在 `scripts/quality_audit.py` 的 `selftest()` 末尾追加六条用例：在自动清理的临时目录写三个 .py 夹具（只有占位变量无 `selftest`、顶层 `raise RuntimeError('bad module import 488')`、`selftest = 42`），临时把临时目录插入 `sys.path` 并先清理同名 `sys.modules`，走默认 importer 验证缺属性 `AttributeError`、导入期 `RuntimeError`、调用期 `TypeError` 都打印带套名的 `selftest-suite ERROR` 并记该套退出码 2，好套件仍被调用且哨兵复核与汇总照常；三种坏模块混合运行断言 `selftest-all 1/4 suites passed`、只读哨兵仍复核；诊断输出断言不含仓库根、临时目录与其绝对路径，且 ERROR 行先于只读 PASS 行再先于汇总行；`finally` 无条件移除临时 `sys.path` 项并弹出三个模块缓存，清理后断言路径与模块已恢复且临时目录没有生成 `__pycache__`。主审计自检二十四条→三十条，四套合计十一条加四十二条加二十四条加三十条共一百零七条；`quality_audit.py --selftest` 输出 `selftest 30/30 passed`、`selftest-cases 107/107 cases passed across 4 suites`、`4/4 suites passed` 与 `readonly 8/8 sentinels unchanged`，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 640→646，索引 640~645，全 `confidence: verified`）：真实导入演练必须覆盖临时 sys.path 里已存在的坏模块文件；缺属性、导入期异常与不可调用 selftest 都记该套退出码 2 并继续；真实坏模块文件诊断不得泄露仓库根或临时路径并保持错误、只读、汇总顺序；真实坏模块导入后必须断言临时目录无 `__pycache__`；临时夹具须在 `finally` 恢复 `sys.path` 与 `sys.modules`；六条并入后主审计三十条、四套合计一百零七条且不改报告字段与计数键。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.216，页面新鲜度差异 0 处、叶值 76,246 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第487轮：第五十六批 quality-audit，主题是「聚合器的导入降级只演练了注入假 importer，四套用例总数也没有从实际输出汇总：把真实缺失模块路径与 `selftest-cases` 汇总断言补进主审计自检」。上一轮给三支脚本补了输出路径卫生断言，但 `quality_audit.py` 的 `--selftest` 只用注入 importer 测试惰性导入失败，没有经过真实的 `importlib.import_module` 异常路径，也没有统计四套自检实际跑了多少条用例。本轮在 `_run_selftest_all()` 中逐套用 `redirect_stdout` 捕获并原样转发标准输出，按末次 `selftest N/M passed` 累加实际通过与总数，在只读复核之后、套件汇总之前打印 `selftest-cases` 行；计数不相等时即使套件返回 0 也判失败返回 1，无计数行的假套件则省略该行。主审计自检追加六条：不注入 importer 的真实缺失模块诊断、该演练输出不含仓库根与临时绝对路径、两套计数相加、部分失败计数、计数不符强制失败、无计数行省略汇总；主审计十八条→二十四条，四套合计九十五条→一百零一条。**新增定理六条**（定理层 634→640，索引 634~639，全 `confidence: verified`）：真实缺失模块必须走默认导入路径演练；该演练诊断不得泄露路径；总数必须从实际输出解析；计数不等必须进入退出条件；无计数行不得空真；六条并入后主审计二十四条、四套合计一百零一条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.215，页面新鲜度差异 0 处、叶值 76,192 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第486轮：第五十五批 quality-audit，主题是「三支脚本自检输出里没有路径卫生断言：把仓库根路径与临时目录绝对路径不得进输出写成逐例用例」。上一轮给聚合器默认套件改惰性导入后，三支被聚合脚本自己的 --selftest 只打印逐例 PASS/FAIL 与用例名，sync_site 的失败诊断还用 `<tmp>/...` 占位标签，但「输出不含真实仓库绝对路径或临时目录绝对路径」只是约定，没有用例把守；某天谁在 print 里拼了 `ROOT`、`td` 或 `README` 绝对路径，日志就会随机器与随机临时后缀漂移，聚合器对稳定输出的断言也会失效。本轮在三支脚本的 selftest() 末尾原地追加七条路径卫生用例：`check_page_freshness.py` 把结果行与汇总行按输出格式拼出文本，追加 `selftest-output-omits-repo-root` 与 `selftest-output-omits-temp-abs-path` 两条，合计四十→四十二条；`sync_site.py` 在 `record()` 里把每条结果行存进 `emitted` 列表，并把第481轮八条捕获诊断（含 `buf17` / `buf18` 两份捕获）拼成 `captured_diag`，追加 `selftest-output-omits-repo-root` 与 `diagnostics-use-placeholder-labels-without-temp-path` 两条，断言结果行与诊断都不含 `ROOT` / `td` / 绝对临时路径且诊断保留 `<tmp>/` 标签，合计二十二→二十四条；`check_script_inventory.py` 给 `_selftest_check()` 加可选 `emitted` 记录参数，追加 `selftest-output-omits-repo-root`、`selftest-output-omits-readme-abs-path` 与 `selftest-output-uses-relative-case-labels` 三条，要求全部结果行带固定前缀且不含斜杠路径，合计八→十一条。四套合计改为脚本清单十一条、页面新鲜度四十二条、发布副本同步二十四条、主审计自身十八条，共九十五条。三支脚本的 `--selftest` 仍先于报告构建返回、不读真实页面或 README、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 628→634，索引 628~633，全 `confidence: verified`）：自检输出不得含真实仓库根路径、临时目录绝对路径与 README 绝对路径；失败诊断只用相对占位标签；路径卫生须同时覆盖逐例结果行与捕获诊断；三支脚本原地扩为四十二、二十四、十一条且四套合计九十五条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.214，页面新鲜度差异 0 处、叶值 76,138 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第485轮：第五十四批 quality-audit，主题是「默认套件在进入逐套 try 前就导入，任一模块缺失会让整条 --selftest 抛 traceback：把默认四套改成惰性导入并在自检里演练导入失败」。上一轮把主审计自身 selftest 作为第四套并入合计入口，但 `_run_selftest_all` 仍在逐套循环外 `import` 三支脚本：任一模块缺失或取不到 `selftest` 属性时异常直接抛出，既没有 `selftest-suite ERROR` 诊断，也不会跑其余套件、复核哨兵或打印汇总。本轮抽出 `_lazy_selftest(module_name, importer=None)` 与 `_default_suite_specs()`：前三套只在调用时导入并执行 `selftest()`，第四套直接引用本脚本 `selftest`；导入异常落进既有逐套 `try/except`，打印 `quality_audit: selftest-suite ERROR <套名> <异常类型>: <消息>` 并记退出码 2，其余套件、只读哨兵复核与末尾汇总照常完成。主审计自检追加八条：假 importer 抛 `ModuleNotFoundError` 只影响该套且其余套件仍跑、缺 `selftest` 属性打印 `AttributeError`、惰性套件只在调用时导入、透传模块非零返回、默认四套名称与自身 `selftest` 身份、正常与异常输出都不含临时目录绝对路径、ERROR 行早于只读复核与汇总、两套导入失败汇总 0/2 且哨兵复核仍执行；四套合计改为脚本清单八条、页面新鲜度四十条、发布副本同步二十二条、主审计自身十八条，共八十八条。仍先于数据加载与报告构建返回，不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 622→628，索引 622~627，全 `confidence: verified`）：模块导入失败必须留在逐套 try 内不能中断整条自检；默认套件构造必须无副作用并保持四套名称与自身身份；导入失败诊断须带套名与异常类型且早于只读复核和汇总；惰性包装须透传 selftest 返回码且只导入一次；临时目录诊断不得泄露绝对路径；导入失败八条并入主审计第四套使十条变十八条、合计八十变八十八条且不改 counts/info。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.213，页面新鲜度差异 0 处、叶值 76,084 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第484轮：第五十三批 quality-audit，主题是「聚合只读自检只演练了全绿路径：给 `quality_audit.py --selftest` 补失败路径与哨兵变动自检并作为第四套并入」。上一轮给主审计加 `--selftest` 把三支脚本自检串成一条只读合计命令，但异常套件、非零套件、哨兵被改动/新建/删除等失败分支从未演练，字节码开关在异常后是否恢复、空套件列表会不会出现 0/0 空真也没有样例。本轮把 `_run_selftest_all` 的套件映射 `suite_specs`、哨兵名单 `sentinels` 与根目录 `root` 参数化（默认仍指向真实三支脚本与八个哨兵），给主审计自身新增 `selftest()` 作为第四套并列：用 `tempfile.TemporaryDirectory` 临时目录与注入假套件跑十条用例，覆盖异常套件打印 `selftest-suite ERROR` 后仍跑完其余套件并返 1、非零套件返 1、哨兵被改写/新建/删除判 FAIL 返 1、前后同缺席判 PASS 返 0、运行期 `sys.dont_write_bytecode` 为真且异常后恢复原值、全部套件异常汇总 0/2、空套件列表拒绝 0/0 空真；套件汇总改为四套并列（脚本清单八条、页面新鲜度四十条、发布副本同步二十二条、主审计自身十条，合计八十条）。自检捕获标准输出逐条断言 ERROR 行、逐套退出码汇总与 PASS/FAIL 行；仍先于数据加载与报告构建返回，不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 616→622，索引 616~621，全 `confidence: verified`）：失败路径必须注入假套件才测得到；聚合自检必须捕获标准输出断言 ERROR/汇总；哨兵改写/新建/删除必须用临时根目录；字节码恢复须在抛异常套件后断言；空套件与全部异常必须返 1 不能空真；主审计十条自检作为第四套并入合计八十条且不改 counts/info。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.212，页面新鲜度差异 0 处、叶值 76,030 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第483轮：第五十二批 quality-audit，主题是「三支脚本的 --selftest 只有三条命令、口径说明里没有合计入口：给主审计加 --selftest 一条只读合计命令并登记收尾前跑法」。上一轮把页面新鲜度自检扩到四十条后，三支带 --selftest 的脚本仍要分三次执行：脚本清单八条、页面新鲜度四十条、发布副本同步二十二条，收尾前容易漏跑，也没有校验这些自检是否真的不落盘。本轮给 `scripts/quality_audit.py` 增加 `--selftest`，在主函数最前、任何 `load()` 之前分支返回：进程内依次调用三支脚本的 `selftest()`（单套异常只记录该套失败并继续后面套件），临时把 `sys.dont_write_bytecode` 置真并在 `finally` 恢复，避免 import 生成 `__pycache__`；执行前后对八个哨兵文件（`README.md`、`index.json`、`backlog.json`、三份报告、`docs/index.html` 与发布副本 `../dota2-kb-site/index.html`）取 SHA256，缺席记为 `None`，逐件打印 `selftest-readonly PASS/FAIL`，末尾汇总三套退出码与八个哨兵不变数，任一失败或变动返回 1。合计七十条既有用例加八项只读哨兵复核全过，不加载数据、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 610→616，索引 610~615，全 `confidence: verified`）：合计自检须在数据加载与报告构建前分支返回；进程内 import 必须临时关闭字节码写入才算只读；只读护栏须对八个哨兵文件做前后 SHA256 快照并区分缺席与未变；聚合器须逐套捕获异常并跑完全部套件；只有全部套件与全部哨兵通过才返回 0；README 口径说明必须登记收尾前的单条合计命令。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.211，页面新鲜度差异 0 处、叶值 75,976 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第482轮：第五十一批 quality-audit，主题是「差异超过 200 处后的截断与早退报告缺 `page_chars` 都没样例：给页面新鲜度自检再补八条用例」。第479轮给 `build_report()` 补的多差异自检最多只有四处，`compare()` 本身返回全部差异、`build_report()` 写报告时把 `diffs` 截到前 200 处而 `diff_count` 与 `leaf_count` 仍按全量计的口径没有样例；缺页与不可解析两条早退路径不返回 `page_chars`、只有解析成功路径才有该键也只是读代码才知道。本轮在 `scripts/check_page_freshness.py` 的既有 `selftest()` 末尾追加八条：`compare-over-200-returns-all-diffs` 与 `compare-over-200-sorted-key-order` 用 205 个键直调 `compare()`，断言返回 205 处差异、叶值 205 且路径按字典序；`build-report-200-diffs-kept-all` 断言 200 处差异全部保留、`diff_count` 与 `leaf_count` / `top_keys` 配套；`build-report-201-diffs-truncated-to-200` 与 `build-report-205-diffs-truncation-head-tail` 断言 201 与 205 处差异都截到 200 处、头部从 k000 到 k199 且不含 k200；`build-report-truncation-keeps-full-counts-summary` 断言截断后 `diff_count`、`leaf_count`、`top_keys` 与 `version` 仍按全量汇总；`build-report-missing-page-omits-page-chars` 与 `build-report-unparsable-page-omits-page-chars` 断言两条早退报告都没有 `page_chars` 键。自检合计四十条全过，仍先于报告构建判断、不读真实页面、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 604→610，索引 604~609，全 `confidence: verified`）：`compare()` 返回全量差异而截断只在 `build_report()` 报告层发生；`diffs` 截断不得改写 `diff_count`、`leaf_count`、`top_keys` 与 `version` 全量摘要；差异上限 200 的边界必须同时测 200 与 201 两侧；截断必须保留排序头部并断言首尾路径与越界路径缺席；缺页与不可解析早退报告不返回 `page_chars` 只有成功路径才有；页面新鲜度自检在既有开关内从三十二条扩到四十条且不改报告字段与 counts 口径。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.210，页面新鲜度差异 0 处、叶值 75,922 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第481轮：第五十批 quality-audit，主题是「`--check` 遇目录与断链链接没人演练、失败诊断的定位标签也没断言：给同步自检再补八条用例」。第478轮补的六条边界只看返回码与副本内容，`--check` 在副本路径被目录占据或断链符号链接时是否也返 2 没有专门样例，各失败分支打印的 `page_label` / `dir_label` / `file_label` 定位前缀也没有断言，标签拼错或侧别互换时自检仍会全过。本轮在 `scripts/sync_site.py` 的原有十四条之后追加八条：`check-deploy-path-is-directory` 与 `check-broken-symlink-deploy` 分别用同名子目录和指向不存在目标的符号链接做只比对输入，断言返回 2、输出含副本文件标签、原路径与目录内文件或链接保持原样且不新建目标；`missing-page-label`、`missing-deploy-dir-label`、`page-read-error-label`、`deploy-read-error-label`、`copier-error-label` 与 `post-write-mismatch-label` 用标准库内存缓冲捕获单次调用输出，断言各分支固定短语与对应侧别标签出现，命令行为不变；写后不一致的打印补上副本文件标签后再列 `src` / `dst` 读数，使返回 1 与返回 2 的副本侧分支共享定位口径；自检合计二十二条全过，仍先于真实同步判断、不写任何报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 598→604，索引 598~603，全 `confidence: verified`）：`--check` 遇目录或断链链接同为 2 且不得当缺失或差异；断链链接靠 `isfile` 与 `lexists` 的差值归入非普通文件分支；失败输出里的侧别标签是唯一定位线索；只断言返回码看不出标签缺失必须捕获标准输出；八条新用例并入原 `--selftest` 从十四条扩到二十二条且不改报告字段；写后不一致诊断同样要带副本文件标签并保留两侧读数。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.209，页面新鲜度差异 0 处、叶值 75,868 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第480轮：第四十九批 quality-audit，主题是「解析成功路径与副本分类透传仍没样例：给页面新鲜度自检再补八条 build_report() 用例」。第479轮让 `build_report()` 接收临时页面与副本路径并覆盖三类早退，但解析成功路径仍只在真实页上走过，临时副本 same/stale 与 extras 分类是否原样透传进报告、`page_chars` 是否按字符数返回、畸形 UTF-8 与页面路径为目录时的早退分支都没有样例。本轮给 `build_report()` 再增加可选 `payload` 参数（默认 `None` 仍调用 `docs/build.py` 的 `build_payload()`，生产调用与报告字段不变），并在同一个 `selftest()` 追加八条用例：成功解析页面的 `page_chars` 按解码后字符数计且版本/顶层键/叶值正确、注入载荷制造两处 `value` 差异、临时副本 same 与 stale 状态透传且 stale 不改页面 `ok`、`extras_detail` 的同名同字节/同名异字节/orphan 三件分类与子目录排除透传、畸形 UTF-8 页面的 `UnicodeDecodeError:` 前缀 `unparsable-page`、解析成功但副本目录缺失时 `present=false` 与空名单、页面路径是目录时的 `IsADirectoryError:` 前缀 `unparsable-page`，合计三十二条全过，仍不读真实页面、不写报告、不改 counts 34 键与 info 11 条。**新增定理六条**（定理层 592→598，索引 592~597，全 `confidence: verified`）：`build_report()` 的 payload 注入只开测试入口且默认保持生产调用；`page_chars` 是解码后字符数需含多字节字符才能与字节数区分；畸形 UTF-8 在标记查找与 JSON 解码前就归 `unparsable-page` 并保留 `UnicodeDecodeError:`；页面路径为目录时走 `IsADirectoryError:` 的 `unparsable-page` 而非 `missing-page`；副本 same/stale 透传且 stale 不改页面 `ok`；解析成功路径的 extras 排序与逐件分类原样透传、副本目录缺失时保持空名单。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.208，页面新鲜度差异 0 处、叶值 75,814 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第479轮：第四十八批 quality-audit，主题是「多差异排序、excerpt 截断与缺页坏页早退都没样例：给页面新鲜度检查再补八条自检用例」。第477轮给 `scripts/check_page_freshness.py` 的 `--selftest` 新增八条 `compare()` 用例，但每条只制造一处差异，多差异同时出现时按根键排序与列表下标输出的顺序、缺键/长度/类型/值差混排时的叶值分母，以及 `excerpt()` 的字符串不加引号、非字符串转 JSON、超过上限截断都没有直测；`build_report()` 的缺页、找不到 DATA 标记与坏 JSON 三个早退分支也只在真实页上走全等路径，没有临时夹具。本轮在同一个 `selftest()` 里再追加八条用例：`compare-multi-diff-dict-key-and-list-order`（根键排序后接列表下标，断言路径顺序与叶值分母）、`compare-mixed-kinds-sorted-and-leaf-accounting`（缺键、长度、类型与值差混排，只把实际比较到的标量计叶值）、`excerpt-short-scalars-formatting`、`excerpt-long-string-unquoted-truncated`、`excerpt-structured-value-truncated`、`build-report-missing-page`、`build-report-page-missing-marker` 与 `build-report-page-invalid-json`；为让后三条能完全在临时目录演练，`build_report()` 新增默认 `None` 的 `page_path` / `site_copy` / `site_dir` / `docs_dir` 可选参数并回落真实常量，生产调用与报告字段不变。自检在 `main()` 里仍先于报告构建判断，不读真实页面、不写报告、不改 counts 键或 info 条数（`quality_audit.py` 仍 0 error / 0 warning / 11 条 info、counts 34 键），实测二十四条全过。**新增定理六条**（定理层 586→592，索引 586~591，全 `confidence: verified`）：多差异排序与混排叶值需专门用例；`excerpt()` 的引号与截断口径需分三类断言；真实页永远可解析使缺页与坏页早退无保护；早退分支自检要求 `build_report()` 路径参数化并在临时目录回落；缺标记与坏 JSON 都归 `unparsable-page` 但须保留异常类型前缀；页面新鲜度自检并入既有开关从十六条扩到二十四条且不改报告字段与计数键。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.207，页面新鲜度差异 0 处、叶值 75,760 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第478轮：第四十七批 quality-audit，主题是「正常、缺失与写坏之外，权限与路径形态没人演练：给 sync_site.py 的 --selftest 补六条读写边界用例」。第470轮给 `scripts/sync_site.py` 加了 `--selftest`，八条用例只覆盖源页/发布目录/副本缺失、新建、覆盖、已一致不重写与注入坏 copier 的写后不一致；源页或副本读取抛 `OSError`、发布目录被普通文件占据、副本路径被目录占据这些实盘可能遇到的前置失败从未被样例走到，遇到时脚本会直接抛异常或落到复制异常。本轮给 `sync_page()` 加可选 `reader` 参数（默认仍 `sha256_file`，命令行与生产调用不变），把源页读取、已有副本读取、写入调用与写后重读分别包进 `OSError` 捕获：源页或副本不可读打印带侧别定位信息返回 2 且不覆盖副本，副本路径存在但不是普通文件返回 2 且不覆盖，copier 抛 `OSError` 打印写入失败返 2 并保持旧副本原样，写后校验读取失败返 1；`--selftest` 在原八条之后追加六条：`deploy-dir-is-file`、`extra-file-preserved`、`page-read-error`、`deploy-read-error`、`copier-permission-error`、`deploy-path-is-directory`，逐例 PASS/FAIL 与汇总沿用原口径，实测十四条全过，仍先于真实同步判断、不写任何报告、不改 counts 键或 info 条数（`quality_audit.py` 仍 0 error / 0 warning / 11 条 info、counts 34 键）。**新增定理六条**（定理层 580→586，索引 580~585，全 `confidence: verified`）：原八条同步自检不覆盖不可读与非普通文件路径；源页或副本不可读返 2 并定位而不是异常上抛；可注入 reader 让权限失败无需 chmod 即可稳定自检；复制抛错返 2 与写后字节不符返 1 分档；副本路径先判普通文件且保留发布目录内额外文件；同步自检并入既有开关从八条扩到十四条且不改报告字段与计数键。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.206，页面新鲜度差异 0 处、叶值 75,706 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第477轮：第四十六批 quality-audit，主题是「页面与现源一致时 compare() 只走到全等路径：给逐叶比对补差异分支自检」。第474轮给 `scripts/check_page_freshness.py` 加了 `--selftest`，但八条用例只覆盖 `classify_extra` 与 `site_copy_report` 的副本分类/状态分支；`compare()` 在真实页与现源一致时只走全等路径，类型不等、仅页有键、仅源有键、标量值不同、列表长度不等提前返回不计叶值、忽略路径先于类型判断、嵌套列表路径与叶值分母都没有样例。本轮在同一个 `selftest()` 里直接调用 `compare()` 再跑八条纯内存用例：全部相等且忽略 `meta/generated_at`（叶值只数其余标量）、标量值不同返回 `value` 差异并计叶值、类型不等只报 `type` 且不下钻、缺键归 `missing-in-page` 且子树不计叶值、多键归 `extra-in-page` 且子树不计叶值、列表长度不等只报一条 `length` 且叶值为零、忽略路径连类型不等也跳过且叶值为零、嵌套列表值差路径带下标且叶值按比较到的标量累计；逐例打印 PASS/FAIL 与用例名并报通过数比总数，实测十六条全过；`--selftest` 仍在 main 里先于 `build_report()` 判断，不读真实页面、不写报告、不改 counts 键或 info 条数（`quality_audit.py` 仍 0 error / 0 warning / 11 条 info、counts 34 键）。**新增定理六条**（定理层 574→580，索引 574~579，全 `confidence: verified`）：一致页面只走到相等路径导致差异分支无回归保护；比对自检须同时断言差异字典形状与叶值计数；列表长度不等只报一条 `length` 且叶值为零；忽略路径先于类型判断与叶值计数；缺键、多键与类型不等只整体报告子树不计内部叶值；`compare()` 用例并入既有 `--selftest` 并使用例数从八条扩到十六条。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.205，页面新鲜度差异 0 处、叶值 75,652 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第476轮：第四十五批 quality-audit，主题是「只在真实 README 上全绿通过的运行手册分区，分支没有回归保护：给 check_script_inventory.py 的 runbook 检查补可注入文本的 --selftest」。第475轮把口径说明说明正文纳入幽灵与角色核对了，但该分区一直只在真实 README 上运行：真实文档当下恰好覆盖全部运行手册脚本、正文也无旧名与角色错配，实盘只走到通过路径，围栏状态切换、表格行跳过、正文幽灵、正文角色不符、仅正文不能顶替未提及这些分支从未被样例走过，后续重构把围栏开关写反或把表格算进正文时不会立刻报错。本轮给 `scripts/check_script_inventory.py` 新增 `--selftest`，并把 `_runbook_partition(text, actual=None)` 的实际脚本清单参数化（默认仍调用 `actual_scripts()`，生产调用不变）；自检在内存里用 `_selftest_fixture()` 拼最小 README 夹具（目录树脚本行带职责前缀、两行以上口径表、命令锚点与围栏命令块，再按用例加说明正文、围栏块或省略小节），实际清单传入夹具角色表的键，跑八条用例：`baseline-ok`、`table-entries-not-prose`、`fenced-block-skipped`（围栏内放不存在脚本与采集脚本并断言两者都不出现）、`prose-before-and-after-fence`（围栏前后正文都能抽到、围栏内不抽）、`prose-ghost-detected`（正文不存在脚本进 ghost 与 prose_only）、`prose-role-mismatch-detected`（正文采集脚本进 role_mismatch）、`prose-only-not-enough-for-coverage`（missing 与 prose_only 同时列出同一脚本）、`missing-runbook-section`（报 `no-runbook-section` 解析错误），逐例打印 PASS/FAIL 与用例名并报通过数比总数，实测八条全过；`--selftest` 在 main 里先于 `build_report()` 判断，不读真实 README、不碰真实报告、不改 counts 键或 info 条数（`quality_audit.py` 仍 0 error / 0 warning / 11 条 info、counts 34 键）。**新增定理六条**（定理层 568→574，索引 568~573，全 `confidence: verified`）：只在真实文档上全绿的检查器分支没有回归保护；把文档文本注入分区函数可在不改文档与报告的前提下测分支；自检必须同时注入角色映射与实际脚本清单才算脱离磁盘；围栏跳过、表格跳过、正文幽灵、正文角色不符与仅正文不顶替未提及五种退化各需独立用例；自检开关在生成报告之前执行且不写报告不改计数；自检沿用其他软检查的 --selftest 开关、逐例 PASS/FAIL 与通过数比总数口径。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.204，页面新鲜度差异 0 处、叶值 75,598 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第475轮：第四十四批 quality-audit，主题是「口径说明正文里提到的脚本名没人核对：把表格与命令块之外的说明段也纳入幽灵与角色核对」。第472轮只从「质量审计与软检查（口径说明）」小节的表格行与「必须按这个顺序跑」围栏命令块抽 `scripts/` 脚本名，同一小节里解释口径的说明段（例如说明 `sync_site.py` 是收尾唯一写文件的脚本、说明 --selftest 覆盖什么）却完全不在扫描范围，里面若留下改名或删掉的脚本名不会报幽灵，提到非审计/软检查/收尾同步职责的脚本也不会报角色不符。本轮给 `scripts/check_script_inventory.py` 新增 `_runbook_prose_mentions()`：在小节内按行扫描，围栏代码块整段跳过（含 ``` 切换状态）、表格行（去前导空白后以 `|` 开头）跳过，其余说明正文按同一 `RUNBOOK_SCRIPT_RE` 抽带 `scripts/` 前缀的 `*.py` / `*.sh` 名字并去重；`_runbook_partition()` 保留原有 `mentioned`（仅表格行+命令块，用于未提及判定，正文单独提及不能顶替）、`missing`、`ghost` 与 `role_mismatch`，另新增 `prose_mentioned`（说明正文全部脚本名）、`prose_only`（仅正文出现而不在表/命令块里）与 `all_mentioned`（两者并集、保持表/命令块在前），把 `ghost` 与 `role_mismatch` 的核对范围扩到并集。实测该小节说明正文提到三支脚本（`sync_site.py`、`check_script_inventory.py`、`check_page_freshness.py`）且全部已在口径表与命令块中，故 `prose_only` 为空、幽灵 0、角色不符 0；另用两类合成负例验证——正文加不存在的脚本名会进 `ghost` 与 `prose_only`，正文加职责为「采集」的脚本会进 `role_mismatch`；再构造把表与命令块中的某支脚本换名、只在正文保留原名的样例，确认它仍进 `missing`（正文提及不算已提及），`prose_only` 与 `missing` 同时列出同一脚本。`quality_audit.py` 不新增 info 行，把既有 runbook 汇总 info 扩写为「口径表与命令块提及 %d 支、说明正文另提及 %d 支（其中仅正文 %d 支）…幽灵与角色不符含正文提及」，`counts` 新增 `runbook_prose_mentioned` 与 `runbook_prose_only` 两键（32→34 键），未提及、幽灵、角色不符逐条 warn、不判 error；README 口径表、目录树描述行与口径说明段写明正文提及只参与幽灵/角色核对、不计入满足未提及检查，仅正文提及另列 `prose_only`。**新增定理六条**（定理层 562→568，索引 562~567，全 `confidence: verified`）：说明正文里的脚本名和表格行一样是对仓库的陈述、必须核对；表与命令块出现才算满足必须提及、正文提及只喂幽灵与角色核对；正文扫描必须跳过表格行与围栏代码块免得重复来源；幽灵与角色检查只看已声明来源会漏掉正文里的旧引用；仅正文出现的脚本名应单列而不是悄悄并入已声明清单；从两类来源扩到三类时保持既有分区字段不变、只新增两个计数键。三项审计 0 error / 0 warning：`quality_audit.py` 11 条 info（counts 34 键）、`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.203，页面新鲜度差异 0 处、叶值 75,544 个（六条定理各九个叶值与两个新计数键，较上轮 +56），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第474轮：第四十三批 quality-audit，主题是「没有真实样例走到过的 orphan 分支只是纸面代码：给页面新鲜度检查补临时目录自检」。第468轮给发布副本目录的额外文件补了 `extras_detail` 逐件分类，但真实 `../dota2-kb-site/` 里的两件额外文件都与 `docs/` 同名，实盘只走到 `docs-shadow` 分支，`orphan` 分支从未被真实输入执行过；第470轮给 `sync_site.py` 用临时目录加了 `--selftest` 后，这一支仍没有回归保护。本轮把 `scripts/check_page_freshness.py` 的 `classify_extra` 与 `site_copy_report` 目录路径参数化（新增可选 `site_dir` / `docs_dir` / `site_copy`，默认仍指真实副本与 `docs/`，生产调用不变），并新增 `--selftest`：在自动清理的临时目录里跑八条用例——同名同字节影子、同名异字节影子、无同名 orphan 的四个 docs 字段保持 null、extras 按名字排序且排除 `index.html` 与子目录、删掉 `index.html` 后 extras 仍照常枚举、副本与仓库页 stale、副本目录不存在、仓库页缺失，逐例打印 PASS/FAIL 并报通过数比总数，实测八条全过；临时目录用完即删，不碰真实仓库页与发布副本，也不写任何报告。本轮不新增脚本、不新增 data 文件、不新增 info 行或 counts 键，`quality_audit.py` 仍是 0 error / 0 warning / 11 条 info（counts 32 键）。**新增定理六条**（定理层 556→562，索引 556~561，全 `confidence: verified`）：无真实样例的 orphan 分支须用临时样例跑一遍；目录参数化让分类器可在临时目录里自检而不碰真实副本；同名影子副本的字节相同与不同要两份夹具分别断言；orphan 记录的 docs 字段须保持 null 而非空串或 false；extras 名单要先于 `index.html` 是否存在判断生成；新鲜度自检只打印逐例结果与汇总、不读真实页面不写报告不改分母。三项审计 0 error / 0 warning：`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.202，页面新鲜度差异 0 处、叶值 75,488 个（六条定理各九个叶值，较上轮 +54），发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第473轮：第四十二批 quality-audit，主题是「职责前缀只判词表成员还挡不住放错子树：给目录树职责前缀加按子树限定的作用域检查」。第471轮的 `ROLE_PREFIXES` 词表是全局的，顶层、docs/、schema/、data/、scripts/ 共用同一词表，把「数据：」写在 scripts/ 脚本行或把「审计：」写在 data/ 数据行都能通过；第471轮已说明只判前缀词表成员、不判角色与文件是否匹配，本轮补上位置这一层但仍不判真实职责。本轮给 `scripts/check_script_inventory.py` 的 `annotations` 分区加 `SCOPE_ROLES` 映射：按目录树顶层节点位置把文件行归入顶层文件、docs/、schema/、data/、scripts/ 五个作用域，子行继承所属顶层节点的作用域，顶层文件行归顶层作用域；每个作用域声明允许的职责前缀集合（顶层：说明/索引/进度；docs/：配置/说明/生成物/构建/模板；schema/：契约；data/：数据/生成物；scripts/：构建/维护/采集/发布/软检查/审计/收尾同步），前缀在词表内但不属该行所在作用域集合时记入 `prefix_scope_invalid`（带文件名、前缀、作用域），与 `prefix_unknown` 分列。实测目录树 46 个文件行全部在词表内且与所在子树相符（缺前缀 0、未知前缀 0、作用域不符 0），报告 counts 36→37 键。`quality_audit.py` 不新增 info 行，把既有注释 info 扩写为带作用域不符数（info 仍 11 条），`counts` 新增 `annotations_prefix_scope_invalid` 一键（31→32 键），作用域不符逐条 warn、不判 error；README 口径表、目录树描述行与说明段写明五个作用域的允许集合、作用域由目录树顶层位置而非文件后缀决定、只判位置与词表不判真实职责。**新增定理六条**（定理层 550→556，索引 550~555，全 `confidence: verified`）：词表内不等于适合所在子树；每个子树用一张扁平映射声明允许前缀；作用域由目录树顶层节点位置而非后缀决定；作用域不符与未知前缀是两类不同修复；作用域检查并进既有注释 info、只多一个计数键；作用域检查只判位置与词表、不判文件真实职责。三项审计 0 error / 0 warning：`quality_audit.py` 11 条 info（counts 32 键）、`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.201，页面新鲜度差异 0 处、叶值 75,434 个，发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第472轮：第四十一批 quality-audit，主题是「审计口径与收尾命令里提到的脚本名没人核对：把口径表与命令块正文纳入脚本清单双向检查」。目录树清单从第461轮起一路接到六分区与职责前缀，但 README「质量审计与软检查（口径说明）」里的表格行与「必须按这个顺序跑」命令块正文仍只靠手写：脚本改名或删掉后，口径表与收尾命令里会留下跑不通的脚本名；新增一支审计或软检查脚本后，也可能只进目录树、忘了进口径表或命令块。本轮给 `scripts/check_script_inventory.py` 新增 `runbook` 分区：只从「质量审计与软检查（口径说明）」小节的表格行与「必须按这个顺序跑」下方围栏代码块正文里抽带 `scripts/` 前缀的 `*.py` / `*.sh` 名字（`docs/build.py` 等非 `scripts/` 路径不认，同一脚本重复出现只计一次），再以目录树行尾注释职责前缀属于审计、软检查、收尾同步的实际脚本为应提及集合，双向比对出未提及、幽灵与角色不符三清单；职责属三类的七支脚本在口径表与命令块都覆盖，实测提及与应提及一致（未提及 0、幽灵 0、角色不符 0），报告 counts 31→36 键。`quality_audit.py` 新增一条常驻 info 报口径表与命令块提及数、应提及数与三类异常数（info 10→11 条），`counts` 新增 `runbook_missing`、`runbook_ghost`、`runbook_role_mismatch` 三键（28→31 键），三类异常逐条 warn、不判 error；README 口径表、目录树描述行、收尾命令注释与口径说明段同步写明范围边界：只认带 `scripts/` 前缀路径、构建/维护/采集/发布脚本只要求在目录树登记、不要求进表或命令块。**新增定理六条**（定理层 544→550，索引 544~549，全 `confidence: verified`）：口径表与命令块提到的脚本名也要与磁盘对账、不能只靠手写；脚本名提取只认显式 `scripts/` 路径以免把 `docs/build.py` 误算成幽灵；应提及集合由目录树职责前缀派生而不是硬编码清单；表中或命令块任一处出现即算已提及、重复只计一次；未提及、幽灵与角色不符是三类不同修复动作，须分列清单；脚本提及检查并进既有脚本清单报告与新增一条常驻 info，页面叶值只因新定理与新增 info、counts 键增长。三项审计 0 error / 0 warning：`quality_audit.py` 11 条 info（counts 31 键）、`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.200，页面新鲜度差异 0 处、叶值 75,379 个，发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第471轮：第四十批 quality-audit，主题是「目录树注释有内容但角色不可判：给行尾注释加职责前缀结构化检查」。第464轮只判注释存在与生成物脚本名，其余注释文字对检查器只是任意字符串，读不出哪一行是数据源、哪一行是生成物、哪一行是软检查；要靠人读才知道角色。本轮给 `scripts/check_script_inventory.py` 的 `annotations` 分区加职责前缀判据：注释必须以「职责：」开头、职责属于检查器常量 `ROLE_PREFIXES` 的十五个词（说明、索引、进度、配置、模板、契约、构建、维护、采集、发布、数据、生成物、软检查、审计、收尾同步）；解析用锚定注释开头的 `PREFIX_RE`，只读前缀不搜正文，缺前缀记 `prefix_missing`、前缀不在词表记 `prefix_unknown`（带出文件名与见到的前缀），并输出按词表排序的 `prefix_counts`；`prefixed` 与两类清单都计入 `ok`。README 目录树全部 46 个文件行补齐前缀（顶层三行「说明：」「索引：」「进度：」、docs/ 五件、schema/ 一件、data/ 十四个数据源加六个「生成物：」、scripts/ 十七支按「构建：」「维护：」「采集：」「发布：」「软检查：」「审计：」「收尾同步：」分类），`check_script_inventory.py` 报文件行 46 行（未注释 0；职责前缀 46/46、缺前缀 0、未知前缀 0；生成物 6 条、缺脚本名 0），报告 counts 由 28 键增至 31 键。`quality_audit.py` 不新增 info 行，只把既有注释 info 扩写为带前缀通过数与两类异常数（info 仍 10 条），`counts` 新增 `annotations_prefixed` 与 `annotations_prefix_invalid` 两键（26→28 键），缺前缀与未知前缀各按形状逐条 warn、不判 error；口径表写明只判前缀词表成员、不判角色与文件是否匹配。**新增定理六条**（定理层 538→544，索引 538~543，全 `confidence: verified`）：注释有内容只证明文件被解释过、职责须靠前缀机器分类；前缀检查只读注释头部并查声明词表；前缀词表必须覆盖目录树全部文件行而非某一子树；缺前缀与未知前缀修复动作不同须分列两清单；前缀检查并进既有注释 info、只多两个计数键不改 info 条数；前缀检查只保证有词表内角色、不保证角色与文件职责相符。三项审计 0 error / 0 warning：`quality_audit.py` 仍 10 条 info（counts 28 键）、`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条、`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.199，页面新鲜度差异 0 处、叶值 75,321 个，发布副本由 `sync_site.py` 同轮同步且逐字节一致，计数主张 204 处。

第470轮：第三十九批 quality-audit，主题是「同步脚本只有手工验证：给 `scripts/sync_site.py` 加 `--selftest` 自动回归自检」。第469轮把复制与写后校验合成 `scripts/sync_site.py`，但三态与写后不一致分支只在真实仓库与真实副本上手测过一次，改脚本后没有可重复回归手段；且测试若借真实路径会改写发布页并受当时副本状态影响。本轮把同步逻辑参数化为 `sync_page(page, deploy_dir, check_only, copier)`，新增 `--selftest`：在 tempfile 自动清理的临时目录搭最小 `docs/index.html` 与临时发布目录，用可替换 copier 逐一覆盖源页缺失、发布目录缺失（不自动新建）、副本缺失时只比对返 2、写模式新建并写后核对、副本不同时只比对返 1 且不改副本、写模式覆盖后一致、已一致时不重写（副本 mtime 固定在旧时刻且不变）与注入写坏内容的 copier 触发写后不一致返 1 共八条分支；逐条打印 PASS/FAIL 并在结尾报通过数/总数，全部通过才返回 0。脚本仍不新增文件、不写任何 JSON 报告、不调用 git，`scripts/` 清单仍 17 支。

**新增定理六条**（定理层 532→538，索引 532~537，全 `confidence: verified`）：只在真实文件上手测的同步脚本没有回归保护；自检须在自动清理的临时目录里搭最小布局、真实仓库页与发布副本不参与；已一致不重写要用副本 mtime 不变加退出码 0 共同证明；写后不一致分支要靠可注入 copier 才测得到；自检逐用例报 PASS/FAIL 并报通过数/总数、单点失败不被汇总行掩盖；在既有脚本内加自检标志不改 scripts 与报告分母，叶值只因新定理增长（75,265 个叶值，差异 0 处）；三项审计 0 error / 0 warning，`quality_audit.py` 仍 10 条 info。

第469轮：第三十八批 quality-audit，主题是「发布副本同步仍是手工 cp：把复制与写后校验合成 `scripts/sync_site.py`」。第459~468轮把副本的比对（整文件 SHA256、extras 名单与逐件分类）做全了，但写的一侧一直是一条手敲的 `cp docs/index.html ../dota2-kb-site/index.html`：漏跑、跑错目录、复制到一半都只能等随后的新鲜度检查事后报差异，而「这一步到底跑过没有」在仓库里没有痕迹。本轮新增脚本 `scripts/sync_site.py`（不写知识库数据、不调用 git、不落 JSON 报告）：读 `docs/index.html` 的字节数与 SHA256，发布副本已逐字节相同则打印 already-same 不重写；否则整文件写到 `../dota2-kb-site/index.html`，写完重读两侧文件各算一次字节数与整文件 SHA256 才判定成功；不重建页面（重建仍只走 `docs/build.py`）、不自动新建缺失的副本目录；退出码 0 成功或已一致、1 写后不一致、2 源页或副本目录/副本文件缺失，`--check` 只比对不写、同义返回 0/1/2。收尾命令块里的 cp 行换成 `python3 scripts/sync_site.py`，口径说明引入句补上该脚本的写入范围，命令块下方补退出码与 `--check` 说明，「发布副本目录注意」段同步改写，目录树 `scripts/` 段补一行（`resolve_talent_values.py` 的 `└──` 改成 `├──`）。`quality_audit.py` 的 info 条数与 counts 键数不变（仍 10 条 info、26 键），`data/script_inventory_report.json` 的 scripts 与 annotations 分母各上移一，新增脚本不进页面内联载荷，页面叶值只因本轮新定理增长；版本锚点与目录树定理层计数同步。

**新增定理六条**（定理层 526→532，索引 526~531，全 `confidence: verified`）：手工复制只留事后字节差、证不了这一步跑过；同步要在写后重读两侧算指纹、不靠写前比对；同步脚本只复制已建成页、绝不在复制链路重建；副本目录缺失报错返回、不自动新建；写工具用 0/1/2 退出码当门、只读检查仍恒 0 写报告；新增同步脚本只推进 scripts/ 与注释分母，页面叶值只因新定理增长（75,211 个叶值，差异 0 处）；三项审计 0 error / 0 warning，`quality_audit.py` 仍 10 条 info。

第468轮：第三十七批 quality-audit，主题是「发布副本目录的额外文件只列名字不够：给 extras 逐件定性为 docs/ 同名影子还是无同名遗留」。第465轮让 `site_copy` 列出副本目录 `../dota2-kb-site/` 里除 `index.html` 外的额外文件（`build.py`、`template.html`），但只报名字与个数，读者看不出它们与仓库 `docs/` 下同名文件的关系，也看不出这些副本与源头差多少。本轮给 `check_page_freshness.py` 加 `classify_extra()` 与 `site_copy.extras_detail`：对每个额外文件做静态的文件系统判定——仓库 `docs/<同名>` 是普通文件时记 `kind: "docs-shadow"`，并附上自己的 `bytes` / `sha256`、源头件的 `docs_path` / `docs_bytes` / `docs_sha256` 与布尔值 `same_as_docs`（逐字节相同为 true、不同为 false）；`docs/` 无同名文件时记 `kind: "orphan"`，四个 docs 字段与 `same_as_docs` 一律 `null`（不写 false、不伪造读数）。不调用 git、不评价该不该删，`extras` 与 `extras_detail` 都只留在 `page_freshness_report.json`、不进页面内联载荷，`page_freshness` 的 `ok` 与退出码不变；`main()` 多打印一行分类分母（与 docs/ 同名几个、其中字节不同/相同几个、无同名几个）。实测两件额外文件都是 `docs-shadow` 且 `same_as_docs: false`（站点目录的 `build.py` 8,782 字节 vs `docs/build.py` 10,426 字节，`template.html` 127,364 vs 142,716，数字以报告为准），无同名 0 个。`quality_audit.py` 在既有 page_freshness 汇总 info 末尾追加「其中 N 个与 docs/ 同名（字节与 docs/ 不同 M 个、相同 K 个）、无同名 N 个」，只入 info 不升 warn（info 仍 10 条），counts 新增 `page_freshness_site_extras_shadow` 与 `page_freshness_site_extras_shadow_differs` 两键（24→26 键）。README 口径表 `check_page_freshness.py` 行、目录树该脚本描述行、「发布副本目录注意」段与收尾命令 cp 行注释同步。

**新增定理六条**（定理层 520→526，索引 520~525，全 `confidence: verified`）：额外文件先按 `docs/` 有无同名件定性为 docs-shadow 或 orphan；影子副本要报自己的字节指纹并比出与 `docs/` 同名件同或不同；无同名件记 orphan、docs 字段与 same_as_docs 留 null 不写 false；定名只是静态文件比对、不调用 git，措辞只声称磁盘事实；分类不把 extras 升成 warn、信号走 info 与两个 counts 键；加两个 counts 键后 info 条数仍 10 条、叶值分母再上移（75,156 个叶值，差异 0 处）；三项审计 0 error / 0 warning，`quality_audit.py` 仍 10 条 info。

第467轮：第三十六批 quality-audit，主题是「目录树顶层的目录行没人比对：把根层目录节点做成第六个分区」。第466轮把最上面三行 `README.md` / `index.json` / `backlog.json` 纳入顶层文件分区，但同处顶格的 `├── docs/`、`├── schema/`、`├── data/`、`└── scripts/` 四条目录节点行在结构层被文件正则的 `(?=\s|$)` 前瞻挡住，后缀白名单也不认，它们只是「没被读到」；四棵子树的 `_documented()` 只验证自己的节点行存在、往下读子行，既证不了节点行与磁盘目录一一对应，也证不了仓库根没有第五个目录。本轮给 `check_script_inventory.py` 新增第六个分区 `top_dirs`：`documented_top_dirs()` 只认行首顶格 `├──` / `└──` 后紧跟「名字/」且以空白或行尾收尾的行（`TOP_DIR_RE` 字符类首位限定 `[A-Za-z0-9_]`，点开头的名字读不进来），`actual_top_dirs()` 枚举仓库根实际的非点目录并跳过 `__pycache__`（隐藏目录 `.git` 与工具目录留在口径外），两侧双向差集；分区 dict 与其余五个同构，总 `ok` 由六段相与扩成七段相与。`quality_audit.py` 在 `_si_parts` 循环与顶层文件 info 之后再单列一条顶层目录 info，量词用「个」并写明「根目录非点目录」（info 9→10 条），未登记 / 幽灵各按既有形状逐条 warn，counts 新增 `top_dirs_inventory_undocumented` / `top_dirs_inventory_ghost` 两键（22→24 键）；`script_inventory_report.json` 的 counts 多四键（24→28 键）并报「顶层目录 登记 4 个 / 实际 4 个（未登记 0、幽灵 0）」。README 口径表 `check_script_inventory.py` 行、目录树该脚本描述行与收尾命令第一行注释同步补上顶层目录口径与量词说明。

**新增定理六条**（定理层 514→520，索引 514~519，全 `confidence: verified`）：顶格目录节点行被文件正则与四棵子树解析同时跳过、须另设读取函数；目录分区须双向声明隐藏目录与 `__pycache__` 工具目录不进口径；顶层解析以名字后的斜杠分界、两条正则各自在结构层写死边界；四棵子树只证各自子集、证不了根目录全集没有多余目录；第六个分区在报告加四键、审计加一条常驻 info 与两个 counts 键并再挪叶值分母（75,103 个叶值，差异 0 处）；目录分区量词用「个」而非「份」、分母句须写明根目录非点目录；三项审计 0 error / 0 warning，`quality_audit.py` 10 条 info。

第466轮：第三十五批 quality-audit，主题是「目录树最上面的三行没人比对：把根目录顶层文件做成第五个分区」。第461~463轮把双向比对按子树铺到 `scripts/`、`data/`、`docs/`、`schema/` 四棵，第464轮又要求每个文件行都有行尾注释，但 `README.md`、`index.json`、`backlog.json` 三行不落在任何以 `/` 结尾的节点下，四棵子树的 `_documented()` 都从节点行往下读、永远读不到它们：这三行只被注释扫描按文件名扫到，却从未与仓库根磁盘做过双向比对。本轮给 `check_script_inventory.py` 新增第五个分区 `top`：`documented_top()` 只认目录树块里行首顶格 `├──` / `└──` 行、以 `*.md` / `*.json` 结尾的名字（正则用 `(?=\s|$)` 收尾，`docs/` 这类目录行在结构层就不匹配；不做去字形处理，免得把子树孙行也读进来），磁盘侧用 `_actual_files(ROOT, ('.md', '.json'))` 枚举，点文件（如 `.gitignore`）明确留在口径外；分区 dict 与子树同构（section / parse_error / documented / actual / undocumented / ghost / ok），总 `ok` 由五段相与扩成六段相与。`quality_audit.py` 在 `_si_parts` 三元组循环外单列一条 info 报顶层分母（info 8→9 条），未登记 / 幽灵各按既有形状逐条 warn，counts 新增 `top_inventory_undocumented` / `top_inventory_ghost` 两键（20→22 键）；`script_inventory_report.json` 的 counts 多四键（20→24 键）并报「顶层文件 登记 3 份 / 实际 3 份（未登记 0、幽灵 0）」。README 口径表 `check_script_inventory.py` 行、目录树该脚本描述行与收尾命令第一行注释同步补上顶层口径。

**新增定理六条**（定理层 508→514，索引 508~513，全 `confidence: verified`）：顶层分区只能认顶格字形行、不做去字形处理；顶层分区须声明后缀白名单把工具点文件留在口径外；抽名正则以空白或行尾收尾，目录行在结构层不匹配；不落在任何子树的根文件仍属于目录树声称列出的清单；再加一个分区就多一条常驻 info、两个 counts 键并再挪叶值分母（75,042 个叶值，差异 0 处）；没有节点行的分区要单写读取函数、不要伪造 `top/` 套通用解析；三项审计 0 error / 0 warning，`quality_audit.py` 9 条 info。

第465轮：第三十四批 quality-audit，主题是「发布副本目录里的旧构建器没人看见：把 site_copy 的比对范围写成 extras 名单并写清警示」。第459轮起新鲜度检查按整文件 SHA256 比对仓库外 `../dota2-kb-site/index.html`，但比的一直只是这一个文件：同目录里还躺着旧 `build.py` 与旧 `template.html`（不在 git、不参与任何检查），谁要在部署目录里执行旧 `build.py`，就会用旧模板把刚同步好的发布副本覆盖掉。本轮给 `check_page_freshness.py` 的 `site_copy_report()` 加上 `dir` 与 `extras`：站点目录存在时枚举除 `index.html` 外的普通文件按名排序写入 `extras`（目录不存在则为空表），`main()` 在有额外文件时多打印一行分母；`quality_audit.py` 把个数写进 counts 新键 `page_freshness_site_extras`（19→20 键）并在 page_freshness 汇总 info 末尾带上名字（info 仍 8 条），已知且固定存在的额外文件只入 info 不升 warn，warn 仍留给副本落后与页面差异。实测 `extras` 为 `build.py`、`template.html` 两件，副本仍逐字节一致。README 口径表 `check_page_freshness.py` 行、目录树该脚本描述行、收尾命令 cp 行注释与「发布副本目录注意」一段同步补上警示：重建只用仓库里的 `python3 docs/build.py`，勿在部署目录执行旧构建器。

**新增定理六条**（定理层 502→508，索引 502~507，全 `confidence: verified`）：单文件字节比对只对那一个文件负责、同目录兄弟文件必须作为 extras 名单单独列出；不在 git 的旧构建器与模板是风险源不是交付物；已知额外文件只进 info 不升 warn；外部目录警示要写在收尾命令块与口径表里；多报一条计数就多一个 counts 键并带动叶值分母（74,982 个叶值，差异 0 处）；三项审计 0 error / 0 warning，`quality_audit.py` 仍 8 条 info。

第464轮：第三十三批 quality-audit，主题是「目录树的注释没人读：把文件行有没有注释、生成物写没写对脚本名纳入软检查」。前三批把四棵子树的文件名比对做全以后，检查器对 `#` 之后的注释整段视而不见：一行只写 `├── foo.json` 与写清职责的注释在报告里没有差别，第463轮也写明「只比文件名，注释与列对齐看不见」。本轮给 `scripts/check_script_inventory.py` 加第三个分区 `annotations`：扫同一个围栏块里每个文件行（先剥树线字形、按 `#` 拆成名字与注释、以 `/` 结尾的目录行跳过），注释段为空记 `uncommented`；data/ 子树里注释含「生成物」的行必须写出一个在 scripts/ 实际清单内可解析的 `*.py` / `*.sh` 脚本名，否则记 `generated_missing_script`（规则按 data/ 成员集合做作用域门，避免把 scripts/ 描述里提到的「生成物」误判）。报告新增 annotations 分区与 counts 四键（合计 20 键），总 `ok` 取五段相与；`quality_audit.py` 追加一条常驻 info 报文件行数 / 已注释 / 未注释 / 生成物 / 写明 / 缺（info 7→8 条、counts 17→19 键），未注释与缺脚本名逐条 warn、不判 error。实测第一次就抓到目录树顶行 `README.md` 漏写注释，补上说明后 45 个文件行全部带注释、6 条生成物全部写明脚本名。README 的 `check_script_inventory.py` 描述行、口径说明表（写明注释准不准、列对齐不判）与收尾命令首行注释同步改写。

**新增定理六条**（定理层 496→502，索引 496~501，全 `confidence: verified`）：文件行带非空注释才算登记完成；注释只有存在性与生成物脚本名两半可交给机器；生成物脚本名要在 scripts/ 实际清单里解析成成员；关键词规则要限定在它拥有的子树内，否则脚本描述行也会被误判；注释检查再加一条 info 与两个计数键、叶值分母再收敛一遍；注释检查不替代人工复核，边界要写进口径表。三项审计：`quality_audit.py` 0 error / 0 warning / 8 info，`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.192，发布副本已同轮复制，页面新鲜度差异 0 处（74,916 个叶值）。

第463轮：第三十二批 quality-audit，主题是「README 目录树 docs/ 与 schema/ 段同样只靠手写：把双向比对扩到四棵子树」。前两批把 scripts/ 与 data/ 接进 `scripts/check_script_inventory.py` 后，同一棵目录树里还并排着 docs/ 与 schema/：docs/ 实际有 5 个文件，目录树只列了 3 个（build.py、template.html、index.html），漏掉了点文件 `.nojekyll` 与说明 `docs/README.md`；schema/ 实际 1 个 json、目录树也列了。本轮把抽名扩到四棵树（scripts/ 认 `*.py` / `*.sh`、data/ 与 schema/ 认 `*.json` 并把连字符纳入字符类、docs/ 认 `*.html` / `*.py` / `*.md` 与点文件 `.nojekyll`），单子树比对抽成 `_partition()` 复用，报告保持原顶层键并新增 `docs`、`schema` 两个分区，`counts` 每棵树四键合计 16 键，总 `ok` 取四段相与；`quality_audit.py` 改为按分区循环，多两条常驻 info 分别报 docs/ 与 schema/ 分母（info 5→7 条、counts 13→17 键），未登记 / 幽灵与解析失败逐条 warn 不判 error。README 目录树 docs/ 段补上 `.nojekyll` 与 `README.md` 两行，脚本描述行、口径说明表与收尾命令首行同步改写。

**新增定理六条**（定理层 490→496，索引 490~495，全 `confidence: verified`）：点文件与含连字符的名字要先被抽名正则承认、磁盘后缀白名单与文档正则成对兼容，双向比对才不是口径差；多子树清单检查要逐子树报分母并取合取，单行合计会被读成整棵树通过；目录清单只管仓库内纳入版本管理的目录，仓库外的发布副本归字节新鲜度检查；目录树检查只比文件名，注释文字与列对齐落后看不见；每扩一棵子树就多一条 info 与四个计数键、页面叶值分母要再收敛一遍；目录树漏登记应补行而不是收窄检查器范围。三项审计：`quality_audit.py` 0 error / 0 warning / 7 info，`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.191，发布副本已同轮复制，页面新鲜度差异 0 处（74,860 个叶值）。

第462轮：第三十一批 quality-audit，主题是「README 目录树 data/ 段落后于目录：把同一套双向比对扩到 data/ 子树」。第461轮把 scripts/ 段接进检查器后，同一棵目录树里的 data/ 段仍只列 14 个数据文件，而 data/ 实际有 20 个 json——多出的 6 份全是脚本写出的生成报告（count_claim_report / leveling_budget_report / page_freshness_report / quality_report / script_inventory_report / skill_plan_audit）。本轮扩展 `scripts/check_script_inventory.py`：抽名与枚举逻辑抽成通用的 `_documented()` 与 `_actual_files()`，scripts/ 用 `*.py` / `*.sh`、data/ 用 `*.json`，两个子树各自双向比对，报告新增 `data` 分区（parse_error / documented / actual / undocumented / ghost / ok），总 `ok` 取两段相与，`counts` 加 `data_documented` / `data_actual` / `data_undocumented` / `data_ghost` 四键；磁盘侧只认普通文件与后缀，不判断源或产物。`quality_audit.py` 同步读 data 分区：多一条常驻 info 报 data/ 的登记数与实际数分母，未登记 / 幽灵逐条 warn，`counts` 再加 `data_inventory_undocumented` 与 `data_inventory_ghost` 两键（info 4→5 条、counts 11→13 键）。README 的 data/ 段补齐 6 行生成物标注（写明生成脚本、以报告为准、不抄任何会变的数字），口径说明表与收尾命令首行同步改写。

**新增定理六条**（定理层 484→490，索引 484~489，全 `confidence: verified`）：生成报告漏登与源文件漏登同样是「未登记」；只覆盖一个子树的目录检查必须声明未覆盖哪一格；生成报告写进目录树要标成生成物而非源文件；磁盘侧枚举只认普通文件与后缀、不做源/产物分类；给检查器加第二个子树再次改变报告长度与页面叶值分母；目录检查必须排在重建页面之前、否则新报告读成滞后。三项审计：`quality_audit.py` 0 error / 0 warning / 5 info，`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.191，发布副本已同轮复制，页面新鲜度差异 0 处（74,795 个叶值）。

第461轮：第三十批 quality-audit，主题是「README 的脚本清单落后于 scripts/ 目录：把清单纳入软检查」。第460轮记下的待办是「README 目录树只列 4 支脚本、scripts/ 实际已有 16 支」。本轮新增只读软检查 `scripts/check_script_inventory.py`：只解析 README「## 目录结构」那一块围栏代码里的 `scripts/` 子树，与 `scripts/` 下 `*.py` / `*.sh` 普通文件双向比对（忽略 `__pycache__`），报告「未登记」与「幽灵条目」，解析失败写 `parse_error` 而不是返回空清单；`--write-report` 写 `data/script_inventory_report.json`，恒 exit 0。`scripts/quality_audit.py` 末尾接入该检查：通过时添一条常驻 info 并报登记数与实际数两个分母，未登记 / 幽灵逐条 warn、不判 error，`counts` 新增 `script_inventory_undocumented` 与 `script_inventory_ghost` 两键。同时把 README 目录树的 `scripts/` 段补全为 16 支（每支一句职责），口径说明表加 `check_script_inventory.py` 一行，收尾命令把 `check_script_inventory.py --write-report` 放到第一步（它只读 README 与目录）。

**新增定理六条**（定理层 478→484，索引 478~483，全 `confidence: verified`）：清单只在有检查器读它时才是契约；文档 vs 目录必须双向比对并报分母；清单检查只认目录树那一块、不能全文搜文件名；实际集合只收脚本后缀的普通文件、忽略 `__pycache__`；解析失败要报 warn、不能当空清单通过；新增会进内联报告的检查改变了叶值分母，收尾必须重跑到不动点。三项审计：`quality_audit.py` 0 error / 0 warning / 4 info，`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.189，发布副本已同轮复制，页面新鲜度差异 0 处（74,738 个叶值）。

第460轮：第二十九批 quality-audit，主题是「把散在轮次记录里的审计口径收拢成一节」。`scripts/` 下已有五支只读检查脚本（主审计 + 两支进审计输出的软检查 + 两支加点审查），但它们的触发方式、退出码、报告路径与先后顺序此前只散落在每轮的 README 记录里——按时间倒序、先例后改，新人或 LLM 要拼出「该跑哪些、按什么顺序、看哪份报告」只能通读几百轮。本轮在 README 的「静态站」与「版本与状态」之间新增「质量审计与软检查（口径说明）」一节：一张表列清五支脚本各自查什么、报告落哪份、退出码是什么；一段固定命令列出收尾顺序，并点明顺序陷阱——`quality_audit.py` 的 `page_freshness` 读的是磁盘上已有的 `quality_report.json`（与页面内联同一份），改了报告必须重建页再回归一次，直到差异为 0 且两次报告一致。

**口径说明不自称数字**：这一节只写「查什么、落哪里、怎么退出、按什么顺序」，凡会随每轮变化的计数（info 数、主张数、叶值数、副本字节数与 sha256）一律指向对应报告文件，不手抄第二份——手抄的数字不由任何脚本重写，下一次结构一改就静默过期（第458轮 `index.meta.quality` 的「1 info」就是这么过期的）。同时注明 `data/` 下带 `_report` / `_audit` 后缀的 JSON 都是生成物、不要手改。

**新增定理六条**（定理层 472→478，索引 472~477，全 `confidence: verified`）：口径散在按时间倒序的轮次记录里不是可读契约，要有一节按现行脚本写；runbook 不写顺序就会得到假差异；说明里要引用生成物报告而不是手抄它的数字；恒 exit 0 的软检查必须写明谁触发、结果落哪、怎么被读到；README 的脚本清单靠复制会落后于 `scripts/` 目录；runbook 的命令清单本身要能原样跑出说明声称的终态。三项审计：`quality_audit.py` 0 error / 0 warning / 3 info，`audit_skill_plans.py` 0 error / 0 warning / 数据缺口 3 条，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.188，发布副本已同轮复制，页面新鲜度差异 0 处（74,687 个叶值）。

第459轮：第二十八批 quality-audit，主题是「发布副本会悄悄落后：把仓库外的站点副本纳入新鲜度检查」。第458轮让检查器盯住了仓库里的 `docs/index.html`，但站点对外提供的其实是仓库外的发布副本 `../dota2-kb-site/index.html`——它不在 git 里，每轮收尾靠一条手写 `cp` 命令同步，忘复制不会报错，审计照常绿，只有部署机上打开的页面停在上一版。本轮把 `scripts/check_page_freshness.py` 扩了一步：新增 `site_copy` 字段（只写相对路径 `../dota2-kb-site/index.html`，不写本机绝对路径），存在时按整文件 SHA256 把副本与仓库页逐字节比对，报告 `present / same / repo_sha256 / site_sha256 / repo_bytes / site_bytes`；三态为 absent（未见）／same（逐字节一致）／stale（落后），`--write-report` 一并写进 `data/page_freshness_report.json`。当前副本与仓库页逐字节一致（字节数与 sha256 以报告为准，不在说明里手抄第二份）；无副本的机器上记「未见」而不是假装通过。

**为什么两份产物两种判据**：仓库页比对的是「解码后的载荷 vs 现源载荷」，只忽略 `meta/generated_at`，因为紧凑 JSON 转义与必变的时间戳会让原文逐字比冤枉；发布副本比对的是「整文件字节是否就是仓库这一页」，不解析 JSON、不忽略任何字段——慢一次构建的副本连 generated_at 都不同，正因为旧它才连时间戳都旧，若也套忽略清单就会被判成一致。`scripts/quality_audit.py` 末尾 page_freshness 段把三态写进同一条汇总 info（一致给字节数、落后写「仓库 N 字节 vs 副本 M 字节」、未见写「未见（未比对）」），副本落后时逐条 warn、不记 error、不改退出码（仓库外状态是环境事实，换台机器就没有这个同级目录），`report.counts` 新增 `page_freshness_site_copy_same` 一项（true／false／null 对应一致／落后／未见）；审计仍 0 error / 0 warning / 3 info。

**新增定理六条**（定理层 466→472，索引 466~471，全 `confidence: verified`）：仓库页比载荷、发布副本比字节，两种判据不能互换；仓库外目录不归 git 管，副本状态只能落 info/warn 不判 error；副本读不到要写成「未见」第三态而不能沉默算通过；仓库外同步要在仓库内报告里留下相对路径与字节指纹；手工 `cp` 只有被检查器读才从口头约定变成契约；慢一轮的副本时间戳也不同，所以字节比不忽略任何字段。三项审计：`quality_audit.py` 0 error / 0 warning / 3 info，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.187，发布副本已同轮复制，页面新鲜度差异 0 处（74,639 个叶值）。

第458轮：第二十七批 quality-audit，主题是「构建产物会过期：把页面新鲜度接进质量审计」。`docs/index.html` 是 `docs/build.py` 在构建那一刻把 data/ 的十余个 JSON、`index.json` 的 meta 与 `quality_report.json` 内联成的单文件快照——源改了不重建，页面上留着的就是上一版版本号、上一版条数与上一份质量条，HTML 照常打开、控制台不报任何错。本轮把这件事做成可判定的软检查：`docs/build.py` 抽出 `build_payload()`（只返回载荷 dict，`main()` 只做序列化、写盘与打印；抽出前后重建页逐叶一致，仅 generated_at 变）；新增 `scripts/check_page_freshness.py`，按路径 import 同一个 `build_payload()`（不抄第二份载荷结构）取「现源载荷」，从已提交的 `docs/index.html` 里用 `JSONDecoder().raw_decode` 解出内联 DATA，逐叶比对，只忽略 `meta/generated_at` 这一个必然是当下的路径——当前 19 个顶层键、74,590 个叶值、0 差异，`--write-report` 写 `data/page_freshness_report.json`。`scripts/quality_audit.py` 末尾 import 同一实现，报告恒增一条 page_freshness 汇总 info（版本 0.9.186、一致=是、差异 0 处），有差异逐条升 warn（不记 error、不改退出码），`report.counts` 新增 `page_freshness_diffs` 与 `page_freshness_leaves` 两项；审计结果因此从 0 error / 0 warning / 2 info 变为 0 error / 0 warning / 3 info。

**四条规矩**：①只 import 不抄结构——载荷拼装只在 `build_payload()` 一处，`build.py` 增删顶层键时检查器自动跟上；②只忽略 generated_at 一项，并把分母写进汇总行——顶层键数与叶值数（74,590）让「全部相等」与「拿空对象比了一遍」分得开；③检查读的是磁盘上上一份 `quality_report.json`（与页面内联同一份），本轮新报告在检查之后才写盘，所以每轮收尾固定为「写报告 → 重建页 → 复制发布副本 → 再跑一次审计确认差异 0」；④页面载荷先 JSON 解码再逐叶比对——紧凑格式里的 `<\/` 与 U+2028 转义是合法 JSON，按原文逐字比会冤枉页面，缺键（missing-in-page）、多键（extra-in-page）、长度、类型四种差异分开记。

**顺带修一处静默过期**：`index.json` 的 `meta.quality` 手抄着「0 error / 0 warning / 1 info」，自第456轮写死后两轮未变（457 报告已是 2 info，本轮为 3 info）；该字段不由任何脚本重写，也不在计数软检查的扫描范围（`collect_sources` 只取 index 的 `modules[].note` 与 `version_scope` 两段，且「N error / N warning / N info」不是「N 条 X」形状、没有单一数组可对）。改为只留指针：`meta.quality` 只写「由 scripts/quality_audit.py 生成；计数与明细以该文件为准」，数只信 `data/quality_report.json` 本身；页面质量条本来读 `DATA.quality` 而非 `meta.quality`，模板无需改动。

**新增定理六条**（定理层 460→466，索引 460~465，全 `confidence: verified`）：页面是构建那一刻的快照，源改了不重建不报错；新鲜度比对只忽略构建时间戳并报叶值分母；新鲜度检查 import 同一 `build_payload()` 不抄载荷结构；新鲜度检查在审计写新报告之前读旧报告，所以审后必须再重建一次页；手写的生成物摘要会静默过期；页面载荷要 JSON 解码后再比对。三项审计：`quality_audit.py` 0 error / 0 warning / 3 info，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口，`check_leveling_budget.py` 121 strict 0 error 1 变体；页面重建为 0.9.186。

第457轮：第二十六批 quality-audit，主题是「把软检查接进质量审计」。上一轮结尾留下的下一步「接进 quality_audit.py 输出」本轮落地：`scripts/check_count_claims.py` 抽出 `build_report()`（只算不打印不写盘），`scripts/quality_audit.py` 末尾把 scripts 目录加入 sys.path 后直接 import 并调用同一份实现，不复制任何正则；报告恒增一条常驻 info，把分母与去向写全——202 处主张 → 127 相等／75 带时刻／0 活口径／0 推不出（引文跳过 105、增量跳过 92、操作词跳过 40、name 6；按来源：tactics 46、inference 25、index 59、readme 65、matchups 6、items 1）。审计结果因此从 0 error / 0 warning / 1 info 变为 0 error / 0 warning / 2 info（第二条 info 即 count_claims 汇总行），`data/quality_report.json` 的 `counts` 新增 `count_claims`、`count_claims_untagged`、`count_claims_unresolved` 三键；页面模板原本就渲染 `infos`，质量条随报告自动显示 2 info。

**接入的四条规矩**：①只 import 不抄正则——两份字符串今天相同，改一次口径就会静默漂移，`build_report()` 是两个入口共用的唯一实现；②会通过的检查也占一行——info 长度就是 info_count，接通一条恒输出检查就从 1 变 2，写「0/0/1」的旧轮次块只能保持原样（是当时的快照），本轮文字一律用实测的 2 info；③异常升 warn 不升 err——UNTAGGED 与 UNRESOLVED 逐条写成 warn 并带上下文前 80 字，不改退出码（quality_audit 只按 ERRORS 返回），判错权留给有结构证据的硬检查；当前两项均为 0；④通过也要报分母——只写「count_claims 通过」分不清「全相等」与「正则坏了、一处没扫到」，所以汇总行带总数、四类去向、三档跳过数与六源分布。

**新增一族数据缺口**：软检查新增「N 条数据缺口」→ `data/skill_plan_audit.json` 的 `data_gaps` 数组（现行 3，固定主人 data_gaps，不经板块名回溯），README 与 index 认到 22 处全部相等，主张 180→202（OK 105→127，index 49→59、readme 53→65）。上一轮提到的「断言类计数」本轮明确不扫：「审计器新增 12 条断言」既是增量（由 DELTA 词拦下），quality_audit 里也没有一份叫断言的数组可数，没有清单的计数留在散文里只作历史记录。

**新增定理六条**（454→460，索引 454~459，全 `confidence: verified`）：软检查不进审计报告等于没人看；会通过的检查也占一行；审计器 import 软检查而非复制正则；软检查异常记 warn 不记 err；有清单计数的数据缺口可扫而断言数不扫；通过的检查必须报分母。三项审计：`quality_audit.py` 0 error / 0 warning / 2 info，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口，`check_leveling_budget.py` 121 strict 0 error 1 变体。

第456轮：第二十五批 quality-audit，主题是「清单名之外的全局计数」，把 454 起只认六种清单名（checks／principles／branches／combos／objectives／timings）的软检查，扩到六族「名词即主人」的计数：定理与推理（inferences，现行 454）、公理与底层机制（rules，现行 65）、对位与克制（matchups，现行 555）、装备（items，现行 112）、通用模板（builds，现行 21）、英雄专属（hero_builds，现行 127）；数据源同时加入 matchups 的 `meta.mechanism_note` 与 items 的 `meta.source_note`。主张从 127 处增到 180 处（tactics 46、inference 25、index 49、readme 53、matchups 6、items 1）；终跑 105 相等／75 带时刻／0 活口径／0 推不出（引文跳过 105、增量跳过 92、操作词跳过 40、name 字段 6 处全相等）。455 留下的唯一推不出（第432轮那句 checks 计数）本轮在正文里补了板块名 support_vision，块内归属不再靠猜。

**四条新口径**：①名词定主人——定理／公理／对位／装备／模板／专属各自只对应一份清单，直接记 FIXED_OWNER，不经板块名回溯，扩扫新增的 53 处没有一处推不出；②操作词可以挂在数字后面（「N 条 counter 理由改写为…」「同步…N 条对位理由」），前缀 10 字与后缀 16 字一起查，命中算操作词跳过（40 处；不筛会被当历史快照混进报告）；③括号里的加号本身就是增量（「+N 条定理」），没有中文动词可认，数字前一个字符是 +／＋ 即跳过（增量跳过 6→92）；④轮次头认中文数字（「第一百八十一轮」＝第181轮），mechanism_note 的 32 段里 16 段用中文数字，只认阿拉伯数字会让它们继承不到日期。

**抓到的真问题**：扩扫报出的第一处活口径是 README 目录树的定理层条数（写着 448）——正是本轮自己刚把定理层 448→454 却没改的那一行（旧词表里没有「条可回溯推导」）；改回 454 后归零。报告 `data/count_claim_report.json` 新增 `skipped_op` 键，`actual` 加入六族现行数。

**明确不扫的一族**：「N 个英雄／N 名英雄」在库里是子集、改动面与阵容人数（14 个只有 4 条边、改的是 3 个英雄的情境位、每套 3 名英雄、2~5 个英雄单位），不是人口，扫了会全是假阳性；人口只在「127 个英雄；」这类总述句里人工确认。

第455轮：第二十四批 quality-audit，主题是「检查器自己的口径」，把 454 轮的计数软检查从 tactics／inference 扩到 README 与 index，并在扩扫中修掉三处判定漏洞。

**扩到哪里、扫出什么**：`scripts/check_count_claims.py` 新增读取 `README.md`、`index.json` 的 `modules[].note` 与 `version_scope.mechanism／note`，主张从 73 处增到 127 处（tactics 46、inference 25、index 27、readme 29）；终跑 86 相等／41 带时刻／0 活口径／1 推不出（引文跳过 83、增量跳过 6、name 字段 6 处全相等）。报告 `data/count_claim_report.json` 新增 `skipped_delta`、`claims_by_source`、`name_claims` 三键。

**三处判定漏洞**：①增量词与数字之间可以隔空格（「新增 8 条 checks」×4、「补 2 条 timings」「补 2 条 objectives」），单字符否定后行断言看不见，改为找到主张后回看 10 字，6 处全跳过（tactics＋inference 的主张数 73→71 就是这么来的）；②200 字时刻窗口在长段里不够，第441／440轮段后半的「11 条 checks」「15 条 checks」在只有窗口规则的初版里被报成活口径，且轮次记录是「块」不是「段」——粗体续段沿用块首轮次日期，块边界只认「第 NNN 轮」（「第四批归属体检」这种批次名不能开新块）；③name 字段单独判，只认 name 自己写着的「第 NNN 轮」或「当时」，「第X批」不算时刻。归属回溯放宽到 400 字并跳过对不上 kind 的板块名（4 处推不出剩 1 处：第432轮句，块内两个候选，不猜）；裸计数绝不按值反查（`laning.checks` 恰为 12 会误认）。

**三个可复用条目**：①「0 活口径」只在读过的文件里成立，报告必须带每源命中数；②时间限定是块的属性，块边界正则应比判时刻的正则更严；③按值反查只能作带范围词的兜底，裸计数与现行数偶然相等不是归属证据。

第454轮：第二十三批 quality-audit，主题是「计数是快照、快照会过期」，把 453 轮结尾提议的软检查落地为 `scripts/check_count_claims.py`，并修掉它抓出的 11 处。

**软检查的七条口径**：事实来源是 tactics 各板块数组长度与 inference 条数；认两种语序（「13 条 checks」与「checks 30 条」）；「判定类 checks」= 数组长 − 自指条（teamfight 1、support_vision 1）；引文「…」里的计数跳过；「补 N 条」是增量不是总数，跳过；失配按「该处往前 200 字内有无第 NNN 轮 / 第 X 批」分 SNAPSHOT 与 UNTAGGED，但「第 NNN 轮起」不算时刻；板块 note 与各条先用路径所属板块，推断类条目用前文 160 字的板块名、后文 40 字、或整串唯一板块名，推不出记 UNRESOLVED 不猜。首跑 69 处主张：43 相等、19 带时刻、7 处活口径、3 处推不出归属（后由推断补上）；终跑 73 处：53 相等、20 带时刻、0 活口径、0 推不出。

**修了哪些**：两个板块 note 的头句停在现行数——`laning.note`「另有 10 条 checks」对 12、`teamfight.note`「另有 11 条 checks」对 14，两处都是第423轮改的数，之后三次扩容没跟；`laning.note` 更严重：第423轮从 8 改成 10 时只换数字、后面列的 8 个名字没补，一句「10 条 checks」后面只站 8 项，本轮改成「8 项为第348轮原列＋第423／437／441 轮后补 4 条，现行 12 条以数组为准」。两处自指计数的 name 字段是 453 轮改 note 时漏掉的第二份拷贝（`teamfight.checks[13].name` 仍是「13 条 checks」、`support_vision.checks[15].name` 仍是「15 条 checks」），本轮改成「13／15 条判定类 checks」并加「第 14／16 条为本条自身」；`teamfight.checks[12].name` 的「teamfight 12 条」补上「·第438轮：当时」。`teamfight.checks[11].note` 里藏着「本板块 checks 现为 13 条」（第439轮修正段），改「第439轮时为 13 条判定类」；三条审计 note 首句（`laning.checks[11]`／`teamfight.checks[13]`／`decisions.checks[25]`）与 `decisions.checks[23].note` 的「这一批」补「第437／438／436／433轮：」前缀，让历史快照自带时刻。

**三个可复用条目**：①板块头是 note 里唯一不带轮次的句子，读的人默认把它当现值；②「第 N 轮起」是起点不是时刻，按轮次筛快照的正则必须排除「起」——第一版脚本正是被它骗过，把两条板块头判成了 SNAPSHOT；③「补 2 条 timings」是增量不是总数，第一版报出 4 处假阳性，加 `(?<![第补加增减删])` 后归零。定理层 436→442（6 条：板块头计数是活口径／改数不补名／name 是第二份拷贝／「起」不是时刻／增量不是总数／两种语序），页面 0.9.182。

第453轮：第二十二批 quality-audit，主题是「一张表两端各来自一套清单」，顺手抓出自指计数与伪消歧两类新错。

**第三种指针形态**：451 与 452 两轮治的都是「一个指针指向两套清单」，本轮找到第三种——同一句里两个号分属两套清单。样本是 teamfight 第 14 条那张「5 条 principles × 13 条 checks」的对照表，左端 5 个号取自 principles、右端 7 个号取自 checks，两端都按「第 N 条」计数，而且可以完全同号（第 1 条对第 1 条、第 5 条对第 5 条，5 对里占 2 对）。读者把整句读完也只能靠括注里的中文猜左右——152 轮的「名词定名」在这里失效，因为句子里两个号都贴了名词，只是贴的是中文内容、不是清单名。

**报名字的单位是连续段**：若逐号报，「第 1 条对第 1 条＋第 4 条＋第 6 条」会变成三串重复前缀，两端的同号反而更难对上。口径定为：同段内用「＋第 N 条」承前，跨段必重报，判据是这一段里的号是否都取自同一张清单。5+7 个号因此只需 6 次报名字。验收也照旧用机器判据：把插入的 .checks／.principles／objectives 抹掉、再切掉第453轮段落，与上一版逐字段比对，残差只剩 4 处计数改词与 1 处日期。

**自指计数永远少一**：审计条数自己所在的清单时，写下那一刻是对的，条目自身被追加后当场变假——teamfight.checks 13 对 14、support_vision.checks 15 对 16，两处都发生在这条记录自己入场的那一轮。这类错最阴：它不含「第 N 条」的形状，452 轮把 441 处条号逐条判过，两个错数一个都没抓到。改法不是重数，而是补范围词（「13 条判定类 + 本条索引」）。

**「本文件」不是消歧词**：tactics.json 并排七个板块，objectives 28 条与 timings 23 条都有第 17／18／19 条，所以「本文件第 17 条」并没有把候选收敛到一个，只是把大集合换成小集合；它比裸号更糟，因为读者会以为已经指清楚而不再追问。文件里 3 处「本文件」有 2 处属此类，已改成 objectives 第 N 条。

落地：带名引用 303→367（+64）、裸号 128→74、悬空 37→2（余 2 处均为引文，按 452 口径不动）；`teamfight` 第 14 条 note 908→1,640 字、`support_vision` 第 16 条 1,009→1,459、`objectives` 第 27 条 993→1,347、`laning` 第 5 条 326→478；条目数全部不变（objectives 28、timings 23、decisions.checks 30、branches 18、teamfight.checks 14、support_vision 14+16、laning.checks 12、combos 45）。定理层 430→436（6 条：两端各报名字／自指计数差一／文件名不是作用域／一条内两种记法只有一种可判／报名字按连续段／计数是快照），页面 0.9.181。

第452轮：第二十一批 quality-audit，主题是「指针逐条判目的地」，把上一轮量化的 41 处悬案判完并改写。

**先说口径，再说结论**：范围取 tactics 与 inference 两文件，正则应含斜杠复合写法（第 15／17 条、第 10／11／23／24／30 条）。实测 59 处 decisions 引用，47 处落在 1~18 的歧义带，覆盖 20 个不同编号；被引最多的是第 12 条买活三件套（17 次，占 29%），其次第 30 条与第 7 条各 4 次。上一轮报的 53 处是 tactics 单文件、且单号正则，漏掉的正是斜杠复合那几处——越把同一件事摊在多个条号上的地方，越不会用单号写法。

**判定不靠读起来像，靠引用者自己贴的名词**：带状态名的判 branches（顺风／买活已用／对方刚拿盾／停团分支／越塔计价／的 reason／各抄了一遍），带算式、数值、账、格、表、判据词的判 checks。规则成立的理由是两套清单的条目名词性不同：branches 的 18 个 state 全是状态短语，checks 的 30 个 name 全是判据句，复述时必然抄一个，号数只是位置。结果 checks 46 处、branches 11 处，零处判不出、零处 pending。最有说服力的一对是买活：第 12 条（算式）与第 18 条（己方买活已用）同一条账在两套清单里各有一个身份——歧义就长在这里。

**引文不是指针**：改完 53 处后全库仍剩 2 处裸写，都是引文——一处记 438 轮那句「第 15 与第 17 条各抄了一遍」，一处把「decisions 第 15 条」当歧义例子写进定理。补上小节名会把「当时错在哪」一起删掉，修正段随之失去对照物，所以显式跳过并在日志里单列。

**验收是一条机器判据**：本轮全是纯插入，把插入的 .checks／.branches 抹掉后与上一版逐字段比对，差异 0 处（59 处里 4 处原本已带小节名未动、2 处引文跳过），证明没改字、没吃标点、没换掉任何一个数。

落地：53 处裸写改写，`decisions.note` 8,643→9,181→10,553 字（写入测量口径、判定规则、目的地分布、验收方式与两条硬规矩），定理层 424→430（6 条：指针由名词定名／判据层吸收全部数字引用／引文不是指针／斜杠复合是单号正则盲区／补小节名 10 字节换一类错／纯插入可用还原比对验收），页面 0.9.180。

第451轮：这一批接上一轮把「一列只能有一个主人」从六格表推广到全库的条号引用，病型是「地址与身份分离」。matchups 仍 555，inference 418→424，tactics `decisions.checks` 仍 30 条、`branches` 仍 18 条（两处指针改小节名）、`objectives` 仍 28、`timings` 仍 23、`teamfight.checks` 仍 14（第 13 条由 1,009 字改到 1,245 字）、`draft.combos` 仍 45、`laning.checks` 仍 12、`support_vision` 仍 14+16，rules 仍 65 条（未动）。

`tactics.decisions` 一个板块里并排两套从 1 数起的清单：checks 30 条、branches 18 条。于是「decisions 第 N 条」在 N≤18 时有两个合法目的地，而读者手里没有任何依据在两者之间选。机械扫描全库条号引用 174 处、越界 0，但指向 decisions 的 53 处里有 41 处落在歧义带；174 处里只有 4 处写了小节名（checks 两处、branches 一处、principles 一处）。

**这条指针错得时对时错**：复查 438 轮那句「第 15／17 条各抄了一遍 50% 减伤与 180 血/秒」——checks 第 15 条（治疗增强）里 50% 与 180 各 0 次，checks 第 17 条（两路被推）各 1 次，branches 第 15 条（己方无兵线但想拆塔）两数齐全，branches 第 17 条（对方幻象磨塔）只有 180、50% 那半换成了 40%／10%／2.5% 的倍率。四条候选里只有一条同时满足「两数齐全」，原句那个复数主语在任何读法下都不成立，真正的目的地是 branches。抽查「第 15 条」会得出「格式没问题」，抽查「第 17 条」会得出「抄数确认」，两个结论都建立在错的目的地上——歧义的危险不在错，而在错得时对时错，让抽样验证失效。

**零越界不等于指针都对**：越界是「指到了不存在的行」，脚本一行就能全抓、出错即崩；歧义是「指到了两行里的一行」，脚本抓不到、出错时句子照样通顺。所以体检要报两个数：越界 x/总数、歧义 y/该板块引用数，只报越界的体检当作没做。另一条是**序号会随插入漂移**：checks 在 433~450 这十八轮里从 28 长到 30，两次中部插入让其后条目的号整体后移一位，而跨轮写下的引用不会跟着动；追加在尾部只能减缓漂移，真正消除的做法是别用号。

落地：定理层 `creep-permission-is-a-boolean-and-its-numbers-belong-to-the-rules-layer` 的「decisions 第 15／17 条」补成 `decisions.branches` 并改成分条实测；`teamfight` 第 13 条的动作层清单同步改；`decisions.note` 追加本轮段并写入格式约定——引用一律带小节名（decisions.checks／decisions.branches／objectives／timings），裸号引用视为未完成品，存量按「待判 + 可能的两个小节」标记，不在一轮里为 41 处歧义重写 41 段正文。定理层 418→424。

6 条新定理：一份文件两套序号会让 N≤18 的每个「第 N 条」都有两个目的地；歧义指针错得时对时错，一条读法对上不能证明格式合格；判某条「抄了某个数」之前先在那条里把那个字面数出来；越界扫描只覆盖掉出末尾的那一类指针；序号引用在每一次「上面插一条」时集体后移一位；写一次格式约定比逐条修 41 处便宜。审计 0 error / 0 warning / 1 info，页面 0.9.179。

第450轮：这一批接上一轮收敛出来的两条待办（`backlog.meta.next` 方向①⑰），病型是「同一张表只登记了一半的房客」。matchups 仍 555，inference 412→418，tactics `objectives` 仍 28 条（第 7 条由 156 字扩到 1,041 字）、`decisions.checks` 仍 30 条（第 30 条由 1,316 字扩到 1,760 字，表从两行变四行）、`timings` 仍 23、`teamfight.checks` 仍 14、`draft.combos` 仍 45、`laning.checks` 仍 12、`support_vision` 仍 14+16，rules 仍 65 条（未动）。

上一轮把六格表建在两塔上，并给每一列指定了主人，但只登记了两行。兵营的数字其实一直躺在 `rules` 的 `detail` 里——近战兵营 2200 血、15 甲，远程兵营 1300 血、9 甲——却没有任何条目把它算成有效生命或门槛，结果是 `objectives` 第 7 条成了 28 条里最短的一条（156 字），连血量护甲都没进应用层。这一轮把三列口径原封不动搬到兵营上。

**加两行只需要换一个护甲系数**：第一列 = 血量 ÷ 系数（15 甲 0.5263、9 甲 0.6494），得近战 4180、远程 2002；第二列 = 1800 ÷ 系数，得 3420 与 2772；第三列恒为第二列 × 4，得 13680 与 11088。三列口径一字未改，说明上一轮那条「门槛式子里没有塔血」不只是对塔成立，而是对建筑这一类成立——落地门槛 180／450／1800／7200 四座建筑通用。

**门槛排序只认护甲**：把四座建筑在 1.0 档的面板门槛并排——一塔（12 甲）310、二塔（16 甲）353、近战兵营（15 甲）342、远程兵营（9 甲）277。远程兵营只有 1300 血，门槛却是全库最低的一座；近战兵营血量远高于一塔，门槛 342 反而比一塔高、比二塔低。四个数与各自血量完全不构成单调关系，这正是「式子里没有血量项」给出的预言，而不是巧合。

**有效生命之比不是血量之比**：近战／远程 4180 ÷ 2002 = 2.09，而 2200 ÷ 1300 = 1.69，差的 0.4 全部来自那 6 点护甲。以 3096 的一塔为尺，近战兵营是 1.35 座塔、远程兵营只有 0.65 座塔，所以「上高先点哪座」在血量层是 1.69 倍差距，在真正要磨的秒数层接近 2.1 倍。

**兵营的背门保护是基地级开关**：判定分区由 `building-gating` 给定——基地建筑由遗迹统一控制、半径 4000、同生同灭，而 T2 各自 900、T1 永久无保护。兵营属基地建筑，所以它的保护状态不由「兵营周围有没有兵」决定，而由「遗迹 4000 内有没有敌方线上小兵」决定：拆兵营不要求兵线贴到兵营跟前，三路里只推得进一路，两座兵营与两座四级塔就同时变成可打。执行上这是便宜的，分推的兵线成本因此被低估过。

**三笔外来的账要划出去**：反补线近战 220、远程 130 属 10% 口径，与 `deny-rules` 把小兵、召唤物、兵营并列写成的 50% 口径（1100／650）冲突，未判定，归 `laning` 第 10 条并标 pending；每座尚存兵营给两座 T4 各 +4 护甲（六座全在 +24）归 `objectives` 第 13 条；判定圈 4000 与每倒一座二塔 +900 归 `decisions` 第 9 条与 `teamfight` 第 11 条。本轮只补自己那一格，不重抄别人的数。

落地：`objectives` 第 7 条 156→1,041 字，首次把兵营的两型血量护甲、有效生命、三档门槛写全，并显式写明三笔账的归属；`decisions` 第 30 条把六格表扩成四行表，加三条读法（门槛只认护甲、有效生命比不等于血量比、落地门槛四建筑通用）与两列归属；`decisions.note` 追加本轮段。定理层 412→418。

6 条新定理：表加行只需换一个护甲系数；护甲一差有效生命之比就与血量之比分家；兵营的背门保护属遗迹不属兵营；把建筑与出兵单位写进同一个百分比会藏一处冲突；拆一座兵营同时付两笔款（永久兵线 + T4 护甲 −4/座）；表要先定列主再按需加行。审计 0 error / 0 warning / 1 info，页面 0.9.178。

第449轮：这一批接上一批的两个待办，病型是「有数无主」。matchups 仍 555，inference 406→412，tactics `decisions.checks` 仍 30 条（第 30 条由 679 字扩到 1,316 字并补六格表），`objectives` 仍 28、`timings` 仍 23、`teamfight.checks` 仍 14、`draft.combos` 仍 45、`laning.checks` 仍 12，rules 仍 65 条（未动）。

按上一轮 `meta.next` 的①②做第十八批：先把 3096／4900／3528／12384／14112 在战术层的出现位置全数了一遍——3096 七处、4900 十一处、3528 与 14112 各四处，散在 objectives 第 14／16 条与 decisions 第 10／11／23／24／30 条。散落不是错，错的是没有一处写「这格归谁」，于是某轮只改其中三处，剩下四处就变成互相矛盾的旧值。

**门槛式子里没有「塔血」这一项**：门槛只由四项决定——自愈 180/秒、背门 50%、单位档位 1.0／0.4／0.1／0.025、护甲系数，没有任何一项含建筑血量。所以落地门槛 = 180 ÷ 倍率，一塔二塔共用同一组 180／450／1800／7200。同为 40% 档，一塔面板 774、二塔面板 882，差 14%，恰是两台护甲系数之比 0.5814 ÷ 0.5102。血量只在另一个问题里出现：拆完要多久，那是有效生命 = 塔血 ÷ 系数（3096 与 4900）。门槛回答「压不压得住回血」，有效生命回答「多久」——两个问题不能用一个数回答。

**幻象门槛随护甲走、不随血量走**：幻象门槛 = 180 ÷ (0.1 × 系数) = 1800 ÷ 系数，那个 1800 来自 180 ÷ 0.1，不是任何一座塔的血量。一塔恰好 1800 血，于是幻象门槛与有效生命同为 3096，看起来像恒等式；二塔 2500 血、16 甲，幻象门槛 3528，有效生命 4900，两者差 39%，正好等于 1800 ÷ 2500。所谓「幻象门槛 = 有效生命」只在一座 1800 血的建筑上成立，等价物是一座虚构的 1800 血塔——上一批把 3096 的双重身份记成「巧合」，这一批才说清巧合的确切来源。

**召唤物门槛恒为幻象门槛的 4 倍**：召唤物按 2.5%、幻象按 10%，两个折扣系数之比是 4，180 与护甲系数在比值里同时约掉，所以任何塔、任何护甲下都是 4 倍：12384 = 4 × 3096、14112 = 4 × 3528，逐格对齐、差 0。这条的用处是校验——任何一处同时给出幻象与召唤物门槛的地方，先除 4，商不是 4 就说明有一处档位或护甲写错。

**按数字检索只能改到写着那个数字的地方**：上一批按「同一个数」的思路改了战术层 4 处「原始 D>619」就判定收口，这一轮改用关键词「原始」重扫，又找出 3 处：定理层 `backdoor-math-no-creeps` 写「换算成原始输出就是 360/秒」，`backdoor-protection-turns-solo-pushing-into-a-360-dps-threshold` 写「设队伍对建筑的原始 DPS 为 D……D > 360」，decisions 分支第 15 条写「原始输出要持续高于 360/s」。三处同一个病：把落地门槛叫成原始门槛。漏改的原因不是漏看，而是 619 只出现在面板层句子里，落地层的句子根本不含 619，在检索结果里是隐形的——数字是实例、术语是定义，实例检索的覆盖率等于「恰好写了那个数的地方」。

落地：`decisions` 第 30 条补六格归属表（有效生命归 `objectives` 第 14 条、三档门槛归第 30 条、其余位置只引不抄），并写死三条结构事实与一行面板同构小表（1.0 档有兵 310／353、无兵 619／706，40% 档 774／882，10% 档 3096／3528，2.5% 档 12384／14112，同档两塔比值恒为 1.14）；定理层两条与分支第 15 条的「原始」统一改为「落地」并补出面板 619／706，使「原始」只保留「护甲之前」这一个含义。本轮不改判据、不改排序，只补归属与统一口径。

6 条新定理：门槛式子里没有塔血这一项；幻象门槛是一座一千八百血塔的有效生命；召唤物门槛是幻象门槛的四倍；六格表要逐格标归属；「原始」只指护甲之前；按数字检索只改到写了那个数的地方。审计 0 error / 0 warning / 1 info，页面 0.9.177。

第448轮：这一批的病型是「同一个数在不同的层被读成不同的数」。matchups 仍 555，inference 400→406，tactics `decisions.checks` 29→30，`objectives` 仍 28 条（第 2／12／21 条改口径），`support_vision.checks` 仍 16 条（第 15 条改一层字），`timings` 仍 23、`teamfight.checks` 仍 14、`draft.combos` 仍 45，rules 仍 65 条（只给 rune-system 补两个 pending 键）。

按上一轮 `meta.next` 的①做第十七批：`objectives` 28 条已全部带 premises，「有没有数」这层做完了，于是查下一层——「同一个数在多处出现时是否一致」。把第 2 条的 1800／2500／180／250／360 与第 3 条的 120／240／13 只，同 decisions、timings、combos、support_vision 里同一批数并排读。

**「原始」这个词同时活在两层**：第 2 条写「净变化 = 0.5 × 原始 DPS − 180，硬门槛 360/秒」，第 21 条、第 10 条与 support_vision 第 15 条却都写「原始 D>619」。两个数差 1.72 倍，正好是 1 ÷ 0.5814——不是谁算错了，而是「原始」在第 2 条里指扣完护甲、真正打在建筑上的落地 DPS，在三处指扣甲之前的面板 DPS。同一份库里一个词有两个所指，且两处单独读都通顺。修法不是改数而是带层：落地层 360 与护甲无关、全场通用；面板层一塔 619（12 甲）、二塔 706（16 甲），并且 706 ÷ 619 = 1.14 不是血量比 1.39，因为护甲同时抬高了血量与门槛两侧。

**3096 有两个身份，相等是一次巧合**：一塔 1800 血 12 甲，有效物理生命 3096；幻象对建筑按 10% 系数，要压过 180 血/秒自愈需面板 3096。两者相等可以写成恒等式：幻象门槛 = (180 ÷ 0.1) ÷ 系数 = 1800 ÷ 系数 = 有效生命，成立的条件正是「自愈恰好等于一塔血量的 10%」。二塔 2500 血、自愈仍是 180（只占 7.2%），于是分裂成 4900 与 3528，差 39%。在一塔上成立的等价关系外推到二塔，就会系统性低估幻象所需的面板，而两个数在文本里看起来又同源。

**一个 180 在同一句里有三个单位**：自愈 180 血/秒、一塔反补线 180 点、一塔血量的十分之一（无量纲）。三者同值只是因为 1800 × 10% = 180 与 180 血/秒 恰好撞上，没有任何规则写过这条关系。只改其中一条（比如自愈调到 150），另外两个 180 仍然成立，第一个变成历史陈述——而文本上三个 180 长得完全一样，读的人无从分辨。

**周期与首刷是两种强度的断言**：第 12 条「赏金符每 4:00 生成」，读成周期成立（interval 键在），读成首刷则是 rules 里根本没有的键，与第 3 条把它标 pending 冲突。修法是把两种强度拆开写（「每 4 分钟一只」＋「首刷 pending」），并把缺的两个键补进 values，让「文件里没有这个数」变成审计看得见的状态——补键时不要顺手填一个看似合理的默认值，pending 本身就是结论。

落地：`objectives` 第 2 条改式子为「0.5 × 落地 DPS − 180」，门槛 360 落地并另给面板 619／706，同段点明 180 的三个身份；第 12 条改成「每 4 分钟一只（首刷 pending）」，40 金口径同时标 pending；第 21 条、`support_vision` 第 15 条与 `decisions.note` 的「原始 D>619」统一为「面板 D>619」。`decisions` 第 30 条新增「同一个门槛的三层单位」，把落地／面板／有效生命三层、3096 的双身份、180 的三身份、以及 360 的另一义（塔防 360 秒补货）一次写死，后续条目只引不抄。`rules` 的 `rune-system.values` 补 `bounty_rune_first` 与 `bounty_base_team_gold_scope` 两个 pending 键。

6 条新定理：门槛的三层单位（落地 360／面板 619、706）；一个 180 的三个身份；一塔有效生命与幻象门槛同值只因自愈是血量 10%；周期与首刷是两种强度的断言；同数多义要路由器不要复制；有效生命只答工时、不答资格。审计 0 error / 0 warning / 1 info，页面 0.9.176。

第447轮：这一批的病型是「条目停在摘要层」。matchups 仍 555，inference 394→400，tactics `objectives` 仍 28 条（第 2／3 条由 40／34 字改写成 745／840 字并首补 premises），`decisions.checks` 仍 29、`timings` 仍 23、`teamfight.checks` 仍 14、`draft.combos` 仍 45（第 21／32／36／40 套收口「塔防 7 秒」），rules 仍 65 条（未动）。

按上一轮 `meta.next` 的①做第十六批：`objectives` 里只剩两条「只有价值判断、没有可被引用的数字、也没有 premises」的条目——第 2 条防御塔 40 字、第 3 条神符／野区 34 字，与第 445 轮补数值之前的肉山同型。这次没有去查新资料，因为公理层（rules）里两套数字本来就齐：塔的 1800 血／12 甲与 2500 血／16 甲、10% 反补线、背门 50% 减伤 + 180 血/秒 + 4000 判定半径、层级解锁顺序；符的 6:00 起每 120 秒且未拾取即消失、赏金符每 240 秒 40 金 +6/5 分钟、野怪 1:00 首刷每整分钟 400 半径占位即封锁、堆叠 −20% 赏金。缺的不是数据，是**把公理翻译成条目**这一步。

**摘要层条目无法被时钟引用**：第 2 条原文「推塔扩大经济与地图控制，优势路推塔节奏决定推进速度」。这句话两头都对，但对教练零信息——它既不能回答「这座塔还要多久」，也不能回答「现在该不该打」。判据是：一条 objectives 若没有一个能代进算式的数，就等于把它写成了口号；而口号的问题不是错，是无法被下游引用，于是所有跟塔有关的排期最后都各自发明一套算法。

**背门保护是一道 360/秒的门槛，不是一句「慢一点」**：塔血每秒净变化 = 0.5 × 原始 DPS − 180。等于 360 时塔血一动不动，画面上看不出任何理由，但进度确实是零；低于 360 时塔在回血，所谓「再打两下」是把负增长读成慢增长。这条把「无兵偷塔行不行」从判断题变成算术题，也解释了为什么观战里常见的无兵硬啃总是白给：单核两百多 DPS 加两只幻象（10% 折扣）通常仍在门槛下。

**塔的最后 10% 是抢按，不是工时**：一塔 1800 血、二塔 2500 血，10% 反补线换算成绝对值只有 180 点与 250 点；按 300 有效 DPS 算，攻方剩下的工不到一秒，而守方只需一次普攻判定。把整条血都当工时排，就会出现「算好还有五秒的工，抬头塔没了」——算的没错，那五秒本来就不存在。于是同一座塔被切成两段不同性质的活，完成标志应当是「塔血到 10%」而不是「塔倒」。

**强化符的保质期恰好等于刷新间隔**：120 秒一只、未拾取则在下次刷新时消失，两条合起来说明过期不是衰减而是归零，也没有残值可攒。6:00 到 30:00 共 13 只，丢一只就是丢 1/13，且下一只不会更好、只是另一只。「等一只合适的」在这个供给结构里是纯亏损。

**封野与堆叠是同一个动作的两面**：野区每整分钟判定一次，营地内只要有任意单位在 400 半径内就跳过刷新。于是封锁一个营地的最小投入不是清野，而是「一只单位站满一分钟」——守卫与幻象能封野不是因为它们强，而是因为判定只问「有没有单位」，不问「能不能打」。堆叠用的是同一分钟与同一半径，只是一头让产量归零、一头让产量翻层（代价 −20% 赏金、堆叠者 30%）。

**四条周期的最小公倍数是 240**：野 60 秒、强化符 120 秒、赏金符 240 秒、昼夜各 300 秒。前三条的公倍数 240 意味着只有 4 分钟的整数倍上两类符才同时到场（8:00、12:00……），30 分钟内 13 只强化符对约 7 次赏金符，真正重合只有 6 次左右——「顺手把另一个也拿了」绝大多数时候是排期幻觉。再叠入夜 5:00 与夜视 800，6:00 与 8:00 两只符是夜战，守符比抢符便宜。

落地：`objectives` 第 2 条补 premises（tower-aggro-and-damage／building-gating／building-permanence／backdoor-protection／barracks-effect／glyph-of-fortification）并写入血量护甲、层级顺序、360/秒门槛与 180／250 点反补线，顺带纠正常见错序「先破兵营再上高」；第 3 条补 premises（rune-system／camp-spawn-engine／camp-stacking／day-night-cycle／map-control）并写入四条周期、13 只流量账、封野与堆叠的同一性。`draft.combos` 第 21／32／36／40 套把「塔防 7 秒」补成「7 秒/点、两点首尾续接 14 秒」。

6 条新定理：无兵推塔的 360/秒阈值（0.5D − 180）；塔最后 10% 是抢按不是工时；强化符 120 秒保质期与 1/13 折价；前两只强化符是夜战；一只单位站满一分钟即封野（封野＝堆叠）；两类神符每 240 秒才共享时钟。审计 0 error / 0 warning / 1 info，页面 0.9.175。

第446轮：这一批的病型是「定理层写了 14，条目各写各的」。matchups 仍 555，inference 388→394，tactics `decisions.checks` 28→29，`objectives` 仍 28 条（第 18／27 条改口径与归属），`timings` 仍 23 条（第 11 条补塔防账），`teamfight.checks` 仍 14 条（第 7／11 条改公式与边界），rules 仍 65 条（未动）。

按上一轮 `meta.next` 的①做第十五批：`timings` 23 条 × `teamfight.checks` 14 条此前没并排读过，靶子是塔防的「7 秒」到底覆盖一次开团还是一次撤退。并排读下来，问题不在任何一条的局部算式，而在「定理与条目之间没有消费者名单」——定理层 `glyph-energy-defines-push-window` 早就写着「2 点 × 7 秒 = 14 秒免疫」，而三处条目分别写成了「塔防只盖得住 7 秒」「− 塔防（建筑 7 秒）× 尝试次数」「可以单独吃掉盾期近半分钟」。

**单点持续时间是价格，不是上限**：公理给的三个数是单点 7 秒、2 点、两次最小间隔 7 秒。冷却不大于持续，意味着第二点能在第一点到期的同一秒接上，覆盖上限是 7 + 7 = 14 秒且中间没有缝；充能 6 分钟又保证 300 秒量级的窗口里不会来第三点。所以 7 秒只回答「为这一刻多花一点值不值」，回答不了「最多能盖多久」。把两者混写会生出两种可测的错：一是把上限压到 7（低估守方续接能力），二是把 7 乘上一个「次数」（次数在机制里根本没有定义，只能来自写作者的想象）。

**定理层不会自己传播**：三层分工是公理给数、定理给式、条目给动作，于是有一个隐含假设——定理改对了，条目就会跟着对。本轮证明它不成立：定理写入时就写了 14 秒，此后三处条目各自保留旧写法，而三条单独读都通顺、`premises` 都能回溯、字数都达标，自动审计一条都查不出来。能查出来的只有并排读，即把同一机制在各层的出现点列全，再逐处比对数量级。所以每个写进定理的数值都需要一份消费点清单，否则定理只是笔记。

**车比点密**：攻城车每 10 波一辆＝300 秒，塔防 360 秒充能一点。30 分钟里车 6 辆、点 5 个，库存净减 1；净缺口 2 点／小时，初始 2 点约可顶 60 分钟。于是「塔防是防守预算」在 30 分钟尺度上成立、在 60 分钟尺度上不成立——同一机制在两种时间尺度上必须给两种说法，这也解释了后期高地「塔防怎么没了」不是忘用，是到达率本就低于车的到达率。

**塔防冻的是建筑钟，不是仇恨钟**：`glyph-of-fortification` 的作用面只有建筑受伤，`tower-aggro-and-damage` 那套「无兵时塔优先打英雄、塔伤固定」完全不提塔防。两条作用面不相交，所以越塔团的成本只由「这波兵还能吃多久仇恨」定价，塔防不进这个公式；守方在团中先交塔防，等于公开宣布「保塔不保人」，攻方应把输出转向英雄。

**口语量词能把 14 秒说成 30 秒**：decisions 第 7 条原文「可以单独吃掉盾期近半分钟」。按公理算，盾期 300 秒、塔防最多 14 秒，占 4.7%；「近半分钟」误差 2.1 倍。这种句子能通过全部自动检查，因为句子里根本没有数字可被校验器读——危害不在精度而在量级感，读者据此以为盾期会被吃掉一半，把上高窗口整体推后。

**同一根轴上的两个 0.5 秒不同源**：15.5 秒 = 15 秒计时 + 0.5 秒光环残留（仍受保护），14.5 − 14 = 0.5 秒是减法余量（保护已回来、免疫已用完）。两个 0.5 同值、方向相反，可相加就多出 1 秒假缓冲，可互替就会得出「正好盖满」；正确读法是两点塔防覆盖空窗的 96.6%，剩下 0.5 秒任何点数都补不上，因为第三点要等 6 分钟。

落地：`objectives` 第 18 条改「单点 7 秒／全窗 14 秒」双口径并补 0.5 秒余量，第 27 条补第六项归属与两个不同源的 0.5；`teamfight` 第 7 条撤掉「× 尝试次数」改成单一减法项，第 11 条补「塔防不进越塔成本」的边界；`timings` 第 11 条补「先报点数再报车」的到达率账；`decisions` 第 7 条按数改为 14 秒／4.7%，新增第 29 条把单价与全窗、到达率、归属三件事写死。

6 条新定理：单点持续时间是价格不是上限；定理层不会自己传播，每个数需要消费点清单；车比点密（300 秒 vs 360 秒，库存每半小时净减 1）；塔防只冻建筑钟、不冻仇恨钟；口语量词能藏起一倍；同一根轴上的两个 0.5 秒不同源。审计 0 error / 0 warning / 1 info，页面 0.9.174。

第445轮：这一批的病型是「同一句里两个数，一个带档位、一个没带」。matchups 仍 555，inference 382→388，tactics `decisions.checks` 27→28，`objectives` 仍 28 条（第 1 条肉山补数值），`timings` 仍 23 条（第 4／18 条改口径），rules 仍 65 条（肉山两条补计时口径）。

按上一轮 `meta.next` 的①做第十四批：后期时段写着「肉山 8–11 分钟随机重生、不存在每次死亡缩短刷新的旧机制」，而 rules 的 `roshan-rewards` 是 8~11／7~10／6~9／5~8 四档递减窗——两处不能同时为真。本轮先用公开资料判定哪一侧是 7.42 事实，再按判定结果改文。

**界面上的两个倒计时，一个是移动的起点，一个是固定的宽度**：公开资料对 HUD 的描述是分两句给的——肉山被杀图标转红时，「倒计时基于最小复活时间」，这段时间它确定是死的；红计时走完转黄，再起一个新计时，「基于最小与最大复活时间之间的区间」。对上四档窗即可定值：红色＝当档下限（首杀 480、第 2 杀 420、第 3 杀 360、第 4 杀起 300），每杀缩短 60 秒；黄色＝当档宽度，每一档都是 180 秒，因为四档窗的宽度恒定 3 分钟，递减只发生在下沿上。所以「红窗 480」只在首杀成立，把它当常数是读法错误。

**480 与 420/360/300 不是冲突，是缺量纲**：上一轮把这处记成 pending，理由是两者不能同时为真。补上量纲后这句就散了——480 是首杀那一档的起点，420／360／300 是第 2~4 档的起点，讲的是不同档位上的同一个量，本来就不该相等。真冲突的判据要三步：这个数是起点、长度还是终点；它随什么变；两条陈述是否在同一时刻对同一个量各给一个值。只有第三步成立才是冲突，因此本条的 pending 就地结清，而 `pit_initial` 那种「同一页一处写天辉坑、一处写夜魇坑」才是真冲突，两份公开资料本轮复核仍互斥，继续 pending。

**「不存在某机制」比一个数字老得快**：旧句的前半句是数值断言（8–11 分钟），后半句是否定断言（不存在缩短机制）。7.42 日志写的是「基准复活计时每被杀一次减 1 分钟、最低 5 分钟」，于是后半句从写下那天起就是错的，而它错得没有自检信号——数值断言至少能在版本更新时逐项比对，否定断言只能靠人记得去复查；更麻烦的是它会让审计把正确的四档窗当成误记。这类句子应改写为带版本与档位的数值断言，或直接删。

**死亡窗比一个昼夜段长，所以每次复活前坑位至少翻一次**：昼夜周期 10 分钟，15:00 后每 300 秒换坑，而复活落点由复活那一刻的昼夜决定。首杀红窗 480 秒＝1.6 段、含可能窗 660 秒＝2.2 段，第 2 杀 420（1.4 段）、第 3 杀 360（1.2 段）、第 4 杀起 300（正好一段）——每一档都跨过至少一次翻转，所以「它会回到刚才那个坑」在 15:00 之后基本是错的。

**一条 check 长出第二套动作就该拆条，没有数字的目标排不进时间轴**：decisions 第 13 条从「拿盾怎么排工」一路长到四段 899 字，第 444 轮已预判下次应拆条；本轮把 HUD 语义拆到新增的第 28 条「肉山时钟四条轴」，第 13 条只留一句指针。同一批里 objectives 第 1 条肉山只有 52 字价值判断、零数字，于是窗口排期与订单表都引用不了它——目标要能落到时间轴上，至少得有一个起点、时长或档位。

落地：`timings` 第 4 条撤掉否定断言、改为四档表（并补 7.42 日志口径），第 18 条把「480＋180＝8 分钟」的错加法改成「红窗起点＋窗宽＝11 分钟上限」；`decisions` 第 13 条 pending 改为结清 + 指针，新增第 28 条（四档表 + 四条轴 + 读法判据）；`objectives` 第 1 条补四档窗、红／黄语义、15:00 前后坑位与偷盾时机，并补 `premises`；rules 给 `roshan-value` 补红／黄计时口径、给 `roshan-rewards` 补「每杀 −1 分钟、窗宽恒 3 分钟」。

6 条新定理：界面双计时＝移动的起点＋固定的宽度；同值相撞多半是缺量纲，真冲突要同时同量给出两个值；否定断言比数字老得快；死亡窗长于一昼夜段必然跨坑位翻转；check 的拆分单位是判据不是字数；没有数字的目标排不进时间轴。审计 0 error / 0 warning / 1 info，页面 0.9.173。

第444轮：这一批的病型是「主人判给了没有算式的那一条」。matchups 仍 555，inference 376→382，tactics `decisions.checks` 26→27，`objectives` 仍 28 条（第 11／26 条改位元）、`timings` 仍 23 条（第 18 条改「一换一」的档位）、`teamfight.checks` 仍 14 条（第 3／4／12／13 条改指针与口径）。

按 `meta.next` 的①做第十三批，把 `decisions.checks` 与 `teamfight.checks` 并排读，靶子是买活与盾的两处完整推导。

**算式的主人判给了没有算式的那一条**：买活三件套（⌊200+净值/13⌋、480 秒冷却、再死 +25 秒、先扣可靠金钱）在 tactics 里完整出现过四处——decisions 第 12 条、branches 第 18 条、objectives 第 11 条与第 26 条，teamfight 第 3 条还有半份。而第三批与第七批两次体检都写「数值归 teamfight 第 4 条」，第 4 条从成文起只有三个定性判断、一个数字都没有——指针因此指在空处：算式既没被删，也没被真正接手，四处重复四轮没动。判据改成「先去目标条目里数数字，数为 0 就说明主人另有其人」；主人确认为 decisions 第 12 条，其余三处删成位元。

**480 有三个主人、180 有两个**：买活冷却 480 秒、肉山 HUD 红窗 480 秒、首杀刷新下限 480 秒（8 分钟），三者同值无关；HUD 黄窗 180 秒与「红窗 480 − 盾 300」也同值，含义一个是「确定死亡之后还可能已复活」的宽度，一个是「首杀那一档至少无盾多久」。decisions 第 13 条原句「肉山 480 秒复活」是误标——480 是确定死亡窗，复活是 8~11 分钟随机窗（只有首杀那一档等于 480~660 秒）。timings 第 18 条的「买活 480 恰好等于最短复活、一换一」同理，只在首杀档成立。

**无盾空窗每次击杀短一分钟，第 4 次触 0**：空窗＝刷新窗 − 300。首杀 180~360 秒、第 2 次 120~300、第 3 次 60~240、第 4 次起 0~180。所以「二连盾之间至少 3 分钟」只是首杀的说法；第 2 次起肉山比买活早回来 60 秒/次、第 4 次早 180 秒——那 180 秒里「没盾又没买活」与「肉山最早可打」落在同一分钟，两条倒计时必须一起读。

**一个常数会在它宣布的下限过后继续宣布**：红窗若真恒为 480，第 4 档之后它会在肉山已可能复活时仍报「确定死亡」，误报长度正好是「480 减当时下限」（60／120／180 秒）。两种读法都自洽，本库没有界面实测，记 pending 不判定谁对。

**对着买活换人不是免费重置**：teamfight 第 4 条旧句写「对方全员有买活时，第一波换人等于免费替他做了一次重置」，与账目相反——他付的是钱 + 480 秒 + 再死 25 秒，我方付的是这一波技能；正期望条件是「480 秒内还能再开一次同等规模的团」，开不出来就只是替他付了钱又还他场面。

落地：teamfight 第 4 条改口径并注明只读位元；第 12／13 条的空指针改指 decisions 第 12 条；第 3 条那半份数值加指针保留；`decisions.branches` 第 18 条与 `objectives` 第 11／26 条的算式删成位元；decisions 第 13 条补【第444轮修正】，timings 第 18 条改 ② 项；新增 decisions 第 27 条（归属表 + 三个同值数）。

6 条新定理：480 三主／180 二主必须带主语；无盾空窗＝刷新窗 − 300 且每杀减一分钟；HUD 常数与下限的冲突记 pending；指针价值等于目标处的算式密度；对买活换人的正期望条件；买活换盾只在首杀档等价。审计 0 error / 0 warning / 1 info，页面 0.9.172。

第443轮：这一批的病型是「票面算完，让位没写」。matchups 仍 555，inference 371→376，tactics `decisions.checks` 25→26，`objectives` 仍 28 条（第 28 条改票面口径）、`timings` 仍 23 条（第 20 条补分母段）、`laning.checks` 仍 12 条（第 5 条标题去重）。

按上一轮 `meta.next` 的①做第十二批：第 442 轮已经把 15:00 的订单表写进 objectives 第 28 条，但 decisions 侧二十五条 check 里没有一条写「票多于手牌时先让哪张」，于是同一分钟里「有哪几张票」有了主人、「让哪张」无人认领。这一轮先重算票面，再补让位排序。

**一张眼可以付两张票**：观察者只有三个数参与这张账——视野 1600、寿命 360 秒、库存上限 4。一插付两票的充要条件因此也是两条：两张票指的区域落在同一个 1600 圆内，两张票的时间窗都落在这只眼的 [t, t+360] 里。15:00 恰好两条都满足——换坑在 15:00、坑位由昼夜决定，14:50 把眼插在「15:00 后才变成正确坑」的那一侧，窗口就是 14:50~20:50，正好盖住「当前坑」这张票要的整段时间，还顺手盖住换坑前最后 10 秒。所以票面四张里有一张不是新票，是 14:50 那插的续期。

**「缺一只」和「那一张不缺」不能同时成立**：O28 在同一段里写了两句互相抵消的话——「订单四张、缺一只」与「缺的那只砍另一个坑门口，当前坑并不缺信息」。后一句的实际作用是把「当前坑」从票面撤掉；撤掉之后票面是 3 张（另一个坑门口、有车那一路、魔方区），手牌 3 只，正好平。前一句的「缺一只」是没撤票之前的口径。两句各自都对，放在一起读者就会以为「本来缺、后来找到一只」，实际是从一开始就只有 3 张票。这与上一轮「一分钟几件事」同型：不是数字错，是同一份账用了两套定义。

**余量 0 破在第一张新增票上，不在第四张**：余量 0 的读法是「一张都不多」，不是「够用」。分钟内可选动作只有三个，价格都算得出来：等下一次补货（15:00 之后第一个节拍是 945 秒＝135×7，延后成本 45 秒盲窗）；挪用 14:50 那插去付新票（原位置由 9:50 那只撑到 15:50，之后要等 19:50，空窗 240 秒）；改节拍（下一轮改成 360 秒，当分钟零效果，落位点从翻转前 10 秒漂到 +50 秒）。45 与 240 差 5.3 倍，所以静态资源位能盲 45 秒、动态战斗位不能盲；「先插着看」的临时眼最贵，它把 45 秒的延后直接换成 240 秒的空窗。

**同一段 60 秒，16.7% 和 20% 都对**：300 秒节拍配 360 秒寿命，差 60 秒。按寿命算 60/360＝16.7%（这一只眼有六分之一时间与上一只重叠），按节拍算 60/300＝20%（每五个节拍白付一只）。它们回答的不是同一个问题：前者说「同一片区域有多久是双份」，后者说「同样的覆盖要买几次」。混用会直接算错库存——按 16.7% 推 5 轮是 0.83 只，按 20% 推是整 1 只；15:00 只跑了 3 轮，差 0.1 只小到看不见，推到 25 分钟以后就正好差出半只眼的决策门槛。

**重叠税是已经花掉的，不是能回收的**：那 60 秒不是存在库存里的余额，而是插下去那一刻就兑现成覆盖时长的支出。到 15:00 已付 3×60＝180 当量秒＝0.5 只，既不在库存里（库存只算未插的），也退不回来（眼一落地就计时）。所以它解释「库存为什么长期偏紧」，却补不上任何一张具体的票；能省下的只有「下一轮改节拍」省下的那一次 60 秒。把已花的 0.5 只当成可回收额度，是这支账里除票面双计之外的第二类错。

落地：`decisions.checks` 新增第 26 条（让位排序与三档价格）；`objectives` 第 28 条补【第443轮修正】把票面改成 3 张 3 插、缺口说法改成「一张都不多」；`timings` 第 20 条补两个分母与「已花／可省」分栏；`laning` 第 5 条标题由「视野从 1800 掉到 800，攻守在同一分钟反转」改成「压线的最后窗口在 4:30~4:50」——原标题整句复述的是第 9 条的判据，属「已归属未清理」清单里的第六处，本轮清掉。

5 条新定理：一插付两票的充要条件；票面双计（缺一只与不缺同时成立）；余量 0 破在第一张新增票；同一段 60 秒的两个分母；重叠税是已花项。审计 0 error / 0 warning / 1 info，页面 0.9.171。

第442轮：这一批的病型是「同一分钟被写了两次」。matchups 仍 555，inference 365→371，tactics `objectives` 27→28，`timings` 仍 23 条（第 23 条改计数口径、第 11 条补接口）、`objectives` 第 21 条补右端点。

按上一轮 `meta.next` 的①做第十一批，把 `timings` 23 条与 `objectives` 27 条并排压在 15:00 / 30:00 / 45:00 三分钟上读。

**一分钟几件事，取决于合并规则**：15:00 在四个板块各被排过一次——timings 第 7 条写「三件事」、第 23 条写「四条钟同一分钟」，objectives 第 4／5／10／21 条各认领一件。时间数值全部一致，没有一处写成 14:00 或 16:00。差在两处没声明的合并：魔方首刷与中立二档本是两个系统（`tormentor-cycle.first_spawn` 与 `neutral-item-crafting.unlock[2]` 都等于 15:00），被并进「目标物」一格；`lane-equilibrium` detail 里手写的兵种加厚（15:00 +1 近战）整条漏计。按「每机制一件」是六件，合并目标物五件，再合并兵种四件。15:00 是 4、30:00 是 3、45:00 是 3，换成六件口径就是 6 / 5 / 4——唯一性结论在三套口径下都不变（30:00 有加厚无夜、45:00 有加厚无目标物），变的是那个数字。

**40:00 是唯一只加厚不升级的分钟**：加厚清单五条（15/30/40/45/60），7:30 网格是 450 秒。900、1800、2700、3600 都能被 450 整除，四次重合；2400÷450=5.33，落在 37:30 之后 150 秒。所以四分钟是「属性升一档 + 数量加一件」的双重台阶，40:00 只多一只远程，兵强度台阶比相邻档都浅——这是少数「兵变强了但台阶不大」的可推窗口。另外 30:00 那次加厚带一辆攻城车，是清单里唯一一次把车从周期性改成每波自带。

**15:00 缺的那只眼，是库存上限不是补货**：观察者免费、初始 2、上限 4、补货 135 秒。到 900 秒产出 2+6=8 只，但手上只能存 4 只；timings 第 19／21 两张排期先用掉 5 只（4:50／9:50／14:50 与 5:30／11:30），于是 15:00 手上剩 3 只，而这一分钟有四张订单（当前坑、另一个坑、有车那路、魔方区）——缺一只，不多不少。哨兵侧完全不紧：同期产出 3+12=15 只、上限 8 只，只用了 2 只。所以 15:00 真正的约束是「观察者库存 × 英雄身体」，既不是伤害也不是塔防能量；缺的那只砍「另一个坑门口」，因为换坑只发生一次，而 14:50 的进攻眼会一直活到 20:50。

**两类眼卡在相反的两端**：观察者产出是上限的两倍，瓶颈是「存不下」，补货再快也白给；哨兵产出也近上限两倍，但上限 8 只比任何排期都宽，瓶颈是「用不掉」，真正限制是 50 金一只的现金与 420 秒寿命造成的空档。同一句「眼不够用」在这两个账户上指的是完全不同的两件事——这就是 `vision-budget-is-two-accounts` 要分两个账户的算术原因。

**按稀缺排序的选择器会静默失效**：objectives 第 21 条写「把眼给有攻城车的那一路」，输入是「有车分钟」：5:00／10:00／15:00／20:00／25:00 每 5 分钟一次，但清单用「…」省掉了右端点。`lane-equilibrium` detail 写着 30:00「再 +1 近战 +1 攻城」，30:00 起每波自带车，谓词对全部分钟恒真，选择器返回「全部」，两路再也分不出先后。它失效的不是逻辑而是论域：稀缺域是 [5:00,30:00)，最后一个还能选出差别的分钟是 25:00。

**数字一致反而危险**：五条写 15:00 的条目数值全对，却各自默认「这一分钟的动作是我的」——插眼、拆塔、打魔方、换坑视野，四种动作都要英雄身体与同一份眼库存。冲突不在数字，在主语。所以新增 objectives 第 28 条给出这一分钟的订单表：按「一次性 ＞ 稀缺 ＞ 免费」排序，一次性（魔方首刷／中立二档）先占身体，换坑信息差其次，稀缺夜袭兵波第三，兵种升级对双方同时生效、不占位。

6 条新定理：一分钟几件事是合并规则的函数；7:30 网格与加厚清单只交四次、40:00 落单；15:00 的眼缺一只是库存上限不是补货；两类眼卡在相反两端；按稀缺排序的选择器在供给普及时静默失效；两板块写同一分钟数字一致而动作撞车。审计 0 error / 0 warning / 1 info，页面 0.9.170。

第441轮：这一批的病型是「区间没写」。matchups 仍 555，inference 359→365，tactics `timings` 22→23、`laning.checks` 11→12，`laning.note` 507→949 字。

按上一轮 `meta.next` 的①做第十批，两组对象：`timings` 22 条排期彼此之间的相位交点，`laning` 11 条 checks 与 45 套 combos 的窗口互证。

**三个区间三个答案，三个都对**：夜晚起点是 5:00+10k，攻城车波是 5:00+5k，取交即 t≡5 (mod 10)。0~10 分钟只有 5:00 一次，0~20 分钟是 5:00 与 15:00 两次，0~60 分钟是 5/15/25/35/45/55 六次。laning 第 9 条原写「双换挡只出现在 5:00 与 15:00」，在它自己的对线期口径下就多算了一次；timings 第 17 条写「每 10 分钟一次」在整局口径下是对的。两条不是互相矛盾，是各自在对方的分母上取数——所以频率必须连区间一起写，这一条已落成 laning 第 12 条 check。

**15:00 是唯一四钟同分钟的点**：兵种升级 450 秒与 5 分钟网格取交 lcm=900 秒，得 15/30/45/60；再与入夜取交得 15/45/75。于是 15:00 同时踩到入夜、攻城车波、兵种升级、魔方首刷加中立二档；30:00 踩三条但没有夜；45:00 踩三条但没有目标物。三条钟以上的分钟只允许一个动作占位，所以「同时踩几条钟」不是优先级，踩到目标物才是。新增 timings 第 23 条把三处交点的执行顺序写死。

**稀缺列表的最后一项总会越界**：timings 第 17 条列了 5/15/25/35 四个成员，同一条又写「30:00 后每波自带攻城车、只在前 30 分钟构成稀缺优势」。按缩减域 [5:00,30:00) 判定，成员应是三个；35:00 及以后同类窗口每 10 分钟仍会出现，但车已成常态，稀缺的只剩「夜」这一项。边界句与成员表必须由同一个数决定。

**一句里只有一个当量能复算**：5:30 档 270×2.0+90×0.889=620，精确复算；4:50 档 10×0.889+300×2.0+50×0.889=653.3，库里写 644。两者相减得出的「只差 24（3.7%）」因此无来源——真实差约 33 个当量秒、约 5%。差值百分比会同时继承分子与分母的误差，看起来精确、其实不可追溯。

**名词错会被下一位复算成真错**：timings 第 20 条把 5 分钟称作「最大公约」，而 GCD(30,120,300,300)=30 秒，5 分钟是最小公倍数。结论（排期与寿命二选一、60 秒重叠是 16.7% 的结构性税）不依赖这个名词，但照字面找公共刻度会得到 60 秒、排成「每 60 秒换一次眼」。同型第二处：第 16 条「360 秒覆盖 6 个夜段的一半」——6 段是 60 分钟，一半 30 分钟，真实关系只有 360=300+60。四处必要修正已就地改字并留修正说明。

**组合层从不点名供给**：25/45 套 combos 写了数字区间、最小起点 10:00，8/8 套 push 全在第 11 波之后；但 `攻城车`、`第 11 波`、`强化符`、`入夜`、`昼夜`、`视野翻转` 在 45 套里各自 0 次，只有 3 套提到「夜晚」。公理层的 5 分钟网格在应用层零引用，不是网格失效，是组合层改用「分钟」计价。反过来，唯一被复算的那个数对得上：一塔自愈门槛 180÷0.5814=309.6，5 只树人 225 原始物理×0.5814=130.8<180。

6 条新定理：相交频率要带区间；7:30 网格与 5 分钟网格每 15 分钟相交、与入夜每 30 分钟相交；稀缺列表末项越界；一句里只有一个当量能复算时百分比必错；名词错会被下一位复算成真错；组合层从不点名供给。审计 0 error / 0 warning / 1 info，页面 0.9.169。

第440轮：这一批的病型是「分母错」。matchups 仍 555，inference 354→359，tactics `support_vision.checks` 15→16，`draft.note` 2484→2957 字、`support_vision.note` 660→988 字。

按上一轮 `meta.next` 的①做第九批，两组对象。A 组把 9 条 `draft.principles` 拿到 45 套 `draft.combos` 里逐条数兑现；B 组把 `support_vision` 的 14 条 principles 与 15 条 checks 两两对齐。

**零覆盖先换分母，别急着换口诀**：9 条里 4 条零命中——P1 赢法、P2 选人先后、P7 摇摆位、P9 多形态定价。45 套 combos 每套恰好 3 名英雄，字段是已定的 `heroes` 与已定的 `execution`，没有 pick order，问不出「先拿谁」。所以这不是口诀失效，而是 BP 阶段在知识库里根本没有执行件；判断口诀是否失效，得先给它所在阶段找到同阶段的分母。P5 的「主伤害+副伤害线」也只有 2/45 标了两条、22/45 一条没标，P6 的强势期对比含「强势」0/45——两条口诀在 3 人剧本里都没有承载字段。

**三人剧本关不上五项清单**：P4 要 1 先手 + 1 反手 + 1 前排 + 1 拆塔 + 1 清线，按 mechanism_tags 粗判（标签是自由文本，缺失不等于不存在）依次 19／12／12／6／11 套，五项齐全 0/45。数学上必然：3 人最多覆盖 3 项。所以赢团的收益必须由 objectives 接管——非推进型 37 套里 35 套没有拆塔位，讲完 execution 不补一句「赢完这波谁去打建筑」，就会掉进「赢了团没收益」那条定理。

**例子是时间窗唯一会越界的地方**：同一条提前量在库里出现四个数：principle 2 规则 30~60 秒、check 2 名字 −30~90 秒、check 2 note 的硬边界 T−360<t<T−30、principle 2 例子「14:00~14:30 开始布」。前三个互相兼容，第四个越界 60 倍——14:00 插的观察者 14:06 就过期，撑不到 15:00 魔方；用 360 秒寿命一秒判死，那两个时刻只能读作「开始清眼」。本轮统一推荐带为 30~90 秒、principle 2 只保留「先反后插」的次序义，例子改成 14:55 清眼、14:58:30~14:59:30 插眼；第 14 条与第 15 条曾把同一条提前量判给两个主人，一并按此裁决。

**分类表只能住口诀**：P7 六类眼区、P14 反眼四档、P8~P11 四段阶段在 15 条 checks 里都没有对应条目，因为 checks 要的是二值判据（该／不该），而这三处输出的是「属于哪一类」。这不是缺口而是形态差异：分类住口诀、判定住 checks，问档位必须引原编号，问该不该只查判据。

**2 分钟审计只买到 0.89 只假眼**：P13 与 check 8 都是 120 秒一次，而假眼补货 135 秒，120/135≈0.89——一个周期连一只都补不满，所以审计的合法输出只能是搬、撤、换目标；360/120=3，每只观察者一生被审 3 次，第 3 次通常已指错方向。真眼比假眼多活 60 秒，两套账换眼要错开一轮。

5 条新定理：零覆盖先换分母；三人剧本关不上五项清单；例子是时间窗唯一越界处；分类表只能住口诀；2 分钟审计只买到 0.89 只假眼。审计 0 error / 0 warning / 1 info，页面 0.9.168。

第439轮：这一批的病型是「老口诀压着新判据」。matchups 仍 555，inference 349→354，tactics `teamfight.checks` 13→14、`objectives` 26→27，`teamfight.note` 473→687 字。

按上一轮 `meta.next` 的①做第八批，两组对象。A 组把 teamfight 的 5 条 principles 逐条对到 13 条 checks，五对全部命中：P1 对第 1／4／6 条、P2 对第 10 条、P3 对第 2 条、P4 对第 3 条、P5 对第 5 条加 objectives 第 20／21 条。没有一条口诀对应 checks 里不存在的新判据，说明口诀层是判据层的压缩索引、不是独立知识——它的价值在「先想起有没有先手」这个检索动作，不在判定。B 组把 objectives 第 17／18／19／25／26 并排读，查出一根时间轴上五个数各被重算一遍。

**口诀比判据老，就会一直念错的时序**：第 3 条口诀原文写「核心在对方控制交完或切入时开 BKB…别过早交」，与第 2 条「进入被控距离前一秒」方向相反。BKB 的免疫层只在被控前兑现，被控住的 2~3 秒既开不出也打不出，所以「等控制交完再开」等于把免疫层买在窗口之后。本轮按第 2 条改字面，旧句不留、不设双写法。另两处冲突只登记不改字：第 1 条口诀把「有控制」当开团许可（第 4 条：关键 CD 与买活才是许可），第 4 条口诀丢掉第 3 条的除法与买活修正。

**14.5 秒是减法，不是常数**：五个数是 30（兵波间隔）、15.5（背门宽限）、14.5（30−15.5 的空窗）、2610 血（180×14.5 的回填）、7 秒（塔防建筑免伤）。归属定为 30／15.5／7 归 rules 的 `lane-equilibrium`、`building-gating` 与 `backdoor-protection`、`glyph-of-fortification`；14.5 只归 objectives 第 17 条，2610 只归第 19 条，第 18 条只排塔防相位。理由很硬：14.5 在任何表里都不出现，它是差值；一旦版本改动兵波或宽限，四处只改一两处就会出现「14.5 + 15.5 ≠ 30」，而每条单独读都通顺。

**同一个「窗口」三种量纲**：第 25 条的「75% 占空比」是守卫在场 30 秒除以 CD 40 秒，与推塔窗口（15.5／14.5）、团战窗口（12~100、盾 300）不同义。拿 75% 去比塔防的 7 秒，会得出「塔防只盖住 9%」这种荒谬结论。

**失效条号会让归属无声蒸发**：第 12 条引「teamfight 第 9／18 条」，而这个板块从来没有第 18 条（434 轮 11 条、438 轮 13 条），单场口算只该走第 9 条；同条第七段还写「combos 的 timing 只引用 timings 的 phase 名」，436 轮实测 0/45 已否证，结论只记在 `decisions.note`、原文一直没改。两处都在同条追加【第439轮修正】段——改结论时也要改指针所在原文，只在别处登记「以某轮为准」不算修好。

5 条新定理：14.5 是减法不是常数；口诀层早于判据层就会保留已被否掉的时序；口诀与判据是同一批判据的两个分辨率；一个「窗口」三种量纲；失效条号让归属无声蒸发。审计 0 error / 0 warning / 1 info，页面 0.9.167。

第438轮：动作层复述判据层的数，是这一批唯一的病型。matchups 仍 555，inference 344→349，tactics `teamfight.checks` 12→13、`support_vision.checks` 14→15，`teamfight.note` 257→473 字、`support_vision.note` 447→660 字、`decisions.note` 5252→5651 字。

按上一轮 `meta.next` 的①做 quality-audit 第七批，两组对象。A 组是 teamfight 的 12 条 checks 对 decisions 的 18 条 branches，查出三处「动作层复述了判据层的数」：赢团收益的三步算式被顺风分支以口令写了第二遍；买活算式在 434 轮已判给 teamfight 第 4 条，分支第 18 条却仍完整重算 `⌊200+净值/13⌋`、480 秒、再死 +25 秒；兵线许可的 50% 与 180 血/秒在分支第 15／17 条与 teamfight 第 11 条各抄了一遍。B 组是 objectives 第 20／21／26 条对 support_vision 的 14 条 principles，两组真重复、两组分工。

**两个 30 秒，量纲不同**：principle 2 说目标眼「提前 30~60 秒」，objective 20 说防守侧「从兵进圈往回推 30 秒」。前者的 30~60 秒装的是反眼与走位的操作预算（真视 1050 对观察者 1600、拆一只眼要英雄打 2 下），与兵线无关；后者的 30 秒是波数——兵线 30 秒一波，往回推 30 秒就等于「上一波刚交汇」。混用的后果 objective 20 已经写明：进攻侧抢 4:50 档（全图辅助同时出门、反眼成本最低），防守侧若跟着这个 30 秒出门就撞进同一分钟，所以要推到 5:30 落位。

**赢团在开窗前就已经定价**：窗口＝最短复活（12~100 秒）或买活落地时间减回防路程，可拆量＝DPS×窗口−塔防 7 秒×尝试次数，再与塔的剩余血量比。三步里没有一步需要知道团战怎么打，只需要知道打完之后剩什么，所以「算不出可拆量就不打」是能在开团前一秒做出的判定；反过来，赢完再算，窗口通常已用掉一半——这也是顺风方必须拒绝无意义追杀的原因。

**买活一本账，三个读者，一个主人**：开团权限（第 4 条）、停团（第 18 条）、越塔计价（第 13 条）读的是同一本账，只是三个时点的投影。434 轮已判数值主人是 teamfight 第 4 条，但第 18 条的算式没撤——登记为「已归属未清理」，本轮在 reason 末尾加指针，只留「窗口内停输不起的团」。这类清理属文字手术，攒到一次做，不和归属体检混轮。

**盾只写 300 秒，兵线许可是布尔**：decisions 第 4 条写「5 分钟有效期」、objectives 第 26 条写「300 秒硬到期」，数学等价但「5 分钟」在本库已承载攻城波与昼夜相位，再兼指盾就让「还剩多久」有两个来源，口径定为 300 秒、字面待统一。另一件：兵线许可只是一个布尔（圈里有没有兵），拆塔动作只需要布尔与秒表两个量，50% 减伤、180 血/秒、15.5 秒重开全归 rules 的 `building-gating`，三处动作不再抄数。

第七批把 teamfight×branches 与 objectives 的视野三条都查完了，剩余可查的是 teamfight 的 5 条 principles 对自家 13 条 checks，以及 objectives 里「窗口排期」类（17／18／19／25／26）的彼此交叉。已归属未清理清单现在累计两处，加上 combos 的 20 套冷却账与「5 分钟／300 秒」字面，可以并作一次文字手术轮。审计 0 error / 0 warning / 1 info，页面 0.9.166。

第437轮：同一判据有两个入口，两处都对也会漂移。matchups 仍 555，inference 339→344，tactics `laning.checks` 10→11，`laning.note` 311→507 字、`draft.note` 2212→2484 字，items 的 `meta.source_note` 7449→8184 字。

按上一轮 `meta.next` 的①做 quality-audit 第六批，这次对象是 `laning` 的 10 条 checks 与 `draft.principles` 的 9 条之间的交叉，外加 `items.json` 与 `item_base.json` 的接口。交叉侧实测五组第二入口：视野换挡写在 L5 又写在 L9（1800 与 800 在 checks 里共 3 条），而 L9 本身又是 P6 的实例；摇摆位在 P2 又在 P7；BKB 在 P5 又在 P8④；经验归属在 L2 又在 L8；赢法与强势期在 P1 又在 P6。归属写进 `laning.checks` 第 11 条，五个主人是 L9、P7、P8④、L8、P1。同批还厘清一处口径不一：P3 说「先看对面是物理还是法系」，P8 说「全物理本身不是问题」——两句都对，但 P3 只是去 matchups 找 basis 的检索入口，判据在 P8。

**一件装备两套 id，缺别名表就静默落空**：`items.json` 用 slug（`black-king-bar`），`item_base.json` 用内部键（`black_king_bar`），两侧靠 `name_en` 对接，112 条里 109 条严格相等，3 条对不上——Eul's Scepter 在 item_base 叫 Eul's Scepter of Divinity，Observer Ward 只有 `ward_dispenser`，Greater Horn of Battle 无对应条目。任何「拿 items.json 的 id 去 item_base 取 attrib」的写法，对这 3 条返回空，既不抛异常也不报错。反方向同样成立：item_base 的 303 条里有 191 条在 items.json 里没有条目（有意为之，只收会推荐的 112 件）。

**达贡的 3000 与 7400 是等级，不是价差**：三处价格不一致有三种成因，处置完全不同。达贡 3000／7400 是档位差（一级 vs 五级合计，差的是四次升级）；永世之蔽 3800／3900 是状态差（官方 `ItemPurchasable=0`、`IsObsolete=1`，按历史总价留档）；散失之刃 2500／3850 是版本差（items.json 有 7.42 日志核对，item_base 是基线）。只有第三类才改数：把 7400 当买入价，达贡会被算成永不回本；把 3850 当现行价，散失会被算贵 1350。另实测清一条：`item_base` 303 条**全部没有 `name_zh`**，中文名只存在于 items.json，所以「两侧中文名一致性」在结构上无法双向核对，只能对官方逐条核，未核过的标 pending。

**同一判据有两个入口，两处都对也会漂移**：这十处没有一处内容错误，毛病在入口数量——读者按入口取数，两个入口各带各的边界，改一处就分叉，而且分叉是静默的，两段都自洽，只有并排读才看得见。判据只留一个主人，引用方只写可执行指令加 id：L5 只留「4:30~4:50 是最后压线窗」，P2 只留「后手 core 留 counter」，P5 只留伤害类型配比，P6 只留「交叉点之前不接团」。

**BKB 只有一本窗口账，赢法就是那条曲线**：P5 与 P8④ 共用 9→8→7 秒与 CD 95、且反复买新的不重置递减，所以对付 BKB 只有两条路——压在窗内，或越过窗口结算，两头都堆等于两头都不够长。P1 的三档赢法与 P6 的四刻度强势期也不是两个字段：选「拖后」就是承诺 40+ 之后越过对手，选「打前期」就是承诺 15 分钟前完成交叉，标签只是曲线的名字，冲突时以曲线为准。

第六批把 laning×draft 的交叉与装备接口都查完了，剩余可查的交叉是 `teamfight` 11 条对 `decisions.branches` 18 条、以及 `support_vision.principles` 对 objectives 的 20/21/26 三条，可出第七批。审计 0 error / 0 warning / 1 info，页面 0.9.165。

第436轮：5:00 这一分钟有五个主人，一个常数不该有五个入口。matchups 仍 555，inference 334→339，tactics `decisions.checks` 24→25，`decisions.note` 4495→5252 字、`draft.note` 1697→2212 字。

按上一轮 `meta.next` 的①做 quality-audit 第五批，这次对象是 `timings` 22 条内部的 5:00 档，以及 `draft.combos` 45 套的字段口径。timings 侧：22 条里 17 条与 5:00 相关，同一批事实各有 5~7 个入口——「每 10 波一辆攻城车」3 处（11/17/20）、「攻城车」5 处、「1800」5 处、「800」7 处、「300 秒」4 处、「360 秒」4 处。归属写进 `decisions.checks` 第 25 条：战略供给网格归 11、夜×车奇偶重合归 17、gcd 与重叠税归 20、翻转前 10 秒落位归 19、夜段 300 秒预算归 16、换坑归 13、第一夜双窗归 6；其余条目只引 id 不再重算。

**三套网格要到 210 分钟才三合一**：攻城 5 分钟、观察者 6 分钟（360 秒）、哨兵 7 分钟（420 秒），lcm(5,6)=30、lcm(5,7)=35、lcm(6,7)=42、lcm(5,6,7)=210。常规局除起点外三者永不同刻，能撞的只有 30（车+观察者）、35（车+哨兵）、42（两套眼）三个两两重合点。所以三张表各排各的：不必为了让眼位、清眼与攻城波落在同一分钟而互相挪动。

**一条定理被两成组合引用就不再承重**：45 套共 217 次 premise 引用、98 个唯一 id，平均 4.82。头部 four：first-move-value 13/45（28.9%）、bkb-buys-tempo-not-immunity 10/45、cooldown-is-the-real-permission 与 disable-taxonomy 各 9/45。出现 9 次的定理最多把目录缩到 9 套（区分力 0.8），出现 13 次的只剩 13 套（0.71）；一条组合若 4~6 条 premise 里头部占三条，它的推导等于没有专属前提。新规：每条至多 1 条头部泛用定理，至少 1 条专用定理当检索键。

**timing 只能装一种东西**：45 套里 25 套的 `timing` 是窗口区间（8 种，10-20min 至 30-50min），20 套是平均 84 字的冷却账（例「钩爪 30~60 秒、齿轮 15~21 秒、耀 15~55 秒、指 30~110 秒」）。混装后按窗口检索只命中 55.6%，且冷却账与 `execution` 重复，改一处就分叉。定为窗口留 `timing`、冷却数字一律进 `execution`；存量 20 套只搬文字、不改 id。同时更正 434 轮的表述：combos 的 `timing` 实测 0/45 使用 `timings` 的 phase 名，用的是自定窗口区间。

**共享两个英雄不是重复**：45 个三元组零重复，共享 ≥2 英雄的 5 对（幽鬼+宙斯、宙斯+先知、育母蜘蛛+先知、斧王+全能、血魔+裂魂人）逐对核 `win_condition` 各差一件事——视野血线 vs 处决临界 12/13/14%、英雄三路分带 vs 召唤物换塔、反物理 vs 纯伤打抗性、夜视抓人 vs 位移折伤。判为不合并、只写边界；真正的重复判据是 `win_condition` 同义，本库目前一对也没有。

第五批覆盖 timings 的 5:00 档与 combos 字段口径，查出的重复登记为：攻城车供给三处、视野 1800 五处/800 七处、夜段 300 秒四处、眼寿命 360 秒四处、20 套 `timing` 冷却账与 `execution` 二义。审计 0 error / 0 warning / 1 info，页面 0.9.164。

第435轮：地图结构这一簇的四个数各归一条，剩下的是「停一秒值多少」。matchups 仍 555，inference 330→334，tactics `decisions.checks` 23→24、`support_vision.checks` 13→14，`decisions.note` 4325→4495 字。

按上一轮 `meta.next` 的①做 quality-audit 第四批：objectives 26 条里第 9/10/13/14 都在算「地图结构值多少」，第 22/23 是同一条护盾次序的两次表述；再把 support_vision 的 14 条 principles 自己两两对照。两批归属分别写进 `decisions.checks` 第 24 条与 `support_vision.checks` 第 14 条：一塔「值多少」归 obj 9（眼区平移归 support_vision 第 9 条、允许条件归其 check 7）、肉山坐标与双生门归 obj 10、兵营不可逆归 obj 7 而兵营→T4 护甲归 obj 13、4900 与 1.58 只在 obj 14 推一次（obj 16 引用）；护盾 22 写完整判据、23 只当三分支索引，后续新分支往 23 加编号。

**每座兵营是一块固定切片**：armor-formula 的伤害系数 1/(1+0.06A) 取倒数就是有效生命乘数 1+0.06A（effective-hp 同一式）。兵营每座 +4 甲、上限 24，于是 6 座全在时乘数 2.44，破到 20 甲是 2.20、16→1.96、12→1.72、8→1.48、4→1.24、全破 1.00。绝对值上每拆一座都恰好削 0.24×基础血的有效生命，跟剩几座无关；相对值却从 9.8% 涨到 19.4%，越往后越值钱。法术与纯粹不吃护甲，乘数恒 1.00——所以「他们还得先破兵营」这句话只对物理队成立。

**盾期恰好一次换坑**：不朽盾 300 秒，昼夜相位也是 300 秒，而 15:00 后肉山每次翻转就换坑（白天夜魇坑、夜晚天辉坑）。两个 300 相等，说明 15:00 之后每个盾期内必有一次换坑，不多不少；而重生窗 8~11 分钟是 1.6~2.2 段相位，不成整数比，所以连续两次打坑的坑位之间没有默认关系，每次都要现场读时钟。15:00 之前 pit_rule 明写不换坑，那段只按初始坑站位（初始坑在哪仍 pending）。

**停手一秒还掉一条反补线**：反补线是血量的 10%（一塔 180、二塔 250），无兵自愈是固定 180 血/秒，相除就是停手预算——一塔 1.00 秒、二塔 1.39 秒。把一塔压到 180 血后停手 1 秒，它回到 360 血，反补窗口当场关闭。守方因此不必打赢团战，只要让判定圈里的小兵消失 1~1.4 秒，塔就自动脱出反补窗口并恢复 50% 减伤。

**攻城波与换坑共用一张网格**：攻城车自第 11 波（5:00）起每 10 波＝5 分钟，时刻 5+5k；换坑也是 5+5k。两张网格全等，夜段 5+10k 只是隔一个取的筛选（434 轮已证夜袭波是攻城波的一半）。于是辅助的出门只有一档 4:50/9:50/14:50，一趟要同时服务「下一片要打的塔」与「当前/下一个坑口」，不能拆成两个时刻。

第四批归属体检覆盖 objectives 结构簇与 14 条 principles 内部，查出的重复登记为：目标眼提前量 30~60 vs −30~90、肉山 480+180 两处、4:50 深眼三处、眼深跟塔线三处、反眼成本两处、2 分钟审计两种粒度。审计 0 error / 0 warning / 1 info，页面 0.9.163。

第434轮：一个「能不能开」其实是三个问题。matchups 仍 555，inference 326→330，tactics `teamfight.checks` 11→12，`decisions.note` 4139→4325 字。

**三问三输入**：团战前要答的是三个问句，输入集合互不相交。「能不能开」看关键 CD 与对方买活（480 秒冷却、⌊200+净值/13⌋）；「开了抓谁」看控制作用面（点控／范围控／沉默），和 CD 全好无关；「开成能赚多少」看 min(最长复活 12~100 秒, 买活后到场)。三者之间没有换算关系，合成一条就会用最顺手的输入去答另外两个问：用人头数代替 CD、用「谁最脆」代替击杀速率、用「我们人多」代替「对面能不能买活」。所以归属明确到条：第 4 条答能不能开、第 1 条答抓谁、decisions 第 4 条答赚多少。

**夜袭波是攻城波的一半**：攻城车自第 11 波（5:00）起每 10 波＝5 分钟，时刻集合 5+5k；昼夜 10 分钟一轮、5:00 首夜，夜段起点 5+10k。后者是前者的子集，比例 1:2、共同周期 10 分钟。所以 10:00 / 20:00 是攻城波但天已亮，视野不会掉到 800——把两张表压成一张「5:00 该做什么」，就会在这两分钟按夜袭布眼，把哨兵预算花在没有视野劣势可用的时段。判据便宜到一句话：这个时刻模 10 是 5 还是 0。

**分类表属于 BP，对局只剩贴标签**：四种零化方式（百分比减伤／实例格挡／概率归零／时间窗免疫）是 BP 期工具，那时装备未定、四种都可能出现；进对局后防御形状已被对方装备锁死，再跑分类表没有信息增量，只是把决策时间花在重算上。对局里唯一剩下的动作是贴标签＋调动作，两层输出粒度也不同：BP 输出「选谁」，对局输出「打不打、用什么打」。

**换线要付两波过渡费**：兵线位置是「小兵存活时间差」，把一路的兵拉走会让差值先朝反方向走，所以换线至少要两波（60 秒）才回到能安全吃经验的状态。收益＝经验差×剩余对线时间，于是截止时刻落在 8:00 附近——之后只剩不到 120 秒，扣掉过渡费几乎不可能回本。走位秒数未登记（pending），所以只给定性边界。轻版本是不换核心、只让辅助去拉野封野，一口气把 60 秒降到一次拉野的十几秒。

第三批归属体检覆盖 teamfight 11 × laning 10 × draft.principles 9 × combos 45，查出七组第二入口，写进 `teamfight.checks` 第 12 条：先手三问三入口、兵线许可三单位（laning 第 3 是布尔、teamfight 第 11 是 15.5 秒秒表、decisions 第 9 是 4000/900 半径）、拉野封野换线分工、5:00 三张表、零化分类归 draft 第 8、伤害配比 BP 与单场分层、combos 只答「谁接谁」且 timing 只引用 phase 名。审计 0 error / 0 warning / 1 info，页面 0.9.162。

第433轮：窗口是三只时钟，只有一只是我方的。matchups 仍 555，inference 322→326，tactics `decisions.checks` 22→23、`objectives` 25→26、`decisions.note` 3928→4139 字。

按上一轮 `meta.next` 的①做 quality-audit 第二批：把这轮之前从没合并体检过的 decisions 22 条、objectives 25 条、timings 22 条按「窗口 / 排期 / 止损」三类交叉对照。查出六组重复表述与一处同名不同义，归属表写进 `decisions.checks` 第 23 条：窗口长度口径归 check 4、兵线 15.5 秒归 objective 17、盾 300 对肉山 480 归 check 13、眼时刻表归 timing 21/22（当量 644 与 620 各算一次）、净效率归 objective 16 而门槛表归 check 10、不可逆性排序归 check 14。这一批的收益是把「同一个数只能有一个出处」从口号变成可查的表。

**4900 双义（本轮最值得记的一条）**：二塔 2500 血 16 甲，EHP = 2500×1.96 = 4900；判定圈倒掉一座 T2 时 4000+900 也是 4900。同一个数、两张账、方向相反——血量当量越大攻方越亏，判定半径越大守方越亏。裸写「4900」在两句通顺的话里就能把结论讲反，所以本轮把它定理化成「报数必须带单位」。

**窗口所有权**：复活 12~100 秒与买活（200+净值/13、480 秒冷却、再死 +25 秒）是对方的开关，盾 300 秒是硬到期，能被我方挪动的只有兵线起点。于是「窗口不够长」在算术上无解，「打得更快」也不延长窗口、只提高兑现率——要延长就得清线拉野把兵压上去。objective 26 就是这条的落地版。

**节拍与寿命**：观察者 360 秒对 5 分钟节拍 = 每轮付 16.7% 重叠税；改成 6 分钟（哨兵 7 分钟）重叠归零，代价是相对翻转每轮漂 60/120 秒。两种便宜不在同一处，所以进攻按翻转排、防守按寿命排，两套网格同局并存。

**塔防 7 秒按位置计价**：空窗 14.5 秒被切成两段，前 7 秒本来就在 50% 减伤 + 180/秒自愈下打不动，免疫放这里边际收益趋零；后 7 秒贴着下一波兵，才换得掉一次反补线。攻方对应动作是「先逼出来」——免疫是 2 点次数资源，骗掉一次就少一次。

边界照实标注：本轮新增两条 pending——买活是否已交只能靠观察报点（本库不登记对手经济），兵线从视野边缘到塔下的秒数仍未登记，所以窗口排期只做事件级（「兵进圈」），不写「T-12 秒」。审计 0 error / 0 warning / 1 info，页面 0.9.161。

第432轮：回蓝是税单的乘数，不是减项。matchups 仍 555（本轮修的是旧边），inference 319→322，tactics `support_vision.checks` 12→13、`objectives` 24→25、`decisions.note` 3586→3928 字。

按 backlog.meta.next 的②查「施法税 × 回蓝」，顺手把③的质量审查做完。触发点是复核帕格纳对光法这条旧 resource 边：它把「查克拉魔法 0 蓝」读成了「不触发幽冥守卫」，而这个读法是错的。

**两处口径修正**：①守卫持续 21/24/27/30 秒（旧文写 25 秒）、生命 3~6 格、CD 40、蓝 75/100/125/150；②守卫的结算是「任何施法」先计 110 点基础伤害、再叠加 1.6× 该次蓝耗，所以 0 蓝施法只免掉乘数项、不是免税单——光法每 11 秒刷一次查克拉就是 10 点/秒的常驻税（12 甲上折 0.5814 ≈ 64 点实伤）。

**回蓝是乘数**：把结算写成 T(c) = 110 + 1.6c，一段 M 点蓝按平均单次蓝耗 c 花完，事件数 M/c，总税 = M·(1.6 + 110/c)。同样的 300 蓝：c=120 拆 2.5 次交 755（2.52 点/蓝）、c=75 拆 4 次交 920（3.07）、c=200 拆 1.5 次只交 645（2.15）；查克拉 4 级自身回 390 蓝（+30%），按 c=120 再花掉又是 ≈983 点。结论反直觉但在式子里：在按次计税的体系里回蓝越勤、税越重，减税只能靠减少施法次数或把蓝集中到一次高蓝耗的施法上。

**0 蓝最贵、减 CD 也加税**：T/c = 110/c + 1.6，c→0 时发散，所以 0 蓝技能是全体系每点蓝最贵的施法；反向 c=300 时只有 1.97、c=1000 也只 1.71，高蓝耗大招是最便宜的载体。减 CD 同理：查克拉 −2.5~5.5 秒把 CD 12 秒变成 6.5 秒，频次 5→9.23 次/分（+84.6%），多出来的施法在守卫 75% 占空比（30/40）里有 0.75 的概率落在 1400 圈内，税按同一比例上升。

三条定理：`a-refill-pays-the-tax-per-cast-so-refilled-mana-costs-more-not-less`、`a-zero-cost-cast-is-taxed-by-the-flat-base-so-cheap-spam-is-the-most-expensive-mana`、`cooldown-reduction-buys-more-tax-events-so-it-multiplies-the-bill`。质量审查侧把 12 条 `support_vision.checks` 与 14 principles、24 objectives、22 `decisions.checks` 逐条对照，查出四组重复表述并把归属表写进 checks 第 13 条：①「每 2 分钟审计」节拍归 principle 13、三步填写口径归 check 8；②反隐三问的排序归 objective 24、占空比口径归 check 11、锁窗比归 check 12；③防守眼排期的触发器归 objectives 20/21、反眼/夜眼/眼深/错峰归 checks 4/5/7/10；④插眼时刻档位归 timings 19~22、「这只眼回答哪个决策」归 check 2。回蓝计价单独落 objectives 第 25 条。

边界写成 pending 不计账：守卫对召唤物/幻象施法是否同样计税未登记；这条旧边的统计只有 n=20（帕格纳 60.0% 对自身 49.6%，反向光法 40.0% 对 55.63%），只能作机制示例。审计 0 error / 0 warning / 1 info，页面 0.9.160。

第431轮：反隐的三道计价——占空比 / 锁窗比 / 双向性。matchups 552→555（vision 39→42），inference 316→319，tactics `support_vision.checks` 10→12、`objectives` 23→24；`timings` 22、`decisions.checks` 22、items 112、rules 65 未动。

前几轮把防御拆成次数型、阈值型、空间型、数值型，vision 一直停在 39 是最薄的 basis。这一轮没有继续找「谁反隐谁」，而是先问一个更基础的问题：反隐到底值多少？答案是三条边全部小 delta（+1.84 / +4.55 / +2.08pp）——反隐不产生击杀，它只关闭一个窗口。

**占空比**：同一条 25 蓝 / 5 秒 CD / 18 秒持续的锁定真视（侵蚀雾霭），值多少完全看对手的隐身占空比与它承担什么。编织者缩地 4/6 = 66.7% 且是输出前置 → +8.13pp；沙王沙尘暴 16/40 = 40% → +7.73pp；克林克兹骨隐步 35~45 秒 / CD 18~24（接近 100%）但攻击即破、隐身期不产出 → 只 +3.54pp；森海飞霞诱敌奇术 6/30 = 20% → +1.84pp；米拉娜月之暗面团队隐身 → −13.32pp，按 1/5 覆盖折价。

**锁窗比**：时间结界 4.75 秒 ≥ 缩地 4 秒，那 4 秒里缩地的价值是恒为 0 而不是打 45% 折扣（定身把 550 移速的有效值压到零，且明文显形）。但结界占空比只有 4.75/145 ≈ 3.3%，常驻压制得换尺子：时间膨胀 −60% 冷却速度把缩地 CD 6 → 15 秒、占空比 66.7% → 26.7%。

**双向性**：真视依附持有者自身视野。野地奇袭明文「眩晕期间视野降低至 0」，1.4~2 秒把 18 秒的雾霭挖掉 7.8%~11.1%（仍够用，所以只值 +1.84pp）；夜间 800 视野则会让 1050 的真视圈伸出持有者视野之外，必须准备第二个来源。

三条对位边：①`slardar counter hoodwink`（vision，n287，本轮最大样本最小 delta）——雾霭 25 蓝 / 5 秒 CD / 18 秒持续折合 1.4 蓝每秒的常驻锁，负甲倍率 −8 甲 1.324 / −14 甲 1.457 / −20 甲 1.545，而她的逃逸靠无冷却的密林奔走 +20%~32% 移速；②`faceless-void counter weaver`（vision，n53）——结界 500 半径 4.75 秒、隐形显形、定身，时间膨胀 700 半径再 −60% 冷却速度；③`ringmaster counter kez`（vision，n123）——聚光灯 3 束 / 275 半径 / 45% 落空 / 隐身显形，打掉的是位移型隐身的起手条件。

三条定理：`a-single-target-revelation-is-priced-by-the-share-of-the-invisibility-spent-hiding`、`an-escape-window-shorter-than-the-lock-window-is-worth-zero-not-discounted`、`revelation-is-bidirectional-so-a-zero-vision-window-switches-the-detector-off`；配套 `support_vision.checks` 10→12 与 `objectives` 23→24（占空比 → 锁窗比 → 双向性）。弃用三处：zeus→hoodwink（n86 −0.08pp 中性）、spirit-breaker→clinkz（n55 +16.54pp 但冲刺的 400 只是普通视野而非真视）、weaver/drow 对树精（反向）。边界写成 pending 不计账：聚光灯持续秒数未标头、渡鸦之纱弱驱散能否清除聚光灯落空、结界与膨胀的层数在冻结状态下是否继续叠。审计 0 error / 0 warning / 1 info，页面 0.9.159。

第430轮：数值型护盾的后三支——有斜率 / 有回补 / 有税。matchups 549→552（resource 41→43、physical 65→66），inference 313→316，tactics `decisions.checks` 20→22、`objectives` 22→23；`timings` 22、items 112、rules 65 未动。

上一轮把护盾统一成「预算」：兑现量 = min(额度, 窗口累计来伤)，额度是常数。这一轮补三支额度不是常数的形状。

**有斜率**：共鸣脉冲（虚无之灵，500 半径、CD 18、持续 10 秒、130 蓝）的伤害护盾是「基础 40/60/80/100 + 每命中一名敌方英雄 50/70/90/110」，即额度 B(n) = 100 + 110·n。单挑 210 → 吞吐 11.7 点/秒，五人团 650 → 36.1 点/秒，比值 3.10，每多一个英雄的边际吞吐 110/18 = 6.1 点/秒（+52.4%）。冷却与持续都不随 n 变（占空比 55.6% 恒定），所以斜率只进吞吐、不进占空比——于是反制方向与小额度护盾相反：堆伤害只改 min() 的第二项，改不了额度项，唯一有效的动作是把 n 从 5 压到 2（额度 650→320、吞吐 36.1→17.8）。

**有回补**：护卫术（玛西，共用全伤害护盾 120/180/240/300、7 秒、CD 21~18、60 蓝）多出一项「玛西攻击英雄时造成伤害的 30% 回补护盾」。于是 B_eff = 300 + 0.3 × 窗口内对英雄输出：满盾门槛 300 ÷ 0.3 ÷ 7 = 143 英雄 DPS，300 DPS 时 930（面板 3.1 倍），500 DPS 时 1350。输入就是输出，所以减攻即削盾——火焰气息 −32% 攻击力把回补系数压到 0.204、门槛升到 210 DPS、天花板掉到 728；再靠 2.4 秒眩晕断掉窗口，B_eff 直接退回 300 裸值。怒拳破 +1150 攻速会被 700 上限截断，因此 930 是上界不是承诺；打小兵/建筑不回补，盾只在贴人时才有意义。

**有税**：把「施法」本身当可计价事件。两种税制并存——按次固定（奥术诅咒 40/秒 × 每次施法 +2 秒 = 80 点/次，与蓝耗无关）与按蓝耗比例（幽冥守卫 110 + 1.6×蓝耗、1400 攻击距离、存续 21~30 秒、CD 40）。干扰者四个满级技能代进去、乘 75% 魔抗：风雷之击 130 蓝 → 238.5、动能力场 70 蓝 → 166.5、恶念瞥视 115 蓝 → 220.5、静态风暴 225 蓝 → 352.5；一次团战 5 次施法 = 1216.5 魔法伤害，施税方一个技能都不用交，叠一层衰老（魔法易伤 40%）就是 1703，30 秒窗口按冷却满打 1894.5。税率近似恒为 1.6×0.75 = 1.2 加每跳固定 82.5，所以「换低蓝耗技能」反而更贵：130 蓝风雷换成两个 70 蓝力场，税单 238.5 → 333。正确解法是「少放」：5 次压到 2 次，税单 1216.5 → 405。

三条对位边：①`pugna counter disruptor`（resource，n62 58.06% +8.46pp；反向 41.94% 对 47.40%）——沉默关不掉已落地的守卫，电磁排斥只在 400 半径内触发而幽冥爆轰也是 400 半径；②`silencer counter lina`（resource，n69 63.77% +16.43pp；反向 36.23% 对 48.44%）——12 秒窗口 4 次施法把诅咒拉到 14 秒 560 魔法，遗言 240 + 2.5×智差且沉默 6 秒，全领域静默 6 秒，智慧之刃 10 次窃 50 智力 = 600 蓝 + 6.25% 魔抗；莉娜唯一正解是腾焰斗篷（40% 魔抗，25 秒 CD 对 16 秒 CD，每两轮只有一轮有），且必须「先神灭斩再被沉默」；③`marci counter dragon-knight`（physical，n58 60.34% +11.53pp；反向 39.66% 对 49.15%）——回补型对「减攻 + 断窗」最敏感，古龙形态的 +350 射程与 +40% 移速则是把玛西的 7 秒窗口拉空的答案。

三条定理：`a-shield-can-have-a-slope-not-a-size`、`a-cast-is-a-taxable-event-and-the-tariff-is-priced-per-mana`、`a-refilling-shield-is-priced-by-the-attackers-output`；配套 `decisions.checks` 20→22 与 `objectives` 22→23（常数额度先磨、有斜率先散、有回补先减攻）。弃用两处：ogre-magi 烈火护盾（85% × 3 次实例，n≥50 候选全是多次小段或不吃护盾，机制反向）、bounty-hunter 追踪术想补 vision 边但 n≥50 候选仅 8 个且无隐身目标。边界写成 pending 不计账：帕格纳 base_int 未登记（电磁排斥反弹不折算）、生命汲取引导距离、莉娜蓝池、遗言智差是否含装备智力、龙血 +2/+2 是否随等级成长、护卫术 30% 回补是否吃治疗增益。审计 0 error / 0 warning / 1 info，页面 0.9.158。

第429轮：把「数值型」防御正式改成预算制——matchups 547→549（physical 64→65、sustain 60→61），inference 310→313，tactics `decisions.checks` 18→20、`objectives` 21→22；`timings` 22、items 112、rules 65 未动。

前三轮把防御拆成次数型、阈值型、空间型，这一轮补最后一块：**数值型**（作用域内固定吸收量）。统一口径是「护盾不是墙，是预算」——兑现量 = min(额度, 窗口累计来伤)，与单段形状只在 r = 单段/额度 ≈ 1 处相关：r ≪ 1 时每段全额被吃但要 B/h 段才凑满额度（窗口总量不够就浪费余额）；r ≈ 1 时一次实例清空额度、窗口剩余时间完全裸奔（持盾方最差）；r > 1 时吸收率固定为 1/r 但一次兑现满额（攻击方效率最高）。

两条对位边：①`abaddon counter lion`（sustain，n56 69.64% +18.75pp）——无光之盾满级 210 点全伤害吸收 / 12 秒持续 / 7 秒冷却，占空比 171% 等于常驻，平均吸收预算 30 点/秒；祸乱之源一侧全是长冷却单段魔法，按 25% 魔抗折算后投送速率 225/11 + 600/110 ≈ 26 点/秒，一个人打不空这面盾；尖刺 225 对 210 是吸收率 93.3%、穿透 15，死亡之指 600 对 210 是 35%、穿透 390，但 110 秒冷却加 600 蓝撑不住连放。②`templar-assassin counter crystal-maiden`（physical，n127 60.63% +11.37pp）——冰川护体把施法蓝耗的 30% 转成物理盾（0.3 点盾/点蓝、8 秒窗口，满打满算 930 蓝换 279 点），折光是 180 点/95 蓝 = 1.89 点盾/点蓝，效率 6.3 倍且占空比 121%；两种护盾对单段的响应相反（折光整段吸收、冰川护体线性扣减），于是「先用免蓝普攻磨掉 279 点盾、再交隐匿 −8 甲 1.324 倍」成为唯一正确次序。

三条定理：`a-flat-absorption-shield-is-a-budget-not-a-wall`（四种形状的边际单位互不通用；减甲、加攻、削魔抗只改单段不改额度，收益被推迟 τ ≈ B/ΔDPS）、`a-shield-s-throughput-is-budget-divided-by-cooldown`（无光之盾 30 点/秒 > 护卫术 16.7 > 折光 12.9 > 共鸣脉冲 11.7；额度大 43% 的护卫术吞吐反而低 44%，还有 61% 时间没有盾）、`mana-shield-prices-health-in-mana-so-burning-mana-is-true-damage`（98%×2 = 每点蓝 1.96 点有效生命，烧蓝即真伤、回蓝即吸收速率上限）。配套 `decisions.checks` 18→20（先量单段÷额度、再用额度÷冷却比 DPS）与 `objectives` 21→22（进攻次序：先用免蓝段填满额度再投入爆发）。

弃用三处（机制与统计反向一律不落）：`marci counter slardar` 统计 +13.69pp，但 −20 甲后深海重击 200×1.5455 ≈ 309 恰好一次清空 300 点共用盾、之后窗口裸奔；`void-spirit counter zeus` +25.53pp 里共鸣脉冲只吸物理、宙斯全魔法，护盾贡献严格为零；`void-spirit counter dragon-knight` +13.30pp 同理，单挑 210 点盾对持续普攻覆盖率只有个位数百分比。边界写成 pending 不计账：无光之盾强驱散能否解妖术、回光返照「单次伤害跨越临界是否先触发再结算」、冰川护体 30% 是否含大招与物品蓝耗、灵能之刃飞溅的纯粹标注、魔法盾 98% 是否覆盖纯粹伤害。审计 0 error / 0 warning / 1 info，页面 0.9.157。

第428轮：把「防御」正式收成四种形状，各配一个计价单位——matchups 543→547（physical 62→64、damage-type 52→53、aoe 79→80），inference 308→310，tactics `decisions.checks` 16→18；`timings` 22、`objectives` 21、items 112、rules 65 未动。

前两轮分别做完「次数型」与「阈值型」，这一轮补上两块空白：**次数型在护甲侧**与**空间型**。四种形状的计价单位互不通用——次数型（活性护甲、折光）值 = 收到的实例数；阈值型（海妖外壳、回光返照）值 = 单次实例是否越过临界；数值型（烈火罩、魔法盾）值 = 作用域内的吸收量；空间型（热血竞技场、动能力场）值 = 必须穿越边界的输出占比。

四条对位边：①`bane counter timbersaw`（damage-type，n54 66.67% +12.26pp）——活性护甲每挨一次物理攻击 +1 层、英雄攻击 +4 层，上限 10/20/30/40，满层 +4/+10/+18/+28 甲与 +5/+12/+21/+32 恢复每秒；但祸乱之源几乎不出普攻、技能全纯粹，层数永远停在个位数，而护甲对纯粹严格为 0，一整套满层收益在这次对局里从未被供给过。②`timbersaw counter natures-prophet`（physical，n107 61.68% +13.01pp）——自然感召 2/3/4/5 个树人、丛林之魂 300 半径内乘 2，一次施法就是 4~10 个物理攻击源直接喂甲；按 4 层/英雄攻击折算，3/5/8/10 次英雄普攻即封顶，此后每一次额外攻击的边际收益是 0。③`mars counter terrorblade`（aoe，n71 56.34% +9.83pp）——竞技场 550 半径 / 5.5 秒只挡「必须穿越边界」的输出；恐怖利刃本体近战、魔化后 450/500/550/600 射程全部 ≤ 550，站圈内时税基 100%，分身（惑幻 25%~40%、倒影 30%~75%）同样被拦。④`clinkz counter ember-spirit`（physical，n111 57.66% +5.27pp）——烈火罩吸收 60/140/220/300 且只吃魔法，对物理严格为 0，而灰烬之灵基础护甲 0；弓手整套输出（灼热之箭/扫射/炽烈火雨/烈焰之军/死亡契约）全在物理侧，300 点魔法吸收兑现的 EHP 是 0。

两条定理：`a-counting-defense-can-only-count-the-instances-it-receives`（次数型防御的价值曲线是「0 段—爬升段—封顶段」的分段函数，伤害总量只决定爬升段的斜率，既不能单独决定起点也不能决定终点；两端都让「打得更多」失效）、`a-boundary-defense-is-priced-by-the-share-of-output-that-must-cross-it`（税基 = 投射物输出占比 × 目标在圈外的占比，再乘窗口占空比 5.2%~6.5%；600−550=50 这一个差值就足以把税基在 100% 与 0 之间翻转）。配套 `decisions.checks` 16→18：先给对手的防御贴形状标签再决定投哪种伤害、按次数计的防御先数「能交付的实例数」而不是「打多少伤害」。

三处口径写成边界不计账：竞技场是否对技能投射物与普攻同口径（只按普攻计账）、烈火罩 70% 吸收与 60/140/220/300 累计上限的先后（只按「对物理 = 0」计账）、树人攻击间隔未登记（不给 DPS 换算）。四条边 n 分别为 54/107/71/111 全部 ≥50，正反行互补到 100%。审计 0 error / 0 warning / 1 info，页面 0.9.156。

第427轮：把「防御」也拆成两套结算口径——次数型护盾与阈值型强驱散——matchups 539→543（physical 61→62、sustain 59→60、mobility 71→72、damage-type 51→52），inference 306→308，tactics `timings` 20→22；`objectives` 21、items 112、rules 65 未动。

上一轮把「反隐」拆成「面积×占空比」与「路径宽度÷2R」两套定价，这一轮对「防守」做同一件事：**按次数计的防御**（折光 3/4/5/6 层 × 30，描述写明「单次伤害超过剩余护盾时该次全部吸收」）与**按阈值计的强驱散**（海妖外壳临界 600/550/500/450、触发伤害重置间隔 7 秒）都不按「总量」结算，只按「单次实例的大小与频率」结算。于是最便宜的破法不是打得更重，而是打得更密：把实例频率记为 f，次数型防御的有效时长 T = 层数 ÷ f——3 秒一跳（刺针扫射 CD 3、35 蓝、700 半径）时 3~6 层只剩 9~18 秒，而折光窗口本身 17 秒；每秒一跳的 DoT 场地（疯狂生长每秒 95、800 半径）则把它压成 3~6 秒。

四条对位边：①`bristleback counter templar-assassin`（physical，n71 57.75% +11.46pp）——圣堂的全部坦度挂在按次数结算的折光上，钢背兽恰好是「最高频次、最低单价」的供货方：一次 25 点的刺针与一次 300 点的灵能之刃消耗同一层，超出部分不溢出；而圣堂赖以站桩的隐匿要求静止不动，静止目标正落在 700 半径刺针里。②`treant-protector counter tidehunter`（sustain，n93 65.59% +4.48pp）——潮汐的免控只有海妖外壳这一条通道，而 95 每秒 × 4 秒＝380 越不过满级 450 的临界，5 秒档 475 也要到第 5 秒才越线，前 4 秒的缠绕、缴械、禁跳禁隐身全额交付；活体护甲的首击格挡 60~120、每次衰减 20 又正好吃在潮汐物理 AoE 的峰值上。③`batrider counter bristleback`（mobility，n74 67.57% +14.49pp）——火焰飞行 15 秒的飞行让纯近战追不上，10 层燃油把转身速度削 55%，而钢毛后背的方向性减伤（侧面 8%~20%、背面 16%~40%）按「面向」判定，转身被压死等于背面减伤作废；枷锁 2.25~3.25 秒再把绞肉机搬出阵型。④`bane counter axe`（damage-type，n77 70.13% +15.72pp）——斧王的坦度是「护甲形状」的，狂战士之吼再加 12~15 甲；祸乱之源整套输出几乎全是纯粹伤害，而 20 甲系数 0.4545、35 甲 0.3226，纯粹等价 2.20~3.10 倍物理，满级魔爪 11.5 跳合计约 1725 纯粹。

本轮把三处口径写成边界而不计入数值账：折光「整实例吸收」与「每层 30 点、超出照吃」两种读法并存（只有前者支持上面的秒数换算，两种读法都不支持圣堂在 17 秒里安全站桩）；钢毛后背的临界 275/250/225/200 是单实例还是短窗口累计未明确（若按累计，满层燃油下的普攻可能越线）；嘲讽能否打断持续施法、魔爪与黑皇杖的交互公开文本未写明，**不确定就标边界，不据此计账**。

两条定理：`a-charge-count-defense-is-a-timer-not-a-shield`（次数型防御的 EHP 是频率的函数而不是常数，正确描述是「一个会被打断的倒计时」）、`a-threshold-dispel-is-priced-by-the-single-instance-not-by-the-total`（阈值型强驱散的收益 = P(窗口内累计 ≥ 临界) × 能挽回的控制时长，在每秒一跳的形状下 P 直接归零，所以在这条线上堆魔抗是负收益）。

两条 `timings` 把上一轮 `objectives` 里散在 note 的「几点换」抽成可执行档位：防守侧观察者按 **6 分钟**（5:30 / 11:30 / 17:30 / 23:30，与 360 秒寿命严丝合缝，重叠税从 16.7% 归零，代价是相对 5 分钟翻转每轮漂 60 秒、第 5 轮绕回）、哨兵按 **7 分钟**（6:30 / 13:30 / 20:30，与 420 秒寿命严丝合缝）；两套网格的最小公倍是 42 分钟，也就是每 42 分钟才重合一次——这正是上一轮「哨兵再错开 60 秒」的可执行版本。审计 0 error / 0 warning / 1 info，页面 0.9.155。

第426轮：技术宅三条边，并把「反隐」拆成两套互不相干的定价系统——matchups 536→539（vision 38→39、aoe 78→79、sustain 58→59），inference 304→306，tactics `objectives` 19→21；`timings` 20、items 112、rules 65 未动。

本轮真正新增的是一个视角：真视按「面积 × 占空比」计价（第425轮），而**触发式威胁按「路径宽度 ÷ 2R」计价**。感应地雷隐形且「不被真实视域检测」，判定不是「被看见」而是「敌方单位进入 500 生效范围并停留 1 秒」——于是对明文不吃反隐的目标（斯拉克暗影之舞开启后「不会被反隐手段发现」），把真视从 1050 抬到 1600 的边际收益严格为 0。一条 1000 宽的走廊要 2 枚 500 半径雷才封满，三枚同段叠加把穿过成本抬到 900~1575（25% 魔抗折算 300/412/525）。

三条对位边：①`techies counter slark`（vision，n52 59.62% +10.32pp）——躲得过「被看见」，躲不过「被经过」；黑暗契约 1.5 秒延迟比雷的 1 秒启动慢，强驱散也拔不掉已经爆炸的伤害。②`techies counter disruptor`（aoe，n82 60.98% +11.68pp）——沉默只作用于「单位」，关不掉已埋的雷；而力场 350 / 风暴 550 都要求队形紧凑，紧凑队形正是雷最想要的目标。③`techies counter undying`（sustain，n55 60.00% +11.00pp）——噬魂一次上限 10×50＝500、CD 6 秒折 83 治疗/秒，追不上 1.5 秒内交付的 1050~1950 实伤；僵尸群又正好叠在雷的 500 边缘 50% 判定里被一起清。

第二条定理转向防守侧：无兵时建筑吃 50% 通用减伤并按 180/秒自愈，一塔 1800 血 12 甲（系数 0.5814），单英雄要原始 **D>619** 才推得动血线——所以防守眼的告警语义应该是「敌方兵线是否进判定圈」，而不是「是否有人靠近」。人只是让塔的自愈开始工作的噪声，兵才是唯一开关。

配套 `objectives` 19→21：**防守侧换眼锚在敌方兵线、不锚在自己的眼寿命**（5:30 落位当量约 620，对进攻侧 4:50 档的 644 只差 3.7%，但避开了「全员同时插眼」的可预测窗口，哨兵再错开 60 秒形成 5:30 / 6:30 错峰）、**防守眼预算只给真有兵在推的那一路**（有攻城车的分钟 5:00/10:00/15:00 可预先知道）。

本轮第一次把 n≥50 执行成硬闸，为「样本不足」集体弃用 4 组高分差候选：血魔（bloodseeker）的焦渴方向正确，但全表最大对位样本只有 8 局，不落边只记机制；沙王 39、夜魔 25、混沌骑士 37 的分差更大（+17~+26pp），同样不作数。审计 0 error / 0 warning / 1 info，页面 0.9.154。

第425轮：把视野排期接进时间轴，并按 basis 最薄的两类补边——matchups 532→536（vision 37→38、resource 39→41、physical 60→61），inference 302→304，tactics `timings` 18→20；items 112、rules 65、support_vision 10、teamfight 11、laning 10、objectives 19、principles 9、combos 45 未动。

本轮的方法论是「先筛统计、再反验机制」：先用 `matchup_stats` 全表筛 n≥50 的候选，再用 `ability_base` 反验机制，凡统计与机制反向的一律不落边——弃用 5 组看着成立、实测反向的候选（司夜刺客/祈求者对光法 −6.5pp 上下、斯拉达对树精 −8.4pp、司夜刺客对风暴 −4.1pp）。四条落边：①`zeus counter sand-king`（vision）——雷击 600 半径真视 5 秒 / CD 6（占空比 83.3%），按面积对沙尘暴 475/550/625/700 覆盖 1.60/1.19/0.92/0.73，即一二档整块照亮、三四档只盖 73%~92%；0.35 秒小眩晕顺带能打断地震 2 秒前摇。n=16、75.00% 对 47.75%（+27.25pp），样本极薄只作机制定性。②`nyx-assassin counter timbersaw`（resource）——神智爆裂 20%~35% 最大魔法打伤并烧 12.5%~20%，折成飞轮工时是 10~20 秒（估算值），而伐木机不靠蓝的活性护甲与暴露疗法削不动。n=61、62.30%（+8.84pp）。③`nyx-assassin counter void-spirit`（resource）——一轮连招 390~420 蓝被砍掉一个键，且共鸣脉冲的护盾只吸物理、对穿刺与神智爆裂的魔法段等于零。n=78、70.51%（+17.05pp），nyx 全表最厚正向边。④`slardar counter venomancer`（physical）——剧毒基础甲 0，被侵蚀雾霭 −20 甲后逼近 2.0 倍率上界，唯一的物理面 16~40 的守卫又被高血线摊薄。n=77、58.44%（+8.36pp）。

同轮纠正两条旧口径：斯拉克暗影之舞的主动隐身**不会被反隐手段发现**，所以斯拉达真视并不克他（n=51、50.98%，中性）；兽王战鹰已改成召唤 2 只俯冲缠绕的猛禽、**不再提供视野半径**，不能再按旧口径写战鹰反隐。

两条新定理：`an-observer-ward-is-worth-2-25-times-more-at-night-than-by-day`（眼 1600 恒定对英雄昼 1800 / 夜 800，夜里相对覆盖 200%、白天 88.9%，差 2.25 倍；4:50 落位当量≈644 对 6:00 落位≈533，+20.8%）、`true-sight-is-priced-by-the-area-it-covers-not-by-whether-it-exists`（反隐＝面积覆盖比 × 时间占空比，600 半径 5 秒真视对 700 半径隐身区只有 61.2%，对 475 是 83.3%）。

两条 `timings`：**翻转前 10 秒落位档**（4:50 / 9:50 / 14:50 …，与第 11 波攻城车同分钟，一次落位同时服务视野与推塔侦察）、**5 分钟节拍与 6 分钟寿命的 60 秒重叠税**（每轮重叠 16.7%，按 5 分钟换是为了跟兵线与视野翻转对齐，宁可重叠也不错过翻转；哨兵 420 秒单独按 7 分钟排）。审计 0 error / 0 warning / 1 info，页面 0.9.153。

第424轮：转回对位层补最薄的英雄，matchups 529→532（百戏大王 4→7 条边），inference 300→302（+2 条定理），tactics `support_vision.checks` 8→10；items 112、rules 65、teamfight 11、laning 10、objectives 19、principles 9、combos 45 未动。

三条新边都用机制 + 公开样本双写：①`countered_by lycan`（basis aoe）——百戏的清场全是窄面/点/三束（驯兽术 450→200 扇形、尖刀戏单点、聚光灯 3×275、轮盘 500 且要 4 秒引爆），清两匹 325~575 血、22~72 单伤、攻击间隔 1.2~0.9 的狼要交满蓄驯兽术（蓝 90~135、CD 16~10），而召狼只要 115 蓝/30 秒；盒子只能救一个人且系绳 500。n=26、23.08% 对 48.33%（−25.25pp），样本薄，只作机制定性。②`countered_by alchemist`（basis sustain）——尖刀戏 3%~6% 最大生命每秒 ×4 秒是一轮 12%~24% 最大生命，但化学狂暴 50~120 血/秒叠狂暴药剂 40 血/秒得 90~160 血/秒回复，按 2500 血估算 6% 只有 150 血/秒，净零；不稳定化合物 1.7~3.2 秒眩晕打断驯兽术的 1 秒引导。n=51、29.41%（−18.92pp）。③`counter skywrath-mage`（basis damage-type）——盒子 2~3.2 秒不可选中 + 50%~80% 魔抗，正对天怒单体魔法三板斧（鹰隼 1.5×智力、封印 −16%~−28% 魔抗、神秘之耀 2 秒 800~1450），正确顺序是先吃封印再进盒子；轮盘 500 半径迷住无位移的天怒。n=121、60.33%（+12.00pp），样本最厚的正向边。

同轮 2 条定理：`a-single-body-save-is-priced-by-three-seconds-of-output-not-by-a-life`（不可选中 2~3.2 秒且自沉默缴械，所以定价是「被救者 3 秒产出 vs 3 秒承伤」加「落地第二套控」，不是一条命）、`a-percent-max-hp-dot-races-regen-not-the-hp-pool`（净掉血 = p·HP−R，临界 HP* = R/p；回复 160 血/秒时门槛 2667 血，40% 减治疗把门槛压到约 1600）。

support_vision 两条新 check：**守高的眼只标入口**——判定圈 4000/4900/5800/6700 对哨兵 1050 只有 2.5%~6.9% 面积，圈靠兵线守；**假眼 360 与真眼 420 差 60 秒**，同点同插会让真视圈在黑区空转 60 秒，换眼要错开一轮。审计 0 error / 0 warning / 1 info，页面 0.9.152。

第423轮：把第422轮的 3 条定理接进判断层，tactics `teamfight.checks` 8→11、`laning.checks` 8→10，inference 297→300（+3 条定理）；matchups 529、items 112、rules 65、objectives 19、principles 9、combos 45 未动。

团战三条新判据：①**伤害先按「实例数」过格挡再算总量**——海妖外壳每实例 15/35/55/75（主动翻倍 4 秒）、赤红甲按攻击段，查表 block 15 时 6/12 归零、18 剩 3（17%）、24 剩 9（38%），block 75 时 80 只剩 5（6%）；开团前必须报「我们这套是几跳」，多跳小额的 DoT/连击/召唤物群攻会被整段乘 0，正确动作是换单发大额或换目标。②**双保时序**——护盾 8 秒寿命所以只能在爆发落点前 8 秒内给，治疗要等伤害吃完，因为治疗增强只按落地量兑现、溢出与护盾期被吃掉的部分都不进乘区，且治疗与回复永不上建筑。③**塔下开团按「我方这波兵还剩几秒」定价**——塔伤固定且无兵时优先打英雄，兵清光后 15.5 秒重开背门保护、14.5 秒空窗回填约 2610 血；剩余存活时间不够一套先手 + 集火，就等下一波（30 秒）而不是在空窗里打。

对线两条新判据：**5:00 双换挡**——首夜视野 1800→800（−55.6%、缺口 1000 单位）与第 11 波攻城车同一分钟到达，4:30 要同时做「补一只 1600 观察者」和「预留清车输出」，5:00~7:00 是最便宜的抓人段而非推线段，双换挡每 5 分钟复现但 10:00 是第二个白天、只有攻城车；**反补线是百分比**——塔按 10% 且塔血固定，故 180/250 是整局常数，小兵按当前最大生命 50%、随 7:30 兵种升级上移，所以「180 就是反补线」对兵线是错的。

同轮 3 条定理：`five-minutes-flips-two-levers-at-once-vision-and-the-catapult`、`the-denial-line-is-a-percentage-so-creep-upgrades-move-it-and-buildings-do-not`、`a-sentry-circle-covers-a-twentieth-of-the-widest-backdoor-ring`（哨兵 1050 对 6700 判定圈只盖 2.5% 面积、半径 15.7%；观察者 1600 也只盖 5.7%，故判定圈只能由兵线与身体守）。审计 0 error / 0 warning / 1 info，页面 0.9.151。

第422轮：tactics 深度补齐（decisions.checks 13→16、draft.principles 7→9、objectives 18→19）、inference 294→297（+3 条定理）；matchups 529、items 112、rules 65 未动。

三条新判据全部可回溯到既有公理／定理：①**高地失守后的预算重排**——兵营（永久超级兵，且 T4 护甲按「每座尚存兵营 +4 甲、最多 +24」计价）> T2（每丢一座背门判定圈 +900，4000→4900→5800→6700）> 一塔（1800 血/12 甲，不改变判定圈）；②**治疗增强只按落地的治疗量兑现**——溢出、减治疗、护盾期被过量吃掉的部分都不进乘区，且玩家治疗从不作用于建筑，所以它在推塔线上的唯一兑现方式是买小兵存活时间；③**两路同时被推按「兵到时刻差」分兵**——设两路兵到时刻差 Δ、清一路需 t，Δ ≥ t 一人守两路，Δ < t 必须放一路，因为任何一路停手超 15.5 秒就重新开背门保护（50% 减伤 + 180 血/秒自愈），均分人手会让两路同时越过该阈值。

两条新 BP 原则：**伤害形状要与对面「零化方式」配对**（百分比减伤→单发大额、每实例格挡→最怕多跳、概率闪避→要准确度、时间窗免疫→要延迟伤害或先买窗口），**多形态英雄按两套参数分别定价**（凯长刀 225 射程/1.9 间隔/敏捷 +12% 攻击 vs 双钗 150 射程/1.5 间隔/24% 暴击 ×1.25~2.0，切换 CD 8 秒，能同时封住两套参数的只有「不能移动/攻击/施法」类技能）。

新 objective 把第418轮的 15.5 秒宽限写成推塔节奏的两段式：前段（我方兵还在、宽限未开）只让本体打，幻象 10%、召唤物 2.5% 的折扣让它们近乎无效；后段（兵清光、宽限开启）全员压上，一口气拆完只需原始 200/316/270/129 DPS，比无兵持续磨省 35%/12%/21%/53%；中途停手 14.5 秒，塔按 180 血/秒回填约 2610 血，所以停手比慢打更贵。

同轮 3 条定理：`per-tick-block-table-reads-as-max-zero-per-tick`（每实例格挡查表式 max(0, 每跳 − 格挡)，block 15/35/55/75 × tick 6/12/18/24/40/80/150，单跳 ≤ 格挡即整条归零、跳数不影响比值）、`the-siege-wave-is-the-five-minute-meter-of-a-push`（10 波 = 300 秒一攻城车、兵种升级 7:30 一次，故每 15 分钟才有满配波；反补线 180/250/220/130 是绝对值不看时刻）、`two-lanes-pushed-at-once-is-priced-by-arrival-gap-not-bodies`。审计 0 error / 0 warning / 1 info，页面 0.9.150。

第421轮：matchups 526→529（+3 条边），把最后一个数值可核实英雄凯（kez）从 4 条边补到 7 条；inference 291→294（+3 条定理），items 112、tactics 7、rules 65 未动。

三条边全部落在「形态／招架／持续段」三件套的对手侧，且与公开样本方向一致：①**潮汐猎人克凯**（sustain）——海妖外壳是每实例固定格挡 15/35/55/75、主动开启再翻倍 4 秒，而影武长刀是 7 秒内每秒 3%/6%/9%/12% 的多跳百分比 DoT，按 200 点长刀攻击折算每跳只有 6/12/18/24，7 跳总额 42/84/126/168 撞上 105/245/385/525 的格挡预算直接归零；锚击 −25%/−30%/−35%/−40% 攻击力持续 6 秒，同时砍掉回音重斩（30%~75% 攻击 + 40~130 基础）、双钗 24% 暴击、利爪飞掷 80~260 三段攻击派生；巨浪 −3~−6 甲再放大一次平 A。样本 n120、43.33% 对基线 52.41%。②**风行者克凯**（physical）——风行（风步）3/4/5/6 秒给 100% 物理闪避、只花 50 蓝、CD 14~11，命中率被压到 0，只有 80% 准确度（金箍棒口径）能拉回 0.8；凯四段里三段走命中判定，暴击又是命中之后的乘子，所以闪避乘掉的是「暴击的期望」；只有影武长刀的 DoT 段不重复命中判定。束缚击 1.75~3.25 秒封住制敌爪钩的绕树路线，强力击 470 魔法 + 3000 距离把 425 半径近身圈变成「你不进来我打你」。样本 n198、43.94%。③**谜团克凯**（control）——黑洞 420 半径、4 秒、Pure 每秒 90/135/180、pierce Yes、不能移动/攻击/施法，一次封掉流派变换（8 秒 CD、双武器两套参数）、招架（1.5 秒缴械自身）、天隼冲击（525 距离/850 速度/15%~60% 减速抗性）三个键；憎恶每 2 秒一次、连 3 跳、0.9 秒眩晕正好切碎招架读条；午夜凋零 pierce Yes、每秒 4%~10% 当前生命；虚灵 380~500 射程从侧后绕过招架。样本 n33、24.24%，是凯在样本层最差的一对但 n 极薄，只作弱证据。

同轮 3 条定理：`a-per-tick-block-pays-again-on-every-dot-tick`（每实例格挡对多跳持续伤害是乘 N 的税，与护甲的「总量 × 系数」方向相反）、`evasion-prices-the-crit-expectation-not-the-crit-itself`（期望伤害 = 命中率 × 暴击期望 × 攻击力，100% 闪避窗口里加暴击率与攻击力都是零收益）、`the-stance-switch-is-an-eight-second-clock-not-a-damage-buff`（+12% 只作用于切换后第一次攻击或技能，摊到 8 秒约 2.3%~2.9%/次，双形态的真实价值是 225 对 150 射程与 1.9 对 1.5 间隔）。necrophos 因 `ability_base` 无任何技能前缀仍停在 4 条边。审计 0 error / 0 warning / 1 info，页面 0.9.149。

第420轮：matchups 521→526（+5 条边），把最后一个数值可核实的稀薄英雄补到可用密度——森海飞霞 4→9；inference 289→291（+2 条定理），items 112、tactics 7、rules 65 未动。
①`hoodwink countered_by slark`（mobility）：一箭穿心最大蓄力 3 秒且站桩，突袭 700 距离除以 933.33 速度约 0.75 秒，箭还没离弦束缚就先落地；束缚半径 400 封死密林奔走的穿树逃逸，黑暗契约强驱散（325 半径/1.5 秒延迟）再清掉旋镖的 25% 减速与 15% 增幅。样本 n112 森海飞霞 41.07%，基线 50.44%（−9.4）。
②`hoodwink counter bristleback`（physical）：一箭穿心的破坏最长 5 秒、只关被动，钢毛后背的 40% 背墙与「背后受伤 200~275 自动刺针」同时失效，背后物理 EHP 由 1.667 倍回到 1 倍；鼻液/毛团是主动，破防不等于安全（满级叠满 −28 甲＋84% 减速）。n146 56.16%（+5.7）。
③`hoodwink countered_by clockwerk`（control）：弹幕冲击 275 半径／10.5 秒／0.7 秒一跳、单跳 20~95 带短眩晕，10.5 秒里 15 跳足够打断 3 秒蓄力；齿轮成型 215 是碰了就被震退的实体墙，穿树绕不出去；超速运转 18 秒把弹幕与齿轮都抬到 330、钩爪半径与眩晕各 +50%。n269 46.84%（−3.6）。
④`hoodwink synergy mars`（aoe）：竞技场 550 半径／5.5 秒只阻挡敌人，森海飞霞可站圈外 3000 射程蓄力；破坏 5 秒与 30~50% 减速在圈内被拉满，旋镖的 +15% 技能增幅落在 1200 的箭上是 +180，橡栗弹射 525 与竞技场同量级可串全场。协同无法用 vs 统计证实（n187 52.41% 只 +2.0），只按机制写。
⑤`hoodwink counter phantom-assassin`（physical）：箭 1200／野地 360／旋镖 200 三段全是魔法，闪避只定价攻击、够不着；破坏再关掉飘忽不定的 50% 闪避，命中率 0.5→1 等于我方物理 ×2，刀阵旋风 4 秒破坏同样会关掉林渊旅人，属双向交换。n35 68.57%，样本极薄只作弱证据。
⑥`a-charge-locked-caster-hands-three-seconds-to-every-gap-closer`（reasoned）：把位移距离除以蓄力时间就是入场系数——700 距离只要 233 速度，任何跳都有约 4 倍余量；反过来靠跑动跑赢 3000 射程要 1000 移速，超过 550 上限，所以只有站到 3000 之外才安全。
⑦`break-pays-the-same-window-twice-mitigation-and-avoidance`（reasoned）：破坏只关被动，被动替英雄承担的物理账只有两种——减免型按 1/(1−DR)（钢背 40% → 1.667 倍）、闪避型按 1/(1−闪避率)（幻刺 50% → 2 倍）；两者都是乘性，兑现条件不是强度而是「5 秒窗口内我方物理输出量」。
同轮修正第419轮误判：kez 10 条技能、ringmaster 7 条（6 条含 attrib 与 desc_zh）字段并不缺，真正缺前缀的只有 necrophos。审计 0 error / 0 warning / 1 info，页面 0.9.148。

第419轮：matchups 513→521（+8 条边），把两个只剩 4 条出边的英雄补到可用密度——玛西 4→7、石鳞剑士 4→8；inference 287→289（+2 条定理），items 112、tactics 7、rules 65 未动。
①`marci countered_by tusk`（control）：雪球 325 抓取、80/140/200/260 伤害并随卷入英雄每名再 +40/65/90/115、眩晕 0.6~1.2 秒＋0.2/人，神拳把目标抬在空中 1 秒，飞踢推 1200——三个工具各吃掉一轮 16 秒怒拳破（两套之间还有 1.5 秒不能普攻）；样本 n136 玛西 38.97%，基线 48.81%。
②`marci countered_by axe`（physical）：反击螺旋 trigger_attacks 7/6/5/4、满级每 4 击回敬 160 纯粹，摊到每击固定 40 点，与这一下打多少无关；嚎叫 315 半径 +12/13/14/15 甲且穿透减益免疫。机制为主，样本 n67 只 −2.5 个百分点。
③`marci countered_by razor`（physical）：静电连接持续 12/14/16/18 秒抽攻击力，而怒拳破只加攻速不加攻击力；风暴之眼 30 秒、0.5~0.7 秒一击、每击 60~90 伤害再 −1 甲，n59 38.98%。
④`marci counter shadow-shaman`（mobility）：妖术上限 2.9 秒、枷锁要求站桩施法 4.2 秒，萨满无位移；玛西 450~750 借锚点先手，n48 60.42%（+11.6）。
⑤`pangolier countered_by pugna`（resource）：幽冥守卫 110＋1.6 倍施法蓝，石鳞剑士一套 325 蓝连段被回敬约 850 魔法伤害，滚球的 80% 魔抗只护自己；n37 29.73%，−20.0 点，本轮最强的一条。
⑥`pangolier countered_by kunkka`（control）：X 标记 3 秒送回原点＋洪流 250 半径/1.6 秒延迟/1.4 秒眩晕，把 550 速度的直线钉住，n49 34.69%。
⑦`pangolier counter lina`（mobility）：莉娜无位移、炽魂每层只 +1~2.5% 移速，滚球 1.2 秒眩晕链压掉 0.5 秒光击阵的落地帧，n92 61.96%。
⑧`pangolier countered_by juggernaut`（damage-type）：剑刃风暴 5 秒减益免疫、无敌斩 3.5 秒无敌，占掉滚球 10~12 秒的一半，n71 36.62%。
⑨`the-attack-speed-cap-caps-the-helix-tax-so-a-flurry-ultimate-stops-paying-at-700`（reasoned）：+700 攻速已顶到 700 上限，4.71 次/秒≈188 纯粹 DPS，+925/+1150 两档对螺旋零增益。
⑩`nether-ward-prices-the-mana-not-the-cooldown-so-every-cast-is-a-tax`（verified）：按蓝不按 CD，一套 325 蓝连段约 850 魔法伤害。审计 0 error / 0 warning / 1 info，页面 0.9.147。

第418轮：inference 281→287（+6 条定理），把第415轮的「四行×四档」纯数值表补成「档位分工＋时间轴」；items 112、matchups 513、tactics 7、rules 65 未动。
①`the-grace-window-is-the-cheapest-way-to-finish-a-building`（verified）：兵清完到保护回来之间有 15.5 秒满额窗口，一口气拆完整座只需原始 200（一塔）／316（二塔）／270（近战兵营）／129（远程兵营）DPS，比无兵持续磨的门槛 310／353／342／277 省 35%、12%、21%、53%——二塔只省 12%，所以它更适合带兵打到底。
②`the-grace-fits-inside-one-wave-interval-so-a-pause-repairs-the-tower`（verified）：15.5 秒宽限短于 30 秒兵间隔，一次超时停顿的空窗下限 14.5 秒，自愈回填 2610 血已超过一塔 1800 与二塔 2500 全血——「打一半等下一波」等于替对方修塔。
③`creeps-flip-summons-by-forty-times-and-illusions-by-four`（verified）：幻象 0.4→0.1 是 4 倍跳变，召唤物 1.0→0.025 是 40 倍，同一波兵对两类单位的意义差十倍；并纠正「0.4 是小兵档」的措辞（0.4 只属于幻象）。
④`the-nine-hundred-ring-means-a-tier-two-is-only-served-by-creeps-under-it`（verified）：二塔 900 是贴脸开关、一塔没有开关、高地 4000 圈基本常开；900 逐座判定，一路的兵不能替另一路解保护。
⑤`barracks-sit-in-the-base-ring-so-breaking-one-needs-less-creep-work-than-a-tower`（reasoned）：按字面兵营吃 4000 基地圈，破兵营的带兵要求低于二塔；若实际独立判定则退回 900 贴脸，这条读法已在 derivation 标为未核实前提。
⑥`only-the-body-tier-can-clear-the-denial-line-inside-the-grace`（reasoned）：幻象跨一塔 180 反补线要 774 原始 DPS，恰好等于它追平自愈的门槛，没有余量；最后一击必须给本体或真兵。审计 0 error / 0 warning / 1 info，页面 0.9.147。

第417轮：items 条数不动（112），做的是把第416轮的 5 件新装备从「零引用」接进出装表；inference 279→281（+2 条定理）。
10 处引用，每件各 2 处，只进 situational，core／early 未改：通用模板 pos4-roam-initiator 与 pos5-vision-aura-support 加诡计之雾（游走先手与视野位各一条）、pos2-tempo-caster 加奥术闪烁（1400 距离与 CD9 是「每波都能进场」的两个独立收益）、pos2-burst-mage 加达贡之神力（唯一单点固定值爆发，排在减魔抗之后）、pos1-farming-carry 加银月之晶（唯一「先占位后转永久」的攻速件）；英雄级 slark／juggernaut 加迅捷闪烁（二者 core 已有跳刀，属升级路径不是第二把跳刀）、lion 加达贡、sniper 加银月之晶、shadow-shaman 加奥术闪烁。
引用依据是机制匹配与字段数值，不是公开样本：OpenDota itemPopularity 里这 5 件没有计数，所以 5 套 hero_builds 的 review.note 都写明「机制匹配情境项、公开样本无该件计数、非版本最优」。
两条定理：`smoke-breaks-on-distance-not-on-true-sight`（verified，技能描述确认 1025 是破雾半径且隐身免疫真视，于是真眼 1050／假眼 1600 全都无效，唯一破雾源是敌方英雄与塔；二次施加 300 小于 1025，掉队超 300 就补不回来）、`the-moon-shard-consumes-140-attack-speed-into-60-plus-a-slot`（reasoned，60/140=42.9%、200/400=50%，吃掉等于用 80 攻速换一个主栏位，攻速 700 上限让账面更贵）。顺带修正第416轮遗留口径：诡计之雾的 visibility_radius 1025 从「未核实」改为已确认，写入 items.meta.corrections。审计 0 error / 0 warning / 1 info，页面 0.9.145。

第416轮：items 107→112（+5 件整项缺项）、inference 277→279（+2 条定理）；combos 45 套、matchups 513 未动。
queue 431 项全 done，按第415轮 meta.next 方向③走装备层：items 自第384轮未动，magic 9／support 8／mobility 8 最薄。本轮不按类别硬凑计数，只补「整件缺、且有 item_base 数值可引用」的 5 件：达贡之神力（magic，3000，1~5 级 400/500/600/700/800 魔法、CD27、耗蓝 120~200、施法距离 +60~180）、迅捷闪烁（mobility，6800，仍是 1200 距离与 3 秒受击锁，落地 6 秒 +35 敏捷与 40% 相位移速、CD15）、奥术闪烁（mobility，6800，1400 距离、CD9、落地回 250 生命与 100 法力）、诡计之雾（consumable，50，1200 半径隐身 50 秒 +25% 移速、二次施法 300 半径续接）、银月之晶（offensive，4000，+140 攻速/+400 夜视野，转化后永久 +60/+200）。
分类补后 magic 10／mobility 10／consumable 10／offensive 31，support 仍 8——薄的是「有确定中文名的团队功能件」，名字与数值不确认就不写，不硬凑计数。5 件的 cost 全部取 item_base 7.42 基线，cost_source 统一标「未与 7.42a 逐项复核、价格待核」；诡计之雾的 visibility_radius 1025 看不懂口径，显式写成未核实边界。
两条定理回接规则层：`a-flat-magic-nuke-is-cut-by-resistance-and-not-by-health`（verified，达贡 400 先被 25% 基础魔抗砍成 300，额外 40% 叠乘后只剩 180，与目标血量无关）、`the-three-blinks-sell-three-different-failures`（reasoned，三件闪烁都保留 3 秒受击锁，1200/CD15 落地战力 对 1400/CD9 距离与回蓝，升级选择是一次失败诊断）。审计 0 error / 0 warning / 1 info（既有 `disruptor<->faceless-void` 双向成对记录），页面 0.9.144。

第415轮：inference 按「塔／兵营／遗迹 × 倍率档 × 护甲」做通用查表扩容，271→277；combos 45 套、matchups 513、items 107 未动。
queue 430 项全 done，按第414轮 meta.next 方向①走：上一轮（407/408）只落了塔两行的门槛，本轮把兵营的血甲补进来，做成四行 × 四档的表。
formula 一、公式是两段串联除法：护甲系数按 1+0.06A 取倒，一塔 12 甲 0.5814、二塔 16 甲 0.5102、近战兵营 15 甲 0.5263、远程兵营 9 甲 0.6494；倍率取阶梯 1.0 本体、0.4 小兵、0.1 幻象、0.025 召唤物。本体档 310／353／342／277，0.4 档 774／882／855／693，0.1 档 3096／3528／3420／2772，0.025 档 12384／14112／13680／11088。
blank 二、只有四行能落：三塔血量、T4 基础护甲、遗迹血甲在 rules 里没有登记，那一列标 pending 不填数；T4 只给相对量——每剩一座兵营 +4 甲即 +24% 有效物理生命，拆一座就等于减 19.4%。
cost 三、成本账与解锁链相反：有效物理生命远程兵营 2002、一塔 3096、近战兵营 4180、二塔 4900。破一路只需一座兵营，所以先拆远程兵营（2002 对 4180，省 52.1%）；但 2002 前面挡着 3096＋4900＋三塔，跨层时约束是解锁链而不是血条。
state 四、自愈门槛只在断兵时存在：有兵时既无 50% 减免也无 180/秒自愈，353 与 706 是同一座二塔的两个状态读数，重激活要等 15.5 秒；反补线是 10% 绝对值——远程兵营 130、一塔 180、近战兵营 220、二塔 250。
六条定理：`a-structure-regen-floor-divides-by-armor-then-by-unit-class`（verified，两段串联除法四行表）、`the-rules-only-document-four-structure-columns-so-tier-three-and-the-ancient-stay-blank`（reasoned，三塔／T4 基础护甲／遗迹血甲标 pending）、`one-barracks-is-enough-so-the-ranged-barracks-is-the-cheaper-key`（verified，2002 对 4180 先拆远程兵营）、`the-cheapest-structure-is-locked-behind-the-most-expensive-ones`（reasoned，成本排序与可攻击顺序相反）、`the-regen-floor-only-exists-when-your-wave-is-dead`（verified，353 与 706 是两状态）、`the-barracks-denial-line-is-lower-than-a-tower-s-so-the-last-hit-window-arrives-earlier`（verified，反补线 130／180／220／250）。审计 0 error / 0 warning / 1 info（既有 `disruptor<->faceless-void` 双向成对记录），页面 0.9.143。

第414轮：combos 按最薄的 sustain 补「二塔前的 90 秒治疗预算」一套，44→45；inference 265→271。
queue 429 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 9 / global 9 / push 8 / sustain 7，sustain 最薄，本轮只动 sustain（7→8）。
budget 一、90 秒是冷却次数账（魅惑魔女/陈/术士）：兵线每 30 秒一波，三波窗口约 90 秒，窗口内兵种不升级（7:30 才翻档）、攻城车 5:00 才出。卫士胫甲 45 秒两发共 650、梅肯 50 秒两发共 500、洞察烟斗 50 秒两发共 850 点魔法格挡、赤红甲 40 秒三发共 21 秒覆盖，塔防 7 秒只占 7/90。
body 二、治疗落不到塔上，只能买兵的工时：背门自愈 180/秒随敌方小兵进圈关闭、重激活 15.5 秒，一塔更永久无保护；玩家治疗只作用于友方单位。1200 半径的装备治疗按人头结算（五人簇 1250／1625），275 与 250 半径的技能治疗按聚拢结算。
六条定理：`a-three-wave-defence-window-is-ninety-seconds-so-cooldown-caps-the-budget`（verified，冷却切次数）、`player-healing-never-lands-on-a-building-so-the-sustain-stack-buys-creep-uptime`（verified，买的是兵还在塔下的秒数）、`an-item-heal-at-1200-radius-scales-with-bodies-while-a-spell-heal-at-275-scales-with-clumping`（reasoned，人头账 vs 聚拢账）、`the-barrier-expires-in-eight-seconds-so-it-goes-before-the-burst-and-the-heal-goes-after`（reasoned，8 秒屏障压在伤害前、治疗补在伤害后）、`crimson-guard-guard-is-counted-per-attack-so-creep-volume-is-its-only-customer`（verified，按攻击段数、只服务成串普攻）、`heal-amplification-is-paid-only-on-heal-that-actually-lands`（reasoned，治疗增强只在缺口上兑现）。`draft.note` 追加本轮说明；审计仍为 0 error / 0 warning / 1 info，该 info 是 `disruptor<->faceless-void` 双向成对记录，保留不改。decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第413轮：combos 按并列最薄的 push 补「劣势路的建筑交换」一套，43→44；inference 260→265。
queue 428 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 9 / global 9 / push 7 / sustain 7，push 与 sustain 并列最薄，本轮只动 push（7→8）。
belt 一、三巢分账（先知/育母蜘蛛/兽王）：树人 2/3/4/5 只、425~500 血、15~45 攻、1~4 甲、50 秒；小蜘蛛 4/5/6 只、325 血、18.5~30.5 攻、40 秒、减速 25%~45% 四秒；豪猪 300/450/600/750 血、24/41/58/75 攻、60 秒、10%~34% 减速三秒；战鹰 2 只、200~625 血、25 秒。英雄不动线，召唤物去换塔，同一条时间被卖两次。
bill 二、把两层的账分开：一塔 t1 标 unprotected，无兵按 0.5814 全速结算，压自愈约需 310 原始物理 DPS；二塔带兵 353、无兵 706。5 树人血池 2125 已抵过一塔 1800 血条，但满级合计约 225 原始物理 DPS 仍低于 310，所以每一巢都必须带一波兵进场。
五条定理：`a-tower-trade-is-a-count-not-a-loan`（reasoned，11 座塔不可重生，一塔换一塔 0:0，唯一非对称入口是拿一塔换二塔的 1.58 倍）、`the-first-tier-is-the-only-tower-that-needs-no-creep-permission`（verified，310／353／706 三档门槛）、`barracks-armor-rises-as-the-map-shrinks`（reasoned，每座尚存兵营 +4 甲约 24% 有效生命，6 座 DR 约 59%、有效生命 2.44 倍）、`the-offlane-swap-is-paid-with-summon-uptime-not-hero-uptime`（reasoned，付的是 40~60 秒召唤物工时）、`denying-a-tier-one-pays-both-sides-half-and-deletes-the-last-hit-bonus`（verified，双方各得半额并删掉对方约 100 金补刀奖励）。`draft.note` 追加本轮说明；顺带把第 65 行对位条数由陈年残留的 474 修正为 513。decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第412轮：combos 按并列最薄的 global 补「跨线收束」两套，41→43；inference 256→260。
queue 427 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 9 / global 7 / push 7 / sustain 7，global 与 push、sustain 并列最薄，本轮只动 global（7→9）。
clock 一、三个全图计时器压成一秒（宙斯/先知/卡尔）：雷神之怒即时 275/425/575，自然之怒 100/140/180 逐跳 +10%，阳炎 175~495 纯伤、1.7 秒延迟、175 半径、穿减益免疫；名义约 1250，按 25% 魔抗折后 431+135+495＝1061。射程无限不等于同时命中，窗口必须从最慢那一发（1.7 秒）倒排，先按阳炎、最后按雷神。
pay 二、让逃跑本身付费（血魔/裂魂人/复仇之魂）：割裂按位移折算 45/50/55%、登记 10% 血量段、7/9/11 秒；焦渴 25% 血线给 12~36% 移速与 4 秒视野；冲刺 1.5 秒 windup、275~425 移速、1.3~2.2 秒眩晕；换位 150/300/450 穿减益免疫。眩晕是双刃——它替对方关掉位移折算，所以割裂之后不要急着交控。
四条定理：`simultaneous-global-strikes-are-counted-back-from-the-slowest-landing`（reasoned，1.7 秒 vs 0 秒）、`a-global-marker-without-a-nearby-body-pays-no-damage`（reasoned，标记不给伤害）、`cross-map-burst-is-budgeted-by-which-segment-does-not-get-resisted`（reasoned，阳炎 495 不打折）、`thirst-turns-the-victims-own-escape-into-the-damage-source`（reasoned，400 移速 7 秒约 2800 距离 vs 减速后约 700）。`draft.note` 追加本轮说明；decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第411轮：combos 处理并列最薄的 push 与 sustain，各补 1 套，39→41；inference 252→256。
queue 426 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 9 / global 7 / push 6 / sustain 6，push 与 sustain 并列最薄，本轮不做平铺，把两类都统一到「守高地的反推进」这一条主轴。
push 一、吃下攻方最整齐的第一波（撼地者/杰奇洛/光之守卫）：沟壑 225 宽、6.5~8 秒，先立墙把跳进来的人切在塔外；回音击初始 100/140/180 外加每单位 60/80/100 段、700 半径，四~六单位集群才值得交；烈焰焚身 500 宽、10 秒、0.5 秒一跳，满额 2000/2800/3600；致盲之光 45% miss 4 秒、425~500 半径，把这一波物理输出砍半。反推只靠液态火：building 75%、攻速 -30~-60、300 半径 5 秒，三人里唯一能结算塔血的字段。
sustain 二、三波里谁先没资源（伐木机/不朽尸王/戴泽）：活性护甲每次被英雄攻击 +4 层、上限 40、10~16 秒不掉，满层 +28 甲（DR 62.7%）＋32 回血每秒；腐朽 325 半径每次 4 力量 35 秒；噬魂 1300 半径最多 10 单位、每单位 14~50；薄葬 4~5.5 秒只延迟死亡。分工是甲压低每段物理、抽力同时抬有效血量与噬魂的量、薄葬替一个必死的人买 4 秒。
四条定理：`a-glyph-buys-tower-uptime-on-one-wave-not-a-fight`（verified，7 秒只覆盖 20~25 秒兵线窗口的 28%~35%）、`buyback-rebuys-the-attackers-terms-not-the-defenders-initiative`（reasoned，480 秒窗口＋泉水 15~20 秒位移 vs 先手 CD 8~20 秒）、`highground-attrition-buys-armor-before-regen`（reasoned，28 甲折减在回血之前结算）、`the-counter-push-rides-the-wave-that-already-survived`（reasoned，无兵触发背门 50%＋180 血/秒，二塔 4900 抬到 9800 以上）。`draft.note` 追加本轮说明；decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第410轮：combos 按最薄的 pickoff 补「反抓」三套，36→39；inference 248→252。
queue 425 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 6 / global 7 / push 6 / sustain 6，最薄的是 pickoff 6，本轮不再平铺两类，只做 pickoff，并把三套统一到「让对方的先手替我们开团」这一条主轴。
外壳诱饵（司夜刺客/斧王/沙王）：尖刺外壳 2 秒激活窗、140% 反射、眩晕 1.3 秒（3 级），狂战士之吼 2.7 秒与它同时落只取 2.7 秒（相加会多算 48%），掘地穿刺 1.6 秒接在剩 0.3 秒；穿刺 220（25% 魔抗 165）+ 螺旋 140 一段 + 淘汰之刃 475 纯 + 地震 1600（1200），合计约 2.1k~2.5k。
两条 12 秒 hex（莱恩/暗影萨满/斧王）：妖术 3.2 秒与 2.9 秒任一就够死亡之指 800（600）+ 淘汰之刃 475 + 苍穹震击 320（240）＝ 1315，加枷锁 280（210）到 1525；两条 hex 的价值是容错，不是双倍控制。
根类反抓（树精/娜迦/冰女）：疯狂生长 800 半径、5 秒、95 每秒且穿减益免疫，诱捕 5 秒单点、冰封禁制 3 秒 100 每秒，合计 1035 魔法折 776——只抓被位移送进来的那个，不追人。
同步四条定理：`overlapping-controls-pay-the-max-not-the-sum`（verified，重叠只取最长段）、`a-whiffed-initiator-owes-position-and-cooldown-separately`（reasoned，位置账与冷却账独立）、`reflect-counterplay-only-answers-a-damaging-initiation`（reasoned，妖术/诱捕 0 伤害不触发外壳）、`the-bait-must-be-priced-below-the-enemy-initiation-cooldown`（reasoned，诱饵 CD÷对方先手 CD ≤1.7）。`draft.note` 追加本轮说明；decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第409轮：combos 按 type 补最薄的 sustain 与 global，33→36；inference 244→248。
queue 424 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 6 / push 6 / global 5 / sustain 5，最薄的是 sustain 5 与 global 5，本轮不再按「各补 2 套」平铺，而是 sustain 只补 1 套、global 补 2 套，把「延迟」这条主轴一次讲透。
sustain、乘区 vs 格挡的分工（巫妖/维萨吉/潮汐）：冰霜魔盾 45/50/55/60% 与陵卫斗篷四层 32/48/64/80% 相乘得 8% 剩伤，一次 2000 的爆发只剩 160；换成 300 的小段输出，海妖外壳 75 格挡单独就值 25%，比叠乘区更省。判据是交点 D = B/P：75/0.6 = 125，单发低于 125 用格挡、高于 125 用百分比。
global 一、6 秒静默底上倒排两个慢投递（沉默/米拉娜/狙击手）：静默 6 秒即时且穿减益免疫，箭弹速 900、1800 距离飞 2 秒、满档眩晕 5 秒需 1500 外，暗杀瞄准 2 秒——三件都在第 3 秒收束，剩 2 秒补刀撤离；站在 1500 内放箭只有 2.3~3.2 秒眩晕，窗口当场缩水。
global 二、三条线各收一次（破晓者/冰魂/先知）：天光现世 1.7 引导 + 0.8 滞空 = 2.5 秒、落地 130/160/190 + 1.2~1.6 秒眩晕，冰球 1500 速度跨 2000 距离 1.33 秒、即死 12/13/14%，自然之怒每跳 +10%——有兵线那条交给先知、低血核心那条交给冰球、正被推的塔交给空降。
同步四条定理：`flat-block-and-percent-reduction-cross-at-a-single-hit-threshold`（verified，交点 D=B/P，75 对 60% 为 125）、`stacked-percent-reductions-multiply-not-add`（reasoned，60% 与 80% 剩 8%＝92%，三个 20% 只等于 48.8%）、`global-strikes-arrive-late-so-windows-are-counted-backwards`（reasoned，按命中时刻倒排、窗口≥最慢延迟+收尾）、`gravekeepers-cloak-is-a-900-radius-resistance-aura`（reasoned，抗性是 900 半径范围 buff）。`draft.note` 追加本轮说明；decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第408轮：tactics.draft.combos 按 type 再均衡 29→33，inference 242→244。
queue 423 项全 done，按上一轮方向①走：补前现算 teamfight 11 / pickoff 6 / global 5 / push 4 / sustain 3，最薄的是 sustain 3 与 push 4，所以补 sustain +2、push +2，补后 push 6 / sustain 5。
sustain 一、治疗增强叠乘双抗（全能/陈/光法）：神力恩泽 20% 治疗增强与神杖守护天使 50% 是同一个乘区，叠起来 1.8 倍，洗礼 300→540、上帝之手 400→720；再配 20 护甲（系数 2.2）与驱逐 60% 魔抗，奶量先被增强放大、再被抗性折算成 EHP。启示是「治疗排序看谁抗性高」而不是「谁血少」。
sustain 二、百分比治疗只值高血量前排（主宰/艾欧/半人马）：守卫 2~5%、过载 0.5~0.8% 都是按最大生命的比例项，4000 血前排 160+32=192/秒，20 甲折 422 物理 EHP/秒；2000 血同甲只有 96/秒、211。这条与「治疗增强」是两个独立乘区，一个乘血量、一个乘治疗量。
push 三、法术拆塔先带兵（帕格纳/死亡先知/杰奇洛）：幽冥爆轰 320×STRUCTURE 65% = 208，液态火 48×75% = 36/秒（5 秒 180），无兵时背门再叠 50% 变 104 与 18/秒，全部跌破 180/秒自愈；所以胜负手不是技能顺序而是兵线进判定圈的 15.5 秒。
push 四、14 秒塔防预算换高地（恐怖利刃/兽王/暗影萨满）：塔防 7 秒 ×2 点＝14 秒免伤，第一波只逼塔防、第二波亮完才开魔化（35~50 秒、+80 攻击、600 射程）去拆 4900 的二塔；群蛇守卫 10 座 45 秒只用来逼守方离开高地正面站位，不写它对建筑的伤害（无字段）。
同步两条定理：`structure-spell-multipliers-still-pay-the-backdoor-half`（verified，建筑专属倍率与背门 50% 是乘法，有兵/无兵恒差 2 倍）、`percent-max-hp-healing-scales-with-the-frontliner-not-the-healer`（reasoned，百分比治疗价值 = 最大生命 × 比例 × 护甲系数）。`draft.note` 追加本轮说明；decisions 18 branches / 13 checks、matchups 513、rules 65、items 107 未动。

第407轮：tactics.decisions.checks 判据化扩容 8→13，inference 240→242。
queue 422 项全 done，按上一轮方向②走：`decisions.checks` 自第 349 轮建起一直停在 8 条，是本库最陈旧的板块；`branches` 讲「局面→动作」，`checks` 只讲「怎么判」，所以这一轮补的全部是判据而不是新动作。
一、守高先数判定圈里的小兵（4000 基准 + 每倒一座二塔 900 = 4.0k/4.9k/5.8k/6.7k）：保护只看圈里有没有敌方线上小兵，一名就够；圈空的那十几秒是 50% 减伤 + 180/秒自愈的恢复段，对方站着也不交技能。
二、幻象/召唤物压塔的止损阈值：一塔 12 甲折 41.86%，40% 档要 774 原始物理 DPS 才打平自愈、10% 档 3096、2.5% 档 12384；二塔 16 甲为 882/3528/14112。兵线一离开判定圈，幻象只剩 15.5 秒的 40% 延续窗口，之后就全部转走。
三、弃一塔的判据：一笔有效生命账——一塔 3096、二塔 4900，血条只差 1.39 倍而有效生命差 1.58 倍，所以「一塔倒了二塔也守不住」是错的；只有当对面两路兵同时进判定圈、我方给不出两路兵线时才主动弃一塔。
四、买活是 480 秒的硬通货：⌊200+净值/13⌋（10k≈969、20k≈1738）+ 冷却 480 秒 + 下次死亡再 +25 秒，三项叠加才是成本；交完 480 秒按「没有买活」打，反向读法是对方刚买活过就是可打窗口。
五、肉山 480 秒是 HUD、盾 300 秒才是工期：两者差 180 秒为双方无盾裸窗，拿盾按 300 秒排工（前 120 秒必须有建筑目标）。
同步两条定理：`the-dps-floor-to-beat-tower-regeneration-is-the-inverse-of-its-multiplier`（verified，门槛=180÷(倍率×护甲系数)，一塔 774/3096/12384、二塔 882/3528/14112，且 1800 血塔的 10% 档门槛 3096 恰等于其有效生命）；`the-backdoor-detection-ring-widens-per-fallen-second-tier`（assumption，`t2_each` 字段读法无字段可裁决，按「每拆一座 +900」取读法并写明反向读法差异）。`decisions.note` 追加本轮说明；branches 18、combos 29、matchups 513、rules 65、items 107 未动。

第406轮：tactics.draft.combos 按 type 补齐 24→29（global 3→5、pickoff 4→6、sustain 2→3）。
queue 421 项全 done，按上一轮方向①走 type 均衡：teamfight 11 一直最厚，而补前 global 只有 3、pickoff 4、sustain 2，所以本轮只补最薄的三类，每套各押一条可复算的机制，不重复第 196~200 轮与第 405 轮的套路。
global 补两套：①combo-global-iceblast-wrath-haunt（远古冰魄/宙斯/幽鬼）——冰晶爆轰的即死线是最大生命 12/13/14%，25% 魔抗下诅咒 36×12=432 加爆炸 400 折后约 624，雷神之怒 575 折后约 431，合计约 1055；2500 血目标的临界值是 350，所以只要先压到 1405 以下，收尾就不是「再打一轮」而是踩线直接死。②combo-global-silence-charge-sun-strike（沉默/卡尔/裂魂人）——全领域静默 4.5/5.25/6 秒穿减益免疫，但静默不封道具（BKB/莲花/分身照开），暗影冲刺 2.2 秒眩晕配阳炎 1.7 秒延迟的纯粹 175~495，交付窗口只有静默的前 4.5 秒。
pickoff 补两套：③combo-pickoff-hookshot-flare-finger（发条/天怒/莱恩）——过载把钩爪眩晕 1.6 秒拉到 2.4 秒，齿轮用 215 半径围栏而不是 220 伤害，封印 -28% 先于耀（1450 分 2 秒），顺序对了按 -3% 结算 1494、反了只剩 1087；连弹幕 15 段×95=1425 一起算，整套 3.1k（无封印）到 4.3k（封印全覆盖）。④combo-pickoff-dismember-ward-disruption（帕吉/暗影恶魔/巫医）——肢解 2.75 秒 6 跳持锁，守卫 60/90/120 每 0.22 秒即 272~545 每秒纯粹，而崩裂禁锢同样 2.75 秒却不给被钩的人，用来把「能奶能解能换」的救援位从战场上摘掉：摘错方向等于给目标 2.75 秒无敌。
sustain 补一套：⑤combo-sustain-armor-word-shield（树精/术士/亚巴顿）——活体护甲每段最高 120 且每消耗一次减 20，暗言术 45/秒合计 450，无光之盾 120~210 前置格挡；三层的意义是把承伤曲线从「一段被打穿」变成「每段削一截」，对 1450 的单点爆发只是把死亡推迟 1~2 秒。
结果：combos 24→29（+5，补前 teamfight 11 / pickoff 4 / global 3 / push 4 / sustain 2，补后 teamfight 11 / pickoff 6 / global 5 / push 4 / sustain 3）、decisions 18 branches 与 8 checks 未动；inference 240 / matchups 513 / rules 65 / items 107 未动，未改任何公理、旧定理或旧连协正文。`quality_audit.py` 0 error / 0 warning / 1 info，加点审计 126 套 0 错 3 gaps、等级预算 121 strict 0 错 1 变体；页面版本 0.9.134。

第405轮：把第403/404轮的纯伤与幻象判据落到应用层，tactics.draft.combos 20→24、decisions.branches 16→18。
本轮先做一件盘点：queue 420 项全 done，于是按上一轮记下的三条方向走第一条——draft 的 20 套连协自第 200 轮后没再扩，而新补的定理（纯伤溢价、BKB 二值、幻象分档与换血效率、负甲倍率）恰好都缺「阵容级」下游。四套连协各自只押一条定理，不重复第 196~200 轮的团战聚团/全球流套路。
①combo-illusion-tier-chip（幻影长矛手/恐怖利刃/娜迦）：判据是判定圈里有没有我方小兵。有兵幻象吃 40%，无兵掉到 10%（一塔 12 甲 5.81%、二塔 16 甲 5.10%），15.5 秒才回来；PL 幻象 7 秒跨不过重激活、终生 40%，娜迦 26 秒与 TB 34 秒能跨档。反补线一塔 180、二塔 250，于是这套的节奏是「兵进圈才压、兵死就撤、塔血到线下换本体」。
②combo-pure-damage-armor-stack（斧王/巫医/全能）：三个输出口全是纯伤——螺旋 100~160 每 4~7 次受击、死亡守卫 60/90/120 每 0.22 秒（≈272/409/545 每秒）、洗礼 90~300。纯伤跳过护甲与魔抗两通道，对 16 甲/58% 魔抗是 1.96/2.38 倍溢价；克星只有回光护盾类通用格挡与百分比减伤，赤红甲/烟斗在这三人面前是废装。
③combo-bkb-piercing-triple-lock（马格纳斯/谜团/祸乱）：RP 2.5~3.5 秒 + 黑洞 4 秒 + 魔爪 4.75~5.75 秒 = 11.25~13.25 秒硬控，全部穿减益免疫；黑洞 90/135/180 每秒、魔爪 70/110/150 每 0.5 秒都是纯伤口，BKB 期不缩水，而 RP 的 100/200/300 是魔法伤害会被 60% 魔抗压掉——爆发预期不能挂在 RP 上。
④combo-phantasm-armor-shred（混沌骑士/斯拉达/复仇之魂）：CK 幻象 Item Potency 100%，黯灭在幻象身上是全额 -6 甲（其他英雄幻象只有 20% 即 -1.2）；再叠雾霭 -8/-14/-20（18 秒）、恐怖波动 -3~-6（8 秒）、实相裂隙 -4~-7，把 0 甲目标压到 -39 甲、物理倍率 1.70（-20 甲 1.55），四个 CK 单位同时吃这份放大。
另补两条 decisions 分支：对方幻象/召唤物压我塔时「先补兵不先追人」（保护一回来幻象 40%→10%、召唤物→2.5%，低于 180/秒自愈即零进度），以及「买活已用、480 秒窗口内不打输不起的团」（买活 200+净值/13，再买 +25 秒）。
结果：combos 20→24、branches 16→18（共 6 条增量，全部 premises 可回溯）；inference 240 / matchups 513 / rules 65 / items 107 未动，未改任何旧连协或旧分支正文。`quality_audit.py` 0 error / 0 warning / 1 info，加点审计与等级预算审计未受影响；页面版本 0.9.133。

第404轮：幻象数值簇质量审查，inference 233→240（7 条），并把「背门倍率能不能再乘 50%」这条跨轮口径矛盾定死。
本轮起点是审查已有幻象条目时发现的口径分裂：第 403 轮算幻象受保护一塔净率用的是 0.1×0.581=5.81%（没有再乘 50%），而更早的 `summons-pay-1-25-percent` 把 0.025 再乘 0.5 得 1.25%、把 0.1 再乘 0.5 得 5%。两条都自称 verified，却对同一层保护做了不同次数的乘法。
先从 ability_base 把四个幻象英雄的数值拉齐：PL 15% 输出/600% 承伤/7 秒、娜迦 25%~40%/350%/26 秒/3 个、TB 25%~40%/250%/34 秒、CK 60%~100%/350%/30 秒/3 个且 illusion_effectiveness=100%。由此得到三条新定理：①换血效率=输出÷承伤，PL 2.5% 对 CK 28.6%，两端差 11 倍，PL 幻象只能做无伤输出、CK 幻象能当第二核心；②on-hit 相对比=效能÷输出，PL 20/15=1.33 是唯一「道具效果比自己的刀值钱」的，娜迦/TB 40% 输出下只有 0.5，CK 两条链都是 100% 故为 1.0；⑥CK 幻象是唯一 Item Potency 100% 的例外，黯灭在它手上是全额 -6 甲而不是 -1.2。
再把倍率阶梯拼出来：0.4 → 0.1 → 0.025 每级恰好 ×0.25，幻象技能对受保护建筑的 25% 也是同一个 1/4 因子；0.4×0.25=0.10 与 0.10×0.25=0.025 两次整除，说明这是「每降一档乘四分之一」的等比阶梯，而不是 40% 叠两次 50%（那会给召唤物档 0.05，对不上 0.025）。据此判定：公理原文「受保护状态下攻击只造成 10%」「召唤物仅 2.5%」已经把「受保护」写进定义，两个数就是端到端净率，再乘 0.5 等于把同一层保护算两次；旧条 5%/1.25% 属重复计数，写成 assumption 的裁决条，旧条正文不动、引用时以新条为准。
耐久侧补两条：⑤幻象否定 bonus 甲/魔抗却继承属性，血量是全盘继承的（心 +40 力=+800 血），但血量要过承伤倍率——800 血给 PL 幻象只等于约 133 点本体等值生命；⑦幻象时长决定它会不会跨进 10% 档：PL 7 秒短于 15.5 秒重激活，终生停在 40%，娜迦 26/CK 30/TB 34 秒能跨档，兵死后后段 10.5/14.5/18.5 秒掉到 10%。
结果：inference 233→240（verified 85+5=90 / reasoned 147+1=148 / assumption 1+1=2），matchups 513 / rules 65 / items 107 未动；未改任何公理原文与旧定理正文，只新增。`quality_audit.py` 0 error / 0 warning / 1 info（info 仍是 disruptor↔faceless-void）；页面版本 0.9.132。

第403轮：内容层补齐 7 条定理（inference 226→233），落在「纯粹伤害到底跳过哪些减伤层」与「幻象/召唤物推塔的真实倍率」这两条此前没有下游结论的线索上。
本轮先从 damage-types 的「纯伤只被通用减伤削减」与 damage-pipeline 的六步结算链对齐：纯伤跳过的只是护甲、魔抗、类型化固定格挡三层，前置总格挡（魔法盾类）、入向百分比减伤、末位通用格挡照常生效；据此推出纯伤的溢价恰好等于目标抗性倍率（12 甲 1.72、16 甲 1.96、30 甲 2.80，25% 魔抗 1.33、58% 2.38），抗性为零时溢价归零，靠格挡减伤的目标也不吃这套；再把 BKB 的两档口径算式化——非穿透法术魔法伤害 0.75×0.40≈0.30、纯伤归零，穿透法术魔法伤害 0.75、纯伤全额，所以 BKB 期的纯伤是 0 或全额的二值。
幻象这一侧把两条已有数字接上：illusion-rules 的「对建筑 40%」与「受保护建筑再打 25% 折扣」相乘正好等于 building-gating 的 illusion_attack_mult=0.1，再乘一塔 12 甲的 41.9% 得 5.81%，要压过 180/秒自愈需要幻象总面板 3096（10 个即每人 310）；而背门 15.5 秒恢复延迟比波间 14.5 秒空窗长 1 秒，所以只要兵线不断，保护在间隙里来不及恢复、幻象稳定吃 40%，一旦断线只剩 15.5 秒。幻象赏金按 2×等级结算、经验只在被玩家补掉时给，兵线或塔收尾等于把对手这笔收益清零。
另登记 1 条口径冲突：damage-types 说生命移除「三者皆绕开」，damage-pipeline 说它「仍按自身伤害类型吃护甲/魔抗」，两者矛盾且现有字段无法裁决，写成 assumption 并取保守口径，不改公理原文。结果：inference 226→233（verified 80+5=85 / reasoned 146+1=147 / assumption 0+1=1）、matchups 513 / rules 65 / items 107 未动；`quality_audit.py` 0 error / 0 warning / 1 info；页面版本 0.9.131。

第402轮：对位层 506→513，7 条全部补给「出度只有 4」的稀薄英雄

- 选择口径：`matchups` 里每个英雄的出边（作 hero_id 或被 target_id 都算一条）统计后，有 14 个英雄只有 4 条边（hoodwink / jakiro / kez / lich / marci / naga-siren / necrophos / oracle / pangolier / puck / ringmaster / troll-warlord / underlord / witch-doctor）。本轮从这 14 个里挑机制链最容易讲清的 7 个，各补一条出边；配对前先按 `frozenset((hero_id, target_id))` 双向去重（含 synergy），7 个全是新 pair，唯一无序 pair 505→512。

- 7 条新增：①**巫妖 → 巨魔战将（physical）**——冰霜魔盾 45%/50%/55%/60% 全类型减伤 4~7 秒，斜切攻速堆叠（热血战魂 10 层 +150~300、战斗专注 +140~200 攻速与 40%/60%/80% 吸血），且吸血按实际伤害结算，减伤同时减回血；边界是魔盾只有不到一半的覆盖率、近战旋风飞斧 60% 落空会让反伤段空转。②**双头龙 → 幻影长矛手（aoe）**——烈焰焚身 500 宽 10 秒 100/140/180 每秒，按幻象 600% 承伤折算等效 600~1080 每秒，配合液态火（4 秒 CD）逐片清场；边界是 BKB 期间清不动、幻象对建筑只 40% 伤害。③**巫医 → 哈斯卡（damage-type）**——死亡守卫纯伤害 60/90/120 × 0.22 秒 ≈ 272/409/545 每秒，绕开狂战士之血 36%~47.5% 的魔抗，巫蛊咒术 16%~40% 的「已损失生命」正对着哈斯卡的压血曲线；边界是巫蛊满血时不疼、巫医无位移。④**娜迦海妖 + 沙王（control）**——海妖之歌 900/1150/1400 半径 7 秒睡眠锁位，地震 12/16/20 波从 450 长到 450+13×波数，理论总量 720/1120/1600；边界是被睡单位 7 秒回 7%~21% 最大生命，若地震压不过这个回血则净收益为负。⑤**地狱领主 → 地卜师（physical）**——衰退光环 -8%/16%/24%/32% 基础攻击力持续 30~60 秒，地卜师靠敏捷（属性伤害计入基础攻击力）输出且五个身位各自结算，等于把整套物理按 0.68 倍打折；边界是改走白字 +伤害路线会被摊薄。⑥**神谕者 + 斧王（damage-type）**——命运敕令 100% 魔抗 + 缴械给斧王，而斧王的反击螺旋（4~7 次被攻击换 160 纯伤害）与淘汰之刃都是纯伤害，缴械的代价近乎为零；边界是敕令本质是「缴械换魔抗」、涤罪之焰伤害段是否被吸收未取到字段。⑦**帕克 → 修补匠（mobility）**——梦境缠绕 375 半径 5~6 秒、离开 600 就吃 200~400 + 1.5~2.5 秒眩晕，对「再装填 + 闪烁」的循环按次收税；边界是帕克自身伤害偏低（一套 375~712 有效），杀不死 2000+ 血量的修补匠。

- 结果：matchups 506 → 513，basis 分布 physical 53→55、aoe 75→76、damage-type 47→49、control 133→134、mobility 67→68；relation counter 250→255、synergy 142→144、countered_by 114 不变。`quality_audit.py` 0 error / 0 warning / 1 info（info 仍是 disruptor↔faceless-void）；页面版本 0.9.130。数值逐条取自 `data/ability_base.json` 的 attrib，取不到的交互已在正文标不确定，一律只写机制、不写胜率。

第401轮：战术层 timings 补 5 条神符与时钟（13→18），把第397轮两条时钟定理落成时间表

- 为什么是 timings：第 400 轮把建筑定理补到了 objectives，timings 仍停在 13 条，且第 397 轮新增的 `the-rune-bounty-and-day-clock-align-once-every-twenty-minutes`（20 分钟三重节点）与 `a-power-rune-has-a-two-minute-shelf-life`（符寿命 2 分钟）一直没有下游结论；这两个定理正好是「什么时候该去做什么」的纯时钟问题，属于 timings 的职责范围。

- 5 条新增（premises 均可回溯 `rules.json` / `inference.json`）：①**20 分钟三重节点**——强化符 2′、赏金符 4′、昼夜 5′ 的最小公倍数为 20，只有 20:00/40:00/60:00/80:00 会同时「刷两只符 + 视野翻转」，开雾应排到 19:40 出发；②**强化符的货架寿命**——未拾取就在下次刷新消失，场上永远只有最新一颗，所以不存在囤符，抢符窗口是刷新后 2 分钟内而不是那一秒；③**夜袭的 5 分钟预算**——一「天」10 分钟＝白天 5＋夜晚 5，视野 1800→800 只维持 5 分钟，夜袭按「出发—到达—打完—撤回 ≤5 分钟」倒排，跨整点的团战必翻车；④**入夜第一波＝攻城车波**——攻城车每 5 分钟（第 11 波 5:00 起每 10 波）、入夜每 10 分钟，两个节拍在奇数档重合，5/15/25/35 是「视野 800 + 攻城车」的最强拆塔组合，30:00 后每波自带攻城车故不再稀缺；⑤**盾/昼夜/买活三者对齐**——盾 300 秒＝一个昼夜段（带盾 5 分钟必跨一次视野翻转）、买活 480 秒＝肉山最短复活 8 分钟（用买活换盾在时间上是一换一），盾期内只刷钱不打建筑会白送 3 分钟无盾窗口。

- 结果：`data/tactics.json` 的 timings 13 → 18（objectives 18 不变），七板块结构不变（index 中 `data/tactics.json.count` 仍为 7）；本轮未引用任何版本数值。`quality_audit.py` 0 error / 0 warning / 1 info（info 仍是 disruptor↔faceless-void）；页面版本 0.9.129。

第400轮：战术层 objectives 补 5 条推塔节奏（13→18），把第397轮两条建筑定理落成可执行判据

- 为什么是 tactics.objectives：第 350 轮之后七板块都能判真假，但 objectives 仍停在 13 条「目标是什么」，缺一条「一座塔要打多久、什么时候该停」的时间账。第 397 轮新增的 `building-armor-makes-the-second-tower-worth-1-58-first-towers` 与 `backdoor-reactivation-is-15-5-seconds-so-one-wave-buys-one-window` 两条定理一直没有下游结论消费，本轮把它们与 `the-last-ten-percent-of-a-tower-is-a-steal-window`、`summons-pay-1-25-percent-against-a-backdoored-building`、`glyph-of-fortification` 一起落成 5 条 objective。

- 5 条新增（每条 premises 都能在 `rules.json` 或 `inference.json` 查到同 id）：①**二塔的工时**——一塔 EHP 3096、二塔 4900，推二塔是 1.58 个一塔而不是血条的 1.39 倍，排计划按「还差几波兵」而不是「血条快没了」；②**塔的最后一成血量**——10% 反补线（一塔 180 / 二塔 250 血）只奖励一次跨过，分段磨等于不断送反补判定，跨不过就这一趟不碰；③**召唤物与幻象的净效率**——无兵时 50% 减伤 + 180/秒自愈，幻象剩 5%、召唤物剩 1.25%，二塔要打出约 39 万原始物理伤害才推得动，召唤物只做补伤害与卡位；④**一波兵只买 15.5 秒**——窗口＝本波兵存活 + 15.5 秒（15+0.5 残留），两波之间约 14.5 秒空窗，开拆要压在兵到塔前 3~5 秒；⑤**塔防用在空窗后半段**——塔防只有 7 秒，空窗 14.5 秒，早开等于把免疫浪费在减伤期，正确用法是盖住「下一波兵到之前那一击」，代价是 6 分钟充能与 12 分钟仅两次额度。

- 结果：`data/tactics.json` 的 objectives 13 → 18，七板块结构不变（index 中 `data/tactics.json.count` 仍为 7）；本轮不引用任何版本数值，5 条全部是规则推导。`quality_audit.py` 0 error / 0 warning / 1 info（info 仍是 disruptor↔faceless-void）；页面版本 0.9.128。

第399轮：内容层补新的最薄两类（matchups 498→506，vision 4 / damage-type 4）

- 为什么是这两类：第 398 轮后 basis 分布 control 133 / aoe 75 / mobility 67 / sustain 56 / physical 53 / damage-type 43 / resource 38 / vision 33，vision 与 damage-type 成了新的最薄两类。8 条全部为新 pair（写入前按 frozenset 双向去重，497 → 505 个唯一无序 pair），数值逐条取自 `ability_base.json` 的 `attrib`。

- vision 4 条：**宙斯 → 赏金猎人**（雷神之怒对全体敌方英雄 275/425/575，打击前给每人 600 范围真实视域 3 秒、CD 130；雷击 600 范围真实视域 5 秒、CD 6，两层不同粒度的反隐；边界：3 秒只点亮「此刻」，赏金渐隐 0.25 秒可重新隐身）；**血魔 → 编织者**（焦渴 visibility_threshold_pct=25% 才给视野与真实视域并 linger 4 秒；缩地 550 移速 4 秒 + 割裂纯粹按位移 45%/50%/55% 结算；边界：时光倒流回 5 秒前血量可一次抹平这笔账）；**血魔 → 力丸**（常驻隐身靠刀光谍影渐隐 4/3/2 秒，25% 血线以下才被焦渴点亮；边界：烟幕 400 半径沉默会让血魔放不出割裂）；**幽鬼 → 克林克兹**（鬼影重重给每个敌方英雄各生成一只鬼影，6 秒、35%/50%/65% 攻击力、2 秒恐惧，空降把本体送到骨隐步中的克林克兹身边；边界：鬼影承受 200% 伤害可被清掉锚点）。

- damage-type 4 条：**祸乱之源 → 哈斯卡**（蚀脑 90/160/230/300、魔爪每 0.5 秒 70/110/150、虚弱 12/18/24/30 每秒三段全 Pure；狂战士之血满档只追加 15%/20%/25%/30% 魔抗，牺牲跳跃的 80% 魔抗只覆盖跳跃瞬间；边界：魔爪 5.75 秒引导怕打断，蚀脑 300 不随血量成长）；**伐木机 → 斯温**（死亡旋风 60/120/180/240、锯链 45/105/165/225、飞轮 70/140/210+50/70/90 每秒全 Pure，战吼 14 护甲一分不减；活性护甲满 40 层 +28 甲 +32 回复/秒 ≈ 2.68 倍物理 EHP；边界：三段 bkbpierce 均为 No，BKB 窗口斯温可硬拆）；**上古巨神 → 幻影刺客**（自然秩序满级 100% 剥离基础护甲与基础魔抗、375 半径；PA 护甲几乎全部来自敏捷与 1 点基础护甲，装备护甲不受影响；边界：光环必须巨神本人站到 375 内，PA 600 检测半径的模糊可先手贴脸）；**殁境神蚀者 → 哈斯卡**（奥术天球 Pure、按自身剩余魔法 9%/10%/11%/12% 结算、每次攻击耗当前魔法 20%，星体禁锢偷 25% 最大魔法并禁锢 4 秒；边界：精华变迁 30% 触发决定天球能否持续，不是固定 DPS）。

- 结果：matchups 498 → 506（vision 33→37 / damage-type 43→47）；`quality_audit.py` 0 error / 0 warning / 1 info（info 仍是 disruptor↔faceless-void 双向保留）；页面版本 0.9.127。飞轮与锯链的 bkbpierce 本轮已核实为 No；天球与 BKB 的逐字交互未取到字段，正文标不确定。

第398轮：内容层补 basis 最薄两类（matchups 490→498），全部按 ability_base 数值推机制

- 为什么是 matchups：basis 分布 control 133 / aoe 75 / mobility 67 / physical 53 / sustain 52 / damage-type 43 / resource 34 / vision 33，sustain 与 resource 是最薄的两类，且第 397 轮新定理与这两类接口最多。8 条全是新 pair（写入前按 frozenset 双向去重，现存 489 → 497 个唯一无序 pair）。

- sustain 4 条：**远古冰魄 → 噬魂鬼**（盛宴 1.45%~3.25% 最大生命、撕裂伤口 20%~50% 转治疗、感染 2%~4% 回复三层全是回复项，冰晶爆轰霜冻禁疗 10~12 秒把三层同时清零；边界：狂暴减益免疫 3~6 秒可吃空判定、斩杀阈值 12%~14% 打不穿高血量）；**远古冰魄 → 戴泽**（暗影波 85~145 伤害+等量治疗、薄葬 3%~9% 治疗增幅、虚无投影 225~375 治疗全部归零，薄葬本身阻止死亡所以打不穿，克制产出是「薄葬后血条无法回补」）；**不朽尸王 → 军团指挥官**（决斗是 4/4.5/5 秒双向 EHP 竞赛，腐朽偷 4 力量 35 秒削最大生命、满级 CD 4 秒可落两次，血肉傀儡 20%~30% 伤害增幅把阈值提前；边界：强攻是否强驱散未取到字段，标不确定）；**寒霜飞龙 → 噬魂鬼**（极寒之拥 4 秒物理免疫让盛宴与撕裂伤口两条通道全停，寒冬诅咒 100% 免伤但强制打队友＝借刀，严寒烧灼 4%~10% 最大生命惩罚高血量；边界：狂暴能否挡诅咒标不确定）。

- resource 4 条：**卡尔 → 美杜莎**（魔法盾 2 伤害/蓝、98% 吸收，EMP 满档烧 700 蓝＝1400 点盾 EHP + 420 伤害再耗 412 蓝，一次约 1110 蓝≈2200 EHP；边界：自身一套 465 蓝，打空就是纯亏）；**小强 → 美杜莎**（神智爆裂 35% 最大法力伤害 + 20% 烧蓝，2000~2500 蓝池约 700~875 伤害；边界：石化凝视 CD 90 必须先行确认）；**小强 → 帕格纳**（爆裂按蓝池定价、幽冥守卫按施法次数收税对小强四发低效、衰老反而给小强加 16%~40% 法术伤害；边界：生命汲取引导必须用穿刺打断）；**帕格纳 → 光法**（冲击波 175 蓝触发守卫 110+1.6×175=390 反噬、致盲 350；查克拉蓝耗 0 不触发；边界：冲击波 1550 > 守卫 1400，光法可站圈外放波）。

- 结果：matchups 490 → 498（sustain 52→56 / resource 34→38）；`quality_audit.py` 0 error / 0 warning / 1 info（info 仍是 disruptor↔faceless-void 双向保留）；页面版本 0.9.126。数值逐条取自 `data/ability_base.json` 的 `attrib`，两处判定顺序取不到字段已写「标不确定」；本轮未取公开样本，一律只写机制、不写胜率。

第397轮：内容层补齐 8 条定理（inference 218→226），全部从公理推出

- 本轮转向推理层：inference 自第 384 轮停在 218 条，是全库最久未动的板块（queue 412 项已全部 done，无现成待办）；本轮补后共 226 条。8 条全部要求 premises 指向已有的 `rules.json` id，无一条引用英雄/装备数值，故不涉及任何版本数据核实。
- 防御与建筑交叉 4 条：①`building-armor-makes-the-second-tower-worth-1-58-first-towers`——一塔 1800 血 12 甲、二塔 2500 血 16 甲，按 `EHP = HP×(1+0.06·A)` 得 3096 与 4900，比值 1.58，只看血条会低估二塔工时 58%（verified）；②`the-last-ten-percent-of-a-tower-is-a-steal-window`——`deny-rules` 塔 10% 可反补 ⇒ 一塔 180 血、二塔 250 血，配合 `damage-pipeline` 的分段结算，推出「磨」是多次反补判定机会、「爆发」只有一次（reasoned）；③`magic-mitigation-and-disable-duration-are-two-separate-axes`——魔抗走减伤层、状态抗性走状态层，两者在 `damage-pipeline` 上不相交，堆魔抗不缩短控制（reasoned）；④`summons-pay-1-25-percent-against-a-backdoored-building`——背门倍率 幻象 0.1 / 召唤物 0.025 再叠 50% 减伤，净效率 5% 与 1.25%，远低于 180 血/秒自愈（verified）。
- 时间窗与时钟 2 条：⑤`backdoor-reactivation-is-15-5-seconds-so-one-wave-buys-one-window`——重激活 15.5 秒 + 兵线 30 秒 ⇒ 一波兵买到「本波存活 + 15.5 秒」，两波之间约 14.5 秒保护已恢复的空窗（verified）；⑥`the-rune-bounty-and-day-clock-align-once-every-twenty-minutes`——强化符 2 分钟、赏金符 4 分钟、昼夜 5 分钟，`lcm(2,4,5)=20`，三重节点只在 20:00 / 40:00 / 60:00（20:00 恰为日出）（verified）。
- 资源分配 2 条：⑦`xp-share-radius-1500-decides-who-gets-nothing-from-a-fight`——经验是 1500 半径硬边界、圈内平均摊、30 级仍占份，故「站多远」等于「拿不拿到」（reasoned）；⑧`a-power-rune-has-a-two-minute-shelf-life`——「未拾取则下次刷新时消失」把符的寿命钉死为一个 2 分钟周期，场上永远只有最新一颗，囤符等于丢下一颗（verified）。
- 结果：inference 218 → 226（verified 75+5=80 / reasoned 143+3=146，合计 226）；`quality_audit.py` 0/0/1；页面版本 0.9.125。

第396轮：质量审查转向加点自洽层，新增加点预算检查工具

- 起因：`audit_skill_plans.py` 只查「then 里有 MARK、预算等式 = 14、含 18 级、pending 条数、why 长度」，不查 then 里每个等级段到底给谁加了几档。第 393 轮 `lion` 曾在 9 级与 13 级两次把妖术写「满级」（合计 5 档）而审计没报，说明这一层是空白。
- 新增 `scripts/check_leveling_budget.py`（只读，`--write-report` 写 `data/leveling_budget_report.json`）：按 then 的「N 级 / N~M 级」段落做三项判定——L1 等级标记须严格递增且不重不漏覆盖 9~14（正文里回溯「X 级拿到」的小数字自动跳过）；L2 每段第一个出现的技能中文名（去空格标点后比对 `ability_base.name_zh`）即该段加点对象；L3 `order` 次数 + 该段跨过的等级数不得超过 `cap_of`，合计须 6 点 / 总数 14，给 18 级第三档的必须是那条只到 2 档的技能。4 档技能数不等于 3 的（如 4 条基础）只记变体、不判错。
- 首跑 121 套查出 1 处真错：`ember-spirit` 的无影拳 order 3 + then 2 = 5 档，超 cap 4；已把该套 then 重排为「9~14 级各 1 点」（炎阳索 2→3→满 + 残焰 2 档 + 无影拳满 + 烈火罩满），三基础 12 + 终极技 2 = 14 自洽。
- 另有 5 套技能中文名与 `ability_base.name_zh` 不一致，已统一：`luna` 月之轨道 → 环月、`morphling` 属性变换（转敏）→ 属性变换（敏捷获取）、`slark` 咸水短刃 → 海浪短刀、`storm-spirit` 超载 → 超负荷、`tinker` 机器行军 → 机械行军 / 重新装填 → 再装填。
- `dark-willow` 是「4 条基础 + 双大招（作祟 cap 3、恐吓 cap 3）」结构，8 点 order 下做不到三基础各 4 档，实际分配为暗影之境 4 / 荆棘迷宫 3 / 作祟 3 / 诅咒王冠 2 / 恐吓 2；按变体记录并补 pending，不改预算等式（改动会与 audit 的 BUDGET 口径冲突）。
- 结果：加点自洽 0 error / 1 变体；`audit_skill_plans.py` 126 套 / 121 strict / 5 legacy，0 error / 0 warning；`quality_audit.py` 0/0/1；页面版本 0.9.124。

第395轮：skill_plan 旧格式改写第 11 批（4 套），余下 5 套为 14 点无解变体

- 本轮 4 套：`warlock`、`weaver`、`winter-wyvern`、`witch-doctor`。做法同前几批：用 `audit_skill_plans.py` 的 `cap_of` 逐条算档位，数清 `order` 那 8 点花在哪，再把 `then` 重排成「9~14 级补满三基础 4/4/4 + 终极技 2 档 = 14 点」，末尾带 MARK 句、预算等式与 18 级第三点。
- 本批补点：暗言术满（45）+ 剧变 1→4（650 半径 / 20% 每秒 / 上限 100%）+ 混乱之祭 2 档（术士）；虫群 2→4（33 每击、5 次攻击销毁）+ 缩地满（190 伤害 / 6 秒 CD）+ 连击满（65）+ 时光倒流 2 档（编织者）；极寒之拥 2→4（56 基础每秒 + 4.5% 最大生命每秒）+ 碎裂冲击 3→4（320 伤害 / -36%）+ 寒冬诅咒 2 档（寒冬飞龙）；巫蛊满（40% 已损失生命）+ 药剂满（100 基础 / 6 次弹跳）+ 巫毒疗法 2→4（50 每 0.33 秒）+ 死亡守卫 2 档（巫医）。
- 另扩写 12 条偏短 `order.why`（术士 3、编织者 4、寒冬飞龙 1、巫医 4）与 1 条 `talents.why`（编织者 15 级 +90 缩地伤害），给术士、巫医各补 1 条 pending（剧变引导被打断的代价未建模、巫毒疗法 heal 每 0.33 秒与 mana_per_second 按秒两套口径的换算未核实）。
- 结果：严格格式 117 → 121、legacy 9 → 5，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.123。
- 剩余 5 套 legacy 均属「14 点口径无解」：`beastmaster`（野性之心 cap 0 占 1 点，需 12+1+1）、`broodmother`（孵化蜘蛛 3 档已在 order 满，12+3=15）、`clinkz`（骨隐步只 3 档，需 11+3）、`dragon-knight`（龙族血统单档无成长数组）、`lone-druid`（熊灵 cap 0 占 1 点，只剩 13 点）。要统一须先放宽审计脚本的 `BUDGET`/`MARK` 口径，本轮不改脚本，原因留在各套 `pending` 与 `backlog.meta.next`。

第394轮：skill_plan 旧格式改写第 10 批（7 套）

- 本轮 7 套：`arc-warden`、`undying`、`ursa`、`venomancer`、`viper`、`visage`、`void-spirit`。做法同前几批：用 `audit_skill_plans.py` 的 `cap_of` 逐条算档位，数清 `order` 那 8 点花在哪，再把 `then` 重排成「9~14 级补满三基础 4/4/4 + 终极技 2 档 = 14 点」，末尾带 MARK 句、预算等式与 18 级第三点。
- 本批补点：乱流 3→4 + 磁场 1→4（天穹守望者，风暴双雄 14 级 2 档）、噬魂 1→4 + 墓碑 2→4（不朽尸王，血肉傀儡 14 级 2 档）、震撼大地 1→4 + 超强力量 2→4（熊战士，激怒 14 级 2 档）、毒蛇撕咬 1→4 + 瘟疫守卫 2→4（剧毒术士，恶性瘟疫 14 级 2 档）、腐蚀皮肤 1→4 + 幽冥剧毒 2→4（冥界亚龙，蝮蛇突袭 14 级 2 档）、灵魂超度 1→4 + 陵卫斗篷 2→4（维萨吉，召唤佣兽 14 级 2 档）、异化 1→4 + 残阴 2→4（虚无之灵，太虚之径 14 级 2 档）。
- 另扩写 4 条偏短 `order.why`（熊战士 3/5/7/8 级：怒意狂击 20/28/36 与超强力量 5 次的收益对比）与 1 条 `talents.why`（熊战士 25 级双充能，注明 95 蓝的代价），给不朽尸王、熊战士、冥界亚龙、维萨吉各补 1 条 pending（血肉傀儡单值移速与僵尸时长、超强力量 slow_resist/abilityduration 是否仍生效、腐蚀皮肤 duration/max_range 作用面、佣兽 recall_duration/max_distance 与石像形态回复是否共享）。
- `beastmaster` 仍不硬套：野性之心 `beastmaster_inner_beast` 的 `cap_of=0`（data_gaps 记录在案）且在 `order` 的 8 级占 1 点，三基础 12 + 终极技 2 + 召唤点 1 = 15，只能走「12 + 1 + 1」变体；本轮不改审计脚本，原因留在该套 `pending`。
- 结果：严格格式 110 → 117、legacy 16 → 9，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.122。

第393轮：skill_plan 旧格式改写第 9 批（6 套）

- 本轮 6 套：`bane`、`lifestealer`、`lion`、`pangolier`、`shadow-shaman`、`sven`。做法同前几批：用 `audit_skill_plans.py` 的 `cap_of` 逐条算档位，数清 `order` 那 8 点花在哪，再把 `then` 重排成「9~14 级补满三基础 4/4/4 + 终极技 2 档 = 14 点」，末尾带 MARK 句、预算等式与 18 级第三点。
- 本批补点：噩梦 1→4 + 虚弱 2→4（祸乱之源，魔爪 12 级 2 档）、狂暴 2→4 + 撕裂伤口 1→4（嗜血狂魔，感染 14 级 2 档）、法力吸取 0→4 + 妖术 3→4（莱恩，死亡之指 14 级 2 档）、幸运一击 1→4 + 甲盾冲击 2→4（石鳞剑士，地雷滚滚 14 级 2 档）、妖术 2→4 + 枷锁 1→4（暗影萨满，群蛇守卫 14 级 2 档）、战吼 0→4 + 风暴之拳 3→4（斯温，神之力量 14 级 2 档）。
- 本批首次撞上「14 点预算无解」：`broodmother` 的孵化蜘蛛（3 档）在 `order` 的 1/3/7 级已满档，三基础 12 + 终极技 3 = 15 点超出 8+6=14；`lone-druid` 的熊灵 cap 为 0 却在 1 级占 1 点，只剩 13 点落在三基础与终极技上。两套都只差 1 点，硬套会写出假的 MARK 句，本轮不动，把原因写进各自 `pending` 并记进 `backlog.meta.next`（要严格化需先放宽 audit 口径）。
- 另扩写 14 条偏短 `order.why`（嗜血狂魔 3 条、莱恩 3 条、暗影萨满 4 条、斯温 4 条）与 1 条 `talents.why`（斯温 25 级），给嗜血狂魔、莱恩、暗影萨满、斯温各补 1 条 pending（盛宴百分比口径与叠加上限、裂地尖刺判定形状与法力吸取 60→120 跳档、苍穹震击跳弹衰减与超级守卫触发条件、巨力挥舞宽度是否随天赋放大与神之力量减速抗性生效期）。
- 结果：严格格式 104 → 110、legacy 22 → 16，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.121。
第392轮：skill_plan 旧格式改写第 8 批（8 套）

- 本轮 8 套：`techies`、`templar-assassin`、`terrorblade`、`tidehunter`、`timbersaw`、`tinker`、`troll-warlord`、`underlord`。做法同前几批：用 `audit_skill_plans.py` 的 `cap_of` 逐条算档位，数清 `order` 那 8 点花在哪，再把 `then` 重排成「9~14 级补满三基础 4/4/4 + 终极技 2 档 = 14 点」，末尾带 MARK 句、预算等式与 18 级第三点。
- 本批补点：爆破起飞 2→4 + 活性电击 1→4（工程师）、隐匿 1→4 + 灵能之刃 2→4（圣堂刺客）、倒影 1→4 + 魔化 2→4（恐怖利刃）、海妖外壳 2→4 + 巨浪 1→4（潮汐猎手）、活性护甲 2→4 + 伐木锯链 1→4（伐木机）、部署炮塔 1→4 + 机器行军 2→4（修补匠）、旋风飞斧近战 3→4 + 狂战士之怒 0→4（巨魔战将）、怨念深渊 1→4 + 衰退光环 2→4（孽主）。
- 本批两个形态值得记：`troll-warlord` 的狂战士之怒是 0 档起步直接补满 4 点（概率型被动只有攻速到位才兑现）；`tinker` 的部署炮塔在 `order` 里只有 1 档，`then` 要连补 3 点，而「重新装填」只补到第二档（1.25 秒引导留到 18 级）。
- 另扩写 13 条偏短 `order.why`（修补匠 5 条、巨魔战将 4 条、潮汐 3 条）与 1 条 `talents.why`（巨魔 20 级），给潮汐、修补匠各补 1 条 pending（外壳击杀叠层口径、装填魔抗字段）。
- 结果：严格格式 96 → 104、legacy 30 → 22，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.120。

第391轮：skill_plan 旧格式改写第 7 批（8 套）

- 本轮 8 套：`silencer`、`skywrath-mage`、`slardar`、`slark`、`sniper`、`spectre`、`spirit-breaker`、`storm-spirit`。做法同前几批：用 `audit_skill_plans.py` 的 `cap_of` 逐条算档位，数清 `order` 那 8 点花在哪，再把 `then` 重排成「9~14 级补满三基础 4/4/4 + 终极技 2 档 = 14 点」，末尾带 MARK 句、预算等式与 18 级第三点。
- 本批补点：遗言 3→4 + 奥术诅咒 2→4（沉默使）、上古封印 3→4 + 震荡光弹 0→4（天怒）、守卫冲刺 3→4 + 深海重击 0→4（斯拉达）、突袭 3→4 + 咸水短刃 0→4（斯拉克）、瞄准 1→4 + 爆头 2→4（狙击手）、折射 2→4 + 如影随形 1→4（幽鬼）、威吓 3→4 + 巨力重击 0→4（裂魂人）、超载 3→4 + 电子涡流 0→4（风暴之灵）。
- 八套的终极技都只有 3 档，因此 18 级第三点统一落在终极技上；`slark` 是特例——黑暗契约与突袭已在 `order` 里满级，`then` 那 6 点里必须整段补 0 档的咸水短刃（4 点）与暗影之舞第二档。
- 另扩写 15 条偏短 `order.why`（斯拉克 5 条、风暴之灵 4 条、天怒 3 条、沉默使/斯拉达/狙击手各 1 条），给 `silencer`、`skywrath-mage`、`slark`、`storm-spirit` 各补 1 条 pending（诅咒惩罚计时口径、鹰隼智力倍率、契约自伤减免、球状闪电蓝耗封顶）。
- 结果：严格格式 88 → 96、legacy 38 → 30，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.119。

第390轮：skill_plan 旧格式改写第 6 批（8 套）

- 本轮 8 套：`pugna`、`queen-of-pain`、`razor`、`riki`、`rubick`、`sand-king`、`shadow-demon`、`shadow-fiend`。做法同前几批：用 `audit_skill_plans.py` 的 `cap_of` 逐条算档位，数清 `order` 那 8 点花在哪，再把 `then` 重排成「9~14 级补满三基础 4/4/4 + 终极技 2 档 = 14 点」，末尾带 MARK 句、预算等式与 18 级第三点。
- 本批补点：幽冥守卫 1→4 + 衰老 2→4（帕格纳，汲取留到 12 级 2 档）、痛苦尖叫 2→4 + 闪烁 1→4（痛苦女王）、等离子场 3→4 + 风暴涌动 0→4（雷泽）、闪烁突袭 2→4 + 绝杀秘技 1→4（力丸）、隔空取物 2→4 + 奥术至尊 1→4（拉比克）、沙尘暴 3→4 + 尾螫 0→4（沙王）、崩裂禁锢 1→4 + 散播 2→4（暗影恶魔）、灵魂盛宴 1→4 + 魔王降临 2→4（影魔）。
- 八套仍全部落在默认口径，说明它对「三基础 4 档 + 三档终极技」的组合（力丸的刀光谍影、影魔的魂之挽歌、沙王的地震、雷泽的风暴之眼、拉比克的技能窃取、帕格纳的生命汲取、暗影恶魔的邪恶净化、痛苦女王的冲击波）同样成立，无需变体。
- 修正一处结构性矛盾：`riki` 原 `order` 在 6 级给了绝杀秘技、却在 `then` 里按「6 级取大招」写；本轮把 6 级改为 `riki_backstab`（刀光谍影，回隐延迟 4/3/2 秒、击杀经验 100/200/300），并同步改写 3/5/8 级三条短 `why` 与 25 级 `talents.why`，`pending` 里「大招未进 order」的旧说明一并改掉。
- 结果：严格格式 80 → 88、legacy 46 → 38，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.118。

第389轮：skill_plan 旧格式改写第 5 批（8 套）

- 继续 `meta.next` 候选，本轮 8 套：`natures-prophet`、`nyx-assassin`、`ogre-magi`、`oracle`、`outworld-destroyer`、`phantom-assassin`、`phantom-lancer`、`puck`。做法仍是逐套算档位、核 `order` 已花的 8 点，再定 9~14 级那 6 点补哪条。
- 本批补点：传送 1→4 + 发芽 3→4 + 自然感召 3→4（先知）、尖刺外壳 1→4 + 神智爆裂 2→4（司夜）、嗜血术 0→4 + 引燃 3→4（食人魔）、命运敕令 0→4 + 气运之末 3→4（神谕者）、责难 1→4 + 星体禁锢 2→4（黑鸟）、飘忽不定 1→4 + 幻影突袭 2→4（幻刺）、神行百变 1→4 + 幻影冲锋 1→4（长矛手）、幻象法球 2→4 + 相位转移 1→4（帕克）。
- 八套全部落在「三基础 12 点 + 终极技 2 点 = 14 点」的默认口径，说明这条口径对召唤流、百分比魔法流、增益流、治疗流、蓝量池、闪避物理核、幻象平A、位移法核都成立；`并列`与`多重施法`这两个 cap=3 的终极技仍在 18 级补第三档。
- 顺手修正一处旧文错误：`ogre-magi` 原 `then` 写「12 级多重施法（4 次 15%）」，但 `ability_base` 里 4 次施放 15% 属第 3 档（18 级），12 级只有「3 次 30%」。
- 另扩写 6 条短 `order.why`（食人魔 3 条、幻刺 3 条）、2 条短 `talents.why`（幻刺 25 级、长矛手 15 级）与 2 条短 `swap_when`（先知 15/25 级），给食人魔、幻刺各补 2 条 pending。
- 结果：严格格式 72 → 80、legacy 54 → 46，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.117。

第388轮：skill_plan 旧格式改写第 4 批（8 套）

- 继续 `meta.next` 候选，本轮 8 套：`lina`、`luna`、`lycan`、`medusa`、`meepo`、`morphling`、`naga-siren`、`night-stalker`。做法仍是逐套算档位、核 `order` 已花的 8 点，再定 9~14 级那 6 点补哪条。
- 本批补点分布：光击阵 1 + 炽魂 4、月刃 1 + 月之轨道 4、嗥叫 3 + 野性驱使 2、分裂箭 1 + 罗网箭阵 4、洗劫 3 + 地之束缚 2、属性变换 3 + 变体打击 1、镜像 3 + 诱捕 2、伤残恐惧 2 + 午夜盛宴 3。四个「0 点基础」直接补满 4 级的套（lina 炽魂、luna 月之轨道、medusa 罗网箭阵）与三个「先补满已开的一条」的套形成对照，正好说明不能按同一个模板套。
- 每套 `then` 补齐三段：结构性说明（`15~17 级 3 点结构性不可用`）、预算等式（`三基础 12 点 + 终极技 2 点 = 14 点`）、18 级第三点；扩写 8 条短 `order.why`（lina 3 条、luna 5 条，全部 ≥40 字并按 `ability_base` 的伤害/冷却数值写）；给 `lina`、`luna` 各补 1 条 pending（炽魂叠层计入方式、月之轨道两个半径口径）。
- `meepo` 那套额外写明「通用大招档位是 6/12/18，本骨架把第二档放在 14 级；早一档只多一只分身，总点数不变」，避免与历史写法冲突时看不出差异。
- 结果：严格格式 64 → 72、legacy 62 → 54，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.116。

第387轮：skill_plan 旧格式改写第 3 批（8 套）

- 继续 `meta.next` 候选①，本轮 8 套：`faceless-void`、`gyrocopter`、`huskar`、`jakiro`、`juggernaut`、`keeper-of-the-light`、`legion-commander`、`leshrac`。做法仍是逐套核档位：先用 `ability_base` 的 `mana_cost` / `cooldown` / `attrib` 档数算每条技能可加点上限，再核 `order` 那 8 点花在哪、9~14 级这 6 点该补什么。
- 本批的补点分布互不相同：时间膨胀 4、追踪导弹 3、心炎 3、冰封路径 3、治疗守卫 3、查克拉魔法 3、勇气之霎 3、撕裂大地 3 各占大头，另一条基础各 2 点，终极技统一在 14 级到 2 档。这说明「三基础 12 点 + 终极技 2 点 = 14 点」对这些英雄成立，不需要像 clinkz 那样用变体口径。
- 每套 `then` 补齐三段可判定内容：结构性说明（`15~17 级 3 点结构性不可用`）、预算等式、18 级第三点；扩写 9 条短 `order.why` 与 2 条 gyrocopter `talents.why`（全部 ≥40 字并按 `ability_base` 数值写）；给 `faceless-void`、`jakiro`、`juggernaut` 各补 1 条 pending（时间膨胀每层伤害是否独立计时、冰火交加结算方式、剑舞概率是否随档位变）。
- 必要修正 1 条：`huskar` 的 caveat 原写「心炎 1.5~3 秒沉默」，但 `ability_base` 字段名是 `disarm_duration`，心炎是缴械不是沉默，本轮改正，`then` 也按缴械写。
- 结果：严格格式 56 → 64、legacy 70 → 62，`audit_skill_plans.py` 0 error / 0 warning / 3 条数据缺口；`quality_audit.py` 0/0/1；页面版本 0.9.115。

第386轮：skill_plan 旧格式改写第 2 批（8 套）

- 继续 `meta.next` 候选①，本轮 8 套：`chaos-knight`、`chen`、`dazzle`、`death-prophet`、`disruptor`、`earthshaker`、`enchantress`、`enigma`。
- 做法与上一批一致，但逐套点数增量不同，不是换名字套模板：先按 `ability_base` 的 attrib / mana / cooldown 档数算出每条技能的可加点档位，再核 `order` 那 8 点花在哪、还缺几点。缺得最多的是 chaos-knight（实相裂隙 1 点 + 混沌一击 4 点）、death-prophet（沉默 2 + 吸魂 3）、disruptor（力场 2 + 瞥视 3）、earthshaker（图腾 3 + 沟壑/余震各 1）、enigma（凋零 3 + 憎恶/召唤各 1）；chen 与 enchantress 则要在三条基础之间分摊。
- 每套 `then` 都重排成「9~14 级补满三条基础 4/4/4 + 终极技 2 档」的 14 点口径，并补齐三段可判定内容：结构性说明（`15~17 级 3 点结构性不可用`）、预算等式（`三基础 12 点 + 终极技 2 点 = 14 点`）、18 级第三点。改写时按 caveat 里的属性和冷却写「为什么是这一档」，不引用任何无法核实的胜率或出场数据。
- 顺带修正：`order.why` 短于 40 字的扩写 4 条（dazzle 薄葬、death-prophet 地穴虫群、disruptor 风雷之击、earthshaker 沟壑）；`pending` 只有 3 条的（death-prophet、earthshaker）各补一条「本轮把 then 改成可判定写法、不给分支树」。
- 跳过两套并写进 backlog：`dragon-knight`（龙族血统在数据源只有单档 +2 回血/+2 护甲，档位不可核实）、`clinkz`（骨隐步只有 3 档，三基础最多 11 点，`12 + 2 = 14` 不成立，需「三基础 11 点 + 终极技 3 点 = 14」的变体口径）。
- 结果：严格格式 48 → 56、legacy 78 → 70，`audit_skill_plans.py` 仍 0 error / 0 warning / 3 条数据缺口；剩余 legacy 70 套，页面版本 0.9.114。

第385轮：skill_plan 旧格式改写第 1 批（8 套）

- 按 backlog `meta.next` 候选①开工：把 legacy 的 `then` 从散文改成可判定写法。本轮 8 套：`abaddon`、`axe`、`anti-mage`、`bloodseeker`、`bristleback`、`doom`、`drow-ranger`、`crystal-maiden`。
- 做法不是套模板：先用 `ability_base` 的 attrib/mana/cooldown 档数算出每个技能的**可加点档位**，再核 `order` 那 8 点已经花在哪、还缺哪些点，然后把 `then` 重排成「9~14 级补满三条基础 4/4/4 + 终极技 2 档」的 14 点口径，并补上三段可判定内容：结构性说明（`15~17 级 3 点结构性不可用`）、预算等式（`三基础 12 点 + 终极技 2 点 = 14`）、18 级第三点。
- 顺带修正：短于 40 字的 `order.why` 按 `caveat` 里的数值改写（axe 3 条、anti-mage 4 条、bristleback 2 条）；`pending` 只有 3 条的补一条「本轮把 then 改成可判定写法、未给分支树」。
- 本轮特意跳过两套：`broodmother`（孵化蜘蛛只有 3 档）与 `clinkz`（骨隐步只有 3 档）——三基础凑不满 12 点，`12 + 2 = 14` 对它们不成立，硬套会写出与实际点数不符的等式。这类英雄需要「三基础 11 点 + 终极技 3 点 = 14」的变体口径，已写进 backlog `meta.next`，留待下一批处理。
- 结果：严格格式 40 → 48、legacy 86 → 78，`audit_skill_plans.py` 仍 0 error / 0 warning / 3 条数据缺口；`hero_builds` 条目数仍 127，其余 78 套未动，页面版本 0.9.113。

第384轮：质量审查——5 件零引用老件公开裁定 + 一处口径矛盾修正

- queue 已全 done，本轮转质量审查：把此前「刻意不接」的 5 件零引用件一次性公开裁定，结论写进各自 `coach_note` 末尾。
- 接入 2 件（进情境位，均按「鞋位升级替换」处理，不是第二双鞋、不与其它鞋叠移速）：莫迪吉安战靴→冥魂大帝/噬魂鬼（核心位已持相位鞋+臂章，满六格后合成压格）；宽容之靴→维萨吉（核心位已持静谧之靴+战鼓）。两处都写明「什么时候合」与「开主动的血线/站位边界」。
- 不接入 3 件：圣剑（死亡即掉落、敌人捡起后变 Free Rapier，与常规「死亡不掉装备」相反，属零容错件）；迈达斯之手（用即时战力换未来经济，收益随时间衰减，与核心成装窗口抢钱）；碎颅锤（深渊之刃的组件，重击线已由深渊条目覆盖）。
- 零引用口径说明：按英雄方案计，本轮后仍零引用的只有 removed 的 `eternal-shroud` 与上述 3 件「明确不推荐」；假眼（`observer-ward`）不在任何英雄方案里，但仍在 pos5 通用视野模板中被引用。
- 这三件的 `core_for` 从 `[1]`/`[1,2,3]` 置空（沿用库内 `greater-horn-of-battle` 的空 `core_for` 惯例），修掉「页面标成核心位、正文却写不推荐」这个会直接污染 LLM 教练结论的矛盾。
- 新增 1 条定理 `slot-compression-trades-gold-for-a-slot`（inference 217→218，premises 引 `item-slots` 与 `economy-sources`）：融合件净收益＝功能升级收益＋腾格机会成本−图纸金，腾格项在前五格阶段≈0、六格满后陡升，所以「能合就合」是把图纸金提前锁进还没产生收益的格位；这也解释了「组件重复合理」与「多双鞋不能并列计入方案」。
- 条目数：items 107（不变）、hero_builds 127（不变，改的是 3 个英雄的情境位 / `coach_note` / `review.note`）、inference 217→218、matchups 490（不动）。
- 审计 0 error / 0 warning / 1 info；页面重建后版本串 1 次。

第383轮：按 backlog 候选把次薄的 damage-type 补一档（35→43），matchups 482→490（489 唯一 pair），并把两条底层定理写进 inference（215→217）。7 条 counter + 1 条 synergy，全部围绕「伤害走哪条通道」：**全能骑士 → 幻影刺客**（守护天使 700 半径、4/4.75/5.5 秒物理免疫、蓝 125~225、CD 100/90/80，幻影刺客的暴击 200%/325%/450%、窒息之刃 65~80 + 攻击 25%~70%、闪烁 +75~150 攻速全在物理通道，免疫窗口里连致命专注都叠不起来；边界：免疫只覆盖物理、一次团只能交一次、驱逐只防魔法跟进）；**哈斯卡 → 拉席克**（狂战士之血 10% 生命时 30% 最大魔抗 + 170/220/270/320 攻速 + 25%~70% 力量回血，魔抗按乘法叠加把每段魔法压到 0.525 倍；边界：恶魔敕令 40 次纯粹爆炸每次 9/16/23/30 不吃魔抗，满血时魔抗为 0）；**敌法师 → 拉席克**（法术反制 +14%/21%/28%/35% 与基础 25% 相乘，主动外壳只反弹指向性，而撕裂大地/闪电风暴/脉冲新星全是 AoE，真正起作用的是被动魔抗与蓝池压制；边界：纯粹爆炸不吃魔抗、1.7 秒眩晕、9 级前只有 14%）；**敌法师 → 帕格纳**（幽冥爆轰 95/170/245/320 与生命汲取 150/250/350 每秒全在魔法通道，抽蓝让两条线一起断供；边界：幽冥守卫 1400 半径按每点蓝 1~1.6 反伤，对高蓝池的敌法师是反向风险，进场先拆 3~6 格）；**剧毒术士 → 圣堂刺客**（折光 3/4/5/6 层 × 30 点、17 秒、每段独立扣层，而毒刺 9/秒、瘴气 10~100 每 3 秒、毒蛇撕咬 10~40 每 0.5 秒、守卫 16~40 攻、恶性瘟疫按最大生命 2%/3%/4% 每秒，几秒就把折光打空；边界：折光按段吸收且不分伤害类型，与「物理格挡只挡物理」不是一回事）；**帕格纳 → 骷髅王**（本命一击 160%/200%/240%/280%、骷髅 34~49 + 对英雄 24~36，衰老 3.5 秒虚空把这段物理整段关掉，并让后续魔法多受 16%~40%；边界：冥火爆击是魔法会被放大、虚无挡不住绝冥再生）；**远古泰坦 + 斯温（协同）**（自然秩序 375 半径只削基础护甲/魔抗 40%~100% 的百分比、不动额外护甲，把护甲收益整段抹掉后斯温 +110%/150%/190% 神之力量的分裂物理吃满；边界：护甲圈挂本体、魔抗圈挂灵体，要分头落位）；**哈斯卡 → 宙斯**（宙斯四条伤害线全魔法，狂战士之血残血 30% 魔抗把每段压到 0.525 倍，静电场按当前生命百分比与残血转向同向；边界：牺牲落地后 3~5 秒才是宙斯反打窗口、雷击 0.35 秒微晕反复打断）。两条新定理：**per-instance-block-is-a-hit-frequency-multiplier**（固定格挡按段结算，收益≈N×段数、只对物理通道生效，护甲在格挡之后结算故护甲越高占比越低）、**ethereal-window-trades-physical-for-magic**（虚无＝物理整段关掉 + 敌方魔法放大，价值＝窗口时长×对手物理占比）。数值逐条取自 data/ability_base.json，蓝耗与伤害类型有库内 heroes.json 既有口径的按既有口径；本轮未取到这些对位的公开样本，8 条一律只写机制判定、不写胜率。审计 0 error / 0 warning / 1 info。

第382轮：按 backlog 候选补 basis 最薄的两类（resource 30、vision 29），matchups 474→482（481 唯一 pair）。resource 4 条都落在「蓝是预算」上：**祈求者 → 修补匠**（EMP 675 半径、2.9 秒延迟、按雷元素最多抽 700 蓝，抽掉部分的 60% 折魔法伤害，把一轮再装填的蓝预算打掉；边界：EMP 不穿减益免疫、可被基恩传送/魔瓶回蓝化解，价值是打乱循环不是永久断蓝）；**司夜刺客 → 殁境神蚀者**（神智爆裂按最大魔法 20%~35% 打伤并烧 12.5%~20%，同时削掉奥术天球 9%~12% 最大魔法伤害、责难护盾的 9%~12%、神智之蚀的魔法差；边界：精华变迁 30% 概率回 40% 最大魔法，必须在同一窗口打完，星体禁锢能躲复仇）；**敌法师 → 变体精灵**（属性变换每秒 10 蓝、每秒搬 4~16 属性，烧蓝等于同时断掉变身预算与法力虚空燃料；边界：蓝空不等于击杀，法力虚空是魔法伤害会吃魔抗与 BKB）；**帕格纳 → 风暴之灵**（幽冥守卫 1400 半径按「50~110 + 每点魔法 1~1.6」反伤，而球状闪电启动 25 + 7.5% 最大魔法、每 100 距离 10 + 0.65%，百分比制蓝耗让反伤水涨船高；边界：守卫只有 3~6 格血可拆、不穿减益免疫，衰老符号方向按假设处理）。vision 4 条都写清「真视窗口 vs 隐身时长」的时间账：**斯拉达 → 米拉娜**（雾 18 秒正对月之暗面 18 秒、5 秒 CD 无缝续，-20 甲让集火几乎不做减伤；边界：雾是单体，五人隐身只能点一个，25 级前可被驱散）；**赏金 → 树精卫士**（追踪 25 秒单体真视，让每次树边隐身都在明面；边界：单体、抓不到全队藏树，活体护甲全球救援不受标记影响）；**宙斯 → 司夜刺客**（雷击 600 半径 5 秒真视、6 秒 CD 对 45~55 秒复仇几乎全程覆盖；边界：尖刺外壳会反晕、复仇附 4 秒破坏关掉静电场、真视只有 600 半径）；**宙斯 + 狙击手（协同）**（3~5 秒短真视把不可见目标变成可被暗杀锁定的目标，瞄准 3 秒 +75~300 射程与 500~1250 额外视野，暗杀 300~500 并对命中类道具额外 20%~50% 威力；边界：窗口必须压上 2 秒瞄准、暗杀不穿减益免疫、视野叠加按加算理解属假设）。数值逐条取自 data/ability_base.json；本轮未取到足够对局样本，8 条一律只写机制判定、不写胜率。审计 0 error / 0 warning / 1 info。

第381轮：把第379轮补进装备库、却一直零引用的 8 件全部接进英雄位（items 仍 107、hero_builds 仍 127）。判定标准沿用第380轮的双重锚点「机制可回溯到 rules/inference + 有既有路线锚点」，因此散件只接给已把它当底件用的英雄：**梅肯斯姆 → 陈**（核心已占卫士胫甲，梅肯是其底件；1775 金买 1200 半径 +2.5 回血光环与 250 点群疗、CD50/蓝100，补「队伍站在一起时的持续掉血」，同队多件不叠；边界：250 是按次固定回复挡不住 300 以上爆发，光环要队友在 1200 内才累积，蓝要与上帝之手抢）；**先锋盾 → 潮汐猎人**（情境位已有赤红甲，先锋盾是其底件；60% 概率格挡 50、按每一段伤害独立结算，对高攻速/兵线/幻象/连击型普攻与塔下、远古长时间驻留最明显，海妖外壳本身就是每段减伤加驱散，两者叠同一场景；边界：不给魔抗护甲，单发高额物理只挡一段，不触发的 40% 就是完全无减伤）；**漩涡 → 先知**（核心已是雷神之锤；+25 伤害/+25 攻速、25% 触发 110 魔法链电弹 4 目标，树人加传送的分带吃清线清野速度，链电也按目标数吃幻象海；边界：单挑只是多一小段魔法伤害，魔法伤害吃魔抗，攻速上限要等锤子）；**散华 → 钢背兽**（核心是散夜对剑；+16 力量/+25 慢速抗性/+16% 生命回复增益，背朝敌人长时间换血越拖越值，慢速抗性对付减速追击；边界：7.33 后不再是旧版状态抗性，不缩短眩晕缠绕，对面 70% 减疗先削回血增益，慢速抗性压时长还是压强度未核实）；**夜叉 → 混沌骑士**（核心是幻影斧；+16 敏捷/+15 攻速/+6% 移速，补本体在实相裂隙 300~450 牵引后「拉过来打不到」的追击速度；边界：移速上限 550 在全部加成后生效，幻象只吃属性攻击力、不吃攻速移速散件，抗减速走散夜对剑）；**树之祭祀 → 军团指挥官（前期位）**（前期位此前为空，7/秒×16 秒共 112 点、被攻击不打断，适合边被点边吃线，决斗前把血线拉回安全区；边界：别等见底再吃、需要树做载体、能否共享未写明）；**净化药水 → 拉比克（前期位）**（核心奥术鞋、前期位为空，25 秒共 150 蓝，60 金能多放两轮隔空取物/弱化能流；边界：被英雄或 Roshan 碰即中断，喝的位置要同时「点不到」与「在己方视野圈内」，对面有消耗手段改魔芒果或仙灵之火，与魔瓶别叠用）；**仙灵之火 → 灰烬之灵（前期位）**（前期位为空，85 点瞬回 CD5，一次贴身对拼可能吃到两次、实际价值近 170，+2 伤害补「差一点没补到」的刀；边界：只回血不解减益，被先手控住时交不了，别算进保命预算）。做法仍是只做追加：核心位与既有情境/前期条目一律未改，每条新装备在该英雄 coach_note 末尾补「什么局面才买 + 边界」并同步 review.note。零引用集合从 14 条降到 6 条（removed 的 eternal-shroud 与 5 件刻意不接的老件）。审计 0 error / 0 warning / 1 info。

第380轮：把「零引用装备」往英雄身上接（items 仍 107、hero_builds 仍 127）。先按「这件装备有没有被任何出装引用」重新盘点，13 件老零引用件里只有 8 件有机制与既有路线的双重锚点，就只接这 8 件：**双蛇杖 → 水晶室女**（核心已有原力法杖，Force 推敌附 175 伤害 + 40% 减速 2 秒；被动 Empower 由冰封禁制这类单体指向技能触发，冰霜新星是范围技不触发）；**破天 → 哈斯卡**（由情境位已有的天堂之戟 2400 + 散华 2000 + 闪避护符 1300 + 配方 300 合成，缴械 15 秒 CD 在 500 内有敌方英雄时加速 125%、约压到 6.7 秒，+25% 闪避与低血量高回复叠物理 EHP；边界：缴械禁不了技能，+20% 治疗增幅能否放大狂战士之血未核实）；**铸星 → 杰奇洛**（陨星锤升级，被动天界光耀只由自身造成的控制结束触发，冰封路径眩晕结束即追加 3 秒灼烧，与主动灼烧可叠；主动仍是 2 秒引导、175 蓝/CD24，建筑只吃 75%）；**永恒之链 → 天怒法师**（340 半径群体定身 2 秒 + 真视，可作用于隐身与雾中单位；与阿托斯之棍共享冷却，不能与阿托斯连着用；定身不封施法，定身那半不穿减益免疫、真视那半穿）；**影之灵龛 → 大地之灵（前期位）**（灵魂之瓮的组件，875 金、30 生命每秒 8 秒，充能靠 1500 内英雄死亡）；**魔龙枪 → 卓尔游侠（前期位）**（飓风长戟的组件，2000 金买远程 +130 距程比憋大件更快改善站位）；**大战号角 → 先知**（0 金魔方掉落、全地图、三路各一波高级士兵，只有敌方 6 兵营全破才升 Mega，须捡、不能攒）；**风之杖 → 寒冬飞龙**（极寒之拥挡物理，吹风补躲魔法爆发与弹道的 2.5 秒无敌，弱驱散清不掉强控，6800 只在经济溢出时考虑）。另 5 件刻意不接并记理由：莫迪吉安战靴与宽容之靴都是鞋（与「核心只能一双鞋」冲突，要接得替换既有鞋位）、圣剑零容错（只在领先兑现或必须翻盘时出）、碎颅锤与深渊之刃功能重复、迈达斯之手是经济投资件会与跳刀/BKB 抢钱窗口。做法上只做追加：核心位、既有情境/前期条目一律未改，每条新装备都在该英雄 coach_note 里补「什么局面才买」与边界，并同步 review.note。审计 0 error / 0 warning / 1 info。

第379轮：把「装备库覆盖」先做成一次盘点再补（items 99→107）。盘点口径是「这件装备有没有被任何出装引用」：99 件里有 15 件从未出现在 21 套通用模板或 127 套英雄专属的任何核心/情境/前期位——永恒之蔽、双蛇杖、莫尔迪基安护足、破天、锻星炉、圣剑、缚灵索、观察者守卫、大战号角、魔龙枪、风之杖、影之灵龛、迈达斯之手、宽容之靴、碎颅锤；另有五类整项缺项：团队续航、抗压格挡、攻速刷钱、三件套散件、对线消耗品。本轮只补缺项本身 8 件、不重排既有引用：**梅肯斯姆** 1775（自身 +5 甲、1200 半径 +2.5 回血光环、主动 250 群疗 CD50 耗蓝 100、add_nostack_debuff 多件不叠治疗）；**先锋盾** 1700（+250 生命/+4.5 回血、60% 概率格挡 50 近战/25 远程，按段结算所以克高攻速与多段小伤害）；**漩涡** 2950（+25 伤害/+25 攻速、25% 概率 110 魔法伤害弹 4 目标 650 半径 0.25 秒延迟 0.2 秒内置 CD、幻象 100% 效能、魔法结算不吃护甲）；**散华** 2000（+16 力量/+25 慢速抗性/+16% 生命回复增益）——这件顺手纠了一个口径：item_base 已无 status_resistance 字段，rules.status-resistance 写的是旧版「状态抗性乘法叠加、压缩控制时长」，7.33 之后拆成慢速抗性与生命回复增益，所以不能拿散华推「控我更短」；**夜叉** 2000（+16 敏捷/+15 攻速/+6% 移速，百分比移速受 550 上限约束）；**树之祭祀** 90（3 次、7 回血/秒×16 秒、被攻击不打断）；**净化药水** 60（25 秒 +6 蓝/秒共 150 蓝、被英雄或肉山攻击立刻中断）；**仙灵之火** 65（+2 伤害、主动回 85 生命 CD5、一次对拼可能吃到两次）。每件的 coach_note 都写成「什么时候买、克什么、别指望什么」三段；成本与 attrib 全部取自 item_base.json 的 7.42 基线，cost_source 统一标「未与 7.42a 逐项复核、价格待核」，四类不确定项（梅肯 250 治疗是否被生命回复增益放大、慢速抗性压时长还是压强度、树之祭祀能否共享给友军、7.42a 价格变动）显式标为未核实。审计 0 error / 0 warning / 1 info。

第378轮：matchups 补 7 条机制型 synergy（467→474、473 唯一 pair），刻意补两组最薄的 basis：resource 28→31、vision 27→29，另 physical +1（复仇之魂→圣堂刺客）、damage-type +1（帕格纳→宙斯）、sustain +1（艾欧→美杜莎），pair 全部双向去重通过。七条的核心算式：①光之守卫→风暴之灵——查克拉魔法 0 蓝、CD 20/17/14/11 回 105/170/235/300 蓝并减 2.5/3.5/4.5/5.5 秒 CD，而球状闪电是「25 + 7.5% 最大法力」激活、每 100 距离再 10 + 0.65%，且没有冷却，所以固定回蓝对越远的切入越不值钱、减 CD 也只压残影那个 3.5 秒的键（压到 0 下限），等于把蓝换成「残影—超负荷」的更高节拍。②光之守卫→美杜莎——魔法盾 2 点伤害/1 点魔法、98% 吸收，300 蓝≈588 点通用减伤，且它是前置层不是魔抗，对物理/魔法/纯粹同价；美杜莎的蓝漏在秘术异蛇（80~125 蓝、回 15%）、石化凝视 250 蓝与魔法盾本身，分裂箭 0 蓝 0 CD 所以「刷钱不吃蓝、换血狂吃蓝」。③赏金猎人→狙击手——追踪 50 蓝、CD 6/5/4、25 秒、bkbpierce、+6%/10%/14% 增伤、自身 80~240 金与 1200 内队友 40~120 分红，瞄准 3 秒 +75~300 射程与 500~1250 额外视野，暗杀 300/400/500 且对 on-hit 道具效力 +20%/35%/50%，追踪 25 秒远长于瞄准 3 秒所以可循环。④血魔→狙击手——焦渴 THIRST 阈值 100%、可见阈值 25%、linger 4 秒，割裂按位移距离 45%~55% 掉血且 bkbpierce，把「不许跑」与「跑也被点亮」闭环，狙击手只要算「这一发暗杀能否打到 25% 以下」。⑤复仇之魂→圣堂刺客——恐怖波动 -3/-4/-5/-6 甲 8 秒叠隐匿 -2/-4/-6/-8 甲 6 秒，重叠 6 秒共 -14 甲，按线性负甲算增伤；复仇光环 +10%/15%/20%/25% 只乘基础攻击力，与隐匿 50~200 点固定加值不同乘区，两者相加不是相乘。⑥帕格纳→宙斯——衰老 3.5 秒让目标受到的魔法伤害提高（源数据记为 -16%~-40%，负号是记法、方向按表头判定），宙斯雷击 6 秒 CD、弧形 1.6 秒 CD，3.5 秒窗口吃 2~3 次雷击与 6~8 次弧形，乘区对高段数法术收益更高；幽冥守卫再按对手施法法力 1~1.6/点反制。⑦艾欧→美杜莎——羁绊转移 55%~115% 生命/魔法回复、过载 7 秒 +110 攻速与 14% 法强，转移来的每 1 点魔法经魔法盾放大成 1.96 点有效生命。全部数值逐条取自 `data/ability_base.json` 的 attrib；口径不确定处已在 reason 内标假设（查克拉 SELF BONUS 30% 的作用面、衰老负号写法、焦渴可见半径、瞄准视野与基础视野的叠加方式、恐怖波动两条无名表头），并同步改写 `meta.mechanism_note` 与 `index.json` 的 467→474 计数。

第377轮：skill_plan 不增样张，转做已有 126 套的一致性与字段完整性审查，把审查固化成 scripts/audit_skill_plans.py（加 --write-report 输出 data/skill_plan_audit.json）。硬错 8 族对全部 126 套生效：7 子键与键序、confidence 三档取值、order 8 条且 level 依次 1..8、技能在 ability_base 且属本英雄槽位、同一技能出现次数不超过其可加点档位、talents 4 条层级 10/15/20/25 且 pick 存在于 talents.json 该层、text_zh 与源文件逐字一致、pending 非空、caveat 900 字符内。新格式约定只对 then 里带「15~17 级 3 点结构性不可用」的 40 套查，并新增一条算术自检：「三基础 a 点 + 终极技 b 点 = c」必须 a+b=c 且 c=14（8 点 order + then 6 点），把点数预算从散文变成可判定的等式。旧格式 86 套（前 101 个里先做的批次）没有这句、pending 允许 3 条，按 legacy 统计不判错，也不回填散文。结果 0 error / 0 warning：126 套 504 条天赋 text_zh 全部与 talents.json 逐字一致、pick 全部落在本英雄对应层级，40 套严格格式的预算等式全部成立；登记 3 条单值数据缺口（野兽之心、龙族血统、熊灵，只有单值或 Hidden 字段没有成长数组），三套的 pending 里原本已写明，故不改 order。

第376轮：技能加点/天赋样张从 121 个扩到 126 个，新增远古冰魄、齐天大圣、上古巨神、邪影芳灵、玛尔茜。本轮首次处理「四基础各 4 档 + 终极 3 档 = 19 点 > 15 点上限」的取舍：邪影芳灵把暗影之境与作祟满级、荆棘迷宫压到 3 点、诅咒王冠压到 2 点；齐天大圣把乾坤之跃判为随丛林之舞升级的子技能，档位 4 但不占 order 一点，才腾出三基础满级。增益/削弱型被动（自然秩序的百分比削甲削魔抗、如意棒法的攻击与吸血、神枪在手的副目标触发率、超自然的每层 1pct 法伤）不占 order 位，但乘数口径写进 caveat，不臆造结算顺序；召唤类终极技只按阵型/持续/护甲定档（猴子猴孙不写士兵伤害，唤魂不写亡魂单体伤害）。审计 0 error / 0 warning / 1 info，页面 0.9.104。

第375轮：技能加点/天赋样张从 116 个扩到 121 个，新增黑暗贤者、蝙蝠骑士、发条技师、玛西、森海飞霞。主题是「光环牵引与抓人类位移技的档位表达」，三处写法进 note：过肩摔、回身踢、粘性燃油这类位移键同时承载距离/眩晕/减速与伤害，order 按「距离 + 控制时长 + 伤害」合并定档而不拆成两条；发条的超速运转、喷气背包、装甲力量在 attrib 里全是单值或标 Hidden，不进 order 但必须在 caveat 里说明本表只覆盖三基础 + 终极四槽；复制之墙与一箭穿心两个终极技档位口径分开写，前者补幻象攻击继承与接触伤害，后者只补满蓄伤害与减速，都不动射程与蓄力时长。普通一拳、才思敏捷、闷烧树脂、特快专递、诱敌奇术、猎手旋镖、一箭穿心释放、林渊旅人这些单值或 Hidden 技能判 0 档。审计 0 error / 0 warning / 1 info，页面 0.9.103。

第374轮：技能加点/天赋样张从 111 个扩到 116 个，新增巨牙海民、赏金猎人、艾欧、树精卫士、天涯墨客。主题是「位移与隐身类技能的档位表达」，三处写法进 pending：雪球、暗影步、羁绊这类技能把位移与控制/隐身/回复写在同一个键上，order 按「窗口时长 + 眩晕 + 距离」合并定档而不拆成两条；树精自然蔽护、赏金职业猎人、艾欧衡势属于先天被动，隐身形态不随技能点成长，判 0 档；艾欧降临返回 12 秒固定、档位只压 3.5→3 秒施法前摇，这类传送终极技不按伤害排。酒友、海象飞踢、发动雪球、严寒、暗影情谊、拉近/拉远幽魂、羁绊断开、丛林之眼、暗绘、墨痕这些单一数值或 Hidden 技能判 0 档。顺带把 meta.skill_plan.structure 从旧的六段描述修正为实际七键。审计 0 error / 0 warning / 1 info，页面 0.9.102。

第373轮：技能加点/天赋样张从 106 个扩到 111 个，新增骷髅王、半人马战行者、大地之灵、杉羽、凤凰。主题是「位移与复活/召唤类终极技的档位表达」，三处写法进 pending：绝冥再生（220/110/0 蓝）与超新星（6/8/10 生命格）这类复活型终极技第一点价值最高、后面补的是冷却与复活产物；白骨护卫把骷髅兵的能量点、攻击力与对英雄加成全写在基础技能 attrib 里，因此正常占点（与酒仙三个战士只写在大招 attrib 里形成对照）；凤凰冲击 15% 生命消耗、烈日炙烤每秒 5%，这类高生命代价技能按「1 点即用、档位只补输出」排。马到成功、骑乘、血盆大口/喷吐、发射烈火精灵、残岩、残岩魔咒、猎枪、消逝之光、开足马力、吸血灵魂这些单一数值或 Hidden 技能一律判 0 档。审计 0 error / 0 warning / 1 info，页面 0.9.101。

第372轮：技能加点/天赋样张从 101 个扩到 106 个，新增宙斯、灰烬之灵、玛尔斯、马格纳斯、酒仙。主题是「召唤与位移类技能的档位表达」，三处写法进 pending：残焰与激活残焰是同一套终极技的放置段与跳回段，按子技能随父升级处理、不单独占点；元素分离把大地/狂风/烈火三个战士的生命与攻击力写在终极技 attrib 里、没有独立技能槽，只在大招补档时一起补；神圣一跳与巨角冲撞这类位移技按「先 1 点保命、位移距离成长到能穿阵型再补满」处理。雷云、霹雳之手、长角抛物在 ability_base 标 Hidden、只有单一数值，与静电场、无畏、坚固核心、壮胆酒、献祭心一起判 0 档。审计 0 error / 0 warning / 1 info，页面 0.9.100。

第371轮：技能加点/天赋样张从 96 个扩到 101 个，新增小小、昆卡、炼金术士、尼奥罗夫、帕吉。这一批的主题是「被动与攻击附加型技能到底占不占点」，写法增量是把三类技能分开判：可加点被动（竭心光环 0.8%~2.3% 每秒、腐蚀兵械 7~16 层、潮汐使者是 Autocast/Attack Modifier）正常占点；先天被动（贪魔的贪婪、统帅朗姆酒、腐肉堆积）无档位、一律不占点；抓树带出的扔树与父技能同为 4 档，沿用上一轮的「随父升级」处理、不单独占点。尼奥罗夫的死亡脉冲伤害字段在 ability_base 里缺表头，这一套只引用治疗量与半径，不引用伤害。审计 0 error / 0 warning / 1 info，页面 0.9.99。

第370轮：技能加点/天赋样张从 91 个扩到 96 个，新增凯、百戏大王、朗戈、破晓辰星、原始兽。这一批的主题是「新英雄与数据源不完整时的保守写法」，写法增量是给 order 补了两条「一点多技能」的合法表达：凯的两套武器按 switch_weapons 描述「技能会一起升级」处理，order 只排长刀侧名字、一点同时升镜像技能（四对镜像技能档位数 4/4/4/3 完全一致）；朗戈的三首乐曲与两栖狂想曲同为 3 级，按随大招同步升级处理、不单独占点。聚光灯与砸这类单一数值、无成长档位的技能判 0 档排除，不硬凑进 order。审计 0 error / 0 warning / 1 info，页面 0.9.98。

第369轮：技能加点/天赋样张从 86 个扩到 91 个，新增风行者、米拉娜、复仇之魂、巫妖、全能骑士。这一批的主题是「辅助与三号位混合、同一技能既是输出也是保命」，写法增量是把「一个技能同时承担两条职责时先给谁」的取值顺序固定下来：先按该技能在两条职责上的数值共同定档（洗礼 90~300 治疗与纯粹伤害同层、冰霜魔盾 45%~60% 减伤与减速同层），天赋再只补其中一条；风行者顺带验证「三基础各 4 档 + 大招 3 档」时 15~17 级共 3 点结构性不可用。审计 0 error / 0 warning / 1 info，页面 0.9.97。

第368轮：技能加点/天赋样张从 81 个扩到 86 个，新增痛苦女王、影魔、圣堂刺客、司夜刺客、裂魂人。这一批是「先手型高爆发、终极技与核心节奏强耦合」组：冲刺 / 穿刺 / 突袭这类决定先手时长的技能先满，终极技只按 6/12/18 三档拿，并把「三基础 12 点 + 终极技 2 点 = 14，15 级第 1 点结构性不可用」写进 then 的统一句式；影魔的三段毁灭阴影在 hero_base 占三个槽位、按「同一次加点同时升级 200/450/700」处理，已写进 caveat 与 pending。审计 0 error / 0 warning / 1 info，页面 0.9.96。

第367轮：技能加点/天赋样张从 76 个扩到 81 个，新增帕克、雷霆、暗影恶魔、祸患、莱什。这一批是「终极技 6 级只占 1 点」组：五套都在 6 级给终极技 1 点、7~8 级立刻回补基础技能，then 里写明「终极技档位增量小于基础技能满级增量」的判断依据。另把「0 档槽位」的判定从「attrib 为空」扩成「attrib 里没有任何数组且 mana/cd 都是单值」，一次排除八个槽位（以太漂移、噩梦终结、暗影剧毒释放、邪恶净愈、虚无主义、不稳定电流、大肆污染、妮塔莎脓血）。审计 0 error / 0 warning / 1 info，页面 0.9.95。

第366轮：技能加点/天赋样张从 71 个扩到 76 个，新增娜迦海妖、恐怖利刃、幽鬼、陈、魅惑魔女。这一批是「先天技能占槽、终极技为被动」组，用来压 order 在最不利的槽位排布下还能不能填满 8 步：娜迦海妖的三基础（镜像 / 诱捕 / 激流）之外，捕捞（Channeled）与鳗鱼皮（Passive）两个先天技能排在槽位中间；恐怖利刃的狂魔（Hidden）、怵潮（四个字段全带 SCEPTER 前缀）、暗黑团结（Passive）同理；幽鬼只剩三个可加点基础技能（荒芜是固定 23.5 纯伤的先天被动，空降是 0 档子技能），用 4+2+2 的重复分布填满 8 步；陈的狂热者 attrib 全是常数、定不出档位，只能当先天技能排除；而魅惑魔女的终极技不可侵犯本身就是纯被动、只有 3 档（-110/-160/-210），order 里根本不存在「第 4 技能 4 级」这个位置，改用重复的魅惑与推进补位——这是本轮最硬的一处结构验证。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5~6 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（前缀 naga_siren_ / terrorblade_ / spectre_ / chen_ / enchantress_ 恰好与 slug 同名，另含每技能档位上限、本层 pick 存在性、why 与 swap_when 长度下限）。本轮把档位上限的算法改严：不再只看 attrib 条目数，而是取「mana_cost 列表 / cooldown 列表 / attrib 里数组值的长度」三者的最小值，以覆盖惑幻这种 cd 是单值、幻象继承是数组的技能。数据源边界：镜像承伤 350% 与攻击 25%~40% 常数数组混排、激流「每 6 次攻击」的计数域、海妖之歌神杖与提前停止口径；魔化「基础攻击间隔 1.5」与本体 BAT 是替换还是取优、魂断保底与 15 级天赋 -25% 的叠加方式、怵潮整组 SCEPTER 字段、暗黑团结幻象范围；折射 350~700 的距离衰减函数、鬼影重重神杖恐惧三项、幽鬼之刃两个空 header 半径；神圣劝化「全图目标」与「对本体验化传送」是否叠加、神力恩泽冷却数组末尾空串、上帝之手对召唤物的结算；魅惑数量与时长常数数组混排、推进距离伤害的函数形式、密友全无档位、不可侵犯仅 3 档。审计 0 error / 0 warning / 1 info，页面 0.9.94。

第365轮：技能加点/天赋样张从 66 个扩到 71 个，新增恩吉玛、虚空之灵、工程师、石鳞剑士、殁境神蚀者。这一批仍属「一槽 Hidden」，但换了验证方向：五个英雄的隐藏被动（事件视界 / 内在锋芒 / M.A.D. / 命运垂青勇者 / 精华变迁）都排在终极技之前的第 4 槽，工程师在第 5 槽还多出一个 Hidden 的雷区标识，压的是「终极技之后仍有隐藏技能」的排布。另验证三件事：**同一技能自带两段距离**（虚张声势 冲刺 575~800 与刺剑 850 是两个字段）；**同一技能自伤与收益同源**（爆破起飞 对自身当前生命 20% 换 400 半径 500 伤与 1.4 秒眩晕）；**按资源差结算的终极技**（神智之蚀 0.35 魔法差系数，惩罚满蓝核心）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5~6 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含 enigma_ / void_spirit_ / techies_ / pangolier_ / obsidian_destroyer_ 前缀映射，注意 void-spirit → void_spirit_、outworld-destroyer → obsidian_destroyer_ 均与 slug 不同名；另含每技能档位上限、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。数据源边界：事件视界仅 5% 移速减缓、内在锋芒 attrib 为空、雷区标识整键 Hidden、翻滚与命运垂青勇者 Hidden；恶魔召唤 DURATION 40 与生命消耗口径、虚灵 6 次攻击分裂上限、午夜凋零固定值与百分比叠加序、黑洞神杖半径字段、憎恶跳数间隔与触发次数关系；异化两项 0% 占位与 header 为空项、太虚之径走充能制、残阴牵引成长、额外物品威力乘区；M.A.D. 触发条件、感应地雷三档与 6/12/18 门槛、OUTER DAMAGE 径级、爆破起飞 MAX HP 占位、活性电击子技能联动；虚张声势双距离叠加、甲盾冲击三项 0% 占位、地雷滚滚双半径、幸运一击对四段刺击的判定；精华变迁触发条件、奥术天球冷却归零语义、星体禁锢对友军口径、神智之蚀魔法差定义与幻象 0% 占位、责难魔法加成语义。审计 0 error / 0 warning / 1 info，页面 0.9.93。
第364轮：技能加点/天赋样张从 61 个扩到 66 个，新增剧毒术士、伐木机、沙王、帕格纳、美杜莎。这一批是「一槽 Hidden（个别两槽）」组，压四种结构：**隐藏被动不参与加点**（毒刺 / 腐尸毒 / 湮灭专家 / 冷血动物标 Passive+Hidden，伐木机的喷火装置与暴露疗法同时隐藏，四槽只剩三到四个可加点技能，8 步仍靠主升四档 + 双点两档 + 终极技一档 + 再补一档填满）；**同一被动两种载体**（毒刺本体是一次性数值，瘟疫守卫按 50% 效能继承）；**同一技能双形态**（锯齿飞轮掷出后在场上持续结算，由 shredder_return_chakram 回收，该键 attrib 为空）；**两种非线性结算**（恶性瘟疫按最大生命百分比每 0.25 秒一跳、幽冥守卫按对手已消耗魔法 × 系数，都不是固定数值）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5~6 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含 venomancer_ / shredder_ / sandking_ / pugna_ / medusa_ 前缀映射，注意 timbersaw → shredder_、sand-king → sandking_ 均与 slug 不同名；另含每技能档位上限、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。数据源边界：掘地穿刺三项 header 为空、沙尘暴两项 header 为空、腐尸毒单值无逐级、地震「作用范围 0」占位；衰老魔法加深带负号、湮灭专家单值、幽冥守卫 0% 占位与生命格折算未给、汲取打断后是否保留未说明；喷火装置是否授予技能无法区分、暴露疗法本体回血未给、活性护甲攻击叠层口径、飞轮减速非线性口径、回收键 attrib 为空；分裂箭双字段关系、魔法盾 98% 与 2 倍转换叠加、冷血动物 attrib 空、罗网三字段覆盖、凝视两阶段与乘区、异蛇 15% 口径。审计 0 error / 0 warning / 1 info，页面 0.9.92。

第363轮：技能加点/天赋样张从 56 个扩到 61 个，新增哈斯卡、暗夜魔王、血魔、孽主、亚巴顿。这一批是「单技能循环 / 被动为主 / 无常规四技能结构」组，压四种结构：**先天被动不参与加点**（血魔法无蓝、暗夜猎影夜间常驻、食血动物击杀回血、侵略大军传送增益、凋零迷雾降回复，四槽只剩三个可加点技能，8 步靠主升四档 + 双点两档 + 终极技一档填满）；**同一技能的两个形态**（午夜盛宴白天吸血 / 夜晚主动秒杀、回光返照主动强驱散 / 低于 400 血自动触发、血怒攻速与每秒 1.2% 自伤同源）；**数值复用**（无光之盾护盾量同时是 675 半径爆炸伤害、孽主光环击杀 +30~45 攻击、血祭 2.6 秒延迟沉默兼清线与留人）；**昼夜与血量档位当系数**（虚空白天 1.25 秒 / 夜间 3.4 秒、狂战士之血按缺失生命给攻速魔抗与力量回复、焦渴按敌人缺失生命给移速且可破上限）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5~6 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含 huskar_ / night_stalker_ / bloodseeker_ / abyssal_underlord_ / abaddon_ 前缀映射、每技能档位上限、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。数据源边界：血魔法 attrib 空且蓝耗为 False、心炎三项 0% 占位、矛叠加上限未给；暗夜猎影单值且是否可升级未知、午夜盛宴双形态未区分、黑暗飞升 dmg_type 可疑；食血动物百分比未给、焦渴主动字段为 0、血祭 attrib 2.6 与描述 2.9 差 0.3 秒；侵略大军 2 倍口径未体现、风暴烧灼叠加方式未说明、恶魔之扉 cast_range 缺失；凋零迷雾仅对自身伤害生效、缠绕 40% 无独立字段、魔霭诅咒建筑伤害源文件自认待核。审计 0 error / 0 warning / 1 info，页面 0.9.91。

第362轮：技能加点/天赋样张从 51 个扩到 56 个，新增米波、独行德鲁伊、天穹守望者、变体精灵、拉比克。这一批是「共用一个身体 / 形态切换」的机制特殊组，压五种结构：**同一套等级服务多个单位**（分则能成克隆体共用技能等级但技能冷却独立、物品冷却共用、物品属性按 50/66/75/80% 摊薄、任一米波死亡全体死亡）；**人 + 兽两条命一条技能线**（熊灵 1500 生命 / 25% 魔抗 / 可装备，死亡反噬本体 20% 最大生命，升级缠绕之根同时升级熊灵缠绕之爪）；**复制体自带独立冷却**（风暴双雄 18~24 秒可用全部基础技能与物品，本尊 + 复制体各埋一套闪光幽魂即 1100 结算量）；**属性即系数**（变体打击 0.5~2.5×敏捷、眩晕随力量，属性变换 4~16 点每秒，潮涨潮落把敏捷转攻击距离与移速）；**技能槽是运行时变量**（技能窃取只学对手最后释放的技能，静态 order 只能固定加点顺序，奥术至尊 +50~200 施法距离与 9%~21% 增强只是把偷来的技能放大）。数据源边界全部写 pending：分则能成四档克隆与 6/12/18 三档门槛错位、掘地与摔扔标 Hidden、地卜术三项加成全单值；熊灵自带五个技能在 ability_base 无独立 key、12 个 attrib 全单值、真熊形态 1.933 秒变形；风暴双雄衰减曲线未给、神符灌注 Hidden、磁场 100% 是「必闪」而非闪避率；属性变换速率为字符串、潮涨潮落百分比基数未说明、变形的技能映射表缺失；窃取的两个 0% 字段疑为占位、奥术至尊距离加算/乘算未标注、奇心「+2 作用范围」单位未标注。审计 0 error / 0 warning / 1 info，页面 0.9.90。

第361轮：技能加点/天赋样张从 46 个扩到 51 个，新增先知、狼人、育母蜘蛛、兽王、维萨吉。这一批是召唤 / 推进系，压五种结构：**单位数量本身就是产能**（自然感召 2/3/4/5 个树人，树人 425~500 生命、15~45 攻击（对英雄额外 +5~20），25 级天赋 3 倍生命/攻击；召狼 2 头 × 4 档，325~475 生命、22~52 攻击；孵化蜘蛛 4/5/6 只 + 20 秒感染孵化窗口；召唤佣兽 2 只且死亡给对手 100 金；兽王豪猪 + 2 战鹰 + 雷肤兽）、**加成乘在所有受控单位上**（野性驱使 +10%~40% 攻击力、狼群猎手每层 5% 攻击力 / 3% 吸血、极度饥渴 40%~100% 吸血在 1200 半径内共享、野性之心 +7 攻速 1200 半径、黄泉颤抖吸取的攻速转给佣兽）、**共享半径与共享乘区**（嗥叫 2000 半径 -25%~-40% 攻击力与 -4~-7 甲、野性之斧每把 +4%~7% 伤害加深、陵卫斗篷 900 半径共享减伤）、**减伤按层且设最低触发**（陵卫斗篷 4 层、8%~20%/层、低于 40 的单次伤害不消耗层）、**全图位移即经济**（传送冷却 80/60/40/20、织网 3~9 张无视地形、自然之怒全图弹跳）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含 furion_ 前缀映射、每技能档位上限、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。本轮记下五条数据源边界：先知的丛林之魂是 Passive+Hidden、传送的 dmg_type/barrier/buff_duration 三项疑为残留、青森诅咒四个字段均为单档；狼人的召狼 attrib 给 6 档而蓝耗只有 4 档、饿狼撕咬是 Hidden、狼群猎手四字段全是单值；育母的蛛纱陷阱是 Hidden+Channeled、蜘蛛奶全是单值、织网 cooldown=0 与「-6 秒充能」天赋自相矛盾、degen=0% 疑为残留；兽王的雷肤兽全部单值、野性之心 attack_speed_per_unit=0、战鹰频率换算未给；维萨吉的静如古墓冷却写成表达式、佣兽两个子技能（name 为空）不计入序列、黄泉颤抖 target_radius/penalty 为零值。
第360轮：技能加点/天赋样张从 41 个扩到 46 个，新增卓尔游侠、克林克兹、狙击手、冥界亚龙、矮人直升机。这一批是敏捷远程核，压五种结构：**穿透基础护甲 + 射程决定生存**（射手天赋 30%/35%/40% 概率、+60/75/90 且无视基础护甲，但 300 半径内有敌方英雄即失效，配合霜冻之箭 -15%/-25%/-35%/-45% 移速与狂风 3/4/5/6 秒沉默 + 450 击退）、**固定附伤 × 攻击次数**（灼热之箭 +20/35/50/65 每击仅 10 蓝 0 冷却，扫射 120/160/200/240 攻速 × 3.5 秒，脱隐留下 2/3/4 个继承 20% 攻击力的骷髅弓手）、**射程即伤害系数**（瞄准被动 +160/240/320/400 射程、主动 3 秒 100% 爆头，榴霰弹 30/45/60/75 每秒 × 10 秒兼作区域视野）、**魔抗削减放大毒伤**（毒性攻击每层 -4%/6%/8%/10% 魔抗、最多 6 层即 -60%，幽冥剧毒 35~125 每秒与蝮蛇突袭 70~150 每秒都是魔法伤害，共用同一条减益）、**AoE 数量 × 单次结算**（火箭弹幕 每秒 10 发 × 3 秒 = 30 发（240/420/600/780），高射火炮 4~7 次攻击覆盖 1050 半径、按 rules.item-potency-scales-on-hit 的 50% 效能复制，召唤飞弹 3 波 × 500 间隔）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属、每技能档位上限、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。本轮记下五条数据源边界：卓尔的精准光环是 Passive+Hidden、数箭齐发的引导时间与减速叠加未标注；克林克兹的地狱之裂是 Passive 且无 attrib、烈焰之军的伤害与骷髅属性未给、死亡契约冷却为 0；狙击手的榴霰弹是充能技但充能间隔数据源自己写「待核」、基恩瞄准镜 Hidden、瞄准的 attack_speed 字段为 0 与描述不一致；冥界亚龙的极恶俯冲无伤害/蓝耗/冷却、掠食四个字段口径互相矛盾（0.24 与 0.30%）、毒性攻击 6 层的刷新方式未标注；直升机的加力燃烧器与侧翼机枪属先天类不进序列、召唤飞弹的 secondary strike radius=0 疑为残留字段。
第359轮：技能加点/天赋样张从 36 个扩到 41 个，新增幻影长矛手、巨魔战将、熊战士、力丸、编织者。这一批回到敏捷核，专门压五种此前没碰过的结构：**伤害来自数量而不是属性**（并列 40%/45%/50% 触发、上限 6/8/10 只、幻象每次攻击 15%，灵魂之矛 100/160/220/280 同时决定幻象存活 3.5/5/6.5/8 秒）、**叠层到上限**（热血战魂 15/20/25/30 每层 × 10 层 = 150~300 攻速，叠加战斗专注 140/170/200 仍在 700 攻速上限之下）、**窗口即全部输出**（怒意狂击 12/20/28/36 每层、超强力量 3~6 次攻击，激怒 80% 减伤与 50% 状态抗性只有 4/4.5/5 秒）、**1 级就改写对拼**（烟幕 55%/60%/65%/70% 落空 + -5 甲 + 禁用点选；虫群 12 只 × -1 甲 = 最多 -12 甲，且每只要 3/4/4/5 次攻击才清）、**额外攻击即乘算**（连击 +1 次额外攻击 + 20/35/50/65 附伤，25 级天赋 +1 变成 2 次）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 5 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属、每技能 ≤4 档、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。本轮记下五条数据源边界：幻影长矛手的灵幻兵械是 Hidden+Passive、神行百变没有 attrib 档位只能按 cooldown 四档推断、幻影冲锋的 bonus_agility=0 疑为残留字段；巨魔的狂战士之怒/战斗姿态疑为 7.33 后的先天能力、两版旋风飞斧共享 9 秒冷却；熊战士的暴烈之爪是否先天未标注、对肉山的重置窗口是独立字段；力丸的刀光谍影 3 档与 innate 背刺的先天关系未标注，故只排 3 个 4 档技能；编织者的命运之线标 Hidden、时光倒流没有 attrib 数据。
第358轮：技能加点/天赋样张从 31 个扩到 36 个，新增神谕者、戴泽、寒冬飞龙、光之守卫、干扰者。这一批是纯辅助反手五连，专门压四种此前没碰过的结构：**治疗总量大于伤害的净伤害判定**（涤罪之焰 90/180/270/360 伤害，但 10 秒内治疗总量 150/250/350/450 更高，净效果要靠气运之末 350 半径的驱散把治疗清掉才成立，所以 E→Q 的次序直接写进 order 前两级）、**保人技能早于输出**（薄葬 4 秒在 4 级就位、暗影波以 7 秒冷却主升、极寒之拥 2 级先点 1 级）、**按当前生命百分比结算的消耗**（严寒烧灼 4%/6%/8%/10% 每秒 ×3 秒，15 级天赋把持续时间翻倍，收益随目标血量厚度放大）、**0 蓝耗技能当资源引擎**（查克拉魔法 105/170/235/300 回蓝 + 2.5~5.5 秒冷却缩减、对自身 +30%，它决定冲击波能连发几次）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 4 条 pending，**没有新增任何字段**，docs/template.html 未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属、每技能 ≤4 档、本层 pick 存在性），理由只引这两个文件的 attrib，不写胜率。本轮又记下四条数据源边界：oracle 的 `oracle_rain_of_destiny`（天命之雨）四个关键数值全为单值、无 4 档，来源（神杖/碎片）未标注；dazzle 的虚无投影是 3 档大招，`through_the_realm` 与 `innate_weave` 为 Hidden 或先天；光法的 `radiant_bind`（炎阳之缚）与 `will_o_wisp`（灵光）在 ability_base 里标 Hidden，所以 20 级天赋「+8% 炎阳之缚降低魔抗」不作为默认项；干扰者的 `kinetic_fence` 为 Hidden、`electromagnetic_repulsion` 为 Passive 先天。另外顺手修掉上一轮三处「第%d轮」占位符未格式化的笔误（README / index.json / hero_builds.meta），全部改回「第357轮」。
第357轮：技能加点/天赋样张从 26 个扩到 31 个，新增龙骑士、军团指挥官、混沌骑士、斯拉达、不朽尸王。这一批补的是五种力量向形态：**抗性被动能撑线但数值不全**（龙族血统数据源只给单档 +2 生命恢复/+2 护甲、古龙形态 +50%，所以只按「越肉越久」排位，不引逐级数值）、**以单挑胜负为成长机制**（决斗 4/4.5/5 秒、胜出 +10/20/30 伤害并滚属性，6 级档位必须给大，20 级天赋再 +0.75 秒、25 级胜出减 25 秒冷却）、**按区间随机的控制**（混乱之箭最短 1.25~2 秒 / 最长 1.75~3.25 秒、90~410 伤害，只按区间上下限排序、不做期望建模；混沌之军 3 幻象 60/80/100% 攻击、承伤 350%）、**团队乘算型减益**（侵蚀雾霭 -8/-14/-20 甲 18 秒、5 秒冷却，15 级天赋再 -3 甲，25 级不可驱散）、**偷属性 + 召唤物**（腐朽 325 半径偷 4 力量 35 秒、冷却 13/10/7/4；墓碑 5/6/7/8 格、僵尸 34 伤害、生成 4~2.8 秒；血肉傀儡 +40/50/60% 力量）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 4 条 pending，**没有新增任何字段**，`docs/template.html` 也未改。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属、每技能 ≤4 档、本层 pick 存在性），理由只引用这两个文件的 attrib，不写胜率。本轮记下三条数据源边界：`dragon_knight_dragon_blood` 只有单档 +2/+2；`dragon_knight_wyrms_wrath` 有 4 档 attrib 但未标注是否可加点；`chaos_knight_armageddon` / `chaos_knight_armageddons_flank_end` 是 Hidden 额外技能，`undying_decay` 的 `STR_SCALE_UP` 含义未给说明——全部写 pending 不猜。祈求者继续留在 deferred。
第356轮：技能加点/天赋样张从 21 个扩到 26 个，新增末日使者、沉默术士、天怒法师、死亡先知、刚被兽。这一批补的是此前没压过的四种形态：**资源来自技能**（吞噬 35/70/105/140 金、可吃 4/5/6/6 级野怪，末日 12/14/16 秒、22/44/66 每秒、可穿技能免疫）、**伤害系数来自属性**（智慧之刃 35/50/65/80% 智力转伤害并偷 2/3/4/5 智力 10~40 秒；奥法鹰隼 60/90/120/150 + 1.5×智力、冷却 5/4/3/2，25 级天赋把系数推到 3.0）、**召唤物推进**（驱使恶灵 10/18/26 个、700 半径、25% 生命吸取、每击 65/68/71）、**减伤反打**（钢毛后背背面 16~40% / 侧面 8~20%、阈 275~200，刺针 700 半径 25/45/65/85 + 30/层，战意 12/16/20 每层上限 8/10/12）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 3 条 pending，**没有新增任何字段**。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属与本层 pick 存在性），理由只引用这两个文件的 attrib，不写胜率。本轮又记下两条数据源边界：末日的技能前缀是 `doom_bringer_` 而不是 `doom_`，断言不能按 slug 拼；刚被兽的 `bristleback_hairball` 在 ability_base 里标为 Hidden（通常表示额外/魔晶类技能），是否可加点数据源未标注，写进 pending 而不猜。祈求者继续留在 deferred。
第355轮：技能加点/天赋样张从 16 个扩到 21 个，新增术士、莱恩、暗影萨满、食人魔魔法师、双头龙。这批全是辅助/控制形态，专门验证两件事：**控制链型英雄**能不能用同一套 `order` 表达「两段硬控接力」，以及 **「被动型大招」**能不能正常排进 6 级档位。前者的答案是能——莱恩是裂地尖刺（105/170/235/300 与 1.3/1.6/1.9/2.2 秒）接妖术（2/2.4/2.8/3.2 秒），暗影萨满是妖术接枷锁（100/160/220/280 与 2.4~4.2 秒引导）；后者的典型是食人魔的多重施法，它在 `ability_base` 里 behavior 是 Passive，但 attrib 明确有三档（2 次 75%、3 次 0/30/30%、4 次 0/0/15%），因此按 6 级档位正常排入，而不是像先天技那样排除。另外三个：术士是团队放大器（致命连接 6 目标、15/18/21/24% 伤害共享 18 秒，25 级天赋 +5 目标直接翻倍），双头龙是双减速 + 攻速压制（冰火交加同时 -25~-40% 移速与攻速，液态火 -30~-60 攻速）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 3 条 pending，**没有新增任何字段**。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属与本层 pick 存在性），理由只引用这两个文件的 attrib，不写胜率。本轮又记下两条数据源边界：`shadow_shaman_urnaconda` 是否属魔晶/额外技能未标注，写进 pending 不猜；双头龙的液态冰与液态火**共享冷却**，属同一槽位二选一，骨架只排了液态火。祈求者继续留在 deferred。
第354轮：技能加点/天赋样张从 11 个扩到 16 个，新增斯温、嗜血狂魔、撼地者、潮汐猎人、巫医。这轮不再试新形态，专清「标准形态」——三个基础技能能点满、大招按 6/12/18 三档：斯温是纯数值核（风暴之拳 80/160/240/320 与眩晕 1/1.25/1.5/1.75 秒、巨力挥舞分裂 60/70/80/90% 与距离 400/500/600/700、神之力量 110/150/190% 攻击 30 秒、战吼 5~14 甲），嗜血狂魔是百分比核（盛宴 1.45/2.05/2.65/3.25% 目标最大生命同时转治疗与伤害、撕裂伤口 20~50% 伤害转治疗 7 秒、感染 150/275/400 与 400/800/1200 生命），撼地者是控制密度核（余震 350 半径 65~140 伤害 1~1.3 秒，被每一次施法重复触发，所以它比看起来强得多），潮汐是坦克先手核（海妖外壳挡伤 15~75 与解状态阈值 600~450、锚击 -25~-40% 敌方攻击、毁灭 1250 半径 275/365/455 与 2~2.4 秒），巫医是辅助控制核（麻痹药剂 0.8 秒眩晕 575 弹跳每跳 +20、巫蛊咒术 16~40% 已损失生命三次结算、死亡守卫 60/90/120 与 0.22 秒间隔）。五个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 3 条 pending，**没有为任何一个英雄加字段**。技能 key 与天赋文案一律从 ability_base / talents.json 逐字取并在脚本内断言（含前缀归属与本层 pick 存在性），理由只引用这两个文件的 attrib，不写胜率。本轮记下两个数据源边界：**嗜血狂魔的英雄 id 是 `lifestealer`，但技能前缀是 `life_stealer_`**，断言不能直接用 slug 拼接；`tidehunter_dead_in_the_water` 是否属于可加点技能数据源未标注，写进该英雄 pending 而不是猜。祈求者继续留在 deferred。
第353轮：技能加点/天赋样张从 6 个扩到 11 个，新增主宰、虚空假面、风暴之灵、修补匠、露娜。这一轮故意挑五种不同的「资源模型」来压这套结构：主宰是「一条技能干三件事」（剑刃风暴 85/115/145/175 每秒、260 半径、5 秒、自身魔法免疫），虚空假面是「团控即输出」（时间结界 500 半径、3.75/4.25/4.75 秒），风暴之灵是「蓝量是硬约束」（球状闪电启动 25 蓝 + 7.5% 上限，之后每 100 距离 10 蓝 + 0.65% 上限，所以 10 级天赋默认选 +1.5 回蓝而不是 +175 生命），修补匠是「循环速度即上限」（重新装填 2.75/2/1.25 秒引导决定一切，25 级默认 -0.25 秒），露娜是「弹射递减」（月刃 3/4/5/6 次、每跳递减 50/45/40/35%）。如果这五种都能用同一套 order/then/talents 表达，就说明结构站得住，下一轮可以直接批量推进标准形态的英雄。技能 key 与天赋文案仍从 ability_base / talents.json 逐字取并在脚本内断言，理由只引用这两个文件的数值，不写胜率；祈求者继续留在 deferred。
第352轮：把技能加点/天赋样张从 2 个扩到 6 个，新增莉娜、幻影刺客、斧王、斯拉克。这轮刻意不做新结构，只验证第351轮那套 skill_plan 能不能被不同形态的英雄复用：法术核（莉娜：龙破斩 65/125/185/245 → 光击阵眩晕 1.2/1.6/2/2.4 秒 → 神灭斩 360/525/690）、普攻暴击核（幻影刺客：短匕 25/40/55/70% 攻击力 → 幻影突袭 75/100/125/150 攻速、冷却 21/18/15/12 → 恩赐解脱 200/325/450%）、坦克先手（斧王：反击螺旋每 7/6/5/4 次被攻击触发 → 狂战士之吼 12~15 护甲 → 淘汰之刃 275/375/475）、敏捷对拼核（斯拉克：黑暗契约 75/150/225/300 → 突袭束缚 2.5/2.75/3/3.25 秒 → 暗影之舞 60/90/120 每秒回血）。四个英雄都是 8 步加点 + 四层天赋默认项 + swap_when + 3 条 pending，技能 key 与天赋文案一律从 ability_base / talents.json 逐字取（脚本内断言，不手写），理由只引用这两个文件的 attrib，不写胜率。**祈求者本轮明确不做**：它的加点不是「技能分 4 级」，而是 Quas/Wex/Exort 三个元素各到 8 级 + Invoke，一条 order 数组表达不了 QE/WE/QW 三种流派，硬塞进去就是编造；已写入 `hero_builds.meta.skill_plan.deferred`，等单独设计元素式结构后再做。
第351轮：英雄专属方案首次纳入「技能加点 + 天赋」，先做 2 个样张（敌法师 / 水晶室女）。这条线从第281轮就登记在 backlog 的 next 里，一直没动，原因是缺一个「既能被教练消费、又不用编造」的最小结构。本轮定义的最小结构是 skill_plan：`status` + `order`（level/skill/why，1~8 级逐级）+ `then`（后续点数走向）+ `talents`（level/pick/text_zh/why/swap_when/confidence）+ `pending` + `source`。所有技能 key 取自 `data/ability_base.json`、天赋 `name` 与 `text_zh` 逐字取自 `data/talents.json`，理由只引用这两个文件里的数值（如法力损毁每次 25/30/35/40 蓝、损毁量 65% 转伤害；闪烁冷却 10.5/9/7.5/6、射程 875/950/1025/1100；冰封禁制每秒 100、持续 1.5/2/2.5/3、对非远古普通单位 4 倍；极寒领域 810 半径、冰爆 130/190/250、100 次），不写胜率、不写版本强度。三处不确定直接在 `pending` 里写明而不是糊过去：①大招按通用 6/12/18 档位取，未逐英雄核实例外；②`antimage_persectur`、`crystal_maiden_glacial_guard`、`crystal_maiden_crystal_clone` 在 ability_base 里 behavior 为 Passive/Hidden，是否为不可加点的先天类技能数据源没标注，因此不排入序列；③1 级新星 vs 1 级冰封禁制属对线分支，本样张只给默认值。两个英雄各 8 步加点、4 层天赋、3~4 条 pending。只新增可选字段，其余 125 个英雄与页面原有行为不变；`docs/template.html` 的英雄页出装板块补 skill_plan 渲染（无该字段时不渲染）。

第350轮：辅助视野从「14 条要点」升级为「14 principles + 8 条带 premises 的可判定项」+ 眼的时间窗/视野半径差两条推理，tactics 七个板块的可判定项改造至此全部收口。support_vision 是 tactics 里最后一块纯文本：14 条要点句句对、但都不能判真假，更没有一条说清「什么时候该插」。本轮保留 14 条 principles、15 个 premises 与 note（页面照常渲染），新增 8 条 checks（`name/premises/note`）：①`一只眼只问一个问题`——五类眼不能互换，插眼前必须能填完「这只眼看____能不能过来」，填不出就留库存。②`目标眼时间窗＝目标时刻 −30~90 秒`——观察者活 360 秒、补货 135 秒（≈2.7 只同时在线），早于 360 秒在开打前就过期、晚于 30 秒要当众走进 500 放置范围。③`假眼看战略点、真眼看事件`——假眼是配额（2/4），真眼是现金（50 金、3/8、不给地面视野），拿真眼做地图视野是双输。④`反眼是被看见一方推进到 1050`——真视 1050 < 观察者 1600 < 白天英雄 1800，拆眼必须带接应或雾/树掩护。⑤`夜间眼是唯一 1600 视野`——入夜英雄只剩 800，4:50/9:50 布深眼，夜里先布眼再行动。⑥`雾的成败只看路线进不进 1025`——破雾只有攻击与进塔/英雄 1025 两种，路线穿过塔的检测圈雾就没了。⑦`眼深跟安全区边界`——己方一塔不在就不在对方二塔后常驻眼，被拆的眼按 +4 金/分钟给对手送钱。⑧`每 2 分钟缺眼审计`——先写决策、再列来路、再对照覆盖，三步填不出就不动库存。推理层补 2 条（213→215）：`an-observer-ward-is-a-360-second-question-so-timing-decides-value`、`vision-range-difference-decides-who-sees-whom-first`。`docs/template.html` 的辅助视野板块同步补 checks 渲染。

第349轮：局势决策树从「16 条纯文本分支」升级为「16 branches + 8 条带 premises 的可判定项」+ 输团排程/无目标盾两条推理。queue 已全部 done，继续最薄模块：decisions 只有 16 条「状态→动作→理由」，能读不能判，且战后这一段（输了怎么收、带盾被翻怎么止损、赢了窗口多长）完全空缺。本轮保留 16 条 branches 与 note（页面照常渲染），新增 8 条 checks（`name/premises/note`），每条 premises 都能在 `rules.json` 或 `inference.json` 查到同 id：①`团战输了先算开口时间`——窗口＝我方最长复活秒数（12–100 秒，买活后下次 +25），塔血塔伤固定，所以能拆多少只取决于兵线是否到位；不够拆下一座就主动放掉那座。②`带盾被翻的临界点`——最怕的顺序是「先碎盾再被迫买活」，那等于用两份资源换对方一波技能；盾碎且前方没有可退兵线就立刻退。③`拿盾却掉人`——盾只保护持盾者那一次不死，掉队友说明护送配置不够（清线/塔防处理/先手），判据是每次开团前先报「这波拿哪座建筑」。④`赢团窗口＝min(对方最长复活, 买活后到场时间)`——对方有钱买活时窗口被压缩，按窗口÷（塔有效血量÷团队建筑秒伤）算可拆量，只打一座能真拆掉的。⑤`撤退按死亡成本÷逃脱概率分批放人`——先给复活最贵且最可能被追上的那位交位移/TP，断后交低等级位，终点线是高地塔不是泉水。⑥`对方带盾：我们买的不是时间，是资源`——他们必须推进才会不亏，取离其推进线最远的一路 + 魔方/中立档位。⑦`盾期最怕塔防`——7 秒 × 2 点能量可吃掉近半分钟盾期，上高前先假推一路逼塔防。⑧`输团后先看哪一路兵线能回河道`——回不来的那一路放弃一塔、把人和眼压到二塔，丢一塔的代价是刷钱面积不是 475 金。推理层补 2 条（211→213）：`a-lost-fight-is-a-lane-schedule-problem-not-a-gold-problem`、`an-aegis-without-a-building-target-is-a-refund`。`docs/template.html` 的局势决策板块同步补 checks 渲染。

第348轮：分线职责从「四条角色说明」升级为可判定条件 + 线位四旋钮/经验货币两条推理。queue 已全部 done，继续最薄模块：laning 原先只有 4 条角色说明和一句 note，既不能回溯也无法判真假。本轮保留 roles 与 note（页面照常渲染），新增 8 条 checks（`name/premises/note`），每条 premises 都能在 `rules.json` 或 `inference.json` 查到同 id：①`兵线位置是「小兵存活时间差」`——线位由「谁的小兵先死」决定，可用旋钮只有补刀时点、反补（<50% 才可反补）、拉仇恨（500 半径，5:00 前新兵锁定不可拉）、拉野四个，站位不是旋钮。②`拉野是位置换经验`——线回到塔前＋那波兵金币让给拉野者，成本是经验被野怪分摊，所以一号位不拉、辅助拉，且拉完线上必须还有兵可补。③`越塔许可＝兵线还在`——塔伤固定不递增，变量是塔在打谁；5:00 前新兵锁定无法人为清空兵线，这也是 5:00 前越塔最便宜、之后按兵线付费的原因。④`中路的窗口挂在神符网格上`——强化符 6:00 首刷每 2 分钟、赏金符 4 分钟网格、两者只在 8/12/16 分钟重合，所以推线→游走要排在刷新前 30 秒。⑤`5:00 入夜，视野 1800→800`——同一个分钟里攻守反转，4:30~4:50 是压线最后窗口，5:00 后先补眼缩线。⑥`劣势路 KPI＝压缩对方安全刷钱面积`——一号位 GPM 上限由可安全刷的面积决定，对方能站线又能顺手拉野就算这条线输。⑦`辅助线权来自拉野与封野`——两者是同一条刷新判定的两个方向、同一分钟只能选一个；线上站桩 30 秒既不堆也不封是纯零产出。⑧`对线期先吃满经验`——等级差价值是技能结构，金币要凑成关键装时间点才等价，反补剥夺的也是对手经验。推理层补 2 条（209→211）：`a-lane-is-a-survival-time-difference-not-a-position`、`level-is-the-lane-currency-and-gold-is-second`。`docs/template.html` 的分线板块同步补 checks 渲染。
第347轮：团队战从「五条要点」升级为可判定条件 + 控制预算/集火除法两条推理。queue 已全部 done，继续最薄模块：teamfight 原先只有 5 条无 premises 的纯文本要点，无法回溯、也无法判真假。本轮保留 5 条 principles（页面照常渲染），新增 8 条 checks（`name/premises/note`），每条 premises 都在 `rules.json` 或 `inference.json` 里能查到同 id：①`谁能先手：按控制作用面分类`——沉默只封技能（不封道具）、锁道具只封道具、缠绕只锁位置，所以「靠道具解场」的阵容不怕沉默；对方有强驱散时定身/减速类先手要折价，只有眩晕与妖术是驱散不掉的硬时间；对方有抗性时按 1−∏(1−sr) 折算剩余控时。②`开 BKB 的时刻是进入被控距离前一秒`——BKB 的免疫与减伤只在被控之前兑现，被判据化为「持续时间 T 必须覆盖进场位移+第一轮爆发+撤出」，T 短于一套输出就不该硬进。③`集火＝击杀速率×死后价值`——死后价值取复活时间×资源速率，击杀速率取有效生命÷有效 DPS，两者相除才排序；只看谁脆会去打死了也不掉节奏的辅助，只看谁贵会去打 5 秒打不穿的肉核。④`开团权限看关键 CD 与买活，不看人数`——5v4 只是「可用技能总量」的近似，对方关键控不在 CD 才叫许可；对方全员有买活时第一波换人等于免费替他重置。⑤`站位判据＝后排到对方最长先手链的距离`——跳刀 1200 加控制射程要量出来再比阵型，且无对方视野时按最坏情况（雾+跳）估。⑥`能不能反手＝对方先手能否一套打死关键位`——打不死则反手价值极高，一套打死就只能换塔换野区，所以反手阵容先买容错再买控制。⑦`赢团收益上限＝窗口内落到建筑上的伤害`——窗口=最短复活时间减回防路程，可拆量=团队建筑 DPS×窗口−塔防 7 秒×尝试次数，可拆量不够就只做视野野区肉山。⑧`撤退按死亡成本÷逃脱概率排序`——先把 TP/位移给成本最高且最可能死的那位，断后用人必须是「被换掉也可接受」的位置，撤退终点线在敌方高地不在泉水。推理层补 2 条（207→209）：`a-fight-is-a-disable-duration-budget-not-a-count`（控制是时间预算不是个数：先被状态抗性乘算打折、再被驱散档位截断、作用面还按 disable-taxonomy 分叉，所以三个重叠短控≈一个不可驱散长眩晕，预算不够一套爆发就该补「延长控制」而不是「更多控制」）、`focus-fire-is-a-kill-rate-problem-so-run-the-division`（集火排序是价值÷秒数的除法，买活把某人死亡价值暂时置零，逼买活是与击杀独立的收益）。`docs/template.html` 的团战板块同步补 checks 渲染。
第346轮：战术分层补到 13/13 + 盾与买活两条推理。queue 已全部 done，转最薄模块 tactics。objectives 9→13：`双生门与两个肉山坑（一张会移动的地图）`（两坑+两门是固定几何，15:00 起每 5 分钟昼夜切换换坑——15:00/25:00 天辉坑、20:00/30:00 夜魇坑，必须站坑内才能打；控门=控换坑/绕后/逃生三条路线）、`敌方泉水（禁区，不是目标）`（每层 +3/12 秒衰减/6.67 次每秒≈每秒 +20、250 半径 25% 溅射，站进去 2~3 秒被打死；塔+泉水+买活三层防御，越泉换人=把胜势换成赌注）、`赏金符（唯一的零风险可靠金）`（每 4:00、全队 40 金起、每 5 分钟 +6；可靠金只来自被动与赏金符、死亡只扣不可靠金，所以它不被死亡扣掉，辅助边际价值最高，应排进既有路线而不是单独开雾）、`遗迹双塔（T4）与兵营护甲`（每座尚存兵营给 T4 +4 甲，6 座全在 +24≈59% 物理减伤、20 甲≈55%、16≈49%、12≈42%、8≈32%、4≈19%、全破归 0；物理阵容先破兵营，法系可直压 T4）。timings 10→13：`5:00 起每 10 波攻城车`（第 11 波首发、每 5 分钟一辆，30:00 起每波自带 +1 攻城、60:00 再 +1——推塔供给随时间变厚，无攻城车的普通波只带线不点塔，1800 血 12 甲≈42% 物理减伤且背门 180/秒 10 秒回满）、`每 7:30 兵线升级`（每档 +1 生命/攻击/赏金、最多 30 次到 225:00，防守方清线免费变强，「再等一件」要换算成「多吃几档兵」）、`15:00 肉山换坑`（从固定坐标变成移动目标、5 分钟一翻，换坑瞬间与盾的 300 秒是两个固定窗口）。推理层补 2 条（205→207）：`an-aegis-expires-before-roshan-returns-so-there-is-a-shieldless-gap`（盾 300 秒总短于肉山复活 480~660 秒，中间必有 3~6 分钟无盾窗口：带盾 5 分钟必须换建筑，守方拖满即完成抵消）、`an-aegis-is-the-cheapest-life-so-spend-it-before-buyback`（盾零成本有时限，买活 200+净值/13 可靠金 + 480 秒 CD + 下次复活 +25 秒；同一波先买活再吃盾=用贵资源替下免费资源，所以「盾先上、买活留二段」）。
第345轮：源覆盖 1→0 + 缠绕/共享死亡两条推理 + 战术两条。收口「每个英雄至少有一条『我克制谁』的结论」的最后一位：米波在 matchup_stats 里 121+ 条 vs 全是 n≤6 的小样本、最大只到 n4，本轮不编造胜率，改按「分则能成」机制反推 3 条（464→467、466 唯一 pair），每条都在 reason 内写明「机制推断、无 n≥40 样本」并附真实 n：米波→狙击手（mobility，n16 双方 50.00% 中性：瞄准被动 160/240/320/400 攻击距、主动再 +75/150/225/300 但自减速 65% 且视野压成前锥；榴霰弹 400~475 半径只减速 10%~25%、爆头 40% 概率 20/50/80/110 + 击退 50 + 0.2~0.5 秒 -100% 移速攻速、手雷 375 半径 200 缴械 3 秒，全套没有清场手段；米波忽悠 400 半径 50/80/110/140 两端各结算一次、地缚 220 半径 2 秒缠绕，狙击手无位移，自减速让网几乎必中）、米波→水晶室女（control，n12 双方 50.00%：冰封禁制只锁 1 只 1.5~3 秒、每秒 100，对非远古普通单位 4 倍但米波是英雄不吃；冰霜新星 425 半径 110~260 + 4 秒减速；极寒领域 810 半径 10 秒 100 次冰爆但必须站定引导、克隆只有 150 血，5 只时她的控制面被摊成 1/5）、米波→卓尔游侠（mobility，n7 71.43% 对基线 49.60% 方向一致但样本极小：marksmanship 在 300 半径内有敌方英雄时完全失效，米波正是 2~5 个英雄单位，贴脸即作废她的穿甲与额外伤害；逃生只有狂风 250 宽度/3~6 秒沉默/最多 450 击退与冰川挡路，没有位移，地缚把位置栏拿走；反向风险是狂风沉默会封掉 1.5 秒引导的忽悠）。推理层补 2 条（203→205）：`root-closes-position-not-cast`（缠绕只关位置不关施法——对无位移远程核心是硬控，对能原地交薄葬/无敌/驱散的目标只是伤害窗口，「网住就安全」是错的；顺带解释石化被缠绕时无法施放）、`a-shared-death-army-has-the-hp-of-its-weakest-body`（共享死亡阵容的有效生命是 min 不是 sum：对手击杀成本等于最薄那只的血量×减伤，多体一方先把最薄补到不低于第二薄，对手固定先杀最薄）。战术层补 2 条：objectives 新增「优势路一塔（地图开门）」（一塔不是钱而是野区入口的钥匙，先拆哪座要看两侧野区不对称；拆后 60 秒内必须有深眼+清野，否则只拿钱没拿地图），timings 新增「8:00-10:00 十级三重档」（10:00 同时是第二个白天、天赋第一层、第三轮强化符，夜战强开安排在 9 分钟前、10:00 后先补视野换线）。

第344轮：源覆盖 6→1 + 塔防读条/防守预算两条推理。收尾「每个英雄是否至少有一条『我克制谁』的结论」，本轮处理最难的 5 位（459→464、463 个唯一 pair）：痛苦女王←朗戈（sustain，n92 +14.0pp、反向 31.5%：乐曲一秒一拍治疗 30/55/80、800 半径，把影袭+尖叫的爆发摊成持续对拼；蛙鸣让友军伤害回响 25%~40% 并降 15% 魔耗；抓舌拉回 375 并弱驱散；蛙踏 4~7 次 0.1 秒连环眩晕卡闪进闪出）、巨牙海民←育母蜘蛛（aoe，n45 +4.1pp、反向 42.2%，弱证据：海民雪球 200 半径/卷入 325、冰封碎片是墙、海象神拳单体，全套没有清场；小蜘蛛一次 4~6 只、325 血、40 秒，蛛网 3~9 张无视地形，缚丝进场即缠）、狙击手←天穹守望者（physical，n13 +9.6pp、反向 -14.4%：磁场 300 半径、100% 闪避来自场外的攻击，还附 30~120 攻速，而狙击手全部 DPS 是远程平A，站在场外就是 100% 打空；风暴双雄继承当前物品与技能、冷却独立，等于同一批装备打两遍）、戴泽←力丸（control，n10 +35.3pp、反向 20.0%：烟雾 400 半径沉默让薄葬放不出来；戴泽无位移、虚无投影要求身体不被缠绕束缚；背刺+闪烁突袭贴身减速秒脆皮辅助，隐身还压制他插眼）、暗影萨满←维萨吉（sustain，n12 +27.8pp、反向 25.0%：陵卫斗篷 4 层每层 8%~20%、满层 32%~80%，900 内佣兽共享；石像形态无敌回血+落地眩晕，萨满的妖术/枷锁+群蛇守卫点杀全废；灵魂假定 1800 内团战攒 6 点打 400+），源覆盖 6→1（只剩米波，其 matchup_stats 无 n≥40 样本、最大只到 n4，按不编造留空）。推理层从仍只有 2 条引用的公理里切 `glyph-of-fortification` 与 `building-permanence` 各补 1 条（201→203）：`glyph-is-seven-seconds-for-the-tower-and-three-for-the-creeps`（建筑 7 秒、小兵 3 秒的非对称时间表决定「塔防不是撤退信号，是 7 秒读条」：进攻方保兵、防守方清兵）、`towers-are-a-countable-defence-budget-so-defend-the-hub`（建筑不重生 ⇒ 每座塔是一个 TP 落点与一条线的覆盖，防守预算按覆盖路线数排序，先保同时救两路的中路二塔，边路一塔可以放）。

第343轮：源覆盖 11→6 + 中立装备抬档/天赋攻速两条推理。继续「每个英雄是否至少有一条『我克制谁』的结论」，仍按 matchup_stats n≥40 delta 最正、反向小样本同向筛候选、再用 ability_base 反验机制，补 5 条 relation=counter（454→459、458 个唯一 pair）：斧王←混沌骑士（control，n45 +10.2pp、反向 42.2%：混乱之箭 1.25~3.25 秒眩晕吃掉斧王跳进来那一瞬的嘲讽窗口一半；现实裂隙把他从队友身边拽到连线上一点并削 4~7 护甲；混沌之军 3 个幻象分散站位时螺旋反击 275 半径只清得掉贴身一两个；本体混沌之击 33.33% 暴击带 30%~60% 吸血撑住消耗，而淘汰之刃的冷却重置只对英雄生效，拿大招清幻象等于白交）、潮汐猎人←独行德鲁伊（sustain，n49 +17.8pp、反向 22.5%：熊灵 1500 血、可装备、死后只让本体吃 20% 最大生命反冲并可重新召唤，毁灭的一次性窗口只买到几十秒；真熊形态再补一条 +500~1500 生命的血条；缠绕要叠 5 层，而海妖外壳的强驱散必须靠继续挨打才触发，被缠住反而吃满熊灵输出）、变体精灵←露娜（damage-type，n49 +20.6pp、反向 30.6%：月光 75~300 带 0.6 秒眩晕、月蚀 6/9/12 道单目标最多 5 次全是魔法伤害，敏捷转化堆出来的高护甲不参与计算；月蚀把白天变黑夜 10 秒，月之祝福夜间全图生效、本体双倍攻击力、夜间视野 +225，变体精灵失去绕后与拉距离换血的空间）、祸乱之源←自然先知（aoe，n45 +10.3pp、反向 40.0%：祸乱零 AoE、零位移、零清树，发芽困 2.5~4 秒；树人 2~5 只、森林诅咒 24/秒且不同攻击者独立叠加，5 只就是 120/秒持续税；加害削 55%~70% 攻击对先知收益有限，他的输出在树人与诅咒；全图传送与大招全图跳跃都不需要本体在场）、莱恩←幻影长矛手（resource，n48 +8.4pp、反向 45.8%，弱证据：并列 6~10 个幻象让妖术/死亡之指这类单体指向点到假目标就整段浪费，吸魔还要引导 5 秒等于站着不动；法力损毁把蓝磨干后莱恩只剩单发大招；神行幻影给本体 20%~50% 闪避与 800 冲锋速度），源覆盖 11→6。推理层从仍只有 2 条引用的公理里切 `neutral-item-crafting` 与 `talent-system` 各补 1 条（199→201）：`neutral-tier-unlock-is-a-clock-step-so-never-fight-at-fourteen-fifty`（中立装备按 0/15/30/50 分钟抬档是条阶跃函数，14:5x、29:5x、49:5x 开团前先回家换档是全队净赚一档）、`a-plus-attack-speed-talent-is-a-dead-ticket-at-the-cap`（总攻速顶到 700 后 r=AS/(100×BAT) 不再增长，已 600+ 攻速的英雄点攻速天赋几乎不涨，天赋要按当前装备曲线选）。

第342轮：源覆盖 16→11 + Break/首肉山两条推理。继续「每个英雄是否至少有一条『我克制谁』的结论」，按 matchup_stats n≥40 delta 最正、反向小样本同向筛候选、再用 ability_base 反验机制，补 5 条 relation=counter（449→454、453 个唯一 pair）：祸乱之源←半人马战行者（`bane_fiends_grip` 是持续施法且每 0.5 秒按目标最大魔法吸蓝，蹄击眩晕直接打断；`bane_nightmare` 原文「受到攻击便会醒来」，被反手一拍即解，高血量让噬脑/加害梦境的单体重伤打不出血线，n81 +15.8pp）、痛苦女王←陈（`chen_hand_of_god` 全图治疗分两段、先高额后 10 秒持续，把毒匕首+尖叫+声波的短窗口斩杀线抬走；`queenofpain_scream_of_pain` 造成伤害的 25% 反弹给自身，对有全图治疗的队伍换血更亏；神圣劝化可全图传送单位挡指向性爆发，n50 +12.9pp）、干扰者←艾欧（动能屏障+静态风暴锁在固定区域，羁绊连着友军后相对论可整队传送出圈、持续结束再传回，一次冷却清掉整套连招；羁绊共享回复与过载按最大生命回血抵掉风暴递增伤害，n43 +13.1pp）、风暴之灵←米拉娜（球状闪电起手 25+7.5% 总蓝、每 100 距离再吃 10+0.65% 总蓝，空进场纯亏蓝；月之暗面全队隐身且破隐后重新淡入，跳跃拉开后残影与涡流锁不住，落地瞬间吃最多 5 秒的箭，n78 +17.2pp）、美杜莎←影魔（魔法护盾 98% 吸收、每点魔法抵 2 伤害，真实血条是魔法池；支配死灵叠攻击 + 暗君削护甲魔抗形成持续高物理 DPS，把蓝当血条烧，而分裂箭把攻击摊给多目标对单核对拼不利，n77 +16.3pp）），源覆盖 16→11。推理层从仍只有 2 条引用的公理里切 `innate-abilities` 与 `map-symmetry` 各补 1 条（197→199）：`break-is-the-only-switch-that-turns-off-an-innate`（先天不占技能点、部分按英雄等级缩放，沉默只挡施放、眩晕只停行动，开关只剩 Break 与等级压制，故对常驻型肉核带 Break 的装备位价值高于纯输出）、`first-roshan-is-cheaper-for-radiant-because-the-pit-is-on-their-side`（肉山 0:00 在天辉侧坑、15:00 前不换坑，两坑一靠夜魇野区入口一靠天辉出生点，首肉对天辉是便宜目标、对夜魇要额外付过河与视野成本，夜魇该换远端推进）。

第341轮：源覆盖 22→16 + 攻速封顶/全英雄选择两条推理。零弱点已归零后继续「每个英雄是否至少有一条『我克制谁』的结论」，按 matchup_stats n≥40 delta 最正取候选、再用 ability_base 反验机制，补 6 条 relation=counter（443→449、448 个唯一 pair）：编织者←变体精灵（波浪形态全程无敌、`morphling_waveform` 原文「在波浪形态中是无敌的」，位移跟上缩地的地面提速；属性变换把敏捷换力量摊薄虫群的持续削甲与连击窗口；变体攻击在力量高于敏捷时取最大击退与眩晕，n52 +29.5pp）、宙斯←冥魂大帝（重生把一轮爆发作废 + 范围减速 + 可复活一次的骷髅兵，宙斯无位移、唯一硬控是雷击短眩晕；承认宙斯静态场按当前生命百分比削血对高血量不友好，但吸血与两条命把残血变成可恢复状态，n41 +24.1pp）、直升机←编织者（直升机的火箭弹幕/侧翼机枪 700 半径/高射火炮/三连空袭全以自身为圆心，编织者缩地直接走到移速上限并隐身穿单位，命运之线再压移速，唯一硬控是会被击落的追踪导弹，n53 +17.9pp，弱证据）、虚无之灵←恐怖利刃（反射的黑暗倒影为无敌状态、降其移速攻速，打断「一轮打完再走」的节奏；灵魂隔断把当前血量百分比互换抹平斩杀线，基础护甲 6 拖住秒杀，n58 +17.5pp）、影魔←天涯墨客（戾影缠绕+沉默按死三连毁灭阴影的固定站位，厄运之笔对靠前补灵魂的影魔递增伤害，灵魂锁链让指向性技能双命中，n101 +8.5pp，弱证据）、干扰者←复仇之魂（动能屏障圈住后丢静态风暴是他唯一的组合拳，移形换位不限敌我，把圈内核心换到屏障外并给双方护盾，还打断持续施法，n102 +6.8pp，弱证据）），源覆盖 22→16。本轮主动弃用一条：力丸→狙击手（烟雾沉默+致盲压制普攻的机制直觉很强，但 matchup_stats 为 n12、-11.4pp，方向相反，虽样本小也不写）。推理层从仍只有 2 条引用的公理里切 `attack-speed-cap` 与 `drafting-modes` 各补 1 条（195→197）：`at-the-cap-the-attack-rate-is-just-seven-over-bat`（AS=700 代入 r=AS/(100×BAT) 得 r=7/BAT，剑圣 5.000、龙骑 4.375、默认 4.118 次/秒，封顶后唯一还能提频率的是更低 BAT，而本库只列英雄 BAT、未列任何通用装备可改 BAT）、`in-all-pick-only-the-last-slot-sees-eight-heroes`（全英雄选择 2/2/1 盲选逐轮推，只有单人末位是在看到 8 人后落子，所以末位留给最怕被机制锁死的核心、前两手先拿不怕被针对的功能位）。

第340轮：零弱点归零 + 源覆盖 27→22 + 闪避/装备效能两条推理。零弱点口径最后一位 techies 用昆卡补齐（洪流 1.6 秒延迟 + 250 半径卡住工程师 400 半径自杀冲锋的固定落点，统帅朗姆酒把 18% 伤害延后 5 秒并给 7.75% 移速，n31 -13.8pp），全库零弱点归零（0/127）。审查维度随即换成「每个英雄是否至少有一条『我克制谁』的结论」，27 位无出边英雄按 matchup_stats n≥40 delta 最正筛候选、再反验机制，补 5 条 relation=counter（437→443、442 个唯一 pair）：莱恩←美杜莎（先天冷血对指向性技能反石化 1 秒 + 反喂秘术异蛇，魔法护盾 98% 吸收、每点魔法换 2 伤害，莱恩的妖术/死亡之指/魔法吸取全是指向技能，n41 +18.9pp）、狙击手←灰烬之灵（烈焰绳索 400 半径 1.25~2.75 秒困住 + 燎原横冲直撞的无敌位移抹掉射程优势，烈火罩 70% 魔吸抵消散弹，n44 +17.2pp）、钢背兽←食人魔魔法师（多重施法 75%/30%/15% 把 1.2 秒眩晕与点燃复制到 4 段，钢背的减伤只按受击角度、对正面单体魔法不生效，n95 +13.3pp）、虚空假面←天怒法师（上古封印沉默 3~6 秒 + 魔法易伤 28%，神秘耀斑 1450 单挑全额，虚空的时间漫游被沉默封住，n48 +13.6pp）、沙王←龙骑士（地震 2 秒施法前摇正好落进龙尾 1.8~2.4 秒眩晕，掘地穿刺突进后反而进入 50 半径龙尾范围，n89 +17.1pp）），源覆盖 27→22。推理层针对并列最薄的 `evasion-blind-stacking` 与 `item-potency-scales-on-hit` 各补 1 条（193→195）：`blind-stacks-additively-so-two-small-blinds-beat-one-more-evasion`（闪避乘法、致盲加法，实际闪避 = 1-(1-闪避)(1-致盲)，金箍棒 80% 准确率下 50% 闪避仍是 90% 命中，压闪避要叠致盲）、`illusion-on-hit-pays-a-fifth-so-ask-who-swings-the-sword`（on-hit 按 Item Potency 折算，幻象 20%、高射火炮 50%、横扫 60%、侧翼机枪 75%，同源减益只按最高系数覆盖）。

第339轮：零弱点英雄 9→1 + 对局目标两条推理。继续按「hero_id=H 且 relation=countered_by，或 target_id=H 且 relation=counter」口径处理剩余 9 位，先按 matchup_stats 取 n≥25 且 delta 最负的候选，但 tree→gyro、enigma→tiny 两组已存在同对 synergy 记录，按 pair 去重规则整组弃用、改用统计次优项，补 8 条 relation=counter（429→437、436 个唯一 pair）：直升机←剃刀（静电连接 10 秒每秒吸 6~24 攻击力、满级约 240，专抽高射火炮那 12 秒窗口；闪电风暴每 0.5~0.7 秒砸最低血量并削甲，n59 -13.0pp）、小小←光之守卫（致盲之光 45% 落空 4 秒 + 击退 175 距离断投掷 275 半径的抓取，冲击波 1550 距离清推线小兵，n130 -11.2pp）、电炎绝手←赏金猎人（暗影步 20~35 秒隐身 + 破隐 0.9~1.5 秒眩晕，追踪术 25 秒真视 + 承伤 14%，她 600 射程却零位移，n43 -16.2pp）、邪影芳灵←树精卫士（疯狂生长 800 半径禁移动/闪烁/隐身/攻击，同时封死暗影之境与荆棘迷宫，n74 -17.4pp）、复仇之魂←巨牙海民（雪球 1.2 秒 + 每卷一人 +0.2 秒，海象神拳 300% 暴击 + 1 秒滞空，换位只能换不能逃，n50 -11.1pp）、血魔←远古冰魄（冰爆禁疗 10~12 秒且 12%~14% 即死，把渴血的 25% 收割区间直接跳过，n≥20 样本不足、按技能文本推导的弱证据）、上古巨神←沉默术士（全领域静默 4.5~6 秒断掉 1.7 秒回音重踏吟唱这一环，最后遗言施法即沉默，同样缺 n≥20 样本、标为弱证据）、暗影恶魔←死亡先知（沉默 450 半径 3.5~5 秒封住崩裂禁锢的自保，驱邪 26 只恶灵 40 秒持续压血，n32 -13.0pp）），零弱点 9→1，仅剩 techies。推理层针对引用最薄的 game-objective 补 2 条（191→193）：`winning-a-fight-pays-nothing-until-a-building-takes-damage`（团胜收益=窗口内落到建筑上的有效伤害，无兵线时后门保护 50% 减伤 + 180/s 回复把期望收益压到近乎零，三问决定是否喊 push）、`creep-arrival-time-is-the-real-push-deadline`（首波 0:00、每 30 秒一波的固定节拍让「兵在塔下」可提前算出，开团应倒推自兵线而不是顺推自大招）。game-objective 的推理引用 1→3。

第338轮：零弱点英雄续补 8 位 + 攻速/Break 两条推理。按「hero_id=H 且 relation=countered_by，或 target_id=H 且 relation=counter」口径复查剩余 17 位零弱点英雄，先取 matchup_stats 里 n≥32 且 delta 最负的候选，再用 ability_base 反验机制方向，补 8 条 counter（421→429、428 个唯一 pair）：昆卡←暗影萨满（妖术 2.9 秒 + 枷锁引导 4.2 秒合计 7.1 秒，长于洪流 1.6 秒落点与幽灵船 3.1 秒撞击的延迟链）、玛尔斯←齐天大圣（守护之甲正面 70%/侧面 35%，无边击 1100 距离带 True Strike 隔着竞技场先手，金箍棒法 80% 吸血抵掉 280% 暴击换血）、暗夜魔王←冥界亚龙（蝮蛇突袭明写禁用被动 6 秒且穿技能免疫，把夜晚猎手 +24% 移速/+38 攻速一起关掉）、黑暗贤者←暗影恶魔（恶魔净化用基本驱散同时拔掉离子外壳与奔腾，还能打进 2.75 秒禁锢）、光之守卫←树精卫士（疯狂生长 800 半径禁移动/闪烁/隐身/攻击，大于他无位移的站桩蓄力形态；根须不打断引导这点已在条目里写明）、墨客←风行者（集中火力 500 攻速一秒清掉 2~3 格血的墨灵，风步 100% 物理闪避，缚魂 600 半径需第二人成链）、小鹿←光之守卫（冲击波 1550 距离 400 宽清魅惑单位，致盲之光 45% 落空 4 秒砍掉 Impetus 的普攻前端）、原始兽←发条技师（弹幕冲击每 0.7 秒一次 ministun 打断 2.3 秒粉碎引导与 1.7 秒猛冲蓄力，能量齿轮 215 半径锁死直线猛冲），零弱点 17→9。推理层补 2 条（189→191）：`bat-multiplies-every-attack-speed-item`（每秒攻击次数 =(1+AS/100)/BAT，攻速在分子、BAT 在分母，同一笔攻速钱低 BAT 英雄多拿约 42% 攻击次数，700 上限在常规对局几乎不会触顶）、`innate-abilities-are-not-buffs-so-only-break-turns-them-off`（三层关法：主动技能看沉默、buff 看驱散、被动看 Break，先天技能只在被动层且仅可 Break 的那部分吃 Break）。按「单条公理引用次数」复查后，推理层最薄的公理轮到 game-objective（1 条，且它已被 tactics 的 draft/decisions 引用，缺的是推理层入口）。

第337轮：核心反隐清零 + 肉山盾截止时间。上一轮把 1~3 号位反隐缺口压到 5 位后，本轮按同一「接触式 vs 布点式」分工补完最后 5 位（3 位粉：狼人/电炎绝手/原始兽——分别靠 550 移速变身、450 散弹近距离爆发、1200 速度猛冲进场；2 位哨兵：死灵飞龙/不朽尸王——分别靠佣兽 3500 最大距离盘旋、墓碑 30 秒与 1200 半径僵尸潮），1~3 号位反隐缺口 5→0，127 位英雄全部至少一件反隐情境位。推理层补 1 条（188→189）：肉山 0:00 即在场、15:00 前不换坑，每次必掉不朽之守护、拾取后 5 分钟失效，而首次击杀后的复活窗口是 8~11 分钟，所以两只肉山之间至少有 3 分钟（8−5）的无盾空窗——肉山节奏应按「盾 5 分钟 + 之后至少 3 分钟无盾」计价：拿盾方有一个 5 分钟截止时间，对方有一个算得出来的反打窗口，带盾推进时不硬顶、改成换线换塔。另核对第336轮登记的负甲口径问题：`armor-formula` 已明确标注为 7.27 起的对称式（分母取绝对值、非 0.94 指数近似），第336轮推理引用的数值与该式自洽，本轮不改公理。

第336轮：质量审查转向补给线与减甲拐点 + 核心反隐续做。队列全 done 后按「单条公理被推理引用次数」复查，最薄的已从神符层变成 courier-system、fountain-safety、armor-reduction-stacking（各仅 1 条引用），本轮各补推理（184→188）：①信使每人一只、随主人等级同步升级、4 级才飞行，死亡按 45+5×等级 在泉水重生（1 级 50 秒），而兵线 30 秒一波，所以杀信使是一次按兵线计价的 50 秒运送空窗，且对进攻方零成本；②4 级前的信使是地面单位，地面路径必须过固定隘口，暴露面积与飞行后差一个量级，所以补给要按「路线」规划、4 级后才可按「时间」合并运送；③泉水每次命中 +3 攻击、6.67 次/秒、12 秒衰减，折算约每秒 +20 的伤害斜坡，并附 250 半径 25% 溅射，所以抗泉不是血量问题而是斜坡问题，站位必须散开、别把信使与召唤物带进泉口；④正甲每点给恒定的有效生命（EHP=HP×(1+0.06A)，导数为常数），而负甲增伤是分数函数、上界 2.0，所以减甲是前陡后平的曲线，堆到拐点后应改买攻速/暴击。出装沿用接触式/布点式分工续补 8 位核心（5 位粉：力丸/风行者/殁境神蚀者/亚巴顿/破晓辰星，3 位哨兵：孽主/剧毒术士/酒仙），1~3 号位反隐缺口 13→5。

第335轮：质量审查转向神符层 + 核心反隐续做 + 审计器补两条悬空检查。先按「公理引用覆盖」复查，65 条公理全部有引用、无孤儿；再按「单条公理被推理引用次数」找薄处，发现 rune-system 只有 1 条推理引用，强化符/赏金符/神符可见性完全没有推理层。本轮写 3 条（181→184，数值全部取 rules.values）：①强化符 6:00 首刷、之后每 2:00 一枚，而兵线 0:00 首波、每 30 秒一波，所以一个符周期精确等于 4 波兵——抢符是按「4 波兵」计价的定时任务，只在兵线刚清空、下一波还没到线的 8~10 秒出发，蹲符 30 秒等于白送一整波；②赏金符每 4:00 生成、基础给全队每人 40 金（5 人 ≈200 团队金），而强化符走 2 分钟网格、赏金符走 4 分钟网格，两者只在 8/16/24 分钟对齐，那三个点是「双符 + 兵线 + 一次推塔/开雾」的打包窗口；③神符只在阵营视野内可见，而观察者 1600/360 秒、哨兵 1050 真视/420 秒、英雄夜视只有 800，所以抢符的第一动作是补符点视野、第二动作才是位移，守固定符点用哨兵、抓移动中的隐身才用粉（420 秒 vs 12 秒，差 35 倍）。出装沿用「接触式 vs 布点式」分工续补 8 位核心（5 位粉：祈求者/帕格纳/雷泽/虚无之灵/瘟疫法师，3 位哨兵：谜团/沙王/黑暗贤者），1~3 号位反隐缺口 21→13。本轮同时把登记两轮的「公理零引用」（warn 级）与「已移除装备被引用」（error 级）两条检查并入 `scripts/quality_audit.py`，此后每轮自动执行。第334轮：质量审查转向对线期层 + 核心反隐续做。上轮补齐公理引用后按主题分布找薄处：检测/视野类推理已有 70 余条，而对线期/兵线只有 4 条，本轮从既有兵线公理写 3 条（178→181）：①兵线位置本质是「双方小兵谁先死光」，而对敌方英雄下攻击指令就会把 500 半径内敌兵拽走 2.3 秒（指令仇恨 3 秒冷却、技能与手动法球不吸仇恨、5:00 前新兵不响应），所以控线是改小兵存活时间而不是改站位；②野点每分钟整点刷新、框内任何单位即跳刷，所以堆野（53~55 秒把野带出框）与封野（把守卫塞进框）是同一条判定的正负两号，同一分钟只能选一个，按「谁一分钟清得完」决定；③塔伤固定不随连击递增、有兵打兵无兵打英雄、无兵时英雄对建筑伤害还被背门保护削，所以越塔与推塔的许可条件都是兵线还在，兵死光的那一刻就是必须撤的时刻。出装按分工续补 8 位核心（5 位粉：编织者/哈斯卡/小小/石鳞剑士/穆尔塔，3 位哨兵：幻影长矛手/天穹守望者/独行德鲁伊），1~3 号位反隐缺口 29→21。

第333轮：质量审查换到「公理零引用」+ 核心反隐续做。先跑一致性审计（装备引用悬空、已移除装备被引用、对位英雄 id 越界、推理前提悬空）全为 0；再查公理被引用情况，发现 3 条公理从未被任何推理使用，本轮为它们各补 1 条推理（175→178）：①攻速区间封顶 700，r=AS/(100×BAT)，600→700 只提 16.7%，越接近上限单件攻速装换来的出手越少；而闪避/致盲按「这一次判不判命中」结算，削减比例等于闪避率、不随对手攻速缩水，所以后期对阵堆攻速的核心先压命中再谈护甲，破闪避要用穿透而不是撞概率；②先天技能是固定值或按英雄等级缩放、不占技能点，而沉默只关施法、眩晕关动作，只有 Break 关被动，所以先天技能只吃 Break 与等级差，「主加哪个技能」不影响它；③地图近似镜像，整套眼位可 180° 旋转照搬，但肉山有两坑、15:00 前不换坑、之后白天在夜魇坑夜晚在天辉坑，真视又只在已有友方视野处生效，所以「肉山门口」是随时间与阵营切换的目标而不是固定坐标。出装按分工续补 8 位核心（5 位粉：敌法师/冥魂大帝/噬魂鬼/变体精灵/影魔，3 位哨兵：卓尔游侠/娜迦海妖/冥界亚龙），1~3 号位反隐缺口 37→29。另核对第329~330轮 14 条「被谁克制」条目的方向与页面呈现：数据的 hero_id 均为被克方，页面按 relativeOf() 双向翻转，被克方显示「被克」、克制方显示「克制」，双向均正确，未改数据。

第332轮：质量审查续做核心视角反隐（45 位待评估）。本轮先把「为什么是这一件」推清楚，再补位：新增 3 条推理（172→175）——①幻象/召唤物的视野只回答「这片有没有可见单位」，隐身单位根本不进入视野层，真视是另一层（哨兵 1050 / 宝石 900），所以派蜘蛛、树人探林子不等于抓隐身；②哨兵不产生地面视野、真视只作用于已有友方视野，而先知树人的视野昼夜都只有 500（不到 1050 的一半），所以哨兵必须贴在身体视野的圆心上，插在离身体 600 处有效覆盖不到一半；③隐身只改变「被不被看见」，不改变他要赚的钱，猎人型（赏金/力丸/司夜刺客）位置被「哪条线有人」固定、贴身型（克林克兹/斯拉克）被「要打的人在哪」固定，反隐该盖他必经的点。

出装补 8 位核心情境反隐位（按「落点型 vs 布点型」分工）：风暴之灵、痛苦女王、灰烬之灵、凯、伐木机补显影之尘（80）——他们的伤害窗口都在落地后一两秒（超负荷 300 半径 / 0.8 秒、尖叫 600 半径、残焰 450 半径、猛禽舞 425 半径 4 击、旋风死亡 325 半径），粉必须跟落点走，而不是出发前撒；育母蜘蛛、先知、米波补哨兵（50）——三者本来就有身体视野（蛛网半径 1200、树人视野 500、分身铺多个营地），缺的只是揭隐层，哨兵贴在身体视野圆心才让 1050 真视满额。1~3 号位反隐缺口 45→37；matchups 421 未改，未动任何既有条目。

第331轮：质量审查换缺口。零弱点英雄从 31 位补到 17 位后，覆盖面维度上更大的洞在「1~3 号位的反隐」——按 `position∈{1,2,3}` 且情境位不含哨兵/粉/宝石统计，仍有 53 位核心一件反隐件都没有。本轮不追同一维度第三次，改做这件事，并先把「为什么是这一件」推清楚：新增 3 条推理（169→172）——①核心的反隐预算按「一次死亡的期望损失」定价而不是按「抓没抓到」（复活时间 × 单位时间收益 + 连杀赏金 + 让出的资源，对比 80 金的粉）；②核心带粉、辅助带哨兵的差别在「位置由什么决定」：核心的位置由刷钱路线决定，无法预知敌人从哪来，所以只能用接触式；辅助的位置由「队伍需要视野的地方」决定，才具备布点前提；③宝石不是粉的上位替代，而是把「真视中心」绑在一个活人身上的节奏赌注，死亡掉落 + 买活成本使它在落后/均势时是负期望。

出装补 8 位 1 号位情境反隐位（核心视角，按「接触式 vs 布点式」分工）：幻影刺客、恐怖利刃、巨魔战将、乌尔萨、混沌骑士、齐天大圣补显影之尘（80）——机械差异在于他们必须贴身或突进（幻影突袭 650~950、战斗专注 6.5 秒站定、怒意狂击 8~20 秒重置、实相裂隙 300~450 牵引、丛林之舞 1000 跳树），所以粉要撒在落点圈内；斯拉克、克林克兹补哨兵（50）——两者的生存形态本身就是「不被看见」，要的是反拆对手为自己布的眼，而不是找隐身单位。1~3 号位反隐缺口 53→45；matchups 421 未改，未动任何既有条目。

第330轮：质量审查续做弱点覆盖。上一轮把「每个英雄是否至少有一条被谁克制的信息」作为审查维度，31 位零弱点英雄补掉 7 位后还剩 24 位。本轮沿用同一口径再补 7 个洞，做法固定为「统计先筛、机制再验」：先按 `matchup_stats.json` 取每个零弱点英雄「n≥15 且 delta 最负」的对位，再逐条拿 `ability_base.json` 的实际数值反验方向，只留统计与机制同向的。新增全部为 `relation=countered_by`（该英雄被 X 克制），matchups 414→421、421 条/420 个唯一无序 pair，零弱点英雄 24→17。

七条：末日←亚巴顿（回光返照 400 生命阈值被动自动触发、4/5/6 秒内伤害全转治疗，末日禁施法关不掉、本身也不附带 Break，纯粹 DoT 的大部分窗口在喂血，n34 29.41% 对基线 52.58%，-23.2pp）；术士←祸乱之源（恶魔掌控 4.75/5.25/5.75 秒引导、穿减益免疫、每秒吸 5% 魔法，术士被按住就开不出蓝耗 600 的混乱之祭，BKB 也挡不住这段控制，n51 -18.1pp）；帕格纳←半人马（践踏 325 半径 1.6~2.2 秒眩晕打断生命汲取引导，双刃剑 220 半径 330 加 135% 力量、零蓝耗所以幽冥守卫几乎无收益，n47 -15.6pp）；裂魂人←艾欧（巨力重击按自身移速 24%~36% 造成伤害，羁绊牵敌减速 15%~60% 直接砍掉这条链，同时把 55%~115% 生命/魔法恢复传给被冲核心，降临 12 秒后把核心带走，n26 -27.6pp）；祸乱之源←死亡先知（点地沉默 450 半径、3.5~5 秒，掐断贴身引导；恶灵 10/18/26 只、700 半径、不可指向，Bane 无 AoE 清不掉，n22 -22.6pp）；拉席克←树精（疯狂生长 800 半径缠根 3~5 秒并禁移动/闪烁/隐身/攻击且穿减益免疫，大于拉席克 450~500 的输出半径，活体护甲每秒治疗再抵消爆破的多次小额纯伤，n41 -14.2pp）；大地之灵←谜团（憎恶三段每 2 秒一次打断滚石—摔击—磁化连段，午夜凋零按当前生命 4%~10% 每秒反制其力量坦度，黑洞 420 半径 4 秒穿减益免疫，n37 -23.9pp）。

七条均保留公开统计与基线 caveat（样本 22~51 局、全分段、patch 仍 pending，delta 只作弱证据），未改动任何既有条目；inference 169 / items 99 / hero_builds 127 未变。

第329轮：质量审查从「basis 分布」转向「覆盖面」。上一轮补完 vision 后 basis 分布已不薄（control 114 / aoe 70 / mobility 58 / physical 48 / sustain 40 / damage-type 32 / vision 27 / resource 25），但按「每个英雄是否至少有一条被谁克制的信息」重算，仍有 31 位英雄完全没有弱点条目——教练端拿不到「你选的英雄怕谁」这条提示。本轮补其中 7 位，全部 relation=countered_by、pair 双向去重、附公开统计与基线 caveat（407→414，413 个唯一无序 pair）：死亡先知没有位移也没有硬控，唯一打断是 900 施法/450 半径/3.5~5 秒的点地沉默，而恶灵 700 半径/525 速度/40 秒要贴身，狙击手被动 +160~400 加瞄准 +75~300 攻击距离正好站在半径外，榴霰弹 400~475 半径减速与爆头 40% 概率的 -100% 移速/攻速反复掐断推进（n39 20.51% 对 46.40%，支持）；食人魔的高血池被谜团午夜凋零 600 半径按当前生命 4%~10% 每秒反着用，憎恶 3 段每 2 秒 0.3~0.9 秒眩晕打断多重施法连招，黑洞 420 半径 4 秒纯粹 90~180 每秒穿减益免疫（n21 -29.7pp，小样本）；撼地者押在跳刀进场，高射火炮 1050 半径、每次攻击额外打 4~7 个目标、持续 12 秒，被蹭到就让跳刀吃 3 秒伤害冷却，追踪导弹 1.3~2.5 秒眩晕锁定后还追隐身（n26 -23.4pp，且反向同样成立，属谁先手谁赢）；寒冬飞龙的极寒之拥只挡物理，帕吉肉钩纯粹 150~360 穿减益免疫、腐烂 250 半径魔法、肢解 2.75 秒引导全在口子外，冰茧给自己等于原地等死（n32 -25.8pp）；殁境神蚀者的奥术天球按最大魔法 9%~12%、责难护盾等于 9%~12% 最大魔法、神智之蚀按魔法差 0.35，敌法师每击烧 25~40 + 1.8%~4.5% 最大魔法并按 65% 折物理，一次普攻同时削三项资源，而法术反制挡不住攻击修正（n16 -21.3pp，极小样本）；冥界亚龙全是魔法 DoT 与减速，全能驱逐 5 秒减益免疫 + 60% 魔抗直接挡掉蝮蛇突袭与幽冥剧毒的挂载，洗礼 260 半径纯粹伤害 + 90~300 治疗把消耗补回来（n20 -19.6pp）；幽鬼靠换位与鬼影进场，末日 12~16 秒禁施法禁治疗 + 22~66 每秒纯粹把两件事一起关掉，焦土 666 半径还能一路追（n17 -13.6pp）。推理层与英雄专属出装本轮未改：inference 仍 169、items 仍 99、hero_builds 127/127。审计 0 error / 0 warning / 1 info，页面 0.9.57。

第328轮：质量审查换了方向——不再加推理，而是补最薄的一层应用。matchups 的 basis 分布里 vision 只有 20/400，于是新增 7 条视野/侦测类克制（400→407），全部 pair 去重：斯拉达腐蚀之雾 900/5 秒 CD/18 秒持续/-8~-20 甲，5 秒 CD 短于沙王沙尘暴 16~28 秒的持续时间，所以整段风暴都能被雾无缝盖住，0.7 秒渐隐也救不了他（n64 57.81% 对基线 50.08%，支持）；赏金追踪 1000/25 秒/6~14% 易伤，25 秒比风暴最短 16 秒更长，同样整段标记（n19 63.16% 对 54.61%，小样本），但要先用追踪逼出掘地穿刺再用破隐一击打断地震的 2 秒前摇；斯拉达照得出司夜刺客 45~55 秒的复仇，可尖刺外壳 2 秒内反射 140% 并眩晕 0.7~1.6 秒，纯物理近战撞上去就翻车，n87 43.68% 对 50.08% 反向，所以降为条件克制；宙斯雷击点地 600 半径/5 秒真视/CD6，能把米拉娜 18 秒的月之暗面拆成一个 5 秒窗口，还追不上她跳跃的 6%~24% 移速（n32 +5.37pp 弱支持）；赏金追踪同样不吃月之暗面的免疫（n26 +3.08pp）；幽鬼鬼影 6 秒给每个敌人派幻象，等于全场点亮力丸的永久隐身，但只有 n1，只作机制结论；骨隐步 35~45 秒对雷击 5 秒窗口是长期拉锯，n38 几乎中性。推理层与英雄专属出装本轮未改：inference 仍 169、items 仍 99、hero_builds 127/127。审计 0 error / 0 warning / 1 info，页面 0.9.56。

第327轮：质量审查把反隐从「站在哪、能不能看见」推进到「什么时候撒、圈心在哪」（推理 164→169）：粉固定 1050、12 秒，而英雄夜视只有 800——夜里的 1050 粉圈比任何人的视野都大，那多出的 250 半径是队伍凭空拿到的一块可见区，白天 1800 视野本来就盖住整个粉圈，粉只剩「把隐形变可见」，观察者 1600 仍不可替代；跳刀是 1200 点地位移、受伤后 3 秒不可用，进场本身不需要目标可见，而粉圈以施法位置为圆心固定下来——1200 大于 1050，所以起跳前撒的粉会留在起跳点，落地后交战区可能在圈外，正确顺序是「落地立刻撒、再交控制」；宝石被动 900 跟随持有者，全队唯一的移动反隐圆锚在一个人身上，他站偏 400 圈心就偏 400，所以宝石给站队形中央的第二排（三/四号位），不给跳刀开团手；哨兵 420 秒正好 7 分钟，对线期 0~14 分钟按两段各一颗钉在拉野口与河道入口，粉留到真要打的那一刻；反隐的产出是信息，同点第二颗粉/第二颗哨兵扫的是同一片已覆盖区域，判据是「目标还在不在圈里」，不是「刚才没抓到」。本轮为斯温/帕克补显影之尘、炼金术士/圣堂刺客/玛尔斯补哨兵守卫；5 条 coach_note 补风暴之拳 600 单位指向、酸雾 900 点地 350~500、不稳定化合物蓄满 5 秒/爆炸半径 250、灵能陷阱给视野非真视（数值 pending）、梦境缠绕 750/375/5~6 秒、竞技场 400/550/5.5 秒；核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.55。

第326轮：质量审查把反眼从「花多少钱」推进到「站在哪、能不能看见」（推理 159→164）：真视只让隐形单位与守卫「可见」，它不改写视线判定——地面视野会被高地、树墙与遮挡物切断，所以 1050 圈里被地形挡住的位置照样看不见，反高台眼先要解决视线（落点在能俯视处，或用战鹰/雷击这类飞行视野），「有真视」不等于「看得见」；同理，拆眼的人必须站进自己的真视圈：哨兵压住敌方守卫、人却停在 1050 外，圈里是空的，所以落点该压在我和那颗眼之间，而不是压在眼上；高台上的观察者看不见紧贴台缘的死角，从坡下正面仰视上去永远是我方被看、对方不被看；敌方眼位是可预测的：观察者免费但只有 2 颗配额、135 秒补货，对手必然把眼放在「我方下一步要打的东西」上，反眼就按推塔/打盾/开雾的目标反推那 2~3 个点；最后，同样一颗哨兵在防守时能吃满 420 秒并清零对手的进攻信息，进攻时寿命被行走吃掉，所以反隐预算优先花在要守的那片。本轮为美杜莎/死亡先知/半人马战行者补哨兵守卫、矮人直升机/拉席克补显影之尘；5 条 coach_note 补石化紧握点地命中后目标可见但能否命中隐身未核实、追踪导弹锁定后追隐身而锁定需视野、火箭弹幕 400 与副炮 700 只打视野内、恶灵 700/40 秒对建筑半伤、脉冲新星 500 无目标、践踏 325 蓄力期间被缴械；核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.54。

第325轮：质量审查继续 1~3 号位视野/反眼，转到「反眼这件事本身的成本」（推理 154→159）：观察者被拆的赏金按分钟增长（每分钟 +4 金、+8 经验），而拆一颗只需英雄打 2 下，所以早拆一颗刚插的眼几乎不赚钱，拿走的是对手本轮最长 6 分钟的视野配额；反过来说，拆眼在任何时候都是一段「位置固定、连续 2 下攻击间隔」的动作，在没有己方视野掩护、敌方可一秒到达的位置排眼是负收益动作，核心尤其不能为此停下走位；哨兵真视只作用于 1050 内已有友方视野，因此反眼成本随「离我方已有视野的距离」上升，优先级是正在推的塔前 > 己方野区入口 > 河道神符与肉山门口 > 敌方深野；7.40 起守卫不能放在友方 1 秒内放置的同类守卫 300 半径内，同点叠两颗哨兵无效，真视覆盖只能靠人走到另一个点，成本是走位时间而不是金币；最后，粉是固定区、以施放点为中心不跟随，所以「谁带」取决于接触瞬间谁已经在圈里——前排与先手带，后排只在独自进野、推线、打盾时自带一份。本轮为露娜/兽王/潮汐猎人补哨兵守卫、宙斯/马格纳斯补显影之尘；5 条 coach_note 补月蚀不能伤害隐身单位且把白天变黑夜 10 秒（自己视野也从 1800 掉到 800）、雷击 600/5 秒只算探针而粉 1050 是它的 1.75 倍、战鹰 25 秒环绕视野替代不了 420 秒哨兵、毁灭 1250 比哨兵 1050 大、两极反转 430 拖拽/410 施法/0.3 秒前摇；核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.53。

第324轮：质量审查继续 1~3 号位视野/反眼需求，把「谁能对黑区出手」单独拆出来（推理 150→154）：ability_base 里激光只有 Unit Target、雷击是 Unit Target + Point Target、光击阵/洪流/时间结界是 Point Target，狂战士之吼是 No Target——单位指向在无视野时是按不出来，点地/无目标只要有落点就能对着迷雾出手，所以没有道具时点地技能是唯一的黑区探路手段，但它按落点覆盖、不是真视；宙斯雷击点地会自动作用于 325 内最近敌方英雄，并在 600 半径给 5 秒真视，面积约为哨兵 1050 圈的 32.7%、寿命约 1.2%，属零成本即时探针而非驻留真眼；时间结界说明写明「在其中的隐形敌人会显形」，所以虚空的反隐支出只该买进场前那一段，结界内不必再叠粉；粉与哨兵都是固定区（粉 1050/12 秒、离开残留 8 秒、不跟随），只有宝石 900 跟人且只在已有视野内生效、死亡掉落，因此固定区反隐只对「走不掉的目标」成立，抓隐身核心必须先控后撒粉。虚空假面/修补匠/莉娜/昆卡各补显影之尘，斧王补哨兵守卫（只在守高地或推进、辅助到不了时反眼，战吼 315 无目标不需要粉）；5 条 coach_note 补结界内自动显形、激光与神灭斩单位指向需先有视野、光击阵 250/0.5 秒可探路但非真视、洪流泡泡只给雾中视野、哨兵不提供地面视野；核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.52。

第323轮：质量审查继续 1~3 号位视野/反眼需求，把「先手链的第一环是视野而不是控制」拆成四条边界（推理 146→150）：末日 400 距离/0.5 秒前摇、燃烧枷锁 200 距离、无敌斩 450 距离都属单位指向，没有目标视野时不是打不中而是**按不出来**，所以粉/哨兵买到的是施法资格，不是额外输出；斯拉达侵蚀雾霭 900 距离、CD 5、18 秒真视并留 7 秒水迹，长于粉的 12 秒，因此自带真视只消掉「维持」成本，第一次锁敌仍要外部视野；粉是 Instant Cast / No Target、0 前摇，而末日前摇 0.5 秒、狂战士之吼与无敌斩各 0.3 秒，所以粉只能先撒后交控制，撒在控制之后目标已位移、CD 30 秒又没有第二发；反隐采购按「谁会被隐身直接杀死、谁的技能会因无视野失效」排序，脆皮长手与单位指向先手优先、肉核最后，位置只决定谁付钱。主宰/蝙蝠骑士/狙击手/末日使者/斯拉达各补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，只显隐身英雄、不排眼、不给普通视野、粉区固定），5 条 coach_note 补无敌斩期间可用物品但跳斩只对可见敌人、枷锁必须贴到 200 内才点得出、暗杀瞄准 2 秒且隐身不躲弹道但施放需视野、末日 0.5 秒前摇、侵蚀雾霭只省维持；核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.51。

第322轮：质量审查转向 1~3 号位视野/反眼需求，把核心视角拆成四条边界（推理 142→146）：夜晚英雄视野从 1800 降到 800，没有观察者覆盖时安全刷钱半径必须收缩，不能沿用白天推进距离；刷钱点要同时覆盖补刀点与身后撤退通道，只看到兵线、看不到退路就是负期望；核心默认不背反隐，真正成本是主栏一格与离开兵线的行程，不是 50/80 金，只有在队伍缺反隐或隐身直接威胁输出/逃生时才临时带；核心反眼是拿刷钱时间换视野剥夺，只有这只眼覆盖下一个肉山/推塔目标且不丢一波兵/野区节奏时才做。血魔/暗夜魔王/军团指挥官各补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，只显隐身英雄、不排眼、不给普通视野、粉区固定），3 条 coach_note 补焦渴只对低血目标真视、粉区固定与决斗前必须先显形；核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.50。

第321轮：质量审查补齐最后 3 个四五号位反隐位，并把反隐选择拆成三条边界（推理 139→142）：反隐先按目标类型分流，静态守卫/目标点用哨兵，移动隐身英雄用显影之尘，宝石只在需要兼顾且团队能护时买，用粉排眼或用哨兵追人都是错配；反眼时机看敌方观察者剩余寿命与目标窗口，刚放的新眼且马上要打肉山/推塔时拆，接近自然到期的眼可以放过，不要见眼就交哨兵；裂魂人冲刺视野半径为 400，面积约为哨兵 1050 的 14.5%，且只跟被点目标走，盖不住身后冲锋路线与侧翼高台，不能替代区域反眼。裂魂人/朗戈各补哨兵守卫（50，1050 真视/420 秒/无持续地面视野/落点 150/12 秒），巫妖补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，粉区固定、只显隐身英雄、不显守卫、不给普通视野、不阻止 TP）；3 条 coach_note 补 400 视野、拉人 235~325、粉区固定与真视前置边界。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.49。

第320轮：质量审查继续剩余四五号位反隐，把「全图沉默」「野怪视野」「粉的接近能力」「钩前/钩后」拆开，补 4 条可回溯推理（推理 135→139）：全领域静默只封施法，不带视野组件，隐身目标仍需哨兵/粉/普通视野定位；被魅惑/支配的野怪只有普通视野，能替代观察者位置、照不出隐身与守卫；显影之尘的 20% 减速是软控制与追击税，不能把圈外目标拉进近战范围，先有控制/贴身再撒；钩/冲脸先手应先放哨兵确认进场路径与敌方守卫，粉留到目标落地后压二次隐身。6 位辅助各补 1 件情境装备：大地之灵/魅惑魔女/帕吉/工程师补哨兵守卫（50，1050 真视/420 秒/无持续地面视野/落点 150/12 秒），食人魔魔法师/沉默术士补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，粉区固定、只显隐身英雄、不显守卫、不给普通视野、不阻止 TP）。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.48。

第319轮：质量审查把反隐选择拆成四组边界，补 4 条可回溯推理（推理 131→135）：追踪/阿托斯/灵魂释放是点状真视，只锁一个目标，不照守卫、不覆盖第二人，不能替代 1050 区域反隐；哨兵要放在敌方进场路径而不是团战中心，1050 圆只覆盖落点，开团后才丢只能抓已经进场的人；真视宝石 900 金死亡掉落，辅助先买等于把团队资产放在最易被秒的位置，均势/落后先用 50 金哨兵；主栏只有 6 格，哨兵与粉各占一格，反眼/区域用哨兵、追隐身英雄用粉，另一个交给队友，不能全带。6 位辅助各补 1 件情境装备：赏金猎人/米拉娜/司夜刺客/全能骑士补哨兵守卫（50，1050 真视/420 秒/无持续地面视野/落点 150/12 秒），玛西/巨牙海民补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，粉区固定、只显隐身英雄、不显守卫、不给普通视野、不阻止 TP）。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.47。

第318轮：质量审查继续四五号位反隐，把「真眼库存」「粉能不能反眼」「反眼赚不赚」拆开，补 4 条可回溯推理（推理 127→131）：哨兵初始 3/上限 8/70 秒补 1，除开局 3 只外可持续获得速度只有每 70 秒 1 只，一波双真眼要 140 秒补回，会透支下个目标；显影之尘只显隐身英雄，不显守卫、不给普通视野，反眼必须用哨兵/宝石主动；粉区固定在施放位置、1050/12 秒、不跟随，离开只剩 8 秒残留，要撒在交战点并接控制，不能追人；观察者免费/1600/360 秒，赏金每分钟 +4 金/+8 经验，但规则层没有基础赏金，算不出精确回本，反眼价值是剥夺 1600 半径/最长 360 秒信息，不是追赏金。6 位辅助各补 1 件情境装备：撼地者/上古巨神/远古冰魄补哨兵守卫（50，1050 真视/420 秒/无持续地面视野/落点 150/12 秒），拉比克/天怒法师/百戏大王补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，粉区固定、只显隐身英雄、不显守卫、不给普通视野、不阻止 TP）。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.46。

第317轮：质量审查继续四五号位反隐，先把「真视能不能照亮迷雾」与「真假眼换眼排期」拆开，补 4 条可回溯推理（推理 123→127）：哨兵真视只作用于 1050 内已有友方视野，自己不会生成地面视野，所以高台/树林后的守卫要先有观察者、兵线或技能视野；宝石被动 900 只在已有视野内生效，只有主动 300 半径/4 秒/CD12 能直接照出战争迷雾中的守卫，死亡掉落；观察者 360 秒=6 分钟，目标前 30~60 秒插才能在目标时刻仍亮，早于目标前 6 分钟插会先过期；哨兵 420 秒比观察者多 60 秒，不能共用同一个换眼计时，观察者到期时仍覆盖事件的哨兵应保留。6 位辅助各补 1 件情境装备：戴泽/艾欧/树精卫士补哨兵守卫（50，1050 真视/420 秒/无持续地面视野/落点 150/12 秒），祸乱之源/邪影芳灵/暗影恶魔补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，粉区固定、只显隐身英雄、不显守卫、不给普通视野、不阻止 TP）。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.45。

第316轮：质量审查继续四五号位反隐身，先把「视野信息」与「真视侦测」拆成两层，补 4 条可回溯推理（推理 119→123）：观察者 1600 地面视野/360 秒与哨兵 1050 真视/420 秒互不替代；哨兵真视是 1050 圆，不是全图反隐；哨兵无持续地面视野、落点只有 150 半径/12 秒，不能当假眼；烟雾免疫真视但进入敌方英雄/塔 1025 即破雾，开雾最后一段必须靠 +25% 移速与先手一次跨过。6 位辅助各补 1 件情境装备：术士/寒冬飞龙/光法/双头龙补哨兵守卫（50，1050 真视/420 秒/无持续地面视野/落点 150/12 秒），干扰者/天涯墨客补显影之尘（80，1050/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30，粉区固定在施放位置，只显隐身英雄、不显守卫、不给普通视野、不阻止 TP）。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.44。

第315轮：质量审查转向四五号位反隐身/反强驱散口径，补 4 条可回溯推理（推理 115→119）：莲花 Echo Shell 是基础驱散+单体指向反弹、不是强驱散/免控；沉默只封技能不封主动道具，血棘/紫怨不能阻止 BKB/莲花/分身解；烟雾免疫真视，真眼/宝石不能提前揭雾；反隐只给信息，没有控制/爆发不等于击杀。6 位辅助各补 1 件情境装备：水晶室女/戴泽/暗影恶魔补莲花（3850，+10 甲/+6.5 回血/+4 回蓝/+250 魔法，900/5 秒/CD15/蓝175），陈/凤凰/森海飞霞补哨兵守卫（50，1050 真视/420 秒/无地面视野/库存 3-8/70 秒补 1）。6 条 `coach_note` 标明莲花清不掉眩晕/妖术/末日、目标仍吃原技能、AoE 不反弹；真眼不显形烟雾、反眼要进 1050、观察者 1600 先看见。核心/前期未改，items 仍 99。审计 0 error / 0 warning / 1 info，页面 0.9.43。

第314轮：质量审查继续情境覆盖，转向 1~3 号位尚未覆盖的反高回复/反闪避/沉默缺口，10 位英雄各补 1 件情境装备，核心/前期未改，装备库未新增（items 仍 99）。半人马战行者/孽主/伐木机/原始兽各补灵魂之瓮（2725，+10 全属性/+1.75 回蓝/+2 甲；850 距离/8 秒，对敌每秒 4% 当前生命+25 并压低 70% 治疗与生命回复，对友军 +40/秒，CD10、初始 2 充能，1500 内敌英雄死亡补充能，可被基础驱散）；卓尔游侠/狼人/炼金术士各补金箍棒（5000，+55 攻击/+50 攻速，80% 概率穿透闪避并附 70 魔法，剩余 20% 仍会落空，不提供真视）；克林克兹/编织者/穆尔塔各补血棘（6250，+25 智力/+70 攻速/+20 攻击/+4 回蓝，900 距离沉默 5 秒，结束按目标期间实际伤害 60% 追加魔法，期间对其攻击必中，无暴击/穿刺，沉默可被 BKB/吹风/莲花/分身解，与紫怨共享 CD）。10 条 `coach_note` 补：瓮只压治疗/回复、必须跟爆发才变成击杀，充能跟 1500 内英雄死亡走；金箍棒是 80% 穿透不是必中，狼/精灵狼等召唤物不吃本体金箍棒；血棘沉默窗口要先确认目标没开 BKB，缩地不触发攻击特效、必须显形后用普攻/连击挂。审计 0 error / 0 warning / 1 info，页面 0.9.42。

第313轮：质量审查从四五号位转向 1~3 号位的反幻象/反召唤缺口，10 位英雄各补 1 件情境装备，核心/前期未改，装备库未新增（items 仍 99）。帕克补希瓦的守护（4500，+17 甲/+60 范围，1200 光环敌人 -40 攻速、不叠、穿减益免疫，主动 225 魔法/-30% 移速 4 秒/CD27）；雷泽/孽主/暗影恶魔/伐木机/酒仙/破晓辰星各补赤红甲（3725，+250 生命/+9 回血/+5 甲，主动 Guard 7 秒让 1200 内友方英雄与建筑 100% 格挡每次普攻，近战 70+施法者最大生命 2%、远程 45+2%，CD40，同单位 39 秒锁，可驱散，且不影响 creep-hero）；独行德鲁伊/米波/天穹守望者各补强袭（5125，自身 +10 甲/+30 攻速，1200 光环友军/建筑 +5 甲/+30 攻速、敌军/建筑 -5 甲，自身合计 +15 甲/+60 攻速，同名不叠）。10 条 `coach_note` 补：幻象 bonus 护甲/魔抗被 100% 清零，强袭/希瓦的加甲不保幻象；赤红甲格挡逐段且在护甲前，专克低伤高频的幻象/召唤物，对单发高伤只是一次 70+2% 施法者最大生命；Guard 可驱散且不影响 creep-hero，酒仙三元素别当分身保命；希瓦 -40 攻速相对 DPS 降幅 0.40/(1+IAS)，对低攻速召唤物更明显；强袭服务熊灵/米波克隆/天穹复制体等英雄或召唤物，不服务幻象。审计 0 error / 0 warning / 1 info，页面 0.9.41。

第312轮：把第311轮的反召唤/反幻象/反治疗/团队续航推理落到 10 位四五号位英雄的情境位，核心/前期未改，装备库未新增（items 仍 99）。撼地者/司夜刺客各补赤红甲（3725，+250 生命/+9 回血/+5 甲，被动 60% 格挡 75/50，主动 7 秒让 1200 内友军与建筑 100% 格挡每次普攻，近战 70+施法者最大生命 2%、远程 45+2%，CD40/蓝75，可驱散、同单位 39 秒锁）；天怒法师/赏金猎人各补希瓦的守护（4500，+17 甲/+60 范围，1200 光环敌人 -40 攻速，主动约 900 半径 225 魔法/-30% 移速 4 秒，CD27）；大地之灵补强袭（5125，自身合计 +15 甲/+60 攻速，光环友军/建筑 +5 甲/+30 攻速、敌军/建筑 -5 甲）；魅惑魔女/寒冬飞龙各补圣洁吊坠（2250，被动 +10% 治疗输出，主动 +15% 受治疗并每充能回 17 生命/15 魔法，最多 25 充能/CD13）；朗戈/水晶室女/暗影萨满各补卫士胫甲（4350，Mend 1200 半径 325 生命+200 魔法/CD45，光环 +2.5 回血/+1.5 回蓝；同单位 44 秒内不会第二次 Mend）。10 条 `coach_note` 补：幻象 bonus 护甲/魔抗被 100% 清零，+5 甲光环对幻象零收益、对召唤物才是物理 EHP；赤红甲格挡逐段且在护甲前，60 点幻象普攻被整段吃掉、300 点本体普攻只掉 70；希瓦 -40 攻速相对 DPS 降幅 0.40/(1+IAS)；治疗放大同时作用于输出与受治疗两端，优先覆盖高抗性前排；卫士胫甲 325/45 秒约 7.2 原生 HPS，是团战重置不是持续奶量。审计 0 error / 0 warning / 1 info，页面 0.9.40。

第311轮：质量审查转向最薄的定理层，新增 10 条反召唤/反幻象/反治疗/团队续航推理（inference 105→115），全部只由现有 rules 推导、未新增英雄/装备数值。要点：① 幻象的 bonus 护甲/魔抗被 100% 否定，加甲光环保幻象是零收益；② 同一件加甲光环能保陈/维萨吉/兽王/先知的召唤物，却保不了 PL/TB/娜迦的幻象；③ 赤红甲的固定格挡逐段结算且在护甲前，专克幻象/召唤物/多段，不抗单发高伤；④ 希瓦 -40 攻速的相对 DPS 降幅 = 0.40/(1+IAS)，对低攻速目标更狠，对高攻速核心只是小比例；⑤ 灵魂之瓮的 -70% 治疗只压恢复，必须跟爆发才能变击杀；⑥ 瓮的充能由 1500 内英雄死亡补充，强度跟击杀密度而非时间走；⑦ 清召唤物只是止损，杀召唤师才同时拿经济、断下一波召唤、关推进窗口；⑧ 幻象对建筑 40%、对保护建筑 25%，只能磨塔不能替代兵线本体；⑨ 同样 325 治疗，给 60% 物理减伤前排约等于 812 物理 EHP，给 0 甲后排只有 325；⑩ 卫士胫甲 325/45 秒约 7.2 原生 HPS，是团战重置而非持续奶量。本轮未改英雄专属出装与装备库；审计 0 error / 0 warning / 1 info，页面 0.9.39。

第310轮：质量审查继续情境覆盖，检查反建筑/反高甲与团队攻速的剩余缺口。工程师/森海飞霞各补陨星锤（2750，+6 力/+6 敏/+22 智，2 秒引导+0.5 秒落地，400 半径 150 伤害+0.75 秒晕，随后 60/秒灼烧 6 秒并减速 15%，对建筑 75%，CD24）；上古巨神补强袭（5125，自身合计 +15 甲/+60 攻速，1200 光环友军/建筑 +5 甲/+30 攻速、敌军/建筑 -5 甲）；食人魔魔法师/玛西/巨牙海民各补战鼓（1625，+8 力量，1200 光环 +15 移速/+2.5 回血，主动 6 秒 +35 攻速/+13% 移速，CD45、8 充能），裂魂人补炎阳纹章（2575，+7 甲/+25 移速/+200 生命/+200 魔法；主动 7 秒给友军 +5 甲/+60 攻速/+15% 移速+350 物理盾，CD16）；拉比克/远古冰魄/邪影芳灵各补希瓦的守护（4500，+17 甲/+60 范围，1200 光环敌人 -40 攻速，主动约 900 半径 225 魔法/-30% 移速 4 秒，CD27）。10 条 `coach_note` 补建筑 75% 结算与引导打断、自然秩序与强袭减甲叠加、战鼓攻速对怒拳破的边界与炎阳对巨力重击移速的增幅、希瓦光环不阻挡法术，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.38。

第309轮：质量审查继续情境覆盖，检查反高回复/反治疗/反隐身与先手控制的剩余缺口。巫妖/干扰者/军团指挥官/不朽尸王各补灵魂之瓮（2725，+10 全属性/+1.75 回蓝/+2 甲，850 距离/8 秒，对敌每秒 4% 当前生命+25 并压低 70% 治疗与生命回复，对友军 +40/秒，CD10、2 充能）；神谕者/莱恩各补哨兵守卫（50，1050 真视/420 秒，不提供地面视野，库存 3/8、70 秒补 1），复仇之魂/发条技师各补显影之尘（80，1050 半径 12 秒、-20% 移速/25 伤害、残留 8 秒、CD30）；米拉娜/帕吉各补阿托斯之杖（2250，+15 智/+275 生命，1100 距离/1900 弹速，定身 2 秒并提供真视，CD18，真视穿减益免疫、定身不穿）。10 条 `coach_note` 补 70% 减疗与瓮的充能/驱散边界、真眼不给地面视野与反眼距离、粉不显形守卫、2 秒定身与月神之箭/肉钩的配合和 BKB 边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.37。

第308轮：质量审查继续情境覆盖，检查反物理爆发/反召唤/反推进/反幻象的剩余缺口。斧王/潮汐猎人/末日使者/沙王各补赤红甲（3725，+250 生命/+9 回血/+5 甲；被动 60% 格挡 75/50，主动 Guard 7 秒给 1200 内友军与建筑 100% 格挡每次普攻，近战 70+施法者最大生命 2%、远程 45+2%，CD40/蓝75，可驱散、同单位 39 秒锁，不挡 creep-hero）；兽王/剧毒术士/光之守卫/寒冬飞龙各补希瓦的守护（4500，+17 甲/+60 范围，1200 光环敌人 -40 攻速、穿减益免疫，主动 840/叠加后约 900 半径 225 魔法/-30% 移速 4 秒/CD27）；复仇之魂/百戏大王各补幽魂权杖（1500，+5 全属性，4 秒物理免疫/不可被攻击/自身缴械/魔法易伤 +30%/CD22，减益免疫时失效）。10 条 `coach_note` 补格挡上限与 39 秒锁、减攻速光环、虚无易伤与 creep-hero 边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.36。
第307轮：质量审查继续情境覆盖，检查反控制/反魔法爆发/反治疗/反闪避与团队续航的剩余缺口。戴泽/撼地者各补洞察烟斗（3725，自身 +20% 魔抗/+14 回血，1200 光环友军 +8% 魔抗，主动 425 魔法屏障 8 秒/CD50）；树精卫士/陈各补圣洁吊坠（2250，被动 +10% 治疗输出，主动 +15% 受治疗与 17 血 15 蓝每充能，最多 25/CD13）；全能骑士补卫士胫甲（4350，Mend 325 血+200 蓝/CD45，基础驱散只清自己）；暗影恶魔/巫医各补灵魂之瓮（2725，850 距离/8 秒 4% 当前生命+25、-70% 治疗与回复/CD10/2 充能）；斯拉达/暗夜魔王各补金箍棒（5000，+55 攻/+50 攻速/80% 穿透+70 魔法，不是必中、不给真视）；祸乱之源补黑皇杖（4050，9→8→7 秒减益免疫+60% 额外魔抗，保魔爪引导但贵）。10 条 `coach_note` 补屏障/治疗锁、减疗、穿透、引导与 BKB 边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.35。

第306轮：质量审查继续情境覆盖，检查反强驱散/反隐身/反高甲/高地攻坚答案。美杜莎/恐怖利刃各补血棘（6250，900 距离/沉默 5 秒/结束按目标期间实际伤害 60% 追加魔法/攻击 +50 或 20/必中，无暴击、非强驱散）；水晶室女/巫医各补哨兵守卫（50，1050 真视 420 秒/无地面视野/不破烟雾），暗影萨满补显影之尘（80，1050 半径 12 秒/-20% 移速/残留 8 秒/CD30）；卓尔游侠/主宰/编织者各补黯灭（3500/+55/普攻 -6 甲 7 秒/对建筑有效）；玛尔斯补陨星锤（2750，2 秒引导+0.5 秒落地/400 半径 150+0.75 秒晕/建筑 75%，RP 2.5~3.5 秒接引导），巨魔战将补强袭（5125，自身合计 +15 甲/+60 攻速/光环 ±5 甲/+30 攻速）。10 条 `coach_note` 补沉默/驱散层级、真视与烟雾、减甲结算、引导打断与攻速护甲边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.34。

第305轮：质量审查继续情境覆盖，检查团队续航/反治疗/反闪避/推进阵容答案。艾欧补圣洁吊坠（2250，+7 全属性/被动 +10% 治疗输出/主动 +15% 受治疗与 17 血 15 蓝每充能，最多 25/CD13）；术士补卫士胫甲（4350，1200 光环 +2.5 回血/+1.5 回蓝，Mend 325 血+200 蓝/CD45，驱散只清自己）；天涯墨客/钢背兽补灵魂之瓮（2725，850 距离/8 秒 4% 当前生命+25、-70% 治疗与回复/CD10/2 充能）；敌法师/幽鬼/冥界亚龙补金箍棒（5000，+55 攻/+50 攻速/80% 穿透+70 魔法，不是必中、不给真视）；谜团补强袭（5125，光环给友军/建筑 +5 甲/+30 攻速、削敌 5 甲）；杰奇洛补陨星锤（2750，尤尔 2.5 秒接 2 秒引导+0.5 秒落地，400 半径 150+0.75 秒晕、建筑 75%）；维萨吉补弗拉基米尔祭品（2200，1200 光环 +20% 吸血/+18% 攻击/+1 甲/+1 回蓝，非英雄吸血 12%）。10 条 `coach_note` 补治疗放大、减治疗、穿透与建筑结算边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.33。

第304轮：质量审查继续情境覆盖，检查核心缺反控制/反魔法爆发/反建筑答案的位置。沉默术士/术士各补 1 件黑皇杖（4050，7~9 秒减益免疫+60% 额外魔抗，保全领域静默/剧变引导）；祸乱之源补 1 件林肯法球（4800，14 秒格挡一次单体指向，可转给核心）；杰奇洛/干扰者各补 1 件洞察烟斗（3725，自身 +20% 魔抗、光环 +8%、主动 425 屏障 8 秒/CD50）；石鳞剑士补 1 件法师克星（3100，+18% 魔抗，3 秒 -40% 技能伤害/40 物理每秒）；先知/育母蜘蛛各补 1 件强袭（5125，自身合计 +15 甲/+60 攻速，光环给友军/建筑 +5 甲/+30 攻速并削敌 5 甲）；死亡先知补 1 件黯灭（3500/+55 攻击/普攻 -6 甲 7 秒，放大恶灵物理伤害）；帕格纳补 1 件陨星锤（2750，2 秒引导/400 范围 150+0.75 秒晕，建筑 75%）。10 条 `coach_note` 补屏障、格挡、减甲与引导边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.32。

第303轮：质量审查继续情境覆盖，检查核心缺物理爆发/反高甲/反幻象答案的位置。卓尔游侠/矮人直升机各补 1 件雷神之锤（25% 链电 180 魔法/650 半径/12 跳，反幻象与召唤）；露娜/恐怖利刃各补 1 件强袭（5125，自身合计 +15 甲/+60 攻速，光环给友军/建筑 +5 甲/+30 攻速并削敌 5 甲）；巨魔战将/血魔/龙骑士各补 1 件代达罗斯（5200/+88 攻击/30% 概率 225% 总伤害，物理爆发）；变体精灵/力丸各补 1 件黯灭（3500/+55 攻击/普攻 -6 甲 7 秒）；钢背兽补 1 件希瓦的守护（4500/+17 甲/1200 光环 -40 攻速/主动 225 魔法与 30% 减速）。10 条 `coach_note` 补减甲、暴击与攻速光环边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.31。

第302轮：质量审查继续情境覆盖，检查核心缺反召唤/反推进/反治疗答案的位置。编织者/克林克兹/斯拉克/冥界亚龙/殁境神蚀者各补 1 件雷神之锤（25% 链电 180 魔法/650 半径/12 跳，清召唤与幻象）；美杜莎/帕格纳各补 1 件希瓦的守护（4500/+17 甲/1200 光环 -40 攻速/主动 225 魔法与 30% 减速，防物理强拆）；冥魂大帝/熊战士/噬魂鬼各补 1 件斯嘉蒂之眼（普攻触发 3 秒 50% 治疗与生命回复削减，反高回复）。10 条 `coach_note` 补清场、减攻速与治疗削减边界，核心/前期未改；装备库未新增，items 仍 99；审计 0 error / 0 warning / 1 info，页面 0.9.30。

第301轮：质量审查继续情境覆盖，检查核心缺反高回复/反强驱散/反隐身答案的位置。编织者/克林克兹/圣堂刺客/巨魔战将各补 1 件斯嘉蒂之眼（普攻触发 50% 治疗与生命回复削减，反炼金/钢背/哈斯卡/瘟疫法师）；主宰/露娜/斯温各补 1 件血棘（5 秒沉默封亚巴顿/军团/斯拉克/神谕的解场，沉默只封技能、可被 BKB/吹风/莲花解）；幽鬼/龙骑士/钢背兽各补 1 件真视宝石（900 半径内、己方有视野的隐身单位显形，死亡掉落）。装备库补碎颅锤 2875（+30 攻/+10 力、近战 25%/远程 10% 重击 1.2 秒/100 额外物理/2.3 秒内置 CD）、真视宝石 900、显影之尘 80（1050 半径/12 秒/-20% 移速/25 伤害/残留 8 秒/CD30），items 96→99；10 条 `coach_note` 补减疗、沉默窗口、真视范围与掉落边界，核心/前期未改；审计 0 error / 0 warning / 1 info，页面 0.9.29。

第300轮：质量审查继续情境覆盖，检查核心与辅助缺反沉默/反闪避答案的位置。巫妖/神谕者/术士/祸乱之源/天涯墨客各补 1 件反沉默情境位（莲花或尤尔：莲花基础驱散+5 秒回声反弹但不解眩晕/妖术，尤尔自吹基础驱散但只可吹自己/敌人/己方幻象）；矮人直升机/齐天大圣/力丸/混沌骑士/血魔各补 1 件金箍棒（80% 穿透闪避，不是必中、不给真视，幻象不继承被动，BKB 只压 70 附伤不关穿透）。10 条 `coach_note` 同步补边界，核心/前期未改，items 仍 96；审计 0 error / 0 warning / 1 info，页面 0.9.28。

第299轮：质量审查转向情境覆盖，给 10 位英雄各补 1 件针对性情境装备：宙斯尤尔、痛苦女王羊刀、斯拉克银影、风暴之灵血精石、熊战士撒旦、冥魂大帝银影、凤凰微光、帕克BKB、修补匠幽魂、噬魂鬼鱼叉；同步补自解/破坏/续航/物理免疫/点控/先手边界，核心/前期未改，items 仍 96；审计 0 error / 0 warning / 1 info，页面 0.9.27。

第298轮：质量审查继续精修 10 条最短英雄出装说明。精修狙击手/莱恩/斯温/影魔/远古冰魄/裂魂人/卓尔游侠/巨魔战将/混沌骑士/殁境神蚀者，长度 114~125 → 214~259 字；核心/情境装备不变，`reviewed_at` 更新为 2026-12-09。补足重点：榴霰弹 11 跳/10 秒、爆头 40% 且近身击退更远、瞄准主动自身减速 65% 且视野变锥形；裂地尖刺 140 宽/眩晕 1.3~2.2 秒、死亡之指 0.25 秒延迟可躲且击杀 +20、施放后 20 秒近战 25% 分裂；神之力量 +110~190% 攻击非魔免；三级影压各 6 秒连中、魂之挽歌 1.67 秒延迟且死亡自动释放但不带控制；寒霜之足 725~800 脱离、冰爆半径 300~1000 与 12~14% 斩杀；暗影冲刺 +275~425 移速并共享视野、巨力重击不与碎颅锤叠加；数箭齐发 3 波 ×4 箭且基础箭伤穿减益免疫；战斗专注不因伤害阵亡但斧王淘汰之刃仍能斩杀；混沌之军 3 幻象/350% 承伤/0.5 秒无敌；奥术天球按剩余魔法 9~12% 纯粹、神智之蚀魔法差 ×0.35。审计 0 error / 0 warning / 1 info，页面 0.9.26。

第296轮：质量审查继续精修 10 条最短英雄出装说明。精修潮汐猎人/编织者/食人魔魔法师/巫医/灰烬之灵/噬魂鬼/幻影长矛手/娜迦海妖/暗影萨满/军团指挥官，长度 96~108 → 195~210 字；核心/情境装备不变，`reviewed_at` 更新为 2026-12-09。补足重点：毁灭 1250 范围/2~2.4 秒眩晕、海妖外壳只挡物理且累计伤害触发强驱散、缩地 4 秒/550 移速、时光倒流 5 秒强驱散、多重施法每 16 力量 +1%、死亡守卫 0.22 秒一击、无影拳 80% 物品威力、盛宴按目标最大生命 1.45~3.25%、并列 600% 承伤、镜像 350% 承伤、群蛇守卫 10 个/45 秒/2 格血、决斗 4~5 秒且胜者 +10~30 攻击。修正 4 处旧口径：潮汐外壳不是魔抗、食人魔神杖是降低火焰爆轰 CD 与加快施法而非变多目标、巫医 BKB 不防眩晕打断引导、军团神杖为决斗获胜自动触发强攻而非延长决斗。审计 0 error / 0 warning / 1 info，页面 0.9.24。

第287轮：英雄专属出装复核从 65 位扩到 75 位。按当前公开对局选取率优先，复核莉娜/戴泽/森海飞霞/工程师/钢背兽/剧毒术士/冥界亚龙/米拉娜/天涯墨客/暗夜魔王 10 套：莉娜用慧夜对剑+神杖腾焰斗篷，戴泽圣洁吊坠进核心，森海飞霞与米拉娜精之灵器进核心，钢背兽魔晶毛团进核心，工程师圣化护服进核心；冥界亚龙保留长戟+原力双位移，剧毒术士补神杖/魔晶机制边界，暗夜魔王魔晶虚空范围进情境。新增护腕（505）、怨灵系带（505）、圣洁吊坠（2250）、精之灵器（1775）、圣化护服（2600）、慧夜对剑（4000），items 81→87；剩余 52 套仍标 `generated`，不把公开样本排序冒充版本最优。

第279轮：出装模板从 11 套继续扩到 16 套。新增 1 号位普攻刷钱核、2 号位爆发法核、3 号位召唤光环推进、4 号位团队爆发游走、5 号位视野光环辅助；每套含 variant/applies_to_tags/core_items/situational/coach_note/source，source 引用 rules/inference，标签均能在对应位置找到满足全部标签的英雄。页面按「位置 + 全部标签」自动匹配，未编造版本胜率，未新增未核实数值；当前 16/20，下一轮补 1 号位法术核、3 号位纯肉盾、4 号位游走、5 号位团队。审计 0 error / 0 warning / 1 info，静态站 2.82 MiB。

第278轮：出装模板从 5 套位置骨架扩展到 11 套。新增 6 套位置×英雄原型：1 号位幻象消耗核/召唤推进核、2 号位机动法系节奏核、3 号位先手肉盾、4 号位游走先手、5 号位治疗保人；原 5 套补 variant/applies_to_tags/source。英雄页按「位置 + 全部标签」优先匹配原型，未匹配回退位置骨架；审计器新增模板字段、装备引用、标签与 rules/inference 来源断言。当前 11/20，下一轮继续补普攻/刷钱、爆发/法核、推进、团队、视野分支；审计 0 error / 0 warning / 1 info，静态站 2.81 MiB。

第277轮：英雄页去重与中英双语。去掉页头重复的 coach_note 与「定位」行，技能组只保留有官方中文名与描述的玩家可见条目，隐藏 Invoker/Rubick 等英雄的空槽与子技能；127 英雄回填 731 条技能中文名、730 条中文描述、2582 个属性中文标签，1016 条天赋全部中文化，并清理 295 条描述占位符与 285 处 HTML 标签。页面新增「中文 / 中英」切换，中文模式隐藏英文名称与原文，中英模式并列显示。出装模板仍为 5 套位置通用骨架，已在 backlog 登记 build-template-depth，目标扩展到 20 套（位置×英雄原型）。审计 0 error / 0 warning / 1 info，静态站 2.80 MiB。

第276轮继续 quality-audit：将先知/混沌骑士/熊战士/小小/玛西/狼人/克林克兹/血魔/编织者/不朽尸王 10 位英雄 strengths/weaknesses 中残留的完整英文技能名统一为官方中文名（发芽/自然之怒/实相裂隙/混沌一击/激怒/长大/山崩/护卫术/怒拳破/嗥叫/死亡契约/割裂/血怒/时光倒流/噬魂），并修正先知 0 甲为总甲 2.3；各保持 4 条，英雄数仍 127，coach_note 与 ability_base 未改，审计 0 error / 0 warning / 1 info。

第275轮继续 quality-audit：将发条技师/暗影萨满/天穹守望者/戴泽/殁境神蚀者/撼地者/石鳞剑士/原始兽/杰奇洛/卓尔游侠 10 位英雄 strengths/weaknesses 中残留的完整英文技能名统一为官方中文名（发射钩爪/群蛇守卫/风暴双雄/薄葬/星体禁锢/回音击/地雷滚滚/捶/烈焰焚身/射手天赋等），同步修正暗影萨满总甲 4.7、杰奇洛总甲 3.5 两处与 coach_note 冲突的旧值；各保持 4 条，英雄数仍 127，coach_note 与 ability_base 未改，审计 0 error / 0 warning / 1 info。

第274轮继续 quality-audit：按官方 7.42a datafeed 复核 8 条仍混排完整英文技能名的说明（虚无之灵/修补匠/天涯墨客/冥界亚龙/陈/寒冬飞龙/酒仙/邪影芳灵），统一为官方中文技能名并补三围/攻击/攻击间隔/总甲，清理修补匠已不在官方技能列表的 Keen Conveyance 旧句，8 组 strengths/weaknesses 同步中文化；8 条长度 400~420，均保留 4 条 strengths/weaknesses；清理 patch_overrides 重复字段 juggernaut_omni_slash.cast_point = 0.3（866→865，唯一 865），审计 0 error / 0 warning / 1 info。

第273轮继续 quality-audit：按官方 7.42a datafeed 复核 400 字档剩余 10 条混排英文技能名的说明（暗影萨满/血魔/先知/不朽尸王/石鳞剑士/原始兽/龙骑士/杰奇洛/沉默术士/发条技师），统一为官方中文技能名并补三围/攻击/攻击间隔/总甲，合并血魔血祭重复前摇、不朽尸王腐朽重复施法、发条钩爪重复表述；10 条长度 400~420，均保留 4 条 strengths/weaknesses；新增 10 个基础字段（patch_overrides 856→866），审计 0 error / 0 warning / 1 info。

第272轮继续 quality-audit：先复读第271轮 400~413 字的 10 条说明，未发现新的机制歧义；再抽检 400 字档中英文技能名混排的 10 条（编织者/卓尔游侠/混沌骑士/克林克兹/天穹守望者/狼人/蝙蝠骑士/殁境神蚀者/小小/撼地者），统一为官方中文技能名并补三围/攻击/攻击间隔，合并混沌骑士重复的 0.5 秒无敌表述、蝙蝠骑士重复的燃油/烈焰破击/燃烧枷锁数值。10 条长度 400~416，均保留 4 条 strengths/weaknesses；新增 10 个基础字段（patch_overrides 846→856），审计 0 error / 0 warning / 1 info。

第271轮继续 quality-audit：对第270轮压缩较紧的 10 条说明做抽样复核，修正鱼人碎击攻速为固定减幅、巫蛊咒术补充百分比、移形换位护盾只给自身/友方、噬魂鬼撕裂伤口 8 段减速、斧王永久叠甲层值、食人魔烈火护盾 25 秒、昆卡幽灵船 1000 施法；补残阴牵引 1~1.6 秒、风行者推树宽、不朽尸王可打掉次数。10 条长度 400~413，均保留 4 条 strengths/weaknesses；新增 10 个基础字段（patch_overrides 836→846），审计 0 error / 0 warning / 1 info。

第270轮继续 quality-audit：将虚无之灵/斯拉达/巫医/复仇之魂/风行者/不朽尸王 6 条 399 字与噬魂鬼/斧王/食人魔魔法师/昆卡 4 条 401~402 字 coach_note 统一压/扩至 400 字，各保留 4 条 strengths/weaknesses；补异化伤害 105/185/265/345、鱼人碎击 0.25 秒前摇、巫蛊咒术 3 跳/4 秒、恐怖波动 2000 波速、强力击推树宽 50、腐朽对小兵双倍、撕裂伤口 0.2 前摇、狂战士之吼 0.3 前摇、火焰爆轰 0.45 前摇、洪流 1300 施法；新增 10 个基础层字段（patch_overrides 826→836）；技能数 790、英雄数 127。

第269轮继续 quality-audit：按官方 7.42a datafeed 将暗夜魔王/司夜刺客/石鳞剑士/凤凰/痛苦女王/拉比克/影魔/暗影萨满/沉默术士/天怒法师 10 条 399 字 coach_note 扩至 400 字，各保留 4 条 strengths/weaknesses；补伤残恐惧 0.1 秒一跳、神智爆裂 800 施法、虚张声势 0.15 前摇、烈日炙烤 1200 施法、痛苦尖叫瞬发、弱化能流 0.25 秒跳、灵魂盛宴瞬发、枷锁 0.3 前摇、遗言 900 施法、震荡光弹瞬发；新增 10 个基础层字段（patch_overrides 816→826）；技能数 790、英雄数 127。

第268轮继续 quality-audit：按官方 7.42a datafeed 将远古冰魄/天穹守望者/祸乱之源/蝙蝠骑士/戴泽/死亡先知/矮人直升机/独行德鲁伊/狼人/瘟疫法师 10 条 399 字 coach_note 扩至 400 字，各保留 4 条 strengths/weaknesses；补冰涡 200~260 视野、闪光幽魂 0.3 秒前摇、蚀脑 0.2 前摇、火焰飞行 0.5 秒一跳、虚无投影 0.2 前摇、恶灵 0.25 秒/个、高射 800 弹速、熊灵 0.5 秒前摇、嚎叫 0.3 前摇、死亡搜寻 0.2 前摇；新增 10 个基础层字段（patch_overrides 806→816），含魔爪 0.5 秒一跳与竭心神杖 45%；技能数 790、英雄数 127。

第267轮继续 quality-audit：按官方 7.42a datafeed 将灰烬之灵/莱恩 2 条 398 字与幽鬼/美杜莎/恐怖利刃/露娜/影魔/虚无之灵/斯拉达/末日使者 8 条 399 字 coach_note 扩至 399~400 字，各保留 4 条 strengths/weaknesses；补炎阳索 0.5 秒一跳、抽蓝空蓝再 +15%、影径 175 宽、石化自身+50%移速、倒影物品效能 25%、月蚀 0.5 前摇、魂波 125~300 宽、残阴 900 弹速、水迹 100 宽、焦土瞬发等边界；新增 10 个基础层字段（patch_overrides 796→806）；技能数 790、英雄数 127。

第266轮继续 quality-audit：按官方 7.42a datafeed 将主宰/斯拉克/痛苦女王/暗夜魔王/拉比克/树精卫士/力丸/殁境神蚀者/小小/凤凰 10 条 398 字 coach_note 扩至 399~400 字，各保留 4 条 strengths/weaknesses；补无敌斩攻速 1.4 倍、能量转移持续 10 秒、尖叫 900 弹速、虚空 525 施法、窃法 1500 弹速、活体护甲 0.3 前摇、绝杀每击随机 2 目标、法球施法 450、投掷滞空 1.1 秒、精灵持续 20 秒等边界；新增 10 个基础层字段（patch_overrides 786→796）；技能数 790、英雄数 127。

第265轮继续 quality-audit：按官方 7.42a datafeed 将娜迦海妖/斯温/风暴之灵/巨牙海民/先知/祸乱之源/钢背兽/发条技师/卓尔游侠/撼地者 10 条 397~398 字 coach_note 扩至 399~400 字，各保留 4 条 strengths/weaknesses；补镜像 0.4/风暴之拳 0.2/球状闪电 0.3/酒友 0.1/传送 3 秒/魔爪 0.2/毛团 0.1/钩爪 0.3/狂风 0.25/强化图腾 0.5 前摇，补自动刺针 0.1 秒间隔、超速火箭 +35%、射手天赋 300 失效距离、回音搜索 700 等边界；新增 10 个基础层字段（patch_overrides 776→786）；技能数 790、英雄数 127。

第264轮继续 quality-audit：按官方 7.42a datafeed 将巫医 395 字、血魔/戴泽/末日使者/司夜刺客/石鳞剑士/天怒法师 396 字、混沌骑士/露娜/米拉娜 397 字共 10 条 coach_note 扩至 399~400 字，各保留 4 条 strengths/weaknesses；补麻痹药剂 0.1 秒弹跳间隔、死亡守卫 0.22 秒攻击间隔、焦渴离场 4 秒、食血动物击杀回 30、剧毒之触末端 600~900、薄葬/吞噬 0.3 秒前摇、等级？痛苦 10% 转化、穿刺/钻地/地雷滚滚前摇、混沌之军 0.5 秒无敌、环月轨道 225、月神之箭最大眩晕距离 1500、月之暗面/跳跃 0.5/0 秒前摇等边界；新增 17 个基础层字段（patch_overrides 759→776）；修正司夜刺客「神杖钻地」为「钻地」；技能数 790、英雄数 127。

第263轮继续 quality-audit：按官方 7.42a datafeed 将亚巴顿/半人马战行者/克林克兹/工程师/熊战士/虚无之灵 394 字、矮人直升机/拉席克/沙王/沉默术士 395 字共 10 条 coach_note 扩至 399~400 字，各保留 4 条 strengths/weaknesses；补魔霭诅咒 0.5 秒一跳、马到成功断距 600、死亡契约 0.2 前摇/700 施法、感应地雷 0 前摇/450 施法、震撼大地 0 前摇、异化 275 伤害半径、召唤飞弹 0.3 前摇/1000 施法、撕裂大地 0.7 前摇/650 施法、腐尸毒 2.5%、全领域静默 0.3 前摇、掘地 0.52 秒动画/2000 弹速等边界；新增 15 个基础层字段（patch_overrides 744→759），技能数 790、英雄数 127。

第262轮继续 quality-audit：按官方 7.42a datafeed 将幽鬼/复仇之魂 392 字，钢背兽/杰奇洛/军团指挥官/原始兽/帕吉/雷泽/编织者/冥魂大帝 393 字共 10 条 coach_note 扩至 397~400 字，各保留 4 条 strengths/weaknesses；补幽鬼之刃 0.3 前摇、魔法箭 0.3 前摇、刺针扫射 0 前摇、烈焰焚身 0.4 前摇、决斗 0.3 秒/强攻 0.2 秒前摇、砸 0.25 前摇、肢解 0.3 前摇、静电连接 0.3 前摇、虫群 0.3 前摇、冥火爆击 0.35 前摇等边界；新增 26 个基础层字段（patch_overrides 718→744），技能数 790、英雄数 127。

第261轮继续 quality-audit：按官方 7.42a datafeed 将莱恩/露娜/凤凰/拉比克/影魔/天穹守望者/祸乱之源/蝙蝠骑士/赏金猎人/独行德鲁伊 10 条 390~392 字 coach_note 扩至 397~400 字，各保留 4 条 strengths/weaknesses；补妖术/抽蓝/死亡之指前摇，月光 0.4 前摇/800 施法/月蚀 0.5 前摇，凤凰冲击 0.2 前摇，隔空取物 0.1 前摇，影压 0.55 前摇，乱流 0.3 前摇，噩梦睡 3~6 秒，烈焰破击 0.2 前摇，飞镖 1000 弹速，缠绕 350 半径等边界；新增 38 个基础层字段（patch_overrides 680→718），技能数 790、英雄数 127。

第260轮继续 quality-audit：按官方 7.42a datafeed 将痛苦女王/小小/巨牙海民/混沌骑士/末日使者/灰烬之灵/沙王/虚无之灵/发条技师/杰奇洛 10 条 387~390 字 coach_note 扩至 393~398 字，各保留 4 条 strengths/weaknesses；补 38 个基础层字段（暗影突袭/闪烁/超声前摇，山崩半径/投掷/抓树/长大，雪球/海象神拳，混乱之箭/实相/混沌之军，焦土/阎刃，炎阳索/无影拳/激活残焰，沙尘暴渐隐/尾螫，残阴/异化/太虚，齿轮/火箭/钩爪，双喷/烈焰焚身），patch_overrides 642→680；修正小小投掷减益免疫、沙王沙尘暴渐隐、发条齿轮 2 次攻击 3 处旧口径。 第259轮继续 quality-audit：按官方 7.42a datafeed 将全能骑士/幻影长矛手 385、育母蜘蛛/瘟疫法师/暗夜魔王/雷泽/力丸/编织者 386、马格纳斯/玛尔斯 387 共 10 条 coach_note 扩至 393~400 字，各保留 4 条 strengths/weaknesses；补洗礼/驱逐/守护天使前摇、灵魂之矛 0.3 前摇/1000 弹速、孵化蜘蛛 0.2 前摇/1200 弹速、死神镰刀先眩晕后结算/0.45 前摇、魔晶虚空 400 半径、风暴之眼神杖双目标、背刺 +10% 物品效能/105°、虫群 750 弹速、坚固核心 24% 减速抗、无畏 +50 生命恢复/护盾近身 100 内改向；修正纯洁之锤「基础攻击转纯粹」、死神镰刀结算顺序与玛尔斯无畏百分比 3 处旧口径；基础层补 38 个字段（patch_overrides 604→642），技能数 790、英雄数 127。

第258轮继续 quality-audit：按官方 7.42a datafeed 将米拉娜/炼金术士/半人马战行者/破晓辰星/暗影萨满/风行者/敌法师/玛西/戴泽/莉娜 10 条 382~385 字 coach_note 扩至 393~400 字，各保留 4 条 strengths/weaknesses；补神杖星落 500/75%、酸雾 900/0.1、双刃剑 175/0.25/220、马到成功 6 秒/0.5 秒升空/+200、熠熠生辉自身 35~50%/友军 50%、暗影萨满 600/550/450/650 施法、束缚击 800/575/1650、敌法闪烁 200/神杖 5 秒、玛西护卫术友军 75%、薄葬淘汰例外/虚无 12 秒、莉娜光击 700/0.45 与慢热技能触发；马到成功 8 秒旧句修正为 6 秒，莉娜普攻触发修正为技能；基础层补 69 个字段（patch_overrides 535→604），技能数 790、英雄数 127。

第257轮继续 quality-audit：按官方 7.42a datafeed 将斯拉克/巨魔战将/撼地者/幻影刺客/恐怖利刃/军团指挥官/巫医/熊战士/不朽尸王/主宰 10 条 380~382 字 coach_note 扩至 393~400 字，各保留 4 条 strengths/weaknesses；补深海护罩 400/225/2 秒、战斗专注 525 施法/900 作用、沟壑 1600 施法/225 宽、短匕 1200 弹速/0.3 前摇、倒影 700 施法/0.3 前摇、决斗 0.3 前摇、麻痹药剂 1200 弹速、超强力量 0.3 前摇、腐朽 650 施法/0.3 前摇、治疗守卫 2~5% 最大生命/无敌斩 0.3 前摇；基础层补 53 个字段（patch_overrides 482→535），技能数 790，英雄数 127。

第256轮继续 quality-audit：按官方 7.42a datafeed 将上古巨神/卓尔游侠/司夜刺客/帕克/美杜莎/殁境神蚀者/帕吉/亚巴顿/血魔/死亡先知 10 条 371~380 字 coach_note 扩至 393~400 字，各保留 4 条 strengths/weaknesses；补游魂 1200 施法/275 半径、自然秩序护甲削本体/魔抗削游魂、回音 500 施法/0.4 秒前摇+1.3 秒引导、裂地 315 宽/1100 速度/500 宽视野、狂风 900 施法/击退 450、数箭 475 额外射程/90 宽、穿刺 750 施法/140 宽/1600 弹速、复仇 300/400/500 与 +75 射程/70% 攻击动画、幻象法球 750 弹速/450 视野、梦境 750 施法、分裂箭 +150 射程、异蛇 0.25 秒一跳/800 弹速、罗网 625 施法/150+50 半径、星体 650 施法、神智 700 施法/0.25 前摇、肉钩 175 射程/0.3 前摇、缠绕 625 施法/1300 弹速、盾 550 施法/0.3 前摇、魔霭自身 22.5~45 攻速、血祭 1500 施法/2.6+0.3 秒、割裂 800 施法/0.4 前摇、沉默 900 施法/17~11 秒 CD、吸魂 500 施法/0.1 前摇、地穴 1100 弹速、恶灵 62~74；修正司夜复仇 300/380/460→300/400/500；基础层补 48 个字段（patch_overrides 434→482），技能数 790，英雄数 127。

第255轮继续 quality-audit：按官方 7.42a datafeed 将树精卫士/赏金猎人/灰烬之灵/巨牙海民/克林克兹/幽鬼/炼金术士/玛尔斯/沉默术士/祸乱之源 10 条 365~371 字 coach_note 扩至 383~398 字，各保留 4 条 strengths/weaknesses；补自然蔽护近树 +10% 移速/2.75 秒无伤树行/主动隐身、职业猎人经济前三目标额外 +20% 击杀/助攻金、无影拳 650 施法/0.25 秒攻击间隔、寒冰碎片 0.1 秒前摇/1200 弹速、骨隐步 0.6 秒渐隐/骷髅弓手对建筑 -75%、如影随形 1000 施法/幻象输出 35~50%、狂暴药剂弱驱散/800 施法、战神迅矛 1400 弹速/125 宽、奥术诅咒 850 施法/350 半径/0.3 秒前摇、噩梦 110 移速/550~700 施法；基础层补 16 个字段（patch_overrides 434），技能数 790，英雄数 127。

第254轮继续 quality-audit：按官方 7.42a datafeed 将死亡先知/主宰/莱恩/发条技师/末日使者/杰奇洛/天怒法师/冥魂大帝/天穹守望者/狼人 10 条 357~365 字 coach_note 扩至 380~400 字，各保留 4 条 strengths/weaknesses；补沉默 1750 弹速、吸魂 1~4 充能/500 施法、恶灵 525 速度、治疗守卫 325 移速/350 施法、无敌斩 450 施法、裂地 650 施法/2800 弹速、妖术 575~650、抽蓝 5.1 秒/断距 1100、死亡之指 900/0.25 秒、齿轮烧蓝 50% 转伤、火箭 250 弹道视野/6 秒、钩爪 2000~3000/4000~6000 弹速、喷气背包转向 75/高度 250、吞噬 300/末日前摇 0.5、等级？痛苦 +66%、冰封路径 1100/0.65 前摇、烈焰焚身 1400/0.5 间隔、鹰隼 325 视野、封印 700~850、冥火 1200 弹速/525 施法、乱流 625~850、闪光 2000、双雄 700、嚎叫 2000、撕咬 300、天生一对 0.2 秒；基础层补 48 个字段（patch_overrides 418），修正白骨护卫对英雄加伤 24%/28%/32%/36%→平伤 24/28/32/36，删除狼人 Pack Hunter「并显形」旧句；技能数 790，英雄数 127。

第253轮继续 quality-audit：按官方 7.42a datafeed 将痛苦女王/风暴之灵/斯拉克/敌法师/莉娜/沙王/瘟疫法师/幻影刺客/幻影长矛手/小小 10 条 346~355 字 coach_note 扩至 380~400 字，各保留 4 条 strengths/weaknesses；补暗影突袭/闪烁/尖叫/超声施法距离与反噬 25%、涡流拴链 1200、超负荷 300 半径、球闪 400 视野、敌法师闪烁 875~1100/法力虚空 600 施法、莉娜光击阵 0.5 秒延迟/炽魂 7 层/腾焰 8 秒、沙王掘地 150 宽/沙尘暴 16~28 秒、瘟疫死亡脉冲 400 弹速/镰刀 600 施法、幻影刺客短匕 700~1150 施法/突袭充能 21~12、幻影长矛手长矛 600~750/神行 575 施法、小小投掷 300 抓取/山崩 600 施法与 0.3 秒单跳眩晕；基础层补 23 个字段（patch_overrides 369），技能数仍 790；英雄数仍 127，定位与基础属性未改。 第252轮继续 quality-audit：按官方 7.42a datafeed 将龙骑士/娜迦海妖/蝙蝠骑士/力丸/编织者/半人马战行者/玛西/复仇之魂/亚巴顿/石鳞剑士 10 条 335~344 字 coach_note 扩至 380~400 字，各保留 4 条 strengths/weaknesses；补齐龙族血统 +2 回/+2 甲与龙形态 +50%、古龙 +350 施法距离、火焰气息 750 射程、神龙摆尾 50 半径；娜迦诱捕 500~575、镜像 0.5 秒无敌/弱驱散、激流 6 次/300 半径；蝙蝠燃油转身减速 10~55%、烈焰破击 30~120 冲击+6~24% 减速/0.5 秒眩晕、枷锁 125~375/拖拽 300/断链 425；力丸烟幕魔晶 -5 甲/禁点选、神杖绝杀 +15% 移速/+1 秒/2 次/CD-10；编织者虫群 3/4/4/5 次打掉/100 半径、缩地 175 碰撞、神杖时光倒流救友军；半人马践踏蓄力缴械、反伤 1200 光环、双刃剑 220/175；玛西过肩摔可抓友军、回身踢 +25% 移速 4 秒、护卫术补盾 30%、怒拳破 +15% 移速；复仇魔法箭 650、恐怖波动 1400/325、换位 850~1100；亚巴顿凋零迷雾 5 秒/物品伤害不触发、无光之盾施法 550/神杖 75%、修正空血上限 35%；石鳞虚张声势 CD19~10/85~100、卷土重来 2.25 秒/75 蓝/CD40；基础层补 21 个字段（patch_overrides 346），修正娜迦鳗鱼皮 4%+0.1%×等级→5%、亚巴顿凋零 35%+1%×等级→35%；英雄数仍 127，定位与基础属性未改。

第251轮继续 quality-audit：按官方 7.42a datafeed 回填露娜/斯温/斯拉达/矮人直升机/雷泽/远古冰魄/神谕者/巨魔战将/独行德鲁伊/熊战士 10 条 330~334 字 coach_note（扩至 380~400 字），补齐月刃物品效能 40%、神杖月蚀间隔 0.3 秒、斯温战吼 700/8 秒与魔晶 350 物盾、斯拉达冲刺 2.5 秒/碎击 900/深海重击 3 次、直升机导弹 1500/3 次/飞弹 3 波 500 间隔、雷泽等离子 35~185/风暴涌动 20%/2.5 秒、冰魂冰涡 10~40 DPS/极寒之触 40~160/冰爆 200~400/300~1000 半径、神谕命运敕令 100% 魔抗/虚妄 400 半径、独行德鲁伊熊灵 1100 拴绳/20% 反噬/25% 魔抗、巨魔战斗专注 900 距离、熊战士 385/250/3~6 次/400% 攻速/8~20 秒重置；修正远古冰魄与独行德鲁伊官方中文名；基础层补 29 个字段；英雄数仍 127，定位与基础属性未改。

第250轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填全能骑士/变体精灵/米拉娜/米波/噬魂鬼/维萨吉/裂魂人/帕格纳/谜团/虚空假面 10 条 310~329 字 coach_note（扩至 382~449 字），补齐洗礼 90~300/260/魔晶 65%、纯洁之锤 30~90%/40% 回血、驱逐 +60% 魔抗、守护天使 700/4~5.5 秒/神杖全图、波浪形态 75~300/1250/200、变体打击 50~110+0.5~2.5 系数/1.4~2.6 秒、属性变换 4~16/秒、变形 24 秒/神杖 2 回响、群星 75~300/80%、月神箭 3000/5 秒/180、跳跃 +25~100 攻速/6~24%、月之暗面 18 秒/9~15%、地之束缚 220/2 秒、忽悠 400/50~140、洗劫 7~16/60%、掘地 4 秒/50%、地卜术 250/1/2%、分则能成 1~4 只/削减 50~80%/经验惩罚 10 秒、狂暴 3~6 秒/80% 魔抗、撕裂 7 秒/50→10%/20~50%、盛宴 1.45~3.25%/+1/+10、感染 600/150~400/神杖 4 秒、黄泉 12~30%/40~70、灵魂超度 20+70×/3~6 层、陵卫 4 层/8~20%/低于 40、静如古墓 20 秒、佣兽 450~750/25~75/石像 0.8~1.2 秒、冲刺 +275~425/1.3~2.2 秒、威吓 40~70% 状态抗性、重击 17%/143~162/24~36%、位面 900/50% 魔抗、神行 +8%、幽冥 150~350/击退双倍、爆轰 95~320/65%、衰老 +16~40% 法伤/45~60%、守卫 1400/50~110+1~1.6×/3~6 下、汲取 150~350/0.25 秒/魔晶 75%、湮灭 +1.5%/2 充能、憎恶 3 段 55~100/0.3~0.9 秒、恶魔召唤 3 只 180~240/15~51/6 次、午夜凋零 5~20+4~10%、事件视界 600/-5%、黑洞 420/90~180/神杖 1000/+4%、漫游 650~800/回溯 2 秒/神杖 325、膨胀 700/6~9 秒/9~12 层、锁定 12~24%/0.5 秒/0.4 延迟、结界 500/3.75~4.75 秒/神杖 1000、扭曲 40% 等关键数值与强弱窗口；各补 4 条 strengths/weaknesses；修正米波/维萨吉/裂魂人/谜团英文技能名与「守墓人斗篷/小谜团/魔免/免控」旧口径；基础层补 53 个字段；英雄数仍 127，定位与基础属性未改。

第249轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填朗戈/上古巨神/莉娜/死亡先知/熊战士/巨魔战将/钢背兽/炼金术士/恐怖利刃/痛苦女王 10 条 289~309 字 coach_note（扩至 330~422 字），补齐动人之舐 85~340/拉 235~325、蛙力 36~72×4~7 跳/0.1 秒眩晕、灵呱 25~40% 回响、两栖 4/5/6 层/800 半径、灵体游魂 +17~80/4~7%、自然秩序 40~100%、回音 2~4.4 秒、裂地 2.7 秒后 34~50%、龙破 65~245/1075、光击 1.2~2.4 秒、神灭 360~690、腾焰 40% 魔抗/30% 增伤、慢热 64%/4 秒、驱魂 10/18/26、地穴 100~325、沉默 3.5~5 秒、吸魂 25~100、震撼 80~260/385、超强 3~6 次/+400、怒意 12~36、激怒 80% 减伤、战斗姿态 BAT1.4、旋风 60~210、热忱 10 层、战斗专注 6.5 秒、刺针 25~85+30/层、鼻涕 -1~4+每层、后背 8~20/16~40%、毛团 1+2 层、贪婪 +2+2/上限 16、酸雾 25~40/-3~6、化合物 1.7~3.2、化学狂暴 BAT1.2~1.0、变身 450~600、惑幻 25~40%/250% 承伤、倒影 30~75%、魂断 35/30/25%、狂魔 +90/+60、暗影突袭 50~140+25~100、闪烁 12~6、尖叫 90~345、超声 325~585/350 击退等关键数值与强弱窗口；各补 4 条 strengths/weaknesses（朗戈补齐 4+4）；修正上古巨神官方中文名、莉娜腾焰斗篷、死亡先知/恐怖利刃官方技能名、钢背兽毛团；基础层补 49 个字段；英雄数仍 127，定位与基础属性未改。

第248轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填森海飞霞/斧王/斯拉克/冥魂大帝/幻影刺客/百戏大王/凯/力丸/魅惑魔女/幽鬼 10 条 86~289 字 coach_note（扩至 330~440 字），补齐爆栗 45~180/弹射 2~5、野地 90~360/眩晕 1.4~2 秒、密林 +20~32%/2 充能、一箭 550~1200、吼 315/2.1~3 秒、螺旋 7/6/5/4 次、淘汰 275~475、黑暗契约 75~300/强驱散、突袭 2.5~3.25 秒、影舞 4~4.5 秒、冥火 80~140、白骨 3~6 能量、重生 220/110/0、短匕 65~80+25~70%、飘忽 20~50%、恩赐 200~450%、驯兽 180~480、装箱 2~3.2 秒、聚光灯 3 束/45%、奇观轮 275~575、凯双形态 225/150、猛禽 4 段/100% 吸血、烟幕 4.5~6 秒/55~70%、闪烁 25~55、背刺 0.55 敏、推进 5~20%/1750、魅惑 30~60%、自然之助 4~16、幽鬼之刃 80~200、折射 9~18%、荒芜 23.5、鬼影 35~65%/200% 承伤等关键数值与强弱窗口；各补 4 条 strengths/weaknesses；森海飞霞官方中文名修正（兜帽客保留别名）；基础层补 22 个字段；英雄数仍 127，定位与基础属性未改。

第247轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填帕格纳/虚空假面/末日使者/剧毒术士/工程师/幻影长矛手/敌法师/育母蜘蛛/赏金猎人/树精卫士 10 条 57~80 字 coach_note（扩至 325~409 字），补齐幽冥爆轰 95~320/对建筑 65%、衰老虚无+减速 45~60%、幽冥守卫 1400/21~30 秒、生命汲取 150/250/350、时间漫游回溯 2 秒、时间膨胀 9~12/层、时间结界 3.75~4.75 秒、吞噬 35~140 金/魔晶 15% 范围+40% 法强、焦土 666/20~50、阎刃 0.5~4.25% 最大生命、末日 12~16 秒/神杖破坏 350 半径、瘴气 15 秒/每 3 秒、毒蛇撕咬 6 秒/0.5 秒、瘟疫守卫 50% 毒刺、恶性瘟疫 2~4%/秒、感应地雷 400~700/边缘 50%/3 充能、粘性炸弹 95~320、活性电击缴械 2.25~3 秒、爆破起飞 200~500、同归于尽 30% 最大魔法、灵魂之矛 100~280、神行百变 900/2 幻象、幻影冲锋 800 移速、并列 6/8/10、法力损毁 25~40/65%、法术反制 14~35% 魔抗、法力虚空 1:1、神杖 20% 最大蓝/6 秒、绝人之路 60% 蓝、织网 1200/3~9 张、孵化蜘蛛 220~420/4~6 只、麻痹之咬 30~60% 落空、极度饥渴 40~100% 吸血、蛛纱陷阱 3 秒缠绕、暗影步 20~35 秒、飞镖 100~310/100% 减速、忍术 15~36 金、追踪 25 秒/+6~14% 易伤/30~50% 金钱、自然卷握 35~80/秒、寄生种子 15~6 秒 CD/2 脉冲、活体护甲 60~120/12 秒、疯狂生长 3~5 秒/800 半径等关键数值与强弱窗口；各补 4 条 strengths/weaknesses；修正虚空「闪避」→「回溯」、末日「沉默」→「禁疗」、育母「隐身」→「穿地形」；基础层补 47 组字段；英雄数仍 127，定位与基础属性未改。

第246轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填莱恩/瘟疫法师/帕吉/巨牙海民/巫医/主宰/马格纳斯/天怒法师/兽王/美杜莎 10 条 55~57 字 coach_note（扩至 350~400 字），补齐裂地尖刺 140 宽/105~300/1.3~2.2 秒、妖术 575~650/2~3.2 秒、法力吸取 20/40/60/120、死亡之指 570/685/800、死亡脉冲 100~280/治疗 70~130、死神镰刀 0.7~0.9、肉钩 1300/1600 速度/100 宽、腐烂 30~120、肢解 0.3~0.7 力量、寒冰碎片 7 片/75~300、雪球 +40~115、巫毒疗法 0.33 秒/20~50、死亡守卫 60~120/50% 额外命中、剑刃风暴 85~175/+80% 魔抗、无敌斩 3~3.5 秒/425 半径、两极反转 430 半径/2.5~3.5 秒、授予力量 +16~40%、奥法鹰隼 +1.5 倍智力、神秘之耀 800~1450、野性之斧 175/450/4~7%、原始咆哮 3~4 秒、分裂箭 50~80%、魔法盾 98%/2 蓝、石化凝视 4.5~5.5 秒/35~55% 等关键数值与强弱窗口；各补 4 条 strengths/weaknesses；基础层补 28 组字段（裂地尖刺宽度/缓冲/速度、妖术减速、死亡搜寻投射/虚无/魔抗、肉钩速度/宽度/视野、肢解跳数/牵引、寒冰碎片片数/速度、麻痹药剂弹射/速度、剑刃风暴魔抗、震荡波宽度/减速、天怒神杖半径、兽王召唤物、美杜莎分裂箭/魔法盾/石化凝视等）；pudge 官方中文名改为帕吉；英雄数仍 127，定位与基础属性未改。

第245轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填艾欧/拉席克/食人魔魔法师/拉比克/斯温/黑暗贤者/伐木机/祈求者/光之守卫/军团指挥官 10 条 53~55 字 coach_note（扩至 330~450 字），补齐羁绊 55~115% 回复传导/过载 +35~110 攻速、撕裂大地 115~280、恶魔敕令 40 次纯粹、闪电风暴 5~11 跳、火焰爆轰 1.2 秒、多重施法 75%/30%/15%、隔空取物 0.95~1.7 秒、技能窃取 180~300 秒、神之力量 +110~190%、复制之墙 70~90%、活性护甲 0.4~0.7/层、锯齿飞轮 70~210、元素祈唤十技能、冲击波 185~500、查克拉 105~300、决斗 4~5 秒等关键数值与强弱窗口；各补 4 条 strengths/weaknesses；基础层同步补羁绊牵引/减速、撕裂大地伤害、风暴之拳伤害、真空吸附、奔腾 +550、复制之墙 CD80、活性护甲英雄攻击 4 层、未精通火焰爆轰公式、查克拉自身 +30%、锯齿飞轮断链/减速字段；英雄数仍 127，定位与基础属性未改。

第244轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填暗夜魔王/帕克/风暴之灵/宙斯/水晶室女/哈斯卡/巫妖/齐天大圣/圣堂刺客/潮汐猎人 10 条 51~52 字 coach_note（扩至 348~449 字），补齐虚空 80~320/夜晚 1.6~3.4 秒、伤残恐惧 4.5~6 秒沉默、黑暗飞升 30 秒黑夜、幻象法球 1950/梦境缠绕 375 半径、残影 3.5 秒/球状闪电 25+7.5%+10+0.65%、弧形闪电 1.6 秒/雷击 0.35 秒+600 真视/雷神之怒 275~575、冰霜新星 110~260/极寒领域 100 次冰爆、心炎 1.5~3 秒沉默/牺牲 32~44%、寒霜爆发 120~360/连环霜冻 10 跳、擎天一击 0.75~1.5 秒/如意棒法 4 层、折光 3~6 层/灵能陷阱 400 半径、毁灭 1250 半径/2~2.4 秒等关键数值与强弱窗口；统一官方技能名，同步各 4 条 strengths/weaknesses；基础层同步修正伤残恐惧误导蓝耗、梦境缠绕半径、球状闪电基础项、毁灭伤害、灵能陷阱字段；英雄数仍 127，定位与基础属性未改。

第243轮继续 quality-audit：按 `ability_base.json`（7.42a）与官方 datafeed 回填祸乱之源/昆卡/痛苦女王/暗影恶魔/孽主/术士/风行者/干扰者/大地之灵/灰烬之灵 10 条 50~51 字 coach_note，补齐虚弱 -55~70%/9 秒、蚀脑 90~300 纯粹、魔爪 4.75~5.75 秒、洪流 1.4 秒/320、幽灵船 2000 距离/1.2 秒、统帅朗姆酒 65%/18% 延迟、暗影突袭 50~140+25~100、痛苦尖叫 25% 反噬、崩裂禁锢 2.75 秒/2 幻象、散播 16~40%、火焰风暴 6 波、怨念深渊 12 秒、恶魔之扉 1500/3.5/3.25/3 秒、致命连接 15~24%、剧变 -55~100%、混乱之祭 1500~3000 地狱火、束缚击 1.75~3.25 秒、集中火力 -18%/75%、风雷之击 4 次/0.3 秒减速、静态风暴 200~350 DPS、巨石冲击 110~320、地磁之握沉默 2.3~3.5 秒、炎阳索 1.25~2.75 秒、烈火罩 70% 等关键数值与强弱窗口；统一官方中文技能名，同步各 4 条 strengths/weaknesses，英雄数仍 127，定位与基础属性未改。

第242轮继续 quality-audit：按 `ability_base.json`（7.42a）回填玛尔斯/变体精灵/娜迦海妖/全能骑士/神谕者/影魔/斯拉达/电炎绝手/狙击手/复仇之魂 10 条 49 字 coach_note，补齐战神迅矛 900~1200/1.3~2.2 秒、护身甲盾正面 40~70%、竞技场 550 半径 5.5 秒、变体打击 0.5~2.6 秒、变形 24 秒、镜像 3 个 26 秒/承伤 350%、诱捕 2.75~5 秒、海妖之歌 900~1400 半径 7 秒、洗礼 90~300、驱逐 5 秒减益免疫+60% 魔抗、守护天使 700 半径、气运之末 0.75~2.75 秒、虚妄之诺 7~10 秒、三档影压 85~280、魔王降临 -7 甲/-10% 魔抗、魂之挽歌 1000 半径、侵蚀雾霭 -8~-20 甲/18 秒真视、鱼人碎击 325 半径、电光石火 100~280、霹雳铁手 5 发、蜥蜴绝吻 8 发 180~320、榴霰弹 400~475 半径、暗杀 300~500+物品威力、魔法箭 1.2~1.8 秒、移形换位 150~450+10 秒护盾等关键数值与强弱窗口；同步各 4 条 strengths/weaknesses，英雄数仍 127，定位与基础属性未改。

第241轮继续 quality-audit：按 `ability_base.json`（7.42a）回填露娜/司夜刺客/凤凰/雷泽/沙王/亚巴顿/半人马战行者/破晓辰星/矮人直升机/噬魂鬼 10 条 48~49 字 coach_note，补齐月刃 500 半径 3~6 跳、月蚀 675 半径/单体 5 道、环月 8~20% 减伤、穿刺 1.25~2 秒、神智爆裂 20~35% 最大魔法、复仇 300~460 纯粹、烈日炙烤 1.5~6% 最大生命、超新星 6/8/10 次英雄攻击、静电连接 6~24、风暴之眼 30 秒 -1 甲、地震 12~20 波、无光之盾 120~210、奔袭冲撞 2~2.5 倍力量、天光现世 500 半径/1.2~1.6 秒、高射火炮 1050 半径、盛宴 1.45~3.25% 等关键数值与强弱窗口；同步各 4 条 strengths/weaknesses，并修正司夜刺客/雷泽/破晓辰星/矮人直升机 4 个官方中文名，英雄数仍 127，定位与基础属性未改。

第240轮继续 quality-audit：按 `ability_base.json`（7.42a）回填米拉娜/裂魂人/恐怖利刃/巨魔战将/维萨吉/炼金术士/钢背兽/远古泰坦/谜团/莉娜 10 条 47~48 字 coach_note，补齐月神之箭最远 2.3~5 秒、暗影冲刺 +275~425/撞晕 1.3~2.2 秒、变身 450~600 射程与幻象 250% 承伤、近战 BAT 1.4 与战斗专注 6.5 秒、灵魂超度 20+70×充能、酸雾 -3~-6 甲与贪婪 +16 上限、背后减伤 16~40% 与刺针上限 500、自然秩序 40~100% 基础双抗、黑洞 420/4 秒 90~180 纯粹、神灭斩 360/525/690 等关键数值与强弱窗口；同步各 4 条 strengths/weaknesses，英雄数仍 127，定位与基础属性未改。

第239轮继续 quality-audit：按 `ability_base.json`（7.42a）回填卓尔游侠/墨客/杰奇洛/殁境神蚀者/暗影萨满/修补匠/冥界亚龙/天穹守望者/戴泽/米波 10 条 46~47 字 coach_note，补齐冰箭 1.5 秒 -15~-45%、劲风击退 450/沉默 3~6 秒、绝笔 110~260、墨涌 1.6~2.8 秒、双息 20~80、冰封路径 1.25~2 秒、奥术球 9~12%、星体囚禁 1.75~4 秒、妖术 2~2.9 秒、激光 100% 致盲、重新装填 2.75/2/1.25 秒、毒刺 6 层、幽冥毒素 35~125、风暴双雄 18/21/24 秒、薄葬 4~5.5 秒、地缚 2 秒、分则能成 1~4 只等关键数值与强弱窗口；同步 4 条 strengths/weaknesses，英雄数仍 127，定位与基础属性未改。

第238轮继续 quality-audit：按 `ability_base.json`（7.42a）回填寒冬飞龙/混沌骑士/陈/邪影芳灵/撼地者/先知/沉默术士/小小/编织者/血魔 10 条 44~46 字 coach_note，补齐寒冬诅咒基础 2 秒/上限 6 秒、混沌之箭 1.25~3.25 秒与幻象 350% 承伤、神圣劝化 1~4 个、花环/王冠/恐怖控制链、回音击 60/80/100 回响、自然之怒最多 16 次、全球沉默 4.5~6 秒穿减益免疫、山崩投掷与树抓建筑、虫群每次 -1 甲、割裂 45~55% 移动转纯粹等关键数值与强弱窗口；同步 4 条 strengths/weaknesses，英雄数仍 127，定位与基础属性未改。

第237轮继续 quality-audit：按 `ability_base.json`（7.42a）回填冰魂/龙骑/力丸/蝙蝠/酒仙/狼人/幽鬼/尸王/熊战士/虚无之灵 10 条 43~44 字 coach_note，补齐冷脚定身范围、冰爆碎裂线、变龙射程与冰霜、烟幕落空、叠油层数、三熊猫血量、狼群与变狼、Haunt 全图、墓碑与僵尸咬、Fury Swipes 与 Enrage、残影/脉冲/大招穿减益免疫等关键数值与强弱窗口；同步 4 条 strengths/weaknesses，英雄数仍 127，定位与基础属性未改。

第236轮继续 quality-audit：剩余最短装备均已近轮复核，本轮转向英雄层，发现 8 条最短 coach_note 仅 38~44 字；按 `ability_base.json`（7.42a）回填小鹿/死亡先知/玛西/克林克兹/石鳞剑士/原始兽/德鲁伊/发条的关键技能数值、CD/蓝耗、穿减益免疫与失效边界，并同步 strengths/weaknesses；英雄数仍 127，定位与基础属性未改。

第235轮继续 quality-audit：复核刷新球/回音战刃/大战号角/飓风长戟/阿托斯/铁盾/刃甲/瑞斯托的虔诚 8 件最短 purpose 装备；修正大战号角旧「无冷却」为 CD30/1 充能并补 15:00 首只/第 2 次死亡掉神杖碎片、飓风长戟仅远程拿 5 次攻击 buff 与敌 425/友 650 施法距离、阿托斯 1100/1900/真视边界、刷新球 7.41 不刷物品/打断引导、回音战刃 490 攻速攻击点触发、铁盾 1000/250 物理屏障、刃甲同类型反弹、瑞斯托 3.6% 法术吸血/0.5 秒残留；items 仍 73。

第232轮继续 quality-audit：复核哨兵守卫/幻影斧/散夜对剑/雷神之锤/疯狂面具/统御头盔/陨星锤/永世之蔽 8 件最短 purpose 装备。幻影斧 4550/+26 敏/+10 力/+10 智/+15 攻速/+6% 移速，2 条 18 秒幻象、近战 33%/远程 25% 输出、总承伤 300%（item_base 的 200% 是额外承伤百分比）、35% 物品效能，0.1 秒无敌+基础驱散、CD34/蓝125；疯狂面具 1800/+15 攻/+10 攻速/+22% 吸血，Berserk 6 秒 +100 攻速、近战 12%/远程 6% 移速、近战 30%/远程 15% 减速抗性、-7 甲并沉默自身，CD16/蓝25；雷神之锤 5500/+25 攻/+90 攻速，25% 触发 180 魔法闪电/650 半径/12 跳/该击必中，静电盾 12 秒/20%/225，每次触发攻击者+最多 4 个额外目标（不是 4 次）、CD35/蓝50；统御头盔 2550/+6 全属性/+6 甲/+6 回血，Dominate 700/蓝50/CD45，可支配非远古中立野怪/线上小兵/召唤物，不能支配远古/攻城车/creep-hero，最低 1000 生命/370 移速/+25 攻/+12 回血/+4 回蓝/+4 甲，同时 1 个、换目标旧单位即死；陨星锤 7.42 2750/+6 力/+6 敏/+22 智/+6% 法伤/+20% 回蓝，引导 2 秒/落地 0.5 秒/400 半径/150 伤害+0.75 秒晕/60 每秒 6 秒/15% 减速/建筑 75%/CD24/蓝75；散夜对剑 4000/+16 力/+16 敏/+20 攻速/+10% 移速/+16% 状态抗性/+30% 减速抗性/+20% 治疗与生命回复增幅，16 力=320 生命+1.6 回血、16 敏=16 攻速+2.67 甲，合计约 +36 攻速/+2.67 甲；真眼 50/3-8 库存/70 秒/1050/420/500/150 落点 12 秒，2 英雄击/10 非英雄击，7.42 友军满血可攻击、放置者第一 pip 不按非英雄；永世之蔽 purpose 标明 7.41 已移除、不可购买，只保留历史。items 仍 73。

第234轮继续 quality-audit：复核远行鞋/法师克星/黯灭/以太之镜/否决坠饰/阿哈利姆神杖/玲珑心/散失之刃 8 件最短 purpose 装备；补齐远行鞋 1 级 3 秒/2 级 2 秒引导与可传单位、法师克星攻击先挂 debuff 且幻象只削 8 个百分点、黯灭 Soul Stealer 助攻 +1 与幻象 1.2 甲、以太之镜只加施法距离、否决 0.2 秒持续驱散与莲花顺序、神杖祝福消耗属性、玲珑心 CDR 乘算、散失 100% 递减减速且无定身；items 仍 73。

第233轮继续 quality-audit：复核紫怨/莫迪吉安战靴/原力法杖/微光披风/斯嘉蒂之眼/代达罗斯之殇/赤红甲/强袭胸甲 8 件最短 purpose 装备；修正紫怨延迟伤害只在沉默自然结束结算、原力不能推缠绕或被黑洞/枷锁/时间结界/决斗固定的单位、微光只能给英雄单位、斯嘉蒂 7.42a +32 全属性、赤红甲 7.42 Buckler Aura 与 Guard 可驱散、强袭只与基础 Buckler 互斥且与赤红甲等升级可叠；items 仍 73。

第231轮继续 quality-audit：复核撒旦/蝴蝶/魔棒/辉耀/灵魂之瓮/巫术之刃/动力鞋/魔瓶 8 件最短 purpose 装备。撒旦补被动 25% 与其它吸血加法叠加、只吃物理攻击；蝴蝶补 30 敏捷自身再给 30 攻速/5 甲；魔棒补死亡保留充能；辉耀补灼烧不伤建筑、不提供视野、断跳 3 秒；灵魂之瓮修正空瓶敌方英雄死亡一次补 2、非空补 1、自身死亡只在空瓶补 1，充能须主背包、可对幻象/creep-hero 施放且不打断引导；巫术之刃补不伤建筑/守卫/友军且先上毒再结算攻击；动力鞋补 7.42 属性收益（10 力=200 生命、10 敏=1.67 甲、10 智=120 蓝/1.25% 魔抗）；魔瓶补存符到期死亡也激活、瓶内有符不可掉落、喝瓶打断引导。items 仍 73。

第230轮继续 quality-audit：复核 8 件 purpose 最短的装备。林肯法球 4800/+17 全属性/+6.5 回血/+4.25 回蓝，Spellblock 14 秒，Transfer 700/14 秒，转移即进 CD、触发后再进 CD，可给克隆体/creep-hero、幻象可接收但不获得格挡；刃甲 2350/+15 攻/+7 甲，被动 10+15% 攻击伤害，主动 5.5 秒 85% 全伤害且普攻反弹升到 10+100%，CD25/蓝25；狂战斧 3900/+50/7.5/2.75，Cleave 60%/40%/650 仅近战，Quell 10/5，Chop Tree CD3；玲珑心 5100/+450/+450/+6/+20% CDR（7.42 25%→20%），技能/物品都生效、乘算、不含法术吸血；法师克星 3100/+18% 魔抗/+15 攻/+5.5 回血/+2.5 回蓝，3 秒 40 物理/秒+技能伤害 -40%，7.42 幻象继承且削减按 Item Potency；卫士胫甲 4350（奥术鞋 1500+梅肯 1775+图纸 1075）/+55 移速/+5 甲/+150 蓝/+1.0 回蓝，Mend 1200/325/200/CD45，44 秒治疗锁与梅肯 49 秒锁共享；双蛇杖 5400，Force 600/对敌 850/蓝150/CD19，Empower 敌我各 8 秒独立 CD，主动 Force 必附加且不触发内部 CD；观察者守卫 0 金/初始 2/上限 4/135 秒补 1/1600/360/500，英雄 2 下、非英雄 8 下，基础赏金 70 金+100 经验且每分钟 +4/+8，7.42 友军任意血量可反补。同步修正 item_base：sphere 转移持续 14 秒、移除旧 damage_absorb 300，mage_slayer +15 攻击/40 DPS。

第229轮继续 quality-audit：回填 8 件 purpose 偏短的装备。静谧之靴 900/+65 移速/+14 回血，攻击英雄或被任意单位攻击命中触发 13 秒 Respite，移速 +40/回血 +2，7.42 损失 14→12 且破损期保留 2 点/秒，打非英雄/未命中/被闪避不触发，拆解进 CD、幻象始终破损；莲花 3850/+10 甲/+6.5 回血/+4 回蓝/+250 魔法，Echo Shell 900/5 秒/CD 15/蓝 175，基础驱散，可给友方英雄/克隆体/幻象/精神熊/creep-hero，creep-hero 只套盾不反弹，目标仍吃原技能，不是免控；代达罗斯 5200（水晶剑+恶魔刀锋+图纸 1000）/+88，30%×225% 期望 +37.5%，多来源概率叠加/同次取最高，不提供必中；远行鞋 2500/+90，TP 80→40 不消耗卷轴，1 级传友方非英雄单位（含建筑/前哨），2 级总 4500/+110/传友方英雄/引导 2 秒；希瓦 4500/+17 甲/+60 范围，光环 1200/-40 攻速/不叠加/穿减益免疫，主动基础 840 叠加后实际约 900、225/30%/4 秒/CD27/蓝75；血鞭 925/+100 生命/+8 智/+1.25 回蓝，Sling 1200/1400/300，50+15×5=125，30→15%/CD30/100 生命/无蓝耗/共享血榴弹 CD；虚灵 5200/+25 全属性，Ether Blast 800/1400/4 秒，物理免疫不可被攻击/不能攻击/魔法易伤 30%，对敌 80% 减速+1×全属性+50，CD20/蓝100，与幽魂权杖共享 CD，减益免疫时虚化不生效；羊刀 5200/+30 智/+8.5 回蓝，Hex 800/2.8 秒/140/CD20/蓝250，普通幻象秒杀、强幻象按英雄处理，不施加 break、强驱散可解。

第228轮继续 quality-audit：回填 8 件 purpose 偏短的装备。永恒之盘 3000（活力之球 1000+能量之球 800+图纸 1200）/+250 生命/+300 魔法，受到玩家来源伤害且生命跌破 70% 触发强驱散，2.5 秒内自身造成/承受伤害归零并 +75% 状态抗性，CD105/125/145/165、首次合成 6 秒，可被否决坠饰驱散；铁盾 1250/+3 甲/+175 蓝/+175 生命，Protect 1000/250 物理屏障 7 秒/CD16/蓝60，7.42 图纸 675→575；洞察烟斗 3725/+20% 魔抗/+14 回血，1200 友军 +8% 魔抗光环，主动 1200 友军与建筑 425 魔法屏障 8 秒/CD50/蓝150，7.42 CD 60→50 且可驱散、同一烟斗不叠；圣剑 5600/+100 基础攻击，Transmute 可切 +250 攻击（合计 350）或 +25% 法伤，CD6 仅切回攻击触发，7.41e 多把不叠，死亡掉落、敌方捡起变 Free Rapier；大战号角 0 金，15:00 首只、每次死亡必掉，第 2 次死亡起掉神杖碎片，7.42a 高级士兵、6 座兵营才 Mega；阿托斯 2250/+15 智/+275 生命，Cripple 1100/1900 弹速/2 秒/CD18/蓝100，真视穿减益免疫而定身不穿，不能指无敌/隐藏；蝴蝶 5000（2800+1300+900）/+30 敏/+30 攻速/+30 攻/+30% 闪避，7.42 短棍配方 5450→5000、闪避 35→30%；恐鳌之心 5300（7.41f 图纸 800）/+40 力/1% 最大生命每秒+1.5% 缺失生命每秒，多件只叠固定 1%、残血段不叠。

第227轮继续 quality-audit：回填 8 件 purpose 偏短的装备。瑞斯托的虔诚 3800/+8 甲/+1 回蓝，1200 光环给友军 +20% 吸血/+18% 法术吸血/+18% 攻击力/+1 回蓝/+2 甲，非英雄单位吸血 12%、法术吸血 3.6%，不与 Buckler 光环叠加；回音战刃 2700/+20 攻/+15 力/+1.75 回蓝，Echo Strike 仅近战/CD5/490 攻速，首击 100% 减速 0.8 秒、第二击不减速，取消第二击可存攻速；鱼叉 4700/+25 攻/+30 力/+15 敏/+2.5 回蓝/+25 近战射程，Draw Forth 700/2000 弹速/CD19/蓝50/0.3 秒/最大 1000/35%，对 Roshan 或减益免疫只拉自己；玲珑心 5100/+450 生命/+450 魔法/+6 回蓝/+20% CDR（7.42 由 25% 下调），对技能与物品都生效、与其它百分比 CDR 乘算；强袭 5125/+10 甲/+30 攻速，1200 光环 +5 甲/+30 攻速、敌军 -5 甲，自身合计 +15 甲/+60 攻速、0.5 秒残留，7.42 不与 Buckler 光环叠加；刷新球 5000/+14 回血/+7 回蓝，CD180/蓝325，7.41 起不刷新物品、CD 固定 180 不再随次数增长；黯灭 3500/+55，腐蚀 -6 甲/7 秒，击杀 +2/助攻 +1 上限 +30，7.42 幻象可继承但 20% 效能只减 1.2 甲；天堂之戟 2400/+12 力/+4.5 甲/+4.5 回血，缴械 500/3 秒/CD15/蓝50，7.42 移除闪避、总价 3300→2400、持续 3.5→3 秒，与破天共享 CD 但 Riposte 不加速它。

第226轮继续 quality-audit：回填 8 件 purpose 偏短的装备。微光披风 2150/+20% 魔抗/375 魔法盾，主动 600 距离/0.5 秒渐隐/隐身 5 秒/+20 移速/CD15/蓝125，可在引导中施放但无驱散；原力法杖 2200/+10 智/+175 生命，推 600/0.5 秒、自身友军 550、敌人 850，7.42 推力不可驱散但 Roshan 不能推；以太之镜 2100/+200 施法距离/+300 魔法/+2.5 回蓝，7.42 配方 775→600，只加施法距离不加作用范围；闪烁匕首 2250/1200/CD15，受伤后 3 秒固定禁用、不可重置，7.39 起超距直接跳满 1200；辉耀 4700/+55/25% 闪避/650 半径 60 灼烧（幻象35），Roshan 免疫、不叠加、0.5 秒延迟消失、切换不打断引导；尤尔 2600/+10 智/+2.5 回蓝/+20 移速，Cyclone 550/2.5 秒/CD23/蓝175/落地 50，不能吹队友或 Roshan；金箍棒 5000/+55 攻/+50 攻速，80% 穿透+70 魔法（幻象 30 且约 16% 概率），不是必中、不提供真视，7.42 短棍配方且不再提供近战攻击距离；压倒性闪烁 6800/+25 力，跳跃 1200/CD15，落地 800 半径 100+50% 力量伤害并在 4.5 秒再结算 100% 力量持续伤害，减速 35%/攻速 -70 持续 4.5 秒，受伤后 3 秒固定禁用、7.42 超距不截短。

第225轮继续 quality-audit：回填 8 件 purpose 偏短的装备。血棘 6250/+25 智/+70 攻速/+20 攻/+4 回蓝，Soul Rend 900/沉默 5 秒/60% 延迟魔法伤害/攻击额外 50 英雄+20 非英雄/必中/CD15/蓝150，与紫怨共享 CD，7.42 6400→6250 且移除 Pierce（无暴击无穿刺）；深渊之刃 6150/+35 攻/+30 力/+15 敏/+25 近战射程，Overwhelm 175/1.6 秒穿减益免疫并触发 Bash 2.3 秒 CD，Bash 近战 25%/远程 10%、1.2 秒、120 物理、受 Item Potency，7.42 改 Dragon Lance 且去掉生命恢复/减速抗性；散失之刃 2500/+15 敏/+10 智，Manabreak 40 蓝+1:1 物理，Inhibit 600/100% 递减 4 秒/蓝25/CD15，无驱散/无定身，7.42 幻象可继承但仅 20% 效能；魔棒 460/+3 全属性/20 充能/每点 15 生命+15 魔法/1200 可见敌人施法/部分技能物品不充能/CD15；银影之刃 5700/+70 攻/+35 攻速，Shadow Walk 17 秒/+18% 移速/0.3 渐隐/破隐必中+300 物理/Break 5 秒/移速上限 200/蓝75/CD23，Break 不穿减益免疫且只禁技能被动；紫怨 3275/+12 智/+35 攻速/+20 攻/+2.5 回蓝，Soul Burn 900/沉默 5 秒/30% 延迟魔法/蓝125/CD18，与血棘共享 CD；斯嘉蒂 5900/+32 全属性，Cold Attack 3 秒/-20% 近战/-40% 远程移速/-25 攻速/-50% 生命回复与治疗，7.42 幻象可继承但 20% 效能且穿减益免疫；魔瓶 675/3 充能/2.7 秒回 110 生命+60 魔法/受英雄或 Roshan 攻击失去/泉水补满/右键存符 90 秒/使用补满，赏金水符通常 2 格。

`scripts/push_to_github.sh` 也支持从零建仓并推送：先在本地环境设置 `GITHUB_TOKEN` 与 `GITHUB_USER`，再执行脚本。

**加载策略（务必缓存）**：启动时 `fetch` raw → 本地缓存 → 运行期间只读缓存（零网络依赖）→ 按更新周期或版本变化刷新 → 刷新失败回落缓存。

> 请使用上面的 raw 地址作为数据源；带签名、短期过期的临时下载链接不适合长期引用。

## 静态站

`docs/index.html` 是知识库的单文件浏览站，由仓库数据只读生成；页面顶部会显示当前版本、更新时间与条目数，支持英雄、对位、装备、规则/推理、战术检索。

```bash
python3 docs/build.py   # 在仓库根目录执行，重新生成 docs/index.html
```

GitHub Pages：仓库 Settings → Pages → Source 选 `Deploy from a branch`，分支 `main`、目录 `/docs`。

## 质量审计与软检查（口径说明）

自动完善每一轮的收尾动作固定为「改数据 → 跑审计 → 重建页面 → 同步发布副本 → 回归审计」。下表这些审计与软检查脚本只读知识库、不改数据；收尾里唯一写文件的是 `scripts/sync_site.py`（只把 `docs/index.html` 整文件复制到仓库外发布副本，不写知识库数据与报告，复制后立即重读两侧核对字节数与 SHA256，细节见收尾命令下方说明）；报告统一落在 `data/` 下。`error / warning / info` 计数、主张数、差异数、叶值数、副本字节数与 sha256 一律以对应报告文件为准，**本说明不手抄会变的数值**。

| 脚本 | 查什么 | 报告 | 退出码 |
|---|---|---|---|
| `scripts/quality_audit.py [--write-report|--selftest]` | 主审计：结构、引用、重复、计数同步、README 版本与计数；末尾接入「计数主张」与「页面新鲜度」两条软检查，各占一条常驻 `info`，软检查异常逐条升 `warn`、不升 `error`。第493轮给 `--write-report` 加 `write_report()`：写后重读解析 JSON 并与内存报告逐值比较，成功 0、写后读取/解析失败或内容不一致 1、写入失败 2，诊断只用稳定相对标签与异常类型名。第497轮给路径卫生守卫 `_path_leaks` 加左右路径词边界语义（针后遇字母/数字/下划线/连字符/点/反斜杠不命中，斜杠与常见分隔符仍命中；针前遇路径名字符不命中，避免同名前缀兄弟目录与嵌入更长路径尾部的同名片段误报）。第498轮把其余六支被聚合脚本自检里的路径卫生断言统一改用各自本地的 `_path_leaks` 路径词边界口径，各追加一条正负边界用例，七套用例合计一百六十五条；第499轮其余六支脚本各加本地 `_exception_summary` 占位压行并接入诊断输出、各补一条异常摘要自检，七套用例合计一百七十一条；第500轮给主审计自身 `write_report()` 的三类失败诊断也接入 `_exception_summary`（base 取目标报告目录）并补一条覆盖目录写入、多行读取与坏 JSON 三路自检，主审计自检五十八条、七套用例合计一百七十二条；第501轮给六支脚本本地 _path_leaks 与主审计路径卫生自检各补一条针序去重与拒绝命中后继续扫描用例，六支自检分别增至十七条、八条、八条、八条、四十八条、三十一条，主审计五十九条、七套用例合计一百七十九条。`--selftest` 为收尾前只读合计入口：先于任何数据加载与报告构建返回，进程内依次调用脚本清单、计数主张、加点方案审查、加点预算、页面新鲜度、发布副本同步与主审计自身七套自检，逐套捕获并原样转发输出，按各套末次 `selftest N/M passed` 汇总实际用例数并打印 `selftest-cases` 行（无计数行的假套件省略），计数不相等时即使套件返回 0 也返 1；临时关闭字节码写入，并按执行前后 SHA256 快照复核八个哨兵文件（README、index、backlog、三份报告、仓库页与发布副本）未变；不加载数据、不写报告、不改 counts 键或 info 条数，任一自查套件失败或任一哨兵文件变动返回 1 | `data/quality_report.json` | 普通模式有 error 为 1，否则 0；`--write-report` 写入失败为 2、写后重读/解析失败或内容不一致为 1（覆盖普通返回码）；`--selftest` 任一自查套件失败或任一哨兵文件变动为 1，否则 0 |
| `scripts/check_count_claims.py [--all] [--write-report]` | 软检查：把全库「条数」主张（各板块的 checks / principles / branches / combos / objectives / timings，以及定理、公理、对位、装备、通用模板、英雄专属、数据缺口等固定主人的全局计数）与现行条数比对，分 OK / SNAPSHOT（带轮次或「当时」限定，属历史快照）/ UNTAGGED（与现行不符且无时刻）/ UNRESOLVED（推不出清单名）；引文「…」、增量词、操作词跳过。第496轮给 `--write-report` 加 `write_report()`：写入 JSON 与结尾换行后重读解析，并先把内存报告按 JSON 形状规范化再逐值比较，成功 0、写后读取/解析失败或内容不一致 1 且保留文件、写入失败 2，诊断只用稳定相对标签 `data/count_claim_report.json` 与异常类型名；`--selftest` 先于任何数据加载返回，在临时目录跑五条用例（回读成功与坏目录写入返 2、注入 reader 权限失败返 1 且保留文件、改值返 1、坏 JSON 返 1、OrderedDict 与二维列表按 JSON 形状回读）；第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负边界用例；第499轮加本地 `_exception_summary` 并把写报告三类失败诊断改为追加净化摘要，新增一条多行异常与绝对 filename 自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检，合计八条 | `data/count_claim_report.json` | 普通运行恒 0；`--write-report` 写入失败返回 2、写后校验失败返回 1（覆盖 0）；`--selftest` 失败时返 1 |
| `scripts/check_page_freshness.py [--write-report|--selftest]` | 软检查：`docs/build.py` 的 `build_payload()` 现源载荷与 `docs/index.html` 内联的 `DATA` 逐叶比对，只忽略 `meta/generated_at`，并报告顶层键数与叶值数作分母；`site_copy` 按整文件 SHA256 比对仓库外发布副本 `../dota2-kb-site/index.html`，三态 absent / same / stale（不解析载荷）；`site_copy.extras` 另列出副本目录里除 `index.html` 外的普通文件（如旧 `build.py` / `template.html`，不在 git），只报不判、不参与字节比对；`site_copy.extras_detail` 对每个额外文件逐件记录 `name` / `bytes` / `sha256` / `kind`（`docs/` 有同名普通文件记 `docs-shadow`、否则记 `orphan`）/ `docs_path` / `docs_bytes` / `docs_sha256` / `same_as_docs`（与 `docs/` 同名件逐字节相同为 true、不同为 false、无同名件为 null），只做静态文件名与字节比对、不调用 git、不评价该不该删，`extras` / `extras_detail` 均不进页面内联载荷；第477轮再给 `compare()` 的逐叶比对补八条纯内存自检分支（类型不等、缺键、多键、值差、列表长度不等提前返回不计叶值、忽略路径先于类型判断、嵌套列表路径与叶值计数）；第479轮补八条覆盖多差异排序、混排 kind 叶值、`excerpt()` 引号与截断、以及 `build_report()` 缺页/缺标记/坏 JSON 三条早退分支；第480轮再补八条覆盖 `build_report()` 解析成功路径、注入载荷差异、`page_chars` 字符数、副本 same/stale 与 extras 分类透传、畸形 UTF-8 与页面路径为目录早退分支；第482轮再补八条覆盖 `compare()` 超过 200 处差异返回全量、200 与 201 截断边界、205 处截断保留头部与首尾路径、截断不改全量计数摘要、以及缺页与不可解析早退报告无 `page_chars` 键；第486轮再补两条检查结果行与汇总行不含仓库根路径和临时目录绝对路径；第493轮再给 `--write-report` 增加 `write_report()` 写后重读解析比对与写入失败 2、写后读取失败 1、改值/坏 JSON 返回 1 三条临时目录用例；第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负边界用例；第499轮加本地 `_exception_summary`，`unparsable-page` 与写报告三类失败诊断改用净化摘要并新增一条多行异常、目录型页面与绝对 filename 自检；第501轮再补一条针序去重与拒绝命中后继续扫描自检，合计四十八条 | `data/page_freshness_report.json` | 普通运行恒 0；`--write-report` 写入失败返回 2、写后校验失败返回 1；`--selftest` 不读真实页面也不写报告，先跑临时目录的八条分类与副本比对用例、再跑八条纯内存逐叶比对用例与八条排序/截断/早退用例、又追加八条截断边界与早退口径用例、再追加两条输出路径卫生用例、再追加三条写后重读校验用例、第498轮再追加一条正负路径边界用例；第499轮加本地 `_exception_summary` 并新增一条多行异常、目录型页面与绝对 filename 自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检（合计四十八条），逐例打印 PASS/FAIL，全部通过才返回 0 |
| `scripts/check_script_inventory.py [--write-report]` | 软检查：README「目录结构」的 `scripts/` 段与 `scripts/` 实际的 `*.py` / `*.sh`、`data/` 段与 `data/` 实际的 `*.json`（含生成报告）、`docs/` 段与 `docs/` 实际的 `*.html` / `*.py` / `*.md` 与点文件 `.nojekyll`、`schema/` 段与 `schema/` 实际的 `*.json`（名字允许连字符）、以及目录树顶层（行首顶格 `├──` / `└──` 行里以 `*.md` / `*.json` 结尾的名字）与仓库根实际的 `README.md` / `index.json` / `backlog.json`（点文件如 `.gitignore` 不在口径内）、以及目录树顶层的目录节点行（行首顶格 `├──` / `└──` 里以 `/` 结尾的 `docs/`、`schema/`、`data/`、`scripts/`）与仓库根实际的非点目录（隐藏目录如 `.git` 与 `__pycache__` 不在口径内）分别双向比对，四棵子树与顶层文件、顶层目录分区各报「未登记」「幽灵条目」与各自分母（文件分区用「份」「支」、目录分区用「个」）；再扫围栏块里每个文件行的行尾注释：没有 `#` 或注释为空记 `uncommented`，注释必须以「职责：」开头且职责在检查器词表内（说明、索引、进度、配置、模板、契约、构建、维护、采集、发布、数据、生成物、软检查、审计、收尾同步），没有冒号前缀记 `prefix_missing`、前缀不在词表记 `prefix_unknown`（只判前缀词表成员与该行所在子树允许的职责前缀集合（顶层文件允许说明/索引/进度，docs/ 允许配置/说明/生成物/构建/模板，schema/ 只允许契约，data/ 只允许数据/生成物，scripts/ 允许构建/维护/采集/发布/软检查/审计/收尾同步）；前缀在词表内但不属该子树集合记 `prefix_scope_invalid`，仍不判角色与文件实际职责是否相符），注释含「生成物」的行必须写出一个在 `scripts/` 实际清单内的 `*.py` / `*.sh` 脚本名、否则记 `generated_missing_script`（注释准不准、列对齐不判）；磁盘侧只认普通文件与后缀、不区分源与产物；只认目录树这一处，不收散在正文里的文件名；另把本表与下方「必须按这个顺序跑」命令块正文里带 `scripts/` 前缀的 `*.py` / `*.sh` 脚本名，与目录树注释职责为审计、软检查、收尾同步的实际脚本双向比对：提到但磁盘不存在记幽灵、三类职责脚本在表与命令块都没出现记未提及、提到但目录树职责不属三类记角色不符（`docs/build.py` 等非 `scripts/` 路径不在口径内）；第475轮再把同一小节里表格行与围栏命令块之外的说明正文里带 `scripts/` 前缀的脚本名抽出来，只并入幽灵与角色不符核对，不算进满足未提及检查的已提及集合；--selftest 用内存夹具跑 runbook 分区八条用例并追加三条输出路径卫生用例与三条 write_report() 写后重读校验用例，第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负边界用例；第499轮加本地 `_exception_summary` 并把写报告三类失败诊断改为追加净化摘要，新增一条多行异常与绝对 filename 自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检，合计十七条，不读真实 README、不写真实报告；第494轮给 `--write-report` 增加 `write_report()` 写后重读解析比对与统一 0/1/2 返回码、稳定相对标签诊断，main 透传非零返回码 | `data/script_inventory_report.json` | 普通运行恒 0（软检查）；`--write-report` 写入失败返回 2、写后校验失败返回 1；`--selftest` 失败时返 1 |
| `scripts/audit_skill_plans.py [--write-report]` | 英雄加点方案审查：结构键序、技能归属与档位、天赋与 pending 长度等硬错，加「满级档位之和」「18 级」「why / swap_when 长度」等约定检查；旧格式计入 legacy 统计，不判错。第496轮给 `--write-report` 加 `write_report()`：写入 JSON 与结尾换行后重读解析，并先把内存报告按 JSON 形状规范化再逐值比较，成功 0、写后读取/解析失败或内容不一致 1 且保留文件、写入失败 2，诊断与成功行 `report ->` 都只用稳定相对标签 `data/skill_plan_audit.json` 与异常类型名；`--selftest` 先于任何数据加载返回，在临时目录跑五条用例（回读成功与坏目录写入返 2、注入 reader 权限失败返 1 且保留文件、改值返 1、坏 JSON 返 1、嵌套对象按 JSON 形状回读）；第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负边界用例；第499轮加本地 `_exception_summary` 并把写报告三类失败诊断改为追加净化摘要，新增一条多行异常与绝对 filename 自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检，合计八条 | `data/skill_plan_audit.json` | 普通模式有 error 为 1、无错为 0；`--write-report` 写入失败为 2、写后校验失败为 1（覆盖普通返回码）；`--selftest` 失败时返 1 |
| `scripts/check_leveling_budget.py [--write-report|--selftest]` | 加点预算复核：按 then 的等级段落核对覆盖 9~14 级不重不漏、每段归属技能唯一、`order` 已花点数加档位不越界、18 级第三档给只到 2 档的技能；4 档技能数异常记变体不判错。第495轮给 `--write-report` 加 `write_report()`：写入 JSON 与结尾换行后重读解析，并先把内存报告用 JSON 序列化再解析回标准化形状（元组按数组口径比较），成功 0、写后读取/解析失败或内容不一致 1 且保留文件、写入失败 2，诊断只用稳定相对标签 `data/leveling_budget_report.json` 与异常类型名。`--selftest` 先于任何数据加载返回，在临时目录跑五条用例（回读成功与坏目录写入返 2、注入 reader 权限失败返 1 且保留文件、改值返 1、坏 JSON 返 1、含元组报告规范化比较）；第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负边界用例；第499轮加本地 `_exception_summary` 并把写报告三类失败诊断改为追加净化摘要，新增一条多行异常与绝对 filename 自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检，合计八条 | `data/leveling_budget_report.json` | 普通模式有 error 为 1、无错为 0；`--write-report` 写入失败为 2、写后校验失败为 1（覆盖普通返回码）；`--selftest` 失败时返 1 |

`scripts/check_script_inventory.py` 的脚本提及检查只认带 `scripts/` 前缀的 `*.py` / `*.sh` 路径（`docs/build.py` 等非 `scripts/` 路径忽略），比较对象是目录树行尾注释职责前缀为审计、软检查、收尾同步的实际脚本；构建、维护、采集、发布脚本只要求在目录树登记，不要求进本表或收尾命令块。表与命令块任一处出现都算已提及（同一脚本重复出现只计一次）；同一小节里表格行与围栏代码块之外的说明正文另抽一份 `prose_mentioned`，只用于幽灵与角色不符核对（正文提到不存在或职责不属三类的脚本会报），正文里单独出现不算满足未提及检查，仅正文出现的另列 `prose_only`。第476轮给该检查器加 `--selftest`：把 `_runbook_partition()` 的实际脚本清单参数化（默认仍取真实目录），在内存里拼最小 README 夹具跑八条用例，覆盖基线、表格行不进正文、围栏整段跳过、围栏前后正文仍可抽、正文幽灵、正文角色不符、仅正文不顶替未提及与缺少小节报解析错误；第486轮再追加三条输出路径卫生用例，要求已记录的逐例结果行不含仓库根路径与 README 绝对路径、且全部行只用相对用例标签（不含斜杠路径）；自检先于报告生成判断，不读真实 README、不写报告、不改 counts 键或 info 条数。

`scripts/check_script_inventory.py` 的职责前缀作用域按目录树顶层位置判定：顶层三个文件行归顶层作用域，缩进子树行继承各自顶层目录节点的作用域，不看文件后缀；`SCOPE_ROLES` 只给每个作用域列允许的职责前缀集合，不逐文件指定角色，也不核对该角色是否等于文件真实职责。作用域不符记 `prefix_scope_invalid`（带文件、前缀、作用域），与缺前缀、未知前缀分列，三者都逐条 warn、不判 error。

`scripts/check_page_freshness.py --selftest` 不读真实页面、不写报告：前半段在 `tempfile.TemporaryDirectory` 临时目录里搭一组副本目录与 `docs/` 夹具，跑八条用例覆盖 `classify_extra` 的 `docs-shadow` 同字节/异字节、`orphan` 四字段保持 null，以及 `site_copy_report` 的 extras 排序与排除 `index.html`/子目录、缺 `index.html` 仍列 extras、缺页/缺目录/仓库页缺失等状态；第477轮后半段直接调用 `compare()` 再跑八条纯内存用例，覆盖全等且忽略 `generated_at`、标量值差、类型不等不下钻、缺键归 `missing-in-page`、多键归 `extra-in-page`、列表长度不等只报一条 `length` 且叶值为零、忽略路径跳过类型判断与叶值、嵌套列表路径与叶值计数；第479轮再追加八条：多差异按根键排序与列表下标输出且叶值分母正确、缺键/长度/类型/值差混排时只计实际比较到的标量叶值、短标量 `excerpt()` 口径、长字符串不加引号并按上限截断、结构值按 JSON 文本截断，以及 `build_report()` 的缺页分支、缺 DATA 标记分支与坏 JSON 分支（三条早退分别在差异里记 `missing-page` 或带 `ValueError:` / `JSONDecodeError:` 类型前缀的 `unparsable-page`，并保持零分母字段）；每条用例单独打印 PASS/FAIL，结尾打印通过数比总数（合计四十条），只有全部通过才返回 0。`classify_extra`、`site_copy_report` 与 `build_report` 因此把目录路径参数化（默认仍指真实副本与 `docs/`），生产调用不变。第480轮再追加八条：`build_report()` 增加可选 `payload` 参数（默认 `None` 仍调用 `build_payload()`）让自检走通解析成功路径——含多字节前言的临时页断言 `page_chars` 按字符数计且版本/顶层键/叶值正确、注入载荷制造两处 `value` 差异、临时副本 same 与 stale 状态透传且 stale 不改变页面 `ok`、`extras_detail` 的同名同字节/同名异字节/orphan 三件分类与子目录排除透传、畸形 UTF-8 页面以 `UnicodeDecodeError:` 前缀归 `unparsable-page`、解析成功但副本目录缺失时 `present=false` 且名单为空、页面路径是目录时以 `IsADirectoryError:` 前缀归 `unparsable-page`；合计三十二条，仍不读真实页面、不写报告、不改 counts 键或 info 条数。第482轮再追加八条：`compare()` 对 205 个标量差异返回全部 205 处且按字典序、200 处差异全保留、201 处截到 200 处、205 处截断后保留 k000 至 k199 且不含 k200、截断不影响 ok / version / top_keys / leaf_count 全量摘要、缺页与不可解析早退报告都不含 `page_chars` 键；第486轮再追加两条把结果行与汇总行拼成文本，断言不含仓库根路径也不含临时目录绝对路径；第493轮再追加三条 `write_report()` 写后重读校验用例（临时文件回读成功与坏目录写入返回 2、注入 reader 抛 `PermissionError` 返回 1 且保留文件、注入改值/坏 JSON 返回 1）；第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负路径边界用例；第499轮加本地 `_exception_summary`，`build_report()` 的 `unparsable-page` 与 `write_report()` 三类失败诊断改用净化摘要并新增一条异常摘要自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检，合计四十八条，仍不读真实页面、不写报告、不改 counts 键或 info 条数。

**必须按这个顺序跑**（顺序错了会得到假差异）：

```bash
python3 scripts/check_script_inventory.py --write-report  # 先对 README 目录树（顶层文件、顶层目录与 scripts/、data/、docs/、schema/）与磁盘、行尾注释与职责前缀，以及口径表/命令块提到的脚本名
python3 scripts/check_count_claims.py --write-report    # 先扫文字里的计数主张
python3 scripts/audit_skill_plans.py --write-report
python3 scripts/check_leveling_budget.py --write-report
python3 scripts/quality_audit.py --write-report         # 写 quality_report.json（它会内联进页面）
python3 docs/build.py                                   # 重建 docs/index.html
python3 scripts/sync_site.py                             # 同步仓库外发布副本：复制后重读两侧核对 SHA256（0 成功或已一致 / 1 写后不一致或写后校验读取失败 / 2 缺失、不可读、非普通文件或写入失败，不自动新建目录）；只复制不重建，重建只用仓库 docs/build.py，勿在该目录执行旧 build.py；额外文件与 docs/ 的同名/字节异同分类见 page_freshness 报告的 extras_detail；改脚本后用 --selftest 做临时目录自检（三十一条边界、写后重读失败、路径卫生、异常摘要与针序去重用例，不碰仓库与真实副本）
python3 scripts/check_page_freshness.py --write-report  # 比对仓库页与发布副本；改脚本后用 --selftest 跑临时目录与纯内存自检（四十八条，不读真实页面、不写报告）
python3 scripts/quality_audit.py --write-report         # 回归：直到与本轮上一次报告一致
```

六支脚本与主审计自身的 `--selftest` 已串成一条只读合计命令：收尾前执行 `python3 scripts/quality_audit.py --selftest` 即可依次跑完脚本清单、计数主张、加点方案审查、加点预算、页面新鲜度、发布副本同步与主审计自身自检（十七条、八条、八条、八条、四十八条、三十一条、五十九条，合计一百七十九条），并复核八个哨兵文件 SHA256 未变；默认套件改为惰性导入，某模块导入失败只让该套打印带套名与异常类型的 `ERROR` 行并记退出码 2，其余套件、哨兵复核与汇总照常完成；聚合器逐套捕获并原样转发标准输出，从各套末次 `selftest N/M passed` 累加实际用例数并打印 `selftest-cases` 行（无计数行的假套件省略），计数不相等时即使套件返回 0 也判失败返回 1；主审计自身的五十九条用例只注入假套件、假 importer、真实缺失模块名、临时 sys.path 里的坏模块文件、临时包夹具与语法错误模块、含路径构造文本与临时哨兵目录，覆盖异常套件仍继续并打印 `ERROR`、非零套件、哨兵被改写/新建/删除、前后同缺席、字节码开关恢复、全部异常与空套件列表、导入失败诊断、惰性导入时机、默认七套名单、真实缺失模块走默认导入路径的降级诊断、诊断不含临时绝对路径与仓库根、用例计数相加/部分失败/计数不符强制失败/无计数行省略汇总、临时 sys.path 真实坏模块文件覆盖缺 selftest 属性、导入期 RuntimeError 与不可调用 selftest 三类非 ModuleNotFoundError 降级，finally 清理 sys.path 与模块缓存并断言不生成 __pycache__；路径卫生守卫 _path_leaks 用注入仓库根、临时目录与多路径针的文本验证会返回非空且按针顺序去重，干净文本与正常套件输出返回空表，并让打印临时绝对路径的假套件走完整聚合链路确认守卫变红，再补路径针互为前缀时短针先传、长针先传、仅短针文本、重复针与空串去重、多兄弟针保序及聚合输出命中的六条用例；第497轮又补同名前缀兄弟目录连字符后缀不命中、多种名字续写后缀不命中、子路径与分隔符精确命中仍报、嵌在更长路径尾部不命中、兄弟针与真实针并存保序、聚合输出区分兄弟目录与真实父路径六条用例；第498轮把其余六支脚本自检里的路径卫生断言统一改用本地 _path_leaks 路径词边界口径，各追加一条正负边界用例（兄弟目录与嵌入尾部不命中、子路径与引号精确路径命中，并用朴素子串对照证明旧写法会误报），第499轮给六支脚本的诊断接入本地 `_exception_summary` 占位压行并各补一条多行异常与嵌套子路径用例，七套合计一百七十一条，第500轮把净化摘要回接到主审计自身 `write_report()` 的三类失败诊断并补一条覆盖目录写入、多行读取与坏 JSON 三路自检，七套合计一百七十二条，第501轮给六支本地 _path_leaks 与主审计各补一条针序去重与拒绝命中后继续扫描用例，六支分别增至十七条、八条、八条、八条、四十八条、三十一条，主审计五十九条，七套合计一百七十九条；五支脚本又各追加 --write-report 写后重读校验用例（写入并重读成功与坏目录返 2、注入 reader 权限失败返 1、改值/坏 JSON 返 1）；五支被聚合脚本也各自在 selftest 末尾追加路径卫生用例，要求逐例结果行与捕获诊断都不含仓库根路径或临时目录绝对路径（三支合计七十→七十七条），任一失败返回 1；该分支先于数据加载与报告构建返回，临时关闭字节码写入避免生成 `__pycache__`，全程不加载数据、不写报告、不改页面与发布副本。

`scripts/sync_site.py` 是收尾里唯一写文件的脚本，只写仓库外发布副本：源页与副本已逐字节相同（字节数与 SHA256 都相等）则打印 already-same 不重写；否则整文件复制到 `../dota2-kb-site/index.html`，写完重新读两侧文件各算一次字节数与整文件 SHA256，两侧一致才返回 0。退出码：0 成功或已一致、1 写后两侧不一致或写后校验读取失败、2 源页或发布副本目录/副本文件缺失、源页或副本不可读、副本路径不是普通文件或写入失败（缺失目录时报错返回、不自动新建）；`--check` 只比对不写，相同 0、不同 1、缺失 2。它不重建页面（重建只用 `docs/build.py`）、不调用 git、不读写任何 JSON 报告。`--selftest` 用参数化路径、可注入 copier 与可选 reader（默认仍 `sha256_file`）在系统临时目录搭最小布局，自检源页缺失、发布目录缺失、副本缺失只比对、写模式新建、副本不同只比对、写模式覆盖、已一致不重写与注入坏复制后的写后不一致，发布目录被普通文件占据、额外文件保持原样、源页读取权限错误、副本读取权限错误、copier 权限错误与副本路径被目录占据，以及第481轮追加的八条：`--check` 遇到副本路径是目录或断链符号链接都返回 2 并保留原路径，源页缺失/发布目录缺失/源页不可读/副本不可读/copier 权限错误/写后不一致六条失败诊断分别带对应 `page_label` / `dir_label` / `file_label` 定位标签（写后不一致行补上副本文件标签后再打印两侧字节数与 SHA256），再追加第486轮的两条：已记录逐例结果行不含仓库根路径、捕获诊断使用 `<tmp>/` 占位标签且不含仓库根或临时目录绝对路径，再追加第489轮的四条：写后重读源页抛 `OSError` 返回 1 且副本为最新 src 而输出无 `synced`、写后重读副本抛错即使两侧字节一致也返回 1、副本原本不存在时新建后重读失败仍返回 1 且新副本完整保留、三份写后重读捕获输出都以单行占位标签诊断结尾且失败字样各只出现一次并不含临时目录，这些捕获同时并入 `captured_diag`；第498轮路径卫生断言改用本地 `_path_leaks` 词边界口径并追加一条正负边界用例；第499轮加本地 `_exception_summary`，给源页/副本不可读与写入失败诊断追加净化摘要并新增一条异常摘要自检，第501轮再补一条针序去重与拒绝命中后继续扫描自检，共三十一条分支，逐条打印 PASS/FAIL 并在结尾报通过数/总数，全部通过才返回 0，全程不碰仓库与真实发布副本。

`quality_audit.py` 里的 `page_freshness` 读的是磁盘上已有的 `quality_report.json`（与页面内联同一份），所以改完报告内容必须重建页再回归一次，直到 `docs/index.html` 差异为 0 且两次审计报告一致。`data/` 下文件名带 `_report` / `_audit` 后缀的 JSON 都是脚本生成物，不要手改；审计脚本里待核实的数值一律留空或标 `pending`，不猜。

**发布副本目录注意**：`../dota2-kb-site/` 下除 `index.html` 外另有旧的 `build.py` 与 `template.html`，不在 git、不参与比对（只在 `page_freshness_report.json` 的 `site_copy.extras` 与审计汇总 info 里列出名字；`site_copy.extras_detail` 逐件给出它们自己的字节数与 SHA256，以及是否与 `docs/` 同名（`docs-shadow` / `orphan`）和 `same_as_docs` 布尔值——当前两件都与 `docs/` 同名但字节不同，具体数值以报告为准）。重建页面一律在仓库根目录执行 `python3 docs/build.py`，不要在该目录执行旧构建器——它会用旧模板覆盖刚同步好的发布副本，且没有提交记录可回溯。每轮同步统一走 `python3 scripts/sync_site.py`（复制后重读两侧核对字节数与 SHA256，已一致则不重写），不再用手工 `cp`。

## 版本与状态

当前版本 **`0.9.229`**（见 `index.json` 的 `meta`）。机制层按 **7.42**，并已按官方 **7.42a** 回填部分关键改动（大战号角兵种、美杜莎石化凝视时长、亚巴顿无光之盾 CD、斯温神之力量减速抗性、兽王雷肤兽、哈斯卡沸血/牺牲、育母孵化蜘蛛、虚空时间膨胀、PA 窒息之刃/幻影突袭、力丸烟幕、巨魔战斗专注、主宰治疗守卫/剑心犹在、狼群猎手、莉娜腾焰斗篷、6 项天赋、斯嘉蒂之眼/血腥投带）；统计层 `patch_stats.json` 为最近 7 天滚动窗口，覆盖 **7.42 / 7.42a 混合样本**（`patch_purity=mixed`），因此只能回答公开对局胜率与分档，不能当作纯 7.42a 排名。结构完整，基础数值已按公开常量库重建；其余逐项机制数值待 7.42a 改动回填，对位统计 `matchup_stats.json` 的补丁标记仍为 `pending`。第196~198轮在 `tactics.draft.combos` 累计新增 20 套 3 人以上阵容连协（第405轮再补 4 套、第406轮再补 5 套、第407~414轮再补 16 套，累计 45 套）；第199轮复核前 10 套、修正 13 处技能边界与表述，第200轮复核第 11~20 套、修正 10 套/26 字段，连协审计 20/20 完成；第201轮全库质量审查修正 6 套/8 字段（复制墙穿墙顺序、末日不锁物品、大战号角与雷区标记边界），并扩展 `quality_audit.py` 对连协/装备引用/索引计数的校验。第202轮按 7.42a 回填 5 类/32 处：号角改「高级士兵（三路兵营全破后才超级士兵）」、美杜莎石化凝视 4.5/5/5.5、亚巴顿无光之盾 CD 13/11/9/7、斯温神之力量减速抗性 30%，并给审计器加入 7.42a 回归检查；完善进度见 `backlog.json`。 第203轮继续按 7.42a 回填 6 类：9 英雄/12 基础属性字段、14 技能/18 字段、6 项天赋、2 道具（斯嘉蒂 32 全属性、血腥投带 100 生命消耗）、40 条对位理由、审计器新增断言与旧值扫描。第204轮继续回填 10 条技能/12 字段（酒仙雷霆一击、暗影恶魔崩裂禁锢、暗影萨满枷锁、朗戈两栖狂想曲、直升机高射火炮、瘟疫法师死神镰刀、力丸刀光谍影、凯利爪飞掷、幻影长矛手灵幻兵械、电炎绝手龙炎饼干），同步 5 条对位理由，审计器新增 12 条断言与 7 组旧值扫描；完善进度见 `backlog.json`。第205轮继续回填 5 条技能/5 字段（冥魂大帝白骨护卫蓝耗、天涯墨客绝笔伤害、天涯墨客暗绘幻象移速、电炎绝手霹雳铁手蓝耗、亚巴顿凋零迷雾公式）并修正米波分则能成经验惩罚描述（5s→10s），同步 2 条对位理由；完善进度见 `backlog.json`。第206轮补 9 条技能/14 字段（原始兽庞减速抗性、伐木机活性护甲未命中叠层、娜迦海妖鳗鱼皮、天涯墨客缚魂、斯温神之愤怒、维萨吉静如古墓、混沌骑士天劫前进、独行德鲁伊神杖转移、戴泽虚无投影魔晶距离）并将戴泽 10 级天赋由 +125 修正为 +100。第207轮补沙王掘地穿刺神杖与尾螫内圈、变体精灵神杖回声/7.42a 排除清单、安全泡泡幻象护盾口径，并新增幻象护盾推理与同步 9 名英雄基础属性 12 字段；完善进度见 `backlog.json`。第208轮按官方 datafeed 补齐 Muerta 6 条技能（弹无虚发/唤魂/神枪在手/幽魂子弹/越界/超自然）的完整描述与关键数值，并补 Magnus 两极反转描述；新增「虚无=伤害类型置换」推理；完善进度见 `backlog.json`。第209轮按官方 7.42/7.42a datafeed 补齐 10 条核心/先天技能空描述（修补匠部署炮塔、剃刀不稳定电流、破晓熠熠生辉、食人魔傻福、陈狂热者、寒冬飞龙古龙诗集、不朽尸王挽歌犹唱、死亡先知巫术精研、昆卡统帅朗姆酒、潮汐利维坦的渔获），空描述由 26 条降至 16 条；完善进度见 `backlog.json`。 第210轮按官方 7.42/7.42a datafeed 补齐 9 条技能空描述（拉席克大肆污染、暗夜魔王午夜盛宴、神谕者预言、天涯墨客暗绘、直升机侧翼机枪、米波摔扔、冥界亚龙掠食、育母蜘蛛蛛纱陷阱、森海飞霞林渊旅人），并补 16 个可核对字段；空描述由 16 条降至 7 条；完善进度见 `backlog.json`。 第211轮补齐剃刀不稳定电流 1%+1%/级、死亡先知巫术精研 0.5%/级、冥界亚龙掠食 0.24%+0.06%/级三条精确公式；剩余 7 条空描述经官方 datafeed 与 behavior=Hidden 核对后分类为 `meta.non_player_facing`，玩家可见空描述归零；完善进度见 `backlog.json`。 第212轮按 7.42 官方 Muerta datafeed 更正越界魔晶旧口径（魔晶已改为幽魂子弹，旧 30% 技能吸血/2% 永久技能增强属 7.33 遗留），并核实林肯/莲花与决斗交互：林肯在施放时格挡决斗，莲花保留原决斗并反弹形成双向决斗；新增 2 条推理（法术格挡 vs 法术反弹、决斗=有效生命竞赛）。第213轮新增 7.42 物品效能（Item Potency）规则与幻象 on-hit 推理，补大战号角并修正 6 件 7.42 新装备说明；完善进度见 `backlog.json`。 第214轮复核 7.42a 剩余装备：Mage Slayer 3100 与 item_base 一致，补齐 +18% 魔抗/35 物理 DPS/40% 减技能伤害与幻象 20% 效能口径；Guardian Greaves 补 4350/325 生命+200 魔法/45 秒，并明确基础驱散只作用于自身；大战号角统一为三路共 6 座敌方兵营全破才 Mega。新增 3 条推理（卫士胫甲自身驱散、法师克星幻象效能、号角不保证 Mega），推理 102→105。 第215轮按官方 7.42 与 item_base 复核 10 件装备的 cost/attrib：补齐刃甲 2350、赤红甲 3725、蝴蝶 5000、深渊之刃 6150、散夜对剑 4000、巫术之刃 2775、灵魂之瓮 2725、血棘 6250、铁盾 1250、炎阳纹章 2575 的精确数值与作用边界；血棘移除旧暴击口径，改为沉默+60% 伤害结算+50/20 攻击附伤+必中，无暴击、无穿刺。 第216轮按 item_base 的 7.42 基线复核 10 件基础装备的 cost/attrib：黯灭 3500/+55/腐蚀 -6 甲 7 秒/幻象 20% Item Potency；代达罗斯 5200/+88/30% 概率 225%；微光 2150/+20% 魔抗/375 魔法盾；原力 2200/推 600/敌方 850/推力不可驱散；虚灵 5200/+25 全属性/虚化 4 秒/魔法易伤 +30%/CD20；狂战 3900/+50/7.5/2.75/60%/40%；飓风长戟 4550/+130 射程/推 425/5 次 +100 攻速；希瓦 4500/+17 甲/+60 范围/840/30%；魔棒 460/20 充能/15 生命+魔法；玲珑心 5100/+450/+450/+6/20% CDR。

第217轮继续 quality-audit：恐鳌之心确认当前价 5300（7.41f 配方 700→800，旧 5100 属 7.40 条目），并改为常驻 1% 最大生命/秒 + 残血 1.5%/秒、无脱战限制；同时补齐辉耀 4700/+55/25% 闪避/60 灼烧、强袭 5125/1200 光环、撒旦 5050/25% 被动/175% 主动 6 秒、神杖 4200/祝福 5800、动力鞋 1400/+10 属性切换、尤尔 2600/2.5 秒吹风、羊刀 5200/2.8 秒变羊的精确数值与作用边界。

第218轮继续 quality-audit：回填 8 件 purpose 偏短的装备。卫士胫甲 4350/+55 移速/Mend 325 生命+200 魔法/CD45，驱散只清自身且有 44 秒治疗锁；深渊之刃 6150，Overwhelm 175/1.6 秒穿减益免疫并触发 Bash 2.3 秒 CD；赤红甲 3725，Guard 7 秒近战 70/远程 45 + 2% 最大生命；散夜对剑 4000/+16 力/+16 敏/+20 攻速/+10% 移速/+16% 状态抗性；以太之镜 2100/+300 魔法/+2.5 回蓝/+200 施法距离（删除旧 +50 移速）；林肯 4800/+17 全属性，转移或触发都进 14 秒 CD；莲花 3850/5 秒/CD15/900；鱼叉 4700 为双方相向拉扯、远程各 35%，Echo Strike 仅近战可用。

第219轮继续 quality-audit：回填 8 件 purpose 偏短的装备。破天 6000/+35 力/+5 甲/+5 回血/+25% 减速抗性/+20% 治疗增强/+25% 闪避，Disarm 3 秒/500/蓝50/CD15，500 内敌英雄使 CD 加速 125%（每秒减 2.25 秒）；回音战刃 2700/+20 攻/+15 力/+1.75 回蓝，仅近战双击、首击 100% 减速 0.8 秒、第二击不减速、CD5；阿托斯 2250/+15 智/+275 生命，Cripple 1100/2 秒定身+真视/蓝100/CD18，7.42 智力 +12→+15；永恒之盘 3000/+250 生命/+300 魔法，70% 触发强驱散+2.5 秒伤害归零+75% 状态抗性，CD105/125/145/165；血鞭 925/+100 生命/+8 智/+1.25 回蓝，Sling Grenade 1200/1400/300，50 冲击+15/秒×5 秒、30%→15% 减速、生命消耗 100；双蛇杖 5400/+8 力/+8 敏/+20 智/+175 生命，Force 600/蓝150/CD19 并附带 Empower；瑞斯托的虔诚 3800/+8 甲/+1 回蓝，1200 光环 +20% 吸血/+18% 法吸/+18% 伤害；金箍棒 5000/+55 攻/+50 攻速，80% 穿透闪避+70 魔法（幻象30），不是必中。


第220轮继续 quality-audit：回填 8 件 purpose 偏短的装备。否决坠饰 4350/+75 攻/+10 甲，Nullify 900 距离/1800 弹速/4 秒/每 0.2 秒持续驱散并减速 10%/友军强制位移削弱 60%，Nullify 本身不可驱散，但不是治疗削减、也拆不掉戴泽薄葬；远行鞋 2500/+90 移速/TP CD40/不耗卷，2 级 4500/+110/可传友方英雄/2 秒引导；锻星炉 6000/+24 力/+24 敏/+40 智/+6% 法伤/+20% 回蓝，主动 400/0.75 秒/150+15% 最大生命/60 每秒 6 秒/CD24/蓝175，被动 3 秒 60/秒+15% 减速；天堂之戟 2400/+12 力/+4.5 甲/+4.5 回血，Disarm 500/3 秒/CD15/蓝50，仅强驱散、不穿减益免疫，与破天共享 CD；法师克星 3100/+18% 魔抗/+12 攻/+5.5 回血/+2.5 回蓝，3 秒 35 物理/秒+技能伤害 -40%，幻象可继承，debuff 可基本驱散；护足 5950/+45/55 移速/+40 攻/+30 攻速/+10 甲/+5 回血，主动扣 45/秒换 +40 攻/+30 力/+5 甲/相位/20%10% 移速/减速抗性 40→0；号角 0 金/15:00 魔方必掉/全图/三线各一波/高级士兵/6 兵营全破才超级士兵/1 充能/不叠加/背包可用；刃甲 2350/+15 攻/+7 甲，主动 5.5 秒 85%/CD25/蓝25，被动 10+15%，HP removal 不反、多件不叠加。

第221轮继续 quality-audit：回填 8 件 purpose 偏短的装备。撒旦 5050/+25 力/+25 攻/25% 被动/175% 主动 6 秒/CD40，7.41f 后打兵 60%；动力鞋 1400/+25 攻速/+45 远程/+55 近战/+10 属性切换，切属性打断引导；神杖 4200/+10 全属性/+175 生命/+175 魔法，祝福 5800 吃掉后失去属性且不占格；羊刀 5200/+30 智/+8.5 回蓝/800/2.8 秒/CD20/蓝250/移速140，Hex 强驱散可解且不施加 break；辉耀 4700/+55/25% 闪避/650 半径 60 灼烧（幻象35），Roshan 免疫、不叠加、切换不打断引导；林肯 4800/+17 全属性/14 秒格挡/700 转移 14 秒；回音战刃 2700/+20 攻/+15 力/+1.75 回蓝，仅近战双击、首击 100% 减速 0.8 秒、CD5；金箍棒 5000/+55 攻/+50 攻速/80% 穿透+70 魔法（幻象30），不是必中也不提供真视。

第222轮继续 quality-audit：回填 9 件 purpose 偏短的装备。阿托斯 2250/+15 智/+275 生命，Cripple 1100/1900 弹速/2 秒定身+真视/CD18/蓝100（1500 弹速为 7.29 前旧值），真视穿 BKB 而定身不穿；尤尔 2600/+10 智/+2.5 回蓝/+20 移速，Cyclone 550/2.5 秒/CD23/蓝175/落地 50，只可吹敌人/自己/己方幻象，不能吹队友，吹起中断引导且 24 路径阻挡；以太之镜 2100/+200 施法距离/+300 魔法/+2.5 回蓝，7.42 配方 775→600，只加施法距离不加效果范围；铁盾 1250/+3 甲/+175 蓝/+175 生命，Protect 1000/250 物理屏障/7 秒/CD16/蓝60；闪烁匕首 2250/1200/CD15，受伤后 3 秒固定禁用、不可重置，不是只剩 960；鱼叉 4700/+25 攻/+30 力/+15 敏/+2.5 回蓝/+25 近战射程，Draw Forth 700/2000 弹速/1000 最大/35% 远程/0.3 秒/CD19/蓝50，Echo Strike 仅近战 490 攻速/CD5；双蛇杖 5400/+8 力/+8 敏/+20 智/+175 生命/+6 回血/+3 回蓝，Force 600/蓝150/CD19，Empower 对敌 175+40%/对友 200+20%，主动 Force 必定附加且不消耗内部 8 秒 CD；血鞭 925/+100 生命/+8 智/+1.25 回蓝，Sling Grenade 1200/1400/300/50 冲击+75 持续/30→15% 减速/CD30/耗 100 生命；瑞斯托的虔诚 3800/自身 +8 甲/+1 回蓝，1200 光环 +20% 吸血/+18% 法吸/+18% 伤害/+1 回蓝/+2 甲，野怪 12%/3.6%、不叠 Buckler。
第223轮继续 quality-audit：回填 8 件 purpose 偏短的装备。巫术之刃 2775/+40 攻速/+12 智/+1.5 回蓝/+5 甲/+300 弹速，被动 4 秒毒/25% 减速/0.75×智力每秒/该击必中/CD9（7.42 去掉 Orb of Venom，总价不变；幻象不施加、与 Parasma 共享 CD）；莲花 3850/+10 甲/+6.5 回血/+4 回蓝/+250 魔法，Echo Shell 5 秒/CD15/蓝175/900，只做基础驱散且不取消原技能，只能给友方英雄/精神熊/creep-hero（后者不反弹）；蝴蝶 5000/+30 敏/+30 攻速/+30 攻/+30% 闪避，7.42 短棍配方、5450→5000、闪避 35%→30% 且与其他闪避递减；恐鳌之心 5300/+40 力/+1% 最大生命每秒/缺失生命额外 1.5%/秒，无脱战限制、多件只叠 1%、幻象不继承 Behemoth's Blood；强袭 5125/自身 +10 甲/+30 攻速，1200 光环友军/建筑 +5 甲/+30 攻速、敌军/建筑 -5 甲，自身合计 +15/+60，7.42 不再与 Buckler 叠加；永恒之盘 3000/+250 生命/+300 魔法，玩家来源伤害跌破 70% 时强驱散，2.5 秒双向伤害归零 +75% 状态抗性，CD105/125/145/165、初始 6 秒；灵魂之瓮 2725/+10 全属性/+1.75 回蓝/+2 甲，Soul Release 850/8 秒，敌方 4% 当前生命+25/秒且 -70% 治疗，友方 +40/秒，CD10、初始 2 充能、8 跳；卫士胫甲 4350/+55 移速/+5 甲/+150 魔法/+1.0 回蓝，Mend 325 生命+200 魔法/CD45，基础驱散只清自身，44 秒内不会被第二次 Mend 治疗且与梅肯 49 秒锁共享。

第224轮继续 quality-audit：回填 8 件 purpose 偏短的装备。代达罗斯 5200/+88/30% 概率 225% 暴击，期望 +37.5%，多暴击来源同次只取最高倍率且不提供必中；破天 6000/+35 力/+5 甲/+5 回血/+25% 减速抗性/+20% 治疗增幅/+25% 闪避，Disarm 3 秒/500/蓝50/CD15，500 内敌英雄使 CD 加速 125%，只禁普攻、不穿减益免疫；赤红甲 3725/+250 生命/+9 回血/+5 甲，Guard 7 秒/1200，近战 70+2% 最大生命、远程 45+2%，39 秒内不可重复获得、7.42 可驱散，只挡普攻且不影响 creep-hero；刷新球 5000/+14 回血/+7 回蓝，CD180/蓝325，7.41 起只刷新技能冷却与充能、不再刷新物品，冷却仅主背包推进，与刷新碎片共享 CD；散夜对剑 4000/+16 力/+16 敏/+20 攻速/+10% 移速/+16% 状态抗性/+30% 减速抗性/+20% 治疗增幅，Sange 系三属性不叠加、Yasha 系移速不叠加；炎阳纹章 2575/+7 甲/+25 移速/+200 生命/+200 魔法，Shine 7 秒/1000/蓝100/CD16，+5 甲/+60 攻速/+15% 移速/+350 物理盾，自施属性 50%、盾仍 350；玲珑心 5100/+450 生命/+450 魔法/+6 回蓝/+20% CDR，当前无法术吸血、与其它百分比 CDR 乘算；静谧之靴 900/+65 移速/+14 回血，攻击敌方英雄或被任意单位攻击命中进入 13 秒 Respite，移速 40/回血 2，打非英雄单位与未命中不触发。
