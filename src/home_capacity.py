# src/home_capacity.py
# Capacity of a real home battery, by counting the charge between full and nearly empty.
# Use:  python src/home_capacity.py 15
import os
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from common import IN, OUT, write_section

SYSTEM = sys.argv[1]
SERIES = {'14': 16, '15': 16, '16': 16, '17': 16, '18': 16, '19': 14, '20': 14, '21': 14}[SYSTEM]
FULL = 3.45             # volts per cell, while the charging current is almost zero
EMPTY = 3.10            # volts per cell, after removing the effect of the load
LONGEST = 24            # hours from full to empty; longer ones collect small errors
WHOLE = 5               # days: shorter pieces between two gaps are not used (see below)

home = pd.read_parquet(f'{IN}/home_{SYSTEM}.parquet').sort_values('time').reset_index(drop=True)
minute = home['time'].to_numpy().astype('datetime64[m]').astype('int64')
current = home['current'].to_numpy(dtype=float)
voltage = home['voltage'].to_numpy(dtype=float) / SERIES

# a load pulls the voltage down. How much? look at sudden jumps of the current
jump = np.diff(current)
sudden = (np.abs(jump) > 30) & (np.diff(minute) == 1)
resistance = np.median(np.diff(voltage)[sudden] / jump[sudden])
rest_voltage = voltage - current * resistance
print(f'resistance of one cell group: {resistance * 1000:.2f} milliohm')

# the recording is cut into pieces by gaps. In short pieces the counted charge is an exact
# fraction (1/5, 2/5, 4/5) of the normal one, so their clock cannot be trusted
new_piece = np.r_[True, np.diff(minute) > 2]
piece = np.cumsum(new_piece)
piece_days = pd.Series(piece).map(pd.Series(piece).value_counts()).to_numpy() / 1440

charge = np.nan_to_num(current).cumsum() / 60           # Ah, up when charging, down in use
full = (voltage >= FULL) & (current >= 0) & (current < 10)


def count(empty_limit):
    # from the last full moment to the first nearly empty moment after it
    empty = (rest_voltage <= empty_limit) & (current < 0)
    rows = []
    last_full = -1
    for i in range(len(home)):
        if new_piece[i]:
            last_full = -1
        if full[i]:
            last_full = i
        elif empty[i] and last_full >= 0:
            hours = (minute[i] - minute[last_full]) / 60
            if hours <= LONGEST:
                rows.append([home['time'].iloc[i], charge[last_full] - charge[i], hours, piece_days[i]])
            last_full = -1
    return pd.DataFrame(rows, columns=['time', 'capacity', 'hours', 'piece_days'])


found = count(EMPTY)
good = found[found['piece_days'] >= WHOLE].copy()
good['quarter'] = good['time'].dt.to_period('Q').astype(str)
os.makedirs(OUT, exist_ok=True)
good.to_parquet(f'{OUT}/home_{SYSTEM}_capacity.parquet', index=False)

table = good.groupby('quarter')['capacity'].agg(['size', 'median', lambda c: c.quantile(0.25), lambda c: c.quantile(0.75)])
table.columns = ['size', 'middle', 'low', 'high']
table = table[table['size'] >= 3]
start = table['middle'].iloc[0]
quarters = pd.period_range(home['time'].min(), home['time'].max(), freq='Q')

text = f'Charge counted from full (over {FULL} V, almost no current) to nearly empty (under {EMPTY:.2f} V without load).\n'
text += f'{len(found)} times found, {len(good)} used: the others are in short pieces of recording (under {WHOLE} days).\n'
text += f'{len(table)} of {len(quarters)} quarters have at least 3 measurements.\n\n'
text += '| Quarter | Measurements | Capacity (Ah, middle) | Half of them between | Compared with the first |\n'
text += '| --- | --- | --- | --- | --- |\n'
for q, r in table.iterrows():
    text += f"| {q} | {r['size']:.0f} | {r['middle']:.1f} | {r['low']:.1f} and {r['high']:.1f} | {r['middle'] / start:.0%} |\n"

# does the answer depend on our choice of "nearly empty"?
text += '\nThe same with other limits for nearly empty (first and last year):\n\n'
text += '| Limit | First year (Ah) | Last year (Ah) | Loss |\n| --- | --- | --- | --- |\n'
for limit in [3.05, 3.10, 3.15]:
    c = count(limit)
    c = c[c['piece_days'] >= WHOLE]
    year = c.groupby(c['time'].dt.year)['capacity'].median()
    text += f'| {limit:.2f} V | {year.iloc[0]:.1f} | {year.iloc[-1]:.1f} | {1 - year.iloc[-1] / year.iloc[0]:.0%} |\n'

plt.figure(figsize=(11, 5))
plt.plot(good['time'], good['capacity'], '.', color='lightgray', label='one full-to-empty count')
middle_day = pd.PeriodIndex(table.index, freq='Q').start_time + pd.Timedelta(days=45)
plt.plot(middle_day, table['middle'], 'o-', label='middle value of 3 months')
plt.ylim(100, 200)
plt.ylabel('Capacity (Ah)')
plt.title(f'Capacity of home battery {SYSTEM}, from normal use')
plt.legend()
plt.savefig('notes/home_capacity.png', dpi=80, bbox_inches='tight')
plt.close()
write_section(f'Capacity of home battery {SYSTEM}', text)
