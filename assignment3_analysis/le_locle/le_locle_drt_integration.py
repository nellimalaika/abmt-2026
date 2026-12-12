#!/usr/bin/env python3
"""Le Locle: eigenstaendige Shuttle-Erweiterung fuer MATSim (10%-Stichprobe).

Verarbeitet alle Szenariodaten ausschliesslich lokal. Ohne --run-check wird keine
Simulation gestartet. --run-check startet genau eine Variante, Iteration 0 bis
--iterations (Standard 60, wie B0). --iterations 2 ergibt den frueheren Ersttest.

--max-first-wait-min schaltet die Wartezeitregel ein: OeV-Verbindungen, deren erstes
Fahrzeug spaeter als die Grenze abfaehrt, sind in der Verkehrsmittelwahl nicht
waehlbar. Die Regel gilt dann in beiden Shuttle-Varianten, und zusaetzlich wird
B0_wartezeitregel vorbereitet: B0 mit derselben Regel, sonst unveraendert. Shuttle-
Laeufe mit Regel duerfen nur mit diesem B0 verglichen werden.
"""

import argparse
from datetime import datetime
import errno
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

MAIN_CLASS = "org.eqasim.switzerland.ch_cmdp.LeLocleShuttle"
# S<Fahrzeuge>_<Plaetze>plaetze; muss zu SEATS in le_locle_fahrzeuge_und_halte.py passen.
NAMES = ("S1_8plaetze", "S2_8plaetze")
# B0 lief ueber 60 Iterationen; laengere Shuttle-Laeufe waeren nicht vergleichbar.
MAX_LAST_ITERATION = 60
# B0 mit Wartezeitregel; Ausgabe in <Arbeitskopie>/B0_wartezeitregel/output.
B0_RULE = "B0_wartezeitregel"

JAVA_SOURCE = r"""package org.eqasim.switzerland.ch_cmdp;

import com.google.inject.Inject;
import com.google.inject.Injector;
import com.google.inject.Provider;
import com.google.inject.Provides;
import com.google.inject.Singleton;
import java.nio.file.*;
import java.util.*;
import java.io.IOException;
import org.eqasim.core.components.config.EqasimConfigGroup;
import org.eqasim.core.components.calibration.VariablesWriter;
import org.eqasim.core.components.transit.EqasimTransitQSimModule;
import org.eqasim.core.components.transit.events.PublicTransitEvent;
import org.eqasim.core.simulation.mode_choice.AbstractEqasimExtension;
import org.eqasim.core.simulation.mode_choice.utilities.UtilityEstimator;
import org.eqasim.core.simulation.mode_choice.utilities.predictors.PtPredictor;
import org.eqasim.core.simulation.mode_choice.utilities.predictors.PredictorUtils;
import org.eqasim.core.simulation.mode_choice.utilities.variables.PtVariables;
import org.eqasim.core.simulation.modes.drt.utils.AdaptConfigForDrt;
import org.eqasim.core.simulation.modes.feeder_drt.config.*;
import org.eqasim.core.simulation.modes.feeder_drt.router.FeederDrtRoutingModule;
import org.eqasim.core.simulation.modes.feeder_drt.router.access_egress_stop_search.*;
import org.eqasim.core.simulation.modes.feeder_drt.router.access_egress_stop_selection.AccessEgressStopSelector;
import org.eqasim.core.simulation.modes.feeder_drt.analysis.FeederDrtAnalysisListener;
import org.eqasim.core.simulation.modes.feeder_drt.analysis.passengers.FeederTripSequenceListener;
import org.eqasim.core.simulation.modes.feeder_drt.analysis.passengers.FeederTripSequenceWriter;
import org.eqasim.core.simulation.modes.drt.analysis.utils.VehicleRegistry;
import org.eqasim.switzerland.ch_cmdp.StrategyWeightDecay.StrategyWeightDecayModule;
import org.eqasim.switzerland.ch_cmdp.tolls.TollsModule;
import org.eqasim.switzerland.ch_cmdp.utils.link_stats.DetailedLinkStatisticsModule;
import org.eqasim.switzerland.ch_cmdp.transit_dwell.*;
import org.eqasim.switzerland.ch_cmdp.mode_choice.utilities.mode_availability.SwissDetailedModeAvailability;
import org.eqasim.switzerland.ch_cmdp.mode_choice.utilities.estimators.SwissPtDetailedUtilityEstimator;
import org.eqasim.switzerland.ch_cmdp.mode_choice.utilities.predictors.*;
import org.eqasim.switzerland.ch_cmdp.mode_choice.utilities.variables.SwissPtVariables;
import org.eqasim.switzerland.ch_cmdp.mode_choice.parameters.*;
import org.eqasim.switzerland.ch_cmdp.mode_choice.costs.SwissPtCostModel;
import org.eqasim.switzerland.ch_cmdp.mode_choice.costs.pt.SwissPtStageCostCalculator;
import org.eqasim.switzerland.ch_cmdp.utils.pricing.inputs.*;
import org.matsim.api.core.v01.*;
import org.matsim.api.core.v01.population.*;
import org.matsim.api.core.v01.network.Network;
import org.matsim.api.core.v01.events.*;
import org.matsim.api.core.v01.events.handler.*;
import org.matsim.vehicles.Vehicle;
import org.matsim.core.api.experimental.events.VehicleArrivesAtFacilityEvent;
import org.matsim.core.api.experimental.events.handler.VehicleArrivesAtFacilityEventHandler;
import org.matsim.contrib.drt.routing.DrtRoute;
import org.matsim.contrib.drt.run.*;
import org.matsim.contrib.drt.optimizer.constraints.DrtOptimizationConstraintsSetImpl;
import org.matsim.contrib.drt.optimizer.rebalancing.RebalancingParams;
import org.matsim.contrib.dvrp.run.*;
import org.matsim.contrib.dvrp.vrpagent.TaskStartedEvent;
import org.matsim.contrib.dvrp.vrpagent.TaskStartedEventHandler;
import org.matsim.contribs.discrete_mode_choice.model.DiscreteModeChoiceTrip;
import org.matsim.contribs.discrete_mode_choice.model.constraints.AbstractTripConstraint;
import org.matsim.contribs.discrete_mode_choice.model.trip_based.*;
import org.matsim.contribs.discrete_mode_choice.model.trip_based.candidates.*;
import org.matsim.contribs.discrete_mode_choice.modules.config.DiscreteModeChoiceConfigGroup;
import org.matsim.core.config.*;
import org.matsim.core.config.groups.ScoringConfigGroup;
import org.matsim.core.controler.Controler;
import org.matsim.core.controler.OutputDirectoryHierarchy;
import org.matsim.core.controler.events.*;
import org.matsim.core.modal.ModalAnnotationCreator;
import org.matsim.core.mobsim.qsim.components.QSimComponentsConfig;
import org.matsim.core.population.routes.RouteUtils;
import org.matsim.core.router.*;
import org.matsim.core.scenario.ScenarioUtils;
import org.matsim.core.utils.collections.QuadTree;
import org.matsim.facilities.Facility;
import org.matsim.pt.routes.*;
import org.matsim.pt.transitSchedule.api.*;
import ch.sbb.matsim.mobsim.qsim.SBBTransitModule;
import ch.sbb.matsim.mobsim.qsim.pt.SBBTransitEngineQSimModule;

/** Standalone extension; no changes to the course repository. */
public class LeLocleShuttle {
  static final String DRT="le_locle_shuttle", FEEDER="le_locle_shuttle_pt";
  static final String GROUP="leLocleShuttle", AVAIL="LeLocleAvailability", CONSTRAINT="LeLocleScope";
  static final String ESTIMATOR="LeLoclePtEstimator", BUFFER="le_locle_buffer interaction";
  static final double BEGIN=32400, BOOK_END=54000, END=54900, BUFFER_S=300;
  static final String WAIT_GROUP="leLocleFirstWait", WAIT_CONSTRAINT="LeLocleFirstWait";

  /** Optional rule for B0 and the shuttle runs alike: a PT connection whose first
   * vehicle leaves later than the limit is not offered to the mode choice. The Swiss
   * PT utility ignores the wait before the first vehicle, and departure times are fixed.
   */
  public static class FirstWaitConfigGroup extends ReflectiveConfigGroup {
    private double maxFirstWait_min=60;
    public FirstWaitConfigGroup() {super(WAIT_GROUP);}
    @StringGetter("maxFirstWait_min") public double getMaxFirstWait_min() {return maxFirstWait_min;}
    @StringSetter("maxFirstWait_min") public void setMaxFirstWait_min(double value) {maxFirstWait_min=value;}
  }

  static double firstWaitLimit_s(Config c) {
    if(!(c.getModules().get(WAIT_GROUP) instanceof FirstWaitConfigGroup g))
      throw new IllegalStateException("Typed first-wait settings missing");
    double minutes=g.getMaxFirstWait_min();
    if(!Double.isFinite(minutes)||minutes<=0) throw new IllegalArgumentException("Invalid first-wait limit");
    return minutes*60;
  }

  static boolean firstWaitActive(Config c) {
    boolean group=c.getModules().containsKey(WAIT_GROUP);
    boolean named=DiscreteModeChoiceConfigGroup.getOrCreate(c).getTripConstraints().contains(WAIT_CONSTRAINT);
    if(group!=named) throw new IllegalStateException("First-wait rule is configured only halfway");
    return group;
  }

  static void addFirstWaitRule(Config c,String minutes) {
    if("off".equals(minutes)) return;
    var g=new FirstWaitConfigGroup();g.setMaxFirstWait_min(Double.parseDouble(minutes));c.addModule(g);
    firstWaitLimit_s(c);
    var dmc=DiscreteModeChoiceConfigGroup.getOrCreate(c);
    Set<String> constraints=new HashSet<>(dmc.getTripConstraints());constraints.add(WAIT_CONSTRAINT);dmc.setTripConstraints(constraints);
  }

  static class FirstWaitConstraint extends AbstractTripConstraint {
    final double limit_s;
    FirstWaitConstraint(double limit_s) {this.limit_s=limit_s;}
    static boolean fixedMode(Activity a) {return "outside".equals(a.getType())||"border".equals(a.getType());}
    /** Wait before the first vehicle; a shuttle as first vehicle is bounded by its own limits. */
    static double firstWait_s(List<? extends PlanElement> elements) {
      for(var element:elements) if(element instanceof Leg leg) {
        if(DRT.equals(leg.getMode())) return 0;
        if("pt".equals(leg.getMode())&&leg.getRoute() instanceof TransitPassengerRoute r) {
          if(!r.getBoardingTime().isDefined()||!leg.getDepartureTime().isDefined()) return 0;
          return Math.max(0,r.getBoardingTime().seconds()-leg.getDepartureTime().seconds());
        }
      }
      return 0;
    }
    @Override public boolean validateAfterEstimation(DiscreteModeChoiceTrip t,TripCandidate c,List<TripCandidate> previous) {
      if(!"pt".equals(c.getMode())&&!FEEDER.equals(c.getMode())) return true;
      // Border and outside trips keep their initial mode (BorderConstraint,
      // OutsideConstraint); rejecting it would leave the person without any choice.
      if(fixedMode(t.getOriginActivity())||fixedMode(t.getDestinationActivity())) return true;
      if(!(c instanceof RoutedTripCandidate routed)) return true;
      return firstWait_s(routed.getRoutedPlanElements())<=limit_s;
    }
    public static class Factory implements TripConstraintFactory {
      final double limit_s;
      @Inject public Factory(Config c) {limit_s=firstWaitLimit_s(c);}
      @Override public TripConstraint createConstraint(Person p,List<DiscreteModeChoiceTrip> trips,Collection<String> modes) {
        return new FirstWaitConstraint(limit_s);
      }
    }
  }

  public static class FirstWaitModule extends AbstractEqasimExtension {
    @Override protected void installEqasimExtension() {
      bindTripConstraintFactory(WAIT_CONSTRAINT).to(FirstWaitConstraint.Factory.class);
    }
  }

  public static class ShuttleConfigGroup extends ReflectiveConfigGroup {
    private String stopsFile;
    private String railStopIds;
    private double accessRadius_m=500;
    private boolean technicalOnly=true;

    public ShuttleConfigGroup() {super(GROUP);}
    @StringGetter("stopsFile") public String getStopsFile() {return stopsFile;}
    @StringSetter("stopsFile") public void setStopsFile(String value) {stopsFile=value;}
    @StringGetter("railStopIds") public String getRailStopIds() {return railStopIds;}
    @StringSetter("railStopIds") public void setRailStopIds(String value) {railStopIds=value;}
    @StringGetter("accessRadius_m") public double getAccessRadius_m() {return accessRadius_m;}
    @StringSetter("accessRadius_m") public void setAccessRadius_m(double value) {accessRadius_m=value;}
    @StringGetter("technicalOnly") public boolean isTechnicalOnly() {return technicalOnly;}
    @StringSetter("technicalOnly") public void setTechnicalOnly(boolean value) {technicalOnly=value;}
  }

  static class Settings {
    final String stops;
    final Set<String> railIds;
    final double radius;
    Settings(Config c) {
      if(!(c.getModules().get(GROUP) instanceof ShuttleConfigGroup g))
        throw new IllegalStateException("Typed shuttle settings missing");
      stops=g.getStopsFile();
      railIds=Set.copyOf(Arrays.asList(g.getRailStopIds().split(",")));
      radius=g.getAccessRadius_m();
      if(!Double.isFinite(radius)||radius<=0) throw new IllegalArgumentException("Invalid access radius");
    }
  }

  static class Scope {
    final Settings settings;
    final Scenario scenario;
    final List<TransitStopFacility> stops;
    Scope(Settings s, Scenario scenario) {
      this.settings=s; this.scenario=scenario;
      var temporary=ScenarioUtils.createScenario(ConfigUtils.createConfig());
      new TransitScheduleReader(temporary).readFile(s.stops);
      stops=List.copyOf(temporary.getTransitSchedule().getFacilities().values());
      if(stops.isEmpty()) throw new IllegalStateException("Empty shuttle stop set");
      for(var stop:stops) {
        var link=scenario.getNetwork().getLinks().get(stop.getLinkId());
        if(link==null||!link.getAllowedModes().contains("car")) throw new IllegalStateException("Invalid shuttle stop link");
      }
      for(String id:s.railIds) if(!scenario.getTransitSchedule().getFacilities().containsKey(Id.create(id,TransitStopFacility.class)))
        throw new IllegalStateException("Missing station stop: "+id);
    }
    boolean near(Coord c) {
      if(c==null) return false;
      for(var s:stops) if(Math.hypot(c.getX()-s.getCoord().getX(),c.getY()-s.getCoord().getY())<=settings.radius) return true;
      return false;
    }
    Coord coord(Activity a) {
      if(a.getCoord()!=null) return a.getCoord();
      if(a.getFacilityId()!=null) {
        var f=scenario.getActivityFacilities().getFacilities().get(a.getFacilityId());
        if(f!=null) return f.getCoord();
      }
      var l=a.getLinkId()==null?null:scenario.getNetwork().getLinks().get(a.getLinkId());
      return l==null?null:l.getCoord();
    }
    boolean near(Activity a) {
      if("outside".equals(a.getType())||"border".equals(a.getType())) return false;
      return near(coord(a));
    }
    boolean local(DiscreteModeChoiceTrip t) {return near(t.getOriginActivity())&&near(t.getDestinationActivity());}
    boolean feeder(DiscreteModeChoiceTrip t) {return near(t.getOriginActivity())!=near(t.getDestinationActivity());}
  }

  public static class Availability extends SwissDetailedModeAvailability {
    final Scope scope;
    @Inject public Availability(Scope scope) {this.scope=scope;}
    @Override public Collection<String> getAvailableModes(Person p,List<DiscreteModeChoiceTrip> trips) {
      Set<String> modes=new HashSet<>(super.getAvailableModes(p,trips));
      if(Boolean.TRUE.equals(p.getAttributes().getAttribute("isFreight"))) return modes;
      for(var t:trips) {if(scope.local(t)) modes.add(DRT); if(scope.feeder(t)) modes.add(FEEDER);}
      return modes;
    }
  }

  static class ScopeConstraint extends AbstractTripConstraint {
    final Scope scope;
    ScopeConstraint(Scope s) {scope=s;}
    @Override public boolean validateBeforeEstimation(DiscreteModeChoiceTrip t,String mode,List<String> previous) {
      return DRT.equals(mode)?scope.local(t):!FEEDER.equals(mode)||scope.feeder(t);
    }
    @Override public boolean validateAfterEstimation(DiscreteModeChoiceTrip t,TripCandidate c,List<TripCandidate> previous) {
      if(!DRT.equals(c.getMode())&&!FEEDER.equals(c.getMode())) return true;
      if(!(c instanceof RoutedTripCandidate routed)) return false;
      boolean drt=false,rail=false;
      for(var element:routed.getRoutedPlanElements()) if(element instanceof Leg leg) {
        if(DRT.equals(leg.getMode())) {
          drt=true;
          if(!(leg.getRoute() instanceof DrtRoute r)||!leg.getDepartureTime().isDefined()) return false;
          double start=leg.getDepartureTime().seconds();
          double finish=start+r.getMaxTravelTime()+r.getConstraints().getMaxWaitTime();
          if(start<BEGIN||start>=BOOK_END||!Double.isFinite(finish)||finish>END) return false;
        } else if("pt".equals(leg.getMode())&&leg.getRoute() instanceof TransitPassengerRoute r) {
          var line=scope.scenario.getTransitSchedule().getTransitLines().get(r.getLineId());
          var route=line==null?null:line.getRoutes().get(r.getRouteId());
          if(route!=null&&Set.of("rail","train").contains(route.getTransportMode())) rail=true;
        }
      }
      return drt&&(!FEEDER.equals(c.getMode())||rail);
    }
    public static class Factory implements TripConstraintFactory {
      final Scope scope;
      @Inject public Factory(Scope s) {scope=s;}
      @Override public TripConstraint createConstraint(Person p,List<DiscreteModeChoiceTrip> trips,Collection<String> modes) {
        return new ScopeConstraint(scope);
      }
    }
  }

  /** Private, unsimulated schedule used only to reuse the existing Swiss fare calculator. */
  static class FareContext {
    final TransitSchedule schedule;
    final ZonalRegistry zones;
    final NetworkOfDistances distances;
    final Map<String,TransitStopFacility> byLink=new TreeMap<>();
    final Map<String,TransitRoute> pairRoutes=new HashMap<>();
    final TransitLine pricingLine;
    FareContext(Scope scope,ZonalRegistry zones,NetworkOfDistances distances) {
      this.zones=zones; this.distances=distances;
      schedule=ScenarioUtils.createScenario(ConfigUtils.createConfig()).getTransitSchedule();
      var actual=scope.scenario.getTransitSchedule();
      for(var f:actual.getFacilities().values()) schedule.addStopFacility(f);
      for(var l:actual.getTransitLines().values()) schedule.addTransitLine(l);
      var factory=schedule.getFactory();
      pricingLine=factory.createTransitLine(Id.create("__le_locle_pricing_only__",TransitLine.class));
      if(schedule.getTransitLines().containsKey(pricingLine.getId())) throw new IllegalStateException("Pricing line ID collision");
      schedule.addTransitLine(pricingLine);
      for(var s:scope.stops) {
        var publicStop=actual.getFacilities().get(s.getId());
        if(publicStop==null) throw new IllegalStateException("Pricing stop missing from original timetable: "+s.getId());
        String link=s.getLinkId().toString();
        var old=byLink.get(link);
        if(old!=null&&!zoneSignature(old).equals(zoneSignature(publicStop)))
          throw new IllegalStateException("Stops on one shuttle link have different fare zones: "+link);
        if(old==null||publicStop.getId().toString().compareTo(old.getId().toString())<0) byLink.put(link,publicStop);
      }
      int index=0;
      for(var from:byLink.entrySet()) for(var to:byLink.entrySet()) {
        var a=from.getValue(); var b=to.getValue();
        var route=factory.createTransitRoute(Id.create("fare_"+(index++),TransitRoute.class),
          RouteUtils.createLinkNetworkRouteImpl(a.getLinkId(),b.getLinkId()),
          List.of(factory.createTransitRouteStop(a,0,0),factory.createTransitRouteStop(b,1,1)),"bus");
        pricingLine.addRoute(route);
        pairRoutes.put(from.getKey()+"\n"+to.getKey(),route);
      }
    }
    Set<String> zoneSignature(TransitStopFacility stop) {
      String id=stop.getId().toString().replaceAll("\\.link.*$","");
      String simple=id.contains(":")?id.split("[:\\.]")[0]:id;
      Set<String> result=new HashSet<>();
      for(String key:new HashSet<>(Arrays.asList(id,simple))) for(var z:zones.getZones(key))
        result.add(z.getAuthority().getId()+":"+z.getZoneId());
      return result;
    }
    List<PlanElement> forPricing(List<? extends PlanElement> elements,PopulationFactory factory) {
      List<PlanElement> result=new ArrayList<>();
      for(var e:elements) {
        if(e instanceof Leg leg&&DRT.equals(leg.getMode())) {
          String a=leg.getRoute().getStartLinkId().toString(), b=leg.getRoute().getEndLinkId().toString();
          var from=byLink.get(a); var to=byLink.get(b); var ref=pairRoutes.get(a+"\n"+b);
          if(from==null||to==null||ref==null) throw new IllegalStateException("No pricing proxy for shuttle stop links");
          var route=new DefaultTransitPassengerRoute(from.getLinkId(),to.getLinkId(),from.getId(),to.getId(),pricingLine.getId(),ref.getId());
          route.setDistance(leg.getRoute().getDistance());
          route.setTravelTime(leg.getTravelTime().seconds());
          route.setBoardingTime(leg.getDepartureTime().seconds());
          var pt=factory.createLeg("pt"); pt.setDepartureTime(leg.getDepartureTime().seconds());
          pt.setTravelTime(leg.getTravelTime().seconds()); pt.setRoute(route); result.add(pt);
        } else result.add(e);
      }
      return result;
    }
  }

  static class NoCacheFarePredictor extends SwissPtRoutePredictor {
    NoCacheFarePredictor(FareContext f) {super(f.schedule,f.zones,f.distances);}
    @Override public SwissPtVariables predictVariables(Person p,DiscreteModeChoiceTrip t,List<? extends PlanElement> es) {
      return predictPtVariables(es);
    }
  }

  static class ShuttlePredictor extends PtPredictor {
    final SwissPtCostModel fare;
    final FareContext context;
    final PopulationFactory factory;
    ShuttlePredictor(SwissPtCostModel fare,FareContext context,PopulationFactory factory) {
      super(fare); this.fare=fare;this.context=context;this.factory=factory;
    }
    @Override public PtVariables predictVariables(Person p,DiscreteModeChoiceTrip t,List<? extends PlanElement> es) {
      return predict(p,t,es);
    }
    @Override public PtVariables predict(Person p,DiscreteModeChoiceTrip t,List<? extends PlanElement> es) {
      double ride=0,wait=0,walk=0;int vehicles=0;boolean first=true;
      for(var e:es) {
        if(e instanceof Activity a&&BUFFER.equals(a.getType())) {wait+=BUFFER_S/60;continue;}
        if(!(e instanceof Leg l)) continue;
        if(DRT.equals(l.getMode())) {
          DrtRoute r=(DrtRoute)l.getRoute();
          ride+=r.getMaxTravelTime()/60; wait+=r.getConstraints().getMaxWaitTime()/60;
          vehicles++;first=false;
        } else if("pt".equals(l.getMode())) {
          var r=(TransitPassengerRoute)l.getRoute();
          double w=r.getBoardingTime().seconds()-l.getDepartureTime().seconds();
          ride+=Math.max(0,l.getTravelTime().seconds()-w)/60;
          if(!first) wait+=Math.max(0,w)/60;
          first=false;vehicles++;
        } else if("transit_walk".equals(l.getMode())) wait+=l.getTravelTime().seconds()/60;
        else if(Set.of("walk","non_network_walk").contains(l.getMode())) walk+=l.getTravelTime().seconds()/60;
        else throw new IllegalStateException("Unexpected mode in shuttle/PT alternative: "+l.getMode());
      }
      double cost=fare.calculateCost_MU(p,t,context.forPricing(es,factory));
      return new PtVariables(ride,wait,walk,Math.max(0,vehicles-1),cost,PredictorUtils.calculateEuclideanDistance_km(t));
    }
  }

  public static class ShuttleUtility implements UtilityEstimator {
    final SwissPtDetailedUtilityEstimator delegate;
    ShuttleUtility(SwissCmdpModeParameters p,SwissCostParameters costs,SwissPersonPredictor person,
                   VariablesWriter writer,FareContext context,SwissPtStageCostCalculator calculator,Scenario scenario) {
      var fare=new SwissPtCostModel(costs,person,new NoCacheFarePredictor(context),calculator);
      var predictor=new ShuttlePredictor(fare,context,scenario.getPopulation().getFactory());
      delegate=new SwissPtDetailedUtilityEstimator(p,predictor,person,writer,costs);
    }
    @Override public double estimateUtility(Person p,DiscreteModeChoiceTrip t,List<? extends PlanElement> es) {
      return delegate.estimateUtility(p,t,es);
    }
  }

  public static class ChoiceModule extends AbstractEqasimExtension {
    @Override protected void installEqasimExtension() {
      bindModeAvailability(AVAIL).to(Availability.class);
      bindTripConstraintFactory(CONSTRAINT).to(ScopeConstraint.Factory.class);
      bindUtilityEstimator(ESTIMATOR).to(ShuttleUtility.class);
    }
    @Provides @Singleton public Settings settings(Config c) {return new Settings(c);}
    @Provides @Singleton public Scope scope(Settings s,Scenario scenario) {return new Scope(s,scenario);}
    @Provides @Singleton public FareContext fareContext(Scope s,ZonalRegistry z,NetworkOfDistances n) {return new FareContext(s,z,n);}
    @Provides public ShuttleUtility utility(SwissCmdpModeParameters p,SwissCostParameters c,SwissPersonPredictor person,
      VariablesWriter w,FareContext f,SwissPtStageCostCalculator calc,Scenario scenario) {
      return new ShuttleUtility(p,c,person,w,f,calc,scenario);
    }
  }

  static class LocalSelector implements AccessEgressStopSelector {
    final Scope scope;
    LocalSelector(Scope scope) {this.scope=scope;}
    @Override public Facility getAccessFacility(RoutingRequest r,QuadTree<Facility> tree) {
      var a=r.getFromFacility().getCoord();var b=r.getToFacility().getCoord();
      return scope.near(a)&&!scope.near(b)?tree.getClosest(a.getX(),a.getY()):null;
    }
    @Override public Facility getEgressFacility(RoutingRequest r,QuadTree<Facility> tree) {
      var a=r.getFromFacility().getCoord();var b=r.getToFacility().getCoord();
      return !scope.near(a)&&scope.near(b)?tree.getClosest(b.getX(),b.getY()):null;
    }
  }

  static class BufferedRouter implements RoutingModule {
    final RoutingModule delegate;
    final PopulationFactory factory;
    final Settings settings;
    final boolean conservativeDrt;
    BufferedRouter(RoutingModule delegate,PopulationFactory factory,Settings settings,boolean drt) {
      this.delegate=delegate;this.factory=factory;this.settings=settings;this.conservativeDrt=drt;
    }
    @Override public List<? extends PlanElement> calcRoute(RoutingRequest r) {
      boolean buffer=r.getFromFacility() instanceof TransitStopFacility stop
        && settings.railIds.contains(stop.getId().toString());
      double begin=r.getDepartureTime();
      var shifted=DefaultRoutingRequest.withoutAttributes(r.getFromFacility(),r.getToFacility(),begin+(buffer?BUFFER_S:0),r.getPerson());
      var routed=delegate.calcRoute(shifted);
      if(routed==null) return null;
      List<PlanElement> result=new ArrayList<>();
      if(buffer) {
        var link=r.getFromFacility().getLinkId();
        var zero=factory.createLeg("walk");zero.setDepartureTime(begin);zero.setTravelTime(0);
        var route=RouteUtils.createGenericRouteImpl(link,link);route.setDistance(0);route.setTravelTime(0);zero.setRoute(route);
        result.add(zero);
        var a=factory.createActivityFromLinkId(BUFFER,link);a.setMaximumDuration(BUFFER_S);result.add(a);
      }
      result.addAll(routed);
      if(conservativeDrt) {
        double time=begin;
        for(var e:result) {
          if(e instanceof Leg leg) {
            if(DRT.equals(leg.getMode())) {
              var route=(DrtRoute)leg.getRoute();
              double duration=route.getMaxTravelTime()+route.getConstraints().getMaxWaitTime();
              // Keep DrtRoute.travelTime as the ride limit: getMaxTravelTime() reads it.
              leg.setTravelTime(duration);
            }
            leg.setDepartureTime(time);time+=leg.getTravelTime().seconds();
          } else if(e instanceof Activity a&&a.getMaximumDuration().isDefined()) time+=a.getMaximumDuration().seconds();
        }
      }
      return result;
    }
  }

  public static class RoutingExtension extends org.matsim.core.controler.AbstractModule {
    @Override public void install() {
      addRoutingModuleBinding(FEEDER).toProvider(new Provider<RoutingModule>() {
        @Inject Map<String,Provider<RoutingModule>> routers;
        @Inject Injector injector;
        @Inject Scenario scenario;
        @Inject Settings settings;
        @Inject Scope scope;
        @Override public RoutingModule get() {
          ModalAnnotationCreator<DvrpMode> modal=DvrpModes::mode;
          var search=injector.getProvider(modal.key(AccessEgressStopSearch.class,FEEDER)).get();
          var factory=scenario.getPopulation().getFactory();
          return new FeederDrtRoutingModule(FEEDER,
            new BufferedRouter(routers.get(DRT).get(),factory,settings,true),
            new BufferedRouter(routers.get("pt").get(),factory,settings,false),factory,search,
            new LocalSelector(scope),null,"^outside.*");
        }
      });
    }
  }

  public static class ShuttleAnalysisMainModeIdentifier implements AnalysisMainModeIdentifier {
    private final AnalysisMainModeIdentifier fallback=new DefaultAnalysisMainModeIdentifier();
    @Override public String identifyMainMode(List<? extends PlanElement> elements) {
      boolean shuttle=false,pt=false;
      for(var element:elements) if(element instanceof Leg leg) {
        if(FEEDER.equals(leg.getMode())) return FEEDER;
        if(DRT.equals(leg.getMode())) shuttle=true;
        if("pt".equals(leg.getMode())||"train".equals(leg.getMode())) pt=true;
      }
      if(shuttle) return pt?FEEDER:DRT;
      return fallback.identifyMainMode(elements);
    }
  }

  /** Supplies observed SBB boarding/alighting metadata to the existing trip writer.
   * The adapter calls the sequence listener directly; no synthetic events are
   * published to the simulation or its event file. Its strict trip checks remain.
   */
  public static class SbbFeederTripSequenceListener extends FeederTripSequenceListener
      implements TransitDriverStartsEventHandler,VehicleArrivesAtFacilityEventHandler,PersonLeavesVehicleEventHandler,TaskStartedEventHandler {
    record TransitRun(Id<Person> driver,Id<TransitLine> line,Id<TransitRoute> route,Id<Departure> departure) {}
    record PtRide(TransitRun run,Id<Vehicle> vehicle,Id<TransitStopFacility> from) {}
    final Map<Id<Vehicle>,TransitRun> runs=new HashMap<>();
    final Map<Id<Vehicle>,Id<TransitStopFacility>> stops=new HashMap<>();
    final Map<Id<Person>,PtRide> rides=new HashMap<>();
    final VehicleRegistry fleet;
    int nativePtArrivals=0;

    SbbFeederTripSequenceListener(Map<String,FeederDrtConfigGroup> configs,VehicleRegistry registry,Network network) {
      super(configs,registry,network);fleet=registry;
    }
    // Keep fleet registration and boarding metadata in the same handler queue
    // when MATSim processes different event handlers in parallel.
    @Override public void handleEvent(TaskStartedEvent e) {fleet.handleEvent(e);}
    @Override public void handleEvent(TransitDriverStartsEvent e) {
      runs.put(e.getVehicleId(),new TransitRun(e.getDriverId(),e.getTransitLineId(),e.getTransitRouteId(),e.getDepartureId()));
      stops.remove(e.getVehicleId());
    }
    @Override public void handleEvent(VehicleArrivesAtFacilityEvent e) {stops.put(e.getVehicleId(),e.getFacilityId());}
    @Override public void handleEvent(PersonEntersVehicleEvent e) {
      super.handleEvent(e);
      var run=runs.get(e.getVehicleId());
      if(run==null||run.driver().equals(e.getPersonId())) return;
      var from=stops.get(e.getVehicleId());
      if(from==null) throw new IllegalStateException("SBB feeder analysis: boarding without observed stop");
      if(rides.put(e.getPersonId(),new PtRide(run,e.getVehicleId(),from))!=null)
        throw new IllegalStateException("SBB feeder analysis: duplicate transit boarding");
    }
    @Override public void handleEvent(PersonLeavesVehicleEvent e) {
      var ride=rides.get(e.getPersonId());
      if(ride==null||!ride.vehicle().equals(e.getVehicleId())) return;
      var to=stops.get(e.getVehicleId());
      if(to==null) throw new IllegalStateException("SBB feeder analysis: alighting without observed stop");
      rides.remove(e.getPersonId());
      // The parent consumes IDs only. Unused distance/departure-time fields
      // are explicitly unknown, rather than invented observations.
      super.handleEvent((GenericEvent)new PublicTransitEvent(e.getTime(),e.getPersonId(),
        ride.run().line(),ride.run().route(),ride.from(),to,ride.run().departure(),Double.NaN,Double.NaN));
      nativePtArrivals++;
    }
    @Override public void reset(int iteration) {
      super.reset(iteration);runs.clear();stops.clear();rides.clear();nativePtArrivals=0;
    }
  }

  public static class SbbFeederDrtAnalysisListener extends FeederDrtAnalysisListener {
    static final String FILE="eqasim_feeder_drt_trips.csv";
    final OutputDirectoryHierarchy directory;
    final int interval;
    final VehicleRegistry registry=new VehicleRegistry();
    final SbbFeederTripSequenceListener sequences;
    boolean active=false;
    int lastWritten=-1;
    @Inject public SbbFeederDrtAnalysisListener(EqasimConfigGroup config,MultiModeFeederDrtConfigGroup modes,
      OutputDirectoryHierarchy directory,Network network) {
      super(config,modes,directory,network);
      this.directory=directory;this.interval=config.getAnalysisInterval();
      sequences=new SbbFeederTripSequenceListener(modes.getModeConfigs(),registry,network);
      System.out.println("SBB-ZUBRINGER-AUSWERTUNG: Adapter fuer native PT-Ereignisse bereit.");
    }
    @Override public void notifyIterationStarts(IterationStartsEvent e) {
      active=interval>0&&(e.getIteration()%interval==0||e.isLastIteration());
      if(active) e.getServices().getEvents().addHandler(sequences);
    }
    @Override public void notifyIterationEnds(IterationEndsEvent e) {
      if(!active) return;
      e.getServices().getEvents().removeHandler(sequences);
      try {
        new FeederTripSequenceWriter(sequences).writeTripItems(Path.of(directory.getIterationFilename(e.getIteration(),FILE)).toFile());
        lastWritten=e.getIteration();
        System.out.println("SBB-ZUBRINGER-AUSWERTUNG: beobachtete PT-Abschnitte="+sequences.nativePtArrivals
          +"; abgeschlossene Zubringerfahrten="+sequences.getItemsList().size());
      } catch(IOException error) {throw new RuntimeException(error);}
    }
    @Override public void notifyShutdown(ShutdownEvent e) {
      // Do not replace the original failure with a missing final-analysis file,
      // and do not publish an earlier iteration as the aborted final iteration.
      if(lastWritten<0||lastWritten!=e.getIteration()) return;
      try {
        Files.copy(Path.of(directory.getIterationFilename(lastWritten,FILE)),
          Path.of(directory.getOutputFilename(FILE)),StandardCopyOption.REPLACE_EXISTING);
      } catch(IOException error) {throw new RuntimeException(error);}
    }
  }

  public static class AnalysisExtension extends org.matsim.core.controler.AbstractModule {
    @Override public void install() {
      bind(AnalysisMainModeIdentifier.class).to(ShuttleAnalysisMainModeIdentifier.class).asEagerSingleton();
      bind(FeederDrtAnalysisListener.class).to(SbbFeederDrtAnalysisListener.class).asEagerSingleton();
    }
  }

  public static class Configurator extends SwitzerlandConfigurator {
    Configurator(CommandLine cmd) {
      super(cmd);
      registerConfigGroup(new ShuttleConfigGroup(),true);
      registerConfigGroup(new FirstWaitConfigGroup(),true);
      registerModule(new ChoiceModule());registerModule(new RoutingExtension());
      registerModule(new AnalysisExtension());registerModule(new FirstWaitModule());
    }
  }

  /** B0 as in RunSimulation, plus the optional first-wait rule. No shuttle parts. */
  public static class B0Configurator extends SwitzerlandConfigurator {
    B0Configurator(CommandLine cmd) {
      super(cmd);
      registerConfigGroup(new FirstWaitConfigGroup(),true);
      registerModule(new FirstWaitModule());
    }
  }

  /** Optional arguments after the fixed ones: MATSim's "--config:module.param value" pairs and,
   * for prepare only, "--drt-threads N". Used by the full-size runs on Piora; without them
   * everything behaves as before.
   */
  static class Extras {
    final List<String> config=new ArrayList<>();
    Integer drtThreads=null;
    Extras(String[] a,int from,boolean allowDrtThreads) {
      for(int i=from;i<a.length;i+=2) {
        if(i+1>=a.length) throw new IllegalArgumentException("Option ohne Wert: "+a[i]);
        if(allowDrtThreads&&"--drt-threads".equals(a[i])) {
          drtThreads=Integer.parseInt(a[i+1]);
          if(drtThreads<1) throw new IllegalArgumentException("--drt-threads muss mindestens 1 sein");
        } else if(a[i].startsWith("--config:")) {config.add(a[i]);config.add(a[i+1]);}
        else throw new IllegalArgumentException("Unbekannte Option: "+a[i]);
      }
    }
  }
  static CommandLine command(String config,List<String> extra) throws Exception {
    List<String> args=new ArrayList<>(List.of("--config-path",config));args.addAll(extra);
    return new CommandLine.Builder(args.toArray(String[]::new)).requireOptions("config-path").build();
  }
  static void freezeCheck(ConfigGroup group) {
    if(group.getName().toLowerCase().contains("calibration")) {
      // Allowed: network calibration that only APPLIES the calibrated speeds, capacities and
      // penalties when the run starts and updates nothing (calibrate empty). The full-size runs
      // start from the input network and need this, as the group's Entre-deux-Lacs runs do
      // (RunAdaptConfigForShuttle.adaptBase in the course-code fork).
      if("eqasim:networkCalibration".equals(group.getName())&&"true".equalsIgnoreCase(group.getParams().get("activate"))) {
        String calibrate=group.getParams().get("calibrate");
        if(calibrate!=null&&calibrate.isBlank()) {
          System.out.println("NETZKALIBRIERUNG: kalibrierte Werte werden beim Start angewendet; nichts wird nachgefuehrt (calibrate leer).");
          return;
        }
      }
      for(var p:group.getParams().entrySet()) if(Set.of("activate","runcalibration").contains(p.getKey().toLowerCase())&&"true".equalsIgnoreCase(p.getValue()))
        throw new IllegalStateException("Active calibration: "+group.getName());
      for(var children:group.getParameterSets().values()) for(var child:children) freezeChild(child);
    }
  }
  static void freezeChild(ConfigGroup group) {
    for(var p:group.getParams().entrySet()) if(Set.of("activate","runcalibration").contains(p.getKey().toLowerCase())&&"true".equalsIgnoreCase(p.getValue()))
      throw new IllegalStateException("Active child calibration: "+group.getName());
    for(var children:group.getParameterSets().values()) for(var child:children) freezeChild(child);
  }
  static void stage(Config c,String type) {
    var p=new ScoringConfigGroup.ActivityParams(type);p.setTypicalDuration(1);p.setScoringThisActivityAtAll(false);c.scoring().addActivityParams(p);
  }

  static void configureDrtTimes(Config c) {
    c.qsim().setStartTime(0.0);
    c.qsim().setSimStarttimeInterpretation(
      org.matsim.core.config.groups.QSimConfigGroup.StarttimeInterpretation.onlyUseStarttime);
    if(!c.qsim().getEndTime().isDefined()) c.qsim().setEndTime(30*3600.0);
    if(!Double.isFinite(c.qsim().getEndTime().seconds())||c.qsim().getEndTime().seconds()<END)
      throw new IllegalArgumentException("QSim end time must cover the shuttle service until 15:15");
    c.qsim().setSimEndtimeInterpretation(
      org.matsim.core.config.groups.QSimConfigGroup.EndtimeInterpretation.onlyUseEndtime);
  }

  static void configureShuttleComponents(Configurator configurator,QSimComponentsConfig components,Config c) {
    // Controler.configureQSimComponents starts from the standard components on
    // every call. Include Eqasim's DRT activation in this final SBB callback.
    configurator.configureComponents(components,c);
    // Keep the same SBB transit engine as B0, with a single PT engine active.
    if(components.hasNamedComponent(EqasimTransitQSimModule.COMPONENT_NAME))
      components.removeNamedComponent(EqasimTransitQSimModule.COMPONENT_NAME);
    if(components.hasNamedComponent(SBBTransitEngineQSimModule.COMPONENT_NAME))
      components.removeNamedComponent(SBBTransitEngineQSimModule.COMPONENT_NAME);
    new SBBTransitEngineQSimModule().configure(components);
    if(!components.hasComponent(DvrpModes.mode(DRT)))
      throw new IllegalStateException("DRT QSim component is inactive; refusing a teleported shuttle simulation");
    System.out.println("QSIM-BAUSTEINE GEPRUEFT: DRT "+DRT+" und SBB-Transit gemeinsam aktiv.");
  }

  /** B0 ran 60 iterations; the replanning schedule (StrategyWeightDecay) depends on the last iteration. */
  static int lastIteration(int value) {
    if(value<0||value>60) throw new IllegalArgumentException("Letzte Iteration muss zwischen 0 und 60 liegen (B0: 60).");
    return value;
  }

  static void prepare(String[] a) throws Exception {
    if(a.length<10) throw new IllegalArgumentException("prepare base fleet stops output railIds radius outputDirectory lastIteration maxFirstWait_min|off [--drt-threads N] [--config:module.param value ...]");
    var extras=new Extras(a,10,true);
    var cmd=command(a[1],extras.config);var configurator=new Configurator(cmd);
    var c=ConfigUtils.loadConfig(a[1],new SampledTransitDwellConfigGroup());configurator.updateConfig(c);
    var qsimOriginal=new HashMap<>(c.qsim().getParams());
    AdaptConfigForDrt.adapt(c,Map.of(DRT,a[2]),Map.of(DRT,"stopbased"),Map.of(DRT,ESTIMATOR),
      Map.of(DRT,"ZeroCostModel"),Map.of(DRT,"false"),"30:00:00",AVAIL);
    // Preserve B0's end time; DRT requires fixed start/end interpretations.
    for(var entry:qsimOriginal.entrySet()) if("endTime".equals(entry.getKey()))
      c.qsim().addParam(entry.getKey(),entry.getValue());
    configureDrtTimes(c);
    var drt=((MultiModeDrtConfigGroup)c.getModules().get(MultiModeDrtConfigGroup.GROUP_NAME)).getModalElements().stream().filter(d->DRT.equals(d.getMode())).findFirst().orElseThrow();
    drt.setTransitStopFile(a[3]);drt.setStopDuration(15);
    for(var p:new ArrayList<>(drt.getParameterSets(RebalancingParams.SET_NAME)))
      if(p instanceof RebalancingParams) drt.removeParameterSet(p);
    var limits=(DrtOptimizationConstraintsSetImpl)drt.addOrGetDrtOptimizationConstraintsParams().addOrGetDefaultDrtOptimizationConstraintsSet();
    limits.setMaxWaitTime(600);limits.setMaxTravelTimeAlpha(1);limits.setMaxTravelTimeBeta(300);
    var feeders=new MultiModeFeederDrtConfigGroup();
    var f=new FeederDrtConfigGroup();f.mode=FEEDER;f.ptModeName="pt";f.accessEgressModeName=DRT;f.skipAccessAndEgressAtFacilities="^outside.*";
    var ids=new TransitStopByIdAccessEgressStopSearchParameterSet();ids.ids=a[5];f.addParameterSet(ids);feeders.addParameterSet(f);c.addModule(feeders);
    var dmc=DiscreteModeChoiceConfigGroup.getOrCreate(c);
    Set<String> cached=new HashSet<>(dmc.getCachedModes());cached.add(FEEDER);dmc.setCachedModes(cached);
    Set<String> constraints=new HashSet<>(dmc.getTripConstraints());constraints.add("FeederConstraint");constraints.add(CONSTRAINT);dmc.setTripConstraints(constraints);
    EqasimConfigGroup.get(c).setEstimator(FEEDER,ESTIMATOR);
    stage(c,FEEDER+" interaction");stage(c,BUFFER);
    var custom=new ShuttleConfigGroup();custom.setStopsFile(a[3]);custom.setRailStopIds(a[5]);
    custom.setAccessRadius_m(Double.parseDouble(a[6]));custom.setTechnicalOnly(true);c.addModule(custom);
    addFirstWaitRule(c,a[9]);
    c.controller().setFirstIteration(0);c.controller().setLastIteration(lastIteration(Integer.parseInt(a[8])));
    c.controller().setOutputDirectory(a[7]);c.controller().setOverwriteFileSetting(OutputDirectoryHierarchy.OverwriteFileSetting.failIfDirectoryExists);
    // MATSim's default is the number of cores of the machine that writes the config; a run stops
    // at the start if that exceeds the cores of the job (cluster login node vs. Slurm job).
    if(extras.drtThreads!=null) drt.setNumberOfThreads(extras.drtThreads);
    cmd.applyConfiguration(c);lastIteration(c.controller().getLastIteration());
    for(var group:c.getModules().values()) freezeCheck(group);
    ConfigUtils.writeConfig(c,a[4]);System.out.println("KONFIGURATION ERSTELLT: "+a[4]);
  }

  static void run(String path,boolean checkOnly,List<String> overrides) throws Exception {
    var cmd=command(path,overrides);var configurator=new Configurator(cmd);
    Config c=ConfigUtils.loadConfig(path,new SampledTransitDwellConfigGroup());
    configurator.updateConfig(c);configurator.configure(c);cmd.applyConfiguration(c);
    for(var g:c.getModules().values()) freezeCheck(g);
    lastIteration(c.controller().getLastIteration());
    // Include native DRT/DynAgent checks before loading the full scenario.
    c.checkConsistency();
    Scenario scenario=ScenarioUtils.createScenario(c);configurator.configureScenario(scenario);ScenarioUtils.loadScenario(scenario);
    configurator.adjustScenario(scenario);configurator.adjustPTpcu(scenario);
    var scope=new Scope(new Settings(c),scenario);
    long cleared=0;
    for(var p:scenario.getPopulation().getPersons().values()) for(var plan:p.getPlans()) for(var e:plan.getPlanElements())
      if(e instanceof Leg leg&&"pt".equals(leg.getMode())) {leg.setRoute(null);cleared++;}
    System.out.println("SHUTTLE-SZENARIO EINGELESEN: "+scope.stops.size()+" Halte; PT-Routen zur Neuberechnung="+cleared);
    System.out.println("MODELLANNAHMEN: PT-Nutzenmodell; gemeinsame Tarifberechnung mit Zonen der Shuttle-Endhaltestellen; Zugangsradius="+scope.settings.radius+" m Luftlinie; 300-s-Umsteigepuffer; keine Anschlussgarantie.");
    System.out.println(firstWaitActive(c)?"WARTEZEITREGEL AKTIV: OeV-Verbindungen mit mehr als "+firstWaitLimit_s(c)/60+" min bis zum ersten Fahrzeug sind nicht waehlbar."
      :"WARTEZEITREGEL NICHT AKTIV.");
    if(checkOnly) {System.out.println("SZENARIOPRUEFUNG ERFOLGREICH; KEINE SIMULATION GESTARTET");return;}
    Controler controller=new Controler(scenario);configurator.configureController(controller);
    controller.addOverridingModule(new PTPassengerCountsModule());controller.addOverridingModule(new PTLinkVolumesModule());
    controller.addOverridingModule(new StrategyWeightDecayModule());controller.addOverridingModule(new TollsModule());
    controller.addOverridingModule(new DetailedLinkStatisticsModule());controller.addOverridingModule(new SBBTransitModule());
    controller.configureQSimComponents(components->configureShuttleComponents(configurator,components,c));
    controller.addOverridingQSimModule(new SampledTransitDwellQSimModule());
    ConfigUtils.writeConfig(c,"run_config.xml");controller.run();
    System.out.println("SHUTTLE-LAUF ERFOLGREICH (Iteration 0-"+c.controller().getLastIteration()+"): "+c.controller().getOutputDirectory());
  }
  /** B0 with the first-wait rule: original timetable, original plans, no shuttle. */
  static void prepareB0(String[] a) throws Exception {
    if(a.length<6) throw new IllegalArgumentException("prepare-b0 base output maxFirstWait_min outputDirectory lastIteration [--config:module.param value ...]");
    if("off".equals(a[3])) throw new IllegalArgumentException("B0 ohne Wartezeitregel ist der bestehende B0-Lauf");
    var extras=new Extras(a,6,false);
    var cmd=command(a[1],extras.config);var configurator=new B0Configurator(cmd);
    var c=ConfigUtils.loadConfig(a[1],new SampledTransitDwellConfigGroup());configurator.updateConfig(c);
    if(c.getModules().containsKey(MultiModeDrtConfigGroup.GROUP_NAME)) throw new IllegalStateException("B0 config already contains DRT");
    addFirstWaitRule(c,a[3]);
    c.controller().setFirstIteration(0);c.controller().setLastIteration(lastIteration(Integer.parseInt(a[5])));
    c.controller().setOutputDirectory(a[4]);c.controller().setOverwriteFileSetting(OutputDirectoryHierarchy.OverwriteFileSetting.failIfDirectoryExists);
    cmd.applyConfiguration(c);lastIteration(c.controller().getLastIteration());
    if(c.getModules().containsKey(MultiModeDrtConfigGroup.GROUP_NAME)) throw new IllegalStateException("B0 config contains DRT");
    for(var group:c.getModules().values()) freezeCheck(group);
    ConfigUtils.writeConfig(c,a[2]);System.out.println("B0-KONFIGURATION MIT WARTEZEITREGEL ERSTELLT: "+a[2]);
  }

  /** Same sequence as RunSimulation.main of the course code, with B0Configurator. */
  static void runB0(String path,boolean checkOnly,List<String> overrides) throws Exception {
    var cmd=command(path,overrides);var configurator=new B0Configurator(cmd);
    Config c=ConfigUtils.loadConfig(path,new SampledTransitDwellConfigGroup());
    configurator.updateConfig(c);configurator.configure(c);cmd.applyConfiguration(c);
    for(var g:c.getModules().values()) freezeCheck(g);
    lastIteration(c.controller().getLastIteration());
    if(c.getModules().containsKey(MultiModeDrtConfigGroup.GROUP_NAME)) throw new IllegalStateException("B0 config contains DRT");
    if(!firstWaitActive(c)) throw new IllegalStateException("B0 config without first-wait rule; use the existing B0 run instead");
    Scenario scenario=ScenarioUtils.createScenario(c);configurator.configureScenario(scenario);ScenarioUtils.loadScenario(scenario);
    configurator.adjustScenario(scenario);configurator.adjustPTpcu(scenario);
    System.out.println("B0-SZENARIO EINGELESEN. WARTEZEITREGEL AKTIV: OeV-Verbindungen mit mehr als "+firstWaitLimit_s(c)/60
      +" min bis zum ersten Fahrzeug sind nicht waehlbar. Fahrplan und Eingabeplaene wie B0.");
    if(checkOnly) {System.out.println("SZENARIOPRUEFUNG ERFOLGREICH; KEINE SIMULATION GESTARTET");return;}
    Controler controller=new Controler(scenario);configurator.configureController(controller);
    controller.addOverridingModule(new PTPassengerCountsModule());controller.addOverridingModule(new PTLinkVolumesModule());
    controller.addOverridingModule(new StrategyWeightDecayModule());controller.addOverridingModule(new TollsModule());
    controller.addOverridingModule(new DetailedLinkStatisticsModule());controller.addOverridingModule(new SBBTransitModule());
    controller.configureQSimComponents(components->new SBBTransitEngineQSimModule().configure(components));
    controller.addOverridingQSimModule(new SampledTransitDwellQSimModule());
    ConfigUtils.writeConfig(c,"run_config.xml");controller.run();
    System.out.println("B0-LAUF MIT WARTEZEITREGEL ERFOLGREICH (Iteration 0-"+c.controller().getLastIteration()+"): "+c.controller().getOutputDirectory());
  }

  public static void main(String[] a) throws Exception {
    if(a.length==0) throw new IllegalArgumentException("prepare/check/run-check/prepare-b0/check-b0/run-b0 erwartet");
    switch(a[0]) {
      case "prepare" -> prepare(a);
      case "check" -> run(a[1],true,new Extras(a,2,false).config);
      case "run-check" -> run(a[1],false,new Extras(a,2,false).config);
      case "prepare-b0" -> prepareB0(a);
      case "check-b0" -> runB0(a[1],true,new Extras(a,2,false).config);
      case "run-b0" -> runB0(a[1],false,new Extras(a,2,false).config);
      default -> throw new IllegalArgumentException("Unbekannter Befehl");
    }
  }
}
"""


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def assert_hash(path, expected, label):
    if not isinstance(expected, str) or digest(path) != expected:
        raise ValueError(label + " wurde seit der Vorbereitung veraendert: " + str(path))


def write_json(path, value):
    with path.open("x", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)


def validate_inputs(args):
    source = args.eingaben_dir.expanduser().resolve(strict=True)
    audit = read_json(source / "eingaben_pruefprotokoll.json")
    if audit.get("matsim_leser_erfolgreich") is not True or audit.get("sampleSize") != .1:
        raise ValueError("Bestaetigte MATSim-Eingaben in der 10%-Modellskala fehlen.")
    prep = Path(audit["fahrplan_vorbereitung"]).resolve(strict=True)
    qa = read_json(prep / "pruefprotokoll.json")
    if qa.get("entfernte_abfahrten") != 72 or qa.get("andere_abfahrten_unveraendert") is not True:
        raise ValueError("Bestaetigung ueber die 72 ausgewaehlten Abfahrten fehlt.")
    schedule = prep / "fahrplan_ohne_342_09_15.xml.gz"
    assert_hash(schedule, qa.get("neuer_fahrplan_sha256"), "Fahrplankopie")
    config = Path(audit["b0_config"]).resolve(strict=True)
    if config != Path(qa["quellen"]["b0_config"]["pfad"]).resolve(strict=True):
        raise ValueError("Die Vorbereitungen verweisen auf unterschiedliche B0-Konfigurationen.")
    assert_hash(config, qa["quellen"]["b0_config"].get("sha256"), "B0-Konfiguration")
    stops = (source / ("drt_halte_" + args.primeveres_link + ".xml")).resolve(strict=True)
    if stops not in [Path(p).resolve(strict=True) for p in audit["halte_varianten"]]:
        raise ValueError("Ausgewaehlte Haltevariante ist nicht im Pruefprotokoll.")
    variants = {v["name"]: v for v in audit["varianten"]}
    if set(variants) != set(NAMES):
        raise ValueError("Erwartet werden genau die Varianten " + ", ".join(NAMES)
                         + ". Gefunden: " + ", ".join(sorted(variants))
                         + ". Eingaben mit le_locle_fahrzeuge_und_halte.py neu erzeugen.")
    paths = [stops]
    for name in NAMES:
        v = variants[name]
        count, seats = (int(x) for x in name.removeprefix("S").removesuffix("plaetze").split("_"))
        if v["fahrzeuge_modell"] != count or v["plaetze_je_fahrzeug_modell"] != seats:
            raise ValueError("Variantenname und Fahrzeugparameter widersprechen sich.")
        fleet = Path(v["fahrzeugdatei"]).resolve(strict=True)
        paths.append(fleet)
        root = ET.parse(fleet).getroot()
        vehicles = root.findall("vehicle")
        if len(vehicles) != count or any(int(x.get("capacity")) != seats for x in vehicles):
            raise ValueError("Unerwartete Fahrzeuganzahl oder Kapazitaet in " + str(fleet))
        for vehicle in vehicles:
            if (float(vehicle.get("t_0")), float(vehicle.get("t_1"))) != (32400, 54900):
                raise ValueError("Unerwartete Fahrzeug-Dienstzeit.")
    for path in paths:
        if path.parent != source:
            raise ValueError("Fahrzeug- oder Haltedatei liegt ausserhalb der geprueften Vorbereitung.")
        assert_hash(path, audit["datei_sha256"].get(path.name), "Fahrzeug-/Haltedatei")
    rail = audit["bahnanschluss_ids"]
    if len(rail) != 4 or len(set(rail)) != 4 or any("," in x for x in rail):
        raise ValueError("Die vier Bahn-Haltepunkte am Hauptbahnhof fehlen.")
    if not math.isfinite(args.access_radius_m) or args.access_radius_m <= 0:
        raise ValueError("Zugangsradius muss positiv und endlich sein.")
    if not 0 <= args.iterations <= MAX_LAST_ITERATION:
        raise ValueError("--iterations muss zwischen 0 und " + str(MAX_LAST_ITERATION) + " liegen (B0: 60).")
    if args.max_first_wait_min is not None and not (math.isfinite(args.max_first_wait_min)
                                                    and args.max_first_wait_min > 0):
        raise ValueError("--max-first-wait-min muss positiv und endlich sein.")
    if args.run_check == B0_RULE and args.max_first_wait_min is None:
        raise ValueError(B0_RULE + " gibt es nur zusammen mit --max-first-wait-min.")
    jar = args.jar.expanduser().resolve(strict=True)
    with zipfile.ZipFile(jar) as z:
        required = ["org/eqasim/switzerland/ch_cmdp/RunSimulation.class",
                    "org/eqasim/core/simulation/modes/drt/utils/AdaptConfigForDrt.class",
                    "org/eqasim/core/simulation/modes/feeder_drt/router/FeederDrtRoutingModule.class"]
        if any(name not in z.namelist() for name in required):
            raise ValueError("Die gewaehlte JAR enthaelt nicht die benoetigte Kurs-/DRT-Version.")
    return source, audit, qa, config, schedule, stops, variants, rail, jar


def copy_config(config, schedule, destination):
    """Resolve existing local file references against their ORIGINAL context.

    schedule=None keeps the timetable of the B0 configuration.
    """
    root = ET.parse(config).getroot()
    # B0 already has absolute input paths. Also support existing relative file
    # references. Preserve both comma and semicolon list delimiters: the
    # network-calibration module uses semicolons for its per-region files.
    for param in root.iter("param"):
        value = param.get("value", "")
        if not value or value.lower() in ("null", "true", "false"):
            continue
        parts = re.split(r"([;,])", value)
        changed = False
        for index in range(0, len(parts), 2):
            part = parts[index]
            text = part.strip()
            if not text or "://" in text:
                continue
            p = Path(text).expanduser()
            if p.is_absolute():
                # Already independent of the config's context; do not stat or
                # normalize absolute references, including inactive inputs.
                continue
            candidate = config.parent / p
            try:
                is_file = candidate.is_file()
            except OSError as error:
                if error.errno == errno.ENAMETOOLONG:
                    # Config params can also be long scalar strings, not paths.
                    continue
                raise
            if is_file:
                leading = part[:len(part)-len(part.lstrip())]
                trailing = part[len(part.rstrip()):]
                parts[index] = leading + str(candidate.resolve(strict=True)) + trailing
                changed = True
        if changed:
            param.set("value", "".join(parts))
    param = root.find("./module[@name='transit']/param[@name='transitScheduleFile']")
    if param is None:
        raise ValueError("B0-Konfiguration enthaelt keinen transitScheduleFile-Eintrag.")
    if schedule is not None:
        param.set("value", str(schedule))
    ET.indent(root, space="  ")
    with destination.open("x", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<!DOCTYPE config SYSTEM "http://www.matsim.org/files/dtd/config_v2.dtd">\n')
        f.write(ET.tostring(root, encoding="unicode"))


def run(command, cwd, log):
    """Local log plus live progress; no uploads, no shell interpolation."""
    print("Protokoll:", log, flush=True)
    with log.open("x", encoding="utf-8") as out:
        process = subprocess.Popen([str(v) for v in command], cwd=cwd,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                   text=True, encoding="utf-8", errors="replace", bufsize=1)
        try:
            for line in process.stdout:
                print(line, end="", flush=True)
                out.write(line)
            code = process.wait()
        except BaseException:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            raise
        if code:
            raise RuntimeError("Lokaler Java-Schritt fehlgeschlagen (Exit " + str(code)
                               + "). Protokoll: " + str(log))


def prepare(args):
    source, audit, qa, config, schedule, stops, variants, rail, jar = validate_inputs(args)
    if args.java_home:
        jdk = args.java_home.expanduser().resolve(strict=True)
    elif Path("/usr/libexec/java_home").is_file():
        jdk = Path(subprocess.check_output(["/usr/libexec/java_home", "-v", "25"], text=True).strip())
    elif os.environ.get("JAVA_HOME"):
        jdk = Path(os.environ["JAVA_HOME"]).resolve(strict=True)
    else:
        raise ValueError("Kein JDK gefunden: --java-home angeben oder JAVA_HOME setzen.")
    for name in ("java", "javac"):
        if not (jdk / "bin" / name).is_file():
            raise ValueError("JDK mit java und javac fehlt: " + str(jdk))
    output = source.parent / ("S_integration_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    output.mkdir(exist_ok=False)
    print("Neue Arbeitskopie:", output, flush=True)
    java = output / "LeLocleShuttle.java"
    java.write_text(JAVA_SOURCE, encoding="utf-8")
    classes = output / "classes"
    classes.mkdir()
    print("Kompiliere die Erweiterung gegen deine bereits gebaute Kurs-JAR.", flush=True)
    run([jdk / "bin/javac", "-encoding", "UTF-8", "-cp", jar, "-d", classes, java],
        output, output / "01_kompilierung.log")
    launch = [str(jdk / "bin/java"), "-Xmx" + args.heap, "-cp", str(classes) + os.pathsep + str(jar), MAIN_CLASS]
    rule = "off" if args.max_first_wait_min is None else str(args.max_first_wait_min)
    configs = {}
    for name in NAMES:
        case = output / name
        case.mkdir()
        base = case / "base_input.xml"
        copy_config(config, schedule, base)
        target = case / "config_check.xml"
        fleet = Path(variants[name]["fahrzeugdatei"]).resolve(strict=True)
        run([*launch, "prepare", base, fleet, stops, target, ",".join(sorted(rail)),
             str(args.access_radius_m), case / "output_check", str(args.iterations), rule],
            case, case / "02_konfiguration.log")
        if not target.is_file():
            raise RuntimeError("Java hat keine Konfiguration geschrieben: " + str(target))
        configs[name] = target
        shell = output / ("start_check_" + name + ".sh")
        shell.write_text("#!/bin/sh\nset -eu\ncd " + shlex.quote(str(case)) + "\nexec "
                         + shlex.join([*launch, "run-check", str(target)]) + "\n", encoding="utf-8")
        shell.chmod(0o700)
    if rule != "off":
        # B0 under the same rule: original timetable and plans, no shuttle.
        case = output / B0_RULE
        case.mkdir()
        base = case / "base_input.xml"
        copy_config(config, None, base)
        target = case / "config_check.xml"
        run([*launch, "prepare-b0", base, target, rule, case / "output", str(args.iterations)],
            case, case / "02_konfiguration.log")
        if not target.is_file():
            raise RuntimeError("Java hat keine Konfiguration geschrieben: " + str(target))
        configs[B0_RULE] = target
        shell = output / ("start_check_" + B0_RULE + ".sh")
        shell.write_text("#!/bin/sh\nset -eu\ncd " + shlex.quote(str(case)) + "\nexec "
                         + shlex.join([*launch, "run-b0", str(target)]) + "\n", encoding="utf-8")
        shell.chmod(0o700)
    full = args.iterations == MAX_LAST_ITERATION
    record = {"typ": ("Policy-Lauf auf der 10%-Stichprobe, Iteration 0-60 wie B0" if full
                      else "Technische Erstintegration; noch keine Studienergebnisse"),
              "eingaben": str(source), "b0_config": str(config),
              "b0_config_sha256": digest(config), "fahrplan": str(schedule),
              "fahrplan_sha256": digest(schedule), "jar": str(jar), "jar_sha256": digest(jar),
              "java_source_sha256": digest(java), "konfigurationen": {k: str(v) for k, v in configs.items()},
              "primeveres_link": args.primeveres_link, "zugangsradius_luftlinie_m": args.access_radius_m,
              "bahnpuffer_s": 300, "sampleSize": .1, "letzte_iteration": args.iterations,
              "wartezeitregel_max_min_bis_erstes_fahrzeug": args.max_first_wait_min,
              "vergleichsbasis": (B0_RULE + " (B0 mit derselben Wartezeitregel)" if rule != "off"
                                  else "bestehender B0-Lauf"),
              "qsim_start_s": 0, "qsim_start_interpretation": "onlyUseStarttime",
              "qsim_end_interpretation": "onlyUseEndtime",
              "qsim_end": "B0 endTime, or 30:00 if undefined; must cover service until 15:15",
              "qsim_components": "Eqasim DRT activation and SBB transit in one final configuration callback",
              "analysis_main_modes": {"local_shuttle": "le_locle_shuttle", "shuttle_plus_pt": "le_locle_shuttle_pt"},
              "feeder_analysis": "SBB boarding/alighting adapter; native strict trip checks retained; no synthetic simulation events",
              "szenario_eingelesen": False, "simulationsvariante": None,
              "erfolgreich_beendet": False}
    (output / "HINWEISE.txt").write_text(
        ("Policy-Lauf auf der 10%-Stichprobe, Iteration 0-60 wie B0. Vergleich mit B0 nur fuer Iteration 60.\n"
         "Die Flottengroesse laesst sich aus der 10%-Stichprobe nicht auf die Realitaet umrechnen.\n" if full else
         "Technischer Test, Iteration 0-" + str(args.iterations) + ". Keine Aussage ueber Konvergenz oder Dimensionierung.\n") +
        "Ein gemeinsamer Pool fuer Ortsfahrten und Zubringer zum Hauptbahnhof Le Locle.\n"
        "DRT erfordert den technischen Simulationsstart um 00:00 (onlyUseStarttime).\n"
        "Das definierte B0-Ende bleibt erhalten; bei undefiniertem Ende gilt 30:00.\n"
        "Das Ende wird fest eingehalten (onlyUseEndtime), damit abgelehnte DRT-Anfragen den Lauf nicht aufhalten.\n"
        "DRT-Fahrzeugsimulation und SBB-Bahnsimulation werden gemeinsam aktiviert; inaktive DRT-Bausteine brechen den Start ab.\n"
        "Auswertung: lokale Shuttle-Fahrten = le_locle_shuttle; Shuttle mit OeV = le_locle_shuttle_pt.\n"
        "Die Zubringer-Auswertung nutzt beobachtete SBB-Ein-/Ausstiege und Fahrzeug-/Haltestellenereignisse.\n"
        "Der Adapter veraendert keine Fahrten und schreibt keine kuenstlichen Ereignisse in die Simulation.\n"
        "9-15 Uhr Anfragen; Fahrzeugdienst bis 15:15 Uhr; Haltezeit 15 s.\n"
        "Maximale Wartezeit 600 s; maximale Fahrzeit direkte Strassenfahrzeit plus 300 s.\n"
        "Bahnverbindung mit zusaetzlichem 300-s-Puffer in der Planung; keine Anschlussgarantie.\n"
        "Die DRT-Abschaetzung verwendet Warte-/Fahrzeitobergrenzen, keine gemessenen Wartezeiten.\n"
        "Die Bahnroute wird vorwaerts ab der angefragten Abfahrtszeit gesucht. Eine vorgegebene\n"
        "Wunschzugabfahrt mit rueckwaerts bestimmter Shuttle-Abholung ist noch nicht implementiert.\n"
        "Zugang zu den 33 Halten innerhalb " + str(args.access_radius_m) + " m Luftlinie: vorlaeufige Annahme.\n"
        "Luftlinie und Bahnhofspuffer ersetzen keine geprueften Fusswege.\n"
        "Schweizer PT-Nutzenmodell fuer die gesamte Fahrt, einmalige gemeinsame Tarifberechnung.\n"
        "Keine Shuttle-Zusatzgebuehr; Abonnemente bleiben im Schweizer Tarifmodell enthalten.\n"
        "Shuttle-Tarifzonen werden ueber die Endhaltestellen angenaehert. Zwischenzonen offen.\n"
        "Private Tarif-Hilfsrouten gelangen nicht in den simulierten Fahrplan.\n"
        "8 Plaetze und 1/2 Fahrzeuge sind Modellparameter bei sampleSize=0.1.\n"
        "Reale Flottendimensionierung und Nachfrageskalierung bleiben offen.\n"
        "B0-Eingabeplaene bleiben Ausgangspunkt. PT-Routen werden ausschliesslich im Speicher\n"
        "geloescht, damit entfernte Busabfahrten vor dem Start neu geroutet werden.\n"
        "Originaldaten, B0 und Kurs-Repository werden nicht veraendert.\n"
        + ("Wartezeitregel AKTIV: OeV-Verbindungen (auch Shuttle + OeV mit OeV zuerst), deren erstes Fahrzeug\n"
           "mehr als " + rule + " min nach Ankunft an der Haltestelle abfaehrt, sind nicht waehlbar.\n"
           "Grund: Das OeV-Nutzenmodell bewertet die Wartezeit vor dem ersten Fahrzeug nicht, die\n"
           "Abgangszeiten sind fest. Wege mit Grenz- oder Aussenaktivitaet sind ausgenommen.\n"
           "Die Regel wirkt nur, wenn eine Person neu waehlt; bestehende Plaene bleiben bis dahin.\n"
           "Vergleich nur mit " + B0_RULE + " (gleiche Regel), nicht mit dem frueheren B0.\n"
           if rule != "off" else "Wartezeitregel nicht aktiv; Vergleichsbasis ist der bestehende B0-Lauf.\n") +
        "Alle Datenverarbeitung und Simulation erfolgen lokal; dieses Skript uebertraegt keine Daten.\n",
        encoding="utf-8")
    manifest = output / "integration_pruefprotokoll.json"
    write_json(manifest, record)
    print("Pruefe das Einlesen des ganzen Szenarios, noch ohne Simulation.", flush=True)
    name = args.run_check or NAMES[0]
    is_b0 = name == B0_RULE
    run([*launch, "check-b0" if is_b0 else "check", configs[name]], configs[name].parent,
        output / "03_szenario_einlesen.log")
    record["szenario_eingelesen"] = True
    manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    if args.run_check:
        print("Starte Simulation:", name, "| Iteration 0 bis " + str(args.iterations) + ".", flush=True)
        record["simulationsvariante"] = name
        manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        run([*launch, "run-b0" if is_b0 else "run-check", configs[name]], configs[name].parent,
            output / ("04_lauf_" + name + ".log"))
        record["erfolgreich_beendet"] = True
        manifest.write_text(json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
        print("LAUF ERFOLGREICH:", configs[name].parent / ("output" if is_b0 else "output_check"))
        others = [n for n in configs if n != name]
        if others:
            print("Weitere Varianten separat starten:",
                  ", ".join(str(output / ("start_check_" + n + ".sh")) for n in others))
    else:
        print("DRT-INTEGRATION VORBEREITET; KEINE SIMULATION GESTARTET:", output)
    return output


def main():
    home = Path.home()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eingaben-dir", type=Path, default=home / "Desktop/ETH/Agentbased/le_locle_shuttle/S_eingaben_20261208_011908_412544")
    parser.add_argument("--jar", type=Path, default=home / "Desktop/ETH/Agentbased/abmt2026-projectcode/switzerland/target/switzerland-2.0.0.jar")
    parser.add_argument("--java-home", type=Path, help="Optional: eigenes JDK-Verzeichnis; Standard Temurin/JDK 25.")
    parser.add_argument("--primeveres-link", choices=("2561823", "74744"), default="2561823")
    parser.add_argument("--access-radius-m", type=float, default=500, help="Vorlaeufiger Luftlinienradius zum Halt, Standard 500 m.")
    parser.add_argument("--heap", choices=("2g", "3g", "4g", "6g", "8g"), default="4g")
    parser.add_argument("--iterations", type=int, default=MAX_LAST_ITERATION,
                        help="Letzte Iteration (Standard 60 wie B0; 2 fuer einen kurzen technischen Test).")
    parser.add_argument("--max-first-wait-min", type=float,
                        help="Wartezeitregel einschalten: OeV-Verbindungen mit mehr als so vielen Minuten bis zum "
                             "ersten Fahrzeug sind nicht waehlbar. Bereitet zusaetzlich " + B0_RULE + " vor.")
    parser.add_argument("--run-check", choices=(*NAMES, B0_RULE),
                        help="Eine Variante simulieren, Iteration 0 bis --iterations.")
    try:
        prepare(parser.parse_args())
    except KeyboardInterrupt:
        print("\nLokaler Ersttest abgebrochen. Vorhandene Protokolle bleiben erhalten.", file=sys.stderr)
        return 130
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, ET.ParseError,
            zipfile.BadZipFile, subprocess.SubprocessError) as error:
        print("DRT-Integration angehalten:", error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
