#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""第二道闸 · 网页版与 CLI 逐位一致（差分测试）

跑法：python3 tests/test_web_parity.py      （需要 node，未安装时会明确跳过并退出 0）

做两件事：
  1. 数据闸：web/index.html 内嵌数据必须与 references/*.json 完全一致（防手改网页数据）
  2. 计分闸：把 web/index.html 里的计分代码切片抽出来丢进 node，用同一串随机答案与兽码
     跑 1800 组，逐项比对——兽码、各轴状态、各轴置信度、票数、S/V/T/档位/四象限。

改题库或改兽型数据后必须两侧同步全绿；本测试就是为了让「网页版和 CLI 给出两个不同结果」不可能发生。
"""
import os
import sys
import json
import shutil
import subprocess
import tempfile
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(ROOT, "web", "index.html")
LW = os.path.join(ROOT, "scripts", "lw27.py")
BUILD = os.path.join(ROOT, "scripts", "build_web.py")
FAILS = []
COUNT = [0]


def check(name, cond, detail=""):
    COUNT[0] += 1
    if not cond:
        FAILS.append(f"{name}{(' — ' + str(detail)) if detail else ''}")


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lw27 = load_module(LW, "lw27")
build_web = load_module(BUILD, "build_web")

if not os.path.exists(HTML):
    print("web/index.html 不存在，请先运行 python3 scripts/build_web.py")
    sys.exit(1)

html = open(HTML, encoding="utf-8").read()

# ---------------- 闸 1：内嵌数据 == references/*.json ----------------
D_START, D_END = "const LEW27_DATA = ", "/* ==DATA-END== */"
seg = html[html.index(D_START) + len(D_START): html.index(D_END)].strip()
if seg.endswith(";"):
    seg = seg[:-1]
embedded = json.loads(seg)
expected = build_web.build_payload()
check("内嵌数据与 references 一致", embedded == expected)
if embedded != expected:
    for k in expected:
        if embedded.get(k) != expected.get(k):
            FAILS.append(f"  数据块差异：{k}")
check("内嵌兽型 27 型", len(embedded["beasts"]) == 27)
check("内嵌题库 9 + 18", len(embedded["questions"]["standard_9"]) == 9
      and len(embedded["questions"]["extended_18"]) == 18)
check("web/index.html 未过期（数据同步）", build_web.main(["--check"]) == 0)

# ---------------- 闸 2：计分逻辑差分 ----------------
NODE = shutil.which("node")
if not NODE:
    print("跳过计分差分：未找到 node（安装 Node.js 后重跑本测试）")
    print(f"\n已跑 {COUNT[0]} 项数据检查，失败 {len(FAILS)} 项")
    for f in FAILS:
        print("  ✗ " + f)
    sys.exit(0 if not FAILS else 1)

S_START, S_END = "/* ==SCORING-START== */", "/* ==SCORING-END== */"
slice_src = html[html.index(S_START): html.index(S_END) + len(S_END)]
check("计分切片可抽出", "function scorePicked" in slice_src and "function compareCodes" in slice_src)


# 32 位 LCG（与 docs 约定一致：整数溢出必须显式截到 32 位）
class LCG:
    def __init__(self, seed=20260907):
        self.s = seed & 0xFFFFFFFF

    def next(self):
        self.s = (1664525 * self.s + 1013904223) & 0xFFFFFFFF
        return self.s

    def randint(self, n):
        return self.next() % n

    def choice(self, seq):
        return seq[self.randint(len(seq))]


db = lw27.load_db()
qs = lw27.load_q()
CODES = sorted(db["beasts"])
gen = LCG()
cases = {"scores": [], "pairs": []}
for mode, key, n_cases in ((9, "standard_9", 600), (18, "extended_18", 600)):
    for _ in range(n_cases):
        picked = [gen.choice(q["options"])["score"] for q in qs[key]]
        # 故意混入极端分布：全同 / 平票 / 未过半
        roll = gen.randint(6)
        if roll == 0:                       # 整轴全同
            axis = gen.choice("XYZ")
            picked = [v if v[0] != axis else f"{axis}{gen.randint(3)+1}" for v in picked]
        elif roll == 1:                     # 3 态各一（快测平票 / 深测 2-2-2 平票）
            for axis in "XYZ":
                idx = [i for i, v in enumerate(picked) if v[0] == axis]
                for j, i in enumerate(sorted(idx)):
                    picked[i] = f"{axis}{j % 3 + 1}"
        cases["scores"].append({"picked": picked})
for _ in range(600):
    cases["pairs"].append({
        "c1": gen.choice(CODES), "c2": gen.choice(CODES),
        "phase": gen.choice([None, "growth", "stock"]),
    })

work = tempfile.mkdtemp(prefix="lw27_parity_")
slice_file = os.path.join(work, "scoring.js")
with open(slice_file, "w", encoding="utf-8") as f:
    f.write(slice_src + "\nmodule.exports = { scorePicked, compareCodes, AXES };\n")
cases_file = os.path.join(work, "cases.json")
json.dump(cases, open(cases_file, "w", encoding="utf-8"), ensure_ascii=False)
driver = os.path.join(work, "driver.js")
open(driver, "w", encoding="utf-8").write("""
const fs = require('fs');
const S = require(process.argv[2]);
const cases = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const out = { scores: [], pairs: [] };
for (const c of cases.scores) out.scores.push(S.scorePicked(c.picked));
for (const c of cases.pairs) out.pairs.push(S.compareCodes(c.c1, c.c2, c.phase));
process.stdout.write(JSON.stringify(out));
""")
r = subprocess.run([NODE, driver, slice_file, cases_file], capture_output=True)
if r.returncode != 0:
    print("node 执行失败：\n" + r.stderr.decode("utf-8", "replace")[:2000])
    sys.exit(1)
js = json.loads(r.stdout.decode("utf-8"))

# 2a 计分逐位比对
mismatch = 0
for case, got in zip(cases["scores"], js["scores"]):
    py_code, py_conf = lw27.score(case["picked"])
    if got["code"] != py_code:
        mismatch += 1
        if mismatch <= 5:
            FAILS.append(f"兽码不一致：py={py_code} js={got['code']} answers={case['picked']}")
        continue
    for d in "XYZ":
        g, p = got["conf"][d], py_conf[d]
        if g["state"] != p["state"] or g["level"] != p["level"] or g["votes"] != p["votes"]:
            mismatch += 1
            if mismatch <= 5:
                FAILS.append(f"{d} 轴不一致：py={p} js={g} answers={case['picked']}")
            break
check(f"计分差分 1200 组 0 差异", mismatch == 0, f"{mismatch} 组不一致")

# 2b 合盘逐位比对
mismatch2 = 0
for case, got in zip(cases["pairs"], js["pairs"]):
    py = lw27.compare(case["c1"], case["c2"], db, case["phase"])
    for k in ("X", "Y", "Z", "S", "V", "V_raw", "T", "grade", "quad", "note"):
        if got[k] != py[k]:
            mismatch2 += 1
            if mismatch2 <= 5:
                FAILS.append(f"合盘 {k} 不一致：py={py[k]} js={got[k]} {case}")
            break
    if got["phase"] != py["phase"]:
        mismatch2 += 1
        FAILS.append(f"合盘 phase 不一致：py={py['phase']} js={got['phase']} {case}")
check("合盘差分 600 组 0 差异", mismatch2 == 0, f"{mismatch2} 组不一致")

# ---------------- 汇总 ----------------
print(f"\n共 {COUNT[0]} 项检查，失败 {len(FAILS)} 项")
for f in FAILS:
    print("  ✗ " + f)
if not FAILS:
    print("网页版与 CLI 逐位一致 ✅")
sys.exit(0 if not FAILS else 1)
