# 达摩达兰.skill

用 Aswath Damodaran（纽约大学 Stern 商学院）的估值框架做内在价值与相对价值分析的
Agent Skill：故事转数字、DCF、资本成本、增长与再投资、终值、倍数校验、情景与反推。

## 结构

- `SKILL.md` — 主技能：铁律、工作流、特殊情形、常见错误
- `references/formulas.md` — 公式与口径配对
- `references/cases.md` — 按公司类型的案例打法（原创归纳）
- `references/checklist.md` — 交付前自检
- `templates/valuation-report.md` — 估值报告模板
- `scripts/dcf.py` — FCFF DCF 机械计算器（敏感性 + 隐含终值增速反推）
- `tests/test_dcf.py` — 计算器测试

## 快速试算

```bash
python3 scripts/dcf.py --revenue0 1000 --growth 0.20,0.18,0.15,0.12,0.10 \
  --ebit-margin 0.15,0.16,0.17,0.18,0.18 --tax 0.25 \
  --sales-to-capital 2.0 --wacc 0.09 --terminal-g 0.03 \
  --terminal-roic 0.12 --cash 200 --debt 300 --shares 100
```

计算器只算算术；假设必须来自 `SKILL.md` 的叙事与假设表。

## 来源与声明

方法蒸馏自 Damodaran 的公开教学与著作主题，包括《投资估价》（Investment Valuation）、
《达摩达兰论估值》（Damodaran on Valuation）、《估值：难点、解决方案及相关案例》
（The Dark Side of Valuation）、《The Little Book of Valuation》、
《Narrative and Numbers》等，以及 Damodaran Online 的公开课程与数据集
（https://www.damodaran.com）。

本仓库为原创整理与代码，不包含上述书籍的原文、案例原文或专有数据，
与 Aswath Damodaran 本人及纽约大学无隶属或背书关系。
估值输出为假设下的分析推演，不构成投资建议。

## 许可

原创文本与代码以 MIT 许可发布，见 `LICENSE`。
