# 首版静态站点迁移说明

现有年度与事件 HTML URL 全部保留，内容转为资料索引或相关案例入口；未研究年份不再生成模拟选择和收益。

旧数据下载 URL 也保留，但以下结构发生了有意的不兼容变更。不能让旧程序在不更新解析逻辑的情况下继续把它们当成已审核案例。

| 旧入口 | 当前内容 | 接入方式 |
| --- | --- | --- |
| `data/decisions.json` | 明确标为 `retired` 的说明对象，不再是年度决策数组 | 改读 `data/cases.json`；按 `case_id`，而非一年度一个决定 |
| `data/events.csv` | 16 个旧选题的年份、slug、状态、索引 URL | 只用于导航；不用旧事件文案作为完成案例 |
| `data/source_manifest.json` | v2 清单，指向具体数据文件 | 来源读 `sources.json`；逐份 PDF 状态读 `letter_inventory.json` |
| `data/returns.csv` | 原加工表仍保留全部字段 | 不用旧拼接累计值或不含股息基准替代收益页；早期新三列表见 `partnership-returns.json` |

原始 PDF、旧加工数据和研究记录没有删除。构建会先验证暂存目录，再替换站点；上一版站点保留在 `.cache/build-backups/` 或预览目录旁的 `dlb-previous-*` 中。备份不属于正式发布内容，不应用作新页面的数据源。

2026-12-14 起，[公开试读版](https://zihaomu.github.io/dont-learn-buffett/)由 `gh-pages` 根目录提供。站点根路径对应默认构建的 `html/invest/`，路径中不再加 `html/invest/`。`html/invest-hub/` 是另一个既有入口，未改动。原版 Tesco 保留，新增 [分步练习](https://zihaomu.github.io/dont-learn-buffett/cases/tesco-replay.html)。
