"""One-Class SVM, GMM and Autoencoder clips; same style, timing and endings as the Isolation Forest ones.

The boundaries and clouds come from illustration.json (fit_illustration.py): invented dots, not results.
The autoencoder numbers are drawn by hand; only the layer sizes are those of the real model.
"""
import json
from pathlib import Path

import numpy as np
from manim import *

from analogy_clip import ODD, AnalogyClip
from common import *
from data_clip import DataClip

DATA = json.loads((Path(__file__).resolve().parent / "illustration.json").read_text())
RED = "#ff6b6b"


def side(text, color=INK, y=1.0, size=22):
    """A note in the margin right of the plot; use \\n to keep it narrow."""
    return words(text, size, color, line_spacing=0.8).move_to([5.75, y, 0])


def clouds(entry, place):
    """Three soft ellipses per GMM component."""
    group = VGroup()
    angles = np.linspace(0, TAU, 80)
    circle = np.c_[np.cos(angles), np.sin(angles)]
    for mean, cov in zip(entry["means"], entry["covariances"]):
        root = np.linalg.cholesky(np.array(cov))
        for sigmas in (2.6, 1.8, 1.0):
            ring = VMobject(color=GREEN, stroke_width=1.5, fill_opacity=0.11)
            ring.set_points_as_corners([place(p) for p in mean + sigmas * circle @ root.T])
            group.add(ring)
    return group


def rope(loop, place, color=GREEN):
    return VMobject(color=color, stroke_width=5).set_points_as_corners([place(p) for p in loop])


def inside(point, loop):
    hit = False
    for (x1, y1), (x2, y2) in zip(loop, loop[1:] + loop[:1]):
        if (y1 > point[1]) != (y2 > point[1]) and point[0] < x1 + (point[1] - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


# ---- study-like data ----------------------------------------------------------
class DotsClip(DataClip):
    """Study-like dots: scenes 1-3 and 6 are shared; a model supplies scenes 4 and 5."""
    entry, new_point = "", (0.82, 0.83)

    def steps(self):
        self.model = DATA[self.entry]
        self.points = np.vstack([self.model["points"], self.new_point])
        self.new = len(self.points) - 1
        return [self.looks_fine, self.to_dots, self.healthy_only, self.learn, self.unusual, self.verdict]


class OcsvmData(DotsClip):
    clip, entry = "one_class_svm_data", "ocsvm_data"

    def learn(self):
        self.play(FadeOut(self.note), run_time=0.3)
        self.loop = self.model["loops"][0]
        boundary = rope(self.loop, self.place)
        self.play(Create(boundary), run_time=2.6)
        self.label = side("the model’s\nboundary", GREEN, 1.4, 26)
        few = side("a few healthy\ndots may stay\noutside it", MUTED, 0.0)
        self.play(FadeIn(self.label), FadeIn(few), run_time=0.5)
        self.few = few

    def unusual(self):
        new = self.points[self.new]
        near = min(self.loop, key=lambda p: np.hypot(*(np.array(p) - new)))
        gap = DashedLine(self.place(near), self.new_dot.get_center(), color=ORANGE)
        self.play(FadeOut(self.few), Create(gap), run_time=0.9)
        score = side("score: how far\noutside", ORANGE, -0.1)
        self.play(FadeIn(score), Flash(self.new_dot, color=ORANGE), run_time=0.8)


class GmmData(DotsClip):
    clip, entry, new_point = "gmm_data", "gmm_data", (0.86, 0.22)

    def learn(self):
        self.play(FadeOut(self.note), run_time=0.3)
        self.soft = clouds(self.model, self.place).set_z_index(-1)
        self.play(LaggedStart(*[FadeIn(r) for r in self.soft], lag_ratio=0.25), run_time=2.6)
        self.label = side("soft clouds\n(Gaussians)", GREEN, 1.4, 26)
        self.pick = side("the data picks\nhow many:\n1 to 5", MUTED, 0.0)
        self.play(FadeIn(self.label), FadeIn(self.pick), run_time=0.5)

    def unusual(self):
        ring = Circle(radius=0.3, color=INK).move_to(self.place(self.model["means"][0]))
        thick = words("thick here", 22).next_to(ring, DOWN, buff=0.7)
        self.play(FadeOut(self.pick), Create(ring), FadeIn(thick), run_time=0.8)
        thin = words("thin here", 22, ORANGE).next_to(self.new_dot, DOWN, buff=0.2)
        self.play(FadeIn(thin), Flash(self.new_dot, color=ORANGE), run_time=0.8)
        score = side("score: how thin\nthe clouds are", ORANGE, -0.1)
        self.play(FadeIn(score), run_time=0.5)


HEALTHY_BARS = np.array([.55, .62, .40, .70, .48, .52, .66, .35, .58, .45, .72, .50, .38, .60, .55, .42, .68, .47, .53, .60])
NEW_BARS = HEALTHY_BARS.copy()
NEW_BARS[[3, 4, 11, 12, 13]] = [.20, .95, .98, .90, .15]


def bars(values, x, color):
    """20 horizontal bars, one per feature, centred on x."""
    group = VGroup()
    for i, v in enumerate(values):
        bar = Rectangle(width=1.5 * v, height=0.16, color=color, fill_opacity=0.9, stroke_width=0)
        bar.move_to([x - 0.75 + 0.75 * v, 2.55 - 0.245 * i, 0])
        group.add(bar)
    return group


def network():
    """Layer sizes of codes/hypothesis/H2/models/autoencoder.py: 20-12-6-12-20."""
    columns = []
    for x, n in zip((-2.6, -1.3, 0, 1.3, 2.6), (20, 12, 6, 12, 20)):
        columns.append([np.array([x, 0.2 + (n - 1) * 0.12 - 0.24 * i, 0]) for i in range(n)])
    links = VGroup(*[Line(a, b, stroke_width=0.5, color=MUTED, stroke_opacity=0.25)
                     for left, right in zip(columns, columns[1:]) for a in left for b in right])
    nodes = VGroup(*[Dot(p, radius=0.06, color=GREEN if len(c) == 6 else INK) for c in columns for p in c])
    return VGroup(links, nodes)


class AutoencoderData(DataClip):
    clip = "autoencoder_data"
    trial_text = "one 60 s trial = six pieces of 10 s; its score is their median (middle value)"

    def steps(self):
        return [self.looks_fine, self.to_numbers, self.healthy_only, self.rebuild, self.bad, self.verdict]

    def to_numbers(self):
        self.clear_stage()
        xs = np.linspace(-5.4, 0.6, 200)
        wave = 0.35 * np.sin(2.3 * xs) + 0.15 * np.sin(7.1 * xs)
        signal = VMobject(color=BLUE).set_points_as_corners([[x, 0.4 + y, 0] for x, y in zip(xs, wave)])
        box = Rectangle(width=1.0, height=1.5, color=INK).move_to([0.1, 0.4, 0])
        tag = words("10 s", 24).next_to(box, UP, buff=0.15)
        self.play(Create(signal), run_time=1.0)
        self.play(Create(box), FadeIn(tag), run_time=0.5)
        numbers = bars(HEALTHY_BARS, 4.0, BLUE)
        name = words("20 numbers", 26, BLUE).next_to(numbers, LEFT, buff=0.5).shift(DOWN * 1.8)
        self.play(TransformFromCopy(box, numbers), FadeIn(name), run_time=1.4)

    def healthy_only(self):
        self.clear_stage()
        note = words("healthy units only", 30, BLUE).move_to(UP * 3.1)
        stacks = VGroup(*[bars(np.clip(HEALTHY_BARS + np.random.default_rng(k).normal(0, 0.05, 20), 0.05, 1), x, BLUE)
                          for k, x in enumerate((-3.6, -1.2, 1.2, 3.6))])
        self.play(FadeIn(note), run_time=0.4)
        self.play(LaggedStart(*[FadeIn(s, shift=UP * 0.2) for s in stacks], lag_ratio=0.4), run_time=2.2)

    def rebuild(self):
        self.clear_stage()
        self.net = network()
        self.given = bars(HEALTHY_BARS, -4.4, BLUE)
        output = np.clip(HEALTHY_BARS + np.random.default_rng(9).normal(0, 0.025, 20), 0.05, 1)
        self.output = bars(output, 4.4, GREEN)
        self.tags = VGroup(words("20 in", 24, MUTED).move_to([-4.4, -2.7, 0]),
                           words("squeezed to 6", 24, GREEN).move_to([0, -2.7, 0]),
                           words("20 rebuilt", 24, MUTED).move_to([4.4, -2.7, 0]))
        self.play(FadeIn(self.given), FadeIn(self.tags[0]), run_time=0.5)
        self.play(FadeIn(self.net), FadeIn(self.tags[1]), run_time=1.2)
        self.play(TransformFromCopy(self.given, self.output), FadeIn(self.tags[2]), run_time=1.4)
        good = words("close: small error", 26, GREEN).move_to(UP * 3.15)
        self.play(FadeIn(good), run_time=0.4)
        self.good = good

    def bad(self):
        self.play(FadeOut(self.good), Transform(self.given, bars(NEW_BARS, -4.4, ORANGE)), run_time=0.8)
        gaps = VGroup(*[SurroundingRectangle(VGroup(self.output[i], bars(NEW_BARS, 4.4, ORANGE)[i]),
                                             color=RED, buff=0.03, stroke_width=3)
                        for i in np.flatnonzero(np.abs(NEW_BARS - HEALTHY_BARS) > 0.1)])
        wanted = bars(NEW_BARS, 4.4, ORANGE).set_fill(opacity=0).set_stroke(ORANGE, 2)
        self.play(FadeIn(wanted), run_time=0.6)
        worse = words("far apart: big error", 26, RED).move_to(UP * 3.15)
        self.play(Create(gaps), FadeIn(worse), run_time=1.2)


# ---- analogies ----------------------------------------------------------------
class GroundClip(AnalogyClip):
    """Classmates as dots on the ground, for the rope and canteen analogies."""
    entry, ground_name, odd_at = "", "", (0.86, 0.85)

    def steps(self):
        rng = np.random.default_rng(7)
        self.heights = rng.uniform(155, 172, 18)
        self.bags = rng.uniform(2, 6, 18)
        self.heights[ODD], self.bags[ODD] = 193, 11
        self.model = DATA[self.entry]
        self.spots = list(self.model["points"])
        self.spots.insert(ODD, list(self.odd_at))
        return [self.odd_one, self.to_ground, self.third, self.fourth, self.fifth, self.same_way]

    def spot(self, p):
        return np.array([-4.6 + 9.2 * p[0], -2.45 + 5.3 * p[1], 0])

    def to_ground(self):
        self.dots = VGroup(*[Dot(self.spot(p), radius=0.13, color=ORANGE if i == ODD else BLUE)
                             for i, p in enumerate(self.spots)])
        ground = Rectangle(width=10.4, height=5.9, color=MUTED, stroke_width=2).move_to([0, 0.2, 0])
        name = words(self.ground_name, 24, MUTED).next_to(ground, UP, buff=0.1)
        self.play(FadeIn(ground, name), *[ReplacementTransform(p, d) for p, d in zip(self.people, self.dots)],
                  run_time=1.8)


class OcsvmAnalogy(GroundClip):
    clip, entry, ground_name = "one_class_svm_analogy", "ocsvm_analogy", "school yard, seen from above"
    pairs = (("classmate", "10 s of aircon readings"),
             ("the rope", "the model’s boundary"),
             ("far outside", "unusual, so check that unit"))

    def third(self):
        centre = np.mean(self.model["points"], axis=0)
        self.loop = self.model["loops"][0]
        angles = [np.arctan2(*(np.array(p) - centre)[::-1]) for p in self.loop]
        radius = max(np.hypot(*(np.array(p) - centre)) for p in self.loop)
        self.loose = [centre + radius * np.array([np.cos(a), np.sin(a) * 0.8]) for a in angles]
        self.band = rope(self.loose, self.spot)
        self.play(Create(self.band), run_time=2.4)

    def fourth(self):
        self.play(Transform(self.band, rope(self.loop, self.spot)), run_time=1.8)
        out = [i for i, p in enumerate(self.spots) if i != ODD and not inside(p, self.loop)]
        self.play(*[Indicate(self.dots[i], color=INK, scale_factor=1.8) for i in out], run_time=1.4)

    def fifth(self):
        near = min(self.loop, key=lambda p: np.hypot(*(np.array(p) - self.odd_at)))
        gap = DashedLine(self.spot(near), self.spot(self.odd_at), color=ORANGE)
        self.play(Create(gap), run_time=1.0)
        tag = words("far outside", 26, ORANGE).next_to(self.dots[ODD], UP, buff=0.2)
        self.play(FadeIn(tag), Flash(self.dots[ODD], color=ORANGE, flash_radius=0.4), run_time=0.9)


class GmmAnalogy(GroundClip):
    clip, entry, ground_name = "gmm_analogy", "gmm_analogy", "canteen, seen from above"
    odd_at = (0.90, 0.88)
    pairs = (("classmate", "10 s of aircon readings"),
             ("friend group", "a usual way of running"),
             ("far from all groups", "unusual, so check that unit"))

    def third(self):
        means = np.array(self.model["means"])
        groups = [[] for _ in means]
        for i, p in enumerate(self.spots):
            if i != ODD:
                groups[np.argmin(((means - p) ** 2).sum(1))].append(self.dots[i])
        for group in groups:
            self.play(*[Indicate(d, color=INK, scale_factor=1.6) for d in group], run_time=0.9)

    def fourth(self):
        self.soft = clouds(self.model, self.spot).set_z_index(-1)
        self.play(LaggedStart(*[FadeIn(r) for r in self.soft], lag_ratio=0.15), run_time=2.4)

    def fifth(self):
        links = VGroup(*[DashedLine(self.dots[ODD].get_center(), self.spot(m), color=ORANGE, stroke_width=3)
                         for m in self.model["means"]])
        self.play(Create(links), run_time=1.4)
        self.play(Flash(self.dots[ODD], color=ORANGE, flash_radius=0.4), run_time=0.8)


def face(glasses=False, smile=True, hair=0, hat=False, color=BLUE):
    head = Circle(radius=0.55, color=color, stroke_width=5)
    eyes = VGroup(*[Dot([x, 0.1, 0], radius=0.055, color=color) for x in (-0.2, 0.2)])
    mouth = ArcBetweenPoints([-0.22, -0.2, 0], [0.22, -0.2, 0], angle=(1 if smile else 0.15) * PI / 2, color=color)
    parts = VGroup(head, eyes, mouth)
    top = (Arc(radius=0.62, start_angle=PI * 0.2, angle=PI * 0.6, color=color, stroke_width=12) if hair == 0
           else VGroup(*[Line([x, 0.5, 0], [x * 1.25, 0.72, 0], color=color) for x in (-0.3, -0.1, 0.1, 0.3)]))
    if not hat:
        parts.add(top)
    else:
        parts.add(Rectangle(width=0.7, height=0.75, color=color, fill_opacity=1).move_to([0, 0.88, 0]),
                  Line([-0.65, 0.5, 0], [0.65, 0.5, 0], color=color, stroke_width=10))
    if glasses:
        parts.add(Circle(radius=0.15, color=INK, stroke_width=3).move_to([-0.2, 0.1, 0]),
                  Circle(radius=0.15, color=INK, stroke_width=3).move_to([0.2, 0.1, 0]),
                  Line([-0.05, 0.1, 0], [0.05, 0.1, 0], color=INK))
    return parts


class AutoencoderAnalogy(AnalogyClip):
    clip = "autoencoder_analogy"
    pairs = (("classmate’s face", "10 s of aircon readings"),
             ("a few short notes", "6 numbers"),
             ("comes out wrong", "unusual, so check that unit"))

    def steps(self):
        return [self.who, self.practise, self.to_notes, self.redraw, self.wrong, self.same_way]

    def who(self):
        row = VGroup(face(), face(True), face(smile=False, hair=1), face(hat=True, color=ORANGE), face(True, hair=1))
        row.arrange(RIGHT, buff=0.9, aligned_edge=DOWN).shift(UP * 0.4)
        self.play(LaggedStart(*[FadeIn(f) for f in row], lag_ratio=0.25), run_time=1.8)
        self.wait(0.6)
        self.play(Indicate(row[3], color=ORANGE), run_time=1.1)

    def practise(self):
        self.clear_stage()
        usual = VGroup(face(), face(True), face(smile=False, hair=1), face(True, hair=1), face(hair=1), face(True, False))
        usual.arrange_in_grid(rows=2, cols=3, buff=0.8).shift(UP * 0.4)
        note = words("usual classmates only", 28, BLUE).move_to(UP * 3.0)
        self.play(FadeIn(note), run_time=0.4)
        self.play(LaggedStart(*[Create(f) for f in usual], lag_ratio=0.3), run_time=2.8)

    def card(self, lines):
        text = VGroup(*[words(t, 28) for t in lines]).arrange(DOWN, buff=0.22)
        return VGroup(RoundedRectangle(width=3.2, height=2.3, corner_radius=0.2, color=GREEN), text)

    def to_notes(self):
        self.clear_stage()
        self.original = face(True).scale(1.3).move_to([-4.3, 0.4, 0])
        self.notes = self.card(["round head", "glasses", "smiles"]).move_to([0, 0.4, 0])
        self.heads = VGroup(words("face", 24, MUTED).move_to([-4.3, 2.3, 0]),
                            words("short notes", 24, GREEN).move_to([0, 2.3, 0]),
                            words("drawn from the notes", 24, MUTED).move_to([4.3, 2.3, 0]))
        self.play(FadeIn(self.original, self.heads[0]), run_time=0.7)
        self.play(TransformFromCopy(self.original, self.notes), FadeIn(self.heads[1]), run_time=1.5)

    def redraw(self):
        self.copy = face(True, color=GREEN).scale(1.3).move_to([4.3, 0.4, 0])
        self.play(TransformFromCopy(self.notes, self.copy), FadeIn(self.heads[2]), run_time=1.8)
        self.same = words("looks the same", 28, GREEN).move_to(DOWN * 1.8)
        self.play(FadeIn(self.same), run_time=0.5)

    def wrong(self):
        hatted = face(hat=True, color=ORANGE).scale(1.3).move_to([-4.3, 0.55, 0])
        notes = self.card(["round head", "no glasses", "smiles"]).move_to([0, 0.4, 0])
        self.play(FadeOut(self.same, self.copy), Transform(self.original, hatted), Transform(self.notes, notes),
                  run_time=1.0)
        copy = face(color=GREEN).scale(1.3).move_to([4.3, 0.4, 0])
        self.play(TransformFromCopy(self.notes, copy), run_time=1.2)
        box = DashedVMobject(Rectangle(width=2.2, height=1.3, color=RED), num_dashes=40).move_to([4.3, 1.35, 0])
        miss = words("the hat is missing", 28, RED).move_to(DOWN * 1.8)
        self.play(Create(box), FadeIn(miss), run_time=0.8)
