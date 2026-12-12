#!/usr/bin/env python3
"""Lokale, vereinfachte Auftragsvorpruefung fuer Le Locle / Linie 342 09-15.

Zeitlich geordnete Einfuegeheuristik mit Pooling, Kapazitaet und festgehaltener
begonnener Fahrt zum naechsten Halt. Keine MATSim-Simulation, Moduswahl oder
Anschlussgarantie. Originaldateien werden nur gelesen, neue Aggregate geschrieben.
Es werden keine Personenkennungen oder individuellen Teilfahrten exportiert.
"""

import argparse
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from html import escape
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys
import webbrowser

sys.dont_write_bytecode = True
PLAN_SHA = 'd47b33a90aab3d73519462672f67cd436864e0988d44a2b7a3b17748f699a4c3'
EPS = 1e-7


@dataclass(frozen=True)
class Request:
    id: int
    origin: str
    destination: str
    release: float
    bus_wait: float
    bus_ride: float


@dataclass(frozen=True)
class Action:
    request: int
    pickup: bool
    stop: str


@dataclass(frozen=True)
class Step:
    action: Action
    leg_start: float
    arrival: float
    departure: float
    distance: float


@dataclass
class Vehicle:
    id: int
    stop: str
    ready: float
    schedule: list = field(default_factory=list)
    onboard: dict = field(default_factory=dict)
    distance: float = 0.0
    empty_distance: float = 0.0
    driving: float = 0.0
    dwell: float = 0.0
    max_occupancy: int = 0


class Roads:
    def __init__(self, rows, factor):
        self.factor = factor
        self.rows = {}
        for r in rows:
            k = r['von_id'], r['nach_id']
            if k in self.rows:
                raise ValueError('Doppeltes Haltepaar in der Matrix.')
            if r['status'] == 'berechenbar':
                t, d = float(r['fahrzeit_frei_s']), float(r['distanz_m'])
                if not all(math.isfinite(v) and v >= 0 for v in (t, d)):
                    raise ValueError('Ungueltige Netzzeit oder Distanz.')
                self.rows[k] = (t * factor, d)
            else:
                self.rows[k] = None

    def get(self, a, b):
        return self.rows.get((a, b))


@dataclass(frozen=True)
class Rules:
    capacity: int = 4
    dwell: float = 15.0
    max_wait: float = 600.0
    max_extra: float = 300.0
    begin: float = 9 * 3600.0
    booking_end: float = 15 * 3600.0
    end: float = 15 * 3600.0 + 15 * 60.0


def evaluate(vehicle, actions, now, requests, roads, rules):
    """Bewertet nur bekannte Auftraege; eine begonnene erste Etappe bleibt fest."""
    locked = bool(vehicle.schedule and vehicle.schedule[0].leg_start < now - EPS)
    if locked and (not actions or actions[0] != vehicle.schedule[0].action):
        return None
    time = vehicle.schedule[0].leg_start if locked else max(now, vehicle.ready, rules.begin)
    position, onboard, result = vehicle.stop, dict(vehicle.onboard), []
    for action in actions:
        road = roads.get(position, action.stop)
        if road is None:
            return None
        travel, distance = road
        arrival, departure = time + travel, time + travel + rules.dwell
        request = requests[action.request]
        if action.pickup:
            if action.request in onboard or departure < request.release - EPS:
                return None
            if departure > request.release + rules.max_wait + EPS:
                return None
            onboard[action.request] = departure
            if len(onboard) > rules.capacity:
                return None
        else:
            if action.request not in onboard:
                return None
            direct = roads.get(request.origin, request.destination)
            if direct is None:
                return None
            ride = arrival - onboard.pop(action.request)
            if ride < -EPS or ride > direct[0] + rules.max_extra + EPS:
                return None
        if departure > rules.end + EPS:
            return None
        step = Step(action, time, arrival, departure, distance)
        if locked and not result:
            old = vehicle.schedule[0]
            if any(abs(a - b) > EPS for a, b in (
                    (step.leg_start, old.leg_start), (step.arrival, old.arrival),
                    (step.departure, old.departure), (step.distance, old.distance))):
                raise ValueError('Eine begonnene Etappe wuerde unerwartet veraendert.')
        result.append(step)
        time, position = departure, action.stop
    if onboard:
        return None
    return result


def advance(vehicle, now, requests, roads, rules, completed):
    while vehicle.schedule and vehicle.schedule[0].departure <= now + EPS:
        step = vehicle.schedule.pop(0)
        empty = not vehicle.onboard
        vehicle.distance += step.distance
        vehicle.empty_distance += step.distance if empty else 0.0
        vehicle.driving += step.arrival - step.leg_start
        vehicle.dwell += step.departure - step.arrival
        a = step.action
        r = requests[a.request]
        if a.pickup:
            if a.request in vehicle.onboard:
                raise ValueError('Doppelter Einstieg.')
            wait = step.departure - r.release
            if wait < -EPS or wait > rules.max_wait + EPS:
                raise ValueError('Wartezeitregel im ausgefuehrten Ablauf verletzt.')
            vehicle.onboard[a.request] = step.departure
            vehicle.max_occupancy = max(vehicle.max_occupancy, len(vehicle.onboard))
            if len(vehicle.onboard) > rules.capacity:
                raise ValueError('Kapazitaet im ausgefuehrten Ablauf verletzt.')
        else:
            if a.request not in vehicle.onboard or a.request in completed:
                raise ValueError('Ausstieg ohne passenden Einstieg oder doppelte Bedienung.')
            pickup = vehicle.onboard.pop(a.request)
            ride = step.arrival - pickup
            direct = roads.get(r.origin, r.destination)
            if direct is None or ride > direct[0] + rules.max_extra + EPS or ride < -EPS:
                raise ValueError('Umwegregel im ausgefuehrten Ablauf verletzt.')
            completed[a.request] = {'wait': pickup - r.release, 'ride': max(0.0, ride),
                                    'extra': max(0.0, ride - direct[0])}
        vehicle.stop, vehicle.ready = a.stop, step.departure


def avg(values):
    return statistics.mean(values) if values else None


def percentile(values, q):
    if not values:
        return None
    a = sorted(values)
    x = (len(a) - 1) * q
    lo, hi = math.floor(x), math.ceil(x)
    return a[lo] + (a[hi] - a[lo]) * (x - lo)


def replay(request_list, roads, rules, fleet, depot):
    requests = {r.id: r for r in request_list}
    if len(requests) != len(request_list):
        raise ValueError('Doppelte interne Anfragekennung.')
    vehicles = [Vehicle(i + 1, depot, rules.begin) for i in range(fleet)]
    accepted, rejected, completed = set(), Counter(), {}
    for r in sorted(request_list, key=lambda x: (x.release, x.id)):
        now = r.release
        for v in vehicles:
            advance(v, now, requests, roads, rules, completed)
        if not rules.begin <= r.release < rules.booking_end:
            rejected['anfrage_ausserhalb_buchungsfenster'] += 1
            continue
        if roads.get(r.origin, r.destination) is None:
            rejected['direkter_weg_unbekannt'] += 1
            continue
        best = None
        for v in vehicles:
            actions = [s.action for s in v.schedule]
            locked = int(bool(v.schedule and v.schedule[0].leg_start < now - EPS))
            old_end = v.schedule[-1].departure if v.schedule else max(now, v.ready, rules.begin)
            for i in range(locked, len(actions) + 1):
                with_pickup = actions[:i] + [Action(r.id, True, r.origin)] + actions[i:]
                for j in range(i + 1, len(with_pickup) + 1):
                    proposed = with_pickup[:j] + [Action(r.id, False, r.destination)] + with_pickup[j:]
                    trial = evaluate(v, proposed, now, requests, roads, rules)
                    if trial is None:
                        continue
                    pickup = next(s.departure for s in trial if s.action.request == r.id and s.action.pickup)
                    score = (trial[-1].departure - old_end, pickup - r.release, v.id, i, j)
                    if best is None or score < best[0]:
                        best = score, v, trial
        if best is None:
            rejected['heuristik_keine_zulaessige_einfuegung'] += 1
        else:
            best[1].schedule = best[2]
            accepted.add(r.id)
    for v in vehicles:
        advance(v, math.inf, requests, roads, rules, completed)
    if set(completed) != accepted or len(completed) + sum(rejected.values()) != len(request_list):
        raise ValueError('Anfragenbilanz stimmt nicht.')
    waits = [c['wait'] / 60 for c in completed.values()]
    rides = [c['ride'] / 60 for c in completed.values()]
    delta = [(completed[i]['wait'] + completed[i]['ride'] - requests[i].bus_wait - requests[i].bus_ride) / 60
             for i in completed]
    summary = {'flotte_modell': fleet, 'plaetze_pro_fahrzeug_modell': rules.capacity,
        'fahrzeitfaktor_annahme': roads.factor, 'depot_halt_id': depot,
        'anfragen_n': len(request_list), 'bedient_n': len(completed),
        'nicht_bedient_n': sum(rejected.values()),
        'bedient_pct': 100 * len(completed) / len(request_list) if request_list else None,
        'wartezeit_mittel_min_bediente': avg(waits),
        'wartezeit_p95_min_bediente': percentile(waits, .95),
        'wartezeit_max_min_bediente': max(waits) if waits else None,
        'zeit_an_bord_mittel_min_bediente': avg(rides),
        'umweg_max_min_bediente': max((c['extra'] / 60 for c in completed.values()), default=None),
        'bus_wartezeit_mittel_min_gleiche_teilfahrten': avg([requests[i].bus_wait / 60 for i in completed]),
        'bus_warten_plus_bord_mittel_min_gleiche_teilfahrten': avg([(requests[i].bus_wait + requests[i].bus_ride) / 60 for i in completed]),
        'shuttle_warten_plus_bord_mittel_min_bediente': avg([(c['wait'] + c['ride']) / 60 for c in completed.values()]),
        'zeitdifferenz_shuttle_minus_bus_mittel_min_bediente': avg(delta),
        'bediente_schneller_n': sum(d < -EPS for d in delta),
        'bediente_langsamer_n': sum(d > EPS for d in delta),
        'bediente_gleich_n': sum(abs(d) <= EPS for d in delta),
        'fahrzeug_km_ohne_depot_rueckkehr': sum(v.distance for v in vehicles) / 1000,
        'leer_km_ohne_depot_rueckkehr': sum(v.empty_distance for v in vehicles) / 1000,
        'fahrstunden_ohne_depot_rueckkehr': sum(v.driving for v in vehicles) / 3600,
        'haltestunden': sum(v.dwell for v in vehicles) / 3600,
        'max_besetzung_modell': max((v.max_occupancy for v in vehicles), default=0),
        'letztes_fahrtende_s': max((v.ready for v in vehicles if v.distance or v.dwell), default=None)}
    return summary, dict(rejected)


def load_planner(path):
    import hashlib
    if hashlib.sha256(path.read_bytes()).hexdigest() != PLAN_SHA:
        raise ValueError('Bitte die unveraenderte Datei le_locle_planung.py aus dem letzten Schritt verwenden.')
    spec = importlib.util.spec_from_file_location('_locle_planung_basis', path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def sample_config(simulation):
    import gzip
    import xml.etree.ElementTree as ET
    files = [p for p in simulation.glob('*output_config.xml*') if p.is_file()
             and p.name.endswith(('.xml', '.xml.gz'))]
    if len(files) != 1:
        raise ValueError('output_config.xml nicht eindeutig gefunden.')
    path = files[0]
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rb') as f:
        root = ET.parse(f).getroot()
    for e in root.iter():
        e.tag = e.tag.rsplit('}', 1)[-1]
    values = {m.get('name') + '.' + p.get('name'): p.get('value')
              for m in root.findall('module') for p in m.findall('param')
              if (m.get('name'), p.get('name')) in {
                  ('eqasim', 'sampleSize'), ('qsim', 'flowCapacityFactor'),
                  ('qsim', 'storageCapacityFactor')}}
    if not math.isclose(float(values.get('eqasim.sampleSize', 'nan')), .1, abs_tol=1e-12):
        raise ValueError('Diese Vorpruefung erwartet die bestaetigte 10%-Konfiguration.')
    return path, values


def collect(args, helper):
    basis, simulation = args.basis.expanduser().resolve(), args.simulation_dir.expanduser().resolve()
    plan, trips, rows, mappings, old_qa, demand_dir = helper.prepare(basis)
    if args.planung_dir:
        folder = args.planung_dir.expanduser().resolve()
    else:
        found = sorted(p.parent for p in (basis / 'planung_342_09_15').glob('*/08_pruefprotokoll.json'))
        if not found:
            raise ValueError('Zuerst le_locle_planung.py ausfuehren.')
        folder = found[-1]
    audit = helper.read_json(folder / '08_pruefprotokoll.json')
    if audit.get('original_entwurf_sha256') != helper.digest(basis / 'analyse_341_342.json'):
        raise ValueError('Der Planungsordner gehoert zu einer anderen Ausgangsanalyse.')
    if audit.get('netz_sha256') != old_qa['netz_sha256'] or helper.digest(simulation / 'output_network.xml.gz') != old_qa['netz_sha256']:
        raise ValueError('Die Fahrzeitmatrizen passen nicht zum aktuellen Strassennetz.')
    config_path, config_values = sample_config(simulation)
    rows = sorted(rows, key=lambda r: (helper.number(r['wartebeginn_s']) if r['wartebeginn_s'] else math.inf,
                                        helper.key(r), helper.number(r['einstieg_s'])))
    requests = []
    for i, r in enumerate(rows):
        if not r['wartebeginn_s'] or not r['wartezeit_s']:
            raise ValueError('Unbekannter Anfragezeitpunkt: keine Ersetzung durch Einstieg oder null.')
        release, board = helper.number(r['wartebeginn_s']), helper.number(r['einstieg_s'])
        wait, ride = helper.number(r['wartezeit_s']), helper.number(r['teilfahrtdauer_s'])
        if min(wait, ride) < 0 or not math.isclose(board - release, wait, abs_tol=.001):
            raise ValueError('Inkonsistente Wartezeit in den Ausgangsdaten.')
        requests.append(Request(i, r['von_id'], r['nach_id'], release, wait, ride))
    stop_ids = {m['id'] for m in mappings}
    depots = sorted(m['id'] for m in mappings if 'gare/centre ville' in m['name'].casefold())
    if args.depot_id:
        if args.depot_id not in stop_ids:
            raise ValueError('--depot-id liegt nicht im ausgewaehlten Bediengebiet.')
        depots = [args.depot_id]
    if not depots:
        raise ValueError('Kein Bahnhof-Bushalt gefunden; --depot-id explizit angeben.')
    matrix_rows = {}
    expected_pairs = {(a, b) for a in stop_ids for b in stop_ids}
    for candidate in helper.CANDIDATES:
        f = folder / ('richtung_' + candidate)
        chosen = helper.read_csv(f / '01_haltezuordnung.csv')
        by_id = {m['id']: m for m in chosen}
        if set(by_id) != stop_ids or by_id[helper.PRIME]['link_id'] != candidate:
            raise ValueError('Matrix und Haltezuordnung passen nicht zur Richtungsvariante.')
        for old in mappings:
            if old['id'] == helper.PRIME:
                continue
            current = by_id[old['id']]
            if current['link_id'] != old['link_id'] or abs(float(current['anteil']) - old['anteil']) > EPS:
                raise ValueError('Eine andere Haltezuordnung wurde seit der Planung veraendert.')
        matrix_rows[candidate] = helper.read_csv(f / '02_fahrzeitmatrix.csv')
        if {(r['von_id'], r['nach_id']) for r in matrix_rows[candidate]} != expected_pairs:
            raise ValueError('Unvollstaendiger Satz von Haltepaaren.')
    return basis, folder, config_path, config_values, trips, requests, depots, matrix_rows


def run(args):
    helper = load_planner(args.planungs_skript.expanduser().resolve())
    basis, planning, config_path, config, trips, requests, depots, matrices = collect(args, helper)
    rules = Rules(capacity=args.capacity, dwell=args.stop_seconds)
    results, rejections = [], []
    for candidate, rows in matrices.items():
        for factor in (1.0, 1.25):
            roads = Roads(rows, factor)
            for depot in depots:
                for fleet in (1, 2):
                    print(f'Vorpruefung: {fleet} Fahrzeug(e), Faktor {factor}, '
                          f'Primeveres-Link {candidate}, Depot {depot}', flush=True)
                    summary, rejected = replay(requests, roads, rules, fleet, depot)
                    summary = dict(primeveres_link=candidate, **summary)
                    results.append(summary)
                    for reason, count in rejected.items():
                        rejections.append({'primeveres_link': candidate, 'flotte_modell': fleet,
                            'fahrzeitfaktor_annahme': factor, 'depot_halt_id': depot,
                            'grund': reason, 'nicht_bedient_n': count})
    output = basis / 'betriebstest_342_09_15' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    if output.resolve().is_relative_to(args.simulation_dir.expanduser().resolve()):
        raise ValueError('Ergebnisordner darf nicht im Simulationsordner liegen.')
    output.mkdir(parents=True, exist_ok=False)
    helper.write_csv(output / '01_flottenergebnisse.csv', results)
    helper.write_csv(output / '02_nicht_bedient.csv', rejections,
        ['primeveres_link','flotte_modell','fahrzeitfaktor_annahme','depot_halt_id','grund','nicht_bedient_n'])
    baseline = {'ausgewaehlte_busabfahrten': len(trips), 'beobachtete_teilfahrten': len(requests),
        'mittlere_wartezeit_min': avg([r.bus_wait / 60 for r in requests]),
        'laengste_wartezeit_min': max((r.bus_wait / 60 for r in requests), default=None),
        'wartezeiten_ueber_10min_n': sum(r.bus_wait > 600 for r in requests),
        'mittlere_zeit_an_bord_min': avg([r.bus_ride / 60 for r in requests])}
    caveats = [
        'Nur beobachtete Teilfahrten der ausgewaehlten Busabfahrten; keine Moduswahl, zusaetzliche oder bisher unbediente Nachfrage.',
        'Bestaetigter Wartebeginn wird als hypothetischer DRT-Anfragezeitpunkt angenommen. Es liegen keine echten DRT-Buchungen vor.',
        'Alle Anfragen bleiben unveraendert auf der 10%-Modellskala; ein Modellagent belegt einen Modellplatz. Keine automatische Hochrechnung von Flotte oder Kapazitaet.',
        'Greedy-Einfuegeheuristik mit Pooling, keine optimale Disposition. Nicht eingefuegt bedeutet nicht nachgewiesen unbedienbar.',
        'Max. 10 min Warten und direkte Netzzeit plus 5 min an Bord sind harte Annahmegrenzen fuer angenommene Auftraege; Ablehnungen werden separat gezaehlt.',
        'Ein Einstieg erfolgt am Ende des 15-s-Halts, Ausstieg bei Ankunft. Jeder Ein-/Ausstiegshalt wird getrennt gerechnet, auch am selben Ort.',
        'Ein begonnener Weg zum naechsten Halt bleibt fest. Hinter diesem Halt sind neue Einfuegungen moeglich; keine Rueckversetzung eines fahrenden Fahrzeugs.',
        'Faktor 1,25 ist eine unkalibrierte Fahrzeit-Sensitivitaet und wird nicht aus den QSim-Kapazitaetsfaktoren abgeleitet.',
        'Start an einem Bahnhof-Bushalt; alle passenden Modell-Halte-IDs werden getrennt getestet. Keine automatische Auswahl der besten Depotvariante.',
        'Fahrzeuge warten nach Auftraegen am letzten Halt. Keine aktive Leerumverteilung, keine Rueckkehrpflicht zum Depot. Kilometer enthalten die erste Anfahrt, keine abschliessende Depotrueckkehr.',
        'Buchungsfenster 09-15 Uhr, Fahrzeugdienst 09-15:15 Uhr sind Testannahmen. Zeitraender des verbleibenden Busangebots muessen vor einer Policy geprueft werden.',
        'Statische gerichtete Netzzeiten; Zuordnungen bleiben raeumlich zu pruefen. Die Matrix verkettet keine Abbiegevorgeschichte ueber Auftraege hinweg.',
        'Bahnanschluesse, Bahnhofsfusswege und volle Tuer-zu-Tuer-Zeiten sind nicht modelliert. Keine Anschlussgarantie.',
        'Zeitvergleiche gelten nur fuer die jeweils bedienten identischen Teilfahrten. Abgelehnte werden nicht als Nullzeit oder als Gewinner behandelt.',
        'Fahrzeugtyp, Tarif, Betriebs- und Personalkosten sind nicht festgelegt. Die Vorpruefung ist keine MATSim-Policy-Simulation.']
    audit = {'version':'1.0','modell':'Online-Einfuegeheuristik mit Pooling; statische Netzmatrix',
        'baseline':baseline, 'konfiguration':config,
        'config_sha256':helper.digest(config_path), 'planung_ordner':str(planning),
        'planung_protokoll_sha256':helper.digest(planning / '08_pruefprotokoll.json'),
        'planungs_skript_sha256':PLAN_SHA,
        'matrix_sha256':{c:helper.digest(planning / ('richtung_' + c) / '02_fahrzeitmatrix.csv') for c in matrices},
        'regeln':{'kapazitaet_modell':rules.capacity,'haltedauer_s':rules.dwell,
            'max_wartezeit_s':rules.max_wait,'max_zusaetzliche_fahrzeit_s':rules.max_extra,
            'fahrzeugdienst_von':helper.clock(rules.begin),'fahrzeugdienst_bis':helper.clock(rules.end),
            'buchung_bis_exklusiv':helper.clock(rules.booking_end)},
        'matsim_run':False,'originaldateien_unveraendert':True,'datenuebertragung':False,
        'grenzen':caveats}
    helper.write_json(output / '03_pruefprotokoll.json', audit)
    compact = [{'Primeveres-Link':r['primeveres_link'],'Depot-ID':r['depot_halt_id'],
        'Fahrzeuge':r['flotte_modell'],'Zeitfaktor':r['fahrzeitfaktor_annahme'],
        'Bedient':r['bedient_n'],'Nicht bedient':r['nicht_bedient_n'],
        'Warten Mittel [min], bediente':r['wartezeit_mittel_min_bediente'],
        'Warten Max [min], bediente':r['wartezeit_max_min_bediente'],
        'Zeitdifferenz Shuttle-Bus [min], bediente':r['zeitdifferenz_shuttle_minus_bus_mittel_min_bediente'],
        'Fahrzeug-km':r['fahrzeug_km_ohne_depot_rueckkehr'],
        'Leer-km':r['leer_km_ohne_depot_rueckkehr']} for r in results]
    baseline_table = [{'Kennzahl':k.replace('_',' '),'Wert':v} for k,v in baseline.items()]
    html = '''<!doctype html><html lang="de"><meta charset="utf-8"><title>Le Locle: Auftragsvorpruefung</title>
<style>body{font:16px system-ui,sans-serif;color:#183d43;max-width:1400px;margin:32px auto;padding:0 20px;background:#f5f8f6}.scroll{overflow-x:auto}table{border-collapse:collapse;background:white;width:100%;margin:18px 0 28px}th,td{text-align:left;vertical-align:top;padding:10px;border-bottom:1px solid #cbdcd5}th{background:#e4eee9}p,li{line-height:1.55}.note{background:#fff2cf;border-left:4px solid #c78c22;padding:15px}a{color:#07596c}</style>
<h1>Le Locle: ein oder zwei Shuttles?</h1><p>Linie 342, ausgewaehlte Busabfahrten 09–15 Uhr · Nelli Reiff &amp; Hatim Abdel Ghaffar</p>
<p class="note">Vereinfachte Auftragsvorpruefung auf der 10%-Modellskala. Keine reale Flottenempfehlung und keine MATSim-Simulation. Die Wartezeitgrenze gilt nur fuer angenommene Auftraege; nicht bediente Anfragen muessen mitbewertet werden.</p>
<h2>1 · Unveraenderte Busbasis</h2>''' + helper.table(baseline_table) + '''
<h2>2 · Annahmen fuer diesen Vergleich</h2>''' + helper.table([{'Regel':k,'Wert':v} for k,v in audit['regeln'].items()]) + '''
<p>Ein gemeinsamer Fahrzeugpool bedient die bestehenden Modellhalte der ausgewaehlten Routen. Lokale Fahrten bleiben zulaessig. Der Bahnhof ist Startposition, Anschluesse sind noch keine Dispositionsbedingung.</p>
<h2>3 · Ergebnisse aller Richtungs-, Depot- und Fahrzeitvarianten</h2>''' + helper.table(compact) + '''
<p>Negative Zeitdifferenz bedeutet weniger Warten plus Zeit an Bord fuer die jeweils bedienten identischen Teilfahrten. Nicht bediente Teilfahrten stehen daneben und sind keine Zeitersparnis. Der vollstaendige CSV-Vergleich enthaelt auch den Busmittelwert derselben Teilmenge.</p>
<h2>4 · Nicht eingefuegte Anfragen</h2>''' + helper.table(rejections) + '''
<h2>5 · So verwenden wir den Vergleich</h2><ol><li>Bedienquote und beide Primeveres-Richtungen sowie alle Depotvarianten gemeinsam beurteilen.</li><li>Wartezeiten, Zeitverluste und Fahrzeug-/Leerkilometer vergleichen; niedrige Wartezeiten bei Ablehnungen sind kein vollstaendiger Ersatz.</li><li>Kapazitaet und Stichprobenbehandlung fuer das eigentliche Kursmodell begruenden.</li><li>Halte, Bahnhofsfussweg und Anschlussbedingungen pruefen; danach Policy-Konfiguration, Tarif und Kostenvergleich vorbereiten.</li></ol>
<details><summary>Alle Berechnungsannahmen und Grenzen</summary><ul>''' + ''.join('<li>'+escape(s)+'</li>' for s in caveats) + '''</ul></details>
<p><a href="01_flottenergebnisse.csv">Vollstaendige aggregierte Ergebnisse</a> · <a href="02_nicht_bedient.csv">Nicht bediente Anfragen, aggregiert</a> · <a href="03_pruefprotokoll.json">Pruefprotokoll</a></p>
<p>Originaldateien unveraendert. Keine GitHub-Aktion und keine Uebertragung von Daten.</p></html>'''
    with (output / 'bericht.html').open('x',encoding='utf-8') as f:
        f.write(html)
    print('\nMODELLSKALA: sampleSize=' + config['eqasim.sampleSize'] + '; keine Hochrechnung.', flush=True)
    for fleet in (1, 2):
        group = [r for r in results if r['flotte_modell'] == fleet]
        counts = [r['bedient_n'] for r in group]
        waits = [r['wartezeit_mittel_min_bediente'] for r in group if r['wartezeit_mittel_min_bediente'] is not None]
        times = [r['zeitdifferenz_shuttle_minus_bus_mittel_min_bediente'] for r in group
                 if r['zeitdifferenz_shuttle_minus_bus_mittel_min_bediente'] is not None]
        print(f'{fleet} Fahrzeug(e): bedient {min(counts)}–{max(counts)} von {len(requests)} '
              'ueber alle getesteten Richtungs-/Depot-/Fahrzeitvarianten.', flush=True)
        if waits:
            print(f'  Mittlere Wartezeiten der bedienten Teilmengen: {min(waits):.2f}–{max(waits):.2f} min.', flush=True)
        if times:
            print(f'  Mittlere Zeitdifferenz Shuttle minus Bus, bediente Teilmengen: {min(times):.2f} bis {max(times):.2f} min.', flush=True)
    print('Ergebnisordner: ' + str(output), flush=True)
    print('Arbeitsansicht: ' + str(output / 'bericht.html'), flush=True)
    print('Vereinfachte Vorpruefung, keine MATSim-Simulation. Originale unveraendert.', flush=True)
    if args.open_report:
        webbrowser.open((output / 'bericht.html').as_uri())
    return output


def main():
    home = Path.home()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--basis',type=Path,default=home / 'Downloads/abmt_le_locle/ergebnisse/20261207_005457_344806')
    p.add_argument('--simulation-dir',type=Path,default=home / 'Desktop/ETH/Agentbased/neuchatel-data/Neuchatel_10pct/simulation_output')
    p.add_argument('--planungs-skript',type=Path,default=home / 'Downloads/le_locle_planung.py')
    p.add_argument('--planung-dir',type=Path)
    p.add_argument('--depot-id')
    p.add_argument('--capacity',type=int,default=4)
    p.add_argument('--stop-seconds',type=float,default=15.0)
    p.add_argument('--open-report',action='store_true')
    args = p.parse_args()
    if args.capacity < 1 or not math.isfinite(args.stop_seconds) or args.stop_seconds < 0:
        p.error('Kapazitaet muss positiv, Haltedauer endlich und nichtnegativ sein.')
    try:
        run(args)
    except (OSError,ValueError,KeyError,TypeError,ImportError) as error:
        print('Vorpruefung angehalten: ' + str(error),file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
