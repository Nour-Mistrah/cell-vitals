# src/home_reduce.py
# Real home batteries (RWTH Aachen, CC BY 4.0): from one reading per second to one per minute.
# Current above 0 = charging, below 0 = discharging.
# Use:  python src/home_reduce.py 15
import os
import sys
import zipfile
import pandas as pd

SYSTEM = sys.argv[1]
ZIP = os.environ.get('HOME_ZIP', f'/content/Data_ID_{SYSTEM}.zip')
OUT = os.environ.get('OUT_DIR', '/content/processed')
os.makedirs(OUT, exist_ok=True)

months = []
with zipfile.ZipFile(ZIP) as z:
    names = sorted(n for n in z.namelist() if n.endswith('.csv'))
    print('months:', len(names))
    for name in names:
        d = pd.read_csv(z.open(name))
        d['time'] = pd.to_datetime(d['Time'], format='%d-%b-%Y %H:%M:%S').dt.floor('min')
        d['seconds'] = d['I_in_A'].notna().astype('int64')
        m = d.groupby('time').agg(voltage=('V_in_V', 'mean'), current=('I_in_A', 'mean'),
                                  temperature=('T_Bat_in_C', 'mean'), room=('T_Room_in_C', 'mean'),
                                  filled=('Interpolated', 'mean'), seconds=('seconds', 'sum'))
        m = m[m['seconds'] > 0].astype('float32').reset_index()
        months.append(m)
        print(name, len(m), 'minutes', flush=True)

table = pd.concat(months).sort_values('time').drop_duplicates('time').reset_index(drop=True)
table.to_parquet(f'{OUT}/home_{SYSTEM}.parquet', index=False)

all_minutes = (table['time'].max() - table['time'].min()).total_seconds() / 60 + 1
print('from', table['time'].min(), 'to', table['time'].max())
print('minutes:', len(table), f'({len(table) / all_minutes:.0%} of the whole period)')
print('share filled in by the authors:', f"{table['filled'].mean():.1%}")
