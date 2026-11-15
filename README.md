# 🚦 Sistema de Diagnóstico y Optimización de Ciclos Semafóricos

[![Universidad de Montevideo - FI](https://img.shields.io/badge/UM-Facultad%20de%20Ingenier%C3%ADa-darkred.svg)](#)
[![Sponsor: CIEMSA](https://img.shields.io/badge/Sponsor-CIEMSA-005599.svg)](#)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-yellow.svg)](#)
[![SUMO & TraCI](https://img.shields.io/badge/Simulaci%C3%B3n-SUMO%20%7C%20TraCI-green.svg)](#)

> **Proyecto Final de Carrera — Facultad de Ingeniería, Universidad de Montevideo**  
> *Sistema de diagnóstico mediante visión computacional, simulación microscópica y algoritmos de optimización para el tránsito urbano.*

---

## 📋 Descripción del Proyecto

Este repositorio integra un pipeline completo de ingeniería de tránsito y visión artificial aplicado al cruce piloto **Ruta Interbalnearia y Camino de los Horneros (`RIB_Horneros`)**:

1. **Aforo Automático por Visión Computacional (`cv_module/`):** Detección YOLOv8 + seguimiento BoT-SORT con re-identificación (OSNet) y clasificación de trayectorias por curvas modelo, exportando conteos por maniobra y clase vehicular directamente en el formato de planilla de CIEMSA.
2. **Gemelo Digital Calibrado en SUMO (`sumo_simulation/`):** Red vial carril a carril según plano de CIEMSA, demanda estocástica (llegadas Poisson por bloque de 15 min y composición vehicular por maniobra), calentamiento de 15 min, medición de flujos de saturación y validación estadística GEH ($\text{GEH} < 0,8$ en las 12 maniobras sobre 10 réplicas).
3. **Optimización Matemática y Control Adaptativo (`core_logic/`):** Cálculo analítico de ciclo óptimo y repartos de verde mediante el método de **Webster** (tanto con ciclo fijo de coordinación de 150 s como con ciclo libre de 129 s), respetando los verdes mínimos de seguridad de CIEMSA, más el diseño del controlador difuso **Mamdani ciclo a ciclo** para respuesta ante incidentes.

---

## 🗂️ Estructura del Repositorio

```text
pfc-optimizacion-semaforos/
├── core_logic/               # Lógica vial independiente de SUMO
│   ├── intersection.py       # Fuente única de verdad: 12 maniobras, 8 grupos, 4 etapas y restricciones Plan 5
│   ├── demand.py             # Lectura de planillas de aforo CIEMSA, PHF y composición por clase
│   └── webster.py            # Algoritmo de Webster (ciclo óptimo, repartos con verdes mínimos, grados de saturación)
├── sumo_simulation/          # Simulación microscópica SUMO y evaluación estadística
│   ├── config.py             # Rutas y ventanas de tiempo (calentamiento 900 s + medición 3600 s)
│   ├── scenarios.py          # Escenarios de comparación (A_fijo, A_pasivo, A, B, C, C_act, sensibilidad, Mamdani)
│   ├── run.py                # Ejecución de un escenario con o sin GUI
│   ├── experiments.py        # Banco de 10 semillas en paralelo, IC 95 %, pruebas t pareadas y GEH
│   ├── incidents.py          # Incidente reproducible (auto detenido en un carril) para --incidente
│   ├── run_day.py            # Simula varias horas del día y envía bloques de 8 h a la API (block_stats.py)
│   ├── run_mamdani.py        # Mamdani versión 1 (referencia, escenario B_mamdani_v0)
│   ├── controllers/          # Controladores en lazo cerrado vía TraCI/libsumo (coordinado-actuado y Mamdani)
│   ├── tools/                # Generadores de demanda, planes, medición de saturación y Webster
│   ├── network/              # Red vial (osm.net.xml) y mapa satelital (decal/)
│   ├── demand/               # Archivos de rutas (.rou.xml)
│   ├── plans/                # Planes semafóricos (.add.xml) y parámetros medidos (saturacion.json, webster.json)
│   └── output/               # Resultados estadísticos (experimentos.json, resumen_escenarios.csv)
├── cv_module/                # Aforo automático por maniobra desde video (YOLOv8 + BoT-SORT + Re-ID)
├── demo/                     # Presentación ejecutiva interactiva HTML y guion de demostración
│   ├── index.html            # Dashboard autocontenido con todos los resultados para presentar
│   ├── build_demo.py         # Regenera demo/index.html desde los JSON de salida
│   └── GUION_DEMO.md         # Paso a paso para la reunión y comandos listos para grabar/mostrar
├── docs/                     # Documentación técnica viva
│   ├── SUPUESTOS_Y_DECISIONES.md
│   ├── PREGUNTAS_CIEMSA.md
│   ├── DISENO_MAMDANI.md
│   └── SIMULACION_MAMDANI.md
├── dashboard_web/            # Frontend web (React + Vite) en desarrollo
├── data/ciemsa/              # Planilla original de conteo manual (excluida de git por confidencialidad)
└── archive/                  # Versiones previas archivadas
```

---

## 🚀 Inicio Rápido

### 1. Ver la presentación interactiva de resultados
Abrí `demo/index.html` en cualquier navegador web. Para el paso a paso de la demostración y grabación de pantalla, consultá **[demo/GUION_DEMO.md](demo/GUION_DEMO.md)**.

### 2. Correr un escenario en SUMO (con o sin interfaz gráfica)
```bash
# Ver lista de escenarios disponibles
python3 sumo_simulation/run.py --lista

# Abrir el escenario B (Webster ciclo 150 s) en sumo-gui
python3 sumo_simulation/run.py --escenario B --gui --delay 50

# Correr las 80 simulaciones (8 escenarios × 10 semillas) en ~18 segundos
python3 sumo_simulation/experiments.py --seeds 10

# Mamdani con el incidente (auto detenido en la Ruta desde el este)
python3 sumo_simulation/run.py --escenario B_mamdani --incidente carril_E --gui --delay 50
python3 sumo_simulation/experiments.py --seeds 10 --escenarios mamdani --incidente carril_E
```

### 3. Documentación clave
- **[docs/SUPUESTOS_Y_DECISIONES.md](docs/SUPUESTOS_Y_DECISIONES.md):** Detalle de todos los supuestos adoptados, medición de saturación, análisis costo-beneficio de PHF y métricas.
- **[docs/PREGUNTAS_CIEMSA.md](docs/PREGUNTAS_CIEMSA.md):** Cuestionario técnico priorizado para el sponsor.
- **[docs/DISENO_MAMDANI.md](docs/DISENO_MAMDANI.md):** Arquitectura del controlador difuso ciclo a ciclo ante incidentes.
- **[docs/SIMULACION_MAMDANI.md](docs/SIMULACION_MAMDANI.md):** Implementación de Mamdani, incidente reproducible y resultados con 10 semillas.
- **[cv_module/README.md](cv_module/README.md) y [cv_module/LECCIONES_APRENDIDAS.md](cv_module/LECCIONES_APRENDIDAS.md):** Documentación del módulo de visión computacional.
