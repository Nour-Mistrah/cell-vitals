# src/explain.py
# Why does the final model work, and where does it fail?
# It only describes the model. Nothing is changed after the final test.
# Use:  python src/explain.py
import joblib
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import shap
from common import GROUPS, IN, MAIN, OUT, write_section

model = joblib.load(f'{OUT}/final_model.joblib')
features = pd.read_parquet(f'{IN}/features_v1.parquet')
split = pd.read_csv('split.csv')[['cell', 'part']]
data = features.merge(split, on='cell')
learn = data[data['part'] != 'test']
test = data[data['part'] == 'test'].sort_values(['cell', 'cycle']).reset_index(drop=True)
test['prediction'] = model.predict(test[MAIN])
test['error'] = test['prediction'] - test['health']

# 1. SHAP: how many points does each feature move the answer?
background = learn[MAIN].sample(40, random_state=42)
sample = test[MAIN].sample(150, random_state=42)
explainer = shap.PermutationExplainer(lambda x: model.predict(pd.DataFrame(x, columns=MAIN)), background.to_numpy())
values = explainer(sample.to_numpy(), max_evals=2 * (2 * len(MAIN) + 1), silent=True).values
size = pd.Series(np.abs(values).mean(axis=0), index=MAIN).sort_values(ascending=False)
text = 'How far each feature moves the answer, in health points (SHAP, 150 test samples):\n\n'
text += '| Feature | Points |\n| --- | --- |\n'
for name in size.index[:8]:
    text += f'| {name} | {size[name]:.2f} |\n'
text += '\n| Whole group | Points |\n| --- | --- |\n'
for group in ['voltage', 'change', 'temperature', 'age']:
    columns = [MAIN.index(name) for name in GROUPS[group]]
    text += f'| {group} | {np.abs(values[:, columns].sum(axis=1)).mean():.2f} |\n'

# 2. the 5 worst cells
worst = test.groupby('cell')['error'].apply(lambda e: e.abs().mean()).sort_values(ascending=False).head(5)
text += '\nThe 5 worst test cells:\n\n| Cell | Average error | With its sign | Last cycle |\n| --- | --- | --- | --- |\n'
fig, axes = plt.subplots(1, 5, figsize=(20, 4), sharey=True)
i = 0
for cell in worst.index:
    c = test[test['cell'] == cell]
    text += f"| {cell} | {worst[cell]:.2f} | {c['error'].mean():+.2f} | {c['cycle'].max()} |\n"
    axes[i].plot(c['cycle'], c['health'], color='black', label='true')
    axes[i].plot(c['cycle'], c['prediction'], '.', label='model')
    axes[i].set_title(f'{cell}, error {worst[cell]:.2f}')
    axes[i].set_xlabel('Cycle')
    i += 1
axes[0].set_ylabel('Health (%)')
axes[0].legend()
plt.tight_layout()
plt.savefig('notes/worst_cells.png', dpi=80, bbox_inches='tight')
plt.close()

# 3. the largest single errors: which feature jumps away from the cycles around it?
text += '\nThe 10 largest single errors. "Unusual feature" is the one furthest from the 4 cycles around it,\n'
text += 'measured in standard deviations of that feature:\n\n'
text += '| Cell | Cycle | True | Model | Unusual feature | How far |\n| --- | --- | --- | --- | --- | --- |\n'
spread = learn[MAIN].std()
for row in test['error'].abs().sort_values(ascending=False).index[:10]:
    r = test.loc[row]
    near = test[(test['cell'] == r['cell']) & ((test['cycle'] - r['cycle']).abs().between(1, 20))]
    jump = ((r[MAIN] - near[MAIN].median()) / spread).astype(float)
    name = jump.abs().idxmax()
    text += f"| {r['cell']} | {r['cycle']} | {r['health']:.1f} | {r['prediction']:.1f} | {name} | {jump[name]:+.1f} |\n"

# 4. does the middle of several readings help? only this reading and earlier ones are used
text += '\nTaking the middle value of the last readings (10 cycles apart):\n\n'
text += '| Readings | MAE | Within 1 point | Largest error |\n| --- | --- | --- | --- |\n'
for n in [1, 3, 5]:
    middle = test.groupby('cell')['prediction'].transform(lambda p: p.rolling(n, min_periods=1).median())
    e = (middle - test['health']).abs()
    text += f"| {n} | {e.groupby(test['cell']).mean().mean():.2f} | {(e <= 1).mean():.0%} | {e.max():.1f} |\n"

write_section('Why it works and where it fails', text)
