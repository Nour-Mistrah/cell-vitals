# src/cycles_left.py
# The second question: how many cycles are left until 80% health?
# We ask it at two moments of each cell's life: when health first reaches 95%, and 90%.
# Models are compared in 5 folds of the 99 learning cells, then scored once on the 25 test cells.
# Use:  python src/cycles_left.py
import warnings
import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import ElasticNetCV
from sklearn.model_selection import GroupKFold, KFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from common import IN, MAIN, OUT, write_section

warnings.filterwarnings('ignore')
BACK = 50               # how far we look back, in cycles
data = pd.read_parquet(f'{IN}/features_v1.parquet')
data = data.merge(pd.read_csv('split.csv')[['cell', 'part']], on='cell')
data = data.sort_values(['cell', 'cycle']).reset_index(drop=True)
is_test = (data['part'] == 'test').to_numpy()

# health as a customer would get it: estimated by our model for cells it did not learn from
svm = make_pipeline(StandardScaler(), SVR(C=10, gamma=0.01, epsilon=0.2))
learn = data[~is_test]
estimate = np.zeros(len(data))
for a, b in GroupKFold(5).split(learn, groups=learn['cell']):
    svm.fit(learn[MAIN].iloc[a], learn['health'].iloc[a])
    estimate[learn.index[b]] = svm.predict(learn[MAIN].iloc[b])
svm.fit(learn[MAIN], learn['health'])
estimate[is_test] = svm.predict(data.loc[is_test, MAIN])
data['estimate'] = estimate


def moments(source, level):
    # one row for each cell: the first time its health is at or below the level
    rows = []
    for cell, c in data.groupby('cell'):
        if c['health'].min() > 81.5:
            continue                                    # never got close to 80%
        later = c[(c[source] <= level) & (c['cycle'] >= BACK + 10)]
        if len(later) == 0:
            continue
        now = later.iloc[0]
        before = c[c['cycle'] <= now['cycle'] - BACK].iloc[-1]
        left = c['cycle'].max() - now['cycle']
        if left < 10:
            continue
        gone = now['cycle'] - before['cycle']
        rows.append({'cell': cell, 'part': now['part'], 'left': left, 'health': now[source],
                     'fall': (before[source] - now[source]) / gone * BACK, 'cycle': now['cycle'],
                     'v_slope': now['v_slope'], 'slope_change': (now['v_slope'] - before['v_slope']) / gone * BACK,
                     'v_03_change': (now['v_03'] - before['v_03']) / gone * BACK})
    return pd.DataFrame(rows)


NAMES = ['health', 'fall', 'cycle', 'v_slope', 'slope_change', 'v_03_change']


def answer(name, a, b):
    # learn from table a, answer for table b
    if name == 'average':
        return np.full(len(b), a['left'].median())
    if name == 'straight_line':
        fall = b['fall'].clip(lower=0.1)                # avoids dividing by zero
        return ((b['health'] - 80).clip(lower=0) / fall * BACK).to_numpy()
    if name == 'elastic_net':
        model = make_pipeline(StandardScaler(), ElasticNetCV(l1_ratio=[0.2, 0.5, 0.8], cv=5, max_iter=20000))
    else:
        model = RandomForestRegressor(n_estimators=300, min_samples_leaf=3, random_state=42, n_jobs=-1)
    model = TransformedTargetRegressor(model, func=np.log, inverse_func=np.exp)     # lives differ a lot
    return model.fit(a[NAMES], a['left']).predict(b[NAMES])


text = 'Error = average difference in cycles. Folds: 99 learning cells. Test: 25 test cells, scored once.\n'
text += 'Sign: above 0 means the model promises too many cycles.\n'
for source, title in [('health', 'Health measured in the lab'), ('estimate', 'Health estimated by our model')]:
    for level in [95, 90]:
        t = moments(source, level)
        a = t[t['part'] != 'test'].reset_index(drop=True)
        b = t[t['part'] == 'test'].reset_index(drop=True)
        text += f'\n**{title}, asked at {level}%** ({len(a)} learning cells, {len(b)} test cells, '
        text += f"really left in test: {b['left'].min()} to {b['left'].max()}, middle {b['left'].median():.0f})\n\n"
        text += '| Method | Folds | Test | Middle error in % | Sign |\n| --- | --- | --- | --- | --- |\n'
        for name in ['average', 'straight_line', 'elastic_net', 'random_forest']:
            folds = np.zeros(len(a))
            for x, y in KFold(5, shuffle=True, random_state=42).split(a):
                folds[y] = answer(name, a.iloc[x], a.iloc[y])
            error = answer(name, a, b) - b['left']
                        if source == 'estimate' and name == 'random_forest':
                saved = b[['cell', 'cycle', 'left']].assign(predicted=error + b['left'])
                saved.to_parquet(f'{OUT}/cycles_left_{level}.parquet', index=False)     # for the app
            text += f"| {name} | {np.abs(folds - a['left']).mean():.0f} | {error.abs().mean():.0f} "
            text += f"| {(error.abs() / b['left']).median():.0%} | {error.mean():+.0f} |\n"
write_section('Cycles left until 80%', text)
