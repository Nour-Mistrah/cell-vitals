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

## Linear models

Settings chosen in 5 folds of the training cells. Scores are on the 25 validation cells.

| Model | Setting | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| linear | none | 0.87 | 0.71 to 1.05 | 0.67 | 0.89 | 1.40 | 1.03 | 0.95 |
| ridge | strength 0.1 | 0.87 | 0.72 to 1.04 | 0.70 | 0.88 | 1.36 | 1.03 | 0.95 |
| lasso | strength 0.001 | 0.90 | 0.75 to 1.07 | 0.80 | 0.87 | 1.24 | 1.05 | 0.94 |
| elastic_net | strength 0.001, lasso share 0.8 | 0.93 | 0.77 to 1.09 | 0.85 | 0.88 | 1.23 | 1.08 | 0.94 |
| linear_with_lab | none | 0.89 | 0.71 to 1.08 | 0.68 | 0.90 | 1.42 | 1.04 | 0.94 |
| ridge_with_lab | strength 0.1 | 0.88 | 0.72 to 1.07 | 0.70 | 0.89 | 1.37 | 1.04 | 0.94 |
| lasso_with_lab | strength 0.001 | 0.90 | 0.75 to 1.06 | 0.80 | 0.87 | 1.24 | 1.05 | 0.94 |
| elastic_net_with_lab | strength 0.001, lasso share 0.8 | 0.92 | 0.77 to 1.08 | 0.85 | 0.87 | 1.22 | 1.08 | 0.94 |

Errors in the training folds:

| Model | MAE |
| --- | --- |
| linear | 0.87 |
| ridge | 0.87 |
| lasso | 0.90 |
| elastic_net | 0.92 |
| linear_with_lab | 0.87 |
| ridge_with_lab | 0.87 |
| lasso_with_lab | 0.90 |
| elastic_net_with_lab | 0.92 |

Lasso keeps 13 of 18 features. Weight = health points per one standard deviation of the feature.

| Feature | Weight |
| --- | --- |
| v_04 | -8.84 |
| d_v_03 | +7.12 |
| v_05 | +5.46 |
| d_v_01 | -4.45 |
| v_02 | +4.13 |
| v_slope | +4.06 |
| d_v_slope | -2.66 |
| v_01 | -1.71 |
| cycle | -1.39 |
| v_bend | +0.16 |
| d_t_rise | +0.12 |
| t_start | -0.11 |
| t_rise | +0.07 |

Dropped: v_mean, v_03, d_v_mean, d_v_05, t_end

Adding one group at a time (ridge, strength 1, training folds):

| Features | MAE |
| --- | --- |
| voltage | 1.13 |
| + change | 1.15 |
| + temperature | 1.16 |
| + age | 0.90 |
| + lab only | 0.90 |

## KNN, decision tree and SVM

Settings chosen in 5 folds of the training cells. Scores are on the 25 validation cells.

| Model | Setting | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| knn | 15 neighbours | 0.82 | 0.64 to 1.03 | 0.70 | 0.98 | 0.97 | 1.05 | 0.94 |
| tree | depth 6 | 0.82 | 0.69 to 0.96 | 0.71 | 0.91 | 1.08 | 1.09 | 0.94 |
| svr | C 10, gamma 0.01 | 0.68 | 0.50 to 0.87 | 0.62 | 0.68 | 0.89 | 0.81 | 0.97 |

All settings tried (training folds):

| Model | Setting | MAE |
| --- | --- | --- |
| knn | 5 neighbours | 0.88 |
| knn | 15 neighbours | 0.86 |
| knn | 50 neighbours | 0.88 |
| tree | depth 3 | 1.26 |
| tree | depth 4 | 1.01 |
| tree | depth 5 | 0.89 |
| tree | depth 6 | 0.83 |
| tree | depth 7 | 0.80 |
| tree | depth 8 | 0.79 |
| svr | C 1, gamma 0.003 | 0.79 |
| svr | C 1, gamma 0.01 | 0.69 |
| svr | C 1, gamma 0.03 | 0.67 |
| svr | C 10, gamma 0.003 | 0.68 |
| svr | C 10, gamma 0.01 | 0.64 |
| svr | C 10, gamma 0.03 | 0.67 |
| svr | C 100, gamma 0.003 | 0.65 |
| svr | C 100, gamma 0.01 | 0.67 |
| svr | C 100, gamma 0.03 | 0.73 |

Which features are needed (training folds, MAE):

| Model | voltage | voltage + age | all 18 |
| --- | --- | --- | --- |
| ridge | 1.13 | 0.89 | 0.87 |
| knn | 1.09 | 0.79 | 0.86 |
| tree | 1.15 | 0.87 | 0.83 |
| svr | 1.00 | 0.72 | 0.64 |

The first levels of the tree are drawn in notes/tree.png.

## Random forest and LightGBM

Settings chosen in 5 folds of the training cells. Scores are on the 25 validation cells.

| Model | Setting | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| random_forest | smallest leaf 1 | 0.68 | 0.51 to 0.87 | 0.58 | 0.64 | 0.92 | 0.85 | 0.96 |
| lightgbm | 7 leaves, smallest leaf 20, features 1.0, 600 trees | 0.63 | 0.49 to 0.79 | 0.55 | 0.63 | 0.84 | 0.75 | 0.97 |

The same models with 5 seeds (validation):

| Model | Average MAE | Lowest | Highest |
| --- | --- | --- | --- |
| random_forest | 0.67 | 0.67 | 0.68 |
| lightgbm | 0.63 | 0.63 | 0.63 |

Overfitting check:

| Model | Cells it learned from | New cells |
| --- | --- | --- |
| random_forest | 0.14 | 0.68 |
| lightgbm | 0.37 | 0.63 |

All settings tried (training folds):

| Model | Setting | MAE |
| --- | --- | --- |
| random_forest | smallest leaf 1 | 0.65 |
| random_forest | smallest leaf 10 | 0.66 |
| lightgbm | 7 leaves, smallest leaf 20, features 0.5, 499 trees | 0.70 |
| lightgbm | 7 leaves, smallest leaf 20, features 1.0, 600 trees | 0.67 |
| lightgbm | 7 leaves, smallest leaf 100, features 0.5, 435 trees | 0.72 |
| lightgbm | 7 leaves, smallest leaf 100, features 1.0, 234 trees | 0.70 |
| lightgbm | 15 leaves, smallest leaf 20, features 0.5, 465 trees | 0.71 |
| lightgbm | 15 leaves, smallest leaf 20, features 1.0, 174 trees | 0.68 |
| lightgbm | 15 leaves, smallest leaf 100, features 0.5, 436 trees | 0.74 |
| lightgbm | 15 leaves, smallest leaf 100, features 1.0, 308 trees | 0.71 |
| lightgbm | 31 leaves, smallest leaf 20, features 0.5, 566 trees | 0.73 |
| lightgbm | 31 leaves, smallest leaf 20, features 1.0, 165 trees | 0.68 |
| lightgbm | 31 leaves, smallest leaf 100, features 0.5, 483 trees | 0.74 |
| lightgbm | 31 leaves, smallest leaf 100, features 1.0, 333 trees | 0.72 |

Which features are needed (training folds, MAE):

| Model | voltage | voltage + age | all 18 |
| --- | --- | --- | --- |
| random_forest | 1.10 | 0.71 | 0.65 |
| lightgbm | 1.04 | 0.74 | 0.67 |

## Small neural networks

Sizes chosen in 5 folds of the training cells. Scores are on the 25 validation cells.

| Model | Setting | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| mlp | size 64 | 0.81 | 0.60 to 1.05 | 0.63 | 0.79 | 1.10 | 0.95 | 0.95 |
| cnn | size 16 | 1.03 | 0.79 to 1.29 | 0.78 | 1.18 | 1.54 | 1.52 | 0.88 |
| cnn_age | size 16 | 0.74 | 0.55 to 0.94 | 0.59 | 0.69 | 1.04 | 0.93 | 0.96 |

The same models with 5 seeds (validation):

| Model | Average MAE | Lowest | Highest |
| --- | --- | --- | --- |
| mlp | 0.71 | 0.65 | 0.81 |
| cnn | 0.98 | 0.95 | 1.03 |
| cnn_age | 0.77 | 0.74 | 0.78 |

Overfitting check:

| Model | Cells it learned from | New cells |
| --- | --- | --- |
| mlp | 0.57 | 0.81 |
| cnn | 0.77 | 1.03 |
| cnn_age | 0.62 | 0.74 |

All sizes tried (training folds):

| Model | Setting | MAE |
| --- | --- | --- |
| mlp | size 16 | 0.75 |
| mlp | size 64 | 0.72 |
| cnn | size 16 | 1.03 |
| cnn | size 64 | 1.06 |
| cnn_age | size 16 | 0.79 |
| cnn_age | size 64 | 0.79 |

cnn sees only the curves. cnn_age also sees the number of cycles. mlp sees all 18 features.

## Weak or OK

Weak = health below 90%. Validation: 339 weak samples of 1968, from 25 cells.

| Model | Weak found | Weak missed | False alarms | OK said OK | Share of weak found | Share of alarms that are right |
| --- | --- | --- | --- | --- | --- | --- |
| age_only | 112 | 227 | 114 | 1515 | 33% | 50% |
| naive_bayes | 282 | 57 | 109 | 1520 | 83% | 72% |
| logistic_regression | 312 | 27 | 24 | 1605 | 92% | 93% |
| lightgbm | 309 | 30 | 18 | 1611 | 91% | 94% |

Logistic regression strength C 10, chosen in the training folds.

How many mistakes are border cases (true health 89 to 91%):

| Model | Mistakes | Within 1 point of the limit |
| --- | --- | --- |
| age_only | 341 | 50 |
| naive_bayes | 166 | 47 |
| logistic_regression | 51 | 33 |
| lightgbm | 48 | 34 |

The tables are drawn in notes/weak_or_ok.png.

All number models with the 90% limit (from the saved predictions):

| Model | Weak found | Weak missed | False alarms | All mistakes |
| --- | --- | --- | --- | --- |
| svr | 319 | 20 | 19 | 39 |
| knn | 311 | 28 | 17 | 45 |
| lightgbm | 309 | 30 | 18 | 48 |
| cnn_age | 311 | 28 | 21 | 49 |
| mlp | 313 | 26 | 23 | 49 |
| elastic_net | 310 | 29 | 23 | 52 |
| lasso | 308 | 31 | 23 | 54 |
| random_forest | 300 | 39 | 16 | 55 |
| ridge | 308 | 31 | 29 | 60 |
| linear | 310 | 29 | 32 | 61 |
| tree | 299 | 40 | 35 | 75 |
| cnn | 281 | 58 | 29 | 87 |
| naive | 0 | 339 | 0 | 339 |
| age_only | 112 | 227 | 114 | 341 |



## All models compared

Scores on the 25 validation cells. The last column compares each model with the best one, cell by cell.
If its range includes 0, the difference may be only luck.

| Model | MAE | 95 and above | 90 to 95 | below 90 | Weak or OK mistakes | Training seconds | Worse than the best by |
| --- | --- | --- | --- | --- | --- | --- | --- |
| lightgbm | 0.63 | 0.55 | 0.63 | 0.84 | 48 | 1.5 | best |
| random_forest | 0.68 | 0.58 | 0.64 | 0.92 | 55 | 34.4 | 0.04 (-0.04 to 0.13) |
| svr | 0.68 | 0.62 | 0.68 | 0.89 | 39 | 1.3 | 0.04 (-0.01 to 0.10) |
| cnn_age | 0.74 | 0.59 | 0.69 | 1.04 | 49 | - | 0.11 (0.02 to 0.21) |
| mlp | 0.81 | 0.63 | 0.79 | 1.10 | 49 | - | 0.18 (0.09 to 0.27) |
| tree | 0.82 | 0.71 | 0.91 | 1.08 | 75 | 0.1 | 0.19 (0.10 to 0.28) |
| knn | 0.82 | 0.70 | 0.98 | 0.97 | 45 | 0.0 | 0.19 (0.07 to 0.34) |
| ridge | 0.87 | 0.70 | 0.88 | 1.36 | 60 | 0.1 | 0.24 (0.15 to 0.33) |
| linear | 0.87 | 0.67 | 0.89 | 1.40 | 61 | 0.0 | 0.24 (0.15 to 0.34) |
| lasso | 0.90 | 0.80 | 0.87 | 1.24 | 54 | 1.6 | 0.27 (0.18 to 0.35) |
| elastic_net | 0.93 | 0.85 | 0.88 | 1.23 | 52 | 0.7 | 0.29 (0.20 to 0.38) |
| cnn | 1.03 | 0.78 | 1.18 | 1.54 | 87 | - | 0.40 (0.19 to 0.61) |
| age_only | 2.75 | 1.35 | 2.06 | 6.67 | 341 | - | 2.12 (1.72 to 2.59) |

## Final choice, made before opening the test cells

**SVM (SVR with C 10, gamma 0.01, epsilon 0.2) on all 18 features.**

- Its error is tied with LightGBM, the lowest: 0.68 against 0.63, and the difference may be only luck.
- It had the lowest error in the training folds (0.64) and makes the fewest weak or OK mistakes (39).
- The rule in the playbook was to take the simplest model within 0.2 points, which would be the decision tree. We did not follow it, because the cell by cell comparison shows that the tree is really worse (by 0.10 to 0.28) and it makes 75 weak or OK mistakes.


## Final test

The model learned from 99 cells. Scores are on the 25 test cells, opened once.

| Model | Setting | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| naive | average health | 3.37 | 3.21 to 3.53 | 2.90 | 1.22 | 8.37 | 4.30 | -0.00 |
| age_only | straight line | 2.27 | 2.03 to 2.54 | 1.25 | 1.78 | 6.49 | 3.38 | 0.38 |
| svr | C 10, gamma 0.01 | 0.57 | 0.44 to 0.72 | 0.47 | 0.73 | 0.72 | 0.75 | 0.97 |

Weak or OK (health below 90%), 345 weak samples of 2128:

| Model | Weak found | Weak missed | False alarms |
| --- | --- | --- | --- |
| naive | 0 | 345 | 0 |
| age_only | 116 | 229 | 138 |
| svr | 330 | 15 | 25 |

SVM is better than age only on 25 of 25 cells.
Best cell: b3c10, 0.16. Middle cell: 0.44. Worst cell: b2c24, 1.76.

Accuracy and precision (SVM, test cells): average error with its sign -0.05, spread 0.75.
60% of the answers are within 0.5 points, 87% within 1 point, 98% within 2 points. The largest single error is 5.6 points.

Notes:
- No model was trained or tuned on the test cells. All 124 cells were looked at in T6, before the split, and b1c43, used in the example charts, is a test cell.
- No test cell died very early (the shortest lasted about 420 cycles), so early failures are not tested.
- These are lab cells of one type, all discharged at the same rate.


## Why it works and where it fails

How far each group moves the answer, in health points (SHAP, 150 test samples): voltage 2.40, age 1.26, change 0.61, temperature 0.53.
Top 5 features: v_slope 1.65, cycle 1.26, d_v_03 1.16, v_01 0.86, v_05 0.73.
The 5 worst cells are explained in notes/errors.md.

| Features | 99 learning cells (5 folds) | b2c24 |
| --- | --- | --- |
| With temperature | 0.64 | 1.76 |
| Without temperature | 0.69 | 0.83 |

Taking the middle value of the last readings (test cells, 10 cycles apart):

| Readings | MAE | Within 1 point | Largest error |
| --- | --- | --- | --- |
| 1 | 0.57 | 87% | 5.6 |
| 3 | 0.61 | 84% | 4.4 |
| 5 | 0.75 | 76% | 5.9 |

## Shorter windows

Errors in 5 folds of the 99 learning cells, with the settings of the final model.

| Window | Share of a new battery | MAE with age | Below 90 | MAE without age |
| --- | --- | --- | --- | --- |
| 0.2 Ah | 18% | 0.77 | 1.05 | 1.01 |
| 0.4 Ah | 36% | 0.65 | 0.87 | 0.91 |
| 0.55 Ah | 50% | 0.63 | 0.87 | 0.89 |



## Cycles left until 80%

Error = average difference in cycles. Folds: 94 learning cells. Test: 24 test cells, scored once.
Six cells are left out because the question could not be asked for them.
Sign: above 0 means the model promises too many cycles.

**Health measured in the lab, asked at 95%** (really left in test: 150 to 1090, middle 285)

| Method | Folds | Test | Middle error in % | Sign |
| --- | --- | --- | --- | --- |
| average | 165 | 166 | 34% | -92 |
| straight_line | 1053 | 1134 | 330% | +1134 |
| elastic_net | 81 | 95 | 20% | +7 |
| random_forest | 75 | 61 | 12% | +14 |

**Health measured in the lab, asked at 90%** (really left in test: 60 to 420, middle 115)

| Method | Folds | Test | Middle error in % | Sign |
| --- | --- | --- | --- | --- |
| average | 48 | 53 | 25% | -27 |
| straight_line | 114 | 116 | 92% | +116 |
| elastic_net | 25 | 23 | 10% | -7 |
| random_forest | 24 | 13 | 8% | -2 |

**Health estimated by our model, asked at 95%** (really left in test: 110 to 1320, middle 290)

| Method | Folds | Test | Middle error in % | Sign |
| --- | --- | --- | --- | --- |
| average | 156 | 170 | 34% | -108 |
| straight_line | 977 | 985 | 273% | +880 |
| elastic_net | 89 | 105 | 21% | -11 |
| random_forest | 84 | 88 | 19% | -11 |

**Health estimated by our model, asked at 90%** (really left in test: 40 to 580, middle 105)

| Method | Folds | Test | Middle error in % | Sign |
| --- | --- | --- | --- | --- |
| average | 47 | 57 | 22% | -34 |
| straight_line | 110 | 108 | 85% | +83 |
| elastic_net | 29 | 32 | 10% | -17 |
| random_forest | 26 | 29 | 8% | -19 |



## Home battery 15 against the lab

Home system 15: LFP, 195 Ah when new, 16 cells in series. 1211 complete days.

| | Lab cells | Home battery |
| --- | --- | --- |
| Speed of discharge | 4.0 C, always the same | 0.05 C in the middle, 0.02 to 0.38 |
| Time to use half the battery | 7 minutes | spread over 7 hours of use a day |
| Voltage of one cell in use | 3.07 to 3.49 V | 3.13 to 3.30 V |
| Temperature | 29 to 36 °C | 20 to 32 °C |
| Used each day or cycle | all of it | 75% in the middle |
| Reaches full (over 3.45 V) | every cycle | 69% of days |
| Gets nearly empty (under 3.00 V) | every cycle | 41% of days |
| Both on the same day | every cycle | 23% of days |
| Data recorded | all of it | 59% of the period |

The limits for full and nearly empty are our own choice. The picture is in notes/home_vs_lab.png.


## Capacity of home battery 15

Charge counted from full (over 3.45 V, almost no current) to nearly empty (under 3.10 V without load).
384 times found, 337 used: the others are in short pieces of recording (under 5 days).
19 of 26 quarters have at least 3 measurements.

| Quarter | Measurements | Capacity (Ah, middle) | Half of them between | Compared with the first |
| --- | --- | --- | --- | --- |
| 2016Q3 | 14 | 176.8 | 176.6 and 177.4 | 100% |
| 2016Q4 | 11 | 175.5 | 174.9 and 176.7 | 99% |
| 2017Q1 | 12 | 175.5 | 174.0 and 175.9 | 99% |
| 2017Q2 | 16 | 173.6 | 172.4 and 174.6 | 98% |
| 2017Q3 | 8 | 173.3 | 172.7 and 173.7 | 98% |
| 2017Q4 | 4 | 173.4 | 172.9 and 173.7 | 98% |
| 2018Q1 | 5 | 172.3 | 172.3 and 172.4 | 97% |
| 2018Q2 | 3 | 172.0 | 171.5 and 172.2 | 97% |
| 2019Q2 | 6 | 167.6 | 166.9 and 167.9 | 95% |
| 2019Q4 | 4 | 165.3 | 164.0 and 166.5 | 93% |
| 2020Q1 | 7 | 163.6 | 163.6 and 164.6 | 93% |
| 2020Q2 | 25 | 163.6 | 162.5 and 164.3 | 92% |
| 2020Q3 | 41 | 162.4 | 161.7 and 163.6 | 92% |
| 2021Q3 | 8 | 160.2 | 158.8 and 160.7 | 91% |
| 2021Q4 | 23 | 160.7 | 159.4 and 161.4 | 91% |
| 2022Q1 | 36 | 159.6 | 158.6 and 160.3 | 90% |
| 2022Q2 | 35 | 157.7 | 156.3 and 159.1 | 89% |
| 2022Q3 | 42 | 156.1 | 155.1 and 157.0 | 88% |
| 2022Q4 | 35 | 157.1 | 156.3 and 157.5 | 89% |

The same with other limits for nearly empty (first and last year):

| Limit | First year (Ah) | Last year (Ah) | Loss |
| --- | --- | --- | --- |
| 3.05 V | 179.3 | 160.2 | 11% |
| 3.10 V | 176.8 | 157.4 | 11% |
| 3.15 V | 171.6 | 152.9 | 11% |

Notes:
- 100% means summer 2016, when recording started. The battery was already about one year old.
- Recorded power is only about 83% of voltage x current, so the size in Ah may be off. The loss in % should not be affected.
- The rule to skip pieces under 5 days was chosen after seeing that their values were exact fractions of the normal one.
- The picture is in notes/home_capacity.png.



## Home estimates against the real tests

Both columns are the charge from full to the same "nearly empty" limit, in Ah.
Estimate = middle value of normal use, up to 60 days before and after, without the test day.

**Nearly empty = 3.10 V per cell**

| Home | Test | Measured in the test | Estimate from normal use | Counts | Error |
| --- | --- | --- | --- | --- | --- |
| 15 | 2017-06-05 | no count | 173.8 | 16 | - |
| 15 | 2018-03-05 | no count | 172.3 | 8 | - |
| 15 | 2019-10-12 | 166.9 | 164.3 | 3 | -1.6% |
| 15 | 2022-11-13 | 156.0 | 157.1 | 44 | +0.7% |
| 17 | 2019-05-03 | 141.6 | 140.5 | 40 | -0.8% |
| 17 | 2020-06-27 | 141.2 | 138.9 | 37 | -1.7% |
| 17 | 2021-09-25 | 136.4 | 136.0 | 27 | -0.3% |
| 17 | 2022-03-13 | 148.2 | 145.1 | 20 | -2.1% |
| 19 | 2018-02-20 | no count | too few | 0 | - |
| 19 | 2019-05-09 | no count | too few | 0 | - |

Compared: 6 of 10 tests. Average error 1.2%, largest 2.1%.

**Nearly empty = 3.15 V per cell**

| Home | Test | Measured in the test | Estimate from normal use | Counts | Error |
| --- | --- | --- | --- | --- | --- |
| 15 | 2017-06-05 | 167.8 | 169.3 | 50 | +0.9% |
| 15 | 2018-03-05 | no count | 166.3 | 12 | - |
| 15 | 2019-10-12 | 161.0 | 161.1 | 9 | +0.1% |
| 15 | 2022-11-13 | 148.5 | 152.7 | 46 | +2.8% |
| 17 | 2019-05-03 | 138.3 | 137.3 | 40 | -0.7% |
| 17 | 2020-06-27 | 139.2 | 136.0 | 37 | -2.3% |
| 17 | 2021-09-25 | 133.3 | 132.9 | 27 | -0.3% |
| 17 | 2022-03-13 | 144.9 | 141.4 | 20 | -2.4% |
| 19 | 2018-02-20 | no count | too few | 0 | - |
| 19 | 2019-05-09 | no count | too few | 0 | - |

Compared: 7 of 10 tests. Average error 1.4%, largest 2.8%.


## Machine learning on real homes

Health = charge from full to nearly empty, in % of the capacity when new.
Each home is answered by a model that never saw it. The kind of model is chosen with the other 4 homes only.

**The model sees half a discharge.** Errors in points:

| Unseen home | Discharges | Usual health | Naive | Age only | Our model | Chosen |
| --- | --- | --- | --- | --- | --- | --- |
| 14 | 292 | 89% | 1.64 | 1.06 | 1.28 | ridge + age |
| 15 | 336 | 82% | 6.65 | 4.78 | 4.10 | svr |
| 16 | 304 | 90% | 1.65 | 1.50 | 0.93 | ridge + age |
| 17 | 321 | 88% | 2.12 | 3.58 | 2.42 | ridge + age |
| 18 | 13 | 93% | 5.67 | 3.07 | 2.47 | ridge + age |

**How much must it see?** Average over the 5 homes:

| Seen (% of a new battery) | Naive | Age only | Our model |
| --- | --- | --- | --- |
| 30% | 3.55 | 2.80 | 1.93 |
| 50% | 3.55 | 2.80 | 2.24 |
| 70% | 3.52 | 2.77 | 1.68 |

An early sign, not a finished product: 5 homes are too few, and other models were tried on the same homes before this test.
Homes 19, 20 and 21 almost never get nearly empty, so they give no true answers to learn from.



## How often must a home battery be read?

Home 15 again, with fewer readings. A separate check on home_15.parquet; its script is not in the repo.

| Readings | Counts used | Loss | Average difference from every minute |
| --- | --- | --- | --- |
| Every minute | 337 | 11.2% | - |
| Average of 5 minutes | 290 | 10.6% | 0.7% |
| One reading every 5 minutes | 270 | 10.5% | 1.1% |
| Average of 15 minutes | 183 | 10.8% | 1.2% |
| One reading every 15 minutes | 142 | 9.9% | 2.8% |


## Numbers shown in the app and on the seller page

The 25 test cells after 450 cycles, weakest first. 24 are still in use, and their average estimated health is 92.7%.
All 7 cells that were really below 90% are marked Check, with no false alarm. 15 more are healthy, and b2c46 has ended.

| Cell | Status | Estimated | Measured |
| --- | --- | --- | --- |
| b2c27 | Check | 82% | 83% |
| b2c11 | Check | 84% | 84% |
| b2c24 | Check | 84% | 87% |
| b2c14 | Check | 86% | 86% |
| b2c22 | Check | 88% | 89% |
| b2c23 | Check | 88% | 89% |
| b2c31 | Check | 89% | 87% |
| b3c21 | Ageing | 92% | 91% |
| b1c38 | Ageing | 94% | 94% |




## Our own home battery, September 2026

Exported from dessmonitor.com: 8,703 readings from August 31 to September 30, 2026, one about every 5 minutes. The file is in Drive, not in the repo.
Lithium, charged up to 57.6 V, which fits 16 cells. The label is not checked yet.

| | Value |
| --- | --- |
| Dates on which it was full (55.2 V or more) | 25 of 31 |
| Lowest charge, by the battery's own percentage | 27% |
| Lowest voltage | 52.0 V, never nearly empty (49.6 V) |
| Size, from full to the lowest point of 24 nights | 264 Ah in the middle |
| Size, from 28 nights | 278 Ah in the middle |
| Charge out compared with charge in, between two full moments | 93% |
| Gaps over 1 hour | 3 (2, 9 and 24 hours) |

Notes:
- The size uses the battery's own percentage, so it is not an independent measure of health.
- 93% is low for lithium, so the discharge current probably reads a little low. It is saved in whole amps.
- A separate check. Its script is not in the repo.
