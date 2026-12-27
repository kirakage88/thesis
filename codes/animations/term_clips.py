"""One clip per troubling term. Everyday pictures and invented numbers; nothing here is a result.

Rules follow AGENTS.md as of 2026-12-23; boards and radio follow codes/experiment/.
"""
from itertools import combinations

import numpy as np
from manim import *
from scipy import stats

from common import *
from story_clips import RED, card, centred, note, title


def number_line(left, right, y, low, high, ticks, unit=""):
    """An axis from value low to high; returns (drawing, place)."""
    def place(v):
        return np.array([left + (right - left) * (v - low) / (high - low), y, 0])
    group = VGroup(Line(place(low), place(high), color=MUTED))
    for t in ticks:
        group.add(Line(place(t) + DOWN * 0.08, place(t) + UP * 0.08, color=MUTED),
                  words(f"{t}{unit}", 22, MUTED).next_to(place(t), DOWN, buff=0.18))
    return group, place


class Term(Clip):
    scenes = ()

    def steps(self):
        return [getattr(self, name) for name in self.scenes]

    def hold(self):
        """The picture stays while the line is spoken."""


class Auc(Term):
    clip = "term_auc"
    scenes = ("what", "one_pair", "higher", "every", "share", "draw", "up", "right", "area", "squares",
              "scale", "ranking")
    NORMAL, FAULT = (1, 2, 3, 5), (4, 6, 7, 8)

    def dots(self):
        line, place = number_line(-5, 5, 0.2, 0, 9, ())
        low = words("low score", 22, MUTED).next_to(place(0), DOWN, buff=0.25)
        high = words("high score", 22, MUTED).next_to(place(9), DOWN, buff=0.25)
        normal = VGroup(*[Dot(place(v), radius=0.16, color=BLUE) for v in self.NORMAL])
        fault = VGroup(*[Dot(place(v), radius=0.16, color=ORANGE) for v in self.FAULT])
        keys = VGroup(words("without fault", 26, BLUE), words("with fault", 26, ORANGE)).arrange(RIGHT, buff=1.2)
        keys.move_to(UP * 1.8)
        return VGroup(line, low, high, keys), normal, fault

    def what(self):
        self.base, self.normal, self.fault = self.dots()
        self.play(FadeIn(self.base), LaggedStart(*[FadeIn(d, scale=2) for d in (*self.normal, *self.fault)],
                                                 lag_ratio=0.15), run_time=2.0)

    def one_pair(self):
        self.rings = VGroup(*[Circle(radius=0.3, color=INK).move_to(d) for d in (self.normal[1], self.fault[1])])
        self.play(Create(self.rings), run_time=1.0)

    def higher(self):
        self.yes = words("yes: the fault one scores higher", 28, GREEN).move_to(DOWN * 1.5)
        self.play(FadeIn(self.yes, shift=UP * 0.2), run_time=0.8)

    def every(self):
        self.clear_stage()
        self.grid = VGroup()
        for r, f in enumerate(self.FAULT):
            for c, n in enumerate(self.NORMAL):
                good = f > n
                cell = Square(0.85, color=GREEN if good else RED, fill_opacity=0.35)
                cell.move_to([-1.3 + 0.95 * c, 1.7 - 0.95 * r, 0])
                self.grid.add(VGroup(cell, words("yes" if good else "no", 22).move_to(cell)))
        rows = centred("4 fault\ntrials", 26, ORANGE).move_to([-3.3, 0.3, 0])
        cols = words("4 trials without fault", 26, BLUE).move_to([0.1, 2.6, 0])
        self.play(FadeIn(rows, cols), LaggedStart(*[FadeIn(c, scale=0.6) for c in self.grid], lag_ratio=0.12),
                  run_time=3.0)

    def share(self):
        right = sum(f > n for f in self.FAULT for n in self.NORMAL)
        result = centred(f"{right} of 16 pairs\nAUC = {right / 16:.2f}", 34, GREEN).move_to([4.3, 0.3, 0])
        self.play(FadeIn(result, scale=1.3), run_time=0.9)

    def corner(self, fpr, tpr):
        """A point of the curve on screen; both rates from 0 to 1."""
        return np.array([-1.6 + 3.2 * fpr, -2.25 + 3.2 * tpr, 0])

    def draw(self):
        self.clear_stage()
        line, self.place = number_line(-5, 5, 2.2, 0, 9, ())
        dots = VGroup(*[Dot(self.place(v), radius=0.14, color=BLUE) for v in self.NORMAL],
                      *[Dot(self.place(v), radius=0.14, color=ORANGE) for v in self.FAULT])
        axes = VGroup(Line(self.corner(0, 0), self.corner(1.05, 0), color=MUTED),
                      Line(self.corner(0, 0), self.corner(0, 1.05), color=MUTED))
        tpr = centred("TPR\nfaults caught", 24, ORANGE).next_to(self.corner(0, 0.5), LEFT, buff=0.45)
        fpr = words("FPR: false alarms", 24, BLUE).next_to(self.corner(0.5, 0), DOWN, buff=0.22)
        ends = VGroup(*[words(t, 20, MUTED).next_to(self.corner(*at), side, buff=0.12)
                        for t, at, side in (("0", (0, 0), DL), ("1", (0, 1), LEFT), ("1", (1, 0), DOWN))])
        self.sweep = DashedLine(self.place(8.5) + DOWN * 0.45, self.place(8.5) + UP * 0.45, color=INK)
        self.at = (0.0, 0.0)
        self.curve = VGroup()
        self.tip = Dot(self.corner(0, 0), radius=0.08, color=GREEN)
        self.play(FadeIn(line, dots), FadeIn(axes, tpr, fpr, ends), run_time=1.0)
        self.play(Create(self.sweep), FadeIn(self.tip), run_time=0.7)

    def pass_dot(self, value, run_time):
        """Move the line just below the dot at `value` and take the matching step."""
        fpr, tpr = self.at
        new = (fpr, tpr + 0.25) if value in self.FAULT else (fpr + 0.25, tpr)
        step = Line(self.corner(fpr, tpr), self.corner(*new), color=GREEN, stroke_width=7)
        self.play(self.sweep.animate.set_x(self.place(value - 0.5)[0]), Create(step),
                  self.tip.animate.move_to(self.corner(*new)), run_time=run_time)
        self.curve.add(step)
        self.at = new

    def up(self):
        for value in (8, 7, 6):
            self.pass_dot(value, 1.0)

    def right(self):
        for value in (5, 4, 3, 2, 1):
            self.pass_dot(value, 0.65)

    def area(self):
        parts = VGroup(*[
            Rectangle(width=3.2 * (b - a), height=3.2 * top, color=GREEN, stroke_width=0, fill_opacity=0.35)
            .move_to((self.corner(a, 0) + self.corner(b, top)) / 2)
            for a, b, top in ((0, 0.25, 0.75), (0.25, 1, 1))])
        formula = centred("AUC = ∫ TPR d(FPR)\n0.25 × 0.75 + 0.75 × 1\n= 0.94", 30, GREEN).move_to([4.4, -0.5, 0])
        self.play(FadeOut(self.sweep, self.tip), FadeIn(parts), run_time=1.0)
        self.play(FadeIn(formula), run_time=0.8)

    def squares(self):
        grid = VGroup(*[Line(self.corner(k / 4, 0), self.corner(k / 4, 1), color=INK, stroke_width=2)
                        for k in (1, 2, 3, 4)],
                      *[Line(self.corner(0, k / 4), self.corner(1, k / 4), color=INK, stroke_width=2)
                        for k in (1, 2, 3, 4)])
        wrong = Square(0.8, color=RED, fill_opacity=0.5).move_to(self.corner(0.125, 0.875))
        tag = words("the 1 wrong pair", 24, RED).move_to([-3.9, 0.8, 0])
        arrow = Arrow(tag.get_right(), wrong.get_left(), color=RED, buff=0.1)
        self.play(Create(grid), run_time=1.0)
        self.play(FadeIn(wrong, tag), GrowArrow(arrow), run_time=0.9)

    def scale(self):
        self.clear_stage()
        line, place = number_line(-5, 5, 0.3, 0, 1, (0, 0.5, 1))
        self.play(FadeIn(line), run_time=0.6)
        for value, text, color in ((1, "perfect ranking", GREEN), (0.5, "coin toss", ORANGE), (0, "always backwards", RED)):
            tag = words(text, 26, color).next_to(place(value), UP, buff=0.4)
            self.play(FadeIn(Dot(place(value), radius=0.13, color=color), tag), run_time=0.7)

    def ranking(self):
        self.clear_stage()
        base, normal, fault = self.dots()
        line = DashedLine([-0.6, -0.8, 0], [-0.6, 1.2, 0], color=INK)
        self.play(FadeIn(base, normal, fault), run_time=0.7)
        self.play(Create(line), run_time=0.7)
        self.play(line.animate.shift(RIGHT * 2), run_time=1.0)
        self.play(line.animate.shift(LEFT * 1.4), run_time=0.8)
        self.play(FadeIn(note("moving the line does not change AUC", -1.7)), run_time=0.5)


def flame(color):
    outline = [(0.02, 0.38), (0.08, 0.18), (0.2, 0.02), (0.19, -0.2), (0, -0.3), (-0.19, -0.2), (-0.2, 0.0),
               (-0.11, 0.14), (-0.08, 0.02), (-0.04, 0.2), (0.02, 0.38)]
    return VMobject(color=color, fill_opacity=1, stroke_width=1).set_points_smoothly([[x, y, 0] for x, y in outline])


def toast(color):
    return RoundedRectangle(width=0.42, height=0.45, corner_radius=0.16, color=color, fill_opacity=1)


def alarm():
    case = Circle(radius=0.8, color=INK, stroke_width=5)
    button = Dot(radius=0.18, color=RED)
    waves = VGroup(*[Arc(radius=r, start_angle=a, angle=PI / 3, color=RED)
                     for r in (1.15, 1.45) for a in (-PI / 6, PI * 5 / 6)])
    return VGroup(case, button, waves)


class TprFpr(Term):
    clip = "term_tpr_fpr"
    scenes = ("think", "catch", "false", "tpr", "fpr", "ours", "want")

    def think(self):
        self.alarm = alarm().move_to(UP * 0.8)
        self.play(FadeIn(self.alarm, scale=0.6), run_time=1.2)

    def catch(self):
        self.play(self.alarm.animate.shift(RIGHT * 2.5), run_time=0.7)
        fire = flame(ORANGE).scale(2.2).move_to([-2.8, 0.8, 0])
        self.fire = VGroup(fire, words("real fire: a catch", 28, GREEN).move_to([-2.8, -0.9, 0]))
        self.play(FadeIn(self.fire), Flash(self.alarm[1], color=RED, flash_radius=1.0), run_time=1.0)

    def false(self):
        burnt = toast("#a9713f").scale(3).move_to([-2.8, 0.8, 0])
        other = VGroup(burnt, words("burnt toast: a false alarm", 28, RED).move_to([-2.8, -0.9, 0]))
        self.play(FadeOut(self.fire), FadeIn(other), run_time=0.8)
        self.play(Flash(self.alarm[1], color=RED, flash_radius=1.0), run_time=0.8)

    def tpr(self):
        self.clear_stage()
        fires = VGroup(*[flame(ORANGE if i < 9 else "#465063") for i in range(10)]).arrange(RIGHT, buff=0.35)
        fires.move_to(UP * 2.2)
        self.top = VGroup(fires, words("10 real fires, 9 caught:  TPR = 90%", 30, ORANGE).next_to(fires, DOWN, buff=0.3))
        self.play(LaggedStart(*[FadeIn(f) for f in fires], lag_ratio=0.12), run_time=1.6)
        self.play(FadeIn(self.top[1]), run_time=0.6)

    def fpr(self):
        slices = VGroup(*[toast(RED if i in (4, 13) else "#465063") for i in range(20)])
        slices.arrange_in_grid(rows=2, cols=10, buff=0.3).move_to(DOWN * 0.7)
        text = words("20 harmless cases, 2 rang:  FPR = 10%", 30, RED).next_to(slices, DOWN, buff=0.3)
        self.play(LaggedStart(*[FadeIn(s) for s in slices], lag_ratio=0.07), run_time=1.8)
        self.play(FadeIn(text), run_time=0.6)

    def ours(self):
        self.clear_stage()
        rows = VGroup()
        for i, (left, right, color) in enumerate((("fire", "a trial with a fault", ORANGE),
                                                  ("burnt toast", "a healthy trial", BLUE),
                                                  ("the ringing", "a score above the line", INK))):
            y = 1.8 - 1.2 * i
            rows.add(VGroup(words(left, 30, color).move_to([-3.4, y, 0]),
                            Arrow([-1.3, y, 0], [0.1, y, 0], color=MUTED, buff=0),
                            words(right, 30, color).move_to([3.3, y, 0])))
        self.play(LaggedStart(*[FadeIn(r, shift=RIGHT * 0.2) for r in rows], lag_ratio=0.6), run_time=2.6)

    def want(self):
        self.clear_stage()
        goals = VGroup(card("TPR\n80% or more", ORANGE, 4.0, 2.0, 34), card("FPR\n15% or less", RED, 4.0, 2.0, 34))
        self.play(FadeIn(goals.arrange(RIGHT, buff=1.2).move_to(UP * 0.5)), run_time=0.9)
        self.play(FadeIn(note("measured on fault trials and on healthy units left out of training", -1.6)), run_time=0.5)


class WilcoxonHolm(Term):
    clip = "term_wilcoxon_holm"
    scenes = ("ask", "pairs", "ttest", "bell", "skew", "choose", "nonpara", "cost", "rank", "add_ranks", "luck", "p_value", "many", "holm", "stop")
    CHANGES = (0.5, 1.4, -0.1, 2.0, 0.8, 0.3, 1.7, 1.1)  # after minus before, invented

    def ask(self):
        cards = VGroup(card("before\nthe fault", BLUE, 3.2, 1.6, 30), card("with\nthe fault", ORANGE, 3.2, 1.6, 30))
        cards.arrange(RIGHT, buff=2.0).move_to(UP * 0.5)
        mark = words("?", 90, INK).move_to(UP * 0.5)
        self.play(FadeIn(cards), run_time=0.9)
        self.play(FadeIn(mark, scale=0.5), run_time=0.7)

    def place(self, i, change):
        return np.array([-4.55 + 1.3 * i, -0.6 + 1.3 * change, 0])

    def pairs(self, quick=False):
        self.clear_stage()
        zero = Line([-5.3, -0.6, 0], [5.3, -0.6, 0], color=MUTED)
        self.head = title("change in each pair (8 shown)", 3.1, 26, MUTED)
        self.bars = VGroup()
        for i, v in enumerate(self.CHANGES):
            bar = Rectangle(width=0.7, height=1.3 * abs(v), color=GREEN if v > 0 else RED, fill_opacity=0.8)
            bar.move_to(self.place(i, v / 2))
            self.bars.add(bar)
        self.play(FadeIn(self.head, zero), run_time=0.5)
        self.play(LaggedStart(*[FadeIn(b) for b in self.bars], lag_ratio=0.2), run_time=0.6 if quick else 2.0)

    def ttest(self):
        self.clear_stage()
        box = card("paired t-test", BLUE, 4.6, 1.4, 38).move_to(UP * 1.1)
        how = centred("average change\ncompared with how much the changes vary", 28, INK).move_to(DOWN * 0.7)
        self.play(FadeIn(box), run_time=0.8)
        self.play(FadeIn(how), run_time=0.8)

    def bell(self):
        self.clear_stage()
        curve = FunctionGraph(lambda x: 3.2 * np.exp(-x * x / 3.0) - 1.2, x_range=[-5, 5], color=BLUE)
        base = Line([-5.3, -1.2, 0], [5.3, -1.2, 0], color=MUTED)
        name = words("assumed shape of the changes: a bell (“normal”)", 28, BLUE).move_to(UP * 2.75)
        self.play(FadeIn(base, name), run_time=0.6)
        self.play(Create(curve), run_time=1.6)

    def skew(self):
        self.clear_stage()
        base = Line([-5.3, -1.2, 0], [5.3, -1.2, 0], color=MUTED)
        stacks = (3, 7, 6, 4, 3, 2, 1, 1)  # invented: leaning, with one far value
        dots = VGroup(*[Dot([-4.6 + 0.75 * c, -0.95 + 0.38 * k, 0], radius=0.14, color=ORANGE)
                        for c, n in enumerate(stacks) for k in range(n)])
        wild = Dot([4.6, -0.95, 0], radius=0.16, color=RED)
        name = words("leaning to one side (invented)", 28, ORANGE).move_to(UP * 2.4)
        tag = words("wild value", 26, RED).next_to(wild, UP, buff=0.3)
        self.play(FadeIn(base, name), LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.05), run_time=1.8)
        self.play(FadeIn(wild, tag, scale=2), run_time=0.7)

    def choose(self):
        self.clear_stage()
        first = centred("we have not shown the data is non-normal", 32, INK).move_to(UP * 1.2)
        second = centred("we just do not want the result to depend on it", 32, GREEN).move_to(UP * 0.2)
        third = note("we check it (Shapiro-Wilk) and report it; Wilcoxon either way", -1.3, 26)
        self.play(FadeIn(first), run_time=0.8)
        self.play(FadeIn(second), run_time=0.8)
        self.play(FadeIn(third), run_time=0.6)

    def nonpara(self):
        self.clear_stage()
        head = title("non-parametric: no shape is assumed", 2.75, 30, GREEN)
        values = ("0.3", "0.5", "0.8", "1.1", "9.0")
        top = VGroup(*[words(v, 38, RED if v == "9.0" else INK).move_to([-2.4 + 1.6 * i, 0.9, 0])
                       for i, v in enumerate(values)])
        ranks = VGroup(*[words(str(i + 1), 38, RED if i == 4 else GREEN).move_to([-2.4 + 1.6 * i, -0.8, 0])
                         for i in range(5)])
        names = VGroup(words("changes", 28, MUTED).move_to([-4.7, 0.9, 0]),
                       words("ranks", 28, MUTED).move_to([-4.7, -0.8, 0]))
        self.play(FadeIn(head, top, names[0]), run_time=0.8)
        self.play(FadeIn(names[1]), *[TransformFromCopy(a, b) for a, b in zip(top, ranks)], run_time=1.2)
        self.play(FadeIn(note("9.0 counts only as “the biggest”", -1.9, 26)), run_time=0.6)

    def cost(self):
        self.clear_stage()
        head = title("if the changes really were normal", 2.75, 28, MUTED)
        rows = VGroup()
        for text, share, color, y in (("paired t-test", 1.0, BLUE, 1.2), ("Wilcoxon", 0.955, GREEN, 0.0)):
            bar = Rectangle(width=6 * share, height=0.6, color=color, fill_opacity=0.85, stroke_width=0)
            bar.move_to([-1.8 + 3 * share, y, 0])
            rows.add(VGroup(words(text, 30, color).move_to([-4.0, y, 0]), bar,
                            words("100%" if share == 1 else "95.5%", 30, color).next_to(bar, RIGHT, buff=0.25)))
        self.play(FadeIn(head, rows[0]), run_time=0.7)
        self.play(FadeIn(rows[1]), run_time=0.7)
        self.play(FadeIn(note("large-sample efficiency (about 3/π)\n"
                              "Wilcoxon still needs independent pairs, and changes spread evenly\n"
                              "on both sides of their middle", -1.7, 24)), run_time=0.6)

    def rank(self):
        self.pairs(quick=True)  # bring the bars back after the t-test scenes
        ranks = np.argsort(np.argsort(np.abs(self.CHANGES))) + 1
        self.ranks = VGroup(*[words(str(r), 34).move_to([b.get_x(), -1.3, 0]) for r, b in zip(ranks, self.bars)])
        for i in np.argsort(ranks):
            self.play(FadeIn(self.ranks[i], scale=1.6), run_time=0.3)

    def add_ranks(self):
        self.sums = VGroup(words("went up: 35", 32, GREEN), words("went down: 1", 32, RED)).arrange(RIGHT, buff=1.5)
        self.sums.move_to(DOWN * 2.3)
        self.play(FadeIn(self.sums), run_time=0.9)

    def luck(self):
        self.clear_stage()
        coins = VGroup(*[VGroup(Circle(radius=0.45, color=ORANGE), words("?", 34, ORANGE)) for _ in range(8)])
        coins.arrange(RIGHT, buff=0.3).move_to(UP * 1.4)
        text = centred("if the fault did nothing, each change\nwould go up or down like a coin toss", 28, INK)
        self.play(FadeIn(coins), FadeIn(text.move_to(DOWN * 0.4)), run_time=1.0)
        ups = [VGroup(Circle(radius=0.45, color=GREEN, fill_opacity=0.5), words("up", 24)).move_to(c) for c in coins]
        self.play(LaggedStart(*[Transform(c, u) for c, u in zip(coins, ups)], lag_ratio=0.2), run_time=2.0)

    def p_value(self):
        self.clear_stage()
        # Sums of ranks 1..8 that could go down and add to 1 or less: none, or rank 1 alone.
        chance = sum(sum(c) <= 1 for k in range(9) for c in combinations(range(1, 9), k)) / 2 ** 8
        value = words(f"p = {chance:.3f}", 72, GREEN).move_to(UP * 0.8)
        meaning = centred("how often luck alone would give a result\nat least this one-sided", 28, INK).move_to(DOWN * 0.8)
        self.play(FadeIn(value, scale=1.4), run_time=0.9)
        self.play(FadeIn(meaning), run_time=0.7)

    def many(self):
        self.clear_stage()
        head = title("5 sensor groups × 3 faults = 15 tests", 2.9, 30)
        boxes = VGroup(*[Square(0.8, color=MUTED) for _ in range(15)]).arrange_in_grid(rows=3, cols=5, buff=0.25)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b) for b in boxes], lag_ratio=0.08), run_time=1.6)
        self.play(boxes[8].animate.set_fill(ORANGE, 0.8).set_color(ORANGE), run_time=0.6)
        self.play(FadeIn(words("lucky?", 28, ORANGE).next_to(boxes, RIGHT, buff=0.6)), run_time=0.6)

    def row(self, y, p, bar, verdict, color):
        cells = VGroup(words(p, 30).move_to([-3.6, y, 0]), words(bar, 30, MUTED).move_to([0, y, 0]),
                       words(verdict, 30, color).move_to([3.6, y, 0]))
        return cells

    def holm(self):
        self.clear_stage()
        head = self.row(2.3, "p, smallest first", "bar to beat", "result", INK).set_color(MUTED)
        self.table = VGroup(self.row(1.3, "0.001", "0.05 ÷ 15 = 0.0033", "passes", GREEN),
                            self.row(0.4, "0.002", "0.05 ÷ 14 = 0.0036", "passes", GREEN))
        self.play(FadeIn(head), run_time=0.5)
        self.play(FadeIn(self.table[0]), run_time=0.9)
        self.play(FadeIn(self.table[1]), run_time=0.9)

    def stop(self):
        third = self.row(-0.5, "0.020", "0.05 ÷ 13 = 0.0038", "fails: stop", RED)
        self.play(FadeIn(third), run_time=0.8)
        self.play(FadeIn(note("this one and all larger p-values do not count\n(these p-values are invented)", -1.8)),
                  run_time=0.6)


def expected(n):
    """Where the sorted values of a perfect bell of this size would sit."""
    return stats.norm.ppf((np.arange(1, n + 1) - 0.375) / (n + 0.25))


class ShapiroWilk(Term):
    clip = "term_shapiro_wilk"
    scenes = ("ask", "name", "sort", "where", "plot", "fit", "bend", "reject", "not_proof", "few", "study",
              "advance")
    # invented changes: one set roughly bell-shaped, one leaning to the right
    BELL = expected(20) * 1.0 + np.random.default_rng(2).normal(0, 0.12, 20)
    LEAN = np.exp(expected(20) * 0.9) + np.random.default_rng(5).normal(0, 0.05, 20)
    FEW = np.array([0.4, 0.6, 0.9, 1.3, 1.9, 3.0])

    def strip(self, values, y, color=ORANGE):
        low, high = values.min(), values.max()
        return VGroup(*[Dot([-4.5 + 9 * (v - low) / (high - low), y, 0], radius=0.11, color=color) for v in values])

    def ask(self):
        curve = FunctionGraph(lambda x: 1.9 * np.exp(-x * x / 3.0) + 0.2, x_range=[-5, 5], color=BLUE)
        dots = self.strip(self.BELL, -0.7)
        name = words("20 changes (invented)", 26, ORANGE).move_to(DOWN * 1.45)
        self.play(LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.05), FadeIn(name), run_time=1.2)
        self.play(Create(curve), FadeIn(words("?", 60, BLUE).move_to([3.0, 1.9, 0])), run_time=1.4)

    def name(self):
        self.clear_stage()
        box = card("Shapiro-Wilk test", GREEN, 6.0, 1.4, 40).move_to(UP * 0.9)
        question = centred("could these values have come\nfrom a normal (bell) distribution?", 30, INK)
        self.play(FadeIn(box), run_time=0.8)
        self.play(FadeIn(question.move_to(DOWN * 0.9)), run_time=0.8)

    def sort(self):
        self.clear_stage()
        order = np.random.default_rng(8).permutation(20)
        low = self.BELL.min()
        bars = []
        for slot, i in enumerate(order):
            height = 0.25 + 0.75 * (self.BELL[i] - low)
            bar = Rectangle(width=0.36, height=height, color=ORANGE, fill_opacity=0.85, stroke_width=0)
            bars.append(bar.move_to([-4.75 + 0.5 * slot, -1.8 + height / 2, 0]))
        self.play(FadeIn(*bars), run_time=0.8)
        self.play(*[bar.animate.set_x(-4.75 + 0.5 * i) for bar, i in zip(bars, order)], run_time=2.0)

    def where(self):
        self.clear_stage()
        curve = FunctionGraph(lambda x: 2.6 * np.exp(-x * x / 4.0) - 0.7, x_range=[-5, 5], color=BLUE)
        base = Line([-5.3, -0.7, 0], [5.3, -0.7, 0], color=MUTED)
        ticks = VGroup(*[Line([1.41 * q, -0.95, 0], [1.41 * q, -0.45, 0], color=GREEN) for q in expected(20)])
        self.play(FadeIn(base), Create(curve), run_time=1.1)
        self.play(LaggedStart(*[Create(t) for t in ticks], lag_ratio=0.1), run_time=1.8)
        self.play(FadeIn(words("crowded in the middle, spread out at the ends", 26, GREEN).move_to(DOWN * 1.7)),
                  run_time=0.6)

    def qq(self, values):
        """Dots of sorted value against expected position, and the straight line through them."""
        x, y = expected(len(values)), np.sort(values)
        slope, start = np.polyfit(x, y, 1)
        low, high = min(y.min(), start + slope * x[0]), max(y.max(), start + slope * x[-1])

        def at(a, b):
            return np.array([-3.4 + 4.6 * (a + 2.1) / 4.2, -1.85 + 3.9 * (b - low) / (high - low), 0])
        dots = VGroup(*[Dot(at(a, b), radius=0.09, color=ORANGE) for a, b in zip(x, y)])
        line = Line(at(x[0], start + slope * x[0]), at(x[-1], start + slope * x[-1]), color=GREEN)
        return dots, line

    def score(self, values, color):
        w, p = stats.shapiro(values)
        return centred(f"W = {w:.2f}\np = {p:.3f}" if p >= 0.001 else f"W = {w:.2f}\np below 0.001", 38, color)

    def plot(self):
        self.clear_stage()
        axes = VGroup(Line([-3.6, -2.05, 0], [1.5, -2.05, 0], color=MUTED),
                      Line([-3.6, -2.05, 0], [-3.6, 2.3, 0], color=MUTED))
        names = VGroup(words("where a bell puts it", 22, MUTED).move_to([-1.1, -2.45, 0]),
                       centred("our sorted\nvalues", 24, ORANGE).move_to([-4.9, 0.2, 0]))
        self.axes = VGroup(axes, names)
        self.dots, self.line = self.qq(self.BELL)
        self.play(FadeIn(self.axes), run_time=0.6)
        self.play(LaggedStart(*[FadeIn(d) for d in self.dots], lag_ratio=0.08), run_time=1.6)
        self.play(Create(self.line), run_time=0.8)

    def fit(self):
        self.value = self.score(self.BELL, GREEN).move_to([4.1, 0.6, 0])
        self.play(FadeIn(self.value, scale=1.3), run_time=0.9)

    def bend(self):
        dots, line = self.qq(self.LEAN)
        value = self.score(self.LEAN, RED).move_to([4.1, 0.6, 0])
        self.play(Transform(self.dots, dots), Transform(self.line, line), FadeOut(self.value), run_time=1.8)
        self.play(FadeIn(value), run_time=0.7)
        self.value = value

    def reject(self):
        verdict = centred("below 0.05:\nevidence against\na bell", 28, RED).next_to(self.value, DOWN, buff=0.5)
        self.play(FadeIn(verdict), Indicate(self.value, color=RED), run_time=1.4)

    def not_proof(self):
        self.clear_stage()
        left = card("p below 0.05\nevidence it is\nnot a bell", RED, 4.4, 2.2, 32).move_to([-2.8, 0.4, 0])
        right = card("p 0.05 or more\nno evidence against\n(not proof)", GREEN, 4.4, 2.2, 32).move_to([2.8, 0.4, 0])
        self.play(FadeIn(left), run_time=0.8)
        self.play(FadeIn(right), run_time=0.8)

    def few(self):
        self.clear_stage()
        dots = self.strip(self.FEW, 0.9)
        name = words("only 6 values, clearly leaning (invented)", 28, ORANGE).move_to(UP * 2.3)
        w, p = stats.shapiro(self.FEW)
        value = words(f"W = {w:.2f}, p = {p:.2f}", 44, INK).move_to(DOWN * 0.5)
        verdict = words("passes, although they lean: too few to tell", 28, MUTED).move_to(DOWN * 1.6)
        self.play(FadeIn(dots, name), run_time=0.8)
        self.play(FadeIn(value), run_time=0.8)
        self.play(FadeIn(verdict), run_time=0.7)

    def study(self):
        self.clear_stage()
        rows = VGroup(card("H1a: after minus before\n5 sensor groups × 3 faults", BLUE, 5.4, 1.4, 28),
                      card("H1b: gain from vibration\neach unit × each fault", BLUE, 5.4, 1.4, 28))
        rows.arrange(DOWN, buff=0.6).move_to([-3.0, 0.3, 0])
        target = card("Wilcoxon\nsigned-rank", GREEN, 3.4, 1.6, 34).move_to([3.9, 0.3, 0])
        arrows = VGroup(*[Arrow(r.get_right(), target.get_left(), color=MUTED, buff=0.2) for r in rows])
        self.play(FadeIn(rows), run_time=0.7)
        self.play(*[GrowArrow(a) for a in arrows], FadeIn(target), run_time=1.0)
        self.play(FadeIn(note("Shapiro-Wilk is printed beside the results, as a description", -2.3)), run_time=0.6)

    def advance(self):
        self.clear_stage()
        first = card("test fixed\nin the plan", GREEN, 3.6, 1.6, 32).move_to([-3.4, 0.5, 0])
        then = card("then look\nat the data", BLUE, 3.6, 1.6, 32).move_to([3.4, 0.5, 0])
        arrow = Arrow(first.get_right(), then.get_left(), color=MUTED, buff=0.2)
        self.play(FadeIn(first), run_time=0.6)
        self.play(GrowArrow(arrow), FadeIn(then), run_time=0.9)
        self.play(FadeIn(note("choosing a test after a normality check can distort the p-value", -1.6, 26)),
                  run_time=0.6)


class Bootstrap(Term):
    clip = "term_bootstrap"
    scenes = ("sure", "once", "redraw", "hat_draws", "twice", "again", "spread", "narrow",
              "careful", "fixed", "repeat", "coverage")
    VALUES = np.array([4.1, 5.0, 3.6, 6.2, 4.8, 5.5, 3.9, 5.1])  # invented

    def ball(self, i, color=BLUE):
        return VGroup(Circle(radius=0.42, color=color, fill_opacity=0.35), words(str(i + 1), 28))

    def sure(self):
        self.answer = words(f"average = {self.VALUES.mean():.2f}", 56, ORANGE).move_to(UP * 0.8)
        mark = words("how sure?", 36, INK).move_to(DOWN * 0.8)
        self.play(FadeIn(self.answer), run_time=0.8)
        self.play(FadeIn(mark, shift=UP * 0.2), run_time=0.8)

    def once(self):
        self.clear_stage()
        self.data = VGroup(*[self.ball(i) for i in range(8)]).arrange(RIGHT, buff=0.35).move_to(UP * 1.8)
        self.name = words("the 8 results we have", 26, MUTED).next_to(self.data, UP, buff=0.3)
        self.play(FadeIn(self.data, self.name), run_time=1.0)

    def redraw(self):
        hat = VGroup(Rectangle(width=2.2, height=1.3, color=INK, fill_opacity=0.15),
                     Line([-1.6, 0.65, 0], [1.6, 0.65, 0], color=INK, stroke_width=10)).move_to([-4.6, -0.6, 0])
        self.hat = VGroup(hat, words("the hat", 24, MUTED).next_to(hat, DOWN, buff=0.15))
        self.play(FadeIn(self.hat), run_time=0.7)
        self.play(*[TransformFromCopy(b, b.copy().move_to([-4.6, -0.5, 0]).set_opacity(0)) for b in self.data],
                  run_time=1.4)

    def draw(self, picks):
        return VGroup(*[self.ball(i, GREEN).move_to([-2.4 + 1.0 * k, -0.6, 0]) for k, i in enumerate(picks)])

    def hat_draws(self):
        """Draw eight times from the hat, returning each name before the next draw."""
        self.picks = [2, 5, 2, 7, 0, 5, 3, 2]
        self.drawn = self.draw(self.picks)
        for ball, i in zip(self.drawn, self.picks):
            self.play(TransformFromCopy(self.data[i], ball), run_time=0.45)

    def twice(self):
        counts = np.bincount(self.picks, minlength=8)
        again = [b for b, i in zip(self.drawn, self.picks) if counts[i] > 1]
        self.play(*[Indicate(b, color=ORANGE) for b in again], run_time=1.2)
        self.play(*[self.data[i].animate.set_opacity(0.2) for i in np.flatnonzero(counts == 0)], run_time=0.9)

    def again(self):
        self.clear_stage()
        rng = np.random.default_rng(1)
        self.means = rng.choice(self.VALUES, (2000, 8)).mean(axis=1)
        heights, edges = np.histogram(self.means, bins=25)
        low, high = edges[0], edges[-1]
        self.place = lambda v: -5 + 10 * (v - low) / (high - low)
        self.bars = VGroup()
        for h, a, b in zip(heights, edges, edges[1:]):
            height = max(3.6 * h / heights.max(), 0.02)
            bar = Rectangle(width=self.place(b) - self.place(a) - 0.05, height=height, color=BLUE, fill_opacity=0.8,
                            stroke_width=0)
            self.bars.add(bar.move_to([(self.place(a) + self.place(b)) / 2, -1.6 + height / 2, 0]))
        self.head = title("2,000 new averages", 2.7)
        self.play(FadeIn(self.head), LaggedStart(*[GrowFromEdge(b, DOWN) for b in self.bars], lag_ratio=0.08),
                  run_time=3.0)

    def spread(self):
        a, b = np.percentile(self.means, [5, 95])
        span = DoubleArrow([self.place(a), -1.9, 0], [self.place(b), -1.9, 0], color=ORANGE, buff=0, tip_length=0.2)
        name = words(f"middle 90%: {a:.2f} to {b:.2f}", 28, ORANGE).move_to(DOWN * 2.45)
        outside = [bar for bar in self.bars if not self.place(a) <= bar.get_x() <= self.place(b)]
        self.play(*[bar.animate.set_opacity(0.2) for bar in outside], run_time=0.8)
        self.play(FadeIn(span, name), run_time=0.8)

    def narrow(self):
        self.clear_stage()
        rows = VGroup()
        for text, half, color, y in (("steadier", 1.0, GREEN, 1.3), ("less sure", 3.6, ORANGE, -0.3)):
            bar = VGroup(Line([-half, y, 0], [half, y, 0], color=color, stroke_width=8), Dot([0, y, 0], radius=0.13, color=color))
            rows.add(VGroup(bar, words(text, 30, color).move_to([-5.2, y, 0])))
        self.play(FadeIn(rows), run_time=1.0)
        self.play(FadeIn(note("in our study we redraw pairs of trials, or whole units;\nwe report a 90% or 95% range", -1.9)),
                  run_time=0.6)

    def interval(self, centre, y, color, width=6):
        """A range of fixed length around `centre`, with its middle marked."""
        return VGroup(Line([centre - 1.3, y, 0], [centre + 1.3, y, 0], color=color, stroke_width=width),
                      Dot([centre, y, 0], radius=width * 0.011, color=color))

    def careful(self):
        self.clear_stage()
        self.one = self.interval(0.7, 0.4, ORANGE, 10)
        name = words("our one 95% range", 28, ORANGE).next_to(self.one, UP, buff=0.3).shift(RIGHT * 1.2)
        self.claim = words("“95% chance the true value is in here”", 30, INK).move_to(DOWN * 1.3)
        self.play(FadeIn(self.one, name), run_time=0.8)
        self.play(FadeIn(self.claim), run_time=0.7)
        cross = words("that is not what it means", 30, RED).next_to(self.claim, DOWN, buff=0.35)
        self.play(FadeIn(cross), self.claim.animate.set_opacity(0.45), run_time=0.7)
        self.gone = VGroup(name, self.claim, cross)

    def fixed(self):
        self.truth = DashedLine([0, -2.3, 0], [0, 2.2, 0], color=INK)
        name = words("true value: fixed, and unknown to us", 26, INK).move_to(UP * 2.65)
        self.play(FadeOut(self.gone), run_time=0.3)
        self.play(Create(self.truth), FadeIn(name), run_time=1.0)
        self.play(FadeIn(words("it is inside or outside; we just cannot see which", 26, MUTED).move_to(DOWN * 2.65)),
                  run_time=0.6)
        self.label = name

    def repeat(self):
        self.clear_stage(self.truth, self.label)
        centres = np.random.default_rng(3).uniform(-1.1, 1.1, 20)  # invented studies
        centres[13] = 2.1  # the one that misses
        self.centres = centres
        self.ranges = VGroup(*[self.interval(c, 1.9 - 0.21 * k, BLUE) for k, c in enumerate(centres)])
        self.play(LaggedStart(*[FadeIn(r) for r in self.ranges], lag_ratio=0.2), run_time=3.0)

    def coverage(self):
        self.play(*[r.animate.set_color(GREEN if abs(c) <= 1.3 else RED)
                    for r, c in zip(self.ranges, self.centres)], run_time=1.0)
        left = centred("19 of these 20\nhold it\n(invented)", 28, GREEN).move_to([-4.6, 0.3, 0])
        right = centred("we only ever\nsee one of them", 28, ORANGE).move_to([4.6, 0.3, 0])
        self.play(FadeIn(left), run_time=0.7)
        self.play(FadeIn(right), run_time=0.7)
        self.play(FadeIn(words("a 90% range works the same way: about 90 in 100", 24, MUTED).move_to(DOWN * 2.65)),
                  run_time=0.5)


class Pca(Term):
    clip = "term_pca"
    scenes = ("many", "together", "first", "second", "shadow", "mix", "weights", "square",
              "shares", "caution", "keep", "fewer",
              "photo", "layers", "sharpen", "enough", "detail")

    def many(self):
        cells = VGroup(*[VGroup(Square(0.9, color=BLUE), words(str(i), 24)) for i in range(1, 21)])
        cells.arrange_in_grid(rows=2, cols=10, buff=0.15).move_to(UP * 0.5)
        self.play(LaggedStart(*[FadeIn(c) for c in cells], lag_ratio=0.08), run_time=2.0)

    def together(self):
        self.clear_stage()
        rng = np.random.default_rng(4)
        x = rng.normal(0, 1.5, 45)
        self.points = np.c_[x, 0.55 * x + rng.normal(0, 0.4, 45)]
        self.points -= self.points.mean(0)
        self.centre = np.array([0, 0.3, 0])
        self.dots = VGroup(*[Dot(self.centre + [px, py, 0], radius=0.08, color=BLUE) for px, py in self.points])
        head = title("two of the numbers, one dot per window", 3.1, 26, MUTED)
        self.head = head
        self.play(FadeIn(head), LaggedStart(*[FadeIn(d) for d in self.dots], lag_ratio=0.04), run_time=2.0)
        _, _, rows = np.linalg.svd(self.points)
        self.axis1, self.axis2 = [np.array([*v, 0]) * (1 if v[0] > 0 else -1) for v in rows]

    def first(self):
        self.line1 = DoubleArrow(self.centre - 4.4 * self.axis1, self.centre + 4.4 * self.axis1, color=ORANGE, buff=0,
                                 tip_length=0.2)
        self.tag1 = words("PC1", 30, ORANGE).next_to(self.line1.get_end(), RIGHT, buff=0.2)
        self.play(Create(self.line1), FadeIn(self.tag1), run_time=1.6)

    def second(self):
        self.line2 = DoubleArrow(self.centre - 1.4 * self.axis2, self.centre + 1.4 * self.axis2, color=GREEN, buff=0,
                                 tip_length=0.2)
        end = max((self.line2.get_start(), self.line2.get_end()), key=lambda p: p[1])
        self.tag2 = words("PC2", 30, GREEN).next_to(end, UP, buff=0.15)
        self.play(Create(self.line2), FadeIn(self.tag2), run_time=1.4)

    def shadow(self):
        self.play(FadeOut(self.line2, self.tag2), run_time=0.4)
        flat = [self.centre + np.dot([px, py, 0], self.axis1) * self.axis1 for px, py in self.points]
        self.play(*[d.animate.move_to(p) for d, p in zip(self.dots, flat)], run_time=2.2)

    # PC1 of an invented five-number example
    LOADINGS = (0.564, 0.541, 0.496, 0.279, 0.256)

    def formula(self, weights):
        terms = VGroup(*[words(f"{w} × {name}", 32, ORANGE if w == "?" else INK)
                         for w, name in zip(weights, "ABCDE")])
        for term in terms[1:]:
            term.become(VGroup(words("+", 32, MUTED), term.copy()).arrange(RIGHT, buff=0.22))
        return VGroup(words("PC1 =", 34, ORANGE), *terms).arrange(RIGHT, buff=0.22).move_to(UP * 0.6)

    def mix(self):
        self.clear_stage()
        self.recipe = self.formula("?????")
        head = title("invented example: five numbers, A to E", 2.6, 26, MUTED)
        self.play(FadeIn(head), run_time=0.5)
        self.play(FadeIn(self.recipe), run_time=1.0)

    def weights(self):
        filled = self.formula([f"{w:.3f}" for w in self.LOADINGS])
        self.play(FadeOut(self.recipe), FadeIn(filled), run_time=1.0)
        self.recipe = filled
        self.play(FadeIn(words("these five weights are the loadings of PC1 (its eigenvector)", 26, GREEN)
                         .move_to(DOWN * 0.7)), run_time=0.8)

    def square(self):
        self.clear_stage()
        step = words("A:   0.564 × 0.564 = 0.318", 40).move_to(UP * 0.8)
        result = words("31.8% of PC1", 48, GREEN).move_to(DOWN * 0.6)
        self.play(FadeIn(step), run_time=0.8)
        self.play(FadeIn(result, scale=1.3), run_time=0.8)

    def shares(self):
        self.clear_stage()
        bars = VGroup()
        for i, (name, w) in enumerate(zip("ABCDE", self.LOADINGS)):
            share = 100 * w ** 2
            height = 0.11 * share
            x = -4 + 2 * i
            bar = Rectangle(width=1.1, height=height, color=BLUE, fill_opacity=0.85, stroke_width=0)
            bar.move_to([x, -1.7 + height / 2, 0])
            bars.add(VGroup(bar, words(f"{share:.1f}%", 28).next_to(bar, UP, buff=0.15),
                            words(name, 28, MUTED).move_to([x, -2.0, 0])))
        head = title("share of each number in PC1 (total 100%, after rounding)", 2.6, 26, MUTED)
        self.play(FadeIn(head), LaggedStart(*[FadeIn(b, shift=UP * 0.2) for b in bars], lag_ratio=0.2),
                  run_time=2.0)

    def caution(self):
        self.play(FadeIn(words("PCA never sees which trials had a fault", 28, RED).move_to([3.0, 1.9, 0])),
                  run_time=0.8)

    def keep(self):
        self.clear_stage()
        shares = np.array([34, 21, 14, 10, 7, 5, 4, 3, 2])  # invented; the rest add nothing to the picture
        total = np.cumsum(shares)
        bars = VGroup()
        for i, t in enumerate(total):
            height = 4.0 * t / 100
            color = GREEN if i <= int(np.argmax(total >= 95)) else "#465063"
            bar = Rectangle(width=0.7, height=height, color=color, fill_opacity=0.85, stroke_width=0)
            bars.add(bar.move_to([-4 + i, -1.7 + height / 2, 0]))
        need = DashedLine([-4.6, -1.7 + 3.8, 0], [4.6, -1.7 + 3.8, 0], color=ORANGE)
        tag = words("95%", 28, ORANGE).next_to(need, RIGHT, buff=0.2)
        name = words("spread covered as components are added (invented)", 24, MUTED).move_to(DOWN * 2.3)
        self.play(FadeIn(name), Create(need), FadeIn(tag), run_time=0.7)
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.25), run_time=2.4)

    def fewer(self):
        self.clear_stage()
        before = card("20 numbers", BLUE, 3.6, 1.6, 36).move_to([-3.6, 0.5, 0])
        after = card("fewer numbers", GREEN, 3.6, 1.6, 36).move_to([3.6, 0.5, 0])
        arrow = Arrow(before.get_right(), after.get_left(), color=MUTED, buff=0.2)
        self.play(FadeIn(before), run_time=0.6)
        self.play(GrowArrow(arrow), FadeIn(after), run_time=1.0)

    def picture(self, pixels, x, y=0.45, side=3.6):
        image = ImageMobject(np.clip(pixels, 0, 255).astype(np.uint8))
        image.set_resampling_algorithm(RESAMPLING_ALGORITHMS["nearest"])
        image.height = side
        return image.move_to([x, y, 0])

    def rank_k(self, k):
        u, s, vt = self.svd
        return (u[:, :k] * s[:k]) @ vt[:k]

    def caption(self, text, x, y=-1.8, color=INK):
        return centred(text, 26, color).move_to([x, y, 0])

    def photo(self):
        self.clear_stage()
        self.pixels = drawn_photo()
        self.svd = np.linalg.svd(self.pixels)
        self.original = self.picture(self.pixels, -3.2)
        text = centred("64 × 64 pixels\n= 4,096 numbers", 32, BLUE).move_to([2.8, 0.45, 0])
        self.play(FadeIn(self.original), run_time=0.9)
        self.play(FadeIn(text), run_time=0.7)

    def layers(self):
        self.clear_stage()
        u, s, vt = self.svd
        for number, x in zip((1, 2, 3), (-4.2, 0, 4.2)):
            layer = s[number - 1] * np.outer(u[:, number - 1], vt[number - 1])
            shown = layer if number == 1 else 128 + layer  # later layers add and subtract
            self.play(FadeIn(self.picture(shown, x, 0.5, 3.0), self.caption(f"layer {number}", x, -1.5)), run_time=0.8)

    def sharpen(self):
        self.clear_stage()
        for k, x in zip((1, 4, 8), (-4.2, 0, 4.2)):
            name = self.caption(f"first {k} layer{'s' if k > 1 else ''}", x, -1.5, GREEN)
            self.play(FadeIn(self.picture(self.rank_k(k), x, 0.5, 3.0), name), run_time=0.9)

    def enough(self):
        self.clear_stage()
        left = self.picture(self.pixels, -3.2)
        right = self.picture(self.rank_k(8), 3.2)
        a = self.caption("original: 4,096 numbers", -3.2, -1.75, BLUE)
        b = self.caption("8 layers: 8 × 129 = 1,032", 3.2, -1.75, GREEN)
        self.play(FadeIn(left, a), run_time=0.8)
        self.play(FadeIn(right, b), run_time=0.8)
        self.play(FadeIn(note("PCA works the same way, after first subtracting the average", -2.55)), run_time=0.6)
        self.pair = (left, right)

    def detail(self):
        row, col = SPECK
        rings = []
        for image in self.pair:
            spot = image.get_corner(UL) + np.array([(col + 0.5) * 3.6 / 64, -(row + 0.5) * 3.6 / 64, 0])
            rings.append(Circle(radius=0.22, color=RED, stroke_width=6).move_to(spot))
        self.play(Create(rings[0]), run_time=0.8)
        self.play(Create(rings[1]), run_time=0.8)
        self.play(FadeIn(words("the faint dot has mostly faded", 28, RED).move_to([0, 2.75, 0])), run_time=0.6)


SPECK = (8, 46)  # row and column of the one-pixel detail


def drawn_photo():
    """A small drawn scene: sky, sun, house, grass and one tiny bright dot."""
    size = 64
    y, x = np.mgrid[0:size, 0:size]
    image = 150.0 - y * 0.9
    image[(x - 13) ** 2 + (y - 13) ** 2 <= 49] = 245
    image[y >= 50] = 70
    image[(y >= 30) & (y < 52) & (x >= 22) & (x < 50)] = 200
    image[(y >= 17) & (y < 30) & (np.abs(x - 35.5) <= (y - 17) * 1.25)] = 55
    image[(y >= 39) & (y < 52) & (x >= 32) & (x < 39)] = 40
    for left in (25, 42):
        image[(y >= 35) & (y < 41) & (x >= left) & (x < left + 5)] = 100
    image[SPECK] = 210
    return image


class Pmv(Term):
    clip = "term_pmv"
    scenes = ("feel", "vote", "ends", "zero", "air", "body", "fixed", "one")

    def person(self, color):
        head = Circle(radius=0.22, color=color, fill_opacity=1)
        body = RoundedRectangle(width=0.5, height=0.7, corner_radius=0.18, color=color, fill_opacity=1)
        return VGroup(head, body.next_to(head, DOWN, buff=0.05))

    def feel(self):
        self.crowd = VGroup(*[self.person(BLUE) for _ in range(7)]).arrange(RIGHT, buff=0.6).move_to(UP * 2.0)
        room = Rectangle(width=8.5, height=2.2, color=MUTED).move_to(UP * 2.0)
        self.room = room
        self.play(FadeIn(room), LaggedStart(*[FadeIn(p) for p in self.crowd], lag_ratio=0.15), run_time=1.8)

    def vote(self):
        self.line, self.place = number_line(-5, 5, -0.6, -3, 3, (-3, -2, -1, 0, 1, 2, 3))
        self.play(FadeIn(self.line), run_time=0.7)
        votes = (-1, 0, 0, 1, 0, -1, 1)
        stack = {}
        balls = []
        for person, v in zip(self.crowd, votes):
            stack[v] = stack.get(v, 0) + 1
            balls.append((person, self.place(v) + UP * 0.28 * stack[v]))
        self.votes = VGroup(*[Dot(p.get_center(), radius=0.12, color=ORANGE) for p, _ in balls])
        self.play(*[d.animate.move_to(target) for d, (_, target) in zip(self.votes, balls)], run_time=1.6)

    def ends(self):
        cold = words("cold", 30, BLUE).next_to(self.place(-3), DOWN, buff=0.7)
        hot = words("hot", 30, ORANGE).next_to(self.place(3), DOWN, buff=0.7)
        self.play(FadeIn(cold), run_time=0.6)
        self.wait(0.8)
        self.play(FadeIn(hot), run_time=0.6)

    def zero(self):
        neutral = words("neutral", 30, GREEN).next_to(self.place(0), DOWN, buff=0.7)
        ring = Circle(radius=0.3, color=GREEN).move_to(self.place(0))
        self.play(Create(ring), FadeIn(neutral), run_time=1.0)

    def inputs(self, names, color, y):
        return VGroup(*[card(n, color, 3.4, 1.1, 28) for n in names]).arrange(RIGHT, buff=0.4).move_to(UP * y)

    def air(self):
        self.clear_stage()
        self.top = self.inputs(("air\ntemperature", "humidity", "air\nspeed"), BLUE, 2.1)
        self.play(LaggedStart(*[FadeIn(c) for c in self.top], lag_ratio=0.6), run_time=2.6)

    def body(self):
        self.low = self.inputs(("how active\nyou are", "what you\nwear"), ORANGE, 0.3)
        self.play(LaggedStart(*[FadeIn(c) for c in self.low], lag_ratio=0.6), run_time=1.8)

    def fixed(self):
        new = self.inputs(("seated work\n1.1 met", "light clothes\n0.7 clo"), ORANGE, 0.3)
        self.play(Transform(self.low, new), run_time=1.0)
        extra = note("radiant temperature is taken equal to air temperature (ISO 7730)", -1.2, 22)
        self.play(FadeIn(extra), run_time=0.6)
        self.extra = extra

    def one(self):
        self.play(FadeOut(self.extra), run_time=0.3)
        out = card("PMV: one number", GREEN, 4.6, 1.2, 34).move_to(DOWN * 1.8)
        arrow = Arrow([0, -0.35, 0], out.get_top(), color=MUTED, buff=0.05)
        self.play(GrowArrow(arrow), FadeIn(out), run_time=1.2)


class ZScore(Term):
    clip = "term_z_score"
    paced = True
    scenes = ("tall", "depends", "average", "spread_step", "count", "typical", "ours", "why", "units", "raw",
              "wander", "halves", "drown", "most", "rest", "healthy", "reuse", "limits")
    MEAN, SD = 165, 6  # invented class heights

    def tall(self):
        self.mine = words("180 cm", 70, ORANGE).move_to(UP * 0.8)
        self.ask = words("tall?", 40).move_to(DOWN * 0.7)
        self.play(FadeIn(self.mine), run_time=0.8)
        self.play(FadeIn(self.ask), run_time=0.7)

    def depends(self):
        line, self.place = number_line(-5.4, 5.4, -0.8, 147, 189, (150, 156, 165, 171, 180, 186), "")
        rng = np.random.default_rng(2)
        heights = np.clip(rng.normal(self.MEAN, self.SD, 30), 150, 178)
        stack, dots = {}, VGroup()
        for h in heights:
            k = int(round(h / 2))
            stack[k] = stack.get(k, 0) + 1
            dots.add(Dot(self.place(2 * k) + UP * 0.25 * stack[k], radius=0.1, color=BLUE))
        self.dots = dots
        me = Dot(self.place(180) + UP * 0.25, radius=0.16, color=ORANGE)
        self.play(FadeOut(self.ask), self.mine.animate.scale(0.4).next_to(me, UP, buff=0.2), FadeIn(line, me),
                  run_time=1.0)
        self.play(LaggedStart(*[FadeIn(d) for d in dots], lag_ratio=0.05), run_time=1.6)

    def average(self):
        self.mean_line = DashedLine(self.place(165) + DOWN * 0.1, self.place(165) + UP * 2.9, color=GREEN)
        tag = words("class average: 165 cm", 28, GREEN).next_to(self.mean_line, UP, buff=0.1)
        self.play(Create(self.mean_line), FadeIn(tag), run_time=1.4)

    def count(self):
        for k in range(3):
            start, end = 165 + 6 * k, min(171 + 6 * k, 180)
            arc = CurvedArrow(self.place(start) + DOWN * 0.75, self.place(end) + DOWN * 0.75, angle=PI / 3,
                              color=ORANGE, tip_length=0.16)
            self.play(Create(arc), run_time=0.5)
        result = words("z = (180 − 165) ÷ 6 = 2.5", 34, ORANGE).move_to(DOWN * 2.45)
        self.play(FadeIn(result), run_time=0.8)

    def typical(self):
        self.clear_stage()
        line, place = number_line(-5, 5, 0.2, 0, 3, (0, 1, 2, 3))
        name = words("size of z", 24, MUTED).move_to(DOWN * 0.9)
        self.play(FadeIn(line, name), run_time=0.7)
        for value, text, color in ((0, "typical", GREEN), (2.5, "180 cm", ORANGE), (3, "very unusual", RED)):
            tag = words(text, 28, color).next_to(place(value), UP, buff=0.4 if value < 3 else 1.1)
            self.play(FadeIn(Dot(place(value), radius=0.15, color=color), tag), run_time=0.8)

    def ours(self):
        self.clear_stage()
        formula = words("z = | reading − healthy average | ÷ healthy spread", 34, INK).move_to(UP * 0.9)
        self.play(FadeIn(formula), run_time=1.0)
        self.play(FadeIn(note("spread = standard deviation\nhere we look at the size; scaling for models keeps up or down", -0.6)),
                  run_time=0.7)

    def spread_step(self):
        band = Rectangle(width=(self.place(171) - self.place(159))[0], height=2.4, color=ORANGE, fill_opacity=0.15,
                         stroke_width=0).move_to(self.place(165) + UP * 1.2)
        tag = words("usual difference: 6 cm", 26, ORANGE).next_to(self.place(150), UP, buff=2.0)
        self.play(FadeIn(band), FadeIn(tag), run_time=1.4)


    def why(self):
        self.clear_stage()
        self.play(FadeIn(words("Why scale for machine learning?", 46, ORANGE)), run_time=1.0)

    def units(self):
        self.clear_stage()
        row = VGroup(*[card(t, BLUE, 3.0, 1.2, 28) for t in
                       ("temperature\n°C", "humidity\n%RH", "current\namps", "vibration\nhertz")])
        self.play(LaggedStart(*[FadeIn(c) for c in row.arrange(RIGHT, buff=0.3)], lag_ratio=0.3), run_time=1.8)

    def pair(self, values, labels, scale):
        """Two bars side by side: vibration frequency and current."""
        group = VGroup()
        for x, value, label, color in zip((-3.0, 3.0), values, labels, (BLUE, ORANGE)):
            bar = Rectangle(width=1.6, height=value * scale, color=color, fill_opacity=0.6)
            bar.move_to([x, -1.2 + value * scale / 2, 0])
            group.add(VGroup(bar, words(label, 30, color).next_to(bar, UP, buff=0.15)))
        return group

    def names(self):
        return VGroup(words("vibration frequency", 26).move_to([-3.0, -1.6, 0]),
                      words("current", 26).move_to([3.0, -1.6, 0]))

    def raw(self):
        self.clear_stage()
        self.bars = self.pair((2, 0.8), ("changed 2 Hz", "changed 0.8 A"), 1.3)
        self.play(FadeIn(self.names()), *[FadeIn(b, shift=UP * 0.3) for b in self.bars], run_time=1.2)

    def wander(self):
        usual = VGroup(words("usually wanders by 4 Hz", 24, MUTED).move_to([-3.0, -2.15, 0]),
                       words("usually wanders by 0.4 A", 24, MUTED).move_to([3.0, -2.15, 0]))
        self.play(FadeIn(usual), run_time=1.0)

    def halves(self):
        steps = self.pair((0.5, 2), ("z = 2 ÷ 4 = 0.5", "z = 0.8 ÷ 0.4 = 2"), 1.3)
        self.play(*[Transform(a, b) for a, b in zip(self.bars, steps)], run_time=1.6)

    def drown(self):
        self.clear_stage()
        big = words("1500", 120, BLUE).move_to([-2.0, 0.3, 0])
        small = words("0.4", 36, ORANGE).move_to([3.0, 0.3, 0])
        self.play(FadeIn(big, small), run_time=0.8)
        self.play(FadeIn(note("without scaling, the big column gets the most say", -1.6)), run_time=0.7)

    def model_row(self, name, how, color, y):
        row = VGroup(card(name, color, 5.0, 0.8, 28).move_to([-2.4, y, 0]), words(how, 30, color).move_to([3.0, y, 0]))
        self.play(FadeIn(row, shift=UP * 0.15), run_time=0.7)

    def most(self):
        self.clear_stage()
        self.model_row("One-Class SVM", "a lot: uses distances", RED, 1.8)
        self.model_row("Autoencoder", "a lot: rebuild error", RED, 0.7)

    def rest(self):
        self.model_row("Gaussian Mixture", "a little", ORANGE, -0.4)
        self.model_row("Isolation Forest", "barely: one feature per cut", GREEN, -1.5)

    def healthy(self):
        self.clear_stage()
        self.source = card("healthy training\nwindows only", GREEN, 4.0, 1.5, 28).move_to([-4.0, 0.3, 0])
        self.kept = card("average and\nspread", ORANGE, 3.0, 1.5, 28).move_to([0.2, 0.3, 0])
        self.play(FadeIn(self.source), run_time=0.7)
        self.play(GrowArrow(Arrow(self.source.get_right(), self.kept.get_left(), color=MUTED, buff=0.1)),
                  FadeIn(self.kept), run_time=1.0)

    def reuse(self):
        later = VGroup(*[card(t, BLUE, 2.8, 0.8, 26) for t in ("test", "faulty", "live")])
        later.arrange(DOWN, buff=0.35).move_to([4.6, 0.3, 0])
        self.play(*[GrowArrow(Arrow(self.kept.get_right(), c.get_left(), color=MUTED, buff=0.1)) for c in later],
                  FadeIn(later), run_time=1.4)

    def limits(self):
        self.clear_stage()
        self.play(FadeIn(words("shifts and stretches, nothing more", 36).move_to(UP * 0.8)), run_time=0.8)
        self.play(FadeIn(words("unusual = check it, not “broken”", 40, ORANGE).move_to(DOWN * 0.8)), run_time=0.8)


def board(name, color=BLUE, width=2.7):
    return card(name, color, width, 1.0, 26)


class EspNow(Term):
    clip = "term_esp_now"
    scenes = ("ask", "router", "direct", "friend", "ours", "usb", "numbered", "current")

    def packet(self, a, b, color=ORANGE, run_time=0.8):
        dot = Square(0.25, color=color, fill_opacity=1).move_to(a)
        self.play(dot.animate.move_to(b), run_time=run_time)
        self.remove(dot)

    def ask(self):
        self.a = board("sensor board").move_to([-4, -0.5, 0])
        self.b = board("receiver", GREEN).move_to([4, -0.5, 0])
        mark = words("?", 80, ORANGE).move_to(DOWN * 0.5)
        self.play(FadeIn(self.a, self.b), run_time=0.8)
        self.play(FadeIn(mark, scale=0.5), run_time=0.7)
        self.mark = mark

    def router(self):
        self.hub = board("router", MUTED).move_to(UP * 2.0)
        self.paths = VGroup(Line(self.a.get_top(), self.hub.get_left(), color=MUTED),
                            Line(self.hub.get_right(), self.b.get_top(), color=MUTED))
        self.play(FadeOut(self.mark), FadeIn(self.hub), Create(self.paths), run_time=0.9)
        self.packet(self.a.get_top(), self.hub.get_center())
        self.packet(self.hub.get_center(), self.b.get_top())

    def direct(self):
        link = Line(self.a.get_right(), self.b.get_left(), color=ORANGE, stroke_width=6)
        self.play(FadeOut(self.hub, self.paths), Create(link), run_time=1.0)
        for _ in range(3):
            self.packet(link.get_start(), link.get_end(), run_time=0.6)
        self.link = link

    def friend(self):
        self.clear_stage()
        left = VGroup(Circle(radius=0.6, color=BLUE, fill_opacity=0.5)).move_to([-3.5, 0.6, 0])
        right = VGroup(Circle(radius=0.6, color=GREEN, fill_opacity=0.5)).move_to([3.5, 0.6, 0])
        slip = VGroup(Rectangle(width=1.0, height=0.7, color=INK, fill_opacity=0.2), words("note", 22))
        slip.move_to([-2.4, 0.6, 0])
        self.play(FadeIn(left, right, slip), run_time=0.7)
        self.play(slip.animate.move_to([2.4, 0.6, 0]), run_time=1.6)
        self.play(FadeIn(note("no teacher in the middle: no router", -1.2, 28)), run_time=0.5)

    def ours(self):
        self.clear_stage()
        self.nodes = VGroup(board("ambient board"), board("vibration board"), board("airflow board"))
        self.nodes.arrange(DOWN, buff=0.35).move_to([-4.6, 0.9, 0])
        self.rx = board("receiver", GREEN).move_to([0.2, 0.9, 0])
        self.links = VGroup(*[Line(n.get_right(), self.rx.get_left(), color=ORANGE) for n in self.nodes])
        self.play(FadeIn(self.nodes, self.rx), Create(self.links), run_time=1.2)
        dots = [Square(0.22, color=ORANGE, fill_opacity=1).move_to(l.get_start()) for l in self.links]
        self.play(*[d.animate.move_to(l.get_end()) for d, l in zip(dots, self.links)], run_time=1.2)
        self.remove(*dots)

    def usb(self):
        self.laptop = board("laptop", INK).move_to([4.8, 0.9, 0])
        cable = Line(self.rx.get_right(), self.laptop.get_left(), color=INK, stroke_width=8)
        tag = words("USB", 26).next_to(cable, UP, buff=0.15)
        self.play(Create(cable), FadeIn(tag, self.laptop), run_time=1.0)
        self.packet(cable.get_start(), cable.get_end(), INK)

    def numbered(self):
        row = VGroup(*[VGroup(Square(0.8, color=ORANGE), words(str(n), 28)) for n in (41, 42, 43, 44, 45)])
        row.arrange(RIGHT, buff=0.3).move_to([1.8, -1.7, 0])
        self.row = row
        self.play(LaggedStart(*[FadeIn(p) for p in row], lag_ratio=0.3), run_time=1.6)
        missing = DashedVMobject(Square(0.8, color=RED), num_dashes=20).move_to(row[2])
        tag = words("43 lost", 26, RED).next_to(row, RIGHT, buff=0.3)
        self.play(FadeOut(row[2]), Create(missing), FadeIn(tag), run_time=1.0)
        self.gap = VGroup(missing, tag)

    def current(self):
        self.clear_stage()
        node = board("current board", ORANGE, 3.2).move_to([-4.2, 0.5, 0])
        router = board("Wi-Fi router", MUTED, 3.0).move_to([0, 0.5, 0])
        cloud = board("online database", BLUE, 3.4).move_to([4.4, 0.5, 0])
        arrows = VGroup(Arrow(node.get_right(), router.get_left(), color=MUTED, buff=0.15),
                        Arrow(router.get_right(), cloud.get_left(), color=MUTED, buff=0.15))
        self.play(FadeIn(node, router, cloud), *[GrowArrow(a) for a in arrows], run_time=1.2)
        self.packet(node.get_right(), router.get_center())
        self.packet(router.get_center(), cloud.get_left())

