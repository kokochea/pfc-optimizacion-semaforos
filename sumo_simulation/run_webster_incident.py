"""Run the fixed Webster plan with the same stopped-vehicle incident as Mamdani."""

import argparse
import collections
import json
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config  # noqa: E402
from core_logic.intersection import APPROACHES, MANEUVERS, STAGES, TL_ID  # noqa: E402
from run_mamdani import DEFAULT_INCIDENT_VEHICLE  # noqa: E402
from run_mamdani import INCIDENT_EDGE, INCIDENT_LANE, INCIDENT_ROUTES, INCIDENT_POSITION  # noqa: E402
from run_mamdani import StoppedVehicleIncident, _maneuver_of, _sumo_binary  # noqa: E402
from tools.build_plan import link_groups, signal_state  # noqa: E402

OUTPUT_DIR = os.path.join(config.OUTPUT_DIR, "webster_incidents")
WEBSTER_GREENS = {"S1": 76, "S2": 17, "S3": 26, "S4": 12}
WEBSTER_PLAN = os.path.join(config.PLANS_DIR, "webster_150.add.xml")


def sumo_command(seed, gui, tripinfo, end, delay):
    """Build the same SUMO command used by the Webster scenario B."""

    binary = _sumo_binary(gui)
    command = [
        binary,
        "-n", config.NET_FILE,
        "-r", config.ROUTES_FILE,
        "-a", WEBSTER_PLAN,
        "--seed", str(seed),
        "--step-length", str(config.STEP_LENGTH),
        "--begin", "0",
        "--end", str(end),
        "--tripinfo-output", tripinfo,
        "--tripinfo-output.write-unfinished", "true",
        "--device.emissions.probability", "1",
        "--no-step-log", "true",
        "--no-warnings", "true",
        "--duration-log.disable", "true",
    ]
    if gui:
        command += ["-g", config.GUI_SETTINGS, "--start", "true", "--delay", str(delay)]
    return command


def summarize(tripinfo, loaded_at, queue_by_access, incident, t_end):
    """Summarize the same measurement window, excluding the incident vehicle."""

    trips = {}
    if os.path.exists(tripinfo):
        for item in ET.parse(tripinfo).getroot().iter("tripinfo"):
            trips[item.get("id")] = item

    measured_all = {
        vehicle_id
        for vehicle_id, loaded_time in loaded_at.items()
        if config.MEASURE_START <= loaded_time < config.MEASURE_END
    }
    measured = measured_all - {incident.vehicle_id}
    finished = 0
    delays = []
    waits = []
    stops = []
    throughput = collections.Counter()
    for vehicle_id, item in trips.items():
        if vehicle_id == incident.vehicle_id or vehicle_id not in measured:
            continue
        arrival = float(item.get("arrival", -1))
        if arrival < 0:
            continue
        finished += 1
        maneuver = _maneuver_of(vehicle_id)
        if config.MEASURE_START <= arrival < config.MEASURE_END and maneuver:
            throughput[maneuver] += 1
        delays.append(float(item.get("timeLoss", 0)) + float(item.get("departDelay", 0)))
        waits.append(float(item.get("waitingTime", 0)))
        stops.append(int(item.get("waitingCount", 0)))

    mean = lambda values: sum(values) / len(values) if values else 0.0
    by_access = {}
    for approach in APPROACHES:
        values = queue_by_access[approach]
        by_access[approach] = {
            "queue_mean_veh": round(mean(values), 2),
            "queue_max_veh": max(values) if values else 0,
        }

    return {
        "scenario": "webster_stopped_vehicle",
        "seed": None,
        "demand_vehicles": len(measured),
        "demand_vehicles_including_incident": len(measured_all),
        "served_vehicles": finished,
        "not_served_vehicles": len(measured) - finished,
        "throughput_by_maneuver": {str(key): value for key, value in sorted(throughput.items())},
        "mean_delay_s_per_vehicle": round(mean(delays), 2),
        "mean_waiting_s_per_vehicle": round(mean(waits), 2),
        "mean_stops_per_vehicle": round(mean(stops), 3),
        "queue_by_access": by_access,
        "incident": {
            "vehicle_id": incident.vehicle_id,
            "route": incident.route_id,
            "edge": INCIDENT_EDGE,
            "lane": INCIDENT_LANE,
            "start_s": incident.start,
            "end_s": incident.end,
            "stopped": incident.stopped,
        },
        "controller": {
            "type": "fixed_webster",
            "cycle_s": 150,
            "greens_s": WEBSTER_GREENS,
        },
        "simulation_end_s": t_end,
    }


def run(seed=1, gui=False, delay=50, end=None, incident_start=1800, incident_end=3000):
    """Run Webster B with the incident used by the independent Mamdani runner."""

    if not os.path.exists(WEBSTER_PLAN):
        raise FileNotFoundError(f"Missing Webster plan: {WEBSTER_PLAN}")
    end = end or config.MAX_END
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    tripinfo = os.path.join(OUTPUT_DIR, f"webster_s{seed}_tripinfo.xml")
    if gui:
        import traci as tc
    else:
        import libsumo as tc

    incident = StoppedVehicleIncident(
        incident_start,
        incident_end,
        target_vehicle_id=DEFAULT_INCIDENT_VEHICLE,
    )
    loaded_at = {}
    queue_by_access = collections.defaultdict(list)
    n_links, groups = link_groups()
    stage_of_state = {signal_state(n_links, groups, stage.green): stage.sid for stage in STAGES}
    tc.start(sumo_command(seed, gui, tripinfo, end, delay))
    lanes = {
        approach: [f"{edge}_{lane}" for edge in data["edges"]
                   for lane in range(tc.edge.getLaneNumber(edge))]
        for approach, data in APPROACHES.items()
    }
    t = 0.0
    try:
        while t < end:
            tc.simulationStep()
            t = tc.simulation.getTime()
            for vehicle_id in tc.simulation.getLoadedIDList():
                loaded_at[vehicle_id] = t
            incident.step(tc, t)
            if config.MEASURE_START <= t < config.MEASURE_END:
                for approach, lane_ids in lanes.items():
                    queue_by_access[approach].append(sum(
                        tc.lane.getLastStepHaltingNumber(lane_id) for lane_id in lane_ids
                    ))
            if t >= config.MEASURE_END and tc.simulation.getMinExpectedNumber() == 0:
                break
    finally:
        try:
            tc.close()
        except Exception:
            pass

    result = summarize(tripinfo, loaded_at, queue_by_access, incident, t)
    result["seed"] = seed
    result["incident_selection"] = {
        "candidate_routes": sorted(INCIDENT_ROUTES),
        "edge": INCIDENT_EDGE,
        "lane": INCIDENT_LANE,
        "position_m": INCIDENT_POSITION,
    }
    metrics_path = os.path.join(OUTPUT_DIR, f"webster_s{seed}_metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=False)
    result["metrics_file"] = metrics_path
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--gui", action="store_true", help="open sumo-gui")
    parser.add_argument("--delay", type=int, default=50)
    parser.add_argument("--until", type=int, default=None)
    parser.add_argument("--incident-start", type=int, default=1800)
    parser.add_argument("--incident-end", type=int, default=3000)
    args = parser.parse_args()
    result = run(
        seed=args.seed,
        gui=args.gui,
        delay=args.delay,
        end=args.until,
        incident_start=args.incident_start,
        incident_end=args.incident_end,
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
