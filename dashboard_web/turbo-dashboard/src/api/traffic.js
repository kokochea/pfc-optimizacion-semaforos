import { get } from "./client";

/****** mamoneadas ******/
const fakeDelay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
/****** mamoneadas ******/

const ENDPOINTS = {
  traffic: "/api/traffic", // replace with your real endpoints
  simulated: "/api/traffic/simulated",
};

/* ---- Dummy data: delete once the real API is connected ----------- */
/* Field names here are guesses. Use whatever your API returns.        */

const HOURLY_VEHICLES = [320, 540, 820, 1450, 1120, 760, 690, 710, 980, 1380, 1210, 880];

// Builds two days of hourly rows (06:00 to 17:00). You can replace this
// with plain arrays of objects.
function makeDummy({ cycle, green, factor }) {
  return ["2026-10-14", "2026-10-15"].flatMap((day, d) =>
    HOURLY_VEHICLES.map((vehicles, i) => ({
      timestamp: `${day} ${String(6 + i).padStart(2, "0")}:00`,
      cycle_seconds: cycle,
      green_seconds: green,
      vehicles_per_hour: Math.round(vehicles * factor * (d === 0 ? 0.93 : 1)),
    }))
  );
}

const DUMMY_TRAFFIC = makeDummy({ cycle: 90, green: 40, factor: 1 });
const DUMMY_SIMULATED = makeDummy({ cycle: 120, green: 55, factor: 1.04 });

/* ---- Requests ----------------------------------------------------- */

async function load(endpoint, dummyRows) {
    await fakeDelay(500 + Math.random() * 600);
    return dummyRows;
  // const data = await get(endpoint);
  // return data;
}

export const fetchTraffic = () => load(ENDPOINTS.traffic, DUMMY_TRAFFIC);

export const fetchSimulatedTraffic = () => load(ENDPOINTS.simulated, DUMMY_SIMULATED);