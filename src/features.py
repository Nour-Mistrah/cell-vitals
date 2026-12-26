# src/features.py
# Describes each window (first 0.55 Ah of a discharge) with a few numbers.
# Use:  python src/features.py
import os
import numpy as np
import pandas as pd

IN = os.environ.get('IN_DIR', '/content/processed')

# Feature groups. Later scripts import this list, so we can add one group at a time.
GROUPS = {
    'voltage': ['v_01', 'v_02', 'v_03', 'v_04', 'v_05', 'v_mean', 'v_slope', 'v_bend'],
    'temperature': ['t_start', 't_end', 't_rise'],
    'change': ['d_v_01', 'd_v_03', 'd_v_05', 'd_v_mean', 'd_v_slope', 'd_t_rise'],
    'age': ['cycle'],
    'lab only': ['lab_resistance'],
}

POINTS = [0.1, 0.2, 0.3, 0.4, 0.5]          # Ah, where we read the voltage
GRID = np.linspace(0.05, 0.53, 49)          # after the first fast drop


def describe(w):
    # w = the readings of one window
    w = w.sort_values('charge_used', kind='stable')
    q = w['charge_used'].to_numpy(dtype=float)
    v = w['voltage'].to_numpy(dtype=float)
    t = w['temperature'].to_numpy(dtype=float)
    row = {}

    # voltage at five points
    for i in range(len(POINTS)):
        row[f'v_0{i + 1}'] = np.interp(POINTS[i], q, v)

    # average voltage, slope, and bend (slope at the end minus slope at the start)
    curve = np.interp(GRID, q, v)
    row['v_mean'] = curve.mean()
    row['v_slope'] = np.polyfit(GRID, curve, 1)[0]
    row['v_bend'] = (row['v_05'] - row['v_03']) / 0.2 - (row['v_03'] - row['v_01']) / 0.2

    # temperature: average of the first and last 5 readings, to calm the noise
    row['t_start'] = t[:5].mean()
    row['t_end'] = t[-5:].mean()
    row['t_rise'] = row['t_end'] - row['t_start']
    return row


if __name__ == '__main__':
    samples = pd.read_parquet(f'{IN}/samples_v1.parquet')
    windows = pd.read_parquet(f'{IN}/windows_v1.parquet')

    rows = []
    for (cell, cycle), w in windows.groupby(['cell', 'cycle']):
        row = describe(w)
        row['cell'] = cell
        row['cycle'] = cycle
        rows.append(row)
    table = samples[['cell', 'batch', 'cycle', 'health', 'resistance']]
    table = table.rename(columns={'resistance': 'lab_resistance'})
    table = table.merge(pd.DataFrame(rows), on=['cell', 'cycle'], how='left')
    table = table.sort_values(['cell', 'cycle']).reset_index(drop=True)

    # change from the first sample of the same cell, normally cycle 10
    first = table.groupby('cell').first()
    print('cells whose first sample is not cycle 10:', (first['cycle'] != 10).sum())
    for name in GROUPS['change']:
        source = name[2:]
        table[name] = table[source] - table['cell'].map(first[source])

    table.to_parquet(f'{IN}/features_v1.parquet', index=False)

    print('rows:', len(table), '  samples:', len(samples), '  cells:', table['cell'].nunique())
    print()
    print('missing values:')
    missing = table.isna().sum()
    print(missing[missing > 0].to_string() if missing.sum() > 0 else 'none')
    print()
    names = GROUPS['voltage'] + GROUPS['temperature'] + GROUPS['change']
    print(len(names), 'features:')
    print(table[names].describe().loc[['min', '50%', 'max']].T.round(3).to_string())
