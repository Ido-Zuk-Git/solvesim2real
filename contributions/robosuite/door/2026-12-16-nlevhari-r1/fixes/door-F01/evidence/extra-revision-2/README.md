# Door F01 final extra revision evidence

The final revision is commit `6760d917886a89f28266ef08c24f8793eab98231`. Run commands serially from the workspace root. Simulations, video and tests use one workspace slot and the existing memory guards. The export check validates tracked file contents and recorded imports. [Raw results, scripts and archived submission](../../runs/extra-revision-2) · [First Sol review](../../runs/review/notes.md) · [Returned review](../../fix_review.md)

| Script in runs/extra-revision-2 | Outputs |
|---|---|
| reproduce.sh | Signed live-control restoration failures and the saved wrist geometric counterexamples |
| focused.sh | Both signed live clipping regressions, original pause, independent gravity fixtures and compiled wrist witnesses |
| hardware.sh | Hardware source digests, compiled body data, torque prediction, held loads and held-out joint inertia and gravity errors |
| replay.sh | Saved Door replays, cumulative patch, separate deltas, energy and force checks, and comparison video up to the first Lift call |
| resume/checks.sh | Both Lift variants and signed motor restoration on the final, cumulative, drive-only and wrist-only exports. Also reruns the mass probes, stock draw and prior-code regression controls. |
| cost.py | Fresh paired timings on the pin and final revision |
| tests.sh | Lint, style and memory-guarded upstream pytest |

The original replay stopped after the video because its Lift probe resolved the run against the previous review's directory. The resumed probe takes its input from the revision 2 directory and places outputs in `resume/`.

```bash
N=pjl/fixes/door-F01/runs/extra-revision-2
python3 -B "$N/resume/verify.py"
bash "$N/resume/checks.sh"
python3 -B "$N/resume/validate.py"
bash "$N/tests.sh"
source "$N/env.sh"
python3 -B "$N/cost.py" run
bash "$N/resume/followup-1.sh"
bash "$N/resume/followup-2.sh"
bash "$N/resume/followup-3.sh"
python3 -B "$N/cost.py" report
python3 -B "$N/resume/timing_table.py"
```

The initial timing batch covers 15 workloads in 72 pairs. The first follow-up adds eight pairs to each of nine workloads selected from the initial median and leave-one-pair results. The next two blocks add eight pairs each for six workloads and then three whose estimates still needed precision around the 5% limit. [Initial summary](../../runs/extra-revision-2/resume/cost-initial.txt) · [First follow-up summary](../../runs/extra-revision-2/resume/cost-after-followup-1.txt) · [Second follow-up summary](../../runs/extra-revision-2/resume/cost-after-followup-2.txt) · [Plan](../../runs/extra-revision-2/timing-plan.md)

The previous report, patches and clip are preserved in the raw results directory. The submitted clip uses the archived uncorrected trajectory and the verified final seed 0 export. [Clip](../key.mp4) · [Decode, metadata and digest](video-verify.txt)

Run the offline fit and verify the resulting compiled model with the released engine and the pinned environment:

```bash
source pjl/fixes/door-F01/runs/extra-revision-2/env.sh
PYTHONPATH="$(get_export B0):$PWD/$E" probe "$N/wrist.py" "$D/B0" fit
PYTHONPATH="$(tree B0):$PWD/$E" probe "$N/wrist.py" "$N/B0" verify
```

The first command uses the returned model’s compiled link 7 geometry, center of mass and principal frame. The second rebuilds the point set in the final compiled frame. The witness file lists masses in kg and point offsets in m from the center of mass in that frame, plus equation residuals and maximum signed distances to the collision hull faces. Records 2–9 are the eight corners in increasing lexicographic order. Records 1 and 10 are independently solved nominal and draw-3779 witnesses. The last four records evaluate the saved separating quadratics. The draw script uses only the eight corner witnesses and reconstructs the inertia read back from the stock modder. The certificate holds for the modeled convex collision solid with fixed mass, center and axes. [Witnesses](wrist-witnesses.jsonl) · [Fit results](wrist-fit.txt)
