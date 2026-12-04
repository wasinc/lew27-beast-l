#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Lew27 人格测评 · L版（27神兽）命令行工具

子命令：
  list                          27 型速查表
  dims                          三维/九章定义
  quiz --mode 9|18              输出题库
  score --answers "1A 2B ..."   计分并出卡（也接受 X1,Y2,Z3 形式）
  card X1Y1Z1                   按兽码出卡
  pair X1Y1Z1 X3Y2Z3            双人关系合盘
  check                         数据自检

约定：只做倾向性描述，不做能力judge、不做临床诊断。
数据来源：references/beasts-27.json、references/questions-9-18.json
"""
import sys, os, json, argparse, math
from collections import Counter

# Windows 控制台默认 cp936/GBK 编码无法表示 emoji，先重设 UTF-8，否则 list/score 直接崩
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REF = os.path.join(BASE, "references")
DISCLAIMER = "本结果为倾向性人格描述，非能力评估、非心理/医学诊断，不用于招聘筛选或重大决策的唯一依据。"


def _load(name):
    with open(os.path.join(REF, name), encoding="utf-8") as f:
        return json.load(f)


def load_db():
    return _load("beasts-27.json")


def load_q():
    return _load("questions-9-18.json")


# ---------------- 计分 ----------------
def parse_answers(text, mode):
    """支持 '1A 2B 3C' / '1A,2B' / 'X1,Y2,Z3' / 'ABCCBA...' 四种写法"""
    qs = load_q()
    questions = qs["standard_9"] if mode == 9 else qs["extended_18"]
    by_id = {q["id"]: q for q in questions}
    raw = text.replace(",", " ").replace("，", " ").split()
    picked = []

    if len(raw) == 1 and raw[0].isalpha() and len(raw[0]) == len(questions):
        raw = [f"{i+1}{ch}" for i, ch in enumerate(raw[0].upper())]

    for tok in raw:
        t = tok.strip().upper()
        if len(t) == 2 and t[0] in "XYZ":
            picked.append(t)
            continue
        head, tail = t[:-1], t[-1:]
        if not head.isdigit() or tail not in "ABC":
            raise ValueError(f"无法识别答案项：{tok}（示例：1A / X1）")
        qid = int(head)
        if qid not in by_id:
            raise ValueError(f"题号 {qid} 超出本模式题量（1-{len(questions)}）")
        opt = by_id[qid]["options"]["ABC".index(tail)]
        picked.append(opt["score"])

    if len(picked) != len(questions):
        raise ValueError(f"需要 {len(questions)} 个答案，收到 {len(picked)} 个")
    return picked


def score(picked):
    """每维取众数；平票取该维最后作答的一项；未过半降为边缘

    置信度口径（与 SKILL.md §四 一致，三档在 9/18 题下都可达）：
      平票（快测 1-1-1、深测 3-3）              → 边缘，取该维最后一次作答
      占比 >= 5/6（即快测 3/3、深测 5/6 或 6/6）→ 高
      占比 >= 2/3（快测 2/3、深测 4/6）          → 中
      其余（<= 1/2）                            → 边缘
    """
    dims = {"X": [], "Y": [], "Z": []}
    for code in picked:
        dims[code[0]].append(code)
    code, conf = [], {}
    for d in "XYZ":
        votes = dims[d]
        c = Counter(votes)
        top, n = c.most_common(1)[0]
        ratio = n / len(votes)
        tie = sum(1 for v in c.values() if v == n) > 1
        if tie:
            top = votes[-1]
            level = "边缘"
            note = "该维选项分散（平票），取最近一次作答"
        elif ratio >= 5 / 6:
            level, note = "高", "各题回答一致"
        elif ratio >= 2 / 3:
            level, note = "中", "多数题一致"
        else:
            level, note = "边缘", "该维未过半，倾向不稳定"
        code.append(top)
        conf[d] = {"state": top, "votes": dict(sorted(c.items())), "level": level, "note": note}
    return "".join(code), conf


# ---------------- 出卡 ----------------
def build_card(code, name=None, conf=None, db=None):
    db = db or load_db()
    code = code.strip().upper()
    if code not in db["beasts"]:
        raise ValueError(f"兽码不存在：{code}（应为 XxYyZz，27 型之一）")
    b = db["beasts"][code]
    ch = db["chapters"][b["chapter"]]
    d = db["dimensions"]
    x, y, z = code[0:2], code[2:4], code[4:6]
    return {
        "code": code,
        "owner": name or "",
        "beast": b["name"], "animal": b["animal"], "tagline": b["tagline"],
        "keyword": b["keyword"], "chapter": f"{ch['emoji']} {ch['name']}",
        "axes": {
            "X": {"state": x, "name": d["X"][x]["name"], "desc": d["X"][x]["desc"]},
            "Y": {"state": y, "name": d["Y"][y]["name"], "desc": d["Y"][y]["desc"]},
            "Z": {"state": z, "name": d["Z"][z]["name"], "desc": d["Z"][z]["desc"]},
        },
        "desc": b["desc"], "strengths": b["strengths"], "weaknesses": b["weaknesses"],
        "career": b["career"], "relationship": b["relationship"],
        "wisdom": b["wisdom"], "advice": b["advice"],
        "confidence": conf or {},
        "disclaimer": DISCLAIMER,
    }


def render_md(card):
    a = card["axes"]
    L = []
    title = f"{card['animal']} {card['beast']} · {card['code']}"
    L.append(f"## {title}")
    if card["owner"]:
        L.append(f"**{card['owner']}** 的 27 兽人格卡")
    L.append("")
    L.append(f"> 「{card['tagline']}」")
    L.append("")
    L.append(f"**{card['chapter']}** ｜ 关键词：**{card['keyword']}**")
    L.append("")
    L.append(f"三维坐标：{a['X']['name']}（X{a['X']['state'][1]}） × {a['Y']['name']}（Y{a['Y']['state'][1]}） × {a['Z']['name']}（Z{a['Z']['state'][1]}）")
    if card["confidence"]:
        bits = [f"{k}：{v['level']}" for k, v in card["confidence"].items()]
        L.append(f"判读置信度 —— {' / '.join(bits)}")
    L.append("")
    L.append(f"**这是谁**：{card['desc']}")
    L.append("")
    L.append("**天生优势**： " + "、".join(card["strengths"]))
    L.append("")
    L.append("**盲区（看到即改）**： " + "、".join(card["weaknesses"]))
    L.append("")
    L.append(f"**常见落点**：{card['career']}")
    L.append("")
    L.append(f"**关系模式**：{card['relationship']}")
    L.append("")
    L.append(f"**一句忠告**：{card['advice']}")
    L.append("")
    L.append(f"**兽之语**：*{card['wisdom']}*")
    L.append("")
    L.append(f"---\n{card['disclaimer']}")
    return "\n".join(L)


def render_txt(card):
    a = card["axes"]
    w = 46
    L = ["=" * w, f"  Lew27 人格测评 · L版   第 {card['code']} 号兽格".center(w - 4), "=" * w]
    if card["owner"]:
        L.append(f"  被测：{card['owner']}")
    L.append(f"  兽名：{card['animal']} {card['beast']}")
    L.append(f"  坐标：{a['X']['name']} × {a['Y']['name']} × {a['Z']['name']}")
    L.append(f"  九章：{card['chapter']}    关键词：{card['keyword']}")
    L.append("-" * w)
    L.append(f"  「{card['tagline']}」")
    L.append("")
    for line in [card["desc"]]:
        L.append("  " + line)
    L.append("")
    L.append("  优势：" + "、".join(card["strengths"]))
    L.append("  盲区：" + "、".join(card["weaknesses"]))
    L.append(f"  落点：{card['career']}")
    L.append(f"  关系：{card['relationship']}")
    L.append(f"  忠告：{card['advice']}")
    L.append("")
    L.append(f"  {card['wisdom']}")
    L.append("=" * w)
    if card["confidence"]:
        L.append("  置信度：" + " / ".join(f"{k}-{v['level']}" for k, v in card["confidence"].items()))
    L.append("  " + DISCLAIMER)
    return "\n".join(L)


# ---------------- 双人合盘（v2 双栏） ----------------
SAME, ADJ, CONFLICT = 100, 60, 25
LINEAR_ADJ = {("X1", "X2"), ("X2", "X3"), ("Y1", "Y2"), ("Y2", "Y3")}
Z_SCORE = {("Z1", "Z1"): 100, ("Z2", "Z2"): 100, ("Z3", "Z3"): 100,
           ("Z1", "Z2"): 50, ("Z1", "Z3"): 65, ("Z2", "Z3"): 25}
QUAD = {
    ("hi", "hi"): ("🌟 黄金搭档", "处得来又同路，可长期绑定（合伙、婚姻、共创）"),
    ("hi", "lo"): ("🍻 酒肉战友", "聊得投机、能互相担保，但账本不同，走不到一个终点"),
    ("lo", "hi"): ("🧭 同道不同频", "理念一致但处不来，适合隔空合作，别同处一室"),
    ("lo", "lo"): ("🌫️ 一程之伴", "能同路一段、不能同路一生；交易可以，托付不行"),
}


def axis_score(a, b, kind):
    if a == b:
        return SAME
    if kind == "Z":
        return Z_SCORE.get((a, b)) or Z_SCORE.get((b, a)) or CONFLICT
    key = (a, b) if (a, b) in LINEAR_ADJ else (b, a)
    return ADJ if key in LINEAR_ADJ else CONFLICT


def compare(c1, c2, db, phase=None):
    for c in (c1, c2):
        if c not in db["beasts"]:
            raise ValueError(f"兽码不存在：{c}")
    x1, y1, z1 = c1[0:2], c1[2:4], c1[4:6]
    x2, y2, z2 = c2[0:2], c2[2:4], c2[4:6]
    xs, ys, zs = axis_score(x1, x2, "X"), axis_score(y1, y2, "Y"), axis_score(z1, z2, "Z")
    S = round((xs + ys) / 2, 1)
    V_raw = float(zs)
    V = V_raw + (10 if phase == "growth" else -10 if phase == "stock" else 0)
    V = max(0.0, min(100.0, V))
    T = int(math.floor(math.sqrt(S * V) + 0.5))
    q, note = QUAD[("hi" if S >= 60 else "lo", "hi" if V >= 60 else "lo")]
    grade = "极佳" if T >= 85 else "良好" if T >= 70 else "一般" if T >= 55 else "较低" if T >= 40 else "困难"
    nm = lambda c: f"{db['beasts'][c]['animal']} {db['beasts'][c]['name']}"
    return {"a": f"{nm(c1)}（{c1}）", "b": f"{nm(c2)}（{c2}）", "X": xs, "Y": ys, "Z": zs,
            "S": S, "V": V, "V_raw": V_raw, "T": T, "grade": grade, "quad": q, "note": note, "phase": phase}


# ---------------- 子命令 ----------------
def cmd_list(args):
    db = load_db()
    print(f"Lew27 · L版 27 型速查（数据版本 {db['edition']}）\n")
    print(f"{'兽码':<9}{'章':<6}{'兽名':<12}{'关键词':<8}一句话")
    print("-" * 82)
    for code, b in db["beasts"].items():
        ch = db["chapters"][b["chapter"]]["name"]
        print(f"{code:<9}{ch:<6}{b['name']:<12}{b['keyword']:<8}{b['tagline']}")
    return 0


def cmd_dims(args):
    db = load_db()
    for k in "XYZ":
        print(f"【{k} 轴】")
        for s, v in db["dimensions"][k].items():
            print(f"  {s} {v['name']}：{v['desc']}（{'、'.join(v['traits'])}）")
        print()
    print("【九章】")
    for v in db["chapters"].values():
        print(f"  {v['emoji']} {v['name']}：{v['desc']}")
    return 0


def cmd_quiz(args):
    qs = load_q()
    data = qs["standard_9"] if args.mode == 9 else qs["extended_18"]
    print(f"共 {len(data)} 题，每题三选一（可答 1A 2B 3C）\n")
    for q in data:
        print(f"{q['id']}. {q['question']}")
        for i, o in enumerate(q["options"]):
            print(f"   {'ABC'[i]}. {o['text']}")
        print()
    return 0


def _emit(text, out):
    if out:
        with open(out, "w", encoding="utf-8") as f:
            f.write(text if text.endswith("\n") else text + "\n")
        print(f"已写入：{out}")
    else:
        print(text)


def cmd_score(args):
    try:
        picked = parse_answers(args.answers, args.mode)
    except ValueError as e:
        print(f"错误：{e}")
        return 2
    code, conf = score(picked)
    try:
        card = build_card(code, args.name, conf)
    except ValueError as e:
        print(f"错误：{e}")
        return 2
    if args.format == "json":
        text = json.dumps(card, ensure_ascii=False, indent=2)
    elif args.format == "txt":
        text = render_txt(card)
    else:
        text = render_md(card)
    _emit(text, args.out)
    return 0


def cmd_card(args):
    try:
        card = build_card(args.code, args.name)
    except ValueError as e:
        print(f"错误：{e}")
        return 2
    if args.format == "json":
        text = json.dumps(card, ensure_ascii=False, indent=2)
    elif args.format == "txt":
        text = render_txt(card)
    else:
        text = render_md(card)
    _emit(text, args.out)
    return 0


def render_pair(r):
    L = [f"{r['a']} × {r['b']}", ""]
    L.append(f"  单轴：X {r['X']} ｜ Y {r['Y']} ｜ Z {r['Z']}")
    L.append(f"  相处指数 S = {r['S']}（X/Y 均值，处不处得来）")
    L.append(f"  同向指数 V = {r['V']}（Z 轴，走不走得到一处）"
             + (f" [相位修正 {r['V_raw']:g}→{r['V']:g}]" if r["phase"] else ""))
    L.append(f"  综合 T = {r['T']}（{r['grade']}）")
    L.append(f"  关系形态：{r['quad']} —— {r['note']}")
    L.append("")
    L.append(f"  {DISCLAIMER}")
    return "\n".join(L)


def cmd_pair(args):
    db = load_db()
    phase = None
    if args.phase != "none":
        phase = args.phase
    try:
        r = compare(args.code1.upper(), args.code2.upper(), db, phase)
    except ValueError as e:
        print(f"错误：{e}")
        return 2
    if args.format == "json":
        payload = dict(r, disclaimer=DISCLAIMER)
        _emit(json.dumps(payload, ensure_ascii=False, indent=2), args.out)
    else:
        _emit(render_pair(r), args.out)
    return 0


def cmd_check(args):
    db, qs = load_db(), load_q()
    errs = []
    beasts, dims, chapters = db["beasts"], db["dimensions"], db["chapters"]
    if len(beasts) != 27:
        errs.append(f"兽型数量应为 27，实为 {len(beasts)}")
    expect = {f"X{x}Y{y}Z{z}" for x in (1, 2, 3) for y in (1, 2, 3) for z in (1, 2, 3)}
    if set(beasts) != expect:
        errs.append(f"兽码不齐：缺 {sorted(expect-set(beasts))} 多 {sorted(set(beasts)-expect)}")
    for key in ("count",):
        if db.get(key) not in (None, len(beasts)):
            errs.append(f"数据字段 {key} 与兽型数量不符：{db.get(key)}")
    for f in ("edition", "edition_date"):
        if not db.get(f):
            errs.append(f"数据字段缺失：{f}")
    if len({b["name"] for b in beasts.values()}) != 27:
        errs.append("兽名有重复")
    if len({b["animal"] for b in beasts.values()}) != 27:
        errs.append("代言兽（emoji）有重复")
    for f in ("tagline", "desc", "advice", "wisdom"):
        dup = [k for k, n in Counter(b[f] for b in beasts.values()).items() if n > 1]
        if dup:
            errs.append(f"{f} 有 {len(dup)} 组重复：{dup[:2]}")
    per_chapter = Counter(b["chapter"] for b in beasts.values())
    if set(per_chapter.values()) != {3} or len(per_chapter) != 9:
        errs.append(f"九章结构应为 9 章 × 3 型，实为 {dict(per_chapter)}")
    for c, b in beasts.items():
        if b["chapter"] not in chapters:
            errs.append(f"{c} 章节无效：{b['chapter']}")
        for f in ("name", "animal", "tagline", "desc", "career", "relationship", "wisdom", "advice", "keyword"):
            if not b.get(f):
                errs.append(f"{c} 字段空：{f}")
        if len(b["strengths"]) < 3 or len(b["weaknesses"]) < 3:
            errs.append(f"{c} 优势/盲区少于 3 条")
    # 三维三态齐全（缺一态会让该轴永远答不出该值）
    for axis in "XYZ":
        if set(dims.get(axis, {})) != {f"{axis}{i}" for i in (1, 2, 3)}:
            errs.append(f"{axis} 轴三态不全：{sorted(dims.get(axis, {}))}")
        for st, v in dims.get(axis, {}).items():
            for f in ("name", "desc", "traits"):
                if not v.get(f):
                    errs.append(f"维度 {st} 字段空：{f}")
    chapter_keys = set(chapters)
    if chapter_keys != {"fire", "thunder", "wind", "earth", "water", "moon", "sun", "star", "rainbow"}:
        errs.append(f"九章键名异常：{sorted(chapter_keys)}")
    for mode, key, n in ((9, "standard_9", 9), (18, "extended_18", 18)):
        data = qs[key]
        if len(data) != n:
            errs.append(f"{key} 题量应为 {n}，实为 {len(data)}")
        if [q["id"] for q in data] != list(range(1, n + 1)):
            errs.append(f"{key} 题号应为 1-{n} 连续")
        cnt = Counter(q["dimension"] for q in data)
        if set(cnt) != {"X", "Y", "Z"} or len(set(cnt.values())) != 1:
            errs.append(f"{key} 三维题量不均衡：{dict(cnt)}")
        for q in data:
            if len(q["options"]) != 3:
                errs.append(f"第 {q['id']} 题选项数不为 3")
            if [o["score"][0] for o in q["options"]] != [q["dimension"]] * 3:
                errs.append(f"第 {q['id']} 题选项维度与题干不符")
            # 三道选项必须恰好覆盖该轴三态，否则某型永远答不出来
            if {o["score"] for o in q["options"]} != {f"{q['dimension']}{i}" for i in (1, 2, 3)}:
                errs.append(f"第 {q['id']} 题选项未覆盖三态：{[o['score'] for o in q['options']]}")
            if not q.get("question"):
                errs.append(f"第 {q['id']} 题题干为空")
            if len({o["text"] for o in q["options"]}) != 3:
                errs.append(f"第 {q['id']} 题选项文案重复")
    # 深测必须包含快测全部题目（否则同号题目含义漂移）
    s9, e18 = qs["standard_9"], qs["extended_18"]
    if [q["question"] for q in e18[:9]] != [q["question"] for q in s9]:
        errs.append("extended_18 前 9 题与 standard_9 不一致（题号含义漂移）")
    # 哨兵：暴龙王必须是 X1Y1Z1
    if beasts.get("X1Y1Z1", {}).get("name") != "暴龙王":
        errs.append("哨兵失败：X1Y1Z1 应为暴龙王")
    # 哨兵：27 个兽码都能出卡（渲染路径全覆盖）
    for c in beasts:
        try:
            card = build_card(c, "自检", db=db)
            for txt in (render_md(card), render_txt(card)):
                if DISCLAIMER not in txt:
                    errs.append(f"{c} 报告缺免责声明")
                    break
        except Exception as e:  # noqa: BLE001
            errs.append(f"{c} 出卡失败：{e}")
    print("自检：" + ("全部通过 ✅" if not errs else f"{len(errs)} 项问题 ❌"))
    for e in errs:
        print("  - " + e)
    return 0 if not errs else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="Lew27 人格测评 · L版")
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list").set_defaults(fn=cmd_list)
    sub.add_parser("dims").set_defaults(fn=cmd_dims)
    sub.add_parser("check").set_defaults(fn=cmd_check)

    q = sub.add_parser("quiz")
    q.add_argument("--mode", type=int, choices=[9, 18], default=9)
    q.set_defaults(fn=cmd_quiz)

    s = sub.add_parser("score")
    s.add_argument("--answers", required=True, help='如 "1A 2B 3C ..." 或 "X1,Y2,Z3" 或 "ABCABCABC"')
    s.add_argument("--mode", type=int, choices=[9, 18], default=9)
    s.add_argument("--name", default=None)
    s.add_argument("--format", choices=["md", "txt", "json"], default="md")
    s.add_argument("--out", default=None, help="写入文件（utf-8），默认打印到终端")
    s.set_defaults(fn=cmd_score)

    c = sub.add_parser("card")
    c.add_argument("code")
    c.add_argument("--name", default=None)
    c.add_argument("--format", choices=["md", "txt", "json"], default="md")
    c.add_argument("--out", default=None)
    c.set_defaults(fn=cmd_card)

    pr = sub.add_parser("pair")
    pr.add_argument("code1")
    pr.add_argument("code2")
    pr.add_argument("--phase", choices=["none", "growth", "stock"], default="none",
                    help="可选相位修正：增量/growth 或 存量/stock，默认关闭")
    pr.add_argument("--format", choices=["txt", "json"], default="txt")
    pr.add_argument("--out", default=None)
    pr.set_defaults(fn=cmd_pair)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
