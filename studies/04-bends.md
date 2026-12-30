# How much additional cable is a saved turn worth?

**Vinsy Moyya** · Routing economics · December 2026

I compared two objectives for routing a cable between buildings on 120 artificial plans. One prices only distance. The other also assigns a cost to a turn. I held the footprint geometry and candidate ports fixed within each comparison.

A short path may be expensive to build. A long straight path may waste material. The plan needs a visible tradeoff between the two before a reviewer can choose.

## Two searches on each plan

I generated a second set of 120 layouts with five offset rectangular obstructions per layout, using seed 517. I used the same candidate terminals and a 2 m full width in both searches. The first minimizes length and breaks ties on turns. The second adds eight metres of equivalent cost per right-angle turn.

Each search state contains its incoming axis. Two paths reaching the same point from different directions have different costs on the next segment. Collapsing them to a single label can discard the better continuation. The idea follows [Wang’s work on bicriteria rectilinear paths](https://arxiv.org/abs/1703.04466). The implementation here uses a small coordinate grid and makes no continuous-domain optimality claim.

## A decision a reviewer can reverse

In zero-based case 3, the short route was 84 m with two turns. The alternative ran straight for 88 m. Its break-even penalty is (88 − 84) / 2 = **2 m per turn**. Below that value the shorter option wins. Above it the straight route wins. This comparison assumes the same terminal choices are acceptable across both designs.

Across all plans, 53 changed to fewer turns. Together they added 320 m and removed 106 turns. At the experimental penalty, the total weighted cost fell by 528 equivalent metres. All 240 returned routes passed the independent corridor check. The two objectives tied in route length and turn count in the remaining 67 cases.

**Eight metres is a sensitivity setting.** The live candidate defaults to zero added penalty. A project would need labour, bend radius, access and material information before assigning a price. Equivalent metres are a comparison unit and cannot be booked as installed savings.

## Sources and reproduction

[Solver](../corridor.py) · [Paired experiment](bench.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
