# Does moving the drawing change the routing cost?

**Vinsy Moyya** · Geometry verification · December 2026

I tested whether a route search gives physically consistent answers after a coordinate change. Each of the 100 synthetic sites has five transverse barriers with openings drawn from 1, 2, 4, 7 and 10 metres. A 1 m wide service strip can pass all five.

An equivalent site can arrive with a different origin, a different order of CAD entities or the opposite line direction. A cost estimate that changes with the order of the input deserves investigation.

## Define what must stay the same

I used 100 gated plans generated with seed 312 and a 1 m strip. Each original route has a length and turn count. I compared those measurements after changing one aspect of the input at a time.

| Input change | Expected relation | Matches |
|---|---|---:|
| Swap source and destination | Same length and turns | 100/100 |
| Shift all coordinates by (+103, −55) | Same length and turns | 100/100 |
| Multiply coordinates and width by three | Triple length and same turns | 100/100 |
| Reverse obstacle order | Same length and turns | 100/100 |

I deliberately allow a different sequence of points. Multiple routes can tie, and requiring identical vertices would turn a harmless tie into a failure. These relations apply to an undirected cost model with interchangeable candidate ports. A one-way corridor or a gravity-driven pipe would need a different set of assertions.

## What could still be wrong?

The 400 checks reuse 100 plans. They are correlated. A systematically incorrect solver could pass all four relations. That is why the base cases also have an independent clearance test and a known feasibility condition. The coordinates use integers and half-integers. Floating-point sensitivity near an arbitrary surveyed boundary remains open.

[GenMorph](https://arxiv.org/abs/2312.15302) studies the generation of metamorphic relations for software. Here I wrote the relations explicitly from the geometry and the assumed cost model. That makes each failed relation useful to a reviewer, who can trace it back to a specific assumption.

## Sources and reproduction

[Test loop](bench.py) · [Recorded results](results.json)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
