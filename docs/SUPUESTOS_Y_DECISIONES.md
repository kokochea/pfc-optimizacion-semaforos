# Supuestos, Decisiones de Modelado y Validación

Este documento registra **todo lo que se asumió o decidió** en el modelo de simulación SUMO y en la optimización mediante el método de **Webster**, el **porqué** de cada decisión y **qué dato real de CIEMSA** permitiría refinarlo. Está pensado para leerse de forma autónoma sin depender de conversaciones previas.

---

## 1. Alcance e intersección modelada

- **Intersección:** Ruta Interbalnearia (Gral. Líber Seregni) y Camino de los Horneros (`RIB_Horneros`).
- **Horario de estudio:** **13:00 a 14:00 hs** (conteo manual de CIEMSA del viernes 01/03/2024, 3.500 veh/h en total).
- **Plan semafórico vigente:** **Plan 5 de CIEMSA** (documento *Detalle de Funcionamiento Ruta IB / Cno. Horneros*, CSIT–MTOP, julio 2025), que rige lunes a viernes de 07:00 a 16:30 y fines de semana de 07:30 a 21:00, con ciclo nominal de **150 s**.
- **Aislamiento del cruce:** El Plan 5 real está coordinado con otras intersecciones del corredor (offset de 60 s). Como el alcance del proyecto se enfoca en esta intersección y sólo se dispone de datos de aforo para este nodo, se modela la intersección aislada pero **evaluando explícitamente la restricción de ciclo fijo de 150 s** para no romper la onda verde arterial (Escenario B).

---

## 2. Cómo se modela el Plan 5 actual (el hallazgo central)

El documento de CIEMSA define para el Plan 5 un ciclo de 150 s con 4 etapas vehiculares (`S1` a `S4`), 19 s de entreverdes (amarillos + rojos integrales) y verdes mínimos y máximos por etapa (Tabla 1-8):

| Etapa | Movimiento principal | Grupos | Verde mín (s) | Verde máx / nominal (s) | Entreverde (s) |
|---|---|---|---:|---:|---:|
| **S1** | Recto Ruta Interbalnearia (ambos sentidos) | G1, G2 | 20 | 50 | 4 + 1 = 5 |
| **S2** | Giros izquierda Ruta + derechas Horneros | G3, G4, G7, G8 | 9 | 21 | 3 + 1 = 4 |
| **S3** | Horneros desde el Norte (N→S, N→E, N→O) | G5, G7 | 10 | 30 | 3 + 2 = 5 |
| **S4** | Horneros desde el Sur (S→N, S→O, S→E) | G6, G8 | 9 | 30 | 3 + 2 = 5 |
| **Total** | | | **48** | **131** | **19** (Ciclo = 150 s) |

### ¿Por qué hay tres variantes posibles del escenario base?
La suma de los verdes máximos más los entreverdes da exactamente 150 s (`50 + 21 + 30 + 30 + 19 = 150`). Sin embargo, a las 13:00 hs la Ruta Interbalnearia trae ~1.450 veh/h del Este (`EW_start`, 17 % pesados) y ~1.090 veh/h del Oeste (`E1`, 24 % pesados) sobre 2 carriles rectos por sentido. Con solo 50 s de verde cada 150 s (relación $g/C = 0{,}33$), **50 s no alcanzan para descargar la Ruta** ($v/c > 1{,}05$).

El documento no especifica qué hace el controlador cuando las fases secundarias (`S2`, `S3`, `S4`) cortan antes de su máximo por falta de vehículos (*gap-out*). Por rigor de ingeniería se modelaron las **tres interpretaciones posibles**:

1. **`A_fijo` (Plan 5 a tiempos fijos nominales `50/21/30/30`):** Todas las fases duran su máximo nominal sin actuación. **Resultado:** la Ruta se sobresatura (demora > 500 s/veh, LOS F). Sirve como línea de base estricta de tiempos fijos para comparar de igual a igual contra Webster a tiempos fijos.
2. **`A_pasivo` (Coordinado 150 s, `S3` y `S4` fijos en 30 s por peatones):** El documento anota en `S3` y `S4` *"pasivo hasta fin de etapa = 30"* (compensando los cruces peatonales PO/PE). Si `S3` y `S4` duran siempre 30 s y sólo `S2` cede su sobrante a `S1`, la Ruta recibe ~55 s de verde y sigue saturándose en el acceso Este (demora ~320 s/veh, LOS F).
3. **`A` (Coordinado-actuado 150 s con retorno de sobrante a `S1` — Base principal):** Es el funcionamiento estándar de un controlador coordinado semi-actuado: el ciclo se mantiene clavado en 150 s, `S2`, `S3` y `S4` cortan por hueco entre vehículos (*gap = 3 s* tras cumplir su verde mínimo) y **todo el tiempo no utilizado vuelve a la fase coordinada principal (`S1`, Ruta)**. En simulación esto le otorga a `S1` un promedio de ~81 s de verde y el cruce opera en **LOS D (~44 s/veh)**.
4. **`A_sumo` (Actuado libre sin coordinación):** Todas las etapas cortan por hueco y el ciclo se acorta (promedia ~113 s). Ignora la coordinación arterial.

> **Qué preguntarle a CIEMSA:** cuál de las tres lógicas (`A`, `A_pasivo` o `A_sumo`) tiene programada el controlador en calle (ver [PREGUNTAS_CIEMSA.md](PREGUNTAS_CIEMSA.md), pregunta 1).

---

## 3. Demanda, llegadas aleatorias (Poisson) y calentamiento (*warm-up*)

- **Llegadas Poisson (`period="exp(λ)"`):** En lugar de insertar vehículos a intervalos deterministas exactos, los tiempos entre arribos siguen una distribución exponencial para cada bloque de 15 minutos y cada maniobra. Esto reproduce la aleatoriedad real del tránsito (formación de pelotones y rachas que ponen a prueba las colas).
- **Composición vehicular por maniobra:** Se respeta la proporción exacta de `moto`, `auto`, `bus`, `camion_liviano` (T1) y `camion_pesado` (T2) medida en cada una de las 12 maniobras (por ejemplo, la maniobra 2 tiene 23,6 % de pesados y la maniobra 6 tiene 2,1 %).
- **Calentamiento (*warm-up*) de 15 min (900 s):** Si la simulación arranca con la red vacía en $t = 0$, los primeros ciclos tienen demoras artificialmente bajas. Siguiendo las guías de la FHWA (*Traffic Analysis Toolbox Vol. III*), se simulan 900 s previos repitiendo la tasa de flujo del primer bloque (`13:00–13:15`), **se descartan todas las métricas de los vehículos del calentamiento**, y se mide únicamente sobre los vehículos programados en la ventana de 1 hora (`900 s` a `4500 s`), dejando correr el modelo al final hasta vaciar la red para no truncar viajes demorados.
- **Réplicas y Números Aleatorios Comunes (CRN):** Cada escenario se corre con las **mismas 10 semillas (`--seed 1..10`)**, reportando media $\pm$ intervalo de confianza del 95 % ($t_{9;0,975} = 2{,}262$) y pruebas *t* pareadas semilla a semilla. El tamaño de muestra requerido por la fórmula de la FHWA para un error relativo $< 10\,\%$ con 95 % de confianza se cumple con holgura ($N_{\text{req}} \le 3$ réplicas en los escenarios no colapsados).

---

## 4. Flujo de saturación, equivalencias (UVE) y pérdida de arranque

Para que el método de Webster optimice sobre la misma física que ejecuta el simulador, **se midió el flujo de saturación directamente en SUMO** (`sumo_simulation/tools/medir_saturacion.py`) mediante experimentos de cola continua, descartando los primeros 4 vehículos de cada verde (protocolo HCM):

| Parámetro | Valor HCM (referencia bibliográfica) | Valor medido en nuestro modelo SUMO | Decisión adoptada |
|---|---|---|---|
| Flujo de saturación base (recto, autos) | 1.900 UVE/h/carril | **1.933** (O→E) a **2.078** (E→O) UVE/h/carril | Usar el valor medido por maniobra en SUMO (`plans/saturacion.json`) |
| Giro izquierdo exclusivo | $\approx 1.805$ UVE/h/carril ($\times 0{,}95$) | **1.875 – 1.905** UVE/h/carril | Medido en SUMO |
| Equivalencia camión pesado ($E_T$) | $2{,}0$ UVE | **$1{,}37$ UVE** (bus $1{,}31$, liviano $1{,}12$, moto $0{,}92$) | Usar las equivalencias medidas en SUMO para coherencia interna; consultar a CIEMSA su tabla local |
| Pérdida neta de arranque por etapa ($\ell_s - e$) | $2{,}0\text{ s}$ por fase | **$2{,}0\text{ s}$** por etapa | Sumar $4 \times 2 = 8\text{ s}$ de pérdida de arranque a los $19\text{ s}$ de entreverdes ($L_{\text{ef}} = 27\text{ s}$) y convertir verde efectivo a verde mostrado: $G_i = g_{e,i} + 2\text{ s}$ |

### Particularidad geométrica del acceso Sur (`SN_start -> SN_mid`)
En la red vial, el acceso Sur de Camino de los Horneros llega por un **único carril** donde conviven los movimientos `G6` (izquierda M10 + recto M11, 76 veh/h) y `G8` (derecha M12, 9 veh/h). Aunque el plan semafórico habilita a `G8` durante `S2`, basta que el primer vehículo de la cola sea de `G6` (89 % de probabilidad) para bloquear el carril hasta `S4`. Por lo tanto, en `core_logic/webster.py` la etapa `S4` se dimensiona para descargar la totalidad del acceso Sur (`G6` incluye M10, M11 y M12).

---

## 5. Factor de Hora Pico (PHF): análisis costo-beneficio

A las 13:00 hs los volúmenes totales de los cuatro bloques de 15 min son `875`, `883`, `901` y `841` veh, lo que arroja un $\text{PHF} = \frac{3500}{4 \times 901} = \mathbf{0{,}971}$ (flujo muy uniforme durante toda la hora).
- **Diseño principal (`B`, `C`, `C_act`):** Se dimensiona Webster con el flujo de diseño $q_{\text{diseño}} = V / \text{PHF}_{\text{intersección}}$ (+3,0 % sobre el promedio horario) para cubrir el cuarto de hora pico (`13:30–13:45`) sin colas residuales. Resulta en un ciclo óptimo **$C_0 = 129\text{ s}$** con verdes **`63 / 15 / 22 / 10 s`** ($Y = 0{,}646$, grado de saturación máximo $X = 0{,}82$).
- **Análisis de sensibilidad (`C_horario`):** Dimensionando con el volumen horario sin PHF, el ciclo óptimo baja a **$122\text{ s}$** (`59 / 14 / 21 / 9 s`, $Y = 0{,}627$). Ambos se corren contra la misma demanda real en bloques de 15 min para mostrar la diferencia en resultados.

---

## 6. Definición de métricas reportadas

Todas las métricas se calculan exclusivamente sobre los vehículos cuya inserción programada cae en la hora medida (`900 s <= t < 4500 s`):
- **Demora media por vehículo (s/veh):** `timeLoss + departDelay` de SUMO (tiempo perdido por debajo de la velocidad deseada más la espera para ingresar al borde de entrada si la cola llega al extremo de la red). Es el indicador directo de la demora de control.
- **Nivel de Servicio (LOS):** Escala HCM para intersecciones semaforizadas según demora media: **A** ($\le 10\text{ s}$), **B** ($10\text{–}20\text{ s}$), **C** ($20\text{–}35\text{ s}$), **D** ($35\text{–}55\text{ s}$), **E** ($55\text{–}80\text{ s}$), **F** ($> 80\text{ s}$).
- **Cola media y máxima (veh y m):** Cantidad de vehículos detenidos ($v < 0{,}1\text{ m/s}$) por acceso en cada segundo y longitud máxima de la fila por carril.
- **Detenciones por vehículo:** Promedio de `waitingCount` por viaje completado.
- **Emisiones de $\text{CO}_2$ (kg) y Combustible (L):** Calculadas segundo a segundo por el modelo HBEFA3 integrado en SUMO (conversión gravimétrica a litros con densidad media de $800\text{ g/L}$).
- **Estadístico GEH de validación:** $\text{GEH} = \sqrt{\frac{2(M - C)^2}{M + C}}$ por maniobra entre el caudal medio simulado $M$ y el conteo manual de CIEMSA $C$. Criterio internacional (DMRB / FHWA): $\text{GEH} < 5$ en al menos el 85 % de los movimientos. En nuestros escenarios operativos se cumple en el **100 % de las 12 maniobras ($\text{GEH}_{\text{máx}} < 1{,}0$)**.

