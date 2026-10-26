"""
Controlador COORDINADO-ACTUADO del Plan 5, via TraCI.

Como suponemos que funciona el controlador real (pendiente de confirmar con CIEMSA, ver
docs/PREGUNTAS_CIEMSA.md, pregunta 1):

  - Ciclo FIJO (150 s): el cruce esta coordinado con otros, asi que el ciclo no cambia.
  - S1 (recto Ruta) es la fase COORDINADA: su fin de verde esta anclado al ciclo
    (punto de cedencia = inicio de ciclo + verde nominal de S1).
  - S2, S3 y S4 son ACTUADAS: arrancan con su verde minimo y se extienden mientras lleguen
    vehiculos a la zona de deteccion; cortan por hueco (gap-out) o al llegar al maximo.
  - El tiempo que S2-S4 no usan vuelve a S1 (arranca antes): S1 = 50 s + sobrante.
  - Variante `passive`: las etapas indicadas duran siempre su maximo (lectura literal de
    "S3/S4 pasivo hasta fin de etapa = 30" por los peatones PO/PE).

Deteccion: emulamos un detector de presencia de `zone` metros antes de la linea de pare; una
"llamada" es un vehiculo en la zona, en movimiento, que va a hacer una maniobra del grupo que
termina con la etapa. Si pasan `gap` segundos sin llamadas (y ya se cumplio el minimo), corta.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402,F401
from core_logic.intersection import (  # noqa: E402
    APPROACHES, GROUPS, MANEUVERS, PLAN5_CYCLE, PLAN5_GREENS, STAGES, TL_ID,
)
from tools.build_plan import link_groups, signal_state  # noqa: E402

ROUTE_TO_GROUP = {}
for _g, _grp in GROUPS.items():
    for _m in _grp.maneuvers:
        ROUTE_TO_GROUP[MANEUVERS[_m].route_id] = _g


class CoordinatedActuated:
    def __init__(self, cycle=PLAN5_CYCLE, greens=PLAN5_GREENS, coord_stage="S1",
                 passive=(), zone=35.0, gap=3.0, offset=0):
        self.cycle = cycle
        self.greens = dict(greens)
        self.coord = coord_stage
        self.passive = set(passive)
        self.zone = zone
        self.gap = gap
        self.offset = offset
        n_links, groups = link_groups()
        # secuencia plana de partes: (stage_idx, kind, duracion, state)
        self.parts = []
        for i, st in enumerate(STAGES):
            self.parts.append((i, "green", None, signal_state(n_links, groups, st.green)))
            for iv in st.intervals:
                self.parts.append((i, "interval", iv.duration, signal_state(n_links, groups, iv.green, iv.yellow)))
        self.coord_idx = next(i for i, st in enumerate(STAGES) if st.sid == coord_stage)
        self.approach_edges = [e for a in APPROACHES.values() for e in a["edges"]]

    # ------------------------------------------------------------------
    def start(self, traci):
        self.traci = traci
        self.lanes = {e: [f"{e}_{k}" for k in range(traci.edge.getLaneNumber(e))] for e in self.approach_edges}
        self.lane_len = {ln: traci.lane.getLength(ln) for lns in self.lanes.values() for ln in lns}
        self.extra = {"SN_start": self.lane_len.get("SN_mid_0", 0.0)}  # SN_start sigue en SN_mid (0.2 m)
        self.k = 0                                  # numero de ciclo
        self.part = 0
        self.part_start = 0.0
        self.last_call = 0.0
        self._apply()

    def _apply(self):
        self.traci.trafficlight.setRedYellowGreenState(TL_ID, self.parts[self.part][3])

    def _force_off(self):
        return self.offset + self.k * self.cycle + self.greens[self.coord]

    def _has_call(self, stage):
        ends = set(stage.ends)
        tv = self.traci.vehicle
        for edge, lanes in self.lanes.items():
            for ln in lanes:
                for v in self.traci.lane.getLastStepVehicleIDs(ln):
                    if ROUTE_TO_GROUP.get(tv.getRouteID(v)) not in ends:
                        continue
                    dist = self.lane_len[ln] - tv.getLanePosition(v) + self.extra.get(edge, 0.0)
                    if dist <= self.zone and tv.getSpeed(v) > 0.5:
                        return True
        return False

    def step(self, t):
        si, kind, dur, _ = self.parts[self.part]
        st = STAGES[si]
        elapsed = t - self.part_start
        done = False
        if kind == "interval":
            done = elapsed >= dur
        elif si == self.coord_idx:
            done = t >= self._force_off()
        elif st.sid in self.passive:
            done = elapsed >= self.greens.get(st.sid, st.max_green)
        else:
            if self._has_call(st):
                self.last_call = t
            mx = min(st.max_green, self.greens.get(st.sid, st.max_green))
            done = elapsed >= mx or (elapsed >= st.min_green and t - self.last_call >= self.gap)
        if done:
            self.part = (self.part + 1) % len(self.parts)
            self.part_start = t
            self.last_call = t
            if self.parts[self.part][0] == self.coord_idx and self.parts[self.part][1] == "green":
                self.k += 1
            self._apply()

