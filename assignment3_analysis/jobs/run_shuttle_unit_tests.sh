#!/bin/bash
# Builds the standalone jar (offline) and runs the shuttle unit tests with JUnit directly
# (Maven's test runner plugin is not in the offline repository; -DskipTests still compiles the tests). Run from anywhere in WSL.
set -euo pipefail
cd "$(dirname "$0")/../../../abmt2026-projectcode"
mvn -o -q -pl switzerland -am -DskipTests -Pstandalone package
R=~/.m2/repository
CP=switzerland/target/switzerland-2.0.0.jar:switzerland/target/test-classes
CP=$CP:$R/junit/junit/4.13.1/junit-4.13.1.jar:$(ls $R/org/hamcrest/hamcrest-core/*/hamcrest-core-*.jar | head -1)
P=org.eqasim.switzerland.ch_cmdp.shuttle
java -cp "$CP" org.junit.runner.JUnitCore $P.TestShuttlePredictor $P.TestAgentCloner $P.TestRunCloneAgents \
  $P.TestRunAdaptConfigForShuttle $P.TestShuttleMainModeIdentifier $P.TestShuttleDiagnostics \
  $P.TestShuttleFeederUtilityEstimator $P.TestShuttleFares $P.TestWaitRuleConstraint $P.TestShuttleServices \
  $P.TestWholeTicket $P.TestShuttleSubstituteTrip $P.TestTripCacheByDepartureTime \
  $P.TestWaitRuleLeakCheck $P.TestShuttleSharingMetricsTracker $P.TestShuttleRequestWindow
