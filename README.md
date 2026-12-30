# Evidence Loop

## Research branch

[Read the illustrated engineering report](report/README.md) for the file-level failure analysis, the two-model comparison and the cost of the seven selected development trials.

[Ten engineering studies, measurements and reproducible tests](studies/README.md) accompany the [Kaggle writeup](https://www.kaggle.com/competitions/physical-engineerings-last-exam/writeups/new-writeup-1796976329656). This branch contains an experimental harness. The [submitted source and original evaluator exports](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df) remain together at the selected revision.

The source below can be evaluated from a fresh checkout. Never copy exports from another revision into a candidate entry.

## Harness

Engineering agent for Physical-Engineering's Last Exam. A bounded project reader ranks project
files and extracts text, workbook rows, structured data and drawing annotations on the task side.
For explicit output formats it requests a design, document body or generator from GPT-OSS 120B,
then serializes, inspects and reports the result. Short or interactive instructions use the
tool loop. No test cases, project answers or credentials are bundled.

Use the official competition kit with a configured proxy and run python -m kit check, then
python eval/run.py against this repository. Use python -m kit artifacts after committing the
evaluator exports. The local judge may differ from the competition judge.

Limits include incomplete drawing and application coverage, bounded retrieval and heuristic
format checks. All engineering outputs require independent review.

The OCR language file comes from the Tesseract tessdata_fast project under Apache 2.0. The installer verifies its digest. The drawing reader treats extracted positions as tentative. The IFC writer checks rectangular overlap, using a conservative envelope for exclusions. This is a screening step, not engineering certification.

For a simple parcel polygon the placement search tests whether a footprint crosses the boundary. For electrical drawings the reader joins uniquely labeled straight plan routes and riser annotations in feet. The research branch measures planar polyline arcs and normalizes explicit units and does not infer slack or installation allowances from geometry.
