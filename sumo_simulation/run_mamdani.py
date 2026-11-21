"""Run a standalone cycle-by-cycle Mamdani incident simulation in SUMO.

This runner intentionally does not register a scenario in ``scenarios.py`` and
does not modify ``run.py``. It reuses the same network, demand file, seed and
measurement window as the existing Webster experiments, while owning its own
TraCI controller and output files.
"""

from __future__ import annotations

import argparse
import collections
import json
import os
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from statistics import mean

SUMO_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_DIR = os.path.dirname(SUMO_DIR)
if SUMO_DIR not in sys.path:
    sys.path.insert(0, SUMO_DIR)
if REPO_DIR not in sys.path:
    sys.path.insert(0, REPO_DIR)

for path in ("/usr/lib/python3/dist-packages", "/usr/share/sumo/tools"):
    if os.path.isdir(path) and path not in sys.path:
        sys.path.append(path)

import config  # noqa: E402
from core_logic.intersection import (  # noqa: E402
    APPROACHES,
    GROUPS,
    MANEUVERS,
    STAGES,
    TL_ID,
    TOTAL_INTERGREEN,
)
from tools.build_plan import link_groups, signal_state  # noqa: E402


BASE_WEBSTER_GREENS = {"S1": 76, "S2": 17, "S3": 26, "S4": 12}
MIN_GREENS = {"S1": 20, "S2": 9, "S3": 10, "S4": 9}
FIXED_CYCLE = 150
TARGET_GREEN = FIXED_CYCLE - TOTAL_INTERGREEN
OUTPUT_DIR = os.path.join(config.OUTPUT_DIR, "mamdani_incidents")

INCIDENT_ROUTE = "m05_E_a_O"
INCIDENT_EDGE = "EW_start"
INCIDENT_LANE = 0
INCIDENT_POSITION = 204.0  # approximately 40 m before the stop line
INCIDENT_ROUTES = {MANEUVERS[index].route_id for index in (4, 5, 6)}
DEFAULT_INCIDENT_VEHICLE = "f06_E_a_N_00.10"


def trapezoid(value: float, points: tuple[float, float, float, float]) -> float:
    """Evaluate a trapezoidal membership function, including shoulder cases."""

    a, b, c, d = points
    if a == b and value <= b:
        return 1.0
    if c == d and value >= c:
        return 1.0
    if value <= a or value >= d:
        return 0.0
    if value <= b:
        return (value - a) / (b - a) if b > a else 1.0
    if value <= c:
        return 1.0
    return (d - value) / (d - c) if d > c else 1.0


def triangle(value: float, left: float, center: float, right: float) -> float:
    """Evaluate a triangular output membership function."""

    if value == center:
        return 1.0
    if value < center and value > left:
        return (value - left) / (center - left)
    if value > center and value < right:
        return (right - value) / (right - center)
    return 0.0


QUEUE_SETS = {
    "NULA": (0.0, 0.0, 1.0, 3.0),
    "MODERADA": (1.0, 4.0, 7.0, 10.0),
    "SEVERA": (7.0, 12.0, float("inf"), float("inf")),
}
OCCUPANCY_SETS = {
    "BAJA": (0.0, 0.0, 0.35, 0.55),
    "MEDIA": (0.40, 0.60, 0.75, 0.85),
    "ALTA": (0.75, 0.90, 1.0, 1.0),
}
OUTPUT_CENTERS = {
    "RECORTAR_MUCHO": -10.0,
    "RECORTAR": -5.0,
    "MANTENER": 0.0,
    "EXTENDER": 8.0,
    "EXTENDER_MUCHO": 16.0,
}
RULES = {
    "NULA": {"BAJA": "RECORTAR_MUCHO", "MEDIA": "RECORTAR", "ALTA": "MANTENER"},
    "MODERADA": {"BAJA": "MANTENER", "MEDIA": "EXTENDER", "ALTA": "EXTENDER"},
    "SEVERA": {"BAJA": "EXTENDER", "MEDIA": "EXTENDER_MUCHO", "ALTA": "EXTENDER_MUCHO"},
}


def mamdani_delta(queue: float, occupancy: float) -> float:
    """Return a centroid-defuzzified green adjustment in seconds."""

    queue_memberships = {name: trapezoid(queue, points) for name, points in QUEUE_SETS.items()}
    occupancy_memberships = {
        name: trapezoid(occupancy, points) for name, points in OCCUPANCY_SETS.items()
    }
    universe = [value / 4.0 for value in range(-40, 81)]
    aggregate = []
    for output in universe:
        strength = 0.0
        for queue_name, queue_membership in queue_memberships.items():
            for occupancy_name, occupancy_membership in occupancy_memberships.items():
                consequent = OUTPUT_CENTERS[RULES[queue_name][occupancy_name]]
                width = 5.0 if consequent <= 0 else 8.0
                membership = triangle(output, consequent - width, consequent, consequent + width)
                strength = max(
                    strength,
                    min(queue_membership, occupancy_membership, membership),
                )
        aggregate.append(strength)
    denominator = sum(aggregate)
    return sum(value * weight for value, weight in zip(universe, aggregate)) / denominator if denominator else 0.0


@dataclass
class StageMeasurement:
    """Measurements accumulated while one stage is green."""

    max_queue: float = 0.0
    occupancy_sum: float = 0.0
    samples: int = 0

    @property
    def occupancy(self) -> float:
        return self.occupancy_sum / self.samples if self.samples else 0.0


def _mean(values):
    return sum(values) / len(values) if values else 0.0


def _maneuver_of(vehicle_id: str):
    return int(vehicle_id[1:3]) if vehicle_id.startswith("f") else None


class MamdaniController:
    """Fixed-cycle Mamdani controller layered over the Webster split."""

    def __init__(self, traci, adapt_start: int = config.MEASURE_START):
        self.traci = traci
        self.adapt_start = adapt_start
        self.n_links, self.groups = link_groups()
        self.greens = dict(BASE_WEBSTER_GREENS)
        self.parts = []
        self.part_index = 0
        self.part_start = 0.0
        self.cycle_index = 0
        self.stage_measurements: dict[str, StageMeasurement] = {}
        self.cycle_history: list[dict] = []
        self.green_history: list[dict] = []
        self.lanes = {
            approach: [
                f"{edge}_{lane}"
                for edge in data["edges"]
                for lane in range(self.traci.edge.getLaneNumber(edge))
            ]
            for approach, data in APPROACHES.items()
        }
        self.stage_approaches = {
            stage.sid: sorted(
                {
                    MANEUVERS[maneuver].approach
                    for group in stage.green
                    for maneuver in GROUPS[group].maneuvers
                }
            )
            for stage in STAGES
        }
        self.stage_route_ids = {
            stage.sid: {
                MANEUVERS[maneuver].route_id
                for group in stage.green
                for maneuver in GROUPS[group].maneuvers
            }
            for stage in STAGES
        }

    def _build_parts(self):
        parts = []
        for index, stage in enumerate(STAGES):
            parts.append(
                (
                    index,
                    "green",
                    float(self.greens[stage.sid]),
                    signal_state(self.n_links, self.groups, stage.green),
                )
            )
            for interval in stage.intervals:
                parts.append(
                    (
                        index,
                        "interval",
                        float(interval.duration),
                        signal_state(
                            self.n_links,
                            self.groups,
                            interval.green,
                            interval.yellow,
                        ),
                    )
                )
        return parts

    def _apply_state(self):
        self.traci.trafficlight.setRedYellowGreenState(TL_ID, self.parts[self.part_index][3])

    def start(self):
        self.parts = self._build_parts()
        self.part_start = 0.0
        self.stage_measurements = {}
        self.green_history.append({"cycle": 0, "start": 0.0, "greens": dict(self.greens)})
        self._apply_state()

    def _sample_stage(self, stage):
        measurement = self.stage_measurements.setdefault(stage.sid, StageMeasurement())
        halting = 0
        vehicles = 0
        lanes = 0
        for approach in self.stage_approaches[stage.sid]:
            for lane in self.lanes[approach]:
                lanes += 1
                for vehicle_id in self.traci.lane.getLastStepVehicleIDs(lane):
                    if self.traci.vehicle.getRouteID(vehicle_id) not in self.stage_route_ids[stage.sid]:
                        continue
                    vehicles += 1
                    if self.traci.vehicle.getSpeed(vehicle_id) < 0.1:
                        halting += 1
        measurement.max_queue = max(measurement.max_queue, halting)
        # SUMO's lane occupancy scale has differed between bindings. Counting
        # stage-specific vehicles gives a stable relative-arrival proxy in [0, 1].
        measurement.occupancy_sum += min(1.0, vehicles / max(1, lanes * 10))
        measurement.samples += 1

    def _finish_stage(self, stage):
        self.stage_measurements.setdefault(stage.sid, StageMeasurement())

    def _normalize(self, tentative, measurements):
        result = {sid: max(MIN_GREENS[sid], int(round(value))) for sid, value in tentative.items()}
        difference = sum(result.values()) - TARGET_GREEN
        if difference > 0:
            order = sorted(
                result,
                key=lambda sid: (
                    measurements[sid].max_queue,
                    measurements[sid].occupancy,
                ),
            )
            for sid in order:
                reducible = result[sid] - MIN_GREENS[sid]
                amount = min(reducible, difference)
                result[sid] -= amount
                difference -= amount
                if difference == 0:
                    break
        elif difference < 0:
            order = sorted(
                result,
                key=lambda sid: (
                    measurements[sid].max_queue,
                    measurements[sid].occupancy,
                ),
                reverse=True,
            )
            result[order[0]] += -difference
        return result

    def _adapt(self, now):
        measurements = {
            stage.sid: self.stage_measurements.get(stage.sid, StageMeasurement())
            for stage in STAGES
        }
        if now < self.adapt_start:
            return
        deltas = {
            sid: mamdani_delta(measurement.max_queue, measurement.occupancy)
            for sid, measurement in measurements.items()
        }
        tentative = {sid: self.greens[sid] + delta for sid, delta in deltas.items()}
        next_greens = self._normalize(tentative, measurements)
        self.cycle_history.append(
            {
                "cycle": self.cycle_index,
                "adapted_at": now,
                "measurements": {
                    sid: {
                        "queue_residual_veh": round(measurement.max_queue, 2),
                        "occupancy": round(measurement.occupancy, 4),
                    }
                    for sid, measurement in measurements.items()
                },
                "delta_green_s": {sid: round(value, 3) for sid, value in deltas.items()},
                "greens_next_cycle_s": next_greens,
            }
        )
        self.greens = next_greens

    def _begin_next_cycle(self, now):
        self._adapt(now)
        self.cycle_index += 1
        self.parts = self._build_parts()
        self.part_index = 0
        self.part_start = now
        self.stage_measurements = {}
        self.green_history.append(
            {"cycle": self.cycle_index, "start": now, "greens": dict(self.greens)}
        )
        self._apply_state()

    def step(self, now):
        stage_index, kind, duration, _ = self.parts[self.part_index]
        if kind == "green":
            self._sample_stage(STAGES[stage_index])
        elapsed = now - self.part_start
        while elapsed >= duration:
            if kind == "green":
                self._finish_stage(STAGES[stage_index])
            self.part_index = (self.part_index + 1) % len(self.parts)
            if self.part_index == 0:
                self._begin_next_cycle(now)
                return
            self.part_start += duration
            stage_index, kind, duration, _ = self.parts[self.part_index]
            self._apply_state()
            elapsed = now - self.part_start


@dataclass
class StoppedVehicleIncident:
    """Select one demand vehicle and stop it on the eastbound approach."""

    start: int
    end: int
    target_vehicle_id: str | None = None
    vehicle_id: str | None = None
    route_id: str | None = None
    stopped: bool = False
    released: bool = False

    def step(self, traci, now):
        if now >= self.start and self.vehicle_id is None:
            candidates = []
            for vehicle_id in traci.vehicle.getIDList():
                if traci.vehicle.getRouteID(vehicle_id) not in INCIDENT_ROUTES:
                    continue
                if traci.vehicle.getRoadID(vehicle_id) != INCIDENT_EDGE:
                    continue
                candidates.append(vehicle_id)
            if candidates:
                if self.target_vehicle_id in candidates:
                    self.vehicle_id = self.target_vehicle_id
                else:
                    self.vehicle_id = min(
                        candidates,
                        key=lambda vehicle_id: abs(
                            traci.vehicle.getLanePosition(vehicle_id) - INCIDENT_POSITION
                        ),
                    )
                self.route_id = traci.vehicle.getRouteID(self.vehicle_id)
        if self.vehicle_id is None or self.vehicle_id not in traci.vehicle.getIDList():
            return
        if now < self.end and not self.stopped:
            road = traci.vehicle.getRoadID(self.vehicle_id)
            if road == INCIDENT_EDGE:
                lane_id = traci.vehicle.getLaneID(self.vehicle_id)
                if lane_id != f"{INCIDENT_EDGE}_{INCIDENT_LANE}":
                    traci.vehicle.changeLane(self.vehicle_id, INCIDENT_LANE, 1.0)
                position = traci.vehicle.getLanePosition(self.vehicle_id)
                if position >= INCIDENT_POSITION or now >= self.start + 30:
                    edge_length = traci.lane.getLength(f"{INCIDENT_EDGE}_{INCIDENT_LANE}")
                    stop_position = min(max(position, INCIDENT_POSITION), edge_length - 1.0)
                    try:
                        traci.vehicle.setStop(
                            self.vehicle_id,
                            INCIDENT_EDGE,
                            stop_position,
                            INCIDENT_LANE,
                            duration=max(1, self.end - int(now)),
                        )
                    except Exception:
                        # A vehicle that is already too close to the stop point
                        # cannot accept a SUMO stop command. Speed zero creates
                        # the same visible blockage without dropping the run.
                        traci.vehicle.setSpeed(self.vehicle_id, 0.0)
                    self.stopped = True
        elif now >= self.end and not self.released:
            traci.vehicle.resume(self.vehicle_id)
            traci.vehicle.setSpeed(self.vehicle_id, -1)
            self.released = True


def _sumo_binary(gui):
    """Resolve SUMO from an explicit override, SUMO_HOME, or PATH."""

    default_name = "sumo-gui" if gui else "sumo"
    override_name = "SUMO_GUI_BINARY" if gui else "SUMO_BINARY"
    if os.environ.get(override_name):
        return os.environ[override_name]
    sumo_home = os.environ.get("SUMO_HOME")
    if sumo_home:
        executable = default_name + (".exe" if os.name == "nt" else "")
        candidate = os.path.join(sumo_home, "bin", executable)
        if os.path.exists(candidate):
            return candidate
    return default_name


def sumo_command(seed, gui, tripinfo, end, delay):
    binary = _sumo_binary(gui)
    command = [
        binary,
        "-n",
        config.NET_FILE,
        "-r",
        config.ROUTES_FILE,
        "--seed",
        str(seed),
        "--step-length",
        str(config.STEP_LENGTH),
        "--begin",
        "0",
        "--end",
        str(end),
        "--tripinfo-output",
        tripinfo,
        "--tripinfo-output.write-unfinished",
        "true",
        "--device.emissions.probability",
        "1",
        "--no-step-log",
        "true",
        "--no-warnings",
        "true",
        "--duration-log.disable",
        "true",
    ]
    if gui:
        command += ["-g", config.GUI_SETTINGS, "--start", "true", "--delay", str(delay)]
    return command


def summarize(tripinfo, loaded_at, queue_by_access, controller, incident, t_end):
    trips = {}
    if os.path.exists(tripinfo):
        for item in ET.parse(tripinfo).getroot().iter("tripinfo"):
            trips[item.get("id")] = item
    all_measured = {
        vehicle_id
        for vehicle_id, loaded_time in loaded_at.items()
        if config.MEASURE_START <= loaded_time < config.MEASURE_END
    }
    measured = all_measured - {incident.vehicle_id}
    delays = []
    waits = []
    stops = []
    throughput = collections.Counter()
    finished = 0
    for vehicle_id, item in trips.items():
        if vehicle_id == incident.vehicle_id:
            continue
        arrival = float(item.get("arrival", -1))
        maneuver = _maneuver_of(vehicle_id)
        if config.MEASURE_START <= arrival < config.MEASURE_END and maneuver:
            throughput[maneuver] += 1
        if vehicle_id not in measured or arrival < 0:
            continue
        finished += 1
        delays.append(float(item.get("timeLoss", 0)) + float(item.get("departDelay", 0)))
        waits.append(float(item.get("waitingTime", 0)))
        stops.append(int(item.get("waitingCount", 0)))
    by_access = {}
    for approach in APPROACHES:
        values = queue_by_access[approach]
        by_access[approach] = {
            "queue_mean_veh": round(_mean(values), 2),
            "queue_max_veh": round(max(values), 2) if values else 0.0,
        }
    return {
        "scenario": "mamdani_stopped_vehicle",
        "seed": controller.green_history[0]["cycle"] if not loaded_at else None,
        "demand_vehicles": len(measured),
        "demand_vehicles_including_incident": len(all_measured),
        "served_vehicles": finished,
        "not_served_vehicles": len(measured) - finished,
        "throughput_by_maneuver": {str(key): value for key, value in sorted(throughput.items())},
        "mean_delay_s_per_vehicle": round(_mean(delays), 2),
        "mean_waiting_s_per_vehicle": round(_mean(waits), 2),
        "mean_stops_per_vehicle": round(_mean(stops), 3),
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
            "fixed_cycle_s": FIXED_CYCLE,
            "base_webster_greens_s": BASE_WEBSTER_GREENS,
            "green_history": controller.green_history,
            "cycle_history": controller.cycle_history,
        },
        "simulation_end_s": t_end,
    }


def run(seed=1, gui=False, delay=50, end=None, incident_start=1800, incident_end=3000):
    """Run the independent SUMO simulation and return its JSON-compatible result."""

    if incident_end <= incident_start:
        raise ValueError("incident_end must be greater than incident_start")
    end = end or config.MAX_END
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    tripinfo = os.path.join(OUTPUT_DIR, f"mamdani_s{seed}_tripinfo.xml")
    if gui:
        import traci as tc
    else:
        import libsumo as tc

    controller = None
    incident = StoppedVehicleIncident(
        incident_start,
        incident_end,
        target_vehicle_id=DEFAULT_INCIDENT_VEHICLE,
    )
    loaded_at = {}
    queue_by_access = collections.defaultdict(list)
    t = 0.0
    try:
        tc.start(sumo_command(seed, gui, tripinfo, end, delay))
        controller = MamdaniController(tc)
        controller.start()
        while t < end:
            tc.simulationStep()
            t = tc.simulation.getTime()
            for vehicle_id in tc.simulation.getLoadedIDList():
                loaded_at[vehicle_id] = t
            incident.step(tc, t)
            controller.step(t)
            if config.MEASURE_START <= t < config.MEASURE_END:
                for approach, data in APPROACHES.items():
                    halting = [
                        tc.lane.getLastStepHaltingNumber(f"{edge}_{lane}")
                        for edge in data["edges"]
                        for lane in range(tc.edge.getLaneNumber(edge))
                    ]
                    queue_by_access[approach].append(sum(halting))
            if t >= config.MEASURE_END and tc.simulation.getMinExpectedNumber() == 0:
                break
    except Exception as exc:
        if controller is None:
            if gui:
                raise RuntimeError(
                    "SUMO GUI could not be started. Install SUMO and add its bin "
                    "directory to PATH, or set SUMO_GUI_BINARY/SUMO_HOME."
                ) from exc
            raise
        if not gui:
            raise
        print(f"SUMO GUI simulation interrupted: {type(exc).__name__}: {exc}")
    finally:
        try:
            tc.close()
        except Exception:
            pass
    result = summarize(tripinfo, loaded_at, queue_by_access, controller, incident, t)
    result["seed"] = seed
    result_path = os.path.join(OUTPUT_DIR, f"mamdani_s{seed}_metrics.json")
    with open(result_path, "w", encoding="utf-8") as output:
        json.dump(result, output, indent=2, ensure_ascii=False)
    result["metrics_file"] = result_path
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--gui", action="store_true", help="open sumo-gui")
    parser.add_argument("--delay", type=int, default=50, help="GUI delay in milliseconds")
    parser.add_argument("--until", type=int, default=None, help="stop simulation at this second")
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
