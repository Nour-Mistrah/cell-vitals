# Battery health from part of a discharge

Nour Mistrah, December 2026

## Summary
This project estimates how much of its original capacity a lithium battery still has, without emptying it completely. On 25 laboratory batteries that the model had never seen, it was off by 0.57 health points on average, against 2.27 for a guess from age alone. The same model cannot be used in real homes, because home batteries work about 80 times slower. For homes, counting the charge between full and nearly empty agreed with real capacity tests to 1.4% on average, but only for batteries that sometimes get nearly empty. A first model trained on real homes looks promising. Five homes are too few to be sure.

## 1. The question
A battery loses capacity slowly, and the owner usually notices late. The exact way to measure health is a full discharge, but home batteries rarely do one. So the question is: **can a model estimate health from only the first half of one discharge?**

Health means capacity now divided by capacity when new, in percent. In the lab part, a battery is called weak below 90%, and 80% is the end of its life. These limits are our choice. For other batteries they must be agreed with the person who sells or uses them.

## 2. The data

| | Lab | Homes |
| --- | --- | --- |
| Source | Severson et al., 2019 | Figgener et al., 2024 |
| Batteries | 124 small LFP cells, 1.1 Ah | 21 homes in Germany, 8 of them LFP, 6 used here |
| Use | Full cycles, emptied in about 15 minutes | Normal daily use over several years |
| True health | Measured in every cycle | A few capacity tests |
| Licence | CC BY 4.0 | CC BY 4.0 |

**Cleaning.** The lab data had 100,501 cycles, and 99,072 were kept. Most of the removed ones came after 80% health, because one of the three batches was tested further than the others. No cell lost more than 5% of its cycles for other reasons.

**Samples.** A sample is the first 0.55 Ah of one discharge, half of what a new cell holds. Every 10th cycle was kept, because neighbouring cycles are almost copies. This gave 9,846 samples.

## 3. The method
**Split by battery.** 74 cells for training, 25 for choosing the model (validation) and 25 for the final test. All cycles of one cell stay in the same part. If they were mixed, the model could recognise a cell it already knows, and the score would look better than it is.

**What the model sees.** 18 numbers in four groups: the voltage curve (8), the change since the cell's own cycle 10 (6), temperature (3) and the number of cycles used (1). The resistance measured in the lab was left out, because it added nothing and homes cannot measure it.

**Leak checks.** Before training, four checks asked whether the answer was hidden in the features. All four passed. For example, when the health values were shuffled, the model became as bad as a blind guess (3.54 against 3.49), as it should.

**The score.** The average error in health points, calculated for each cell first, so that long-lived cells do not count more.

## 4. Choosing the model
Scores on the 25 validation cells, lower is better:

| Model | Average error | Error below 90% health | Weak or OK mistakes |
| --- | --- | --- | --- |
| LightGBM | 0.63 | 0.84 | 48 |
| **SVM (chosen)** | **0.68** | **0.89** | **39** |
| Random forest | 0.68 | 0.92 | 55 |
| CNN with age | 0.74 | 1.04 | 49 |
| Neural network (MLP) | 0.81 | 1.10 | 49 |
| Decision tree | 0.82 | 1.08 | 75 |
| KNN | 0.82 | 0.97 | 45 |
| Ridge regression | 0.87 | 1.36 | 60 |
| Age only | 2.75 | 6.67 | 341 |

LightGBM, random forest and SVM are too close to separate: the differences may be only luck. SVM was chosen because it makes the fewest mistakes between weak and OK, which matters most in practice.

The plan had a rule: take the simplest model within 0.2 points of the best. That would be the decision tree. The rule was not followed, because a comparison cell by cell showed that the tree is really worse. This was written down before the test cells were opened.

The neural networks did not win. The CNN, which reads the raw curve, found nothing useful that the 18 numbers had missed.

## 5. The final test
The SVM learned from 99 cells and was scored once on the 25 test cells. Nothing was changed afterwards.

| | SVM | Age only | Always the average |
| --- | --- | --- | --- |
| Average error | **0.57** (0.44 to 0.72) | 2.27 | 3.37 |
| Error below 90% health | **0.72** | 6.49 | 8.37 |
| Weak readings found, out of 345 | **330** | 116 | 0 |
| False alarms | **25** | 138 | 0 |

The range in brackets is the 95% range. 87% of the answers are within 1 point and 98% within 2 points. The SVM was better than age alone on all 25 cells.

**Why it works.** The voltage moves the answer most (2.40 points), then the age (1.26). A window of 0.4 Ah works almost as well as 0.55 Ah.

**Where it fails.** The largest single error is 5.6 points. All ten of the largest errors come from one cell, b2c24, whose temperature readings jump. The authors of the dataset warned that some sensors lost contact. Without temperature, the error on this cell falls from 1.76 to 0.83.

![The five worst test cells](worst_cells.png)

## 6. How many cycles are left?
A second model answers: when will this battery reach 80%? Here it uses the estimated health, not the measured one, on 24 test cells.

| Asked at | Random forest | Straight line |
| --- | --- | --- |
| 90% health | 29 cycles off (typical error 8%) | 108 cycles off (85%) |
| 95% health | 88 cycles off (typical error 19%) | 985 cycles off (273%) |

The straight line promises far too many cycles, because batteries fade faster near the end.

## 7. Real homes
**The lab model does not fit.** The lab cells use half their charge in 7 minutes. A home battery spreads the same use over about 7 hours, and its current changes all the time. Using the lab model there would give numbers without meaning.

**Counting charge.** A simpler method works: find a moment when the battery is full, follow it until it is nearly empty, and add up the charge that came out. The middle value of three months is used, because single counts can be wrong. The idea is not new: the authors of the home data published a more complete method of the same kind, and checked it with the same capacity tests. Mine is a simple version, written to see what works with few assumptions.

![Capacity of one home battery over six years](home_capacity.png)

Home battery 15 went from 176.8 Ah in summer 2016 to 157.1 Ah at the end of 2022, a loss of 11%, or a little under 2 points a year. The authors report 2 to 3 points a year on average for all their systems.

**Check against real tests.** Three homes had 10 capacity tests together. For 7 of them, from two homes, there was an answer: 1.4% average difference and 2.8% at most. The third home never got nearly empty, so it had no answer at all.

**How often must the battery be read?** On home 15, one average value every 5 minutes gives almost the same result as every minute: a loss of 10.6% instead of 11.2%. Single readings every 15 minutes are too rough.

**A first model for homes.** Charge counting gives true answers, so a model can learn from them. Each of 5 homes was tested by a model that had learned only from the other 4. From half a discharge, it was off by 2.24 points, against 2.80 for age alone. It was worse than age alone in one home, and it was far off in the only home with a weak battery. Other models had been tried on the same homes before, so this is an early sign, not a result to rely on.

## 8. What went wrong, and what was learned
- **Results were overwritten.** Two scripts erased newer results when they were run again. They were corrected, and each script now replaces only its own section.
- **A wrong comparison.** The first version said that a lab cell needs 36 minutes to use half its charge. The clock included charging. The right answer is 7 minutes.
- **Comparing each cell with its own cycle 10 did not help ridge regression,** although I expected it to.
- **Taking the middle of several readings made the lab results worse,** 0.61 and 0.75 against 0.57. The readings are 10 cycles apart, and health falls in between.
- **Short recordings gave impossible values.** In the home data, pieces under 5 days gave exactly 1/5, 2/5 or 4/5 of the normal capacity. They are left out.
- **Temperature is not worth the risk in homes.** Leaving it out costs 0.05 points in the lab, but one bad sensor costs much more.

## 9. Limits
- This is not a safety tool. It cannot warn about a sudden failure, swelling or a short circuit, and it does not find one weak cell inside a battery.
- All 124 cells were looked at before the split, and one test cell (b1c43) was used in the example charts. No model was trained or tuned on the test cells.
- The lab cells are of one type and were all discharged at the same speed. No test cell died very early, and no battery below 80% was included.
- In the home data, the tests and the estimates use the same sensors, so a wrong sensor would not be noticed. The recorded power is only about 83% of voltage times current, so the size in Ah may be wrong. The loss in percent should not be affected.
- The home results come from very few homes. Home 17 jumps up in early 2022, probably after a repair, but this cannot be checked.

## 10. Next steps
1. Look at what a home inverter really records, starting with my own.
2. Ask a battery seller for all the data he can share: voltage and current at least every 5 minutes, battery details, old readings, and if possible the voltage of each cell, temperature, measured capacity, repairs and failures. Weak and returned batteries would help most.
3. Agree with him on the limits for a warning and for replacement.
4. Use charge counting first. Train a home model again only when there are enough batteries of different ages.

## References
1. Severson, K. A. et al. *Data-driven prediction of battery cycle life before capacity degradation.* Nature Energy 4, 383-391 (2019). Data: https://data.matr.io/1/projects/5c48dd2bc625d700019f3204, licence CC BY 4.0.
2. Figgener, J. et al. *Multi-year field measurements of home storage systems and their use in capacity estimation.* Nature Energy 9, 1438-1447 (2024). https://doi.org/10.1038/s41560-024-01620-9. Data: https://zenodo.org/records/12091223, licence CC BY 4.0.
