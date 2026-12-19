"""Three boxed layouts of the Entre-deux-Lacs peak clip (examples for the presentation of 15 December 2026).

Same data as `edl_day_scene.py` (main run, last iteration, 15:30-19:00), but quieter: the map sits in its own
card, stops are uniform, there are no train rings, and every number or label lives in a box.

- EdlCards:    map card + right column with a clock-and-counts card, a "latest" event card and a legend card
- EdlTimeline: map card (ride lines stay faintly) + clock card + a box that fills with one dot per request
- EdlTiles:    map card with clock and legend as small boxes inside it + three big number tiles

  DATA=results/presentation manim -r 1920,1080 --fps 30 presentation/edl_boxed_scenes.py EdlCards

Pick-ups and drop-offs are at shuttle stops; vehicle paths between stops are straight-line estimates.
"""
import json, os
import numpy as np
from manim import *

DATA = os.environ.get("DATA", "results/presentation")
T0 = os.environ.get("T0", "15:30")
T1 = os.environ.get("T1", "19:00")
RUN_S = float(os.environ.get("RUN_S", "24"))  # video seconds for the time window

PAPER, CARD, EDGE, SHADOW = (ManimColor(c) for c in ("#EFEDE3", "#F8F7F2", "#D8D3C6", "#E2DED3"))
INK, GRAU, NAVY = ManimColor("#23272F"), ManimColor("#595959"), ManimColor("#1F497D")
ORANGE, PETROL, ROT = ManimColor("#B4530C"), ManimColor("#14919B"), ManimColor("#C0504D")
STOP = ManimColor("#9A968C")
FONT = "Caladea"
config.background_color = PAPER

PX = config.frame_width / 1920  # scene units per pixel
PANEL_W, PANEL_H = 1100 * PX, 880 * PX
LEFT_X, TOP_Y, BOTTOM_Y = -config.frame_width / 2 + 0.45, 2.75, -3.77
COL_X = LEFT_X + PANEL_W + 0.45  # right column
COL_W = config.frame_width / 2 - 0.45 - COL_X
RADIUS = 0.16


def hm(s):
    h, m = s.split(":")
    return int(h) * 3600 + int(m) * 60


def clock_str(t):
    return f"{int(t // 3600):02d}:{int(t % 3600 // 60):02d}"


class EdlBase(Scene):
    traces = "fade"  # "fade": a finished ride's line fades out; "keep": it stays faintly

    # ---------- data
    def load(self):
        d = json.load(open(f"{DATA}/edl_anim.json"))
        self.t0, self.t1 = hm(T0), hm(T1)
        self.speed = (self.t1 - self.t0) / RUN_S
        self.stops = d["stops"]
        self.rides = [r for r in d["rides"] if r["dropoff"] >= self.t0 and r["request"] <= self.t1]
        self.rejected = [r for r in d["rejected"] if self.t0 <= r["t"] <= self.t1]
        self.tracks = {v: (np.array([k["t"] for k in ks]), np.array([k["x"] for k in ks]),
                           np.array([k["y"] for k in ks])) for v, ks in d["tracks"].items()}
        self.vehicles = sorted(self.tracks)
        for r in self.rides:
            r["pooled"] = any(o is not r and o["vehicle"] == r["vehicle"] and o["pickup"] < r["dropoff"]
                              and r["pickup"] < o["dropoff"] for o in self.rides)
        x0, x1, y0, y1 = d["panel_frame"]
        self.pf_c = ((x0 + x1) / 2, (y0 + y1) / 2)
        self.pf_scale = (x1 - x0) / PANEL_W
        self.map_c = np.array([LEFT_X + PANEL_W / 2, TOP_Y - PANEL_H / 2, 0])
        self._txt = {}

    def P(self, x, y):
        return self.map_c + np.array([(x - self.pf_c[0]) / self.pf_scale, (y - self.pf_c[1]) / self.pf_scale, 0])

    def village(self, x, y):
        s = min(self.stops, key=lambda s: (s["x"] - x) ** 2 + (s["y"] - y) ** 2)
        return s["village"] if s["village"] != "hamlet" else "a hamlet"

    def txt(self, s, size, color=INK, weight=NORMAL, slant=NORMAL):
        key = (s, size, str(color), weight, slant)
        if key not in self._txt:
            self._txt[key] = Text(s, font=FONT, font_size=size, color=color, weight=weight, slant=slant)
        return self._txt[key].copy()

    # ---------- static parts
    def title(self, text, sub):
        t = Text(text, font=FONT, weight=BOLD, color=NAVY, font_size=40).move_to([LEFT_X, 3.5, 0], aligned_edge=LEFT)
        s = Text(sub, font=FONT, color=GRAU, font_size=21).next_to(t, DOWN, aligned_edge=LEFT, buff=0.12)
        self.add(t, s)

    def card(self, x0, top, w, h, header=None, fill=CARD):
        r = RoundedRectangle(corner_radius=RADIUS, width=w, height=h, fill_color=fill, fill_opacity=1,
                             stroke_color=EDGE, stroke_width=1.5).move_to([x0 + w / 2, top - h / 2, 0])
        sh = r.copy().set_fill(SHADOW, 1).set_stroke(width=0).shift([0.04, -0.05, 0])
        self.add(sh, r)
        if header:
            self.add(self.txt(header, 18, GRAU, BOLD).move_to([x0 + 0.28, top - 0.3, 0], aligned_edge=LEFT))
        return r

    def map_card(self):
        r = RoundedRectangle(corner_radius=RADIUS, width=PANEL_W, height=PANEL_H).move_to(self.map_c)
        self.add(r.copy().set_fill(SHADOW, 1).set_stroke(width=0).shift([0.04, -0.05, 0]))
        self.add(ImageMobject(f"{DATA}/edl_panel.png").set(width=PANEL_W).move_to(self.map_c))
        self.add(r.set_fill(opacity=0).set_stroke(EDGE, 1.5))
        for s in self.stops:
            p = self.P(s["x"], s["y"])
            if s["station"]:
                self.add(Square(0.16, fill_color=PETROL, fill_opacity=1, stroke_color=CARD, stroke_width=2).move_to(p))
            else:
                self.add(Dot(p, radius=0.04, color=STOP))

    def legend(self, x0, top, cols=2, size=19, dx=2.25, dy=0.42):
        items = [(Dot(radius=0.07, color=ORANGE), "shuttle only"),
                 (Dot(radius=0.07, color=PETROL), "shuttle + train"),
                 (RoundedRectangle(corner_radius=0.04, width=0.3, height=0.18, fill_color=NAVY, fill_opacity=1,
                                   stroke_width=0), "minibus"),
                 (Square(0.15, fill_color=PETROL, fill_opacity=1, stroke_width=0), "railway station")]
        for k, (icon, label) in enumerate(items):
            icon.move_to([x0 + 0.15 + dx * (k % cols), top - dy * (k // cols), 0])
            self.add(icon, self.txt(label, size, INK).next_to(icon, RIGHT, buff=0.16))

    # ---------- moving parts on the map
    def map_layer(self, t):
        g = VGroup()
        sp = self.speed
        for r in self.rides:
            col = PETROL if r["feeder"] else ORANGE
            if r["dropoff"] <= t:  # finished ride: line pickup -> dropoff
                age = (t - r["dropoff"]) / sp
                if self.traces == "keep":
                    op = 0.28 + 0.6 * max(0.0, 1 - age / 0.8)
                else:
                    op = 0.85 * max(0.0, 1 - age / 1.6)
                a, b = self.P(r["x0"], r["y0"]), self.P(r["x1"], r["y1"])
                if op > 0.01 and np.linalg.norm(b - a) > 0.05:
                    g.add(ArcBetweenPoints(a, b, angle=-0.35, stroke_width=3, color=col, stroke_opacity=op))
                if 0 <= age <= 0.45:  # arrival pop
                    g.add(Dot(b, radius=0.06 + 0.14 * age / 0.45, color=col, fill_opacity=1 - age / 0.45))
            elif r["request"] <= t < r["pickup"]:  # waiting at the stop
                p = self.P(r["x0"], r["y0"])
                ph = ((t - r["request"]) / sp) % 0.7 / 0.7
                g.add(Circle(radius=0.08 + 0.12 * ph, color=col, stroke_width=2.5, stroke_opacity=1 - ph).move_to(p))
                g.add(Dot(p, radius=0.065, color=col))
        for v in self.vehicles:
            ts, xs, ys = self.tracks[v]
            p = self.P(np.interp(t, ts, xs), np.interp(t, ts, ys))
            on = sorted([r for r in self.rides if r["vehicle"] == v and r["pickup"] <= t < r["dropoff"]],
                        key=lambda r: r["pickup"])
            g.add(RoundedRectangle(corner_radius=0.05, width=0.36, height=0.22, fill_color=NAVY, fill_opacity=1,
                                   stroke_color=CARD, stroke_width=2).move_to(p))
            for j, r in enumerate(on):
                g.add(Dot(p + np.array([-0.09 + 0.09 * (j % 3), 0.17 + 0.1 * (j // 3), 0]), radius=0.05,
                          color=PETROL if r["feeder"] else ORANGE))
        for r in self.rejected:
            age = (t - r["t"]) / sp
            if 0 <= age <= 2.4:
                op = 1 if age < 1.8 else 1 - (age - 1.8) / 0.6
                g.add(Cross(scale_factor=0.13, stroke_color=ROT, stroke_width=6).move_to(self.P(r["x"], r["y"]))
                      .set_opacity(op))
        return g

    def counts(self, t):
        done = [r for r in self.rides if self.t0 <= r["dropoff"] <= t]
        return {"rides": len(done), "pooled": sum(r["pooled"] for r in done),
                "train": sum(r["feeder"] for r in done), "rejected": sum(1 for r in self.rejected if r["t"] <= t)}

    def run(self, panel):
        self.T = ValueTracker(self.t0)
        self.add(always_redraw(lambda: VGroup(self.map_layer(self.T.get_value()), panel(self.T.get_value()))))
        self.wait(0.5)
        self.play(self.T.animate.set_value(self.t1), run_time=RUN_S, rate_func=linear)
        self.wait(1.5)

    def note(self, x0, y):
        self.add(self.txt("Main run, last iteration. Lines between stops are straight.", 14, GRAU, slant=ITALIC)
                 .move_to([x0, y, 0], aligned_edge=LEFT))


class EdlCards(EdlBase):
    def construct(self):
        self.load()
        self.title("The shuttle at the afternoon peak", "Entre-deux-Lacs, 2 minibuses, a simulated weekday")
        self.map_card()
        x, w = COL_X, COL_W
        self.card(x, TOP_Y, w, 2.75, "SIMULATED TIME")
        self.card(x, -0.2, w, 1.75, "LATEST")
        self.card(x, -2.15, w, 1.62, "LEGEND")
        self.legend(x + 0.28, -2.9, dx=2.15)
        self.note(x + 0.05, BOTTOM_Y - 0.13)

        # notable moments: a rider joins someone already on board, or a request is rejected
        events = []
        for r in self.rides:
            others = [o for o in self.rides if o is not r and o["vehicle"] == r["vehicle"]
                      and o["pickup"] < r["pickup"] < o["dropoff"]]
            if others and r["pickup"] >= self.t0:
                events.append((r["pickup"], f"{self.village(r['x0'], r['y0'])}: shared, {len(others) + 1} aboard",
                               NAVY))
        for r in self.rejected:
            events.append((r["t"], f"Request rejected in {self.village(r['x'], r['y'])}", ROT))
        events.sort()

        def panel(t):
            g = VGroup()
            c = self.counts(t)
            g.add(self.txt(clock_str(t), 60, NAVY, BOLD).move_to([x + 0.28, TOP_Y - 0.95, 0], aligned_edge=LEFT))
            g.add(Line([x + 0.28, TOP_Y - 1.52, 0], [x + w - 0.28, TOP_Y - 1.52, 0], color=EDGE, stroke_width=1.5))
            for k, (lab, n) in enumerate([("rides", c["rides"]), ("shared a minibus", c["pooled"]),
                                          ("connecting with a train", c["train"])]):
                y = TOP_Y - 1.85 - 0.36 * k
                g.add(self.txt(lab, 21, INK).move_to([x + 0.28, y, 0], aligned_edge=LEFT))
                g.add(self.txt(str(n), 23, NAVY, BOLD).move_to([x + w - 0.28, y, 0], aligned_edge=RIGHT))
            shown = [e for e in events if e[0] <= t][-2:][::-1]  # newest on top
            for k, (te, s, col) in enumerate(shown):
                age = (t - te) / self.speed
                op = 1.0 if k == 0 else 0.45
                y = -0.2 - 0.8 - 0.42 * k
                fade = op * min(1, age / 0.25 + 0.2)
                g.add(self.txt(clock_str(te), 18, col, BOLD).set_opacity(fade).move_to([x + 0.28, y, 0], aligned_edge=LEFT))
                g.add(self.txt(s, 18, col).set_opacity(fade).move_to([x + 1.0, y, 0], aligned_edge=LEFT))
            return g

        self.run(panel)


class EdlTimeline(EdlBase):
    traces = "keep"

    def construct(self):
        self.load()
        self.title("The shuttle at the afternoon peak", "Entre-deux-Lacs, 2 minibuses, a simulated weekday")
        self.map_card()
        x, w = COL_X, COL_W
        self.card(x, TOP_Y, w, 1.4)
        top2, h2 = TOP_Y - 1.6, 3.55
        self.card(x, top2, w, h2, "REQUESTS PER 15 MINUTES")
        top3 = top2 - h2 - 0.2
        self.card(x, top3, w, top3 - BOTTOM_Y)
        self.legend(x + 0.28, top3 - 0.36, dx=2.15, dy=0.4)
        self.note(x + 0.05, BOTTOM_Y - 0.13)

        # timeline geometry
        ax_y = top2 - h2 + 0.62
        ax_x0, ax_x1 = x + 0.35, x + w - 0.35
        nb = int((self.t1 - self.t0) // 900)
        bw = (ax_x1 - ax_x0) / nb
        self.add(Line([ax_x0, ax_y, 0], [ax_x1, ax_y, 0], color=GRAU, stroke_width=1.5))
        for h in range(self.t0 // 3600 + 1, self.t1 // 3600 + 1):
            xx = ax_x0 + (h * 3600 - self.t0) / 900 * bw
            self.add(Line([xx, ax_y, 0], [xx, ax_y - 0.08, 0], color=GRAU, stroke_width=1.5))
            self.add(self.txt(f"{h}:00", 16, GRAU).move_to([xx, ax_y - 0.25, 0]))
        stack = {}
        items = sorted([(r["request"], "ride", r) for r in self.rides if r["request"] >= self.t0] +
                       [(r["t"], "rej", r) for r in self.rejected], key=lambda e: e[0])
        for te, kind, r in items:
            b = int((te - self.t0) // 900)
            k = stack.get(b, 0)
            stack[b] = k + 1
            r["_tl"] = np.array([ax_x0 + (b + 0.5) * bw, ax_y + 0.17 + 0.22 * k, 0])
        rides_tl = [(te, kind, r) for te, kind, r in items]

        def panel(t):
            g = VGroup()
            c = self.counts(t)
            g.add(self.txt(clock_str(t), 56, NAVY, BOLD).move_to([x + 0.28, TOP_Y - 0.7, 0], aligned_edge=LEFT))
            for k, (lab, n) in enumerate([("rides", c["rides"]), ("with a train", c["train"])]):
                y = TOP_Y - 0.5 - 0.42 * k
                g.add(self.txt(lab, 20, INK).move_to([x + w - 0.85, y, 0], aligned_edge=RIGHT))
                g.add(self.txt(str(n), 22, NAVY, BOLD).move_to([x + w - 0.28, y, 0], aligned_edge=RIGHT))
            cx = ax_x0 + (t - self.t0) / 900 * bw
            g.add(DashedLine([cx, ax_y, 0], [cx, top2 - 0.55, 0], color=NAVY, stroke_width=1.5, dash_length=0.06))
            for te, kind, r in rides_tl:
                if te > t:
                    continue
                age = (t - te) / self.speed
                s = 1 + 0.8 * max(0.0, 1 - age / 0.3)
                if kind == "ride":
                    g.add(Dot(r["_tl"], radius=0.085 * s, color=PETROL if r["feeder"] else ORANGE))
                else:
                    g.add(Cross(scale_factor=0.09 * s, stroke_color=ROT, stroke_width=5).move_to(r["_tl"]))
            return g

        self.run(panel)


class EdlTiles(EdlBase):
    def construct(self):
        self.load()
        self.title("The shuttle at the afternoon peak", "Entre-deux-Lacs, 2 minibuses, a simulated weekday")
        self.map_card()
        # clock and legend as small boxes inside the map card
        mx0, mtop = LEFT_X + 0.25, TOP_Y - 0.25
        self.card(mx0, mtop, 1.95, 0.95)
        self.card(mx0, BOTTOM_Y + 1.12, 2.35, 0.87)
        items = [(Dot(radius=0.07, color=ORANGE), "shuttle only"), (Dot(radius=0.07, color=PETROL), "shuttle + train")]
        for k, (icon, label) in enumerate(items):
            icon.move_to([mx0 + 0.3, BOTTOM_Y + 0.88 - 0.36 * k, 0])
            self.add(icon, self.txt(label, 18, INK).next_to(icon, RIGHT, buff=0.15))
        x, w = COL_X, COL_W
        th = (TOP_Y - BOTTOM_Y - 0.4) / 3
        tiles = [("rides", "rides", NAVY), ("connecting with a train", "train", PETROL),
                 ("shared a minibus", "pooled", NAVY)]
        for k, (lab, key, col) in enumerate(tiles):
            top = TOP_Y - k * (th + 0.2)
            self.card(x, top, w, th)
            self.add(self.txt(lab, 22, GRAU).move_to([x + 0.35, top - th + 0.42, 0], aligned_edge=LEFT))
        self.note(x + 0.05, BOTTOM_Y - 0.13)

        def panel(t):
            g = VGroup()
            c = self.counts(t)
            g.add(self.txt(clock_str(t), 44, NAVY, BOLD).move_to([mx0 + 0.975, mtop - 0.475, 0]))
            for k, (lab, key, col) in enumerate(tiles):
                top = TOP_Y - k * (th + 0.2)
                g.add(self.txt(str(c[key]), 80, col, BOLD).move_to([x + 0.35, top - 0.85, 0], aligned_edge=LEFT))
            if c["rejected"]:
                pill = self.txt(f"{c['rejected']} rejected", 19, ROT)
                box = RoundedRectangle(corner_radius=0.17, width=pill.width + 0.4, height=0.36, stroke_color=ROT,
                                       stroke_width=1.5, fill_opacity=0)
                VGroup(box, pill.move_to(box)).move_to([x + w - 0.35, TOP_Y - th + 0.42, 0], aligned_edge=RIGHT)
                g.add(box, pill)
            return g

        self.run(panel)
