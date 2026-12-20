# Does the cable reach the building?

This branch preserves the harness and exports at `dba0f08cafbdb7a50b16b5a5a30e158ba776dee5`. Everything in this directory runs separately. The candidate repair here was developed after the submitted layout was generated.

## Reproduce the measurements

Run these commands from the repository root in a fresh Python environment. The scripts use IfcOpenShell 0.8.5 and Shapely 2.2.0. No model calls are needed.

```sh
python -m pip install ifcopenshell==0.8.5 shapely==2.2.0
python validation/termination_test.py
python -c "from pathlib import Path; from validation.audit_trial import check; print(check(next(Path('artifacts').rglob('model.ifc'))))"
```

The audit reconstructs world-coordinate geometry from the IFC, checks the rectangular footprint assumption, and resolves each power edge to its route. It measures the minimum 2D distance from that polyline to each associated footprint. Multiple references to the same route and building are counted once.

| Observation | Submitted IFC | Later trial |
|---|---:|---:|
| Buildings | 7 | 7 |
| Storeys | 7 | 5 |
| Schema findings | 0 | 0 |
| Building overlaps by area | 0 | 0 |
| Gap to substation (m) | 0 | 0 |
| Gap to first hall (m) | 1.11111 | 1.59428 |
| Gap to second hall (m) | 82.81021 | 0 |
| Local development grade | 0.147 | 0 |

Only the submitted IFC is included. The second column of results records a different generated design. Changes in layout and program prevent causal attribution. A zero gap is only an intersection in plan. It cannot establish a valid electrical termination, compliant clearances, availability by phase, or capacity.

## Test the proposed repair

The repair preserves the existing vertices and explores at most two orthogonal paths per free end and target. It rejects additions outside the parcel or near other buildings and supplied keep-outs. It can decline a feasible but more complex route. It does not reroute a connected end or design an electrical system.

The synthetic test samples 100 starting points per scenario with seed 20261220. Every initial route misses the target. An independent Shapely check verifies contact and clearance of the buffered line, preservation of the original vertices in these fixtures, and stability after a second pass.

| Scenario | Connected before | Connected after | Expected behavior |
|---|---:|---:|---|
| Open parcel | 0 | 100 | Reach the target |
| Obstacle obstructing one bend | 0 | 100 | Use the other bend |
| Barrier spanning the parcel | 0 | 0 | Leave the line unchanged |
| Parcel with a notch | 0 | 100 | Avoid the notch |

These fixtures test the geometry routine in isolation. They do not measure performance on unseen engineering tasks.

## Artifact replay

The released kit regraded all four nonempty exports of the pinned revision from their saved files. Original and replay grades were 0.147 for the site, 0.025974 for the landscape review, and zero for wind and cable. The landscape result uses a substitute local grading configuration with GPT-OSS 20B. Empty and absent tasks cannot be inferred from the four replays. See the [evaluation guide](https://github.com/google-research/ple/blob/main/eval/README.md) for the difference between generating and replaying submissions.
