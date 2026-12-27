# Where the final model fails

The picture is in notes/worst_cells.png. The model was not changed after this.

1. **b2c24 (1.76 points, too low).** The answers jump around, and all 10 of the largest single errors come from this cell. Its temperature readings jump too, which fits the authors' warning about loose sensors. Without temperature, the error falls to 0.83, so temperature explains about half of it.
2. **b2c31 (1.15 points, too high).** The answers follow the right shape but stay above the truth. Its voltage looks like that of a slightly healthier cell.
3. **b1c11 (1.00 points, too high).** The same problem, from the first cycle: it started with less capacity than its voltage suggests.
4. **b1c2 (0.99 points, too low).** The longest-lived cell, 2,230 cycles. Very few learning cells got that old, so the model probably expects it to be weaker.
5. **b3c21 (0.85 points, too high at first).** It fades in an almost straight line, while most cells fade slowly and then fast. After about 600 cycles the answers are right.

The reasons for cells 2 to 5 are what the chart suggests. They were not tested.

## What we learned for real homes
- Leave temperature out: it costs 0.05 points in the learning cells (0.64 to 0.69), but a bad sensor does more harm.
- The middle of several readings did not help, because the readings are 10 cycles apart and health falls in between.
