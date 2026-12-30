# Recovering curved cable lengths from DXF vertices

**Vinsy Moyya** · Drawing interpretation · December 2026

A DXF file stores CAD entities as tagged values. A lightweight polyline can encode an arc by attaching a number called the bulge to a vertex. I checked the reader against known arc lengths in five units.

The previous drawing reader skipped a lightweight polyline if any vertex carried a nonzero bulge. Keeping only its straight chord would have introduced a different error. A semicircle on a 10 ft chord measures 15.708 ft. Using the chord alone loses 5.708 ft before any vertical run is considered.

## Recover the quantity

A DXF bulge belongs to the segment **starting** at its vertex. A vertex with no group 42 has zero bulge. Storing the values in a compact list without their missing slots can assign an arc to the wrong chord. The revised reader creates a zero for every vertex, then replaces it when a bulge appears. See the [DXF entity specification](https://help.autodesk.com/cloudhelp/2024/ENU/AutoCAD-DXF/files/GUID-748FC305-F3F2-4F74-825A-61F04D757A50.htm) and [bulge convention](https://ezdxf.readthedocs.io/en/stable/dxfentities/lwpolyline.html).

For chord length *c* and absolute bulge *b*, the arc length is *c* × atan(*b*) × (*b* + 1/*b*). The reader uses the chord for negligible bulges. The sign determines the side of the chord. It has no effect on distance. I used the program-based calculation principle from [PAL](https://arxiv.org/abs/2211.10435) to separate the measured quantity from text generation.

## A fixture that catches misalignment

Each generated drawing has a straight 5 ft leg, a 10 ft chord and a separately annotated 3 ft rise. I varied five drawing units, five annotation units and nine signed angles, including major arcs. A second calculation starts from the angle and radius, independent of the stored bulge. Across **225 combinations**, maximum absolute error was 0.000001036 ft. Duplicate evidence, unitless drawings and a missing rise each produced no joined measurement.

The test covers a planar subset. It does not resolve scaled block insertions, splines, non-planar routes or competing revisions with ambiguous identifiers. Measured arc length alone also says nothing about a permissible bend radius. The submitted straight-route example and these synthetic arc tests are separate.

## Sources and reproduction

[Reader](../collect.py) · [Analytical tests](bench.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
