# 07  |  The missing 710 feet

A cable schedule can agree perfectly with its calculation workbook because both copied the same incomplete number. To break that dependence, I compared the schedule with route measurements from the plan and a separate riser drawing.

### Start with one circuit

The schedule gave B-01 a length of 165 ft. That was its plan distance. The riser annotation added 12 ft, taking the geometric minimum to 177 ft. I joined by a unique route identifier, rejecting duplicate or missing matches. A row-number join would silently mispair a sorted schedule.

| Check on the same 32 rows | Result |
|---|---:|
| Scheduled length | 4,931 ft |
| Measured plan plus rise | 5,641 ft |
| Added vertical runs | 710 ft |
| Smallest and largest individual rise | 8 and 52 ft |
| Rows below the geometric minimum | 32 |

The shortfall was 14.4% of the scheduled total. That does **not** imply a 14.4% cost increase. Length is one input to a separate material and installation model.

### A controlled repair

I applied a lower bound to an in-memory copy of the schedule, keeping other values fixed. The checker uses a 0.01 ft tolerance and reports a warning if scheduled length falls below the measured route. It permits additional length because a design may specify slack or terminations. One aggregate length warning disappeared. Seven column warnings remained, including the missing conductor size. A blank option column can be intentional and needs a reviewer.

### A fresh development run

The [experimental harness](https://github.com/vinsymoyya/evidence-loop-ple/commit/44d6a1015bb635b72ba6dacdd911b6797de71349) generated a new five-file package. I checked its schedule against the same independent route measurements. All 32 identifiers matched exactly once and **32 of 32** lengths agreed to within 0.01 ft. The sum was 5,641 ft. This time the quantities were in the actual generated file.

The local task grade was still **zero** using a substitute judge. Both protection option fields, voltage drop, conductor size, conduit size and both cost fields were empty throughout the schedule. The constraints workbook contained headings only. The 25-byte DXF contained no drawing entities. Correct lengths alone leave the conductor choice, its governing checks and cost unsupported. The next [delivery check](08-workbooks.md) grew out of that drawing failure.

[ExceLint](https://arxiv.org/abs/1901.11100) uses structure to identify anomalous spreadsheet formulas. I borrowed the idea of looking for a systematic break in a repeated region and supplied an external physical bound. This study does not run ExceLint.

[Reconciliation](budget.py) · [Actual warning logic](../handoff.py) · [All studies](README.md)
