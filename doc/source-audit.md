# 原始资料与旧案例审计

由 `python lab/audit_sources.py` 从本地文件和 `content/letter-reviews.json` 生成。文件校验值用于追踪版本，不证明来源真实性。

## 77 份信件的核验队列

身份核对仅表示已确认署名、落款和相关页，不能等同全信事实审核。落款日期不是首次公开日期；未知值保留为空。

| 文档 | PDF 页数 | 文档日期 | 核验状态 | 完整性 | 来源路径与待办 |
| --- | --- | --- | --- | --- | --- |
| [1957](../raw_data/primary/warren_buffett_letters/1957.pdf) | 3 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1958](../raw_data/primary/warren_buffett_letters/1958.pdf) | 3 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1959](../raw_data/primary/warren_buffett_letters/1959.pdf) | 2 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1960](../raw_data/primary/warren_buffett_letters/1960.pdf) | 8 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1961-h1](../raw_data/primary/warren_buffett_letters/1961-h1.pdf) | 3 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1961](../raw_data/primary/warren_buffett_letters/1961.pdf) | 15 | 待核 | identity_checked | 组合包现有正文提取全文已读；未认证原始通信、完整附件及全年通信范围。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1962-h1](../raw_data/primary/warren_buffett_letters/1962-h1.pdf) | 4 | 1962-07-06 | identity_checked | 正文与组合包重复；未认证原始通信及附件完整性。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1962](../raw_data/primary/warren_buffett_letters/1962.pdf) | 19 | 待核 | identity_checked | 组合包现有正文提取全文已读；未认证原始通信、完整附件及全年通信范围。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1963-h1](../raw_data/primary/warren_buffett_letters/1963-h1.pdf) | 7 | 1963-07-10 | identity_checked | 正文与组合包重复；未认证原始通信及附件完整性。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1963](../raw_data/primary/warren_buffett_letters/1963.pdf) | 16 | 待核 | identity_checked | 组合包现有正文提取全文已读；未认证原始通信、完整附件及全年通信范围。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1964-h1](../raw_data/primary/warren_buffett_letters/1964-h1.pdf) | 4 | 1964-07-08 | identity_checked | 正文与组合包重复；未认证原始通信及附件完整性。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1964](../raw_data/primary/warren_buffett_letters/1964.pdf) | 18 | 待核 | identity_checked | 所列组合包正文已读，未与原始通信认证，所引附件未齐；全文读取不等于历史事实全部核准。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1965-h1](../raw_data/primary/warren_buffett_letters/1965-h1.pdf) | 4 | 1965-07-09 | identity_checked | 正文与组合包重复；未认证原始通信及附件完整性。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1965](../raw_data/primary/warren_buffett_letters/1965.pdf) | 15 | 待核 | identity_checked | 所列组合包正文已读，未与原始通信认证，所引附件未齐；全文读取不等于历史事实全部核准。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1966-h1](../raw_data/primary/warren_buffett_letters/1966-h1.pdf) | 5 | 1966-07-12 | identity_checked | 正文与组合包重复；未认证原始通信及附件完整性。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1966](../raw_data/primary/warren_buffett_letters/1966.pdf) | 15 | 待核 | identity_checked | 所列组合包正文已读，未与原始通信认证，所引附件未齐；全文读取不等于历史事实全部核准。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1967-h1](../raw_data/primary/warren_buffett_letters/1967-h1.pdf) | 3 | 1967-07-12 | identity_checked | 正文与组合包重复；未认证原始通信及附件完整性。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1967](../raw_data/primary/warren_buffett_letters/1967.pdf) | 8 | 待核 | identity_checked | 两封通信的八页可得正文已读；七月信所附 DRC 首份年报及 Mr. May 文章缺失，通信原件与首次公开时间未认证。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1968-h1](../raw_data/primary/warren_buffett_letters/1968-h1.pdf) | 3 | 1968-07-11 | identity_checked | 三页与 1967.pdf 的 6—8 页逐页同文；缺随信 DRC 首份年报及 Mr. May 文章，原通信版本待认证。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1968](../raw_data/primary/warren_buffett_letters/1968.pdf) | 6 | 1969-01-22 | identity_checked | 六页至署名可读；原始通信认证及随信审计未完成。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1969-midyear](../raw_data/primary/warren_buffett_letters/1969-midyear.pdf) | 3 | 1969-05-29 | identity_checked | 三页至署名可读；与 1969.pdf 1—3 页文本重复。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1969](../raw_data/primary/warren_buffett_letters/1969.pdf) | 16 | 待核 | identity_checked | 四封正文及署名可定位，12 页只续附件清单；律师意见、审计等附件正文缺失。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1970](../raw_data/primary/warren_buffett_letters/1970.pdf) | 8 | 1970-02-25 | identity_checked | 八页为致合伙人的免税债券通信，不是 Berkshire 年报；原通信认证及首次公开日期未知。 | lab/organize_primary_pdfs.py：早期合伙企业汇编分拆；部分为跨信件组合包，待核对；公开时间待核 |
| [1971](../raw_data/primary/warren_buffett_letters/1971.pdf) | 3 | 1972-03-13 | identity_checked | 三页年信与年报扫描的信件段对照；不含全套财报、协议与其他披露，首次公开日期未知。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1972](../raw_data/primary/warren_buffett_letters/1972.pdf) | 4 | 1973-03-16 | identity_checked | 本地 PDF 3 定期存款占比为 50%，年报扫描 PDF 5／印刷 3 为 60%，且本地银行名有省略；保留原字节，该数引用扫描原页，不静默改正。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1973](../raw_data/primary/warren_buffett_letters/1973.pdf) | 4 | 1974-03-29 | identity_checked | 本地 PDF 2 的 Home & Auto 报告系统段漏掉正在纠正一句；原年报 PDF 4／印刷 2 有该句。纠正属于 1974 报告时状态，不能推定 1973 已完成。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1974](../raw_data/primary/warren_buffett_letters/1974.pdf) | 4 | 1975-03-31 | identity_checked | 本地 PDF 3 将保险准备金句接到银行费用句，漏掉 Insurance Investment Results 和大部分 Banking Operations；对照年报扫描 PDF 3—4／印刷 2—5。原文件保留，不能将缺段副本视为完整年信。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1975](../raw_data/primary/warren_buffett_letters/1975.pdf) | 5 | 待核 | identity_checked | 本地 PDF 4 从银行存款句跳入 K&W 销售额尾句，漏掉银行余文、Blue Chip、所得税及 K&W 收购主体段；对照扫描 PDF 8／印刷 5。扫描自身 PDF 4、6 重复印刷 3，PDF 5 才是印刷 2，须按印刷页序读。两版均未见落款日期。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1976](../raw_data/primary/warren_buffett_letters/1976.pdf) | 5 | 1977-03-21 | identity_checked | 本地五页年信与年报扫描 PDF 4—7／印刷 2—5 对照；只核信件，不含全套年报与交易文件。首次公开日未知。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1977](../raw_data/primary/warren_buffett_letters/1977.pdf) | 6 | 1978-03-14 | identity_checked | 六页正文与官方 HTML 的字母数字序列在忽略排版、标点及标题后相符；不等于财报附注齐全、原始发布认证或全文事实审核。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1978](../raw_data/primary/warren_buffett_letters/1978.pdf) | 8 | 1979-03-26 | identity_checked | 八页正文与官方 HTML 的规范化字母数字序列相符（除标题）；未认证首次公开及全套年报，不将比较报表重述当成 1977 已合并。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1979](../raw_data/primary/warren_buffett_letters/1979.pdf) | 12 | 1980-03-03 | identity_checked | 十二页正文的规范化字母数字序列与官方 HTML 相符（除标题）；并非全部附件、事实和法律称谓均经独立审核。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1980](../raw_data/primary/warren_buffett_letters/1980.pdf) | 11 | 1981-02-27 | incomplete_copy | 本地 PDF 11 在工伤保险段句中截断，漏掉后续 Cypress、纺织收缩、Rockford 银行处置、融资及落款。原字节保留；必须使用官方全文补齐，不把缺段 PDF 当完整年信。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1981](../raw_data/primary/warren_buffett_letters/1981.pdf) | 4 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1982](../raw_data/primary/warren_buffett_letters/1982.pdf) | 4 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1983](../raw_data/primary/warren_buffett_letters/1983.pdf) | 15 | 待核 | incomplete_copy | 第 15 页在 annua 一词中途结束；渲染确认原页面如此，不是提取故障。未覆盖完整信件，不从本副本推定落款。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1984](../raw_data/primary/warren_buffett_letters/1984.pdf) | 15 | 待核 | incomplete_copy | 第 15 页在 major cloud ove 中途结束，已渲染确认。第 1—2 页经营利润表可读，但不能把本文件当作完整信件。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1985](../raw_data/primary/warren_buffett_letters/1985.pdf) | 20 | 待核 | incomplete_copy | 第 20 页在 We expect WPC’s business values to grow at 中途结束，已渲染确认。纺织关停章节在第 5—8 页可读；完整信件与落款须以官方 HTML 补证。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1986](../raw_data/primary/warren_buffett_letters/1986.pdf) | 22 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1987](../raw_data/primary/warren_buffett_letters/1987.pdf) | 23 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1988](../raw_data/primary/warren_buffett_letters/1988.pdf) | 22 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1989](../raw_data/primary/warren_buffett_letters/1989.pdf) | 9 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1990](../raw_data/primary/warren_buffett_letters/1990.pdf) | 3 | 1991-03-01 | incomplete_copy | 已目检第 3 页，收益表在 See 处截断。富国银行买入和房地产贷款风险讨论只在官方完整网页核读。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1991](../raw_data/primary/warren_buffett_letters/1991.pdf) | 15 | 1992-02-28 | identity_checked | 本地 15 页副本在 USAir 的 cost 处截断，缺余文及落款；完整正文请查官方 HTML。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1992](../raw_data/primary/warren_buffett_letters/1992.pdf) | 20 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1993](../raw_data/primary/warren_buffett_letters/1993.pdf) | 5 | 1994-03-01 | incomplete_copy | 五页副本在第 5 页收益表的 Kirby 行截断，目检确认，后续表格、脚注与正文缺失。Dexter 段可读；完整信及 1994-03-01 落款须查官方 HTML。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1994](../raw_data/primary/warren_buffett_letters/1994.pdf) | 5 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1995](../raw_data/primary/warren_buffett_letters/1995.pdf) | 5 | 1996-03-01 | incomplete_copy | 已目检第 5 页，正文在 Nebraska Furnitur 处截断。GEICO 章节中个人账户与伯克希尔的不同交易请查官方网页。 | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1996](../raw_data/primary/warren_buffett_letters/1996.pdf) | 10 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1997](../raw_data/primary/warren_buffett_letters/1997.pdf) | 20 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1998](../raw_data/primary/warren_buffett_letters/1998.pdf) | 17 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [1999](../raw_data/primary/warren_buffett_letters/1999.pdf) | 17 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2000](../raw_data/primary/warren_buffett_letters/2000.pdf) | 20 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2001](../raw_data/primary/warren_buffett_letters/2001.pdf) | 18 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2002](../raw_data/primary/warren_buffett_letters/2002.pdf) | 22 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2003](../raw_data/primary/warren_buffett_letters/2003.pdf) | 22 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2004](../raw_data/primary/warren_buffett_letters/2004.pdf) | 25 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2005](../raw_data/primary/warren_buffett_letters/2005.pdf) | 22 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2006](../raw_data/primary/warren_buffett_letters/2006.pdf) | 23 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：fenwii 英文档案转载副本，待与原始发布核对；公开时间待核 |
| [2007](../raw_data/primary/warren_buffett_letters/2007.pdf) | 21 | 2008-02 | identity_checked | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2008](../raw_data/primary/warren_buffett_letters/2008.pdf) | 22 | 2009-02-27 | identity_checked | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2009](../raw_data/primary/warren_buffett_letters/2009.pdf) | 19 | 2010-02-26 | identity_checked | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2010](../raw_data/primary/warren_buffett_letters/2010.pdf) | 27 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2011](../raw_data/primary/warren_buffett_letters/2011.pdf) | 21 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2012](../raw_data/primary/warren_buffett_letters/2012.pdf) | 23 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2013](../raw_data/primary/warren_buffett_letters/2013.pdf) | 23 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2014](../raw_data/primary/warren_buffett_letters/2014.pdf) | 42 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2015](../raw_data/primary/warren_buffett_letters/2015.pdf) | 30 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2016](../raw_data/primary/warren_buffett_letters/2016.pdf) | 28 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2017](../raw_data/primary/warren_buffett_letters/2017.pdf) | 16 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2018](../raw_data/primary/warren_buffett_letters/2018.pdf) | 14 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2019](../raw_data/primary/warren_buffett_letters/2019.pdf) | 13 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2020](../raw_data/primary/warren_buffett_letters/2020.pdf) | 14 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2021](../raw_data/primary/warren_buffett_letters/2021.pdf) | 11 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2022](../raw_data/primary/warren_buffett_letters/2022.pdf) | 10 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2023](../raw_data/primary/warren_buffett_letters/2023.pdf) | 16 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |
| [2024](../raw_data/primary/warren_buffett_letters/2024.pdf) | 15 | 待核 | needs_identity_review | unchecked | lab/organize_primary_pdfs.py：优先取 Berkshire 官方 PDF；当前副本尚需逐份比对；公开时间待核 |

## 16 个旧事件的证据缺口

旧事件文案均按待复核处理。链接或旧引用数量不能替代对关键主张的核验。

| 年份 / 旧选题 | 原引用 ID | 主要缺口 | 处理 |
| --- | --- | --- | --- |
| 1957 / 合伙企业第一份成绩单 | buffett_partnership_letters_ivey | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1962 / 合伙企业合并成 Buffett Partnership Ltd. | buffett_partnership_letters_ivey,britannica_buffett | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1965 / 控制 Berkshire Hathaway | berkshire_2024_annual_report,britannica_buffett,britannica_berkshire | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1967 / 进入保险，建立浮存金引擎 | berkshire_2024_annual_report,britannica_berkshire | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1973 / 买入 Washington Post，遭遇熊市 | britannica_buffett | 买入时点、同期公司资料、估值依据、后续冲击的先后顺序 | 列入首发研究 |
| 1976 / GEICO 转折点 | britannica_buffett,britannica_berkshire | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1985 / 纺织业务关停 | britannica_buffett,britannica_berkshire | 原始信件、先前继续经营的承诺、退出时间、行业与员工视角 | 列入首发研究 |
| 1988 / 开始买入 Coca-Cola | britannica_berkshire,tang_tangshufang_context | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1996 / 全资收购 GEICO | britannica_berkshire | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 1999 / 科技泡沫中跑输 | berkshire_2024_annual_report | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 2008 / 金融危机中的资本提供者 | berkshire_2024_annual_report | 交易条款、决策时点、资金约束、后续现金流；年度股价不能作单笔收益 | 由 Goldman Sachs 独立案例替代 |
| 2009 / 宣布收购 BNSF | britannica_berkshire | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 2016 / Apple 成为公开股权核心仓位 | britannica_berkshire | 最初交易主体、逐阶段仓位、当时信息及后来解释 | 保留待研究 |
| 2020 / 疫情冲击与保守资产负债表 | berkshire_2024_annual_report | 实际行动与原文定位、同期独立材料、可得信息截点、替代方案 | 保留待研究 |
| 2023 / Charlie Munger 去世 | warren_buffett_letters,britannica_berkshire | 人物影响的具体证据；不能构造虚假的买卖选项 | 改为背景选题 |
| 2024 / 60 年成绩单：5,502,284% | berkshire_2024_annual_report,warren_buffett_letters | 收益口径、统计区间和股息；业绩表不等于决策 | 改为数据导读 |

## 复核记录

- `content/letter-reviews.json` 保存人工核读结论；库存脚本不会自动将资料标为已审核。
- 全部哈希、页数、文件尺寸与任务见 `raw_data/processed/letter_inventory.json`。
- 旧事件只是选题池，不作为首版已完成案例展示。
