# 10  |  At 300 characters the index loses

The best reading policy changed with the budget. At 300 characters per brief, the indexed excerpt showed only three of 27 explicit filenames. Splitting the allowance between the beginning and end showed eight. At 900 characters the index showed all 27, compared with 23 for the split and 16 for the opening text.

![Filename visibility at eleven character budgets](context.png)

### What changed?

I kept the 27 instructions and target names fixed. Two additional briefs specified a directory and were excluded from this literal filename count. I swept eleven limits from 300 to 6,000 characters. The index reserves opening and closing context and tries to fit windows around likely output paths and application actions. Very small budgets leave too little space for those windows. At larger budgets the opening-only policy eventually catches up.

This experiment was motivated by [Lost in the Middle](https://arxiv.org/abs/2307.03172). Its outcome is a substring match. It measures whether evidence survives selection, without relying on a model’s ability to interpret that evidence.

### Did the model use it?

An earlier paired study included all 29 instructions, including the two without a required filename. One reply per condition had to name the primary file or indicate its absence **and** classify whether a project-tracking change was required. Both fields had to match.

| Model | Opening, exact | Indexed, exact | Total tokens, opening → indexed | Gains / losses |
|---|---:|---:|---:|---:|
| GPT-OSS 120B | 16/29 | 27/29 | 13,242 → 13,579 | 12 / 1 |
| Qwen 3.8 27B | 5/29 | 16/29 | 10,028 → 9,934 | 11 / 0 |

Both gained eleven correct answers. GPT-OSS spent 337 more tokens. Qwen spent 94 fewer. Visible filenames reached a ceiling at 900 characters on this set. Correct interpretation still had room to improve. There is no equivalent evidence of a plateau for complete engineering tasks.

### An operational choice

Use both ends when the excerpt budget is extremely tight. At 900 characters, preserve the explicit delivery clauses and reserve further effort for drawings and calculation inputs. This is a recommendation from development data. Its threshold needs testing on unfamiliar briefs.

[Budget sweep](budget.py) · [Aggregate results](results.json) · [All studies](README.md)
