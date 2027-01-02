# Run log format

`run.py --seed N --out DIR` (this folder; without `--no-log`) writes `DIR/log/seed_NNNN.{npz,json,mjb.gz}`.
One row per physics step; T = number of physics steps + 1.

The logger (`lib/rlr_log.py`) is generic for MuJoCo scenes; the array names below hold for every scene.
The **dimensions, joint layouts and key bodies given here are those of the `cube_lifting` example scene**
(robosuite Lift, Franka Panda, one cube, 2 ms step, 25 physics steps per action); for another scene,
read them from the `.json` (`names`) of its own log, and describe them in its `SCENE.md`.

## `.npz` (numpy; float64 unless noted; shapes of the cube_lifting scene)
- State rows, row j = state after physics step j (row 0 = restored initial state, `time` = 0.1 s): `time` (T) s;
  `k` (T) step index; `phase` (T, int8) 0 replay / 1 hold; `control_step` (T) index of the `env.step` call
  (25 physics steps each, -1 at row 0); `action` (T,8) its argument (7 arm joint targets [rad], gripper -1 open /
  +1 close; NaN at row 0); `controller_goal_qpos` (T,7); `kinetic_energy`, `potential_energy`, `mech_energy` (T) J.
- `qpos` (T,16): 0-6 arm [rad], 7-8 finger slides [m], 9-11 cube position [m], 12-15 cube quaternion (w,x,y,z).
  `qvel` (T,15): 0-6 [rad/s], 7-8 [m/s], 9-11 cube linear velocity, 12-14 cube angular velocity (body frame).
- Key bodies, world frame, order = json `names.key_bodies` (cube_main, both fingers, both finger tips, hand):
  `body_xpos`, `body_vel_lin`, `body_vel_ang`, `body_xipos` (T,6,3), `body_xquat` (T,6,4); `geom_xpos` (T,6,3),
  `geom_xmat` (T,6,9) for the collidable geoms of those bodies (`names.key_geoms`).
- Step rows (dynamics evaluated at row j with the control applied during step j -> j+1; last row invalid,
  `step_valid` False): `ctrl`, `actuator_force/velocity/length/power`, `actuator_work_cum` (T,9); `qacc`,
  `qfrc_actuator/passive/constraint/bias` (T,15); `ncon`, `nefc`, `solver_niter` (T); `warning_count` (T,8, cumulative).
- Contacts (CSR): those of row j are `[contact_offset[j] : contact_offset[j+1]]` (T+1 offsets). Per contact:
  `contact_geom1/2` (geom ids; names in json `names.geom`), `contact_dist` [m] (negative = penetration),
  `contact_pos` (n,3), `contact_frame` (n,9; rows normal, tangent1, tangent2), `contact_friction` (n,5),
  `contact_dim`, `contact_solref`, `contact_solimp`, `contact_force` (n,6; contact frame: normal, tangent1, tangent2,
  torsional, roll1, roll2; normal > 0 pushes apart), `contact_relvel` (n,3). Constraint rows (`efc_offset`, T+1):
  `efc_type`, `efc_id`, `efc_pos`, `efc_vel`, `efc_force`, `efc_state`.

## `.json` and `.mjb.gz`
`.json`: `names` (actuator, body, camera, dof, geom, joint, key_bodies, key_geoms), `arrays` (per-array
`shape`, `dtype`, and `units` for every array in the `.npz`), `phase_names` (`{"0": "replay", "1": "hold"}`),
`timestep`, `gravity`, `controller` (kp, kd, limits, goals), `geom_char_size`, `geom_body`, `n_rows`,
`mujoco`, `state_hash`, `log_digest`, `run_result`. Note that `time[0]` is the scene's initial simulation
time (for `cube_lifting`, `0.1 s` after settling, not necessarily `0`).
`.mjb.gz`: compiled MuJoCo model of the run (after `env.reset()`), MuJoCo binary, stream-compressed in
zlib format (`compress_file` / `decompress_file`, not gzip) so large textured models stay within memory caps.
`Log.model()` caches and returns one shared `MjModel` instance: copy it before mutating any fields in a script.

## Load a run
```python
import json, sys, numpy as np, mujoco
from pathlib import Path

sys.path.insert(0, "sim/tools/lib")
from rlr_log import decompress_file

base = Path("pjl/cases/<id>/runs/as_is/log/seed_0001")
z, meta = np.load(str(base) + ".npz"), json.load(open(str(base) + ".json"))
t, cube = z["time"], z["qpos"][:, 9:12]  # cube position [m] over time
decompress_file(Path(str(base) + ".mjb.gz"), Path(str(base) + ".mjb"))
model = mujoco.MjModel.from_binary_path(str(base) + ".mjb")  # names: meta["names"]
```
