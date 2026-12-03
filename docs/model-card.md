# Model Card — Module B Risk Model

**Owner:** Member 4 (Data / ML)
**Deliverable:** #8 · **Version:** 0.1 baseline
**Date:** 2026-11-27 · **Related:** `docs/data-sources.md`, `docs/data-dictionary.md`, `module-b/models/metrics.json`

A model card is a one-page honest description of what a model is, what it is not, and who
it can hurt. It exists so that nobody — teammate, reviewer, or future user — can be
surprised by behaviour the team already knew about. Fill in the blanks as the model
changes; do not delete the limitations when they become inconvenient.

---

## 1. What the model does

Predicts, for a **~550 m grid cell** in central Bengaluru, whether **at least one
women-relevant crime will be recorded in that cell during a given week**.

| | |
|---|---|
| **Task** | Binary classification (rare event) |
| **Output** | Probability 0–1, plus a `low` / `medium` / `high` band |
| **Where it runs** | Batch. Member 2's API serves the stored scores; it does not train online. |
| **Update cadence** | Re-run `module-b/models/train.py` when new FIR data arrives |

### What it is used for
- Colouring the safety map with *modelled* risk rather than raw counts.
- Ranking cells on a route so a user can prefer lower-risk paths.
- Showing the user a single interpretable risk band with an explanation.

### What it is **not** used for
- ❌ Not a prediction that a specific person will be attacked.
- ❌ Not a real-time alert. The data updates yearly at best.
- ❌ Not a judgement about a neighbourhood's people. It describes *recorded incidents*.
- ❌ Not a navigation-safety guarantee. Zero recorded incidents ≠ safe.

---

## 2. Data

| | |
|---|---|
| **Source** | Karnataka Police FIR records, published on Kaggle (Apache 2.0) |
| **Original owner** | Karnataka State Police |
| **Study area** | `lat 12.91–13.01`, `lon 77.53–77.63` — central Bengaluru, ≈ 11 × 11 km |
| **Time span used** | 2016–2023 (2024 excluded: partial year) |
| **Rows** | 43,265 FIRs → 1,947 women-relevant crimes |
| **Grid** | 0.005° (≈550 m) × weekly → 403 cells × 418 weeks = **168,454 cell-weeks** |
| **Positive rate** | **1.11 %** (1,876 positives) |

Full column-level detail: `docs/data-dictionary.md`.

---

## 3. How it is evaluated

The roadmap requires a **time holdout and a location holdout**. A random split is not used
and must never be reported, because neighbouring cell-weeks are near-duplicates and a
random split lets the model memorise the map.

| split | train | test | question it answers |
|---|---|---|---|
| **Time** | ≤ 2022 | 2023 | Will it work next year? |
| **Location** | 4 of 5 longitude bands | 1 band held out entirely (80 cells) | Will it work on a street it has never seen? |
| **Baseline** | — | — | Is it better than always guessing the base rate? |

**Operating threshold** is chosen on training positives only (targeting ~60 % recall) and
is **never** tuned on test data.

### Results (v0.1 baseline)

Paste the table from `module-b/models/metrics_table.md` here after every retrain. Current
baseline:

| split | model | PR-AUC | ROC-AUC | precision | recall | F1 |
|---|---|---|---|---|---|---|
| time | baseline (base rate) | 0.0223 | 0.500 | 0.000 | 0.000 | 0.000 |
| time | logistic regression | 0.0689 | 0.752 | 0.038 | 0.842 | 0.072 |
| time | random forest | 0.0450 | 0.694 | 0.097 | 0.034 | 0.051 |
| time | xgboost | 0.0313 | 0.570 | 0.038 | 0.218 | 0.065 |
| location | baseline (base rate) | 0.0136 | 0.500 | 0.000 | 0.000 | 0.000 |
| location | logistic regression | 0.0372 | 0.747 | 0.030 | 0.645 | 0.058 |
| location | random forest | 0.0365 | 0.749 | 0.060 | 0.013 | 0.022 |
| location | xgboost | 0.1294 | 0.795 | 0.060 | 0.414 | 0.105 |

### How to read these numbers — say this out loud in the viva

- **PR-AUC is the metric that matters.** At a 1.1 % positive rate, ROC-AUC looks decent
  while precision stays under 10 %. A PR-AUC of 0.07 against a base rate of 0.022 is a
  **3× lift over random** — real, modest, and honest.
- **Precision ≈ 0.04 means roughly 1 in 25 flagged cell-weeks actually has an event.**
  That is far too weak for an automated warning to a user. It is adequate for **ranking**
  and for **relative colouring** on a map.
- **Accuracy is deliberately absent.** A model that predicts "no crime" everywhere scores
  98.9 % accuracy and is worthless. Reporting accuracy here would be misleading.
- **The models are unstable across splits** (XGBoost is best on location, worst on time).
  With 1,876 positives that is expected. Report the range, not the best cell.

---

## 4. Limitations — the honest list

Each of these must appear in the final report. None of them is fixable within Module B's
scope; all of them are discloseable.

### 4.1 No time of day
The source records only the **date of registration**. Hour is unavailable. Any feature or
claim about night-time risk is impossible with this data. `time_slot` in the table is a
placeholder, not a measurement.

### 4.2 Registration date ≠ offence date
An FIR registered on Monday may describe an offence from the previous week. Weekly
aggregation damps this slightly; it does not remove it.

### 4.3 Reporting bias — the big one
Recorded incidents measure **reporting**, not occurrence. Dense, well-policed commercial
areas generate more FIRs per real offence than quiet residential areas, because there are
more officers, more CCTV and more bystanders. A high-risk cell on our map may be a
*higher-reporting* cell. We cannot separate the two with this data.

**Direct product consequence:** presenting the map as "where crime happens" would
systematically over-flag busy commercial districts and under-flag isolated areas where
women have the fewest alternatives. That is the opposite of the platform's purpose.

### 4.4 Home-based crimes are mislocated
`CRUELTY BY HUSBAND` and dowry offences happen at home, but the recorded coordinate is
frequently the beat or station centroid. Their spatial signal is therefore unreliable and
they should not drive the heatmap.

### 4.5 Systemic under-reporting of exactly our target crime
Sexual harassment and eve-teasing are the **most under-reported** offences in India. The
46 eve-teasing records in eight years across 121 km² are a fraction of lived experience.
The model learns the reporting pattern, which is a biased shadow of reality.

### 4.6 Study area is a dense urban core only
Results do not transfer to rural Karnataka, to other cities, or to other states. The model
must be retrained per region, not shipped nationally.

### 4.7 Class imbalance limits precision
1.11 % positives → precision under 10 % at useful recall. Fine for ranking, not for
alerting.

### 4.8 Feature gaps against the roadmap
| roadmap feature | status |
|---|---|
| distance to police station | ✅ built (straight-line, from estimated station points) |
| 500 m incident count | ✅ built (cell + neighbour counts) |
| time since last incident | ✅ built (weeks since last women-crime, capped at 104) |
| hour of day | ❌ **impossible** — no clock time in source |
| street lighting | ❌ not in source; needs OSM, Member 3's scope |
| POI density | ❌ not in source; needs OSM, Member 3's scope |

### 4.9 Station coordinates are estimated
`police_stations.csv` places each station at the mean of its own incidents, not at a
surveyed address. Distance-to-station is therefore approximate (order of a few hundred
metres).

---

## 5. Ethical considerations

- **Do not publish a per-neighbourhood "crime score" as a property of its residents.** The
  score describes recorded incidents, not people. Language in the UI must reflect that.
- **Never expose individual FIR rows or coordinates at address precision** in the app.
  Aggregate to the ~550 m grid; that is the resolution the data can defend anyway.
- **No PII in the model or the repo.** Officer names, FIR keys and case text were dropped
  during cleaning.
- **Disclose the limitations in the UI**, not only in the report. A small "based on
  reported FIRs 2016–2023; not a live feed" caption satisfies the roadmap's
  `data_coverage` / `limitations` fields in the risk API response.
- **A false "safe" is worse than a false "unsafe".** The model is far better at ranking
  risky places than at certifying safe ones. The UI must never tell a user a place is safe.

---

## 6. Recommended use in the product

| ✅ appropriate | ⚠️ inappropriate |
|---|---|
| Relative colouring of grid cells on the map | Absolute claims ("this street is 90 % safe") |
| Ranking route options by average risk | Blocking a route entirely because of a high score |
| Showing a risk band + the reason | Predicting an individual's likelihood of victimisation |
| Comparing the same cell across time | Comparing neighbourhoods to stigmatise them |

---

## 7. Changelog

| version | date | change |
|---|---|---|
| 0.1 | 2026-11-27 | First baseline: cell-week features, LogReg/RF/XGBoost, time + location holdouts |

---

## 8. Fill this in before submission

- [ ] Replace the results table with your final `metrics_table.md`
- [ ] Add the final feature-importance list and one sentence explaining the top feature
- [ ] Add the confusion matrix at the shipped threshold
- [ ] Confirm the UI caption text with Member 1
- [ ] Confirm `data_coverage` and `limitations` fields with Member 2's API schema
- [ ] Delete this checklist once done
