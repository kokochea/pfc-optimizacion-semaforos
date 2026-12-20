import { useState } from "react";
import { useNavigate } from "react-router";
import { runSimulation } from "../api/simulation";
import { Button, TrafficSignal } from "../components";

// Claves de SCENARIOS (scenarios.py) e INCIDENTS (incidents.py).
// Si agregás uno ahí, hay que sumarlo acá y en simulation.scenarios / simulation.incidents del backend.
const SCENARIO_GROUPS = [
  {
    group: "Principales",
    items: [
      { value: "A_fijo", label: "Plan 5 CIEMSA (tiempos fijos nominales)", desc: "Ciclo 150 s con verdes nominales de la tabla (50/21/30/30) a tiempos fijos." },
      { value: "A_pasivo", label: "Plan 5 CIEMSA (coordinado, S3/S4 pasivos 30 s)", desc: "Ciclo 150 s; S2 corta por hueco pero S3 y S4 duran 30 s por peatones (pasivo hasta fin de etapa)." },
      { value: "A", label: "Plan 5 CIEMSA (coordinado-actuado, sobrante a Ruta)", desc: "Ciclo fijo 150 s; S2-S4 cortan por hueco y todo el tiempo sobrante se asigna a S1 (Ruta)." },
      { value: "B", label: "Webster ciclo 150 s (tiempos fijos)", desc: "Mismo ciclo de coordinación (150 s), repartos optimizados por Webster (76/17/26/12). Sin detectores." },
      { value: "C", label: "Webster ciclo óptimo 129 s (tiempos fijos)", desc: "Ciclo (129 s) y repartos (63/15/22/10) óptimos de Webster a tiempos fijos." },
      { value: "C_act", label: "Webster ciclo óptimo 129 s + actuado", desc: "Ciclo óptimo de Webster (129 s) con margen de actuación (+3 s en S2-S4) y retorno de sobrante a S1." },
    ],
  },
  {
    group: "Sensibilidad",
    items: [
      { value: "A_sumo", label: "Plan 5: actuado libre de SUMO (sin coordinación)", desc: "Actuado nativo de SUMO: si sobra verde el ciclo se acorta (~113 s, rompe coordinación)." },
      { value: "C_horario", label: "Webster ciclo óptimo (volumen horario sin PHF)", desc: "Como C pero diseñado con el volumen promedio de la hora (ciclo 122 s)." },
    ],
  },
  {
    group: "Mamdani",
    items: [
      { value: "A_traci", label: "Plan 5 actuado ejecutado por el controlador de Mamdani (control, sin Mamdani)", desc: "Igual que A, pero con MamdaniSplits(adapt=False): verifica que el ejecutor no cambia nada." },
      { value: "B_traci", label: "Webster 150 s ejecutado por TraCI (control, sin Mamdani)", desc: "Mismo plan que B, pero ejecutado por el controlador TraCI que usa Mamdani (verifica que el ejecutor no cambia nada)." },
      { value: "A_mamdani", label: "Plan 5 coordinado-actuado + Mamdani", desc: "Como A (S2-S4 cortan por hueco, sobrante a Ruta), con Mamdani ajustando cada ciclo los topes de S2-S4 y el punto de cedencia de S1." },
      { value: "B_mamdani", label: "Webster 150 s + Mamdani (ciclo a ciclo)", desc: "Ciclo fijo 150 s; Mamdani ajusta los repartos de Webster cada ciclo según cola residual y grado de saturación." },
      { value: "B_mamdani_v0", label: "Webster 150 s + Mamdani versión 1 (run_mamdani.py)", desc: "Primera implementación (referencia): ajustes acumulativos, cola máxima durante el verde por acceso." },
    ],
  },
];

const SCENARIOS = SCENARIO_GROUPS.flatMap((g) => g.items);

const INCIDENTS = [
  { value: "", label: "Sin incidente" },
  { value: "carril_E", label: "carril_E: auto detenido en el carril derecho de la Ruta, desde el este" },
];

const SEEDS = Array.from({ length: 10 }, (_, i) => i + 1);

const fieldLabel = "flex flex-col gap-1 text-sm font-medium text-zinc-700";
const fieldControl =
  "rounded-lg border border-zinc-300 bg-white px-3 py-2 text-base text-zinc-900 shadow-sm focus:outline-none focus:ring-2 focus:ring-zinc-400 disabled:bg-zinc-100 disabled:text-zinc-400";

const today = () => new Date().toLocaleDateString("en-CA"); // YYYY-MM-DD en hora local

export default function SimulationPage() {
  const navigate = useNavigate();

  const [scenario, setScenario] = useState("A");
  const [day, setDay] = useState(today());
  const [seed, setSeed] = useState(1);
  const [incident, setIncident] = useState("");

  const [status, setStatus] = useState({ state: "idle" }); // idle | sending | sent | error

  const selected = SCENARIOS.find((s) => s.value === scenario);
  const canRun = day !== "" && status.state !== "sending";

  async function handleRun() {
    if (!canRun) return;
    setStatus({ state: "sending" });
    try {
      await runSimulation({ scenario, day, seed, incident });
      setStatus({ state: "sent" });
    } catch (err) {
      setStatus({ state: "error", error: err.message || "No se pudo enviar la solicitud." });
    }
  }

  return (
    <div className="min-h-screen bg-[#e6e9eb] font-sans text-zinc-900">
      <header className="bg-[#1d2227] pb-16 pt-10 text-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-6 px-5">
          <div>
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Correr una simulación</h1>
            <p className="mt-2 max-w-md text-zinc-300">
              Elegí los parámetros y lanzá la simulación en SUMO
            </p>
          </div>
          <TrafficSignal lit="green" />
        </div>
      </header>

      <main className="mx-auto -mt-8 max-w-4xl px-5 pb-16">
        <div className="flex flex-wrap items-end gap-4 rounded-2xl bg-white p-4 shadow-md ring-1 ring-black/5">
          <label className={fieldLabel}>
            Escenario
            <select
              value={scenario}
              onChange={(e) => setScenario(e.target.value)}
              className={fieldControl}
            >
              {SCENARIO_GROUPS.map((g) => (
                <optgroup key={g.group} label={g.group}>
                  {g.items.map((s) => (
                    <option key={s.value} value={s.value}>
                      {s.value}
                    </option>
                  ))}
                </optgroup>
              ))}
            </select>
          </label>

          <label className={fieldLabel}>
            Incidente
            <select
              value={incident}
              onChange={(e) => setIncident(e.target.value)}
              className={fieldControl}
            >
              {INCIDENTS.map((i) => (
                <option key={i.value} value={i.value}>
                  {i.value === "" ? i.label : i.value}
                </option>
              ))}
            </select>
          </label>

          <label className={fieldLabel}>
            Fecha
            <input
              type="date"
              lang="es"
              value={day}
              onChange={(e) => setDay(e.target.value)}
              className={fieldControl}
            />
          </label>

          <label className={fieldLabel}>
            Semilla
            <select
              value={seed}
              onChange={(e) => setSeed(Number(e.target.value))}
              className={fieldControl}
            >
              {SEEDS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>

          <Button onClick={handleRun} disabled={!canRun}>
            {status.state === "sending" ? "Enviando…" : "Correr simulación"}
          </Button>
          <Button onClick={() => navigate("/traffic")}>Volver</Button>
        </div>

        {selected && (
          <p className="mt-4 text-sm text-zinc-700">
            <span className="font-semibold">{selected.label}.</span> {selected.desc}
          </p>
        )}
        {incident && (
          <p className="mt-2 text-sm text-zinc-700">
            {INCIDENTS.find((i) => i.value === incident)?.label}
          </p>
        )}

        {status.state === "sent" && (
          <p className="mt-4 text-sm text-emerald-700">Solicitud de simulación enviada.</p>
        )}
        {status.state === "error" && (
          <p className="mt-4 text-sm text-red-600">{status.error}</p>
        )}
      </main>
    </div>
  );
}
