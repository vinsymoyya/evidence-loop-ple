# 01  |  How far is a connected building from its cable?

**The network named four destinations. Its drawing reached none of them.** One polyline ran through the source footprint, so four source checks passed. The four destination gaps measured 1.11, 82.81, 11.28 and 64.61 m. A graph traversal alone would have returned four reachable destinations.

![Before and after routes, with the same seven footprints](route.png)

### The test

I parsed the submitted IFC with IfcOpenShell and followed each edge’s route reference. For each endpoint I measured the minimum Euclidean distance from the **entire** line to its footprint with Shapely. The tolerance was 1 mm. This is a generous definition of contact. An incidental crossing can count as a hit. Reporting eight incidences makes repeated use of the source visible.

I kept all seven rectangles, storey counts, property names and edge endpoints fixed. The candidate gives each edge a path between possible side midpoints. It screens the other five footprints using half the declared cable width. I wrote the resulting model to memory, read it again and repeated the measurements. All eight incidences passed, including all four destinations. No buffered segment overlapped a third building by more than the area tolerance.

### The cost of the correction

| Drawing | Unique polylines | Length | Largest gap |
|---|---:|---:|---:|
| Export | 1 | 274.88 m | 82.81 m |
| Reconstructed | 4 | 289.89 m | 0 m |

The original trunk is counted once. The increase is 15.01 m, about 5.5%. A length-only optimizer would prefer the incomplete drawing. Comparing both access and distance changes the decision.

### What would block release?

The exported geometry lacks the authoritative exclusion map. I supplied no parcel or external exclusions in this isolated test. A side midpoint is only a candidate entry point. An engineer still needs actual equipment terminals, bends, crossings, phase sequencing and checks against the site records. Independent branches may also be inappropriate where a shared physical trunk is mandatory.

The motivation comes from [BIM-Edit](https://arxiv.org/abs/2606.20146), which studies whether edits preserve relationships as well as geometry. Here the additional test is a measurable relation between a named edge and the solid it claims to serve.

[Measurement code](layout.py) · [Routing code](../corridor.py) · [All studies](README.md)
