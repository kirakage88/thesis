"""Shared look and timing of the clips: each line lasts as long as its voice, burned-in subtitle, illustration label."""
import json
import textwrap

import av
import numpy as np
from manim import *

from narration import CLIPS, SLOT, audio_path, timing_path

config.background_color = "#10151f"
FONT = "Segoe UI"
INK, MUTED = "#eef2f8", "#8d9ab0"
BLUE, ORANGE, GREEN = "#5ab0ff", "#ffa23a", "#5fd39a"


def voice_length(path):
    with av.open(str(path)) as sound:
        return sound.duration / av.time_base


def words(text, size=28, color=INK, **kwargs):
    # Pango spaces letters badly at small sizes, so set large and scale down.
    return Text(text, font=FONT, font_size=96, color=color, **kwargs).scale(size / 96)


def random_cuts(points, target, rng):
    """Isolation Forest path of one point: random feature, random split, until it is alone.

    Returns the cuts as (axis, value, low corner, high corner of the box that was cut).
    """
    inside = np.ones(len(points), bool)
    low, high = np.zeros(2), np.ones(2)
    cuts = []
    while inside.sum() > 1:
        axis = rng.integers(2)
        values = points[inside, axis]
        value = rng.uniform(values.min(), values.max())
        cuts.append((int(axis), value, low.copy(), high.copy()))
        if points[target, axis] <= value:
            inside &= points[:, axis] <= value
            high[axis] = value
        else:
            inside &= points[:, axis] > value
            low[axis] = value
    return cuts


class Clip(Scene):
    clip = ""
    paced = True  # True: each line lasts as long as its voice plus a short pause, not a fixed slot

    def construct(self):
        self.subtitle = None
        self.add(words("Illustration, not real data", 20, MUTED).to_corner(UR, buff=0.3))
        starts = [0.0]
        steps = list(self.steps())
        steps += [lambda: None] * (len(CLIPS[self.clip]) - len(steps))  # extra lines hold the picture
        for number, step in enumerate(steps, 1):
            self.start_line(number)
            step()
            if self.paced:
                end = max(starts[-1] + voice_length(audio_path(self.clip, number)) + 0.3, self.time_now())
            else:
                end = number * SLOT
            starts.append(end)
            left = end - self.time_now()
            if left < -0.05:
                raise ValueError(f"{self.clip} line {number} runs {-left:.2f} s over its slot")
            if left > 0.02:
                self.wait(left)
            starts[-1] = self.time_now() if self.paced else end
        if self.paced:
            timing_path(self.clip).write_text(json.dumps(starts))

    def time_now(self):
        return self.renderer.time

    def start_line(self, number):
        if self.subtitle:
            self.remove(self.subtitle)
        rows = textwrap.wrap(CLIPS[self.clip][number - 1], 62)
        text = VGroup(*[words(r, 32 if len(rows) == 1 else 26) for r in rows]).arrange(DOWN, buff=0.1)
        band = BackgroundRectangle(text, color=BLACK, fill_opacity=0.75, buff=0.14)
        self.subtitle = VGroup(band, text).move_to(DOWN * (3.45 if len(rows) == 1 else 3.5)).set_z_index(10)
        self.add(self.subtitle)
        self.add_sound(str(audio_path(self.clip, number)))

    def clear_stage(self, *keep):
        """Fade out everything except the label (first added), the subtitle and `keep`."""
        gone = [m for m in self.mobjects[1:] if m is not self.subtitle and m not in keep]
        if gone:
            self.play(*[FadeOut(m) for m in gone], run_time=0.4)


def aircon():
    body = RoundedRectangle(width=5, height=1.6, corner_radius=0.3, color=INK, stroke_width=5)
    vent = RoundedRectangle(width=4.3, height=0.28, corner_radius=0.1, color=MUTED).shift(DOWN * 0.45)
    light = Dot(radius=0.07, color=GREEN).move_to([1.9, 0.25, 0])
    air = VGroup(*[
        CubicBezier([x, -0.95, 0], [x - 0.15, -1.4, 0], [x + 0.25, -1.6, 0], [x, -2.05, 0], color=BLUE)
        for x in (-1.5, -0.5, 0.5, 1.5)
    ])
    return VGroup(body, vent, light, air)
