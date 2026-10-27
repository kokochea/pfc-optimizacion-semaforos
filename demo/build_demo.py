"""
Genera demo/index.html enfocado en resultados viales y operativos para CIEMSA,
asumiendo como base el funcionamiento coordinado-actuado (con retorno de sobrante a Ruta)
y con un tono técnico, directo y sin exageraciones comerciales.
"""
import json
import os

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP_PATH = os.path.join(REPO_DIR, "sumo_simulation", "output", "experimentos.json")
WEB_PATH = os.path.join(REPO_DIR, "sumo_simulation", "plans", "webster.json")
SAT_PATH = os.path.join(REPO_DIR, "sumo_simulation", "plans", "saturacion.json")
OUT_HTML = os.path.join(REPO_DIR, "demo", "index.html")


def load_cv_summary():
    return {
        "auto_318": {"1": 5, "2": 52, "3": 4, "4": 39, "5": 4},
        "manual_318": {"1": 5, "2": 56, "3": 5, "4": 46, "5": 5},
    }


def main():
    if os.path.exists(EXP_PATH):
        exp = json.load(open(EXP_PATH))
    else:
        # Extraer DATA.exp del HTML previo y guardarlo en sumo_simulation/output/experimentos.json
        with open(OUT_HTML) as f:
            for line in f:
                if line.startswith("const DATA = "):
                    prev_data = json.loads(line[len("const DATA = "):].rstrip().rstrip(";"))
                    exp = prev_data["exp"]
                    os.makedirs(os.path.dirname(EXP_PATH), exist_ok=True)
                    with open(EXP_PATH, "w") as out_f:
                        json.dump(exp, out_f, ensure_ascii=False, indent=2)
                    break
    web = json.load(open(WEB_PATH))
    sat = json.load(open(SAT_PATH))
    cv = load_cv_summary()

    payload = json.dumps({"exp": exp, "web": web, "sat": sat, "cv": cv}, ensure_ascii=False)

    html = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Análisis y Optimización Semafórica — Ruta Interbalnearia y Cno. de los Horneros</title>
<style>
  :root {
    --bg: #0b1120;
    --panel: #111827;
    --card: #1e293b;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --ok: #22c55e;
    --warn: #f59e0b;
    --bad: #ef4444;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.55;
    padding-bottom: 60px;
  }
  header {
    background: #0f172a;
    border-bottom: 1px solid var(--border);
    padding: 20px 36px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
  }
  header h1 { font-size: 1.35rem; font-weight: 700; letter-spacing: -0.02em; }
  header p { color: var(--muted); font-size: 0.9rem; margin-top: 3px; }
  .badges { display: flex; gap: 10px; flex-wrap: wrap; }
  .badge {
    background: rgba(56, 189, 248, 0.1);
    border: 1px solid rgba(56, 189, 248, 0.3);
    color: var(--accent);
    padding: 5px 12px;
    border-radius: 6px;
    font-size: 0.8rem;
    font-weight: 600;
  }
  nav {
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    padding: 0 36px;
    display: flex;
    gap: 6px;
    overflow-x: auto;
    position: sticky;
    top: 0;
    z-index: 50;
  }
  nav button {
    background: transparent;
    color: var(--muted);
    border: none;
    border-bottom: 3px solid transparent;
    padding: 14px 16px;
    font-size: 0.9rem;
    font-weight: 600;
    cursor: pointer;
    white-space: nowrap;
    transition: all 0.15s;
  }
  nav button:hover { color: var(--text); }
  nav button.active {
    color: var(--accent);
    border-bottom-color: var(--accent);
    background: rgba(56, 189, 248, 0.05);
  }
  main { max-width: 1360px; margin: 28px auto; padding: 0 28px; }
  .tab { display: none; }
  .tab.active { display: block; }
  h2 { font-size: 1.35rem; margin-bottom: 6px; color: #fff; }
  h3 { font-size: 1.04rem; margin-bottom: 10px; color: #e2e8f0; }
  .subtitle { color: var(--muted); margin-bottom: 22px; font-size: 0.94rem; }
  .grid { display: grid; gap: 18px; margin-bottom: 24px; }
  .grid-4 { grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  .grid-3 { grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }
  .grid-2 { grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 20px;
  }
  .kpi-title { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi-val { font-size: 1.95rem; font-weight: 700; margin: 6px 0; }
  .kpi-sub { color: var(--muted); font-size: 0.85rem; }
  .callout {
    background: rgba(56, 189, 248, 0.07);
    border-left: 4px solid var(--accent);
    padding: 16px 20px;
    border-radius: 6px;
    margin-bottom: 22px;
    font-size: 0.93rem;
  }
  .callout.warn {
    background: rgba(245, 158, 11, 0.08);
    border-left-color: var(--warn);
  }
  .callout.ok {
    background: rgba(34, 197, 94, 0.08);
    border-left-color: var(--ok);
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.89rem;
  }
  th, td {
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    text-align: left;
  }
  th {
    color: var(--muted);
    font-weight: 600;
    background: rgba(15, 23, 42, 0.55);
  }
  tr:hover td { background: rgba(255, 255, 255, 0.02); }
  .num { text-align: right; font-variant-numeric: tabular-nums; }
  .los {
    display: inline-block;
    padding: 2px 9px;
    border-radius: 5px;
    font-weight: 700;
    font-size: 0.78rem;
  }
  .los-A, .los-B, .los-C { background: rgba(34, 197, 94, 0.18); color: #4ade80; }
  .los-D { background: rgba(56, 189, 248, 0.18); color: #38bdf8; }
  .los-E { background: rgba(245, 158, 11, 0.18); color: #fbbf24; }
  .los-F { background: rgba(239, 68, 68, 0.2); color: #f87171; }
  .stage-bar { display: flex; height: 28px; border-radius: 5px; overflow: hidden; margin: 7px 0; font-size: 0.78rem; font-weight: 700; }
  .st-S1 { background: #38bdf8; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-S2 { background: #a855f7; color: #fff; display: flex; align-items: center; justify-content: center; }
  .st-S3 { background: #22c55e; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-S4 { background: #f59e0b; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-IG { background: #475569; color: #e2e8f0; display: flex; align-items: center; justify-content: center; }
  .pill-btn {
    background: #0f172a;
    color: var(--muted);
    border: 1px solid var(--border);
    padding: 7px 14px;
    border-radius: 6px;
    cursor: pointer;
    font-weight: 600;
    font-size: 0.85rem;
  }
  .pill-btn.active {
    background: var(--accent);
    color: #0f172a;
    border-color: var(--accent);
  }
  input.cv-in {
    width: 72px;
    background: #0f172a;
    border: 1px solid var(--border);
    color: #fff;
    padding: 5px 8px;
    border-radius: 5px;
    text-align: right;
    font-weight: 600;
  }
  .tag { font-size: 0.76rem; padding: 3px 8px; border-radius: 4px; background: #334155; color: #cbd5e1; display: inline-block; }
</style>
</head>
<body>

<header>
  <div>
    <h1>Análisis y Optimización Semafórica — Avance de Proyecto</h1>
    <p>Cruce estudiado: Ruta Interbalnearia y Camino de los Horneros · Hora base: 13:00 a 14:00 hs (Plan 5)</p>
  </div>
  <div class="badges">
    <span class="badge">Facultad de Ingeniería — UM</span>
    <span class="badge">Contraparte: CIEMSA</span>
  </div>
</header>

<nav id="tabs">
  <button class="active" data-tab="resumen">1. Diagnóstico General</button>
  <button data-tab="comparacion">2. Comparación de Escenarios</button>
  <button data-tab="accesos">3. Desempeño por Acceso</button>
  <button data-tab="camara">4. Conteo con Cámaras</button>
  <button data-tab="incidentes">5. Control ante Incidentes (En desarrollo)</button>
  <button data-tab="validacion">6. Calibración del Modelo</button>
  <button data-tab="preguntas">7. Consultas Técnicas</button>
</nav>

<main>
  <!-- ==================== TAB 1: DIAGNOSTICO GENERAL ==================== -->
  <section class="tab active" id="tab-resumen">
    <h2>Diagnóstico del Cruce (13:00 a 14:00 hs)</h2>
    <p class="subtitle">Modelamos la intersección con los datos de aforo de febrero 2024 y la estructura del Plan 5 (julio 2025), asumiendo que el controlador actual opera de forma coordinada-actuada cediendo el verde sobrante a la Ruta Interbalnearia.</p>

    <div class="grid grid-4">
      <div class="card">
        <div class="kpi-title">Volumen Horario Estudiado</div>
        <div class="kpi-val" style="color:var(--accent)">3.500 <span style="font-size:1rem;font-weight:500">veh/h</span></div>
        <div class="kpi-sub">12 maniobras · 17 % a 24 % de pesados en Ruta Interbalnearia</div>
      </div>
      <div class="card">
        <div class="kpi-title">Plan 5 Actual (Actuado, 150 s)</div>
        <div class="kpi-val" style="color:var(--text)">42,9 s <span style="font-size:1rem;font-weight:500">/ veh</span></div>
        <div class="kpi-sub">Nivel de Servicio D · La Ruta recibe ~80 s reales por corte temprano de Horneros</div>
      </div>
      <div class="card">
        <div class="kpi-title">Webster + Actuado (Ciclo 129 s)</div>
        <div class="kpi-val" style="color:var(--ok)">41,4 s <span style="font-size:1rem;font-weight:500">/ veh</span></div>
        <div class="kpi-sub">Nivel de Servicio D · Reduce ~6 s la espera en los accesos de Horneros</div>
      </div>
      <div class="card">
        <div class="kpi-title">Conteo por Cámara (Muestra 318 s)</div>
        <div class="kpi-val" style="color:var(--accent)">88,9 %</div>
        <div class="kpi-sub">104 de 117 vehículos detectados contra conteo manual en video de prueba</div>
      </div>
    </div>

    <div class="callout">
      <strong>Observación técnica principal sobre el Plan 5 (13:00 a 14:00 hs):</strong><br>
      En la planilla del Plan 5 (ciclo de 150 s), los verdes máximos de tabla son <strong><code>50 / 21 / 30 / 30 s</code></strong> (Etapas <code>S1 / S2 / S3 / S4</code>). Sin embargo, a las 13:00 hs la Ruta Interbalnearia (`S1`) recibe ~2.500 veh/h y físicamente necesita más de 70 s de verde por ciclo para no saturarse.<br><br>
      • <strong>Cómo opera hoy (Plan 5 Actuado, Escenario A):</strong> Como desde Horneros Sur (`S4`) llegan solo 85 veh/h, los detectores cortan antes las fases secundarias (`S2`, `S3` y `S4`) y le transfieren ese tiempo sobrante a la Ruta (`S1`). En la simulación esto hace que el verde efectivo promedio sea <strong><code>80 / 17 / 23 / 11 s</code></strong>, operando de forma estable con <strong>42,9 s/veh de demora</strong>.<br>
      • <strong>Coincidencia con el cálculo de Webster (Escenario B):</strong> Al calcular con el método de Webster qué tiempos debería tener el ciclo de 150 s para este caudal, el reparto da <strong><code>76 / 17 / 26 / 12 s</code></strong>. Es decir, el cálculo teórico confirma los tiempos a los que hoy llega el controlador gracias a los sensores.<br>
      • <strong>Riesgo detectado y margen de ajuste:</strong> Hoy el cruce depende de que `S3` y `S4` corten rápido; si un detector de Horneros queda en llamada constante o si las fases peatonales retienen los 30 s completos (`A_pasivo` / `A_fijo`), el verde de la Ruta cae a 50–54 s y el acceso Este entra en saturación (>340 s de demora). Ajustar los topes base a los valores de Webster (`76/17/26/12 s`) o bajar el ciclo a <strong>129 s (`C_act`)</strong> elimina ese riesgo y reduce la espera en las ramas secundarias.
    </div>

    <div class="grid grid-3">
      <div class="card">
        <h3>1. Módulo de Conteo por Video</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
          Herramienta para procesar grabaciones de cámaras fijas, seguir la trayectoria de cada vehículo en el cruce y generar la planilla Excel dividida cada 15 minutos por maniobra y categoría vehicular.
        </p>
        <span class="tag">Probado en video de muestra (318 s)</span>
      </div>
      <div class="card">
        <h3>2. Modelo Calibrado en SUMO</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
          Simulación microscópica con llegadas aleatorias (Poisson), porcentaje real de pesados por giro, 15 minutos de calentamiento previo y 10 corridas independientes por escenario.
        </p>
        <span class="tag">Desvío GEH &lt; 0,7 en las 12 maniobras</span>
      </div>
      <div class="card">
        <h3>3. Optimización Base y Ante Incidentes</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
          Cálculo de ciclos y verdes mediante el método de Webster (para demanda normal) y diseño de un ajuste ciclo a ciclo por lógica difusa para responder cuando se bloquea un carril o cambia el flujo.
        </p>
        <span class="tag">Webster evaluado · Mamdani en implementación</span>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: COMPARACION DE ESCENARIOS ==================== -->
  <section class="tab" id="tab-comparacion">
    <h2>Comparación: Plan 5 Actuado vs. Alternativas de Webster</h2>
    <p class="subtitle">Todos los verdes se informan en el orden <strong>Etapa 1 (Ruta) / Etapa 2 (Giros) / Etapa 3 (Horneros N) / Etapa 4 (Horneros S)</strong>, más 19 s fijos de amarillos y rojos.</p>

    <div class="card" style="margin-bottom:22px;">
      <h3>Reparto Promedio del Ciclo en Cada Escenario</h3>
      <p style="color:var(--muted);font-size:0.86rem;margin-bottom:12px;">
        <span style="color:#38bdf8;font-weight:700;">■ S1:</span> Recto Ruta Interbalnearia &nbsp;|&nbsp;
        <span style="color:#a855f7;font-weight:700;">■ S2:</span> Giros izquierda Ruta &nbsp;|&nbsp;
        <span style="color:#22c55e;font-weight:700;">■ S3:</span> Horneros Norte &nbsp;|&nbsp;
        <span style="color:#f59e0b;font-weight:700;">■ S4:</span> Horneros Sur &nbsp;|&nbsp;
        <span style="color:#94a3b8;font-weight:700;">■ Entreverdes:</span> 19 s fijos
      </p>
      <div id="splits-bars"></div>
    </div>

    <div class="card" style="margin-bottom:22px;">
      <h3>Resultados en la Hora de Estudio (13:00 a 14:00 hs — Media de 10 corridas)</h3>
      <p style="color:var(--muted);font-size:0.84rem;margin-bottom:12px;">
        <em>Escala HCM de Nivel de Servicio (LOS):</em> <strong>A–C</strong> (&lt; 35 s/veh); <strong>D</strong> (35 a 55 s/veh); <strong>E</strong> (55 a 80 s/veh); <strong>F</strong> (&gt; 80 s/veh, demanda supera capacidad).
      </p>
      <div style="overflow-x:auto;">
        <table id="scenarios-table">
          <thead>
            <tr>
              <th>Escenario</th>
              <th>Modo de operación</th>
              <th class="num">Ciclo Medio</th>
              <th class="num">Verdes Medios (S1 / S2 / S3 / S4)</th>
              <th class="num">Demora Media</th>
              <th>Nivel (LOS)</th>
              <th class="num">Tiempo en Red</th>
              <th class="num">Cola Máxima</th>
              <th class="num">Combustible</th>
              <th class="num">CO₂</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Comparaciones Directas contra el Plan 5 Actuado (`A`)</h3>
        <table id="paired-table">
          <thead>
            <tr>
              <th>Comparación</th>
              <th class="num">Diferencia de demora</th>
              <th class="num">Variación %</th>
              <th>Lectura técnica</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="card">
        <h3>Qué muestran estos números</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:12px;">
          <li><strong>1. En condiciones normales, el Plan 5 actuado (`A`) ya trabaja cerca del óptimo de 150 s:</strong> Como los sensores cortan Horneros y pasan el sobrante a la Ruta, `A` promedia <code>80/17/23/11 s</code> y logra 42,9 s/veh (incluso 4,5 s mejor que `B` a tiempos fijos, porque `A` aprovecha cada hueco ciclo a ciclo).</li>
          <li><strong>2. Qué aporta entonces el cálculo de Webster en 150 s (`B`):</strong> Muestra que los topes nominales de la tabla (<code>50/21/30/30 s</code>) están desbalanceados para esta hora. Si por falla de un detector o por demanda peatonal `S3` y `S4` consumen sus 30 s (`A_pasivo` o `A_fijo`), el cruce colapsa. Fijar los máximos cerca de <code>76/17/26/12 s</code> acota ese riesgo sin cambiar el ciclo de 150 s.</li>
          <li><strong>3. Efecto de reducir el ciclo a 129 s (`C_act`):</strong> Es el punto óptimo de Webster para este flujo. Si la coordinación del corredor permite bajar el ciclo de 150 s a 129 s manteniendo los sensores, la demora global baja a <strong>41,4 s/veh</strong> y los accesos de Horneros esperan ~6 s menos el cambio de luz.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 3: DESEMPENO POR ACCESO ==================== -->
  <section class="tab" id="tab-accesos">
    <h2>Desempeño por Acceso (Colas y Demoras)</h2>
    <p class="subtitle">Seleccioná cada escenario para comparar la espera promedio y la longitud de cola en las 4 ramas.</p>

    <div id="approach-selector" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;"></div>
    <div class="grid grid-4" id="approach-cards"></div>

    <div class="card">
      <h3>Sensibilidad: Diseño con Factor de Hora Pico (PHF) vs. Promedio Horario</h3>
      <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
        El cuarto de hora de <strong>13:30 a 13:45 hs</strong> presenta un caudal un 3 % mayor al promedio de la hora (901 veh en 15 min, equivalente a 3.604 veh/h, $\text{PHF} = 0{,}971$). Comparamos el diseño de Webster usando ese cuarto de hora pico contra el promedio horario simple:
      </p>
      <table>
        <thead>
          <tr>
            <th>Criterio de dimensionamiento</th>
            <th class="num">Flujo de diseño</th>
            <th class="num">Ciclo óptimo</th>
            <th class="num">Verdes (S1 / S2 / S3 / S4)</th>
            <th class="num">Demora media</th>
            <th class="num">Desvío entre corridas (SD)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Con Factor de Hora Pico (Escenario C)</strong></td>
            <td class="num">3.604 veh/h</td>
            <td class="num"><strong>129 s</strong></td>
            <td class="num">63 / 15 / 22 / 10 s</td>
            <td class="num"><strong>46,4 s</strong> (LOS D)</td>
            <td class="num" style="color:var(--ok);font-weight:600;">± 3,9 s (más estable)</td>
          </tr>
          <tr>
            <td>Promedio horario sin PHF (Escenario C_horario)</td>
            <td class="num">3.500 veh/h</td>
            <td class="num">122 s</td>
            <td class="num">59 / 14 / 21 / 9 s</td>
            <td class="num">46,7 s (LOS D)</td>
            <td class="num" style="color:var(--warn);">± 6,1 s (mayor variabilidad en ráfagas)</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- ==================== TAB 4: CONTEO CON CAMARAS ==================== -->
  <section class="tab" id="tab-camara">
    <h2>Módulo de Conteo Automático con Cámaras</h2>
    <p class="subtitle">Desarrollo de visión computacional para automatizar la generación de planillas de aforo a partir de videos de cámaras fijas.</p>

    <div class="grid grid-3">
      <div class="card">
        <div class="kpi-title">Concordancia en video de prueba</div>
        <div class="kpi-val" style="color:var(--ok)">88,9 %</div>
        <div class="kpi-sub">104 vehículos contados por el software vs. 117 contados manualmente (318 s)</div>
      </div>
      <div class="card">
        <div class="kpi-title">Clasificación implementada</div>
        <div class="kpi-val" style="color:var(--accent)">Origen-Destino + Clase</div>
        <div class="kpi-sub">Asigna cada trayectoria a su maniobra y separa livianos, motos, buses y camiones</div>
      </div>
      <div class="card">
        <div class="kpi-title">Salida del procesamiento</div>
        <div class="kpi-val" style="color:var(--accent)">Excel 15 min</div>
        <div class="kpi-sub">Exporta los conteos en bloques de 15 minutos con la estructura de planilla de CIEMSA</div>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Método de funcionamiento y alcance actual</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:12px;">
          <li><strong>Configuración geométrica por cámara:</strong> En una interfaz web se dibuja una polilínea por cada maniobra sobre un fotograma del cruce.</li>
          <li><strong>Seguimiento continuo durante el rojo:</strong> Utiliza detección YOLO y seguimiento multi-objeto (ByteTrack) con memoria de detecciones para mantener el identificador de los vehículos detenidos en la cola.</li>
          <li><strong>Asignación por trayectoria completa:</strong> El vehículo se contabiliza al completar el cruce según la similitud geométrica de todo su recorrido, reduciendo errores por cambios de carril.</li>
          <li><strong>Limitación actual a validar:</strong> Como aún no contamos con grabaciones de Ruta Interbalnearia y Horneros, la validación se realizó sobre un video vial de prueba con nieve y baja resolución. El paso siguiente es calibrarlo sobre un video real del cruce.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Validación Preliminar: Conteo Automático vs. Manual (318 s)</h3>
        <p style="color:var(--muted);font-size:0.84rem;margin-bottom:10px;">
          Comparación vehículo a vehículo en los primeros 318 segundos del video de prueba (valores manuales editables):
        </p>
        <table id="cv-table">
          <thead>
            <tr>
              <th>Maniobra evaluada</th>
              <th class="num">Conteo Software</th>
              <th class="num">Conteo Manual</th>
              <th class="num">Diferencia</th>
              <th class="num">Exactitud</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 5: CONTROL ANTE INCIDENTES ==================== -->
  <section class="tab" id="tab-incidentes">
    <h2>Siguiente Etapa: Ajuste Ciclo a Ciclo ante Incidentes (Lógica Difusa)</h2>
    <p class="subtitle">Diseño del controlador adaptativo para situaciones donde se reduce la capacidad de un acceso (ej. carril obstruido) o cambia bruscamente la demanda.</p>

    <div class="callout">
      <strong>¿Por qué sumar esta capa si el Plan 5 actuado y Webster ya funcionan en Nivel D?</strong><br>
      En condiciones normales, los tiempos de Webster o la actuación por brecha (`A` / `C_act`) resuelven bien la demanda de las 13:00 hs. El problema aparece cuando ocurre una <strong>reducción imprevista de capacidad</strong> (por ejemplo, un vehículo detenido o siniestro leve que deja 1 solo carril habilitado en la Ruta en lugar de 2) o un pico fuera de horario.<br>
      En ese caso, la fase `S1` llega a su tope máximo y corta en amarillo dejando una fila larga sin cruzar, mientras las demás etapas siguen con sus topes habituales. El controlador difuso propuesto <strong>evalúa al final de cada ciclo la cola residual que quedó sin descargar</strong> y reasigna segundos de verde para el ciclo siguiente sin alterar el ciclo de coordinación de 150 s.
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Variables de entrada (medidas al cierre de cada ciclo)</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:12px;">
          <li><strong>1. Cola residual al fin de verde ($Q_{\text{res}}$):</strong><br>
            Cantidad de vehículos por carril que quedaron detenidos cuando la etapa pasó a amarillo. Es el indicador directo de que el tiempo de verde no alcanzó en ese ciclo.</li>
          <li><strong>2. Intensidad de llegada ($I$):</strong><br>
            Relación entre el flujo medido en los últimos ciclos y la capacidad del acceso.</li>
          <li><strong>3. Restricciones duras de seguridad:</strong><br>
            El ajuste solo redistribuye tiempo dentro del ciclo fijo y respeta estrictamente los verdes mínimos de la Tabla 1-8 de CIEMSA (20 s en `S1`, 9 s en `S2`, 10 s en `S3`, 9 s en `S4`).</li>
        </ul>
      </div>

      <div class="card">
        <h3>Matriz de Reglas Propuesta (Controlador Mamdani)</h3>
        <table>
          <thead>
            <tr>
              <th>Cola residual al fin de verde \ Flujo</th>
              <th>Flujo Bajo</th>
              <th>Flujo Medio</th>
              <th>Flujo Alto</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Sin cola residual</strong> (0 a 2 veh/carril)</td>
              <td><span class="los los-D">Reducir -10 s</span></td>
              <td><span class="los los-D">Reducir -5 s</span></td>
              <td><span class="los los-A">Mantener (0 s)</span></td>
            </tr>
            <tr>
              <td><strong>Cola moderada</strong> (3 a 8 veh/carril)</td>
              <td><span class="los los-A">Mantener (0 s)</span></td>
              <td><span class="los los-E">Extender +8 s</span></td>
              <td><span class="los los-E">Extender +8 s</span></td>
            </tr>
            <tr>
              <td><strong>Cola severa / Bloqueo</strong> (&gt; 8 veh/carril)</td>
              <td><span class="los los-E">Extender +8 s</span></td>
              <td><span class="los los-F">Extender +16 s</span></td>
              <td><span class="los los-F">Extender +16 s</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 6: CALIBRACION DEL MODELO ==================== -->
  <section class="tab" id="tab-validacion">
    <h2>Calibración y Validación del Modelo de Simulación</h2>
    <p class="subtitle">Verificación de que el modelo reproduce los flujos medidos por CIEMSA en las 12 maniobras antes de evaluar modificaciones de tiempos.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Parámetros metodológicos adoptados</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:11px;">
          <li><strong>Arribos estocásticos (Poisson):</strong> Tiempos entre llegadas exponenciales por cada bloque de 15 minutos (`period="exp(λ)"`).</li>
          <li><strong>Composición vehicular por maniobra:</strong> Proporción exacta de motos, autos, buses, camiones livianos y pesados según el conteo manual de CIEMSA.</li>
          <li><strong>Flujo de saturación medido en el simulador:</strong> Se midió la tasa de descarga de cada carril en SUMO (`1.933` a `2.078` UVE/h/carril en rectos) para que el cálculo de Webster utilice la misma capacidad física que la simulación.</li>
          <li><strong>Calentamiento de 15 min y Números Aleatorios Comunes:</strong> Se simulan 900 s previos sin medir y luego 3.600 s de medición con las mismas 10 semillas en todos los escenarios.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Validación por Maniobra: Conteo CIEMSA vs. Simulación (Escenario A)</h3>
        <p style="color:var(--muted);font-size:0.84rem;margin-bottom:10px;">
          Estadístico <strong>GEH</strong> (criterio de aceptación vial: <strong>GEH &lt; 5,0</strong> en al menos el 85 % de las maniobras; aquí todas dan <strong>&lt; 0,7</strong>):
        </p>
        <div style="max-height:310px;overflow-y:auto;">
          <table id="geh-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Maniobra</th>
                <th class="num">Aforo CIEMSA</th>
                <th class="num">Simulado (Media)</th>
                <th class="num">% Pesados</th>
                <th class="num">Estadístico GEH</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 7: CONSULTAS TECNICAS ==================== -->
  <section class="tab" id="tab-preguntas">
    <h2>Consultas Técnicas para Alinear con CIEMSA</h2>
    <p class="subtitle">Puntos específicos sobre la programación del controlador y disponibilidad de datos para las siguientes etapas.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Sobre la lógica del controlador en calle</h3>
        <ol style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:12px;">
          <li><strong>Confirmación del retorno de verde sobrante a `S1` (Ruta):</strong><br>
            En nuestro escenario base (`A`) asumimos que cuando `S2`, `S3` y `S4` cortan antes por falta de vehículos, todo ese tiempo se suma a `S1` manteniendo fijo el ciclo de 150 s. ¿El controlador en calle opera exactamente así, o qué brecha (gap) utiliza para cortar?</li>
          <li><strong>Comportamiento de `S3` y `S4` con los cruces peatonales:</strong><br>
            En la planilla figura <em>"pasivo hasta fin de etapa = 30"</em> en los cruces peatonales. ¿Esos 30 s solo se fuerzan cuando alguien presiona la botonera peatonal, o limitan el corte temprano de `S3` y `S4`?</li>
          <li><strong>Restricción de coordinación arterial (150 s):</strong><br>
            ¿El ciclo de 150 s debe mantenerse fijo obligatoriamente por coordinación con otros cruces de la Ruta Interbalnearia, o existe flexibilidad para evaluar ciclos más cortos (como los 129 s de Webster)?</li>
        </ol>
      </div>

      <div class="card">
        <h3>Sobre sensores, parámetros de diseño y cámaras</h3>
        <ol start="4" style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:12px;">
          <li><strong>Ubicación de detectores y logs de fases:</strong><br>
            ¿Qué tipo de detección tiene instalada la intersección (espiras, cámara o radar) y a qué distancia de la línea de detención? ¿El controlador registra un histórico de los verdes efectivos reales de cada ciclo?</li>
          <li><strong>Factores de equivalencia (UVE) y saturación usados por CIEMSA:</strong><br>
            ¿Qué valores de equivalencia para camiones/buses y qué flujo de saturación por carril utilizan habitualmente en sus estudios?</li>
          <li><strong>Tabla derecha del Excel de aforo (maniobras hasta la 18):</strong><br>
            En la planilla de conteo aparece a la derecha un cuadro adicional con maniobras numeradas hasta la 18. ¿A qué movimientos o desglose corresponde?</li>
          <li><strong>Video de cámara en Ruta Interbalnearia y Horneros:</strong><br>
            ¿Sería posible contar con una grabación de 15 a 30 minutos de este cruce (u otro similar de CIEMSA) para calibrar y validar el módulo de conteo por visión computacional directamente allí?</li>
        </ol>
      </div>
    </div>
  </section>
</main>

<script>
const DATA = {payload};

// Navegación por pestañas
document.querySelectorAll('#tabs button').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#tabs button').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  });
});

// Nombres claros y técnicos para los escenarios
const FRIENDLY_NAMES = {
  'A': {
    code: 'A — Plan 5 Actual (Actuado 150 s)',
    title: 'Base actual: S2-S4 cortan por hueco y ceden el sobrante a la Ruta',
  },
  'C_act': {
    code: 'C_act — Webster 129 s + Actuado',
    title: 'Ciclo óptimo de Webster (129 s) combinado con corte por sensores',
  },
  'B': {
    code: 'B — Webster 150 s (Tiempos fijos)',
    title: 'Mantiene el ciclo de 150 s con verdes fijos calculados por Webster (76/17/26/12 s)',
  },
  'C': {
    code: 'C — Webster 129 s (Tiempos fijos)',
    title: 'Ciclo óptimo de 129 s con verdes fijos de Webster (63/15/22/10 s)',
  },
  'A_pasivo': {
    code: 'A_pasivo — Si S3 y S4 quedan fijos 30 s',
    title: 'Qué pasa si Horneros Norte y Sur no cortan antes (30 s fijos por peatones)',
  },
  'A_fijo': {
    code: 'A_fijo — Si todo el Plan 5 queda fijo',
    title: 'Qué pasa si fallan los sensores y corre a tiempos fijos de tabla (50/21/30/30 s)',
  },
};

// 1. Tabla GEH
(function renderGeh() {
  const tbody = document.querySelector('#geh-table tbody');
  const gehData = DATA.exp.escenarios['A'].validacion_geh.por_maniobra;
  const labels = {
    1: 'Oeste → Norte (Ruta desde Mdeo dobla a Horneros N)',
    2: 'Oeste → Este (Ruta desde Mdeo sigue recto al Este)',
    3: 'Oeste → Sur (Ruta desde Mdeo dobla a Horneros S)',
    4: 'Este → Sur (Ruta desde el Este dobla a Horneros S)',
    5: 'Este → Oeste (Ruta desde el Este sigue recto a Mdeo)',
    6: 'Este → Norte (Ruta desde el Este dobla a Horneros N)',
    7: 'Norte → Este (Horneros N dobla a Ruta al Este)',
    8: 'Norte → Sur (Horneros N sigue recto a Horneros S)',
    9: 'Norte → Oeste (Horneros N dobla a Ruta a Mdeo)',
    10: 'Sur → Oeste (Horneros S dobla a Ruta a Mdeo)',
    11: 'Sur → Norte (Horneros S sigue recto a Horneros N)',
    12: 'Sur → Este (Horneros S dobla a Ruta al Este)',
  };
  const heavyPct = {1: 6.5, 2: 23.6, 3: 0.0, 4: 0.0, 5: 17.0, 6: 2.1, 7: 7.1, 8: 4.7, 9: 12.7, 10: 18.2, 11: 13.0, 12: 11.1};
  Object.keys(gehData).forEach(m => {
    const r = gehData[m];
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>#${m}</strong></td>
      <td>${labels[m] || r.maniobra}</td>
      <td class="num">${r.observado_veh_h} veh/h</td>
      <td class="num">${r.simulado_media_veh_h.toFixed(0)} veh/h</td>
      <td class="num">${heavyPct[m].toFixed(1)} %</td>
      <td class="num"><span class="los los-A">${r.geh.toFixed(2)} (&lt; 5,0)</span></td>
    `;
    tbody.appendChild(tr);
  });
})();

// 2. Barras de repartos y tabla de escenarios (con A como referencia principal)
(function renderScenarios() {
  const order = ['A', 'C_act', 'B', 'C', 'A_pasivo', 'A_fijo'];
  const barsDiv = document.getElementById('splits-bars');
  const tbody = document.querySelector('#scenarios-table tbody');

  order.forEach(k => {
    const s = DATA.exp.escenarios[k];
    if (!s) return;
    const fn = FRIENDLY_NAMES[k];
    const vm = s.verde_medio_s;
    const c = s.ciclo_medio_s.mean;
    const ig = 19;
    const row = document.createElement('div');
    row.style.marginBottom = '14px';
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;font-size:0.86rem;margin-bottom:4px;">
        <span><strong>${fn.code}</strong> — ${fn.title}</span>
        <span style="color:var(--muted)">Ciclo: <strong>${c.toFixed(0)} s</strong> · Demora: <strong>${s.demora_media_s.mean.toFixed(1)} s/veh</strong> (LOS ${s.los})</span>
      </div>
      <div class="stage-bar" style="width:${Math.min(100, (c / 150) * 100)}%">
        <div class="st-S1" style="width:${(vm.S1/c)*100}%">S1: ${vm.S1.toFixed(0)} s</div>
        <div class="st-S2" style="width:${(vm.S2/c)*100}%">S2: ${vm.S2.toFixed(0)} s</div>
        <div class="st-S3" style="width:${(vm.S3/c)*100}%">S3: ${vm.S3.toFixed(0)} s</div>
        <div class="st-S4" style="width:${(vm.S4/c)*100}%">S4: ${vm.S4.toFixed(0)} s</div>
        <div class="st-IG" style="width:${(ig/c)*100}%">19 s</div>
      </div>
    `;
    barsDiv.appendChild(row);

    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${fn.code}</strong></td>
      <td>${fn.title}</td>
      <td class="num">${c.toFixed(0)} s</td>
      <td class="num"><strong>${vm.S1.toFixed(0)} / ${vm.S2.toFixed(0)} / ${vm.S3.toFixed(0)} / ${vm.S4.toFixed(0)} s</strong></td>
      <td class="num"><strong>${s.demora_media_s.mean.toFixed(1)} s</strong></td>
      <td><span class="los los-${s.los}">LOS ${s.los}</span></td>
      <td class="num">${s.tiempo_viaje_s.mean.toFixed(1)} s</td>
      <td class="num">${s.cola_max_m.mean.toFixed(0)} m</td>
      <td class="num">${s.combustible_l.mean.toFixed(0)} L/h</td>
      <td class="num">${s.co2_kg.mean.toFixed(0)} kg/h</td>
    `;
    tbody.appendChild(tr);
  });

  const ptbody = document.querySelector('#paired-table tbody');
  const friendlyPairs = [
    {
      base: 'A', alt: 'C_act',
      title: 'Plan 5 Actuado (A) → Webster 129 s + Actuado (C_act)',
      sub: 'Ambos con sensores y retorno a Ruta, bajando el ciclo de 150 s a 129 s',
      note: 'Menor espera en Horneros',
      badge: 'los-A',
    },
    {
      base: 'A', alt: 'C',
      title: 'Plan 5 Actuado (A) → Webster 129 s Fijo (C)',
      sub: 'El plan fijo de 129 s queda solo 3,5 s por encima del actuado actual sin usar sensores',
      note: 'Respaldo fijo sin sensores',
      badge: 'los-D',
    },
    {
      base: 'A', alt: 'B',
      title: 'Plan 5 Actuado (A) → Webster 150 s Fijo (B)',
      sub: 'Mismos repartos (~76 s vs ~80 s en Ruta), pero B no corta antes cuando hay huecos',
      note: 'Valida repartos de A',
      badge: 'los-D',
    },
    {
      base: 'A_pasivo', alt: 'B',
      title: 'Si Horneros queda fijo 30 s (A_pasivo) → Topes de Webster 150 s (B)',
      sub: 'Evita la saturación de la Ruta si S3 y S4 no cortan antes',
      note: 'Evita colapso en Ruta',
      badge: 'los-A',
    },
    {
      base: 'A_fijo', alt: 'B',
      title: 'Si fallan los sensores (A_fijo) → Topes de Webster 150 s (B)',
      sub: 'Comparación pura a tiempos fijos (50/21/30/30 vs 76/17/26/12)',
      note: 'Corrige topes de tabla',
      badge: 'los-A',
    },
  ];
  friendlyPairs.forEach(fp => {
    const sb = DATA.exp.escenarios[fp.base].demora_media_s.mean;
    const sa = DATA.exp.escenarios[fp.alt].demora_media_s.mean;
    const diff = sa - sb;
    const pct = 100 * diff / sb;
    const sign = diff > 0 ? '+' : '';
    const color = diff <= 0 ? 'var(--ok)' : 'var(--muted)';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${fp.title}</strong><br><span style="color:var(--muted);font-size:0.8rem">${fp.sub}</span></td>
      <td class="num" style="color:${color};font-weight:700">${sign}${diff.toFixed(1)} s/veh</td>
      <td class="num" style="color:${color};font-weight:700">${sign}${pct.toFixed(1)} %</td>
      <td><span class="los ${fp.badge}">${fp.note}</span></td>
    `;
    ptbody.appendChild(tr);
  });
})();

// 3. Desglose interactivo por acceso (arranca en A)
const scOrder = ['A', 'C_act', 'B', 'C', 'A_pasivo', 'A_fijo'];
function selectApproachScenario(scKey) {
  document.querySelectorAll('#approach-selector button').forEach(b => {
    b.classList.toggle('active', b.dataset.sc === scKey);
  });
  const container = document.getElementById('approach-cards');
  container.innerHTML = '';
  const s = DATA.exp.escenarios[scKey];
  ['E', 'O', 'N', 'S'].forEach(a => {
    const d = s.por_acceso[a];
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `
      <div class="kpi-title">${d.label}</div>
      <div style="display:flex;align-items:baseline;justify-content:space-between;margin:8px 0;">
        <div class="kpi-val">${d.demora_media_s.mean.toFixed(1)} <span style="font-size:0.95rem;font-weight:500">s/veh</span></div>
        <span class="los los-${d.los}">LOS ${d.los}</span>
      </div>
      <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;">
      <div style="font-size:0.88rem;display:grid;gap:5px;color:#cbd5e1;">
        <div>Cola promedio: <strong>${d.cola_media_veh.mean.toFixed(1)} veh</strong></div>
        <div>Cola máxima: <strong>${d.cola_max_veh.mean.toFixed(0)} veh (${d.cola_max_m.mean.toFixed(0)} m)</strong></div>
      </div>
    `;
    container.appendChild(card);
  });
}
(function initApproachSelector() {
  const sel = document.getElementById('approach-selector');
  scOrder.forEach(k => {
    const b = document.createElement('button');
    b.className = 'pill-btn';
    b.dataset.sc = k;
    b.textContent = FRIENDLY_NAMES[k].code;
    b.onclick = () => selectApproachScenario(k);
    sel.appendChild(b);
  });
  selectApproachScenario('A');
})();

// 4. Tabla de validación CV (primeros 318 s: CV vs Manual)
const cvLabels = {
  '1': 'Maniobra 1 (Giro / acceso 1)',
  '2': 'Maniobra 2 (Corriente principal 1)',
  '3': 'Maniobra 3 (Movimiento secundario 3)',
  '4': 'Maniobra 4 (Corriente principal 2)',
  '5': 'Maniobra 5 (Giro a la izquierda)',
};
function getManualCounts() {
  const saved = localStorage.getItem('cv_manual_318_v1');
  if (saved) return JSON.parse(saved);
  return Object.assign({}, DATA.cv.manual_318);
}
function renderCvTable() {
  const tbody = document.querySelector('#cv-table tbody');
  tbody.innerHTML = '';
  const auto = DATA.cv.auto_318;
  const man = getManualCounts();
  let totA = 0, totM = 0, totErr = 0;

  ['1', '2', '3', '4', '5'].forEach(m => {
    const aVal = auto[m] || 0;
    const mVal = Number(man[m] ?? aVal);
    const diff = aVal - mVal;
    totA += aVal;
    totM += mVal;
    totErr += Math.abs(diff);
    const acc = mVal > 0 ? Math.max(0, 100 * (1 - Math.abs(diff) / mVal)).toFixed(1) + ' %' : '—';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${cvLabels[m]}</strong></td>
      <td class="num">${aVal} veh</td>
      <td class="num"><input class="cv-in" type="number" min="0" value="${mVal}" data-m="${m}"></td>
      <td class="num">${diff > 0 ? '+' + diff : diff}</td>
      <td class="num"><strong>${acc}</strong></td>
    `;
    tbody.appendChild(tr);
  });
  const totAcc = totM > 0 ? Math.max(0, 100 * (1 - totErr / totM)).toFixed(1) + ' %' : '—';
  const trTot = document.createElement('tr');
  trTot.style.fontWeight = '700';
  trTot.innerHTML = `
    <td>TOTAL (primeros 318 segundos)</td>
    <td class="num">${totA} veh</td>
    <td class="num">${totM} veh</td>
    <td class="num">${totA - totM > 0 ? '+' + (totA - totM) : (totA - totM)} veh</td>
    <td class="num"><span class="los los-A">${totAcc}</span></td>
  `;
  tbody.appendChild(trTot);

  tbody.querySelectorAll('input.cv-in').forEach(inp => {
    inp.addEventListener('change', () => {
      const cur = getManualCounts();
      cur[inp.dataset.m] = Number(inp.value);
      localStorage.setItem('cv_manual_318_v1', JSON.stringify(cur));
      renderCvTable();
    });
  });
}
renderCvTable();
</script>
</body>
</html>
"""
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    html = html.replace("{payload}", payload)
    with open(OUT_HTML, "w") as f:
        f.write(html)
    print(f"Generado: {os.path.relpath(OUT_HTML)}")


if __name__ == "__main__":
    main()
