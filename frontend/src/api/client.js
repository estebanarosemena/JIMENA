// Single place where the frontend talks to the backend (REST over HTTP and JSON).
// Components never call fetch directly: they use the functions exported here.

const BASE_URL = "/api";
const TOKEN_KEY = "appointment-manager-token";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

let onUnauthorized = () => {};
export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler;
};

export const getToken = () => sessionStorage.getItem(TOKEN_KEY);
export const setToken = (token) =>
  token ? sessionStorage.setItem(TOKEN_KEY, token) : sessionStorage.removeItem(TOKEN_KEY);

function messageFrom(body) {
  if (!body || !body.detail) return "Unexpected error. Please try again.";
  if (typeof body.detail === "string") return body.detail;
  // FastAPI validation errors arrive as a list of {loc, msg}.
  return body.detail.map((item) => `${item.loc.slice(1).join(".")}: ${item.msg}`).join("; ");
}

async function request(path, { method = "GET", body, params } = {}) {
  const query = params
    ? "?" + new URLSearchParams(Object.entries(params).filter(([, v]) => v !== "" && v != null))
    : "";
  const headers = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const response = await fetch(`${BASE_URL}${path}${query}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token) onUnauthorized();
    throw new ApiError(response.status, messageFrom(data));
  }
  return data;
}

export const api = {
  login: (username, password) => request("/auth/login", { method: "POST", body: { username, password } }),
  me: () => request("/auth/me"),

  listCustomers: (q) => request("/customers", { params: { q } }),
  createCustomer: (customer) => request("/customers", { method: "POST", body: customer }),
  deleteCustomer: (id) => request(`/customers/${id}`, { method: "DELETE" }),

  listServices: () => request("/services"),
  createService: (service) => request("/services", { method: "POST", body: service }),
  deleteService: (id) => request(`/services/${id}`, { method: "DELETE" }),

  listResources: () => request("/resources"),

  listAppointments: (params) => request("/appointments", { params }),
  createAppointment: (appointment) => request("/appointments", { method: "POST", body: appointment }),
  cancelAppointment: (id) => request(`/appointments/${id}/cancel`, { method: "PATCH" }),
};
