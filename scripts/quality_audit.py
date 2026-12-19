#!/usr/bin/env python3
"""知识库一致性审查：结构、引用、重复、计数同步。

用法：python3 scripts/quality_audit.py [--write-report]
输出 data/quality_report.json（可选），退出码 0 表示无 error 级问题。

第 457 轮：末尾接上计数主张软检查 scripts/check_count_claims.py（import 同一份实现，
不复制正则）。报告里恒有一条 count_claims 汇总 info；UNTAGGED / UNRESOLVED 非空时
逐条升为 warn（仍不改 error 与退出码）；报告 counts 加 count_claims 三项。
第 458 轮：再接上页面新鲜度软检查 scripts/check_page_freshness.py（import docs/build.py
的 build_payload() 与页面内联 DATA 逐叶比对，忽略 meta/generated_at）。报告恒有一条
page_freshness 汇总 info 并报分母（顶层键数与叶值数）；有差异逐条 warn；counts 加
page_freshness_diffs / page_freshness_leaves 两项。
第 459 轮：page_freshness 汇总行再接上仓库外发布副本 ../dota2-kb-site/index.html 的
逐字节状态（一致 / 落后 / 未见），副本落后时逐条 warn；counts 加
page_freshness_site_copy_same 一项（true / false / null=副本不存在）。
第 465 轮：page_freshness 汇总行再带上发布副本目录里除 index.html 以外的额外文件
（extras 名单：同目录旧 build.py / template.html，不在 git、不参与比对、执行旧脚本会覆盖
副本），只入 info 不升 warn；counts 加 page_freshness_site_extras 一项（个数，目录不存在为 0）。
第 466 轮：check_script_inventory 再报一条顶层文件分区 info（README 目录树顶行 *.md / *.json
与仓库根实际的 README.md / index.json / backlog.json 双向比对，点文件不在口径内），逐条 warn
沿用同一套；counts 加 top_inventory_undocumented / top_inventory_ghost 两项（20→22 键）。
第 467 轮：check_script_inventory 再报一条顶层目录分区 info（README 目录树顶行以 / 结尾的目录节点行
docs/、schema/、data/、scripts/ 与仓库根实际的非点目录双向比对，隐藏目录 .git 与 __pycache__ 不在口径内），
逐条 warn 沿用同一套；counts 加 top_dirs_inventory_undocumented / top_dirs_inventory_ghost 两项（22→24 键）。
第 468 轮：page_freshness 汇总行再带上 extras 的分类（site_copy.extras_detail 逐件给 name/bytes/sha256
与 kind：与 docs/ 同名记 docs-shadow 并记 same_as_docs，否则记 orphan），同名数与其中字节不同数只入
info 不升 warn；counts 加 page_freshness_site_extras_shadow / page_freshness_site_extras_shadow_differs
两项（24→26 键）。
第 475 轮：check_script_inventory 的 runbook 分区再并入口径说明小节里表格与命令块之外的说明正文
脚本名，只用于幽灵与角色不符核对、不算进满足未提及检查的已提及集合；既有 runbook info 扩写正文提及与
仅正文提及数，counts 加 runbook_prose_mentioned / runbook_prose_only 两项（32→34 键）。
第 483 轮：给本脚本加 --selftest 作为收尾前唯一入口的只读合计自检：先于任何 load() 分支返回，
在进程内依次调用 check_script_inventory.selftest()、check_page_freshness.selftest() 与
sync_site.selftest()，临时关闭字节码写入（sys.dont_write_bytecode）避免生成 __pycache__，
并在执行前后对八个哨兵文件（README、index、backlog、三份报告、仓库页与发布副本）做
SHA256 快照复核；不加载数据、不写报告、不改 counts 键或 info 条数，任一自查套件失败或
任一哨兵文件变动都返回 1。与 --write-report 互斥，先判 --selftest。
第 484 轮：给 --selftest 的聚合器补失败路径自检：把套件映射（suite_specs）、哨兵名单
与根目录（sentinels/root）参数化，默认仍运行真实三支脚本的自检，并把本脚本自身的
selftest() 作为第四套并列；本脚本自检只注入假套件与临时哨兵目录，覆盖异常套件打印
ERROR 后继续跑完其余、非零套件、哨兵被改写/新建/删除、前后同缺席、字节码开关在异常后
恢复、全部套件异常与空套件列表返回 1 等十条用例，全程不碰仓库与真实哨兵。
第 485 轮：把默认套件改为惰性导入（模块导入与取 selftest 都发生在逐套 try 内），
某个模块导入失败只让该套记 ERROR 与退出码 2、其余套件与哨兵复核照常完成，不再整条
--selftest 抛 traceback；抽出 _lazy_selftest() / _default_suite_specs() 供自检注入
假 importer。主审计自检追加八条：导入失败只影响该套且打印 ModuleNotFoundError、
缺 selftest 属性打印 AttributeError、惰性套件只在调用时导入、透传非零返回、默认四套
名单与自身 selftest 身份、诊断输出不含临时目录绝对路径、ERROR 行早于只读复核与汇总、
两套导入失败汇总 0/2 且哨兵复核仍执行；合计八十八条（8+40+22+18），仍不加载数据、
不写报告、不改 counts 34 键与 info 11 条。
第 487 轮：给聚合器补「真实缺失模块」降级演练与四套用例总数汇总：自检用未注入 importer 的
真实缺失模块名走默认 import 路径，确认 ModuleNotFoundError 落进逐套 try、其余套件与哨兵
照常完成；聚合器逐套捕获标准输出并解析末行 `selftest N/M passed`，把四套实际用例数相加
打印 `selftest-cases` 汇总行（无计数行的假套件省略），任一套通过数小于总数时即使该套返回 0
也判失败返回 1；主审计自检追加六条：真实缺失模块诊断、诊断不含仓库根与临时绝对路径、
两套计数相加、部分失败计数、计数不符强制失败、无计数行省略汇总；主审计十八条→二十四条，
四套合计九十五条→一百零一条，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。
第 488 轮：把真实导入演练从「模块名不存在」扩到临时 sys.path 里的真实坏模块文件：在自动
清理的临时目录写三个 .py 夹具（缺 selftest 属性、导入期抛 RuntimeError、selftest 为不可
调用整数），临时插入 sys.path 并清掉同名 sys.modules 后走默认 importer，验证缺属性
AttributeError、导入期非 ModuleNotFoundError 异常与调用期 TypeError 都落进逐套 try、该套
记退出码 2、其余套件与哨兵复核照常、错误行在只读行与汇总前且输出不含仓库根或临时路径；
finally 移除临时 sys.path 项并清理模块缓存，再断言没有生成 __pycache__（字节码开关对真实
导入生效）；主审计自检追加六条至三十条，四套合计一百零七条，仍不加载数据、不写报告、
不改 counts 34 键与 info 11 条。
第 490 轮：把路径卫生断言从各用例里散落的子串判断收拢为 _path_leaks(text, paths)：按传入
顺序返回诊断文本里出现的路径针（去重、跳过空值），既有三处路径卫生检查改用它，使同一
守卫同时被正向日常用例和新增负例覆盖。自检再追加六条：故意把仓库根绝对路径、临时目录
与多个路径针注入文本，断言 _path_leaks 返回非空且按针顺序去重；干净文本与正常套件输出
返回空表；构造会打印临时绝对路径的假套件走完整聚合器，确认注入泄漏后守卫确实变红而非
永不报警。主审计自检三十条→三十六条，四套合计一百一十七条，仍不加载数据、不写报告、
不改 counts 34 键与 info 11 条，终值 0.9.218、页面叶值 76,354。
第 491 轮：把聚合器的真实导入失败演练再补「包导入」与「语法错误」两条分支：新增
_exception_summary(exc, base=None) 把仓库根、临时根与异常自带的绝对 filename 替换为
<file> 占位符并把换行压成单行，逐套 ERROR 行改用它输出，避免 SyntaxError 或自定义异常
文本泄露绝对路径；自检在临时目录再写包夹具（__init__.py 顶层抛 RuntimeError；包
__init__.py 相对导入子模块而子模块顶层抛 RuntimeError）与语法错误 .py 夹具，走默认
importer 验证两类失败都落进逐套 try、该套记退出码 2、其余套件与哨兵照常、诊断不含
仓库根或临时路径且顺序不变；同一轮追加六条用例：包初始化异常、包内子模块导入异常、
语法错误模块、三类混合顺序与路径卫生、异常摘要占位与单行、包与语法夹具清理后无
__pycache__。主审计自检三十六条→四十二条，四套合计 11+42+28+42=123 条，仍不加载
数据、不写报告、不改 counts 34 键与 info 11 条，终值 0.9.219、页面叶值 76,408。
第 492 轮：路径卫生守卫 _path_leaks 再补「路径针互为前缀」的命中集合与顺序用例：短针是
长针的前缀时，含长针文本按传入顺序返回两针（短先/长先各一条），只含短针文本不误报长针，
重复针与空串并存时仍按首次出现顺序去重；同一短前缀下多个兄弟长针仍按传入顺序全部返回；
再让打印长针路径的假套件走完整聚合链路，确认聚合输出按传入顺序命中短针与长针且对仓库根
保持干净。主审计自检四十二条→四十八条，四套合计 11+42+28+48=129 条，仍不加载数据、
不写报告、不改 counts 34 键与 info 11 条，终值 0.9.220、页面叶值 76,462。
第 493 轮：给本脚本 --write-report 的写入加与 check_page_freshness 同口径的写后重读校验
（write_report()：写入后重读并解析 JSON、与内存 report 比较；0 成功、1 写后读取/解析失败或
内容不一致、2 写入失败；诊断用稳定相对标签 data/quality_report.json 与异常类型名，不泄露
临时路径）。main() 在 --write-report 校验失败时仍打印报告 JSON，但以该非零码替代原返回码；
主审计自检四十八条→五十一条（临时文件写后可回读且不写结尾换行、坏目录写入返 2、注入
reader 抛 PermissionError 返 1 且文件完整保留、注入改值与坏 JSON 分别报不一致/解析失败返 1），
四套合计 11+45+28+51=135 条，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。
第 495 轮：把 check_leveling_budget.py 纳入默认自检套件：该脚本新增 write_report() 写后重读
校验与五条临时目录自检（回读成功与坏目录返 2、注入 reader 权限失败返 1 且保留文件、改值与
坏 JSON 分别返 1、含元组报告按 JSON 形状规范化后比较），默认套件由四套变五套（脚本清单、
加点预算、页面新鲜度、发布副本同步、主审计自身），合计 14+5+45+28+51=143 条；默认名单
自检改为五组并断言本脚本 selftest 在末位。
第 496 轮：把最后两支 --write-report 脚本 check_count_claims.py 与 audit_skill_plans.py 纳入默认
自检套件：两支各新增 write_report() 写后重读校验（成功 0、写后读取/解析失败或内容不一致 1 且保留
文件、写入 OSError 2；诊断只用稳定相对标签与异常类型名，audit_skill_plans 的成功行也只写相对标签）
与五条临时目录自检（回读成功与坏目录返 2、注入 reader 权限失败返 1 且保留文件、改值返 1、坏 JSON
返 1、嵌套/OrderedDict 报告按 JSON 形状回读成功），main 先判 --selftest 并在 --write-report 下以
非零校验码覆盖普通返回码；默认套件由五套变七套（脚本清单、计数主张、加点方案审查、加点预算、
页面新鲜度、发布副本同步、主审计自身），合计 14+5+5+5+45+28+51=153 条；默认名单自检改为七组
并断言本脚本 selftest 仍在末位。
第 497 轮：给路径卫生守卫 _path_leaks 补路径词边界语义：针后不能紧跟字母、数字、下划线、
连字符或点，但允许斜杠继续命中子路径与空白/引号/括号/冒号等分隔符；针前不能是路径名字符，
以免把嵌在更长路径尾部的同名目录误判。这样 /tmp/foo 不再命中同名前缀兄弟目录
/tmp/foo-extra、/tmp/foo2、/tmp/foo_bak 或 /tmp/foo.py，也不命中 /prefix/tmp/foo，但继续
命中 /tmp/foo/sub/file.py、带分隔符的 /tmp/foo 以及 492 轮既有短前缀针场景。主审计自检
追加六条：兄弟目录连字符后缀不命中、多种名字续写后缀不命中、子路径与分隔符精确命中仍报、
嵌在更长路径尾部不命中、兄弟针与真实路径并存时只报真实命中且保持针顺序、聚合输出里只含
兄弟路径保持干净而含真实父路径子文件时变红；主审计自检五十一条→五十七条，七套合计
14+5+5+5+45+28+57=159 条，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。
第 500 轮：给本脚本自己的 write_report() 三类失败诊断也接上与第 499 轮其余六支脚本一致的
净化异常摘要：写报告失败、写后校验读取失败、写后校验解析失败三行由「<label> (<Type>)」改为
「<label> (<Type>: <摘要>)」，base 取目标报告路径的所在目录，直接复用同文件既有的
_exception_summary()（不新增模块、不改 0/1/2 返回码、不改写后校验不一致行的精确标签）。
主审计自检五十七条→五十八条，在向 write_report 注入多行 PermissionError（消息含临时目录与
其下 sub/x 子路径）、把目标路径设为目录触发 IsADirectoryError、以及注入坏 JSON 触发解析失败
三种场景后，断言三类诊断各只有一行、保留异常类型名与净化摘要、并把临时目录、其 abspath
与仓库根交给 _path_leaks 校验为空表；七套合计 16+7+7+7+47+30+58=172 条，仍不加载数据、
不写报告、不改 counts 34 键与 info 11 条。

第 501 轮：在 _path_leaks 文档串补明边界拒绝后继续扫描，并在主审计 selftest 的路径卫生组末尾
追加一条 hygiene-guard-resumes-after-rejected-boundary-hits：单针 td 先在 td-extra 后缀与
/data+td 嵌入前缀两次被拒，随后在真实 td/sub/x 子路径命中，断言 _path_leaks 返回 [td]；主审计
自检五十八条→五十九条，七套合计 17+8+8+8+48+31+59=179 条，仍不加载数据、不写报告、不改
counts 34 键与 info 11 条。

第 502 轮：给真实坏模块文件演练再补一类「模块导入成功但 selftest() 调用期抛 RuntimeError」夹具
qa_bad_callraise_502，走默认 importer 验证调用期 RuntimeError 落进逐套 try、该套记退出码 2、
其余套件与哨兵照常、ERROR 行保留异常类型与消息且输出不含仓库根或临时路径；主审计自检
五十九条→六十条，七套合计 17+8+8+8+48+31+60=180 条，仍不加载数据、不写报告、不改
counts 34 键与 info 11 条。

第 503 轮：在临时 sys.path 夹具元组追加第二个调用期异常模块 qa_bad_callraise2_503（顶层定义
selftest() 并在调用时抛 ValueError），新增 real-module-consecutive-call-time-exceptions-aggregate-counts
用例，一次传入两个调用期异常套件与 good 套件，验证两套都记退出码 2、两条 ERROR 按顺序先于只读
PASS 与汇总行、汇总为 1/3 suites passed (real_callraise=2, real_callraise2=2, good=0)，且输出路径
卫生干净；主审计自检六十条→六十一条，七套合计 17+8+8+8+48+31+61=181 条，仍不加载数据、
不写报告、不改 counts 34 键与 info 11 条。

第 505 轮：主审计虽有 _path_leaks 直接注入探针与打印临时路径假套件用例，但缺一条「假套件
记录行里嵌入仓库根、走完整聚合输出后再由同一组输出卫生守卫复核」的套内注入正向探针：
新增 output-hygiene-guard-turns-red-on-injected-repo-line-in-suite-output，构造打印
ROOT/README.md 的假套件，断言聚合返回 1、输出含该套 ERROR 行且 _path_leaks(out, (ROOT,))
严格等于 [ROOT]，同时干净 good 套件输出对 (ROOT, td, abs_td) 仍为空表；主审计自检
六十一条→六十二条，七套合计 18+9+9+9+49+32+62=188 条，仍不加载数据、不写报告、不改
counts 34 键与 info 11 条。

第 506 轮：假套件记录行注入仓库根用例已有，但缺临时目录注入对照：新增
output-hygiene-guard-turns-red-on-injected-temp-line-in-suite-output，构造打印
td/x.json 记录行并返回 0 的假套件走完整聚合输出，断言聚合返回 0、输出保留该行且
_path_leaks(out, (td, abs_td)) 为 [td]、对 (ROOT,) 为空表，干净 good 套件输出对三针仍为
空表；主审计自检六十二条→六十三条，七套合计 18+10+10+10+49+32+63=192 条，仍不加载
数据、不写报告、不改 counts 34 键与 info 11 条。

第 507 轮：主审计已有仓库根与临时目录各自的假套件记录行注入用例，但缺同一假套件输出
同时含两条记录行时的双针遍历顺序对照。新增
output-hygiene-guard-turns-red-on-injected-dual-lines-needle-order：假套件依次打印
td/x.json 与 ROOT/README.md 两条 PASS 记录行并返回 0，走完整聚合输出后按
(ROOT, td, abs_td) 针表断言返回 [ROOT, td]、按 (td, ROOT, abs_td) 断言返回 [td, ROOT]，
干净 good 套件对三针仍为空表；主审计自检六十三条→六十四条。其余三支脚本
check_script_inventory、check_page_freshness 与 sync_site 的独立 "probe " 注入文本
同轮改拼实际记录行通道并各补一条双针保序用例，自检 18→19、49→50、32→33，七套合计
19+10+10+10+50+33+64=196 条，仍不加载数据、不写报告、不改 counts 34 键与 info 11 条。

第 508 轮：把七套自检用例汇总写入独立收尾核对报告 data/selftest_summary_report.json：
--write-selftest-report 在逐套运行与只读哨兵复核后写出 generated_by、逐套 name/cases_passed/
cases_total/has_cases/returncode、suite_passed/suite_total、case_passed/case_total/case_suites、
readonly_unchanged/readonly_total 与 ok，并写后重读解析 JSON 逐值比较；写入失败返回 2、
写后校验失败返回 1、自检失败仍返回 1，成功时打印相对标签 selftest-report ->。
--selftest 仍只读不写报告、不改 counts 34 键与 info 11 条。主审计自检追加两条临时目录用例：
汇总报告记录两套（2/2 与 1/2）的套件/用例计数与 ok:false，以及坏目录写入返回 2、诊断单行含
五套合计 19+10+10+10+50+33+66=198 条。

第 509 轮：把第 508 轮写出的独立收尾核对报告 data/selftest_summary_report.json 纳入主审计收尾一致性软检查：
新增 _selftest_summary_problems() 校验逐套 name/cases_passed/cases_total/has_cases/returncode、唯一性、
套件/用例/只读哨兵汇总与 ok 公式；_selftest_summary_drift() 逐字段与逐套比对已存报告与实时汇总；
_selftest_summary_report_check() 读取报告（读取/解析失败用相对标签与净化摘要，不泄露临时路径）并执行
内部一致性与实时比对，报告 ok 不为 true 或存在差异时列为问题；main() 在主审计本体末尾以临时目录调用
_run_selftest_all(summary_path=...) 捕获标准输出取得实时汇总，与磁盘报告核对后固定追加一条
selftest_summary 常驻 info，逐条问题升 warn 不判 error，counts 新增 selftest_summary_ok/suites/cases/problems
四键（34→38 键，info 11→12 条）。主审计 selftest() 追加两条临时目录与纯内存用例：内部一致与实时相等
通过、篡改汇总或逐套计数报差异；缺失与坏 JSON 报告返回相对诊断且不泄露临时目录或仓库根。主审计自检
66→68 条，七套合计 19+10+10+10+50+33+68=200 条；--selftest 仍只读，不改报告与八件哨兵。

第 510 轮：把三份实时重算软检查报告（count_claim_report / page_freshness_report / script_inventory_report）
落盘一致性纳入收尾检查：CLOSING_REPORT_SPECS 与 _closing_report_drift/_closing_report_check/_closing_reports_check
按顶层键并集比对缺键/多键/值差，缺失/坏 JSON/非对象/缺实时结果 fail-closed，追加 closing_reports 常驻 info
与四个 counts 键（counts 38→42 键、info 12→13 条），主审计自检 68→70 条、七套合计 202 条。

第 511 轮：把 data/leveling_budget_report.json 与 data/skill_plan_audit.json 也纳入主审计收尾一致性软检查：
audit_skill_plans.py 与 check_leveling_budget.py 各自把 main() 里的报告计算抽成只算不写盘、不打印的
build_report()（默认读真实 data/，可选夹具参数供自检注入），主审计 main() 在收尾直接调用两份实时重算结果，
CLOSING_REPORT_SPECS 由三份扩到五份（追加 leveling_budget_report、skill_plan_audit），closing_reports info
改报五份与五个顶层键，接入失败按原样记 error、缺实时结果由 _closing_report_check 记 warn 不判 error；
第 512 轮：把五份收尾软检查报告的收尾一致性检查从仅比对顶层键值扩展出关键分母字段的语义校验：
新增 _closing_report_semantics() 针对每份报告校验非负整数类型、集合差与分项计数对应、分类计数之和不变量、
截断上限、站点副本 same 与字节/SHA256 一致性、注释与 runbook 算术、加点与加点方案的分母守恒；_closing_report_check
在实时比对外追加语义问题并把 semantic 标出，_closing_reports_check 汇总 semantic 份数，main() 的 closing_reports info
报语义问题数并在 counts 增 closing_reports_semantic 一键（counts 42→43 键、info 仍 13 条）；主审计自检补三条
语义校验用例（五份基准通过、逐份改坏分母被拦下、类型错误与缺实时并存仍报语义且诊断无绝对路径），70→73 条，
七套合计 19+11+10+10+50+33+73=207 条。

第 515 轮：三支写报告脚本（audit_skill_plans / check_count_claims / check_leveling_budget）的写报告失败与重读失败输出
此前只对捕获文本做空表断言；三支各补一条 write-report-failure-channel-turns-red-on-injected-report-line 用例，把真实失败
输出拼成通道后再注入含 REPORT_REL 与绝对路径的同格式诊断行，验证单针与双针保序命中；主审计追加一条
write-report-failure-channels-are-probed-through-real-module-outputs，直接加载六支带 write_report() 的脚本在临时目录
真实触发写入失败与重读失败并检查输出单行、含相对报告路径、干净为空表，再在真实失败通道上注入临时目录/仓库根诊断行
断言守卫命中与保序；写报告失败路径探针说明同步补进三支脚本 docstring 与 README 口径表。主审计自检 78→79 条，
七套合计 19+11+12+12+50+33+79=216 条。

第 516 轮：评估把收尾报告语义清单与 schema/knowledge-schema.json 做文档互证后维持二者边界不变（schema 只契约
核心数据文件，收尾报告字段由本文件清单负责）；转而补齐 CLOSING_SEMANTIC_FIELD_RULES 的覆盖缺口：从五十六条扩为
一百二十四条，覆盖五份报告全部顶层键、site_copy、data/docs/schema/top/top_dirs、annotations、runbook 的所有子键；
_SEM_FIELD_MESSAGES 与 _sem_value_matches_rule 新增 str、nullable_str、nullable_nonneg_int、nullable_bool、dict_list
五类类型。主审计 selftest 追加两条：closing-semantics-field-manifest-covers-top-level-fixed-containers-and-types 验证
顶层键与固定容器键全覆盖且类型标签与规则总数吻合，closing-semantics-required-field-rules-reject-deleted-keys 对全部
一百零九条非可空字段规则逐条删键并断言对应诊断；主审计自检 79→81 条，七套合计 19+11+12+12+50+33+81=218 条。

第 517 轮：补齐收尾报告条件分支语义覆盖：CLOSING_SEMANTIC_RELATIONS 由 35 条扩为 41 条，新增
extras_detail 逐项固定键/字段类型与 kind 枚举、extras/extras_detail 名字严格升序且不重复、
docs-shadow 分支路径/字节/SHA256 与 same_as_docs 指纹一致、orphan 分支四字段全 null、
site_copy.present 为假时不带非空指纹/same、missing-page/unparsable-page 分支汇总清零六条关系；
主审计 selftest 追加两条：用 check_page_freshness.build_report() 真实构造同字节、副本缺失（有/无额外文件）、
副本落后、仓库页缺失、不可解析页六种条件分支报告并断言语义零问题；构造 script_inventory 顶层与七个子分区
parse_error 非空、annotations/runbook parse_error 非空且 ok 为假的条件分支并断言语义零问题；主审计自检
81→83 条，七套合计 19+11+12+12+50+33+83=220 条。

第 518 轮：把另外两份软检查的非默认分支补进语义校验：CLOSING_SEMANTIC_RELATIONS 由 41 条扩为 48 条，新增
count_claim 的 untagged 九键与 status 恒为 UNTAGGED、name_claims 六键与 status 三分类、page 的 site/repo
指纹 64 位小写十六进制、leveling 的 errors 三元字符串与阶段属 L1/L2/L3、variant 描述里的 4 档个数等于
档位表内值为 4 的技能数且档位表之和为 14 每值 1~4、skill_plan 的 legacy_heroes 严格升序不重复、
errors/warnings 恰好三键对象七条关系；主审计 selftest 追加两条：用 check_leveling_budget.build_report()
与 audit_skill_plans.build_report() 真实输出断言语义零问题且与磁盘报告一致；用合法非默认分支夹具断言接受，
用大写指纹、缺键 untagged、错枚举 name_claims、描述与档位表不一致、legacy 乱序、detail 非字符串六种漂移
断言拒绝。同时把自检里的合法样例（site/repo 指纹与 variant 档位表）改成真合法；主审计自检 83→85 条，
七套合计 19+11+12+12+50+33+85=222 条。
第 519 轮：把计数主张报告的键集与条目形状补进语义校验：CLOSING_SEMANTIC_RELATIONS 由 48 条扩为 53 条，
新增 claims_by_source 键集与顺序恰为六源（tactics/inference/index/readme/matchups/items）、counts 键集与
顺序恰为 OK/SNAPSHOT/UNTAGGED、actual 键须为九个固定键或「板块.<checks|principles|branches|combos>」且
九固定键齐全、unresolved 每项为 [源名, 路径, 原文, 整数] 四元且源名属六源白名单、name_claims 每项 path
以 .name 结尾五条关系；主审计 selftest 追加两条：用 check_count_claims.build_report() 真实输出断言键契约
零误报且与磁盘报告一致；用合法报告断言接受，用多源键、多状态键、伪 actual 键、缺固定键、三元 unresolved、
越界源名、name_claims 无后缀七种漂移断言拒绝。同时把自检共用的合法夹具（actual 九固定键、六源、三分类）
按新契约整体重建；主审计自检 85→87 条，七套合计 19+11+12+12+50+33+87=224 条。
第 520 轮：把页面新鲜度报告的 diffs 条目形状补进语义校验：CLOSING_SEMANTIC_RELATIONS 由 53 条扩为 58 条，
新增每条差异恰含 path/kind/page/fresh 四键且按此顺序、kind 属 value/type/missing-in-page/extra-in-page/
length/missing-page/unparsable-page 七种、空值侧按 kind 固定（missing-in-page 的 page 为 null、
extra-in-page 的 fresh 为 null、失败根条目 path 为空串且 fresh 为 null，其余文本侧非空）、value/type 两端为
非空字符串而 length 两端为非负整数且四类 path 非空、出现 missing-page/unparsable-page 时 diff_count 必为 1
且 diffs 仅一条五条关系；主审计 selftest 追加两条：用 check_page_freshness.build_report() 真实输出加含五种
逐叶 kind 与两种失败根条目的完整夹具断言形状零误报（只查形状、不比对磁盘报告，避免页面刷新周期里的陈旧误判）；用合法报告断言接受，用多一个键、未知 kind、
missing-in-page 的 page 非空、extra-in-page 的 fresh 非空、length 两端写成字符串、value 的 path 为空、
失败根条目 path 非空七种漂移断言拒绝。同时确认关系矩阵里用字符串占位 diffs 只能命中条数类断言、不能代表
条目形状合法；主审计自检 87→89 条，七套合计 19+11+12+12+50+33+89=226 条。
第 521 轮：把计数主张报告 name_claims 的跨字段契约补进语义校验：CLOSING_SEMANTIC_RELATIONS 由 58 条扩为 63 条，
新增 path 形如「.<板块>.<字段>[<序号>].name」或「.<字段>[<序号>].name」、owner 须为 actual 映射里已有的清单名、
actual 须等于 actual[owner] 且只有自指判定类清单（teamfight.checks / support_vision.checks）带「判定类」时
允许少 1、status 为 OK 当且仅当 n 等于 actual、claim 原文里须出现等于 n 的整数五条关系；主审计 selftest
追加两条：用 check_count_claims.build_report() 真实输出断言零误报并另造含自指判定类条目、快照条目与固定清单
条目的夹具断言接受；用合法报告接受加八种跨字段漂移（owner 不在 actual、actual 差 2、非自指清单挪用少 1、
自指清单缺「判定类」仍少 1、status 与 n/actual 比较不符两种、claim 无对应整数、path 序号缺方括号）断言拒绝。
主审计自检 89→91 条，七套合计 19+11+12+12+50+33+91=228 条。
第 522 轮：修正脚本清单报告三处写错的字段类型契约并补齐诊断条目跨字段关系：check_script_inventory.py 的
_annotations() 把 prefix_unknown 记为 {"file","prefix"}、prefix_scope_invalid 记为
{"file","prefix","scope"}，_runbook_partition() 把 role_mismatch 记为 {"file","role"}（脚本未带职责前缀时
role 可为 null），三者在 CLOSING_SEMANTIC_FIELD_RULES 里却误登记为 str_list；真实报告三个清单都是空数组，
空数组同时满足 str_list 与 dict_list，掩盖了类型错配（而 quality_audit 自己的告警打印一直按对象取键），
本轮把三条字段规则改为 dict_list。CLOSING_SEMANTIC_RELATIONS 由 63 条扩为 69 条，新增 prefix_unknown 每项
恰含 file/prefix 两字符串键且按此顺序、prefix_scope_invalid 每项恰含 file/prefix/scope 三键（file/prefix 为字符串、scope 为字符串或 null）、
runbook.role_mismatch 每项恰含 file/role 两键且 file 为字符串、role 为字符串或 null、prefix_counts 键须按
字典序严格升序且属职责前缀词表、runbook.ghost 须等于 all_mentioned 中不在顶层 actual 的项、counts 键集与
顺序须恰为固定 37 键六条关系；主审计 selftest 追加两条：用 check_script_inventory.build_report() 真实输出
断言零误报，另造含未知前缀、作用域不符、角色不符（role 为 null）与非空 prefix_counts 的富夹具断言接受；
用合法夹具接受加七种漂移（三清单条目缺键/错类型、prefix_counts 键序倒置与未知前缀、runbook.ghost 不按
actual 计算、counts 键序交换）断言拒绝，并断言旧 str_list 写法（prefix_unknown 为字符串数组）已改为报
「须为对象数组」。主审计自检 91→93 条，七套合计 19+11+12+12+50+33+93=230 条。

第 523 轮：审计 skill_plan_audit 报告与 audit_skill_plans.build_report() 的字段契约：errors/warnings 条目此前只用
set(item) 判三键存在，既不管键序也不管空串与 check 取值；data_gaps 条目此前只判 hero/skill 为字符串，允许夹带
多余键且不查 hero 顺序与组合重复；counts 此前只查值为非负整数，键序互换或多键均发现不了；报告顶层八键也无键序
契约。由于收尾漂移比较用 dict 相等（忽略对象键序），键序漂移只能靠语义层拦住。本轮新增 _SEM_SKILL_TOP_KEYS、
_SEM_SKILL_MESSAGE_KEYS、_SEM_SKILL_GAP_KEYS、_SEM_SKILL_COUNT_KEYS 与 21 项 _SEM_SKILL_CHECK_NAMES 白名单，
CLOSING_SEMANTIC_RELATIONS 由 69 条扩为 75 条（顶层八键键序、errors/warnings 条目键序与非空、check 白名单、
data_gaps 恰含 hero/skill 两非空键、data_gaps 的 hero 非降序且组合不重复、counts 键序 heroes/plans）；
主审计 selftest 追加两条：用 audit_skill_plans.build_report() 真实输出断言零误报并核对顶层与 counts 键序，另造
含双错误双警告、跨英雄 data_gaps 的富夹具断言接受；用合法夹具接受加八种漂移（顶层键序、errors 键序、warnings
未知检查项、空 detail、data_gaps 多键、hero 降序、组合重复、counts 键序交换）断言拒绝。主审计自检 93→95 条，
七套合计 19+11+12+12+50+33+95=232 条。

第 524 轮：审计 leveling_budget_report 报告与 check_leveling_budget.build_report() 的字段契约：旧校验只查顶层五键类型、
error_count/variant_count 等于列表长度、errors 三元为字符串且阶段属 L1/L2/L3、variants 三元形状与「4档技能 N 个」计数，
没有锁顶层键序、errors 空字符串、errors 的 hero 顺序、同英雄错误阶段组合、variants 的 slug 顺序与重复以及 variant 字段非空。
build_report() 以字面量按固定五键返回；外层 for slug in sorted(hb) 使 errors 的 hero 非降序；单英雄在 L1/L2 后 continue，
L3a 越档循环后 continue、L3b 只追加一条，故同 hero 阶段全同且多条时只能全为 L3；variants 仅对无错且 4 档数≠3 的英雄追加，
slug 必严格升序且不重复。本轮新增 _SEM_LEVELING_TOP_KEYS，CLOSING_SEMANTIC_RELATIONS 由 75 条扩为 81 条
（leveling-toplevel-keys-order、leveling-error-fields-nonempty、leveling-errors-sorted-by-hero、leveling-error-stage-per-hero、
leveling-variants-sorted-unique、leveling-variant-fields-nonempty）；主审计 selftest 追加两条：用 check_leveling_budget.build_report()
真实输出断言零误报并核对顶层键序与 variant slug 升序，另造含两条同英雄 L3 错误、跨英雄 L1/L3 错误和双变体的富夹具断言接受；
用合法夹具接受加八种漂移（顶层键序交换、空说明、hero 降序、同英雄混阶段、同英雄双 L1、variant 逆序、slug 重复、空白档位键）
断言拒绝。主审计自检 95→97 条，七套合计 19+11+12+12+50+33+97=234 条。

第 525 轮：审计 count_claim_report 与 page_freshness_report 的顶层/容器键序契约。计数报告顶层十键按字面量顺序构造，
actual 先按 BLOCKS 遍历各板块的 checks/principles/branches/combos 键再追加九个固定键，untagged 条目九键与
name_claims 条目六键都由固定字面量构造；页面报告顶层先按固定十键构造，解析成功后才在末尾追加 page_chars；
site_copy 先放 path/dir/present/extras，再填 extras_detail，仅在副本存在时按序追加四个指纹键与 same；
extras_detail 每项按 classify_extra 的固定八键构造。由于收尾漂移比较用 dict 相等（忽略键序），这些键序漂移
只能由语义层拦截。本轮新增 _SEM_COUNT_TOP_KEYS、_SEM_COUNT_ACTUAL_KEYS、_SEM_COUNT_CLAIM_KEYS、
_SEM_COUNT_NAME_CLAIM_KEYS、_SEM_PAGE_TOP_BASE_KEYS、_SEM_PAGE_SITE_BASE_KEYS、_SEM_PAGE_SITE_FULL_KEYS、
_SEM_PAGE_EXTRA_KEYS，CLOSING_SEMANTIC_RELATIONS 由 81 条扩为 88 条（count-toplevel-keys-order、
count-actual-keys-order、count-untagged-entry-key-order、count-name-claims-entry-key-order、
page-toplevel-keys-order、page-site-copy-keys-order、page-extras-detail-entry-key-order）；主审计 selftest
追加两条：用 check_count_claims.build_report() 与 check_page_freshness.build_report() 真实输出断言零误报并核对
顶层/容器键序，另造含 block keys、untagged 与 name_claims 条目、site_copy 两个指纹项与 extras_detail 双分类
的富夹具断言接受；用合法夹具接受加七种键序漂移断言拒绝。主审计自检 97→99 条，七套合计
19+11+12+12+50+33+99=236 条。

第 526 轮：审计 script_inventory_report 的顶层/分区/子报告键序与 runbook 契约。check_script_inventory.build_report()
顶层按字面量固定十七键，五个子树分区（data/docs/schema/top/top_dirs）均由 _partition/_top_partition/_top_dirs_partition
按 section/parse_error/documented/actual/undocumented/ghost/ok 七键构造；_annotations() 正常与 no-tree-block 提前返回
都是固定十四键；_runbook_partition() 固定十一键；generated_by/readme/section 是固定报告身份常量；runbook.expected
由 sorted(actual 中职责属运行手册三类的脚本) 生成故严格升序去重；runbook.role_mismatch 只收录实际脚本中职责不在
审计/软检查/收尾同步三类内的项，故非空 role 必不属该三类。本轮新增 _SEM_INVENTORY_TOP_KEYS、
_SEM_INVENTORY_PART_KEYS、_SEM_INVENTORY_ANNO_KEYS、_SEM_INVENTORY_RUNBOOK_KEYS、_SEM_INVENTORY_RUNBOOK_ROLES，
CLOSING_SEMANTIC_RELATIONS 由 88 条扩为 95 条（inventory-toplevel-keys-order、inventory-partition-keys-order、
inventory-annotations-keys-order、inventory-runbook-keys-order、inventory-toplevel-identity-constants、
inventory-runbook-expected-sorted-unique、inventory-runbook-role-mismatch-outside-runbook-roles）；
主审计 selftest 追加两条：用 check_script_inventory.build_report() 真实输出断言零误报并核对全层键序及无树块分支
annotations 键序，另造含异常前缀/幽灵 runbook/非手册职责 role_mismatch 的富夹具断言接受；用合法夹具接受加七种
漂移断言拒绝。主审计自检 99→101 条，七套合计 19+11+12+12+50+33+101=238 条。

第 527 轮：补 script_inventory_report 的 annotations 异常清单与 runbook 诊断清单跨字段语义。
_annotations() 的 uncommented/prefix_missing/prefix_unknown.file 分属互斥分支且单条文件只记一次，
prefix_scope_invalid 的 file 也唯一且必来自「合法前缀但越作用域」的文件、其前缀计入 prefix_counts；
prefix_unknown 的前缀必不在职责词表与 prefix_counts 中；prefix_scope_invalid 的前缀必属十五词词表
且不在该 scope 对应 SCOPE_ROLES 允许集合内（scope 为 null 时按空集）、scope 为 null 或五作用域之一；
prefix_counts 每个值必为正整数。runbook.mentioned 与 prose_mentioned 由去重追加生成、必无重复；
role_mismatch 由遍历 all_mentioned 中属于 actual 且职责不符的项生成，故 file 唯一、必属 actual 与
all_mentioned、顺序须与 all_mentioned 一致，且非空 role 必属十五职责前缀词表（并与上一轮「不属运行
手册三类」合取）。本轮新增 _SEM_INVENTORY_SCOPE_ROLES，CLOSING_SEMANTIC_RELATIONS 由 95 条扩为 103 条
（inventory-annotations-excluded-files-unique-disjoint、inventory-annotations-prefix-unknown-outside-role-words、
inventory-annotations-scope-invalid-files-and-prefix-counts、inventory-annotations-scope-invalid-prefix-scope-mismatch、
inventory-annotations-prefix-counts-positive、inventory-runbook-mentioned-unique、
inventory-runbook-role-mismatch-files-in-actual-and-mentioned、inventory-runbook-role-mismatch-role-in-prefix-words）；
主审计 selftest 追加两条：用 check_script_inventory.build_report() 与含四类注释异常的富夹具验证零误报，
再用九种清单关系漂移验证拒绝。主审计自检 101→103 条，七套合计 19+11+12+12+50+33+103=240 条。

第 528 轮：复核 schema/knowledge-schema.json 与核心数据字段的只读契约漂移并补齐描述：
item.properties 从 9 项补到 18 项（与 items[] 实际字段并集一致，含 cost/cost_source/cost_note/status/
patch_added/patch_note/patch_removed/replaced_by_hint/verified_note），matchup 删除不存在的 source 属性并
把 basis 八类设为 required，tactic_timing 删幽灵 source 并补 premises，patch_stats_hero 补 delta_vs_50，hero_build 补
skill_plan 七键结构；schema 顶层 description 写明六类核心定义与 quality_audit 只读核验方式。主审计新增
_schema_contract_issues() 与顶层固定键 _SCHEMA_TOP_KEYS、_SCHEMA_CONTRACT_SPECS：逐个定义核验 required
字段在实际条目全部命中、实际字段并集无未声明键、schema 属性无幽灵字段，matchup.basis 须在八类 enum 内，
item.counter_targets 条目须含 required 四键且 basis 属八类 enum；接入主审计后新增 schema_contract 汇总
info 与 counts 两键（schema_contract_definitions=6、schema_contract_problems=0）。主审计 selftest 追加
schema-contract-accepts-real-schema-and-rejects-five-drifts（真 schema/data 零误报；删 required、加幽灵属性、
加未声明字段、改坏 basis、删 counter_targets basis 五种漂移逐一命中）。主审计自检 103→104 条，七套合计
19+11+12+12+50+33+104=241 条，counts 43→45 键、info 13→14 条。

第 529 轮：把 schema 只读契约从六类顶层字段并集下沉到嵌套对象（hero.base_stats 25 键含可空
turn_rate、item.counter_targets 5 键、hero_build.source 6 键、review 3 键、skill_plan 7 键、
order 3 键、talents 6 键）：schema 补齐 base_stats 缺失的 14 个属性与 required、source/review
属性和 required、talents 六字段/required/level 四档/confidence 枚举；quality_audit 新增
_schema_walk_node()、_schema_object_contract_issues() 并用其核对七组嵌套对象的 required
命中、实际字段并集无未声明、声明属性无幽灵，及枚举/最小最大范围；主审计 selftest 追加
schema-contract-deep-checks-reject-seven-nested-drifts（真实 schema/data 零误报，七种嵌套漂移
逐一命中）使主审计自检 104→105 条、七套合计 19+11+12+12+50+33+105=242 条。

第 530 轮：把 schema 只读契约再下沉到动态映射 hero_build.public_counts。实测 127 套出装共
1365 条装备计数，历史两套键名并存且语义一一对应：短名 start/early/mid/late（97 位英雄、
1051 条）与长名 start_game_items/early_game_items/mid_game_items/late_game_items（30 位英雄、
314 条），没有英雄混用，四阶段值均为 0~154 的非负整数（总计 50057，含零 3299 处），
1365 个映射键全部能在 items.json 找到。schema 给 public_counts 增补 additionalProperties
与 anyOf 两分支（每支四个 integer/minimum=0 属性、required 四键、additionalProperties=false）；
quality_audit 新增 _schema_public_counts_issues() 校验两分支结构、每条计数对象恰属一套
四键形状、值类型与下界、映射键属于装备库、同英雄不混用两套键名，并接入
_schema_contract_issues()；主审计 selftest 追加 schema-contract-public-counts-map-rejects-eight-drifts
（真实 schema/data 零误报；删分支、缺键、夹带幽灵键、负值、小数、布尔、非装备键、同英雄混用
八种漂移逐一命中）使主审计自检 105→106 条、七套合计 19+11+12+12+50+33+106=243 条。

第 531 轮：给主审计自身报告补只读契约。新增 _QUALITY_REPORT_TOP_KEYS（顶层八键键序）、
_QUALITY_COUNTS_KEYS（counts 45→47 键键序，追加 quality_report_contract_problems 与
quality_report_contract_count_keys）与 _quality_report_contract_issues()：核对顶层键集与
顺序、generated_by、errors/warnings/infos 均为非空字符串且 infos 不重复、三个计数等于
对应列表长度；核对 counts 键集与顺序、44 个算术字段为非负整数且非 bool、三个布尔标志
（page copy same 允许 null），以及 count_claims 分类和不超过总数、page_freshness diffs
不超 leaves 且 extras/shadow/shadow_differs 包含关系、selftest 七套与 ok→problems 守恒、
closing 五份与 ok→drifted/semantic/problems 全零、schema 定义数随问题数 6/0、自校核
problems 为 0 且键数等于常量 47。主审计在写出报告前自校核，通过时追加常驻 info
quality_report_contract 并保持 0 error/0 warning；异常则把问题追加进 ERRORS 并回写
error_count 与 contract_problems。主审计 selftest 追加
quality-report-contract-rejects-eight-drifts（夹具零误报；顶层键序、error_count 与列表不符、
info_count 与列表不符、删 counts 键、bool 冒充整数、extras/shadow 越界、closing ok 与
problems 冲突、contract_problems 非零八种漂移逐一命中）使主审计自检 106→107 条、七套
合计 19+11+12+12+50+33+107=244 条，counts 45→47 键、info 14→15 条。

第 532 轮：给两份统计源补只读契约。新增 _MATCHUP_STATS_TOP_KEYS、_PATCH_STATS_TOP_KEYS、
_MATCHUP_THRESHOLD_KEYS 与 _stats_source_contract_issues()：matchup_stats 核对顶层键序、
meta.count 等于 heroes 条目数并覆盖 heroes.json 英雄集、slug 唯一、数字键对 base_stats.id、
每个英雄 games 等于 vs 场次合计、vs 三元组范围/对手去重/引用存在/按场次降序，以及
validation.thresholds 的 30/50 两档键序、checked=supported+weak+contradicted、
sign_agree_rate 按三位小数、样本数组不超上限且条目的 delta 与符号/显著性（supported z≥1.5
且同向、contradicted z≤-1.5 且反向）自洽；patch_stats 核对顶层键序、heroes 覆盖且不重复、
meta.sample_picks 等于 picks 合计、sample_matches=round(sample_picks/10)、
crosscheck.matched_heroes 等于 heroes 条目数、tier_thresholds 递减且 D=null、逐英雄胜率/
选取率/delta/rank/tier/hero_id 算术与阈值一致、tiers 分桶恰覆盖且与 tier 对应、top 两张各
前 10 且与 heroes 指标一致并降序。主审计接入后新增常驻 info stats_source_contract，selftest
追加 stats-source-contract-rejects-eight-drifts（最小双英雄夹具零误报；八种计数/算术/分桶/
排行漂移逐一命中）使主审计自检 107→108 条、七套合计 19+11+12+12+50+33+108=245 条。

第 533 轮：给主审计 counts 分源计数与五份实时收尾报告、自检汇总报告补跨报告分母契约。
新增 _closing_counts_crosscheck_issues(counts, reports, selftest_report)：count_claim 核对
claim_count/counts.UNTAGGED/unresolved 长度对应 counts 三项；page_freshness 核对
diff_count/leaf_count、site_copy.present 与 same 的 null/布尔、extras 长度、
extras_detail 的 docs-shadow 数与 same_as_docs=false 数；script_inventory 核对
counts.undocumented/ghost 及 data/docs/schema/top/top_dirs 五分区数组长度、annotations
的 uncommented/prefixed/prefix_missing+prefix_unknown/scope_invalid/generated_missing_script、
runbook 的 missing/ghost/role_mismatch/prose_mentioned/prose_only；selftest_summary 核对
ok/suite_total/case_total。main() 把 counts 提为 _counts_533 后调用该函数，问题以
closing_counts_crosscheck: 前缀进 ERRORS，成功/失败均追加常驻 info
closing_counts_crosscheck，info 16→17 条、counts 仍 47 键；selftest 追加
closing-counts-crosscheck-rejects-ten-drifts（最小夹具零误报，十种计数/明细漂移逐一命中）
使主审计自检 108→109 条、七套合计 19+11+12+12+50+33+109=246 条。

第 534 轮：把主审计 counts 分源分母补全到全部五份收尾报告——上一轮跨报告互证只覆盖
count_claim/page_freshness/script_inventory/selftest，skill_plan_audit 与 leveling_budget_report
的审计分母仍未进 counts。counts 新增 10 键（47→57）：skill_plan_audit 七项
checked/strict/legacy/data_gaps/errors/warnings/plans 与 leveling_budget 三项
checked_strict/errors/variants。_closing_counts_crosscheck_issues() 增读两份实时报告：
逐项对比字段与数组长度，复查 checked=strict+legacy、counts.plans=checked、
error_count=errors 长度、variant_count=variants 长度，以及跨报告
leveling_budget.checked_strict=skill_plan_audit.strict_convention 且不超过 checked、错缺报告
fail-closed；quality_report_contract 同步校验 counts 内 checked 分解、plans 对齐、leveling
checked 与 strict 相等及 variants 上界。main() 在五份实时报告检查前预置 _lr_lives={} 避免异常
未绑定。selftest 追加 closing-counts-crosscheck-audit-reports-rejects-seventeen-drifts（复用
完整五报告夹具零误报，十项 counts 对比、四项报告内部算术、一项跨报告 equal、两份缺失报告
共十七种漂移逐一命中）使主审计自检 109→110 条、七套合计 19+11+12+12+50+33+110=247 条；
info 仍 17 条、counts 47→57 键；closing_counts_crosscheck 成功行扩写为五份收尾报告全覆盖。
新增 9 条 verified 定理（941→950），版本升至 0.9.262。

第 535 轮：给主审计报告的文本行补只读契约。新增 _QUALITY_INFO_LABEL_SEQUENCE（17 条
info 固定标签次序：schema_contract、matchups.json、stats_source_contract、count_claims、
page_freshness、script_inventory×7、selftest_summary、closing_reports、
closing_counts_crosscheck、quality_report_contract）、_QUALITY_INFO_LABELS、
_QUALITY_DIAG_ABS_PATH_RE 与 _quality_diag_text_issues()：核对 errors/warnings/infos
条目为单行（禁换行/回车/制表符）、首尾无空白、不含本机绝对路径（/home、/Users、/tmp、
/var、/private、盘符反斜杠或 file://）；infos 每行须为「标签: 非空说明」且标签已登记、
标签序列恰为上述 17 项；errors/warnings 每行须以相对问题标签与分隔符开头，拒绝绝对路径、
反斜杠与上级目录（..）标签，问题说明不得为空。_quality_report_contract_issues() 接入
该文本契约，quality_report_contract 成功行改写为报 info 标签序列与列表行格式；info 仍
17 条、counts 仍 57 键。selftest 追加 quality-report-text-contract-rejects-twelve-drifts
（含两条合法中文标签/空格标签正例与 17 条完整标签序列夹具零误报；未知标签、全角冒号、
空说明、首尾空白、嵌入换行、info 内绝对路径、标签乱序、重复 info、错误绝对路径标签、
错误上级目录标签、警告含 Windows 绝对路径、警告缺标签共十二种漂移逐一命中）使主审计
自检 110→111 条、七套合计 19+11+12+12+50+33+111=248 条；新增 9 条 verified 定理
（950→959），版本升至 0.9.263。

第 536 轮：给主审计报告的 info 正文补分母同源契约。新增 _quality_info_body_issues()：
核对 17 条 info 的正文关键数字均与 counts / errors 同源——schema 与 stats_source 与
closing_counts_crosscheck 的「问题 N」、count_claims 的总数/分档/按来源分项之和、
page_freshness 的叶值/差异/副本状态/extras-shadow-shadow_differs、六个目录分区与
注释与 runbook 的未登记/幽灵/未注释/前缀/生成物缺脚本/说明正文提及、selftest 的
套件与用例、closing_reports 的语义与失败分支、quality_report_contract 自指的顶层键数/
counts 键数/标签序列数与问题数；正文缺字段或数字与 counts 不一致即计入
quality_report_contract_problems 并回写 ERRORS。selftest 第531轮夹具的 17 条 info
改为带完整分母的合法正文，并追加 quality-report-info-body-contract-rejects-eighteen-drifts
（18 种数字漂移逐一命中）。主审计自检 111→112 条、七套合计 248→249 条；info 仍 17 条、
counts 仍 57 键；新增 9 条 verified 定理（959→968），版本升至 0.9.264。

第 537 轮：给主审计 contract 的负向分支补非零问题守恒并给 info 正文失败分支
补自检正反例。_quality_report_contract_issues() 在既有 ok=true 蕴含零问题之外，
新增 selftest_summary_ok=false 时 selftest_summary_problems 必须非零、
closing_reports_ok=false 时 closing_reports_problems 必须非零；两项与 info 正文
的 selftest/closing_reports 失败文案和 closing_counts_crosscheck 失败文案共同
形成成败双分支。selftest 追加 quality-report-negative-branch-fixture-and-drifts：
构造三处失败分支同时成立的合法报告夹具断言零误报，再注入自检成功/失败文案与
套件/用例/问题数错配、收尾报告成功/失败文案与已查/漂移/语义/问题数错配、
ok=false 但 problems=0、交叉核对失败文案与 errors 前缀条数不符及成败反转等
漂移并断言期待短语命中。主审计自检 112→113 条、七套合计 249→250 条；info
仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（968→977），版本升至 0.9.265。

第 538 轮：把 script_inventory_report.annotations.prefix_counts 的分项计数纳入
_closing_counts_crosscheck_issues() 与 counts 的同源核对：prefix_counts 须为对象、
每项键为非空字符串且值为正整数；分项之和须等于 annotations.prefixed，后者又须与
counts.annotations_prefixed 一致；annotations.prefix_scope_invalid 长度不得超过
prefixed；缺字段、非对象或坏值 fail-closed，错误统一进 closing_counts_crosscheck
前缀通道。第533轮最小夹具补上合法 prefix_counts；新增自检
closing-counts-crosscheck-prefix-counts-rejects-twelve-drifts，以合法规格零误报并
逐一命中缺字段、非对象、零/负/bool/字符串计数、和不等、prefixed 非整数、counts
与 prefixed 不一致、作用域异常超界共十二种漂移。主审计自检 113→114 条、七套
合计 250→251 条；info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理
（977→986），版本升至 0.9.266。

第 539 轮：给 matchup_stats.validation.curated_matchups 的历史快照补登记时间契约。
该数值只是历史快照计数，此前 validation 只有裸整数 curated_matchups 与 thresholds，
唯一的取数时间在 meta.fetched_at，两个字段没有显式绑定；若 meta 时间被改动、清空或写成
非日期文本，validation 仍会被接受。本轮在 matchup_stats.json 的 validation 中紧邻
curated_matchups 增加 curated_matchups_as_of（取既有 meta.fetched_at 的值，不新抓数据、
不改 curated_matchups 与 thresholds），并在 _stats_source_contract_issues() 中要求：
meta.fetched_at 必须为 YYYY-MM-DD HH:MM 的有效日期时间（拒绝空串、错误格式、非法日历日）；
validation.curated_matchups_as_of 必须存在、同格式且与 meta.fetched_at 完全一致（同一
历史快照）；缺字段、类型错、非法时间或两者不一致均 fail-closed 记入 stats_source_contract
错误通道。第532轮最小夹具补上 meta.fetched_at 与 curated_matchups_as_of；新增自检
stats-source-contract-curated-asof-rejects-ten-drifts，以合法夹具零误报并逐一注入缺失、
空串、仅日期、斜杠格式、非法月份、非法日期、非法小时、非字符串、与 fetched_at 不一致、
fetched_at 非法共十种漂移。主审计自检 114→115 条、七套合计 251→252 条；info 仍 17 条、
counts 仍 57 键；新增 9 条 verified 定理（986→995），版本升至 0.9.267。

第 540 轮：给 matchup_stats.meta 的披露口径补只读契约。此前只校验 count、fetched_at
与 validation 快照时间，meta.patch 虽写着 pending、source 写明公开聚合非对手个人资料、
method 写明 raw/baseline/delta 公式、caveats 写明样本噪音与补丁未核实，但任一项被清空、
改写或改成具体补丁号都不会报错；教练端可能因此把弱证据统计当成已确认版本数据。本轮在
_stats_source_contract_issues() 中要求：title/description 为非空字符串；source 须含
OpenDota、公开与非对手个人资料；method 须写明 raw=wins/games_played、baseline= 与
delta=raw-baseline；patch 须恰为 pending；caveats 须为非空、无重复、无空串的字符串
数组，且保留样本量与弱证据声明、patch 与 pending 声明。缺字段、空值、错类型或语义
漂移均 fail-closed 记入既有 stats_source_contract 错误通道，不新增 counts 键或 info 行。
第532轮最小夹具的 meta 补齐合法披露字段；新增自检
stats-source-contract-matchup-disclosure-rejects-thirteen-drifts，以合法夹具零误报并逐一
注入标题/描述空串、补丁缺失或改成具体版本、来源空或漏非对手个人资料、方法漏 delta 公式、
caveats 非数组/空数组/含空串/重复/删弱证据/删 patch pending 共十三种漂移。主审计自检
115→116 条、七套合计 252→253 条；info 仍 17 条、counts 仍 57 键；新增 9 条 verified
定理（995→1004），版本升至 0.9.268。

第 541 轮：把 patch_stats.meta 的补丁披露口径补成只读契约。此前 patch_stats 只校验样本
计数、crosscheck.matched_heroes、tier_thresholds 与逐英雄算术，patch_purity=mixed、
patch_note 说明 OpenDota 只标机制补丁以及 caveats 的混合样本/不能声称纯补丁声明都是
自由文本；若被清空、改成 pure 或删掉免责声明也不会报错。本轮在
_stats_source_contract_issues() 的 patch_stats 分支中要求：title/description 为非空字符串；
source 含 OpenDota 与公开；source_url 恰为 https://api.opendota.com/api/heroStats；
fetched_at 为 YYYY-MM-DD HH:MM 有效时间；patch 与 mechanism_patch 非空且 patch 为
mechanism_patch 的字母后缀变体（如 7.42a/7.42）；patch_purity 恰为 mixed；patch_note
非空且含 OpenDota、match_patch、只标、mechanism_patch、patch 与混合；patch_released
为 YYYY-MM-DD 有效日期且不晚于 fetched_at 日期；caveats 为非空、无重复、无空串的字符串
数组，正文须保留混合、不能声称纯、机制层及两个版本号声明。缺字段、空值、错类型或语义
漂移均 fail-closed 记入既有 stats_source_contract 错误通道，不新增 counts 键或 info 行。
第532轮最小夹具 _ps_532.meta 补齐上述披露字段；新增自检
stats-source-contract-patch-disclosure-rejects-eighteen-drifts，以合法夹具零误报并逐一
注入标题/描述空串、来源空或漏公开、来源 URL 漂移、抓取时间非法、patch 与
mechanism_patch 不构成字母变体、patch_purity 改 pure、patch_note 空/漏只标/漏混合、
发布日期非法或晚于抓取日、caveats 非数组/重复/删不能声称纯/删机制层共十八种漂移。
主审计自检 116→117 条、七套合计 253→254 条；info 仍 17 条、counts 仍 57 键；新增 9 条
verified 定理（1004→1013），版本升至 0.9.269。

第 542 轮：给 page_freshness_report 补页面/副本自洽只读契约。此前 top-level 不校验
generated_by/page/ignored 身份常量，ok=true 时 top_keys/leaf_count/page_chars 可以为零
或缺 page_chars；site_copy 只校验 path/dir 类型、present=true 时只在 same=true 才核对
repo 指纹，导致 same=false 时 repo 字段可为坏值或缺失、甚至与 site 指纹完全相同也不报错，
无 repo 指纹的八键布局下 same 也可被改成 true。本轮在 _closing_report_semantics() 的
page_freshness 分支要求：generated_by 恰为 scripts/check_page_freshness.py、page 恰为
docs/index.html、ignored 恰为 ["meta/generated_at"]；ok=true 时 top_keys/leaf_count/page_chars
均为正整数且 page_chars 必须存在；site_copy.path/dir 恰为 ../dota2-kb-site/index.html 与
../dota2-kb-site；present=true 且十键布局时 repo_bytes 须为非负整数、repo_sha256 须为 64 位
小写十六进制，且 same 必须精确等于 site/repo 指纹与字节的相等关系（same=false 但指纹仍逐项
相等也报错）；八键无 repo 布局时 same 必须为 false。缺字段、坏值、身份或分支漂移 fail-closed
进入现有 page 语义问题通道，不新增 counts 键或 info 行。新增自检
closing-semantics-page-freshness-identity-and-same-branch-rejects-nineteen-drifts，以真实合法
夹具与两个合法分支零误报，再逐一注入十九种漂移。主审计自检 117→118 条、七套合计 254→255 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1013→1022），版本升至 0.9.270。

第 543 轮：给 selftest_summary_report 补键序、has_cases 守恒与 ok 成功分支只读契约。
此前 _selftest_summary_problems() 只查必填键与逐套汇总算术，不校验顶层/逐套键集与顺序，
允许多余字段；has_cases 为假时 cases 计数可非零、为真时 cases_total 可为 0；returncode 可为
负数；ok=true 只要求套件全过与用例总数相等，即使某套未产出 selftest 计数行（case_suites
小于 suite_total）也判通过。本轮要求顶层恰为 generated_by/suites/suite_passed/suite_total/
case_passed/case_total/case_suites/readonly_unchanged/readonly_total/ok 十键与顺序；逐套
恰为 name/cases_passed/cases_total/has_cases/returncode 五键与顺序；has_cases=false 时
cases_passed/cases_total 必须均为 0，has_cases=true 时 cases_total 必须为正整数；returncode
须为非负整数且非 bool；ok 公式增加 case_suites==len(suites) 条件。缺字段、额外字段、坏值、
键序漂移或 ok 矛盾均 fail-closed 进入既有 selftest_summary 问题通道，不新增 counts 键或 info 行。
新增自检 selftest-summary-keys-has-cases-and-ok-branch-rejects-eighteen-drifts，以真实报告
与合法失败分支零误报，再逐一注入十八种漂移。主审计自检 118→119 条、七套合计 255→256 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1022→1031），版本升至 0.9.271。

第 544 轮：给 selftest_summary_report 补固定七套花名册与只读哨兵总数只读契约。
此前 _selftest_summary_problems() 允许 suites 使用任意名称、任意顺序与任意套数，只要逐套
算术一致；readonly_total 也只要求是正数且 unchanged<=total，改成 7 或 9 仍可通过。本轮新增
SELFTEST_SUMMARY_SUITES（check_script_inventory/check_count_claims/audit_skill_plans/
check_leveling_budget/check_page_freshness/sync_site/quality_audit）与
SELFTEST_SUMMARY_READONLY_TOTAL=8，要求 suites 的 name 序列严格等于固定七套名单与顺序，
否则报「套件名单与顺序须恰为 …」；readonly_total 须恰为 8，否则报「readonly_total 须为 8」；
readonly_unchanged 保持非布尔整数且 0<=unchanged<=8，失败运行允许部分未改动但 ok=false 仍
须由 ok 公式核对。缺套、加套、换序、改名与只读总数漂移均 fail-closed 进入既有
selftest_summary 问题通道，不新增 counts 键或 info 行。新增自检
selftest-summary-suite-roster-and-readonly-total-rejects-sixteen-drifts，以真实报告与合法
失败分支零误报，再逐一注入十六种漂移。主审计自检 119→120 条、七套合计 256→257 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1031→1040），版本升至 0.9.272。

第 545 轮：给 count_claim_report 的 untagged 条目与 name_claims 子集关系补跨字段只读契约。
此前 untagged 条目只校验九键齐全、status 为 UNTAGGED 及 n/actual 类型，file 写成
data/inference.json、owner 不在 actual、actual 与 actual[owner] 不符、scope 任意串、
path/claim/context 空串或 n 与 actual 相等都能通过；name_claims 逐条校验 owner/actual/status
却未限制总条数，也未把按状态分组条数与 counts 三分类对账。本轮在 _closing_report_semantics()
的 count_claim 分支要求 untagged 的 file 属六源白名单、path/claim/context 去空白非空、
scope 仅为空串或「判定类」、n 作为整数 token 出现在 claim、owner 属 actual、actual 等于
actual[owner]（仅自指判定类清单带「判定类」且 scope 为判定类时允许少 1）、n 与 actual 不等；
同时要求 len(name_claims)<=claim_count，且 name_claims 按 OK/SNAPSHOT/UNTAGGED 分组条数
不超过 counts 对应分项。skipped_quoted/delta/op 保持非布尔非负整数，不新增报告内求和关系，
其真实性仍由磁盘报告与实时 build_report() 全顶层键漂移比较兜底。同步把旧第 518/521/525 轮
合成夹具里的 untagged/name_claims 条数修正为合法条目。新增自检
count-claim-untagged-cross-field-and-name-subset-rejects-fourteen-drifts，以真实报告、普通
合法夹具与自指判定类合法夹具零误报，再逐一注入十四种漂移。主审计自检 120→121 条、七套
合计 257→258 条；info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1040→1049），
版本升至 0.9.273。

第 546 轮：给 leveling_budget_report 的变体档位表补稳定键序与规范文本契约。此前 check_leveling_budget.
build_report() 用 `{s: total[s] for s in total if total[s]}` 输出档位表，而 total 键来自
`set(names) | set(order_cnt)`，迭代顺序随进程 hash seed 变化；write_report() 的重读比较与收尾报告的
漂移比较都是 Python 对象相等，对 dict 键序不敏感，键序漂移不会报错。本轮把生成器改为 `sorted(total)`
稳定字典序，并在 _closing_report_semantics() 的 leveling 分支要求：variants 每项档位表键须按字典序
严格升序且不得含首尾空白、slug 与 desc 不得含首尾空白、desc 的 N 须为无前导零的 ASCII 数字
（0 或 [1-9][0-9]*，拒收 04 与 Unicode 数字）。同步在 check_leveling_budget 自检追加槽位倒序夹具的
build-report-sorts-variant-tier-keys 用例（自检 12→13 条），并重新生成 data/leveling_budget_report.json
使 dark-willow 档位表按字典序落盘；新增自检
leveling-variant-tier-order-and-canonical-desc-rejects-six-drifts，以真实与合法夹具零误报、生成器夹具
键序断言及六种漂移逐一拒绝验证。主审计自检 121→122 条、七套合计 258→260 条；info 仍 17 条、counts
仍 57 键；新增 9 条 verified 定理（1049→1058），版本升至 0.9.274。

第 547 轮：审计 page_freshness_report 的发布副本存在性与剩余边界。check_page_freshness.site_copy_report()
此前用 os.path.exists() 判断 site_copy 与 repo_page，路径若是目录会进入指纹计算并抛 IsADirectoryError；
本轮两处改用 os.path.isfile()，目录按缺失页面处理（副本页目录走 present=false 五键并照常枚举 extras，
仓库页目录走无 repo 指纹八键且 same=false），selftest 追加两条目录边界用例（50→52 条）。quality_audit 的
page 语义分支新增三点只读契约：site_copy.present 必须为布尔值（此前非布尔值会绕过五/八/十键布局校验）；
page_chars 只要存在就必须为正整数，且解析成功路径（非缺页/不可解析早退）必须带正整数 page_chars；
extras_detail 的 docs-shadow 在 same_as_docs=true 时 docs_bytes 必须等于 bytes。新增自检
page-freshness-copy-presence-bool-page-chars-and-shadow-bytes-rejects-four-drifts，以真实 build_report()、
落后 diff 夹具、present=false 夹具与同名同字节 shadow 夹具零误报，再注入 present 非布尔、落后路径缺
page_chars、page_chars 写 0、same_as_docs=true 但 docs_bytes 不等四种漂移。主审计自检 122→123 条、
七套合计 260→263 条；info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1058→1067），版本升至 0.9.275。

第 548 轮：给 script_inventory_report 的子清单去重、排序与有序差集补只读契约，收口 annotations/runbook 剩余边界。
此前五个分区与 scripts 顶层只按集合核对 documented/actual/undocumented/ghost：清单里重复元素、actual 乱序、
undocumented/ghost 与差集集合相等但顺序错乱都能通过；annotations.generated_missing_script 虽参与长度守恒却未
要求去重、属于 data.documented 或按树序排列；runbook.mentioned/prose_mentioned 只查去重，空串或非脚本名也能
混入。本轮在 _closing_report_semantics() 的 script_inventory 分支要求：六个清单组的 documented/actual/
undocumented/ghost 各自不重复，actual 须按字典序严格升序，undocumented 须按 actual 顺序列出 documented 未登记项，
ghost 须按 documented 顺序列出 actual 缺失项；annotations.generated_missing_script 须为字符串数组、不重复、
每项属 data.documented 且顺序与 data.documented 一致；runbook.mentioned/prose_mentioned 每项须匹配
[A-Za-z0-9_-]+\\.(?:py|sh) 脚本文件名（纯字母数字下划线连字符加 .py/.sh）。新增自检
inventory-sublist-order-and-generated-runbook-boundaries-rejects-nine-drifts，以真实 build_report()、
带单条 generated_missing_script 的富夹具零误报，再注入 documented 重复、actual 重复、actual 乱序、
undocumented 逆序、ghost 逆序、generated_missing_script 重复/越界/逆序与 runbook.mentioned 非法名九种漂移。
主审计自检 123→125 条、七套合计 263→265 条；info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理
（1067→1076），版本升至 0.9.276。

第 549 轮：给 selftest_summary_report 的实时汇总缺失与键序漂移补只读契约。此前
_selftest_summary_report_check(live_summary=None) 会直接跳过实时比对，只要磁盘报告自身合法且 ok=true
就判通过——主审计收尾若临时目录里实时七套聚合写出后读取失败，_ss_live 变成 None 时不会报任何问题；
_selftest_summary_drift() 也只遍历九个固定顶层字段与四类逐套字段，实时副本多出顶层键、顶层键序被调换
或逐套条目仅键序不同都返回空差异列表。本轮在 _selftest_summary_report_check() 对 live_summary is None
追加 fail-closed 问题「data/selftest_summary_report.json 缺少实时自检汇总结果」（保持 drift=false、diffs=[]，
磁盘可读时仍回传 suite_total/case_total 以维持 counts 与 info 正文分母）；在 _selftest_summary_drift()
追加顶层缺键/多键诊断、顶层键集相同但顺序不同报「顶层键序」、逐套条目仅键序不同报
「suites[<name>] 键序」，同时保留既有「其他字段」、缺失/多出与 suites 列表重排诊断。新增两条自检
selftest-summary-live-presence-and-key-order-boundaries-accepts-real-and-complete-live-summary 与
selftest-summary-live-presence-and-key-order-boundaries-rejects-ten-drifts：真实报告配完整实时副本与
live_summary=None 合法失败分支分别断言零误报/预期问题，再逐一注入 live 缺失、实时多出顶层键、缺少 ok、
顶层键序调换、逐套键序调换、逐套多出字段、suites 顺序对调、实时非对象、suite_passed 值差与
readonly_total 值差十种漂移。主审计自检 125→127 条、七套合计 265→267 条；info 仍 17 条、counts
仍 57 键；新增 9 条 verified 定理（1076→1085），版本升至 0.9.277。

第 550 轮：给五份收尾报告的实时漂移比较补顶层键序契约。第 549 轮已给 selftest_summary 的 drift
补顶层键序，但 _closing_report_drift() 仍只按缺键/多键和逐值比较，五份收尾报告顶层键集与值完全
相同、仅键顺序调换时返回空差异列表（跳过 drift 诊断，只在语义分支以「top-level 键集与顺序」报出）；
若键序与值差并存，drift 也只报值差。本轮在 _closing_report_drift() 末尾追加：仅当 doc 与 live
顶层键集相同但 list(keys) 不同时追加「顶层键序」；存在缺键/多键时不追加键序，保持原「缺少键/
多出键」诊断与相对 live 语义、值差和键序可同时报出。新增两条自检正例
closing-reports-top-level-key-order-contract-accepts-real-disk-and-live-copies（读取五份真实磁盘
报告逐一用同序副本作实时结果断言 ok=true/drift=false/diffs=[]，且夹具与磁盘顶层键序一致）与负例
closing-reports-top-level-key-order-contract-rejects-drifts（五份逐一倒序顶层键断言 diffs 恰为
「顶层键序」且语义仍独立报错，再验证缺键/多键不混入键序、仅值差、文档与实时同序逆转不报漂移、
实时非对象与键序加值差并存）。主审计自检 127→129 条、七套合计 267→269 条；info 仍 17 条、
counts 仍 57 键；新增 9 条 verified 定理（1085→1094），版本升至 0.9.278。

第 551 轮：给主审计 selftest_summary 与 closing_reports 的接入异常失败通道补守恒分母与固定
失败 info。此前两处 except 分支只置 ok=false、problems=1，未赋 suites/cases 与
checked/drifted/semantic（留 None），也不追加对应 INFO 行；结果异常发生时 counts 出现非整数
None、17 条 info 标签序列缺行、info 正文分母无从核对，本可只报一条接入错误的失败路径又级联出
多条报告契约错误，且 raw `{e}` 可能把绝对路径带进 errors。本轮新增
_selftest_summary_intake_failure(exc) 与 _closing_reports_intake_failure(exc)，在异常分支写入
守恒零分母（未跑套件→套件 0/用例 0；未查报告→已查 0/漂移 0/语义 0）、problems=1、ok=false，
并追加既有失败格式的固定 info 行；error 改用 _exception_summary(exc, ROOT) 单行净化摘要。
_quality_report_contract_issues() 仅当 ok=false、problems>0 且分母全零时接受接入异常零分母，
其余分支仍要求 selftest 套件 7/用例不少于套数、closing 已查 5 份，拒绝 ok=true 零分母、
半截零分母与越界漂移。新增两条主审计自检：
quality-audit-intake-failure-branch-accepts-zero-denominators-and-helper-contract（两 helper
字段、info 文案、异常摘要净化与零分母夹具零误报，并验证满计数正常失败仍通过）与
quality-audit-intake-failure-branch-rejects-invalid-zero-denominator-drifts（九种半截零分母/
坏 ok/坏 problems/越界 checked 漂移逐一命中）。主审计自检 129→131 条、七套合计 269→271 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1094→1103），版本升至 0.9.279。

第 552 轮：给主审计报告 count_claims 条 info 正文补按来源固定六源顺序/求和与 name 上限契约。
此前 _quality_info_body_issues() 只核对主张总数、UNTAGGED、UNRESOLVED 与四分类和，把「按来源：.+」
当不透明文本、也未检查 name 数上限；按来源重排、缺源、坏整数或分项和不等于 claim_count 都能蒙混。
本轮在 info 4 正文校验中新增：name 数必须出现且不得超过 claim_count；按来源须严格按
tactics/inference/index/readme/matchups/items 固定顺序列出六个非负整数，六项之和须等于
claim_count。新增两条自检：quality-report-info-body-source-breakdown-accepts-boundaries
（合法夹具零误报，并验证 name 恰等于上限与六源内部重分配仍和为总数的两条边界通过）与
quality-report-info-body-source-breakdown-rejects-six-drifts（源顺序颠倒、缺源、重键、坏整数、
分项和漂移、name 超上限六种漂移逐一命中）。主审计自检 131→133 条、七套合计 271→273 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1103→1112），版本升至 0.9.280。

第 553 轮：给主审计报告 closing_reports 条 info 正文补固定五报告花名册、顶层键正整数斜杠清单
（份数=closing_reports_checked）与三段闭合结构契约。此前 _quality_info_body_issues() 只用
「顶层键 数字斜杠串；语义问题 N）」宽松搜索成功行，不校验报告名单、空段/零值、清单份数与句尾多余字符。
本轮成功分支要求固定前缀「五份收尾软检查报告与实时重算及关键分母语义校验一致」并以单中文括号收尾，
括号内按全角分号恰分三段：花名册须等于 CLOSING_REPORT_SPECS 去 .json 后的固定顺序串，顶层键段须以
「顶层键 」开头且为斜杠分隔的正整数串、段数等于 closing_reports_checked，语义问题段
须为「语义问题 整数」并核对 closing_reports_semantic；失败分支正则改整句锚定，仍兼容第551轮接入异常零分母
固定行。新增两条自检：quality-report-info-body-closing-reports-roster-and-topkeys-accepts-boundaries
（合法夹具零误报，多位数顶层键与 1/2/3/4/5 两条边界通过）与
quality-report-info-body-closing-reports-roster-and-topkeys-rejects-six-drifts（名单调序、缺名、重名、
顶层键缺一份、含 0 段、句尾多余字符六种漂移逐一命中）。主审计自检 133→135 条、七套合计 273→275 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1112→1121），版本升至 0.9.281。

第 554 轮：补 closing_counts_crosscheck 的跨报告重叠分母边界。此前 _closing_counts_crosscheck_issues()
只核 count_claim 的 claim_count/UNTAGGED/unresolved 与 skill_plan_audit 的 checked/strict/legacy/
data_gaps/errors/warnings/plans，未核对 count_claim_report.actual.rules/inferences 是否与主审计
counts.rules/inference 同源、skill_plan_audit.counts.heroes 是否等于 counts.heroes，也未核对
count_claim_report.actual.data_gaps 与 counts.skill_plan_audit_data_gaps 同源。本轮追加四条整数核对：
counts.rules 等于 count_claim_report.actual.rules、counts.inference 等于 count_claim_report.actual.inferences
（actual 缺失或非对象报问题）、counts.heroes 等于 skill_plan_audit.counts.heroes、counts.skill_plan_audit_data_gaps
等于 count_claim_report.actual.data_gaps，均走 _eq_count 拒绝 bool 与非整数。同步给第533轮交叉核对夹具补
heroes/rules/inference 与 actual 三键。新增两条主审计自检：
closing-counts-crosscheck-actual-and-skill-heroes-accepts-boundaries（合法夹具零误报，并验证多位数计数
127/65/1121 与 data_gaps=0 两条边界通过）与
closing-counts-crosscheck-actual-and-skill-heroes-rejects-eight-drifts（counts.rules 漂移、counts.inference
漂移、actual.rules 漂移、actual.inferences 漂移、skill counts.heroes 漂移、actual.data_gaps 漂移、
actual 缺 rules 键与 bool 冒充整数八种漂移逐一命中）。主审计自检 135→137 条、七套合计 275→277 条；
info 仍 17 条、counts 仍 57 键；新增 9 条 verified 定理（1121→1130），版本升至 0.9.282。

第 555 轮：补 closing_counts_crosscheck 的 index 版本与磁盘页指纹对齐。此前 page_freshness 报告只在自身
语义层校 site_copy 指纹彼此相等与 same 标志，与 index.json 版本号无任何交叉核对，且副本/仓库页指纹是否
等于磁盘真实字节只靠同一份 check_page_freshness 重算（系统性偏差会被同步复制）。本轮新增只读函数
_closing_index_align_issues(reports, index_doc, disk_fps)：page_freshness_report.version 非空时须等于
index.json 的 meta.version（页面通过时不得为空，index meta.version 须为非空字符串）；site_copy.present
为真时 repo_bytes/repo_sha256 须等于磁盘 docs/index.html 实测字节与 SHA256、site_bytes/site_sha256
须等于磁盘发布副本实测字节与 SHA256，仓库页在盘时必须带 repo 指纹键；present 为假时磁盘副本必须不可见；
磁盘指纹字段须同时为合法非负整数与 64 位小写十六进制或同时为 null（拒 bool）。main() 在收尾交叉核对处
用 hashlib 独立读两份页面文件生成 _disk_fp_555 并把结果并入同一 closing_counts_crosscheck 错误前缀，
info 仍 17 条、counts 仍 57 键；成功 info 正文补记「index 版本与磁盘页指纹」。新增两条主审计自检：
closing-index-align-page-version-and-disk-fingerprints-accepts-boundaries（合法夹具零误报，边界一多位数
大字节 6790514 与真实十六进制 SHA256、边界二仓库页与副本均不存在且 present=false/version=null 通过）与
closing-index-align-page-version-and-disk-fingerprints-rejects-fifteen-drifts（版本两侧漂移、索引版本空串、
缺 meta、repo/site 四项指纹逐项漂移、present=false 但副本存在、present=true 但副本不存在、缺 repo 指纹键、
磁盘 SHA 非法、页面通过但版本为 null、磁盘字节为 bool、present 非布尔十五种漂移逐一命中）。主审计自检
137→139 条、七套合计 277→279 条；新增 9 条 verified 定理（1130→1139），版本升至 0.9.283、页面叶值
80,499→80,580。
"""
import hashlib
import importlib
import json
import os
import re
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
D = os.path.join(ROOT, "data")
_SUITE_CASE_RE = re.compile(r"selftest (\d+)/(\d+) passed")

ERRORS = []
WARNINGS = []
INFO = []


def err(msg):
    ERRORS.append(msg)


def warn(msg):
    WARNINGS.append(msg)


def load(name):
    path = os.path.join(D, name)
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001
        err(f"{name}: JSON 解析失败 {e}")
        return None


READONLY_SENTINELS = (
    "README.md",
    "index.json",
    "backlog.json",
    "data/quality_report.json",
    "data/page_freshness_report.json",
    "data/count_claim_report.json",
    "docs/index.html",
    "../dota2-kb-site/index.html",
)


def _readonly_snapshot(root=None, sentinels=None):
    base = ROOT if root is None else root
    rels = READONLY_SENTINELS if sentinels is None else tuple(sentinels)
    snap = {}
    for rel in rels:
        path = os.path.normpath(os.path.join(base, rel))
        if os.path.isfile(path):
            with open(path, "rb") as f:
                snap[rel] = hashlib.sha256(f.read()).hexdigest()
        else:
            snap[rel] = None
    return snap


def _path_name_char(ch):
    return ch.isalnum() or ch in "_-."


def _path_leaks(text, paths):
    """返回 text 中出现的路径针（按传入顺序去重，跳过空值；路径针互为前缀时各自独立命中）。

    命中要求路径词边界：针后的字符不能是路径名字符（字母/数字/下划线/连字符/点），但允许
    斜杠以继续命中子路径与分隔符；针前的字符不能是路径名字符，以免把嵌在更长路径
    尾部的同名目录误判为独立路径。这样 /tmp/foo 不会命中 /tmp/foo-extra，但会命中
    /tmp/foo/sub/file.py 与带引号、括号、空白或冒号分隔的 /tmp/foo。某次出现被边界拒绝
    时不会终止扫描，会从下一字符继续查找后续合法出现。
    """
    leaks = []
    for p in paths:
        if not p or p in leaks:
            continue
        start = 0
        hit = False
        while True:
            i = text.find(p, start)
            if i < 0:
                break
            before = text[i - 1] if i > 0 else ""
            after = text[i + len(p)] if i + len(p) < len(text) else ""
            left_ok = (not before) or not _path_name_char(before)
            right_ok = (not after) or not (_path_name_char(after) or after == "\\")
            if left_ok and right_ok:
                hit = True
                break
            start = i + 1
        if hit:
            leaks.append(p)
    return leaks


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


def _lazy_selftest(module_name, importer=None):
    """惰性套件：调用时才导入模块并执行其 selftest()，导入失败留给聚合器逐套诊断。"""
    def run():
        mod = (importer or importlib.import_module)(module_name)
        return mod.selftest()
    return run


def _default_suite_specs():
    """默认七套：六支脚本惰性导入 + 本脚本 selftest；构造时不导入任何模块。"""
    return [
        ("check_script_inventory", _lazy_selftest("check_script_inventory")),
        ("check_count_claims", _lazy_selftest("check_count_claims")),
        ("audit_skill_plans", _lazy_selftest("audit_skill_plans")),
        ("check_leveling_budget", _lazy_selftest("check_leveling_budget")),
        ("check_page_freshness", _lazy_selftest("check_page_freshness")),
        ("sync_site", _lazy_selftest("sync_site")),
        ("quality_audit", selftest),
    ]


def _run_selftest_all(suite_specs=None, sentinels=None, root=None, summary_path=None):
    base = ROOT if root is None else root
    rels = READONLY_SENTINELS if sentinels is None else tuple(sentinels)
    before = _readonly_snapshot(base, rels)
    old_dwb = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    suites = []
    suite_rows = []
    case_passed = 0
    case_total = 0
    case_suites = 0
    import contextlib
    import io
    try:
        if suite_specs is None:
            scripts_dir = os.path.dirname(os.path.abspath(__file__))
            if scripts_dir not in sys.path:
                sys.path.insert(0, scripts_dir)
            suite_specs = _default_suite_specs()
        for name, fn in suite_specs:
            buf = io.StringIO()
            out = ""
            try:
                with contextlib.redirect_stdout(buf):
                    rc = fn()
            except Exception as exc:  # noqa: BLE001
                out = buf.getvalue()
                if out:
                    sys.stdout.write(out)
                print("quality_audit: selftest-suite ERROR %s %s: %s" % (name, type(exc).__name__, _exception_summary(exc, base)))
                rc = 2
            else:
                out = buf.getvalue()
                if out:
                    sys.stdout.write(out)
            m = None
            for m in _SUITE_CASE_RE.finditer(out):
                pass
            if m is not None:
                case_passed += int(m.group(1))
                case_total += int(m.group(2))
                case_suites += 1
            suites.append((name, rc))
            suite_rows.append({
                "name": name,
                "cases_passed": int(m.group(1)) if m is not None else 0,
                "cases_total": int(m.group(2)) if m is not None else 0,
                "has_cases": m is not None,
                "returncode": rc,
            })
    finally:
        sys.dont_write_bytecode = old_dwb
    after = _readonly_snapshot(base, rels)
    unchanged = 0
    for rel in rels:
        same = before[rel] == after[rel]
        unchanged += 1 if same else 0
        print("quality_audit: selftest-readonly %s %s" % ("PASS" if same else "FAIL", rel))
    cases_ok = True
    if case_suites:
        print(
            "quality_audit: selftest-cases %d/%d cases passed across %d suites"
            % (case_passed, case_total, case_suites)
        )
        cases_ok = case_passed == case_total
    suites_ok = sum(1 for _, rc in suites if rc == 0)
    print(
        "quality_audit: selftest-all %d/%d suites passed (%s); readonly %d/%d sentinels unchanged"
        % (
            suites_ok,
            len(suites),
            ", ".join("%s=%d" % (n, rc) for n, rc in suites),
            unchanged,
            len(rels),
        )
    )
    passed = (
        bool(suites)
        and bool(rels)
        and suites_ok == len(suites)
        and unchanged == len(rels)
        and cases_ok
    )
    if summary_path is not None:
        summary = {
            "generated_by": "scripts/quality_audit.py --write-selftest-report",
            "suites": suite_rows,
            "suite_passed": suites_ok,
            "suite_total": len(suites),
            "case_passed": case_passed,
            "case_total": case_total,
            "case_suites": case_suites,
            "readonly_unchanged": unchanged,
            "readonly_total": len(rels),
            "ok": passed,
        }
        label = "data/selftest_summary_report.json"
        base_dir = os.path.dirname(os.path.abspath(summary_path))
        try:
            with open(summary_path, "w", encoding="utf-8") as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
        except OSError as exc:
            print("quality_audit: 写自检汇总报告失败：%s (%s: %s)" % (
                label, type(exc).__name__, _exception_summary(exc, base_dir)))
            return 2
        try:
            with open(summary_path, encoding="utf-8") as f:
                reread = json.load(f)
        except Exception as exc:  # noqa: BLE001
            print("quality_audit: 自检汇总报告写后校验失败：%s (%s: %s)" % (
                label, type(exc).__name__, _exception_summary(exc, base_dir)))
            return 1
        if reread != summary:
            print("quality_audit: 自检汇总报告写后校验不一致：%s" % label)
            return 1
        print("quality_audit: selftest-report -> %s" % label)
    return 0 if passed else 1


SELFTEST_SUMMARY_LABEL = "data/selftest_summary_report.json"
SELFTEST_SUMMARY_GENERATED_BY = "scripts/quality_audit.py --write-selftest-report"


def _is_int_not_bool(v):
    return isinstance(v, int) and not isinstance(v, bool)


SELFTEST_SUMMARY_TOP_KEYS = (
    "generated_by", "suites", "suite_passed", "suite_total",
    "case_passed", "case_total", "case_suites",
    "readonly_unchanged", "readonly_total", "ok",
)
SELFTEST_SUMMARY_SUITE_KEYS = (
    "name", "cases_passed", "cases_total", "has_cases", "returncode",
)
SELFTEST_SUMMARY_SUITES = (
    "check_script_inventory", "check_count_claims", "audit_skill_plans",
    "check_leveling_budget", "check_page_freshness", "sync_site", "quality_audit",
)
SELFTEST_SUMMARY_READONLY_TOTAL = 8


def _selftest_summary_problems(doc):
    """返回自检汇总报告自身结构、键序与算术一致性问题（只用相对标签，不含绝对路径）。"""
    if not isinstance(doc, dict):
        return ["顶层不是 JSON 对象"]
    required = SELFTEST_SUMMARY_TOP_KEYS
    missing = [k for k in required if k not in doc]
    if missing:
        return ["缺少字段 " + "、".join(missing)]
    problems = []
    if tuple(doc) != SELFTEST_SUMMARY_TOP_KEYS:
        problems.append("顶层键集与顺序须恰为 generated_by/suites/suite_passed/suite_total/case_passed/case_total/case_suites/readonly_unchanged/readonly_total/ok")
    if doc.get("generated_by") != SELFTEST_SUMMARY_GENERATED_BY:
        problems.append("generated_by 不符")
    suites = doc.get("suites")
    if not isinstance(suites, list):
        problems.append("suites 不是数组")
        suites = []
    names = set()
    suite_names = []
    suite_passed = 0
    case_passed = 0
    case_total = 0
    case_suites = 0
    for idx, row in enumerate(suites):
        if not isinstance(row, dict):
            problems.append("suites[%d] 不是对象" % idx)
            suite_names.append(None)
            continue
        suite_names.append(row.get("name"))
        row_keys = SELFTEST_SUMMARY_SUITE_KEYS
        if any(k not in row for k in row_keys):
            problems.append("suites[%d] 缺少字段" % idx)
            continue
        if tuple(row) != row_keys:
            problems.append("suites[%d] 键集与顺序须恰为 name/cases_passed/cases_total/has_cases/returncode" % idx)
        name = row["name"]
        cp, ct = row["cases_passed"], row["cases_total"]
        hc, rc = row["has_cases"], row["returncode"]
        if not isinstance(name, str) or not name:
            problems.append("suites[%d] name 非法" % idx)
        elif name in names:
            problems.append("suites[%d] name 重复：%s" % (idx, name))
        else:
            names.add(name)
        if not (_is_int_not_bool(cp) and _is_int_not_bool(ct) and 0 <= cp <= ct):
            problems.append("suites[%d] cases 计数非法" % idx)
        if not isinstance(hc, bool):
            problems.append("suites[%d] has_cases 非布尔" % idx)
        if isinstance(hc, bool) and _is_int_not_bool(cp) and _is_int_not_bool(ct):
            if hc is False and (cp != 0 or ct != 0):
                problems.append("suites[%d] has_cases 为假时 cases 计数须为 0" % idx)
            if hc is True and ct <= 0:
                problems.append("suites[%d] has_cases 为真时 cases_total 须为正整数" % idx)
        if not _is_int_not_bool(rc):
            problems.append("suites[%d] returncode 非整数" % idx)
        elif rc < 0:
            problems.append("suites[%d] returncode 须为非负整数" % idx)
        if _is_int_not_bool(rc) and rc == 0:
            suite_passed += 1
        if _is_int_not_bool(cp):
            case_passed += cp
        if _is_int_not_bool(ct):
            case_total += ct
        if hc is True:
            case_suites += 1
    roster = "/".join(SELFTEST_SUMMARY_SUITES)
    if tuple(suite_names) != SELFTEST_SUMMARY_SUITES:
        problems.append("套件名单与顺序须恰为 " + roster)
    for key, expected in (
        ("suite_passed", suite_passed),
        ("suite_total", len(suites)),
        ("case_passed", case_passed),
        ("case_total", case_total),
        ("case_suites", case_suites),
    ):
        if not _is_int_not_bool(doc.get(key)) or doc.get(key) != expected:
            problems.append("%s 与逐套汇总不一致" % key)
    ru, rt = doc.get("readonly_unchanged"), doc.get("readonly_total")
    if not (_is_int_not_bool(ru) and _is_int_not_bool(rt) and 0 <= ru <= rt):
        problems.append("只读哨兵计数非法")
    elif rt != SELFTEST_SUMMARY_READONLY_TOTAL:
        problems.append("readonly_total 须为 %d" % SELFTEST_SUMMARY_READONLY_TOTAL)
    ok = doc.get("ok")
    if not isinstance(ok, bool):
        problems.append("ok 非布尔")
    else:
        expect_ok = (
            bool(suites)
            and _is_int_not_bool(rt) and rt > 0
            and suite_passed == len(suites)
            and _is_int_not_bool(ru) and _is_int_not_bool(rt) and ru == rt
            and case_passed == case_total
            and case_suites == len(suites)
        )
        if ok != expect_ok:
            problems.append("ok 与套件、用例、只读计数不一致")
    return problems


def _selftest_summary_drift(doc, live):
    """比较已存报告与实时汇总：返回差异字段名列表（空表表示逐值相等）。"""
    if not isinstance(doc, dict) or not isinstance(live, dict):
        return ["对象类型"]
    diffs = []
    # 第549轮：顶层键集/键序与逐套键序漂移也须进入 drift 诊断。
    dkeys, lkeys = list(doc.keys()), list(live.keys())
    for key in dkeys:
        if key not in live:
            diffs.append("缺少键 %s" % key)
    for key in lkeys:
        if key not in doc:
            diffs.append("多出键 %s" % key)
    if set(dkeys) == set(lkeys) and dkeys != lkeys:
        diffs.append("顶层键序")
    for key in (
        "generated_by", "suite_passed", "suite_total", "case_passed",
        "case_total", "case_suites", "readonly_unchanged",
        "readonly_total", "ok",
    ):
        if key in doc and key in live and doc.get(key) != live.get(key):
            diffs.append(key)
    ds, ls = doc.get("suites"), live.get("suites")
    row_order_diff = (
        isinstance(ds, list) and isinstance(ls, list)
        and len(ds) == len(ls)
        and any(isinstance(a, dict) and isinstance(b, dict)
                and a == b and list(a.keys()) != list(b.keys())
                for a, b in zip(ds, ls))
    )
    if ds != ls or row_order_diff:
        dmap = {}
        if isinstance(ds, list):
            for row in ds:
                if isinstance(row, dict) and isinstance(row.get("name"), str):
                    dmap[row["name"]] = row
        lmap = {}
        if isinstance(ls, list):
            for row in ls:
                if isinstance(row, dict) and isinstance(row.get("name"), str):
                    lmap[row["name"]] = row
        names = list(lmap.keys()) + [n for n in dmap if n not in lmap]
        found = False
        for n in names:
            drow, lrow = dmap.get(n), lmap.get(n)
            if drow == lrow:
                if (isinstance(drow, dict) and isinstance(lrow, dict)
                        and list(drow.keys()) != list(lrow.keys())):
                    found = True
                    diffs.append("suites[%s] 键序" % n)
                continue
            found = True
            if drow is None:
                diffs.append("suites[%s] 多出" % n)
            elif lrow is None:
                diffs.append("suites[%s] 缺失" % n)
            else:
                for f in ("cases_passed", "cases_total", "has_cases", "returncode"):
                    if drow.get(f) != lrow.get(f):
                        diffs.append("suites[%s].%s" % (n, f))
                if all(drow.get(f) == lrow.get(f) for f in
                       ("cases_passed", "cases_total", "has_cases", "returncode")) and drow != lrow:
                    diffs.append("suites[%s] 其他字段" % n)
        if not found:
            diffs.append("suites")
    return diffs


def _selftest_summary_report_check(report_path=None, live_summary=None, loader=None):
    """读取自检汇总报告：校验内部一致性与实时比对，诊断只用相对标签与净化摘要。"""
    path = report_path or os.path.join(D, "selftest_summary_report.json")
    label = SELFTEST_SUMMARY_LABEL
    doc = None
    try:
        if loader is None:
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
        else:
            doc = json.loads(loader(path))
    except Exception as exc:  # noqa: BLE001
        problems = ["%s 读取/解析失败 (%s: %s)" % (
            label, type(exc).__name__,
            _exception_summary(exc, os.path.dirname(os.path.abspath(path))))]
        return {
            "ok": False, "suite_total": None, "case_total": None,
            "problems": problems, "drift": False, "diffs": [],
        }
    problems = _selftest_summary_problems(doc)
    diffs = []
    if live_summary is None:
        problems.append("%s 缺少实时自检汇总结果" % label)
    else:
        diffs = _selftest_summary_drift(doc, live_summary)
        if diffs:
            problems.append("%s 与实时聚合输出不一致（%s）" % (label, "、".join(diffs)))
    if isinstance(doc, dict) and doc.get("ok") is not True:
        problems.append("%s 的 ok 不为 true" % label)
    return {
        "ok": not problems,
        "suite_total": doc.get("suite_total") if isinstance(doc, dict) else None,
        "case_total": doc.get("case_total") if isinstance(doc, dict) else None,
        "problems": problems,
        "drift": bool(diffs),
        "diffs": diffs,
    }


def _selftest_summary_intake_failure(exc):
    """第551轮：自检汇总接入异常分支的守恒分母与固定 info/error 文案（未运行套件→0/0、问题 1）。"""
    return {
        "ok": False,
        "suite_total": 0,
        "case_total": 0,
        "problems": 1,
        "info": "selftest_summary: %s 一致性检查未通过（1 项问题；套件 0、用例 0）"
                % SELFTEST_SUMMARY_LABEL,
        "error": "selftest_summary: 接入运行失败 %s: %s"
                 % (type(exc).__name__, _exception_summary(exc, ROOT)),
    }



CLOSING_REPORT_SPECS = (
    ("data/count_claim_report.json", "count_claim_report.json"),
    ("data/page_freshness_report.json", "page_freshness_report.json"),
    ("data/script_inventory_report.json", "script_inventory_report.json"),
    ("data/leveling_budget_report.json", "leveling_budget_report.json"),
    ("data/skill_plan_audit.json", "skill_plan_audit.json"),
)

# 五份收尾报告的字段类型规则：单一可枚举清单，_closing_report_semantics 逐条执行。
CLOSING_SEMANTIC_FIELD_RULES = (
    {"label": "data/count_claim_report.json", "path": "claim_count", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "skipped_quoted", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "skipped_delta", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "skipped_op", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "actual", "type": "str_int_map"},
    {"label": "data/count_claim_report.json", "path": "counts", "type": "dict"},
    {"label": "data/count_claim_report.json", "path": "counts.OK", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "counts.SNAPSHOT", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "counts.UNTAGGED", "type": "nonneg_int"},
    {"label": "data/count_claim_report.json", "path": "claims_by_source", "type": "str_int_map"},
    {"label": "data/count_claim_report.json", "path": "untagged", "type": "list"},
    {"label": "data/count_claim_report.json", "path": "unresolved", "type": "list"},
    {"label": "data/count_claim_report.json", "path": "name_claims", "type": "dict_list"},

    {"label": "data/page_freshness_report.json", "path": "generated_by", "type": "str"},
    {"label": "data/page_freshness_report.json", "path": "page", "type": "str"},
    {"label": "data/page_freshness_report.json", "path": "ok", "type": "bool"},
    {"label": "data/page_freshness_report.json", "path": "diff_count", "type": "nonneg_int"},
    {"label": "data/page_freshness_report.json", "path": "top_keys", "type": "nonneg_int"},
    {"label": "data/page_freshness_report.json", "path": "leaf_count", "type": "nonneg_int"},
    {"label": "data/page_freshness_report.json", "path": "ignored", "type": "str_list"},
    {"label": "data/page_freshness_report.json", "path": "diffs", "type": "list"},
    {"label": "data/page_freshness_report.json", "path": "version", "type": "nullable_str"},
    {"label": "data/page_freshness_report.json", "path": "page_chars", "type": "nullable_nonneg_int"},
    {"label": "data/page_freshness_report.json", "path": "site_copy", "type": "dict"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.path", "type": "str"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.dir", "type": "str"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.present", "type": "bool"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.extras", "type": "list"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.extras_detail", "type": "dict_list"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.site_sha256", "type": "nullable_str"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.site_bytes", "type": "nullable_nonneg_int"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.repo_sha256", "type": "nullable_str"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.repo_bytes", "type": "nullable_nonneg_int"},
    {"label": "data/page_freshness_report.json", "path": "site_copy.same", "type": "nullable_bool"},

    {"label": "data/script_inventory_report.json", "path": "generated_by", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "readme", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "documented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "actual", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "undocumented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "data", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "docs", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "schema", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "top", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "annotations", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "runbook", "type": "dict"},
    {"label": "data/script_inventory_report.json", "path": "ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "counts", "type": "str_int_map"},
    {"label": "data/script_inventory_report.json", "path": "data.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "data.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "data.documented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "data.actual", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "data.undocumented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "data.ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "data.ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "docs.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "docs.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "docs.documented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "docs.actual", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "docs.undocumented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "docs.ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "docs.ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "schema.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "schema.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "schema.documented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "schema.actual", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "schema.undocumented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "schema.ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "schema.ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "top.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "top.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "top.documented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top.actual", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top.undocumented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top.ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top.ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.documented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.actual", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.undocumented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "top_dirs.ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "annotations.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "annotations.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "annotations.entries", "type": "nonneg_int"},
    {"label": "data/script_inventory_report.json", "path": "annotations.commented", "type": "nonneg_int"},
    {"label": "data/script_inventory_report.json", "path": "annotations.uncommented", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "annotations.prefixed", "type": "nonneg_int"},
    {"label": "data/script_inventory_report.json", "path": "annotations.prefix_missing", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "annotations.prefix_unknown", "type": "dict_list"},
    {"label": "data/script_inventory_report.json", "path": "annotations.prefix_scope_invalid", "type": "dict_list"},
    {"label": "data/script_inventory_report.json", "path": "annotations.prefix_counts", "type": "str_int_map"},
    {"label": "data/script_inventory_report.json", "path": "annotations.generated", "type": "nonneg_int"},
    {"label": "data/script_inventory_report.json", "path": "annotations.generated_named", "type": "nonneg_int"},
    {"label": "data/script_inventory_report.json", "path": "annotations.generated_missing_script", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "annotations.ok", "type": "bool"},
    {"label": "data/script_inventory_report.json", "path": "runbook.section", "type": "str"},
    {"label": "data/script_inventory_report.json", "path": "runbook.parse_error", "type": "nullable_str"},
    {"label": "data/script_inventory_report.json", "path": "runbook.expected", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.mentioned", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.prose_mentioned", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.prose_only", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.all_mentioned", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.missing", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.ghost", "type": "str_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.role_mismatch", "type": "dict_list"},
    {"label": "data/script_inventory_report.json", "path": "runbook.ok", "type": "bool"},

    {"label": "data/leveling_budget_report.json", "path": "checked_strict", "type": "nonneg_int"},
    {"label": "data/leveling_budget_report.json", "path": "error_count", "type": "nonneg_int"},
    {"label": "data/leveling_budget_report.json", "path": "variant_count", "type": "nonneg_int"},
    {"label": "data/leveling_budget_report.json", "path": "errors", "type": "list"},
    {"label": "data/leveling_budget_report.json", "path": "variants", "type": "list"},

    {"label": "data/skill_plan_audit.json", "path": "checked", "type": "nonneg_int"},
    {"label": "data/skill_plan_audit.json", "path": "strict_convention", "type": "nonneg_int"},
    {"label": "data/skill_plan_audit.json", "path": "legacy_convention", "type": "nonneg_int"},
    {"label": "data/skill_plan_audit.json", "path": "legacy_heroes", "type": "str_list"},
    {"label": "data/skill_plan_audit.json", "path": "data_gaps", "type": "dict_list"},
    {"label": "data/skill_plan_audit.json", "path": "errors", "type": "list"},
    {"label": "data/skill_plan_audit.json", "path": "warnings", "type": "list"},
    {"label": "data/skill_plan_audit.json", "path": "counts", "type": "str_int_map"},
)

# 五份收尾报告的算术/集合/条件规则：单一可枚举清单，逐条与 _closing_report_semantics 对应。
CLOSING_SEMANTIC_RELATIONS = (
    {"id": "count-claims-counts-sum", "label": "data/count_claim_report.json", "description": "counts 三分类之和等于 claim_count"},
    {"id": "count-untagged-length", "label": "data/count_claim_report.json", "description": "untagged 长度等于 counts.UNTAGGED"},
    {"id": "count-claims-source-sum", "label": "data/count_claim_report.json", "description": "claims_by_source 分源之和等于 claim_count"},
    {"id": "count-untagged-item-shape", "label": "data/count_claim_report.json", "description": "untagged 每项含九键、status 为 UNTAGGED 且 n/actual 为非负整数"},
    {"id": "count-name-claims-shape", "label": "data/count_claim_report.json", "description": "name_claims 每项含六键且 status 属三分类"},
    {"id": "count-claims-source-keys-order", "label": "data/count_claim_report.json", "description": "claims_by_source 键集与顺序须恰为固定六源"},
    {"id": "count-counts-keys-order", "label": "data/count_claim_report.json", "description": "counts 键集与顺序须恰为 OK/SNAPSHOT/UNTAGGED"},
    {"id": "count-actual-key-shape", "label": "data/count_claim_report.json", "description": "actual 键须为九个固定键或「板块.判定类后缀」且九键齐全"},
    {"id": "count-unresolved-item-shape", "label": "data/count_claim_report.json", "description": "unresolved 每项为 [源名, 路径, 原文, 整数] 四元且源名属六源白名单"},
    {"id": "count-name-claims-path-suffix", "label": "data/count_claim_report.json", "description": "name_claims 每项 path 须以 .name 结尾"},
    {"id": "count-name-claims-path-shape", "label": "data/count_claim_report.json", "description": "name_claims 每项 path 须形如 .<板块>.<字段>[<序号>].name 或 .<字段>[<序号>].name"},
    {"id": "count-name-claims-owner-in-actual", "label": "data/count_claim_report.json", "description": "name_claims 每项 owner 须为 actual 映射里已有的清单名"},
    {"id": "count-name-claims-actual-matches-owner", "label": "data/count_claim_report.json", "description": "name_claims 每项 actual 须等于 actual[owner]，仅自指判定类清单带「判定类」时允许少 1"},
    {"id": "count-name-claims-status-matches-n", "label": "data/count_claim_report.json", "description": "name_claims 每项 status 为 OK 当且仅当 n 等于 actual"},
    {"id": "count-name-claims-n-appears-in-claim", "label": "data/count_claim_report.json", "description": "name_claims 每项 claim 原文须出现等于 n 的整数"},
    {"id": "count-toplevel-keys-order", "label": "data/count_claim_report.json", "description": "顶层键集与顺序须恰为 report 字面量固定十键"},
    {"id": "count-actual-keys-order", "label": "data/count_claim_report.json", "description": "actual 键集与顺序须恰为九项板块键后接九个固定键"},
    {"id": "count-untagged-entry-key-order", "label": "data/count_claim_report.json", "description": "untagged 每项须恰含 file/path/claim/n/scope/owner/actual/status/context 九键且按此顺序"},
    {"id": "count-name-claims-entry-key-order", "label": "data/count_claim_report.json", "description": "name_claims 每项须恰含 path/claim/n/owner/actual/status 六键且按此顺序"},

    {"id": "page-toplevel-keys-order", "label": "data/page_freshness_report.json", "description": "顶层键集与顺序须恰为固定十键（解析成功时末尾可接 page_chars）"},
    {"id": "page-site-copy-keys-order", "label": "data/page_freshness_report.json", "description": "site_copy 存在时 present 为假须为前五键顺序、为真须为固定十键顺序（仓库页缺失时允许八键省 repo 指纹）"},
    {"id": "page-extras-detail-entry-key-order", "label": "data/page_freshness_report.json", "description": "extras_detail 每项须恰含固定八键且按 classify_extra 顺序"},

    {"id": "page-diffs-truncation", "label": "data/page_freshness_report.json", "description": "diffs 长度等于 min(diff_count, 200)"},
    {"id": "page-ok-matches-diff-count", "label": "data/page_freshness_report.json", "description": "ok 等于 (diff_count == 0)"},
    {"id": "page-version-nullable-string", "label": "data/page_freshness_report.json", "description": "version 须为字符串或 null"},
    {"id": "page-version-when-ok", "label": "data/page_freshness_report.json", "description": "ok 为真时 version 须为非空字符串"},
    {"id": "page-extras-order", "label": "data/page_freshness_report.json", "description": "extras_detail 的名字顺序等于 extras"},
    {"id": "page-site-same-flag", "label": "data/page_freshness_report.json", "description": "site_copy 存在时 same 须为布尔值"},
    {"id": "page-site-present-fields", "label": "data/page_freshness_report.json", "description": "site_copy 存在时 site_bytes/site_sha256 与 same 为真时的 repo 指纹须有效"},
    {"id": "page-site-same-fingerprints", "label": "data/page_freshness_report.json", "description": "same 为真时 site 与 repo 的 bytes/sha256 必须相等"},
    {"id": "page-extras-detail-sorted-unique", "label": "data/page_freshness_report.json", "description": "extras 与 extras_detail 名字须为严格升序且不重复的字符串序列"},
    {"id": "page-extras-detail-item-shape", "label": "data/page_freshness_report.json", "description": "extras_detail 每项须含固定八键且字段类型与 kind 枚举合法"},
    {"id": "page-extras-detail-shadow-branch", "label": "data/page_freshness_report.json", "description": "docs-shadow 项 docs_path 须为 docs/<name>、docs_bytes/docs_sha256 有效且 same_as_docs 与指纹一致"},
    {"id": "page-extras-detail-orphan-branch", "label": "data/page_freshness_report.json", "description": "orphan 项 docs_path/docs_bytes/docs_sha256/same_as_docs 须全为 null"},
    {"id": "page-site-absent-no-fingerprints", "label": "data/page_freshness_report.json", "description": "site_copy.present 为假时不得带非空 site/repo 指纹与 same 标志"},
    {"id": "page-failure-branch-summary", "label": "data/page_freshness_report.json", "description": "missing-page/unparsable-page 分支 top_keys 与 leaf_count 须为 0、version 与 page_chars 须为空或缺失"},
    {"id": "page-site-fingerprint-hex64", "label": "data/page_freshness_report.json", "description": "present 为真时 site/repo 的 sha256 须为 64 位小写十六进制"},
    {"id": "page-diffs-entry-key-order", "label": "data/page_freshness_report.json", "description": "每条 diff 须恰含 path/kind/page/fresh 四键且按此顺序"},
    {"id": "page-diffs-kind-enum", "label": "data/page_freshness_report.json", "description": "diff 的 kind 须属 value/type/missing-in-page/extra-in-page/length/missing-page/unparsable-page 七种"},
    {"id": "page-diffs-null-pairing", "label": "data/page_freshness_report.json", "description": "missing-in-page 的 page 须为 null、extra-in-page 的 fresh 须为 null、missing-page/unparsable-page 的 path 须为空串且 fresh 为 null"},
    {"id": "page-diffs-value-and-length-types", "label": "data/page_freshness_report.json", "description": "value/type 的 page 与 fresh 须为非空字符串、length 的两端须为非负整数，且 path 均非空"},
    {"id": "page-diffs-failure-single-root", "label": "data/page_freshness_report.json", "description": "出现 missing-page/unparsable-page 时 diff_count 须为 1 且 diffs 仅一条"},

    {"id": "inventory-part-diff-sets", "label": "data/script_inventory_report.json", "description": "六个分区的 documented/actual 差集等于 undocumented/ghost"},
    {"id": "inventory-part-ok-formula", "label": "data/script_inventory_report.json", "description": "五个子分区的 ok 须与各自 parse_error 及未登记/幽灵条目一致（顶层 ok 由总公式覆盖）"},
    {"id": "inventory-part-count-mirrors", "label": "data/script_inventory_report.json", "description": "六个分区四类列表长度镜像到 counts"},
    {"id": "inventory-annotations-entry-conservation", "label": "data/script_inventory_report.json", "description": "annotations.entries 等于 commented 加 uncommented 长度"},
    {"id": "inventory-annotations-prefixed-conservation", "label": "data/script_inventory_report.json", "description": "annotations.prefixed 等于 entries 减去未注释、缺前缀与未知前缀长度"},
    {"id": "inventory-annotations-generated-conservation", "label": "data/script_inventory_report.json", "description": "annotations.generated 等于 generated_named 加 generated_missing_script 长度"},
    {"id": "inventory-annotations-prefix-count-sum", "label": "data/script_inventory_report.json", "description": "annotations.prefix_counts 之和等于 prefixed"},
    {"id": "inventory-annotations-count-mirrors", "label": "data/script_inventory_report.json", "description": "annotations 分区计数与 counts 镜像一致"},
    {"id": "inventory-annotations-ok-formula", "label": "data/script_inventory_report.json", "description": "annotations.ok 须与异常清单及 parse_error 一致"},
    {"id": "inventory-annotations-prefix-unknown-item-shape", "label": "data/script_inventory_report.json", "description": "annotations.prefix_unknown 每项须恰含 file/prefix 两字符串键且按此顺序"},
    {"id": "inventory-annotations-prefix-scope-invalid-item-shape", "label": "data/script_inventory_report.json", "description": "annotations.prefix_scope_invalid 每项须恰含 file/prefix/scope 三键，file/prefix 为字符串、scope 为字符串或 null"},
    {"id": "inventory-annotations-prefix-counts-keys-order", "label": "data/script_inventory_report.json", "description": "annotations.prefix_counts 键须按字典序严格升序且属职责前缀词表"},
    {"id": "inventory-runbook-role-mismatch-item-shape", "label": "data/script_inventory_report.json", "description": "runbook.role_mismatch 每项须恰含 file/role 两键且 file 为字符串、role 为字符串或 null"},
    {"id": "inventory-runbook-ghost-vs-actual", "label": "data/script_inventory_report.json", "description": "runbook.ghost 须等于 all_mentioned 中不在顶层 actual 的项"},
    {"id": "inventory-runbook-prose-only", "label": "data/script_inventory_report.json", "description": "runbook.prose_only 等于 prose_mentioned 中不在 mentioned 的项"},
    {"id": "inventory-runbook-all-mentioned", "label": "data/script_inventory_report.json", "description": "runbook.all_mentioned 等于 mentioned 后接未重复的 prose_mentioned"},
    {"id": "inventory-runbook-missing", "label": "data/script_inventory_report.json", "description": "runbook.missing 等于 expected 中未被 mentioned 覆盖的项"},
    {"id": "inventory-runbook-ok-formula", "label": "data/script_inventory_report.json", "description": "runbook.ok 须与 missing/ghost/role_mismatch 及 parse_error 一致"},
    {"id": "inventory-runbook-count-mirrors", "label": "data/script_inventory_report.json", "description": "runbook 列表长度镜像到 counts"},
    {"id": "inventory-toplevel-count-mirrors", "label": "data/script_inventory_report.json", "description": "顶层 documented/actual/undocumented/ghost 长度镜像到 counts"},
    {"id": "inventory-toplevel-ok-formula", "label": "data/script_inventory_report.json", "description": "顶层 ok 等于 parse_error 为空、未登记/幽灵为空且七个子检查全真"},
    {"id": "inventory-counts-keys-order", "label": "data/script_inventory_report.json", "description": "counts 键集与顺序须恰为固定 37 键"},
    {"id": "inventory-toplevel-keys-order", "label": "data/script_inventory_report.json", "description": "顶层键集与顺序须恰为 build_report 字面量固定十七键"},
    {"id": "inventory-partition-keys-order", "label": "data/script_inventory_report.json", "description": "五个子树分区键集与顺序须恰为 section/parse_error/documented/actual/undocumented/ghost/ok 七键"},
    {"id": "inventory-annotations-keys-order", "label": "data/script_inventory_report.json", "description": "annotations 顶层键集与顺序须恰为固定十四键（正常与 no-tree-block 分支同键序）"},
    {"id": "inventory-runbook-keys-order", "label": "data/script_inventory_report.json", "description": "runbook 顶层键集与顺序须恰为固定十一键"},
    {"id": "inventory-toplevel-identity-constants", "label": "data/script_inventory_report.json", "description": "generated_by/readme/section 须为固定报告身份常量"},
    {"id": "inventory-runbook-expected-sorted-unique", "label": "data/script_inventory_report.json", "description": "runbook.expected 须按字典序严格升序且不重复"},
    {"id": "inventory-runbook-role-mismatch-outside-runbook-roles", "label": "data/script_inventory_report.json", "description": "runbook.role_mismatch 每项 role 须为 null 或不属于审计/软检查/收尾同步三类运行手册职责"},
    {"id": "inventory-annotations-excluded-files-unique-disjoint", "label": "data/script_inventory_report.json", "description": "annotations 的 uncommented/prefix_missing/prefix_unknown.file 须各自不重复且两两不交"},
    {"id": "inventory-annotations-prefix-unknown-outside-role-words", "label": "data/script_inventory_report.json", "description": "annotations.prefix_unknown 每项 prefix 须不在职责前缀词表且不在 prefix_counts 中"},
    {"id": "inventory-annotations-scope-invalid-files-and-prefix-counts", "label": "data/script_inventory_report.json", "description": "annotations.prefix_scope_invalid 的 file 须不重复、不属前三类异常文件，且其前缀须在 prefix_counts 中计数足够"},
    {"id": "inventory-annotations-scope-invalid-prefix-scope-mismatch", "label": "data/script_inventory_report.json", "description": "annotations.prefix_scope_invalid 每项 prefix 须属职责词表且不属该 scope 允许集合，scope 须为 null 或五作用域之一"},
    {"id": "inventory-annotations-prefix-counts-positive", "label": "data/script_inventory_report.json", "description": "annotations.prefix_counts 每项计数须为正整数"},
    {"id": "inventory-runbook-mentioned-unique", "label": "data/script_inventory_report.json", "description": "runbook.mentioned 与 prose_mentioned 须为不重复的字符串序列"},
    {"id": "inventory-runbook-role-mismatch-files-in-actual-and-mentioned", "label": "data/script_inventory_report.json", "description": "runbook.role_mismatch 每项 file 须唯一、属顶层 actual 与 all_mentioned，且顺序与 all_mentioned 一致"},
    {"id": "inventory-runbook-role-mismatch-role-in-prefix-words", "label": "data/script_inventory_report.json", "description": "runbook.role_mismatch 每项非空 role 须属十五职责前缀词表"},

    {"id": "leveling-error-count-length", "label": "data/leveling_budget_report.json", "description": "error_count 等于 errors 长度"},
    {"id": "leveling-variant-count-length", "label": "data/leveling_budget_report.json", "description": "variant_count 等于 variants 长度"},
    {"id": "leveling-variant-item-shape", "label": "data/leveling_budget_report.json", "description": "variants 每项为 [slug, desc, dict] 三元数组"},
    {"id": "leveling-error-item-shape", "label": "data/leveling_budget_report.json", "description": "errors 每项为 [slug, 阶段, 说明] 三字符串且阶段属 L1/L2/L3"},
    {"id": "leveling-variant-fours-match-desc", "label": "data/leveling_budget_report.json", "description": "variant 描述里的 4 档个数须等于档位表内值为 4 的技能数、档位表之和为 14 且每值 1~4"},
    {"id": "leveling-toplevel-keys-order", "label": "data/leveling_budget_report.json", "description": "顶层键集与顺序须恰为 checked_strict/error_count/errors/variant_count/variants"},
    {"id": "leveling-error-fields-nonempty", "label": "data/leveling_budget_report.json", "description": "errors 每项的 slug/阶段/说明 须均为非空字符串"},
    {"id": "leveling-errors-sorted-by-hero", "label": "data/leveling_budget_report.json", "description": "errors 的 hero 须非降序"},
    {"id": "leveling-error-stage-per-hero", "label": "data/leveling_budget_report.json", "description": "同一 hero 的 errors 阶段须全同且多条时仅可为 L3"},
    {"id": "leveling-variants-sorted-unique", "label": "data/leveling_budget_report.json", "description": "variants 的 slug 须为严格升序且不重复的字符串序列"},
    {"id": "leveling-variant-fields-nonempty", "label": "data/leveling_budget_report.json", "description": "variants 每项的 slug/desc 须为非空字符串且档位表键须为非空字符串"},

    {"id": "skill-checked-sums-conventions", "label": "data/skill_plan_audit.json", "description": "checked 等于 strict_convention 加 legacy_convention"},
    {"id": "skill-legacy-count-length", "label": "data/skill_plan_audit.json", "description": "legacy_convention 等于 legacy_heroes 长度"},
    {"id": "skill-counts-plans", "label": "data/skill_plan_audit.json", "description": "counts.plans 等于 checked"},
    {"id": "skill-counts-heroes-min", "label": "data/skill_plan_audit.json", "description": "counts.heroes 不小于 checked"},
    {"id": "skill-data-gaps-shape", "label": "data/skill_plan_audit.json", "description": "data_gaps 每项含 hero 与 skill 字符串"},
    {"id": "skill-legacy-heroes-sorted-unique", "label": "data/skill_plan_audit.json", "description": "legacy_heroes 须为严格升序且不重复的字符串序列"},
    {"id": "skill-error-warning-item-shape", "label": "data/skill_plan_audit.json", "description": "errors 与 warnings 每项含 hero/check/detail 三字符串"},
    {"id": "skill-toplevel-keys-order", "label": "data/skill_plan_audit.json", "description": "顶层键集与顺序须恰为 build_report 返回的固定八键"},
    {"id": "skill-error-warning-entry-order", "label": "data/skill_plan_audit.json", "description": "errors/warnings 每项须恰含 hero/check/detail 三键且按此顺序、三者非空"},
    {"id": "skill-error-warning-check-whitelist", "label": "data/skill_plan_audit.json", "description": "errors/warnings 每项 check 须属生成器 21 个已知检查项白名单"},
    {"id": "skill-data-gaps-entry-exact-keys", "label": "data/skill_plan_audit.json", "description": "data_gaps 每项须恰含 hero/skill 两非空字符串键且按此顺序"},
    {"id": "skill-data-gaps-sorted-unique", "label": "data/skill_plan_audit.json", "description": "data_gaps 的 hero 须非降序且 hero/skill 组合不得重复"},
    {"id": "skill-counts-keys-order", "label": "data/skill_plan_audit.json", "description": "counts 键集与顺序须恰为 heroes/plans"},
)

# check_count_claims.build_report() 里的固定契约：claims_by_source 以 OrderedDict 六源初始化、counts 以
# OrderedDict 三分类初始化、actual 由「板块.判定类」四后缀加九个固定键拼出、unresolved 追加四元组、
# name_claims 只在 path 以 .name 结尾时追加，故这些键集与顺序都可直接断言。
_SEM_COUNT_SOURCES = ("tactics", "inference", "index", "readme", "matchups", "items")
_SEM_COUNT_STATUSES = ("OK", "SNAPSHOT", "UNTAGGED")
_SEM_COUNT_ACTUAL_FIXED = ("objectives", "timings", "inferences", "rules", "matchups", "items",
                           "builds", "hero_builds", "data_gaps")
_SEM_COUNT_ACTUAL_SUFFIXES = (".checks", ".principles", ".branches", ".combos")
# check_count_claims.build_report() 顶层十键按 report = {...} 字面量顺序；actual 由 actual_counts() 先遍历
# BLOCKS 的每个板块、把该板块字典里命名属四个判定类后缀的列表长度依次写入（现为九项），再按固定顺序追加
# 九个固定键；untagged 条目取自 claims 的九键字面量，name_claims 条目取自六键字面量。
_SEM_COUNT_TOP_KEYS = ("actual", "claim_count", "skipped_quoted", "skipped_delta", "skipped_op",
                       "claims_by_source", "counts", "untagged", "unresolved", "name_claims")
_SEM_COUNT_ACTUAL_KEYS = (
    "laning.checks", "teamfight.principles", "teamfight.checks",
    "support_vision.principles", "support_vision.checks",
    "draft.principles", "draft.combos", "decisions.branches", "decisions.checks",
    "objectives", "timings", "inferences", "rules", "matchups", "items",
    "builds", "hero_builds", "data_gaps",
)
_SEM_COUNT_CLAIM_KEYS = ("file", "path", "claim", "n", "scope", "owner", "actual", "status", "context")
_SEM_COUNT_NAME_CLAIM_KEYS = ("path", "claim", "n", "owner", "actual", "status")
# name_claims 条目来自 tactics 名称字段：.<板块>.<字段>[i].name 或 .objectives[i].name；
# owner 取自 actual 映射；actual 写 a[owner]，仅自指判定类清单（SELF_INDEX 两项）在带「判定类」时少 1。
_SEM_NAME_CLAIM_PATH_RE = re.compile(r"^\.[a-z_]+(?:\.[a-z_]+)?\[\d+\]\.name$")
_SEM_NAME_CLAIM_SELF_INDEX = ("teamfight.checks", "support_vision.checks")
# check_script_inventory.py 的 _annotations() 把 prefix_unknown 记为 {"file","prefix"}、
# prefix_scope_invalid 记为 {"file","prefix","scope"}，_runbook_partition() 把 role_mismatch 记为
# {"file","role"}（未带合法职责前缀的脚本 roles.get(n) 可为 None）；三个清单此前登记成 str_list，
# 真实报告里为空数组时两种类型都通过，掩盖了错配，这里改回 dict_list 并对照生成器的键序与白名单。
_SEM_INVENTORY_ROLE_PREFIXES = ("说明", "索引", "进度", "配置", "模板", "契约", "构建", "维护",
                                "采集", "发布", "数据", "生成物", "软检查", "审计", "收尾同步")
_SEM_INVENTORY_COUNT_KEYS = (
    "documented", "actual", "undocumented", "ghost",
    "data_documented", "data_actual", "data_undocumented", "data_ghost",
    "docs_documented", "docs_actual", "docs_undocumented", "docs_ghost",
    "schema_documented", "schema_actual", "schema_undocumented", "schema_ghost",
    "top_documented", "top_actual", "top_undocumented", "top_ghost",
    "top_dirs_documented", "top_dirs_actual", "top_dirs_undocumented", "top_dirs_ghost",
    "annotations_entries", "annotations_uncommented", "annotations_prefixed",
    "annotations_prefix_missing", "annotations_prefix_unknown",
    "annotations_prefix_scope_invalid", "annotations_generated",
    "annotations_generated_missing_script",
    "runbook_expected", "runbook_mentioned", "runbook_missing", "runbook_ghost",
    "runbook_role_mismatch",
)
# check_script_inventory.build_report() 顶层按 report = {...} 字面量固定 17 键；_partition/_top_partition/
# _top_dirs_partition 返回的五个子树分区及顶层 partitions 均固定七键；_annotations() 正常与 no-tree-block
# 提前返回都是固定十四键；_runbook_partition() 固定十一键。键序漂移在漂移比对里被 dict 相等忽略，需语义层拦。
_SEM_INVENTORY_TOP_KEYS = (
    "generated_by", "readme", "section", "parse_error", "documented", "actual",
    "undocumented", "ghost", "data", "docs", "schema", "top", "top_dirs",
    "annotations", "runbook", "ok", "counts",
)
_SEM_INVENTORY_PART_KEYS = (
    "section", "parse_error", "documented", "actual", "undocumented", "ghost", "ok",
)
_SEM_INVENTORY_ANNO_KEYS = (
    "section", "parse_error", "entries", "commented", "uncommented", "prefixed",
    "prefix_missing", "prefix_unknown", "prefix_scope_invalid", "prefix_counts",
    "generated", "generated_named", "generated_missing_script", "ok",
)
_SEM_INVENTORY_RUNBOOK_KEYS = (
    "section", "parse_error", "expected", "mentioned", "prose_mentioned", "prose_only",
    "all_mentioned", "missing", "ghost", "role_mismatch", "ok",
)
_SEM_INVENTORY_RUNBOOK_ROLES = ("审计", "软检查", "收尾同步")
# _annotations() 按 TOP_DIR_RE/TOP_ENTRY_RE 把文件行归入五个作用域，SCOPE_ROLES 声明各作用域允许的职责前缀；
# prefix_scope_invalid 即「前缀在十五词词表内但不属该作用域允许集合」，scope 为 null 时允许集合按空集处理。
_SEM_INVENTORY_SCOPE_ROLES = {
    "top": ("说明", "索引", "进度"),
    "docs": ("配置", "说明", "生成物", "构建", "模板"),
    "schema": ("契约",),
    "data": ("数据", "生成物"),
    "scripts": ("构建", "维护", "采集", "发布", "软检查", "审计", "收尾同步"),
}

# audit_skill_plans.build_report() 的返回字典按固定键序构造：顶层八键、errors/warnings 条目
# {"hero","check","detail"}、data_gaps 条目 {"hero","skill"}（外层 for slug in sorted(hb) 保证 hero 非降序，
# 每对 hero/skill 只追加一次）、counts {"heroes","plans"}；check 只可能是下列 21 个检查项名之一，
# 故这些键序/非空/白名单/排序契约都可直接断言。
_SEM_SKILL_TOP_KEYS = ("checked", "strict_convention", "legacy_convention", "legacy_heroes",
                       "data_gaps", "errors", "warnings", "counts")
_SEM_SKILL_MESSAGE_KEYS = ("hero", "check", "detail")
_SEM_SKILL_GAP_KEYS = ("hero", "skill")
_SEM_SKILL_COUNT_KEYS = ("heroes", "plans")
_SEM_SKILL_CHECK_NAMES = (
    "caveat", "confidence", "keys", "order.len", "order.levels", "order.over-level",
    "order.skill.missing", "order.skill.not-in-slots", "order.why.short", "pending.empty",
    "pending.len", "talents.confidence", "talents.len", "talents.levels",
    "talents.pick.missing", "talents.swap.short", "talents.text_zh", "talents.why.short",
    "then.budget-math", "then.no-budget-math", "then.no-lv18",
)

# check_leveling_budget.build_report() 同样按固定键序构造：顶层五键、errors 每项 [slug, 阶段, 说明]
# （外层 for slug in sorted(hb) 使 errors 的 hero 非降序；同一 hero 在 L1/L2 后即 continue，L3 越档循环后
# 也 continue，L3b 仅一条，故同一 hero 的错误阶段必全同，多条时只能全为 L3）、variants 每项
# [slug, "4档技能 N 个", {技能: 档位}]（仅对无错且 4 档数≠3 的 hero 追加，故 variant slug 严格升序且不重复；
# 第546轮起档位表按 sorted(total) 字典序输出，desc 的 N 为无前导零 ASCII 数字，slug/desc/键无首尾空白）。
_SEM_LEVELING_TOP_KEYS = ("checked_strict", "error_count", "errors", "variant_count", "variants")

# check_page_freshness.compare() 只产出七种 diff：value/type/missing-in-page/extra-in-page/length
# 由逐叶比对发出（四键恒为 path/kind/page/fresh），missing-page/unparsable-page 由 build_report()
# 在缺页/解析失败时各发一条根条目（path 恒为空串、diff_count 恒为 1），故这些形状都可直接断言。
# check_page_freshness.build_report() 先按字面量构造十个顶层键，仅在页面可解析时于末尾追加 page_chars；
# site_copy_report() 先放 path/dir/present/extras，再填 extras_detail，present 为假时提前返回（五键），
# 为真时按固定顺序追加 site_sha256/site_bytes/repo_sha256/repo_bytes/same（十键）；仓库页缺失时跳过
# repo_sha256/repo_bytes 直接追加 same（八键）；classify_extra() 每项固定八键。
_SEM_PAGE_TOP_BASE_KEYS = ("generated_by", "page", "ok", "diff_count", "top_keys", "leaf_count",
                           "ignored", "diffs", "version", "site_copy")
_SEM_PAGE_SITE_BASE_KEYS = ("path", "dir", "present", "extras", "extras_detail")
_SEM_PAGE_SITE_FULL_KEYS = _SEM_PAGE_SITE_BASE_KEYS + (
    "site_sha256", "site_bytes", "repo_sha256", "repo_bytes", "same")
_SEM_PAGE_SITE_NO_REPO_KEYS = _SEM_PAGE_SITE_BASE_KEYS + ("site_sha256", "site_bytes", "same")
_SEM_PAGE_EXTRA_KEYS = ("name", "bytes", "sha256", "kind", "docs_path",
                        "docs_bytes", "docs_sha256", "same_as_docs")
_SEM_PAGE_DIFF_KEYS = ("path", "kind", "page", "fresh")
_SEM_PAGE_DIFF_KINDS = ("value", "type", "missing-in-page", "extra-in-page", "length",
                        "missing-page", "unparsable-page")
_SEM_PAGE_DIFF_FAILURE_KINDS = ("missing-page", "unparsable-page")
_SEM_PAGE_GENERATED_BY = "scripts/check_page_freshness.py"
_SEM_PAGE_PAGE_REL = "docs/index.html"
_SEM_PAGE_IGNORED = ["meta/generated_at"]
_SEM_PAGE_SITE_REL_PATH = "../dota2-kb-site/index.html"
_SEM_PAGE_SITE_REL_DIR = "../dota2-kb-site"

_SEM_FIELD_MESSAGES = {
    "nonneg_int": "须为非负整数",
    "bool": "须为布尔值",
    "list": "须为数组",
    "dict": "须为对象",
    "str": "须为字符串",
    "nullable_str": "须为字符串或 null",
    "nullable_nonneg_int": "须为非负整数或 null",
    "nullable_bool": "须为布尔值或 null",
    "str_int_map": "须为字符串到非负整数的对象",
    "str_list": "须为字符串数组",
    "dict_list": "须为对象数组",
}


def _sem_nonneg_int(value):
    """非负整数（排除 bool）。"""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _sem_hex64(value):
    """64 位小写十六进制 SHA256 字符串（与 hashlib.hexdigest() 口径一致）。"""
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _sem_count_actual_key_ok(key):
    """count_claim_report.actual 的键：九个固定键之一，或「<板块>.<判定类后缀>」（板块层不得再带点）。"""
    if key in _SEM_COUNT_ACTUAL_FIXED:
        return True
    if not isinstance(key, str):
        return False
    head, sep, tail = key.rpartition(".")
    return bool(head) and bool(sep) and ("." + tail) in _SEM_COUNT_ACTUAL_SUFFIXES and "." not in head


def _sem_lookup_path(doc, path):
    """按点路径读取嵌套字段；父级不是对象时返回 (False, None) 表示跳过子项。"""
    cur = doc
    for key in path.split("."):
        if not isinstance(cur, dict):
            return False, None
        cur = cur.get(key)
    return True, cur


def _sem_value_matches_rule(value, typ):
    if typ == "nonneg_int":
        return _sem_nonneg_int(value)
    if typ == "bool":
        return isinstance(value, bool)
    if typ == "list":
        return isinstance(value, list)
    if typ == "dict":
        return isinstance(value, dict)
    if typ == "str":
        return isinstance(value, str)
    if typ == "nullable_str":
        return value is None or isinstance(value, str)
    if typ == "nullable_nonneg_int":
        return value is None or _sem_nonneg_int(value)
    if typ == "nullable_bool":
        return value is None or isinstance(value, bool)
    if typ == "str_int_map":
        return isinstance(value, dict) and all(
            isinstance(k, str) and _sem_nonneg_int(v) for k, v in value.items())
    if typ == "str_list":
        return isinstance(value, list) and all(isinstance(x, str) for x in value)
    if typ == "dict_list":
        return isinstance(value, list) and all(isinstance(x, dict) for x in value)
    raise ValueError("unknown semantic field type: %s" % typ)


def _sem_field_issues(label, doc):
    """按 CLOSING_SEMANTIC_FIELD_RULES 校验单份报告的字段类型。"""
    issues = []
    for rule in CLOSING_SEMANTIC_FIELD_RULES:
        if rule["label"] != label:
            continue
        ok, value = _sem_lookup_path(doc, rule["path"])
        if not ok:
            continue
        if not _sem_value_matches_rule(value, rule["type"]):
            issues.append("%s %s" % (rule["path"], _SEM_FIELD_MESSAGES[rule["type"]]))
    return issues


def _closing_report_semantics(label, doc):
    """按单一规则清单校验五份收尾报告的字段类型与算术/集合关系，返回问题说明列表。"""
    if not isinstance(doc, dict):
        return []
    issues = _sem_field_issues(label, doc)

    def bad(where, detail):
        issues.append("%s %s" % (where, detail))

    if label == "data/count_claim_report.json":
        if tuple(doc) != _SEM_COUNT_TOP_KEYS:
            bad("top-level", "顶层键集与顺序须恰为 actual/claim_count/skipped_quoted/skipped_delta/skipped_op/claims_by_source/counts/untagged/unresolved/name_claims")
        claim = doc.get("claim_count") if _sem_nonneg_int(doc.get("claim_count")) else None
        actual = doc.get("actual")
        if isinstance(actual, dict):
            if any(not _sem_count_actual_key_ok(k) or not _sem_nonneg_int(v) for k, v in actual.items()):
                bad("actual", "键须为九个固定键或「板块.<checks|principles|branches|combos>」且值为非负整数")
            elif any(k not in actual for k in _SEM_COUNT_ACTUAL_FIXED):
                bad("actual", "须包含全部九个固定键（缺 %s）"
                    % "/".join(k for k in _SEM_COUNT_ACTUAL_FIXED if k not in actual))
            elif tuple(actual) != _SEM_COUNT_ACTUAL_KEYS:
                bad("actual", "键集与顺序须恰为九项板块键（laning.checks/teamfight.principles/teamfight.checks/support_vision.principles/support_vision.checks/draft.principles/draft.combos/decisions.branches/decisions.checks）后接九个固定键")
        counts = doc.get("counts")
        if isinstance(counts, dict):
            if tuple(counts) != _SEM_COUNT_STATUSES:
                bad("counts", "键集与顺序须为 OK/SNAPSHOT/UNTAGGED")
            vals = [counts.get(k) for k in ("OK", "SNAPSHOT", "UNTAGGED")]
            if claim is not None and all(_sem_nonneg_int(v) for v in vals) and sum(vals) != claim:
                bad("counts", "三分类之和须等于 claim_count")
            if _sem_nonneg_int(counts.get("UNTAGGED")):
                untagged = doc.get("untagged")
                if not isinstance(untagged, list) or len(untagged) != counts["UNTAGGED"]:
                    bad("untagged", "长度须等于 counts.UNTAGGED")
        by_src = doc.get("claims_by_source")
        if isinstance(by_src, dict):
            if tuple(by_src) != _SEM_COUNT_SOURCES:
                bad("claims_by_source", "键集与顺序须为 tactics/inference/index/readme/matchups/items")
            elif all(isinstance(k, str) and _sem_nonneg_int(v) for k, v in by_src.items()):
                if claim is not None and sum(by_src.values()) != claim:
                    bad("claims_by_source", "分源之和须等于 claim_count")
        claim_keys = _SEM_COUNT_CLAIM_KEYS
        untagged = doc.get("untagged")
        if isinstance(untagged, list):
            for idx, item in enumerate(untagged):
                if not (isinstance(item, dict) and all(k in item for k in claim_keys)
                        and all(isinstance(item.get(k), str) for k in ("file", "path", "claim", "scope", "owner", "context"))
                        and _sem_nonneg_int(item.get("n")) and _sem_nonneg_int(item.get("actual"))
                        and item.get("status") == "UNTAGGED"):
                    bad("untagged[%d]" % idx, "须含九键、status 为 UNTAGGED 且 n/actual 为非负整数")
                if isinstance(item, dict) and tuple(item) != claim_keys:
                    bad("untagged[%d]" % idx, "键集与顺序须恰为 file/path/claim/n/scope/owner/actual/status/context")
                if not isinstance(item, dict):
                    continue
                ut_file = item.get("file")
                ut_path = item.get("path")
                ut_claim = item.get("claim")
                ut_scope = item.get("scope")
                ut_owner = item.get("owner")
                ut_n = item.get("n")
                ut_actual = item.get("actual")
                ut_context = item.get("context")
                if isinstance(ut_file, str) and ut_file not in _SEM_COUNT_SOURCES:
                    bad("untagged[%d].file" % idx,
                        "须属六源白名单 tactics/inference/index/readme/matchups/items")
                if isinstance(ut_path, str) and not ut_path.strip():
                    bad("untagged[%d].path" % idx, "须为非空字符串")
                if isinstance(ut_claim, str) and not ut_claim.strip():
                    bad("untagged[%d].claim" % idx, "须为非空字符串")
                if isinstance(ut_scope, str) and ut_scope not in ("", "判定类"):
                    bad("untagged[%d].scope" % idx, "须为空串或「判定类」")
                if isinstance(ut_context, str) and not ut_context.strip():
                    bad("untagged[%d].context" % idx, "须为非空字符串")
                if _sem_nonneg_int(ut_n) and isinstance(ut_claim, str) \
                        and ut_n not in [int(tok) for tok in re.findall(r"\d+", ut_claim)]:
                    bad("untagged[%d].n" % idx, "claim 原文须出现等于 n 的整数")
                if isinstance(ut_owner, str) and isinstance(actual, dict) \
                        and ut_owner not in actual:
                    bad("untagged[%d].owner" % idx, "须为 actual 映射里已有的清单名")
                if isinstance(ut_owner, str) and isinstance(actual, dict) \
                        and ut_owner in actual and _sem_nonneg_int(ut_actual) \
                        and _sem_nonneg_int(actual.get(ut_owner)):
                    gap = actual[ut_owner] - ut_actual
                    self_index_ok = (gap == 1 and ut_owner in _SEM_NAME_CLAIM_SELF_INDEX
                                     and ut_scope == "判定类")
                    if gap != 0 and not self_index_ok:
                        bad("untagged[%d].actual" % idx,
                            "须等于 actual[owner]，仅自指判定类清单带「判定类」时允许少 1")
                if _sem_nonneg_int(ut_n) and _sem_nonneg_int(ut_actual) and ut_n == ut_actual:
                    bad("untagged[%d].n" % idx, "须与 actual 不等（status 为 UNTAGGED 的不一致主张）")
        name_claims = doc.get("name_claims")
        if isinstance(name_claims, list):
            name_keys = _SEM_COUNT_NAME_CLAIM_KEYS
            for idx, item in enumerate(name_claims):
                if not (isinstance(item, dict) and all(k in item for k in name_keys)
                        and all(isinstance(item.get(k), str) for k in ("path", "claim", "owner"))
                        and _sem_nonneg_int(item.get("n")) and _sem_nonneg_int(item.get("actual"))
                        and item.get("status") in ("OK", "SNAPSHOT", "UNTAGGED")):
                    bad("name_claims[%d]" % idx, "须含六键且 status 属三分类")
                if isinstance(item, dict) and tuple(item) != name_keys:
                    bad("name_claims[%d]" % idx, "键集与顺序须恰为 path/claim/n/owner/actual/status")
        if isinstance(name_claims, list):
            for idx, item in enumerate(name_claims):
                if isinstance(item, dict) and isinstance(item.get("path"), str) \
                        and not item["path"].endswith(".name"):
                    bad("name_claims[%d]" % idx, "path 须以 .name 结尾")
        if isinstance(name_claims, list):
            for idx, item in enumerate(name_claims):
                if not isinstance(item, dict):
                    continue
                ncl_path = item.get("path")
                ncl_claim = item.get("claim")
                ncl_owner = item.get("owner")
                ncl_n = item.get("n")
                ncl_actual = item.get("actual")
                ncl_status = item.get("status")
                if isinstance(ncl_path, str) and not _SEM_NAME_CLAIM_PATH_RE.match(ncl_path):
                    bad("name_claims[%d].path" % idx,
                        "须形如 .<板块>.<字段>[<序号>].name 或 .<字段>[<序号>].name")
                if isinstance(ncl_owner, str) and isinstance(actual, dict) \
                        and ncl_owner not in actual:
                    bad("name_claims[%d].owner" % idx, "须为 actual 映射里已有的清单名")
                if isinstance(ncl_owner, str) and isinstance(actual, dict) \
                        and ncl_owner in actual and _sem_nonneg_int(ncl_actual) \
                        and _sem_nonneg_int(actual.get(ncl_owner)):
                    gap = actual[ncl_owner] - ncl_actual
                    self_index_ok = (gap == 1 and ncl_owner in _SEM_NAME_CLAIM_SELF_INDEX
                                     and isinstance(ncl_claim, str) and "判定类" in ncl_claim)
                    if gap != 0 and not self_index_ok:
                        bad("name_claims[%d].actual" % idx,
                            "须等于 actual[owner]，仅自指判定类清单带「判定类」时允许少 1")
                if _sem_nonneg_int(ncl_n) and _sem_nonneg_int(ncl_actual) \
                        and isinstance(ncl_status, str) and (ncl_status == "OK") != (ncl_n == ncl_actual):
                    bad("name_claims[%d].status" % idx, "OK 当且仅当 n 等于 actual")
                if _sem_nonneg_int(ncl_n) and isinstance(ncl_claim, str) \
                        and ncl_n not in [int(tok) for tok in re.findall(r"\d+", ncl_claim)]:
                    bad("name_claims[%d].n" % idx, "claim 原文须出现等于 n 的整数")
        if isinstance(name_claims, list):
            if claim is not None and len(name_claims) > claim:
                bad("name_claims", "条数不得大于 claim_count")
            if isinstance(counts, dict) and all(
                    _sem_nonneg_int(counts.get(k)) for k in _SEM_COUNT_STATUSES):
                if all(isinstance(item, dict) and isinstance(item.get("status"), str)
                       and item.get("status") in _SEM_COUNT_STATUSES for item in name_claims):
                    for status_key in _SEM_COUNT_STATUSES:
                        nm_status_count = sum(
                            1 for item in name_claims if item.get("status") == status_key)
                        if nm_status_count > counts[status_key]:
                            bad("name_claims",
                                "的 %s 条数不得大于 counts.%s" % (status_key, status_key))
        unresolved = doc.get("unresolved")
        if isinstance(unresolved, list):
            for idx, item in enumerate(unresolved):
                shape_ok = (isinstance(item, list) and len(item) == 4
                            and isinstance(item[0], str) and item[0] in _SEM_COUNT_SOURCES
                            and isinstance(item[1], str) and item[1].strip()
                            and isinstance(item[2], str) and item[2].strip()
                            and _sem_nonneg_int(item[3]))
                if not shape_ok:
                    bad("unresolved[%d]" % idx,
                        "须为 [源名, 路径, 原文, 整数] 四元且源名属六源白名单")

    elif label == "data/page_freshness_report.json":
        if tuple(doc) not in (_SEM_PAGE_TOP_BASE_KEYS, _SEM_PAGE_TOP_BASE_KEYS + ("page_chars",)):
            bad("top-level", "顶层键集与顺序须恰为 generated_by/page/ok/diff_count/top_keys/leaf_count/ignored/diffs/version/site_copy（解析成功时末尾可接 page_chars）")
        if (doc.get("generated_by") != _SEM_PAGE_GENERATED_BY
                or doc.get("page") != _SEM_PAGE_PAGE_REL
                or doc.get("ignored") != _SEM_PAGE_IGNORED):
            bad("top-level", "generated_by/page/ignored 须为固定身份常量（scripts/check_page_freshness.py、docs/index.html、[meta/generated_at]）")
        okv = doc.get("ok")
        diff_count = doc.get("diff_count") if _sem_nonneg_int(doc.get("diff_count")) else None
        diffs = doc.get("diffs")
        if isinstance(diffs, list) and diff_count is not None and len(diffs) != min(diff_count, 200):
            bad("diffs", "截断后长度须等于 min(diff_count, 200)")
        if isinstance(okv, bool) and diff_count is not None and okv != (diff_count == 0):
            bad("ok", "须等于 (diff_count == 0)")
        version = doc.get("version")
        if okv is True and (not isinstance(version, str) or not version.strip()):
            bad("version", "页面通过时须为非空字符串")
        elif version is not None and not isinstance(version, str):
            bad("version", "须为字符串或 null")
        pc = doc.get("page_chars")
        if pc is not None and not _sem_nonneg_int(pc):
            bad("page_chars", "须为非负整数")
        elif _sem_nonneg_int(pc) and pc <= 0:
            bad("page_chars", "存在时须为正整数")
        if okv is True:
            tk = doc.get("top_keys")
            lc = doc.get("leaf_count")
            if not (_sem_nonneg_int(tk) and tk > 0 and _sem_nonneg_int(lc) and lc > 0):
                bad("top-level", "页面通过时 top_keys 与 leaf_count 须为正整数")
            if not _sem_nonneg_int(pc) or pc <= 0:
                bad("page_chars", "页面通过时 page_chars 须为正整数且必须存在")
        _diffs = doc.get("diffs")
        _early_failure = (isinstance(_diffs, list) and bool(_diffs)
                          and isinstance(_diffs[0], dict)
                          and _diffs[0].get("kind") in ("missing-page", "unparsable-page"))
        if _early_failure:
            if (doc.get("top_keys") != 0 or doc.get("leaf_count") != 0
                    or doc.get("version") is not None or doc.get("page_chars") is not None):
                bad("diffs", "missing-page/unparsable-page 分支 top_keys/leaf_count 须为 0、version 与 page_chars 须为空或缺失")
        if not _early_failure and not (_sem_nonneg_int(pc) and pc > 0):
            bad("page_chars", "解析成功路径须带正整数 page_chars")
        _dfx = doc.get("diffs")
        if isinstance(_dfx, list):
            failure_seen = 0
            for idx, item in enumerate(_dfx):
                if not isinstance(item, dict):
                    bad("diffs[%d]" % idx, "须为含 path/kind/page/fresh 四键的对象")
                    continue
                if tuple(item) != _SEM_PAGE_DIFF_KEYS:
                    bad("diffs[%d]" % idx, "键集与顺序须为 path/kind/page/fresh")
                kind = item.get("kind")
                path = item.get("path")
                pg = item.get("page")
                fr = item.get("fresh")
                if kind not in _SEM_PAGE_DIFF_KINDS:
                    bad("diffs[%d].kind" % idx,
                        "须属 value/type/missing-in-page/extra-in-page/length/missing-page/unparsable-page")
                    continue
                if kind in _SEM_PAGE_DIFF_FAILURE_KINDS:
                    failure_seen += 1
                    page_ok = pg is None if kind == "missing-page" else (isinstance(pg, str) and bool(pg))
                    if path != "" or fr is not None or not page_ok:
                        bad("diffs[%d]" % idx,
                            "missing-page/unparsable-page 条目 path 须为空串、fresh 须为 null 且 page 分别为 null/非空字符串")
                    continue
                if not (isinstance(path, str) and path):
                    bad("diffs[%d].path" % idx, "须为非空字符串")
                if kind == "missing-in-page":
                    if pg is not None or not (isinstance(fr, str) and fr):
                        bad("diffs[%d]" % idx, "missing-in-page 条目 page 须为 null 且 fresh 为非空字符串")
                elif kind == "extra-in-page":
                    if fr is not None or not (isinstance(pg, str) and pg):
                        bad("diffs[%d]" % idx, "extra-in-page 条目 fresh 须为 null 且 page 为非空字符串")
                elif kind == "length":
                    if not (_sem_nonneg_int(pg) and _sem_nonneg_int(fr)):
                        bad("diffs[%d]" % idx, "length 条目 page 与 fresh 须为非负整数")
                else:
                    if not (isinstance(pg, str) and pg and isinstance(fr, str) and fr):
                        bad("diffs[%d]" % idx, "value/type 条目 page 与 fresh 须为非空字符串")
            if failure_seen and (diff_count != 1 or len(_dfx) != 1):
                bad("diffs", "出现 missing-page/unparsable-page 时 diff_count 须为 1 且 diffs 仅一条")
        sc = doc.get("site_copy")
        if isinstance(sc, dict):
            if (sc.get("path") != _SEM_PAGE_SITE_REL_PATH
                    or sc.get("dir") != _SEM_PAGE_SITE_REL_DIR):
                bad("site_copy", "path/dir 须为固定发布副本相对路径常量（../dota2-kb-site/index.html、../dota2-kb-site）")
            present = sc.get("present")
            same = sc.get("same")
            if not isinstance(present, bool):
                bad("site_copy.present", "须为布尔值")
            if present is False and tuple(sc) != _SEM_PAGE_SITE_BASE_KEYS:
                bad("site_copy", "present 为假时键集与顺序须恰为 path/dir/present/extras/extras_detail")
            elif present is True and tuple(sc) not in (_SEM_PAGE_SITE_FULL_KEYS, _SEM_PAGE_SITE_NO_REPO_KEYS):
                bad("site_copy", "present 为真时键集与顺序须恰为 path/dir/present/extras/extras_detail/site_sha256/site_bytes/repo_sha256/repo_bytes/same（仓库页缺失时为前五键加 site_sha256/site_bytes/same）")
            if present is True and not isinstance(same, bool):
                bad("site_copy.same", "须为布尔值")
            extras = sc.get("extras")
            details = sc.get("extras_detail")
            if not isinstance(extras, list) or not isinstance(details, list):
                bad("site_copy.extras", "extras 与 extras_detail 须为数组")
            else:
                if (any(not isinstance(x, str) for x in extras)
                        or any(extras[i] >= extras[i + 1] for i in range(len(extras) - 1))):
                    bad("site_copy.extras", "须为严格升序且不重复的字符串数组")
                fixed_keys = ("name", "bytes", "sha256", "kind", "docs_path",
                              "docs_bytes", "docs_sha256", "same_as_docs")
                dnames = []
                for idx, item in enumerate(details):
                    if not isinstance(item, dict):
                        dnames.append(None)
                        continue
                    name = item.get("name")
                    dnames.append(name if isinstance(name, str) else None)
                    if tuple(item) != _SEM_PAGE_EXTRA_KEYS:
                        bad("site_copy.extras_detail[%d]" % idx,
                            "键集与顺序须恰为 name/bytes/sha256/kind/docs_path/docs_bytes/docs_sha256/same_as_docs")
                    shape_ok = (
                        all(k in item for k in fixed_keys)
                        and isinstance(name, str) and bool(name)
                        and _sem_nonneg_int(item.get("bytes"))
                        and _sem_hex64(item.get("sha256"))
                        and item.get("kind") in ("docs-shadow", "orphan")
                        and (item.get("docs_path") is None or (isinstance(item.get("docs_path"), str) and bool(item.get("docs_path"))))
                        and (item.get("docs_bytes") is None or _sem_nonneg_int(item.get("docs_bytes")))
                        and (item.get("docs_sha256") is None or _sem_hex64(item.get("docs_sha256")))
                        and (item.get("same_as_docs") is None or isinstance(item.get("same_as_docs"), bool))
                    )
                    if not shape_ok:
                        bad("site_copy.extras_detail[%d]" % idx, "须含固定八键且字段类型与 kind 枚举合法")
                    kind = item.get("kind")
                    if kind == "docs-shadow":
                        expect_path = ("docs/" + name) if isinstance(name, str) else None
                        if not (item.get("docs_path") == expect_path
                                and _sem_nonneg_int(item.get("docs_bytes"))
                                and _sem_hex64(item.get("docs_sha256"))
                                and isinstance(item.get("same_as_docs"), bool)
                                and item.get("same_as_docs") == (item.get("sha256") == item.get("docs_sha256"))
                                and (item.get("same_as_docs") is not True
                                     or item.get("bytes") == item.get("docs_bytes"))):
                            bad("site_copy.extras_detail[%d]" % idx,
                                "docs-shadow 分支 docs_path/docs_bytes/docs_sha256/same_as_docs 须与指纹一致")
                    elif kind == "orphan":
                        if not all(k in item for k in ("docs_path", "docs_bytes", "docs_sha256", "same_as_docs")) or any(
                                item.get(k) is not None for k in ("docs_path", "docs_bytes", "docs_sha256", "same_as_docs")):
                            bad("site_copy.extras_detail[%d]" % idx,
                                "orphan 分支 docs_path/docs_bytes/docs_sha256/same_as_docs 须全为 null")
                if (any(x is None for x in dnames)
                        or any(dnames[i] >= dnames[i + 1] for i in range(len(dnames) - 1))):
                    bad("site_copy.extras_detail", "名字须为严格升序且不重复的字符串序列")
                names = [d.get("name") if isinstance(d, dict) else None for d in details]
                if names != extras:
                    bad("site_copy.extras_detail", "名字顺序须与 extras 一致")
            if present is False:
                leaked = [k for k in ("site_sha256", "site_bytes", "repo_sha256", "repo_bytes", "same")
                          if sc.get(k) is not None]
                if leaked:
                    bad("site_copy", "present 为假时不得带非空指纹或 same 标志")
            if present is True:
                sbytes = sc.get("site_bytes")
                if not _sem_nonneg_int(sbytes):
                    bad("site_copy.site_bytes", "须为非负整数")
                sha = sc.get("site_sha256")
                if not isinstance(sha, str) or not sha:
                    bad("site_copy.site_sha256", "须为非空字符串")
                elif not _sem_hex64(sha):
                    bad("site_copy.site_sha256", "须为 64 位小写十六进制")
                full_layout = tuple(sc) == _SEM_PAGE_SITE_FULL_KEYS
                no_repo_layout = tuple(sc) == _SEM_PAGE_SITE_NO_REPO_KEYS
                if no_repo_layout and same is not False:
                    bad("site_copy.same", "无 repo 指纹时须为 false（仓库页缺失分支）")
                if full_layout:
                    rbytes = sc.get("repo_bytes")
                    if not _sem_nonneg_int(rbytes):
                        bad("site_copy.repo_bytes", "须为非负整数")
                    rsha = sc.get("repo_sha256")
                    if not isinstance(rsha, str) or not rsha:
                        bad("site_copy.repo_sha256", "须为非空字符串")
                    elif not _sem_hex64(rsha):
                        bad("site_copy.repo_sha256", "须为 64 位小写十六进制")
                    bytes_equal = (isinstance(sbytes, int) and not isinstance(sbytes, bool)
                                   and isinstance(rbytes, int) and not isinstance(rbytes, bool)
                                   and sbytes == rbytes)
                    sha_equal = isinstance(sha, str) and isinstance(rsha, str) and sha == rsha
                    if isinstance(same, bool):
                        fp_equal = bytes_equal and sha_equal
                        if same is True and not sha_equal:
                            bad("site_copy", "same 为真时 site_sha256 须等于 repo_sha256")
                        if same is True and not bytes_equal:
                            bad("site_copy", "same 为真时 site_bytes 须等于 repo_bytes")
                        if same is False and fp_equal:
                            bad("site_copy", "same 为假时 site 与 repo 指纹须至少一项不同")

    elif label == "data/script_inventory_report.json":
        if tuple(doc) != _SEM_INVENTORY_TOP_KEYS:
            bad("top-level", "顶层键集与顺序须恰为固定十七键 generated_by/readme/section/parse_error/documented/actual/undocumented/ghost/data/docs/schema/top/top_dirs/annotations/runbook/ok/counts")
        if (doc.get("generated_by") != "scripts/check_script_inventory.py"
                or doc.get("readme") != "README.md"
                or doc.get("section") != "## 目录结构 / scripts/"):
            bad("top-level", "generated_by/readme/section 须为固定报告身份常量")
        counts = doc.get("counts")
        if not (isinstance(counts, dict) and all(
                isinstance(k, str) and _sem_nonneg_int(v) for k, v in counts.items())):
            counts = {}
        raw_counts = doc.get("counts")
        if isinstance(raw_counts, dict) and tuple(raw_counts) != _SEM_INVENTORY_COUNT_KEYS:
            bad("counts", "键集与顺序须恰为固定 37 键")
        def check_part(name, part, prefix, check_ok=True):
            if not isinstance(part, dict):
                bad(name, "须为对象")
                return False
            if name != "scripts" and tuple(part) != _SEM_INVENTORY_PART_KEYS:
                bad(name, "键集与顺序须恰为 section/parse_error/documented/actual/undocumented/ghost/ok")
            good = True
            for k in ("documented", "actual", "undocumented", "ghost"):
                vals = part.get(k)
                if not isinstance(vals, list) or any(not isinstance(x, str) for x in vals):
                    bad("%s.%s" % (name, k), "须为字符串数组")
                    good = False
            if not isinstance(part.get("ok"), bool):
                bad("%s.ok" % name, "须为布尔值")
                good = False
            if good:
                docset = set(part["documented"])
                actset = set(part["actual"])
                if docset - actset != set(part["undocumented"]):
                    bad("%s.undocumented" % name, "须等于 documented 减 actual 的差集")
                if actset - docset != set(part["ghost"]):
                    bad("%s.ghost" % name, "须等于 actual 减 documented 的差集")
                # 第548轮：四个子清单各自去重、actual 严格升序，差集须按源清单原顺序列出。
                for _k in ("documented", "actual", "undocumented", "ghost"):
                    _seq = part[_k]
                    if len(_seq) != len(set(_seq)):
                        bad("%s.%s" % (name, _k), "须不重复")
                _acts = part["actual"]
                if any(_acts[i] >= _acts[i + 1] for i in range(len(_acts) - 1)):
                    bad("%s.actual" % name, "须按字典序严格升序且不重复")
                if part["undocumented"] != [n for n in _acts if n not in docset]:
                    bad("%s.undocumented" % name, "须按 actual 顺序列出 documented 未登记的项")
                if part["ghost"] != [n for n in part["documented"] if n not in actset]:
                    bad("%s.ghost" % name, "须按 documented 顺序列出 actual 缺失的项")
                if check_ok and part["ok"] != (part.get("parse_error") is None and not part["undocumented"] and not part["ghost"]):
                    bad("%s.ok" % name, "须与 parse_error 及未登记/幽灵条目一致")
                for suffix in ("documented", "actual", "undocumented", "ghost"):
                    ck = "%s_%s" % (prefix, suffix) if prefix else suffix
                    if counts.get(ck) != len(part[suffix]):
                        bad("%s.%s" % (name, suffix), "长度须等于 counts.%s" % ck)
            return good
        check_part("scripts", doc, "", check_ok=False)
        for name in ("data", "docs", "schema", "top", "top_dirs"):
            check_part(name, doc.get(name), name)
        anno = doc.get("annotations")
        if isinstance(anno, dict):
            if tuple(anno) != _SEM_INVENTORY_ANNO_KEYS:
                bad("annotations", "键集与顺序须恰为 section/parse_error/entries/commented/uncommented/prefixed/prefix_missing/prefix_unknown/prefix_scope_invalid/prefix_counts/generated/generated_named/generated_missing_script/ok")
            entries = anno.get("entries") if _sem_nonneg_int(anno.get("entries")) else None
            commented = anno.get("commented") if _sem_nonneg_int(anno.get("commented")) else None
            prefixed = anno.get("prefixed") if _sem_nonneg_int(anno.get("prefixed")) else None
            generated = anno.get("generated") if _sem_nonneg_int(anno.get("generated")) else None
            generated_named = anno.get("generated_named") if _sem_nonneg_int(anno.get("generated_named")) else None
            lists = {}
            for k in ("uncommented", "prefix_missing", "prefix_unknown",
                      "prefix_scope_invalid", "generated_missing_script"):
                vals = anno.get(k)
                lists[k] = vals if isinstance(vals, list) else None
            pc = anno.get("prefix_counts")
            if isinstance(pc, dict) and all(isinstance(k, str) and _sem_nonneg_int(v) for k, v in pc.items()):
                pck = list(pc.keys())
                if pck != sorted(pck):
                    bad("annotations.prefix_counts", "键须按字典序严格升序且不重复")
                unknown_pc = [k for k in pck if k not in _SEM_INVENTORY_ROLE_PREFIXES]
                if unknown_pc:
                    bad("annotations.prefix_counts", "键须属职责前缀词表（未知前缀：%s）" % "/".join(unknown_pc))
                if prefixed is not None and sum(pc.values()) != prefixed:
                    bad("annotations.prefix_counts", "之和须等于 prefixed")
            if lists["prefix_unknown"] is not None:
                for idx, item in enumerate(lists["prefix_unknown"]):
                    if not (isinstance(item, dict) and list(item.keys()) == ["file", "prefix"]
                            and all(isinstance(item.get(k), str) for k in ("file", "prefix"))):
                        bad("annotations.prefix_unknown[%d]" % idx,
                            "须恰含 file/prefix 两字符串键且按此顺序")
            if lists["prefix_scope_invalid"] is not None:
                for idx, item in enumerate(lists["prefix_scope_invalid"]):
                    if not (isinstance(item, dict) and list(item.keys()) == ["file", "prefix", "scope"]
                            and all(isinstance(item.get(k), str) for k in ("file", "prefix"))
                            and (item.get("scope") is None or isinstance(item.get("scope"), str))):
                        bad("annotations.prefix_scope_invalid[%d]" % idx,
                            "须恰含 file/prefix/scope 三键，file/prefix 为字符串、scope 为字符串或 null")
            if entries is not None and commented is not None and lists["uncommented"] is not None:
                if entries != commented + len(lists["uncommented"]):
                    bad("annotations", "entries 须等于 commented 加 uncommented 长度")
            if (entries is not None and prefixed is not None
                    and lists["uncommented"] is not None and lists["prefix_missing"] is not None
                    and lists["prefix_unknown"] is not None):
                expect_prefixed = entries - len(lists["uncommented"]) - len(lists["prefix_missing"]) - len(lists["prefix_unknown"])
                if prefixed != expect_prefixed:
                    bad("annotations.prefixed", "须等于 entries 减去未注释、缺前缀与未知前缀长度")
            if generated is not None and generated_named is not None and lists["generated_missing_script"] is not None:
                if generated != generated_named + len(lists["generated_missing_script"]):
                    bad("annotations", "generated 须等于 generated_named 加 generated_missing_script 长度")
            for ck, val in (
                ("annotations_entries", entries),
                ("annotations_uncommented", len(lists["uncommented"]) if lists["uncommented"] is not None else None),
                ("annotations_prefixed", prefixed),
                ("annotations_prefix_missing", len(lists["prefix_missing"]) if lists["prefix_missing"] is not None else None),
                ("annotations_prefix_unknown", len(lists["prefix_unknown"]) if lists["prefix_unknown"] is not None else None),
                ("annotations_prefix_scope_invalid", len(lists["prefix_scope_invalid"]) if lists["prefix_scope_invalid"] is not None else None),
                ("annotations_generated", generated),
                ("annotations_generated_missing_script", len(lists["generated_missing_script"]) if lists["generated_missing_script"] is not None else None),
            ):
                if val is not None and counts.get(ck) != val:
                    bad("annotations", "counts.%s 与分区计数不一致" % ck)
            if (isinstance(anno.get("ok"), bool) and lists["uncommented"] is not None
                    and lists["generated_missing_script"] is not None and lists["prefix_missing"] is not None
                    and lists["prefix_unknown"] is not None and lists["prefix_scope_invalid"] is not None):
                expect_ok = (anno.get("parse_error") is None and not lists["uncommented"]
                             and not lists["generated_missing_script"] and not lists["prefix_missing"]
                             and not lists["prefix_unknown"] and not lists["prefix_scope_invalid"])
                if anno["ok"] != expect_ok:
                    bad("annotations.ok", "须与异常清单及 parse_error 一致")
            # 第527轮：四类注释异常清单的互斥/去重/词表/作用域与 prefix_counts 覆盖语义。
            _unc = lists["uncommented"]
            _pm = lists["prefix_missing"]
            _pu_files = None
            if isinstance(lists["prefix_unknown"], list) and all(
                    isinstance(it, dict) and isinstance(it.get("file"), str) for it in lists["prefix_unknown"]):
                _pu_files = [it["file"] for it in lists["prefix_unknown"]]
            if _unc is not None and _pm is not None and _pu_files is not None:
                _ex_ok = True
                for _seq in (_unc, _pm, _pu_files):
                    if len(_seq) != len(set(_seq)):
                        _ex_ok = False
                if (set(_unc) & set(_pm)) or (set(_unc) & set(_pu_files)) or (set(_pm) & set(_pu_files)):
                    _ex_ok = False
                if not _ex_ok:
                    bad("annotations", "uncommented/prefix_missing/prefix_unknown 的 file 须各自不重复且两两不交")
            if isinstance(lists["prefix_unknown"], list):
                for idx, item in enumerate(lists["prefix_unknown"]):
                    if isinstance(item, dict) and isinstance(item.get("prefix"), str):
                        _up = item["prefix"]
                        if _up in _SEM_INVENTORY_ROLE_PREFIXES or (isinstance(pc, dict) and _up in pc):
                            bad("annotations.prefix_unknown[%d].prefix" % idx,
                                "须不在职责前缀词表且不在 prefix_counts 中")
            _psi_items = lists["prefix_scope_invalid"]
            if isinstance(_psi_items, list) and all(
                    isinstance(it, dict) and isinstance(it.get("file"), str)
                    and isinstance(it.get("prefix"), str)
                    and (it.get("scope") is None or isinstance(it.get("scope"), str))
                    for it in _psi_items):
                _psi_files = [it["file"] for it in _psi_items]
                _excluded = set(_unc or []) | set(_pm or []) | set(_pu_files or [])
                if len(_psi_files) != len(set(_psi_files)) or (set(_psi_files) & _excluded):
                    bad("annotations.prefix_scope_invalid",
                        "file 须不重复且不得与未注释/缺前缀/未知前缀文件相交")
                _need = {}
                for it in _psi_items:
                    _need[it["prefix"]] = _need.get(it["prefix"], 0) + 1
                _pc_ok = isinstance(pc, dict) and all(
                    _sem_nonneg_int(pc.get(k)) and pc.get(k) >= v for k, v in _need.items())
                if not _pc_ok:
                    _miss = [k for k, v in _need.items() if not isinstance(pc, dict)
                             or not _sem_nonneg_int(pc.get(k)) or pc.get(k) < v]
                    bad("annotations.prefix_scope_invalid",
                        "前缀须在 prefix_counts 中且计数不少于出现次数（不足：%s）" % "/".join(_miss))
                for idx, it in enumerate(_psi_items):
                    _sp = it["prefix"]
                    _sc = it.get("scope")
                    if _sp not in _SEM_INVENTORY_ROLE_PREFIXES:
                        bad("annotations.prefix_scope_invalid[%d].prefix" % idx,
                            "prefix 须属职责前缀词表且不属 scope 允许集合")
                    elif _sc is not None and _sc not in _SEM_INVENTORY_SCOPE_ROLES:
                        bad("annotations.prefix_scope_invalid[%d].scope" % idx,
                            "scope 须为 null 或 top/docs/schema/data/scripts 之一")
                    elif _sp in _SEM_INVENTORY_SCOPE_ROLES.get(_sc, ()):
                        bad("annotations.prefix_scope_invalid[%d]" % idx,
                            "prefix 须不属 scope 允许集合（%s 允许 %s）"
                            % (_sc, "/".join(_SEM_INVENTORY_SCOPE_ROLES.get(_sc, ())) or "空"))
            if isinstance(pc, dict) and any(_sem_nonneg_int(v) and v <= 0 for v in pc.values()):
                bad("annotations.prefix_counts", "每项计数须为正整数")
            # 第548轮：generated_missing_script 须为去重字符串数组、每项属 data.documented 且保持其顺序。
            _gms = lists["generated_missing_script"]
            if isinstance(_gms, list):
                if any(not isinstance(x, str) for x in _gms):
                    bad("annotations.generated_missing_script", "须为字符串数组")
                else:
                    if len(_gms) != len(set(_gms)):
                        bad("annotations.generated_missing_script", "须不重复")
                    _ddoc = doc.get("data")
                    _dlist = _ddoc.get("documented") if isinstance(_ddoc, dict) else None
                    if isinstance(_dlist, list) and all(isinstance(x, str) for x in _dlist):
                        if any(x not in _dlist for x in _gms):
                            bad("annotations.generated_missing_script", "每项须属 data.documented")
                        elif _gms != [n for n in _dlist if n in set(_gms)]:
                            bad("annotations.generated_missing_script", "顺序须与 data.documented 一致")
        rb = doc.get("runbook")
        if isinstance(rb, dict):
            if tuple(rb) != _SEM_INVENTORY_RUNBOOK_KEYS:
                bad("runbook", "键集与顺序须恰为 section/parse_error/expected/mentioned/prose_mentioned/prose_only/all_mentioned/missing/ghost/role_mismatch/ok")
            exp_sorted = rb.get("expected")
            if isinstance(exp_sorted, list) and all(isinstance(x, str) for x in exp_sorted):
                if any(exp_sorted[idx] >= exp_sorted[idx + 1] for idx in range(len(exp_sorted) - 1)):
                    bad("runbook.expected", "须按字典序严格升序且不重复")
            rkeys = ("expected", "mentioned", "prose_mentioned", "prose_only",
                     "all_mentioned", "missing", "ghost", "role_mismatch")
            if all(isinstance(rb.get(k), list) for k in rkeys):
                m, p = rb["mentioned"], rb["prose_mentioned"]
                if rb["prose_only"] != [n for n in p if n not in m]:
                    bad("runbook.prose_only", "须等于正文提及中不在表格/命令块提及里的项")
                expect_all = list(m) + [n for n in p if n not in m]
                if rb["all_mentioned"] != expect_all:
                    bad("runbook.all_mentioned", "须等于 mentioned 后接未重复的 prose_mentioned")
                if rb["missing"] != [n for n in rb["expected"] if n not in m]:
                    bad("runbook.missing", "须等于 expected 中未被 mentioned 覆盖的项")
                act_top = doc.get("actual")
                if isinstance(act_top, list):
                    if rb["ghost"] != [n for n in rb["all_mentioned"] if n not in act_top]:
                        bad("runbook.ghost", "须等于 all_mentioned 中不在顶层 actual 的项")
                if isinstance(rb.get("ok"), bool):
                    expect_ok = (rb.get("parse_error") is None and not rb["missing"]
                                 and not rb["ghost"] and not rb["role_mismatch"])
                    if rb["ok"] != expect_ok:
                        bad("runbook.ok", "须与 missing/ghost/role_mismatch 及 parse_error 一致")
            for ck, key in (("runbook_expected", "expected"), ("runbook_mentioned", "mentioned"),
                            ("runbook_missing", "missing"), ("runbook_ghost", "ghost"),
                            ("runbook_role_mismatch", "role_mismatch")):
                if isinstance(rb.get(key), list) and counts.get(ck) != len(rb[key]):
                    bad("runbook", "counts.%s 须等于 %s 长度" % (ck, key))
            rm = rb.get("role_mismatch")
            if isinstance(rm, list):
                for idx, item in enumerate(rm):
                    if not (isinstance(item, dict) and list(item.keys()) == ["file", "role"]
                            and isinstance(item.get("file"), str)
                            and (item.get("role") is None or isinstance(item.get("role"), str))):
                        bad("runbook.role_mismatch[%d]" % idx,
                            "须恰含 file/role 两键且 file 为字符串、role 为字符串或 null")
                    else:
                        rm_role = item.get("role")
                        if isinstance(rm_role, str) and rm_role in _SEM_INVENTORY_RUNBOOK_ROLES:
                            bad("runbook.role_mismatch[%d]" % idx,
                                "role 须为 null 或不属于运行手册三类职责（审计/软检查/收尾同步）")
                        if isinstance(rm_role, str) and rm_role not in _SEM_INVENTORY_ROLE_PREFIXES:
                            bad("runbook.role_mismatch[%d].role" % idx,
                                "role 须为 null 或十五职责前缀词表之一")
            if all(isinstance(rb.get(k), list) for k in ("mentioned", "prose_mentioned")):
                for _k in ("mentioned", "prose_mentioned"):
                    _seq = rb[_k]
                    if all(isinstance(x, str) for x in _seq):
                        if len(_seq) != len(set(_seq)):
                            bad("runbook.%s" % _k, "须为不重复的字符串序列")
                        if any(not re.fullmatch(r"[A-Za-z0-9_-]+\.(?:py|sh)", x) for x in _seq):
                            bad("runbook.%s" % _k, "每项须为非空 *.py/*.sh 脚本文件名")
            _rm = rb.get("role_mismatch")
            if isinstance(_rm, list) and all(isinstance(it, dict) and isinstance(it.get("file"), str) for it in _rm):
                _rm_files = [it["file"] for it in _rm]
                _act = doc.get("actual") if isinstance(doc.get("actual"), list) else None
                _allm = rb.get("all_mentioned") if isinstance(rb.get("all_mentioned"), list) else None
                if (_act is not None and _allm is not None
                        and (len(_rm_files) != len(set(_rm_files))
                             or any(n not in _act or n not in _allm for n in _rm_files))):
                    bad("runbook.role_mismatch",
                        "每项 file 须不重复、属顶层 actual 且出现在 all_mentioned 中")
                elif _allm is not None and _rm_files != [n for n in _allm if n in _rm_files]:
                    bad("runbook.role_mismatch",
                        "file 顺序须与 all_mentioned 中的出现顺序一致")
        for k in ("documented", "actual", "undocumented", "ghost"):
            if isinstance(doc.get(k), list) and counts.get(k) != len(doc[k]):
                bad(k, "长度须等于 counts.%s" % k)
        if isinstance(doc.get("ok"), bool):
            parts = [doc.get(p) for p in ("data", "docs", "schema", "top", "top_dirs", "annotations", "runbook")]
            expect_ok = (doc.get("parse_error") is None and not doc.get("undocumented") and not doc.get("ghost")
                         and all(isinstance(p, dict) and p.get("ok") is True for p in parts))
            if doc["ok"] != expect_ok:
                bad("ok", "须与 parse_error、未登记/幽灵条目及七个子检查一致")

    elif label == "data/leveling_budget_report.json":
        if tuple(doc) != _SEM_LEVELING_TOP_KEYS:
            bad("top-level", "顶层键集与顺序须恰为 checked_strict/error_count/errors/variant_count/variants")
        errs = doc.get("error_count") if _sem_nonneg_int(doc.get("error_count")) else None
        vcnt = doc.get("variant_count") if _sem_nonneg_int(doc.get("variant_count")) else None
        errors = doc.get("errors")
        variants = doc.get("variants")
        if isinstance(errors, list) and errs is not None and errs != len(errors):
            bad("error_count", "须等于 errors 长度")
        if isinstance(errors, list):
            for idx, item in enumerate(errors):
                if not (isinstance(item, list) and len(item) == 3
                        and all(isinstance(x, str) for x in item)
                        and item[1] in ("L1", "L2", "L3")):
                    bad("errors[%d]" % idx, "须为 [slug, 阶段, 说明] 三字符串且阶段属 L1/L2/L3")
                    continue
                if not (item[0].strip() and item[2].strip()):
                    bad("errors[%d]" % idx, "的 slug/阶段/说明 须均为非空字符串")
            err_heroes = [it[0] for it in errors
                          if isinstance(it, list) and len(it) == 3 and isinstance(it[0], str)]
            if len(err_heroes) == len(errors) and any(
                    err_heroes[i] > err_heroes[i + 1] for i in range(len(err_heroes) - 1)):
                bad("errors", "的 hero 须非降序")
            stages_by_hero = {}
            for it in errors:
                if isinstance(it, list) and len(it) == 3 and isinstance(it[0], str) and isinstance(it[1], str):
                    stages_by_hero.setdefault(it[0], []).append(it[1])
            for hero, stages in stages_by_hero.items():
                if len(set(stages)) > 1 or (len(stages) > 1 and any(st != "L3" for st in stages)):
                    bad("errors", "中同一 hero 的阶段须全同且多条时仅可为 L3（%s）" % hero)
        if isinstance(variants, list):
            if vcnt is not None and vcnt != len(variants):
                bad("variant_count", "须等于 variants 长度")
            for idx, item in enumerate(variants):
                if not (isinstance(item, list) and len(item) == 3 and isinstance(item[0], str)
                        and isinstance(item[1], str) and isinstance(item[2], dict)):
                    bad("variants[%d]" % idx, "须为 [slug, desc, dict] 三元数组")
                    continue
                if not (item[0].strip() and item[1].strip()
                        and all(isinstance(k, str) and k.strip() for k in item[2])):
                    bad("variants[%d]" % idx, "的 slug/desc 须为非空字符串且档位表键须为非空字符串")
                if item[0] != item[0].strip():
                    bad("variants[%d]" % idx, "的 slug 不得含首尾空白")
                if item[1] != item[1].strip():
                    bad("variants[%d]" % idx, "的 desc 不得含首尾空白")
                tiers = item[2]
                if any(isinstance(k, str) and k != k.strip() for k in tiers):
                    bad("variants[%d]" % idx, "的档位表键不得含首尾空白")
                if all(isinstance(k, str) for k in tiers):
                    tkeys = list(tiers)
                    if any(tkeys[i] >= tkeys[i + 1] for i in range(len(tkeys) - 1)):
                        bad("variants[%d]" % idx, "的档位表键须按字典序严格升序")
                noted = re.fullmatch(r"4档技能 (0|[1-9][0-9]*) 个", item[1])
                if noted is None:
                    bad("variants[%d]" % idx, "描述须为「4档技能 N 个」")
                    continue
                if not (all(isinstance(k, str) and _sem_nonneg_int(v) and 1 <= v <= 4 for k, v in tiers.items())
                        and sum(tiers.values()) == 14
                        and int(noted.group(1)) == sum(1 for v in tiers.values() if v == 4)):
                    bad("variants[%d]" % idx,
                        "描述里的 4 档个数须等于档位表内值为 4 的技能数、档位表之和为 14 且每值 1~4")
            var_slugs = [it[0] for it in variants if isinstance(it, list) and len(it) == 3 and isinstance(it[0], str)]
            if len(var_slugs) == len(variants) and any(
                    var_slugs[i] >= var_slugs[i + 1] for i in range(len(var_slugs) - 1)):
                bad("variants", "的 slug 须为严格升序且不重复的字符串序列")

    elif label == "data/skill_plan_audit.json":
        if tuple(doc) != _SEM_SKILL_TOP_KEYS:
            bad("top-level", "顶层键集与顺序须恰为 checked/strict_convention/legacy_convention/legacy_heroes/data_gaps/errors/warnings/counts")
        checked = doc.get("checked") if _sem_nonneg_int(doc.get("checked")) else None
        strict = doc.get("strict_convention") if _sem_nonneg_int(doc.get("strict_convention")) else None
        legacy = doc.get("legacy_convention") if _sem_nonneg_int(doc.get("legacy_convention")) else None
        if checked is not None and strict is not None and legacy is not None and checked != strict + legacy:
            bad("checked", "须等于 strict_convention 加 legacy_convention")
        legacy_heroes = doc.get("legacy_heroes")
        if isinstance(legacy_heroes, list) and all(isinstance(x, str) for x in legacy_heroes):
            if legacy is not None and legacy != len(legacy_heroes):
                bad("legacy_convention", "须等于 legacy_heroes 长度")
            if any(legacy_heroes[i] >= legacy_heroes[i + 1] for i in range(len(legacy_heroes) - 1)):
                bad("legacy_heroes", "须为严格升序且不重复的字符串序列")
        for key in ("errors", "warnings"):
            items = doc.get(key)
            if isinstance(items, list):
                for idx, item in enumerate(items):
                    if not (isinstance(item, dict) and set(item) == {"hero", "check", "detail"}
                            and all(isinstance(item.get(k), str) for k in ("hero", "check", "detail"))):
                        bad("%s[%d]" % (key, idx), "须含 hero/check/detail 三字符串")
                    if not isinstance(item, dict):
                        continue
                    if list(item.keys()) != list(_SEM_SKILL_MESSAGE_KEYS):
                        bad("%s[%d]" % (key, idx), "键集与顺序须恰为 hero/check/detail")
                    if all(k in item for k in _SEM_SKILL_MESSAGE_KEYS) and all(
                            isinstance(item.get(k), str) for k in _SEM_SKILL_MESSAGE_KEYS) and any(
                            not item.get(k).strip() for k in _SEM_SKILL_MESSAGE_KEYS):
                        bad("%s[%d]" % (key, idx), "hero/check/detail 须均为非空字符串")
                    chk = item.get("check")
                    if isinstance(chk, str) and chk not in _SEM_SKILL_CHECK_NAMES:
                        bad("%s[%d].check" % (key, idx),
                            "须属生成器检查项白名单（未知检查项：%s）" % chk)
        gaps = doc.get("data_gaps")
        if not isinstance(gaps, list) or any(
                not (isinstance(g, dict) and isinstance(g.get("hero"), str) and isinstance(g.get("skill"), str))
                for g in gaps):
            bad("data_gaps", "须为含 hero 与 skill 字符串的对象数组")
        if isinstance(gaps, list):
            for idx, g in enumerate(gaps):
                if not (isinstance(g, dict) and list(g.keys()) == list(_SEM_SKILL_GAP_KEYS)
                        and all(isinstance(g.get(k), str) and g.get(k).strip() for k in _SEM_SKILL_GAP_KEYS)):
                    bad("data_gaps[%d]" % idx, "须恰含 hero/skill 两字符串键且按此顺序")
            gap_heroes = [g.get("hero") for g in gaps
                          if isinstance(g, dict) and isinstance(g.get("hero"), str)]
            if any(gap_heroes[i] > gap_heroes[i + 1] for i in range(len(gap_heroes) - 1)):
                bad("data_gaps", "hero 须非降序")
            seen_gaps = set()
            dup_gap = False
            for g in gaps:
                if isinstance(g, dict) and isinstance(g.get("hero"), str) and isinstance(g.get("skill"), str):
                    pair = (g["hero"], g["skill"])
                    if pair in seen_gaps:
                        dup_gap = True
                    seen_gaps.add(pair)
            if dup_gap:
                bad("data_gaps", "hero/skill 组合不得重复")
        counts = doc.get("counts")
        if isinstance(counts, dict) and all(isinstance(k, str) and _sem_nonneg_int(v) for k, v in counts.items()):
            heroes = counts.get("heroes")
            plans = counts.get("plans")
            if not _sem_nonneg_int(heroes):
                bad("counts.heroes", "须为非负整数")
            if not _sem_nonneg_int(plans):
                bad("counts.plans", "须为非负整数")
            if checked is not None and _sem_nonneg_int(plans) and plans != checked:
                bad("counts.plans", "须等于 checked")
            if _sem_nonneg_int(heroes) and checked is not None and heroes < checked:
                bad("counts.heroes", "不得小于 checked")
        raw_counts = doc.get("counts")
        if isinstance(raw_counts, dict) and tuple(raw_counts) != _SEM_SKILL_COUNT_KEYS:
            bad("counts", "键集与顺序须恰为 heroes/plans")

    return issues


def _closing_report_drift(doc, live):
    """比较已存软检查报告与实时重算报告：返回可定位的顶层键差异名列表。"""
    if not isinstance(doc, dict) or not isinstance(live, dict):
        return ["对象类型"]
    diffs = []
    seen = set()
    for key in list(live.keys()) + [k for k in doc.keys() if k not in live]:
        if key in seen:
            continue
        seen.add(key)
        if key not in doc:
            diffs.append("缺少键 %s" % key)
        elif key not in live:
            diffs.append("多出键 %s" % key)
        elif doc.get(key) != live.get(key):
            diffs.append(str(key))
    # 第550轮：顶层键集相同但顺序不同也须进入 drift 诊断；缺键/多键时只报缺/多，不混入键序。
    if set(doc.keys()) == set(live.keys()) and list(doc.keys()) != list(live.keys()):
        diffs.append("顶层键序")
    return diffs


def _closing_report_check(label, report_path, live_report=None, loader=None):
    """读取单份软检查报告并与实时重算结果比对，诊断只用相对标签与净化摘要。"""
    doc = None
    try:
        if loader is None:
            with open(report_path, encoding="utf-8") as f:
                doc = json.load(f)
        else:
            doc = json.loads(loader(report_path))
    except Exception as exc:  # noqa: BLE001
        problems = ["%s 读取/解析失败 (%s: %s)" % (
            label, type(exc).__name__,
            _exception_summary(exc, os.path.dirname(os.path.abspath(report_path))))]
        return {
            "ok": False, "problems": problems, "drift": False,
            "diffs": [], "semantic": False, "semantic_issues": [], "top_keys": None,
        }
    problems = []
    if not isinstance(doc, dict):
        problems.append("%s 顶层不是 JSON 对象" % label)
    diffs = []
    if live_report is None:
        problems.append("%s 缺少实时重算结果" % label)
    elif isinstance(doc, dict):
        diffs = _closing_report_drift(doc, live_report)
        if diffs:
            problems.append("%s 与实时重算不一致（%s）" % (label, "、".join(diffs)))
    semantic_issues = _closing_report_semantics(label, doc) if isinstance(doc, dict) else []
    if semantic_issues:
        problems.append("%s 语义校验失败（%s）" % (label, "、".join(semantic_issues)))
    return {
        "ok": not problems,
        "problems": problems,
        "drift": bool(diffs),
        "diffs": diffs,
        "semantic": bool(semantic_issues),
        "semantic_issues": semantic_issues,
        "top_keys": len(doc) if isinstance(doc, dict) else None,
    }


def _closing_reports_check(live_by_label, root=None, loader=None):
    """逐份检查五份实时重算软检查报告：返回汇总 ok、已查份数、漂移份数与全部问题。"""
    base = root or D
    problems = []
    drifted = 0
    semantic = 0
    results = {}
    lives = live_by_label or {}
    for label, fname in CLOSING_REPORT_SPECS:
        path = os.path.join(base, fname)
        res = _closing_report_check(label, path, lives.get(label), loader=loader)
        results[label] = res
        if not res["ok"]:
            problems.extend(res["problems"])
        if res["drift"]:
            drifted += 1
        if res["semantic"]:
            semantic += 1
    return {
        "ok": not problems,
        "checked": len(CLOSING_REPORT_SPECS),
        "drifted": drifted,
        "semantic": semantic,
        "problems": problems,
        "results": results,
    }


def _closing_reports_intake_failure(exc):
    """第551轮：五份收尾报告接入异常分支的守恒分母与固定 info/error 文案（已查/漂移/语义→0、问题 1）。"""
    return {
        "ok": False,
        "checked": 0,
        "drifted": 0,
        "semantic": 0,
        "problems": 1,
        "info": "closing_reports: 收尾一致性检查未通过（1 项问题；已查 0 份、漂移 0 份、语义问题 0 份）",
        "error": "closing_reports: 接入运行失败 %s: %s"
                 % (type(exc).__name__, _exception_summary(exc, ROOT)),
    }


def _closing_counts_crosscheck_issues(counts, reports, selftest_report=None):
    """只读核对主审计 counts 分源计数与五份实时收尾报告、自检汇总报告是否同源一致。"""
    issues = []
    if not isinstance(counts, dict):
        return ["counts 须为对象"]
    if not isinstance(reports, dict):
        return ["实时收尾报告集合须为对象"]

    def _eq_count(key, expected, where):
        got = counts.get(key)
        if not _is_int_not_bool(got) or not _is_int_not_bool(expected) or got != expected:
            issues.append("%s 须与 %s 一致（counts=%r，报告=%r）" % (key, where, got, expected))

    def _len_of(obj, key, where):
        val = obj.get(key) if isinstance(obj, dict) else None
        if not isinstance(val, list):
            issues.append("%s 的 %s 须为数组" % (where, key))
            return None
        return len(val)

    cc = reports.get("data/count_claim_report.json")
    if not isinstance(cc, dict):
        issues.append("缺少实时报告 data/count_claim_report.json")
    else:
        _eq_count("count_claims", cc.get("claim_count"), "count_claim_report.claim_count")
        cc_counts = cc.get("counts")
        if isinstance(cc_counts, dict):
            _eq_count("count_claims_untagged", cc_counts.get("UNTAGGED"),
                      "count_claim_report.counts.UNTAGGED")
        else:
            issues.append("count_claim_report.counts 须为对象")
        n_unres = _len_of(cc, "unresolved", "count_claim_report")
        if n_unres is not None:
            _eq_count("count_claims_unresolved", n_unres,
                      "count_claim_report.unresolved 长度")
        # 第554轮：count_claim_report.actual 的 rules/inferences 须与 counts 同源一致。
        cc_actual = cc.get("actual")
        if not isinstance(cc_actual, dict):
            issues.append("count_claim_report.actual 须为对象")
        else:
            _eq_count("rules", cc_actual.get("rules"),
                      "count_claim_report.actual.rules")
            _eq_count("inference", cc_actual.get("inferences"),
                      "count_claim_report.actual.inferences")

    pf = reports.get("data/page_freshness_report.json")
    if not isinstance(pf, dict):
        issues.append("缺少实时报告 data/page_freshness_report.json")
    else:
        _eq_count("page_freshness_diffs", pf.get("diff_count"),
                  "page_freshness_report.diff_count")
        _eq_count("page_freshness_leaves", pf.get("leaf_count"),
                  "page_freshness_report.leaf_count")
        sc = pf.get("site_copy")
        if not isinstance(sc, dict):
            issues.append("page_freshness_report.site_copy 须为对象")
        else:
            present = sc.get("present")
            want_same = None if present is False else sc.get("same")
            got_same = counts.get("page_freshness_site_copy_same")
            if present is False and got_same is not None:
                issues.append("page_freshness_site_copy_same 在副本未见时须为 null")
            elif present is not True and present is not False:
                issues.append("page_freshness_report.site_copy.present 须为布尔")
            elif want_same is not None and not isinstance(want_same, bool):
                issues.append("page_freshness_report.site_copy.same 须为布尔或 null")
            elif got_same != want_same or (got_same is not None and not isinstance(got_same, bool)):
                issues.append("page_freshness_site_copy_same 须与 page_freshness_report.site_copy.same 一致")
            n_ex = _len_of(sc, "extras", "page_freshness_report.site_copy")
            if n_ex is not None:
                _eq_count("page_freshness_site_extras", n_ex,
                          "page_freshness_report.site_copy.extras 长度")
            detail = sc.get("extras_detail")
            if not isinstance(detail, list):
                issues.append("page_freshness_report.site_copy.extras_detail 须为数组")
            else:
                shadow = [d for d in detail if isinstance(d, dict)
                          and d.get("kind") == "docs-shadow"]
                differs = sum(1 for d in shadow if d.get("same_as_docs") is False)
                _eq_count("page_freshness_site_extras_shadow", len(shadow),
                          "page_freshness_report.site_copy.extras_detail 的 docs-shadow 数")
                _eq_count("page_freshness_site_extras_shadow_differs", differs,
                          "extras_detail 中 same_as_docs=false 数")

    si = reports.get("data/script_inventory_report.json")
    if not isinstance(si, dict):
        issues.append("缺少实时报告 data/script_inventory_report.json")
    else:
        scnt = si.get("counts")
        if isinstance(scnt, dict):
            _eq_count("script_inventory_undocumented", scnt.get("undocumented"),
                      "script_inventory_report.counts.undocumented")
            _eq_count("script_inventory_ghost", scnt.get("ghost"),
                      "script_inventory_report.counts.ghost")
        else:
            issues.append("script_inventory_report.counts 须为对象")
        for part in ("data", "docs", "schema", "top", "top_dirs"):
            pdoc = si.get(part)
            if not isinstance(pdoc, dict):
                issues.append("script_inventory_report.%s 须为对象" % part)
                continue
            for field in ("undocumented", "ghost"):
                n = _len_of(pdoc, field, "script_inventory_report.%s" % part)
                if n is not None:
                    _eq_count("%s_inventory_%s" % (part, field), n,
                              "script_inventory_report.%s.%s 长度" % (part, field))
        anno = si.get("annotations")
        if not isinstance(anno, dict):
            issues.append("script_inventory_report.annotations 须为对象")
        else:
            n_uncom = _len_of(anno, "uncommented", "script_inventory_report.annotations")
            if n_uncom is not None:
                _eq_count("annotations_uncommented", n_uncom,
                          "annotations.uncommented 长度")
            pref = anno.get("prefixed")
            pref_ok = _is_int_not_bool(pref) and pref >= 0
            if not pref_ok:
                issues.append("annotations.prefixed 须为非负整数")
            else:
                _eq_count("annotations_prefixed", pref, "annotations.prefixed")
            pcx = anno.get("prefix_counts")
            if not isinstance(pcx, dict):
                issues.append("annotations.prefix_counts 须为对象")
            else:
                pcx_ok = True
                for pk, pv in pcx.items():
                    if not isinstance(pk, str) or not pk or not _is_int_not_bool(pv) or pv <= 0:
                        issues.append("annotations.prefix_counts 每项计数须为正整数")
                        pcx_ok = False
                        break
                if pcx_ok and pref_ok and sum(pcx.values()) != pref:
                    issues.append("annotations.prefix_counts 之和须等于 annotations.prefixed")
            psi_len = _len_of(anno, "prefix_scope_invalid", "script_inventory_report.annotations")
            if psi_len is not None and pref_ok and psi_len > pref:
                issues.append("annotations.prefix_scope_invalid 长度须不得超过 annotations_prefixed")
            miss = anno.get("prefix_missing")
            unk = anno.get("prefix_unknown")
            if not isinstance(miss, list) or not isinstance(unk, list):
                issues.append("annotations.prefix_missing/prefix_unknown 须为数组")
            else:
                _eq_count("annotations_prefix_invalid", len(miss) + len(unk),
                          "annotations.prefix_missing + prefix_unknown 长度")
            for field, ckey in (
                ("prefix_scope_invalid", "annotations_prefix_scope_invalid"),
                ("generated_missing_script", "annotations_generated_missing_script"),
            ):
                n = _len_of(anno, field, "script_inventory_report.annotations")
                if n is not None:
                    _eq_count(ckey, n, "annotations.%s 长度" % field)
        rb = si.get("runbook")
        if not isinstance(rb, dict):
            issues.append("script_inventory_report.runbook 须为对象")
        else:
            for field in ("missing", "ghost", "role_mismatch", "prose_mentioned", "prose_only"):
                n = _len_of(rb, field, "script_inventory_report.runbook")
                if n is not None:
                    _eq_count("runbook_%s" % field, n, "runbook.%s 长度" % field)

    if selftest_report is None:
        issues.append("缺少实时自检汇总报告")
    elif not isinstance(selftest_report, dict):
        issues.append("实时自检汇总报告须为对象")
    else:
        s_ok = selftest_report.get("ok")
        if not isinstance(s_ok, bool) or counts.get("selftest_summary_ok") is not s_ok:
            issues.append("selftest_summary_ok 须与 selftest_summary_report.ok 一致")
        _eq_count("selftest_summary_suites", selftest_report.get("suite_total"),
                  "selftest_summary_report.suite_total")
        _eq_count("selftest_summary_cases", selftest_report.get("case_total"),
                  "selftest_summary_report.case_total")
        if not _is_int_not_bool(counts.get("selftest_summary_problems")) \
                or counts.get("selftest_summary_problems") < 0:
            issues.append("selftest_summary_problems 须为非负整数")

    spa = reports.get("data/skill_plan_audit.json")
    spa_checked = spa_strict = spa_legacy = None
    if not isinstance(spa, dict):
        issues.append("缺少实时报告 data/skill_plan_audit.json")
    else:
        spa_checked = spa.get("checked")
        spa_strict = spa.get("strict_convention")
        spa_legacy = spa.get("legacy_convention")
        _eq_count("skill_plan_audit_checked", spa_checked,
                  "skill_plan_audit.checked")
        _eq_count("skill_plan_audit_strict", spa_strict,
                  "skill_plan_audit.strict_convention")
        _eq_count("skill_plan_audit_legacy", spa_legacy,
                  "skill_plan_audit.legacy_convention")
        for field, ckey in (
            ("legacy_heroes", "skill_plan_audit_legacy"),
            ("data_gaps", "skill_plan_audit_data_gaps"),
            ("errors", "skill_plan_audit_errors"),
            ("warnings", "skill_plan_audit_warnings"),
        ):
            n = _len_of(spa, field, "skill_plan_audit")
            if n is not None:
                _eq_count(ckey, n, "skill_plan_audit.%s 长度" % field)
        if _is_int_not_bool(spa_checked) and _is_int_not_bool(spa_strict) \
                and _is_int_not_bool(spa_legacy) and spa_checked != spa_strict + spa_legacy:
            issues.append("skill_plan_audit.checked 须等于 strict_convention + legacy_convention")
        spa_counts = spa.get("counts")
        if isinstance(spa_counts, dict):
            _eq_count("skill_plan_audit_plans", spa_counts.get("plans"),
                      "skill_plan_audit.counts.plans")
            if _is_int_not_bool(spa_checked) and _is_int_not_bool(spa_counts.get("plans")) \
                    and spa_counts.get("plans") != spa_checked:
                issues.append("skill_plan_audit.counts.plans 须等于 checked")
            # 第554轮：skill_plan_audit.counts.heroes 须与 counts.heroes 同源一致。
            _eq_count("heroes", spa_counts.get("heroes"),
                      "skill_plan_audit.counts.heroes")
            if isinstance(cc, dict) and isinstance(cc.get("actual"), dict):
                _eq_count("skill_plan_audit_data_gaps", cc["actual"].get("data_gaps"),
                          "count_claim_report.actual.data_gaps")
        else:
            issues.append("skill_plan_audit.counts 须为对象")

    lb = reports.get("data/leveling_budget_report.json")
    lb_checked = None
    if not isinstance(lb, dict):
        issues.append("缺少实时报告 data/leveling_budget_report.json")
    else:
        lb_checked = lb.get("checked_strict")
        _eq_count("leveling_budget_checked_strict", lb_checked,
                  "leveling_budget_report.checked_strict")
        lb_errors = lb.get("error_count")
        _eq_count("leveling_budget_errors", lb_errors,
                  "leveling_budget_report.error_count")
        n_err = _len_of(lb, "errors", "leveling_budget_report")
        if n_err is not None and _is_int_not_bool(lb_errors) and n_err != lb_errors:
            issues.append("leveling_budget_report.error_count 须等于 errors 长度")
        lb_variants = lb.get("variant_count")
        _eq_count("leveling_budget_variants", lb_variants,
                  "leveling_budget_report.variant_count")
        n_var = _len_of(lb, "variants", "leveling_budget_report")
        if n_var is not None and _is_int_not_bool(lb_variants) and n_var != lb_variants:
            issues.append("leveling_budget_report.variant_count 须等于 variants 长度")
        if _is_int_not_bool(lb_checked) and _is_int_not_bool(spa_strict) \
                and lb_checked != spa_strict:
            issues.append("leveling_budget_report.checked_strict 须等于 skill_plan_audit.strict_convention")
        if _is_int_not_bool(lb_checked) and _is_int_not_bool(spa_checked) \
                and lb_checked > spa_checked:
            issues.append("leveling_budget_report.checked_strict 不得超过 skill_plan_audit.checked")
    return issues


def _closing_index_align_issues(reports, index_doc, disk_fps):
    """第555轮：只读核对 page_freshness_report 与 index.json 版本、磁盘页实测指纹的对齐。

    - page_freshness_report.version 非空时须等于 index.json 的 meta.version（页面通过时不得为空）；
    - site_copy.present 为真时，报告里的 repo_bytes/repo_sha256 须等于磁盘 docs/index.html
      实测字节与 SHA256，site_bytes/site_sha256 须等于磁盘发布副本实测字节与 SHA256；
      磁盘仓库页存在时必须带 repo 指纹键；
    - site_copy.present 为假时，磁盘发布副本必须确实不可见。
    disk_fps 由调用方独立读文件算得（不经过 check_page_freshness），值为 None 表示文件不存在。
    """
    issues = []
    if not isinstance(reports, dict):
        return ["实时报告集合须为对象"]
    pf = reports.get("data/page_freshness_report.json")

    idx_ver = None
    if not isinstance(index_doc, dict):
        issues.append("index.json 须为对象")
    else:
        meta = index_doc.get("meta")
        if not isinstance(meta, dict):
            issues.append("index.json 的 meta 须为对象")
        else:
            ver = meta.get("version")
            if not isinstance(ver, str) or not ver.strip():
                issues.append("index.json 的 meta.version 须为非空字符串")
            else:
                idx_ver = ver

    disk_ok = True
    disk = {}
    if not isinstance(disk_fps, dict):
        issues.append("磁盘页指纹须为对象")
        disk_ok = False
    else:
        for nm in ("repo", "site"):
            bv = disk_fps.get(nm + "_bytes")
            sv = disk_fps.get(nm + "_sha256")
            if bv is None and sv is None:
                continue
            if not _sem_nonneg_int(bv) or not _sem_hex64(sv):
                issues.append(
                    "磁盘页指纹 %s_bytes/%s_sha256 须同时为 非负整数与 64 位小写十六进制 或同时为 null"
                    % (nm, nm))
                disk_ok = False
                break
        if disk_ok:
            disk = {
                "repo_bytes": disk_fps.get("repo_bytes"),
                "repo_sha256": disk_fps.get("repo_sha256"),
                "site_bytes": disk_fps.get("site_bytes"),
                "site_sha256": disk_fps.get("site_sha256"),
            }

    if not isinstance(pf, dict):
        issues.append("缺少实时报告 data/page_freshness_report.json")
        return issues

    pf_ok = pf.get("ok")
    pf_ver = pf.get("version")
    if pf_ok is True and (not isinstance(pf_ver, str) or not pf_ver.strip()):
        issues.append("page_freshness_report.version 在页面通过时须为非空字符串")
    elif pf_ver is not None and not isinstance(pf_ver, str):
        issues.append("page_freshness_report.version 须为字符串或 null")
    if idx_ver is not None and isinstance(pf_ver, str) and pf_ver.strip() and pf_ver != idx_ver:
        issues.append(
            "page_freshness_report.version 须等于 index.json meta.version（报告 %s，索引 %s）"
            % (pf_ver, idx_ver))

    sc = pf.get("site_copy")
    if not isinstance(sc, dict):
        issues.append("page_freshness_report.site_copy 须为对象")
        return issues
    present = sc.get("present")
    if not isinstance(present, bool):
        issues.append("page_freshness_report.site_copy.present 须为布尔")
        return issues
    if not disk_ok:
        return issues
    if present is True:
        if disk["repo_bytes"] is None:
            if "repo_sha256" in sc or "repo_bytes" in sc:
                issues.append(
                    "page_freshness_report.site_copy 的 repo 指纹与磁盘 docs/index.html 缺失不符")
        elif "repo_sha256" not in sc or "repo_bytes" not in sc:
            issues.append(
                "page_freshness_report.site_copy 须带 repo_sha256/repo_bytes 与磁盘 docs/index.html 对齐")
        else:
            if sc.get("repo_bytes") != disk["repo_bytes"]:
                issues.append(
                    "page_freshness_report.site_copy.repo_bytes 须等于磁盘 docs/index.html 实测字节（报告 %r，磁盘 %r）"
                    % (sc.get("repo_bytes"), disk["repo_bytes"]))
            if sc.get("repo_sha256") != disk["repo_sha256"]:
                issues.append(
                    "page_freshness_report.site_copy.repo_sha256 须等于磁盘 docs/index.html 实测 SHA256")
        if disk["site_bytes"] is None:
            issues.append("page_freshness_report.site_copy.present 为真但磁盘发布副本不存在")
        else:
            if sc.get("site_bytes") != disk["site_bytes"]:
                issues.append(
                    "page_freshness_report.site_copy.site_bytes 须等于磁盘发布副本实测字节（报告 %r，磁盘 %r）"
                    % (sc.get("site_bytes"), disk["site_bytes"]))
            if sc.get("site_sha256") != disk["site_sha256"]:
                issues.append(
                    "page_freshness_report.site_copy.site_sha256 须等于磁盘发布副本实测 SHA256")
    else:
        if disk["site_bytes"] is not None:
            issues.append("page_freshness_report.site_copy.present 为假但磁盘发布副本存在")
    return issues


_QUALITY_REPORT_TOP_KEYS = (
    "generated_by", "error_count", "warning_count", "info_count",
    "errors", "warnings", "infos", "counts",
)
_QUALITY_COUNTS_KEYS = (
    "heroes", "rules", "inference",
    "count_claims", "count_claims_untagged", "count_claims_unresolved",
    "page_freshness_diffs", "page_freshness_leaves", "page_freshness_site_copy_same",
    "page_freshness_site_extras", "page_freshness_site_extras_shadow",
    "page_freshness_site_extras_shadow_differs",
    "script_inventory_undocumented", "script_inventory_ghost",
    "data_inventory_undocumented", "data_inventory_ghost",
    "docs_inventory_undocumented", "docs_inventory_ghost",
    "schema_inventory_undocumented", "schema_inventory_ghost",
    "top_inventory_undocumented", "top_inventory_ghost",
    "top_dirs_inventory_undocumented", "top_dirs_inventory_ghost",
    "annotations_uncommented", "annotations_prefixed", "annotations_prefix_invalid",
    "annotations_prefix_scope_invalid", "annotations_generated_missing_script",
    "runbook_missing", "runbook_ghost", "runbook_role_mismatch",
    "runbook_prose_mentioned", "runbook_prose_only",
    "selftest_summary_ok", "selftest_summary_suites", "selftest_summary_cases",
    "selftest_summary_problems",
    "skill_plan_audit_checked", "skill_plan_audit_strict", "skill_plan_audit_legacy",
    "skill_plan_audit_data_gaps", "skill_plan_audit_errors", "skill_plan_audit_warnings",
    "skill_plan_audit_plans",
    "leveling_budget_checked_strict", "leveling_budget_errors",
    "leveling_budget_variants",
    "closing_reports_ok", "closing_reports_checked", "closing_reports_drifted",
    "closing_reports_semantic", "closing_reports_problems",
    "schema_contract_definitions", "schema_contract_problems",
    "quality_report_contract_problems", "quality_report_contract_count_keys",
)
_QUALITY_COUNTS_BOOL_KEYS = (
    "page_freshness_site_copy_same", "selftest_summary_ok", "closing_reports_ok",
)
_QUALITY_COUNTS_INT_KEYS = tuple(
    k for k in _QUALITY_COUNTS_KEYS if k not in _QUALITY_COUNTS_BOOL_KEYS
)
_QUALITY_INFO_LABEL_SEQUENCE = (
    "schema_contract", "matchups.json", "stats_source_contract", "count_claims",
    "page_freshness", "script_inventory", "script_inventory", "script_inventory",
    "script_inventory", "script_inventory", "script_inventory", "script_inventory",
    "script_inventory", "selftest_summary", "closing_reports",
    "closing_counts_crosscheck", "quality_report_contract",
)
# 第535轮：info 固定 17 行与标签顺序；错误/警告须以相对问题标签开头。
# （script_inventory 8 行来自五个子树分区、注释与口径表两条；其余九类各一条，合计 17。）
_QUALITY_INFO_LABELS = tuple(dict.fromkeys(_QUALITY_INFO_LABEL_SEQUENCE))
_QUALITY_DIAG_ABS_PATH_RE = re.compile(
    r"(?:^|[\s\"\'(=，;；|])(?:/(?:home|Users|tmp|var|private)/|[A-Za-z]:\\|file://)")
_QUALITY_DIAG_ASCII_TAG_RE = re.compile(
    r"^([A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*)(?:: |：| )(.+)$")
_QUALITY_DIAG_CJK_TAG_RE = re.compile(
    r"^([\u4e00-\u9fff][\u4e00-\u9fffA-Za-z0-9_.-]{0,15})(?:: |：)(.+)$")


_SCHEMA_TOP_KEYS = (
    "$schema", "title", "description", "definitions", "hero", "item",
    "matchup", "tactic_timing", "patch_stats_hero", "hero_build",
)
_SCHEMA_CONTRACT_SPECS = (
    ("hero", "heroes"),
    ("item", "items"),
    ("matchup", "matchups"),
    ("tactic_timing", "timings"),
    ("patch_stats_hero", "heroes"),
    ("hero_build", "heroes"),
)


def _schema_walk_node(schema, path):
    """按固定键路径取 schema 子节点；任一层不是对象则返回 None。"""
    node = schema
    for key in path:
        if not isinstance(node, dict):
            return None
        node = node.get(key)
    return node


def _schema_object_contract_issues(label, objects, node, schema_root):
    """只读核对一组嵌套对象的 required 命中、字段并集无漂移，以及 enum/minimum/maximum。"""
    issues = []
    if not isinstance(node, dict):
        return ["%s: 缺少定义对象" % label]
    props = node.get("properties")
    if not isinstance(props, dict) or not props:
        return ["%s: properties 须为非空对象" % label]
    req = node.get("required")
    if req is not None and not isinstance(req, list):
        issues.append("%s: required 须为数组" % label)
        req = []
    req = req or []
    if not objects:
        issues.append("%s: 实际嵌套对象为空" % label)
        return issues
    seen = set()
    missing_req = {}
    bad_rows = 0
    for obj in objects:
        if not isinstance(obj, dict):
            bad_rows += 1
            continue
        for f in req:
            if f not in obj:
                missing_req[f] = missing_req.get(f, 0) + 1
        seen.update(obj.keys())
    if bad_rows:
        issues.append("%s: 有 %d 个实际嵌套对象不是对象" % (label, bad_rows))
    if missing_req:
        issues.append("%s: 实际对象缺少 required 字段 %s" % (
            label, ", ".join("%s(%d个)" % (k, v) for k, v in sorted(missing_req.items()))))
    unknown = sorted(seen - set(props))
    phantom = sorted(set(props) - seen)
    if unknown:
        issues.append("%s: 实际对象出现 schema 未声明字段 %s" % (label, unknown))
    if phantom:
        issues.append("%s: schema 声明字段在实际对象中不存在 %s" % (label, phantom))

    for field, spec in props.items():
        if not isinstance(spec, dict):
            continue
        enum = spec.get("enum")
        if enum is None:
            ref = spec.get("$ref")
            if isinstance(ref, str) and ref.startswith("#/definitions/"):
                dname = ref.split("/")[-1]
                enum = ((schema_root.get("definitions") or {}).get(dname) or {}).get("enum")
        vals = [o[field] for o in objects if isinstance(o, dict) and field in o]
        if enum is not None:
            bad_vals = sorted({str(v) for v in vals if v not in enum})
            if bad_vals:
                issues.append("%s: %s 非法 %s" % (label, field, bad_vals))
        minv = spec.get("minimum")
        maxv = spec.get("maximum")
        if minv is not None or maxv is not None:
            out_of_range = set()
            for v in vals:
                if isinstance(v, bool) or not isinstance(v, (int, float)):
                    continue
                if (minv is not None and v < minv) or (maxv is not None and v > maxv):
                    out_of_range.add(str(v))
            if out_of_range:
                issues.append("%s: %s 超出范围 %s" % (label, field, sorted(out_of_range)))
    return issues


def _schema_public_counts_issues(label, builds, node, item_ids):
    """只读核对 hero_build.public_counts 映射：两套四键分支、非负整数与映射键属装备库。"""
    issues = []
    if not isinstance(node, dict):
        return ["%s: 缺少定义对象" % label]
    ap = node.get("additionalProperties")
    if not isinstance(ap, dict):
        return ["%s: additionalProperties 须为定义对象" % label]
    branches = ap.get("anyOf")
    if not isinstance(branches, list) or len(branches) != 2:
        return ["%s: anyOf 须为两分支数组" % label]
    branch_specs = []
    for idx, branch in enumerate(branches):
        if not isinstance(branch, dict):
            issues.append("%s: anyOf[%d] 不是对象" % (label, idx))
            continue
        req = branch.get("required")
        props = branch.get("properties")
        if (not isinstance(req, list) or len(req) != 4
                or not all(isinstance(k, str) for k in req) or len(set(req)) != 4):
            issues.append("%s: anyOf[%d] required 须为四个唯一字符串" % (label, idx))
            continue
        if not isinstance(props, dict) or set(props) != set(req):
            issues.append("%s: anyOf[%d] required 与 properties 键集不一致" % (label, idx))
            continue
        if branch.get("additionalProperties") is not False:
            issues.append("%s: anyOf[%d] 须设 additionalProperties=false" % (label, idx))
        bad_prop = []
        for k in req:
            spec = props.get(k)
            if (not isinstance(spec, dict) or spec.get("type") != "integer"
                    or spec.get("minimum") != 0):
                bad_prop.append(k)
        if bad_prop:
            issues.append("%s: anyOf[%d] 计数属性须为 integer 且 minimum=0 %s"
                          % (label, idx, sorted(bad_prop)))
        branch_specs.append((set(req), props))
    if len(branch_specs) != 2:
        return issues
    if branch_specs[0][0] == branch_specs[1][0]:
        issues.append("%s: anyOf 两分支键集不得相同" % label)

    entries = 0
    maps = 0
    empty_maps = 0
    bad_rows = 0
    unmatched = 0
    unmatched_shapes = set()
    non_int = 0
    below_min = 0
    unknown_items = set()
    mixed_heroes = 0
    for build in builds:
        if not isinstance(build, dict) or "public_counts" not in build:
            continue
        pc = build.get("public_counts")
        if not isinstance(pc, dict):
            bad_rows += 1
            continue
        maps += 1
        if not pc:
            empty_maps += 1
            continue
        hero_id = build.get("hero_id") or build.get("id") or "?"
        shapes = set()
        for item_id, stats in pc.items():
            entries += 1
            if item_ids is not None and item_id not in item_ids:
                unknown_items.add(str(item_id))
            if not isinstance(stats, dict):
                bad_rows += 1
                continue
            keys = set(stats)
            matched = None
            for idx, (req_set, props) in enumerate(branch_specs):
                if keys == req_set:
                    matched = (idx, req_set, props)
                    break
            if matched is None:
                unmatched += 1
                unmatched_shapes.add(tuple(sorted(keys)))
                continue
            idx, req_set, props = matched
            shapes.add(idx)
            for k, v in stats.items():
                spec = props.get(k) or {}
                if isinstance(v, bool) or not isinstance(v, int):
                    non_int += 1
                    continue
                minv = spec.get("minimum")
                if isinstance(minv, (int, float)) and v < minv:
                    below_min += 1
        if len(shapes) > 1:
            mixed_heroes += 1
    if bad_rows:
        issues.append("%s: 有 %d 个映射或计数对象不是对象" % (label, bad_rows))
    if maps == 0 or entries == 0:
        issues.append("%s: 实际嵌套映射为空" % label)
    if empty_maps:
        issues.append("%s: 有 %d 位英雄的映射为空对象" % (label, empty_maps))
    if unmatched:
        issues.append("%s: %d 条计数对象不符合任一声明的四键形状 %s" % (
            label, unmatched, sorted(unmatched_shapes)[:6]))
    if non_int:
        issues.append("%s: 计数须为非负整数，非法 %d 处" % (label, non_int))
    if below_min:
        issues.append("%s: 计数低于最小值 %d 处" % (label, below_min))
    if unknown_items:
        issues.append("%s: 映射键不在装备库 %s" % (label, sorted(unknown_items)[:8]))
    if mixed_heroes:
        issues.append("%s: %d 位英雄混用两套键名" % (label, mixed_heroes))
    return issues


def _schema_contract_issues(schema, datasets):
    """只读核对 schema 与核心数据字段并集：顶层与嵌套对象的 required、字段并集、枚举和范围。"""
    issues = []
    if not isinstance(schema, dict):
        return ["顶层不是对象"]
    missing_top = [k for k in _SCHEMA_TOP_KEYS if k not in schema]
    extra_top = [k for k in schema if k not in _SCHEMA_TOP_KEYS]
    if missing_top:
        issues.append("顶层缺少定义键 %s" % missing_top)
    if extra_top:
        issues.append("顶层出现未登记定义键 %s" % extra_top)
    for name, _ in _SCHEMA_CONTRACT_SPECS:
        node = schema.get(name)
        if not isinstance(node, dict):
            issues.append("%s: 缺少定义对象" % name)
            continue
        req = node.get("required")
        props = node.get("properties")
        if not isinstance(req, list) or not req:
            issues.append("%s: required 须为非空数组" % name)
            req = []
        if not isinstance(props, dict) or not props:
            issues.append("%s: properties 须为非空对象" % name)
            props = {}
        rows = datasets.get(name)
        if not isinstance(rows, list) or not rows:
            issues.append("%s: 实际数据集为空或不是数组" % name)
            continue
        missing_req = {}
        seen = set()
        bad_rows = 0
        for row in rows:
            if not isinstance(row, dict):
                bad_rows += 1
                continue
            for f in req:
                if f not in row:
                    missing_req[f] = missing_req.get(f, 0) + 1
            seen.update(row.keys())
        if bad_rows:
            issues.append("%s: 有 %d 条实际条目不是对象" % (name, bad_rows))
        if missing_req:
            issues.append("%s: 实际条目缺少 required 字段 %s" % (
                name, ", ".join("%s(%d条)" % (k, v) for k, v in sorted(missing_req.items()))))
        unknown = sorted(seen - set(props))
        phantom = sorted(set(props) - seen)
        if unknown:
            issues.append("%s: 实际条目出现 schema 未声明字段 %s" % (name, unknown))
        if phantom:
            issues.append("%s: schema 声明字段在实际条目中不存在 %s" % (name, phantom))
        if name == "matchup":
            basis_enum = ((props.get("basis") or {}).get("enum") or [])
            bad_basis = sorted({
                str(r.get("basis")) for r in rows
                if isinstance(r, dict) and r.get("basis") not in basis_enum
            })
            if bad_basis:
                issues.append("matchup: basis 非法 %s" % bad_basis)
        if name == "item":
            ct_node = ((props.get("counter_targets") or {}).get("items") or {})
            ct_req = ct_node.get("required") or []
            ct_enum = (((ct_node.get("properties") or {}).get("basis") or {}).get("enum") or [])
            ct_bad = []
            for row in rows:
                if not isinstance(row, dict):
                    continue
                for ct in (row.get("counter_targets") or []):
                    if not isinstance(ct, dict):
                        ct_bad.append("%s:item 非对象" % row.get("id"))
                        continue
                    miss = [f for f in ct_req if f not in ct]
                    if miss or ct.get("basis") not in ct_enum:
                        ct_bad.append("%s:缺%s/basis=%s" % (row.get("id"), miss, ct.get("basis")))
            if ct_bad:
                issues.append("item: counter_targets 契约不符 %s" % ct_bad[:8])

    def _rows(name):
        rows = datasets.get(name)
        if not isinstance(rows, list):
            return []
        return [r for r in rows if isinstance(r, dict)]

    hero_rows = _rows("hero")
    base_objs = [r["base_stats"] for r in hero_rows if "base_stats" in r]
    if any("base_stats" not in r for r in hero_rows):
        issues.append("hero.base_stats: %d 条英雄缺少 base_stats" % sum("base_stats" not in r for r in hero_rows))
    issues.extend(_schema_object_contract_issues(
        "hero.base_stats", base_objs,
        _schema_walk_node(schema, ("hero", "properties", "base_stats")), schema))

    item_rows = _rows("item")
    ct_objs = [ct for r in item_rows for ct in (r.get("counter_targets") or [])]
    issues.extend(_schema_object_contract_issues(
        "item.counter_targets", ct_objs,
        _schema_walk_node(schema, ("item", "properties", "counter_targets", "items")), schema))

    build_rows = _rows("hero_build")
    issues.extend(_schema_object_contract_issues(
        "hero_build.source", [r["source"] for r in build_rows if "source" in r],
        _schema_walk_node(schema, ("hero_build", "properties", "source")), schema))
    issues.extend(_schema_object_contract_issues(
        "hero_build.review", [r["review"] for r in build_rows if "review" in r],
        _schema_walk_node(schema, ("hero_build", "properties", "review")), schema))
    sp_objs = [r["skill_plan"] for r in build_rows if "skill_plan" in r]
    issues.extend(_schema_object_contract_issues(
        "hero_build.skill_plan", sp_objs,
        _schema_walk_node(schema, ("hero_build", "properties", "skill_plan")), schema))
    order_objs = []
    talent_objs = []
    for sp in sp_objs:
        if not isinstance(sp, dict):
            continue
        order = sp.get("order")
        if isinstance(order, list):
            order_objs.extend(order)
        elif order is not None:
            issues.append("hero_build.skill_plan.order: 实际值不是数组")
        talents = sp.get("talents")
        if isinstance(talents, list):
            talent_objs.extend(talents)
        elif talents is not None:
            issues.append("hero_build.skill_plan.talents: 实际值不是数组")
    issues.extend(_schema_object_contract_issues(
        "hero_build.skill_plan.order", order_objs,
        _schema_walk_node(schema, ("hero_build", "properties", "skill_plan", "properties", "order", "items")), schema))
    issues.extend(_schema_object_contract_issues(
        "hero_build.skill_plan.talents", talent_objs,
        _schema_walk_node(schema, ("hero_build", "properties", "skill_plan", "properties", "talents", "items")), schema))
    item_ids = {r.get("id") for r in item_rows if r.get("id")}
    issues.extend(_schema_public_counts_issues(
        "hero_build.public_counts", build_rows,
        _schema_walk_node(schema, ("hero_build", "properties", "public_counts")), item_ids))
    return issues


_MATCHUP_STATS_TOP_KEYS = ("meta", "validation", "heroes")
_PATCH_STATS_TOP_KEYS = ("meta", "heroes", "tiers", "top")
_MATCHUP_THRESHOLD_KEYS = ("30", "50")
_PATCH_TIER_KEYS = ("S", "A", "B", "C", "D")


def _stats_source_contract_issues(matchup_stats, patch_stats, heroes_doc):
    """只读核对 matchup_stats/patch_stats 的 meta 计数、分源条目数量与内部算术一致性。"""
    issues = []

    def _num(v):
        return isinstance(v, (int, float)) and not isinstance(v, bool)

    def _snapshot_ts_ok(v):
        if not isinstance(v, str) or not re.match(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}$", v):
            return False
        try:
            return datetime.strptime(v, "%Y-%m-%d %H:%M").strftime("%Y-%m-%d %H:%M") == v
        except ValueError:
            return False

    hero_rows = []
    if isinstance(heroes_doc, dict) and isinstance(heroes_doc.get("heroes"), list):
        hero_rows = [h for h in heroes_doc["heroes"] if isinstance(h, dict)]
    hero_slugs = {h.get("id") for h in hero_rows if isinstance(h.get("id"), str)}
    base_map = {}
    for h in hero_rows:
        bs = h.get("base_stats") if isinstance(h.get("base_stats"), dict) else {}
        bid = bs.get("id")
        if _is_int_not_bool(bid):
            base_map[bid] = h.get("id")
    base_id_by_slug = {v: k for k, v in base_map.items()}

    # ---------- matchup_stats.json ----------
    if not isinstance(matchup_stats, dict):
        issues.append("matchup_stats: 顶层须为对象")
    else:
        if tuple(matchup_stats.keys()) != _MATCHUP_STATS_TOP_KEYS:
            issues.append("matchup_stats: 顶层键集与顺序须为 meta/validation/heroes")
        ms_meta = matchup_stats.get("meta")
        ms_val = matchup_stats.get("validation")
        ms_heroes = matchup_stats.get("heroes")
        if not isinstance(ms_meta, dict):
            issues.append("matchup_stats: meta 须为对象")
            ms_meta = {}
        ms_fetched = ms_meta.get("fetched_at")
        fetched_ok = _snapshot_ts_ok(ms_fetched)
        if not fetched_ok:
            issues.append("matchup_stats: meta.fetched_at 须为 YYYY-MM-DD HH:MM 有效时间戳")
        ms_title = ms_meta.get("title")
        if not isinstance(ms_title, str) or not ms_title.strip():
            issues.append("matchup_stats: meta.title 须为非空字符串")
        ms_desc = ms_meta.get("description")
        if not isinstance(ms_desc, str) or not ms_desc.strip():
            issues.append("matchup_stats: meta.description 须为非空字符串")
        ms_patch = ms_meta.get("patch")
        if not isinstance(ms_patch, str) or ms_patch != "pending":
            issues.append("matchup_stats: meta.patch 须保持 pending（补丁归属未逐条核实）")
        ms_src = ms_meta.get("source")
        if not isinstance(ms_src, str) or not ms_src.strip():
            issues.append("matchup_stats: meta.source 须为非空公开来源说明")
        elif not ("OpenDota" in ms_src and "公开" in ms_src and "非对手个人资料" in ms_src):
            issues.append("matchup_stats: meta.source 须明确 OpenDota 公开聚合且非对手个人资料")
        ms_method = ms_meta.get("method")
        if (not isinstance(ms_method, str)
                or not all(tok in ms_method for tok in (
                    "raw=wins/games_played", "baseline=", "delta=raw-baseline"))):
            issues.append(
                "matchup_stats: meta.method 须写明 raw=wins/games_played、baseline 与 delta=raw-baseline 口径")
        ms_caveats = ms_meta.get("caveats")
        if (not isinstance(ms_caveats, list) or not ms_caveats
                or any(not isinstance(c, str) or not c.strip() for c in ms_caveats)):
            issues.append("matchup_stats: meta.caveats 须为非空字符串列表")
        elif len(set(ms_caveats)) != len(ms_caveats):
            issues.append("matchup_stats: meta.caveats 条目不得重复")
        else:
            caveat_text = " ".join(ms_caveats)
            if not ("样本量" in caveat_text and "弱证据" in caveat_text):
                issues.append("matchup_stats: meta.caveats 须保留样本量偏小与 delta 弱证据声明")
            if not ("patch" in caveat_text and "pending" in caveat_text):
                issues.append("matchup_stats: meta.caveats 须保留补丁归属未核实（patch pending）声明")
        if not isinstance(ms_heroes, dict):
            issues.append("matchup_stats: heroes 须为对象")
            ms_heroes = {}
        ms_slugs = []
        bad_entries = bad_keys = bad_vs = dup_opp = unknown_opp = unsorted_vs = 0
        sum_mismatch = 0
        for key, ent in ms_heroes.items():
            if not isinstance(key, str) or not key.isdigit():
                bad_keys += 1
            if not isinstance(ent, dict):
                bad_entries += 1
                continue
            slug = ent.get("slug")
            ms_slugs.append(slug)
            if not isinstance(slug, str) or (hero_slugs and slug not in hero_slugs):
                bad_entries += 1
            if base_map and (not isinstance(key, str) or not key.isdigit() or base_map.get(int(key)) != slug):
                bad_keys += 1
            games = ent.get("games")
            baseline = ent.get("baseline")
            if (not _is_int_not_bool(games) or games <= 0
                    or not _num(baseline) or not (0 <= baseline <= 1)):
                bad_entries += 1
            vs = ent.get("vs")
            if not isinstance(vs, list) or not vs:
                bad_vs += 1
                continue
            opp_ids = []
            prev_games = None
            sum_games = 0
            bad_vs_here = False
            for row in vs:
                if not (isinstance(row, list) and len(row) == 3):
                    bad_vs_here = True
                    continue
                oid, g, wr = row
                if (not _is_int_not_bool(oid) or not _is_int_not_bool(g) or g <= 0
                        or not _num(wr) or not (0 <= wr <= 1)):
                    bad_vs_here = True
                    continue
                opp_ids.append(oid)
                sum_games += g
                if prev_games is not None and g > prev_games:
                    unsorted_vs += 1
                prev_games = g
            if bad_vs_here:
                bad_vs += 1
            if len(opp_ids) != len(set(opp_ids)):
                dup_opp += 1
            if base_map and any(oid not in base_map for oid in opp_ids):
                unknown_opp += 1
            if _is_int_not_bool(games) and games != sum_games:
                sum_mismatch += 1

        if tuple(ms_heroes.keys()) and len(ms_slugs) != len(set(ms_slugs)):
            issues.append("matchup_stats: heroes slug 须唯一")
        cnt = ms_meta.get("count")
        if (not _is_int_not_bool(cnt) or cnt != len(ms_heroes)
                or (hero_slugs and (len(ms_slugs) != len(hero_slugs) or set(ms_slugs) != hero_slugs))):
            issues.append("matchup_stats: meta.count 须等于 heroes 条目数并覆盖 heroes.json 英雄集")
        if bad_keys:
            issues.append("matchup_stats: heroes 数字键须与英雄 base_stats.id 对应（%d 处）" % bad_keys)
        if bad_entries:
            issues.append("matchup_stats: heroes 条目字段类型/范围不合法（%d 处）" % bad_entries)
        if sum_mismatch:
            issues.append("matchup_stats: 每个英雄 games 须等于 vs 三项组场次合计（%d 处）" % sum_mismatch)
        if bad_vs:
            issues.append("matchup_stats: heroes.vs 须为 [对手id, 场次, 胜率] 三元组且胜率 0..1")
        if dup_opp:
            issues.append("matchup_stats: heroes.vs 对手 id 不得重复（%d 个英雄）" % dup_opp)
        if unknown_opp:
            issues.append("matchup_stats: heroes.vs 引用不存在英雄（%d 个英雄）" % unknown_opp)
        if unsorted_vs:
            issues.append("matchup_stats: heroes.vs 须按场次降序（%d 处逆序）" % unsorted_vs)

        if not isinstance(ms_val, dict):
            issues.append("matchup_stats: validation 须为对象")
        else:
            cm = ms_val.get("curated_matchups")
            if not _is_int_not_bool(cm) or cm < 0:
                issues.append("matchup_stats: validation.curated_matchups 须为非负整数快照")
            cm_as_of = ms_val.get("curated_matchups_as_of")
            if not _snapshot_ts_ok(cm_as_of):
                issues.append(
                    "matchup_stats: validation.curated_matchups_as_of 须为 YYYY-MM-DD HH:MM 有效时间戳")
            elif fetched_ok and cm_as_of != ms_fetched:
                issues.append(
                    "matchup_stats: validation.curated_matchups_as_of 须等于 meta.fetched_at（同一历史快照）")
            ths = ms_val.get("thresholds")
            if not isinstance(ths, dict) or tuple(ths.keys()) != _MATCHUP_THRESHOLD_KEYS:
                issues.append("matchup_stats: validation.thresholds 键集与顺序须恰为 30/50")
                ths = {}
            for tkey in _MATCHUP_THRESHOLD_KEYS:
                tv = ths.get(tkey)
                if not isinstance(tv, dict):
                    issues.append("matchup_stats: validation 门槛 %s 须为对象" % tkey)
                    continue
                need = ("checked", "sign_agree", "sign_agree_rate", "supported",
                        "weak", "contradicted", "contradicted_list", "supported_sample")
                if any(k not in tv for k in need):
                    issues.append("matchup_stats: validation 门槛 %s 缺少字段" % tkey)
                    continue
                ints_ok = all(_is_int_not_bool(tv.get(k)) and tv.get(k) >= 0
                              for k in ("checked", "sign_agree", "supported", "weak", "contradicted"))
                if not ints_ok:
                    issues.append("matchup_stats: validation 门槛 %s 算术字段须为非负整数" % tkey)
                    continue
                checked, agree = tv["checked"], tv["sign_agree"]
                supported, weak, contra = tv["supported"], tv["weak"], tv["contradicted"]
                if checked != supported + weak + contra:
                    issues.append(
                        "matchup_stats: validation 门槛 %s 的 checked 须等于 supported+weak+contradicted" % tkey)
                if agree > checked:
                    issues.append("matchup_stats: validation 门槛 %s 的 sign_agree 不得超过 checked" % tkey)
                want_rate = round(agree / checked, 3) if checked else None
                if tv.get("sign_agree_rate") != want_rate:
                    issues.append(
                        "matchup_stats: validation 门槛 %s 的 sign_agree_rate 须等于 sign_agree/checked 三位小数" % tkey)
                for slabel, cap_base, is_supported in (
                        ("supported_sample", 10, True), ("contradicted_list", 15, False)):
                    arr = tv.get(slabel)
                    if not isinstance(arr, list):
                        issues.append("matchup_stats: validation 门槛 %s 的 %s 须为数组" % (tkey, slabel))
                        continue
                    cap = min(tv["supported"] if is_supported else tv["contradicted"], cap_base)
                    if len(arr) > cap:
                        issues.append(
                            "matchup_stats: validation 门槛 %s 的 %s 条目数超出上限 %d" % (tkey, slabel, cap))
                    bad_sample = 0
                    for it in arr:
                        if not isinstance(it, dict):
                            bad_sample += 1
                            continue
                        if not all(k in it for k in (
                                "hero", "vs", "relation", "games", "win_rate", "baseline", "delta", "z")):
                            bad_sample += 1
                            continue
                        rel = it.get("relation")
                        d = it.get("delta")
                        z = it.get("z")
                        ok = (
                            isinstance(it.get("hero"), str) and it.get("hero")
                            and isinstance(it.get("vs"), str) and it.get("vs")
                            and rel in ("counter", "countered_by")
                            and _is_int_not_bool(it.get("games")) and it.get("games") >= int(tkey)
                            and _num(it.get("win_rate")) and 0 <= it.get("win_rate") <= 1
                            and _num(it.get("baseline")) and 0 <= it.get("baseline") <= 1
                            and _num(d) and _num(z)
                            and abs(d - round(it["win_rate"] - it["baseline"], 4)) <= 0.0002
                        )
                        if ok:
                            positive = (d > 0) == (rel == "counter")
                            if is_supported:
                                ok = positive and z >= 1.5
                            else:
                                ok = (not positive) and z <= -1.5
                        if not ok:
                            bad_sample += 1
                    if bad_sample:
                        issues.append(
                            "matchup_stats: validation 门槛 %s 的 %s 条目字段或符号/显著性不符（%d 条）"
                            % (tkey, slabel, bad_sample))

    # ---------- patch_stats.json ----------
    if not isinstance(patch_stats, dict):
        issues.append("patch_stats: 顶层须为对象")
    else:
        if tuple(patch_stats.keys()) != _PATCH_STATS_TOP_KEYS:
            issues.append("patch_stats: 顶层键集与顺序须为 meta/heroes/tiers/top")
        ps_meta = patch_stats.get("meta")
        ps_heroes = patch_stats.get("heroes")
        ps_tiers = patch_stats.get("tiers")
        ps_top = patch_stats.get("top")
        if not isinstance(ps_meta, dict):
            issues.append("patch_stats: meta 须为对象")
            ps_meta = {}
        ps_title = ps_meta.get("title")
        if not isinstance(ps_title, str) or not ps_title.strip():
            issues.append("patch_stats: meta.title 须为非空字符串")
        ps_desc = ps_meta.get("description")
        if not isinstance(ps_desc, str) or not ps_desc.strip():
            issues.append("patch_stats: meta.description 须为非空字符串")
        ps_src = ps_meta.get("source")
        if not isinstance(ps_src, str) or not ps_src.strip():
            issues.append("patch_stats: meta.source 须为非空公开来源说明")
        elif not ("OpenDota" in ps_src and "公开" in ps_src):
            issues.append("patch_stats: meta.source 须明确 OpenDota 公开统计来源")
        if ps_meta.get("source_url") != "https://api.opendota.com/api/heroStats":
            issues.append("patch_stats: meta.source_url 须为 https://api.opendota.com/api/heroStats")
        ps_fetched = ps_meta.get("fetched_at")
        ps_fetched_ok = _snapshot_ts_ok(ps_fetched)
        if not ps_fetched_ok:
            issues.append("patch_stats: meta.fetched_at 须为 YYYY-MM-DD HH:MM 有效时间戳")
        ps_patch = ps_meta.get("patch")
        ps_mech = ps_meta.get("mechanism_patch")
        if (not isinstance(ps_patch, str) or not ps_patch.strip()
                or not isinstance(ps_mech, str) or not ps_mech.strip()
                or not ps_patch.startswith(ps_mech) or len(ps_patch) <= len(ps_mech)
                or not re.match(r"^[a-z]+$", ps_patch[len(ps_mech):])):
            issues.append(
                "patch_stats: meta.patch 与 mechanism_patch 须为非空且 patch 为 mechanism_patch 的字母后缀变体")
        if ps_meta.get("patch_purity") != "mixed":
            issues.append("patch_stats: meta.patch_purity 须保持 mixed（补丁窗口为混合样本）")
        ps_note = ps_meta.get("patch_note")
        if (not isinstance(ps_note, str) or not ps_note.strip()
                or not all(tok in ps_note for tok in (
                    "OpenDota", "match_patch", "只标", "混合"))
                or not (isinstance(ps_mech, str) and ps_mech and ps_mech in ps_note)
                or not (isinstance(ps_patch, str) and ps_patch and ps_patch in ps_note)):
            issues.append(
                "patch_stats: meta.patch_note 须写明 OpenDota match_patch 只标机制版本，并说明窗口覆盖两版本混合样本")
        ps_released = ps_meta.get("patch_released")
        ps_released_ok = False
        if isinstance(ps_released, str) and re.match(r"^\d{4}-\d{2}-\d{2}$", ps_released):
            try:
                ps_released_ok = (
                    datetime.strptime(ps_released, "%Y-%m-%d").strftime("%Y-%m-%d") == ps_released)
            except ValueError:
                ps_released_ok = False
        if not ps_released_ok:
            issues.append("patch_stats: meta.patch_released 须为 YYYY-MM-DD 有效日期")
        elif ps_fetched_ok and ps_released > ps_fetched[:10]:
            issues.append("patch_stats: meta.patch_released 不得晚于 meta.fetched_at 日期")
        ps_caveats = ps_meta.get("caveats")
        if (not isinstance(ps_caveats, list) or not ps_caveats
                or any(not isinstance(c, str) or not c.strip() for c in ps_caveats)):
            issues.append("patch_stats: meta.caveats 须为非空字符串列表")
        elif len(set(ps_caveats)) != len(ps_caveats):
            issues.append("patch_stats: meta.caveats 条目不得重复")
        else:
            ps_caveat_text = " ".join(ps_caveats)
            if (not all(tok in ps_caveat_text for tok in ("混合", "不能声称纯", "机制层"))
                    or not (isinstance(ps_patch, str) and ps_patch and ps_patch in ps_caveat_text)
                    or not (isinstance(ps_mech, str) and ps_mech and ps_mech in ps_caveat_text)):
                issues.append(
                    "patch_stats: meta.caveats 须保留混合样本、不能声称纯补丁与机制层未回填声明")
        if not isinstance(ps_heroes, list):
            issues.append("patch_stats: heroes 须为数组")
            ps_heroes = []
        ph_rows = [h for h in ps_heroes if isinstance(h, dict)]
        if len(ph_rows) != len(ps_heroes):
            issues.append("patch_stats: heroes 条目须全部为对象")
        ph_ids = [h.get("id") for h in ph_rows]
        if len(ph_ids) != len(set(ph_ids)):
            issues.append("patch_stats: heroes 英雄 id 不得重复")
        if hero_slugs and (len(ph_rows) != len(hero_slugs) or set(ph_ids) != hero_slugs):
            issues.append("patch_stats: heroes 须无重复且覆盖 heroes.json 英雄集")

        sample_picks = ps_meta.get("sample_picks")
        sample_matches = ps_meta.get("sample_matches")
        sum_picks = sum(h.get("picks") for h in ph_rows if _is_int_not_bool(h.get("picks")))
        if not _is_int_not_bool(sample_picks) or sample_picks != sum_picks:
            issues.append("patch_stats: meta.sample_picks 须等于 heroes picks 合计")
        elif not _is_int_not_bool(sample_matches) or sample_matches != round(sample_picks / 10):
            issues.append("patch_stats: meta.sample_matches 须等于 round(sample_picks/10)")
        cross = ps_meta.get("crosscheck")
        matched = cross.get("matched_heroes") if isinstance(cross, dict) else None
        if not _is_int_not_bool(matched) or matched != len(ph_rows):
            issues.append("patch_stats: meta.crosscheck.matched_heroes 须等于 heroes 条目数")
        thresholds = ps_meta.get("tier_thresholds")
        thresholds_ok = False
        if (isinstance(thresholds, dict)
                and tuple(thresholds.keys()) == _PATCH_TIER_KEYS
                and thresholds.get("D") is None):
            vals = [thresholds.get(k) for k in _PATCH_TIER_KEYS[:-1]]
            if all(_num(v) and 0 <= v <= 100 for v in vals):
                thresholds_ok = all(vals[i] > vals[i + 1] for i in range(len(vals) - 1))
        if not thresholds_ok:
            issues.append("patch_stats: meta.tier_thresholds 须为 S/A/B/C/D 递减阈值且 D=null")

        bad_arith = bad_rows = bad_tier = bad_rank = bad_base = 0
        for idx, h in enumerate(ph_rows):
            hid = h.get("id")
            picks, wins = h.get("picks"), h.get("wins")
            wr, pr = h.get("win_rate"), h.get("pick_rate")
            tier, rank, delta = h.get("tier"), h.get("rank"), h.get("delta_vs_50")
            if (not isinstance(hid, str) or not hid
                    or not isinstance(h.get("name_zh"), str) or not h.get("name_zh")
                    or not isinstance(h.get("name_en"), str) or not h.get("name_en")
                    or not _is_int_not_bool(h.get("hero_id"))
                    or not _is_int_not_bool(picks) or picks <= 0
                    or not _is_int_not_bool(wins) or not (0 <= wins <= picks)
                    or not _num(wr) or not _num(pr) or not _num(delta)
                    or not isinstance(tier, str) or not _is_int_not_bool(rank)):
                bad_rows += 1
                continue
            if abs(wr - round(wins / picks * 100, 2)) > 0.0001:
                bad_arith += 1
            if _is_int_not_bool(sample_matches) and sample_matches > 0:
                if abs(pr - round(picks / sample_matches * 100, 2)) > 0.0001:
                    bad_arith += 1
            if abs(delta - round(wr - 50, 2)) > 0.0001:
                bad_arith += 1
            if rank != idx + 1:
                bad_rank += 1
            if thresholds_ok:
                expect = None
                for k in _PATCH_TIER_KEYS:
                    tv = thresholds.get(k)
                    if tv is None or wr >= tv:
                        expect = k
                        break
                if tier != expect:
                    bad_tier += 1
            if base_map and h.get("hero_id") != base_id_by_slug.get(hid):
                bad_base += 1
        if bad_rows:
            issues.append("patch_stats: heroes 条目字段类型/范围不合法（%d 条）" % bad_rows)
        if bad_arith:
            issues.append("patch_stats: 胜率/分档/胜负场算术须一致（%d 处）" % bad_arith)
        if bad_rank:
            issues.append("patch_stats: rank 须为 1..N 且与 heroes 行序一致（%d 处）" % bad_rank)
        if bad_tier:
            issues.append("patch_stats: tier 须按 meta.tier_thresholds 阈值计算（%d 条不符）" % bad_tier)
        if bad_base:
            issues.append("patch_stats: hero_id 须与 heroes.json base_stats.id 一致（%d 条）" % bad_base)

        if not isinstance(ps_tiers, dict) or tuple(ps_tiers.keys()) != _PATCH_TIER_KEYS:
            issues.append("patch_stats: tiers 键集与顺序须为 S/A/B/C/D")
        elif any(not isinstance(ps_tiers.get(k), list) for k in _PATCH_TIER_KEYS):
            issues.append("patch_stats: tiers 各档须为数组")
        else:
            flat = [x for k in _PATCH_TIER_KEYS for x in ps_tiers[k]]
            if len(flat) != len(ph_rows) or len(set(flat)) != len(flat) or set(flat) != set(ph_ids):
                issues.append("patch_stats: tiers 分桶须恰好覆盖全部 heroes 且不重复")
            else:
                tier_of = {h.get("id"): h.get("tier") for h in ph_rows}
                if any(tier_of.get(hid) != k for k in _PATCH_TIER_KEYS for hid in ps_tiers[k]):
                    issues.append("patch_stats: tiers 分桶须与 heroes 的 tier 一一对应")

        if not isinstance(ps_top, dict) or tuple(ps_top.keys()) != ("by_winrate", "by_pick_rate"):
            issues.append("patch_stats: top 键集与顺序须为 by_winrate/by_pick_rate")
        else:
            top_n = min(10, len(ph_rows))
            row_by_id = {h.get("id"): h for h in ph_rows}
            for tname, metric in (("by_winrate", "win_rate"), ("by_pick_rate", "pick_rate")):
                arr = ps_top.get(tname)
                ok_top = isinstance(arr, list) and len(arr) == top_n and top_n > 0
                actual_ids = []
                if ok_top:
                    for item in arr:
                        if not isinstance(item, dict) or set(item.keys()) != {
                                "id", "name_zh", "win_rate", "pick_rate", "tier"}:
                            ok_top = False
                            break
                        hid = item.get("id")
                        src = row_by_id.get(hid)
                        if src is None or hid in actual_ids:
                            ok_top = False
                            break
                        if (item.get("name_zh") != src.get("name_zh")
                                or item.get("win_rate") != src.get("win_rate")
                                or item.get("pick_rate") != src.get("pick_rate")
                                or item.get("tier") != src.get("tier")):
                            ok_top = False
                            break
                        actual_ids.append(hid)
                    if ok_top:
                        try:
                            expect_ids = [
                                r.get("id") for r in sorted(
                                    ph_rows, key=lambda r: (-r[metric], -r.get("picks", 0)))[:top_n]
                            ]
                        except Exception:  # noqa: BLE001
                            expect_ids = None
                        if actual_ids != expect_ids:
                            ok_top = False
                if not ok_top:
                    issues.append(
                        "patch_stats: top.by_winrate/by_pick_rate 须各为前 10 且与 heroes 指标一致并降序")
    return issues


def _quality_diag_text_issues(list_key, items):
    """第535轮：核对 errors/warnings/infos 的单行、相对标签、info 格式与路径卫生。"""
    issues = []
    for _i, _text in enumerate(items):
        if not isinstance(_text, str) or not _text.strip():
            continue
        _n = _i + 1
        if any(_ch in _text for _ch in "\r\n\t"):
            issues.append("%s 第 %d 条须为单行（不得含换行、回车或制表符）" % (list_key, _n))
        if _text != _text.strip():
            issues.append("%s 第 %d 条首尾不得有空白" % (list_key, _n))
        if _QUALITY_DIAG_ABS_PATH_RE.search(_text):
            issues.append("%s 第 %d 条不得包含本机绝对路径" % (list_key, _n))
        if list_key == "infos":
            _m = re.match(r"^([a-z0-9_.-]+): (.+)$", _text)
            if not _m:
                issues.append("infos 第 %d 条须为「标签: 非空说明」格式" % _n)
                continue
            if _m.group(1) not in _QUALITY_INFO_LABELS:
                issues.append("infos 第 %d 条标签 %s 不在登记表" % (_n, _m.group(1)))
            if not _m.group(2).strip():
                issues.append("infos 第 %d 条说明不得为空" % _n)
            continue
        _m = _QUALITY_DIAG_ASCII_TAG_RE.match(_text) or _QUALITY_DIAG_CJK_TAG_RE.match(_text)
        if not _m:
            issues.append("%s 第 %d 条须以相对问题标签与分隔符开头（标签: 说明 / 标签：说明 / 标签 说明）"
                          % (list_key, _n))
            continue
        _tag, _detail = _m.group(1), _m.group(2)
        if _tag.startswith(("/", "~")) or "\\" in _tag or re.match(r"^[A-Za-z]:", _tag) \
                or ".." in _tag.split("/"):
            issues.append("%s 第 %d 条问题标签须为相对标签（不得以绝对路径或上级目录开头）"
                          % (list_key, _n))
        if not _detail.strip():
            issues.append("%s 第 %d 条问题说明不得为空" % (list_key, _n))
    return issues


def _quality_info_body_issues(report):
    """第536轮：核对 17 条 info 正文关键分母与 counts / errors 同源。"""
    issues = []
    infos = report.get("infos")
    counts = report.get("counts")
    errors = report.get("errors") if isinstance(report.get("errors"), list) else []
    if not isinstance(infos, list) or not isinstance(counts, dict):
        return issues
    if len(infos) != len(_QUALITY_INFO_LABEL_SEQUENCE):
        return issues
    if any(not isinstance(x, str) for x in infos):
        return issues

    def _label(idx):
        return _QUALITY_INFO_LABEL_SEQUENCE[idx]

    def _bad_int(v):
        return not _is_int_not_bool(v) or v < 0

    def _check_int(idx, what, got, want_key):
        want = counts.get(want_key)
        if _bad_int(want) or got != want:
            issues.append(
                "infos 第 %d 条（%s）正文%s须等于 counts.%s=%s（实得 %d）"
                % (idx + 1, _label(idx), what, want_key, want, got))

    def _need_num(idx, pattern, what):
        m = re.search(pattern, infos[idx])
        if not m:
            issues.append("infos 第 %d 条（%s）正文缺少%s"
                          % (idx + 1, _label(idx), what))
            return None
        try:
            return int(m.group(1))
        except (TypeError, ValueError):
            issues.append("infos 第 %d 条（%s）正文%s不是整数"
                          % (idx + 1, _label(idx), what))
            return None

    # 0 schema_contract：问题数 ← counts.schema_contract_problems
    _v = _need_num(0, r"；问题 (\d+)）", "schema 问题数")
    if _v is not None:
        _check_int(0, "schema 问题数", _v, "schema_contract_problems")
    # 1 matchups.json：只核对句式，无 counts 分母
    if "双向成对记录" not in infos[1] or "属同一对关系的两种表述" not in infos[1]:
        issues.append("infos 第 %d 条（%s）正文缺少双向成对记录说明"
                      % (2, _label(1)))
    # 2 stats_source_contract：问题数 ← errors 中该前缀条数
    _v = _need_num(2, r"；问题 (\d+)）", "stats_source 问题数")
    if _v is not None:
        _want = sum(1 for _e in errors if isinstance(_e, str)
                    and _e.startswith("stats_source_contract:"))
        if _v != _want:
            issues.append(
                "infos 第 %d 条（%s）正文问题数须等于 errors 前缀条数=%d（实得 %d）"
                % (3, _label(2), _want, _v))

    # 3 count_claims：总数 / 分档 / 按来源分项之和
    _t = infos[3]
    _m = re.match(
        r"^count_claims: (\d+) 处主张 → OK (\d+) / SNAPSHOT (\d+) / "
        r"UNTAGGED (\d+) / UNRESOLVED (\d+)（引文跳过 (\d+)、增量跳过 (\d+)、"
        r"操作词跳过 (\d+)、name (\d+)；按来源：.+）$", _t)
    if not _m:
        issues.append("infos 第 %d 条（%s）正文缺少 count_claims 分档与来源分母"
                      % (4, _label(3)))
    else:
        _tot, _ok, _snap, _un, _res = (int(_m.group(i)) for i in range(1, 6))
        _check_int(3, "主张总数", _tot, "count_claims")
        _check_int(3, "UNTAGGED 数", _un, "count_claims_untagged")
        _check_int(3, "UNRESOLVED 数", _res, "count_claims_unresolved")
        if _ok + _snap + _un + _res != _tot:
            issues.append(
                "infos 第 %d 条（%s）正文按来源分项之和须等于 claim_count（%d≠%d）"
                % (4, _label(3), _ok + _snap + _un + _res, _tot))
        # 第552轮：count_claims 正文的 name 数上限与按来源六源分项顺序/算术同源自洽。
        _nm = re.search(r"name (\d+)；按来源：", _t)
        if not _nm:
            issues.append(
                "infos 第 %d 条（%s）正文缺少 name 数或按来源分界"
                % (4, _label(3)))
        elif int(_nm.group(1)) > _tot:
            issues.append(
                "infos 第 %d 条（%s）正文 name 数不得超过 claim_count（%d>%d）"
                % (4, _label(3), int(_nm.group(1)), _tot))
        _bs = re.search(r"按来源：([^）]+)）$", _t)
        if not _bs:
            issues.append(
                "infos 第 %d 条（%s）正文缺少按来源六源分项"
                % (4, _label(3)))
        else:
            _bm = re.match(
                r"^tactics (\d+), inference (\d+), index (\d+), "
                r"readme (\d+), matchups (\d+), items (\d+)$", _bs.group(1))
            if not _bm:
                issues.append(
                    "infos 第 %d 条（%s）正文按来源须按固定六源顺序"
                    "（tactics/inference/index/readme/matchups/items）列出整数"
                    % (4, _label(3)))
            else:
                _src_vals = [int(_bm.group(i)) for i in range(1, 7)]
                if sum(_src_vals) != _tot:
                    issues.append(
                        "infos 第 %d 条（%s）正文按来源六项之和须等于 claim_count（%d≠%d）"
                        % (4, _label(3), sum(_src_vals), _tot))

    # 4 page_freshness：叶值 / 差异 / 副本状态 / extras-shadow-shadow_differs
    _pf = infos[4]
    _m = re.search(
        r"版本 ([^，]+)，比对 (\d+) 个顶层键、(\d+) 个叶值，忽略 [^；]+；差异 (\d+) 处",
        _pf)
    if not _m:
        issues.append("infos 第 %d 条（%s）正文缺少版本/顶层键/叶值/差异分母"
                      % (5, _label(4)))
    else:
        _leaves, _diffs = int(_m.group(3)), int(_m.group(4))
        _check_int(4, "叶值数", _leaves, "page_freshness_leaves")
        _check_int(4, "差异数", _diffs, "page_freshness_diffs")
    _site_state = None
    if "与仓库页逐字节一致" in _pf:
        _site_state = True
    elif "落后于仓库页" in _pf:
        _site_state = False
    elif "未见（未比对）" in _pf:
        _site_state = None
    else:
        issues.append("infos 第 %d 条（%s）正文缺少发布副本状态" % (5, _label(4)))
    _same = counts.get("page_freshness_site_copy_same")
    if _site_state is not None or _same is not None:
        if _site_state != _same:
            issues.append(
                "infos 第 %d 条（%s）正文发布副本状态须等于 counts.page_freshness_site_copy_same=%s（实得 %s）"
                % (5, _label(4), _same, _site_state))
    _ex = counts.get("page_freshness_site_extras")
    if _bad_int(_ex):
        issues.append("infos 第 %d 条（%s）缺少 counts.page_freshness_site_extras"
                      % (5, _label(4)))
    elif _ex == 0:
        if "副本目录无额外文件" not in _pf:
            issues.append("infos 第 %d 条（%s）正文须写明副本目录无额外文件"
                          % (5, _label(4)))
    else:
        _v = _need_num(4, r"另有 (\d+) 个额外文件不在比对内", "额外文件数")
        if _v is not None:
            _check_int(4, "额外文件数", _v, "page_freshness_site_extras")
        _m2 = re.search(
            r"其中 (\d+) 个与 docs/ 同名（字节与 docs/ 不同 (\d+) 个、相同 (\d+) 个）、无同名 (\d+) 个",
            _pf)
        if not _m2:
            issues.append("infos 第 %d 条（%s）正文缺少 extras_detail 分类分母"
                          % (5, _label(4)))
        else:
            _sh, _df, _sm, _or = (int(_m2.group(i)) for i in range(1, 5))
            _check_int(4, "shadow 数", _sh, "page_freshness_site_extras_shadow")
            _check_int(4, "shadow_differs 数", _df,
                       "page_freshness_site_extras_shadow_differs")
            if _sm != _sh - _df:
                issues.append(
                    "infos 第 %d 条（%s）正文 shadow 相同数须等于 shadow-shadow_differs（%d≠%d）"
                    % (5, _label(4), _sm, _sh - _df))
            if _or != _ex - _sh:
                issues.append(
                    "infos 第 %d 条（%s）正文无同名数须等于 extras-shadow（%d≠%d）"
                    % (5, _label(4), _or, _ex - _sh))

    # 5-10 script_inventory 六个目录分区：未登记 / 幽灵
    for _idx, _prefix in (
        (5, "script_inventory"), (6, "data_inventory"), (7, "docs_inventory"),
        (8, "schema_inventory"), (9, "top_inventory"), (10, "top_dirs_inventory"),
    ):
        _t = infos[_idx]
        _m = re.search(r"未登记 (\d+)、幽灵 (\d+)", _t)
        if not _m:
            issues.append("infos 第 %d 条（%s）正文缺少未登记/幽灵分母"
                          % (_idx + 1, _label(_idx)))
        else:
            _check_int(_idx, "未登记数", int(_m.group(1)),
                       _prefix + "_undocumented")
            _check_int(_idx, "幽灵数", int(_m.group(2)),
                       _prefix + "_ghost")

    # 11 annotations：未注释 / 前缀数 / 前缀无效分解 / 作用域 / 生成物缺脚本
    _an = infos[11]
    _v = _need_num(11, r"已带注释 \d+ 行（未注释 (\d+)）", "未注释数")
    if _v is not None:
        _check_int(11, "未注释数", _v, "annotations_uncommented")
    _v = _need_num(11, r"职责前缀在词表内 (\d+)/", "已带职责前缀数")
    if _v is not None:
        _check_int(11, "已带职责前缀数", _v, "annotations_prefixed")
    _m = re.search(r"缺前缀 (\d+)、未知前缀 (\d+)", _an)
    if not _m:
        issues.append("infos 第 %d 条（%s）正文缺少前缀缺/未知分解" % (12, _label(11)))
    else:
        _want = counts.get("annotations_prefix_invalid")
        _got = int(_m.group(1)) + int(_m.group(2))
        if _bad_int(_want) or _got != _want:
            issues.append(
                "infos 第 %d 条（%s）正文前缀缺+未知须等于 counts.annotations_prefix_invalid=%s（实得 %d）"
                % (12, _label(11), _want, _got))
    _v = _need_num(11, r"作用域不符 (\d+)", "作用域不符数")
    if _v is not None:
        _check_int(11, "作用域不符数", _v, "annotations_prefix_scope_invalid")
    _v = _need_num(11, r"写明真实脚本名 \d+ 条（缺 (\d+)）", "生成物缺脚本数")
    if _v is not None:
        _check_int(11, "生成物缺脚本数", _v,
                   "annotations_generated_missing_script")

    # 12 runbook：正文提及 / 仅正文 / 未提及 / 幽灵 / 角色不符
    _rb = infos[12]
    _v = _need_num(12, r"说明正文另提及 (\d+) 支", "说明正文提及数")
    if _v is not None:
        _check_int(12, "说明正文提及数", _v, "runbook_prose_mentioned")
    _v = _need_num(12, r"（其中仅正文 (\d+) 支）", "仅正文提及数")
    if _v is not None:
        _check_int(12, "仅正文提及数", _v, "runbook_prose_only")
    _m = re.search(r"（未提及 (\d+)、幽灵 (\d+)、角色不符 (\d+)；", _rb)
    if not _m:
        issues.append("infos 第 %d 条（%s）正文缺少未提及/幽灵/角色不符分母"
                      % (13, _label(12)))
    else:
        _check_int(12, "未提及脚本数", int(_m.group(1)), "runbook_missing")
        _check_int(12, "幽灵脚本数", int(_m.group(2)), "runbook_ghost")
        _check_int(12, "角色不符脚本数", int(_m.group(3)),
                   "runbook_role_mismatch")

    # 13 selftest_summary：ok 状态 / 套件 / 用例 / 失败问题数
    _st = infos[13]
    _ok_flag = counts.get("selftest_summary_ok")
    _m = re.search(r"（套件 (\d+)、用例 (\d+)、ok=true）", _st)
    if _m:
        if _ok_flag is not True:
            issues.append(
                "infos 第 %d 条（%s）正文 ok=true 与 counts.selftest_summary_ok=%s 不一致"
                % (14, _label(13), _ok_flag))
        _check_int(13, "套件数", int(_m.group(1)), "selftest_summary_suites")
        _check_int(13, "用例数", int(_m.group(2)), "selftest_summary_cases")
    else:
        _m = re.search(r"一致性检查未通过（(\d+) 项问题；套件 (\d+)、用例 (\d+)）", _st)
        if not _m:
            issues.append("infos 第 %d 条（%s）正文缺少 selftest 套件/用例分母"
                          % (14, _label(13)))
        else:
            if _ok_flag is not False:
                issues.append(
                    "infos 第 %d 条（%s）正文未通过文案与 counts.selftest_summary_ok=%s 不一致"
                    % (14, _label(13), _ok_flag))
            _check_int(13, "问题数", int(_m.group(1)), "selftest_summary_problems")
            _check_int(13, "套件数", int(_m.group(2)), "selftest_summary_suites")
            _check_int(13, "用例数", int(_m.group(3)), "selftest_summary_cases")

    # 14 closing_reports：成功分支须固定花名册/顶层键斜杠正整数清单（份数等于 checked）/语义问题数；
    # 失败分支问题/已查/漂移/语义均按固定整句解析，第553轮收紧。
    _cr = infos[14]
    _cr_lead = "closing_reports: 五份收尾软检查报告与实时重算及关键分母语义校验一致"
    if _cr.startswith(_cr_lead + "（"):
        if counts.get("closing_reports_ok") is not True:
            issues.append(
                "infos 第 %d 条（%s）正文成功文案与 counts.closing_reports_ok=%s 不一致"
                % (15, _label(14), counts.get("closing_reports_ok")))
        _m = re.match(r"^" + re.escape(_cr_lead) + r"（(.+)）$", _cr)
        if not _m:
            issues.append(
                "infos 第 %d 条（%s）正文成功文案须以单个中文括号收尾且末尾无多余字符"
                % (15, _label(14)))
        else:
            _parts = _m.group(1).split("；")
            if len(_parts) != 3:
                issues.append(
                    "infos 第 %d 条（%s）正文成功文案须为三段「报告花名册；顶层键 清单；语义问题 数」（实得 %d 段）"
                    % (15, _label(14), len(_parts)))
            else:
                _roster, _topseg, _semseg = _parts
                _want_roster = "、".join(
                    _name[:-len(".json")] for _path, _name in CLOSING_REPORT_SPECS)
                if _roster != _want_roster:
                    issues.append(
                        "infos 第 %d 条（%s）正文五份收尾报告花名册须按固定顺序 %s（实得 %s）"
                        % (15, _label(14), _want_roster, _roster))
                if not _topseg.startswith("顶层键 "):
                    issues.append(
                        "infos 第 %d 条（%s）正文顶层键段须以「顶层键 」开头"
                        % (15, _label(14)))
                else:
                    _top_seq = _topseg[len("顶层键 "):]
                    if not re.match(r"^[1-9]\d*(?:/[1-9]\d*)*$", _top_seq):
                        issues.append(
                            "infos 第 %d 条（%s）正文顶层键清单须为斜杠分隔的正整数"
                            % (15, _label(14)))
                    else:
                        _top_n = len(_top_seq.split("/"))
                        _want_n = counts.get("closing_reports_checked")
                        if _bad_int(_want_n) or _top_n != _want_n:
                            issues.append(
                                "infos 第 %d 条（%s）正文顶层键清单份数须等于 counts.closing_reports_checked=%s（实得 %d）"
                                % (15, _label(14), _want_n, _top_n))
                _sm = re.match(r"^语义问题 (\d+)$", _semseg)
                if not _sm:
                    issues.append(
                        "infos 第 %d 条（%s）正文语义问题段须为「语义问题 整数」"
                        % (15, _label(14)))
                else:
                    _check_int(14, "语义问题数", int(_sm.group(1)),
                               "closing_reports_semantic")
    else:
        _m = re.match(
            r"^closing_reports: 收尾一致性检查未通过（(\d+) 项问题；已查 (\d+) 份、漂移 (\d+) 份、语义问题 (\d+) 份）$",
            _cr)
        if not _m:
            issues.append(
                "infos 第 %d 条（%s）正文须为固定成功文案（五份报告花名册；顶层键 正整数斜杠清单；语义问题 数）或未通过整句"
                % (15, _label(14)))
        else:
            if counts.get("closing_reports_ok") is not False:
                issues.append(
                    "infos 第 %d 条（%s）正文未通过文案与 counts.closing_reports_ok=%s 不一致"
                    % (15, _label(14), counts.get("closing_reports_ok")))
            _check_int(14, "问题数", int(_m.group(1)), "closing_reports_problems")
            _check_int(14, "已查报告数", int(_m.group(2)), "closing_reports_checked")
            _check_int(14, "漂移报告数", int(_m.group(3)), "closing_reports_drifted")
            _check_int(14, "语义问题数", int(_m.group(4)), "closing_reports_semantic")

    # 15 closing_counts_crosscheck：问题数 ← errors 中该前缀条数
    _xc = infos[15]
    _m = re.search(r"交叉核对一致（.+；问题 (\d+)）", _xc)
    _xc_failed = False
    if not _m:
        _m = re.search(r"交叉核对未通过（(\d+) 项问题）", _xc)
        _xc_failed = True
    if not _m:
        issues.append("infos 第 %d 条（%s）正文缺少交叉核对问题数" % (16, _label(15)))
    else:
        _got = int(_m.group(1))
        _want = sum(1 for _e in errors if isinstance(_e, str)
                    and _e.startswith("closing_counts_crosscheck:"))
        if _got != _want:
            issues.append(
                "infos 第 %d 条（%s）正文问题数须等于 errors 前缀条数=%d（实得 %d）"
                % (16, _label(15), _want, _got))
        if (_want > 0) != _xc_failed:
            issues.append(
                "infos 第 %d 条（%s）正文交叉核对成败与 errors 前缀条数=%d 不一致"
                % (16, _label(15), _want))

    # 16 quality_report_contract：自指顶层键 / counts 键 / 标签序列 / 问题数
    _qc = infos[16]
    _m = re.search(
        r"顶层 (\d+) 键、counts (\d+) 键、info 标签序列 (\d+) 条、info 正文分母同源与列表行格式.*问题 (\d+)）",
        _qc)
    if not _m:
        issues.append("infos 第 %d 条（%s）正文缺少自指顶层/counts/标签序列分母"
                      % (17, _label(16)))
    else:
        _top_n, _cnt_n, _seq_n, _prob = (int(_m.group(i)) for i in range(1, 5))
        if _top_n != len(_QUALITY_REPORT_TOP_KEYS):
            issues.append(
                "infos 第 %d 条（%s）正文顶层键数须等于 %d（实得 %d）"
                % (17, _label(16), len(_QUALITY_REPORT_TOP_KEYS), _top_n))
        if _cnt_n != len(_QUALITY_COUNTS_KEYS):
            issues.append(
                "infos 第 %d 条（%s）正文 counts 键数须等于 %d（实得 %d）"
                % (17, _label(16), len(_QUALITY_COUNTS_KEYS), _cnt_n))
        if _seq_n != len(_QUALITY_INFO_LABEL_SEQUENCE):
            issues.append(
                "infos 第 %d 条（%s）正文 info 标签序列数须等于 %d（实得 %d）"
                % (17, _label(16), len(_QUALITY_INFO_LABEL_SEQUENCE), _seq_n))
        _check_int(16, "问题数", _prob, "quality_report_contract_problems")
    return issues


def _quality_report_contract_issues(report):
    """只读核对主审计自身报告的顶层键序、counts 键序、类型/范围、文本行格式与分项守恒。"""
    issues = []
    if not isinstance(report, dict):
        return ["顶层不是对象"]
    if list(report.keys()) != list(_QUALITY_REPORT_TOP_KEYS):
        issues.append(
            "顶层键集与顺序须恰为 %s" % "/".join(_QUALITY_REPORT_TOP_KEYS))
    if report.get("generated_by") != "scripts/quality_audit.py":
        issues.append("generated_by 须为 scripts/quality_audit.py")

    for list_key, count_key, label in (
        ("errors", "error_count", "error_count 须等于 errors 长度"),
        ("warnings", "warning_count", "warning_count 须等于 warnings 长度"),
        ("infos", "info_count", "info_count 须等于 infos 长度"),
    ):
        items = report.get(list_key)
        if not isinstance(items, list):
            issues.append("%s 须为数组" % list_key)
            continue
        if any(not isinstance(x, str) or not x.strip() for x in items):
            issues.append("%s 条目须为非空字符串" % list_key)
        if list_key == "infos" and len(items) != len(set(items)):
            issues.append("infos 条目不得重复")
        count = report.get(count_key)
        if not _is_int_not_bool(count) or count != len(items):
            issues.append(label)
        issues.extend(_quality_diag_text_issues(list_key, items))

    _infos = report.get("infos")
    if isinstance(_infos, list):
        _info_labels = []
        for _line in _infos:
            _lm = re.match(r"^([a-z0-9_.-]+): ", _line) if isinstance(_line, str) else None
            _info_labels.append(_lm.group(1) if _lm else None)
        if tuple(_info_labels) != _QUALITY_INFO_LABEL_SEQUENCE:
            issues.append(
                "info 标签序列须按登记次序且恰为 %d 条" % len(_QUALITY_INFO_LABEL_SEQUENCE))

    counts = report.get("counts")
    if not isinstance(counts, dict):
        issues.append("counts 须为对象")
        return issues
    if list(counts.keys()) != list(_QUALITY_COUNTS_KEYS):
        issues.append(
            "counts 键集与顺序须恰为 %d 键（heroes…quality_report_contract_count_keys）"
            % len(_QUALITY_COUNTS_KEYS))
    bad_ints = [
        k for k in _QUALITY_COUNTS_INT_KEYS
        if not _is_int_not_bool(counts.get(k)) or counts.get(k) < 0
    ]
    if bad_ints:
        issues.append("counts 算术字段须为非负整数（非 bool）：%s" % bad_ints)
    for k in _QUALITY_COUNTS_BOOL_KEYS:
        v = counts.get(k)
        if k == "page_freshness_site_copy_same":
            if v is not None and not isinstance(v, bool):
                issues.append("counts.%s 须为布尔或 null" % k)
        elif not isinstance(v, bool):
            issues.append("counts.%s 须为布尔" % k)

    def _int_ok(k):
        return _is_int_not_bool(counts.get(k)) and counts.get(k) >= 0

    if all(_int_ok(k) for k in ("count_claims", "count_claims_untagged", "count_claims_unresolved")):
        if counts["count_claims_untagged"] + counts["count_claims_unresolved"] > counts["count_claims"]:
            issues.append("count_claims：untagged 与 unresolved 之和不得超过 claim_count")
    if all(_int_ok(k) for k in ("page_freshness_diffs", "page_freshness_leaves")):
        if counts["page_freshness_diffs"] > counts["page_freshness_leaves"]:
            issues.append("page_freshness：diffs 不得超过 leaves")
    if all(_int_ok(k) for k in (
            "page_freshness_site_extras", "page_freshness_site_extras_shadow",
            "page_freshness_site_extras_shadow_differs")):
        ex = counts["page_freshness_site_extras"]
        sh = counts["page_freshness_site_extras_shadow"]
        df = counts["page_freshness_site_extras_shadow_differs"]
        if not (sh <= ex and df <= sh):
            issues.append("page_freshness：extras/shadow/shadow_differs 关系不成立")
    if all(_int_ok(k) for k in (
            "selftest_summary_suites", "selftest_summary_cases", "selftest_summary_problems")):
        # 第551轮：接入异常分支允许守恒零分母（0 套、0 用例、问题>0、ok=false）；其余分支须 7 套且用例不少于套数。
        _ss_intake_failed = (
            counts.get("selftest_summary_ok") is False
            and counts["selftest_summary_suites"] == 0
            and counts["selftest_summary_cases"] == 0
            and counts["selftest_summary_problems"] > 0
        )
        if not _ss_intake_failed:
            if counts["selftest_summary_suites"] != 7:
                issues.append("selftest_summary_suites 须等于 7")
            if counts["selftest_summary_cases"] < counts["selftest_summary_suites"]:
                issues.append("selftest_summary_cases 须不小于 suites")
        if isinstance(counts.get("selftest_summary_ok"), bool):
            if counts["selftest_summary_ok"]:
                if counts["selftest_summary_problems"] != 0:
                    issues.append("selftest_summary：ok=true 但 problems 非零")
            elif counts["selftest_summary_problems"] == 0:
                issues.append("selftest_summary：ok=false 但 problems 为 0")
    if all(_int_ok(k) for k in (
            "skill_plan_audit_checked", "skill_plan_audit_strict",
            "skill_plan_audit_legacy", "skill_plan_audit_plans")):
        if counts["skill_plan_audit_checked"] != (
                counts["skill_plan_audit_strict"] + counts["skill_plan_audit_legacy"]):
            issues.append("skill_plan_audit：checked 须等于 strict + legacy")
        if counts["skill_plan_audit_plans"] != counts["skill_plan_audit_checked"]:
            issues.append("skill_plan_audit：plans 须等于 checked")
    if _int_ok("skill_plan_audit_strict") and _int_ok("leveling_budget_checked_strict"):
        if counts["leveling_budget_checked_strict"] != counts["skill_plan_audit_strict"]:
            issues.append("leveling_budget_checked_strict 须等于 skill_plan_audit_strict")
    if _int_ok("leveling_budget_variants") and _int_ok("leveling_budget_checked_strict"):
        if counts["leveling_budget_variants"] > counts["leveling_budget_checked_strict"]:
            issues.append("leveling_budget：variants 不得超过 checked_strict")
    if all(_int_ok(k) for k in (
            "closing_reports_checked", "closing_reports_drifted",
            "closing_reports_semantic", "closing_reports_problems")):
        ch = counts["closing_reports_checked"]
        dr = counts["closing_reports_drifted"]
        se = counts["closing_reports_semantic"]
        pr = counts["closing_reports_problems"]
        # 第551轮：接入异常分支允许守恒零分母（已查/漂移/语义均 0、问题>0、ok=false）；其余分支须已查 5 份。
        _cr_intake_failed = (
            counts.get("closing_reports_ok") is False
            and ch == 0 and dr == 0 and se == 0 and pr > 0
        )
        if not _cr_intake_failed and ch != len(CLOSING_REPORT_SPECS):
            issues.append("closing_reports_checked 须等于 %d" % len(CLOSING_REPORT_SPECS))
        if dr > ch or se > ch:
            issues.append("closing_reports：drifted/semantic 不得超过 checked")
        if isinstance(counts.get("closing_reports_ok"), bool):
            if counts["closing_reports_ok"]:
                if dr or se or pr:
                    issues.append("closing_reports：ok=true 但 drifted/semantic/problems 非零")
            elif pr == 0:
                issues.append("closing_reports：ok=false 但 problems 为 0")
    if all(_int_ok(k) for k in ("schema_contract_definitions", "schema_contract_problems")):
        want = len(_SCHEMA_CONTRACT_SPECS) if counts["schema_contract_problems"] == 0 else 0
        if counts["schema_contract_definitions"] != want:
            issues.append("schema_contract_definitions 须为 %d（问题为 0 时）或 0" % len(_SCHEMA_CONTRACT_SPECS))
    if counts.get("quality_report_contract_problems") != 0:
        issues.append("quality_report_contract_problems 须为 0")
    if counts.get("quality_report_contract_count_keys") != len(_QUALITY_COUNTS_KEYS):
        issues.append("quality_report_contract_count_keys 须等于 %d" % len(_QUALITY_COUNTS_KEYS))
    issues.extend(_quality_info_body_issues(report))
    return issues


def selftest():
    """聚合器失败路径、真实坏模块文件降级与只读护栏自检：只用假套件、临时目录与临时 sys.path 夹具，不碰仓库与真实哨兵。"""
    import contextlib
    import io
    import tempfile

    results = []

    def record(name, ok):
        results.append((name, bool(ok)))
        print("quality_audit: selftest %s %s" % ("PASS" if ok else "FAIL", name))

    def run(specs, sentinels, root):
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = _run_selftest_all(specs, sentinels, root)
        return rc, buf.getvalue()

    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "a.txt"), "w", encoding="utf-8") as f:
            f.write("alpha")
        with open(os.path.join(td, "b.txt"), "w", encoding="utf-8") as f:
            f.write("beta")

        calls = []

        def boom():
            raise RuntimeError("boom")

        def good():
            calls.append("good")
            return 0

        def bad_rc():
            calls.append("bad")
            return 1

        calls.clear()
        rc, out = run([("boom", boom), ("good", good)], ["a.txt"], td)
        ok = (
            rc == 1
            and calls == ["good"]
            and "selftest-suite ERROR boom RuntimeError: boom" in out
            and "selftest-all 1/2 suites passed (boom=2, good=0)" in out
        )
        record("aggregate-exception-suite-continues-and-returns-1", ok)

        calls.clear()
        rc, out = run([("bad", bad_rc), ("good", good)], ["a.txt"], td)
        ok = rc == 1 and calls == ["bad", "good"] and "selftest-all 1/2 suites passed (bad=1, good=0)" in out
        record("aggregate-nonzero-suite-returns-1-and-runs-rest", ok)

        rc, out = run([("a", lambda: 0), ("b", lambda: 0)], ["a.txt", "b.txt"], td)
        ok = (
            rc == 0
            and "selftest-all 2/2 suites passed (a=0, b=0); readonly 2/2 sentinels unchanged" in out
            and out.count("selftest-readonly PASS") == 2
        )
        record("aggregate-all-pass-sentinels-unchanged-returns-0", ok)

        def mutate():
            with open(os.path.join(td, "a.txt"), "w", encoding="utf-8") as f:
                f.write("changed")
            return 0

        rc, out = run([("mutate", mutate)], ["a.txt"], td)
        ok = (
            rc == 1
            and "selftest-readonly FAIL a.txt" in out
            and "readonly 0/1 sentinels unchanged" in out
            and "1/1 suites passed" in out
        )
        record("aggregate-modified-sentinel-prints-fail-and-returns-1", ok)
        with open(os.path.join(td, "a.txt"), "w", encoding="utf-8") as f:
            f.write("alpha")

        def create():
            with open(os.path.join(td, "new.txt"), "w", encoding="utf-8") as f:
                f.write("new")
            return 0

        rc, out = run([("create", create)], ["new.txt"], td)
        ok = rc == 1 and "selftest-readonly FAIL new.txt" in out and "readonly 0/1 sentinels unchanged" in out
        record("aggregate-created-sentinel-from-absent-returns-1", ok)
        os.remove(os.path.join(td, "new.txt"))

        rc, out = run([("ok", lambda: 0)], ["never.txt"], td)
        ok = rc == 0 and "selftest-readonly PASS never.txt" in out and "readonly 1/1 sentinels unchanged" in out
        record("aggregate-absent-sentinel-both-sides-passes", ok)

        def delete():
            os.remove(os.path.join(td, "b.txt"))
            return 0

        rc, out = run([("delete", delete)], ["b.txt"], td)
        ok = rc == 1 and "selftest-readonly FAIL b.txt" in out and "readonly 0/1 sentinels unchanged" in out
        record("aggregate-deleted-sentinel-returns-1", ok)
        with open(os.path.join(td, "b.txt"), "w", encoding="utf-8") as f:
            f.write("beta")

        old = sys.dont_write_bytecode
        seen = []

        def check_flag():
            seen.append(sys.dont_write_bytecode)
            raise ValueError("flag")

        _rc, _out = run([("flag", check_flag)], ["a.txt"], td)
        ok = seen == [True] and sys.dont_write_bytecode == old
        record("aggregate-disables-bytecode-and-restores-after-error", ok)

        rc, out = run([("e1", boom), ("e2", boom)], ["a.txt"], td)
        ok = rc == 1 and "selftest-all 0/2 suites passed (e1=2, e2=2)" in out and out.count("selftest-suite ERROR") == 2
        record("aggregate-all-suites-error-summary-zero-passed", ok)

        rc, out = run([], ["a.txt"], td)
        ok = rc == 1 and "selftest-all 0/0 suites passed" in out
        record("aggregate-empty-suite-list-returns-1", ok)

        imported = []

        def fake_missing(name):
            imported.append(name)
            raise ModuleNotFoundError("No module named %r" % name)

        calls.clear()
        rc, out = run([
            ("check_page_freshness", _lazy_selftest("missing_suite", importer=fake_missing)),
            ("good", good),
        ], ["a.txt"], td)
        ok = (
            rc == 1
            and calls == ["good"]
            and imported == ["missing_suite"]
            and "selftest-suite ERROR check_page_freshness ModuleNotFoundError: No module named 'missing_suite'" in out
            and "selftest-all 1/2 suites passed (check_page_freshness=2, good=0)" in out
        )
        record("lazy-import-failure-diagnosed-and-other-suites-run", ok)

        class NoSelftest(object):
            pass

        def fake_no_attr(name):
            imported.append(name)
            return NoSelftest()

        imported.clear()
        rc, out = run([
            ("broken_attr", _lazy_selftest("m", importer=fake_no_attr)),
        ], ["a.txt"], td)
        ok = (
            rc == 1
            and imported == ["m"]
            and "selftest-suite ERROR broken_attr AttributeError: " in out
            and "selftest-all 0/1 suites passed (broken_attr=2)" in out
        )
        record("lazy-missing-selftest-attribute-diagnosed", ok)

        imported.clear()

        class GoodMod(object):
            @staticmethod
            def selftest():
                return 0

        fn = _lazy_selftest("probe", importer=lambda name: imported.append(name) or GoodMod)
        ok = imported == [] and fn() == 0 and imported == ["probe"]
        record("lazy-selftest-imports-only-when-called", ok)

        class BadMod(object):
            @staticmethod
            def selftest():
                return 1

        fn = _lazy_selftest("badprobe", importer=lambda name: BadMod)
        record("lazy-selftest-preserves-nonzero-return", fn() == 1)

        specs = _default_suite_specs()
        ok = (
            [n for n, _ in specs] == ["check_script_inventory", "check_count_claims",
                                      "audit_skill_plans", "check_leveling_budget",
                                      "check_page_freshness", "sync_site", "quality_audit"]
            and all(callable(f) for _, f in specs)
            and specs[6][1] is selftest
        )
        record("default-specs-seven-names-with-self-selftest", ok)

        abs_td = os.path.abspath(td)
        rc, out = run([("boom", boom), ("good", good)], ["a.txt"], td)
        ok = (
            rc == 1
            and "selftest-readonly PASS a.txt" in out
            and not _path_leaks(out, (td, abs_td))
        )
        record("aggregate-diagnostics-omit-temp-abs-path", ok)

        calls.clear()
        rc, out = run([
            ("check_page_freshness", _lazy_selftest("missing_suite", importer=fake_missing)),
            ("good", good),
        ], ["a.txt"], td)
        ok = (
            rc == 1
            and out.index("selftest-suite ERROR check_page_freshness") < out.index("selftest-readonly PASS a.txt")
            and out.index("selftest-readonly PASS a.txt") < out.index("selftest-all 1/2 suites passed")
        )
        record("import-error-line-precedes-readonly-and-summary", ok)

        rc, out = run([
            ("a", _lazy_selftest("m1", importer=fake_missing)),
            ("b", _lazy_selftest("m2", importer=fake_missing)),
        ], ["a.txt"], td)
        ok = (
            rc == 1
            and out.count("selftest-suite ERROR") == 2
            and "selftest-all 0/2 suites passed (a=2, b=2)" in out
            and "readonly 1/1 sentinels unchanged" in out
        )
        record("two-import-failures-summary-0-of-2-still-checks-sentinels", ok)

        calls.clear()
        real_missing_name = "quality_audit_missing_suite_487"
        sys.modules.pop(real_missing_name, None)
        rc, out = run([
            ("real_missing", _lazy_selftest(real_missing_name)),
            ("good", good),
        ], ["a.txt"], td)
        ok = (
            rc == 1
            and calls == ["good"]
            and ("selftest-suite ERROR real_missing ModuleNotFoundError: No module named %r" % real_missing_name) in out
            and "selftest-all 1/2 suites passed (real_missing=2, good=0)" in out
        )
        record("real-missing-module-import-diagnosed-without-injected-importer", ok)

        ok = (
            rc == 1
            and not _path_leaks(out, (td, abs_td, ROOT))
            and "selftest-readonly PASS a.txt" in out
        )
        record("real-missing-module-output-omits-repo-and-temp-paths", ok)

        def case_two_of_two():
            print("quality_audit: selftest 2/2 passed")
            return 0

        def case_three_of_three():
            print("quality_audit: selftest 3/3 passed")
            return 0

        rc, out = run([("two", case_two_of_two), ("three", case_three_of_three)], ["a.txt"], td)
        ok = (
            rc == 0
            and "selftest-cases 5/5 cases passed across 2 suites" in out
            and out.index("selftest-cases") < out.index("selftest-all")
        )
        record("total-case-summary-sums-passed-and-total-across-suites", ok)

        def case_one_of_three():
            print("quality_audit: selftest 1/3 passed")
            return 1

        rc, out = run([("partial", case_one_of_three), ("whole", case_two_of_two)], ["a.txt"], td)
        ok = (
            rc == 1
            and "selftest-cases 3/5 cases passed across 2 suites" in out
            and "selftest-all 1/2 suites passed (partial=1, whole=0)" in out
        )
        record("total-case-summary-reports-partial-failures", ok)

        def case_one_of_two_but_zero_rc():
            print("quality_audit: selftest 1/2 passed")
            return 0

        rc, out = run([("mismatch", case_one_of_two_but_zero_rc)], ["a.txt"], td)
        ok = (
            rc == 1
            and "selftest-cases 1/2 cases passed across 1 suites" in out
            and "selftest-all 1/1 suites passed (mismatch=0)" in out
        )
        record("total-case-summary-mismatch-fails-even-when-suite-returns-zero", ok)

        rc, out = run([("silent", lambda: 0)], ["a.txt"], td)
        ok = rc == 0 and "selftest-cases" not in out and "selftest-readonly PASS a.txt" in out
        record("total-case-summary-omitted-when-suites-print-no-count-line", ok)

        # 第488轮追加六条：临时 sys.path 里的真实坏模块文件与非 ModuleNotFoundError 降级。
        bad_noattr = "qa_bad_noattr_488"
        bad_raise = "qa_bad_raise_488"
        bad_noncall = "qa_bad_noncall_488"
        bad_callraise = "qa_bad_callraise_502"
        bad_callraise2 = "qa_bad_callraise2_503"
        fixtures = (
            (bad_noattr, "PLACEHOLDER = 1\n"),
            (bad_raise, "raise RuntimeError('bad module import 488')\n"),
            (bad_callraise, "def selftest():\n    raise RuntimeError('bad selftest call 502')\n"),
            (bad_callraise2, "def selftest():\n    raise ValueError('bad selftest call 503')\n"),
            (bad_noncall, "selftest = 42\n"),
        )
        for modname, body in fixtures:
            with open(os.path.join(td, modname + ".py"), "w", encoding="utf-8") as f:
                f.write(body)
            sys.modules.pop(modname, None)
        sys.path.insert(0, td)
        try:
            calls.clear()
            rc, out = run([
                ("real_noattr", _lazy_selftest(bad_noattr)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and "selftest-suite ERROR real_noattr AttributeError:" in out
                and ("module %r has no attribute 'selftest'" % bad_noattr) in out
                and "selftest-all 1/2 suites passed (real_noattr=2, good=0)" in out
                and "selftest-readonly PASS a.txt" in out
            )
            record("real-module-file-missing-selftest-attribute-diagnosed", ok)

            calls.clear()
            rc, out = run([
                ("real_raise", _lazy_selftest(bad_raise)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and "selftest-suite ERROR real_raise RuntimeError: bad module import 488" in out
                and "selftest-all 1/2 suites passed (real_raise=2, good=0)" in out
                and "selftest-readonly PASS a.txt" in out
            )
            record("real-module-file-import-time-exception-diagnosed", ok)

            calls.clear()
            rc, out = run([
                ("real_callraise", _lazy_selftest(bad_callraise)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and bad_callraise in sys.modules
                and "selftest-suite ERROR real_callraise RuntimeError: bad selftest call 502" in out
                and out.index("selftest-suite ERROR real_callraise") < out.index("selftest-readonly PASS a.txt")
                and out.index("selftest-readonly PASS a.txt") < out.index("selftest-all 1/2 suites passed")
                and "selftest-all 1/2 suites passed (real_callraise=2, good=0)" in out
                and not _path_leaks(out, (td, abs_td, ROOT))
            )
            record("real-module-selftest-call-time-runtime-error-diagnosed", ok)

            calls.clear()
            rc, out = run([
                ("real_callraise", _lazy_selftest(bad_callraise)),
                ("real_callraise2", _lazy_selftest(bad_callraise2)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and bad_callraise in sys.modules
                and bad_callraise2 in sys.modules
                and out.count("selftest-suite ERROR") == 2
                and "selftest-suite ERROR real_callraise RuntimeError: bad selftest call 502" in out
                and "selftest-suite ERROR real_callraise2 ValueError: bad selftest call 503" in out
                and out.index("selftest-suite ERROR real_callraise") < out.index("selftest-suite ERROR real_callraise2")
                and out.index("selftest-suite ERROR real_callraise2") < out.index("selftest-readonly PASS a.txt")
                and out.index("selftest-readonly PASS a.txt") < out.index("selftest-all 1/3 suites passed")
                and "selftest-all 1/3 suites passed (real_callraise=2, real_callraise2=2, good=0)" in out
                and "readonly 1/1 sentinels unchanged" in out
                and not _path_leaks(out, (td, abs_td, ROOT))
            )
            record("real-module-consecutive-call-time-exceptions-aggregate-counts", ok)

            rc, out = run([("real_noncall", _lazy_selftest(bad_noncall))], ["a.txt"], td)
            ok = (
                rc == 1
                and "selftest-suite ERROR real_noncall TypeError: " in out
                and "not callable" in out
                and "selftest-all 0/1 suites passed (real_noncall=2)" in out
                and "selftest-readonly PASS a.txt" in out
            )
            record("real-module-file-noncallable-selftest-diagnosed", ok)

            calls.clear()
            rc, out_mixed = run([
                ("real_noattr", _lazy_selftest(bad_noattr)),
                ("real_raise", _lazy_selftest(bad_raise)),
                ("real_noncall", _lazy_selftest(bad_noncall)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and out_mixed.count("selftest-suite ERROR") == 3
                and "selftest-all 1/4 suites passed (real_noattr=2, real_raise=2, real_noncall=2, good=0)" in out_mixed
                and "readonly 1/1 sentinels unchanged" in out_mixed
            )
            record("real-bad-module-files-diagnosed-while-good-suite-and-sentinel-run", ok)

            rc, out_order = run([
                ("real_noattr", _lazy_selftest(bad_noattr)),
                ("real_raise", _lazy_selftest(bad_raise)),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and out_order.index("selftest-suite ERROR real_noattr") < out_order.index("selftest-readonly PASS a.txt")
                and out_order.index("selftest-readonly PASS a.txt") < out_order.index("selftest-all 0/2 suites passed")
                and not _path_leaks(out_order, (td, abs_td, ROOT))
                and "selftest-readonly PASS a.txt" in out_order
            )
            record("real-bad-module-file-diagnostics-omit-paths-and-keep-order", ok)
        finally:
            sys.path.remove(td)
            for modname, _body in fixtures:
                sys.modules.pop(modname, None)
        ok = (
            td not in sys.path
            and all(modname not in sys.modules for modname, _body in fixtures)
            and not os.path.exists(os.path.join(td, "__pycache__"))
        )
        record("real-bad-module-fixtures-restore-path-modules-and-create-no-bytecode", ok)

        # 第490轮追加六条：路径卫生守卫的负例，故意注入含路径文本确认它真的会变红。
        injected_root = "prefix " + ROOT + "/scripts/quality_audit.py suffix"
        ok = _path_leaks(injected_root, (ROOT,)) == [ROOT]
        record("hygiene-guard-flags-repo-root-in-injected-text", ok)

        injected_tmp = "Traceback: " + abs_td + "/quality_audit_bad_490.py"
        ok = _path_leaks(injected_tmp, (abs_td,)) == [abs_td]
        record("hygiene-guard-flags-temp-abs-path-in-injected-text", ok)

        needle_a = "/needle-alpha-490"
        needle_b = "/needle-beta-490"
        mixed = needle_b + " then " + needle_a + " then " + needle_b + " again"
        ok = _path_leaks(mixed, (needle_a, needle_b, needle_a, "")) == [needle_a, needle_b]
        record("hygiene-guard-returns-all-leaks-in-needle-order-without-duplicates", ok)

        ok = (
            _path_leaks("selftest-suite ERROR fake RuntimeError: boom", (td, abs_td, ROOT)) == []
            and _path_leaks("", (td, abs_td, ROOT)) == []
        )
        record("hygiene-guard-passes-clean-diagnostic-text-with-empty-list", ok)

        def leaky_suite():
            print("quality_audit: selftest-suite ERROR leaky RuntimeError: /%s/leaky_490.py" % abs_td)
            return 2

        rc, out_leaky = run([("leaky", leaky_suite)], ["a.txt"], td)
        leaks = _path_leaks(out_leaky, (td, abs_td, ROOT))
        ok = (
            rc == 1
            and "selftest-all 0/1 suites passed (leaky=2)" in out_leaky
            and abs_td in leaks
            and "selftest-readonly PASS a.txt" in out_leaky
        )
        record("hygiene-guard-turns-red-on-injected-path-printed-by-suite", ok)

        calls.clear()
        rc, out_clean = run([("good", good)], ["a.txt"], td)
        ok = (
            rc == 0
            and calls == ["good"]
            and _path_leaks(out_clean, (td, abs_td, ROOT)) == []
            and "selftest-all 1/1 suites passed (good=0)" in out_clean
        )
        record("hygiene-guard-clean-suite-output-stays-green", ok)

        # 第491轮追加六条：真实包导入与语法错误降级演练，以及异常诊断的路径卫生。
        pkg_raise = "qa_pkg_raise_491"
        pkg_sub = "qa_pkg_sub_491"
        bad_syntax = "qa_bad_syntax_491"
        pkg_raise_dir = os.path.join(td, pkg_raise)
        os.makedirs(pkg_raise_dir)
        with open(os.path.join(pkg_raise_dir, "__init__.py"), "w", encoding="utf-8") as f:
            f.write("raise RuntimeError('bad package import 491')\n")
        pkg_sub_dir = os.path.join(td, pkg_sub)
        os.makedirs(pkg_sub_dir)
        with open(os.path.join(pkg_sub_dir, "__init__.py"), "w", encoding="utf-8") as f:
            f.write("from .sub import VALUE\n")
        with open(os.path.join(pkg_sub_dir, "sub.py"), "w", encoding="utf-8") as f:
            f.write("raise RuntimeError('bad submodule import 491')\n")
        with open(os.path.join(td, bad_syntax + ".py"), "w", encoding="utf-8") as f:
            f.write("def broken(:\n")
        new_mods = (pkg_raise, pkg_sub, pkg_sub + ".sub", bad_syntax)
        for modname in new_mods:
            sys.modules.pop(modname, None)
        sys.path.insert(0, td)
        try:
            calls.clear()
            rc, out_pkg = run([
                ("real_pkg_raise", _lazy_selftest(pkg_raise)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and "selftest-suite ERROR real_pkg_raise RuntimeError: bad package import 491" in out_pkg
                and "selftest-all 1/2 suites passed (real_pkg_raise=2, good=0)" in out_pkg
                and "selftest-readonly PASS a.txt" in out_pkg
                and "readonly 1/1 sentinels unchanged" in out_pkg
            )
            record("real-package-init-exception-diagnosed", ok)

            calls.clear()
            rc, out_sub = run([
                ("real_pkg_sub", _lazy_selftest(pkg_sub)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and "selftest-suite ERROR real_pkg_sub RuntimeError: bad submodule import 491" in out_sub
                and "selftest-all 1/2 suites passed (real_pkg_sub=2, good=0)" in out_sub
                and "selftest-readonly PASS a.txt" in out_sub
            )
            record("real-package-submodule-import-exception-diagnosed", ok)

            calls.clear()
            rc, out_syn = run([
                ("real_syntax", _lazy_selftest(bad_syntax)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and "selftest-suite ERROR real_syntax SyntaxError: " in out_syn
                and "invalid syntax" in out_syn
                and "selftest-all 1/2 suites passed (real_syntax=2, good=0)" in out_syn
                and _path_leaks(out_syn, (td, abs_td, ROOT)) == []
                and "selftest-readonly PASS a.txt" in out_syn
            )
            record("real-syntax-error-module-diagnosed", ok)

            calls.clear()
            rc, out_mix = run([
                ("real_pkg_raise", _lazy_selftest(pkg_raise)),
                ("real_pkg_sub", _lazy_selftest(pkg_sub)),
                ("real_syntax", _lazy_selftest(bad_syntax)),
                ("good", good),
            ], ["a.txt"], td)
            ok = (
                rc == 1
                and calls == ["good"]
                and out_mix.count("selftest-suite ERROR") == 3
                and "selftest-all 1/4 suites passed (real_pkg_raise=2, real_pkg_sub=2, real_syntax=2, good=0)" in out_mix
                and out_mix.index("selftest-suite ERROR real_pkg_raise")
                < out_mix.index("selftest-suite ERROR real_pkg_sub")
                < out_mix.index("selftest-readonly PASS a.txt")
                < out_mix.index("selftest-all 1/4 suites passed")
                and _path_leaks(out_mix, (td, abs_td, ROOT)) == []
                and "readonly 1/1 sentinels unchanged" in out_mix
            )
            record("real-package-and-syntax-diagnostics-omit-paths-and-keep-order", ok)
        finally:
            sys.path.remove(td)
            for modname in new_mods:
                sys.modules.pop(modname, None)
        for dirpath, dirnames, _filenames in os.walk(td):
            if "__pycache__" in dirnames:
                pycache_found = True
                break
        else:
            pycache_found = False
        ok = (
            td not in sys.path
            and all(modname not in sys.modules for modname in new_mods)
            and not pycache_found
        )
        record("real-package-and-syntax-fixtures-restore-path-and-create-no-bytecode", ok)

        syntax_path = abs_td + "/qa_pkg_raise_491/__init__.py"
        syntax_exc = SyntaxError(
            "invalid syntax near " + syntax_path,
            (syntax_path, 1, 12, "def broken(:\n", 1, 13),
        )

        class MultiLinePathError(Exception):
            def __str__(self):
                return "first line\n" + syntax_path

        summary_exc = _exception_summary(syntax_exc, td)
        summary_multi = _exception_summary(MultiLinePathError(), td)
        ok = (
            _path_leaks(summary_exc, (td, abs_td, ROOT)) == []
            and "<file>" in summary_exc
            and "\n" not in summary_exc
            and _path_leaks(summary_multi, (td, abs_td, ROOT)) == []
            and "\n" not in summary_multi
            and summary_multi.startswith("first line <file>")
        )
        record("exception-summary-scrubs-absolute-filename-and-collapses-lines", ok)

        # 第492轮追加六条：路径针互为前缀时的命中集合与顺序（守卫仍按传入顺序去重）。
        prefix_short = "/needle-route-492"
        prefix_long = prefix_short + "/sub/leaf.py"
        ok = (
            _path_leaks("trace at " + prefix_long + " end", (prefix_short, prefix_long))
            == [prefix_short, prefix_long]
        )
        record("path-guard-prefix-needles-short-first-reports-both-in-order", ok)

        ok = (
            _path_leaks("trace at " + prefix_long + " end", (prefix_long, prefix_short))
            == [prefix_long, prefix_short]
        )
        record("path-guard-prefix-needles-long-first-reports-both-in-order", ok)

        ok = _path_leaks("trace at " + prefix_short + " end", (prefix_long, prefix_short)) == [prefix_short]
        record("path-guard-prefix-needles-short-only-text-reports-short-only", ok)

        ok = (
            _path_leaks(
                prefix_long + " and again " + prefix_long,
                (prefix_short, prefix_long, prefix_short, "", prefix_long),
            )
            == [prefix_short, prefix_long]
        )
        record("path-guard-prefix-needles-deduplicate-with-empty-needles", ok)

        prefix_sib_a = prefix_short + "/a/leaf.py"
        prefix_sib_b = prefix_short + "/b/leaf.py"
        ok = (
            _path_leaks(
                prefix_sib_b + " then " + prefix_sib_a,
                (prefix_sib_a, prefix_short, prefix_sib_b, prefix_sib_a),
            )
            == [prefix_sib_a, prefix_short, prefix_sib_b]
        )
        record("path-guard-prefix-needles-report-multiple-siblings-in-needle-order", ok)

        def prefix_leaky_suite():
            print("quality_audit: selftest-suite ERROR prefix RuntimeError: " + prefix_long)
            return 2

        rc, out_prefix = run([("prefix", prefix_leaky_suite)], ["a.txt"], td)
        prefix_leaks = _path_leaks(out_prefix, (td, prefix_short, prefix_long, abs_td, ROOT))
        ok = (
            rc == 1
            and "selftest-all 0/1 suites passed (prefix=2)" in out_prefix
            and prefix_leaks == [prefix_short, prefix_long]
            and _path_leaks(out_prefix, (ROOT,)) == []
        )
        record("path-guard-prefix-needles-turn-red-on-aggregated-output", ok)

        # 第493轮追加三条：--write-report 写后重读校验（临时路径 + 可注入 reader，不碰真实报告）。
        def capture_write(report, path=None, reader=None, label=None):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = write_report(report, path=path, reader=reader, label=label)
            return rc, buf.getvalue()

        qsample = {"ok": True, "version": "9.9.9", "items": [1, "汉"], "counts": {"inference": 670}}
        q_ok = os.path.join(td, "qa-report-ok.json")
        qrc_ok, qout_ok = capture_write(qsample, path=q_ok)
        qraw_ok = open(q_ok, encoding="utf-8").read()
        q_badpath = os.path.join(td, "no-such-dir-493", "qa-report.json")
        qrc_bad, qout_bad = capture_write(qsample, path=q_badpath)
        record("write-report-roundtrip-without-newline-and-write-failure-code",
               qrc_ok == 0 and not qraw_ok.endswith("\n") and json.loads(qraw_ok) == qsample
               and qrc_bad == 2 and "写报告失败" in qout_bad and "FileNotFoundError" in qout_bad
               and td not in qout_bad and "no-such-dir-493" not in qout_bad)

        q_read = os.path.join(td, "qa-report-read-fail.json")

        def q_boom_reader(_p):
            raise PermissionError("denied " + td)

        qrc_r, qout_r = capture_write(qsample, path=q_read, reader=q_boom_reader,
                                      label="data/quality_report.json")
        qraw_r = open(q_read, encoding="utf-8").read()
        record("write-report-reread-oserror-returns-1-and-keeps-file",
               qrc_r == 1 and not qraw_r.endswith("\n") and json.loads(qraw_r) == qsample
               and "写后校验读取失败" in qout_r and "PermissionError" in qout_r
               and "data/quality_report.json" in qout_r
               and qout_r.count("\n") == 1 and td not in qout_r and ROOT not in qout_r)

        q_mis = os.path.join(td, "qa-report-mismatch.json")
        qrc_m, qout_m = capture_write(
            qsample, path=q_mis, reader=lambda _p: json.dumps({"ok": False}),
            label="data/quality_report.json")
        q_cor = os.path.join(td, "qa-report-corrupt.json")
        qrc_c, qout_c = capture_write(
            qsample, path=q_cor, reader=lambda _p: "{not-json", label="data/quality_report.json")
        record("write-report-mismatch-and-corrupt-reread-return-1",
               qrc_m == 1 and "写后校验不一致" in qout_m and "data/quality_report.json" in qout_m
               and td not in qout_m
               and qrc_c == 1 and "写后校验解析失败" in qout_c and "JSONDecodeError" in qout_c
               and td not in qout_c
               and json.loads(open(q_mis, encoding="utf-8").read()) == qsample
               and json.loads(open(q_cor, encoding="utf-8").read()) == qsample)

        # 第500轮追加一条：主审计 write_report 三类失败诊断追加净化异常摘要。
        q_multi = os.path.join(td, "qa-report-multiline-500.json")

        def q_multi_err(_p):
            raise PermissionError("first line\ndenied " + td + " and " + os.path.join(td, "sub", "x"))

        qrc_x, qout_x = capture_write(qsample, path=q_multi, reader=q_multi_err,
                                      label="data/quality_report.json")
        q_dir = os.path.join(td, "qa-dir-target-500")
        os.mkdir(q_dir)
        qrc_d, qout_d = capture_write(qsample, path=q_dir)
        q_parse = os.path.join(td, "qa-report-parse-500.json")
        qrc_p, qout_p = capture_write(qsample, path=q_parse, reader=lambda _p: "{bad",
                                      label="data/quality_report.json")
        record("write-report-failure-diagnostics-use-sanitized-exception-summary",
               qrc_x == 1 and qout_x.count("\n") == 1 and "<file>" in qout_x
               and "PermissionError: first line denied <file> and <file>/sub/x" in qout_x
               and qrc_d == 2 and qout_d.count("\n") == 1
               and "IsADirectoryError: " in qout_d and "<file>" in qout_d
               and qrc_p == 1 and qout_p.count("\n") == 1
               and "JSONDecodeError: Expecting" in qout_p
               and all(_path_leaks(t, (td, abs_td, ROOT)) == []
                       for t in (qout_x, qout_d, qout_p)))

        # 第497轮追加六条：路径针的词边界语义，界定同名前缀兄弟目录与子路径、嵌入后缀。
        base497 = "/needle-boundary-497"
        sib497 = base497 + "-extra"
        ok = (
            _path_leaks("Traceback: " + sib497 + "/leaf.py", (base497,)) == []
            and _path_leaks("at " + base497 + " end", (base497,)) == [base497]
        )
        record("path-guard-sibling-hyphen-directory-does-not-match-parent-needle", ok)

        suffix_texts = (
            "at " + sib497 + "2/leaf.py end",
            "at " + base497 + "_bak/leaf.py end",
            "at " + base497 + ".py end",
            "at " + base497 + "copy/leaf.py end",
        )
        ok = all(_path_leaks(t, (base497,)) == [] for t in suffix_texts)
        record("path-guard-sibling-name-continuations-do-not-match-parent-needle", ok)

        exact_texts = (
            "at " + base497 + "/sub/leaf.py end",
            'error "' + base497 + '"',
            "at (" + base497 + ")",
            "at " + base497 + ": boom",
        )
        ok = all(_path_leaks(t, (base497,)) == [base497] for t in exact_texts)
        record("path-guard-child-path-and-delimited-exact-path-still-match", ok)

        ok = (
            _path_leaks("at /data" + base497 + "/leaf.py end", (base497,)) == []
            and _path_leaks("at x" + base497 + " end", (base497,)) == []
        )
        record("path-guard-embedded-suffix-path-does-not-match-needle", ok)

        mixed497 = (
            "sibling " + sib497 + "/leaf.py then real " + base497 + "/a.txt"
        )
        ok = (
            _path_leaks(mixed497, (base497, sib497)) == [base497, sib497]
            and _path_leaks(mixed497, (sib497, base497)) == [sib497, base497]
        )
        record("path-guard-sibling-and-real-needles-report-only-real-in-needle-order", ok)

        def sibling_only_suite():
            print("quality_audit: selftest-suite ERROR sibling RuntimeError: " + sib497 + "/leaf.py")
            return 2

        def parent_child_suite():
            print("quality_audit: selftest-suite ERROR parent RuntimeError: " + base497 + "/real.py")
            return 2

        rc_sib, out_sib = run([("sibling", sibling_only_suite)], ["a.txt"], td)
        rc_par, out_par = run([("parent", parent_child_suite)], ["a.txt"], td)
        ok = (
            rc_sib == 1
            and rc_par == 1
            and "selftest-all 0/1 suites passed (sibling=2)" in out_sib
            and "selftest-all 0/1 suites passed (parent=2)" in out_par
            and _path_leaks(out_sib, (base497,)) == []
            and _path_leaks(out_sib, (td, abs_td, ROOT)) == []
            and _path_leaks(out_par, (base497,)) == [base497]
        )
        record("path-guard-aggregated-output-distinguishes-sibling-from-parent-path", ok)

        # 第501轮追加一条：被兄弟后缀与嵌入前缀两次拒绝后，单针扫描仍命中后续合法子路径。
        late_501 = "at " + td + "-extra/x then at /data" + td + " then at " + td + "/sub/x"
        ok = _path_leaks(late_501, (td,)) == [td]
        record("hygiene-guard-resumes-after-rejected-boundary-hits", ok)

        # 第505轮追加一条：假套件记录行注入仓库根子路径，走完整聚合输出后确认输出卫生守卫会变红。
        repo_line = os.path.join(ROOT, "README.md")

        def root_leaky_suite():
            print("quality_audit: selftest PASS fake-case at " + repo_line)
            return 0

        rc_root, out_root = run([("rootleak", root_leaky_suite)], ["a.txt"], td)
        rc_clean, out_clean505 = run([("good", good)], ["a.txt"], td)
        ok = (
            rc_root == 0
            and "quality_audit: selftest PASS fake-case at " + repo_line in out_root
            and _path_leaks(out_root, (ROOT,)) == [ROOT]
            and _path_leaks(out_root, (td, abs_td)) == []
            and rc_clean == 0
            and _path_leaks(out_clean505, (ROOT, td, abs_td)) == []
        )
        record("output-hygiene-guard-turns-red-on-injected-repo-line-in-suite-output", ok)

        # 第506轮追加一条：假套件记录行注入临时目录子路径，走完整聚合输出后确认输出卫生守卫会变红且干净套件仍绿。
        temp_line = os.path.join(td, "x.json")

        def temp_leaky_suite():
            print("quality_audit: selftest PASS fake-case at " + temp_line)
            return 0

        rc_temp, out_temp = run([("templeak", temp_leaky_suite)], ["a.txt"], td)
        rc_clean506, out_clean506 = run([("good", good)], ["a.txt"], td)
        ok = (
            rc_temp == 0
            and "quality_audit: selftest PASS fake-case at " + temp_line in out_temp
            and _path_leaks(out_temp, (td, abs_td)) == [td]
            and _path_leaks(out_temp, (ROOT,)) == []
            and rc_clean506 == 0
            and _path_leaks(out_clean506, (ROOT, td, abs_td)) == []
        )
        record("output-hygiene-guard-turns-red-on-injected-temp-line-in-suite-output", ok)

        # 第507轮追加一条：同一假套件聚合输出同时含临时目录与仓库根记录行，按两种针表返回保序双针。
        dual_td_line = os.path.join(td, "x.json")
        dual_root_line = os.path.join(ROOT, "README.md")

        def dual_leaky_suite():
            print("quality_audit: selftest PASS fake-case at " + dual_td_line)
            print("quality_audit: selftest PASS fake-case at " + dual_root_line)
            return 0

        rc_dual, out_dual = run([("dualleak", dual_leaky_suite)], ["a.txt"], td)
        rc_clean507, out_clean507 = run([("good", good)], ["a.txt"], td)
        ok = (
            rc_dual == 0
            and "quality_audit: selftest PASS fake-case at " + dual_td_line in out_dual
            and "quality_audit: selftest PASS fake-case at " + dual_root_line in out_dual
            and _path_leaks(out_dual, (ROOT, td, abs_td)) == [ROOT, td]
            and _path_leaks(out_dual, (td, ROOT, abs_td)) == [td, ROOT]
            and rc_clean507 == 0
            and _path_leaks(out_clean507, (ROOT, td, abs_td)) == []
        )
        record("output-hygiene-guard-turns-red-on-injected-dual-lines-needle-order", ok)

        # 第508轮追加两条：自检汇总报告落盘回读与写入失败分支。
        def counted_good_508():
            print("quality_audit: selftest PASS fake-a")
            print("quality_audit: selftest 2/2 passed")
            return 0

        def counted_bad_508():
            print("quality_audit: selftest FAIL fake-b")
            print("quality_audit: selftest 1/2 passed")
            return 1

        summary_508 = os.path.join(td, "selftest_summary_report.json")
        buf508 = io.StringIO()
        with contextlib.redirect_stdout(buf508):
            rc_sum = _run_selftest_all(
                [("counted", counted_good_508), ("broken", counted_bad_508)],
                ["a.txt"], td, summary_path=summary_508)
        out_sum = buf508.getvalue()
        rep_sum = json.load(open(summary_508, encoding="utf-8"))
        ok = (
            rc_sum == 1
            and "quality_audit: selftest-report -> data/selftest_summary_report.json" in out_sum
            and rep_sum["generated_by"] == "scripts/quality_audit.py --write-selftest-report"
            and rep_sum["suite_passed"] == 1 and rep_sum["suite_total"] == 2
            and rep_sum["case_passed"] == 3 and rep_sum["case_total"] == 4
            and rep_sum["case_suites"] == 2
            and rep_sum["readonly_unchanged"] == 1 and rep_sum["readonly_total"] == 1
            and rep_sum["ok"] is False
            and rep_sum["suites"] == [
                {"name": "counted", "cases_passed": 2, "cases_total": 2,
                 "has_cases": True, "returncode": 0},
                {"name": "broken", "cases_passed": 1, "cases_total": 2,
                 "has_cases": True, "returncode": 1},
            ]
            and _path_leaks(out_sum, (td, os.path.abspath(td), ROOT)) == []
        )
        record("selftest-summary-report-records-suite-and-case-counts", ok)

        bad_summary_508 = os.path.join(td, "missing-dir-508", "selftest_summary_report.json")
        buf508b = io.StringIO()
        with contextlib.redirect_stdout(buf508b):
            rc_sum_bad = _run_selftest_all([("counted", counted_good_508)], ["a.txt"], td,
                                           summary_path=bad_summary_508)
        out_sum_bad = buf508b.getvalue()
        ok = (
            rc_sum_bad == 2
            and "quality_audit: 写自检汇总报告失败：data/selftest_summary_report.json (FileNotFoundError: " in out_sum_bad
            and "<file>" in out_sum_bad
            and "selftest-report ->" not in out_sum_bad
            and _path_leaks(out_sum_bad, (td, os.path.abspath(td), ROOT)) == []
            and not os.path.exists(bad_summary_508)
        )
        record("selftest-summary-report-write-failure-returns-2-with-relative-label", ok)

        def good_summary_509():
            return {
                "generated_by": SELFTEST_SUMMARY_GENERATED_BY,
                "suites": [
                    {"name": name, "cases_passed": 1, "cases_total": 1,
                     "has_cases": True, "returncode": 0}
                    for name in SELFTEST_SUMMARY_SUITES
                ],
                "suite_passed": 7, "suite_total": 7,
                "case_passed": 7, "case_total": 7, "case_suites": 7,
                "readonly_unchanged": 8, "readonly_total": 8, "ok": True,
            }

        good_doc_509 = good_summary_509()
        bad_internal_509 = good_summary_509()
        bad_internal_509["suites"][1]["cases_passed"] = 2
        live_drift_509 = good_summary_509()
        live_drift_509["case_total"] = 8
        live_drift_509["suites"][6]["cases_total"] = 2
        path_good_509 = os.path.join(td, "selftest_summary_report.json")
        with open(path_good_509, "w", encoding="utf-8") as f:
            json.dump(good_doc_509, f, ensure_ascii=False)
        res_ok_509 = _selftest_summary_report_check(path_good_509, live_summary=good_doc_509)
        res_bad_509 = _selftest_summary_report_check(path_good_509, live_summary=live_drift_509)
        ok = (
            _selftest_summary_problems(good_doc_509) == []
            and any("case_passed" in x for x in _selftest_summary_problems(bad_internal_509))
            and res_ok_509["ok"] is True and res_ok_509["drift"] is False
            and res_ok_509["suite_total"] == 7 and res_ok_509["case_total"] == 7
            and res_ok_509["problems"] == []
            and res_bad_509["ok"] is False and res_bad_509["drift"] is True
            and "case_total" in res_bad_509["diffs"]
            and "suites[quality_audit].cases_total" in res_bad_509["diffs"]
            and any("与实时聚合输出不一致" in x for x in res_bad_509["problems"])
        )
        record("selftest-summary-consistency-validates-internal-and-live-counts", ok)

        missing_509 = os.path.join(td, "missing-dir-509", "selftest_summary_report.json")
        res_missing_509 = _selftest_summary_report_check(missing_509, live_summary=good_doc_509)
        bad_json_509 = os.path.join(td, "bad_json_509.json")
        with open(bad_json_509, "w", encoding="utf-8") as f:
            f.write("{")
        res_badjson_509 = _selftest_summary_report_check(bad_json_509, live_summary=good_doc_509)
        diag_509 = " ".join(res_missing_509["problems"] + res_badjson_509["problems"])
        ok = (
            res_missing_509["ok"] is False and res_missing_509["drift"] is False
            and res_missing_509["suite_total"] is None and res_missing_509["case_total"] is None
            and "data/selftest_summary_report.json 读取/解析失败 (FileNotFoundError: " in diag_509
            and res_badjson_509["ok"] is False
            and "data/selftest_summary_report.json 读取/解析失败 (JSONDecodeError: " in diag_509
            and _path_leaks(diag_509, (td, os.path.abspath(td), ROOT)) == []
            and not os.path.exists(missing_509)
        )
        record("selftest-summary-consistency-missing-and-corrupt-report-use-relative-diagnostics", ok)

        # 第510轮追加两条：三份实时重算软检查报告落盘一致性；第511轮扩到五份（补加点预算与加点方案审计报告）。
        def write_json_510(name, obj):
            p = os.path.join(td, name)
            with open(p, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False)
            return p

        def valid_closing_docs():
            si_part = lambda name: {
                "section": name, "parse_error": None, "documented": [], "actual": [],
                "undocumented": [], "ghost": [], "ok": True,
            }
            si_counts = {
                "documented": 1, "actual": 1, "undocumented": 0, "ghost": 0,
                "data_documented": 0, "data_actual": 0, "data_undocumented": 0, "data_ghost": 0,
                "docs_documented": 0, "docs_actual": 0, "docs_undocumented": 0, "docs_ghost": 0,
                "schema_documented": 0, "schema_actual": 0, "schema_undocumented": 0, "schema_ghost": 0,
                "top_documented": 0, "top_actual": 0, "top_undocumented": 0, "top_ghost": 0,
                "top_dirs_documented": 0, "top_dirs_actual": 0, "top_dirs_undocumented": 0, "top_dirs_ghost": 0,
                "annotations_entries": 1, "annotations_uncommented": 0, "annotations_prefixed": 1,
                "annotations_prefix_missing": 0, "annotations_prefix_unknown": 0,
                "annotations_prefix_scope_invalid": 0, "annotations_generated": 0,
                "annotations_generated_missing_script": 0, "runbook_expected": 1,
                "runbook_mentioned": 1, "runbook_missing": 0, "runbook_ghost": 0,
                "runbook_role_mismatch": 0,
            }
            return {
                "data/count_claim_report.json": {
                    "actual": {"laning.checks": 1, "teamfight.principles": 1, "teamfight.checks": 1,
                               "support_vision.principles": 1, "support_vision.checks": 1,
                               "draft.principles": 1, "draft.combos": 1, "decisions.branches": 1,
                               "decisions.checks": 1, "objectives": 1, "timings": 1, "inferences": 2,
                               "rules": 1, "matchups": 1, "items": 1, "builds": 1, "hero_builds": 1,
                               "data_gaps": 1},
                    "claim_count": 2,
                    "skipped_quoted": 0, "skipped_delta": 0, "skipped_op": 0,
                    "claims_by_source": {"tactics": 0, "inference": 2, "index": 0, "readme": 0,
                                         "matchups": 0, "items": 0},
                    "counts": {"OK": 2, "SNAPSHOT": 0, "UNTAGGED": 0},
                    "untagged": [], "unresolved": [], "name_claims": [],
                },
                "data/page_freshness_report.json": {
                    "generated_by": "scripts/check_page_freshness.py", "page": "docs/index.html",
                    "ok": True, "diff_count": 0, "top_keys": 2, "leaf_count": 5,
                    "ignored": ["meta/generated_at"], "diffs": [], "version": "0.9.240",
                    "site_copy": {
                        "path": "../dota2-kb-site/index.html", "dir": "../dota2-kb-site",
                        "present": True, "extras": [], "extras_detail": [],
                        "site_sha256": "a" * 64, "site_bytes": 10,
                        "repo_sha256": "a" * 64, "repo_bytes": 10, "same": True,
                    },
                    "page_chars": 100,
                },
                "data/script_inventory_report.json": {
                    "generated_by": "scripts/check_script_inventory.py",
                    "readme": "README.md", "section": "## 目录结构 / scripts/",
                    "parse_error": None, "documented": ["quality_audit.py"],
                    "actual": ["quality_audit.py"], "undocumented": [], "ghost": [],
                    "data": si_part("data"), "docs": si_part("docs"), "schema": si_part("schema"),
                    "top": si_part("top"), "top_dirs": si_part("top_dirs"),
                    "annotations": {
                        "section": "annotations", "parse_error": None, "entries": 1,
                        "commented": 1, "uncommented": [], "prefixed": 1,
                        "prefix_missing": [], "prefix_unknown": [], "prefix_scope_invalid": [],
                        "prefix_counts": {"审计": 1}, "generated": 0, "generated_named": 0,
                        "generated_missing_script": [], "ok": True,
                    },
                    "runbook": {
                        "section": "runbook", "parse_error": None,
                        "expected": ["quality_audit.py"], "mentioned": ["quality_audit.py"],
                        "prose_mentioned": [], "prose_only": [],
                        "all_mentioned": ["quality_audit.py"], "missing": [], "ghost": [],
                        "role_mismatch": [], "ok": True,
                    },
                    "ok": True, "counts": si_counts,
                },
                "data/leveling_budget_report.json": {
                    "checked_strict": 2, "error_count": 0, "errors": [],
                    "variant_count": 1,
                    "variants": [["dark-willow", "4档技能 2 个", {"a": 4, "b": 4, "c": 3, "d": 2, "e": 1}]],
                },
                "data/skill_plan_audit.json": {
                    "checked": 2, "strict_convention": 2, "legacy_convention": 0,
                    "legacy_heroes": [], "data_gaps": [], "errors": [], "warnings": [],
                    "counts": {"heroes": 3, "plans": 2},
                },
            }

        base_510 = valid_closing_docs()
        for _name, _obj in base_510.items():
            write_json_510(os.path.basename(_name), _obj)
        res_same_510 = _closing_reports_check(base_510, root=td)
        bad_510 = {k: json.loads(json.dumps(v)) for k, v in base_510.items()}
        bad_510["data/count_claim_report.json"]["extra"] = 1
        bad_510["data/page_freshness_report.json"]["leaf_count"] = 6
        bad_510["data/script_inventory_report.json"].pop("counts")
        bad_510["data/leveling_budget_report.json"]["error_count"] = 1
        bad_510["data/skill_plan_audit.json"]["checked"] = 1
        res_drift_510 = _closing_reports_check(bad_510, root=td)
        res_nolive_510 = _closing_report_check(
            "data/count_claim_report.json",
            os.path.join(td, "count_claim_report.json"), None)
        diffs_510 = res_drift_510["results"]
        diag_510 = " ".join(res_drift_510["problems"])
        ok = (
            [label for label, _ in CLOSING_REPORT_SPECS] == [
                "data/count_claim_report.json",
                "data/page_freshness_report.json",
                "data/script_inventory_report.json",
                "data/leveling_budget_report.json",
                "data/skill_plan_audit.json",
            ]
            and res_same_510["ok"] is True and res_same_510["checked"] == 5
            and res_same_510["drifted"] == 0 and res_same_510["semantic"] == 0
            and res_same_510["problems"] == []
            and res_drift_510["ok"] is False and res_drift_510["checked"] == 5
            and res_drift_510["drifted"] == 5 and res_drift_510["semantic"] == 0
            and "缺少键 extra" in diffs_510["data/count_claim_report.json"]["diffs"]
            and "leaf_count" in diffs_510["data/page_freshness_report.json"]["diffs"]
            and "多出键 counts" in diffs_510["data/script_inventory_report.json"]["diffs"]
            and "error_count" in diffs_510["data/leveling_budget_report.json"]["diffs"]
            and "checked" in diffs_510["data/skill_plan_audit.json"]["diffs"]
            and "与实时重算不一致" in diag_510
            and res_nolive_510["ok"] is False
            and "缺少实时重算结果" in " ".join(res_nolive_510["problems"])
            and _path_leaks(diag_510, (td, os.path.abspath(td), ROOT)) == []
        )
        record("closing-reports-consistency-validates-drift-and-key-mismatch", ok)

        miss_path_510 = os.path.join(td, "missing-dir-510", "page_freshness_report.json")
        res_miss_510 = _closing_report_check(
            "data/page_freshness_report.json", miss_path_510, {"ok": True})
        bad_json_path_510 = os.path.join(td, "bad_json_510.json")
        with open(bad_json_path_510, "w", encoding="utf-8") as f:
            f.write("{")
        res_badjson_510 = _closing_report_check(
            "data/count_claim_report.json", bad_json_path_510, {"a": 1})
        not_obj_path_510 = write_json_510("not_obj_510.json", [1, 2])
        res_notobj_510 = _closing_report_check(
            "data/script_inventory_report.json", not_obj_path_510, {"a": 1})
        miss_lb_510 = os.path.join(td, "missing-dir-510", "leveling_budget_report.json")
        res_miss_lb_510 = _closing_report_check(
            "data/leveling_budget_report.json", miss_lb_510, {"checked_strict": 121})
        badjson_spa_510 = os.path.join(td, "bad_json_spa_510.json")
        with open(badjson_spa_510, "w", encoding="utf-8") as f:
            f.write("{")
        res_badjson_spa_510 = _closing_report_check(
            "data/skill_plan_audit.json", badjson_spa_510, {"checked": 126})
        diag_510b = " ".join(
            res_miss_510["problems"] + res_badjson_510["problems"]
            + res_notobj_510["problems"] + res_miss_lb_510["problems"]
            + res_badjson_spa_510["problems"])
        ok = (
            res_miss_510["ok"] is False and res_miss_510["top_keys"] is None
            and "data/page_freshness_report.json 读取/解析失败 (FileNotFoundError: " in diag_510b
            and res_badjson_510["ok"] is False and res_badjson_510["drift"] is False
            and "data/count_claim_report.json 读取/解析失败 (JSONDecodeError: " in diag_510b
            and res_notobj_510["ok"] is False and "顶层不是 JSON 对象" in diag_510b
            and res_miss_lb_510["ok"] is False and res_miss_lb_510["top_keys"] is None
            and "data/leveling_budget_report.json 读取/解析失败 (FileNotFoundError: " in diag_510b
            and res_badjson_spa_510["ok"] is False
            and "data/skill_plan_audit.json 读取/解析失败 (JSONDecodeError: " in diag_510b
            and _path_leaks(diag_510b, (td, os.path.abspath(td), ROOT)) == []
            and not os.path.exists(miss_path_510) and not os.path.exists(miss_lb_510)
        )
        record("closing-reports-consistency-missing-corrupt-and-nonobject-relative-diagnostics", ok)

        # 第512轮追加三条：五份收尾报告关键分母字段语义校验、坏类型与实时一致仍校验、汇总语义份数与漂移分离。
        def sem_copy(label):
            return json.loads(json.dumps(base_510[label]))

        base_sem_issues = {
            label: _closing_report_semantics(label, base_510[label])
            for label, _ in CLOSING_REPORT_SPECS
        }
        cc_bad = sem_copy("data/count_claim_report.json")
        cc_bad["counts"]["OK"] = 1
        cc_sum_issues = _closing_report_semantics("data/count_claim_report.json", cc_bad)
        cc_bad2 = sem_copy("data/count_claim_report.json")
        cc_bad2["claims_by_source"]["inference"] = 1
        cc_src_issues = _closing_report_semantics("data/count_claim_report.json", cc_bad2)
        pg_bad = sem_copy("data/page_freshness_report.json")
        pg_bad["diff_count"] = 1
        pg_bad["site_copy"]["repo_sha256"] = "bb"
        pg_sem_issues = _closing_report_semantics("data/page_freshness_report.json", pg_bad)
        si_bad = sem_copy("data/script_inventory_report.json")
        si_bad["undocumented"] = ["b.py"]
        si_bad["annotations"]["prefixed"] = 0
        si_bad["runbook"]["mentioned"] = []
        si_sem_issues = _closing_report_semantics("data/script_inventory_report.json", si_bad)
        lv_bad = sem_copy("data/leveling_budget_report.json")
        lv_bad["error_count"] = 1
        lv_bad["variant_count"] = 2
        lv_sem_issues = _closing_report_semantics("data/leveling_budget_report.json", lv_bad)
        sp_bad = sem_copy("data/skill_plan_audit.json")
        sp_bad["legacy_convention"] = 1
        sp_bad["counts"]["plans"] = 1
        sp_sem_issues = _closing_report_semantics("data/skill_plan_audit.json", sp_bad)
        ok = (
            all(v == [] for v in base_sem_issues.values())
            and any("三分类之和须等于 claim_count" in x for x in cc_sum_issues)
            and any("分源之和须等于 claim_count" in x for x in cc_src_issues)
            and any("min(diff_count, 200)" in x for x in pg_sem_issues)
            and any("须等于 (diff_count == 0)" in x for x in pg_sem_issues)
            and any("same 为真时 site_sha256 须等于 repo_sha256" in x for x in pg_sem_issues)
            and any("documented 减 actual 的差集" in x for x in si_sem_issues)
            and any("annotations.prefixed" in x for x in si_sem_issues)
            and any("runbook.missing" in x for x in si_sem_issues)
            and any("error_count 须等于 errors 长度" in x for x in lv_sem_issues)
            and any("variant_count 须等于 variants 长度" in x for x in lv_sem_issues)
            and any("checked 须等于 strict_convention 加 legacy_convention" in x for x in sp_sem_issues)
            and any("legacy_convention 须等于 legacy_heroes 长度" in x for x in sp_sem_issues)
            and any("counts.plans 须等于 checked" in x for x in sp_sem_issues)
        )
        record("closing-reports-semantics-validates-five-report-denominator-relations", ok)

        tc = sem_copy("data/count_claim_report.json")
        tc["claim_count"] = True
        tp = sem_copy("data/page_freshness_report.json")
        tp["ok"] = 1
        tl = sem_copy("data/leveling_budget_report.json")
        tl["checked_strict"] = -1
        ts = sem_copy("data/script_inventory_report.json")
        ts["annotations"]["entries"] = "1"
        tsa = sem_copy("data/skill_plan_audit.json")
        tsa["counts"]["plans"] = True
        tc_issues = " ".join(_closing_report_semantics("data/count_claim_report.json", tc))
        tp_issues = " ".join(_closing_report_semantics("data/page_freshness_report.json", tp))
        tl_issues = " ".join(_closing_report_semantics("data/leveling_budget_report.json", tl))
        ts_issues = " ".join(_closing_report_semantics("data/script_inventory_report.json", ts))
        tsa_issues = " ".join(_closing_report_semantics("data/skill_plan_audit.json", tsa))
        sem_bad_lv = sem_copy("data/leveling_budget_report.json")
        sem_bad_lv["error_count"] = 2
        sem_bad_lv_path = write_json_510("sem_bad_lv_512.json", sem_bad_lv)
        res_sem_live = _closing_report_check(
            "data/leveling_budget_report.json", sem_bad_lv_path, sem_bad_lv)
        res_sem_nolive = _closing_report_check(
            "data/leveling_budget_report.json", sem_bad_lv_path, None)
        diag_sem_live = " ".join(res_sem_live["problems"])
        diag_sem_nolive = " ".join(res_sem_nolive["problems"])
        ok = (
            "claim_count 须为非负整数" in tc_issues
            and "ok 须为布尔值" in tp_issues
            and "checked_strict 须为非负整数" in tl_issues
            and "annotations.entries 须为非负整数" in ts_issues
            and "counts 须为字符串到非负整数的对象" in tsa_issues
            and res_sem_live["ok"] is False and res_sem_live["drift"] is False
            and res_sem_live["semantic"] is True
            and "语义校验失败" in diag_sem_live
            and "error_count 须等于 errors 长度" in diag_sem_live
            and res_sem_nolive["ok"] is False and res_sem_nolive["semantic"] is True
            and "缺少实时重算结果" in diag_sem_nolive
            and "语义校验失败" in diag_sem_nolive
            and _path_leaks(diag_sem_live + " " + diag_sem_nolive,
                            (td, os.path.abspath(td), ROOT)) == []
        )
        record("closing-reports-semantics-rejects-bad-types-and-integrates-with-drift", ok)

        sem_dir = os.path.join(td, "sem512-summary")
        os.makedirs(sem_dir)
        mixed_disk = {k: json.loads(json.dumps(v)) for k, v in base_510.items()}
        mixed_live = {k: json.loads(json.dumps(v)) for k, v in base_510.items()}
        for target in (mixed_disk, mixed_live):
            target["data/count_claim_report.json"]["counts"]["OK"] = 1
            target["data/page_freshness_report.json"]["site_copy"]["repo_sha256"] = "bb"
        for _name, _obj in mixed_disk.items():
            with open(os.path.join(sem_dir, os.path.basename(_name)), "w", encoding="utf-8") as f:
                json.dump(_obj, f, ensure_ascii=False)
        res_sem_mix = _closing_reports_check(mixed_live, root=sem_dir)
        diag_sem_mix = " ".join(res_sem_mix["problems"])
        ok = (
            res_sem_mix["ok"] is False and res_sem_mix["checked"] == 5
            and res_sem_mix["drifted"] == 0 and res_sem_mix["semantic"] == 2
            and len(res_sem_mix["problems"]) == 2
            and "data/count_claim_report.json 语义校验失败" in diag_sem_mix
            and "data/page_freshness_report.json 语义校验失败" in diag_sem_mix
            and "与实时重算不一致" not in diag_sem_mix
            and _path_leaks(diag_sem_mix, (td, os.path.abspath(td), ROOT, sem_dir, os.path.abspath(sem_dir))) == []
        )
        record("closing-reports-semantics-summary-counts-and-separates-drift", ok)

        # 第513轮追加三条：字段规则与关系规则单一可枚举清单、逐条负面字段夹具、逐条关系负面夹具矩阵。
        spec_labels = [label for label, _ in CLOSING_REPORT_SPECS]
        field_rules = CLOSING_SEMANTIC_FIELD_RULES
        relations = CLOSING_SEMANTIC_RELATIONS
        field_keys = [(r["label"], r["path"]) for r in field_rules]
        rel_ids = [r["id"] for r in relations]
        field_paths_ok = True
        for r in field_rules:
            if r["label"] not in spec_labels or r["type"] not in _SEM_FIELD_MESSAGES:
                field_paths_ok = False
                break
            okp, val = _sem_lookup_path(base_510[r["label"]], r["path"])
            if not okp or not _sem_value_matches_rule(val, r["type"]):
                field_paths_ok = False
                break
        rel_labels_ok = all(
            r["label"] in spec_labels and isinstance(r["id"], str) and r["id"].strip()
            and isinstance(r["description"], str) and r["description"].strip()
            for r in relations)
        ok = (
            set(r["label"] for r in field_rules) == set(spec_labels)
            and set(r["label"] for r in relations) == set(spec_labels)
            and len(field_keys) == len(set(field_keys))
            and len(rel_ids) == len(set(rel_ids))
            and len(field_rules) >= 50 and len(relations) >= 30
            and all(set(r) == {"label", "path", "type"} for r in field_rules)
            and all(set(r) == {"id", "label", "description"} for r in relations)
            and field_paths_ok and rel_labels_ok
            and all(_closing_report_semantics(label, base_510[label]) == [] for label in spec_labels)
        )
        record("closing-semantics-schema-manifest-covers-five-reports-and-valid-docs", ok)

        bad_field_values = {
            "nonneg_int": True,
            "bool": 1,
            "list": {},
            "dict": [],
            "str": 1,
            "nullable_str": 1,
            "nullable_nonneg_int": -1,
            "nullable_bool": 1,
            "str_int_map": {"x": True},
            "str_list": [1],
            "dict_list": ["x"],
        }
        field_mutations_ok = True
        checked_field_rules = 0
        for r in field_rules:
            doc = sem_copy(r["label"])
            keys = r["path"].split(".")
            cur = doc
            for key in keys[:-1]:
                cur = cur[key]
            cur[keys[-1]] = bad_field_values[r["type"]]
            joined = " ".join(_closing_report_semantics(r["label"], doc))
            expected = "%s %s" % (r["path"], _SEM_FIELD_MESSAGES[r["type"]])
            checked_field_rules += 1
            if expected not in joined:
                field_mutations_ok = False
                print("quality_audit: selftest field-rule miss %s -> %s" % (r["path"], joined[:200]))
                break
        integration_ok = True
        seen_labels = set()
        for r in field_rules:
            if r["label"] in seen_labels:
                continue
            seen_labels.add(r["label"])
            doc = sem_copy(r["label"])
            keys = r["path"].split(".")
            cur = doc
            for key in keys[:-1]:
                cur = cur[key]
            cur[keys[-1]] = bad_field_values[r["type"]]
            fpath = write_json_510("field_neg_513_%s.json" % len(seen_labels), doc)
            res = _closing_report_check(r["label"], fpath, doc)
            diag = " ".join(res["problems"])
            if not (res["ok"] is False and res["semantic"] is True and res["drift"] is False
                    and "语义校验失败" in diag
                    and _path_leaks(diag, (td, os.path.abspath(td), ROOT)) == []):
                integration_ok = False
                print("quality_audit: selftest field-integration miss %s -> %s" % (r["label"], diag[:200]))
                break
        ok = (
            field_mutations_ok and integration_ok
            and checked_field_rules == len(field_rules)
            and len(seen_labels) == len(spec_labels)
        )
        record("closing-semantics-field-manifest-rejects-bad-types-with-semantic-not-drift", ok)

        # 第516轮追加两条：字段清单必须覆盖五份报告全部顶层键与固定容器键、全部声明类型；非可空规则删键仍须报错。
        paths_by_label_516 = {}
        for r in field_rules:
            paths_by_label_516.setdefault(r["label"], set()).add(r["path"])
        fixed_containers_516 = {
            "data/page_freshness_report.json": ["site_copy"],
            "data/script_inventory_report.json": ["data", "docs", "schema", "top", "top_dirs",
                                                   "annotations", "runbook"],
        }
        cover_ok_516 = True
        for label in spec_labels:
            doc = base_510[label]
            paths = paths_by_label_516.get(label, set())
            for k in doc:
                if k not in paths and not any(p.startswith(k + ".") for p in paths):
                    cover_ok_516 = False
                    print("quality_audit: selftest top-level field uncovered %s %s" % (label, k))
            for cname in fixed_containers_516.get(label, []):
                cobj = doc.get(cname)
                if not isinstance(cobj, dict):
                    cover_ok_516 = False
                    continue
                for k in cobj:
                    if "%s.%s" % (cname, k) not in paths:
                        cover_ok_516 = False
                        print("quality_audit: selftest container field uncovered %s %s.%s" % (label, cname, k))
        ok = (
            cover_ok_516 and len(field_rules) == 124
            and {r["type"] for r in field_rules} == set(_SEM_FIELD_MESSAGES)
            and set(paths_by_label_516) == set(spec_labels)
        )
        record("closing-semantics-field-manifest-covers-top-level-fixed-containers-and-types", ok)

        missing_rules_ok_516 = True
        missing_rules_checked_516 = 0
        for r in field_rules:
            if r["type"].startswith("nullable_"):
                continue
            doc = sem_copy(r["label"])
            keys = r["path"].split(".")
            cur = doc
            for key in keys[:-1]:
                cur = cur[key]
            cur.pop(keys[-1], None)
            joined = " ".join(_closing_report_semantics(r["label"], doc))
            expected = "%s %s" % (r["path"], _SEM_FIELD_MESSAGES[r["type"]])
            missing_rules_checked_516 += 1
            if expected not in joined:
                missing_rules_ok_516 = False
                print("quality_audit: selftest missing-field rule miss %s -> %s" % (r["path"], joined[:200]))
                break
        ok = (
            missing_rules_ok_516 and missing_rules_checked_516 == sum(
                1 for r in field_rules if not r["type"].startswith("nullable_"))
            and missing_rules_checked_516 == 109
            and all(_closing_report_semantics(label, base_510[label]) == [] for label in spec_labels)
        )
        record("closing-semantics-required-field-rules-reject-deleted-keys", ok)

        def mut_set(path, value):
            def mut(doc):
                cur = doc
                keys = path.split(".")
                for key in keys[:-1]:
                    cur = cur[key]
                cur[keys[-1]] = value
            return mut

        def mut_many(*ops):
            def mut(doc):
                for fn in ops:
                    fn(doc)
            return mut

        def _mk_extra_517(name, sha, kind, docs_path=None, docs_bytes=None,
                          docs_sha256=None, same_as_docs=None, size=2):
            return {"name": name, "bytes": size, "sha256": sha, "kind": kind,
                    "docs_path": docs_path, "docs_bytes": docs_bytes,
                    "docs_sha256": docs_sha256, "same_as_docs": same_as_docs}

        def mut_extras_517(items):
            def mut(doc):
                doc["site_copy"]["extras"] = [it["name"] for it in items]
                doc["site_copy"]["extras_detail"] = json.loads(json.dumps(items))
            return mut

        orphan_a_517 = _mk_extra_517("a.bin", "a" * 64, "orphan", size=3)
        orphan_b_517 = _mk_extra_517("b.bin", "b" * 64, "orphan", size=4)
        shadow_ok_517 = _mk_extra_517("build.py", "a" * 64, "docs-shadow",
                                      docs_path="docs/build.py", docs_bytes=2,
                                      docs_sha256="a" * 64, same_as_docs=True)

        def mut_counts_swap_522(doc):
            items = list(doc["counts"].items())
            items[0], items[1] = items[1], items[0]
            doc["counts"] = dict(items)

        def mut_skill_top_swap_523(doc):
            items = list(doc.items())
            items[0], items[1] = items[1], items[0]
            doc.clear()
            doc.update(items)

        def mut_skill_counts_swap_523(doc):
            doc["counts"] = {"plans": doc["counts"]["plans"], "heroes": doc["counts"]["heroes"]}

        def mut_leveling_top_swap_524(doc):
            items = list(doc.items())
            items[0], items[1] = items[1], items[0]
            doc.clear()
            doc.update(items)

        def _swap_first_two_items_525(doc):
            items = list(doc.items())
            items[0], items[1] = items[1], items[0]
            doc.clear()
            doc.update(items)

        def mut_count_untagged_swap_525(doc):
            doc["untagged"] = [{
                "file": "inference", "path": ".inferences[0]", "claim": "820 条定理", "n": 820,
                "scope": "", "owner": "inferences", "actual": 2, "status": "UNTAGGED", "context": "x",
            }]
            ordered = list(doc["untagged"][0].items())
            ordered[0], ordered[1] = ordered[1], ordered[0]
            doc["untagged"][0] = dict(ordered)
            doc["counts"]["UNTAGGED"] = 1
            doc["counts"]["OK"] = max(0, doc["counts"]["OK"] - 1)

        def mut_count_name_claims_swap_525(doc):
            doc["name_claims"] = [{
                "claim": "1 条", "path": ".inferences[0].name", "n": 1,
                "owner": "inferences", "actual": 1, "status": "OK",
            }]

        def mut_page_site_copy_swap_525(doc):
            items = list(doc["site_copy"].items())
            items[-1], items[-2] = items[-2], items[-1]
            doc["site_copy"] = dict(items)

        def mut_page_extra_swap_525(doc):
            swapped = dict(reversed(list(orphan_a_517.items())))
            doc["site_copy"]["extras"] = ["a.bin"]
            doc["site_copy"]["extras_detail"] = [swapped]

        def _swap_dict_first_two_526(d):
            items = list(d.items())
            items[0], items[1] = items[1], items[0]
            d.clear()
            d.update(items)

        def mut_inventory_part_swap_526(doc):
            _swap_dict_first_two_526(doc["data"])

        def mut_inventory_anno_swap_526(doc):
            _swap_dict_first_two_526(doc["annotations"])

        def mut_inventory_runbook_swap_526(doc):
            _swap_dict_first_two_526(doc["runbook"])

        def mut_inventory_rm_role_526(doc):
            doc["runbook"]["role_mismatch"] = [{"file": "quality_audit.py", "role": "审计"}]
            doc["runbook"]["ok"] = False
            doc["counts"]["runbook_role_mismatch"] = 1
            doc["ok"] = False

        def mut_inventory_anno_dup_527(doc):
            doc["annotations"]["uncommented"] = ["x.py", "x.py"]

        def mut_inventory_anno_unknown_prefix_527(doc):
            doc["annotations"]["prefix_unknown"] = [{"file": "x.py", "prefix": "审计"}]

        def mut_inventory_anno_scope_coverage_527(doc):
            doc["annotations"]["prefix_scope_invalid"] = [
                {"file": "x.py", "prefix": "数据", "scope": "schema"}]

        def mut_inventory_anno_scope_allowed_527(doc):
            doc["annotations"]["prefix_counts"] = {"审计": 1, "契约": 1}
            doc["annotations"]["prefix_scope_invalid"] = [
                {"file": "x.py", "prefix": "契约", "scope": "schema"}]

        def mut_inventory_anno_prefix_zero_527(doc):
            doc["annotations"]["prefix_counts"] = {"审计": 0}

        def mut_inventory_rb_dup_mentioned_527(doc):
            doc["runbook"]["mentioned"] = ["quality_audit.py", "quality_audit.py"]

        def mut_inventory_rb_rm_outside_actual_527(doc):
            doc["runbook"]["role_mismatch"] = [{"file": "legacy.py", "role": "说明"}]

        def mut_inventory_rb_rm_bad_word_527(doc):
            doc["runbook"]["role_mismatch"] = [{"file": "quality_audit.py", "role": "乱写"}]

        relation_matrix = {
            "count-claims-counts-sum": ("data/count_claim_report.json", mut_set("counts.OK", 1), "三分类之和须等于 claim_count"),
            "count-untagged-length": ("data/count_claim_report.json", mut_many(mut_set("counts.UNTAGGED", 1), mut_set("untagged", [])), "长度须等于 counts.UNTAGGED"),
            "count-claims-source-sum": ("data/count_claim_report.json", mut_set("claims_by_source.inference", 1), "分源之和须等于 claim_count"),
            "count-untagged-item-shape": ("data/count_claim_report.json", mut_set("untagged", [{"file": "x"}]), "untagged[0] 须含九键、status 为 UNTAGGED 且 n/actual 为非负整数"),
            "count-name-claims-shape": ("data/count_claim_report.json", mut_set("name_claims", [{"path": "x"}]), "name_claims[0] 须含六键且 status 属三分类"),
            "count-claims-source-keys-order": ("data/count_claim_report.json", mut_set("claims_by_source", {"tactics": 1, "inference": 1, "index": 1, "readme": 1, "matchups": 1, "items": 1, "scripts": 0}), "claims_by_source 键集与顺序须为 tactics/inference/index/readme/matchups/items"),
            "count-counts-keys-order": ("data/count_claim_report.json", mut_set("counts", {"OK": 1, "SNAPSHOT": 1, "UNTAGGED": 1, "INFO": 0}), "counts 键集与顺序须为 OK/SNAPSHOT/UNTAGGED"),
            "count-actual-key-shape": ("data/count_claim_report.json", mut_set("actual", {"bogus": 1}), "actual 键须为九个固定键"),
            "count-unresolved-item-shape": ("data/count_claim_report.json", mut_set("unresolved", [["scripts", "data/x.json", "1 条", 1]]), "unresolved[0] 须为 [源名, 路径, 原文, 整数] 四元且源名属六源白名单"),
            "count-name-claims-path-suffix": ("data/count_claim_report.json", mut_set("name_claims", [{"path": "data/inference.json", "claim": "826 条", "n": 826, "owner": "inferences", "actual": 826, "status": "OK"}]), "name_claims[0] path 须以 .name 结尾"),
            "count-name-claims-path-shape": ("data/count_claim_report.json", mut_set("name_claims", [{"path": ".teamfight.checks13.name", "claim": "2 条定理", "n": 2, "owner": "inferences", "actual": 2, "status": "OK"}]), "name_claims[0].path 须形如"),
            "count-name-claims-owner-in-actual": ("data/count_claim_report.json", mut_set("name_claims", [{"path": ".objectives[0].name", "claim": "5 条 principles", "n": 5, "owner": "ghost.checks", "actual": 5, "status": "OK"}]), "name_claims[0].owner 须为 actual 映射里已有的清单名"),
            "count-name-claims-actual-matches-owner": ("data/count_claim_report.json", mut_set("name_claims", [{"path": ".teamfight.checks[13].name", "claim": "1 条定理", "n": 1, "owner": "inferences", "actual": 1, "status": "OK"}]), "name_claims[0].actual 须等于 actual[owner]"),
            "count-name-claims-status-matches-n": ("data/count_claim_report.json", mut_set("name_claims", [{"path": ".teamfight.checks[13].name", "claim": "3 条定理", "n": 3, "owner": "inferences", "actual": 2, "status": "OK"}]), "name_claims[0].status OK 当且仅当 n 等于 actual"),
            "count-name-claims-n-appears-in-claim": ("data/count_claim_report.json", mut_set("name_claims", [{"path": ".teamfight.checks[13].name", "claim": "若干条定理", "n": 2, "owner": "inferences", "actual": 2, "status": "OK"}]), "name_claims[0].n claim 原文须出现等于 n 的整数"),
            "count-toplevel-keys-order": ("data/count_claim_report.json", _swap_first_two_items_525, "顶层键集与顺序须恰为 actual/claim_count/skipped_quoted/skipped_delta/skipped_op/claims_by_source/counts/untagged/unresolved/name_claims"),
            "count-actual-keys-order": ("data/count_claim_report.json", mut_set("actual", dict(reversed(list(sem_copy("data/count_claim_report.json")["actual"].items())))), "键集与顺序须恰为九项板块键"),
            "count-untagged-entry-key-order": ("data/count_claim_report.json", mut_count_untagged_swap_525, "untagged[0] 键集与顺序须恰为 file/path/claim/n/scope/owner/actual/status/context"),
            "count-name-claims-entry-key-order": ("data/count_claim_report.json", mut_count_name_claims_swap_525, "name_claims[0] 键集与顺序须恰为 path/claim/n/owner/actual/status"),
            "page-diffs-truncation": ("data/page_freshness_report.json", mut_many(mut_set("diff_count", 1), mut_set("diffs", [])), "截断后长度须等于 min(diff_count, 200)"),
            "page-ok-matches-diff-count": ("data/page_freshness_report.json", mut_many(mut_set("diff_count", 1), mut_set("diffs", ["x"]), mut_set("ok", True)), "ok 须等于 (diff_count == 0)"),
            "page-version-nullable-string": ("data/page_freshness_report.json", mut_many(mut_set("ok", False), mut_set("diff_count", 1), mut_set("diffs", ["x"]), mut_set("version", 1)), "version 须为字符串或 null"),
            "page-version-when-ok": ("data/page_freshness_report.json", mut_set("version", ""), "页面通过时须为非空字符串"),
            "page-extras-order": ("data/page_freshness_report.json", mut_many(mut_set("site_copy.extras", ["a"]), mut_set("site_copy.extras_detail", [{"name": "b"}])), "名字顺序须与 extras 一致"),
            "page-site-same-flag": ("data/page_freshness_report.json", mut_set("site_copy.same", None), "site_copy.same 须为布尔值"),
            "page-site-present-fields": ("data/page_freshness_report.json", mut_set("site_copy.site_bytes", -1), "site_copy.site_bytes 须为非负整数"),
            "page-site-same-fingerprints": ("data/page_freshness_report.json", mut_set("site_copy.repo_sha256", "bb"), "same 为真时 site_sha256 须等于 repo_sha256"),
            "page-extras-detail-sorted-unique": ("data/page_freshness_report.json", mut_extras_517([orphan_b_517, orphan_a_517]), "严格升序且不重复"),
            "page-extras-detail-item-shape": ("data/page_freshness_report.json", mut_extras_517([_mk_extra_517("a.bin", "a" * 64, "weird", size=3)]), "固定八键且字段类型与 kind 枚举合法"),
            "page-extras-detail-shadow-branch": ("data/page_freshness_report.json", mut_extras_517([dict(shadow_ok_517, same_as_docs=False)]), "docs-shadow 分支 docs_path/docs_bytes/docs_sha256/same_as_docs 须与指纹一致"),
            "page-extras-detail-orphan-branch": ("data/page_freshness_report.json", mut_extras_517([dict(orphan_a_517, docs_path="docs/a.bin")]), "orphan 分支 docs_path/docs_bytes/docs_sha256/same_as_docs 须全为 null"),
            "page-site-absent-no-fingerprints": ("data/page_freshness_report.json", mut_set("site_copy.present", False), "present 为假时不得带非空指纹或 same 标志"),
            "page-failure-branch-summary": ("data/page_freshness_report.json", mut_many(mut_set("diffs", [{"path": "", "kind": "missing-page", "page": None, "fresh": None}]), mut_set("diff_count", 1), mut_set("ok", False), mut_set("leaf_count", 1)), "missing-page/unparsable-page 分支 top_keys/leaf_count 须为 0、version 与 page_chars 须为空或缺失"),
            "page-site-fingerprint-hex64": ("data/page_freshness_report.json", mut_set("site_copy.site_sha256", "A" * 64), "site_copy.site_sha256 须为 64 位小写十六进制"),
            "page-diffs-entry-key-order": ("data/page_freshness_report.json", mut_many(mut_set("ok", False), mut_set("diff_count", 1), mut_set("diffs", [{"path": "a", "kind": "value", "page": "x", "fresh": "y", "extra": 1}])), "键集与顺序须为 path/kind/page/fresh"),
            "page-diffs-kind-enum": ("data/page_freshness_report.json", mut_many(mut_set("ok", False), mut_set("diff_count", 1), mut_set("diffs", [{"path": "a", "kind": "bogus", "page": "x", "fresh": "y"}])), "须属 value/type/missing-in-page/extra-in-page/length/missing-page/unparsable-page"),
            "page-diffs-null-pairing": ("data/page_freshness_report.json", mut_many(mut_set("ok", False), mut_set("diff_count", 1), mut_set("diffs", [{"path": "a", "kind": "missing-in-page", "page": "x", "fresh": "y"}])), "missing-in-page 条目 page 须为 null 且 fresh 为非空字符串"),
            "page-diffs-value-and-length-types": ("data/page_freshness_report.json", mut_many(mut_set("ok", False), mut_set("diff_count", 1), mut_set("diffs", [{"path": "a", "kind": "length", "page": "x", "fresh": 2}])), "length 条目 page 与 fresh 须为非负整数"),
            "page-diffs-failure-single-root": ("data/page_freshness_report.json", mut_many(mut_set("ok", False), mut_set("diff_count", 2), mut_set("top_keys", 0), mut_set("leaf_count", 0), mut_set("version", None), mut_set("page_chars", None), mut_set("diffs", [{"path": "", "kind": "missing-page", "page": None, "fresh": None}])), "出现 missing-page/unparsable-page 时 diff_count 须为 1 且 diffs 仅一条"),
            "page-toplevel-keys-order": ("data/page_freshness_report.json", _swap_first_two_items_525, "顶层键集与顺序须恰为 generated_by/page/ok/diff_count/top_keys/leaf_count/ignored/diffs/version/site_copy"),
            "page-site-copy-keys-order": ("data/page_freshness_report.json", mut_page_site_copy_swap_525, "present 为真时键集与顺序须恰为 path/dir/present/extras/extras_detail/site_sha256/site_bytes/repo_sha256/repo_bytes/same"),
            "page-extras-detail-entry-key-order": ("data/page_freshness_report.json", mut_page_extra_swap_525, "键集与顺序须恰为 name/bytes/sha256/kind/docs_path/docs_bytes/docs_sha256/same_as_docs"),
            "inventory-part-diff-sets": ("data/script_inventory_report.json", mut_set("undocumented", ["b.py"]), "scripts.undocumented 须等于 documented 减 actual 的差集"),
            "inventory-part-ok-formula": ("data/script_inventory_report.json", mut_set("data.ok", False), "data.ok 须与 parse_error 及未登记/幽灵条目一致"),
            "inventory-part-count-mirrors": ("data/script_inventory_report.json", mut_set("counts.documented", 0), "scripts.documented 长度须等于 counts.documented"),
            "inventory-annotations-entry-conservation": ("data/script_inventory_report.json", mut_set("annotations.entries", 2), "annotations entries 须等于 commented 加 uncommented 长度"),
            "inventory-annotations-prefixed-conservation": ("data/script_inventory_report.json", mut_set("annotations.prefix_missing", ["x.py"]), "annotations.prefixed 须等于 entries 减去未注释、缺前缀与未知前缀长度"),
            "inventory-annotations-generated-conservation": ("data/script_inventory_report.json", mut_set("annotations.generated", 1), "annotations generated 须等于 generated_named 加 generated_missing_script 长度"),
            "inventory-annotations-prefix-count-sum": ("data/script_inventory_report.json", mut_set("annotations.prefix_counts", {"审计": 0}), "annotations.prefix_counts 之和须等于 prefixed"),
            "inventory-annotations-count-mirrors": ("data/script_inventory_report.json", mut_set("counts.annotations_entries", 0), "counts.annotations_entries 与分区计数不一致"),
            "inventory-annotations-ok-formula": ("data/script_inventory_report.json", mut_set("annotations.ok", False), "annotations.ok 须与异常清单及 parse_error 一致"),
            "inventory-annotations-prefix-unknown-item-shape": ("data/script_inventory_report.json", mut_set("annotations.prefix_unknown", [{"file": "x.py"}]), "annotations.prefix_unknown[0] 须恰含 file/prefix 两字符串键且按此顺序"),
            "inventory-annotations-prefix-scope-invalid-item-shape": ("data/script_inventory_report.json", mut_set("annotations.prefix_scope_invalid", [{"file": "x.py"}]), "annotations.prefix_scope_invalid[0] 须恰含 file/prefix/scope 三键"),
            "inventory-annotations-prefix-counts-keys-order": ("data/script_inventory_report.json", mut_set("annotations.prefix_counts", {"说明": 0, "审计": 1}), "annotations.prefix_counts 键须按字典序严格升序"),
            "inventory-runbook-role-mismatch-item-shape": ("data/script_inventory_report.json", mut_set("runbook.role_mismatch", [{"file": "quality_audit.py"}]), "runbook.role_mismatch[0] 须恰含 file/role 两键且 file 为字符串、role 为字符串或 null"),
            "inventory-runbook-ghost-vs-actual": ("data/script_inventory_report.json", mut_set("runbook.ghost", ["ghost.py"]), "runbook.ghost 须等于 all_mentioned 中不在顶层 actual 的项"),
            "inventory-runbook-prose-only": ("data/script_inventory_report.json", mut_set("runbook.prose_only", ["x.py"]), "runbook.prose_only 须等于正文提及中不在表格/命令块提及里的项"),
            "inventory-runbook-all-mentioned": ("data/script_inventory_report.json", mut_set("runbook.all_mentioned", []), "runbook.all_mentioned 须等于 mentioned 后接未重复的 prose_mentioned"),
            "inventory-runbook-missing": ("data/script_inventory_report.json", mut_set("runbook.missing", ["x.py"]), "runbook.missing 须等于 expected 中未被 mentioned 覆盖的项"),
            "inventory-runbook-ok-formula": ("data/script_inventory_report.json", mut_set("runbook.ok", False), "runbook.ok 须与 missing/ghost/role_mismatch 及 parse_error 一致"),
            "inventory-runbook-count-mirrors": ("data/script_inventory_report.json", mut_set("counts.runbook_expected", 0), "counts.runbook_expected 须等于 expected 长度"),
            "inventory-toplevel-count-mirrors": ("data/script_inventory_report.json", mut_set("counts.documented", 0), "长度须等于 counts.documented"),
            "inventory-toplevel-ok-formula": ("data/script_inventory_report.json", mut_set("ok", False), "ok 须与 parse_error、未登记/幽灵条目及七个子检查一致"),
            "inventory-counts-keys-order": ("data/script_inventory_report.json", mut_counts_swap_522, "counts 键集与顺序须恰为固定 37 键"),
            "inventory-toplevel-keys-order": ("data/script_inventory_report.json", _swap_first_two_items_525, "顶层键集与顺序须恰为固定十七键"),
            "inventory-partition-keys-order": ("data/script_inventory_report.json", mut_inventory_part_swap_526, "data 键集与顺序须恰为 section/parse_error/documented/actual/undocumented/ghost/ok"),
            "inventory-annotations-keys-order": ("data/script_inventory_report.json", mut_inventory_anno_swap_526, "annotations 键集与顺序须恰为 section/parse_error/entries/commented/uncommented/prefixed/prefix_missing/prefix_unknown/prefix_scope_invalid/prefix_counts/generated/generated_named/generated_missing_script/ok"),
            "inventory-runbook-keys-order": ("data/script_inventory_report.json", mut_inventory_runbook_swap_526, "runbook 键集与顺序须恰为 section/parse_error/expected/mentioned/prose_mentioned/prose_only/all_mentioned/missing/ghost/role_mismatch/ok"),
            "inventory-toplevel-identity-constants": ("data/script_inventory_report.json", mut_set("readme", "OTHER.md"), "generated_by/readme/section 须为固定报告身份常量"),
            "inventory-runbook-expected-sorted-unique": ("data/script_inventory_report.json", mut_set("runbook.expected", ["z.py", "a.py"]), "runbook.expected 须按字典序严格升序且不重复"),
            "inventory-runbook-role-mismatch-outside-runbook-roles": ("data/script_inventory_report.json", mut_inventory_rm_role_526, "role 须为 null 或不属于运行手册三类职责（审计/软检查/收尾同步）"),
            "inventory-annotations-excluded-files-unique-disjoint": ("data/script_inventory_report.json", mut_inventory_anno_dup_527, "uncommented/prefix_missing/prefix_unknown 的 file 须各自不重复且两两不交"),
            "inventory-annotations-prefix-unknown-outside-role-words": ("data/script_inventory_report.json", mut_inventory_anno_unknown_prefix_527, "须不在职责前缀词表且不在 prefix_counts 中"),
            "inventory-annotations-scope-invalid-files-and-prefix-counts": ("data/script_inventory_report.json", mut_inventory_anno_scope_coverage_527, "前缀须在 prefix_counts 中且计数不少于出现次数"),
            "inventory-annotations-scope-invalid-prefix-scope-mismatch": ("data/script_inventory_report.json", mut_inventory_anno_scope_allowed_527, "prefix 须不属 scope 允许集合"),
            "inventory-annotations-prefix-counts-positive": ("data/script_inventory_report.json", mut_inventory_anno_prefix_zero_527, "每项计数须为正整数"),
            "inventory-runbook-mentioned-unique": ("data/script_inventory_report.json", mut_inventory_rb_dup_mentioned_527, "runbook.mentioned 须为不重复的字符串序列"),
            "inventory-runbook-role-mismatch-files-in-actual-and-mentioned": ("data/script_inventory_report.json", mut_inventory_rb_rm_outside_actual_527, "每项 file 须不重复、属顶层 actual 且出现在 all_mentioned 中"),
            "inventory-runbook-role-mismatch-role-in-prefix-words": ("data/script_inventory_report.json", mut_inventory_rb_rm_bad_word_527, "role 须为 null 或十五职责前缀词表之一"),
            "leveling-error-count-length": ("data/leveling_budget_report.json", mut_set("error_count", 1), "error_count 须等于 errors 长度"),
            "leveling-variant-count-length": ("data/leveling_budget_report.json", mut_set("variant_count", 2), "variant_count 须等于 variants 长度"),
            "leveling-variant-item-shape": ("data/leveling_budget_report.json", mut_set("variants", [["x"]]), "variants[0] 须为 [slug, desc, dict] 三元数组"),
            "leveling-error-item-shape": ("data/leveling_budget_report.json", mut_set("errors", [["hero", "L9", "x"]]), "errors[0] 须为 [slug, 阶段, 说明] 三字符串且阶段属 L1/L2/L3"),
            "leveling-variant-fours-match-desc": ("data/leveling_budget_report.json", mut_set("variants", [["dark-willow", "4档技能 2 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}]]), "描述里的 4 档个数须等于档位表内值为 4 的技能数、档位表之和为 14 且每值 1~4"),
            "leveling-toplevel-keys-order": ("data/leveling_budget_report.json", mut_leveling_top_swap_524, "顶层键集与顺序须恰为 checked_strict/error_count/errors/variant_count/variants"),
            "leveling-error-fields-nonempty": ("data/leveling_budget_report.json", mut_many(mut_set("error_count", 1), mut_set("errors", [["", "L1", "x"]])), "errors[0] 的 slug/阶段/说明 须均为非空字符串"),
            "leveling-errors-sorted-by-hero": ("data/leveling_budget_report.json", mut_many(mut_set("error_count", 2), mut_set("errors", [["b", "L1", "x"], ["a", "L1", "y"]])), "errors 的 hero 须非降序"),
            "leveling-error-stage-per-hero": ("data/leveling_budget_report.json", mut_many(mut_set("error_count", 2), mut_set("errors", [["a", "L1", "x"], ["a", "L3", "y"]])), "同一 hero 的阶段须全同且多条时仅可为 L3"),
            "leveling-variants-sorted-unique": ("data/leveling_budget_report.json", mut_set("variants", [["b", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}], ["a", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}]]), "variants 的 slug 须为严格升序且不重复的字符串序列"),
            "leveling-variant-fields-nonempty": ("data/leveling_budget_report.json", mut_set("variants", [["", "4档技能 1 个", {"": 4, "b": 3, "c": 3, "d": 2, "e": 2}]]), "variants[0] 的 slug/desc 须为非空字符串且档位表键须为非空字符串"),
            "skill-checked-sums-conventions": ("data/skill_plan_audit.json", mut_set("strict_convention", 1), "checked 须等于 strict_convention 加 legacy_convention"),
            "skill-legacy-count-length": ("data/skill_plan_audit.json", mut_set("legacy_convention", 1), "legacy_convention 须等于 legacy_heroes 长度"),
            "skill-counts-plans": ("data/skill_plan_audit.json", mut_set("counts.plans", 1), "counts.plans 须等于 checked"),
            "skill-counts-heroes-min": ("data/skill_plan_audit.json", mut_set("counts.heroes", 1), "counts.heroes 不得小于 checked"),
            "skill-data-gaps-shape": ("data/skill_plan_audit.json", mut_set("data_gaps", [{"hero": 1, "skill": "x"}]), "data_gaps 须为含 hero 与 skill 字符串的对象数组"),
            "skill-legacy-heroes-sorted-unique": ("data/skill_plan_audit.json", mut_set("legacy_heroes", ["clinkz", "beastmaster", "broodmother", "dragon-knight", "lone-druid"]), "legacy_heroes 须为严格升序且不重复的字符串序列"),
            "skill-error-warning-item-shape": ("data/skill_plan_audit.json", mut_set("errors", [{"hero": "a", "check": "b"}]), "errors[0] 须含 hero/check/detail 三字符串"),
            "skill-toplevel-keys-order": ("data/skill_plan_audit.json", mut_skill_top_swap_523, "顶层键集与顺序须恰为 checked/strict_convention/legacy_convention/legacy_heroes/data_gaps/errors/warnings/counts"),
            "skill-error-warning-entry-order": ("data/skill_plan_audit.json", mut_set("errors", [{"check": "keys", "hero": "a", "detail": "x"}]), "errors[0] 键集与顺序须恰为 hero/check/detail"),
            "skill-error-warning-check-whitelist": ("data/skill_plan_audit.json", mut_set("warnings", [{"hero": "a", "check": "bogus", "detail": "x"}]), "warnings[0].check 须属生成器检查项白名单（未知检查项：bogus）"),
            "skill-data-gaps-entry-exact-keys": ("data/skill_plan_audit.json", mut_set("data_gaps", [{"hero": "a", "skill": "x", "extra": 1}]), "data_gaps[0] 须恰含 hero/skill 两字符串键且按此顺序"),
            "skill-data-gaps-sorted-unique": ("data/skill_plan_audit.json", mut_set("data_gaps", [{"hero": "b", "skill": "x"}, {"hero": "a", "skill": "y"}]), "data_gaps hero 须非降序"),
            "skill-counts-keys-order": ("data/skill_plan_audit.json", mut_skill_counts_swap_523, "counts 键集与顺序须恰为 heroes/plans"),
        }
        matrix_ok = (set(relation_matrix) == set(rel_ids) and len(relations) == len(rel_ids))
        for r in relations:
            item = relation_matrix.get(r["id"])
            if item is None:
                matrix_ok = False
                continue
            label, mut, expected = item
            if label != r["label"]:
                matrix_ok = False
                continue
            doc = sem_copy(label)
            mut(doc)
            joined = " ".join(_closing_report_semantics(label, doc))
            if expected not in joined:
                matrix_ok = False
                print("quality_audit: selftest relation miss %s -> %s" % (r["id"], joined[:200]))
        ok = matrix_ok and len(relation_matrix) == len(relations) and len(relations) >= 30
        record("closing-semantics-relation-negative-fixture-matrix-covers-all-rules", ok)

        # 第517轮追加两条：用真实 build_report() 输出覆盖页面报告与脚本清单报告的条件分支，
        # 断言字段规则与关系规则对非默认分支同样零误报。
        import importlib.util as _ilu517
        _dwb517 = sys.dont_write_bytecode
        try:
            sys.dont_write_bytecode = True
            _spec517 = _ilu517.spec_from_file_location(
                "qa_selftest_page_517",
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_page_freshness.py"))
            page_mod_517 = _ilu517.module_from_spec(_spec517)
            _spec517.loader.exec_module(page_mod_517)
        except Exception:
            page_mod_517 = None
        finally:
            sys.dont_write_bytecode = _dwb517
        real_page_ok_517 = page_mod_517 is not None
        if real_page_ok_517:
            br517 = os.path.join(td, "page-branches-517")
            br_docs = os.path.join(br517, "docs")
            br_site = os.path.join(br517, "site")
            br_stale = os.path.join(br517, "stale")
            for d in (br_docs, br_site, br_stale):
                os.makedirs(d)
            payload_517 = {"a": 1, "meta": {"version": "9.9.9", "generated_at": "x"}}
            page_text_517 = "const DATA = " + json.dumps(payload_517) + ";"
            page_file_517 = os.path.join(br517, "repo-index.html")
            with open(page_file_517, "w", encoding="utf-8") as f:
                f.write(page_text_517)
            with open(os.path.join(br_docs, "same.txt"), "w", encoding="utf-8") as f:
                f.write("same")
            with open(os.path.join(br_docs, "diff.txt"), "w", encoding="utf-8") as f:
                f.write("old")
            with open(os.path.join(br_site, "index.html"), "w", encoding="utf-8") as f:
                f.write(page_text_517)
            with open(os.path.join(br_site, "same.txt"), "w", encoding="utf-8") as f:
                f.write("same")
            with open(os.path.join(br_site, "diff.txt"), "w", encoding="utf-8") as f:
                f.write("new")
            with open(os.path.join(br_site, "orphan.bin"), "wb") as f:
                f.write(b"oz")
            with open(os.path.join(br_stale, "index.html"), "w", encoding="utf-8") as f:
                f.write(page_text_517 + " ")
            missing_copy_517 = os.path.join(br517, "no-such-site", "index.html")
            missing_dir_517 = os.path.join(br517, "no-such-dir")
            missing_repo_517 = os.path.join(br517, "no-such-repo.html")
            bad_page_517 = os.path.join(br517, "bad.html")
            with open(bad_page_517, "w", encoding="utf-8") as f:
                f.write("not a data page")
            bad_copy_517 = os.path.join(br_stale, "bad-copy.html")
            with open(bad_copy_517, "w", encoding="utf-8") as f:
                f.write("not a data page")

            def _br(page_path=None, site_copy=None, site_dir=None, docs_dir=None):
                return page_mod_517.build_report(
                    page_path=page_path, site_copy=site_copy, site_dir=site_dir,
                    docs_dir=docs_dir, payload=payload_517)

            r_same_517 = _br(page_file_517, os.path.join(br_site, "index.html"), br_site, br_docs)
            r_absent_extras_517 = _br(page_file_517, missing_copy_517, br_site, br_docs)
            r_absent_dir_517 = _br(page_file_517, missing_copy_517, missing_dir_517, br_docs)
            r_stale_517 = _br(page_file_517, os.path.join(br_stale, "index.html"), br_stale, br_docs)
            r_missing_repo_517 = _br(missing_repo_517, os.path.join(br_site, "index.html"), br_site, br_docs)
            r_bad_page_517 = _br(bad_page_517, bad_copy_517, br_stale, br_docs)
            branch_reports_517 = [r_same_517, r_absent_extras_517, r_absent_dir_517,
                                  r_stale_517, r_missing_repo_517, r_bad_page_517]
            for r in branch_reports_517:
                issues = _closing_report_semantics("data/page_freshness_report.json", r)
                if issues:
                    real_page_ok_517 = False
                    print("quality_audit: selftest page branch semantics miss %s" % " | ".join(issues)[:300])
                    break
            if real_page_ok_517:
                sc_same = r_same_517["site_copy"]
                sc_abs = r_absent_extras_517["site_copy"]
                sc_dir = r_absent_dir_517["site_copy"]
                real_page_ok_517 = (
                    r_same_517["ok"] is True and sc_same["present"] is True and sc_same["same"] is True
                    and sc_same["extras"] == ["diff.txt", "orphan.bin", "same.txt"]
                    and [d["kind"] for d in sc_same["extras_detail"]] == ["docs-shadow", "orphan", "docs-shadow"]
                    and [d["same_as_docs"] for d in sc_same["extras_detail"]] == [False, None, True]
                    and r_absent_extras_517["ok"] is True and sc_abs["present"] is False
                    and sc_abs["extras"] == ["diff.txt", "orphan.bin", "same.txt"]
                    and all(k not in sc_abs for k in ("site_bytes", "site_sha256", "repo_bytes", "repo_sha256", "same"))
                    and r_absent_dir_517["ok"] is True and sc_dir["present"] is False
                    and sc_dir["extras"] == [] and sc_dir["extras_detail"] == []
                    and r_stale_517["site_copy"]["present"] is True and r_stale_517["site_copy"]["same"] is False
                    and r_missing_repo_517["ok"] is False and r_missing_repo_517["diff_count"] == 1
                    and r_missing_repo_517["diffs"][0]["kind"] == "missing-page"
                    and r_missing_repo_517["top_keys"] == 0 and r_missing_repo_517["leaf_count"] == 0
                    and r_missing_repo_517["version"] is None and r_missing_repo_517.get("page_chars") is None
                    and r_missing_repo_517["site_copy"]["present"] is True and r_missing_repo_517["site_copy"]["same"] is False
                    and r_bad_page_517["ok"] is False and r_bad_page_517["diff_count"] == 1
                    and r_bad_page_517["diffs"][0]["kind"] == "unparsable-page"
                    and r_bad_page_517["top_keys"] == 0 and r_bad_page_517["leaf_count"] == 0
                    and r_bad_page_517["version"] is None and r_bad_page_517.get("page_chars") is None
                    and r_bad_page_517["site_copy"]["present"] is True and r_bad_page_517["site_copy"]["same"] is True
                )
        record("closing-semantics-accepts-real-page-build-report-conditional-branches", real_page_ok_517)

        inv_parse_ok_517 = True
        si_sub_517 = sem_copy("data/script_inventory_report.json")
        si_sub_517["ok"] = False
        for name in ("data", "docs", "schema", "top", "top_dirs"):
            part = si_sub_517[name]
            part["parse_error"] = "missing-section-517"
            part["ok"] = False
        si_sub_517["annotations"]["parse_error"] = "missing-annotations-517"
        si_sub_517["annotations"]["ok"] = False
        si_sub_517["runbook"]["parse_error"] = "missing-runbook-517"
        si_sub_517["runbook"]["ok"] = False
        issues_sub_517 = _closing_report_semantics("data/script_inventory_report.json", si_sub_517)
        si_top_517 = sem_copy("data/script_inventory_report.json")
        si_top_517["parse_error"] = "no-scripts-section-517"
        si_top_517["ok"] = False
        issues_top_517 = _closing_report_semantics("data/script_inventory_report.json", si_top_517)
        si_ok_bad_517 = sem_copy("data/script_inventory_report.json")
        si_ok_bad_517["ok"] = False
        issues_bad_517 = _closing_report_semantics("data/script_inventory_report.json", si_ok_bad_517)
        if issues_sub_517 or issues_top_517:
            inv_parse_ok_517 = False
            print("quality_audit: selftest inventory branch semantics miss %s" % " | ".join((issues_sub_517 + issues_top_517))[:300])
        inv_parse_ok_517 = (
            inv_parse_ok_517
            and isinstance(si_sub_517["data"]["parse_error"], str)
            and si_sub_517["data"]["ok"] is False and si_sub_517["runbook"]["ok"] is False
            and issues_bad_517 != []
            and any("ok 须与 parse_error" in x for x in issues_bad_517)
        )
        record("closing-semantics-accepts-inventory-parse-error-branches-with-nullable-strings", inv_parse_ok_517)

        # 第518轮追加两条：把 count/page/leveling/skill 四份报告的非默认分支纳入语义校验，
        # 一条用真实 build_report() 输出验证形状规则不误报，一条验证合法非默认分支被接受、非法漂移被拒绝。
        real_shape_ok_518 = True
        mods_518 = {}
        try:
            sys.dont_write_bytecode = True
            for name_518 in ("check_leveling_budget", "audit_skill_plans"):
                spec_518 = _ilu517.spec_from_file_location(
                    "qa_selftest_shape_518_" + name_518,
                    os.path.join(os.path.dirname(os.path.abspath(__file__)), name_518 + ".py"))
                mod_518 = _ilu517.module_from_spec(spec_518)
                spec_518.loader.exec_module(mod_518)
                mods_518[name_518] = mod_518
        except Exception as exc_518:  # noqa: BLE001
            real_shape_ok_518 = False
            print("quality_audit: selftest round518 module load failed (%s)" % type(exc_518).__name__)
        if real_shape_ok_518:
            for name_518, label_518 in (
                ("check_leveling_budget", "data/leveling_budget_report.json"),
                ("audit_skill_plans", "data/skill_plan_audit.json"),
            ):
                built_518 = mods_518[name_518].build_report()
                with open(os.path.join(ROOT, label_518), encoding="utf-8") as f_518:
                    disk_518 = json.load(f_518)
                issues_518 = _closing_report_semantics(label_518, built_518)
                if built_518 != disk_518 or issues_518:
                    real_shape_ok_518 = False
                    print("quality_audit: selftest round518 real report shape miss %s -> %s"
                          % (label_518, " | ".join(issues_518)[:300] or "drift"))
        record("closing-semantics-accepts-real-leveling-and-skill-plan-report-shapes", real_shape_ok_518)

        branch_ok_518 = True
        cc_518 = sem_copy("data/count_claim_report.json")
        cc_518["untagged"] = [{
            "file": "inference", "path": ".inferences[0]", "claim": "820 条定理", "n": 820,
            "scope": "", "owner": "inferences", "actual": 2, "status": "UNTAGGED", "context": "x",
        }]
        cc_518["counts"]["UNTAGGED"] = 1
        cc_518["counts"]["OK"] = 0
        cc_518["counts"]["SNAPSHOT"] = 1
        cc_518["name_claims"] = [{
            "path": ".objectives[2].name", "claim": "当时 820 条定理", "n": 820,
            "owner": "inferences", "actual": 2, "status": "SNAPSHOT",
        }]
        pf_518 = sem_copy("data/page_freshness_report.json")
        pf_518["site_copy"]["site_sha256"] = "c" * 64
        pf_518["site_copy"]["repo_sha256"] = "c" * 64
        lv_518 = sem_copy("data/leveling_budget_report.json")
        lv_518["variants"] = [["dark-willow", "4档技能 2 个", {"a": 4, "b": 4, "c": 3, "d": 2, "e": 1}]]
        lv_518["variant_count"] = 1
        lv_518["errors"] = [["dark-willow", "L3", "加点合计 inc 6 / total 14"]]
        lv_518["error_count"] = 1
        spa_518 = sem_copy("data/skill_plan_audit.json")
        spa_518["legacy_heroes"] = ["beastmaster", "broodmother"]
        spa_518["legacy_convention"] = 2
        spa_518["strict_convention"] = 1
        spa_518["checked"] = 3
        spa_518["counts"]["plans"] = 3
        spa_518["errors"] = [{"hero": "beastmaster", "check": "keys", "detail": "x"}]
        spa_518["warnings"] = [{"hero": "broodmother", "check": "order.why.short", "detail": "y"}]
        accept_518 = []
        for label_518, doc_518 in (
            ("data/count_claim_report.json", cc_518),
            ("data/page_freshness_report.json", pf_518),
            ("data/leveling_budget_report.json", lv_518),
            ("data/skill_plan_audit.json", spa_518),
        ):
            issues_518 = _closing_report_semantics(label_518, doc_518)
            if issues_518:
                branch_ok_518 = False
                accept_518.append("%s: %s" % (label_518, " | ".join(issues_518)))
        reject_518 = []
        cc_bad_518 = sem_copy("data/count_claim_report.json")
        cc_bad_518["untagged"] = [{"file": "x"}]
        reject_518.append(("data/count_claim_report.json", cc_bad_518, "untagged[0] 须含九键"))
        cc_bad2_518 = sem_copy("data/count_claim_report.json")
        cc_bad2_518["name_claims"] = [{"path": "x", "claim": "y", "n": 1, "owner": "z", "actual": 1, "status": "WEIRD"}]
        reject_518.append(("data/count_claim_report.json", cc_bad2_518, "name_claims[0] 须含六键"))
        pf_bad_518 = sem_copy("data/page_freshness_report.json")
        pf_bad_518["site_copy"]["site_sha256"] = "C" * 64
        reject_518.append(("data/page_freshness_report.json", pf_bad_518, "须为 64 位小写十六进制"))
        lv_bad_518 = sem_copy("data/leveling_budget_report.json")
        lv_bad_518["variants"] = [["dark-willow", "4档技能 3 个", {"a": 4, "b": 4, "c": 6}]] 
        reject_518.append(("data/leveling_budget_report.json", lv_bad_518, "描述里的 4 档个数"))
        lv_bad2_518 = sem_copy("data/leveling_budget_report.json")
        lv_bad2_518["errors"] = [["dark-willow", "L2"]]
        reject_518.append(("data/leveling_budget_report.json", lv_bad2_518, "errors[0] 须为 [slug, 阶段, 说明] 三字符串"))
        spa_bad_518 = sem_copy("data/skill_plan_audit.json")
        spa_bad_518["legacy_heroes"] = ["broodmother", "beastmaster"]
        spa_bad_518["legacy_convention"] = 2
        reject_518.append(("data/skill_plan_audit.json", spa_bad_518, "legacy_heroes 须为严格升序"))
        spa_bad2_518 = sem_copy("data/skill_plan_audit.json")
        spa_bad2_518["warnings"] = [{"hero": "a", "check": "b", "detail": 3}]
        reject_518.append(("data/skill_plan_audit.json", spa_bad2_518, "warnings[0] 须含 hero/check/detail 三字符串"))
        for label_518, doc_518, expect_518 in reject_518:
            joined_518 = " ".join(_closing_report_semantics(label_518, doc_518))
            if expect_518 not in joined_518:
                branch_ok_518 = False
                accept_518.append("miss %s -> %s" % (expect_518, joined_518[:160]))
        if accept_518:
            print("quality_audit: selftest round518 branch semantics miss %s" % " / ".join(accept_518)[:400])
        record("closing-semantics-accepts-legal-and-rejects-drifted-non-default-branches", branch_ok_518)

        # 第519轮追加两条：count_claim_report 的键集契约（分源六源顺序、状态三分类顺序、actual 键形状、
        # unresolved 四元组、name_claims 的 .name 后缀）纳入语义校验；一条用真实 build_report() 验证不误报，
        # 一条验证合法报告被接受、七种键集/条目漂移被拒绝。
        _kb_root_519 = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cc_key_ok_519 = True
        try:
            sys.dont_write_bytecode = True
            spec_519 = _ilu517.spec_from_file_location(
                "qa_selftest_count_519", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                      "check_count_claims.py"))
            mod_519 = _ilu517.module_from_spec(spec_519)
            spec_519.loader.exec_module(mod_519)
        except Exception as exc_519:  # noqa: BLE001
            mod_519 = None
            cc_key_ok_519 = False
            print("quality_audit: selftest round519 module load failed (%s)" % type(exc_519).__name__)
        if cc_key_ok_519:
            built_519, _claims_519 = mod_519.build_report()
            with open(os.path.join(_kb_root_519, "data", "count_claim_report.json"), encoding="utf-8") as f_519:
                disk_519 = json.load(f_519)
            issues_519 = _closing_report_semantics("data/count_claim_report.json", built_519)
            cc_key_ok_519 = (
                not issues_519 and built_519 == disk_519
                and tuple(built_519["claims_by_source"]) == _SEM_COUNT_SOURCES
                and tuple(built_519["counts"]) == _SEM_COUNT_STATUSES
                and all(k in built_519["actual"] for k in _SEM_COUNT_ACTUAL_FIXED)
                and all(n["path"].endswith(".name") for n in built_519["name_claims"])
            )
            if not cc_key_ok_519:
                print("quality_audit: selftest round519 count key contract miss %s"
                      % (" | ".join(issues_519)[:300] or "drift"))
        record("closing-semantics-accepts-real-count-claim-report-key-contracts", cc_key_ok_519)

        cc_reject_ok_519 = True
        cc_base_issues_519 = _closing_report_semantics(
            "data/count_claim_report.json", sem_copy("data/count_claim_report.json"))
        if cc_base_issues_519:
            cc_reject_ok_519 = False
            print("quality_audit: selftest round519 legal base rejected %s" % " | ".join(cc_base_issues_519)[:300])

        def _drift_519(mut):
            doc_519 = sem_copy("data/count_claim_report.json")
            mut(doc_519)
            return " ".join(_closing_report_semantics("data/count_claim_report.json", doc_519))

        def _add_source(d):
            d["claims_by_source"]["scripts"] = 0

        def _add_status(d):
            d["counts"]["INFO"] = 0

        def _bogus_actual(d):
            d["actual"]["scripts"] = 0

        def _drop_actual(d):
            d["actual"].pop("rules", None)

        def _short_unresolved(d):
            d["unresolved"] = [["readme", "README.md", "1 条"]]

        def _bad_source(d):
            d["unresolved"] = [["scripts", "data/x.json", "1 条", 1]]

        def _no_suffix(d):
            d["name_claims"] = [{"path": "data/inference.json", "claim": "2 条", "n": 2,
                                 "owner": "inferences", "actual": 2, "status": "OK"}]

        for mutate_519, expect_519 in (
            (_add_source, "claims_by_source 键集与顺序须为 tactics/inference/index/readme/matchups/items"),
            (_add_status, "counts 键集与顺序须为 OK/SNAPSHOT/UNTAGGED"),
            (_bogus_actual, "actual 键须为九个固定键"),
            (_drop_actual, "须包含全部九个固定键"),
            (_short_unresolved, "unresolved[0] 须为 [源名, 路径, 原文, 整数] 四元且源名属六源白名单"),
            (_bad_source, "unresolved[0] 须为 [源名, 路径, 原文, 整数] 四元且源名属六源白名单"),
            (_no_suffix, "name_claims[0] path 须以 .name 结尾"),
        ):
            joined_519 = _drift_519(mutate_519)
            if expect_519 not in joined_519:
                cc_reject_ok_519 = False
                print("quality_audit: selftest round519 miss %s -> %s" % (expect_519, joined_519[:200]))
        record("closing-semantics-rejects-count-claim-key-set-and-entry-drift", cc_reject_ok_519)

        # 第520轮追加两条：page_freshness_report 的 diffs 条目形状（四键顺序、七种 kind、按 kind 的空值配对、
        # value/type 与 length 的类型分野、失败分支只发一条根条目）纳入语义校验；一条用真实 build_report()
        # 与含七种 kind 的夹具验证不误报，一条验证合法报告被接受、七种条目漂移被拒绝。
        pf_ok_520 = True
        if page_mod_517 is None:
            pf_ok_520 = False
        else:
            # 只断言真实输出的「形状」零误报，不比对磁盘报告是否逐键相同：页面在刷新周期里可能短暂陈旧，
            # 那时 build_report() 会如实多报几条 value 差异，把它们当成语义问题会误判（与新鲜度解耦）。
            real_520 = page_mod_517.build_report()
            issues_real_520 = _closing_report_semantics("data/page_freshness_report.json", real_520)
            rich_520 = sem_copy("data/page_freshness_report.json")
            rich_520.update({
                "ok": False, "diff_count": 5, "version": "0.9.248",
                "diffs": [
                    {"path": "meta/version", "kind": "value", "page": "0.9.247", "fresh": "0.9.248"},
                    {"path": "inferences", "kind": "type", "page": "list", "fresh": "dict"},
                    {"path": "rules/x", "kind": "missing-in-page", "page": None, "fresh": "{}"},
                    {"path": "rules/y", "kind": "extra-in-page", "page": "[1]", "fresh": None},
                    {"path": "items", "kind": "length", "page": 112, "fresh": 111},
                ],
            })
            fail_520 = sem_copy("data/page_freshness_report.json")
            fail_520.update({
                "ok": False, "diff_count": 1, "top_keys": 0, "leaf_count": 0,
                "version": None, "page_chars": None,
                "diffs": [{"path": "", "kind": "unparsable-page", "page": "ValueError: x", "fresh": None}],
            })
            miss_520 = sem_copy("data/page_freshness_report.json")
            miss_520.update({
                "ok": False, "diff_count": 1, "top_keys": 0, "leaf_count": 0,
                "version": None, "page_chars": None,
                "diffs": [{"path": "", "kind": "missing-page", "page": None, "fresh": None}],
            })
            issues_rich_520 = _closing_report_semantics("data/page_freshness_report.json", rich_520)
            issues_fail_520 = _closing_report_semantics("data/page_freshness_report.json", fail_520)
            issues_miss_520 = _closing_report_semantics("data/page_freshness_report.json", miss_520)
            pf_ok_520 = (not issues_real_520
                         and not issues_rich_520 and not issues_fail_520 and not issues_miss_520)
            if not pf_ok_520:
                print("quality_audit: selftest round520 page diff contract miss %s"
                      % (" | ".join(issues_real_520 + issues_rich_520 + issues_fail_520
                                    + issues_miss_520)[:300] or "real report rejected"))
        record("closing-semantics-accepts-real-page-freshness-diff-contracts", pf_ok_520)

        pf_reject_ok_520 = True
        pf_base_issues_520 = _closing_report_semantics(
            "data/page_freshness_report.json", sem_copy("data/page_freshness_report.json"))
        if pf_base_issues_520:
            pf_reject_ok_520 = False
            print("quality_audit: selftest round520 legal base rejected %s"
                  % " | ".join(pf_base_issues_520)[:300])

        def _pf_drift_520(diff_entry, expect_kind):
            doc_520 = sem_copy("data/page_freshness_report.json")
            doc_520.update({"ok": False, "diff_count": 1, "diffs": [diff_entry],
                            "version": expect_kind if expect_kind != "missing-page" else None})
            return " ".join(_closing_report_semantics("data/page_freshness_report.json", doc_520))

        for entry_520, expect_520 in (
            ({"path": "a", "kind": "value", "page": "x", "fresh": "y", "extra": 1},
             "键集与顺序须为 path/kind/page/fresh"),
            ({"path": "a", "kind": "bogus", "page": "x", "fresh": "y"},
             "须属 value/type/missing-in-page/extra-in-page/length/missing-page/unparsable-page"),
            ({"path": "a", "kind": "missing-in-page", "page": "x", "fresh": "y"},
             "missing-in-page 条目 page 须为 null 且 fresh 为非空字符串"),
            ({"path": "a", "kind": "extra-in-page", "page": "x", "fresh": "y"},
             "extra-in-page 条目 fresh 须为 null 且 page 为非空字符串"),
            ({"path": "a", "kind": "length", "page": "x", "fresh": 2},
             "length 条目 page 与 fresh 须为非负整数"),
            ({"path": "", "kind": "value", "page": "x", "fresh": "y"},
             "diffs[0].path 须为非空字符串"),
            ({"path": "a", "kind": "missing-page", "page": None, "fresh": None},
             "missing-page/unparsable-page 条目 path 须为空串"),
        ):
            joined_520 = _pf_drift_520(entry_520, entry_520["kind"])
            if expect_520 not in joined_520:
                pf_reject_ok_520 = False
                print("quality_audit: selftest round520 miss %s -> %s" % (expect_520, joined_520[:200]))
        record("closing-semantics-rejects-page-freshness-diff-entry-drift", pf_reject_ok_520)

        # 第521轮追加两条：count_claim_report 的 name_claims 跨字段契约（path 形状、owner 属于 actual 映射、
        # actual 对齐 actual[owner] 且仅自指判定类清单带「判定类」可少 1、status 与 n/actual 比较一致、
        # claim 原文出现等于 n 的整数）纳入语义校验；一条用真实 build_report() 加含自指判定类/快照/固定清单
        # 条目的夹具验证不误报，一条验证合法夹具被接受、八种跨字段漂移被拒绝。
        cc_nc_ok_521 = True
        if mod_519 is None:
            cc_nc_ok_521 = False
            print("quality_audit: selftest round521 count module unavailable")
        else:
            built_521, _claims_521 = mod_519.build_report()
            issues_built_521 = _closing_report_semantics("data/count_claim_report.json", built_521)
            rich_521 = sem_copy("data/count_claim_report.json")
            rich_521["actual"].update({
                "teamfight.checks": 14, "teamfight.principles": 5, "support_vision.checks": 16,
            })
            rich_521["claim_count"] = 4
            rich_521["counts"] = {"OK": 3, "SNAPSHOT": 1, "UNTAGGED": 0}
            rich_521["claims_by_source"]["inference"] = 4
            rich_521["name_claims"] = [
                {"path": ".teamfight.checks[13].name", "claim": "5 条 principles", "n": 5,
                 "owner": "teamfight.principles", "actual": 5, "status": "OK"},
                {"path": ".teamfight.checks[13].name", "claim": "13 条判定类 checks", "n": 13,
                 "owner": "teamfight.checks", "actual": 13, "status": "OK"},
                {"path": ".objectives[2].name", "claim": "当时 830 条定理", "n": 830,
                 "owner": "inferences", "actual": 2, "status": "SNAPSHOT"},
                {"path": ".objectives[0].name", "claim": "1 条数据缺口", "n": 1,
                 "owner": "data_gaps", "actual": 1, "status": "OK"},
            ]
            issues_rich_521 = _closing_report_semantics("data/count_claim_report.json", rich_521)
            cc_nc_ok_521 = (not issues_built_521 and not issues_rich_521
                            and len(built_521["name_claims"]) > 0
                            and all(nc["owner"] in built_521["actual"] for nc in built_521["name_claims"]))
            if not cc_nc_ok_521:
                print("quality_audit: selftest round521 name claims contract miss %s"
                      % (" | ".join(issues_built_521 + issues_rich_521)[:300] or "real name_claims rejected"))
        record("closing-semantics-accepts-real-and-rich-name-claims-cross-field-fixtures", cc_nc_ok_521)

        cc_nc_reject_ok_521 = True
        rich_base_issues_521 = _closing_report_semantics(
            "data/count_claim_report.json", sem_copy("data/count_claim_report.json"))
        if rich_base_issues_521:
            cc_nc_reject_ok_521 = False
            print("quality_audit: selftest round521 legal base rejected %s"
                  % " | ".join(rich_base_issues_521)[:300])

        def _nc_drift_521(entry, actual_patch=None):
            doc_521 = sem_copy("data/count_claim_report.json")
            doc_521["actual"].update({"teamfight.checks": 14, "teamfight.principles": 5,
                                      "support_vision.checks": 16})
            if actual_patch:
                doc_521["actual"].update(actual_patch)
            doc_521["name_claims"] = [entry]
            return " ".join(_closing_report_semantics("data/count_claim_report.json", doc_521))

        for entry_521, patch_521, expect_521 in (
            ({"path": ".objectives[0].name", "claim": "5 条 principles", "n": 5,
              "owner": "ghost.checks", "actual": 5, "status": "OK"},
             None, "name_claims[0].owner 须为 actual 映射里已有的清单名"),
            ({"path": ".teamfight.checks[13].name", "claim": "5 条 principles", "n": 5,
              "owner": "teamfight.principles", "actual": 3, "status": "OK"},
             None, "name_claims[0].actual 须等于 actual[owner]"),
            ({"path": ".teamfight.checks[13].name", "claim": "4 条 principles", "n": 4,
              "owner": "teamfight.principles", "actual": 4, "status": "OK"},
             None, "name_claims[0].actual 须等于 actual[owner]"),
            ({"path": ".teamfight.checks[13].name", "claim": "13 条 checks", "n": 13,
              "owner": "teamfight.checks", "actual": 13, "status": "OK"},
             None, "name_claims[0].actual 须等于 actual[owner]"),
            ({"path": ".teamfight.checks[13].name", "claim": "6 条 principles", "n": 6,
              "owner": "teamfight.principles", "actual": 5, "status": "OK"},
             None, "name_claims[0].status OK 当且仅当 n 等于 actual"),
            ({"path": ".teamfight.checks[13].name", "claim": "5 条 principles", "n": 5,
              "owner": "teamfight.principles", "actual": 5, "status": "SNAPSHOT"},
             None, "name_claims[0].status OK 当且仅当 n 等于 actual"),
            ({"path": ".teamfight.checks[13].name", "claim": "若干条 principles", "n": 5,
              "owner": "teamfight.principles", "actual": 5, "status": "OK"},
             None, "name_claims[0].n claim 原文须出现等于 n 的整数"),
            ({"path": ".teamfight.checks13.name", "claim": "5 条 principles", "n": 5,
              "owner": "teamfight.principles", "actual": 5, "status": "OK"},
             None, "name_claims[0].path 须形如"),
        ):
            joined_521 = _nc_drift_521(entry_521, patch_521)
            if expect_521 not in joined_521:
                cc_nc_reject_ok_521 = False
                print("quality_audit: selftest round521 miss %s -> %s" % (expect_521, joined_521[:200]))
        record("closing-semantics-rejects-name-claims-cross-field-drift", cc_nc_reject_ok_521)

        # 第522轮追加两条：脚本清单报告 annotations.prefix_unknown / prefix_scope_invalid 与
        # runbook.role_mismatch 三个诊断清单实际是对象数组（生成器按对象追加，告警打印也按对象取键），
        # 此前误登记为 str_list 被空数组掩盖；本轮改回 dict_list 并补条目形状、prefix_counts 键序白名单、
        # runbook.ghost 对顶层 actual、counts 37 键键序；一条用真实 build_report() 加富夹具验证不误报，
        # 一条验证合法富夹具被接受、六种关系漂移与旧 str_list 写法被拒绝。
        inv_diag_ok_522 = True
        mod_522 = None
        try:
            sys.dont_write_bytecode = True
            spec_522 = _ilu517.spec_from_file_location(
                "qa_selftest_inv_522",
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_script_inventory.py"))
            mod_522 = _ilu517.module_from_spec(spec_522)
            spec_522.loader.exec_module(mod_522)
        except Exception as exc_522:  # noqa: BLE001
            mod_522 = None
            inv_diag_ok_522 = False
            print("quality_audit: selftest round522 inventory module load failed (%s)" % type(exc_522).__name__)

        def _rich_inv_522():
            doc_522 = sem_copy("data/script_inventory_report.json")
            doc_522["annotations"].update({
                "entries": 3, "commented": 3, "uncommented": [], "prefixed": 2,
                "prefix_missing": [],
                "prefix_unknown": [{"file": "docs/build.py", "prefix": "乱写"}],
                "prefix_scope_invalid": [{"file": "schema/x.py", "prefix": "数据", "scope": "schema"}],
                "prefix_counts": {"审计": 1, "数据": 1},
                "generated": 0, "generated_named": 0, "generated_missing_script": [],
                "ok": False,
            })
            doc_522["runbook"].update({
                "expected": ["quality_audit.py"],
                "mentioned": ["quality_audit.py", "legacy.py"],
                "prose_mentioned": ["legacy.py", "quality_audit.py"],
                "prose_only": [],
                "all_mentioned": ["quality_audit.py", "legacy.py"],
                "missing": [], "ghost": ["legacy.py"],
                "role_mismatch": [{"file": "quality_audit.py", "role": None}],
                "ok": False,
            })
            doc_522["counts"].update({
                "annotations_entries": 3, "annotations_prefixed": 2,
                "annotations_prefix_unknown": 1, "annotations_prefix_scope_invalid": 1,
                "runbook_mentioned": 2, "runbook_ghost": 1, "runbook_role_mismatch": 1,
            })
            doc_522["ok"] = False
            return doc_522

        if inv_diag_ok_522 and mod_522 is not None:
            built_522 = mod_522.build_report()
            issues_built_522 = _closing_report_semantics("data/script_inventory_report.json", built_522)
            issues_rich_522 = _closing_report_semantics("data/script_inventory_report.json", _rich_inv_522())
            inv_diag_ok_522 = (not issues_built_522 and not issues_rich_522
                               and built_522["annotations"]["prefix_unknown"] == []
                               and tuple(built_522["counts"]) == _SEM_INVENTORY_COUNT_KEYS)
            if not inv_diag_ok_522:
                print("quality_audit: selftest round522 inventory diagnostics miss %s"
                      % (" | ".join(issues_built_522 + issues_rich_522)[:300] or "real inventory mismatch"))
        record("closing-semantics-accepts-real-and-rich-inventory-diagnostic-fixtures", inv_diag_ok_522)

        inv_reject_ok_522 = True
        rich_base_issues_522 = _closing_report_semantics(
            "data/script_inventory_report.json", _rich_inv_522())
        if rich_base_issues_522:
            inv_reject_ok_522 = False
            print("quality_audit: selftest round522 legal rich inventory rejected %s"
                  % " | ".join(rich_base_issues_522)[:300])

        def _inv_drift_522(mut):
            doc_522 = _rich_inv_522()
            mut(doc_522)
            return " ".join(_closing_report_semantics("data/script_inventory_report.json", doc_522))

        def _swap_counts_522(d):
            items = list(d["counts"].items())
            items[0], items[1] = items[1], items[0]
            d["counts"] = dict(items)

        for mut_522, expect_522 in (
            (lambda d: d["annotations"].__setitem__("prefix_unknown", [{"file": "docs/build.py"}]),
             "annotations.prefix_unknown[0] 须恰含 file/prefix 两字符串键且按此顺序"),
            (lambda d: d["annotations"].__setitem__(
                "prefix_scope_invalid", [{"file": "schema/x.py", "prefix": "数据", "scope": 1}]),
             "annotations.prefix_scope_invalid[0] 须恰含 file/prefix/scope 三键"),
            (lambda d: d["runbook"].__setitem__("role_mismatch", [{"file": "quality_audit.py"}]),
             "runbook.role_mismatch[0] 须恰含 file/role 两键且 file 为字符串、role 为字符串或 null"),
            (lambda d: d["annotations"].__setitem__("prefix_counts", {"说明": 1, "审计": 1}),
             "annotations.prefix_counts 键须按字典序严格升序"),
            (lambda d: d["annotations"].__setitem__("prefix_counts", {"神谕": 2}),
             "annotations.prefix_counts 键须属职责前缀词表（未知前缀：神谕）"),
            (lambda d: d["runbook"].__setitem__("ghost", ["other.py"]),
             "runbook.ghost 须等于 all_mentioned 中不在顶层 actual 的项"),
            (_swap_counts_522, "counts 键集与顺序须恰为固定 37 键"),
            (lambda d: d["annotations"].__setitem__("prefix_unknown", ["x.py"]),
             "annotations.prefix_unknown 须为对象数组"),
        ):
            joined_522 = _inv_drift_522(mut_522)
            if expect_522 not in joined_522:
                inv_reject_ok_522 = False
                print("quality_audit: selftest round522 miss %s -> %s" % (expect_522, joined_522[:200]))
        record("closing-semantics-rejects-inventory-diagnostic-drift", inv_reject_ok_522)

        # 第523轮追加两条：skill_plan_audit 报告与 audit_skill_plans.build_report() 的键序/非空/白名单契约
        # （顶层八键键序、errors/warnings 条目 hero→check→detail 键序且均非空、check 属 21 项白名单、
        # data_gaps 恰含 hero/skill 两非空键、hero 非降序且组合不重复、counts 键序 heroes→plans）；
        # 一条用真实 build_report() 加富夹具验证不误报，一条验证合法夹具被接受、八种契约漂移被拒绝。
        spa_ok_523 = True
        mod_523 = None
        try:
            sys.dont_write_bytecode = True
            spec_523 = _ilu517.spec_from_file_location(
                "qa_selftest_spa_523",
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit_skill_plans.py"))
            mod_523 = _ilu517.module_from_spec(spec_523)
            spec_523.loader.exec_module(mod_523)
        except Exception as exc_523:  # noqa: BLE001
            mod_523 = None
            spa_ok_523 = False
            print("quality_audit: selftest round523 skill plan module load failed (%s)" % type(exc_523).__name__)

        def _rich_spa_523():
            doc_523 = sem_copy("data/skill_plan_audit.json")
            doc_523.update({
                "checked": 5, "strict_convention": 3, "legacy_convention": 2,
                "legacy_heroes": ["broodmother", "clinkz"],
                "data_gaps": [
                    {"hero": "beastmaster", "skill": "beastmaster_inner_beast"},
                    {"hero": "beastmaster", "skill": "beastmaster_axes"},
                    {"hero": "dragon-knight", "skill": "dragon_knight_dragon_blood"},
                ],
                "errors": [{"hero": "beastmaster", "check": "keys", "detail": "bad"}],
                "warnings": [{"hero": "broodmother", "check": "order.why.short", "detail": "short"}],
                "counts": {"heroes": 7, "plans": 5},
            })
            return doc_523

        if spa_ok_523 and mod_523 is not None:
            built_523 = mod_523.build_report()
            issues_built_523 = _closing_report_semantics("data/skill_plan_audit.json", built_523)
            issues_rich_523 = _closing_report_semantics("data/skill_plan_audit.json", _rich_spa_523())
            spa_ok_523 = (not issues_built_523 and not issues_rich_523
                          and tuple(built_523) == _SEM_SKILL_TOP_KEYS
                          and tuple(built_523["counts"]) == _SEM_SKILL_COUNT_KEYS
                          and all(list(g) == ["hero", "skill"] for g in built_523["data_gaps"]))
            if not spa_ok_523:
                print("quality_audit: selftest round523 skill plan contract miss %s"
                      % (" | ".join(issues_built_523 + issues_rich_523)[:300] or "real skill plan mismatch"))
        record("closing-semantics-accepts-real-and-rich-skill-plan-fixtures", spa_ok_523)

        spa_reject_ok_523 = True
        rich_base_issues_523 = _closing_report_semantics(
            "data/skill_plan_audit.json", _rich_spa_523())
        if rich_base_issues_523:
            spa_reject_ok_523 = False
            print("quality_audit: selftest round523 legal rich skill plan rejected %s"
                  % " | ".join(rich_base_issues_523)[:300])

        def _spa_drift_523(mut):
            doc_523 = _rich_spa_523()
            mut(doc_523)
            return " ".join(_closing_report_semantics("data/skill_plan_audit.json", doc_523))

        def _swap_top_523(d):
            items = list(d.items())
            items[0], items[1] = items[1], items[0]
            d.clear()
            d.update(items)

        for mut_523, expect_523 in (
            (_swap_top_523, "顶层键集与顺序须恰为 checked/strict_convention/legacy_convention/legacy_heroes/data_gaps/errors/warnings/counts"),
            (lambda d: d.__setitem__("errors", [{"check": "keys", "hero": "beastmaster", "detail": "bad"}]),
             "errors[0] 键集与顺序须恰为 hero/check/detail"),
            (lambda d: d.__setitem__("warnings", [{"hero": "broodmother", "check": "bogus", "detail": "short"}]),
             "warnings[0].check 须属生成器检查项白名单（未知检查项：bogus）"),
            (lambda d: d.__setitem__("errors", [{"hero": "beastmaster", "check": "keys", "detail": ""}]),
             "errors[0] hero/check/detail 须均为非空字符串"),
            (lambda d: d["data_gaps"][0].__setitem__("extra", 1),
             "data_gaps[0] 须恰含 hero/skill 两字符串键且按此顺序"),
            (lambda d: d.__setitem__("data_gaps", [{"hero": "dragon-knight", "skill": "x"}, {"hero": "beastmaster", "skill": "y"}]),
             "data_gaps hero 须非降序"),
            (lambda d: d.__setitem__("data_gaps", [{"hero": "beastmaster", "skill": "x"}, {"hero": "beastmaster", "skill": "x"}]),
             "data_gaps hero/skill 组合不得重复"),
            (lambda d: d.__setitem__("counts", {"plans": 5, "heroes": 7}),
             "counts 键集与顺序须恰为 heroes/plans"),
        ):
            joined_523 = _spa_drift_523(mut_523)
            if expect_523 not in joined_523:
                spa_reject_ok_523 = False
                print("quality_audit: selftest round523 miss %s -> %s" % (expect_523, joined_523[:200]))
        record("closing-semantics-rejects-skill-plan-contract-drift", spa_reject_ok_523)

        # 第524轮追加两条：leveling_budget_report 与 check_leveling_budget.build_report() 的键序/非空/排序/阶段契约
        # （顶层五键键序、errors 三元均非空且 hero 非降序、同一 hero 阶段全同且多条仅可为 L3、variants slug 严格升序
        # 且不重复、variant 字符串字段非空）；一条用真实 build_report() 加富夹具验证不误报，一条验证八种漂移被拒。
        lvl_ok_524 = True
        mod_524 = None
        try:
            sys.dont_write_bytecode = True
            spec_524 = _ilu517.spec_from_file_location(
                "qa_selftest_clb_524",
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "check_leveling_budget.py"))
            mod_524 = _ilu517.module_from_spec(spec_524)
            spec_524.loader.exec_module(mod_524)
        except Exception as exc_524:  # noqa: BLE001
            mod_524 = None
            lvl_ok_524 = False
            print("quality_audit: selftest round524 leveling module load failed (%s)" % type(exc_524).__name__)

        def _rich_lvl_524():
            doc_524 = sem_copy("data/leveling_budget_report.json")
            doc_524.update({
                "checked_strict": 3, "error_count": 3,
                "errors": [["beastmaster", "L1", "等级覆盖 [9]"],
                           ["clinkz", "L3", "越档 x"], ["clinkz", "L3", "越档 y"]],
                "variant_count": 2,
                "variants": [
                    ["broodmother", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}],
                    ["dark-willow", "4档技能 2 个", {"a": 4, "b": 4, "c": 3, "d": 2, "e": 1}],
                ],
            })
            return doc_524

        if lvl_ok_524 and mod_524 is not None:
            built_524 = mod_524.build_report()
            issues_built_524 = _closing_report_semantics("data/leveling_budget_report.json", built_524)
            issues_rich_524 = _closing_report_semantics("data/leveling_budget_report.json", _rich_lvl_524())
            vslugs_524 = [it[0] for it in built_524["variants"]]
            lvl_ok_524 = (not issues_built_524 and not issues_rich_524
                          and tuple(built_524) == _SEM_LEVELING_TOP_KEYS
                          and all(vslugs_524[i] < vslugs_524[i + 1] for i in range(len(vslugs_524) - 1)))
            if not lvl_ok_524:
                print("quality_audit: selftest round524 leveling contract miss %s"
                      % (" | ".join(issues_built_524 + issues_rich_524)[:300] or "real leveling mismatch"))
        record("closing-semantics-accepts-real-and-rich-leveling-fixtures", lvl_ok_524)

        lvl_reject_ok_524 = True
        rich_base_issues_524 = _closing_report_semantics(
            "data/leveling_budget_report.json", _rich_lvl_524())
        if rich_base_issues_524:
            lvl_reject_ok_524 = False
            print("quality_audit: selftest round524 legal rich leveling rejected %s"
                  % " | ".join(rich_base_issues_524)[:300])

        def _lvl_drift_524(mut):
            doc_524 = _rich_lvl_524()
            mut(doc_524)
            return " ".join(_closing_report_semantics("data/leveling_budget_report.json", doc_524))

        def _swap_lvl_top_524(d):
            items = list(d.items())
            items[0], items[1] = items[1], items[0]
            d.clear()
            d.update(items)

        for mut_524, expect_524 in (
            (_swap_lvl_top_524, "顶层键集与顺序须恰为 checked_strict/error_count/errors/variant_count/variants"),
            (lambda d: d.update({"error_count": 1, "errors": [["beastmaster", "L1", " "]]}),
             "errors[0] 的 slug/阶段/说明 须均为非空字符串"),
            (lambda d: d.update({"error_count": 2, "errors": [["clinkz", "L1", "x"], ["beastmaster", "L1", "y"]]}),
             "errors 的 hero 须非降序"),
            (lambda d: d.update({"error_count": 2, "errors": [["beastmaster", "L1", "x"], ["beastmaster", "L3", "y"]]}),
             "同一 hero 的阶段须全同且多条时仅可为 L3"),
            (lambda d: d.update({"error_count": 2, "errors": [["beastmaster", "L1", "x"], ["beastmaster", "L1", "y"]]}),
             "同一 hero 的阶段须全同且多条时仅可为 L3"),
            (lambda d: d.update({"variants": [["dark-willow", "4档技能 2 个", {"a": 4, "b": 4, "c": 3, "d": 2, "e": 1}], ["broodmother", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}]]}),
             "variants 的 slug 须为严格升序且不重复的字符串序列"),
            (lambda d: d.update({"variants": [["broodmother", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}], ["broodmother", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, "e": 2}]]}),
             "variants 的 slug 须为严格升序且不重复的字符串序列"),
            (lambda d: d.update({"variants": [["broodmother", "4档技能 1 个", {"a": 4, "b": 3, "c": 3, "d": 2, " ": 1}], ["dark-willow", "4档技能 2 个", {"a": 4, "b": 4, "c": 3, "d": 2, "e": 1}]]}),
             "variants[0] 的 slug/desc 须为非空字符串且档位表键须为非空字符串"),
        ):
            joined_524 = _lvl_drift_524(mut_524)
            if expect_524 not in joined_524:
                lvl_reject_ok_524 = False
                print("quality_audit: selftest round524 miss %s -> %s" % (expect_524, joined_524[:200]))
        record("closing-semantics-rejects-leveling-contract-drift", lvl_reject_ok_524)

        # 第525轮追加两条：count_claim_report 与 page_freshness_report 的顶层/容器键序契约
        # （计数顶层十键、actual 九板块键后接九固定键、untagged 九键、name_claims 六键；页面顶层十键可接 page_chars、
        # site_copy 按 present 分五/十键且仓库缺失八键、extras_detail 固定八键）；一条用两支真实 build_report()
        # 加含条目与双分类 extras 的富夹具验证不误报，一条验证合法夹具接受加七种键序漂移被拒。
        cc_pg_ok_525 = True
        if mod_519 is None or page_mod_517 is None:
            cc_pg_ok_525 = False
            print("quality_audit: selftest round525 module unavailable")
        else:
            built_cc_525, _claims_525 = mod_519.build_report()
            built_pf_525 = page_mod_517.build_report()
            issues_built_cc_525 = _closing_report_semantics("data/count_claim_report.json", built_cc_525)
            issues_built_pf_525 = _closing_report_semantics("data/page_freshness_report.json", built_pf_525)
            rich_cc_525 = sem_copy("data/count_claim_report.json")
            rich_cc_525["untagged"] = [{
                "file": "inference", "path": ".inferences[0]", "claim": "820 条定理", "n": 820,
                "scope": "", "owner": "inferences", "actual": 2, "status": "UNTAGGED", "context": "x",
            }]
            rich_cc_525["counts"]["UNTAGGED"] = 1
            rich_cc_525["counts"]["OK"] = 1
            rich_cc_525["name_claims"] = [{
                "path": ".inferences[0].name", "claim": "2 条定理", "n": 2,
                "owner": "inferences", "actual": 2, "status": "OK",
            }]
            rich_pf_525 = sem_copy("data/page_freshness_report.json")
            rich_pf_525["site_copy"]["extras"] = ["b.bin", "build.py"]
            rich_pf_525["site_copy"]["extras_detail"] = [orphan_b_517, shadow_ok_517]
            issues_rich_cc_525 = _closing_report_semantics("data/count_claim_report.json", rich_cc_525)
            issues_rich_pf_525 = _closing_report_semantics("data/page_freshness_report.json", rich_pf_525)
            cc_pg_ok_525 = (
                not issues_built_cc_525 and not issues_built_pf_525
                and not issues_rich_cc_525 and not issues_rich_pf_525
                and tuple(built_cc_525) == _SEM_COUNT_TOP_KEYS
                and tuple(built_cc_525["actual"]) == _SEM_COUNT_ACTUAL_KEYS
                and tuple(built_pf_525) == _SEM_PAGE_TOP_BASE_KEYS + ("page_chars",)
                and tuple(built_pf_525["site_copy"]) == _SEM_PAGE_SITE_FULL_KEYS
                and all(tuple(it) == _SEM_PAGE_EXTRA_KEYS
                        for it in built_pf_525["site_copy"]["extras_detail"])
            )
            if not cc_pg_ok_525:
                print("quality_audit: selftest round525 key order contract miss %s"
                      % (" | ".join(issues_built_cc_525 + issues_built_pf_525
                                    + issues_rich_cc_525 + issues_rich_pf_525)[:300] or "real key order mismatch"))
        record("closing-semantics-accepts-real-and-rich-count-and-page-key-order-fixtures", cc_pg_ok_525)

        cc_pg_reject_ok_525 = True
        if mod_519 is None or page_mod_517 is None:
            cc_pg_reject_ok_525 = False
        else:
            # 复用上面的富夹具；重造一次以免被前一条的断言污染。
            rich_cc_base_525 = sem_copy("data/count_claim_report.json")
            rich_cc_base_525["untagged"] = [{
                "file": "inference", "path": ".inferences[0]", "claim": "820 条定理", "n": 820,
                "scope": "", "owner": "inferences", "actual": 2, "status": "UNTAGGED", "context": "x",
            }]
            rich_cc_base_525["counts"]["UNTAGGED"] = 1
            rich_cc_base_525["counts"]["OK"] = 1
            rich_cc_base_525["name_claims"] = [{
                "path": ".inferences[0].name", "claim": "2 条定理", "n": 2,
                "owner": "inferences", "actual": 2, "status": "OK",
            }]
            rich_pf_base_525 = sem_copy("data/page_freshness_report.json")
            rich_pf_base_525["site_copy"]["extras"] = ["b.bin", "build.py"]
            rich_pf_base_525["site_copy"]["extras_detail"] = [orphan_b_517, shadow_ok_517]
            for label_525, base_525 in (
                ("data/count_claim_report.json", rich_cc_base_525),
                ("data/page_freshness_report.json", rich_pf_base_525),
            ):
                base_issues_525 = _closing_report_semantics(label_525, base_525)
                if base_issues_525:
                    cc_pg_reject_ok_525 = False
                    print("quality_audit: selftest round525 legal rich rejected %s -> %s"
                          % (label_525, " | ".join(base_issues_525)[:200]))

            def _swap_top_525(d):
                items = list(d.items())
                items[0], items[1] = items[1], items[0]
                d.clear()
                d.update(items)

            def _swap_actual_525(d):
                items = list(d["actual"].items())
                items[0], items[1] = items[1], items[0]
                d["actual"] = dict(items)

            def _swap_untagged_525(d):
                items = list(d["untagged"][0].items())
                items[0], items[1] = items[1], items[0]
                d["untagged"][0] = dict(items)

            def _swap_name_claims_525(d):
                items = list(d["name_claims"][0].items())
                items[0], items[1] = items[1], items[0]
                d["name_claims"][0] = dict(items)

            def _swap_site_copy_525(d):
                items = list(d["site_copy"].items())
                items[-1], items[-2] = items[-2], items[-1]
                d["site_copy"] = dict(items)

            def _swap_extra_item_525(d):
                d["site_copy"]["extras_detail"][0] = dict(reversed(list(d["site_copy"]["extras_detail"][0].items())))

            for label_525, mut_525, expect_525 in (
                ("data/count_claim_report.json", _swap_top_525,
                 "顶层键集与顺序须恰为 actual/claim_count/skipped_quoted/skipped_delta/skipped_op/claims_by_source/counts/untagged/unresolved/name_claims"),
                ("data/count_claim_report.json", _swap_actual_525,
                 "键集与顺序须恰为九项板块键"),
                ("data/count_claim_report.json", _swap_untagged_525,
                 "untagged[0] 键集与顺序须恰为 file/path/claim/n/scope/owner/actual/status/context"),
                ("data/count_claim_report.json", _swap_name_claims_525,
                 "name_claims[0] 键集与顺序须恰为 path/claim/n/owner/actual/status"),
                ("data/page_freshness_report.json", _swap_top_525,
                 "顶层键集与顺序须恰为 generated_by/page/ok/diff_count/top_keys/leaf_count/ignored/diffs/version/site_copy"),
                ("data/page_freshness_report.json", _swap_site_copy_525,
                 "present 为真时键集与顺序须恰为 path/dir/present/extras/extras_detail/site_sha256/site_bytes/repo_sha256/repo_bytes/same"),
                ("data/page_freshness_report.json", _swap_extra_item_525,
                 "键集与顺序须恰为 name/bytes/sha256/kind/docs_path/docs_bytes/docs_sha256/same_as_docs"),
            ):
                doc_525 = sem_copy(label_525)
                if label_525 == "data/count_claim_report.json":
                    doc_525 = json.loads(json.dumps(rich_cc_base_525))
                else:
                    doc_525 = json.loads(json.dumps(rich_pf_base_525))
                mut_525(doc_525)
                joined_525 = " ".join(_closing_report_semantics(label_525, doc_525))
                if expect_525 not in joined_525:
                    cc_pg_reject_ok_525 = False
                    print("quality_audit: selftest round525 miss %s -> %s" % (expect_525, joined_525[:200]))
        record("closing-semantics-rejects-count-and-page-key-order-drift", cc_pg_reject_ok_525)

        # 第526轮追加两条：script_inventory_report 的顶层/五个分区/annotations/runbook 键序与 runbook.expected 排序、
        # role_mismatch 职责白名单契约；一条用真实 build_report() 加含非手册职责 role_mismatch 的富夹具验证不误报，
        # 一条验证合法夹具接受加七种契约漂移被拒。
        inv_ko_ok_526 = mod_522 is not None
        if not inv_ko_ok_526:
            print("quality_audit: selftest round526 inventory module unavailable")

        def _rich_inv_526():
            doc_526 = _rich_inv_522()
            doc_526["runbook"]["role_mismatch"] = [{"file": "quality_audit.py", "role": "说明"}]
            return doc_526

        if inv_ko_ok_526:
            built_526 = mod_522.build_report()
            early_anno_526 = mod_522._annotations("")
            issues_built_526 = _closing_report_semantics("data/script_inventory_report.json", built_526)
            issues_rich_526 = _closing_report_semantics("data/script_inventory_report.json", _rich_inv_526())
            inv_ko_ok_526 = (
                not issues_built_526 and not issues_rich_526
                and tuple(built_526) == _SEM_INVENTORY_TOP_KEYS
                and all(tuple(built_526[p]) == _SEM_INVENTORY_PART_KEYS
                        for p in ("data", "docs", "schema", "top", "top_dirs"))
                and tuple(built_526["annotations"]) == _SEM_INVENTORY_ANNO_KEYS
                and tuple(early_anno_526) == _SEM_INVENTORY_ANNO_KEYS
                and tuple(built_526["runbook"]) == _SEM_INVENTORY_RUNBOOK_KEYS
                and all(it.get("role") not in _SEM_INVENTORY_RUNBOOK_ROLES
                        for it in built_526["runbook"]["role_mismatch"])
            )
            if not inv_ko_ok_526:
                print("quality_audit: selftest round526 inventory key order miss %s"
                      % (" | ".join(issues_built_526 + issues_rich_526)[:300] or "real inventory mismatch"))
        record("closing-semantics-accepts-real-and-rich-inventory-key-order-fixtures", inv_ko_ok_526)

        inv_ko_reject_ok_526 = True
        if mod_522 is None:
            inv_ko_reject_ok_526 = False
        else:
            rich_base_issues_526 = _closing_report_semantics(
                "data/script_inventory_report.json", _rich_inv_526())
            if rich_base_issues_526:
                inv_ko_reject_ok_526 = False
                print("quality_audit: selftest round526 legal rich rejected %s"
                      % " | ".join(rich_base_issues_526)[:200])

            def _inv_drift_526(mut):
                doc_526 = _rich_inv_526()
                mut(doc_526)
                return " ".join(_closing_report_semantics("data/script_inventory_report.json", doc_526))

            def _swap_top_526(d):
                items = list(d.items())
                items[0], items[1] = items[1], items[0]
                d.clear()
                d.update(items)

            def _swap_part_526(d):
                items = list(d["data"].items())
                items[0], items[1] = items[1], items[0]
                d["data"] = dict(items)

            def _swap_anno_526(d):
                items = list(d["annotations"].items())
                items[0], items[1] = items[1], items[0]
                d["annotations"] = dict(items)

            def _swap_rb_526(d):
                items = list(d["runbook"].items())
                items[0], items[1] = items[1], items[0]
                d["runbook"] = dict(items)

            for mut_526, expect_526 in (
                (_swap_top_526,
                 "顶层键集与顺序须恰为固定十七键"),
                (_swap_part_526,
                 "data 键集与顺序须恰为 section/parse_error/documented/actual/undocumented/ghost/ok"),
                (_swap_anno_526,
                 "annotations 键集与顺序须恰为 section/parse_error/entries/commented/uncommented/prefixed/prefix_missing/prefix_unknown/prefix_scope_invalid/prefix_counts/generated/generated_named/generated_missing_script/ok"),
                (_swap_rb_526,
                 "runbook 键集与顺序须恰为 section/parse_error/expected/mentioned/prose_mentioned/prose_only/all_mentioned/missing/ghost/role_mismatch/ok"),
                (lambda d: d.__setitem__("readme", "OTHER.md"),
                 "generated_by/readme/section 须为固定报告身份常量"),
                (lambda d: d["runbook"].__setitem__("expected", ["z.py", "a.py"]),
                 "runbook.expected 须按字典序严格升序且不重复"),
                (lambda d: d["runbook"].__setitem__(
                    "role_mismatch", [{"file": "quality_audit.py", "role": "审计"}]),
                 "role 须为 null 或不属于运行手册三类职责（审计/软检查/收尾同步）"),
            ):
                joined_526 = _inv_drift_526(mut_526)
                if expect_526 not in joined_526:
                    inv_ko_reject_ok_526 = False
                    print("quality_audit: selftest round526 miss %s -> %s"
                          % (expect_526, joined_526[:200]))
        record("closing-semantics-rejects-inventory-key-order-drift", inv_ko_reject_ok_526)

        # 第527轮追加两条：script_inventory_report 的 annotations 异常清单与 runbook 诊断清单跨字段语义
        # （四类异常文件去重互斥、prefix_unknown 前缀出词表与 prefix_counts、scope_invalid 前缀在
        # prefix_counts 中覆盖且不在该 scope 允许集合、scope 为 null 或五作用域、prefix_counts 正整数、
        # mentioned/prose_mentioned 去重、role_mismatch file 属 actual∩all_mentioned 且保序、role 属十五词表）。
        inv_ar_ok_527 = mod_522 is not None
        if not inv_ar_ok_527:
            print("quality_audit: selftest round527 inventory module unavailable")

        def _rich_inv_527():
            doc_527 = _rich_inv_526()
            doc_527["annotations"].update({
                "entries": 6, "commented": 5,
                "uncommented": ["docs/x.py"], "prefixed": 3,
                "prefix_missing": ["scripts/y.py"],
                "prefix_unknown": [{"file": "docs/build.py", "prefix": "乱写"}],
                "prefix_scope_invalid": [
                    {"file": "schema/x.py", "prefix": "数据", "scope": "schema"},
                    {"file": "scripts/z.py", "prefix": "生成物", "scope": "scripts"},
                ],
                "prefix_counts": {"审计": 1, "数据": 1, "生成物": 1},
                "generated": 1, "generated_named": 1,
                "generated_missing_script": [], "ok": False,
            })
            doc_527["runbook"].update({
                "expected": ["audit_skill_plans.py", "quality_audit.py"],
                "mentioned": ["quality_audit.py", "legacy.py"],
                "prose_mentioned": ["legacy.py", "quality_audit.py"],
                "prose_only": [],
                "all_mentioned": ["quality_audit.py", "legacy.py"],
                "missing": ["audit_skill_plans.py"],
                "ghost": ["legacy.py"],
                "role_mismatch": [{"file": "quality_audit.py", "role": "说明"}],
                "ok": False,
            })
            doc_527["counts"].update({
                "annotations_entries": 6, "annotations_uncommented": 1,
                "annotations_prefixed": 3, "annotations_prefix_missing": 1,
                "annotations_prefix_unknown": 1, "annotations_prefix_scope_invalid": 2,
                "annotations_generated": 1, "annotations_generated_missing_script": 0,
                "runbook_expected": 2, "runbook_mentioned": 2,
                "runbook_missing": 1, "runbook_ghost": 1, "runbook_role_mismatch": 1,
            })
            return doc_527

        if inv_ar_ok_527:
            built_527 = mod_522.build_report()
            issues_built_527 = _closing_report_semantics("data/script_inventory_report.json", built_527)
            issues_rich_527 = _closing_report_semantics("data/script_inventory_report.json", _rich_inv_527())
            inv_ar_ok_527 = (
                not issues_built_527 and not issues_rich_527
                and built_527["annotations"]["prefix_unknown"] == []
                and built_527["runbook"]["role_mismatch"] == []
            )
            if not inv_ar_ok_527:
                print("quality_audit: selftest round527 inventory diagnostics miss %s"
                      % (" | ".join(issues_built_527 + issues_rich_527)[:300] or "real inventory mismatch"))
        record("closing-semantics-accepts-real-and-rich-inventory-annotation-runbook-fixtures", inv_ar_ok_527)

        inv_ar_reject_ok_527 = True
        if mod_522 is None:
            inv_ar_reject_ok_527 = False
        else:
            rich_base_issues_527 = _closing_report_semantics(
                "data/script_inventory_report.json", _rich_inv_527())
            if rich_base_issues_527:
                inv_ar_reject_ok_527 = False
                print("quality_audit: selftest round527 legal rich rejected %s"
                      % " | ".join(rich_base_issues_527)[:300])

            def _inv_drift_527(mut):
                doc_527 = _rich_inv_527()
                mut(doc_527)
                return " ".join(_closing_report_semantics("data/script_inventory_report.json", doc_527))

            def _swap_scope_527(d):
                d["annotations"]["prefix_scope_invalid"][0]["prefix"] = "契约"
                d["annotations"]["prefix_counts"] = {"审计": 1, "契约": 1, "生成物": 1}

            for mut_527, expect_527 in (
                (lambda d: d["annotations"].__setitem__("uncommented", ["docs/x.py", "docs/x.py"]),
                 "uncommented/prefix_missing/prefix_unknown 的 file 须各自不重复且两两不交"),
                (lambda d: d["annotations"].__setitem__("prefix_missing", ["docs/x.py"]),
                 "uncommented/prefix_missing/prefix_unknown 的 file 须各自不重复且两两不交"),
                (lambda d: d["annotations"].__setitem__("prefix_unknown", [{"file": "docs/build.py", "prefix": "审计"}]),
                 "须不在职责前缀词表且不在 prefix_counts 中"),
                (lambda d: d["annotations"].__setitem__("prefix_scope_invalid", [
                    {"file": "docs/x.py", "prefix": "数据", "scope": "schema"},
                    {"file": "schema/x.py", "prefix": "数据", "scope": "schema"}]),
                 "file 须不重复且不得与未注释/缺前缀/未知前缀文件相交"),
                (lambda d: d["annotations"].__setitem__("prefix_counts", {"审计": 1, "数据": 0, "生成物": 1}),
                 "每项计数须为正整数"),
                (_swap_scope_527, "prefix 须不属 scope 允许集合"),
                (lambda d: d["runbook"].__setitem__("mentioned", ["quality_audit.py", "quality_audit.py"]),
                 "runbook.mentioned 须为不重复的字符串序列"),
                (lambda d: d["runbook"].__setitem__("role_mismatch", [{"file": "legacy.py", "role": "说明"}]),
                 "每项 file 须不重复、属顶层 actual 且出现在 all_mentioned 中"),
                (lambda d: d["runbook"].__setitem__("role_mismatch", [{"file": "quality_audit.py", "role": "乱写"}]),
                 "role 须为 null 或十五职责前缀词表之一"),
            ):
                joined_527 = _inv_drift_527(mut_527)
                if expect_527 not in joined_527:
                    inv_ar_reject_ok_527 = False
                    print("quality_audit: selftest round527 miss %s -> %s"
                          % (expect_527, joined_527[:240]))
        record("closing-semantics-rejects-inventory-annotation-runbook-drift", inv_ar_reject_ok_527)

        schema_contract_ok_528 = False
        try:
            with open(os.path.join(ROOT, "schema", "knowledge-schema.json"), encoding="utf-8") as _f:
                _sc_528 = json.load(_f)

            def _rows_528(fname, key):
                with open(os.path.join(ROOT, "data", fname), encoding="utf-8") as _f:
                    _d = json.load(_f)
                _v = _d[key]
                return list(_v.values()) if isinstance(_v, dict) else _v

            _ds_528 = {
                "hero": _rows_528("heroes.json", "heroes"),
                "item": _rows_528("items.json", "items"),
                "matchup": _rows_528("matchups.json", "matchups"),
                "tactic_timing": _rows_528("tactics.json", "timings"),
                "patch_stats_hero": _rows_528("patch_stats.json", "heroes"),
                "hero_build": _rows_528("hero_builds.json", "heroes"),
            }
            _base_528 = _schema_contract_issues(_sc_528, _ds_528)

            def _mut_528(mut):
                _sc = json.loads(json.dumps(_sc_528))
                _ds = json.loads(json.dumps(_ds_528))
                mut(_sc, _ds)
                return " ".join(_schema_contract_issues(_sc, _ds))

            _ct_idx_528 = next(i for i, it in enumerate(_ds_528["item"]) if it.get("counter_targets"))
            _cases_528 = (
                (lambda sc, ds: ds["hero"][0].pop("position", None), "缺少 required 字段"),
                (lambda sc, ds: sc["matchup"]["properties"].__setitem__("source", {"type": "string"}), "声明字段在实际条目中不存在"),
                (lambda sc, ds: ds["matchup"][0].__setitem__("unexpected_field", 1), "出现 schema 未声明字段"),
                (lambda sc, ds: ds["matchup"][0].__setitem__("basis", "not-a-basis"), "basis 非法"),
                (lambda sc, ds: ds["item"][_ct_idx_528]["counter_targets"][0].pop("basis", None), "counter_targets 契约不符"),
            )
            _ok_528 = not _base_528
            if _base_528:
                print("quality_audit: selftest round528 real schema rejected %s" % (" | ".join(_base_528)[:240]))
            for _mut, _expect in _cases_528:
                _joined = _mut_528(_mut)
                if _expect not in _joined:
                    _ok_528 = False
                    print("quality_audit: selftest round528 miss %s -> %s" % (_expect, _joined[:240]))
            schema_contract_ok_528 = _ok_528
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round528 error %s: %s" % (type(_e).__name__, _e))
        record("schema-contract-accepts-real-schema-and-rejects-five-drifts", schema_contract_ok_528)

        schema_contract_deep_ok_529 = False
        try:
            _base_529 = _schema_contract_issues(_sc_528, _ds_528)

            def _mut_529(mut):
                _sc = json.loads(json.dumps(_sc_528))
                _ds = json.loads(json.dumps(_ds_528))
                mut(_sc, _ds)
                return " ".join(_schema_contract_issues(_sc, _ds))

            _sp_idx_529 = next(i for i, b in enumerate(_ds_528["hero_build"]) if b.get("skill_plan"))
            _cases_529 = (
                (lambda sc, ds: sc["hero"]["properties"]["base_stats"]["properties"].pop("base_str"),
                 "hero.base_stats: 实际对象出现 schema 未声明字段 ['base_str']"),
                (lambda sc, ds: sc["hero"]["properties"]["base_stats"]["properties"].__setitem__("ghost_stat", {"type": "number"}),
                 "hero.base_stats: schema 声明字段在实际对象中不存在 ['ghost_stat']"),
                (lambda sc, ds: ds["hero_build"][0]["source"].pop("note", None),
                 "hero_build.source: 实际对象缺少 required 字段 note(1个)"),
                (lambda sc, ds: ds["hero_build"][0]["review"].__setitem__("extra_review", 1),
                 "hero_build.review: 实际对象出现 schema 未声明字段 ['extra_review']"),
                (lambda sc, ds: ds["hero_build"][_sp_idx_529]["skill_plan"].pop("confidence", None),
                 "hero_build.skill_plan: 实际对象缺少 required 字段 confidence(1个)"),
                (lambda sc, ds: ds["hero_build"][_sp_idx_529]["skill_plan"]["order"][0].__setitem__("level", 9),
                 "hero_build.skill_plan.order: level 超出范围 ['9']"),
                (lambda sc, ds: ds["hero_build"][_sp_idx_529]["skill_plan"]["talents"][0].__setitem__("confidence", "guess"),
                 "hero_build.skill_plan.talents: confidence 非法 ['guess']"),
            )
            _ok_529 = not _base_529
            if _base_529:
                print("quality_audit: selftest round529 real schema rejected %s" % (" | ".join(_base_529)[:240]))
            for _mut, _expect in _cases_529:
                _joined = _mut_529(_mut)
                if _expect not in _joined:
                    _ok_529 = False
                    print("quality_audit: selftest round529 miss %s -> %s" % (_expect, _joined[:240]))
            schema_contract_deep_ok_529 = _ok_529
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round529 error %s: %s" % (type(_e).__name__, _e))
        record("schema-contract-deep-checks-reject-seven-nested-drifts", schema_contract_deep_ok_529)

        schema_contract_map_ok_530 = False
        try:
            _base_530 = _schema_contract_issues(_sc_528, _ds_528)

            def _mut_530(mut):
                _sc = json.loads(json.dumps(_sc_528))
                _ds = json.loads(json.dumps(_ds_528))
                mut(_sc, _ds)
                return " ".join(_schema_contract_issues(_sc, _ds))

            _short_keys_530 = {"start", "early", "mid", "late"}
            _pc_hero_idx_530 = next(
                i for i, b in enumerate(_ds_528["hero_build"])
                if any(set(v) == _short_keys_530 for v in (b.get("public_counts") or {}).values()))
            _pc_short_key_530 = next(
                k for k, v in _ds_528["hero_build"][_pc_hero_idx_530]["public_counts"].items()
                if set(v) == _short_keys_530)
            _pc_other_key_530 = next(
                k for k, v in _ds_528["hero_build"][_pc_hero_idx_530]["public_counts"].items()
                if set(v) == _short_keys_530 and k != _pc_short_key_530)

            def _pc_stats_530(ds):
                return ds["hero_build"][_pc_hero_idx_530]["public_counts"][_pc_short_key_530]

            def _mix_pc_530(sc, ds):
                pc = ds["hero_build"][_pc_hero_idx_530]["public_counts"]
                src = pc[_pc_other_key_530]
                pc[_pc_other_key_530] = {
                    "start_game_items": src["start"], "early_game_items": src["early"],
                    "mid_game_items": src["mid"], "late_game_items": src["late"],
                }

            def _unknown_pc_530(sc, ds):
                pc = ds["hero_build"][_pc_hero_idx_530]["public_counts"]
                pc["ghost-item"] = pc.pop(_pc_short_key_530)

            _cases_530 = (
                (lambda sc, ds: sc["hero_build"]["properties"]["public_counts"]["additionalProperties"].__setitem__(
                    "anyOf", sc["hero_build"]["properties"]["public_counts"]["additionalProperties"]["anyOf"][:1]),
                 "anyOf 须为两分支数组"),
                (lambda sc, ds: _pc_stats_530(ds).pop("start", None),
                 "不符合任一声明的四键形状"),
                (lambda sc, ds: _pc_stats_530(ds).__setitem__("ghost", 1),
                 "不符合任一声明的四键形状"),
                (lambda sc, ds: _pc_stats_530(ds).__setitem__("start", -1),
                 "计数低于最小值"),
                (lambda sc, ds: _pc_stats_530(ds).__setitem__("start", 1.5),
                 "计数须为非负整数"),
                (lambda sc, ds: _pc_stats_530(ds).__setitem__("start", True),
                 "计数须为非负整数"),
                (_unknown_pc_530, "映射键不在装备库"),
                (_mix_pc_530, "混用两套键名"),
            )
            _ok_530 = not _base_530
            if _base_530:
                print("quality_audit: selftest round530 real schema rejected %s" % (" | ".join(_base_530)[:240]))
            for _mut, _expect in _cases_530:
                _joined = _mut_530(_mut)
                if _expect not in _joined:
                    _ok_530 = False
                    print("quality_audit: selftest round530 miss %s -> %s" % (_expect, _joined[:240]))
            schema_contract_map_ok_530 = _ok_530
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round530 error %s: %s" % (type(_e).__name__, _e))
        record("schema-contract-public-counts-map-rejects-eight-drifts", schema_contract_map_ok_530)

        quality_report_contract_ok_531 = False
        try:
            def _qinfo_lines_536():
                # 第536轮：夹具 info 改为带完整分母的合法正文（与下 counts 夹具同源）。
                return [
                    "schema_contract: 夹具六类定义（字段核对；问题 0）",
                    "matchups.json: 双向成对记录 alpha<->beta（counter/countered_by 或 synergy 双写，属同一对关系的两种表述）",
                    "stats_source_contract: 夹具统计源（算术核对；问题 0）",
                    "count_claims: 209 处主张 → OK 132 / SNAPSHOT 77 / UNTAGGED 0 / UNRESOLVED 0（引文跳过 111、增量跳过 112、操作词跳过 40、name 6；按来源：tactics 46, inference 29, index 59, readme 68, matchups 6, items 1）",
                    "page_freshness: 一致=是（版本 0.9.000，比对 19 个顶层键、78673 个叶值，忽略 meta, generated_at；差异 0 处）；发布副本与仓库页逐字节一致（123 字节）；副本目录另有 2 个额外文件不在比对内；其中 2 个与 docs/ 同名（字节与 docs/ 不同 2 个、相同 0 个）、无同名 0 个",
                    "script_inventory: README 目录树 scripts/ 已登记 17 支、实际 17 支（未登记 0、幽灵 0）",
                    "script_inventory: README 目录树 data/ 已登记 21 份、实际 21 份（未登记 0、幽灵 0）",
                    "script_inventory: README 目录树 docs/ 已登记 5 份、实际 5 份（未登记 0、幽灵 0）",
                    "script_inventory: README 目录树 schema/ 已登记 1 份、实际 1 份（未登记 0、幽灵 0）",
                    "script_inventory: README 目录树顶层文件（根目录 *.md / *.json）已登记 3 份、实际 3 份（未登记 0、幽灵 0）",
                    "script_inventory: README 目录树顶层目录（根目录非点目录）已登记 4 个、实际 4 个（未登记 0、幽灵 0）",
                    "script_inventory: README 目录树文件行 47 行已带注释 47 行（未注释 0）；职责前缀在词表内 47/47（缺前缀 0、未知前缀 0、作用域不符 0）；data/ 生成物 7 条写明真实脚本名 7 条（缺 0）",
                    "script_inventory: README 口径表与收尾命令块提及 scripts/ 脚本 7 支、说明正文另提及 4 支（其中仅正文 0 支）；目录树职责属审计/软检查/收尾同步的实际脚本 7 支（未提及 0、幽灵 0、角色不符 0；幽灵与角色不符含正文提及）",
                    "selftest_summary: 夹具汇总与实时七套聚合一致（套件 7、用例 244、ok=true）",
                    "closing_reports: 五份收尾软检查报告与实时重算及关键分母语义校验一致（count_claim_report、page_freshness_report、script_inventory_report、leveling_budget_report、skill_plan_audit；顶层键 10/11/17/5/8；语义问题 0）",
                    "closing_counts_crosscheck: 五份报告交叉核对一致（分源计数；问题 0）",
                    "quality_report_contract: 自校核本报告顶层 8 键、counts %d 键、info 标签序列 %d 条、info 正文分母同源与列表行格式（问题 0）"
                    % (len(_QUALITY_COUNTS_KEYS), len(_QUALITY_INFO_LABEL_SEQUENCE)),
                ]

            _qr_base_531 = {
                "generated_by": "scripts/quality_audit.py",
                "error_count": 2, "warning_count": 2,
                "info_count": len(_QUALITY_INFO_LABEL_SEQUENCE),
                "errors": ["heroes.json: 缺少 id 的条目", "装备引用悬空：hero_builds 引用已移除装备"],
                "warnings": ["page_freshness 差异 1 处 | page=x | fresh=y",
                             "count_claims UNTAGGED a.json .x | 1 → 现 2 :: ctx"],
                "infos": _qinfo_lines_536(),
                "counts": {
                    "heroes": 127, "rules": 65, "inference": 914,
                    "count_claims": 209, "count_claims_untagged": 0, "count_claims_unresolved": 0,
                    "page_freshness_diffs": 0, "page_freshness_leaves": 78673,
                    "page_freshness_site_copy_same": True,
                    "page_freshness_site_extras": 2, "page_freshness_site_extras_shadow": 2,
                    "page_freshness_site_extras_shadow_differs": 2,
                    "script_inventory_undocumented": 0, "script_inventory_ghost": 0,
                    "data_inventory_undocumented": 0, "data_inventory_ghost": 0,
                    "docs_inventory_undocumented": 0, "docs_inventory_ghost": 0,
                    "schema_inventory_undocumented": 0, "schema_inventory_ghost": 0,
                    "top_inventory_undocumented": 0, "top_inventory_ghost": 0,
                    "top_dirs_inventory_undocumented": 0, "top_dirs_inventory_ghost": 0,
                    "annotations_uncommented": 0, "annotations_prefixed": 47,
                    "annotations_prefix_invalid": 0, "annotations_prefix_scope_invalid": 0,
                    "annotations_generated_missing_script": 0,
                    "runbook_missing": 0, "runbook_ghost": 0,
                    "runbook_role_mismatch": 0, "runbook_prose_mentioned": 4, "runbook_prose_only": 0,
                    "selftest_summary_ok": True, "selftest_summary_suites": 7,
                    "selftest_summary_cases": 244, "selftest_summary_problems": 0,
                    "skill_plan_audit_checked": 2, "skill_plan_audit_strict": 1,
                    "skill_plan_audit_legacy": 1, "skill_plan_audit_data_gaps": 0,
                    "skill_plan_audit_errors": 0, "skill_plan_audit_warnings": 0,
                    "skill_plan_audit_plans": 2,
                    "leveling_budget_checked_strict": 1, "leveling_budget_errors": 0,
                    "leveling_budget_variants": 0,
                    "closing_reports_ok": True, "closing_reports_checked": 5,
                    "closing_reports_drifted": 0, "closing_reports_semantic": 0,
                    "closing_reports_problems": 0,
                    "schema_contract_definitions": 6, "schema_contract_problems": 0,
                    "quality_report_contract_problems": 0,
                    "quality_report_contract_count_keys": len(_QUALITY_COUNTS_KEYS),
                },
            }
            _qr_base_issues_531 = _quality_report_contract_issues(_qr_base_531)

            def _qr_mut_531(mut):
                _d = json.loads(json.dumps(_qr_base_531))
                mut(_d)
                return " ".join(_quality_report_contract_issues(_d))

            def _qr_move_top_531(d):
                v = d.pop("generated_by")
                d["generated_by"] = v

            def _qr_mut_counts_531(d, fn):
                fn(d["counts"])

            _cases_531 = (
                (_qr_move_top_531, "顶层键集与顺序须恰为"),
                (lambda d: d.__setitem__("error_count", 3), "error_count 须等于 errors 长度"),
                (lambda d: d.__setitem__("info_count", 2), "info_count 须等于 infos 长度"),
                (lambda d: _qr_mut_counts_531(d, lambda c: c.pop("quality_report_contract_count_keys")),
                 "counts 键集与顺序须恰为"),
                (lambda d: _qr_mut_counts_531(d, lambda c: c.__setitem__("heroes", True)),
                 "counts 算术字段须为非负整数（非 bool）"),
                (lambda d: _qr_mut_counts_531(
                    d, lambda c: c.__setitem__("page_freshness_site_extras_shadow",
                                                c["page_freshness_site_extras"] + 1)),
                 "extras/shadow/shadow_differs 关系不成立"),
                (lambda d: _qr_mut_counts_531(d, lambda c: c.__setitem__("closing_reports_problems", 1)),
                 "closing_reports：ok=true 但 drifted/semantic/problems 非零"),
                (lambda d: _qr_mut_counts_531(d, lambda c: c.__setitem__("quality_report_contract_problems", 1)),
                 "quality_report_contract_problems 须为 0"),
            )
            _ok_531 = not _qr_base_issues_531
            if _qr_base_issues_531:
                print("quality_audit: selftest round531 base report rejected %s"
                      % (" | ".join(_qr_base_issues_531)[:240]))
            for _mut, _expect in _cases_531:
                _joined = _qr_mut_531(_mut)
                if _expect not in _joined:
                    _ok_531 = False
                    print("quality_audit: selftest round531 miss %s -> %s" % (_expect, _joined[:240]))
            quality_report_contract_ok_531 = _ok_531
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round531 error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-contract-rejects-eight-drifts", quality_report_contract_ok_531)

        quality_report_text_contract_ok_535 = False
        try:
            _qt_base_535 = json.loads(json.dumps(_qr_base_531))
            _qt_base_issues_535 = _quality_report_contract_issues(_qt_base_535)

            def _qt_mut_535(mut):
                _d = json.loads(json.dumps(_qt_base_535))
                mut(_d)
                return " ".join(_quality_report_contract_issues(_d))

            _qt_cases_535 = (
                (lambda d: d["infos"].__setitem__(0, "unknown_tag: 未登记标签"),
                 "不在登记表"),
                (lambda d: d["infos"].__setitem__(0, "schema_contract：全角冒号"),
                 "须为「标签: 非空说明」格式"),
                (lambda d: d["infos"].__setitem__(0, "schema_contract:    "),
                 "说明不得为空"),
                (lambda d: d["infos"].__setitem__(0, d["infos"][0] + " "),
                 "首尾不得有空白"),
                (lambda d: d["infos"].__setitem__(0, d["infos"][0] + "\n第二行"),
                 "须为单行"),
                (lambda d: d["infos"].__setitem__(0, "count_claims: 夹具含 /home/user/private.txt"),
                 "不得包含本机绝对路径"),
                (lambda d: d["infos"].__setitem__(0, "unknown_tag: 夹具行"),
                 "info 标签序列须按登记次序"),
                (lambda d: d["infos"].__setitem__(1, d["infos"][0]),
                 "infos 条目不得重复"),
                (lambda d: d.__setitem__("errors", ["/home/user/secret.py: boom"]),
                 "相对问题标签"),
                (lambda d: d.__setitem__("errors", ["../secret.py: boom"]),
                 "相对标签"),
                (lambda d: d.__setitem__(
                    "warnings", ["page_freshness 发布副本 C:\\Users\\x\\index.html 落后"]),
                 "不得包含本机绝对路径"),
                (lambda d: d.__setitem__("warnings", ["没有标签的问题"]),
                 "相对问题标签"),
            )
            _qt_ok_535 = not _qt_base_issues_535
            if _qt_base_issues_535:
                print("quality_audit: selftest round535 base report rejected %s"
                      % (" | ".join(_qt_base_issues_535)[:240]))
            for _mut, _expect in _qt_cases_535:
                _joined = _qt_mut_535(_mut)
                if _expect not in _joined:
                    _qt_ok_535 = False
                    print("quality_audit: selftest round535 miss %s -> %s"
                          % (_expect, _joined[:240]))
            quality_report_text_contract_ok_535 = _qt_ok_535
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round535 error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-text-contract-rejects-twelve-drifts",
               quality_report_text_contract_ok_535)

        quality_report_info_body_ok_536 = False
        try:
            _qb_base_536 = json.loads(json.dumps(_qr_base_531))

            def _qb_mut_536(idx, old, new):
                def _mut(d):
                    t = d["infos"][idx]
                    if old not in t:
                        raise AssertionError("info %d 缺少 %r" % (idx, old))
                    d["infos"][idx] = t.replace(old, new, 1)
                return _mut

            _qb_cases_536 = (
                (_qb_mut_536(0, "问题 0", "问题 1"), "counts.schema_contract_problems"),
                (_qb_mut_536(2, "问题 0", "问题 1"), "errors 前缀条数"),
                (_qb_mut_536(3, "209 处主张", "208 处主张"), "counts.count_claims=209"),
                (_qb_mut_536(3, "UNTAGGED 0", "UNTAGGED 1"), "counts.count_claims_untagged=0"),
                (_qb_mut_536(3, "OK 132", "OK 133"), "按来源分项之和须等于 claim_count"),
                (_qb_mut_536(4, "78673 个叶值", "78674 个叶值"), "counts.page_freshness_leaves"),
                (_qb_mut_536(4, "差异 0 处", "差异 1 处"), "counts.page_freshness_diffs"),
                (_qb_mut_536(4, "另有 2 个额外文件", "另有 3 个额外文件"),
                 "counts.page_freshness_site_extras=2"),
                (_qb_mut_536(4, "其中 2 个与 docs/ 同名", "其中 1 个与 docs/ 同名"),
                 "counts.page_freshness_site_extras_shadow=2"),
                (_qb_mut_536(5, "未登记 0、幽灵 0", "未登记 1、幽灵 0"),
                 "counts.script_inventory_undocumented=0"),
                (_qb_mut_536(11, "47/47", "46/47"), "counts.annotations_prefixed=47"),
                (_qb_mut_536(12, "另提及 4 支", "另提及 5 支"),
                 "counts.runbook_prose_mentioned=4"),
                (_qb_mut_536(13, "用例 244", "用例 245"),
                 "counts.selftest_summary_cases=244"),
                (_qb_mut_536(14, "语义问题 0", "语义问题 1"),
                 "counts.closing_reports_semantic=0"),
                (_qb_mut_536(15, "问题 0", "问题 1"), "errors 前缀条数"),
                (_qb_mut_536(16, "顶层 8 键", "顶层 9 键"), "顶层键数须等于 8"),
                (_qb_mut_536(16, "info 标签序列 17 条", "info 标签序列 18 条"),
                 "info 标签序列数须等于 17"),
                (_qb_mut_536(16, "问题 0", "问题 1"),
                 "counts.quality_report_contract_problems=0"),
            )
            _qb_issues_536 = _quality_report_contract_issues(_qb_base_536)
            _qb_ok_536 = not _qb_issues_536
            if _qb_issues_536:
                print("quality_audit: selftest round536 base report rejected %s"
                      % (" | ".join(_qb_issues_536)[:240]))
            for _mut, _expect in _qb_cases_536:
                _d = json.loads(json.dumps(_qb_base_536))
                _mut(_d)
                _joined = " ".join(_quality_report_contract_issues(_d))
                if _expect not in _joined:
                    _qb_ok_536 = False
                    print("quality_audit: selftest round536 miss %s -> %s"
                          % (_expect, _joined[:240]))
            quality_report_info_body_ok_536 = _qb_ok_536
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round536 error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-info-body-contract-rejects-eighteen-drifts",
               quality_report_info_body_ok_536)

        quality_report_negative_branch_ok_537 = False
        try:
            _qn_base_537 = json.loads(json.dumps(_qr_base_531))
            _qn_base_537["counts"].update({
                "selftest_summary_ok": False,
                "selftest_summary_problems": 3,
                "closing_reports_ok": False,
                "closing_reports_checked": 5,
                "closing_reports_drifted": 1,
                "closing_reports_semantic": 1,
                "closing_reports_problems": 2,
            })
            _qn_base_537["infos"][13] = (
                "selftest_summary: data/selftest_summary_report.json 与实时七套聚合"
                "一致性检查未通过（3 项问题；套件 7、用例 244）")
            _qn_base_537["infos"][14] = (
                "closing_reports: 收尾一致性检查未通过"
                "（2 项问题；已查 5 份、漂移 1 份、语义问题 1 份）")
            _qn_base_537["infos"][15] = (
                "closing_counts_crosscheck: 五份收尾报告与自检汇总同 counts 分源计数"
                "交叉核对未通过（2 项问题）")
            _qn_base_537["errors"] = _qn_base_537["errors"] + [
                "closing_counts_crosscheck: 夹具失败一",
                "closing_counts_crosscheck: 夹具失败二",
            ]
            _qn_base_537["error_count"] = len(_qn_base_537["errors"])
            _qn_base_issues_537 = _quality_report_contract_issues(_qn_base_537)
            _qn_ok_537 = not _qn_base_issues_537
            if _qn_base_issues_537:
                print("quality_audit: selftest round537 base negative branch rejected %s"
                      % (" | ".join(_qn_base_issues_537)[:240]))

            def _qn_mut_537(fn):
                _d = json.loads(json.dumps(_qn_base_537))
                fn(_d)
                return " ".join(_quality_report_contract_issues(_d))

            def _qn_info_537(idx, old, new):
                def _f(d):
                    t = d["infos"][idx]
                    if old not in t:
                        raise AssertionError("round537 info %d missing %r" % (idx, old))
                    d["infos"][idx] = t.replace(old, new, 1)
                return _f

            def _qn_errors_clear_537(d):
                d["errors"] = d["errors"][:2]
                d["error_count"] = len(d["errors"])

            _qn_cases_537 = (
                (lambda d: d["infos"].__setitem__(
                    13, "selftest_summary: 夹具（套件 7、用例 244、ok=true）"),
                 "ok=true 与 counts.selftest_summary_ok=False"),
                (_qn_info_537(13, "（3 项问题", "（4 项问题"),
                 "counts.selftest_summary_problems=3"),
                (_qn_info_537(13, "套件 7", "套件 8"),
                 "counts.selftest_summary_suites=7"),
                (_qn_info_537(13, "用例 244", "用例 245"),
                 "counts.selftest_summary_cases=244"),
                (lambda d: (d["counts"].__setitem__("selftest_summary_problems", 0),
                            _qn_info_537(13, "（3 项问题", "（0 项问题")(d)),
                 "selftest_summary：ok=false 但 problems 为 0"),
                (lambda d: d["infos"].__setitem__(
                    14, "closing_reports: 五份收尾软检查报告与实时重算及关键分母语义校验一致（count_claim_report、page_freshness_report、script_inventory_report、leveling_budget_report、skill_plan_audit；顶层键 10/11/17/5/8；语义问题 0）"),
                 "成功文案与 counts.closing_reports_ok=False"),
                (_qn_info_537(14, "已查 5 份", "已查 4 份"),
                 "counts.closing_reports_checked=5"),
                (_qn_info_537(14, "漂移 1 份", "漂移 2 份"),
                 "counts.closing_reports_drifted=1"),
                (_qn_info_537(14, "语义问题 1 份", "语义问题 2 份"),
                 "counts.closing_reports_semantic=1"),
                (_qn_info_537(14, "（2 项问题", "（3 项问题"),
                 "counts.closing_reports_problems=2"),
                (lambda d: (d["counts"].__setitem__("closing_reports_problems", 0),
                            _qn_info_537(14, "（2 项问题", "（0 项问题")(d)),
                 "closing_reports：ok=false 但 problems 为 0"),
                (_qn_info_537(15, "（2 项问题", "（1 项问题"),
                 "errors 前缀条数=2（实得 1）"),
                (lambda d: d["infos"].__setitem__(
                    15, "closing_counts_crosscheck: 五份报告交叉核对一致（分源计数；问题 0）"),
                 "交叉核对成败与 errors 前缀条数=2 不一致"),
                (lambda d: (_qn_errors_clear_537(d),
                            _qn_info_537(15, "（2 项问题", "（0 项问题")(d)),
                 "交叉核对成败与 errors 前缀条数=0 不一致"),
            )
            for _mut, _expect in _qn_cases_537:
                _joined = _qn_mut_537(_mut)
                if _expect not in _joined:
                    _qn_ok_537 = False
                    print("quality_audit: selftest round537 miss %s -> %s"
                          % (_expect, _joined[:240]))
            quality_report_negative_branch_ok_537 = _qn_ok_537
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round537 error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-negative-branch-fixture-and-drifts",
               quality_report_negative_branch_ok_537)

        stats_source_contract_ok_532 = False
        try:
            _hdoc_532 = {"heroes": [
                {"id": "alpha", "name_zh": "甲", "name_en": "Alpha", "base_stats": {"id": 1}},
                {"id": "beta", "name_zh": "乙", "name_en": "Beta", "base_stats": {"id": 2}},
            ]}

            def _thr_532():
                return {
                    "checked": 0, "sign_agree": 0, "sign_agree_rate": None,
                    "supported": 0, "weak": 0, "contradicted": 0,
                    "contradicted_list": [], "supported_sample": [],
                }

            _ms_532 = {
                "meta": {
                    "title": "英雄对位胜率（公开聚合统计）",
                    "description": "供教练端校验克制结论的外部统计层：样本量、胜率与相对基线差。",
                    "source": "OpenDota 公开 API，公开比赛聚合统计，非对手个人资料",
                    "fetched_at": "2026-01-01 00:00",
                    "method": "raw=wins/games_played；baseline=该英雄全部对位样本总胜率；delta=raw-baseline（正=该对位优于自身平均）",
                    "caveats": [
                        "样本量普遍偏小，符号噪音大，delta 只能作为弱证据，不能单独推翻机制结论",
                        "全分段公开比赛聚合，分段时间窗与具体补丁版本未逐条核实，patch 标 pending",
                    ],
                    "patch": "pending",
                    "count": 2,
                },
                "validation": {
                    "curated_matchups": 1,
                    "curated_matchups_as_of": "2026-01-01 00:00",
                    "thresholds": {"30": _thr_532(), "50": _thr_532()},
                },
                "heroes": {
                    "1": {"slug": "alpha", "games": 10, "baseline": 0.5, "vs": [[2, 10, 0.5]]},
                    "2": {"slug": "beta", "games": 10, "baseline": 0.5, "vs": [[1, 10, 0.5]]},
                },
            }
            _ps_rows_532 = [
                {"id": "alpha", "hero_id": 1, "name_zh": "甲", "name_en": "Alpha",
                 "picks": 100, "wins": 60, "win_rate": 60.0, "pick_rate": 500.0,
                 "tier": "S", "rank": 1, "delta_vs_50": 10.0},
                {"id": "beta", "hero_id": 2, "name_zh": "乙", "name_en": "Beta",
                 "picks": 100, "wins": 40, "win_rate": 40.0, "pick_rate": 500.0,
                 "tier": "D", "rank": 2, "delta_vs_50": -10.0},
            ]

            def _top_item_532(r):
                return {k: r[k] for k in ("id", "name_zh", "win_rate", "pick_rate", "tier")}

            _ps_532 = {
                "meta": {
                    "title": "7.42a 公开对局英雄胜率与强度分档",
                    "description": "供教练端回答版本强度与胜率的公开统计层，不代表职业 BP 强度。",
                    "source": "OpenDota 公开 API /api/heroStats（最近 7 天滚动窗口）",
                    "source_url": "https://api.opendota.com/api/heroStats",
                    "fetched_at": "2026-01-01 00:00",
                    "patch": "7.42a", "mechanism_patch": "7.42",
                    "patch_purity": "mixed", "patch_released": "2025-12-30",
                    "patch_note": "OpenDota match_patch 只标 7.42；7.42a 是 2025-12-30 的字母平衡补丁，窗口覆盖 7.42 与 7.42a 混合样本。",
                    "caveats": [
                        "全分段公开对局，不代表职业 BP 强度。",
                        "7.42a 与 7.42 混合样本，不能声称纯 7.42a；机制层仍是 7.42，7.42a 的逐项数值改动未回填。",
                    ],
                    "sample_picks": 200, "sample_matches": 20,
                    "tier_thresholds": {"S": 52.5, "A": 51.0, "B": 49.0, "C": 47.5, "D": None},
                    "crosscheck": {"matched_heroes": 2},
                },
                "heroes": _ps_rows_532,
                "tiers": {"S": ["alpha"], "A": [], "B": [], "C": [], "D": ["beta"]},
                "top": {
                    "by_winrate": [_top_item_532(_ps_rows_532[0]), _top_item_532(_ps_rows_532[1])],
                    "by_pick_rate": [_top_item_532(_ps_rows_532[0]), _top_item_532(_ps_rows_532[1])],
                },
            }
            _st_base_issues_532 = _stats_source_contract_issues(_ms_532, _ps_532, _hdoc_532)

            def _st_mut_532(fn):
                _d = json.loads(json.dumps([_ms_532, _ps_532]))
                fn(_d[0], _d[1])
                return " ".join(_stats_source_contract_issues(_d[0], _d[1], _hdoc_532))

            _st_cases_532 = (
                (lambda m, p: m["meta"].__setitem__("count", 3),
                 "meta.count 须等于"),
                (lambda m, p: m["heroes"]["1"]["vs"][0].__setitem__(1, 9),
                 "games 须等于"),
                (lambda m, p: m["validation"]["thresholds"]["30"].__setitem__("checked", 1),
                 "checked 须等于 supported+weak+contradicted"),
                (lambda m, p: p["meta"].__setitem__("sample_picks", 199),
                 "meta.sample_picks 须等于"),
                (lambda m, p: p["meta"]["crosscheck"].__setitem__("matched_heroes", 1),
                 "matched_heroes 须等于"),
                (lambda m, p: p["heroes"][0].__setitem__("wins", 59),
                 "胜率/分档/胜负场算术须一致"),
                (lambda m, p: p.__setitem__("tiers", {"S": [], "A": ["alpha"], "B": [], "C": [], "D": ["beta"]}),
                 "tiers 分桶须与 heroes 的 tier 一一对应"),
                (lambda m, p: p["top"].__setitem__(
                    "by_winrate", [p["top"]["by_winrate"][1], p["top"]["by_winrate"][0]]),
                 "top.by_winrate/by_pick_rate 须各为前 10"),
            )
            _ok_532 = not _st_base_issues_532
            if _st_base_issues_532:
                print("quality_audit: selftest round532 base stats rejected %s"
                      % (" | ".join(_st_base_issues_532)[:240]))
            for _mut, _expect in _st_cases_532:
                _joined = _st_mut_532(_mut)
                if _expect not in _joined:
                    _ok_532 = False
                    print("quality_audit: selftest round532 miss %s -> %s" % (_expect, _joined[:240]))
            stats_source_contract_ok_532 = _ok_532
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round532 error %s: %s" % (type(_e).__name__, _e))
        record("stats-source-contract-rejects-eight-drifts", stats_source_contract_ok_532)

        closing_counts_crosscheck_ok_533 = False
        try:
            _ccx_counts_533 = {
                "heroes": 4, "rules": 5, "inference": 6,
                "count_claims": 3, "count_claims_untagged": 1, "count_claims_unresolved": 1,
                "page_freshness_diffs": 1, "page_freshness_leaves": 5,
                "page_freshness_site_copy_same": True,
                "page_freshness_site_extras": 2, "page_freshness_site_extras_shadow": 1,
                "page_freshness_site_extras_shadow_differs": 1,
                "script_inventory_undocumented": 1, "script_inventory_ghost": 2,
                "data_inventory_undocumented": 1, "data_inventory_ghost": 0,
                "docs_inventory_undocumented": 0, "docs_inventory_ghost": 1,
                "schema_inventory_undocumented": 0, "schema_inventory_ghost": 0,
                "top_inventory_undocumented": 0, "top_inventory_ghost": 1,
                "top_dirs_inventory_undocumented": 0, "top_dirs_inventory_ghost": 0,
                "annotations_uncommented": 1, "annotations_prefixed": 4,
                "annotations_prefix_invalid": 3, "annotations_prefix_scope_invalid": 2,
                "annotations_generated_missing_script": 1,
                "runbook_missing": 1, "runbook_ghost": 2, "runbook_role_mismatch": 3,
                "runbook_prose_mentioned": 4, "runbook_prose_only": 5,
                "selftest_summary_ok": True, "selftest_summary_suites": 7,
                "selftest_summary_cases": 245, "selftest_summary_problems": 0,
                "skill_plan_audit_checked": 3, "skill_plan_audit_strict": 2,
                "skill_plan_audit_legacy": 1, "skill_plan_audit_data_gaps": 1,
                "skill_plan_audit_errors": 0, "skill_plan_audit_warnings": 1,
                "skill_plan_audit_plans": 3,
                "leveling_budget_checked_strict": 2, "leveling_budget_errors": 0,
                "leveling_budget_variants": 1,
            }
            _ccx_reports_533 = {
                "data/count_claim_report.json": {
                    "claim_count": 3, "counts": {"UNTAGGED": 1},
                    "unresolved": [["tactics", "p", "c", 1]],
                    "actual": {"rules": 5, "inferences": 6, "data_gaps": 1},
                },
                "data/page_freshness_report.json": {
                    "diff_count": 1, "leaf_count": 5,
                    "site_copy": {
                        "present": True, "same": True, "extras": ["a", "b"],
                        "extras_detail": [{"kind": "docs-shadow", "same_as_docs": False}],
                    },
                },
                "data/script_inventory_report.json": {
                    "counts": {"undocumented": 1, "ghost": 2},
                    "data": {"undocumented": ["x"], "ghost": []},
                    "docs": {"undocumented": [], "ghost": ["y"]},
                    "schema": {"undocumented": [], "ghost": []},
                    "top": {"undocumented": [], "ghost": ["z"]},
                    "top_dirs": {"undocumented": [], "ghost": []},
                    "annotations": {
                        "uncommented": ["u"], "prefixed": 4,
                        "prefix_counts": {"审计": 2, "数据": 2},
                        "prefix_missing": ["m1", "m2"], "prefix_unknown": ["k1"],
                        "prefix_scope_invalid": ["s1", "s2"],
                        "generated_missing_script": ["g1"],
                    },
                    "runbook": {
                        "missing": ["m"], "ghost": ["g1", "g2"],
                        "role_mismatch": ["r1", "r2", "r3"],
                        "prose_mentioned": ["p1", "p2", "p3", "p4"],
                        "prose_only": ["o1", "o2", "o3", "o4", "o5"],
                    },
                },
                "data/leveling_budget_report.json": {
                    "checked_strict": 2, "error_count": 0, "errors": [],
                    "variant_count": 1, "variants": [["h", "d", {}]],
                },
                "data/skill_plan_audit.json": {
                    "checked": 3, "strict_convention": 2, "legacy_convention": 1,
                    "legacy_heroes": ["l"], "data_gaps": [{"hero": "h", "skill": "s"}],
                    "errors": [],
                    "warnings": [{"hero": "w", "check": "c", "detail": "d"}],
                    "counts": {"heroes": 4, "plans": 3},
                },
            }
            _ccx_ss_533 = {"ok": True, "suite_total": 7, "case_total": 245}
            _ccx_base_533 = _closing_counts_crosscheck_issues(
                _ccx_counts_533, _ccx_reports_533, _ccx_ss_533)

            def _ccx_mut_533(fn):
                _c = json.loads(json.dumps(_ccx_counts_533))
                _r = json.loads(json.dumps(_ccx_reports_533))
                _s = json.loads(json.dumps(_ccx_ss_533))
                fn(_c, _r, _s)
                return " ".join(_closing_counts_crosscheck_issues(_c, _r, _s))

            _ccx_cases_533 = (
                (lambda c, r, s: c.__setitem__("count_claims", 2),
                 "count_claims 须与 count_claim_report.claim_count 一致"),
                (lambda c, r, s: c.__setitem__("count_claims_untagged", 0),
                 "count_claims_untagged 须与 count_claim_report.counts.UNTAGGED 一致"),
                (lambda c, r, s: c.__setitem__("count_claims_unresolved", 0),
                 "count_claims_unresolved 须与 count_claim_report.unresolved 长度 一致"),
                (lambda c, r, s: c.__setitem__("page_freshness_leaves", 4),
                 "page_freshness_leaves 须与 page_freshness_report.leaf_count 一致"),
                (lambda c, r, s: c.__setitem__("page_freshness_site_copy_same", False),
                 "page_freshness_site_copy_same 须与 page_freshness_report.site_copy.same 一致"),
                (lambda c, r, s: r["data/page_freshness_report.json"]["site_copy"]["extras_detail"][0].__setitem__("kind", "orphan"),
                 "page_freshness_site_extras_shadow 须与"),
                (lambda c, r, s: r["data/script_inventory_report.json"]["data"]["undocumented"].append("x2"),
                 "data_inventory_undocumented 须与 script_inventory_report.data.undocumented 长度 一致"),
                (lambda c, r, s: r["data/script_inventory_report.json"]["annotations"]["prefix_unknown"].append("k2"),
                 "annotations_prefix_invalid 须与 annotations.prefix_missing + prefix_unknown 长度 一致"),
                (lambda c, r, s: r["data/script_inventory_report.json"]["runbook"]["ghost"].pop(),
                 "runbook_ghost 须与 runbook.ghost 长度 一致"),
                (lambda c, r, s: s.__setitem__("case_total", 244),
                 "selftest_summary_cases 须与 selftest_summary_report.case_total 一致"),
            )
            _ok_533 = not _ccx_base_533
            if _ccx_base_533:
                print("quality_audit: selftest round533 base counts rejected %s"
                      % (" | ".join(_ccx_base_533)[:240]))
            for _mut, _expect in _ccx_cases_533:
                _joined = _ccx_mut_533(_mut)
                if _expect not in _joined:
                    _ok_533 = False
                    print("quality_audit: selftest round533 miss %s -> %s" % (_expect, _joined[:240]))
            closing_counts_crosscheck_ok_533 = _ok_533
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round533 error %s: %s" % (type(_e).__name__, _e))
        record("closing-counts-crosscheck-rejects-ten-drifts", closing_counts_crosscheck_ok_533)

        closing_counts_audit_reports_ok_534 = False
        try:
            _ccx_counts_534 = json.loads(json.dumps(_ccx_counts_533))
            _ccx_counts_534.update({
                "skill_plan_audit_checked": 3, "skill_plan_audit_strict": 2,
                "skill_plan_audit_legacy": 1, "skill_plan_audit_data_gaps": 1,
                "skill_plan_audit_errors": 0, "skill_plan_audit_warnings": 1,
                "skill_plan_audit_plans": 3,
                "leveling_budget_checked_strict": 2, "leveling_budget_errors": 0,
                "leveling_budget_variants": 1,
            })
            _ccx_reports_534 = json.loads(json.dumps(_ccx_reports_533))
            _ccx_reports_534["data/leveling_budget_report.json"] = {
                "checked_strict": 2, "error_count": 0, "errors": [],
                "variant_count": 1, "variants": [["h", "d", {}]],
            }
            _ccx_reports_534["data/skill_plan_audit.json"] = {
                "checked": 3, "strict_convention": 2, "legacy_convention": 1,
                "legacy_heroes": ["l"],
                "data_gaps": [{"hero": "h", "skill": "s"}],
                "errors": [],
                "warnings": [{"hero": "w", "check": "c", "detail": "d"}],
                "counts": {"heroes": 4, "plans": 3},
            }
            _ccx_ss_534 = _ccx_ss_533
            _ccx_base_534 = _closing_counts_crosscheck_issues(
                _ccx_counts_534, _ccx_reports_534, _ccx_ss_534)

            def _ccx_mut_534(fn):
                _c = json.loads(json.dumps(_ccx_counts_534))
                _r = json.loads(json.dumps(_ccx_reports_534))
                fn(_c, _r)
                return " ".join(_closing_counts_crosscheck_issues(_c, _r, _ccx_ss_534))

            _ccx_cases_534 = (
                (lambda c, r: c.__setitem__("skill_plan_audit_checked", 2),
                 "skill_plan_audit_checked 须与 skill_plan_audit.checked 一致"),
                (lambda c, r: c.__setitem__("skill_plan_audit_strict", 1),
                 "skill_plan_audit_strict 须与 skill_plan_audit.strict_convention 一致"),
                (lambda c, r: c.__setitem__("skill_plan_audit_legacy", 0),
                 "skill_plan_audit_legacy 须与 skill_plan_audit.legacy_convention 一致"),
                (lambda c, r: c.__setitem__("skill_plan_audit_data_gaps", 0),
                 "skill_plan_audit_data_gaps 须与 skill_plan_audit.data_gaps 长度 一致"),
                (lambda c, r: c.__setitem__("skill_plan_audit_errors", 1),
                 "skill_plan_audit_errors 须与 skill_plan_audit.errors 长度 一致"),
                (lambda c, r: c.__setitem__("skill_plan_audit_warnings", 0),
                 "skill_plan_audit_warnings 须与 skill_plan_audit.warnings 长度 一致"),
                (lambda c, r: c.__setitem__("skill_plan_audit_plans", 2),
                 "skill_plan_audit_plans 须与 skill_plan_audit.counts.plans 一致"),
                (lambda c, r: c.__setitem__("leveling_budget_checked_strict", 1),
                 "leveling_budget_checked_strict 须与 leveling_budget_report.checked_strict 一致"),
                (lambda c, r: c.__setitem__("leveling_budget_errors", 1),
                 "leveling_budget_errors 须与 leveling_budget_report.error_count 一致"),
                (lambda c, r: c.__setitem__("leveling_budget_variants", 0),
                 "leveling_budget_variants 须与 leveling_budget_report.variant_count 一致"),
                (lambda c, r: (c.__setitem__("skill_plan_audit_checked", 4),
                               r["data/skill_plan_audit.json"].__setitem__("checked", 4)),
                 "skill_plan_audit.checked 须等于 strict_convention + legacy_convention"),
                (lambda c, r: (c.__setitem__("skill_plan_audit_plans", 2),
                               r["data/skill_plan_audit.json"]["counts"].__setitem__("plans", 2)),
                 "skill_plan_audit.counts.plans 须等于 checked"),
                (lambda c, r: (c.__setitem__("leveling_budget_errors", 1),
                               r["data/leveling_budget_report.json"].__setitem__("error_count", 1)),
                 "leveling_budget_report.error_count 须等于 errors 长度"),
                (lambda c, r: (c.__setitem__("leveling_budget_variants", 2),
                               r["data/leveling_budget_report.json"].__setitem__("variant_count", 2)),
                 "leveling_budget_report.variant_count 须等于 variants 长度"),
                (lambda c, r: (c.__setitem__("leveling_budget_checked_strict", 1),
                               r["data/leveling_budget_report.json"].__setitem__("checked_strict", 1)),
                 "leveling_budget_report.checked_strict 须等于 skill_plan_audit.strict_convention"),
                (lambda c, r: r.pop("data/skill_plan_audit.json"),
                 "缺少实时报告 data/skill_plan_audit.json"),
                (lambda c, r: r.pop("data/leveling_budget_report.json"),
                 "缺少实时报告 data/leveling_budget_report.json"),
            )
            _ok_534 = not _ccx_base_534
            if _ccx_base_534:
                print("quality_audit: selftest round534 base counts rejected %s"
                      % (" | ".join(_ccx_base_534)[:240]))
            for _mut, _expect in _ccx_cases_534:
                _joined = _ccx_mut_534(_mut)
                if _expect not in _joined:
                    _ok_534 = False
                    print("quality_audit: selftest round534 miss %s -> %s"
                          % (_expect, _joined[:240]))
            closing_counts_audit_reports_ok_534 = _ok_534
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round534 error %s: %s" % (type(_e).__name__, _e))
        record("closing-counts-crosscheck-audit-reports-rejects-seventeen-drifts",
               closing_counts_audit_reports_ok_534)

        closing_counts_prefix_ok_538 = False
        try:
            _ccx_counts_538 = json.loads(json.dumps(_ccx_counts_534))
            _ccx_reports_538 = json.loads(json.dumps(_ccx_reports_534))
            _ccx_ss_538 = json.loads(json.dumps(_ccx_ss_534))
            _ccx_base_538 = _closing_counts_crosscheck_issues(
                _ccx_counts_538, _ccx_reports_538, _ccx_ss_538)

            def _ccx_mut_538(fn):
                _c = json.loads(json.dumps(_ccx_counts_538))
                _r = json.loads(json.dumps(_ccx_reports_538))
                _s = json.loads(json.dumps(_ccx_ss_538))
                fn(_c, _r, _s)
                return " ".join(_closing_counts_crosscheck_issues(_c, _r, _s))

            def _pcx_538(c, r, s):
                return r["data/script_inventory_report.json"]["annotations"]["prefix_counts"]

            def _pcx_anno_538(c, r, s):
                return r["data/script_inventory_report.json"]["annotations"]

            def _pcx_scope_over_538(c, r, s):
                a = r["data/script_inventory_report.json"]["annotations"]
                a["prefix_scope_invalid"] = ["s1", "s2", "s3", "s4", "s5"]
                c["annotations_prefix_scope_invalid"] = 5

            def _pcx_prefixed_bad_538(c, r, s):
                a = r["data/script_inventory_report.json"]["annotations"]
                a["prefixed"] = -1
                c["annotations_prefixed"] = -1

            _ccx_cases_538 = (
                (lambda c, r, s: _pcx_anno_538(c, r, s).pop("prefix_counts"),
                 "annotations.prefix_counts 须为对象"),
                (lambda c, r, s: _pcx_anno_538(c, r, s).__setitem__("prefix_counts", []),
                 "annotations.prefix_counts 须为对象"),
                (lambda c, r, s: _pcx_538(c, r, s).__setitem__("审计", 0),
                 "annotations.prefix_counts 每项计数须为正整数"),
                (lambda c, r, s: _pcx_538(c, r, s).__setitem__("审计", -1),
                 "annotations.prefix_counts 每项计数须为正整数"),
                (lambda c, r, s: _pcx_538(c, r, s).__setitem__("审计", True),
                 "annotations.prefix_counts 每项计数须为正整数"),
                (lambda c, r, s: _pcx_538(c, r, s).__setitem__("审计", "2"),
                 "annotations.prefix_counts 每项计数须为正整数"),
                (lambda c, r, s: _pcx_538(c, r, s).clear(),
                 "annotations.prefix_counts 之和须等于 annotations.prefixed"),
                (lambda c, r, s: _pcx_538(c, r, s).__setitem__("数据", 1),
                 "annotations.prefix_counts 之和须等于 annotations.prefixed"),
                (lambda c, r, s: (r["data/script_inventory_report.json"]["annotations"].__setitem__("prefixed", 3),
                                  c.__setitem__("annotations_prefixed", 3)),
                 "annotations.prefix_counts 之和须等于 annotations.prefixed"),
                (_pcx_prefixed_bad_538, "annotations.prefixed 须为非负整数"),
                (lambda c, r, s: c.__setitem__("annotations_prefixed", 3),
                 "annotations_prefixed 须与 annotations.prefixed 一致"),
                (_pcx_scope_over_538, "annotations.prefix_scope_invalid 长度须不得超过 annotations_prefixed"),
            )
            _ok_538 = not _ccx_base_538
            if _ccx_base_538:
                print("quality_audit: selftest round538 base prefix_counts rejected %s"
                      % (" | ".join(_ccx_base_538)[:240]))
            for _mut, _expect in _ccx_cases_538:
                _joined = _ccx_mut_538(_mut)
                if _expect not in _joined:
                    _ok_538 = False
                    print("quality_audit: selftest round538 miss %s -> %s"
                          % (_expect, _joined[:240]))
            closing_counts_prefix_ok_538 = _ok_538
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round538 error %s: %s" % (type(_e).__name__, _e))
        record("closing-counts-crosscheck-prefix-counts-rejects-twelve-drifts",
               closing_counts_prefix_ok_538)

        stats_curated_asof_ok_539 = False
        try:
            _ms_539 = json.loads(json.dumps(_ms_532))
            _ps_539 = json.loads(json.dumps(_ps_532))
            _st_base_539 = _stats_source_contract_issues(_ms_539, _ps_539, _hdoc_532)

            def _st_mut_539(fn):
                _m = json.loads(json.dumps(_ms_539))
                _p = json.loads(json.dumps(_ps_539))
                fn(_m, _p)
                return " ".join(_stats_source_contract_issues(_m, _p, _hdoc_532))

            def _asof_539(m, p):
                return m["validation"]

            _ts_err = "curated_matchups_as_of 须为 YYYY-MM-DD HH:MM 有效时间戳"
            _st_cases_539 = (
                (lambda m, p: _asof_539(m, p).pop("curated_matchups_as_of"), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", ""), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", "2026-01-01"), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", "2026/01/01 00:00"), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", "2026-13-01 00:00"), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", "2026-02-30 00:00"), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", "2026-01-01 24:00"), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", 20260101), _ts_err),
                (lambda m, p: _asof_539(m, p).__setitem__("curated_matchups_as_of", "2026-01-01 00:01"),
                 "curated_matchups_as_of 须等于 meta.fetched_at"),
                (lambda m, p: m["meta"].__setitem__("fetched_at", "2026-02-30 00:00"),
                 "meta.fetched_at 须为 YYYY-MM-DD HH:MM 有效时间戳"),
            )
            _ok_539 = not _st_base_539
            if _st_base_539:
                print("quality_audit: selftest round539 base curated_as_of rejected %s"
                      % (" | ".join(_st_base_539)[:240]))
            for _mut, _expect in _st_cases_539:
                _joined = _st_mut_539(_mut)
                if _expect not in _joined:
                    _ok_539 = False
                    print("quality_audit: selftest round539 miss %s -> %s"
                          % (_expect, _joined[:240]))
            stats_curated_asof_ok_539 = _ok_539
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round539 error %s: %s" % (type(_e).__name__, _e))
        record("stats-source-contract-curated-asof-rejects-ten-drifts",
               stats_curated_asof_ok_539)

        stats_disclosure_ok_540 = False
        try:
            _ms_540 = json.loads(json.dumps(_ms_532))
            _ps_540 = json.loads(json.dumps(_ps_532))
            _st_base_540 = _stats_source_contract_issues(_ms_540, _ps_540, _hdoc_532)

            def _st_mut_540(fn):
                _m = json.loads(json.dumps(_ms_540))
                _p = json.loads(json.dumps(_ps_540))
                fn(_m, _p)
                return " ".join(_stats_source_contract_issues(_m, _p, _hdoc_532))

            def _meta_540(m, p):
                return m["meta"]

            _patch_err_540 = "meta.patch 须保持 pending"
            _src_err_540 = "meta.source 须明确 OpenDota 公开聚合且非对手个人资料"
            _cav_arr_err_540 = "meta.caveats 须为非空字符串列表"
            _weak_err_540 = "meta.caveats 须保留样本量偏小与 delta 弱证据声明"
            _pending_err_540 = "meta.caveats 须保留补丁归属未核实（patch pending）声明"
            _st_cases_540 = (
                (lambda m, p: _meta_540(m, p).__setitem__("title", ""),
                 "meta.title 须为非空字符串"),
                (lambda m, p: _meta_540(m, p).__setitem__("description", " "),
                 "meta.description 须为非空字符串"),
                (lambda m, p: _meta_540(m, p).__setitem__("patch", "7.42a"), _patch_err_540),
                (lambda m, p: _meta_540(m, p).pop("patch"), _patch_err_540),
                (lambda m, p: _meta_540(m, p).__setitem__("source", ""),
                 "meta.source 须为非空公开来源说明"),
                (lambda m, p: _meta_540(m, p).__setitem__(
                    "source", _meta_540(m, p)["source"].replace("，非对手个人资料", "")), _src_err_540),
                (lambda m, p: _meta_540(m, p).__setitem__(
                    "method", _meta_540(m, p)["method"].replace("delta=raw-baseline", "delta=raw")),
                 "meta.method 须写明 raw=wins/games_played、baseline 与 delta=raw-baseline 口径"),
                (lambda m, p: _meta_540(m, p).__setitem__("caveats", "不是数组"), _cav_arr_err_540),
                (lambda m, p: _meta_540(m, p).__setitem__("caveats", []), _cav_arr_err_540),
                (lambda m, p: _meta_540(m, p)["caveats"].__setitem__(0, "  "), _cav_arr_err_540),
                (lambda m, p: _meta_540(m, p)["caveats"].__setitem__(1, _meta_540(m, p)["caveats"][0]),
                 "meta.caveats 条目不得重复"),
                (lambda m, p: _meta_540(m, p)["caveats"].__setitem__(
                    0, "样本量普遍偏小，delta 只能作为参考"), _weak_err_540),
                (lambda m, p: _meta_540(m, p)["caveats"].__setitem__(
                    1, "全分段公开比赛聚合，非顶级局"), _pending_err_540),
            )
            _ok_540 = not _st_base_540
            if _st_base_540:
                print("quality_audit: selftest round540 base disclosure rejected %s"
                      % (" | ".join(_st_base_540)[:240]))
            for _mut, _expect in _st_cases_540:
                _joined = _st_mut_540(_mut)
                if _expect not in _joined:
                    _ok_540 = False
                    print("quality_audit: selftest round540 miss %s -> %s"
                          % (_expect, _joined[:240]))
            stats_disclosure_ok_540 = _ok_540
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round540 error %s: %s" % (type(_e).__name__, _e))
        record("stats-source-contract-matchup-disclosure-rejects-thirteen-drifts",
               stats_disclosure_ok_540)

        stats_patch_disclosure_ok_541 = False
        try:
            _ms_541 = json.loads(json.dumps(_ms_532))
            _ps_541 = json.loads(json.dumps(_ps_532))
            _st_base_541 = _stats_source_contract_issues(_ms_541, _ps_541, _hdoc_532)

            def _st_mut_541(fn):
                _m = json.loads(json.dumps(_ms_541))
                _p = json.loads(json.dumps(_ps_541))
                fn(_m, _p)
                return " ".join(_stats_source_contract_issues(_m, _p, _hdoc_532))

            def _pm_541(m, p):
                return p["meta"]

            _src_err_541 = "patch_stats: meta.source 须明确 OpenDota 公开统计来源"
            _pair_err_541 = "patch_stats: meta.patch 与 mechanism_patch 须为非空且 patch 为 mechanism_patch 的字母后缀变体"
            _note_err_541 = (
                "patch_stats: meta.patch_note 须写明 OpenDota match_patch 只标机制版本，并说明窗口覆盖两版本混合样本")
            _cav_err_541 = "patch_stats: meta.caveats 须为非空字符串列表"
            _mix_err_541 = "patch_stats: meta.caveats 须保留混合样本、不能声称纯补丁与机制层未回填声明"
            _st_cases_541 = (
                (lambda m, p: _pm_541(m, p).__setitem__("title", ""),
                 "patch_stats: meta.title 须为非空字符串"),
                (lambda m, p: _pm_541(m, p).__setitem__("description", " "),
                 "patch_stats: meta.description 须为非空字符串"),
                (lambda m, p: _pm_541(m, p).__setitem__("source", ""),
                 "patch_stats: meta.source 须为非空公开来源说明"),
                (lambda m, p: _pm_541(m, p).__setitem__(
                    "source", _pm_541(m, p)["source"].replace("公开", "")), _src_err_541),
                (lambda m, p: _pm_541(m, p).__setitem__("source_url", "https://example.com/heroStats"),
                 "patch_stats: meta.source_url 须为 https://api.opendota.com/api/heroStats"),
                (lambda m, p: _pm_541(m, p).__setitem__("fetched_at", "2026-02-30 00:00"),
                 "patch_stats: meta.fetched_at 须为 YYYY-MM-DD HH:MM 有效时间戳"),
                (lambda m, p: _pm_541(m, p).__setitem__("patch", "7.42"), _pair_err_541),
                (lambda m, p: _pm_541(m, p).pop("mechanism_patch"), _pair_err_541),
                (lambda m, p: _pm_541(m, p).__setitem__("patch_purity", "pure"),
                 "patch_stats: meta.patch_purity 须保持 mixed（补丁窗口为混合样本）"),
                (lambda m, p: _pm_541(m, p).__setitem__("patch_note", ""), _note_err_541),
                (lambda m, p: _pm_541(m, p).__setitem__(
                    "patch_note", _pm_541(m, p)["patch_note"].replace("只标 ", "")), _note_err_541),
                (lambda m, p: _pm_541(m, p).__setitem__(
                    "patch_note", _pm_541(m, p)["patch_note"].replace("混合样本", "纯 7.42a 样本")),
                 _note_err_541),
                (lambda m, p: _pm_541(m, p).__setitem__("patch_released", "2026/11/25"),
                 "patch_stats: meta.patch_released 须为 YYYY-MM-DD 有效日期"),
                (lambda m, p: _pm_541(m, p).__setitem__("patch_released", "2026-01-02"),
                 "patch_stats: meta.patch_released 不得晚于 meta.fetched_at 日期"),
                (lambda m, p: _pm_541(m, p).__setitem__("caveats", "不是数组"), _cav_err_541),
                (lambda m, p: _pm_541(m, p)["caveats"].__setitem__(1, _pm_541(m, p)["caveats"][0]),
                 "patch_stats: meta.caveats 条目不得重复"),
                (lambda m, p: _pm_541(m, p)["caveats"].__setitem__(
                    1, "7.42a 与 7.42 混合样本，机制层仍是 7.42，7.42a 的逐项数值改动未回填。"),
                 _mix_err_541),
                (lambda m, p: _pm_541(m, p)["caveats"].__setitem__(
                    1, "7.42a 与 7.42 混合样本，不能声称纯 7.42a；数值改动未回填。"),
                 _mix_err_541),
            )
            _ok_541 = not _st_base_541
            if _st_base_541:
                print("quality_audit: selftest round541 base patch disclosure rejected %s"
                      % (" | ".join(_st_base_541)[:240]))
            for _mut, _expect in _st_cases_541:
                _joined = _st_mut_541(_mut)
                if _expect not in _joined:
                    _ok_541 = False
                    print("quality_audit: selftest round541 miss %s -> %s"
                          % (_expect, _joined[:240]))
            stats_patch_disclosure_ok_541 = _ok_541
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round541 error %s: %s" % (type(_e).__name__, _e))
        record("stats-source-contract-patch-disclosure-rejects-eighteen-drifts",
               stats_patch_disclosure_ok_541)

        # 第542轮：page_freshness_report 页面/副本自洽契约——身份常量、通过分支正分母、
        # site_copy 十键布局下 same 与指纹的双向等价、八键无 repo 布局的 same=false 约束。
        page_identity_ok_542 = True
        try:
            _pg_base_542 = sem_copy("data/page_freshness_report.json")
            _pg_base_issues_542 = _closing_report_semantics(
                "data/page_freshness_report.json", _pg_base_542)
            if _pg_base_issues_542:
                page_identity_ok_542 = False
                print("quality_audit: selftest round542 base rejected %s"
                      % (" | ".join(_pg_base_issues_542)[:240]))
            _pg_stale_542 = sem_copy("data/page_freshness_report.json")
            _pg_stale_542["site_copy"]["repo_sha256"] = "b" * 64
            _pg_stale_542["site_copy"]["same"] = False
            _pg_stale_issues_542 = _closing_report_semantics(
                "data/page_freshness_report.json", _pg_stale_542)
            if _pg_stale_issues_542:
                page_identity_ok_542 = False
                print("quality_audit: selftest round542 stale branch rejected %s"
                      % (" | ".join(_pg_stale_issues_542)[:240]))
            _pg_norepo_542 = sem_copy("data/page_freshness_report.json")
            _sc_norepo_542 = _pg_norepo_542["site_copy"]
            _sc_norepo_542.pop("repo_sha256")
            _sc_norepo_542.pop("repo_bytes")
            _sc_norepo_542["same"] = False
            _pg_norepo_issues_542 = _closing_report_semantics(
                "data/page_freshness_report.json", _pg_norepo_542)
            if _pg_norepo_issues_542:
                page_identity_ok_542 = False
                print("quality_audit: selftest round542 no-repo branch rejected %s"
                      % (" | ".join(_pg_norepo_issues_542)[:240]))

            def _pg_mut_542(fn):
                _d = json.loads(json.dumps(_pg_base_542))
                fn(_d)
                return " ".join(_closing_report_semantics(
                    "data/page_freshness_report.json", _d))

            def _pg_norepo_mut_542(fn):
                _d = json.loads(json.dumps(_pg_norepo_542))
                fn(_d)
                return " ".join(_closing_report_semantics(
                    "data/page_freshness_report.json", _d))

            _ident_err_542 = "generated_by/page/ignored 须为固定身份常量"
            _path_err_542 = "path/dir 须为固定发布副本相对路径常量"
            _same_false_err_542 = "same 为假时 site 与 repo 指纹须至少一项不同"
            _norepo_false_err_542 = "无 repo 指纹时须为 false（仓库页缺失分支）"
            _st_cases_542 = (
                (lambda d: d.__setitem__("generated_by", "scripts/other.py"), _ident_err_542),
                (lambda d: d.__setitem__("page", "docs/other.html"), _ident_err_542),
                (lambda d: d.__setitem__("ignored", ["meta/generated_at", "x"]), _ident_err_542),
                (lambda d: d.__setitem__("top_keys", 0), "页面通过时 top_keys 与 leaf_count 须为正整数"),
                (lambda d: d.__setitem__("leaf_count", 0), "页面通过时 top_keys 与 leaf_count 须为正整数"),
                (lambda d: d.__setitem__("page_chars", 0), "页面通过时 page_chars 须为正整数且必须存在"),
                (lambda d: d.pop("page_chars"), "页面通过时 page_chars 须为正整数且必须存在"),
                (lambda d: d["site_copy"].__setitem__("path", "other/index.html"), _path_err_542),
                (lambda d: d["site_copy"].__setitem__("dir", "other"), _path_err_542),
                (lambda d: (d["site_copy"].__setitem__("repo_sha256", "bb"),
                            d["site_copy"].__setitem__("same", False)),
                 "site_copy.repo_sha256 须为 64 位小写十六进制"),
                (lambda d: (d["site_copy"].__setitem__("repo_bytes", -1),
                            d["site_copy"].__setitem__("same", False)),
                 "site_copy.repo_bytes 须为非负整数"),
                (lambda d: d["site_copy"].__setitem__("same", False), _same_false_err_542),
                (lambda d: d["site_copy"].__setitem__("repo_sha256", "b" * 64),
                 "same 为真时 site_sha256 须等于 repo_sha256"),
                (lambda d: d["site_copy"].__setitem__("repo_bytes", 11),
                 "same 为真时 site_bytes 须等于 repo_bytes"),
                (lambda d: (d["site_copy"].__setitem__("repo_sha256", ""),
                            d["site_copy"].__setitem__("same", False)),
                 "site_copy.repo_sha256 须为非空字符串"),
                (lambda d: (d["site_copy"].__setitem__("repo_bytes", None),
                            d["site_copy"].__setitem__("same", False)),
                 "site_copy.repo_bytes 须为非负整数"),
                (lambda d: (d["site_copy"].__setitem__("site_bytes", -1),
                            d["site_copy"].__setitem__("same", False)),
                 "site_copy.site_bytes 须为非负整数"),
            )
            for _mut, _expect in _st_cases_542:
                _joined = _pg_mut_542(_mut)
                if _expect not in _joined:
                    page_identity_ok_542 = False
                    print("quality_audit: selftest round542 miss %s -> %s"
                          % (_expect, _joined[:240]))
            for _mut, _expect in (
                (lambda d: d["site_copy"].__setitem__("same", True), _norepo_false_err_542),
                (lambda d: d["site_copy"].__setitem__("same", None), _norepo_false_err_542),
            ):
                _joined = _pg_norepo_mut_542(_mut)
                if _expect not in _joined:
                    page_identity_ok_542 = False
                    print("quality_audit: selftest round542 no-repo miss %s -> %s"
                          % (_expect, _joined[:240]))
        except Exception as _e:  # noqa: BLE001
            page_identity_ok_542 = False
            print("quality_audit: selftest round542 error %s: %s" % (type(_e).__name__, _e))
        record("closing-semantics-page-freshness-identity-and-same-branch-rejects-nineteen-drifts",
               page_identity_ok_542)

        # 第543轮：selftest_summary_report 键序、逐套键序、has_cases/cases 守恒与非负 returncode，
        # 以及 ok=true 必须七套全部有 cases 的全部汇总与失败分支正反例。
        summary_contract_ok_543 = True
        try:
            _ss_base_543 = json.load(open(os.path.join(D, "selftest_summary_report.json"), encoding="utf-8"))
            _ss_base_issues_543 = _selftest_summary_problems(_ss_base_543)
            if _ss_base_issues_543:
                summary_contract_ok_543 = False
                print("quality_audit: selftest round543 base rejected %s"
                      % (" | ".join(_ss_base_issues_543)[:240]))
            _ss_fail_543 = json.loads(json.dumps(_ss_base_543))
            _ss_row0_543 = _ss_fail_543["suites"][0]
            _ss_row0_cp_543 = _ss_row0_543["cases_passed"]
            _ss_row0_ct_543 = _ss_row0_543["cases_total"]
            _ss_row0_543["has_cases"] = False
            _ss_row0_543["cases_passed"] = 0
            _ss_row0_543["cases_total"] = 0
            _ss_row0_543["returncode"] = 2
            _ss_fail_543["suite_passed"] -= 1
            _ss_fail_543["case_passed"] -= _ss_row0_cp_543
            _ss_fail_543["case_total"] -= _ss_row0_ct_543
            _ss_fail_543["case_suites"] -= 1
            _ss_fail_543["ok"] = False
            _ss_fail_issues_543 = _selftest_summary_problems(_ss_fail_543)
            if _ss_fail_issues_543:
                summary_contract_ok_543 = False
                print("quality_audit: selftest round543 failure branch rejected %s"
                      % (" | ".join(_ss_fail_issues_543)[:240]))

            def _ss_mut_543(fn, base=None):
                _d = json.loads(json.dumps(_ss_base_543 if base is None else base))
                fn(_d)
                return " ".join(_selftest_summary_problems(_d))

            def _ss_reorder_top_543(d):
                _rt = d.pop("readonly_total")
                _ok = d.pop("ok")
                d["ok"] = _ok
                d["readonly_total"] = _rt

            _top_order_err_543 = "顶层键集与顺序须恰为 generated_by/suites/suite_passed/suite_total/case_passed/case_total/case_suites/readonly_unchanged/readonly_total/ok"
            _row_order_err_543 = "suites[0] 键集与顺序须恰为 name/cases_passed/cases_total/has_cases/returncode"
            _ok_formula_err_543 = "ok 与套件、用例、只读计数不一致"
            _st_cases_543 = (
                (lambda d: d.__setitem__("extra", 1), _top_order_err_543),
                (_ss_reorder_top_543, _top_order_err_543),
                (lambda d: d.pop("ok"), "缺少字段 ok"),
                (lambda d: d["suites"][0].pop("returncode"), "suites[0] 缺少字段"),
                (lambda d: d["suites"][0].__setitem__("extra", 1), _row_order_err_543),
                (lambda d: d["suites"][0].__setitem__("name", d["suites"][0].pop("name")),
                 _row_order_err_543),
                (lambda d: d["suites"][0].__setitem__("has_cases", False),
                 "suites[0] has_cases 为假时 cases 计数须为 0"),
                (lambda d: (d["suites"][0].__setitem__("cases_passed", 0),
                            d["suites"][0].__setitem__("cases_total", 0)),
                 "suites[0] has_cases 为真时 cases_total 须为正整数"),
                (lambda d: d["suites"][0].__setitem__("returncode", -1),
                 "suites[0] returncode 须为非负整数"),
                (lambda d: d["suites"][0].__setitem__("returncode", "0"),
                 "suites[0] returncode 非整数"),
                (lambda d: d["suites"][0].__setitem__("has_cases", "yes"),
                 "suites[0] has_cases 非布尔"),
                (lambda d: d["suites"][1].__setitem__("name", d["suites"][0]["name"]),
                 "name 重复"),
                (lambda d: d["suites"][0].__setitem__("name", ""), "name 非法"),
                (lambda d: d["suites"][0].__setitem__("cases_passed", 20),
                 "suites[0] cases 计数非法"),
                (lambda d: d.__setitem__("suites", {}), "suites 不是数组"),
                (lambda d: d.__setitem__("ok", False), _ok_formula_err_543),
                (lambda d: (d.__setitem__("readonly_total", 0),
                            d.__setitem__("readonly_unchanged", 0)), _ok_formula_err_543),
            )
            for _mut, _expect in _st_cases_543:
                _joined_543 = _ss_mut_543(_mut)
                if _expect not in _joined_543:
                    summary_contract_ok_543 = False
                    print("quality_audit: selftest round543 miss %s -> %s"
                          % (_expect, _joined_543[:240]))
            _joined_ok_543 = _ss_mut_543(lambda d: d.__setitem__("ok", True), base=_ss_fail_543)
            if _ok_formula_err_543 not in _joined_ok_543:
                summary_contract_ok_543 = False
                print("quality_audit: selftest round543 miss %s -> %s"
                      % (_ok_formula_err_543, _joined_ok_543[:240]))
        except Exception as _e:  # noqa: BLE001
            summary_contract_ok_543 = False
            print("quality_audit: selftest round543 error %s: %s" % (type(_e).__name__, _e))
        record("selftest-summary-keys-has-cases-and-ok-branch-rejects-eighteen-drifts",
               summary_contract_ok_543)

        # 第544轮：selftest_summary_report 固定七套名单与顺序、以及只读哨兵总数固定 8 的只读契约。
        summary_roster_ok_544 = True
        try:
            _ss_base_544 = json.load(open(os.path.join(D, "selftest_summary_report.json"), encoding="utf-8"))
            _roster_err_544 = ("套件名单与顺序须恰为 check_script_inventory/check_count_claims/"
                               "audit_skill_plans/check_leveling_budget/check_page_freshness/"
                               "sync_site/quality_audit")
            _roster_issues_544 = _selftest_summary_problems(_ss_base_544)
            if _roster_issues_544:
                summary_roster_ok_544 = False
                print("quality_audit: selftest round544 base rejected %s"
                      % (" | ".join(_roster_issues_544)[:240]))

            def _recalc_544(d):
                _ss = d.get("suites")
                if not isinstance(_ss, list):
                    _ss = []
                _rows = [r for r in _ss if isinstance(r, dict)]
                d["suite_total"] = len(_ss)
                d["suite_passed"] = sum(1 for r in _rows if r.get("returncode") == 0)
                d["case_passed"] = sum(r.get("cases_passed", 0) for r in _rows
                                       if _is_int_not_bool(r.get("cases_passed")))
                d["case_total"] = sum(r.get("cases_total", 0) for r in _rows
                                      if _is_int_not_bool(r.get("cases_total")))
                d["case_suites"] = sum(1 for r in _rows if r.get("has_cases") is True)
                _ru, _rt = d.get("readonly_unchanged"), d.get("readonly_total")
                _ints = _is_int_not_bool(_ru) and _is_int_not_bool(_rt)
                d["ok"] = (
                    bool(_ss) and _ints and _rt > 0 and _ru == _rt
                    and d["suite_passed"] == len(_ss)
                    and d["case_passed"] == d["case_total"]
                    and d["case_suites"] == len(_ss)
                )

            _ss_fail_544 = json.loads(json.dumps(_ss_base_544))
            _r0_544 = _ss_fail_544["suites"][0]
            _r0_cp_544 = _r0_544["cases_passed"]
            _r0_ct_544 = _r0_544["cases_total"]
            _r0_544["has_cases"] = False
            _r0_544["cases_passed"] = 0
            _r0_544["cases_total"] = 0
            _r0_544["returncode"] = 2
            _ss_fail_544["suite_passed"] -= 1
            _ss_fail_544["case_passed"] -= _r0_cp_544
            _ss_fail_544["case_total"] -= _r0_ct_544
            _ss_fail_544["case_suites"] -= 1
            _ss_fail_544["ok"] = False
            _ss_fail_issues_544 = _selftest_summary_problems(_ss_fail_544)
            if _ss_fail_issues_544:
                summary_roster_ok_544 = False
                print("quality_audit: selftest round544 failure branch rejected %s"
                      % (" | ".join(_ss_fail_issues_544)[:240]))

            def _ss_mut_544(fn, base=None):
                _d = json.loads(json.dumps(_ss_base_544 if base is None else base))
                fn(_d)
                return " ".join(_selftest_summary_problems(_d))

            def _del_last_544(d):
                d["suites"].pop()
                _recalc_544(d)

            def _add_extra_suite_544(d):
                d["suites"].append({"name": "extra", "cases_passed": 1, "cases_total": 1,
                                    "has_cases": True, "returncode": 0})
                _recalc_544(d)

            def _swap_last_two_544(d):
                _a = d["suites"][-1]
                d["suites"][-1] = d["suites"][-2]
                d["suites"][-2] = _a
                _recalc_544(d)

            def _swap_first_last_544(d):
                _a = d["suites"][0]
                d["suites"][0] = d["suites"][-1]
                d["suites"][-1] = _a
                _recalc_544(d)

            def _ro_total_544(val):
                def _f(d):
                    d["readonly_total"] = val
                    d["readonly_unchanged"] = val
                    _recalc_544(d)
                return _f

            def _ro_unchanged_544(val):
                def _f(d):
                    d["readonly_unchanged"] = val
                    _recalc_544(d)
                return _f

            _st_cases_544 = (
                (_del_last_544, _roster_err_544),
                (_add_extra_suite_544, _roster_err_544),
                (_swap_last_two_544, _roster_err_544),
                (_swap_first_last_544, _roster_err_544),
                (lambda d: d["suites"][0].__setitem__("name", "inventory"), _roster_err_544),
                (lambda d: d["suites"][0].__setitem__("name", d["suites"][1]["name"]),
                 _roster_err_544),
                (lambda d: d["suites"].insert(1, json.loads(json.dumps(d["suites"][0]))),
                 _roster_err_544),
                (lambda d: d["suites"].remove(d["suites"][2]), _roster_err_544),
                (_ro_total_544(9), "readonly_total 须为 8"),
                (_ro_total_544(7), "readonly_total 须为 8"),
                (_ro_total_544(0), "readonly_total 须为 8"),
                (_ro_total_544(True), "只读哨兵计数非法"),
                (_ro_total_544("8"), "只读哨兵计数非法"),
                (_ro_unchanged_544(9), "只读哨兵计数非法"),
                (_ro_unchanged_544(-1), "只读哨兵计数非法"),
                (_ro_unchanged_544(True), "只读哨兵计数非法"),
            )
            for _mut, _expect in _st_cases_544:
                _joined_544 = _ss_mut_544(_mut)
                if _expect not in _joined_544:
                    summary_roster_ok_544 = False
                    print("quality_audit: selftest round544 miss %s -> %s"
                          % (_expect, _joined_544[:240]))
        except Exception as _e:  # noqa: BLE001
            summary_roster_ok_544 = False
            print("quality_audit: selftest round544 error %s: %s" % (type(_e).__name__, _e))
        record("selftest-summary-suite-roster-and-readonly-total-rejects-sixteen-drifts",
               summary_roster_ok_544)

        # 第545轮：count_claim_report 的 untagged 跨字段契约（file 六源白名单、path/claim/context 非空、
        # scope 空串或判定类、n 出现在 claim、owner 属 actual、actual 对齐 actual[owner] 且仅自指判定类
        # 可少 1、n 与 actual 不等）与 name_claims 子集守恒（条数不大于 claim_count、按状态计数不大于
        # counts 对应分项）。一条用真实 build_report() 与两个合法夹具（普通/自指判定类）验证零误报，
        # 一条逐一注入十四种跨字段与子集漂移。
        count_untagged_ok_545 = True
        try:
            def _cc_545():
                d545 = sem_copy("data/count_claim_report.json")
                d545["untagged"] = [{
                    "file": "inference", "path": ".inferences[0]", "claim": "820 条定理",
                    "n": 820, "scope": "", "owner": "inferences", "actual": 2,
                    "status": "UNTAGGED", "context": "x",
                }]
                d545["counts"] = {"OK": 1, "SNAPSHOT": 0, "UNTAGGED": 1}
                d545["name_claims"] = [{
                    "path": ".inferences[0].name", "claim": "2 条定理", "n": 2,
                    "owner": "inferences", "actual": 2, "status": "OK",
                }]
                return d545

            if mod_519 is None:
                count_untagged_ok_545 = False
                print("quality_audit: selftest round545 count module unavailable")
            else:
                built_545, _claims_545 = mod_519.build_report()
                real_issues_545 = _closing_report_semantics(
                    "data/count_claim_report.json", built_545)
                legal_issues_545 = _closing_report_semantics(
                    "data/count_claim_report.json", _cc_545())
                scoped_545 = _cc_545()
                scoped_545["actual"]["teamfight.checks"] = 14
                scoped_545["untagged"][0].update({
                    "file": "tactics", "path": ".teamfight.checks[13]",
                    "claim": "999 条判定类 checks", "n": 999, "scope": "判定类",
                    "owner": "teamfight.checks", "actual": 13,
                })
                scoped_545["counts"] = {"OK": 1, "SNAPSHOT": 0, "UNTAGGED": 1}
                scoped_545["name_claims"] = []
                scoped_issues_545 = _closing_report_semantics(
                    "data/count_claim_report.json", scoped_545)
                if real_issues_545 or legal_issues_545 or scoped_issues_545:
                    count_untagged_ok_545 = False
                    print("quality_audit: selftest round545 legal fixture rejected %s"
                          % (" | ".join(real_issues_545 + legal_issues_545
                                        + scoped_issues_545)[:300]))

            def _drift_545(mut):
                d545 = _cc_545()
                mut(d545)
                return " ".join(_closing_report_semantics(
                    "data/count_claim_report.json", d545))

            def _ut_set(key, value):
                def _m(d):
                    d["untagged"][0][key] = value
                return _m

            def _ut_scope_non_self(d):
                d["untagged"][0].update({
                    "scope": "判定类", "owner": "inferences", "actual": 1,
                })

            def _name_add(entry):
                def _m(d):
                    d["name_claims"].append(entry)
                return _m

            def _name_add_three(d):
                d["name_claims"] = d["name_claims"] * 3

            ok_name = {"path": ".inferences[1].name", "claim": "2 条定理", "n": 2,
                       "owner": "inferences", "actual": 2, "status": "OK"}
            snap_name = {"path": ".inferences[1].name", "claim": "3 条定理", "n": 3,
                         "owner": "inferences", "actual": 2, "status": "SNAPSHOT"}
            untagged_name = {"path": ".inferences[1].name", "claim": "3 条定理", "n": 3,
                             "owner": "inferences", "actual": 2, "status": "UNTAGGED"}

            def _name_add_two_untagged(d):
                d["name_claims"].extend([untagged_name, untagged_name])

            _cases_545 = (
                (_ut_set("file", "data/inference.json"),
                 "untagged[0].file 须属六源白名单"),
                (_ut_set("path", ""), "untagged[0].path 须为非空字符串"),
                (_ut_set("claim", ""), "untagged[0].claim 须为非空字符串"),
                (_ut_set("scope", "判定类X"), "untagged[0].scope 须为空串或「判定类」"),
                (_ut_set("context", ""), "untagged[0].context 须为非空字符串"),
                (_ut_set("n", 999), "untagged[0].n claim 原文须出现等于 n 的整数"),
                (_ut_set("owner", "ghost.checks"), "untagged[0].owner 须为 actual 映射里已有的清单名"),
                (_ut_set("actual", 1), "untagged[0].actual 须等于 actual[owner]"),
                (lambda d: d["untagged"][0].update({"n": 2, "claim": "2 条定理"}),
                 "untagged[0].n 须与 actual 不等"),
                (_ut_scope_non_self, "untagged[0].actual 须等于 actual[owner]"),
                (_name_add_three, "name_claims 条数不得大于 claim_count"),
                (_name_add(ok_name), "name_claims 的 OK 条数不得大于 counts.OK"),
                (_name_add(snap_name), "name_claims 的 SNAPSHOT 条数不得大于 counts.SNAPSHOT"),
                (_name_add_two_untagged, "name_claims 的 UNTAGGED 条数不得大于 counts.UNTAGGED"),
            )
            for _mut_545, _expect_545 in _cases_545:
                _joined_545 = _drift_545(_mut_545)
                if _expect_545 not in _joined_545:
                    count_untagged_ok_545 = False
                    print("quality_audit: selftest round545 miss %s -> %s"
                          % (_expect_545, _joined_545[:240]))
        except Exception as _e:  # noqa: BLE001
            count_untagged_ok_545 = False
            print("quality_audit: selftest round545 error %s: %s" % (type(_e).__name__, _e))
        record("count-claim-untagged-cross-field-and-name-subset-rejects-fourteen-drifts",
               count_untagged_ok_545)

        # 第546轮：leveling_budget_report 的变体档位表键序与规范文本契约（档位表键严格字典序升序
        # 且无首尾空白、slug/desc 无首尾空白、desc 的 N 为无前导零 ASCII 数字并允许 0 个）。
        # 一条用真实 build_report()、合法夹具、0 个合法夹具与槽位倒序生成器夹具验证零误报与键序排序，
        # 一条逐一注入六种键序/空白/数字漂移。
        lvl_ord_ok_546 = True
        try:
            def _rich_lvl_546_sorted():
                d546 = sem_copy("data/leveling_budget_report.json")
                d546["variants"] = [
                    ["broodmother", "4档技能 1 个",
                     {"a_skill": 4, "b_skill": 3, "c_skill": 3, "d_skill": 2, "e_skill": 2}],
                    ["dark-willow", "4档技能 2 个",
                     {"a_skill": 4, "b_skill": 4, "c_skill": 3, "d_skill": 2, "e_skill": 1}],
                ]
                d546["variant_count"] = 2
                return d546

            if mod_524 is None:
                lvl_ord_ok_546 = False
                print("quality_audit: selftest round546 leveling module unavailable")
            else:
                built_546 = mod_524.build_report()
                real_issues_546 = _closing_report_semantics(
                    "data/leveling_budget_report.json", built_546)
                sorted_issues_546 = _closing_report_semantics(
                    "data/leveling_budget_report.json", _rich_lvl_546_sorted())
                zero_546 = _rich_lvl_546_sorted()
                zero_546["variants"][0][1] = "4档技能 0 个"
                zero_546["variants"][0][2] = {"a_skill": 3, "b_skill": 3, "c_skill": 3,
                                              "d_skill": 3, "e_skill": 2}
                zero_issues_546 = _closing_report_semantics(
                    "data/leveling_budget_report.json", zero_546)
                hb_546 = {"z-hero": {"skill_plan": {
                    "then": "9 级 泽 10 级 阿 11 级 玛 12 级 贝 13 级 忆 14 级 泽 "
                            + "15~17 级 3 点结构性不可用 18 级第三档给玛",
                    "order": [{"skill": "z_skill"}, {"skill": "z_skill"},
                              {"skill": "a_skill"}, {"skill": "a_skill"}, {"skill": "a_skill"},
                              {"skill": "m_skill"}, {"skill": "b_skill"}, {"skill": "y_skill"}],
                }}}
                names_546 = {"z_skill": "泽", "a_skill": "阿", "m_skill": "玛",
                             "b_skill": "贝", "y_skill": "忆"}
                ab_546 = {k: {"name_zh": v, "mana_cost": ["1", "2", "3", "4"]}
                          for k, v in names_546.items()}
                hbases_546 = {"z-hero": {"abilities": list(names_546)}}
                rep_546 = mod_524.build_report(hb=hb_546, ab=ab_546, hbase=hbases_546)
                fixture_issues_546 = _closing_report_semantics(
                    "data/leveling_budget_report.json", rep_546)
                tiers_546 = rep_546["variants"][0][2] if rep_546["variants"] else {}
                built_tiers_sorted_546 = all(
                    list(it[2]) == sorted(it[2]) for it in built_546.get("variants", [])
                    if isinstance(it, list) and len(it) == 3 and isinstance(it[2], dict))
                if (real_issues_546 or sorted_issues_546 or zero_issues_546
                        or fixture_issues_546 or not built_tiers_sorted_546
                        or rep_546.get("error_count") != 0 or rep_546.get("variant_count") != 1
                        or list(tiers_546) != ["a_skill", "b_skill", "m_skill",
                                               "y_skill", "z_skill"]):
                    lvl_ord_ok_546 = False
                    print("quality_audit: selftest round546 legal fixture rejected %s"
                          % (" | ".join(real_issues_546 + sorted_issues_546 + zero_issues_546
                                        + fixture_issues_546)[:300]
                             or "generator tiers key order mismatch"))

            def _drift_546(mut):
                d546 = _rich_lvl_546_sorted()
                mut(d546)
                return " ".join(_closing_report_semantics(
                    "data/leveling_budget_report.json", d546))

            def _tiers_546(tbl, desc="4档技能 1 个"):
                def _m(d):
                    d["variants"][0][1] = desc
                    d["variants"][0][2] = tbl
                return _m

            _cases_546 = (
                (_tiers_546({"b_skill": 4, "a_skill": 3, "c_skill": 3, "d_skill": 2, "e_skill": 2}),
                 "variants[0] 的档位表键须按字典序严格升序"),
                (_tiers_546({" a_skill": 4, "b_skill": 3, "c_skill": 3, "d_skill": 2, "e_skill": 2}),
                 "variants[0] 的档位表键不得含首尾空白"),
                (lambda d: d["variants"][0].__setitem__(0, " broodmother"),
                 "variants[0] 的 slug 不得含首尾空白"),
                (_tiers_546({"a_skill": 4, "b_skill": 3, "c_skill": 3, "d_skill": 2, "e_skill": 2},
                            " 4档技能 1 个"),
                 "variants[0] 的 desc 不得含首尾空白"),
                (_tiers_546({"a_skill": 4, "b_skill": 3, "c_skill": 3, "d_skill": 2, "e_skill": 2},
                            "4档技能 01 个"),
                 "描述须为「4档技能 N 个」"),
                (_tiers_546({"a_skill": 4, "b_skill": 3, "c_skill": 3, "d_skill": 2, "e_skill": 2},
                            "4档技能 ١ 个"),
                 "描述须为「4档技能 N 个」"),
            )
            for _mut_546, _expect_546 in _cases_546:
                _joined_546 = _drift_546(_mut_546)
                if _expect_546 not in _joined_546:
                    lvl_ord_ok_546 = False
                    print("quality_audit: selftest round546 miss %s -> %s"
                          % (_expect_546, _joined_546[:240]))
        except Exception as _e:  # noqa: BLE001
            lvl_ord_ok_546 = False
            print("quality_audit: selftest round546 error %s: %s" % (type(_e).__name__, _e))
        record("leveling-variant-tier-order-and-canonical-desc-rejects-six-drifts",
               lvl_ord_ok_546)

        # 第547轮：page_freshness_report 副本存在性布尔、解析成功路径 page_chars 正分母与
        # docs-shadow 同字节自洽契约（一条以真实 build_report、落后 diff、present=false、
        # 同名同字节 shadow 四份合法夹具零误报，再注入四种漂移逐一断言诊断）。
        pg_copy_ok_547 = True
        try:
            if page_mod_517 is None:
                pg_copy_ok_547 = False
                print("quality_audit: selftest round547 page module unavailable")
            else:
                built_547 = page_mod_517.build_report()
                real_issues_547 = _closing_report_semantics(
                    "data/page_freshness_report.json", built_547)
                stale_547 = sem_copy("data/page_freshness_report.json")
                stale_547["ok"] = False
                stale_547["diff_count"] = 1
                stale_547["diffs"] = [{"path": "meta", "kind": "value",
                                       "page": "old", "fresh": "new"}]
                stale_issues_547 = _closing_report_semantics(
                    "data/page_freshness_report.json", stale_547)
                absent_547 = sem_copy("data/page_freshness_report.json")
                absent_547["site_copy"] = {
                    "path": "../dota2-kb-site/index.html", "dir": "../dota2-kb-site",
                    "present": False, "extras": [], "extras_detail": [],
                }
                absent_issues_547 = _closing_report_semantics(
                    "data/page_freshness_report.json", absent_547)
                shadow_547 = sem_copy("data/page_freshness_report.json")
                shadow_547["site_copy"]["extras"] = ["build.py"]
                shadow_547["site_copy"]["extras_detail"] = [{
                    "name": "build.py", "bytes": 4, "sha256": "a" * 64,
                    "kind": "docs-shadow", "docs_path": "docs/build.py",
                    "docs_bytes": 4, "docs_sha256": "a" * 64, "same_as_docs": True,
                }]
                shadow_issues_547 = _closing_report_semantics(
                    "data/page_freshness_report.json", shadow_547)
                if (real_issues_547 or stale_issues_547 or absent_issues_547
                        or shadow_issues_547):
                    pg_copy_ok_547 = False
                    print("quality_audit: selftest round547 legal fixture rejected %s"
                          % (" | ".join(real_issues_547 + stale_issues_547
                                        + absent_issues_547 + shadow_issues_547)[:300]))

            def _drift_547(base, mut):
                _d = json.loads(json.dumps(base))
                mut(_d)
                return " ".join(_closing_report_semantics(
                    "data/page_freshness_report.json", _d))

            def _base547_stale():
                _d = sem_copy("data/page_freshness_report.json")
                _d["ok"] = False
                _d["diff_count"] = 1
                _d["diffs"] = [{"path": "meta", "kind": "value",
                                "page": "old", "fresh": "new"}]
                return _d

            def _base547_shadow():
                _d = sem_copy("data/page_freshness_report.json")
                _d["site_copy"]["extras"] = ["build.py"]
                _d["site_copy"]["extras_detail"] = [{
                    "name": "build.py", "bytes": 4, "sha256": "a" * 64,
                    "kind": "docs-shadow", "docs_path": "docs/build.py",
                    "docs_bytes": 4, "docs_sha256": "a" * 64, "same_as_docs": True,
                }]
                return _d

            _cases_547 = (
                (_drift_547(sem_copy("data/page_freshness_report.json"),
                            lambda d: d["site_copy"].__setitem__("present", "true")),
                 "site_copy.present 须为布尔值"),
                (_drift_547(_base547_stale(), lambda d: d.pop("page_chars")),
                 "解析成功路径须带正整数 page_chars"),
                (_drift_547(_base547_stale(), lambda d: d.__setitem__("page_chars", 0)),
                 "page_chars 存在时须为正整数"),
                (_drift_547(_base547_shadow(),
                            lambda d: d["site_copy"]["extras_detail"][0].__setitem__("docs_bytes", 3)),
                 "docs-shadow 分支 docs_path/docs_bytes/docs_sha256/same_as_docs 须与指纹一致"),
            )
            for _joined_547, _expect_547 in _cases_547:
                if _expect_547 not in _joined_547:
                    pg_copy_ok_547 = False
                    print("quality_audit: selftest round547 miss %s -> %s"
                          % (_expect_547, _joined_547[:240]))
        except Exception as _e:  # noqa: BLE001
            pg_copy_ok_547 = False
            print("quality_audit: selftest round547 error %s: %s" % (type(_e).__name__, _e))
        record("page-freshness-copy-presence-bool-page-chars-and-shadow-bytes-rejects-four-drifts",
               pg_copy_ok_547)

        # 第548轮：script_inventory_report 六个清单组的去重/actual 排序/有序差集，
        # 以及 annotations.generated_missing_script 去重与从属顺序、runbook 提及清单脚本文件名边界。
        inv_sublist_ok_548 = mod_522 is not None
        if not inv_sublist_ok_548:
            print("quality_audit: selftest round548 inventory module unavailable")

        def _rich_inv_548():
            doc_548 = _rich_inv_527()
            doc_548["documented"] = ["quality_audit.py", "sync_site.py"]
            doc_548["actual"] = ["quality_audit.py", "sync_site.py"]
            doc_548["data"].update({
                "documented": ["rules.json", "inference.json"],
                "actual": ["inference.json", "rules.json"],
                "undocumented": [], "ghost": [], "ok": True,
            })
            doc_548["counts"].update({
                "documented": 2, "actual": 2,
                "data_documented": 2, "data_actual": 2,
                "data_undocumented": 0, "data_ghost": 0,
                "annotations_generated": 1,
                "annotations_generated_missing_script": 1,
            })
            doc_548["annotations"].update({
                "generated": 1, "generated_named": 0,
                "generated_missing_script": ["rules.json"],
            })
            return doc_548

        if inv_sublist_ok_548:
            built_548 = mod_522.build_report()
            issues_built_548 = _closing_report_semantics("data/script_inventory_report.json", built_548)
            issues_rich_548 = _closing_report_semantics("data/script_inventory_report.json", _rich_inv_548())
            inv_sublist_ok_548 = not issues_built_548 and not issues_rich_548
            if not inv_sublist_ok_548:
                print("quality_audit: selftest round548 legal fixtures rejected %s"
                      % " | ".join(issues_built_548 + issues_rich_548)[:300])
        record("inventory-sublist-order-and-generated-runbook-boundaries-accepts-real-and-rich-fixtures",
               inv_sublist_ok_548)

        inv_sublist_reject_ok_548 = mod_522 is not None
        if not inv_sublist_reject_ok_548:
            print("quality_audit: selftest round548 inventory module unavailable")

        def _inv_drift_548(mut):
            doc_548 = _rich_inv_548()
            mut(doc_548)
            return " ".join(_closing_report_semantics("data/script_inventory_report.json", doc_548))

        def _dup_doc_548(d):
            part = d["data"]
            part["documented"] = part["documented"] + [part["documented"][0]]

        def _dup_act_548(d):
            part = d["data"]
            part["actual"] = part["actual"] + [part["actual"][-1]]

        def _swap_scripts_act_548(d):
            acts = d["actual"]
            acts[0], acts[1] = acts[1], acts[0]

        def _undoc_rev_548(d):
            part = d["data"]
            acts = list(part["actual"])
            removed = set(acts[:2])
            part["documented"] = [n for n in part["documented"] if n not in removed]
            expect = [n for n in acts if n not in set(part["documented"])]
            part["undocumented"] = list(reversed(expect))
            d["counts"]["data_undocumented"] = len(expect)
            part["ok"] = False

        def _ghost_rev_548(d):
            part = d["data"]
            removed = {"rules.json", "inference.json"}
            part["actual"] = [n for n in part["actual"] if n not in removed]
            expect = [n for n in part["documented"] if n not in set(part["actual"])]
            part["ghost"] = list(reversed(expect))
            d["counts"]["data_ghost"] = len(expect)
            part["ok"] = False

        def _gms_dup_548(d):
            d["annotations"].update({
                "generated": 2, "generated_named": 0,
                "generated_missing_script": ["rules.json", "rules.json"],
            })
            d["counts"].update({
                "annotations_generated": 2,
                "annotations_generated_missing_script": 2,
            })

        def _gms_outside_548(d):
            d["annotations"]["generated_missing_script"] = ["ghost-not-data.json"]

        def _gms_rev_548(d):
            d["annotations"].update({
                "generated": 2, "generated_named": 0,
                "generated_missing_script": ["inference.json", "rules.json"],
            })
            d["counts"].update({
                "annotations_generated": 2,
                "annotations_generated_missing_script": 2,
            })

        if inv_sublist_reject_ok_548:
            for mut_548, expect_548 in (
                (_dup_doc_548, "data.documented 须不重复"),
                (_dup_act_548, "data.actual 须不重复"),
                (_swap_scripts_act_548, "scripts.actual 须按字典序严格升序且不重复"),
                (_undoc_rev_548, "data.undocumented 须按 actual 顺序列出 documented 未登记的项"),
                (_ghost_rev_548, "data.ghost 须按 documented 顺序列出 actual 缺失的项"),
                (_gms_dup_548, "annotations.generated_missing_script 须不重复"),
                (_gms_outside_548, "annotations.generated_missing_script 每项须属 data.documented"),
                (_gms_rev_548, "annotations.generated_missing_script 顺序须与 data.documented 一致"),
                (lambda d: d["runbook"].__setitem__("mentioned", ["bad name.py"]),
                 "runbook.mentioned 每项须为非空 *.py/*.sh 脚本文件名"),
            ):
                joined_548 = _inv_drift_548(mut_548)
                if expect_548 not in joined_548:
                    inv_sublist_reject_ok_548 = False
                    print("quality_audit: selftest round548 miss %s -> %s" % (expect_548, joined_548[:260]))
        record("inventory-sublist-order-and-generated-runbook-boundaries-rejects-nine-drifts",
               inv_sublist_reject_ok_548)

        # 第549轮：selftest_summary_report 实时汇总缺失时 fail-closed，以及顶层键集/键序与
        # 逐套键序漂移必须进入 drift 诊断；用真实报告与完整实时副本做正例，再逐一注入十种漂移。
        ss_live_ok_549 = True
        try:
            _ss_base_549 = json.load(open(os.path.join(D, "selftest_summary_report.json"), encoding="utf-8"))
            _ss_live_ok_549 = json.loads(json.dumps(_ss_base_549))
            _res_ok_549 = _selftest_summary_report_check(live_summary=_ss_live_ok_549)
            _res_none_549 = _selftest_summary_report_check(live_summary=None)
            _diag_ok_549 = " ".join(_res_ok_549["problems"] + _res_none_549["problems"])
            if (_selftest_summary_problems(_ss_base_549)
                    or _res_ok_549["ok"] is not True or _res_ok_549["drift"] is not False
                    or _res_ok_549["problems"] != []
                    or _res_none_549["ok"] is not False or _res_none_549["drift"] is not False
                    or _res_none_549["diffs"] != []
                    or _res_none_549["suite_total"] != _ss_base_549.get("suite_total")
                    or _res_none_549["case_total"] != _ss_base_549.get("case_total")
                    or "data/selftest_summary_report.json 缺少实时自检汇总结果"
                    not in " ".join(_res_none_549["problems"])
                    or _path_leaks(_diag_ok_549, (td, os.path.abspath(td), ROOT))):
                ss_live_ok_549 = False
                print("quality_audit: selftest round549 legal fixture rejected %s"
                      % (_diag_ok_549[:240] or "field mismatch"))
        except Exception as _e:  # noqa: BLE001
            ss_live_ok_549 = False
            print("quality_audit: selftest round549 error %s: %s" % (type(_e).__name__, _e))
        record("selftest-summary-live-presence-and-key-order-boundaries-accepts-real-and-complete-live-summary",
               ss_live_ok_549)

        ss_live_reject_ok_549 = True
        try:
            def _ss_drift_549(mut):
                _live = json.loads(json.dumps(_ss_live_ok_549))
                mut(_live)
                _res = _selftest_summary_report_check(live_summary=_live)
                return " ".join(_res["problems"]), _res

            def _top_reorder_549(d):
                _items = list(d.items())
                _i = list(d).index("readonly_unchanged")
                _j = list(d).index("readonly_total")
                _items[_i], _items[_j] = _items[_j], _items[_i]
                d.clear()
                d.update(_items)

            def _row_reorder_549(d):
                _row = d["suites"][0]
                _new = {
                    "name": _row["name"],
                    "cases_total": _row["cases_total"],
                    "cases_passed": _row["cases_passed"],
                    "has_cases": _row["has_cases"],
                    "returncode": _row["returncode"],
                }
                d["suites"][0] = _new

            def _suites_reorder_549(d):
                _a = d["suites"][0]
                d["suites"][0] = d["suites"][1]
                d["suites"][1] = _a

            _miss_live_diag = " ".join(
                _selftest_summary_report_check(live_summary=None)["problems"])
            _cases_549 = (
                (_miss_live_diag, "缺少实时自检汇总结果"),
                (_ss_drift_549(lambda d: d.__setitem__("extra", 1))[0],
                 "多出键 extra"),
                (_ss_drift_549(lambda d: d.pop("ok"))[0], "缺少键 ok"),
                (_ss_drift_549(_top_reorder_549)[0], "顶层键序"),
                (_ss_drift_549(_row_reorder_549)[0],
                 "suites[check_script_inventory] 键序"),
                (_ss_drift_549(lambda d: d["suites"][0].__setitem__("extra", 1))[0],
                 "suites[check_script_inventory] 其他字段"),
                (_ss_drift_549(_suites_reorder_549)[0], "与实时聚合输出不一致（suites）"),
                (" ".join(_selftest_summary_report_check(live_summary=[])["problems"]),
                 "与实时聚合输出不一致（对象类型）"),
                (_ss_drift_549(lambda d: d.__setitem__("suite_passed", 6))[0],
                 "suite_passed"),
                (_ss_drift_549(lambda d: d.__setitem__("readonly_total", 7))[0],
                 "readonly_total"),
            )
            for _got_549, _expect_549 in _cases_549:
                if _expect_549 not in _got_549:
                    ss_live_reject_ok_549 = False
                    print("quality_audit: selftest round549 miss %s -> %s"
                          % (_expect_549, _got_549[:260]))
        except Exception as _e:  # noqa: BLE001
            ss_live_reject_ok_549 = False
            print("quality_audit: selftest round549 error %s: %s" % (type(_e).__name__, _e))
        record("selftest-summary-live-presence-and-key-order-boundaries-rejects-ten-drifts",
               ss_live_reject_ok_549)

        # 第550轮：五份收尾报告顶层键集相同仅键序不同须报「顶层键序」，且缺键/多键不混入键序；
        # 再用五份真实磁盘报告与同序副本验证正例。
        cr_key_order_ok_550 = True
        try:
            _cr_labels_550 = [label for label, _ in CLOSING_REPORT_SPECS]
            for _label_550 in _cr_labels_550:
                _disk_550 = json.load(open(os.path.join(D, os.path.basename(_label_550)), encoding="utf-8"))
                if list(_disk_550.keys()) != list(base_510[_label_550].keys()):
                    cr_key_order_ok_550 = False
                    print("quality_audit: selftest round550 fixture key order differs from disk %s" % _label_550)
                    break
                _res_550 = _closing_report_check(
                    _label_550, os.path.join(D, os.path.basename(_label_550)),
                    json.loads(json.dumps(_disk_550)))
                _diag_550 = " ".join(_res_550["problems"])
                if (_res_550["ok"] is not True or _res_550["drift"] is not False
                        or _res_550["diffs"] != [] or _res_550["semantic"] is not False
                        or _closing_report_drift(_disk_550, json.loads(json.dumps(_disk_550))) != []
                        or _path_leaks(_diag_550, (td, os.path.abspath(td), ROOT))):
                    cr_key_order_ok_550 = False
                    print("quality_audit: selftest round550 legal disk report rejected %s -> %s"
                          % (_label_550, _diag_550[:240] or "field mismatch"))
                    break
        except Exception as _e:  # noqa: BLE001
            cr_key_order_ok_550 = False
            print("quality_audit: selftest round550 positive error %s: %s" % (type(_e).__name__, _e))
        record("closing-reports-top-level-key-order-contract-accepts-real-disk-and-live-copies",
               cr_key_order_ok_550)

        cr_key_order_reject_ok_550 = True
        try:
            def _cr_rev_550(obj):
                return dict(reversed(list(obj.items())))

            def _cr_check_550(label, doc_obj, live_obj):
                return _closing_report_check(
                    label, os.path.join(td, os.path.basename(label)), live_obj,
                    loader=lambda _p, _o=doc_obj: json.dumps(_o, ensure_ascii=False))

            _rev_docs_550 = {}
            for _label_550 in [label for label, _ in CLOSING_REPORT_SPECS]:
                _live_550 = json.loads(json.dumps(base_510[_label_550]))
                _doc_rev_550 = _cr_rev_550(base_510[_label_550])
                _rev_docs_550[os.path.basename(_label_550)] = _doc_rev_550
                _res_550 = _cr_check_550(_label_550, _doc_rev_550, _live_550)
                _diag_550 = " ".join(_res_550["problems"])
                if (_res_550["ok"] is not False or _res_550["drift"] is not True
                        or _res_550["diffs"] != ["顶层键序"] or _res_550["semantic"] is not True
                        or "与实时重算不一致（顶层键序）" not in _diag_550
                        or "语义校验失败" not in _diag_550
                        or _path_leaks(_diag_550, (td, os.path.abspath(td), ROOT))):
                    cr_key_order_reject_ok_550 = False
                    print("quality_audit: selftest round550 reorder miss %s -> %s"
                          % (_label_550, _diag_550[:240]))
            _live_rev_sum_550 = json.loads(json.dumps(base_510))
            _sum_550 = _closing_reports_check(
                _live_rev_sum_550, root=td,
                loader=lambda _p: json.dumps(_rev_docs_550[os.path.basename(_p)], ensure_ascii=False))
            _sum_diag_550 = " ".join(_sum_550["problems"])
            if (_sum_550["ok"] is not False or _sum_550["checked"] != 5
                    or _sum_550["drifted"] != 5 or _sum_550["semantic"] != 5
                    or "与实时重算不一致（顶层键序）" not in _sum_diag_550
                    or "语义校验失败" not in _sum_diag_550
                    or _path_leaks(_sum_diag_550, (td, os.path.abspath(td), ROOT))):
                cr_key_order_reject_ok_550 = False
                print("quality_audit: selftest round550 summary miss -> %s" % _sum_diag_550[:260])
            _cc_550 = base_510["data/count_claim_report.json"]
            _cc_extra_550 = json.loads(json.dumps(_cc_550))
            _cc_extra_550["extra"] = 1
            _r_extra = _cr_check_550("data/count_claim_report.json", _cc_extra_550, _cc_550)
            _si_550 = base_510["data/script_inventory_report.json"]
            _si_pop_550 = json.loads(json.dumps(_si_550))
            _si_pop_550.pop("counts")
            _r_pop = _cr_check_550("data/script_inventory_report.json", _si_pop_550, _si_550)
            _pg_550 = base_510["data/page_freshness_report.json"]
            _pg_val_550 = json.loads(json.dumps(_pg_550))
            _pg_val_550["leaf_count"] = 6
            _r_val = _cr_check_550("data/page_freshness_report.json", _pg_val_550, _pg_550)
            _r_both_rev = _cr_check_550(
                "data/count_claim_report.json", _cr_rev_550(_cc_550), _cr_rev_550(_cc_550))
            _r_live_rev = _cr_check_550(
                "data/count_claim_report.json", _cc_550, _cr_rev_550(_cc_550))
            _r_obj = _cr_check_550("data/count_claim_report.json", _cc_550, [])
            _cc_combo_550 = json.loads(json.dumps(_cc_550))
            _cc_combo_550["claim_count"] = 1
            _r_combo = _cr_check_550(
                "data/count_claim_report.json", _cr_rev_550(_cc_combo_550), _cc_550)
            _r_checks_550 = (
                (_r_extra["diffs"] == ["多出键 extra"], "extra", _r_extra),
                (_r_pop["diffs"] == ["缺少键 counts"], "pop", _r_pop),
                (_r_val["diffs"] == ["leaf_count"], "value", _r_val),
                (_r_both_rev["drift"] is False and _r_both_rev["diffs"] == [], "both rev", _r_both_rev),
                (_r_live_rev["drift"] is True and _r_live_rev["diffs"] == ["顶层键序"],
                 "live rev", _r_live_rev),
                (_r_obj["drift"] is True and _r_obj["diffs"] == ["对象类型"], "obj", _r_obj),
                (set(_r_combo["diffs"]) == {"claim_count", "顶层键序"}
                 and len(_r_combo["diffs"]) == 2, "combo", _r_combo),
            )
            for _cond_550, _tag_550, _res_550 in _r_checks_550:
                if not _cond_550:
                    cr_key_order_reject_ok_550 = False
                    print("quality_audit: selftest round550 %s miss diffs=%r diag=%s"
                          % (_tag_550, _res_550["diffs"], " ".join(_res_550["problems"])[:240]))
        except Exception as _e:  # noqa: BLE001
            cr_key_order_reject_ok_550 = False
            print("quality_audit: selftest round550 negative error %s: %s" % (type(_e).__name__, _e))
        record("closing-reports-top-level-key-order-contract-rejects-drifts",
               cr_key_order_reject_ok_550)

        # 第551轮：主审计 selftest_summary/closing_reports 接入异常分支须给出守恒零分母与固定失败 info，
        # 且 quality_report_contract 接受合法零分母异常分支、拒绝半截零分母/坏 ok/坏 problems。
        _qfi_base_551 = json.loads(json.dumps(_qr_base_531))
        _ssf_551 = _selftest_summary_intake_failure(
            RuntimeError("boom " + ROOT + "/x\nline2"))
        _crf_551 = _closing_reports_intake_failure(
            OSError("disk " + ROOT + "/y"))
        _qfi_base_551["counts"].update({
            "selftest_summary_ok": False,
            "selftest_summary_suites": 0,
            "selftest_summary_cases": 0,
            "selftest_summary_problems": 1,
            "closing_reports_ok": False,
            "closing_reports_checked": 0,
            "closing_reports_drifted": 0,
            "closing_reports_semantic": 0,
            "closing_reports_problems": 1,
        })
        _qfi_base_551["infos"][13] = _ssf_551["info"]
        _qfi_base_551["infos"][14] = _crf_551["info"]

        qa_intake_positive_ok_551 = False
        try:
            _qi_issues_551 = _quality_report_contract_issues(_qfi_base_551)
            _ok_551 = not _qi_issues_551
            if _qi_issues_551:
                print("quality_audit: selftest round551 base intake failure rejected %s"
                      % (" | ".join(_qi_issues_551)[:240]))
            _checks_551 = (
                (_ssf_551["ok"] is False and _ssf_551["suite_total"] == 0
                 and _ssf_551["case_total"] == 0 and _ssf_551["problems"] == 1,
                 "selftest helper fields"),
                (_ssf_551["info"] == "selftest_summary: data/selftest_summary_report.json "
                 "一致性检查未通过（1 项问题；套件 0、用例 0）", "selftest helper info"),
                ("selftest_summary: 接入运行失败 RuntimeError: boom <file>/x line2"
                 in _ssf_551["error"] and ROOT not in _ssf_551["error"]
                 and "\n" not in _ssf_551["error"], "selftest helper error hygiene"),
                (_crf_551["ok"] is False and _crf_551["checked"] == 0
                 and _crf_551["drifted"] == 0 and _crf_551["semantic"] == 0
                 and _crf_551["problems"] == 1, "closing helper fields"),
                (_crf_551["info"] == "closing_reports: 收尾一致性检查未通过"
                 "（1 项问题；已查 0 份、漂移 0 份、语义问题 0 份）", "closing helper info"),
                ("closing_reports: 接入运行失败 OSError: disk <file>/y" in _crf_551["error"]
                 and ROOT not in _crf_551["error"], "closing helper error hygiene"),
            )
            for _cond_551, _tag_551 in _checks_551:
                if not _cond_551:
                    _ok_551 = False
                    print("quality_audit: selftest round551 %s miss" % _tag_551)
            _qfi_full_551 = json.loads(json.dumps(_qfi_base_551))
            _qfi_full_551["counts"].update({
                "selftest_summary_suites": 7,
                "selftest_summary_cases": 7,
                "closing_reports_checked": 5,
            })
            _qfi_full_551["infos"][13] = (
                "selftest_summary: data/selftest_summary_report.json 一致性检查未通过"
                "（1 项问题；套件 7、用例 7）")
            _qfi_full_551["infos"][14] = (
                "closing_reports: 收尾一致性检查未通过"
                "（1 项问题；已查 5 份、漂移 0 份、语义问题 0 份）")
            _full_issues_551 = _quality_report_contract_issues(_qfi_full_551)
            if _full_issues_551:
                _ok_551 = False
                print("quality_audit: selftest round551 full-count failure rejected %s"
                      % (" | ".join(_full_issues_551)[:240]))
            qa_intake_positive_ok_551 = _ok_551
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round551 positive error %s: %s" % (type(_e).__name__, _e))
        record("quality-audit-intake-failure-branch-accepts-zero-denominators-and-helper-contract",
               qa_intake_positive_ok_551)

        qa_intake_reject_ok_551 = False
        try:
            def _qi_mut_551(fn):
                _d = json.loads(json.dumps(_qfi_base_551))
                fn(_d)
                return " ".join(_quality_report_contract_issues(_d))

            def _qi_info_551(d, idx, text):
                d["infos"][idx] = text

            _qi_cases_551 = (
                (lambda d: (d["counts"].__setitem__("selftest_summary_ok", True),
                            d["infos"].__setitem__(
                                13, "selftest_summary: data/selftest_summary_report.json "
                                "一致性检查未通过（1 项问题；套件 0、用例 0）")),
                 "selftest_summary_suites 须等于 7"),
                (lambda d: (d["counts"].__setitem__("selftest_summary_suites", 7),
                            _qi_info_551(d, 13, "selftest_summary: data/selftest_summary_report.json "
                                         "一致性检查未通过（1 项问题；套件 7、用例 0）")),
                 "selftest_summary_cases 须不小于 suites"),
                (lambda d: (d["counts"].__setitem__("selftest_summary_cases", 7),
                            _qi_info_551(d, 13, "selftest_summary: data/selftest_summary_report.json "
                                         "一致性检查未通过（1 项问题；套件 0、用例 7）")),
                 "selftest_summary_suites 须等于 7"),
                (lambda d: (d["counts"].__setitem__("selftest_summary_problems", 0),
                            _qi_info_551(d, 13, "selftest_summary: data/selftest_summary_report.json "
                                         "一致性检查未通过（0 项问题；套件 0、用例 0）")),
                 "selftest_summary：ok=false 但 problems 为 0"),
                (lambda d: (d["counts"].__setitem__("closing_reports_ok", True),
                            _qi_info_551(d, 14, "closing_reports: 收尾一致性检查未通过"
                                         "（1 项问题；已查 0 份、漂移 0 份、语义问题 0 份）")),
                 "closing_reports_checked 须等于 5"),
                (lambda d: (d["counts"].__setitem__("closing_reports_drifted", 1),
                            _qi_info_551(d, 14, "closing_reports: 收尾一致性检查未通过"
                                         "（1 项问题；已查 0 份、漂移 1 份、语义问题 0 份）")),
                 "drifted/semantic 不得超过 checked"),
                (lambda d: (d["counts"].__setitem__("closing_reports_semantic", 1),
                            _qi_info_551(d, 14, "closing_reports: 收尾一致性检查未通过"
                                         "（1 项问题；已查 0 份、漂移 0 份、语义问题 1 份）")),
                 "drifted/semantic 不得超过 checked"),
                (lambda d: (d["counts"].__setitem__("closing_reports_problems", 0),
                            _qi_info_551(d, 14, "closing_reports: 收尾一致性检查未通过"
                                         "（0 项问题；已查 0 份、漂移 0 份、语义问题 0 份）")),
                 "closing_reports：ok=false 但 problems 为 0"),
                (lambda d: (d["counts"].__setitem__("closing_reports_checked", 7),
                            d["infos"].__setitem__(
                                14, "closing_reports: 收尾一致性检查未通过"
                                "（1 项问题；已查 7 份、漂移 0 份、语义问题 0 份）")),
                 "closing_reports_checked 须等于 5"),
            )
            _qir_ok_551 = True
            for _mut, _expect in _qi_cases_551:
                _joined = _qi_mut_551(_mut)
                if _expect not in _joined:
                    _qir_ok_551 = False
                    print("quality_audit: selftest round551 miss %s -> %s"
                          % (_expect, _joined[:240]))
            qa_intake_reject_ok_551 = _qir_ok_551
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round551 negative error %s: %s" % (type(_e).__name__, _e))
        record("quality-audit-intake-failure-branch-rejects-invalid-zero-denominator-drifts",
               qa_intake_reject_ok_551)

        # 第552轮：count_claims info 正文补 name 上限与按来源固定六源顺序/求和契约，正例两条边界与六漂移负例。
        qri_source_accept_ok_552 = False
        try:
            _qbs_base_552 = json.loads(json.dumps(_qb_base_536))
            _qbs_issues_552 = _quality_report_contract_issues(_qbs_base_552)
            _ok_552 = not _qbs_issues_552
            if _qbs_issues_552:
                print("quality_audit: selftest round552 base source breakdown rejected %s"
                      % (" | ".join(_qbs_issues_552)[:240]))
            # 边界一：name 恰等于 claim_count 应通过；边界二：六源内部重分配但和仍等于 claim_count 应通过。
            _qb_name_edge_552 = json.loads(json.dumps(_qbs_base_552))
            _qb_name_edge_552["infos"][3] = _qb_name_edge_552["infos"][3].replace(
                "name 6；", "name 209；", 1)
            _n1_552 = _quality_report_contract_issues(_qb_name_edge_552)
            _qb_src_edge_552 = json.loads(json.dumps(_qbs_base_552))
            _qb_src_edge_552["infos"][3] = _qb_src_edge_552["infos"][3].replace(
                "tactics 46, inference 29, index 59, readme 68, matchups 6, items 1",
                "tactics 45, inference 30, index 59, readme 68, matchups 6, items 1", 1)
            _n2_552 = _quality_report_contract_issues(_qb_src_edge_552)
            if _n1_552 or _n2_552:
                _ok_552 = False
                print("quality_audit: selftest round552 positive edges rejected %s | %s"
                      % (" ".join(_n1_552)[:120], " ".join(_n2_552)[:120]))
            qri_source_accept_ok_552 = _ok_552
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round552 positive error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-info-body-source-breakdown-accepts-boundaries",
               qri_source_accept_ok_552)

        qri_source_reject_ok_552 = False
        try:
            def _qbs_mut_552(old, new):
                def _f(d):
                    t = d["infos"][3]
                    if old not in t:
                        raise AssertionError("round552 info3 missing %r" % (old,))
                    d["infos"][3] = t.replace(old, new, 1)
                return _f

            _qbs_cases_552 = (
                (_qbs_mut_552("tactics 46, inference 29", "inference 29, tactics 46"),
                 "按固定六源顺序"),
                (_qbs_mut_552(", items 1", ""), "按固定六源顺序"),
                (_qbs_mut_552("items 1", "tactics 1"), "按固定六源顺序"),
                (_qbs_mut_552("items 1", "items x"), "按固定六源顺序"),
                (_qbs_mut_552("items 1", "items 2"), "按来源六项之和须等于 claim_count（210≠209）"),
                (_qbs_mut_552("name 6；", "name 210；"), "name 数不得超过 claim_count（210>209）"),
            )
            for _mut_552, _expect_552 in _qbs_cases_552:
                _d_552 = json.loads(json.dumps(_qbs_base_552))
                _mut_552(_d_552)
                _joined_552 = " ".join(_quality_report_contract_issues(_d_552))
                if _expect_552 not in _joined_552:
                    _ok_552 = False
                    print("quality_audit: selftest round552 miss %s -> %s"
                          % (_expect_552, _joined_552[:240]))
                    break
            else:
                _ok_552 = True
            qri_source_reject_ok_552 = _ok_552
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round552 negative error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-info-body-source-breakdown-rejects-six-drifts",
               qri_source_reject_ok_552)

        # 第553轮：closing_reports info 成功分支补固定五报告花名册、顶层键斜杠正整数清单（份数=checked）与三段结构契约，
        # 正例两条边界与六漂移负例。
        qri_closing_accept_ok_553 = False
        try:
            _qcc_base_553 = json.loads(json.dumps(_qb_base_536))
            _qcc_issues_553 = _quality_report_contract_issues(_qcc_base_553)
            _ok_553 = not _qcc_issues_553
            if _qcc_issues_553:
                print("quality_audit: selftest round553 base closing info rejected %s"
                      % (" | ".join(_qcc_issues_553)[:240]))
            # 边界一：顶层键清单全为多位数正整数；边界二：清单改为 1/2/3/4/5 但份数仍等于 checked。
            _qcc_multi_553 = json.loads(json.dumps(_qcc_base_553))
            _qcc_multi_553["infos"][14] = _qcc_multi_553["infos"][14].replace(
                "顶层键 10/11/17/5/8；", "顶层键 10/11/17/50/8；", 1)
            _n1_553 = _quality_report_contract_issues(_qcc_multi_553)
            _qcc_small_553 = json.loads(json.dumps(_qcc_base_553))
            _qcc_small_553["infos"][14] = _qcc_small_553["infos"][14].replace(
                "顶层键 10/11/17/5/8；", "顶层键 1/2/3/4/5；", 1)
            _n2_553 = _quality_report_contract_issues(_qcc_small_553)
            if _n1_553 or _n2_553:
                _ok_553 = False
                print("quality_audit: selftest round553 positive edges rejected %s | %s"
                      % (" ".join(_n1_553)[:120], " ".join(_n2_553)[:120]))
            qri_closing_accept_ok_553 = _ok_553
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round553 positive error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-info-body-closing-reports-roster-and-topkeys-accepts-boundaries",
               qri_closing_accept_ok_553)

        qri_closing_reject_ok_553 = False
        try:
            def _qcc_mut_553(old, new):
                def _f(d):
                    t = d["infos"][14]
                    if old not in t:
                        raise AssertionError("round553 info14 missing %r" % (old,))
                    d["infos"][14] = t.replace(old, new, 1)
                return _f

            _qcc_cases_553 = (
                (_qcc_mut_553("count_claim_report、page_freshness_report",
                              "page_freshness_report、count_claim_report"),
                 "花名册须按固定顺序"),
                (_qcc_mut_553("、skill_plan_audit", ""), "花名册须按固定顺序"),
                (_qcc_mut_553("skill_plan_audit", "leveling_budget_report"), "花名册须按固定顺序"),
                (_qcc_mut_553("顶层键 10/11/17/5/8", "顶层键 10/11/17/5"),
                 "顶层键清单份数须等于 counts.closing_reports_checked=5（实得 4）"),
                (_qcc_mut_553("10/11/17/5/8", "10/11/17/0/8"),
                 "顶层键清单须为斜杠分隔的正整数"),
                (lambda d: d["infos"].__setitem__(14, d["infos"][14] + "x"),
                 "单个中文括号收尾且末尾无多余字符"),
            )
            for _mut_553, _expect_553 in _qcc_cases_553:
                _d_553 = json.loads(json.dumps(_qcc_base_553))
                _mut_553(_d_553)
                _joined_553 = " ".join(_quality_report_contract_issues(_d_553))
                if _expect_553 not in _joined_553:
                    _ok_553 = False
                    print("quality_audit: selftest round553 miss %s -> %s"
                          % (_expect_553, _joined_553[:240]))
                    break
            else:
                _ok_553 = True
            qri_closing_reject_ok_553 = _ok_553
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round553 negative error %s: %s" % (type(_e).__name__, _e))
        record("quality-report-info-body-closing-reports-roster-and-topkeys-rejects-six-drifts",
               qri_closing_reject_ok_553)

        # 第554轮：closing_counts_crosscheck 跨报告重叠分母（actual.rules/inferences/data_gaps、skill counts.heroes）。
        ccx_actual_accept_ok_554 = False
        try:
            _ccxa_base_554 = json.loads(json.dumps(_ccx_counts_534))
            _ccxa_rep_base_554 = json.loads(json.dumps(_ccx_reports_534))
            _ccxa_ss_base_554 = json.loads(json.dumps(_ccx_ss_534))
            _n0_554 = _closing_counts_crosscheck_issues(
                _ccxa_base_554, _ccxa_rep_base_554, _ccxa_ss_base_554)
            _ok_554 = not _n0_554
            if _n0_554:
                print("quality_audit: selftest round554 base actual/heroes rejected %s"
                      % (" | ".join(_n0_554)[:240]))
            # 边界一：多位数计数（heroes=127/rules=65/inference=1121）；边界二：data_gaps=0。
            _ccxa_multi_c_554 = json.loads(json.dumps(_ccxa_base_554))
            _ccxa_multi_r_554 = json.loads(json.dumps(_ccxa_rep_base_554))
            _ccxa_multi_c_554.update({"heroes": 127, "rules": 65, "inference": 1121})
            _ccxa_multi_r_554["data/count_claim_report.json"]["actual"].update(
                {"rules": 65, "inferences": 1121})
            _ccxa_multi_r_554["data/skill_plan_audit.json"]["counts"]["heroes"] = 127
            _n1_554 = _closing_counts_crosscheck_issues(
                _ccxa_multi_c_554, _ccxa_multi_r_554, _ccxa_ss_base_554)
            _ccxa_zero_c_554 = json.loads(json.dumps(_ccxa_base_554))
            _ccxa_zero_r_554 = json.loads(json.dumps(_ccxa_rep_base_554))
            _ccxa_zero_c_554["skill_plan_audit_data_gaps"] = 0
            _ccxa_zero_r_554["data/count_claim_report.json"]["actual"]["data_gaps"] = 0
            _ccxa_zero_r_554["data/skill_plan_audit.json"]["data_gaps"] = []
            _n2_554 = _closing_counts_crosscheck_issues(
                _ccxa_zero_c_554, _ccxa_zero_r_554, _ccxa_ss_base_554)
            if _n1_554 or _n2_554:
                _ok_554 = False
                print("quality_audit: selftest round554 positive edges rejected %s | %s"
                      % (" ".join(_n1_554)[:120], " ".join(_n2_554)[:120]))
            ccx_actual_accept_ok_554 = _ok_554
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round554 positive error %s: %s" % (type(_e).__name__, _e))
        record("closing-counts-crosscheck-actual-and-skill-heroes-accepts-boundaries",
               ccx_actual_accept_ok_554)

        ccx_actual_reject_ok_554 = False
        try:
            def _ccxa_mut_554(fn):
                _c = json.loads(json.dumps(_ccxa_base_554))
                _r = json.loads(json.dumps(_ccxa_rep_base_554))
                fn(_c, _r)
                return " ".join(_closing_counts_crosscheck_issues(
                    _c, _r, _ccxa_ss_base_554))

            _ccxa_cases_554 = (
                (lambda c, r: c.__setitem__("rules", 4),
                 "rules 须与 count_claim_report.actual.rules 一致"),
                (lambda c, r: c.__setitem__("inference", 7),
                 "inference 须与 count_claim_report.actual.inferences 一致"),
                (lambda c, r: r["data/count_claim_report.json"]["actual"].__setitem__("rules", 4),
                 "rules 须与 count_claim_report.actual.rules 一致"),
                (lambda c, r: r["data/count_claim_report.json"]["actual"].__setitem__("inferences", 7),
                 "inference 须与 count_claim_report.actual.inferences 一致"),
                (lambda c, r: r["data/skill_plan_audit.json"]["counts"].__setitem__("heroes", 3),
                 "heroes 须与 skill_plan_audit.counts.heroes 一致"),
                (lambda c, r: r["data/count_claim_report.json"]["actual"].__setitem__("data_gaps", 0),
                 "skill_plan_audit_data_gaps 须与 count_claim_report.actual.data_gaps 一致"),
                (lambda c, r: r["data/count_claim_report.json"]["actual"].pop("rules"),
                 "rules 须与 count_claim_report.actual.rules 一致"),
                (lambda c, r: (c.__setitem__("rules", 1),
                               r["data/count_claim_report.json"]["actual"].__setitem__("rules", True)),
                 "rules 须与 count_claim_report.actual.rules 一致"),
            )
            for _mut_554, _expect_554 in _ccxa_cases_554:
                _joined_554 = _ccxa_mut_554(_mut_554)
                if _expect_554 not in _joined_554:
                    _ok_554 = False
                    print("quality_audit: selftest round554 miss %s -> %s"
                          % (_expect_554, _joined_554[:240]))
                    break
            else:
                _ok_554 = True
            ccx_actual_reject_ok_554 = _ok_554
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round554 negative error %s: %s" % (type(_e).__name__, _e))
        record("closing-counts-crosscheck-actual-and-skill-heroes-rejects-eight-drifts",
               ccx_actual_reject_ok_554)

        # 第555轮：page_freshness_report 版本与 index.json 对齐、以及副本/仓库页指纹与磁盘实测字节和 SHA256 对齐。
        cca_index_accept_ok_555 = False
        try:
            _cca_rep_555 = {"data/page_freshness_report.json": {
                "ok": True, "version": "0.9.282",
                "site_copy": {
                    "present": True, "same": True,
                    "site_bytes": 100, "site_sha256": "a" * 64,
                    "repo_bytes": 100, "repo_sha256": "a" * 64,
                },
            }}
            _cca_idx_555 = {"meta": {"version": "0.9.282"}}
            _cca_disk_555 = {
                "repo_bytes": 100, "repo_sha256": "a" * 64,
                "site_bytes": 100, "site_sha256": "a" * 64,
            }
            _n0_555 = _closing_index_align_issues(_cca_rep_555, _cca_idx_555, _cca_disk_555)
            _ok_555 = not _n0_555
            if _n0_555:
                print("quality_audit: selftest round555 base align rejected %s"
                      % (" | ".join(_n0_555)[:240]))
            # 边界一：多位数大字节（6790514）与真实十六进制 SHA256。
            _big_sha_555 = "0123456789abcdef" * 4
            _r1_555 = json.loads(json.dumps(_cca_rep_555))
            _r1_555["data/page_freshness_report.json"]["site_copy"].update({
                "site_bytes": 6790514, "site_sha256": _big_sha_555,
                "repo_bytes": 6790514, "repo_sha256": _big_sha_555,
            })
            _d1_555 = {"repo_bytes": 6790514, "repo_sha256": _big_sha_555,
                       "site_bytes": 6790514, "site_sha256": _big_sha_555}
            _n1_555 = _closing_index_align_issues(_r1_555, _cca_idx_555, _d1_555)
            # 边界二：发布副本与仓库页均不存在（present=false、version=null、磁盘指纹全 null）。
            _r2_555 = {"data/page_freshness_report.json": {
                "ok": False, "version": None, "site_copy": {"present": False},
            }}
            _d2_555 = {"repo_bytes": None, "repo_sha256": None,
                       "site_bytes": None, "site_sha256": None}
            _n2_555 = _closing_index_align_issues(_r2_555, _cca_idx_555, _d2_555)
            if _n1_555 or _n2_555:
                _ok_555 = False
                print("quality_audit: selftest round555 positive edges rejected %s | %s"
                      % (" ".join(_n1_555)[:120], " ".join(_n2_555)[:120]))
            cca_index_accept_ok_555 = _ok_555
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round555 positive error %s: %s" % (type(_e).__name__, _e))
        record("closing-index-align-page-version-and-disk-fingerprints-accepts-boundaries",
               cca_index_accept_ok_555)

        cca_index_reject_ok_555 = False
        try:
            def _cca_mut_555(fn):
                _r = json.loads(json.dumps(_cca_rep_555))
                _i = json.loads(json.dumps(_cca_idx_555))
                _d = json.loads(json.dumps(_cca_disk_555))
                fn(_r, _i, _d)
                return " ".join(_closing_index_align_issues(_r, _i, _d))

            def _cca_pf_555(r):
                return r["data/page_freshness_report.json"]

            def _cca_sc_555(r):
                return r["data/page_freshness_report.json"]["site_copy"]

            _cca_cases_555 = (
                (lambda r, i, d: _cca_pf_555(r).__setitem__("version", "0.9.281"),
                 "version 须等于 index.json meta.version"),
                (lambda r, i, d: i["meta"].__setitem__("version", "0.9.283"),
                 "version 须等于 index.json meta.version"),
                (lambda r, i, d: i["meta"].__setitem__("version", "  "),
                 "meta.version 须为非空字符串"),
                (lambda r, i, d: i.pop("meta"),
                 "meta 须为对象"),
                (lambda r, i, d: _cca_sc_555(r).__setitem__("repo_bytes", 101),
                 "repo_bytes 须等于磁盘 docs/index.html 实测字节"),
                (lambda r, i, d: _cca_sc_555(r).__setitem__("repo_sha256", "b" * 64),
                 "repo_sha256 须等于磁盘 docs/index.html 实测 SHA256"),
                (lambda r, i, d: _cca_sc_555(r).__setitem__("site_bytes", 99),
                 "site_bytes 须等于磁盘发布副本实测字节"),
                (lambda r, i, d: _cca_sc_555(r).__setitem__("site_sha256", "b" * 64),
                 "site_sha256 须等于磁盘发布副本实测 SHA256"),
                (lambda r, i, d: _cca_sc_555(r).__setitem__("present", False),
                 "present 为假但磁盘发布副本存在"),
                (lambda r, i, d: d.update({"site_bytes": None, "site_sha256": None}),
                 "present 为真但磁盘发布副本不存在"),
                (lambda r, i, d: (_cca_sc_555(r).pop("repo_sha256"),
                                  _cca_sc_555(r).pop("repo_bytes")),
                 "须带 repo_sha256/repo_bytes 与磁盘 docs/index.html 对齐"),
                (lambda r, i, d: d.__setitem__("repo_sha256", "zz"),
                 "磁盘页指纹 repo_bytes/repo_sha256 须同时为"),
                (lambda r, i, d: _cca_pf_555(r).__setitem__("version", None),
                 "version 在页面通过时须为非空字符串"),
                (lambda r, i, d: d.__setitem__("repo_bytes", True),
                 "磁盘页指纹 repo_bytes/repo_sha256 须同时为"),
                (lambda r, i, d: _cca_sc_555(r).__setitem__("present", "yes"),
                 "site_copy.present 须为布尔"),
            )
            for _mut_555, _expect_555 in _cca_cases_555:
                _joined_555 = _cca_mut_555(_mut_555)
                if _expect_555 not in _joined_555:
                    _ok_555 = False
                    print("quality_audit: selftest round555 miss %s -> %s"
                          % (_expect_555, _joined_555[:240]))
                    break
            else:
                _ok_555 = True
            cca_index_reject_ok_555 = _ok_555
        except Exception as _e:  # noqa: BLE001
            print("quality_audit: selftest round555 negative error %s: %s" % (type(_e).__name__, _e))
        record("closing-index-align-page-version-and-disk-fingerprints-rejects-fifteen-drifts",
               cca_index_reject_ok_555)

        # 第514轮追加两条：评估共享模块抽离风险后不改结构，改为七支脚本本地路径守卫与异常摘要的差分一致性测试，
        # 以及成功行/失败恢复路径的绝对路径排查夹具。
        import importlib.util
        suite_names_514 = [
            "check_script_inventory", "check_count_claims", "audit_skill_plans",
            "check_leveling_budget", "check_page_freshness", "sync_site", "quality_audit",
        ]
        scripts_dir_514 = os.path.dirname(os.path.abspath(__file__))
        old_dwb_514 = sys.dont_write_bytecode
        old_path_514 = list(sys.path)
        modules_514 = {}
        load_ok_514 = True
        try:
            sys.dont_write_bytecode = True
            if scripts_dir_514 not in sys.path:
                sys.path.insert(0, scripts_dir_514)
            for name in suite_names_514:
                if name == "quality_audit":
                    modules_514[name] = sys.modules[__name__]
                else:
                    fpath = os.path.join(scripts_dir_514, name + ".py")
                    spec = importlib.util.spec_from_file_location("qa_parity_514_" + name, fpath)
                    if spec is None or spec.loader is None:
                        load_ok_514 = False
                        break
                    mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(mod)
                    modules_514[name] = mod
        except Exception:
            load_ok_514 = False
        finally:
            sys.dont_write_bytecode = old_dwb_514
            sys.path[:] = old_path_514
        root_abs_514 = os.path.abspath(ROOT)
        td_abs_514 = os.path.abspath(td)
        needles_514 = [root_abs_514, td_abs_514]
        guard_cases_514 = [
            ("report -> data/count_claim_report.json", []),
            ("script_inventory: README 目录树 scripts/ 已登记 17 支 / 实际 17 支", []),
            ("ok " + os.path.join(root_abs_514, "data", "x.json"), [root_abs_514]),
            ("fail " + os.path.join(td_abs_514, "data", "y.json") + " (PermissionError)", [td_abs_514]),
            ("order " + td_abs_514 + "/a " + root_abs_514 + "/b " + td_abs_514 + "/c", [root_abs_514, td_abs_514]),
            ("sibling " + root_abs_514 + "-extra/x.py", []),
            ("embedded x" + root_abs_514 + "/x.py", []),
            ("quote '" + root_abs_514 + "'", [root_abs_514]),
        ]
        parity_ok_514 = load_ok_514 and len(modules_514) == len(suite_names_514)
        reference_514 = None
        if load_ok_514:
            for name in suite_names_514:
                mod = modules_514[name]
                if not (callable(getattr(mod, "_path_leaks", None))
                        and callable(getattr(mod, "_exception_summary", None))):
                    parity_ok_514 = False
                    break
                guard_results = [mod._path_leaks(text, needles_514) for text, _ in guard_cases_514]
                if any(got != exp for got, (_, exp) in zip(guard_results, guard_cases_514)):
                    parity_ok_514 = False
                    break
                e1 = PermissionError(13, "Permission denied", os.path.join(td_abs_514, "data", "x.json"))
                e2 = RuntimeError("line1 %s\nline2 %s" % (root_abs_514, td_abs_514))
                e3 = RuntimeError("恢复失败 %s 与 %s\n下一行" % (root_abs_514, os.path.join(td_abs_514, "z.json")))
                e3.filename = os.path.join(root_abs_514, "a.py")
                e3.filename2 = os.path.join(td_abs_514, "b.py")
                summaries = [mod._exception_summary(e, base=td) for e in (e1, e2, e3)]
                if any("\n" in summary or mod._path_leaks(summary, needles_514) != [] for summary in summaries):
                    parity_ok_514 = False
                    break
                snapshot = (guard_results, summaries)
                if reference_514 is None:
                    reference_514 = snapshot
                elif snapshot != reference_514:
                    parity_ok_514 = False
                    break
        record("path-hygiene-helpers-parity-across-seven-scripts-on-fixture-corpus", parity_ok_514)

        success_lines_514 = {
            "check_script_inventory": "script_inventory report -> data/script_inventory_report.json",
            "check_count_claims": "claims 204: report -> data/count_claim_report.json",
            "audit_skill_plans": "report -> data/skill_plan_audit.json",
            "check_leveling_budget": "report -> data/leveling_budget_report.json",
            "check_page_freshness": "report -> data/page_freshness_report.json",
            "sync_site": "synced bytes=26 sha256=76cc",
            "quality_audit": "selftest-report -> data/selftest_summary_report.json",
        }
        fixtures_ok_514 = load_ok_514 and set(success_lines_514) == set(suite_names_514)
        if fixtures_ok_514:
            for name in suite_names_514:
                mod = modules_514[name]
                success_line = success_lines_514[name]
                if mod._path_leaks(success_line, needles_514) != []:
                    fixtures_ok_514 = False
                    break
                raw_success_hit = mod._path_leaks(success_line + " " + root_abs_514 + "/x", needles_514)
                if raw_success_hit != [root_abs_514]:
                    fixtures_ok_514 = False
                    break
                e_write = PermissionError(13, "Permission denied", os.path.join(td_abs_514, "data", "report.json"))
                e_read = OSError(5, "Input/output error\nsecond line", root_abs_514)
                e_read.filename2 = os.path.join(td_abs_514, "other.json")
                write_line = "写入失败：data/report.json (%s: %s)" % (
                    type(e_write).__name__, mod._exception_summary(e_write, base=td))
                read_line = "重读失败 (%s: %s)" % (
                    type(e_read).__name__, mod._exception_summary(e_read, base=td))
                combined = success_line + "\n" + write_line + "\n" + read_line
                if mod._path_leaks(combined, needles_514) != []:
                    fixtures_ok_514 = False
                    break
                raw_failure = write_line + " " + td_abs_514 + "/data/report.json"
                if mod._path_leaks(raw_failure, needles_514) != [td_abs_514]:
                    fixtures_ok_514 = False
                    break
        record("success-line-and-failure-recovery-fixtures-stay-relative-and-guard-is-symmetric", fixtures_ok_514)

        # 第515轮追加一条：直接调用六支带 write_report() 的脚本在临时目录真实触发写入失败与重读失败，
        # 验证真实失败输出通道单行含相对报告路径且零泄漏，再沿同通道注入绝对路径诊断行证明守卫会变红。
        import contextlib
        import io
        writers_515 = [
            "check_script_inventory", "check_count_claims", "audit_skill_plans",
            "check_leveling_budget", "check_page_freshness", "quality_audit",
        ]
        failure_channel_ok_515 = load_ok_514
        channel_lines_515 = []
        if failure_channel_ok_515:
            for name in writers_515:
                mod = modules_514.get(name)
                if mod is None or not callable(getattr(mod, "write_report", None)):
                    failure_channel_ok_515 = False
                    break
                rel = getattr(mod, "REPORT_REL", "data/quality_report.json")
                if not isinstance(rel, str) or not rel or os.path.isabs(rel):
                    failure_channel_ok_515 = False
                    break
                bad_path_515 = os.path.join(td, "missing-515-" + name, "report.json")
                buf_bad_515 = io.StringIO()
                try:
                    with contextlib.redirect_stdout(buf_bad_515):
                        rc_bad_515 = mod.write_report({"ok": True, "n": 1}, path=bad_path_515, label=rel)
                except Exception:
                    rc_bad_515 = None
                out_bad_515 = buf_bad_515.getvalue()
                if (rc_bad_515 != 2 or out_bad_515.count("\n") != 1 or rel not in out_bad_515
                        or "写报告失败" not in out_bad_515):
                    failure_channel_ok_515 = False
                    break
                channel_lines_515.append(out_bad_515)
                reread_path_515 = os.path.join(td, "reread-515-" + name + ".json")

                def boom_515(_p):
                    raise PermissionError("first line\ndenied " + os.path.join(td, "x-515.json"))

                buf_read_515 = io.StringIO()
                try:
                    with contextlib.redirect_stdout(buf_read_515):
                        rc_read_515 = mod.write_report({"ok": True, "n": 1}, path=reread_path_515,
                                                       reader=boom_515, label=rel)
                except Exception:
                    rc_read_515 = None
                out_read_515 = buf_read_515.getvalue()
                if (rc_read_515 != 1 or out_read_515.count("\n") != 1 or rel not in out_read_515
                        or "写后校验读取失败" not in out_read_515):
                    failure_channel_ok_515 = False
                    break
                channel_lines_515.append(out_read_515)
        if failure_channel_ok_515:
            channel_515 = "\n".join(channel_lines_515)
            if _path_leaks(channel_515, (root_abs_514, td_abs_514)) != []:
                failure_channel_ok_515 = False
            else:
                inj_td_515 = ("quality_audit: 写后校验读取失败：data/quality_report.json "
                              "(PermissionError: denied %s)" % os.path.join(td_abs_514, "x-515.json"))
                inj_root_515 = ("quality_audit: 写报告失败：data/quality_report.json "
                                "(PermissionError: denied %s)" % os.path.join(root_abs_514, "README.md"))
                both_515 = channel_515 + "\n" + inj_td_515 + "\n" + inj_root_515
                failure_channel_ok_515 = (
                    _path_leaks(channel_515 + "\n" + inj_td_515, (root_abs_514, td_abs_514)) == [td_abs_514]
                    and _path_leaks(channel_515 + "\n" + inj_root_515, (root_abs_514, td_abs_514)) == [root_abs_514]
                    and _path_leaks(both_515, (root_abs_514, td_abs_514)) == [root_abs_514, td_abs_514]
                    and _path_leaks(both_515, (td_abs_514, root_abs_514)) == [td_abs_514, root_abs_514]
                )
        record("write-report-failure-channels-are-probed-through-real-module-outputs", failure_channel_ok_515)


    fails = sum(1 for _, ok in results if not ok)
    print("quality_audit: selftest %d/%d passed" % (len(results) - fails, len(results)))
    return 0 if fails == 0 else 1


def write_report(report, path=None, reader=None, label=None):
    """写报告后重读并核对：0=成功、1=写后读取/解析失败或内容不一致、2=写入失败。

    reader 可注入（默认按 UTF-8 读回文本），label 为稳定相对标签，诊断不带临时绝对路径。
    """
    path = path or os.path.join(D, "quality_report.json")
    label = label or "data/quality_report.json"
    base = os.path.dirname(os.path.abspath(path))
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    except OSError as e:
        print("quality_audit: 写报告失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 2
    if reader is None:
        def reader(p):
            with open(p, encoding="utf-8") as f:
                return f.read()
    try:
        raw = reader(path)
    except Exception as e:  # noqa: BLE001
        print("quality_audit: 写后校验读取失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    try:
        reread = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print("quality_audit: 写后校验解析失败：%s (%s: %s)" % (label, type(e).__name__, _exception_summary(e, base)))
        return 1
    if reread != report:
        print("quality_audit: 写后校验不一致：%s" % label)
        return 1
    return 0


def main():
    if "--selftest" in sys.argv:
        return _run_selftest_all()
    if "--write-selftest-report" in sys.argv:
        return _run_selftest_all(summary_path=os.path.join(D, "selftest_summary_report.json"))
    heroes = load("heroes.json")
    rules = load("rules.json")
    inference = load("inference.json")
    matchups = load("matchups.json")
    items = load("items.json")
    tactics = load("tactics.json")
    talents = load("talents.json")
    neutral = load("neutral_items.json")
    patch_stats = load("patch_stats.json")
    hero_builds = load("hero_builds.json")

    # ---- 第528轮：schema 与核心数据字段只读契约 ----
    _schema_issues = []
    _schema_load_failed = False
    try:
        with open(os.path.join(ROOT, "schema", "knowledge-schema.json"), encoding="utf-8") as _sf:
            _schema_doc = json.load(_sf)
        _schema_datasets = {
            "hero": (heroes or {}).get("heroes") or [],
            "item": (items or {}).get("items") or [],
            "matchup": (matchups or {}).get("matchups") or [],
            "tactic_timing": (tactics or {}).get("timings") or [],
            "patch_stats_hero": (patch_stats or {}).get("heroes") or [],
            "hero_build": list(((hero_builds or {}).get("heroes") or {}).values()),
        }
        _schema_issues = _schema_contract_issues(_schema_doc, _schema_datasets)
    except Exception as _e:  # noqa: BLE001
        _schema_load_failed = True
        err(f"knowledge-schema.json: 读取/解析失败 {type(_e).__name__}: {_e}")
    if _schema_issues:
        for _si in _schema_issues:
            err("knowledge-schema.json: %s" % _si)
    _schema_problem_count = len(_schema_issues) + (1 if _schema_load_failed else 0)
    INFO.append(
        "schema_contract: schema/knowledge-schema.json 六类核心定义与当前数据字段只读核对"
        "（顶层、嵌套对象与 public_counts 映射 required 全命中、声明属性无幽灵、实际字段无未声明、枚举/范围与映射键属装备库；问题 %d）"
        % _schema_problem_count
    )

    # ---- 基础结构 ----
    hero_ids = set()
    if heroes:
        hs = heroes.get("heroes", [])
        if not isinstance(hs, list):
            err("heroes.json: heroes 不是数组")
            hs = []
        for h in hs:
            if not h.get("id"):
                err("heroes.json: 缺少 id 的条目")
                continue
            hero_ids.add(h["id"])
        dup = [k for k, v in Counter(h["id"] for h in hs).items() if v > 1]
        if dup:
            err(f"heroes.json: 重复 id {dup}")
        if len(hs) < 100:
            warn(f"heroes.json: 仅 {len(hs)} 个英雄，可能缺新英雄")
        # 别名重复（同一英雄内）
        for h in hs:
            al = h.get("aliases") or []
            d = [k for k, v in Counter(al).items() if v > 1]
            if d:
                err(f"heroes.json: {h['id']} aliases 重复 {d}")

    rule_ids = set()
    if rules:
        for r in rules.get("principles", []):
            if not r.get("id"):
                err("rules.json: 缺少 id")
                continue
            rule_ids.add(r["id"])
            for f in ("category", "title", "statement", "certainty"):
                if not r.get(f):
                    err(f"rules.json: {r['id']} 缺少字段 {f}")
            if r.get("certainty") not in ("verified", "reasoned", "assumption", "stable"):
                warn(f"rules.json: {r['id']} certainty={r.get('certainty')} 非标准值")
        dup = [k for k, v in Counter(x["id"] for x in rules["principles"]).items() if v > 1]
        if dup:
            err(f"rules.json: 重复 id {dup}")

    # ---- 推理层 ----
    inf_ids = set()
    if inference:
        for i in inference.get("inferences", []):
            if not i.get("id"):
                err("inference.json: 缺少 id")
                continue
            inf_ids.add(i["id"])
            for f in ("title", "derivation", "conclusion", "application", "confidence"):
                if not i.get(f):
                    err(f"inference.json: {i['id']} 缺少字段 {f}")
            if i.get("confidence") not in ("verified", "reasoned", "assumption"):
                err(f"inference.json: {i['id']} confidence={i.get('confidence')} 非法")
            for p in i.get("premises", []):
                if p not in rule_ids and p not in inf_ids:
                    err(f"inference.json: {i['id']} premise 引用不存在的 id: {p}")
            if not i.get("premises"):
                warn(f"inference.json: {i['id']} 无 premises")
        dup = [k for k, v in Counter(x["id"] for x in inference["inferences"]).items() if v > 1]
        if dup:
            err(f"inference.json: 重复 id {dup}")

    # ---- 克制层 ----
    if matchups:
        legend = set(matchups.get("meta", {}).get("basis_legend", {}))
        seen = {}
        for m in matchups.get("matchups", []):
            h, t, rel, basis = m.get("hero_id"), m.get("target_id"), m.get("relation"), m.get("basis")
            for f in ("hero_id", "target_id", "relation", "reason", "basis"):
                if not m.get(f):
                    err(f"matchups.json: 缺少字段 {f} -> {h} {t}")
            if rel not in ("counter", "countered_by", "synergy"):
                err(f"matchups.json: 非法 relation {rel} ({h}->{t})")
            if legend and basis not in legend:
                err(f"matchups.json: 非法 basis {basis} ({h}->{t})")
            if hero_ids and h not in hero_ids:
                err(f"matchups.json: hero_id 不存在 {h}")
            if hero_ids and t not in hero_ids:
                err(f"matchups.json: target_id 不存在 {t}")
            if h == t:
                err(f"matchups.json: 自指 {h}")
            key = (h, t)
            if key in seen:
                err(f"matchups.json: 重复 pair {h}->{t}")
            seen[key] = 1
            rev = (t, h)
            if rev in seen:
                INFO.append(f"matchups.json: 双向成对记录 {h}<->{t}（counter/countered_by 或 synergy 双写，属同一对关系的两种表述）")

        if hero_ids:  # 覆盖度：每英雄至少一条克制/配合记录
            cov = {h: 0 for h in hero_ids}
            for m in matchups.get("matchups", []):
                for k in (m.get("hero_id"), m.get("target_id")):
                    if k in cov:
                        cov[k] += 1
            zero = [h for h, c in cov.items() if c == 0]
            if zero:
                INFO.append(f"matchups.json: 覆盖度 {len(cov) - len(zero)}/{len(cov)} 英雄至少有 1 条记录；"
                            f"尚无覆盖({len(zero)}): {', '.join(sorted(zero))}")

    # ---- 装备层 ----
    if items:
        cats = set()
        item_ids = set()
        allowed_extra = {"mobility", "consumable", "magic"}
        for it in items.get("items", []):
            for f in ("id", "name_zh", "name_en", "category", "purpose", "coach_note", "source"):
                if not it.get(f):
                    err(f"items.json: {it.get('id')} 缺少字段 {f}")
            if it.get("id"):
                item_ids.add(it["id"])
            cats.add(it.get("category"))
            for p in it.get("core_for", []):
                if not isinstance(p, int) or not 1 <= p <= 5:
                    err(f"items.json: {it.get('id')} core_for 值非法 {p}")
            seen_targets = set()
            for ct in it.get("counter_targets", []) or []:
                tid = ct.get("hero_id")
                for f in ("hero_id", "relation", "reason"):
                    if not ct.get(f):
                        err(f"items.json: {it.get('id')} counter_targets 缺少 {f}")
                if ct.get("relation") not in ("counter", "countered_by", "synergy"):
                    err(f"items.json: {it.get('id')} counter_targets relation 非法 {ct.get('relation')}")
                if hero_ids and tid not in hero_ids:
                    err(f"items.json: {it.get('id')} counter_targets 英雄不存在 {tid}")
                if tid in seen_targets:
                    err(f"items.json: {it.get('id')} counter_targets 重复目标 {tid}")
                seen_targets.add(tid)
        dup = [k for k, v in Counter(x["id"] for x in items["items"]).items() if v > 1]
        if dup:
            err(f"items.json: 重复 id {dup}")
        unknown = cats - allowed_extra - {"defensive", "utility", "support", "damage", "offensive"}
        if unknown:
            warn(f"items.json: 未登记的 category {unknown}")
        build_variants = set()
        hero_tags = {t for h in (heroes or {}).get("heroes", []) for t in (h.get("tags") or [])}
        for b in items.get("builds", []):
            variant = b.get("variant")
            if not variant:
                err(f"items.json: builds[{b.get('position')}] 缺少 variant")
            if b.get("position") not in (1, 2, 3, 4, 5):
                err(f"items.json: builds[{b.get('position')}] position 非法")
            for f in ("role_name", "coach_note", "patch"):
                if not b.get(f):
                    err(f"items.json: builds[{variant}] 缺少字段 {f}")
            for field in ("core_items", "situational"):
                vals = b.get(field, []) or []
                if not isinstance(vals, list) or len(vals) < (3 if field == "core_items" else 2):
                    err(f"items.json: builds[{variant}] {field} 数量不足")
                for iid in vals:
                    if item_ids and iid not in item_ids:
                        err(f"items.json: builds[{b.get('position')}] {field} 引用不存在装备 {iid}")
            all_ids = (b.get("core_items", []) or []) + (b.get("situational", []) or [])
            if len(all_ids) != len(set(all_ids)):
                warn(f"items.json: builds[{variant}] core/situational 有重复装备")
            applies = b.get("applies_to_tags", []) or []
            if not isinstance(applies, list):
                err(f"items.json: builds[{variant}] applies_to_tags 不是数组")
                applies = []
            if not applies and not str(variant).endswith("-skeleton"):
                err(f"items.json: builds[{variant}] 非骨架模板缺少 applies_to_tags")
            for tag in applies:
                if hero_tags and tag not in hero_tags:
                    err(f"items.json: builds[{variant}] applies_to_tags 引用不存在英雄标签 {tag}")
            if applies:
                matched_heroes = [h for h in (heroes or {}).get("heroes", []) if h.get("position") == b.get("position") and set(applies).issubset(set(h.get("tags") or []))]
                if not matched_heroes:
                    err(f"items.json: builds[{variant}] 没有同位置英雄满足全部 applies_to_tags")
            src = b.get("source")
            if not isinstance(src, dict):
                err(f"items.json: builds[{variant}] source 不是对象")
            else:
                if src.get("type") not in ("stable", "reasoned", "verified", "assumption"):
                    err(f"items.json: builds[{variant}] source.type 非法 {src.get('type')}")
                refs = src.get("refs") or []
                if not isinstance(refs, list) or not refs:
                    err(f"items.json: builds[{variant}] source.refs 为空")
                for ref in refs:
                    if not isinstance(ref, str) or ":" not in ref:
                        err(f"items.json: builds[{variant}] source.ref 格式非法 {ref}")
                        continue
                    kind, ref_id = ref.split(":", 1)
                    if kind == "rules" and ref_id not in rule_ids:
                        err(f"items.json: builds[{variant}] source 引用不存在规则 {ref_id}")
                    elif kind == "inference" and ref_id not in inf_ids:
                        err(f"items.json: builds[{variant}] source 引用不存在推理 {ref_id}")
                    elif kind not in ("rules", "inference"):
                        err(f"items.json: builds[{variant}] source.ref 前缀非法 {ref}")
            build_variants.add(variant)
        if len(build_variants) != len(items.get("builds", [])):
            err("items.json: builds variant 重复")
        exp = (items.get("meta") or {}).get("build_expansion") or {}
        if exp:
            if exp.get("current_templates") != len(items.get("builds", [])):
                err(f"items.json: build_expansion.current_templates={exp.get('current_templates')} != 实际 builds {len(items.get('builds', []))}")
            if exp.get("target_templates") != 20:
                warn(f"items.json: build_expansion.target_templates 不是 20")

    # ---- 第281轮：英雄专属出装 ----
    if hero_builds:
        hb = hero_builds.get("heroes", {})
        if not isinstance(hb, dict) or not hb:
            err("hero_builds.json: heroes 不是对象或为空")
        else:
            if (hero_builds.get("meta") or {}).get("count") != len(hb):
                err("hero_builds.json: meta.count 与实际英雄数不一致")
            if set(hb) != hero_ids:
                miss = sorted(hero_ids - set(hb))
                extra = sorted(set(hb) - hero_ids)
                err(f"hero_builds.json: 英雄覆盖不完整 missing={miss[:5]} extra={extra[:5]}")
            boots = {"power-treads", "tranquil-boots", "arcane-boots", "phase-boots", "boots-of-travel", "sabatons-of-mordiggian", "guardian-greaves"}
            for hid, v in hb.items():
                if hid not in hero_ids:
                    continue
                for f in ("hero_id", "position", "core_items", "situational", "coach_note", "source", "review"):
                    if not v.get(f):
                        err(f"hero_builds.json: {hid} 缺少字段 {f}")
                core = v.get("core_items") or []
                sit = v.get("situational") or []
                early = v.get("early_items") or []
                if len(core) < 4:
                    err(f"hero_builds.json: {hid} core_items 少于 4")
                if len(sit) < 3:
                    err(f"hero_builds.json: {hid} situational 少于 3")
                for iid in core + sit + early:
                    if iid not in item_ids:
                        err(f"hero_builds.json: {hid} 引用不存在装备 {iid}")
                if len(set(core)) != len(core):
                    err(f"hero_builds.json: {hid} core_items 有重复")
                if set(core) & set(sit):
                    err(f"hero_builds.json: {hid} core/situational 有交叉")
                if len([i for i in core if i in boots]) != 1:
                    err(f"hero_builds.json: {hid} 必须且只能有一双鞋，实际 {[i for i in core if i in boots]}")
                src = v.get("source") or {}
                for f in ("type", "provider", "endpoint", "fetched_at", "patch"):
                    if not src.get(f):
                        err(f"hero_builds.json: {hid}.source 缺少 {f}")
                if src.get("patch") != "pending":
                    warn(f"hero_builds.json: {hid}.source.patch 不是 pending，需核实版本")
                rv = v.get("review") or {}
                if rv.get("status") not in ("logic-reviewed", "generated"):
                    err(f"hero_builds.json: {hid}.review.status 非法 {rv.get('status')}")

    # ---- 战术层 ----
    if tactics:
        for sec in ("draft", "decisions"):
            if sec in tactics:
                for p in (tactics[sec].get("premises") or []):
                    if p not in rule_ids and p not in inf_ids:
                        err(f"tactics.json: {sec} premise 引用不存在 {p}")

        # 阵容连协：字段完整、英雄/前提引用、id 与英雄组合去重
        combos = tactics.get("draft", {}).get("combos", [])
        if not isinstance(combos, list):
            err("tactics.json: draft.combos 不是数组")
        else:
            combo_ids = set()
            combo_sets = set()
            required = ("id", "title", "heroes", "type", "win_condition", "execution",
                        "timing", "key_items", "counters", "mechanism_tags", "premises",
                        "confidence", "source", "note")
            for c in combos:
                cid = c.get("id") or "<missing>"
                if c.get("id"):
                    if cid in combo_ids:
                        err(f"tactics.json: combo id 重复 {cid}")
                    combo_ids.add(cid)
                for f in required:
                    if not c.get(f):
                        err(f"tactics.json: combo {cid} 缺少字段 {f}")
                if c.get("type") not in ("teamfight", "pickoff", "push", "global", "sustain"):
                    err(f"tactics.json: combo {cid} type 非法 {c.get('type')}")
                if c.get("confidence") not in ("verified", "reasoned", "assumption"):
                    err(f"tactics.json: combo {cid} confidence 非法 {c.get('confidence')}")
                hs = c.get("heroes", [])
                if not isinstance(hs, list) or len(hs) < 3:
                    err(f"tactics.json: combo {cid} 英雄数不足 3")
                else:
                    if len(set(hs)) != len(hs):
                        err(f"tactics.json: combo {cid} 英雄重复 {hs}")
                    if hero_ids and set(hs) - hero_ids:
                        err(f"tactics.json: combo {cid} 引用不存在英雄 {sorted(set(hs) - hero_ids)}")
                    key = tuple(sorted(hs))
                    if key in combo_sets:
                        err(f"tactics.json: combo 英雄组合重复 {hs}")
                    combo_sets.add(key)
                if not isinstance(c.get("execution"), list):
                    err(f"tactics.json: combo {cid} execution 不是数组")
                for p in (c.get("premises") or []):
                    if p not in rule_ids and p not in inf_ids:
                        err(f"tactics.json: combo {cid} premise 引用不存在 {p}")

    # ---- 天赋 / 中立 ----
    if talents:
        th = talents.get("heroes", {})
        if isinstance(th, dict):
            if hero_ids and set(th) - hero_ids:
                err(f"talents.json: 含 heroes.json 中没有的英雄 {sorted(set(th) - hero_ids)}")
            if hero_ids and hero_ids - set(th):
                warn(f"talents.json: 缺少英雄 {sorted(hero_ids - set(th))}")
            for hid, v in th.items():
                lv = v.get("levels", [])
                if len(lv) != 4:
                    err(f"talents.json: {hid} 层数 {len(lv)} != 4")
                for L in lv:
                    if len(L.get("options", [])) != 2:
                        err(f"talents.json: {hid} L{L.get('level')} 选项数 != 2")
    if neutral:
        cls = neutral.get("classes", {})
        for k, v in cls.items():
            groups = v if isinstance(v, list) else v.get("groups", [])
            if len(groups) != 4:
                err(f"neutral_items.json: class {k} 组数 {len(groups)} != 4")
            for g in groups:
                if not isinstance(g, dict) or len(g.get("options", [])) != 3:
                    err(f"neutral_items.json: class {k} 有分组不是 3 件选项")
    if patch_stats:
        ps = patch_stats.get("heroes", [])
        if not isinstance(ps, list):
            err("patch_stats.json: heroes 不是数组")
            ps = []
        if len(ps) != len(hero_ids):
            warn(f"patch_stats.json: 英雄数 {len(ps)} != heroes.json {len(hero_ids)}")
        seen = set()
        for h in ps:
            hid = h.get("id")
            if not hid:
                err("patch_stats.json: 缺少 id")
                continue
            if hid in seen:
                err(f"patch_stats.json: 重复 id {hid}")
            seen.add(hid)
            if hero_ids and hid not in hero_ids:
                err(f"patch_stats.json: 引用不存在的英雄 {hid}")
            if h.get("tier") not in ("S", "A", "B", "C", "D"):
                err(f"patch_stats.json: {hid} tier 非法 {h.get('tier')}")
            for field in ("win_rate", "pick_rate"):
                v = h.get(field)
                if not isinstance(v, (int, float)) or not (0 <= v <= 100):
                    err(f"patch_stats.json: {hid} {field} 越界 {v}")
        keys = {"S", "A", "B", "C", "D"}
        meta = patch_stats.get("meta", {})
        if meta.get("patch_purity") != "mixed":
            warn("patch_stats.json: patch_purity 不是 mixed，请确认统计窗口是否纯当前补丁")
        tiers = patch_stats.get("tiers", {})
        if set(tiers) != keys:
            warn("patch_stats.json: tiers 键不是 S/A/B/C/D")
        else:
            flat = [x for k in keys for x in tiers.get(k, [])]
            if len(flat) != len(ps) or set(flat) != seen:
                err("patch_stats.json: tiers 与 heroes 不一致")

    # ---- index 计数同步 ----
    idx = json.loads((Path(ROOT) / "index.json").read_text(encoding="utf-8")) if os.path.exists(os.path.join(ROOT, "index.json")) else None
    hero_base = load("hero_base.json")
    ability_base = load("ability_base.json")
    item_base = load("item_base.json")
    matchup_stats = load("matchup_stats.json")

    # ---- 第532轮： matchup_stats/patch_stats 统计源 meta 与分源条目只读契约 ----
    _stats_issues_532 = _stats_source_contract_issues(matchup_stats, patch_stats, heroes)
    for _st_issue in _stats_issues_532:
        err("stats_source_contract: %s" % _st_issue)
    INFO.append(
        "stats_source_contract: matchup_stats 与 patch_stats 的 meta 计数/分源条目数量/逐项算术"
        "与 validation 阈值样本只读核对（count↔heroes 覆盖、games 合计、阈值守恒、分档与 top 排行；问题 %d）"
        % len(_stats_issues_532)
    )

    # ---- 7.42a 已上线关键改动回归检查 ----
    # 这些是官方 7.42a 明确改过的数值/描述；旧稿若残留会在教练端给出过时数字。
    if ability_base:
        def _attrib(entry, key):
            for a in entry.get("attrib", []):
                if a.get("key") == key:
                    return a.get("value")
            return None

        def _field(entry, key):
            if key in entry:
                return entry[key]
            return _attrib(entry, key)

        _expected = [
            ("medusa_stone_gaze", "duration", ["4.5", "5", "5.5"],
             "美杜莎石化凝视持续应为 4.5/5/5.5 秒"),
            ("sven_gods_strength", "bonus_slow_resistance", "30%",
             "斯温神之力量减速抗性应为 30%"),
            ("beastmaster_summon_thunderhide", "thunderhide_base_max_health", "2100",
             "兽王雷肤兽 7.42a 基础生命应为 2100"),
            ("beastmaster_summon_thunderhide", "thunderhide_base_magic_resistance", "30%",
             "兽王雷肤兽 7.42a 基础魔抗应为 30%"),
            ("beastmaster_summon_thunderhide", "thunderhide_slam_slow_duration", "2",
             "兽王雷肤兽 Slam 减速 7.42a 应为 2 秒"),
            ("huskar_burning_spear", "burn_damage_max_pct", "0.6%",
             "哈斯卡沸血之矛 7.42a 最大生命燃烧应为 0.6%"),
            ("huskar_life_break", "cooldown", ["15", "13", "11"],
             "哈斯卡牺牲 7.42a CD 应为 15/13/11"),
            ("huskar_life_break", "jump_magic_resistance", "80%",
             "哈斯卡牺牲跳跃魔抗 7.42a 应为 80%"),
            ("broodmother_spawn_spiderlings", "mana_cost", ["100", "125", "150"],
             "育母蜘蛛孵化蜘蛛 7.42a 蓝耗应为 100/125/150"),
            ("faceless_void_time_dilation", "damage_per_stack", ["9", "10", "11", "12"],
             "虚空时间膨胀 7.42a 每层 DPS 应为 9/10/11/12"),
            ("phantom_assassin_stifling_dagger", "attack_factor_tooltip", ["25%", "40%", "55%", "70%"],
             "幻影刺客窒息之刃 7.42a 攻击系数应为 25/40/55/70%"),
            ("phantom_assassin_phantom_strike", "bonus_attack_speed", ["75", "100", "125", "150"],
             "幻影刺客幻影突袭 7.42a 攻速应为 75/100/125/150"),
            ("riki_smoke_screen", "cooldown", ["16", "15", "14", "13"],
             "力丸烟幕 7.42a CD 应为 16/15/14/13"),
            ("troll_warlord_berserkers_rage", "bonus_move_speed", ["15", "20", "25", "30"],
             "巨魔狂战士之怒 7.42a 移速应为 15/20/25/30"),
            ("troll_warlord_battle_trance", "movement_speed", "30%",
             "巨魔战斗专注 7.42a 移速应为 30%"),
            ("juggernaut_healing_ward", "mana_cost", "110",
             "主宰治疗守卫 7.42a 蓝耗应为 110"),
            ("juggernaut_bladeform", "max_stacks", "12",
             "主宰剑心犹在 7.42a 最大层数应为 12"),
            ("lycan_pack_hunter", "mark_radius", "1200",
             "狼人狼群猎手 7.42a 标记范围应为 1200"),
            ("lina_flame_cloak", "flame_cloak_duration", "8",
             "莉娜烈焰斗篷 7.42a 持续应为 8 秒"),
            ("lina_flame_cloak", "magic_resistance", "40%",
             "莉娜烈焰斗篷 7.42a 魔抗应为 40%"),
            ("brewmaster_thunder_clap", "movement_slow", ["20%", "30%", "40%", "50%"],
             "酒仙雷霆一击 7.42a 移速减速应为 20/30/40/50%"),
            ("brewmaster_thunder_clap", "attack_speed_slow", ["20", "30", "40", "50"],
             "酒仙雷霆一击 7.42a 攻速减速应为 20/30/40/50"),
            ("shadow_demon_disruption", "illusion_flat_damage", ["15", "30", "45", "60"],
             "暗影恶魔崩裂禁锢 7.42a 额外基础攻击应为 15/30/45/60"),
            ("shadow_shaman_shackles", "cooldown", ["15", "14", "13", "12"],
             "暗影萨满枷锁 7.42a CD 应为 15/14/13/12"),
            ("largo_amphibian_rhapsody", "max_stacks", ["4", "5", "6"],
             "朗戈两栖狂想曲 7.42a 最大叠加应为 4/5/6"),
            ("gyrocopter_flak_cannon", "cooldown", "24",
             "直升机高射火炮 7.42a CD 应为 24 秒"),
            ("necrolyte_reapers_scythe", "cooldown", "95",
             "瘟疫法师死神镰刀 7.42a CD 应为 95 秒"),
            ("riki_backstab", "bonus_xp_kill", ["100", "200", "300"],
             "力丸刀光谍影 7.42a 击杀额外经验应为 100/200/300"),
            ("riki_backstab", "bonus_xp_assist", "50",
             "力丸刀光谍影 7.42a 助攻额外经验应为 50"),
            ("kez_talon_toss", "damage", ["80", "140", "200", "260"],
             "凯利爪飞掷 7.42a 伤害应为 80/140/200/260"),
            ("phantom_lancer_illusory_armaments", "outgoing_floor", "15%",
             "幻影长矛手灵幻兵械 7.42a 最低输出应为 15%"),
            ("snapfire_firesnap_cookie", "cooldown", ["17", "16", "15", "14"],
             "电炎绝手龙炎饼干 7.42a CD 应为 17/16/15/14"),
            ("skeleton_king_bone_guard", "mana_cost", ["70", "85", "100", "115"],
             "冥魂大帝白骨护卫 7.42a 蓝耗应为 70/85/100/115"),
            ("grimstroke_dark_artistry", "damage", ["110", "160", "210", "260"],
             "天涯墨客绝笔 7.42a 伤害应为 110/160/210/260"),
            ("grimstroke_dark_portrait", "images_movespeed_bonus", "25%",
             "天涯墨客暗绘 7.42a 幻象移速加成应为 25%"),
            ("snapfire_lil_shredder", "mana_cost", ["60", "65", "70", "75"],
             "电炎绝手霹雳铁手 7.42a 蓝耗应为 60/65/70/75"),
            ("abaddon_withering_mist", "max_heal_reduction_pct", "35%",
             "亚巴顿凋零迷雾 7.42a 最大生命回复减少应为 35%"),
            ("primal_beast_colossal", "slow_resistance_per_100_max_health", "0.75%",
             "原始兽庞 7.42a 每 100 最大生命减速抗性应为 0.75%"),
            ("naga_siren_eelskin", "evasion_per_naga", "5%",
             "娜迦海妖鳗鱼皮 7.42a 闪避应为 5%"),
            ("naga_siren_eelskin", "radius", "1200",
             "娜迦海妖鳗鱼皮 7.42a 范围应为 1200"),
            ("grimstroke_soul_chain", "cast_range", "800",
             "天涯墨客缚魂 7.42a 施法距离应为 800"),
            ("sven_wrath_of_god", "bonus_damage_per_str", "0.15 + 0.01 * 等级",
             "斯温神之愤怒 7.42a 每点力量系数应为 0.15 + 0.01 * 等级"),
            ("visage_silent_as_the_grave", "cooldown", "45.5 - 0.5 * 等级",
             "维萨吉静如古墓 7.42a 冷却应为 45.5 - 0.5 * 等级"),
            ("dazzle_nothl_projection", "shard_cast_range_bonus", "200",
             "戴泽虚无投影 7.42a 魔晶额外施法距离应为 200"),
            ("dazzle_nothl_projection", "shard_leash_distance_bonus", "450",
             "戴泽虚无投影 7.42a 魔晶额外束缚距离应为 450"),
            ("dazzle_nothl_projection", "shard_total_cast_range", "650",
             "戴泽虚无投影 7.42a 总施法距离应为 650"),
            ("dazzle_nothl_projection", "shard_total_leash_distance", "2050",
             "戴泽虚无投影 7.42a 总束缚距离应为 2050"),
            ("sandking_burrowstrike", "scepter_cast_range", ["975", "1050", "1125", "1200"],
             "沙王掘地穿刺神杖施法距离应为 975/1050/1125/1200"),
            ("sandking_burrowstrike", "scepter_trail_delay", "0.8",
             "沙王掘地穿刺神杖尖刺延迟应为 0.8 秒"),
            ("sandking_burrowstrike", "scepter_stinger_damage_pct", "70%",
             "沙王掘地穿刺神杖尾螫伤害 7.42a 应为 70%"),
            ("sandking_scorpion_strike", "inner_radius", ["120", "140", "160", "180"],
             "沙王尾螫内圈半径应为 120/140/160/180"),
            ("sandking_scorpion_strike", "inner_damage_bonus", "40%",
             "沙王尾螫内圈额外伤害应为 40%"),
            ("morphling_replicate", "scepter_echo_count", "2",
             "变体精灵神杖回声数量应为 2"),
            ("morphling_replicate", "scepter_echo_cast_delay", "0.2",
             "变体精灵神杖回声间隔应为 0.2 秒"),
            ("morphling_replicate", "scepter_echo_damage_outgoing_pct", "50% / 25%",
             "变体精灵神杖两段回声效果应为 50%/25%"),
            ("morphling_replicate", "scepter_echo_search_radius", "450",
             "变体精灵神杖回声搜索半径应为 450"),
        ]
        for key, field, want, why in _expected:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少 7.42a 核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}（7.42a）")

        _morph = ability_base.get("abilities", {}).get("morphling_replicate")
        if not _morph:
            err("ability_base.json: 缺少 morphling_replicate")
        else:
            _excluded = _attrib(_morph, "scepter_echo_excluded_abilities")
            if not isinstance(_excluded, list) or "Snapfire: Gobble Up" not in _excluded:
                err("ability_base.json: morphling_replicate 神杖排除清单缺少 Snapfire: Gobble Up")
            if not isinstance(_excluded, list) or len(_excluded) != 7:
                err(f"ability_base.json: morphling_replicate 神杖排除清单应为 7 项，实际 {len(_excluded) if isinstance(_excluded, list) else _excluded!r}")

        if neutral:
            _sb = None
            for groups in neutral.get("classes", {}).values():
                for g in (groups if isinstance(groups, list) else groups.get("groups", [])):
                    for o in g.get("options", []):
                        if o.get("id") == "safety_bubble":
                            _sb = o
            if not _sb:
                err("neutral_items.json: 缺少 safety_bubble")
            else:
                _sb_attr = _attrib(_sb, "illusion_inherited_barrier_scaling")
                if _sb_attr != "amplified by illusion damage-taken multiplier":
                    err(f"neutral_items.json: safety_bubble 幻象护盾承伤字段={_sb_attr!r}")
                _sb_desc = (_sb.get("abilities") or [{}])[0].get("description", "")
                if "amplified by that illusion's damage-taken multiplier" not in _sb_desc:
                    err("neutral_items.json: safety_bubble 描述未说明幻象护盾伤害按承伤系数放大")

        _meepo = ability_base.get("abilities", {}).get("meepo_divided_we_stand")
        if not _meepo:
            err("ability_base.json: 缺少 meepo_divided_we_stand")
        elif "last 10s" not in (_meepo.get("desc") or ""):
            err("ability_base.json: meepo_divided_we_stand.desc 未体现 7.42a 经验惩罚窗口 10 秒")

        _desc_checks = [
            ("shredder_reactive_armor", "still grant a stack",
             "伐木机活性护甲 7.42a 应说明未命中（闪避/致盲/上坡劣势）也叠层"),
            ("chaos_knight_armageddon", "once per Phantasm cast",
             "混沌骑士天劫前进 7.42a 应说明混沌之军刷新且每次仅一次"),
            ("lone_druid_spirit_bear", "6-second cooldown",
             "独行德鲁伊熊灵 7.42a 应说明神杖转移 6 秒冷却"),
            ("primal_beast_colossal", "0.75% slow resistance",
             "原始兽庞 7.42a 描述应写明 0.75% 减速抗性"),
            ("sandking_burrowstrike", "70% of Stinger damage",
             "沙王掘地穿刺 7.42a 神杖描述应写明尾螫 70% 伤害"),
            ("morphling_replicate", "Snapfire Gobble Up",
             "变体精灵神杖 7.42a 描述应包含排除清单"),
            ("sandking_scorpion_strike", "120/140/160/180",
             "沙王尾螫 7.42 描述应写明内圈半径 120/140/160/180"),
        ]
        for key, needle, why in _desc_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少 7.42a 描述核对条目 {key}")
            elif needle not in (entry.get("desc") or ""):
                err(f"ability_base.json: {key}.desc 未体现「{needle}」— {why}")

        # ---- 第208轮：Muerta 空描述回填 + Magnus 大招描述回归 ----
        _muerta_expected = [
            ("muerta_dead_shot", "damage", ["100", "175", "250", "325"],
             "弹无虚发伤害应为 100/175/250/325"),
            ("muerta_dead_shot", "ricochet_distance_multiplier", "1.5x",
             "弹无虚发跳弹距离应为施法距离 1.5 倍"),
            ("muerta_dead_shot", "ricochet_fear_duration", ["0.8", "0.95", "1.1", "1.25"],
             "弹无虚发跳弹恐惧应为 0.8/0.95/1.1/1.25 秒"),
            ("muerta_dead_shot", "scepter_bonus_damage", "125",
             "弹无虚发神杖伤害加成应为 125"),
            ("muerta_dead_shot", "scepter_ricochet_radius_growth", "300/s",
             "弹无虚发神杖跳弹半径增长应为 300/秒"),
            ("muerta_the_calling", "num_revenants", "4",
             "唤魂亡魂数量应为 4"),
            ("muerta_the_calling", "damage", ["45", "90", "135", "180"],
             "唤魂伤害应为 45/90/135/180"),
            ("muerta_the_calling", "duration", ["5", "6", "7", "8"],
             "唤魂持续时间应为 5/6/7/8 秒"),
            ("muerta_the_calling", "aura_movespeed_slow", "-20%",
             "唤魂区域减速应为 20%"),
            ("muerta_gunslinger", "double_shot_chance", ["20%", "30%", "40%", "50%"],
             "神枪在手触发几率应为 20/30/40/50%"),
            ("muerta_gunslinger", "target_search_bonus_range", "175",
             "神枪在手第二目标额外射程应为 175"),
            ("muerta_spectral_slug", "damage", "125",
             "幽魂子弹伤害应为 125"),
            ("muerta_spectral_slug", "duration", "2.25",
             "幽魂子弹虚无持续应为 2.25 秒"),
            ("muerta_spectral_slug", "bonus_spell_damage_pct", "-20%",
             "幽魂子弹魔法易伤应为 20%"),
            ("muerta_spectral_slug", "max_charges", "2",
             "幽魂子弹应为 2 充能"),
            ("muerta_spectral_slug", "charge_restore_time", "12",
             "幽魂子弹充能恢复应为 12 秒"),
            ("muerta_pierce_the_veil", "duration", "8",
             "越界持续应为 8 秒"),
            ("muerta_pierce_the_veil", "base_damage_percent", ["70%", "85%", "100%"],
             "越界基础攻击加成应为 70/85/100%"),
            ("muerta_supernatural", "stack_collection_range", "925",
             "超自然收集范围应为 925"),
            ("muerta_supernatural", "spell_amp_per_stack", "1%",
             "超自然每层技能增强应为 1%"),
            ("muerta_supernatural", "max_stacks", "5",
             "超自然最大层数应为 5"),
        ]
        for key, field, want, why in _muerta_expected:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少 Muerta 核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}（7.42a）")

        _muerta_desc_checks = [
            ("muerta_dead_shot", "ricochets", "弹无虚发描述应写明跳弹"),
            ("muerta_the_calling", "4 revenants", "唤魂描述应写明 4 个亡魂"),
            ("muerta_gunslinger", "20/30/40/50%", "神枪在手描述应写明触发几率"),
            ("muerta_spectral_slug", "2.25 seconds", "幽魂子弹描述应写明虚无持续"),
            ("muerta_pierce_the_veil", "70/85/100%", "越界描述应写明基础攻击加成"),
            ("muerta_supernatural", "925 units", "超自然描述应写明 925 范围"),
            ("magnataur_reverse_polarity", "430 radius", "Magnus 两极反转描述应写明 430 牵引半径"),
        ]
        for key, needle, why in _muerta_desc_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少 Muerta/Magnus 描述核对条目 {key}")
            elif needle not in (entry.get("desc") or ""):
                err(f"ability_base.json: {key}.desc 未体现「{needle}」— {why}")
        for key in ("muerta_dead_shot", "muerta_the_calling", "muerta_gunslinger",
                    "muerta_spectral_slug", "muerta_pierce_the_veil", "muerta_supernatural",
                    "magnataur_reverse_polarity"):
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少空描述回填条目 {key}")
            elif not (entry.get("desc") or "").strip():
                err(f"ability_base.json: {key}.desc 仍为空")

        # ---- 第209轮：核心/先天技能空描述回填回归 ----
        _innate_expected = [
            ("tinker_deploy_turrets", "drop_damage", ["40", "80", "120", "160"],
             "部署炮塔撞击伤害应为 40/80/120/160"),
            ("tinker_deploy_turrets", "missile_damage", ["20", "40", "60", "80"],
             "部署炮塔导弹伤害应为 20/40/60/80"),
            ("tinker_deploy_turrets", "turret_hp", ["40", "80", "120", "160"],
             "部署炮塔生命值应为 40/80/120/160"),
            ("tinker_deploy_turrets", "missile_target_range", ["650", "700", "750", "800"],
             "部署炮塔索敌距离应为 650/700/750/800"),
            ("tinker_deploy_turrets", "turret_duration", "4.5",
             "部署炮塔持续应为 4.5 秒"),
            ("tinker_deploy_turrets", "missile_spawn_interval", "1.5",
             "部署炮塔攻击间隔应为 1.5 秒"),
            ("tinker_deploy_turrets", "splash_pct", "50%",
             "部署炮塔导弹溅射应为 50%"),
            ("tinker_deploy_turrets", "scepter_missile_spawn_interval", "0.3",
             "部署炮塔神杖攻击间隔应为 0.3 秒"),
            ("dawnbreaker_luminosity", "attack_count", "3",
             "熠熠生辉需要 3 次攻击"),
            ("dawnbreaker_luminosity", "heal_radius", "650",
             "熠熠生辉治疗半径应为 650"),
            ("dawnbreaker_luminosity", "heal_pct", ["35%", "40%", "45%", "50%"],
             "熠熠生辉英雄治疗应为 35/40/45/50%"),
            ("dawnbreaker_luminosity", "bonus_damage", ["125%", "150%", "175%", "200%"],
             "熠熠生辉致命一击应为 125/150/175/200%"),
            ("dawnbreaker_luminosity", "allied_healing_pct", "50%",
             "熠熠生辉友军治疗系数应为 50%"),
            ("dawnbreaker_luminosity", "scepter_luminosity_attacks", "2",
             "熠熠生辉神杖应给 2 次强化攻击"),
            ("ogre_magi_dumb_luck", "mana_per_str", "6",
             "傻福每点力量最大魔法应为 6"),
            ("ogre_magi_dumb_luck", "mana_regen_per_str", "0.02",
             "傻福每点力量魔法恢复应为 0.02"),
            ("chen_zealot", "zealots", "1",
             "狂热者同时只能存在 1 个"),
            ("chen_zealot", "movement_speed_bonus", "5%",
             "狂热者控制单位移速加成应为 5%"),
            ("chen_zealot", "damage_bonus", "5%",
             "狂热者控制单位基础攻击/技能增强应为 5%"),
            ("winter_wyvern_eldwurms_edda", "tooltip_int_pct", "25%",
             "古龙诗集基础智力提升应为 25%"),
            ("undying_ceaseless_dirge", "respawn_delay", "2",
             "挽歌犹唱泉水复活延迟应为 2 秒"),
            ("death_prophet_witchcraft", "attack_damage_pct", "15%",
             "巫术精研恶灵基础攻击伤害应为 15%"),
            ("death_prophet_witchcraft", "attack_damage_per_level", "1%",
             "巫术精研恶灵每级攻击伤害增量应为 1%"),
            ("death_prophet_witchcraft", "building_damage_pct", "50%",
             "巫术精研恶灵建筑伤害应为 50%"),
            ("death_prophet_witchcraft", "heal_percent", "50%",
             "巫术精研恶灵治疗应为伤害的 50%"),
            ("death_prophet_witchcraft", "spirit_duration", "20",
             "巫术精研恶灵持续应为 20 秒"),
            ("kunkka_admirals_rum", "damage_threshold", "65%",
             "统帅朗姆酒触发阈值应为 65%"),
            ("kunkka_admirals_rum", "ghostship_absorb", "18%",
             "统帅朗姆酒延迟伤害应为 18%"),
            ("kunkka_admirals_rum", "buff_duration", "5",
             "统帅朗姆酒持续应为 5 秒"),
            ("kunkka_admirals_rum", "movespeed_bonus", "7.75%",
             "统帅朗姆酒移速加成应为 7.75%"),
            ("tidehunter_leviathans_catch", "fish_health_bonus", "5",
             "利维坦的渔获每条鱼最大生命应为 5"),
            ("tidehunter_leviathans_catch", "fish_attack_range", "2",
             "利维坦的渔获每条鱼攻击距离应为 2"),
            ("tidehunter_leviathans_catch", "fish_damage_block", "1",
             "利维坦的渔获每条鱼额外伤害格挡应为 1"),
            ("tidehunter_leviathans_catch", "fish_duration", "30",
             "利维坦的渔获鱼持续应为 30 秒"),
        ]
        for key, field, want, why in _innate_expected:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第209轮核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}")

        _innate_desc_checks = [
            ("tinker_deploy_turrets", "3 uncontrollable turrets",
             "部署炮塔描述应写明 3 个不可控炮塔"),
            ("tinker_deploy_turrets", "0.3 seconds",
             "部署炮塔描述应写明神杖攻击间隔 0.3 秒"),
            ("razor_unstable_current", "1% at level 1",
             "不稳定电流描述应写明 1 级移速加成为 1%"),
            ("dawnbreaker_luminosity", "125/150/175/200%",
             "熠熠生辉描述应写明致命一击倍率"),
            ("ogre_magi_dumb_luck", "maximum Intelligence is 0",
             "傻福描述应写明智力上限为 0"),
            ("chen_zealot", "Anointed Zealot",
             "狂热者描述应写明祝圣狂热者"),
            ("winter_wyvern_eldwurms_edda", "Eldwurm's Edda",
             "古龙诗集描述应写明物品名"),
            ("undying_ceaseless_dirge", "instantly respawns",
             "挽歌犹唱描述应写明泉水复活"),
            ("death_prophet_witchcraft", "50% of the damage dealt",
             "巫术精研描述应写明治疗为伤害的 50%"),
            ("kunkka_admirals_rum", "65% health",
             "统帅朗姆酒描述应写明 65% 阈值"),
            ("tidehunter_leviathans_catch", "permanently gain 5",
             "利维坦的渔获描述应写明永久 +5 生命"),
        ]
        for key, needle, why in _innate_desc_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第209轮描述核对条目 {key}")
            elif needle not in (entry.get("desc") or ""):
                err(f"ability_base.json: {key}.desc 未体现「{needle}」— {why}")
        for key in ("tinker_deploy_turrets", "razor_unstable_current", "dawnbreaker_luminosity",
                    "ogre_magi_dumb_luck", "chen_zealot", "winter_wyvern_eldwurms_edda",
                    "undying_ceaseless_dirge", "death_prophet_witchcraft",
                    "kunkka_admirals_rum", "tidehunter_leviathans_catch"):
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第209轮空描述回填条目 {key}")
            elif not (entry.get("desc") or "").strip():
                err(f"ability_base.json: {key}.desc 仍为空")

        # ---- 第210轮：第二批技能空描述回填回归 ----
        _r210_expected = [
            ("leshrac_defilement", "aoe_per_int", "0.6",
             "大肆污染每点智力 AoE 加成应为 0.6"),
            ("night_stalker_midnight_feast", "attack_heal", ["12%", "16%", "20%", "24%"],
             "午夜盛宴吸血应为 12/16/20/24%"),
            ("night_stalker_midnight_feast", "hp_restore", ["12%", "16%", "20%", "24%"],
             "午夜盛宴最大生命回复应为 12/16/20/24%"),
            ("night_stalker_midnight_feast", "mp_restore", ["10%", "12%", "14%", "16%"],
             "午夜盛宴最大魔法回复应为 10/12/14/16%"),
            ("grimstroke_dark_portrait", "immunity_resist", "90%",
             "暗绘幻象魔抗应为 90%"),
            ("gyrocopter_side_gunner_spawn_ability", "sidegunner_fire_rate", "1.3",
             "侧翼机枪攻击间隔应为 1.3 秒"),
            ("gyrocopter_side_gunner_spawn_ability", "radius", "700",
             "侧翼机枪索敌半径应为 700"),
            ("meepo_fling_release", "impact_radius", "200",
             "米波摔扔命中半径应为 200"),
            ("meepo_fling_release", "hold_duration", "5",
             "米波摔扔抓取持续应为 5 秒"),
            ("viper_predator", "health_loss_factor", "0.24",
             "冥界亚龙掠食基础系数应为 0.24"),
            ("broodmother_sticky_snare", "count", "5",
             "蛛纱陷阱最多网线数应为 5"),
            ("broodmother_sticky_snare", "charges", "2",
             "蛛纱陷阱充能数应为 2"),
            ("broodmother_sticky_snare", "charge_restore_time", "30",
             "蛛纱陷阱充能恢复应为 30 秒"),
            ("broodmother_sticky_snare", "cast_range", "600",
             "蛛纱陷阱施法距离应为 600"),
            ("hoodwink_mistwoods_wayfarer", "radius", "275",
             "林渊旅人树木搜寻半径应为 275"),
            ("hoodwink_mistwoods_wayfarer", "redirect_chance", "10%",
             "林渊旅人转向几率应为 10%"),
        ]
        for key, field, want, why in _r210_expected:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第210轮核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}")

        _r210_desc_checks = [
            ("leshrac_defilement", "0.6 bonus area of effect",
             "大肆污染描述应写明每智力 0.6 AoE"),
            ("night_stalker_midnight_feast", "12/16/20/24% lifesteal",
             "午夜盛宴描述应写明吸血数值"),
            ("oracle_prognosticate", "Roshan's exact respawn time",
             "预言描述应写明肉山复活时间"),
            ("grimstroke_dark_portrait", "90% magic resistance",
             "暗绘描述应写明 90% 魔抗"),
            ("gyrocopter_side_gunner_spawn_ability", "1.3 seconds",
             "侧翼机枪描述应写明 1.3 秒间隔"),
            ("meepo_fling_release", "200 radius",
             "米波摔扔描述应写明 200 命中半径"),
            ("viper_predator", "0.24 base health-loss factor",
             "掠食描述应写明 0.24 基础系数"),
            ("broodmother_sticky_snare", "up to 5 invisible web lines",
             "蛛纱陷阱描述应写明最多 5 条隐形网线"),
            ("hoodwink_mistwoods_wayfarer", "10% chance",
             "林渊旅人描述应写明 10% 转向几率"),
        ]
        for key, needle, why in _r210_desc_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第210轮描述核对条目 {key}")
            elif needle not in (entry.get("desc") or ""):
                err(f"ability_base.json: {key}.desc 未体现「{needle}」— {why}")
        for key in ("leshrac_defilement", "night_stalker_midnight_feast",
                    "oracle_prognosticate", "grimstroke_dark_portrait",
                    "gyrocopter_side_gunner_spawn_ability", "meepo_fling_release",
                    "viper_predator", "broodmother_sticky_snare",
                    "hoodwink_mistwoods_wayfarer"):
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第210轮空描述回填条目 {key}")
            elif not (entry.get("desc") or "").strip():
                err(f"ability_base.json: {key}.desc 仍为空")

        # ---- 第211轮：公式回填 + 非玩家可见条目分类 ----
        _r211_expected = [
            ("razor_unstable_current", "move_speed_base", "1%",
             "剃刀不稳定电流 1 级移速加成应为 1%"),
            ("razor_unstable_current", "move_speed_per_level", "1%",
             "剃刀不稳定电流每级移速加成应为 1%"),
            ("razor_unstable_current", "move_speed_max", "30%",
             "剃刀不稳定电流 30 级移速加成应为 30%"),
            ("death_prophet_witchcraft", "move_speed_per_level", "0.5%",
             "死亡先知巫术精研每级移速加成应为 0.5%"),
            ("death_prophet_witchcraft", "move_speed_max", "15%",
             "死亡先知巫术精研 30 级移速加成应为 15%"),
            ("viper_predator", "health_loss_per_level", "0.06%",
             "冥界亚龙掠食每级系数增量应为 0.06%"),
            ("viper_predator", "health_loss_factor_min", "0.30%",
             "冥界亚龙掠食 1 级系数应为 0.30%"),
            ("viper_predator", "health_loss_factor_max", "2.04%",
             "冥界亚龙掠食 30 级系数应为 2.04%"),
        ]
        for key, field, want, why in _r211_expected:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第211轮核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}")

        _r211_desc_checks = [
            ("razor_unstable_current", "1% + 1% × (Hero Level - 1)",
             "不稳定电流描述应写明 1% + 1%/级公式"),
            ("death_prophet_witchcraft", "0.5% movement speed per hero level",
             "巫术精研描述应写明每级 0.5% 移速"),
            ("viper_predator", "0.24% + 0.06% per Viper level",
             "掠食描述应写明 7.42 的 0.24% + 0.06%/级公式"),
        ]
        for key, needle, why in _r211_desc_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第211轮描述核对条目 {key}")
            elif needle not in (entry.get("desc") or ""):
                err(f"ability_base.json: {key}.desc 未体现「{needle}」— {why}")

        _npf = ability_base.get("meta", {}).get("non_player_facing", {})
        _npf_items = _npf.get("keys", []) if isinstance(_npf, dict) else []
        _npf_expected = {
            "rubick_hidden1", "rubick_hidden2", "oracle_diviners_deck",
            "chaos_knight_armageddons_flank_end", "monkey_king_primal_spring_early",
            "batrider_sticky_napalm_application_damage", "dawnbreaker_land",
        }
        _npf_names = {x.get("key") for x in _npf_items if isinstance(x, dict)}
        if not isinstance(_npf, dict):
            err("ability_base.json: 缺少 meta.non_player_facing 分类")
        elif _npf.get("count") != 7 or len(_npf_items) != 7 or _npf_names != _npf_expected:
            err(f"ability_base.json: non_player_facing 应为 7 条，实际 count={_npf.get('count')!r} entries={len(_npf_items)}")
        for key in _npf_expected:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 非玩家可见分类引用了不存在的条目 {key}")
                continue
            if key not in _npf_names:
                err(f"ability_base.json: 第211轮未分类空描述条目 {key}")
            if (entry.get("desc") or "").strip():
                err(f"ability_base.json: 非玩家可见条目 {key} 不应有玩家描述文本")
        _player_empty = [
            key for key, entry in ability_base.get("abilities", {}).items()
            if not (entry.get("desc") or "").strip() and key not in _npf_expected
        ]
        if _player_empty:
            err(f"ability_base.json: 玩家可见技能仍有空描述 {_player_empty[:5]}")

        # ---- 第212轮：Muerta 魔晶口径更正 + 决斗/林肯/莲花交互 ----
        _muerta_veil = ability_base.get("abilities", {}).get("muerta_pierce_the_veil", {})
        _veil_desc = _muerta_veil.get("desc") or ""
        if "legacy 7.33 Shard values" not in _veil_desc or "no Shard upgrade in 7.42" not in _veil_desc:
            err("ability_base.json: muerta_pierce_the_veil.desc 未标明 7.42 魔晶不再升级越界、旧 7.33 数值作废")
        if "Aghanim's Shard: grants spell lifesteal" in _veil_desc or "exact percentages are pending" in _veil_desc:
            err("ability_base.json: muerta_pierce_the_veil.desc 仍在沿用旧魔晶吸血/永久增强口径")
        _r212_fields = ability_base.get("meta", {}).get("patch_overrides", {}).get("fields", [])
        _r212_stale = [s for s in _r212_fields if ("muerta_pierce_the_veil" in s or "razor_unstable_current" in s) and "pending" in s.lower()]
        if _r212_stale:
            err(f"ability_base.json: patch_overrides 仍有技能 pending 字段 {_r212_stale}")
        _r212_infs = {"spell-block-vs-reflection", "duel-is-a-forced-effective-hp-race"}
        if inference:
            _r212_inf_ids = {x.get("id") for x in inference.get("inferences", [])}
            _r212_missing = _r212_infs - _r212_inf_ids
            if _r212_missing:
                err(f"inference.json: 缺少第212轮推理 {sorted(_r212_missing)}")
        _r212_combo = None
        if tactics:
            _r212_combo = next((c for c in tactics.get("draft", {}).get("combos", []) if c.get("id") == "combo-glimpse-storm-global-duel"), None)
        if not _r212_combo:
            err("tactics.json: 缺少 combo-glimpse-storm-global-duel")
        else:
            _r212_c0 = _r212_combo.get("counters", [""])[0]
            if "林肯会在施放时" not in _r212_c0 or "莲花不取消原决斗" not in _r212_c0 or "2 层决斗攻击力" not in _r212_c0:
                err("tactics.json: combo-glimpse-storm-global-duel 未写清林肯格挡/莲花反弹决斗")
            if "施法距离 200" not in (_r212_combo.get("note") or ""):
                err("tactics.json: combo-glimpse-storm-global-duel.note 未写决斗施法距离 200")
        if items:
            _r212_items = {x.get("id"): x for x in items.get("items", [])}
            if "14 秒" not in (_r212_items.get("linkens-sphere", {}).get("coach_note") or ""):
                err("items.json: linkens-sphere.coach_note 未写 14 秒格挡")
            _lotus_note = _r212_items.get("lotus-orb", {}).get("coach_note") or ""
            if "5 秒" not in _lotus_note or "反向决斗" not in _lotus_note:
                err("items.json: lotus-orb.coach_note 未写 5 秒护罩/反向决斗")

    # ---- 第213轮：物品效能与 7.42 新道具 ----
    if rules:
        _r213_rule = next((x for x in rules.get("principles", []) if x.get("id") == "item-potency-scales-on-hit"), None)
        if not _r213_rule:
            err("rules.json: 缺少第213轮规则 item-potency-scales-on-hit")
        else:
            _r213_vals = _r213_rule.get("values") or {}
            if _r213_vals.get("default_pct") != 100 or _r213_vals.get("illusion_default_pct") != 20:
                err("rules.json: item-potency 默认 100/幻象 20 口径缺失")
            if "最高" not in (_r213_rule.get("detail") or ""):
                err("rules.json: item-potency 未写多来源取最高效能")
            if "20%" not in (_r213_rule.get("statement") or "") and "20%" not in (_r213_rule.get("detail") or ""):
                err("rules.json: item-potency 未写幻象 20%")
    if inference:
        _r213_inf = next((x for x in inference.get("inferences", []) if x.get("id") == "item-potency-makes-illusion-on-hit-weak"), None)
        if not _r213_inf:
            err("inference.json: 缺少第213轮推理 item-potency-makes-illusion-on-hit-weak")
        else:
            if "item-potency-scales-on-hit" not in (_r213_inf.get("premises") or []) or "illusion-rules" not in (_r213_inf.get("premises") or []):
                err("inference.json: 第213轮推理 premises 未引用 item-potency/illusion-rules")
            if "20%" not in (_r213_inf.get("derivation") or "") or "1.2" not in (_r213_inf.get("derivation") or ""):
                err("inference.json: 第213轮推理未写幻象 20% 与黯灭 1.2 点减甲")
    if items:
        _r213_items = {x.get("id"): x for x in items.get("items", [])}
        _r213_horn = _r213_items.get("greater-horn-of-battle")
        if not _r213_horn:
            err("items.json: 缺少 7.42 大战号角 greater-horn-of-battle")
        else:
            _horn_note = _r213_horn.get("coach_note") or ""
            if "高级士兵" not in _horn_note or "超级士兵" not in _horn_note:
                err("items.json: greater-horn-of-battle 未写高级士兵/超级士兵口径")
            if "1 充能" not in _horn_note or "背包" not in _horn_note:
                err("items.json: greater-horn-of-battle 未写 1 充能/背包使用")
        _r213_notes = {
            "bloodslinger": ["100", "30%", "15%"],
            "caduceus": ["推敌人=额外 175", "推友军=治疗 200"],
            "starforge": ["自身造成的控制", "队友的控制不触发"],
            "ristuls-devotion": ["12%", "3.6%", "Buckler"],
            "sabatons-of-mordiggian": ["45", "55", "满血 40%", "0 血 0%"],
            "skypiercer": ["2.25", "6.7"],
            "aether-lens": ["2100", "200", "300", "2.5"],
        }
        for iid, needles in _r213_notes.items():
            note = (_r213_items.get(iid, {}).get("coach_note") or "")
            miss = [n for n in needles if n not in note]
            if miss:
                err(f"items.json: {iid}.coach_note 缺少第213轮口径 {miss}")
        if "推队友=给队友 175 伤害/减速" in (_r213_items.get("caduceus", {}).get("coach_note") or ""):
            err("items.json: caduceus 仍写推队友=伤害/减速的错误口径")

    # ---- 第214轮：7.42a 剩余装备与兵营口径 ----
    if rules:
        _r214_tormentor = next((x for x in rules.get("principles", []) if x.get("id") == "tormentor-cycle"), None)
        if not _r214_tormentor:
            err("rules.json: 缺少 tormentor-cycle")
        elif "6 座" not in (_r214_tormentor.get("detail") or "") or "Mega Creeps" not in (_r214_tormentor.get("detail") or ""):
            err("rules.json: tormentor-cycle 未写 6 座兵营/Mega Creeps 口径")
    if inference:
        _r214_inf = {x.get("id"): x for x in inference.get("inferences", [])}
        _r214_cases = {
            "guardian-greaves-dispel-is-self-only": (["dispel-tiers"], ["队友", "不能"]),
            "mage-slayer-scales-on-illusions": (["item-potency-scales-on-hit", "armor-formula"], ["7 物理/秒", "8%"]),
            "greater-horn-does-not-guarantee-mega-creeps": (["barracks-effect", "building-gating"], ["0~5", "6 座"]),
        }
        for iid, (premises, needles) in _r214_cases.items():
            obj = _r214_inf.get(iid)
            if not obj:
                err(f"inference.json: 缺少第214轮推理 {iid}")
                continue
            for prem in premises:
                if prem not in (obj.get("premises") or []):
                    err(f"inference.json: {iid}.premises 未引用 {prem}")
            text = (obj.get("derivation") or "") + (obj.get("conclusion") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"inference.json: {iid} 缺少关键口径 {miss}")
        if "三路兵营全破" in json.dumps(inference, ensure_ascii=False):
            err("inference.json: 仍有旧「三路兵营全破」表述")
    if items:
        _r214_items = {x.get("id"): x for x in items.get("items", [])}
        _r214_notes = {
            "mage-slayer": ["3100", "18%", "35", "40%", "8 个百分点", "幻象"],
            "guardian-greaves": ["4350", "325", "200", "45 秒", "只清自己", "1200"],
            "greater-horn-of-battle": ["6 座", "Super Creeps", "Mega Creeps", "7.42a"],
        }
        for iid, needles in _r214_notes.items():
            note = (_r214_items.get(iid, {}).get("coach_note") or "")
            miss = [n for n in needles if n not in note]
            if miss:
                err(f"items.json: {iid}.coach_note 缺少第214轮口径 {miss}")
        if "团队净化" in (_r214_items.get("guardian-greaves", {}).get("purpose") or ""):
            err("items.json: guardian-greaves 仍把「团队净化」当作主定位")
        if "三路兵营全破" in json.dumps(items, ensure_ascii=False):
            err("items.json: 仍有旧「三路兵营全破」表述")
    if tactics:
        _r214_text = json.dumps(tactics, ensure_ascii=False)
        if "三路兵营全破" in _r214_text:
            err("tactics.json: 仍有旧「三路兵营全破」表述")
        _r214_early = next((x for x in tactics.get("timings", []) if x.get("phase") == "early"), None)
        if not _r214_early or "6 座" not in (_r214_early.get("note") or ""):
            err("tactics.json: timings.early 未写 6 座兵营口径")
        _r214_obj = next((x for x in tactics.get("objectives", []) if "痛苦魔方" in (x.get("name") or "")), None)
        if not _r214_obj or "6 座" not in (_r214_obj.get("note") or ""):
            err("tactics.json: objectives 痛苦魔方未写 6 座兵营口径")
        if _r214_text.count("6 座") < 4:
            err("tactics.json: 6 座兵营口径覆盖不足（timings/objectives/combos 应至少 4 处）")

    # ---- 第215轮：7.42 装备数值与 item_base 对齐 ----
    if items:
        _r215_items = {x.get("id"): x for x in items.get("items", [])}
        _r215_notes = {
            "blade-mail": ["2350", "85%", "5.5", "10 + 攻击伤害的 15%"],
            "crimson-guard": ["3725", "250", "9", "+5 甲", "70 + 施法者最大生命 2%", "7 秒"],
            "butterfly": ["5000", "+30 敏捷", "+30 攻速", "30%", "不再提供 +20% 基础攻速"],
            "abyssal-blade": ["6150", "1.6 秒", "175", "2.3 秒", "25%", "10%"],
            "sange-and-yasha": ["4000", "+16 力量", "+16 敏捷", "+16% 状态抗性", "+30% 减速抗性", "+20% 生命恢复"],
            "witch-blade": ["2775", "0.75 倍智力", "25%", "9 秒"],
            "spirit-vessel": ["2725", "70%", "4% 当前生命", "40 生命", "850"],
            "bloodthorn": ["6250", "60%", "50（英雄）/20（非英雄）", "必中", "没有暴击、也没有穿刺", "900"],
            "pavise": ["1250", "250", "7 秒", "CD16"],
            "solar-crest": ["2575", "+60 攻速", "+15% 移速", "350", "50%"],
        }
        for iid, needles in _r215_notes.items():
            obj = _r215_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第215轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第215轮精确口径 {miss}")
        if "暴击+必中" in (_r215_items.get("bloodthorn", {}).get("coach_note") or ""):
            err("items.json: bloodthorn 仍保留旧「暴击+必中」口径")
        _r215_base = item_base.get("items", {}) if item_base else {}
        _r215_costs = {
            "blade-mail": ("blade_mail", 2350),
            "crimson-guard": ("crimson_guard", 3725),
            "butterfly": ("butterfly", 5000),
            "abyssal-blade": ("abyssal_blade", 6150),
            "sange-and-yasha": ("sange_and_yasha", 4000),
            "witch-blade": ("witch_blade", 2775),
            "spirit-vessel": ("spirit_vessel", 2725),
            "bloodthorn": ("bloodthorn", 6250),
            "pavise": ("pavise", 1250),
            "solar-crest": ("solar_crest", 2575),
        }
        for app_id, (base_id, want) in _r215_costs.items():
            if _r215_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r215_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")

    # ---- 第216轮：10 件基础装备 cost/attrib 与 item_base 对齐 ----
    if items:
        _r216_items = {x.get("id"): x for x in items.get("items", [])}
        _r216_notes = {
            "desolator": ["3500", "+55", "-6", "7 秒", "20% 效能"],
            "daedalus": ["5200", "+88", "30%", "225%"],
            "glimmer-cape": ["2150", "20% 魔法抗性", "375", "0.5 秒", "CD15/蓝125"],
            "force-staff": ["2200", "+10 智力", "+175 生命", "600", "850", "推力不可驱散"],
            "ethereal-blade": ["5200", "+25 全属性", "4 秒", "30%", "CD20/蓝100"],
            "battle-fury": ["3900", "+50", "+7.5", "+2.75", "60%", "40%", "近战"],
            "hurricane-pike": ["4550", "+130 攻击距离", "425", "5 次", "+100 攻速", "600"],
            "shivas-guard": ["4500", "+17 护甲", "+60 范围", "840", "30%", "225"],
            "magic-wand": ["460", "+3 全属性", "20 能量", "15 生命+15 魔法", "1200"],
            "octarine-core": ["5100", "+450 生命", "+450 魔法", "+6 魔法恢复", "20% 冷却缩减"],
        }
        for iid, needles in _r216_notes.items():
            obj = _r216_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第216轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第216轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 30:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r216_base = item_base.get("items", {}) if item_base else {}
        _r216_costs = {
            "desolator": ("desolator", 3500),
            "daedalus": ("greater_crit", 5200),
            "glimmer-cape": ("glimmer_cape", 2150),
            "force-staff": ("force_staff", 2200),
            "ethereal-blade": ("ethereal_blade", 5200),
            "battle-fury": ("bfury", 3900),
            "hurricane-pike": ("hurricane_pike", 4550),
            "shivas-guard": ("shivas_guard", 4500),
            "magic-wand": ("magic_wand", 460),
            "octarine-core": ("octarine_core", 5100),
        }
        for app_id, (base_id, want) in _r216_costs.items():
            if _r216_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r216_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r216_forbidden = {
            "force-staff": ["推力可被驱散"],
            "hurricane-pike": ["推力可被驱散"],
            "ethereal-blade": ["虚化=魔免", "魔法免疫"],
            "octarine-core": ["25% 冷却缩减"],
        }
        for iid, bads in _r216_forbidden.items():
            text = (_r216_items.get(iid, {}).get("purpose") or "") + " " + (_r216_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第217轮：8 件常用装备 cost/attrib 与 7.42a 当前口径 ----
    if items:
        _r217_items = {x.get("id"): x for x in items.get("items", [])}
        _r217_notes = {
            "heart-of-tarrasque": ["5300", "+40 力量", "1% 最大生命", "1.5%", "无脱战限制"],
            "radiance": ["4700", "+55", "25% 闪避", "60", "35", "650"],
            "assault-cuirass": ["5125", "+10", "+30", "1200", "+5", "-5", "Buckler"],
            "satanic": ["5050", "+25 力量", "+25 攻击", "25%", "175%", "6 秒", "CD40"],
            "aghanims-scepter": ["4200", "+10 全属性", "+175 生命", "+175 魔法", "5800"],
            "power-treads": ["1400", "+25 攻速", "+55", "+45", "+10", "打断持续施法"],
            "euls-scepter": ["2600", "+10 智力", "+2.5", "+20", "2.5 秒", "CD23", "不能吹队友"],
            "scythe-of-vyse": ["5200", "+30 智力", "+8.5", "2.8 秒", "CD20", "140", "幻象"],
        }
        for iid, needles in _r217_notes.items():
            obj = _r217_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第217轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第217轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 30:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r217_base = item_base.get("items", {}) if item_base else {}
        _r217_costs = {
            "heart-of-tarrasque": ("heart", 5300),
            "radiance": ("radiance", 4700),
            "assault-cuirass": ("assault", 5125),
            "satanic": ("satanic", 5050),
            "aghanims-scepter": ("ultimate_scepter", 4200),
            "power-treads": ("power_treads", 1400),
            "euls-scepter": ("cyclone", 2600),
            "scythe-of-vyse": ("sheepstick", 5200),
        }
        for app_id, (base_id, want) in _r217_costs.items():
            if _r217_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r217_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r217_forbidden = {
            "heart-of-tarrasque": ["脱战回血", "脱战后回血"],
            "radiance": ["15% 闪避", "致盲"],
            "satanic": ["30% 被动", "CD30"],
            "euls-scepter": ["可以吹队友", "可对友军"],
            "scythe-of-vyse": ["3.5 秒"],
        }
        for iid, bads in _r217_forbidden.items():
            text = (_r217_items.get(iid, {}).get("purpose") or "") + " " + (_r217_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第218轮：8 件短 purpose 装备与 7.42/7.42a 当前口径 ----
    if items:
        _r218_items = {x.get("id"): x for x in items.get("items", [])}
        _r218_notes = {
            "guardian-greaves": ["4350", "+55 移速", "+5 护甲", "+150 魔法", "+1.0 魔法恢复", "+2.5", "+1.5", "325 生命", "200 魔法", "CD 45", "44 秒", "只清自己", "1200"],
            "abyssal-blade": ["6150", "+35 攻", "+30 力", "+15 敏", "+25 近战射程", "175", "1.6 秒", "减益免疫", "2.3 秒"],
            "crimson-guard": ["3725", "+250 生命", "+9 回血", "+5 甲", "7 秒", "70", "45", "70 + 施法者最大生命 2%", "Buckler"],
            "sange-and-yasha": ["4000", "+16 力量", "+16 敏捷", "+20 攻速", "+10% 移速", "+16% 状态抗性", "+20% 生命恢复", "+30% 减速抗性"],
            "aether-lens": ["2100", "+200 施法距离", "+300 魔法", "+2.5 魔法恢复", "没有移速"],
            "linkens-sphere": ["4800", "+17 全属性", "14 秒", "700", "立即进入 CD", "再进一次 CD"],
            "lotus-orb": ["3850", "+10 护甲", "+250 魔法", "5 秒", "CD 15", "蓝 175", "900"],
            "harpoon": ["4700", "+25 攻击", "+30 力量", "+15 敏捷", "+2.5 魔法恢复", "+25 近战", "双方", "35%", "Echo Strike", "仅近战"],
        }
        for iid, needles in _r218_notes.items():
            obj = _r218_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第218轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第218轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 30:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r218_base = item_base.get("items", {}) if item_base else {}
        _r218_costs = {
            "guardian-greaves": ("guardian_greaves", 4350),
            "abyssal-blade": ("abyssal_blade", 6150),
            "crimson-guard": ("crimson_guard", 3725),
            "sange-and-yasha": ("sange_and_yasha", 4000),
            "aether-lens": ("aether_lens", 2100),
            "linkens-sphere": ("sphere", 4800),
            "lotus-orb": ("lotus_orb", 3850),
            "harpoon": ("harpoon", 4700),
        }
        for app_id, (base_id, want) in _r218_costs.items():
            if _r218_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r218_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r218_forbidden = {
            "aether-lens": ["+50 移速", "+45 移速", "+225 施法距离"],
            "crimson-guard": ["2.2%"],
            "linkens-sphere": ["+16 全属性"],
            "lotus-orb": ["6 秒"],
            "harpoon": ["把敌人拉向自己", "远程英雄也能使用"],
        }
        for iid, bads in _r218_forbidden.items():
            text = (_r218_items.get(iid, {}).get("purpose") or "") + " " + (_r218_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第219轮：8 件短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r219_items = {x.get("id"): x for x in items.get("items", [])}
        _r219_notes = {
            "skypiercer": ["6000", "+35 力量", "+5 护甲", "+5 回血", "+25% 减速抗性", "+20% 治疗增强", "+25% 闪避", "3 秒", "500 施法距离", "50 蓝", "15 秒 CD", "强驱散", "不穿减益免疫", "125%", "6.7 秒"],
            "echo-sabre": ["2700", "+20 攻击", "+15 力量", "+1.75 魔法恢复", "仅近战", "100%", "0.8 秒", "第二击不再减速", "CD 5 秒", "鱼叉"],
            "rod-of-atos": ["2250", "+15 智力", "+275 生命", "1100", "2 秒", "真视", "CD18", "蓝100", "1900", "+12 回到 +15"],
            "aeon-disk": ["3000", "+250 生命", "+300 魔法", "70%", "强驱散", "2.5 秒", "归零", "+75% 状态抗性", "105", "125", "145", "165", "6 秒初始 CD"],
            "bloodslinger": ["925", "+100 生命", "+8 智力", "+1.25 魔法恢复", "1200", "1400", "300", "50", "15", "30%", "15%", "100 生命", "共享冷却"],
            "caduceus": ["5400", "+8 力量", "+8 敏捷", "+20 智力", "+175 生命", "+6 回血", "+3 魔法恢复", "600", "蓝150", "CD19", "175", "40%", "200", "20%", "8 秒独立 CD"],
            "ristuls-devotion": ["3800", "+8 护甲", "+1 魔法恢复", "1200", "+20% 吸血", "+18% 法术吸血", "+18% 伤害", "+2 护甲", "12%", "3.6%", "Buckler"],
            "monkey-king-bar": ["5000", "+55 攻击", "+50 攻速", "80%", "70 魔法", "30", "不是必中", "20%", "约 21", "BKB"],
        }
        for iid, needles in _r219_notes.items():
            obj = _r219_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第219轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第219轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 35:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r219_base = item_base.get("items", {}) if item_base else {}
        _r219_costs = {
            "skypiercer": ("skypiercer", 6000),
            "echo-sabre": ("echo_sabre", 2700),
            "rod-of-atos": ("rod_of_atos", 2250),
            "aeon-disk": ("aeon_disk", 3000),
            "bloodslinger": ("bloodslinger", 925),
            "caduceus": ("caduceus", 5400),
            "ristuls-devotion": ("ristuls_devotion", 3800),
            "monkey-king-bar": ("monkey_king_bar", 5000),
        }
        for app_id, (base_id, want) in _r219_costs.items():
            if _r219_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r219_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r219_forbidden = {
            "echo-sabre": ["远程也能触发", "远程可用"],
            "aeon-disk": ["115 秒", "CD 115"],
            "caduceus": ["治疗敌人", "对敌治疗"],
            "ristuls-devotion": ["+18% 护甲"],
        }
        for iid, bads in _r219_forbidden.items():
            text = (_r219_items.get(iid, {}).get("purpose") or "") + " " + (_r219_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第220轮：8 件 short-purpose 装备与 item_base 当前口径 ----
    if items:
        _r220_items = {x.get("id"): x for x in items.get("items", [])}
        _r220_notes = {
            "nullifier": ["4350", "+75 攻击", "+10 护甲", "900", "1800", "4 秒", "0.2 秒", "10%", "60%", "CD10", "不可驱散", "不是治疗削减", "薄葬"],
            "boots-of-travel": ["2500", "+90 移速", "40 秒", "不消耗卷轴", "友方单位", "2000", "4500", "+110 移速", "友方英雄", "2 秒"],
            "starforge": ["6000", "+24 力", "+24 敏", "+40 智", "+6% 法伤", "+20% 回蓝", "400", "0.75", "150", "15% 最大生命", "60 每秒", "CD24", "蓝175", "3 秒", "15% 减速"],
            "heavens-halberd": ["2400", "+12 力量", "+4.5 护甲", "+4.5 生命恢复", "500 距离", "3 秒", "CD15", "蓝50", "强驱散", "减益免疫", "共享冷却", "Riposte"],
            "mage-slayer": ["3100", "+18% 魔抗", "+15 攻击", "+5.5 生命恢复", "+2.5 魔法恢复", "40 物理/秒", "-40%", "幻象", "基本驱散", "建筑/守卫", "HP removal"],
            "sabatons-of-mordiggian": ["5950", "+45/55", "+40 攻", "+30 攻速", "+10 甲", "+5 回血", "45 血", "+40 攻", "+30 力", "+5 甲", "20%/10%", "40%"],
            "greater-horn-of-battle": ["0 金", "15:00", "Super Creeps", "Mega Creeps", "6 座", "全地图", "无蓝耗", "CD30", "1 充能", "不叠加", "背包"],
            "blade-mail": ["2350", "+15 攻击", "+7 护甲", "5.5 秒", "85%", "CD25", "蓝25", "10", "15%", "HP removal", "不叠加", "不打断引导"],
        }
        for iid, needles in _r220_notes.items():
            obj = _r220_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第220轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第220轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 80:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r220_base = item_base.get("items", {}) if item_base else {}
        _r220_costs = {
            "nullifier": ("nullifier", 4350),
            "boots-of-travel": ("travel_boots", 2500),
            "starforge": ("starforge", 6000),
            "heavens-halberd": ("heavens_halberd", 2400),
            "mage-slayer": ("mage_slayer", 3100),
            "sabatons-of-mordiggian": ("berserkers_sabatons", 5950),
            "blade-mail": ("blade_mail", 2350),
        }
        for app_id, (base_id, want) in _r220_costs.items():
            if _r220_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r220_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        if _r220_items.get("greater-horn-of-battle", {}).get("cost") != 0:
            err("items.json: greater-horn-of-battle.cost 应为 0")
        _r220_forbidden = {
            "nullifier": ["让目标无法被友军驱散", "无法被友军驱散", "禁疗"],
            "starforge": ["吹风"],
            "heavens-halberd": ["仍有闪避", "依旧提供闪避", "7.42 仍提供闪避"],
            "greater-horn-of-battle": ["每次使用都 Mega", "必定 Mega", "必出 Mega"],
            "blade-mail": ["反弹所有伤害"],
        }
        for iid, bads in _r220_forbidden.items():
            text = (_r220_items.get(iid, {}).get("purpose") or "") + " " + (_r220_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第221轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r221_items = {x.get("id"): x for x in items.get("items", [])}
        _r221_notes = {
            "satanic": ["5050", "+25 力量", "+25 攻击", "25% 吸血", "60%", "175%", "6 秒", "CD40", "打断持续施法", "建筑/守卫/信使", "幻象"],
            "power-treads": ["1400", "+25 攻速", "+55", "+45", "+10", "打断持续施法", "生命/法力百分比", "多双动力鞋", "分别叠加"],
            "aghanims-scepter": ["4200", "+10 全属性", "+175 生命", "+175 魔法", "5800", "失去全部属性", "不再占格子"],
            "scythe-of-vyse": ["5200", "+30 智力", "+8.5", "800", "2.8 秒", "CD20", "蓝250", "140", "幻象", "不施加 break", "强驱散"],
            "radiance": ["4700", "+55 攻击", "25% 闪避", "60", "35", "650", "Roshan", "不叠加", "0.5 秒", "不打断引导"],
            "linkens-sphere": ["4800", "+17 全属性", "+6.5", "+4.25", "14 秒", "700", "转移即进 CD", "再进一次 CD", "弹道"],
            "echo-sabre": ["2700", "+20 攻击", "+15 力量", "+1.75", "仅近战", "100%", "0.8 秒", "第二击不减速", "5 秒", "鱼叉"],
            "monkey-king-bar": ["5000", "+55 攻击", "+50 攻速", "80%", "70 魔法", "30", "不是必中", "不提供真视", "Immaterial", "Blur", "约 21"],
        }
        for iid, needles in _r221_notes.items():
            obj = _r221_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第221轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第221轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 80:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r221_base = item_base.get("items", {}) if item_base else {}
        _r221_costs = {
            "satanic": ("satanic", 5050),
            "power-treads": ("power_treads", 1400),
            "aghanims-scepter": ("ultimate_scepter", 4200),
            "scythe-of-vyse": ("sheepstick", 5200),
            "radiance": ("radiance", 4700),
            "linkens-sphere": ("sphere", 4800),
            "echo-sabre": ("echo_sabre", 2700),
            "monkey-king-bar": ("monkey_king_bar", 5000),
        }
        for app_id, (base_id, want) in _r221_costs.items():
            if _r221_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r221_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r221_attrs = {
            "satanic": {"bonus_strength": "25", "bonus_damage": "25", "lifesteal_percent": "25", "unholy_lifesteal_total_tooltip": "175", "unholy_duration": "6.0"},
            "power-treads": {"bonus_movement_speed_ranged": "45", "bonus_movement_speed_melee": "55", "bonus_stat": "10", "bonus_attack_speed": "25"},
            "aghanims-scepter": {"bonus_all_stats": "10", "bonus_health": "175", "bonus_mana": "175"},
            "scythe-of-vyse": {"bonus_intellect": "30", "bonus_mana_regen": "8.5", "sheep_duration": "2.8", "sheep_movement_speed": "140"},
            "radiance": {"bonus_damage": "55", "aura_damage": "60", "aura_damage_illusions": "35", "aura_radius": "650", "evasion": "25"},
            "linkens-sphere": {"bonus_all_stats": "17", "bonus_health_regen": "6.5", "bonus_mana_regen": "4.25", "block_cooldown": "14.0"},
            "echo-sabre": {"bonus_damage": "20", "bonus_strength": "15", "bonus_mana_regen": "1.75", "movement_slow": "100", "slow_duration": "0.8"},
            "monkey-king-bar": {"bonus_damage": "55", "bonus_attack_speed": "50", "bonus_chance": "80", "bonus_chance_damage": "70", "bonus_chance_damage_illu": "30"},
        }
        for app_id, wants in _r221_attrs.items():
            base_id = _r221_costs[app_id][0]
            obj = _r221_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第221轮应为 {want}")
        _r221_cds = {
            "satanic": ("satanic", 40, False),
            "aghanims-scepter": ("ultimate_scepter", False, False),
            "scythe-of-vyse": ("sheepstick", 20, 250),
            "linkens-sphere": ("sphere", 14, False),
            "echo-sabre": ("echo_sabre", 5, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r221_cds.items():
            obj = _r221_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if got_cd is not None and got_cd is not False and str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第221轮应为 {want_cd}")
            if got_mc is not None and got_mc is not False and str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第221轮应为 {want_mc}")
        _r221_forbidden = {
            "satanic": ["30% 被动", "CD30"],
            "power-treads": ["切属性不会打断", "所有鞋类移速叠加"],
            "aghanims-scepter": ["Blessing 保留属性", "吃掉神杖后仍占格子"],
            "scythe-of-vyse": ["3.5 秒"],
            "radiance": ["15% 闪避", "致盲"],
            "linkens-sphere": ["+16 全属性", "转移后自己仍有格挡"],
            "echo-sabre": ["远程也能触发", "远程可用", "首击和次击都减速"],
            "monkey-king-bar": ["100% 穿透", "自带真视", "完全必中"],
        }
        for iid, bads in _r221_forbidden.items():
            text = (_r221_items.get(iid, {}).get("purpose") or "") + " " + (_r221_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第222轮：9 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r222_items = {x.get("id"): x for x in items.get("items", [])}
        _r222_notes = {
            "rod-of-atos": ["2250", "+15 智力", "+275 生命", "1100", "1900", "2 秒", "真视", "CD18", "蓝100", "不穿减益免疫", "共享冷却", "刷新 2 秒", "不叠加"],
            "euls-scepter": ["2600", "+10 智力", "+2.5", "+20", "550", "2.5 秒", "CD23", "蓝175", "50 魔法", "不能吹队友", "24 半径"],
            "aether-lens": ["2100", "+200", "+300", "+2.5", "775→600", "2275→2100", "无移速", "不加作用范围"],
            "pavise": ["1250", "+3 甲", "+175 蓝", "+175 生命", "1000", "250", "7 秒", "CD16", "蓝60", "只挡物理", "刷新"],
            "blink-dagger": ["2250", "1200", "CD15", "3 秒", "不能使用", "不可重置", "960", "HP Removal"],
            "harpoon": ["4700", "+25 攻击", "+30 力量", "+15 敏捷", "+2.5", "+25 近战", "700", "2000 弹速", "1000", "35%", "0.3 秒", "490", "首击 100%", "第二击不减速", "CD5", "不可被刷新"],
            "caduceus": ["5400", "+8 力量", "+8 敏捷", "+20 智力", "+175 生命", "+6 回血", "+3 魔法恢复", "600", "蓝150", "CD19", "175", "40%", "200", "20%", "8 秒", "无视且不会触发"],
            "bloodslinger": ["925", "+100 生命", "+8 智力", "+1.25", "1200", "1400", "300", "50", "15", "5 秒", "30%", "15%", "CD30", "100 生命"],
            "ristuls-devotion": ["3800", "+8 甲", "+1 魔法恢复", "1200", "+20% 吸血", "+18% 法术吸血", "+18% 伤害", "+1 回蓝", "+2 护甲", "12%", "3.6%", "Buckler"],
        }
        for iid, needles in _r222_notes.items():
            obj = _r222_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第222轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第222轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 80:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r222_base = item_base.get("items", {}) if item_base else {}
        _r222_costs = {
            "rod-of-atos": ("rod_of_atos", 2250),
            "euls-scepter": ("cyclone", 2600),
            "aether-lens": ("aether_lens", 2100),
            "pavise": ("pavise", 1250),
            "blink-dagger": ("blink", 2250),
            "harpoon": ("harpoon", 4700),
            "caduceus": ("caduceus", 5400),
            "bloodslinger": ("bloodslinger", 925),
            "ristuls-devotion": ("ristuls_devotion", 3800),
        }
        for app_id, (base_id, want) in _r222_costs.items():
            if _r222_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r222_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r222_attrs = {
            "rod-of-atos": {"bonus_intellect": "15", "bonus_hp": "275", "duration": "2.0"},
            "euls-scepter": {"bonus_intellect": "10", "bonus_mana_regen": "2.5", "bonus_movement_speed": "20", "cyclone_duration": "2.5", "tooltip_drop_damage": "50"},
            "aether-lens": {"bonus_mana": "300", "bonus_mana_regen": "2.5", "cast_range_bonus": "200"},
            "pavise": {"bonus_armor": "3", "bonus_mana": "175", "bonus_health": "175", "duration": "7", "absorb_amount": "250"},
            "blink-dagger": {"blink_range": "1200", "blink_damage_cooldown": "3.0", "blink_range_clamp": "960"},
            "harpoon": {"bonus_damage": "25", "bonus_strength": "30", "bonus_agility": "15", "base_attack_range_melee": "25", "bonus_mana_regen": "2.5", "passive_cooldown": "5", "movement_slow": "100", "slow_duration": "1.0", "pull_duration": "0.3", "pull_distance_pct": "35", "min_distance": "100", "max_distance": "1000"},
            "caduceus": {"bonus_strength": "8", "bonus_agility": "8", "bonus_intellect": "20", "bonus_health": "175", "bonus_health_regen": "6", "bonus_mana_regen": "3", "bonus_spell_damage": "175", "slow": "40", "slow_duration": "2", "bonus_heal": "200", "haste": "20", "haste_duration": "2"},
            "bloodslinger": {"speed": "1400", "radius": "300", "movespeed_slow_min": "-15", "movespeed_slow_max": "-30", "bonus_health": "100", "bonus_mana_regen": "1.25", "bonus_intellect": "8", "damage_over_time": "15", "impact_damage": "50", "tick_rate": "1", "debuff_duration": "5"},
            "ristuls-devotion": {"armor": "8", "mana_regen": "1", "armor_aura": "2", "mana_regen_aura": "1", "lifesteal_aura": "20", "spell_lifesteal_aura": "18", "damage_aura": "18", "aura_radius": "1200", "lifesteal_creeps_tooltip": "12"},
        }
        for app_id, wants in _r222_attrs.items():
            base_id = _r222_costs[app_id][0]
            obj = _r222_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第222轮应为 {want}")
        _r222_cds = {
            "rod-of-atos": ("rod_of_atos", 18, 100),
            "euls-scepter": ("cyclone", 23, 175),
            "pavise": ("pavise", 16, 60),
            "blink-dagger": ("blink", 15, False),
            "harpoon": ("harpoon", 19, 50),
            "caduceus": ("caduceus", 19, 150),
            "bloodslinger": ("bloodslinger", 30, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r222_cds.items():
            obj = _r222_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if got_cd is not None and got_cd is not False and str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第222轮应为 {want_cd}")
            if got_mc is not None and got_mc is not False and str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第222轮应为 {want_mc}")
        _r222_forbidden = {
            "rod-of-atos": ["1500 弹速", "1500 速度", "定身穿减益免疫"],
            "euls-scepter": ["可以吹队友", "可对友军"],
            "aether-lens": ["+225 施法距离", "+45 移速", "+50 移速"],
            "pavise": ["挡住魔法", "魔法屏障"],
            "blink-dagger": ["只剩 960", "缩短到 960", "距离降到 960"],
            "harpoon": ["+10 智力", "远程英雄也能使用", "拉扯打断引导"],
            "caduceus": ["主动 Force 不触发", "不占用这两个 CD", "推队友=给队友 175 伤害/减速"],
            "bloodslinger": ["生命消耗 75"],
            "ristuls-devotion": ["与 Buckler 叠加", "野怪 20%"],
        }
        for iid, bads in _r222_forbidden.items():
            text = (_r222_items.get(iid, {}).get("purpose") or "") + " " + (_r222_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第223轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r223_items = {x.get("id"): x for x in items.get("items", [])}
        _r223_notes = {
            "witch-blade": ["2775", "+40", "+12", "+1.5", "+5 护甲", "+300", "4 秒", "0.75 倍智力", "25%", "CD9", "Orb of Venom", "幻象", "Parasma", "3 倍"],
            "lotus-orb": ["3850", "+10 护甲", "+6.5", "+4 魔法恢复", "+250 魔法", "5 秒", "CD 15", "蓝 175", "900", "基础驱散", "不取消原技能", "creep-hero", "反弹判定先于法术格挡", "不能当免控"],
            "butterfly": ["5000", "+30 敏捷", "+30 攻速", "+30 攻击", "+30% 闪避", "5450→5000", "递减", "42.86%", "不替代 BKB"],
            "heart-of-tarrasque": ["5300", "+40 力量", "1% 最大生命", "1.5%", "无脱战限制", "Behemoth's Blood", "幻象", "减疗"],
            "assault-cuirass": ["5125", "+10 甲", "+30 攻速", "1200", "+5 甲", "-5 甲", "+15 甲", "+60 攻速", "Buckler", "0.5 秒", "建筑"],
            "aeon-disk": ["3000", "+250 生命", "+300 魔法", "70%", "玩家来源", "强驱散", "2.5 秒", "归零", "+75% 状态抗性", "105", "125", "145", "165", "6 秒初始 CD", "HP Removal", "瞬杀", "召唤物"],
            "spirit-vessel": ["2725", "+10 全属性", "+1.75", "+2 甲", "850", "8 秒", "4% 当前生命", "25", "70%", "40", "CD10", "2 充能", "8 跳", "320", "共享冷却", "基础驱散", "法术格挡"],
            "guardian-greaves": ["4350", "+55 移速", "+5 护甲", "+150 魔法", "+1.0 魔法恢复", "+2.5", "+1.5", "325 生命", "200 魔法", "CD 45", "44 秒", "只清自己", "1200", "49 秒", "不会被第二次"],
        }
        for iid, needles in _r223_notes.items():
            obj = _r223_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第223轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第223轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 80:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r223_base = item_base.get("items", {}) if item_base else {}
        _r223_costs = {
            "witch-blade": ("witch_blade", 2775),
            "lotus-orb": ("lotus_orb", 3850),
            "butterfly": ("butterfly", 5000),
            "heart-of-tarrasque": ("heart", 5300),
            "assault-cuirass": ("assault", 5125),
            "aeon-disk": ("aeon_disk", 3000),
            "spirit-vessel": ("spirit_vessel", 2725),
            "guardian-greaves": ("guardian_greaves", 4350),
        }
        for app_id, (base_id, want) in _r223_costs.items():
            if _r223_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r223_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r223_attrs = {
            "witch-blade": {"bonus_attack_speed": "40", "bonus_intellect": "12", "bonus_mana_regen": "1.5", "bonus_armor": "5", "int_damage_multiplier": "0.75", "slow": "25", "slow_duration": "4", "projectile_speed": "300"},
            "lotus-orb": {"bonus_armor": "10", "bonus_health_regen": "6.5", "bonus_mana_regen": "4.0", "bonus_mana": "250", "active_duration": "5"},
            "butterfly": {"bonus_agility": "30", "bonus_evasion": "30", "bonus_attack_speed": "30", "bonus_damage": "30"},
            "heart-of-tarrasque": {"bonus_strength": "40", "hp_regen": "1", "missing_health_regen": "1.5"},
            "assault-cuirass": {"bonus_attack_speed": "30", "bonus_armor": "10", "aura_radius": "1200", "aura_attack_speed": "30", "aura_positive_armor": "5", "aura_negative_armor": "-5"},
            "aeon-disk": {"bonus_health": "250", "bonus_mana": "300", "health_threshold_pct": "70", "status_resistance": "75", "buff_duration": "2.5", "cooldown_duration": "105.0 / 125.0 / 145.0 / 165.0", "initial_cooldown": "6"},
            "spirit-vessel": {"bonus_mana_regen": "1.75", "bonus_all_stats": "10", "bonus_armor": "2", "soul_radius": "1500", "soul_initial_charge": "2", "soul_heal_amount": "40", "soul_damage_amount": "25", "duration": "8.0", "restoration_reduction_enemy": "70", "enemy_hp_drain": "4"},
            "guardian-greaves": {"bonus_movement": "55", "bonus_armor": "5", "bonus_mana": "150", "mana_regen": "1.0", "aura_health_regen": "2.5", "aura_mana_regen": "1.5", "aura_radius": "1200", "replenish_health": "325", "replenish_mana": "200", "add_nostack_debuff": "1"},
        }
        for app_id, wants in _r223_attrs.items():
            base_id = _r223_costs[app_id][0]
            obj = _r223_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第223轮应为 {want}")
        _r223_cds = {
            "witch-blade": ("witch_blade", 9, False),
            "lotus-orb": ("lotus_orb", 15, 175),
            "aeon-disk": ("aeon_disk", 105, False),
            "spirit-vessel": ("spirit_vessel", 10, False),
            "guardian-greaves": ("guardian_greaves", 45, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r223_cds.items():
            obj = _r223_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if got_cd is not None and got_cd is not False and str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第223轮应为 {want_cd}")
            if got_mc is not None and got_mc is not False and str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第223轮应为 {want_mc}")
        _r223_forbidden = {
            "witch-blade": ["100% 智力", "5 秒毒", "35 攻速"],
            "lotus-orb": ["6 秒", "可以清眩晕", "免疫单体技能"],
            "butterfly": ["35% 闪避", "+35 敏捷", "+25 攻击", "5450 金"],
            "heart-of-tarrasque": ["脱战回血", "5100 金", "1.5% 最大生命/秒"],
            "assault-cuirass": ["900 光环", "Buckler 叠加"],
            "aeon-disk": ["任何伤害都会触发", "CD 固定 105", "无初始 CD"],
            "spirit-vessel": ["45%", "35 伤害", "950", "7 秒", "7 跳"],
            "guardian-greaves": ["全队驱散", "只能再吃一次", "14.5 给队友", "4450 金"],
        }
        for iid, bads in _r223_forbidden.items():
            text = (_r223_items.get(iid, {}).get("purpose") or "") + " " + (_r223_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第224轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r224_items = {x.get("id"): x for x in items.get("items", [])}
        _r224_notes = {
            "daedalus": ["5200", "+88", "30%", "225%", "37.5%", "最高倍率", "不提供必中", "水晶剑"],
            "skypiercer": ["6000", "+35 力量", "+5 甲", "+5 回血", "+25% 减速抗性", "+20% 治疗增幅", "+25% 闪避", "缴械 3 秒", "500 距离", "50 蓝", "CD15", "125%", "只禁止普攻", "强驱散", "不穿减益免疫", "共享 CD", "隐身英雄不触发"],
            "crimson-guard": ["3725", "+250 生命", "+9 回血", "+5 甲", "60%", "75", "50", "Guard 7 秒", "1200", "70/45", "2%", "39 秒", "可被驱散", "Buckler", "creep-hero", "只挡普攻", "取最高值"],
            "refresher-orb": ["5000", "+14 回血", "+7 回蓝", "CD180", "蓝325", "不再刷新物品冷却", "主背包", "刷新碎片", "不再刷新 BKB", "打断自身持续施法"],
            "sange-and-yasha": ["4000", "+16 力", "+16 敏", "+20 攻速", "+10% 移速", "+16% 状态抗性", "+30% 减速抗性", "+20% 治疗增幅", "4200→4000", "12%→10%", "16%→20%", "Sange 系", "Yasha 系", "不叠加"],
            "solar-crest": ["2575", "+7 甲", "+25 移速", "+200 生命", "+200 魔法", "+5 甲", "+60 攻速", "+15% 移速", "350", "7 秒", "1000", "蓝100", "CD16", "50%", "2.5 甲", "30 攻速", "7.5% 移速", "不能给敌人", "只挡物理", "重置护盾容量"],
            "octarine-core": ["5100", "+450 生命", "+450 魔法", "+6 魔法恢复", "+20% 冷却缩减", "25%", "不含法术吸血", "60 秒大招→48 秒", "乘算", "固定减 CD"],
            "tranquil-boots": ["900", "+65 移速", "+14 回血", "Respite", "13 秒", "+40", "+2", "打非英雄单位不触发", "未命中", "2 点/秒", "损失从 14 降到 12", "不给护甲、也不给回蓝", "creep-hero", "重置冷却类效果不会清除破损", "回血可叠", "移速不叠"],
        }
        for iid, needles in _r224_notes.items():
            obj = _r224_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第224轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第224轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 80:
                err(f"items.json: {iid}.purpose 仍为短摘要")
        _r224_base = item_base.get("items", {}) if item_base else {}
        _r224_costs = {
            "daedalus": ("greater_crit", 5200),
            "skypiercer": ("skypiercer", 6000),
            "crimson-guard": ("crimson_guard", 3725),
            "refresher-orb": ("refresher", 5000),
            "sange-and-yasha": ("sange_and_yasha", 4000),
            "solar-crest": ("solar_crest", 2575),
            "octarine-core": ("octarine_core", 5100),
            "tranquil-boots": ("tranquil_boots", 900),
        }
        for app_id, (base_id, want) in _r224_costs.items():
            if _r224_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r224_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，应为 {want}")
        _r224_attrs = {
            "daedalus": {"bonus_damage": "88", "crit_chance": "30", "crit_multiplier": "225"},
            "skypiercer": {"bonus_strength": "35", "bonus_armor": "5", "bonus_health_regen": "5", "slow_resistance": "25", "hp_regen_amp": "20", "bonus_evasion": "25", "disarm_duration": "3.0", "close_radius": "500", "buff_cooldown_acceleration_pct": "125"},
            "crimson-guard": {"bonus_health": "250", "bonus_health_regen": "9", "bonus_armor": "5", "block_damage_melee": "75", "block_damage_ranged": "50", "block_chance": "60", "duration": "7", "bonus_aoe_radius": "1200", "block_damage_active": "70", "block_chance_active": "100", "block_penalty_ranged": "25", "max_hp_pct": "2.0"},
            "refresher-orb": {"bonus_health_regen": "14", "bonus_mana_regen": "7.0", "cooldown_duration": "180"},
            "sange-and-yasha": {"bonus_strength": "16", "bonus_agility": "16", "status_resistance": "16", "bonus_attack_speed": "20", "movement_speed_percent_bonus": "10", "hp_regen_amp": "20", "slow_resistance": "30"},
            "solar-crest": {"bonus_armor": "7", "self_movement_speed": "25", "bonus_mana": "200", "bonus_health": "200", "target_movement_speed": "15", "target_attack_speed": "60", "target_armor": "5", "self_efficacy": "50", "duration": "7", "absorb_amount": "350"},
            "octarine-core": {"bonus_health": "450", "bonus_mana": "450", "bonus_cooldown": "20", "bonus_mana_regen": "6"},
            "tranquil-boots": {"bonus_movement_speed": "65", "bonus_health_regen": "14", "break_time": "13", "broken_movement_speed": "40", "broken_health_regen": "2"},
        }
        for app_id, wants in _r224_attrs.items():
            base_id = _r224_costs[app_id][0]
            obj = _r224_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第224轮应为 {want}")
        _r224_cds = {
            "skypiercer": ("skypiercer", 15, 50),
            "crimson-guard": ("crimson_guard", 40, 75),
            "refresher-orb": ("refresher", 180, 325),
            "solar-crest": ("solar_crest", 16, 100),
            "tranquil-boots": ("tranquil_boots", 13, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r224_cds.items():
            obj = _r224_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if got_cd is not None and got_cd is not False and str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第224轮应为 {want_cd}")
            if got_mc is not None and got_mc is not False and str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第224轮应为 {want_mc}")
        _r224_forbidden = {
            "daedalus": ["40% 暴击", "+80 攻击", "自带必中"],
            "skypiercer": ["隐身英雄也会触发", "眩晕 3 秒", "可穿减益免疫"],
            "crimson-guard": ["Guard 不可驱散", "会作用于 creep-hero", "格挡可叠加"],
            "refresher-orb": ["刷新全部技能与物品冷却", "CD 200", "蓝400"],
            "sange-and-yasha": ["生命恢复速度 +20%", "+12% 移速", "4200 金"],
            "solar-crest": ["只能给敌人", "护盾 250", "+8 甲", "自施护盾减半"],
            "octarine-core": ["25% 冷却缩减", "自带法术吸血"],
            "tranquil-boots": ["累计受击超过 20 点伤害", "250 点治疗", "提供护甲", "提供回蓝"],
        }
        for iid, bads in _r224_forbidden.items():
            text = (_r224_items.get(iid, {}).get("purpose") or "") + " " + (_r224_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第225轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r225_items = {x.get("id"): x for x in items.get("items", [])}
        _r225_notes = {
            "bloodthorn": ["6250", "+25 智", "+70 攻速", "+20 攻", "+4 回蓝", "900", "沉默 5 秒", "60%", "50/20", "必中", "CD15", "蓝150", "共享冷却", "6400→6250", "没有暴击", "没有穿刺", "不提供真视"],
            "abyssal-blade": ["6150", "+35 攻", "+30 力", "+15 敏", "+25 近战射程", "175", "1.6 秒", "穿减益免疫", "25%/远程 10%", "1.2 秒", "120", "2.3 秒", "触发 Bash", "Dragon Lance", "林肯"],
            "diffusal-blade": ["2500", "+15 敏", "+10 智", "40 法力", "600", "100%", "4 秒", "蓝25", "CD15", "没有驱散", "定身", "20% 物品效能", "8 蓝", "敌法师", "加法叠加"],
            "magic-wand": ["460", "+3 全属性", "20 能量", "15 生命+15 魔法", "300/300", "1200", "部分技能/物品主动不充能", "CD15", "冷却重置"],
            "silver-edge": ["5700", "+70 攻", "+35 攻速", "17 秒", "+18% 移速", "0.3 秒", "必中", "300", "Break 5 秒", "上限压到 200", "蓝75", "CD23", "物品被动", "不穿减益免疫", "Item Potency"],
            "orchid-malevolence": ["3275", "+12 智", "+35 攻速", "+20 攻", "+2.5 回蓝", "900", "沉默 5 秒", "30%", "蓝125", "CD18", "共享 CD", "自然结束", "不穿减益免疫", "不提供真视", "50/20"],
            "eye-of-skadi": ["5900", "+32 全属性", "3 秒", "-20%", "-40%", "-25", "-50%", "幻象", "20% 物品效能", "-4%/-8%", "-5 攻速", "-10%", "穿减益免疫", "不叠加", "建筑/守卫"],
            "bottle": ["675", "3 格", "2.7 秒", "110 生命", "60 魔法", "Roshan", "泉水", "90 秒", "右键存", "补满", "2 格", "信使", "死亡"],
        }
        for iid, needles in _r225_notes.items():
            obj = _r225_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第225轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第225轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 100:
                err(f"items.json: {iid}.purpose 仍不足 100 字")
        _r225_base = item_base.get("items", {}) if item_base else {}
        _r225_costs = {
            "bloodthorn": ("bloodthorn", 6250),
            "abyssal-blade": ("abyssal_blade", 6150),
            "diffusal-blade": ("diffusal_blade", 2500),
            "magic-wand": ("magic_wand", 460),
            "silver-edge": ("silver_edge", 5700),
            "orchid-malevolence": ("orchid", 3275),
            "eye-of-skadi": ("skadi", 5900),
            "bottle": ("bottle", 675),
        }
        for app_id, (base_id, want) in _r225_costs.items():
            if _r225_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r225_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第225轮应为 {want}")
        _r225_attrs = {
            "bloodthorn": {"bonus_intellect": "25", "bonus_attack_speed": "70", "bonus_mana_regen": "4", "bonus_damage": "20", "silence_duration": "5", "silence_damage_percent": "60", "proc_damage_heroes": "50", "proc_damage_creeps": "20"},
            "abyssal-blade": {"bonus_damage": "35", "bonus_strength": "30", "bonus_agility": "15", "base_attack_range_melee": "25", "bash_chance_melee": "25", "bash_chance_ranged": "10", "bash_duration": "1.2", "bash_cooldown": "2.3", "bonus_chance_damage": "120", "stun_duration": "1.6"},
            "diffusal-blade": {"bonus_agility": "15", "bonus_intellect": "10", "feedback_mana_burn": "40", "purge_slow_duration": "4.0", "damage_per_burn": "1"},
            "magic-wand": {"max_charges": "20", "charge_radius": "1200", "bonus_all_stats": "3", "restore_per_charge": "15"},
            "silver-edge": {"bonus_damage": "70", "bonus_attack_speed": "35", "windwalk_duration": "17.0", "windwalk_movement_speed": "18", "windwalk_fade_time": "0.3", "windwalk_bonus_damage": "300", "backstab_duration": "5", "max_movement_speed": "200", "visibility_radius": "1025"},
            "orchid-malevolence": {"bonus_attack_speed": "35", "bonus_damage": "20", "bonus_mana_regen": "2.5", "bonus_intellect": "12", "silence_damage_percent": "30", "silence_duration": "5"},
            "eye-of-skadi": {"bonus_all_stats": "32", "cold_slow_melee": "-20", "cold_attack_slow_melee": "-25", "cold_slow_ranged": "-40", "cold_attack_slow_ranged": "-25", "cold_duration": "3.0", "restoration_reduction": "50"},
            "bottle": {"health_restore": "110", "mana_restore": "60", "restore_time": "2.7", "max_charges": "3", "break_on_hero_damage": "1", "rune_expire_time": "90.0"},
        }
        for app_id, wants in _r225_attrs.items():
            base_id = _r225_costs[app_id][0]
            obj = _r225_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第225轮应为 {want}")
        _r225_cds = {
            "bloodthorn": ("bloodthorn", 15, 150),
            "abyssal-blade": ("abyssal_blade", 35, 75),
            "diffusal-blade": ("diffusal_blade", 15, 25),
            "magic-wand": ("magic_wand", 15, False),
            "silver-edge": ("silver_edge", 23, 75),
            "orchid-malevolence": ("orchid", 18, 125),
            "eye-of-skadi": ("skadi", False, False),
            "bottle": ("bottle", False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r225_cds.items():
            obj = _r225_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") not in (None, False) else False
            got_mc = obj.get("mc") if obj.get("mc") not in (None, False) else False
            if want_cd is False:
                if got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第225轮应为无冷却")
            elif str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第225轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第225轮应为无耗蓝")
            elif str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第225轮应为 {want_mc}")
        _r225_forbidden = {
            "bloodthorn": ["6400 金", "130% 暴击", "100% 暴击", "被动 Pierce", "仍带穿刺", "可穿减益免疫"],
            "abyssal-blade": ["6250 金", "仍提供 +16% 生命恢复", "仍提供 +30% 减速抗性", "主动不触发 Bash", "2 秒眩晕"],
            "diffusal-blade": ["主动净化", "驱散目标增益", "对部分目标可定身", "定身 3 秒"],
            "magic-wand": ["17 点", "上限 17", "只能对英雄施法充能", "冷却重置会补能量"],
            "silver-edge": ["25% 移速", "6 秒 Break", "破隐一击不能必中", "可穿减益免疫"],
            "orchid-malevolence": ["期间目标受到 30% 额外伤害", "即时 30%", "可穿减益免疫", "会提供真视"],
            "eye-of-skadi": ["35 全属性", "+35 全属性", "减速 25%/50%", "幻象不继承", "不穿减益免疫"],
            "bottle": ["90 分钟", "瞬时回血回蓝", "瞬间回满", "被打断引导"],
        }
        for iid, bads in _r225_forbidden.items():
            text = (_r225_items.get(iid, {}).get("purpose") or "") + " " + (_r225_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")
        note = _r225_items.get("diffusal-blade", {}).get("cost_note") or ""
        if "7.07 前旧版" not in note or "不采用" not in note:
            err("items.json: diffusal-blade.cost_note 未说明旧版 diffusal_blade_2 不采用")

    # ---- 第226轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r226_items = {x.get("id"): x for x in items.get("items", [])}
        _r226_notes = {
            "glimmer-cape": ["2150", "+20% 魔法抗性", "600", "0.5 秒", "隐身 5 秒", "+20 移速", "375", "CD15/蓝125", "引导", "不带驱散"],
            "force-staff": ["2200", "+10 智力", "+175 生命", "600", "0.5 秒", "550", "850", "CD19", "蓝150", "推力不可驱散", "Roshan"],
            "aether-lens": ["2100", "775→600", "2275→2100", "+200", "+300", "+2.5", "没有移速", "不增加技能作用范围", "全球技能"],
            "blink-dagger": ["2250", "1200", "CD15", "3 秒", "不能使用", "不可重置", "960", "HP Removal", "7.39", "跳满 1200", "0 施法前摇"],
            "radiance": ["4700", "+55", "25% 闪避", "650", "60", "35", "Roshan", "不叠加", "0.5 秒", "不打断引导", "1 秒间隔", "技能吸血"],
            "euls-scepter": ["2600", "+10 智力", "+2.5", "+20 移速", "550", "2.5 秒", "CD23", "蓝175", "50", "不能吹队友", "24 半径", "Roshan", "幻象"],
            "monkey-king-bar": ["5000", "+55 攻击", "+50 攻速", "80%", "70 魔法", "30", "20% 物品效能", "约 16%", "短棍", "不再提供近战 +50 攻击距离", "不是必中", "不提供真视", "约 21"],
            "overwhelming-blink": ["6800", "+25 力量", "1200", "CD15", "800", "100 + 50% 力量", "100% 力量", "4.5 秒", "35%", "70", "3 秒", "不可重置", "960", "跳满 1200"],
        }
        for iid, needles in _r226_notes.items():
            obj = _r226_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第226轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第226轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 100:
                err(f"items.json: {iid}.purpose 仍不足 100 字")
        _r226_base = item_base.get("items", {}) if item_base else {}
        _r226_costs = {
            "glimmer-cape": ("glimmer_cape", 2150),
            "force-staff": ("force_staff", 2200),
            "aether-lens": ("aether_lens", 2100),
            "blink-dagger": ("blink", 2250),
            "radiance": ("radiance", 4700),
            "euls-scepter": ("cyclone", 2600),
            "monkey-king-bar": ("monkey_king_bar", 5000),
            "overwhelming-blink": ("overwhelming_blink", 6800),
        }
        for app_id, (base_id, want) in _r226_costs.items():
            if _r226_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r226_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第226轮应为 {want}")
        _r226_attrs = {
            "glimmer-cape": {"bonus_magical_armor": "20", "barrier_block": "375", "duration": "5", "active_movement_speed": "20", "initial_fade_delay": "0.5"},
            "force-staff": {"bonus_intellect": "10", "bonus_health": "175", "push_length": "600", "enemy_cast_range": "850", "push_time": "0.5"},
            "aether-lens": {"bonus_mana": "300", "bonus_mana_regen": "2.5", "cast_range_bonus": "200"},
            "blink-dagger": {"blink_range": "1200", "blink_damage_cooldown": "3.0", "blink_range_clamp": "960"},
            "radiance": {"bonus_damage": "55", "aura_damage": "60", "aura_damage_illusions": "35", "aura_radius": "650", "evasion": "25"},
            "euls-scepter": {"bonus_intellect": "10", "bonus_mana_regen": "2.5", "bonus_movement_speed": "20", "cyclone_duration": "2.5", "tooltip_drop_damage": "50"},
            "monkey-king-bar": {"bonus_damage": "55", "bonus_attack_speed": "50", "bonus_chance": "80", "bonus_chance_damage": "70", "bonus_chance_damage_illu": "30"},
            "overwhelming-blink": {"blink_range": "1200", "blink_damage_cooldown": "3.0", "bonus_strength": "25", "radius": "800", "movement_slow": "35", "attack_slow": "70", "duration": "4.5", "damage_base": "100", "damage_pct_instant": "50", "damage_pct_over_time": "100"},
        }
        for app_id, wants in _r226_attrs.items():
            base_id = _r226_costs[app_id][0]
            obj = _r226_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第226轮应为 {want}")
        _r226_cds = {
            "glimmer-cape": ("glimmer_cape", 15, 125),
            "force-staff": ("force_staff", 19, 150),
            "aether-lens": ("aether_lens", False, False),
            "blink-dagger": ("blink", 15, False),
            "radiance": ("radiance", False, False),
            "euls-scepter": ("cyclone", 23, 175),
            "monkey-king-bar": ("monkey_king_bar", False, False),
            "overwhelming-blink": ("overwhelming_blink", 15, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r226_cds.items():
            obj = _r226_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") not in (None, False) else False
            got_mc = obj.get("mc") if obj.get("mc") not in (None, False) else False
            if want_cd is False:
                if got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第226轮应为无冷却")
            elif str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第226轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第226轮应为无耗蓝")
            elif str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第226轮应为 {want_mc}")
        _r226_forbidden = {
            "glimmer-cape": ["可以解控", "提供驱散", "+30 移速"],
            "force-staff": ["推力可被驱散", "可以推动 Roshan", "推动方向由你到目标"],
            "aether-lens": ["+225 施法距离", "+45 移速", "+50 移速", "所有技能作用范围 +200"],
            "blink-dagger": ["只剩 960", "缩短到 960", "距离降到 960", "受伤后 3 秒内仍可跳"],
            "radiance": ["15% 闪避", "致盲", "叠加灼烧"],
            "euls-scepter": ["可以吹队友", "可对友军", "可以吹起 Roshan"],
            "monkey-king-bar": ["100% 穿透", "自带真视", "完全必中", "仍提供近战攻击距离"],
            "overwhelming-blink": ["缩短至 960", "只剩 960", "距离降到 960", "3 秒内仍可跳"],
        }
        for iid, bads in _r226_forbidden.items():
            text = (_r226_items.get(iid, {}).get("purpose") or "") + " " + (_r226_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第227轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r227_items = {x.get("id"): x for x in items.get("items", [])}
        _r227_notes = {
            "ristuls-devotion": ["3800", "+8 护甲", "+1 魔法恢复", "1200", "+20% 吸血", "+18% 法术吸血", "+18% 伤害", "+2 护甲", "12%", "3.6%", "Buckler", "攻击力", "非英雄单位"],
            "echo-sabre": ["2700", "+20 攻击", "+15 力量", "+1.75 魔法恢复", "仅近战", "490", "100%", "0.8 秒", "第二击不再减速", "CD 5 秒", "鱼叉", "存", "幻象"],
            "harpoon": ["4700", "+25 攻击", "+30 力量", "+15 敏捷", "+2.5", "+25 近战", "700", "2000 弹速", "1000", "35%", "0.3 秒", "490", "首击 100%", "第二击不减速", "CD5", "不可被刷新", "Roshan", "对树"],
            "octarine-core": ["5100", "+450 生命", "+450 魔法", "+6 魔法恢复", "+20% 冷却缩减", "25%", "不含法术吸血", "60 秒大招→48 秒", "乘算", "固定减 CD", "物品"],
            "assault-cuirass": ["5125", "+10 甲", "+30 攻速", "1200", "+5 甲", "-5 甲", "+15 甲", "+60 攻速", "Buckler", "0.5 秒", "建筑", "玄冥盾牌"],
            "refresher-orb": ["5000", "+14 回血", "+7 回蓝", "CD180", "蓝325", "不再刷新物品冷却", "主背包", "刷新碎片", "不再刷新 BKB", "打断自身持续施法", "充能"],
            "desolator": ["3500", "+55", "-6", "7 秒", "20% 效能", "1.2 甲", "助攻 +1", "上限 +30", "建筑", "Stygian", "第一把"],
            "heavens-halberd": ["2400", "+12 力量", "+4.5 护甲", "+4.5 生命恢复", "500 距离", "3 秒", "CD15", "蓝50", "强驱散", "减益免疫", "共享冷却", "Riposte", "移除 +25% 闪避", "3300→2400", "750→500", "25→50"],
        }
        for iid, needles in _r227_notes.items():
            obj = _r227_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第227轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第227轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 100:
                err(f"items.json: {iid}.purpose 仍不足 100 字")
        _r227_base = item_base.get("items", {}) if item_base else {}
        _r227_costs = {
            "ristuls-devotion": ("ristuls_devotion", 3800),
            "echo-sabre": ("echo_sabre", 2700),
            "harpoon": ("harpoon", 4700),
            "octarine-core": ("octarine_core", 5100),
            "assault-cuirass": ("assault", 5125),
            "refresher-orb": ("refresher", 5000),
            "desolator": ("desolator", 3500),
            "heavens-halberd": ("heavens_halberd", 2400),
        }
        for app_id, (base_id, want) in _r227_costs.items():
            if _r227_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r227_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第227轮应为 {want}")
        _r227_attrs = {
            "ristuls-devotion": {"armor": "8", "mana_regen": "1", "armor_aura": "2", "mana_regen_aura": "1", "lifesteal_aura": "20", "spell_lifesteal_aura": "18", "damage_aura": "18", "aura_radius": "1200", "lifesteal_creeps_tooltip": "12"},
            "echo-sabre": {"bonus_damage": "20", "bonus_strength": "15", "bonus_mana_regen": "1.75", "movement_slow": "100", "slow_duration": "0.8"},
            "harpoon": {"bonus_damage": "25", "bonus_strength": "30", "bonus_agility": "15", "base_attack_range_melee": "25", "bonus_mana_regen": "2.5", "passive_cooldown": "5", "movement_slow": "100", "slow_duration": "1.0", "pull_duration": "0.3", "pull_distance_pct": "35", "min_distance": "100", "max_distance": "1000"},
            "octarine-core": {"bonus_health": "450", "bonus_mana": "450", "bonus_cooldown": "20", "bonus_mana_regen": "6"},
            "assault-cuirass": {"bonus_attack_speed": "30", "bonus_armor": "10", "aura_radius": "1200", "aura_attack_speed": "30", "aura_positive_armor": "5", "aura_negative_armor": "-5"},
            "refresher-orb": {"bonus_health_regen": "14", "bonus_mana_regen": "7.0", "cooldown_duration": "180"},
            "desolator": {"bonus_damage": "55", "corruption_armor": "-6", "corruption_duration": "7.0", "bonus_damage_per_kill": "2", "bonus_damage_per_assist": "1", "max_damage": "30"},
            "heavens-halberd": {"bonus_strength": "12", "bonus_armor": "4.5", "bonus_health_regen": "4.5", "disarm_range": "3.0", "disarm_melee": "3.0"},
        }
        for app_id, wants in _r227_attrs.items():
            base_id = _r227_costs[app_id][0]
            obj = _r227_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第227轮应为 {want}")
        _r227_cds = {
            "ristuls-devotion": ("ristuls_devotion", False, False),
            "echo-sabre": ("echo_sabre", 5, False),
            "harpoon": ("harpoon", 19, 50),
            "octarine-core": ("octarine_core", False, False),
            "assault-cuirass": ("assault", False, False),
            "refresher-orb": ("refresher", 180, 325),
            "desolator": ("desolator", False, False),
            "heavens-halberd": ("heavens_halberd", 15, 50),
        }
        for app_id, (base_id, want_cd, want_mc) in _r227_cds.items():
            obj = _r227_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") not in (None, False) else False
            got_mc = obj.get("mc") if obj.get("mc") not in (None, False) else False
            if want_cd is False:
                if got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第227轮应为无冷却")
            elif str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第227轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第227轮应为无耗蓝")
            elif str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第227轮应为 {want_mc}")
        _r227_forbidden = {
            "ristuls-devotion": ["与 Buckler 叠加", "野怪 20%", "+18% 技能伤害"],
            "echo-sabre": ["远程也能触发", "远程可用", "首击和次击都减速"],
            "harpoon": ["把敌人拉向自己", "远程英雄也能使用", "拉扯打断引导", "+10 智力"],
            "octarine-core": ["25% 冷却缩减", "自带法术吸血"],
            "assault-cuirass": ["900 光环", "Buckler 叠加"],
            "refresher-orb": ["刷新全部技能与物品冷却", "CD 200", "蓝400"],
            "desolator": ["幻象无法施加", "幻象不能继承"],
            "heavens-halberd": ["仍有闪避", "依旧提供闪避", "7.42 仍提供闪避", "Riposte 会加速天堂之戟"],
        }
        for iid, bads in _r227_forbidden.items():
            text = (_r227_items.get(iid, {}).get("purpose") or "") + " " + (_r227_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第228轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r228_items = {x.get("id"): x for x in items.get("items", [])}
        _r228_notes = {
            "aeon-disk": ["3000", "+250 生命", "+300 魔法", "70%", "玩家来源", "强驱散", "2.5 秒", "归零", "+75% 状态抗性", "105", "125", "145", "165", "6 秒初始 CD", "只挡伤害", "不阻止新控制", "活力之球 1000", "能量之球 800", "图纸 1200", "否决坠饰", "HP Removal", "瞬杀", "召唤物"],
            "pavise": ["1250", "+3 护甲", "+175 魔法", "+175 生命", "1000", "250 点物理伤害屏障", "7 秒", "CD16", "蓝60", "675→575", "1350→1250", "只挡物理", "刷新"],
            "pipe-of-insight": ["3725", "+20% 魔法抗性", "+14 生命恢复", "1200", "+8% 魔法抗性", "425", "8 秒", "CD50", "蓝150", "60→50", "可被驱散", "不叠加", "建筑", "纯粹伤害", "BKB"],
            "divine-rapier": ["5600", "+100 攻击", "+250 攻击", "合计 350", "+25% 法术增强", "CD6", "仅切回攻击模式", "默认", "Free Rapier", "7.41e", "不叠加", "圣者遗物 3400", "恶魔刀锋 2200", "不会先死"],
            "greater-horn-of-battle": ["0 金", "15:00", "Super Creeps", "Mega Creeps", "6 座", "全地图", "无蓝耗", "CD30", "1 充能", "不叠加", "背包", "每线至少 1 只攻城车", "1 只旗手", "第 2 次死亡", "神杖碎片", "不保证 Mega"],
            "rod-of-atos": ["2250", "+15 智力", "+275 生命", "1100", "1900", "2 秒", "真视", "CD18", "蓝100", "减益免疫", "共享冷却", "刷新 2 秒", "不叠加", "无敌", "隐藏"],
            "butterfly": ["5000", "+30 敏捷", "+30 攻速", "+30 攻击", "+30% 闪避", "5450→5000", "35%→30%", "不再提供 +20% 基础攻速", "2800+1300+900", "递减", "42.86%", "不替代 BKB", "金箍棒 80%", "弹道命中"],
            "heart-of-tarrasque": ["5300", "7.41f", "图纸 800", "+40 力量", "1% 最大生命", "1.5%", "无脱战限制", "多件只叠固定 1%", "Behemoth's Blood", "满血", "幻象", "减疗"],
        }
        for iid, needles in _r228_notes.items():
            obj = _r228_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第228轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第228轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 100:
                err(f"items.json: {iid}.purpose 仍不足 100 字")
        _r228_base = item_base.get("items", {}) if item_base else {}
        _r228_costs = {
            "aeon-disk": ("aeon_disk", 3000),
            "pavise": ("pavise", 1250),
            "pipe-of-insight": ("pipe", 3725),
            "divine-rapier": ("rapier", 5600),
            "rod-of-atos": ("rod_of_atos", 2250),
            "butterfly": ("butterfly", 5000),
            "heart-of-tarrasque": ("heart", 5300),
        }
        for app_id, (base_id, want) in _r228_costs.items():
            if _r228_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r228_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第228轮应为 {want}")
        if _r228_items.get("greater-horn-of-battle", {}).get("cost") != 0:
            err("items.json: greater-horn-of-battle.cost 应为 0")
        _r228_attrs = {
            "aeon-disk": {"bonus_health": "250", "bonus_mana": "300", "health_threshold_pct": "70", "status_resistance": "75", "buff_duration": "2.5", "cooldown_duration": "105.0 / 125.0 / 145.0 / 165.0", "initial_cooldown": "6"},
            "pavise": {"bonus_armor": "3", "bonus_mana": "175", "bonus_health": "175", "duration": "7", "absorb_amount": "250"},
            "pipe-of-insight": {"health_regen": "14", "magic_resistance": "20", "magic_resistance_aura": "8", "aura_radius": "1200", "barrier_block": "425", "barrier_duration": "8.0", "barrier_radius": "1200", "barrier_block_creep": "425", "add_nostack_debuff": "1"},
            "divine-rapier": {"bonus_spell_amp": "25", "bonus_damage": "250", "bonus_damage_base": "100"},
            "rod-of-atos": {"bonus_intellect": "15", "bonus_hp": "275", "duration": "2.0"},
            "butterfly": {"bonus_agility": "30", "bonus_evasion": "30", "bonus_attack_speed": "30", "bonus_damage": "30"},
            "heart-of-tarrasque": {"bonus_strength": "40", "hp_regen": "1", "missing_health_regen": "1.5"},
        }
        for app_id, wants in _r228_attrs.items():
            base_id = _r228_costs[app_id][0]
            obj = _r228_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第228轮应为 {want}")
        _r228_cds = {
            "aeon-disk": ("aeon_disk", 105, False),
            "pavise": ("pavise", 16, 60),
            "pipe-of-insight": ("pipe", 50, 150),
            "divine-rapier": ("rapier", 6, False),
            "rod-of-atos": ("rod_of_atos", 18, 100),
            "butterfly": ("butterfly", False, False),
            "heart-of-tarrasque": ("heart", False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r228_cds.items():
            obj = _r228_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") not in (None, False) else False
            got_mc = obj.get("mc") if obj.get("mc") not in (None, False) else False
            if want_cd is False:
                if got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第228轮应为无冷却")
            elif str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第228轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第228轮应为无耗蓝")
            elif str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第228轮应为 {want_mc}")
        _r228_forbidden = {
            "aeon-disk": ["任何伤害都会触发", "无敌 2.5 秒", "卖店重置", "无初始 CD", "组件 1200+1200+600"],
            "pavise": ["魔法屏障", "挡住魔法", "1350 金"],
            "pipe-of-insight": ["60 秒 CD", "CD60", "屏障可叠加", "重复叠加", "魔法免疫"],
            "divine-rapier": ["同时获得 +250 攻击与 +25% 法术增强", "两种加成会同时提供", "+350 攻击与 +25% 法术增强", "350 攻击和 25% 法术增强"],
            "greater-horn-of-battle": ["必定 Mega", "每次使用都 Mega", "必出 Mega", "20:00"],
            "rod-of-atos": ["1500 弹速", "1500 速度", "定身穿减益免疫", "稳定先手"],
            "butterfly": ["35% 闪避", "+35 敏捷", "+25 攻击", "5450 金"],
            "heart-of-tarrasque": ["脱战回血", "5100 金", "1.5% 最大生命/秒", "多件叠加残血回复"],
        }
        for iid, bads in _r228_forbidden.items():
            text = (_r228_items.get(iid, {}).get("purpose") or "") + " " + (_r228_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第229轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r229_items = {x.get("id"): x for x in items.get("items", [])}
        _r229_notes = {
            "tranquil-boots": ["900", "+65 移速", "+14 回血", "Respite", "13 秒", "+40", "+2", "打非英雄单位不触发", "未命中", "被闪避", "幻象始终", "拆解", "回血可叠", "移速不叠"],
            "lotus-orb": ["3850", "+10 护甲", "+6.5", "+4 回蓝", "+250 魔法", "900", "5 秒", "CD 15", "蓝 175", "基础驱散", "不取消原技能", "克隆体", "幻象", "精神熊", "creep-hero", "creep-hero 只套盾、不反弹", "反弹判定先于法术格挡", "不能当免控"],
            "daedalus": ["5200", "+88", "30%", "225%", "37.5%", "最高倍率", "不提供必中", "水晶剑", "被闪避时不结算"],
            "boots-of-travel": ["2500", "+90 移速", "40 秒", "不消耗卷轴", "友方单位", "2000", "4500", "+110 移速", "友方英雄", "2 秒", "建筑", "前哨"],
            "shivas-guard": ["4500", "+17 护甲", "+60 范围", "840", "实际约 900", "225", "30%", "4 秒", "CD27", "蓝75", "-40 攻速", "不叠加", "穿减益免疫", "光环半径 1200"],
            "bloodslinger": ["925", "+100 生命", "+8 智力", "+1.25 魔法恢复", "1200", "1400", "300", "50", "15", "5 秒", "合计 125", "30%", "15%", "CD30", "100 生命", "共享冷却"],
            "ethereal-blade": ["5200", "+25 全属性", "800", "1400", "4 秒", "物理免疫", "不可被攻击", "不能攻击", "魔法伤害 +30%", "80% 减速", "1×全属性+50", "CD20/蓝100", "幽魂权杖", "减益免疫时虚化不生效"],
            "scythe-of-vyse": ["5200", "+30 智力", "+8.5", "800", "2.8 秒", "CD20", "蓝250", "140", "普通幻象", "强幻象", "不施加 break", "强驱散"],
        }
        for iid, needles in _r229_notes.items():
            obj = _r229_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第229轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第229轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 100:
                err(f"items.json: {iid}.purpose 仍不足 100 字")
        _r229_base = item_base.get("items", {}) if item_base else {}
        _r229_costs = {
            "tranquil-boots": ("tranquil_boots", 900),
            "lotus-orb": ("lotus_orb", 3850),
            "daedalus": ("greater_crit", 5200),
            "boots-of-travel": ("travel_boots", 2500),
            "shivas-guard": ("shivas_guard", 4500),
            "bloodslinger": ("bloodslinger", 925),
            "ethereal-blade": ("ethereal_blade", 5200),
            "scythe-of-vyse": ("sheepstick", 5200),
        }
        for app_id, (base_id, want) in _r229_costs.items():
            if _r229_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r229_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第229轮应为 {want}")
        if (_r229_base.get("travel_boots_2") or {}).get("cost") != 4500:
            err("item_base.json: travel_boots_2.cost 应为 4500")
        _r229_attrs = {
            "tranquil-boots": {"bonus_movement_speed": "65", "bonus_health_regen": "14", "break_time": "13", "broken_movement_speed": "40", "broken_health_regen": "2"},
            "lotus-orb": {"bonus_armor": "10", "bonus_health_regen": "6.5", "bonus_mana_regen": "4.0", "bonus_mana": "250", "active_duration": "5"},
            "daedalus": {"bonus_damage": "88", "crit_chance": "30", "crit_multiplier": "225"},
            "boots-of-travel": {"bonus_movement_speed": "90", "maximum_distance": "800", "vision_radius": "200", "tp_cooldown": "40"},
            "shivas-guard": {"bonus_armor": "17", "bonus_aoe": "60", "aura_radius": "1200", "aura_attack_speed": "-40", "blast_damage": "225", "blast_movement_speed": "-30", "blast_debuff_duration": "4.0", "blast_radius": "840", "blast_speed": "400"},
            "bloodslinger": {"speed": "1400", "radius": "300", "movespeed_slow_min": "-15", "movespeed_slow_max": "-30", "bonus_health": "100", "bonus_mana_regen": "1.25", "bonus_intellect": "8", "damage_over_time": "15", "impact_damage": "50", "tick_rate": "1", "debuff_duration": "5"},
            "ethereal-blade": {"bonus_agility": "25", "bonus_strength": "25", "bonus_intellect": "25", "blast_movement_slow": "-80", "duration": "4.0", "blast_stat_multiplier": "1.0", "blast_damage_base": "50", "projectile_speed": "1400"},
            "scythe-of-vyse": {"bonus_intellect": "30", "bonus_mana_regen": "8.5", "sheep_duration": "2.8", "sheep_movement_speed": "140"},
        }
        for app_id, wants in _r229_attrs.items():
            base_id = _r229_costs[app_id][0]
            obj = _r229_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第229轮应为 {want}")
        _r229_cds = {
            "tranquil-boots": ("tranquil_boots", 13, False),
            "lotus-orb": ("lotus_orb", 15, 175),
            "daedalus": ("greater_crit", False, False),
            "boots-of-travel": ("travel_boots", False, False),
            "shivas-guard": ("shivas_guard", 27, 75),
            "bloodslinger": ("bloodslinger", 30, False),
            "ethereal-blade": ("ethereal_blade", 20, 100),
            "scythe-of-vyse": ("sheepstick", 20, 250),
        }
        for app_id, (base_id, want_cd, want_mc) in _r229_cds.items():
            obj = _r229_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") not in (None, False) else False
            got_mc = obj.get("mc") if obj.get("mc") not in (None, False) else False
            if want_cd is False:
                if got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第229轮应为无冷却")
            elif str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第229轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第229轮应为无耗蓝")
            elif str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第229轮应为 {want_mc}")
        _r229_forbidden = {
            "tranquil-boots": ["累计受击超过 20 点伤害", "250 点治疗", "提供护甲", "提供回蓝"],
            "lotus-orb": ["6 秒", "可以清眩晕", "免疫单体技能", "只能给友方英雄"],
            "daedalus": ["40% 暴击", "+80 攻击", "自带必中", "同时放大技能伤害"],
            "boots-of-travel": ["仍消耗卷轴", "1 级可传友方英雄", "2 级仍 3 秒引导"],
            "shivas-guard": ["900 光环", "光环半径 900", "光环只减移速", "光环叠加", "Buckler 叠加", "主动半径只有 840"],
            "bloodslinger": ["生命消耗 75", "耗蓝", "总伤害 75", "减速 15%→30%"],
            "ethereal-blade": ["虚化=魔免", "魔法免疫", "只保护友军不受魔法", "不增加魔法易伤", "CD22"],
            "scythe-of-vyse": ["3.5 秒", "秒杀所有幻象", "会施加 break", "可穿减益免疫", "可被基础驱散"],
        }
        for iid, bads in _r229_forbidden.items():
            text = (_r229_items.get(iid, {}).get("purpose") or "") + " " + (_r229_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第230轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r230_items = {x.get("id"): x for x in items.get("items", [])}
        _r230_notes = {
            "linkens-sphere": ["4800", "+17 全属性", "+6.5 生命恢复", "+4.25 魔法恢复", "每 14 秒", "700", "14 秒", "转移即进 CD", "再进一次 CD", "克隆体", "creep-hero", "幻象", "不挡友军", "点地/范围", "弹道"],
            "blade-mail": ["2350", "+15 攻击", "+7 护甲", "10 + 攻击伤害 15%", "5.5 秒", "85%", "10 + 100% 攻击伤害", "CD25/蓝25", "HP removal", "No-Reflection", "多件刃甲不叠加", "不打断引导"],
            "battle-fury": ["3900", "+50 攻击", "+7.5", "+2.75", "60%", "40%", "650", "Quell", "+10/+5", "Chop Tree CD3", "不伤害建筑、守卫与信使", "远程买了没有溅射"],
            "octarine-core": ["5100", "+450 生命", "+450 魔法", "+6 魔法恢复", "+20%", "25%", "乘算", "技能与物品", "不含法术吸血"],
            "mage-slayer": ["3100", "+18%", "+15 攻击", "+5.5", "+2.5", "3 秒", "40 物理/秒", "40%", "7.42", "幻象可继承", "Item Potency", "20% 效能", "8 个百分点", "基本驱散", "建筑/守卫", "HP removal"],
            "guardian-greaves": ["4350", "+55", "+5 护甲", "+150", "+1 回蓝", "1200", "+2.5", "+1.5", "325", "200", "CD 45", "基础驱散", "只清自身", "44 秒", "49 秒", "残血"],
            "caduceus": ["5400", "2200", "2600", "600", "+8 力", "+8 敏", "+20 智", "+175", "+6", "+3", "Force", "600", "850", "CD19", "蓝150", "175", "40%", "200", "20%", "8 秒独立 CD", "不触发"],
            "observer-ward": ["0 金", "初始 2", "上限 4", "135 秒", "1600", "360 秒", "500", "英雄 2 下", "非英雄 8 下", "70 金/100 经验", "+4 金/+8 经验", "任意血量反补", "pip"],
        }
        for iid, needles in _r230_notes.items():
            obj = _r230_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第230轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第230轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 100:
                err(f"items.json: {iid}.purpose 仍不足 100 字")
        _r230_base = item_base.get("items", {}) if item_base else {}
        _r230_costs = {
            "linkens-sphere": ("sphere", 4800),
            "blade-mail": ("blade_mail", 2350),
            "battle-fury": ("bfury", 3900),
            "octarine-core": ("octarine_core", 5100),
            "mage-slayer": ("mage_slayer", 3100),
            "guardian-greaves": ("guardian_greaves", 4350),
            "caduceus": ("caduceus", 5400),
            "observer-ward": (None, 0),
        }
        for app_id, (base_id, want) in _r230_costs.items():
            if _r230_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            if base_id is None:
                continue
            got = (_r230_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第230轮应为 {want}")
        _r230_attrs = {
            "linkens-sphere": {"bonus_all_stats": "17", "block_cooldown": "14.0", "upgrade_absorb_duration": "14.0"},
            "blade-mail": {"bonus_damage": "15", "bonus_armor": "7", "duration": "5.5", "active_reflection_pct": "85", "passive_reflection_constant": "10", "passive_reflection_pct": "15"},
            "battle-fury": {"bonus_damage": "50", "bonus_health_regen": "7.5", "bonus_mana_regen": "2.75", "cleave_damage_percent": "60", "cleave_damage_percent_creep": "40", "quelling_bonus": "10", "quelling_bonus_ranged": "5"},
            "octarine-core": {"bonus_health": "450", "bonus_mana": "450", "bonus_cooldown": "20", "bonus_mana_regen": "6"},
            "mage-slayer": {"bonus_magical_armor": "18", "bonus_damage": "15", "bonus_health_regen": "5.5", "bonus_mana_regen": "2.5", "duration": "3", "dps": "40", "spell_amp_debuff": "40"},
            "guardian-greaves": {"bonus_movement": "55", "bonus_armor": "5", "bonus_mana": "150", "mana_regen": "1.0", "aura_health_regen": "2.5", "aura_mana_regen": "1.5", "aura_radius": "1200", "replenish_health": "325", "replenish_mana": "200"},
            "caduceus": {"bonus_strength": "8", "bonus_agility": "8", "bonus_intellect": "20", "bonus_health": "175", "bonus_health_regen": "6", "bonus_mana_regen": "3", "bonus_spell_damage": "175", "slow": "40", "slow_duration": "2", "bonus_heal": "200", "haste": "20", "haste_duration": "2"},
        }
        for app_id, wants in _r230_attrs.items():
            base_id = _r230_costs[app_id][0]
            obj = _r230_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第230轮应为 {want}")
        if any(a.get("key") == "damage_absorb" for a in (_r230_base.get("sphere", {}).get("attrib") or [])):
            err("item_base.json: sphere.damage_absorb 300 为旧版遗留，应移除")
        _r230_cds = {
            "linkens-sphere": ("sphere", 14, False),
            "blade-mail": ("blade_mail", 25, 25),
            "battle-fury": ("bfury", 3, False),
            "octarine-core": ("octarine_core", False, False),
            "mage-slayer": ("mage_slayer", False, False),
            "guardian-greaves": ("guardian_greaves", 45, False),
            "caduceus": ("caduceus", 19, 150),
            "observer-ward": (None, False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r230_cds.items():
            if base_id is None:
                continue
            obj = _r230_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") not in (None, False) else False
            got_mc = obj.get("mc") if obj.get("mc") not in (None, False) else False
            if want_cd is False:
                if got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第230轮应为无冷却")
            elif str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第230轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第230轮应为无耗蓝")
            elif str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第230轮应为 {want_mc}")
        _r230_forbidden = {
            "linkens-sphere": ["+16 全属性", "转移 10 秒", "给友军后自己仍保留格挡", "幻象可获得格挡", "挡范围技能", "能挡友军技能"],
            "blade-mail": ["反弹 100%", "主动期间被动仍 15%", "多件叠加", "反射伤害吃技能吸血", "主动会打断引导"],
            "battle-fury": ["远程可溅射", "对建筑溅射", "Quell 8/4", "CD4", "单目标也溅射", "对英雄 40%"],
            "octarine-core": ["25% 冷却缩减", "不含技能冷却", "加法叠加", "提供法术吸血", "刷新物品"],
            "mage-slayer": ["+12 攻击", "35 物理/秒", "是 40% 全伤害减免", "不可驱散", "建筑有效"],
            "guardian-greaves": ["当前总价 4450", "+50 移速", "是团队净化", "对队友驱散", "Mend 可重复治疗"],
            "caduceus": ["Force 会消耗内部 CD", "推友军造成伤害", "点地技能触发 Empower", "敌我共用一个 8 秒 CD", "CD8"],
            "observer-ward": ["英雄 10 下", "非英雄 10 下", "初始 4", "上限 2", "持续 300 秒", "放置 600", "每分钟 +10 金"],
        }
        for iid, bads in _r230_forbidden.items():
            text = (_r230_items.get(iid, {}).get("purpose") or "") + " " + (_r230_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 7.42a 基础属性 / 天赋 / 道具回归检查 ----
    if hero_base:
        hb = hero_base.get("heroes", {})
        hb_expected = {
            "riki": {"base_agi": 26},
            "omniknight": {"agi_gain": 1.5},
            "wraith-king": {"agi_gain": 1.5},
            "kez": {"base_int": 18, "int_gain": 1.9},
            "meepo": {"move_speed": 305, "agi_gain": 2.0},
            "visage": {"int_gain": 2.6},
            "lina": {"base_str": 21, "agi_gain": 2.6},
            "dazzle": {"base_int": 23},
            "bristleback": {"base_int": 15},
        }
        for hero, fields in hb_expected.items():
            if hero not in hb:
                err(f"hero_base.json: 缺少 7.42a 核对英雄 {hero}")
                continue
            for field, want in fields.items():
                got = hb[hero].get(field)
                if got != want:
                    err(f"hero_base.json: {hero}.{field}={got!r}，7.42a 应为 {want}")

        # heroes.json 内嵌 base_stats 必须与 hero_base.json 同步，避免教练读到两份不同属性
        if heroes:
            _base_fields = [
                "base_health", "base_health_regen", "base_mana", "base_mana_regen",
                "base_armor", "base_mr", "base_attack_min", "base_attack_max",
                "base_str", "base_agi", "base_int", "str_gain", "agi_gain", "int_gain",
                "attack_range", "attack_rate", "base_attack_time", "move_speed",
                "turn_rate", "day_vision", "night_vision",
            ]
            for h in heroes.get("heroes", []):
                hid = h.get("id")
                bs = h.get("base_stats")
                hb_hero = hb.get(hid)
                if not bs or not hb_hero:
                    continue
                for field in _base_fields:
                    if field in bs and field in hb_hero and bs[field] != hb_hero[field]:
                        err(f"heroes.json: {hid}.base_stats.{field}={bs[field]!r}，与 hero_base.json {hb_hero[field]!r} 不一致")

    if talents:
        th = talents.get("heroes", {})
        talent_expected = [
            ("centaur-warrunner", 10, "special_bonus_hp_regen_4", "+4.5 Health Regen", "+4.5"),
            ("centaur-warrunner", 20, "special_bonus_unique_centaur_5", "-30s Stampede Cooldown", "-30"),
            ("enigma", 20, "special_bonus_unique_enigma_3", "+25 Eidolon Damage", "+25"),
            ("natures-prophet", 10, "special_bonus_unique_furion_5", "+30 Wrath of Nature Base Damage", "+30"),
            ("bristleback", 25, "special_bonus_unique_bristleback", "-35 Bristleback Damage Threshold", "-35"),
            ("abaddon", 10, "special_bonus_unique_abaddon_5", "+20 Curse of Avernus DPS", "+20"),
            ("dazzle", 10, "special_bonus_unique_dazzle_shadow_wave_cast_range", "+100 Shadow Wave Cast Range", "+100"),
        ]
        for hero, level, name, text, value in talent_expected:
            options = [o for L in th.get(hero, {}).get("levels", []) if L.get("level") == level
                       for o in L.get("options", []) if o.get("name") == name]
            if not options:
                err(f"talents.json: 缺少 7.42a 核对天赋 {hero}/{level}/{name}")
                continue
            opt = options[0]
            if opt.get("text") != text or opt.get("special_bonus_value") != value:
                err(f"talents.json: {hero}/{level}/{name} text/value={opt.get('text')!r}/{opt.get('special_bonus_value')!r}，7.42a 应为 {text!r}/{value!r}")

    if item_base:
        ib = item_base.get("items", {})
        skadi = ib.get("skadi", {})
        skadi_stats = next((a.get("value") for a in skadi.get("attrib", []) if a.get("key") == "bonus_all_stats"), None)
        if skadi_stats != "32":
            err(f"item_base.json: skadi.bonus_all_stats={skadi_stats!r}，7.42a 应为 32")
        bg = ib.get("blood_grenade", {})
        bg_cost = next((a.get("value") for a in bg.get("attrib", []) if a.get("key") == "health_cost"), None)
        if bg_cost != "100":
            err(f"item_base.json: blood_grenade.health_cost={bg_cost!r}，7.42a 应为 100")
        aba = ability_base.get("abilities", {}).get("abaddon_aphotic_shield")
        if not aba:
            err("ability_base.json: 缺少 abaddon_aphotic_shield")
        elif aba.get("cooldown") != ["13", "11", "9", "7"]:
            err(f"ability_base.json: abaddon_aphotic_shield.cooldown={aba.get('cooldown')!r}，7.42a 应为 13/11/9/7")

    def _iter_strings(obj, path=""):
        if isinstance(obj, dict):
            for k, v in obj.items():
                yield from _iter_strings(v, f"{path}.{k}" if path else str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                yield from _iter_strings(v, f"{path}[{i}]")
        elif isinstance(obj, str):
            yield path, obj

    _corpora = []
    if rules:
        _corpora.append(("rules.json", rules.get("principles", [])))
    if inference:
        _corpora.append(("inference.json", inference.get("inferences", [])))
    if matchups:
        _corpora.append(("matchups.json", matchups.get("matchups", [])))
    if items:
        _corpora.append(("items.json", items.get("items", [])))
        _corpora.append(("items.json", items.get("builds", [])))
    if tactics:
        _corpora.append(("tactics.json", [v for k, v in tactics.items() if k != "meta"]))


    # ---- 第231轮：8 件最短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r231_items = {x.get("id"): x for x in items.get("items", [])}
        _r231_notes = {
            "satanic": ["5050", "+25 力量", "+25 攻击", "25% 被动", "175%", "CD40", "60%", "加法叠加", "物理攻击", "建筑/守卫/信使"],
            "butterfly": ["5000", "+30 敏捷", "+30 攻速", "+30 攻击", "+30% 闪避", "30 敏捷", "5.0 护甲", "合计约 +60 攻速", "42.86%"],
            "magic-wand": ["460", "+3 全属性", "20 能量", "300/300", "1200", "固定 +1", "死亡不会清空", "CD15"],
            "radiance": ["4700", "+55 攻击", "+25% 闪避", "650", "60 魔法", "35/秒", "建筑无效", "不提供视野", "打断/禁用敌方跳刀"],
            "spirit-vessel": ["2725", "+10 全属性", "+1.75", "+2 甲", "850", "4% 当前生命", "25", "70%", "40", "CD10", "空瓶时", "补 2", "非空补 1", "主背包", "幻象/creep-hero", "8 跳", "320"],
            "witch-blade": ["2775", "+40 攻速", "+12 智", "+1.5 回蓝", "+5 甲", "+300 弹速", "0.75×智力", "25% 减速", "CD9", "不作用于建筑/守卫/友军", "先挂毒", "3 倍智力"],
            "power-treads": ["1400", "+25 攻速", "近战 +55", "远程 +45", "+10 力量", "200 生命", "1.7 甲", "120 蓝", "1.25% 魔抗", "打断持续施法", "属性加成可分别叠加"],
            "bottle": ["675", "3 格", "2.7 秒", "110 生命", "60 魔法", "90 秒", "赏金/水符", "2 格", "Ctrl", "打断持续施法"],
        }
        for iid, needles in _r231_notes.items():
            obj = _r231_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第231轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第231轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 120:
                err(f"items.json: {iid}.purpose 仍不足 120 字")
        _r231_base = item_base.get("items", {}) if item_base else {}
        _r231_costs = {
            "satanic": ("satanic", 5050),
            "butterfly": ("butterfly", 5000),
            "magic-wand": ("magic_wand", 460),
            "radiance": ("radiance", 4700),
            "spirit-vessel": ("spirit_vessel", 2725),
            "witch-blade": ("witch_blade", 2775),
            "power-treads": ("power_treads", 1400),
            "bottle": ("bottle", 675),
        }
        for app_id, (base_id, want) in _r231_costs.items():
            if _r231_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r231_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第231轮应为 {want}")
        _r231_attrs = {
            "satanic": {"bonus_strength": "25", "bonus_damage": "25", "lifesteal_percent": "25", "unholy_lifesteal_total_tooltip": "175", "unholy_duration": "6.0"},
            "butterfly": {"bonus_agility": "30", "bonus_evasion": "30", "bonus_attack_speed": "30", "bonus_damage": "30"},
            "magic-wand": {"max_charges": "20", "charge_radius": "1200", "bonus_all_stats": "3", "restore_per_charge": "15"},
            "radiance": {"bonus_damage": "55", "aura_damage": "60", "aura_damage_illusions": "35", "evasion": "25", "aura_radius": "650"},
            "spirit-vessel": {"bonus_mana_regen": "1.75", "bonus_all_stats": "10", "bonus_armor": "2", "soul_radius": "1500", "soul_initial_charge": "2", "soul_additional_charges": "1", "soul_heal_amount": "40", "soul_damage_amount": "25", "duration": "8.0", "restoration_reduction_enemy": "70", "enemy_hp_drain": "4"},
            "witch-blade": {"bonus_attack_speed": "40", "bonus_intellect": "12", "bonus_mana_regen": "1.5", "bonus_armor": "5", "int_damage_multiplier": "0.75", "slow": "25", "slow_duration": "4", "projectile_speed": "300"},
            "power-treads": {"bonus_movement_speed_ranged": "45", "bonus_movement_speed_melee": "55", "bonus_stat": "10", "bonus_attack_speed": "25"},
            "bottle": {"health_restore": "110", "mana_restore": "60", "restore_time": "2.7", "max_charges": "3", "break_on_hero_damage": "1", "rune_expire_time": "90.0"},
        }
        for app_id, wants in _r231_attrs.items():
            base_id = _r231_costs[app_id][0]
            obj = _r231_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第231轮应为 {want}")
        _r231_cds = {
            "satanic": ("satanic", 40, False),
            "butterfly": ("butterfly", False, False),
            "magic-wand": ("magic_wand", 15, False),
            "radiance": ("radiance", False, False),
            "spirit-vessel": ("spirit_vessel", 10, False),
            "witch-blade": ("witch_blade", 9, False),
            "power-treads": ("power_treads", False, False),
            "bottle": ("bottle", False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r231_cds.items():
            obj = _r231_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if want_cd is False:
                if got_cd is not None and got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第231轮应为无冷却")
            elif got_cd is None or got_cd is False or str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第231轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not None and got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第231轮应为无耗蓝")
        _r231_forbidden = {
            "satanic": ["30% 被动", "CD30", "不能与其它吸血叠加"],
            "butterfly": ["35% 闪避", "+35 敏捷", "总计 5450", "只对魔法有效"],
            "magic-wand": ["17 点", "上限 17", "死亡会清空充能"],
            "radiance": ["对建筑有效", "提供真视", "15% 闪避", "不打断跳刀"],
            "spirit-vessel": ["自身死亡各加 1", "450 范围", "45%", "35 伤害"],
            "witch-blade": ["对建筑生效", "5 秒毒", "35 攻速"],
            "power-treads": ["10 力量=250 生命", "切属性不会打断", "鞋类移速叠加"],
            "bottle": ["90 分钟", "瞬间回满", "瓶中有符可掉落", "不打断持续施法"],
        }
        for iid, bads in _r231_forbidden.items():
            text = (_r231_items.get(iid, {}).get("purpose") or "") + " " + (_r231_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第232轮：8 件短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r232_items = {x.get("id"): x for x in items.get("items", [])}
        _r232_notes = {
            "sentry-ward": ["50 金", "1050", "420", "500", "150", "2 下", "10 下", "满血", "300"],
            "manta-style": ["4550", "300%", "35% 物品效能", "0.1 秒", "CD34", "125", "33%", "25%"],
            "sange-and-yasha": ["4000", "320 生命", "1.6 回血", "2.67 甲", "+36 攻速", "16% 状态抗性", "30% 减速抗性", "20% 治疗"],
            "mjollnir": ["5500", "25%", "180", "650", "12", "必中", "12 秒", "20%", "225", "4 个额外", "CD35", "蓝50"],
            "mask-of-madness": ["1800", "22% 吸血", "100 攻速", "12%", "6%", "-7 护甲", "沉默", "CD16", "蓝25"],
            "helm-of-the-dominator": ["2550", "700", "蓝50", "CD45", "线上小兵", "召唤物", "creep-hero", "1000", "370", "50%", "100 金"],
            "meteor-hammer": ["2750", "+22 智", "150", "0.75", "60", "15%", "75%", "CD24", "蓝75"],
            "eternal-shroud": ["7.41", "移除", "不可购买", "3800"],
        }
        for iid, needles in _r232_notes.items():
            obj = _r232_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第232轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第232轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 120:
                err(f"items.json: {iid}.purpose 仍不足 120 字")
        _r232_base = item_base.get("items", {}) if item_base else {}
        _r232_costs = {
            "sentry-ward": ("ward_sentry", 50),
            "manta-style": ("manta", 4550),
            "sange-and-yasha": ("sange_and_yasha", 4000),
            "mjollnir": ("mjollnir", 5500),
            "mask-of-madness": ("mask_of_madness", 1800),
            "helm-of-the-dominator": ("helm_of_the_dominator", 2550),
            "meteor-hammer": ("meteor_hammer", 2750),
        }
        for app_id, (base_id, want) in _r232_costs.items():
            if _r232_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r232_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第232轮应为 {want}")
        _r232_attrs = {
            "manta": {
                "bonus_agility": "26", "bonus_strength": "10", "bonus_intellect": "10",
                "bonus_attack_speed": "15", "bonus_movement_speed": "6",
                "images_count": "2", "illusion_effectiveness": "35", "illusion_duration": "18",
                "images_take_damage_percent": "200", "tooltip_damage_incoming_total_pct": "300",
            },
            "sange_and_yasha": {
                "bonus_strength": "16", "bonus_agility": "16", "bonus_attack_speed": "20",
                "status_resistance": "16", "slow_resistance": "30", "hp_regen_amp": "20",
                "movement_speed_percent_bonus": "10", "movement_speed_percent_bonus_melee": "10",
            },
            "mjollnir": {
                "bonus_damage": "25", "bonus_attack_speed": "90", "chain_chance": "25",
                "chain_damage": "180", "static_duration": "12.0", "static_chance": "20",
                "static_strikes": "4", "static_damage": "225", "static_cooldown": "1.0",
            },
            "mask_of_madness": {
                "bonus_damage": "15", "bonus_attack_speed": "10", "lifesteal_percent": "22",
                "berserk_bonus_attack_speed": "100", "berserk_bonus_movement_speed_melee": "12",
                "berserk_bonus_movement_speed": "6", "berserk_armor_reduction": "7",
                "berserk_slow_resist_melee": "30", "berserk_slow_resist": "15", "berserk_duration": "6.0",
            },
            "helm_of_the_dominator": {
                "bonus_stats": "6", "bonus_armor": "6", "bonus_regen": "6", "health_min": "1000",
                "speed_base": "370", "bounty_gold": "100", "creep_bonus_damage": "25",
                "creep_bonus_hp_regen": "12", "creep_bonus_mp_regen": "4", "creep_bonus_armor": "4",
                "count_limit": "1", "creep_damage_taken_cooldown": "3",
            },
            "meteor_hammer": {
                "bonus_strength": "6", "bonus_agility": "6", "bonus_intellect": "22",
                "spell_amp": "6", "mana_regen_multiplier": "20", "burn_dps_units": "60",
                "burn_slow": "15", "burn_duration": "6", "stun_duration": "0.75",
                "land_time": ".5", "impact_radius": "400",
            },
            "ward_sentry": {"lifetime": "420", "true_sight_range": "1050", "health": "200"},
        }
        for base_id, wants in _r232_attrs.items():
            obj = _r232_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第232轮应为 {want}")
        _r232_cds = {
            "sentry-ward": ("ward_sentry", 1, False),
            "manta-style": ("manta", 34, 125),
            "sange-and-yasha": ("sange_and_yasha", False, False),
            "mjollnir": ("mjollnir", 35, 50),
            "mask-of-madness": ("mask_of_madness", 16, 25),
            "helm-of-the-dominator": ("helm_of_the_dominator", 45, 50),
            "meteor-hammer": ("meteor_hammer", 24, 75),
            "eternal-shroud": ("eternal_shroud", False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r232_cds.items():
            obj = _r232_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if want_cd is False:
                if got_cd is not None and got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第232轮应为无冷却")
            elif got_cd is None or got_cd is False or str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第232轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not None and got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第232轮应为无耗蓝")
            elif got_mc is None or got_mc is False or str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第232轮应为 {want_mc}")
        _r232_forbidden = {
            "manta-style": ["受到 200% 伤害", "20% 物品效能", "幻象受到 200%"],
            "sange-and-yasha": ["4200 金", "移速加成 12%", "+12% 移速"],
            "mjollnir": ["最多 4 次", "4 次反弹"],
            "mask-of-madness": ["不沉默", "110 攻速", "8% 移速"],
            "meteor-hammer": ["2850", "130 伤害", "50/秒"],
            "eternal-shroud": ["当前可购买", "仍然可出"],
        }
        for iid, bads in _r232_forbidden.items():
            text = (_r232_items.get(iid, {}).get("purpose") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")
        _r232_eternal = _r232_items.get("eternal-shroud", {})
        if _r232_eternal.get("status") != "removed":
            err("items.json: eternal-shroud.status 应为 removed")
        if _r232_eternal.get("patch_removed") != "7.41":
            err("items.json: eternal-shroud.patch_removed 应为 7.41")
    # ---- 第233轮：8 件短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r233_items = {x.get("id"): x for x in items.get("items", [])}
        _r233_notes = {
            "orchid-malevolence": ["3275", "+12 智", "+35 攻速", "+20 攻", "+2.5 回蓝", "900", "5 秒", "30%", "CD18", "蓝125", "自然结束", "刷新", "HP Removal"],
            "sabatons-of-mordiggian": ["5950", "+45/55", "+40 攻", "+30 攻速", "+10 甲", "+5 回血", "45 血", "+30 力", "+5 甲", "20%", "10%", "40%", "不会致死", "隐身"],
            "force-staff": ["2200", "+10 智", "+175", "600", "0.5", "550", "850", "CD19", "蓝150", "不可驱散", "缠绕", "黑洞", "决斗", "地形", "100 半径", "引导"],
            "glimmer-cape": ["2150", "+20% 魔法抗性", "600", "0.5", "5 秒", "20 移速", "375", "CD15", "蓝125", "英雄", "幻象", "creep-hero", "引导", "驱散"],
            "eye-of-skadi": ["5900", "+32", "-20%", "-40%", "-25", "-50%", "3 秒", "20% 物品效能", "穿减益免疫", "建筑", "守卫"],
            "daedalus": ["5200", "+88", "30%", "225%", "37.5%", "最高倍率", "必中", "总伤害"],
            "crimson-guard": ["3725", "+250 生命", "+9 回血", "+5 甲", "60%", "75", "50", "7 秒", "1200", "70", "45", "2%", "39 秒", "可驱散", "creep-hero", "Buckler Aura", "2 甲"],
            "assault-cuirass": ["5125", "+10 甲", "+30 攻速", "+5 甲", "-5 甲", "1200", "0.5 秒", "+15 甲", "+60 攻速", "Buckler", "赤红甲", "减益免疫", "隐藏"],
        }
        for iid, needles in _r233_notes.items():
            obj = _r233_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第233轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第233轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 130:
                err(f"items.json: {iid}.purpose 仍不足 130 字")
        _r233_base = item_base.get("items", {}) if item_base else {}
        _r233_costs = {
            "orchid-malevolence": ("orchid", 3275),
            "sabatons-of-mordiggian": ("berserkers_sabatons", 5950),
            "force-staff": ("force_staff", 2200),
            "glimmer-cape": ("glimmer_cape", 2150),
            "eye-of-skadi": ("skadi", 5900),
            "daedalus": ("greater_crit", 5200),
            "crimson-guard": ("crimson_guard", 3725),
            "assault-cuirass": ("assault", 5125),
        }
        for app_id, (base_id, want) in _r233_costs.items():
            if _r233_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r233_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第233轮应为 {want}")
        _r233_attrs = {
            "orchid": {
                "bonus_intellect": "12", "bonus_damage": "20", "bonus_attack_speed": "35",
                "bonus_mana_regen": "2.5", "silence_damage_percent": "30", "silence_duration": "5",
            },
            "berserkers_sabatons": {
                "bonus_movement_speed_ranged": "45", "bonus_movement_speed_melee": "55",
                "bonus_damage": "40", "bonus_attack_speed": "30", "bonus_armor": "10",
                "bonus_health_regen": "5", "phase_movement_speed": "20",
                "phase_movement_speed_range": "10", "unholy_bonus_damage": "40",
                "unholy_bonus_strength": "30", "unholy_bonus_armor": "5",
                "unholy_bonus_slow_resistance": "40",
            },
            "force_staff": {
                "bonus_intellect": "10", "bonus_health": "175", "push_length": "600",
                "enemy_cast_range": "850", "push_time": "0.5",
            },
            "glimmer_cape": {
                "initial_fade_delay": "0.5", "secondary_fade_delay": "0.5",
                "active_movement_speed": "20", "duration": "5",
                "bonus_magical_armor": "20", "barrier_block": "375",
            },
            "skadi": {
                "bonus_all_stats": "32", "cold_slow_melee": "-20", "cold_attack_slow_melee": "-25",
                "cold_slow_ranged": "-40", "cold_attack_slow_ranged": "-25",
                "cold_duration": "3.0", "restoration_reduction": "50",
            },
            "greater_crit": {
                "bonus_damage": "88", "crit_chance": "30", "crit_multiplier": "225",
            },
            "crimson_guard": {
                "bonus_health": "250", "bonus_health_regen": "9", "bonus_armor": "5",
                "block_damage_melee": "75", "block_damage_ranged": "50", "block_chance": "60",
                "duration": "7", "bonus_aoe_radius": "1200", "block_damage_active": "70",
                "block_penalty_ranged": "25", "max_hp_pct": "2.0",
            },
            "assault": {
                "bonus_attack_speed": "30", "bonus_armor": "10", "aura_radius": "1200",
                "aura_attack_speed": "30", "aura_positive_armor": "5", "aura_negative_armor": "-5",
            },
        }
        for base_id, wants in _r233_attrs.items():
            obj = _r233_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第233轮应为 {want}")
        _r233_cds = {
            "orchid-malevolence": ("orchid", 18, 125),
            "sabatons-of-mordiggian": ("berserkers_sabatons", False, False),
            "force-staff": ("force_staff", 19, 150),
            "glimmer-cape": ("glimmer_cape", 15, 125),
            "eye-of-skadi": ("skadi", False, False),
            "daedalus": ("greater_crit", False, False),
            "crimson-guard": ("crimson_guard", 40, 75),
            "assault-cuirass": ("assault", False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r233_cds.items():
            obj = _r233_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if want_cd is False:
                if got_cd is not None and got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第233轮应为无冷却")
            elif got_cd is None or got_cd is False or str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第233轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not None and got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第233轮应为无耗蓝")
            elif got_mc is None or got_mc is False or str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第233轮应为 {want_mc}")
        _r233_cg = _r233_base.get("crimson_guard") or {}
        if not any(a.get("title") == "Buckler Aura" for a in (_r233_cg.get("abilities") or [])):
            err("item_base.json: crimson_guard 缺少 7.42 Buckler Aura")
        _r233_forbidden = {
            "orchid-malevolence": ["当作即时易伤", "沉默结束前结算", "可连续沉默两人", "与血棘不共享"],
            "sabatons-of-mordiggian": ["扣血会致死", "所有力量核心必出", "叠加鞋速"],
            "force-staff": ["沿你到目标的直线", "可以推缠绕", "推推解控"],
            "glimmer-cape": ["可对友方小兵", "可对建筑", "主动带驱散", "物理护盾"],
            "eye-of-skadi": ["35 全属性", "对建筑生效", "幻象完整效果", "25%/50%"],
            "daedalus": ["造成额外 +225%", "技能暴击", "暴击提供必中"],
            "crimson-guard": ["会影响 creep-hero", "不可驱散", "44 秒"],
            "assault-cuirass": ["赤红甲的 +甲会被强袭顶掉", "赤红甲被顶掉", "与赤红甲不叠"],
        }
        for iid, bads in _r233_forbidden.items():
            text = (_r233_items.get(iid, {}).get("purpose") or "") + " " + (_r233_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第234轮：8 件短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r234_items = {x.get("id"): x for x in items.get("items", [])}
        _r234_notes = {
            "boots-of-travel": ["2500", "+90", "40 秒", "3 秒", "非英雄", "建筑", "2000", "4500", "+110", "2 秒", "不叠加"],
            "mage-slayer": ["3100", "+18%", "+15", "+5.5", "+2.5", "3 秒", "40 物理", "-40%", "刷新", "20% 物品效能", "8 个百分点", "建筑", "守卫", "HP Removal"],
            "desolator": ["3500", "+55", "-6", "7 秒", "建筑", "刷新", "Stygian", "+2", "+1", "30", "20% 物品效能", "1.2"],
            "aether-lens": ["2100", "+200", "+300", "+2.5", "没有移速", "作用范围", "矢量", "全球", "速度不变"],
            "nullifier": ["4350", "+75", "+10", "900", "1800", "4 秒", "0.2 秒", "10%", "60%", "CD10", "无蓝", "不可驱散", "无敌", "莲花"],
            "aghanims-scepter": ["4200", "+10 全属性", "+175 生命", "+175 魔法", "5800", "1600", "消耗", "不占格", "Roshan"],
            "octarine-core": ["5100", "+450 生命", "+450 魔法", "+6 魔法恢复", "20%", "25%", "乘法", "固定减 CD", "技能与物品", "不含法术吸血"],
            "diffusal-blade": ["2500", "+15 敏", "+10 智", "40 法力", "1:1", "600", "4 秒", "100%", "0.8 秒", "蓝25/CD15", "没有驱散", "20% 物品效能", "8 蓝"],
        }
        for iid, needles in _r234_notes.items():
            obj = _r234_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第234轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第234轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 130:
                err(f"items.json: {iid}.purpose 仍不足 130 字")
        _r234_base = item_base.get("items", {}) if item_base else {}
        _r234_costs = {
            "boots-of-travel": ("travel_boots", 2500),
            "mage-slayer": ("mage_slayer", 3100),
            "desolator": ("desolator", 3500),
            "aether-lens": ("aether_lens", 2100),
            "nullifier": ("nullifier", 4350),
            "aghanims-scepter": ("ultimate_scepter", 4200),
            "octarine-core": ("octarine_core", 5100),
            "diffusal-blade": ("diffusal_blade", 2500),
        }
        for app_id, (base_id, want) in _r234_costs.items():
            if _r234_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r234_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第234轮应为 {want}")
        _r234_attrs = {
            "travel_boots": {"bonus_movement_speed": "90", "tp_cooldown": "40", "tp_channel_time": "3"},
            "travel_boots_2": {"bonus_movement_speed": "110", "tp_channel_time": "2"},
            "mage_slayer": {
                "bonus_magical_armor": "18", "bonus_damage": "15", "bonus_health_regen": "5.5",
                "bonus_mana_regen": "2.5", "duration": "3", "dps": "40", "spell_amp_debuff": "40",
            },
            "desolator": {
                "bonus_damage": "55", "corruption_armor": "-6", "corruption_duration": "7.0",
                "bonus_damage_per_kill": "2", "bonus_damage_per_assist": "1", "max_damage": "30",
            },
            "aether_lens": {"bonus_mana": "300", "bonus_mana_regen": "2.5", "cast_range_bonus": "200"},
            "nullifier": {
                "bonus_damage": "75", "bonus_armor": "10", "mute_duration": "4.0",
                "projectile_speed": "1800", "slow_pct": "10", "knockback_reduction": "60",
            },
            "ultimate_scepter": {"bonus_all_stats": "10", "bonus_health": "175", "bonus_mana": "175"},
            "octarine_core": {
                "bonus_health": "450", "bonus_mana": "450", "bonus_cooldown": "20", "bonus_mana_regen": "6",
            },
            "diffusal_blade": {
                "bonus_agility": "15", "bonus_intellect": "10", "feedback_mana_burn": "40",
                "purge_slow_duration": "4.0", "damage_per_burn": "1",
            },
        }
        for base_id, wants in _r234_attrs.items():
            obj = _r234_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第234轮应为 {want}")
        if "bonus_movement_speed" in {a.get("key") for a in (_r234_base.get("aether_lens") or {}).get("attrib", [])}:
            err("item_base.json: aether_lens 不应再带移速字段")
        if any(a.get("key") == "purge_root_duration" for a in (_r234_base.get("diffusal_blade") or {}).get("attrib", [])):
            err("item_base.json: diffusal_blade 仍保留旧版 purge_root_duration")
        if (_r234_base.get("ultimate_scepter_2") or {}).get("cost") != 5800:
            err("item_base.json: ultimate_scepter_2（Aghanim's Blessing）cost 应为 5800")
        _r234_cds = {
            "boots-of-travel": ("travel_boots", False, False),
            "mage-slayer": ("mage_slayer", False, False),
            "desolator": ("desolator", False, False),
            "aether-lens": ("aether_lens", False, False),
            "nullifier": ("nullifier", 10, False),
            "aghanims-scepter": ("ultimate_scepter", False, False),
            "octarine-core": ("octarine_core", False, False),
            "diffusal-blade": ("diffusal_blade", 15, 25),
        }
        for app_id, (base_id, want_cd, want_mc) in _r234_cds.items():
            obj = _r234_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if want_cd is False:
                if got_cd is not None and got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第234轮应为无冷却")
            elif got_cd is None or got_cd is False or str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第234轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not None and got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第234轮应为无耗蓝")
            elif got_mc is None or got_mc is False or str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第234轮应为 {want_mc}")
        _r234_ms_text = " ".join(a.get("description", "") for a in (_r234_base.get("mage_slayer") or {}).get("abilities", []))
        if "40 physical damage per second" not in _r234_ms_text or "40% less spell damage" not in _r234_ms_text:
            err("item_base.json: mage_slayer 能力描述未按 40 物理/秒与 -40% 技能伤害回填")
        _r234_n_text = " ".join(a.get("description", "") for a in (_r234_base.get("nullifier") or {}).get("abilities", []))
        if "0.2 seconds" not in _r234_n_text or "10%" not in _r234_n_text or "60%" not in _r234_n_text:
            err("item_base.json: nullifier 能力描述未写 0.2 秒持续驱散/10% 减速/60% 强位移削弱")
        _r234_forbidden = {
            "boots-of-travel": ["仍消耗卷轴", "1 级可传友方英雄", "2 级仍 3 秒引导"],
            "mage-slayer": ["35 物理", "是 40% 全伤害减免", "对建筑生效"],
            "desolator": ["幻象无法施加", "幻象不能继承", "对建筑无效"],
            "aether-lens": ["+50 移速", "+225 施法距离", "所有技能作用范围 +200"],
            "nullifier": ["可对无敌施放", "即时驱散一次就结束", "减速 60%", "可被强驱散"],
            "aghanims-scepter": ["祝福仍保留属性", "祝福仍占格", "神杖只加数值"],
            "octarine-core": ["自带法术吸血", "与其它 CDR 加算"],
            "diffusal-blade": ["主动净化", "对部分目标可定身", "定身 3 秒", "旧版 3850 还能买"],
        }
        for iid, bads in _r234_forbidden.items():
            text = (_r234_items.get(iid, {}).get("purpose") or "") + " " + (_r234_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")


    # ---- 第235轮：8 件短 purpose 装备与 item_base 当前口径 ----
    if items:
        _r235_items = {x.get("id"): x for x in items.get("items", [])}
        _r235_notes = {
            "refresher-orb": ["5000", "+14 回血", "+7 回蓝", "CD180", "蓝325", "全部技能", "充能", "不再刷新物品", "不再刷新 BKB", "固定 180", "主背包", "刷新碎片", "打断自身持续施法"],
            "echo-sabre": ["2700", "+20 攻击", "+15 力量", "+1.75", "仅近战", "CD 5 秒", "490 攻速", "100%", "0.8 秒", "第二击不减速", "攻击点", "未命中", "鱼叉"],
            "greater-horn-of-battle": ["0 金", "15:00", "每死必掉", "第 2 次死亡", "神杖碎片", "CD30", "30 秒", "Super Creeps", "Mega Creeps", "6 座", "全地图", "无蓝耗", "1 充能", "不叠加", "背包", "地面", "拾取"],
            "hurricane-pike": ["4550", "+15 智力", "+200 生命", "+20 敏捷", "+15 力量", "+130", "425", "0.2 秒", "5 秒", "5 次", "+100", "650", "600", "0.4 秒", "CD19", "蓝150", "仅远程", "近战", "Roshan", "动能", "不可驱散"],
            "rod-of-atos": ["2250", "+15 智力", "+275 生命", "1100", "1900", "2 秒", "真视", "CD18", "蓝100", "不穿减益免疫", "共享冷却", "刷新 2 秒", "不叠加", "林肯", "莲花"],
            "pavise": ["1250", "675→575", "1350→1250", "+3 护甲", "+175 魔法", "+175 生命", "1000 距离", "250 点物理伤害屏障", "7 秒", "CD16", "蓝60", "刷新", "同类型"],
            "blade-mail": ["2350", "+15 攻击", "+7 护甲", "5.5 秒", "85%", "10 + 攻击伤害的 15%", "10 + 攻击伤害 15%", "10 + 100% 攻击伤害", "CD25", "蓝25", "同类型", "多件刃甲不叠加", "HP removal", "不打断引导"],
            "ristuls-devotion": ["3800", "+8 护甲", "+1 魔法恢复", "1200", "+20% 吸血", "+18% 法术吸血", "+18% 伤害", "+1 回蓝", "+2 护甲", "12%", "3.6%", "0.5 秒", "Buckler", "主攻击", "幻象", "creep-hero"],
        }
        for iid, needles in _r235_notes.items():
            obj = _r235_items.get(iid)
            if not obj:
                err(f"items.json: 缺少第235轮核对装备 {iid}")
                continue
            text = (obj.get("purpose") or "") + " " + (obj.get("coach_note") or "")
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"items.json: {iid} 缺少第235轮精确口径 {miss}")
            if len((obj.get("purpose") or "")) < 130:
                err(f"items.json: {iid}.purpose 仍不足 130 字")
        _r235_base = item_base.get("items", {}) if item_base else {}
        _r235_costs = {
            "refresher-orb": ("refresher", 5000),
            "echo-sabre": ("echo_sabre", 2700),
            "hurricane-pike": ("hurricane_pike", 4550),
            "rod-of-atos": ("rod_of_atos", 2250),
            "pavise": ("pavise", 1250),
            "blade-mail": ("blade_mail", 2350),
            "ristuls-devotion": ("ristuls_devotion", 3800),
        }
        for app_id, (base_id, want) in _r235_costs.items():
            if _r235_items.get(app_id, {}).get("cost") != want:
                err(f"items.json: {app_id}.cost 应为 {want}")
            got = (_r235_base.get(base_id) or {}).get("cost")
            if got != want:
                err(f"item_base.json: {base_id}.cost={got!r}，第235轮应为 {want}")
        _r235_attrs = {
            "refresher": {"bonus_health_regen": "14", "bonus_mana_regen": "7.0", "cooldown_duration": "180", "charges_reset": "1", "item_cooldown_reset": "0", "main_inventory_only": "1"},
            "echo_sabre": {"bonus_damage": "20", "bonus_strength": "15", "bonus_mana_regen": "1.75", "attack_speed_bonus": "490", "slow_before_damage": "1", "ranged_can_use": "0"},
            "hurricane_pike": {"bonus_intellect": "15", "bonus_health": "200", "bonus_agility": "20", "bonus_strength": "15", "base_attack_range": "130", "cast_range_enemy": "425", "cast_range_ally": "650", "range_duration": "5", "max_attacks": "5", "bonus_attack_speed": "100", "push_time_enemy": "0.2", "push_time_ally": "0.4", "push_speed_enemy": "2125", "push_speed_ally": "1500"},
            "rod_of_atos": {"bonus_intellect": "15", "bonus_hp": "275", "duration": "2.0", "cast_range": "1100", "projectile_speed": "1900", "truesight": "1", "root_pierces_debuff_immunity": "0"},
            "pavise": {"bonus_armor": "3", "bonus_mana": "175", "bonus_health": "175", "duration": "7", "absorb_amount": "250", "cast_range": "1000", "barrier_type": "physical"},
            "blade_mail": {"bonus_damage": "15", "bonus_armor": "7", "duration": "5.5", "passive_reflection_constant": "10", "passive_reflection_pct": "15", "active_reflection_pct": "85"},
            "ristuls_devotion": {"armor": "8", "mana_regen": "1", "armor_aura": "2", "mana_regen_aura": "1", "lifesteal_aura": "20", "spell_lifesteal_aura": "18", "damage_aura": "18", "aura_radius": "1200", "lifesteal_creeps_tooltip": "12", "spell_lifesteal_creeps_tooltip": "3.6", "aura_linger": "0.5"},
        }
        for base_id, wants in _r235_attrs.items():
            obj = _r235_base.get(base_id) or {}
            attrs = {a.get("key"): str(a.get("value")) for a in (obj.get("attrib") or [])}
            for key, want in wants.items():
                if attrs.get(key) != want:
                    err(f"item_base.json: {base_id}.{key}={attrs.get(key)!r}，第235轮应为 {want}")
        if "push_time" in {a.get("key") for a in (_r235_base.get("hurricane_pike") or {}).get("attrib", [])}:
            err("item_base.json: hurricane_pike 仍保留错误的 push_time=0.5")
        _r235_cds = {
            "refresher-orb": ("refresher", 180, 325),
            "echo-sabre": ("echo_sabre", 5, False),
            "hurricane-pike": ("hurricane_pike", 19, 150),
            "rod-of-atos": ("rod_of_atos", 18, 100),
            "pavise": ("pavise", 16, 60),
            "blade-mail": ("blade_mail", 25, 25),
            "ristuls-devotion": ("ristuls_devotion", False, False),
        }
        for app_id, (base_id, want_cd, want_mc) in _r235_cds.items():
            obj = _r235_base.get(base_id) or {}
            got_cd = obj.get("cd") if obj.get("cd") is not None else False
            got_mc = obj.get("mc") if obj.get("mc") is not None else False
            if want_cd is False:
                if got_cd is not None and got_cd is not False:
                    err(f"item_base.json: {base_id}.cd={got_cd!r}，第235轮应为无冷却")
            elif got_cd is None or got_cd is False or str(got_cd) != str(want_cd):
                err(f"item_base.json: {base_id}.cd={got_cd!r}，第235轮应为 {want_cd}")
            if want_mc is False:
                if got_mc is not None and got_mc is not False:
                    err(f"item_base.json: {base_id}.mc={got_mc!r}，第235轮应为无耗蓝")
            elif got_mc is None or got_mc is False or str(got_mc) != str(want_mc):
                err(f"item_base.json: {base_id}.mc={got_mc!r}，第235轮应为 {want_mc}")
        _r235_texts = {
            "refresher": ["all abilities", "all charges", "does not reset item cooldowns", "main inventory", "channeling"],
            "echo_sabre": ["490 attack speed", "not an Instant Attack", "Ranged heroes cannot", "attack speed"],
            "hurricane_pike": ["0.2 seconds", "650 range", "0.4 seconds", "2125", "1500", "ranged caster"],
            "rod_of_atos": ["1100", "1900", "True Sight", "pierces debuff immunity"],
            "pavise": ["1000 range", "physical damage barrier", "250", "universal damage barriers"],
            "blade_mail": ["85%", "same damage type", "10 + 100%"],
            "ristuls_devotion": ["20% lifesteal", "3.6%", "0.5 seconds", "Buckler"],
        }
        for base_id, needles in _r235_texts.items():
            text = " ".join(a.get("description", "") for a in (_r235_base.get(base_id) or {}).get("abilities", []))
            miss = [n for n in needles if n.lower() not in text.lower()]
            if miss:
                err(f"item_base.json: {base_id} 能力描述缺少第235轮口径 {miss}")
        _r235_forbidden = {
            "refresher-orb": ["刷新全部物品", "CD 会随使用次数增长", "不打断持续施法"],
            "echo-sabre": ["远程也能触发", "第二击是瞬发攻击", "第二击也减速"],
            "greater-horn-of-battle": ["无冷却", "三路超级士兵", "保证拆塔"],
            "hurricane-pike": ["近战也有 5 次攻击 buff", "对敌推 600", "CD 15"],
            "rod-of-atos": ["定身穿减益免疫", "真视不穿减益免疫", "不共享冷却"],
            "pavise": ["魔法屏障", "叠成 500", "能对建筑施放"],
            "blade-mail": ["伤害免疫", "反弹物理以外的伤害会改类型", "反弹能被闪避"],
            "ristuls-devotion": ["+18% 护甲", "法术吸血对幻象完整生效", "与 Buckler 叠加"],
        }
        for iid, bads in _r235_forbidden.items():
            text = (_r235_items.get(iid, {}).get("purpose") or "") + " " + (_r235_items.get(iid, {}).get("coach_note") or "")
            for bad in bads:
                if bad in text:
                    err(f"items.json: {iid} 仍含旧/错口径「{bad}」")

    # ---- 第236轮：8 条最短 hero coach_note 精确回填 ----
    if heroes:
        _r236_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r236_notes = {
            "enchantress": ["575 射程", "5/10/15/20%", "110/160/210", "3.5 秒", "175/250/325/400", "4/8/12/16"],
            "death-prophet": ["500 射程/295 移速", "40 秒", "10/18/26", "65/68/71", "25%", "100/175/250/325", "3.5/4/4.5/5", "25/50/75/100", "30 级 +15% 移速"],
            "marci": ["250", "20~50%", "60/150/240/330", "450~750", "120/180/240/300", "700/925/1150", "1.5 秒"],
            "clinkz": ["35/40/45", "2/3/4", "120/160/200/240", "+200 射程", "175/250/325/400", "850", "3%", "20%"],
            "pangolier": ["575~800 冲刺", "25~100 物理", "60% 物品效能", "60~240 全伤害盾", "35~140", "10~12 秒", "80% 攻击伤害"],
            "primal-beast": ["1200 移速", "75~360 伤害", "15~60+35%", "10~40 攻击", "575 半径", "100~250+20~60", "300+100% 力量", "每 100 最大生命再 0.75%"],
            "lone-druid": ["1500", "310", "15/30/45/60", "20/40/60/80", "1.2/1.6/2/2.4", "500/1000/1500", "6 秒冷却"],
            "clockwerk": ["60/45/30", "1.2/1.4/1.6", "20/45/70/95", "5/6/7/8", "80/120/160/200", "6 秒", "18 秒"],
        }
        for hid, needles in _r236_notes.items():
            obj = _r236_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第236轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第236轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 250:
                err(f"heroes.json: {hid}.coach_note 仍不足 250 字")
        _r236_sw = {
            "enchantress": ("575 射程消耗", "低血低甲"),
            "death-prophet": ("40 秒大招推塔", "怕位移突脸"),
            "marci": ("位移+抓取", "怕减益免疫"),
            "clinkz": ("隐身带线", "怕真视"),
            "pangolier": ("地雷滚滚 群控", "依赖大招"),
            "primal-beast": ("捶 穿减益免疫", "怕无视减益免疫"),
            "lone-druid": ("熊拆塔", "熊死反噬 20%"),
            "clockwerk": ("发射钩爪 单点先手", "钩空无逃生"),
        }
        for hid, (sneed, wneed) in _r236_sw.items():
            obj = _r236_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r236_forbidden = {
            "enchantress": ["30/60/90/120 秒", "150/250/350/450"],
            "death-prophet": ["0.5% + 0.75%", "600 射程"],
            "marci": ["90/160/230/300"],
            "clinkz": ["30/25/20/15"],
            "pangolier": ["3 段", "35/65/95/125"],
            "primal-beast": ["Rock Throw 325"],
            "lone-druid": ["10/20/30/40 移速"],
            "clockwerk": ["75/80/85/90", "90 蓝"],
        }
        for hid, bads in _r236_forbidden.items():
            obj = _r236_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

        _r243_base_checks = [
            ("disruptor_thunder_strike", "slow_duration", "0.3",
             "风雷之击每跳减速/攻速应为 0.3 秒"),
            ("disruptor_thunder_strike", "slow_amount", "100%",
             "风雷之击减速/攻速幅度应为 100%"),
            ("abyssal_underlord_dark_portal", "warp_channel_duration", ["3.5", "3.25", "3"],
             "恶魔之扉引导应为 3.5/3.25/3 秒"),
        ]
        for key, field, want, why in _r243_base_checks:
            entry = ability_base.get("abilities", {}).get(key) if ability_base else None
            if not entry:
                err(f"ability_base.json: 缺少第243轮核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}")

        if "night_stalker_crippling_fear" not in ability_base.get("abilities", {}):
            err("ability_base.json: 缺少第244轮核对条目 night_stalker_crippling_fear")
        else:
            _cf = ability_base["abilities"]["night_stalker_crippling_fear"]
            if _field(_cf, "mana_cost") != "50":
                err("ability_base.json: night_stalker_crippling_fear.mana_cost 应为 50")
            if _attrib(_cf, "mana_pct_cost") is not None:
                err("ability_base.json: night_stalker_crippling_fear.mana_pct_cost 误导性 0% 应移除")

        _r244_base_checks = [
            ("puck_dream_coil", "coil_radius", "375", "梦境缠绕半径应为 375"),
            ("storm_spirit_ball_lightning", "ball_lightning_initial_mana_base", "25", "球状闪电启动基础蓝耗应为 25"),
            ("storm_spirit_ball_lightning", "ball_lightning_initial_mana_percentage", "7.5%", "球状闪电启动总蓝比例应为 7.5%"),
            ("storm_spirit_ball_lightning", "ball_lightning_travel_cost_base", "10", "球状闪电每 100 距离基础蓝耗应为 10"),
            ("tidehunter_ravage", "damage", ["275", "365", "455"], "毁灭伤害应为 275/365/455"),
            ("templar_assassin_psionic_trap", "trap_radius", "400", "灵能陷阱半径应为 400"),
            ("templar_assassin_psionic_trap", "trap_max_charge_duration", "3.5", "灵能陷阱满蓄力应为 3.5 秒"),
            ("templar_assassin_psionic_trap", "extra_damage", "400", "灵能投射额外伤害应为 400"),
        ]
        for key, field, want, why in _r244_base_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第244轮核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}")


        _r245_base_checks = [
            ("wisp_tether", "latch_distance", "700", "羁绊牵引距离应为 700"),
            ("wisp_tether", "slow_duration", "0.2", "羁绊触碰减速应为 0.2 秒"),
            ("leshrac_split_earth", "damage", ["115", "170", "225", "280"], "撕裂大地伤害应为 115/170/225/280"),
            ("sven_storm_bolt", "damage", ["80", "160", "240", "320"], "风暴之拳伤害应为 80/160/240/320"),
            ("dark_seer_vacuum", "pull_duration", ["0.3", "0.4", "0.5", "0.6"], "真空吸附时长应为 0.3/0.4/0.5/0.6"),
            ("dark_seer_surge", "speed_boost", "550", "奔腾移速加成应为 550"),
            ("dark_seer_wall_of_replica", "cooldown", ["80", "80", "80"], "复制之墙 CD 应为 80 秒"),
            ("shredder_reactive_armor", "stacks_per_hero_attack", "4", "活性护甲英雄攻击应为 4 层"),
            ("ogre_magi_unrefined_fireblast", "base_damage", "150", "未精通火焰爆轰基础伤害应为 150"),
            ("ogre_magi_unrefined_fireblast", "str_multiplier", "1.5", "未精通火焰爆轰力量系数应为 1.5"),
            ("ogre_magi_unrefined_fireblast", "scepter_mana", "35%", "未精通火焰爆轰应耗 35% 当前魔法"),
            ("keeper_of_the_light_chakra_magic", "self_bonus", "30%", "查克拉对自身应 +30%"),
            ("shredder_chakram", "break_distance", "2000", "锯齿飞轮断链距离应为 2000"),
            ("shredder_chakram", "slow_health_percentage", "5%", "锯齿飞轮每 5% 失血减速"),
            ("shredder_chakram", "pass_slow_duration", "0.5", "锯齿飞轮减速残留应为 0.5 秒"),
        ]
        for key, field, want, why in _r245_base_checks:
            entry = ability_base.get("abilities", {}).get(key)
            if not entry:
                err(f"ability_base.json: 缺少第245轮核对条目 {key}")
                continue
            got = _field(entry, field)
            if got != want:
                err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    # ---- 第237轮：10 条 43~44 字 hero coach_note 精确回填 ----
    if heroes:
        _r237_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r237_notes = {
            "ancient-apparition": ["675 射程", "285 移速", "725~800", "1.8~3 秒", "-14~-20%", "12/13/14%", "穿减益免疫"],
            "dragon-knight": ["150 近战", "310 移速", "80~320", "1.8~2.4 秒", "10~40 魔法", "+350 射程", "30~45%"],
            "riki": ["150 近战", "315 移速", "4.5~6 秒", "55~70%", "13~4 秒", "2 秒引导", "2~4 秒"],
            "batrider": ["400 射程", "310 移速", "最多 10 层", "22~13 秒", "15 秒飞行", "2.25~3.25 秒", "穿减益免疫"],
            "brewmaster": ["150 近战", "310 移速", "3.5~4.25 秒", "75~300", "140~120 秒", "1400~3800", "400~700 距离", "9 秒"],
            "lycan": ["150 近战", "305 移速", "持续 50 秒", "-60 攻速", "2000 范围", "+10~40%", "550 移速", "160~240%"],
            "spectre": ["150 近战", "295 移速", "80~200", "9~18%", "23.5 纯粹", "160~140 秒", "35~65%"],
            "undying": ["150 近战", "295 移速", "偷 4 力量", "每单位 14~50", "5~8 次", "2.8~4 秒", "-40% 伤害", "40~60% 力量"],
            "ursa": ["150 近战", "310 移速", "385 半径", "3~6 次", "+400 攻速", "12~36", "1.75% 当前生命", "80% 减伤"],
            "void-spirit": ["200 射程", "290 移速", "450 监视", "60~210", "40~100 物盾", "800~1000 距离", "40~80% 减速", "小技能不穿减益免疫"],
        }
        for hid, needles in _r237_notes.items():
            obj = _r237_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第237轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第237轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 250:
                err(f"heroes.json: {hid}.coach_note 仍不足 250 字")
        _r237_sw = {
            "ancient-apparition": ("675 射程消耗", "285 移速/低甲"),
            "dragon-knight": ("推塔/腐蚀", "大招 100 秒空窗"),
            "riki": ("烟幕沉默+落空", "怕真视/粉"),
            "batrider": ("单点拉人", "怕林肯/莲花"),
            "brewmaster": ("雷击/酒火连招", "浸酒结束 9 秒空窗"),
            "lycan": ("分带推塔", "怕 AOE 清狼"),
            "spectre": ("全图支援", "前期刷得慢"),
            "undying": ("墓碑阵地", "怕清墓碑"),
            "ursa": ("激怒 减伤", "怕缴械/减攻速"),
            "void-spirit": ("太虚之径穿减益免疫", "小技能不穿减益免疫"),
        }
        for hid, (sneed, wneed) in _r237_sw.items():
            obj = _r237_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r237_forbidden = {
            "ancient-apparition": ["650 射程", "10/11/12%"],
            "dragon-knight": ["40 秒变龙", "20% 移速"],
            "riki": ["固定 6 秒沉默", "40/50/60/70%"],
            "batrider": ["最多 20 层", "CD 3 秒"],
            "brewmaster": ["4/4.25/4.5/4.75"],
            "lycan": ["5 秒标记", "300 移速"],
            "spectre": ["20% 反伤", "8 秒全图"],
            "undying": ["10 次打掉", "50% 力量"],
            "ursa": ["6 秒 Enrage", "30% 状态抗性"],
            "void-spirit": ["120 蓝 Dissimilate", "25/50/75/100 盾"],
        }
        for hid, bads in _r237_forbidden.items():
            obj = _r237_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第238轮：10 条 44~46 字 hero coach_note 精确回填 ----
    if heroes:
        _r238_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r238_notes = {
            "winter-wyvern": ["450 射程", "285 移速", "7~10 秒", "+250~325", "4/6/8/10%", "27~36%", "1.5~4.5%", "上限 6 秒", "+1.5 秒", "穿减益免疫"],
            "chaos-knight": ["150 近战", "325 移速", "1.25~3.25 秒", "300~450", "4~7 甲", "33.33%", "350% 伤害", "混乱之箭/实相裂隙不穿减益免疫"],
            "chen": ["650 射程", "305 移速", "总甲 1.5", "60~240", "-12~-30%", "1~4 个", "延迟 6~3 秒", "200/300/400", "20/30/40"],
            "dark-willow": ["475 射程", "290 移速", "总甲 3", "1~2.5 秒", "1.5~2.4 秒", "+600 射程", "120~360", "2.8~3.2 秒", "小技能不穿减益免疫"],
            "earthshaker": ["150 近战", "315 移速", "6.5~8 秒", "1~1.6 秒", "100~280", "+100~400%", "65~140", "125/115/105", "真英雄两次", "均不穿减益免疫"],
            "natures-prophet": ["600 射程", "295 移速", "2.5~4 秒", "2~5 个", "425~500", "+5~20", "100/140/180", "最多 16 次", "不穿减益免疫"],
            "silencer": ["600 射程", "300 移速", "0 甲", "-16~-25%", "2~5 智力", "3~6 秒", "4.5/5.25/6", "穿减益免疫", "小技能不穿减益免疫"],
            "tiny": ["150 近战", "275 移速", "0 甲", "90~360", "5~8 次", "+30~60%", "-35%", "+10/20/30", "投掷对减益免疫仅可施放"],
            "weaver": ["425 射程", "275 移速", "12 只", "-1 甲", "550 移速", "+20~65", "70/55/40", "强驱散", "虫群/缩地不穿减益免疫"],
            "bloodseeker": ["150 近战", "290 移速", "+55~130", "1.2%", "100~265", "3~6 秒", "12~36%", "45/50/55%", "穿减益免疫", "血祭不穿减益免疫"],
        }
        for hid, needles in _r238_notes.items():
            obj = _r238_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第238轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第238轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r238_sw = {
            "winter-wyvern": ("极寒之拥物免治疗", "285 移速"),
            "chaos-knight": ("单点眩晕爆发", "幻象怕 AOE"),
            "chen": ("上帝之手全球治疗", "缺乏硬控"),
            "dark-willow": ("暗影之境无法选中", "连招依赖"),
            "earthshaker": ("回音击 团战爆发", "大招 125 秒空窗"),
            "natures-prophet": ("树人分推", "树人怕 AOE"),
            "silencer": ("全图沉默", "大招 120 秒/600 蓝"),
            "tiny": ("树抓推塔", "攻速 -35%"),
            "weaver": ("缩地机动/逃生", "怕真视/粉"),
            "bloodseeker": ("割裂 克制位移", "依赖残血"),
        }
        for hid, (sneed, wneed) in _r238_sw.items():
            obj = _r238_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r238_forbidden = {
            "winter-wyvern": ["保人辅助，寒冬拥抱", "短暂无敌"],
            "chaos-knight": ["肉核+幻象", "被动吸血"],
            "chen": ["召唤野怪"],
            "dark-willow": ["大招爆发+短暂无敌", "花环控制", "荆棘缠绕"],
            "earthshaker": ["团控辅助，沟壑封路", "但脆"],
            "natures-prophet": ["全图支援型", "带线分推与支援极强"],
            "silencer": ["全球大招", "法球增伤"],
            "tiny": ["大招越变越大", "投掷+山崩连招"],
            "weaver": ["时间倒流", "连击输出"],
            "bloodseeker": ["嗜血渴望感知", "血之祭祀"],
        }
        for hid, bads in _r238_forbidden.items():
            obj = _r238_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第239轮：10 条 46~47 字 hero coach_note 精确回填 ----
    if heroes:
        _r239_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r239_notes = {
            "drow-ranger": ["625 射程", "310 移速", "0 甲", "1.5 秒", "-15~-45%", "12~30", "55 蓝", "18~12 秒", "250 宽", "450", "3~6 秒", "70~115 蓝", "24~15 秒", "3 波×4 箭", "80~140%", "-35%", "50 蓝", "25 秒", "+200 射程", "25% 高打低", "30~40%", "60~90", "300 内", "1200 半径", "自身敏捷 +10%", "50%"],
            "grimstroke": ["600 射程", "290 移速", "总甲 3", "100~130 蓝", "11~5 秒", "110~260", "+20~80", "-50~-80%", "1.75 秒", "80~140 蓝", "30~18 秒", "5 秒", "10~40", "120~360", "120~150 蓝", "27~18 秒", "+20% 移速", "375 半径", "30~75", "1.6~2.8 秒", "150~250 蓝", "70~60 秒", "800 施法", "600", "6~8 秒", "200 蓝", "40 秒", "25 秒", "125%", "275%", "90% 魔抗", "减益免疫", "5%", "4 秒"],
            "jakiro": ["400 射程", "290 移速", "总甲 3.5", "135~180 蓝", "12~9 秒", "150→275", "20~80", "-25~-40%", "-25~-40 攻速", "5 秒", "100 蓝", "20~11 秒", "0.2 秒", "150 半径", "1.25~2 秒", "3~4.5 秒", "20 蓝", "13~4 秒", "300 半径", "12~48", "-30~-60 攻速", "75%", "-15~-30%", "8~32", "225/325/425", "90/80/70 秒", "500 宽", "10 秒", "100/140/180", "不穿减益免疫"],
            "outworld-destroyer": ["450 射程", "315 移速", "0 甲", "4.5~0 秒", "20%", "9~12%", "150 蓝", "18~12 秒", "1.75~4 秒", "90~360", "16~25%", "30~60 秒", "175 蓝", "36~27 秒", "10 秒", "150~300", "+80~320", "30%", "40%", "25%", "200/300/400", "140/130/120 秒", "500/525/550", "180/270/360", "0.35×", "不穿减益免疫"],
            "shadow-shaman": ["400 射程", "285 移速", "总甲 4.7", "90~135 蓝", "CD14~8", "3~9 目标", "125~320", "120~180 蓝", "CD24~12", "2~2.9 秒", "125~170 蓝", "CD15~12", "2.4~4.2 秒", "100~280", "200/350/550 蓝", "CD110", "10 根", "45 秒", "50/85/120", "25%", "140 蓝", "CD50", "225 半径", "275", "15 秒", "120 秒", "1 血", "3 秒", "不穿减益免疫"],
            "tinker": ["500 射程", "305 移速", "总甲 4.8", "95~125 蓝", "19~16 秒", "75~300", "100% 致盲", "3~4.5 秒", "100~160 蓝", "35~29 秒", "900 半径", "6 秒", "13~40", "24~18 秒", "3 座", "4.5 秒", "40~160", "20~80", "1.5 秒", "0.3 秒", "80 蓝", "15 秒", "150", "100% 减速", "-40%", "3 秒", "100~200 蓝", "5.5~4.5 秒", "2.75/2/1.25", "60%"],
            "viper": ["575 射程", "275 移速", "总甲 1.5", "20 蓝", "4~16", "-3~-12%", "-4~-10%", "6 层", "70 蓝", "14 秒", "400 半径", "6.5~8 秒", "15~45", "35~125", "-30~-60 攻速", "1200 半径", "10~25", "-9~-36", "+10~25%", "75 蓝", "25 秒", "500 半径", "0.24%", "0.06%", "1 级 0.30%", "30 级 2.04%", "100/150/200 蓝", "50/40/30 秒", "70/110/150", "-60~-80%", "-100~-180", "穿减益免疫"],
            "arc-warden": ["625 射程", "300 移速", "0 甲", "75 蓝", "16 秒", "6 秒", "15~60", "-20~-35%", "225 范围", "60~90 蓝", "20~17 秒", "300 半径", "4~7 秒", "+30~120 攻速", "100% 闪避", "80 蓝", "4 秒", "375", "16 秒", "100~310", "0.7~1 秒", "60/55/50 秒", "18/21/24 秒", "独立冷却", "35%", "+1.5 全属性"],
            "dazzle": ["575 射程", "305 移速", "0 甲", "125~140 蓝", "CD24~15", "2~8 目标", "16~52", "-13~-22%", "3.5~8 秒", "90~120 蓝", "CD30~18", "4~5.5 秒", "3~9%", "90 蓝", "CD10~7", "475", "4~7 目标", "185 半径", "85~145", "1 甲", "6.9 秒", "100/150/200 蓝", "CD70~50", "1.4~1.8 秒", "225~375"],
            "meepo": ["150 近战", "305 移速", "3 甲", "70~100 蓝", "CD 16~10", "220 半径", "2 秒", "80 蓝", "CD 12~6", "1.5 秒", "400 半径", "50/80/110/140", "7/10/13/16", "60%", "1~4 只", "技能独立冷却", "物品 CD 共享", "任一分身死亡全体死亡", "125 蓝", "CD 40", "4 秒", "50% 最大生命", "100~250", "200 半径", "-30~-60%", "1.5~3 秒"],
        }
        for hid, needles in _r239_notes.items():
            obj = _r239_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第239轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第239轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r239_sw = {
            "drow-ranger": ("625 射程", "0 甲/310 移速"),
            "grimstroke": ("缚魂单体共享", "大招 70 秒空窗"),
            "jakiro": ("冰火交加 减速", "大招 90 秒空窗"),
            "outworld-destroyer": ("星体禁锢 囚禁偷蓝", "大招 140 秒空窗"),
            "shadow-shaman": ("群蛇守卫 拆塔", "蛇棒怕物理清"),
            "tinker": ("再装填刷新", "再装填引导怕打断"),
            "viper": ("蝮蛇突袭破被动", "275 移速"),
            "arc-warden": ("风暴双雄 多线", "分身随时间劣化"),
            "dazzle": ("薄葬 免死", "输出有限"),
            "meepo": ("忽悠爆发", "任一分身死全死"),
        }
        for hid, (sneed, wneed) in _r239_sw.items():
            obj = _r239_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r239_forbidden = {
            "drow-ranger": ["沉默+减速风筝", "推塔快、后期输出高"],
            "grimstroke": ["墨涌连接", "克制多核阵容"],
            "jakiro": ["冰霜+火焰双系", "技能慢热"],
            "outworld-destroyer": ["星体囚禁控人", "克制力量/低智英雄"],
            "shadow-shaman": ["妖术变羊", "大招蛇棒拆塔"],
            "tinker": ["全图支援法核", "大招刷新技能无限释放"],
            "viper": ["毒系持续伤害型"],
            "arc-warden": ["大招创造完整分身", "磁能闪光爆发"],
            "dazzle": ["暗影波治疗", "薄葬保队友不死"],
            "meepo": ["操控多个米波分线刷钱", "网+掘地爆发"],
        }
        for hid, bads in _r239_forbidden.items():
            obj = _r239_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")


    # ---- 第240轮：10 条 47~48 字 hero coach_note 精确回填 ----
    if heroes:
        _r240_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r240_notes = {
            "mirana": ["630 射程", "285 移速", "-2 甲", "80~110 蓝", "CD12", "675 半径", "75/150/225/300", "80%", "90 蓝", "CD19~16", "3000 射程", "最远 5 秒", "180", "50 蓝", "650 距离", "25~100 攻速", "6~24%", "125 蓝", "CD120~100", "18 秒", "9~15%", "1.5~2.5 秒", "秒非远古小兵"],
            "spirit-breaker": ["170 近战", "295 移速", "1 甲", "3.3 力量成长", "80~110 蓝", "CD 22/19/16/13", "+275/325/375/425", "1.3/1.6/1.9/2.2 秒", "17%", "0.9/1.1/1.3/1.5 秒", "143/152/158/162", "24/28/32/36%", "125~175 蓝", "CD 75/55/35", "150/250/350", "100 蓝", "CD 30", "6 秒", "50% 魔抗", "穿地形", "40/50/60/70% 状态抗性"],
            "terrorblade": ["315 移速", "6 甲", "4.0 敏捷成长", "145~130 秒", "35~50 秒", "450~600", "+20~80", "1200 内幻象", "50~80 蓝", "CD 16 秒", "34 秒", "25~40%", "250%", "400 半径", "5 秒", "15~30%", "110~75~40", "35/30/25%", "20% 当前生命", "+90 攻速", "+60 移速", "30~75%", "+60% 伤害"],
            "troll-warlord": ["500 射程", "290 移速", "-1 甲", "攻击间隔降至 1.4", "每 30 额外攻速 +1 甲", "20% 缠绕", "0.8~2 秒", "-8~32%", "9 秒 CD", "60~120", "40% 减速", "450 半径", "75~210", "60% 落空", "10 层", "15~30 攻速", "150 蓝", "90~70 秒", "6.5 秒", "+140~200 攻速", "40~80% 吸血", "15~25% 状态抗性", "伤害不致死"],
            "visage": ["600 射程", "285 移速", "0 甲", "黄泉颤抖", "CD 17/15/13/11", "12/18/24/30%", "40/50/60/70 攻速", "110 蓝", "CD 4", "20 + 70×充能", "上限 3/4/5/6", "1800 半径", "4 层", "8/12/16/20%", "4~7 秒", "CD 120/110/100", "450/600/750 血", "25/50/75 攻", "430 移速", "375 半径", "0.8/1.0/1.2 秒", "20 秒飞行", "100 赏金"],
            "alchemist": ["150 近战", "290 移速", "0 甲", "40 秒连杀", "+2/+2 金", "+16", "×2", "120 蓝", "CD21", "350~500", "25~40 DPS", "-3~-6 甲", "0.25~3.2 秒", "150~360", "CD60/30 秒", "1.2/1.1/1.0", "+50~120 回血", "7~16 层", "2.5~4%", "普攻 2 层", "+50 攻速"],
            "bristleback": ["150 近战", "295 移速", "1 甲", "35 蓝", "CD 3 秒", "700 半径", "25~85", "每层 +30", "最高 500", "14 秒", "1.75 秒", "-1~4 甲", "6 层", "8~20%", "16~40%", "275~200", "8~12 层", "+12~20 攻", "2~3% 移速", "60 蓝", "CD 15 秒", "1 层刺针", "2 层鼻涕", "刺针穿减益免疫", "正面不减"],
            "elder-titan": ["150 近战", "305 移速", "0 甲", "80~110 蓝", "23~17 秒", "10 秒", "+17~80", "4~7%", "375 半径", "40~100%", "100 蓝", "475 半径", "2~4.4 秒", "100~250", "125~225 蓝", "100~90 秒", "2400 长", "34~50%", "40~50%", "一半魔法一半物理", "7% 额外移速", "双回音"],
            "enigma": ["500 射程", "280 移速", "1 甲", "300~500 蓝", "CD 180/170/160", "420 半径", "90/135/180", "穿减益免疫", "65~140 蓝", "CD 40/35/30/25", "600 半径", "9~12 秒", "5/10/15/20 + 4/6/8/10%", "70~100 蓝", "CD 45~30/40 秒", "6 次攻击", "100~130 蓝", "CD 20/18/16/14", "0.3/0.5/0.7/0.9 秒", "生命 180/200/220/240", "攻击 15/27/39/51", "魔抗 30/40/50/60%", "怕先手打断"],
            "lina": ["670 射程", "290 移速", "0 甲", "90~120 蓝", "CD11~8", "65~245", "100~130 蓝", "CD13~7", "250 半径", "0.5 秒延迟", "1.2~2.4 秒", "80~215", "360/525/690", "CD70~50", "7 层", "7~28 攻速", "1~2.5% 移速", "50 蓝", "CD25", "8 秒", "40% 魔抗", "30% 技能增强", "16 秒", "三招不穿减益免疫"],
        }
        for hid, needles in _r240_notes.items():
            obj = _r240_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第240轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第240轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r240_sw = {
            "mirana": ("630 射程", "-2 甲/285 移速"),
            "spirit-breaker": ("全图先手", "冲锋路线可预判"),
            "terrorblade": ("变身拆塔", "150 近战/怕 AOE"),
            "troll-warlord": ("近战 BAT 1.4", "战斗专注 CD 90 秒"),
            "visage": ("召唤佣兽推进", "佣兽 100 赏金"),
            "alchemist": ("刷钱极快", "化学狂暴 CD 60 秒"),
            "bristleback": ("刺针持续伤害", "怕绕后打脸"),
            "elder-titan": ("自然秩序减甲", "回音需 1.7 秒蓄力"),
            "enigma": ("黑洞顶级团控", "黑洞 160~180 秒 CD"),
            "lina": ("爆发高", "神灭斩 CD 70 秒"),
        }
        for hid, (sneed, wneed) in _r240_sw.items():
            obj = _r240_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r240_forbidden = {
            "mirana": ["月蚀群体隐身", "先手箭与团队潜行强"],
            "spirit-breaker": ["全图冲锋撞晕", "前期抓人节奏极强"],
            "terrorblade": ["高攻速幻象核心", "自带换血保命"],
            "troll-warlord": ["近/远程双形态切换", "战吼免控爆发"],
            "visage": ["召唤魔宠", "灵魂假设控制"],
            "alchemist": ["炼金术变身高回血", "后期六神装快"],
            "bristleback": ["极肉持续伤害型", "正面顶人越打越疼"],
            "elder-titan": ["自然秩序减甲光环", "灵魂回复"],
            "enigma": ["团控大招型", "召唤小谜团清线推塔"],
            "lina": ["龙破斩+光击阵眩晕+大招单体爆发", "后期可转物理攻速"],
        }
        for hid, bads in _r240_forbidden.items():
            obj = _r240_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第241轮：10 条 48~49 字 hero coach_note 精确回填 ----
    if heroes:
        _r241_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r241_notes = {
            "luna": ["330 射程", "325 移速", "2 甲", "500 半径", "3~6 次", "50~35%", "75/150/225/300", "0.6 秒眩晕", "CD 9~6", "675 半径", "6/9/12 道", "单体最多 5 道", "2.4/4.2/6 秒", "CD 105", "每道不眩晕", "转夜 10 秒", "65~80 蓝", "CD 40~25", "5~8 秒", "200 碰撞半径", "28~40%", "8~20% 减伤", "1200 范围", "+225 夜视"],
            "nyx-assassin": ["310 移速", "1 甲", "100/160/220/280", "1.25~2 秒", "100~115 蓝", "CD 11~6.5", "20~35%", "12.5~20%", "40 蓝", "CD 20~8", "140%", "0.7~1.6 秒", "不破隐身", "180~300 蓝", "CD 80~60", "45~55 秒", "+16~20% 移速", "300/400/500", "4 秒 Break", "40% 减伤", "+400 施法", "25% CD", "350 半径", "0.35%", "+5 移速"],
            "phoenix": ["500 射程", "280 移速", "-1 甲", "15% 生命", "CD 40~25", "1100~1400", "20~80 DPS", "10~25% 减速", "20% 生命", "100 蓝", "CD 50~20", "200 半径", "-35~-140 攻速", "90~135 蓝", "CD 30", "5% 生命", "1.5~6% 最大生命", "0.4~1.6% 最大生命", "6 秒", "150~250 蓝", "CD 120", "1200 半径", "50/80/110", "6/8/10 次英雄攻击", "25%", "1.8~2.4 秒眩晕", "满血满蓝", "3.5% 已损生命", "400 半径"],
            "razor": ["475 射程", "280 移速", "0 甲", "125 蓝", "CD 13~10", "700 半径", "35~50", "80~185", "5~40% 减速", "45~60 蓝", "CD 44~20", "10 秒", "6/12/18/24", "12~18 秒", "20% 被攻击触发", "3 目标", "65~170", "25~40% 减速", "100~200 蓝", "CD 80~60", "500 半径", "30 秒", "0.7~0.5 秒", "60/75/90", "-1 甲", "1~30% 移速"],
            "sand-king": ["290 移速", "1 甲", "100~130 蓝", "CD 14~11", "1.2~1.8 秒", "975/1050/1125/1200", "0.8 秒", "70% 尾螫", "85 蓝", "CD 40~22", "475~700", "30/50/70/90", "隐身", "35~50 蓝", "CD 15~6", "230~290", "50~140", "10~16% 减速", "120~180", "40% 伤害", "150~300 蓝", "CD 120~100", "2 秒施法", "12/16/20 波", "60/70/80", "450 + 13/波", "-30~-50%", "6 秒"],
            "abaddon": ["325 移速", "-1 甲", "50~65 蓝", "CD 8~5", "95/170/245/320", "40% 生命", "60%", "0.7~1 秒", "110~140 蓝", "CD 13/11/9/7", "12 秒", "120/150/180/210", "强驱散", "675 半径", "3 秒", "10~25%", "+15~30 攻速", "12~36 DPS", "1.5 倍", "CD 85/75/65", "4~6 秒", "400", "满血 10%", "空血最高 35%"],
            "centaur-warrunner": ["295 移速", "-2 甲", "4.3 力量成长", "100~130 蓝", "CD18~12", "0.5 秒", "325 半径", "70~280", "1.6~2.2 秒", "0 蓝", "CD3.5", "120~330", "60~135% 力量", "不会致死", "15~45", "14~35% 力量", "对塔减半", "150/200/250 蓝", "CD100~90", "3.5~4.5 秒", "105 半径", "2~2.5 倍力量", "40% 力量", "不与鞋类叠加", "6 秒", "+200 近战射程"],
            "dawnbreaker": ["300 移速", "2 甲", "3.4 力量的", "110 蓝", "CD17~11", "1.1 秒", "300 半径", "20~65", "0.6~1.2 秒", "穿减益免疫", "100~130 蓝", "CD18~12", "700~1300", "50~140", "200 半径", "20~50 DPS", "24~36%", "2.5~4 秒", "每 3 次攻击", "125~200%", "650 友军", "35~50%", "-40%", "150~250 蓝", "CD110~90", "1.7 秒引导", "6 秒日光", "45/70/95", "30/50/70", "500 半径", "130/160/190", "1.2~1.6 秒", "0.8 秒", "不可取消"],
            "gyrocopter": ["365 射程", "315 移速", "1 甲", "75 蓝", "CD 7~5.5", "400 半径", "10 发", "8/14/20/26", "3 秒", "120 蓝", "CD 26~11", "3 次攻击", "90/180/270/360", "1.3~2.5 秒", "50~80 蓝", "CD 24", "1050 半径", "4~7 次", "12 秒", "50% 物品效能", "150~250 蓝", "CD 75~65~55", "425 半径", "200/350/500", "60% 减速", "4 秒", "500", "700 半径", "1.3 秒", "75% 物品效能"],
            "lifestealer": ["320 移速", "1 甲", "80~140 蓝", "CD 21~18", "3/4/5/6 秒", "80% 魔抗", "6/9/12/15% 移速", "弱驱散", "90 蓝", "CD 30~15", "7 秒", "50% 逐秒降到 10%", "20/30/40/50% 伤害生命", "1.45/2.05/2.65/3.25%", "击杀小兵 +1", "+10 最大生命", "100~150 蓝", "CD 80/65/50", "2/3/4% 最大生命", "600 半径", "150/275/400", "不能钻敌方英雄", "感染移速加成", "4 秒"],
        }
        for hid, needles in _r241_notes.items():
            obj = _r241_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第241轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第241轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r241_sw = {
            "luna": ("330 射程", "月蚀 CD 105 秒"),
            "nyx-assassin": ("尖刺外壳 140% 反弹", "310 移速/1 甲"),
            "phoenix": ("超新星满血满蓝刷新", "超新星 CD 120 秒"),
            "razor": ("静电连接每秒偷 6~24 攻", "风暴之眼 CD 80 秒"),
            "sand-king": ("尾螫内圈 +40%", "地震 2 秒前摇"),
            "abaddon": ("无光之盾 120~210 强驱散", "护盾吸收仅 120~210"),
            "centaur-warrunner": ("奔袭冲撞全队最大移速", "双刃剑自伤"),
            "dawnbreaker": ("天光现世全图支援", "天光现世引导不可取消"),
            "gyrocopter": ("召唤飞弹 3 波 200~500", "高射火炮 CD 24 秒"),
            "lifestealer": ("狂暴 80% 魔抗+减益免疫", "狂暴 CD 21~18 秒"),
        }
        for hid, (sneed, wneed) in _r241_sw.items():
            obj = _r241_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r241_names = {
            "nyx-assassin": "司夜刺客",
            "razor": "雷泽",
            "dawnbreaker": "破晓辰星",
            "gyrocopter": "矮人直升机",
        }
        for hid, want in _r241_names.items():
            obj = _r241_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r241_forbidden = {
            "luna": ["推塔+团战AOE核心", "月刃弹射打多目标", "大招月蚀爆发"],
            "nyx-assassin": ["隐身反刺游走型", "夜魔刺客", "大招隐身爆发"],
            "phoenix": ["治疗+团战型", "大招超新星重生+团控"],
            "razor": ["压制型", "静电连接偷攻击"],
            "sand-king": ["团控先手型", "大招地震团控AOE"],
            "abaddon": ["护盾治疗型", "大招借魂自动触发回血"],
            "centaur-warrunner": ["劣势路肉盾"],
            "dawnbreaker": ["治疗+全图支援型", "晨星锤AOE"],
            "gyrocopter": ["AOE团战核心", "大招毁灭打击"],
            "lifestealer": ["自带吸血", "狂暴魔免"],
        }
        for hid, bads in _r241_forbidden.items():
            obj = _r241_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第242轮：10 条 49 字 hero coach_note 精确回填 ----
    if heroes:
        _r242_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r242_notes = {
            "mars": ["310 移速", "0 甲", "250 射程", "3.7 力量成长", "90~120 蓝", "CD 14~11", "900~1200", "100/175/250/325", "1.3/1.6/1.9/2.2 秒眩晕", "神之谴戒", "160/200/240/280%", "+5/10/15/20", "克敌机先", "40/50/60/70%", "20/25/30/35%", "900 半径", "70%", "-18%", "+50 生命恢复", "150~250 蓝", "CD 105/95/85", "550 半径", "5.5 秒", "80/170/260"],
            "morphling": ["285 移速", "-1 甲", "350 射程", "33+4.2", "115 蓝", "CD 21/18/15/12", "50/70/90/110", "系数 0.5~1/1.5/2/2.5", "敏捷比力量高 50%", "力量比敏捷高 50%", "最高击退 350", "1.4~2.6 秒眩晕", "每秒 4/8/12/16 点", "每秒 10 蓝", "50 蓝", "CD 125/90/55", "24 秒", "25% 攻击距离", "15% 移速", "25% 施法距离", "25% 减速抗性"],
            "naga-siren": ["330 移速", "1 甲", "150 射程", "22+3.4", "75~120 蓝", "CD 40/35/30/25", "3 个幻象", "26 秒", "25/30/35/40%", "承伤 350%", "70~100 蓝", "CD 21/18/15/12", "2.75/3.5/4.25/5 秒", "海妖之歌中的敌人", "每 6 次攻击", "-3.5/-5/-6.5/-8", "30/40/50/60", "1200 半径", "5% 闪避", "150~350 蓝", "CD 160/130/100", "900/1150/1400", "7 秒", "1/2/3% 最大生命", "1600 半径", "200 速度", "5 秒"],
            "omniknight": ["310 移速", "2 甲", "150 射程", "22+3.1", "90~135 蓝", "CD 15/14/13/12", "90/160/230/300", "260 半径", "驱逐", "5 秒减益免疫", "+60% 魔法抗性", "+8/12/16/20", "40/35/30/25", "纯洁之锤", "+75 攻击距离", "30/50/70/90%", "减速 75%", "0.2 秒", "40% 在 4 秒内回血", "325 半径", "-11% 移速", "守护天使", "125~225 蓝", "CD 100/90/80", "700 半径", "4/4.75/5.5 秒"],
            "oracle": ["295 移速", "1 甲", "625 射程", "26+3.6", "80 蓝", "CD 18/14/10/6", "2.5 秒", "100/160/220/280", "0.75~2.75 秒缠绕", "350 半径弱驱散", "70 蓝", "CD 14/12/10/8", "100% 魔法抗性", "3.5/4/4.5/5 秒", "60~75 蓝", "CD 2.5", "90/180/270/360", "10 秒共回 150/250/350/450", "150 蓝", "CD 40", "650 半径", "30 伤害/治疗", "±15% 治疗增强", "125~225 蓝", "CD 110/85/60", "7/8.5/10 秒", "+100%", "强驱散"],
            "shadow-fiend": ["305 移速", "0 甲", "525 射程", "25+3.6", "75 蓝", "CD 9", "200/450/700", "85/150/215/280", "每魂 +2", "+20/40/60/80", "持续 6 秒", "60~75 蓝", "CD 21", "8 秒", "+35/50/65/80 攻速", "+4/6/8/10% 移速", "每 0.5 秒", "600 半径", "4/6/8/10", "1200 半径", "-2.5/-4/-5.5/-7", "-4/6/8/10% 魔抗", "穿减益免疫", "150~200 蓝", "CD 120/110/100", "1000 半径", "-20/25/30% 移速", "1.2/1.5/1.8 秒恐惧", "+0.1 秒", "1.67 秒施法前摇", "每魂 +1", "基础上限 20", "4 魂", "30%"],
            "slardar": ["300 移速", "2 甲", "150 射程", "21+3.4", "25 蓝", "CD 33/28/23/18", "10 秒", "+10/18/26/34% 移速", "前 2.5 秒", "100% 减速抗性", "100 蓝", "CD 8.5/8/7.5/7", "325 半径", "60/140/220/300", "0.8 秒眩晕", "-20/25/30/35% 移速", "-20/25/30/35 攻速", "3/4/5/6 秒", "7 秒水洼", "每 3 次攻击", "+35/90/145/200", "1 秒眩晕", "+18% 移速", "+1.75 生命恢复", "+1.8 甲", "+11.4% 攻击", "-8/-14/-20 甲", "18 秒真视", "7 秒水迹"],
            "snapfire": ["300 移速", "1 甲", "400 射程", "21+3.5", "85~100 蓝", "CD 17/14/11/8", "100/160/220/280", "锥形减速 1 秒", "450 内伤害 +25%", "减速 +50%", "105 蓝", "CD 17/16/15/14", "425 跳跃", "300 半径", "60/130/200/270", "1/1.4/1.8/2.2 秒眩晕", "60~75 蓝", "CD 21/18/15/12", "5 发", "20/35/50/65", "+35% 攻击", "-0.5 甲 5 秒", "+160/240/320/400 射程", "125~175 蓝", "CD 120/110/100", "5.5 秒", "8 发", "275 半径", "180/250/320", "3.5 秒", "60/80/100 DPS", "15/20/25% 减速", "120 蓝", "CD 40", "400 半径 1.2 秒眩晕"],
            "sniper": ["285 移速", "0 甲", "550 射程", "27+3.2", "75 蓝", "10 秒", "400/425/450/475", "30/45/60/75 DPS", "-10/15/20/25% 移速", "充能 35 秒", "40% 触发", "+20/50/80/110", "击退 50", "0.2/0.3/0.4/0.5 秒", "+160 射程", "50 蓝", "CD 22/20/18/16", "3 秒", "+75/150/225/300 射程", "+500/750/1000/1250 视野", "爆头 100%", "-65% 移速", "375 半径 200", "击退 475", "缴械", "50% 减速 3 秒", "175 蓝", "CD 20/15/10", "2 秒瞄准", "300/400/500", "+20/35/50% 物品威力", "基恩瞄准镜", "每 100 距离 +1.5%"],
            "vengeful-spirit": ["300 移速", "0 甲", "400 射程", "23+2.8", "90~105 蓝", "CD 14/13/12/11", "100/180/260/340", "1.2/1.4/1.6/1.8 秒眩晕", "50 蓝", "CD 16/14/12/10", "60/80/100/120", "-3/-4/-5/-6 甲", "-10/15/20/25% 攻击", "8 秒", "4 秒路径视野", "1200 半径", "+10/15/20/25% 基础攻击", "自身额外 +25%", "100~200 蓝", "CD 46/38/30", "交换敌我英雄位置", "150/300/450", "10 秒等量护盾", "恶有恶报", "+20% 伤害"],
        }
        for hid, needles in _r242_notes.items():
            obj = _r242_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第242轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第242轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r242_sw = {
            "mars": ("护身甲盾正面 40~70% 减伤", "热血竞技场 CD 105~85 秒"),
            "morphling": ("变体打击 0.5~2.6 秒眩晕", "变形 CD 125~55 秒"),
            "naga-siren": ("海妖之歌 900~1400 半径 7 秒", "海妖之歌 CD 160~100 秒"),
            "omniknight": ("守护天使 700 半径物理免疫", "守护天使 CD 100~80 秒"),
            "oracle": ("虚妄之诺 7~10 秒延迟结算", "虚妄之诺 CD 110~60 秒"),
            "shadow-fiend": ("魂之挽歌 1000 半径恐惧", "魂之挽歌 1.67 秒前摇"),
            "slardar": ("鱼人碎击 325 半径 0.8 秒眩晕", "守卫冲刺 CD 33~18 秒"),
            "snapfire": ("蜥蜴绝吻 8 发 180~320", "蜥蜴绝吻 CD 120~100 秒"),
            "sniper": ("暗杀 300~500+物品威力", "暗杀 2 秒瞄准"),
            "vengeful-spirit": ("移形换位 150~450+10 秒护盾", "移形换位 CD 46~30 秒"),
        }
        for hid, (sneed, wneed) in _r242_sw.items():
            obj = _r242_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r242_names = {
            "mars": "玛尔斯",
            "morphling": "变体精灵",
            "naga-siren": "娜迦海妖",
            "omniknight": "全能骑士",
            "oracle": "神谕者",
            "shadow-fiend": "影魔",
            "slardar": "斯拉达",
            "snapfire": "电炎绝手",
            "sniper": "狙击手",
            "vengeful-spirit": "复仇之魂",
        }
        for hid, want in _r242_names.items():
            obj = _r242_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r242_forbidden = {
            "mars": ["劣势路肉盾控制", "战神圣矛+战神之盾格挡", "克制物理远程"],
            "morphling": ["高操作核心", "力量/敏捷转换", "操作上限高"],
            "naga-siren": ["幻象带线核心", "经济压制力强"],
            "omniknight": ["净化治疗", "祝福护甲"],
            "oracle": ["命运赦免", "净化驱散"],
            "shadow-fiend": ["魂收集增伤", "前期补刀看手速"],
            "slardar": ["劣势路控制+减甲", "克制隐身与高甲英雄"],
            "snapfire": ["远程爆发型", "糖豆减速"],
            "sniper": ["超远程站桩中单", "拆塔与守高强"],
            "vengeful-spirit": ["换位先手/保人"],
        }
        for hid, bads in _r242_forbidden.items():
            obj = _r242_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第243轮：10 条 50~51 字 hero coach_note 精确回填 ----
    if heroes:
        _r243_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r243_notes = {
            "bane": ["305 移速", "0 甲", "425 射程", "23+2.5", "100~130 蓝", "CD 22/17/12/7", "-55/60/65/70% 攻击力", "-30% 施法距离", "12/18/24/30 纯粹伤害", "蚀脑", "90/160/230/300 纯粹治疗/伤害", "噩梦", "魔爪", "4.75/5.25/5.75 秒", "70/110/150 纯粹伤害", "5% 最大魔法", "妮塔莎脓血", "最多 6 层", "状态抗性 -4%"],
            "kunkka": ["315 移速", "2 甲", "150 射程", "24+3.6", "洪流", "1.6 秒延迟", "1.4 秒眩晕", "110/180/250/320", "-40% 移速", "潮汐使者", "650/775/900/1025", "150% 溅射", "X标记", "幽灵船", "2000 距离", "3.1 秒延迟", "1.2 秒眩晕", "350/450/550 伤害", "统帅朗姆酒", "65%", "7.75% 移速", "18% 伤害延迟", "50.5 秒", "潮汐波", "1800 距离", "750 半径", "180 伤害"],
            "queen-of-pain": ["290 移速", "0 甲", "550 射程", "25+3.7", "暗影突袭", "初始 50/80/110/140", "每 3 秒 25/50/75/100", "-25/35/45/55% 移速", "13 秒", "闪烁", "CD 12/10/8/6", "痛苦尖叫", "600 半径 90/175/260/345", "25% 会反噬自身", "魅魔", "纯粹伤害", "150 内最高 17%", "超声冲击波", "325/455/585 纯粹伤害", "350 击退", "最大半径 450"],
            "shadow-demon": ["290 移速", "0 甲", "500 射程", "22+3.6", "崩裂禁锢", "2.75 秒", "8/10/12/14 秒幻象", "20/30/40/50% 攻击", "+15/30/45/60 基础攻击", "承伤 300%", "散播", "16/24/32/40% 分摊", "675 半径", "暗影剧毒", "24/36/48/60", "最多 5 层", "1/2/4/8/16 倍", "邪恶净愈", "治疗 425", "邪恶净化", "300/425/550 伤害", "威胁", "1.9% 受伤加成"],
            "underlord": ["290 移速", "3 甲", "200 射程", "25+3.2", "火焰风暴", "425 半径 6 波", "30/55/80/105", "1.5/2/2.5/3% 最大生命灼烧", "怨念深渊", "400 半径持续 12 秒", "每 3.6 秒", "20/30/40/50", "1.5/1.6/1.7/1.8 秒缠绕", "衰退光环", "900 半径", "-8/16/24/32% 基础攻击", "30/35/40/45", "恶魔之扉", "两门至少 1500 距离", "引导 3.5/3.25/3 秒", "侵略大军", "8.5% 最大生命护盾", "9.5% 移速"],
            "warlock": ["300 移速", "1 甲", "600 射程", "25+3.1", "致命连接", "700 半径绑定最多 6 个敌人", "18 秒", "15/18/21/24% 伤害", "暗言术", "每秒 15/25/35/45 治疗/伤害", "250 半径", "剧变", "575~650 半径", "每秒 -11/14/17/20% 移速", "最大 -55/70/85/100%", "35/60/85/110", "混乱之祭", "CD 165", "600 半径 0.8 秒眩晕", "60 秒地狱火", "1500/2250/3000 生命", "100/150/200 攻击", "8/12/14 护甲", "60% 减速抗性", "邪术召唤", "15 秒小鬼", "爆炸 20"],
            "windranger": ["285 移速", "0 甲", "600 射程", "18/20/18+2.6/2.1/3.2", "束缚击", "1.75~3.25 秒", "未连到仅 0.6 秒", "强力击", "蓄力 1 秒", "3000 距离", "170~470", "22~40% 减速", "-15%", "风行", "+50% 移速", "100% 闪避物理攻击", "集中火力", "+350/425/500 攻速", "-18% 攻击", "75% 物品效力", "一路顺风", "2.5 秒 35% 移速", "最大 600"],
            "disruptor": ["300 移速", "0 甲", "625 射程", "21+2.9", "风雷之击", "4 次打击每 2 秒一次", "30/60/90/120", "100% 减速/攻速 0.3 秒", "恶念瞥视", "4 秒前位置", "20/25/30/35% 距离", "100/160/220/280", "秒杀幻象", "动能力场", "350 半径", "1 秒成型", "2.6/3.2/3.8/4.4 秒", "静态风暴", "550 半径 6 秒沉默", "200/275/350 DPS", "电磁排斥", "1.5×智力伤害", "击退 400", "CD 5 秒"],
            "earth-spirit": ["290 移速", "0 甲", "150 射程", "23+3.8", "巨石冲击", "残岩最远 2000", "110/180/250/320", "-40% 移速 1.75/2.5/3.25/4 秒", "巨石翻滚", "60/70/80/90+100% 力量伤害", "0.3/0.5/0.7/0.9 秒", "速度 1600", "地磁之握", "75/150/225/300 伤害", "沉默 2.3/2.7/3.1/3.5 秒", "拉队友 600 速度", "7 层充能（18 秒充能）", "每层 +3% 伤害", "+7.5%", "磁化", "350 半径 6 秒 40/80/120 DPS", "残岩爆炸 600 半径"],
            "ember-spirit": ["295 移速", "0 甲", "150 射程", "21+3.2", "炎阳索", "最多 2 个敌人", "1.25/1.75/2.25/2.75 秒", "每秒 100 伤害", "无影拳", "250/350/450/550 半径", "物品效力 80%", "40/80/120/160", "烈火罩", "吸收 70% 魔法伤害", "60/140/220/300", "500 半径每秒 20/30/40/50", "残焰", "持续 45 秒、最多 3 层充能（35 秒充能）", "450 半径 100/185/270", "献祭心"],
        }
        for hid, needles in _r243_notes.items():
            obj = _r243_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第243轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第243轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r243_sw = {
            "bane": ("蚀脑 90~300 纯粹治疗/伤害", "魔爪需持续施法，怕打断"),
            "kunkka": ("洪流 1.4 秒眩晕+320", "团战依赖幽灵船 CD 90~70 秒"),
            "queen-of-pain": ("闪烁 CD 12~6 秒", "痛苦尖叫对英雄伤害 25% 反噬自身"),
            "shadow-demon": ("崩裂禁锢 2.75 秒放逐+2 幻象", "邪恶净愈/邪恶净化 CD 40/70~60 秒"),
            "underlord": ("传送", "恶魔之扉需引导 3.5/3.25/3 秒"),
            "warlock": ("致命连接 15~24% 共享伤害", "剧变需持续引导"),
            "windranger": ("束缚击 1.75~3.25 秒", "集中火力 -18% 攻击/75% 物品效力"),
            "disruptor": ("恶念瞥视拉回 4 秒前位置", "动能力场 1 秒成型延迟"),
            "earth-spirit": ("残岩 7 层充能", "连招依赖残岩位置"),
            "ember-spirit": ("烈火罩 70% 魔法吸收", "炎阳索仅捆 2 个单位"),
        }
        for hid, (sneed, wneed) in _r243_sw.items():
            obj = _r243_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r243_names = {
            "bane": "祸乱之源",
            "kunkka": "昆卡",
            "queen-of-pain": "痛苦女王",
            "shadow-demon": "暗影恶魔",
            "underlord": "孽主",
            "warlock": "术士",
            "windranger": "风行者",
            "disruptor": "干扰者",
            "earth-spirit": "大地之灵",
            "ember-spirit": "灰烬之灵",
        }
        for hid, want in _r243_names.items():
            obj = _r243_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r243_forbidden = {
            "bane": ["噬脑", "噩梦睡眠"],
            "kunkka": ["X标记控制", "怕机动和沉默"],
            "queen-of-pain": ["暗影突袭+闪烁切入", "大招AOE"],
            "shadow-demon": ["干扰禁锢", "恶魔净化", "暗影毒爆发"],
            "underlord": ["火雨", "深渊门", "火雨AOE"],
            "warlock": ["致命链接", "混乱之祭群体眩晕+召唤地狱火"],
            "windranger": ["风步", "连射爆发"],
            "disruptor": ["雷霆一击", "静电场", "拉回敌人"],
            "earth-spirit": ["石像投掷", "踢/拉石头"],
            "ember-spirit": ["火盾", "锁链控制", "残影爆发"],
        }
        for hid, bads in _r243_forbidden.items():
            obj = _r243_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第244轮：10 条 51~52 字 hero coach_note 精确回填 ----
    if heroes:
        _r244_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r244_notes = {
            "night-stalker": ["295 移速", "2 甲", "150 射程", "23+3.0", "虚空", "CD 11/10/9/8", "80/160/240/320", "1.6/2.2/2.8/3.4", "伤残恐惧", "50 蓝", "25/30/35/40", "午夜盛宴", "12/16/20/24% 最大生命", "10/12/14/16% 最大魔法", "暗夜猎影", "+24% 移速/+38 攻速", "黑暗飞升", "125/175/225 蓝", "CD 140/135/130", "30 秒黑夜", "+50/100/150 攻击"],
            "puck": ["290 移速", "0 甲", "550 射程", "23+3.8", "幻象法球", "1950", "225 半径", "70/140/210/280", "3% 冲击伤害", "新月之痕", "2/2.5/3/3.5 秒", "相位转移", "1/1.75/2.5/3.25 秒", "顽皮克敌", "9%", "梦境缠绕", "375 半径", "5/5.5/6 秒", "175/250/325", "200/300/400"],
            "storm-spirit": ["285 移速", "1 甲", "480 射程", "24+3.7", "残影", "CD 3.5", "100/160/220/280", "电子涡流", "180/220/260/300", "1.1/1.4/1.7/2 秒", "超负荷", "-80% 移速/-90 攻速", "球状闪电", "25+7.5% 总蓝", "10+0.65%", "1400/1850/2300", "6/10/14 伤害", "通电", "+0.25 回蓝"],
            "zeus": ["305 移速", "1 甲", "365 射程", "23+3.3", "弧形闪电", "CD 1.6", "105/130/155/180", "雷击", "140/220/300/380", "0.35 秒眩晕", "600 真视 5 秒", "325 内", "神圣一跳", "375/450/525/600", "-80% 移速/-100 攻速", "雷云", "275 蓝", "每 2.5 秒", "雷神之怒", "275/425/575", "3.45% 当前生命", "霹雳之手", "50% 弧形闪电"],
            "crystal-maiden": ["280 移速", "0 甲", "600 射程", "20+3.3", "冰霜新星", "110/160/210/260", "-20/30/40/50% 移速", "冰封禁制", "1.5/2/2.5/3 秒", "4 倍", "奥术光环", "1200 内", "冰晶克隆", "425 半径冰封禁制", "冰川护体", "30% 耗蓝", "极寒领域", "110/100/90", "810 半径", "100 次冰爆", "130/190/250"],
            "huskar": ["290 移速", "0 甲", "400 射程", "22+3.4", "心炎", "75/100/125/150", "110/180/250/320", "击退 400", "1.5/2/2.5/3 秒", "沸血之矛", "2% 最大生命", "0.6% 最大生命", "9 秒", "狂战士之血", "170/220/270/320", "15/20/25/30% 魔抗", "血魔法", "牺牲", "32/38/44% 当前生命", "80% 魔抗"],
            "lich": ["290 移速", "-1 甲", "550 射程", "28+3.4", "寒霜爆发", "120/200/280/360", "-25% 移速", "冰霜魔盾", "45/50/55/60%", "阴邪凝视", "1.1/1.4/1.7/2 秒", "25% 当前魔法", "寒冰尖柱", "550 光环", "献身", "42% 小兵生命", "3 层充能/120 秒", "连环霜冻", "10 次弹跳", "250/375/500+20/跳", "-65% 移速/攻速"],
            "monkey-king": ["300 移速", "1 甲", "300 射程", "23+3.7", "擎天一击", "0.75/1/1.25/1.5 秒", "120/130/140/150%", "丛林之舞", "1000 距离", "乾坤之跃", "110/200/290/380", "30/40/50/60% 减速 4 秒", "落地眩晕 3 秒", "如意棒法", "+30/80/130/180 攻击", "20/40/60/80% 吸血", "七十二变", "24.5 秒 CD", "猴子猴孙", "5/9 个分身", "+15/20/25 护甲", "出神入化 1.5 秒无敌"],
            "templar-assassin": ["315 移速", "0 甲", "250 射程", "23+3.4", "折光", "3/4/5/6 层", "每层 30 护盾", "+15/30/45/60 攻击", "隐匿", "2/4/6/8 甲", "灵能之刃", "70/80/90/100%", "灵能投射", "400 伤害", "灵能陷阱", "400 半径", "5/8/11 个", "20~50%", "200/300/400 伤害", "心怀安宁", "+2.7 生命"],
            "tidehunter": ["300 移速", "0 甲", "150 射程", "25+3.7", "巨浪", "3/4/5/6 甲", "海妖外壳", "15/35/55/75", "600/550/500/450", "锚击", "+225", "重如铁锚", "350 链长", "毁灭", "1250 半径", "2/2.2/2.4 秒", "275/365/455", "利维坦的渔获", "+5 最大生命"],
        }
        for hid, needles in _r244_notes.items():
            obj = _r244_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第244轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第244轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 300:
                err(f"heroes.json: {hid}.coach_note 仍不足 300 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r244_sw = {
            "night-stalker": ("黑暗飞升 30 秒黑夜+飞行/顺畅视野", "大招 CD 130~140 秒"),
            "puck": ("梦境缠绕 5~6 秒束缚+1.5~2.5 秒破碎眩晕", "0 甲/身板极脆"),
            "storm-spirit": ("球状闪电全图切入，速度 1400~2300", "球状闪电按距离耗蓝，极度吃蓝"),
            "zeus": ("雷神之怒全图 275~575 伤害", "365 射程/1 甲，极脆"),
            "crystal-maiden": ("极寒领域 100 次冰爆/810 半径", "极寒领域需引导 10 秒，易被打断"),
            "huskar": ("牺牲 32~44% 当前生命伤害", "怕治疗封杀/减疗"),
            "lich": ("冰霜魔盾 45~60% 物理减伤", "阴邪凝视需引导"),
            "monkey-king": ("如意棒法 4 层 +180 攻击/80% 吸血", "上树被砍落地眩晕 3 秒"),
            "templar-assassin": ("折光 3~6 层/每层 30 护盾", "怕持续 AOE 破折光"),
            "tidehunter": ("毁灭 1250 半径/2~2.4 秒眩晕", "大招 CD 140~150 秒"),
        }
        for hid, (sneed, wneed) in _r244_sw.items():
            obj = _r244_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r244_names = {
            "night-stalker": "暗夜魔王",
            "puck": "帕克",
            "storm-spirit": "风暴之灵",
            "zeus": "宙斯",
            "crystal-maiden": "水晶室女",
            "huskar": "哈斯卡",
            "lich": "巫妖",
            "monkey-king": "齐天大圣",
            "templar-assassin": "圣堂刺客",
            "tidehunter": "潮汐猎人",
        }
        for hid, want in _r244_names.items():
            obj = _r244_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r244_forbidden = {
            "night-stalker": ["大招制造黑夜+飞行", "夜间抓人压制极强"],
            "puck": ["大招梦境缠绕团控", "风筝与开团能力顶级"],
            "storm-spirit": ["大招闪电冲刺全图切入", "靠蓝量续航爆发"],
            "zeus": ["雷电链远程poke", "大招全图收割"],
            "crystal-maiden": ["大招冰冻AOE", "经典硬辅"],
            "huskar": ["狂血低血加速", "大招牺牲越打越强"],
            "lich": ["冰霜护盾减伤", "大招连环霜冻弹射"],
            "monkey-king": ["棒击大地", "丛林之跃", "大招齐天大圣范围攻击"],
            "templar-assassin": ["陷阱视野控制"],
            "tidehunter": ["海妖外壳免控", "大招毁灭群体眩晕开团"],
        }
        for hid, bads in _r244_forbidden.items():
            obj = _r244_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第245轮：10 条 53~55 字 hero coach_note 精确回填 ----
    if heroes:
        _r245_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r245_notes = {
            "io": ["320 移速", "1 甲", "500 射程", "全才 19/14/21", "羁绊", "55/75/95/115%", "-15/30/45/60%", "幽魂 90~120 蓝", "30/50/70/90", "过载 40~100 蓝", "+35/60/85/110 攻速", "降临 175 蓝", "12 秒后返回", "衡势"],
            "leshrac": ["325 移速", "1 甲", "575 射程", "22+3.5", "撕裂大地", "115/170/225/280", "眩晕 1.7 秒", "恶魔敕令", "40 次纯粹爆炸", "闪电风暴", "5/7/9/11 跳", "75% 减速", "虚无主义", "4 秒缴械", "脉冲新星", "80/130/180", "20/40/60 蓝", "大肆污染"],
            "ogre-magi": ["295 移速", "4 甲", "150 射程", "26+4.0", "智力恒 0", "火焰爆轰", "100/150/200/250", "眩晕 1.2 秒", "引燃", "10/25/40/55", "嗜血术", "+35/50/65/80 攻速", "多重施法", "75% 双发", "15% 四发", "未精通的火焰爆轰", "35% 当前魔法", "烈火护盾", "85% 伤害"],
            "rubick": ["290 移速", "1 甲", "550 射程", "24+3.7", "隔空取物", "0.95/1.2/1.45/1.7 秒", "弱化能流", "85/165/245/325", "奥术至尊", "+50/100/150/200", "技能窃取", "180/240/300 秒", "奇心"],
            "sven": ["325 移速", "0 甲", "150 射程", "24+3.5", "风暴之拳", "80/160/240/320", "1/1.25/1.5/1.75 秒", "巨力挥舞", "60/70/80/90% 分裂", "战吼", "+5/8/11/14 甲", "神之力量", "+110/150/190%", "30% 减速抗性", "神之愤怒"],
            "dark-seer": ["295 移速", "2 甲", "150 射程", "23+2.7", "真空", "70/130/190/250", "离子外壳", "30/50/70/90", "奔腾", "+550 移速", "普通一拳", "60% 物品威力", "复制之墙", "CD 80", "70/80/90% 攻击幻象", "才思敏捷"],
            "timbersaw": ["280 移速", "0 甲", "150 射程", "23+3.6", "死亡旋风", "60/120/180/240", "活性护甲", "0.4/0.5/0.6/0.7 甲", "最多 10/20/30/40 层", "喷火装置", "-40% 移速", "锯齿飞轮", "70/140/210", "10/15/20 蓝", "暴露疗法"],
            "invoker": ["280 移速", "-1 甲", "600 射程", "22+4.0", "元素祈唤", "每球 -0.3 秒", "急速冷却", "强袭飓风", "1.2~2.8 秒", "电磁脉冲", "100~700 蓝", "60% 伤害", "灵动迅捷", "+10~106 攻速/攻击", "混沌陨石", "55~215", "阳炎冲击", "超震声波", "1.5~5.5 秒"],
            "keeper-of-the-light": ["310 移速", "0 甲", "600 射程", "24+3.3", "冲击波", "185/290/395/500", "致盲之光", "45% 落空", "查克拉", "105/170/235/300", "2.5/3.5/4.5/5.5 秒", "炎阳之缚", "灵光", "灵魂形态", "+100/150/200 施法距离", "治疗 60%", "光明速度"],
            "legion-commander": ["325 移速", "-1 甲", "150 射程", "25+2.8", "压倒性优势", "40/70/100/130", "+50/75/100/125 攻速", "强攻", "+13/16/19/22% 移速", "勇气之霎", "55/65/75/85%", "决斗", "4/4.5/5 秒", "+10/20/30 攻击", "迎难而战"],
        }
        for hid, needles in _r245_notes.items():
            obj = _r245_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第245轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第245轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 320:
                err(f"heroes.json: {hid}.coach_note 仍不足 320 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r245_names = {
            "io": "艾欧", "leshrac": "拉席克", "ogre-magi": "食人魔魔法师", "rubick": "拉比克",
            "sven": "斯温", "dark-seer": "黑暗贤者", "timbersaw": "伐木机", "invoker": "祈求者",
            "keeper-of-the-light": "光之守卫", "legion-commander": "军团指挥官",
        }
        for hid, want in _r245_names.items():
            obj = _r245_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r245_forbidden = {
            "io": ["连接增益辅助", "全图传送带人"],
            "leshrac": ["法系AOE推进中单"],
            "ogre-magi": ["肉辅", "脸好爆发高"],
            "rubick": ["高上限辅助"],
            "sven": ["高爆发肉核", "一锤子团战爆炸"],
            "dark-seer": ["团控+机动型", "输出有限、依赖队友配合"],
            "timbersaw": ["肉盾+克制高甲/肉核", "团战搅局强、回复快"],
            "invoker": ["高操作上限中单", "三球组合出十多个技能"],
            "keeper-of-the-light": ["回蓝清线辅助", "续航与防守强"],
            "legion-commander": ["单挑滚雪球型", "压制后越打越强"],
        }
        for hid, bads in _r245_forbidden.items():
            obj = _r245_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    # ---- 第246轮：10 条 55~57 字 hero coach_note 精确回填 ----
    if heroes:
        _r246_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r246_notes = {
            "lion": ["290 移速", "0 甲", "600 射程", "19+3.5", "裂地尖刺", "105~300", "1.3~2.2 秒", "妖术", "575~650", "法力吸取", "20/40/60/120", "死亡之指", "570/685/800", "永久 +20"],
            "necrophos": ["280 移速", "2 甲", "500 射程", "23+2.7", "死亡脉冲", "100/160/220/280", "70/90/110/130", "幽魂护罩", "虚无状态", "竭心光环", "0.8/1.3/1.8/2.3%", "45%", "死亡搜寻", "死神镰刀", "0.7/0.8/0.9", "1.5 秒"],
            "pudge": ["280 移速", "0 甲", "175 射程", "25+3.0", "肉钩", "150/220/290/360", "1600 速度", "100 宽", "腐烂", "30/60/90/120", "14/20/26/32%", "肉盾", "8/14/20/26", "腐肉堆积", "2 力量", "肢解", "0.3/0.5/0.7"],
            "tusk": ["310 移速", "1 甲", "150 射程", "23+3.9", "寒冰碎片", "75/150/225/300", "7 片", "雪球", "575~650", "+40/65/90/115", "摔角行家", "25/50/75/100", "酒友", "+30% 移速/+7 甲", "海象飞踢", "550 伤害", "海象神拳", "200/250/300%"],
            "witch-doctor": ["300 移速", "0 甲", "550 射程", "22+3.1", "麻痹药剂", "3/4/5/6", "0.8 秒", "巫毒疗法", "0.33 秒", "20/30/40/50", "巫蛊咒术", "18/22/26/30", "16/24/32/40", "死亡守卫", "60/90/120", "50% 额外命中"],
            "juggernaut": ["305 移速", "0 甲", "150 射程", "32+2.8", "剑刃风暴", "85/115/145/175", "+80% 魔法抗性", "治疗守卫", "2/3/4/5", "剑舞", "35% 概率", "剑心犹在", "12 层", "2.5% 敏捷", "无敌斩", "3/3.25/3.5 秒", "+25/30/35"],
            "magnus": ["305 移速", "1 甲", "200 射程", "24+3.1", "全才", "震荡波", "90/160/230/300", "75% 减速", "授予力量", "+16/24/32/40%", "巨角冲撞", "80/160/240/320", "长角抛物", "325 伤害", "0.75 秒眩晕", "两极反转", "2.5/3/3.5 秒"],
            "skywrath-mage": ["325 移速", "-2 甲", "625 射程", "25+4.1", "奥法鹰隼", "+1.5 倍智力", "震荡光弹", "120/180/240/300", "40% 减速", "上古封印", "-16/20/24/28%", "天裔之盾", "13.5 伤害护盾", "神秘之耀", "800/1125/1450", "500 半径"],
            "beastmaster": ["305 移速", "-1 甲", "150 射程", "24+2.9", "全才", "野性之斧", "45/85/125/165", "4/5/6/7% 易伤", "召唤刀背兽", "300~750 血", "召唤猛禽", "2 只", "600~750 视野", "野性之心", "1200 半径", "召唤远古雷肤兽", "2100 血", "原始咆哮", "3/3.5/4 秒眩晕"],
            "medusa": ["275 移速", "-1 甲", "600 射程", "22+3.6", "分裂箭", "50/60/70/80%", "秘术异蛇", "90/140/190/240", "3~6 跳", "罗网箭阵", "60/120/180/240", "0.2 秒一跳", "魔法盾", "98% 吸收", "石化凝视", "4.5~5.5 秒", "35/45/55% 物理伤害"],
        }
        for hid, needles in _r246_notes.items():
            obj = _r246_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第246轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第246轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 320:
                err(f"heroes.json: {hid}.coach_note 仍不足 320 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r246_names = {
            "lion": "莱恩", "necrophos": "瘟疫法师", "pudge": "帕吉", "tusk": "巨牙海民",
            "witch-doctor": "巫医", "juggernaut": "主宰", "magnus": "马格纳斯",
            "skywrath-mage": "天怒法师", "beastmaster": "兽王", "medusa": "美杜莎",
        }
        for hid, want in _r246_names.items():
            obj = _r246_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r246_forbidden = {
            "lion": ["穿刺", "变羊", "控制+单体爆发硬辅"],
            "necrophos": ["治疗型法核", "被动回血", "大招斩杀"],
            "pudge": ["钩子先手游走型", "腐肉堆积滚雪球", "屠夫"],
            "tusk": ["先手控制辅助", "后期乏力", "吃切入时机"],
            "witch-doctor": ["治疗+控制辅助", "治疗图腾", "大招需站桩"],
            "juggernaut": ["均衡型核心", "技能免疫", "后期靠普攻"],
            "magnus": ["团控+buff型", "反转极性", "大招反转聚敌"],
            "skywrath-mage": ["法系爆发辅助", "奥术闪电", "神秘闪光"],
            "beastmaster": ["召唤+光环型", "野性召唤物"],
            "medusa": ["站桩团战核心", "怕被针对法力"],
        }
        for hid, bads in _r246_forbidden.items():
            obj = _r246_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    _r246_base_checks = [
        ("lion_impale", "width", "140", "裂地尖刺宽度应为 140"),
        ("lion_impale", "length_buffer", "275", "裂地尖刺长度缓冲应为 275"),
        ("lion_impale", "speed", "2800", "裂地尖刺速度应为 2800"),
        ("lion_voodoo", "movespeed", "120", "妖术变形移速应为 120"),
        ("necrolyte_death_seeker", "projectile_multiplier", "175", "死亡搜寻投射倍率应为 175"),
        ("necrolyte_death_seeker", "ethereal_duration", "2.5", "死亡搜寻虚无时长应为 2.5 秒"),
        ("necrolyte_death_seeker", "magic_resistance_reduction", "25", "死亡搜寻魔抗削减应为 25"),
        ("pudge_meat_hook", "hook_speed", "1600", "肉钩速度应为 1600"),
        ("pudge_meat_hook", "hook_width", "100", "肉钩宽度应为 100"),
        ("pudge_meat_hook", "vision_radius", "500", "肉钩视野半径应为 500"),
        ("pudge_meat_hook", "vision_duration", "4", "肉钩视野持续应为 4 秒"),
        ("pudge_dismember", "ticks", "6", "肢解跳数应为 6"),
        ("pudge_dismember", "pull_units_per_second", "75", "肢解牵引速度应为 75"),
        ("pudge_dismember", "pull_distance_limit", "125", "肢解牵引上限应为 125"),
        ("pudge_dismember", "shard_cast_range", "300", "肢解魔晶施法距离应为 300"),
        ("pudge_innate_graft_flesh", "flesh_heap_strength_buff_amount", "2", "腐肉堆积力量应为 2"),
        ("pudge_innate_graft_flesh", "flesh_heap_range", "450", "腐肉堆积范围应为 450"),
        ("tusk_ice_shards", "shard_count", "7", "寒冰碎片应为 7 片"),
        ("tusk_ice_shards", "shard_speed", "1200", "寒冰碎片速度应为 1200"),
        ("tusk_snowball", "snowball_radius", "200", "雪球半径应为 200"),
        ("tusk_walrus_kick", "search_radius", "250", "海象飞踢搜索半径应为 250"),
        ("tusk_drinking_buddies", "min_distance", "250", "酒友最小距离应为 250"),
        ("tusk_drinking_buddies", "max_distance", "1300", "酒友最大距离应为 1300"),
        ("witch_doctor_paralyzing_cask", "bounce_range", "575", "麻痹药剂弹射距离应为 575"),
        ("witch_doctor_paralyzing_cask", "speed", "1200", "麻痹药剂速度应为 1200"),
        ("witch_doctor_death_ward", "bonus_accuracy", "50", "死亡守卫额外命中应为 50%"),
        ("juggernaut_blade_fury", "immunity_resist", "80", "剑刃风暴魔抗应为 80%"),
        ("juggernaut_bladeform", "stack_gain_time", "2", "剑心犹在叠层间隔应为 2 秒"),
        ("magnataur_shockwave", "shock_width", "200", "震荡波宽度应为 200"),
        ("magnataur_shockwave", "slow_duration", "2", "震荡波减速应为 2 秒"),
        ("magnataur_skewer", "skewer_radius", "145", "巨角冲撞半径应为 145"),
        ("skywrath_mage_arcane_bolt", "bolt_speed", "500", "奥法鹰隼速度应为 500"),
        ("skywrath_mage_arcane_bolt", "vision_duration", "3.34", "奥法鹰隼视野持续应为 3.34 秒"),
        ("skywrath_mage_concussive_shot", "speed", "800", "震荡光弹速度应为 800"),
        ("skywrath_mage_concussive_shot", "scepter_radius", "500", "震荡光弹神杖半径应为 500"),
        ("skywrath_mage_ancient_seal", "scepter_radius", "500", "上古封印神杖半径应为 500"),
        ("skywrath_mage_shield_of_the_scion", "stack_duration", "25", "天裔之盾层持续应为 25 秒"),
        ("skywrath_mage_shield_of_the_scion", "damage_barrier", "13.5", "天裔之盾伤害护盾应为 13.5"),
        ("skywrath_mage_mystic_flare", "scepter_radius", "500", "神秘之耀神杖半径应为 500"),
        ("beastmaster_wild_axes", "radius", "175", "野性之斧半径应为 175"),
        ("beastmaster_wild_axes", "spread", "450", "野性之斧展开应为 450"),
        ("beastmaster_summon_raptor", "hawk_count", "2", "召唤猛禽应为 2 只"),
        ("beastmaster_summon_thunderhide", "thunderhide_base_damage", "90", "雷肤兽伤害应为 90"),
        ("beastmaster_summon_thunderhide", "thunderhide_slam_duration", "2", "雷肤兽践踏减速应为 2 秒"),
        ("medusa_split_shot", "damage_modifier", ["-50", "-40", "-30", "-20"], "分裂箭伤害修正应为 -50/-40/-30/-20"),
        ("medusa_gorgon_grasp", "volley_count", "3", "罗网箭阵应为 3 组"),
        ("medusa_gorgon_grasp", "damage_interval", "0.2", "罗网箭阵持续伤害间隔应为 0.2 秒"),
        ("medusa_mana_shield", "absorption_pct", "98%", "魔法盾吸收应为 98%"),
        ("medusa_stone_gaze", "face_duration", "2", "石化凝视面向累计应为 2 秒"),
    ]
    for key, field, want, why in _r246_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第246轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    # ---- 第247轮：10 条 57~80 字 hero coach_note 精确回填 ----
    if heroes:
        _r247_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r247_notes = {
            'pugna': ['325 移速', '0 甲', '600 射程', '29+4.5', '幽冥爆轰', '95/170/245/320', '0.8 秒后生效', '对建筑 65%', '衰老', '45/50/55/60%', '幽冥守卫', '1400 半径', '生命汲取', '150/250/350', '湮灭专家', '+1.5%'],
            "faceless-void": ["300 移速", "0 甲", "150 近战", "时间漫游", "650/700/750/800", "回溯最近 2 秒", "时间膨胀", "9/10/11/12", "-30/40/50/60%", "时间锁定", "12/16/20/24%", "时间结界", "3.75/4.25/4.75 秒", "500 半径"],
            'doom': ['290 移速', '1 甲', '175 射程', '24+3.6', '吞噬', '35/70/105/140', '+15% 范围/+40% 法强', '焦土', '20/30/40/50', '阎刃', '18/34/50/66', '0.5/1.75/3/4.25%', '末日', '12/14/16 秒', '350 半径', '林肯/莲花'],
            'venomancer': ['280 移速', '0 甲', '450 射程', '19/25/19', '瘴气', '10/40/70/100', '15 秒', '35~50%', '毒蛇撕咬', '10/20/30/40', '0.5 秒/6 秒', '瘟疫守卫', '50% 毒刺', '恶性瘟疫', '2/3/4%', '700 半径', '魔抗-20%'],
            'techies': ['310 移速', '2 甲', '600 射程', '19/16/25', '感应地雷', '400/550/700', '1 秒激活', '边缘 50%', '12/16/20%', '粘性炸弹', '95/170/245/320', '活性电击', '60/110/160/210', '缴械 2.25~3 秒', '爆破起飞', '200/300/400/500', '同归于尽', '30% 最大魔法'],
            'phantom-lancer': ['285 移速', '0 甲', '225 射程', '26+3.2', '灵魂之矛', '100/160/220/280', '神行百变', '900 内', '幻影冲锋', '800 移速', '并列', '6/8/10', '幻象再生的幻象 4 秒', '魔晶可主动隐身 8 秒', '灵幻兵械', '15%'],
            'anti-mage': ['315 移速', '2 甲', '150 射程', '25+2.8', '法力损毁', '25/30/35/40', '65%', '法术反制', '14/21/28/35%', '法力虚空', '1:1', '神杖闪烁后 5 秒', '20% 最大蓝', '绝人之路', '60% 蓝', '12~24%'],
            'broodmother': ['285 移速', '-1 甲', '175 射程', '20+3.4', '织网', '1200 半径', '3/5/7/9', '孵化蜘蛛', '220/320/420', '4/5/6', '麻痹之咬', '30/40/50/60%', '极度饥渴', '40/60/80/100%', '蛛纱陷阱', '3 秒缠绕'],
            'bounty-hunter': ['325 移速', '5 甲', '150 射程', '21+2.6', '暗影步', '20~35 秒', '魔晶可对友军', '投掷飞镖', '100/170/240/310', '1200 内', '忍术', '15/22/29/36', '追踪术', '25 秒', '+6/10/14%', '30/40/50%'],
            'treant-protector': ['280 移速', '1 甲', '150 射程', '25+3.4', '自然卷握', '35/50/65/80', '藤蔓 175 间隔', '寄生种子', 'CD15~6', '2 次治疗脉冲', '活体护甲', '60/80/100/120', '低于 10 点', '疯狂生长', '3/4/5 秒', '800 半径'],
        }
        for hid, needles in _r247_notes.items():
            obj = _r247_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第247轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第247轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 320:
                err(f"heroes.json: {hid}.coach_note 仍不足 320 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r247_names = {
            'pugna': '帕格纳',
            'faceless-void': '虚空假面',
            'doom': '末日使者',
            'venomancer': '剧毒术士',
            'techies': '工程师',
            'phantom-lancer': '幻影长矛手',
            'anti-mage': '敌法师',
            'broodmother': '育母蜘蛛',
            'bounty-hunter': '赏金猎人',
            'treant-protector': '树精卫士',
        }
        for hid, want in _r247_names.items():
            obj = _r247_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r247_forbidden = {
            'pugna': ['幽冥爆轰拆塔、衰老让目标虚无并放大魔法'],
            'faceless-void': ['后期大核+团控，大招时间结界能定住敌方多人'],
            'doom': ['25 级天赋才封道具'],
            'venomancer': ['7.42 主伤害/减速不可驱散'],
            'techies': ['远程爆破、大招远程高爆发'],
            'phantom-lancer': ['Doppelwalk'],
            'anti-mage': ['BKB/晕锤是关键装备'],
            'broodmother': ['织网隐身'],
            'bounty-hunter': ['投掷手里剑'],
            'treant-protector': ['不是护甲、不叠加'],
        }
        for hid, bads in _r247_forbidden.items():
            obj = _r247_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")
        _r247_tags = {
            'faceless-void': ('回溯', '闪避'),
            'doom': ('禁疗', '沉默'),
            'broodmother': ('穿地形', '隐身'),
        }
        for hid, (good, bad) in _r247_tags.items():
            obj = _r247_heroes.get(hid) or {}
            tags_now = obj.get("tags") or []
            if good not in tags_now or bad in tags_now:
                err(f"heroes.json: {hid}.tags 应为含「{good}」且不含「{bad}」")

    _r247_base_checks = [
        ('pugna_nether_blast', 'structure_damage_mod', '65%', '幽冥爆轰对建筑伤害'),
        ('pugna_life_drain', 'tick_rate', '0.25', '生命汲取结算间隔'),
        ('pugna_life_drain', 'shard_damage_pct_from_ward', '75%', '生命汲取魔晶守卫折射'),
        ('faceless_void_time_walk', 'speed', '3000', '时间漫游速度'),
        ('faceless_void_time_walk', 'dodge_chance_pct', '100%', '时间漫游无敌闪避'),
        ('faceless_void_time_walk', 'radius', '325', '时间漫游神杖落点半径'),
        ('faceless_void_chronosphere', 'vision_radius', '475', '时间结界视野半径'),
        ('doom_bringer_devour', 'can_target_ancient', '1', '吞噬魔晶可吞远古'),
        ('doom_bringer_devour', 'bonus_aoe_pct', '15%', '吞噬魔晶技能范围'),
        ('doom_bringer_devour', 'bonus_spell_amp_pct', '40%', '吞噬魔晶技能增强'),
        ('doom_bringer_doom', 'does_break', '1', '末日神杖破坏'),
        ('doom_bringer_doom', 'scepter_aura_radius', '350', '末日神杖扩散半径'),
        ('venomancer_venomous_gale', 'tick_interval', '3', '瘴气持续伤害间隔'),
        ('venomancer_venomous_gale', 'radius', '125', '瘴气弹道半径'),
        ('venomancer_snakebite', 'damage_interval', '0.5', '毒蛇撕咬持续伤害间隔'),
        ('venomancer_plague_ward', 'poison_sting_potency', '50%', '瘟疫守卫毒刺效能'),
        ('venomancer_noxious_plague', 'damage_tick_rate', '0.25', '恶性瘟疫结算间隔'),
        ('techies_sticky_bomb', 'acceleration', '2000', '粘性炸弹追踪加速度'),
        ('techies_sticky_bomb', 'max_chase_time', '4', '粘性炸弹最长追踪'),
        ('techies_land_mines', 'outer_damage', '50%', '感应地雷边缘伤害'),
        ('techies_land_mines', 'min_distance', '150', '感应地雷全额伤害半径'),
        ('techies_land_mines', 'placement_radius', '350', '感应地雷布雷间隔'),
        ('techies_land_mines', 'cast_range_scepter_bonus', '300', '感应地雷神杖施法距离'),
        ('phantom_lancer_spirit_lance', 'lance_speed', '1000', '灵魂之矛弹速'),
        ('phantom_lancer_spirit_lance', 'fake_lance_distance', '675', '灵魂之矛幻象模仿距离'),
        ('phantom_lancer_doppelwalk', 'illusion_2_damage_in_pct', '500%', '神行百变第二幻象承伤'),
        ('phantom_lancer_phantom_edge', 'bonus_speed', '800', '幻影冲锋移速'),
        ('phantom_lancer_juxtapose', 'illusion_duration', '7', '并列本体幻象持续'),
        ('phantom_lancer_juxtapose', 'illusion_from_illusion_duration', '4', '并列再生幻象持续'),
        ('antimage_mana_break', 'illusion_percentage', '25%', '法力损毁幻象继承'),
        ('antimage_mana_break', 'empowered_max_burn_pct', '20%', '法力损毁神杖额外燃烧'),
        ('antimage_mana_break', 'empowered_mana_break_debuff_duration', '6', '法力损毁神杖锁蓝持续'),
        ('broodmother_spin_web', 'radius', '1200', '织网半径'),
        ('broodmother_spawn_spiderlings', 'slow_duration', '4', '孵化蜘蛛减速持续'),
        ('broodmother_spawn_spiderlings', 'projectile_speed', '1200', '孵化蜘蛛弹速'),
        ('bounty_hunter_shuriken_toss', 'bounce_aoe', '1200', '投掷飞镖弹射范围'),
        ('bounty_hunter_shuriken_toss', 'scepter_cooldown', '6', '投掷飞镖神杖冷却'),
        ('bounty_hunter_shuriken_toss', 'passthrough_width', '175', '投掷飞镖穿透宽度'),
        ('bounty_hunter_wind_walk', 'ally_fade_time', '0.5', '暗影步魔晶友军渐隐'),
        ('bounty_hunter_track', 'bonus_gold_radius', '1200', '追踪术赏金半径'),
        ('bounty_hunter_track', 'gold_steal', ['30%', '40%', '50%'], '追踪术偷钱比例'),
        ('treant_leech_seed', 'flat_heal', ['15', '25', '35', '45'], '寄生种子固定治疗'),
        ('treant_leech_seed', 'max_heal_units', '5', '寄生种子治疗单位上限'),
        ('treant_leech_seed', 'healing_pulse_count', '2', '寄生种子治疗脉冲'),
        ('treant_living_armor', 'damage_block_threshold', '10', '活体护甲无视伤害阈值'),
        ('treant_natures_grasp', 'latch_range', '135', '自然卷握缠绕判定'),
        ('treant_natures_grasp', 'vine_spawn_interval', '175', '自然卷握藤蔓间隔'),
    ]
    for key, field, want, why in _r247_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第247轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    # ---- 第248轮：10 条 86~289 字 hero coach_note 精确回填 ----
    if heroes:
        _r248_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r248_notes = {
            'hoodwink': ['575 射程', '315 移速', '0 甲', '22+3.6', '爆栗出击', '45/90/135/180', '525 范围', '野地奇袭', '90/180/270/360', '密林奔走', '30~12 秒恢复', '一箭穿心', '550/875/1200', '猎手旋镖', '15% 技能增伤', '诱敌奇术'],
            'axe': ['150 近战', '315 移速', '0 甲', '25+2.7', '狂战士之吼', '315 半径', '2.1~3 秒', '12~15 护甲', '战斗饥渴', '12/16/20/24', '反击螺旋', '7/6/5/4', '100/120/140/160', '淘汰之刃', '275/375/475', '900 范围', '50% 护甲转力量'],
            'slark': ['150 近战', '300 移速', '0 甲', '21+1.5', '黑暗契约', '75/150/225/300', '突袭', '2.5~3.25 秒', '海浪短刀', '4~16', '暗影之舞', '4~4.5 秒', '不吃真视', '60~120', '能量转移', '300 内'],
            'wraith-king': ['150 近战', '310 移速', '0 甲', '22+2.8', '冥火爆击', '80/100/120/140', '1.2~1.8 秒', '白骨护卫', '3~6 能量', '160/200/240/280%', '吸血灵魂', '4.25 秒', '绝冥再生', '220/110/0', '3 秒后复活'],
            'phantom-assassin': ['150 近战', '310 移速', '1 甲', '22+3.4', '窒碍短匕', '25~70%', '幻影突袭', '75~150', '魅影无形', '20 秒', '飘忽不定', '20/30/40/50%', '恩赐解脱', '200/325/450%', '刀阵旋风'],
            'ringmaster': ['575 射程', '310 移速', '1 甲', '25+3', '驯兽术', '180~480', '逃生技', '50~80% 魔抗', '尖刀戏', '3~6% 最大生命/秒', '聚光灯', '45% 落空', '3 束', '奇观轮', '275/425/575'],
            'kez': ['225/双钗 150 射程', '310 移速', '1 甲', '27+3.5', '流派变换', '回音重斩', '制敌爪钩', '影武长刀', '猛禽之舞', '翔影之钗', '利爪飞掷', '天隼冲击', '渡鸦之纱'],
            'riki': ['150 近战', '315 移速', '0 甲', '26+2.4', '烟幕', '4.5~6 秒', '55~70% 落空', '闪烁突袭', '25~55', '绝杀秘技', '25/50/75/100', '背刺', '0.55 倍'],
            'enchantress': ['575 射程', '320 移速', '1 甲', '22+4', '推进', '5/10/15/20%', '1750', '魅惑', '30~60%', '175~400 生命', '自然之助', '4/8/12/16 治疗', '不可侵犯', '110/160/210', '密友'],
            'spectre': ['150 近战', '295 移速', '0 甲', '29+2.3', '幽鬼之刃', '80/120/160/200', '12 秒影径', '14~20% 移速', '折射', '9/12/15/18%', '荒芜', '23.5 纯粹', '鬼影重重', '35/50/65%', '200% 伤害', '恐惧 2 秒'],
        }
        for hid, needles in _r248_notes.items():
            obj = _r248_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第248轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第248轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 320:
                err(f"heroes.json: {hid}.coach_note 仍不足 320 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r248_names = {
            'hoodwink': '森海飞霞',
            'axe': '斧王',
            'slark': '斯拉克',
            'wraith-king': '冥魂大帝',
            'phantom-assassin': '幻影刺客',
            'ringmaster': '百戏大王',
            'kez': '凯',
            'riki': '力丸',
            'enchantress': '魅惑魔女',
            'spectre': '幽鬼',
        }
        for hid, want in _r248_names.items():
            obj = _r248_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r248_forbidden = {
            'hoodwink': ['橡果弹射', '荆棘眩晕', 'Scurry 是隐身'],
            'axe': ['反击螺旋 4 次', '淘汰之刃只造成伤害'],
            'slark': ['怕真视', '解控靠暗影之舞'],
            'wraith-king': ['25 级天赋才封道具', '绝冥再生不需要蓝'],
            'phantom-assassin': ['模糊提供闪避', 'Blur 提供闪避'],
            'ringmaster': ['魔术箱', '轮盘不穿 BKB'],
            'kez': ['双钗形态偏持续伤害'],
            'riki': ['Smoke Screen', '大招造成魔法伤害'],
            'enchantress': ['Impetus 是魔法伤害', '不可侵犯提供护甲'],
            'spectre': ['Haunt 幻象 40% 输出', '荒芜可被 BKB 免疫'],
        }
        for hid, bads in _r248_forbidden.items():
            obj = _r248_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    _r248_base_checks = [
        ('hoodwink_acorn_shot', 'bounce_range', '525', '爆栗出击弹射范围'),
        ('hoodwink_acorn_shot', 'projectile_speed', '2200', '爆栗出击弹速'),
        ('hoodwink_bushwhack', 'projectile_speed', '1200', '野地奇袭弹速'),
        ('hoodwink_scurry', 'AbilityCharges', '2', '密林奔走充能'),
        ('hoodwink_scurry', 'AbilityChargeRestoreTime', '30/24/18/12', '密林奔走充能恢复'),
        ('hoodwink_sharpshooter', 'arrow_range', '3000', '一箭穿心射程'),
        ('slark_dark_pact', 'self_damage_pct', '30%', '黑暗契约自伤'),
        ('skeleton_king_reincarnation', 'slow_radius', '600', '绝冥再生减速半径'),
        ('ringmaster_spotlight', 'spotlight_count', '3', '聚光灯束数'),
        ('ringmaster_wheel', 'trap_duration', '4', '奇观轮自动爆炸延时'),
        ('kez_raptor_dance', 'lifesteal_pct', '100%', '猛禽之舞吸血'),
        ('kez_raptor_dance', 'invuln_period', '0.2', '猛禽之舞无敌窗口'),
        ('kez_shodo_sai', 'parry_duration', '1.5', '翔影之钗招架时长'),
        ('kez_shodo_sai', 'parry_stun_duration', '0.4', '翔影之钗招架反晕'),
        ('riki_smoke_screen', 'armor_reduction', '5', '烟幕魔晶减甲'),
        ('riki_smoke_screen', 'block_targeting', '1', '烟幕魔晶禁选'),
        ('enchantress_impetus', 'distance_cap', '1750', '推进距离上限'),
        ('enchantress_impetus', 'illusion_damage_multiplier', '2', '推进对幻象倍率'),
        ('enchantress_untouchable', 'slow_duration', '4', '不可侵犯减速时长'),
        ('spectre_haunt', 'fear_duration', '2', '鬼影重重神杖恐惧时长'),
        ('spectre_haunt', 'fear_aoe', '400', '鬼影重重神杖恐惧半径'),
        ('spectre_haunt', 'fear_movespeed_slow', '50%', '鬼影重重神杖恐惧减速'),
    ]
    for key, field, want, why in _r248_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第248轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    # ---- 第249轮：10 条 289~309 字 hero coach_note 精确回填 ----
    if heroes:
        _r249_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r249_notes = {
            'largo': ['150 近战', '290 移速', '2 护甲', '动人之舐', '85/170/255/340', '235~325', '蛙力千钧', '36/48/60/72', '4~7 次', '12~30% 减速', '灵呱一闪', '25~40%', '两栖狂想曲', '4/5/6 层', '治疗 30/55/80'],
            'elder-titan': ['上古巨神', '灵体游魂', '275 半径', '+17~80', '自然秩序', '回音重踏', '2~4.4 秒', '裂地沟壑', '2.7 秒后', '一半魔法一半物理'],
            'lina': ['1075 距离', '腾焰斗篷', '慢热', '64% 原伤害的灼烧', '0.25 延迟'],
            'death-prophet': ['驱使恶灵', '地穴虫群', '半径由 110 扩至 300', '沉默魔法', '吸魂巫术', '巫术精研', '62~74'],
            'ursa': ['80/140/200/260', '20 秒', '25% 减速抗性', '暴烈之爪'],
            'troll-warlord': ['950 距离', '2.5~4 秒', '移速/攻速', '热血战魂'],
            'bristleback': ['粘稠鼻液', '基础减速 12%', '3~12%', 'A 杖主动转身', '毛团', '1200 弹速'],
            'alchemist': ['0.25~3.2 秒', '250 半径', '0.35 变身', '+30 移速', 'A杖熔铸给队友', '+20 攻击'],
            'terrorblade': ['倒影 CD 23~14 秒', '攻速 15~30', '狂魔', '怵潮', '1600 半径', '延长变身 15 秒'],
            'queen-of-pain': ['施法距离 450~600', '距离 1075~1300', '1.4 秒', '长度 900'],
        }
        for hid, needles in _r249_notes.items():
            obj = _r249_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第249轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第249轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 330:
                err(f"heroes.json: {hid}.coach_note 仍不足 330 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r249_names = {
            'largo': '朗戈',
            'elder-titan': '上古巨神',
            'lina': '莉娜',
            'death-prophet': '死亡先知',
            'ursa': '熊战士',
            'troll-warlord': '巨魔战将',
            'bristleback': '钢背兽',
            'alchemist': '炼金术士',
            'terrorblade': '恐怖利刃',
            'queen-of-pain': '痛苦女王',
        }
        for hid, want in _r249_names.items():
            obj = _r249_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r249_forbidden = {
            'elder-titan': ['星灵', '3 秒后', '远古泰坦'],
            'lina': ['烈焰斗篷'],
            'death-prophet': ['Exorcism', 'Crypt Swarm', 'Silence', 'Spirit Siphon', 'Witchcraft'],
            'bristleback': ['毛球'],
            'terrorblade': ['Demon Zeal'],
        }
        for hid, bads in _r249_forbidden.items():
            obj = _r249_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    _r249_base_checks = [
        ('largo_frogstomp', 'stun_duration', '0.1', '蛙力千钧每跳眩晕'),
        ('largo_frogstomp', 'stomp_interval', '1', '蛙力千钧践踏间隔'),
        ('largo_frogstomp', 'delay', '0.5', '蛙力千钧落地延迟'),
        ('largo_croak_of_genius', 'max_distance', '2000', '灵呱一闪最大距离'),
        ('lina_dragon_slave', 'dragon_slave_distance', '1075', '龙破斩距离'),
        ('lina_slow_burn', 'burn_damage_pct', '64%', '慢热持续灼烧比例'),
        ('lina_slow_burn', 'burn_duration', '4', '慢热灼烧时长'),
        ('death_prophet_carrion_swarm', 'start_radius', '110', '地穴虫群起始半径'),
        ('ursa_earthshock', 'damage', ['80', '140', '200', '260'], '震撼大地伤害'),
        ('troll_warlord_switch_stance', 'base_attack_time', '1.4', '战斗姿态攻击间隔'),
        ('bristleback_bristleback', 'activation_num_quill_sprays', '5', '钢毛后背主动喷刺次数'),
        ('alchemist_unstable_concoction', 'min_stun', '0.25', '不稳定化合物最短眩晕'),
        ('terrorblade_terror_wave', 'scepter_speed', '1000', '怵潮神杖波速'),
        ('queenofpain_blink', 'min_blink_range', '200', '闪烁最小距离'),
        ('queenofpain_sonic_wave', 'distance', '900', '超声冲击波长度'),
    ]
    for key, field, want, why in _r249_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第249轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    # ---- 第250轮：10 条 382~449 字 hero coach_note 精确回填 ----
    if heroes:
        _r250_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r250_notes = {
            'omniknight': ['洗礼 90~135 蓝', '260 半径', '魔晶 3 秒后再触发 65%', '+60% 魔法抗性', '纯洁之锤', '+75 攻击距离', '神杖变全图', '治疗增强 50%'],
            'morphling': ['波浪形态 115 蓝', '1250 弹速', '属性变换每秒 4/8/12/16 点', '魔晶 50 蓝', '神杖每施放指向性技能', '2 个 50% 伤害回响', '最高击退 350'],
            'mirana': ['群星风暴 80~110 蓝', '最近目标吃 80%', '每飞 150 距离 +0.5 秒眩晕', '+14 伤害', '天界箭袋', '+5 伤害/20% 物品威力', '魔晶跳跃期间补 3 能量'],
            'meepo': ['地之束缚', '不穿减益免疫', '忽悠 80 蓝', '洗劫普攻偷 7/10/13/16', '地卜术', '技能独立冷却', '再削减 50/66/75/80%', '经验按 10 秒内米波数量惩罚 50~80%'],
            'lifestealer': ['狂暴 80~140 蓝', '3/4/5/6 秒减益免疫', '撕裂伤口', '50% 逐秒降到 10%', '盛宴普攻造成并回复目标最大生命 1.45/2.05/2.65/3.25%', '击杀小兵 +1', '神杖可钻敌方英雄 4 秒'],
            'visage': ['黄泉颤抖', '陵卫斗篷', '低于 40 不破层', '静如古墓', '召唤佣兽', '石像 375 半径 0.8/1.0/1.2 秒眩晕'],
            'spirit-breaker': ['暗影冲刺', '1.5 秒加速到 +275/325/375/425', '威吓', '神行太保', '位面空洞', '超出 900 断开', '幽冥一击'],
            'pugna': ['幽冥爆轰 100~145 蓝', '衰老', '+16/24/32/40% 魔法伤害', '幽冥守卫 75~150 蓝', '生命汲取 100~200 蓝', '魔晶可对守卫施放并折射 75%', '神杖给 2 点充能、20 秒恢复'],
            'enigma': ['憎恶', '2 秒一跳 3 段', '恶魔召唤', '生命 180/200/220/240', '午夜凋零', '事件视界', '神杖 1000 半径、+4%/秒最大生命'],
            'faceless-void': ['时间漫游', '神杖落地对 325 半径', '时间膨胀', '每个冷却技能再 +1', '时间锁定', '延迟 0.4 秒', '时间结界', '扭曲力场'],
        }
        for hid, needles in _r250_notes.items():
            obj = _r250_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第250轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第250轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 380:
                err(f"heroes.json: {hid}.coach_note 不足 380 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r250_names = {
            'omniknight': '全能骑士',
            'morphling': '变体精灵',
            'mirana': '米拉娜',
            'meepo': '米波',
            'lifestealer': '噬魂鬼',
            'visage': '维萨吉',
            'spirit-breaker': '裂魂人',
            'pugna': '帕格纳',
            'enigma': '谜团',
            'faceless-void': '虚空假面',
        }
        for hid, want in _r250_names.items():
            obj = _r250_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r250_forbidden = {
            'meepo': ['Earthbind', 'Poof', 'Ransack', 'Divided We Stand', 'Fling'],
            'visage': ['Grave Chill', '守墓人斗篷', 'Gravekeeper'],
            'spirit-breaker': ['Bulldoze', 'Planar Pocket'],
            'enigma': ['Malefice', 'Demonic Summoning', '小谜团'],
        }
        for hid, bads in _r250_forbidden.items():
            obj = _r250_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")
        if '减益免疫' not in (_r250_heroes.get('omniknight', {}).get('tags') or []):
            err("heroes.json: omniknight.tags 未把「免控」修正为「减益免疫」")
        if '减益免疫' not in (_r250_heroes.get('lifestealer', {}).get('tags') or []):
            err("heroes.json: lifestealer.tags 未把「魔免」修正为「减益免疫」")

    _r250_base_checks = [
        ('omniknight_purification', 'recast_delay', '3', '魔晶洗礼延迟'),
        ('omniknight_purification', 'recast_effectiveness_pct', '65%', '魔晶洗礼威力'),
        ('omniknight_hammer_of_purity', 'heal_pct', '40%', '纯洁之锤伤害回血'),
        ('morphling_waveform', 'damage', ['75', '150', '225', '300'], '波浪形态路径伤害'),
        ('morphling_waveform', 'speed', '1250', '波浪形态速度'),
        ('morphling_morph_agi', 'morph_rate', '4/8/12/16', '属性变换敏捷速率'),
        ('mirana_starfall', 'starfall_secondary_radius', '675', '群星风暴二次半径'),
        ('mirana_arrow', 'arrow_speed', '900', '月神之箭弹速'),
        ('meepo_poof', 'cast_duration', '1.5', '忽悠引导时长'),
        ('meepo_geomancy', 'tree_radius', '250', '地卜术树木半径'),
        ('life_stealer_rage', 'debuff_immunity', '1', '狂暴减益免疫'),
        ('visage_gravekeepers_cloak', 'radius', '900', '陵卫斗篷共享半径'),
        ('spirit_breaker_charge_of_darkness', 'bash_radius', '275', '暗影冲刺重击半径'),
        ('pugna_decrepify', 'duration', '3.5', '衰老持续时间'),
        ('pugna_oblivion_savant', 'scepter_charges', '2', '湮灭专家神杖充能'),
        ('enigma_black_hole', 'scepter_radius', '1000', '黑洞神杖半径'),
        ('faceless_void_distortion_field', 'attack_projectile_slow', '40%', '扭曲力场弹道减速'),
    ]
    for key, field, want, why in _r250_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第250轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    # ---- 第251轮：10 条 380~400 字 hero coach_note 精确回填 ----
    if heroes:
        _r251_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r251_notes = {
            "luna": ["额外弹射物品效能再降 40%", "月光间隔由 0.6 降至 0.3 秒"],
            "sven": ["起始宽 150、末端 270/300/330/360", "魔晶战吼额外 350 物理护盾"],
            "slardar": ["神杖水洼额外 +20 回血/+8 甲/+40% 状态抗性"],
            "gyrocopter": ["1500 最远", "加力燃烧器靠伤害叠移速"],
            "razor": ["搜索 700、内置 CD 2.5 秒", "连续施放可叠加"],
            "ancient-apparition": ["每秒 25/45/65/85", "极寒之触 30 蓝", "直接 200/300/400", "每秒 12/24/36"],
            "oracle": ["400 半径", "预言开局揭示强化符与肉山复活时间"],
            "troll-warlord": ["无冷却切近战", "换目标清零", "不会因伤害阵亡"],
            "lone-druid": ["熊灵伙伴 1500", "1100 不能攻击", "商店附近转移免冷却"],
            "ursa": ["0.25 秒前跳 250", "冷却降至 30/24/18 秒", "攻击落空也消耗次数"],
        }
        for hid, needles in _r251_notes.items():
            obj = _r251_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第251轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第251轮精确口径 {miss}")
            if len(obj.get("coach_note") or "") < 380:
                err(f"heroes.json: {hid}.coach_note 仍不足 380 字")
            if len(obj.get("coach_note") or "") > 450:
                err(f"heroes.json: {hid}.coach_note 超过 450 字")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r251_names = {
            "ancient-apparition": "远古冰魄",
            "lone-druid": "独行德鲁伊",
        }
        for hid, want in _r251_names.items():
            obj = _r251_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r251_forbidden = {
            "ancient-apparition": ["Cold Feet", "Ice Vortex", "Chilling Touch", "Ice Blast", "650 射程"],
            "lone-druid": ["Spirit Bear", "Spirit Link", "Entangle", "True Form", "Savage Roar"],
        }
        for hid, bads in _r251_forbidden.items():
            obj = _r251_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/英文技能口径「{bad}」")

    _r251_base_checks = [
        ("luna_lunar_blessing", "radius", "1200", "月之祝福范围应为 1200"),
        ("luna_eclipse", "beam_interval", "0.6", "月蚀普通月光间隔应为 0.6 秒"),
        ("luna_eclipse", "beam_interval_scepter", "0.3", "月蚀神杖月光间隔应为 0.3 秒"),
        ("sven_great_cleave", "cleave_starting_width", "150", "巨力挥舞起始宽应为 150"),
        ("sven_great_cleave", "cleave_ending_width", "270/300/330/360", "巨力挥舞末端宽应为 270/300/330/360"),
        ("sven_storm_bolt", "cast_range", "600", "风暴之拳施法距离应为 600"),
        ("slardar_sprint", "speed_burst_max_duration", "2.5", "守卫冲刺爆发时长应为 2.5 秒"),
        ("slardar_bash", "attack_count", "3", "深海重击应为每 3 次攻击触发"),
        ("slardar_amplify_damage", "cast_range", "900", "侵蚀雾霭施法距离应为 900"),
        ("gyrocopter_homing_missile", "max_distance", "1500", "追踪导弹最大距离应为 1500"),
        ("gyrocopter_homing_missile", "pre_flight_time", "2.5", "追踪导弹预飞时间应为 2.5 秒"),
        ("gyrocopter_homing_missile", "speed", "500", "追踪导弹初始速度应为 500"),
        ("gyrocopter_call_down", "total_strikes", "3", "召唤飞弹应为 3 波"),
        ("gyrocopter_call_down", "strike_separation", "500", "召唤飞弹落点间隔应为 500"),
        ("ancient_apparition_ice_blast", "radius_min", "300", "冰晶爆轰最小半径应为 300"),
        ("ancient_apparition_ice_blast", "radius_grow", "50", "冰晶爆轰半径增长应为 50"),
        ("ancient_apparition_ice_blast", "radius_max", "1000", "冰晶爆轰最大半径应为 1000"),
        ("ancient_apparition_ice_blast", "damage", "200/300/400", "冰晶爆轰直接伤害应为 200/300/400"),
        ("ancient_apparition_ice_blast", "speed", "1500", "冰晶爆轰冰球速度应为 1500"),
        ("oracle_fates_edict", "magic_damage_resistance_pct_tooltip", "100%", "命运敕令魔法抗性应为 100%"),
        ("oracle_false_promise", "radius", "400", "虚妄之诺作用半径应为 400"),
        ("oracle_fortunes_end", "cast_range", "850", "气运之末施法距离应为 850"),
        ("lone_druid_spirit_bear", "bear_attack_leash_range", "1100", "熊灵攻击束缚距离应为 1100"),
        ("lone_druid_spirit_bear", "backlash_damage", "20%", "熊灵死亡反噬应为 20%"),
        ("lone_druid_spirit_bear", "bear_magic_resistance", "25%", "熊灵基础魔抗应为 25%"),
        ("lone_druid_spirit_bear", "scepter_gained_cooldown", "6", "神杖转移冷却应为 6 秒"),
        ("lone_druid_entangle", "hits_required", "5", "缠绕之根所需层数应为 5"),
        ("troll_warlord_battle_trance", "range", "900", "战斗专注搜寻范围应为 900"),
        ("ursa_enrage", "scepter_cooldown", "30/24/18", "激怒神杖冷却应为 30/24/18"),
    ]
    for key, field, want, why in _r251_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第251轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why}")

    _stale_pairs = [
        ("石化凝视", "5/5.5/6", "石化凝视 7.42a 已改为 4.5/5/5.5 秒，旧 5/5.5/6 残留"),
        ("石化凝视", "5~6 秒", "石化凝视 7.42a 已改为 4.5~5.5 秒，旧 5~6 秒残留"),
        ("无光之盾", "CD 12/10/8/6", "无光之盾 7.42a 已改为 13/11/9/7 秒，旧 CD 残留"),
        ("神之力量", "40% 减速抗性", "神之力量 7.42a 减速抗性已改为 30%，旧 40% 残留"),
        ("God's Strength", "40% 减速抗性", "God's Strength 7.42a 减速抗性已改为 30%，旧 40% 残留"),
        ("神之力量", "（40→60%）", "神之力量减速抗性天赋 7.42a 应为 30→50%，旧 40→60 残留"),
        ("大战号角", "超级兵", "大战号角 7.42a 召高级士兵；三路兵营全破后才是超级士兵，旧「超级兵」表述残留"),
        ("雷兽", "2200 血", "兽王雷肤兽 7.42a 已改为 2100 血，旧 2200 血残留"),
        ("沸血之矛", "0.5%", "哈斯卡沸血之矛 7.42a 已改为 0.6% 最大生命，旧 0.5% 残留"),
        ("Life Break", "16/14/12", "哈斯卡牺牲 7.42a CD 已改为 15/13/11，旧 16/14/12 残留"),
        ("孵化蜘蛛", "蓝 100/CD", "育母蜘蛛孵化蜘蛛 7.42a 蓝耗已改为 100/125/150，旧 100 残留"),
        ("时间膨胀", "6/8/10/12", "虚空时间膨胀 7.42a 每层 DPS 已改为 9/10/11/12，旧值残留"),
        ("幻影突袭", "80/120/160/200", "幻影突袭 7.42a 攻速已改为 75/100/125/150，旧值残留"),
        ("窒息之刃", "30%/45%/60%/75%", "窒息之刃 7.42a 攻击系数已改为 25/40/55/70%，旧值残留"),
        ("烟幕", "CD 15/14/13/12", "力丸烟幕 7.42a CD 已改为 16/15/14/13，旧值残留"),
        ("战斗专注", "35% 移速", "巨魔战斗专注 7.42a 移速已改为 30%，旧 35% 残留"),
        ("治疗守卫", "蓝 120", "主宰治疗守卫 7.42a 蓝耗已改为 110，旧 120 残留"),
        ("剑形被动", "10 层", "主宰剑心犹在 7.42a 最大层数已改为 12，旧 10 层残留"),
        ("烈焰斗篷 7 秒", "", "莉娜烈焰斗篷 7.42a 持续已改为 8 秒，旧「烈焰斗篷 7 秒」残留"),
        ("Flame Cloak 7 秒", "", "莉娜烈焰斗篷 7.42a 持续已改为 8 秒，旧「Flame Cloak 7 秒」残留"),
        ("斯嘉蒂", "35 全属性", "斯嘉蒂之眼 7.42a 已改为 +32 全属性，旧 35 残留"),
        ("崩裂禁锢", "20/35/50/65", "暗影恶魔崩裂禁锢 7.42a 额外基础攻击已改为 15/30/45/60，旧值残留"),
        ("高射火炮", "CD 25 秒", "直升机高射火炮 7.42a CD 已改为 24 秒，旧 CD 25 残留"),
        ("利爪飞掷", "60/120/180/240", "凯利爪飞掷 7.42a 伤害已改为 80/140/200/260，旧值残留"),
        ("死神镰刀", "CD 100 秒", "瘟疫法师死神镰刀 7.42a CD 已改为 95 秒，旧 CD 100 残留"),
        ("灵幻兵械", "17%", "幻影长矛手灵幻兵械 7.42a 最低输出已改为 15%，旧 17% 残留"),
        ("龙炎饼干", "18/17/16/15", "电炎绝手龙炎饼干 7.42a CD 已改为 17/16/15/14，旧值残留"),
        ("雷霆一击", "15%/30%/45%/60%", "酒仙雷霆一击 7.42a 移速减速已改为 20/30/40/50%，旧值残留"),
        ("绝笔", "100/160/220/280", "天涯墨客绝笔 7.42a 伤害已改为 110/160/210/260，旧值残留"),
        ("Stroke of Fate", "100/160/220/280", "天涯墨客绝笔 7.42a 伤害已改为 110/160/210/260，旧值残留"),
        ("暗绘", "30%", "天涯墨客暗绘 7.42a 幻象移速加成已改为 25%，旧 30% 残留"),
        ("白骨护卫", "70/80/90/100", "冥魂大帝白骨护卫 7.42a 蓝耗已改为 70/85/100/115，旧值残留"),
        ("霹雳铁手", "70/80/90/100", "电炎绝手霹雳铁手 7.42a 蓝耗已改为 60/65/70/75，旧值残留"),
        ("凋零迷雾", "40% + 1%", "亚巴顿凋零迷雾 7.42a 已改为 35% + 1% * 等级，旧 40% 残留"),
        ("暗影萨满枷锁", "14/13/12/11", "暗影萨满枷锁 7.42a CD 已改为 15/14/13/12，旧值残留"),
        ("鳗鱼皮", "900 半径", "娜迦海妖鳗鱼皮 7.42a 范围已改为 1200，旧 900 半径残留"),
        ("鳗鱼皮", "900 radius", "娜迦海妖鳗鱼皮 7.42a 范围已改为 1200，旧 900 radius 残留"),
        ("缚魂", "700/800/900", "天涯墨客缚魂 7.42a 施法距离已改为 800，旧 700/800/900 残留"),
        ("神之愤怒", "0.08", "斯温神之愤怒 7.42a 力量系数已改为 0.15 + 0.01 * 等级，旧 0.08 残留"),
        ("静如古墓", "45.75", "维萨吉静如古墓 7.42a 冷却已改为 45.5 - 0.5 * 等级，旧 45.75 残留"),
        ("虚无投影", "250/500", "戴泽虚无投影 7.42a 魔晶额外距离已改为 200/450，旧 250/500 残留"),
        ("Stinger", "最内圈 120 额外", "沙王尾螫 7.42 内圈半径已改为 120/140/160/180，旧固定 120 残留"),
    ]
    for fname, root in _corpora:
        for path, text in _iter_strings(root):
            for a, b, why in _stale_pairs:
                if a in text and b in text:
                    err(f"7.42a 回归: {fname}:{path} — {why}")

    if idx:
        talent_count = 0
        if talents and isinstance(talents.get("heroes"), dict):
            talent_count = sum(len(L.get("options", [])) for v in talents["heroes"].values() for L in v.get("levels", []))
        neutral_count = 0
        if neutral and isinstance(neutral.get("classes"), dict):
            neutral_count = sum(
            len(g.get("options", []))
            for v in neutral["classes"].values()
            for g in (v if isinstance(v, list) else v.get("groups", []))
        )
        actual = {
            "data/heroes.json": len(heroes.get("heroes", [])) if heroes else 0,
            "data/rules.json": len(rules.get("principles", [])) if rules else 0,
            "data/inference.json": len(inference.get("inferences", [])) if inference else 0,
            "data/matchups.json": len(matchups.get("matchups", [])) if matchups else 0,
            "data/items.json": len(items.get("items", [])) if items else 0,
            "data/tactics.json": len([k for k in tactics if k != "meta"]) if tactics else 0,
            "data/patch_stats.json": len(patch_stats.get("heroes", [])) if patch_stats else 0,
            "data/hero_base.json": len(hero_base.get("heroes", {})) if hero_base else 0,
            "data/ability_base.json": len(ability_base.get("abilities", {})) if ability_base else 0,
            "data/item_base.json": len(item_base.get("items", {})) if item_base else 0,
            "data/talents.json": talent_count,
            "data/neutral_items.json": neutral_count,
            "data/matchup_stats.json": len(matchup_stats.get("heroes", {})) if matchup_stats else 0,
            "data/hero_builds.json": len(hero_builds.get("heroes", {})) if hero_builds else 0,
        }
        for mod in idx.get("modules", []):
            f = mod.get("file")
            if f in actual and mod.get("count") != actual[f]:
                err(f"index.json: {f} count={mod.get('count')} 实际 {actual[f]}")

        # ---- README 与版本/计数同步 ----
        readme_path = os.path.join(ROOT, "README.md")
        if os.path.exists(readme_path):
            readme = Path(readme_path).read_text(encoding="utf-8")
            version = idx.get("meta", {}).get("version")
            if version and f"`{version}`" not in readme:
                warn(f"README.md: 未出现 index.json 当前版本 {version}")
            for label in (f"{len(rules.get('principles', []))} 条" if rules else None,
                          f"{len(inference.get('inferences', []))} 条" if inference else None):
                if label and label not in readme:
                    err(f"README.md: 缺少计数「{label}」")
            if "T1–T5" in readme or "T1-T5" in readme:
                err("README.md: 仍写中立装备 T1–T5，7.42 已取消第 5 档（应为 T1–T4）")
            if "neutral_items.json" in readme and "T1–T4" not in readme:
                warn("README.md: neutral_items 说明未标注 7.42 的 T1–T4 四级制")

    # ---- 第252轮：10 条最短 hero coach_note 回填 ----
    if heroes:
        _r252_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r252_notes = {
            "dragon-knight": ["龙族血统 +2 回/+2 甲", "50%", "飞龙之怒 普攻附 10~40 魔法伤害并放大技能/装备 AoE +40~100", "火焰气息射程 750", "神龙摆尾 50 半径"],
            "naga-siren": ["5% 闪避", "诱捕施法 500~575", "0.5 秒无敌", "激流半径 300", "再按提前结束", "无法行动也不会被攻击"],
            "batrider": ["减速转身 10~55%", "30~120 冲击", "6~24% 减速", "125~375"],
            "riki": ["魔晶 -5 甲/禁点选", "神杖绝杀 +15% 移速", "+1 秒/2 次攻击", "CD -10 秒"],
            "weaver": ["3/4/4/5 次攻击", "半径 100", "碰撞 175", "神杖时光倒流可救友军"],
            "centaur-warrunner": ["蓄力被缴械", "1200 光环", "175 施法", "220 半径"],
            "marci": ["抓起友/敌", "+25% 移速 4 秒", "+15% 移速"],
            "vengeful-spirit": ["魔法箭 650 施法", "1400 距离/325 宽", "850/975/1100 施法"],
            "abaddon": ["空血最高 35%", "凋零迷雾持续 5 秒", "物品伤害不触发", "无光之盾施法 550", "75% 最大吸收"],
            "pangolier": ["CD19~10", "85~100 蓝", "2.25 秒/75 蓝/CD40"],
        }
        for hid, needles in _r252_notes.items():
            obj = _r252_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第252轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第252轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 380 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 380~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r252_sw = {
            "dragon-knight": ("推塔/腐蚀", "大招 100 秒空窗"),
            "naga-siren": ("海妖之歌 900~1400 半径 7 秒", "海妖之歌 CD 160~100 秒"),
            "batrider": ("单点拉人", "怕林肯/莲花"),
            "riki": ("烟幕沉默+落空", "怕真视/粉"),
            "weaver": ("缩地机动/逃生", "怕真视/粉"),
            "centaur-warrunner": ("奔袭冲撞全队最大移速", "双刃剑自伤"),
            "marci": ("位移+抓取", "怕减益免疫"),
            "vengeful-spirit": ("移形换位 150~450+10 秒护盾", "移形换位 CD 46~30 秒"),
            "abaddon": ("无光之盾 120~210 强驱散", "护盾吸收仅 120~210"),
            "pangolier": ("地雷滚滚 群控", "依赖大招"),
        }
        for hid, (sneed, wneed) in _r252_sw.items():
            obj = _r252_heroes.get(hid) or {}
            if sneed not in (obj.get("strengths") or []):
                err(f"heroes.json: {hid}.strengths 缺少「{sneed}」")
            if wneed not in (obj.get("weaknesses") or []):
                err(f"heroes.json: {hid}.weaknesses 缺少「{wneed}」")
        _r252_names = {
            "dragon-knight": "龙骑士",
            "naga-siren": "娜迦海妖",
            "batrider": "蝙蝠骑士",
            "riki": "力丸",
            "weaver": "编织者",
            "centaur-warrunner": "半人马战行者",
            "marci": "玛西",
            "vengeful-spirit": "复仇之魂",
            "abaddon": "亚巴顿",
            "pangolier": "石鳞剑士",
        }
        for hid, want in _r252_names.items():
            obj = _r252_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r252_forbidden = {
            "naga-siren": ["4%+0.1%×等级"],
            "abaddon": ["35% + 1%×等级", "35%+1%×等级"],
        }
        for hid, bads in _r252_forbidden.items():
            obj = _r252_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含旧/错口径「{bad}」")

    _r252_base_checks = [
        ("naga_siren_eelskin", "evasion_per_naga", "5%", "鳗鱼皮闪避"),
        ("abaddon_withering_mist", "max_heal_reduction_pct", "35%", "凋零迷雾最大减疗"),
        ("abaddon_withering_mist", "min_heal_reduction_pct", "10%", "凋零迷雾最小减疗"),
        ("abaddon_withering_mist", "duration", "5", "凋零迷雾持续"),
        ("dragon_knight_dragon_blood", "regen_and_armor_multiplier_during_dragon_form", "50%", "龙族血统龙形态加成"),
        ("dragon_knight_elder_dragon_form", "bonus_ability_cast_range", "350", "古龙形态施法距离"),
        ("naga_siren_rip_tide", "hits", "6", "激流触发次数"),
        ("naga_siren_rip_tide", "radius", "300", "激流范围"),
        ("batrider_flamebreak", "stun_duration", "0.5", "烈焰破击眩晕"),
        ("marci_bodyguard", "shared_barrier_replenish_amount", "30%", "护卫术补盾比例"),
        ("marci_unleash", "bonus_movespeed", "15%", "怒拳破移速"),
        ("vengefulspirit_magic_missile", "cast_range", "650", "魔法箭施法距离"),
        ("pangolier_gyroshell", "radius", "400", "地雷滚滚半径"),
        ("naga_siren_eelskin", "radius", "1200", "鳗鱼皮范围"),
    ]
    for key, field, want, why in _r252_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第252轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第253轮：10 条最短 hero coach_note 回填 ----
    if heroes:
        _r253_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r253_notes = {
            "queen-of-pain": ["150 内最高 17%", "施法距离 700", "0.45 秒前摇", "可穿减益免疫", "施法距离 450~600", "长度 900"],
            "storm-spirit": ["拴链 1200", "100 视野", "球状闪电 400 视野", "自身减速 50%/3 秒"],
            "slark": ["半径 325", "拴链 400", "神杖 +2 充能/900 距离", "4~4.5 秒"],
            "anti-mage": ["最小 200", "0.4 前摇", "可波及周围", "CD15/11/7/3"],
            "lina": ["1200 弹速", "275→200 宽", "0.3 前摇", "750 施法"],
            "sand-king": ["550~775", "150 宽", "2000 弹速", "16~28 秒", "70% 尾螫"],
            "necrophos": ["400 弹速", "CD 28/24/20/16", "45/55/65/75%", "神杖再按当前生命回复 45% 加伤"],
            "phantom-assassin": ["0.25 秒前摇", "0.8 秒渐隐", "550 半径", "34%"],
            "phantom-lancer": ["675 假矛距离", "325 目标区域", "幻象再触发 9%", "幻象承伤 400%"],
            "tiny": ["5 跳", "0.3 秒眩晕", "山崩后投掷额外 50/200/350 伤害", "300 射程"],
        }
        for hid, needles in _r253_notes.items():
            obj = _r253_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第253轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第253轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 380 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 380~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r253_names = {
            "queen-of-pain": "痛苦女王",
            "storm-spirit": "风暴之灵",
            "slark": "斯拉克",
            "anti-mage": "敌法师",
            "lina": "莉娜",
            "sand-king": "沙王",
            "necrophos": "瘟疫法师",
            "phantom-assassin": "幻影刺客",
            "phantom-lancer": "幻影长矛手",
            "tiny": "小小",
        }
        for hid, want in _r253_names.items():
            obj = _r253_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")

    _r253_base_checks = [
        ("queenofpain_shadow_strike", "cast_range", "450/500/550/600", "暗影突袭施法距离"),
        ("queenofpain_blink", "cast_range", "1075/1150/1225/1300", "闪烁距离"),
        ("queenofpain_scream_of_pain", "reflected_damage_pct", "25%", "痛苦尖叫反噬比例"),
        ("queenofpain_sonic_wave", "cast_range", "700", "超声冲击波施法距离"),
        ("storm_spirit_electric_vortex", "pull_tether_range", "1200", "电子涡流拴链距离"),
        ("storm_spirit_overload", "aoe", "300", "超负荷半径"),
        ("storm_spirit_ball_lightning", "vision_radius", "400", "球状闪电视野"),
        ("antimage_blink", "cast_range", "875/950/1025/1100", "闪烁距离"),
        ("antimage_mana_void", "cast_range", "600", "法力虚空施法距离"),
        ("lina_light_strike_array", "delay_time", "0.5", "光击阵延迟"),
        ("lina_fiery_soul", "max_stacks", "7", "炽魂最大层数"),
        ("lina_flame_cloak", "duration", "8", "腾焰斗篷持续"),
        ("sandking_burrowstrike", "burrow_width", "150", "掘地穿刺宽度"),
        ("sandking_sand_storm", "ability_duration", "16/20/24/28", "沙尘暴持续"),
        ("necrolyte_death_pulse", "projectile_speed", "400", "死亡脉冲弹速"),
        ("necrolyte_reapers_scythe", "cast_range", "600", "死神镰刀施法距离"),
        ("phantom_assassin_stifling_dagger", "cast_range", "700/850/1000/1150", "窒碍短匕施法距离"),
        ("phantom_assassin_phantom_strike", "charge_restore_time", "21/18/15/12", "幻影突袭充能恢复"),
        ("phantom_lancer_spirit_lance", "cast_range", "600/650/700/750", "灵魂之矛施法距离"),
        ("phantom_lancer_doppelwalk", "cast_range", "575", "神行百变施法距离"),
        ("tiny_toss", "grab_radius", "300", "投掷抓取半径"),
        ("tiny_avalanche", "cast_range", "600", "山崩施法距离"),
        ("tiny_avalanche", "stun_duration", "0.3", "山崩单跳眩晕"),
    ]
    for key, field, want, why in _r253_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第253轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第254轮：10 条最短 hero coach_note 回填 ----
    if heroes:
        _r254_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r254_notes = {
            "death-prophet": ["1100 弹速", "1~4 充能"],
            "juggernaut": ["0.2 秒一跳", "325 移速"],
            "lion": ["2800 弹速", "妖术移速 120", "断距 1100"],
            "clockwerk": ["2000~3000 施法", "0.3 前摇"],
            "doom": ["4/5/6/6", "0.5 秒前摇"],
            "jakiro": ["1100 施法", "1400 施法"],
            "skywrath-mage": ["325 弹道视野", "魔晶额外两枚", "0.1 秒前摇"],
            "wraith-king": ["1200 弹速", "每 2 小兵 1 能量"],
            "arc-warden": ["625~850 施法", "2000 施法"],
            "lycan": ["1.1 秒成型", "+225~425 血", "标记可驱散", "1200 内施加"],
        }
        for hid, needles in _r254_notes.items():
            obj = _r254_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第254轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第254轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 380 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 380~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r254_names = {
            "death-prophet": "死亡先知",
            "juggernaut": "主宰",
            "lion": "莱恩",
            "clockwerk": "发条技师",
            "doom": "末日使者",
            "jakiro": "杰奇洛",
            "skywrath-mage": "天怒法师",
            "wraith-king": "冥魂大帝",
            "arc-warden": "天穹守望者",
            "lycan": "狼人",
        }
        for hid, want in _r254_names.items():
            obj = _r254_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r254_lycan = (_r254_heroes.get("lycan") or {}).get("coach_note") or ""
        if "并显形" in _r254_lycan:
            err("heroes.json: lycan 仍含无官方依据的「并显形」")

    # ---- 第255轮：下一批最短 hero coach_note 回填 ----
    if heroes:
        _r255_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r255_notes = {
            "treant-protector": ["自然蔽护", "2.75 秒", "主动隐身"],
            "bounty-hunter": ["职业猎人", "20%"],
            "ember-spirit": ["650 施法", "0.25 秒攻击间隔"],
            "tusk": ["0.1 秒前摇", "1200 弹速"],
            "clinkz": ["0.6 秒渐隐", "建筑伤害 -75%"],
            "spectre": ["如影随形", "1000 施法", "35~50%"],
            "alchemist": ["弱驱散", "800 施法"],
            "mars": ["1400 弹速", "125 宽"],
            "silencer": ["850 施法", "0.3 前摇"],
            "bane": ["110 移速", "550~700 施法"],
        }
        for hid, needles in _r255_notes.items():
            obj = _r255_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第255轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第255轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 380 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 380~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r255_names = {
            "treant-protector": "树精卫士",
            "bounty-hunter": "赏金猎人",
            "ember-spirit": "灰烬之灵",
            "tusk": "巨牙海民",
            "clinkz": "克林克兹",
            "spectre": "幽鬼",
            "alchemist": "炼金术士",
            "mars": "玛尔斯",
            "silencer": "沉默术士",
            "bane": "祸乱之源",
        }
        for hid, want in _r255_names.items():
            obj = _r255_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")

    _r255_base_checks = [
        ("treant_natures_guise", "grace_time", "2.75", "自然蔽护无伤窗口"),
        ("treant_natures_guise", "radius", "200", "自然蔽护近树半径"),
        ("bounty_hunter_big_game_hunter", "kill_assist_gold_bonus_percent", "20%", "职业猎人赏金加成"),
        ("ember_spirit_sleight_of_fist", "cast_range", "650", "无影拳施法距离"),
        ("tusk_ice_shards", "cast_point", "0.1", "寒冰碎片前摇"),
        ("tusk_ice_shards", "cast_range", "1400", "寒冰碎片施法距离"),
        ("clinkz_wind_walk", "fade_time", "0.6", "骨隐步渐隐"),
        ("clinkz_wind_walk", "skeleton_building_damage_reduction", "75%", "骷髅弓手拆建筑减伤"),
        ("spectre_shadow_step", "cast_range", "1000", "如影随形施法距离"),
        ("alchemist_berserk_potion", "cast_range", "800", "狂暴药剂施法距离"),
        ("mars_spear", "spear_speed", "1400", "战神迅矛弹速"),
        ("mars_spear", "spear_width", "125", "战神迅矛宽度"),
        ("silencer_curse_of_the_silent", "cast_range", "850", "奥术诅咒施法距离"),
        ("silencer_curse_of_the_silent", "cast_point", "0.3", "奥术诅咒前摇"),
        ("bane_nightmare", "cast_range", ["550", "600", "650", "700"], "噩梦施法距离"),
        ("bane_nightmare", "cast_point", "0.4", "噩梦前摇"),
    ]
    for key, field, want, why in _r255_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第255轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第256轮：下一批最短 hero coach_note 回填 ----
    if heroes:
        _r256_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r256_notes = {
            "elder-titan": ["1200 施法", "315 宽", "500 宽视野", "护甲削本体为心"],
            "drow-ranger": ["900 施法", "475 额外射程", "90 宽"],
            "nyx-assassin": ["750 施法", "140 宽", "1600 弹速", "300/400/500", "75 射程"],
            "puck": ["750 弹速", "450 视野", "750 施法"],
            "medusa": ["额外 +150 射程", "0.25 秒一跳/800 弹速", "625 施法", "150+50 半径"],
            "outworld-destroyer": ["650 施法", "0.3 秒前摇", "700 施法/0.25 秒前摇"],
            "pudge": ["0.3 前摇", "175 射程", "钩空后真空期长"],
            "abaddon": ["625 施法", "0.25 前摇", "1300 弹速", "无光之盾施法 550", "1.5 倍"],
            "bloodseeker": ["1500 施法", "2.6 秒延迟", "800 施法/0.4 前摇"],
            "death-prophet": ["900 施法/0.2 前摇", "500 施法/0.1 前摇", "1~4 充能/35 秒恢复"],
        }
        for hid, needles in _r256_notes.items():
            obj = _r256_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第256轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第256轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 380 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 380~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r256_names = {
            "elder-titan": "上古巨神",
            "drow-ranger": "卓尔游侠",
            "nyx-assassin": "司夜刺客",
            "puck": "帕克",
            "medusa": "美杜莎",
            "outworld-destroyer": "殁境神蚀者",
            "pudge": "帕吉",
            "abaddon": "亚巴顿",
            "bloodseeker": "血魔",
            "death-prophet": "死亡先知",
        }
        for hid, want in _r256_names.items():
            obj = _r256_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r256_nyx = (_r256_heroes.get("nyx-assassin") or {}).get("coach_note") or ""
        if "300/380/460" in _r256_nyx:
            err("heroes.json: nyx-assassin 仍含旧复仇伤害 300/380/460")

    _r256_base_checks = [
        ("elder_titan_echo_stomp", "cast_range", "500", "回音重踏施法距离"),
        ("elder_titan_echo_stomp", "cast_point", "0.4", "回音重踏前摇"),
        ("elder_titan_earth_splitter", "speed", "1100", "裂地沟壑速度"),
        ("elder_titan_earth_splitter", "vision_width", "500", "裂地沟壑视野宽度"),
        ("drow_ranger_wave_of_silence", "cast_range", "900", "狂风施法距离"),
        ("drow_ranger_multishot", "arrow_range_base", "475", "数箭齐发额外射程"),
        ("nyx_assassin_impale", "width", "140", "穿刺宽度"),
        ("nyx_assassin_impale", "speed", "1600", "穿刺弹速"),
        ("nyx_assassin_vendetta", "bonus_damage", ["300", "400", "500"], "复仇破隐伤害"),
        ("puck_illusory_orb", "orb_vision", "450", "幻象法球视野"),
        ("puck_dream_coil", "cast_range", "750", "梦境缠绕施法距离"),
        ("medusa_split_shot", "split_shot_bonus_range", "150", "分裂箭额外射程"),
        ("medusa_gorgon_grasp", "volley_spread_pct", "170%", "罗网箭阵扩散"),
        ("obsidian_destroyer_astral_imprisonment", "cast_range", "650", "星体禁锢施法距离"),
        ("obsidian_destroyer_sanity_eclipse", "cast_point", "0.25", "神智之蚀前摇"),
        ("pudge_meat_hook", "cast_point", "0.3", "肉钩前摇"),
        ("abaddon_death_coil", "cast_range", "625", "迷雾缠绕施法距离"),
        ("abaddon_death_coil", "missile_speed", "1300", "迷雾缠绕弹速"),
        ("abaddon_aphotic_shield", "cast_range", "550", "无光之盾施法距离"),
        ("bloodseeker_blood_bath", "cast_range", "1500", "血祭施法距离"),
        ("bloodseeker_rupture", "cast_range", "800", "割裂施法距离"),
        ("death_prophet_silence", "cast_range", "900", "沉默魔法施法距离"),
        ("death_prophet_spirit_siphon", "cast_point", "0.1", "吸魂巫术前摇"),
        ("death_prophet_witchcraft", "spirit_speed", "650", "巫术精研鬼魂速度"),
        ("death_prophet_witchcraft", "spirit_duration", "20", "巫术精研鬼魂持续"),
    ]
    for key, field, want, why in _r256_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第256轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第257轮：下一批最短 hero coach_note 回填 ----
    if heroes:
        _r257_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r257_notes = {
            "slark": ["深海护罩 400/225/2 秒"],
            "troll-warlord": ["战斗专注 525 施法/900 作用"],
            "earthshaker": ["沟壑 1600 施法/225 宽"],
            "phantom-assassin": ["短匕 1200 弹速/0.3 前摇"],
            "terrorblade": ["倒影 700 施法/0.3 前摇"],
            "legion-commander": ["决斗 0.3 秒前摇"],
            "witch-doctor": ["麻痹药剂 1200 弹速"],
            "ursa": ["超强力量 0.3 前摇"],
            "undying": ["650 施法/0.3 前摇"],
            "juggernaut": ["2/3/4/5% 最大生命", "无敌斩 0.3 前摇"],
        }
        for hid, needles in _r257_notes.items():
            obj = _r257_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第257轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第257轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 393 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 393~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r257_names = {
            "slark": "斯拉克",
            "troll-warlord": "巨魔战将",
            "earthshaker": "撼地者",
            "phantom-assassin": "幻影刺客",
            "terrorblade": "恐怖利刃",
            "legion-commander": "军团指挥官",
            "witch-doctor": "巫医",
            "ursa": "熊战士",
            "undying": "不朽尸王",
            "juggernaut": "主宰",
        }
        for hid, want in _r257_names.items():
            obj = _r257_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r257_jugg = (_r257_heroes.get("juggernaut") or {}).get("coach_note") or ""
        if "每秒 2/3/4/5 回血" in _r257_jugg:
            err("heroes.json: juggernaut 治疗守卫仍含旧「回血」口径")

    # ---- 第258轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r258_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r258_notes = {
            "mirana": ["神杖沿箭放 500 半径星落", "2 充能", "每级回 45/35/25/15 秒"],
            "alchemist": ["900 施法/0.1 前摇", "5.5 秒自爆", "A杖熔铸给队友"],
            "centaur-warrunner": ["175 施法/0.25 前摇/220 半径", "6 秒自身获奔袭", "0.5 秒升空"],
            "dawnbreaker": ["650 友军只吃 50%", "1.7 秒引导+0.8 秒落地"],
            "shadow-shaman": ["600 施法/0.3 前摇", "550 施法", "450 施法", "10 根 45 秒"],
            "windranger": ["800 施法/0.15 前摇", "575 内单位/树", "125 宽", "600 施法"],
            "anti-mage": ["0.4 前摇", "神杖闪烁后 5 秒", "破坏会关被动", "60% 蓝"],
            "marci": ["175 施法", "友军只吃 75% 被动", "+15% 移速", "不能自施"],
            "dazzle": ["500~800 施法/0.3 前摇", "挡不住淘汰之刃", "12 秒无敌灵体", "450 施法"],
            "lina": ["700 施法/0.45 前摇", "不是普攻触发", "275→200 宽", "0.25 延迟"],
        }
        for hid, needles in _r258_notes.items():
            obj = _r258_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第258轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第258轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 393 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 393~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r258_names = {
            "mirana": "米拉娜",
            "alchemist": "炼金术士",
            "centaur-warrunner": "半人马战行者",
            "dawnbreaker": "破晓辰星",
            "shadow-shaman": "暗影萨满",
            "windranger": "风行者",
            "anti-mage": "敌法师",
            "marci": "玛西",
            "dazzle": "戴泽",
            "lina": "莉娜",
        }
        for hid, want in _r258_names.items():
            obj = _r258_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r258_centaur = (_r258_heroes.get("centaur-warrunner") or {}).get("coach_note") or ""
        if "8 秒不可被选中" in _r258_centaur:
            err("heroes.json: centaur-warrunner 马到成功仍含旧「8 秒不可被选中」口径")
        _r258_lina = (_r258_heroes.get("lina") or {}).get("coach_note") or ""
        if "普攻附带 100% 初始伤害" in _r258_lina:
            err("heroes.json: lina 慢热仍含旧「普攻触发」口径")

    _r258_base_checks = [
        ("mirana_starfall", "cast_point", "0.4", "群星风暴前摇"),
        ("mirana_arrow", "cast_point", "0.5", "月神之箭前摇"),
        ("mirana_arrow", "scepter_radius", "500", "神杖星落半径"),
        ("mirana_arrow", "scepter_starstorm_target_pct", "75%", "神杖二段星落伤害"),
        ("mirana_leap", "leap_bonus_duration", "5", "跳跃攻速/移速持续"),
        ("mirana_celestial_quiver", "quiver_restore", "3", "魔晶天界箭袋能量"),
        ("alchemist_acid_spray", "cast_range", "900", "酸雾施法距离"),
        ("alchemist_acid_spray", "cast_point", "0.1", "酸雾前摇"),
        ("alchemist_unstable_concoction", "cast_range", "775", "不稳定化合物施法距离"),
        ("alchemist_unstable_concoction", "brew_explosion", "5.5", "不稳定化合物自爆"),
        ("alchemist_corrosive_weaponry", "stacks_per_attack", "2", "腐蚀武器每击叠层"),
        ("alchemist_goblins_greed", "bonus_gold_per_scepter", "3%", "神杖贪婪加成"),
        ("centaur_double_edge", "cast_range", "175", "双刃剑施法距离"),
        ("centaur_double_edge", "cast_point", "0.25", "双刃剑前摇"),
        ("centaur_double_edge", "radius", "220", "双刃剑半径"),
        ("centaur_work_horse", "melee_attack_range", "200", "马到成功近战射程"),
        ("centaur_work_horse", "air_duration", "0.5", "马到成功升空时间"),
        ("centaur_work_horse", "air_height", "450", "马到成功升空高度"),
        ("centaur_stampede", "slow_movement_speed", "100", "奔袭冲撞踩踏减速"),
        ("centaur_horsepower", "strength_to_movement_pct", "40%", "开足马力力量转移动"),
        ("dawnbreaker_fire_wreath", "cast_point", "0.1", "星破天惊前摇"),
        ("dawnbreaker_fire_wreath", "total_attacks", "3", "星破天惊段数"),
        ("dawnbreaker_fire_wreath", "self_stun_duration", "0.2", "星破天惊收招"),
        ("dawnbreaker_celestial_hammer", "cast_point", "0.2", "上界重锤前摇"),
        ("dawnbreaker_celestial_hammer", "projectile_speed", "1600", "上界重锤弹速"),
        ("dawnbreaker_celestial_hammer", "pause_duration", "2", "上界重锤停留"),
        ("dawnbreaker_solar_guardian", "channel_time", "1.7", "天光现世引导"),
        ("dawnbreaker_solar_guardian", "pulse_interval", "0.5", "天光现世脉冲间隔"),
        ("shadow_shaman_ether_shock", "cast_range", "600", "苍穹震击施法距离"),
        ("shadow_shaman_ether_shock", "cast_point", "0.3", "苍穹震击前摇"),
        ("shadow_shaman_voodoo", "cast_range", "550", "妖术施法距离"),
        ("shadow_shaman_voodoo", "movespeed", "100", "妖术移速"),
        ("shadow_shaman_shackles", "cast_range", "450", "枷锁施法距离"),
        ("shadow_shaman_fowl_play", "damage_reduction_duration", "1", "禽戏伤害归零时间"),
        ("shadow_shaman_mass_serpent_ward", "cast_range", "550", "群蛇守卫施法距离"),
        ("shadow_shaman_mass_serpent_ward", "ward_count", "10", "群蛇守卫数量"),
        ("shadow_shaman_urnaconda", "cast_range", "650", "巨蟒之瓮施法距离"),
        ("shadow_shaman_urnaconda", "speed", "1000", "巨蟒之瓮弹速"),
        ("windrunner_shackleshot", "cast_range", "800", "束缚击施法距离"),
        ("windrunner_shackleshot", "shackle_distance", "575", "束缚击链接距离"),
        ("windrunner_shackleshot", "arrow_speed", "1650", "束缚击弹速"),
        ("windrunner_powershot", "arrow_width", "125", "强力击宽度"),
        ("windrunner_powershot", "vision_radius", "400", "强力击视野"),
        ("windrunner_windrun", "duration", ["3", "4", "5", "6"], "风行持续时间"),
        ("windrunner_gale_force", "cast_range", "1200", "风行步施法距离"),
        ("antimage_blink", "min_blink_range", "200", "闪烁最小距离"),
        ("antimage_blink", "empowered_mana_break_duration", "5", "神杖闪烁增益窗口"),
        ("antimage_persectur", "mana_threshold", "60%", "绝人之路魔法阈值"),
        ("antimage_mana_void", "cast_point", "0.3", "法力虚空前摇"),
        ("marci_grapple", "cast_range", "175", "过肩摔施法距离"),
        ("marci_grapple", "air_duration", "0.5", "过肩摔滞空"),
        ("marci_companion_run", "landing_radius", "300", "回身踢落点半径"),
        ("marci_bodyguard", "max_partner_penalty", "75%", "护卫术友军系数"),
        ("marci_bodyguard", "creep_lifesteal_reduction_pct", "40%", "护卫术小兵吸血削减"),
        ("marci_unleash", "pulse_debuff_duration", "2", "怒拳破末击减速"),
        ("marci_unleash", "time_between_flurries", "1.5", "怒拳破套间间隔"),
        ("dazzle_poison_touch", "cast_range", "500/600/700/800", "剧毒之触施法距离"),
        ("dazzle_poison_touch", "projectile_speed", "1300", "剧毒之触弹速"),
        ("dazzle_shallow_grave", "cast_range", "900", "薄葬施法距离"),
        ("dazzle_shadow_wave", "cast_range", "800", "暗影波施法距离"),
        ("dazzle_shadow_wave", "max_targets", ["3", "4", "5", "6"], "暗影波目标数"),
        ("dazzle_nothl_projection", "cast_range", "450", "虚无投影施法距离"),
        ("dazzle_nothl_projection", "soul_return_time", "0.5", "虚无投影灵体回归"),
        ("lina_dragon_slave", "cast_point", "0.35", "龙破斩前摇"),
        ("lina_light_strike_array", "cast_range", "700", "光击阵施法距离"),
        ("lina_light_strike_array", "cast_point", "0.45", "光击阵前摇"),
        ("lina_laguna_blade", "cast_point", "0.3", "神灭斩前摇"),
        ("lina_laguna_blade", "damage_delay", "0.25", "神灭斩伤害延迟"),
    ]
    for key, field, want, why in _r258_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第258轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第259轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r259_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r259_notes = {
            "omniknight": ["额外 25/45/65/85", "30/50/70/90% 纯粹伤害"],
            "phantom-lancer": ["0.3 前摇/1000 弹速"],
            "broodmother": ["0.2 前摇/1200 弹速"],
            "necrophos": ["先眩晕 1.5 秒", "0.45 前摇"],
            "night-stalker": ["魔晶虚空 400 半径"],
            "razor": ["神杖可双目标"],
            "riki": ["+10% 物品效能", "105° 背刺角"],
            "weaver": ["750 弹速"],
            "magnus": ["坚固核心 24% 减速抗"],
            "mars": ["+50 生命恢复", "护盾近身 100 内也改向"],
        }
        for hid, needles in _r259_notes.items():
            obj = _r259_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第259轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第259轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 393 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 393~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r259_names = {
            "omniknight": "全能骑士",
            "phantom-lancer": "幻影长矛手",
            "broodmother": "育母蜘蛛",
            "necrophos": "瘟疫法师",
            "night-stalker": "暗夜魔王",
            "razor": "雷泽",
            "riki": "力丸",
            "weaver": "编织者",
            "magnus": "马格纳斯",
            "mars": "玛尔斯",
        }
        for hid, want in _r259_names.items():
            obj = _r259_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r259_forbidden = {
            "omniknight": ["基础攻击 30/50/70/90% 转纯粹"],
            "necrophos": ["结算并眩晕 1.5 秒"],
            "mars": ["+50% 生命恢复"],
        }
        for hid, bads in _r259_forbidden.items():
            obj = _r259_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含第259轮旧/错口径「{bad}」")

    _r259_base_checks = [
        ("omniknight_purification", "cast_point", "0.2", "洗礼前摇"),
        ("omniknight_martyr", "cast_point", "0.3", "驱逐前摇"),
        ("omniknight_martyr", "cast_range", "700", "驱逐施法距离"),
        ("omniknight_guardian_angel", "cast_point", "0.4", "守护天使前摇"),
        ("phantom_lancer_spirit_lance", "cast_point", "0.3", "灵魂之矛前摇"),
        ("phantom_lancer_doppelwalk", "cast_point", "0.1", "神行百变前摇"),
        ("broodmother_spin_web", "cast_point", "0.4", "织网前摇"),
        ("broodmother_spawn_spiderlings", "cast_point", "0.2", "孵化蜘蛛前摇"),
        ("broodmother_spawn_spiderlings", "buff_duration", "20", "感染孵化窗口"),
        ("broodmother_insatiable_hunger", "cast_point", "0.2", "极度饥渴前摇"),
        ("broodmother_sticky_snare", "cast_point", "0.2", "蛛纱陷阱前摇"),
        ("necrolyte_death_seeker", "cast_point", "0.2", "死亡搜寻前摇"),
        ("necrolyte_reapers_scythe", "cast_point", "0.45", "死神镰刀前摇"),
        ("night_stalker_void", "cast_point", "0.3", "虚空前摇"),
        ("night_stalker_midnight_feast", "cast_range", "125", "午夜盛宴施法距离"),
        ("night_stalker_darkness", "cast_point", "0.3", "黑暗飞升前摇"),
        ("razor_static_link", "cast_point", "0.3", "静电连接前摇"),
        ("razor_static_link", "cast_range", "550", "静电连接施法距离"),
        ("razor_plasma_field", "total_ability_time", "2.2", "等离子场往返总时长"),
        ("riki_smoke_screen", "cast_point", "0.2", "烟幕前摇"),
        ("riki_blink_strike", "cast_point", "0.3", "闪烁突袭前摇"),
        ("riki_tricks_of_the_trade", "cast_point", "0.3", "绝杀秘技前摇"),
        ("riki_innate_backstab", "ally_multiplier", "30%", "背刺反补友军系数"),
        ("riki_innate_backstab", "backstab_angle", "105", "背刺角度"),
        ("weaver_the_swarm", "cast_point", "0.3", "虫群前摇"),
        ("weaver_the_swarm", "speed", "750", "虫群弹速"),
        ("weaver_the_swarm", "spawn_radius", "300", "虫群生成半径"),
        ("weaver_geminate_attack", "delay", "0.25", "连击第二击延迟"),
        ("magnataur_shockwave", "cast_point", "0.3", "震荡波前摇"),
        ("magnataur_empower", "cast_point", "0.3", "授予力量前摇"),
        ("magnataur_skewer", "cast_point", "0.3", "巨角冲撞前摇"),
        ("magnataur_reverse_polarity", "cast_range", "410", "两极反转施法距离"),
        ("magnataur_reverse_polarity", "cast_point", "0.3", "两极反转前摇"),
        ("mars_spear", "cast_point", "0.25", "战神迅矛前摇"),
        ("mars_gods_rebuke", "cast_point", "0.2", "神之谴戒前摇"),
        ("mars_arena_of_blood", "cast_point", "0.2", "热血竞技场前摇"),
        ("mars_arena_of_blood", "cast_range", "400", "热血竞技场施法距离"),
        ("mars_bulwark", "redirect_chance", "70%", "护身甲盾改向概率"),
    ]
    for key, field, want, why in _r259_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第259轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第260轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r260_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r260_notes = {
            "queen-of-pain": ["0.3 秒前摇/900 弹速", "施法距离 700"],
            "tiny": ["投掷对减益免疫仅可施放", "投掷对建筑 33% 伤害"],
            "tusk": ["海象神拳带克敌机先"],
            "chaos-knight": ["施放瞬间 0.5 秒无敌"],
            "doom": ["可打断持续施法"],
            "ember-spirit": ["期间可施法/用物品"],
            "sand-king": ["离开 0.7 秒后显形"],
            "void-spirit": ["延迟引爆并穿减益免疫"],
            "clockwerk": ["靠近齿轮 +25% 护甲", "2 次攻击可摧毁"],
            "jakiro": ["冰封路径 1100 施法", "0.65 秒前摇", "均不穿减益免疫"],
        }
        for hid, needles in _r260_notes.items():
            obj = _r260_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第260轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第260轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 393 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 393~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r260_names = {
            "queen-of-pain": "痛苦女王",
            "tiny": "小小",
            "tusk": "巨牙海民",
            "chaos-knight": "混沌骑士",
            "doom": "末日使者",
            "ember-spirit": "灰烬之灵",
            "sand-king": "沙王",
            "void-spirit": "虚无之灵",
            "clockwerk": "发条技师",
            "jakiro": "杰奇洛",
        }
        for hid, want in _r260_names.items():
            obj = _r260_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")
        _r260_forbidden = {
            "tiny": ["Avalanche/Toss 不穿减益免疫"],
            "sand-king": ["离开即结束"],
            "clockwerk": ["2 pip", "Overclocking"],
        }
        for hid, bads in _r260_forbidden.items():
            obj = _r260_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含第260轮旧/错口径「{bad}」")

    _r260_base_checks = [
        ("queenofpain_shadow_strike", "cast_point", "0.3", "暗影突袭前摇"),
        ("queenofpain_blink", "cast_point", "0.33", "闪烁前摇"),
        ("queenofpain_sonic_wave", "cast_point", "0.452", "超声冲击波前摇"),
        ("tiny_avalanche", "radius", ["325", "340", "355", "370"], "山崩半径"),
        ("tiny_toss", "cast_range", "800/900/1000/1100", "投掷施法距离"),
        ("tiny_tree_grab", "cast_point", "0.2", "抓树前摇"),
        ("tiny_grow", "bonus_armor", ["5", "10", "15"], "长大护甲"),
        ("tusk_snowball", "cast_point", "0.1", "雪球前摇"),
        ("tusk_snowball", "cast_range", "1150", "雪球施法距离"),
        ("tusk_snowball", "stun_duration_bonus", "0.2", "雪球每名友军附加眩晕"),
        ("tusk_walrus_punch", "cast_range", "150", "海象神拳施法距离"),
        ("tusk_tag_team", "cast_point", "0", "摔角行家前摇"),
        ("chaos_knight_chaos_bolt", "cast_point", "0.4", "混乱之箭前摇"),
        ("chaos_knight_chaos_bolt", "cast_range", "600", "混乱之箭施法距离"),
        ("chaos_knight_reality_rift", "cast_point", "0.25", "实相裂隙前摇"),
        ("chaos_knight_phantasm", "cast_point", "0.4", "混沌之军前摇"),
        ("doom_bringer_scorched_earth", "cast_point", "0", "焦土前摇"),
        ("doom_bringer_scorched_earth", "radius", "666", "焦土半径"),
        ("doom_bringer_infernal_blade", "cast_point", "0", "阎刃前摇"),
        ("doom_bringer_infernal_blade", "cast_range", "200", "阎刃施法距离"),
        ("ember_spirit_searing_chains", "cast_point", "0", "炎阳索前摇"),
        ("ember_spirit_searing_chains", "cast_range", "400", "炎阳索施法距离"),
        ("ember_spirit_sleight_of_fist", "cast_point", "0", "无影拳前摇"),
        ("ember_spirit_activate_fire_remnant", "cast_point", "0.2", "激活残焰前摇"),
        ("sandking_sand_storm", "fade_delay", "0.7", "沙尘暴渐隐延迟"),
        ("sandking_scorpion_strike", "cast_point", "0.4", "尾螫前摇"),
        ("sandking_burrowstrike", "cast_point", "0", "掘地穿刺前摇"),
        ("void_spirit_aether_remnant", "cast_point", "0", "残阴前摇"),
        ("void_spirit_aether_remnant", "cast_range", "850", "残阴施法距离"),
        ("void_spirit_dissimilate", "cast_point", "0.3", "异化前摇"),
        ("void_spirit_astral_step", "cast_point", "0.2", "太虚之径前摇"),
        ("rattletrap_power_cogs", "cast_point", "0.2", "能量齿轮前摇"),
        ("rattletrap_rocket_flare", "cast_point", "0.3", "照明火箭前摇"),
        ("rattletrap_hookshot", "cast_point", "0.3", "发射钩爪前摇"),
        ("jakiro_dual_breath", "cast_point", "0.35", "冰火交加前摇"),
        ("jakiro_dual_breath", "cast_range", "850", "冰火交加施法距离"),
        ("jakiro_macropyre", "cast_point", "0.4", "烈焰焚身前摇"),
        ("jakiro_macropyre", "path_width", "500", "烈焰焚身路径宽度"),
    ]
    for key, field, want, why in _r260_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第260轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    # ---- 第261轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r261_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r261_notes = {
            "lion": ["0.3 秒前摇"],
            "luna": ["施法 800"],
            "phoenix": ["0.2 前摇"],
            "rubick": ["0.1 前摇"],
            "shadow-fiend": ["0.55 前摇"],
            "arc-warden": ["0.3 秒前摇"],
            "bane": ["3~6 秒"],
            "batrider": ["0.2 秒前摇"],
            "bounty-hunter": ["1000 弹速"],
            "lone-druid": ["350 半径"],
        }
        for hid, needles in _r261_notes.items():
            obj = _r261_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第261轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第261轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 393 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 393~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r261_names = {
            "lion": "莱恩",
            "luna": "露娜",
            "phoenix": "凤凰",
            "rubick": "拉比克",
            "shadow-fiend": "影魔",
            "arc-warden": "天穹守望者",
            "bane": "祸乱之源",
            "batrider": "蝙蝠骑士",
            "bounty-hunter": "赏金猎人",
            "lone-druid": "独行德鲁伊",
        }
        for hid, want in _r261_names.items():
            obj = _r261_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为官方「{want}」")

    _r261_base_checks = [
        ("lion_voodoo", "cast_point", "0", "妖术前摇"),
        ("lion_mana_drain", "cast_point", "0.3", "法力吸取前摇"),
        ("lion_finger_of_death", "cast_point", "0.3", "死亡之指前摇"),
        ("luna_lucent_beam", "cast_point", "0.4", "月光前摇"),
        ("luna_lucent_beam", "cast_range", "800", "月光施法距离"),
        ("luna_eclipse", "cast_point", "0.5", "月蚀前摇"),
        ("phoenix_icarus_dive", "cast_point", "0.2", "凤凰冲击前摇"),
        ("phoenix_fire_spirits", "cast_range", "1400", "烈火精灵施法距离"),
        ("phoenix_sun_ray", "cast_point", "0.01", "烈日炙烤前摇"),
        ("phoenix_supernova", "cast_point", "0.01", "超新星前摇"),
        ("rubick_telekinesis", "cast_point", "0.1", "隔空取物前摇"),
        ("rubick_fade_bolt", "cast_point", "0.1", "弱化能流前摇"),
        ("rubick_fade_bolt", "radius", "440", "弱化能流弹射半径"),
        ("rubick_spell_steal", "cast_point", "0.1", "技能窃取前摇"),
        ("nevermore_shadowraze1", "cast_point", "0.55", "毁灭阴影前摇"),
        ("nevermore_shadowraze1", "shadowraze_radius", "250", "毁灭阴影作用半径"),
        ("nevermore_requiem", "cast_point", "1.67", "魂之挽歌前摇"),
        ("nevermore_requiem", "max_soul_release", "20", "魂之挽歌最大灵魂数"),
        ("arc_warden_flux", "cast_point", "0.3", "乱流前摇"),
        ("arc_warden_flux", "search_radius", "225", "乱流落单判定半径"),
        ("arc_warden_magnetic_field", "cast_point", "0.3", "磁场前摇"),
        ("arc_warden_magnetic_field", "cast_range", "900", "磁场施法距离"),
        ("bane_enfeeble", "cast_point", "0.2", "虚弱前摇"),
        ("bane_enfeeble", "cast_range", "700/800/900/1000", "虚弱施法距离"),
        ("bane_brain_sap", "cast_point", "0.2", "蚀脑前摇"),
        ("bane_brain_sap", "cast_range", "625", "蚀脑施法距离"),
        ("bane_fiends_grip", "cast_point", "0.2", "魔爪前摇"),
        ("batrider_sticky_napalm", "cast_point", "0", "粘性燃油前摇"),
        ("batrider_sticky_napalm", "cast_range", "600", "粘性燃油施法距离"),
        ("batrider_flamebreak", "cast_point", "0.2", "烈焰破击前摇"),
        ("batrider_flaming_lasso", "cast_range", "200", "燃烧枷锁施法距离"),
        ("bounty_hunter_shuriken_toss", "cast_point", "0.3", "投掷飞镖前摇"),
        ("bounty_hunter_shuriken_toss", "speed", "1000", "投掷飞镖弹速"),
        ("bounty_hunter_jinada", "cast_point", "0", "忍术前摇"),
        ("bounty_hunter_track", "cast_range", "1000", "追踪术施法距离"),
        ("lone_druid_entangle", "cast_point", "0.3", "缠绕之根前摇"),
        ("lone_druid_entangle", "active_radius", "350", "缠绕之根主动半径"),
        ("lone_druid_savage_roar", "cast_point", "0.1", "野蛮咆哮前摇"),
    ]
    for key, field, want, why in _r261_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第261轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r257_base_checks = [
        ("slark_dark_pact", "cast_point", "0.001", "黑暗契约前摇"),
        ("slark_pounce", "pounce_speed", "933.33", "突袭跳跃速度"),
        ("slark_depth_shroud", "cast_range", "400", "深海护罩施法距离"),
        ("slark_shadow_dance", "activation_delay", "0.5", "暗影之舞启动延迟"),
        ("troll_warlord_whirling_axes_ranged", "cast_range", "950", "旋风飞斧远程施法距离"),
        ("troll_warlord_whirling_axes_ranged", "axe_width", "100", "旋风飞斧宽度"),
        ("earthshaker_fissure", "cast_range", "1600", "沟壑施法距离"),
        ("earthshaker_fissure", "fissure_radius", "225", "沟壑宽度"),
        ("phantom_assassin_stifling_dagger", "cast_point", "0.3", "窒碍短匕前摇"),
        ("phantom_assassin_stifling_dagger", "dagger_speed", "1200", "窒碍短匕弹速"),
        ("phantom_assassin_phantom_strike", "cast_range", "650/750/850/950", "幻影突袭施法距离"),
        ("terrorblade_reflection", "cast_range", "700", "倒影施法距离"),
        ("terrorblade_metamorphosis", "bonus_range", ["300", "350", "400", "450"], "魔化额外射程"),
        ("legion_commander_duel", "cast_range", "200", "决斗施法距离"),
        ("legion_commander_press_the_attack", "cast_range", "700", "强攻施法距离"),
        ("witch_doctor_maledict", "cast_range", "600", "巫蛊咒术施法距离"),
        ("witch_doctor_death_ward", "cast_point", "0.35", "死亡守卫前摇"),
        ("ursa_earthshock", "hop_height", "83", "震撼大地跳跃高度"),
        ("undying_soul_rip", "cast_range", "750", "噬魂施法距离"),
        ("undying_tombstone", "cast_point", "0.6", "墓碑前摇"),
        ("undying_bite", "cast_range", "400", "僵尸撕咬施法距离"),
        ("juggernaut_healing_ward", "cast_point", "0.3", "治疗守卫前摇"),
        ("juggernaut_omni_slash", "cast_point", "0.3", "无敌斩前摇"),
    ]
    for key, field, want, why in _r257_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第257轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r254_base_checks = [
        ("death_prophet_silence", "projectile_speed", "1750", "沉默魔法弹速"),
        ("death_prophet_spirit_siphon", "cast_range", "500", "吸魂巫术施法距离"),
        ("death_prophet_spirit_siphon", "charges", ["1", "2", "3", "4"], "吸魂巫术充能"),
        ("death_prophet_exorcism", "spirit_speed", "525", "驱使恶灵鬼魂速度"),
        ("juggernaut_healing_ward", "move_speed", "325", "治疗守卫移速"),
        ("juggernaut_healing_ward", "cast_range", "350", "治疗守卫施法距离"),
        ("juggernaut_omni_slash", "cast_range", "450", "无敌斩施法距离"),
        ("lion_voodoo", "cast_range", "575/600/625/650", "妖术施法距离"),
        ("lion_mana_drain", "channel_time", "5.1", "法力吸取引导时长"),
        ("lion_finger_of_death", "cast_range", "900", "死亡之指施法距离"),
        ("lion_finger_of_death", "damage_delay", "0.25", "死亡之指伤害延迟"),
        ("rattletrap_power_cogs", "mana_burn_as_damage_pct", "50%", "齿轮烧蓝转伤害"),
        ("rattletrap_rocket_flare", "projectile_vision_radius", "250", "照明火箭弹道视野"),
        ("rattletrap_rocket_flare", "duration", "6", "照明火箭视野持续"),
        ("rattletrap_hookshot", "cast_range", "2000/2500/3000", "发射钩爪施法距离"),
        ("rattletrap_hookshot", "speed", "4000/5000/6000", "发射钩爪弹速"),
        ("rattletrap_jetpack", "turn_rate", "75", "喷气背包转向"),
        ("doom_bringer_devour", "cast_range", "300", "吞噬施法距离"),
        ("doom_bringer_doom", "cast_range", "400", "末日施法距离"),
        ("doom_bringer_lvl_pain", "bonus_at_level_pct", "66%", "等级？痛苦强化"),
        ("jakiro_ice_path", "cast_range", "1100", "冰封路径施法距离"),
        ("jakiro_macropyre", "cast_range", "1400", "烈焰焚身施法距离"),
        ("skywrath_mage_arcane_bolt", "bolt_vision", "325", "奥法鹰隼弹道视野"),
        ("skywrath_mage_ancient_seal", "cast_range", "700/750/800/850", "上古封印施法距离"),
        ("skeleton_king_hellfire_blast", "blast_speed", "1200", "冥火爆击弹速"),
        ("skeleton_king_hellfire_blast", "cast_range", "525", "冥火爆击施法距离"),
        ("skeleton_king_bone_guard", "skeleton_bonus_hero_damage", ["24", "28", "32", "36"], "白骨护卫对英雄加伤应为平伤"),
        ("arc_warden_flux", "cast_range", "625/700/775/850", "乱流施法距离"),
        ("arc_warden_spark_wraith", "cast_range", "2000", "闪光幽魂施法距离"),
        ("arc_warden_tempest_double", "cast_range", "700", "风暴双雄施法距离"),
        ("lycan_howl", "radius", "2000", "嗥叫半径"),
        ("lycan_wolf_bite", "cast_range", "300", "饿狼撕咬施法距离"),
        ("jakiro_double_trouble", "second_attack_delay", "0.2", "天生一对第二击延迟"),
    ]
    for key, field, want, why in _r254_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第254轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    if ability_base:
        _r254_ov = ability_base.get("meta", {}).get("patch_overrides", {})
        if "fields_count" in _r254_ov:
            err("ability_base.json: patch_overrides 不应含 fields_count")
        if len(_r254_ov.get("fields") or []) < 836:
            err("ability_base.json: patch_overrides.fields 少于 836")
        _r255_field_needles = [
            "treant_natures_guise.attrib.grace_time = 2.75",
            "treant_natures_guise.attrib.radius = 200",
            "bounty_hunter_big_game_hunter.attrib.kill_assist_gold_bonus_percent = 20%",
            "ember_spirit_sleight_of_fist.cast_range = 650",
            "tusk_ice_shards.cast_point = 0.1",
            "tusk_ice_shards.cast_range = 1400",
            "clinkz_wind_walk.attrib.fade_time = 0.6",
            "clinkz_wind_walk.attrib.skeleton_building_damage_reduction = 75%",
            "spectre_shadow_step.cast_range = 1000",
            "alchemist_berserk_potion.cast_range = 800",
            "mars_spear.attrib.spear_speed = 1400",
            "mars_spear.attrib.spear_width = 125",
            "silencer_curse_of_the_silent.cast_range = 850",
            "silencer_curse_of_the_silent.cast_point = 0.3",
            "bane_nightmare.cast_range = 550/600/650/700",
            "bane_nightmare.cast_point = 0.4",
        ]
        _r255_fields = _r254_ov.get("fields") or []
        _r255_missing = [s for s in _r255_field_needles if s not in _r255_fields]
        if _r255_missing:
            err(f"ability_base.json: patch_overrides 缺少第255轮字段 {_r255_missing}")
        _r256_field_needles = [
            "elder_titan_echo_stomp.cast_range = 500",
            "elder_titan_echo_stomp.cast_point = 0.4",
            "elder_titan_earth_splitter.attrib.speed = 1100",
            "drow_ranger_wave_of_silence.cast_range = 900",
            "drow_ranger_multishot.attrib.arrow_range_base = 475",
            "nyx_assassin_impale.attrib.width = 140",
            "nyx_assassin_vendetta.attrib.bonus_damage = ['300', '400', '500']",
            "puck_illusory_orb.attrib.orb_vision = 450",
            "puck_dream_coil.cast_range = 750",
            "medusa_split_shot.attrib.split_shot_bonus_range = 150",
            "medusa_gorgon_grasp.attrib.volley_spread_pct = 170%",
            "obsidian_destroyer_astral_imprisonment.cast_range = 650",
            "pudge_meat_hook.cast_point = 0.3",
            "abaddon_death_coil.cast_range = 625",
            "abaddon_death_coil.attrib.missile_speed = 1300",
            "abaddon_aphotic_shield.cast_range = 550",
            "bloodseeker_blood_bath.cast_range = 1500",
            "bloodseeker_rupture.cast_range = 800",
            "death_prophet_silence.cast_range = 900",
            "death_prophet_spirit_siphon.cast_point = 0.1",
            "death_prophet_witchcraft.attrib.spirit_speed = 650",
        ]
        _r256_fields = _r254_ov.get("fields") or []
        _r256_missing = [s for s in _r256_field_needles if s not in _r256_fields]
        if _r256_missing:
            err(f"ability_base.json: patch_overrides 缺少第256轮字段 {_r256_missing}")
        _r257_field_needles = [
            "slark_dark_pact.cast_point = 0.001",
            "slark_pounce.attrib.pounce_speed = 933.33",
            "slark_depth_shroud.cast_range = 400",
            "slark_shadow_dance.attrib.activation_delay = 0.5",
            "troll_warlord_whirling_axes_ranged.cast_range = 950",
            "troll_warlord_whirling_axes_ranged.attrib.axe_width = 100",
            "earthshaker_fissure.cast_range = 1600",
            "earthshaker_fissure.attrib.fissure_radius = 225",
            "phantom_assassin_stifling_dagger.cast_point = 0.3",
            "phantom_assassin_stifling_dagger.attrib.dagger_speed = 1200",
            "phantom_assassin_phantom_strike.cast_range = 650/750/850/950",
            "terrorblade_reflection.cast_range = 700",
            "terrorblade_metamorphosis.attrib.bonus_range = ['300', '350', '400', '450']",
            "legion_commander_duel.cast_range = 200",
            "witch_doctor_maledict.cast_range = 600",
            "witch_doctor_death_ward.cast_point = 0.35",
            "ursa_earthshock.attrib.hop_height = 83",
            "undying_soul_rip.cast_range = 750",
            "undying_tombstone.cast_point = 0.6",
            "undying_bite.cast_range = 400",
            "juggernaut_healing_ward.cast_point = 0.3",
            "juggernaut_omni_slash.cast_point = 0.3",
        ]
        _r257_fields = _r254_ov.get("fields") or []
        _r257_missing = [s for s in _r257_field_needles if s not in _r257_fields]
        if _r257_missing:
            err(f"ability_base.json: patch_overrides 缺少第257轮字段 {_r257_missing}")

        _r258_field_needles = [
            "mirana_arrow.attrib.scepter_radius = 500",
            "mirana_arrow.attrib.scepter_starstorm_target_pct = 75%",
            "mirana_leap.attrib.leap_bonus_duration = 5",
            "mirana_celestial_quiver.attrib.quiver_restore = 3",
            "alchemist_acid_spray.cast_range = 900",
            "alchemist_unstable_concoction.attrib.brew_explosion = 5.5",
            "alchemist_corrosive_weaponry.attrib.stacks_per_attack = 2",
            "centaur_double_edge.cast_range = 175",
            "centaur_double_edge.attrib.radius = 220",
            "centaur_work_horse.attrib.melee_attack_range = 200",
            "centaur_work_horse.attrib.air_duration = 0.5",
            "dawnbreaker_fire_wreath.cast_point = 0.1",
            "dawnbreaker_fire_wreath.attrib.total_attacks = 3",
            "dawnbreaker_solar_guardian.attrib.channel_time = 1.7",
            "shadow_shaman_ether_shock.cast_range = 600",
            "shadow_shaman_mass_serpent_ward.attrib.ward_count = 10",
            "shadow_shaman_urnaconda.attrib.speed = 1000",
            "windrunner_shackleshot.attrib.shackle_distance = 575",
            "windrunner_shackleshot.attrib.arrow_speed = 1650",
            "antimage_blink.attrib.empowered_mana_break_duration = 5",
            "marci_bodyguard.attrib.max_partner_penalty = 75%",
            "dazzle_poison_touch.cast_range = 500/600/700/800",
            "dazzle_shadow_wave.attrib.max_targets = ['3', '4', '5', '6']",
            "lina_light_strike_array.cast_range = 700",
            "lina_laguna_blade.attrib.damage_delay = 0.25",
        ]
        _r258_fields = _r254_ov.get("fields") or []
        _r258_missing = [s for s in _r258_field_needles if s not in _r258_fields]
        if _r258_missing:
            err(f"ability_base.json: patch_overrides 缺少第258轮字段 {_r258_missing}")

        _r259_field_needles = [
            "omniknight_purification.cast_point = 0.2",
            "omniknight_martyr.cast_point = 0.3",
            "omniknight_martyr.cast_range = 700",
            "omniknight_guardian_angel.cast_point = 0.4",
            "phantom_lancer_spirit_lance.cast_point = 0.3",
            "phantom_lancer_doppelwalk.cast_point = 0.1",
            "broodmother_spin_web.cast_point = 0.4",
            "broodmother_spawn_spiderlings.cast_point = 0.2",
            "broodmother_spawn_spiderlings.attrib.buff_duration = 20",
            "broodmother_insatiable_hunger.cast_point = 0.2",
            "broodmother_sticky_snare.cast_point = 0.2",
            "necrolyte_death_seeker.cast_point = 0.2",
            "necrolyte_reapers_scythe.cast_point = 0.45",
            "night_stalker_void.cast_point = 0.3",
            "night_stalker_midnight_feast.cast_range = 125",
            "night_stalker_darkness.cast_point = 0.3",
            "razor_static_link.cast_point = 0.3",
            "razor_static_link.cast_range = 550",
            "razor_plasma_field.attrib.total_ability_time = 2.2",
            "riki_smoke_screen.cast_point = 0.2",
            "riki_blink_strike.cast_point = 0.3",
            "riki_tricks_of_the_trade.cast_point = 0.3",
            "riki_innate_backstab.attrib.ally_multiplier = 30%",
            "riki_innate_backstab.attrib.backstab_angle = 105",
            "weaver_the_swarm.cast_point = 0.3",
            "weaver_the_swarm.attrib.speed = 750",
            "weaver_the_swarm.attrib.spawn_radius = 300",
            "weaver_geminate_attack.attrib.delay = 0.25",
            "magnataur_shockwave.cast_point = 0.3",
            "magnataur_empower.cast_point = 0.3",
            "magnataur_skewer.cast_point = 0.3",
            "magnataur_reverse_polarity.cast_range = 410",
            "magnataur_reverse_polarity.cast_point = 0.3",
            "mars_spear.cast_point = 0.25",
            "mars_gods_rebuke.cast_point = 0.2",
            "mars_arena_of_blood.cast_point = 0.2",
            "mars_arena_of_blood.cast_range = 400",
            "mars_bulwark.attrib.redirect_chance = 70%",
        ]
        _r259_fields = _r254_ov.get("fields") or []
        _r259_missing = [s for s in _r259_field_needles if s not in _r259_fields]
        if _r259_missing:
            err(f"ability_base.json: patch_overrides 缺少第259轮字段 {_r259_missing}")
        _r260_field_needles = [
            "queenofpain_shadow_strike.cast_point = 0.3",
            "queenofpain_blink.cast_point = 0.33",
            "queenofpain_sonic_wave.cast_point = 0.452",
            "tiny_avalanche.attrib.radius = 325/340/355/370",
            "tiny_toss.cast_range = 800/900/1000/1100",
            "tiny_tree_grab.cast_point = 0.2",
            "tiny_grow.attrib.bonus_armor = 5/10/15",
            "tusk_snowball.cast_point = 0.1",
            "tusk_snowball.cast_range = 1150",
            "tusk_snowball.attrib.stun_duration_bonus = 0.2",
            "tusk_walrus_punch.cast_range = 150",
            "tusk_tag_team.cast_point = 0",
            "chaos_knight_chaos_bolt.cast_point = 0.4",
            "chaos_knight_chaos_bolt.cast_range = 600",
            "chaos_knight_reality_rift.cast_point = 0.25",
            "chaos_knight_phantasm.cast_point = 0.4",
            "doom_bringer_scorched_earth.cast_point = 0",
            "doom_bringer_scorched_earth.attrib.radius = 666",
            "doom_bringer_infernal_blade.cast_point = 0",
            "doom_bringer_infernal_blade.cast_range = 200",
            "ember_spirit_searing_chains.cast_point = 0",
            "ember_spirit_searing_chains.cast_range = 400",
            "ember_spirit_sleight_of_fist.cast_point = 0",
            "ember_spirit_activate_fire_remnant.cast_point = 0.2",
            "sandking_sand_storm.attrib.fade_delay = 0.7",
            "sandking_scorpion_strike.cast_point = 0.4",
            "sandking_burrowstrike.cast_point = 0",
            "void_spirit_aether_remnant.cast_point = 0",
            "void_spirit_aether_remnant.cast_range = 850",
            "void_spirit_dissimilate.cast_point = 0.3",
            "void_spirit_astral_step.cast_point = 0.2",
            "rattletrap_power_cogs.cast_point = 0.2",
            "rattletrap_rocket_flare.cast_point = 0.3",
            "rattletrap_hookshot.cast_point = 0.3",
            "jakiro_dual_breath.cast_point = 0.35",
            "jakiro_dual_breath.cast_range = 850",
            "jakiro_macropyre.cast_point = 0.4",
            "jakiro_macropyre.attrib.path_width = 500",
        ]
        _r260_fields = _r254_ov.get("fields") or []
        _r260_missing = [s for s in _r260_field_needles if s not in _r260_fields]
        if _r260_missing:
            err(f"ability_base.json: patch_overrides 缺少第260轮字段 {_r260_missing}")
    _r261_field_needles = [
        "lion_voodoo.cast_point = 0",
        "lion_mana_drain.cast_point = 0.3",
        "lion_finger_of_death.cast_point = 0.3",
        "luna_lucent_beam.cast_point = 0.4",
        "luna_lucent_beam.cast_range = 800",
        "luna_eclipse.cast_point = 0.5",
        "phoenix_icarus_dive.cast_point = 0.2",
        "phoenix_fire_spirits.cast_range = 1400",
        "phoenix_sun_ray.cast_point = 0.01",
        "phoenix_supernova.cast_point = 0.01",
        "rubick_telekinesis.cast_point = 0.1",
        "rubick_fade_bolt.cast_point = 0.1",
        "rubick_fade_bolt.attrib.radius = 440",
        "rubick_spell_steal.cast_point = 0.1",
        "nevermore_shadowraze1.cast_point = 0.55",
        "nevermore_shadowraze1.attrib.shadowraze_radius = 250",
        "nevermore_requiem.cast_point = 1.67",
        "nevermore_requiem.attrib.max_soul_release = 20",
        "arc_warden_flux.cast_point = 0.3",
        "arc_warden_flux.attrib.search_radius = 225",
        "arc_warden_magnetic_field.cast_point = 0.3",
        "arc_warden_magnetic_field.cast_range = 900",
        "bane_enfeeble.cast_point = 0.2",
        "bane_enfeeble.cast_range = 700/800/900/1000",
        "bane_brain_sap.cast_point = 0.2",
        "bane_brain_sap.cast_range = 625",
        "bane_fiends_grip.cast_point = 0.2",
        "batrider_sticky_napalm.cast_point = 0",
        "batrider_sticky_napalm.cast_range = 600",
        "batrider_flamebreak.cast_point = 0.2",
        "batrider_flaming_lasso.cast_range = 200",
        "bounty_hunter_shuriken_toss.cast_point = 0.3",
        "bounty_hunter_shuriken_toss.attrib.speed = 1000",
        "bounty_hunter_jinada.cast_point = 0",
        "bounty_hunter_track.cast_range = 1000",
        "lone_druid_entangle.cast_point = 0.3",
        "lone_druid_entangle.attrib.active_radius = 350",
        "lone_druid_savage_roar.cast_point = 0.1",
    ]
    _r261_fields = _r254_ov.get("fields") or []
    _r261_missing = [s for s in _r261_field_needles if s not in _r261_fields]
    if _r261_missing:
        err(f"ability_base.json: patch_overrides 缺少第261轮字段 {_r261_missing}")

    # ---- 第262轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r262_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r262_notes = {
            "spectre": ["0.3 前摇"],
            "vengeful-spirit": ["0.3 前摇"],
            "bristleback": ["0 前摇"],
            "jakiro": ["0.4 前摇"],
            "legion-commander": ["决斗 0.3 秒前摇", "强攻 0.2 秒"],
            "primal-beast": ["0.25 前摇"],
            "pudge": ["0.3 前摇"],
            "razor": ["0.3 前摇"],
            "weaver": ["0.3 秒前摇"],
            "wraith-king": ["0.35 前摇"],
        }
        for hid, needles in _r262_notes.items():
            obj = _r262_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第262轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第262轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 397 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 397~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r262_names = {
            "spectre": "幽鬼",
            "vengeful-spirit": "复仇之魂",
            "bristleback": "钢背兽",
            "jakiro": "杰奇洛",
            "legion-commander": "军团指挥官",
            "primal-beast": "原始兽",
            "pudge": "帕吉",
            "razor": "雷泽",
            "weaver": "编织者",
            "wraith-king": "冥魂大帝",
        }
        for hid, want in _r262_names.items():
            obj = _r262_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r262_base_checks = [
        ("spectre_spectral_dagger", "cast_point", "0.3", "幽鬼之刃前摇"),
        ("spectre_spectral_dagger", "cast_range", "1800", "幽鬼之刃施法距离"),
        ("spectre_spectral_dagger", "dagger_radius", "125", "幽鬼之刃判定半径"),
        ("spectre_shadow_step", "cast_point", "0.3", "如影随形前摇"),
        ("spectre_haunt", "cast_point", "0.3", "鬼影重重前摇"),
        ("vengefulspirit_magic_missile", "cast_point", "0.3", "魔法箭前摇"),
        ("vengefulspirit_magic_missile", "speed", "1350", "魔法箭弹速"),
        ("vengefulspirit_wave_of_terror", "cast_point", "0.3", "恐怖波动前摇"),
        ("vengefulspirit_wave_of_terror", "cast_range", "1400", "恐怖波动施法距离"),
        ("vengefulspirit_wave_of_terror", "speed", "2000", "恐怖波动波速"),
        ("vengefulspirit_wave_of_terror", "vision_aoe", "350", "恐怖波动路径视野半径"),
        ("vengefulspirit_nether_swap", "cast_point", "0.4", "移形换位前摇"),
        ("bristleback_viscous_nasal_goo", "cast_point", "0.3", "粘稠鼻液前摇"),
        ("bristleback_viscous_nasal_goo", "cast_range", "650", "粘稠鼻液施法距离"),
        ("bristleback_viscous_nasal_goo", "goo_duration", "5", "粘稠鼻液持续"),
        ("bristleback_hairball", "cast_point", "0.1", "毛团前摇"),
        ("bristleback_hairball", "cast_range", "750", "毛团施法距离"),
        ("bristleback_quill_spray", "cast_point", "0", "刺针扫射前摇"),
        ("primal_beast_rock_throw", "cast_point", "0.25", "砸前摇"),
        ("primal_beast_rock_throw", "cast_range", "1800", "砸施法距离"),
        ("primal_beast_pulverize", "cast_point", "0.25", "捶前摇"),
        ("primal_beast_pulverize", "cast_range", "200", "捶施法距离"),
        ("primal_beast_pulverize", "channel_time", "2.3", "捶引导时长"),
        ("weaver_time_lapse", "cast_point", "0.3", "时光倒流前摇"),
        ("skeleton_king_hellfire_blast", "cast_point", "0.35", "冥火爆击前摇"),
        ("skeleton_king_bone_guard", "cast_point", "0.1", "白骨护卫前摇"),
    ]
    for key, field, want, why in _r262_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第262轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r262_field_needles = [
        "spectre_spectral_dagger.cast_point = 0.3",
        "spectre_spectral_dagger.cast_range = 1800",
        "spectre_spectral_dagger.attrib.dagger_radius = 125",
        "spectre_shadow_step.cast_point = 0.3",
        "spectre_haunt.cast_point = 0.3",
        "vengefulspirit_magic_missile.cast_point = 0.3",
        "vengefulspirit_magic_missile.attrib.speed = 1350",
        "vengefulspirit_wave_of_terror.cast_point = 0.3",
        "vengefulspirit_wave_of_terror.cast_range = 1400",
        "vengefulspirit_wave_of_terror.attrib.speed = 2000",
        "vengefulspirit_wave_of_terror.attrib.vision_aoe = 350",
        "vengefulspirit_nether_swap.cast_point = 0.4",
        "bristleback_viscous_nasal_goo.cast_point = 0.3",
        "bristleback_viscous_nasal_goo.cast_range = 650",
        "bristleback_viscous_nasal_goo.attrib.goo_duration = 5",
        "bristleback_hairball.cast_point = 0.1",
        "bristleback_hairball.cast_range = 750",
        "bristleback_quill_spray.cast_point = 0",
        "primal_beast_rock_throw.cast_point = 0.25",
        "primal_beast_rock_throw.cast_range = 1800",
        "primal_beast_pulverize.cast_point = 0.25",
        "primal_beast_pulverize.cast_range = 200",
        "primal_beast_pulverize.attrib.channel_time = 2.3",
        "weaver_time_lapse.cast_point = 0.3",
        "skeleton_king_hellfire_blast.cast_point = 0.35",
        "skeleton_king_bone_guard.cast_point = 0.1",
    ]
    _r262_fields = _r254_ov.get("fields") or []
    _r262_missing = [s for s in _r262_field_needles if s not in _r262_fields]
    if _r262_missing:
        err(f"ability_base.json: patch_overrides 缺少第262轮字段 {_r262_missing}")

    # ---- 第263轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r263_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r263_notes = {
            "abaddon": ["0.5 秒一跳"],
            "centaur-warrunner": ["断距 600"],
            "clinkz": ["死亡契约 0.2 秒前摇"],
            "techies": ["地雷 0 前摇"],
            "ursa": ["大地 0 前摇"],
            "void-spirit": ["275 圈"],
            "gyrocopter": ["飞弹前摇0.3"],
            "leshrac": ["裂地0.7前摇"],
            "sand-king": ["腐尸毒 2.5%"],
            "silencer": ["全领域静默 300/450/600 蓝"],
        }
        for hid, needles in _r263_notes.items():
            obj = _r263_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第263轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第263轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 397 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 397~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r263_names = {
            "abaddon": "亚巴顿",
            "centaur-warrunner": "半人马战行者",
            "clinkz": "克林克兹",
            "techies": "工程师",
            "ursa": "熊战士",
            "void-spirit": "虚无之灵",
            "gyrocopter": "矮人直升机",
            "leshrac": "拉席克",
            "sand-king": "沙王",
            "silencer": "沉默术士",
        }
        for hid, want in _r263_names.items():
            obj = _r263_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r263_base_checks = [
        ("centaur_work_horse", "break_distance", "600", "马到成功断距"),
        ("clinkz_death_pact", "cast_point", "0.2", "死亡契约前摇"),
        ("clinkz_death_pact", "cast_range", "700", "死亡契约施法距离"),
        ("techies_land_mines", "cast_point", "0", "感应地雷前摇"),
        ("techies_land_mines", "cast_range", "450", "感应地雷施法距离"),
        ("ursa_earthshock", "cast_point", "0", "震撼大地前摇"),
        ("void_spirit_dissimilate", "damage_radius", "275", "异化伤害半径"),
        ("gyrocopter_call_down", "cast_point", "0.3", "召唤飞弹前摇"),
        ("gyrocopter_call_down", "cast_range", "1000", "召唤飞弹施法距离"),
        ("leshrac_split_earth", "cast_point", "0.7", "撕裂大地前摇"),
        ("leshrac_split_earth", "cast_range", "650", "撕裂大地施法距离"),
        ("silencer_global_silence", "cast_point", "0.3", "全领域静默前摇"),
        ("silencer_last_word", "cast_point", "0.3", "遗言前摇"),
        ("sandking_burrowstrike", "burrow_anim_time", "0.52", "掘地穿刺动画时间"),
        ("sandking_burrowstrike", "burrow_speed", "2000", "掘地穿刺弹速"),
    ]
    for key, field, want, why in _r263_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第263轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r263_field_needles = [
        "centaur_work_horse.attrib.break_distance = 600",
        "clinkz_death_pact.cast_point = 0.2",
        "clinkz_death_pact.cast_range = 700",
        "techies_land_mines.cast_point = 0",
        "techies_land_mines.cast_range = 450",
        "ursa_earthshock.cast_point = 0",
        "void_spirit_dissimilate.attrib.damage_radius = 275",
        "gyrocopter_call_down.cast_point = 0.3",
        "gyrocopter_call_down.cast_range = 1000",
        "leshrac_split_earth.cast_point = 0.7",
        "leshrac_split_earth.cast_range = 650",
        "silencer_global_silence.cast_point = 0.3",
        "silencer_last_word.cast_point = 0.3",
        "sandking_burrowstrike.attrib.burrow_anim_time = 0.52",
        "sandking_burrowstrike.attrib.burrow_speed = 2000",
    ]
    _r263_fields = _r254_ov.get("fields") or []
    _r263_missing = [s for s in _r263_field_needles if s not in _r263_fields]
    if _r263_missing:
        err(f"ability_base.json: patch_overrides 缺少第263轮字段 {_r263_missing}")


    # ---- 第264轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r264_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r264_notes = {
            "witch-doctor": ["药剂 1200 弹速、0.2 前摇"],
            "bloodseeker": ["离场 4 秒"],
            "dazzle": ["900施法/0.3前摇"],
            "doom": ["300施法/0.3前摇"],
            "nyx-assassin": ["钻地1.5秒前摇"],
            "pangolier": ["撞墙停顿", "1.2 秒晕"],
            "skywrath-mage": ["鹰隼0.1前摇"],
            "chaos-knight": ["0.4 秒前摇", "0.25 秒前摇"],
            "luna": ["轨道半径225"],
            "mirana": ["每飞 150 距离 +0.5 秒眩晕/+14 伤害", "群星0.4/暗面0.5前摇"],
        }
        for hid, needles in _r264_notes.items():
            obj = _r264_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第264轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第264轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 399 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 399~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        if "神杖钻地" in ((_r264_heroes.get("nyx-assassin") or {}).get("coach_note") or ""):
            err("heroes.json: nyx-assassin.coach_note 仍残留「神杖钻地」")
        _r264_names = {
            "witch-doctor": "巫医",
            "bloodseeker": "血魔",
            "dazzle": "戴泽",
            "doom": "末日使者",
            "nyx-assassin": "司夜刺客",
            "pangolier": "石鳞剑士",
            "skywrath-mage": "天怒法师",
            "chaos-knight": "混沌骑士",
            "luna": "露娜",
            "mirana": "米拉娜",
        }
        for hid, want in _r264_names.items():
            obj = _r264_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r264_base_checks = [
        ("witch_doctor_paralyzing_cask", "bounce_delay", "0.1", "麻痹药剂弹跳间隔"),
        ("witch_doctor_death_ward", "attack_interval", "0.22", "死亡守卫攻击间隔"),
        ("bloodseeker_thirst", "linger_duration", "4", "焦渴离场延续"),
        ("bloodseeker_sanguivore", "base_heal", "30", "食血动物基础治疗"),
        ("dazzle_poison_touch", "end_distance", ["600", "700", "800", "900"], "剧毒之触末端距离"),
        ("dazzle_shallow_grave", "cast_point", "0.3", "薄葬前摇"),
        ("doom_bringer_devour", "cast_point", "0.3", "吞噬前摇"),
        ("doom_bringer_lvl_pain", "bonus_damage_pct_base", "10%", "等级？痛苦转化比例"),
        ("nyx_assassin_impale", "cast_point", "0.3", "穿刺前摇"),
        ("nyx_assassin_burrow", "cast_point", "1.5", "钻地前摇"),
        ("pangolier_gyroshell", "cast_point", "1.2", "地雷滚滚前摇"),
        ("skywrath_mage_arcane_bolt", "cast_point", "0.1", "奥法鹰隼前摇"),
        ("skywrath_mage_mystic_flare", "cast_point", "0.1", "神秘之耀前摇"),
        ("chaos_knight_phantasm", "invuln_duration", "0.5", "混沌之军无敌时间"),
        ("luna_lunar_orbit", "rotating_glaives_movement_radius", "225", "环月轨道半径"),
        ("mirana_arrow", "arrow_max_stunrange", "1500", "月神之箭最大眩晕距离"),
        ("mirana_invis", "cast_point", "0.5", "月之暗面前摇"),
        ("mirana_leap", "cast_point", "0", "跳跃前摇"),
    ]
    for key, field, want, why in _r264_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第264轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r264_field_needles = [
        "witch_doctor_paralyzing_cask.attrib.bounce_delay = 0.1",
        "witch_doctor_death_ward.attrib.attack_interval = 0.22",
        "bloodseeker_thirst.attrib.linger_duration = 4",
        "bloodseeker_sanguivore.attrib.base_heal = 30",
        "dazzle_poison_touch.attrib.end_distance = 600/700/800/900",
        "dazzle_shallow_grave.cast_point = 0.3",
        "doom_bringer_lvl_pain.attrib.bonus_damage_pct_base = 10%",
        "nyx_assassin_impale.cast_point = 0.3",
        "nyx_assassin_burrow.cast_point = 1.5",
        "pangolier_gyroshell.cast_point = 1.2",
        "skywrath_mage_arcane_bolt.cast_point = 0.1",
        "skywrath_mage_mystic_flare.cast_point = 0.1",
        "chaos_knight_phantasm.attrib.invuln_duration = 0.5",
        "luna_lunar_orbit.attrib.rotating_glaives_movement_radius = 225",
        "mirana_arrow.attrib.arrow_max_stunrange = 1500",
        "mirana_invis.cast_point = 0.5",
        "mirana_leap.cast_point = 0",
    ]
    _r264_fields = _r254_ov.get("fields") or []
    _r264_missing = [s for s in _r264_field_needles if s not in _r264_fields]
    if _r264_missing:
        err(f"ability_base.json: patch_overrides 缺少第264轮字段 {_r264_missing}")


    # ---- 第265轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r265_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r265_notes = {
            "naga-siren": ["镜像0.4前摇", "3 个幻象"],
            "sven": ["风暴之拳0.2前摇"],
            "storm-spirit": ["球状闪电0.3前摇"],
            "tusk": ["酒友0.1前摇"],
            "natures-prophet": ["传送 3 秒前摇"],
            "bane": ["魔爪0.2前摇"],
            "bristleback": ["毛团0.1前摇", "自动刺针0.1秒"],
            "clockwerk": ["0.3 前摇/2000~3000 施法", "火箭+35%"],
            "drow-ranger": ["狂风 0.25 秒前摇", "250 宽"],
            "earthshaker": ["强化图腾 0.5 秒前摇"],
        }
        for hid, needles in _r265_notes.items():
            obj = _r265_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第265轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第265轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 399 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 399~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r265_names = {
            "naga-siren": "娜迦海妖",
            "sven": "斯温",
            "storm-spirit": "风暴之灵",
            "tusk": "巨牙海民",
            "natures-prophet": "先知",
            "bane": "祸乱之源",
            "bristleback": "钢背兽",
            "clockwerk": "发条技师",
            "drow-ranger": "卓尔游侠",
            "earthshaker": "撼地者",
        }
        for hid, want in _r265_names.items():
            obj = _r265_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r265_base_checks = [
        ("naga_siren_mirror_image", "cast_point", "0.4", "镜像前摇"),
        ("sven_storm_bolt", "cast_point", "0.2", "风暴之拳前摇"),
        ("storm_spirit_ball_lightning", "cast_point", "0.3", "球状闪电前摇"),
        ("tusk_drinking_buddies", "cast_point", "0.1", "酒友前摇"),
        ("furion_teleportation", "cast_point", "3", "传送前摇"),
        ("bane_fiends_grip", "cast_range", "625", "魔爪施法距离"),
        ("bristleback_bristleback", "quill_release_interval", "0.1", "自动刺针间隔"),
        ("rattletrap_overclocking", "rocket_flare_damage_pct", "35%", "超速火箭伤害"),
        ("drow_ranger_marksmanship", "disable_range", "300", "射手天赋失效距离"),
        ("earthshaker_echo_slam", "echo_slam_echo_search_range", "700", "回音搜索范围"),
    ]
    for key, field, want, why in _r265_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第265轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r265_field_needles = [
        "naga_siren_mirror_image.cast_point = 0.4",
        "sven_storm_bolt.cast_point = 0.2",
        "storm_spirit_ball_lightning.cast_point = 0.3",
        "tusk_drinking_buddies.cast_point = 0.1",
        "furion_teleportation.cast_point = 3",
        "bane_fiends_grip.cast_range = 625",
        "bristleback_bristleback.attrib.quill_release_interval = 0.1",
        "rattletrap_overclocking.attrib.rocket_flare_damage_pct = 35%",
        "drow_ranger_marksmanship.attrib.disable_range = 300",
        "earthshaker_echo_slam.attrib.echo_slam_echo_search_range = 700",
    ]
    _r265_fields = _r254_ov.get("fields") or []
    _r265_missing = [s for s in _r265_field_needles if s not in _r265_fields]
    if _r265_missing:
        err(f"ability_base.json: patch_overrides 缺少第265轮字段 {_r265_missing}")

    # ---- 第266轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r266_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r266_notes = {
            "juggernaut": ["攻速×1.4 倍"],
            "slark": ["能量转移持续 10 秒后消失"],
            "queen-of-pain": ["尖叫 900 弹速"],
            "night-stalker": ["虚空 525 施法"],
            "rubick": ["窃法弹速 1500"],
            "treant-protector": ["活体护甲 0.3 前摇"],
            "riki": ["每击随机 2 目标"],
            "outworld-destroyer": ["奥术天球施法 450"],
            "tiny": ["滞空 1.1 秒"],
            "phoenix": ["每只精灵可持续 20 秒"],
        }
        for hid, needles in _r266_notes.items():
            obj = _r266_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第266轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第266轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 399 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 399~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r266_names = {
            "juggernaut": "主宰",
            "slark": "斯拉克",
            "queen-of-pain": "痛苦女王",
            "night-stalker": "暗夜魔王",
            "rubick": "拉比克",
            "treant-protector": "树精卫士",
            "riki": "力丸",
            "outworld-destroyer": "殁境神蚀者",
            "tiny": "小小",
            "phoenix": "凤凰",
        }
        for hid, want in _r266_names.items():
            obj = _r266_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r266_base_checks = [
        ("juggernaut_omni_slash", "attack_rate_multiplier", "1.4", "无敌斩攻速倍率"),
        ("slark_essence_shift", "duration", "10", "能量转移持续时间"),
        ("queenofpain_scream_of_pain", "projectile_speed", "900", "痛苦尖叫弹速"),
        ("night_stalker_void", "cast_range", "525", "虚空施法距离"),
        ("rubick_spell_steal", "projectile_speed", "1500", "技能窃取弹速"),
        ("treant_living_armor", "cast_point", "0.3", "活体护甲前摇"),
        ("riki_tricks_of_the_trade", "interval_targets", "2", "绝杀每击目标数"),
        ("obsidian_destroyer_arcane_orb", "cast_range", "450", "奥术天球施法距离"),
        ("tiny_toss", "duration", "1.1", "投掷滞空"),
        ("phoenix_fire_spirits", "spirit_duration", "20", "烈火精灵持续"),
    ]
    for key, field, want, why in _r266_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第266轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r266_field_needles = [
        "juggernaut_omni_slash.attrib.attack_rate_multiplier = 1.4",
        "slark_essence_shift.attrib.duration = 10",
        "queenofpain_scream_of_pain.attrib.projectile_speed = 900",
        "night_stalker_void.cast_range = 525",
        "rubick_spell_steal.attrib.projectile_speed = 1500",
        "treant_living_armor.cast_point = 0.3",
        "riki_tricks_of_the_trade.attrib.interval_targets = 2",
        "obsidian_destroyer_arcane_orb.cast_range = 450",
        "tiny_toss.attrib.duration = 1.1",
        "phoenix_fire_spirits.attrib.spirit_duration = 20",
    ]
    _r266_fields = _r254_ov.get("fields") or []
    _r266_missing = [s for s in _r266_field_needles if s not in _r266_fields]
    if _r266_missing:
        err(f"ability_base.json: patch_overrides 缺少第266轮字段 {_r266_missing}")


    # ---- 第267轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r267_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r267_notes = {
            "ember-spirit": ["每秒 100 伤害", "0.5 秒一跳"],
            "lion": ["空蓝再 +15%"],
            "spectre": ["宽 175"],
            "medusa": ["自身+50%移速"],
            "terrorblade": ["物品效能 25%"],
            "luna": ["0.5 前摇"],
            "shadow-fiend": ["魂波 125~300 宽"],
            "void-spirit": ["900 弹速"],
            "slardar": ["100 宽"],
            "doom": ["焦土瞬发"],
        }
        for hid, needles in _r267_notes.items():
            obj = _r267_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第267轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第267轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 399 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 399~400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r267_names = {
            "ember-spirit": "灰烬之灵",
            "lion": "莱恩",
            "spectre": "幽鬼",
            "medusa": "美杜莎",
            "terrorblade": "恐怖利刃",
            "luna": "露娜",
            "shadow-fiend": "影魔",
            "void-spirit": "虚无之灵",
            "slardar": "斯拉达",
            "doom": "末日使者",
        }
        for hid, want in _r267_names.items():
            obj = _r267_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r267_base_checks = [
        ("ember_spirit_searing_chains", "tick_interval", "0.5", "炎阳索伤害间隔"),
        ("lion_mana_drain", "movespeed_bonus_when_empty_pct", "15%", "抽蓝目标空蓝后额外减速"),
        ("spectre_spectral_dagger", "path_radius", "175", "幽鬼之刃影径半径"),
        ("medusa_stone_gaze", "speed_boost", "50%", "石化凝视自身移速加成"),
        ("terrorblade_reflection", "illusion_effectiveness", "25%", "倒影幻象物品效能"),
        ("luna_lunar_orbit", "rotating_glaives", "4", "环月月刃数量"),
        ("nevermore_requiem", "requiem_line_width_start", "125", "魂之挽歌魂波起始宽度"),
        ("nevermore_requiem", "requiem_line_width_end", "300", "魂之挽歌魂波末端宽度"),
        ("void_spirit_aether_remnant", "projectile_speed", "900", "残阴弹速"),
        ("slardar_amplify_damage", "puddle_radius", "100", "侵蚀雾霭水迹半径"),
        ("doom_bringer_scorched_earth", "cast_point", "0", "焦土前摇"),
    ]
    for key, field, want, why in _r267_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第267轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r267_field_needles = [
        "ember_spirit_searing_chains.attrib.tick_interval = 0.5",
        "lion_mana_drain.attrib.movespeed_bonus_when_empty_pct = 15%",
        "spectre_spectral_dagger.attrib.path_radius = 175",
        "medusa_stone_gaze.attrib.speed_boost = 50%",
        "terrorblade_reflection.attrib.illusion_effectiveness = 25%",
        "luna_lunar_orbit.attrib.rotating_glaives = 4",
        "nevermore_requiem.attrib.requiem_line_width_start = 125",
        "nevermore_requiem.attrib.requiem_line_width_end = 300",
        "void_spirit_aether_remnant.attrib.projectile_speed = 900",
        "slardar_amplify_damage.attrib.puddle_radius = 100",
    ]
    _r267_fields = _r254_ov.get("fields") or []
    _r267_missing = [s for s in _r267_field_needles if s not in _r267_fields]
    if _r267_missing:
        err(f"ability_base.json: patch_overrides 缺少第267轮字段 {_r267_missing}")


    # ---- 第268轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r268_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r268_notes = {
            "ancient-apparition": ["冰涡 275 半径", "200~260 的视野", "穿减益免疫"],
            "arc-warden": ["0.3 秒前摇", "35% 的 miss"],
            "bane": ["蚀脑 0.2 前摇", "直击转噩梦"],
            "batrider": ["0.5 秒一跳", "最多 10 层", "燃烧枷锁"],
            "dazzle": ["450 施法/0.2 前摇", "戴泽必治疗"],
            "death-prophet": ["驱使恶灵", "0.25 秒/个", "1100 弹速"],
            "gyrocopter": ["800 弹速", "高射炮"],
            "lone-druid": ["0.5 秒的前摇", "商店附近转移免冷却"],
            "lycan": ["0.3 秒前摇", "持续 50 秒"],
            "necrophos": ["死亡搜寻 160 蓝/CD 20/600 施法/0.2 前摇", "45% 加伤"],
        }
        for hid, needles in _r268_notes.items():
            obj = _r268_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第268轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第268轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应为 400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r268_names = {
            "ancient-apparition": "远古冰魄",
            "arc-warden": "天穹守望者",
            "bane": "祸乱之源",
            "batrider": "蝙蝠骑士",
            "dazzle": "戴泽",
            "death-prophet": "死亡先知",
            "gyrocopter": "矮人直升机",
            "lone-druid": "独行德鲁伊",
            "lycan": "狼人",
            "necrophos": "瘟疫法师",
        }
        for hid, want in _r268_names.items():
            obj = _r268_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r268_base_checks = [
        ("ancient_apparition_ice_vortex", "vision_aoe", "200/220/240/260", "冰涡视野半径"),
        ("arc_warden_spark_wraith", "cast_point", "0.3", "闪光幽魂前摇"),
        ("bane_fiends_grip", "tick_interval", "0.5", "魔爪伤害间隔"),
        ("batrider_firefly", "tick_interval", "0.5", "火焰飞行伤害间隔"),
        ("dazzle_nothl_projection", "cast_point", "0.2", "虚无投影前摇"),
        ("death_prophet_exorcism", "ghost_spawn_rate", "0.25", "恶灵生成间隔"),
        ("gyrocopter_flak_cannon", "projectile_speed", "800", "高射火炮弹速"),
        ("lone_druid_spirit_bear", "cast_point", "0.5", "熊灵召唤前摇"),
        ("lycan_howl", "cast_point", "0.3", "嚎叫前摇"),
        ("necrolyte_heartstopper_aura", "heal_regen_to_damage", "45%", "竭心光环神杖回复转伤"),
    ]
    for key, field, want, why in _r268_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第268轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r268_field_needles = [
        "ancient_apparition_ice_vortex.attrib.vision_aoe = 200/220/240/260",
        "arc_warden_spark_wraith.cast_point = 0.3",
        "bane_fiends_grip.attrib.tick_interval = 0.5",
        "batrider_firefly.attrib.tick_interval = 0.5",
        "dazzle_nothl_projection.cast_point = 0.2",
        "death_prophet_exorcism.attrib.ghost_spawn_rate = 0.25",
        "gyrocopter_flak_cannon.attrib.projectile_speed = 800",
        "lone_druid_spirit_bear.cast_point = 0.5",
        "lycan_howl.cast_point = 0.3",
        "necrolyte_heartstopper_aura.attrib.heal_regen_to_damage = 45%",
    ]
    _r268_fields = _r254_ov.get("fields") or []
    _r268_missing = [s for s in _r268_field_needles if s not in _r268_fields]
    if _r268_missing:
        err(f"ability_base.json: patch_overrides 缺少第268轮字段 {_r268_missing}")


    # ---- 第269轮：继续补最短 hero coach_note + 基础层 ----
    if heroes:
        _r269_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r269_notes = {
            "night-stalker": ["伤残0.1秒跳", "虚空 525 施法"],
            "nyx-assassin": ["神智爆裂800施法", "定位抓单破被动"],
            "pangolier": ["0.15 前摇", "高爆发"],
            "phoenix": ["烈日炙烤1200施法", "冲击耗15% 生命", "每只精灵可持续 20 秒"],
            "queen-of-pain": ["痛苦尖叫瞬发120 蓝", "尖叫 900 弹速"],
            "rubick": ["弱化能流0.25秒跳", "脆/吃技池", "窃法弹速 1500"],
            "shadow-fiend": ["盛宴瞬发60~75 蓝"],
            "shadow-shaman": ["枷锁 0.3 前摇", "不穿减益免疫"],
            "silencer": ["遗言 900 施法", "小技能不穿减益免疫"],
            "skywrath-mage": ["震荡光弹瞬发80~95 蓝", "鹰隼0.1前摇"],
        }
        for hid, needles in _r269_notes.items():
            obj = _r269_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第269轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第269轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应为 400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r269_names = {
            "night-stalker": "暗夜魔王",
            "nyx-assassin": "司夜刺客",
            "pangolier": "石鳞剑士",
            "phoenix": "凤凰",
            "queen-of-pain": "痛苦女王",
            "rubick": "拉比克",
            "shadow-fiend": "影魔",
            "shadow-shaman": "暗影萨满",
            "silencer": "沉默术士",
            "skywrath-mage": "天怒法师",
        }
        for hid, want in _r269_names.items():
            obj = _r269_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r269_base_checks = [
        ("night_stalker_crippling_fear", "tick_rate", "0.1", "伤残恐惧伤害间隔"),
        ("nyx_assassin_jolt", "cast_range", "800", "神智爆裂施法距离"),
        ("pangolier_swashbuckle", "cast_point", "0.15", "虚张声势前摇"),
        ("phoenix_sun_ray", "cast_range", "1200", "烈日炙烤施法距离"),
        ("queenofpain_scream_of_pain", "cast_point", "0", "痛苦尖叫前摇"),
        ("rubick_fade_bolt", "jump_delay", "0.25", "弱化能流弹跳间隔"),
        ("nevermore_frenzy", "cast_point", "0", "灵魂盛宴前摇"),
        ("shadow_shaman_shackles", "cast_point", "0.3", "枷锁前摇"),
        ("silencer_last_word", "cast_range", "900", "遗言施法距离"),
        ("skywrath_mage_concussive_shot", "cast_point", "0", "震荡光弹前摇"),
    ]
    for key, field, want, why in _r269_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第269轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r269_field_needles = [
        "night_stalker_crippling_fear.attrib.tick_rate = 0.1",
        "nyx_assassin_jolt.cast_range = 800",
        "pangolier_swashbuckle.cast_point = 0.15",
        "phoenix_sun_ray.cast_range = 1200",
        "queenofpain_scream_of_pain.cast_point = 0",
        "rubick_fade_bolt.attrib.jump_delay = 0.25",
        "nevermore_frenzy.cast_point = 0",
        "shadow_shaman_shackles.cast_point = 0.3",
        "silencer_last_word.cast_range = 900",
        "skywrath_mage_concussive_shot.cast_point = 0",
    ]
    _r269_fields = _r254_ov.get("fields") or []
    _r269_missing = [s for s in _r269_field_needles if s not in _r269_fields]
    if _r269_missing:
        err(f"ability_base.json: patch_overrides 缺少第269轮字段 {_r269_missing}")


    # ---- 第270轮：收尾 10 条 399/401~402 字 + 基础层 ----
    if heroes:
        _r270_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r270_notes = {
            "void-spirit": ["105~345 伤害", "275 圈"],
            "slardar": ["碎击0.25秒前摇", "100 宽"],
            "witch-doctor": ["3跳/4秒", "1200 弹速"],
            "vengeful-spirit": ["波速为2000", "650 施法"],
            "windranger": ["树宽50", "未连到仅 0.6 秒"],
            "undying": ["对小兵双倍伤害", "650 施法/0.3 前摇"],
            "lifestealer": ["施法300~600，0.2 前摇"],
            "axe": ["吼0.3前摇", "战斗饥渴50~80蓝/CD20~5秒/600~900施法"],
            "ogre-magi": ["爆轰0.45前摇"],
            "kunkka": ["1300 施法"],
        }
        for hid, needles in _r270_notes.items():
            obj = _r270_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第270轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第270轮精确口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应为 400")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r270_names = {
            "void-spirit": "虚无之灵",
            "slardar": "斯拉达",
            "witch-doctor": "巫医",
            "vengeful-spirit": "复仇之魂",
            "windranger": "风行者",
            "undying": "不朽尸王",
            "lifestealer": "噬魂鬼",
            "axe": "斧王",
            "ogre-magi": "食人魔魔法师",
            "kunkka": "昆卡",
        }
        for hid, want in _r270_names.items():
            obj = _r270_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")

    _r270_base_checks = [
        ("void_spirit_dissimilate", "ability_damage", ["105", "185", "265", "345"], "异化伤害"),
        ("slardar_slithereen_crush", "cast_point", "0.25", "鱼人碎击前摇"),
        ("witch_doctor_maledict", "ticks", "3", "巫蛊咒术爆发跳数"),
        ("vengefulspirit_retribution", "bonus_damage", "20%", "恶有恶报增伤"),
        ("windrunner_powershot", "tree_width", "50", "强力击推树宽度"),
        ("undying_decay", "creep_damage_multiplier", "2", "腐朽对小兵伤害倍率"),
        ("life_stealer_open_wounds", "cast_point", "0.2", "撕裂伤口前摇"),
        ("axe_berserkers_call", "cast_point", "0.3", "狂战士之吼前摇"),
        ("ogre_magi_fireblast", "cast_point", "0.45", "火焰爆轰前摇"),
        ("kunkka_torrent", "cast_range", "1300", "洪流施法距离"),
    ]
    for key, field, want, why in _r270_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第270轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r270_field_needles = [
        "void_spirit_dissimilate.attrib.ability_damage = 105/185/265/345",
        "slardar_slithereen_crush.cast_point = 0.25",
        "witch_doctor_maledict.attrib.ticks = 3",
        "vengefulspirit_retribution.attrib.bonus_damage = 20%",
        "windrunner_powershot.attrib.tree_width = 50",
        "undying_decay.attrib.creep_damage_multiplier = 2",
        "life_stealer_open_wounds.cast_point = 0.2",
        "axe_berserkers_call.cast_point = 0.3",
        "ogre_magi_fireblast.cast_point = 0.45",
        "kunkka_torrent.cast_range = 1300",
    ]
    _r270_fields = _r254_ov.get("fields") or []
    _r270_missing = [s for s in _r270_field_needles if s not in _r270_fields]
    if _r270_missing:
        err(f"ability_base.json: patch_overrides 缺少第270轮字段 {_r270_missing}")



    # ---- 第271轮：抽样复核 10 条紧凑说明 + 10 字段 ----
    if heroes:
        _r271_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r271_notes = {
            "void-spirit": ["牵引 1~1.6 秒"],
            "slardar": ["-20/25/30/35 攻速"],
            "witch-doctor": ["16/24/32/40%"],
            "vengeful-spirit": ["自身/友方获 10 秒等量护盾"],
            "windranger": ["推树宽50"],
            "undying": ["5~8 次可打掉", "650 施法/0.3 前摇"],
            "lifestealer": ["8 段减速"],
            "axe": ["自身永久 +1/1.5/2 甲/层"],
            "ogre-magi": ["25 秒挡 3 次"],
            "kunkka": ["1000 施法/2000 距离"],
        }
        for hid, needles in _r271_notes.items():
            obj = _r271_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第271轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第271轮修正口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 400~420（第271轮可读性上限）")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r271_names = {
            "void-spirit": "虚无之灵",
            "slardar": "斯拉达",
            "witch-doctor": "巫医",
            "vengeful-spirit": "复仇之魂",
            "windranger": "风行者",
            "undying": "不朽尸王",
            "lifestealer": "噬魂鬼",
            "axe": "斧王",
            "ogre-magi": "食人魔魔法师",
            "kunkka": "昆卡",
        }
        for hid, want in _r271_names.items():
            obj = _r271_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")
        _r271_forbidden = {
            "slardar": ["移速与攻速"],
            "vengeful-spirit": ["双方获 10 秒等量护盾"],
            "undying": ["。 腐朽"],
        }
        for hid, bads in _r271_forbidden.items():
            obj = _r271_heroes.get(hid) or {}
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含第271轮修正前口径「{bad}」")

    _r271_base_checks = [
        ("void_spirit_aether_remnant", "pull_duration", ["1", "1.2", "1.4", "1.6"], "残阴牵引时长"),
        ("slardar_slithereen_crush", "puddle_radius", "325", "鱼人碎击水洼半径"),
        ("slardar_seaborn_sentinel", "puddle_regen", "1.75", "汪洋前哨生命恢复"),
        ("witch_doctor_maledict", "bonus_damage_threshold", "100", "巫蛊咒术每100血阈值"),
        ("vengefulspirit_nether_swap", "damage", ["150", "300", "450"], "移形换位伤害/护盾"),
        ("windrunner_powershot", "vision_duration", "3.34", "强力击视野持续时间"),
        ("axe_culling_blade", "armor_per_stack", ["1", "1.5", "2"], "淘汰之刃每层永久护甲"),
        ("ogre_magi_smash", "duration", "25", "烈火护盾持续时间"),
        ("kunkka_ghostship", "cast_range", "1000", "幽灵船施法距离"),
        ("kunkka_ghostship", "ghostship_speed", "650", "幽灵船移动速度"),
    ]
    for key, field, want, why in _r271_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第271轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r271_field_needles = [
        "void_spirit_aether_remnant.attrib.pull_duration = 1/1.2/1.4/1.6",
        "slardar_slithereen_crush.attrib.puddle_radius = 325",
        "slardar_seaborn_sentinel.attrib.puddle_regen = 1.75",
        "witch_doctor_maledict.attrib.bonus_damage_threshold = 100",
        "vengefulspirit_nether_swap.attrib.damage = 150/300/450",
        "windrunner_powershot.attrib.vision_duration = 3.34",
        "axe_culling_blade.attrib.armor_per_stack = 1/1.5/2",
        "ogre_magi_smash.attrib.duration = 25",
        "kunkka_ghostship.cast_range = 1000",
        "kunkka_ghostship.attrib.ghostship_speed = 650",
    ]
    _r271_fields = _r254_ov.get("fields") or []
    _r271_missing = [s for s in _r271_field_needles if s not in _r271_fields]
    if _r271_missing:
        err(f"ability_base.json: patch_overrides 缺少第271轮字段 {_r271_missing}")
    if len(_r271_fields) < 846:
        err("ability_base.json: patch_overrides.fields 少于 846")


    # ---- 第272轮：400字档10条中文技能名统一 + 10字段 ----
    if heroes:
        _r272_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r272_notes = {
            "weaver": ["虫群 0.3 秒前摇", "300 生成半径", "三围 16+2.1/17+3.3/20+2.0", "虫群/缩地不穿减益免疫"],
            "drow-ranger": ["霜冻之箭", "数箭齐发", "射手天赋", "精准光环"],
            "chaos-knight": ["实相裂隙", "混沌一击", "混沌之军", "施放瞬间 0.5 秒无敌", "混乱之箭/实相裂隙不穿减益免疫"],
            "clinkz": ["骨隐步", "扫射", "灼热之箭", "死亡契约", "炽烈火雨", "地狱之裂", "初始三围"],
            "arc-warden": ["乱流", "磁场", "闪光幽魂 1.5 秒后激活", "风暴双雄", "神符灌注"],
            "lycan": ["召狼", "嗥叫", "野性驱使", "狼群猎手", "变身"],
            "batrider": ["粘性燃油", "烈焰破击", "火焰飞行", "燃烧枷锁"],
            "outworld-destroyer": ["奥术天球", "星体禁锢", "责难", "精华变迁", "神智之蚀"],
            "tiny": ["山崩", "投掷", "抓树", "长大", "滞空 1.1 秒"],
            "earthshaker": ["沟壑", "强化图腾", "余震", "回音击", "0.69 秒前摇"],
        }
        for hid, needles in _r272_notes.items():
            obj = _r272_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第272轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第272轮中文口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 400~420（第272轮可读性上限）")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r272_names = {
            "weaver": "编织者",
            "drow-ranger": "卓尔游侠",
            "chaos-knight": "混沌骑士",
            "clinkz": "克林克兹",
            "arc-warden": "天穹守望者",
            "lycan": "狼人",
            "batrider": "蝙蝠骑士",
            "outworld-destroyer": "殁境神蚀者",
            "tiny": "小小",
            "earthshaker": "撼地者",
        }
        for hid, want in _r272_names.items():
            obj = _r272_heroes.get(hid) or {}
            if obj.get("name_zh") != want:
                err(f"heroes.json: {hid}.name_zh={obj.get('name_zh')!r}，应为「{want}」")
        _r272_forbidden = {
            "weaver": ["The Swarm", "Shukuchi", "Geminate Attack", "Time Lapse"],
            "drow-ranger": ["Frost Arrows", "Multishot", "Glacier", "Marksmanship", "Precision Aura"],
            "chaos-knight": ["Reality Rift", "Chaos Strike", "Phantasm", "Armageddon"],
            "clinkz": ["Skeleton Walk", "Strafe", "Searing Arrows", "Death Pact", "Burning Barrage", "Infernal Shred"],
            "arc-warden": ["Flux", "Magnetic Field", "Spark Wraith", "Tempest Double", "Runic Infusion"],
            "lycan": ["Summon Wolves", "Howl", "Feral Impulse", "Pack Hunter", "Shapeshift"],
            "batrider": ["Sticky Napalm", "Flamebreak", "Firefly", "Flaming Lasso"],
            "outworld-destroyer": ["Arcane Orb", "Astral Imprisonment", "Objurgation", "Essence Flux", "Sanity's Eclipse"],
            "tiny": ["Avalanche", "Toss", "Tree Grab", "Grow"],
            "earthshaker": ["Fissure", "Enchant Totem", "Aftershock", "Echo Slam"],
        }
        for hid, bads in _r272_forbidden.items():
            obj = _r272_heroes.get(hid) or {}
            text = obj.get("coach_note") or ""
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid}.coach_note 仍含第272轮前英文技能名「{bad}」")

    _r272_base_checks = [
        ("weaver_the_swarm", "armor_reduction", "1", "虫群每次减甲"),
        ("drow_ranger_multishot", "wave_count", "3", "数箭齐发波数"),
        ("chaos_knight_chaos_bolt", "damage_min", ["90", "120", "150", "180"], "混乱之箭最低伤害"),
        ("clinkz_strafe", "duration", "3.5", "扫射持续时间"),
        ("arc_warden_flux", "think_interval", "0.5", "乱流伤害间隔"),
        ("lycan_summon_wolves", "wolf_duration", "50", "召狼持续时间"),
        ("batrider_sticky_napalm", "application_damage", ["7", "14", "21", "28"], "粘性燃油施放伤害"),
        ("obsidian_destroyer_arcane_orb", "mana_cost_percentage", "20%", "奥术天球当前法力消耗"),
        ("tiny_grow", "toss_bonus_damage", ["50", "200", "350"], "长大投掷额外伤害"),
        ("earthshaker_fissure", "fissure_duration", ["6.5", "7", "7.5", "8"], "沟壑持续时间"),
    ]
    for key, field, want, why in _r272_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第272轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r272_field_needles = [
        "weaver_the_swarm.attrib.armor_reduction = 1",
        "drow_ranger_multishot.attrib.wave_count = 3",
        "chaos_knight_chaos_bolt.attrib.damage_min = 90/120/150/180",
        "clinkz_strafe.attrib.duration = 3.5",
        "arc_warden_flux.attrib.think_interval = 0.5",
        "lycan_summon_wolves.attrib.wolf_duration = 50",
        "batrider_sticky_napalm.attrib.application_damage = 7/14/21/28",
        "obsidian_destroyer_arcane_orb.attrib.mana_cost_percentage = 20%",
        "tiny_grow.attrib.toss_bonus_damage = 50/200/350",
        "earthshaker_fissure.attrib.fissure_duration = 6.5/7/7.5/8",
    ]
    _r272_fields = _r254_ov.get("fields") or []
    _r272_missing = [s for s in _r272_field_needles if s not in _r272_fields]
    if _r272_missing:
        err(f"ability_base.json: patch_overrides 缺少第272轮字段 {_r272_missing}")
    if len(_r272_fields) < 856:
        err("ability_base.json: patch_overrides.fields 少于 856")


    # ---- 第273轮：400字档剩余10条中文技能名统一 + 10字段 ----
    if heroes:
        _r273_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r273_notes = {
            "shadow-shaman": ["苍穹震击", "妖术", "枷锁", "群蛇守卫", "巨蟒之瓮", "禽戏", "总甲 4.7"],
            "bloodseeker": ["血怒", "血祭", "焦渴", "食血动物", "割裂", "总甲 6"],
            "natures-prophet": ["发芽", "传送", "自然感召", "青森诅咒", "自然之怒", "总甲 2.3"],
            "undying": ["腐朽", "噬魂", "墓碑", "僵尸撕咬", "血肉傀儡", "总甲 2.2"],
            "pangolier": ["虚张声势", "甲盾冲击", "幸运一击", "地雷滚滚", "卷土重来", "总甲 3.8"],
            "primal-beast": ["突 CD25~16", "踏 CD30~21", "咤 每受", "捶 100 蓝", "砸 85 蓝", "庞 基础 10%", "总甲 4.5"],
            "dragon-knight": ["火焰气息", "神龙摆尾", "飞龙之怒", "古龙形态", "总甲 2.3"],
            "jakiro": ["冰火交加", "冰封路径", "液态火", "液态冰", "烈焰焚身", "总甲 3.5"],
            "silencer": ["奥术诅咒", "智慧之刃", "遗言", "默默受苦", "全领域静默", "总甲 3.7"],
            "clockwerk": ["发射钩爪", "弹幕冲击", "能量齿轮", "照明火箭", "喷气背包", "超速运转", "总甲 3.2"],
        }
        for hid, needles in _r273_notes.items():
            obj = _r273_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第273轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第273轮中文口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 400~420（第273轮可读性上限）")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r273_forbidden = {
            "shadow-shaman": ["Ether Shock", "Hex", "Shackles", "Mass Serpent Ward", "Urnaconda", "Fowl Play"],
            "bloodseeker": ["Bloodrage", "Blood Rite", "Thirst", "Rupture", "Sanguivore"],
            "natures-prophet": ["Sprout", "Teleportation", "Nature's Call", "Curse of the Oldgrowth", "Wrath of Nature"],
            "undying": ["Decay", "Soul Rip", "Tombstone", "Zombie Bite", "Flesh Golem"],
            "pangolier": ["Swashbuckle", "Shield Crash", "Lucky Shot", "Rolling Thunder"],
            "primal-beast": ["Onslaught", "Trample", "Uproar", "Pulverize", "Rock Throw", "Colossal"],
            "dragon-knight": ["Breathe Fire", "Dragon Tail", "Wyrm's Wrath", "Elder Dragon Form", "Fireball"],
            "jakiro": ["Dual Breath", "Ice Path", "Liquid Fire", "Liquid Frost", "Macropyre"],
            "silencer": ["Arcane Curse", "Glaives of Wisdom", "Last Word", "Global Silence"],
            "clockwerk": ["Hookshot", "Battery Assault", "Power Cogs", "Rocket Flare", "Jetpack"],
        }
        for hid, bads in _r273_forbidden.items():
            obj = _r273_heroes.get(hid) or {}
            text = obj.get("coach_note") or ""
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid}.coach_note 仍含第273轮前英文技能名「{bad}」")

    _r273_base_checks = [
        ("shadow_shaman_shackles", "tick_interval", "0.1", "枷锁跳伤间隔"),
        ("bloodseeker_sanguivore", "creep_lifesteal_reduction_pct", "40%", "食血动物小兵吸血惩罚"),
        ("furion_force_of_nature", "area_of_effect", ["150", "225", "300", "375"], "自然感召范围"),
        ("undying_flesh_golem", "zombie_duration", "15", "血肉傀儡僵尸时长"),
        ("pangolier_gyroshell", "tick_interval", "0.05", "地雷滚滚跳伤间隔"),
        ("primal_beast_uproar", "roar_duration", "7", "咤怒吼持续"),
        ("dragon_knight_fireball", "burn_interval", "0.5", "龙炎火球灼烧间隔"),
        ("jakiro_liquid_ice", "tick_rate", "0.5", "液态冰跳伤间隔"),
        ("silencer_brain_drain", "permanent_int_steal_range", "925", "默默受苦永久偷智范围"),
        ("rattletrap_hookshot", "latch_radius", "125", "发射钩爪锁链半径"),
    ]
    for key, field, want, why in _r273_base_checks:
        entry = ability_base.get("abilities", {}).get(key) if ability_base else None
        if not entry:
            err(f"ability_base.json: 缺少第273轮核对条目 {key}")
            continue
        got = _field(entry, field)
        if got != want:
            err(f"ability_base.json: {key}.{field}={got!r}，{why} 应为 {want}")

    _r273_field_needles = [
        "shadow_shaman_shackles.attrib.tick_interval = 0.1",
        "bloodseeker_sanguivore.attrib.creep_lifesteal_reduction_pct = 40%",
        "furion_force_of_nature.attrib.area_of_effect = 150/225/300/375",
        "undying_flesh_golem.attrib.zombie_duration = 15",
        "pangolier_gyroshell.attrib.tick_interval = 0.05",
        "primal_beast_uproar.attrib.roar_duration = 7",
        "dragon_knight_fireball.attrib.burn_interval = 0.5",
        "jakiro_liquid_ice.attrib.tick_rate = 0.5",
        "silencer_brain_drain.attrib.permanent_int_steal_range = 925",
        "rattletrap_hookshot.attrib.latch_radius = 125",
    ]
    _r273_fields = _r254_ov.get("fields") or []
    _r273_missing = [s for s in _r273_field_needles if s not in _r273_fields]
    if _r273_missing:
        err(f"ability_base.json: patch_overrides 缺少第273轮字段 {_r273_missing}")
    if len(_r273_fields) < 865:
        err("ability_base.json: patch_overrides.fields 少于 865（第274轮清理重复字段后）")


    # ---- 第274轮：8条完整英文技能名说明中文化 + patch_overrides 去重 ----
    if heroes:
        _r274_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r274_notes = {
            "void-spirit": ["残阴", "共鸣脉冲", "异化", "太虚之径", "内在优势", "三围 22/22/24", "攻击 18~22", "总甲 2.7"],
            "tinker": ["激光", "机械行军", "部署炮塔", "折跃耀光", "再装填", "尤里卡", "三围 20/17/30", "攻击 52~58", "总甲 4.8"],
            "grimstroke": ["绝笔", "戾影", "墨涌", "缚魂", "暗绘", "墨痕", "三围 21/18/25", "攻击 49~53", "总甲 3"],
            "viper": ["毒性攻击", "幽冥剧毒", "腐蚀皮肤", "极恶俯冲", "掠食", "蝮蛇突袭", "三围 21/21/17", "攻击 48~50", "总甲 1.5"],
            "chen": ["赎罪", "神圣劝化", "神力恩泽", "上帝之手", "狂热者", "三围 23/15/19", "攻击 48~58", "总甲 1.5"],
            "winter-wyvern": ["严寒烧灼", "碎裂冲击", "极寒之拥", "寒冬诅咒", "三围 22/16/26", "攻击 42~49", "总甲 3.7"],
            "brewmaster": ["雷霆一击", "余烬佳酿", "元素分离", "醉拳", "三围 24/19/17", "攻击 26~33", "总甲 4.2"],
            "dark-willow": ["荆棘迷宫", "诅咒王冠", "暗影之境", "作祟", "恐吓", "三围 19/18/22", "攻击 49~57", "总甲 3"],
        }
        for hid, needles in _r274_notes.items():
            obj = _r274_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第274轮核对英雄 {hid}")
                continue
            text = (obj.get("coach_note") or "") + " " + " ".join(obj.get("strengths") or []) + " " + " ".join(obj.get("weaknesses") or [])
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} 缺少第274轮中文口径 {miss}")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 400~420（第274轮可读性上限）")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
        _r274_forbidden = {
            "void-spirit": ["Aether Remnant", "Resonant Pulse", "Dissimilate", "Astral Step", "Intrinsic Edge"],
            "tinker": ["Laser", "March of the Machines", "Deploy Turrets", "Warp Flare", "Keen Conveyance", "Rearm", "Eureka"],
            "grimstroke": ["Stroke of Fate", "Phantom's Embrace", "Ink Swell", "Soulbind", "Dark Portrait", "Ink Trail", "Grimstroke"],
            "viper": ["Poison Attack", "Nethertoxin", "Corrosive Skin", "Nosedive", "Predator", "Viper Strike"],
            "chen": ["Penitence", "Holy Persuasion", "Divine Favor", "Hand of God", "Zealot"],
            "winter-wyvern": ["Arctic Burn", "Splinter Blast", "Cold Embrace", "Winter's Curse"],
            "brewmaster": ["Thunder Clap", "Cinder Brew", "Primal Split", "Drunken Brawler", "Cinder Dash", "Brewed Up"],
            "dark-willow": ["Bramble Maze", "Cursed Crown", "Shadow Realm", "Bedlam", "Terrorize"],
        }
        for hid, bads in _r274_forbidden.items():
            obj = _r274_heroes.get(hid) or {}
            text = " ".join([obj.get("coach_note") or ""] + (obj.get("strengths") or []) + (obj.get("weaknesses") or []))
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} 仍含第274轮前英文技能名「{bad}」")

    _r274_fields = _r254_ov.get("fields") or []
    if len(_r274_fields) != 865:
        err(f"ability_base.json: patch_overrides.fields={len(_r274_fields)}，第274轮去重后应为 865")
    if len(set(_r274_fields)) != len(_r274_fields):
        _dups = sorted({s for s in _r274_fields if _r274_fields.count(s) > 1})
        err(f"ability_base.json: patch_overrides.fields 仍有同名字段重复 {_dups}")
    if "juggernaut_omni_slash.cast_point = 0.3" not in _r274_fields:
        err("ability_base.json: patch_overrides 误删唯一保留的 juggernaut_omni_slash.cast_point = 0.3")


    # ---- 第275轮：10 位英雄 strengths/weaknesses 英文技能名中文化 ----
    if heroes:
        _r275_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r275_sw = {
            "clockwerk": ["发射钩爪 单点先手", "照明火箭 全球视野", "能量齿轮 圈人", "弹幕冲击 持续伤", "喷气背包 不能攻击"],
            "shadow-shaman": ["妖术+枷锁 连控", "群蛇守卫 拆塔", "苍穹震击 清线", "禽戏 保命", "禽戏 120 秒空窗", "285 移速/4.7 甲"],
            "arc-warden": ["风暴双雄 多线", "磁场 闪避", "乱流 单挑", "闪光幽魂 视野/爆发"],
            "dazzle": ["薄葬 免死", "暗影波 群疗", "编织 减甲", "虚无投影 灵体施法"],
            "outworld-destroyer": ["星体禁锢 囚禁偷蓝", "奥术天球 纯粹爆发", "神智之蚀法力差 AOE", "责难 护盾"],
            "earthshaker": ["沟壑 封路/眩晕", "余震 连控", "回音击 团战爆发", "强化图腾 推塔/爆发"],
            "pangolier": ["虚张声势 机动", "地雷滚滚 群控", "甲盾冲击 护盾", "幸运一击 减甲"],
            "primal-beast": ["突 先手", "捶 穿减益免疫", "高力量成长", "咤 反打", "踏 自缴械"],
            "jakiro": ["冰火交加 减速", "冰封路径 封路", "液态火 推塔", "烈焰焚身 持续 AOE", "290 移速/3.5 甲"],
            "drow-ranger": ["625 射程", "狂风 沉默显隐", "数箭齐发 团战输出", "光环增益远程", "射手天赋 300 内失效"],
        }
        for hid, needles in _r275_sw.items():
            obj = _r275_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第275轮核对英雄 {hid}")
                continue
            text = " ".join((obj.get("strengths") or []) + (obj.get("weaknesses") or []))
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} strengths/weaknesses 缺少第275轮中文口径 {miss}")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 400~420（第275轮未改说明）")
        _r275_forbidden = {
            "clockwerk": ["Hookshot", "Battery Assault", "Power Cogs", "Rocket Flare", "Jetpack"],
            "shadow-shaman": ["Ether Shock", "Hex", "Shackles", "Mass Serpent Ward", "Fowl Play"],
            "arc-warden": ["Flux", "Magnetic Field", "Spark Wraith", "Tempest Double"],
            "dazzle": ["Shallow Grave", "Shadow Wave", "Weave", "Nothl Projection"],
            "outworld-destroyer": ["Arcane Orb", "Astral Imprisonment", "Objurgation", "Sanity's Eclipse", "Astral"],
            "earthshaker": ["Fissure", "Aftershock", "Echo Slam", "Enchant Totem"],
            "pangolier": ["Swashbuckle", "Shield Crash", "Lucky Shot", "Rolling Thunder"],
            "primal-beast": ["Onslaught", "Trample", "Uproar", "Pulverize"],
            "jakiro": ["Dual Breath", "Ice Path", "Liquid Fire", "Macropyre"],
            "drow-ranger": ["Gust", "Multishot", "Marksmanship"],
        }
        for hid, bads in _r275_forbidden.items():
            obj = _r275_heroes.get(hid) or {}
            text = " ".join((obj.get("strengths") or []) + (obj.get("weaknesses") or []))
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} strengths/weaknesses 仍含第275轮前英文技能名「{bad}」")


    # ---- 第276轮：10 位英雄 strengths/weaknesses 英文技能名中文化 ----
    if heroes:
        _r276_heroes = {x.get("id"): x for x in heroes.get("heroes", [])}
        _r276_sw = {
            "natures-prophet": ["发芽 围杀", "自然之怒 全图收线", "总甲 2.3/295 移速"],
            "chaos-knight": ["实相裂隙 拉人减甲", "混沌一击 吸血"],
            "ursa": ["激怒 减伤", "激怒 空窗"],
            "tiny": ["长大 肉度", "山崩 团控", "山崩投掷爆发"],
            "marci": ["护卫术 共享盾", "怒拳破 爆发"],
            "lycan": ["嗥叫 削攻甲", "变狼强拆"],
            "clinkz": ["死亡契约 生命", "骷髅弓手拆塔"],
            "bloodseeker": ["割裂 克制位移", "血怒 攻速"],
            "weaver": ["时光倒流 回血", "虫群削甲"],
            "undying": ["噬魂 奶墓碑", "僵尸咬人沉默"],
        }
        for hid, needles in _r276_sw.items():
            obj = _r276_heroes.get(hid)
            if not obj:
                err(f"heroes.json: 缺少第276轮核对英雄 {hid}")
                continue
            text = " ".join((obj.get("strengths") or []) + (obj.get("weaknesses") or []))
            miss = [n for n in needles if n not in text]
            if miss:
                err(f"heroes.json: {hid} strengths/weaknesses 缺少第276轮中文口径 {miss}")
            if len(obj.get("strengths") or []) != 4 or len(obj.get("weaknesses") or []) != 4:
                err(f"heroes.json: {hid} strengths/weaknesses 不是 4 条")
            length = len(obj.get("coach_note") or "")
            if length < 400 or length > 420:
                err(f"heroes.json: {hid}.coach_note 长度 {length}，应在 400~420（第276轮未改说明）")
        _r276_forbidden = {
            "natures-prophet": ["Sprout", "Wrath of Nature", "Wrath"],
            "chaos-knight": ["Reality Rift", "Chaos Strike"],
            "ursa": ["Enrage"],
            "tiny": ["Grow", "Avalanche"],
            "marci": ["Bodyguard", "Unleash"],
            "lycan": ["Howl"],
            "clinkz": ["Death Pact"],
            "bloodseeker": ["Rupture", "Bloodrage"],
            "weaver": ["Time Lapse"],
            "undying": ["Soul Rip"],
        }
        for hid, bads in _r276_forbidden.items():
            obj = _r276_heroes.get(hid) or {}
            text = " ".join((obj.get("strengths") or []) + (obj.get("weaknesses") or []))
            for bad in bads:
                if bad in text:
                    err(f"heroes.json: {hid} strengths/weaknesses 仍含第276轮前英文技能名「{bad}」")


    # ---- 第277轮：英雄页中文技能/天赋数据完整性 ----
    if ability_base:
        _r277_abs = ability_base.get("abilities", {})
        _r277_names = [k for k, a in _r277_abs.items() if a.get("name_zh")]
        _r277_descs = [k for k, a in _r277_abs.items() if a.get("desc_zh")]
        _r277_heads = sum(1 for a in _r277_abs.values() for x in (a.get("attrib") or []) if x.get("header_zh"))
        if len(_r277_names) < 700:
            err(f"ability_base.json: name_zh 仅 {len(_r277_names)} 条，少于 700")
        if len(_r277_descs) < 700:
            err(f"ability_base.json: desc_zh 仅 {len(_r277_descs)} 条，少于 700")
        if _r277_heads < 2400:
            err(f"ability_base.json: attrib.header_zh 仅 {_r277_heads} 条，少于 2400")
        _r277_bad = [k for k in _r277_names + _r277_descs if "{s:" in (_r277_abs[k].get("name_zh", "") + _r277_abs[k].get("desc_zh", ""))]
        if _r277_bad:
            err(f"ability_base.json: 中文文本残留占位符 {_r277_bad[:5]}")
        _r277_no_desc = [k for k, a in _r277_abs.items() if a.get("name_zh") and not a.get("desc_zh") and a.get("desc")]
        if _r277_no_desc:
            err(f"ability_base.json: 有中文名但缺中文描述 {_r277_no_desc[:5]}")
        _r277_html = [k for k, a in _r277_abs.items() if "<font" in (a.get("desc_zh") or "") or "<br" in (a.get("desc_zh") or "") or any("<font" in (x.get("header_zh") or "") for x in (a.get("attrib") or []))]
        if _r277_html:
            err(f"ability_base.json: 中文描述/属性标签残留 HTML {_r277_html[:5]}")
        _r277_ph2 = [k for k, a in _r277_abs.items() if re.search(r"%[A-Za-z0-9_]+%", a.get("desc_zh") or "")]
        if _r277_ph2:
            err(f"ability_base.json: 中文描述残留占位符 {_r277_ph2[:5]}")

    if talents:
        _r277_opts = [o for v in talents.get("heroes", {}).values() for lv in v.get("levels", []) for o in lv.get("options", [])]
        _r277_tzh = [o for o in _r277_opts if o.get("text_zh")]
        if len(_r277_opts) != 1016:
            err(f"talents.json: 天赋选项数 {len(_r277_opts)} != 1016")
        if len(_r277_tzh) < 1016:
            err(f"talents.json: 缺 text_zh 的天赋 {len(_r277_opts) - len(_r277_tzh)} 条")
        _r277_tbad = [o.get("name") for o in _r277_tzh if "{" in o.get("text_zh", "") or "}" in o.get("text_zh", "")]
        if _r277_tbad:
            err(f"talents.json: 中文天赋残留占位符 {_r277_tbad[:5]}")


    # ---- 第335轮：把「公理零引用」与「已移除装备被引用」并入审计 ----
    _r335_refs = set()
    if inference:
        for _i in inference.get("inferences", []):
            _r335_refs |= set(_i.get("premises") or [])
    if tactics:
        for _sec, _v in tactics.items():
            if not isinstance(_v, dict):
                continue
            _r335_refs |= set(_v.get("premises") or [])
            for _k in ("counters", "combos"):
                for _c in (_v.get(_k) or []):
                    if isinstance(_c, dict):
                        _r335_refs |= set(_c.get("premises") or [])
    _r335_orphans = sorted(r for r in rule_ids if r not in _r335_refs)
    if _r335_orphans:
        warn(
            f"rules.json: 公理零引用 {len(_r335_orphans)} 条 {_r335_orphans[:8]}"
            "（推理与战术层 premises 均未引用，等于死条目）"
        )

    _r335_removed = set()
    if items:
        for _it in items.get("items", []):
            if _it.get("status") == "removed" and _it.get("id"):
                _r335_removed.add(_it["id"])
    if _r335_removed:
        _r335_bad = []
        if hero_builds:
            for _hid, _v in (hero_builds.get("heroes") or {}).items():
                for _f in ("core_items", "situational", "early_items"):
                    for _iid in (_v.get(_f) or []):
                        if _iid in _r335_removed:
                            _r335_bad.append(f"hero_builds:{_hid}.{_f}:{_iid}")
        for _b in ((items.get("builds") or []) if items else []):
            if not isinstance(_b, dict):
                continue
            _var = _b.get("variant") or _b.get("position")
            for _f in ("core_items", "situational", "early_items"):
                for _iid in (_b.get(_f) or []):
                    if _iid in _r335_removed:
                        _r335_bad.append(f"items.builds:{_var}.{_f}:{_iid}")
        if _r335_bad:
            err(
                "装备引用悬空：hero_builds/items.builds 引用了 status=removed 的装备 "
                f"{sorted(set(_r335_bad))[:8]}"
            )

    # ---- 计数主张软检查（scripts/check_count_claims.py，第 457 轮接入）----
    # 软检查自己恒 exit 0、不打进本报告时等于没人看：这里直接 import 同一份实现取报告。
    # 通过时汇总为一条 info（一条会过的检查也要占一行，info_count 会从 1 变 2）；
    # 有 UNTAGGED（与现行不符且无时刻标记）或 UNRESOLVED（推不出清单名）则逐条 warn，不猜也不判 error。
    _cc_report = None
    _cc_claims = _cc_untagged = _cc_unresolved = None
    try:
        _scripts_dir = os.path.dirname(os.path.abspath(__file__))
        if _scripts_dir not in sys.path:
            sys.path.insert(0, _scripts_dir)
        import check_count_claims as _ccc

        _cc_report, _cc_claim_list = _ccc.build_report()
        _cc_claims = _cc_report["claim_count"]
        _cc_counts = _cc_report["counts"]
        _cc_untagged = _cc_counts["UNTAGGED"]
        _cc_unresolved = len(_cc_report["unresolved"])
        INFO.append(
            "count_claims: %d 处主张 → OK %d / SNAPSHOT %d / UNTAGGED %d / UNRESOLVED %d"
            "（引文跳过 %d、增量跳过 %d、操作词跳过 %d、name %d；按来源：%s）"
            % (
                _cc_report["claim_count"],
                _cc_counts["OK"],
                _cc_counts["SNAPSHOT"],
                _cc_untagged,
                _cc_unresolved,
                _cc_report["skipped_quoted"],
                _cc_report["skipped_delta"],
                _cc_report["skipped_op"],
                len(_cc_report["name_claims"]),
                ", ".join("%s %d" % (k, v) for k, v in _cc_report["claims_by_source"].items()),
            )
        )
        for _c in _cc_report["untagged"]:
            warn(
                "count_claims UNTAGGED %s %s | %s → 现 %s :: %s"
                % (_c["file"], _c["path"], _c["claim"], _c["actual"], _c["context"][:80])
            )
        for _u in _cc_report["unresolved"]:
            warn("count_claims UNRESOLVED %s %s | %s" % (_u[0], _u[1], _u[2]))
    except Exception as _e:  # noqa: BLE001
        err(f"check_count_claims: 接入运行失败 {type(_e).__name__}: {_e}")

    # ---- 页面新鲜度软检查（scripts/check_page_freshness.py，第 458 轮接入）----
    # docs/index.html 是构建产物：内联 data/ 十余个 JSON、index.meta 与 quality_report.json。
    # 数据改了页没重建，页上还是旧版本号、旧条数、旧质量条且不报错——只能靠比对发现。
    # 这里直接 import 同一份实现（build_payload() 也由 docs/build.py 暴露同一函数），
    # 通过时汇总为一条 info 并报分母（顶层键数与叶值数）；有差异逐条 warn，不判 error。
    # 注意顺序：本检查读的是磁盘上上一轮写好的 quality_report.json（与页面内联同一份），
    # 本轮新报告在检查之后才写盘，所以「先审计、后重建页」的收尾动作仍然必要。
    # 第 459 轮：同一份检查还看仓库外的发布副本（../dota2-kb-site/index.html）——
    # 它不归 git 管、靠每轮手工 cp，落后了只能在汇总行里报；副本落后逐条 warn，不存在记
    # 「未见」（不当作通过，也不判 error：换个 clone 就没有这个同级目录）。
    _pf_report = None
    _pf_diffs = _pf_leaves = _pf_site_same = _pf_site_extras = None
    _pf_site_extras_shadow = _pf_site_extras_shadow_differs = None
    try:
        import check_page_freshness as _cpf

        _pf_report = _cpf.build_report()
        _pf_diffs = _pf_report["diff_count"]
        _pf_leaves = _pf_report["leaf_count"]
        _sc = _pf_report.get("site_copy") or {}
        _extras = _sc.get("extras") or []
        _pf_site_extras = len(_extras)
        # 第 468 轮：extras 逐件分类（与 docs/ 同名 = docs-shadow，并记字节是否与 docs/ 相同；否则 orphan）。
        _extras_detail = _sc.get("extras_detail") or []
        _extras_shadow = [d for d in _extras_detail if d.get("kind") == "docs-shadow"]
        _pf_site_extras_shadow = len(_extras_shadow)
        _pf_site_extras_shadow_differs = sum(
            1 for d in _extras_shadow if d.get("same_as_docs") is False
        )
        if _extras:
            _extra_text = "；副本目录 %s 另有 %d 个额外文件不在比对内（%s）——不归 git 管，勿在该目录执行旧构建器以免覆盖副本" % (
                _sc.get("dir", "../dota2-kb-site"), len(_extras), "、".join(_extras))
            if _extras_detail:
                _extra_text += "；其中 %d 个与 docs/ 同名（字节与 docs/ 不同 %d 个、相同 %d 个）、无同名 %d 个" % (
                    _pf_site_extras_shadow,
                    _pf_site_extras_shadow_differs,
                    _pf_site_extras_shadow - _pf_site_extras_shadow_differs,
                    len(_extras_detail) - _pf_site_extras_shadow,
                )
        else:
            _extra_text = "；副本目录无额外文件"
        if not _sc.get("present"):
            _pf_site_same = None
            _site_text = "发布副本 %s 未见（未比对）" % _sc.get("path")
        else:
            _pf_site_same = bool(_sc.get("same"))
            if _pf_site_same:
                _site_text = "发布副本 %s 与仓库页逐字节一致（%d 字节）" % (_sc["path"], _sc.get("site_bytes", 0))
            else:
                _site_text = "发布副本 %s 落后于仓库页（仓库 %s 字节 vs 副本 %s 字节）" % (
                    _sc["path"], _sc.get("repo_bytes"), _sc.get("site_bytes"))
        INFO.append(
            "page_freshness: %s 与现源一致=%s（版本 %s，比对 %d 个顶层键、%d 个叶值，忽略 %s；差异 %d 处）；%s%s"
            % (
                _pf_report["page"],
                "是" if _pf_report["ok"] else "否",
                _pf_report.get("version"),
                _pf_report["top_keys"],
                _pf_report["leaf_count"],
                ", ".join(_pf_report["ignored"]),
                _pf_report["diff_count"],
                _site_text,
                _extra_text,
            )
        )
        for _d in _pf_report["diffs"]:
            warn(
                "page_freshness %s %s | page=%s | fresh=%s"
                % (_d["kind"], _d["path"], str(_d["page"])[:80], str(_d["fresh"])[:80])
            )
        if _sc.get("present") and not _sc.get("same"):
            warn(
                "page_freshness 发布副本落后 %s | 仓库 %s 字节 sha=%s | 副本 %s 字节 sha=%s"
                % (
                    _sc.get("path"),
                    _sc.get("repo_bytes"),
                    str(_sc.get("repo_sha256"))[:12],
                    _sc.get("site_bytes"),
                    str(_sc.get("site_sha256"))[:12],
                )
            )
    except Exception as _e:  # noqa: BLE001
        err(f"check_page_freshness: 接入运行失败 {type(_e).__name__}: {_e}")

    # ---- README 目录清单软检查（scripts/check_script_inventory.py，第 461 轮接 scripts/、第 462 轮扩 data/、第 463 轮扩 docs/ 与 schema/、第 464 轮补行尾注释、第 466 轮扩顶层文件、第 467 轮扩顶层目录）----
    # README 目录树的 scripts/、data/、docs/、schema/ 段靠手写，目录一变就会落后（第460轮记下的待办）。
    # 这里直接 import 同一份实现取报告：通过时按子树各报一条 info 并报分母（登记数、实际数），
    # 未登记 / 幽灵条目逐条 warn、不判 error、不改退出码；第 464 轮起再报一条注释 info
    # （文件行数、未注释数、生成物条数与缺脚本名数），异常逐条 warn。
    _si_report = None
    _si_undoc = _si_ghost = None
    _si_part_undoc = {"data": None, "docs": None, "schema": None, "top": None, "top_dirs": None}
    _si_part_ghost = {"data": None, "docs": None, "schema": None, "top": None, "top_dirs": None}
    _si_anno_uncommented = None
    _si_anno_prefixed = None
    _si_anno_prefix_invalid = None
    _si_anno_scope_invalid = None
    _si_anno_missing = None
    _si_runbook_missing = None
    _si_runbook_ghost = None
    _si_runbook_role_mismatch = None
    _si_runbook_prose = None
    _si_runbook_prose_only = None
    try:
        _scripts_dir_si = os.path.dirname(os.path.abspath(__file__))
        if _scripts_dir_si not in sys.path:
            sys.path.insert(0, _scripts_dir_si)
        import check_script_inventory as _csi

        _si_report = _csi.build_report()
        _si_undoc = _si_report["counts"]["undocumented"]
        _si_ghost = _si_report["counts"]["ghost"]
        _si_parts = (
            ("data", _si_report["data"]),
            ("docs", _si_report["docs"]),
            ("schema", _si_report["schema"]),
        )
        _si_top = _si_report.get("top") or {}
        _si_top_dirs = _si_report.get("top_dirs") or {}
        INFO.append(
            "script_inventory: README 目录树 scripts/ 已登记 %d 支、实际 %d 支（未登记 %d、幽灵 %d）%s"
            % (
                _si_report["counts"]["documented"],
                _si_report["counts"]["actual"],
                _si_undoc,
                _si_ghost,
                "" if _si_report["ok"] else "；解析异常 %s" % _si_report.get("parse_error"),
            )
        )
        for _label, _part in _si_parts:
            _si_part_undoc[_label] = len(_part["undocumented"])
            _si_part_ghost[_label] = len(_part["ghost"])
            INFO.append(
                "script_inventory: README 目录树 %s/ 已登记 %d 份、实际 %d 份（未登记 %d、幽灵 %d）"
                % (
                    _label,
                    len(_part["documented"]),
                    len(_part["actual"]),
                    _si_part_undoc[_label],
                    _si_part_ghost[_label],
                )
            )
        _si_part_undoc["top"] = len(_si_top.get("undocumented", []))
        _si_part_ghost["top"] = len(_si_top.get("ghost", []))
        INFO.append(
            "script_inventory: README 目录树顶层文件（根目录 *.md / *.json）已登记 %d 份、实际 %d 份（未登记 %d、幽灵 %d）"
            % (
                len(_si_top.get("documented", [])),
                len(_si_top.get("actual", [])),
                _si_part_undoc["top"],
                _si_part_ghost["top"],
            )
        )
        _si_part_undoc["top_dirs"] = len(_si_top_dirs.get("undocumented", []))
        _si_part_ghost["top_dirs"] = len(_si_top_dirs.get("ghost", []))
        INFO.append(
            "script_inventory: README 目录树顶层目录（根目录非点目录）已登记 %d 个、实际 %d 个（未登记 %d、幽灵 %d）"
            % (
                len(_si_top_dirs.get("documented", [])),
                len(_si_top_dirs.get("actual", [])),
                _si_part_undoc["top_dirs"],
                _si_part_ghost["top_dirs"],
            )
        )
        _si_anno = _si_report.get("annotations") or {}
        _si_anno_uncommented = len(_si_anno.get("uncommented", []))
        _si_anno_prefixed = _si_anno.get("prefixed", 0)
        _si_anno_prefix_missing = len(_si_anno.get("prefix_missing", []))
        _si_anno_prefix_unknown = len(_si_anno.get("prefix_unknown", []))
        _si_anno_prefix_invalid = _si_anno_prefix_missing + _si_anno_prefix_unknown
        _si_anno_scope_invalid = len(_si_anno.get("prefix_scope_invalid", []))
        _si_anno_missing = len(_si_anno.get("generated_missing_script", []))
        INFO.append(
            "script_inventory: README 目录树文件行 %d 行已带注释 %d 行（未注释 %d）；"
            "职责前缀在词表内 %d/%d（缺前缀 %d、未知前缀 %d、作用域不符 %d）；"
            "data/ 生成物 %d 条写明真实脚本名 %d 条（缺 %d）"
            % (
                _si_anno.get("entries", 0),
                _si_anno.get("commented", 0),
                _si_anno_uncommented,
                _si_anno_prefixed,
                _si_anno.get("entries", 0),
                _si_anno_prefix_missing,
                _si_anno_prefix_unknown,
                _si_anno_scope_invalid,
                _si_anno.get("generated", 0),
                _si_anno.get("generated_named", 0),
                _si_anno_missing,
            )
        )
        for _n in _si_anno.get("uncommented", []):
            warn("script_inventory 目录树行缺少行尾注释：%s（文件行须有 # 注释）" % _n)
        for _n in _si_anno.get("prefix_missing", []):
            warn("script_inventory 目录树行注释缺少职责前缀：%s（须以 职责： 开头且职责在检查器词表内）" % _n)
        for _n in _si_anno.get("prefix_unknown", []):
            warn("script_inventory 目录树行注释职责前缀不在词表：%s（前缀：%s）" % (_n.get("file"), _n.get("prefix")))
        for _n in _si_anno.get("prefix_scope_invalid", []):
            warn("script_inventory 目录树行注释职责前缀不在该作用域允许集合：%s（前缀：%s，作用域：%s）" % (_n.get("file"), _n.get("prefix"), _n.get("scope")))
        for _n in _si_anno.get("generated_missing_script", []):
            warn("script_inventory 生成物未写明真实脚本名：%s（注释含「生成物」须写出 scripts/ 里存在的 *.py/*.sh）" % _n)
        if _si_anno.get("parse_error"):
            warn("script_inventory README 目录树解析失败（注释检查）：%s" % _si_anno["parse_error"])
        # 第472轮：README 口径说明表与收尾命令块正文提到的 scripts/ 脚本名，与职责属审计/软检查/收尾同步的实际脚本双向比对。
        _si_runbook = _si_report.get("runbook") or {}
        _si_runbook_missing = len(_si_runbook.get("missing", []))
        _si_runbook_ghost = len(_si_runbook.get("ghost", []))
        _si_runbook_role_mismatch = len(_si_runbook.get("role_mismatch", []))
        _si_runbook_prose = len(_si_runbook.get("prose_mentioned", []))
        _si_runbook_prose_only = len(_si_runbook.get("prose_only", []))
        INFO.append(
            "script_inventory: README 口径表与收尾命令块提及 scripts/ 脚本 %d 支、说明正文另提及 %d 支（其中仅正文 %d 支）；"
            "目录树职责属审计/软检查/收尾同步的实际脚本 %d 支（未提及 %d、幽灵 %d、角色不符 %d；幽灵与角色不符含正文提及）"
            % (
                len(_si_runbook.get("mentioned", [])),
                _si_runbook_prose,
                _si_runbook_prose_only,
                len(_si_runbook.get("expected", [])),
                _si_runbook_missing,
                _si_runbook_ghost,
                _si_runbook_role_mismatch,
            )
        )
        for _n in _si_runbook.get("missing", []):
            warn("script_inventory 口径表与收尾命令块未提及脚本：%s（目录树职责属审计/软检查/收尾同步，说明正文提及不算已提及）" % _n)
        for _n in _si_runbook.get("ghost", []):
            warn("script_inventory 口径表、收尾命令块或说明正文提及的脚本不存在：%s（scripts/ 无此文件）" % _n)
        for _n in _si_runbook.get("role_mismatch", []):
            warn("script_inventory 口径表、收尾命令块或说明正文提及的脚本职责不属审计/软检查/收尾同步：%s（当前职责：%s）" % (_n.get("file"), _n.get("role")))
        if _si_runbook.get("parse_error"):
            warn("script_inventory README 口径表或收尾命令块解析失败：%s" % _si_runbook["parse_error"])
        for _n in _si_report["undocumented"]:
            warn("script_inventory 未登记 %s（scripts/ 有、README 目录树未列）" % _n)
        for _n in _si_report["ghost"]:
            warn("script_inventory 幽灵条目 %s（README 目录树有、scripts/ 无此文件）" % _n)
        if _si_report.get("parse_error"):
            warn("script_inventory README 目录树解析失败：%s" % _si_report["parse_error"])
        for _label, _part in _si_parts:
            for _n in _part["undocumented"]:
                warn("%s_inventory 未登记 %s（%s/ 有、README 目录树未列）" % (_label, _n, _label))
            for _n in _part["ghost"]:
                warn("%s_inventory 幽灵条目 %s（README 目录树有、%s/ 无此文件）" % (_label, _n, _label))
            if _part.get("parse_error"):
                warn("%s_inventory README 目录树解析失败：%s" % (_label, _part["parse_error"]))
        for _n in _si_top.get("undocumented", []):
            warn("top_inventory 未登记 %s（仓库根有、README 目录树顶层未列）" % _n)
        for _n in _si_top.get("ghost", []):
            warn("top_inventory 幽灵条目 %s（README 目录树顶层有、仓库根无此文件）" % _n)
        if _si_top.get("parse_error"):
            warn("top_inventory README 目录树解析失败：%s" % _si_top["parse_error"])
        for _n in _si_top_dirs.get("undocumented", []):
            warn("top_dirs_inventory 未登记 %s（仓库根有、README 目录树顶层未列）" % _n)
        for _n in _si_top_dirs.get("ghost", []):
            warn("top_dirs_inventory 幽灵条目 %s（README 目录树顶层有、仓库根无此目录）" % _n)
        if _si_top_dirs.get("parse_error"):
            warn("top_dirs_inventory README 目录树解析失败：%s" % _si_top_dirs["parse_error"])
    except Exception as _e:  # noqa: BLE001
        err(f"check_script_inventory: 接入运行失败 {type(_e).__name__}: {_e}")

    # ---- 自检汇总报告收尾一致性软检查（第509轮）----
    _ss_ok = None
    _ss_live = None
    _ss_suites = None
    _ss_cases = None
    _ss_problems = None
    try:
        import contextlib as _ss_ctx
        import io as _ss_io
        import tempfile as _ss_tempfile

        with _ss_tempfile.TemporaryDirectory() as _ss_td:
            _ss_tmp = os.path.join(_ss_td, "selftest_summary_report.json")
            _ss_buf = _ss_io.StringIO()
            with _ss_ctx.redirect_stdout(_ss_buf):
                _run_selftest_all(summary_path=_ss_tmp)
            try:
                with open(_ss_tmp, encoding="utf-8") as _ss_f:
                    _ss_live = json.load(_ss_f)
            except Exception:  # noqa: BLE001
                _ss_live = None
        _ss_res = _selftest_summary_report_check(live_summary=_ss_live)
        _ss_ok = _ss_res["ok"]
        _ss_suites = _ss_res["suite_total"]
        _ss_cases = _ss_res["case_total"]
        _ss_problems = len(_ss_res["problems"])
        if _ss_res["ok"]:
            INFO.append(
                "selftest_summary: %s 与实时七套聚合一致（套件 %s、用例 %s、ok=true）"
                % (SELFTEST_SUMMARY_LABEL, _ss_suites, _ss_cases)
            )
        else:
            INFO.append(
                "selftest_summary: %s 一致性检查未通过（%d 项问题；套件 %s、用例 %s）"
                % (SELFTEST_SUMMARY_LABEL, _ss_problems, _ss_suites, _ss_cases)
            )
            for _p in _ss_res["problems"]:
                warn("selftest_summary 异常：%s" % _p)
    except Exception as _e:  # noqa: BLE001
        _ss_fail = _selftest_summary_intake_failure(_e)
        _ss_ok = _ss_fail["ok"]
        _ss_suites = _ss_fail["suite_total"]
        _ss_cases = _ss_fail["case_total"]
        _ss_problems = _ss_fail["problems"]
        INFO.append(_ss_fail["info"])
        err(_ss_fail["error"])

    # ---- 加点方案审计与加点预算报告实时重算（第511轮接入收尾一致性）----
    _spa_report = None
    _clb_report = None
    try:
        _scripts_dir_live = os.path.dirname(os.path.abspath(__file__))
        if _scripts_dir_live not in sys.path:
            sys.path.insert(0, _scripts_dir_live)
        import audit_skill_plans as _asp_live
        _spa_report = _asp_live.build_report()
    except Exception as _e:  # noqa: BLE001
        err(f"audit_skill_plans: 接入运行失败 {type(_e).__name__}: {_e}")
    try:
        import check_leveling_budget as _clb_live
        _clb_report = _clb_live.build_report()
    except Exception as _e:  # noqa: BLE001
        err(f"check_leveling_budget: 接入运行失败 {type(_e).__name__}: {_e}")

    # ---- 五份实时重算软检查报告落盘一致性软检查（第510轮三份，第511轮扩到五份）----
    _lr_ok = _lr_checked = _lr_drifted = _lr_problems = _lr_semantic = None
    _lr_lives = {}
    try:
        _lr_lives = {
            "data/count_claim_report.json": _cc_report,
            "data/page_freshness_report.json": _pf_report,
            "data/script_inventory_report.json": _si_report,
            "data/leveling_budget_report.json": _clb_report,
            "data/skill_plan_audit.json": _spa_report,
        }
        _lr_res = _closing_reports_check(_lr_lives)
        _lr_ok = _lr_res["ok"]
        _lr_checked = _lr_res["checked"]
        _lr_drifted = _lr_res["drifted"]
        _lr_semantic = _lr_res["semantic"]
        _lr_problems = len(_lr_res["problems"])
        if _lr_res["ok"]:
            INFO.append(
                "closing_reports: 五份收尾软检查报告与实时重算及关键分母语义校验一致"
                "（count_claim_report、page_freshness_report、script_inventory_report、"
                "leveling_budget_report、skill_plan_audit；顶层键 %s；语义问题 0）"
                % "/".join(str(_lr_res["results"][label]["top_keys"]) for label, _ in CLOSING_REPORT_SPECS)
            )
        else:
            INFO.append(
                "closing_reports: 收尾一致性检查未通过（%d 项问题；已查 %d 份、漂移 %d 份、语义问题 %d 份）"
                % (_lr_problems, _lr_checked, _lr_drifted, _lr_semantic)
            )
            for _p in _lr_res["problems"]:
                warn("closing_reports 异常：%s" % _p)
    except Exception as _e:  # noqa: BLE001
        _lr_fail = _closing_reports_intake_failure(_e)
        _lr_ok = _lr_fail["ok"]
        _lr_checked = _lr_fail["checked"]
        _lr_drifted = _lr_fail["drifted"]
        _lr_semantic = _lr_fail["semantic"]
        _lr_problems = _lr_fail["problems"]
        INFO.append(_lr_fail["info"])
        err(_lr_fail["error"])


    _counts_533 = {
        "heroes": len(hero_ids),
        "rules": len(rule_ids),
        "inference": len(inf_ids),
        "count_claims": _cc_claims,
        "count_claims_untagged": _cc_untagged,
        "count_claims_unresolved": _cc_unresolved,
        "page_freshness_diffs": _pf_diffs,
        "page_freshness_leaves": _pf_leaves,
        "page_freshness_site_copy_same": _pf_site_same,
        "page_freshness_site_extras": _pf_site_extras,
        "page_freshness_site_extras_shadow": _pf_site_extras_shadow,
        "page_freshness_site_extras_shadow_differs": _pf_site_extras_shadow_differs,
        "script_inventory_undocumented": _si_undoc,
        "script_inventory_ghost": _si_ghost,
        "data_inventory_undocumented": _si_part_undoc["data"],
        "data_inventory_ghost": _si_part_ghost["data"],
        "docs_inventory_undocumented": _si_part_undoc["docs"],
        "docs_inventory_ghost": _si_part_ghost["docs"],
        "schema_inventory_undocumented": _si_part_undoc["schema"],
        "schema_inventory_ghost": _si_part_ghost["schema"],
        "top_inventory_undocumented": _si_part_undoc["top"],
        "top_inventory_ghost": _si_part_ghost["top"],
        "top_dirs_inventory_undocumented": _si_part_undoc["top_dirs"],
        "top_dirs_inventory_ghost": _si_part_ghost["top_dirs"],
        "annotations_uncommented": _si_anno_uncommented,
        "annotations_prefixed": _si_anno_prefixed,
        "annotations_prefix_invalid": _si_anno_prefix_invalid,
        "annotations_prefix_scope_invalid": _si_anno_scope_invalid,
        "annotations_generated_missing_script": _si_anno_missing,
        "runbook_missing": _si_runbook_missing,
        "runbook_ghost": _si_runbook_ghost,
        "runbook_role_mismatch": _si_runbook_role_mismatch,
        "runbook_prose_mentioned": _si_runbook_prose,
        "runbook_prose_only": _si_runbook_prose_only,
        "selftest_summary_ok": _ss_ok,
        "selftest_summary_suites": _ss_suites,
        "selftest_summary_cases": _ss_cases,
        "selftest_summary_problems": _ss_problems,
        "skill_plan_audit_checked": (_spa_report or {}).get("checked") if isinstance(_spa_report, dict) else None,
        "skill_plan_audit_strict": (_spa_report or {}).get("strict_convention") if isinstance(_spa_report, dict) else None,
        "skill_plan_audit_legacy": (_spa_report or {}).get("legacy_convention") if isinstance(_spa_report, dict) else None,
        "skill_plan_audit_data_gaps": len(_spa_report["data_gaps"]) if isinstance(_spa_report, dict) and isinstance(_spa_report.get("data_gaps"), list) else None,
        "skill_plan_audit_errors": len(_spa_report["errors"]) if isinstance(_spa_report, dict) and isinstance(_spa_report.get("errors"), list) else None,
        "skill_plan_audit_warnings": len(_spa_report["warnings"]) if isinstance(_spa_report, dict) and isinstance(_spa_report.get("warnings"), list) else None,
        "skill_plan_audit_plans": ((_spa_report or {}).get("counts") or {}).get("plans") if isinstance(_spa_report, dict) and isinstance(_spa_report.get("counts"), dict) else None,
        "leveling_budget_checked_strict": (_clb_report or {}).get("checked_strict") if isinstance(_clb_report, dict) else None,
        "leveling_budget_errors": (_clb_report or {}).get("error_count") if isinstance(_clb_report, dict) else None,
        "leveling_budget_variants": (_clb_report or {}).get("variant_count") if isinstance(_clb_report, dict) else None,
        "closing_reports_ok": _lr_ok,
        "closing_reports_checked": _lr_checked,
        "closing_reports_drifted": _lr_drifted,
        "closing_reports_semantic": _lr_semantic,
        "closing_reports_problems": _lr_problems,
        "schema_contract_definitions": len(_SCHEMA_CONTRACT_SPECS) if _schema_problem_count == 0 else 0,
        "schema_contract_problems": _schema_problem_count,
        "quality_report_contract_problems": 0,
        "quality_report_contract_count_keys": len(_QUALITY_COUNTS_KEYS),
    }
    # 第555轮：独立读取磁盘两份页面文件的字节与 SHA256，与 page_freshness 报告的副本指纹及 index 版本对齐。
    _disk_fp_555 = {}
    for _fp_nm, _fp_path in (
        ("repo", os.path.join(ROOT, "docs", "index.html")),
        ("site", os.path.join(ROOT, "..", "dota2-kb-site", "index.html")),
    ):
        _fp_b = _fp_s = None
        try:
            if os.path.isfile(_fp_path):
                with open(_fp_path, "rb") as _fp_f:
                    _fp_data = _fp_f.read()
                _fp_b = len(_fp_data)
                _fp_s = hashlib.sha256(_fp_data).hexdigest()
        except OSError:
            _fp_b = _fp_s = None
        _disk_fp_555[_fp_nm + "_bytes"] = _fp_b
        _disk_fp_555[_fp_nm + "_sha256"] = _fp_s
    _xc_issues_533 = _closing_counts_crosscheck_issues(_counts_533, _lr_lives, _ss_live)
    _xc_issues_533 += _closing_index_align_issues(_lr_lives, idx, _disk_fp_555)
    if _xc_issues_533:
        for _xci in _xc_issues_533:
            ERRORS.append("closing_counts_crosscheck: %s" % _xci)
        INFO.append(
            "closing_counts_crosscheck: 五份收尾报告与自检汇总同 counts 分源计数交叉核对未通过（%d 项问题）"
            % len(_xc_issues_533)
        )
    else:
        INFO.append(
            "closing_counts_crosscheck: 五份收尾报告与自检汇总同 counts 分源计数交叉核对一致"
            "（count_claim/page_freshness/script_inventory 五分区与注释与说明正文/skill_plan_audit/leveling_budget/selftest/index 版本与磁盘页指纹；问题 0）"
        )

    INFO.append(
        "quality_report_contract: 自校核本报告顶层 %d 键、counts %d 键、info 标签序列 %d 条、info 正文分母同源与列表行格式"
        "（列表计数守恒、非负整数非 bool、分项关系与收尾标志；问题 0）"
        % (len(_QUALITY_REPORT_TOP_KEYS), len(_QUALITY_COUNTS_KEYS), len(INFO) + 1)
    )

    report = {
        "generated_by": "scripts/quality_audit.py",
        "error_count": len(ERRORS),
        "warning_count": len(WARNINGS),
        "info_count": len(INFO),
        "errors": ERRORS,
        "warnings": WARNINGS,
        "infos": INFO,
        "counts": _counts_533,
    }
    _qr_issues_531 = _quality_report_contract_issues(report)
    if _qr_issues_531:
        for _qri in _qr_issues_531:
            ERRORS.append("quality_report_contract: %s" % _qri)
        report["errors"] = ERRORS
        report["error_count"] = len(ERRORS)
        report["counts"]["quality_report_contract_problems"] = len(_qr_issues_531)
        if isinstance(report.get("infos"), list) and report["infos"]:
            report["infos"][-1] = report["infos"][-1].replace(
                "问题 0", "问题 %d" % len(_qr_issues_531))
    rc = 0 if not ERRORS else 1
    if "--write-report" in sys.argv:
        wrc = write_report(report)
        if wrc:
            rc = wrc
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())
