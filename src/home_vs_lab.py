# src/home_vs_lab.py
# How different is a real home battery from the lab cells?
# Use:  python src/home_vs_lab.py 15
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from common import IN, write_section

SYSTEM = sys.argv[1]
# the LFP systems: capacity when new (Ah), cells in series
LFP = {'14': (158, 16), '15': (195, 16), '16': (158, 16), '17': (158, 16), '18': (158, 16),
       '19': (200, 14), '20': (200, 14), '21': (300, 14)}
TESTS = {'14': '2017-06-02 09:42', '15': '2017-06-05 17:58', '17': '2019-05-03 14:57',
         '19': '2018-02-20 09:54', '20': '2017-06-17 20:22', '21': '2017-05-31 11:39'}
NEW, SERIES = LFP[SYSTEM]
FULL, EMPTY = 3.45, 3.00        # volts per cell: our own limits for "full" and "nearly empty"

home = pd.read_parquet(f'{IN}/home_{SYSTEM}.parquet').set_index('time')
home['cell_voltage'] = home['voltage'] / SERIES
home['rate'] = home['current'].abs() / NEW              # 1 = empties a new battery in one hour
home['out'] = -home['current'].clip(upper=0) / 60       # Ah taken out in this minute
lab = pd.read_parquet(f'{IN}/windows_v1.parquet')
lab_rate = lab['current'].abs().median()
lab_time = lab.groupby(['cell', 'cycle'])['time'].agg(['min', 'max'])      # minutes, from the start of the cycle
lab_minutes = (lab_time['max'] - lab_time['min']).median()

# whole days only
days = home.resample('1D').agg({'out': 'sum', 'cell_voltage': ['max', 'min'], 'voltage': 'size'})
days.columns = ['out', 'highest', 'lowest', 'minutes']
hours = (home['current'] < -2).resample('1D').sum() / 60
days['hours'] = hours
days = days[days['minutes'] > 1400]
covered = len(home) / ((home.index[-1] - home.index[0]).total_seconds() / 60 + 1)

using = home[home['current'] < -2]
low, high = using['rate'].quantile([0.05, 0.95])
v_low, v_high = using['cell_voltage'].quantile([0.05, 0.95])
t_low, t_high = home['temperature'].quantile([0.01, 0.99])
lv_low, lv_high = lab['voltage'].quantile([0.05, 0.95])
lt_low, lt_high = lab['temperature'].quantile([0.01, 0.99])

text = f'Home system {SYSTEM}: LFP, {NEW} Ah when new, {SERIES} cells in series. {len(days)} complete days.\n\n'
text += '| | Lab cells | Home battery |\n| --- | --- | --- |\n'
text += f'| Speed of discharge | {lab_rate:.1f} C, always the same | {using["rate"].median():.2f} C in the middle, {low:.2f} to {high:.2f} |\n'
text += f'| Time to use half the battery | {lab_end["time"].median():.0f} minutes | spread over {days["hours"].median():.0f} hours of use a day |\n'
text += f'| Voltage of one cell in use | {lv_low:.2f} to {lv_high:.2f} V | {v_low:.2f} to {v_high:.2f} V |\n'
text += f'| Temperature | {lt_low:.0f} to {lt_high:.0f} °C | {t_low:.0f} to {t_high:.0f} °C |\n'
text += f'| Used each day or cycle | all of it | {days["out"].median() / NEW:.0%} in the middle |\n'
text += f'| Reaches full (over {FULL} V) | every cycle | {(days["highest"] >= FULL).mean():.0%} of days |\n'
text += f'| Gets nearly empty (under {EMPTY:.2f} V) | every cycle | {(days["lowest"] <= EMPTY).mean():.0%} of days |\n'
text += f'| Both on the same day | every cycle | {((days["highest"] >= FULL) & (days["lowest"] <= EMPTY)).mean():.0%} of days |\n'
text += f'| Data recorded | all of it | {covered:.0%} of the period |\n'

# pictures: a usual day, a year, and one full discharge of each
fig, axes = plt.subplots(1, 3, figsize=(19, 4.6))
year = days.groupby(days.index.year).size().idxmax()
summer = days[(days.index.year == year) & days.index.month.isin([5, 6, 7])]
day = (summer['out'] - summer['out'].median()).abs().idxmin()
d = home[day:day + pd.Timedelta(hours=24)]
axes[0].plot(d.index.hour + d.index.minute / 60, d['current'] / NEW, '.', markersize=2)
axes[0].axhline(0, color='black', linewidth=0.8)
axes[0].set_title(f'One day at home ({day.date()})')
axes[0].set_xlabel('Hour of the day')
axes[0].set_ylabel('Speed (C): above 0 charging, below 0 in use')

y = days[days.index.year == year]
axes[1].bar(y.index, y['out'] / NEW * 100, width=1)
axes[1].set_title(f'One year at home ({year})')
axes[1].set_ylabel('Used each day (% of a new battery)')
axes[1].tick_params(axis='x', rotation=45)

start = pd.Timestamp(TESTS[SYSTEM])
t = home[start:start + pd.Timedelta(hours=4)]
strong = t[t['current'] < -0.2 * NEW]
t = t[strong.index[0]:strong.index[-1]]
axes[2].plot(t['out'].cumsum() / NEW * 100, t['cell_voltage'], label=f'home, about {strong["rate"].median():.1f} C')
one = lab[(lab['cell'] == 'b1c43') & (lab['cycle'] == 10)]
axes[2].plot(one['charge_used'] / 1.1 * 100, one['voltage'], label=f'lab, {lab_rate:.0f} C (first half)')
axes[2].set_title('A home capacity test and a lab discharge')
axes[2].set_xlabel('Charge used (% of a new battery)')
axes[2].set_ylabel('Voltage of one cell (V)')
axes[2].set_ylim(2.8, 3.5)
axes[2].legend()
plt.tight_layout()
plt.savefig('notes/home_vs_lab.png', dpi=80, bbox_inches='tight')
plt.close()
write_section(f'Home battery {SYSTEM} against the lab', text)
