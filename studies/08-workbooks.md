# Ten wind schedule tabs, three with data

**Vinsy Moyya** · Structural documentation · December 2026

This audit asks whether a delivery check can distinguish a filled structural calculation package from a set of empty templates. I inspected the original workbook, tested replacement decisions, then reviewed a fresh generation.

The submitted wind package contained all five member files. It earned zero. Looking inside its lateral schedule explained why a file inventory gave so little assurance. Seven of the ten worksheets stopped at the column headings.

## Inspect the cells in their original locations

A spreadsheet row may omit a blank cell entirely from its XML. Reading only the stored values would slide every subsequent value left. The new checker decodes the column letters in each cell reference, preserves interior gaps and handles shared and inline strings. It treats formula text as present but unevaluated.

This approach takes a cue from [SpreadsheetLLM](https://arxiv.org/abs/2407.09025), where spatial structure is important to spreadsheet representation. I kept addresses long enough to check the tables locally and limited the feedback to specific issues.

## What the original files showed

I opened all four workbooks in the submitted wind and cable archives. Across 13 sheets, 11 raised a review flag. Seven had only headings. The reader also found five numeric columns with unexpected text. One example was a second header placed under a numeric force column. A blank units column triggered a separate warning. Warnings can overlap, and a text entry can legitimately explain why a number is unavailable.

One locally consistent sheet was especially useful. For every wall panel with a start, end and length in feet, I compared end minus start with the recorded length, using an absolute tolerance of 0.00001 ft. **63 of 63 rows agreed.** That is a successful arithmetic check on one region. Missing reactions and drift results still prevent a complete structural review.

## Keep a usable first attempt

The earlier package generator could put successive attempts in the same directory. A file left behind could make an incomplete retry look successful. The new generator writes each attempt into its own folder. It inspects the first output, gives the model one chance to respond to concrete warnings and replaces the archive only after the candidate passes a comparison.

The comparison protects the previous filenames, then prefers a clean exit, fewer warnings and finally more files. Eight scripted decisions exercised the rule. Two replacements qualified. They retained the members and either reduced the warnings or added a file at equal warning count. A retry with zero warnings that silently dropped the design basis lost. This preference can still preserve an unnecessary file. A file list extracted from the signed delivery instructions would be a stronger check.

[Self-Debugging](https://arxiv.org/abs/2304.05128) and [CRITIC](https://arxiv.org/abs/2305.11738) motivated the feedback step. The local addition is that an attempted repair has to earn the right to replace the previous package.

## What changed on a fresh wind task?

The new generation also produced five files and scored zero locally. Its separate constraints register contained three data rows. The lateral schedule had **nine tabs and zero data rows**. Every tab, including reactions, drift, convergence and cost, stopped at its header. The earlier file had three populated tabs out of ten. Because the schemas differ, I cannot use a change in tab count as a change in structural accuracy. The missing results are sufficient to withhold the design.

## A file can disappear without changing its name

After finding an empty drawing in a separate low-voltage cable package, I added a second check to the research code. A retry must retain the previously populated worksheet names and CSV tables. It must also retain drawings that had a recognized entity. For text DXF the reader looks for group code 0 inside the ENTITIES section, so a LINE in a block definition or in a comment cannot pass on its own.

I tested a retry that fixed two blank numeric columns and emptied the drawing. The number of warnings fell from two to one. A comparison using only filenames and warning counts would have selected it. The new check rejected that retry and accepted the same table repair when it kept the drawing. A separate case lost a populated sheet inside a workbook with the same filename. The check rejected that one too.

On replay the check flagged that cable package’s empty drawing and headings-only register. I tested this change separately from the scored generation. It cannot supply missing design calculations. A single recognized drawing entity may be an irrelevant label and a populated table may contain the wrong values. The check is deliberately narrow.

## Limits

The current parser is for compact rectangular tables. It uses a 32 MB uncompressed workbook limit and reads up to column 256. Multiple header rows, deliberately empty optional tabs and formulas requiring a spreadsheet engine need separate treatment. No warning automatically changes a project value.

## Sources and reproduction

[Submitted files](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df/artifacts) · [Cell decoder](../handoff.py) · [Span check](bench.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
