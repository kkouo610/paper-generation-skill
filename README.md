# 论文生成 Skill

一个用于 AI 辅助论文写作的 skill：按用户要求生成高质量论文，论点有据、数据不编造、参考文献逐条真实可验证。

## 核心规则

- 文献以知网能检索到的中文文献为主，有需要再补充英文文献
- 先检索后写作，每个关键论点和数据都要有可查来源
- 绝不编造参考文献、作者、期刊、年份、DOI 和实验数据
- 交付前用 `scripts/verify_refs.py` 把每篇文献拿去 Crossref、OpenAlex、Semantic Scholar 逐条核对，全部通过才交付
- 在保证质量的前提下减少 AI 写作特征：句式长短交错、少用模板连接词、多写具体细节

## 文件

- `SKILL.md`：skill 指令全文
- `skill.yaml`：skill 元数据
- `scripts/verify_refs.py`：参考文献验证脚本

## 验证脚本用法

把参考文献写成 JSON 清单（每项含 title，可选 doi、year），然后运行：

```bash
python3 scripts/verify_refs.py refs.json
```

输出每篇的 MATCH / MISMATCH / NOT_FOUND 及数据库中的记录。出现非 MATCH 必须修正或更换文献。
