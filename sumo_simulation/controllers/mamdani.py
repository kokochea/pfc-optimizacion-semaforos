"""
Controlador difuso MAMDANI ciclo a ciclo sobre un plan base (Webster 150 s o Plan 5 actuado).

Implementa docs/DISENO_MAMDANI.md corrigiendo los problemas de la primera version
(sumo_simulation/run_mamdani.py, ver docs/SIMULACION_MAMDANI.md):

  1. ANCLADO AL PLAN BASE. El verde objetivo es G_base + dG* (como dice el diseno), no
     G_anterior + dG*. La version anterior acumulaba los ajustes ciclo a ciclo (integrador sin
     freno): las etapas sin cola bajaban 10 s por ciclo hasta quedar clavadas en el minimo.
     Aca el verde se mueve suavemente hacia el objetivo: G(k+1) = G(k) + a * (objetivo - G(k)).
  2. COLA RESIDUAL REAL. Se mide al FIN del verde (inicio del amarillo), por carril, sobre los
     carriles de los grupos que terminan con la etapa, dentro de una zona de deteccion de
     `zone` m (lo que veria una camara o un detector largo). Antes se tomaba el maximo durante
     el verde (= la cola acumulada en el rojo) sumada en todo el acceso, asi que la Ruta
     parecia SEVERA siempre.
  3. GRADO DE SATURACION en vez de una "ocupacion" arbitraria: X = vehiculos que cruzaron la
     linea de pare durante el verde / vehiculos que podrian haber cruzado a flujo de
     saturacion (verde / h_sat). Se toma el carril critico (maximo) de la etapa. Es lo que mide
     un contador en la linea de pare (como el DS de SCATS). Se usa en los mismos conjuntos
     BAJA / MEDIA / ALTA del diseno.
  4. REPARTO PROPORCIONAL al normalizar al ciclo fijo: los segundos que faltan se sacan de las
     etapas con verde ocioso (X bajo) en proporcion a su margen sobre el minimo, y los que
     sobran se dan a las etapas mas saturadas. Antes todo el sobrante iba a una sola etapa y
     los recortes vaciaban primero a la menos cargada hasta su minimo.

Solo usa informacion medible en calle (cola detenida por carril cerca de la linea de pare y
conteo de cruces); no sabe que hay un incidente ni donde esta.

El ejecutor del plan es el mismo CoordinatedActuated del escenario A:
  - base Webster 150 s: S1 coordinada y S2-S4 "pasivas" (duran exactamente su verde) = tiempos
    fijos con los verdes que decide Mamdani.
  - base Plan 5 actuado: S2-S4 cortan por hueco hasta su verde (tope), el sobrante vuelve a S1.
    Mamdani ajusta esos topes y el punto de cedencia de S1 ciclo a ciclo.
"""
import collections
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config  # noqa: E402
from core_logic.intersection import GROUPS, MANEUVERS, STAGES, TL_ID, TOTAL_INTERGREEN  # noqa: E402
from controllers.coordinated_actuated import CoordinatedActuated  # noqa: E402
from tools.build_plan import link_groups  # noqa: E402

# --------------------------------------------------------------------------------------
# Inferencia difusa (conjuntos y reglas de docs/DISENO_MAMDANI.md)
# --------------------------------------------------------------------------------------
INF = float("inf")
QUEUE_SETS = {                      # cola residual, veh/carril
    "NULA": (0.0, 0.0, 1.0, 3.0),
    "MODERADA": (1.0, 4.0, 7.0, 10.0),
    "SEVERA": (7.0, 12.0, INF, INF),
}
SAT_SETS = {                        # grado de saturacion del carril critico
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
UNIVERSE = [x / 4.0 for x in range(-60, 101)]          # -15 .. +25 s, paso 0.25 s


def trapezoid(x, pts):
    a, b, c, d = pts
    if b <= x <= c:
        return 1.0
    if x <= a or x >= d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    return (d - x) / (d - c)


def triangle(x, left, center, right):
    if x == center:
        return 1.0
    if left < x < center:
        return (x - left) / (center - left)
    if center < x < right:
        return (right - x) / (right - center)
    return 0.0


def _output_mf(name, x):
    c = OUTPUT_CENTERS[name]
    w = 5.0 if c <= 0 else 8.0
    return triangle(x, c - w, c, c + w)


def mamdani_delta(queue, sat):
    """Mamdani min-max con defuzzificacion por centroide. Devuelve dG en segundos."""
    mq = {k: trapezoid(queue, p) for k, p in QUEUE_SETS.items()}
    ms = {k: trapezoid(min(max(sat, 0.0), 1.0), p) for k, p in SAT_SETS.items()}
    fired = collections.defaultdict(float)             # consecuente -> fuerza (max de mins)
    for qn, qv in mq.items():
        for sn, sv in ms.items():
            if qv > 0 and sv > 0:
                out = RULES[qn][sn]
                fired[out] = max(fired[out], min(qv, sv))
    if not fired:
        return 0.0
    num = den = 0.0
    for x in UNIVERSE:
        mu = max(min(f, _output_mf(o, x)) for o, f in fired.items())
        num += x * mu
        den += mu
    return num / den if den else 0.0


# --------------------------------------------------------------------------------------
# Controlador
# --------------------------------------------------------------------------------------
def _link_in_lanes(net_file=config.NET_FILE):
    """{linkIndex: carril de entrada} del semaforo."""
    out = {}
    for c in ET.parse(net_file).getroot().iter("connection"):
        if c.get("tl") == TL_ID:
            out[int(c.get("linkIndex"))] = f"{c.get('from')}_{c.get('fromLane')}"
    return out


STAGE_MAX = {st.sid: st.max_green for st in STAGES}

# carriles "cortos" de entrada que en realidad continuan aguas arriba (para medir la cola)
UPSTREAM = {"SN_mid_0": "SN_start_0"}


class MamdaniSplits(CoordinatedActuated):
    def __init__(self, cycle, greens, passive=(), hi=None, adapt=True, alpha=0.5,
                 zone=150.0, h_sat=1.9, max_up=20.0, max_down=10.0, queue_speed=5.0):
        super().__init__(cycle=cycle, greens=greens, passive=passive)
        self.base = {k: float(v) for k, v in greens.items()}
        self.total = cycle - TOTAL_INTERGREEN
        if abs(sum(self.base.values()) - self.total) > 1e-6:
            raise ValueError(f"los verdes base suman {sum(self.base.values())}, deben sumar {self.total}")
        self.lo = {st.sid: float(st.min_green) for st in STAGES}
        # tope por etapa: base + max_up (rango de salida del diseno), o el que se pase
        self.hi = {sid: float(v) for sid, v in (hi or {s: self.base[s] + max_up for s in self.base}).items()}
        self.floor = {sid: max(self.lo[sid], self.base[sid] - max_down) for sid in self.base}
        self.adapt = adapt
        self.alpha = alpha
        self.q_zone = zone                  # zona de medicion de cola (no confundir con self.zone del actuado)
        self.h_sat = h_sat
        self.queue_speed = queue_speed      # m/s: por debajo cuenta como 'en cola'
        self.g_float = dict(self.base)
        self.history = []

    # ------------------------------------------------------------------
    def start(self, traci):
        super().start(traci)
        _, groups = link_groups()
        in_lane = _link_in_lanes()
        self.stage_lanes, self.stage_routes = {}, {}
        for st in STAGES:
            lanes = sorted({in_lane[i] for g in st.ends for i in groups[g]})
            self.stage_lanes[st.sid] = lanes
            self.stage_routes[st.sid] = {MANEUVERS[m].route_id for g in st.ends for m in GROUPS[g].maneuvers}
        # cadena de medicion por carril: [(lane, distancia extra hasta la linea de pare)]
        self.chain = {}
        for ln in {ln for lns in self.stage_lanes.values() for ln in lns}:
            ch = [(ln, 0.0)]
            if ln in UPSTREAM:
                ch.append((UPSTREAM[ln], traci.lane.getLength(ln)))
            self.chain[ln] = ch
        self.ln_len = {l: traci.lane.getLength(l) for ch in self.chain.values() for l, _ in ch}
        self.approach_edge_set = {l.rsplit("_", 1)[0] for ch in self.chain.values() for l, _ in ch}
        self.prev_ids = {ln: set() for ln in self.chain}
        self.crossed = collections.Counter()
        first = STAGES[self.parts[self.part][0]].sid      # el ciclo arranca en verde de S1
        self.green_start = {first: 0.0}
        self.cross_snap = {first: {k: 0 for k in self.stage_lanes[first]}}
        self.meas = {}

    # ------------------------------------------------------------------
    def _scan_crossings(self):
        tl, tv = self.traci.lane, self.traci.vehicle
        for key, ch in self.chain.items():
            now_ids = set()
            for ln, _ in ch:
                now_ids.update(tl.getLastStepVehicleIDs(ln))
            for v in self.prev_ids[key] - now_ids:
                try:
                    road = tv.getRoadID(v)
                except Exception:          # salio de la red en este paso: cruzo
                    road = ":"
                if road.startswith(":") or road not in self.approach_edge_set:
                    self.crossed[key] += 1
            self.prev_ids[key] = now_ids

    def _residual_queue(self, sid):
        """Cola detenida por carril (max sobre los carriles de la etapa) dentro de la zona."""
        tv = self.traci.vehicle
        routes = self.stage_routes[sid]
        worst = 0
        for key in self.stage_lanes[sid]:
            n = 0
            for ln, extra in self.chain[key]:
                for v in self.traci.lane.getLastStepVehicleIDs(ln):
                    if tv.getRouteID(v) not in routes or tv.getSpeed(v) >= self.queue_speed:
                        continue
                    if self.ln_len[ln] - tv.getLanePosition(v) + extra <= self.q_zone:
                        n += 1
            worst = max(worst, n)
        return worst

    def _on_green_end(self, sid, t):
        g = max(1.0, t - self.green_start.get(sid, t))
        # etapa actuada (corta por hueco): la saturacion se mide contra el TOPE asignado, no
        # contra el verde que uso. Si corto por hueco mucho antes del tope, su tope esta ocioso.
        actuated = sid != STAGES[self.coord_idx].sid and sid not in self.passive
        g_ref = max(g, min(self.greens[sid], STAGE_MAX[sid])) if actuated else g
        cap = g_ref / self.h_sat                           # cruces posibles por carril
        sat = max((self.crossed[k] - self.cross_snap.get(sid, {}).get(k, 0)) / cap
                  for k in self.stage_lanes[sid])
        self.meas[sid] = {"cola_res": self._residual_queue(sid), "sat": min(sat, 1.0), "verde": g}

    # ------------------------------------------------------------------
    def _project(self, g, sat):
        """Lleva los verdes a [floor, hi] y a suma = total, repartiendo proporcionalmente."""
        g = {s: min(max(v, self.floor[s]), self.hi[s]) for s, v in g.items()}
        for _ in range(50):
            diff = self.total - sum(g.values())
            if abs(diff) < 1e-6:
                break
            if diff > 0:     # sobran segundos: a las etapas mas saturadas (con margen al tope)
                w = {s: max(sat[s], 0.05) for s in g if self.hi[s] - g[s] > 1e-9}
            else:            # faltan: sacarlos del verde ocioso (X bajo), segun margen al minimo
                w = {s: (1.05 - sat[s]) * (g[s] - self.floor[s]) for s in g if g[s] - self.floor[s] > 1e-9}
            if not w or sum(w.values()) <= 0:
                break
            W = sum(w.values())
            for s, ws in w.items():
                g[s] = min(max(g[s] + diff * ws / W, self.floor[s]), self.hi[s])
        return g

    @staticmethod
    def _round(g, total):
        out = {s: int(v) for s, v in g.items()}
        rest = int(round(total - sum(out.values())))
        for s in sorted(g, key=lambda s: g[s] - int(g[s]), reverse=True)[:max(rest, 0)]:
            out[s] += 1
        return out

    def _adapt(self, t):
        if not self.adapt or len(self.meas) < len(STAGES):
            return
        m = self.meas
        delta = {s: mamdani_delta(m[s]["cola_res"], m[s]["sat"]) for s in m}
        target = {s: self.base[s] + delta[s] for s in m}
        smooth = {s: self.g_float[s] + self.alpha * (target[s] - self.g_float[s]) for s in m}
        self.g_float = self._project(smooth, {s: m[s]["sat"] for s in m})
        self.greens = self._round(self.g_float, self.total)
        self.history.append({
            "t": t,
            "medicion": {s: {"cola_res": m[s]["cola_res"], "sat": round(m[s]["sat"], 3)} for s in m},
            "delta_s": {s: round(delta[s], 2) for s in m},
            "verdes_s": dict(self.greens),
        })

    # ------------------------------------------------------------------
    def step(self, t):
        self._scan_crossings()
        prev = self.part
        super().step(t)
        if self.part == prev:
            return
        psi, pkind, _, _ = self.parts[prev]
        if pkind == "green":
            self._on_green_end(STAGES[psi].sid, t)
        nsi, nkind, _, _ = self.parts[self.part]
        if nkind == "green":
            sid = STAGES[nsi].sid
            if nsi == self.coord_idx:          # arranca un ciclo nuevo: decidir sus verdes
                self._adapt(t)
            self.green_start[sid] = t
            self.cross_snap[sid] = {k: self.crossed[k] for k in self.stage_lanes[sid]}

    def report(self):
        return {"verdes_base_s": {s: int(v) for s, v in self.base.items()}, "ciclos": self.history}


class MartinV0:
    """Adaptador de la primera version (run_mamdani.MamdaniController) para compararla en el banco."""

    def start(self, traci):
        from run_mamdani import MamdaniController
        self.c = MamdaniController(traci)
        self.c.start()

    def step(self, t):
        self.c.step(t)
