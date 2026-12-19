# Combined runs: transit vehicles by line class and speeds for the slow artificial bus links

Written 12 December 2026 for decisions 2 and 3 of `combined_runs.md` ("Decisions of 12 December"). Both files
are built from the `scenario_inputs` copies and from both schedules the runs use: the reference schedule
(`scenario_inputs/neuchatel_transit_schedule.xml.gz`) and the Le Locle schedule without the 72 line-342 runs
(`results/le_locle_piora/inputs/fahrplan_ohne_342_09_15.xml.gz`). The reference and all combined runs should
use both files. They are not yet wired into the jobs.

## 1. In short

| File (in `results/combined_inputs/`) | What changed | Check |
|---|---|---|
| `transit_vehicles_by_line.xml.gz` | 3 new bus types; each of the 3,602 bus vehicles gets the type of its line's class | All 4,865 referenced vehicles exist (both schedules); no vehicle serves two classes |
| `network_artificial_fixed.xml.gz` | Free speed of 34 of the 35 links with 3.6 km/h (now 6–98 km/h) | Only those 34 attributes differ. Routes slower than their timetable by more than 2 min: 21 before, 2 after, and neither uses these links |

- **Line 342:** 85 places instead of 70.
- **Line 133 (`96-736`):** 78 places instead of 70.
- **Line 101 towards Marin:** its 116 runs drive their route in 21.5 min at free flow instead of 55.6 min (timetable 39–58 min).
- **Line 342, variants through Jeanneret (`31.R`, `32.R`):** 4.9–5.7 min instead of 11.3–12.1 min (timetable 8–10 min).

Scripts: `combined_setup/transit_vehicles_by_line.py` and `combined_setup/network_artificial_fixed.py`. Each runs
in about a minute from `assignment3_analysis/` with no arguments. Check outputs: `*_check.json` next to each
file, plus `network_artificial_fixed_links.csv` (one row per link).

Both files load with MATSim's readers from the course jar (2025w33). The readers return the three types with
the capacities above and every other value as in `Bus`. They return 17,018 links, with the new speeds on the
changed links.

## 2. Transit vehicles by line class (decision 2)

The scenario has one transit vehicle per departure. All bus vehicles had the type `Bus`: 70 seats, no
standing room. The script assigns each bus vehicle a type by the public line number of the departure that uses it
(the `name` attribute of the transit line):

| Type | Places (seats + standing) | Lines | Vehicles |
|---|---|---|---:|
| `Bus_trolleybus_140` | 42 + 98 = 140 | 101, 102, 107, 302 | 824 |
| `Bus_city_85` | 31 + 54 = 85 | 106, 108, 109, 301, 303, 304, 310, 311, 312, 341, 342 | 1,576 |
| `Bus_interurban_78` | 42 + 36 = 78 | the other 38 bus lines (EV, 120–156, 352–392, 421–450, 526–640, N22) | 1,202 |

- **Copied attributes.** The new types copy every other attribute of `Bus` unchanged: access and egress time 0.5 s
  per person, serial doors, length 18 m, width 2.5 m, pce 0.28, network mode `bus`, flow efficiency 1.0. `Bus`
  has no maximum velocity, so the new types have none either. The original `Bus` type stays in the file and no
  vehicle uses it any more. Trains (R 519, S 98, RE 41, IR 38, Rail 16, TER 13), funiculars (506) and ferries
  (32) are unchanged.
- **Checks.**
  - The reference schedule references all 4,865 vehicles. The Le Locle schedule references 4,793; the
    other 72 are the removed runs.
  - None of the referenced vehicles is missing, before or after.
  - No vehicle serves lines of two classes, so the "larger type" rule never applied.
  - No vehicle serves bus and another mode.
- **Capacity before and after.**
  - Line 342: 163 vehicles, 70 → 85 places.
  - Line 133 (`96-736`, CarPostal, Entre-deux-Lacs): 23 vehicles, 70 → 78 places.
- **Line 133 stays overloaded.** It is the line with the most refused boardings (411 in the old Le Locle run,
  `long_waits_342.md` section 3.1). It gains only 8 places, so it stays overloaded, as decision 2 expects.

## 3. Speeds for the slow artificial bus links (decision 3)

### 3.1 Method

35 links of mode `artificial,bus` have 1 m/s (3.6 km/h), 33.2 km in total. The script sets each one's speed as follows:

1. **Segment.** For every route of both schedules that uses the link, take the segment between the surrounding
   stops: the links after the previous stop's link, up to and including the next stop's link.
2. **Time left for the slow links.** The scheduled time is T = arrival offset of the next stop − departure offset
   of the previous stop. The time on the segment's other links is F (length / free speed; the bus types have no
   maximum velocity). The segment's slow links need the speed (their length) / (T − F).
3. **One speed per link.** The fastest requirement over all routes wins.

**Problem cases.** Per schedule, 39 requirements cannot be met this way:

| | Requirements per schedule |
|---|---:|
| All problem cases | 39 |
| T − F ≤ 0 | 33 |
| Speed above 100 km/h | 6 |

| Line | Problem cases |
|---|---:|
| 381 | 26 |
| 101 | 8 |
| 342 | 4 |
| 380 | 1 |

There are two causes:

- **Two stops in the same minute.** For example, line 342 Jeanneret → Fritillaires → Corbusier has T = 0.
- **Network detours.** Some network routes make a long detour between close stops. Line 101 runs
  Prébarreau → écluse: 175 m straight, 2,617 m on the network, same minute. Next, écluse → Croix-du-Marché:
  238 m straight, 1,711 m on the network, 60 s. Line 381 has segments at 2.6–6.9 times the straight-line
  distance (Le Cachot, La Châtagne).

**Rule for problem cases (applied): widen forward.**

- **How it works.** The script extends the segment to the next stop, then the one after, until the
  requirement is positive and at most 100 km/h. Only if it reaches the route's last stop first does it extend
  backwards. Every slow link inside the widened segment gets that speed.
- **Why forward.** Every stop has `awaitDeparture="true"`, so an early bus waits at the stop. Only the slack
  after the problem segment can absorb its delay. The bus may be late at stops inside the widened segment,
  but not at its end.
- **Alternative, compared.** The alternative is to cap the problem links at 100 km/h. It gives the same static
  result: the same route counts, and the largest delays differ by at most 0.2 min. The applied rule needs no cap, so I kept it.

**About speeds near 100 km/h.**

- These are bus-only links with no real road. Their speed only makes up for the detour in the network route.
- The network builder already treats them this way. Of the other 175 artificial bus links:
  - 43 have infinite speed;
  - the 132 others have a median of 72 km/h;
  - 36 are above 100 km/h, up to 601 km/h.
- Decision 3 says the other bus links have 22–72 km/h. That range does not hold for the artificial ones.

**Result.**

- **New speeds.** 34 links get 6–98 km/h. Per link, the CSV gives the speed, the route segment that set it and
  whether it was widened.
- **One link unchanged.** `pt_2069626_8504543` (1,057 m) is used by no route in either schedule, so it stays at
  3.6 km/h. This has no effect.
- **File content.** The file differs from the original in 34 lines, only in their `freespeed` attribute
  (checked by the script). The gzip bytes differ because the file was recompressed.

### 3.2 Static check, before and after

The check covers every bus route with departures in both schedules: 364 routes, with 3,602 departures in the
reference and 3,530 in the Le Locle schedule. It has two parts:

- **Free flow (as asked).** Free-flow driving time from the first to the last stop against the scheduled
  time.
- **Stop by stop (added).** The run is also simulated stop by stop, as the QSim does it, without traffic or
  boarding times. The bus waits when early and leaves on arrival when late. The figure is the largest delay at
  any stop.

The table gives the reference schedule. The Le Locle schedule has the same route counts with fewer departures.

| Routes (departures) | Before | After | After, +1 s per link |
|---|---:|---:|---:|
| Free flow first to last stop more than 2 min slower than the timetable | 21 (219) | **2 (4)** | 2 (4) |
| … of which use the slow links | 19 | **0** | 0 |
| Simulated: more than 2 min late at some stop | 57 (499) | 47 (362) | 60 (443) |
| … of which use the slow links | 20 | 10 | 12 |

**Remaining late routes that use the slow links.** They are late only at stops inside a widened segment:

| Route | Runs | Largest delay at a stop | At the end of the route |
|---|---:|---:|---:|
| 101 `4.H` | 116 | 2.2 min | 3.3–4.3 min early |
| 381 `16.H`/`18.H` | 6 | 6.2 min | 1.6 min late |
| 381 `24.R` | 6 | 3.8 min | early |

**Routes late for other reasons.** 37 routes are more than 2 min late at some stop but do not use the slow
links. Their delays are already in the original network and the fix leaves them unchanged:

- **Minute rounding and road speeds.** Most are 2–4 min late at an inner stop.
- **Line 371 (La Chaux-de-Fonds – Biaufond, 4 runs).** Up to 12.5 min late. Its route runs over a 6.5 km road
  link between stops 1–3 min apart.
- **Line 381 `22.R` (2 runs).** 3.8 min late.

The two routes still slower than the timetable first to last are 371 `10.R` and 381 `22.R`.

**Lines 101 and 342.** Only the variants that use the slow links change. Times are for the reference schedule.

| Line, variant | Runs | Timetable | Free flow before → after | Largest delay at a stop, before → after |
|---|---:|---:|---:|---:|
| 101 `4.H` (towards Marin) | 116 | 39–58 min | 55.6 → 21.5 min | 32–33 → 1.6–2.2 min |
| 101 `3.H` | 1 | 29 min | 50.4 → 16.3 min | 32.1 → 1.5 min |
| 101, other variants (`9.R`, `2.H`, `8.R`, `7.R`) | 121 | 14–58 min | unchanged (6.5–19.8 min) | unchanged, 1.4–2.0 min |
| 342 `32.R` | 37 (Le Locle schedule 19) | 10 min | 12.1 → 5.7 min | 6.2 → 0.4 min |
| 342 `31.R` | 2 | 8 min | 11.3 → 4.9 min | 6.2 → 0.4 min |
| 342, other variants | 124 (Le Locle schedule 70) | 4–10 min | unchanged | unchanged, ≤ 2.5 min |

**Limits of the static check.**

- No traffic and no boarding times, so real runs will be slower.
- Early buses wait at stops, so a faster link never makes a bus leave a stop early.

## 4. Open points for Hatim

1. **Rule for the problem cases.** Widen forward (applied) or cap at 100 km/h. Both give the same result. The
   cap is the simpler sentence for the report; to switch, rerun with `--rule cap`.
2. **Line 381 `16.H`/`18.H`: up to 6 min late at inner stops (6 runs a day).** No speed up to 100 km/h fixes
   this, because the network route detours and several stops share the same minute. A real fix would re-match
   these routes to the road network, which is out of scope. Proposal: report it as a model limit.
3. **Delays not caused by these links** (section 3.2) stay as they are. None is on line 342. On line 101 they
   are at most 2.0 min.
4. **Vehicle attributes.** Length 18 m and pce 0.28 were copied from `Bus` as decided. This is unchanged from
   the old runs.

## 5. Rerun

```bash
cd ~/projects/AgentBased/abmt-2026/assignment3_analysis
../../.venv/bin/python combined_setup/transit_vehicles_by_line.py
../../.venv/bin/python combined_setup/network_artificial_fixed.py      # --rule cap, --max-speed-kmh N
```
