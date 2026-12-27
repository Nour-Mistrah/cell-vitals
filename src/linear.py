# src/linear.py
# Linear regression, ridge, lasso and elastic net.
# Settings are chosen inside the 74 training cells (5 folds by cell).
# Then each model is scored once on the validation cells.
# Use:  python src/linear.py
import warnings
import pandas as pd
from sklearn.base import clone
from sklearn.exceptions import ConvergenceWarning
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import GROUPS, HEADER, MAIN, WITH_LAB, fold_error, load, validation_row, write_section

warnings.filterwarnings('ignore', category=ConvergenceWarning)


def build(model):
    # fill the missing lab value, scale, then the model: all learned from training cells only
    return make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), clone(model))


STRENGTHS = [0.001, 0.003, 0.01, 0.03, 0.1, 0.3, 1]
candidates = {'linear': [('none', LinearRegression())], 'ridge': [], 'lasso': [], 'elastic_net': []}
for a in [0.1, 1, 10, 100, 1000]:
    candidates['ridge'].append((f'strength {a}', Ridge(alpha=a)))
for a in STRENGTHS:
    candidates['lasso'].append((f'strength {a}', Lasso(alpha=a, max_iter=20000)))
    for share in [0.2, 0.5, 0.8]:
        candidates['elastic_net'].append((f'strength {a}, lasso share {share}',
                                          ElasticNet(alpha=a, l1_ratio=share, max_iter=20000)))

train, validation = load()
print('train cells:', train['cell'].nunique(), '  validation cells:', validation['cell'].nunique())

text = 'Settings chosen in 5 folds of the training cells. Scores are on the 25 validation cells.\n\n'
text += HEADER
fold_lines = ''
best_lasso = None

for ending, names in [('', MAIN), ('_with_lab', WITH_LAB)]:
    for kind in candidates:
        best_error = 999
        for setting, model in candidates[kind]:
            error = fold_error(build(model), names, train)
            if error < best_error:
                best_error = error
                best_setting = setting
                best_model = model
        chosen = build(best_model)
        text += validation_row(kind + ending, best_setting, chosen, names, train, validation)
        fold_lines += f'| {kind + ending} | {best_error:.2f} |\n'
        print(f'{kind + ending:22} done, fold error {best_error:.2f}, {best_setting}')
        if kind == 'lasso' and ending == '':
            best_lasso = chosen

text += '\nErrors in the training folds:\n\n| Model | MAE |\n| --- | --- |\n' + fold_lines

# which features lasso keeps (without the lab group)
weights = pd.Series(best_lasso[-1].coef_, index=MAIN)
order = weights.abs().sort_values(ascending=False).index
kept = [n for n in order if abs(weights[n]) > 0.000001]
dropped = [n for n in order if n not in kept]
text += f'\nLasso keeps {len(kept)} of {len(MAIN)} features. Weight = health points per one standard deviation of the feature.\n\n'
text += '| Feature | Weight |\n| --- | --- |\n'
for n in kept:
    text += f'| {n} | {weights[n]:+.2f} |\n'
text += '\nDropped: ' + (', '.join(dropped) if dropped else 'none') + '\n'

# add one group at a time, still inside the training cells
text += '\nAdding one group at a time (ridge, strength 1, training folds):\n\n| Features | MAE |\n| --- | --- |\n'
names = []
for group in ['voltage', 'change', 'temperature', 'age', 'lab only']:
    names = names + GROUPS[group]
    label = group if group == 'voltage' else '+ ' + group
    text += f'| {label} | {fold_error(build(Ridge(alpha=1)), names, train):.2f} |\n'

write_section('Linear models', text)
