"""Blower weight imbalance, and the three vibration features. Plan: documents/plans/2026-12-29_weight_imbalance_clip.md

Drawings are illustrations. The last spectrum and its RMS values are measured (one first test on one unit,
calibration/vibration_checks/). Balance values follow documents/plans/2026-12-27_vibration_analysis_and_imbalance.md.
"""
import json
from pathlib import Path

import numpy as np
from manim import *

from common import *
from story_clips import RED, card, centred, note, title
from topic_clips import GOLD, Scenes, cards

REPO = Path(__file__).resolve().parents[2]
RATE = 100
SPIN = 23.2  # Hz at 1390 rpm
RUNS = ("normal_20261229_003545", "imbalance-2g_20261229_011633")


def plot(xs, ys, left, bottom, width, height, x_max, y_max, color):
    points = [[left + width * x / x_max, bottom + height * min(y, y_max) / y_max, 0] for x, y in zip(xs, ys)]
    return VMobject(color=color, stroke_width=3).set_points_as_corners(points)


def axes(left, bottom, width, height, x_name, y_name, ticks=(), x_max=1):
    lines = VGroup(Line([left, bottom, 0], [left + width, bottom, 0], color=MUTED),
                   Line([left, bottom, 0], [left, bottom + height, 0], color=MUTED))
    names = VGroup(words(x_name, 20, MUTED).move_to([left + width / 2, bottom - 0.55, 0]),
                   words(y_name, 20, MUTED).rotate(PI / 2).move_to([left - 0.3, bottom + height / 2, 0]))
    marks = VGroup(*[words(str(t), 18, MUTED).move_to([left + width * t / x_max, bottom - 0.22, 0]) for t in ticks])
    return VGroup(lines, names, marks)


def measured_spectrum(name):
    """(frequency, amplitude in m/s^2, RMS) averaged over the complete 10-s windows of one saved run."""
    cfg = json.loads((REPO / "codes/experiment/features/calibration.json").read_text())["vibration"]
    data = np.loadtxt(REPO / "calibration/vibration_checks" / f"{name}.csv", delimiter=",", skiprows=1)
    xyz = data[:, 2:5] / cfg["counts_per_g"] * cfg["g"]
    spectra, rms = [], []
    for i in range(0, len(xyz) - 999, 1000):
        w = xyz[i:i + 1000] - xyz[i:i + 1000].mean(axis=0)
        spectra.append(2 * np.sqrt((np.abs(np.fft.rfft(w, axis=0)) ** 2).sum(axis=1)) / 1000)
        rms.append(np.sqrt((w ** 2).mean(axis=0).sum()))
    return np.fft.rfftfreq(1000, 1 / RATE), np.mean(spectra, axis=0), float(np.mean(rms))


class WeightImbalance(Scenes):
    clip = "weight_imbalance"
    scenes = ("opening roadmap vibrate sensor numbers fft_brief spectrum fan heavy centripetal "
              "centripetal_name reaction rotate once formula force_example force_result equivalent "
              "equivalent_result equivalent_hold same same_example iso grades g16 allowed example ends "
              "weight hold thesis_node thesis_fault thesis_attach thesis_phases thesis_tests "
              "measured result closing ")

    # ---- opening
    def opening(self):
        self.show(aircon().shift(UP * 1.1), run_time=0.9)
        self.show(words("why does a fan shake?", 44, ORANGE).move_to(DOWN * 2.0))

    def roadmap(self):
        self.clear_stage()
        parts = ("1. vibration analysis", "2. FFT and spectrum", "3. weight imbalance", "4. ISO guidelines",
                 "5. what this thesis uses")
        rows = VGroup(*[words(p, 32) for p in parts]).arrange(DOWN, buff=0.35, aligned_edge=LEFT).move_to(UP * 0.3)
        self.show(*rows, run_time=2.0, lag=0.25)

    # ---- 1. vibration analysis
    def vibrate(self):
        self.fresh("1. vibration analysis", color=BLUE)
        unit = aircon()[:3].shift(UP * 0.4)
        self.show(unit)
        for dx in (0.12, -0.24, 0.24, -0.24, 0.12):
            self.play(unit.animate.shift(RIGHT * dx), run_time=0.16)
        self.show(note("every running machine shakes a little", -1.8, 28))

    def sensor(self):
        self.fresh("an accelerometer feels the shaking", color=BLUE)
        chip = card("MPU6500", GREEN, 2.6, 1.6, 30).move_to(LEFT * 0.5 + DOWN * 0.2)
        start = chip.get_center()
        arrows = VGroup()
        for name, way, color in (("X", UP, BLUE), ("Y", RIGHT, ORANGE), ("Z", DL * 0.75, GREEN)):
            a = Arrow(start + way * 1.0, start + way * 2.3, color=color, buff=0)
            arrows.add(VGroup(a, words(name, 30, color).next_to(a.get_end(), way, buff=0.15)))
        self.show(chip)
        self.show(*arrows, run_time=1.4, lag=0.3)

    def trace(self, y, color, amp=0.55, freq=SPIN, noise=0.2, seed=1, seconds=1.0):
        t = np.linspace(0, seconds, 500)
        wave = np.sin(2 * np.pi * 5 * freq / SPIN * t) + noise * np.random.default_rng(seed).normal(0, 1, len(t))
        return VMobject(color=color, stroke_width=3).set_points_as_corners(
            [[-5.5 + 11 * a / seconds, y + amp * w, 0] for a, w in zip(t, wave)])

    def samples(self):
        self.fresh("100 readings every second", color=BLUE)
        waves = VGroup(*[self.trace(y, c, 0.35, seed=s) for y, c, s in
                         ((1.5, BLUE, 1), (0.1, ORANGE, 2), (-1.3, GREEN, 3))])
        self.play(Create(waves), run_time=2.0)
        self.show(note("on each of the three axes", -2.4, 26))

    def window(self):
        self.fresh("cut into 10-second windows", color=BLUE)
        wave = self.trace(0.4, BLUE, 0.7, noise=0.3)
        box = Rectangle(width=2.6, height=2.3, color=GOLD).move_to([-4.0, 0.4, 0])
        self.play(Create(wave), run_time=1.2)
        self.show(box)
        self.play(box.animate.shift(RIGHT * 2.7), run_time=0.9)
        self.show(note("10 s = 1,000 readings per axis", -1.8, 30))

    def numbers(self):
        self.fresh("three numbers every 10 seconds", color=BLUE)
        self.show(*cards(("RMS\nhow strong", "kurtosis\nhow sharp", "peak Hz\nhow fast"), GREEN, 3.4, 1.7, 30, 0.2, 0.5),
                  run_time=2.0, lag=0.6)

    # ---- 2. FFT and spectrum
    def parts_of_signal(self):
        t = np.linspace(0, 1, 500)
        return t, np.sin(2 * np.pi * 3 * t), 0.45 * np.sin(2 * np.pi * 11 * t)

    def fft_brief(self):
        self.fresh("2. FFT and spectrum", color=ORANGE)
        t, a, b = self.parts_of_signal()
        total = plot(t, a + b + 1.6, -5.8, -0.9, 4.6, 2.4, 1, 3.2, INK)
        arrow = Arrow([-0.8, 0.3, 0], [0.8, 0.3, 0], color=GOLD, buff=0)
        name = words("FFT", 30, GOLD).next_to(arrow, UP, buff=0.15)
        bars = VGroup(Line([2.2, -0.9, 0], [2.2, 1.7, 0], color=BLUE, stroke_width=12),
                      Line([4.2, -0.9, 0], [4.2, 0.3, 0], color=ORANGE, stroke_width=12),
                      Line([1.4, -0.9, 0], [5.6, -0.9, 0], color=MUTED))
        self.play(Create(total), run_time=1.4)
        self.show(arrow, name, run_time=0.6)
        self.show(bars)
        self.show(words("time", 22, MUTED).move_to([-3.5, -1.5, 0]), words("frequency", 22, MUTED).move_to([3.5, -1.5, 0]))

    def stick(self, x_hz, height, color, x_max=50):
        x = -5 + 10 * x_hz / x_max
        return Line([x, -1.6, 0], [x, -1.6 + height, 0], color=color, stroke_width=12)

    def spectrum(self):
        self.fresh("the spectrum")
        frame = axes(-5, -1.6, 10, 3.6, "frequency (Hz)", "strength", (0, 10, 20, 30, 40, 50), 50)
        sticks = VGroup(self.stick(23, 3.0, BLUE), self.stick(40, 0.9, ORANGE))
        self.show(frame)
        self.play(*[GrowFromEdge(s, DOWN) for s in sticks], run_time=1.2)
        self.show(words("tallest bar: the main rhythm", 26, GOLD).next_to(sticks[0], RIGHT, buff=0.35).shift(UP * 1.0))

    # ---- 3. weight imbalance
    def blower(self, centre, radius=1.5):
        ring = Circle(radius, color=INK, stroke_width=4).move_to(centre)
        blades = VGroup(*[Line(ring.point_at_angle(a), centre + (ring.point_at_angle(a + 0.35) - centre) * 0.72,
                               color=MUTED, stroke_width=4) for a in np.linspace(0, TAU, 24, endpoint=False)])
        return VGroup(ring, blades, Dot(centre, radius=0.1, color=INK))

    def fan(self):
        self.fresh("3. weight imbalance", color=RED)
        self.wheel = self.blower(np.array([0, -0.2, 0]))
        self.show(self.wheel)
        self.play(Rotate(self.wheel, TAU, about_point=self.wheel[2].get_center()), run_time=2.0, rate_func=linear)
        self.show(words("balanced: weight even all around", 26, GREEN).move_to(DOWN * 2.4))

    def heavy(self):
        self.fresh("one heavy spot", self.wheel, color=RED)
        centre = self.wheel[2].get_center()
        self.weight = Dot(centre + UP * 1.5, radius=0.17, color=ORANGE)
        self.show(self.weight)
        self.show(words("added mass", 26, ORANGE).next_to(self.weight, RIGHT, buff=0.35).shift(UP * 0.35))

    def centripetal(self):
        self.fresh("something has to hold it", self.wheel, self.weight, color=RED)
        centre = self.wheel[2].get_center()
        self.inward = Arrow(centre + UP * 1.4, centre + UP * 0.35, color=GOLD, buff=0)
        self.show(self.inward)
        self.show(words("pull toward the centre", 26, GOLD).move_to(centre + RIGHT * 3.6 + UP * 0.6))

    def centripetal_name(self):
        self.fresh("centripetal force", self.wheel, self.weight, self.inward, color=GOLD)
        centre = self.wheel[2].get_center()
        path = DashedLine(centre + UP * 1.5, centre + UP * 1.5 + RIGHT * 3.6, color=MUTED)
        self.play(Create(path), run_time=1.2)
        self.show(words("without it: a straight line", 24, MUTED).next_to(path, UP, buff=0.15))

    def reaction(self):
        self.fresh("and the mass pulls back", self.wheel, self.weight, self.inward, color=RED)
        centre = self.wheel[2].get_center()
        self.pull = Arrow(centre + UP * 1.5, centre + UP * 2.6, color=RED, buff=0)
        self.show(self.pull)
        self.show(words("felt by bearings and casing", 26, RED).move_to(centre + RIGHT * 3.9 + UP * 2.0))

    def rotate(self):
        self.fresh("the pull goes around", self.wheel, self.weight, self.pull, self.inward, color=RED)
        centre = self.wheel[2].get_center()
        spin = VGroup(self.wheel, self.weight, self.pull, self.inward)
        self.play(Rotate(spin, 3 * TAU, about_point=centre), run_time=3.6, rate_func=linear)

    def once(self):
        self.fresh("one push per turn")
        wave = self.trace(0.5, ORANGE, 0.8, noise=0.0)
        self.play(Create(wave), run_time=1.6)
        self.show(centred("1,390 rpm ÷ 60 = 23.2 pushes a second\n(from the service manual speed)", 30, INK)
                  .move_to(DOWN * 1.5))

    def formula(self):
        self.fresh("how big is the force?")
        self.show(words("F = m × r × ω²", 54, GOLD).move_to(UP * 1.0))
        self.show(centred("m: added mass     r: distance from the shaft     ω: spin speed", 26, INK)
                  .move_to(DOWN * 0.4))
        self.show(note("twice the speed gives four times the force", -1.7, 28))

    def force_example(self):
        self.fresh("worked example")
        rows = VGroup(words("m = 2.2 g = 0.0022 kg", 34), words("r = 47.6 mm = 0.0476 m", 34),
                      words("ω = 2π × 1,390 ÷ 60 = 145.6 rad/s", 34))
        rows.arrange(DOWN, buff=0.4, aligned_edge=LEFT).move_to(UP * 0.7)
        self.example_rows = rows
        self.show(*rows, run_time=3.0, lag=0.7)

    def force_result(self):
        self.show(words("F = 0.0022 × 0.0476 × 145.6²  ≈  2.22 N", 38, GOLD).move_to(DOWN * 1.6))

    def equivalent(self):
        self.fresh("equivalent weight", color=GOLD)
        hook = Line([0, 2.3, 0], [0, 0.9, 0], color=MUTED)
        block = Square(1.3, color=ORANGE, fill_opacity=0.5).move_to([0, 0.25, 0])
        self.show(hook, block, words("? g", 34).move_to(block))
        self.show(note("a hanging weight that pulls just as hard", -1.3, 28))
        self.block = block

    def equivalent_result(self):
        self.fresh("equivalent weight", color=GOLD)
        self.show(words("2.22 N ÷ 9.81 m/s² = 0.226 kg", 40).move_to(UP * 1.1))
        self.show(words("≈ 226 g", 60, GOLD).move_to(DOWN * 0.3))
        self.show(note("from a piece that weighs 2.2 g", -1.6, 28))

    def equivalent_hold(self):
        self.show(words("about 100 times its own weight", 34, RED).move_to(DOWN * 2.3))

    def same(self):
        self.fresh("what counts: mass × radius", color=GOLD)
        self.show(words("U = m × r", 54, GOLD).move_to(UP * 0.8))
        self.show(note("the same U means the same imbalance", -0.8, 30))

    def same_example(self):
        self.fresh("same imbalance, two places", color=GOLD)
        for centre_x, radius, mass, label in ((-3.3, 1.35, 0.17, "2.2 g × 47.6 mm"), (3.3, 0.7, 0.25, "4.2 g × 25 mm")):
            c = np.array([centre_x, 0.1, 0])
            self.show(Circle(1.35, color=MUTED).move_to(c), Dot(c, radius=0.08),
                      Line(c, c + UP * radius, color=INK), Dot(c + UP * radius, radius=mass, color=ORANGE),
                      words(label, 28).move_to(c + DOWN * 1.8), run_time=0.9)
        self.show(words("≈ 105 g·mm each", 30, GOLD).move_to(UP * 0.1))

    # ---- 4. ISO guidelines
    def iso(self):
        self.fresh("4. ISO guidelines", color=GREEN)
        rows = VGroup(card("ISO 21940-11\nbalancing of rotors", GREEN, 4.2, 1.4, 24),
                      card("ISO 14694\nfans", GREEN, 4.2, 1.4, 24)).arrange(RIGHT, buff=0.6).move_to(UP * 0.9)
        used = card("ANSI/AMCA 204-20\nfan standard that follows both", GOLD, 6.0, 1.4, 24).move_to(DOWN * 1.2)
        self.show(*rows, run_time=1.4, lag=0.4)
        self.show(used)

    def grades(self):
        self.fresh("balance grade G: smaller is stricter", color=GREEN)
        rows = VGroup()
        for name, what, color in (("G 2.5", "stricter fans", INK), ("G 6.3", "larger building fans", INK),
                                  ("G 16", "small residential fans", GOLD)):
            rows.add(VGroup(card(name, color, 2.2, 0.9, 30), words(what, 28, color)).arrange(RIGHT, buff=0.6))
        rows.arrange(DOWN, buff=0.3, aligned_edge=LEFT).move_to(DOWN * 0.1)
        self.show(*rows, run_time=1.8, lag=0.4)

    def g16(self):
        self.fresh("our case: G 16", color=GREEN)
        self.show(card("standard's example:\nwindow air conditioner", INK, 4.6, 1.5, 26).move_to(LEFT * 3.2))
        self.show(Arrow(LEFT * 0.7, RIGHT * 0.7, color=MUTED, buff=0),
                  card("our split-type blower\n(our assumption)", ORANGE, 4.6, 1.5, 26).move_to(RIGHT * 3.2))

    def allowed(self):
        self.fresh("how much imbalance is allowed?", color=GREEN)
        self.show(words("allowed = 9,549 × G × M ÷ N", 42, GOLD).move_to(UP * 1.0))
        self.show(centred("G: balance grade     M: fan mass in kg     N: speed in rpm", 26, INK).move_to(DOWN * 0.3))
        self.show(note("result in gram-millimetres: a mass times its distance from the shaft", -1.6, 24))

    def example(self):
        self.fresh("our numbers", color=GREEN)
        self.show(centred("G = 16     M = 0.5 kg (assumed)     N = 1,390 rpm", 30, INK).move_to(UP * 1.4))
        self.show(words("9,549 × 16 × 0.5 ÷ 1,390 = 55 g·mm", 40, GOLD).move_to(DOWN * 0.1))
        self.show(note("for the whole fan", -1.4, 28))

    def ends(self):
        self.fresh("a long fan has two ends", color=GREEN)
        body = Rectangle(width=8, height=1.2, color=INK).move_to(UP * 0.5)
        slats = VGroup(*[Line([x, -0.1, 0], [x + 0.2, 1.1, 0], color=MUTED) for x in np.linspace(-3.8, 3.6, 26)])
        shaft = Line([-5, 0.5, 0], [5, 0.5, 0], color=MUTED, stroke_width=2)
        self.show(shaft, body, slats)
        self.show(*[words("27.5 g·mm", 30, GOLD).move_to([x, -0.8, 0]) for x in (-3.4, 3.4)])
        self.show(note("at 47.6 mm from the shaft, that is only 0.58 g", -2.0, 28))

    def weight(self):
        self.fresh("our test weight: 2.2 g at one end", color=RED)
        for name, value, color, y in (("allowed", 0.58, GREEN, 0.8), ("test weight", 2.2, RED, -0.5)):
            bar = Rectangle(width=2.6 * value, height=0.7, color=color, fill_opacity=0.6)
            bar.move_to([-2.6 + 1.3 * value, y, 0])
            self.show(words(name, 28, color).move_to([-4.6, y, 0]), bar,
                      words(f"{value} g", 28, color).next_to(bar, RIGHT, buff=0.25))
        self.show(note("G 61, about 3.8 times the limit, and a force of about 2.2 N", -1.8, 28))

    # ---- 5. this thesis
    def thesis_node(self):
        self.fresh("5. what this thesis uses", color=GOLD)
        unit = aircon()[:3].scale(1.1).shift(UP * 0.8 + LEFT * 1.0)
        node = card("vibration\nnode", GREEN, 2.0, 1.2, 24).next_to(unit, RIGHT, buff=0.15)
        self.show(unit, node)
        self.show(centred("MPU6500 and ESP32-C3, 100 Hz, ±4 g\nRMS, kurtosis and peak frequency per 10 s", 28, INK)
                  .move_to(DOWN * 1.7))

    def thesis_fault(self):
        self.fresh("three injected faults", color=GOLD)
        faults = VGroup(card("blocked\nreturn air", INK, 3.4, 1.6, 28), card("reduced\nfan speed", INK, 3.4, 1.6, 28),
                        card("blower\nimbalance", RED, 3.4, 1.6, 28)).arrange(RIGHT, buff=0.5)
        self.show(*faults, run_time=1.6, lag=0.4)

    def thesis_attach(self):
        self.fresh("adding the weight safely", color=GOLD)
        steps = ("breaker off", "technician opens\nthe unit", "weight fixed near\none end, securely")
        row = VGroup(*[card(t, INK, 3.6, 1.6, 26) for t in steps]).arrange(RIGHT, buff=0.45).move_to(UP * 0.4)
        self.show(*row, run_time=1.8, lag=0.4)
        self.show(note("tape alone did not hold it in the first test", -1.7, 28))

    def thesis_phases(self):
        self.fresh("before, during and after", color=GOLD)
        row = VGroup(card("pre\nno weight", BLUE, 3.2, 1.5, 28), card("post\nwith weight", RED, 3.2, 1.5, 28),
                     card("recovery\nweight removed", GREEN, 3.2, 1.5, 28)).arrange(RIGHT, buff=0.6).move_to(UP * 0.4)
        self.show(*row, run_time=1.6, lag=0.5)
        self.show(note("20 one-minute trials each, on three residential units", -1.7, 28))

    def thesis_tests(self):
        self.fresh("what gets tested", color=GOLD)
        self.show(card("does the vibration score\nrise after the weight?", INK, 5.4, 1.8, 28).move_to(LEFT * 3.1),
                  card("does adding vibration\nimprove the score?", INK, 5.4, 1.8, 28).move_to(RIGHT * 3.1))
        self.show(words("H1a", 34, BLUE).move_to([-3.1, -1.5, 0]), words("H1b", 34, ORANGE).move_to([3.1, -1.5, 0]))

    def measured(self):
        self.fresh("a first test on one unit", color=GOLD)
        self.remove(self.mobjects[0])  # the "not real data" label: these two spectra are measured
        self.tag = words("Measured: one first test, one unit", 20, GOLD).to_corner(UR, buff=0.3)
        self.add(self.tag)
        (f, quiet, _), (_, shaken, _) = [measured_spectrum(r) for r in RUNS]
        # the two lines are one run each; the RMS figures average every saved run of that label
        folder = REPO / "calibration/vibration_checks"
        self.quiet, self.shaken = (np.mean([measured_spectrum(p.stem)[2] for p in folder.glob(f"{label}_20261229_*.csv")])
                                   for label in ("normal", "imbalance-2g"))
        frame = axes(-5, -1.6, 10, 3.5, "frequency (Hz)", "amplitude (m/s²)", (0, 10, 20, 30, 40, 50), 50)
        top = 1.1 * shaken.max()
        normal = plot(f[1:], quiet[1:], -5, -1.6, 10, 3.5, 50, top, BLUE)
        added = plot(f[1:], shaken[1:], -5, -1.6, 10, 3.5, 50, top, RED)
        self.show(frame)
        self.play(Create(normal), run_time=1.0)
        self.show(words("normal", 26, BLUE).move_to([-3.5, 1.5, 0]))
        self.play(Create(added), run_time=1.4)
        self.show(words("with 2.2 g", 26, RED).move_to([-3.5, 0.9, 0]))

    def result(self):
        self.show(centred(f"RMS {self.quiet:.1f} → {self.shaken:.1f} m/s²\nabout {self.shaken / self.quiet:.0f} times",
                          32, INK).move_to([3.4, 1.3, 0]))

    def closing(self):
        self.remove(self.tag)
        self.fresh("in short")
        rows = VGroup(words("heavy spot → one push per turn", 32, RED),
                      words("FFT → a peak at the fan's speed", 32, ORANGE),
                      words("ISO grade → how big the test weight should be", 32, GREEN),
                      words("RMS, kurtosis, peak → what the models see", 32, BLUE))
        rows.arrange(DOWN, buff=0.45, aligned_edge=LEFT)
        self.show(*rows, run_time=2.0, lag=0.3)


class VibrationFeatures(Scenes):
    clip = "vibration_features"
    scenes = ("b_open b_three b_gravity b_rms b_rms_example b_rms_axes b_kurt b_kurt_values b_fft "
              "b_fft_match b_fft_miss b_fft_all b_fft_limits b_fft_alias b_peak b_peak_rpm b_table "
              "b_close ")

    def wave(self, f, y, color, amp=0.6, left=-5.5, width=11, seconds=1.0):
        t = np.linspace(0, seconds, 600)
        return VMobject(color=color, stroke_width=3).set_points_as_corners(
            [[left + width * a / seconds, y + amp * np.sin(2 * np.pi * f * a), 0] for a in t])

    def noisy(self, y, color, amp, seed=1):
        v = np.random.default_rng(seed).normal(0, 1, 400)
        return VMobject(color=color, stroke_width=2).set_points_as_corners(
            [[x, y + amp * a, 0] for x, a in zip(np.linspace(-5.5, 5.5, 400), v)])

    def b_open(self):
        self.fresh("vibration features", color=BLUE)
        for y, c, s in ((1.4, BLUE, 1), (0.0, ORANGE, 2), (-1.4, GREEN, 3)):
            self.play(Create(self.noisy(y, c, 0.22, s)), run_time=0.7)
        self.show(note("10 s = 1,000 readings on each of 3 axes", -2.4, 28))

    def b_three(self):
        self.fresh("three numbers", color=BLUE)
        self.show(*cards(("RMS\nhow strong", "kurtosis\nhow spiky", "peak Hz\nwhat rhythm"), GREEN, 3.4, 1.7, 30, 0.2, 0.5),
                  run_time=2.0, lag=0.6)

    def b_gravity(self):
        self.fresh("step one: remove the average", color=BLUE)
        base = DashedLine([-5.5, -0.8, 0], [5.5, -0.8, 0], color=MUTED)
        wave = self.wave(5, 1.0, ORANGE, 0.5)
        self.show(base)
        self.play(Create(wave), run_time=1.2)
        self.play(wave.animate.shift(DOWN * 1.8), run_time=1.4)
        self.show(note("gravity and offset gone, only the shaking is left", -2.2, 28))

    def b_rms(self):
        self.fresh("RMS: root mean square", color=GREEN)
        self.show(*cards(("1. square", "2. average", "3. square root"), INK, 3.2, 1.2, 30, 0.8, 0.5),
                  run_time=2.0, lag=0.6)
        self.show(words("squaring makes every swing count, up or down", 26, MUTED).move_to(DOWN * 1.0))

    def b_rms_example(self):
        self.fresh("a small example", color=GREEN)
        rows = VGroup(words("readings:      1,  −1,  2,  −2", 34), words("squared:        1,   1,  4,   4", 34),
                      words("average:        10 ÷ 4 = 2.5", 34), words("square root:  1.58", 40, GOLD))
        rows.arrange(DOWN, buff=0.4, aligned_edge=LEFT).move_to(UP * 0.1)
        self.show(*rows, run_time=3.0, lag=0.7)

    def b_rms_axes(self):
        self.fresh("all three axes together", color=GREEN)
        self.show(words("RMS = √(σx² + σy² + σz²)", 46, GOLD).move_to(UP * 0.8))
        self.show(note("σ² is the average squared swing of one axis", -0.5, 26))
        self.show(words("bigger number = stronger shaking", 32).move_to(DOWN * 1.7))

    def spiky(self, y, color):
        v = 0.07 * np.random.default_rng(4).normal(0, 1, 600)
        v[70::130] = 0.75
        return VMobject(color=color, stroke_width=3).set_points_as_corners(
            [[x, y + a, 0] for x, a in zip(np.linspace(-5.5, 1.8, 600), v)])

    def b_kurt(self):
        self.fresh("kurtosis: how spiky?", color=ORANGE)
        self.show(words("K = average of x⁴ ÷ σ⁴ − 3", 44, GOLD).move_to(UP * 0.6))
        self.show(note("rare big jumps count heavily; taken on the axis that shakes most", -0.8, 28))

    def b_kurt_values(self):
        self.fresh("what the values look like", color=ORANGE)
        rows = ((1.6, self.wave(6, 1.6, BLUE, 0.45, -5.5, 7.3), "smooth wave: −1.5", BLUE),
                (0.1, VMobject(color=GREEN, stroke_width=2).set_points_as_corners(
                    [[x, 0.1 + 0.2 * a, 0] for x, a in zip(np.linspace(-5.5, 1.8, 500),
                                                          np.random.default_rng(2).normal(0, 1, 500))]),
                 "random noise: 0", GREEN),
                (-1.7, self.spiky(-1.7, ORANGE), "sharp knocks: high", ORANGE))
        for y, line, text, color in rows:
            self.play(Create(line), run_time=1.0)
            self.show(words(text, 28, color).move_to([4.2, y, 0]), run_time=0.5)

    def pair(self, test_f, verdict, color):
        record = self.wave(3, 1.2, INK, 0.6)
        test = self.wave(test_f, -0.6, color, 0.6)
        self.play(Create(record), run_time=1.0)
        self.play(Create(test), run_time=1.0)
        self.show(words(verdict, 32, color).move_to(DOWN * 2.1))

    def b_fft(self):
        self.fresh("the Fourier transform", color=BLUE)
        record = self.wave(3, 1.2, INK, 0.6)
        test = self.wave(5, -0.6, BLUE, 0.6)
        self.play(Create(record), run_time=1.2)
        self.show(words("our recording", 24).move_to(UP * 2.2), run_time=0.5)
        self.play(Create(test), run_time=1.2)
        self.show(words("a pure test wave", 24, BLUE).move_to(DOWN * 1.7), run_time=0.5)

    def b_fft_match(self):
        self.fresh("test wave: 3 Hz", color=GREEN)
        self.pair(3, "they move together: high score", GREEN)

    def b_fft_miss(self):
        self.fresh("test wave: 7 Hz", color=RED)
        self.pair(7, "they cancel out: score near zero", RED)

    def bars(self, items, x_max=50):
        out = VGroup()
        for f, h, color in items:
            x = -5 + 10 * f / x_max
            out.add(Line([x, -1.4, 0], [x, -1.4 + h, 0], color=color, stroke_width=12))
        return out

    def b_fft_all(self):
        self.fresh("every frequency gives a spectrum", color=BLUE)
        frame = axes(-5, -1.4, 10, 3.4, "frequency (Hz)", "score", (0, 10, 20, 30, 40, 50), 50)
        self.show(frame)
        heights = np.abs(np.random.default_rng(5).normal(0, 0.12, 49))
        heights[23], heights[39] = 2.8, 0.8
        bars = self.bars([(i + 1, h, GOLD if i == 23 else BLUE) for i, h in enumerate(heights)])
        self.play(LaggedStart(*[GrowFromEdge(b, DOWN) for b in bars], lag_ratio=0.04), run_time=3.0)

    def b_fft_limits(self):
        self.fresh("the limit: half the sampling rate", color=BLUE)
        self.show(words("100 readings a second  →  up to 50 Hz", 40, GOLD).move_to(UP * 0.8))
        self.show(centred("1,000 readings in 10 s  →  steps of 0.1 Hz", 30, INK).move_to(DOWN * 0.6))

    def b_fft_alias(self):
        self.fresh("too fast looks slow", color=RED)
        fast = self.wave(17, 0.2, MUTED, 0.9)
        t = np.linspace(0, 1, 21)
        dots = VGroup(*[Dot([-5.5 + 11 * a, 0.2 + 0.9 * np.sin(2 * np.pi * 17 * a), 0], color=ORANGE) for a in t])
        slow = self.wave(-3, 0.2, ORANGE, 0.9)
        self.play(Create(fast), run_time=1.2)
        self.show(dots, run_time=0.8)
        self.play(Create(slow), run_time=1.2)
        self.show(note("too few readings, so the dots draw a slower wave; a 41 Hz filter comes first", -2.0, 24))

    def b_peak(self):
        self.fresh("peak frequency", color=GOLD)
        frame = axes(-5, -1.4, 10, 3.4, "frequency (Hz)", "score", (0, 10, 20, 30, 40, 50), 50)
        bars = self.bars(((8, 0.7, BLUE), (24.3, 2.9, GOLD), (40, 0.9, BLUE)))
        self.show(frame, bars)
        self.play(Indicate(bars[1], color=GOLD), run_time=1.2)
        self.show(words("the tallest bar (0 Hz left out)", 28, GOLD).move_to([2.6, 1.6, 0]))

    def b_peak_rpm(self):
        self.fresh("from hertz to turns per minute", color=GOLD)
        self.show(words("24.3 Hz × 60 ≈ 1,460 rpm", 48, GOLD).move_to(UP * 0.5))
        self.show(note("measured on one unit, at the fan's running speed", -1.0, 28))

    def b_table(self):
        self.fresh("our first test", color=GOLD)
        self.remove(self.mobjects[0])
        self.tag = words("Measured: one first test, one unit", 20, GOLD).to_corner(UR, buff=0.3)
        self.add(self.tag)
        table = (("", "normal", "with 2.2 g"), ("RMS (m/s²)", "0.21", "1.31"), ("kurtosis", "−0.45", "about −1.45"),
                 ("peak (Hz)", "23.5 to 24.3", "24.2 to 24.3"))
        for r, row in enumerate(table):
            for x, text, color in zip((-3.8, 0.4, 4.0), row, (INK, BLUE, RED)):
                if text:
                    self.show(words(text, 32, color).move_to([x, 1.5 - 1.0 * r, 0]), run_time=0.25)

    def b_close(self):
        self.remove(self.tag)
        self.fresh("in short")
        rows = VGroup(words("RMS: how strong", 36, GREEN), words("kurtosis: how spiky", 36, ORANGE),
                      words("peak Hz: what rhythm", 36, GOLD))
        self.show(*rows.arrange(DOWN, buff=0.5, aligned_edge=LEFT), run_time=1.8, lag=0.4)
