"""Isolation Forest, shown with made-up dots that look like the study's readings."""
import numpy as np
from manim import *

from common import *

TREES = 200  # as in codes/hypothesis/H2/models/iforest.py


class DataClip(Clip):
    clip = "isolation_forest_data"
    trial_text = "one 60 s trial = six dots; its score is their median (middle value)"

    def steps(self):
        rng = np.random.default_rng(3)
        # Dots in a unit square: 40 healthy readings and one new reading (index 40).
        healthy = np.clip(rng.normal([0.34, 0.40], [0.10, 0.11], (40, 2)), 0.05, 0.95)
        self.points = np.vstack([healthy, [0.82, 0.83]])
        self.new = 40
        self.typical = int(np.argmin(((healthy - healthy.mean(0)) ** 2).sum(1)))
        paths = {i: [random_cuts(self.points, i, np.random.default_rng(s)) for s in range(TREES)]
                 for i in (self.new, self.typical)}
        self.average = {i: np.mean([len(p) for p in paths[i]]) for i in paths}
        # Show a tree whose cut count is near the average, rounded up so that the slicing can be followed.
        self.shown = {i: min(paths[i], key=lambda p: abs(len(p) - round(self.average[i] + 0.5))) for i in paths}
        return [self.looks_fine, self.to_dots, self.healthy_only, self.slicing, self.alone, self.verdict]

    def place(self, p):
        return np.array([-4.0 + 8.0 * p[0], -2.35 + 5.2 * p[1], 0])

    def cut_line(self, cut, color):
        axis, value, low, high = cut
        ends = [low.copy(), high.copy()]
        ends[0][axis] = ends[1][axis] = value
        return Line(self.place(ends[0]), self.place(ends[1]), color=color, stroke_width=4)

    def looks_fine(self):
        unit = aircon().shift(UP * 1.2)
        question = words("?", 140, ORANGE).next_to(unit, RIGHT, buff=0.9)
        self.play(FadeIn(unit), run_time=1)
        self.wait(1.6)
        self.play(FadeIn(question, scale=0.5), run_time=0.7)

    def to_dots(self):
        self.clear_stage()
        xs = np.linspace(-5.4, 5.4, 300)
        wave = 0.35 * np.sin(2.3 * xs) + 0.15 * np.sin(7.1 * xs)
        signal = VMobject(color=BLUE).set_points_as_corners([[x, 1.6 + y, 0] for x, y in zip(xs, wave)])
        edges = np.linspace(-5.4, 5.4, 7)
        boxes = VGroup(*[Rectangle(width=1.8, height=1.3, color=MUTED, stroke_width=2).move_to([x + 0.9, 1.6, 0])
                         for x in edges[:-1]])
        tags = VGroup(*[words("10 s", 22, MUTED).next_to(b, UP, buff=0.12) for b in boxes])
        title = words("sensor readings", 24, MUTED).move_to(UP * 3.1)
        self.play(FadeIn(title), Create(signal), run_time=1.1)
        self.play(FadeIn(boxes), FadeIn(tags), run_time=0.6)
        dots = VGroup(*[Dot([b.get_x(), -0.6, 0], radius=0.14, color=BLUE) for b in boxes])
        self.wait(0.3)
        self.play(*[TransformFromCopy(b, d) for b, d in zip(boxes, dots)], run_time=1.2)

    def healthy_only(self):
        self.clear_stage()
        corner = self.place((0, 0))
        axes = VGroup(Line(corner, self.place((1, 0)), color=MUTED), Line(corner, self.place((0, 1)), color=MUTED))
        x_name = words("inlet − outlet temperature difference", 22, MUTED).next_to(axes[0], DOWN, buff=0.12)
        y_name = words("current", 22, MUTED).rotate(PI / 2).next_to(axes[1], LEFT, buff=0.15)
        self.dots = VGroup(*[Dot(self.place(p), radius=0.08, color=BLUE) for p in self.points[:-1]])
        self.note = words("healthy units only", 26, BLUE).move_to(self.place((0.34, 0.95)))
        self.frame_group = VGroup(axes, x_name, y_name)
        self.play(FadeIn(self.frame_group), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(d, scale=0.3) for d in self.dots], lag_ratio=0.04), run_time=1.6)
        self.play(FadeIn(self.note), run_time=0.4)
        self.wait(0.7)
        self.new_dot = Dot(self.place(self.points[self.new]), radius=0.13, color=ORANGE)
        self.new_tag = words("new reading", 22, ORANGE).next_to(self.new_dot, RIGHT, buff=0.15)
        self.play(FadeIn(self.new_dot, scale=3), FadeIn(self.new_tag), run_time=0.6)

    def slicing(self):
        self.play(FadeOut(self.note), run_time=0.3)
        self.lines = VGroup()
        counter_at = RIGHT * 5.6 + UP * 1.0
        count = words("cuts: 0", 30, ORANGE).move_to(counter_at)
        self.add(count)
        cuts = self.shown[self.new]
        each = min(1.0, 3.6 / len(cuts))
        for n, cut in enumerate(cuts, 1):
            line = self.cut_line(cut, ORANGE)
            self.lines.add(line)
            new_count = words(f"cuts: {n}", 30, ORANGE).move_to(counter_at)
            self.play(Create(line), Transform(count, new_count), run_time=each * 0.75)
            self.wait(each * 0.25)
        self.count = count

    def alone(self):
        alone_tag = words(f"alone after {len(self.shown[self.new])}", 22, ORANGE).next_to(self.count, DOWN, buff=0.2)
        self.play(FadeIn(alone_tag), Flash(self.new_dot, color=ORANGE), run_time=0.7)
        self.play(FadeOut(self.lines), run_time=0.3)
        other = self.dots[self.typical]
        lines = VGroup(*[self.cut_line(c, BLUE) for c in self.shown[self.typical]])
        ring = Circle(radius=0.17, color=INK).move_to(other)
        self.play(Create(ring), run_time=0.3)
        self.play(LaggedStart(*[Create(l) for l in lines], lag_ratio=0.35), run_time=1.3)
        crowd = words(f"crowded dot: {len(self.shown[self.typical])}", 22, BLUE).next_to(alone_tag, DOWN, buff=0.25)
        self.play(FadeIn(crowd), run_time=0.3)
        self.wait(0.3)
        self.clear_stage()
        title = words(f"one random tree is luck, so average {TREES} trees", 30).move_to(UP * 2.3)
        rows = VGroup()
        for label, i, color in (("new reading", self.new, ORANGE), ("crowded dot", self.typical, BLUE)):
            bar = Rectangle(width=0.55 * self.average[i], height=0.6, color=color, fill_opacity=0.9)
            name = words(label, 26, color)
            value = words(f"{self.average[i]:.1f} cuts", 26, color)
            y = 0.7 if i == self.new else -0.5
            name.move_to([-4.3, y, 0])
            bar.move_to([-2.5 + bar.width / 2, y, 0])
            value.next_to(bar, RIGHT, buff=0.25)
            rows.add(VGroup(name, bar, value))
        self.play(FadeIn(title), FadeIn(rows), run_time=0.5)

    def verdict(self):
        self.clear_stage()
        y = 0.3
        scale = Arrow([-5.5, y, 0], [5.7, y, 0], color=MUTED, buff=0, max_tip_length_to_length_ratio=0.03)
        low = words("usual", 24, MUTED).next_to(scale.get_start(), DOWN, buff=0.45)
        high = words("more unusual", 24, MUTED).next_to(scale.get_end(), DOWN, buff=0.45)
        cross = DashedLine([1.2, y - 1.0, 0], [1.2, y + 1.2, 0], color=INK)
        cross_name = words("line: set from healthy units left out of training", 22).next_to(cross, DOWN, buff=0.15)
        head = words(self.trial_text, 26).move_to(UP * 2.6)
        xs = [1.7, 2.3, 2.8, 3.3, 3.9, 0.4]
        six = VGroup(*[Dot([x, y, 0], radius=0.1, color=ORANGE) for x in xs])
        self.play(FadeIn(scale, low, high, head), FadeIn(six), run_time=0.7)
        self.play(Create(cross), FadeIn(cross_name), run_time=0.6)
        middle = Dot([np.median(xs), y, 0], radius=0.2, color=ORANGE)
        self.play(six.animate.set_opacity(0.35), FadeIn(middle, scale=2.5), run_time=0.7)
        check = words("Check that unit", 46, ORANGE).move_to([3.8, 1.55, 0])
        self.play(FadeIn(check, shift=UP * 0.3), run_time=0.5)
        not_broken = words("unusual means “check”, not “broken”", 24, MUTED).move_to(DOWN * 2.3)
        self.play(FadeIn(not_broken), run_time=0.4)
