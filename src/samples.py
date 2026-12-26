# src/samples.py
# Decides what the model sees and what it must predict.
#   sees:     the start of one discharge, until 0.55 Ah has been used
#   predicts: health of that cycle, in % of 1.1 Ah
# Use:  python src/samples.py
import glob
import os
import pandas as pd

IN = os.environ.get('IN_DIR', '/content/clean')
OUT = os.environ.get('OUT_DIR', '/content/processed')

WINDOW = 0.55           # Ah, half of a new cell
EVERY = 10              # keep cycles 10, 20, 30 ... because neighbours are almost copies

os.makedirs(OUT, exist_ok=True)
samples = []
windows = []
too_short = 0

for path in sorted(glob.glob(f'{IN}/*_summary.parquet')):
    name = os.path.basename(path).replace('_summary.parquet', '')
    s = pd.read_parquet(path)
    s = s[s['cycle'] % EVERY == 0]

    r = pd.read_parquet(f'{IN}/{name}_discharge.parquet')
    r = r[r['cycle'].isin(s['cycle']) & (r['charge_used'] <= WINDOW)]

    for cycle, w in r.groupby('cycle'):
        start = float(w['charge_used'].iloc[0])
        end = float(w['charge_used'].iloc[-1])

        # the window must really cover 0 to 0.55 Ah
        if start > 0.02 or end < WINDOW - 0.02 or len(w) < 20:
            too_short += 1
            continue

        row = s[s['cycle'] == cycle].iloc[0]
        samples.append({'cell': name, 'batch': name[:2], 'cycle': int(cycle),
                        'health': float(row['health']),
                        'resistance': float(row['resistance']),
                        'window_start': start, 'window_end': end, 'readings': len(w)})
        w = w.copy()
        w.insert(0, 'cell', name)
        windows.append(w)

samples = pd.DataFrame(samples)
windows = pd.concat(windows, ignore_index=True)
samples.to_parquet(f'{OUT}/samples_v1.parquet', index=False)
windows.to_parquet(f'{OUT}/windows_v1.parquet', index=False)

print('cells:', samples['cell'].nunique())
print('samples:', len(samples))
print('left out, window not complete:', too_short)
print('missing health values:', samples['health'].isna().sum())
print('health from', round(samples['health'].min(), 1), 'to', round(samples['health'].max(), 1))
print('largest charge seen by the model:', round(float(windows['charge_used'].max()), 4), 'Ah')
print('fewest and most samples in one cell:', samples.groupby('cell').size().min(), samples.groupby('cell').size().max())
