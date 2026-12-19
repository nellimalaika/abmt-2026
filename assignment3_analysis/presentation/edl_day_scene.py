"""Manim scene: the Entre-deux-Lacs shuttle at the afternoon peak (example clip for the presentation).

Style as Hatim's NumCS decks: paper background, navy Caladea (Cambria) titles, ink / petrol / orange accents,
1920 x 1080 at 30 fps. Input: `edl_anim.json` and `edl_bg.png` from `edl_day_data.py`.

  DATA=results/presentation T0=15:30 T1=19:00 manim -r 1920,1080 --fps 30 presentation/edl_day_scene.py EdlPeak

Everything shown is between shuttle stops; vehicle paths between stops are straight-line estimates.
"""
import json, os
import numpy as np
from manim import *

DATA = os.environ.get("DATA", "results/presentation")
T0 = os.environ.get("T0", "15:30")
T1 = os.environ.get("T1", "19:00")
RUN_S = float(os.environ.get("RUN_S", "26"))  # video seconds for the time window

PAPER = ManimColor("#EFEDE3")
INK, GRAU, NAVY = ManimColor("#23272F"), ManimColor("#595959"), ManimColor("#1F497D")
ORANGE, PETROL, ROT = ManimColor("#B4530C"), ManimColor("#14919B"), ManimColor("#C0504D")
FONT = "Caladea"
config.background_color = PAPER


def hm(s):
    h, m = s.split(":")
    return int(h) * 3600 + int(m) * 60


class EdlPeak(Scene):
    def construct(self):
        d = json.load(open(f"{DATA}/edl_anim.json"))
        x0, x1, y0, y1 = d["frame"]
        scale = (x1 - x0) / config.frame_width
        xc, yc = (x0 + x1) / 2, (y0 + y1) / 2

        def P(x, y):
            return np.array([(x - xc) / scale, (y - yc) / scale, 0.0])

        t0, t1 = hm(T0), hm(T1)
        speed = (t1 - t0) / RUN_S  # simulated seconds per video second
        rides = [r for r in d["rides"] if r["dropoff"] >= t0 and r["request"] <= t1]
        rejected = [r for r in d["rejected"] if t0 <= r["t"] <= t1]
        trains = [c for c in d["trains"] if t0 <= c["t"] <= t1]
        stations = {s["name"]: P(s["x"], s["y"]) for s in d["stops"] if s["station"]}
        station_of = {"Cornaux": "Cornaux NE", "Cressier": "Cressier NE", "Le Landeron": "Le Landeron"}
        tracks = {v: (np.array([k["t"] for k in ks]), np.array([k["x"] for k in ks]), np.array([k["y"] for k in ks]))
                  for v, ks in d["tracks"].items()}
        vehicles = sorted(tracks)

        # pooled: the ride shares its vehicle with another ride at some moment
        for r in rides:
            r["pooled"] = any(o is not r and o["vehicle"] == r["vehicle"] and o["pickup"] < r["dropoff"]
                              and r["pickup"] < o["dropoff"] for o in rides)

        # --- static layer: map, stops, title, panel
        bg = ImageMobject(f"{DATA}/edl_bg.png").scale_to_fit_width(config.frame_width)
        self.add(bg)
        for s in d["stops"]:
            p = P(s["x"], s["y"])
            if s["station"]:
                m = Square(0.17, fill_color=PETROL, fill_opacity=1, stroke_color=PAPER, stroke_width=2).move_to(p)
            elif s["hub"]:
                m = Dot(p, radius=0.065, color=NAVY)
            else:
                m = Dot(p, radius=0.045, color=GRAU, fill_opacity=0.75)
            self.add(m)

        title = Text("The shuttle at the afternoon peak", font=FONT, weight=BOLD, color=NAVY, font_size=40)
        title.to_corner(UL, buff=0.45)
        sub = Text("Entre-deux-Lacs, 2 minibuses, one simulated weekday", font=FONT, color=GRAU, font_size=22)
        sub.next_to(title, DOWN, aligned_edge=LEFT, buff=0.15)
        self.add(title, sub)

        px = 3.55  # left edge of the panel
        legend = VGroup()
        items = [(Dot(radius=0.07, color=ORANGE), "shuttle only"),
                 (Dot(radius=0.07, color=PETROL), "shuttle + train"),
                 (RoundedRectangle(corner_radius=0.04, width=0.3, height=0.18, fill_color=NAVY, fill_opacity=1,
                                   stroke_width=0), "minibus, 8 seats"),
                 (Square(0.15, fill_color=PETROL, fill_opacity=1, stroke_width=0), "railway station"),
                 (Dot(radius=0.065, color=NAVY), "hub"),
                 (Cross(scale_factor=0.09, stroke_color=ROT, stroke_width=5), "rejected: bus instead")]
        for k, (icon, label) in enumerate(items):
            t = Text(label, font=FONT, color=INK, font_size=21)
            icon.move_to([px + 0.15, -1.15 - 0.36 * k, 0])
            t.next_to(icon, RIGHT, buff=0.2)
            legend.add(icon, t)
        self.add(legend)
        note = Text("Main run, last iteration. Paths between stops are straight lines.", font=FONT,
                    color=GRAU, font_size=15, slant=ITALIC)
        note.to_corner(DR, buff=0.3)
        self.add(note)

        T = ValueTracker(t0)
        text_cache = {}

        def txt(s, size, color=INK, weight=NORMAL):
            key = (s, size, str(color), weight)
            if key not in text_cache:
                text_cache[key] = Text(s, font=FONT, font_size=size, color=color, weight=weight)
            return text_cache[key].copy()

        def vehicle_pos(v, t):
            ts, xs, ys = tracks[v]
            return P(np.interp(t, ts, xs), np.interp(t, ts, ys))

        def layer():
            t = T.get_value()
            g = VGroup()
            # traces of finished rides (they build up the day's flows)
            for r in rides:
                if r["dropoff"] <= t:
                    age = (t - r["dropoff"]) / speed
                    op = 0.35 + 0.55 * max(0.0, 1 - age / 0.8)
                    a = P(r["x0"], r["y0"])
                    b = P(r["x1"], r["y1"])
                    if np.linalg.norm(b - a) > 0.05:
                        g.add(ArcBetweenPoints(a, b, angle=-0.35, stroke_width=3.2,
                                               color=PETROL if r["feeder"] else ORANGE, stroke_opacity=op))
            # trains calling at a station: a petrol ring for 0.6 video seconds
            for c in trains:
                age = (t - c["t"]) / speed
                if 0 <= age <= 0.6:
                    p = stations[station_of[c["station"]]]
                    g.add(Circle(radius=0.12 + 0.35 * age / 0.6, color=PETROL, stroke_width=3,
                                 stroke_opacity=1 - age / 0.6).move_to(p))
            # waiting riders: dot at the stop with a pulsing ring
            for r in rides:
                if r["request"] <= t < r["pickup"]:
                    p = P(r["x0"], r["y0"])
                    col = PETROL if r["feeder"] else ORANGE
                    ph = ((t - r["request"]) / speed) % 0.6 / 0.6
                    g.add(Circle(radius=0.08 + 0.12 * ph, color=col, stroke_width=2.5,
                                 stroke_opacity=1 - ph).move_to(p))
                    g.add(Dot(p, radius=0.06, color=col))
            # vehicles with their riders on board
            for k, v in enumerate(vehicles):
                p = vehicle_pos(v, t)
                on = sorted([r for r in rides if r["vehicle"] == v and r["pickup"] <= t < r["dropoff"]],
                            key=lambda r: r["pickup"])
                bus = RoundedRectangle(corner_radius=0.05, width=0.36, height=0.22, fill_color=NAVY,
                                       fill_opacity=1, stroke_color=PAPER, stroke_width=2).move_to(p)
                g.add(bus)
                for j, r in enumerate(on):
                    g.add(Dot(p + np.array([-0.09 + 0.09 * (j % 3), 0.17 + 0.1 * (j // 3), 0]), radius=0.05,
                              color=PETROL if r["feeder"] else ORANGE))
            # arrivals: a short pop at the drop-off stop
            for r in rides:
                age = (t - r["dropoff"]) / speed
                if 0 <= age <= 0.45:
                    g.add(Dot(P(r["x1"], r["y1"]), radius=0.06 + 0.14 * age / 0.45,
                              color=PETROL if r["feeder"] else ORANGE, fill_opacity=1 - age / 0.45))
            # rejections
            for r in rejected:
                age = (t - r["t"]) / speed
                if 0 <= age <= 2.0:
                    p = P(r["x"], r["y"])
                    op = 1 if age < 1.4 else 1 - (age - 1.4) / 0.6
                    g.add(Cross(scale_factor=0.13, stroke_color=ROT, stroke_width=6).move_to(p).set_opacity(op))
                    lab = txt("rejected: bus instead", 22, ROT)
                    lab.next_to(p, DOWN + LEFT, buff=0.12)
                    box = BackgroundRectangle(lab, color=PAPER, fill_opacity=0.92, buff=0.06)
                    g.add(box.set_opacity(0.92 * op), lab.set_opacity(op))
            # clock and counters
            hh, mm = int(t // 3600), int(t % 3600 // 60)
            clock = txt(f"{hh:02d}:{mm:02d}", 64, NAVY, BOLD).move_to([px + 1.3, 2.15, 0])
            done = [r for r in rides if r["dropoff"] <= t and r["dropoff"] >= t0]
            rows = [("rides", len(done)), ("of them pooled", sum(r["pooled"] for r in done)),
                    ("on to the train", sum(r["feeder"] for r in done)),
                    ("rejected", sum(1 for r in rejected if r["t"] <= t))]
            g.add(clock)
            for k, (lab, n) in enumerate(rows):
                y = 1.25 - 0.45 * k
                g.add(txt(lab, 24, INK).move_to([px, y, 0], aligned_edge=LEFT))
                g.add(txt(str(n), 26, ROT if lab == "rejected" and n else NAVY, BOLD).move_to([px + 2.9, y, 0],
                                                                                             aligned_edge=RIGHT))
            return g

        dyn = always_redraw(layer)
        self.add(dyn)
        self.wait(0.5)
        self.play(T.animate.set_value(t1), run_time=RUN_S, rate_func=linear)
        self.wait(1.5)
