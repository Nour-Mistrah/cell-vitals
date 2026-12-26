# src/checks.py
# Four checks that no feature gives away the answer.
# Only the 74 training cells are used, in 5 folds split by cell.
# Use:  python src/checks.py
import io
import os
import zipfile
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold
from sklearn.tree import DecisionTreeRegressor
from features import GROUPS, describe
from metrics import score

IN = os.environ.get('IN_DIR', '/content/processed')
CLEAN = os.environ.get('CLEAN_ZIP', '/content/drive/MyDrive/battery-work/interim/cells_clean_v1.zip')
RESULTS = 'notes/results.md'

WINDOW = 0.55
TOO_GOOD = 0.5          # an error below this, in points, is suspicious
FORBIDDEN = ['health', 'capacity', 'cell', 'batch', 'part', 'resistance', 'readings',
             'window_start', 'window_end', 'last_cycle', 'samples']

features = pd.read_parquet(f'{IN}/features_v1.parquet')
split = pd.read_csv('split.csv')[['cell', 'part']]
train = features.merge(split, on='cell')
train = train[train['part'] == 'train'].reset_index(drop=True)
print('training cells:', train['cell'].nunique())


def fold_error(model, names, data, shuffle=False):
    # learn on 4 parts of the cells, predict the fifth, five times
    data = data.dropna(subset=names).reset_index(drop=True)
    prediction = np.zeros(len(data))
    rng = np.random.default_rng(42)
    for a, b in GroupKFold(5).split(data, groups=data['cell']):
        y = data['health'].to_numpy()[a]
        if shuffle:
            y = rng.permutation(y)
        if model is None:
            prediction[b] = y.mean()
        else:
            model.fit(data[names].iloc[a], y)
            prediction[b] = model.predict(data[names].iloc[b])
    table = data[['cell', 'cycle']].copy()
    table['prediction'] = prediction
    table['truth'] = data['health']
    return score(table, repeats=10)['MAE']


text = '## Leak checks, on the training cells (5 folds by cell)\n\n'

# 1. each feature alone
naive = fold_error(None, ['cycle'], train)
rows = []
for group in GROUPS:
    for name in GROUPS[group]:
        tree = DecisionTreeRegressor(max_depth=4, min_samples_leaf=50, random_state=42)
        rows.append((fold_error(tree, [name], train), name, group))
rows.sort()
ok1 = rows[0][0] > TOO_GOOD
text += f'Naive error in these folds: {naive:.2f}\n\n'
text += '| Feature alone | Group | MAE |\n| --- | --- | --- |\n'
for error, name, group in rows:
    text += f'| {name} | {group} | {error:.2f} |\n'

# 2. shuffled health
names = GROUPS['voltage'] + GROUPS['temperature'] + GROUPS['change'] + GROUPS['age']
forest = RandomForestRegressor(n_estimators=200, min_samples_leaf=20, max_features=0.5,
                               random_state=42, n_jobs=-1)
real = fold_error(forest, names, train)
shuffled = fold_error(forest, names, train, shuffle=True)
ok2 = shuffled > 0.9 * naive

# 3. delete everything after 0.55 Ah and build 5 cells again
chosen = sorted(train['cell'].unique())[::15][:5]
columns = GROUPS['voltage'] + GROUPS['temperature'] + GROUPS['change']
biggest = 0
compared = 0
deleted = 0
with zipfile.ZipFile(CLEAN) as z:
    for cell in chosen:
        r = pd.read_parquet(io.BytesIO(z.read(f'{cell}_discharge.parquet')))
        old = features[features['cell'] == cell].sort_values('cycle').reset_index(drop=True)
        r = r[r['cycle'].isin(old['cycle'])]
        deleted += (r['charge_used'] > WINDOW).sum()
        r = r[r['charge_used'] <= WINDOW]
        new = pd.DataFrame([describe(w) for cycle, w in r.groupby('cycle')])
        for name in GROUPS['change']:
            new[name] = new[name[2:]] - new[name[2:]].iloc[0]
        biggest = max(biggest, (new[columns] - old[columns]).abs().max().max())
        compared += len(new)
ok3 = biggest < 0.000001

# 4. forbidden columns
used = [name for group in GROUPS for name in GROUPS[group]]
found = [name for name in used if name in FORBIDDEN]
ok4 = len(found) == 0

text += '\n| Check | Result | Passed |\n| --- | --- | --- |\n'
text += f'| 1. No single feature is almost perfect | best alone: {rows[0][1]}, {rows[0][0]:.2f} | {"yes" if ok1 else "NO"} |\n'
text += f'| 2. Shuffled health gives no skill | {shuffled:.2f} shuffled, {naive:.2f} naive, {real:.2f} with real health | {"yes" if ok2 else "NO"} |\n'
text += f'| 3. Nothing after {WINDOW} Ah is used | {compared} samples of {len(chosen)} cells built again without {deleted:,} later readings, biggest change {biggest:.6f} | {"yes" if ok3 else "NO"} |\n'
text += f'| 4. No forbidden column | found: {len(found)} | {"yes" if ok4 else "NO"} |\n'

# replace the old leak checks if this runs twice
with open(RESULTS) as f:
    before = f.read().split('## Leak checks')[0].rstrip()
with open(RESULTS, 'w') as f:
    f.write(before + '\n\n' + text)
print()
print(text)
