import { COLUMN_LABELS, SHOW_TIME_ONLY, TIMESTAMP_FIELD } from "../config";

/* Days ------------------------------------------------------------- */

export const dayOf = (row) => String(row[TIMESTAMP_FIELD] ?? "").slice(0, 10);

const timeOf = (value) => String(value).slice(11, 16) || String(value);

// Every day that appears in any loaded table, oldest first.
export function getDays(results) {
  const days = new Set();
  Object.values(results).forEach((r) => {
    if (r.status === "done") r.rows.forEach((row) => dayOf(row) && days.add(dayOf(row)));
  });
  return [...days].sort();
}

export function formatDay(day) {
  const [y, m, d] = day.split("-").map(Number);
  return new Date(y, m - 1, d).toLocaleDateString(undefined, {
    weekday: "short",
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

/* Columns and cells ------------------------------------------------ */

export function getColumns(rows) {
  const keys = [];
  rows.forEach((row) =>
    Object.keys(row).forEach((key) => {
      if (!keys.includes(key)) keys.push(key);
    })
  );
  return keys;
}

export function labelFor(key) {
  if (SHOW_TIME_ONLY && key === TIMESTAMP_FIELD) return "Time";
  if (COLUMN_LABELS[key]) return COLUMN_LABELS[key];
  const words = key
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[_-]+/g, " ")
    .trim()
    .toLowerCase();
  return words.charAt(0).toUpperCase() + words.slice(1);
}

function formatValue(value) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "number") return value.toLocaleString();
  if (typeof value === "boolean") return value ? "Yes" : "No";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}

export function formatCell(key, value) {
  if (SHOW_TIME_ONLY && key === TIMESTAMP_FIELD) return timeOf(value);
  return formatValue(value);
}

export function isNumeric(rows, key) {
  return rows.every((r) => r[key] == null || typeof r[key] === "number");
}
