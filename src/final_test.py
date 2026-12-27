# src/final_test.py
# The final test. The model was chosen in T18 and is not changed here.
# It learns from the 99 training and validation cells, then answers for the 25 test cells.
# Use:  python src/final_test.py
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from common import HEADER, IN, MAIN, OUT, make_table, write_section
from metrics import score

os.makedirs(OUT, exist_ok=True)
features = pd.read_parquet(f'{IN}/features_v1.parquet')
split = pd.read_csv('split.csv')[['cell', 'part']]
data = features.merge(split, on='cell')
learn = data[data['part'] != 'test'].reset_index(drop=True)
test = data[data['part'] == 'test'].reset_index(drop=True)
print('learning cells:', learn['cell'].nunique(), '  test cells:', test['cell'].nunique(),
      '  in both:', len(set(learn['cell']) & set(test['cell'])))

# the final model, exactly as written in notes/results.md
svm = make_pipeline(StandardScaler(), SVR(C=10, gamma=0.01, epsilon=0.2))
svm.fit(learn[MAIN], learn['health'])
line = LinearRegression().fit(learn[['cycle']], learn['health'])

predictions = {'naive': np.full(len(test), learn['health'].mean()),
               'age_only': line.predict(test[['cycle']]),
               'svr': svm.predict(test[MAIN])}
settings = {'naive': 'average health', 'age_only': 'straight line', 'svr': 'C 10, gamma 0.01'}

weak = (test['health'] < 90).to_numpy()
rows = ''
found_rows = ''
per_cell = {}
for name in predictions:
    table = make_table(test, predictions[name])
    table.to_parquet(f'{OUT}/{name}_test.parquet', index=False)
    r = score(table)
    rows += f"| {name} | {settings[name]} | {r['MAE']:.2f} | {r['MAE low']:.2f} to {r['MAE high']:.2f} "
    rows += f"| {r['MAE 95 and above']:.2f} | {r['MAE 90 to 95']:.2f} | {r['MAE below 90']:.2f} "
    rows += f"| {r['RMSE']:.2f} | {r['R2']:.2f} |\n"
    said = predictions[name] < 90
    found_rows += f'| {name} | {(said & weak).sum()} | {(~said & weak).sum()} | {(said & ~weak).sum()} |\n'
    per_cell[name] = (table['prediction'] - table['truth']).abs().groupby(table['cell']).mean()

joblib.dump(svm, f'{OUT}/final_model.joblib')

errors = per_cell['svr'].sort_values()
text = f'The model learned from {learn["cell"].nunique()} cells. Scores are on the {test["cell"].nunique()} test cells, opened once.\n\n'
text += HEADER + rows
text += f'\nWeak or OK (health below 90%), {weak.sum()} weak samples of {len(weak)}:\n\n'
text += '| Model | Weak found | Weak missed | False alarms |\n| --- | --- | --- | --- |\n' + found_rows
text += f'\nSVM is better than age only on {(per_cell["svr"] < per_cell["age_only"]).sum()} of {len(errors)} cells.\n'
text += f'Best cell: {errors.index[0]}, {errors.iloc[0]:.2f}. Middle cell: {errors.median():.2f}. Worst cell: {errors.index[-1]}, {errors.iloc[-1]:.2f}.\n'
write_section('Final test', text)
