# src/convert.py
# Turns one MIT/Stanford batch file (.mat) into two small Parquet files per cell.
# Use:  python src/convert.py 1       then 2, then 3
#       python src/convert.py join    once, after batches 1 and 2
import os
import sys
import h5py
import numpy as np
import pandas as pd

RAW = os.environ.get('RAW_DIR', '/content')
OUT = os.environ.get('OUT_DIR', '/content/interim')

# Cells the authors excluded (see DATA.md)
DROP = ['b1c8', 'b1c10', 'b1c12', 'b1c13', 'b1c22',
        'b3c2', 'b3c23', 'b3c32', 'b3c37', 'b3c42', 'b3c43']

# Batch 1 cells whose test continued in batch 2
JOIN = {'b1c0': 'b2c7', 'b1c1': 'b2c8', 'b1c2': 'b2c9',
        'b1c3': 'b2c15', 'b1c4': 'b2c16'}


def convert(batch_number):
    f = h5py.File(f'{RAW}/batch{batch_number}.mat', 'r')
    batch = f['batch']
    n_cells = batch['summary'].shape[0]
    log = []

    for i in range(n_cells):
        name = f'b{batch_number}c{i}'
        if name in DROP:
            print(name, 'skipped')
            continue

        # 1. one row per cycle
        s = f[batch['summary'][i, 0]]
        summary = pd.DataFrame({
            'cycle': np.arange(s['QDischarge'].shape[1]),
            'capacity': s['QDischarge'][0, :],
            'resistance': s['IR'][0, :],
            'temp_avg': s['Tavg'][0, :],
            'temp_min': s['Tmin'][0, :],
            'temp_max': s['Tmax'][0, :],
        })
        summary.insert(0, 'cell', name)

        # 2. readings while discharging (current is in C-rate, time in minutes)
        c = f[batch['cycles'][i, 0]]
        n_cycles = min(len(summary), c['V'].shape[0])
        parts = []
        for j in range(n_cycles):
            current = f[c['I'][j, 0]][()].flatten()
            keep = current < -1
            if keep.sum() == 0:
                continue
            parts.append(pd.DataFrame({
                'cycle': j,
                'time': f[c['t'][j, 0]][()].flatten()[keep],
                'current': current[keep],
                'voltage': f[c['V'][j, 0]][()].flatten()[keep],
                'temperature': f[c['T'][j, 0]][()].flatten()[keep],
                'charge_used': f[c['Qd'][j, 0]][()].flatten()[keep],
            }))
        readings = pd.concat(parts, ignore_index=True)
        numbers = ['time', 'current', 'voltage', 'temperature', 'charge_used']
        readings[numbers] = readings[numbers].astype('float32')

        summary.to_parquet(f'{OUT}/{name}_summary.parquet', index=False)
        readings.to_parquet(f'{OUT}/{name}_discharge.parquet', index=False)

        log.append({'cell': name, 'cycles': len(summary),
                    'cycles_with_readings': len(parts),
                    'first_capacity': summary['capacity'].iloc[1],
                    'last_capacity': summary['capacity'].iloc[-1],
                    'missing_values': int(summary.isna().sum().sum() + readings.isna().sum().sum())})
        print(name, 'cycles:', len(summary), 'readings:', len(readings))

    f.close()
    pd.DataFrame(log).to_csv(f'{OUT}/log_batch{batch_number}.csv', index=False)
    print('converted cells:', len(log))


def join():
    for first, second in JOIN.items():
        if not os.path.exists(f'{OUT}/{second}_summary.parquet'):
            print(first, 'already joined, or batch 2 is missing')
            continue
        shift = len(pd.read_parquet(f'{OUT}/{first}_summary.parquet'))
        for kind in ['summary', 'discharge']:
            a = pd.read_parquet(f'{OUT}/{first}_{kind}.parquet')
            b = pd.read_parquet(f'{OUT}/{second}_{kind}.parquet')
            b['cycle'] = b['cycle'] + shift
            if kind == 'summary':
                b['cell'] = first
            pd.concat([a, b], ignore_index=True).to_parquet(f'{OUT}/{first}_{kind}.parquet', index=False)
        for kind in ['discharge', 'summary']:
            os.remove(f'{OUT}/{second}_{kind}.parquet')
        print(first, '+', second, 'joined at cycle', shift)


os.makedirs(OUT, exist_ok=True)
if sys.argv[1] == 'join':
    join()
else:
    convert(int(sys.argv[1]))
