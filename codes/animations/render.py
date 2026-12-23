"""Render clips and export each to output/<topic>/ with voice, silent, and with its .srt.

    python render.py                  all of them
    python render.py gmm_data         only the clips named
    python render.py --draft ...      low quality, no export, to check quickly
"""
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg

from narration import CLIPS, output_dir, write_srt

HERE = Path(__file__).resolve().parent
SCENES = {
    "isolation_forest_data": ("data_clip", "DataClip"),
    "isolation_forest_analogy": ("analogy_clip", "AnalogyClip"),
    "one_class_svm_data": ("model_clips", "OcsvmData"),
    "one_class_svm_analogy": ("model_clips", "OcsvmAnalogy"),
    "gmm_data": ("model_clips", "GmmData"),
    "gmm_analogy": ("model_clips", "GmmAnalogy"),
    "autoencoder_data": ("model_clips", "AutoencoderData"),
    "autoencoder_analogy": ("model_clips", "AutoencoderAnalogy"),
    "readings_to_numbers": ("story_clips", "ReadingsToNumbers"),
    "leave_one_unit_out": ("story_clips", "LeaveOneUnitOut"),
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
}


def main(args):
    draft = "--draft" in args
    names = [a for a in args if a != "--draft"] or list(CLIPS)
    for name in names:
        module, scene = SCENES[name]
        quality, folder = (["-ql"], "480p15") if draft else (["-qh", "--fps", "30"], "1080p30")
        done = subprocess.run([sys.executable, "-m", "manim", *quality, "--disable_caching", "--media_dir", "media",
                               f"{module}.py", scene], cwd=HERE, capture_output=True, text=True, errors="replace")
        if done.returncode:
            raise SystemExit(f"{name} failed:\n{done.stdout[-3000:]}\n{done.stderr[-3000:]}")
        video = HERE / "media" / "videos" / module / folder / f"{scene}.mp4"
        print("rendered", name, video.relative_to(HERE), flush=True)
        if draft:
            continue
        out = output_dir(name) / f"{name}.mp4"
        shutil.copy(video, out)
        subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-y", "-i", str(out), "-c:v", "copy",
                        "-an", str(out.with_name(f"{name}_silent.mp4"))], check=True)
        write_srt(name)


if __name__ == "__main__":
    main(sys.argv[1:])
