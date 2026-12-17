# About these files

These are the workspace records of one Physicist–Judge Loop run, as `pjl/export.py` exported them:
per case its case, the Judge's ruling, the explanation and its evidence; per fix the fix, its diff,
the Reviewer's answers and the evidence they cite. They are the agents' own records, not edited
after the run.

- Paths are workspace paths. `pjl/` is the framework's folder (frameworks/physicist-judge-loop/ in
  this repository); `pjl/run.py` and `pjl/video.py` are the scene commands the run's Uplift wrote,
  kept as frameworks/physicist-judge-loop/examples/robosuite-lift/ when the run was on that scene.
- Not published: raw runs (`runs/`, saved states such as `.npz` files), agent transcripts and the
  launch log, the workspace's history and lessons, the simulator clone (`sim/`), and files no
  published document cites. A mention of such a file may read "(not included)".
- `<workspace>` stands for the run's workspace folder, `<tmp>/...` for a temporary folder and
  `<name>` for a path on the run's machine: commands that use them need your own paths.
- `verdict.md` and `send_verdict.md` hold only the human's decision and its date.

## Notes on this run

### Door round 1

The contributor verified the finding and declined the demonstration as a starting point. The independent replacement in `fixes/door-F01` failed final review. Its patch, proposed PR text and video document the experiment. No correction was approved or sent. See `fixes/door-F01/fix_review.md` for the final ruling.

The Door replay has three fixed starting positions. Repeated measurements use those three. The reviewer reproduced a failure in Lift after briefly disabling arm control. The gravity-adjusted joint 2 command fell from 89.170742 to 87 N·m in 2 ms on restart, exceeding the 1,000 N·m/s limit. The robot’s performance on a physical door remains unknown.

The first setup launch exited without producing scene files because a local Codex helper was missing. The second launch completed the setup.

### Door round 2

The contributor verified the latch and panel inertia bug and declined the proposed correction. The framework reviewer approved the revised patch after a second review. The human decision was HOLD. No robosuite pull request was opened.

The proposed model places 85 g of the 100 g rotating assembly near the end of the grip. This reduced overlap with the gripper during release, but no measurement or construction specification establishes that mass distribution. The patch also changes the resting angle of the handle. The included patch, comparison videos and review document the attempt. They do not establish how a physical door behaves.
