import { BACKEND_URL } from "../config";
import { get, post } from "./requests";

export function fetchSources(){
  return get(`${BACKEND_URL}/data/sources`)
}

function toIsoDate(date) {
  if (typeof date === "string") return date;
  const y = date.getF
ullYear();
  const m = String(date.getMonth() + 1).padStart(2, "0");
  const d = String(date.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}

export async function fetchTraffic(date, source) {
  const body = {
    recordDate: toIsoDate(date),
    source,                       
  };
  return post(`${BACKEND_URL}/data/wazzat`, body);
}