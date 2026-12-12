# All-in bus cost rate for the removed line-342 runs (Le Locle)

Written 12 December 2026 for decision 10 of `consolidation_nelli_hatim.md`. All sources were accessed on
12 December 2026. Machine-readable copy of the chosen values: `../combined/bus_cost_rate.json`.

## 1. In short

| | Value | Basis |
|---|---|---|
| **Chosen rate per bus-km** | **CHF 12.1** (2023 prices) | transN's own road-sector charges of CHF 64 million (2023) divided by its 5.29 million bus and trolleybus km (2023) |
| **Chosen rate per production hour** | **CHF 188** (about CHF 244 per timetable hour) | Derived, not published: the km rate times line 342's own speed (200 km in 12.9 production hours) |
| **Production-hour factor** | **1.30** (range 1.09–1.82 for 5–95% of Swiss bus lines) | BAV benchmarking 2021: median timetable efficiency 77% (timetable hours ÷ production hours) |
| **Range per bus-km** | **CHF 7.0 – 12.1** | Low: national diesel-bus statistics for regional lines (2019, to 2023 prices). High: transN |
| **Daily bus cost of the 72 runs** | **CHF 2,420** (range CHF 1,390 – 2,420; hourly cross-check CHF 3,270) | 200 bus-km, 9.9 timetable hours, 12.9 production hours |

What the rate includes: all charges of the transN road sector: driving staff, vehicles (depreciation,
maintenance, energy), depots and administration. It is therefore comparable with the shuttle's all-in
CHF 60 (CHF 35 with volunteers) per vehicle-hour. How firm it is: section 7.

The earlier planning figure in decision 10 (CHF 5–8 per km, so CHF 1,000–1,600 for the 72 runs) is below the
national statistics (2023 prices) and well below transN's own figure. Only the BAV's illustrative example line
(CHF 5.24) and one small regional operator (CHF 6.45 per km, Grenchen, 2023) are as low.

## 2. Chosen rate: transN's own figures

transN does not publish a cost per km or per hour. Its annual reports show company-wide accounts and
vehicle-km per vehicle type, and the canton's audit follow-up gives the road-sector charges separately.
The rate is the ratio of the two:

| Item | Value | Source |
|---|---|---|
| Charges of the road sector in 2023 (urban and regional bus and trolleybus, "transport conventionné") | CHF 64 million (rounded in the source) | [S1] p. 3, section 3 |
| Buses, 2023: 105 vehicles | 3,933,649 km | [S2] p. 14, table "Km parcourus en 2023" |
| Trolleybuses, 2023: 41 vehicles | 1,358,567 km | [S2] p. 14 |
| Sum (funiculars, 111,518 km, left out) | 5,292,216 km | calculation |
| **Rate** | **64,000,000 ÷ 5,292,216 = CHF 12.09 per km** | calculation |

Short quote from [S1]: "64 MCHF2023 de charges pour le secteur routier". The same page puts the rail
passenger service at CHF 22 million and the rail infrastructure at CHF 14 million (2024), so the road figure is
not the company total (CHF 111.7 million in 2023, [S2] "Chiffres-clés au 31.12.2023", PDF p. 4).

Sensitivity of the ratio:

- The source rounds to whole millions: CHF 63.5–64.5 million gives CHF 12.0–12.2 per km.
- If the funicular km are counted too: CHF 11.8 per km.
- The road sector includes trolleybuses, which cost more per km than buses. Line 342 is assumed to be a
  plain bus line (not checked). Assuming trolleybuses cost 1.54 times a bus per km (ratio 13.96 ÷ 9.08 from the Federal Statistical
  Office, [S8], different scope) would give about CHF 10.6 per bus-km. This is an illustration, not a figure
  from transN; it is not used for the chosen rate.
- The km are "km parcourus", presumably all vehicle-km including empty runs to and from the depot. Per
  productive km the rate would be a few percent higher. Not corrected.

## 3. Range from other Swiss sources

| Source | Scope, year | CHF per km | In 2023 prices (+8.7%) |
|---|---|---|---|
| [S3] Federal Council report, table 2, p. 13 | Regional diesel bus lines, all Switzerland, 2019: CHF 1,189.6 million ÷ 177.95 million km (all bus types) | 6.69 | 7.26 |
| [S3] same table | Regional, standard bus only: CHF 600.0 million ÷ 93.8 million km | 6.39 | **6.95** |
| [S3] same table | Local-traffic diesel bus lines (sample, 70–80% of Swiss local traffic), 2019: CHF 896.2 million ÷ 100.9 million km | 8.88 | 9.65 |
| [S3] same table | Local, standard bus only: CHF 249.4 million ÷ 30.4 million km | 8.20 | **8.91** |
| [S4] BAV benchmarking, Table 1 (p. 27) | Two illustrative example lines, partly harmonised (not a rate) | 5.24 and 7.16 | not escalated |
| [S5] Bus Grenchen-Solothurn, annual report 2023, p. 7 | One regional operator, "Aufwand pro km" from the financial accounts, 2023 | 6.45 | 6.45 |
| **transN** [S1, S2] | Road sector, 2023 | **12.09** | 12.09 |

How to read it:

- The federal table defines "coûts complets" as vehicle investment and maintenance, energy, charging
  infrastructure, driving staff, administration and other overheads ([S3] footnote 5). The km are "courses-km",
  that is, timetable km. This matches the all-in idea of decision 10.
- Escalation to 2023: the 2019 values are multiplied by 1.021^4 = 1.087. The 2.1% per year is the sector's
  growth of public subsidies at constant service over the last ten years, quoted in [S1] p. 4. It is a proxy
  for cost growth, not a cost index. The unescalated 2019 values are the "CHF per km" column.
- transN is 36% above the national local standard-bus rate and 74% above the regional one. Context: transN's
  subsidies grew by 2.7% a year over 2012–2024 against 2.1% for the sector at constant service, concentrated
  in 2020–2024 ([S1] p. 4), and its total charges rose from CHF 87.7 million (2019) to CHF 111.7 million
  (2023) ([S6] Figure 1, p. 4). The audit also found a low utilisation of buses and 13 bus types in the fleet
  ([S6] pp. 6–8), which raises cost per km.
- Which end suits Le Locle: line 342 is a town line, so the local-traffic values (8.9) are the natural
  national comparison and the regional ones (7.0) a lower bound. Whether the canton classes line 342 as urban
  or regional traffic, and whether it is run with diesel buses (the federal table covers diesel lines only),
  was not checked.

The range used in the JSON is the low end of the regional national benchmark (CHF 7.0) to transN (CHF 12.1).

## 4. Production hours and turnaround

transN publishes no hours. The Swiss definitions, from the BAV's manual of indicators and key figures
([S7], version 3.0 of 1 April 2026, pp. 7–9 and 14):

- Timetable hours (heures de l'horaire) are the published running times of the runs, without turnaround.
- Production hours (heures productives) are timetable hours plus turnaround time at the termini
  (rebroussement, at most 128 minutes per turnaround for buses), without empty runs to and from the depot.
- "Timetable efficiency" (efficacité de l'horaire) is timetable hours ÷ production hours, so
  **production hours = timetable hours ÷ efficiency**. The BAV's cost indicators CC/km and CC/h.prod. are
  full cost per productive km and per production hour.

The only published distribution of this ratio for Swiss buses is in the BAV benchmarking report ([S4], p. 15,
Figure 2, 1,160 bus lines used, BAV plan data 2020):

| Percentile of lines | Min | 1% | 5% | median | mean | 95% | 99% | Max |
|---|---|---|---|---|---|---|---|---|
| Timetable efficiency | 37% | 45% | 55% | **77%** | 76% | 92% | 97% | 100% |
| Production-hour factor (1 ÷ efficiency) | 2.70 | 2.22 | 1.82 | **1.30** | 1.32 | 1.09 | 1.03 | 1.00 |

The same figure gives the median "Umlaufgeschwindigkeit" (production km ÷ production hours) as 21 km/h
(5%: 13 km/h, 95%: 31 km/h; [S4] p. 14).

Check against the scenario: 200 bus-km in 9.9 timetable hours is 20.2 km/h. About 2 buses in service over
the 6-hour window (hand-over of the line analysis) is 12 vehicle-hours, a factor of 1.21 and 16.7 km/h. With
the national median factor 1.30 the speed is 15.5 km/h. Both lie in the slow half of Swiss bus lines.
**Chosen factor 1.30** (published), with 1.21 as the scenario-based alternative. Production hours of the
72 runs: 9.9 × 1.30 = 12.9 h (12.0 h with 1.21).

## 5. Rate per production hour

Because transN does not publish hours, the hourly rate is derived:

- **Chosen (line-specific):** CHF 12.09 per km × 200 km ÷ 12.87 production hours = **CHF 188 per production
  hour**, or CHF 244 per timetable hour. It carries the same uncertainty as the km rate plus the production
  factor, and is not an independent estimate.
- **Cross-check A (transN average at the national speed):** CHF 12.09 × 21 km/h (BAV median, [S4] p. 14) =
  CHF 254 per production hour. If transN's own average speed is 18 km/h the value is CHF 218, at 24 km/h CHF 290.
  Applied to 12.9 production hours: CHF 3,270 a day. This treats an hour on line 342 as an average transN hour.
  It is the upper cross-check because the national median speed is a guess for transN.
- **Cross-check B (national local standard bus):** CHF 8.91 × 21 km/h = CHF 187 per production hour, which agrees
  with the chosen CHF 188.
- **Shuttle comparison:** CHF 60 per vehicle-hour (CHF 35 with volunteers) against CHF 188 for the bus.

## 6. Application to the 72 removed runs (about 200 bus-km, 9.9 timetable hours)

| Case | Rate | Calculation | CHF per day | CHF per production hour |
|---|---|---|---|---|
| Low: national regional standard bus, 2023 prices | 6.95 per km | 200 km × 6.95 | **1,390** | 108 |
| National local standard bus, 2023 prices | 8.91 per km | 200 km × 8.91 | 1,780 | 138 |
| transN, trolleybus premium removed (illustration) | 10.6 per km | 200 km × 10.6 | 2,125 | 165 |
| **Central: transN own** | **12.09 per km** | 200 km × 12.09 | **2,420** | **188** |
| Upper cross-check: transN average hour | 254 per production hour | 12.87 h × 254 | 3,270 | 254 |

Reading: the daily bus cost saved by removing the 72 runs lies between **CHF 1,390 and 2,420**, with
CHF 2,420 (transN's own all-in figure) as the central value, and up to about CHF 3,300 if an hour on this slow
line costs the transN average. The figures are per day with the 09:00–15:00 window in operation.

Two points when this is set against the shuttle (decision 10: about CHF 750 a day for 2 vehicles over 6.25 h
at CHF 60, CHF 438 with volunteers at CHF 35):

- The rate is all-in, including depreciation, interest and overhead. If the buses and drivers are not released
  (fleet, depot and staff stay), only the running costs are saved in the short run. In the national average
  line structure of [S4] (Figure 1, p. 7, Rapp Trans 2015) driving staff are 48%, vehicle running and
  maintenance 20% and fuel 8%, together about three quarters. As an illustration that would be 0.76 × 2,420 =
  about CHF 1,840 a day. This structure is the national average, not transN's.
- The saved cost of empty runs to and from the depot for the removed runs is not included.

## 7. How firm the numbers are

- **CHF 12.1 per km (transN):** moderately firm. Both inputs are official and from the same year, but they come
  from two documents, the numerator is rounded to whole millions, the scope of "secteur routier" (funiculars,
  traffic-control centre, share of overhead, trolleybus overhead lines) is not spelled out, and it is a
  company average, not line 342. Treat it as ±10% at best, with a downside risk of about CHF 10.6 if the
  trolleybus share is large.
- **CHF 188 per production hour:** weaker, because it is derived from the km rate and the production factor.
- **Production factor 1.30:** firm as a national statistic, wide spread between lines (1.09–1.82). Line 342 may
  be nearer 1.2 (scenario check).
- **Low end CHF 7.0 per km:** firm as 2019 statistics from the BAV's full survey of regional lines; the
  escalation to 2023 is an assumption (2.1% a year).
- **Not found:** transN production hours, a transN cost per line or per bus-km published by transN itself, the
  cantonal bus master-plan diagnostic (see section 9), a BAV average "CC/km" for recent years (the BAV page on
  key figures lists only the 2021 benchmarking report, the 2017 guideline and a web-application handbook).

## 8. Sources

All accessed 12 December 2026.

- **[S1]** Canton of Neuchâtel / transN, "Suites données à l'audit transN: Synthèse des travaux" (status August
  2025), p. 3 of 7, section 3 "Contexte" (road sector CHF 64 million of charges in 2023; split about 50% urban,
  50% regional); p. 4 for the 2.1% and 2.7% per year. Retrieved from
  `https://www.ne.ch/sites/default/files/migration/medias/Documents/25/10/Synthese_travaux_AUDIT_transN.pdf`
  (the address `https://www.ne.ch/medias/Documents/25/10/Synthese_travaux_AUDIT_transN.pdf` returned an HTML
  page on this date).
- **[S2]** transN, Rapport de gestion 2023, p. 14 (table "Km parcourus en 2023") and "Chiffres-clés au
  31.12.2023" (PDF p. 4; total charges CHF 111,674,594).
  `https://www.transn.ch/fileadmin/transn/pdf/RapportsGestion/RA_2023_prod_ld_pp.pdf`. The 2022 and 2025
  reports give the same table for those years (buses 3.86 and 3.83 million km, trolleybuses 1.33 and 1.55
  million km), so 2023 is not an outlier. They were not used for costs because no road-sector charges are
  published for those years.
- **[S3]** Swiss Federal Council, "Encourager le passage des véhicules de transport public aux énergies
  propres", report on postulate 19.3000, 12 March 2020, p. 13 of 68, Table 2 (data 2019, BAV and OFEN/UTP
  survey). `https://www.parlament.ch/centers/eparl/curia/2019/20193000/Bericht%20BR%20F.pdf`. Diesel bus lines
  only.
- **[S4]** Rapp Trans AG for the BAV, "Benchmarking öV Schweiz: Schlussbericht", 20 July 2021: p. 7 Figure 1
  (cost structure), pp. 14–16 Figure 2 (distributions of speed and timetable efficiency), p. 27 Table 1
  (example lines 5.24 and 7.16 per km). `https://www.bav.admin.ch/dam/de/sd-web/L5ZCwuJFFNAT/schlussbericht-benchmarking-oev-schweiz.pdf`
- **[S5]** Busbetrieb Grenchen und Umgebung (BGU), Geschäftsbericht 2023, p. 7 "BGU in Zahlen", Kennzahlen
  (Fibu): Aufwand pro km 6.450 (2023), 6.248 (2022). `https://bgu.ch/images/content/Geschaeftsberichte/Geschaeftsbericht2023BGU.pdf`
  The report does not say whether km are timetable km.
- **[S6]** FJA / Pryo Consult, transN audit phase 2, Figure 1, p. 4 (charges 2018 to budget 2024). Read from the
  Internet Archive copy
  `https://web.archive.org/web/2025id_/https://www.ne.ch/medias/Documents/25/10/Rapport_AUDIT_FJA_PRYO_%20transN_Phase_2.pdf`.
  Used for the cost trend and the fleet and utilisation findings. It contains no cost per km or per hour; the
  pages are stamped "confidentiel", so do not quote it in the report without checking.
- **[S7]** BAV, "Manuel Indicateurs et chiffres-clés", version 3.0, 1 April 2026, pp. 7–8 (total hours,
  production hours, timetable hours) and p. 14 section 6.2 (indicators CC/km, CC/h.prod., timetable
  efficiency). `https://www.bav.admin.ch/dam/fr/sd-web/QAo4P8DMYQty/manuel_indicateurs_et_chiffres_cles.pdf`.
  The same definitions, with the 128-minute rule, are in the BAV "Leitfaden Kennzahlen RPV", version 2/2017,
  p. 19: `https://www.bav.admin.ch/dam/de/sd-web/Hc3IIxfRF-WY/leitfaden_kennzahlen_rpv.pdf`.
- **[S8]** Federal Statistical Office, "Coûts et financement des transports, année 2010" (2015), Table T 6.2:
  bus CHF 9.08 and trolleybus CHF 13.96 per course-km. Total social costs including infrastructure and
  external costs, so not used as a rate; only the trolleybus-to-bus ratio is used in the illustration in
  section 2. `https://www.bfs.admin.ch/bfsstatic/dam/assets/4282181/master`

## 9. What was tried and not available

- The cantonal bus master-plan diagnostic (SCTR, 13 February 2024,
  `.../plan_directeur_cantonal_transports_publics_partie_bus_diagnostic_240213.pdf`): the server returned an
  HTML page or "not found" under every address tried. It may contain a cost per km for the canton's bus
  lines; worth retrying later or asking the canton's transport service.
- The same ne.ch address for the audit synthesis returns an HTML page, which is why section 8 gives the
  "migration" address.
- The transN audit phase 2 has no unit costs. The French version of the BAV benchmarking report was not read
  (same report as the German one). The arithmetic in sections 2–6 is simple enough to check by hand.
