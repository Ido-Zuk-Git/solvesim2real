# Side effects (scripts/side_effects.py)

median (min to max)

| test | side | runs | end reasons | marks_wiped | end_time_s | press_force_median_N | press_force_max_N | pad_tilt_max_deg | force_over_60N_steps | episode_return |
|---|---|---|---|---|---|---|---|---|---|---|
| flips | as_is | 20 | {'wiped': 20} | 100 (100 to 100) | 15.4 (7.95 to 24.9) | 10.5 (7.83 to 14.5) | 25.2 (14.9 to 33) | 0.505 (0.283 to 1.17) | 0 (0 to 1) | 165 (153 to 190) |
| flips | fix | 20 | {'time_out': 8, 'wiped': 12} | 100 (28 to 100) | 20.6 (8.9 to 25) | 10.6 (7.66 to 14.4) | 31 (18.7 to 43.1) | 0.471 (0.213 to 1.11) | 0 (0 to 1) | 166 (66.1 to 180) |
| flips_last | as_is | 20 | {'time_out': 1, 'wiped': 19} | 100 (98 to 100) | 15.8 (6.55 to 25) | 11 (8.38 to 14.9) | 22.4 (16.1 to 32.6) | 0.581 (0.287 to 1.16) | 0 (0 to 1) | 171 (154 to 181) |
| flips_last | fix | 20 | {'time_out': 9, 'wiped': 11} | 100 (45 to 100) | 22.1 (6.75 to 25) | 10.8 (8.57 to 19.1) | 28.7 (19.6 to 45.4) | 0.45 (0.118 to 1.06) | 0 (0 to 1) | 161 (91.8 to 184) |
| flips_paces | as_is | 30 | {'wiped': 30} | 100 (100 to 100) | 8.75 (5.45 to 12.4) | 10.3 (6.46 to 18.1) | 28 (16 to 46.5) | 0.724 (0.304 to 1.7) | 0 (0 to 1) | 156 (150 to 162) |
| flips_paces | fix | 30 | {'wiped': 30} | 100 (100 to 100) | 10.7 (5.9 to 14.9) | 10.7 (6.84 to 17.4) | 38.6 (19.3 to 79.9) | 0.663 (0.303 to 1.64) | 0 (0 to 3) | 158 (150 to 166) |
| flips_pr878 | as_is | 20 | {'time_out': 5, 'wiped': 15} | 100 (54 to 100) | 17.5 (9.15 to 25) | 4.37 (3.32 to 5.15) | 8.53 (6.21 to 11.5) | 0.564 (0.26 to 0.711) | 0 (0 to 0) | 169 (106 to 189) |
| flips_pr878 | fix | 20 | {'time_out': 14, 'wiped': 6} | 66.5 (9 to 100) | 25 (16.7 to 25) | 4.12 (2.98 to 5.28) | 11.7 (7 to 16) | 0.476 (0.226 to 0.625) | 0 (0 to 0) | 124 (34.5 to 191) |
