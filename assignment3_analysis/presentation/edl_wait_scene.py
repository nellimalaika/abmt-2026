"""Manim scene: the wait for the next departure at the Entre-deux-Lacs stops through a day (slide 4).

Phase 1: the 28 existing stops from 05:00 to 00:30, each coloured by the minutes until its next departure
(bus or train, any direction) in the scenario's timetable; a box counts the stops per class and a chart builds
the day. Phase 2: the shuttle's promise (at most 15 min, 05:00-00:30) turns every stop petrol and adds the
5 new stops. Input: `edl_wait.json` (from `edl_wait_data.py`) and `edl_panel.png` (from `edl_day_data.py`).

  DATA=results/presentation manim -r 1920,1080 --fps 30 presentation/edl_wait_scene.py EdlWait
"""
import json, os
import numpy as np
from manim import *

DATA = os.environ.get("DATA", "results/presentation")
DAY_S = float(os.environ.get("DAY_S", "15"))  # video seconds for 05:00-00:30

PAPER, CARD, EDGE, SHADOW = (ManimColor(c) for c in ("#EFEDE3", "#F8F7F2", "#D8D3C6", "#E2DED3"))
INK, GRAU, NAVY = ManimColor("#23272F"), ManimColor("#595959"), ManimColor("#1F497D")
PETROL, OCHRE, ROT = ManimColor("#14919B"), ManimColor("#D9A033"), ManimColor("#C0504D")
CLS_COL = [PETROL, OCHRE, ROT]
CLS_LAB = ["15 min or less", "15 to 60 min", "over an hour"]
FONT = "Caladea"
config.background_color = PAPER

PX = config.frame_width / 1920
PANEL_W, PANEL_H = 1100 * PX, 880 * PX
LEFT_X, TOP_Y, BOTTOM_Y = -config.frame_width / 2 + 0.45, 2.75, -3.77
COL_X = LEFT_X + PANEL_W + 0.45
COL_W = config.frame_width / 2 - 0.45 - COL_X

_cache = {}


def T(s, size, color=INK, weight=NORMAL, slant=NORMAL):
    key = (s, size, str(color), weight, slant)
    if key not in _cache:
        _cache[key] = Text(s, font=FONT, font_size=size, color=color, weight=weight, slant=slant)
    return _cache[key].copy()


def card(x0, top, w, h, header=None):
    r = RoundedRectangle(corner_radius=0.16, width=w, height=h, fill_color=CARD, fill_opacity=1,
                         stroke_color=EDGE, stroke_width=1.5).move_to([x0 + w / 2, top - h / 2, 0])
    g = VGroup(r.copy().set_fill(SHADOW, 1).set_stroke(width=0).shift([0.04, -0.05, 0]), r)
    if header:
        g.add(T(header, 18, GRAU, BOLD).move_to([x0 + 0.28, top - 0.3, 0], aligned_edge=LEFT))
    return g


def cls(w, lim):
    if w is None:
        return 2
    return 0 if w <= lim[0] else (1 if w <= lim[1] else 2)


def hhmm(m):
    m = int(m) % (24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}"


class EdlWait(Scene):
    def construct(self):
        d = json.load(open(f"{DATA}/edl_wait.json"))
        t0, t1, lim = d["t0"], d["t1"], d["classes"]
        ex = [s for s in d["stops"] if s["kind"] == "existing"]
        new = [s for s in d["stops"] if s["kind"] != "existing"]
        counts = d["counts"]
        x0, x1, y0, y1 = d["panel_frame"]
        scale = (x1 - x0) / PANEL_W
        mc = np.array([LEFT_X + PANEL_W / 2, TOP_Y - PANEL_H / 2, 0])

        def P(x, y):
            return mc + np.array([(x - (x0 + x1) / 2) / scale, (y - (y0 + y1) / 2) / scale, 0])

        M = ValueTracker(t0)

        def idx():
            return int(round(min(max(M.get_value(), t0), t1) - t0))

        # ---- static: title, map card, cards
        title = T("The stop is near, the bus is not", 40, NAVY, BOLD).move_to([LEFT_X, 3.5, 0], aligned_edge=LEFT)
        sub = T("Entre-deux-Lacs: minutes until the next departure at each of the 28 stops, "
                "bus or train, any direction", 21, GRAU).next_to(title, DOWN, aligned_edge=LEFT, buff=0.12)
        frame = RoundedRectangle(corner_radius=0.16, width=PANEL_W, height=PANEL_H).move_to(mc)
        self.add(title, sub, frame.copy().set_fill(SHADOW, 1).set_stroke(width=0).shift([0.04, -0.05, 0]),
                 ImageMobject(f"{DATA}/edl_panel.png").set(width=PANEL_W).move_to(mc),
                 frame.set_fill(opacity=0).set_stroke(EDGE, 1.5))

        top1, h1 = TOP_Y, 1.2
        top2, h2 = top1 - h1 - 0.2, 1.75
        top3 = top2 - h2 - 0.2
        h3 = top3 - BOTTOM_Y
        self.add(card(COL_X, top1, COL_W, h1), card(COL_X, top2, COL_W, h2, "STOPS BY WAIT"),
                 card(COL_X, top3, COL_W, h3, "OVER THE DAY: NUMBER OF STOPS"))
        note = T("Scenario timetable, weekday. Two of the stops are ferry piers.", 14, GRAU, slant=ITALIC)
        note.move_to([LEFT_X + 0.05, BOTTOM_Y - 0.13, 0], aligned_edge=LEFT)
        self.add(note)

        # ---- stops on the map, coloured by an updater
        dots = []
        for s in sorted(ex, key=lambda s: s["station"]):  # stations last, on top of the bus stop beside them
            p = P(s["x"], s["y"])
            m = (Square(0.24, fill_opacity=1, stroke_color=CARD, stroke_width=2) if s["station"]
                 else Dot(p, radius=0.09, stroke_color=CARD, stroke_width=2.5, fill_opacity=1)).move_to(p)
            m.add_updater(lambda mob, s=s: mob.set_fill(CLS_COL[cls(s["wait"][idx()], lim)], 1))
            dots.append(m)
        self.add(*dots)

        # ---- clock
        clock = always_redraw(lambda: T(hhmm(M.get_value()), 56, NAVY, BOLD)
                              .move_to([COL_X + 0.3, top1 - h1 / 2, 0], aligned_edge=LEFT))
        tt = T("weekday timetable", 19, GRAU).move_to([COL_X + COL_W - 0.3, top1 - h1 / 2, 0], aligned_edge=RIGHT)
        self.add(clock, tt)

        # ---- counts per class
        rows_y = [top2 - 0.72 - 0.38 * k for k in range(3)]
        swatches = []
        for k in range(3):
            sw = Dot(radius=0.08, color=CLS_COL[k]).move_to([COL_X + 0.42, rows_y[k], 0])
            lab = T(CLS_LAB[k], 21, INK).next_to(sw, RIGHT, buff=0.18)
            swatches.append(VGroup(sw, lab))
        self.add(*swatches)

        def count_texts(vals):
            return VGroup(*[T(str(v), 23, CLS_COL[k] if k else NAVY, BOLD)
                            .move_to([COL_X + COL_W - 0.32, rows_y[k], 0], aligned_edge=RIGHT)
                            for k, v in enumerate(vals)])

        cnt = always_redraw(lambda: count_texts(counts[idx()]))
        self.add(cnt)

        # ---- day chart: stacked area of the stops per class, up to the clock
        xa0, xa1 = COL_X + 0.32, COL_X + COL_W - 0.32
        yb, ah = top3 - 1.85, 1.0
        n_ex = len(ex)

        def X(m):
            return xa0 + (m - t0) / (t1 - t0) * (xa1 - xa0)

        for h in (6, 12, 18, 24):
            xx = X(h * 60)
            self.add(Line([xx, yb, 0], [xx, yb - 0.07, 0], color=GRAU, stroke_width=1.2))
            self.add(T(f"{h:02d}:00" if h < 24 else "24:00", 15, GRAU).move_to([xx, top3 - h3 + 0.25, 0]))
        self.add(Line([xa0, yb, 0], [xa1, yb, 0], color=GRAU, stroke_width=1.2))
        self.add(T(str(n_ex), 14, GRAU).move_to([xa0 - 0.14, yb + ah, 0]))
        self.add(T("bus and train", 15, GRAU).move_to([xa0, yb + ah + 0.18, 0], aligned_edge=LEFT))

        def area():
            g = VGroup()
            i = idx()
            pts = list(range(0, i + 1, 4)) + ([i] if i % 4 else [])
            if len(pts) < 2:
                return g
            cum = np.zeros(len(pts))
            for k in range(3):
                lo = cum.copy()
                cum = cum + np.array([counts[j][k] for j in pts])
                upper = [[X(t0 + j), yb + ah * c / n_ex, 0] for j, c in zip(pts, cum)]
                lower = [[X(t0 + j), yb + ah * c / n_ex, 0] for j, c in zip(pts, lo)][::-1]
                g.add(Polygon(*upper, *lower, fill_color=CLS_COL[k], fill_opacity=1, stroke_width=0))
            xc = X(t0 + i)
            g.add(Line([xc, yb, 0], [xc, yb + ah + 0.08, 0], color=NAVY, stroke_width=2))
            return g

        chart = always_redraw(area)
        self.add(chart)

        # ---- phase 1: the day
        self.wait(0.6)
        self.play(M.animate.set_value(t1), run_time=DAY_S, rate_func=linear)
        self.wait(0.8)

        # ---- phase 2: the shuttle
        for m in dots:
            m.clear_updaters()
        for mob in (clock, cnt, chart):
            mob.clear_updaters()
        promise = VGroup(T("With the shuttle", 30, PETROL, BOLD),
                         T("at most 15 min, 05:00 to 00:30", 19, GRAU)).arrange(DOWN, aligned_edge=LEFT, buff=0.1)
        promise.move_to([COL_X + 0.3, top1 - h1 / 2, 0], aligned_edge=LEFT)
        new_dots = [Dot(P(s["x"], s["y"]), radius=0.09, color=PETROL, stroke_color=CARD, stroke_width=2.5)
                    for s in new]
        ys = yb - 0.42
        strip_lab = T("with the shuttle", 15, PETROL).move_to([xa0, ys + 0.24, 0], aligned_edge=LEFT)
        strip = Rectangle(width=xa1 - xa0, height=0.2, fill_color=PETROL, fill_opacity=1, stroke_width=0)
        strip.move_to([(xa0 + xa1) / 2, ys, 0])
        final = count_texts([n_ex + len(new), 0, 0])
        plus = T(f"incl. {len(new)} new stops", 16, PETROL).next_to(final[0], LEFT, buff=0.2)
        note2 = T("Shuttle: 15 min maximum wait; main run: 4.5 min on average, 3% rejected.", 14, GRAU, slant=ITALIC).move_to(note, aligned_edge=LEFT)

        self.play(FadeOut(clock), FadeOut(tt), FadeIn(promise, shift=0.1 * UP),
                  run_time=0.8)
        self.play(*[m.animate.set_fill(PETROL) for m in dots],
                  LaggedStart(*[GrowFromCenter(m) for m in new_dots], lag_ratio=0.15),
                  FadeTransform(cnt, final), FadeIn(plus),
                  GrowFromEdge(strip, LEFT), FadeIn(strip_lab),
                  FadeTransform(note, note2), run_time=1.8)
        self.wait(3)
