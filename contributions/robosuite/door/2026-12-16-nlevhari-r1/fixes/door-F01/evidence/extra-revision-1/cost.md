# Cost of door-F01 extra revision 1

The 103 end-to-end pairs cover three Door recordings and ten other environment configurations. The baseline is the pin with the empty case base. A and B run in fresh serial processes, with the starting side alternating across pairs. Door uses `run.py --no-log` and records `wall_s` and `peak_rss_mb`. The other configurations run the saved spread with the same inputs and measure wall time and peak RSS of the child. The Lift `joint` task includes the disabled action and re-enable. The Door benchmark provides three supported recordings. Repeated pairs use those recorded inputs. [Commands and task definitions](README.md) · [Integration-state checks](spread.md)

All completed pairs are included. The runner retried after PJL’s free-memory guard refused to start a child. The 5% check uses the ratio of the wall-time medians. The drop-one column shows the range of those ratios when omitting each pair in turn. For Lift JOINT_TORQUE and PandaOmron Lift, this sensitivity range crosses 5% even after 19 pairs. The point estimates are 4.49% and 2.65%.

## Pinned simulator versus revised fix

Task | Pairs | Pinned and revised wall medians [range] in s | Change | Drop-one-pair range | Pinned and revised RSS medians [range] in MiB | Change | Same integration state
---|---|---|---|---|---|---|---
Door0 | 7 | 8.170 [7.580, 9.870] → 8.360 [7.510, 9.690] | +2.33% | +2.45% to +3.62% | 759.200 [737.900, 779.300] → 759.800 [737.000, 805.000] | +0.08% | False
Door1 | 5 | 8.320 [7.240, 9.870] → 8.240 [7.110, 9.350] | -0.96% | -9.11% to -1.46% | 766.500 [738.000, 777.000] → 757.700 [738.800, 802.000] | -1.15% | False
Door2 | 7 | 8.230 [8.150, 9.100] → 8.520 [7.440, 9.610] | +3.52% | +1.26% to +4.57% | 757.600 [732.500, 785.300] → 769.700 [737.200, 790.700] | +1.60% | False
bare | 5 | 5.659 [5.139, 16.087] → 5.882 [5.187, 6.275] | +3.95% | -11.30% to +2.03% | 732.703 [721.746, 762.582] → 722.879 [709.461, 726.266] | -1.34% | False
hand | 5 | 5.684 [5.088, 6.464] → 5.611 [5.450, 11.331] | -1.29% | -0.18% to +4.75% | 814.688 [808.691, 844.992] → 841.945 [811.688, 863.633] | +3.35% | False
iiwa | 5 | 7.512 [6.628, 13.809] → 7.429 [6.691, 15.241] | -1.10% | +1.45% to +4.60% | 735.977 [728.844, 736.117] → 730.484 [727.250, 735.758] | -0.75% | True
joint | 19 | 4.878 [3.717, 7.219] → 5.097 [3.829, 7.608] | +4.49% | +2.03% to +7.01% | 627.684 [623.469, 630.602] → 628.344 [621.578, 631.387] | +0.11% | False
mobile | 19 | 6.896 [5.189, 21.160] → 7.079 [5.127, 10.125] | +2.65% | -0.52% to +7.11% | 1082.469 [1036.199, 1159.590] → 1050.152 [1029.148, 1151.316] | -2.99% | False
other | 3 | 5.906 [5.820, 6.040] → 5.572 [5.413, 5.687] | -5.66% | -7.38% to -5.35% | 913.121 [910.992, 990.445] → 928.145 [898.707, 955.617] | +1.65% | True
pair | 3 | 6.614 [6.430, 8.078] → 6.828 [6.398, 7.671] | +3.24% | -4.24% to +1.40% | 1063.531 [1023.777, 1099.695] → 1033.512 [986.582, 1064.984] | -2.82% | False
panda | 3 | 6.821 [6.438, 8.687] → 6.699 [6.460, 7.112] | -1.80% | -13.00% to +4.16% | 637.930 [632.312, 640.711] → 640.293 [633.750, 640.359] | +0.37% | False
sawyer | 17 | 6.098 [4.616, 8.408] → 6.024 [4.545, 8.651] | -1.22% | -2.64% to -0.55% | 956.855 [921.699, 1011.699] → 946.559 [916.039, 1030.699] | -1.08% | True
varied | 5 | 5.557 [5.230, 6.134] → 5.786 [5.605, 6.563] | +4.12% | +0.07% to +4.32% | 770.840 [735.492, 789.953] → 761.883 [737.312, 812.910] | -1.16% | False

Pinned and revised values for each pair. Wall time in s and peak RSS in MiB.

Task | Pair | A wall | B wall | A RSS | B RSS | A state hash prefix | B state hash prefix
---|---|---|---|---|---|---|---
Door0 | 0 | 9.870 | 9.690 | 759.20 | 805.00 | 315c863ea469fc74 | 6b322a0bd59f2566
Door0 | 1 | 8.330 | 9.270 | 737.90 | 759.80 | 315c863ea469fc74 | 6b322a0bd59f2566
Door0 | 2 | 7.580 | 7.760 | 772.50 | 737.00 | 315c863ea469fc74 | 6b322a0bd59f2566
Door0 | 3 | 7.780 | 7.510 | 742.90 | 775.80 | 315c863ea469fc74 | 6b322a0bd59f2566
Door0 | 4 | 8.240 | 8.620 | 769.50 | 749.60 | 315c863ea469fc74 | 6b322a0bd59f2566
Door0 | 5 | 7.750 | 7.980 | 779.30 | 737.40 | 315c863ea469fc74 | 6b322a0bd59f2566
Door0 | 6 | 8.170 | 8.360 | 743.20 | 771.10 | 315c863ea469fc74 | 6b322a0bd59f2566
Door1 | 0 | 9.870 | 9.350 | 741.60 | 738.80 | 914defa43dd40d6f | 8fef102b244e71c8
Door1 | 1 | 8.810 | 8.240 | 738.00 | 802.00 | 914defa43dd40d6f | 8fef102b244e71c8
Door1 | 2 | 8.320 | 7.330 | 767.10 | 743.30 | 914defa43dd40d6f | 8fef102b244e71c8
Door1 | 3 | 7.240 | 7.110 | 777.00 | 757.70 | 914defa43dd40d6f | 8fef102b244e71c8
Door1 | 4 | 8.320 | 8.640 | 766.50 | 772.50 | 914defa43dd40d6f | 8fef102b244e71c8
Door2 | 0 | 9.100 | 8.920 | 750.60 | 769.70 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
Door2 | 1 | 8.180 | 8.520 | 758.40 | 742.40 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
Door2 | 2 | 8.230 | 7.670 | 752.20 | 784.60 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
Door2 | 3 | 8.960 | 7.440 | 759.70 | 790.70 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
Door2 | 4 | 8.150 | 9.610 | 785.30 | 784.80 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
Door2 | 5 | 8.160 | 8.400 | 732.50 | 758.20 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
Door2 | 6 | 8.480 | 8.640 | 757.60 | 737.20 | da0c1a7f0e713bd0 | 00bd5ae11c7074c6
bare | 0 | 6.897 | 5.882 | 732.70 | 726.27 | a48b392d5cd79108 | 275f320520bef319
bare | 1 | 5.407 | 6.035 | 723.67 | 725.95 | a48b392d5cd79108 | 275f320520bef319
bare | 2 | 5.139 | 5.255 | 762.58 | 722.88 | a48b392d5cd79108 | 275f320520bef319
bare | 3 | 16.087 | 6.275 | 745.84 | 709.46 | a48b392d5cd79108 | 275f320520bef319
bare | 4 | 5.659 | 5.187 | 721.75 | 720.96 | a48b392d5cd79108 | 275f320520bef319
hand | 0 | 6.423 | 11.331 | 814.69 | 850.73 | b3f22b03a95c54e1 | 3fea9127d6ab7a42
hand | 1 | 5.088 | 5.611 | 814.60 | 863.63 | b3f22b03a95c54e1 | 3fea9127d6ab7a42
hand | 2 | 5.244 | 5.475 | 808.69 | 841.95 | b3f22b03a95c54e1 | 3fea9127d6ab7a42
hand | 3 | 6.464 | 6.611 | 839.15 | 813.54 | b3f22b03a95c54e1 | 3fea9127d6ab7a42
hand | 4 | 5.684 | 5.450 | 844.99 | 811.69 | b3f22b03a95c54e1 | 3fea9127d6ab7a42
iiwa | 0 | 13.809 | 15.241 | 736.12 | 730.48 | 262afa5ae5be4ceb | 262afa5ae5be4ceb
iiwa | 1 | 7.512 | 7.429 | 735.98 | 727.25 | 262afa5ae5be4ceb | 262afa5ae5be4ceb
iiwa | 2 | 6.628 | 6.691 | 728.84 | 729.45 | 262afa5ae5be4ceb | 262afa5ae5be4ceb
iiwa | 3 | 7.706 | 8.086 | 736.09 | 731.77 | 262afa5ae5be4ceb | 262afa5ae5be4ceb
iiwa | 4 | 6.895 | 7.187 | 732.47 | 735.76 | 262afa5ae5be4ceb | 262afa5ae5be4ceb
joint | 0 | 5.075 | 5.535 | 628.76 | 628.06 | 603fc1b179b62760 | 86eaed42de692301
joint | 1 | 5.250 | 4.562 | 628.41 | 628.64 | 603fc1b179b62760 | 86eaed42de692301
joint | 2 | 4.650 | 4.469 | 624.64 | 628.57 | 603fc1b179b62760 | 86eaed42de692301
joint | 3 | 4.972 | 5.816 | 627.32 | 628.88 | 603fc1b179b62760 | 86eaed42de692301
joint | 4 | 6.433 | 5.212 | 627.86 | 628.79 | 603fc1b179b62760 | 86eaed42de692301
joint | 5 | 4.977 | 5.811 | 627.16 | 624.50 | 603fc1b179b62760 | 86eaed42de692301
joint | 6 | 4.973 | 5.985 | 628.63 | 628.91 | 603fc1b179b62760 | 86eaed42de692301
joint | 7 | 4.315 | 5.757 | 629.41 | 628.64 | 603fc1b179b62760 | 86eaed42de692301
joint | 8 | 3.717 | 4.018 | 629.22 | 627.17 | 603fc1b179b62760 | 86eaed42de692301
joint | 9 | 4.576 | 3.952 | 628.34 | 621.58 | 603fc1b179b62760 | 86eaed42de692301
joint | 10 | 3.778 | 3.829 | 626.43 | 629.71 | 603fc1b179b62760 | 86eaed42de692301
joint | 11 | 4.878 | 5.097 | 627.44 | 627.96 | 603fc1b179b62760 | 86eaed42de692301
joint | 12 | 6.436 | 5.378 | 625.84 | 631.39 | 603fc1b179b62760 | 86eaed42de692301
joint | 13 | 4.577 | 4.694 | 623.47 | 628.34 | 603fc1b179b62760 | 86eaed42de692301
joint | 14 | 4.612 | 4.041 | 630.60 | 625.02 | 603fc1b179b62760 | 86eaed42de692301
joint | 15 | 5.330 | 5.409 | 627.59 | 624.51 | 603fc1b179b62760 | 86eaed42de692301
joint | 16 | 7.219 | 7.608 | 626.54 | 624.59 | 603fc1b179b62760 | 86eaed42de692301
joint | 17 | 4.756 | 4.953 | 627.68 | 630.94 | 603fc1b179b62760 | 86eaed42de692301
joint | 18 | 4.085 | 4.619 | 630.16 | 625.77 | 603fc1b179b62760 | 86eaed42de692301
mobile | 0 | 6.896 | 8.622 | 1115.93 | 1150.03 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 1 | 6.049 | 6.658 | 1079.48 | 1032.73 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 2 | 5.993 | 6.710 | 1083.77 | 1040.85 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 3 | 7.037 | 8.398 | 1045.95 | 1032.54 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 4 | 6.874 | 6.782 | 1083.76 | 1124.69 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 5 | 9.560 | 10.125 | 1092.15 | 1134.51 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 6 | 9.570 | 8.404 | 1047.86 | 1034.30 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 7 | 9.430 | 5.733 | 1037.94 | 1034.56 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 8 | 6.751 | 6.604 | 1159.59 | 1039.17 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 9 | 5.189 | 5.127 | 1038.20 | 1108.81 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 10 | 5.922 | 8.842 | 1036.20 | 1034.82 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 11 | 8.046 | 8.350 | 1116.71 | 1143.72 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 12 | 21.160 | 9.273 | 1082.47 | 1151.32 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 13 | 5.716 | 6.199 | 1072.58 | 1078.34 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 14 | 8.614 | 6.399 | 1111.06 | 1040.57 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 15 | 13.293 | 7.079 | 1106.86 | 1029.15 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 16 | 7.102 | 7.671 | 1103.64 | 1102.05 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 17 | 6.150 | 8.041 | 1058.19 | 1050.15 | d631a01ddbb04bc9 | 78d5068324242d19
mobile | 18 | 6.002 | 5.983 | 1062.11 | 1051.04 | d631a01ddbb04bc9 | 78d5068324242d19
other | 0 | 5.906 | 5.687 | 910.99 | 955.62 | 07ed99216f74e66f | 07ed99216f74e66f
other | 1 | 6.040 | 5.572 | 913.12 | 898.71 | 07ed99216f74e66f | 07ed99216f74e66f
other | 2 | 5.820 | 5.413 | 990.45 | 928.14 | 07ed99216f74e66f | 07ed99216f74e66f
pair | 0 | 8.078 | 7.671 | 1063.53 | 1033.51 | ff924497e5bf415e | 6500ce452eb34d65
pair | 1 | 6.614 | 6.398 | 1099.70 | 986.58 | ff924497e5bf415e | 6500ce452eb34d65
pair | 2 | 6.430 | 6.828 | 1023.78 | 1064.98 | ff924497e5bf415e | 6500ce452eb34d65
panda | 0 | 6.821 | 7.112 | 632.31 | 640.36 | 62c0c80fad9f6bdf | d2f893b4b5407d0a
panda | 1 | 8.687 | 6.460 | 640.71 | 633.75 | 62c0c80fad9f6bdf | d2f893b4b5407d0a
panda | 2 | 6.438 | 6.699 | 637.93 | 640.29 | 62c0c80fad9f6bdf | d2f893b4b5407d0a
sawyer | 0 | 7.168 | 5.420 | 931.34 | 928.57 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 1 | 6.510 | 8.651 | 1011.70 | 966.83 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 2 | 5.392 | 5.891 | 1008.64 | 1002.07 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 3 | 5.604 | 6.476 | 995.60 | 916.04 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 4 | 5.677 | 6.079 | 971.65 | 921.45 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 5 | 6.098 | 6.890 | 948.84 | 1016.00 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 6 | 6.148 | 7.448 | 965.90 | 932.52 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 7 | 5.082 | 5.067 | 947.21 | 920.33 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 8 | 5.417 | 4.643 | 925.24 | 923.56 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 9 | 4.616 | 4.545 | 923.17 | 927.75 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 10 | 8.408 | 7.673 | 963.18 | 958.56 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 11 | 8.155 | 6.634 | 979.73 | 955.78 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 12 | 5.997 | 5.673 | 951.87 | 946.56 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 13 | 6.670 | 6.815 | 929.89 | 965.83 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 14 | 6.072 | 6.024 | 921.70 | 980.33 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 15 | 6.251 | 5.554 | 956.86 | 920.96 | c4f54c20055f284b | c4f54c20055f284b
sawyer | 16 | 6.140 | 5.834 | 992.43 | 1030.70 | c4f54c20055f284b | c4f54c20055f284b
varied | 0 | 6.056 | 6.563 | 789.95 | 775.59 | 89f59b03ea96a97a | 3459aabc47bc33aa
varied | 1 | 5.557 | 5.782 | 770.84 | 737.31 | 89f59b03ea96a97a | 3459aabc47bc33aa
varied | 2 | 5.532 | 5.605 | 774.11 | 761.88 | 89f59b03ea96a97a | 3459aabc47bc33aa
varied | 3 | 5.230 | 5.786 | 766.18 | 741.16 | 89f59b03ea96a97a | 3459aabc47bc33aa
varied | 4 | 6.134 | 5.839 | 735.49 | 812.91 | 89f59b03ea96a97a | 3459aabc47bc33aa

## Rejected fix versus revised fix

Five additional pairs per Lift configuration use the saved rejected export as C. Each rejected export was warmed before measurement. The paused torque rollout changes at re-enable as intended. PandaOmron Lift produces the same full integration hash on C and B. Both median wall times fall, with a wider spread for PandaOmron Lift.

Task | Pairs | Rejected and revised wall medians [range] in s | Change | Drop-one-pair range | Rejected and revised RSS medians [range] in MiB | Change | Same integration state
---|---|---|---|---|---|---|---
joint | 5 | 5.398 [5.188, 6.727] → 5.018 [4.527, 9.838] | -7.04% | -9.42% to +0.76% | 625.457 [621.797, 631.426] → 626.797 [623.812, 632.043] | +0.21% | False
mobile | 5 | 9.337 [6.661, 13.471] → 9.269 [7.470, 13.670] | -0.73% | -6.70% to +15.63% | 1054.457 [1033.023, 1131.992] → 1066.078 [1024.789, 1120.754] | +1.10% | True

Rejected and revised values for each pair. Wall time in s and peak RSS in MiB.

Task | Pair | C wall | B wall | C RSS | B RSS | C state hash prefix | B state hash prefix
---|---|---|---|---|---|---|---
joint | 0 | 5.190 | 4.954 | 631.43 | 623.81 | 73bba57a99beca2c | 86eaed42de692301
joint | 1 | 6.727 | 5.018 | 625.32 | 626.80 | 73bba57a99beca2c | 86eaed42de692301
joint | 2 | 5.820 | 9.838 | 621.80 | 632.04 | 73bba57a99beca2c | 86eaed42de692301
joint | 3 | 5.398 | 5.714 | 630.08 | 630.08 | 73bba57a99beca2c | 86eaed42de692301
joint | 4 | 5.188 | 4.527 | 625.46 | 625.46 | 73bba57a99beca2c | 86eaed42de692301
mobile | 0 | 9.941 | 7.470 | 1054.46 | 1024.79 | 78d5068324242d19 | 78d5068324242d19
mobile | 1 | 7.106 | 9.744 | 1033.02 | 1031.76 | 78d5068324242d19 | 78d5068324242d19
mobile | 2 | 6.661 | 9.269 | 1131.99 | 1066.08 | 78d5068324242d19 | 78d5068324242d19
mobile | 3 | 13.471 | 13.670 | 1116.02 | 1088.39 | 78d5068324242d19 | 78d5068324242d19
mobile | 4 | 9.337 | 8.717 | 1048.83 | 1120.75 | 78d5068324242d19 | 78d5068324242d19
