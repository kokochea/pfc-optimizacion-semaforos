"""
Incidentes reproducibles para los experimentos (vehiculo detenido que bloquea un carril).

A diferencia de la primera version (run_mamdani.StoppedVehicleIncident), el incidente NO elige
un vehiculo de la demanda "por cercania": eso hacia que el auto bloqueado, el momento y la
posicion real del bloqueo dependieran del controlador que se estaba probando (y el id fijo
f06_E_a_N_00.10 no existe en la demanda actual). Aca se inserta un vehiculo propio, siempre en
el mismo carril, posicion y horario, para todos los escenarios. Tiene velocidad deseada sin
dispersion (speedDev = 0) y queda fuera de las metricas (su id no es de la demanda).

Uso: run(..., incident="carril_E") o  python3 sumo_simulation/run.py --escenario B --incidente carril_E
"""

INCIDENTS = {
    "carril_E": {
        "label": "Auto detenido en el carril derecho de la Ruta desde el este, 40 m antes de la linea de pare",
        "edge": "EW_start", "lane": 0, "pos": 204.0, "start": 1800, "end": 3000, "route": "m05_E_a_O",
    },
}

VEH_ID = "incidente"
VTYPE = "incidente_t"


class StoppedVehicle:
    def __init__(self, name):
        p = INCIDENTS[name]
        self.name = name
        self.edge, self.lane, self.pos = p["edge"], p["lane"], p["pos"]
        self.start, self.end, self.route = p["start"], p["end"], p["route"]
        self.added = False
        self.stop_set = False
        self.inserted_at = None

    def step(self, tc, t):
        if not self.added and t >= self.start:
            tc.vehicletype.copy("auto", VTYPE)
            tc.vehicletype.setSpeedDeviation(VTYPE, 0.0)
            tc.vehicle.add(VEH_ID, self.route, typeID=VTYPE, depart="now",
                           departLane=str(self.lane), departPos=str(self.pos - 5.0), departSpeed="0")
            self.added = True
        if self.added and not self.stop_set:
            try:
                tc.vehicle.setStop(VEH_ID, self.edge, pos=self.pos, laneIndex=self.lane, until=self.end)
                self.stop_set = True
            except Exception:
                pass                    # todavia no se pudo insertar (carril ocupado): reintentar
        if self.inserted_at is None and self.added and VEH_ID in tc.vehicle.getIDList():
            self.inserted_at = t

    def report(self):
        return {"incidente": self.name, **{k: v for k, v in INCIDENTS[self.name].items() if k != "route"},
                "insertado_en_s": self.inserted_at, "parada_ok": self.stop_set}
