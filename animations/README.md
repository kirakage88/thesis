# Explainer clips

Short clips on the study, its four models and the harder terms. Each is in `output/<folder>/` with voice (`.mp4`), silent (`_silent.mp4`) and subtitles (`.srt`, also burned into the video).

Listed in the order they were first made; later additions to a clip keep its number.

| # | Clip | Folder in `output/` | Length | Shows |
|---|---|---|---|---|
| 1 | [`isolation_forest_data`](output/isolation_forest/isolation_forest_data.mp4) | `isolation_forest` | 30 s | Isolation Forest on study-like dots |
| 2 | [`isolation_forest_analogy`](output/isolation_forest/isolation_forest_analogy.mp4) | `isolation_forest` | 30 s | Isolation Forest as random questions |
| 3 | [`one_class_svm_data`](output/one_class_svm/one_class_svm_data.mp4) | `one_class_svm` | 30 s | One-Class SVM on study-like dots |
| 4 | [`one_class_svm_analogy`](output/one_class_svm/one_class_svm_analogy.mp4) | `one_class_svm` | 30 s | One-Class SVM as a rope in the school yard |
| 5 | [`gmm_data`](output/gmm/gmm_data.mp4) | `gmm` | 30 s | GMM on study-like dots |
| 6 | [`gmm_analogy`](output/gmm/gmm_analogy.mp4) | `gmm` | 30 s | GMM as friend groups in the canteen |
| 7 | [`autoencoder_data`](output/autoencoder/autoencoder_data.mp4) | `autoencoder` | 30 s | Autoencoder on study-like dots |
| 8 | [`autoencoder_analogy`](output/autoencoder/autoencoder_analogy.mp4) | `autoencoder` | 30 s | Autoencoder as an artist redrawing from notes |
| 9 | [`readings_to_numbers`](output/readings_to_numbers/readings_to_numbers.mp4) | `readings_to_numbers` | 30 s | 60 s trial, six windows, 20 numbers, median score |
| 10 | [`leave_one_unit_out`](output/leave_one_unit_out/leave_one_unit_out.mp4) | `leave_one_unit_out` | 80 s | where the line goes, and why false alarms need a loop inside a loop |
| 11 | [`h1`](output/h1/h1.mp4) | `h1` | 30 s | do the sensor groups react to faults, and does vibration help |
| 12 | [`h2`](output/h2/h2.mp4) | `h2` | 50 s | the pass rule for a model, why a test can pass while detection fails, and PCA |
| 13 | [`h3_h4`](output/h3_h4/h3_h4.mp4) | `h3_h4` | 30 s | comfort index, unseen units, room conditions |
| 14 | [`term_auc`](output/terms/auc/term_auc.mp4) | `terms/auc` | 60 s | AUC as the share of pairs ranked correctly, and as the integral of TPR over FPR |
| 15 | [`term_tpr_fpr`](output/terms/tpr_fpr/term_tpr_fpr.mp4) | `terms/tpr_fpr` | 35 s | catches and false alarms, as a smoke alarm |
| 16 | [`term_wilcoxon_holm`](output/terms/wilcoxon_holm/term_wilcoxon_holm.mp4) | `terms/wilcoxon_holm` | 75 s | why Wilcoxon and not a paired t-test, then Holm correction |
| 17 | [`term_bootstrap`](output/terms/bootstrap/term_bootstrap.mp4) | `terms/bootstrap` | 60 s | redrawing the data to get an uncertainty range, and what 95% does and does not mean |
| 18 | [`term_pca`](output/terms/pca/term_pca.mp4) | `terms/pca` | 85 s | fewer numbers, loadings and their percentages, then photo compression |
| 19 | [`term_pmv`](output/terms/pmv/term_pmv.mp4) | `terms/pmv` | 40 s | how warm a room feels, as one number |
| 20 | [`term_z_score`](output/terms/z_score/term_z_score.mp4) | `terms/z_score` | 35 s | how unusual a reading is |
| 21 | [`term_esp_now`](output/terms/esp_now/term_esp_now.mp4) | `terms/esp_now` | 40 s | how the boards send readings |
| 22 | [`term_shapiro_wilk`](output/terms/shapiro_wilk/term_shapiro_wilk.mp4) | `terms/shapiro_wilk` | 60 s | checking whether the changes look normal (reported only, in H1) |
| 23 | [`intro_3d`](output/intro_3d/intro_3d.mp4) | `intro_3d` | 30 s | 3D intro: the room, the aircon, one character and the sensor nodes |

All drawings are illustrations, not results. The dots and numbers in the examples are invented. Model settings follow `codes/hypothesis/H2/models/` and the test rules follow `AGENTS.md`, so update a clip if a setting or rule it shows changes (H3 is still pending the adviser's agreement).

Lines and voice are in `narration.py`; pictures in `data_clip.py`, `analogy_clip.py`, `model_clips.py`, `story_clips.py` and `term_clips.py`.

Render again, from this folder (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install manim==0.22.1 edge-tts==7.3.1 imageio-ffmpeg
.venv\Scripts\python narration.py
.venv\Scripts\python render.py
```

`narration.py` needs internet (edge-tts sends the lines to Microsoft). `render.py` takes clip names to render only some. `frames.py` makes a contact sheet to check the text.

`illustration.json` holds the boundaries and clouds drawn in the One-Class SVM and GMM clips. To remake it, run `python fit_illustration.py` with a Python that has scikit-learn and matplotlib.

## 3D intro (draft)

`output/intro_3d/` (30 s): a room, a split-type aircon, one original flat character and the sensor nodes. It is built with Three.js and Remotion in `intro3d/`; its lines are `intro_3d` in `narration.py`. The placements drawn follow the latest ones (ambient node low and left on the wall, airflow node within 0.5 m of the louver), not the older 3 m in other repo documents.

Render again (PowerShell, from `intro3d/`; the first render downloads a headless browser):

```powershell
npm install
```

```powershell
npx remotion render src/index.jsx Intro ../output/intro_3d/intro_3d.mp4 --gl=angle
```

The voice files must be in `intro3d/public/` as `line1.mp3` to `line6.mp3` (copy them from `audio/en-GB-RyanNeural/intro_3d/`).
