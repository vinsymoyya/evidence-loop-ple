# When an agent sees the filename and still delivers the wrong answer

**Vinsy Moyya** · Model evaluation · December 2026

I compared two language models on the 29 public instructions in Physical-Engineering’s Last Exam. The task here is to identify the required file and a project-tracking action. It measures instruction reading before any engineering calculations begin.

The best reading policy changed with the budget. At 300 characters per brief, the indexed excerpt showed only three of 27 explicit filenames. Splitting the allowance between the beginning and end showed eight. At 900 characters the index showed all 27, compared with 23 for the split and 16 for the opening text.

![Filename visibility at eleven character budgets](context.png)

## What changed?

I kept the 27 instructions and target names fixed. Two additional briefs specified a directory and were excluded from this literal filename count. I swept eleven limits from 300 to 6,000 characters. The index reserves opening and closing context and tries to fit windows around likely output paths and application actions. Very small budgets leave too little space for those windows. At larger budgets the opening-only policy eventually catches up.

This experiment was motivated by [Lost in the Middle](https://arxiv.org/abs/2307.03172). Its outcome is a substring match. It measures whether evidence survives selection, without relying on a model’s ability to interpret that evidence.

## Did the model use it?

An earlier paired study included all 29 instructions, including the two without a required filename. One reply per condition had to name the primary file or indicate its absence **and** classify whether a project-tracking change was required. Both fields had to match.

| Model | Opening, exact | Indexed, exact | Total tokens, opening → indexed | Gains / losses |
|---|---:|---:|---:|---:|
| GPT-OSS 120B | 16/29 | 27/29 | 13,242 → 13,579 | 12 / 1 |
| Qwen 3.8 27B | 5/29 | 16/29 | 10,028 → 9,934 | 11 / 0 |

Both gained eleven correct answers. GPT-OSS spent 337 more tokens. Qwen spent 94 fewer. Visible filenames reached a ceiling at 900 characters on this set. Correct interpretation still had room to improve. There is no equivalent evidence of a plateau for complete engineering tasks.

## Where did the two models disagree?

The two gains of eleven hide a different pattern. Ten briefs improved for both models. Two improved for GPT-OSS alone and one for Qwen alone. The remaining sixteen had no gain for either model, including one GPT-OSS regression.

Delivery format mattered. All twelve ZIP filenames were present in the indexed excerpts. GPT-OSS went from 12/12 to 11/12 on the combined answer. Qwen stayed at 0/12. On the other seventeen briefs the corresponding changes were 4 to 16 and 5 to 16. This split is exploratory. Format, task complexity and wording vary together.

## What can a deterministic check recover?

I tested a rule after the paired experiment. Parse the full brief with the submitted [destination reader](../delivery.py). When it returns exactly one file path, substitute that basename and leave the model’s tracker decision alone. Otherwise keep the response. The rule can use the full instructions even though the model saw only 900 characters. It adds no model calls.

There were 23 eligible briefs and all 23 parsed names agreed with the review labels. Four briefs had multiple candidates and two specified a directory. I replayed the rule against the saved error categories. An incorrect tracker decision stays incorrect. A file-only error becomes correct only on an eligible brief. I checked the excerpt hashes and usage totals for all 116 requests.

| Model | Opening | Opening with rule | Indexed | Indexed with rule |
|---|---:|---:|---:|---:|
| GPT-OSS 120B | 16 | 22 | 27 | 27 |
| Qwen 3.8 27B | 5 | 13 | 16 | 20 |

With indexing, all four additional recoveries belonged to Qwen. For GPT-OSS the remaining file error occurred on an ambiguous brief. The other error concerned the tracker. More filename processing alone could fix at most one of the two. The rule was evaluated on development data and could replace a correct answer with a wrong parse on an unfamiliar brief.

The [paired counts](comparison.json) contain grouped categories and token totals. Run [comparison.py](comparison.py) to reproduce the arithmetic. The raw briefs, targets and model responses are excluded. This replay did not generate new engineering files or grades.

## An operational choice

Use both ends when the excerpt budget is extremely tight. At 900 characters, preserve the explicit delivery clauses and reserve further effort for drawings and calculation inputs. This is a recommendation from development data. Its threshold needs testing on unfamiliar briefs.

## Sources and reproduction

[Budget sweep](budget.py) · [Aggregate results](results.json)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
