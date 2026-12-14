// ABMT 2026, group 1: presentation of 15 December 2026 in the "Übungsstunde" style (NumCS decks):
// paper background, navy Cambria titles, every object named "!!..." and morph "camera pan" between slides.
// Numbers: main run comb_c-2.25_e2_l2_w (2 + 2 vehicles) and the analyses in abmt-2026/assignment3_analysis.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const geo = JSON.parse(fs.readFileSync(__dirname + "/geo.json", "utf8"));

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.author = "Nelli Reiff, Hatim Abdel Ghaffar";
pres.title = "On-demand shuttles in Neuchâtel";

const C = { bg: "EFEDE3", navy: "1F497D", ink: "23272F", grey: "595959", lgrey: "8C8C8C", red: "C0504D",
  orange: "B4530C", green: "4F7F2A", petrol: "14919B", card: "E3E7EE", cream: "F7F5EE", tile: "F8F6EF",
  tileLine: "E4E0D2", grid: "DAD5C8", soft: "CFC9B8", blue2: "4F81BD", map: "E6E2D6" };
const F = "Cambria";
const DX = 13.89;                // camera pan: neighbouring slides' objects lie one slide width to the side
const LL = C.orange, EDL = C.petrol; // semantic colours: Le Locle (replace) orange, Entre-deux-Lacs (fill) petrol

// ---------- object descriptors ----------
const T = (n, text, x, y, w, h, o = {}) => ({ n, k: "text", text, o: Object.assign({ x, y, w, h, fontFace: F, fontSize: 20, color: C.ink, valign: "top" }, o) });
const S = (n, shape, x, y, w, h, o = {}) => ({ n, k: "shape", shape, o: Object.assign({ x, y, w, h }, o) });
const P = (n, pts, closed, o = {}) => ({ n, k: "poly", pts, closed, o });
const title = (i, text) => T(`!!T${i}`, text, 0.57, 0.64, 12.22, 0.78, { fontSize: 36, bold: true, color: C.navy });
const rect = (n, x, y, w, h, fill, o = {}) => S(n, "ROUNDED_RECTANGLE", x, y, w, h, Object.assign({ fill: { color: fill }, line: { type: "none" }, rectRadius: 0.1 }, o));
const dot = (n, x, y, d, fill, o = {}) => S(n, "OVAL", x - d / 2, y - d / 2, d, d, Object.assign({ fill: { color: fill }, line: { color: "FFFFFF", width: 1 } }, o));
const hline = (n, x, y, w, color, width = 1, o = {}) => S(n, "LINE", x, y, w, 0, { line: Object.assign({ color, width }, o) });
const vline = (n, x, y, h, color, width = 1, o = {}) => S(n, "LINE", x, y, 0, h, { line: Object.assign({ color, width }, o) });
const foot = (n, text) => T(n, text, 0.83, 6.62, 7.6, 0.4, { fontSize: 13, color: C.lgrey });

function card(p, x, y, w, h, head, headColor, body, bodyOpts = {}) {
  return [
    rect(`${p}_body`, x, y, w, h, C.card),
    S(`${p}_head`, "ROUND_2_SAME_RECTANGLE", x, y, w, 0.5, { fill: { color: headColor }, line: { type: "none" } }),
    T(`${p}_htxt`, head, x + 0.25, y, w - 0.5, 0.5, { fontSize: 18, bold: true, color: "FFFFFF", valign: "middle" }),
    T(`${p}_txt`, body, x + 0.28, y + 0.7, w - 0.56, h - 0.85, Object.assign({ fontSize: 18 }, bodyOpts)),
  ];
}
function stat(p, x, y, w, value, label, color) {
  return [
    T(`${p}_v`, value, x, y, w, 0.62, { fontSize: 32, bold: true, color }),
    T(`${p}_l`, label, x, y + 0.64, w, 0.5, { fontSize: 15, color: C.grey }),
  ];
}
const bullets = (items, o = {}) => items.map((t, i) => ({ text: t, options: Object.assign({ bullet: { indent: 18 }, paraSpaceAfter: 10, breakLine: i < items.length - 1 }, o) }));

// ---------- maps ----------
function projector(xs, ys, box, pad) {
  const x0 = Math.min(...xs) - pad, x1 = Math.max(...xs) + pad, y0 = Math.min(...ys) - pad, y1 = Math.max(...ys) + pad;
  const s = Math.min(box.w / (x1 - x0), box.h / (y1 - y0));
  const ox = box.x + (box.w - s * (x1 - x0)) / 2, oy = box.y + (box.h - s * (y1 - y0)) / 2;
  return { f: (x, y) => [ox + s * (x - x0), oy + s * (y1 - y)], w: s * (x1 - x0), h: s * (y1 - y0), ox, oy };
}

// ---------- frames ----------
const frames = [];
const add = (objs, notes, extra = {}) => frames.push(Object.assign({ objs: objs.flat(Infinity), notes }, extra));

// 1 Title (no morph)
add([
  T("!!t_main", "On-demand shuttles in Neuchâtel", 0.9, 2.45, 11.53, 0.95, { fontFace: "EB Garamond", fontSize: 50, bold: true, color: C.navy, align: "center" }),
  T("!!t_sub", "Replace a weak bus · fill a gap in service", 0.9, 3.45, 11.53, 0.6, { fontFace: "EB Garamond", fontSize: 26, italic: true, color: C.navy, align: "center" }),
  T("!!t_who", [{ text: "ABMT 2026 – Group 1 – 15.12.2026", options: { breakLine: true } }, { text: "Nelli Reiff & Hatim Abdel Ghaffar" }],
    2.14, 4.45, 9.06, 1.21, { fontFace: "EB Garamond", fontSize: 24, bold: true, color: C.blue2, align: "center" }),
], "Title. Topic 2 of the course, on-demand versus public transport, in the canton of Neuchâtel.", { noMorph: true });

// 2 Task and region
{
  const box = { x: 0.83, y: 1.65, w: 6.1, h: 4.75 };
  const ring = geo.canton[0];
  const pj = projector(ring.map(p => p[0]), ring.map(p => p[1]), box, 800);
  const pts = ring.map(p => pj.f(p[0], p[1]));
  const ll = pj.f(2547490, 1211640), edl = pj.f(2569800, 1211180);
  const ne = pj.f(...geo.stations["Neuchâtel"]), cdf = pj.f(...geo.stations["La Chaux-de-Fonds"]);
  add([
    title(2, "Task and region"),
    P("!!m2_canton", pts, true, { fill: { color: C.map }, line: { color: C.soft, width: 1 } }),
    dot("!!m2_ne", ne[0], ne[1], 0.13, C.grey), T("!!m2_ne_l", "Neuchâtel", ne[0] - 1.45, ne[1] - 0.15, 1.3, 0.3, { fontSize: 13, color: C.grey, align: "right" }),
    dot("!!m2_cdf", cdf[0], cdf[1], 0.13, C.grey), T("!!m2_cdf_l", "La Chaux-de-Fonds", cdf[0] - 0.2, cdf[1] - 0.38, 2.0, 0.3, { fontSize: 13, color: C.grey }),
    dot("!!m2_ll", ll[0], ll[1], 0.5, LL, { line: { color: "FFFFFF", width: 1.5 } }),
    T("!!m2_ll_n", "1", ll[0] - 0.25, ll[1] - 0.25, 0.5, 0.5, { fontSize: 18, bold: true, color: "FFFFFF", align: "center", valign: "middle" }),
    T("!!m2_ll_l", "Le Locle", ll[0] - 0.8, ll[1] + 0.3, 1.6, 0.32, { fontSize: 14, bold: true, color: LL, align: "center" }),
    dot("!!m2_edl", edl[0], edl[1], 1.15, EDL, { fill: { color: EDL, transparency: 55 }, line: { color: EDL, width: 1.5 } }),
    dot("!!m2_edl_c", edl[0], edl[1], 0.5, EDL, { line: { color: "FFFFFF", width: 1.5 } }),
    T("!!m2_edl_n", "2", edl[0] - 0.25, edl[1] - 0.25, 0.5, 0.5, { fontSize: 18, bold: true, color: "FFFFFF", align: "center", valign: "middle" }),
    card("!!c2a", 7.3, 1.65, 5.2, 1.75, "1  Replace a weak bus", LL, "Line 342 in Le Locle carries few passengers from 09:00 to 15:00. A shuttle takes over these hours.", { fontSize: 17 }),
    card("!!c2b", 7.3, 3.6, 5.2, 1.75, "2  Fill a gap in service", EDL, "Villages in the Entre-deux-Lacs with a bus less than hourly. A shuttle serves them all day.", { fontSize: 17 }),
    T("!!q2", "Can the money saved by replacing pay for filling?", 7.3, 5.55, 5.2, 0.8, { fontSize: 22, bold: true, italic: true, color: C.red }),
  ], "Course topic: on-demand versus public transport. Region: canton of Neuchâtel, eqasim scenario. Two approaches in one model: replace a weak bus (Le Locle) and fill a gap (Entre-deux-Lacs). The guiding question ties them together.");
}

// 3 How we chose the two places
{
  const rowL = [["5.9", "boardings per run over the day (961 on 163 runs)"], ["2.6", "boardings per run from 09:00 to 12:00"], ["20%", "of its boardings have another line within 20 min"]];
  const rowR = [["4,530", "of 8,390 residents in the area have no official quality class"], ["5 of 28", "stops served at least hourly"], ["90%", "already live within 500 m of a stop: the gap is frequency"]];
  const rows = (p, x, data, color) => data.map(([v, l], i) => [
    T(`${p}_v${i}`, v, x + 0.28, 2.5 + i * 1.18, 1.75, 0.6, { fontSize: 28, bold: true, color }),
    T(`${p}_l${i}`, l, x + 2.1, 2.55 + i * 1.18, 3.2, 0.9, { fontSize: 16, color: C.ink }),
  ]);
  add([
    title(3, "How we chose the two places"),
    card("!!c3a", 0.83, 1.75, 5.56, 4.6, "Line screening → line 342, Le Locle", LL, ""),
    rows("!!r3a", 0.83, rowL, LL),
    card("!!c3b", 6.94, 1.75, 5.56, 4.6, "Gap analysis → Entre-deux-Lacs", EDL, ""),
    rows("!!r3b", 6.94, rowR, EDL),
    foot("!!f3", "Sources: reference run of the Neuchâtel scenario; ARE ÖV-Güteklassen 2026"),
  ], "Left, Nelli: screening of all bus lines by boardings per run; line 342 is weak in the off-peak and has few alternatives. Right, Hatim: gap analysis with the official ARE quality classes; about 4,200 residents in the Entre-deux-Lacs have none. Most already live near a stop, so the problem is how often the bus runs.");
}

// 4 The model
{
  const tiles = [
    ["01", "Population", "Neuchâtel eqasim scenario: 10% sample, each person cloned ten times"],
    ["02", "Mode choice", "car, car passenger, PT, bike, walk, plus shuttle alone or shuttle + train"],
    ["03", "Simulation", "MATSim, 60 iterations; shuttles with 8 seats, pooled rides, PT fare"],
    ["04", "Comparison", "the same persons and trips in a reference run without shuttles"],
  ];
  const objs = [title(4, "The model in one slide")];
  tiles.forEach(([num, head, body], i) => {
    const x = 0.83 + i * 3.17, y = 1.75;
    objs.push(rect(`!!k4_${i}`, x, y, 2.17, 2.97, C.tile, { line: { color: C.tileLine, width: 0.75 } }),
      dot(`!!k4_${i}_c`, x + 0.58, y + 0.58, 0.66, C.navy, { line: { type: "none" } }),
      T(`!!k4_${i}_n`, num, x + 0.25, y + 0.25, 0.66, 0.66, { fontSize: 19, bold: true, color: "FFFFFF", align: "center", valign: "middle" }),
      T(`!!k4_${i}_h`, head, x + 0.25, y + 1.1, 1.8, 0.4, { fontSize: 17, bold: true, color: C.navy }),
      T(`!!k4_${i}_b`, body, x + 0.25, y + 1.55, 1.75, 1.35, { fontSize: 14, color: C.grey }));
    if (i < 3) objs.push(S(`!!k4_${i}_a`, "LINE", x + 2.32, y + 1.48, 0.7, 0, { line: { color: C.grey, width: 1.5, endArrowType: "triangle" } }));
  });
  objs.push(rect("!!b4", 0.83, 5.15, 11.67, 0.95, C.navy),
    T("!!b4_t", [{ text: "Shuttle constant −2.25: ", options: { bold: true } },
      { text: "calibrated so that demand matches real services, about 10 requests a day per 1,000 residents (EBuxi 9–12, Kelheim 9.4)" }],
      1.08, 5.15, 11.2, 0.95, { fontSize: 17, color: "FFFFFF", valign: "middle" }),
    foot("!!f4", "Scenario: Dib et al. (2026). References: EBuxi (BE), DRT Kelheim (DE)"));
  add(objs, "MATSim simulates every person's day; eqasim's mode choice decides between car, car passenger, PT, bike, walk and our two shuttle modes. We clone the 10% sample ten times so that the shuttle sees full demand. Every result compares the same trips with a reference run. The shuttle constant is the one number we set ourselves: it brings demand to the level of real services.");
}

// 5 Replace: design
{
  const box = { x: 0.83, y: 1.65, w: 5.9, h: 4.65 };
  const xs = geo.ll.map(p => p.x).concat(geo.line342.map(p => p.x), [geo.stations["Le Locle"][0]]);
  const ys = geo.ll.map(p => p.y).concat(geo.line342.map(p => p.y), [geo.stations["Le Locle"][1]]);
  const pj = projector(xs, ys, box, 160);
  const st = pj.f(...geo.stations["Le Locle"]);
  const objs = [title(5, "Replace: line 342 in Le Locle"),
    rect("!!m5_bg", pj.ox, pj.oy, pj.w, pj.h, C.cream, { line: { color: C.grid, width: 0.75 } }),
    P("!!m5_line", geo.line342.map(p => pj.f(p.x, p.y)), false, { line: { color: C.navy, width: 2.5 } })];
  geo.line342.forEach((p, i) => { const [x, y] = pj.f(p.x, p.y); objs.push(dot(`!!m5_ls${i}`, x, y, 0.11, C.navy, { line: { type: "none" } })); });
  geo.ll.forEach((p, i) => { const [x, y] = pj.f(p.x, p.y); objs.push(dot(`!!m5_s${i}`, x, y, 0.17, LL)); });
  objs.push(S("!!m5_st", "RECTANGLE", st[0] - 0.13, st[1] - 0.13, 0.26, 0.26, { fill: { color: C.ink }, line: { color: "FFFFFF", width: 1 } }),
    T("!!m5_st_l", "Le Locle station", st[0] + 0.2, st[1] - 0.17, 1.8, 0.32, { fontSize: 14, bold: true, color: C.ink }),
    T("!!m5_leg", [{ text: "—— ", options: { color: C.navy, bold: true } }, { text: "line 342 (stops joined)   " },
      { text: "● ", options: { color: LL } }, { text: "shuttle stop   " }, { text: "■ ", options: { color: C.ink } }, { text: "station" }],
      0.83, 6.38, 6.5, 0.32, { fontSize: 13, color: C.grey }),
    card("!!c5", 7.2, 1.65, 5.3, 4.65, "The shuttle in Le Locle", LL, bullets([
      "72 of 163 daily runs removed, 09:00–15:00",
      "26 shuttle stops across the town",
      "2 minibuses with 8 seats",
      "Wait at most 10 min",
      "Shuttle alone, or shuttle + train at the station",
      "Normal public transport fare",
    ]), { fontSize: 17 }));
  add(objs, "Nelli's case. From 09:00 to 15:00 the 72 runs of line 342 are removed and a shuttle with two minibuses serves 26 stops, more than the line had. The service promise: at most 10 minutes wait. The shuttle can also be combined with the train at Le Locle station.");
}

// 6 Replace: results (two steps)
{
  const rows = [
    ["Other bus lines", 9, 35, 70], ["Car passenger", 71, 0, 0], ["Car", 25, 0, 0],
    ["Walk", 16, 7, 3], ["Shuttle (alone or + train)", 11, 5, 4], ["Line 342 after 15:00", 0, 0, 7],
  ];
  const sc = 0.0614, x0 = 3.75, y0 = 2.95, rh = 0.46, gap = 0.2;
  const bars = [];
  rows.forEach(([lab, f, s, w], i) => {
    const y = y0 + i * (rh + gap);
    bars.push(T(`!!b6_l${i}`, lab, 0.83, y, 2.75, rh, { fontSize: 16, color: C.ink, align: "right", valign: "middle" }));
    let x = x0;
    [[f, C.green], [s, C.soft], [w, C.red]].forEach(([v, col], j) => {
      if (v > 0) { bars.push(S(`!!b6_${i}_${j}`, "RECTANGLE", x, y, v * sc, rh, { fill: { color: col }, line: { color: C.bg, width: 0.75 } })); x += v * sc; }
    });
    bars.push(T(`!!b6_n${i}`, String(f + s + w), x + 0.12, y, 0.7, rh, { fontSize: 16, bold: true, color: C.ink, valign: "middle" }));
  });
  const legend = [["faster", C.green], ["same", C.soft], ["slower", C.red]].map(([t, col], i) => [
    S(`!!g6_${i}`, "RECTANGLE", 8.75 + i * 1.25, 1.92, 0.22, 0.22, { fill: { color: col }, line: { type: "none" } }),
    T(`!!g6_t${i}`, t, 9.03 + i * 1.25, 1.86, 0.95, 0.34, { fontSize: 15, color: C.grey })]);
  const base = [title(6, "Where do the 263 former bus trips go?"),
    stat("!!s6a", 0.83, 1.62, 2.2, "66", "requests a day", LL),
    stat("!!s6b", 3.2, 1.62, 2.2, "0%", "rejected", LL),
    stat("!!s6c", 5.57, 1.62, 2.6, "3.7 min", "mean wait", LL),
    legend, T("!!g6_n", "door to door, ±2 min", 8.75, 2.25, 3.7, 0.32, { fontSize: 13, color: C.lgrey }),
    bars];
  add(base, "Two vehicles are enough: 66 requests a day, none rejected. But only 20 of the 263 trips that lost their bus take the shuttle. Most move to other bus lines, and many of them are slower. The 7 trips still on line 342 board just after 15:00, a model artefact.");
  const yh = y0 + 1 * (rh + gap) - 0.1;
  add([base,
    S("!!h6", "ROUNDED_RECTANGLE", 0.7, yh, 8.55, 2 * rh + gap + 0.2, { fill: { type: "none" }, line: { color: C.red, width: 2 }, rectRadius: 0.08 }),
    T("!!h6_t", "96 of the 132 faster trips go by car: a mode they had before, not a gain from the shuttle", 9.45, yh - 0.05, 3.1, 1.6, { fontSize: 17, bold: true, italic: true, color: C.red }),
  ], "Half the trips are faster, but look where that comes from: 96 of the 132 faster trips switch to the car, as passenger or driver. They had that option before, so it is not a gain from the shuttle.");
}

// 7 Fill: design
{
  const box = { x: 0.83, y: 1.6, w: 4.3, h: 4.75 };
  const pj = projector(geo.edl.map(p => p.x), geo.edl.map(p => p.y), box, 350);
  const objs = [title(7, "Fill: a shuttle for the Entre-deux-Lacs"),
    rect("!!m7_bg", pj.ox, pj.oy, pj.w, pj.h, C.cream, { line: { color: C.grid, width: 0.75 } })];
  const villages = {};
  geo.edl.forEach((p, i) => {
    const [x, y] = pj.f(p.x, p.y);
    (villages[p.village] = villages[p.village] || []).push([x, y]);
    if (p.rail) objs.push(S(`!!m7_s${i}`, "RECTANGLE", x - 0.12, y - 0.12, 0.24, 0.24, { fill: { color: C.ink }, line: { color: "FFFFFF", width: 1 } }));
    else if (p.kind === "new") objs.push(dot(`!!m7_s${i}`, x, y, 0.2, C.green));
    else objs.push(dot(`!!m7_s${i}`, x, y, p.hub ? 0.2 : 0.15, EDL));
  });
  Object.entries(villages).forEach(([v, pts], i) => {
    if (!v || v === v.toLowerCase()) return;
    const x = pts.reduce((a, p) => a + p[0], 0) / pts.length, y = Math.min(...pts.map(p => p[1]));
    objs.push(T(`!!m7_v${i}`, v, x - 0.9, y - 0.36, 1.8, 0.28, { fontSize: 13, italic: true, color: C.grey, align: "center" }));
  });
  objs.push(T("!!m7_leg", [{ text: "● ", options: { color: EDL } }, { text: "existing stop   " }, { text: "● ", options: { color: C.green } },
      { text: "new stop   " }, { text: "■ ", options: { color: C.ink } }, { text: "station" }], 0.83, 6.42, 5.0, 0.32, { fontSize: 13, color: C.grey }),
    card("!!c7", 5.6, 1.6, 6.9, 4.75, "The shuttle in the Entre-deux-Lacs", EDL, bullets([
      "33 stops: 28 existing, 5 new; 99% of residents within 500 m (before: 90%)",
      "Every day from 05:00 to 00:30",
      "2 minibuses with 8 seats; wait at most 15 min",
      "Trips within the area and to the stations of Le Landeron, Cressier and Cornaux",
      "Normal public transport fare",
    ]), { fontSize: 17 }));
  add(objs, "Hatim's case. The shuttle serves the existing stops plus five new ones, so that almost everybody lives within 500 metres of a stop. It runs from the first to the last train, with at most 15 minutes wait, and brings people to the three stations.");
}

// 8 Fill: results
{
  const rows = [["Car passenger", 0, 1, 48], ["Walk", 10, 3, 10], ["Other (bike, car, PT)", 1, 0, 3]];
  const sc = 0.0614, x0 = 3.75, y0 = 3.05, rh = 0.46, gap = 0.2;
  const objs = [title(8, "Who uses the shuttle in the Entre-deux-Lacs?"),
    stat("!!s8a", 0.83, 1.62, 2.5, "84", "requests a day", EDL),
    stat("!!s8b", 3.55, 1.62, 1.9, "3.2%", "rejected", EDL),
    stat("!!s8c", 5.6, 1.62, 2.2, "4.5 min", "mean wait", EDL),
    stat("!!s8d", 8.0, 1.62, 2.6, "47 + 32", "trips: alone + with train", EDL),
    T("!!b8_h", "76 trips that gained the shuttle as a new option, by mode before:", 0.83, 2.66, 9, 0.35, { fontSize: 15, color: C.grey })];
  rows.forEach(([lab, f, s, w], i) => {
    const y = y0 + i * (rh + gap);
    objs.push(T(`!!b8_l${i}`, lab, 0.83, y, 2.75, rh, { fontSize: 16, color: C.ink, align: "right", valign: "middle" }));
    let x = x0;
    [[f, C.green], [s, C.soft], [w, C.red]].forEach(([v, col], j) => {
      if (v > 0) { objs.push(S(`!!b8_${i}_${j}`, "RECTANGLE", x, y, v * sc, rh, { fill: { color: col }, line: { color: C.bg, width: 0.75 } })); x += v * sc; }
    });
    objs.push(T(`!!b8_n${i}`, String(f + s + w), x + 0.12, y, 0.7, rh, { fontSize: 16, bold: true, color: C.ink, valign: "middle" }));
  });
  objs.push(T("!!q8", "Slower, but chosen anyway", 7.9, 3.15, 4.6, 0.5, { fontSize: 22, bold: true, italic: true, color: C.red }),
    T("!!q8_t", "Former car passengers travel without a driver now, a median 20 min slower", 7.9, 3.7, 4.6, 0.9, { fontSize: 16, color: C.ink }),
    rect("!!b8", 0.83, 5.3, 11.67, 0.8, C.navy),
    T("!!b8_t", "The shuttle gives independence rather than speed: 61 of 76 trips are slower", 1.08, 5.3, 11.2, 0.8, { fontSize: 18, bold: true, color: "FFFFFF", valign: "middle" }));
  add(objs, "Demand is on target, 84 requests a day, and two vehicles reject 3%. About 40% of the trips continue by train. Most users were car passengers before: they now travel on their own, but slower. The shuttle mainly adds independence, not speed.");
}

// 9 Costs: waterfall in two steps
{
  const zero = 5.0, k = 0.001083, bw = 1.35;
  const xs = [1.15, 2.95, 4.75, 6.55];
  const Y = v => zero - v * k;
  const bar = (n, i, from, to, col) => S(n, "RECTANGLE", xs[i], Math.min(Y(from), Y(to)), bw, Math.abs(Y(from) - Y(to)), { fill: { color: col }, line: { type: "none" } });
  const lab = (n, i, v, text, col) => T(n, text, xs[i] - 0.2, v >= 0 ? Y(v) - 0.45 : Y(v) + 0.06, bw + 0.4, 0.4, { fontSize: 17, bold: true, color: col, align: "center" });
  const cat = (n, i, text) => T(n, text, xs[i] - 0.25, 5.98, bw + 0.5, 0.6, { fontSize: 14, color: C.grey, align: "center" });
  const step1 = [title(9, "Does replacing pay for filling?"),
    hline("!!w9_axis", 0.95, zero, 7.2, C.grey, 1.25),
    bar("!!w9_b0", 0, 0, 2493, C.green), lab("!!w9_l0", 0, 2493, "+2,493", C.green), cat("!!w9_c0", 0, "Le Locle: bus saved"),
    hline("!!w9_k0", xs[0] + bw, Y(2493), xs[1] - xs[0] - bw, C.grey, 1, { dashType: "dash" }),
    bar("!!w9_b1", 1, 2493, 1743, LL), lab("!!w9_l1", 1, 2493, "−750", LL), cat("!!w9_c1", 1, "Le Locle: shuttle")];
  add([step1,
    T("!!w9_n1", "Le Locle alone saves CHF 1,743 a day", 8.6, 2.2, 3.9, 1.0, { fontSize: 20, bold: true, italic: true, color: LL })],
    "Le Locle first: removing 72 bus runs saves about 2,500 francs a day, the shuttle costs 750. Net saving 1,743 francs a day.");
  add([step1,
    hline("!!w9_k1", xs[1] + bw, Y(1743), xs[2] - xs[1] - bw, C.grey, 1, { dashType: "dash" }),
    bar("!!w9_b2", 2, 1743, -597, EDL), T("!!w9_l2", "−2,340", xs[2] - 0.2, Y(1743) - 0.45, bw + 0.4, 0.4, { fontSize: 17, bold: true, color: EDL, align: "center" }),
    cat("!!w9_c2", 2, "Entre-deux-Lacs: shuttle"),
    hline("!!w9_k2", xs[2] + bw, Y(-597), xs[3] - xs[2] - bw, C.grey, 1, { dashType: "dash" }),
    bar("!!w9_b3", 3, 0, -597, C.red), lab("!!w9_l3", 3, 0, "−597", C.red), cat("!!w9_c3", 3, "Net, both"),
    card("!!c9", 8.6, 1.65, 3.9, 3.35, "Other assumptions", C.navy, bullets([
      "Volunteer drivers (CHF 35 per hour): net saving of 690",
      "Low bus rate (CHF 7 per km): net cost of 1,648",
      "Per ride: Le Locle 11.5, Entre-deux-Lacs 28.8",
    ]), { fontSize: 16 }),
    rect("!!b9", 8.6, 5.25, 3.9, 0.95, C.navy),
    T("!!b9_t", "The saving covers 74% of the Entre-deux-Lacs shuttle", 8.8, 5.25, 3.55, 0.95, { fontSize: 16, bold: true, color: "FFFFFF", valign: "middle" }),
    foot("!!f9", "CHF a day. Bus: CHF 12.1 per km (transN 2023). Shuttle: CHF 60 per vehicle-hour"),
  ], "The Entre-deux-Lacs shuttle costs 2,340 francs a day because it runs almost 20 hours. Le Locle's saving covers three quarters of it; the rest is about 600 francs a day. With volunteer drivers, as many Swiss on-demand services use, both together save money. With a low bus cost rate they cost more.");
}

// 10 Limits and take-aways
add([title(10, "Limits and take-aways"),
  card("!!c10a", 0.83, 1.65, 5.56, 3.4, "What the model cannot show", C.navy, bullets([
    "No shuttle + bus: 150 of the 263 former trips also used another line",
    "No new trips, only changes of mode and route",
    "Constant calibrated on real add-on services; at −1.3 (upper bound) the riders still gain nothing",
    "Model population about 20% below official counts",
  ]), { fontSize: 16 }),
  card("!!c10b", 6.94, 1.65, 5.56, 3.4, "What we take away", C.navy, bullets([
    "Replacing a weak line saves CHF 1,000–1,750 a day, but its riders gain nothing",
    "Filling a gap costs CHF 29 per ride and needs the saving or volunteers",
    "Demand for shuttles lies in the towns (backup)",
  ]), { fontSize: 16 }),
  T("!!q10", "Question for you: should a shuttle that replaces a bus get its own constant?", 0.83, 5.4, 11.67, 0.75, { fontSize: 22, bold: true, italic: true, color: C.red }),
], "Limits first: the model cannot combine the shuttle with another bus, so many former riders could hardly use it. Take-aways: replacing saves money but does not help the riders; filling a gap is expensive per ride. Our open question for the feedback: whether a replacement shuttle may get a higher constant. With −1.3 in Le Locle, 18% of the former trips stay on the shuttle instead of 8%, but the riders hardly gain and the saving falls to CHF 993 a day (backup).");

// 11 Questions
add([T("!!t_end", "Questions?", 0.9, 3.1, 11.53, 1.0, { fontFace: "EB Garamond", fontSize: 48, bold: true, color: C.blue2, align: "center", valign: "middle" })],
  "Backup slides follow: line 108, the two cities, the constant.");

// B1 Line 108
add([title(12, "Backup: line 108 in Neuchâtel"),
  stat("!!s12a", 0.83, 1.62, 2.6, "267", "trips lost their bus", C.navy),
  stat("!!s12b", 3.6, 1.62, 2.4, "2", "took the shuttle", C.navy),
  stat("!!s12c", 6.15, 1.62, 3.0, "232", "other bus lines (mainly 101)", C.navy),
  stat("!!s12d", 9.3, 1.62, 3.2, "CHF 1,530", "net saving a day", C.navy),
  card("!!c12", 0.83, 3.0, 11.67, 2.4, "Why so few?", C.navy, bullets([
    "For 88% of the line's boardings another line runs within 20 min",
    "142 of the 267 trips combine line 108 with another line, and the model has no shuttle + bus",
    "Little lost: median change +0.6 min; 2 vehicles, 1.2% rejected",
  ]), { fontSize: 17 }),
], "Line 108 in Neuchâtel: same window, 09:00 to 15:00. Riders simply take the parallel lines, so the shuttle is hardly used, but the saving is similar to Le Locle.");

// B2 Cities
{
  const data = [["Entre-deux-Lacs", 9.7, EDL], ["Le Locle", 10.1, LL], ["La Chaux-de-Fonds", 21.2, C.navy], ["Neuchâtel", 24.4, C.navy]];
  const sc = 0.19, x0 = 3.3, y0 = 2.35, rh = 0.55, gap = 0.3;
  const objs = [title(13, "Backup: shuttles in the two towns"),
    T("!!b13_h", "Requests a day per 1,000 residents of the service area", 0.83, 1.7, 6.5, 0.35, { fontSize: 15, color: C.grey })];
  data.forEach(([lab, v, col], i) => {
    const y = y0 + i * (rh + gap);
    objs.push(T(`!!b13_l${i}`, lab, 0.83, y, 2.3, rh, { fontSize: 16, color: C.ink, align: "right", valign: "middle" }),
      S(`!!b13_${i}`, "RECTANGLE", x0, y, v * sc, rh, { fill: { color: col }, line: { type: "none" } }),
      T(`!!b13_n${i}`, v.toFixed(1), x0 + v * sc + 0.12, y, 0.8, rh, { fontSize: 16, bold: true, color: C.ink, valign: "middle" }));
  });
  objs.push(card("!!c13", 9.15, 1.7, 3.35, 3.75, "Add-on, 12 vehicles", C.navy, bullets([
    "698 and 623 requests a day",
    "7–10% rejected",
    "9 in 10 users come from PT or a car passenger seat",
    "71–76% of their trips are slower",
    "CHF 4,500 a day per city, no bus saved",
  ]), { fontSize: 15 }),
    foot("!!f13", "One run: shuttle at every bus stop of both towns, 09:00–15:15, no line removed"));
  add(objs, "Potential run: a shuttle at every bus stop of the two towns, as an add-on. Demand per resident is more than twice that of our cases. But the users come from the bus and from car passenger seats, and nothing is saved.");
}

// B3 The constant
add([title(14, "Backup: the shuttle constant"),
  { n: "!!tab14", k: "table", rows: [
    ["Constant", "Requests per 1,000", "Former line-342 trips on the shuttle"],
    ["0", "≈ 100 (EDL)", "–"], ["−1.3 (Le Locle, upper bound)", "25.9 (Le Locle)", "18%"], ["−1.7", "16.8 (EDL)", "14%"],
    ["−2.25 (main)", "9.7 (EDL)", "8%"], ["−3.2", "3.9 (EDL)", "4%"]],
    o: { x: 0.83, y: 1.75, w: 7.2, colW: [2.6, 2.0, 2.6] } },
  card("!!c14", 8.4, 1.75, 4.1, 4.1, "Real services", C.navy, bullets([
    "EBuxi 9–12, Kelheim 9.4, PubliCar Appenzell 3.6–4.6 requests per 1,000 residents",
    "Mokumflex (Amsterdam): 15.9 passengers a day against 78.1 on the bus before (0.20). Le Locle: 0.24 at −2.25, 0.60 at −1.3",
  ]), { fontSize: 15 }),
  foot("!!f14", "Coutinho et al. (2020) for Mokumflex; EDL = Entre-deux-Lacs"),
], "At constant 0 the shuttle would get ten times the demand of real services. −2.25 matches them. For the replacement case one could argue for a higher constant: at −1.3 about 20% of the former riders would keep using it, like Mokumflex. We ran it as an upper bound, not as a more realistic value: 18% of the former trips stay on the shuttle, but demand rises to 26 per 1,000, twice any real service; four vehicles are needed and the saving in Le Locle drops to CHF 993 a day. The riders gain nothing with either constant.");

// ---------- render with camera-pan staging ----------
function draw(slide, obj, dx) {
  const o = JSON.parse(JSON.stringify(obj.o));
  if (obj.k === "text") {
    o.x += dx; o.objectName = obj.n; o.isTextBox = true; o.margin = 0;
    slide.addText(JSON.parse(JSON.stringify(obj.text)), o);
  } else if (obj.k === "shape") {
    o.x += dx; o.objectName = obj.n;
    slide.addShape(pres.shapes[obj.shape], o);
  } else if (obj.k === "poly") {
    const xs = obj.pts.map(p => p[0]), ys = obj.pts.map(p => p[1]);
    const x0 = Math.min(...xs), y0 = Math.min(...ys);
    const pts = obj.pts.map(p => ({ x: p[0] - x0, y: p[1] - y0 }));
    if (obj.closed) pts.push({ close: true });
    slide.addShape(pres.shapes.CUSTOM_GEOMETRY, Object.assign(o, { x: x0 + dx, y: y0,
      w: Math.max(0.01, Math.max(...xs) - x0), h: Math.max(0.01, Math.max(...ys) - y0), points: pts, objectName: obj.n }));
  } else if (obj.k === "table") {
    if (dx !== 0) return; // tables only on their own slide
    const head = { bold: true, color: "FFFFFF", fill: { color: C.navy }, fontFace: F, fontSize: 15, align: "center", valign: "middle" };
    const body = { color: C.ink, fontFace: F, fontSize: 15, align: "center", valign: "middle" };
    const rows = obj.rows.map((r, i) => r.map(c => ({ text: c, options: Object.assign({}, i ? body : head) })));
    slide.addTable(rows, Object.assign(o, { rowH: 0.62, border: { type: "solid", color: "C9C9C9", pt: 0.75 }, objectName: obj.n }));
  }
}

const names = frames.map(f => new Set(f.objs.map(o => o.n)));
frames.forEach((fr, i) => {
  const slide = pres.addSlide();
  slide.background = { color: C.bg };
  if (i > 0) {
    if (i > 1) frames[i - 1].objs.filter(o => !names[i].has(o.n)).forEach(o => draw(slide, o, -DX));
    if (i + 1 < frames.length) frames[i + 1].objs.filter(o => !names[i].has(o.n) && !(i > 1 && names[i - 1].has(o.n))).forEach(o => draw(slide, o, DX));
  }
  fr.objs.forEach(o => draw(slide, o, 0));
  if (i > 0) draw(slide, T("!!sldnum", String(i + 1), 8.61, 6.36, 3.12, 0.37, { fontSize: 12, color: "A6A6A6", align: "right" }), 0);
  if (fr.notes) slide.addNotes(fr.notes);
});

pres.writeFile({ fileName: process.argv[2] || __dirname + "/deck_raw.pptx" }).then(f => console.log("written", f, frames.length, "slides"));
