"""restore_xml.py save|load FILE.xml: save a kitchen's XML with one export, restore it with another, as RoboCasa's playback does; prints nu and the fridge doors' masses."""
import sys, json; sys.path.insert(0, "cases/open_fridge"); import run as R
c = R.seeds()[0]; info = json.loads((R.HERE / "inputs" / f"demo_{c['demo']:03d}.json").read_text()); e = R.make_env(0, info["ep_meta"])
def show(tag):
    m = e.sim.model._model; print(tag, "nu", m.nu, {m.joint(j).name[-20:]: round(float(m.body_subtreemass[m.jnt_bodyid[j]]), 2) for j in range(m.njnt) if m.joint(j).name.endswith("door_joint") and "fridge" in m.joint(j).name})
show("built")
if sys.argv[1] == "save": open(sys.argv[2], "w").write(e.sim.model.get_xml())
else:
    e.reset_from_xml_string(e.edit_model_xml(open(sys.argv[2]).read())); show("restored")
    for _ in range(5): e.step([0.] * e.action_dim)
    print("steps ok")
