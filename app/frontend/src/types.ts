// Tipos que reflejan exactamente el contrato HTTP del backend (app/backend/taller/main.py).

/** GET /api/assistant → 200 */
export type Assistant = {
  name: string;
  color: string;
  emoji: string;
  welcome: string;
  examples: string[];
  configHash: string;
};

/** Una fuente que respalda la respuesta: documento, página y pasaje. */
export type Citation = {
  text: string;
  source: string;
  page: number | null;
  uri: string;
  /** URL original de una fuente web (http/https); `null` en las fuentes de S3. */
  url: string | null;
  /** Trozos de la respuesta que respalda esta fuente (para colocar las marcas). */
  supports: string[];
};

/** Un fragmento recuperado de la Knowledge Base, con su puntuación. */
export type RetrievedChunk = {
  text: string;
  source: string;
  score: number | null;
};

/** Lo que se envió a Bedrock y lo que devolvió (para el panel de la Tarea 7). */
export type BedrockTrace = {
  request: Record<string, unknown>;
  retrieved: RetrievedChunk[];
  latencyMs: number;
};

/** POST /api/ask → 200 */
export type AskResponse = {
  answer: string;
  grounded: boolean;
  citations: Citation[];
  sessionId: string | null;
  configHash: string;
  sessionReset: boolean;
  bedrock: BedrockTrace;
};

export type AskRequest = {
  question: string;
  sessionId?: string | null;
  configHash?: string | null;
};

export type ErrorKind = "config" | "credentials" | "knowledge_base" | "model" | "throttled" | "unknown";

/** Cualquier respuesta de error: `{error: {...}}`. */
export type ApiError = {
  error: {
    kind: ErrorKind;
    message: string;
    detail?: string | null;
    /** Solo en los errores de configuración (422). */
    field?: string | null;
    line?: number | null;
  };
};

export function isApiError(value: unknown): value is ApiError {
  return typeof value === "object" && value !== null && "error" in value;
}
