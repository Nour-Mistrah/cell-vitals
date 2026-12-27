# src/forests.py
# Random forest and LightGBM: both combine many decision trees.
# Settings are chosen inside the 74 training cells (5 folds by cell).
# Then each model is scored on the validation cells, with 5 different seeds.
# Use:  python src/forests.py
import warnings
import numpy as np
from lightgbm import LGBMRegressor, early_stopping
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from common import GROUPS, HEADER, MAIN, fold_error, load, make_table, validation_row, write_section
from metrics import score

warnings.filterwarnings('ignore')
SEEDS = [42, 1, 2, 3, 4]

train, validation = load()
print('train cells:', train['cell'].nunique(), '  validation cells:', validation['cell'].nunique())


def lightgbm(setting, trees, seed=42):
    leaves, smallest, share = setting
    return LGBMRegressor(n_estimators=trees, learning_rate=0.05, num_leaves=leaves,
                         min_child_samples=smallest, colsample_bytree=share,
                         subsample=0.8, subsample_freq=1, random_state=seed, n_jobs=-1, verbose=-1)


def count_trees(setting, names):
    # early stopping: in each fold, 20% of the learning cells say when to stop.
    # The fifth part, used for the error, takes no part in that decision.
    prediction = np.zeros(len(train))
    counts = []
    for a, b in GroupKFold(5).split(train, groups=train['cell']):
        learn = train.iloc[a]
        part = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        fit, stop = next(part.split(learn, groups=learn['cell']))
        model = lightgbm(setting, 2000)
        model.fit(learn[names].iloc[fit], learn['health'].iloc[fit],
                  eval_set=[(learn[names].iloc[stop], learn['health'].iloc[stop])],
                  callbacks=[early_stopping(50, verbose=False)])
        counts.append(model.best_iteration_)
        prediction[b] = model.predict(train[names].iloc[b])
    error = score(make_table(train, prediction), repeats=1)['MAE']
    return error, int(np.median(counts))


tried = ''
chosen = {}

# 1. random forest: default settings, then one with larger leaves, which memorises less
best_error = 999
for leaf in [1, 10]:
    model = RandomForestRegressor(n_estimators=300, min_samples_leaf=leaf, random_state=42, n_jobs=-1)
    error = fold_error(model, MAIN, train)
    tried += f'| random_forest | smallest leaf {leaf} | {error:.2f} |\n'
    print(f'random_forest, smallest leaf {leaf}: {error:.2f}')
    if error < best_error:
        best_error = error
        best_leaf = leaf

# 2. LightGBM: 12 settings, fixed before the start
best_error = 999
for leaves in [7, 15, 31]:
    for smallest in [20, 100]:
        for share in [0.5, 1.0]:
            setting = (leaves, smallest, share)
            error, trees = count_trees(setting, MAIN)
            label = f'{leaves} leaves, smallest leaf {smallest}, features {share}, {trees} trees'
            tried += f'| lightgbm | {label} | {error:.2f} |\n'
            print(f'lightgbm, {label}: {error:.2f}')
            if error < best_error:
                best_error = error
                best_setting = setting
                best_trees = trees
                best_label = label


def build(name, seed):
    if name == 'random_forest':
        return RandomForestRegressor(n_estimators=300, min_samples_leaf=best_leaf,
                                     random_state=seed, n_jobs=-1)
    return lightgbm(best_setting, best_trees, seed)


# validation, then the same with 5 seeds, and the overfitting check
labels = {'random_forest': f'smallest leaf {best_leaf}', 'lightgbm': best_label}
rows = ''
seeds = '| Model | Average MAE | Lowest | Highest |\n| --- | --- | --- | --- |\n'
overfit = '| Model | Cells it learned from | New cells |\n| --- | --- | --- |\n'
for name in labels:
    rows += validation_row(name, labels[name], build(name, 42), MAIN, train, validation)
    errors = []
    for seed in SEEDS:
        model = build(name, seed)
        model.fit(train[MAIN], train['health'])
        errors.append(score(make_table(validation, model.predict(validation[MAIN])), repeats=1)['MAE'])
        if seed == 42:
            seen = score(make_table(train, model.predict(train[MAIN])), repeats=1)['MAE']
    seeds += f'| {name} | {np.mean(errors):.2f} | {min(errors):.2f} | {max(errors):.2f} |\n'
    overfit += f'| {name} | {seen:.2f} | {errors[0]:.2f} |\n'

# which features are really needed? (still inside the training cells)
sets = [GROUPS['voltage'], GROUPS['voltage'] + GROUPS['age'], MAIN]
needed = '| Model | voltage | voltage + age | all 18 |\n| --- | --- | --- | --- |\n| random_forest |'
for names in sets:
    needed += f" {fold_error(build('random_forest', 42), names, train):.2f} |"
needed += '\n| lightgbm |'
for names in sets:
    needed += f' {count_trees(best_setting, names)[0]:.2f} |'
needed += '\n'

text = 'Settings chosen in 5 folds of the training cells. Scores are on the 25 validation cells.\n\n'
text += HEADER + rows
text += '\nThe same models with 5 seeds (validation):\n\n' + seeds
text += '\nOverfitting check:\n\n' + overfit
text += '\nAll settings tried (training folds):\n\n| Model | Setting | MAE |\n| --- | --- | --- |\n' + tried
text += '\nWhich features are needed (training folds, MAE):\n\n' + needed
write_section('Random forest and LightGBM', text)
