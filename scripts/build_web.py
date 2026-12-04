#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 references/*.json 注入 web/index.template.html，生成单文件离线网页 web/index.html

用法：
  python3 scripts/build_web.py            # 生成 / 覆盖 web/index.html
  python3 scripts/build_web.py --check    # 只校验 web/index.html 是否与当前数据一致（退出码 1 = 已过期）

设计：数据只有一份（references/*.json），网页版不允许手写数据。
改了兽型或题库 → 重跑本脚本 → 再跑 tests/test_lw27.py 与 tests/test_web_parity.py。
"""
import os
import re
import sys
import json

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(BASE, "references")
TPL = os.path.join(BASE, "web", "index.template.html")
OUT = os.path.join(BASE, "web", "index.html")
PLACEHOLDER = "/*__LEW27_DATA__*/null"


def _load(name):
    with open(os.path.join(REF, name), encoding="utf-8") as f:
        return json.load(f)


def skill_meta():
    """从 SKILL.md frontmatter 读 version / data_version，避免网页版自报版本漂移"""
    meta = {"version": "", "data_version": ""}
    try:
        with open(os.path.join(BASE, "SKILL.md"), encoding="utf-8") as f:
            head = f.read(2000)
    except OSError:
        return meta
    for key in meta:
        m = re.search(rf"^{key}:\s*(\S+)\s*$", head, re.M)
        if m:
            meta[key] = m.group(1).strip().strip('"\'')
    return meta


def build_payload():
    db, qs, meta = _load("beasts-27.json"), _load("questions-9-18.json"), skill_meta()
    return {
        "meta": {
            "edition": db.get("edition", ""),
            "edition_date": db.get("edition_date", ""),
            "version": meta["version"] or db.get("edition", ""),
            "data_version": meta["data_version"] or db.get("edition", ""),
        },
        "dimensions": db["dimensions"],
        "chapters": db["chapters"],
        "beasts": db["beasts"],
        "questions": {
            "standard_9": qs["standard_9"],
            "extended_18": qs["extended_18"],
        },
    }


def render():
    payload = build_payload()
    with open(TPL, encoding="utf-8") as f:
        tpl = f.read()
    if PLACEHOLDER not in tpl:
        raise SystemExit(f"模板缺少数据占位符：{PLACEHOLDER}")
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    if "</script" in blob.lower():
        raise SystemExit("数据里出现 </script，会截断脚本，需转义后再注入")
    return tpl.replace(PLACEHOLDER, blob, 1)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    html = render()
    if "--check" in argv:
        try:
            with open(OUT, encoding="utf-8") as f:
                cur = f.read()
        except OSError:
            print("web/index.html 不存在，请先运行 python3 scripts/build_web.py")
            return 1
        if cur == html:
            print("web/index.html 与当前数据一致 ✅")
            return 0
        print("web/index.html 已过期 ❌ —— 请重跑 python3 scripts/build_web.py")
        return 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    print(f"已生成 {os.path.relpath(OUT, BASE)}（{len(html.encode('utf-8'))} 字节）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
