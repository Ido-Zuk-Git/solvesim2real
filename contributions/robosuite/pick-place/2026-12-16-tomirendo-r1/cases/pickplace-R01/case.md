# pickplace-R01

## id
pickplace-R01

## simulator
robosuite 1.5.2 (commit 5ce6643f3092639d08f7b0f90ed1c6a84f50552c) + approved fixes none, MuJoCo 3.9.0

## scene
PickPlace reset and 0.4 s of zero actions with Panda, seed 552.

## kind
wrong parameter + wrong modeling

## claim
PickPlace starts the can partly inside the cereal box because it reserves too little space for the groceries.

## bug_location
robosuite/models/assets/objects/cereal.xml:14; robosuite/models/assets/objects/milk.xml:14; robosuite/models/assets/objects/bread.xml:14; robosuite/models/assets/objects/can.xml:14; robosuite/models/objects/objects.py:535; robosuite/utils/placement_samplers.py:287; robosuite/environments/manipulation/pick_place.py:448

## bug
The enabled no-overlap test adds two site x coordinates as radii before choosing yaw, although neither disk bounds its collision mesh.

## parts
- P1 | Cereal needs 52.203 mm rounded to nearest micron, but declares 40 mm | robosuite/models/assets/objects/cereal.xml:14 | kept
- P2 | The same test underbounds milk, bread and can by 3.087, 1.241 and 0.092 mm respectively | robosuite/models/assets/objects/milk.xml:14; robosuite/models/assets/objects/bread.xml:14; robosuite/models/assets/objects/can.xml:14 | kept

## demo_correction
In robosuite/models/assets/objects/{cereal,milk,bread,can}.xml:14 round each maximum planar vertex distance up to the next 0.1 mm and set the radius site's first coordinate.
Only a placement parameter changes per asset. The collision shapes, solver and action stream stay fixed.
A general fix must check other users of these sites, including bounding-box queries, and assess sampling bias and retries.

## evidence
- key.mp4 | video | both | Q1,Q2 | Cereal falls on the left, remains upright on the right, sixfold slowdown.
- results.txt | measurement | both | Q1,Q2,Q3 | Reset hulls share a ball of radius 4.1647 mm only as is. Cereal peak displacement falls from 179.878 to 6.030 mm.
- check.py | code | both | Q1,Q3 | Independently intersects convex half-spaces for all six pairs and checks a fixed interior point.
- sample.py | code | both | Q2 | Counts proposals for 1000 calls to the collision sampler and reads site data.
- as_is.txt | measurement | as-is | Q2 | 920 rejects in 4920 proposals.
- corrected.txt | measurement | corrected | Q2 | 1606 rejects in 5606 proposals.

## why_problem
At 66.131 mm spacing the guard accepts the pair above its 65 mm threshold. Measured contact distance is −10.036 mm at reset, where no shared interior should exist (results.txt).
After correction all six hull pairs are disjoint. Site changes also change sampled positions, so the displacement comparison illustrates the effect without isolating the cause of later motion.

## why_reality
Two undeformed rigid packages cannot share interior volume [S1]. The common ball violates that necessary condition for the shapes represented by the simulator [S2].
No particular commercial carton, material deformation law or robot response is assumed. The claim concerns initial geometry before the arm acts.

## sources
- S1 | https://publications.ri.cmu.edu/non-penetrating-rigid-body-simulation | Baraff, Non-penetrating rigid body simulation, abstract | Rigid-body non-interpenetration constraint.
- S2 | https://mujoco.readthedocs.io/en/stable/computation/index.html | Contact and Collision detection, mesh paragraph | Negative contact distance indicates penetration, mesh contacts may be approximate, collision uses convex hulls.
- S3 | https://robosuite.ai/docs/source/robosuite.utils.html | placement_samplers.UniformRandomSampler signature | Validity checking defaults to true. Pinned placement_samplers.py explicitly prohibits overlap.

## strongest_objection
A conservative disk is only an approximation and soft contacts can resolve small initial errors. Yet a ball of radius 4.1647 mm fits inside both undeformed meshes before integration, violating the explicit placement guard independently of contact compliance.

## alternatives
- intended or documented behavior | validity off or overlap explicitly permitted | [S3], pick_place.py:448 enables checking and placement_samplers.py:281 prohibits overlap | refuted
- an artifact of this scene/controller/recording rather than the simulator | no pre-action overlap in raw reset | run.json matches baseline, raw interobject_mm 10.036 agrees with logged contacts in results.txt | refuted
- the real system would do the same | undeformed rigid interiors disjoint | [S1] and results.txt show 4.1647 mm shared interior clearance | refuted
- solver approximation or floor contact | independent intersection empty | results.txt gives positive clearance and separate 0.297 mm floor depth in both runs | refuted
- vertical guard alone admits pair | height condition false | as_is.txt and results.txt give can minus cereal height −40 mm below 30 minus (−60) mm, so horizontal test decides | refuted
- larger disks make sampling infeasible here | exhausted retries | corrected.txt records 1000 completed draws, results.txt confirms all six pairs separated in corrected reset | refuted

## reproduce
```bash
# RUN, VIDEO, PY as in SCENE.md (not included)
CASE=pjl/cases/pickplace-R01
$RUN --seed 552 --out $CASE/runs/as_is --base $CASE/base.diff
$RUN --seed 552 --out $CASE/runs/corrected --base $CASE/base.diff --diff $CASE/demo.diff
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --angles $CASE/evidence/angles --labels "as is" "corrected"
$VIDEO $CASE/runs/as_is $CASE/runs/corrected --out $CASE/evidence/key.mp4 --cam side --t0 0 --t1 0.4 --slow 6 --labels "as is" "corrected"
pjl/capped.sh $PY $CASE/evidence/check.py $CASE/runs/as_is $CASE/runs/corrected $CASE/evidence/results.txt
pjl/capped.sh $PY $CASE/evidence/sample.py $CASE/runs/as_is $CASE/evidence/as_is.txt
pjl/capped.sh $PY $CASE/evidence/sample.py $CASE/runs/corrected $CASE/evidence/corrected.txt
```
