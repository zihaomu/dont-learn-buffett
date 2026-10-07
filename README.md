# Don't Learn Buffett

先回到历史现场，再决定学什么。

从 Buffett 的合伙人信、股东信和年报提出问题，再用同期公告、政策文件、统计和不同立场的材料还原决策。让读者先写下自己的选择、依据、风险和改变主意的条件，再阅读实际行动与后果。

“Don't Learn Buffett”不是预先否定 Buffett，而是提醒我们不要把动作当成方法。研究应允许发现值得学习的判断、依赖特殊条件的机会，以及不该重复的错误；结论可以被新证据修正。

## 当前状态

首版建设中，四案例本地预览已形成，**尚未宣告公开发布 ready 或部署**。方向见 [项目方向](doc/project-direction.md)，实际进度见 [落地进度](doc/progress.md)，通过项与待办见 [验收记录](doc/release-readiness.md)。

最新完成 **[Tesco 决策练习](html/invest/cases/2014-tesco-reassessment.html)**：回到 2014 年 9 月 22 日更正公告之后，讨论退出、减仓与有期限的等待。复盘分开 2013 年部分减持、后续披露和投资结果；12 条证据连接 6 份来源，不替 Buffett 编造交易日或私人心理。

**[决策地图](html/invest/research.html)** 最初挖掘的 15 项中，Tesco 已形成完整案例，剩余 **14 项待研究候选**；另列四条案例深化链。候选公开原信定位和材料缺口，不计入完整练习，也不将 Tesco 重复计数。挖掘记录见 [研究底稿](doc/decision-discovery.md)。

另有一篇可以直接阅读的深读：[下跌时的耐心，什么时候变成拖延？](content/readings/patience-or-delay.md)，对照 Washington Post 与 Tesco，区分价格变化、经营恶化和信息可信度。它包含后续结果，不计入完整决策练习数量。

| 案例 | 当前可读内容 | 状态 |
| --- | --- | --- |
| [2008 · Goldman Sachs](content/cases/2008-goldman-capital/research.md) | 交易条款、流动性、政策不确定性；判断—复盘—迁移 | 本轮原文已核，独立人工审阅与试读待完成 |
| [1985 · 纺织业务](content/cases/1985-textile-exit/research.md) | 继续经营前提、竞争性资本开支、员工责任、错误与修正 | 本轮原文已核，独立人工审阅与试读待完成 |
| [1973 · Washington Post](content/cases/1973-washington-post/research.md) | 报价与估值、牌照争议、股东权利、下跌后的判断 | 本轮所列原文已核，缺口明确；独立人工审阅与试读待完成 |
| [2014 · Tesco](content/cases/2014-tesco-reassessment/research.md) | 经营压力、披露可靠性、等待期限与持仓风险；三个选项及资金约束迁移 | 本轮所列原文已核，2013 年未另算完成案例；独立人工审阅与试读待完成 |

77 份信件 PDF 是档案库存，不等于 77 份完整、已核资料；1983—1985 年转载副本已发现截断并明确标记。另保存了三份 Tesco 公告／监管 PDF，已读范围逐份登记。68 个年度入口和 16 个旧事件入口保留，但不再从年代模板自动制造每年的决策故事。详情见 [资料审计](doc/source-audit.md)。

## 本地运行

推荐 Python 3.12 与 `uv`。静态构建不联网、不需要 API key；依赖安装需要网络。

```bash
uv venv .venv --python 3.12
uv pip install -r requirements.txt
.venv/bin/python lab/case_data.py
.venv/bin/python lab/build_site.py --output .cache/preview-v1
.venv/bin/python -m http.server 8765 --bind 127.0.0.1 --directory .cache/preview-v1
```

打开 <http://127.0.0.1:8765/>。判断只保存在当前设备浏览器的本地存储，不上传；浏览器禁用存储时可在当前页练习。不启用 JavaScript 也能进入完整静态复盘。

直接进入 Tesco：<http://127.0.0.1:8765/cases/2014-tesco-reassessment.html>；决策地图：<http://127.0.0.1:8765/research.html>；深读：<http://127.0.0.1:8765/readings/patience-or-delay.html>。相关年份页也会链接到地图中的具体决策点。

验证后更新仓库内的生成结果：

```bash
.venv/bin/python lab/build_site.py
```

输出在 `html/invest/`。构建先在新目录生成并验证站内链接，再替换目标；默认目标的旧生成内容保存在 `.cache/build-backups/`。不要直接编辑生成 HTML，改输入文件后重新构建。不要以非本项目目录作为 `--output`。

## 检查

```bash
uv pip install -r requirements-dev.txt
.venv/bin/python -m unittest discover -s lab -p 'test_*.py'
.venv/bin/python lab/verify_returns.py
.venv/bin/python lab/verify_site.py .cache/preview-v1
# 可选：联网探测来源入口（不等于完整原文核对）
.venv/bin/python lab/check_source_links.py
# 保持上方本地预览服务运行，再执行：
.venv/bin/python lab/verify_browser.py --screenshots .cache/qa
```

浏览器检查优先使用本机 macOS Chrome；其他环境可传 `--executable /path/to/chrome`，或先运行 `.venv/bin/playwright install chromium` 使用测试浏览器。自动检查覆盖引用关系、时序规则、链接、保存／展开／迁移流程和窄屏，但不能替代史料判断与真实读者试读。

重新扫描资料元数据（不修改原 PDF）：

```bash
uv pip install -r requirements-research.txt
.venv/bin/python lab/audit_sources.py
```

身份与完整性核读结论维护在 `content/letter-reviews.json`。审计脚本生成库存和缺口表，不自动把文件升级为已审核。

旧页面和下载地址的结构调整见 [迁移说明](doc/migration.md)。试读尚未发生，方案和空白记录见 [读者试读](doc/reader-trial.md)。

## 内容如何组织

```text
content/cases/<case-id>/
  research.md       研究底稿、反证、数字换算与缺口
  case.json         场景、选项、证据、主张、迁移与状态
  article.md        复盘正文，紧邻事实引用证据 ID
content/sources.json  共用来源、时间、已读范围与局限
content/discovery.json  新选题、原信定位、缺口与既有案例深化方向
content/readings/     明确标为事后对照的深读，不计入完整练习
lab/                 数据审计、生成、验证
raw_data/            保留原始资料与可重建数据
html/invest/         生成的静态站点
doc/                 方向、方法、模板、进度与审计
```

新增案例从 [案例模板](doc/case-template.md) 开始。只有 `reviewed`／`published` 进入完成案例列表；其中 `reviewed` 不代表独立人工审阅或正式发布。核心内容、正文、所用来源或本地原件改变后，审核指纹会失效，必须重新核对并登记，不能靠重新构建自动续签。

待研究选题只接受 `source_located`，文章采用 `editorial_reading`，与案例发布流程分开。选题不得仅修改状态就升级为案例，必须另补研究底稿、事前信息与完整证据链；完成后移出候选队列，地图中的 `case_available` 入口必须指向通过审核指纹检查的案例。Tesco 已完成本轮扩展，接续优先级：1969 合伙企业收尾 → Dexter → 1976 GEICO。

## 研究边界

- 发生日期、文档落款与首次公开日期分开；后来的事实不提前进入“当时已知”。无法还原的部分明确写“教学重建”。
- 选项不以是否猜中 Buffett 评分，不给未执行的抽象选项编造收益曲线。
- 1965—2024 年展示 Berkshire 每股市值与 S&P 500 含股息回报，同起点重新累计；保留早期非自然年区间说明。1957—1964 年分别列出合伙企业分配前、有限合伙人结果和原信含股息 Dow，不拼成同一可投资产品；核对记录见 [收益审计](doc/returns-audit.md)。
- 股东信是参与者记录，不是所有因果关系的最终裁判。公司自述、独立统计、劳工或媒体评论按各自能证明的范围使用。
- 历史教育材料，不提供实时交易、荐股或收益保证。完整方法见 [研究方法](doc/research-method.md)。

`lab/build_dataset.py` 保留为旧加工数据的追溯工具，正常构建不必运行；修改或重新抓取历史数据后，应重新核对口径及原始出处。部署前仍须通过项目方向中的 ready 清单，并确认实际托管路径；本轮没有发布到外部站点。
