import { BACKEND_URL } from "../config";
import { post } from "./requests";

// Dispara la simulacion en el backend y no espera ningun resultado.
// incident es opcional: si es "" no se manda.
export function runSimulation({ scenario, day, seed, incident }) {
  return post(`${BACKEND_URL}/simulate`, {
    scenario,
    day,
    seed,
    incident: incident || undefined,
  });
}