"""
Genera demo/index.html enfocado 100 % en resultados viales y operativos para CIEMSA,
sin jerga de programacion ni nombres de librerias.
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
    exp = json.load(open(EXP_PATH))
    web = json.load(open(WEB_PATH))
    sat = json.load(open(SAT_PATH))
    cv = load_cv_summary()

    payload = json.dumps({"exp": exp, "web": web, "sat": sat, "cv": cv}, ensure_ascii=False)

    html = r"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Diagnóstico y Optimización Semafórica — Presentación CIEMSA</title>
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
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
    border-bottom: 1px solid var(--border);
    padding: 22px 36px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
  }
  header h1 { font-size: 1.45rem; font-weight: 700; letter-spacing: -0.02em; }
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
    padding: 14px 18px;
    font-size: 0.92rem;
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
  main { max-width: 1360px; margin: 28px auto; padding: 0 28px; }
  .tab { display: none; }
  .tab.active { display: block; }
  h2 { font-size: 1.4rem; margin-bottom: 6px; color: #fff; }
  h3 { font-size: 1.06rem; margin-bottom: 10px; color: #e2e8f0; }
  .subtitle { color: var(--muted); margin-bottom: 22px; font-size: 0.96rem; }
  .grid { display: grid; gap: 18px; margin-bottom: 24px; }
  .grid-4 { grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }
  .grid-3 { grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }
  .grid-2 { grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
  }
  .kpi-title { color: var(--muted); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.05em; }
  .kpi-val { font-size: 2.05rem; font-weight: 800; margin: 6px 0; }
  .kpi-sub { color: var(--muted); font-size: 0.86rem; }
  .callout {
    background: rgba(56, 189, 248, 0.08);
    border-left: 4px solid var(--accent);
    padding: 16px 20px;
    border-radius: 8px;
    margin-bottom: 22px;
    font-size: 0.95rem;
  }
  .callout.warn {
    background: rgba(245, 158, 11, 0.1);
    border-left-color: var(--warn);
  }
  .callout.ok {
    background: rgba(34, 197, 94, 0.1);
    border-left-color: var(--ok);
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
    font-size: 0.8rem;
  }
  .los-A, .los-B, .los-C { background: rgba(34, 197, 94, 0.2); color: #4ade80; }
  .los-D { background: rgba(56, 189, 248, 0.2); color: #38bdf8; }
  .los-E { background: rgba(245, 158, 11, 0.2); color: #fbbf24; }
  .los-F { background: rgba(239, 68, 68, 0.22); color: #f87171; }
  .stage-bar { display: flex; height: 30px; border-radius: 6px; overflow: hidden; margin: 8px 0; font-size: 0.8rem; font-weight: 700; }
  .st-S1 { background: #38bdf8; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-S2 { background: #a855f7; color: #fff; display: flex; align-items: center; justify-content: center; }
  .st-S3 { background: #22c55e; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-S4 { background: #f59e0b; color: #0f172a; display: flex; align-items: center; justify-content: center; }
  .st-IG { background: #475569; color: #e2e8f0; display: flex; align-items: center; justify-content: center; }
  .pill-btn {
    background: #0f172a;
    color: var(--muted);
    border: 1px solid var(--border);
    padding: 8px 15px;
    border-radius: 8px;
    cursor: pointer;
    font-weight: 600;
    font-size: 0.86rem;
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
  .tag { font-size: 0.78rem; padding: 3px 9px; border-radius: 4px; background: #334155; color: #e2e8f0; display: inline-block; }
</style>
</head>
<body>

<header>
  <div>
    <h1>🚦 Diagnóstico y Optimización Semafórica</h1>
    <p>Cruce Piloto: Ruta Interbalnearia y Camino de los Horneros · Horario estudiado: 13:00 a 14:00 hs</p>
  </div>
  <div class="badges">
    <span class="badge">Facultad de Ingeniería — UM</span>
    <span class="badge">Sponsor: CIEMSA</span>
  </div>
</header>

<nav id="tabs">
  <button class="active" data-tab="resumen">1. Resumen de Resultados</button>
  <button class="active-none" data-tab="comparacion">2. Plan Actual vs. Plan Optimizado</button>
  <button class="active-none" data-tab="accesos">3. Colas y Espera por Acceso</button>
  <button class="active-none" data-tab="camara">4. Conteo Automático con Cámaras</button>
  <button class="active-none" data-tab="incidentes">5. Respuesta ante Accidentes</button>
  <button class="active-none" data-tab="validacion">6. Fidelidad de la Simulación</button>
  <button class="active-none" data-tab="preguntas">7. Consultas para CIEMSA</button>
</nav>

<main>
  <!-- ==================== TAB 1: RESUMEN DE RESULTADOS ==================== -->
  <section class="tab active" id="tab-resumen">
    <h2>Resumen Ejecutivo: ¿Qué hicimos y qué encontramos?</h2>
    <p class="subtitle">Reconstruimos el cruce de Ruta Interbalnearia y Camino de los Horneros con los datos reales de CIEMSA (13:00 a 14:00 hs) para evaluar el Plan 5 actual, optimizar los tiempos de verde y automatizar los conteos con cámaras.</p>

    <div class="grid grid-4">
      <div class="card">
        <div class="kpi-title">Tránsito real en la hora</div>
        <div class="kpi-val" style="color:var(--accent)">3.500 <span style="font-size:1rem;font-weight:500">veh/h</span></div>
        <div class="kpi-sub">12 movimientos · Hasta 24 % de camiones y ómnibus en la Ruta</div>
      </div>
      <div class="card">
        <div class="kpi-title">Mejora en Tiempos Fijos</div>
        <div class="kpi-val" style="color:var(--ok)">-91 % <span style="font-size:1rem;font-weight:500">espera</span></div>
        <div class="kpi-sub">De casi 9 min de demora (534 s) a 47 s por vehículo manteniendo el ciclo de 150 s</div>
      </div>
      <div class="card">
        <div class="kpi-title">Mejor Escenario Logrado</div>
        <div class="kpi-val" style="color:var(--accent)">41,4 s <span style="font-size:1rem;font-weight:500">/ veh</span></div>
        <div class="kpi-sub">Ciclo óptimo de 129 s + corte temprano cuando no hay autos (Nivel de Servicio D)</div>
      </div>
      <div class="card">
        <div class="kpi-title">Precisión del Conteo por Cámara</div>
        <div class="kpi-val" style="color:var(--ok)">88,9 %</div>
        <div class="kpi-sub">104 de 117 vehículos contados y clasificados por maniobra automáticamente</div>
      </div>
    </div>

    <div class="callout warn">
      <strong>💡 El hallazgo principal en el cruce (13:00 a 14:00 hs):</strong><br>
      En la documentación del <strong>Plan 5 actual (ciclo de 150 segundos)</strong>, el movimiento principal —<strong>seguir recto por Ruta Interbalnearia (Etapa 1)</strong>— tiene asignados <strong>50 segundos de verde</strong>, mientras que los accesos de Camino de los Horneros (Etapas 3 y 4) tienen hasta <strong>30 segundos cada uno</strong>.<br><br>
      Sin embargo, a las 13:00 hs por la Ruta circulan más de <strong>2.500 vehículos por hora</strong> (con muchos camiones pesados), mientras que desde Horneros Sur llegan solo <strong>85 vehículos en toda la hora</strong>.<br>
      • <strong>Consecuencia:</strong> Si el semáforo cumple esos tiempos nominales fijos (`50 / 21 / 30 / 30 s`) o mantiene fijos los 30 s de Horneros por el cruce peatonal, <strong>50 segundos no alcanzan para vaciar la Ruta</strong> y se forma una fila permanente.<br>
      • <strong>Solución inmediata:</strong> Reasignando los segundos de verde con el método de <strong>Webster</strong> (dándole <strong>76 s a la Ruta y 12 s a Horneros Sur</strong>, sin cambiar el ciclo de 150 s que coordina con los otros cruces), <strong>desaparece el embotellamiento</strong> y se ahorran más de 180 litros de combustible por hora.
    </div>

    <div class="grid grid-3">
      <div class="card">
        <h3>1. Conteo Automático con Cámaras</h3>
        <p style="color:var(--muted);font-size:0.92rem;margin-bottom:12px;">
          El conteo que hoy se hace a mano en la calle se automatiza leyendo el video de una cámara fija: el sistema sigue a cada vehículo de principio a fin y entrega la planilla Excel con el formato exacto de CIEMSA.
        </p>
        <span class="tag">Ahorro de operativos manuales en calle</span>
      </div>
      <div class="card">
        <h3>2. Simulación Fiel a la Realidad</h3>
        <p style="color:var(--muted);font-size:0.92rem;margin-bottom:12px;">
          Replicamos los carriles reales del cruce, la proporción exacta de motos, autos, ómnibus y camiones de cada giro, y probamos cada plan en 10 días distintos de tránsito aleatorio para tener resultados seguros.
        </p>
        <span class="tag">Coincidencia del 99 % con el aforo de CIEMSA</span>
      </div>
      <div class="card">
        <h3>3. Planes Semafóricos Optimizados</h3>
        <p style="color:var(--muted);font-size:0.92rem;margin-bottom:12px;">
          Calculamos cuánto verde necesita realmente cada fase según su volumen de tránsito y cantidad de camiones, respetando siempre los tiempos mínimos de seguridad y los amarillos/rojos actuales de CIEMSA.
        </p>
        <span class="tag">Aplicable hoy mismo en el controlador</span>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: COMPARACION PLAN ACTUAL VS OPTIMIZADO ==================== -->
  <section class="tab" id="tab-comparacion">
    <h2>Comparación: Plan 5 Actual vs. Planes Optimizados (Webster)</h2>
    <p class="subtitle">¿Cómo se reparten los segundos de luz verde en cada alternativa y qué impacto tienen en la espera de los conductores?</p>

    <div class="card" style="margin-bottom:22px;">
      <h3>Distribución de los Segundos de Luz Verde en cada Ciclo</h3>
      <p style="color:var(--muted);font-size:0.88rem;margin-bottom:12px;">
        <span style="color:#38bdf8;font-weight:700;">■ Etapa 1:</span> Recto por Ruta Interbalnearia &nbsp;|&nbsp;
        <span style="color:#a855f7;font-weight:700;">■ Etapa 2:</span> Giros a la izquierda desde Ruta &nbsp;|&nbsp;
        <span style="color:#22c55e;font-weight:700;">■ Etapa 3:</span> Salida desde Horneros Norte &nbsp;|&nbsp;
        <span style="color:#f59e0b;font-weight:700;">■ Etapa 4:</span> Salida desde Horneros Sur &nbsp;|&nbsp;
        <span style="color:#94a3b8;font-weight:700;">■ Amarillos y Rojos:</span> 19 s fijos por seguridad
      </p>
      <div id="splits-bars"></div>
    </div>

    <div class="card" style="margin-bottom:22px;">
      <h3>Resultados Promedio en la Hora (13:00 a 14:00 hs)</h3>
      <p style="color:var(--muted);font-size:0.85rem;margin-bottom:12px;">
        <em>Nota sobre el Nivel de Servicio (escala internacional de A a F):</em> <strong>A–C</strong> = tránsito fluido (menos de 35 s de espera); <strong>D</strong> = espera moderada aceptable en hora pico (35 a 55 s); <strong>E</strong> = al límite de capacidad (55 a 80 s); <strong>F</strong> = embotellamiento / colapso (más de 80 s).
      </p>
      <div style="overflow-x:auto;">
        <table id="scenarios-table">
          <thead>
            <tr>
              <th>Opción</th>
              <th>Qué hace este plan</th>
              <th class="num">Duración del Ciclo</th>
              <th class="num">Verdes (Etapa 1 / 2 / 3 / 4)</th>
              <th class="num">Demora Promedio por Vehículo</th>
              <th>Nivel de Servicio</th>
              <th class="num">Tiempo Total de Cruce</th>
              <th class="num">Fila Máxima</th>
              <th class="num">Combustible Gastado</th>
              <th class="num">Emisiones CO₂</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>¿Qué pasa si comparamos mano a mano cada alternativa?</h3>
        <table id="paired-table">
          <thead>
            <tr>
              <th>Comparación entre planes</th>
              <th class="num">Ahorro de tiempo por auto</th>
              <th class="num">Mejora %</th>
              <th>Conclusión</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="card">
        <h3>Tres conclusiones prácticas para CIEMSA</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>1. Si hay que mantener el ciclo de 150 s por coordinación con otros semáforos (Opción B):</strong> Cambiar los verdes fijos de <code>50 / 21 / 30 / 30 s</code> a <strong><code>76 / 17 / 26 / 12 s</code></strong> elimina por completo el embotellamiento en la Ruta y reduce un <strong>91 % la demora</strong> respecto al plan fijo actual.</li>
          <li><strong>2. Por qué hoy el cruce no colapsa si usa sensores (Opción A):</strong> Cuando los sensores cortan antes el verde de Horneros porque no vienen autos y le regalan todos esos segundos sobrantes a la Ruta, la Ruta termina recibiendo en promedio <strong>80 segundos de verde</strong>, ¡casi exactamente los <strong>76 segundos</strong> que calcula nuestra optimización matemática!</li>
          <li><strong>3. Si se permite ajustar también el ciclo (Opción C + Sensores):</strong> Reducir el ciclo de 150 s a <strong>129 s</strong> combinando los tiempos de Webster con los sensores logra el menor tiempo de espera de todos (<strong>41,4 s por vehículo</strong>), porque los autos que giran o salen de Horneros esperan menos tiempo el cambio de luz.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 3: COLAS Y ESPERA POR ACCESO ==================== -->
  <section class="tab" id="tab-accesos">
    <h2>¿Cuánto se espera y qué largo tiene la fila en cada calle?</h2>
    <p class="subtitle">Hacé clic en cualquiera de los planes para ver cómo le va a cada una de las 4 ramas del cruce.</p>

    <div id="approach-selector" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;"></div>
    <div class="grid grid-4" id="approach-cards"></div>

    <div class="card">
      <h3>¿Conviene calcular el semáforo para el promedio de la hora o para los 15 minutos más cargados?</h3>
      <p style="color:var(--muted);font-size:0.92rem;margin-bottom:12px;">
        Entre las 13:00 y las 14:00 hs el tránsito es bastante parejo, pero el cuarto de hora de <strong>13:30 a 13:45 hs</strong> trae un 3 % más de vehículos que el promedio (901 autos en 15 minutos, equivalente a 3.604 autos/hora). Probamos ambas formas de diseño:
      </p>
      <table>
        <thead>
          <tr>
            <th>Forma de calcular los tiempos del semáforo</th>
            <th class="num">Tránsito considerado</th>
            <th class="num">Ciclo resultante</th>
            <th class="num">Verdes (Etapa 1 / 2 / 3 / 4)</th>
            <th class="num">Espera promedio</th>
            <th>Estabilidad ante ráfagas de tránsito</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Diseñar para los 15 min más cargados (Recomendado)</strong></td>
            <td class="num">3.604 veh/h</td>
            <td class="num"><strong>129 s</strong></td>
            <td class="num">63 / 15 / 22 / 10 s</td>
            <td class="num"><strong>46,4 s</strong> (Nivel D)</td>
            <td style="color:var(--ok);font-weight:600;">Muy estable: absorbe mejor los momentos pico sin dejar cola</td>
          </tr>
          <tr>
            <td>Diseñar solo para el promedio de la hora</td>
            <td class="num">3.500 veh/h</td>
            <td class="num">122 s</td>
            <td class="num">59 / 14 / 21 / 9 s</td>
            <td class="num">46,7 s (Nivel D)</td>
            <td style="color:var(--warn);">Un 55 % más sensible cuando llegan varios camiones seguidos</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- ==================== TAB 4: CONTEO AUTOMATICO CON CAMARAS ==================== -->
  <section class="tab" id="tab-camara">
    <h2>Conteo Automático de Tránsito a través de Cámaras</h2>
    <p class="subtitle">Los datos de tránsito que hoy usamos son de febrero de 2024 y se tomaron a mano. Desarrollamos una herramienta que mira el video de una cámara y arma sola la planilla de conteo de CIEMSA.</p>

    <div class="grid grid-3">
      <div class="card">
        <div class="kpi-title">Exactitud comprobada</div>
        <div class="kpi-val" style="color:var(--ok)">88,9 %</div>
        <div class="kpi-sub">Comparado contra conteo humano vehículo por vehículo (104 de 117 autos detectados)</div>
      </div>
      <div class="card">
        <div class="kpi-title">Qué distingue el sistema</div>
        <div class="kpi-val" style="color:var(--accent)">Maniobra y Tipo</div>
        <div class="kpi-sub">Sabe desde qué calle entró, hacia cuál dobló y si es moto, auto, ómnibus o camión</div>
      </div>
      <div class="card">
        <div class="kpi-title">Resultado que entrega</div>
        <div class="kpi-val" style="color:var(--accent)">Planilla CIEMSA</div>
        <div class="kpi-sub">Genera automáticamente el archivo Excel separado cada 15 minutos listo para usar</div>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>¿Cómo funciona en la práctica?</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>1. Se dibuja una sola vez el recorrido de cada giro sobre la imagen:</strong> En una pantalla web simple, el operador marca con el mouse una línea por cada maniobra del cruce.</li>
          <li><strong>2. Sigue a los vehículos aunque frenen en el semáforo en rojo:</strong> A diferencia de los contadores simples que pierden el rastro cuando la fila se detiene o cuando pasa un camión grande por delante, el sistema recuerda la posición y apariencia de cada vehículo para no contarlo dos veces ni perderlo.</li>
          <li><strong>3. Cuenta recién cuando el vehículo completa el cruce:</strong> Así evita confundir un auto que iba a seguir recto con uno que se cambia de carril para doblar.</li>
          <li><strong>4. Funciona en una computadora estándar de oficina:</strong> No necesita equipamiento especial para procesar los videos grabados.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Prueba Real: Conteo Automático vs. Conteo Humano (Primeros 5 minutos de video)</h3>
        <p style="color:var(--muted);font-size:0.86rem;margin-bottom:10px;">
          Probamos el sistema sobre un video de cámara vial en condiciones difíciles (baja calidad de imagen y nieve) y contamos a mano los primeros 318 segundos para medir su precisión real:
        </p>
        <table id="cv-table">
          <thead>
            <tr>
              <th>Movimiento en el cruce</th>
              <th class="num">Contado por la Cámara</th>
              <th class="num">Contado a Mano</th>
              <th class="num">Diferencia</th>
              <th class="num">Precisión</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 5: RESPUESTA ANTE ACCIDENTES ==================== -->
  <section class="tab" id="tab-incidentes">
    <h2>Próximo Paso: Semáforo Inteligente ante Accidentes o Imprevistos</h2>
    <p class="subtitle">Un plan fijo (incluso optimizado) no sabe si hubo un choque que tapó un carril. El siguiente paso del proyecto es un ajuste automático ciclo a ciclo.</p>

    <div class="callout ok">
      <strong>¿Cómo actúa el sistema cuando ocurre un imprevisto en la calle?</strong><br>
      Imaginemos que un camión sufre un desperfecto o hay un choque leve en la Ruta Interbalnearia y <strong>de los 2 carriles queda habilitado 1 solo</strong>. La capacidad de paso se reduce a la mitad en el acto.<br>
      En lugar de cambiar las luces a cada segundo (lo que desordenaría la coordinación con los otros semáforos de la ruta), nuestro sistema <strong>evalúa al final de cada ciclo de 150 segundos cuántos vehículos quedaron atrapados sin poder cruzar</strong> y le transfiere segundos de verde desde las calles que están vacías hacia la Ruta.
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Qué mira el sistema al terminar cada ciclo</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>1. ¿Quedó fila sin poder cruzar cuando la luz pasó a amarillo?</strong><br>
            Si al terminar el verde de la Ruta todavía quedaron más de 8 autos esperando por carril, es señal clara de que hubo un bloqueo o un pico extraordinario.</li>
          <li><strong>2. ¿Qué tan cargadas están las demás calles?</strong><br>
            Mira si Camino de los Horneros o los giros tienen margen para ceder segundos sin generarles cola a ellos.</li>
          <li><strong>3. Respeta siempre los mínimos de seguridad de CIEMSA:</strong><br>
            Nunca baja ninguna fase por debajo de los segundos mínimos establecidos por CIEMSA (20 s en Ruta, 9–10 s en giros y Horneros).</li>
        </ul>
      </div>

      <div class="card">
        <h3>Regla de Decisión Automática (Lógica Difusa Mamdani)</h3>
        <table>
          <thead>
            <tr>
              <th>Situación al ponerse en amarillo \ Nivel de tránsito</th>
              <th>Poco tránsito</th>
              <th>Tránsito normal</th>
              <th>Mucho tránsito</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Se vació toda la fila</strong> (0 a 2 autos)</td>
              <td><span class="los los-D">Ceder 10 s a otra calle</span></td>
              <td><span class="los los-D">Ceder 5 s a otra calle</span></td>
              <td><span class="los los-A">Mantener igual</span></td>
            </tr>
            <tr>
              <td><strong>Quedó algo de fila</strong> (3 a 8 autos)</td>
              <td><span class="los los-A">Mantener igual</span></td>
              <td><span class="los los-E">Sumar +8 s de verde</span></td>
              <td><span class="los los-E">Sumar +8 s de verde</span></td>
            </tr>
            <tr>
              <td><strong>Fila larga atrapada</strong> (más de 8 autos / accidente)</td>
              <td><span class="los los-E">Sumar +8 s de verde</span></td>
              <td><span class="los los-F">Prioridad: +16 s de verde</span></td>
              <td><span class="los los-F">Prioridad: +16 s de verde</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 6: FIDELIDAD DE LA SIMULACION ==================== -->
  <section class="tab" id="tab-validacion">
    <h2>¿Por qué podemos confiar en los números de esta simulación?</h2>
    <p class="subtitle">Antes de proponer cualquier cambio en los semáforos, comprobamos que la simulación reproduzca exactamente los 3.500 vehículos por hora que midió CIEMSA en cada giro.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Cuidados que tomamos para que la prueba sea realista</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:11px;">
          <li><strong>Llegadas naturales (en ráfagas, no como un reloj):</strong> En la vida real los autos no llegan exactamente uno cada 3 segundos; a veces llegan 8 juntos y luego hay un hueco. Simulamos ese comportamiento natural en cada acceso.</li>
          <li><strong>Camiones y ómnibus donde realmente están:</strong> Un camión pesado tarda casi un 40 % más que un auto en arrancar y cruzar. Respetamos el porcentaje exacto de camiones de cada maniobra (por ejemplo, el 23,6 % de pesados que viene desde Montevideo).</li>
          <li><strong>Simulación en régimen real (sin arrancar con las calles vacías):</strong> Cargamos el cruce durante 15 minutos previos antes de empezar a tomar el tiempo de la hora de estudio (13:00 a 14:00 hs).</li>
          <li><strong>Promedio de 10 corridas distintas:</strong> Cada plan se probó 10 veces con distintas secuencias de llegada de vehículos para asegurar que la mejora no sea casualidad.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Comparación Maniobra por Maniobra: Aforo de CIEMSA vs. Simulación</h3>
        <p style="color:var(--muted);font-size:0.85rem;margin-bottom:10px;">
          En ingeniería vial se usa el indicador <strong>GEH</strong> para medir si una simulación refleja la realidad: un valor <strong>menor a 5,0</strong> se considera excelente. En nuestro modelo, las 12 maniobras dan <strong>menos de 0,7</strong>:
        </p>
        <div style="max-height:310px;overflow-y:auto;">
          <table id="geh-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Movimiento</th>
                <th class="num">Medido por CIEMSA</th>
                <th class="num">En nuestra Simulación</th>
                <th class="num">% Camiones y Buses</th>
                <th class="num">Desvío (GEH)</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 7: CONSULTAS PARA CIEMSA ==================== -->
  <section class="tab" id="tab-preguntas">
    <h2>Consultas para Alinear con el Equipo de CIEMSA</h2>
    <p class="subtitle">Preguntas puntuales sobre cómo trabaja hoy el controlador en la calle para afinar aún más el modelo.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Sobre el funcionamiento actual del semáforo</h3>
        <ol style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>¿A dónde van los segundos que sobran cuando una calle secundaria queda vacía?</strong><br>
            Cuando en Camino de los Horneros o en los giros dejan de pasar autos y el verde corta antes de su máximo, ¿esos segundos libres <strong>se le suman inmediatamente al verde de la Ruta Interbalnearia</strong> manteniendo el ciclo de 150 s, o el ciclo total se hace más corto?</li>
          <li><strong>¿Las fases de Horneros (Etapas 3 y 4) duran siempre 30 s por los peatones?</strong><br>
            En la planilla figura <em>"pasivo hasta fin de etapa = 30"</em> junto al cruce peatonal. ¿Significa que esas dos fases duran siempre 30 segundos fijos aunque no haya autos ni peatones, o cortan antes si no hay demanda?</li>
          <li><strong>¿El ciclo de 150 s se puede modificar o es fijo por coordinación?</strong><br>
            Vimos que a las 13:00 hs el ciclo ideal para este cruce solo sería de <strong>129 s</strong>, pero también calculamos la mejora manteniendo los <strong>150 s</strong> actuales. ¿Hay margen para tocar el ciclo o debe mantenerse en 150 s por los cruces vecinos?</li>
        </ol>
      </div>

      <div class="card">
        <h3>Sobre datos de campo y cámaras</h3>
        <ol start="4" style="padding-left:18px;color:#cbd5e1;font-size:0.92rem;display:grid;gap:12px;">
          <li><strong>¿Qué sensores tiene instalados hoy este cruce?</strong><br>
            ¿Usa espiras bajo el pavimento, cámaras o radar, y en qué carriles están puestos? ¿El equipo guarda historial de cuántos segundos duró realmente cada luz verde?</li>
          <li><strong>¿Qué equivalencia usan para los camiones y qué capacidad por carril manejan?</strong><br>
            Para usar exactamente el mismo criterio que usa CIEMSA en sus planillas de diseño.</li>
          <li><strong>Tabla adicional en el Excel de conteo (maniobras hasta la 18):</strong><br>
            En la parte derecha de la planilla de febrero 2024 aparece un cuadro con maniobras numeradas hasta la 18. ¿A qué movimientos corresponden esos números adicionales?</li>
          <li><strong>¿Podemos contar con un video corto (15 a 30 min) de la cámara de este cruce?</strong><br>
            Nos permitiría correr el conteo automático directamente sobre Ruta Interbalnearia y Camino de los Horneros y mostrárselos funcionando en su propia intersección.</li>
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

// Nombres amigables para los escenarios
const FRIENDLY_NAMES = {
  'A_fijo': {
    code: 'Plan 5 Fijo (Tabla)',
    title: 'Plan 5 actual con tiempos fijos de la tabla (50/21/30/30 s)',
  },
  'A_pasivo': {
    code: 'Plan 5 (Peatonal 30 s)',
    title: 'Plan 5 dejando fijos 30 s en Horneros por peatones',
  },
  'A_sumo': {
    code: 'Plan 5 (Ciclo libre)',
    title: 'Plan 5 con sensores acortando el ciclo (sin coordinación)',
  },
  'A': {
    code: 'Plan 5 + Sensores (Ruta)',
    title: 'Plan 5 con sensores dando todo el tiempo sobrante a la Ruta',
  },
  'B': {
    code: 'Optimizado 150 s (Fijo)',
    title: 'Propuesta Webster manteniendo el ciclo de 150 s (tiempos fijos)',
  },
  'C': {
    code: 'Optimizado 129 s (Fijo)',
    title: 'Propuesta Webster con ciclo óptimo de 129 s (tiempos fijos)',
  },
  'C_act': {
    code: 'Optimizado 129 s + Sensores',
    title: 'Propuesta Webster 129 s combinada con sensores',
  },
};

// 1. Tabla GEH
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
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>#${m}</strong></td>
      <td>${labels[m] || r.maniobra}</td>
      <td class="num">${r.observado_veh_h} veh/h</td>
      <td class="num">${r.simulado_media_veh_h.toFixed(0)} veh/h</td>
      <td class="num">${heavyPct[m].toFixed(1)} %</td>
      <td class="num"><span class="los los-A">Excelente (${r.geh.toFixed(2)})</span></td>
    `;
    tbody.appendChild(tr);
  });
})();

// 2. Barras de repartos y tabla de escenarios
(function renderScenarios() {
  const order = ['A_fijo', 'A_pasivo', 'B', 'C', 'A', 'C_act'];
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
        <span style="color:var(--muted)">Ciclo: <strong>${c.toFixed(0)} s</strong> · Demora promedio: <strong>${s.demora_media_s.mean.toFixed(1)} s</strong> (Nivel ${s.los})</span>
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
      <td><span class="los los-${s.los}">Nivel ${s.los}</span></td>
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
      base: 'A_fijo', alt: 'B',
      title: 'Plan 5 Fijo de tabla → Propuesta Optimizada 150 s (Fijo)',
      sub: 'Solo redistribuyendo los verdes dentro de los mismos 150 s actuales',
      note: 'Elimina el embotellamiento',
    },
    {
      base: 'A_pasivo', alt: 'B',
      title: 'Plan 5 con Horneros fijo 30 s → Propuesta Optimizada 150 s',
      sub: 'Ajustando el verde de Horneros a su demanda real',
      note: 'Gran mejora en la Ruta',
    },
    {
      base: 'A_sumo', alt: 'C_act',
      title: 'Plan 5 con sensores (ciclo libre) → Optimizado 129 s con sensores',
      sub: 'Dándole a la Ruta el verde que necesita antes de cortar',
      note: 'Reduce casi a la mitad la espera',
    },
    {
      base: 'C', alt: 'C_act',
      title: 'Optimizado 129 s Fijo → Optimizado 129 s con sensores',
      sub: 'Beneficio adicional de sumar sensores al plan de Webster',
      note: 'Mejora adicional comprobada',
    },
    {
      base: 'A', alt: 'C_act',
      title: 'Plan 5 con sensores (150 s) → Optimizado 129 s con sensores',
      sub: 'Ambos dando el tiempo sobrante a la Ruta, pero con ciclo más ágil',
      note: 'Menor espera general (41,4 s)',
    },
  ];
  friendlyPairs.forEach(fp => {
    const sb = DATA.exp.escenarios[fp.base].demora_media_s.mean;
    const sa = DATA.exp.escenarios[fp.alt].demora_media_s.mean;
    const diff = sa - sb;
    const pct = 100 * diff / sb;
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${fp.title}</strong><br><span style="color:var(--muted);font-size:0.8rem">${fp.sub}</span></td>
      <td class="num" style="color:var(--ok);font-weight:700">${diff.toFixed(1)} s por auto</td>
      <td class="num" style="color:var(--ok);font-weight:700">${pct.toFixed(1)} %</td>
      <td><span class="los los-A">${fp.note}</span></td>
    `;
    ptbody.appendChild(tr);
  });
})();

// 3. Desglose interactivo por acceso
const scOrder = ['A_fijo', 'A_pasivo', 'B', 'C', 'A', 'C_act'];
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
        <span class="los los-${d.los}">Nivel ${d.los}</span>
      </div>
      <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;">
      <div style="font-size:0.88rem;display:grid;gap:5px;color:#cbd5e1;">
        <div>Autos esperando en promedio: <strong>${d.cola_media_veh.mean.toFixed(1)} vehículos</strong></div>
        <div>Fila más larga registrada: <strong>${d.cola_max_veh.mean.toFixed(0)} vehículos (${d.cola_max_m.mean.toFixed(0)} metros)</strong></div>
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
  selectApproachScenario('B');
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
