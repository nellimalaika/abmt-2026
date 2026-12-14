# Settings shared by all Piora jobs (sourced, not run). Edit the paths once before the first job.
#
# Layout on Piora:
#   $SCENARIO        the course scenario folder: neuchatel_config.xml and every file it names (network with
#                    the calibrated speed factors, transit, facilities, calibration files, ...). The course's
#                    input agents and households files are not needed: the runs start from the baseline outputs.
#   $BASELINE_OUTPUT the three files of the baseline run (60 iterations, calibrated by the course team) our runs
#                    start from (course team, 8 December 2026): output_plans.xml.gz (agents with the plan they
#                    ended with and their calibrated car constant carASC), output_households.xml.gz and
#                    output_vehicles.xml.gz. Personal data: putting them on Piora is your decision. The
#                    baseline's output network is NOT used: it already has the speed factors applied, and the
#                    runs apply them again at the start (see prepare.sbatch).
#   $SCENARIO/shuttle  our shuttle inputs (prepare.sbatch copies them there from $SHUTTLE_INPUTS)
#   $RUNS/<name>     one folder per simulation run
#
# Java 21 and Maven are installed in the home folder (no admin rights needed); the nodes only have Java 11
# and no Maven. Build on the login node (it has internet for the first download of the libraries):
#   cd ~/abmt/abmt2026-projectcode && git pull      (branch shuttle of the fork Hatim1709/abmt2026-projectcode)
#   mvn -B -ntp -pl switzerland -am -DskipTests -Pstandalone package     (about 2 min)
#   cp -n switzerland/target/switzerland-2.0.0.jar ~/abmt/jars/switzerland-$(git rev-parse --short HEAD).jar
# then set JAR below to the new file. Each build gets its own file, so running jobs keep theirs.

export JAVA_HOME=/home/hatim1709/opt/jdk-21.0.13.1+2
export MAVEN_HOME=/home/hatim1709/opt/apache-maven-3.10.2
export PATH="$JAVA_HOME/bin:$MAVEN_HOME/bin:$PATH"

JAR=/home/hatim1709/abmt/jars/switzerland-fdffb57.jar    # built 13 Dec 2026 from commit fdffb57: request time
                                                         # window counted from the request, else as 438f7c3.
                                                         # Second batch (-2.25, jobs 103882-103884) used 438f7c3:
                                                         # pooled share per shuttle (sharing tracker per DRT
                                                         # mode), else as b15646e.
                                                         # First combined batch used b15646e (combined runs: two
                                                         # services, zone fares, waiting rule and its check,
                                                         # substitute trip after a rejection, DMC cache by time).
                                                         # Before: c2dbac9 (station wait, transfer, constant
                                                         # option, DRT threads 8); main runs f2-f8 used b2fb8a3,
                                                         # before that ab326a9
SCENARIO=/home/hatim1709/abmt/Neuchatel_10pct            # course scenario (see above), copied 9 Dec 2026
BASELINE_OUTPUT=/home/hatim1709/abmt/baseline_output     # the baseline's three output files (see above)
SHUTTLE_INPUTS=/home/hatim1709/abmt/shuttle_inputs       # copy of results/shuttle_inputs from the team repo, 9 Dec
RUNS=/scratch/hatim1709/abmt_shuttle                     # simulation outputs (scratch was 97% full: check df)

CLONE_FACTOR=10      # 10% sample -> 100%
SAMPLE_SIZE=1.0      # share of the real population after cloning (capacities follow it)
LAST_ITERATION=60    # iterations 0..60 in every reference and shuttle run (course team, 8 December 2026)
PKG=org.eqasim.switzerland.ch_cmdp

module load slurm/slurm/23.02.7 2>/dev/null || true
