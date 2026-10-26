import argparse
import csv
import os
import sys
import time

import traci

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SUMOCFG_FILE = os.path.join(BASE_DIR, "simulation.sumocfg")
OUTPUT_DIR = os.path.join(BASE_DIR, "sim_output")

LANE_METRICS_FILE = "metricas_carriles.csv"
GLOBAL_METRICS_FILE = "metricas_globales.csv"

LANE_HEADER = [
    "paso",
    "id_semaforo",
    "id_carril",
    "estado_luz",
    "vehiculos",
    "longitud_cola",
    "ocupacion_pct",
    "espera_total_s",
]
GLOBAL_HEADER = [
    "paso",
    "vehiculos_activos",
    "vehiculos_detenidos",
    "llegados_acum",
    "velocidad_media_ms",
    "espera_total_s",
]


def build_sumo_cmd(gui: bool, step_delay: float):
    """Builds the SUMO command line from simulation.sumocfg (net + routes live there)."""
    sumo_binary = "sumo-gui" if gui else "sumo"
    cmd = [sumo_binary, "-c", SUMOCFG_FILE, "--no-warnings"]
    if gui:
        cmd += ["--delay", str(int(step_delay * 1000)), "--start", "--quit-on-end"]
    return cmd


def lane_light_states(tl_id):
    """Maps each controlled lane to the signal chars of the links leaving it."""
    state = traci.trafficlight.getRedYellowGreenState(tl_id)
    by_lane = {}
    for link_index, link_group in enumerate(traci.trafficlight.getControlledLinks(tl_id)):
        for link in link_group:
            by_lane.setdefault(link[0], []).append(state[link_index])
    return by_lane


def collect_lane_metrics(tl_ids, controlled_lanes_by_tl):
    """
    One row per (traffic light, controlled lane): vehicles, queue (halting
    vehicles), occupancy, total waiting time and the light state of that lane.
    """
    rows = []
    for tl_id in tl_ids:
        states = lane_light_states(tl_id)
        for lane_id in controlled_lanes_by_tl[tl_id]:
            rows.append(
                [
                    tl_id,
                    lane_id,
                    "".join(sorted(set(states.get(lane_id, ["?"])))),
                    traci.lane.getLastStepVehicleNumber(lane_id),
                    traci.lane.getLastStepHaltingNumber(lane_id),
                    round(traci.lane.getLastStepOccupancy(lane_id), 2),
                    round(traci.lane.getWaitingTime(lane_id), 1),
                ]
            )
    return rows


def collect_global_metrics():
    vehicles = traci.vehicle.getIDList()
    n = len(vehicles)
    speeds = [traci.vehicle.getSpeed(v) for v in vehicles]
    return [
        n,
        sum(1 for s in speeds if s < 0.1),
        traci.simulation.getArrivedNumber(),
        round(sum(speeds) / n, 2) if n else 0.0,
        round(sum(traci.vehicle.getWaitingTime(v) for v in vehicles), 1),
    ]


def run_simulation(gui=True, step_delay=0.0, max_steps=3600, metrics_every=10):
    """
    Runs simulation.sumocfg through TraCI and logs per-lane and global
    metrics to CSV files in sim_output/.
    """
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    traci.start(build_sumo_cmd(gui, step_delay))

    tl_ids = traci.trafficlight.getIDList()
    controlled_lanes_by_tl = {
        tl_id: sorted(set(traci.trafficlight.getControlledLanes(tl_id))) for tl_id in tl_ids
    }
    print(f"Monitoreando {len(tl_ids)} semaforo(s): {list(tl_ids)}")

    lane_path = os.path.join(OUTPUT_DIR, LANE_METRICS_FILE)
    global_path = os.path.join(OUTPUT_DIR, GLOBAL_METRICS_FILE)

    arrived_total = 0
    step = 0
    try:
        with open(lane_path, "w", newline="") as lane_file, open(
            global_path, "w", newline=""
        ) as global_file:
            lane_writer = csv.writer(lane_file)
            global_writer = csv.writer(global_file)
            lane_writer.writerow(LANE_HEADER)
            global_writer.writerow(GLOBAL_HEADER)

            while step < max_steps and traci.simulation.getMinExpectedNumber() > 0:
                traci.simulationStep()
                arrived_total += traci.simulation.getArrivedNumber()

                if gui and step_delay > 0:
                    time.sleep(step_delay)

                if step % metrics_every == 0:
                    for row in collect_lane_metrics(tl_ids, controlled_lanes_by_tl):
                        lane_writer.writerow([step] + row)
                    g = collect_global_metrics()
                    global_writer.writerow([step, g[0], g[1], arrived_total, g[3], g[4]])

                if step % 300 == 0:
                    print(
                        f"Step {step}: {len(traci.vehicle.getIDList())} activos, "
                        f"{arrived_total} llegados."
                    )

                step += 1

    except traci.exceptions.FatalTraCIError:
        print("\nSimulacion cerrada por el usuario.")

    finally:
        try:
            traci.close()
        except Exception:
            pass
        sys.stdout.flush()
        print(f"Metricas por carril: {lane_path}")
        print(f"Metricas globales:   {global_path}")
        print(f"Resumen SUMO:        {os.path.join(OUTPUT_DIR, 'tripinfo.xml')}")


def parse_args():
    parser = argparse.ArgumentParser(
        description="Simulacion TraCI de Ruta Interbalnearia y Cno. de los Horneros"
    )
    parser.add_argument("--no-gui", action="store_true", help="Corre sumo headless en vez de sumo-gui")
    parser.add_argument("--delay", type=float, default=0.15, help="Delay en segundos entre pasos (solo GUI)")
    parser.add_argument("--steps", type=int, default=3600, help="Cantidad maxima de pasos de simulacion")
    parser.add_argument("--metrics-every", type=int, default=10, help="Cada cuantos pasos se registran metricas")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_simulation(
        gui=not args.no_gui,
        step_delay=args.delay,
        max_steps=args.steps,
        metrics_every=args.metrics_every,
    )
