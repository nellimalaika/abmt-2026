"""Copy of the group deck with three new slides (literature, wait clip, fleet clip), a hook line on slide 2,
one sentence on slide 10, renumbered slide numbers and every Morph parking copy rebuilt from the visible
original. Input and output stay in the scratchpad; the original deck is not touched."""
import copy

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

S = "/mnt/c/Users/hatim/AppData/Local/Temp/claude/s/265772207606/scratchpad/deck"
SRC, OUT = S + "/ABMT_Gruppe1_Praesentation.pptx", S + "/deck_raw.pptx"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
NS = {"a": A, "p": P, "mc": MC}
SHIFT = 12701016  # 13.89 in, as in the deck
NAVY, GRAU, ORANGE, PETROL = "1F497D", "595959", "B4530C", "14919B"

prs = Presentation(SRC)
W, H = prs.slide_width, prs.slide_height
orig = list(prs.slides)
NOTES = {}


def name(el):
    return el.find(".//p:cNvPr", NS).get("name")


def side(sh):
    if sh.left is None:
        return "?"
    if sh.left + sh.width <= 0:
        return "L"
    if sh.left >= W:
        return "R"
    if sh.top >= H or sh.top + sh.height <= 0:
        return "V"
    return "ON"


def tree(slide):
    return slide.shapes._spTree


def next_id(slide):
    return max(int(c.get("id")) for c in tree(slide).iter("{%s}cNvPr" % P)) + 1


def add_el(slide, el, front=False):
    el = copy.deepcopy(el)
    el.find(".//p:cNvPr", NS).set("id", str(next_id(slide)))
    for x in list(el.iter("{%s}stCxn" % A, "{%s}endCxn" % A)):
        x.getparent().remove(x)
    t = tree(slide)
    if front:
        t.insert(2, el)
    else:
        t.append(el)
    return el


def set_text(el, text):
    ps = el.findall(".//a:p", NS)
    first = ps[0]
    runs = first.findall("a:r", NS)
    for x in runs[1:] + first.findall("a:br", NS) + first.findall("a:fld", NS):
        first.remove(x)
    runs[0].find("a:t", NS).text = text
    for q in ps[1:]:
        q.getparent().remove(q)


def by_name(slide, n):
    for sh in slide.shapes:
        if sh.name == n:
            return sh
    raise KeyError(n)


def new_slide(after_slide):
    s = prs.slides.add_slide(orig[1].slide_layout)
    for ph in list(s.placeholders):
        ph._element.getparent().remove(ph._element)
    s._element.find("p:cSld", NS).insert(0, copy.deepcopy(orig[1]._element.find("p:cSld/p:bg", NS)))
    s._element.append(copy.deepcopy(orig[1]._element.find("mc:AlternateContent", NS)))
    lst = prs.slides._sldIdLst
    el = list(lst)[-1]
    lst.remove(el)
    for i, x in enumerate(lst):
        if prs.part.related_part(x.rId) is after_slide.part:
            lst.insert(i + 1, el)
            return s
    raise RuntimeError("slide not found")


print("slide 8 card:", by_name(orig[7], "!!c7_txt").text_frame.text.replace("\n", " | "))
print("slide 3 r3b_l0:", by_name(orig[2], "!!r3b_l0").text_frame.text)
had_title_parked = "!!t_main" in [sh.name for sh in orig[1].shapes]
print("slide 2 parks the title slide:", had_title_parked)

# ---------- new slide L: literature (built from slide 3's two cards)
L = new_slide(orig[1])
ren = {"!!T3": "!!TL", "!!c3a": "!!cLa", "!!c3b": "!!cLb", "!!r3a": "!!rLa", "!!r3b": "!!rLb", "!!f3": "!!fL"}
for sh in orig[2].shapes:
    if side(sh) != "ON":
        continue
    el = add_el(L, sh._element)
    n = name(el)
    for k, v in ren.items():
        if n.startswith(k):
            el.find(".//p:cNvPr", NS).set("name", v + n[len(k):])
    for c in el.iter("{%s}srgbClr" % A):
        if c.get("val") in (ORANGE, PETROL):
            c.set("val", NAVY)
TXT = {
    "!!TL": "On-demand shuttles: what works",
    "!!cLa_htxt": "What real services show",
    "!!rLa_v0": "600 m", "!!rLa_l0": "to a stop reached nearly everyone in Colditz; door to door: twice the fleet for 4% more riders",
    "!!rLa_v1": "feeder", "!!rLa_l1": "Rural services from anywhere to anywhere tend to fail; feeders to main lines last",
    "!!rLa_v2": "≈ 10", "!!rLa_l2": "requests a day per 1,000 residents: EBuxi (BE) 9–12, Kelheim (D) 9.4",
    "!!cLb_htxt": "Our two shuttles",
    "!!rLb_v0": "500 m", "!!rLb_l0": "Pick-up and drop-off at stops only; in the Entre-deux-Lacs 99% live within 500 m of one",
    "!!rLb_v1": "+ train", "!!rLb_l1": "A trip can combine shuttle and train: three stations in the Entre-deux-Lacs, one in Le Locle",
    "!!rLb_v2": "−2.25", "!!rLb_l2": "shuttle constant that brings our model to this demand (next slide)",
    "!!fL": "Sources: Viergutz & Schmidt (2019), Colditz; Currie & Fournier (2020); EBuxi annual report 2019/20; Schlenther & Nagel (2025), Kelheim",
}
for sh in L.shapes:
    if sh.name in TXT:
        set_text(sh._element, TXT[sh.name])
NOTES["!!TL"] = (
    "What real services tell us. Colditz: stops within 600 m reached nearly everyone; door to door needed twice "
    "the fleet for 4% more riders (Viergutz & Schmidt 2019). Rural services that run from anywhere to anywhere tend "
    "to fail; feeders to the main lines survive (Currie & Fournier 2020). Demand is small: about 10 requests a day "
    "per 1,000 residents (EBuxi 9-12; Kelheim 9.4, Schlenther & Nagel 2025). Our shuttles follow these lessons: "
    "stops, connections to the train, and a constant calibrated to that demand.")

# ---------- video slides
VID = {}
GEO = (0, 0, W, H)


def video_slide(after, tname, title, vname, clip, notes):
    s = new_slide(after)
    add_el(s, by_name(orig[2], "!!sldnum")._element)  # below the video: hidden
    poster = S + "/media/%s_poster.png" % clip
    pic = s.shapes.add_movie(S + "/media/%s_deck.mp4" % clip, *GEO, poster_frame_image=poster, mime_type="video/mp4")
    pic.name = vname
    t = add_el(s, by_name(orig[2], "!!T3")._element)  # on top of the video
    t.find(".//p:cNvPr", NS).set("name", tname)
    set_text(t, title)
    VID[vname] = (poster,) + GEO
    NOTES[tname] = notes
    return s


video_slide(orig[6], "!!TW", "Fill: the stop is near, the bus is not", "!!vW", "wait",
            "Click to play (22 s). Each dot is one of the 28 existing stops, coloured by the wait until the next "
            "departure, bus or train, any direction. At midday most stops have a departure within the hour. From "
            "about 19:00, 16 of the 26 bus stops have nothing until the next morning; at 21:00, 25 of 28 wait over "
            "an hour. Second part: with the shuttle every stop, plus 5 new ones, waits at most 15 min from 05:00 "
            "to 00:30.")
video_slide(orig[10], "!!TF", "Backup: two minibuses through a day", "!!vF", "fleet",
            "Click to play (20 s). Main run, 05:00-00:30: the two minibuses stand idle 65% of the time, drive "
            "empty or relocate 21% and carry riders 14%; 55% of the kilometres are driven empty. Three requests "
            "are rejected: 08:22, and 18:21 and 18:24 at the same stop in Cornaux. At 18:21 one minibus had a rider "
            "aboard and the other stood idle 6 km away, too far for the 15-min maximum wait. Rejections come from "
            "distance, not from the size of the fleet.")

# ---------- slide 2: hook line under the map
tb = orig[1].shapes.add_textbox(Inches(0.83), Inches(6.30), Inches(7.50), Inches(0.50))
tb.name = "!!h2"
tf = tb.text_frame
tf.word_wrap = True
tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
for i, (lead, col, rest) in enumerate([
        ("Too many buses: ", ORANGE, "18% of the vehicle-hours carry 3% of the passenger-km"),
        ("Too few buses: ", PETROL, "16,540 residents (12%) have no official quality class at home")]):
    para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    for txt, c, b in ((lead, col, True), (rest, GRAU, False)):
        r = para.add_run()
        r.text = txt
        r.font.name, r.font.size, r.font.bold = "Cambria", Pt(13), b
        r.font.color.rgb = RGBColor.from_string(c)

# ---------- slide 10: idle share in the cost card
c10 = by_name(orig[9], "!!c10b_txt")
done = False
for para in c10.text_frame.paragraphs:
    if "29 per served ride" in "".join(r.text for r in para.runs):
        last = para.runs[-1]._r
        nr = copy.deepcopy(last)
        nr.find("a:t", NS).text = " Its two minibuses stand idle 65% of the time."
        last.addnext(nr)
        done = True
assert done, "slide 10 sentence not found"

# ---------- rebuild Morph parking
slides = list(prs.slides)
on = [[(sh.name, copy.deepcopy(sh._element)) for sh in s.shapes if sh.name.startswith("!!") and side(sh) == "ON"]
      for s in slides]
removed = added = 0
for i, s in enumerate(slides[1:], 1):
    for sh in list(s.shapes):
        sd = side(sh)
        if sh.name.startswith("!!") and sd in ("L", "R"):
            sh._element.getparent().remove(sh._element)
            removed += 1
        elif sd == "V":
            print("vertical parking kept:", i + 1, sh.name)
for i, s in enumerate(slides[1:], 1):
    here = {n for n, _ in on[i]}
    for j in (i - 1, i + 1):
        if j < 0 or j >= len(slides) or (j == 0 and not had_title_parked):
            continue
        for n, el in on[j]:
            if n in here:
                continue
            if n in VID:
                poster, l, t, w, h = VID[n]
                pp = s.shapes.add_picture(poster, l + (j - i) * SHIFT, t, w, h)
                pp.name = n
                tree(s).remove(pp._element)
                tree(s).insert(2, pp._element)
            else:
                e = add_el(s, el, front=True)
                off = e.find(".//a:off", NS)
                off.set("x", str(int(off.get("x")) + (j - i) * SHIFT))
            added += 1
print("parking: removed", removed, "added", added)

for i, s in enumerate(slides):
    for sh in s.shapes:
        if sh.name == "!!sldnum":
            set_text(sh._element, str(i + 1))
from pptx.enum.shapes import PP_PLACEHOLDER
src_body = orig[1].notes_slide.notes_placeholder
for s in slides:
    tn = [sh.name for sh in s.shapes if sh.name in NOTES and side(sh) == "ON"]
    if tn:
        ns = s.notes_slide
        if ns.notes_placeholder is None:
            ns.shapes._spTree.append(copy.deepcopy(src_body._element))
        ns.notes_text_frame.text = NOTES[tn[0]]
        print("notes on slide", slides.index(s) + 1)
prs.save(OUT)
import json
json.dump(NOTES, open(S + "/notes.json", "w", encoding="utf8"), ensure_ascii=False)
print("saved", OUT, len(slides), "slides")
