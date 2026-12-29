"""Join every rendered clip, in viewing order, into animations/all_clips.mp4 (with .srt and chapters).

python compile.py
"""
import re

import imageio_ffmpeg

from narration import FOLDERS
from render import HERE, ffmpeg

OUT = HERE.parent.parent / "animations"


def stamp(seconds):
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def seconds(text):
    h, m, s = text.replace(",", ".").split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def main():
    videos = [next(v for v in sorted((OUT / folder).glob("*.mp4")) if not v.stem.endswith("_silent"))
              for folder in FOLDERS.values()]
    start, chapters, cues = 0.0, [";FFMETADATA1"], []
    for video in videos:
        reader = imageio_ffmpeg.read_frames(str(video))
        length = next(reader)["duration"]
        reader.close()
        chapters += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={round(start * 1000)}",
                     f"END={round((start + length) * 1000)}", f"title={video.parent.name}"]
        for a, b, text in re.findall(r"(\S+) --> (\S+)\n(.+?)(?:\n\n|\n?\Z)",
                                     video.with_suffix(".srt").read_text(encoding="utf-8"), re.S):
            cues.append(f"{len(cues) + 1}\n{stamp(start + seconds(a))} --> {stamp(start + seconds(b))}\n{text}\n")
        start += length

    meta = HERE / "output" / "chapters.txt"
    meta.parent.mkdir(exist_ok=True)
    meta.write_text("\n".join(chapters) + "\n", encoding="utf-8")
    # re-encoded, because the Remotion intro and the manim clips do not share codec settings
    parts = "".join(f"[{i}:v]scale=1920:1080,setsar=1,fps=30,format=yuv420p[v{i}];"
                    f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{i}];" for i in range(len(videos)))
    joined = "".join(f"[v{i}][a{i}]" for i in range(len(videos)))
    inputs = [arg for video in videos for arg in ("-i", video)]
    ffmpeg(*inputs, "-i", meta, "-filter_complex", f"{parts}{joined}concat=n={len(videos)}:v=1:a=1[v][a]",
           "-map", "[v]", "-map", "[a]", "-map_metadata", len(videos), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT / "all_clips.mp4")
    (OUT / "all_clips.srt").write_text("\n".join(cues), encoding="utf-8")
    print(f"{len(videos)} clips, {int(start // 60)} min {int(start % 60)} s, {len(cues)} subtitles")


if __name__ == "__main__":
    main()
