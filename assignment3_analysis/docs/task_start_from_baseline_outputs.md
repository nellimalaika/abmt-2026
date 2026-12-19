# Task: start the shuttle runs from the baseline outputs

Written 8 December 2026 as the brief for a new chat. The new chat works through this task and records
what it changed in section 7 of this file. Background: [shuttle_progress.md](shuttle_progress.md) (state,
decisions, findings) and [shuttle_code_guide.md](shuttle_code_guide.md) (the code, file by file).

## 1. Goal

Adapt the preparation of the Piora runs to Milos's answers of 8 December:
- no 100% population: clone every agent 10 times (unchanged);
- **the policy runs start from the baseline outputs**;
- **60 iterations per run**.

The reference run and every shuttle run must start from the same agents and the same network with the
same settings, so that the only difference between them is the shuttle.

When done, the runs can start as soon as Hatim is on the ETH VPN: install Maven, build, prepare, timing
test.

## 2. What is known already

**The baseline** was run on the ETH cluster for 60 iterations with the calibration switched on
(`calibrate` = "agent,subpopulations"). Its output folder holds the agents' plans after those 60
iterations. Our local copy `scenario_inputs/simulation_output/` holds only the agreed files, without
plans, persons or households.

**Agents.** "Start from the baseline outputs" means: the agents come from the baseline's output plans
file instead of the input agents file. They carry two results of the baseline:
- the plan each agent ended with;
- the car preference per person that the calibration set (person attribute `carASC`; the config keeps
  it, `resetAgentAscsToZero=false`).

The cloning tool (`RunCloneAgents`) must read this file on Piora. It reads the agents, households and
vehicles files named in a config.

**Road network: keep the input network.** Compared on 8 December (script in section 6):
- The output network's speeds are the input speeds × the calibrated factor (`speedFactor` link
  attribute). This holds for 15,488 of the 16,465 links that carry a factor; 977 differ by more than the
  factor, probably because of the area-specific corrections in `network_calibration_files/` (not
  checked).
- The output network still carries the same `speedFactor` and `penalty` attributes as the input network.
- Our configs keep the network calibration active with `calibrate` = "": the factors are applied when a
  run starts (`FreespeedAdapter`) and the penalties are used during routing. With the output network, the
  factors would be applied a second time (a road at 0.87 would end up at 0.76).
- Capacities differ on 1,333 links: `CapacityCorrector` raises low capacities depending on the sample
  size. With the input network this is recalculated for our cloned population (sample size 1.0).

So: agents from the baseline output plans, network from the inputs with the calibration applied at start
(as the configs do now).

**Cross-border agents: not checked yet.** The baseline's calibration of cross-border agents
("subpopulations") can copy or remove some of them and marks them with person attributes
(`CrossBorderState`: a "removed" flag, `CrossBorderCloneFactory`: a "cloned" flag). The questions:
- Are agents marked "removed" still simulated when this calibration is off, or filtered out somewhere?
- Are the copies normal agents?
- Does the cloning tool have to treat them differently (IDs, households, vehicles)?

The code is in
`abmt2026-projectcode/core/src/main/java/org/eqasim/core/components/network_calibration/demand_calibration/subpopulations/crossborder/`.
Hatim allowed reading it on 8 December. The deny rules in `.claude/settings.json` block every path
containing "population", so it cannot be read where it is; the rules must not be edited (CLAUDE.md). Ask
Hatim to copy the folder to a neutral place first, for example with this PowerShell command:

```powershell
wsl -d ubuntu-24.04 -- cp -r /home/hatim/projects/AgentBased/abmt2026-projectcode/core/src/main/java/org/eqasim/core/components/network_calibration/demand_calibration/subpopulations/crossborder /home/hatim/projects/AgentBased/tmp_crossborder_code
```

Delete `tmp_crossborder_code/` when done. Code elsewhere that uses these flags can be found by searching
for `CrossBorderState` outside that folder.

**Iterations.** 60 for every run, reference and shuttle alike. `run_simulation.sbatch` takes the last
iteration as an argument. `submit_runs.sh` and `variants.sh` take it too; set 60 as the documented value.
Check whether anything in the run depends on the number of iterations: `StrategyWeightDecayModule` in
`RunSimulation`, and the share of iterations after which innovation stops.

## 3. Points to decide or check in the code

1. **Plans per agent.** The output plans file can hold several plans per agent. The cloning tool copies
   only the selected plan to the copies, while the originals keep all of theirs. All agents should start
   alike: probably keep only the selected plan for everyone. Check what the baseline's plan memory was
   and decide.
2. **Plan scores** from the baseline: keep or reset? Document the choice.
3. **Households and vehicles.** Which files go with the output plans: the baseline's output households
   and output vehicles, or the input ones? They must contain every agent and every car of the output
   plans. `output_vehicles.xml.gz` is in `scenario_inputs/simulation_output/` and may be read; households
   files must not be read (CLAUDE.md).
4. **How the paths reach the tools.** `RunCloneAgents` accepts only `--input-config-path`,
   `--output-config-path`, `--factor`, `--max-shift-min`, `--seed`, `--prefix` (no `--config:` overrides).
   Options: a config written with the output files' paths, or new options. Keep the rule that output
   configs sit next to the input config (relative paths).
5. **Where the baseline output files sit on Piora.** `piora_env.sh` gets a variable for the folder, and
   `prepare.sbatch` uses it.
6. **The 10% timing run** (`config_reference_10pct.xml`) should start from the same outputs.

## 4. Rules

- Data protection (CLAUDE.md and memory): never open output plans, persons, households, the agents file
  or `dmc_utilities`, here or on Piora. Code may be written to read them; Hatim runs it. Bash and
  PowerShell commands must not contain the words that the deny rules block (population, households,
  output_plans, output_persons, plans.xml, dmc_utilities, neuchatel_data, microcensus).
- Hatim's working rules (memory): a question is not an instruction; an OK covers only the named action;
  don't commit or push unless asked; write findings into a docs file, not only into the chat.
- The synthetic smoke test (invented agents) may be opened freely, but its output folder also contains
  output_plans/persons/households files: do not open those either.

## 5. Done when

- The prepare step clones from the baseline output plans, the network stays the input network, and every
  run uses 60 iterations.
- The cross-border question is answered and handled.
- The synthetic smoke test passes with the new path (it may need a variant that mimics "start from
  outputs": several plans per agent, one selected), and all unit tests pass (12 so far, plus new ones).
- Documentation updated: this file (section 7), `shuttle_progress.md` (sections 1, 5, 10, 11),
  `shuttle_code_guide.md` (pipeline, `RunCloneAgents`, prepare step), the headers of the changed Piora
  scripts.
- Nothing committed.

## 6. Practical notes for this machine

- Run Linux commands through WSL from Git Bash: `MSYS_NO_PATHCONV=1 wsl.exe -d ubuntu-24.04 -- bash <script>`.
  Put commands with `$` variables into a script file; inline `$` gets expanded on the way.
- Build and tests: see section 8 of the code guide (Maven offline, standalone jar, JUnit run directly).
- Smoke test: `bash jobs/run_synthetic_smoke_test.sh <empty folder>` from `assignment3_analysis/` (about 5
  minutes).
- Python: `~/projects/AgentBased/.venv/bin/python` in WSL.
- The network comparison of 8 December read both network files and compared freespeed, capacity and the
  `speedFactor`/`penalty` attributes link by link.
- Piora is reachable only over the ETH network or VPN. Maven 3.10.2 is installed there since 9 December
  (`/home/hatim1709/opt/apache-maven-3.10.2`, checksum verified, `mvn -v` works with Java 21);
  `piora_env.sh` sets `MAVEN_HOME`.
- The course code clone (`abmt2026-projectcode/`) has origin `matsim-eth/abmt2026-projectcode`. Our
  changes are uncommitted: `RunSimulation.java` and `SwitzerlandConfigurator.java` modified, the
  `shuttle/` folders untracked. Fork created on 9 December: `Hatim1709/abmt2026-projectcode` (public, an
  unchanged copy so far); since then (after this task) the local clone's `origin` is the fork, `upstream` the course
  repository, and the code is pushed on branch `shuttle` (commit `ab326a9`).

## 7. What was changed (filled in by the new chat, 8–9 December)

Section 5 is met: the prepare step clones from the baseline output plans, the network stays the input
network, every run uses 60 iterations, the cross-border question is answered, unit tests (18) and the
smoke test pass, the docs are updated. Nothing is committed. The background and the reasons are in
[shuttle_progress.md](shuttle_progress.md) (sections 5 and 10) and
[shuttle_code_guide.md](shuttle_code_guide.md) (pipeline, `AgentCloner`/`RunCloneAgents`, job scripts).

### Decisions and findings (section 3 of this brief)

| Point | Finding | Decision |
|---|---|---|
| 1. Plans per agent | Baseline: plan memory 1 (`maxAgentPlanMemorySize`), removal of the non-selected plan, mode choice with `enforceSinglePlan`. MATSim removes surplus plans *before* replanning (`GenericStrategyManagerImpl`), and the output plans are written as they are, so agents that replanned in iteration 60 hold two plans | Keep only the selected plan, for every agent (originals and copies). No effect on the simulation: only the selected plan is executed, and the first replanning would drop the other |
| 2. Plan scores | Scoring learning rate 1.0 (a score is overwritten after the first iteration); no strategy selects by score (KeepLastSelected, mode choice, ReRoute; removal takes the non-selected plan) | Keep them; copies get their original's score. No effect either way, so not a decision that needed Hatim |
| 3. Households and vehicles | `output_vehicles.xml.gz` = input vehicles (74,982, same IDs and types). Output network and output facilities: same link and facility IDs (and facility coordinates and links) as the inputs, so the plans' routes and activities fit the files our runs read | Use the baseline's `output_households.xml.gz` and `output_vehicles.xml.gz` with its output plans (consistent by construction). The households file was not opened (CLAUDE.md) |
| 4. Paths to the tools | — | New options `--plans-path`, `--households-path`, `--vehicles-path` in `RunCloneAgents`; clones are written next to the output config (prefix + original name); the output config changes only these three file names. A hand-made config pointing into the baseline folder would have put the clones there |
| 5. Baseline files on Piora | — | `BASELINE_OUTPUT` in `piora_env.sh` (default `/home/hatim1709/abmt/baseline_output`); `prepare.sbatch` checks the three files exist |
| 6. 10% timing run | — | Same agents, factor 1 (`uncloned_*`, `config_uncloned.xml` → `config_reference_10pct.xml`) |
| Iterations | `StrategyWeightDecay` depends on the last iteration (mode-choice share 17/14/10% in iterations 1–15, 5% after, lowered over the last 30): with 60 it is the baseline's schedule. eqasim's termination criterion (threshold 1e-7 on every mode share) could stop a run early only in theory (baseline car share at iteration 59: 3e-4). Innovation never stops (`fractionOfIterationsToDisableInnovation` = Infinity) | `LAST_ITERATION=60` in `piora_env.sh`, default of `submit_runs.sh` and `variants.sh`; `run_simulation.sbatch` reports the last iteration reached (from `modestats.csv`) and warns if it is not the one asked for |
| Config | The course config equals the baseline's `output_config.xml` except `calibrate` ("agent,subpopulations" there) and `lastIteration` (140 in the course config, 60 in the baseline) | Nothing to change beyond what `RunAdaptConfigForShuttle` already does |
| 977 links (section 2) | The baseline also started from the input network with freespeed and penalties not recalibrated, so our runs repeat its start-up processing | No further check needed |

### Cross-border agents (section 2)

Read with Hatim's OK from a copy of the whole `demand_calibration/subpopulations/` folder (the controller
`Calibrator.java` sits above `crossborder/`), copied by Hatim to `tmp_calibration_code/` on 9 December and
deleted after reading. `CrossBorderPopulationEditor.java` could not be read (its name is blocked); not
needed for the answer.
- **Removed agents:** the volume calibration marks them with `removed` = true and keeps their original plan
  in memory only (`CrossBorderState`). Nothing else reads the attribute. With the calibration off
  (`calibrate` = "") `Calibrator` is inactive, so such an agent is simulated with the plan in the file.
- **Copies:** ordinary agents (`cloned` = true, IDs `<donor>_cbexpand<n>`, own vehicles `<id>:<mode>`).
- **In the baseline:** cross-border volume calibration was off (`calibrateCrossBorder` = false), so it made
  no copies and removed nobody; only freight and cross-border activities were moved to other existing
  facilities. The output vehicles and facilities (no new IDs) agree.
- **Cloning tool:** no special treatment needed (no household → copied one by one; non-numeric IDs get
  `_c<k>`, which is fine because the `crossborder` subpopulation does not choose modes). It now logs the
  number of agents with each flag (expected 0 on Piora).

### Files changed

- `abmt2026-projectcode/switzerland/src/main/java/org/eqasim/switzerland/ch_cmdp/shuttle/AgentCloner.java`:
  `keepOnlySelectedPlans` before cloning; copies get the original's score explicitly; `getRemovedPlans`.
- `.../shuttle/RunCloneAgents.java`: options `--plans-path`, `--households-path`, `--vehicles-path`; output
  files into the output config's folder; empty prefix refused; logs per subpopulation, plans removed,
  cross-border flags.
- Tests (`switzerland/src/test/.../shuttle/`): `TestAgentCloner` + `testOnlySelectedPlanKept`,
  `testFactorOne`, a `_cbexpand` ID; new `TestRunCloneAgents` (from "baseline output" files, factor 1,
  missing file, flag count). 18 tests, all pass (12 before).
- `abmt-2026/assignment3_analysis/jobs/piora/`: `piora_env.sh` (`BASELINE_OUTPUT`, `LAST_ITERATION`),
  `prepare.sbatch` (rewritten: baseline outputs, ×10 and ×1, network check), `run_simulation.sbatch`
  (header on iterations, last-iteration check), `submit_runs.sh` and `variants.sh` (default 60),
  `timing_test.sh` (header). `shuttle_test.sh` and `collect_outputs.sh` unchanged.
- `abmt-2026/assignment3_analysis/synthetic_smoke_test.py`: `--baseline-output` (stand-in with two plans per
  agent, the old walk plan first, the selected plan second, a `carASC` each) and `--check-cloned`.
- `abmt-2026/assignment3_analysis/jobs/run_synthetic_smoke_test.sh`: the chain of `prepare.sbatch` on the
  stand-in (clone ×2 and ×1 with `--plans-path` etc., check the clones, reference and shuttle configs),
  3 iterations, check of the last iteration.
- Docs: this section, `shuttle_progress.md` (sections 1, 5, 6, 10, 11), `shuttle_code_guide.md` (pipeline
  and "what every run starts from", `AgentCloner`/`RunCloneAgents` with cross-border, `adaptBase`, tests,
  job scripts, smoke test, iterations).

### Tests run

- Unit tests: 18, all pass (`mvn -o -pl switzerland -am -DskipTests -Pstandalone package`, then JUnit as in
  section 8 of the code guide).
- Smoke test (`bash jobs/run_synthetic_smoke_test.sh /tmp/shuttle_smoke_from_outputs`, about 3 min): the
  clones have one plan each, the selected one, and a `carASC` (200 for ×2, 100 for ×1); all configs name the
  input network; the shuttle run reaches iteration 2 with 48 shuttle rides in its last iteration (the
  stand-in gives every agent a random `carASC`, so the numbers are not comparable with the earlier run's
  45). Run twice, the second time with the final jar; same result. `RunCloneAgents`' log on the stand-in:
  0 flagged agents, 100 non-selected plans removed, 100 → 200 agents.
- The Piora scripts were syntax-checked (`bash -n`) but not run: they need Slurm and the real baseline files.
  The smoke test makes the same `RunCloneAgents` and `RunAdaptConfigForShuttle` calls as `prepare.sbatch`,
  on the stand-in.

### For the runs on Piora

1. The baseline's `output_plans.xml.gz`, `output_households.xml.gz`, `output_vehicles.xml.gz` into
   `BASELINE_OUTPUT` (Hatim's decision; personal data). The course's input agents and households files are
   not needed there.
2. In the prepare log: "Agents flagged by the cross-border calibration" (expected 0 and 0), "Non-selected
   plans removed" (expected a few percent of the agents), and the network check (every config names
   `neuchatel_network.xml.gz`).
