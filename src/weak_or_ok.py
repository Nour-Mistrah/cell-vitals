# src/weak_or_ok.py
# The simple answer a seller asks for: is this battery weak (health below 90%) or OK?
#   age_only:            straight line from the number of cycles, then the 90% limit
#   naive_bayes:         learns weak / OK directly
#   logistic_regression: learns weak / OK directly
#   lightgbm:            guesses the health in %, then the 90% limit
# Use:  python src/weak_or_ok.py
import os
import warnings
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lightgbm import LGBMRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.naive_bayes import GaussianNB
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import MAIN, OUT, load, write_section

warnings.filterwarnings('ignore')
LIMIT = 90
os.makedirs(OUT, exist_ok=True)

train, validation = load()
weak_train = (train['health'] < LIMIT).to_numpy()
weak = (validation['health'] < LIMIT).to_numpy()
print('train cells:', train['cell'].nunique(), '  validation cells:', validation['cell'].nunique())
print('weak samples in validation:', weak.sum(), 'of', len(weak))

# logistic regression: choose its strength inside the training cells
best_wrong = 999999
for c in [0.01, 0.1, 1, 10]:
    model = make_pipeline(StandardScaler(), LogisticRegression(C=c, max_iter=5000))
    wrong = 0
    for a, b in GroupKFold(5).split(train, groups=train['cell']):
        model.fit(train[MAIN].iloc[a], weak_train[a])
        wrong += (model.predict(train[MAIN].iloc[b]) != weak_train[b]).sum()
    print(f'logistic regression, C {c}: {wrong} wrong in the training folds')
    if wrong < best_wrong:
        best_wrong = wrong
        best_c = c

answers = {}

model = LinearRegression().fit(train[['cycle']], train['health'])
answers['age_only'] = model.predict(validation[['cycle']]) < LIMIT

model = make_pipeline(StandardScaler(), GaussianNB()).fit(train[MAIN], weak_train)
answers['naive_bayes'] = model.predict(validation[MAIN])

model = make_pipeline(StandardScaler(), LogisticRegression(C=best_c, max_iter=5000)).fit(train[MAIN], weak_train)
answers['logistic_regression'] = model.predict(validation[MAIN])

# the setting chosen in T15
model = LGBMRegressor(n_estimators=600, learning_rate=0.05, num_leaves=7, min_child_samples=20,
                      colsample_bytree=1.0, subsample=0.8, subsample_freq=1,
                      random_state=42, n_jobs=-1, verbose=-1).fit(train[MAIN], train['health'])
answers['lightgbm'] = model.predict(validation[MAIN]) < LIMIT

# count the four cases for each model
near = (validation['health'] - LIMIT).abs().to_numpy() <= 1
text = f'Weak = health below {LIMIT}%. Validation: {weak.sum()} weak samples of {len(weak)}, from 25 cells.\n\n'
text += '| Model | Weak found | Weak missed | False alarms | OK said OK | Share of weak found | Share of alarms that are right |\n'
text += '| --- | --- | --- | --- | --- | --- | --- |\n'
border = '| Model | Mistakes | Within 1 point of the limit |\n| --- | --- | --- |\n'
fig, axes = plt.subplots(1, len(answers), figsize=(4 * len(answers), 4.2))
i = 0
for name in answers:
    said = np.asarray(answers[name]).astype(bool)
    found = (said & weak).sum()
    missed = (~said & weak).sum()
    alarms = (said & ~weak).sum()
    fine = (~said & ~weak).sum()
    right = f'{found / (found + alarms):.0%}' if found + alarms > 0 else 'no alarms'
    text += f'| {name} | {found} | {missed} | {alarms} | {fine} | {found / weak.sum():.0%} | {right} |\n'
    mistakes = said != weak
    border += f'| {name} | {mistakes.sum()} | {(mistakes & near).sum()} |\n'

    table = validation[['cell', 'cycle', 'health']].copy()
    table['said_weak'] = said
    table.to_parquet(f'{OUT}/{name}_weak_validation.parquet', index=False)

    # picture of the four counts
    counts = np.array([[found, missed], [alarms, fine]])
    share = counts / counts.sum(axis=1, keepdims=True)
    axes[i].imshow(share, cmap='Blues', vmin=0, vmax=1)
    for row in range(2):
        for column in range(2):
            color = 'white' if share[row, column] > 0.5 else 'black'
            axes[i].text(column, row, f'{counts[row, column]}\n{share[row, column]:.0%}',
                         ha='center', va='center', color=color, fontsize=13)
    axes[i].set_xticks([0, 1], ['said weak', 'said OK'])
    axes[i].set_yticks([0, 1], ['really weak', 'really OK'] if i == 0 else ['', ''])
    axes[i].set_title(name.replace('_', ' '))
    i += 1
plt.tight_layout()
plt.savefig('notes/weak_or_ok.png', dpi=80, bbox_inches='tight')
plt.close()

text += f'\nLogistic regression strength C {best_c}, chosen in the training folds.\n'
text += '\nHow many mistakes are border cases (true health 89 to 91%):\n\n' + border
text += '\nThe tables are drawn in notes/weak_or_ok.png.\n'
write_section('Weak or OK', text)
