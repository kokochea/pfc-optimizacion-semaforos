import { BACKEND_URL } from "../config";
import { post } from "./requests";

export function runSimulation({ scenario, day, seed, incident }) {
  return post(`${BACKEND_URL}/simulate`, {
    scenario,
    day,
    seed,
    incident: incident || undefined,
  });
}