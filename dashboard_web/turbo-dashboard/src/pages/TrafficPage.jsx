import { useState } from "react";
import { fetchSimulatedTraffic, fetchTraffic } from "../api/traffic";
import { Button, DataCard, DayPicker, TrafficSignal } from "../components";
import { getDays } from "../lib/tableUtils";

// One entry per table. Add more any time.
// (accent classes are written out in full so Tailwind sees them)
const TABLES = [
  {
    id: "traffic",
    title: "Traffic data",
    note: "Recorded at the intersection",
    load: fetchTraffic,
    bar: "bg-emerald-500",
    chip: "bg-emerald-100 text-emerald-800",
  },
  {
    id: "simulated",
    title: "Simulated traffic data",
    note: "Output of the simulation",
    load: fetchSimulatedTraffic,
    bar: "bg-amber-400",
    chip: "bg-amber-100 text-amber-900",
  },
];

export default function TrafficPage() {
  // results[tableId] = { status: "loading" | "done" | "error", rows, error }
  const [results, setResults] = useState({});
  const [loading, setLoading] = useState(false);
  const [day, setDay] = useState("");

  async function handleLoad() {
    setLoading(true);
    setResults(Object.fromEntries(TABLES.map((t) => [t.id, { status: "loading" }])));

    // allSettled: if one table fails, the other still shows.
    const settled = await Promise.allSettled(TABLES.map((t) => t.load()));

    const next = Object.fromEntries(
      TABLES.map((table, i) => {
        const outcome = settled[i];
        return [
          table.id,
          outcome.status === "fulfilled"
            ? { status: "done", rows: outcome.value }
            : { status: "error", error: outcome.reason?.message || "Could not load this table." },
        ];
      })
    );

    setResults(next);
    // Keep the chosen day if it still exists, otherwise jump to the latest day.
    const days = getDays(next);
    setDay((current) => (days.includes(current) ? current : days[days.length - 1] ?? ""));
    setLoading(false);
  }

  const hasStarted = Object.keys(results).length > 0;
  const days = getDays(results);

  return (
    <div className="min-h-screen bg-[#e6e9eb] font-sans text-zinc-900">
      <header className="bg-[#1d2227] pb-16 pt-10 text-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between gap-6 px-5">
          <div>
            <h1 className="text-3xl font-bold tracking-tight sm:text-4xl">Intersección Cno. Horneros x RIB</h1>
            <p className="mt-2 max-w-md text-zinc-300">
              Comparación de simulación contra datos históricos
            </p>
          </div>
          <TrafficSignal lit="green" />
        </div>
      </header>

      <main className="mx-auto -mt-8 max-w-4xl px-5 pb-16">
        <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl bg-white p-4 shadow-md ring-1 ring-black/5">
          <Button onClick={handleLoad} disabled={loading}>
            {loading ? "Loading…" : hasStarted ? "Reload tables" : "Load tables"}
          </Button>
          {days.length > 0 && <DayPicker days={days} day={day} onChange={setDay} />}
        </div>

        {!hasStarted && (
          <p className="mt-6 text-zinc-600">
            Nothing loaded yet. Select “Load tables” to fetch both data sets.
          </p>
        )}

        <div className="mt-6 flex flex-col gap-6">
          {TABLES.map((table) => (
            <DataCard key={table.id} table={table} result={results[table.id]} day={day} />
          ))}
        </div>
      </main>
    </div>
  );
}
