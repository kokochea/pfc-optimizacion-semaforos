import os
import sys
import time
import traci

ROAD_NAMES = ["WE", "EW", "NS", "SN", "sEW", "sWE"]

_spawn_counter = 0


def generate_route_file():
    """Generates a minimal route file with vehicle type definitions."""
    with open("routes.rou.xml", "w") as routes:
        routes.write(
            """<routes>
    <vType id="car" accel="2.6" decel="4.5" sigma="0.5" length="5.0" minGap="2.5" maxSpeed="20.83"/>
</routes>"""
        )


def spawn_cars(lane_key: str, car_number: int, vtype: str = "car"):
    """
    Spawns `car_number` vehicles routed from start edge through to end edge.
    """
    global _spawn_counter

    start_edge = f"{lane_key}_start"
    end_edge = f"{lane_key}_end"
    route_id = f"route_{lane_key}"

    # Verify both edges exist in the loaded network
    existing_edges = traci.edge.getIDList()
    if start_edge not in existing_edges or end_edge not in existing_edges:
        print(f"Error: Edges for '{lane_key}' ({start_edge} -> {end_edge}) not found in network!")
        return

    # Pass BOTH start and end edges so cars cross the junction to the next road
    if route_id not in traci.route.getIDList():
        traci.route.add(route_id, [start_edge, end_edge])

    for _ in range(car_number):
        veh_id = f"veh_{_spawn_counter}"
        _spawn_counter += 1

        traci.vehicle.add(
            vehID=veh_id,
            routeID=route_id,
            typeID=vtype,
            depart="now",
            departPos="last",
            departSpeed="0",
        )


def run_simulation(gui=True, step_delay=0.15):
    """
    Runs the SUMO simulation with execution speed controls and safe shutdown handling.
    """
    generate_route_file()

    sumo_binary = "sumo-gui" if gui else "sumo"
    sumo_cmd = [
        sumo_binary,
        "-n",
        "osm.net.xml",
        "-r",
        "routes.rou.xml",
        "--step-length",
        "1.0",
        "--delay",
        str(int(step_delay * 1000)),
        "--start",
        "--quit-on-end",
    ]

    traci.start(sumo_cmd)

    # Spawn 15 cars across all target directions
    for lane_key in ROAD_NAMES:
        spawn_cars(lane_key, 15, vtype="car")

    step = 0
    try:
        while step < 1000 and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()

            if step_delay > 0:
                time.sleep(step_delay)

            active_vehicles = traci.vehicle.getIDList()
            if step % 20 == 0:
                print(
                    f"Step {step}: {len(active_vehicles)} vehicles currently active."
                )

            step += 1

    except traci.exceptions.FatalTraCIError:
        print("\nSimulation closed by user.")

    finally:
        try:
            traci.close()
        except Exception:
            pass
        sys.stdout.flush()


if __name__ == "__main__":
    run_simulation(gui=True, step_delay=0.15)