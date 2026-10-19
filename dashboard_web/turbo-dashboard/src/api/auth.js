import { USE_DUMMY_DATA, fakeDelay, post } from "./client";

const LOGIN_ENDPOINT = "/api/login"; // replace with your real endpoint

// Dummy credentials, only used while USE_DUMMY_DATA is true.
const DUMMY_USER = { email: "mamon", password: "123" };

export async function login({ email, password }) {
  if (USE_DUMMY_DATA) {
    await fakeDelay(900);
    if (email === DUMMY_USER.email && password === DUMMY_USER.password) {
      return { token: "dummy-token", user: { email } };
    }
    throw new Error("Email or password is incorrect.");
  }

  try {
    // Expected response: { token: "...", user: { ... } }
    return await post(LOGIN_ENDPOINT, { email, password });
  } catch (error) {
    if (error.status === 401 || error.status === 403) {
      throw new Error("Email or password is incorrect.");
    }
    throw error;
  }
}