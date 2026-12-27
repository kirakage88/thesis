"""AI and machine learning, how the data is sampled, and hyperparameter tuning.

Drawings and numbers are invented. Sampling follows the 2026-12-19 plan in AGENTS.md; tuning follows
codes/hypothesis/H2/tuning.py.
"""
import numpy as np
from manim import *

from common import *
from story_clips import RED, card, centred, note, signal, title

GOLD = "#ffd166"


class Scenes(Clip):
    """One method per narration line, named in `scenes`; "hold" keeps the picture for another line."""
    scenes = ""

    def steps(self):
        return [getattr(self, name) for name in self.scenes.split()]

    def hold(self):
        pass

    def show(self, *mobjects, run_time=0.8, lag=0.0):
        anims = [FadeIn(m, shift=UP * 0.15) for m in mobjects]
        self.play(LaggedStart(*anims, lag_ratio=lag) if lag else AnimationGroup(*anims), run_time=run_time)

    def fresh(self, heading, *keep, color=INK):
        self.clear_stage(*keep)
        top = title(heading, 3.1, 34, color)
        self.show(top, run_time=0.4)
        return top


def cards(texts, color=INK, width=2.8, height=1.0, size=24, y=0.0, buff=0.35):
    return VGroup(*[card(t, color, width, height, size) for t in texts]).arrange(RIGHT, buff=buff).move_to(UP * y)


def ingredients():
    """A crate of vegetables and a raw chicken."""
    crate = Rectangle(width=1.3, height=0.6, color="#a9713f", fill_opacity=1).shift(DOWN * 0.3)
    greens = VGroup(*[Circle(0.24, color=GREEN, fill_opacity=1).move_to([x, 0.18, 0]) for x in (-0.42, -0.05)])
    tomato = Circle(0.17, color=RED, fill_opacity=1).move_to([0.22, 0.05, 0])
    carrot = Polygon([0.33, 0.45, 0], [0.62, 0.42, 0], [0.45, -0.05, 0], color=ORANGE, fill_opacity=1)
    veg = VGroup(greens, tomato, carrot, crate)
    skin = "#f2cdb4"
    bird = VGroup(Ellipse(0.8, 1.05, color=skin, fill_opacity=1),
                  *[Ellipse(0.22, 0.5, color=skin, fill_opacity=1).rotate(side * PI / 6).move_to([side * 0.3, -0.55, 0])
                    for side in (-1, 1)],
                  *[Ellipse(0.18, 0.55, color=skin, fill_opacity=1).rotate(-side * PI / 7).move_to([side * 0.46, 0.2, 0])
                    for side in (-1, 1)])
    return VGroup(veg, bird).arrange(RIGHT, buff=0.35)


def roast():
    """A roast chicken on a plate."""
    brown = "#c9702c"
    plate = Ellipse(2.2, 0.5, color=INK, fill_opacity=1).shift(DOWN * 0.42)
    body = Ellipse(1.35, 0.8, color=brown, fill_opacity=1)
    legs = VGroup()
    for x, y in ((0.55, 0.35), (0.75, 0.12)):
        legs.add(Line([x - 0.3, y - 0.25, 0], [x + 0.12, y + 0.1, 0], color=brown, stroke_width=14),
                 Dot([x + 0.18, y + 0.15, 0], radius=0.08, color="#f4e3c1"))
    greens = VGroup(*[Dot([x, -0.36, 0], radius=0.11, color=c)
                      for x, c in ((-0.8, GREEN), (-0.55, RED), (-0.3, GOLD), (0.6, GREEN), (0.85, GOLD))])
    return VGroup(plate, body, legs, greens)


def steps_list(color=INK):
    steps = ("1. cut vegetables", "2. season chicken", "3. heat oven", "4. roast chicken", "5. add vegetables")
    return VGroup(*[words(t, 22, color) for t in steps]).arrange(DOWN, buff=0.09, aligned_edge=LEFT)


def dot_cloud(centre, n, color, seed, spread=0.35, radius=0.08):
    rng = np.random.default_rng(seed)
    return VGroup(*[Dot([centre[0] + a, centre[1] + b, 0], radius=radius, color=color)
                    for a, b in rng.normal(0, spread, (n, 2))])


class AiAndMl(Scenes):
    clip = "ai_and_ml"
    paced = True
    scenes = ("question ai examples part learns deep layers two_kinds traditional rules recipe cook every "
              "turn given found answers judges generative makes huge llm famous famous_more piece sure "
              "why why_text why_normal why_repeat why_cost ours how fit test three supervised labelled "
              "outputs unsupervised structure uses reinforce reward dog mixes which healthy nolabel name "
              "models_a models_b check")

    def question(self):
        self.q = VGroup(words("What is AI?", 54, BLUE), words("What is machine learning?", 54, ORANGE))
        self.q.arrange(DOWN, buff=0.6)
        self.show(*self.q, run_time=1.6, lag=0.5)

    def box(self, width, height, y, color, fill, name, size):
        box = RoundedRectangle(width=width, height=height, corner_radius=0.35, color=color,
                               fill_opacity=fill).move_to([-2.9, y, 0])
        return box, words(name, size, color).next_to(box.get_top(), DOWN, buff=0.22)

    def ai(self):
        self.clear_stage()
        self.show(*self.box(6.8, 5.1, 0.2, BLUE, 0.08, "Artificial Intelligence", 28), run_time=1.2)

    def examples(self):
        self.tasks = VGroup(card("recognise\na face", INK, 2.8, 1.1), card("plan\na route", INK, 2.8, 1.1))
        self.tasks.arrange(DOWN, buff=0.4).move_to([3.6, 0.1, 0])
        self.show(*self.tasks, run_time=1.4, lag=0.5)

    def part(self):
        box, name = self.box(5.8, 3.6, -0.3, GREEN, 0.12, "Machine Learning", 26)
        self.play(FadeOut(self.tasks), GrowFromCenter(box), FadeIn(name), run_time=1.2)

    def learns(self):
        self.flow = VGroup(card("examples", INK, 2.4, 0.9), card("patterns", GREEN, 2.4, 0.9))
        self.flow.arrange(DOWN, buff=0.9).move_to([3.6, 0.1, 0])
        arrow = Arrow(self.flow[0].get_bottom(), self.flow[1].get_top(), color=MUTED, buff=0.1)
        self.show(self.flow[0])
        self.play(GrowArrow(arrow), FadeIn(self.flow[1]), run_time=1.0)
        self.flow.add(arrow)

    def deep(self):
        box, name = self.box(4.8, 1.9, -0.9, ORANGE, 0.2, "Deep Learning", 24)
        name.move_to(box)
        self.play(GrowFromCenter(box), FadeIn(name), run_time=1.0)

    def layers(self):
        cols = [[np.array([2.3 + 0.9 * i, 0.1 + (n - 1) * 0.3 - 0.6 * k, 0]) for k in range(n)]
                for i, n in enumerate((3, 5, 5, 2))]
        links = VGroup(*[Line(a, b, stroke_width=1, color=MUTED) for l, r in zip(cols, cols[1:]) for a in l for b in r])
        nodes = VGroup(*[Dot(p, radius=0.11, color=ORANGE) for c in cols for p in c])
        self.play(FadeOut(self.flow), FadeIn(links), FadeIn(nodes), run_time=1.2)

    def two_kinds(self):
        self.fresh("two kinds of AI")
        kinds = VGroup(card("traditional AI", BLUE, 5.0, 1.2, 32).move_to([-3.4, 0.4, 0]),
                       card("generative AI", ORANGE, 5.0, 1.2, 32).move_to([3.4, 0.4, 0]))
        self.show(*kinds, run_time=1.4, lag=0.5)

    def traditional(self):
        self.fresh("traditional (predictive) AI", color=BLUE)
        self.ways = VGroup(card("rules\npeople wrote", BLUE, 4.6, 1.3, 30).move_to([-3.2, 1.6, 0]),
                           card("machine learning\nthat predicts", GREEN, 4.6, 1.3, 30).move_to([3.2, 1.6, 0]))
        self.show(*self.ways, run_time=1.4, lag=0.5)

    # The roast chicken analogy is from Daniel Bourke's PyTorch course; the drawings here are our own.
    def panel(self, y, color, heading, columns):
        box = RoundedRectangle(width=13.4, height=2.4, corner_radius=0.25, color=color, fill_opacity=0.08).move_to(UP * y)
        labels = VGroup(*[words(t, 22, MUTED).move_to([x, y + 0.92, 0]) for t, x in columns])
        return VGroup(box, words(heading, 24, color).move_to([-5.0, y + 0.92, 0]), labels)

    def rules(self):
        self.fresh("algorithmic: rules a person wrote", color=BLUE)
        self.top = self.panel(1.15, BLUE, "algorithmic", (("rules", -0.3), ("output", 4.6)))
        self.show(self.top, note("analogy from Daniel Bourke's PyTorch course", -2.75, 20), run_time=0.8)

    def recipe(self):
        self.show(ingredients().move_to([-4.6, 0.95, 0]), run_time=0.8)
        self.show(steps_list().move_to([-0.3, 0.9, 0]), run_time=1.2)

    def cook(self):
        arrow = Arrow([2.0, 0.9, 0], [3.2, 0.9, 0], color=BLUE, buff=0)
        self.play(GrowArrow(arrow), run_time=0.6)
        self.show(roast().move_to([4.6, 0.9, 0]), run_time=1.0)

    def every(self):
        self.show(words("every step written by hand", 24, GOLD).move_to([-0.3, -0.45, 0]), run_time=0.8)

    def turn(self):
        self.clear_stage(self.top)
        self.show(title("predictive: rules learned from examples", 3.1, 34, GREEN), run_time=0.4)
        self.play(self.top.animate.set_stroke(opacity=0.5), run_time=0.1)
        self.add(ingredients().move_to([-4.6, 0.95, 0]), steps_list().move_to([-0.3, 0.9, 0]),
                 Arrow([2.0, 0.9, 0], [3.2, 0.9, 0], color=BLUE, buff=0), roast().move_to([4.6, 0.9, 0]))
        self.bottom = self.panel(-1.4, GREEN, "machine learning", (("output", -0.3), ("rules", 4.6)))
        self.show(self.bottom, run_time=0.8)

    def given(self):
        self.show(ingredients().move_to([-4.6, -1.6, 0]), run_time=0.8)
        plates = VGroup(*[roast().scale(0.62) for _ in range(3)]).arrange(RIGHT, buff=0.15).move_to([-0.3, -1.6, 0])
        self.show(*plates, run_time=1.4, lag=0.4)

    def found(self):
        arrow = Arrow([2.0, -1.65, 0], [3.2, -1.65, 0], color=GREEN, buff=0)
        self.play(GrowArrow(arrow), run_time=0.6)
        self.show(*steps_list(GREEN).move_to([4.8, -1.65, 0]), run_time=1.6, lag=0.3)

    def answers(self):
        self.show(words("examples + answers", 24, GOLD).move_to([-0.3, -2.3, 0]), run_time=0.8)

    def judges(self):
        self.clear_stage()
        row = cards(("rules people wrote", "rules learned\nfrom examples"), BLUE, 5.0, 1.3, 30, 0.8, 0.8)
        self.show(*row, run_time=1.0)
        self.show(note("both judge or predict, neither creates", -1.0, 32), run_time=0.8)

    def generative(self):
        self.fresh("generative AI", color=ORANGE)
        self.prompt = card("a request", INK, 2.8, 1.1, 26).move_to([-4.3, 0.6, 0])
        self.model = card("generative\nmodel", ORANGE, 3.0, 1.5, 28).move_to([0, 0.6, 0])
        self.show(self.prompt, self.model, run_time=1.0, lag=0.3)
        out = card("new content", GREEN, 2.8, 1.1, 26).move_to([4.3, 0.6, 0])
        self.play(GrowArrow(Arrow(self.prompt.get_right(), self.model.get_left(), color=MUTED, buff=0.1)),
                  GrowArrow(Arrow(self.model.get_right(), out.get_left(), color=MUTED, buff=0.1)),
                  FadeIn(out), run_time=1.2)

    def makes(self):
        self.kindsof = cards(("text", "pictures", "sound"), GREEN, 2.4, 0.8, 26, -1.5)
        self.show(*self.kindsof, run_time=1.6, lag=0.5)

    def huge(self):
        pile = VGroup(*[Square(0.32, color=MUTED, fill_opacity=0.5) for _ in range(48)]).arrange_in_grid(3, 16, 0.1)
        pile.move_to(UP * 2.2)
        self.show(*pile, run_time=1.8, lag=0.03)

    def llm(self):
        self.fresh("large language model (LLM)", color=ORANGE)
        self.show(note("generative AI for language: it reads and writes text", 1.9, 30), run_time=0.8)

    def famous(self):
        self.llms = VGroup(card("GPT\n(ChatGPT), OpenAI", GREEN, 4.6, 1.3, 28).move_to([-2.7, 0.5, 0]),
                           card("Gemini\nGoogle", GREEN, 4.6, 1.3, 28).move_to([2.7, 0.5, 0]))
        self.show(*self.llms, run_time=1.4, lag=0.6)

    def famous_more(self):
        more = VGroup(card("Claude\nAnthropic", GREEN, 4.6, 1.3, 28).move_to([-2.7, -1.2, 0]),
                      card("Llama\nMeta", GREEN, 4.6, 1.3, 28).move_to([2.7, -1.2, 0]))
        self.show(*more, run_time=1.4, lag=0.6)

    def piece(self):
        self.fresh("large language model (LLM)", color=ORANGE)
        line = words("The unit is cooling normally today", 36, GREEN).move_to(UP * 0.3)
        self.play(Write(line), run_time=2.4)

    def sure(self):
        self.clear_stage()
        bubble = card("“The capital of that country is ...”\nsaid with full confidence", ORANGE, 8.0, 1.8, 28)
        cross = words("may be wrong: check it", 34, RED).move_to(DOWN * 1.6)
        self.show(bubble.move_to(UP * 0.8), run_time=1.0)
        self.show(cross, run_time=0.8)

    def why(self):
        self.clear_stage()
        self.show(words("Why not an LLM for this study?", 46, GOLD), run_time=1.0)

    def reason(self, y, text):
        self.show(card(text, ORANGE, 11.0, 0.9, 28).move_to(UP * y), run_time=0.8)

    def why_text(self):
        self.fresh("why not an LLM here?", color=GOLD)
        self.reason(1.8, "made for language  •  our data is sensor numbers")

    def why_normal(self):
        self.reason(0.6, "does not know what is normal for our units")

    def why_repeat(self):
        self.reason(-0.6, "answers can vary  •  we need a repeatable score")

    def why_cost(self):
        self.reason(-1.8, "big and costly  •  our models run on a laptop")

    def ours(self):
        self.clear_stage()
        row = cards(("aircon readings", "our model", "a score:\nhow unusual"), GREEN, 3.2, 1.3, 28, 0.6, 1.0)
        arrows = [Arrow(a.get_right(), b.get_left(), color=MUTED, buff=0.1) for a, b in zip(row, row[1:])]
        self.show(*row, run_time=1.4, lag=0.4)
        self.play(*[GrowArrow(a) for a in arrows], run_time=0.6)
        self.show(note("no new content is made", -1.6, 30), run_time=0.5)

    def how(self):
        self.fresh("how does a machine learn?")
        self.dots = VGroup(*[Dot([-4 + 0.55 * i, -1.6 + 0.22 * i + d, 0], radius=0.1, color=BLUE)
                             for i, d in enumerate(np.random.default_rng(2).normal(0, 0.3, 15))])
        self.show(*self.dots, run_time=1.6, lag=0.08)

    def fit(self):
        self.model_line = Line([-4.3, -0.3, 0], [4.3, -0.3, 0], color=GREEN, stroke_width=6)
        self.show(self.model_line)
        best = np.polyfit([d.get_x() for d in self.dots], [d.get_y() for d in self.dots], 1)
        end = lambda x: [x, np.polyval(best, x), 0]
        self.play(Transform(self.model_line, Line(end(-4.3), end(4.3), color=GREEN, stroke_width=6)), run_time=1.8)
        self.best = best
        self.show(words("adjust the model until it fits", 28, GREEN).move_to(UP * 2.0))

    def test(self):
        new = VGroup(*[Dot([x, np.polyval(self.best, x) + d, 0], radius=0.14, color=ORANGE)
                       for x, d in ((-2.2, 0.2), (0.6, -0.25), (3.0, 0.15))])
        self.show(*new, run_time=1.4, lag=0.4)
        self.show(words("new examples: does it still fit?", 28, ORANGE).move_to(DOWN * 2.4))

    def three(self):
        self.fresh("three main types")
        self.types = cards(("supervised", "unsupervised", "reinforcement"), INK, 3.6, 1.2, 30, 0.4, 0.5)
        self.show(*self.types, run_time=1.8, lag=0.5)

    def supervised(self):
        self.fresh("1. supervised learning", color=BLUE)
        self.show(words("every example comes with its answer", 30).move_to(UP * 2.0))

    def labelled(self):
        self.photos = VGroup(*[card(t, BLUE, 2.2, 1.5, 30) for t in ("cat", "dog", "cat", "dog")])
        self.photos.arrange(RIGHT, buff=0.5).move_to(UP * 0.4)
        self.show(*self.photos, run_time=1.8, lag=0.4)

    def outputs(self):
        both = VGroup(card("classification\ncat or dog?", GREEN, 4.6, 1.4, 28),
                      card("regression\nhow many kilograms?", GOLD, 4.6, 1.4, 28))
        both.arrange(RIGHT, buff=0.8).move_to(DOWN * 1.7)
        self.show(*both, run_time=1.6, lag=0.5)

    def unsupervised(self):
        self.fresh("2. unsupervised learning", color=GREEN)
        self.pts = VGroup(*[dot_cloud(c, 16, MUTED, k) for k, c in enumerate(((-3.2, 0.2), (0.4, -1.0), (2.4, 1.0)))])
        self.show(*self.pts, run_time=1.6, lag=0.2)

    def structure(self):
        self.play(*[g.animate.set_color(c) for g, c in zip(self.pts, (BLUE, GREEN, GOLD))], run_time=1.2)
        rings = VGroup(*[Circle(radius=0.95, color=g[0].get_color()).move_to(g) for g in self.pts])
        self.play(Create(rings), run_time=1.6)
        self.rings = rings

    def uses(self):
        odd = Dot([5.0, -1.6, 0], radius=0.16, color=ORANGE)
        self.play(FadeIn(odd, scale=3), run_time=0.6)
        self.play(Flash(odd, color=ORANGE), run_time=0.8)
        self.show(words("odd one", 26, ORANGE).next_to(odd, UP, buff=0.2))
        self.show(words("group  •  compress  •  spot the odd one", 28).move_to(DOWN * 2.5))

    def reinforce(self):
        self.fresh("3. reinforcement learning", color=GOLD)
        self.agent = card("learner", GOLD, 3.0, 1.2, 30).move_to([-3.4, 0.4, 0])
        self.world = card("world", INK, 3.0, 1.2, 30).move_to([3.4, 0.4, 0])
        self.show(self.agent, self.world)
        self.go = CurvedArrow(self.agent.get_top(), self.world.get_top(), angle=-PI / 3, color=MUTED)
        self.play(Create(self.go), FadeIn(words("action", 26).move_to([0, 2.15, 0])), run_time=1.2)

    def reward(self):
        back = CurvedArrow(self.world.get_bottom(), self.agent.get_bottom(), angle=-PI / 3, color=MUTED)
        self.play(Create(back), FadeIn(words("reward or penalty", 26, GOLD).move_to([0, -1.35, 0])), run_time=1.4)

    def dog(self):
        row = VGroup(words("sit  →  treat", 30, GREEN), words("jump on guest  →  no treat", 30, RED))
        row.arrange(RIGHT, buff=1.2).move_to(DOWN * 2.3)
        self.show(*row, run_time=1.6, lag=0.6)

    def mixes(self):
        self.fresh("mixes")
        dots = VGroup(*[Dot([-4.5 + 1.0 * i, 0.4, 0], radius=0.22, color=BLUE if i in (1, 7) else MUTED)
                        for i in range(10)])
        self.show(*dots, run_time=1.6, lag=0.1)
        self.show(note("semi-supervised: a few answers, many without", -0.9, 30))

    def which(self):
        self.clear_stage()
        self.show(words("So which one is our study?", 48, GOLD), run_time=1.2)

    def healthy(self):
        self.clear_stage()
        self.cloud = dot_cloud((-1.0, 0.3), 50, BLUE, 5, 0.6)
        self.show(*self.cloud, run_time=1.8, lag=0.02)
        self.show(words("healthy readings only", 32, BLUE).move_to(UP * 2.7))

    def nolabel(self):
        crossed = words("“fault” labels: none used", 32, RED).move_to(DOWN * 2.2)
        self.show(crossed, run_time=1.0)

    def name(self):
        ring = Circle(radius=2.0, color=GREEN).move_to([-1.0, 0.3, 0])
        odd = Dot([3.9, 0.9, 0], radius=0.18, color=ORANGE)
        self.play(Create(ring), run_time=1.0)
        self.play(FadeIn(odd, scale=3), run_time=0.6)
        self.show(words("unsupervised\nanomaly detection", 34, GREEN, line_spacing=0.8).move_to([4.6, -0.8, 0]))

    def models_a(self):
        self.fresh("four models, compared")
        self.a = VGroup(card("Isolation Forest", BLUE, 5.0, 1.1, 30).move_to([-2.9, 1.0, 0]),
                        card("One-Class SVM", BLUE, 5.0, 1.1, 30).move_to([2.9, 1.0, 0]))
        self.show(*self.a, run_time=1.8, lag=0.6)

    def models_b(self):
        b = VGroup(card("Gaussian Mixture", BLUE, 5.0, 1.1, 30).move_to([-2.9, -0.7, 0]),
                   card("Autoencoder", BLUE, 5.0, 1.1, 30).move_to([2.9, -0.7, 0]))
        self.show(*b, run_time=1.8, lag=0.6)

    def check(self):
        self.clear_stage()
        self.show(words("unusual = check it", 56, ORANGE).move_to(UP * 0.7), run_time=1.0)
        self.show(words("unusual ≠ broken", 40, MUTED).move_to(DOWN * 0.8), run_time=0.8)


class Sampling(Scenes):
    clip = "sampling"
    scenes = ("question trial windows healthy visit round shuffle rounds total injected faults phases "
              "stages totals setting teach test alike")

    def question(self):
        unit = aircon().shift(UP * 1.0)
        self.show(unit, run_time=0.8)
        self.show(words("how is the data collected?", 40, ORANGE).move_to(DOWN * 2.0))

    def trial(self):
        self.fresh("one trial")
        self.wave = signal(-5.4, 5.4, 0.8)
        span = DoubleArrow([-5.4, -0.2, 0], [5.4, -0.2, 0], color=INK, buff=0, tip_length=0.2, stroke_width=3)
        self.span = VGroup(span, words("60 seconds", 30).next_to(span, DOWN, buff=0.2))
        self.play(Create(self.wave), run_time=1.6)
        self.show(self.span)

    def windows(self):
        boxes = VGroup(*[Rectangle(width=1.8, height=1.2, color=GREEN).move_to([x, 0.8, 0])
                         for x in np.linspace(-4.5, 4.5, 6)])
        tags = VGroup(*[words("10 s", 24, GREEN).next_to(b, UP, buff=0.12) for b in boxes])
        self.play(LaggedStart(*[Create(b) for b in boxes], lag_ratio=0.3), run_time=1.8)
        self.show(tags)
        self.show(note("6 windows per trial", -1.8, 30))

    def healthy(self):
        self.fresh("healthy units: 20", color=BLUE)
        self.units = VGroup(*[card(str(i), BLUE, 1.25, 0.95, 28) for i in range(1, 21)])
        self.units.arrange_in_grid(rows=2, cols=10, buff=0.12).move_to(UP * 0.7)
        self.show(*self.units, run_time=2.0, lag=0.06)
        self.show(note("split-type, inverter and non-inverter, two campus buildings", -0.9, 28))

    def visit(self):
        self.play(self.units[0][0].animate.set_stroke(GOLD, 8), run_time=0.6)
        self.trials = VGroup(*[Square(0.34, color=GOLD, fill_opacity=0.7) for _ in range(20)]).arrange(RIGHT, buff=0.1)
        self.trials.move_to(DOWN * 1.8)
        self.show(*self.trials, run_time=1.8, lag=0.07)
        self.label = words("1 visit = 20 trials", 30, GOLD).move_to(DOWN * 2.5)
        self.show(self.label, run_time=0.5)

    def round(self):
        self.play(FadeOut(self.trials, self.label), run_time=0.4)
        self.play(LaggedStart(*[u[0].animate.set_fill(GOLD, 0.45) for u in self.units], lag_ratio=0.12), run_time=2.4)
        self.show(words("1 round = 20 visits = 400 trials", 32, GOLD).move_to(DOWN * 2.0))

    def shuffle(self):
        order = np.random.default_rng(11).permutation(20)
        spots = [u.get_center().copy() for u in self.units]
        self.play(*[u[0].animate.set_fill(opacity=0) for u in self.units], run_time=0.4)
        self.play(*[self.units[i].animate.move_to(spots[k]) for k, i in enumerate(order)], run_time=2.0)

    def rounds(self):
        self.fresh("how many rounds?")
        self.cols = VGroup(card("round 1", GOLD, 3.0, 1.4, 30), card("round 2", GOLD, 3.0, 1.4, 30),
                           card("round 3\n(target)", GREEN, 3.0, 1.4, 30)).arrange(RIGHT, buff=0.6).move_to(UP * 0.6)
        self.show(*self.cols, run_time=2.0, lag=0.6)
        self.show(note("at least 2; a third if time allows", -1.2, 30))

    def total(self):
        self.show(words("2 rounds: 800 trials = 4,800 windows", 34, BLUE).move_to(DOWN * 2.0), run_time=1.0)
        self.show(words("3 rounds: 1,200 trials = 7,200 windows", 28, GREEN).move_to(DOWN * 2.65), run_time=0.8)

    def injected(self):
        self.fresh("injected units: 3 home aircons", color=ORANGE)
        self.homes = cards(("home unit 1", "home unit 2", "home unit 3"), ORANGE, 3.4, 1.0, 28, 1.8, 0.5)
        self.show(*self.homes, run_time=1.6, lag=0.4)

    def faults(self):
        self.rows = VGroup(*[card(t, RED, 3.4, 0.8, 26) for t in
                             ("blocked return air", "reduced fan speed", "loose front panel")])
        self.rows.arrange(DOWN, buff=0.3).move_to([-4.2, -0.8, 0])
        self.show(*self.rows, run_time=1.8, lag=0.5)

    def phases(self):
        self.grid = VGroup()
        for row in self.rows:
            for name, x, color in (("before", -0.6, BLUE), ("with fault", 2.0, ORANGE), ("removed", 4.6, GREEN)):
                self.grid.add(card(name, color, 2.3, 0.8, 24).move_to([x, row.get_y(), 0]))
        self.show(*self.grid, run_time=2.0, lag=0.12)

    def stages(self):
        self.play(*[Transform(c, card(f"{('before', 'with fault', 'removed')[i % 3]}\n20 trials",
                                      (BLUE, ORANGE, GREEN)[i % 3], 2.3, 0.8, 20).move_to(c))
                    for i, c in enumerate(self.grid)], run_time=1.4)

    def totals(self):
        self.clear_stage()
        lines = VGroup(words("3 faults × 3 stages × 20 = 180 trials per unit", 34),
                       words("3 units × 180 = 540 trials", 34, ORANGE),
                       words("= 3,240 windows", 34, ORANGE)).arrange(DOWN, buff=0.45)
        self.show(*lines, run_time=2.4, lag=0.6)

    def setting(self):
        self.fresh("same setup every time")
        row = cards(("cooling\n20 °C", "full fan", "louver\nfixed", "doors and\nwindows shut"),
                    INK, 2.8, 1.5, 28, 0.5, 0.3)
        self.show(*row, run_time=1.8, lag=0.3)
        self.show(note("full fan, except for the reduced-fan-speed fault", -1.5, 24))

    def teach(self):
        self.clear_stage()
        self.h = card("healthy units\n20", BLUE, 3.4, 1.6, 32).move_to([-4.0, 0.8, 0])
        self.m = card("models", GREEN, 3.0, 1.6, 32).move_to([1.0, 0.8, 0])
        self.show(self.h, self.m)
        self.play(GrowArrow(Arrow(self.h.get_right(), self.m.get_left(), color=BLUE, buff=0.1)),
                  FadeIn(words("learn", 28, BLUE).move_to([-1.5, 1.4, 0])), run_time=1.2)

    def test(self):
        i = card("injected units\n3", ORANGE, 3.4, 1.6, 32).move_to([1.0, -1.7, 0])
        self.show(i)
        self.play(GrowArrow(Arrow(i.get_top(), self.m.get_bottom(), color=ORANGE, buff=0.1)),
                  FadeIn(words("only test", 28, ORANGE).move_to([2.4, -0.45, 0])), run_time=1.2)

    def alike(self):
        self.fresh("trials are not independent")
        groups = VGroup(*[dot_cloud((x, 0.4), 20, c, k, 0.22) for k, (x, c) in
                          enumerate(zip((-4, -1.3, 1.4, 4.1), (BLUE, GREEN, GOLD, ORANGE)))])
        self.show(*groups, run_time=1.6, lag=0.3)
        self.show(note("one visit, one cluster: the spread of units is what counts", -1.6, 28))


class Tuning(Scenes):
    clip = "hyperparameter_tuning"
    scenes = ("question parameters hypers oven overfit underfit grid iforest ocsvm gmm autoencoder total "
              "split holdout setline count gap repeat limit none ae_rule gmm_rule other_rule tie "
              "open_choice nofault")

    def question(self):
        self.show(words("hyperparameter tuning", 56, GOLD), run_time=1.4)

    def parameters(self):
        self.fresh("two kinds of settings")
        self.p = card("parameters\nlearned from data", GREEN, 5.0, 2.0, 32).move_to([-3.1, 0.3, 0])
        self.show(self.p)

    def hypers(self):
        self.h = card("hyperparameters\nset by us, before", GOLD, 5.0, 2.0, 32).move_to([3.1, 0.3, 0])
        self.show(self.h)

    def oven(self):
        self.show(words("oven heat: you choose it", 30, GOLD).next_to(self.h, DOWN, buff=0.45), run_time=0.8)
        self.show(words("the cake: it turns out", 30, GREEN).next_to(self.p, DOWN, buff=0.45), run_time=0.8)

    def boundary_picture(self, radius_x, radius_y, color, wiggle=0.0):
        angles = np.linspace(0, TAU, 200)
        r = 1 + wiggle * np.sin(13 * angles)
        points = np.c_[radius_x * r * np.cos(angles), 0.1 + radius_y * r * np.sin(angles), 0 * angles]
        return VMobject(color=color, stroke_width=5).set_points_as_corners(points)

    def overfit(self):
        self.fresh("overfit", color=RED)
        self.train = dot_cloud((0, 0.1), 45, BLUE, 1, 0.6)
        self.new = VGroup(*[Dot([1.35 * r * np.cos(a), 0.1 + 1.2 * r * np.sin(a), 0], radius=0.12, color=ORANGE)
                            for a, r in ((0.3, 1.4), (1.5, 1.35), (2.6, 1.45), (3.7, 1.3), (5.2, 1.4))])
        self.edge = self.boundary_picture(1.35, 1.2, RED, 0.22)
        self.show(*self.train, run_time=0.8, lag=0.01)
        self.play(Create(self.edge), run_time=1.0)
        self.show(*self.new, run_time=0.8, lag=0.1)
        self.show(note("healthy but new (orange) falls outside", -2.3, 28), run_time=0.5)

    def underfit(self):
        self.fresh("underfit", color=RED)
        self.show(*dot_cloud((0, 0.1), 45, BLUE, 1, 0.6), run_time=0.8, lag=0.01)
        self.play(Create(self.boundary_picture(5.5, 2.3, RED)), run_time=1.2)
        odd = Dot([3.6, 0.6, 0], radius=0.16, color=ORANGE)
        self.play(FadeIn(odd, scale=3), run_time=0.6)
        self.show(note("an odd reading still looks normal", -2.5, 28), run_time=0.5)

    def grid(self):
        self.fresh("grid search")
        cells = VGroup(*[Square(0.9, color=INK) for _ in range(9)]).arrange_in_grid(3, 3, 0.1).move_to(UP * 0.2)
        self.show(cells)
        self.play(LaggedStart(*[c.animate.set_fill(GOLD, 0.7) for c in cells], lag_ratio=0.2), run_time=2.4)
        self.show(note("every combination on the list is tried", -2.0, 28), run_time=0.5)

    def table(self, name, row_name, rows, col_name, cols, color):
        self.fresh(f"{name}: {len(rows)} × {len(cols)} = {len(rows) * len(cols)}", color=color)
        cell_w, cell_h = 1.7, min(0.75, 3.4 / len(rows))
        x0, y0 = -cell_w * (len(cols) - 1) / 2 + 0.8, 1.3
        cells = VGroup()
        for r, rv in enumerate(rows):
            y = y0 - r * (cell_h + 0.08)
            self.add(words(str(rv), 26, MUTED).move_to([x0 - 1.5, y, 0]))
            for c, _ in enumerate(cols):
                cells.add(Rectangle(width=cell_w - 0.1, height=cell_h, color=color, fill_opacity=0.35)
                          .move_to([x0 + c * cell_w, y, 0]))
        heads = VGroup(*[words(str(v), 26).move_to([x0 + c * cell_w, y0 + 0.75, 0]) for c, v in enumerate(cols)])
        heads.add(words(col_name, 24, MUTED).move_to([x0 + cell_w * (len(cols) - 1) / 2, y0 + 1.25, 0]),
                  words(row_name, 24, MUTED).move_to([x0 - 3.6, y0 - (len(rows) - 1) * (cell_h + 0.08) / 2, 0]))
        self.show(heads, run_time=0.5)
        self.show(*cells, run_time=1.6, lag=0.08)

    def iforest(self):
        self.table("Isolation Forest", "samples per tree", (128, 256, 512), "trees", (100, 200), BLUE)

    def ocsvm(self):
        self.table("One-Class SVM", "gamma (× usual)", (0.5, 1, 2), "nu", (0.01, 0.05, 0.1), GREEN)

    def gmm(self):
        self.table("Gaussian Mixture", "clouds", (1, 2, 3, 4, 5), "cloud shape", ("diagonal", "full"), GOLD)

    def autoencoder(self):
        self.table("Autoencoder", "middle size", (3, 6, 10), "weight decay", ("0.01", "0.0001"), ORANGE)

    def total(self):
        self.clear_stage()
        self.show(words("6 + 9 + 10 + 6 = 31 settings", 48, GOLD).move_to(UP * 0.6), run_time=1.4)
        self.show(words("how is each one judged?", 34).move_to(DOWN * 0.9))

    def split(self):
        self.fresh("five groups of whole units")
        self.g = VGroup(*[card(f"group {i}\n4 units", BLUE, 2.3, 1.5, 28) for i in range(1, 6)])
        self.g.arrange(RIGHT, buff=0.3).move_to(UP * 1.0)
        self.show(*self.g, run_time=2.0, lag=0.3)

    def held(self, k):
        return [card(f"held out\n4 units", ORANGE, 2.3, 1.5, 28) if i == k else
                card(f"train\n4 units", BLUE, 2.3, 1.5, 28) for i in range(5)]

    def holdout(self):
        self.play(*[Transform(c, n.move_to(c)) for c, n in zip(self.g, self.held(4))], run_time=1.2)

    def setline(self):
        self.axis = Line([-5.5, -1.3, 0], [5.5, -1.3, 0], color=MUTED)
        rng = np.random.default_rng(4)
        self.tr = VGroup(*[Dot([x, -1.05 + j, 0], radius=0.07, color=BLUE)
                           for x, j in zip(rng.normal(-2.0, 1.1, 60), rng.uniform(-0.15, 0.15, 60))])
        cut = np.percentile([d.get_x() for d in self.tr], 95)
        self.cut = DashedLine([cut, -2.4, 0], [cut, -0.4, 0], color=INK)
        self.show(self.axis, self.tr, run_time=1.0)
        self.play(Create(self.cut), FadeIn(words("line: 95th percentile of training scores", 24)
                                           .move_to([3.0, -0.35, 0])), run_time=1.2)

    def count(self):
        rng = np.random.default_rng(9)
        self.ho = VGroup(*[Dot([x, -1.75 + j, 0], radius=0.09, color=ORANGE)
                           for x, j in zip(rng.normal(-1.4, 1.3, 30), rng.uniform(-0.15, 0.15, 30))])
        self.show(self.ho, run_time=1.0)
        self.show(words("training: 5% above", 26, BLUE).move_to([-3.4, -2.5, 0]), run_time=0.7)
        self.show(words("held-out: 9% above", 26, ORANGE).move_to([3.4, -2.5, 0]), run_time=0.7)

    def gap(self):
        self.clear_stage()
        self.show(words("gap = held-out − training", 46, GOLD).move_to(UP * 0.8), run_time=1.0)
        self.show(words("9% − 5% = 4 points  (made-up numbers)", 32).move_to(DOWN * 0.7))

    def repeat(self):
        self.fresh("five turns, then average")
        rows = VGroup(*[VGroup(*[Rectangle(width=1.6, height=0.55, color=ORANGE if i == k else BLUE,
                                           fill_opacity=0.7) for i in range(5)]).arrange(RIGHT, buff=0.12)
                        for k in range(5)]).arrange(DOWN, buff=0.14).move_to(DOWN * 0.1)
        self.show(*rows, run_time=2.2, lag=0.5)

    def limit(self):
        self.fresh("first: the gap limit")
        line = Line([-5, 0, 0], [5, 0, 0], color=MUTED)
        limit = DashedLine([0, -0.9, 0], [0, 0.9, 0], color=INK)
        self.marks = VGroup(*[Dot([x, 0, 0], radius=0.18, color=GREEN if x < 0 else RED)
                              for x in (-4, -2.6, -1.1, 1.3, 3.2)])
        self.show(line, limit, words("gap = 5 points", 28).move_to(UP * 1.3))
        self.show(*self.marks, run_time=1.2, lag=0.2)
        self.show(VGroup(words("kept", 32, GREEN).move_to([-2.6, -1.3, 0]),
                         words("dropped", 32, RED).move_to([2.3, -1.3, 0])))

    def none(self):
        self.play(*[m.animate.set_color(RED).shift(RIGHT * 5.0 if m.get_x() < 0 else ORIGIN) for m in self.marks],
                  run_time=1.2)
        pick = min(self.marks, key=lambda m: m.get_x())
        self.play(pick.animate.set_color(GOLD).scale(1.7), run_time=0.8)
        self.show(words("nothing passes: smallest gap", 30, GOLD).move_to(DOWN * 2.2))

    def bars(self, names, values, best, label, color):
        group = VGroup()
        for i, (n, v) in enumerate(zip(names, values)):
            y = 1.4 - 1.1 * i
            bar = Rectangle(width=v, height=0.55, color=GOLD if i == best else color, fill_opacity=0.85)
            bar.move_to([-2.5 + v / 2, y, 0])
            group.add(VGroup(words(n, 28).move_to([-4.3, y, 0]), bar))
        self.show(*group, run_time=1.4, lag=0.3)
        self.show(words(label, 30, GOLD).move_to(DOWN * 2.2))

    def ae_rule(self):
        self.fresh("Autoencoder: rebuild error", color=ORANGE)
        self.bars(("setting A", "setting B", "setting C"), (5.5, 2.8, 4.4), 1, "lowest on held-out units", ORANGE)

    def gmm_rule(self):
        self.fresh("Gaussian Mixture: likelihood", color=GOLD)
        self.bars(("setting A", "setting B", "setting C"), (3.0, 4.2, 6.0), 2, "highest on held-out units", BLUE)

    def other_rule(self):
        self.fresh("Isolation Forest and One-Class SVM", color=GREEN)
        self.bars(("setting A: 9%", "setting B: 5.5%", "setting C: 2%"), (5.4, 3.3, 1.2), 1,
                  "held-out false alarms closest to 5%", BLUE)

    def tie(self):
        self.fresh("near tie")
        a = card("simpler\nsetting", GOLD, 3.6, 1.6, 32).move_to([-2.8, 0.3, 0])
        b = card("more complex\nsetting", MUTED, 3.6, 1.6, 32).move_to([2.8, 0.3, 0])
        self.show(a, b)
        self.play(Indicate(a, color=GOLD), run_time=1.2)
        self.show(note("within one standard error of the best", -1.7, 28))

    def open_choice(self):
        self.fresh("still to decide")
        a = card("tune once,\nreuse everywhere\n(fast)", BLUE, 4.8, 2.2, 30).move_to([-3.0, 0.1, 0])
        b = card("tune again\nin every test\n(slow, stricter)", GREEN, 4.8, 2.2, 30).move_to([3.0, 0.1, 0])
        self.show(a, b, run_time=1.8, lag=0.5)

    def nofault(self):
        self.clear_stage()
        self.show(words("tuning sees healthy data only", 44, BLUE).move_to(UP * 0.6), run_time=1.0)
        self.show(words("fault trials stay unseen until the test", 30, ORANGE).move_to(DOWN * 0.8))
