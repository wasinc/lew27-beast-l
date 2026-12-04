#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lew27 人格测评 · L版 · 自测闸（零依赖，不用 pytest）

跑法：python3 tests/test_lw27.py

覆盖：数据完整性 / 题库结构 / 答案解析容错 / 计分与置信度 / 27 型渲染 /
双人合盘 / CLI 退出码与落盘。
"""
import sys
import os
import json
import subprocess
import tempfile
import importlib.util

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(ROOT, "scripts", "lw27.py")

spec = importlib.util.spec_from_file_location("lw27", SCRIPT)
lw27 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lw27)

FAILS = []
COUNT = [0]


def check(name, cond, detail=""):
    COUNT[0] += 1
    if not cond:
        FAILS.append(f"{name}{(' — ' + str(detail)) if detail else ''}")


def run(*args):
    """跑 CLI，返回 (rc, stdout, stderr)"""
    r = subprocess.run([sys.executable, SCRIPT, *args], capture_output=True)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


db = lw27.load_db()
qs = lw27.load_q()
S9, E18 = qs["standard_9"], qs["extended_18"]
BEASTS = db["beasts"]

# ---------------- 1. 数据完整性 ----------------
check("27 型齐全", len(BEASTS) == 27, len(BEASTS))
check("兽码格式完整", set(BEASTS) == {f"X{x}Y{y}Z{z}" for x in (1, 2, 3) for y in (1, 2, 3) for z in (1, 2, 3)})
check("兽名唯一", len({b["name"] for b in BEASTS.values()}) == 27)
check("代言兽唯一", len({b["animal"] for b in BEASTS.values()}) == 27)
check("九章各 3 型", all(v == 3 for v in
                     {k: list(b["chapter"] for b in BEASTS.values()).count(k) for k in db["chapters"]}.values()))
check("数据版本字段存在", bool(db.get("edition")) and bool(db.get("edition_date")))
FIELDS = ("name", "animal", "tagline", "desc", "career", "relationship", "wisdom", "advice", "keyword", "chapter")
check("12 字段无空值", not [(c, f) for c, b in BEASTS.items() for f in FIELDS if not b.get(f)])
check("优势/盲区均 ≥3 条",
      all(len(b["strengths"]) >= 3 and len(b["weaknesses"]) >= 3 for b in BEASTS.values()))
for f in ("tagline", "desc", "advice", "wisdom"):
    check(f"{f} 无重复", len({b[f] for b in BEASTS.values()}) == 27)
check("维度三态齐全", all(set(db["dimensions"][a]) == {f"{a}{i}" for i in (1, 2, 3)} for a in "XYZ"))
check("维度字段完整", all(v.get("name") and v.get("desc") and v.get("traits")
                    for a in "XYZ" for v in db["dimensions"][a].values()))
check("哨兵 X1Y1Z1 = 暴龙王", BEASTS["X1Y1Z1"]["name"] == "暴龙王")

# ---------------- 2. 题库结构 ----------------
check("快测 9 题", len(S9) == 9)
check("深测 18 题", len(E18) == 18)
check("快测题号 1-9", [q["id"] for q in S9] == list(range(1, 10)))
check("深测题号 1-18", [q["id"] for q in E18] == list(range(1, 19)))
check("快测每轴 3 题", all(list(q["dimension"] for q in S9).count(a) == 3 for a in "XYZ"))
check("深测每轴 6 题", all(list(q["dimension"] for q in E18).count(a) == 6 for a in "XYZ"))
check("每题 3 选项", all(len(q["options"]) == 3 for q in S9 + E18))
check("每题选项覆盖该轴三态",
      all({o["score"] for o in q["options"]} == {f"{q['dimension']}{i}" for i in (1, 2, 3)}
          for q in S9 + E18))
check("选项文案不重复", all(len({o["text"] for o in q["options"]}) == 3 for q in S9 + E18))
check("深测前 9 题 = 快测 9 题", [q["question"] for q in E18[:9]] == [q["question"] for q in S9])

# ---------------- 3. 答案解析 ----------------
check("解析 1A 形式", lw27.parse_answers("1A 2B 3C 4A 5B 6C 7A 8B 9C", 9) ==
      [S9[i]["options"]["ABC".index(c)]["score"] for i, c in enumerate("ABCABCABC")])
check("解析逗号分隔", len(lw27.parse_answers("1A,2B,3C,4A,5B,6C,7A,8B,9C", 9)) == 9)
check("解析中文逗号", len(lw27.parse_answers("1A，2B，3C，4A，5B，6C，7A，8B，9C", 9)) == 9)
check("解析连续字母", lw27.parse_answers("ABCABCABC", 9) == lw27.parse_answers("1A 2B 3C 4A 5B 6C 7A 8B 9C", 9))
check("解析维度码", lw27.parse_answers("X1,Y2,Z3,X1,Y2,Z3,X1,Y2,Z3", 9) ==
      ["X1", "Y2", "Z3", "X1", "Y2", "Z3", "X1", "Y2", "Z3"])
check("解析小写字母容错", lw27.parse_answers("1a 2b 3c 4a 5b 6c 7a 8b 9c", 9) ==
      lw27.parse_answers("1A 2B 3C 4A 5B 6C 7A 8B 9C", 9))
for bad, tag in (("1A 2B", "答案不足"), ("1A 2B 3C 4A 5B 6C 7A 8B 9D", "非法选项"),
                 ("1A 2B 3C 4A 5B 6C 7A 8B 99A", "题号越界"), ("hello", "非法输入")):
    try:
        lw27.parse_answers(bad, 9)
        check(f"拒绝：{tag}", False)
    except ValueError:
        check(f"拒绝：{tag}", True)

# ---------------- 4. 计分与置信度 ----------------
code, conf = lw27.score(["X1"] * 3 + ["Y2"] * 3 + ["Z3"] * 3)
check("全一致 → 码", code == "X1Y2Z3", code)
check("全一致 → 高置信度", all(v["level"] == "高" for v in conf.values()), conf)

code, conf = lw27.score(["X1", "X1", "X2"] + ["Y1", "Y1", "Y1"] + ["Z2", "Z2", "Z2"])
check("2-1 多数 → 中", conf["X"]["level"] == "中" and code.startswith("X1"), conf["X"])

code, conf = lw27.score(["X1", "X2", "X3"] + ["Y1", "Y1", "Y1"] + ["Z2", "Z2", "Z2"])
check("1-1-1 平票 → 边缘", conf["X"]["level"] == "边缘", conf["X"])
check("1-1-1 平票 → 取最后一次作答", code.startswith("X3"), code)

# 深测：6 题视角
code, conf = lw27.score(["X1", "X1", "X1", "X2", "X2", "X3"] + ["Y1"] * 6 + ["Z1"] * 6)
check("深测 3-2-1 未过半 → 边缘", conf["X"]["level"] == "边缘", conf["X"])
check("深测 3-2-1 未过半 → 仍取多数票", conf["X"]["state"] == "X1", conf["X"])

code, conf = lw27.score(["X1", "X1", "X1", "X2", "X2", "X2"] + ["Y1"] * 6 + ["Z1"] * 6)
check("深测 3-3 平票 → 边缘", conf["X"]["level"] == "边缘", conf["X"])
check("深测 3-3 平票 → 取最后一次作答", conf["X"]["state"] == "X2", conf["X"])

code, conf = lw27.score(["X1"] * 4 + ["X2", "X3"] + ["Y1"] * 6 + ["Z1"] * 6)
check("深测 4-1-1 (2/3) → 中", conf["X"]["level"] == "中", conf["X"])

code, conf = lw27.score(["X1"] * 5 + ["X2"] + ["Y1"] * 6 + ["Z1"] * 6)
check("深测 5-1 (5/6) → 高", conf["X"]["level"] == "高", conf["X"])

# 三档必须都可达（否则就是死档：早期 中 档在 3/6 题量下永远算不出来）
seen = set()
for picked in (["X1"] * 3, ["X1", "X1", "X2"], ["X1", "X2", "X3"],
               ["X1"] * 6, ["X1"] * 5 + ["X2"], ["X1"] * 4 + ["X2", "X3"],
               ["X1"] * 3 + ["X2"] * 2 + ["X3"], ["X1"] * 3 + ["X2"] * 3):
    seen.add(lw27.score(picked + ["Y1"] * len(picked) + ["Z1"] * len(picked))[1]["X"]["level"])
check("置信度三档均可达", seen == {"高", "中", "边缘"}, seen)

# ---------------- 5. 出卡渲染 ----------------
for c in BEASTS:
    card = lw27.build_card(c, "自检")
    md, txt = lw27.render_md(card), lw27.render_txt(card)
    ok = (c in md) and (card["beast"] in md) and (lw27.DISCLAIMER in md) and (lw27.DISCLAIMER in txt)
    check(f"{c} 渲染完整", ok)
try:
    lw27.build_card("X9Y9Z9")
    check("非法兽码被拒", False)
except ValueError:
    check("非法兽码被拒", True)

# ---------------- 6. 双人合盘 ----------------
r = lw27.compare("X1Y1Z1", "X1Y1Z1", db)
check("同型 T=100", r["T"] == 100 and r["quad"].startswith("🌟"), r)
r = lw27.compare("X1Y1Z1", "X3Y2Z3", db)
check("跨端 X1×X3 = 25", r["X"] == 25, r)
check("Z1×Z3 = 65", r["Z"] == 65, r)
check("T 落在 0-100", 0 <= r["T"] <= 100, r["T"])
check("四象限有结论", any(r["quad"].startswith(e) for e in ("🌟", "🍻", "🧭", "🌫️")), r["quad"])
r = lw27.compare("X1Y1Z1", "X1Y1Z1", db, "growth")
check("相位修正不越界", 0 <= r["V"] <= 100, r["V"])
try:
    lw27.compare("X1Y1Z1", "Z9Z9Z9", db)
    check("合盘非法码被拒", False)
except ValueError:
    check("合盘非法码被拒", True)
# 全 27×27 组合都能算出结果
pairs = 0
for a in BEASTS:
    for b in BEASTS:
        lw27.compare(a, b, db)
        pairs += 1
check("27×27 组合全可算", pairs == 729, pairs)

# ---------------- 7. CLI 与落盘 ----------------
rc, out, _ = run("check")
check("check 退出码 0", rc == 0, out[-200:])
rc, out, _ = run("list")
check("list 含 27 行", out.count("X1Y") + out.count("X2Y") + out.count("X3Y") >= 27 and rc == 0)
rc, out, _ = run("score", "--answers", "ABCABCABC", "--mode", "9", "--format", "json")
check("score json 可解析", rc == 0 and json.loads(out)["code"] == "X3Y3Z3", out[:200])
rc, out, _ = run("score", "--answers", "1A 2B", "--mode", "9")
check("答案不足退出码 2", rc == 2, rc)
rc, out, _ = run("card", "NOPE")
check("非法兽码退出码 2", rc == 2, rc)
rc, out, _ = run("pair", "X1Y1Z1", "X3Y2Z3", "--format", "json")
check("pair json 可解析", rc == 0 and json.loads(out)["S"] > 0, out[:200])
tmp = tempfile.mkdtemp()
outfile = os.path.join(tmp, "card.md")
rc, out, _ = run("score", "--answers", "ABCABCABC", "--mode", "9", "--name", "自检", "--out", outfile)
check("--out 落盘", rc == 0 and os.path.exists(outfile) and "27 兽人格卡" in
      open(outfile, encoding="utf-8").read())
rc, out, _ = run("quiz", "--mode", "18")
check("quiz 18 题输出", rc == 0 and "18." in out)

# ---------------- 汇总 ----------------
print(f"\n共 {COUNT[0]} 项检查，失败 {len(FAILS)} 项")
for f in FAILS:
    print("  ✗ " + f)
print("全部通过 ✅" if not FAILS else "有失败 ❌")
sys.exit(0 if not FAILS else 1)
