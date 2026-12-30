# An independent reader found four missing connections in a data-centre model

**Vinsy Moyya** · Cable routing · December 2026

I checked the connection graph in a building information model against the cable paths stored in its Industry Foundation Classes (IFC) file. The comparison uses the original development export and a reconstruction with all seven footprints fixed.

**The network named four destinations. Its drawing reached none of them.** One polyline ran through the source footprint, so four source checks passed. The four destination gaps measured 1.11, 82.81, 11.28 and 64.61 m. A graph traversal alone would have returned four reachable destinations.

![Before and after routes, with the same seven footprints](route.png)

## The test

I parsed the submitted IFC with IfcOpenShell and followed each edge’s route reference. For each endpoint I measured the minimum Euclidean distance from the **entire** line to its footprint with Shapely. The tolerance was 1 mm. This is a generous definition of contact. An incidental crossing can count as a hit. Reporting eight incidences makes repeated use of the source visible.

I kept all seven rectangles, storey counts, property names and edge endpoints fixed. The candidate gives each edge a path between possible side midpoints. It screens the other five footprints using half the declared cable width. I wrote the resulting model to memory, read it again and repeated the measurements. All eight incidences passed, including all four destinations. No buffered segment overlapped a third building by more than the area tolerance.

## The cost of the correction

| Drawing | Unique polylines | Length | Largest gap |
|---|---:|---:|---:|
| Export | 1 | 274.88 m | 82.81 m |
| Reconstructed | 4 | 289.89 m | 0 m |

The original trunk is counted once. The increase is 15.01 m, about 5.5%. A length-only optimizer would prefer the incomplete drawing. Comparing both access and distance changes the decision.

## Did the fix transfer to a fresh generation?

I ran the experimental harness through the organizer’s development runner on the same site. The worker used 3,620 input and 1,876 output tokens. It produced a different plan. The local result fell from 0.147 to **zero**. This is one unpaired generation per version. The grade alone cannot identify a cause.

I reopened the new IFC. Seven buildings and seven storeys had explicit frames and the schema checker reported no findings. But the two cable records had coincident geometry and no positive width. The routing step requires a width before rebuilding a group, so this output could not receive that correction. Of six graph edges, two referenced non-building objects. For the other four, **zero of eight** footprint contacts passed and the largest gap measured 210.79 m. There is no basis for a corridor-clearance claim.

The first diagnostic assumed a width and could not read this model. I changed it to measure contact independently, report unresolved edges and return an unknown collision count when width is missing. The next generation should request an explicit width from the project evidence or name the unresolved input. In particular, silently borrowing the 0.5 m width from a previous generation would hide the problem.

## A check that can run during generation

After that run I added a small geometry routine to the experimental harness. It clips each segment against the rectangle. When they do not meet, it compares endpoint-to-box distances and corner-to-segment distances, including projections onto diagonal segments. It reports the largest gap, contacts, unresolved edges and missing widths separately. It needs no modelling application and never changes the proposed coordinates.

I tested the routine against a separate Shapely calculation on 1,000 seeded segments including axial and zero-length cases. All distances agreed to ten decimal places. It reproduced the 210.79 m miss when I replayed the fresh model. That gives a reviewer a concrete failure to investigate even when a full strip cannot be tested. A different route might fit a wider strip. That question requires a separate width calculation.

## What would block release?

The exported geometry lacks the authoritative exclusion map. I supplied no parcel or external exclusions in this isolated test. A side midpoint is only a candidate entry point. An engineer still needs actual equipment terminals, bends, crossings, phase sequencing and checks against the site records. Independent branches may also be inappropriate where a shared physical trunk is mandatory.

The motivation comes from [BIM-Edit](https://arxiv.org/abs/2606.20146), which studies whether edits preserve relationships as well as geometry. Here the additional test is a measurable relation between a named edge and the solid it claims to serve.

## Sources and reproduction

[Submitted files](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df/artifacts) · [Measurement code](layout.py) · [Routing code](../corridor.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
