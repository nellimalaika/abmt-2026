#!/usr/bin/env python3
"""Create a MATSim/eqasim run configuration for the Neuchatel 10% scenario.

The baseline for all policy comparisons is the supplied calibrated run with
ALL calibration modules switched off, as required by the course annex
("Running models with policies"). Calibrated state is carried over by starting
from the supplied run's output plans (per-agent car ASCs, converged plans) and
output network (calibrated freespeeds). The original input configuration
`neuchatel_config.xml` is used as template.

Safety
------
* The template's outputDirectory points at `simulation_output` together with
  overwriteFiles=deleteDirectoryIfExists. Run unchanged, MATSim would delete
  the supplied results. This script always writes a new, separate output
  directory and sets overwriteFiles=failIfDirectoryExists.
* All input paths are made absolute, so the run folder can live outside the
  data folder and outside every Git repository.

Usage
-----
python make_run_config.py --data-dir ../../neuchatel-data/Neuchatel_10pct \
    --run-dir ../../runs/baseline_nocal
"""
import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

CALIBRATION_MODULES = ['eqasim:alphaCalibration', 'eqasim:calibration', 'eqasim:networkCalibration']
CALIBRATION_PARAMETERSETS = ['agentAscsCalibration', 'costCalibration', 'freespeedCalibration',
                             'subpopulationsCalibration']
INPUT_SUFFIXES = ('.xml', '.xml.gz', '.csv', '.csv.gz', '.yml', '.yaml', '.shp')


def module(root, name):
    return next((m for m in root.iter('module') if m.get('name') == name), None)


def set_param(element, name, value, changes, label):
    for p in element.findall('param'):
        if p.get('name') == name:
            if p.get('value') != str(value):
                changes.append(f'{label}/{name}: {p.get("value")} -> {value}')
            p.set('value', str(value))
            return
    ET.SubElement(element, 'param', {'name': name, 'value': str(value)})
    changes.append(f'{label}/{name}: (added) {value}')


def absolutise_paths(root, data_dir, changes):
    """Make relative input file paths absolute (relative to the data folder)."""
    missing = []
    for p in root.iter('param'):
        value = p.get('value') or ''
        if not value or value in {'null'} or value.startswith('/'):
            continue
        parts = value.split(';')
        if not all(part.endswith(INPUT_SUFFIXES) for part in parts):
            continue
        resolved = [(data_dir / part).resolve() for part in parts]
        missing += [str(r) for r in resolved if not r.exists()]
        p.set('value', ';'.join(str(r) for r in resolved))
        changes.append(f'path {p.get("name")}: {value} -> absolute')
    return missing


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--data-dir', type=Path, required=True, help='Folder Neuchatel_10pct with neuchatel_config.xml')
    ap.add_argument('--run-dir', type=Path, required=True, help='New folder for this run (outside any Git repository)')
    ap.add_argument('--template', default='neuchatel_config.xml')
    ap.add_argument('--iterations', type=int, default=60)
    ap.add_argument('--cold-start', action='store_true',
                    help='Use the original input population/network instead of the supplied calibrated outputs')
    args = ap.parse_args()

    data_dir = args.data_dir.expanduser().resolve()
    run_dir = args.run_dir.expanduser().resolve()
    template = data_dir / args.template
    if not template.is_file():
        sys.exit(f'Template not found: {template}')
    output_dir = run_dir / 'output'
    if output_dir.exists():
        sys.exit(f'{output_dir} already exists. Choose a new --run-dir; nothing is overwritten.')
    if data_dir in output_dir.parents or output_dir == data_dir / 'simulation_output':
        sys.exit('The run output must not be inside the data folder.')

    tree = ET.parse(template)
    root = tree.getroot()
    changes = []

    # 1. switch off every calibration component (course annex)
    for name in CALIBRATION_MODULES:
        m = module(root, name)
        if m is not None:
            set_param(m, 'activate', 'false', changes, name)
    net = module(root, 'eqasim:networkCalibration')
    if net is not None:
        # A non-empty 'objective' overrides the children's activate flags. With the
        # parent switched off nothing is installed anyway; clearing it keeps the
        # written config unambiguous.
        set_param(net, 'objective', '', changes, 'eqasim:networkCalibration')
        set_param(net, 'calibrate', '', changes, 'eqasim:networkCalibration')
        for ps in net.iter('parameterset'):
            if ps.get('type') in CALIBRATION_PARAMETERSETS:
                set_param(ps, 'activate', 'false', changes, f'networkCalibration/{ps.get("type")}')

    # 2. warm start from the supplied calibrated run
    if not args.cold_start:
        set_param(module(root, 'plans'), 'inputPlansFile', 'simulation_output/output_plans.xml.gz', changes, 'plans')
        set_param(module(root, 'network'), 'inputNetworkFile', 'simulation_output/output_network.xml.gz', changes, 'network')

    # 3. absolute input paths, separate output, no overwriting
    missing = absolutise_paths(root, data_dir, changes)
    controller = module(root, 'controller')
    set_param(controller, 'lastIteration', args.iterations, changes, 'controller')
    set_param(controller, 'outputDirectory', str(output_dir), changes, 'controller')
    set_param(controller, 'overwriteFiles', 'failIfDirectoryExists', changes, 'controller')

    # Only files of active components must exist; calibration inputs may be absent.
    relevant_missing = [m for m in missing if 'network_calibration_files' not in m
                        and 'target_mode_shares' not in m]
    if relevant_missing:
        sys.exit('Missing input files:\n  ' + '\n  '.join(relevant_missing))

    run_dir.mkdir(parents=True, exist_ok=True)
    config_path = run_dir / 'config.xml'
    ET.indent(tree, space='\t')
    # MATSim selects the config reader from the DOCTYPE, which ElementTree drops.
    body = ET.tostring(root, encoding='unicode')
    config_path.write_text("<?xml version='1.0' encoding='UTF-8'?>\n"
                           '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">\n'
                           + body + '\n', encoding='utf-8')
    (run_dir / 'config_changes.txt').write_text('\n'.join(changes) + '\n', encoding='utf-8')
    print(f'Wrote {config_path}')
    print(f'{len(changes)} changes logged in {run_dir / "config_changes.txt"}')
    for c in changes:
        if not c.startswith('path '):
            print('  ' + c)


if __name__ == '__main__':
    main()
