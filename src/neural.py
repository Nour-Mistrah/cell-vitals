# src/neural.py
# Two kinds of small neural network:
#   mlp:     reads the 18 features
#   cnn:     reads the voltage and temperature curves themselves, as 100 points each
#   cnn_age: the same curves, plus the number of cycles
# 10 of the learning cells are set aside to decide when to stop training.
# Validation cells are used only for the final score.
# Use:  python src/neural.py
import os
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.model_selection import GroupKFold, GroupShuffleSplit
from common import HEADER, IN, MAIN, OUT, load, make_table, write_section
from metrics import score

DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
SEEDS = [42, 1, 2, 3, 4]
EPOCHS = 200            # at most
PATIENCE = 20           # stop after this many epochs without improvement
os.makedirs(OUT, exist_ok=True)

train, validation = load()
print('train cells:', train['cell'].nunique(), '  validation cells:', validation['cell'].nunique(), '  running on:', DEVICE)


def curves(data):
    # voltage and temperature at 100 equal steps of charge used: samples x 2 x 100
    grid = np.linspace(0.01, 0.53, 100)
    result = np.zeros((len(data), 2, 100), dtype='float32')
    position = {}
    for i in range(len(data)):
        position[(data['cell'].iloc[i], data['cycle'].iloc[i])] = i
    part = windows[windows['cell'].isin(data['cell'].unique())]
    for key, w in part.groupby(['cell', 'cycle']):
        w = w.sort_values('charge_used', kind='stable')
        i = position[key]
        result[i, 0] = np.interp(grid, w['charge_used'], w['voltage'])
        result[i, 1] = np.interp(grid, w['charge_used'], w['temperature'])
    return result


windows = pd.read_parquet(f'{IN}/windows_v1.parquet')
# for each kind of network: (first input, second input). The mlp uses only the second.
inputs = {}
for label, data in [('train', train), ('validation', validation)]:
    c = curves(data)
    f = data[MAIN].to_numpy(dtype='float32')
    age = data[['cycle']].to_numpy(dtype='float32')
    nothing = np.zeros((len(data), 1), dtype='float32')
    inputs[label] = {'mlp': (c[:, :, :1], f), 'cnn': (c, nothing), 'cnn_age': (c, age)}


class MLP(nn.Module):
    def __init__(self, size):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(len(MAIN), size), nn.ReLU(), nn.Dropout(0.1),
                                 nn.Linear(size, size), nn.ReLU(), nn.Linear(size, 1))

    def forward(self, curve, extra):
        return self.net(extra)[:, 0]


class CNN(nn.Module):
    def __init__(self, size):
        super().__init__()
        self.look = nn.Sequential(nn.Conv1d(2, size, 7, padding=3), nn.ReLU(), nn.MaxPool1d(2),
                                  nn.Conv1d(size, size, 5, padding=2), nn.ReLU(), nn.MaxPool1d(2),
                                  nn.Conv1d(size, size, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool1d(5),
                                  nn.Flatten())
        self.decide = nn.Sequential(nn.Linear(size * 5 + 1, 32), nn.ReLU(), nn.Dropout(0.1), nn.Linear(32, 1))

    def forward(self, curve, extra):
        return self.decide(torch.cat([self.look(curve), extra], dim=1))[:, 0]


def learn_and_predict(kind, size, learn, new, seed):
    # learn = positions inside train.  new = list of input pairs to predict
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    curve, extra = inputs['train'][kind]
    health = train['health'].to_numpy(dtype='float32')

    # 10 cells decide when to stop
    part = GroupShuffleSplit(n_splits=1, test_size=10, random_state=seed)
    a, b = next(part.split(learn, groups=train['cell'].iloc[learn]))
    fit, stop = learn[a], learn[b]

    # scale everything with the fitting cells only
    cm, cs = curve[fit].mean(axis=0), curve[fit].std(axis=0) + 1e-6
    em, es = extra[fit].mean(axis=0), extra[fit].std(axis=0) + 1e-6
    hm, hs = health[fit].mean(), health[fit].std()

    def ready(c, e):
        return (torch.tensor((c - cm) / cs, device=DEVICE), torch.tensor((e - em) / es, device=DEVICE))

    c_fit, e_fit = ready(curve[fit], extra[fit])
    c_stop, e_stop = ready(curve[stop], extra[stop])
    h_fit = torch.tensor((health[fit] - hm) / hs, device=DEVICE)
    h_stop = torch.tensor((health[stop] - hm) / hs, device=DEVICE)

    net = (MLP(size) if kind == 'mlp' else CNN(size)).to(DEVICE)
    optimizer = torch.optim.Adam(net.parameters(), lr=0.001, weight_decay=0.0001)
    best = 999
    wait = 0
    for epoch in range(EPOCHS):
        net.train()
        order = torch.tensor(rng.permutation(len(fit)), device=DEVICE)
        for i in range(0, len(fit), 128):
            batch = order[i:i + 128]
            optimizer.zero_grad()
            loss = (net(c_fit[batch], e_fit[batch]) - h_fit[batch]).abs().mean()
            loss.backward()
            optimizer.step()
        net.eval()
        with torch.no_grad():
            error = (net(c_stop, e_stop) - h_stop).abs().mean().item()
        if error < best:
            best = error
            best_weights = {k: v.clone() for k, v in net.state_dict().items()}
            wait = 0
        else:
            wait += 1
        if wait == PATIENCE:
            break

    net.load_state_dict(best_weights)
    net.eval()
    answers = []
    with torch.no_grad():
        for c, e in new:
            c, e = ready(c, e)
            answers.append(net(c, e).cpu().numpy() * hs + hm)
    return answers


def fold_error(kind, size):
    curve, extra = inputs['train'][kind]
    prediction = np.zeros(len(train))
    for a, b in GroupKFold(5).split(train, groups=train['cell']):
        prediction[b] = learn_and_predict(kind, size, a, [(curve[b], extra[b])], 42)[0]
    return score(make_table(train, prediction), repeats=1)['MAE']


rows = ''
tried = ''
seeds = '| Model | Average MAE | Lowest | Highest |\n| --- | --- | --- | --- |\n'
overfit = '| Model | Cells it learned from | New cells |\n| --- | --- | --- |\n'
everything = np.arange(len(train))

for kind in ['mlp', 'cnn', 'cnn_age']:
    best_error = 999
    for size in [16, 64]:
        error = fold_error(kind, size)
        tried += f'| {kind} | size {size} | {error:.2f} |\n'
        print(f'{kind}, size {size}: {error:.2f}')
        if error < best_error:
            best_error = error
            best_size = size

    errors = []
    for seed in SEEDS:
        seen, new = learn_and_predict(kind, best_size, everything,
                                      [inputs['train'][kind], inputs['validation'][kind]], seed)
        table = make_table(validation, new)
        r = score(table)
        errors.append(r['MAE'])
        if seed == 42:
            table.to_parquet(f'{OUT}/{kind}_validation.parquet', index=False)
            rows += f"| {kind} | size {best_size} | {r['MAE']:.2f} | {r['MAE low']:.2f} to {r['MAE high']:.2f} "
            rows += f"| {r['MAE 95 and above']:.2f} | {r['MAE 90 to 95']:.2f} | {r['MAE below 90']:.2f} "
            rows += f"| {r['RMSE']:.2f} | {r['R2']:.2f} |\n"
            seen_error = score(make_table(train, seen), repeats=1)['MAE']
            overfit += f"| {kind} | {seen_error:.2f} | {r['MAE']:.2f} |\n"
    seeds += f'| {kind} | {np.mean(errors):.2f} | {min(errors):.2f} | {max(errors):.2f} |\n'
    print(f'{kind} done, validation with 5 seeds: {np.mean(errors):.2f}')

text = 'Sizes chosen in 5 folds of the training cells. Scores are on the 25 validation cells.\n\n'
text += HEADER + rows
text += '\nThe same models with 5 seeds (validation):\n\n' + seeds
text += '\nOverfitting check:\n\n' + overfit
text += '\nAll sizes tried (training folds):\n\n| Model | Setting | MAE |\n| --- | --- | --- |\n' + tried
text += '\ncnn sees only the curves. cnn_age also sees the number of cycles. mlp sees all 18 features.\n'
write_section('Small neural networks', text)
