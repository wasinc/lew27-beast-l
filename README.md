# Lew27 人格测评 · 27 兽 L 版

> **刘师人学（LiuShi RenXue）** 出品 —— 把人格落在三个坐标上，每型配一只中国语境下好记的「代言兽」。
> 本结果只做倾向性描述，不是心理诊断，也不是能力排名。

[English README](README.en.md) · [27 型速查表](references/types-quickref.md) · [解读规范](references/interpretation-guide.md)

---

## 一、这是什么

一套 **3 轴 × 3 态 = 27 型** 的人格倾向测评。三个坐标：

| 轴 | 问的是什么 | 三态 |
|---|---|---|
| **X 个体性格** | 怎么做事 | X1 激进 · X2 稳健 · X3 灵活 |
| **Y 亲密关系** | 怎么相处 | Y1 主导 · Y2 依赖 · Y3 独立 |
| **Z 社会资源** | 怎么获取和分配 | Z1 掌控 · Z2 机会 · Z3 创造 |

你的兽码 = 三个坐标拼起来，例如 `X1Y1Z1` → 🦖 **暴龙王**（火之章 · 统治）。
27 型按九章分组（火雷风土水月日星虹），每章 3 型。九章是**记忆用的意象**，不做命理、不推运势。

## 二、它不是什么（重要）

- **不是 LX-12 生肖版**：那套是 3 轴 × 2 极 = 12 生肖、三字码（如 `A-X-B`）、12 题 Likert。
- **不是 Lew27 Z 版（动物园 Zoo）**：那套是 9 题、3 轴三态（主动/随流/个性 × 强势/弱势/鸡贼 × 霸道/协作/阴谋）、27 兽。
  本 L 版用 **X1/X2/X3 式坐标码**、9 或 18 题、九章体系，**码不能与上面任何一套换算**。
- **不做**：心理/精神健康筛查、临床诊断、智力能力评估、招聘淘汰、婚恋排名。

## 三、快速开始

零第三方依赖，Python 3.8+：

```bash
git clone https://github.com/wasinc/lew27-beast-l.git
cd lew27-beast-l

python3 scripts/lw27.py quiz --mode 9           # 看 9 题快测题库
python3 scripts/lw27.py score --answers "1A 2B 3C 4A 5B 6C 7A 8B 9C" --mode 9 --name "张三"
python3 scripts/lw27.py pair X1Y1Z1 X3Y2Z3      # 双人合盘
python3 scripts/lw27.py list                    # 27 型速查
python3 scripts/lw27.py check                   # 数据自检
```

### 网页版（推荐给被测者本人）

直接用浏览器打开 **`web/index.html`** —— 单文件、离线、零依赖、手机优先。做题、出卡、复制分享文案、双人合盘、27 型速查都在里面。

网页版的数据由 `scripts/build_web.py` 从 `references/*.json` 注入生成，**不允许手写数据**；改了兽型或题库必须重跑生成器，再用差分测试确认网页版与 CLI 结果逐位一致。

- `--mode 9` 快测（约 3 分钟）/ `--mode 18` 深测（约 6 分钟，同维度加测，结果更稳）
- 答案解析支持四种写法：`1A 2B 3C…`、`1A,2B,3C`、`ABCABCABC`、`X1,Y2,Z3,…`
- `--format md|txt|json`（pair 为 `txt|json`），`--out 文件` 落盘
- Windows 上没有 `python3` 就换 `python`；脚本已内置 UTF-8 重设，cp936 控制台不会崩 emoji

### 作为 Agent 技能安装

仓库根目录就是技能根目录，整仓克隆到技能目录即生效：

```bash
git clone https://github.com/wasinc/lew27-beast-l.git ~/.claude/skills/lew27-beast-l   # 或 ~/.codex/skills/
```

SKILL.md 里写清了出题纪律（一次最多 3 题、逐字用题库原文、不替用户作答）、解读四层结构（定位／成因／适用／代价）和红线（不分高低、不做预测、不做诊断）。

## 四、双人合盘

```bash
python3 scripts/lw27.py pair X1Y1Z2 X3Y2Z3
```

**分栏输出，不合并成一个总分**：

- **相处指数 S**（X/Y 轴）：处不处得来，日常摩擦大不大
- **同向指数 V**（Z 轴）：资源逻辑是否同路，走不走得到同一个终点
- **综合 T** + 四象限：🌟 黄金搭档 / 🍻 酒肉战友 / 🧭 同道不同频 / 🌫️ 一程之伴
- `--phase growth|stock` 为可选相位修正（增量期／存量期），**默认关闭**

结论要落到「能不能一起做什么」，而不是「你们配不配」。

## 五、仓库结构

```
lew27-beast-l/
├── SKILL.md                    # Agent 技能定义（放根目录：一套文件既是文档也是技能）
├── scripts/
│   ├── lw27.py                 # 引擎：题库/计分/出卡/合盘（零依赖）
│   └── build_web.py            # 把数据注入网页模板，生成单文件 web/index.html
├── references/
│   ├── beasts-27.json          # 27 型数据（12 字段）← 改内容只动这里
│   ├── questions-9-18.json     # 9 题快测 + 18 题深测题库
│   ├── types-quickref.md       # 27 型速查表（由数据生成，勿手改）
│   └── interpretation-guide.md # 解读规范、置信度讲法、七条红线
├── templates/                  # 报告的 md / txt 模板
├── web/
│   ├── index.template.html     # 网页模板（含计分代码切片，与 Python 等价）
│   └── index.html              # 生成产物：单文件离线网页，直接双击可用
└── tests/
    ├── test_lw27.py            # 闸 1 · 自测：91 项检查，零依赖
    └── test_web_parity.py      # 闸 2 · 网页版与 CLI 逐位一致（需要 node）
```

## 六、验证（两道闸，缺一不可）

```bash
python3 scripts/build_web.py            # 改过数据后必须先重新生成网页
python3 tests/test_lw27.py              # 闸 1：91 项，零依赖
python3 tests/test_web_parity.py        # 闸 2：1800 组差分，需要 node
python3 scripts/build_web.py --check    # 确认 web/index.html 没落后于数据
```

闸 2 的做法：把 `web/index.html` 里的计分切片抽出来丢进 node，与 Python 跑同一串随机答案与兽码（含平票、未过半等极端分布），逐位比对**兽码、各轴状态、各轴置信度、票数、S/V/T/档位/四象限**，要求 0 差异。这道闸真实抓出过一个设计缺陷：早期置信度档位设成「≥2/3 高 / >1/2 中」，而在 3 票与 6 票的题量下**「中」永远算不出来**（死档），已改为「≥5/6 高 / ≥2/3 中 / 其余边缘」，三档均可达。

改题库或兽型数据后，两道闸都必须全绿再提交。

## 七、数据版本

- 技能版本 `1.0.0`；数据版本 `Le0.2697`（2026-09-07）
- 兽型数据、题库、速查表三处必须同步；速查表由数据生成，**不要手改**

## 八、边界

> 本结果为倾向性人格描述，非能力评估、非心理/医学诊断，不用于招聘筛选或重大决策的唯一依据。

- 27 型不分高低，每型都能讲出优势与代价
- 不预测成败、财富、婚姻结果、寿命与健康
- 答案只在当前会话内用于计分，不上传、不存档、不跨会话引用

## License

MIT © 2026 水边（北京）科技有限公司（LXgames）
