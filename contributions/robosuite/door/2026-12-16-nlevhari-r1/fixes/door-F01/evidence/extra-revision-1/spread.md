# Environment regressions

State hashes cover MuJoCo integration state at every physics step. Each measurement used the same inputs as the saved review.

| Environment | Baseline hash prefix | Revised hash prefix | Revised matches rejected trajectory | Warnings |
|---|---|---|---|---:|
| NutAssemblySquare, bare Panda | `a48b392d5cd79108` | `275f320520bef319` | yes | 0 |
| Stack, Sawyer with PandaGripper | `b3f22b03a95c54e1` | `3fea9127d6ab7a42` | yes | 0 |
| ToolHang, IIWA | `262afa5ae5be4ceb` | `262afa5ae5be4ceb` | yes | 0 |
| Lift seed 3, Panda JOINT_TORQUE with a disabled interval | `603fc1b179b62760` | `86eaed42de692301` | no | 0 |
| Lift, PandaOmron with RethinkGripper | `d631a01ddbb04bc9` | `78d5068324242d19` | yes | 0 |
| PickPlaceCan, Sawyer | `07ed99216f74e66f` | `07ed99216f74e66f` | yes | 0 |
| TwoArmLift, two opposed Pandas | `ff924497e5bf415e` | `6500ce452eb34d65` | yes | 0 |
| ToolHang, Panda | `62c0c80fad9f6bdf` | `d2f893b4b5407d0a` | yes | 0 |
| Lift, Sawyer | `c4f54c20055f284b` | `c4f54c20055f284b` | yes | 0 |
| Lift, Panda with randomized dynamics | `89f59b03ea96a97a` | `3459aabc47bc33aa` | yes | 0 |

The longer Lift torque rollout measured a peak of 999.999000 N·m/s, down from 1085.370969 N·m/s in the saved review. Every revised interval stayed below 1000 N·m/s.
Repeat with `bash pjl/fixes/door-F01/evidence/extra-revision-1/cost.sh`. The `joint` task uses the review’s `joint.py`, which records all physics steps.
