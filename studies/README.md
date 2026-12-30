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

## What survived a fresh run?

I used the organizer’s development runner on three deliberately selected tasks with the experimental harness above. The worker was GPT-OSS 120B. Judge requests used GPT-OSS 20B locally. Each task ran once. All three exports passed the runner’s file-presence check.

| Development task | Local grade | What I could verify in the new export |
|---|---:|---|
| [Site model](01-connectivity.md) | 0.000 | 14 explicit placement frames, zero of eight measured contacts, two cable widths missing |
| [Cable sizing](07-quantities.md) | 0.000 | All 32 lengths agree, seven columns blank, no drawing entities |
| [Wind diaphragm](08-workbooks.md) | 0.000 | Five files, zero data rows across nine lateral schedule tabs |

The submitted revision had 0.147, 0 and 0 on these tasks locally. I kept that revision selected. This comparison uses independent generations on three tasks. It cannot estimate a score change across all 29. The later code adds segment-distance checks and protects populated sheets and drawings during a retry. I tested those additions separately with regression tests and by replaying the files. No new full-task grades are attributed to them.

## Where did the token budget go?

![Observed scores and the cumulative credit retained under a worker token ceiling](efficiency.png)

I matched the seven selected trials by task and run ID to the [submitted manifest](https://github.com/vinsymoyya/evidence-loop-ple/blob/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df/artifacts/manifest.json). They used 51,866 worker tokens. The three trials above 6,290 tokens used 30,210 of them and earned zero. The cumulative curve includes completed runs up to each ceiling and assigns zero to the rest. It describes the observed mix of tasks. Stopping a live generation early could give a different result.

The largest local grade supplies 71.7% of total credit. Removing it in a sensitivity calculation lowers the 29-slot mean from 0.02105 to 0.00596. The [two-model study](10-context.md) separately tests which delivery errors a deterministic file reader could recover without another model request.

## Reproduce the measurements

Use Python 3.13. Run these commands from the research branch root. The archived input for the first two studies and the workbook audit is the publicly submitted export. The experiments only read it. Use a fresh, empty directory for the archive extraction.

~~~bash
python -m pip install ifcopenshell==0.8.5 shapely==2.2.0 matplotlib
git archive -o baseline.tar bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df artifacts
mkdir baseline
tar -xf baseline.tar -C baseline
python studies/checks.py
python studies/bench.py baseline/artifacts
python studies/balance.py
python studies/comparison.py
python studies/efficiency.py
python studies/plots.py baseline/artifacts
~~~

The [measurements](results.json) are grouped by experiment. The sweep uses seeds 312 and 517, the structural cases use 723. Figures use the saved budget totals and the read-only IFC. [Additional measurements](budget.py) require the local development review folder with the authorized briefs, output labels, measured route table and pinned ZIP. Its functions accept text and label pairs or a schedule archive and matched measurements. The underlying project records are excluded. The two-model comparison comes from the earlier paired run. Only aggregate counts and token totals are supplied for that comparison.

Read the [Kaggle entry](https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1796976329656) for the selected commit and the [organizer’s guide](https://ple-bench.com/competition/guide) for grading. Software is under Apache 2.0. The original text and figures are available under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
