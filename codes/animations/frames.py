"""Contact sheet of a rendered clip, to check for overlapping text.

    python frames.py video.mp4 sheet.png 4.7 9.7 14.7
"""
import sys

import av
from PIL import Image, ImageDraw

video, sheet, *times = sys.argv[1:]
times = [float(t) for t in times]
frames = []
with av.open(video) as container:
    for frame in container.decode(video=0):
        if len(frames) < len(times) and frame.time >= times[len(frames)]:
            image = frame.to_image().resize((854, 480))
            ImageDraw.Draw(image).text((6, 6), f"{times[len(frames)]} s", fill="white")
            frames.append(image)
page = Image.new("RGB", (1712, 484 * ((len(frames) + 1) // 2)), "white")
for i, image in enumerate(frames):
    page.paste(image, (858 * (i % 2), 484 * (i // 2)))
page.save(sheet)
