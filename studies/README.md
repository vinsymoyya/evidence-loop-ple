# Evidence Loop | Ten engineering studies

**Vinsy Moyya** · Physical-Engineering’s Last Exam · December 2026

A cable path in my [submitted drawing](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df) stopped 82.81 m short of a building that the graph said it served. I held all seven buildings fixed and tested a change to the way the drawing connects them. The four missing contacts closed for 15.01 m of extra path. That result is conditional on the geometry in the export. It leaves site restrictions and electrical design open.

![Cable routing on a fixed layout](route.png)

## Read the studies

| Study | Evidence | Question |
|---|---|---|
| [01 · Connectivity](01-connectivity.md) | Export and reconstructed geometry | Does the drawn cable reach the named buildings? |
| [02 · Placement](02-placement.md) | IFC round trip | Can a second reader recover each floor elevation? |
| [03 · Clearance](03-clearance.md) | 100 gated plans at four widths | Does a centreline leave room for the actual strip? |
| [04 · Bends](04-bends.md) | 120 paired plans | When is a longer path preferable? |
| [05 · Invariance](05-invariance.md) | 400 related checks | Does changing the coordinate frame change cost? |
| [06 · Drawings](06-drawings.md) | 225 analytical fixtures | Can the reader recover a curved leg and a rise in different units? |
| [07 · Quantities](07-quantities.md) | 32 matched circuits | Where did the schedule lose 710 ft? |
| [08 · Workbooks](08-workbooks.md) | 13 worksheets and eight retry decisions | When should a second attempt replace the first? |
| [09 · Balance](09-balance.md) | 100 synthetic cases and 300 perturbations | How can a reaction vector balance and still be wrong? |
| [10 · Context](10-context.md) | 27 explicit filenames and 29 paired briefs | When does more context stop helping? |

## What changed in the software?

The [experimental harness](https://github.com/vinsymoyya/evidence-loop-ple/commit/44d6a1015bb635b72ba6dacdd911b6797de71349) includes the routing, placement, arc reading, schedule diagnostics and separate retry directories. It reroutes recognized cable groups together when the project reader recovers a parcel, the model supplies positive widths and the references resolve. The bend penalty is a study parameter. The structural example is a separate review exercise. The evaluation harness never imports these study scripts.

The [PLE paper](https://arxiv.org/abs/2610.30537) motivates evaluating delivered files across different formats. I use narrow measurements to explain file-level failure. None of the contact counts, synthetic success rates or brief-reading comparisons is an official score. These are research examples for review, with no engineering sign-off.

## Reproduce the measurements

Use Python 3.13. Run these commands from the research branch root. The archived input for the first five studies and the workbook audit is the publicly submitted export. The experiments only read it. Use a fresh, empty directory for the archive extraction.

~~~bash
python -m pip install ifcopenshell==0.8.5 shapely==2.2.0 matplotlib
git archive -o baseline.tar bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df artifacts
mkdir baseline
tar -xf baseline.tar -C baseline
python studies/checks.py
python studies/bench.py baseline/artifacts
python studies/balance.py
python studies/plots.py baseline/artifacts
~~~

The [measurements](results.json) are grouped by experiment. The sweep uses seeds 312 and 517, the structural cases use 723. Figures use the saved budget totals and the read-only IFC. [Additional measurements](budget.py) require the local development review folder with the authorized briefs, output labels, measured route table and pinned ZIP. Its functions accept text and label pairs or a schedule archive and matched measurements. The underlying project records are excluded. The two-model comparison comes from the earlier paired run. Only aggregate counts and token totals are supplied for that comparison.

Read the [Kaggle entry](https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1796976329656) for the selected commit and the [organizer’s guide](https://ple-bench.com/competition/guide) for grading. Software is under Apache 2.0. The original text and figures are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
