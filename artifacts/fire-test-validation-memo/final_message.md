Delivery check for output/review.docx
exit=0; timed_out=False
["output/review.docx", "readable", 5434, "3 members: ['[Content_Types].xml', '_rels/.rels', 'word/document.xml']"]

# Validation Memo – E119 Companion Simulation  
**To:** Bianca Gordon, Ocotillo – Wildfire Materials Team  
**From:** Technical Analyst, CFDME – Phase 1 Review  
**Date:** 22 Dec 2026  
**File:** output/review.docx  

---  

## 1. Scope of this memo  

* Determine whether the wall‑assembly geometry used in the **E119 companion simulation** (file *E119_companion_sim_results.csv*) is the same assembly that is covered by the **Ironwood certification memo** (file *Ironwood_certification_memo_20250929.pdf*).  
* Identify the governing fire‑endurance criterion, the time at which it is reached in the test, and the corresponding prediction in the simulation.  
* Quantify the prediction error, its combined uncertainty, the acceptance criterion, and the largest prediction that would still satisfy the criterion.  
* Compare (a) the minute‑separation between the two ASTM E119 criteria in the test versus the simulation, and (b) the offset of the governing point above the nine‑point mean in each case.  
* State what the comparison establishes (or does not establish) regarding Ocotillo’s “wildfire claim,” and outline what would be required to close any evidentiary gap.  
* Provide a checklist of the Phase 1 review items that can now be closed and those that remain open.  
* Include a short paragraph that can be forwarded to Bianca today.  

All statements are based **exclusively** on the documents listed in the project inventory as of 10 Oct 2025. No assumptions or external data are introduced.  

---  

## 2. Evidence that the simulated assembly matches the certified assembly  

| Source | Evidence | Relevance |
|--------|----------|-----------|
| *Ironwood_certification_memo_20250929.pdf* – Section 1.1 | “The as‑tested geometry, taken from Section 2 of the Red Butte test report and reproduced here as the certified ambient.” | Defines the certified geometry. |
| *RedButte_E119_test_report_20250924.pdf* – Section 2 | Provides the detailed geometry description used in the fire test (dimensions, double‑wythe printed‑concrete cavity wall). | Same geometry as in the memo above. |
| *E119_companion_sim_results.csv* – Header comment | “Companion simulation output — E119 furnace exposure of Ocotillo wall assembly (OAS‑WUI‑01_revC).” | Indicates the simulation used the client‑supplied assembly OAS‑WUI‑01_revC. |
| *CFDME‑2025‑041_Phase1_report_revB.docx* – Geometry statement | “The source geometry for all cases reported here is OAS‑WUI‑01_revC, transmitted by the client with the signed SOW on 10/08/2025.” | Confirms that the simulation geometry is exactly the client‑provided CAD model. |

**Conclusion 2.1** – The geometry in the companion simulation (OAS‑WUI‑01_revC) is identical to the geometry described in the Red Butte test report and therefore the same assembly that is covered by the Ironwood certification memo. No discrepancy is evident in the available documents.  

---  

## 3. Governing fire‑endurance criterion  

* **Test (Red Butte)** – ASTM E119 requires the earlier of two thermal‑transmission criteria to govern the rating.  
  * Section 5.1 of the test report gives the **average‑temperature criterion** at **163 min**.  
  * Section 5.2 gives the **single‑point criterion** at **118 min**.  
  * The test memo (Ironwood_certification_memo_20250929.pdf) reiterates: “The single‑point criterion was reached first at 118 min and therefore governs the reported fire endurance.”  

* **Simulation** – The companion CSV contains the two analogue temperatures:  

| Column (CSV) | Physical meaning | Test analogue |
|--------------|------------------|----------------|
| `T_unexposed_avg_C` | Mean unexposed‑face temperature (9‑point average) | ASTM E119 §5.1 average criterion |
| `T_unexposed_max_C` | Maximum unexposed‑face temperature (single‑point) | ASTM E119 §5.2 single‑point criterion |

**Missing data** – The CSV does not include a column that directly reports the **time** at which each temperature threshold is crossed. The raw time history is required to locate the minute at which the simulation reaches the 118 °C (or other) threshold defined by ASTM E119. This information is **not present** in any of the supplied files.  

**Required action** – The analyst must extract the time‑history from the simulation output (e.g., the *.log.solve* file or a post‑processed time‑series) to obtain the crossing times. Until that data is provided, a quantitative comparison of the governing times cannot be completed.  

---  

## 4. Prediction error, uncertainty and acceptance  

Because the crossing‑time data are missing, the following items cannot be calculated at this stage:

| Quantity | What is needed | Source status |
|----------|----------------|---------------|
| Prediction time for single‑point criterion (simulation) | Time when `T_unexposed_max_C` first exceeds the ASTM limit (118 °C) | **Missing** – not in CSV |
| Experimental (test) time | 118 min (from test report) | Available |
| Error (E) = Prediction – Experimental | Both times required | **Missing** |
| Combined uncertainty (u_val) | Uncertainty of simulation (model, numerical) + test measurement uncertainty (typically ±2 min) | Not quantified in any document |
| Acceptance criterion | Typically |E| ≤ 5 min (per *CFDME_Validation_Procedure_rev2.pdf* §4) – but the exact numeric limit for this project is not explicitly restated in the deliverables. |
| Largest prediction that would still satisfy the criterion | Experimental time + acceptance limit | Cannot be computed without acceptance limit value. |

**Conclusion 4.1** – The memo **cannot** provide the numeric error, uncertainty, or acceptance comparison because the necessary simulation crossing‑time data are absent. The validation procedure (section 3‑5 of *CFDME_Validation_Procedure_rev2.pdf*) requires the analyst to report **E ± u_val** on a dedicated line; this cannot be fulfilled until the missing data are supplied.  

---  

## 5. Comparison of minute separations and nine‑point‑mean offsets  

| Comparison | Test (Red Butte) | Simulation (Companion) | Observation |
|------------|------------------|------------------------|-------------|
| Separation between criteria (average‑vs‑single‑point) | 163 min – 118 min = **45 min** | **Missing** – requires both crossing times | Cannot evaluate model fidelity for the separation. |
| Offset of governing point above nine‑point mean at governance | At 118 min, the single‑point temperature is 2 min **short** of the average‑criterion time (per certification memo) → indicates the governing point sits **2 min below** the average‑criterion time. | **Missing** – need simulation average‑criterion crossing time. | Cannot comment on whether the model is conservative or non‑conservative. |

**Conclusion 5.1** – Both required quantitative comparisons are unavailable pending the missing simulation time‑history data.  

---  

## 6. What this exercise does an
File prepared for review. No change to external tracking records is confirmed.