"""Writes the Le Locle fleet files for the combined runs: N vehicles of 8 seats, all starting at the
station (link 1781816), in service from 09:00 to 15:15. Same format as Nelli's fleet_<N>.xml in
results/le_locle_piora/inputs (4, 6, 8, 10 vehicles); the combined fleet series also needs 1-3 and 5.

Usage: python3 combined_setup/lelocle_fleets.py results/combined_inputs/lelocle 1 2 3 4 5 6 8 10
"""
import os
import sys

START_LINK, BEGIN, END, SEATS = "1781816", 32400.0, 54900.0, 8


def main():
    out, sizes = sys.argv[1], [int(n) for n in sys.argv[2:]]
    os.makedirs(out, exist_ok=True)
    for n in sizes:
        lines = ['<?xml version="1.0" encoding="utf-8"?>',
                 '<!DOCTYPE vehicles SYSTEM "http://matsim.org/files/dtd/dvrp_vehicles_v1.dtd">', '<vehicles>']
        lines += [f'  <vehicle id="le_locle_shuttle_{i}" start_link="{START_LINK}" t_0="{BEGIN}" t_1="{END}" '
                  f'capacity="{SEATS}" />' for i in range(n)]
        lines += ['</vehicles>']   # no newline at the end, as in Nelli's files
        with open(os.path.join(out, f'fleet_{n}.xml'), 'w') as f:
            f.write('\n'.join(lines))
    print(f'{len(sizes)} fleet files in {out}')


if __name__ == '__main__':
    main()
