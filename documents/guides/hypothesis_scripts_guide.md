# How to run the hypothesis scripts (H1 to H4)

For the thesis group. Written 2026-12-23. Updated 2026-12-28.

| Hypothesis | Script | State |
|---|---|---|
| H1a, H1b | `codes/hypothesis/H1/h1.py` | Ready. Run on synthetic data |
| H2a, H2b | `codes/hypothesis/H2/h2.py` | Ready. Run on full-size synthetic data (20 healthy and 3 injected units) |
| H3 | `codes/hypothesis/H3/h3.py` | Ready. Run on full-size synthetic data |
| H4a, H4b | `codes/hypothesis/H4/h4.py` | Ready. Run on full-size synthetic data |

**Do one full synthetic run of H1 to H4 on your own laptop before January.** Real data days are not the time to find a missing program.

## 1. Words used in this guide

| Word | Meaning |
|---|---|
| Project folder | The `thesis` folder. On John's laptop it is `D:\School\00 Projects\thesis` |
| Terminal | The window where you type commands (PowerShell) |
| Synthetic data | Made-up data, only to check that the scripts run. Never goes in the paper |
| Real data | The trials we record with the sensor kit |
| Window | 10 seconds of a trial, one row of 20 numbers |
| Trial | 60 seconds of recording, 6 windows |

## 2. Set up a laptop (once)

### 2.1 Get the project folder

Copy the whole `thesis` folder from John, or clone the repository if you have access. Ask John to commit and push first, otherwise a clone will not have the newest scripts or data.

### 2.2 Install the programs

1. **Python 3.13** from python.org. In the installer, tick **Add python.exe to PATH**.
2. **R 4.6.2** from cran.r-project.org. Keep the default location. The scripts look for `C:\Program Files\R\R-4.6.2\bin\Rscript.exe` exactly, so another version will not be found.

### 2.3 Install the libraries

Open a terminal (section 3) and run:

```powershell
python -m pip install numpy pandas pyserial scikit-learn==1.9.0 "torch==2.12.*" pythermalcomfort==4.9.1
```

Then install the R library:

```powershell
& "C:\Program Files\R\R-4.6.2\bin\Rscript.exe" -e "install.packages('tidyverse', repos='https://cloud.r-project.org')"
```

If R asks to use a personal library, answer yes.

### 2.4 Check

```powershell
python --version
```

```powershell
python -c "import numpy, pandas, sklearn, torch, pythermalcomfort; print('Python libraries OK')"
```

```powershell
& "C:\Program Files\R\R-4.6.2\bin\Rscript.exe" -e "library(tidyverse); cat('R OK\n')"
```

## 3. Open the folder and the terminal

![Four steps to open the terminal](images/open_terminal.png)

1. Open **File Explorer**.
2. Go to the `thesis` folder. You should see the folders `codes`, `experiment`, `results` and `documents`.
3. Right-click an empty space inside the folder and choose **Open in Terminal**. (Or click the address bar, type `powershell` and press Enter.)
4. Check where you are:

```powershell
Get-ChildItem
```

You should see `codes` and `experiment` in the list. **Run every command in this guide from here.**

If you are somewhere else, move there (change the path to where your copy is):

```powershell
cd "D:\School\00 Projects\thesis"
```

Useful keys: **Up arrow** brings back the last command, **Tab** completes a file name, **Ctrl+C** stops a running script.

## 4. Where everything is

![How data moves from the sensor kit to the results](images/data_flow.png)

```
thesis
├── codes
│   ├── experiment
│   │   ├── logger      records the trials
│   │   └── features    turns recordings into feature files
│   └── hypothesis
│       ├── H1          h1.py, h1_tests.R
│       ├── H2          h2.py, h2_tests.R, models
│       ├── H3          h3.py, pmv.py, h3_tests.R
│       └── H4          h4.py, h4_tests.R
├── experiment
│   ├── data            raw recordings, one folder per unit (never edit by hand)
│   └── features        feature files (real)
│       └── synthetic   feature files (made-up)
└── results             test results (real)
    └── synthetic       test results (made-up)
```

## 5. Prepare the data

The hypothesis scripts read two files: `healthy_windows.csv` and `injected_windows.csv`.

### 5.1 Synthetic data (practice)

The files are already there. To make them again:

```powershell
python codes/experiment/features/make_synthetic.py
```

### 5.2 Real data (January)

After recording, with the trial folders in `experiment/data`:

```powershell
python codes/experiment/features/extract_features.py
```

Read what it prints:

- `Trials used` and the number of units should match what you recorded.
- Every `SKIPPED` line is a trial that was left out, with the reason. The same list is saved in `experiment/features/skipped.csv`.

Wrong labels (phase, fault and so on) are fixed with the editor (pick the unit, visit, then session; `a` edits a whole visit except phase and fault). `i 2` at the session list makes every trial of session 2 invalid and asks for the reason. Then extract again:

```powershell
python codes/experiment/logger/trial_editor.py
```

Run the extraction again **every time you add or fix trials**. Do not use `--unit` for the final run: it writes files with a different name, which H1 and H2 do not read.

## 6. Run H1

![The four H1 steps](images/h1_steps.png)

```powershell
python codes/hypothesis/H1/h1.py --set synthetic
```

Use `--set real` for real data. After each step it lists the saved files and asks `Continue to step N? [Y/n]`. Press **Enter** to go on, or type `n` to stop.

| Step | What happens | What to check |
|---|---|---|
| 1. z scores | How far each value is from healthy | No `STOP` message |
| 2. Trial scores | One score per trial and sensor group | Number of rows equals number of trials |
| 3. Pairing | Pre is paired with post | `WARNING` lines: missing pairs |
| 4. Tests (R) | Wilcoxon tests | The printed tables |

To start again from one step:

```powershell
python codes/hypothesis/H1/h1.py --set synthetic --from 3
```

### Reading the H1 results

Saved in `results/H1/` (real) or `results/synthetic/H1/`. Open `h1_results.txt` in Notepad.

- **Normality:** `h1_normality.csv` holds the Shapiro-Wilk test of the paired values. It is reported only; H1a and H1b stay signed-rank tests whatever it shows.
- **H1a:** a sensor group and fault is supported when the column `supported` is `TRUE` (adjusted p below 0.05 and at least 2 of 3 units with a positive median).
- **H1b:** supported if at least one unit and fault says `supported` (adjusted p below 0.05 and median delta above 0).
- If the top says `INTERIM`, data are still missing. Do not report those numbers as final.

## 7. Run H2

![The H2 groups of steps](images/h2_steps.png)

### 7.1 H2a

```powershell
python codes/hypothesis/H2/h2.py --set synthetic
```

Use `--set real` for real data. It asks before each next step, and in step C before each next model.

| Step | What happens | Main file |
|---|---|---|
| A1 | Data check. Read the warnings before going on | `A1_report.txt` |
| A2 | Scaling | `A2_scaled_windows.csv` |
| B1 | Checks the four models. All must say `OK` | `B1_model_check.txt` |
| C | For each model: line, false positive rate, final model, true positive rate | `C_<model>_*` |
| D1 | Summary of TPR and FPR | `h2a_summary.csv` |
| D2 | Wilcoxon tests | `h2a_wilcoxon.csv` |
| D3 | AUC with bootstrap intervals | `h2a_auc.csv` |
| D4 | Verdict | `h2a_results.txt` |

The four models are `iforest`, `ocsvm`, `gmm` and `autoencoder`.

### 7.2 Step C is the long one

It trains each model many times (211 times per model with 20 healthy units). On John's laptop, the recorded step C times on synthetic data add up to about 19 minutes for h2.py and 47 minutes for H2-short.py, most of it the autoencoder. Keep the laptop plugged in and stop it from sleeping.

![Each turn leaves one unit out](images/leave_one_out.png)

What the lines mean:

- `C1 ... turn 3/20 left out ...`: a model trained without that unit is scoring it.
- `C2 ... fit 5/19`: working on the false positive rate.
- `running FPR`: the false alarm rate so far.
- `epoch ... train loss`: only for the autoencoder's final training. The number should go down.
- The last line shows TPR, FPR and the seconds taken.

To run one model only (after A1 to B1 have run once):

```powershell
python codes/hypothesis/H2/h2.py --set synthetic --model iforest
```

If it was stopped, continue with:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic --from C
```

Models that already finished are skipped. A model that was interrupted starts over.

### 7.3 H2b (PCA)

H2b uses the best of the eight candidates (fixed and tuned), so it comes last. Do the steps in 7.5.

### 7.4 Reading the H2 results

Files starting with `h2` are in `results/H2/original/` or `results/synthetic/H2/original/` (`H2-short.py` and `H2-long.py` use `short/` and `long/`; see the H2 README). The `C` and `E` files are in the same folder names under `experiment/features/H2/` or `experiment/features/synthetic/H2/`.

- **H2a is supported** if at least one candidate has TPR of 80% or more, FPR of 15% or less, and adjusted p below 0.05 for at least one fault.
- **Best candidate** is the one with the highest AUC. If it says "tied", do not call it the single best.
- **H2b** says `SUPPORTED`, `NOT SUPPORTED` or `INCONCLUSIVE`. The limit is a drop in AUC of 0.03.

### 7.5 The eight candidates and H2b: the order to run

Each model is run with fixed settings (`h2.py`) and with tuned settings (`H2-short.py`), which gives eight candidates. Run the four commands in this order. Use --set real for real data.

1. Fixed settings, all 20 features:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic
```

2. Tuned settings. It tries 57 settings combinations on the healthy units and keeps one per model:

```powershell
python codes/hypothesis/H2/H2-short.py --set synthetic
```

3. All eight together (H2a result), with Holm over 24:

```powershell
python codes/hypothesis/H2/h2.py --set synthetic --from F1
```

4. PCA on the highest-AUC candidate of the eight (H2b):

```powershell
python codes/hypothesis/H2/h2.py --set synthetic --from E1
```

- Read `h2a_results.txt` and `h2b_results.txt` in `results/synthetic/H2/combined/` (real: `results/H2/combined/`). These are the results for the paper.
- The files in `original/` and `short/` are each run on its own.
- A tuned winner keeps its chosen settings for PCA. It is not tuned again. The settings are in `tuning_chosen_<model>.csv` in `short/`.
- If step 1 or 2 is run again, run step 3 again before step 4.
- Limitations to state: the best of eight is chosen on the fault trials, so its AUC may be optimistic; tuned settings are chosen on all healthy units, so a tuned FPR may look better than it should.

## 8. H3 and H4

### 8.1 Run H3

H3 asks whether one comfort value (PMV) in place of the four ambient readings detects faults better. It uses the best of the eight candidates, so do steps 1 to 3 of section 7.5 first (step 4 is not needed).

```powershell
python codes/hypothesis/H3/h3.py --set synthetic --air-speed constant
```

Use `--set real` for real data. You must also say which room air speed to use. **One method is used for the whole study**, chosen before data collection.

| Option | Meaning |
|---|---|
| `--air-speed column` | The measured `room_air_speed` of every trial. Stops if one is blank |
| `--air-speed constant` | 0.1 m/s for every trial. Use this with synthetic data, which has no air speed |

| Step | What happens | Main file |
|---|---|---|
| 1 | One PMV value per window | `H3_pmv_windows.csv` |
| 2 | The winning model with 17 features instead of 20. The long step | `H3_<model>_*` |
| 3 | Checks with other clothing values (and 0.1 m/s if speed was measured) | `H3_sensitivity_*` |
| 4 | AUC difference and verdict (R) | `h3_results.txt` |

On John's laptop, a synthetic run took about 2 minutes with GMM as the winner. It takes longer if the autoencoder wins. If it was stopped, run the same command again; a finished model is not repeated.

### 8.2 Reading the H3 results

Open `h3_results.txt` in `results/H3/` (real) or `results/synthetic/H3/`.

- **H3 is supported** only if the whole 95% interval of the AUC difference (PMV minus raw) is above 0.
- Otherwise it says `NOT SUPPORTED (PMV is worse)` or `NOT SUPPORTED (no clear difference)`.
- TPR, FPR and the sensitivity table are for reporting only. They do not change the verdict.
- Also look at `pre_share95`: the share of trials before the fault that are already above the line.

### 8.3 Run H4

H4a asks whether healthy units the model has not seen raise more false alarms. H4b describes whether healthy scores change with temperature, humidity, time of day or site. Do steps 1 to 3 of section 7.5 first.

```powershell
python codes/hypothesis/H4/h4.py --set synthetic
```

Use `--set real` for real data. Nothing is trained, so it takes seconds.

### 8.4 Reading the H4 results

Open `h4a_results.txt` and `h4b_results.txt` in `results/H4/` (real) or `results/synthetic/H4/`.

- **H4a is supported** if the upper end of the 90% interval of the gap (unseen minus seen) is 5 points or less. It is `NOT SUPPORTED` if the lower end is above 5 points, otherwise `INCONCLUSIVE`.
- **H4b has no pass or fail.** Report the numbers with their intervals.
- `not possible with these visits` means there are too few repeated visits for that comparison.
- The `location` of every unit must be one of exactly two names, typed the same way.

## 9. Rules for the real run

1. **Do not change model settings** (top of each file in `codes/hypothesis/H2/models`, and the PMV values in `codes/hypothesis/H3/pmv.py`) after seeing results from the fault units. For H2-short this includes the grid in codes/hypothesis/H2/tuning.py.
2. **Do not edit CSV files by hand** to change a result. Fix labels with the trial editor and extract again.
3. **Close Excel** before running. An open CSV cannot be saved over.
4. Keep real and synthetic apart. Check the top of each result file: it says `REAL` or `SYNTHETIC`.
5. After the final run, copy the `results` and `experiment/features` folders to a backup with the date.
6. Run the final numbers on **one laptop**, so they all come from the same versions.

## 10. If something goes wrong

A message that starts with `STOP:` is the script telling you what is wrong.

| Message or problem | What to do |
|---|---|
| `python` is not recognized | Install Python again and tick **Add python.exe to PATH**, then open a new terminal |
| `No module named ...` | Run the library command in section 2.3 |
| `can't open file` | You are not in the project folder (section 3) |
| `R was not found` | Install R 4.6.2 in the default location |
| `there is no package called 'tidyverse'` | Run the R library command in section 2.3 |
| `... does not exist` | Make the feature files first (section 5) |
| `has no windows` | No trials of that kind have been recorded or extracted |
| `units in both files` | A unit is labelled both healthy and injected. Fix with the trial editor |
| `two trials share unit, fault, phase and pair_id` | Fix the labels with the trial editor, then extract again |
| `has no up-to-date scores` | The data or settings changed. Run step C again (`--from C`) |
| `h2a_auc.csv is missing or older than the scores` | Run `h2.py --set ... --from F1` before H2b |
| `no up-to-date scores from H2-short.py` (or `h2.py`) | Run that script first, then F1 |
| `room_air_speed is blank or not above 0` | Fill in the room air speed with the trial editor and extract again, or use `--air-speed constant` for the whole study |
| `two measuring methods` or `marked 'constant'` | Trials used different air speed methods. Fix the labels, or use `--air-speed constant` |
| `saved tuning choice is out of date` | Run `H2-short.py` again, then F1 |
| `there must be exactly two sites` | Type `location` the same way for every unit (trial editor), then extract again |
| `blank or changing location` | Fill in or fix the location with the trial editor, then extract again |
| `Permission denied` | Close the file in Excel |

Still stuck: copy the **whole** message from the terminal and send it to the group.

## 11. Quick command sheet

```powershell
cd "D:\School\00 Projects\thesis"
```

```powershell
python codes/experiment/features/extract_features.py
```

```powershell
python codes/hypothesis/H1/h1.py --set real
```

```powershell
python codes/hypothesis/H2/h2.py --set real
```

```powershell
python codes/hypothesis/H2/H2-short.py --set real
```

```powershell
python codes/hypothesis/H2/h2.py --set real --from F1
```

```powershell
python codes/hypothesis/H2/h2.py --set real --from E1
```

Use `constant` instead of `column` if room air speed was not measured.

```powershell
python codes/hypothesis/H3/h3.py --set real --air-speed column
```

```powershell
python codes/hypothesis/H4/h4.py --set real
```

Short notes for each script are in the `README.md` inside its folder.
