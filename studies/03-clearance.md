# When a line fits but a service corridor cannot

**Vinsy Moyya** · Spatial planning · December 2026

I modelled a service corridor as a strip centred on a right-angle path. This study combines a controlled benchmark of narrow passages with a separate width sensitivity test on two generated site layouts.

**Every test plan admitted a line. Only nine admitted a three-metre strip.** The difference matters because a line has no width. A service corridor occupies space on both sides of its centre.

## A test with a known answer

I generated 100 rectangular sites using seed 312. Each has five transverse barriers, each with one opening. I drew opening heights from 1, 2, 4, 7 and 10 m. The barriers touch the top and bottom boundaries. A route cannot go around the ends. The space between successive barriers lets it change height.

For this family, the smallest opening determines whether a strip can pass. Contact at a boundary is allowed. That gives a separate answer against which to test the search.

| Full width | Routes found | Verified at requested width |
|---|---:|---:|
| Line only | 100 | 100 |
| 1 m | 100 | 100 |
| 3 m | 9 | 9 |
| 6 m | 1 | 1 |

I expanded each obstacle by half the width, searched a grid built from its edges and the candidate ports, then checked every returned line independently with Shapely. The independent test used square end caps and mitred joins. At the endpoints I permitted entry into the served buildings. The acceptance count matched the opening test at all four widths.

## Would a final collision check be enough?

Widening the original centreline choices to 3 m produced an intrusion in **all 100** plans. Nine of those plans had feasible alternatives. A late rejection would therefore discard nine recoverable designs. Supplying the width during search found them.

The opening distribution was deliberately restrictive. The 9% yield describes this test family only. Real setbacks require project-specific tolerances, construction access and survey uncertainty. Contact at the nominal width leaves no margin.

[Obstacle-avoiding routing research](https://arxiv.org/abs/2503.07268) supplied the idea of treating blocked regions during construction. The site geometry and the independent opening test are specific to this experiment.

## How much wider could a fixed route be?

A fresh data-centre model produced by my experimental harness had two cable records with unknown width. I cannot recover a missing specification from the plan. I can ask how sensitive each path is to that specification.

For a horizontal or vertical segment and an unrelated rectangular footprint, let *dx* and *dy* be the gaps between their projections, with overlapping intervals assigned zero. The first contact under square expansion occurs at a radius of **max(dx, dy)**. Take the smallest such radius over all segment and footprint pairs, then double it to get the limiting full width. This measures a fixed route. It says nothing about the widest possible route.

I used independent copies of each layout and tried full widths of 0.25, 0.5, 1, 2, 4 and 8 m. These are sensitivity inputs only. I excluded the served footprints, held the other buildings fixed and omitted parcel, road, exclusion and cable-to-cable constraints. For each of the twelve returned plans I tested polygon intersections 1 mm below and 1 mm above the predicted transition. All twelve changed from clear to overlapping.

| Layout and search widths in m | Sum of cable lengths | Turns | Distinct centreline | Limiting width |
|---|---:|---:|---:|---:|
| Submitted, 0.25 through 1 | 289.89 m | 3 | 289.89 m | 1.11 m |
| Submitted, 2, 4 or 8 | 289.89 m | 4 | 183.67 to 186.67 m | 2, 4 or 8 m |
| Fresh, 0.25 through 2 | 753.67 m | 4 | 631.00 m | 2.00 m |
| Fresh, 4 or 8 | 753.67 m | 4 | 753.67 m | 27.11 m |

On the fresh layout each candidate reached eight of eight footprint contacts. With independently priced cables I can break a tie in total length and turns by favouring the larger geometric margin. The 4 m search produced a path set with a **27.11 m** limiting width at the same cable length and turn count. There is a real trade-off. If coincident runs can share trenching, that choice adds **122.67 m** of distinct centreline. Costing only the conductors hides this difference. Neither alternative establishes the installation width or authorizes a design.

The [width calculation and tie-break](layout.py) run offline. The [measurements](results.json) include the public layout. The fresh layout is an unsubmitted development output. Only aggregate measurements are reported here.

## Sources and reproduction

[Submitted files](https://github.com/vinsymoyya/evidence-loop-ple/tree/bb139d6e7e1f9cdbd4c8b11966fcb2833e5089df/artifacts) · [Generator and independent checks](bench.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
