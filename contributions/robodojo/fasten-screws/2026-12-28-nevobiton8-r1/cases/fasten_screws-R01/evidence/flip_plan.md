# Flip test plan, written 2026-12-28 13:06 UTC, before any run of seeds 10-19
- Settled on seeds 0, 3, 8 (first third), as is against PhysX on the CPU: nuts fastened 2 -> 0, 3 -> 0, 3 -> 1. demo.diff frozen (one line, base_env.py:197).
- Scene: recorded commands of public policy episodes played open loop (replay/replay.py), layout N = seed N.
- Success: nuts_fastened >= 2, the benchmark's own 50-point score. Chosen on seeds 0-9: full success (3 nuts, arms home) is rare in open-loop
  replays even as is (1 of 6), so it could hardly show a flip; the thresholds 1 and 3 will be reported from the same runs whatever they give.
- Controls: friction of the nuts' material +5 % and -5 %.
- Order: seeds 10, 11, 13, 15, 17, 18 first (recordings shorter than 1100 steps, to save time); if `unclear`, seeds 12, 14, 16, 19 are added.
  Seeds 20-29 are not touched.

# Amendment, 2026-12-28 13:12 UTC, after seeing seed 10 (as is 1, corrected 0, controls 3 and 2 nuts) and the as-is run of seed 11 (1 nut)
- Problem: how many nuts slip far enough varies at any touch, so "at least 2" flips under the harmless changes too (seed 10: both). The original
  test is finished and reported all the same.
- Second test, decided now: success = nuts_fastened >= 1, the success test of the scene itself (SCENE.md (not included): one fastened nut, the benchmark's 20-point score).
- It counts only pairs of which no run has been seen: seeds 13, 15, 17, 18; if `unclear`, then 12, 14, 16, 19 are added, then 1, 2, 4, 5
  (first third; no corrected run of them exists). Seeds 0, 3, 6, 7, 8, 9, 10, 11 do not count in it.
- demo.diff and the controls are unchanged.

# Second amendment, 2026-12-28 15:03 UTC, on the Judge's return (review.md): new demo.diff, frozen before any flip run with it
- demo.diff is now: 192 solver iterations on the nut, contact margin 10 -> 2 mm on the thread shapes of nut and bolt; physics stays on the GPU. sha256 379af0d1d03401dc...
- Chosen on the free nut and bolt only (evidence/bench.txt). Not chosen on replays: logged replays of layouts 8 and 0 with it are running, their result not yet seen.
- Success: nuts_fastened >= 1, as in the first amendment. Layouts 13, 15, 17, 18, the same as before: their as-is and control runs are known and are reused;
  no run with this demo.diff has been made on them. Thresholds 2, 3 and full success are reported from the same runs whatever they give.
- If unclear: 10 and 11 (as is and controls known), then 12, 14, 16, 19. Layouts 20-29 are not touched. The old test (CPU switch) stays in flips_cpu.md.

# Third amendment, 2026-12-28 15:19 UTC, before any run of the second amendment's flip test had finished
- The two logged replays are in: with the settings correction (192 iterations, 2 mm, GPU) layout 8 still has one nut that slips 4.03 mm without a push (runs/m2-8, t = 8.8 s),
  and layouts 0 and 8 end with 1 and 2 nuts fastened (as is 2 and 3). On the bench 5 of 1200 free nuts still go through; on the CPU 0 of 1200.
- Decision, on this physical ground and not on flips: demo.diff goes back to the CPU switch (runs/diffs/old_demo_cpu.diff, byte for byte), the only tested change that stops every free fall
  on the bench. Its flip test is the one of the first amendment (flips.md), planned and run before this return; it is not repeated.
- The flip test of the settings correction (evidence/gpu_settings.diff) goes on to its end and is reported as flips_settings.md whatever it gives.
