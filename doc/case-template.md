# 案例写作与复核模板

每个案例放在 `content/cases/<case-id>/`。以首篇 `2008-goldman-capital` 为可运行示例，复用字段和研究过程，不复用其历史判断。

## 先建立问题

用一句话写清：谁，在什么时点，面对什么问题，在什么约束下，从哪些现实选项中作选择？列出 3—7 个能被证据支持或推翻的主张；为每个主张写需要什么材料。

## 三份文件的分工

| 文件 | 内容 |
| --- | --- |
| `research.md` | 研究边界、主张地图、来源路径、数值换算、反证和缺口、核读与复核记录 |
| `case.json` | 元数据、公开信息卡、教学重建、可执行选项、实际行动、阶段结果、学习结论、迁移题、原子证据与主张映射 |
| `article.md` | 复盘正文；通过 `[E01](#evidence-E01)` 紧邻引用，构建时渲染为可展开证据链接 |

共用来源放在 `content/sources.json`，同一个 `source_id` 只维护一份。文档身份核验在 `content/letter-reviews.json`；库存与缺口表由 `lab/audit_sources.py` 生成。

## 内容契约 v1

`schema_version` 为 1。`case_id` 与目录相同，只含小写字母、数字和连字符。每年可关联多个案例，`primary_year` 是入口年份，`years` 可以包含实际决策及后续结果年份。

`decision_cutoff` 使用 ISO 日期，正文同时说明时区和时点精度。`information.kind` 只能是 `public` 或 `reconstruction`；对应证据的 `availability` 分别为 `public`、`reconstructed`。其他仅用于复盘的证据为 `retrospective`。

公开信息需要已确认的公开日期，不晚于截点。文档落款不能替代首次公开日期。若某一教学条件来自事后材料，明确写 `reconstruction_notice`；未知资料不进入当时信息包。

若档案只能核实出版月份，可用 `public_at: YYYY-MM`、`public_at_precision: month`，并填写 `public_at_basis` 说明出版月份证据。验证按月末作为最晚可能日期；月中截点不能默认已经公开。档案排序字段中的 `01` 不证明每月第一天发行。

每条证据记录来源、定位、事实或短释义、发生时间、事实性质、置信度及边界。涉及数字的卡片尽量增加原始 `value`、`unit`、`scope`；正文换算写在研究底稿，不能静默改变口径。

选项至少两项，最多四项。每项包含行动 `label`、最强理由 `reason`、代价 `cost` 和复盘问题 `reflection`。不要添加 `correct`、得分或“选中 Buffett”标记。明确区分选项的可执行条件与研究者编写的教学假设。

每条 `lesson` 必须有方法、适用条件、证据、误用方式和改变判断的信号。`transfer` 至少改变一个条件，让读者再次解释自己的选择。

阶段结果 `outcomes` 至少一项；每项必须有非空字符串 `date`、`title`、`text` 及可解析的 `evidence_ids`。日期保留来源实际精度，不为时间线补造具体日。字段在内容校验时检查，不能等页面渲染才发现缺少标题。

## 状态与复核

`draft`、`researching` 不进入站点案例列表。`reviewed` 表示本次列出的主张、引用和时间已经核读；`published` 仅用于通过发布验收后的正式发布。独立人工审阅和试读另行记录，不因为自动检查通过而宣称完成。

核心内容或来源改变后，先回到 `researching`，重新核对受影响的主张，再更新复核记录。脚本只检查结构、引用关系和部分时间规则，不能判断一个历史解释是否有说服力。

`review.content_sha256` 将复核记录绑定到案例字段、正文、所用来源元数据和本地原件字节。改变这些内容后，旧指纹会使构建失败；未使用来源的变更不影响该案例。状态及复核记录本身、未渲染的研究笔记不参与指纹。指纹只检测变更，不能证明史料正确或已经得到独立审核。

完成实质复核后运行 `.venv/bin/python lab/review_case.py <case-id>`。命令只打印候选指纹并检查结构，不改文件、不自动批准案例。由复核者把结果写入 `review.content_sha256`，同步记录日期、范围和状态，再执行构建。不要用批量刷新指纹来消除待复核错误。

复核时逐项问：引用能证明相邻的完整句子吗？同源转载是否被误认为独立支持？选项有没有合理的另一面？是否存在提前知道结果的措辞？普通读者能否取得同样的权利？如果判断错了，什么证据会让结论改变？

## 验证命令

```bash
.venv/bin/python lab/case_data.py
.venv/bin/python -m unittest discover -s lab -p 'test_*.py'
.venv/bin/python lab/build_site.py --output .cache/preview-v1
.venv/bin/python lab/verify_site.py .cache/preview-v1
```

浏览器检查另见 README。机器检查通过以后仍需阅读生成页、展开原文，并检查桌面与手机效果。

需要试阅尚未签署审核的草稿时，显式生成隔离预览，例如：

```bash
.venv/bin/python lab/build_site.py --output .cache/bnsf-draft --draft-case 2009-bnsf-cash-and-stock
```

`--draft-case` 只允许输出到 `.cache` 的子目录，拒绝覆盖默认站点。预览显示草稿警告且不增加完整练习计数；普通构建不会导出草稿页面、数据或其独有来源副本。预览和工程测试都不生成内容审核回执，更不代替独立审阅或读者试读。
