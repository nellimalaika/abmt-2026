"""Manim scene: where the 263 trips of line 342's midday runs went (slide 7, presentation of 15 December 2026).

One dot per trip that used a removed run of line 342 (09:00-15:00) in the reference. The dots leave the line,
land in the mode the same trip uses in the main run, then take the colour of the change in door-to-door time
(faster / same / slower by 2 min or more). Counts only, read from the main run's winners/losers table:

  WL=combined/results/main_e2_l2_w/winners_losers/winners_losers.csv \
    manim -r 1920,1080 --fps 30 presentation/lelocle_trips_scene.py LeLocleTrips
"""
import csv, os, random
import numpy as np
from manim import *

WL = os.environ.get("WL", "combined/results/main_e2_l2_w/winners_losers/winners_losers.csv")
RUN = os.environ.get("RUN", "comb_c-2.25_e2_l2_w")

PAPER, CARD, EDGE, SHADOW = (ManimColor(c) for c in ("#EFEDE3", "#F8F7F2", "#D8D3C6", "#E2DED3"))
INK, GRAU, NAVY = ManimColor("#23272F"), ManimColor("#595959"), ManimColor("#1F497D")
GRN, SAME, ROT = ManimColor("#4F7F2A"), ManimColor("#ABA79C"), ManimColor("#C0504D")
FONT = "Caladea"
config.background_color = PAPER

# subgroups of the "lost their bus" group, merged into the boxes shown
BOXES = [("other bus lines", ["PT, other lines"]),
         ("car or lift", ["car_passenger", "car"]),
         ("walk", ["walk"]),
         ("shuttle", ["shuttle only", "shuttle + train"]),
         ("line 342, later run", ["PT, still on line 342 (a run not removed)"])]


def read_boxes():
    rows = {}
    with open(WL, newline="") as f:
        for r in csv.DictReader(f):
            if r["run"] == RUN and r["service"] == "lelocle" and r["group"] == "lost their bus":
                rows[r["subgroup"]] = r
    out = []
    for label, subs in BOXES:
        n = {k: sum(int(float(rows[s][k])) for s in subs) for k in ("trips", "faster", "same", "slower")}
        n["mean"] = sum(float(rows[s]["mean_change_min"]) * int(float(rows[s]["trips"])) for s in subs) / n["trips"]
        out.append((label, n))
    total = rows["all"]
    assert sum(n["trips"] for _, n in out) == int(float(total["trips"])), "boxes do not add up to the group"
    return out, {k: int(float(total[k])) for k in ("trips", "faster", "same", "slower", "not_completed")}


def card(x0, top, w, h, stroke=EDGE, sw=1.5):
    r = RoundedRectangle(corner_radius=0.16, width=w, height=h, fill_color=CARD, fill_opacity=1,
                         stroke_color=stroke, stroke_width=sw).move_to([x0 + w / 2, top - h / 2, 0])
    sh = r.copy().set_fill(SHADOW, 1).set_stroke(width=0).shift([0.04, -0.05, 0])
    return VGroup(sh, r)


def T(s, size, color=INK, weight=NORMAL, slant=NORMAL):
    return Text(s, font=FONT, font_size=size, color=color, weight=weight, slant=slant)


class LeLocleTrips(Scene):
    def construct(self):
        boxes, total = read_boxes()
        n = total["trips"]
        L = -config.frame_width / 2 + 0.45
        R = config.frame_width / 2 - 0.45

        title = T(f"Where the {n} midday trips went", 40, NAVY, BOLD).move_to([L, 3.5, 0], aligned_edge=LEFT)
        sub = T("Le Locle: line 342's runs from 09:00 to 15:00 replaced by 2 shuttles", 21, GRAU)
        sub.next_to(title, DOWN, aligned_edge=LEFT, buff=0.12)
        note = T("Main run, last iteration, each trip compared with the same trip in the reference. "
                 "Faster or slower: door-to-door time changes by 2 min or more.", 14, GRAU, slant=ITALIC)
        note.move_to([L, -3.88, 0], aligned_edge=LEFT)

        # ---- left card: the line and its trips
        lw, top, bottom = 4.4, 2.6, -3.62
        left = card(L, top, lw, top - bottom)
        head = T("LINE 342, 72 MIDDAY RUNS", 18, GRAU, BOLD).move_to([L + 0.3, top - 0.32, 0], aligned_edge=LEFT)
        cols, sp, r = 19, 0.2, 0.068
        rows = int(np.ceil(n / cols))
        gx0 = L + lw / 2 - (cols - 1) * sp / 2
        gy0 = (top + bottom) / 2 - 0.05 + (rows - 1) * sp / 2
        src = [np.array([gx0 + (i % cols) * sp, gy0 - (i // cols) * sp, 0]) for i in range(n)]
        cap = T(f"{n} trips", 26, NAVY, BOLD).move_to([L + lw / 2, gy0 - rows * sp - 0.25, 0])
        random.seed(342)
        order = list(range(n))
        random.shuffle(order)  # dots leave from all over the grid
        dots = [Dot(src[order[i]], radius=r, color=NAVY) for i in range(n)]

        self.add(title, sub, note, left, head, *dots, cap)
        self.wait(0.6)

        # ---- the runs are removed
        strike = Line(head.get_left() + LEFT * 0.05, head.get_right() + RIGHT * 0.05, color=ROT, stroke_width=3)
        repl = T("replaced by 2 shuttles", 20, ROT).next_to(head, DOWN, aligned_edge=LEFT, buff=0.14)
        self.play(Create(strike), FadeIn(repl, shift=0.1 * DOWN), run_time=0.9)
        self.wait(0.5)

        # ---- right column: one card per new mode
        x0 = L + lw + 0.4
        w = R - x0
        lab_w, dsp, gap = 3.2, 0.165, 0.14
        per_row = 20  # the shuttle's 20 trips fill exactly one row
        nrows = [int(np.ceil(c["trips"] / per_row)) for _, c in boxes]
        hs = [0.3 + nr * dsp + 0.12 for nr in nrows]
        extra = (top - bottom - gap * (len(boxes) - 1) - sum(hs)) / len(boxes)  # fill the column's height
        cards, labels, targets, cats, means = [], [], [], [], []
        y = top
        for (label, c), nr, h0 in zip(boxes, nrows, hs):
            h = h0 + extra
            cards.append(card(x0, y, w, h))
            yl = y - h / 2 + (nr - 1) * dsp / 2  # first row of dots; content centred in the card
            lab = T(label, 22, INK).move_to([x0 + 0.3, yl, 0], aligned_edge=LEFT)
            num = T(str(c["trips"]), 24, NAVY, BOLD).move_to([x0 + lab_w - 0.1, yl, 0], aligned_edge=RIGHT)
            labels.append((lab, num))
            dx0 = x0 + lab_w + 0.15
            targets.append([np.array([dx0 + (k % per_row) * dsp, yl - (k // per_row) * dsp, 0])
                            for k in range(c["trips"])])
            cats.append([GRN] * c["faster"] + [SAME] * c["same"] + [ROT] * c["slower"])
            sign = "+" if c["mean"] >= 0 else "−"
            means.append(T(f"mean {sign}{abs(c['mean']):.0f} min", 19, GRAU)
                         .move_to([R - 0.25, y - h / 2, 0], aligned_edge=RIGHT))
            y -= h + gap

        self.play(LaggedStart(*[FadeIn(cg, shift=0.15 * LEFT) for cg in cards], lag_ratio=0.12),
                  LaggedStart(*[FadeIn(lab, shift=0.15 * LEFT) for lab, _ in labels], lag_ratio=0.12), run_time=1.0)

        k = 0
        for b, (label, c) in enumerate(boxes):
            group = dots[k:k + c["trips"]]
            rt = 1.0 + 0.6 * min(1.0, c["trips"] / 100)
            self.play(LaggedStart(*[d.animate(path_arc=-0.6).move_to(p) for d, p in zip(group, targets[b])],
                                  lag_ratio=min(0.9 / max(len(group), 1), 0.08)),
                      FadeIn(labels[b][1], scale=1.3), run_time=rt)
            k += c["trips"]
        self.play(FadeOut(cap), run_time=0.4)
        self.wait(0.6)

        # ---- colour by the change in travel time
        all_cols = [col for cs in cats for col in cs]
        self.play(LaggedStart(*[d.animate.set_color(col) for d, col in zip(dots, all_cols)], lag_ratio=0.004),
                  LaggedStart(*[FadeIn(m) for m in means], lag_ratio=0.15), run_time=1.8)
        self.wait(0.6)

        # ---- summary in the left card
        self.play(FadeOut(head), FadeOut(strike), FadeOut(repl), run_time=0.4)
        tiles = [(total["faster"], "faster", GRN), (total["same"], "about the same", SAME),
                 (total["slower"], "slower", ROT), (total["not_completed"], "stranded", NAVY)]
        summ = []
        for i, (v, lab, col) in enumerate(tiles):
            yy = top - 0.8 - i * (top - bottom - 1.3) / 3
            big = T(str(v), 64, col, BOLD).move_to([L + 0.35, yy, 0], aligned_edge=LEFT)
            small = T(lab, 24, INK).next_to(big, RIGHT, buff=0.3).align_to(big, DOWN).shift(UP * 0.06)
            summ.append(VGroup(big, small))
        self.play(LaggedStart(*[FadeIn(s, shift=0.2 * RIGHT) for s in summ], lag_ratio=0.25), run_time=1.6)

        # ---- the shuttle's share
        sh_card = cards[3][1]
        self.play(sh_card.animate.set_stroke(NAVY, 3.5),
                  Indicate(labels[3][1], color=NAVY, scale_factor=1.3), run_time=0.9)
        self.wait(2.5)
