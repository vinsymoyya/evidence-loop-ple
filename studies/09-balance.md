# A load can balance and still predict impossible motion

**Vinsy Moyya** · Mechanics · December 2026

A rigid member must move consistently at all three supports. I constructed errors that satisfy the usual balance equations and tested whether displacement compatibility catches them. This is a synthetic mechanics experiment.

Consider a rigid bar on three equal horizontal springs, spaced at 0, 5 and 10 units. For a centred load of 30 units, the reaction vector is [10, 10, 10]. Now try [11, 8, 11]. It sums to 30. Its moment about the centre is also zero. Yet the middle support moves less than both ends, which requires this rigid bar to bend.

## A third independent check

With scalar spring stiffness *k*, a support displacement is its reaction divided by *k*. Under small rigid translation and rotation, those displacements must lie on a straight line. The checker draws the line through the two outside displacements and measures the middle residual. In the example, stiffness 10 gives a residual magnitude of 0.3 displacement units.

I implemented a reference calculation about the centre of stiffness. That choice separates translation and rotation. A different routine verifies the sum of forces, the moment about the load point and the displacement condition. The [research on admissible fields in model verification](https://arxiv.org/abs/1704.06680) motivated explicit residuals. This small demonstration provides no finite-element error bound.

## Challenge the checker

I generated 100 support and load cases with seed 723. Each clean case received three separate changes, adding [1, 0, 0], [1, 0, −1] or [1, −2, 1] to its reactions. I constructed the last change to escape both equilibrium checks.

| Tests applied cumulatively | Altered vectors detected |
|---|---:|
| Force | 100/300 |
| Force and moment | 200/300 |
| Both plus displacement compatibility | 300/300 |

All clean cases passed an absolute tolerance of 10⁻⁹ in each respective synthetic unit. The solver rejected coincident supports with no rotational restraint. The three groups were equally sized by construction. These percentages are not field error rates.

This is a standalone diagnostic for a **rigid** model. Applying the straight-line condition to a semi-rigid diaphragm could reject physically valid deformation. An actual wind design requires its own structural model, boundary conditions and independent review.

## Sources and reproduction

[Reproducible experiment](balance.py)

[Physical-Engineering’s Last Exam](https://arxiv.org/abs/2610.30537) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
