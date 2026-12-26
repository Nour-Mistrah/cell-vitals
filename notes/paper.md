# Notes: Severson et al., 2019

Paper: "Data-driven prediction of battery cycle life before capacity degradation", Nature Energy 4, 2019.
Read here: https://escholarship.org/content/qt9532z8t0/qt9532z8t0.pdf (page numbers below are from this version)

## In five sentences

1. The authors used 124 small new lithium (LFP) cells.
2. Machines charged and discharged each cell again and again until it fell to 80% of its original capacity.
3. They wanted to predict how many cycles a cell will live, using only its first 100 cycles.
4. Their trick was to compare the discharge curve of cycle 100 with that of cycle 10: the shape changes before the capacity does.
5. My question is different: I estimate how healthy a cell is now, from part of one discharge.

## The data

| | |
| --- | --- |
| Cells | 124, LFP/graphite, model A123 APR18650M1A |
| Capacity when new | 1.1 Ah nominal |
| Temperature | Chamber at 30 °C |
| Charging | 72 different fast-charge recipes, 0 to 80% full in about 9 to 13 minutes, then slower to 3.6 V |
| Discharging | The same for all: 4C (4.4 A, about 15 minutes) down to 2.0 V |
| End of life | 80% of nominal capacity, 0.88 Ah |
| Cycle life | 150 to 2,300 cycles, average about 806 |

- **Capacity** is the charge taken out during the 4C discharge (p. 17).
- **Internal resistance** is measured at 80% full with 10 very short current pulses (p. 16-17). A home inverter does not do this.
- **Temperature** is measured on the outside of the cell. Some probes lost contact, so four cells were left out of one model.

## What they did

- **Why it is hard:** at cycle 100 most cells have lost almost no capacity, so capacity alone says little about how long they will live (p. 6, Figure 1).
- **Main feature, ΔQ(V):** take the charge delivered at each voltage in cycle 100 and subtract the same for cycle 10. If the result varies a lot along the curve, the cell tends to die earlier (p. 7, Figure 2).
- **Model:** elastic net, a linear regression that also drops weak features.
- **Split by cell:** 41 train, 43 first test, 40 second test. The second test cells were made later.

Average error in predicted cycle life (Table 2):

| Model | Train | First test | First test without 1 odd cell | Second test |
| --- | --- | --- | --- | --- |
| Variance (1 feature) | 14.1% | 14.7% | 13.2% | 11.4% |
| Discharge (6 features) | 9.8% | 13.0% | 10.1% | 8.6% |
| Full (9 features) | 5.6% | 14.1% | 7.5% | 10.7% |

- One cell that aged unusually fast nearly doubles the full model's error on the first test. With few cells, one cell matters.
- The full model is best on train but not on the second test. More features did not always help.

## How my project is different

| | They | Me |
| --- | --- | --- |
| Question | How many cycles will it live? | What is its health now? |
| Input | First 100 cycles | First half of one discharge, up to 0.55 Ah |
| Output | A number of cycles | Health in % |
| One example is | One cell (124 in total) | One cycle, still split by cell |

**Why only half the discharge?** With the full discharge I could simply count the charge and know the capacity. No model would be needed, and it would be a leak. Home batteries also rarely go from full to empty.

## Why this may fail on a home battery

1. **Speed:** these cells empty in about 15 minutes; a home battery takes hours. Voltage behaves differently.
2. **Temperature:** the lab stays at 30 °C; a home changes with the season.
3. **Size and type:** one small 1.1 Ah cell model against large packs from other makers.
4. **Use:** the lab always does full cycles; a home does partial and irregular ones.

## What I take from it

- Split by cell, never by cycle.
- Report results with and without unusual cells, and explain them.
- Keep measured resistance in a separate "lab only" group of features.
- Do not copy their modelling code; it needs an academic licence. Loading code is available.

## To check later

- [ ] Look at Figure 1 (capacity curves) and Figure 2 (discharge curves) myself.
- [ ] Data licence and file sizes (T3).
- [ ] Which cells the authors excluded or joined (T3, T5).
