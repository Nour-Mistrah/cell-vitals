# Data log

## MIT/Stanford cells (Severson et al., 2019)
- **Page:** https://data.matr.io/1/projects/5c48dd2bc625d700019f3204
- **Licence:** CC BY 4.0. Commercial use is allowed with credit. Cite: Severson et al., Nature Energy 4, 383-391 (2019).
- **Warning from the authors:** temperature is not fully reliable, because the sensor sometimes lost contact.
- **Raw files** are not kept. They are downloaded into Colab when needed.

| Batch | File date | Cells in file | Size | Link id |
| --- | --- | --- | --- | --- |
| 1 | 2017-05-12 | 46 | 3.03 GB | 5c86c0b5fa2ede00015ddf66 |
| 2 | 2017-06-30 | 48 | 2.01 GB | 5c86bf13fa2ede00015ddd82 |
| 3 | 2018-04-12 | 46 | 3.24 GB | 5c86bd64fa2ede00015ddbb2 |

Link: https://data.matr.io/1/api/v1/file/LINK_ID/download

## Cells the authors excluded or joined
- Batch 1, did not reach 80%: b1c8, b1c10, b1c12, b1c13, b1c22
- Batch 3, noisy: b3c2, b3c23, b3c32, b3c37, b3c42, b3c43
- Same cell continued in batch 2, to be joined: b1c0+b2c7, b1c1+b2c8, b1c2+b2c9, b1c3+b2c15, b1c4+b2c16
- Left: 41 + 43 + 40 = 124 cells

## Converted data (Google Drive: battery-work/interim)
| File | Size | Content | Made by |
| --- | --- | --- | --- |
| cells.zip | 571 MB | 124 cells, 2 Parquet files each: _summary (one row per cycle) and _discharge (readings while discharging) | src/convert.py |

Units: time in minutes, current in C-rate (1C = 1.1 A), charge_used and capacity in Ah.
Total: 100,501 cycles. Shortest record b2c1 (170 cycles), longest record b1c2 (2,236 cycles).
Note: batch 2 was tested down to 75% health, batches 1 and 3 only to 80%.

## Clean data (Google Drive: battery-work/interim)
cells_clean_v1.zip, made by src/clean.py: 124 cells, 99,072 cycles.

| Rule | Cycles removed | Why |
| --- | --- | --- |
| First cycle of each cell | 124 | Often a preparation cycle |
| Health below 50% or above 110% | 4 | Impossible |
| More than 1 point outside its neighbours | 79 | Test glitches, 57 of them in b1c0 |
| After reaching 80% health | 1,222 | Batch 2 was tested further than the others |

18 cycles have no resistance value; they are kept. Temperature is not verified.


## Samples (Google Drive: battery-work/processed)
Made by src/samples.py from cells_clean_v1.zip.

| File | Size | Content |
| --- | --- | --- |
| samples_v1.parquet | 337 KB | 9,846 rows, one per sample: cell, batch, cycle, health, resistance, window start and end, number of readings |
| windows_v1.parquet | 27 MB | The readings of each sample, from full until 0.55 Ah |

Every 10th cycle is kept. One sample was left out because its window was not complete.
Not allowed as features: number of readings, window start and end, resistance (lab only).


## Split (split.csv)
Made by src/split.py with seed 42. Fixed: never made again.

| Part | Cells | Samples | Below 90% health |
| --- | --- | --- | --- |
| Train | 74 | 5,750 | 16.8% |
| Validation | 25 | 1,968 | 17.2% |
| Test | 25 | 2,128 | 16.2% |

The columns last_cycle and samples are only for checking the balance. Not allowed as features.


## Features (Google Drive: battery-work/processed)
features_v1.parquet, made by src/features.py: 9,846 rows, one per sample.

| Group | Features |
| --- | --- |
| Voltage | v_01 to v_05 (voltage at 0.1 to 0.5 Ah), v_mean, v_slope, v_bend |
| Temperature | t_start, t_end, t_rise. Not reliable: the rise goes from -6.7 to 6.9 °C |
| Change | the same cell compared with its own cycle 10 (names start with d_) |
| Age | cycle |
| Lab only | lab_resistance, 1 value missing |


## Real home batteries (RWTH Aachen)
Figgener et al., Nature Energy (2024), data: https://zenodo.org/records/12091223, licence CC BY 4.0.
21 homes in Germany, 8 of them LFP (systems 14 to 21), one reading every second.
We use system 15: 195 Ah when new, 16 cells in series, July 2016 to December 2022, with 59% of the period recorded.
Current above 0 = charging. The capacity test file gives only the dates; the results must be worked out from the readings.

| File in Google Drive | Content |
| --- | --- |
| processed/home_15.parquet | One row per minute: voltage, current, battery and room temperature |
