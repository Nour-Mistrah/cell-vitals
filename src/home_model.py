# src/home_model.py
# Machine learning on real homes: estimate health from only PART of a discharge.
# The right answers come from our own charge counting (full to nearly empty).
# Test: learn from 4 homes, then answer for the 5th, which the model has never seen.
# Use:  python src/home_model.py
import warnings
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from common import IN, OUT, write_section

warnings.filterwarnings('ignore')
# home: capacity when new (Ah), installation date
HOMES = {'14': (158, '2015-05-05'), '15': (195, '2015-07-24'), '16': (158, '2017-10-17'),
         '17': (158, '2018-01-21'), '18': (158, '2015-10-23')}
FULL, EMPTY, LONGEST, WHOLE, SERIES = 3.45, 3.10, 24, 5, 16     # the same as in T23


def windows(home, depth):
    # one row for each full-to-empty discharge: what the model sees until `depth` %, and the true health
    new, installed = HOMES[home]
    h = pd.read_parquet(f'{IN}/home_{home}.parquet').sort_values('time').reset_index(drop=True)
    minute = h['time'].to_numpy().astype('datetime64[m]').astype('int64')
    current = h['current'].fillna(0).to_numpy(dtype=float)
    voltage = h['voltage'].to_numpy(dtype=float) / SERIES
    jump = np.diff(current)
    sudden = (np.abs(jump) > 30) & (np.diff(minute) == 1)
    rest = voltage - current * np.nanmedian(np.diff(voltage)[sudden] / jump[sudden])
    new_piece = np.r_[True, np.diff(minute) > 2]
    piece = pd.Series(np.cumsum(new_piece))
    days = piece.map(piece.value_counts()).to_numpy() / 1440
    charge = current.cumsum() / 60
    full = (voltage >= FULL) & (current >= 0) & (current < 10)
    empty = (rest <= EMPTY) & (current < 0)

    rows = []
    last = -1
    for i in range(len(h)):
        if new_piece[i]:
            last = -1
        if full[i]:
            last = i
        elif empty[i] and last >= 0:
            if (minute[i] - minute[last]) / 60 <= LONGEST and days[i] >= WHOLE:
                used = (charge[last] - charge[last:i + 1]) / new * 100          # % of a new battery
                if used[-1] > max(depth, 60):                                   # leaves out broken counts
                    stop = np.argmax(used >= depth)                             # nothing after this is seen
                    seen, r, c = used[:stop + 1], rest[last:last + stop + 1], current[last:last + stop + 1]
                    row = {'home': home, 'time': h['time'].iloc[i], 'health': used[-1],
                           'age': (h['time'].iloc[last] - pd.Timestamp(installed)).days / 365.25}
                    for point in range(10, depth + 1, 10):
                        here = (np.abs(seen - point) <= 2) & (c < 0)
                        row[f'v_{point}'] = np.median(r[here]) if here.any() else np.nan
                    rows.append(row)
            last = -1
    return pd.DataFrame(rows).dropna()


def fit_predict(name, columns, learn, test):
    if name == 'naive':
        return np.full(len(test), learn.groupby('home')['health'].mean().mean())
    model = {'age only': LinearRegression(), 'ridge': Ridge(alpha=1),
             'svr': SVR(C=10, gamma=0.01, epsilon=0.2),
             'random_forest': RandomForestRegressor(n_estimators=300, min_samples_leaf=5, random_state=42, n_jobs=-1)}[name]
    model = make_pipeline(StandardScaler(), model)
    # every home counts the same, even if it has fewer discharges
    weight = 1 / learn.groupby('home')['health'].transform('size')
    weight = weight / weight.mean()
    model.fit(learn[columns], learn['health'], **{model.steps[-1][0] + '__sample_weight': weight})
    return model.predict(test[columns])


def error(name, columns, learn, test):
    return np.abs(fit_predict(name, columns, learn, test) - test['health']).mean()


text = 'Health = charge from full to nearly empty, in % of the capacity when new.\n'
text += 'Each home is answered by a model that never saw it. The kind of model is chosen with the other 4 homes only.\n'
summary = ''
for depth in [30, 50, 70]:
    data = pd.concat([windows(home, depth) for home in HOMES], ignore_index=True)
    points = [f'v_{p}' for p in range(10, depth + 1, 10)]
    choices = [(name, columns) for name in ['ridge', 'svr', 'random_forest'] for columns in [points, points + ['age']]]
    rows = ''
    totals = {'naive': [], 'age only': [], 'model': []}
    results = []
    for home in HOMES:
        test = data[data['home'] == home].copy()
        learn = data[data['home'] != home]
        # choose: each of the 4 learning homes plays the unknown home once
        best = 999
        for name, columns in choices:
            e = np.mean([error(name, columns, learn[learn['home'] != other], learn[learn['home'] == other])
                         for other in learn['home'].unique()])
            if e < best:
                best = e
                chosen = (name, columns)
        naive = error('naive', [], learn, test)
        age = error('age only', ['age'], learn, test)
        test['prediction'] = fit_predict(chosen[0], chosen[1], learn, test)
        mine = np.abs(test['prediction'] - test['health']).mean()
        totals['naive'].append(naive)
        totals['age only'].append(age)
        totals['model'].append(mine)
        results.append(test)
        label = chosen[0] + (' + age' if 'age' in chosen[1] else '')
        rows += f"| {home} | {len(test)} | {test['health'].median():.0f}% | {naive:.2f} | {age:.2f} | {mine:.2f} | {label} |\n"
    average = {k: np.mean(v) for k, v in totals.items()}
    summary += f"| {depth}% | {average['naive']:.2f} | {average['age only']:.2f} | {average['model']:.2f} |\n"
    print(f'depth {depth}% done')
    if depth == 50:
        text += '\n**The model sees half a discharge.** Errors in points:\n\n'
        text += '| Unseen home | Discharges | Usual health | Naive | Age only | Our model | Chosen |\n'
        text += '| --- | --- | --- | --- | --- | --- | --- |\n' + rows
        kept = pd.concat(results)
        kept.to_parquet(f'{OUT}/home_model_50.parquet', index=False)

text += '\n**How much must it see?** Average over the 5 homes:\n\n'
text += '| Seen (% of a new battery) | Naive | Age only | Our model |\n| --- | --- | --- | --- |\n' + summary

fig, axes = plt.subplots(1, 5, figsize=(21, 4), sharey=True)
i = 0
for home in HOMES:
    t = kept[kept['home'] == home]
    axes[i].plot(t['time'], t['health'], '.', color='black', markersize=4, label='true (counted)')
    axes[i].plot(t['time'], t['prediction'], '.', markersize=4, label='model, half a discharge')
    axes[i].set_title(f'Home {home}, never seen by the model')
    axes[i].tick_params(axis='x', rotation=45)
    i += 1
axes[0].set_ylabel('Health (%)')
axes[0].set_ylim(70, 100)
axes[0].legend()
plt.tight_layout()
plt.savefig('notes/home_model.png', dpi=80, bbox_inches='tight')
plt.close()
write_section('Machine learning on real homes', text)
