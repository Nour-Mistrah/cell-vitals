# Results

All numbers are errors in health points (lower is better), except R2.

## Baselines, on the 25 validation cells

| Model | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| naive | 3.51 | 3.27 to 3.76 | 2.80 | 1.30 | 8.33 | 4.41 | -0.00 |
| age_only | 2.75 | 2.24 to 3.32 | 1.35 | 2.06 | 6.67 | 3.58 | 0.34 |

## Leak checks, on the training cells (5 folds by cell)

Naive error in these folds: 3.49

| Feature alone | Group | MAE |
| --- | --- | --- |
| v_slope | voltage | 1.40 |
| d_v_slope | change | 1.53 |
| d_v_05 | change | 1.85 |
| d_v_03 | change | 1.98 |
| d_v_mean | change | 1.98 |
| v_05 | voltage | 2.05 |
| v_bend | voltage | 2.05 |
| v_04 | voltage | 2.16 |
| d_v_01 | change | 2.23 |
| v_mean | voltage | 2.27 |
| v_03 | voltage | 2.28 |
| cycle | age | 2.36 |
| v_02 | voltage | 2.41 |
| v_01 | voltage | 2.58 |
| lab_resistance | lab only | 3.08 |
| d_t_rise | change | 3.11 |
| t_end | temperature | 3.36 |
| t_start | temperature | 3.37 |
| t_rise | temperature | 3.37 |

| Check | Result | Passed |
| --- | --- | --- |
| 1. No single feature is almost perfect | best alone: v_slope, 1.40 | yes |
| 2. Shuffled health gives no skill | 3.54 shuffled, 3.49 naive, 0.71 with real health | yes |
| 3. Nothing after 0.55 Ah is used | 452 samples of 5 cells built again without 79,335 later readings, biggest change 0.000000 | yes |
| 4. No forbidden column | found: 0 | yes |
