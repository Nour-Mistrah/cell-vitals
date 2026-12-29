# Battery health AI: project playbook

Dec 26, 2026 · Nour Mistrah

Version 0.4, a draft for lithium batteries. Tasks and dates will change; log each change in section 10.

## 1. One-page overview

Build and prove a model that reads part of one discharge and says how healthy a lithium battery is. All the work runs on public data; the seller comes in only after it is proven.

- **Problem.** A lithium battery slowly holds less charge. The owner notices late, and the seller hears about it as a complaint.
- **Main question.** From the voltage, current and temperature of a partial discharge, what percentage of the original capacity is left?
- **Second question.** How many cycles remain until it falls to 80%?
- **Reality check.** Does a health estimate also work on real home batteries, not only in the lab?
- **Final product.** A GitHub repo, a short report, and a small Streamlit app running on public data.
- **Rule.** Report only results that were actually computed, including the bad ones.

**Why “partial discharge”?** If you see a battery go from full to empty, you can simply count the charge; no AI is needed. Home batteries rarely go from full to empty, so the useful skill is estimating health from a part.

## 2. The datasets

Learn on the MIT/Stanford cells, then test the idea on the Aachen homes.

|  | MIT/Stanford (main) | [RWTH Aachen homes](https://zenodo.org/records/12091223) (reality check) |
| --- | --- | --- |
| What | 124 small LFP cells tested in a lab | 21 home solar systems in Germany, 8 of them LFP |
| Size of one battery | 1.1 Ah cell | A full home system |
| Life | 150 to 2,300 cycles, until 80% capacity | Up to 8 years of use |
| The true answer | Capacity at every cycle | 60 capacity tests done on site |
| Readings | Voltage, current, temperature, resistance | Voltage, current, power, temperature, every second |
| Download | 8.3 GB raw; 571 MB after conversion | About 1 GB per system |
| Get it | [data.matr.io/1](https://data.matr.io/1/), loading code on [GitHub](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation) | Zenodo |
| Licence | CC BY 4.0 | CC BY 4.0 |

**Three limits to remember**

- **Lab is not home.** The cells were charged in 9 to 13 minutes to 80%, discharged in about 15 minutes, and kept at 30 °C. A home battery works over hours, in changing temperature. A model trained in the lab can’t be used directly on the seller’s batteries.
- **Real LFP homes are hard.** LFP voltage stays almost flat until the battery is nearly empty. [One open tool](https://socket.dev/pypi/package/besslib) gave no estimate for 5 of 10 home LFP tests, and on the other 5 read about 4.6 points too high (median).
- **124 cells is small.** There are thousands of cycles, but only 124 independent batteries.

## 3. Timeline and gates

The draft is 23 weeks at about 8 hours a week, 184 hours in total. The hours are an estimate; in an exam week, move the dates and keep the order.

| Phase | Dates |
| --- | --- |
| 0 Set up and read | Dec 28 to Jan 3 |
| 1 Get to know the data | Jan 4 to Jan 24 |
| 2 Rules and baselines | Jan 25 to Feb 7 |
| 3 Features | Feb 8 to Feb 21 |
| 4 Models | Feb 22 to Mar 21 |
| 5 Final test | Mar 22 to Apr 4 |
| 6 Real homes | Apr 5 to Apr 25 |
| 7 App and report | Apr 26 to May 16 |
| 8 The seller | May 17 to Jun 6 |

Each phase ends with a gate. If a gate fails, use the fallback instead of pushing on.

| Phase | What you will have at the end | Gate to pass | If it fails |
| --- | --- | --- | --- |
| 0 Set up | Repo, first file, paper notes | You can explain the question in 5 sentences | Reread the paper’s introduction and results |
| 1 Data | All cells as tidy tables, a notebook of findings | You can plot any cell’s health over its life | Work with one batch of about 40 cells |
| 2 Rules | Fixed 60/20/20 split, metrics, first scores | Both baselines run with one command | Drop the second question for now |
| 3 Features | One table, one row per cycle | Table passes the leak checks in T12 | Remove any suspicious column |
| 4 Models | All models in one fair table, one chosen | Chosen model’s error is at least 30% below the age-only baseline on validation | Use a longer window, 0.8 Ah instead of 0.55 |
| 5 Test | One honest final number, with reasons | Test score is computed once and written down | Report it as it is and explain why |
| 6 Real homes | Health estimates for Aachen LFP systems | Estimates compared with their capacity tests | Report what blocks it; this is a finding too |
| 7 Product | App, report, public repo | A friend can run the app from the README | Cut the app to one page |
| 8 Seller | His data examined | He agrees to share data | The project is already complete without him |

## 4. Big picture: from raw readings to a health number

1. **Raw file:** one cell, all its cycles.
2. **Tidy:** one table per cell: cycle, time, voltage, current, temperature.
3. **Target:** health = measured discharge capacity ÷ 1.1 Ah. This is the answer to learn.
4. **Window:** keep only the first half of each discharge, up to 0.55 Ah. The model never sees the rest.
5. **Features:** turn that window into about 15 numbers, such as voltage at fixed points and temperature rise.
6. **Split by cell:** 60% train, 20% validation, 20% test.
7. **Models:** from the naive baseline up to a small neural network.
8. **Choose** on validation, then **test once**.
9. **Reality check** on Aachen homes, then the app and report.

Compared with ReStock AI: there you split by date. Here you split by battery, because cycles of the same battery look alike.

## 5. Evaluation rules

Fix these in Phase 2 and don’t change them after seeing results.

### Train, validation, test: 60 / 20 / 20

| Part | Cells | Used for |
| --- | --- | --- |
| Train, 60% | 74 | Learning. 5-fold cross-validation happens inside this part, to pick each model’s settings |
| Validation, 20% | 25 | Comparing the finished models and choosing one |
| Test, 20% | 25 | Opened once, at the very end |

- All cycles of a cell stay in the same part.
- Balance the parts: each gets a similar mix of short-life and long-life cells and of the three test batches.
- The folds are also made by cell (`GroupKFold`).
- After choosing, retrain on train + validation (99 cells), then test.
- With 25 cells, one strange cell can move the score. Always give a confidence interval made by resampling cells.

### Metrics

- **Main: MAE,** the average error in health points. “MAE 1.5” means 1.5 points off on average.
- **Per cell first:** average inside each cell, then across cells, so long-life cells don’t dominate.
- **By health band:** report 95% and above, 90 to 95%, and below 90% separately. Most cycles are healthy, so a model that always says 97% can look good and be useless.
- **Also:** RMSE and R².

### Columns that would leak the answer

Never use as features: discharge or charge capacity of the cycle, the full discharge curve, `dQ/dV` or `Qdlin` over the full voltage range, total cycle life, cell ID, batch, or charging policy.

## 6. Models

Two words that are easy to mix up:

- **K-fold** is not a model. It is a way to validate one: train on 4 parts, check on the fifth, rotate. **KNN** (k nearest neighbours) is a model.
- **Naive baseline** is the simplest guess, the score to beat. **Naive Bayes** is a real model, but it predicts classes, not numbers, so it goes in the weak/OK task.

| Step | Model | Why try it |
| --- | --- | --- |
| 0 | Naive: always the average health | The floor. Any model must beat it |
| 0 | Age only: health from cycle number | What anyone can guess without readings |
| 1 | Linear regression, ridge, lasso, elastic net | Simple and explainable. The dataset’s authors used elastic net |
| 2 | KNN | “Which past cycles looked like this one?” |
| 2 | Decision tree | Easy to draw and explain |
| 2 | SVM (SVR) | Often good with little data |
| 3 | Random forest | Strong with little tuning |
| 3 | LightGBM | Main candidate, as in ReStock |
| 4 | Small MLP, then a 1D CNN on the voltage curve | The deep learning part |
| 5 | Naive Bayes, logistic regression | Second task: weak (below 90%) or OK |

XGBoost is left out because it is close to LightGBM and you already compared the two. More models also means more chances for one to win by luck, so the list stops here.

## 7. Task cards

Work in order. Open a card’s GitHub Issue when you start it.

### Phase 0: Set up and read (Dec 28 to Jan 3, 8 h)

#### T1: Repo and skeleton (2 h)

- **Goal:** a clean home for the project.
- **Why:** the repo is also what you will show the seller and employers.

1. Create the GitHub repo `cell-vitals` with the folders in section 9.
2. Copy this playbook in as `PLAYBOOK.md`; add `README.md`, `DATA.md` and `PROGRESS.md`.
3. Add `data/` to `.gitignore`.
4. Check your free Google Drive space, then create `battery-work` with the folders `raw`, `interim`, `processed` and `outputs`.
5. Make a Colab notebook that mounts Drive and clones the repo. Save it to GitHub as `notebooks/00_setup.ipynb`.
6. Write `requirements.txt` with numpy, pandas, pyarrow, scipy, h5py, matplotlib, scikit-learn and lightgbm.
7. Open an Issue for the first task.

- [x] **Done when:** the repo is on GitHub, the first Issue exists, and the setup notebook runs from top to bottom in a new Colab session.

**If stuck:** if an import fails in Colab, run `!pip install` for that package. No virtual environment is needed.

#### T2: Read the paper (4 h)

- **Goal:** understand how the MIT/Stanford data was made.

1. Read the introduction, methods and results of [Severson et al., 2019](https://escholarship.org/content/qt9532z8t0/qt9532z8t0.pdf).
2. Write `notes/paper.md`: the cells, how they were charged and discharged, how capacity and resistance were measured, the results.
3. Write one paragraph on how your question differs. They predict total life from the first 100 cycles; you estimate health now.

- [x] **Done when:** you can explain cycle, capacity and the 80% limit without looking.

#### T3: Get one batch and check the licence (2 h)

1. Open data.matr.io/1 and write the file names, sizes, links and licence in `DATA.md`.
2. Download one batch straight into Colab with `!wget`, saved under `/content`, not on your laptop.
3. Copy it to `battery-work/raw` only if Drive has room. Otherwise the link in `DATA.md` is enough.
4. Open the loading notebooks on GitHub and list which cells the authors excluded.

- [x] **Done when:** one batch opens in Colab and the licence is written down.

**Watch out:** the authors’ modelling code needs an academic licence. Use their loading code as a guide and write your own models.

### Phase 1: Get to know the data (Jan 4 to Jan 24, 24 h)

#### T4: Open one cell (5 h)

- **Goal:** turn one cell into a table you trust.

1. Load one cell and find its two parts: the per-cycle summary, and the readings inside each cycle.
2. Plot health against cycle number for the whole life.
3. Plot discharge voltage against charge used for cycle 10, the middle cycle and the last cycle, on one chart.
4. Mark charge, rest and discharge on one cycle.

- [x] **Done when:** notebook 01 has the plots and a sentence explaining each.

**If stuck:** these MATLAB files store references instead of values. Follow the authors’ `BuildPkl` notebook line by line for one cell.

#### T5: Convert all cells (8 h)

- **Goal:** small, fast files for all 124 cells.

1. Write `src/convert.py`: loop over cells, one at a time.
2. Save two Parquet files per cell: cycle summary, and discharge readings.
3. Join the cells whose test continued in the second batch, as the authors’ notebook shows.
4. Log per cell: number of cycles, first and last capacity, missing values.
5. After each batch, zip its Parquet files and copy the zip to `battery-work/interim`. Then start the next batch.

- [x] **Done when:** the log lists 124 cells, or explains each missing one.

**If stuck:** if memory runs out, delete each cell’s data before loading the next. If the session ends, continue from the last batch saved in Drive.

#### T6: Explore (7 h)

- **Goal:** see what changes as a cell ages.

1. Draw all 124 health curves on one chart.
2. Draw a histogram of cycle life.
3. Count cycles in each health band: 95% and above, 90 to 95%, below 90%.
4. Compare discharge voltage at a fixed point, for example 0.3 Ah, with health.
5. Do the same for temperature rise and resistance.
6. Optional: group the health curves with K-means and describe each group.

- [x] **Done when:** notebook 02 ends with 5 findings and a list of feature ideas.

#### T7: Cleaning (4 h)

1. Write `src/clean.py`: remove broken cycles, such as sudden capacity jumps, impossible capacity or zero resistance.
2. Stop every cell when it reaches 80% health. Batch 2 was tested to 75%, the others only to 80%.
3. Check the jump around cycle 250 in batch 2.
4. Don’t trust temperature blindly: mark impossible values, because the sensor sometimes lost contact.
5. Drop the first cycle of each cell if it looks different.
6. Print the counts before and after, and write the reason for each rule.

- [x] **Done when:** the share of removed cycles is reported per cell.

**If stuck:** if a cell loses more than 5% of its cycles, plot the removed ones before accepting the rule.

### Phase 2: Rules and baselines (Jan 25 to Feb 7, 16 h)

#### T8: Target and window (5 h)

- **Goal:** define exactly what the model sees and what it must predict.

1. Health = discharge capacity ÷ 1.1 Ah, in percent.
2. Window = the discharge readings from full until 0.55 Ah has been used.
3. Keep every 10th cycle. Neighbouring cycles are almost copies of each other.
4. Save `samples.parquet`: cell, cycle, health, and where the window starts and ends.

- [x] **Done when:** the table has no missing health values and no window goes past 0.55 Ah.

#### T9: Split 60/20/20 and metrics (5 h)

- **Goal:** fix the exam before studying for it.

1. Write `src/split.py`: 74 train, 25 validation and 25 test cells, balanced by batch and by short or long life, with a fixed seed.
2. Save the cell IDs to `split.csv` and commit it.
3. Write `src/metrics.py`: MAE per cell, MAE by band, RMSE, R², and a confidence interval by resampling cells.
4. Test the metrics on a tiny example you can check by hand.

- [x] **Done when:** no cell appears in two parts, and the hand check matches.

#### T10: Baselines (6 h)

- **Goal:** the first real numbers, the ones every model must beat.

1. Naive: always predict the average health of the training cells.
2. Age only: linear regression on cycle number.
3. Score both on validation, overall and by band.
4. Save predictions in one format: cell, cycle, prediction, truth.

- [x] **Done when:** one command prints both scores into `notes/results.md`.

**Expect:** the naive score to look fine overall and bad below 90%. That is why the bands exist.

### Phase 3: Features (Feb 8 to Feb 21, 16 h)

#### T11: Build features (10 h)

- **Goal:** describe each window with about 15 numbers. This is the physics part, and your background helps.
- **Why:** an older cell has more resistance, so its voltage sits lower and it heats more.

1. Voltage at 0.1, 0.2, 0.3, 0.4 and 0.5 Ah.
2. Average voltage and slope of the window.
3. Temperature at the start, at the end, and the rise.
4. Difference from the same cell’s own cycle 10.
5. Keep measured resistance in a separate group called “lab only”. A home inverter doesn’t measure it this way.
6. Check 3 cycles by hand against their plots.

- [x] **Done when:** `features_v1.parquet` has one row per sample and no unexplained missing values.

#### T12: Leak checks (6 h)

1. Train on each feature alone. If one is almost perfect, find out why before using it.
2. Shuffle the health values and train. The error must return to about the naive level.
3. Delete all readings after 0.55 Ah and rebuild 5 cells. The features must not change.
4. Check that no forbidden column from section 5 is in the table.

- [x] **Done when:** all four checks pass and are written in `notes/results.md`.

### Phase 4: Models (Feb 22 to Mar 21, 32 h)

For every model: choose its settings with 5-fold cross-validation by cell inside the 74 training cells, then score it on validation once.

#### T13: Linear family (5 h)

1. Linear regression, ridge, lasso and elastic net.
2. Scale the features inside the pipeline, not before the split.
3. List which features lasso keeps.

- [x] **Done when:** four scores are recorded, with and without the “lab only” group.

#### T14: KNN, decision tree and SVM (6 h)

1. KNN: try 5, 15 and 50 neighbours, on scaled features.
2. Decision tree: depth 3 to 8. Draw the smallest good one.
3. SVR: a small grid of C and gamma.

- [x] **Done when:** three scores are recorded and the tree is drawn.

**If stuck:** if SVR is slow, train it on every 30th cycle.

#### T15: Random forest and LightGBM (8 h)

1. Random forest first, with default settings.
2. LightGBM: at most 30 settings, chosen before you start.
3. Take the number of trees from early stopping inside the folds, never from the validation cells.
4. Repeat the best setting with 5 seeds.

- [x] **Done when:** scores and their spread over seeds are recorded.

#### T16: Small neural networks (7 h, first to cut)

1. MLP on the feature table.
2. 1D CNN on the voltage and temperature window, put on 100 points.
3. For early stopping, set aside 10 of the 74 training cells.
4. Colab, 5 hours of training at most.

- [x] **Done when:** one honest score each is recorded, even if they lose.

#### T17: Weak or OK (4 h)

- **Goal:** the yes/no version, which is what a seller asks first.

1. Label: weak = health below 90%.
2. Train Naive Bayes and logistic regression.
3. Also turn your best number model into yes/no by applying the 90% limit.
4. Compare weak cycles found and false alarms.

- [x] **Done when:** the three confusion matrices are side by side.

#### T18: Compare and choose (2 h)

1. Put all models in one table: MAE overall, by band, and training time.
2. Choose the lowest validation MAE. If two are within 0.2 points, choose the simpler one.
3. Commit the choice and the reason before touching the test cells.

- [x] **Done when:** the choice is on GitHub, dated before T19.

### Phase 5: Final test (Mar 22 to Apr 4, 16 h)

#### T19: Open the test set (3 h)

1. Retrain the chosen model on train + validation, 99 cells.
2. Score the 25 test cells once, together with both baselines.
3. Write the score and confidence interval, whatever they are.

- [x] **Done when:** the final number is in `notes/results.md` and nothing is retuned after it.

#### T20: Reasons and mistakes (6 h)

1. Use SHAP to list the top 5 features. Do they make physical sense?
2. Plot the 5 test cells with the largest errors.
3. Try shorter windows, 0.2 and 0.4 Ah, with cross-validation on the 99 cells. How little can the model see and still work?

- [x] **Done when:** `notes/errors.md` explains 5 cells in plain words.

#### T21: Cycles left until 80% (7 h)

- **Goal:** the second question, “when should I replace it?”

1. For each cell, take a moment at about 95%, then 90% health.
2. Features: health now, how fast it fell over the last 50 cycles, voltage change over the same cycles.
3. Baseline: continue the recent fall as a straight line to 80%.
4. Compare with elastic net and random forest, on the same split.

- [x] **Done when:** the error in cycles is reported beside the straight-line baseline.

**If stuck:** the fall usually speeds up near the end, so the straight line guesses too late. That finding is worth reporting. The original authors reached 9.1% test error on total life, a different and well-tuned task.

### Phase 6: Real homes (Apr 5 to Apr 25, 24 h)

#### T22: Open one Aachen LFP system (8 h)

1. Download `Metadata_and_Code.zip` into Colab and find which 8 systems are LFP and where the capacity tests are.
2. Download one LFP system into `/content`, about 1 GB.
3. Reduce it from every second to every minute and save only the reduced file to Drive.
4. Plot one day and one year. Compare one home discharge with one lab discharge: duration, voltage range, temperature.

- [x] **Done when:** you have a table of lab against home differences.

#### T23: Estimate capacity by counting charge (10 h)

- **Why:** the lab model was trained on fast discharges of tiny cells, so it can’t simply be applied here. Counting charge is the honest starting point.

1. Find periods that go from full to nearly empty.
2. Add up current × time in each one.
3. Take the median per 3 months and draw it over the years.
4. Repeat for the other LFP systems if one works.

- [x] **Done when:** at least one system has a capacity curve over time.

**If stuck:** if the battery never reaches empty, write down how often that happens. It decides what the seller’s data must contain.

#### T24: Compare with the real tests (6 h)

1. Put your estimates beside the on-site capacity tests.
2. Report the error in points, and how many tests had no estimate at all.
3. Write one page: which lab lessons carry over to homes, and which don’t.

- [x] **Done when:** `notes/homes.md` answers “would this work on the seller’s batteries, and what is missing?”

### Phase 7: App and report (Apr 26 to May 16, 24 h)

#### T25: Streamlit app (12 h)

1. Page 1: battery list sorted by health, with a check-first group.
2. Page 2: one battery: health, likely range, trend, estimated cycles left.
3. Page 3: the real-home result, with its limits.
4. Use saved predictions for the test cells only; the app trains nothing.
5. Show on every page that this is research data and not a safety check.

**Where to run it:** the app is easier on your laptop than in Colab. It needs only the small saved predictions, not the dataset.

- [ ] **Done when:** the app runs with one command and a friend understands page 1 without help.

#### T26: README and report (8 h)

1. README: problem, result, one picture, how to run, limits.
2. Report, 4 to 6 pages: data, method, model table, results, mistakes, real homes, next steps.
3. Cite both datasets and papers and state their licences.
4. Test the instructions in a fresh folder.

- [x] **Done when:** the repo runs from the README alone.

#### T27: Update the seller demo (4 h)

1. Replace the simulated numbers in the demo page with your real test results.
2. Remove the lead-acid batteries; he sells lithium only.
3. Say clearly which results come from the lab and which from real homes.

- [x] **Done when:** every number on the page can be traced to `notes/results.md`.

### Phase 8: The seller (May 17 to Jun 6, 24 h)

Start only after Gate 7.

#### T28: Check your own inverter first (4 h)

1. Look for a history export in SmartESS, in the app and on its website.
2. Save 7 days of your home battery’s voltage and current.
3. Check whether the battery shows its own health or cycle count, and how often it gets close to empty.
4. Agree on the limits with the seller: at what health should we warn, and at what health should a battery be replaced? Our lab model uses 90% and 80%.
- Ask for readings from weak or returned batteries. The model never saw a battery below 80%, so a lower limit needs new data.

- [x] **Done when:** you know exactly what to ask him for and in what form.

#### T29: Show him and ask (4 h)

1. Show the app and the real-home result, including what didn’t work.
2. Ask which lithium brands he sells, how he learns about problems, and what would save him time.
3. Ask for all the data he can share, using the table on the seller page: voltage and current first, then battery details, old readings, voltage of each cell, temperature, measured capacity, repairs and failures.
4. Agree the terms: codes instead of names, his customers’ permission, and he can stop at any time.

- [ ] **Done when:** he says yes or no, and you have written down his answers.

#### T30: First look at his data (16 h)

1. Run his files through your conversion and cleaning.
2. Apply the charge-counting method from T23. Check it against a measured capacity before giving any health number.
3. Decide what is possible: counting only, or training on his data later.
4. Write version 1.0 of this playbook for his data.

- [ ] **Done when:** a one-page note says what is possible with his data and what is missing.

## 8. Weekly routine and progress

Progress is counted in finished cards, 30 in total, not in hours.

- **Start of the week (15 min):** choose 1 or 2 cards and move them to In progress.
- **During the week:** 3 or 4 sessions of about 2 hours. End each one with a commit and one line on what comes next.
- **End of the week (20 min):** add an entry to `PROGRESS.md`, tick finished cards, adjust dates.
- **End of a phase:** check the gate in section 3 and write pass or fail.
- **Stuck for more than 1 hour:** write the problem in the Issue, then ask for help or take the “If stuck” route.
- **More than 2 weeks late:** cut T16 first, then T21, then reduce T25 to one page. Never cut T8, T9 or T12.

Template for `PROGRESS.md`, newest entry on top:

```markdown
## 2027-01-10: T4 Open one cell
Done:
Decisions and why:
What did not work:
Numbers (only if computed):
Next:
```

## 9. Repo structure and Git rules

```text
GitHub: cell-vitals/
  README.md  PLAYBOOK.md  PROGRESS.md  DATA.md  requirements.txt
  notebooks/     00_setup, 01_one_cell, 02_explore, 03_features_check ...
  src/           config, convert, clean, samples, split, metrics,
                 baseline, features, train, evaluate, homes
  notes/         paper, results, errors, homes
  app/           streamlit_app.py
  tests/         metrics, window and split checks

Google Drive: battery-work/
  raw/           original files, only if there is room
  interim/       converted and cleaned data
  processed/     samples and features
  outputs/       predictions, scores, saved models

Colab: /content
  working copies only, lost when the session ends
```

- Work directly on `main`, with small commits and clear messages. “Fix voltage units in clean.py” is useful later; “update” is not.
- Open one Issue when a task starts. Put `closes #N` in its last commit to close it.
- Use a branch only for a risky change to code that already works, such as rewriting the features script.
- Add a short entry to `PROGRESS.md` after every task.
- On the laptop: pull before you start, push when you finish.
- Reusable code goes in `src/`; notebooks are for exploring.
- Never commit data, models or keys. Version file names: `features_v1.parquet`.

**Start of every Colab session**

```python
from google.colab import drive
drive.mount('/content/drive')
WORK = '/content/drive/MyDrive/battery-work'

!git clone https://github.com/YOUR_NAME/cell-vitals.git
%cd cell-vitals
```

- Copy data from Drive to `/content` before reading it; Drive is slow with many small files.
- Save to Drive after each batch or model, and push code to GitHub before closing.
- Turn on the GPU for T16 only.

## 10. What may change

| Risk | Sign | Plan |
| --- | --- | --- |
| Files too big for Drive or Colab | Drive is full, or the session runs out of memory | Keep only Parquet files, or use one batch |
| Score looks too good | MAE below 0.3 points | Assume a leak and repeat T12 |
| No model beats age only | Gap under 30% on validation | Use a longer window, and check the bands |
| Lab lessons fail at home | Home voltage curves look nothing alike | Report it, and rely on counting charge |
| Exams | No commit for 2 weeks | Move the dates, keep the order |

**Version history**

- 0.4 (Dec 27, 2026): T1 to T6 done. Work on `main` without pull requests. Licence confirmed. T7 now cuts all cells at 80%.
- 0.3 (Dec 26, 2026): repo named `cell-vitals`; work moved to Google Colab and Drive.
- 0.2 (Dec 26, 2026): changed to lithium because the seller sells only lithium. New main dataset, 60/20/20 split, more models, real-home phase, end date moved from May 16 to June 6.
- 0.1 (Dec 26, 2026): first draft, on lead-acid data.

## 11. Words you need

- **LFP:** lithium iron phosphate, a common lithium type in home storage.
- **Capacity:** how much charge a battery can hold, in Ah. It shrinks with age.
- **Health:** capacity now ÷ original capacity.
- **Cycle:** one full charge and discharge.
- **Internal resistance:** how much the voltage drops when current flows. It usually grows with age.
- **Window:** the part of the discharge the model may see.
- **Leak:** the answer hidden inside a feature.
- **MAE:** average size of the error.

## 12. Sources

- [Severson et al., 2019](https://escholarship.org/content/qt9532z8t0/qt9532z8t0.pdf): the MIT/Stanford cells, with [data](https://data.matr.io/1/) and [loading code](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation)
- [RWTH Aachen dataset](https://zenodo.org/records/12091223) and its [study](https://ideas.repec.org/a/nat/natene/v9y2024i11d10.1038_s41560-024-01620-9.html)
- [besslib](https://socket.dev/pypi/package/besslib): open tool tested on the Aachen homes
- [Catalogue of public battery field data](https://arxiv.org/pdf/2610.05811), if you need another dataset
- [ReStock AI playbook](https://github.com/raghad612/sic-project-restockai): the model for this document’s structure
