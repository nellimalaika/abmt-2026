# Settings of the Le Locle full-size runs on Piora (sourced, not run).
#
# Le Locle (bus line 342 removed 09:00-15:00, on-demand shuttle instead) with the population cloned x10,
# exactly as the Entre-deux-Lacs runs are set up: same agents, same input network, same base settings.
# Java, the jar, the scenario folder and the output folder come from the Entre-deux-Lacs settings
# (~/abmt/jobs/piora_env.sh), so both studies use one scenario.
#
# Layout on Piora:
#   $LL            this package (jobs/ and inputs/), copied from the team repository
#   $LL/inputs     LeLocleShuttle.java, timetable without the 72 courses, shuttle stops, fleets, station ids
#   $LL/classes    the compiled Le Locle extension (prepare_le_locle.sh)
#   $SCENARIO      course scenario folder; prepare_le_locle.sh writes config_lelocle_*.xml there
#   $RUNS/<name>   one folder per simulation run: lelocle_b0regel, lelocle_f<N>

#
# PIORA_ENV, LL, FLEETS and DRT_THREADS can be set from outside; that is only meant for the local test with
# invented agents (jobs/run_le_locle_smoke_test.sh), which has no Piora paths and few cores.

source "${PIORA_ENV:-/home/hatim1709/abmt/jobs/piora_env.sh}"

LL=${LL:-/home/hatim1709/abmt/le_locle}
LL_INPUTS=$LL/inputs
LL_CLASSES=$LL/classes
LL_MAIN=org.eqasim.switzerland.ch_cmdp.LeLocleShuttle

# The base of every Le Locle run: the Entre-deux-Lacs reference config (prepare.sbatch, 9 December 2026).
# Agents cloned x10 from the baseline's output plans, input network with the calibrated values applied at
# the start, sample size 1.0, no calibration during the run, no shuttle.
BASE_CONFIG=config_reference.xml

MAX_FIRST_WAIT_MIN=60     # waiting-time rule, as in the 10% runs of 10 December 2026
ACCESS_RADIUS_M=500       # straight-line access to the shuttle stops, as in the 10% runs
DRT_THREADS=${DRT_THREADS:-8}       # as in the Entre-deux-Lacs runs; must not exceed the cores of a job
FLEETS=${FLEETS:-"4 6 8 10"}        # vehicles per run; inputs/fleet_<N>.xml must exist
B0_NAME=lelocle_b0regel   # reference: original timetable, no shuttle, same waiting-time rule
