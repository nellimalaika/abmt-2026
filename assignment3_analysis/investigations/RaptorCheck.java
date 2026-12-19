// Routes requests with SwissRailRaptor set up as in the eqasim runs, to check which PT route the router returns
// for a trip at a given departure time (docs/long_waits_342.md, question 5).
//
// Set-up as in the runs: RaptorUtils.createStaticConfig and EqasimRaptorUtils.createParameters from the run's
// output_config.xml (transitRouter, swissRailRaptor, eqasim:raptor, walk speed), default stop finder, route
// selector and cost calculators. Not reproduced: SwissRailRaptor transit vehicles and occupancy data (not used
// with useCapacityConstraints=false). Activities are wrapped as link + coordinate (nearest car link).
//
// Input on stdin, one request per line: label;origin x;origin y;destination x;destination y;departure_s
// (from long_waits_342.py --router-requests; the lines hold coordinates, so pipe them, never save them).
// Output: one line per request and schedule: schedule | label | departure | legs (line, route variant, stops,
// arrival at the stop, wait) | arrival. No coordinates or ids are printed.
//
// Usage, from the project root (one to two minutes, about 6 GB of memory):
//   python abmt-2026/assignment3_analysis/investigations/long_waits_342.py --router-requests \
//     | java -Xmx8g -cp abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar \
//         abmt-2026/assignment3_analysis/investigations/RaptorCheck.java \
//         scenario_inputs/runs/lelocle_f8/output_config.xml scenario_inputs/neuchatel_network.xml.gz \
//         scenario_inputs/neuchatel_transit_schedule.xml.gz,abmt-2026/assignment3_analysis/results/le_locle_piora/inputs/fahrplan_ohne_342_09_15.xml.gz
import ch.sbb.matsim.config.SwissRailRaptorConfigGroup;
import ch.sbb.matsim.routing.pt.raptor.RaptorParameters;
import ch.sbb.matsim.routing.pt.raptor.RaptorParametersForPerson;
import ch.sbb.matsim.routing.pt.raptor.RaptorUtils;
import ch.sbb.matsim.routing.pt.raptor.SwissRailRaptor;
import ch.sbb.matsim.routing.pt.raptor.SwissRailRaptorData;
import org.eqasim.core.components.raptor.EqasimRaptorConfigGroup;
import org.eqasim.core.components.raptor.EqasimRaptorUtils;
import org.matsim.api.core.v01.Coord;
import org.matsim.api.core.v01.Id;
import org.matsim.api.core.v01.Scenario;
import org.matsim.api.core.v01.network.Network;
import org.matsim.api.core.v01.population.Leg;
import org.matsim.api.core.v01.population.Person;
import org.matsim.api.core.v01.population.PlanElement;
import org.matsim.core.config.Config;
import org.matsim.core.config.ConfigUtils;
import org.matsim.core.network.NetworkUtils;
import org.matsim.core.network.io.MatsimNetworkReader;
import org.matsim.core.population.PopulationUtils;
import org.matsim.core.router.DefaultRoutingRequest;
import org.matsim.core.scenario.ScenarioUtils;
import org.matsim.facilities.FacilitiesUtils;
import org.matsim.pt.routes.TransitPassengerRoute;
import org.matsim.pt.transitSchedule.api.TransitScheduleReader;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.List;

public class RaptorCheck {
  static String clock(double t) {
    int s = (int) Math.round(t);
    return String.format("%02d:%02d", s / 3600, (s % 3600) / 60);
  }

  public static void main(String[] a) throws Exception {
    Config config = ConfigUtils.loadConfig(a[0], new SwissRailRaptorConfigGroup(), new EqasimRaptorConfigGroup());
    var eqasimRaptor = (EqasimRaptorConfigGroup) config.getModules().get(EqasimRaptorConfigGroup.GROUP_NAME);
    Scenario base = ScenarioUtils.createScenario(config);
    new MatsimNetworkReader(base.getNetwork()).readFile(a[1]);
    Network carNetwork = NetworkUtils.createNetwork();
    for (var link : base.getNetwork().getLinks().values()) {
      if (!link.getAllowedModes().contains("car")) continue;
      for (var node : List.of(link.getFromNode(), link.getToNode()))
        if (!carNetwork.getNodes().containsKey(node.getId()))
          carNetwork.addNode(NetworkUtils.createNode(node.getId(), node.getCoord()));
      NetworkUtils.createAndAddLink(carNetwork, link.getId(), carNetwork.getNodes().get(link.getFromNode().getId()),
          carNetwork.getNodes().get(link.getToNode().getId()), link.getLength(), link.getFreespeed(),
          link.getCapacity(), link.getNumberOfLanes());
    }
    List<String[]> requests = new ArrayList<>();
    try (var in = new BufferedReader(new InputStreamReader(System.in))) {
      for (String line; (line = in.readLine()) != null; ) if (!line.isBlank()) requests.add(line.split(";"));
    }
    Person person = PopulationUtils.getFactory().createPerson(Id.createPersonId("router-check"));
    for (String schedulePath : a[2].split(",")) {
      Scenario scenario = ScenarioUtils.createScenario(config);
      new TransitScheduleReader(scenario).readFile(schedulePath);
      var schedule = scenario.getTransitSchedule();
      var data = SwissRailRaptorData.create(schedule, null, RaptorUtils.createStaticConfig(config), base.getNetwork(), null);
      RaptorParameters parameters = EqasimRaptorUtils.createParameters(config, eqasimRaptor, schedule, false);
      var raptor = new SwissRailRaptor.Builder(data, config).with((RaptorParametersForPerson) p -> parameters).build();
      String tag = schedulePath.contains("ohne_342") ? "without 72 runs" : "full timetable";
      for (String[] r : requests) {
        Coord origin = new Coord(Double.parseDouble(r[1]), Double.parseDouble(r[2]));
        Coord destination = new Coord(Double.parseDouble(r[3]), Double.parseDouble(r[4]));
        double departure = Double.parseDouble(r[5]);
        var from = FacilitiesUtils.wrapLinkAndCoord(NetworkUtils.getNearestLink(carNetwork, origin), origin);
        var to = FacilitiesUtils.wrapLinkAndCoord(NetworkUtils.getNearestLink(carNetwork, destination), destination);
        List<? extends PlanElement> legs = raptor.calcRoute(DefaultRoutingRequest.withoutAttributes(from, to, departure, person));
        StringBuilder text = new StringBuilder();
        if (legs == null) text.append("no PT route (direct walk x directWalkFactor is cheaper)");
        else {
          double arrival = departure;
          for (var element : legs) {
            if (!(element instanceof Leg leg)) continue;
            double start = leg.getDepartureTime().seconds(), duration = leg.getTravelTime().seconds();
            arrival = start + duration;
            if (leg.getRoute() instanceof TransitPassengerRoute route) {
              double boarding = route.getBoardingTime().isDefined() ? route.getBoardingTime().seconds() : start;
              String[] parts = route.getRouteId().toString().split("\\.");
              text.append(String.format("[%s %s, %s -> %s, at stop %s, wait %.0f min] ",
                  route.getLineId().toString().replace("-j26-1", ""),
                  parts.length >= 2 ? parts[parts.length - 2] + "." + parts[parts.length - 1] : "",
                  schedule.getFacilities().get(route.getAccessStopId()).getName(),
                  schedule.getFacilities().get(route.getEgressStopId()).getName(), clock(start), (boarding - start) / 60));
            } else text.append(String.format("%s %.0f min, ", leg.getMode(), duration / 60));
          }
          text.append("arrive ").append(clock(arrival));
        }
        System.out.println(tag + " | " + r[0] + " | departure " + clock(departure) + " | " + text);
      }
    }
  }
}
