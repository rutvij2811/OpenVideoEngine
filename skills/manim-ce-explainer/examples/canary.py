"""Sprint 7 canary benchmark: Manim Community Edition (9:16 vertical, 1080x1920 @ 30fps, 10.0s)."""

from __future__ import annotations

import math
import random

import numpy as np
from manim import (
    BLUE_C,
    DOWN,
    LEFT,
    ORIGIN,
    PI,
    RIGHT,
    UP,
    Circle,
    Create,
    DashedLine,
    Dot,
    Ellipse,
    FadeIn,
    FadeOut,
    GrowFromCenter,
    Line,
    Rectangle,
    RoundedRectangle,
    Scene,
    Text,
    ValueTracker,
    VGroup,
    always_redraw,
    config,
    rate_functions,
)

# Exact 9:16 vertical Reels/Shorts coordinate system: 1 unit = 120 px
config.pixel_width = 1080
config.pixel_height = 1920
config.frame_width = 9.0
config.frame_height = 16.0
config.frame_rate = 30
config.background_color = "#0b1120"

CYAN = "#38bdf8"
VIOLET = "#a78bfa"
GREEN = "#34d399"
SLATE_BG = "#0f172a"
SLATE_BORDER = "#334155"
MUTED = "#94a3b8"
DIM = "#64748b"
WHITE_SOFT = "#f8fafc"

FONT_SANS = "Inter"
FONT_MONO = "Cascadia Mono"


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out_back(t: float, s: float = 1.55) -> float:
    k = clamp01(t) - 1.0
    return 1.0 + (s + 1.0) * k * k * k + s * k * k


class CanaryScene(Scene):
    def construct(self) -> None:
        # Global deterministic clock tracker (0..10s)
        clock = ValueTracker(0.0)

        # ---------- Ambient Grid & Soft Orbs ----------
        orb1 = Circle(radius=2.6, fill_color=CYAN, fill_opacity=0.11, stroke_width=0).move_to(
            np.array([-3.0, 3.8, 0])
        )
        orb2 = Circle(radius=2.8, fill_color=VIOLET, fill_opacity=0.12, stroke_width=0).move_to(
            np.array([3.2, -3.5, 0])
        )
        grid = VGroup()
        for gx in np.arange(-4.5, 4.51, 0.75):
            grid.add(
                Line(
                    np.array([gx, -8.0, 0]),
                    np.array([gx, 8.0, 0]),
                    stroke_color=MUTED,
                    stroke_opacity=0.06,
                    stroke_width=1.0,
                )
            )
        for gy in np.arange(-8.0, 8.01, 0.75):
            grid.add(
                Line(
                    np.array([-4.5, gy, 0]),
                    np.array([4.5, gy, 0]),
                    stroke_color=MUTED,
                    stroke_opacity=0.06,
                    stroke_width=1.0,
                )
            )

        # Deterministic floating particles
        rng = random.Random(20261219)
        particles_meta = [
            (
                rng.uniform(-4.3, 4.3),
                rng.uniform(-7.8, 7.8),
                rng.uniform(0.03, 0.065),
                rng.uniform(0.18, 0.42),
                rng.uniform(0, 2 * PI),
                [CYAN, VIOLET, GREEN][i % 3],
            )
            for i in range(20)
        ]
        particles = VGroup()
        for px, py, pr, speed, phase, col in particles_meta:
            dot = Dot(radius=pr, color=col, fill_opacity=0.22).move_to(np.array([px, py, 0]))

            def make_updater(x0=px, y0=py, sp=speed, ph=phase):
                def _upd(mob):
                    t = clock.get_value()
                    yy = ((y0 + t * sp + 8.0) % 16.0) - 8.0
                    xx = x0 + math.sin(t * 0.9 + ph) * 0.2
                    mob.move_to(np.array([xx, yy, 0]))
                    mob.set_fill(opacity=0.14 + 0.14 * math.sin(t * 2.2 + ph))

                return _upd

            dot.add_updater(make_updater())
            particles.add(dot)

        self.add(orb1, orb2, grid, particles)

        # ---------- Persistent Masthead & Footer ----------
        live_dot = Dot(radius=0.06, color=GREEN).move_to(np.array([-3.65, 6.85, 0]))
        mast_left = Text("CANARY v1 · 9:16", font=FONT_MONO, font_size=22, color=MUTED).next_to(
            live_dot, RIGHT, buff=0.16
        )
        pill_bg = RoundedRectangle(
            corner_radius=0.2,
            width=2.55,
            height=0.42,
            fill_color=SLATE_BG,
            fill_opacity=0.88,
            stroke_color=CYAN,
            stroke_opacity=0.5,
            stroke_width=2,
        ).move_to(np.array([2.48, 6.85, 0]))

        def make_beat_text():
            t = clock.get_value()
            b = 1 if t < 2.0 else 2 if t < 4.5 else 3 if t < 7.5 else 4
            txt = Text(f"BEAT {b}/4 · {t:.2f}s", font=FONT_MONO, font_size=19, color=CYAN)
            txt.move_to(pill_bg.get_center())
            return txt

        beat_lbl = always_redraw(make_beat_text)

        prog_track = RoundedRectangle(
            corner_radius=0.04,
            width=7.5,
            height=0.075,
            fill_color=MUTED,
            fill_opacity=0.20,
            stroke_width=0,
        ).move_to(np.array([0, -6.18, 0]))

        def make_prog_fill():
            frac = clamp01(clock.get_value() / 10.0)
            w = max(0.08, 7.5 * frac)
            bar = RoundedRectangle(
                corner_radius=0.04,
                width=w,
                height=0.075,
                fill_color=CYAN,
                fill_opacity=1.0,
                stroke_width=0,
            )
            bar.align_to(prog_track, LEFT).set_y(prog_track.get_y())
            return bar

        prog_fill = always_redraw(make_prog_fill)
        foot_left = Text("manim-ce", font=FONT_MONO, font_size=20, color=DIM).move_to(
            np.array([-3.75, -6.50, 0]), aligned_edge=LEFT
        )

        def make_frame_text():
            f = min(300, int(clock.get_value() * 30) + 1)
            txt = Text(f"FRAME {f:03d} / 300", font=FONT_MONO, font_size=20, color=DIM)
            txt.move_to(np.array([3.75, -6.50, 0]), aligned_edge=RIGHT)
            return txt

        frame_lbl = always_redraw(make_frame_text)

        self.add(live_dot, mast_left, pill_bg, beat_lbl, prog_track, prog_fill, foot_left, frame_lbl)

        # Notice we advance `clock` in parallel with each beat's native Manim animations!
        # ================= BEAT 1: TITLE HOOK (0.0 -> 2.0s) =================
        b1_eye = Text("SPRINT 07 · PYTHON MATH VECTOR", font=FONT_MONO, font_size=24, color=CYAN).move_to(
            UP * 1.95
        )
        b1_w1 = Text("VIDEO", font=FONT_SANS, weight="BOLD", font_size=112, color=WHITE_SOFT).move_to(
            UP * 0.85
        )
        b1_w2 = Text("ENGINE", font=FONT_SANS, weight="BOLD", font_size=112, color=CYAN).move_to(
            DOWN * 0.30
        )
        ul_track = RoundedRectangle(
            corner_radius=0.05, width=4.8, height=0.10, fill_color=MUTED, fill_opacity=0.22, stroke_width=0
        ).move_to(DOWN * 1.15)
        ul_line = Line(
            ul_track.get_left(), ul_track.get_right(), stroke_color=[CYAN, VIOLET, GREEN], stroke_width=10
        )
        b1_badge_box = RoundedRectangle(
            corner_radius=0.16,
            width=5.4,
            height=0.66,
            fill_color=SLATE_BG,
            fill_opacity=0.90,
            stroke_color=VIOLET,
            stroke_opacity=0.55,
            stroke_width=2.5,
        ).move_to(DOWN * 1.95)
        b1_badge_txt = Text("manim-ce · Python 3.12 (uv)", font=FONT_MONO, font_size=24, color="#e2e8f0").move_to(
            b1_badge_box.get_center()
        )
        b1_badge = VGroup(b1_badge_box, b1_badge_txt)

        self.play(
            clock.animate.set_value(0.65),
            FadeIn(b1_w1, shift=UP * 0.55, scale=0.85, rate_func=ease_out_back),
            FadeIn(b1_eye, shift=UP * 0.25, rate_func=rate_functions.ease_out_cubic),
            run_time=0.65,
            rate_func=rate_functions.linear,
        )
        self.play(
            clock.animate.set_value(1.25),
            FadeIn(b1_w2, shift=UP * 0.55, scale=0.85, rate_func=ease_out_back),
            Create(ul_line, rate_func=rate_functions.ease_out_cubic),
            FadeIn(b1_badge, shift=UP * 0.20, rate_func=rate_functions.ease_out_cubic),
            run_time=0.60,
            rate_func=rate_functions.linear,
        )
        self.play(clock.animate.set_value(1.72), run_time=0.47, rate_func=rate_functions.linear)
        b1_all = VGroup(b1_eye, b1_w1, b1_w2, ul_track, ul_line, b1_badge)
        self.add(ul_track)
        self.bring_to_front(ul_line)
        self.play(
            clock.animate.set_value(2.00),
            FadeOut(b1_all, rate_func=rate_functions.ease_in_out_cubic),
            run_time=0.28,
            rate_func=rate_functions.linear,
        )

        # ================= BEAT 2: CHARACTER / RIG (2.0 -> 4.5s) =================
        b2_eye = Text("MANIM VGROUP PIVOT RIG", font=FONT_MONO, font_size=24, color=VIOLET).move_to(UP * 3.45)
        b2_title = Text("Pivot-Driven Wave", font=FONT_SANS, weight="BOLD", font_size=54, color=WHITE_SOFT).move_to(
            UP * 2.75
        )
        b2_cap_box = RoundedRectangle(
            corner_radius=0.18,
            width=6.9,
            height=0.66,
            fill_color=SLATE_BG,
            fill_opacity=0.92,
            stroke_color=GREEN,
            stroke_opacity=0.55,
            stroke_width=2.5,
        ).move_to(DOWN * 2.95)
        b2_cap_txt = Text("Shoulder → Elbow → Hand · Breath & Blink", font=FONT_SANS, font_size=25, color=WHITE_SOFT).move_to(
            b2_cap_box.get_center()
        )
        b2_cap = VGroup(b2_cap_box, b2_cap_txt)

        def build_robot():
            t = clock.get_value()
            lt = max(0.0, t - 2.0)
            enter_x = -2.2 * (1.0 - ease_out_back(clamp01(lt / 0.55), 1.25))
            breath = math.sin(lt * 3.4) * 0.045
            origin = np.array([enter_x, -0.15 + breath, 0])

            shadow = Ellipse(width=2.0 + breath * 2.0, height=0.30, fill_color="#000000", fill_opacity=0.45, stroke_width=0).move_to(
                np.array([enter_x, -2.25, 0])
            )
            leg_l = RoundedRectangle(corner_radius=0.16, width=0.34, height=1.08, fill_color="#1e293b", fill_opacity=1, stroke_color=CYAN, stroke_width=3.5).move_to(origin + np.array([-0.26, -1.52, 0]))
            leg_r = leg_l.copy().move_to(origin + np.array([0.26, -1.52, 0]))
            shoe_l = RoundedRectangle(corner_radius=0.12, width=0.52, height=0.24, fill_color=CYAN, fill_opacity=1, stroke_width=0).move_to(origin + np.array([-0.32, -2.02, 0]))
            shoe_r = shoe_l.copy().move_to(origin + np.array([0.32, -2.02, 0]))

            arm_l = RoundedRectangle(corner_radius=0.16, width=0.32, height=1.06, fill_color="#334155", fill_opacity=1, stroke_color="#64748b", stroke_width=2.8).move_to(origin + np.array([-0.82, -0.22, 0]))
            arm_l.rotate(0.18 + 0.06 * math.sin(lt * 3.4), about_point=origin + np.array([-0.74, 0.24, 0]))
            hand_l = Circle(radius=0.17, fill_color=WHITE_SOFT, fill_opacity=1, stroke_width=0).move_to(arm_l.get_bottom())

            torso = RoundedRectangle(corner_radius=0.38, width=1.34, height=1.50, fill_color=SLATE_BG, fill_opacity=1, stroke_color=VIOLET, stroke_width=4.5).move_to(origin + np.array([0, -0.35, 0]))
            chest = RoundedRectangle(corner_radius=0.12, width=0.70, height=0.38, fill_color=CYAN, fill_opacity=0.18, stroke_color=CYAN, stroke_width=2.8).move_to(origin + np.array([0, -0.18, 0]))
            core = Dot(radius=0.085, color=GREEN).move_to(origin + np.array([0, -0.18, 0]))

            # Right waving arm hierarchy: shoulder -> forearm -> hand (negative angle swings RIGHT in Y-up!)
            sh_pt = origin + np.array([0.66, 0.20, 0])
            wave_a = -(0.88 + 0.36 * math.sin(lt * 8.5))
            upper_r = RoundedRectangle(corner_radius=0.15, width=0.31, height=1.02, fill_color="#334155", fill_opacity=1, stroke_color=CYAN, stroke_width=3.5).move_to(sh_pt + np.array([0, 0.44, 0]))
            upper_r.rotate(wave_a, about_point=sh_pt)
            joint = Dot(radius=0.12, color=CYAN).move_to(sh_pt)

            elbow_pt = sh_pt + np.array([-math.sin(wave_a) * 0.88, math.cos(wave_a) * 0.88, 0])
            fore_a = wave_a + (0.20 - 0.38 * math.sin(lt * 8.5 - 0.55))
            fore_r = RoundedRectangle(corner_radius=0.14, width=0.28, height=0.88, fill_color="#334155", fill_opacity=1, stroke_color=VIOLET, stroke_width=3.5).move_to(elbow_pt + np.array([0, 0.40, 0]))
            fore_r.rotate(fore_a, about_point=elbow_pt)
            hand_pt = elbow_pt + np.array([-math.sin(fore_a) * 0.86, math.cos(fore_a) * 0.86, 0])
            hand_r = Circle(radius=0.20, fill_color=WHITE_SOFT, fill_opacity=1, stroke_color=CYAN, stroke_width=2.8).move_to(hand_pt)

            # Head
            hc = origin + np.array([0, 1.16, 0])
            head_tilt = math.sin(lt * 2.2) * 0.06
            ant = Line(hc + UP * 0.58, hc + UP * 0.90, stroke_color=CYAN, stroke_width=5)
            ant_tip = Dot(radius=0.095, color=GREEN).move_to(hc + UP * 0.97)
            head_box = RoundedRectangle(corner_radius=0.38, width=1.34, height=1.18, fill_color=SLATE_BG, fill_opacity=1, stroke_color=CYAN, stroke_width=5).move_to(hc)
            visor = RoundedRectangle(corner_radius=0.18, width=0.96, height=0.48, fill_color="#020617", fill_opacity=1, stroke_color=SLATE_BORDER, stroke_width=2.5).move_to(hc + UP * 0.05)
            blink = 0.02 if ((0.70 < lt < 0.84) or (1.85 < lt < 1.98)) else 0.082
            eye_l = Ellipse(width=0.15, height=blink * 2, fill_color=CYAN, fill_opacity=1, stroke_width=0).move_to(hc + np.array([-0.22, 0.05, 0]))
            eye_r = eye_l.copy().move_to(hc + np.array([0.22, 0.05, 0]))
            smile = Line(hc + np.array([-0.16, -0.26, 0]), hc + np.array([0.16, -0.26, 0]), stroke_color=GREEN, stroke_width=4)
            head_grp = VGroup(ant, ant_tip, head_box, visor, eye_l, eye_r, smile).rotate(head_tilt, about_point=hc)

            grp = VGroup(shadow, leg_l, leg_r, shoe_l, shoe_r, arm_l, hand_l, torso, chest, core, upper_r, fore_r, hand_r, joint, head_grp)
            return grp

        robot = always_redraw(build_robot)
        self.add(robot)
        self.play(
            clock.animate.set_value(2.45),
            FadeIn(b2_eye, rate_func=rate_functions.ease_out_cubic),
            FadeIn(b2_title, shift=UP * 0.2, rate_func=rate_functions.ease_out_cubic),
            run_time=0.45,
            rate_func=rate_functions.linear,
        )
        self.play(
            clock.animate.set_value(2.85),
            FadeIn(b2_cap, shift=UP * 0.2, rate_func=rate_functions.ease_out_cubic),
            run_time=0.40,
            rate_func=rate_functions.linear,
        )
        self.play(clock.animate.set_value(4.20), run_time=1.35, rate_func=rate_functions.linear)
        self.play(
            clock.animate.set_value(4.50),
            FadeOut(VGroup(b2_eye, b2_title, b2_cap), rate_func=rate_functions.ease_in_out_cubic),
            run_time=0.30,
            rate_func=rate_functions.linear,
        )
        self.remove(robot)

        # ================= BEAT 3: DIAGRAM & DATA (4.5 -> 7.5s) =================
        b3_eye = Text("VECTOR PIPELINE & DATA", font=FONT_MONO, font_size=24, color=GREEN).move_to(UP * 3.30)
        b3_title = Text("Nodes → Edges → Flow", font=FONT_SANS, weight="BOLD", font_size=54, color=WHITE_SOFT).move_to(
            UP * 2.58
        )

        py = 0.92
        xs = [-2.85, 0.0, 2.85]
        node_specs = [
            ("INPUT", "Python DSL", CYAN),
            ("MANIM", "PyCairo", VIOLET),
            ("MP4", "H.264 30fps", GREEN),
        ]
        node_boxes = VGroup()
        node_titles = VGroup()
        node_subs = VGroup()
        for cx, (lbl, sub, col) in zip(xs, node_specs):
            box = RoundedRectangle(
                corner_radius=0.24, width=1.86, height=1.32, fill_color="#111827", fill_opacity=0.96, stroke_color=col, stroke_width=4.5
            ).move_to(np.array([cx, py, 0]))
            t_main = Text(lbl, font=FONT_SANS, weight="BOLD", font_size=28, color=WHITE_SOFT).move_to(np.array([cx, py + 0.14, 0]))
            t_sub = Text(sub, font=FONT_MONO, font_size=16, color=MUTED).move_to(np.array([cx, py - 0.24, 0]))
            node_boxes.add(box)
            node_titles.add(t_main)
            node_subs.add(t_sub)

        g1 = DashedLine(np.array([-1.92, py, 0]), np.array([-0.93, py, 0]), stroke_color=MUTED, stroke_opacity=0.35, stroke_width=4)
        g2 = DashedLine(np.array([0.93, py, 0]), np.array([1.92, py, 0]), stroke_color=MUTED, stroke_opacity=0.35, stroke_width=4)
        e1 = Line(np.array([-1.92, py, 0]), np.array([-0.93, py, 0]), stroke_color=CYAN, stroke_width=6.5)
        e2 = Line(np.array([0.93, py, 0]), np.array([1.92, py, 0]), stroke_color=VIOLET, stroke_width=6.5)

        def make_packet():
            t = clock.get_value()
            if t < 5.35 or t > 7.50:
                return Dot(radius=0.01, fill_opacity=0)
            cyc = ((t - 5.35) * 1.1) % 2.0
            if cyc < 1.0:
                x = -1.92 + 0.99 * rate_functions.ease_in_out_cubic(cyc)
            else:
                x = 0.93 + 0.99 * rate_functions.ease_in_out_cubic(cyc - 1.0)
            return Dot(radius=0.105, fill_color=WHITE_SOFT, fill_opacity=1).set_stroke(CYAN, width=3.5).move_to(np.array([x, py, 0]))

        packet = always_redraw(make_packet)

        # Metric panel + dynamic counter + 3 staggered growing bars
        mcard = RoundedRectangle(
            corner_radius=0.26, width=7.55, height=2.24, fill_color=SLATE_BG, fill_opacity=0.90, stroke_color=CYAN, stroke_opacity=0.4, stroke_width=2.5
        ).move_to(DOWN * 1.55)
        m_kick = Text("TARGET BENCHMARK", font=FONT_MONO, font_size=20, color=MUTED).move_to(
            np.array([-3.35, -0.92, 0]), aligned_edge=LEFT
        )
        m_unit = Text("frames · ops / sec", font=FONT_SANS, font_size=24, color="#cbd5e1").move_to(
            np.array([-3.35, -2.22, 0]), aligned_edge=LEFT
        )

        def make_counter():
            ck = clamp01((clock.get_value() - 4.85) / 1.8)
            val = round(1280 * rate_functions.ease_out_cubic(ck))
            txt = Text(f"{val:,}", font=FONT_SANS, weight="BOLD", font_size=76, color=CYAN)
            txt.move_to(np.array([-3.35, -1.56, 0]), aligned_edge=LEFT)
            return txt

        counter = always_redraw(make_counter)

        def make_bars():
            t = clock.get_value()
            specs = [
                (1.75, 0.94, 5.15, CYAN),
                (2.38, 1.26, 5.30, VIOLET),
                (3.01, 1.56, 5.45, GREEN),
            ]
            grp = VGroup()
            base_y = -2.35
            for bx, target_h, t0, col in specs:
                k = ease_out_back(clamp01((t - t0) / 0.65), 1.15)
                h = max(0.05, target_h * k)
                r = RoundedRectangle(corner_radius=0.08, width=0.45, height=h, fill_color=col, fill_opacity=1.0, stroke_width=0)
                r.move_to(np.array([bx, base_y + h / 2, 0]))
                grp.add(r)
            return grp

        bars = always_redraw(make_bars)

        self.add(g1, g2, packet, mcard, m_kick, m_unit, counter, bars)
        self.play(
            clock.animate.set_value(5.20),
            FadeIn(b3_eye),
            FadeIn(b3_title, shift=UP * 0.2),
            GrowFromCenter(VGroup(node_boxes[0], node_titles[0])),
            GrowFromCenter(VGroup(node_boxes[1], node_titles[1])),
            GrowFromCenter(VGroup(node_boxes[2], node_titles[2])),
            run_time=0.70,
            rate_func=rate_functions.linear,
        )
        self.play(
            clock.animate.set_value(5.75),
            Create(e1, rate_func=rate_functions.ease_in_out_cubic),
            run_time=0.55,
            rate_func=rate_functions.linear,
        )
        self.play(
            clock.animate.set_value(6.30),
            Create(e2, rate_func=rate_functions.ease_in_out_cubic),
            FadeIn(node_subs, rate_func=rate_functions.ease_out_cubic),
            run_time=0.55,
            rate_func=rate_functions.linear,
        )
        self.play(clock.animate.set_value(7.20), run_time=0.90, rate_func=rate_functions.linear)
        self.play(
            clock.animate.set_value(7.50),
            FadeOut(VGroup(b3_eye, b3_title, node_boxes, node_titles, node_subs, g1, g2, e1, e2, mcard, m_kick, m_unit)),
            run_time=0.30,
            rate_func=rate_functions.linear,
        )
        self.remove(packet, counter, bars)

        # ================= BEAT 4: DEPTH & END CARD (7.5 -> 10.0s) =================
        back2 = RoundedRectangle(corner_radius=0.34, width=6.85, height=4.70, fill_color="#1e1b4b", fill_opacity=0.68, stroke_color=VIOLET, stroke_opacity=0.45, stroke_width=2.5).rotate(-0.05).move_to(np.array([0.32, -0.34, 0]))
        back1 = RoundedRectangle(corner_radius=0.34, width=6.85, height=4.70, fill_color=SLATE_BG, fill_opacity=0.88, stroke_color=CYAN, stroke_opacity=0.48, stroke_width=2.5).rotate(-0.025).move_to(np.array([0.16, -0.17, 0]))
        front = RoundedRectangle(corner_radius=0.34, width=6.85, height=4.70, fill_color="#0f182a", fill_opacity=0.98, stroke_color=CYAN, stroke_width=3.5).move_to(ORIGIN)

        e_kick = Text("BENCHMARK READY", font=FONT_MONO, font_size=24, color=GREEN).move_to(UP * 1.32)
        e_title = Text("Manim CE", font=FONT_SANS, weight="BOLD", font_size=68, color=WHITE_SOFT).move_to(UP * 0.52)
        e_sub = Text("Python Math & Vector Morph Engine", font=FONT_SANS, font_size=26, color=MUTED).move_to(DOWN * 0.18)
        e_pill_box = RoundedRectangle(corner_radius=0.26, width=4.6, height=0.52, fill_color=CYAN, fill_opacity=0.16, stroke_color=CYAN, stroke_width=2.5).move_to(DOWN * 0.94)
        e_pill_txt = Text("manim · PyCairo · MIT", font=FONT_MONO, font_size=21, color=CYAN).move_to(e_pill_box.get_center())
        e_foot = Text("Python 3.12 (uv) · Exact Vector Paths", font=FONT_MONO, font_size=19, color=DIM).move_to(DOWN * 1.68)

        card_stack = VGroup(back2, back1, front, e_kick, e_title, e_sub, e_pill_box, e_pill_txt, e_foot)
        self.play(
            clock.animate.set_value(8.30),
            FadeIn(card_stack, shift=UP * 0.9, scale=0.86, rate_func=ease_out_back),
            run_time=0.80,
            rate_func=rate_functions.linear,
        )
        self.play(clock.animate.set_value(9.55), run_time=1.25, rate_func=rate_functions.linear)
        self.play(
            clock.animate.set_value(10.00),
            FadeOut(card_stack, rate_func=rate_functions.ease_in_out_cubic),
            run_time=0.45,
            rate_func=rate_functions.linear,
        )
