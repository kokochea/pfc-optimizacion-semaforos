import { post } from "./requests";
import { BACKEND_URL } from "../config";

const LOGIN_ENDPOINT = `${BACKEND_URL}/users/login`;


export async function login({ email, password }) {

 try {

    const response = await post(LOGIN_ENDPOINT, { email, password });
    if (response && response.token) {
      sessionStorage.setItem("authToken", response.token);
    }
    return response;

  } catch (error) {

    if (error.status === 401 || error.status === 403) {
      throw new Error("Email or password is incorrect.");
    }
    throw error;

  }

} 