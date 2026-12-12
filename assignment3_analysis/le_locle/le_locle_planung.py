#!/usr/bin/env python3
"""Lokale Planung fuer Linie 342, geplante erste Abfahrt 09:00 <= t < 15:00.

Liest vorhandene Auswertungen und das Strassennetz. Keine Ereignis-Neuauswertung,
Simulation, Git-Aktion oder Datenuebertragung. Schreibt ausschliesslich einen
neuen Ergebnisordner. Primeveres wird in zwei getrennten geometrischen
Zuordnungsvarianten untersucht; andere Haltezuordnungen bleiben erhalten.
Die Ergebnisse sind keine Freigabe eines Abholpunkts und keine DRT-Simulation.
Python >= 3.10, nur Standardbibliothek; Router 3 aus ABMT_LeLocle.zip erforderlich.
"""

import argparse
from collections import Counter, defaultdict
from copy import deepcopy
import csv
from datetime import datetime
import hashlib
from html import escape
import importlib.util
import json
import math
from pathlib import Path
import statistics
import sys
import webbrowser

sys.dont_write_bytecode = True
LINE = '92-342-j26-1'
PRIME = '8593736:0:10000.link:pt_8593736:0:10000'
ROUTER_SHA = 'bc8c0206b9799128142d195005a42313673bc84f0e747d59b3b7560c9579c935'
CANDIDATES = ('2561823', '74744')


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f, delimiter=';'))


def write_csv(path, rows, fields=None):
    fields = fields or list(rows[0])
    with path.open('x', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, delimiter=';', extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)


def write_json(path, obj):
    with path.open('x', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)


def number(value):
    x = float(value)
    if not math.isfinite(x):
        raise ValueError('Nichtendlicher Zahlenwert in der Auswertung.')
    return x


def mean(values):
    return statistics.mean(values) if values else None


def clock(seconds):
    if seconds is None:
        return 'unbekannt'
    seconds = int(round(seconds))
    return f'{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}'


def key(row):
    return row['linie'], row['route'], row['departure_id']


def load_router(path):
    if digest(path) != ROUTER_SHA:
        raise ValueError('Routerdatei unterscheidet sich von Router 3 aus ABMT_LeLocle.zip. '
                         'Bitte den unveraenderten Router dieses Pakets verwenden.')
    spec = importlib.util.spec_from_file_location('_locle_router3', path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def prepare(basis):
    scenario = basis / 'analyse_341_342.json'
    demand_dir = basis / 'nachfrage/20261207_005511_698693'
    matrix_dir = basis / 'fahrzeiten/20261207_005528_696293'
    plan = read_json(scenario)
    signature = digest(scenario)
    demand_qa = read_json(demand_dir / 'qualitaet.json')
    matrix_qa = read_json(matrix_dir / 'qualitaet.json')
    if any(q.get('szenario_sha256') != signature for q in (demand_qa, matrix_qa)):
        raise ValueError('Nachfrage, Matrix und Analyseentwurf passen nicht zusammen.')
    all_trips = read_csv(demand_dir / '05_fahrtenpruefung.csv')
    if len({key(t) for t in all_trips}) != len(all_trips):
        raise ValueError('Doppelte Fahrtenschluessel in der Fahrtenpruefung.')
    trips = [t for t in all_trips if t['linie'] == LINE
             and 9 * 3600 <= number(t['geplant_s']) < 15 * 3600]
    if not trips or any(t['status'] != 'auswertbar' for t in trips):
        raise ValueError('Keine Auswahl oder unvollstaendige Fahrten im gewaehlten Zeitraum.')
    selected = {key(t) for t in trips}
    declared = {(u['linie'], u['route'], d) for u in plan['einheiten'] for d in u['departure_ids']}
    if not selected.issubset(declared):
        raise ValueError('Die Fahrtenschluessel fehlen im Analyseentwurf.')
    rides = [r for r in read_csv(demand_dir / '02_teilfahrten.csv') if key(r) in selected]
    if any(number(r['ausstieg_s']) < number(r['einstieg_s']) for r in rides):
        raise ValueError('Ungueltige Ein-/Ausstiegsreihenfolge.')
    observed_by_trip = Counter(key(r) for r in rides)
    if any(int(t['einstiege_auswertbar']) != observed_by_trip[key(t)] for t in trips):
        raise ValueError('Teilfahrten und Einstiegssummen der Fahrtenpruefung weichen ab.')
    units = []
    for u in plan['einheiten']:
        ids = [d for d in u['departure_ids'] if (u['linie'], u['route'], d) in selected]
        if ids:
            v = deepcopy(u)
            v['departure_ids'] = ids
            v['basis_kennzahlen'] = {'fahrten_auswertbar': len(ids),
                'einstiege': sum(observed_by_trip[(u['linie'], u['route'], d)] for d in ids)}
            v['umfang'] = 'Arbeitsentwurf 342, geplante erste Abfahrt 09:00 <= t < 15:00'
            units.append(v)
    stop_defs = {}
    for u in units:
        for s in u['haltestellen']:
            stop_defs[s['id']] = s
    original_maps = read_csv(matrix_dir / '01_haltezuordnung.csv')
    if len({m['id'] for m in original_maps}) != len(original_maps):
        raise ValueError('Doppelte Haltestellen-ID in der Zuordnung.')
    maps = []
    for raw in original_maps:
        if raw['id'] not in stop_defs:
            continue
        m = dict(raw)
        for f in ('x', 'y', 'abstand_m', 'anteil', 'netz_x', 'netz_y'):
            m[f] = number(m[f]) if m[f] else None
        m['link_id'] = m['link_id'] or None
        s = stop_defs[m['id']]
        if math.hypot(m['x'] - number(s['x']), m['y'] - number(s['y'])) > .001:
            raise ValueError('Haltestellenkoordinaten von Entwurf und Matrix weichen ab.')
        m['fall_ids'] = ' | '.join(u['fall_id'] for u in units
                                  if any(h['id'] == m['id'] for h in u['haltestellen']))
        maps.append(m)
    if {m['id'] for m in maps} != set(stop_defs):
        raise ValueError('Nicht alle Bedienhaltestellen sind in der bisherigen Zuordnung enthalten.')
    if PRIME not in stop_defs or any(m['link_id'] is None and m['id'] != PRIME for m in maps):
        raise ValueError('Der Fall stimmt nicht mit der untersuchten Primeveres-Zuordnung ueberein.')
    for r in rides:
        if r['von_id'] not in stop_defs or r['nach_id'] not in stop_defs:
            raise ValueError('Teilfahrt liegt ausserhalb der ausgewaehlten Haltestellen.')
    narrowed = dict(deepcopy(plan), einheiten=units, flotte=None, preis=None,
        fahrplan_geaendert=False, zweck='Planungsentwurf 342 09-15; keine Simulationseingabe',
        betriebsfenster='Noch offen; Anfragebeginn und Fahrtende koennen ausserhalb 09-15 liegen',
        ziele_annahmen={'max_wartezeit_min': 10, 'max_zusaetzliche_fahrzeit_min': 5,
                       'umsteigepuffer_min': 5, 'tarif': 'Kein Zuschlag zum bestehenden OeV-Tarif'},
        hinweis='Serviceziele ungeprueft; Flotte, Kapazitaet, Skalierung und Tarifumsetzung offen')
    return narrowed, trips, rides, maps, matrix_qa, demand_dir


def demand_tables(trips, rides):
    waits = [number(r['wartezeit_s']) / 60 for r in rides if r['wartezeit_s']]
    starts = [number(r['wartebeginn_s']) for r in rides if r['wartebeginn_s']]
    ends = [number(r['ausstieg_s']) for r in rides]
    summary = {'geplante_abfahrten': len(trips), 'auswertbare_fahrten': len(trips),
        'beobachtete_teilfahrten': len(rides), 'bestaetigte_wartezeiten': len(waits),
        'mittlere_wartezeit_min': mean(waits), 'max_wartezeit_min': max(waits) if waits else None,
        'wartezeiten_ueber_10_min': sum(w > 10 for w in waits),
        'mittlere_zeit_an_bord_min': mean([number(r['teilfahrtdauer_s']) / 60 for r in rides]),
        'fruehester_bestaetigter_wartebeginn': clock(min(starts) if starts else None),
        'letzter_beobachteter_ausstieg': clock(max(ends) if ends else None),
        'bediengebiet_und_flotte_nicht_hochgerechnet': True}
    od = defaultdict(list)
    intervals = defaultdict(list)
    for r in rides:
        od[(r['von_id'], r['nach_id'])].append(r)
        if r['wartebeginn_s']:
            intervals[int(number(r['wartebeginn_s']) // 900) * 900].append(r)
    od_rows = []
    for (a, b), group in sorted(od.items()):
        w = [number(r['wartezeit_s']) / 60 for r in group if r['wartezeit_s']]
        od_rows.append({'von_id': a, 'nach_id': b, 'von': group[0]['von'], 'nach': group[0]['nach'],
            'teilfahrten': len(group), 'wartezeiten_bestaetigt_n': len(w),
            'bus_wartezeit_mittel_min': mean(w),
            'bus_zeit_an_bord_mittel_min': mean([number(r['teilfahrtdauer_s']) / 60 for r in group])})
    profiles = [{'ab': clock(t), 'bis': clock(t + 900), 'bestaetigte_wartebeginne': len(group)}
                for t, group in sorted(intervals.items())]
    return summary, od_rows, profiles


def table(rows):
    if not rows:
        return '<p>Keine Eintraege.</p>'
    fields = list(rows[0])
    def show(v):
        return 'unbekannt' if v is None else f'{v:.2f}' if isinstance(v, float) else str(v)
    return '<div class="scroll"><table><thead><tr>' + ''.join(
        '<th>' + escape(f.replace('_', ' ')) + '</th>' for f in fields) + '</tr></thead><tbody>' + ''.join(
        '<tr>' + ''.join('<td>' + escape(show(r.get(f))) + '</td>' for f in fields) + '</tr>'
        for r in rows) + '</tbody></table></div>'


def run(args):
    basis, simulation = args.basis.expanduser().resolve(), args.simulation_dir.expanduser().resolve()
    router = load_router(args.helper_dir.expanduser().resolve() / 'abmt_fahrzeiten.py')
    plan, trips, rides, mappings, old_qa, demand_dir = prepare(basis)
    net_path = simulation / 'output_network.xml.gz'
    if digest(net_path) != old_qa.get('netz_sha256'):
        raise ValueError('Strassennetz hat sich seit der vorhandenen Matrix geaendert.')
    print('Auswahl: Linie 342, geplante erste Abfahrt 09:00 <= t < 15:00.', flush=True)
    print(f'{len(trips)} vollstaendige Busfahrten; {len(rides)} beobachtete Teilfahrten; '
          f'{len(mappings)} Haltestellen-IDs.', flush=True)
    _, edges, adjacency, net_qa = router.network(net_path, 'car')
    for m in mappings:
        if m['id'] != PRIME and m['link_id'] not in edges:
            raise ValueError('Vorhandene Zuordnung verweist auf einen nicht befahrbaren Link.')
    if any(i not in edges or not edges[i].stop_candidate for i in CANDIDATES):
        raise ValueError('Die beiden untersuchten Primeveres-Links fehlen oder sind ungeeignet.')
    e1, e2 = (edges[i] for i in CANDIDATES)
    if (e1.u, e1.v) != (e2.v, e2.u):
        raise ValueError('Primeveres-Kandidaten sind keine entgegengesetzten Netzrichtungen.')
    prime = next(m for m in mappings if m['id'] == PRIME)
    projections = {i: router.project((prime['x'], prime['y']), edges[i]) for i in CANDIDATES}
    if any(p[0] > 125 for p in projections.values()):
        raise ValueError('Primeveres liegt weiter als die explizite Pruefgrenze von 125 m entfernt.')
    summary, ods, profile = demand_tables(trips, rides)
    summary['bedienhaltestellen_ids'] = len(mappings)
    summary['verschiedene_haltestellennamen'] = len({m['name'] for m in mappings})
    output = basis / 'planung_342_09_15' / datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    if output.resolve().is_relative_to(simulation):
        raise ValueError('Ergebnisordner darf nicht im Simulationsordner liegen.')
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / '01_ersatzentwurf_342_09_15.json', plan)
    write_json(output / '02_bestandswerte.json', summary)
    write_csv(output / '03_haltepaare.csv', ods,
              ['von_id','nach_id','von','nach','teilfahrten','wartezeiten_bestaetigt_n',
               'bus_wartezeit_mittel_min','bus_zeit_an_bord_mittel_min'])
    write_csv(output / '04_anfrageprofil_15min.csv', profile,
              ['ab','bis','bestaetigte_wartebeginne'])
    variant_rows, matrices, links_html = [], {}, []
    for candidate in CANDIDATES:
        print(f'Berechne Sensitivitaet Primeveres auf Link {candidate} ...', flush=True)
        chosen = [dict(m) for m in mappings]
        target = next(m for m in chosen if m['id'] == PRIME)
        distance, fraction, xy = projections[candidate]
        target.update(link_id=candidate, anteil=fraction, netz_x=xy[0], netz_y=xy[1],
            abstand_m=distance, methode='Sensitivitaet_Primeveres_Richtung_pruefen',
            alternative_link_ids=' | '.join(i for i in CANDIDATES if i != candidate))
        values = router.matrix(chosen, edges, adjacency, 1.0)
        by_pair = {(r['von_id'], r['nach_id']): r for r in values}
        matrices[candidate] = by_pair
        folder = output / ('richtung_' + candidate)
        folder.mkdir(exist_ok=False)
        write_csv(folder / '01_haltezuordnung.csv', chosen)
        write_csv(folder / '02_fahrzeitmatrix.csv', values)
        comparisons = []
        for od in ods:
            road = by_pair[(od['von_id'], od['nach_id'])]
            comparisons.append(dict(od, strassenzeit_frei_min=road['fahrzeit_frei_s'] / 60
                if road['fahrzeit_frei_s'] is not None else None, status=road['status']))
        write_csv(folder / '03_od_vergleich.csv', comparisons,
                  list(comparisons[0]) if comparisons else ['von','nach','teilfahrten','status'])
        v = {'primeveres_link': candidate, 'zuordnungsabstand_m': distance,
             'matrixpaare': len(values),
             'unbekannte_paare': sum(r['status'] != 'berechenbar' for r in values),
             'beobachtete_od_paare_ohne_weg': sum(r['status'] != 'berechenbar' for r in comparisons),
             'teilfahrten_ohne_direkte_netzzeit': sum(r['teilfahrten'] for r in comparisons if r['status'] != 'berechenbar')}
        variant_rows.append(v)
        links_html.append('<h3>Primeveres: Link ' + candidate + '</h3>' + table(comparisons))
    sensitivity = []
    for pair, a in matrices[CANDIDATES[0]].items():
        b = matrices[CANDIDATES[1]][pair]
        delta = abs(a['fahrzeit_frei_s'] - b['fahrzeit_frei_s']) if (
            a['fahrzeit_frei_s'] is not None and b['fahrzeit_frei_s'] is not None) else None
        if PRIME in pair:
            sensitivity.append({'von': a['von'], 'nach': a['nach'],
                'status_link_2561823': a['status'], 'status_link_74744': b['status'],
                'zeitdifferenz_absolut_s': delta})
        elif a['status'] != b['status'] or delta not in (None, 0.0):
            raise ValueError('Unerwartete Aenderung eines Haltepaars ohne Primeveres.')
    write_csv(output / '05_richtungsvergleich_primeveres.csv', sensitivity)
    write_csv(output / '06_matrixpruefung.csv', variant_rows)
    write_csv(output / '07_abbiegepruefung.csv', adjacency.restriction_audit,
              ['ursprungs_link','modus','nachfolgende_link_ids','grund','betroffene_link_ids','behandlung'])
    audit = {'schema': 1, 'skript_version': '1.0', 'auswahl': '342, geplant 09:00 <= t < 15:00',
        'nachfragequelle': str(demand_dir), 'original_entwurf_sha256': digest(basis / 'analyse_341_342.json'),
        'netz_sha256': old_qa['netz_sha256'], 'router_sha256': ROUTER_SHA,
        'originale_unveraendert': True, 'simulation_durchgefuehrt': False,
        'andere_haltestellenzuordnungen_unveraendert': True,
        'primeveres_kandidaten': list(CANDIDATES), 'netzpruefungen': dict(net_qa),
        'matrixpruefung': variant_rows,
        'hinweise': ['Alle Werte bleiben auf der Simulationsskala; keine Hochrechnung.',
            'Haltestellen-IDs sind keine Zahl physischer Halteorte.',
            'Nur bereits beobachtete Teilfahrten der ausgewählten Busabfahrten, keine neue Nachfrage.',
            'Wartebeginn ist ein beobachteter Zeitpunkt, keine bestaetigte DRT-Buchung.',
            'Keine genaue Anschlusszahl fuer das Fenster: bestehende Umsteigetabelle hat keine Bus-Abfahrts-ID.',
            'Geometrische Zuordnungen einschliesslich Primeveres vor Betrieb pruefen.',
            'Direkte freie Netzzeiten enthalten kein Warten, Halten, Pooling oder Verkehrsstaus.',
            'Routing rekonstruiert keine Abbiegevorgeschichte ueber mehrere Fahrzeugauftraege hinweg.',
            'Bei unbekannten Wegen ist die Matrix unvollstaendig; nichts wird durch null ersetzt.']}
    write_json(output / '08_pruefprotokoll.json', audit)
    baseline_table = [{'Kennzahl': k.replace('_',' '), 'Wert': v} for k,v in summary.items()]
    rules = [{'Baustein':'Ersatzumfang','Arbeitsentwurf':'Linie 342; geplante erste Busabfahrt 09:00 bis vor 15:00'},
        {'Baustein':'Bedienung','Arbeitsentwurf':'Bestehende Halte der ausgewaehlten Routen, beide Richtungen, lokale Fahrten und Bahnhof'},
        {'Baustein':'Betriebszeit','Arbeitsentwurf':'Noch festzulegen; Wartebeginn und Abschlusszeiten beachten'},
        {'Baustein':'Serviceziele, Annahmen','Arbeitsentwurf':'Max. 10 min Warten; max. 5 min zusaetzliche Fahrzeit; 5 min Umsteigepuffer, jeweils ungeprueft'},
        {'Baustein':'Tarifannahme','Arbeitsentwurf':'Kein Zuschlag zum bestehenden OeV; Preis-/Tarifumsetzung offen'},
        {'Baustein':'Flotte und Kapazitaet','Arbeitsentwurf':'Nach Skalierungspruefung und zeitlicher Auftragsplanung festlegen'}]
    report = '''<!doctype html><html lang="de"><meta charset="utf-8"><title>Le Locle: Planung 342</title>
<style>body{font:16px system-ui,sans-serif;color:#183d43;max-width:1200px;margin:36px auto;padding:0 20px;background:#f5f8f6}h1,h2{line-height:1.2}.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;background:white;margin:15px 0 28px}th,td{text-align:left;vertical-align:top;border-bottom:1px solid #cbdcd5;padding:10px}th{background:#e4eee9}p,li{line-height:1.55}.note{padding:15px;background:#fff2cf;border-left:4px solid #c78c22}a{color:#07596c}</style>
<h1>Le Locle: Ersatzentwurf fuer Linie 342</h1><p>Nelli Reiff &amp; Hatim Abdel Ghaffar · geplante Busabfahrten 09–15 Uhr</p>
<p class="note">Arbeitsentwurf und geometrische Sensitivitaet. Keine Shuttle-Simulation und keine Freigabe eines Abholpunkts. Beide Primeveres-Zuordnungen bleiben zu pruefen.</p>
<h2>1 · Bisheriger Betrieb im ausgewaehlten Fenster</h2>''' + table(baseline_table) + '''
<p>Die Zeitraender betreffen nur die ausgewaehlten beobachteten Teilfahrten. Fuer einen Angebotswechsel muessen auch Auftraege und Busfahrten ausserhalb dieses Ausschnitts beruecksichtigt werden.</p>
<h2>2 · Konkreter Arbeitsentwurf</h2>''' + table(rules) + '''
<h2>3 · Netzpruefung: zwei Richtungen bei Primeveres</h2>''' + table(variant_rows) + '''
<p>Alle anderen Haltezuordnungen wurden aus der bisherigen Matrix uebernommen. 125 m ist ausschliesslich die explizite Pruefgrenze fuer Primeveres. Der geometrische Abstand belegt weder einen Fussweg noch einen geeigneten Abholpunkt. Auch die anderen geometrischen Zuordnungen bleiben pruefpflichtig.</p>
<h2>4 · Beobachtete Haltepaare und direkte freie Netzzeiten</h2>''' + ''.join(links_html) + '''
<p>Diese Gegenueberstellung zeigt Buszeiten und direkte Netzzeiten. Sie ist kein berechneter Zeitgewinn durch einen Shuttle.</p>
<h2>5 · Anfragezeitpunkte als Planungsgrundlage</h2>''' + table(profile) + '''
<p>15-Minuten-Intervalle nach bestaetigtem Wartebeginn der ausgewaehlten Teilfahrten. Fehlende Intervalle wurden nicht als Nachweis fehlender Gesamtnachfrage interpretiert. Es werden keine individuellen Personenkennungen exportiert.</p>
<h2>6 · Naechste Entscheidungen</h2><ol><li>Primeveres und uebrige Haltezuordnungen raeumlich pruefen; unbekannte Wege klaeren.</li><li>Betriebszeit und Uebergang zum verbleibenden Busangebot festlegen; Bahnhofsfussweg und konkrete Anschluesse pruefen.</li><li>10%-Stichprobe, Nachfrage-/Kapazitaetsskalierung und Fahrzeugkapazitaet mit der Kurskonfiguration abgleichen.</li><li>Zwei Flottengroessen bei gleichem Gebiet und gleichen Serviceregeln testen; gegen die unveraenderte Basis vergleichen.</li></ol>
<details><summary>Berechnungsgrenzen und Pruefprotokoll</summary><ul>''' + ''.join('<li>'+escape(x)+'</li>' for x in audit['hinweise']) + '''</ul></details>
<p>Ergebnisse: <a href="02_bestandswerte.json">Bestandswerte</a> · <a href="03_haltepaare.csv">Haltepaare</a> · <a href="05_richtungsvergleich_primeveres.csv">Richtungsvergleich</a> · <a href="08_pruefprotokoll.json">Pruefprotokoll</a></p>
<p>Neue private Ergebnisdateien. Originaldateien unveraendert. Kein GitHub, keine Simulation und kein Datentransfer.</p></html>'''
    with (output / 'bericht.html').open('x', encoding='utf-8') as f:
        f.write(report)
    print('\nFertig: ' + str(output), flush=True)
    print('Mittlere bisherige Wartezeit [min]: ' + str(round(summary['mittlere_wartezeit_min'], 2)
          if summary['mittlere_wartezeit_min'] is not None else 'unbekannt'), flush=True)
    print('Laengste bisherige Wartezeit [min]: ' + str(round(summary['max_wartezeit_min'], 2)
          if summary['max_wartezeit_min'] is not None else 'unbekannt'), flush=True)
    print('Bestaetigte Wartezeiten ueber 10 Minuten: ' + str(summary['wartezeiten_ueber_10_min']), flush=True)
    print('Fruehester bestaetigter Wartebeginn: ' + summary['fruehester_bestaetigter_wartebeginn'], flush=True)
    print('Letzter beobachteter Ausstieg: ' + summary['letzter_beobachteter_ausstieg'], flush=True)
    for v in variant_rows:
        print(f"Primeveres-Link {v['primeveres_link']}: {v['unbekannte_paare']} unbekannte Matrixpaare; "
              f"{v['teilfahrten_ohne_direkte_netzzeit']} beobachtete Teilfahrten ohne Netzzeit.", flush=True)
    print('Arbeitsansicht: ' + str(output / 'bericht.html'), flush=True)
    print('Originaldateien unveraendert. Keine Simulation, kein GitHub, kein Datentransfer.', flush=True)
    if args.open_report:
        webbrowser.open((output / 'bericht.html').as_uri())
    return output


def main():
    home = Path.home()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--basis', type=Path, default=home / 'Downloads/abmt_le_locle/ergebnisse/20261207_005457_344806')
    parser.add_argument('--simulation-dir', type=Path, default=home / 'Desktop/ETH/Agentbased/neuchatel-data/Neuchatel_10pct/simulation_output')
    parser.add_argument('--helper-dir', type=Path, default=home / 'Downloads/abmt_le_locle')
    parser.add_argument('--open-report', action='store_true')
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError, TypeError, ImportError, csv.Error) as error:
        print('Planung angehalten: ' + str(error), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
