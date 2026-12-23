"""The study itself: readings to numbers, leave-one-unit-out, and the hypotheses H1 to H4.

Diagrams of the method only; no results. Rules follow AGENTS.md and documents/plans/ as of 2026-12-23
(H3 is still pending the adviser's agreement), so re-check these clips if a rule changes.
"""
import numpy as np
from manim import *

from common import *

RED = "#ff6b6b"


def centred(text, size, color):
    """Text of one or more lines, each centred."""
    return VGroup(*[words(t, size, color) for t in text.split("\n")]).arrange(DOWN, buff=0.14)


def card(text, color=INK, width=3.0, height=0.9, size=26):
    box = RoundedRectangle(width=width, height=height, corner_radius=0.15, color=color)
    return VGroup(box, centred(text, size, color))


def title(text, y=3.1, size=30, color=INK):
    return words(text, size, color).move_to(UP * y)


def note(text, y=-2.3, size=24):
    return centred(text, size, MUTED).move_to(UP * y)


def signal(left, right, y, color=BLUE):
    xs = np.linspace(left, right, 300)
    wave = 0.3 * np.sin(2.3 * xs) + 0.13 * np.sin(7.1 * xs)
    return VMobject(color=color).set_points_as_corners([[x, y + w, 0] for x, w in zip(xs, wave)])


class ReadingsToNumbers(Clip):
    clip = "readings_to_numbers"
    GROUPS = (("room air", 4), ("coil and\nair temps", 8), ("current", 3), ("vibration", 3), ("airflow", 2))

    def steps(self):
        return [self.question, self.trial, self.cut, self.groups, self.twenty, self.score]

    def question(self):
        unit = aircon().shift(UP * 1.6 + LEFT * 3.2)
        arrow = Arrow([-0.3, 1.0, 0], [1.3, 1.0, 0], color=MUTED, buff=0)
        numbers = words("0.42  17.9\n5.10  0.03\n61.5  2.80", 36, BLUE, line_spacing=1.0).move_to([3.8, 1.0, 0])
        self.play(FadeIn(unit), run_time=0.8)
        self.play(GrowArrow(arrow), FadeIn(numbers), run_time=1.2)

    def trial(self):
        self.clear_stage()
        self.line = signal(-5.4, 5.4, 1.6)
        self.span = DoubleArrow([-5.4, 0.7, 0], [5.4, 0.7, 0], color=INK, buff=0, tip_length=0.2, stroke_width=3)
        self.span_name = words("one trial: 60 s", 28).next_to(self.span, DOWN, buff=0.2)
        self.play(Create(self.line), run_time=1.8)
        self.play(FadeIn(self.span, self.span_name), run_time=0.6)

    def cut(self):
        self.boxes = VGroup(*[Rectangle(width=1.8, height=1.2, color=MUTED, stroke_width=2).move_to([x, 1.6, 0])
                              for x in np.linspace(-4.5, 4.5, 6)])
        tags = VGroup(*[words(f"window {i}", 22, MUTED).next_to(b, UP, buff=0.12) for i, b in enumerate(self.boxes, 1)])
        self.play(LaggedStart(*[Create(b) for b in self.boxes], lag_ratio=0.3), run_time=2.0)
        self.play(FadeIn(tags), run_time=0.5)

    def groups(self):
        self.clear_stage(self.boxes[0])
        self.play(self.boxes[0].animate.set_color(INK).move_to([0, 2.5, 0]), run_time=0.6)
        self.cards = VGroup(*[card(name, BLUE, 2.3, 1.3, 24) for name, _ in self.GROUPS]).arrange(RIGHT, buff=0.3)
        self.cards.move_to(UP * 0.2)
        name = title("one window", 3.4, 24, MUTED)
        links = VGroup(*[Line(self.boxes[0].get_bottom(), c.get_top(), color=MUTED, stroke_width=2) for c in self.cards])
        self.play(FadeIn(name), LaggedStart(*[AnimationGroup(Create(l), FadeIn(c)) for l, c in zip(links, self.cards)],
                                            lag_ratio=0.3), run_time=2.4)

    def twenty(self):
        counts = VGroup(*[words(str(n), 44, ORANGE).next_to(c, DOWN, buff=0.3)
                          for c, (_, n) in zip(self.cards, self.GROUPS)])
        total = words("= 20 numbers", 40, ORANGE).move_to(DOWN * 2.1)
        self.play(LaggedStart(*[FadeIn(n, shift=DOWN * 0.2) for n in counts], lag_ratio=0.25), run_time=1.6)
        self.play(FadeIn(total, scale=1.3), run_time=0.7)

    def score(self):
        self.clear_stage()
        values = [0.9, 1.3, 1.1, 2.3, 1.2, 1.4]
        bars = VGroup(*[Rectangle(width=0.9, height=v, color=BLUE, fill_opacity=0.8).move_to([-4 + 1.5 * i, -1.6 + v / 2, 0])
                        for i, v in enumerate(values)])
        level = float(np.median(values))
        middle = DashedLine([-4.8, -1.6 + level, 0], [4.3, -1.6 + level, 0], color=ORANGE)
        name = words("median = the\ntrial’s score", 26, ORANGE, line_spacing=0.8).move_to([5.6, -1.6 + level, 0])
        head = title("six window scores", 2.4)
        self.play(FadeIn(head), LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.2), run_time=1.6)
        self.play(Create(middle), FadeIn(name), run_time=1.0)
        self.play(FadeIn(note("one high window does not decide the trial")), run_time=0.5)


class LeaveOneUnitOut(Clip):
    clip = "leave_one_unit_out"

    def steps(self):
        return [self.question, self.same_units, self.too_good, self.hide, self.next_one, self.unseen, self.threshold,
                self.catch, self.helped, self.student, self.loops, self.set_aside, self.inner, self.repeat,
                self.test, self.all_units]

    def units(self, y=1.6):
        group = VGroup(*[card(str(i), BLUE, 0.95, 0.65, 22) for i in range(1, 21)])
        return group.arrange_in_grid(rows=2, cols=10, buff=0.2).move_to(UP * y)

    def mark(self, index, color):
        unit = self.row[index]
        return [unit[0].animate.set_color(color).set_fill(color, 0.35), unit[1].animate.set_color(color)]

    def score_axis(self, text, y=-2.0):
        axis = Arrow([-5.4, y, 0], [5.6, y, 0], color=MUTED, buff=0, max_tip_length_to_length_ratio=0.03)
        name = words(text, 22, MUTED).next_to(axis, DOWN, buff=0.45)
        return VGroup(axis, name)

    def dots_for(self, i, y=-2.0, color=ORANGE, shift=0.0):
        """Invented trial scores of one unit."""
        rng = np.random.default_rng(i)
        return VGroup(*[Dot([rng.normal(-0.8 + shift, 1.1), y + rng.uniform(-0.22, 0.22), 0], radius=0.065,
                            color=color) for _ in range(3)])

    def line_at(self, dots, y=-2.0):
        x = float(np.percentile([d.get_x() for d in dots], 95))
        return DashedLine([x, y - 0.4, 0], [x, y + 0.85, 0], color=INK)

    def question(self):
        axis = self.score_axis("anomaly score: further right = more unusual", -0.4)
        axis[1].shift(DOWN * 0.6)
        line = DashedLine([1.2, -1.1, 0], [1.2, 0.9, 0], color=INK)
        mark = words("?", 56, ORANGE).next_to(line, UP, buff=0.2)
        self.play(FadeIn(axis), run_time=0.8)
        self.play(Create(line), FadeIn(mark), run_time=0.8)
        self.play(line.animate.shift(LEFT * 2), mark.animate.shift(LEFT * 2), run_time=0.9)
        self.play(line.animate.shift(RIGHT * 3.2), mark.animate.shift(RIGHT * 3.2), run_time=0.9)

    def same_units(self):
        self.clear_stage()
        self.row = self.units()
        self.model = card("model", GREEN, 2.6, 0.9).move_to(DOWN * 0.5)
        down = Arrow([-0.5, 0.8, 0], [-0.5, -0.05, 0], color=MUTED, buff=0)
        up = Arrow([0.5, -0.05, 0], [0.5, 0.8, 0], color=ORANGE, buff=0)
        learn = words("learns from all 20", 24, BLUE).next_to(down, LEFT, buff=1.0)
        score = words("then scores the same 20", 24, ORANGE).next_to(up, RIGHT, buff=1.0)
        self.play(FadeIn(title("20 healthy units", 2.9), self.row), run_time=0.7)
        self.play(GrowArrow(down), FadeIn(self.model, learn), run_time=0.9)
        self.play(GrowArrow(up), FadeIn(score), run_time=0.9)

    def too_good(self):
        self.clear_stage()
        axis = self.score_axis("scores of healthy trials (invented)", -0.6)
        seen = VGroup(*[self.dots_for(i, -0.6, BLUE, -1.6) for i in range(12)])
        unseen = VGroup(*[self.dots_for(i, -0.05, ORANGE, 0.6) for i in range(12)])
        tight = self.line_at([d for g in seen for d in g], -0.6)
        self.play(FadeIn(axis, seen), Create(tight), run_time=0.9)
        self.play(FadeIn(words("units it learned from: low scores", 26, BLUE).move_to(UP * 1.9)), run_time=0.5)
        self.play(FadeIn(unseen), FadeIn(words("a new unit scores higher, and crosses that line", 26, ORANGE)
                                         .move_to(UP * 1.2)), run_time=1.0)

    def hide(self):
        self.clear_stage()
        self.row = self.units()
        self.head = title("20 healthy units", 2.9)
        self.play(FadeIn(self.head, self.row), run_time=0.5)
        self.play(*self.mark(0, ORANGE), run_time=0.7)
        self.model = card("model", GREEN, 2.6, 0.9).move_to(DOWN * 0.35)
        self.arrow = Arrow([0, 0.8, 0], self.model.get_top(), color=MUTED, buff=0.05)
        self.train = words("train on the other 19", 24, BLUE).next_to(self.model, LEFT, buff=0.5)
        self.hidden = words("unit 1 is hidden", 24, ORANGE).next_to(self.model, RIGHT, buff=0.5)
        self.play(GrowArrow(self.arrow), FadeIn(self.model, self.train), run_time=1.1)
        self.play(FadeIn(self.hidden), run_time=0.5)

    def next_one(self):
        self.axis = self.score_axis("trial scores of hidden units")
        self.scores = VGroup(*self.dots_for(0))
        self.play(FadeOut(self.hidden), FadeIn(self.axis, self.scores), run_time=0.8)
        for i in range(1, 6):
            dots = self.dots_for(i)
            self.scores.add(*dots)
            self.play(*self.mark(i - 1, BLUE), *self.mark(i, ORANGE), FadeIn(dots), run_time=0.6)

    def unseen(self):
        for i in range(6, 20):
            dots = self.dots_for(i)
            self.scores.add(*dots)
            self.play(*self.mark(i - 1, BLUE), *self.mark(i, ORANGE), FadeIn(dots), run_time=0.22,
                      rate_func=linear)
        self.play(*self.mark(19, BLUE), run_time=0.3)

    def threshold(self):
        self.tau = self.line_at(self.scores)
        name = words("the line: 95th percentile", 24).next_to(self.tau, RIGHT, buff=0.15).shift(UP * 0.3)
        self.play(FadeOut(self.arrow, self.model, self.train), run_time=0.4)
        self.play(Create(self.tau), FadeIn(name), run_time=1.0)
        self.tau_name = name

    def catch(self):
        ask = words("how often would this line flag a healthy unit?", 30, ORANGE).move_to(UP * 0.1)
        self.play(FadeIn(ask), run_time=0.8)
        self.ask = ask

    def helped(self):
        own = self.scores[:3]
        self.play(FadeOut(self.ask), *self.mark(0, ORANGE), run_time=0.6)
        self.play(*[d.animate.set_color(RED).scale(1.9) for d in own], run_time=0.8)
        tag = words("unit 1’s scores are among those that set the line", 28, RED).move_to(UP * 0.1)
        self.play(FadeIn(tag), run_time=0.7)

    def student(self):
        self.clear_stage()
        who = card("one student", ORANGE, 3.2, 1.1).move_to(LEFT * 3.6 + UP * 0.8)
        mark = card("sets the\npassing mark", INK, 3.2, 1.1).move_to(RIGHT * 3.6 + UP * 0.8)
        top = CurvedArrow(who.get_top() + UP * 0.1, mark.get_top() + UP * 0.1, angle=-PI / 4, color=MUTED)
        bottom = CurvedArrow(mark.get_bottom() + DOWN * 0.1, who.get_bottom() + DOWN * 0.1, angle=-PI / 4,
                             color=MUTED)
        self.play(FadeIn(who, mark), Create(top), run_time=1.0)
        self.play(Create(bottom), FadeIn(words("then is judged by it", 26, ORANGE).move_to(UP * 0.8)), run_time=0.9)
        self.play(FadeIn(words("not a fair test", 36, RED).move_to(DOWN * 1.9)), run_time=0.6)

    def loops(self):
        self.clear_stage()
        outer = RoundedRectangle(width=11, height=4.6, corner_radius=0.3, color=ORANGE).move_to(UP * 0.3)
        inner = RoundedRectangle(width=8.4, height=2.4, corner_radius=0.3, color=GREEN).move_to(DOWN * 0.3)
        first = centred("outer loop: which unit is being judged?\n20 turns", 28, ORANGE).move_to(UP * 1.75)
        second = centred("inner loop: build that unit’s own line\n19 turns, without that unit", 28, GREEN)
        second.move_to(inner)
        self.play(Create(outer), FadeIn(first), run_time=1.2)
        self.play(Create(inner), FadeIn(second), run_time=1.2)

    def set_aside(self):
        self.clear_stage()
        self.row = self.units()
        self.head = title("judging unit 1", 2.9)
        self.play(FadeIn(self.head, self.row), run_time=0.5)
        self.play(*self.mark(0, ORANGE), run_time=0.5)
        self.play(self.row[0].animate.move_to(LEFT * 5.3 + DOWN * 0.45), run_time=1.0)
        self.aside = words("set aside: no say in its line", 26, ORANGE).next_to(self.row[0], RIGHT, buff=0.3)
        self.play(FadeIn(self.aside), run_time=0.6)

    def inner(self):
        self.play(*self.mark(1, GREEN), run_time=0.7)
        self.counts = words("unit 2 hidden, train on the other 18", 26, GREEN).move_to(DOWN * 1.15)
        self.axis = self.score_axis("trial scores used for unit 1’s line")
        self.scores = VGroup(*self.dots_for(1, color=GREEN))
        self.play(FadeIn(self.counts, self.axis), run_time=0.8)
        self.play(FadeIn(self.scores), run_time=0.8)

    def repeat(self):
        self.play(FadeOut(self.counts), run_time=0.2)
        for i in range(2, 20):
            dots = self.dots_for(i, color=GREEN)
            self.scores.add(*dots)
            self.play(*self.mark(i - 1, BLUE), *self.mark(i, GREEN), FadeIn(dots), run_time=0.17,
                      rate_func=linear)
        self.tau = self.line_at(self.scores)
        self.tau_name = words("unit 1’s line", 24).next_to(self.tau, RIGHT, buff=0.15).shift(UP * 0.3)
        self.play(*self.mark(19, BLUE), Create(self.tau), FadeIn(self.tau_name), run_time=0.8)

    def test(self):
        x = self.tau.get_x()
        model = words("now a model trained on the other 19 scores it", 26, ORANGE)
        model.next_to(self.row[0], RIGHT, buff=0.3)
        self.play(FadeOut(self.scores, self.axis[1], self.aside), run_time=0.3)
        self.play(FadeIn(model), run_time=0.4)
        below = VGroup(*[Dot([x - d, -2.0, 0], radius=0.1, color=ORANGE) for d in (3.6, 2.9, 2.3, 1.6, 0.9)])
        over = Dot([x + 0.8, -2.0, 0], radius=0.14, color=RED)
        self.play(FadeIn(below), run_time=0.8)
        self.play(FadeIn(over, scale=3), run_time=0.7)
        self.play(FadeIn(words("false alarm", 30, RED).next_to(over, DOWN, buff=0.3).shift(RIGHT * 0.5)),
                  run_time=0.5)

    def all_units(self):
        self.clear_stage()
        self.row = self.units()
        self.play(FadeIn(title("every unit gets a turn at being judged", 2.9), self.row), run_time=0.5)
        for i in range(20):
            back = self.mark(i - 1, BLUE) if i else []
            self.play(*self.mark(i, ORANGE), *back, run_time=0.11, rate_func=linear)
        rate = card("flagged healthy trials ÷ all healthy trials\n= false alarm rate", INK, 9.0, 1.5, 28)
        self.play(FadeIn(rate.move_to(DOWN * 0.7)), run_time=0.7)
        self.play(FadeIn(note("our pass rule: 15% at most", -2.1)), run_time=0.5)


FAULTS = ("blocked\nreturn air", "reduced\nfan speed", "loose\nfront panel")
SENSORS = ("room air", "temperatures", "current", "vibration", "airflow")


def chips(names, color, y, width=2.3):
    row = VGroup(*[card(n, color, width, 0.8, 24) for n in names]).arrange(RIGHT, buff=0.25)
    return row.move_to(UP * y)


class H1(Clip):
    clip = "h1"

    def steps(self):
        return [self.question, self.faults, self.phases, self.compare, self.vibration, self.with_without]

    def question(self):
        unit = aircon().shift(UP * 1.6)
        row = chips(SENSORS, BLUE, -1.3)
        self.play(FadeIn(unit), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(c, shift=UP * 0.2) for c in row], lag_ratio=0.25), run_time=1.8)

    def faults(self):
        self.clear_stage()
        cards = VGroup(*[card(f, ORANGE, 3.3, 1.7, 30) for f in FAULTS]).arrange(RIGHT, buff=0.6).move_to(UP * 0.6)
        head = title("tested on 3 units kept apart from training", 2.7)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(c, scale=0.8) for c in cards], lag_ratio=0.6), run_time=2.8)

    def phases(self):
        self.clear_stage()
        cards = VGroup(card("before\n20 trials", BLUE, 3.0, 1.6), card("with the fault\n20 trials", ORANGE, 3.0, 1.6),
                       card("fault removed\n20 trials", GREEN, 3.0, 1.6)).arrange(RIGHT, buff=1.0).move_to(UP * 0.6)
        arrows = VGroup(*[Arrow(a.get_right(), b.get_left(), color=MUTED, buff=0.1) for a, b in zip(cards, cards[1:])])
        head = title("for each fault, on each unit", 2.7)
        self.play(FadeIn(head, cards[0]), run_time=0.6)
        self.play(GrowArrow(arrows[0]), FadeIn(cards[1]), run_time=0.9)
        self.play(GrowArrow(arrows[1]), FadeIn(cards[2]), run_time=0.9)

    def compare(self):
        self.clear_stage()
        head = title("is the group further from healthy with the fault than before?", 2.8, 28)
        rows = VGroup()
        for i, name in enumerate(SENSORS):
            y = 1.7 - 0.7 * i
            rows.add(VGroup(words(name, 26, BLUE).move_to([-3.2, y, 0]),
                            words("before  →  with the fault", 26).move_to([1.2, y, 0])))
        rule = note("5 groups × 3 faults = 15 tests, corrected for chance (Holm);\nthe change must also show in at least 2 of the 3 units", -2.35, 22)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.25), run_time=2.0)
        self.play(FadeIn(rule), run_time=0.6)

    def vibration(self):
        self.clear_stage()
        self.base = chips(("room air", "temperatures", "current"), BLUE, 1.5)
        self.extra = card("vibration", ORANGE, 2.3, 0.8, 24).move_to(DOWN * 0.3)
        plus = words("+", 60, ORANGE).next_to(self.extra, LEFT, buff=0.4)
        self.play(FadeIn(self.base), run_time=0.8)
        self.play(FadeIn(plus, self.extra, shift=UP * 0.3), run_time=1.0)
        self.plus = plus

    def with_without(self):
        self.clear_stage()
        without = card("without vibration\nroom air + temperatures + current", BLUE, 6.0, 1.3, 26).move_to([-3.3, 1.2, 0])
        with_it = card("with vibration\nthe same three + vibration", ORANGE, 6.0, 1.3, 26).move_to([3.3, 1.2, 0])
        ask = words("does the fault stand out more?", 32).move_to(DOWN * 0.7)
        self.play(FadeIn(without, with_it), run_time=0.9)
        self.play(FadeIn(ask), run_time=0.7)
        self.play(FadeIn(note("checked unit by unit, for each fault; airflow is left out of both")), run_time=0.5)


class H2(Clip):
    clip = "h2"

    def steps(self):
        return [self.question, self.healthy, self.catch, self.alarms, self.fever, self.rise, self.test_passes,
                self.detection_fails, self.pca, self.margin]

    def models(self, y):
        names = ("Isolation\nForest", "One-Class\nSVM", "GMM", "Auto-\nencoder")
        return VGroup(*[card(n, GREEN, 2.7, 1.3) for n in names]).arrange(RIGHT, buff=0.25).move_to(UP * y)

    def question(self):
        self.cards = self.models(0.6)
        self.play(LaggedStart(*[FadeIn(c, scale=0.8) for c in self.cards], lag_ratio=0.35), run_time=2.2)

    def healthy(self):
        source = card("healthy units only", BLUE, 4.2, 0.9).move_to(UP * 2.6)
        arrows = VGroup(*[Arrow(source.get_bottom(), c.get_top(), color=MUTED, buff=0.1) for c in self.cards])
        self.play(FadeIn(source), run_time=0.6)
        self.play(*[GrowArrow(a) for a in arrows], run_time=1.4)

    def place(self, fpr, tpr):
        return np.array([-3.0 + 6.0 * fpr, -2.0 + 4.4 * tpr, 0])

    def catch(self):
        self.clear_stage()
        axes = VGroup(Line(self.place(0, 0), self.place(1, 0), color=MUTED),
                      Line(self.place(0, 0), self.place(0, 1), color=MUTED))
        x_name = words("false alarms on healthy trials →", 22, MUTED).next_to(axes[0], DOWN, buff=0.6)
        y_name = words("faults caught →", 22, MUTED).rotate(PI / 2).next_to(axes[1], LEFT, buff=0.9)
        self.caught = DashedLine(self.place(0, 0.8), self.place(1, 0.8), color=ORANGE)
        tag = words("80%", 26, ORANGE).next_to(self.place(0, 0.8), LEFT, buff=0.15)
        self.play(FadeIn(axes, x_name, y_name), run_time=0.8)
        self.play(Create(self.caught), FadeIn(tag), run_time=1.2)

    def alarms(self):
        limit = DashedLine(self.place(0.15, 0), self.place(0.15, 1), color=ORANGE)
        tag = words("15%", 26, ORANGE).next_to(self.place(0.15, 0), DOWN, buff=0.1)
        box = Polygon(self.place(0, 0.8), self.place(0.15, 0.8), self.place(0.15, 1), self.place(0, 1),
                      color=GREEN, fill_opacity=0.35)
        name = words("pass zone", 28, GREEN).next_to(box, RIGHT, buff=0.4)
        self.play(Create(limit), FadeIn(tag), run_time=1.0)
        self.play(FadeIn(box, name), run_time=0.8)
        extra = words("and the rise with the\nfault must beat chance", 22, MUTED, line_spacing=0.8).move_to([5.2, 0, 0])
        self.play(FadeIn(extra), run_time=0.5)

    BEFORE = (36.4, 36.6, 36.5, 36.3, 36.7, 36.5, 36.4, 36.6)
    AFTER = (37.1, 37.5, 37.2, 37.0, 37.6, 37.4, 37.2, 37.3)

    def reading(self, i, value):
        return np.array([-4.5 + 1.0 * i, -2.0 + 2.0 * (value - 36.0), 0])

    def fever(self):
        self.clear_stage()
        level = DashedLine([-5.2, self.reading(0, 38)[1], 0], [3.0, self.reading(0, 38)[1], 0], color=RED)
        tag = words("fever line: 38 °C", 26, RED).next_to(level, RIGHT, buff=0.25)
        head = title("8 people, temperature before and after (invented)", 3.1, 26, MUTED)
        self.before = VGroup(*[Dot(self.reading(i, v), radius=0.13, color=BLUE) for i, v in enumerate(self.BEFORE)])
        self.play(FadeIn(head), Create(level), FadeIn(tag), run_time=1.0)
        self.play(LaggedStart(*[FadeIn(d, scale=2) for d in self.before], lag_ratio=0.15), run_time=1.4)

    def rise(self):
        arrows = VGroup(*[Arrow(self.reading(i, a), self.reading(i, b), color=ORANGE, buff=0.12, stroke_width=4,
                                max_tip_length_to_length_ratio=0.18)
                          for i, (a, b) in enumerate(zip(self.BEFORE, self.AFTER))])
        after = VGroup(*[Dot(self.reading(i, v), radius=0.13, color=ORANGE) for i, v in enumerate(self.AFTER)])
        keys = VGroup(words("36.5 before", 24, BLUE), words("about 37.3 after", 24, ORANGE))
        keys.arrange(DOWN, buff=0.9).move_to([4.6, -0.3, 0])
        self.play(*[GrowArrow(a) for a in arrows], FadeIn(keys), run_time=1.6)
        self.play(FadeIn(after), run_time=0.6)

    def test_passes(self):
        self.passed = words("Wilcoxon: passes (all 8 went up)", 30, GREEN).move_to([-2.9, -2.6, 0])
        self.play(FadeIn(self.passed, shift=UP * 0.2), run_time=0.8)

    def detection_fails(self):
        failed = words("detection: 0 of 8 crossed", 30, RED).move_to([3.4, -2.6, 0])
        self.play(FadeIn(failed, shift=UP * 0.2), run_time=0.8)

    def pca(self):
        self.clear_stage()
        many = VGroup(*[Square(0.18, color=BLUE, fill_opacity=0.9) for _ in range(20)]).arrange(DOWN, buff=0.035)
        many.move_to([-3.5, 0.5, 0])
        few = VGroup(*[Square(0.3, color=GREEN, fill_opacity=0.9) for _ in range(7)]).arrange(DOWN, buff=0.08)
        few.move_to([3.5, 0.3, 0])
        arrow = Arrow([-2.2, 0.3, 0], [2.2, 0.3, 0], color=MUTED, buff=0)
        names = VGroup(words("20 numbers", 26, BLUE).move_to([-5.6, 0.3, 0]),
                       words("fewer numbers", 26, GREEN).move_to([5.6, 0.3, 0]),
                       words("PCA keeps at least 95% of the variation", 24).next_to(arrow, UP, buff=0.2))
        self.play(FadeIn(many, names[0]), run_time=0.7)
        self.play(GrowArrow(arrow), FadeIn(names[2]), TransformFromCopy(many, few), FadeIn(names[1]), run_time=1.6)
        self.play(FadeIn(note("tried on the model that ranks fault trials best (highest AUC)")), run_time=0.5)

    def margin(self):
        self.clear_stage()
        zero, edge = 2.0, -1.0  # x of no change and of the -0.03 margin
        head = title("change in AUC after PCA, with its uncertainty range", 2.8, 28)
        limit = DashedLine([edge, -1.7, 0], [edge, 1.9, 0], color=ORANGE)
        same = DashedLine([zero, -1.7, 0], [zero, 1.9, 0], color=MUTED)
        tags = VGroup(words("−0.03", 26, ORANGE).next_to(limit, DOWN, buff=0.1),
                      words("no change", 24, MUTED).next_to(same, DOWN, buff=0.1))
        rows = VGroup()
        for name, color, low, high, y in (("passes", GREEN, 0.2, 2.8, 1.2), ("inconclusive", INK, -2.0, 0.6, 0.1),
                                          ("fails", RED, -3.7, -1.7, -1.0)):
            bar = VGroup(Line([low, y, 0], [high, y, 0], color=color, stroke_width=7),
                         Dot([(low + high) / 2, y, 0], radius=0.11, color=color))
            rows.add(VGroup(bar, words(name, 28, color).move_to([-5.2, y, 0])))
        self.play(FadeIn(head), Create(limit), Create(same), FadeIn(tags), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.5), run_time=2.0)


class H3H4(Clip):
    clip = "h3_h4"

    def steps(self):
        return [self.two, self.comfort, self.goes_up, self.unseen, self.rise, self.conditions]

    def two(self):
        cards = VGroup(card("H3\na comfort index", BLUE, 4.6, 2.0, 32),
                       card("H4\nunseen units and\nroom conditions", GREEN, 4.6, 2.0, 32))
        cards.arrange(RIGHT, buff=1.0).move_to(UP * 0.5)
        self.play(LaggedStart(*[FadeIn(c, scale=0.8) for c in cards], lag_ratio=0.6), run_time=2.0)

    def comfort(self):
        self.clear_stage()
        four = VGroup(*[card(f"room reading {i}", BLUE, 3.2, 0.7, 24) for i in range(1, 5)]).arrange(DOWN, buff=0.2)
        four.move_to([-3.8, 0.4, 0])
        self.one = card("PMV\ncomfort index", ORANGE, 3.2, 1.4, 28).move_to([3.8, 0.4, 0])
        arrow = Arrow([-1.8, 0.4, 0], [1.8, 0.4, 0], color=MUTED, buff=0)
        head = title("H3", 2.8)
        self.play(FadeIn(head, four), run_time=0.8)
        self.play(GrowArrow(arrow), TransformFromCopy(four, self.one), run_time=1.6)

    def goes_up(self):
        self.clear_stage()
        head = title("H3: change in AUC with PMV", 2.8)
        same = DashedLine([-1.0, -1.2, 0], [-1.0, 1.8, 0], color=MUTED)
        tag = words("no change", 24, MUTED).next_to(same, DOWN, buff=0.1)
        rows = VGroup()
        for name, color, low, high, y in (("counts", GREEN, -0.2, 2.6, 1.0), ("does not count", RED, -2.6, 0.8, -0.3)):
            bar = VGroup(Line([low, y, 0], [high, y, 0], color=color, stroke_width=7),
                         Dot([(low + high) / 2, y, 0], radius=0.11, color=color))
            rows.add(VGroup(bar, words(name, 28, color).move_to([-4.9, y, 0])))
        self.play(FadeIn(head), Create(same), FadeIn(tag), run_time=0.8)
        self.play(LaggedStart(*[FadeIn(r) for r in rows], lag_ratio=0.7), run_time=1.8)
        self.play(FadeIn(note("the whole uncertainty range must be above zero")), run_time=0.5)

    def unseen(self):
        self.clear_stage()
        head = title("H4: false alarm rate", 2.8)
        self.seen = Rectangle(width=2.0, height=1.5, color=BLUE, fill_opacity=0.8).move_to([-2.2, -1.2 + 0.75, 0])
        self.new = Rectangle(width=2.0, height=2.2, color=ORANGE, fill_opacity=0.8).move_to([2.2, -1.2 + 1.1, 0])
        names = VGroup(words("units it trained on", 26, BLUE).move_to([-2.2, -1.65, 0]),
                       words("units never seen", 26, ORANGE).move_to([2.2, -1.65, 0]))
        self.play(FadeIn(head, names[0]), GrowFromEdge(self.seen, DOWN), run_time=0.9)
        self.play(FadeIn(names[1]), GrowFromEdge(self.new, DOWN), run_time=1.2)

    def rise(self):
        level = DashedLine([-3.4, 0.3, 0], [3.6, 0.3, 0], color=INK)
        gap = DoubleArrow([3.6, 0.3, 0], [3.6, 1.0, 0], color=ORANGE, buff=0, tip_length=0.15)
        name = words("the rise", 28, ORANGE).next_to(gap, RIGHT, buff=0.2)
        self.play(Create(level), run_time=0.8)
        self.play(FadeIn(gap, name), run_time=0.7)
        self.play(FadeIn(note("passes if even the high end of its range is 5 points or less", -2.4)), run_time=0.5)

    def conditions(self):
        self.clear_stage()
        score = card("healthy\nscores", BLUE, 3.0, 1.4, 30).move_to(UP * 0.3)
        around = VGroup(card("room temperature", GREEN, 3.6, 0.8).move_to([-4.4, 1.8, 0]),
                        card("humidity", GREEN, 3.6, 0.8).move_to([4.4, 1.8, 0]),
                        card("time of day", GREEN, 3.6, 0.8).move_to([-4.4, -1.3, 0]),
                        card("site", GREEN, 3.6, 0.8).move_to([4.4, -1.3, 0]))
        links = VGroup(*[Line(score.get_center(), c.get_center(), color=MUTED, stroke_width=2).set_z_index(-1)
                         for c in around])
        score[0].set_fill("#10151f", 1)
        for c in around:
            c[0].set_fill("#10151f", 1)
        self.play(FadeIn(score), run_time=0.5)
        self.play(LaggedStart(*[AnimationGroup(Create(l), FadeIn(c)) for l, c in zip(links, around)], lag_ratio=0.3),
                  run_time=2.0)
        self.play(FadeIn(note("described only: no pass or fail")), run_time=0.5)
