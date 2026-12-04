# Lew27 Personality Test · 27 Beasts (L Edition)

> **LiuShi RenXue (刘师人学)** — Map a personality onto three coordinates; each of the 27 types gets a memorable "spokesbeast" from a Chinese cultural frame.
> For self-reflection only. Not a diagnosis. Not a ranking of ability.

[中文 README](README.md) · [27-type cheat sheet](references/types-quickref.md) · [Interpretation guide](references/interpretation-guide.md)

---

## What it is

A **3 axes × 3 states = 27 types** personality inventory:

| Axis | Question | States |
|---|---|---|
| **X Individual style** | how you act | X1 Aggressive · X2 Steady · X3 Flexible |
| **Y Intimacy** | how you relate | Y1 Dominant · Y2 Dependent · Y3 Independent |
| **Z Resources** | how you obtain & allocate | Z1 Control · Z2 Opportunist · Z3 Create |

Your **beast code** joins the three, e.g. `X1Y1Z1` → 🦖 **Tyrant Dragon** (Chapter of Fire · Dominion).
The 27 types are grouped into nine chapters (Fire / Thunder / Wind / Earth / Water / Moon / Sun / Star / Rainbow), three types each. The chapters are mnemonic imagery — no astrology, no fortune-telling.

## What it is not

- **Not LX-12** (12 zodiac types, 3 binary axes, 12 Likert items, three-letter codes).
- **Not Lew27 Z Edition (Zoo)** (9 items, different naming, 27 beasts of the 主动/随流/个性 family).
  L Edition uses `X1/X2/X3`-style codes, 9 or 18 items, and the nine-chapter frame. **Codes are not convertible between the systems.**
- **Never used for**: mental-health screening, clinical diagnosis, intelligence assessment, hiring filters, matchmaking scores.

## Quick start

No third-party dependencies, Python 3.8+:

```bash
git clone https://github.com/wasinc/lew27-beast-l.git
cd lew27-beast-l

python3 scripts/lw27.py quiz --mode 9            # 9-item quick test
python3 scripts/lw27.py score --answers "1A 2B 3C 4A 5B 6C 7A 8B 9C" --mode 9 --name "Alex"
python3 scripts/lw27.py pair X1Y1Z1 X3Y2Z3       # two-person compatibility
python3 scripts/lw27.py list                     # 27-type cheat sheet
python3 scripts/lw27.py check                    # data self-check
```

- `--mode 9` quick (~3 min) / `--mode 18` deep (~6 min, extra items per axis)
- Answer formats: `1A 2B 3C…`, `1A,2B,3C`, `ABCABCABC`, `X1,Y2,Z3,…`
- `--format md|txt|json` (pair: `txt|json`), `--out FILE` writes to disk
- On Windows use `python` if `python3` is absent; UTF-8 output is reconfigured internally so cp936 consoles don't crash on emoji

### Install as an Agent skill

The repo root *is* the skill root:

```bash
git clone https://github.com/wasinc/lew27-beast-l.git ~/.claude/skills/lew27-beast-l   # or ~/.codex/skills/
```

`SKILL.md` encodes the delivery discipline (max 3 questions per turn, verbatim wording, never answer for the user), the four-layer interpretation structure, and the red lines.

## Two-person compatibility

```bash
python3 scripts/lw27.py pair X1Y1Z2 X3Y2Z3
```

Reported in **two separate columns, never merged into a single score**:

- **S · getting along** (X/Y axes) — day-to-day friction
- **V · same direction** (Z axis) — same resource logic, same finish line
- **T** + quadrant: 🌟 Golden pair / 🍻 Drinking buddies / 🧭 Same road, different tempo / 🌫️ One-leg companions
- `--phase growth|stock` optional phase correction, **off by default**

Conclusions must answer "what can you build together", not "are you a match".

## Repository layout

```
lew27-beast-l/
├── SKILL.md                    # Agent skill definition (repo root = skill root)
├── scripts/lw27.py             # engine: quiz / scoring / card / pairing (zero deps)
├── references/
│   ├── beasts-27.json          # 27 types × 12 fields — edit content here only
│   ├── questions-9-18.json     # 9-item quick + 18-item deep item bank
│   ├── types-quickref.md       # generated cheat sheet — do not hand-edit
│   └── interpretation-guide.md # interpretation rules, confidence wording, red lines
├── templates/                  # md / txt report templates
└── tests/test_lw27.py          # 90-check self-test, zero dependencies
```

## Verification

```bash
python3 tests/test_lw27.py     # 90 checks: data / item bank / parsing / scoring / rendering / pairing / CLI
python3 scripts/lw27.py check  # data self-check incl. render coverage and disclaimer sentinel
```

Both must be green before committing any change to items or type data.

## Data version

- Skill version `1.0.0`; data version `Le0.2697` (2026-09-07)
- Type data, item bank and cheat sheet must stay in sync; the cheat sheet is generated, never hand-edited

## Boundaries

> A trait-level description for self-reflection — not an ability assessment, not a psychological or medical diagnosis, and not the sole basis for hiring or major decisions.

- No type is better than another; every type has both gifts and costs
- No predictions about success, wealth, marriage, lifespan or health
- Answers are used only within the current session: not uploaded, not persisted, not reused across sessions

## License

MIT © 2026 Shuibian (Beijing) Technology Co., Ltd. (LXgames)
