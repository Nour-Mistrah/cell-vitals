# Progress log

## 2026-12-29: T28 Check your own inverter first
Done: one month of our own battery's readings exported from dessmonitor.com and examined. What to ask the seller is in notes/homes.md.
Decisions and why: ask for heavily used batteries first, because a battery that never gets nearly empty gives no answer.
What did not work: our battery never got nearly empty in September, so its health is not measured yet. The brand and Ah are not in SmartESS.
Numbers: 8,703 readings, lowest charge 27%, size about 264 to 278 Ah by the battery's own percentage.
Still open: the label of our battery, and the warning limits. Both are questions for the seller in T29.
Next: T29, show him and ask.

## 2026-12-29: T27 Seller page
Done: the simulated numbers and the lead-acid batteries are replaced by real test results. A table shows what each piece of his data makes possible.
Decisions and why: lab and home results are in separate sections, because the lab model does not work in homes. The page also says what the tool cannot do.
What did not work: the first page used simulated results, which prove nothing about real batteries.
Next: Gate 7, then T28.

## 2026-12-29: T26 README and report
Done: new README, and a report in notes/report.md. The app was started from a fresh copy of the repo.
Decisions and why: the report says that the authors of the home data already published a similar capacity method.
What did not work: the full research was not run again from zero, only the app.
Numbers: averages of 5 minutes are enough for charge counting, 10.6% loss instead of 11.2%.
Next: T27, seller page.

## 2026-12-29: T25 Streamlit app
Done: four pages: all batteries, one battery, real homes, and model performance. It uses only saved results.
Decisions and why: a table and a details panel, because the app is for daily work. The warning limit is a slider, because it must be agreed with the seller.
What did not work: the first version was too basic and the second looked like a game, so it was designed again.
Next: T26, README and report.

## 2026-12-28: T24 Compare with the real tests (end of Phase 6)
Done: estimates from normal use compared with 10 capacity tests in 3 homes. The answer for the seller is in notes/homes.md.
Decisions and why: the same limits for every home, nothing tuned to the tests.
What did not work: home 19 never gets nearly empty, so it has no estimate. 3 of 10 tests have no answer.
Numbers: average error 1.4% on 7 tests, largest 2.8%.
Extra: first machine learning on 5 homes, tested on a home it never saw. 2.24 points from half a discharge, against 2.80 for age only. It fails on weak batteries.
Gate 6: passed. Estimates are compared with the capacity tests.
Next: T25, the app.

## 2026-12-28: T23 Estimate capacity by counting charge
Done: capacity curve of home battery 15 from normal use, 337 measurements over more than 6 years.
Decisions and why: count from full to nearly empty, and take the middle value of 3 months, because single counts can be wrong.
What did not work: short pieces of recording between gaps, their values are 1/5, 2/5 or 4/5 of the normal one. They are left out.
Numbers: 176.8 Ah in summer 2016, 157.1 Ah at the end of 2022, a loss of 11%. The loss is the same with three different limits for nearly empty.
Next: T24, compare with the real capacity tests.

## 2026-12-28: T22 Open one home battery system
Done: home system 15 reduced from seconds to minutes (2,020,163 minutes) and compared with the lab cells.
Decisions and why: system 15, because it is LFP and has 4 capacity tests over more than 5 years.
What did not work: the lab model cannot be used here, because the home battery runs about 80 times slower. 41% of the period is not recorded.
Numbers: full and nearly empty on the same day only on 23% of the complete days.
Next: T23, estimate capacity by counting charge.

## 2026-12-28: T21 Cycles left until 80% (end of Phase 5)
Done: four methods compared at two moments, 95% and 90% health, with lab health and with estimated health.
Decisions and why: random forest, because it has the lowest error in the folds at both moments.
What did not work: the straight line promises far too many cycles, because batteries fade faster near the end.
Numbers (test, estimated health): at 90%, random forest is off by 29 cycles (typical error 8%), straight line by 108 (85%). At 95%: 88 (19%) and 985 (273%).
Gate 5: passed. The test score was computed once and written down.
Next: T22, open one real home battery system.

## 2026-12-28: T20 Reasons and mistakes
Done: SHAP, the 5 worst test cells explained in notes/errors.md, and shorter windows.
Decisions and why: the final model stays as it is. For real homes, leave temperature out, because sensors are not reliable.
What did not work: taking the middle of several readings made the average error worse, 0.61 and 0.75 against 0.57.
Numbers: voltage moves the answer most (2.40 points), then age (1.26). A window of 0.4 Ah works almost as well as 0.55 Ah (0.65 against 0.63).
Next: T21, cycles left until 80%.

## 2026-12-27: T19 Final test
Done: the SVM chosen in T18 learned from 99 cells and was scored on the 25 test cells, once.
Decisions and why: nothing is changed after this score. The model is saved in Drive as final_model.joblib.
What did not work: b2c24 is the worst cell, 1.76 points off on average. The reason is checked in T20.
Numbers (test): SVM 0.57 (95% range 0.44 to 0.72), age only 2.27, naive 3.37. Below 90% health: 0.72, 6.49, 8.37. Weak samples found: 330 of 345, with 25 false alarms.
Limits: no test cell died very early, and all cells come from the same lab experiment.
Next: T20, reasons and mistakes.

## 2026-12-27: T18 Compare and choose (end of Phase 4)
Done: 13 models in one table. Final choice written in notes/results.md before opening the test cells.
Decisions and why: SVM, because its error is tied with the lowest and it makes the fewest mistakes on weak batteries.
What did not work: the rule "simplest model within 0.2 points" would choose the decision tree, which is really worse. We did not follow it, and the reason is written down.
Numbers (validation): SVM 0.68 with 39 weak or OK mistakes, LightGBM 0.63 with 48, tree 0.82 with 75.
Gate 4: passed. SVM is 75% below the age only error, and the goal was 30%.
Next: T19, open the test set once.

## 2026-12-27: T17 Weak or OK
Done: Naive Bayes, logistic regression, and LightGBM with the 90% limit, compared with age only. Results in notes/results.md, picture in notes/weak_or_ok.png.
Decisions and why: use a number model with the 90% limit, because it is as good as logistic regression and also gives the health in %. Which one is decided in T18.
What did not work: Naive Bayes, it has 109 false alarms. A likely reason is that it treats the features as independent, and the voltage points are almost copies.
Numbers (validation, 339 weak samples): LightGBM finds 309 with 18 false alarms, logistic regression 312 with 24, age only 112 with 114.
All number models with the 90% limit: SVM makes the fewest mistakes, 39 (319 found, 19 false alarms). KNN 45, LightGBM 48, random forest 55.
Border cases: 34 of the 48 LightGBM mistakes are batteries at 89 to 91% health.
Next: T18, compare and choose.

## 2026-12-27: T16 Small neural networks
Done: MLP on the features, CNN on the curves, and CNN with age. Each trained with 5 seeds. Results in notes/results.md.
Decisions and why: no neural network goes forward, because none beats the simpler models.
What did not work: the CNN found nothing useful in the curves that the features miss. The MLP depends on luck, 0.65 to 0.81.
Numbers (validation MAE, average of 5 seeds): MLP 0.71, CNN with age 0.77, CNN 0.98. LightGBM stays at 0.63.
Next: T17, weak or OK.

## 2026-12-27: T15 Random forest and LightGBM
Done: both models scored on validation with 5 seeds. Results in notes/results.md.
Decisions and why: no winner yet. LightGBM, random forest and SVM are too close, so the choice waits for T18.
What did not work: both have the most trouble with b2c1, the cell that died after about 140 cycles, and healthy cells above 98% are guessed a little too low.
Numbers (validation MAE): LightGBM 0.63, random forest 0.68, SVM 0.68. Below 90% health: 0.84, 0.92, 0.89.
Seeds: LightGBM 0.63 every time, random forest 0.67 to 0.68.
Overfitting check (training cells, new cells): LightGBM 0.37 and 0.63, random forest 0.14 and 0.68.
Features (LightGBM, training folds): voltage 1.04, voltage + age 0.74, all 18 features 0.67.
Next: T16, small neural networks.

## 2026-12-27: T14 KNN, decision tree and SVM
Done: three models scored on validation, and the tree drawn in notes/tree.png. Results in notes/results.md.
Decisions and why: SVM (C 10, gamma 0.01) leads for now. Tree of depth 6, the smallest one within 0.05 of the best.
What did not work: the lead of SVM is not certain, its 95% range overlaps with ridge.
Numbers (validation MAE): SVM 0.68, KNN 0.82, tree 0.82, ridge 0.87. Below 90% health: SVM 0.89.
Overfitting check (SVM): 0.51 on the training cells, 0.68 on new cells. The gap is small.
Features (SVM, training folds): voltage 1.00, voltage + age 0.72, all 18 features 0.64.
Next: T15, random forest and LightGBM.

## 2026-12-27: T13 Linear models
Done: linear, ridge, lasso and elastic net, with and without lab resistance. Results in notes/results.md.
Decisions and why: leave lab resistance out, because it adds nothing and homes cannot measure it.
What did not work: change from cycle 10 and temperature did not lower the error.
Numbers (validation MAE): ridge 0.87, lasso 0.90, elastic net 0.93, age only 2.75. Below 90% health: ridge 1.36, age only 6.67.
Next: T14, KNN, decision tree and SVM.

## 2026-12-27: T12 Leak checks (end of Phase 3)
Done: four leak checks, all passed. Results in notes/results.md.
Decisions and why: keep all feature groups, because no feature is suspicious. Lab resistance stays apart.
What did not work: temperature alone is no better than the naive guess.
Numbers (training cells, 5 folds): slope alone 1.40, all features 0.71, shuffled health 3.54, naive 3.49.
Gate 3: passed. The feature table passes the leak checks.
Next: T13, linear models.

## 2026-12-27: T11 Build features
Done: 17 features for 9,846 samples, plus age and lab resistance in separate groups. Checked 3 cycles against their plots.
Decisions and why: compare each cell with its own cycle 10, because batches start at different voltage levels.
What did not work: temperature rise does not follow health when all batches are together.
Numbers: link with health on training cells (Spearman): slope 0.84, age -0.77, voltage at 0.3 Ah 0.62, temperature rise 0.03.
Next: T12, leak checks.

## 2026-12-27: T10 Baselines (end of Phase 2)
Done: two simple guesses scored on the 25 validation cells. Results in notes/results.md.
Decisions and why: the score to beat is age only, because it is better than the naive guess overall.
What did not work: both guesses are bad on weak batteries, and age misses a cell that died after about 140 cycles.
Numbers: MAE 3.51 naive, 2.75 age only. Below 90% health: 8.33 and 6.67.
Gate 2: passed. Both baselines run with one command.
Next: T11, build features.

## 2026-12-27: T9 Split and metrics
Done: fixed split of 74 / 25 / 25 cells, and the scoring script.
Decisions and why: split by cell, balanced by batch and life; error per cell first, so long-lived cells do not dominate.
What did not work: nothing. Limit: the shortest test cell lasted about 420 cycles, so very early failures are not tested.
Numbers: the hand check matches on all 6 scores.
Next: T10, baselines.

## 2026-12-27: T8 Target and window
Done: 9,846 samples from 124 cells, saved in Drive.
Decisions and why: the model sees only the first 0.55 Ah; every 10th cycle, because neighbours are almost copies.
What did not work: 1 sample left out, its window was not complete.
Numbers: 5,400 samples at 95% and above, 2,798 at 90 to 95%, 1,648 below 90%.
Next: T9, split and metrics.

## 2026-12-27: T7 Cleaning (end of Phase 1)
Done: 100,501 cycles cleaned to 99,072. No cell lost more than 5%.
Decisions and why: cut at 80% health so the batches are comparable; keep cycles with missing resistance.
What did not work: the temperature check only finds extreme values, not a loose sensor.
Gate 1: passed. Any cell's health can be plotted over its life.
Next: T8, target and window.

## 2026-12-27: T6 Explore
Done: 124 health curves, life histogram, health bands and three signals.
Decisions and why: cut all cells at 80%, because only batch 2 goes lower. Compare each cell with its own early cycles.
What did not work: temperature rise is a weak signal.
Numbers: voltage vs health 0.78 / 0.93 / 0.83 (batches 1 / 2 / 3, Spearman).
Next: T7, cleaning.

## 2026-12-26: T5 Convert all cells
Done: 124 cells converted to Parquet, 571 MB in Drive.
Decisions and why: keep only discharge readings, because the model sees only the discharge.
What did not work: nothing.
Numbers: 100,501 cycles in total, no missing values.
Next: T6, explore.

## 2026-12-26: T4 Open one cell
Done: plotted health, discharge voltage and one full cycle for b1c43.
Decisions and why: time is in minutes and current in C-rate, checked against capacity.
What did not work: nothing.
Next: T5, convert all cells.

## 2026-12-26: T3 Get one batch and check the licence
Done: batch 1 opens in Colab (46 cells). Links, sizes and excluded cells are in DATA.md.
Decisions and why: raw files stay in /content; only small converted files go to Drive.
What did not work: nothing.
Next: T4, open one cell.

## 2026-12-26: T2 Read the paper
Done: notes in notes/paper.md (drafted with Claude).
Decisions and why: split by cell; keep resistance as "lab only".
What did not work: nothing.
Next: T3, get one batch and check the licence.

## 2026-12-26: T1 Repo and skeleton
Done: repo, Drive folders and Colab setup notebook. All packages load.
Decisions and why: work on Colab and Drive, so no large downloads to the laptop.
What did not work: notebook first saved to the wrong repo, then moved.
Next: T2, read the paper.
