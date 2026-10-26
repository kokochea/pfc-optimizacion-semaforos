# Preguntas para CIEMSA

Reunión: 27/10/2026, 09:30. Ordenadas por prioridad. Cada pregunta indica **por qué importa**
y **qué supusimos mientras tanto** (detalle en [SUPUESTOS_Y_DECISIONES.md](SUPUESTOS_Y_DECISIONES.md)).

---

## 1. ¿A dónde va el tiempo que sobra cuando una etapa termina antes de su máximo? (la más importante)

**Contexto.** El Plan 5 tiene ciclo de 150 s y cuatro etapas con verde mínimo y máximo
(Tabla 1-8): S1 recto Ruta 20–50 s, S2 giros 9–21 s, S3 Horneros N-S 10–30 s, S4 Horneros S-N 9–30 s,
más 19 s de amarillos y rojos. Si todas las etapas usan su máximo: 50 + 21 + 30 + 30 + 19 = 150 s.

Pero el cruce es **actuado**: si en S3 no llegan autos, el controlador puede terminar el verde antes
(por ejemplo a los 12 s en vez de 30 s). Quedan 18 s "libres". Y el plan está **coordinado** con
otros cruces (desfase 60 s), lo que normalmente obliga a mantener el ciclo fijo en 150 s.

**Preguntas concretas:**
1. Cuando S2, S3 o S4 terminan antes de su máximo, ¿el tiempo sobrante **se le da a S1** (la Ruta,
   fase coordinada), o el ciclo se acorta, o las etapas igual duran su máximo?
2. El documento dice "S3/S4 pasivo hasta fin de etapa = 30". ¿Significa que S3 y S4 **duran siempre
   30 s** (por los peatones PO/PE), aunque no haya autos?
3. El verde máximo de S1 (50 s), ¿se aplica también cuando recibe tiempo sobrante, o con
   coordinación S1 puede superar los 50 s?
4. ¿El ciclo se mantiene siempre en 150 s?

**Por qué importa.** En nuestro modelo el resultado cambia muchísimo según la respuesta
(demanda de las 13 h, una corrida):

| Supuesto | Ciclo | Resultado |
|---|---|---|
| El controlador acorta etapas y el ciclo se achica (actuado "libre" de SUMO) | ~113 s | Funciona: espera media ~34 s |
| Todas las etapas siempre en su valor nominal (equivale a tiempos fijos) | 150 s | **Colapsa**: la Ruta recibe 50 s de 150, no le alcanza; 371 vehículos no llegan a entrar en la hora |

Con 1450 veh/h por sentido en el recto de la Ruta (2 carriles, 17–24 % de pesados), 50 s de verde
cada 150 s no alcanzan en el modelo. Si en la calle funciona, es porque la Ruta recibe más verde
(tiempo sobrante) o porque el flujo de saturación real es mayor que el del modelo (pregunta 2).

**Mientras tanto suponemos:** ciclo fijo de 150 s; S2, S3 y S4 terminan antes si no hay autos
(sin bajar del mínimo); el sobrante va a S1. Mostramos también los otros dos supuestos como sensibilidad.

---

## 2. Flujo de saturación y equivalencia de pesados

- ¿Qué **flujo de saturación** (veh/h/carril o UVE/h/carril) usan para diseñar? ¿Lo midieron en
  este cruce?
- ¿Qué **factores de equivalencia** usan para pesados (camión = 2 autos, ómnibus = ?, moto = ?)?
- ¿Usan el **PHF** (factor de hora pico) al diseñar? ¿Para qué sirve en sus planillas (la tabla de la
  derecha del Excel lo calcula)?

**Por qué importa:** Webster lo necesita para calcular ciclo y repartos.
**Mientras tanto:** medimos el flujo de saturación en el propio modelo SUMO y lo contrastamos
con el HCM (1900 UVE/h/carril, pesado = 2,0).

## 3. Cómo se calculó el Plan 5

- ¿Cómo calcularon el Plan 5 (Webster, software tipo TRANSYT/Synchro, experiencia)?
- ¿El ciclo de 150 s lo impone la **coordinación del corredor**? ¿Hay margen para cambiarlo en este cruce?

**Por qué importa:** si el ciclo lo fija la coordinación, la optimización aplicable mañana es
la de **repartos con ciclo 150** (escenario B); el ciclo libre (C) es un techo teórico.

## 4. Detectores y registros

- ¿Qué detectores tiene el cruce (espiras, cámaras, radar)? ¿En qué carriles y a qué distancia de la línea de pare?
- ¿El controlador guarda **registros de duración real de cada verde**? Servirían para validar el modelo.

## 5. Datos para validar el modelo

- ¿Tienen mediciones de **longitud de cola** o **tiempos de viaje** en el cruce?
- ¿Hay conteos más recientes u otros días? El actual es de un solo viernes (1/3/2024).

## 6. Incidentes

- ¿Qué hacen hoy ante un choque u obra que cierra un carril: cambio de plan manual, automático, nada?
- ¿Con qué frecuencia pasa? (Motiva el control difuso ciclo a ciclo que proponemos como siguiente etapa.)

## 7. Geometría (confirmar con la foto o en sitio)

- Acceso desde Montevideo (oeste): ¿tiene **dos carriles de giro a la izquierda** hacia Horneros norte?
  En el modelo tiene 4 carriles: derecha+recto, recto, izquierda, izquierda.
- Horneros norte: ¿hay **carril exclusivo de giro a la derecha** (hacia Montevideo)? En el modelo el
  carril derecho es compartido recto + derecha.
- Horneros sur: ¿un solo carril de acceso? ¿Qué pasa con la calle auxiliar / Líber Falco (no tenemos conteo)?
- Velocidades: el modelo tiene 50 km/h en el acceso oeste y 75 km/h en el este. ¿Son correctas?

## 8. Planilla de conteo

- La tabla de la derecha del Excel usa otra numeración de maniobras (7, 4, 14, 3, 8, 18, 1, 6, 16, 5, 2, 12).
  ¿A qué corresponde?
- "Pesados" = ómnibus + T1 + T2 y "Livianos" = motos + autos: ¿confirmado?

## 9. Video

- ¿Podemos acceder a video de las cámaras de este cruce (aunque sean 15 min) para correr el aforo
  automático sobre la intersección real y compararlo con un conteo manual?

