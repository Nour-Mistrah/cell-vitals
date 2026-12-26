# src/metrics.py
# Scores a table of predictions with the columns: cell, cycle, prediction, truth.
# Main score: the average error of each cell first, then the average over cells,
# so a cell with many samples does not count more than the others.
# Use:  python src/metrics.py     (runs the hand check)
import numpy as np
import pandas as pd

BANDS = [('95 and above', 95, 111), ('90 to 95', 90, 95), ('below 90', 0, 90)]


def score(table, repeats=2000, seed=42):
    t = table.copy()
    t['error'] = (t['prediction'] - t['truth']).abs()
    result = {}

    per_cell = t.groupby('cell')['error'].mean()
    result['MAE'] = per_cell.mean()

    # 95% range: draw the cells again and again, with repetition
    rng = np.random.default_rng(seed)
    means = []
    for i in range(repeats):
        means.append(rng.choice(per_cell.values, size=len(per_cell)).mean())
    result['MAE low'] = np.percentile(means, 2.5)
    result['MAE high'] = np.percentile(means, 97.5)

    for name, low, high in BANDS:
        band = t[(t['truth'] >= low) & (t['truth'] < high)]
        result['MAE ' + name] = band.groupby('cell')['error'].mean().mean()

    # these two use all samples together
    squares = ((t['prediction'] - t['truth']) ** 2).sum()
    spread = ((t['truth'] - t['truth'].mean()) ** 2).sum()
    result['RMSE'] = np.sqrt(squares / len(t))
    result['R2'] = 1 - squares / spread
    return result


if __name__ == '__main__':
    # cell A has errors 1 and 2, cell B has one error of 4
    small = pd.DataFrame({'cell': ['A', 'A', 'B'],
                          'cycle': [10, 20, 10],
                          'prediction': [95.0, 94.0, 92.0],
                          'truth': [96.0, 92.0, 88.0]})
    by_hand = {'MAE': (1.5 + 4) / 2, 'MAE 95 and above': 1, 'MAE 90 to 95': 2,
               'MAE below 90': 4, 'RMSE': 7 ** 0.5, 'R2': 1 - 21 / 32}
    result = score(small)
    for name in by_hand:
        same = abs(result[name] - by_hand[name]) < 0.000001
        print(f'{name:18} code {result[name]:.3f}   by hand {by_hand[name]:.3f}   {"OK" if same else "WRONG"}')
