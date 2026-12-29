"""Blocked return air and reduced fan speed. Procedure: documents/plans/2026-12-07_fault_injection_F1_F3.md.

Only how each fault is made and recorded is shown: no predicted effects, which the draft does not claim.
The airflow line is the one sentence the draft has on it.
"""
import numpy as np
from manim import *

from common import *
from story_clips import RED, card, centred, note, title
from topic_clips import GOLD, Scenes, cards


class Fault(Scenes):
    def unit_side(self):
        """Indoor unit seen from the side: the case, the filter on top, the coil and the blower."""
        case = RoundedRectangle(width=5.2, height=2.8, corner_radius=0.5, color=INK)
        self.filter = DashedLine([-1.9, 1.05, 0], [1.9, 1.05, 0], color=MUTED, stroke_width=8)
        self.coil = VGroup(*[Line([x, 0.2, 0], [x + 0.25, 0.75, 0], color=BLUE, stroke_width=6)
                             for x in np.linspace(-1.8, 1.55, 12)])
        self.wheel = VGroup(Circle(0.55, color=INK), *[Line(ORIGIN, 0.55 * np.array([np.cos(a), np.sin(a), 0]),
                                                            color=MUTED) for a in np.linspace(0, TAU, 8, False)])
        self.wheel.move_to([0, -0.55, 0])
        return VGroup(case, self.filter, self.coil, self.wheel)

    def flow(self, width, color=BLUE):
        arrows = [Arrow([x, 2.3, 0], [x, 1.2, 0], buff=0, color=color, stroke_width=width) for x in (-1.2, 0, 1.2)]
        arrows += [Arrow([x, -1.2, 0], [x, -2.3, 0], buff=0, color=color, stroke_width=width) for x in (-1.2, 1.2)]
        return VGroup(*arrows)

    def parts(self, heading, color, *names):
        self.fresh(heading, color=color)
        for text, pos in names:
            self.show(words(text, 24, MUTED).move_to(pos), run_time=0.4)

    def phases(self, fault, color, removed):
        self.fresh("before, during and after", color=color)
        self.show(*cards((f"pre\nnormal", f"post\n{fault}", f"recovery\n{removed}"), color, 3.4, 1.6, 28, 0.4, 0.5),
                  run_time=1.8, lag=0.5)

    def trials(self):
        self.show(note("20 one-minute trials per stage, on three residential units", -1.6, 28))

    def ours(self):
        self.fresh("what our sensors watch", color=GOLD)
        self.show(*cards(("airflow", "temperatures", "current", "vibration"), BLUE, 2.8, 1.1, 28, 0.4, 0.3),
                  run_time=2.0, lag=0.4)

    def airflow(self):
        self.fresh("what the airflow can show", color=BLUE)
        self.show(card("a sustained drop in airflow fits:\nblocked return path, clogged filter or a failing fan", INK,
                       10.0, 1.9, 30).move_to(UP * 0.3))


class BlockedReturn(Fault):
    clip = "blocked_return"
    scenes = "opening path filter clog sheet safety less sensors airflow stages count recover bridge"

    def opening(self):
        self.show(aircon().shift(UP * 0.9))
        self.show(words("fault 1: blocked return air", 44, ORANGE).move_to(DOWN * 2.0))

    def path(self):
        self.fresh("the path of the air", color=BLUE)
        self.side = self.unit_side()
        self.air = self.flow(6)
        self.show(self.side)
        self.show(*self.air, run_time=1.6, lag=0.2)
        self.show(words("return air in", 24).move_to([3.4, 1.8, 0]), words("cooled air out", 24).move_to([3.4, -1.8, 0]))

    def filter(self):
        self.fresh("the filter catches dust", self.side, self.air, color=BLUE)
        line = self.side[1]
        self.play(Indicate(line, color=GOLD, scale_factor=1.1), run_time=1.4)
        self.show(words("filter", 26, GOLD).move_to([-3.6, 1.05, 0]))

    def clog(self):
        self.fresh("dust builds up", self.side, self.air, color=ORANGE)
        rng = np.random.default_rng(2)
        self.dust = VGroup(*[Dot([x, 1.05 + rng.uniform(-0.1, 0.1), 0], radius=0.06, color=ORANGE)
                             for x in rng.uniform(-1.9, 1.9, 90)])
        self.show(*self.dust, run_time=2.4, lag=0.03)

    def sheet(self):
        self.fresh("our stand-in: a thin sheet", self.side, self.air, color=ORANGE)
        self.cover = Rectangle(width=1.9, height=0.22, color=ORANGE, fill_opacity=1).move_to([-0.95, 1.05, 0])
        self.show(self.cover)
        self.show(words("sheet over part of the filter", 26, ORANGE).move_to([-4.95, 0.4, 0]))

    def safety(self):
        self.fresh("power off first", color=RED)
        self.show(*cards(("breaker off", "open the panel", "fix the sheet", "close, power on"), INK, 2.9, 1.2, 26,
                         0.4, 0.3), run_time=2.0, lag=0.5)

    def less(self):
        self.fresh("less air gets through", color=ORANGE)
        side = self.unit_side()
        air = self.flow(6)
        cover = Rectangle(width=1.9, height=0.22, color=ORANGE, fill_opacity=1).move_to([-0.95, 1.05, 0])
        self.show(side, air, cover)
        self.play(*[a.animate.scale(0.55) for a in air], run_time=1.6)

    def sensors(self):
        self.ours()

    def stages(self):
        self.phases("sheet on", ORANGE, "sheet out")

    def count(self):
        self.trials()

    def recover(self):
        self.fresh("back to normal", color=GREEN)
        self.show(aircon().shift(UP * 0.8))
        self.show(words("recorded again, without the sheet", 30, GREEN).move_to(DOWN * 1.9))

    def bridge(self):
        self.fresh("next: reduced fan speed", color=ORANGE)


class ReducedFan(Fault):
    clip = "reduced_fan"
    scenes = "opening blower motor remote hold no_tools only feel sensors airflow stages count bridge"

    def opening(self):
        self.show(aircon().shift(UP * 0.9))
        self.show(words("fault 2: reduced fan speed", 44, ORANGE).move_to(DOWN * 2.0))

    def spin(self, turns, time):
        self.play(Rotate(self.side[3], turns * TAU, about_point=self.side[3][0].get_center()), run_time=time,
                  rate_func=linear)

    def blower(self):
        self.fresh("the blower moves the air", color=BLUE)
        self.side = self.unit_side()
        self.air = self.flow(6)
        self.show(self.side, *self.air)
        self.spin(3, 2.4)

    def motor(self):
        self.fresh("a slower blower", self.side, self.air, color=ORANGE)
        self.play(*[a.animate.scale(0.55) for a in self.air], run_time=0.8)
        self.spin(1, 2.6)

    def fan_cards(self):
        self.show(*cards(("fan: MAX", "fan: LOW"), INK, 3.6, 1.5, 34, 0.5, 2.0), run_time=1.6, lag=0.6)
        self.show(Arrow(LEFT * 0.8 + UP * 0.5, RIGHT * 0.8 + UP * 0.5, color=GOLD, buff=0))

    def remote(self):
        self.fresh("our stand-in: the remote", color=ORANGE)
        self.fan_cards()
        self.show(note("photograph the display as a record", -1.4, 28))

    def no_tools(self):
        self.fresh("no tools, nothing to open", color=GREEN)
        self.fan_cards()
        self.show(note("the unit stays powered and closed", -1.4, 28))

    def only(self):
        self.fresh("the one exception", color=GOLD)
        self.show(card("every other recording:\nfan at maximum", INK, 6.0, 1.7, 32).move_to(UP * 0.6))
        self.show(card("this fault only:\nfan at lowest", ORANGE, 6.0, 1.7, 32).move_to(DOWN * 1.4))

    def feel(self):
        self.fresh("slower fan, less air", color=BLUE)
        for y, width, label, color in ((0.9, 9, "maximum", GREEN), (-1.1, 3, "lowest", ORANGE)):
            self.show(words(label, 30, color).move_to([-4.5, y, 0]),
                      Arrow([-3, y, 0], [-3 + (7 if width == 9 else 3.5), y, 0], color=color, buff=0,
                            stroke_width=width * 1.5))

    def sensors(self):
        self.ours()

    def stages(self):
        self.phases("low speed", ORANGE, "back to max")

    def count(self):
        self.trials()

    def bridge(self):
        self.fresh("next: blower imbalance", color=RED)
