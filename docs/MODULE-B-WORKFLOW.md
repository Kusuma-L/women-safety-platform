# Module B — Member 4 Workflow (Git + Colab)

Plain, numbered steps. Follow them in order. Each step tells you what you should see, so if
the output does not match, stop and read the troubleshooting section rather than repeating
the command.

---

## Part 0 — What you are delivering

| # | Deliverable | Where it lives | Status |
|---|---|---|---|
| 1 | Source register | `docs/data-sources.md` | ✅ done |
| 2 | Data dictionary | `docs/data-dictionary.md` | ✅ done |
| 3 | Cleaning script | `module-b/preprocessing/clean.py` | ✅ done |
| 4 | EDA notebook | `module-b/notebooks/01_eda.ipynb` | ✅ done |
| 5 | Hotspot notebook | `module-b/notebooks/02_hotspots.ipynb` | ✅ done |
| 6 | Feature builder | `module-b/features/build_features.py` | ✅ done |
| 7 | Models + metrics | `module-b/models/train.py` + `metrics.json` | ✅ done |
| 8 | Model card | `docs/model-card.md` | ✅ done (needs your final numbers) |

Also included: the cleaned dataset itself, so nobody has to download 547 MB.

---

## Part 1 — Push this to GitHub using Colab (one time)

You do **not** need Git installed on your laptop. Colab has Git built in, and it can push
to GitHub with a Personal Access Token (PAT). Follow the steps exactly.

### Step 1.1 — Check you have write access

Open <https://github.com/Kusuma-L/women-safety-platform/settings/access> and look for
your own GitHub username with the **Write** role.

- **If your name is there** → continue to Step 1.2.
- **If it is not** → you are not a collaborator yet. Ask Kusuma to add you, **or** fork the
  repo (button top-right on the repo page), and replace `Kusuma-L` with your username in
  every command below. A fork means you open a Pull Request from *your* copy.

### Step 1.2 — Create a Personal Access Token (this is your password for Git)

GitHub no longer accepts your account password for `git push`. You need a token.

1. Go to <https://github.com/settings/tokens>
2. Click **Generate new token** → **Generate new token (classic)**.
3. In **Note** type: `colab-module-b`
4. In **Expiration** pick **30 days**. (Shorter is safer; if it expires, make a new one.)
5. Tick exactly one checkbox: **`repo`** — the whole `repo` block, not just some children.
6. Scroll down → **Generate token**.
7. **Copy the token now.** It starts with `ghp_`. GitHub will never show it again.

> ⚠️ Treat this like a password. Do not paste it into the repo, an Issue, a screenshot, or
> the team chat. If it leaks, come back to this page and click **Delete**.

### Step 1.3 — Open a new Colab notebook

<https://colab.research.google.com> → **New notebook**.

### Step 1.4 — Clone the repo into Colab

Paste this in the first cell. **Replace `YOUR_TOKEN` with your token** — keep the
`:` before it and the `@` after it.

```python
TOKEN = "YOUR_TOKEN"
REPO  = "Kusuma-L/women-safety-platform"   # change to YOURUSERNAME/... if you forked

!git clone https://{TOKEN}@github.com/{REPO}.git /content/repo
%cd /content/repo
!git log --oneline -1
```

**Expected:** a line like `7fab1f6 ...` — your repo is now on the Colab machine.

**If you see `Repository not found`** → the token is wrong, expired, or missing the `repo`
scope. Make a new token. Do not retry the same one.

### Step 1.5 — Create your branch

```python
!git checkout -b feature/data-cleaning
!git branch --show-current
```

**Expected:** `feature/data-cleaning`

### Step 1.6 — Upload the files from your computer

Add a new cell at the bottom of the current `01_eda.ipynb` (or the scratch notebook). Paste:

```python
from google.colab import files
uploaded = files.upload()
```

A **Choose Files** button appears. Select **`module_b_files.zip`** and wait for the green
bar to finish (it is ~16 MB).

The zip must contain this layout:

```
module_b_files.zip
├── module-b/
│   ├── data/ (study_area_incidents.csv, police_stations.csv, ...)
│   ├── notebooks/ (01_eda.ipynb, 02_hotspots.ipynb)
│   ├── preprocessing/clean.py
│   ├── features/build_features.py
│   ├── models/train.py
│   └── geospatial/README.md
└── docs/
    ├── data-sources.md
    ├── data-dictionary.md
    ├── model-card.md
    └── MODULE-B-WORKFLOW.md
```

### Step 1.7 — Unzip into the cloned repo

You are already inside `/content/repo` from Step 1.4, so just unzip in place — it merges
into the existing `module-b/` and `docs/` folders:

```python
!unzip -o -q module_b_files.zip
!rm module_b_files.zip
!ls module-b
```

> The `!rm` deletes the zip after unpacking so it does not get committed to the repo.
> Do not skip it.

**Expected:** no errors, and `!ls module-b` prints exactly:
`data  features  geospatial  models  notebooks  preprocessing`

**If you see `unzip: cannot find module_b_files.zip`** → the upload in Step 1.6 did not
finish. Re-run the `files.upload()` cell and wait for the green bar.

**If `!ls module-b` still shows only `data`** → you are in the wrong directory. Run
`!pwd`; it must print `/content/repo`. If it does not, run `%cd /content/repo` and unzip
again.

### Step 1.8 — Make sure the big files are excluded

The repo's `.gitignore` already handles this, but verify it is in place. Run:

```python
!grep -c "features_grid.csv" .gitignore
```

**Expected:** a number of `1` or more. If it prints `0`, your `.gitignore` is the old
version — tell me and I will send you the corrected file.

### Step 1.9 — Tell Git who you are

Git refuses to commit without an identity. Use your real GitHub email:

```python
!git config user.name "Your Name"
!git config user.email "you@example.com"
```

**Expected:** no output. That is success.

### Step 1.10 — Check what will be committed (do not skip this)

```python
!git add -A
!git status --short
```

**Expected — roughly these files, all starting with `A`:**

```
A  module-b/data/study_area_incidents.csv
A  module-b/data/police_stations.csv
A  module-b/data/district_ranking.csv
A  module-b/data/clean_summary.json
A  module-b/data/README.md
A  module-b/notebooks/01_eda.ipynb
A  module-b/notebooks/02_hotspots.ipynb
A  module-b/preprocessing/clean.py
A  module-b/features/build_features.py
A  module-b/features/feature_meta.json
A  module-b/models/train.py
A  module-b/models/metrics.json
A  module-b/models/metrics_table.md
A  module-b/geospatial/README.md
A  docs/data-sources.md
A  docs/data-dictionary.md
A  docs/model-card.md
A  docs/MODULE-B-WORKFLOW.md
```

**Must NOT appear:** `features_grid.csv` (32 MB) or `FIR_Details_Data.csv` (547 MB) or any
`.png`. If they do, run:

```python
!git rm --cached -r module-b/data/features_grid.csv
!git rm --cached -r module-b/data/FIR_Details_Data.csv
```

then re-run `!git status --short`.

### Step 1.11 — Commit

```python
!git commit -m "feat(module-b): real Karnataka FIR data, EDA, hotspots, features, baseline model"
```

**Expected:** something like `16 files changed, 400000 insertions(+)`.

If you see `nothing to commit, working tree clean`, Step 1.7 did not copy anything — go
back and check the paths.

### Step 1.12 — Push

```python
!git push -u origin feature/data-cleaning
```

**Expected:** a line ending in
`* [new branch] feature/data-cleaning -> feature/data-cleaning`.

**If you see `403`** → token lacks the `repo` scope. Make a new token.
**If you see `rejected - fetch first`** → someone pushed to this branch name already:
`!git pull origin feature/data-cleaning --rebase` then push again.

### Step 1.13 — Open the Pull Request

1. Go to <https://github.com/Kusuma-L/women-safety-platform>
2. A yellow banner appears: **"feature/data-cleaning had recent pushes"** → click
   **Compare & pull request**.
3. Title: `Module B: data, EDA, hotspots, features, baseline model`
4. Base branch: **`main`**. Compare: **`feature/data-cleaning`**.
5. Paste this into the description, then click **Create pull request**:

```
## Module B — Member 4 (Data / ML)

Real Karnataka Police FIR data, no synthetic records.

### Data
- 1,674,734 raw FIRs -> 46,649 study-area incidents (central Bengaluru, 11x11 km)
- Study area chosen by density: 47,171 incidents, 393/km2, 3.7x the next district
- 1,947 women-relevant crimes, 2016-2023
- PII dropped (officer names, KGID, case text)

### Pipeline
- `preprocessing/clean.py` - chunked streaming, runs in 9 s under 400 MB
- `notebooks/01_eda.ipynb` - trend, seasonality, crime types, first hotspot map
- `notebooks/02_hotspots.ipynb` - KDE bandwidth study, DBSCAN, Getis-Ord Gi*
- `features/build_features.py` - 403 cells x 418 weeks, leakage-guarded
- `models/train.py` - LogReg/RF/XGBoost, time + location holdouts

### Key findings
- Only 4.5% of FIRs are crimes against women (1,947 of 43,265)
- Women's-crime hotspots are NOT general-crime hotspots (r = 0.64; 3 of the top 10
  women's cells are in the top 20 general cells)
- Gi* finds no significant cell for women's crime alone (max z = 1.30, p = 0.096) -
  this motivates a modelled risk score rather than a raw-count choropleth
- Baseline PR-AUC 0.069 vs 0.022 base rate = ~3x lift. Ranking only, not alerting.

### Known limitations (see docs/model-card.md)
No hour-of-day in source; reporting bias; home-based crimes mislocated;
systemic under-reporting; 1.11% positive rate caps precision at ~4%.

Closes #<issue numbers>
```

### Step 1.14 — Open the 8 Issues

Repo → **Issues** → **New issue**, one per deliverable. Labels: `module-b`, `data`, `ml`,
`geospatial`. Issue bodies are in the table below — copy one row per Issue.

| # | Title | Body |
|---|---|---|
| 1 | `[B1] Source register` | Sources evaluated and selected. Primary: Karnataka Police FIR (Kaggle, Apache 2.0). NCRB rejected: district aggregates, no geometry. See `docs/data-sources.md`. |
| 2 | `[B2] Data dictionary` | Every column documented, including three labelling traps (POCSO != rape, missing-person != women's crime, `crime_head` is often a place). |
| 3 | `[B2] Cleaning` | `clean.py` streams the 547 MB raw file in chunks, drops PII, clips to the study box. 1,674,734 -> 46,649 rows. ~10 s, under 400 MB RAM. |
| 4 | `[B3] EDA` | Four figures: yearly trend, seasonality, crime types, raw hotspot map. Key finding: 4.5% of FIRs are crimes against women. |
| 5 | `[B4] Hotspots` | KDE bandwidth sensitivity (150/500/1500 m), DBSCAN (eps 300 m, min_samples 10 -> 43 clusters), Getis-Ord Gi*. Finding: women's-crime clusters do not coincide with general-crime hot spots (r = 0.64). |
| 6 | `[B5] Features` | 403 cells x 418 weeks = 168,454 cell-weeks, 1.11% positive rate. All history features shifted >= 1 week; leakage guard in `feature_meta.json`. |
| 7 | `[B6/B7] Baseline model` | LogReg / RF / XGBoost, time holdout (2023) and location holdout (5 longitude bands). PR-AUC 0.069 vs 0.022 base rate. Precision ~0.04 at 0.84 recall. |
| 8 | `[B8] Model card` | Limitations: no hour-of-day, reporting bias, home crimes mislocated, systemic under-reporting, class imbalance. Ethical use rules included. |

### Step 1.15 — Verify it worked

Refresh the repo page. You should see:

- Your branch listed in the branch dropdown
- A green **Pull request** opened against `main`
- Under **Files changed**: the 16 files, and `study_area_incidents.csv` showing as a
  binary/data file of about 15 MB

If GitHub says **"This file is too large"**, the raw 547 MB file slipped in — run
`git rm --cached` on it, commit, push again.

## Part 2 — Run the notebooks in Colab

### Step 2.1 — Open Colab and upload the notebook

1. Go to <https://colab.research.google.com>
2. **File → Upload notebook** → choose `01_eda.ipynb`.

### Step 2.2 — Load the data

The notebook loads the CSV from the GitHub raw URL automatically. That only works **after**
you have pushed the branch in Part 1.

Two extra edits are needed after your first push — replace `feature/data-cleaning` with
your actual branch name if it differs, and check the repo path:

```python
DATA_URL = ("https://raw.githubusercontent.com/Kusuma-L/women-safety-platform/"
            "feature/data-cleaning/module-b/data/study_area_incidents.csv")
```

**Test it in a browser first:** paste that URL into a browser tab. You should get a file
download. If you get a 404, the branch is not pushed yet or the filename is different —
fix that before running the notebook.

### Step 2.3 — Mount Drive instead (the reliable fallback)

If the URL fails, the notebook falls back to Google Drive automatically. To prepare it:

1. In Colab, click the folder icon (left sidebar).
2. Click the Drive icon to mount. Approve the prompt.
3. Upload `study_area_incidents.csv` to `MyDrive/women-safety-platform/`.

The notebook then reads
`/content/drive/MyDrive/women-safety-platform/study_area_incidents.csv`.

### Step 2.4 — Run

`Runtime → Run all`. Two minutes for notebook 1, about one minute for notebook 2 (it
installs `libpysal` and `esda` the first time).

### Step 2.5 — Download the figures

Left sidebar → folder icon → right-click each `.png` → **Download**. They go straight into
the report.

---

## Part 3 — Run the Python scripts

Notebooks are for exploring; the scripts are the reproducible pipeline the reviewer will
look for.

```bash
cd women-safety-platform

# needs: pandas numpy scikit-learn xgboost
pip install pandas numpy scikit-learn xgboost

python module-b/features/build_features.py     # ~5 s  -> features_grid.csv
python module-b/models/train.py                # ~80 s -> metrics.json
```

**Expected output of `train.py`** ends with a table like:

```
| split | model | PR-AUC | ROC-AUC | precision | recall | F1 |
| time | baseline_rate | 0.0223 | 0.5000 | 0.000 | 0.000 | 0.000 |
| time | logreg | 0.0689 | 0.7521 | 0.038 | 0.842 | 0.072 |
...
```

Copy that table into `docs/model-card.md` §3.

To regenerate everything from scratch (needs the 547 MB raw file):

```bash
python module-b/preprocessing/clean.py --raw /path/FIR_Details_Data.csv --out module-b/data
python module-b/features/build_features.py
python module-b/models/train.py
```

---

## Part 4 — Handover to the other members

### → Member 1 (frontend)
Needs: hotspot coordinates + risk colour scale.
Files: `module-b/notebooks/hotspots_kde.csv` (H1–H6 lat/lon) after running notebook 2;
`module-b/data/features_grid.csv` (`risk_class` column) for the colour bands.
Ask them for: the caption text ("based on reported FIRs 2016–2023").

### → Member 2 (backend / risk API)
Needs: the model output schema.
Agreed response shape:

```json
{
  "score": 0.42,
  "category": "high",
  "time_slot": "week",
  "data_coverage": "Karnataka Police FIR, 2016-2023, 403 cells",
  "limitations": ["no hour-of-day", "reporting bias", "not a live feed"]
}
```
Source of `score` / `category`: `features_grid.csv` (`risk_class`) and `metrics.json`.

### → Member 3 (geospatial)
Needs: cleaned points + grid spec.
- Grid: **0.005°** (≈550 m), CRS **EPSG:4326** on disk, **EPSG:32643** for any metric work.
- Points: `module-b/data/study_area_incidents.csv`.
- Stations: `module-b/data/police_stations.csv` (estimated, not surveyed).
- Open work for them: OSM street lighting and POI density features, which this source cannot
  provide.

---

## Part 5 — Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Notebook cell hangs on `pip install` | Colab installing many packages | wait ~60 s; it is not frozen |
| `HTTPError 404` on the data URL | branch not pushed, or filename differs | check the URL in a browser, or use the Drive fallback |
| `FileNotFoundError: study_area_incidents.csv` | Drive not mounted, or wrong folder | re-run the mount cell and check the path |
| `MemoryError` in `clean.py` | an older version loaded all 34 columns | use the current chunked `read_raw()` |
| Kernel dies on `read_csv` of the raw file | 547 MB file in Colab's 12 GB RAM with other things running | `Runtime → Restart and clear output`, then run only what you need |
| `ModuleNotFoundError: libpysal` | notebook 2 extras not installed | re-run the setup cell |
| All Gi\* cells show "not significant" | **expected** for women's crime — only 1,947 events over 420 cells | this is a finding, not a bug; write it up |
| `metrics.json` shows precision 0.03 | also expected at a 1.11 % base rate | report PR-AUC and the lift, not accuracy |
| Git rejects the push for file size | the 547 MB raw file got staged | `git rm --cached module-b/data/FIR_Details_Data.csv`, add to `.gitignore` |

---

## Part 6 — What to say in the review

Three sentences that carry the whole module:

1. **"We used real, incident-level Karnataka Police FIRs — 1.67 million records — not
   synthetic data. NCRB was rejected because it publishes only district totals with no
   coordinates, which cannot support a hotspot map."**

2. **"We chose central Bengaluru by measurement: it is the densest cut of the highest-volume
   district in the state — 47,171 incidents in an 11 km box, 3.7× the next district."**

3. **"Women's-crime hotspots are not the same as general-crime hotspots (r = 0.64, only 3 of
   the 10 worst women's cells are in the top 20 general cells). That is why Module B needs
   its own risk model instead of reusing a generic crime heatmap — and we validated it with
   a time holdout and a location holdout, not a random split."**

If you can say those three sentences without notes, you are done.
