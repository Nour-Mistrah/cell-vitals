# Would this work on the seller's batteries?

**Probably yes, if the battery sometimes goes from full to nearly empty and the recording has no gaps. Not with the lab model.**

## What we found in 3 real homes (LFP, Germany)
- Counting the charge from full to nearly empty agrees with the capacity tests: 1.4% average error on 7 tests from 2 homes, 2.8% at most.
- Home 15 lost 11% of its capacity in a little over 6 years.
- Home 19 gives no answer, because it never gets nearly empty. In total, 3 of 10 tests had no answer.
- Home 17 jumps up in early 2022, after about three weeks without data. A repair or a replaced part is likely, but we cannot check it.

## What carries over from the lab
- The rules: clean first, write down what is removed, test fairly, report what does not work.
- Resistance matters: the voltage must be corrected for the load before it is compared.
- One reading is not enough. The middle value of many is much safer.

## What does not carry over
- The SVM model and the cycles left model. Homes run about 80 times slower than the lab cells.
- The voltage curve. At home the current changes all the time.

## Limits
- The tests and our estimates use the same sensors, so a wrong sensor would not be noticed.
- Only 3 homes, and all three batteries come from the same manufacturer.
- We measure the loss since the recording started, not since the battery was new.

## What we need from the seller
1. Voltage and current of the battery, at least every 5 minutes (averages are better than single readings), without long gaps.
2. Battery type, capacity when new, number of cells in series, and the installation date.
3. Batteries that sometimes reach full and nearly empty. If they never do, one full discharge every few months.
4. At least one real capacity test for a few batteries, to check our estimates.
5. A note of every repair or replaced part.


## A first machine learning model on homes
Our charge counting gives the true answers, and a model learns from them. In a home it never saw, from half a discharge, it is off by 2.24 points on average (age only: 2.80, naive: 3.55, 5 homes).
It fails on weak batteries, because only one home fell near 80%. **What would help most: many batteries of different ages, especially weak ones.**



## What our own inverter showed
- SmartESS saves what charge counting needs: battery voltage, charging current and discharge current, about every 5 minutes.
- It does not save the voltage of each cell, the battery's temperature, its health or its number of cycles. These can only come from the battery itself.
- Our battery got full on most days of September, but never nearly empty. So its health could not be measured yet.

## What to ask the seller for, and in what form
1. **The readings:** on dessmonitor.com, open the device, then Details, then export. One file per month, from the first month until today. This works only for customers who use SmartESS.
2. **The battery's details:** brand, capacity in Ah, number of cells and install date. They are not in the export.
3. **Which batteries first:** the ones used heavily, that sometimes go below about 15%, and the weak or returned ones.
4. **If the battery has its own app or screen:** the voltage of each cell, the health and the number of cycles.
5. **Privacy:** each customer must agree. The file and its name contain serial numbers, so every battery gets a code before the file is shared.
