import type { ApiError, AskRequest, AskResponse, Assistant } from "./types";

const OFFLINE: ApiError = {
  error: {
    kind: "unknown",
    message: "No se puede contactar con la app: comprueba que sigue arrancada en el Codespace.",
    detail: null,
  },
};

/** Hace la petición y devuelve el cuerpo, o un ApiError si algo falla por el camino. */
async function request<T>(url: string, init?: RequestInit): Promise<T | ApiError> {
  let response: Response;
  try {
    response = await fetch(url, init);
  } catch {
    return OFFLINE;
  }
  try {
    return (await response.json()) as T | ApiError;
  } catch {
    return {
      error: {
        kind: "unknown",
        message: "La app ha devuelto una respuesta que no se entiende: recarga la página.",
        detail: `HTTP ${response.status}`,
      },
    };
  }
}

export function getAssistant(): Promise<Assistant | ApiError> {
  return request<Assistant>("/api/assistant");
}

export function ask(body: AskRequest): Promise<AskResponse | ApiError> {
  return request<AskResponse>("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
}
