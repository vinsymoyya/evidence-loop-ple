# 03  |  When a line fits but a corridor cannot

**Every test plan admitted a line. Only nine admitted a three-metre strip.** The difference matters because a line has no width. A service corridor occupies space on both sides of its centre.

### A test with a known answer

I generated 100 rectangular sites using seed 312. Each has five transverse barriers, each with one opening. I drew opening heights from 1, 2, 4, 7 and 10 m. The barriers touch the top and bottom boundaries. A route cannot go around the ends. The space between successive barriers lets it change height.

For this family, the smallest opening determines whether a strip can pass. Contact at a boundary is allowed. That gives a separate answer against which to test the search.

| Full width | Routes found | Verified at requested width |
|---|---:|---:|
| Line only | 100 | 100 |
| 1 m | 100 | 100 |
| 3 m | 9 | 9 |
| 6 m | 1 | 1 |

I expanded each obstacle by half the width, searched a grid built from its edges and the candidate ports, then checked every returned line independently with Shapely. The independent test used square end caps and mitred joins. At the endpoints I permitted entry into the served buildings. The acceptance count matched the opening test at all four widths.

### Would a final collision check be enough?

Widening the original centreline choices to 3 m produced an intrusion in **all 100** plans. Nine of those plans had feasible alternatives. A late rejection would therefore discard nine recoverable designs. Supplying the width during search found them.

The opening distribution was deliberately restrictive. The 9% yield describes this test family only. Real setbacks require project-specific tolerances, construction access and survey uncertainty. Contact at the nominal width leaves no margin.

[Obstacle-avoiding routing research](https://arxiv.org/abs/2503.07268) supplied the idea of treating blocked regions during construction. The site geometry and the independent opening test are specific to this experiment.

[Generator and independent checks](bench.py) · [All studies](README.md)
