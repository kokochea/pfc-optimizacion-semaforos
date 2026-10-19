// Shared request code

/****** mamoneadas ******/
export const USE_DUMMY_DATA = true;
export const fakeDelay = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
/****** mamoneadas ******/

let authToken = null;
// Call after successful login. Every later request sends token.
export function setAuthToken(token) {
  authToken = token;
}

/****** Abstract http request function ******/
async function send(method, path, body) {
  const response = await fetch(path, {
    method,
    headers: {
      ...(body !== undefined && { "Content-Type": "application/json" }),
      ...(authToken && { Authorization: `Bearer ${authToken}` }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });

  // Empty or non-JSON replies (like a 204) just give null.
  let data = null;
  try {
    data = await response.json();
  } catch {}

  if (!response.ok) {
    const error = new Error(data?.message || `Request failed (${response.status})`);
    error.status = response.status;
    throw error;
  }
  return data;
}
/****** Abstract http request function ******/

export const get = (path) => send("GET", path);
export const post = (path, body) => send("POST", path, body);
