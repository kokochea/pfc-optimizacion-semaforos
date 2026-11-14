"""
Genera demo/index.html con lenguaje claro, objetivo y humilde (estudiantes de ingeniería
presentando avances y resultados de simulación a ingenieros de tránsito de CIEMSA).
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
<title>Avance de Proyecto — Ruta Interbalnearia y Cno. de los Horneros</title>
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
    background: linear-gradient(135deg, #0f172a 0%, #172554 100%);
    border-bottom: 1px solid var(--border);
    padding: 20px 36px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
  }
  header h1 { font-size: 1.38rem; font-weight: 700; letter-spacing: -0.02em; }
  header p { color: var(--muted); font-size: 0.92rem; margin-top: 3px; }
  .badges { display: flex; gap: 10px; flex-wrap: wrap; }
  .badge {
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.35);
    color: var(--accent);
    padding: 5px 12px;
    border-radius: 999px;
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
    background: rgba(56, 189, 248, 0.06);
  }
  main { max-width: 1320px; margin: 28px auto; padding: 0 28px; }
  .tab { display: none; }
  .tab.active { display: block; }
  h2 { font-size: 1.35rem; margin-bottom: 6px; color: #fff; }
  h3 { font-size: 1.04rem; margin-bottom: 10px; color: #e2e8f0; }
  .subtitle { color: var(--muted); margin-bottom: 22px; font-size: 0.94rem; }
  .grid { display: grid; gap: 18px; margin-bottom: 24px; }
  .grid-4 { grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); }
  .grid-3 { grid-template-columns: repeat(auto-fit, minmax(310px, 1fr)); }
  .grid-2 { grid-template-columns: repeat(auto-fit, minmax(440px, 1fr)); }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
  }
  .kpi-title { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi-val { font-size: 1.95rem; font-weight: 700; margin: 6px 0; }
  .kpi-sub { color: var(--muted); font-size: 0.85rem; }
  .callout {
    background: rgba(56, 189, 248, 0.08);
    border-left: 4px solid var(--accent);
    padding: 16px 20px;
    border-radius: 8px;
    margin-bottom: 22px;
    font-size: 0.93rem;
  }
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 0.9rem;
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
    padding: 3px 10px;
    border-radius: 6px;
    font-weight: 700;
    font-size: 0.78rem;
  }
  .los-A, .los-B, .los-C { background: rgba(34, 197, 94, 0.18); color: #4ade80; }
  .los-D { background: rgba(56, 189, 248, 0.18); color: #38bdf8; }
  .los-E { background: rgba(245, 158, 11, 0.18); color: #fbbf24; }
  .los-F { background: rgba(239, 68, 68, 0.22); color: #f87171; }
  .stage-bar { display: flex; height: 30px; border-radius: 6px; overflow: hidden; margin: 7px 0; font-size: 0.78rem; font-weight: 700; }
  .st-S1 { background: #38bdf8; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-S2 { background: #a855f7; color: #fff; display: flex; align-items: center; justify-content: center; }
  .st-S3 { background: #22c55e; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-S4 { background: #f59e0b; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-IG { background: #475569; color: #e2e8f0; display: flex; align-items: center; justify-content: center; }
  .pill-btn {
    background: #0f172a;
    color: var(--muted);
    border: 1px solid var(--border);
    padding: 8px 14px;
    border-radius: 8px;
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
    border-radius: 6px;
    text-align: right;
    font-weight: 600;
  }
  .tag { font-size: 0.78rem; padding: 4px 9px; border-radius: 6px; background: #334155; color: #e2e8f0; display: inline-block; }
  .step-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 24px;
    height: 24px;
    border-radius: 50%;
    background: var(--accent);
    color: #0f172a;
    font-weight: 800;
    font-size: 0.8rem;
    margin-right: 8px;
  }
</style>
</head>
<body>

<header>
  <div>
    <h1>Avance de Proyecto Final de Carrera — Simulación y Conteo</h1>
    <p>Caso de estudio: Ruta Interbalnearia y Camino de los Horneros · Datos analizados: 13:00 a 14:00 hs</p>
  </div>
  <div class="badges">
    <span class="badge">Estudiantes FING — UM</span>
    <span class="badge">Reunión de seguimiento con CIEMSA</span>
  </div>
</header>

<nav id="tabs">
  <button class="active" data-tab="resumen">1. Resumen del Avance</button>
  <button data-tab="comparacion">2. Escenarios Simulados</button>
  <button data-tab="accesos">3. Resultados por Calle</button>
  <button data-tab="camara">4. Prototipo de Cámaras</button>
  <button data-tab="incidentes">5. Idea para Incidentes</button>
  <button data-tab="validacion">6. Carga de Datos</button>
  <button data-tab="preguntas">7. Dudas y Consultas</button>
</nav>

<main>
  <!-- ==================== TAB 1: RESUMEN ==================== -->
  <section class="tab active" id="tab-resumen">
    <h2>¿Qué armamos hasta ahora y qué venimos a validar con ustedes?</h2>
    <p class="subtitle">A partir de la planilla de conteo (febrero 2024) y del documento del Plan 5 (julio 2025) que nos compartieron, armamos el modelo del cruce en el simulador y un prototipo de conteo con cámaras para mostrarles los primeros números y consultarles si nuestras suposiciones son correctas.</p>

    <div class="grid grid-4">
      <div class="card">
        <div class="kpi-title">Tránsito cargado del Excel</div>
        <div class="kpi-val" style="color:var(--accent)">3.500 <span style="font-size:1rem;font-weight:500">veh/h</span></div>
        <div class="kpi-sub">13:00 a 14:00 hs · 73 % circula por Ruta Interbalnearia</div>
      </div>
      <div class="card">
        <div class="kpi-title">Simulación Plan 5 (con sensores)</div>
        <div class="kpi-val" style="color:var(--text)">42,9 s</div>
        <div class="kpi-sub">Suponiendo que el verde que no usa Horneros se le suma a la Ruta</div>
      </div>
      <div class="card">
        <div class="kpi-title">Simulación Webster (129 s)</div>
        <div class="kpi-val" style="color:var(--ok)">41,4 s</div>
        <div class="kpi-sub">Probando en el simulador un ciclo más corto con sensores</div>
      </div>
      <div class="card">
        <div class="kpi-title">Prototipo de Cámara</div>
        <div class="kpi-val" style="color:var(--accent)">88,9 %</div>
        <div class="kpi-sub">104 de 117 vehículos detectados en un video de prueba de 5 min</div>
      </div>
    </div>

    <div class="callout">
      <strong>Las dudas e hipótesis que probamos en el simulador (ciclo de 150 s):</strong><br><br>
      <div style="display:grid;gap:10px;">
        <div><span class="step-num">1</span><strong>Cómo interpretamos el Plan 5:</strong> En la tabla vimos que los verdes máximos suman los 150 s del ciclo (<code>50 s Ruta / 21 s Giros / 30 s Horneros N / 30 s Horneros S</code> + <code>19 s</code> de amarillos y rojos). Cuando probamos esos tiempos como fijos en el simulador, los 50 s de la Ruta no alcanzaban para los 2.500 veh/h. Por eso asumimos que en la realidad, cuando Horneros corta antes por sus sensores, ese tiempo sobrante pasa a la Ruta (en nuestra simulación eso dio <strong>~80 s promedio para la Ruta</strong> y <strong>42,9 s de espera</strong>).</div>
        <div><span class="step-num">2</span><strong>Qué nos dio el cálculo teórico (Webster):</strong> Como ejercicio académico, calculamos con el método de Webster qué tiempos fijos pediría este volumen de tránsito manteniendo los 150 s, y nos dio <strong><code>76 / 17 / 26 / 12 s</code></strong> (47,4 s de espera sin sensores). Nos llamó la atención que el reparto teórico da casi igual al promedio que hace solo el semáforo cuando los sensores le ceden el sobrante a la Ruta.</div>
        <div><span class="step-num">3</span><strong>Prueba bajando el ciclo a 129 s:</strong> También probamos en el simulador qué pasaría si el cruce pudiera trabajar con un ciclo de 129 s (el valor que sugiere la fórmula para el cruce aislado), lo que dio una espera levemente menor en los accesos de Horneros (<strong>41,4 s promedio general</strong>).</div>
      </div>
    </div>

    <div class="grid grid-3">
      <div class="card">
        <h3>📹 1. Prototipo de Conteo por Video</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
          Armamos un programa donde se dibujan las trayectorias sobre un video para contar vehículos por giro y tipo, y exportar el Excel en bloques de 15 minutos.
        </p>
        <span class="tag">Probado en video de muestra</span>
      </div>
      <div class="card">
        <h3>🖥️ 2. Modelo en SUMO</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
          Cargamos la geometría del cruce y las 12 maniobras con sus porcentajes de autos, motos, buses y camiones para comparar distintos esquemas de tiempos.
        </p>
        <span class="tag">Datos de 13:00 a 14:00 hs</span>
      </div>
      <div class="card">
        <h3>⚙️ 3. Pruebas de Tiempos (Webster y Difuso)</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
          Evaluamos los tiempos del método de Webster frente al Plan 5, y planteamos el diseño inicial de un ajuste ciclo a ciclo para casos de carriles obstruidos.
        </p>
        <span class="tag">Resultados preliminares</span>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: ESCENARIOS SIMULADOS ==================== -->
  <section class="tab" id="tab-comparacion">
    <h2>Escenarios Probados en el Simulador</h2>
    <p class="subtitle">Como no sabíamos con exactitud cómo maneja el controlador el tiempo sobrante en la calle, simulamos las distintas variantes posibles del Plan 5 y las comparamos con los cálculos de Webster. El orden de verdes es siempre: <strong>Ruta / Giros / Horneros Norte / Horneros Sur</strong>.</p>

    <div class="card" style="margin-bottom:22px;">
      <h3>Duración Promedio de Luz Verde en Cada Simulación</h3>
      <p style="color:var(--muted);font-size:0.86rem;margin-bottom:12px;">
        <span style="color:#38bdf8;font-weight:700;">■ Ruta Interbalnearia (recto)</span> &nbsp;|&nbsp;
        <span style="color:#a855f7;font-weight:700;">■ Giros desde Ruta</span> &nbsp;|&nbsp;
        <span style="color:#22c55e;font-weight:700;">■ Horneros Norte</span> &nbsp;|&nbsp;
        <span style="color:#f59e0b;font-weight:700;">■ Horneros Sur</span> &nbsp;|&nbsp;
        <span style="color:#94a3b8;font-weight:700;">■ Amarillos y Rojos (19 s)</span>
      </p>
      <div id="splits-bars"></div>
    </div>

    <div class="card" style="margin-bottom:22px;">
      <h3>Resultados Obtenidos en el Simulador (Promedio de 10 corridas de 1 hora)</h3>
      <div style="overflow-x:auto;">
        <table id="scenarios-table">
          <thead>
            <tr>
              <th>Escenario simulado</th>
              <th>Qué supuesto se probó</th>
              <th class="num">Ciclo</th>
              <th class="num">Verdes medios (Ruta / Giros / Horneros N / Sur)</th>
              <th class="num">Espera promedio</th>
              <th>Nivel en simulación</th>
              <th class="num">Tiempo total de cruce</th>
              <th class="num">Cola máxima</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Comparación entre los Escenarios Simulados</h3>
        <table id="paired-table">
          <thead>
            <tr>
              <th>Casos comparados</th>
              <th class="num">Diferencia en el simulador</th>
              <th>Observación</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="card">
        <h3>Lo que observamos en estas pruebas</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:12px;">
          <li><strong>Sobre el supuesto con sensores (`Escenario A`):</strong> Cuando configuramos el simulador para que el tiempo que no usan los giros ni Horneros pase a la Ruta, el resultado (42,9 s) es muy parejo e incluso 4,5 s más bajo que el plan fijo de Webster de 150 s (`B`), porque aprovecha los huecos de cada ciclo.</li>
          <li><strong>Sobre los tiempos de la tabla (`A_fijo` y `A_pasivo`):</strong> Si en la simulación dejamos fijos los 30 s de Horneros o los 50 s de la Ruta sin sensores, el acceso Este de la Ruta no llega a descargar toda la fila. Por eso queríamos consultarles cómo actúa el cruce peatonal en esas etapas.</li>
          <li><strong>Sobre el ciclo de 129 s (`C` y `C_act`):</strong> En la simulación del cruce aislado, un ciclo de 129 s reduce unos segundos la espera en Horneros, aunque entendemos que el ciclo de 150 s probablemente esté fijado por coordinación con otros cruces de la Ruta.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 3: RESULTADOS POR CALLE ==================== -->
  <section class="tab" id="tab-accesos">
    <h2>Resultados de la Simulación por Acceso</h2>
    <p class="subtitle">Seleccionando cada escenario se puede ver qué espera promedio y qué largo de fila dio el simulador en cada una de las 4 ramas.</p>

    <div id="approach-selector" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;"></div>
    <div class="grid grid-4" id="approach-cards"></div>

    <div class="card">
      <h3>Prueba adicional: Cálculo con el cuarto de hora más cargado vs. promedio de la hora</h3>
      <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
        En la planilla de conteo vimos que de <strong>13:30 a 13:45 hs</strong> entran 901 vehículos (un 3 % más que el promedio de los otros cuartos de hora). Probamos calcular Webster de las dos maneras para ver si cambiaba el resultado en el simulador:
      </p>
      <table>
        <thead>
          <tr>
            <th>Dato usado para el cálculo</th>
            <th class="num">Ciclo calculado</th>
            <th class="num">Verdes (Ruta / Giros / Horneros N / Sur)</th>
            <th class="num">Espera media simulada</th>
            <th>Variación entre las 10 corridas</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Usando el cuarto de hora más cargado (13:30–13:45)</strong></td>
            <td class="num"><strong>129 s</strong></td>
            <td class="num">63 / 15 / 22 / 10 s</td>
            <td class="num"><strong>46,4 s</strong></td>
            <td style="color:var(--ok);">Más parejo entre corridas (± 3,9 s)</td>
          </tr>
          <tr>
            <td>Usando el promedio simple de toda la hora</td>
            <td class="num">122 s</td>
            <td class="num">59 / 14 / 21 / 9 s</td>
            <td class="num">46,7 s</td>
            <td style="color:var(--warn);">Más variación cuando coinciden varios camiones (± 6,1 s)</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- ==================== TAB 4: PROTOTIPO DE CAMARAS ==================== -->
  <section class="tab" id="tab-camara">
    <h2>Prototipo de Conteo de Vehículos con Cámaras</h2>
    <p class="subtitle">Desarrollamos una herramienta para procesar videos de cámaras fijas y tratar de armar automáticamente la planilla de conteo dividida cada 15 minutos.</p>

    <div class="grid grid-3">
      <div class="card">
        <div class="kpi-title">Resultado en video de muestra</div>
        <div class="kpi-val" style="color:var(--ok)">88,9 %</div>
        <div class="kpi-sub">104 vehículos detectados por el programa vs. 117 que contamos a mano</div>
      </div>
      <div class="card">
        <div class="kpi-title">Qué intenta clasificar</div>
        <div class="kpi-val" style="color:var(--accent)">Giro + Tipo</div>
        <div class="kpi-sub">Asigna cada vehículo a la flecha de su maniobra y estima si es moto, auto, bus o camión</div>
      </div>
      <div class="card">
        <div class="kpi-title">Formato de salida</div>
        <div class="kpi-val" style="color:var(--accent)">Planilla Excel</div>
        <div class="kpi-sub">Genera una tabla cada 15 minutos con el mismo formato del Excel que nos pasaron</div>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Cómo lo armamos y qué nos falta probar</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>1. Dibujo de las maniobras en pantalla:</strong> Hicimos una página web local donde se carga el video y se dibuja con el mouse el recorrido de cada giro.</li>
          <li><strong>2. Seguimiento en la fila del semáforo:</strong> Ajustamos el seguimiento para que trate de no perder el rastro de los autos cuando se detienen en el semáforo en rojo.</li>
          <li><strong>3. Prueba con un video real de CIEMSA:</strong> Como no teníamos un video de Ruta Interbalnearia y Horneros, lo probamos con un video público de una cámara vial (con baja resolución y nieve). Nos gustaría probarlo con un fragmento de video de ustedes para ver cómo se comporta en una cámara real de acá.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Comparación en el Video de Prueba (Primeros 5 minutos)</h3>
        <p style="color:var(--muted);font-size:0.84rem;margin-bottom:10px;">
          Contamos a mano los primeros 318 segundos del video de muestra para medir dónde acierta y dónde falla el programa (la columna manual es editable):
        </p>
        <table id="cv-table">
          <thead>
            <tr>
              <th>Movimiento en el video</th>
              <th class="num">Contado por el Programa</th>
              <th class="num">Contado a Mano</th>
              <th class="num">Diferencia</th>
              <th class="num">Coincidencia</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 5: IDEA PARA INCIDENTES ==================== -->
  <section class="tab" id="tab-incidentes">
    <h2>Siguiente Etapa del Proyecto: Prueba ante Imprevistos</h2>
    <p class="subtitle">Para la segunda mitad de la tesis, queríamos explorar una regla que ajuste los verdes ciclo a ciclo cuando ocurre algo fuera de lo común (por ejemplo, si se obstruye un carril).</p>

    <div class="callout">
      <strong>La idea que queremos simular:</strong><br>
      Vimos que en condiciones normales el funcionamiento con sensores (`Escenario A`) y los tiempos de Webster (`B` o `C`) dan esperas similares (~41 a 47 s).<br><br>
      Donde pensamos que un ajuste adicional podría aportar es si ocurre un imprevisto que reduce la capacidad de paso (por ejemplo, un vehículo roto que tape 1 de los 2 carriles de la Ruta). En ese caso, la idea es que al terminar cada ciclo de 150 s el sistema mire <strong>cuántos autos quedaron sin poder cruzar cuando la luz pasó a amarillo</strong> y, si las calles secundarias están despejadas, le preste segundos de verde a la calle complicada en el ciclo siguiente.
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Criterios que pensamos mantener fijos</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>No alterar el ciclo de 150 s:</strong> Para no desacomodar la coordinación con otros cruces, solo intercambiaría segundos entre etapas dentro de los mismos 150 s.</li>
          <li><strong>Respetar siempre los verdes mínimos de la planilla:</strong> Ninguna etapa bajaría nunca de los mínimos definidos por CIEMSA (20 s en Ruta y 9–10 s en giros y Horneros).</li>
          <li><strong>Queremos conocer su opinión:</strong> Antes de implementarlo en el simulador, queríamos consultarles si ven razonable este enfoque o qué limitaciones tendría en un controlador real.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Borrador de la Tabla de Ajuste al Final de Cada Ciclo</h3>
        <table>
          <thead>
            <tr>
              <th>Autos que quedaron sin cruzar \ Tránsito medido</th>
              <th>Poco tránsito</th>
              <th>Tránsito normal</th>
              <th>Mucho tránsito</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Pasaron casi todos</strong> (0 a 2 autos en fila)</td>
              <td><span class="los los-D">Ceder 10 s</span></td>
              <td><span class="los los-D">Ceder 5 s</span></td>
              <td><span class="los los-A">Mantener igual</span></td>
            </tr>
            <tr>
              <td><strong>Quedó fila moderada</strong> (3 a 8 autos por carril)</td>
              <td><span class="los los-A">Mantener igual</span></td>
              <td><span class="los los-E">Sumar +8 s</span></td>
              <td><span class="los los-E">Sumar +8 s</span></td>
            </tr>
            <tr>
              <td><strong>Quedó fila larga</strong> (más de 8 autos por carril)</td>
              <td><span class="los los-E">Sumar +8 s</span></td>
              <td><span class="los los-F">Sumar +16 s</span></td>
              <td><span class="los los-F">Sumar +16 s</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 6: CARGA DE DATOS ==================== -->
  <section class="tab" id="tab-validacion">
    <h2>Cómo Cargamos los Datos en el Simulador</h2>
    <p class="subtitle">Verificación de que la cantidad de vehículos y camiones que genera nuestro modelo en SUMO coincide con la planilla de conteo de CIEMSA.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Supuestos que usamos al armar la simulación</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>Llegadas aleatorias:</strong> Los vehículos se generan siguiendo los volúmenes de cada bloque de 15 minutos del Excel, pero con intervalos variables para simular grupos de autos y huecos.</li>
          <li><strong>Porcentaje de pesados por maniobra:</strong> Respetamos la proporción de motos, autos, ómnibus y camiones que figuraba en cada una de las 12 maniobras.</li>
          <li><strong>15 minutos previos de carga:</strong> En cada corrida simulamos 15 minutos antes de las 13:00 hs para que la intersección no empiece vacía.</li>
          <li><strong>10 corridas por escenario:</strong> Promediamos 10 simulaciones con distintas semillas aleatorias para que los resultados no dependan de una sola corrida puntual.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Chequeo de Volúmenes por Giro (Planilla CIEMSA vs. Simulador)</h3>
        <div style="max-height:320px;overflow-y:auto;">
          <table id="geh-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Maniobra</th>
                <th class="num">Planilla CIEMSA</th>
                <th class="num">Media Simulada</th>
                <th class="num">% Camiones y Buses</th>
                <th class="num">Diferencia</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 7: DUDAS Y CONSULTAS ==================== -->
  <section class="tab" id="tab-preguntas">
    <h2>Dudas y Consultas para el Equipo de CIEMSA</h2>
    <p class="subtitle">Preguntas para validar si lo que asumimos en el simulador se ajusta a cómo trabaja realmente la intersección.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Sobre el funcionamiento del Plan 5 en calle</h3>
        <ol style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>¿Qué pasa con los segundos que no usan las fases secundarias?</strong><br>
            En nuestro modelo asumimos que cuando en Horneros o en los giros dejan de pasar autos, la fase corta antes y ese tiempo sobrante se le suma al verde de la Ruta Interbalnearia manteniendo los 150 s. ¿En la calle funciona así o trabaja de otra manera?</li>
          <li><strong>¿Cómo influye el cruce peatonal en las etapas de Horneros (`S3` y `S4`)?</strong><br>
            En el documento vimos la nota <em>"pasivo hasta fin de etapa = 30"</em> junto a los cruces peatonales. ¿Eso se activa solo a demanda cuando hay peatones o mantiene fijos los 30 segundos de esas etapas?</li>
          <li><strong>¿El ciclo de 150 s está fijo por coordinación con otros cruces?</strong><br>
            Para saber si en el proyecto debemos mantener siempre fijo el ciclo de 150 s como restricción, o si tiene sentido evaluar también ciclos distintos.</li>
        </ol>
      </div>

      <div class="card">
        <h3>Sobre sensores, datos y cámaras</h3>
        <ol start="4" style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>¿Qué detectores tiene instalados hoy el cruce?</strong><br>
            ¿Usa espiras, cámaras o radar, y en qué carriles? ¿Existe algún registro de cuántos segundos duró efectivamente cada etapa en la realidad para comparar con nuestra simulación?</li>
          <li><strong>¿Qué criterios usan ustedes al calcular tiempos semafóricos?</strong><br>
            ¿Qué valores suelen tomar para la equivalencia de camiones y para la capacidad por carril? Así usamos los mismos parámetros que maneja CIEMSA.</li>
          <li><strong>Tabla derecha de la planilla de conteo (maniobras hasta la 18):</strong><br>
            En el Excel de febrero 2024 vimos a la derecha otra tabla con columnas numeradas hasta la 18 y queríamos preguntarles a qué corresponde.</li>
          <li><strong>Posibilidad de contar con un video corto de cámara:</strong><br>
            ¿Sería posible acceder a un clip de 15 o 30 minutos de alguna cámara de este cruce (u otro que tengan disponible) para probar ahí el programa de conteo automático?</li>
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

const STATUS_TEXT = {
  'A': 'Fluido (Nivel A)',
  'B': 'Fluido (Nivel B)',
  'C': 'Fluido (Nivel C)',
  'D': 'Moderado (Nivel D)',
  'E': 'Cargado (Nivel E)',
  'F': 'Saturado (Nivel F)',
};

// Nombres descriptivos y objetivos
const FRIENDLY_NAMES = {
  'A': {
    code: 'Plan 5 (Supuesto A: sensores ceden sobrante a Ruta)',
    title: 'Ciclo 150 s donde el tiempo no usado en giros y Horneros pasa a la Ruta',
  },
  'B': {
    code: 'Webster 150 s (Tiempos fijos)',
    title: 'Ciclo 150 s con verdes fijos calculados por Webster (76/17/26/12 s, sin sensores)',
  },
  'C': {
    code: 'Webster 129 s (Tiempos fijos)',
    title: 'Ciclo de 129 s calculado por Webster a tiempos fijos (63/15/22/10 s)',
  },
  'C_act': {
    code: 'Webster 129 s + Sensores',
    title: 'Ciclo de 129 s combinando los verdes de Webster con corte por sensores',
  },
  'A_pasivo': {
    code: 'Plan 5 (Supuesto B: Horneros fijo 30 s)',
    title: 'Ciclo 150 s suponiendo que Horneros N y S duran siempre 30 s por el cruce peatonal',
  },
  'A_fijo': {
    code: 'Plan 5 (Supuesto C: Tiempos fijos de tabla)',
    title: 'Ciclo 150 s tomando los máximos de la planilla como tiempos fijos (50/21/30/30 s)',
  },
};

// 1. Tabla de comparación de volúmenes cargados
(function renderGeh() {
  const tbody = document.querySelector('#geh-table tbody');
  const gehData = DATA.exp.escenarios['A'].validacion_geh.por_maniobra;
  const labels = {
    1: 'Ruta (desde Montevideo) → dobla a Horneros Norte',
    2: 'Ruta (desde Montevideo) → sigue recto al Este',
    3: 'Ruta (desde Montevideo) → dobla a Horneros Sur',
    4: 'Ruta (desde el Este) → dobla a Horneros Sur',
    5: 'Ruta (desde el Este) → sigue recto a Montevideo',
    6: 'Ruta (desde el Este) → dobla a Horneros Norte',
    7: 'Horneros Norte → dobla a Ruta al Este',
    8: 'Horneros Norte → sigue recto a Horneros Sur',
    9: 'Horneros Norte → dobla a Ruta a Montevideo',
    10: 'Horneros Sur → dobla a Ruta a Montevideo',
    11: 'Horneros Sur → sigue recto a Horneros Norte',
    12: 'Horneros Sur → dobla a Ruta al Este',
  };
  const heavyPct = {1: 6.5, 2: 23.6, 3: 0.0, 4: 0.0, 5: 17.0, 6: 2.1, 7: 7.1, 8: 4.7, 9: 12.7, 10: 18.2, 11: 13.0, 12: 11.1};
  Object.keys(gehData).forEach(m => {
    const r = gehData[m];
    const diff = r.simulado_media_veh_h - r.observado_veh_h;
    const sign = diff > 0 ? '+' : '';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>#${m}</strong></td>
      <td>${labels[m] || r.maniobra}</td>
      <td class="num">${r.observado_veh_h} veh/h</td>
      <td class="num">${r.simulado_media_veh_h.toFixed(0)} veh/h</td>
      <td class="num">${heavyPct[m].toFixed(1)} %</td>
      <td class="num"><span class="los los-A">${sign}${diff.toFixed(0)} veh/h</span></td>
    `;
    tbody.appendChild(tr);
  });
})();

// 2. Barras de repartos y tabla de escenarios
(function renderScenarios() {
  const order = ['A', 'B', 'C', 'C_act', 'A_pasivo', 'A_fijo'];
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
      <div style="display:flex;justify-content:space-between;font-size:0.88rem;margin-bottom:4px;">
        <span><strong>${fn.code}</strong> — ${fn.title}</span>
        <span style="color:var(--muted)">Ciclo: <strong>${c.toFixed(0)} s</strong> · Espera simulada: <strong>${s.demora_media_s.mean.toFixed(1)} s</strong></span>
      </div>
      <div class="stage-bar" style="width:${Math.min(100, (c / 150) * 100)}%">
        <div class="st-S1" style="width:${(vm.S1/c)*100}%">Ruta: ${vm.S1.toFixed(0)} s</div>
        <div class="st-S2" style="width:${(vm.S2/c)*100}%">Giros: ${vm.S2.toFixed(0)} s</div>
        <div class="st-S3" style="width:${(vm.S3/c)*100}%">Horneros N: ${vm.S3.toFixed(0)} s</div>
        <div class="st-S4" style="width:${(vm.S4/c)*100}%">Sur: ${vm.S4.toFixed(0)} s</div>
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
      <td><span class="los los-${s.los}">${STATUS_TEXT[s.los]}</span></td>
      <td class="num">${s.tiempo_viaje_s.mean.toFixed(1)} s</td>
      <td class="num">${s.cola_max_m.mean.toFixed(0)} m</td>
    `;
    tbody.appendChild(tr);
  });

  const ptbody = document.querySelector('#paired-table tbody');
  const friendlyPairs = [
    {
      base: 'A', alt: 'B',
      title: 'Plan 5 con sensores (Supuesto A) vs. Webster 150 s fijo',
      sub: 'Ambos dan ~76 a 80 s a la Ruta; el supuesto con sensores da 4,5 s menos de espera porque corta antes cuando hay huecos',
      note: 'Reparto muy similar',
      badge: 'los-D',
    },
    {
      base: 'A', alt: 'C_act',
      title: 'Plan 5 con sensores (150 s) vs. Webster 129 s con sensores',
      sub: 'Efecto en el simulador de acortar el ciclo de 150 s a 129 s manteniendo los sensores',
      note: 'Leve reducción (-1,5 s)',
      badge: 'los-A',
    },
    {
      base: 'A_pasivo', alt: 'B',
      title: 'Plan 5 (Supuesto B: Horneros fijo 30 s) vs. Webster 150 s',
      sub: 'Si Horneros queda fijo en 30 s, en la simulación a la Ruta le faltan segundos de verde',
      note: 'Desagota la Ruta',
      badge: 'los-A',
    },
    {
      base: 'A_fijo', alt: 'B',
      title: 'Plan 5 (Supuesto C: fijo de tabla) vs. Webster 150 s fijo',
      sub: 'Comparación entre ambos esquemas sin sensores en ciclo de 150 s (50/21/30/30 vs 76/17/26/12)',
      note: 'Evita saturación',
      badge: 'los-A',
    },
  ];
  friendlyPairs.forEach(fp => {
    const sb = DATA.exp.escenarios[fp.base].demora_media_s.mean;
    const sa = DATA.exp.escenarios[fp.alt].demora_media_s.mean;
    const diff = sa - sb;
    const sign = diff > 0 ? '+' : '';
    const color = diff <= 0 ? 'var(--ok)' : 'var(--muted)';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${fp.title}</strong><br><span style="color:var(--muted);font-size:0.8rem">${fp.sub}</span></td>
      <td class="num" style="color:${color};font-weight:700">${sign}${diff.toFixed(1)} s/veh</td>
      <td><span class="los ${fp.badge}">${fp.note}</span></td>
    `;
    ptbody.appendChild(tr);
  });
})();

// 3. Desglose interactivo por acceso
const scOrder = ['A', 'B', 'C', 'C_act', 'A_pasivo', 'A_fijo'];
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
        <div class="kpi-val">${d.demora_media_s.mean.toFixed(1)} <span style="font-size:0.95rem;font-weight:500">s de espera</span></div>
        <span class="los los-${d.los}">${STATUS_TEXT[d.los]}</span>
      </div>
      <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;">
      <div style="font-size:0.88rem;display:grid;gap:5px;color:#cbd5e1;">
        <div>Fila promedio en simulación: <strong>${d.cola_media_veh.mean.toFixed(1)} vehículos</strong></div>
        <div>Fila máxima en simulación: <strong>${d.cola_max_veh.mean.toFixed(0)} vehículos (${d.cola_max_m.mean.toFixed(0)} m)</strong></div>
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
  '1': 'Movimiento 1 (Giro de acceso)',
  '2': 'Movimiento 2 (Corriente principal — sentido 1)',
  '3': 'Movimiento 3 (Calle secundaria)',
  '4': 'Movimiento 4 (Corriente principal — sentido 2)',
  '5': 'Movimiento 5 (Giro a la izquierda)',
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
    <td>TOTAL (primeros 5 minutos de video)</td>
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
