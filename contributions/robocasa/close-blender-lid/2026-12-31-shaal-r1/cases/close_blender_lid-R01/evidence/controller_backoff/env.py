"""Builds RoboCasa's CloseBlenderLid the way the benchmark launches it (robocasa/utils/env_utils.py create_env, which
gym.make("robocasa/CloseBlenderLid", split=..., seed=...) calls), without cameras and rendering."""

from __future__ import annotations

import logging

import yaml

SPLITS = {None: "target", "pretrain": "pretrain"}


def _safe_load(stream):
    """yaml.safe_load with libyaml's parser: the same values, ten times faster."""
    return yaml.load(stream, Loader=yaml.CSafeLoader)


def make_env(seed: int, variant: str | None = None, ep_meta: dict | None = None):
    logging.disable(logging.WARNING)
    yaml.safe_load = _safe_load  # robocasa reads its large asset tables with it at every start
    import robocasa  # noqa: F401  # registers the environments
    import robosuite
    from robosuite.controllers import load_composite_controller_config

    split = SPLITS[variant]
    if split == "target":  # create_env: ten kitchens, layout i with style i
        scenes = {"layout_and_style_ids": list(zip(range(1, 11), range(1, 11))), "layout_ids": None, "style_ids": None}
    else:
        scenes = {"layout_and_style_ids": None, "layout_ids": -2, "style_ids": -2}
    env = robosuite.make(
        env_name="CloseBlenderLid",
        robots="PandaOmron",
        controller_configs=load_composite_controller_config(controller=None, robot="PandaOmron"),
        has_renderer=False,
        has_offscreen_renderer=False,
        use_camera_obs=False,
        ignore_done=True,
        use_object_obs=True,
        seed=seed,
        obj_instance_split=split,
        generative_textures=None,
        randomize_cameras=False,
        translucent_robot=False,
        **scenes,
    )
    if ep_meta is not None:
        env.set_ep_meta(ep_meta)
    env.reset()
    return env
