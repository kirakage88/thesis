# Explainer clips

Short clips on the study, its four models and the harder terms. The finished files are in [`animations/`](../../animations/) at the repository root. Each is in `animations/<folder>/` with voice (`.mp4`), silent (`_silent.mp4`) and subtitles (`.srt`, also burned into the video).

Numbered like the folders, in viewing order. Tiers: longest above 3 min, long 2.5 to 3 min, medium 1.5 to 2.5 min, short 0.5 to 1.5 min.

| # | Clip | Folder in `animations/` | Length | Tier | Shows |
|---|---|---|---|---|---|
| 00 | [`intro_3d`](../../animations/00%20Intro/intro_3d.mp4) | `00 Intro` | 56 s | short | 3D intro: the room, the aircon, one character and the sensor nodes |
| 01 | [`ai_and_ml`](../../animations/01%20AI%20and%20Machine%20Learning/ai_and_ml.mp4) | `01 AI and Machine Learning` | 240 s | longest | AI and machine learning, traditional against generative AI (roast chicken analogy from Daniel Bourke's PyTorch course), LLMs and why none is used here, the types of learning |
| 02 | [`term_esp_now`](../../animations/02%20ESP-NOW/term_esp_now.mp4) | `02 ESP-NOW` | 49 s | short | how the boards send readings |
| 03 | [`sampling`](../../animations/03%20Sampling/sampling.mp4) | `03 Sampling` | 96 s | medium | how healthy and injected units are sampled (the 2026-12-19 plan, not yet in the draft) |
| 04 | [`blocked_return`](../../animations/04%20Blocked%20Return%20Air/blocked_return.mp4) | `04 Blocked Return Air` | 74 s | short | the first fault: what blocks the return air, how we imitate it safely, how it is recorded |
| 05 | [`reduced_fan`](../../animations/05%20Reduced%20Fan%20Speed/reduced_fan.mp4) | `05 Reduced Fan Speed` | 72 s | short | the second fault: a weak fan imitated with the remote, and how it is recorded |
| 06 | [`weight_imbalance`](../../animations/06%20Weight%20Imbalance/weight_imbalance.mp4) | `06 Weight Imbalance` | 267 s | longest | vibration analysis (FFT in brief), blower imbalance with centripetal force and equivalent weight, ISO balance grade, what the thesis uses, and the first measured test |
| 07 | [`readings_to_numbers`](../../animations/07%20Readings%20to%20Numbers/readings_to_numbers.mp4) | `07 Readings to Numbers` | 36 s | short | 60 s trial, six windows, 20 numbers, median score |
| 08 | [`vibration_features`](../../animations/08%20Vibration%20Features/vibration_features.mp4) | `08 Vibration Features` | 130 s | medium | RMS, kurtosis, the Fourier transform in more detail, and peak frequency |
| 09 | [`term_z_score`](../../animations/09%20Z-Score/term_z_score.mp4) | `09 Z-Score` | 92 s | medium | how unusual a reading is, and why features are scaled this way for the models |
| 10 | [`isolation_forest`](../../animations/10%20Isolation%20Forest/isolation_forest.mp4) | `10 Isolation Forest` | 152 s | long | Isolation Forest as random questions, then how the model works, its parameters and its hyperparameters |
| 11 | [`one_class_svm`](../../animations/11%20One-Class%20SVM/one_class_svm.mp4) | `11 One-Class SVM` | 147 s | medium | One-Class SVM as a rope in the school yard, then how the model works, its parameters and its hyperparameters |
| 12 | [`gmm`](../../animations/12%20GMM/gmm.mp4) | `12 GMM` | 145 s | medium | GMM as friend groups in the canteen, then how the model works, its parameters and its hyperparameters |
| 13 | [`autoencoder`](../../animations/13%20Autoencoder/autoencoder.mp4) | `13 Autoencoder` | 143 s | medium | Autoencoder as an artist redrawing from notes, then how the model works, its parameters and its hyperparameters |
| 14 | [`hyperparameter_tuning`](../../animations/14%20Hyperparameter%20Tuning/hyperparameter_tuning.mp4) | `14 Hyperparameter Tuning` | 121 s | medium | grid search for each model and how a setting is chosen |
| 15 | [`term_tpr_fpr`](../../animations/15%20TPR%20and%20FPR/term_tpr_fpr.mp4) | `15 TPR and FPR` | 39 s | short | catches and false alarms, as a smoke alarm |
| 16 | [`term_auc`](../../animations/16%20AUC/term_auc.mp4) | `16 AUC` | 59 s | short | AUC as the share of pairs ranked correctly, and as the integral of TPR over FPR |
| 17 | [`cross_validation`](../../animations/17%2020-Fold%20Unit%20Cross-Validation/cross_validation.mp4) | `17 20-Fold Unit Cross-Validation` | 102 s | medium | k-fold, then the 20 unit folds, the line, the false positive rate and the gap |
| 18 | [`term_shapiro_wilk`](../../animations/18%20Shapiro-Wilk/term_shapiro_wilk.mp4) | `18 Shapiro-Wilk` | 60 s | short | checking whether the changes look normal (reported only, in H1) |
| 19 | [`term_wilcoxon_holm`](../../animations/19%20Wilcoxon%20and%20Holm/term_wilcoxon_holm.mp4) | `19 Wilcoxon and Holm` | 73 s | short | why Wilcoxon and not a paired t-test, then Holm correction |
| 20 | [`term_bootstrap`](../../animations/20%20Bootstrap/term_bootstrap.mp4) | `20 Bootstrap` | 58 s | short | redrawing the data to get an uncertainty range, and what 95% does and does not mean |
| 21 | [`h1`](../../animations/21%20H1/h1.mp4) | `21 H1` | 34 s | short | do the sensor groups react to faults, and does vibration help |
| 22 | [`term_pca`](../../animations/22%20PCA/term_pca.mp4) | `22 PCA` | 78 s | short | fewer numbers, loadings and their percentages, then photo compression |
| 23 | [`h2`](../../animations/23%20H2/h2.mp4) | `23 H2` | 55 s | short | the pass rule for a model, why a test can pass while detection fails, and PCA |
| 24 | [`term_pmv`](../../animations/24%20PMV/term_pmv.mp4) | `24 PMV` | 39 s | short | how warm a room feels, as one number |
| 25 | [`h3_h4`](../../animations/25%20H3%20and%20H4/h3_h4.mp4) | `25 H3 and H4` | 31 s | short | comfort index, unseen units, room conditions |

All drawings are illustrations, not results, except the measured spectrum in clip 06 and the measured table in clip 08 (one first test). The dots and numbers in the examples are invented. Model settings follow `codes/hypothesis/H2/models/` and the test rules follow `AGENTS.md`, so update a clip if a setting or rule it shows changes (H3 is still pending the adviser's agreement).

Lines and voice are in `narration.py`; pictures in `data_clip.py`, `analogy_clip.py`, `model_clips.py`, `story_clips.py`, `term_clips.py`, `topic_clips.py` (AI and machine learning, sampling and tuning), `vibration_clip.py`, `fault_clips.py` and `deep_clips.py` (the second half of each model video). Each model video is its analogy followed by that half; `render.py` renders the two into `media/parts/` and joins them.

Render again, from this folder (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install manim==0.22.1 edge-tts==7.3.1 imageio-ffmpeg
.venv\Scripts\python narration.py
.venv\Scripts\python render.py
```

`narration.py` needs internet (edge-tts sends the lines to Microsoft). Both take clip names to do only some. `frames.py` makes a contact sheet to check the text.

`illustration.json` holds the boundaries and clouds drawn in the One-Class SVM and GMM clips. To remake it, run `python fit_illustration.py` with a Python that has scikit-learn and matplotlib. `illustration_variants.json` (the other nu and gamma boundaries) comes from `fit_variants.py` in the same way.

## 3D intro (draft)

`animations/00 Intro/` (56 s): a room, a split-type aircon, one original flat character and the sensor nodes. It is built with Three.js and Remotion in `intro3d/`; its lines are `intro_3d` in `narration.py`. The placements drawn follow the latest ones (ambient node low and left on the wall, airflow node within 0.5 m of the louver), not the older 3 m in other repo documents.

Render again (PowerShell, from `intro3d/`; the first render downloads a headless browser):

```powershell
npm install
```

```powershell
npx remotion render src/index.jsx Intro "../../../animations/00 Intro/intro_3d.mp4" --gl=angle
```

The voice files must be in `intro3d/public/` as `line1.mp3` to `line7.mp3` (copy them from `audio/en-GB-RyanNeural/intro_3d/`).
