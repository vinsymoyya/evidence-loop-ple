# Evidence Loop

**Vinsy Moyya** · Physical-Engineering’s Last Exam · December 2026

bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df

[Source and evaluator exports](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df) · Main Track · GPT-OSS 120B

## The graph says connected. The cable stops 82.81 metres short.

In my submitted site model, a power line serves two data halls. Follow the network graph and both are connected. Follow the line on the drawing and it reaches neither. The shortest distance from that line to the second hall is **82.81 metres**.

I held all seven buildings fixed and changed only how I drew the cable routes. Four missing contacts closed for 15.01 m of extra path. Then I tried the improved harness on a fresh generation. Its grade fell from 0.147 to zero. The discrepancy taught me to ask two different questions. Can a repair work on a given design? Will the next model response supply the information that makes the repair possible?

Evidence Loop earned an estimated **0.02105 across 29 development slots** with local judges. Three tasks earned partial credit. The biggest contributor was a memo in which I found a unit error. Those failures make it possible to trace exactly where useful evidence stopped influencing the deliverable.

## From project folder to finished file

Figure 1 shows the submitted harness. It ranks files by references in the instructions and their role in the project, discounts superseded material and reads excerpts, spreadsheet cells and drawing annotations. A separate reader identifies the requested output. A spreadsheet named in the brief might be a source, a final deliverable or one file inside a larger ZIP.

For a building model, GPT-OSS 120B proposes dimensions, locations, construction phases and connections as structured data. If the endpoint rejects the strict schema, I include it in the prompt. Python places the largest footprints first. It checks the site boundary, then overlap, then displacement from the proposed location. It moves identifiable cable ends with a building and writes the model in IFC, a building information exchange format.

For a package, the model writes a Python generator. The harness can send an execution error back for one repair, then packages the files produced. For a memo it writes a document. Less structured requests use a tool loop. Inspection checks what reached the destination. The independent measurements below happened after delivery.

![Figure 1. Architecture of the submitted engineering harness](01-method.png)

## How I would review the campus

The brief calls for two construction phases on land divided by wetlands. Each phase must function independently. Here is how I would compare the agent’s work with the checks I would expect in a licensed engineer’s review. This is my reconstruction of that workflow, without professional sign-off.

| Decision | What the agent delivered | What the reviewer still needs |
|---|---|---|
| Place the buildings | Seven rectangular solids, seven storeys, no positive-area building overlaps | Check area and allowable use in each phase against the controlling approval and exclusions. |
| Supply power | A shared line and named destinations | Trace each phase from an available source to an actual equipment termination. Verify the entire corridor fits. |
| Compare cost | One short line | Compare alternatives only after service is established. Price cable length and shared excavation separately. |

The IFC schema validator found no errors. Figure 4 shows why the review cannot end there. I reopened the file with IfcOpenShell, resolved each edge to a polyline and measured the shortest distance from **any point** on that line to each named footprint. A crossing within 1 mm counts. That deliberately generous test can accept a route that never reaches a terminal.

Four edges shared the same line. The source passed four times. The destinations missed by 1.11, 82.81, 11.28 and 64.61 m.

![Figure 4. Site boundaries, hall locations and the missed connection](04-site.png)

## What changed when the buildings stayed still?

For Figure 5, I searched between candidate side midpoints, expanding unrelated buildings by half the declared cable width. I preserved the seven footprints and the four source–destination pairs, serialized the result in memory and read it back independently. The [controlled reconstruction](https://github.com/vinsymoyya/evidence-loop-ple/blob/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies/01-connectivity.md) raised contact from **4/8 to 8/8**. Length increased from 274.88 to 289.89 m, counting the original shared line once.

The exported model lacked the authoritative parcel exclusions, so this test cannot establish a permitted route. It also replaces one shared line with four branches. Actual terminals, bend radii, access and shared-trunk requirements remain open. I assigned no engineering grade to the reconstruction.

![Figure 5. One original trunk and four reconstructed connections](../studies/route.png)

I also disabled the polygon check while holding each starting layout fixed. For each of 20 seeds I placed six rectangles on a square site, then repeated the same starts with a corner removed. An independent overlap and containment check passed 20/20 square layouts under both methods. On the L-shaped site, testing the bounding rectangle alone passed 2/20. Checking the actual boundary passed 20/20. The real campus is rectangular. That improvement cannot explain its grade.

I tested width separately on 100 artificial sites where the narrowest opening gives a known answer. All 100 admitted a line. Widening the chosen lines to 3 m caused 100 collisions. Searching with width included recovered all nine feasible plans. A reject-only checker would have lost every recoverable case.

The [fresh site model](https://github.com/vinsymoyya/evidence-loop-ple/blob/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies/03-clearance.md) exposed a different failure. All 14 building and storey frames were present, but two cable records lacked a positive width. The router declined to assume one. Zero of eight measurable contacts passed. Changing the generated input changed the outcome. I now report the centreline gap even when the width is unknown.

## Three ways a convincing file can fail

**A unit changed.** My [fire-test memo](https://github.com/vinsymoyya/evidence-loop-ple/blob/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df/artifacts/fire-test-validation-memo/files/app/files/output/review.docx) earned 0.4375 locally. Section 3 reports a test time of 118 minutes. Section 4 calls 118 °C a temperature limit without establishing that value independently. A reviewer needs the source for the temperature criterion, the time history and the first crossing. The memo’s refusal to claim validation was appropriate. Its stated basis still needs correction.

**A measurement disappeared.** The drawing reader joined 32 plan routes to vertical runs. The submitted schedule used only horizontal distance on all 32 circuits. For B-01 the plan showed 165 ft and the rise added 12 ft. Across the schedule the omission was [710 ft](https://github.com/vinsymoyya/evidence-loop-ple/blob/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies/07-quantities.md). A fresh run recovered 32/32 lengths and the full 5,641 ft. Its drawing had no entities, and seven design and cost columns were blank. Both versions earned zero.

**A table looked complete.** All 63 wind panel lengths agreed with end station minus start station. Yet seven of ten schedule tabs contained only headings. In a new package all nine schedule tabs were empty below the headings. Both earned zero. I added a [retry check](https://github.com/vinsymoyya/evidence-loop-ple/blob/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies/08-workbooks.md) that rejected a test repair which removed two warnings by fixing a table while silently emptying a drawing. I tested that change separately.

## The same gain hid different model failures

Across all 29 briefs I isolated one decision before generation. Name the primary deliverable or indicate that none is named, and identify whether the worker must change a case or work package. Both fields must match. I compared the first 900 characters with up to 900 characters selected around output paths and application actions. I shuffled 116 requests with seed 20261220, used temperature zero and allowed 256 completion tokens.

| Model | Opening exact | Indexed exact | Gains / losses | Worker tokens | Indexed plus filename rule |
|---|---:|---:|---:|---:|---:|
| GPT-OSS 120B | 16/29 | 27/29 | 12 / 1 | 13,242 → 13,579 | 27/29 |
| Qwen 3.8 27B | 5/29 | 16/29 | 11 / 0 | 10,028 → 9,934 | 20/29 |

Ten gains were shared. Two were unique to GPT-OSS and one to Qwen. Indexing exposed every required ZIP filename, yet GPT-OSS answered 11/12 of those briefs correctly and Qwen 0/12. On the other 17, both reached 16/17.

I replayed a rule on the [saved answer categories](https://github.com/vinsymoyya/evidence-loop-ple/blob/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies/10-context.md). When the full brief yielded exactly one file path, substitute its basename and preserve the model’s tracker decision. All 23 eligible names matched the reviewed labels. This recovered four Qwen answers at no additional model cost. GPT-OSS gained none. One remaining error involved multiple paths and the other a tracker action. The rule had access to the full instructions and was tested on development data. These are paired reading results. I have no full 29-task engineering comparison between models.

## What did more compute buy?

Figure 2 plots individual task grades against input plus output tokens. I matched the seven selected runs to the manifest. They used **51,866 worker tokens**. The three most expensive used 30,210 tokens, or 58.2%, and earned zero.

![Figure 2. Local scores, worker cost and credit retained at each observed ceiling](../studies/efficiency.png)

The same campus task also resisted extra spending. Across seven graded generations, including the fresh trial, the only credit came from the 4,281-token run. Six others used between 4,575 and 7,659 tokens apiece and earned zero. The harness changed between runs, so these are observations across revisions.

The [cumulative cost analysis](https://github.com/vinsymoyya/evidence-loop-ple/blob/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies/efficiency.png) keeps completed runs at or below each token ceiling and scores everything else zero. The 29-slot mean reached 0.00596 at 4,982 tokens and 0.02105 at 6,290. It stayed there through 12,170. This describes different tasks after completion. It cannot tell us what would happen if we cut a running agent off at 6,290 tokens.

Figure 6 shows a controlled input sweep. At 300 characters, keeping both ends exposed eight of 27 explicit filenames and indexing exposed three. At 900, indexing reached 27/27 and stayed there. Two directory-only briefs were excluded. More filename context has no remaining upside on this measure. Correct interpretation and engineering completion still do.

![Figure 6. Availability of 27 explicit filenames under eleven context budgets](../studies/context.png)

## What reproduced and what remains open?

Figure 3 accounts for all 29 slots at the selected commit. Three earned partial credit, two delivered files graded zero, two had empty results and 22 were missing. The local estimate is (0.147 site + 0.025974 landscape + 0.4375 fire) / 29. The fire memo supplies 71.7% of observed credit. Removing it lowers the estimate to 0.00596. As a scale check, one additional task at the site grade would add 0.00507 to the mean.

Before adding the memo, I replayed the four nonempty exports in fresh task environments. All four grades matched. I used GPT-OSS 120B through Groq as worker, GPT-OSS 20B for local judge requests on landscape and cable, and Gemma 4 E2B for the fire memo after the original judge hit a request limit. The memo has no independent replay. Across experimental revisions 17 tasks received local grades and twelve remain ungraded. I kept exports from different revisions separate.

![Figure 3. Failure breakdown for all 29 development slots](03-coverage.png)

Use the [official kit](https://ple-bench.com/competition/guide) with the commit above. Run `python -m kit artifacts ../evidence-loop-ple` to check the manifest and `python eval/run.py --artifacts ../evidence-loop-ple` to regrade. The [ten independent writeups](https://github.com/vinsymoyya/evidence-loop-ple/tree/ccd28eb0c0bde47943b65fc1fca88caf8a671d07/studies) include the experiments and their limits. The selected model is `google-cloud/gpt-oss-120b`.


[Development data and methods](../studies/README.md) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
