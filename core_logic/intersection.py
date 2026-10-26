"""
Definicion UNICA del cruce Ruta Interbalnearia / Camino de los Horneros (RIB_Horneros).

Todo el resto del proyecto (demanda, planes semaforicos, Webster, controladores, metricas)
lee de aca: maniobras, grupos semaforicos, etapas, intervalos y restricciones del Plan 5.
Si cambia la red o el plan, se cambia SOLO este archivo.

Fuentes:
  - Plano "Maniobras Conteo Manual" (CIEMSA): numeracion de las 12 maniobras.
  - Detalle de Funcionamiento Ruta IB / Cno. Horneros (CSIT-MTOP, julio 2025):
      Tabla 1-2 amarillos (A+/A- 4 s, resto 3 s) y rojos
      Tabla 1-5 grupos por fase
      Tabla 1-7 ciclo Plan 5 = 150 s
      Tabla 1-8 verde minimo / maximo Plan 5
"""
from dataclasses import dataclass, field

TL_ID = "RIB_Horneros"


# --------------------------------------------------------------------------------------
# Maniobras (numeracion CIEMSA) y su recorrido en la red SUMO
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Maneuver:
    num: int
    name: str            # ej. "O_a_E"
    label: str           # descripcion legible
    approach: str        # acceso de origen: O, E, N, S
    edges: tuple         # recorrido en osm.net.xml
    turn: str            # "s" recto, "l" izquierda, "r" derecha

    @property
    def movement(self):
        """(edge que llega al cruce, edge que sale del cruce): clave del link en la red."""
        e = self.edges
        # el acceso sur pasa por SN_start -> SN_mid; el link semaforizado sale de SN_mid
        i = e.index("SN_mid") if "SN_mid" in e else 0
        return (e[i], e[i + 1])

    @property
    def route_id(self):
        return f"m{self.num:02d}_{self.name}"


MANEUVERS = {
    m.num: m
    for m in [
        Maneuver(1, "O_a_N", "Ruta desde Montevideo -> Horneros norte", "O", ("E1", "E0"), "l"),
        Maneuver(2, "O_a_E", "Ruta desde Montevideo -> recto al este", "O", ("E1", "WE_end"), "s"),
        Maneuver(3, "O_a_S", "Ruta desde Montevideo -> Horneros sur", "O", ("E1", "NS_mid", "NS_end"), "r"),
        Maneuver(4, "E_a_S", "Ruta desde el este -> Horneros sur", "E", ("EW_start", "NS_mid", "NS_end"), "l"),
        Maneuver(5, "E_a_O", "Ruta desde el este -> recto a Montevideo", "E", ("EW_start", "EW_mid", "EW_end"), "s"),
        Maneuver(6, "E_a_N", "Ruta desde el este -> Horneros norte", "E", ("EW_start", "E0"), "r"),
        Maneuver(7, "N_a_E", "Horneros norte -> Ruta al este", "N", ("-E0", "WE_end"), "l"),
        Maneuver(8, "N_a_S", "Horneros norte -> Horneros sur", "N", ("-E0", "NS_mid", "NS_end"), "s"),
        Maneuver(9, "N_a_O", "Horneros norte -> Ruta a Montevideo", "N", ("-E0", "EW_mid", "EW_end"), "r"),
        Maneuver(10, "S_a_O", "Horneros sur -> Ruta a Montevideo", "S", ("SN_start", "SN_mid", "EW_mid", "EW_end"), "l"),
        Maneuver(11, "S_a_N", "Horneros sur -> Horneros norte", "S", ("SN_start", "SN_mid", "E0"), "s"),
        Maneuver(12, "S_a_E", "Horneros sur -> Ruta al este", "S", ("SN_start", "SN_mid", "WE_end"), "r"),
    ]
}

APPROACHES = {
    "O": {"label": "Ruta desde Montevideo (oeste)", "edges": ["E1"]},
    "E": {"label": "Ruta desde el este", "edges": ["EW_start"]},
    "N": {"label": "Horneros norte", "edges": ["-E0"]},
    "S": {"label": "Horneros sur", "edges": ["SN_start", "SN_mid"]},
}


# --------------------------------------------------------------------------------------
# Grupos semaforicos (Tabla 1-5). lanes = carriles que usa el grupo en la red (para Webster)
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class SignalGroup:
    gid: str
    label: str
    maneuvers: tuple
    lanes: int


GROUPS = {
    g.gid: g
    for g in [
        SignalGroup("G1", "A+  Ruta desde Montevideo: recto y derecha", (2, 3), 2),
        SignalGroup("G2", "A-  Ruta desde el este: recto y derecha", (5, 6), 2),
        SignalGroup("G3", "A+G Ruta desde Montevideo: giro izquierda", (1,), 2),
        SignalGroup("G4", "A-G Ruta desde el este: giro izquierda", (4,), 1),
        SignalGroup("G5", "N-S Horneros norte: recto e izquierda", (7, 8), 2),
        SignalGroup("G6", "S-N Horneros sur: todos los movimientos (carril unico)", (10, 11, 12), 1),
        SignalGroup("G7", "N-S G Horneros norte: derecha", (9,), 1),
        SignalGroup("G8", "S-N G Horneros sur: derecha", (12,), 1),
    ]
}


def group_movements(gid):
    return [MANEUVERS[m].movement for m in GROUPS[gid].maneuvers]


# --------------------------------------------------------------------------------------
# Etapas del Plan 5 (secuencia fija S1 -> S2 -> S3 -> S4)
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Interval:
    """Intervalo de transicion despues del verde de una etapa (amarillo o rojo)."""
    name: str
    duration: int
    green: tuple = ()     # grupos que siguen en verde durante el intervalo
    yellow: tuple = ()    # grupos en amarillo


@dataclass(frozen=True)
class Stage:
    sid: str
    label: str
    green: tuple          # grupos en verde
    ends: tuple           # grupos que terminan al final de la etapa (definen el corte por hueco)
    min_green: int        # Tabla 1-8
    max_green: int        # Tabla 1-8
    intervals: tuple = field(default_factory=tuple)

    @property
    def intergreen(self):
        return sum(i.duration for i in self.intervals)


STAGES = [
    Stage("S1", "Recto Ruta (A+/A-)", ("G1", "G2"), ("G1", "G2"), 20, 50,
          (Interval("amarillo 4s A+/A-", 4, (), ("G1", "G2")),
           Interval("rojo 1s", 1))),
    Stage("S2", "Giros Ruta + derechas Horneros", ("G3", "G4", "G7", "G8"), ("G3", "G4", "G8"), 9, 21,
          (Interval("amarillo 3s A+G/A-G/S-N G (N-S G sigue)", 3, ("G7",), ("G3", "G4", "G8")),
           Interval("rojo 1s (N-S G sigue)", 1, ("G7",)))),
    Stage("S3", "Horneros norte (N-S + N-S G)", ("G5", "G7"), ("G5", "G7"), 10, 30,
          (Interval("amarillo 3s N-S", 3, (), ("G5", "G7")),
           Interval("rojo 2s (PO amarillo 4 + 1)", 2))),
    Stage("S4", "Horneros sur (S-N + S-N G)", ("G6", "G8"), ("G6", "G8"), 9, 30,
          (Interval("amarillo 3s S-N", 3, (), ("G6", "G8")),
           Interval("rojo 2s (PE amarillo 4 + 1)", 2))),
]
STAGE_BY_ID = {s.sid: s for s in STAGES}

PLAN5_CYCLE = 150
PLAN5_GREENS = {"S1": 50, "S2": 21, "S3": 30, "S4": 30}   # verdes nominales (= maximos)
TOTAL_INTERGREEN = sum(s.intergreen for s in STAGES)      # 19 s


def plan_phases(greens):
    """
    Lista de fases [(nombre, duracion, grupos_verde, grupos_amarillo, (min, max) | None)]
    para un plan con verdes por etapa `greens` = {"S1": s, ...}.
    """
    phases = []
    for st in STAGES:
        phases.append((f"{st.sid} {st.label}", int(greens[st.sid]), st.green, (),
                       (st.min_green, st.max_green)))
        for iv in st.intervals:
            phases.append((f"{st.sid} {iv.name}", iv.duration, iv.green, iv.yellow, None))
    return phases


def cycle_length(greens):
    return sum(int(greens[s.sid]) for s in STAGES) + TOTAL_INTERGREEN

