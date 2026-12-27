# src/short_windows.py
# How little of the discharge can the model see and still work?
# Same model, with the window cut at 0.2, 0.4 and 0.55 Ah.
# Only the 99 learning cells are used (5 folds by cell). The test cells are not touched.
# Use:  python src/short_windows.py
import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from common import IN, make_table, write_section
from metrics import score

samples = pd.read_parquet(f'{IN}/samples_v1.parquet')[['cell', 'cycle', 'health']]
split = pd.read_csv('split.csv')[['cell', 'part']]
samples = samples.merge(split, on='cell')
samples = samples[samples['part'] != 'test']
windows = pd.read_parquet(f'{IN}/windows_v1.parquet')
windows = windows[windows['cell'].isin(samples['cell'].unique())]
print('cells:', samples['cell'].nunique())

text = 'Errors in 5 folds of the 99 learning cells, with the settings of the final model.\n\n'
text += '| Window | Share of a new battery | MAE with age | Below 90 | MAE without age |\n| --- | --- | --- | --- | --- |\n'
for limit in [0.2, 0.4, 0.55]:
    points = np.linspace(0.06, limit - 0.02, 5)
    rows = []
    for (cell, cycle), w in windows[windows['charge_used'] <= limit].groupby(['cell', 'cycle']):
        w = w.sort_values('charge_used', kind='stable')
        v = np.interp(points, w['charge_used'], w['voltage'])
        t = w['temperature'].to_numpy()
        slope = np.polyfit(points, v, 1)[0]
        bend = (v[4] - v[2]) / (points[4] - points[2]) - (v[2] - v[0]) / (points[2] - points[0])
        rows.append([cell, cycle, *v, v.mean(), slope, bend, t[:5].mean(), t[-5:].mean(), t[-5:].mean() - t[:5].mean()])
    names = ['v1', 'v2', 'v3', 'v4', 'v5', 'mean', 'slope', 'bend', 't_start', 't_end', 't_rise']
    data = samples.merge(pd.DataFrame(rows, columns=['cell', 'cycle'] + names), on=['cell', 'cycle'])
    data = data.sort_values(['cell', 'cycle']).reset_index(drop=True)
    for name in ['v1', 'v3', 'v5', 'mean', 'slope', 't_rise']:
        data['d_' + name] = data[name] - data.groupby('cell')[name].transform('first')
        names.append('d_' + name)

    results = []
    for used in [names + ['cycle'], names]:
        prediction = np.zeros(len(data))
        for a, b in GroupKFold(5).split(data, groups=data['cell']):
            model = make_pipeline(StandardScaler(), SVR(C=10, gamma=0.01, epsilon=0.2))
            model.fit(data[used].iloc[a], data['health'].iloc[a])
            prediction[b] = model.predict(data[used].iloc[b])
        results.append(score(make_table(data, prediction), repeats=1))
    text += f"| {limit} Ah | {limit / 1.1:.0%} | {results[0]['MAE']:.2f} | {results[0]['MAE below 90']:.2f} | {results[1]['MAE']:.2f} |\n"
    print(limit, 'done')

write_section('Shorter windows', text)
