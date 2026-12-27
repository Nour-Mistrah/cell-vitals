# src/knn_tree_svm.py
# K nearest neighbours, one decision tree, and a support vector machine (SVR).
# Settings are chosen inside the 74 training cells (5 folds by cell).
# Then each model is scored once on the validation cells.
# Use:  python src/knn_tree_svm.py
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor, plot_tree
from common import GROUPS, HEADER, MAIN, fold_error, load, validation_row, write_section

GOOD_ENOUGH = 0.05      # a smaller tree is preferred if it is at most this much worse

train, validation = load()
print('train cells:', train['cell'].nunique(), '  validation cells:', validation['cell'].nunique())

rows = ''
tried = ''
chosen = {}

# 1. KNN: scaled, because it measures distances between samples
best_error = 999
for k in [5, 15, 50]:
    model = make_pipeline(StandardScaler(), KNeighborsRegressor(n_neighbors=k))
    error = fold_error(model, MAIN, train)
    tried += f'| knn | {k} neighbours | {error:.2f} |\n'
    print(f'knn, {k} neighbours: {error:.2f}')
    if error < best_error:
        best_error = error
        chosen['knn'] = (f'{k} neighbours', model)

# 2. decision tree: the smallest one that is almost as good as the best
errors = {}
for depth in [3, 4, 5, 6, 7, 8]:
    model = DecisionTreeRegressor(max_depth=depth, min_samples_leaf=20, random_state=42)
    errors[depth] = fold_error(model, MAIN, train)
    tried += f'| tree | depth {depth} | {errors[depth]:.2f} |\n'
    print(f'tree, depth {depth}: {errors[depth]:.2f}')
for depth in errors:
    if errors[depth] <= min(errors.values()) + GOOD_ENOUGH:
        break
tree = DecisionTreeRegressor(max_depth=depth, min_samples_leaf=20, random_state=42)
chosen['tree'] = (f'depth {depth}', tree)

# 3. SVR: C = how hard it tries to fit, gamma = how local it is
best_error = 999
for c in [1, 10, 100]:
    for gamma in [0.003, 0.01, 0.03]:
        model = make_pipeline(StandardScaler(), SVR(C=c, gamma=gamma, epsilon=0.2, cache_size=1000))
        error = fold_error(model, MAIN, train)
        tried += f'| svr | C {c}, gamma {gamma} | {error:.2f} |\n'
        print(f'svr, C {c}, gamma {gamma}: {error:.2f}')
        if error < best_error:
            best_error = error
            chosen['svr'] = (f'C {c}, gamma {gamma}', model)

# validation, once for each model
for name in ['knn', 'tree', 'svr']:
    setting, model = chosen[name]
    rows += validation_row(name, setting, model, MAIN, train, validation)

# draw the first 3 levels of the tree (fitted just above on all training cells)
plt.figure(figsize=(20, 9))
plot_tree(tree, feature_names=MAIN, max_depth=2, filled=True, impurity=False,
          rounded=True, precision=3, fontsize=12)
plt.title(f'Decision tree of depth {depth}, first levels. value = health in %')
plt.savefig('notes/tree.png', dpi=80, bbox_inches='tight')
plt.close()

# which features are really needed? (still inside the training cells)
sets = {'voltage': GROUPS['voltage'],
        'voltage + age': GROUPS['voltage'] + GROUPS['age'],
        'all 18': MAIN}
models = {'ridge': make_pipeline(StandardScaler(), Ridge(alpha=0.1))}
for name in chosen:
    models[name] = chosen[name][1]
needed = '| Model | voltage | voltage + age | all 18 |\n| --- | --- | --- | --- |\n'
for name in models:
    needed += f'| {name} |'
    for s in sets:
        needed += f' {fold_error(models[name], sets[s], train):.2f} |'
    needed += '\n'

text = 'Settings chosen in 5 folds of the training cells. Scores are on the 25 validation cells.\n\n'
text += HEADER + rows
text += '\nAll settings tried (training folds):\n\n| Model | Setting | MAE |\n| --- | --- | --- |\n' + tried
text += '\nWhich features are needed (training folds, MAE):\n\n' + needed
text += '\nThe first levels of the tree are drawn in notes/tree.png.\n'
write_section('KNN, decision tree and SVM', text)
