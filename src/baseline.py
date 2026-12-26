# src/baseline.py
# Two very simple guesses. Every later model has to beat them.
#   naive:    always says the average health of the training cells
#   age only: a straight line from the number of cycles
# The test cells are never opened here.
# Use:  python src/baseline.py
import os
import pandas as pd
from sklearn.linear_model import LinearRegression
from metrics import score

SAMPLES = os.environ.get('SAMPLES', '/content/processed/samples_v1.parquet')
OUT = os.environ.get('OUT_DIR', '/content/outputs')
RESULTS = 'notes/results.md'

os.makedirs(OUT, exist_ok=True)
samples = pd.read_parquet(SAMPLES)
split = pd.read_csv('split.csv')[['cell', 'part']]
data = samples.merge(split, on='cell')
train = data[data['part'] == 'train']
validation = data[data['part'] == 'validation']
print('train cells:', train['cell'].nunique(), '  validation cells:', validation['cell'].nunique())

predictions = {}

# 1. naive
average = train['health'].mean()
predictions['naive'] = [average] * len(validation)
print('naive always says:', round(average, 2))

# 2. age only
line = LinearRegression()
line.fit(train[['cycle']], train['health'])
predictions['age_only'] = line.predict(validation[['cycle']])
print('age only starts at', round(line.intercept_, 2), 'and loses',
      round(-line.coef_[0] * 100, 2), 'points every 100 cycles')

text = '# Results\n\n'
text += 'All numbers are errors in health points (lower is better), except R2.\n\n'
text += '## Baselines, on the 25 validation cells\n\n'
text += '| Model | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |\n'
text += '| --- | --- | --- | --- | --- | --- | --- | --- |\n'

for name in predictions:
    table = validation[['cell', 'cycle']].copy()
    table['prediction'] = predictions[name]
    table['truth'] = validation['health']
    table.to_parquet(f'{OUT}/{name}_validation.parquet', index=False)

    r = score(table)
    text += f"| {name} | {r['MAE']:.2f} | {r['MAE low']:.2f} to {r['MAE high']:.2f} "
    text += f"| {r['MAE 95 and above']:.2f} | {r['MAE 90 to 95']:.2f} | {r['MAE below 90']:.2f} "
    text += f"| {r['RMSE']:.2f} | {r['R2']:.2f} |\n"

with open(RESULTS, 'w') as f:
    f.write(text)
print()
print(text)
