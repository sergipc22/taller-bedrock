import { CircleAlert, Clock } from "lucide-react";

import type { ApiError, ErrorKind } from "../types";

export const THROTTLED_TEXT =
  "Hay mucha gente preguntando a la vez: espera unos segundos y vuelve a intentarlo";

/** Titular por tipo de error. El backend añade debajo qué hacer exactamente. */
const HEADINGS: Record<ErrorKind, string> = {
  config: "Hay un error en config.yaml",
  credentials: "Problema con tus credenciales de AWS",
  knowledge_base: "No encuentro tu base de conocimiento",
  model: "El modelo no está disponible",
  throttled: THROTTLED_TEXT,
  unknown: "No he podido responder",
};

export function ErrorNotice({ error }: { error: ApiError["error"] }) {
  const throttled = error.kind === "throttled";
  const Icon = throttled ? Clock : CircleAlert;
  const where = [error.field && `campo ${error.field}`, error.line && `línea ${error.line}`]
    .filter(Boolean)
    .join(", ");

  return (
    <div
      role="alert"
      className={
        throttled
          ? "rounded-md border border-notice-rule bg-notice px-4 py-3 text-notice-ink"
          : "rounded-md border border-danger-rule bg-danger-soft px-4 py-3 text-ink"
      }
    >
      <p className="flex items-start gap-2 font-bold">
        <Icon
          aria-hidden
          strokeWidth={2.25}
          className={`mt-[0.2rem] size-[1.125rem] shrink-0 ${throttled ? "" : "text-danger"}`}
        />
        <span>{HEADINGS[error.kind] ?? HEADINGS.unknown}</span>
      </p>
      {!throttled && (
        <div className="mt-1 pl-[1.625rem] leading-relaxed">
          <p>{error.message}</p>
          {where && <p className="mt-1 text-sm text-muted">En config.yaml: {where}</p>}
          {error.kind === "config" && <p className="mt-2 font-semibold">Corrige config.yaml y recarga la página</p>}
          {error.detail && (
            <p className="mt-2 font-mono text-sm break-words text-muted">{error.detail}</p>
          )}
        </div>
      )}
    </div>
  );
}
