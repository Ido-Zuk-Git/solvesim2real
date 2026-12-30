# What was tried this round, and what it cost

Slips = nut >= 2 mm deeper than its turning explains within 0.2 s (scripts/slip_table.py). x5, x10, x20: solver mass and inertia of a nut at a bolt. Runs of designs that were dropped are in runs/ (rep_m10, rep_c20, rep_h, rep_f, final4_x10, own4_x20.txt, own5).

| design | slips in replays | own controller, seeds 34 / 35 (as shipped 538 / 677 steps, 8 / 9 turns) | cost | outcome |
|---|---|---|---|---|
| first round: 32 or 96 iterations by gripper pull and nut tilt | 3 on nine layouts | 538 / 677 steps, 8 / 9 turns | 4 environments +16.3 % (+13.2 to +18.4 %; Reviewer) | fail |
| x10, always 16 iterations | layouts 3, 37, 38: 2, 2, 1 | not run | layout 47: +10 % per step, layout 3: -13 % (one run each) | slips under shoves of 430-613 N |
| x10, 32 iterations whenever a nut is at a bolt | layouts 4, 0, 3, 8: 0, 0, 1, 1 | not run | layout 47: +21 % per step (one run) | too dear |
| x20, always 16 iterations | layouts 3, 37, 38: 0 | nut not finished: 8.3 / 8.1 mm after 13 / 11 turns | no iterations added | breaks real screwing |
| x10, 32 iterations on hard pulls | layouts 3, 37, 38: 0 | 688 / 777 steps, 11 / 11 turns | not timed alone | slows real screwing |
| **x5, 64 iterations on hard pulls (chosen)** | 6 on nine layouts | 588 / 677 steps, 9 / 9 turns | 4 environments +3.5 % (+1.6 to +5.5 %); 1 environment +1.1 % | chosen; evidence/cost.md |

As shipped the same nine layouts (8, 36-41, 43, 44) have 34 slips.

Wedged free nuts, the main thing left: a rule "64 iterations also while a nut at a bolt is tilted > 8 deg, moves and no finger touches it" would be on in 0.2 to 4.1 % of the time of one environment before any hold time (scripts/wedge_share.py, ten replays), and with several environments the scene has it on whenever one of them does. It was not built: its cost would come on top of the figures in evidence/cost.md.
