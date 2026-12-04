# CHANGELOG

## 1.0.0 · 2026-12-01

首个公开版本。数据版本 `Le0.2697`（2026-09-07）。

### 发布前审计修复

- **置信度口径与文档对齐**：18 题深测里出现 3-2-1（占比 50%）时，原实现判「中」，与 SKILL.md「6 题没有过半即降为边缘」矛盾。改为：平票 → 取最后一次作答并降边缘；未过半但不平票 → 保留多数票、降边缘；≥2/3 高；>1/2 中；≤1/2 或平票边缘。`references/interpretation-guide.md` 同步措辞。
- **Windows 编码**：脚本顶部加 `sys.stdout/stderr.reconfigure(encoding="utf-8")`，避免 cp936 控制台在 emoji 上抛 `UnicodeEncodeError`。
- **`pair` 支持 `--format json`**，便于 Agent 二次加工；`score` / `card` / `pair` 均支持 `--out` 落盘（utf-8）。
- **`check` 自检从 12 项扩到覆盖**：数据字段（edition/edition_date/count）、文案重复（tagline/desc/advice/wisdom）、九章 9×3 结构、维度三态齐全、题号连续、选项**恰好覆盖该轴三态**（原实现只校验维度前缀，全写成 X1 也能通过）、选项文案去重、深测前 9 题必须与快测逐字一致、27 型渲染全覆盖 + 免责声明哨兵。
- **`score` 不再可能抛未捕获异常**：兽码非法时统一返回退出码 2。
- 删除未使用的 `itertools` 导入。
- 新增 `tests/test_lw27.py`（90 项零依赖自测）、`README.md`、`README.en.md`、`LICENSE`、`.gitignore`。

### 已知短板

1. 9 题 3 态多数票分辨率低，平票靠「取最后一次作答」兜，会出现边缘型。
2. 无强度维度（「很像／有点像」无处表达）。
3. 三态命名带褒贬（依赖/机会/激进），答题有社会赞许倾向。
4. 尚无单文件网页版，因此**没有** Python ↔ 网页版的逐位一致性闸（只有 CLI 自测闸）。
5. 兽型文案目前只有中文，`README.en.md` 已就位但数据层未双语。
