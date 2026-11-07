import { post } from "./requests";

const ENDPOINT = `${BACKEND_URL}/data/wazzat`;

function toIsoDate(date) {
  if (typeof date === "string") return date;
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export async function fetchTraffic(date, source) {
  const body = {
    recordDate: toIsoDate(date),
    source,                       
  };
  return post(ENDPOINT, body);
}