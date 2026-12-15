# PickPlaceCan (the most costly configuration of the spread): run time by setting, 15 interleaved repetitions each

spread.py --env PickPlaceCan --seed 0 (scripted grasp, lift, 5 s hold), OMP/OPENBLAS/MKL threads = 1. Batch 1: as is (A), impratio 1e3, 1e4, NoSlip 10, interleaved A,1e3,1e4,NoSlip per repetition. Batch 2: as is (A2), impratio 3e3 (final), interleaved. Exports: A = pinned-nodiff; 1e3 = pinned-7fe95cf6c9f9b529; 3e3 = pinned-314cfe7a830d2e9d (same source as the final fix.diff export pinned-df2f85d3da480b18); 1e4 = pinned-d876fb064142f033; NoSlip 10 = pinned-df79582dd702a7da.

| setting | process_s median (quartiles) | vs as is | paired | loop_s median | vs as is | hold_loop_s median | vs as is | hold rot ° |
|---|---|---|---|---|---|---|---|---|
| A | 4.051 (4.000–4.360) | +0.0 % | +0.0 % | 1.979 | +0.0 % | 0.741 | +0.0 % | 0.413 |
| 1e3 | 4.194 (4.131–4.722) | +3.5 % | +3.3 % | 2.120 | +7.1 % | 0.809 | +9.1 % | 0.121 |
| 1e4 | 4.307 (4.166–4.795) | +6.3 % | +4.8 % | 2.186 | +10.5 % | 0.895 | +20.8 % | 0.032 |
| ns10 | 4.359 (4.310–4.576) | +7.6 % | +9.0 % | 2.252 | +13.8 % | 0.933 | +25.9 % | 0.021 |
| A2 | 3.899 (3.808–4.020) | +0.0 % | +0.0 % | 1.874 | +0.0 % | 0.714 | +0.0 % | 0.413 |
| 3e3 | 4.038 (3.968–4.123) | +3.6 % | +4.2 % | 2.057 | +9.7 % | 0.798 | +11.8 % | 0.070 |
