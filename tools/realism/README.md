# Realism check: object masses in robosuite

Lists the objects of robosuite's tasks and flags those whose mass is at least 1.5 times outside a real-world range.

```
pip install "mujoco>=3.3,<3.10"   # and robosuite's other dependencies
python tools/realism/realism.py <robosuite checkout> [--seeds N] [--json out.json]
```

The ranges are in [`refs.json`](refs.json), each with its basis and sources. They are estimates (a like product, or a
material density times the object's size), not weighings of these objects. To add or correct one, edit that file.

A flag is a lead, not a finding. It does not show that an episode result would change, or what an object is meant to
be: a milk carton or a can may be meant as empty. Some heavy objects (bins, a stand) are probably heavy on purpose.

An AI agent (Claude) wrote this tool and its reference ranges. No robotics expert has reviewed them.
