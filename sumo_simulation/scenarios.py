"""
Escenarios de la comparacion. Cada escenario es un plan semaforico (archivo .add.xml) o un
controlador TraCI. Los planes de Webster los genera tools/build_webster.py.
"""
import os

import config
from controllers.coordinated_actuated import CoordinatedActuated

P = config.PLANS_DIR

SCENARIOS = {
    "A_fijo": {
        "label": "Plan 5 CIEMSA (tiempos fijos nominales)",
        "desc": "Ciclo 150 s con verdes nominales de la tabla (50/21/30/30) a tiempos fijos.",
        "additional": os.path.join(P, "plan5_fijo.add.xml"),
    },
    "A_pasivo": {
        "label": "Plan 5 CIEMSA (coordinado, S3/S4 pasivos 30 s)",
        "desc": "Ciclo 150 s; S2 corta por hueco pero S3 y S4 duran 30 s por peatones ('pasivo hasta fin de etapa').",
        "controller": lambda: CoordinatedActuated(passive=("S3", "S4")),
    },
    "A": {
        "label": "Plan 5 CIEMSA (coordinado-actuado, sobrante a Ruta)",
        "desc": "Ciclo fijo 150 s; S2-S4 cortan por hueco y todo el tiempo sobrante se asigna a S1 (Ruta).",
        "controller": lambda: CoordinatedActuated(),
    },
    "B": {
        "label": "Webster ciclo 150 s (tiempos fijos)",
        "desc": "Mismo ciclo de coordinacion (150 s), repartos optimizados por Webster (76/17/26/12). Sin detectores.",
        "additional": os.path.join(P, "webster_150.add.xml"),
    },
    "C": {
        "label": "Webster ciclo optimo 129 s (tiempos fijos)",
        "desc": "Ciclo (129 s) y repartos (63/15/22/10) optimos de Webster a tiempos fijos.",
        "additional": os.path.join(P, "webster_libre.add.xml"),
    },
    "C_act": {
        "label": "Webster ciclo optimo 129 s + actuado",
        "desc": "Ciclo optimo de Webster (129 s) con margen de actuacion (+3 s en S2-S4) y retorno de sobrante a S1.",
        "controller": lambda: CoordinatedActuated(cycle=129, greens={"S1": 54, "S2": 18, "S3": 25, "S4": 13}),
    },
    # ---- sensibilidad adicional ----
    "A_sumo": {
        "label": "Plan 5: actuado libre de SUMO (sin coordinacion)",
        "desc": "Actuado nativo de SUMO: si sobra verde el ciclo se acorta (~113 s, rompe coordinacion).",
        "additional": os.path.join(P, "plan5_actuado_sumo.add.xml"),
    },
    "C_horario": {
        "label": "Webster ciclo optimo (volumen horario sin PHF)",
        "desc": "Como C pero disenado con el volumen promedio de la hora (ciclo 122 s).",
        "additional": os.path.join(P, "webster_libre_horario.add.xml"),
    },
}

MAIN = ["A_fijo", "A_pasivo", "A", "B", "C", "C_act"]
SENSITIVITY = ["A_sumo", "C_horario"]

