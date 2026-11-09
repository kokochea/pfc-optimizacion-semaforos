# Simulación independiente del controlador Mamdani

Esta simulación implementa el diseño de [DISENO_MAMDANI.md](./DISENO_MAMDANI.md) en un archivo separado de Webster. No modifica `run.py`, `scenarios.py`, los planes Webster ni la demanda existente.

## Qué se reutiliza

- La misma red `sumo_simulation/network/osm.net.xml`.
- La misma demanda `sumo_simulation/demand/routes.rou.xml`, generada a partir del aforo de CIEMSA.
- La misma ventana: 900 s de calentamiento y 3600 s medidos.
- La misma semilla para permitir comparaciones contra Webster.
- El ciclo Webster de 150 s y sus verdes iniciales `S1/S2/S3/S4 = 76/17/26/12`.

## Qué cambia

El archivo `sumo_simulation/run_mamdani.py` controla directamente `RIB_Horneros` por TraCI. Al terminar cada ciclo:

1. mide la cola residual y la ocupación de las etapas;
2. aplica las nueve reglas Mamdani definidas en el diseño;
3. defuzzifica el ajuste de verde por centroide;
4. respeta los mínimos `20/9/10/9` s;
5. normaliza los verdes para conservar el ciclo fijo de 150 s.

Además, entre 1800 s y 3000 s selecciona un vehículo que ya pertenece a la demanda y circula por el acceso este. Lo detiene en el carril `EW_start_0`, aproximadamente 40 m antes de la línea de pare. Ese vehículo se excluye de las métricas de demanda por ser el vehículo de incidente; no se agrega ningún viaje nuevo, por lo que la demanda restante conserva la misma corrida que Webster.

## Ejecución sin ventana

Desde la raíz del repositorio:

```powershell
python sumo_simulation/run_mamdani.py --seed 1
```

Los resultados quedan separados en `sumo_simulation/output/mamdani_incidents/`.

## Ejecución visual en SUMO

```powershell
python sumo_simulation/run_mamdani.py --seed 1 --gui --delay 100
```

El runner busca `sumo-gui` en `PATH`. Si la instalación de SUMO está fuera de `PATH`, se puede indicar `SUMO_HOME` o `SUMO_GUI_BINARY`:

```powershell
$env:SUMO_HOME = "C:\ruta\a\sumo"
python sumo_simulation/run_mamdani.py --seed 1 --gui
```

Para hacer una corrida corta mientras se verifica la configuración:

```powershell
python sumo_simulation/run_mamdani.py --seed 1 --gui --until 3300
```

La corrida Webster equivalente sigue siendo independiente:

```powershell
python sumo_simulation/run.py --escenario B --seed 1 --gui
```

## Archivos de salida

- `mamdani_s<semilla>_metrics.json`: métricas, historial de verdes, mediciones difusas e incidente.
- `mamdani_s<semilla>_tripinfo.xml`: salida de viajes de SUMO.

El historial `controller.cycle_history` permite comprobar en qué ciclo apareció la cola severa y qué segundos se transfirieron a cada etapa.

## Comparación con Webster bajo el mismo incidente

Para comparar la respuesta de los controladores sin cambiar la demanda, se agregó
`sumo_simulation/run_webster_incident.py`. El archivo reutiliza la red, la demanda,
el plan `webster_150.add.xml`, la semilla y la clase de incidente de
`run_mamdani.py`; no modifica el escenario Webster normal de `run.py`.

En ambos casos se fija el mismo vehículo `f06_E_a_N_00.10`, de la ruta
`m06_E_a_N`, en `EW_start`, durante `1800-3000 s`. El vehículo del incidente se
excluye de las métricas en los dos corredores. La comparación se ejecuta así:

```powershell
python sumo_simulation/run_mamdani.py --seed 2 --until 4500
python sumo_simulation/run_webster_incident.py --seed 2 --until 4500
```

Resultados de la semilla 2:

| Métrica | Webster con incidente | Mamdani con incidente |
| --- | ---: | ---: |
| Vehículos medidos | 3430 | 3430 |
| Atendidos | 3354 | 3219 |
| No atendidos | 76 | 211 |
| Demora media | 49,82 s | 140,78 s |
| Espera media | 34,47 s | 60,85 s |
| Detenciones medias | 0,828 | 1,364 |

Webster conserva una demora menor en esta prueba, pero concentra más cola en el
acceso Este (`11,60` vehículos de media y `61` de máximo). Mamdani reduce esa
cola (`8,53` y `57`), pero transfiere la congestión principalmente al acceso
Norte (`29,66` de media frente a `6,52` en Webster). Por lo tanto, la versión
actual de Mamdani detecta el problema y actúa sobre él, pero su redistribución
de verdes es demasiado agresiva: mejora el acceso bloqueado a costa de
perjudicar la operación global.

Los resultados quedan separados en:

- `sumo_simulation/output/mamdani_incidents/`
- `sumo_simulation/output/webster_incidents/`
