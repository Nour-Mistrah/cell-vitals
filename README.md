# cell-vitals

Estimating lithium battery health from part of a single discharge.

## The problem
A lithium battery slowly holds less charge. Its owner often notices late, when it already runs out too early. Measuring its health properly means a full discharge, which home batteries rarely do.

## The idea
An older battery shows a lower voltage at the same charge used. This project tests whether a model can estimate health (capacity now / original capacity) from only the first half of one discharge.

## Status
**Main result:** on 25 lab batteries the model had never seen, the average error is 0.57 health points (95% range 0.44 to 0.72), against 2.27 for a guess from age alone. 87% of the answers are within 1 point and 98% within 2 points. It finds 96% of the weak samples (health below 90%). 

**Second result:** when health reaches 90%, a random forest predicts how many cycles are left until 80% with a typical error of 8% (24 test batteries). Continuing the recent fall as a straight line is typically wrong by 85% and usually promises too much.

**Real homes:** the lab model cannot be used there, because homes run about 80 times slower. Counting charge from full to nearly empty works in 2 of 3 homes: 1.4% average error against 7 real capacity tests. The third home never gets nearly empty, so it gives no answer.

**First machine learning on homes:** a model that learned from 4 homes estimates health in a 5th it has never seen, from half a discharge, with 2.24 points average error (age only: 2.80). Promising, but 5 homes are too few to be sure.

- [x] Data collected and converted: 124 cells, 100,501 cycles
- [x] First exploration
- [x] Cleaning
- [x] Baselines and features
- [x] Models and final test
- [x] Check on real home batteries
- [ ] App and report

**First finding:** voltage at 0.3 Ah follows health closely in all three test batches (Spearman correlation 0.78, 0.93 and 0.83).

## Data
MIT/Stanford fast-charging dataset, 124 LFP cells, CC BY 4.0. Severson et al., Nature Energy 4, 383-391 (2019).
The data is not stored in this repo. See [DATA.md](DATA.md) for links and details.

## Repo guide
| Path | Content |
| --- | --- |
| [PLAYBOOK.md](PLAYBOOK.md) | The full plan, task by task |
| [PROGRESS.md](PROGRESS.md) | What was done, and why |
| [notebooks/](notebooks) | Exploration, run in Google Colab |
| [src/](src) | Reusable scripts |
| [notes/](notes) | Notes on the paper and results |

## Tools
Python, pandas, scikit-learn, LightGBM, PyTorch, Google Colab.

## Limits
The cells were tested in a lab with very fast charging and discharging. Results may not carry over to home batteries, which is why a later phase tests that. This is not a safety tool.

## Author
Nour Mistrah
