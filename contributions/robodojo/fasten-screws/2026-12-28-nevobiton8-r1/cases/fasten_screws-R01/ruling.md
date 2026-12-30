# Ruling fasten_screws-R01

## reran
All in `runs/judge/` (scripts in `runs/judge/scripts/`, log of the work in `runs/judge/notes.md`); no run used here has a PhysX error.
- Seed 8 as is and corrected (`replay.py`, base.diff, demo.diff): same state hashes as the case (95a90fc2, 82fbf805); 3 and 1 nuts fastened. `drop.py`, `key_numbers.py` on my logs: identical to `evidence/`.
- Seeds 0, 3, 6 both ways, 7 and 9 as is, 0 and 8 with `gpu_settings.diff`: same nuts fastened in every run. Hashes equal except as is 0, 6, 7, 9: the case's runs of these were made before the replay script got its last 50 control steps. For seed 0 the poses are identical over the common part.
- `release.py` on my logs of layouts 0, 3, 6, 8: 7 of 28 unpushed releases slip as is, 1 of 12 corrected, as the case says. `pushes`, `creep`, `bench`, `slips`, `own_controller` recomputed from the Investigator's logs: identical numbers.
- The scene's own controller, seeds 1, 21, 25 as is and 1, 21 corrected: same hashes and turns (6, 3, 1; 9, 9) as the case's runs.
- Nut and bolt alone: all runs of `go.sh` to `go4.sh` made again (`runs/judge/bench2`): 104 of 104 trajectories byte-identical to the case's, so every number of `bench.txt` stands.
- Ten new start seeds of my own (41-50, 2400 starts per version): gone through as shipped 113, with 192 iterations + 2 mm margin on the GPU 3, on the CPU 0.
- Flip test on layouts 20-29 (`runs/judge/flip.sh 20-29`), and the corrected side a second time with a log.

## explanation_check
errors found
returned to the Investigator: yes
- `open`, and `## strongest_objection` of case.md | The page names one slip of the corrected thread, 2.26 mm under about 600 N. There is a larger one: in the corrected run of layout 8 the same nut 0, 0.4 s after the key video ends (t = 8.2 to 9.3 s), sinks from 2.8 to 7.6 mm with about 20 degrees of turning. It is tilted up to 33 degrees, the fingers squeeze it sideways (up to 104 N) and push down with at most 13 N; the bolt's contact forces reach 5600 N. The evidence scripts skip it because the nut is held and tilted (`runs/judge/scripts/trace.py`, `ridges.py`). So the one nut that is still fastened in corrected layout 8 got there partly by slipping. "Keeps the nut on the tip" is true of the free nut in the time shown.
- `algorithm`, table | The page does not say that on the CPU more free nuts fall off beside the bolt: 186 of 1200 against 44 as shipped (same runs, `runs/judge/scripts/bench_ends.py`). They do not pass the thread.
- `sources`, S7 | The quotation is right, but the same list also advises to increase the contact offset. The page should say so, since its own test finds the smaller margin better for this thread.
- The items of `review.md` are answered: the cause names the settings with file and value, the margin on both parts is tested, the layouts are counted correctly, the open points are stated. Reader test re-run and answered. Figures, equations (1) to (8), captions, light, dark, phone and opened expanders checked: no other error. The claim does not rest on the errors above.

## sources_check
- S1 | confirmed: M24 coarse, 353 mm2, 79 400 N for class 4.6
- S2 | confirmed
- S3 | confirmed
- S4 | confirmed; it also warns of reduced accuracy on the CPU fallback, which the case quotes
- S5 | confirmed in the vendored copy: 192 iterations, 1 partition, 5 mm
- S6 | confirmed
- S7 | confirmed; see explanation_check for the omitted advice

## alternatives_tried
- The pass criterion of the nut-and-bolt test hides passages on the CPU (tilted or off-axis nuts) | end state of every free nut without the filter, `bench_ends.py`, 3600 starts per version | refuted: more than one lead deeper than turning explains: as shipped 162, CPU 0
- The corrected thread fails as often, but where the case did not look (nut held or tilted) | every descent beyond turning of 1.5 mm or more, `ridges.py`, layouts 0, 3, 6, 8 | refuted: as is 29 descents, 205 mm in 214 s on a bolt; corrected 4, 9.5 mm in 137 s, two of them the entry onto the tip
- The flips come from something else than the thread, such as the grip | layout 26 logged and watched (`frames/flip26.mp4`), `excess.py` | refuted: as is all three nuts end 23 to 27 mm deep with 0.5 to 2.1 mm explained by turning; corrected, two nuts sit on the tip and the same hand movement knocks them off, the third never sits
- The corrected result is a chance of one path (logging changes the path on the CPU, though each mode repeats bit for bit) | corrected side of layouts 20-29 again, with a log | refuted: no nut fastened in 10 of 10 (without a log 8 of 10)
- The settings alone, not the GPU | new seeds 41-50 | not fully separable: finer settings on the GPU remove about 95 % of the free passages (162 to 8 of 3600), the CPU all. This is inside the claim, which names both; it matters for the fix

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | A free nut sinks 6.88 mm through a thread that overlaps it by 1.32 mm, turning 13.7 degrees the wrong way; reproduced bit for bit |
| Q2 | yes | Free nuts through the thread: 162 of 3600 as shipped, 0 corrected; turned nuts follow the lead (2.94 mm per turn); the corrected thread still gives way at times when the nut is forced |
| Q3 | yes | One line changed, same files and commands: the falls of free nuts stop with and without the robot; finer settings on the GPU remove most of them too, as the claim says |
| Q4 | unclear | The wide margin and the missing iteration count predict poor contact [S5, S6], but not which path lets a thread pass |
| Q5 | yes | Nuts are counted as fastened that were never screwed, so a policy can learn to drop or push them on; the errors found on the page do not carry the claim |
| Q6 | no | The comment gives cloth and soft bodies as the reason for the GPU; nothing documents that threads give way, and the nut file's own 32 iterations are not applied |
| Q7 | yes | Real behaviour, controller, thread shape, release depth, partitions, pass criterion, grip and chance are each refuted by a test; GPU and settings are both part of the claimed cause |
| Q8 | yes | Own test on layouts 20-29: 8 of 10 results change, 0 of 20 under a harmless change |

## flips
8 of 10 results change (8 success to failure, 0 failure to success); a harmless change flips 0 of 20: flips

## overall
bug

## deciding_reason
With the shipped GPU contact, nuts pass through a thread they cannot pass, with or without the robot, and the benchmark counts them as fastened. Changing only the forced GPU line stops the free falls and turns 8 of 10 unseen layouts from success to failure.

## open_doubts
- The CPU switch is a demonstration, not a good base for a fix as it stands: cloth and soft bodies need the GPU, and most of the free falls go away with 192 iterations and a 2 mm margin on the GPU. But those settings changed the result in only 1 of 6 replays, because the hand still pushes nuts through; I did not run them on layouts 20-29. Whether some GPU setting holds under pushes of 400 to 600 N is open.
- The corrected thread is not rigid either (explanation_check, first item).
- Which contact path is closer to real for a loose nut on the tip (more fall off on the CPU) was not established.
- The step inside the compiled engine that lets a ridge pass is not known.
- The scene's own controller, which watches the nut, succeeds on layouts 1 and 21 both as is (6 and 3 turns) and corrected (9 and 9): the flips are shown for recorded commands, not for a controller that reacts. The rules count such flips.
- The replays play recorded commands without feedback; they do not give the policy's score on the corrected simulator.
- SCENE.md (not included) says that logging does not change the motion; that holds for the GPU only.
