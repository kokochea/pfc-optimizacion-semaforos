import Alert from "./Alert";
import DataTable from "./DataTable";

// One table card: title and loading / error / empty states.
// `table` comes from TABLES in TrafficPage, `result` is { status, rows, error }.
export default function DataCard({ table, result, onlyHour13 = false }) {
  if (!result) return null;

  const done = result.status === "done";
  // `result.rows` stays whole (DataTable uses it for the columns); only the shown rows are filtered.
  const rows = done
    ? onlyHour13
      ? result.rows.filter((row) => Number(row.hour) === 13)
      : result.rows
    : [];

  return (
    <section className="overflow-hidden rounded-2xl bg-white shadow-sm ring-1 ring-black/5">
      <div className={`h-1.5 ${table.bar}`} />

      <div className="px-5 pb-3 pt-4">
        <h2 className="text-lg font-semibold">{table.title}</h2>
      </div>

      <div className="px-5 pb-5">
        {result.status === "loading" && <p className="text-zinc-500">Cargando…</p>}

        {result.status === "error" && (
          <Alert>{result.error}. Revisá el endpoint en api/traffic.js y probá de nuevo.</Alert>
        )}

        {done && result.rows.length === 0 && (
          <p className="text-zinc-500">Esta tabla no devolvió filas.</p>
        )}

        {done && result.rows.length > 0 && rows.length === 0 && (
          <p className="text-zinc-500">No hay lectura para la hora 13 en este día.</p>
        )}

        {done && rows.length > 0 && <DataTable rows={rows} allRows={result.rows} />}
      </div>
    </section>
  );
}
