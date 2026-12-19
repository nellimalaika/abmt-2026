# Presentation of 15 December: recap and storyline

ABMT 2026, group 1 (Hatim Abdel Ghaffar, Nelli Reiff). Written 14 December 2026, evening, in Hatim's session.
Talk: 8 minutes, the current state of the work (the course asks for a status presentation; the report follows
around 15 January). All numbers are from the main run `comb_c-2.25_e2_l2_w` unless stated, checked against the
generated tables in `../combined/results/main_e2_l2_w/`.

**Status:** structure agreed with Hatim (storyline A, one block per area). The slide draft in section 3 is a
draft to be worked through; Nelli has not seen it yet. No slides or figures are made, and the slide tool is not
chosen.

## 1. Recap

### Question and study areas

- **Course goal (topic 2):** find underused lines and missing connections, remove or adjust lines, propose an
  on-demand service (fleet, price), evaluate it (travel time, cost), recommend.
- **Problem analysis** ([findings_so_far.md](findings_so_far.md), 6 December): too much and too little service.
  15 of 45 bus and funicular lines carry under 4 passengers on board on average: 18% of the vehicle-hours,
  3% of the passenger-km. 16,540 residents (12%) have no ARE quality class at home, 92% of them in villages;
  28% of evening trips have no connection (4% by day). Both meet in Le Locle and in the Entre-deux-Lacs.
- **Two cases in one model:**
  - Le Locle (Nelli), "replace": the 72 runs of line 342 from 09:00 to 15:00 removed (263 trips used them),
    a shuttle at the stops of the removed runs.
  - Entre-deux-Lacs (Hatim), "fill a gap": 7 villages, 8,650 residents within 550 m of a stop; only 5 of the
    28 stops have hourly service; a shuttle added, no line removed.

### Design decisions

| | Entre-deux-Lacs | Le Locle |
|---|---|---|
| Stops | 33 (28 existing + 5 new, every home within 550 m), 13 hubs; shuttle-only trips start or end at a hub | the 26 stop locations of the removed runs, 500 m |
| Hours | 05:00–00:30 (first to last train) | 09:00–15:15 |
| Maximum wait | 15 min (train connections) | 10 min (half of line 342's 20-min interval) |

Both: arrival at most 1.5 × direct ride + 10 min after booking, 60 s per stop (Bischoff et al. 2018), 8 seats,
shuttle + train; zone-exact public transport fare, one ticket with the train, passes valid, no surcharge; fleet
= the smallest that rejects at most about 4% (decision 8 of [consolidation_nelli_hatim.md](consolidation_nelli_hatim.md)).
Model: the 10% population cloned ×10 from the baseline outputs, 60 iterations, shuttle valued like public
transport with expected times and a shuttle constant, waiting rule (no first or transfer wait above 60 min),
a rejected traveller gets a substitute trip by public transport. Fixes along the way: bus places by line class,
34 slow artificial bus links, the mode-choice trip cache by departure time, and (13 December) the DRT time
window counted from the booking. Winners and losers: the same trip against the reference; faster or slower =
2 min or more door to door.

### Calibration

- Constant 0: about 1,000 requests a day in the Entre-deux-Lacs, 12 times Kelheim per resident.
- Target about 10 requests a day per 1,000 residents: EBuxi Herzogenbuchsee 9–12, Kelheim 9.4 (Schlenther &
  Nagel 2025); PubliCar Appenzell 4.6 as the low case ([shuttle_reference_services.md](shuttle_reference_services.md)).
- Combined runs at −3.2, −2.4 and −1.7, ln(requests) linear in the constant: **−2.25**; result 9.7 (EDL) and
  10.1 (LL) per 1,000.
- Le Locle checked against Mokumflex (Coutinho et al. 2020): 0.24 shuttle rides per former boarding (Mokumflex
  0.20), but 7.6% of the former trips kept (Mokumflex read as a share: about 20%). Open question.

### Main case (2 + 2 vehicles, iterations 41–60)

| | Entre-deux-Lacs | Le Locle |
|---|---|---|
| Requests a day (per 1,000 residents) | 83.9 (9.7) | 65.5 (10.1) |
| Rejected | 3.2% (3 a day, substitute by PT, +55 min) | 0% |
| Mean / 95th percentile wait | 4.5 / 10.4 min | 3.7 / 8.4 min |
| Pooled rides | 25% | 56% |
| Rides per vehicle-day | 41 (EBuxi 40–50; Bern's minimum 32) | 33 |
| Shuttle only / shuttle + train trips | 47 / 32 | 20 / 45 |

- Fleet: EDL 2, 3, 4 vehicles reject 3.2, 1.2, 0.6%; LL 1, 2, 3 vehicles 17.3, 0, 0%.
- **Le Locle, lost their bus (263 trips):** 132 faster, 47 same, 84 slower, none lost. On the shuttle 20; other
  bus lines 114 (+11.4 min on average, 70 slower); car or car passenger 96 (all faster); walk 26.
- **Entre-deux-Lacs, gained an option (76 trips):** 11 faster, 4 same, 61 slower; 49 were car passengers
  (11.8 → 52.4 min), 23 walked (−12.7 min).

### Costs (CHF a day)

| | Professional drivers (CHF 60 per vehicle-hour) | Volunteers (CHF 35) |
|---|---|---|
| EDL shuttle | 2,340 (28.8 per ride) | 1,365 |
| LL shuttle | 750 (11.5 per ride) | 438 |
| LL bus saved, CHF 12.1 / 7.0 per bus-km (206 bus-km) | −2,493 / −1,442 | same |
| **Net, both, central bus rate** | **+597** | **−690** |
| Net, both, low bus rate | +1,648 | +360 |

Le Locle's saving covers 74% of the Entre-deux-Lacs shuttle. Bus rate: [bus_cost_rate.md](bus_cost_rate.md).

### Extra cases (outlook and contrast only)

| Case | Result | Message |
|---|---|---|
| Line 108, Neuchâtel ([results_line108.md](../combined/results_line108.md)) | 2 of 267 former trips by shuttle, 232 on other lines (mainly 101), median change under 1 min; net saving CHF 1,530 | Where a parallel line exists, cutting is enough |
| Neuchâtel and La Chaux-de-Fonds, 12 vehicles each ([results_cities.md](../combined/results_cities.md)) | 698 and 623 requests a day (24 and 21 per 1,000), 7–10% rejected, CHF 4,500 a day each, no saving, 3 in 4 users slower | Demand is not benefit |
| Le Locle at −1.3, 4–6 vehicles ([results_lelocle_constant.md](../combined/results_lelocle_constant.md)) | 18% of former trips kept (target 20%), demand 2.5-fold (25 per 1,000), 4 vehicles; former riders 123 / 60 / 80; saving CHF 993 | A better-liked shuttle keeps more riders but does not make them better off |

### Open points and limits

- No shuttle + bus trips in the model: 150 of 263 (342) and 142 of 267 (108) trips combine the line with another
  bus line, so the shares kept are lower bounds.
- Line 96-736 (CarPostal 133) full all day; about 770 travellers stranded at its Entre-deux-Lacs stops.
- The mode choice sees neither the fleet nor bus capacity; no new trips; booking is not modelled.
- New riders who were car passengers are about 40 min slower.
- Entre-deux-Lacs residents complete 18 fewer trips a day (unexplained); 47 plans break the waiting rule.
- Model population about 20% below official counts; one random seed per run.
- Nelli's open proposals ([nelli_aenderungsvorschlaege.md](nelli_aenderungsvorschlaege.md)): #1 a switch to a
  mode the traveller already had is no gain; #2 45 s instead of 60 s per stop; #3/#5 other Le Locle lines or
  windows (not run).
- No control run "line 342 cut without a shuttle" (prepared 14 December as `jobs/piora/lelocle_cut_only_run.sh`,
  dry run passed, not submitted). Without it the talk cannot show what the shuttle adds to the cut in Le Locle.
- The course topic says automated shuttles; all costs assume drivers.

## 2. Storyline (agreed 14 December)

**Storyline A, "two jobs for one shuttle", in one block per area ("zoom in, zoom in, zoom out").** The
canton map stays on screen and zooms into each area. Opening question: *buses run nearly empty in some places
and villages have almost none a few kilometres away: can on-demand shuttles fix both, and who pays?* The answer
at the end is honest: partly. As a budget tool it works; for the former bus riders it does little in our model.

Points from the discussion:

- The hook is a question, not a promise: the shuttle carries 20 of the 263 former trips.
- Why line 342: not the emptiest (341 has 1.2 on board, 342 3.4), but the weak town line with the fewest
  alternatives (another line within 20 min for 20% of boardings; 341 73%, 108 88%). Chosen from Nelli's
  screening of 82 lines and 1,378 time windows (103 candidates).
- "Why not just cut?": line 108 shows that cutting is enough where a parallel line exists. For line 342 the
  control run is missing (above).
- The 18% / 3% figure is the canton's 15 weak lines, so it goes on the opening slide, not the Le Locle slide.
  Occupancy is simulated; the model gives public transport about 4 points too little share on 1–5 km trips
  (Task 2), so real occupancy is probably somewhat higher.
- DRT slide: "stops, not doors; feed the train", not "hubs are needed": the open variant without the hub rule
  had the same demand (84 against 83), and Le Locle has no hubs.
- Design questions on the DRT slide: only those the talk answers (fleet, service promise, price, who pays).
  Booking and vehicle size are assumptions.

## 3. Slide draft (8 minutes)

| # | Time | Who | Map | Headline | Content | Figure | Sources |
|---|---|---|---|---|---|---|---|
| 1 | 0:00–0:45 | Hatim | canton | Too many buses here, too few there | 15 of 45 lines carry under 4 passengers on board: 18% of the vehicle-hours, 3% of the passenger-km. 16,540 residents (12%) have no stop with at least hourly service in reach. Question: can one tool fix both? | weak lines + homes without a class on one map (new, from `map_occupancy` and `map_gaps`) | ARE ÖV-Güteklassen 2026; eqasim Neuchâtel scenario (Dib, Sallard & Balac 2026) |
| 2 | 0:45–1:45 | Hatim | canton, dimmed | On-demand transport: what works | Book a ride, a minibus picks you up at a stop and pools riders. Works best with stops, not doors, and as a feeder to the train. Real demand is small: about 10 rides a day per 1,000 residents. Our questions: fleet, service promise, price, who pays | icons, citations | Viergutz & Schmidt 2019; Currie & Fournier 2020; Schlenther & Nagel 2025; Bern report 2024 (EBuxi) |
| 3 | 1:45–2:30 | Nelli | canton | How we test it | MATSim (eqasim) with the whole population (10% sample cloned ×10), both shuttles in one run, same rules. Uncalibrated, the shuttle draws ten times real demand; constant −2.25 brings it to 10 per 1,000 | calibration chart: requests per 1,000 against the constant, target band (new) | Dib, Sallard & Balac 2026; EBuxi; Kelheim |
| 4 | 2:30–3:30 | Hatim | zoom Entre-deux-Lacs | The stop is near, the bus is not | 4,530 of 8,390 residents without a class, but 90% live within 500 m of a stop: frequency is the problem (5 of 28 stops hourly). Shuttle: 33 stops (5 new), 3 stations, 05:00–00:30, 15 min maximum wait, normal fare | stop map (exists: `results/shuttle_inputs/map_shuttle_stops.png`; redraw in the base-map style) | ARE 2026; BFS STATPOP 2025 (new stops) |
| 5 | 3:30–4:30 | Hatim | Entre-deux-Lacs | Two minibuses are enough | 84 requests a day, 3% rejected, 4.5 min mean wait; 41 rides per vehicle-day like EBuxi; 4 in 10 continue by train. CHF 29 per ride (17 with volunteers) | fleet against rejected share, both areas, 4% line (new) | EBuxi / Bern report 2024; cost rates: PostAuto estimates, mybuxi |
| 6 | 4:30–5:30 | Nelli | zoom Le Locle | A midday bus with few alternatives | Line 342, 09:00–15:00: 72 runs carry 263 trips, under 4 a run in an 85-place bus. Few other lines nearby (20% of boardings, 341: 73%), so a replacement, not a plain cut. Shuttle at its 26 stops, 10 min maximum wait | line 342 and shuttle stops (new) | Nelli's line screening |
| 7 | 5:30–6:30 | Nelli | Le Locle | Nobody is stranded, few take the shuttle | 2 vehicles, 66 requests a day, none rejected. The 263 trips: none lost; 20 on the shuttle, 114 other bus lines (+11 min), 96 car or lift (faster), 26 walk. Saves CHF 1,743 a day | the 263 trips by new mode, faster / same / slower (new) | transN 2023 bus cost |
| 8 | 6:30–7:15 | Hatim | zoom out | Who pays, and where else | Le Locle's saving pays 74% of the village shuttle: CHF 597 a day net, a saving of 690 with volunteers. Line 108: a parallel line, so just cut. The cities: ten times the demand, but no bus saved | cost balance (new); two-line contrast | bus_cost_rate.md; results_line108, results_cities |
| 9 | 7:15–8:00 | Nelli | canton | Partly, and what we want to decide next | Budget tool: yes. Service for former riders: hardly (20 of 263). Questions for the course team: which constant for a replacement (−2.25 or −1.3; the two readings of Mokumflex)? What counts as a gain? Limits: no shuttle + bus, car-passenger switchers, automated case not costed | text | Coutinho et al. 2020 |

Backup slides: calibration in detail; Le Locle at −1.3; line 108; the cities; full limits; the time-window fix.

## 4. Figures

Usable now: `docs/figures/map_occupancy.png`, `map_gaps.png`, `scatter_frequency_occupancy.png`,
`no_connection_by_hour.png`; `results/shuttle_inputs/map_shuttle_stops.png`, `results/stop_placement/map_new_stops.png`.
Outdated (constant 0 or −2.4, do not show): `results/calibration/`, `results/shuttle_results/`,
`results/fleet_runs/`, `results/variants/`, Nelli's `le_locle/ergebnisse_8plaetze_60it/` chart.
Needed (data in the generated tables): canton base map with layers; Le Locle map; calibration chart; fleet
chart; the 263 trips; cost balance.

### Animation proof of concept (14 December)

Manim (WSL `python3`, 1080p, 30 fps) in the look of Hatim's NumCS decks: paper background #EFEDE3, navy Caladea
titles, ink / petrol / orange / red accents. Hatim's `kit.py` is not needed for this deck.

- `presentation/edl_day_data.py`: background maps (full frame and a 1100 x 880 map card with distant roads
  greyed out) and `edl_anim.json` (EDL rides of the main run's last iteration, stop to stop, no ids).
- `presentation/edl_day_scene.py`: first clip, EDL 15:30–19:00 over the whole frame. Too crowded.
- `presentation/edl_boxed_scenes.py`: the same window in three boxed layouts. `EdlCards`: clock and counts,
  a "latest" box and a legend. `EdlTimeline`: a box that adds one dot per request in 15-minute bins.
  `EdlTiles`: three big numbers. Videos are in `results/presentation/example_*.mp4` (ignored).

Hatim's verdict: the technique works and all three layouts are fine, but a minibus day on its own is not
insightful. Animations in the talk must each show one finding. Limits: vehicle paths between stops are
straight lines (the routes are not in the copied outputs), and rejected requests are shown without saying
what the person did instead.

### Animations for the talk

Candidates (14 December): the 263 trips (slide 7), the wait for the next bus at the village stops through a
day with and without the shuttle (slide 4), the two minibuses' day as lanes (slide 5), Le Locle's saving
covering the village shuttle (slide 8); also a big bus with 3 riders on line 342 (slide 6), a calibration
slider (slide 3), canton map layers (slide 1). Hatim chose the 263 trips.

- **Slide 7, done:** `presentation/lelocle_trips_scene.py`, scene `LeLocleTrips`, 18 s, output
  `results/presentation/lelocle_263_trips.mp4`. It reads only the counts of the "lost their bus" group from
  `combined/results/main_e2_l2_w/winners_losers/winners_losers.csv` (and checks that they add up to 263). One
  dot per trip leaves line 342, lands in its new mode (other bus lines 114, car or lift 96, walk 26, shuttle 20,
  line 342 later run 7), turns green / grey / red for faster / same / slower (2 min threshold) and the mean
  change appears; the summary is 132 faster, 47 same, 84 slower, 0 stranded, and the shuttle box is
  highlighted.
- **Slide 4, done:** `presentation/edl_wait_data.py` (writes `results/presentation/edl_wait.json`) and
  `presentation/edl_wait_scene.py`, scene `EdlWait`, 22 s, output
  `results/presentation/edl_wait_next_departure.mp4`. The 28 existing shuttle stops, matched to the
  scenario timetable's stop points by name within 400 m (all 28 found; two are ferry piers). For every minute
  from 05:00 to 00:30, the minutes until the next departure, bus or train, in any direction (boarding calls
  only). Classes: 15 min or less, 15 to 60 min, over an hour. Then the shuttle: every stop at most 15 min and
  the 5 new stops. Findings shown: at 12:00, 5 stops wait over an hour; at 16 of the 26 bus stops the last
  departure is between 18:10 and 19:51 and the next one only the following morning (at 21:00, 25 of 28 stops
  wait over an hour); the two ferry piers have their last boat around 15:00.
- **Slide 5, done:** `presentation/edl_fleet_scene.py`, scene `EdlFleet`, 20 s, output
  `results/presentation/edl_fleet_day.mp4`. Reads the main run's fleet-level
  `output_occupancy_time_profiles_shuttle_edl.txt` (5-min bins, last iteration) and
  `drt_vehicle_stats_shuttle_edl.csv`, plus the request times from `edl_anim.json`. Findings (05:00–00:30, share
  of the two minibuses' time): idle 65%, driving empty or relocating 21%, riders aboard 14% (2 or more riders
  1.2%); 55% of the km are driven empty; 3 of 82 requests rejected (08:22, 18:21, 18:24). The two evening
  rejections were both at Cornaux. At the time, one minibus had a rider aboard; the other had stood idle since
  18:17, 6.4 km away (straight line), with no relocation in between (profile: STAY = 1.0 in the 18:20 bin).
  Since an idle vehicle can always be inserted unless a time limit is broken, the binding limit was the
  15-min maximum wait: the rejections come from distance, not from fleet size. The scene checks this story
  against the profile and stops if it does not hold. The DRT rejections file was not opened.
- **To reconcile:** by this measure (any direction, no gap over 60 min between 06:00 and 20:00) 7 of the 28
  stops are served hourly; the slide draft says 5 of 28 (different source and definition). The slide must
  use one of them and say which.

## 5. Group deck with the clips (14 December, evening)

Hatim's deck from Downloads (Nelli's version with his edits, 22:38) is the base; it stays unchanged. The copy
is `presentation/slides/ABMT_Gruppe1_Praesentation_clips.pptx` (17 slides, clips embedded, 3.3 MB). It was
not presented and is kept only locally, not in the repository (decided 19 December); the presented deck is in
section 6.

| Slide | Change |
|---|---|
| 2 Task and region | Line under the map: "Too many buses: 18% of the vehicle-hours carry 3% of the passenger-km" / "Too few buses: 16,540 residents (12%) have no official quality class at home" |
| 3 new | "On-demand shuttles: what works": real services (Colditz 600 m, feeders last, ≈ 10 per 1,000) against our shuttles (500 m, + train, −2.25). Sources: Viergutz & Schmidt 2019, Currie & Fournier 2020, EBuxi 2019/20, Schlenther & Nagel 2025 |
| 9 new | "Fill: the stop is near, the bus is not": wait clip, plays on the next click (22 s) |
| 12 What the two cases tell us | Cost card: "Its two minibuses stand idle 65% of the time." |
| 14 new (first backup) | "Backup: two minibuses through a day": fleet clip, plays on click (20 s) |
| all | Slide numbers renumbered; every Morph parking copy rebuilt from the visible original |

Decisions and findings:
- The 263-trips clip is not used: the deck's native bars show the same thing, and slide 8 adds the car callout.
- The cost question "Can the money saved by replacing pay for filling?" was not visible anywhere. It survived
  only in hidden parking copies, so there was no contradiction to settle.
- The old parking copies carried stale text on slides 3, 8, 9, 11 and 14 (e.g. "Limits and take-aways"). That
  text showed briefly while the slide panned. Rebuilding the parking fixed it; the 10 leftover objects of the
  deleted cost slide are gone too.
- Clips: cropped below their own title, scaled to 89% and padded to a full 1920×1080 frame, so the slide title
  sits on top and no video edge shows. A clip placed as a smaller box showed a faint frame (1–2 colour levels
  off after H.264).
- Scripts: `presentation/slides/clips_for_deck.sh` (ffmpeg), `add_clips_to_deck.py` (python-pptx),
  `add_clips_finish.ps1` (PowerPoint: play on click, save, export). Paths point to the scratchpad.

Not checked: Morph and video playback in the slide show itself (PowerPoint accepted the file, validate.py
passes, the slides were exported as images). Open: speaker notes of slide 13 do not yet mention the fleet backup.

## 6. Presented deck (15 December)

`presentation/slides/Neuchatel_DRT_presented.pptx` is the deck we presented and uploaded (from Hatim's
Downloads, `Neuchatel_DRT_Blue_upload.pptx`, saved 15 December 18:58). It has 26 slides: 18 shown and 8 hidden
backups (request insertion, former bus riders, feeder switchers, the 263 trips, feeder performance, the
constant −1.3 case, the share of slack used). The speaker notes carry the sources. Only the editor name in
the file properties was set to "Group 1" before committing.

Checked on 19 December: the result numbers on the slides match the main run `comb_c-2.25_e2_l2_w`
(`combined/results_rerun_window.md`, section 6) and the Le Locle constant run. For the report:
- Slide 18 (open questions) asks about bus transfers in Le Locle and volunteer drivers for both areas; its
  speaker notes still ask the earlier Entre-deux-Lacs question (extra travel time for independence).
- Slide 3 (82 lines, 1,378 time windows, 103 candidates) still lacks a reproducible source in the repository
  (`consolidation_nelli_hatim.md`, open question 5).
- Slide 17 uses 500 m; the Entre-deux-Lacs walking limit in the model is 550 m.
