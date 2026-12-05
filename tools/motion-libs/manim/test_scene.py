"""Manim smoke test for the studio: bars grow, a number counts up, an equation writes itself.

Render (from the studio folder):
  source tools/env.sh
  tools/venv/bin/python -m manim -qm --media_dir tools/motion-libs/out/manim tools/motion-libs/manim/test_scene.py StudioTest

No LaTeX on this Mac: MathTex, Tex, DecimalNumber and Integer all call `latex` and crash.
Use Text (Pango) for words, equations and counters (a Text rebuilt from a ValueTracker).
"""
from manim import (
    DOWN, LEFT, UP, Create, FadeIn, Rectangle, Scene, Text, ValueTracker, VGroup, Write,
    always_redraw, linear,
)

INK = "#2b2118"
PAPER = "#f4ecd8"
ACCENT = "#b5542c"


class StudioTest(Scene):
    def construct(self):
        self.camera.background_color = PAPER
        title = Text("Manim studio test", font_size=40, color=INK).to_edge(UP)
        self.play(Write(title), run_time=1.2)

        values = [0.4, 0.7, 1.0]
        bars = VGroup(*[
            Rectangle(width=1.2, height=0.01, color=INK, fill_color=ACCENT, fill_opacity=0.9)
            for _ in values
        ]).arrange(buff=0.8).shift(DOWN * 1.5)
        for b in bars:
            b.align_to(bars, DOWN)
        self.play(*[Create(b) for b in bars], run_time=0.5)
        self.play(*[
            b.animate.stretch_to_fit_height(4 * v).align_to(bars, DOWN) for b, v in zip(bars, values)
        ], run_time=1.5)

        tracker = ValueTracker(0)
        number = always_redraw(lambda: Text(
            f"{round(tracker.get_value())}%", font_size=72, color=INK,
        ).next_to(bars, LEFT, buff=1))
        self.add(number)
        self.play(tracker.animate.set_value(100), run_time=1.5, rate_func=linear)

        eq = Text("a² + b² = c²", font_size=30, color=INK).next_to(bars, DOWN, buff=0.5)
        self.play(FadeIn(eq, shift=UP * 0.2), run_time=0.8)
        self.wait(0.5)
