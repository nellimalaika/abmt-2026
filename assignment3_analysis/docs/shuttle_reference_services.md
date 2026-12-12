# Swiss on-demand services: reference figures

ABMT 2026, group 1, 10 December. These figures come from Swiss on-demand services that exist or are
planned. They serve three purposes:

1. the demand target for the shuttle constant ([shuttle_calibration.md](shuttle_calibration.md));
2. a plausibility check of the fleet size;
3. the cost rates, still open in `shuttle_results.py`.

**Sources:**
- **Bern:** "On-Demand Kanton Bern, Zwischenbericht Phase 1" by Metron and Trafiko for the regional
  transport conferences of the canton of Bern, 7 February 2024, 80 pages.
  [Link](https://www.seeland-biel-bienne.ch/fileadmin/PDF/Themen/Oeffentlicher_Verkehr/Regionale_Verkehrskonferenz_Biel-Seeland-Berner_Jura/Studien/Mobility-On-Demand/Bericht_On-Demand-Bern_240207.pdf).
  It contains a talk on best practice (annex 1, 14 September 2023), the canton's requirements (annex 2,
  17 January 2024) and draft fact sheets for six planned services (31 January 2024).
- **MyShuttle:** "MyShuttle: Abschlussbericht" by the SBB project consortium, 30 April 2020, 67 pages.
  [Link](https://www.astra.admin.ch/dam/it/sd-web/KdUjxBuOi31g/sbb-myshuttle-abschlussbericht.pdf).
- **Others:** the web sources in [shuttle_calibration.md](shuttle_calibration.md), section 8.

Both PDFs were downloaded on 10 December 2026 to a temporary folder (not in the repository). The text was
extracted with `pdftotext`. In this document, "Bern, slide n" means a slide of annex 1. "Fact sheet n"
means a slide of the draft fact sheets.

## 1. In short

- **Demand per resident:** the only Swiss rates measured per resident are PubliCar Appenzell (4.6
  passengers a day per 1,000 residents, 2022) and EBuxi Herzogenbuchsee (9–12). One planning estimate
  (Huttwil) gives 5.5. Our recommended main case of 10 per 1,000 sits at the upper end of the measured
  rates. That is plausible because our shuttle charges the normal public transport fare and has no
  surcharge.
- **Passengers per vehicle and day:**
  - Measured services carry 20–50 (EBuxi 40–50, with 2 vehicles for an area of our size).
  - The canton of Bern requires at least 32 to co-fund a service.
  - Our main runs at constant 0 had about 170 per vehicle (1,000 requests, 6 vehicles). That is more
    than three times any measured Swiss service, which adds to the case for calibrating the constant.
  - At the calibrated demand (about 84 a day), 2 vehicles give 42 per vehicle, like EBuxi. 3 vehicles
    give 28, below the canton's minimum.
- **Costs, human-driven:** about CHF 50–70 per vehicle-hour with professional drivers (PostAuto
  planning estimates). About CHF 30–35 with volunteer or citizen-bus drivers (mybuxi). Drivers are about
  two thirds of the cost.
- **Costs, automated:** MyShuttle, a 2019 pilot with a safety driver on board, cost about CHF 100 per
  vehicle-hour, plus CHF 350,000 of one-off costs. Early automated pilots therefore cost more than
  human-driven service, not less. A mature driverless case still needs a literature rate (Bösch et al.
  2018).

## 2. The canton of Bern's requirements

- **Minimum use** (canton's letter of 17 January 2024, annex 2):
  - At least 2 passengers per 2 hours of service, i.e. 1 per hour.
  - For a service that replaces a basic offer of 8 pairs of runs (every two hours, 06:00–20:00), at
    least **32 passengers a day per vehicle**.
- **Cost recovery:** at least **15%** for small buses (same letter; strategy goals, section 4.1, p. 13).
- **Fares:** the canton co-funds a service ordered as public transport only if the Libero fare network's
  tickets and national tickets are valid (annex 2). Our shuttle's fare setting matches this.
- **Success factors** (section 2.4, p. 9):
  - an area without public transport at times, or a feeder to a main line such as the train;
  - waits of at most 15 minutes;
  - rides within 15 minutes;
  - fitting the service into the existing timetable, and adapting the existing lines.

  Our design (stops near the train hubs, maximum wait 15 minutes) follows these points.

## 3. Measured use

| Service | Passengers | Area and residents | Vehicles and hours | Fare | Per 1,000 a day | Per vehicle a day |
|---|---|---|---|---|---|---|
| EBuxi, Herzogenbuchsee and Niederönz (mybuxi) | 80–100 a day (2019/20) | two municipalities, 8,200–9,000 | 2, about 18 h a day | own fare CHF 3–5 | 9–12 | 40–50 |
| PubliCar Appenzell | 28,000 (2022) | whole canton AI, 16,578 | 3, Mon–Thu 06–19, Fri–Sat 06–23:30, Sun 07–19 | public transport ticket + CHF 5 | 4.6 | 26 |
| mybuxi Andermatt (Urserntal) | up to 70 a day | tourist valley, not given | up to 3, 06–24 | CHF 7–17 a ride | – | 23 or more |
| mybuxi Emmental | 15,000 a year | not given | 2 | own fare | – | 21, plus many rejected requests |
| PubliCar Thusis | 10,000 (2022) | Thusis region, not given | 3–4, 19:30–00:30 | public transport fare, passes valid | – | 7–9 (evenings only) |
| Pikmi, Zurich (ended) | 38,000 (2022) | part of the city | 7, 20:00–01:00 | public transport fare | – | 15 (evenings only) |
| Kollibri, Brugg region (ended) | about 25 a day (2018/19) | not published | not given | own fare | – | – |

**Sources:**
- EBuxi and Kollibri: calibration doc, section 8.
- Appenzell: Bern, slide 8. The PostAuto web page gives 22,000–25,500 a year without a year, i.e. 3.6–4.2
  per 1,000.
- Andermatt: Bern, slide 9.
- Thusis: Bern, slide 11.
- Pikmi: Bern, slide 13. Mean wait 6.6 minutes, 50% empty driving, 23% of trips pooled.
- Emmental: Bern, fact sheet 6.
- Residents of Appenzell Innerrhoden at the end of 2022: the canton's statistics.

**Failures for lack of demand:**
- A trial between Orpund and Lengnau (BE) was stopped in 2020 (Bern, regional fact sheet Biel-Seeland).
- PubliCar Vaud ends in December 2026.
- Pikmi and Kollibri ended for cost reasons.

**MyShuttle** (Zug, 2019) is no demand reference. It carried 690 passengers in the whole of 2019, a
single automated shuttle on fixed approved routes at low speed, 09:00–16:00 (section 4.1.1, figure 38,
p. 45; section 4.3, p. 60). The report itself says the bus line next to it was much faster, and most
visitors rode once to try it.

## 4. Planned services in the canton of Bern (estimates, not measured)

The planners' own estimates (draft fact sheets, 31 January 2024). Cost per vehicle-hour assumes every
vehicle runs all service hours, every day of the year.

| Fact sheet | Service | Vehicles, hours | Fare | Passengers a year | Per vehicle a day | Total cost a year | CHF per vehicle-hour | CHF per passenger | Cost recovery |
|---|---|---|---|---|---|---|---|---|---|
| 2 | **Fraubrunnen + 2 municipalities** (PubliCar, led by RBS) | 3, 05:00–01:00 (first to last train) | **public transport fare, no surcharge** | 110,000 | 100 | 1,300,000 | 59 | 12 | 15% |
| 3 | Gantrisch (PubliCar) | 3–5, varies | public transport fare (maybe + CHF 5) | 100,000 | 55–91 | 1–2 million | – | 10–20 | 20% |
| 4 | Petit-Val (PubliCar) | 1, 06–20 | public transport fare (maybe + CHF 5) | 10,000 | 27 | 350,000 | 68 | 35 | 9% |
| 5 | Langnau–Konolfingen (mybuxi) | 3, 06–24 | zone fare | 50,000 | 46 | 600,000 | 30 | 12 | 33% |
| 6 | Huttwil and 8 municipalities, about 15,000 residents (mybuxi) | 2–3 more, 18 h | zone fare | 30,000 more | 27–41 | 360,000 | 18–27 | 12 | 38% |
| 7 | Lenk–Zweisimmen | 2, 06–23 | public transport fare (maybe + CHF 5) | 30,000 | 41 | 650,000 | 52 | 22 | 14% |

**Fraubrunnen is the closest design to our shuttle:**
- **Role:** a first- and last-mile feeder that links to longer train trips. The mean combined trip is
  40 km.
- **Service and fare:** hours matched to the first and last trains, and the public transport fare
  without surcharge.
- **Cost:** the cost structure is 67% drivers, 19% vehicles, 12% administration, 2% other. Fare revenue
  is estimated at CHF 1.50 per passenger.
- **Missing:** the residents of the three municipalities are not given, so there is no rate per resident.

**Huttwil** is the only estimate per resident: 30,000 more passengers a year for about 15,000 residents
is 5.5 a day per 1,000. It is an extension of an existing service, with a cost cap of CHF 24 per resident
and year.

## 5. Costs

| Source | Kind | Driver | CHF per vehicle-hour | Note |
|---|---|---|---|---|
| mybuxi (Bern, slide 20) | measured, citizen-bus model | volunteers (CHF 50 a shift) | 35 | CHF 230,000 a year per vehicle at 18 h × 365 days, incl. vehicle depreciation, charging, operation and IT. Fares cover 50%. |
| mybuxi Andermatt (Bern, slide 9) | measured | paid | about 35 if 3 vehicles | CHF 700,000 a year, about CHF 27 per passenger |
| PostAuto/RBS fact sheets (section 4) | estimate | professional or taxi | 52–68 | Fraubrunnen 59, Lenk 52, Petit-Val 68 |
| mybuxi fact sheets (section 4) | estimate | own drivers | 18–30 | Langnau–Konolfingen 30, Huttwil 18–27 |
| MyShuttle (section 4.3, table 5, p. 60) | measured, 2019 | automated with safety driver | about 100 | CHF 211,561 a year for 8 h × 5 days a week, plus CHF 349,805 one-off |

**For `shuttle_results.py`:**
- These are all-in rates per vehicle-hour. They include vehicles, staff, administration and IT, and are
  not split into hours and kilometres.
- **Human-driven case:** CHF 60 per vehicle-hour (the professional-driver estimates) with no separate
  per-km rate is a defensible choice, and CHF 35 gives the low-cost (volunteer) case.
- **Automated case:** these sources give no mature driverless rate. Bösch et al. (2018) is still needed
  there.

**Set 11 December 2026** (Hatim): CHF 60 (human-driven) and CHF 35 (volunteer-driven) per vehicle-hour,
no per-km rate; the automated case stays empty until Bösch et al. (2018). Results:
[shuttle_fleet_runs.md](shuttle_fleet_runs.md), section 5 (main case CHF 29 per ride, CHF 17 with
volunteers).

## 6. What this means for the shuttle

- **Demand target:**
  - The measured Swiss range is 4.6 (Appenzell, door to door over a whole rural canton, CHF 5
    surcharge) to 9–12 (EBuxi, a train feeder for an area of our size, own fare).
  - 10 per 1,000 for the main case is at the upper end, justified by our cheaper fare (no surcharge,
    passes valid).
  - A low case at Appenzell's 4.6 per 1,000 (constant −3.2, extrapolated below the lowest run) would
    complete the range downwards.
- **Fleet:** at about 84 requests a day, 2 vehicles match both EBuxi (2 vehicles, same size of area) and
  the canton's minimum of 32 per vehicle. The fleet runs at the calibrated constant should test 1, 2
  and 3 vehicles.
- **Uncalibrated case:** 170 passengers per vehicle and day at constant 0 is far above every measured
  Swiss service (20–50) and the most optimistic plan (Fraubrunnen, 100). This supports treating it as an
  upper bound only.
