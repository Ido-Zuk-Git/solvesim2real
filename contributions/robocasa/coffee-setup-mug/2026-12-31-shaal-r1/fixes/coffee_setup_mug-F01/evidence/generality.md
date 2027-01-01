2 s (40 control steps) of small seeded random arm actions, robocasa pinned against the branch (`generality.py`).

## Tasks with objects

| task:seed | equal state hash | deepest object contact mm | warnings | objects: g before -> after (moved mm, tilt deg: before -> after) |
|---|---|---|---|---|
| OpenDrawer:0 | False | -0.26 -> -0.22 | 0 -> 0 | reamer 72 -> 289 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); basket 116 -> 116 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); tongs 21 -> 211 (moved 0.0 -> 0.0, tilt 0.0 -> 0.1); mango 19 -> 188 (moved 9.0 -> 4.9, tilt 15.5 -> 1.3) |
| TurnOnSinkFaucet:0 | False | -0.25 -> -1.79 | 0 -> 0 | cucumber 19 -> 182 (moved 0.3 -> 1.7, tilt 0.1 -> 4.3); fish 13 -> 133 (moved 0.0 -> 0.6, tilt 0.0 -> 1.5); saucepan_lid 73 -> 660 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
| CloseFridge:0 | False | -7.47 -> -7.36 | 0 -> 0 | pitcher 277 -> 1246 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); paprika 79 -> 433 (moved 0.1 -> 0.1, tilt 0.0 -> 0.0); pizza 169 -> 1013 (moved 0.1 -> 0.1, tilt 0.0 -> 0.0) |
| PickPlaceCounterToCabinet:1 | False | -0.09 -> -0.09 | 0 -> 0 | potato 13 -> 140 (moved 0.0 -> 2.1, tilt 0.0 -> 5.4); beer 31 -> 376 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); bread_flat 12 -> 37 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
| PickPlaceSinkToCounter:2 | False | -0.06 -> -0.06 | 0 -> 0 | sweet_potato 16 -> 165 (moved 1.3 -> 12.5, tilt 3.4 -> 33.4); plate 29 -> 645 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); pancake 166 -> 748 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
| CoffeeServeMug:0 | False | -0.02 -> -0.02 | 0 -> 0 | mug 16 -> 248 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
| StackBowlsCabinet:0 | False | -0.02 -> -0.02 | 0 -> 0 | bowl 22 -> 112 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); bowl 78 -> 388 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
| PrepareSoupServing:0 | False | -0.13 -> -0.86 | 0 -> 0 | ladle 7 -> 238 (moved 1.5 -> 58.9, tilt 1.1 -> 65.4); pot 208 -> 1458 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); bowl 104 -> 520 (moved 1.2 -> 1.1, tilt 1.2 -> 1.2) |
| PlateSteakMeal:0 | False | -0.22 -> -0.21 | 0 -> 0 | plate 36 -> 786 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); tray 158 -> 947 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); steak 15 -> 162 (moved 0.2 -> 0.1, tilt 0.0 -> 0.1); asparagus 4 -> 32 (moved 0.7 -> 1.8, tilt 2.9 -> 11.0); broccoli 14 -> 70 (moved 1.1 -> 2.0, tilt 0.1 -> 4.2) |
| LoadDishwasher:0 | False | -0.1 -> -0.1 | 0 -> 0 | cup 11 -> 11 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); bowl 13 -> 65 (moved 0.0 -> 0.1, tilt 0.0 -> 0.2) |
| WashLettuce:0 | False | -0.03 -> -0.03 | 0 -> 0 | lettuce 69 -> 311 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); colander 138 -> 482 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
| SetupWineGlasses:0 | False | -0.01 -> -0.01 | 0 -> 0 | plate 67 -> 666 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); plate 38 -> 847 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); wine_glass 49 -> 247 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0); wine_glass 49 -> 247 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |

## Tasks without objects, and one more with

| task:seed | equal state hash | deepest object contact mm | warnings | objects: g before -> after (moved mm, tilt deg: before -> after) |
|---|---|---|---|---|
| NavigateKitchen:0 | True | 0.0 -> 0.0 | 0 -> 0 |  |
| OpenStandMixerHead:0 | True | 0.0 -> 0.0 | 0 -> 0 |  |
| OpenElectricKettleLid:0 | True | 0.0 -> 0.0 | 0 -> 0 |  |
| TurnOnMicrowave:0 | False | -0.06 -> -0.04 | 0 -> 0 | steak 13 -> 135 (moved 0.3 -> 0.8, tilt 1.1 -> 2.7); plate 13 -> 279 (moved 0.0 -> 0.0, tilt 0.0 -> 0.0) |
