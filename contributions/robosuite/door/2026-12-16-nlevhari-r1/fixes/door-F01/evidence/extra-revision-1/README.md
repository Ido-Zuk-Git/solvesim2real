# Door-F01 extra revision 1

The saved rejection is `../../fix_review.md`. Its `runs/review/final/` scripts and outputs are the historical review record. The commands below write the new raw results to `pjl/fixes/door-F01/runs/extra-revision-1/`. Run them serially from the workspace root.

```bash
E=pjl/fixes/door-F01/evidence/extra-revision-1
bash "$E/reproduce.sh"
bash "$E/check.sh"
bash "$E/replay.sh"
bash "$E/hardware.sh"
bash "$E/tests.sh"
bash "$E/cost.sh" 3
bash "$E/cost.sh" 5 Door0 Door1 Door2 joint
bash "$E/cost.sh" 5 bare hand iiwa mobile sawyer varied
bash "$E/cost.sh" 7 Door0 Door2
bash "$E/cost.sh" 7 joint mobile sawyer
bash "$E/cost.sh" 11 joint mobile sawyer
bash "$E/cost.sh" 15 joint mobile sawyer
bash "$E/cost.sh" 17 sawyer
bash "$E/cost.sh" 19 joint mobile
python3 -B "$E/cost.py" report
source "$E/env.sh"
python3 -B "$E/cost.py" child mobile C "$R/mobile-warm-rejected.json"
python3 -B "$E/cost.py" incremental 3 mobile
python3 -B "$E/cost.py" child joint C "$R/joint-warm-rejected.json"
python3 -B "$E/cost.py" incremental 5 mobile joint
python3 -B "$E/cost.py" incremental-report
run_probe "$E/summarize.py" "$E/measurements.json"
```

The full pytest command used `-p no:cacheprovider`. After its file-descriptor capture error, the six affected nodes were rerun with capture disabled.

```bash
source pjl/fixes/door-F01/evidence/extra-revision-1/env.sh
python3 -B "$F/evidence/pytest_rss.py" "$U" -p no:cacheprovider
TEST_PATH="$U/tests/test_robots/test_composite_robots.py::test_composite_robot_gripper_combinations[None-GR1] $U/tests/test_robots/test_panda.py" \
    python3 -B "$F/evidence/pytest_rss.py" "$U" -s -p no:cacheprovider
```

`env.sh` sets the Git discovery ceiling to the simulator export directory. In this isolated checkout Git can otherwise see the outer repository from an export and skip patch paths silently. `reproduce.sh` verifies the actual limiter is in the export before replaying the reviewer’s inputs. The child process paths recorded by the scene tool are generated inside this workspace.

## Effort intervals

For each direct-drive joint, `U` is the applied motor torque and `G` is the holding torque measured from MuJoCo inverse dynamics at the step-start pose and zero velocity. The modeled external command is `E = U − G`. The Panda description specifies motor effort limits `L` and `H`. Franka’s torque mode recommends the external magnitude band and requires a command derivative under 1000 N·m/s. Its startup condition calls for zero desired torque. The limiter uses libfranka’s 999.999 N·m/s margin and at most one physics timestep. [Panda effort limits](https://github.com/frankarobotics/franka_ros/blob/develop/franka_description/robots/panda/joint_limits.yaml) · [Franka torque control requirements](https://frankarobotics.github.io/docs/robot_specifications.html#torque-control-requirements) · [libfranka rate constant](https://github.com/frankarobotics/libfranka/blob/main/include/franka/rate_limiting.h#L21-L42) · [libfranka torque compensation](https://frankarobotics.github.io/docs/doc/libfranka/docs/overview.html)

In external-command coordinates the motor interval is `[L − G, H − G]`, the slew interval is `[Eprev − d, Eprev + d]`, and the recommendation is `[L, H]` in this model. The maximum step is `d = 999.999 × min(Δt, h)`, with elapsed time `Δt` and physics step `h`. Project the request onto the recommendation, then the slew interval, then restore gravity and project onto the motor interval. In one dimension, projecting first onto either interval of an overlapping pair and then onto the other clamps to their intersection. Thus any jointly feasible command satisfies both hard bounds and uses the recommendation whenever feasible. If the recommendation sits outside the hard intersection, the projections select its nearest feasible endpoint. If the hard intervals are disjoint, the nearest motor bound minimizes the unavoidable change of external command. At first control the slew interval is the singleton zero. Engine ctrl limits still model the rated motor even when holding torque overwhelms it.

When disabled, robosuite holds the last actuator input. The tracker refreshes `Eprev` from applied torque and live gravity every disabled physics step. A gravity jump can change `E` during a disabled hold even though `U` remains constant. On re-enable the limiter uses the last measured `E` and the ordinary one-step budget. `priority.py` tests both signs with calibrated step-start gravity at a fixed Lift pose, including insufficient motor authority, an abrupt disabled gravity change, and startup with and without sufficient authority. It uses an interval-intersection oracle and actual MuJoCo actuator forces. The first sample in each fixture uses zero as the command reference. Its `rate` field is the startup residual divided by the physics step. The separate reviewer replay uses the original gravity and action sequence in a free-running Lift environment.
