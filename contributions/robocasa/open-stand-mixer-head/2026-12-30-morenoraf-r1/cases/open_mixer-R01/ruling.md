# Ruling open_mixer-R01

## reran
`python3 pjl/reproduce.py` on the whole `## reproduce` block: 17 of 17 files the same as the case's (its flip runs came from the cache). Own fresh runs: the flip test below (80 runs), controls on seeds 41-46 and 49 (28 runs), and seed 43 with logs and video: 90.5 deg as is, at most 0.006 deg corrected, button untouched in both. All agree with case.md. Commands and files: `runs/judge/notes.md`.

## explanation_check
correct
returned to the Investigator: no
- minor: map | in Figure 1(a) the dots over θ (rate, acceleration) merge with the letter and cannot be seen | draw the dots clearly, or write dθ/dt and d²θ/dt²
- minor: see | Figure 2 marks "push starts" at 3.20 s, but the hand's torque rises from about 3.05 s and the head moves from about 3.1 s (measure.json) | move the mark to 3.05 s
- minor: alternatives | "A real push button returns by itself when let go" cites [E5, E7], which do not show it | cite the spring of the patent [S2]

## sources_check
- S1 | confirmed: section 2.2 and section 3.2 steps 2-3 as quoted; the button must also be pressed to lower the head
- S2 | confirmed: pin 80 biased upwardly by a spring into recess 94, "precluding the mixer head from being pivoted rearwardly"
- S3 | confirmed: "While the button is depressed, hold the handle (1) and ease the head of the Stand Mixer back"
- S4 | confirmed: 8.810 kg, 378 (490 with head up) x 402 x 221 mm, "Head tilt up mode: Button"
- S5 | confirmed: "The motorhead should always be locked before you use the mixer"; lock lever
- S6 | confirmed: search for "mixer" finds only pull request 251 (knobs); "latch" and "lock" find nothing about the mixer

## alternatives_tried
- the models held by the correction are not all push-button mixers (the case pictured only six of 25) | rendered the other 19 (`runs/judge/buttons_rest.png`): the push buttons carry a tilting-head icon on or beside them, the four others are levers, two with padlock symbols | refuted
- the failures come from the way the pin is modelled | a different lock, a stiff spring on the closed head, on seeds 41-46, 49: 7 of 7 fail as with the pin (`runs/judge/controls`) | refuted
- the correction blocks the task or disturbs the run by itself | same seeds: button held in, 7 of 7 open; pin that never holds, 7 of 7 bit-identical (`runs/judge/controls`) | refuted
- the lock state is used somewhere else in RoboCasa | searched the repository: `_button_head_lock` is only set (stand_mixer.py:23, :84); get_state() asks for another, non-existent name | refuted
- a strong robot would force a real lock open | no source for a pin's strength; the head would then open by breakage, and the loose 8.8 kg mixer (86 N) would slide or tip under the hand's 521 N | refuted as normal behaviour; strength stays open

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The head opens to 90 deg while its release button stays at rest; manuals of two makers and a patent say the button must be pressed |
| Q2 | yes | With the pin the closed head stays shut (at most 0.009 deg) and opens when the button is held in, as the manuals describe |
| Q3 | yes | Only the pin changes: a pin that never holds is bit-identical in 7 of 7 runs, and with the button held in 7 of 7 open |
| Q4 | yes | A lock button that is read into a flag nobody uses, with no coupling in any of 25 models, predicts a head that lifts without it |
| Q5 | yes | A policy trained here learns to lift without pressing (0 of 611 demonstrations press) and would meet a locked head on a real push-button mixer |
| Q6 | no | No note in docs, issues or pull requests; the button is modelled, named head lock and marked with a tilting-head icon, so leaving it without effect is not a stated choice |
| Q7 | yes | The case's alternatives and mine are refuted for the 20 push-button models; the 5 lever models are outside the claim and unchanged |
| Q8 | yes | Own fresh test on unused seeds: 13 of 20 results change, harmless changes 0 of 40 |

## flips
13 of 20 results change (13 success to failure, 0 failure to success); a harmless change flips 0 of 40: flips

## overall
bug

## deciding_reason
The simulated head lock has no effect, while real push-button mixers hold the closed head until the button is pressed; adding only that lock turns every tested push-button run from success to failure and leaves every lever run unchanged.

## open_doubts
Which products the models copy is unknown; the lock type is inferred from joint, shape and icon. The starting state of the 5 lever models is not settled. The strength of a real pin has no source, and the simulated mixer cannot slide or tip. The benchmark's demonstrations never press the button, so a real fix makes the push-button episodes unsolvable by them and needs new ones; the maintainers may see the free head as a simplification, though none is documented.
