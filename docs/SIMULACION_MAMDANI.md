# Simulación del controlador Mamdani

Implementación de [DISENO_MAMDANI.md](./DISENO_MAMDANI.md) sobre la red, la demanda, la ventana de
medición (900 s de calentamiento + 3600 s) y las semillas del banco de experimentos. La versión
actual es la 2; la versión 1 se conserva al final como referencia (escenario `B_mamdani_v0`).

## Versión 2 (actual): Mamdani integrado al banco de experimentos

El controlador se movió a `sumo_simulation/controllers/mamdani.py` (`MamdaniSplits`) y el
incidente a `sumo_simulation/incidents.py`. Ambos se usan desde `run.py` / `experiments.py`, así
que Mamdani se compara con 10 semillas contra todas las bases, igual que Webster.

```bash
python3 sumo_simulation/run.py --escenario B_mamdani --incidente carril_E --seed 1
python3 sumo_simulation/experiments.py --seeds 10 --escenarios mamdani
python3 sumo_simulation/experiments.py --seeds 10 --escenarios mamdani --incidente carril_E
```

### Por qué la versión 1 no mejoraba

1. **Ajustes acumulativos.** Usaba `G(k+1) = G(k) + ΔG` en lugar de `G_Webster + ΔG`. Las etapas
   sin cola bajaban 10 s por ciclo hasta el mínimo y quedaban ahí: sin incidente la demora media
   pasaba de 47 s (Webster) a **122 s**, con Horneros Norte en 570 s.
2. **"Cola residual" mal medida.** Tomaba la cola máxima *durante* el verde (la que se acumuló en
   el rojo) sumada en todo el acceso, no la que queda al terminar el verde por carril.
3. **Normalización todo-o-nada.** El sobrante iba entero a una etapa y los recortes vaciaban
   primero a la menos cargada.
4. **Incidente no reproducible.** El vehículo `f06_E_a_N_00.10` no existe con los ids actuales de
   la demanda; el código elegía otro "por cercanía", distinto según el controlador. En la corrida
   original el bloqueo casi no afectaba (Webster 49,8 s vs 47 s sin incidente).

### Cambios de la versión 2

- Verde objetivo anclado al plan base (`G_base + ΔG*`), con suavizado `G ← G + 0,5 (objetivo − G)`
  y rango `[−10, +20] s` respecto de la base.
- **Cola residual** al fin del verde, por carril (carril crítico de la etapa), contando vehículos
  a menos de 5 m/s dentro de 150 m de la línea de pare (lo que ve una cámara). Con el carril
  bloqueado el cuello de botella pasa a ser la incorporación en el punto del incidente: la cola
  avanza a paso de hombre y no aparece si solo se cuentan vehículos detenidos en 100 m.
- **Grado de saturación** del carril crítico (cruces en el verde / cruces posibles a flujo de
  saturación) en lugar de una "ocupación" arbitraria. En etapas actuadas se mide contra el tope
  asignado: si cortan por hueco, el tope está ocioso y se puede ceder a la Ruta.
- Normalización proporcional: los segundos salen de las etapas con verde ocioso y van a las más
  saturadas.
- Solo usa datos medibles en calle; no sabe dónde está el incidente.
- Incidente reproducible: vehículo propio, siempre en `EW_start_0` a 40 m de la línea, 1800–3000 s.

Controles: `A_traci` y `B_traci` (el mismo ejecutor con Mamdani apagado) dan exactamente lo mismo
que `A` y `B`.

### Resultados (10 semillas, demora media de la hora medida, s/veh)

| Escenario | Sin incidente | Con incidente (`carril_E`) |
| --- | ---: | ---: |
| A — Plan 5 coordinado-actuado | 43,1 ± 1,0 | 258,2 ± 14,7 |
| **A + Mamdani** | **42,4 ± 0,9** (−1,6 %\*) | **248,9 ± 19,2** (−3,6 %\*) |
| B — Webster 150 s fijo | 47,1 ± 1,8 | 306,0 ± 21,3 |
| **B + Mamdani v2** | **45,7 ± 1,0** (−3,0 %\*) | **250,8 ± 18,3** (−18,0 %\*) |
| B + Mamdani v1 (versión anterior) | 122,3 ± 16,1 | 292,4 ± 20,2 |
| C_act — Webster 129 s + actuado | 41,2 ± 1,7 | 270,4 ± 18,3 |

\* diferencia significativa al 95 % (t pareada contra su base).

Lectura:
- Mamdani v2 mejora a su base **con y sin incidente**, en las dos bases. Sobre Webster fijo la
  mejora con incidente es grande (−55 s/veh); sobre el Plan 5 actuado es menor, porque el actuado
  ya devuelve a la Ruta el verde que no usan las calles laterales.
- Con incidente, `A + Mamdani` es el mejor escenario de los probados (`C_act`, el mejor sin
  incidente, queda 21,5 s/veh peor).
- El costo: sobre Webster, Mamdani recorta S4 (Horneros sur, ~85 veh/h) a su mínimo; la demora de
  ese acceso sube de 90 a 118 s (sin incidente) y a 141 s (con incidente). Sobre el actuado no pasa.
- Aun con Mamdani, el incidente lleva la demora de ~43 s a ~250 s: con 1.450 veh/h en un solo
  carril libre el acceso Este queda sobresaturado y la cola llega al final de la red. El semáforo
  mitiga, pero no puede devolver la capacidad perdida.

---

## Versión 1 (histórica): simulación independiente (`run_mamdani.py`)

Primera implementación. Se mantiene para reproducir la comparación v1 vs v2; los motivos por los
que no mejoraba están en la sección anterior.

Esta simulación implementa el diseño de [DISENO_MAMDANI.md](./DISENO_MAMDANI.md) en un archivo separado de Webster. No modifica `run.py`, `scenarios.py`, los planes Webster ni la demanda existente.

### Qué se reutiliza

- La misma red `sumo_simulation/network/osm.net.xml`.
- La misma demanda `sumo_simulation/demand/routes.rou.xml`, generada a partir del aforo de CIEMSA.
- La misma ventana: 900 s de calentamiento y 3600 s medidos.
- La misma semilla para permitir comparaciones contra Webster.
- El ciclo Webster de 150 s y sus verdes iniciales `S1/S2/S3/S4 = 76/17/26/12`.

### Qué cambia

El archivo `sumo_simulation/run_mamdani.py` controla directamente `RIB_Horneros` por TraCI. Al terminar cada ciclo:

1. mide la cola residual y la ocupación de las etapas;
2. aplica las nueve reglas Mamdani definidas en el diseño;
3. defuzzifica el ajuste de verde por centroide;
4. respeta los mínimos `20/9/10/9` s;
5. normaliza los verdes para conservar el ciclo fijo de 150 s.

Además, entre 1800 s y 3000 s selecciona un vehículo que ya pertenece a la demanda y circula por el acceso este. Lo detiene en el carril `EW_start_0`, aproximadamente 40 m antes de la línea de pare. Ese vehículo se excluye de las métricas de demanda por ser el vehículo de incidente; no se agrega ningún viaje nuevo, por lo que la demanda restante conserva la misma corrida que Webster.

### Ejecución sin ventana

Desde la raíz del repositorio:

```powershell
python sumo_simulation/run_mamdani.py --seed 1
```

Los resultados quedan separados en `sumo_simulation/output/mamdani_incidents/`.

### Ejecución visual en SUMO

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

### Archivos de salida

- `mamdani_s<semilla>_metrics.json`: métricas, historial de verdes, mediciones difusas e incidente.
- `mamdani_s<semilla>_tripinfo.xml`: salida de viajes de SUMO.

El historial `controller.cycle_history` permite comprobar en qué ciclo apareció la cola severa y qué segundos se transfirieron a cada etapa.

### Comparación con Webster bajo el mismo incidente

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
