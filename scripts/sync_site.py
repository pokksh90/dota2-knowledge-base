#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""sync_site.py — 把仓库页 docs/index.html 同步到仓库外发布副本，并在写入之后核对两侧字节指纹。

第469轮新增。此前收尾靠手工 `cp docs/index.html ../dota2-kb-site/index.html`：
漏跑、跑错目录或复制到一半，都只能等随后的 check_page_freshness 事后发现，
而「这一步到底跑过没有」在仓库里没有任何痕迹。本脚本把「复制」与「校验」合成一步：
  1. 读仓库页 docs/index.html 的字节数，算整文件 SHA256（源不存在直接报错，不写任何文件）；
  2. 发布副本目录 ../dota2-kb-site/ 不存在时报错返回、不自动新建目录
     （目录被改名或换了机器时静默新建，只会把副本写到错误位置并让「副本存在」看起来成立）；
  3. 副本已与源逐字节相同（字节数与 SHA256 都相等）则不再写，打印 already-same；
  4. 否则把源整文件写到副本，写完重新读两侧文件各算一次字节数与 SHA256，
     只有两侧一致才成功返回；写后不一致返回非零，不靠「没抛异常」当成功；
  5. --check 只比对不写：相同返回 0、不同返回 1、源或副本目录/副本文件缺失返回 2。
不重建页面（重建只用仓库里的 python3 docs/build.py）、不调用 git、不读写任何 JSON 报告，
打印的字节数与 SHA256 都是现场读数，不落进文档当常量。

第470轮补充 --selftest：第469轮的三态与「写后不一致」分支只在真实仓库与发布副本上
手工验证过一次，改动本脚本后没有可重复的回归手段。--selftest 在系统临时目录里搭一份
最小布局（临时 docs/index.html 与临时发布目录），逐个覆盖：源页缺失、发布目录缺失
（且不自动新建）、目录在但副本文件缺失时 --check 返 2 不写、写模式新建并核对、副本
不同时 --check 返 1 且不改副本、写模式覆盖后两侧一致、已一致时不重写（mtime 不动）、
以及注入一个故意写坏内容的 copier 来走「写后不一致」返回 1 的分支。全部在临时目录内
完成、自动清理，不碰仓库文件与真实发布副本，也不调用 git。

第478轮补边界用例：路径存在但不是普通文件、源页或副本不可读、写入抛权限错误等异常
此前没有样例走到过去。sync_page 新增可注入的 reader 参数（默认 sha256_file），把源页
与副本读取包进 OSError 捕获并打印定位信息返回 2，副本路径存在但不是普通文件时返回 2
且不覆盖，写入抛 OSError 时返回 2 且不把「没抛到上层」当成功，写后校验读取失败返回 1；
--selftest 在原有八条之外再跑六条：发布目录被普通文件占据、发布目录内额外文件在同步
后保持原样、源页读取权限错误、副本读取权限错误、copier 抛权限错误、副本路径被目录
占据；合计十四条，全部仍在临时目录内完成。

第481轮补 --check 与诊断定位：第478轮补的六条边界用例只看返回码与副本文件状态，
--check 在副本路径被目录占据或断链符号链接时是否也返 2 没有专门样例，
各失败分支打印的定位前缀（源页 page_label、副本文件 file_label、发布目录 dir_label）
也没有断言，标签拼错或漏打时自检仍会全过。sync_page 行为不变，--selftest 在原有
十四条之后再跑八条：--check 遇到副本路径是目录返 2 且诊断含 file_label、--check
遇到断链符号链接返 2 且不动符号链接、源页缺失含 page_label、发布目录缺失含
dir_label、源页不可读含 page_label、副本不可读含 file_label、copier 抛权限错误
含 file_label、写后不一致含 file_label 与两侧读数；合计二十二条，全部仍在
临时目录内完成、不碰仓库文件与真实发布副本。

第486轮补输出路径卫生断言：--selftest 只打印逐例 PASS/FAIL 与相对标签，但「输出里不含
真实仓库绝对路径或临时目录绝对路径」此前只是约定，没有用例把守。--selftest 在既有二十二条
之后再跑两条：已记录的逐例结果行不含仓库根路径；第481轮八条诊断输出使用 <tmp>/ 占位标签，
不含仓库根路径也不含临时目录绝对路径；合计二十四条，仍不碰仓库文件与真实发布副本。

第489轮补写后重读失败用例：第478轮把「写后校验读取失败」的返回码定为 1，但 --selftest 里
没有样例走到过该分支（注入的 reader 只在读源页或读旧副本时抛错，走的是返回 2 的路径）。
--selftest 在既有二十四条之后再跑四条：写后重读源页抛 OSError 返回 1、副本保持刚复制好的
逐字节内容且不打印 synced；写后重读副本抛 OSError 返回 1（即使两侧字节已一致也不能
把「读不到」当成功），诊断含 file_label；副本原本不存在时写后新建再重读副本失败仍返回 1
且新副本内容完整；两条写后重读失败的诊断都是单行「写后校验读取失败：<tmp>/...」且不泄露
临时目录；合计二十八条，仍全部在临时目录内完成。

第 498 轮：自检里的路径卫生断言从内联子串判断改为 _path_leaks(text, paths) 的路径词边界口径
（与 quality_audit._path_leaks 第 497 轮一致：针后遇字母/数字/下划线/连字符/点/反斜杠视为更长名字跳过，
斜杠与分隔符/结尾命中；针前遇路径名字符跳过），并新增一条正负用例：同名前缀兄弟目录与嵌在更长
路径尾部的同名片段不命中，子路径与带分隔符的精确路径仍命中；自检二十八条→二十九条。

用法：python3 scripts/sync_site.py [--check | --selftest]

第 499 轮：新增本地 _exception_summary(exc, base=None)，把仓库根、base 目录与异常自带的绝对
filename/filename2 换成 <file> 占位符并把多行异常压成单行（与 quality_audit 第 491 轮同口径）；
sync_page() 的仓库页不可读、副本不可读、写入失败三行诊断在既有占位标签后追加
「异常类型名: 摘要」（base 取对应目录），写后校验读取失败仍保持既有精确单行标签不变；
自检追加一条：SyntaxError 摘要占位压行且不含临时目录/仓库根，三条失败诊断含异常类型与
占位摘要且路径干净；自检二十九条→三十条。

第 501 轮：给本地 _path_leaks 补一条自检用例（用例名 path-hygiene-guard-dedupes-needles-and-resumes-scan）：
逆序文本配正序针表且混入重复针与空串时，返回表仍严格按传入针序去重；同一段文本先被同名前缀
兄弟目录与嵌入路径尾部边界拒绝后，扫描从下一位置继续并在后续合法子路径处命中。自检三十条→三十一条。

第 505 轮：给既有的整段自检输出与捕获诊断路径卫生断言补一条注入路径正向探针用例
（output-hygiene-guard-turns-red-on-injected-repo-and-temp-paths）：把仓库根嵌进 selftest 风格
文本、把临时目录嵌进诊断风格文本，分别断言 _path_leaks 严格返回 [ROOT] 与 [td]，并用
joined_out 对 ROOT、captured_diag 对 td 与 os.path.abspath(td) 再确认干净输出返回空表，
避免恒空守卫让原两条断言空转；自检三十一条→三十二条，仍不碰真实仓库与发布副本。

第 507 轮：把第505轮的独立 "probe " 注入文本改拼进与实际记录行同格式的 joined_out 与
captured_diag 通道（root_line 含 ROOT/README.md、temp_line 含 td/x.py），并追加一条
output-hygiene-guard-turns-red-on-injected-record-needle-order 用例：把两通道与两条记录行
拼成 dual_channel，按 (ROOT, td, abspath(td)) 针表断言返回 [ROOT, td]、按
(td, ROOT, abspath(td)) 断言返回 [td, ROOT]，两条原始通道仍分别对单针为空表；
自检三十二条→三十三条，仍不碰真实仓库与发布副本。
"""
import contextlib
import hashlib
import io
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, "docs", "index.html")
DEPLOY_DIR = os.path.normpath(os.path.join(ROOT, os.pardir, "dota2-kb-site"))
DEPLOY = os.path.join(DEPLOY_DIR, "index.html")
CHUNK = 1 << 20


def sha256_file(path):
    """整文件 SHA256（与 check_page_freshness.py 同口径，按 1 MiB 分块读）。"""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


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


def sync_page(page, deploy_dir, check_only=False, copier=None,
              page_label="docs/index.html", dir_label="../dota2-kb-site/",
              file_label="../dota2-kb-site/index.html", reader=None):
    """把 page 同步到 deploy_dir/index.html；返回退出码（0 成功或已一致 / 1 写后不一致 / 2 缺失、不可读或写入失败）。"""
    deploy = os.path.join(deploy_dir, "index.html")
    read_sha = reader or sha256_file
    if not os.path.isfile(page):
        print("sync_site: 仓库页缺失：%s" % page_label)
        return 2
    if not os.path.isdir(deploy_dir):
        print("sync_site: 发布副本目录缺失：%s（不自动新建）" % dir_label)
        return 2
    try:
        src_bytes = os.path.getsize(page)
        src_sha = read_sha(page)
    except OSError as e:
        print("sync_site: 仓库页不可读：%s (%s: %s)" % (
            page_label, type(e).__name__,
            _exception_summary(e, os.path.dirname(os.path.abspath(page)))))
        return 2
    if os.path.isfile(deploy):
        try:
            dst_bytes = os.path.getsize(deploy)
            dst_sha = read_sha(deploy)
        except OSError as e:
            print("sync_site: 副本不可读：%s (%s: %s)" % (
                file_label, type(e).__name__, _exception_summary(e, deploy_dir)))
            return 2
        if dst_bytes == src_bytes and dst_sha == src_sha:
            print("sync_site: already-same bytes=%d sha256=%s" % (src_bytes, src_sha))
            return 0
        if check_only:
            print("sync_site: differs src=%d/%s dst=%d/%s" % (src_bytes, src_sha, dst_bytes, dst_sha))
            return 1
        print("sync_site: overwrite dst=%d/%s" % (dst_bytes, dst_sha))
    elif os.path.lexists(deploy):
        print("sync_site: 副本路径不是普通文件：%s" % file_label)
        return 2
    else:
        if check_only:
            print("sync_site: 副本文件缺失：%s" % file_label)
            return 2
        print("sync_site: create %s" % file_label)
    try:
        (copier or shutil.copyfile)(page, deploy)
    except OSError as e:
        print("sync_site: 写入失败：%s (%s: %s)" % (
            file_label, type(e).__name__, _exception_summary(e, deploy_dir)))
        return 2
    try:
        a_bytes = os.path.getsize(page)
        a_sha = read_sha(page)
        b_bytes = os.path.getsize(deploy)
        b_sha = read_sha(deploy)
    except OSError:
        print("sync_site: 写后校验读取失败：%s" % file_label)
        return 1
    if a_bytes == b_bytes and a_sha == b_sha:
        print("sync_site: synced bytes=%d sha256=%s" % (b_bytes, b_sha))
        return 0
    print("sync_site: 写后不一致：%s src=%d/%s dst=%d/%s" % (file_label, a_bytes, a_sha, b_bytes, b_sha))
    return 1


def _write_bytes(path, data):
    with open(path, "wb") as f:
        f.write(data)


def _read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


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
    """在系统临时目录里自检三态、写后不一致与读取/写入边界分支；不碰仓库文件与真实发布副本。"""
    cases = []
    emitted = []

    def record(name, ok):
        cases.append((name, ok))
        line = "sync_site: selftest %s %s" % ("PASS" if ok else "FAIL", name)
        emitted.append(line)
        print(line)

    with tempfile.TemporaryDirectory(prefix="sync_site_selftest_") as td:
        page = os.path.join(td, "docs", "index.html")
        deploy_dir = os.path.join(td, "dota2-kb-site")
        deploy = os.path.join(deploy_dir, "index.html")
        os.makedirs(os.path.dirname(page))

        def run(check_only=False, copier=None, reader=None):
            return sync_page(page, deploy_dir, check_only=check_only, copier=copier, reader=reader,
                             page_label="<tmp>/docs/index.html",
                             dir_label="<tmp>/dota2-kb-site/",
                             file_label="<tmp>/dota2-kb-site/index.html")

        # 1 源页缺失：返回 2，不创建发布目录
        record("missing-page", run() == 2 and not os.path.exists(deploy_dir))

        # 2 发布目录缺失：返回 2，不自动新建目录
        src = b"round470 synctest payload\n"
        _write_bytes(page, src)
        record("missing-deploy-dir", run() == 2 and not os.path.exists(deploy_dir))

        # 3 目录在、副本文件缺失：--check 返回 2 且不写文件
        os.makedirs(deploy_dir)
        record("missing-file-check", run(check_only=True) == 2 and not os.path.exists(deploy))

        # 4 副本文件缺失写模式：新建副本并写后核对通过，两侧逐字节相同
        record("create-then-verify", run() == 0 and os.path.isfile(deploy) and _read_bytes(deploy) == src)

        # 5 副本不同：--check 返回 1 且不改副本
        stale = b"stale bytes\n"
        _write_bytes(deploy, stale)
        record("differs-check", run(check_only=True) == 1 and _read_bytes(deploy) == stale)

        # 6 副本不同：写模式覆盖，写后核对通过，两侧一致
        record("overwrite-then-verify", run() == 0 and _read_bytes(deploy) == src)

        # 7 已逐字节一致：写模式与 --check 都返回 0，且不重写（mtime 保持旧值）
        os.utime(deploy, (1000000000, 1000000000))
        mtime_before = os.path.getmtime(deploy)
        ok_same = run() == 0 and run(check_only=True) == 0
        record("already-same-no-rewrite", ok_same and os.path.getmtime(deploy) == mtime_before)

        # 8 注入写坏内容的 copier：写后重读两侧不一致，返回 1
        _write_bytes(deploy, stale)
        record("post-write-mismatch",
               run(copier=lambda a, b: _write_bytes(b, b"broken bytes\n")) == 1
               and _read_bytes(deploy) == b"broken bytes\n")

        # 9 发布目录路径被普通文件占据：返回 2，不把该文件当目录也不在其旁新建
        not_dir = os.path.join(td, "not-a-dir")
        _write_bytes(not_dir, b"occupied\n")
        r9 = sync_page(page, not_dir,
                       page_label="<tmp>/docs/index.html",
                       dir_label="<tmp>/not-a-dir/",
                       file_label="<tmp>/not-a-dir/index.html")
        record("deploy-dir-is-file",
               r9 == 2 and _read_bytes(not_dir) == b"occupied\n"
               and not os.path.exists(os.path.join(not_dir, "index.html")))

        # 10 发布目录内额外文件：同步只改 index.html，额外文件保持原样
        _write_bytes(deploy, stale)
        extra = os.path.join(deploy_dir, "keep.txt")
        _write_bytes(extra, b"keep me\n")
        record("extra-file-preserved",
               run() == 0 and _read_bytes(deploy) == src and _read_bytes(extra) == b"keep me\n")

        # 11 源页读取抛权限错误：返回 2，不覆盖已有副本
        _write_bytes(deploy, stale)
        def deny_all(path):
            raise PermissionError("simulated read error")
        record("page-read-error",
               run(reader=deny_all) == 2 and _read_bytes(deploy) == stale)

        # 12 副本读取抛权限错误：返回 2，不写不改已有副本
        def deny_deploy(path):
            if os.path.abspath(path) == os.path.abspath(deploy):
                raise PermissionError("simulated deploy read error")
            return sha256_file(path)
        record("deploy-read-error",
               run(reader=deny_deploy) == 2 and _read_bytes(deploy) == stale)

        # 13 copier 抛权限错误：返回 2 而不是异常上抛，副本保持原样
        def deny_copy(a, b):
            raise PermissionError("simulated copy error")
        record("copier-permission-error",
               run(copier=deny_copy) == 2 and _read_bytes(deploy) == stale)

        # 14 副本路径被目录占据：返回 2，目录及其中文件不被覆盖
        os.remove(deploy)
        os.makedirs(deploy)
        child = os.path.join(deploy, "child.txt")
        _write_bytes(child, b"child\n")
        record("deploy-path-is-directory",
               run() == 2 and os.path.isdir(deploy) and _read_bytes(child) == b"child\n")

        # 第481轮追加八条：--check 遇目录/断链符号链接返 2，各失败诊断带侧别定位前缀
        def captured(**kwargs):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = run(**kwargs)
            return rc, buf.getvalue()

        file_tag = "<tmp>/dota2-kb-site/index.html"
        page_tag = "<tmp>/docs/index.html"
        dir_tag = "<tmp>/dota2-kb-site/"

        # 15 副本路径被目录占据：--check 也返回 2 且诊断含 file_label，目录内文件不动
        rc15, out15 = captured(check_only=True)
        record("check-deploy-path-is-directory",
               rc15 == 2 and file_tag in out15
               and os.path.isdir(deploy) and _read_bytes(child) == b"child\n")

        # 16 副本路径是断链符号链接：--check 返回 2 且诊断含 file_label，不删除链接也不新建目标
        shutil.rmtree(deploy)
        missing_target = os.path.join(td, "missing-target")
        os.symlink(missing_target, deploy)
        rc16, out16 = captured(check_only=True)
        record("check-broken-symlink-deploy",
               rc16 == 2 and file_tag in out16 and os.path.islink(deploy)
               and not os.path.exists(missing_target))

        # 17 源页缺失：诊断含源页 page_label
        os.remove(deploy)
        missing_page = os.path.join(td, "missing-page.html")
        buf17 = io.StringIO()
        with contextlib.redirect_stdout(buf17):
            rc17 = sync_page(missing_page, deploy_dir, page_label=page_tag,
                             dir_label=dir_tag, file_label=file_tag)
        record("missing-page-label",
               rc17 == 2 and ("仓库页缺失：" + page_tag) in buf17.getvalue())

        # 18 发布目录缺失：诊断含 dir_label，不自动新建
        missing_dir = os.path.join(td, "missing-deploy-dir")
        buf18 = io.StringIO()
        with contextlib.redirect_stdout(buf18):
            rc18 = sync_page(page, missing_dir, page_label=page_tag,
                             dir_label=dir_tag, file_label=file_tag)
        record("missing-deploy-dir-label",
               rc18 == 2 and ("发布副本目录缺失：" + dir_tag) in buf18.getvalue()
               and not os.path.exists(missing_dir))

        # 19 源页不可读：诊断含 page_label 且不覆盖既有副本
        _write_bytes(deploy, stale)
        rc19, out19 = captured(reader=deny_all)
        record("page-read-error-label",
               rc19 == 2 and page_tag in out19 and _read_bytes(deploy) == stale)

        # 20 副本不可读：诊断含 file_label 且不改既有副本
        rc20, out20 = captured(reader=deny_deploy)
        record("deploy-read-error-label",
               rc20 == 2 and file_tag in out20 and _read_bytes(deploy) == stale)

        # 21 写入抛权限错误：诊断含 file_label 且副本保持原样
        rc21, out21 = captured(copier=deny_copy)
        record("copier-error-label",
               rc21 == 2 and file_tag in out21 and _read_bytes(deploy) == stale)

        # 22 写后不一致：诊断含 file_label 与两侧读数
        rc22, out22 = captured(copier=lambda a, b: _write_bytes(b, b"broken bytes\n"))
        record("post-write-mismatch-label",
               rc22 == 1 and ("sync_site: 写后不一致" in out22 and file_tag in out22
                              and "src=" in out22 and "dst=" in out22))

        # 第489轮追加四条：写后重读源页/副本抛 OSError 返回 1，诊断带 file_label，不能当成功
        # 23 写后重读源页失败：复制已发生，副本为刚写入的 src，返回 1 且不打印 synced
        _write_bytes(deploy, stale)
        reads23 = []

        def fail_page_on_reread(path):
            reads23.append(path)
            if len(reads23) == 3:
                raise PermissionError("simulated post-write page reread error")
            return sha256_file(path)

        rc23, out23 = captured(reader=fail_page_on_reread)
        record("post-write-page-reread-error",
               rc23 == 1 and len(reads23) == 3 and _read_bytes(deploy) == src
               and ("写后校验读取失败：" + file_tag) in out23 and "synced" not in out23)

        # 24 写后重读副本失败：两侧其实已逐字节一致，读不到仍返回 1，不把未验成当成功
        _write_bytes(deploy, stale)
        reads24 = []

        def fail_deploy_on_reread(path):
            reads24.append(path)
            if len(reads24) == 4:
                raise PermissionError("simulated post-write deploy reread error")
            return sha256_file(path)

        rc24, out24 = captured(reader=fail_deploy_on_reread)
        record("post-write-deploy-reread-error",
               rc24 == 1 and len(reads24) == 4 and _read_bytes(deploy) == src
               and ("写后校验读取失败：" + file_tag) in out24 and "synced" not in out24)

        # 25 副本原本不存在：写后新建副本再重读副本失败，返回 1 且新副本内容完整
        os.remove(deploy)
        reads25 = []

        def fail_deploy_reread_after_create(path):
            reads25.append(path)
            if len(reads25) == 3:
                raise PermissionError("simulated post-create reread error")
            return sha256_file(path)

        rc25, out25 = captured(reader=fail_deploy_reread_after_create)
        record("post-write-reread-error-after-create",
               rc25 == 1 and len(reads25) == 3 and os.path.isfile(deploy)
               and _read_bytes(deploy) == src and ("写后校验读取失败：" + file_tag) in out25
               and "synced" not in out25)

        # 26 三条写后重读失败输出都以同一条占位标签诊断收尾，每份只出现一次且不带临时目录
        expected_reread = "sync_site: 写后校验读取失败：" + file_tag + "\n"
        record("post-write-reread-diagnostic-exact-line",
               out23.endswith(expected_reread) and out24.endswith(expected_reread)
               and out25.endswith(expected_reread)
               and out23.count("写后校验读取失败") == 1 and out24.count("写后校验读取失败") == 1
               and out25.count("写后校验读取失败") == 1
               and _path_leaks(out23, (td,)) == [] and _path_leaks(out24, (td,)) == []
               and _path_leaks(out25, (td,)) == [])

        abs_td = os.path.abspath(td)
        fake_mod = os.path.join(td, "pkg", "mod.py")
        syn = SyntaxError("invalid syntax\nat " + fake_mod, (fake_mod, 1, 1, "x\n", 1, 2))
        summ = _exception_summary(syn, td)
        record("exception-summary-scrubs-absolute-paths-and-collapses-lines",
               "\n" not in summ and "<file>" in summ and "invalid syntax at <file>" in summ
               and _path_leaks(summ, (td, abs_td, ROOT)) == []
               and "PermissionError: simulated read error" in out19
               and "PermissionError: simulated deploy read error" in out20
               and "PermissionError: simulated copy error" in out21
               and _path_leaks(out19 + out20 + out21, (td, abs_td, ROOT)) == [])

        sibling = td + "-extra"
        record("path-hygiene-guard-uses-word-boundaries",
               td in sibling
               and _path_leaks("at " + sibling + "/index.html", (td,)) == []
               and _path_leaks("at " + os.path.join(td, "docs", "index.html"), (td,)) == [td]
               and _path_leaks('path "' + td + '" end', (td,)) == [td]
               and _path_leaks("at /data" + td, (td,)) == [])
        order_501 = "/needle-order-501-b then /needle-order-501-a then /needle-order-501-b"
        late_501 = ("at " + sibling + "/index.html then at /data" + td
                    + " then at " + os.path.join(td, "docs", "index.html"))
        record("path-hygiene-guard-dedupes-needles-and-resumes-scan",
               _path_leaks(order_501, ("/needle-order-501-a", "/needle-order-501-b",
                                       "/needle-order-501-a", "")) == ["/needle-order-501-a", "/needle-order-501-b"]
               and _path_leaks(late_501, (td,)) == [td])

    captured_diag = "".join([out15, out16, buf17.getvalue(), buf18.getvalue(), out19, out20, out21, out22,
                             out23, out24, out25])
    joined_out = "\n".join(emitted)
    record("selftest-output-omits-repo-root",
           _path_leaks(joined_out, (ROOT,)) == [] and _path_leaks(captured_diag, (ROOT,)) == [])
    record("diagnostics-use-placeholder-labels-without-temp-path",
           "<tmp>/" in captured_diag
           and _path_leaks(captured_diag, (td, os.path.abspath(td))) == []
           and _path_leaks(captured_diag, (ROOT,)) == [])
    # 第505轮追加一条：对整段输出与捕获诊断卫生断言所用守卫做注入路径正向探针。
    # 第507轮：探针改拼与实际记录行同格式的 joined_out / captured_diag 通道，并补双针保序用例。
    root_line = "sync_site: selftest PASS fake-case at " + os.path.join(ROOT, "README.md")
    temp_line = "sync_site: selftest PASS fake-case at " + os.path.join(td, "x.py")
    record("output-hygiene-guard-turns-red-on-injected-repo-and-temp-paths",
           _path_leaks(joined_out + "\n" + root_line, (ROOT,)) == [ROOT]
           and _path_leaks(captured_diag + "\n" + temp_line,
                           (td, os.path.abspath(td))) == [td]
           and _path_leaks(joined_out, (ROOT,)) == []
           and _path_leaks(captured_diag, (td, os.path.abspath(td))) == [])
    dual_channel = joined_out + "\n" + root_line + "\n" + captured_diag + "\n" + temp_line
    record("output-hygiene-guard-turns-red-on-injected-record-needle-order",
           _path_leaks(dual_channel, (ROOT, td, os.path.abspath(td))) == [ROOT, td]
           and _path_leaks(dual_channel, (td, ROOT, os.path.abspath(td))) == [td, ROOT]
           and _path_leaks(joined_out, (ROOT,)) == []
           and _path_leaks(captured_diag, (td, os.path.abspath(td))) == [])

    passed = sum(1 for _, ok in cases if ok)
    print("sync_site: selftest %d/%d passed" % (passed, len(cases)))
    return 0 if passed == len(cases) else 1


def main(argv):
    args = argv[1:]
    if "--selftest" in args:
        return selftest()
    check_only = "--check" in args
    return sync_page(PAGE, DEPLOY_DIR, check_only=check_only)


if __name__ == "__main__":
    sys.exit(main(sys.argv))