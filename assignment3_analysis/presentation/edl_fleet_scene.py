"""Manim scene: what the two Entre-deux-Lacs minibuses do through a day (slide 5, presentation of 15 December).

Top: the fleet's state per 5 minutes from MATSim's occupancy time profile (2+ riders, 1 rider, driving empty
incl. relocating, idle). Middle: one dot per request, red cross per rejection. Bottom: running shares of the
vehicle-time and the rejected requests; at the end the two evening rejections are explained.
Inputs (aggregate, no ids): `output_occupancy_time_profiles_shuttle_edl.txt` and `drt_vehicle_stats_shuttle_edl.csv`
of the main run, `edl_anim.json` (request times) from `edl_day_data.py`.

  RUN=<run folder> DATA=results/presentation manim -r 1920,1080 --fps 30 presentation/edl_fleet_scene.py EdlFleet
"""
import csv, json, os
import numpy as np
from manim import *

RUN = os.environ.get("RUN", "/home/hatim/projects/AgentBased/scenario_inputs/runs/comb_c-2.25_e2_l2_w")
DATA = os.environ.get("DATA", "results/presentation")
DAY_S = float(os.environ.get("DAY_S", "14"))
T0, T1, BIN = 5 * 3600, 24 * 3600 + 1800, 300

PAPER, CARD, EDGE, SHADOW = (ManimColor(c) for c in ("#EFEDE3", "#F8F7F2", "#D8D3C6", "#E2DED3"))
INK, GRAU, NAVY, ROT = ManimColor("#23272F"), ManimColor("#595959"), ManimColor("#1F497D"), ManimColor("#C0504D")
ONE, EMPTY, IDLE = ManimColor("#86A1C6"), ManimColor("#B7B2A6"), ManimColor("#ECE9E0")
FONT = "Caladea"
config.background_color = PAPER
L, R = -config.frame_width / 2 + 0.45, config.frame_width / 2 - 0.45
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


def hhmm(t):
    t = int(t) % 86400
    return f"{t // 3600:02d}:{t % 3600 // 60:02d}"


def read_profile():
    rows = [l.strip().split(";") for l in open(f"{RUN}/output_occupancy_time_profiles_shuttle_edl.txt")]
    head = rows[0]
    out = []
    for r in rows[1:]:
        h, m, s = map(int, r[0].split(":"))
        t = h * 3600 + m * 60 + s
        if T0 <= t < T1:
            v = dict(zip(head[1:], map(float, r[1:])))
            multi = sum(v[k] for k in head[1:] if k.endswith("pax") and k not in ("0 pax", "1 pax"))
            out.append((t, multi, v["1 pax"], v["0 pax"] + v["RELOCATE"], v["STAY"]))
    return out


class EdlFleet(Scene):
    def construct(self):
        prof = read_profile()
        vs = list(csv.DictReader(open(f"{RUN}/drt_vehicle_stats_shuttle_edl.csv"), delimiter=";"))[-1]
        empty_km = float(vs["emptyRatio"])
        nveh = int(vs["vehicles"])
        anim = json.load(open(f"{DATA}/edl_anim.json"))
        req = sorted([(r["request"], False) for r in anim["rides"]] + [(r["t"], True) for r in anim["rejected"]])
        stops = anim["stops"]

        title = T("Two minibuses through a day", 40, NAVY, BOLD).move_to([L, 3.5, 0], aligned_edge=LEFT)
        sub = T("Entre-deux-Lacs, main run, last iteration: what the minibuses are doing, 05:00 to 00:30", 21, GRAU)
        sub.next_to(title, DOWN, aligned_edge=LEFT, buff=0.12)
        self.add(title, sub)

        # ---- geometry
        xa0, xa1 = L + 1.0, R - 0.35

        def X(t):
            return xa0 + (t - T0) / (T1 - T0) * (xa1 - xa0)

        topA, hA = 2.75, 2.95
        topB, hB = topA - hA - 0.18, 1.55
        topC = topB - hB - 0.18
        hC = topC + 3.77
        self.add(card(L, topA, R - L, hA, "MINIBUSES IN USE"), card(L, topB, R - L, hB, "REQUESTS"))
        yb, bh = topA - hA + 0.3, 1.8  # band: one unit of height per minibus
        unit = bh / nveh
        self.add(Rectangle(width=xa1 - xa0, height=bh, fill_color=IDLE, fill_opacity=1, stroke_width=0)
                 .move_to([(xa0 + xa1) / 2, yb + bh / 2, 0]))
        for k in range(1, nveh + 1):
            y = yb + k * unit
            self.add(DashedLine([xa0, y, 0], [xa1, y, 0], color=EDGE, stroke_width=1.2, dash_length=0.08))
            self.add(T(str(k), 16, GRAU).move_to([xa0 - 0.2, y, 0]))
        self.add(T("0", 16, GRAU).move_to([xa0 - 0.2, yb, 0]))
        leg = VGroup()
        for col, lab in ((NAVY, "2 or more riders"), (ONE, "1 rider"), (EMPTY, "driving empty or relocating"),
                         (IDLE, "idle")):
            sw = Square(0.2, fill_color=col, fill_opacity=1, stroke_color=EDGE, stroke_width=1)
            leg.add(VGroup(sw, T(lab, 18, INK).next_to(sw, RIGHT, buff=0.12)))
        leg.arrange(RIGHT, buff=0.45).move_to([R - 0.3, topA - 0.3, 0], aligned_edge=RIGHT)
        self.add(leg)

        # requests: dots stacked per 15 minutes
        ybB = topB - hB + 0.42
        self.add(Line([xa0, ybB, 0], [xa1, ybB, 0], color=GRAU, stroke_width=1.2))
        for h in range(6, 25, 3):
            xx = X(h * 3600)
            self.add(Line([xx, ybB, 0], [xx, ybB - 0.07, 0], color=GRAU, stroke_width=1.2))
            self.add(T(f"{h:02d}:00", 15, GRAU).move_to([xx, ybB - 0.22, 0]))
        stack, req_pos = {}, []
        for t, rej in req:
            b = int((t - T0) // 900)
            k = stack.get(b, 0)
            stack[b] = k + 1
            req_pos.append((t, rej, np.array([X(T0 + (b + 0.5) * 900), ybB + 0.13 + 0.17 * k, 0])))

        # bottom: running shares (3 tiles) and the rejections card
        tw = (R - L - 0.18 * 3) * 0.66 / 3
        tiles = [("of the time idle", 3), ("of the time driving empty", 2), ("of the time with riders", (0, 1))]
        tile_x = [L + i * (tw + 0.18) for i in range(3)]
        for i, (lab, _) in enumerate(tiles):
            self.add(card(tile_x[i], topC, tw, hC))
            self.add(T(lab, 17, GRAU).move_to([tile_x[i] + 0.3, topC - hC + 0.35, 0],
                                                                     aligned_edge=LEFT))
        rx = tile_x[2] + tw + 0.18
        rw = R - rx
        self.add(card(rx, topC, rw, hC, "REJECTED"))
        km_note = T(f"{empty_km:.0%} of the kilometres are driven empty.", 14, GRAU, slant=ITALIC)
        km_note.move_to([L + 0.05, -3.9, 0], aligned_edge=LEFT)
        self.add(km_note)

        M = ValueTracker(T0)

        def band():
            g = VGroup()
            t = M.get_value()
            bins = [b for b in prof if b[0] < t]
            if not bins:
                return g
            cum = np.zeros(len(bins))
            for k, col in ((1, NAVY), (2, ONE), (3, EMPTY)):
                lo = cum.copy()
                cum = cum + np.array([b[k] for b in bins])
                up, dn = [], []
                for (tb, *_), c_lo, c_hi in zip(bins, lo, cum):
                    a, z = X(tb), X(min(tb + BIN, t))
                    up += [[a, yb + c_hi * unit, 0], [z, yb + c_hi * unit, 0]]
                    dn += [[a, yb + c_lo * unit, 0], [z, yb + c_lo * unit, 0]]
                g.add(Polygon(*up, *dn[::-1], fill_color=col, fill_opacity=1, stroke_width=0))
            xc = X(t)
            g.add(Line([xc, yb, 0], [xc, yb + bh + 0.1, 0], color=NAVY, stroke_width=2))
            g.add(T(hhmm(t), 18, NAVY, BOLD).move_to([xc, yb + bh + 0.2, 0]))
            return g

        def requests():
            g = VGroup()
            t = M.get_value()
            for tr, rej, p in req_pos:
                if tr > t:
                    break
                age = (t - tr) / ((T1 - T0) / DAY_S)
                s = 1 + 0.8 * max(0.0, 1 - age / 0.3)
                g.add(Cross(scale_factor=0.08 * s, stroke_color=ROT, stroke_width=5).move_to(p) if rej
                      else Dot(p, radius=0.065 * s, color=NAVY))
            return g

        def shares():
            g = VGroup()
            t = M.get_value()
            bins = [b for b in prof if b[0] < t]
            tot = sum(sum(b[1:]) * (min(b[0] + BIN, t) - b[0]) for b in bins) or 1
            sh = [sum(b[3 + 1] * (min(b[0] + BIN, t) - b[0]) for b in bins) / tot,
                  sum(b[3] * (min(b[0] + BIN, t) - b[0]) for b in bins) / tot,
                  sum((b[1] + b[2]) * (min(b[0] + BIN, t) - b[0]) for b in bins) / tot]
            cols = [GRAU, GRAU, NAVY]
            for i, v in enumerate(sh):
                g.add(T(f"{v:.0%}", 60, cols[i], BOLD).move_to([tile_x[i] + 0.3, topC - 0.62, 0], aligned_edge=LEFT))
            n_req = sum(1 for tr, _, _ in req_pos if tr <= t)
            n_rej = sum(1 for tr, rej, _ in req_pos if rej and tr <= t)
            g.add(T(f"{n_rej} of {n_req}", 40, ROT if n_rej else NAVY, BOLD)
                  .move_to([rx + 0.3, topC - 0.8, 0], aligned_edge=LEFT))
            return g

        dyn = [always_redraw(band), always_redraw(requests), always_redraw(shares)]
        self.add(*dyn)
        self.wait(0.6)
        self.play(M.animate.set_value(T1), run_time=DAY_S, rate_func=linear)
        for m in dyn:
            m.clear_updaters()
        self.wait(0.6)

        # ---- the evening rejections: where were the minibuses?
        evr = sorted([r for r in anim["rejected"] if r["t"] > 17 * 3600], key=lambda r: r["t"])
        ev = [r["t"] for r in evr]
        rides = anim["rides"]
        idle_km = []
        for v in sorted({r["vehicle"] for r in rides}):
            rv = [r for r in rides if r["vehicle"] == v]
            if any(r["pickup"] <= ev[0] < r["dropoff"] for r in rv):
                continue  # riders aboard
            last = max([r for r in rv if r["dropoff"] <= ev[0]], key=lambda r: r["dropoff"])
            idle_km.append(np.hypot(last["x1"] - evr[0]["x"], last["y1"] - evr[0]["y"]) / 1000)
        for t in ev:  # the profile must show one minibus idle at each of these rejections
            b = [p for p in prof if p[0] <= t < p[0] + BIN][0]
            assert b[4] >= 0.99 and len(idle_km) == 1, "the idle-minibus story does not hold for this run"
        s0 = min(stops, key=lambda s: (s["x"] - evr[0]["x"]) ** 2 + (s["y"] - evr[0]["y"]) ** 2)
        place = s0["village"] if s0["village"] != "hamlet" else s0["name"]

        a, z = X(min(ev) - 15 * 60), X(max(ev) + 15 * 60)
        y_hi, y_lo = yb + bh + 0.05, ybB - 0.05
        box = RoundedRectangle(corner_radius=0.08, width=z - a, height=y_hi - y_lo, stroke_color=ROT,
                               stroke_width=3).move_to([(a + z) / 2, (y_hi + y_lo) / 2, 0])
        count = dyn[2][-1]  # the "n of m" text of the last frame
        txt = VGroup(T(f"{hhmm(ev[0])} and {hhmm(ev[-1])}, {place}: {len(ev)} requests.", 16, INK),
                     T("One minibus had a rider aboard, the", 16, INK),
                     T(f"other stood idle {min(idle_km):.0f} km away: too far to", 16, INK),
                     T("arrive within the 15-min maximum wait.", 16, INK)).arrange(DOWN, aligned_edge=LEFT, buff=0.07)
        txt.move_to([rx + 0.3, topC - hC + 0.22, 0], aligned_edge=DL)
        self.play(Create(box), count.animate.scale(0.55).move_to([R - 0.3, topC - 0.3, 0], aligned_edge=RIGHT),
                  run_time=0.9)
        self.play(FadeIn(txt, shift=0.1 * UP), run_time=0.8)
        self.wait(3.5)
