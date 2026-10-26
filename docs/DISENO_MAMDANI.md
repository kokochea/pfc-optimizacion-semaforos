# Diseño del Controlador Difuso Mamdani (Ciclo a Ciclo)

> **Estado:** Diseño arquitectónico y formulación de reglas para la Etapa 2 de `core_logic`. Se presenta en la reunión con CIEMSA como evolución adaptativa sobre la línea base óptima de Webster.

---

## 1. Motivación: ¿por qué agregar lógica difusa sobre Webster?

El método de **Webster** calcula el ciclo $C_0$ y los repartos de verde base $(G_{S1}, G_{S2}, G_{S3}, G_{S4})$ óptimos para la **demanda histórica media** de una franja horaria. Sin embargo, tiene dos limitaciones frente a la operación real en calle:
1. **Eventos no recurrentes (incidentes):** Un choque, vehículo averiado u obra que reduzca 2 carriles a 1 en la Ruta Interbalnearia recorta a la mitad el flujo de saturación de ese acceso ($s$ cae de ~4.000 a ~2.000 UVE/h). Un plan fijo calculado sin saberlo colapsa en minutos.
2. **Fluctuaciones estocásticas o desvíos estacionales:** Cambios por lluvia, salida de eventos o desfase respecto al aforo histórico de 2024.

---

## 2. Decisión de arquitectura: ¿Control segundo a segundo o ciclo a ciclo?

Se eligió **control ciclo a ciclo** sobre los repartos de Webster por tres razones de ingeniería de tránsito:

| Criterio | Segundo a segundo (extensión de fase) | Ciclo a ciclo (ajuste de repartos) — **Elegido** |
|---|---|---|
| **Relación con el controlador actual** | Compite con el corte por hueco (*gap-out*) que ya hacen los controladores actuados de CIEMSA. | **Complementa** al controlador: ajusta los topes/repartos al final de cada ciclo según la saturación real. |
| **Compatibilidad con la coordinación arterial** | Rompe fácilmente el ciclo común de la onda verde (150 s). | **Mantiene el ciclo fijo** (ej. 150 s o 129 s) redistribuyendo segundos desde las etapas holgadas hacia la etapa con incidente. |
| **Tolerancia al ruido de sensores / cámaras CV** | Muy sensible a oclusiones puntuales de un segundo. | Filtra el ruido integrando mediciones a lo largo de todo un ciclo (120–150 s). |

---

## 3. Esquema de funcionamiento en lazo cerrado

Al finalizar cada ciclo $k$, el módulo `core_logic/fuzzy` recibe las mediciones de los accesos (desde detectores en SUMO vía TraCI o desde el módulo de Visión Computacional `cv_module`) y ajusta los verdes del ciclo $k+1$:

```
[ Plan base Webster (G_base) ]
              │
              ▼
┌───────────────────────────┐   Cola residual Q_i(k)    ┌──────────────────────────┐
│ Intersección / Simulación │ ────────────────────────► │ Inferencia Difusa        │
│ SUMO (o Cámara CV)        │   Grado saturación X_i(k) │ Mamdani (al fin ciclo k) │
└───────────────────────────┘                           └────────────┬─────────────┘
              ▲                                                      │
              │         Nuevos verdes G_i(k+1) normalizados          │ ΔG_i
              └──────────────────────────────────────────────────────┘
```

### Variables de entrada (por cada etapa $i \in \{S_1, S_2, S_3, S_4\}$)
1. **Cola residual al fin del verde ($Q_{\text{res}, i}$):** Cantidad de vehículos que quedaron sin poder cruzar cuando el semáforo de la etapa $i$ se puso en amarillo (medida directa de sobresaturación o bloqueo de carril).
   - Conjuntos difusos (funciones de pertenencia trapezoidales/triangulares en veh/carril):
     - `NULA` $[0, 0, 1, 3]$
     - `MODERADA` $[1, 4, 7, 10]$
     - `SEVERA` $[7, 12, \infty, \infty)$
2. **Tasa de ocupación / llegada relativa ($\rho_i$):** Ocupación media de los carriles de la etapa durante el ciclo respecto a su capacidad nominal.
   - Conjuntos difusos: `BAJA` $[0, 0, 0.35, 0.55]$, `MEDIA` $[0.40, 0.60, 0.75, 0.85]$, `ALTA` $[0.75, 0.90, 1.0, 1.0]$.

### Variable de salida (por etapa)
- **Ajuste de verde solicitado ($\Delta G_i \in [-10\text{ s}, +20\text{ s}]$)** respecto al verde base de Webster:
  - `RECORTAR_MUCHO` ($-10\text{ s}$), `RECORTAR` ($-5\text{ s}$), `MANTENER` ($0\text{ s}$), `EXTENDER` ($+8\text{ s}$), `EXTENDER_MUCHO` ($+16\text{ s}$).

### Matriz de reglas de Mamdani (9 reglas por etapa)

| Cola residual $Q_{\text{res}, i}$ \ Ocupación $\rho_i$ | **BAJA** | **MEDIA** | **ALTA** |
|---|---|---|---|
| **NULA** | `RECORTAR_MUCHO` | `RECORTAR` | `MANTENER` |
| **MODERADA** | `MANTENER` | `EXTENDER` | `EXTENDER` |
| **SEVERA** (ej. choque / carril obstruido) | `EXTENDER` | `EXTENDER_MUCHO` | `EXTENDER_MUCHO` |

### Defuzzificación y proyección sobre restricciones de seguridad de CIEMSA
1. Se obtiene $\Delta G_i^*$ por centroide (Mamdani estándar) y el verde tentativo $\tilde{G}_i = G_{\text{Webster}, i} + \Delta G_i^*$.
2. Se acota a los **verdes mínimos de seguridad de CIEMSA** (Tabla 1-8: $20, 9, 10, 9\text{ s}$).
3. Si la intersección opera bajo coordinación arterial (ciclo fijo $C = 150\text{ s}$), se re-normalizan los verdes excedentes para que $\sum_{i=1}^4 G_i = C - L = 131\text{ s}$, transfiriendo automáticamente segundos desde las fases con `Cola NULA` hacia la fase afectada por el incidente.

---

## 4. Escenario de prueba en SUMO (Caso Incidente / Choque)

Para validar cuantitativamente el controlador Mamdani frente a Webster fijo:
- **Perturbación:** Entre $t = 1800\text{ s}$ (minuto 15 de la hora medida) y $t = 3000\text{ s}$ (minuto 35), un vehículo detenido obstruye el carril derecho de la Ruta Interbalnearia desde el Este (`EW_start_0`) a 40 m de la línea de pare, reduciendo la capacidad del acceso más cargado a la mitad.
- **Respuesta esperada:** Mientras el plan fijo mantiene el reparto nominal acumulando una cola de > 200 m, el controlador Mamdani detecta `Cola residual SEVERA` en `S1` al finalizar el primer ciclo del incidente y transfiere verde desde `S2/S3` hacia `S1` hasta disipar la obstrucción.

