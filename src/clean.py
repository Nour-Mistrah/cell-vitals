# src/clean.py
# Cleans the converted cells and saves them to a new folder.
# Use:  python src/clean.py
import glob
import os
import numpy as np
import pandas as pd

IN = os.environ.get('IN_DIR', '/content/interim')
OUT = os.environ.get('OUT_DIR', '/content/clean')

NEW_CAPACITY = 1.1      # Ah, the maker's value for a new cell
END = 80                # stop every cell here (%), so all batches are comparable
JUMP = 1.0              # a cycle more than 1 point outside its neighbours is a spike
NEIGHBOURS = 15         # cycles to look at on each side

os.makedirs(OUT, exist_ok=True)
log = []

for path in sorted(glob.glob(f'{IN}/*_summary.parquet')):
    name = os.path.basename(path).replace('_summary.parquet', '')
    s = pd.read_parquet(path)
    s['health'] = s['capacity'] / NEW_CAPACITY * 100
    start = len(s)

    # 1. the first cycle is a preparation cycle in some cells, so drop it in all
    s = s[s['cycle'] > 0]
    first = start - len(s)

    # 2. impossible capacity
    before = len(s)
    s = s[(s['health'] > 50) & (s['health'] < 110)].reset_index(drop=True)
    impossible = before - len(s)

    # 3. spikes: compare with the middle value of the cycles before and after.
    #    A normal fall lies between the two, so a fast-ageing cell is not punished.
    previous = s['health'].shift(1).rolling(NEIGHBOURS, min_periods=1).median()
    following = s['health'][::-1].shift(1).rolling(NEIGHBOURS, min_periods=1).median()[::-1]
    highest = np.fmax(previous, following) + JUMP
    lowest = np.fmin(previous, following) - JUMP
    lowest[following.isna()] = -np.inf          # the last cycle has nothing after it
    highest[previous.isna()] = np.inf           # the first cycle has nothing before it
    spike = (s['health'] > highest) | (s['health'] < lowest)
    s = s[~spike].reset_index(drop=True)

    # 4. stop at 80 %
    below = s.index[s['health'] < END]
    cut = 0
    if len(below) > 0:
        cut = len(s) - below[0]
        s = s.loc[:below[0] - 1]

    # 5. mark, but keep, cycles with a doubtful resistance or temperature
    no_resistance = s['resistance'] <= 0
    s.loc[no_resistance, 'resistance'] = np.nan
    s['temp_ok'] = (s['temp_min'] > 20) & (s['temp_max'] < 60)

    # 6. keep the readings of the same cycles
    r = pd.read_parquet(f'{IN}/{name}_discharge.parquet')
    r = r[r['cycle'].isin(s['cycle'])]
    no_readings = len(s) - r['cycle'].nunique()

    s.to_parquet(f'{OUT}/{name}_summary.parquet', index=False)
    r.to_parquet(f'{OUT}/{name}_discharge.parquet', index=False)

    log.append({'cell': name, 'cycles_before': start, 'first': first,
                'impossible': impossible, 'spikes': int(spike.sum()), 'below_80': cut,
                'cycles_after': len(s),
                'broken_percent': round((impossible + spike.sum()) / start * 100, 2),
                'no_resistance': int(no_resistance.sum()),
                'temp_doubtful': int((~s['temp_ok']).sum()),
                'no_readings': no_readings})

log = pd.DataFrame(log)
log.to_csv(f'{OUT}/cleaning_log.csv', index=False)

print('cells:', len(log))
print(log[['cycles_before', 'first', 'impossible', 'spikes', 'below_80', 'cycles_after',
           'no_resistance', 'temp_doubtful', 'no_readings']].sum().to_string())
print('\ncells with more than 5 % broken cycles:')
print(log[log['broken_percent'] > 5][['cell', 'cycles_before', 'impossible', 'spikes', 'broken_percent']].to_string(index=False))
