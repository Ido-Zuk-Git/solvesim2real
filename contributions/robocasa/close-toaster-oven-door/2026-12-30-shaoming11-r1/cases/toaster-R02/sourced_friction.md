# Sourced sliding friction for the contacts of C01 (written before any flip test)

Saved copies of every source: `runs/sources/` (local files named below). MuJoCo uses one sliding coefficient per contact
(no static/kinetic split), so the range covers static and kinetic values.

## What is in contact (measured in this scene, `runs/grip_contacts_asis.json`, 24 seeds of the first and middle thirds)
Normal impulse summed over the 24 seeds, by gripper geom and fixture: hand housing vs door/handle 14436 N s; finger bodies vs
door/handle 13385; pads vs door/handle 10512; pads vs window glass 6596; fingers vs window 4290; fingers vs oven body 1821;
hand vs knobs 739 (seeds 1, 2, 32, 33; knob geoms have μ = 100); counters about 760.

## Materials
- Franka Hand housing: no material stated in the Franka Hand product manuals R50010 v1.2 and 220010 v1.2
  (https://franka.de/hubfs/Product%20Manual%20Franka%20Hand_R50010_1.2_EN.pdf, technical data p. 11, interfaces pp. 14-15),
  the 2018 Panda handbook, or franka.de/franka-hand. Unknown: a plastic or a metal (no rubber is named on it anywhere).
- Fingers and fingertips: no material stated in the same manuals. Franka's own description files call the fingertip collision
  box "rubber tip with which to grasp" (franka_description `end_effectors/common/franka_hand.xacro` lines 70, 107), and
  franka_ros `franka_robot.xacro` lines 71-73 give the whole finger links Gazebo `mu = 1.13` with the comment "Friction
  specific material for Rubber/Rubber contact" (a simulation setting, not a measurement).
- Toaster oven: door of tempered glass (Hamilton Beach use and care guide 840211003, "fully tempered safety glass door"),
  stainless steel exterior (Hamilton Beach product page; Breville BOV845 listing, "Stainless Steel Finish"). Handle material:
  not found.

## Values (Engineering ToolBox, https://www.engineeringtoolbox.com/friction-coefficients-d_778.html, main table, clean and dry,
static [kinetic]); other sources as named
- glass - metal 0.5-0.7; aluminium - mild steel 0.61 [0.47]; nylon - steel 0.4; Plexiglas - steel 0.4-0.5;
  polystyrene - steel 0.3-0.35; polyethylene - steel 0.2; rubber - rubber 1.16.
- soft rubber on glass and polished steel, measured: about 1 at 1e-4 cm/s to more than 4 at 5 cm/s; at the lowest speeds
  "seldom much over unity" (Roth, Driscoll and Holt, J. Res. NBS 28 (1942) 439, RP1463: abstract p. 439, p. 457-458).
- solids - rubber 1.0-4.0 (Roymech, https://roymech.org/Useful_Tables/Tribology/co_of_frict.html, main table).

## Honest ranges and what follows
| geom | current effective μ against the door (max rule) | honest range | basis | current inside? |
|---|---|---|---|---|
| hand housing (`hand_collision`, no friction set: MuJoCo default 1) | 1 | 0.2-0.7 | plastic or metal on glass or steel: ETB rows above (0.2 PE-steel ... 0.7 glass-metal) | no: 1 is 1.4-5 times the range |
| finger bodies (`finger{1,2}_collision`, 1) | 1 | 0.2-1.2 | material unknown: plastic/metal rows (0.2-0.7) or rubber (Franka's own mu 1.13 for the finger links; ETB rubber-rubber 1.16) | yes |
| finger pads (`finger{1,2}_pad_collision`, 2) | 2 | about 1-4 | "rubber tip" (franka_description); rubber on glass/steel 1 to >4 (NBS RP1463), solids-rubber 1-4 (Roymech) | yes |

No source narrows the housing within 0.2-0.7 (its material is not published). So the correction is tested at both ends of
that range: hand μ = 0.2 and hand μ = 0.7. The fingers and pads are not shown to be wrong: kept at their present values.
The correction gives the hand geom `priority="1"` so that its value is used against the door's 1 (MuJoCo, Modeling,
"Contact parameters": "if one of the two geoms has higher priority, its friction coefficients are used. Otherwise ... combined
element-wise according to option/fricmix: maximum (max, the default)"; with higher priority its condim, solref and solimp are
used as well). Harmless changes: the same geom, the same priority, μ = 1.05 and 0.95 (5 % around the current 1). Setting
check: the same priority at μ = 1 (the current value; changes only the knob pairs, μ 100 -> 1, and solref against the stiffer
fixtures).
