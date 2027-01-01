# Ruling open_cabinet-R02

## reran
First launch: the whole `## reproduce` block with `pjl/reproduce.py` (45 of 55 files identical, among them videos, run_grip.json, hand_alone.json; the 10 flip tables differ only in the line that counts reused runs, and their runs came from the cache, so they are no independent repeat). Key seed run again: state hashes equal.
My own flip tests with `--fresh` on target 32-47 and pretrain 20-29 (runs/judge/step0.sh): as the case stands, with pull request 892, and with pull request 893; then eight versions of the correction on the same seeds (runs/judge/parts/pushes.md).
After the return: run_contacts.py, run_grip.py, build_figures.py and build_page.py on my own logs: all four outputs byte-identical to the case's. No flip test was repeated then; the return added none.

## explanation_check
correct
returned to the Investigator: yes
- minor: open, and the row N of the table under Figure 1 | "reaches N = 3218 N at 9.9 s" is the largest value of a sampling every 0.05 s, not the peak; case.md `## strongest_objection` has the same number | the log's largest force of the handle on finger 2 is 3836 N at 9.82 s (evidence/run_contacts.json); no step of the argument uses it

## sources_check
- S1 | confirmed: finger 54 mm, tip 18 x 18 mm on the last 18 mm, grooves 1.95 mm and 110 degrees, bent finger in Figures 5.6 and 5.7, continuous force 30-70 N
- S2 | confirmed: finger joints at 0.0584 m; four boxes per finger, one named "diagonal finger"
- S3 | confirmed: mount 0.0584 m, tip boxes; also the whole metal finger as one contact mesh (convex hull), which the case now says and answers
- S4 | confirmed: the quoted sentence is there
- S5 | confirmed: I repeated the search of issues and pull requests; no report and no rationale found; the diffs of 892 and 893 equal the case's copies

## alternatives_tried
- a widely used model (Menagerie) fills the hollow too, so the wedge may be good enough | metal finger as one convex hull, with real tip and mount, my seeds: 6 of 26 change, harmless 2 of 52 (runs/judge/hull_body.diff, runs/judge/parts/pushes.md) | refuted
- the nine pieces of the correction, not the real shape, cause the flips | the maker's own boxes on my seeds: 9 of 26 change, as with the correction (runs/judge/parts/pushes.md) | refuted
- the mount or the tip causes the flips, not the hollow | all three thirds together: all parts 28 of 78, without mount 25, without tip 20, without hollow 7, mount alone 2; hollow alone 8 of 52, tip alone 3 of 52; harmless 4 of 156 | refuted: the hollow (P1) carries them
- the contact mesh is bent like the drawn one and only looks filled | rays on both STL files with my own code: at 27 mm the contact shape's inner surface is at 0.93 mm, the drawn one's at 12.95 mm (runs/judge/geom.py) | refuted
- the 14.6 mm opening of the corrected hand is an artefact of its contacts | depth, lean and offset of the bar from the log give 14.6 mm from the geometry alone; one contact, where predicted (runs/judge/law_lean.py, lean.py) | refuted
- an open pull request already removes it | neither touches shape or mount; with 892 10 of 26 change, harmless 2 of 52; with 893 the gripper alone still stops at 24.3 mm instead of 6.3 mm, but the flips are unclear (4 of 26 against 2 of 52) | refuted as a cause; see open_doubts for the effect

## answers
| Q | answer | reason |
|---|---|---|
| Q1 | yes | The closed fingers stop at 24.3 mm on the sides of a 23.4 mm bar, and the gripper alone at 24.4 mm, where the maker's bent finger has a hollow that lets it close to about 7 mm. |
| Q2 | yes | The corrected finger follows the maker's drawing and description file (tip, grooves, bend, mount 58.4 mm); the maker's own boxes give as many changed results on my seeds. |
| Q3 | yes | demo.diff changes only the finger's contact shape, its mount and the grip frame that goes with it; the gripper alone, without arm or recording, shows the same difference. |
| Q4 | yes | A contact shape with no hollow cannot close behind a bar wider than 5 mm; eq. (2) predicts the opening within 1.5 mm from the shape alone. |
| Q5 | yes | Programs trained here learn to release a handle with a small opening, which can leave the real fingers hooked; the derivation now matches the log (14.6 mm). |
| Q6 | no | No document, comment, issue or commit gives a reason; robosuite draws the bent finger and MuJoCo's documentation asks for several convex pieces. |
| Q7 | yes | Controller, recording, grip force, friction, the correction's own pieces, mount, tip, and both open pull requests are each tested and do not explain the closing behaviour. |
| Q8 | yes | My own test on unused seeds: 9 of 26 change, harmless 2 of 52, verdict flips. |

## flips
9 of 26 results change (8 success to failure, 1 failure to success); a harmless change flips 2 of 52: flips
with https://github.com/ARISE-Initiative/robosuite/pull/892 applied: 10 of 26 results change (9 success to failure, 1 failure to success); a harmless change flips 2 of 52: flips
with https://github.com/ARISE-Initiative/robosuite/pull/893 applied: 4 of 26 results change (3 success to failure, 1 failure to success); a harmless change flips 2 of 52: unclear

## overall
bug

## deciding_reason
The Panda finger collides as a solid wedge although the maker's finger, and robosuite's own drawn one, is bent: the gripper alone stops at 24.4 mm where the real shape closes to 6.9 mm behind the same bar, and correcting it changes 9 of 26 results on seeds the case never used (harmless 2 of 52).

## open_doubts
- With open pull request 893 (finger damping and command delay) the flip test is unclear on my seeds and on the case's, and none are left to add. The wrong shape stays, but its effect on this scene may become small if 893 is merged.
- For the Corrector: the hollow (P1) carries the changed results. The tip (P2) and the mount (P3) are real errors, but each alone changes no more than a harmless change does (3 of 52 and 2 of 78, against 4 of 156); they can be sent separately.
- Only part of the flips are the long hang of the key video: 4 of the case's 8 and 3 of my 9 (target 35, 47, pretrain 27). The others part through other contacts of the same fingers. One of my 9, pretrain 24, flips with both harmless changes too.
- The recordings were made with the wedge fingers: a flip shows that the recorded motion no longer fits the real hand, not that the task is impossible. Forces of thousands of newtons in the hooked hand are no prediction; a real arm would stop first.
- Pad friction 0.85 is an estimate; the closing behaviour does not depend on it.
