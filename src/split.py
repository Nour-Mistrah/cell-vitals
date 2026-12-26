# src/split.py
# Puts every cell in one part only: 74 train, 25 validation, 25 test.
# Cells are sorted by batch and by life, then taken five neighbours at a time:
# 3 go to train, 1 to validation, 1 to test. So the three parts look alike.
# Use:  python src/split.py
import os
import random
import pandas as pd

SAMPLES = os.environ.get('SAMPLES', '/content/processed/samples_v1.parquet')
OUT = os.environ.get('OUT', 'split.csv')
SEED = 42               # never change it after the first run

samples = pd.read_parquet(SAMPLES)
cells = samples.groupby('cell').agg(batch=('batch', 'first'),
                                    last_cycle=('cycle', 'max'),
                                    samples=('cycle', 'size')).reset_index()
cells = cells.sort_values(['batch', 'last_cycle', 'cell']).reset_index(drop=True)

random.seed(SEED)
parts = []
while len(parts) < len(cells):
    left = len(cells) - len(parts)
    if left >= 5:
        group = ['train', 'train', 'train', 'validation', 'test']
    else:
        group = ['validation', 'test', 'train', 'train'][:left]
    random.shuffle(group)
    parts = parts + group
cells['part'] = parts

cells = cells.sort_values('cell')
cells.to_csv(OUT, index=False)

print('cells in each part:')
print(cells['part'].value_counts().to_string())
print()
print('cells of each batch:')
print(pd.crosstab(cells['part'], cells['batch']).to_string())
print()
print('life in cycles:')
print(cells.groupby('part')['last_cycle'].agg(['min', 'median', 'max']).to_string())
print()
both = samples.merge(cells[['cell', 'part']], on='cell')
both['weak'] = both['health'] < 90
print('samples, and share below 90% health:')
print(both.groupby('part').agg(samples=('cycle', 'size'), weak_share=('weak', 'mean')).round(3).to_string())
print()
print('cells in more than one part:', (cells.groupby('cell')['part'].nunique() > 1).sum())
print('cells without a part:', len(set(samples['cell']) - set(cells['cell'])))
