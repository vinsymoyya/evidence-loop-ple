# Can a second reader recover the floor elevations?

**Vinsy Moyya** · Building information modelling · December 2026

The data-centre export from Physical-Engineering’s Last Exam stores geometry in Industry Foundation Classes (IFC). I tested whether two independent representations in the file let a reader recover the same storey height.

A file can parse cleanly and still require a reader to infer where a floor sits. In the submitted site model, all seven buildings had geometric profiles, and seven storeys had elevation values. None of those fourteen objects had an explicit local placement.

## A second route to the same elevation

I changed the writer to give the site an origin, each building a frame relative to that origin and each storey a local vertical offset relative to its building. The plan coordinates remain in the original profiles. Giving a building its own additional horizontal translation would have moved that profile twice.

Consider a 15 m high block with two equal levels. The writer emits offsets of 0 and 7.5 m. A reader can now recover the second elevation by multiplying the placement transforms. The scalar storey elevation offers an independent representation to compare with the result.

| Read after serialization | Original | New writer |
|---|---:|---:|
| Schema findings | 0 | 0 |
| Buildings and storeys with explicit frames | 0/14 | 14/14 |
| Largest absolute storey elevation disagreement | unavailable | 0 m |

The check resolves the actual IFC placement chain with IfcOpenShell. It also reconstructs the seven rectangular footprints, counts the storeys and tests the reported floor areas against footprint area times count. The regenerated building records match the input records. The reader is intentionally scoped to this writer’s unrotated rectangular profiles.

## Why both checks matter

A missing optional placement may be legitimate. Schema validation cannot tell us that a downstream tool needs that transform. Conversely, two fields can agree because the writer made the same wrong assumption twice. Equal storey spacing still needs an independently specified level schedule.

[BIM-Edit](https://arxiv.org/abs/2606.20146) motivates testing relational preservation. This experiment applies that idea to vertical coordinates. It measures interoperability within one writer and parser pair. A second IFC application would be the next useful test.

## Sources and reproduction

[Submitted files](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df/artifacts) · [Writer](../exports.py) · [Round-trip assertions](layout.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
