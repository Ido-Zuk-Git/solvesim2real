# Fix coffee_setup_mug-F01

## case
coffee_setup_mug-R01, one part: every RoboCasa object has a density of 100 kg/m3, so a ceramic mug weighs 15-24 g.
Human's base decision: BASE no (`demo.diff` is a robosuite stand-in hardcoded to obj_main as ceramic; the fix belongs in robocasa at the object or category level). `demo.diff` was not used. The fix is a density per object category in robocasa's own category table.
`ruling.md` lists no `minor:` correction, so `explanation.html` is unchanged.

## level
Cause: `ObjCat` and `MJCFObject` give density 100 when a category names none, no category names one, and `MJCFObject._get_geoms` writes the value over whatever the asset file says. It lives in robocasa's object table, a companion repository.
- engine | none | not an engine fault: MuJoCo multiplies the density it is given by the volume, as documented (https://mujoco.readthedocs.io/en/stable/XMLreference.html, geom `density`)
- simulator core (robosuite) | none | robosuite counts geom group 0 and uses robocasa's number; it has no knowledge of the object
- model defaults: another global number | feasible, rejected | 1000 for all would be more than 2 times off for 63 of the 295 category-registry pairs (bread, crisps, sponges, hollow ware, steel cutlery), against the values of this fix (`evidence/masses.md`). The parameter rule also asks to leave the default alone; it stays 100
- model defaults: density of the material x volume of the visible mesh, computed at load | feasible, rejected | right for the mug (median 0.33 kg), wrong where the artist modelled a hollow object as solid: steel kettles would weigh 9.0 kg (objaverse) and 12.2 kg (lightwheel), pots 6.6 kg (medians from `evidence/survey_before.json`, 7900 kg/m3). It would also need a material per category and mesh code
- model defaults: a mass or density in each asset file | not possible in the repository | the files are a separate download, and `MJCFObject` overwrites their density
- **model defaults: a density per category in `OBJ_CATEGORIES`** | chosen | `ObjCat` already has the parameter `density` and passes it on; `scale`, set the same way, sits beside it. This is where a category's physical properties are declared
- where the mass is lost on a restore | `MJCFObject._get_geoms` | chosen, second commit: it wrote the density also on the visible mesh and the region boxes. They count only when the setting `inertiagrouprange="0 0"` is absent, and the XML that MuJoCo saves does not carry it. The dropped setting also changes bodies that are not objects (`## correctness`); that needs its own change in robosuite's save path and is not part of this fix
- special case | the mug only | rejected: 278 of 295 pairs are more than 2 times off at 100

## patch
Branch `pjl/coffee_setup_mug-F01` in `pjl/fixes/runs/robocasa` (companion), commit 1814ec5005099a0744881de7aa07b6d87e81080c (two commits: ee5bcc4 the densities, 1814ec5 the density of collision geoms only), based on the pinned commit 8471065f52d088a0070d310c0d6ed599d099089e, which is still the upstream head. Author: the git identity of this machine; no tool credit line.
The patch is `send.diff`, what the pull request changes: 191 of 198 categories get a density. 12 of them get one per registry where the same object is modelled hollow in one registry and solid in another; `saucepan` also has one per registry. One key is added to the list of allowed common properties, and the docstring says what the number means. Two list brackets gained a trailing comma from black. In `objects.py`, `MJCFObject` writes the density of the category only on collision geoms (group 0), and 1e-6 on all others.
How the numbers were chosen: `evidence/densities.py` (value and basis of each), written into the file once by `evidence/apply_densities.py`.
```diff
diff --git a/robocasa/models/objects/kitchen_object_utils.py b/robocasa/models/objects/kitchen_object_utils.py
index a4b09e0..9f7f32a 100644
--- a/robocasa/models/objects/kitchen_object_utils.py
+++ b/robocasa/models/objects/kitchen_object_utils.py
@@ -45,7 +45,9 @@ class ObjCat:
 
         solref (tuple): solref values for the object meshes/geoms
 
-        density (float): density of the object meshes/geoms
+        density (float): density of the collision geoms, in kg/m^3. The mass of the object is this times the volume of
+            its collision geoms, which is larger than the volume of the walls for a hollow object (mug, pot): use the
+            mass of a typical real object divided by the volume of the collision geoms.
 
         friction (tuple): friction values for the object meshes/geoms
 
@@ -169,6 +171,7 @@ for (name, kwargs) in OBJ_CATEGORIES.items():
             "is_auxiliary_obj",
             "dishwashable",
             "types",
+            "density",
             "aigen",
             "objaverse",
             "lightwheel",
diff --git a/robocasa/models/objects/kitchen_objects.py b/robocasa/models/objects/kitchen_objects.py
index a6c4e42..56a5c05 100644
--- a/robocasa/models/objects/kitchen_objects.py
+++ b/robocasa/models/objects/kitchen_objects.py
@@ -14,6 +14,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=False,
+        density=850,
         aigen=dict(
             scale=1.0,
         ),
@@ -29,6 +30,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=0.90,
         ),
@@ -47,6 +49,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=600,
         aigen=dict(
             scale=1.2,
         ),
@@ -66,6 +69,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=400,
         aigen=dict(
             scale=1.1,
         ),
@@ -83,6 +87,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=300,
         aigen=dict(
             scale=1.35,
         ),
@@ -100,6 +105,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=950,
         aigen=dict(
             scale=1.10,
         ),
@@ -118,6 +124,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=600,
         aigen=dict(
             scale=[1.25, 1.25, 1.75],
         ),
@@ -136,6 +143,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=[1.25, 1.25, 1.40],
         ),
@@ -152,6 +160,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1200,
         aigen=dict(
             scale=1.30,
         ),
@@ -168,6 +177,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=600,
         aigen=dict(
             scale=1.0,
         ),
@@ -183,6 +193,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.25,
         ),
@@ -196,6 +207,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.30,
         ),
@@ -218,9 +230,11 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=200,
             scale=1.75,
         ),
         objaverse=dict(
+            density=500,
             scale=2.0,
             exclude=[
                 "bowl_21",  # can see through from bottom of bowl
@@ -237,6 +251,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.1,
         ),
@@ -257,6 +272,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=500,
         aigen=dict(
             scale=1.25,
         ),
@@ -279,6 +295,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=300,
         aigen=dict(
             scale=[0.80, 0.80, 1.0],
         ),
@@ -296,6 +313,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=300,
         aigen=dict(
             scale=[0.80, 0.80, 1.0],
             model_folders=["aigen_objs/bread"],
@@ -314,6 +332,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=500,
         aigen=dict(
             scale=1.35,
         ),
@@ -332,6 +351,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=400,
         aigen=dict(
             scale=0.8,
         ),
@@ -350,6 +370,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(),
         objaverse=dict(
             exclude=[
@@ -366,6 +387,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=900,
         aigen=dict(
             scale=1.5,
         ),
@@ -385,6 +407,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.15,
         ),
@@ -403,6 +426,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.25,
         ),
@@ -416,6 +440,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=150,
         aigen=dict(
             scale=1.15,
         ),
@@ -433,6 +458,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1100,
         aigen=dict(
             scale=1.0,
         ),
@@ -467,6 +493,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1250,
         aigen=dict(
             scale=[1.0, 1.0, 1.35],
         ),
@@ -486,6 +513,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.35,
         ),
@@ -505,6 +533,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.35,
             model_folders=["aigen_objs/condiment"],
@@ -522,6 +551,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=900,
         aigen=dict(
             scale=1.5,
         ),
@@ -540,6 +570,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=350,
         aigen=dict(
             scale=0.90,
         ),
@@ -555,6 +586,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=950,
         aigen=dict(
             scale=1.1,
         ),
@@ -581,6 +613,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=400,
         aigen=dict(
             scale=0.90,
         ),
@@ -600,6 +633,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=700,
         aigen=dict(
             scale=2.0,
         ),
@@ -621,6 +655,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=350,
         aigen=dict(
             scale=1.5,
         ),
@@ -639,6 +674,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=False,
+        density=1050,
         aigen=dict(
             scale=1.15,
         ),
@@ -654,6 +690,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=700,
         aigen=dict(
             scale=1.30,
         ),
@@ -672,6 +709,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=[1.35, 1.35, 2.0],
         ),
@@ -688,12 +726,14 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         aigen=dict(
+            density=1700,
             scale=1.75,
         ),
         objaverse=dict(
+            density=4000,
             exclude=[
                 "fork_2",  # slow loading time
-            ]
+            ],
         ),
     ),
     garlic=dict(
@@ -704,6 +744,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=900,
         aigen=dict(
             scale=1.3,
         ),
@@ -723,6 +764,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=False,
+        density=450,
         aigen=dict(
             scale=1.4,
         ),
@@ -736,6 +778,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1300,
         aigen=dict(
             scale=1.05,
         ),
@@ -751,6 +794,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1200,
         aigen=dict(
             scale=1.5,
         ),
@@ -766,6 +810,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1200,
         objaverse=dict(
             model_folders=["objaverse/jug"],
             scale=1.5,
@@ -785,6 +830,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1100,
         aigen=dict(
             scale=1.35,
         ),
@@ -802,6 +848,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=700,
         objaverse=dict(
             scale=1.35,
             model_folders=["objaverse/kettle"],
@@ -834,6 +881,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=0.90,
         ),
@@ -854,6 +902,7 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         dishwashable=True,
+        density=3000,
         aigen=dict(
             scale=1.35,
         ),
@@ -871,9 +920,11 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=2000,
             scale=1.5,
         ),
         objaverse=dict(
+            density=3500,
             scale=1.10,
         ),
     ),
@@ -885,6 +936,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=950,
         aigen=dict(
             scale=1.1,
         ),
@@ -898,6 +950,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=950,
         objaverse=dict(
             scale=1.0,
         ),
@@ -913,6 +966,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1200,
         aigen=dict(
             model_folders=["aigen_objs/alcohol"],
             scale=1.50,
@@ -933,6 +987,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.0,
         ),
@@ -952,6 +1007,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.35,
         ),
@@ -971,9 +1027,11 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=1000,
             scale=1.3,
         ),
         objaverse=dict(
+            density=1500,
             exclude=[
                 "mug_0",  # too dark
             ],
@@ -987,6 +1045,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=600,
         aigen=dict(
             scale=1.35,
         ),
@@ -1007,6 +1066,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=False,
+        density=950,
         aigen=dict(
             scale=1.1,
         ),
@@ -1024,6 +1084,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=950,
         aigen=dict(
             scale=1.05,
         ),
@@ -1044,9 +1105,11 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=550,
             scale=2.25,
         ),
         objaverse=dict(
+            density=1900,
             scale=1.70,
             exclude=[
                 "pan_16",  # causing error. faces of mesh have inconsistent orientation,
@@ -1068,9 +1131,11 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=450,
             scale=2.25,
         ),
         lightwheel=dict(
+            density=700,
             scale=0.80,
             exclude=[
                 "Pot052",  # smaller than other pots
@@ -1089,6 +1154,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.05,
         ),
@@ -1102,6 +1168,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(),
         objaverse=dict(
             exclude=[
@@ -1123,9 +1190,11 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=1000,
             scale=1.65,
         ),
         objaverse=dict(
+            density=2200,
             scale=1.35,
             exclude=[
                 "plate_6",  # causing error: faces of mesh have inconsistent orientation.
@@ -1141,6 +1210,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1050,
         aigen=dict(
             scale=1.10,
         ),
@@ -1158,6 +1228,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=700,
         aigen=dict(
             scale=1.6,
         ),
@@ -1178,9 +1249,11 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         aigen=dict(
+            density=2000,
             scale=1.35,
         ),
         objaverse=dict(
+            density=3000,
             scale=1.15,
         ),
     ),
@@ -1192,6 +1265,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.25,
         ),
@@ -1205,6 +1279,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.7,
         ),
@@ -1226,6 +1301,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=False,
         freezable=False,
+        density=1500,
         aigen=dict(
             scale=1.30,
         ),
@@ -1261,12 +1337,14 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         aigen=dict(
+            density=2000,
             scale=1.5,
         ),
         objaverse=dict(
+            density=3000,
             exclude=[
                 "spoon_16",  # slow loading time
-            ]
+            ],
         ),
     ),
     spray=dict(
@@ -1277,6 +1355,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.75,
         ),
@@ -1295,6 +1374,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=950,
         aigen=dict(
             scale=1.15,
         ),
@@ -1313,6 +1393,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1050,
         aigen=dict(
             scale=[1.0, 1.0, 2.0],
         ),
@@ -1333,6 +1414,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(),
         objaverse=dict(),
     ),
@@ -1344,6 +1426,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=900,
         aigen=dict(),
         objaverse=dict(),
     ),
@@ -1355,6 +1438,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1200,
         aigen=dict(
             scale=1.25,
         ),
@@ -1373,6 +1457,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=False,
+        density=1000,
         aigen=dict(
             scale=1.25,
         ),
@@ -1390,6 +1475,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=600,
         aigen=dict(scale=2.0),
         objaverse=dict(
             scale=1.80,
@@ -1406,6 +1492,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=300,
         aigen=dict(
             scale=1.75,
         ),
@@ -1424,6 +1511,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         aigen=dict(
             scale=1.6,
         ),
@@ -1443,6 +1531,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1250,
         aigen=dict(
             scale=1.9,
         ),
@@ -1461,6 +1550,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1050,
         aigen=dict(
             scale=1.0,
         ),
@@ -1477,9 +1567,11 @@ OBJ_CATEGORIES = dict(
         fridgable=True,
         freezable=True,
         types=("fruit"),
+        density=1000,
         aigen=dict(),
     ),
     lemonade=dict(
+        density=1000,
         aigen=dict(
             scale=1.5,
         ),
@@ -1492,6 +1584,7 @@ OBJ_CATEGORIES = dict(
         types=("drink"),
     ),
     walnut=dict(
+        density=600,
         aigen=dict(
             scale=1.15,
         ),
@@ -1505,9 +1598,11 @@ OBJ_CATEGORIES = dict(
     ),
     cheese_grater=dict(
         aigen=dict(
+            density=170,
             scale=2.15,
         ),
         lightwheel=dict(
+            density=450,
             scale=0.85,
         ),
         graspable=True,
@@ -1519,6 +1614,7 @@ OBJ_CATEGORIES = dict(
         types=("tool"),
     ),
     syrup_bottle=dict(
+        density=1300,
         aigen=dict(
             scale=1.35,
         ),
@@ -1534,6 +1630,7 @@ OBJ_CATEGORIES = dict(
         types=("condiment"),
     ),
     scallops=dict(
+        density=1000,
         aigen=dict(
             scale=1.25,
         ),
@@ -1546,6 +1643,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     candy=dict(
+        density=1300,
         aigen=dict(),
         graspable=True,
         washable=False,
@@ -1556,6 +1654,7 @@ OBJ_CATEGORIES = dict(
         types=("sweets"),
     ),
     whisk=dict(
+        density=600,
         aigen=dict(
             scale=1.8,
         ),
@@ -1571,6 +1670,7 @@ OBJ_CATEGORIES = dict(
         types=("utensil"),
     ),
     pitcher=dict(
+        density=450,
         aigen=dict(
             scale=1.75,
         ),
@@ -1586,6 +1686,7 @@ OBJ_CATEGORIES = dict(
         types=("receptacle"),
     ),
     ice_cream=dict(
+        density=550,
         aigen=dict(
             scale=1.25,
         ),
@@ -1598,6 +1699,7 @@ OBJ_CATEGORIES = dict(
         types=("sweets"),
     ),
     cherry=dict(
+        density=1000,
         aigen=dict(),
         graspable=True,
         washable=True,
@@ -1608,6 +1710,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     peanut_butter=dict(
+        density=1100,
         aigen=dict(
             scale=1.25,
             model_folders=["aigen_objs/peanut_butter_jar"],
@@ -1621,6 +1724,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     thermos=dict(
+        density=1000,
         aigen=dict(
             scale=1.75,
         ),
@@ -1633,6 +1737,7 @@ OBJ_CATEGORIES = dict(
         types=("drink"),
     ),
     ham=dict(
+        density=1050,
         aigen=dict(
             scale=1.5,
         ),
@@ -1645,6 +1750,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     dumpling=dict(
+        density=1000,
         aigen=dict(
             scale=1.15,
         ),
@@ -1657,6 +1763,7 @@ OBJ_CATEGORIES = dict(
         types=("meat", "cooked_food"),
     ),
     cabbage=dict(
+        density=700,
         aigen=dict(
             scale=2.0,
         ),
@@ -1669,6 +1776,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     lettuce=dict(
+        density=450,
         aigen=dict(
             scale=2.0,
         ),
@@ -1685,9 +1793,11 @@ OBJ_CATEGORIES = dict(
     ),
     tongs=dict(
         aigen=dict(
+            density=2000,
             scale=1.5,
         ),
         lightwheel=dict(
+            density=1000,
             scale=0.95,
         ),
         graspable=True,
@@ -1699,6 +1809,7 @@ OBJ_CATEGORIES = dict(
         types=("tool"),
     ),
     ginger=dict(
+        density=1000,
         aigen=dict(
             scale=1.35,
         ),
@@ -1726,6 +1837,7 @@ OBJ_CATEGORIES = dict(
         types=("receptacle"),
     ),
     shrimp=dict(
+        density=1000,
         aigen=dict(
             scale=1.15,
         ),
@@ -1741,6 +1853,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     cantaloupe=dict(
+        density=900,
         aigen=dict(
             scale=1.5,
         ),
@@ -1753,6 +1866,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     honey_bottle=dict(
+        density=1400,
         aigen=dict(
             scale=1.10,
         ),
@@ -1768,6 +1882,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     grapes=dict(
+        density=900,
         aigen=dict(
             scale=1.5,
         ),
@@ -1780,6 +1895,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     spaghetti_box=dict(
+        density=600,
         aigen=dict(
             scale=1.25,
         ),
@@ -1792,6 +1908,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     chili_pepper=dict(
+        density=600,
         aigen=dict(
             scale=1.10,
         ),
@@ -1804,6 +1921,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     celery=dict(
+        density=700,
         aigen=dict(
             scale=2.0,
         ),
@@ -1816,6 +1934,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     burrito=dict(
+        density=900,
         aigen=dict(
             scale=1.35,
         ),
@@ -1828,6 +1947,7 @@ OBJ_CATEGORIES = dict(
         types=("cooked_food"),
     ),
     olive_oil_bottle=dict(
+        density=1100,
         aigen=dict(
             scale=1.5,
         ),
@@ -1840,6 +1960,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     kebabs=dict(
+        density=900,
         aigen=dict(
             scale=1.65,
         ),
@@ -1852,6 +1973,7 @@ OBJ_CATEGORIES = dict(
         types=("cooked_food"),
     ),
     bottle_opener=dict(
+        density=2500,
         aigen=dict(),
         graspable=False,
         washable=True,
@@ -1862,6 +1984,7 @@ OBJ_CATEGORIES = dict(
         types=("tool"),
     ),
     chicken_breast=dict(
+        density=1050,
         aigen=dict(
             scale=1.35,
         ),
@@ -1874,6 +1997,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     jello_cup=dict(
+        density=1000,
         aigen=dict(
             scale=1.15,
         ),
@@ -1886,6 +2010,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     lobster=dict(
+        density=1000,
         aigen=dict(
             scale=1.15,
         ),
@@ -1898,6 +2023,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     brussel_sprout=dict(
+        density=900,
         aigen=dict(),
         graspable=True,
         washable=True,
@@ -1908,6 +2034,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     sushi=dict(
+        density=1000,
         aigen=dict(
             scale=0.90,
         ),
@@ -1920,6 +2047,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     baking_sheet=dict(
+        density=700,
         aigen=dict(
             scale=1.75,
         ),
@@ -1932,6 +2060,7 @@ OBJ_CATEGORIES = dict(
         types=("receptacle"),
     ),
     wine_glass=dict(
+        density=500,
         aigen=dict(
             scale=1.5,
         ),
@@ -1944,6 +2073,7 @@ OBJ_CATEGORIES = dict(
         types=("receptacle"),
     ),
     asparagus=dict(
+        density=900,
         aigen=dict(
             scale=1.35,
         ),
@@ -1956,6 +2086,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     lamb_chop=dict(
+        density=1050,
         aigen=dict(
             scale=1.15,
         ),
@@ -1968,6 +2099,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     pickle=dict(
+        density=1000,
         aigen=dict(
             scale=1.0,
         ),
@@ -1980,6 +2112,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     bacon=dict(
+        density=1000,
         aigen=dict(
             scale=1.35,
         ),
@@ -1992,6 +2125,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     canola_oil=dict(
+        density=950,
         aigen=dict(
             scale=1.75,
         ),
@@ -2004,6 +2138,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     strawberry=dict(
+        density=900,
         aigen=dict(
             scale=0.9,
         ),
@@ -2016,6 +2151,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     watermelon=dict(
+        density=950,
         aigen=dict(
             scale=2.5,
         ),
@@ -2029,9 +2165,11 @@ OBJ_CATEGORIES = dict(
     ),
     pizza_cutter=dict(
         aigen=dict(
+            density=1700,
             scale=1.4,
         ),
         lightwheel=dict(
+            density=600,
             scale=1.0,
         ),
         graspable=True,
@@ -2043,6 +2181,7 @@ OBJ_CATEGORIES = dict(
         types=("tool"),
     ),
     pomegranate=dict(
+        density=950,
         aigen=dict(
             scale=1.25,
         ),
@@ -2055,6 +2194,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     apricot=dict(
+        density=1000,
         aigen=dict(
             scale=0.7,
         ),
@@ -2067,6 +2207,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     beet=dict(
+        density=1050,
         aigen=dict(),
         graspable=True,
         washable=True,
@@ -2077,6 +2218,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     radish=dict(
+        density=950,
         aigen=dict(
             scale=1.0,
         ),
@@ -2089,6 +2231,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     salsa=dict(
+        density=1100,
         aigen=dict(
             scale=1.15,
         ),
@@ -2101,6 +2244,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food"),
     ),
     artichoke=dict(
+        density=700,
         aigen=dict(
             scale=1.35,
         ),
@@ -2113,6 +2257,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     scone=dict(
+        density=450,
         aigen=dict(
             scale=1.35,
         ),
@@ -2125,6 +2270,7 @@ OBJ_CATEGORIES = dict(
         types=("pastry", "bread_food"),
     ),
     hamburger=dict(
+        density=600,
         aigen=dict(
             scale=1.35,
         ),
@@ -2137,6 +2283,7 @@ OBJ_CATEGORIES = dict(
         types=("cooked_food"),
     ),
     raspberry=dict(
+        density=700,
         aigen=dict(
             scale=0.85,
         ),
@@ -2149,6 +2296,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     tacos=dict(
+        density=500,
         aigen=dict(
             scale=1.0,
         ),
@@ -2161,6 +2309,7 @@ OBJ_CATEGORIES = dict(
         types=("cooked_food"),
     ),
     vinegar=dict(
+        density=1100,
         aigen=dict(
             scale=1.4,
         ),
@@ -2173,6 +2322,7 @@ OBJ_CATEGORIES = dict(
         types=("packaged_food", "condiment"),
     ),
     zucchini=dict(
+        density=950,
         aigen=dict(
             scale=1.35,
         ),
@@ -2185,6 +2335,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     pork_loin=dict(
+        density=1050,
         aigen=dict(),
         graspable=True,
         washable=True,
@@ -2195,6 +2346,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     pork_chop=dict(
+        density=1050,
         aigen=dict(
             scale=1.25,
         ),
@@ -2207,6 +2359,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     sausage=dict(
+        density=1000,
         aigen=dict(
             scale=1.45,
         ),
@@ -2219,6 +2372,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     coconut=dict(
+        density=900,
         aigen=dict(
             scale=2.0,
         ),
@@ -2231,6 +2385,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     cauliflower=dict(
+        density=500,
         aigen=dict(
             scale=1.5,
         ),
@@ -2243,6 +2398,7 @@ OBJ_CATEGORIES = dict(
         types=("vegetable"),
     ),
     lollipop=dict(
+        density=1300,
         aigen=dict(),
         graspable=False,
         washable=False,
@@ -2253,6 +2409,7 @@ OBJ_CATEGORIES = dict(
         types=("sweets"),
     ),
     salami=dict(
+        density=1050,
         aigen=dict(
             scale=1.5,
         ),
@@ -2265,6 +2422,7 @@ OBJ_CATEGORIES = dict(
         types=("meat"),
     ),
     butter_stick=dict(
+        density=900,
         aigen=dict(
             scale=1.3,
         ),
@@ -2277,6 +2435,7 @@ OBJ_CATEGORIES = dict(
         types=("dairy"),
     ),
     can_opener=dict(
+        density=2500,
         aigen=dict(
             scale=1.5,
         ),
@@ -2289,6 +2448,7 @@ OBJ_CATEGORIES = dict(
         types=("tool"),
     ),
     tofu=dict(
+        density=1050,
         aigen=dict(),
         graspable=True,
         washable=True,
@@ -2299,6 +2459,7 @@ OBJ_CATEGORIES = dict(
         types=(),
     ),
     pineapple=dict(
+        density=950,
         aigen=dict(
             scale=2.0,
         ),
@@ -2311,6 +2472,7 @@ OBJ_CATEGORIES = dict(
         types=("fruit"),
     ),
     skewers=dict(
+        density=900,
         aigen=dict(
             scale=1.75,
         ),
@@ -2332,6 +2494,7 @@ OBJ_CATEGORIES = dict(
         fridgable=True,
         freezable=False,
         dishwashable=True,
+        density=350,
         lightwheel=dict(
             scale=1.20,
         ),
@@ -2345,6 +2508,7 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         dishwashable=True,
+        density=400,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2357,6 +2521,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=True,
+        density=900,
         lightwheel=dict(
             scale=1.25,
         ),
@@ -2369,6 +2534,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=400,
         lightwheel=dict(
             scale=0.90,
             exclude=[
@@ -2385,6 +2551,7 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         dishwashable=True,
+        density=500,
         lightwheel=dict(
             scale=1.60,
         ),
@@ -2413,6 +2580,7 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         dishwashable=True,
+        density=350,
         lightwheel=dict(
             scale=1.40,
         ),
@@ -2425,6 +2593,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=900,
         lightwheel=dict(
             scale=2.0,
         ),
@@ -2437,6 +2606,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=550,
         lightwheel=dict(
             scale=1.20,
         ),
@@ -2449,6 +2619,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1100,
         lightwheel=dict(
             scale=0.80,
         ),
@@ -2461,6 +2632,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1000,
         lightwheel=dict(
             scale=2.5,
         ),
@@ -2473,6 +2645,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=550,
         lightwheel=dict(
             scale=1.05,
         ),
@@ -2485,6 +2658,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=600,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2497,6 +2671,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=200,
         lightwheel=dict(
             scale=1.15,
         ),
@@ -2509,6 +2684,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=950,
         lightwheel=dict(
             scale=1.15,
         ),
@@ -2521,6 +2697,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1000,
         lightwheel=dict(
             scale=1.25,
         ),
@@ -2533,6 +2710,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=300,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2545,6 +2723,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=550,
         lightwheel=dict(
             scale=1.20,
         ),
@@ -2557,6 +2736,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=550,
         lightwheel=dict(
             scale=0.65,
         ),
@@ -2569,6 +2749,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2581,6 +2762,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         lightwheel=dict(
             scale=[1.15, 1.15, 2.0],
         ),
@@ -2593,6 +2775,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=True,
+        density=1000,
         lightwheel=dict(
             scale=[1.15, 1.15, 1.5],
         ),
@@ -2618,6 +2801,7 @@ OBJ_CATEGORIES = dict(
         fridgable=True,
         freezable=True,
         dishwashable=True,
+        density=600,
         lightwheel=dict(
             scale=0.80,
         ),
@@ -2630,6 +2814,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=1000,
         lightwheel=dict(
             scale=1.2,
         ),
@@ -2654,6 +2839,7 @@ OBJ_CATEGORIES = dict(
         fridgable=True,
         freezable=False,
         dishwashable=True,
+        density=1000,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2666,6 +2852,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=950,
         lightwheel=dict(
             scale=2.0,
         ),
@@ -2678,6 +2865,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=200,
         lightwheel=dict(
             scale=0.90,
         ),
@@ -2690,6 +2878,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         lightwheel=dict(
             scale=1.05,
         ),
@@ -2702,6 +2891,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=450,
         lightwheel=dict(
             scale=1.1,
         ),
@@ -2715,6 +2905,7 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         dishwashable=True,
+        density=600,
         lightwheel=dict(
             scale=0.9,
         ),
@@ -2740,6 +2931,7 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         objaverse=dict(
+            density=1500,
             model_folders=["objaverse/pan"],
             scale=1.70,
             exclude=list(
@@ -2748,6 +2940,7 @@ OBJ_CATEGORIES = dict(
             ),
         ),
         lightwheel=dict(
+            density=450,
             scale=0.92,
         ),
     ),
@@ -2761,6 +2954,7 @@ OBJ_CATEGORIES = dict(
         freezable=False,
         dishwashable=True,
         auxiliary_obj="saucepan_lid",
+        density=450,
         lightwheel=dict(
             model_folders=["lightwheel/saucepan"],
             scale=1.0,
@@ -2775,6 +2969,7 @@ OBJ_CATEGORIES = dict(
         fridgable=False,
         freezable=False,
         dishwashable=True,
+        density=900,
         lightwheel=dict(
             model_folders=["lightwheel/saucepan"],
             is_auxiliary_obj=True,
@@ -2789,6 +2984,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=False,
         freezable=False,
+        density=600,
         lightwheel=dict(
             scale=0.95,
         ),
@@ -2801,6 +2997,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=False,
         freezable=False,
+        density=400,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2813,6 +3010,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=600,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2825,6 +3023,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=600,
         lightwheel=dict(
             scale=1.05,
         ),
@@ -2837,6 +3036,7 @@ OBJ_CATEGORIES = dict(
         cookable=True,
         fridgable=True,
         freezable=True,
+        density=900,
         lightwheel=dict(
             scale=0.60,
         ),
@@ -2849,6 +3049,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1000,
         lightwheel=dict(
             scale=1.0,
         ),
@@ -2861,6 +3062,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=1000,
         lightwheel=dict(
             scale=1.05,
         ),
@@ -2885,6 +3087,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=False,
         freezable=False,
+        density=300,
         lightwheel=dict(
             scale=0.80,
             exclude=[
@@ -2901,6 +3104,7 @@ OBJ_CATEGORIES = dict(
         cookable=False,
         fridgable=True,
         freezable=False,
+        density=1000,
         lightwheel=dict(
             scale=0.85,
             # Exclude: 015, 025, 021 (dont have handles)
diff --git a/robocasa/models/objects/objects.py b/robocasa/models/objects/objects.py
index 413e8aa..39c9a2a 100644
--- a/robocasa/models/objects/objects.py
+++ b/robocasa/models/objects/objects.py
@@ -369,7 +369,10 @@ class MJCFObject(MujocoXMLObjectRobocasa):
         for i, (parent, element) in enumerate(geom_pairs):
             element.set("solref", array_to_string(self.solref))
             element.set("solimp", array_to_string(self.solimp))
-            element.set("density", str(self.density))
+            # Only collision geoms carry mass. The live model ignores the others (inertiagrouprange), but an XML saved by
+            # MuJoCo does not keep that setting. Not 0: MuJoCo does not load a moving body whose geoms have no mass.
+            is_collision = element.get("group") == "0"
+            element.set("density", str(self.density) if is_collision else "1e-6")
             element.set("friction", array_to_string(self.friction))
             if self.margin is not None:
                 element.set("margin", str(self.margin))
```
`fix.diff` holds a stand-in in robosuite (below).

## stand_in
`fix.diff` sets the density of an object whose model lies in a folder `/mug/` to 1500 in `MujocoXMLObject.__init__`, before robocasa writes it into the XML: the same number at the same place of the pipeline.
- Whole episodes: `python3 $F/evidence/equal.py $F/evidence/equal.json $F/runs/equal_final $F/version_branch.json $F/fix.diff 20 21 22 27 40 45 p10 p11` (`$F` = this folder; the branch runs through `PJL_VERSION=$F/version_branch.json`), run again on the final branch: 8 of 8 seeds have equal state hashes.
- Compiled models, seed 21: `bash $F/evidence/py.sh $F/runs/tree_after $F/evidence/modeldiff.py $F/runs/fixed $F/runs/fixed_branch2`: of 488 fields only file paths and their sizes differ, and rows of `mesh_polynormal`, as between any two trees. The mug weighs 338.5 g in both; all masses, inertias and options are equal.
- Where the two differ, live: every category other than mug (the stand-in leaves it at 100), and mugs of the registry `aigen` (1000 in the branch, 1500 in the stand-in). The scene has one object, an objaverse mug, so neither occurs in it. All other tasks were therefore measured with the branch itself (`tree.sh`, `py.sh`).
- **Where the two differ, after a restore from `env.sim.model.get_xml()`:** the branch keeps the live mass, the stand-in does not. `CoffeeSetupMug` seed 3 (`evidence/restore.py`): live 435.7 g with both; restored 435.7 g with the branch and 2951.0 g with the stand-in. After a restore from `env.model.get_xml()` both keep 435.7 g. `$RUN` never restores a model, so `fix.diff` and `current.diff` are unchanged and every measurement made with them stays valid.
- An `.xml` path given to `sample_kitchen_object` and the variant `model_upright.xml` go through the same category lookup or folder name (read in the code, not run).

## upstream_status
robocasa `main` is at the pinned commit 8471065f52d0 (`$UPSTREAM`: moved false; `git ls-remote`, 2026-12-31). robosuite has not moved either.
Issue and PR search for density, mass, weight, heavy, light, inertia: none about object mass. An audit names the same value: https://arxiv.org/pdf/2609.37771, section 6.2.
All 23 open pull requests were fetched and their files compared with this branch's three files (`objects.py` is new since the return; the check was repeated):
- open PR https://github.com/robocasa/robocasa/pull/255 | `robocasa/models/objects/kitchen_object_utils.py` (sorts directory listings) | merges cleanly | not needed: it corrects another part (order of assets)
No other open pull request changes a file of this fix. No fix of this workspace is sent and unmerged.

## tests
`PYTHONPATH=<robosuite export> python3 pjl/suite.py --repo pjl/fixes/runs/robocasa --rev pjl/coffee_setup_mug-F01 --against 8471065f52d0... --py $PY --split file --jobs 2`, on the final branch: before 1 passed, 4 failed, 7 errors; after the same; changed: none.
This says little: the checkout has no downloaded assets, and seven files are scripts that do not import under pytest.
With the assets linked in, `tests/test_env_determinism.py -k "cameras or textures"`: 2 passed before, 2 passed on the final branch (`evidence/tests_assets_*.txt`). Its third test builds every task twice and was **not run** (hours).
Style: black 22.10.0 (the repository's pre-commit hook): clean. No test added: the repository has none for the category table.

## generality
**Where the situation occurs.** Every object of every category. `evidence/survey.py` built and compiled all 3134 models of all three registries (objaverse 875, lightwheel 658, and the optional AI-generated pack `aigen` 1601) before and after; none failed.
- `evidence/masses.md`: 295 category-registry pairs with size, mass before and after, and the basis. 3013 models change, median factor 10.0. Mass and all principal inertias scale by density / 100, largest relative error 1.2e-07.
- **After a restore** (`survey.py` saves each compiled model with MuJoCo's own XML writer and compiles that file; `evidence/survey_restore.json`): on the branch restored / live mass is 0.999995 to 1.000003 over all 3134 models, largest relative error of a principal inertia 1.2e-05 (rounding in the XML; for some flat objects MuJoCo lists the axes in another order, but the inertia tensor is the same, `evidence/inertia_tensor.py`). On pinned robocasa the ratio is 1.32 to 65, median 3.6. The live mass, inertia and density of 3134 of 3134 models are bit-equal to the version before the return, so `evidence/masses.md` stands.
- Unchanged on purpose, because 100 already gives about the right mass (121 models): chips, cup (disposable), sponge, ice_cube_tray, sandwich_bread, straw, basket.
- Basis: about 120 of 191 categories rest on USDA unit weights, the FAO/INFOODS density table, listed IKEA package weights, or a plain material such as water, ice or wood. **69 are estimates** from the material or by analogy, marked E in the table (meat, sauces, kettle, blender jug, knife and others).

**Condition of the parameter rule.** The category itself: the value applies by itself to objects of that category, and the default 100 is untouched for a category that names none.

**Other tasks** (`evidence/generality.md`; pinned robocasa against the branch, 2 s each):
- Without objects (NavigateKitchen, OpenStandMixerHead, OpenElectricKettleLid): equal state hashes. Some seeds vary between processes in upstream itself (`## cost`, seed 5); compare those over several runs.
- The second commit does not change the live model: 13 tasks, version before the return against the final branch (`evidence/generality_restore_fix.json`): equal state hashes in 12 of 13; not equal: PickPlaceSinkToCounter:2 (upstream draws different objects for this seed from process to process: 6 runs give 2 state hashes on pinned robocasa, and the same 3 state hashes before and after the second commit, `evidence/vary_sink2.json`). The numbers below were measured before the second commit.
- With objects (13 tasks, 1 seed each): the objects get their new masses, states stay finite, no solver warning. The kitchens build with the same objects.

**Not covered.** `robocasa/utils/model_zoo/mjcf_obj.py` holds a copy of the class with its own default 100, which also writes it on every geom, used by the asset import tools and not by the tasks. Models within a category differ in how full their collision pieces are, so single models can be off: mugs come out at 223-460 g.

## cost
`runs/cost.sh`: `python3 pjl/cost.py --out $F/runs/cost --fix $F/fix.diff --env "scene=python3 sim/tools/run.py --no-log --base <casedir>/base.diff --seed {seed} --out {out} {fix}" --env "<TASK>=bash $F/evidence/py.sh $F/runs/tree_{side} $F/evidence/env_run.py <TASK> {seed} 60 {out}.json"` for five tasks. The scene uses the stand-in; the tasks use the branch itself (`tree_with`) against pinned robocasa (`tree_without`), 3 s of simulated time, stepping only.

pass: run time -0.4 % (98 % interval -4.1 to +1.9 %, limit 5 %) over 6 environments, 36 runs

| environment | pairs | without s | with s | difference | without MB | with MB |
|---|---|---|---|---|---|---|
| scene | 3 | 6.75 | 6.65 | -1.5 % | 2095 | 2091 |
| NavigateKitchen | 3 | 0.82 | 0.82 | +0.6 % | 2385 | 2390 |
| PickPlaceCounterToCabinet | 3 | 1.40 | 1.29 | -0.6 % | 2327 | 2442 |
| StackBowlsCabinet | 3 | 0.87 | 0.88 | -4.1 % | 2354 | 2350 |
| PrepareSoupServing | 3 | 0.98 | 1.00 | -0.2 % | 2377 | 2376 |
| PlateSteakMeal | 3 | 1.22 | 1.39 | +2.0 % | 2463 | 2469 |

Measured again on the final branch, in a fresh folder (`cost.py` keeps old pairs when only the tree behind `tree_{side}` changes). The run before the return, on the first commit, also passed: +0.2 % (-2.1 to +4.3 %), 144 runs.
Objects are present in all environments but NavigateKitchen, which has none and gave equal state hashes in 3 of 3 pairs. No environment stayed `open`.
Peak memory: the medians differ by at most 0.3 %, except in PickPlaceCounterToCabinet (2327 MB without, 2442 MB with). That comes from one of its 3 pairs (2234 and 2472 MB); the other two differ by 7 MB. The 12 pairs of the earlier run gave overlapping ranges there (2071-2629 and 2073-2623 MB). The fix adds numbers to a table and one comparison per geom when an object is loaded, nothing per step, so a memory cost is not expected.

## correctness
**Key measurement**, seed 21 (`$PY <casedir>/evidence/measure_mug.py $F/evidence/key.json ...`):
| | mug | turn in the hand at release | result |
|---|---|---|---|
| as is | 22.6 g | 5.4 deg | success |
| fixed (stand-in and branch, same numbers) | 338.5 g | 72.0 deg | failure |
| fixed, 30 N grip | 338.5 g | 6.0 deg | success |

The case expects 327 g from the walls in ceramic; listed real mugs weigh 0.26-0.37 kg. The scene's five mugs become 223-353 g (case: 176-327 g).

**Flip tests** with the real density (`runs/flips.sh`, tables `evidence/flips_*.md`; unchanged as-is and control runs come from the cache):
| seeds | grip | results that change | harmless 5 % change | success as is -> fixed |
|---|---|---|---|---|
| case's | simulator's own, about 6 N | 8 of 20 (8 to failure, 0 to success) | 1 of 40 | 18 -> 10 of 20 |
| Judge's | same | 18 of 30 (17, 1) | 3 of 60 | 27 -> 11 of 30 |
| case's | 30 N | 10 of 30 (6, 4) | 0 of 60 | 23 -> 21 of 30 |
| Judge's | 30 N | 13 of 30 (11, 2) | 4 of 60 | 24 -> 15 of 30 |
| case's | 70 N | 10 of 30 (4, 6) | 4 of 60 | 21 -> 23 of 30 |
| Judge's | 70 N | 6 of 30 (4, 2) | 1 of 60 | 25 -> 23 of 30 |

**What changes in the model** (`modeldiff.py`, as is against branch): mass, inertia and centre of mass of the mug and quantities derived from them. Contact, friction, geometry and options are equal.

**Side effect found and explained.** In `PrepareSoupServing` a ladle that stood on one contact point now falls over. `MJCFObject` gives every free joint the same absolute damping, 0.0005, whatever the mass. On a 7 g ladle this brake is 35 times stronger, relative to its weight, than on the 238 g one. Test (`evidence/settle_long.txt`): with the damping scaled by the mass ratio the outcomes swap; the light ladle falls (77 deg), and the heavy one stays (1.1 deg, the as-is value). So the fall is the more realistic behaviour. The damping itself was not changed.

**Save and restore.** RoboCasa and robosuite save a model in two ways. `evidence/restore.py`, 8 tasks, 24 objects, restored as `reset_to` does (`edit_model_xml`, `reset_from_xml_string`):
| save path | used by | pinned robocasa | densities only (first commit) | final branch |
|---|---|---|---|---|
| `env.model.get_xml()` | `collect_demos.py` | live mass | live mass | live mass |
| `env.sim.model.get_xml()` | robomimic wrapper `get_state`; robosuite `DataCollectionWrapper` by default | 3.2 to 39.5 x the live mass | the same factors | live mass (relative error at most 3e-08) |

Examples through the second path, live -> restored: mug 29 -> 197 g pinned, 436 -> 2951 g with the densities only, 436 -> 436 g final; ladle 7 -> 269 g, 238 -> 9414 g, 238 -> 238 g.
- **Why 1e-6 and not 0.** With density 0 (the change tested in the review) 22 of the 3134 models no longer load after a save: 19 pans, 2 saucepans and 1 pot, whose main body holds only visual and region geoms (`evidence/density0_fails.json`). MuJoCo then stops with "body mass is too small, cannot compute center of mass". `WarmCroissant` seed 0 is such a task: `restore.py` ends with that error at density 0. A small `mass` (robosuite's 1e-8 for visual geoms) does not help, because MuJoCo writes `mass="0"` for geoms that it left out (`evidence/thr.py DIR`). A density of 1e-6 is written as it is, and adds about 5e-9 kg for a box of 5 litres.
- **Old recordings** hold their densities in the stored XML. XML files saved by pinned robocasa and restored on the final branch give the same masses as on pinned robocasa: the first path the old live mass (mug 29.0 g), the second path the old wrong mass (196.7 g). The fix does not repair these files.
- **Published demonstrations**: all 607 recorded models of this task in the workspace carry `inertiagrouprange="0 0"`, which only the first path keeps. 12 of them compile to the same mug mass, 14.8-23.6 g, on pinned robocasa and on the branch (`evidence/restore_published.py`).
- **Not repaired**: after a restore through the second path, 109 to 198 bodies per scene that are not objects also change mass, before and after this fix alike. The cause is the dropped setting; it is not part of this case.

**Deepest contact of an object** in 13 tasks: at most 1.5 mm deeper (TurnOnSinkFaucet -0.25 to -1.79 mm); the deepest one, about 7.4 mm in CloseFridge, is there without the fix too (-7.47 to -7.36).

**Known bad asset, not caused by the fix.** `TomatoSlice004` is 6 m wide in the download, so it weighed 2.7 t and now weighs 27 t. Its scale needs a correction of its own.

**Not shown.** Whether published policies still succeed, and whether other tasks' demonstrations still replay with live physics.

## interactions
No earlier approved fix, so `current.diff` equals `fix.diff`. `$RUN --seed 21 --base $F/current.diff`: same state hash as with `--diff fix.diff`, turn in the hand 72.0 deg.
Before a second fix is measured on this base, note that it carries only the mug's density.

## video
`evidence/key.mp4` (10.4 s, 1.4 MB; frame `key_poster.png`), as is | fixed, seed 21, same camera and window as the case:
`$VIDEO <casedir>/runs/as_is $F/runs/fixed --out $F/evidence/key.mp4 --cam close --t0 6.8 --t1 12.0 --slow 2 --labels "as is" "fixed"`. The fixed run is the stand-in's; the branch gives the same state hash for this seed.

## balance
No knob or flag: an existing parameter gets values. The price is about 200 lines of data, one number per category. One condition is new: density only on collision geoms. Its measured need is the restore through `env.sim.model.get_xml()`, where a ladle of 238 g came back as 9.4 kg. The value 1e-6 instead of 0 is needed by 22 models.
- Simpler, one global number: rejected, 63 pairs more than 2 times off.
- Simpler, only the mug: rejected, the same error is in nearly every category.
- More exact, one mass per model: 3134 numbers, or mesh code and a material table. A category value keeps a model within about 1.6 times of its category's median for the mug (223-460 g around 280 g); that is small against the present error of 11 to 18 times.
- Values are rounded to about 5-10 %, since a listed mass is no better than that.

## pr_text
Give each object category a realistic density (a ceramic mug weighs 15-24 g today)

**Problem.** `ObjCat` and `MJCFObject` use `density=100` when a category sets none, and no category sets one. So all objects have 100 kg/m³, a tenth of water, whatever they are made of. The value also replaces the density in the asset files. Compiled masses today:

| | now | real | |
|---|---|---|---|
| mug (`mug_5`) | 23 g | 260-370 g | IKEA [GLADELIG](https://www.ikea.com/gb/en/p/gladelig-mug-grey-70457152/), [FÄRGRIK](https://www.ikea.com/gb/en/p/faergrik-mug-stoneware-white-60143992/), 365+ (package weights) |
| plate, 25 cm (median) | 30 g | 360-680 g | IKEA [OFTAST](https://www.ikea.com/gb/en/p/oftast-plate-white-30258913/), [GLADELIG](https://www.ikea.com/gb/en/p/gladelig-plate-blue-50600721/) |
| potato (median) | 21 g | 213 g | USDA SR Legacy, medium |

The same value is questioned in [this audit](https://arxiv.org/pdf/2609.37771) (section 6.2).

**Change.** 191 of the 198 categories get a `density` in `OBJ_CATEGORIES`, next to `scale`. `ObjCat` already passes the parameter on. The default stays 100, and seven categories keep it because it fits them (chips, sponge, disposable cup, ...).

Hollow objects need a note: the mass is density × volume of the *collision* geoms, which fill more than the walls. Their value is therefore the mass of a typical real object divided by that volume, not the density of the material (mug: 1500). The docstring says so.

`MJCFObject` now writes the density only on collision geoms (group 0), and a negligible 1e-6 on the visual mesh and the region boxes (0 would stop MuJoCo from loading 22 saved models, mostly pans, whose main body has no collision geom). In the live model nothing changes, because `inertiagrouprange="0 0"` ignores those geoms. But the XML from `env.sim.model.get_xml()` does not carry that setting, so after a restore they counted: a 29 g mug came back as 197 g, and with the new densities a 238 g ladle would come back as 9.4 kg. Now restored objects keep their live mass.

**Effect** (MuJoCo 3.3.1)

- All 3134 models of the three registries compile. 3013 change mass, by a median factor of 10. The mugs of `CoffeeSetupMug` go from 15-24 g to 223-353 g.
- Three tasks without objects give bit-identical states. In 13 tasks with objects: no solver warnings.
- Run time: -0.4 % (98 % interval -4.1 to +1.9 %) over `CoffeeSetupMug` and five other tasks; the change adds nothing per step.

**Please note: results will change, mostly downwards with the present gripper.** I ran `CoffeeSetupMug` with a controller that follows your published demonstrations. The default Panda gripper pinches the mug's handle with only about 6 N (the real hand: 30-70 N), and that no longer holds many mugs level.

| episodes | grip | success before → after | results that change | a 5 % change of mass, for comparison |
|---|---|---|---|---|
| set A | default | 18 → 10 of 20 | 8 (8 to failure, 0 to success) | 1 of 40 |
| set B | default | 27 → 11 of 30 | 18 (17, 1) | 3 of 60 |
| set A | 30 N | 23 → 21 of 30 | 10 (6, 4) | 0 of 60 |
| set B | 30 N | 24 → 15 of 30 | 13 (11, 2) | 4 of 60 |
| set A | 70 N | 21 → 23 of 30 | 10 (4, 6) | 4 of 60 |
| set B | 70 N | 25 → 23 of 30 | 6 (4, 2) | 1 of 60 |

An earlier version of the correction (only the mug, 176-327 g) gave the same picture:

- default grip: set A 11 of 20 results change (11 to failure, 0 to success), set B 24 of 30 (21, 3)
- 30 N: set A 6 of 20 (5, 1), set B 11 of 30 (7, 4)
- 70 N: set A 10 of 30 (4, 6), set B 5 of 30 (2, 3)
- with [robosuite #893](https://github.com/ARISE-Initiative/robosuite/pull/893) applied: set A 6 of 20 (6, 0); set B 4 of 30 (3, 1), which is not clearly more than the 2 of 60 of a 5 % change

The two sets differ in size of the effect: at the default grip set B changes more often than set A.

Also:

- Policies trained on the existing demonstrations will meet heavier objects, and leaderboard numbers from before and after are not comparable. You may want this in a versioned release.
- Playback of a recorded episode uses the densities in its stored XML, so old recordings keep the masses they had. Files from `env.model.get_xml()` (`collect_demos.py`) restore to the old live mass; I checked 12 of your 607 published `CoffeeSetupMug` models (mugs 15-24 g, before and after this change). Files from `env.sim.model.get_xml()` (`get_state` of the robomimic wrapper, robosuite's `DataCollectionWrapper` by default) that were saved before this change still restore too heavy (that mug: 197 g instead of 29 g). New files from both paths restore to the live mass.
- Not changed here: after a restore from `env.sim.model.get_xml()`, bodies that are not objects also change mass, because of the same missing setting.
- 69 of the 191 values are estimates from the material or by analogy, because I found no listed weight (meat, sauces, kettles, knives, ...). The others rest on USDA unit weights, the FAO/INFOODS density table, listed product weights, or a plain material such as water or wood. I can post the full table with the basis of each value.
- Small objects can now topple where they stood before: the free joint's fixed damping (0.0005) had been holding very light ones up.
- Separate from this change: `TomatoSlice004` is 6 m wide in the asset pack, so its mass is wrong before and after.

## review_answers
1 | `MJCFObject._get_geoms` writes the category's density on group 0 only and 1e-6 elsewhere (commit 1814ec5). It is 1e-6 and not the 0 of your variant: at 0, 22 models (mostly pans) no longer load after a save, for example in `WarmCroissant` seed 0. Restored = live mass for 24 objects of 8 tasks through both save paths and for all 3134 models. Redone: `send.diff`, survey of masses (live values bit-equal), stand-in against branch (8 of 8 seeds equal), 13 tasks, tests, open pull requests, cost. `fix.diff` and `current.diff` do not change: `$RUN` never restores a model. | `send.diff`; `## correctness` "Save and restore"; `evidence/restore.py`, `evidence/restore.md`, `evidence/density0_fails.json`, `evidence/survey_restore.json`, `evidence/equal.json`, `evidence/generality_restore_fix.json`, `evidence/vary_sink2.json`, `evidence/cost.md`
2 | Both statements corrected with measurements. (a) The PR text says which path keeps the masses, for old and new recordings, checked by restoring files that pinned robocasa saved and 12 published recordings. (b) `## stand_in` says that after a restore from `env.sim.model.get_xml()` only the branch keeps the live mass (435.7 g; stand-in 2951.0 g). | `## pr_text` "Also"; `## stand_in`; `evidence/restore.md`, `evidence/restore_published.py`
