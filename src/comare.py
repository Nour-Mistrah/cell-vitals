# src/compare.py
# All models in one table, to choose the final one. The test cells stay closed.
# Use:  python src/compare.py
import os
import time
import warnings
import numpy as np
import pandas as pd
from lightgbm import LGBMRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import ElasticNet, Lasso, LinearRegression, Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor
from common import MAIN, OUT, load, make_table, write_section
from metrics import score

warnings.filterwarnings('ignore')
train, validation = load()

# the settings chosen in T13 to T15
models = {
    'linear': LinearRegression(),
    'ridge': Ridge(alpha=0.1),
    'lasso': Lasso(alpha=0.001, max_iter=20000),
    'elastic_net': ElasticNet(alpha=0.001, l1_ratio=0.8, max_iter=20000),
    'tree': DecisionTreeRegressor(max_depth=6, min_samples_leaf=20, random_state=42),
    'knn': KNeighborsRegressor(n_neighbors=15),
    'svr': SVR(C=10, gamma=0.01, epsilon=0.2),
    'random_forest': RandomForestRegressor(n_estimators=300, random_state=42, n_jobs=-1),
    'lightgbm': LGBMRegressor(n_estimators=600, learning_rate=0.05, num_leaves=7,
                              min_child_samples=20, subsample=0.8, subsample_freq=1,
                              random_state=42, n_jobs=-1, verbose=-1),
}

tables = {}
seconds = {}
for name in models:
    model = models[name]
    if name not in ['tree', 'random_forest', 'lightgbm']:
        model = make_pipeline(StandardScaler(), model)      # trees do not need scaling
    start = time.time()
    model.fit(train[MAIN], train['health'])
    seconds[name] = f'{time.time() - start:.1f}'
    tables[name] = make_table(validation, model.predict(validation[MAIN]))
    print(name, 'done')

# the neural networks and age only come from the saved predictions
for name in ['mlp', 'cnn_age', 'cnn', 'age_only']:
    path = f'{OUT}/{name}_validation.parquet'
    if os.path.exists(path):
        tables[name] = pd.read_parquet(path)
        seconds[name] = '-'

# average error of each cell, for each model
per_cell = {}
rows = []
for name in tables:
    t = tables[name]
    r = score(t, repeats=1)
    mistakes = ((t['prediction'] < 90) != (t['truth'] < 90)).sum()
    per_cell[name] = (t['prediction'] - t['truth']).abs().groupby(t['cell']).mean()
    rows.append([r['MAE'], name, r['MAE 95 and above'], r['MAE 90 to 95'], r['MAE below 90'], mistakes])
rows.sort()
best = rows[0][1]

# is a model really worse than the best one? compare them cell by cell
rng = np.random.default_rng(42)
text = 'Scores on the 25 validation cells. The last column compares each model with the best one, cell by cell.\n'
text += 'If its range includes 0, the difference may be only luck.\n\n'
text += '| Model | MAE | 95 and above | 90 to 95 | below 90 | Weak or OK mistakes | Training seconds | Worse than the best by |\n'
text += '| --- | --- | --- | --- | --- | --- | --- | --- |\n'
for mae, name, high, middle, low, mistakes in rows:
    gap = (per_cell[name] - per_cell[best]).to_numpy()
    means = [rng.choice(gap, size=len(gap)).mean() for i in range(5000)]
    worse = f'{gap.mean():.2f} ({np.percentile(means, 2.5):.2f} to {np.percentile(means, 97.5):.2f})'
    if name == best:
        worse = 'best'
    text += f'| {name} | {mae:.2f} | {high:.2f} | {middle:.2f} | {low:.2f} | {mistakes} | {seconds[name]} | {worse} |\n'
write_section('All models compared', text)
