"""The four model clips on the study-like dots, extended with how each model works and what is set or learned.

Each extends the short data clip: its first five scenes, the new ones, then its verdict. The dots and the
small examples are invented; settings follow codes/hypothesis/H2/models and tuning.py.
"""
import json
from pathlib import Path

import numpy as np
from manim import *

from common import *
from data_clip import DataClip
from model_clips import DATA, RED, AutoencoderData, GmmData, OcsvmData, clouds, network, rope, side
from story_clips import card, centred, note, title
from topic_clips import GOLD

VARIANTS = json.loads((Path(__file__).resolve().parent / "illustration_variants.json").read_text())


class Deep:
    """Adds the scenes named in `extra` between scene 5 and the verdict."""
    extra = ""

    def steps(self):
        base = super().steps()
        return base[:5] + [getattr(self, name) for name in self.extra.split()] + base[5:]

    def hold(self):
        pass

    def show(self, *mobjects, run_time=0.8, lag=0.0):
        anims = [FadeIn(m, shift=UP * 0.15) for m in mobjects]
        self.play(LaggedStart(*anims, lag_ratio=lag) if lag else AnimationGroup(*anims), run_time=run_time)

    def fresh(self, heading, color=INK):
        self.clear_stage()
        self.show(title(heading, 3.1, 34, color), run_time=0.4)

    def all_twenty(self):
        self.fresh("dots are a picture; the model uses 20 numbers")
        groups = (("room air", 4), ("coil and air temps", 8), ("current", 3), ("vibration", 3), ("airflow", 2))
        rows = VGroup()
        for i, (name, n) in enumerate(groups):
            y = 1.7 - 0.8 * i
            boxes = VGroup(*[Square(0.45, color=BLUE, fill_opacity=0.7).move_to([-0.6 + 0.55 * k, y, 0])
                             for k in range(n)])
            rows.add(VGroup(words(name, 28).move_to([-3.6, y, 0]), boxes))
        self.show(*rows, run_time=2.4, lag=0.3)

    def small_axes(self, x=0.0, width=4.4):
        """A small copy of the dot plot; returns place()."""
        place = lambda p: np.array([x - width / 2 + width * p[0], -2.0 + width * 0.8 * p[1], 0])
        self.add(Line(place((0, 0)), place((1, 0)), color=MUTED), Line(place((0, 0)), place((0, 1)), color=MUTED))
        return place


TREE = {"root": (0, 2.2), "a": (-2.6, 1.0), "leaf1": (2.6, 1.0), "b": (-4.0, -0.2), "c": (-1.2, -0.2),
        "d": (-4.9, -1.4), "e": (-3.1, -1.4), "f": (-2.1, -1.4), "g": (-0.3, -1.4)}
EDGES = (("root", "a"), ("root", "leaf1"), ("a", "b"), ("a", "c"), ("b", "d"), ("b", "e"), ("c", "f"), ("c", "g"))


class IForestDeep(Deep, DataClip):
    clip = "isolation_forest_data"
    extra = ("how tree branch sample limit short forest score near params cuts random_ hypers trees samples "
             "values six all_twenty")

    def how(self):
        self.fresh("how does it work inside?")
        self.show(words("random cuts, stored as trees", 34, GOLD), run_time=1.0)

    def tree_parts(self):
        at = lambda n: np.array([*TREE[n], 0])
        lines = VGroup(*[Line(at(a), at(b), color=MUTED) for a, b in EDGES])
        nodes = {n: Dot(at(n), radius=0.16, color=ORANGE if n == "leaf1" else BLUE) for n in TREE}
        return lines, nodes

    def tree(self):
        self.fresh("one isolation tree")
        self.lines_, self.nodes = self.tree_parts()
        self.play(Create(self.lines_), run_time=2.0)
        self.show(*self.nodes.values(), run_time=1.2, lag=0.1)

    def branch(self):
        q = words("current > 4.6 A ?", 26, GOLD).next_to(self.nodes["root"], UP, buff=0.15)
        no = words("no", 24, MUTED).move_to([-1.7, 1.85, 0])
        yes = words("yes", 24, MUTED).move_to([1.7, 1.85, 0])
        self.show(q, no, yes, run_time=1.2, lag=0.3)
        self.play(Indicate(self.nodes["root"], color=GOLD, scale_factor=1.8), run_time=1.0)

    def sample(self):
        self.fresh("each tree sees a random sample")
        dots = VGroup(*[Dot([-5.2 + 0.42 * (i % 14), 1.6 - 0.42 * (i // 14), 0], radius=0.09, color=MUTED)
                        for i in range(112)])
        picked = np.random.default_rng(6).choice(112, 30, replace=False)
        self.show(dots, run_time=0.8)
        self.play(*[dots[i].animate.set_color(GOLD).scale(1.5) for i in picked], run_time=1.4)
        self.show(card("one tree\n256 windows", GOLD, 3.2, 1.6, 30).move_to([3.9, 0.2, 0]))

    def limit(self):
        self.fresh("a depth limit")
        levels = VGroup(*[Line([-3, 1.9 - 0.5 * i, 0], [3, 1.9 - 0.5 * i, 0], color=MUTED, stroke_width=2)
                          for i in range(9)])
        numbers = VGroup(*[words(str(i), 24, MUTED).move_to([-3.4, 1.9 - 0.5 * i, 0]) for i in range(9)])
        VGroup(levels, numbers).shift(LEFT * 1.6)
        self.show(*levels, run_time=1.4, lag=0.1)
        self.show(numbers, run_time=0.5)
        self.show(words("256 = 2⁸, so 8 levels", 32, GOLD).move_to([4.1, 0, 0]))

    def short(self):
        self.fresh("short path = easy to isolate")
        lines, nodes = self.tree_parts()
        self.add(lines, *nodes.values())
        at = lambda n: np.array([*TREE[n], 0])
        self.play(Create(Line(at("root"), at("leaf1"), color=ORANGE, stroke_width=9)), run_time=1.0)
        self.show(words("odd dot: 1 cut", 28, ORANGE).next_to(nodes["leaf1"], DOWN, buff=0.3), run_time=0.6)
        self.play(*[Create(Line(at(a), at(b), color=GREEN, stroke_width=9))
                    for a, b in (("root", "a"), ("a", "b"), ("b", "d"))], run_time=1.2)
        self.show(words("crowded dot: 3 or more", 28, GREEN).move_to([-3.6, -2.2, 0]), run_time=0.6)

    def forest(self):
        self.fresh("a forest: average the path lengths")
        little = VGroup(*[Triangle(color=GREEN, fill_opacity=0.5).scale(0.28) for _ in range(40)])
        little.arrange_in_grid(4, 10, 0.3).move_to(UP * 0.7)
        self.show(*little, run_time=2.2, lag=0.04)
        self.show(words("path = (cuts in tree 1 + tree 2 + ...) ÷ number of trees", 28).move_to(DOWN * 1.7))

    def score(self):
        self.fresh("from path length to score")
        self.show(words("score = 2 ^ ( − average path ÷ c )", 46, GOLD).move_to(UP * 1.2), run_time=1.2)
        self.show(note("c = the usual path length for that sample size (about 10.2 for 256)", -0.1, 28))

    def near(self):
        line = Line([-5, -1.6, 0], [5, -1.6, 0], color=MUTED)
        ticks = VGroup(*[words(t, 28, MUTED).move_to([x, -2.2, 0]) for t, x in (("0", -5), ("0.5", 0), ("1", 5))])
        usual = Dot([-0.5, -1.6, 0], radius=0.18, color=BLUE)
        odd = Dot([2.7, -1.6, 0], radius=0.18, color=ORANGE)
        self.show(line, ticks)
        self.show(VGroup(usual, words("path 10: about 0.5", 26, BLUE).next_to(usual, UP, buff=0.2)))
        self.show(VGroup(odd, words("path 4: about 0.76", 26, ORANGE).next_to(odd, UP, buff=0.2)))

    def params(self):
        self.fresh("parameters", GREEN)
        self.show(words("what the model builds from the data", 36).move_to(UP * 0.5), run_time=1.0)

    def cuts(self):
        row = VGroup(card("which number\n(e.g. current)", GREEN, 4.0, 1.4, 28),
                     card("where to cut\n(e.g. 4.6 A)", GREEN, 4.0, 1.4, 28)).arrange(RIGHT, buff=0.8)
        self.show(*row.move_to(DOWN * 1.0), run_time=1.6, lag=0.5)

    def random_(self):
        place = [-4.5, 4.5]
        axis = Line([place[0], -2.4, 0], [place[1], -2.4, 0], color=MUTED)
        cut = DashedLine([0, -2.75, 0], [0, -2.05, 0], color=GOLD, stroke_width=7)
        self.show(axis, cut, run_time=0.6)
        for x in (-3.0, 2.2, -0.8, 3.4):
            self.play(cut.animate.set_x(x), run_time=0.6)

    def hypers(self):
        self.fresh("hyperparameters", GOLD)
        self.show(words("what we set before training", 36).move_to(UP * 1.4))
        row = VGroup(card("number of trees", GOLD, 4.2, 1.2, 30), card("samples per tree", GOLD, 4.2, 1.2, 30))
        self.show(*row.arrange(RIGHT, buff=0.8).move_to(DOWN * 0.4), run_time=1.4, lag=0.5)

    def trees(self):
        self.fresh("number of trees", GOLD)
        rng = np.random.default_rng(12)
        for x, n, name, color in ((-3.2, 5, "few trees: jumpy", RED), (3.2, 200, "many trees: steady", GREEN)):
            values = np.cumsum(rng.normal(0, 1, 40)) if n == 5 else rng.normal(0, 1, 40)
            values = (values - values.mean()) / values.std() * (0.8 if n == 5 else 0.12)
            curve = VMobject(color=color).set_points_as_corners(
                [[x - 2.4 + 0.12 * i, 0.3 + v, 0] for i, v in enumerate(values)])
            self.play(Create(curve), FadeIn(words(name, 28, color).move_to([x, -1.6, 0])), run_time=1.4)
        self.show(note("score of one dot, run after run (sketch)", -2.5, 24), run_time=0.5)

    def samples(self):
        self.fresh("samples per tree", GOLD)
        for x, n, name in ((-4.2, 12, "128"), (0, 26, "256"), (4.2, 52, "512")):
            rng = np.random.default_rng(n)
            dots = VGroup(*[Dot([x + a, 0.4 + b, 0], radius=0.07, color=BLUE) for a, b in rng.normal(0, 0.55, (n, 2))])
            self.show(dots, words(name, 34, GOLD).move_to([x, -1.8, 0]), run_time=1.0)

    def values(self):
        for x in (-4.2, 0, 4.2):
            ring = RoundedRectangle(width=1.7, height=0.75, corner_radius=0.15, color=GOLD).move_to([x, -1.8, 0])
            self.play(Create(ring), run_time=0.7)

    def six(self):
        self.fresh("3 sample sizes × 2 tree counts = 6", GOLD)
        cells = VGroup(*[card(f"{s} samples\n{t} trees", GOLD, 3.2, 1.2, 28)
                         for s in (128, 256, 512) for t in (100, 200)]).arrange_in_grid(3, 2, 0.25).move_to(DOWN * 0.2)
        self.show(*cells, run_time=2.4, lag=0.25)


class OcsvmDeep(Deep, OcsvmData):
    extra = ("how influence kernel pair sum_ support sides score_ params learned hypers nu nu_high gamma "
             "gamma_high gamma_low values all_twenty")

    def how(self):
        self.fresh("how is the boundary made?")
        self.place2 = self.small_axes(0, 6.0)
        self.pts = np.array(self.model["points"])
        self.dots2 = VGroup(*[Dot(self.place2(p), radius=0.07, color=BLUE) for p in self.pts])
        self.show(self.dots2, run_time=1.2)

    def influence(self):
        rings = VGroup(*[Circle(radius=r, color=GREEN, stroke_width=1, fill_opacity=0.04).move_to(d)
                         for d in self.dots2[::4] for r in (0.2, 0.4)])
        self.show(*rings, run_time=2.4, lag=0.03)

    def kernel(self):
        self.fresh("the kernel: how alike are two dots?")
        self.base = np.array([-4.0, -1.8, 0])
        curve = VMobject(color=GREEN, stroke_width=6).set_points_as_corners(
            [self.base + [8 * t, 3.4 * np.exp(-(8 * t / 2.6) ** 2), 0] for t in np.linspace(0, 1, 120)])
        axes = VGroup(Line(self.base, self.base + RIGHT * 8.4, color=MUTED), Line(self.base, self.base + UP * 3.8, color=MUTED),
                      words("distance", 26, MUTED).move_to(self.base + [4, -0.45, 0]),
                      words("likeness", 26, MUTED).move_to(self.base + [-1.2, 1.9, 0]))
        self.show(axes, run_time=0.6)
        self.play(Create(curve), run_time=1.8)

    def pair(self):
        for d, name, color in ((0.4, "close: near 1", GREEN), (5.5, "far: near 0", ORANGE)):
            p = self.base + [d, 3.4 * np.exp(-(d / 2.6) ** 2), 0]
            self.show(Dot(p, radius=0.15, color=color), words(name, 30, color).move_to(p + np.array([1.5, 0.35, 0])),
                      run_time=1.2)

    def draw_points(self, heading, color=INK):
        self.fresh(heading, color)
        self.place2 = self.small_axes(0, 6.0)
        self.dots2 = VGroup(*[Dot(self.place2(p), radius=0.07, color=BLUE) for p in self.model["points"]])
        self.add(self.dots2)

    def sum_(self):
        self.draw_points("add up the likeness to key dots")
        probe = Dot(self.place2((0.55, 0.55)), radius=0.15, color=ORANGE)
        links = VGroup(*[Line(probe.get_center(), self.dots2[i].get_center(), color=GOLD, stroke_width=2)
                         for i in VARIANTS["base"]["support"]])
        self.show(probe)
        self.play(LaggedStart(*[Create(l) for l in links], lag_ratio=0.12), run_time=2.2)
        self.links, self.probe = links, probe

    def support(self):
        self.play(FadeOut(self.links, self.probe), run_time=0.4)
        rings = VGroup(*[Circle(radius=0.18, color=GOLD).move_to(self.dots2[i]) for i in VARIANTS["base"]["support"]])
        self.play(Create(rings), run_time=1.6)
        self.show(words("support vectors", 30, GOLD).move_to([4.8, 1.0, 0]))

    def loops(self, name, color):
        return VGroup(*[rope(l, self.place2, color) for l in VARIANTS[name]["loops"]])

    def sides(self):
        self.edge = self.loops("base", GREEN)
        self.play(Create(self.edge), run_time=1.4)
        self.show(words("inside: usual", 28, GREEN).move_to([4.8, 0.0, 0]))
        self.show(words("outside: unusual", 28, ORANGE).move_to([4.8, -0.8, 0]))

    def score_(self):
        probe = Dot(self.place2((0.8, 0.8)), radius=0.15, color=ORANGE)
        near = min(VARIANTS["base"]["loops"][0], key=lambda p: np.hypot(p[0] - 0.8, p[1] - 0.8))
        self.show(probe)
        self.play(Create(DashedLine(self.place2(near), probe.get_center(), color=ORANGE)), run_time=1.0)
        self.show(words("score", 30, ORANGE).next_to(probe, RIGHT, buff=0.2))

    def params(self):
        self.fresh("parameters", GREEN)
        self.show(words("learned from the healthy data", 36).move_to(UP * 0.5), run_time=1.0)

    def learned(self):
        row = VGroup(card("support\nvectors", GREEN, 3.0, 1.4, 30), card("their\nweights", GREEN, 3.0, 1.4, 30),
                     card("one\noffset", GREEN, 3.0, 1.4, 30)).arrange(RIGHT, buff=0.5).move_to(DOWN * 1.0)
        self.show(*row, run_time=1.8, lag=0.5)

    def hypers(self):
        self.fresh("hyperparameters", GOLD)
        self.show(words("what we set before training", 36).move_to(UP * 1.4))
        row = VGroup(card("nu", GOLD, 3.6, 1.2, 40), card("gamma", GOLD, 3.6, 1.2, 40))
        self.show(*row.arrange(RIGHT, buff=0.8).move_to(DOWN * 0.4), run_time=1.4, lag=0.5)

    def nu(self):
        self.draw_points("nu: how many may stay outside", GOLD)
        self.edge = self.loops("nu_low", GREEN)
        self.play(Create(self.edge), run_time=1.6)
        self.tag = words("small nu", 34, GREEN).move_to([4.8, 0.3, 0])
        self.show(self.tag)

    def nu_high(self):
        self.play(Transform(self.edge, self.loops("nu_high", ORANGE)),
                  Transform(self.tag, words("big nu\n(exaggerated)", 30, ORANGE, line_spacing=0.8).move_to(self.tag)),
                  run_time=1.8)

    def gamma(self):
        self.draw_points("gamma: how far one dot reaches", GOLD)
        rings = VGroup(*[Circle(radius=0.15, color=GOLD, fill_opacity=0.15).move_to(self.dots2[i])
                         for i in range(0, len(self.dots2), 6)])
        self.show(rings)
        self.play(*[r.animate.scale(5) for r in rings], run_time=1.4)
        self.play(*[r.animate.scale(0.25) for r in rings], run_time=1.4)

    def gamma_high(self):
        self.draw_points("high gamma: overfit", RED)
        self.play(Create(self.loops("gamma_high", RED)), run_time=2.6)

    def gamma_low(self):
        self.draw_points("low gamma: loose", ORANGE)
        self.play(Create(self.loops("gamma_low", ORANGE)), run_time=2.0)

    def values(self):
        self.fresh("3 gamma × 3 nu = 9 settings", GOLD)
        cells = VGroup(*[card(f"gamma ×{g}\nnu {n}", GOLD, 3.0, 1.1, 26)
                         for g in (0.5, 1, 2) for n in (0.01, 0.05, 0.1)]).arrange_in_grid(3, 3, 0.25).move_to(DOWN * 0.2)
        self.show(*cells, run_time=2.4, lag=0.2)


def em(points, means, covs, weights, diag=False):
    """One expectation-maximisation step; returns (means, covariances, weights, share of each dot)."""
    dens = []
    for m, c, w in zip(means, covs, weights):
        d = points - m
        dens.append(w * np.exp(-0.5 * np.einsum("ij,jk,ik->i", d, np.linalg.inv(c), d)) / np.sqrt(np.linalg.det(c)))
    share = np.array(dens).T
    share /= share.sum(1, keepdims=True)
    size = share.sum(0)
    means = [share[:, k] @ points / size[k] for k in range(len(size))]
    covs = []
    for k, m in enumerate(means):
        d = points - m
        c = (share[:, k, None] * d).T @ d / size[k] + np.eye(2) * 1e-3
        covs.append(np.diag(np.diag(c)) if diag else c)
    return means, covs, size / len(points), share


def fitted(points, k, diag=False, steps=60):
    order = np.argsort(points.sum(1))
    means = [points[i] for i in order[np.linspace(0, len(points) - 1, k + 2).astype(int)[1:-1]]]
    covs, weights = [np.eye(2) * 0.02] * k, np.ones(k) / k
    for _ in range(steps):
        means, covs, weights, _ = em(points, means, covs, weights, diag)
    return {"means": means, "covariances": covs}


def tight(points, k):
    """k small clouds, one per k-means group: what too many components look like."""
    centres = points[np.linspace(0, len(points) - 1, k).astype(int)]
    for _ in range(30):
        group = ((points[:, None] - centres[None]) ** 2).sum(2).argmin(1)
        centres = np.array([points[group == i].mean(0) if (group == i).any() else centres[i] for i in range(k)])
    covs = [np.cov(points[group == i].T) * 0.7 + np.eye(2) * 2e-4 for i in range(k)]
    return {"means": centres, "covariances": covs}


class GmmDeep(Deep, GmmData):
    extra = ("how gaussian guess estep mstep repeat emname score_ params parts hypers few many diagonal full "
             "bic tried all_twenty")

    def draw_points(self, heading, color=INK, points=None):
        self.fresh(heading, color)
        self.place2 = self.small_axes(0, 6.0)
        self.pts = np.array(self.model["points"]) if points is None else points
        self.dots2 = VGroup(*[Dot(self.place2(p), radius=0.07, color=BLUE) for p in self.pts])
        self.add(self.dots2)

    def how(self):
        self.fresh("how are the clouds placed?")
        self.show(words("a mixture of Gaussians", 40, GOLD), run_time=1.0)

    def gaussian(self):
        self.fresh("one Gaussian: a bell, seen from above")
        base = np.array([-3.4, -0.9, 0])
        bell = VMobject(color=GREEN, stroke_width=6).set_points_as_corners(
            [base + [t, 2.8 * np.exp(-(t / 1.0) ** 2), 0] for t in np.linspace(-2.6, 2.6, 120)])
        self.play(Create(bell), FadeIn(words("from the side", 26, MUTED).move_to([-3.4, -1.6, 0])), run_time=1.6)
        rings = VGroup(*[Ellipse(width=w, height=w * 0.6, color=GREEN, fill_opacity=0.15).move_to([3.2, 0.4, 0])
                         for w in (4.2, 2.8, 1.4)])
        self.show(*rings, words("from above", 26, MUTED).move_to([3.2, -1.6, 0]), run_time=1.8, lag=0.3)

    def guess(self):
        self.draw_points("start with rough guesses")
        self.state = ([np.array([0.45, 0.25]), np.array([0.35, 0.68])], [np.eye(2) * 0.007] * 2, np.ones(2) / 2)
        self.soft = clouds({"means": self.state[0], "covariances": self.state[1]}, self.place2).set_z_index(-1)
        self.show(self.soft, run_time=1.2)

    def estep(self):
        self.stepped = em(self.pts, *self.state)
        first = self.stepped[3]
        colors = [interpolate_color(ManimColor(GOLD), ManimColor(ORANGE), float(s[1])) for s in first]
        keys = VGroup(words("yellow: cloud A", 26, GOLD), words("orange: cloud B", 26, ORANGE)).arrange(DOWN)
        self.show(keys.move_to([5.0, 0.6, 0]), run_time=0.5)
        self.play(*[d.animate.set_color(c) for d, c in zip(self.dots2, colors)], run_time=2.0)

    def move_clouds(self, times, run_time):
        for _ in range(times):
            means, covs, weights, share = em(self.pts, *self.state)
            self.state = (means, covs, weights)
            new = clouds({"means": means, "covariances": covs}, self.place2).set_z_index(-1)
            colors = [interpolate_color(ManimColor(GOLD), ManimColor(ORANGE), float(s[1])) for s in share]
            self.play(Transform(self.soft, new), *[d.animate.set_color(c) for d, c in zip(self.dots2, colors)],
                      run_time=run_time)

    def mstep(self):
        self.move_clouds(1, 2.4)

    def repeat(self):
        self.move_clouds(7, 0.55)

    def emname(self):
        row = VGroup(card("E: share\nthe dots", GOLD, 2.6, 1.3, 28), card("M: update\nthe clouds", GREEN, 2.6, 1.3, 28))
        self.show(*row.arrange(DOWN, buff=0.4).move_to([-5.2, -0.2, 0]), run_time=1.4, lag=0.5)

    def score_(self):
        self.fresh("the score")
        self.show(words("score = − log ( density under the mixture )", 40, GOLD).move_to(UP * 0.9), run_time=1.2)
        self.show(words("thick cloud: low score", 30, GREEN).move_to([-3.2, -0.9, 0]))
        self.show(words("thin cloud: high score", 30, ORANGE).move_to([3.2, -0.9, 0]))

    def params(self):
        self.fresh("parameters", GREEN)
        self.show(words("learned from the healthy data", 36).move_to(UP * 0.5), run_time=1.0)

    def parts(self):
        row = VGroup(card("centre\n(mean)", GREEN, 3.0, 1.4, 30), card("shape\n(covariance)", GREEN, 3.0, 1.4, 30),
                     card("share\n(weight)", GREEN, 3.0, 1.4, 30)).arrange(RIGHT, buff=0.5).move_to(DOWN * 1.0)
        self.show(*row, run_time=1.8, lag=0.5)

    def hypers(self):
        self.fresh("hyperparameters", GOLD)
        self.show(words("what we set before training", 36).move_to(UP * 1.4))
        row = VGroup(card("how many clouds", GOLD, 4.2, 1.2, 30), card("cloud shape", GOLD, 4.2, 1.2, 30))
        self.show(*row.arrange(RIGHT, buff=0.8).move_to(DOWN * 0.4), run_time=1.4, lag=0.5)

    def with_clouds(self, heading, k, diag=False, points=None, color=GOLD):
        self.draw_points(heading, color, points)
        soft = clouds(fitted(self.pts, k, diag), self.place2).set_z_index(-1)
        self.play(LaggedStart(*[FadeIn(r) for r in soft], lag_ratio=0.1), run_time=2.0)

    def few(self):
        self.with_clouds("1 cloud: blurred together", 1)

    def many(self):
        self.draw_points("5 clouds: chasing single dots", GOLD)
        soft = clouds(tight(self.pts, 5), self.place2).set_z_index(-1)
        self.play(LaggedStart(*[FadeIn(r) for r in soft], lag_ratio=0.1), run_time=2.0)

    def linked(self):
        x = np.random.default_rng(2).uniform(0.15, 0.85, 50)
        y = 0.12 + 0.8 * x + np.random.default_rng(3).normal(0, 0.06, 50)
        return np.c_[x, y]

    def diagonal(self):
        self.with_clouds("diagonal: cannot tilt", 1, True, self.linked())

    def full(self):
        self.with_clouds("full: tilts with linked readings", 1, False, self.linked())

    def bic(self):
        self.fresh("basic run: BIC picks the number")
        heights = (3.0, 1.5, 1.8, 2.1, 2.4)
        bars = VGroup()
        for i, h in enumerate(heights):
            bar = Rectangle(width=1.1, height=h, color=GOLD if i == 1 else BLUE, fill_opacity=0.85)
            bar.move_to([-3 + 1.5 * i, -1.6 + h / 2, 0])
            bars.add(VGroup(bar, words(str(i + 1), 28).move_to([bar.get_x(), -2.0, 0])))
        self.show(*bars, run_time=1.8, lag=0.2)
        self.show(words("lower is better: fit, minus a price for size", 26, MUTED).move_to(UP * 2.2))

    def tried(self):
        self.fresh("5 counts × 2 shapes = 10 settings", GOLD)
        cells = VGroup(*[card(f"{n}, {s}", GOLD, 2.3, 0.9, 26) for s in ("diagonal", "full") for n in range(1, 6)])
        self.show(*cells.arrange_in_grid(2, 5, 0.25), run_time=2.4, lag=0.15)


class AutoencoderDeep(Deep, AutoencoderData):
    extra = ("how small layers weights narrow together compare nudge epochs score_ params count hypers middle "
             "wide decay fixed six")

    def how(self):
        self.fresh("what is inside?")
        self.show(words("a neural network, in layers", 40, GOLD), run_time=1.0)

    def small(self):
        self.clear_stage()
        self.net = network()
        self.play(FadeIn(self.net), run_time=1.6)

    def layers(self):
        names = VGroup(*[words(str(n), 36, GREEN if n == 6 else GOLD).move_to([x, -2.75, 0])
                         for x, n in zip((-2.6, -1.3, 0, 1.3, 2.6), (20, 12, 6, 12, 20))])
        self.show(*names, run_time=2.2, lag=0.5)

    def weights(self):
        self.fresh("one unit of the network")
        inputs = VGroup(*[Dot([-4.0, y, 0], radius=0.18, color=BLUE) for y in (1.4, 0.0, -1.4)])
        unit = Circle(radius=0.55, color=GREEN).move_to([0, 0, 0])
        links = VGroup(*[Line(d.get_center(), unit.get_left(), color=MUTED, stroke_width=w)
                         for d, w in zip(inputs, (9, 2, 5))])
        labels = VGroup(*[words(t, 28, GOLD).move_to([-2.2, y, 0]) for t, y in (("× w1", 1.15), ("× w2", 0.3), ("× w3", -1.1))])
        self.show(inputs, unit)
        self.play(Create(links), FadeIn(labels), run_time=1.2)
        out = Arrow(unit.get_right(), [3.0, 0, 0], color=MUTED, buff=0.1)
        self.play(GrowArrow(out), FadeIn(words("sum + bias,\nthen ReLU", 28).move_to([4.6, 0, 0])), run_time=1.0)

    def narrow(self):
        self.fresh("the narrow middle")
        funnel = VGroup(Polygon([-5, 2, 0], [-0.4, 0.45, 0], [-0.4, -0.45, 0], [-5, -2, 0], color=BLUE, fill_opacity=0.2),
                        Polygon([5, 2, 0], [0.4, 0.45, 0], [0.4, -0.45, 0], [5, -2, 0], color=GREEN, fill_opacity=0.2),
                        Rectangle(width=0.8, height=0.9, color=GOLD, fill_opacity=0.6))
        self.show(*funnel, run_time=1.6, lag=0.3)
        self.show(words("squeeze", 30, BLUE).move_to([-3.4, 0, 0]), words("rebuild", 30, GREEN).move_to([3.4, 0, 0]))

    def together(self):
        self.fresh("learn how readings move together")
        x = np.linspace(-4.5, 4.5, 200)
        for y, color, name, sign in ((1.2, ORANGE, "current", 1), (-0.6, BLUE, "temperature difference", 0.8)):
            curve = VMobject(color=color).set_points_as_corners(
                [[a, y + sign * 0.55 * np.sin(1.4 * a), 0] for a in x])
            self.play(Create(curve), FadeIn(words(name, 26, color).move_to([0, y - 0.85, 0])), run_time=1.6)

    def pair_bars(self, out_values):
        left = VGroup(*[Rectangle(width=2.6 * v, height=0.3, color=BLUE, fill_opacity=0.9)
                        .move_to([-4.5 + 1.3 * v, 1.9 - 0.55 * i, 0]) for i, v in enumerate(IN)])
        right = VGroup(*[Rectangle(width=2.6 * v, height=0.3, color=GREEN, fill_opacity=0.9)
                         .move_to([1.2 + 1.3 * v, 1.9 - 0.55 * i, 0]) for i, v in enumerate(out_values)])
        return left, right

    def compare(self):
        self.fresh("training: compare output with input")
        left, self.right = self.pair_bars(IN[::-1])
        self.show(left, words("input", 30, BLUE).move_to([-3.6, -2.5, 0]))
        self.label_out = words("output, at first", 30, GREEN).move_to([2.4, -2.5, 0])
        self.show(self.right, self.label_out)

    def nudge(self):
        for share in (0.45, 0.75, 0.95):
            _, new = self.pair_bars(IN * share + IN[::-1] * (1 - share))
            self.play(Transform(self.right, new), run_time=1.0)
        after = words("output, after training", 30, GREEN).move_to(self.label_out)
        self.play(Transform(self.label_out, after), run_time=0.5)

    def epochs(self):
        self.fresh("200 passes through the data")
        base = np.array([-4.5, -2.0, 0])
        axes = VGroup(Line(base, base + RIGHT * 9, color=MUTED), Line(base, base + UP * 4.2, color=MUTED),
                      words("passes", 26, MUTED).move_to(base + [4.5, -0.45, 0]),
                      words("error", 26, MUTED).move_to(base + [-0.8, 2.1, 0]))
        curve = VMobject(color=GOLD, stroke_width=6).set_points_as_corners(
            [base + [9 * t, 0.5 + 3.3 * np.exp(-5 * t), 0] for t in np.linspace(0, 1, 100)])
        self.show(axes)
        self.play(Create(curve), run_time=2.6, rate_func=linear)

    def score_(self):
        self.fresh("the score")
        self.show(words("score = average of (input − output)²", 40, GOLD).move_to(UP * 0.8), run_time=1.2)
        self.show(words("rebuilt well: low", 30, GREEN).move_to([-3.0, -0.9, 0]))
        self.show(words("rebuilt badly: high", 30, RED).move_to([3.0, -0.9, 0]))

    def params(self):
        self.fresh("parameters: weights and biases", GREEN)
        net = network()
        self.show(net, run_time=1.6)

    def count(self):
        self.fresh("674 learned numbers", GREEN)
        rows = VGroup(*[words(t, 34) for t in ("20 → 12 :  252", "12 → 6 :  78", "6 → 12 :  84", "12 → 20 :  260")])
        self.show(*rows.arrange(DOWN, buff=0.35).move_to(UP * 0.2), run_time=2.2, lag=0.4)

    def hypers(self):
        self.fresh("hyperparameters", GOLD)
        self.show(words("set by us, not learned", 36).move_to(UP * 1.4))
        row = VGroup(card("middle size", GOLD, 4.2, 1.2, 30), card("weight decay", GOLD, 4.2, 1.2, 30))
        self.show(*row.arrange(RIGHT, buff=0.8).move_to(DOWN * 0.4), run_time=1.4, lag=0.5)

    def middle(self):
        self.fresh("middle size", GOLD)
        for x, n in ((-4, 3), (0, 6), (4, 10)):
            dots = VGroup(*[Dot([x, 1.7 - 0.36 * i - 0.18 * (10 - n), 0], radius=0.14, color=GREEN) for i in range(n)])
            self.show(dots, words(str(n), 34, GOLD).move_to([x, -2.3, 0]), run_time=1.0)

    def wide(self):
        self.fresh("too wide: it copies odd readings too", RED)
        left, right = self.pair_bars(IN)
        self.show(left, words("odd input", 30, ORANGE).move_to([-3.6, -2.5, 0]))
        self.play(TransformFromCopy(left, right), run_time=1.6)
        self.show(words("copied: small error, fault missed", 28, RED).move_to([2.6, -2.5, 0]))

    def decay(self):
        self.fresh("weight decay: keep weights small", GOLD)
        heights = np.array([1.8, -1.5, 1.2, -0.6, 1.6, -1.9, 0.9, -1.1])
        bar = lambda i, h: Rectangle(width=0.7, height=abs(h), color=BLUE, fill_opacity=0.85).move_to(
            [-3.5 + i, h / 2, 0])
        bars = VGroup(*[bar(i, h) for i, h in enumerate(heights)])
        self.add(Line([-4.3, 0, 0], [4.3, 0, 0], color=MUTED))
        self.show(bars)
        self.play(*[Transform(b, bar(i, h * 0.45)) for i, (b, h) in enumerate(zip(bars, heights))], run_time=1.8)

    def fixed(self):
        self.fresh("kept fixed for now")
        row = VGroup(*[card(t, INK, 2.8, 1.4, 28) for t in
                       ("outer layers\n12 units", "passes\n200", "batch\n256", "step size\n0.001")])
        self.show(*row.arrange(RIGHT, buff=0.3).move_to(UP * 0.2), run_time=1.8, lag=0.3)

    def six(self):
        self.fresh("3 sizes × 2 decays = 6 settings", GOLD)
        cells = VGroup(*[card(f"middle {m}\ndecay {d}", GOLD, 3.2, 1.2, 28)
                         for m in (3, 6, 10) for d in ("0.01", "0.0001")]).arrange_in_grid(3, 2, 0.25).move_to(DOWN * 0.2)
        self.show(*cells, run_time=2.4, lag=0.25)


IN = np.array([0.55, 0.9, 0.35, 0.7, 0.25, 0.8, 0.5, 0.65])
