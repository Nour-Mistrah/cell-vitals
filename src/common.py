# src/common.py
# Small tools that every model script uses, so all models are judged the same way.
import os
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from features import GROUPS
from metrics import score

IN = os.environ.get('IN_DIR', '/content/processed')
OUT = os.environ.get('OUT_DIR', '/content/outputs')
RESULTS = 'notes/results.md'

MAIN = GROUPS['voltage'] + GROUPS['change'] + GROUPS['temperature'] + GROUPS['age']
WITH_LAB = MAIN + GROUPS['lab only']


def load():
    # gives the training and validation cells; the test cells are left out
    features = pd.read_parquet(f'{IN}/features_v1.parquet')
    split = pd.read_csv('split.csv')[['cell', 'part']]
    data = features.merge(split, on='cell')
    train = data[data['part'] == 'train'].reset_index(drop=True)
    validation = data[data['part'] == 'validation'].reset_index(drop=True)
    return train, validation


def make_table(data, prediction):
    table = data[['cell', 'cycle']].copy()
    table['prediction'] = prediction
    table['truth'] = data['health']
    return table


def fold_error(model, names, train):
    # learn on 4 parts of the training cells, predict the fifth, five times
    prediction = np.zeros(len(train))
    for a, b in GroupKFold(5).split(train, groups=train['cell']):
        model.fit(train[names].iloc[a], train['health'].iloc[a])
        prediction[b] = model.predict(train[names].iloc[b])
    return score(make_table(train, prediction), repeats=1)['MAE']


def validation_row(name, setting, model, names, train, validation):
    # learn on all training cells, score once on validation, save the predictions
    os.makedirs(OUT, exist_ok=True)
    model.fit(train[names], train['health'])
    table = make_table(validation, model.predict(validation[names]))
    table.to_parquet(f'{OUT}/{name}_validation.parquet', index=False)
    r = score(table)
    row = f"| {name} | {setting} | {r['MAE']:.2f} | {r['MAE low']:.2f} to {r['MAE high']:.2f} "
    row += f"| {r['MAE 95 and above']:.2f} | {r['MAE 90 to 95']:.2f} | {r['MAE below 90']:.2f} "
    row += f"| {r['RMSE']:.2f} | {r['R2']:.2f} |\n"
    return row


HEADER = '| Model | Setting | MAE | 95% range | 95 and above | 90 to 95 | below 90 | RMSE | R2 |\n'
HEADER += '| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n'


def write_section(title, text):
    # puts one section in results.md; if it is already there, only that section changes
    with open(RESULTS) as f:
        parts = f.read().rstrip().split('\n## ')
    parts = [p.rstrip() for p in parts]
    new = title + '\n\n' + text.rstrip()
    found = False
    for i in range(len(parts)):
        if parts[i].startswith(title + '\n'):
            parts[i] = new
            found = True
    if not found:
        parts.append(new)
    with open(RESULTS, 'w') as f:
        f.write('\n\n## '.join(parts) + '\n')
    print()
    print('## ' + title + '\n\n' + text)
