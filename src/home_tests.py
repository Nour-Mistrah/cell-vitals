# src/home_tests.py
# Do our estimates from normal use agree with the capacity tests done in the homes?
# The limits are the same for every home. Nothing is tuned to the tests.
# Use:  python src/home_tests.py 15 17 19
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common import IN, write_section

SERIES = {'14': 16, '15': 16, '16': 16, '17': 16, '18': 16, '19': 14, '20': 14, '21': 14}
FULL, LONGEST, WHOLE = 3.45, 24, 5      # the same as in home_capacity.py
AROUND = 60                             # days before and after a test
systems = sys.argv[1:]

dates = pd.read_excel('/content/meta/00_Data/00_Metadata/Capacity_Tests.xlsx')
dates['ID'] = dates['ID'].astype(int).astype(str)


def load(system):
    h = pd.read_parquet(f'{IN}/home_{system}.parquet').sort_values('time').reset_index(drop=True)
    h['minute'] = h['time'].to_numpy().astype('datetime64[m]').astype('int64')
    h['v'] = h['voltage'] / SERIES[system]
    jump = h['current'].diff()
    sudden = (jump.abs() > 30) & (h['minute'].diff() == 1)
    resistance = (h['v'].diff()[sudden] / jump[sudden]).median()
    h['rest_v'] = h['v'] - h['current'] * resistance
    h['charge'] = h['current'].fillna(0).astype(float).cumsum() / 60
    h['new_piece'] = h['minute'].diff().fillna(99) > 2
    piece = h['new_piece'].cumsum()
    h['piece_days'] = piece.map(piece.value_counts()) / 1440
    h['full'] = (h['v'] >= FULL) & (h['current'] >= 0) & (h['current'] < 10)
    return h


def count(h, limit):
    # charge from the last full moment to the first nearly empty moment after it
    empty = ((h['rest_v'] <= limit) & (h['current'] < 0)).to_numpy()
    full, new = h['full'].to_numpy(), h['new_piece'].to_numpy()
    minute, charge, days = h['minute'].to_numpy(), h['charge'].to_numpy(), h['piece_days'].to_numpy()
    rows = []
    last = -1
    for i in range(len(h)):
        if new[i]:
            last = -1
        if full[i]:
            last = i
        elif empty[i] and last >= 0:
            if (minute[i] - minute[last]) / 60 <= LONGEST and days[i] >= WHOLE:
                rows.append([h['time'].iloc[i], charge[last] - charge[i]])
            last = -1
    return pd.DataFrame(rows, columns=['time', 'capacity']).astype({'time': 'datetime64[ns]', 'capacity': 'float64'})


rows = []
fig, axes = plt.subplots(1, len(systems), figsize=(6.5 * len(systems), 4.6), squeeze=False)
for k in range(len(systems)):
    system = systems[k]
    h = load(system)
    for limit in [3.10, 3.15]:
        c = count(h, limit)
        for start in dates.loc[dates['ID'] == system, 'Start Time']:
            # the test itself: the count that ends within 6 hours of its start
            test = c[(c['time'] >= start) & (c['time'] <= start + pd.Timedelta(hours=6))]
            use = c[((c['time'] - start).abs() <= pd.Timedelta(days=AROUND)) & (c['time'].dt.date != start.date())]
            value = test['capacity'].iloc[0] if len(test) else np.nan
            guess = use['capacity'].median() if len(use) >= 3 else np.nan
            rows.append([system, start.date(), limit, value, guess, len(use)])
        if limit == 3.15:
            axes[0][k].plot(c['time'], c['capacity'], '.', color='lightgray', label='normal use')
            t = [r for r in rows if r[0] == system and r[2] == limit]
            axes[0][k].plot([pd.Timestamp(r[1]) for r in t], [r[3] for r in t], 'r*', markersize=14, label='capacity test')
            axes[0][k].set_title(f'Home {system}')
            if len(c) > 0:
                axes[0][k].set_ylim(0.5 * c['capacity'].median(), 1.3 * c['capacity'].median())
            else:
                axes[0][k].text(0.5, 0.5, 'never nearly empty: no counts', ha='center', transform=axes[0][k].transAxes)
            axes[0][k].set_ylabel('Charge from full to nearly empty (Ah)')
            axes[0][k].legend(loc='lower left')
plt.tight_layout()
plt.savefig('notes/home_tests.png', dpi=80, bbox_inches='tight')
plt.close()

t = pd.DataFrame(rows, columns=['home', 'test', 'limit', 'measured', 'estimate', 'counts'])
t['error'] = (t['estimate'] / t['measured'] - 1) * 100
text = 'Both columns are the charge from full to the same "nearly empty" limit, in Ah.\n'
text += f'Estimate = middle value of normal use, up to {AROUND} days before and after, without the test day.\n'
for limit in [3.10, 3.15]:
    part = t[t['limit'] == limit]
    ready = part.dropna(subset=['error'])
    text += f'\n**Nearly empty = {limit:.2f} V per cell**\n\n'
    text += '| Home | Test | Measured in the test | Estimate from normal use | Counts | Error |\n'
    text += '| --- | --- | --- | --- | --- | --- |\n'
    for i, r in part.iterrows():
        a = 'no count' if np.isnan(r['measured']) else f"{r['measured']:.1f}"
        b = 'too few' if np.isnan(r['estimate']) else f"{r['estimate']:.1f}"
        e = '-' if np.isnan(r['error']) else f"{r['error']:+.1f}%"
        text += f"| {r['home']} | {r['test']} | {a} | {b} | {r['counts']} | {e} |\n"
    text += f'\nCompared: {len(ready)} of {len(part)} tests. '
    if len(ready):
        text += f"Average error {ready['error'].abs().mean():.1f}%, largest {ready['error'].abs().max():.1f}%.\n"
write_section('Home estimates against the real tests', text)
