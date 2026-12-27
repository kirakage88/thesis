# Explainer clips

Short clips on the study, its four models and the harder terms. The finished files are in [`animations/`](../../animations/) at the repository root. Each is in `animations/<folder>/` with voice (`.mp4`), silent (`_silent.mp4`) and subtitles (`.srt`, also burned into the video).

Numbered like the folders, in viewing order.

| # | Clip | Folder in `animations/` | Length | Shows |
|---|---|---|---|---|
| 00 | [`intro_3d`](../../animations/00%20Intro/intro_3d.mp4) | `00 Intro` | 30 s | 3D intro: the room, the aircon, one character and the sensor nodes |
| 01 | [`ai_and_ml`](../../animations/01%20AI%20and%20Machine%20Learning/ai_and_ml.mp4) | `01 AI and Machine Learning` | 236 s | AI and machine learning, traditional against generative AI (roast chicken analogy from Daniel Bourke's PyTorch course), LLMs and why none is used here, the types of learning |
| 02 | [`term_esp_now`](../../animations/02%20ESP-NOW/term_esp_now.mp4) | `02 ESP-NOW` | 40 s | how the boards send readings |
| 03 | [`sampling`](../../animations/03%20Sampling/sampling.mp4) | `03 Sampling` | 90 s | how healthy and injected units are sampled (the 2026-12-19 plan, not yet in the draft) |
| 04 | [`readings_to_numbers`](../../animations/04%20Readings%20to%20Numbers/readings_to_numbers.mp4) | `04 Readings to Numbers` | 30 s | 60 s trial, six windows, 20 numbers, median score |
| 05 | [`term_z_score`](../../animations/05%20Z-Score/term_z_score.mp4) | `05 Z-Score` | 75 s | how unusual a reading is, and why features are scaled this way for the models |
| 06 | [`isolation_forest`](../../animations/06%20Isolation%20Forest/isolation_forest.mp4) | `06 Isolation Forest` | 150 s | Isolation Forest as random questions, then how the model works, its parameters and its hyperparameters |
| 07 | [`one_class_svm`](../../animations/07%20One-Class%20SVM/one_class_svm.mp4) | `07 One-Class SVM` | 150 s | One-Class SVM as a rope in the school yard, then how the model works, its parameters and its hyperparameters |
| 08 | [`gmm`](../../animations/08%20GMM/gmm.mp4) | `08 GMM` | 150 s | GMM as friend groups in the canteen, then how the model works, its parameters and its hyperparameters |
| 09 | [`autoencoder`](../../animations/09%20Autoencoder/autoencoder.mp4) | `09 Autoencoder` | 150 s | Autoencoder as an artist redrawing from notes, then how the model works, its parameters and its hyperparameters |
| 10 | [`hyperparameter_tuning`](../../animations/10%20Hyperparameter%20Tuning/hyperparameter_tuning.mp4) | `10 Hyperparameter Tuning` | 130 s | grid search for each model and how a setting is chosen |
| 11 | [`term_tpr_fpr`](../../animations/11%20TPR%20and%20FPR/term_tpr_fpr.mp4) | `11 TPR and FPR` | 35 s | catches and false alarms, as a smoke alarm |
| 12 | [`term_auc`](../../animations/12%20AUC/term_auc.mp4) | `12 AUC` | 60 s | AUC as the share of pairs ranked correctly, and as the integral of TPR over FPR |
| 13 | [`cross_validation`](../../animations/13%2020-Fold%20Unit%20Cross-Validation/cross_validation.mp4) | `13 20-Fold Unit Cross-Validation` | 80 s | k-fold, then the 20 unit folds, the line, the false positive rate and the gap |
| 14 | [`term_shapiro_wilk`](../../animations/14%20Shapiro-Wilk/term_shapiro_wilk.mp4) | `14 Shapiro-Wilk` | 60 s | checking whether the changes look normal (reported only, in H1) |
| 15 | [`term_wilcoxon_holm`](../../animations/15%20Wilcoxon%20and%20Holm/term_wilcoxon_holm.mp4) | `15 Wilcoxon and Holm` | 75 s | why Wilcoxon and not a paired t-test, then Holm correction |
| 16 | [`term_bootstrap`](../../animations/16%20Bootstrap/term_bootstrap.mp4) | `16 Bootstrap` | 60 s | redrawing the data to get an uncertainty range, and what 95% does and does not mean |
| 17 | [`h1`](../../animations/17%20H1/h1.mp4) | `17 H1` | 30 s | do the sensor groups react to faults, and does vibration help |
| 18 | [`term_pca`](../../animations/18%20PCA/term_pca.mp4) | `18 PCA` | 85 s | fewer numbers, loadings and their percentages, then photo compression |
| 19 | [`h2`](../../animations/19%20H2/h2.mp4) | `19 H2` | 50 s | the pass rule for a model, why a test can pass while detection fails, and PCA |
| 20 | [`term_pmv`](../../animations/20%20PMV/term_pmv.mp4) | `20 PMV` | 40 s | how warm a room feels, as one number |
| 21 | [`h3_h4`](../../animations/21%20H3%20and%20H4/h3_h4.mp4) | `21 H3 and H4` | 30 s | comfort index, unseen units, room conditions |

All drawings are illustrations, not results. The dots and numbers in the examples are invented. Model settings follow `codes/hypothesis/H2/models/` and the test rules follow `AGENTS.md`, so update a clip if a setting or rule it shows changes (H3 is still pending the adviser's agreement).

Lines and voice are in `narration.py`; pictures in `data_clip.py`, `analogy_clip.py`, `model_clips.py`, `story_clips.py`, `term_clips.py`, `topic_clips.py` (AI and machine learning, sampling and tuning) and `deep_clips.py` (the second half of each model video). Each model video is its analogy followed by that half; `render.py` renders the two into `media/parts/` and joins them.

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

`animations/00 Intro/` (30 s): a room, a split-type aircon, one original flat character and the sensor nodes. It is built with Three.js and Remotion in `intro3d/`; its lines are `intro_3d` in `narration.py`. The placements drawn follow the latest ones (ambient node low and left on the wall, airflow node within 0.5 m of the louver), not the older 3 m in other repo documents.

Render again (PowerShell, from `intro3d/`; the first render downloads a headless browser):

```powershell
npm install
```

```powershell
npx remotion render src/index.jsx Intro "../../../animations/00 Intro/intro_3d.mp4" --gl=angle
```

The voice files must be in `intro3d/public/` as `line1.mp3` to `line6.mp3` (copy them from `audio/en-GB-RyanNeural/intro_3d/`).
