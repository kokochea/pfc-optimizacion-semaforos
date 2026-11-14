export const BACKEND_URL = import.meta.env.VITE_TURBO_BACKEND;

// Shared settings for the traffic tables.

// The field that holds each row's date and time. The first 10 characters
// must be the day, e.g. "2026-10-15 08:00" or "2026-10-15T08:00:00".
export const TIMESTAMP_FIELD = "timestamp";

// true: the timestamp column shows only the time (the day is already picked).
export const SHOW_TIME_ONLY = true;

// Optional: nicer headers for specific fields. Any field not listed here
// still gets a header made from its name (vehicles_per_hour -> "Vehicles per hour").
export const COLUMN_LABELS = {
  vehicles_per_hour: "Vehicles per hour",
  cycle_seconds: "Cycle (s)",
  green_seconds: "Green (s)",
};
