"""Isolation Forest as random yes-or-no questions in a class."""
import numpy as np
from manim import *

from common import *

ODD = 11  # the classmate who is not like the others


class AnalogyClip(Clip):
    clip = "isolation_forest_analogy"
    pairs = (("classmate", "10 s of aircon readings"),
             ("random question", "random cut"),
             ("alone quickly", "unusual, so check that unit"))

    def steps(self):
        rng = np.random.default_rng(7)
        self.heights = rng.uniform(155, 172, 18)
        self.bags = rng.uniform(2, 6, 18)
        self.heights[ODD], self.bags[ODD] = 193, 11
        return [self.odd_one, self.as_dots, self.ask, self.smaller, self.first_alone, self.same_way]

    def person(self, height, bag, color):
        tall = (height - 120) / 50
        head = Circle(radius=0.16, color=color, fill_opacity=1)
        body = RoundedRectangle(width=0.36, height=0.6 * tall, corner_radius=0.12, color=color, fill_opacity=1)
        body.next_to(head, DOWN, buff=0.05)
        size = 0.12 + 0.035 * bag
        pack = Square(size, color=MUTED, fill_opacity=1).next_to(body, RIGHT, buff=0.02)
        return VGroup(head, body, pack)

    def odd_one(self):
        self.people = VGroup()
        for i in range(18):
            p = self.person(self.heights[i], self.bags[i], ORANGE if i == ODD else BLUE)
            row, col = divmod(i, 6)
            p.shift(np.array([-4.2 + 1.65 * col, 2.4 - 1.85 * row, 0]) - p[0].get_center())
            self.people.add(p)
        self.play(LaggedStart(*[FadeIn(p) for p in self.people], lag_ratio=0.05), run_time=1.6)
        self.wait(0.6)
        self.play(Indicate(self.people[ODD], color=ORANGE, scale_factor=1.25), run_time=1.2)

    def place(self, height, bag):
        return np.array([-4.5 + (height - 150) * 0.2, -2.3 + bag * 0.38, 0])

    def as_dots(self):
        self.dots = VGroup(*[Dot(self.place(h, b), radius=0.13, color=ORANGE if i == ODD else BLUE)
                             for i, (h, b) in enumerate(zip(self.heights, self.bags))])
        corner = self.place(150, 0)
        axes = VGroup(Line(corner, self.place(198, 0), color=MUTED), Line(corner, self.place(150, 12), color=MUTED))
        x_name = words("height", 22, MUTED).next_to(axes[0], DOWN, buff=0.12)
        y_name = words("bag weight", 22, MUTED).rotate(PI / 2).next_to(axes[1], LEFT, buff=0.15)
        self.axes = VGroup(axes, x_name, y_name)
        self.play(FadeIn(self.axes), *[ReplacementTransform(p, d) for p, d in zip(self.people, self.dots)],
                  run_time=1.8)

    def question(self, text):
        return words(text, 30).move_to(RIGHT * 0.6 + UP * 3.3)

    def ask(self):
        self.left = words("in the group: 18", 26, MUTED).move_to(LEFT * 4.6 + UP * 3.4)
        self.asked = self.question("“Is your bag heavier than 4 kg?”")
        self.play(FadeIn(self.asked), FadeIn(self.left), run_time=0.8)
        self.cut = DashedLine(self.place(150, 4), self.place(198, 4), color=INK)
        self.play(Create(self.cut), run_time=1.2)
        answer = words("unusual classmate: yes", 24, ORANGE).next_to(self.asked, DOWN, buff=0.2)
        self.play(FadeIn(answer), run_time=0.5)
        self.answer = answer

    def smaller(self):
        stay = self.bags > 4
        self.play(*[self.dots[i].animate.set_opacity(0.12) for i in range(18) if not stay[i]], run_time=0.9)
        after_one = words(f"in the group: {stay.sum()}", 26, MUTED).move_to(self.left)
        self.play(Transform(self.left, after_one), FadeOut(self.answer), run_time=0.5)
        second = self.question("“Are you taller than 175 cm?”")
        cut = DashedLine(self.place(175, 4), self.place(175, 12), color=INK)
        self.play(Transform(self.asked, second), run_time=0.5)
        self.play(Create(cut), run_time=0.8)
        out = [i for i in range(18) if stay[i] and self.heights[i] <= 175]
        self.play(*[self.dots[i].animate.set_opacity(0.12) for i in out], run_time=0.8)
        self.play(Transform(self.left, words("in the group: 1", 26, ORANGE).move_to(self.left)), run_time=0.4)

    def first_alone(self):
        self.play(Flash(self.dots[ODD], color=ORANGE, flash_radius=0.4), run_time=0.8)
        self.clear_stage()
        title = words("questions needed to be alone", 30).move_to(UP * 2.4)
        rows = VGroup()
        for name, count, color, y in (("unusual classmate", 2, ORANGE, 0.8), ("typical classmate", 7, BLUE, -0.5)):
            label = words(name, 26, color).move_to([-4.0, y, 0])
            marks = VGroup(*[words("?", 48, color).move_to([-1.2 + 0.6 * k, y, 0]) for k in range(count)])
            rows.add(VGroup(label, marks))
        note = words("averaged over many rounds of random questions", 24, MUTED).move_to(DOWN * 1.9)
        self.play(FadeIn(title), FadeIn(rows[0]), run_time=0.6)
        self.play(FadeIn(rows[1][0]), LaggedStart(*[FadeIn(m) for m in rows[1][1]], lag_ratio=0.25), run_time=1.6)
        self.play(FadeIn(note), run_time=0.4)

    def same_way(self):
        self.clear_stage()
        rows = VGroup()
        for i, (ours, theirs) in enumerate(self.pairs):
            y = 1.9 - 1.2 * i
            left = words(ours, 30, BLUE).move_to([-3.4, y, 0])
            arrow = Arrow([-1.3, y, 0], [0.1, y, 0], color=MUTED, buff=0)
            right = words(theirs, 30, ORANGE if i == 2 else INK).move_to([3.3, y, 0])
            rows.add(VGroup(left, arrow, right))
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows], lag_ratio=0.5), run_time=2.2)
        note = words("the model learns only from healthy units", 24, MUTED).move_to(DOWN * 2.1)
        self.play(FadeIn(note), run_time=0.5)
