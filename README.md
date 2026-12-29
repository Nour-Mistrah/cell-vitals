# cell-vitals

Estimating lithium battery health from part of a single discharge.

![The app: 25 test batteries, weakest first](notes/app.png)

**[Open the live app](https://cell-vitals.streamlit.app/)**


## The problem
A lithium battery slowly holds less charge. Its owner often notices late, when it already runs out too early. Measuring its health properly means a full discharge, which home batteries rarely do.

## The idea
An older battery shows a lower voltage at the same charge used. This project tests whether a model can estimate health (capacity now / original capacity) from only the first half of one discharge.

## Results

| Question | Answer |
| --- | --- |
| How close is the model on 25 lab batteries it never saw? | 0.57 health points off on average (95% range 0.44 to 0.72). A guess from age alone: 2.27 |
| Does it find the weak ones (below 90%)? | 330 of 345 weak readings, with 25 false alarms |
| How many cycles are left until 80%, asked at 90%? | Typical error 8%. Continuing the recent fall as a straight line: 85% |
| Does it work in real homes? | Not the lab model. Counting charge does: 1.4% average difference from 7 real capacity tests, in 2 of 3 homes |
| Can a model learn on homes? | An early sign: 2.24 points on homes it never saw, against 2.80 for age alone. 5 homes are too few to be sure |

The full story, with the mistakes, is in the [report](notes/report.md). All the numbers are in [notes/results.md](notes/results.md).

## Run the app
You need Python 3.9 or newer. The app shows saved results, so there is no dataset to download.

```bash
git clone https://github.com/Nour-Mistrah/cell-vitals.git
cd cell-vitals
python3 -m pip install streamlit pandas pyarrow
python3 -m streamlit run app/app.py
```

On Windows, write `python` instead of `python3`.

## Run the research again
The notebooks were made in Google Colab, with a Google Drive folder called `battery-work`. Run them in this order. Each one loads what the earlier ones saved.

| Notebooks | What they do |
| --- | --- |
| `00_setup` | Make the Drive folders and check the packages |
| `01b_convert`, `02b_clean`, `02c_samples` | Download the lab data (8.3 GB), convert it, clean it, make the samples |
| `03_split` to `06_leak_checks` | Split by battery, baselines, features, leak checks |
| `07_linear` to `12_compare` | All the models, compared on the validation batteries |
| `13_final_test`, `14_explain`, `15_cycles_left` | The final test, its reasons and mistakes, cycles left |
| `16_home` to `19_home_model` | Real home batteries |

`01_one_cell` and `02_explore` only look at the data and can be skipped. `split.csv` is already in the repo and must not be made again.

## Data
Neither dataset is stored in this repo. Links and details are in [DATA.md](DATA.md).

- **Lab:** 124 LFP cells. Severson et al., *Data-driven prediction of battery cycle life before capacity degradation*, Nature Energy 4, 383-391 (2019). Licence CC BY 4.0.
- **Homes:** 21 homes in Germany, 6 used here. Figgener et al., *Multi-year field measurements of home storage systems and their use in capacity estimation*, Nature Energy 9, 1438-1447 (2024), [data on Zenodo](https://zenodo.org/records/12091223). Licence CC BY 4.0.

The small files in `app/` are results calculated from these two datasets.

## Repo guide

| Path | Content |
| --- | --- |
| [app/](app) | The Streamlit app and its saved results |
| [notes/report.md](notes/report.md) | The report |
| [notes/](notes) | All results, errors, homes, and notes on the paper |
| [notebooks/](notebooks) | The work step by step, run in Google Colab |
| [src/](src) | The scripts |
| [PLAYBOOK.md](PLAYBOOK.md) | The full plan, task by task |
| [PROGRESS.md](PROGRESS.md) | What was done, and why |

## Limits
- **Not a safety tool.** It cannot warn about a sudden failure, swelling or a short circuit.
- It looks at the whole battery. It does not find one weak cell.
- The lab batteries are small, of one type, and used very fast. The lab model cannot be used on home batteries.
- The model never saw a battery below 80% health, and no test battery died very early.
- Counting charge needs a battery that sometimes goes from full to nearly empty, and readings without long gaps.

## Tools
Python, pandas, scikit-learn, LightGBM, PyTorch, Streamlit, Google Colab.

## Author
Nour Mistrah
