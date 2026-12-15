"""
Tests that an object held still in a closed gripper stays still relative to the gripper.

MuJoCo's soft contacts let a grasped object creep at a constant rate under a steady load (here gravity acting off the
grasp axis, since the cube is grasped off-center); ManipulationEnv raises MuJoCo's impratio while a grasp is held,
which removes this creep. The test lifts the cube with a scripted policy, holds it for 3 seconds, and checks that it
turns by less than one degree relative to the gripper, and that the model's own impratio is restored after each step.
"""

import numpy as np

import robosuite as suite


def _rotation_deg(R0, R1):
    return np.degrees(np.arccos(np.clip((np.trace(R0.T @ R1) - 1) / 2, -1, 1)))


def test_grasp_hold():
    env = suite.make(
        "Lift",
        robots="Panda",
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        seed=0,
    )
    env.reset()
    data = env.sim.data
    model_impratio = env.sim.model.opt.impratio
    site = env.robots[0].eef_site_id["right"]
    cube = env.sim.model.body_name2id(env.cube.root_body)
    cube_pos = np.array(data.body_xpos[cube])

    # grasp 1 cm off the cube's center, perpendicular to the closing direction of the fingers
    geoms = env.robots[0].gripper["right"].important_geoms
    left, right = (env.sim.model.geom_name2id(geoms[k][0]) for k in ("left_fingerpad", "right_fingerpad"))
    closing = data.geom_xpos[right] - data.geom_xpos[left]
    offset = 0.01 * np.array([-closing[1], closing[0]]) / np.linalg.norm(closing[:2])
    target = np.r_[cube_pos[:2] + offset, cube_pos[2]]

    def move(goal, grip, seconds):
        for _ in range(int(seconds * env.control_freq)):
            action = np.zeros(env.action_dim)
            action[:3] = np.clip((goal - data.site_xpos[site]) * 20.0, -1, 1)
            action[-1] = grip
            env.step(action)
            assert env.sim.model.opt.impratio == model_impratio

    move(target + [0, 0, 0.1], -1, 2.0)
    move(target, -1, 2.0)
    move(target, 1, 1.5)
    move(target + [0, 0, 0.15], 1, 2.5)
    assert data.body_xpos[cube][2] - cube_pos[2] > 0.1, "cube was not lifted"

    R0 = data.site_xmat[site].reshape(3, 3).T @ data.body_xmat[cube].reshape(3, 3)
    move(target + [0, 0, 0.15], 1, 3.0)
    R1 = data.site_xmat[site].reshape(3, 3).T @ data.body_xmat[cube].reshape(3, 3)
    rotation = _rotation_deg(R0, R1)
    print("held cube rotation relative to the gripper over 3 s: {:.3f} deg".format(rotation))
    assert rotation < 1.0, "held cube turned by {:.2f} deg relative to the gripper".format(rotation)
    env.close()


if __name__ == "__main__":
    test_grasp_hold()
    print("Grasp hold test passed!")
