# Fix fasten_screws-F01

## case
fasten_screws-R01. Kept part: P1, nuts pass through the threads of their bolts, both free and pushed by the hand, with the shipped GPU contact; the benchmark then counts them as fastened.
BASE no: "(the human's reason, not published)" The case's switch to the CPU is therefore not used: PhysX stays on the GPU in every run of this fix, for this task and every other. The CPU runs of the case are only a reference.

## level
The cause has two parts, separated by measurement (evidence/design_bench.txt, effort_bench.txt, mass_bench.txt):
1. **Contact set-up.** Nut and bolt ask for SDF resolution 1024 and a contact offset of 10 mm (3.3 thread pitches). At 1024 free nuts sink through at every contact offset tried; at 256 (PhysX's own default) with a small offset they do not. Why exactly 1024 fails in the GPU contact code was not found (not the width of the SDF's narrow band). The bolt also names SDF settings but has the approximation `meshSimplification`, so only the nut has an SDF, and PhysX then turns the bolt's triangle normals towards the centre of the nut's SDF (`convexMeshMidphase.cu:1120-1137`, tag 107.3-physx-5.6.1), which is wrong for a tilted nut.
2. **Convergence under the hand.** Per solver iteration a 50 g nut hands on only about 2m/M (5 % for a 2 kg hand) of the momentum pressing on it. At PhysX's default 16 iterations the hand pushes the nut through. More iterations or a larger m help, and the bench shows that they can replace each other: 500 g at 16 iterations hold about as 50 g do at 96 (evidence/mass_bench.txt, effort_bench.txt).

- engine | **tried, did not help, not chosen.** The GPU contact reduction drops contacts deeper than the patch that swallows them; the check against it is commented out (`convexMeshMidphase.cu:798-804`). The GPU library was built from source with that check on (evidence/engine_E1.patch, engine_build.diff; scripts/build_engine.sh, build_sdk.sh, engine_bench_build.sh) and compared with the stock kernel in a standalone PhysX program (scripts/engine_bench.cpp): 83 of 144 pushed nuts pass with either. Lost contacts are thus not why pushed nuts pass. That library could not be loaded into Isaac Sim: the shipped binary (107.3.26) is newer than the newest published source (107.3.24) and the data layouts differ. PhysX has a scaling of mass per contact pair ("local mass modification", contact modification callback, [Advanced Collision Detection](https://nvidia-omniverse.github.io/PhysX/physx/5.4.1/docs/AdvancedCollisionDetection.html)), which would limit the scaling to the pair nut-bolt; it is a C++ callback, and neither the Python bindings nor the USD schema of Isaac Sim's omni.physx (107.3.26, searched) name it. Scaling the mass of the body, as done here, is the nearest thing that can be set from RoboDojo.
- simulator core | **chosen.** RoboDojo builds every object and drives every step: it can correct the set-up where an asset asks for more than the GPU contact handles, and scale the mass the solver uses only while a part is at its counterpart.
- model defaults (the asset files) | not enough. They are in a separate dataset. An iteration count there is on all the time and for the whole scene: 64 iterations cost +26 % wall time (evidence/design_timing.txt); a larger mass there would make the nut heavy in every grasp and hand-over.
- special case (a setting for this task) | not acceptable: any new task with the same parts would have the bug again.

## patch
Branch `pjl/fasten_screws-F01` in `pjl/fixes/runs/upstream`, commit 1990c0f5fb6732a6014b45061a3685594e11a4b0, based on the pinned commit c178b386181aba4caeed02c4b64d7df7d8401a38. It replaces the first round's commit f916d67 (iteration counts of 32 and 96 by gripper pull and nut tilt; kept in runs/first_round/).
1. `configure_fine_sdf_colliders`: colliders with an authored SDF resolution above PhysX's default 256 get resolution 256, approximation `sdf` and a contact offset of 2 mm (unchanged from the first round).
2. `EngagedParts`: every 10th physics step (once per control step), for each movable part with such a collider that is within 20 mm of a fixed part with such a collider: the solver uses 5 times its mass and inertia. While a tool within 50 mm of it also pushes hard (its joint targets want the tool point more than 2 mm away from where it is), and for one more check, it asks for 64 position iterations. Everywhere else: its own mass and PhysX's 16.
```diff
diff --git a/env/environment/task_env.py b/env/environment/task_env.py
index ed18761..e9ad4b8 100644
--- a/env/environment/task_env.py
+++ b/env/environment/task_env.py
@@ -5,6 +5,7 @@ from env.camera_manager.camera_manager import CameraManager
 from env.environment.base_env import BaseEnv
 from env.robot_manager.control_manager import ControlSeq
 from env.robot_manager.robot_manager import RobotManager
+from env.scene_manager.engaged_parts import EngagedParts
 from env.scene_manager.scene_manager import SceneManager
 
 
@@ -46,6 +47,7 @@ class TaskEnv(BaseEnv):
             task_config=config.task_env,
         )
 
+        self.engaged_parts = EngagedParts(self.scene_manager, self.robot_manager)
         self.robot_manager._load_camera_cfg(config.camera)
         self.capture_config = config.camera
         self.camera_config = config.camera
@@ -112,6 +114,7 @@ class TaskEnv(BaseEnv):
             self.placement_monitor.end_action()
 
     def sim_step(self, render: bool = True):
+        self.engaged_parts.update()
         if self.contact_monitor is not None:
             self.contact_monitor.capture_pre_step()
         return super().sim_step(render=render)
diff --git a/env/robot_manager/robot_manager.py b/env/robot_manager/robot_manager.py
index 11b552c..992275d 100644
--- a/env/robot_manager/robot_manager.py
+++ b/env/robot_manager/robot_manager.py
@@ -169,6 +169,34 @@ class RobotManager:
                 results[env_idx] = None
         return results
 
+    def get_tool_points(self, env_idx):
+        """World positions of the tool points of all end effectors, shape (n, 3), in the order of ``robot_list``."""
+        points = []
+        for robot, key in zip(self.robot_list, self.robot_key):
+            pose = key.data.body_link_pose_w[env_idx, key.body_names.index(robot.ee_link_name)].cpu().numpy()
+            points.append(pose[:3] + robot.gripper_bias * t3d.quaternions.quat2mat(pose[3:])[:, 0])
+        return np.array(points)
+
+    def get_tool_pull(self, env_idx, tool_idx, tool_point):
+        """How far (m) the joint targets want a tool point from where it is: what the tool presses on holds it back.
+
+        0 for a gripper that is commanded fully open.
+        """
+        robot, key = self.robot_list[tool_idx], self.robot_key[tool_idx]
+        if robot.ee_type == "gripper":
+            low, high = robot.gripper_scale
+            command = self.control_manager.get_last_commanded_gripper(env_idx, self.process_name(robot.gripper_name))
+            fully_open = high if robot.gripper_move["sign"] == 1 else low
+            if command is None or abs(command - fully_open) < 0.05 * (high - low):
+                return 0.0
+        body_idx = key.body_names.index(robot.ee_link_name)
+        # the Jacobian leaves out a fixed root; for a free one its first six columns are the root's motion
+        jacobian = key.root_physx_view.get_jacobians()[env_idx, body_idx - int(key.is_fixed_base)]
+        joint_error = (key.data.joint_pos_target - key.data.joint_pos)[env_idx]
+        motion = (jacobian[:, -joint_error.shape[0] :] @ joint_error).cpu().numpy()
+        offset = tool_point - key.data.body_com_pos_w[env_idx, body_idx].cpu().numpy()
+        return np.linalg.norm(motion[:3] + np.cross(motion[3:], offset))
+
     def get_joint(self, robot, env_idx_list=None):
         if env_idx_list is None:
             env_idx_list = list(range(self.num_envs))
diff --git a/env/scene_manager/engaged_parts.py b/env/scene_manager/engaged_parts.py
new file mode 100644
index 0000000..76b447f
--- /dev/null
+++ b/env/scene_manager/engaged_parts.py
@@ -0,0 +1,96 @@
+"""Keep light, finely shaped parts from being pushed through each other, e.g. a nut through the thread of its bolt.
+
+In every solver iteration a light part passes on only a small share of the momentum of the arm that presses on it (about
+2 m / M): at PhysX's default 16 iterations a 50 g nut is pushed over the thread.  Two things raise that share:
+
+- a heavier part.  It costs nothing, and the motion of a rigid part under gravity against fixed ones does not depend on
+  its mass.  The solver therefore uses a larger mass while, and only while, a part is at a fixed one that it can engage.
+  The scale is kept moderate: too heavy a nut jams in the thread and slips in the gripper that turns it.
+- more iterations.  The GPU solver applies the highest count of all awake bodies to the whole scene, so they are requested
+  only while a tool also pushes hard there, which is rare.
+"""
+
+import numpy as np
+from pxr import Gf, Usd, UsdGeom
+
+from env.scene_manager.contact_monitor import to_numpy
+from env.scene_manager.objects.rigid import DEFAULT_POSITION_ITERATIONS, RigidObject
+
+ENGAGED_MASS_SCALE = 5.0  # with 10, a gripper needs more turns to screw a nut on; with 20, it does not get it on
+SHOVED_POSITION_ITERATIONS = 64
+HARD_PULL = (
+    0.002  # m, from a tool point to where the joint targets want it: turning a nut stays below, a shove is above
+)
+CLEARANCE = 0.02  # m, between the outlines of the two parts: a hand sets a nut down with 0.5 m/s, 20 mm per update
+TOOL_REACH = 0.05  # m, from a tool point to the center of the part it can push
+UPDATE_INTERVAL = 10  # physics steps
+HOLD_UPDATES = 2  # updates for which the iterations stay on, the one that sees the shove included
+
+
+class EngagedParts:
+    def __init__(self, scene_manager, robot_manager):
+        self.scene_manager = scene_manager
+        self.robot_manager = robot_manager
+        self._steps = 0
+
+    def update(self):
+        """Set solver mass and iterations of every movable part with a fine SDF; call before every physics step."""
+        self._steps += 1
+        if self._steps % UPDATE_INTERVAL:
+            return
+        for env_idx in range(self.scene_manager.num_envs):
+            # the "rigid" collection also holds DynamicObjects, whose assets are left untouched
+            parts = [
+                obj for obj in self._objects("rigid", env_idx) if isinstance(obj, RigidObject) and obj.has_fine_sdf
+            ]
+            if not parts:
+                continue
+            bounds = [_world_bound(obj) for obj in self._objects("geometry", env_idx) if obj.has_fine_sdf]
+            for part in parts:
+                center, radius = _center_and_radius(part)
+                near = any(
+                    np.linalg.norm(np.clip(center, low, high) - center) < radius + CLEARANCE for low, high in bounds
+                )
+                part.set_solver_mass_scale(ENGAGED_MASS_SCALE if near else 1.0)
+                if near and self._is_shoved(env_idx, center):
+                    part.shoved_until = self._steps + HOLD_UPDATES * UPDATE_INTERVAL
+                shoved = self._steps < part.shoved_until
+                part.set_position_iterations(SHOVED_POSITION_ITERATIONS if shoved else DEFAULT_POSITION_ITERATIONS)
+
+    def _is_shoved(self, env_idx, center):
+        return any(
+            np.linalg.norm(tool - center) < TOOL_REACH
+            and self.robot_manager.get_tool_pull(env_idx, i, tool) > HARD_PULL
+            for i, tool in enumerate(self.robot_manager.get_tool_points(env_idx))
+        )
+
+    def _objects(self, object_type, env_idx):
+        return self.scene_manager._get_object_collections_by_type(object_type)[object_type][env_idx].values()
+
+
+def _local_box(obj):
+    """Bounding box in the frame of the object's prim, before its scale."""
+    if getattr(obj, "_sdf_local_box", None) is None:
+        cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.render])
+        prim = obj.stage.GetPrimAtPath(obj._prim_path)
+        obj._sdf_local_box = cache.ComputeUntransformedBound(prim).ComputeAlignedRange()
+    return obj._sdf_local_box
+
+
+def _world_bound(obj):
+    """Lowest and highest corner of an object that physics does not move."""
+    prim = obj.stage.GetPrimAtPath(obj._prim_path)
+    transform = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
+    bound = Gf.BBox3d(_local_box(obj), transform).ComputeAlignedRange()
+    return np.array(bound.GetMin()), np.array(bound.GetMax())
+
+
+def _center_and_radius(obj):
+    """Center of a rigid body in the world, and half of its shortest side."""
+    if getattr(obj, "_sdf_center_and_radius", None) is None:
+        box, scale = _local_box(obj), np.array([float(value) for value in obj.scale])
+        center = np.array(box.GetMidpoint()) * scale
+        obj._sdf_center_and_radius = Gf.Vec3d(*center.tolist()), np.min(np.array(box.GetSize()) * scale) / 2
+    center, radius = obj._sdf_center_and_radius
+    position, (w, x, y, z) = (to_numpy(value).tolist() for value in obj.get_world_pose())
+    return position + np.array(Gf.Quatd(w, x, y, z).Transform(center)), radius
diff --git a/env/scene_manager/objects/geometry.py b/env/scene_manager/objects/geometry.py
index f6753bf..18fbeb4 100644
--- a/env/scene_manager/objects/geometry.py
+++ b/env/scene_manager/objects/geometry.py
@@ -16,6 +16,7 @@ from pxr import Sdf, UsdGeom, UsdPhysics, UsdShade
 import torch
 
 from env.scene_manager.objects.physics_utils import (
+    configure_fine_sdf_colliders,
     enable_collision_tree,
     enable_contact_report,
     set_kinematic_body,
@@ -113,6 +114,7 @@ class GeometryObject(SingleGeometryPrim):
         )
         self._remove_rigid_body_if_exists(prim_path)
         self._apply_physics_config(prim, collision=collision)
+        self.has_fine_sdf = configure_fine_sdf_colliders(prim)
         self.color_material_path = None
         self._current_color = self.visual_config.get("color", None)
         if self._current_color is not None:
diff --git a/env/scene_manager/objects/physics_utils.py b/env/scene_manager/objects/physics_utils.py
index 54d114c..5959f92 100644
--- a/env/scene_manager/objects/physics_utils.py
+++ b/env/scene_manager/objects/physics_utils.py
@@ -16,6 +16,9 @@ Supported ``physics`` keys:
 
 from pxr import PhysxSchema, Usd, UsdPhysics
 
+DEFAULT_SDF_RESOLUTION = 256  # PhysX's own default
+FINE_SDF_CONTACT_OFFSET = 0.002  # m; 1 mm misses contacts of a nut that is pushed abruptly
+
 
 def get_or_apply_api(prim, api_cls):
     """Return an existing USD/PhysX schema API on ``prim``, applying it if absent."""
@@ -36,6 +39,31 @@ def enable_collision_tree(root_prim):
         UsdPhysics.CollisionAPI(prim).CreateCollisionEnabledAttr().Set(True)
 
 
+def configure_fine_sdf_colliders(root_prim):
+    """Give SDF colliders finer than the PhysX default a shape and contact offset the GPU solver can hold.
+
+    ``factory_nut`` and ``factory_bolt`` ask for resolution 1024 and a contact offset of 10 mm, more than three
+    thread pitches, and nuts sink through the thread under their own weight.  The bolt also names the SDF settings
+    but not the SDF approximation; with an SDF on one side only, PhysX takes contact normals from the triangles of
+    the other side and turns them towards the center of the SDF, which is wrong for a tilted nut in a thread.
+
+    Returns:
+        True if ``root_prim`` has such a collider.
+    """
+    found = False
+    for prim in iter_collider_prims(root_prim):
+        if not prim.HasAPI(PhysxSchema.PhysxSDFMeshCollisionAPI):
+            continue
+        resolution = PhysxSchema.PhysxSDFMeshCollisionAPI(prim).GetSdfResolutionAttr()
+        if not resolution.HasAuthoredValue() or resolution.Get() <= DEFAULT_SDF_RESOLUTION:
+            continue
+        found = True
+        resolution.Set(DEFAULT_SDF_RESOLUTION)
+        get_or_apply_api(prim, UsdPhysics.MeshCollisionAPI).CreateApproximationAttr().Set(PhysxSchema.Tokens.sdf)
+        get_or_apply_api(prim, PhysxSchema.PhysxCollisionAPI).CreateContactOffsetAttr().Set(FINE_SDF_CONTACT_OFFSET)
+    return found
+
+
 def disable_nested_rigid_bodies(root_prim):
     """Disable and remove redundant ``RigidBodyAPI`` schemas on descendants of ``root_prim``.
 
diff --git a/env/scene_manager/objects/rigid.py b/env/scene_manager/objects/rigid.py
index 55d70bd..0366eec 100644
--- a/env/scene_manager/objects/rigid.py
+++ b/env/scene_manager/objects/rigid.py
@@ -8,13 +8,14 @@ from isaacsim.core.utils.string import find_unique_string_name
 import numpy as np
 from omegaconf import DictConfig
 import omni.usd
-from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade
+from pxr import Gf, PhysxSchema, Sdf, Usd, UsdGeom, UsdPhysics, UsdShade
 from scipy.spatial import ConvexHull, QhullError
 import torch
 
 from env.scene_manager.layout_manager import LayoutManager
 from env.scene_manager.objects.physics_material import PhysicsMaterial
 from env.scene_manager.objects.physics_utils import (
+    configure_fine_sdf_colliders,
     disable_nested_rigid_bodies,
     enable_collision_tree,
     enable_contact_report,
@@ -24,6 +25,7 @@ from env.scene_manager.objects.physics_utils import (
 
 MIN_RIGID_MASS = 0.05
 MAX_RIGID_MASS = 0.5
+DEFAULT_POSITION_ITERATIONS = 16  # PhysX's own default
 
 
 class RigidObject(SingleRigidPrim, SingleGeometryPrim):
@@ -142,6 +144,10 @@ class RigidObject(SingleRigidPrim, SingleGeometryPrim):
         if collision:
             enable_collision_tree(prim)
 
+        self.has_fine_sdf = configure_fine_sdf_colliders(prim)
+        self._solver_mass_scale = None
+        self._position_iterations = DEFAULT_POSITION_ITERATIONS
+        self.shoved_until = 0
         disable_nested_rigid_bodies(prim)
         SingleRigidPrim.__init__(
             self,
@@ -483,6 +489,25 @@ class RigidObject(SingleRigidPrim, SingleGeometryPrim):
                 angular_velocity=self._default_angular_velocity,
             )
 
+    def set_solver_mass_scale(self, scale: float) -> None:
+        """Scale the mass and inertia the solver uses; ``self.mass`` stays the mass of the object."""
+        view = getattr(self, "_rigid_prim_view", None)
+        if scale == self._solver_mass_scale or view is None or not view.is_physics_handle_valid():
+            return
+        masses = view.get_masses()
+        ratio = self.mass * scale / float(masses[0])
+        view.set_masses(masses * ratio)
+        view.set_inertias(view.get_inertias() * ratio)
+        self._solver_mass_scale = scale
+
+    def set_position_iterations(self, count: int) -> None:
+        """Set how many solver position iterations this body asks for; the GPU solver gives them to the whole scene."""
+        if count == self._position_iterations:
+            return
+        body_api = get_or_apply_api(self.stage.GetPrimAtPath(self._prim_path), PhysxSchema.PhysxRigidBodyAPI)
+        body_api.CreateSolverPositionIterationCountAttr().Set(count)
+        self._position_iterations = count
+
     def set_mass(self, mass: float) -> None:
         """Set mass and scale inertia consistently for this rigid body."""
         mass = self._clamp_mass(mass)
@@ -526,6 +551,7 @@ class RigidObject(SingleRigidPrim, SingleGeometryPrim):
             mass_api.CreateDiagonalInertiaAttr().Set(target_diagonal_inertia)
             mass_api.CreatePrincipalAxesAttr().Set(target_principal_axes)
         self.mass = mass
+        self._solver_mass_scale = None
         self._mass_inertia_synced = True
 
     @staticmethod
@@ -556,6 +582,7 @@ class RigidObject(SingleRigidPrim, SingleGeometryPrim):
         self.physics_sim_view = SimulationManager.get_physics_sim_view()
         super().initialize(physics_sim_view=self.physics_sim_view)
         self._sync_mass_properties()
+        self._solver_mass_scale = None  # the handle is new, and its mass comes from USD
 
     def _apply_default_velocities(self):
         """Re-apply default linear/angular velocity if configured."""
```

## upstream_status
Upstream head at fix time: the pinned commit c178b386181aba4caeed02c4b64d7df7d8401a38 (`sim/tools/upstream`: not moved). No issue or PR on nuts passing threads. Searched RoboDojo (nut, bolt, thread, screw, fasten, penetration, SDF, contact, iterations) and NVIDIA-Omniverse/PhysX. Near, but different: issue #53 / PR #67 (text of fasten_screws), PR #107 (contacts lost at reset in CUDA mode).

## tests
`python3 pjl/suite.py --repo pjl/fixes/runs/upstream --rev pjl/fasten_screws-F01 --against c178b386181aba4caeed02c4b64d7df7d8401a38 --py $PY`: it stops with "pytest itself failed", because pytest finds nothing: its log says "no tests ran". RoboDojo has no test suite, so none was added. ruff 0.11.7 (the project's pin): the 6 changed files pass check and format.

## generality
**Condition for the contact set-up.** A collider with `PhysxSDFMeshCollisionAPI` and an authored resolution above 256: read from the asset, no name of a task or object. Survey of all 544 benchmark objects (scripts/survey_assets.py, evidence/survey_assets.txt): true for `Rigid/factory_nut` (5) and `Geometry/factory_bolt` (5) only, i.e. for fasten_screws. Of the other 151 colliders that name an SDF, 150 keep the default resolution and one uses 64.
**Condition for mass and iterations.** Such a part, movable, with its centre within half its shortest side + 20 mm of the outline of a fixed part of the same kind (mass), and a tool that pushes hard there (iterations). It uses outlines, poses, joint targets and the Jacobian, for any robot of RoboDojo, fixed or free base. The 2 mm are in units of drive deflection and were set on the ARX X5, the only robot of this scene: turning a nut pulls 0.5-1.4 mm, shoves 3 mm and more (scripts/pull_share.py); a robot with much stiffer drives would need a smaller value. The first round's tilt rule and its middle level of 32 iterations are gone.
**Object classes the new code can meet.** `configure_fine_sdf_colliders` runs in the constructors of `RigidObject` and `GeometryObject`. `EngagedParts.update` walks two registries: "rigid", which holds `RigidObject` **and `DynamicObject`** (scene_manager.py, `register_scene_object`), and "geometry", which holds `GeometryObject` only. `DynamicObject` (the conveyors) "keeps the asset untouched" by its own docstring and has no `has_fine_sdf`; it is left out with `isinstance(obj, RigidObject)`. Articulations, garments and fluids are in other registries and never met.
**Where it is false nothing changes:** no attribute is written, no pose read, no mass set (evidence/other_tasks.txt; stock and fixed exports side by side, layout 0, 150 control steps, objects dropped and pushed by a recorded arm motion):

| task | stock | fixed | objects |
|---|---|---|---|
| match_and_pick_from_conveyor | 9613e0f60a0cc722 | 9613e0f60a0cc722 | 5, `DynamicObject` among them |
| insert_key | 2b35169d0ab860e7 | 2b35169d0ab860e7 | 1 |
| plug_in_charger | b85f62ed9c5c66bb | b85f62ed9c5c66bb | 2 |
| push_T (ends after 1 step) | 6a30062432857198 | 6a30062432857198 | 1 |

`pick_from_conveyor_by_image` is not bit-identical from run to run in RoboDojo itself: of 3 stock runs two have the hash 7dfdcf31c950aeb2 and one 903b69e974a56a20; of 4 fixed runs three have 7dfdcf31c950aeb2 and one 4fe27a520f0a5327. So the fix can give exactly the stock states, and the spread is the task's own.
**Several environments, resets.** Masses are set per environment. With two environments and three resets the nuts have 0.05 kg after each reset, and only the nut put on a bolt has 0.25 kg (scripts/reset_run.py, evidence/reset_masses.txt).
**Not covered:** a movable part on a movable counterpart (a bolt held in the other gripper): the contact set-up applies, the mass scaling does not. No benchmark object is such a counterpart. **Not tested:** tensors on CUDA, other robots, new parts with fine SDFs.

## cost
`scripts/cost_call.sh` = `python3 pjl/cost.py --out .../runs/cost2 --warmup 0 --fix .../fix.diff --env replay=... --env replay_4_envs=... --env own_controller=... --env insert_key=...`, alone on the machine, finished:

**`pass: run time +1.1 % (98 % interval -0.7 to +3.7 %, limit 5 %) over 4 environments, 40 runs`**

That verdict includes insert_key, a task without nuts. So the same tool was run again, with fresh runs, on **fasten_screws alone** (`scripts/cost_call_nuts.sh`): pooled **+1.7 % (+0.2 to +4.2 %), below the limit**. It then took more pairs for the 4 environments; I stopped it there after 10 of them, to leave time for the review, so it printed no line of its own. Values of its saved pairs, read with its own rule (evidence/cost.md):

| environment | run 1: pairs, difference (98 % interval) | run 2: pairs, difference (98 % interval) | both: pairs, difference (98 % interval) | first round |
|---|---|---|---|---|
| replay, 1 environment, 640 steps | 5, +1.1 % (-8.5 to +5.7) | 4, +0.8 % (-1.4 to +1.4) | 9, +1.1 % (-5.7 to +1.4) | +6.0 % (+3.8 to +8.8; Reviewer) |
| **replay, 4 environments, 300 steps** | 5, +1.9 % (-2.0 to +7.3) | 10, **+3.5 % (+1.6 to +5.5)** | 15, +3.0 % (+1.1 to +4.4) | +16.3 % (+13.2 to +18.4; Reviewer) |
| own controller, 500 steps | 5, +2.1 % (-0.5 to +9.4) | 4, +1.4 % (-3.0 to +9.8) | 9, +2.0 % (-0.5 to +9.4) | +1.3 % (-0.9 to +5.0) |
| insert_key (no nuts) | 5, -0.3 % (-7.2 to +5.3) | not run | | -0.1 % |

**The layouts that were dear in the first round**, replay, run 1 / run 2: layout 3 +5.7 / -1.4 % (first round +20 %), layout 4 +1.1 / +1.3 % (+24 %), layout 47 +1.2 / +1.4 % (+13 %). The replays with 1 environment used layouts 3, 4, 47, 0 and 8 only (0 and 8 became 6 and 9 % cheaper in run 1, 0 stayed at +0.2 % in run 2). Of the ten groups of 4 environments (layouts 0, 3, 4, 8, 42-47) six contain at least one of the dear layouts.

**Open, by name.** No environment is `fail`.
- `replay_4_envs` is **open** in run 2: +1.6 to +5.5 %. Both runs together would put it below the limit (+1.1 to +4.4 %); that is my pooling of two calls, not a verdict of cost.py.
- `own_controller` is **open**: -0.5 to +9.4 % over both runs. cost.py did not list it, because its median is below half the limit. Its seed 3 is dear each time (+5.7 and +9.8 %), seed 0 only once (+9.4 and -3.0 %).
- `insert_key` has identical physics in both versions and still spreads from -7.2 to +5.3 %: this is the noise of a single pair. The first pair of run 1 was cold (no warm-up), which favours the fix.

**Without start-up it costs more.** These times contain about 35-45 s of start-up, which a long run spreads over more steps. Per control step alone, 4 environments cost **+5.8 %** in the median (15 pairs, -2.4 to +13.0 %; first round +19 to +23 %), so a long evaluation with several environments can end slightly above 5 %. With 1 environment the episode alone takes +0.6 % (replay, 9 pairs) and +2.5 % (own controller, 9 pairs; seed 3: +13 and +16 %). More than 4 environments were not timed. The share of time with 64 iterations should grow with their number, because one shoved nut sets the count for the whole scene (10-17 % of the steps with 4 environments).

**Why there is a cost, and why it is this small.** The scaled mass adds no iterations. What remains is the 64 iterations while a tool shoves a nut, and the check itself (3.0-3.5 ms of about 235 ms per step with 4 environments). Cheaper designs were tried and lost the correction or the screwing: mass alone at x10 slips, at x20 the nut is no longer screwed on (evidence/tradeoff.md).
Peak memory with 1 environment is 0.4 GB lower (6.6 -> 6.2 GB), because the SDFs are coarser; insert_key is unchanged. With 4 environments it was not recorded.

## correctness
**Key measurement** (layout 8, nut 0, released at 6.97 s, then free for 0.78 s; evidence/drop.txt): as shipped it sinks 6.88 mm while turning -14 deg; with the fix it stays (0.00 mm, -0.1 deg). The largest sum of normal forces on the bolt falls from 5012 to 34 N.
**Replays of nine layouts** (evidence/final_replays.md, scripts/replay_tables.sh; a slip is a descent of at least 2 mm more than the turning explains within 0.2 s; no PhysX error in any run):

| layouts | slips as shipped | slips fixed | "fastened" as shipped | "fastened" fixed |
|---|---|---|---|---|
| 39, 40, 41, 43, 44: not used in the design runs of this round | 11 | 1 | 9 | 2 |
| 8, 36, 37, 38: used while choosing the design | 23 | 5 | 12 | 4 |
| all nine | 34 | 6 | 21 | 6 |

Slip while pushed with more than 20 N: 102.5 -> -0.2 mm (5.8 and 7.0 s of such pushes). The first round's dearer fix had 3 slips and 3 nuts fastened on the same nine layouts: **this round gives up part of the correction for the run time** (evidence/tradeoff.md). As shipped and fixed runs diverge after the first slip, so the counts are not at equal exposure.
**Real screwing still works.** Own controller, seeds 34 and 35: the nut is screwed on in both versions; 538 -> 588 and 677 -> 677 control steps, 8 -> 9 and 9 -> 9 turns of the gripper (runs/own2, own6.txt).
**Bench** (nut and bolt alone, seeds 601-606; evidence/mass_bench.txt), nuts that pass, shipped -> fixed: free 10 -> 1 of 288; dropped 12 -> 1 of 144; a ramped 2 kg hand of 10-320 N at 16 iterations 116 -> 1 of 144; an abrupt push of 20-320 N at 16 iterations 83 -> 19 of 120, and with the 64 iterations that a hard push gets in the scene (40-320 N) 73 -> 0 of 96; the hand of 40-320 N at 64 iterations 94 -> 0 of 96.

**What the scaling changes, and why it is acceptable.** While a nut is within 20 mm of a bolt the solver sees 0.25 kg instead of 0.05 kg, with the inertia scaled alike. PhysX documents such a scaling as making the body "behav[e] like a body that is either heavier or lighter" (Advanced Collision Detection, saved in runs/sources/). Resting on, sliding along or falling onto a *fixed* bolt does not depend on the mass, because gravity, contact and friction forces all scale with it. What does change is the contact with the robot: the nut weighs 2.5 N instead of 0.5 N in the gripper, and the torque needed to turn it against thread friction is five times larger. Seen: one of two seeds needed one turn more; in the screwing bench with its weak torque drive 5 of 24 nuts are screwed on instead of 16. `self.mass` and the USD keep 0.05 kg, and the scale goes back to 1 when the nut leaves the bolt or is reset (evidence/reset_masses.txt).

**What is left, plainly.**
- **A tilted nut can still slip without a hard push.** Layout 36, nut 1: 6.3 mm at t = 42.62 s, tilt 16-25 deg, downward push at most 2 N. Layout 41, nut 2 (tilt 27 deg, 5.7 mm) and layout 38, nuts 0 and 2 (tilt 29 and 24 deg, 4.1 and 4.4 mm): no finger touches them. The nut is wedged across the thread, bolt forces reach 24 to 40 kN, and it works itself down. The mass cannot help there, because motion against a fixed part does not depend on it. The first round's fix had such a slip too (layout 8, 3.7 mm at t = 8.21 s, tilt 13-19 deg, at most 2 N; found by the Reviewer), but fewer.
- **Hard shoves on a tilted nut.** Layout 8, nut 1: 4.5 mm under 368 N at 17-27 deg, and 2.6 mm more just after the release.
- **Nuts can therefore still be counted as fastened without being screwed on.** Six are counted in the nine layouts: 8 (1), 36 (1), 38 (2), 41 (2). Five of them slipped; the sixth (layout 41, nut 0) turned 729 deg, which explains 6.1 of its 8.0 mm.
- A push that does not come from a robot's tool gets the mass but not the iterations.
- The nut's thread pitch is about 2 % off the bolt's: a fault of the asset, not touched. It makes the thread jam from about 7.5 mm on.

## interactions
No fix is approved yet, so `current.diff` equals `fix.diff`, and the numbers above are those of the new current version.

## video
evidence/key.mp4 (made with this fix; layout 8, nut 0, 6.6-7.8 s, 5x slower, as is | fixed): the released nut drops down the thread as is and stays on the first turn with the fix.
`sim/tools/video.py pjl/cases/fasten_screws-R01/runs/as_is pjl/fixes/fasten_screws-F01/runs/final4/r_fix-8 --out pjl/fixes/fasten_screws-F01/evidence/key.mp4 --cam nut0 --t0 6.6 --t1 7.8 --slow 5 --labels "as is" "fixed"` (PJL_CHROME: the browser under the case's runs/browser). In numbers: `evidence/drop.txt`.

## balance
The contact set-up alone only stops free nuts; at 16 iterations the hand still pushes a 50 g nut through (evidence/mass_bench.txt). Two means together hold pushed nuts; each alone was tried in the scene (evidence/tradeoff.md):
- mass alone: x10 still slips under shoves of 430-613 N; x20 holds those, but the own controller no longer gets the nut on (8.3 and 8.1 mm after 13 and 11 turns), because the thread jams and the jam's force grows with the mass;
- iterations alone (first round): +16.3 % with several environments.

The numbers in the code and their need:
- scale 5: x10 with 32 iterations on hard pulls needs 11 turns instead of 8 and 9, x5 needs 9 and 9;
- 64 iterations: 250 g at 16 iterations still pass 19 of 120 abrupt pushes, at 64 none of 96. Values between were not tried;
- pull 2 mm: turning a nut pulls 0.5-1.4 mm, shoves 3 mm and more;
- hold of 2 checks: 4 checks raise the share of the time with 64 iterations from 9-10 % to 12-15 % (4 environments);
- clearance 20 mm: at 3 mm a nut set down with 0.5 m/s met the bolt before the check saw it (layout 4);
- tool reach 50 mm: chosen from the size of nut and gripper, not varied;
- one check per control step: it costs about 0.7 ms per environment; in every physics step it would be ten times that.

**Dropped since the first round:** the tilt rule, the 32-iteration level and the step-wise decay. **Traded away:** the true weight of the nut in the gripper near a bolt, and part of the hold on wedged nuts, which the tilt rule gave at a cost the limit does not allow.

## pr_text
[Env] fix: keep nuts on the threads of their bolts

## Summary

In `fasten_screws`, nuts pass through the threads of their bolts: a released nut sinks down the thread without turning, and a gripper can push one straight down. Such nuts are then counted as fastened. Two things cause this on the GPU:

1. `factory_nut` and `factory_bolt` ask for an SDF resolution of 1024 and a 10 mm contact offset (more than three thread pitches), and the bolt has an SDF API but no SDF approximation. Free nuts slip through with these settings.
2. With 16 position iterations, a 50 g nut passes on only a small part of the arm's push within a step, so the arm pushes it over the thread.

This PR

- gives colliders whose authored SDF resolution is above PhysX's default (256) that default, an SDF on both parts and a 2 mm contact offset. Of the benchmark's assets, only the nuts and bolts match;
- lets the solver use five times the mass and inertia of such a part while it is within 20 mm of a fixed one of the same kind. This adds no iterations. The mass in the asset and `obj.mass` stay as they are;
- raises the position iterations of that part from 16 to 64 while a gripper also pushes hard on it. The GPU solver applies the highest count to the whole scene, so this is kept to those moments.

Physics stays on the GPU, and no global default changes. Tasks without such parts are unchanged: `insert_key`, `plug_in_charger`, `push_T` and `match_and_pick_from_conveyor` gave bit-identical states. `pick_from_conveyor_by_image` is not repeatable from run to run, with or without this PR, so it could not be compared this way.

Replaying recorded arm motions on nine layouts, before and after:

| | before | after |
|---|---|---|
| slips over a thread (at least 2 mm) | 34 | 6 |
| nuts counted as fastened | 21 | 6 |

Four of the nine layouts were also used to choose the design; on the other five, slips went from 11 to 1. A scripted controller that really screws the nut on still succeeds on both seeds tried (538 -> 588 and 677 -> 677 control steps).

**Run time of `fasten_screws`:** about +1 % with one environment (median of 9 pairs of replayed episodes) and about +3 % with four (15 pairs, 98 % interval +1 to +4 %), start-up included. Without start-up, four environments cost about +6 % per control step. Single episodes vary more: one seed of the scripted controller cost +6 to +10 %. More than four environments were not timed; the cost may grow with their number, since one pushed nut raises the iterations of the whole scene.

**Known limits**

- A tilted nut that is wedged across the thread can still slip, also when nothing pushes hard on it: in one replay a nut tilted by 16-25 degrees slipped 6.3 mm under at most 2 N, and in two others nuts slipped with no gripper touching them. A hard shove on a tilted nut can also still push it down (4.5 mm under 368 N).
- So nuts can still be counted as fastened without being screwed on. Of the six counted after the change, five had slipped.
- Near a bolt the nut is five times heavier in the gripper (2.5 N instead of 0.5 N) and needs five times the torque to turn against thread friction.
- The push threshold (2 mm of joint-target deflection at the tool) was set on the ARX X5. CUDA tensors and other robots were not tested.

## Related issues

N/A

## Type of change

- [x] Bug fix (non-breaking)
- [ ] New feature (non-breaking)
- [ ] Refactor (no intended behavior change)
- [ ] Docs / scripts / Docker / infra
- [ ] Breaking change _(describe migration impact in Summary)_

## How did you test this change?

**Commands**

Own test scripts on `fasten_screws` (arx_x5; layouts 8, 36-41, 43 and 44 with one environment, others for timing and with four environments, and resets with two), and on the five other tasks named above, with and without the change. No `eval_result` was produced: no policy was evaluated.

```bash
ruff check env/environment/task_env.py env/robot_manager/robot_manager.py env/scene_manager/engaged_parts.py env/scene_manager/objects/{geometry,physics_utils,rigid}.py
ruff format --check env/environment/task_env.py env/robot_manager/robot_manager.py env/scene_manager/engaged_parts.py env/scene_manager/objects/{geometry,physics_utils,rigid}.py
```

**Result**

The table above; no PhysX errors in any of these runs.

## Checklist

- [x] Title and commits follow `[Scope] type: description`
- [ ] `pre-commit run --all-files --show-diff-on-failure` passes (only ruff was run, on the changed files)
- [x] No debug leftovers (`print`, `breakpoint`, commented-out code)
- [x] Test section above is filled in
- [x] **Env / eval client:** backward-compatible; the new state (solver mass scale and iteration count of a part) returns to the defaults when the part leaves the bolt and after a reset


## review_answers
1 | Corrected: the new code only looks at `RigidObject`s, so a `DynamicObject` in the "rigid" registry is left out. `match_and_pick_from_conveyor` (layout 0, 150 steps) runs with the stock hash 9613e0f60a0cc722 with and without the fix; `pick_from_conveyor_by_image` runs too, but is not repeatable in itself (stock and fixed share the hash 7dfdcf31c950aeb2). `## generality` names the object classes. | evidence/other_tasks.txt; env/scene_manager/engaged_parts.py `update`; `## generality`
2 | Redesigned: solver mass x5 at a bolt (no added iterations) plus 64 iterations only during hard pushes; tilt rule and 32-iteration level dropped. Finished `cost.py` verdict: pass, +1.1 % (-0.7 to +3.7 %), with layouts 3, 4, 47 and 4 environments in it; fasten_screws alone, fresh runs: +1.7 % (+0.2 to +4.2 %). Layouts 3, 4, 47: +5.7/-1.4, +1.1/+1.3, +1.2/+1.4 %. 4 environments: +3.5 % (+1.6 to +5.5 %), **open**, was +16.3 %; own controller -0.5 to +9.4 %, **open**; none is `fail`. Per control step without start-up, 4 environments cost +5.8 %. The price: 6 slips on nine layouts instead of the first round's 3 (34 as shipped). | evidence/cost.md, cost_pairs.jsonl, cost_nuts_pairs.jsonl; evidence/tradeoff.md; `## cost`
3 | `## cost` and the PR text give the cost of fasten_screws itself, for one and for four environments, and no longer an average over tasks without nuts. The known limits say that a tilted nut can slip without a hard push (2 N, and with no finger touching it) and that nuts can still be counted as fastened through slips (6 in nine layouts, 5 of them had slipped). | `## correctness` "What is left", `## pr_text`; evidence/final_replays.md
