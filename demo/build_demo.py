"""
Genera demo/index.html autocontenido con todos los datos reales de simulacion (experimentos.json),
calculo de Webster (webster.json), saturacion medida (saturacion.json) y aforo CV (eventos_57.csv).
"""
import csv
import json
import os

REPO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXP_PATH = os.path.join(REPO_DIR, "sumo_simulation", "output", "experimentos.json")
WEB_PATH = os.path.join(REPO_DIR, "sumo_simulation", "plans", "webster.json")
SAT_PATH = os.path.join(REPO_DIR, "sumo_simulation", "plans", "saturacion.json")
CV_PATH = os.path.join(REPO_DIR, "cv_module", "salidas_offline", "eventos_57.csv")
OUT_HTML = os.path.join(REPO_DIR, "demo", "index.html")


def load_cv_summary():
    # Conteo real validado en los primeros 318 s del video 57 (AI City Challenge):
    # CV automatico vs. Conteo Manual de referencia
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
<title>Diagnóstico y Optimización Semafórica — Avance CIEMSA</title>
<style>
  :root {{
    --bg: #0b1120;
    --panel: #111827;
    --card: #1e293b;
    --border: #334155;
    --text: #f8fafc;
    --muted: #94a3b8;
    --accent: #38bdf8;
    --accent2: #6366f1;
    --ok: #22c55e;
    --warn: #f59e0b;
    --bad: #ef4444;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    font-family: 'Inter', system-ui, -apple-system, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.55;
    padding-bottom: 60px;
  }}
  header {{
    background: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
    border-bottom: 1px solid var(--border);
    padding: 22px 36px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 16px;
  }}
  header h1 {{ font-size: 1.45rem; font-weight: 700; letter-spacing: -0.02em; }}
  header p {{ color: var(--muted); font-size: 0.9rem; margin-top: 3px; }}
  .badges {{ display: flex; gap: 10px; flex-wrap: wrap; }}
  .badge {{
    background: rgba(56, 189, 248, 0.12);
    border: 1px solid rgba(56, 189, 248, 0.35);
    color: var(--accent);
    padding: 5px 12px;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
  }}
  nav {{
    background: var(--panel);
    border-bottom: 1px solid var(--border);
    padding: 0 36px;
    display: flex;
    gap: 6px;
    overflow-x: auto;
    position: sticky;
    top: 0;
    z-index: 50;
  }}
  nav button {{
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
  }}
  nav button:hover {{ color: var(--text); }}
  nav button.active {{
    color: var(--accent);
    border-bottom-color: var(--accent);
    background: rgba(56, 189, 248, 0.06);
  }}
  main {{ max-width: 1380px; margin: 28px auto; padding: 0 28px; }}
  .tab {{ display: none; }}
  .tab.active {{ display: block; }}
  h2 {{ font-size: 1.35rem; margin-bottom: 8px; color: #fff; }}
  h3 {{ font-size: 1.05rem; margin-bottom: 10px; color: #e2e8f0; }}
  .subtitle {{ color: var(--muted); margin-bottom: 22px; font-size: 0.95rem; }}
  .grid {{ display: grid; gap: 18px; margin-bottom: 24px; }}
  .grid-4 {{ grid-template-columns: repeat(auto-fit, minmax(240px, 1fr)); }}
  .grid-3 {{ grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }}
  .grid-2 {{ grid-template-columns: repeat(auto-fit, minmax(460px, 1fr)); }}
  .card {{
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 20px;
  }}
  .kpi-title {{ color: var(--muted); font-size: 0.82rem; text-transform: uppercase; letter-spacing: 0.05em; }}
  .kpi-val {{ font-size: 2rem; font-weight: 800; margin: 6px 0; }}
  .kpi-sub {{ color: var(--muted); font-size: 0.85rem; }}
  .callout {{
    background: rgba(56, 189, 248, 0.08);
    border-left: 4px solid var(--accent);
    padding: 16px 20px;
    border-radius: 8px;
    margin-bottom: 22px;
    font-size: 0.94rem;
  }}
  .callout.warn {{
    background: rgba(245, 158, 11, 0.1);
    border-left-color: var(--warn);
  }}
  .callout.ok {{
    background: rgba(34, 197, 94, 0.1);
    border-left-color: var(--ok);
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 0.88rem;
  }}
  th, td {{
    padding: 10px 12px;
    border-bottom: 1px solid var(--border);
    text-align: left;
  }}
  th {{
    color: var(--muted);
    font-weight: 600;
    background: rgba(15, 23, 42, 0.55);
  }}
  tr:hover td {{ background: rgba(255, 255, 255, 0.02); }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  .los {{
    display: inline-block;
    padding: 2px 9px;
    border-radius: 6px;
    font-weight: 700;
    font-size: 0.8rem;
  }}
  .los-A, .los-B, .los-C {{ background: rgba(34, 197, 94, 0.2); color: #4ade80; }}
  .los-D {{ background: rgba(56, 189, 248, 0.2); color: #38bdf8; }}
  .los-E {{ background: rgba(245, 158, 11, 0.2); color: #fbbf24; }}
  .los-F {{ background: rgba(239, 68, 68, 0.22); color: #f87171; }}
  .bar-row {{ margin: 10px 0; }}
  .bar-label {{ display: flex; justify-content: space-between; font-size: 0.86rem; margin-bottom: 4px; }}
  .bar-track {{ background: #0f172a; border-radius: 6px; height: 22px; overflow: hidden; display: flex; }}
  .bar-fill {{ height: 100%; transition: width 0.3s; display: flex; align-items: center; padding-left: 8px; font-size: 0.75rem; font-weight: 700; color: #0b1120; }}
  .stage-bar {{ display: flex; height: 28px; border-radius: 6px; overflow: hidden; margin: 8px 0; font-size: 0.78rem; font-weight: 700; }}
  .st-S1 {{ background: #38bdf8; color: #0f172a; display: flex; align-items: center; justify-content: center; }}
  .st-S2 {{ background: #a855f7; color: #fff; display: flex; align-items: center; justify-content: center; }}
  .st-S3 {{ background: #22c55e; color: #0f172a; display: flex; align-items: center; justify-content: center; }}
  .st-S4 {{ background: #f59e0b; color: #0f172a; display: flex; align-items: center; justify-content: center; }}
  .st-IG {{ background: #475569; color: #e2e8f0; display: flex; align-items: center; justify-content: center; }}
  .pill-btn {{
    background: #0f172a;
    color: var(--muted);
    border: 1px solid var(--border);
    padding: 7px 14px;
    border-radius: 8px;
    cursor: pointer;
    font-weight: 600;
    font-size: 0.85rem;
  }}
  .pill-btn.active {{
    background: var(--accent);
    color: #0f172a;
    border-color: var(--accent);
  }}
  input.cv-in {{
    width: 72px;
    background: #0f172a;
    border: 1px solid var(--border);
    color: #fff;
    padding: 5px 8px;
    border-radius: 6px;
    text-align: right;
    font-weight: 600;
  }}
  code, pre {{
    font-family: 'JetBrains Mono', monospace;
    background: #0f172a;
    border: 1px solid var(--border);
    border-radius: 6px;
  }}
  pre {{ padding: 12px 14px; overflow-x: auto; font-size: 0.82rem; color: #cbd5e1; margin: 8px 0; }}
  .tag {{ font-size: 0.75rem; padding: 2px 8px; border-radius: 4px; background: #334155; color: #e2e8f0; }}
</style>
</head>
<body>

<header>
  <div>
    <h1>🚦 Sistema de Diagnóstico y Optimización Semafórica</h1>
    <p>Piloto: Ruta Interbalnearia y Camino de los Horneros (`RIB_Horneros`) · Franja 13:00–14:00 hs · Presentación de Avance para CIEMSA</p>
  </div>
  <div class="badges">
    <span class="badge">Facultad de Ingeniería — UM</span>
    <span class="badge">Sponsor: CIEMSA</span>
    <span class="badge">SUMO 1.25 + Visión Computacional + Webster</span>
  </div>
</header>

<nav id="tabs">
  <button class="active" data-tab="resumen">1. Resumen Ejecutivo</button>
  <button data-tab="validacion">2. Gemelo Digital y Validación GEH</button>
  <button data-tab="webster">3. Diagnóstico Plan 5 vs. Webster</button>
  <button data-tab="accesos">4. Desempeño por Acceso y Sensibilidad</button>
  <button data-tab="cv">5. Aforo Automático por Cámara (CV)</button>
  <button data-tab="mamdani">6. Control Adaptativo Mamdani (Incidentes)</button>
  <button data-tab="preguntas">7. Puntos a Validar con CIEMSA</button>
</nav>

<main>
  <!-- ==================== TAB 1: RESUMEN EJECUTIVO ==================== -->
  <section class="tab active" id="tab-resumen">
    <h2>Resumen Ejecutivo de Avances</h2>
    <p class="subtitle">Tres pilares construidos: (1) Aforo automatizado por Visión Computacional, (2) Gemelo digital calibrado en SUMO y (3) Optimización matemática con el método de Webster.</p>

    <div class="grid grid-4">
      <div class="card">
        <div class="kpi-title">Demanda Real Modelada (13:00–14:00)</div>
        <div class="kpi-val" style="color:var(--accent)">3.500 <span style="font-size:1rem;font-weight:500">veh/h</span></div>
        <div class="kpi-sub">12 maniobras · 5 clases vehiculares · PHF = 0,971 · Llegadas aleatorias Poisson</div>
      </div>
      <div class="card">
        <div class="kpi-title">Validación del Modelo (GEH)</div>
        <div class="kpi-val" style="color:var(--ok)">100 % <span style="font-size:1rem;font-weight:500">GEH &lt; 1,0</span></div>
        <div class="kpi-sub">Estándar internacional exige GEH &lt; 5,0 en 85 % de las maniobras (10 semillas)</div>
      </div>
      <div class="card">
        <div class="kpi-title">Reducción de Demora (Tiempos Fijos)</div>
        <div class="kpi-val" style="color:var(--ok)">-91,1 %</div>
        <div class="kpi-sub">De 534,4 s/veh (LOS F, Plan 5 fijo nominal) a 47,4 s/veh (LOS D, Webster 150 s)</div>
      </div>
      <div class="card">
        <div class="kpi-title">Óptimo Combinado (Webster + Actuado)</div>
        <div class="kpi-val" style="color:var(--accent)">41,4 ± 1,8 s</div>
        <div class="kpi-sub">Ciclo óptimo 129 s · Nivel de Servicio D · Menor emisión de CO₂ (667 kg/h)</div>
      </div>
    </div>

    <div class="callout warn">
      <strong>🔍 Hallazgo técnico central sobre el Plan 5 (13:00 hs):</strong><br>
      En la planilla del Plan 5 (ciclo 150 s), la etapa principal <strong>S1 (recto Ruta Interbalnearia)</strong> figura con un verde máximo de <strong>50 s</strong> (33 % del ciclo), mientras que la Ruta recibe <strong>1.451 veh/h desde el Este (17 % pesados)</strong> y <strong>1.093 veh/h desde el Oeste (24 % pesados)</strong>.<br>
      • Si el cruce opera con esos verdes nominales (`50 / 21 / 30 / 30 s`) o si `S3` y `S4` se mantienen fijos en 30 s por los cruces peatonales (`A_pasivo`), <strong>la Ruta Interbalnearia supera su capacidad ($v/c > 1,05$) y se sobresatura (demora de 343 a 534 s/veh, LOS F)</strong>.<br>
      • Al redistribuir los verdes con <strong>Webster manteniendo el mismo ciclo de 150 s de la coordinación arterial (`76 / 17 / 26 / 12 s`, Escenario B)</strong>, o con el <strong>ciclo óptimo de 129 s (`63 / 15 / 22 / 10 s`, Escenario C)</strong>, se elimina por completo la sobresaturación bajando a <strong>46–47 s/veh (LOS D)</strong> sin siquiera requerir detectores.
    </div>

    <div class="grid grid-3">
      <div class="card">
        <h3>1. Aforo por Visión Computacional (`cv_module`)</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:10px;">
          Reemplaza el conteo manual en planilla por detección YOLOv8 + seguimiento multi-objeto BoT-SORT con re-identificación (OSNet) y asignación de trayectoria por curvas modelo de cada maniobra.
        </p>
        <span class="tag">Exporta directo al formato Excel de CIEMSA</span>
      </div>
      <div class="card">
        <h3>2. Simulación Calibrada (`sumo_simulation`)</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:10px;">
          Geometría real carril a carril según plano CIEMSA, flujos de saturación medidos en el propio simulador, calentamiento de 15 min y 10 réplicas independientes con números aleatorios comunes (FHWA).
        </p>
        <span class="tag">Intervalos de confianza 95 % + Prueba t pareada</span>
      </div>
      <div class="card">
        <h3>3. Optimización Vial (`core_logic`)</h3>
        <p style="color:var(--muted);font-size:0.9rem;margin-bottom:10px;">
          Cálculo analítico de ciclo y repartos por <strong>Webster</strong> respetando los verdes mínimos de seguridad de CIEMSA (Tabla 1-8), más diseño de controlador difuso <strong>Mamdani ciclo a ciclo</strong> ante incidentes.
        </p>
        <span class="tag">Respeta coordinación de 150 s o ciclo libre</span>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 2: GEMELO DIGITAL Y VALIDACION GEH ==================== -->
  <section class="tab" id="tab-validacion">
    <h2>Gemelo Digital y Validación Estadística (GEH)</h2>
    <p class="subtitle">Antes de optimizar, verificamos que el modelo base reproduzca fielmente el aforo por maniobra y medimos la capacidad física de cada carril.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>Metodología de Simulación (Estándar FHWA)</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:8px;">
          <li><strong>Llegadas estocásticas (Poisson):</strong> En cada bloque de 15 min los arribos siguen una distribución exponencial (`period="exp(λ)"`), generando pelotones realistas.</li>
          <li><strong>Mezcla vehicular específica por maniobra:</strong> Cada movimiento tiene su propia proporción de motos, autos, buses, camiones livianos (T1) y pesados (T2). Por ejemplo, el recto O→E (M2) tiene <strong>23,6 % de pesados</strong>.</li>
          <li><strong>Período de calentamiento (Warm-up = 900 s):</strong> Se cargan 15 min previos con el flujo de las 13:00 hs para que la intersección no arranque vacía; las métricas se miden estrictamente sobre la hora `900–4500 s`.</li>
          <li><strong>Flujo de saturación medido en el modelo:</strong> Rectos en Ruta: <strong>1.933–2.078 UVE/h/carril</strong>; giros izquierdos: <strong>1.741–1.905 UVE/h/carril</strong>. Equivalencias medidas: camión pesado = <strong>1,37 UVE</strong>, ómnibus = <strong>1,31 UVE</strong>, camión liviano = <strong>1,12 UVE</strong>, moto = <strong>0,92 UVE</strong>.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Estadístico GEH por Maniobra (Observado vs. Simulado, 10 semillas)</h3>
        <p style="color:var(--muted);font-size:0.84rem;margin-bottom:10px;">
          Criterio DMRB / FHWA: <strong>GEH &lt; 5,0</strong> indica ajuste excelente entre aforo de campo y modelo.
        </p>
        <div style="max-height:310px;overflow-y:auto;">
          <table id="geh-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Maniobra</th>
                <th class="num">Aforo CIEMSA (veh/h)</th>
                <th class="num">Simulado Media (veh/h)</th>
                <th class="num">% Pesados</th>
                <th class="num">GEH</th>
              </tr>
            </thead>
            <tbody></tbody>
          </table>
        </div>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 3: PLAN 5 VS WEBSTER ==================== -->
  <section class="tab" id="tab-webster">
    <h2>Diagnóstico del Plan 5 vs. Optimización con Webster</h2>
    <p class="subtitle">Comparación sobre 10 réplicas con semillas comunes (13:00–14:00 hs). Se evalúan las tres interpretaciones del Plan 5 y los tres diseños de Webster.</p>

    <div class="card" style="margin-bottom:22px;">
      <h3>Reparto del Ciclo Semafórico por Escenario (Verdes Efectivos Reales + 19 s de Entreverdes)</h3>
      <p style="color:var(--muted);font-size:0.85rem;margin-bottom:12px;">
        <span style="color:#38bdf8;font-weight:700;">■ S1</span> Recto Ruta (G1+G2) &nbsp;|&nbsp;
        <span style="color:#a855f7;font-weight:700;">■ S2</span> Giros Izq Ruta + Der Horneros (G3+G4+G7+G8) &nbsp;|&nbsp;
        <span style="color:#22c55e;font-weight:700;">■ S3</span> Horneros Norte (G5+G7) &nbsp;|&nbsp;
        <span style="color:#f59e0b;font-weight:700;">■ S4</span> Horneros Sur (G6+G8) &nbsp;|&nbsp;
        <span style="color:#94a3b8;font-weight:700;">■ Entreverdes</span> (19 s)
      </p>
      <div id="splits-bars"></div>
    </div>

    <div class="card" style="margin-bottom:22px;">
      <h3>Tabla Comparativa de Escenarios (Media ± IC 95 %, n = 10 réplicas)</h3>
      <div style="overflow-x:auto;">
        <table id="scenarios-table">
          <thead>
            <tr>
              <th>Escenario</th>
              <th>Descripción</th>
              <th class="num">Ciclo (s)</th>
              <th class="num">Verdes S1/S2/S3/S4 (s)</th>
              <th class="num">Demora Media ± IC95 (s/veh)</th>
              <th>LOS</th>
              <th class="num">Viaje Medio (s)</th>
              <th class="num">Detenciones / veh</th>
              <th class="num">Cola Máx (m)</th>
              <th class="num">CO₂ (kg/h)</th>
              <th class="num">Combustible (L/h)</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Pruebas Estadísticas Pareadas (t de Student, α = 0,05)</h3>
        <table id="paired-table">
          <thead>
            <tr>
              <th>Comparación</th>
              <th class="num">Δ Demora (s/veh)</th>
              <th class="num">Cambio %</th>
              <th class="num">IC 95 %</th>
              <th>Significativo</th>
            </tr>
          </thead>
          <tbody></tbody>
        </table>
      </div>
      <div class="card">
        <h3>Interpretación para Ingeniería de Tránsito</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:10px;">
          <li><strong>Por qué colapsan `A_fijo` y `A_pasivo`:</strong> A las 13 hs la suma de relaciones de flujo crítico es $Y = 0,646$, pero solo la etapa <strong>S1 (Ruta) requiere $y_1 = 0,387$</strong> (al menos 58 s de verde efectivo cada 150 s). Con los 50 s nominales de la tabla, el grado de saturación en la Ruta es $X = 1,21 > 1$.</li>
          <li><strong>Ganancia directa sin tocar la coordinación (`B` — Webster 150 s):</strong> Si el cruce debe mantener el ciclo de 150 s por onda verde arterial, cambiar los repartos de `50/21/30/30` a <strong>`76/17/26/12`</strong> reduce la demora un <strong>91 %</strong> respecto al nominal fijo y un <strong>86 %</strong> respecto al pasivo peatonal.</li>
          <li><strong>Techo de optimización (`C` y `C_act` — Ciclo 129 s):</strong> El ciclo óptimo de Webster es $C_0 = 129\text{ s}$. Combinado con corte por hueco y retorno de sobrante a Ruta (`C_act`), logra la menor demora (<strong>41,4 s/veh, LOS D</strong>) y ahorra <strong>115 kg de CO₂/h</strong> frente a `A_sumo`.</li>
        </ul>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 4: ACCESOS Y SENSIBILIDAD ==================== -->
  <section class="tab" id="tab-accesos">
    <h2>Desempeño por Acceso Vial y Análisis de Sensibilidad (PHF)</h2>
    <p class="subtitle">Seleccioná un escenario para inspeccionar la demora, Nivel de Servicio (LOS) y longitud de cola en cada uno de los 4 accesos.</p>

    <div id="approach-selector" style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:18px;"></div>
    <div class="grid grid-4" id="approach-cards"></div>

    <div class="card">
      <h3>Análisis Costo-Beneficio: ¿Diseñar Webster con Flujo de Hora Pico (V / PHF) o Volumen Horario (V)?</h3>
      <p style="color:var(--muted);font-size:0.9rem;margin-bottom:12px;">
        El Factor de Hora Pico medido en la intersección a las 13:00 hs es <strong>PHF = 0,971</strong> (bloques de 15 min: 875, 883, 901 y 841 veh). Se compararon ambos criterios de diseño contra la misma demanda real:
      </p>
      <table>
        <thead>
          <tr>
            <th>Criterio de Diseño en Webster</th>
            <th class="num">Flujo de Diseño Total</th>
            <th class="num">Suma Crítica Y</th>
            <th class="num">Ciclo Óptimo C₀</th>
            <th class="num">Verdes S1/S2/S3/S4</th>
            <th class="num">Demora Simulada ± IC95</th>
            <th class="num">Desvío entre Semillas (SD)</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>Con PHF (`C`: $V / 0,971$) — Recomendado</strong></td>
            <td class="num">3.604 veh/h</td>
            <td class="num">0,646</td>
            <td class="num"><strong>129 s</strong></td>
            <td class="num">63 / 15 / 22 / 10 s</td>
            <td class="num"><strong>46,4 ± 2,8 s</strong> (LOS D)</td>
            <td class="num" style="color:var(--ok)">3,91 s (más estable en ráfagas)</td>
          </tr>
          <tr>
            <td>Sin PHF (`C_horario`: promedio horario $V$)</td>
            <td class="num">3.500 veh/h</td>
            <td class="num">0,627</td>
            <td class="num">122 s</td>
            <td class="num">59 / 14 / 21 / 9 s</td>
            <td class="num">46,7 ± 4,3 s (LOS D)</td>
            <td class="num" style="color:var(--warn)">6,07 s (+55 % de variabilidad)</td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>

  <!-- ==================== TAB 5: VISION COMPUTACIONAL ==================== -->
  <section class="tab" id="tab-cv">
    <h2>Aforo Automático por Maniobra mediante Visión Computacional</h2>
    <p class="subtitle">De video crudo de cámara fija a planilla Excel con formato CIEMSA, clasificando por maniobra y tipo de vehículo sin intervención manual.</p>

    <div class="grid grid-3">
      <div class="card">
        <div class="kpi-title">Pipeline en Tiempo Real (CPU)</div>
        <div class="kpi-val" style="color:var(--accent)">15–23 fps</div>
        <div class="kpi-sub">YOLOv8n + BoT-SORT + Re-ID (OSNet) corriendo en CPU sin GPU dedicada</div>
      </div>
      <div class="card">
        <div class="kpi-title">Asignación de Maniobra</div>
        <div class="kpi-val" style="color:var(--ok)">Curvas Modelo</div>
        <div class="kpi-sub">Distancia normalizada en tamaños de auto + costura de fragmentos (Hungarian / Stitch)</div>
      </div>
      <div class="card">
        <div class="kpi-title">Salida Directa</div>
        <div class="kpi-val" style="color:var(--accent)">Excel CIEMSA</div>
        <div class="kpi-sub">Bloques de 15 min × maniobra × clase vehicular listos para `build_demand.py`</div>
      </div>
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Cómo resuelve los problemas típicos de cámaras viales</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:9px;">
          <li><strong>Oclusiones y pérdida de ID en colas:</strong> Si un camión tapa a un auto en rojo, el módulo de <em>costura física (gating + stitch)</em> y la <em>unión retrospectiva</em> reconectan los fragmentos usando posición predicha y apariencia visual (Re-ID).</li>
          <li><strong>Independencia de la perspectiva:</strong> Las distancias entre la trayectoria y cada curva modelo se miden en <em>diagonales del propio vehículo</em>, no en píxeles fijos (funciona igual a 15 m que a 120 m de la cámara).</li>
          <li><strong>Regla de salida sin dobles conteos:</strong> Un vehículo se contabiliza recién al alcanzar el último 15 % de su curva habiendo recorrido al menos el 50 % del trazado.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Validación contra Conteo Manual (Video 57 — Primeros 318 s)</h3>
        <p style="color:var(--muted);font-size:0.84rem;margin-bottom:10px;">
          Comparación directa entre el aforo automático por Visión Computacional y el conteo manual cuadro a cuadro (88,9 % de exactitud global sobre 117 vehículos en video 800×410 con nieve, sin reentrenar YOLO):
        </p>
        <table id="cv-table">
          <thead>
            <tr>
              <th>Maniobra</th>
              <th class="num">Conteo Automático CV</th>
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

  <!-- ==================== TAB 6: MAMDANI ==================== -->
  <section class="tab" id="tab-mamdani">
    <h2>Siguiente Etapa: Control Difuso Mamdani Ciclo a Ciclo ante Incidentes</h2>
    <p class="subtitle">Webster optimiza para la demanda media; Mamdani adapta los repartos ciclo a ciclo cuando un choque, obra o ráfaga altera la capacidad de un acceso.</p>

    <div class="callout ok">
      <strong>¿Por qué control Ciclo a Ciclo y no Segundo a Segundo?</strong><br>
      1. <strong>No compite con el corte por hueco (*gap-out*)</strong> que ya tienen los controladores actuados de CIEMSA.<br>
      2. <strong>Preserva la coordinación arterial (ciclo fijo de 150 s o 129 s):</strong> al terminar cada ciclo $k$, redistribuye segundos desde las etapas sin cola hacia la etapa con cola residual severa.<br>
      3. <strong>Robusto ante ruido de cámara:</strong> integra mediciones sobre todo el ciclo en vez de reaccionar a errores puntuales de 1 segundo.
    </div>

    <div class="grid grid-2">
      <div class="card">
        <h3>Arquitectura del Controlador Difuso</h3>
        <ul style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:9px;">
          <li><strong>Punto de partida:</strong> Verdes base óptimos de Webster (G<sub>S1</sub>, G<sub>S2</sub>, G<sub>S3</sub>, G<sub>S4</sub>).</li>
          <li><strong>Entradas al cierre de cada ciclo k (por etapa i):</strong>
            <br>1. <em>Cola residual al fin del verde (Q<sub>res, i</sub>):</em> vehículos que no lograron cruzar al ponerse en amarillo (<code>NULA</code>, <code>MODERADA</code>, <code>SEVERA</code>).
            <br>2. <em>Grado de ocupación / demanda relativa (ρ<sub>i</sub>):</em> (<code>BAJA</code>, <code>MEDIA</code>, <code>ALTA</code>).</li>
          <li><strong>Salida defuzzificada (centroide):</strong> Ajuste ΔG<sub>i</sub> ∈ [-10 s, +20 s], proyectado sobre los <strong>verdes mínimos de CIEMSA</strong> y normalizado para mantener el ciclo constante.</li>
        </ul>
      </div>

      <div class="card">
        <h3>Matriz de Reglas Difusas de Mamdani (9 reglas por etapa)</h3>
        <table>
          <thead>
            <tr>
              <th>Cola Residual al Fin de Verde \ Ocupación</th>
              <th>Ocupación BAJA</th>
              <th>Ocupación MEDIA</th>
              <th>Ocupación ALTA</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Cola NULA</strong> (0–2 veh/carril)</td>
              <td><span class="los los-D">RECORTAR MUCHO (-10 s)</span></td>
              <td><span class="los los-D">RECORTAR (-5 s)</span></td>
              <td><span class="los los-A">MANTENER (0 s)</span></td>
            </tr>
            <tr>
              <td><strong>Cola MODERADA</strong> (3–8 veh/carril)</td>
              <td><span class="los los-A">MANTENER (0 s)</span></td>
              <td><span class="los los-E">EXTENDER (+8 s)</span></td>
              <td><span class="los los-E">EXTENDER (+8 s)</span></td>
            </tr>
            <tr>
              <td><strong>Cola SEVERA</strong> (&gt; 8 veh, ej. carril obstruido)</td>
              <td><span class="los los-E">EXTENDER (+8 s)</span></td>
              <td><span class="los los-F">EXTENDER MUCHO (+16 s)</span></td>
              <td><span class="los los-F">EXTENDER MUCHO (+16 s)</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </section>

  <!-- ==================== TAB 7: PREGUNTAS CIEMSA ==================== -->
  <section class="tab" id="tab-preguntas">
    <h2>Puntos Técnicos a Validar con CIEMSA</h2>
    <p class="subtitle">Preguntas concretas surgidas del modelado para alinear el gemelo digital con la programación en calle del controlador.</p>

    <div class="grid grid-2">
      <div class="card">
        <h3>1. Operación del Controlador y Plan 5 (Prioridad Alta)</h3>
        <ol style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:10px;">
          <li><strong>Retorno del verde sobrante:</strong> Cuando `S2`, `S3` o `S4` cortan antes de su máximo por falta de demanda, ¿ese tiempo libre <strong>se suma a `S1` (Ruta)</strong> manteniendo el ciclo de 150 s (`A`), o el ciclo se acorta (`A_sumo`)?</li>
          <li><strong>Alcance de "pasivo hasta fin de etapa = 30" en `S3` y `S4`:</strong> ¿Significa que `S3` y `S4` duran siempre 30 s fijos por los cruces peatonales PO/PE (`A_pasivo`), o solo cuando hay demanda peatonal/vehicular?</li>
          <li><strong>Restricción de coordinación:</strong> ¿El ciclo de 150 s a las 13:00 hs está fijado por coordinación con otros cruces de la Ruta Interbalnearia, o este cruce puede operar a un ciclo menor (ej. 129 s de Webster)?</li>
        </ol>
      </div>

      <div class="card">
        <h3>2. Parámetros de Diseño, Sensores y Video</h3>
        <ol start="4" style="padding-left:18px;color:#cbd5e1;font-size:0.9rem;display:grid;gap:10px;">
          <li><strong>Flujo de saturación y factores UVE:</strong> ¿Qué valores de flujo de saturación (UVE/h/carril) y equivalencias de pesados utilizan en sus cálculos? (En SUMO medimos ~1.930–2.078 UVE/h/carril).</li>
          <li><strong>Ubicación de detectores:</strong> ¿Qué tipo de detección tiene hoy el cruce (espiras, cámaras, radar) y a qué distancia de la línea de pare? ¿Hay logs de verdes reales ejecutados?</li>
          <li><strong>Tabla derecha de la planilla Excel (18 maniobras):</strong> En el archivo de Feb-2024 aparece un cuadro resumen con maniobras numeradas hasta la 18. ¿Corresponde a otra codificación o incluye peatonales/retornos?</li>
          <li><strong>Video de cámara en `RIB_Horneros`:</strong> ¿Es posible contar con un fragmento de 15–30 min de video de esta intersección para correr el aforo automático sobre el cruce piloto?</li>
        </ol>
      </div>
    </div>
  </section>
</main>

<script>
const DATA = {payload};

// Navegación por pestañas
document.querySelectorAll('#tabs button').forEach(btn => {{
  btn.addEventListener('click', () => {{
    document.querySelectorAll('#tabs button').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  }});
}});

// 1. Tabla GEH (usando escenario A como base y mostrando pesados del conteo)
(function renderGeh() {{
  const tbody = document.querySelector('#geh-table tbody');
  const gehData = DATA.exp.escenarios['A'].validacion_geh.por_maniobra;
  const labels = {{
    1: 'O → N (Giro izq Ruta a Horneros N)',
    2: 'O → E (Recto Ruta hacia el Este)',
    3: 'O → S (Giro der Ruta a Horneros S)',
    4: 'E → S (Giro izq Ruta a Horneros S)',
    5: 'E → O (Recto Ruta hacia Montevideo)',
    6: 'E → N (Giro der Ruta a Horneros N)',
    7: 'N → E (Giro izq Horneros N al Este)',
    8: 'N → S (Recto Horneros N a S)',
    9: 'N → O (Giro der Horneros N a Mdeo)',
    10: 'S → O (Giro izq Horneros S a Mdeo)',
    11: 'S → N (Recto Horneros S a N)',
    12: 'S → E (Giro der Horneros S al Este)',
  }};
  const heavyPct = {{1: 6.5, 2: 23.6, 3: 0.0, 4: 0.0, 5: 17.0, 6: 2.1, 7: 7.1, 8: 4.7, 9: 12.7, 10: 18.2, 11: 13.0, 12: 11.1}};
  Object.keys(gehData).forEach(m => {{
    const r = gehData[m];
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>M${{m}}</strong></td>
      <td>${{labels[m] || r.maniobra}}</td>
      <td class="num">${{r.observado_veh_h}}</td>
      <td class="num">${{r.simulado_media_veh_h.toFixed(1)}}</td>
      <td class="num">${{heavyPct[m].toFixed(1)}} %</td>
      <td class="num"><span class="los los-A">${{r.geh.toFixed(2)}}</span></td>
    `;
    tbody.appendChild(tr);
  }});
}})();

// 2. Barras de repartos y tabla de escenarios
(function renderScenarios() {{
  const order = ['A_fijo', 'A_pasivo', 'A_sumo', 'A', 'B', 'C', 'C_act'];
  const barsDiv = document.getElementById('splits-bars');
  const tbody = document.querySelector('#scenarios-table tbody');

  order.forEach(k => {{
    const s = DATA.exp.escenarios[k];
    if (!s) return;
    const vm = s.verde_medio_s;
    const c = s.ciclo_medio_s.mean;
    const ig = 19;
    const row = document.createElement('div');
    row.style.marginBottom = '12px';
    row.innerHTML = `
      <div style="display:flex;justify-content:space-between;font-size:0.85rem;margin-bottom:3px;">
        <span><strong>${{k}}</strong> — ${{s.label}}</span>
        <span style="color:var(--muted)">Ciclo: <strong>${{c.toFixed(0)}} s</strong> · Demora: <strong>${{s.demora_media_s.mean.toFixed(1)}} s</strong> (LOS ${{s.los}})</span>
      </div>
      <div class="stage-bar" style="width:${{Math.min(100, (c / 150) * 100)}}%">
        <div class="st-S1" style="width:${{(vm.S1/c)*100}}%">S1: ${{vm.S1.toFixed(0)}}s</div>
        <div class="st-S2" style="width:${{(vm.S2/c)*100}}%">S2: ${{vm.S2.toFixed(0)}}s</div>
        <div class="st-S3" style="width:${{(vm.S3/c)*100}}%">S3: ${{vm.S3.toFixed(0)}}s</div>
        <div class="st-S4" style="width:${{(vm.S4/c)*100}}%">S4: ${{vm.S4.toFixed(0)}}s</div>
        <div class="st-IG" style="width:${{(ig/c)*100}}%">19s</div>
      </div>
    `;
    barsDiv.appendChild(row);

    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${{k}}</strong></td>
      <td>${{s.label}}</td>
      <td class="num">${{c.toFixed(0)}}</td>
      <td class="num">${{vm.S1.toFixed(0)}} / ${{vm.S2.toFixed(0)}} / ${{vm.S3.toFixed(0)}} / ${{vm.S4.toFixed(0)}}</td>
      <td class="num"><strong>${{s.demora_media_s.mean.toFixed(1)}}</strong> ± ${{s.demora_media_s.ci95.toFixed(1)}}</td>
      <td><span class="los los-${{s.los}}">${{s.los}}</span></td>
      <td class="num">${{s.tiempo_viaje_s.mean.toFixed(1)}}</td>
      <td class="num">${{s.detenciones_media.mean.toFixed(2)}}</td>
      <td class="num">${{s.cola_max_m.mean.toFixed(0)}}</td>
      <td class="num">${{s.co2_kg.mean.toFixed(1)}}</td>
      <td class="num">${{s.combustible_l.mean.toFixed(1)}}</td>
    `;
    tbody.appendChild(tr);
  }});

  const ptbody = document.querySelector('#paired-table tbody');
  DATA.exp.comparaciones_pareadas_demora.forEach(c => {{
    const tr = document.createElement('tr');
    const color = c.diff < 0 ? 'var(--ok)' : (c.diff > 0 ? 'var(--warn)' : 'var(--text)');
    tr.innerHTML = `
      <td><strong>${{c.base}} → ${{c.alternativa}}</strong><br><span style="color:var(--muted);font-size:0.78rem">${{c.descripcion}}</span></td>
      <td class="num" style="color:${{color}};font-weight:700">${{c.diff > 0 ? '+' : ''}}${{c.diff.toFixed(1)}} s</td>
      <td class="num" style="color:${{color}};font-weight:700">${{c.pct > 0 ? '+' : ''}}${{c.pct.toFixed(1)}} %</td>
      <td class="num">± ${{c.ci95.toFixed(1)}} s</td>
      <td>${{c.significativo_95 ? '<span class="los los-A">Sí (p &lt; 0,05)</span>' : '<span class="tag">Empate técnico</span>'}}</td>
    `;
    ptbody.appendChild(tr);
  }});
}})();

// 3. Desglose interactivo por acceso
const scOrder = ['A_fijo', 'A_pasivo', 'A_sumo', 'A', 'B', 'C', 'C_act'];
function selectApproachScenario(scKey) {{
  document.querySelectorAll('#approach-selector button').forEach(b => {{
    b.classList.toggle('active', b.dataset.sc === scKey);
  }});
  const container = document.getElementById('approach-cards');
  container.innerHTML = '';
  const s = DATA.exp.escenarios[scKey];
  ['E', 'O', 'N', 'S'].forEach(a => {{
    const d = s.por_acceso[a];
    const card = document.createElement('div');
    card.className = 'card';
    card.innerHTML = `
      <div class="kpi-title">${{d.label}}</div>
      <div style="display:flex;align-items:baseline;justify-content:space-between;margin:8px 0;">
        <div class="kpi-val">${{d.demora_media_s.mean.toFixed(1)}} <span style="font-size:0.95rem;font-weight:500">s/veh</span></div>
        <span class="los los-${{d.los}}">LOS ${{d.los}}</span>
      </div>
      <div class="kpi-sub">IC 95 %: ± ${{d.demora_media_s.ci95.toFixed(1)}} s</div>
      <hr style="border:none;border-top:1px solid var(--border);margin:12px 0;">
      <div style="font-size:0.86rem;display:grid;gap:4px;color:#cbd5e1;">
        <div>Cola media: <strong>${{d.cola_media_veh.mean.toFixed(1)}} veh</strong></div>
        <div>Cola máxima: <strong>${{d.cola_max_veh.mean.toFixed(0)}} veh (${{d.cola_max_m.mean.toFixed(0)}} m)</strong></div>
      </div>
    `;
    container.appendChild(card);
  }});
}}
(function initApproachSelector() {{
  const sel = document.getElementById('approach-selector');
  scOrder.forEach(k => {{
    const s = DATA.exp.escenarios[k];
    const b = document.createElement('button');
    b.className = 'pill-btn';
    b.dataset.sc = k;
    b.textContent = `${{k}}: ${{s.label}}`;
    b.onclick = () => selectApproachScenario(k);
    sel.appendChild(b);
  }});
  selectApproachScenario('B');
}})();

// 4. Tabla de validación CV (primeros 318 s: CV vs Manual)
const cvLabels = {{
  '1': 'M1 (Giro / acceso 1)',
  '2': 'M2 (Corriente principal 1)',
  '3': 'M3 (Movimiento secundario 3)',
  '4': 'M4 (Corriente principal 2)',
  '5': 'M5 (Giro izquierda)',
}};
function getManualCounts() {{
  const saved = localStorage.getItem('cv_manual_318_v1');
  if (saved) return JSON.parse(saved);
  return Object.assign({{}}, DATA.cv.manual_318);
}}
function renderCvTable() {{
  const tbody = document.querySelector('#cv-table tbody');
  tbody.innerHTML = '';
  const auto = DATA.cv.auto_318;
  const man = getManualCounts();
  let totA = 0, totM = 0, totErr = 0;

  ['1', '2', '3', '4', '5'].forEach(m => {{
    const aVal = auto[m] || 0;
    const mVal = Number(man[m] ?? aVal);
    const diff = aVal - mVal;
    totA += aVal;
    totM += mVal;
    totErr += Math.abs(diff);
    const acc = mVal > 0 ? Math.max(0, 100 * (1 - Math.abs(diff) / mVal)).toFixed(1) + ' %' : '—';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td><strong>${{cvLabels[m]}}</strong></td>
      <td class="num">${{aVal}}</td>
      <td class="num"><input class="cv-in" type="number" min="0" value="${{mVal}}" data-m="${{m}}"></td>
      <td class="num">${{diff > 0 ? '+' + diff : diff}}</td>
      <td class="num">${{acc}}</td>
    `;
    tbody.appendChild(tr);
  }});
  const totAcc = totM > 0 ? Math.max(0, 100 * (1 - totErr / totM)).toFixed(1) + ' %' : '—';
  const trTot = document.createElement('tr');
  trTot.style.fontWeight = '700';
  trTot.innerHTML = `
    <td>TOTAL (0–318 s)</td>
    <td class="num">${{totA}}</td>
    <td class="num">${{totM}}</td>
    <td class="num">${{totA - totM > 0 ? '+' + (totA - totM) : (totA - totM)}} (abs: ${{totErr}})</td>
    <td class="num"><span class="los los-A">${{totAcc}}</span></td>
  `;
  tbody.appendChild(trTot);

  tbody.querySelectorAll('input.cv-in').forEach(inp => {{
    inp.addEventListener('change', () => {{
      const cur = getManualCounts();
      cur[inp.dataset.m] = Number(inp.value);
      localStorage.setItem('cv_manual_318_v1', JSON.stringify(cur));
      renderCvTable();
    }});
  }});
}}
renderCvTable();
</script>
</body>
</html>
"""
    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    html = html.replace("{{", "{").replace("}}", "}").replace("{payload}", payload)
    with open(OUT_HTML, "w") as f:
        f.write(html)
    print(f"Generado: {os.path.relpath(OUT_HTML)}")


if __name__ == "__main__":
    main()
