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

用法：python3 scripts/sync_site.py [--check]
"""
import hashlib
import os
import shutil
import sys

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


def main(argv):
    check_only = "--check" in argv[1:]
    if not os.path.isfile(PAGE):
        print("sync_site: 仓库页缺失：docs/index.html")
        return 2
    if not os.path.isdir(DEPLOY_DIR):
        print("sync_site: 发布副本目录缺失：../dota2-kb-site/（不自动新建）")
        return 2
    src_bytes = os.path.getsize(PAGE)
    src_sha = sha256_file(PAGE)
    if os.path.isfile(DEPLOY):
        dst_bytes = os.path.getsize(DEPLOY)
        dst_sha = sha256_file(DEPLOY)
        if dst_bytes == src_bytes and dst_sha == src_sha:
            print("sync_site: already-same bytes=%d sha256=%s" % (src_bytes, src_sha))
            return 0
        if check_only:
            print("sync_site: differs src=%d/%s dst=%d/%s" % (src_bytes, src_sha, dst_bytes, dst_sha))
            return 1
        print("sync_site: overwrite dst=%d/%s" % (dst_bytes, dst_sha))
    else:
        if check_only:
            print("sync_site: 副本文件缺失：../dota2-kb-site/index.html")
            return 2
        print("sync_site: create ../dota2-kb-site/index.html")
    shutil.copyfile(PAGE, DEPLOY)
    a_bytes = os.path.getsize(PAGE)
    a_sha = sha256_file(PAGE)
    b_bytes = os.path.getsize(DEPLOY)
    b_sha = sha256_file(DEPLOY)
    if a_bytes == b_bytes and a_sha == b_sha:
        print("sync_site: synced bytes=%d sha256=%s" % (b_bytes, b_sha))
        return 0
    print("sync_site: 写后不一致 src=%d/%s dst=%d/%s" % (a_bytes, a_sha, b_bytes, b_sha))
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))