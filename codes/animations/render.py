"""Render clips and export each to animations/<NN title>/ with voice, silent, and with its .srt.
A model's analogy and data halves are joined into one video.

    python render.py                  all of them
    python render.py gmm_data         only the clips named
    python render.py --draft ...      low quality, no export, to check quickly
"""
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

from narration import CLIPS, MODELS, PARTS, output_dir, write_srt

HERE = Path(__file__).resolve().parent
SCENES = {
    "isolation_forest_data": ("deep_clips", "IForestDeep"),
    "isolation_forest_analogy": ("analogy_clip", "AnalogyClip"),
    "one_class_svm_data": ("deep_clips", "OcsvmDeep"),
    "one_class_svm_analogy": ("model_clips", "OcsvmAnalogy"),
    "gmm_data": ("deep_clips", "GmmDeep"),
    "gmm_analogy": ("model_clips", "GmmAnalogy"),
    "autoencoder_data": ("deep_clips", "AutoencoderDeep"),
    "autoencoder_analogy": ("model_clips", "AutoencoderAnalogy"),
    "readings_to_numbers": ("story_clips", "ReadingsToNumbers"),
    "cross_validation": ("story_clips", "CrossValidation"),
    "h1": ("story_clips", "H1"),
    "h2": ("story_clips", "H2"),
    "h3_h4": ("story_clips", "H3H4"),
    "term_auc": ("term_clips", "Auc"),
    "term_tpr_fpr": ("term_clips", "TprFpr"),
    "term_wilcoxon_holm": ("term_clips", "WilcoxonHolm"),
    "term_shapiro_wilk": ("term_clips", "ShapiroWilk"),
    "term_bootstrap": ("term_clips", "Bootstrap"),
    "term_pca": ("term_clips", "Pca"),
    "term_pmv": ("term_clips", "Pmv"),
    "term_z_score": ("term_clips", "ZScore"),
    "term_esp_now": ("term_clips", "EspNow"),
    "ai_and_ml": ("topic_clips", "AiAndMl"),
    "sampling": ("topic_clips", "Sampling"),
    "hyperparameter_tuning": ("topic_clips", "Tuning"),
    "blocked_return": ("fault_clips", "BlockedReturn"),
    "reduced_fan": ("fault_clips", "ReducedFan"),
    "weight_imbalance": ("vibration_clip", "WeightImbalance"),
    "vibration_features": ("vibration_clip", "VibrationFeatures"),
}


def ffmpeg(*args):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", *map(str, args)], check=True)


def silent_copy(video):
    ffmpeg("-i", video, "-c:v", "copy", "-an", video.with_name(f"{video.stem}_silent.mp4"))


def join(model):
    """One video per model: the analogy, then how the model works."""
    halves = [PARTS / f"{model}_{kind}.mp4" for kind in ("analogy", "data")]
    if not all(half.exists() for half in halves):
        print("not joined, a half is missing:", model)
        return
    out = output_dir(model) / f"{model}.mp4"
    ffmpeg("-i", halves[0], "-i", halves[1], "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]",
           "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", out)
    silent_copy(out)
    write_srt(model)
    print("joined", out.name, flush=True)


def main(args):
    draft = "--draft" in args
    names = [a for a in args if a != "--draft"] or list(CLIPS)
    for name in names:
        module, scene = SCENES[name]
        quality, folder = (["-ql"], "480p15") if draft else (["-qh", "--fps", "30"], "1080p30")
        done = subprocess.run([sys.executable, "-m", "manim", *quality, "--disable_caching", "--media_dir", f"media/{name}",  # one cache per clip, so renders can run side by side
                               f"{module}.py", scene], cwd=HERE, capture_output=True, text=True, errors="replace")
        if done.returncode:
            raise SystemExit(f"{name} failed:\n{done.stdout[-3000:]}\n{done.stderr[-3000:]}")
        video = HERE / "media" / name / "videos" / module / folder / f"{scene}.mp4"
        print("rendered", name, video.relative_to(HERE), flush=True)
        if draft:
            continue
        out = output_dir(name) / f"{name}.mp4"
        shutil.copy(video, out)
        write_srt(name)
        if not name.endswith(("_data", "_analogy")):
            silent_copy(out)
    if not draft:
        for model in MODELS:
            if any(name.startswith(model + "_") for name in names):
                join(model)


if __name__ == "__main__":
    main(sys.argv[1:])
