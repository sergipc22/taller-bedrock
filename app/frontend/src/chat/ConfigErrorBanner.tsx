import { FileWarning, RotateCw } from "lucide-react";

import type { ApiError } from "../types";

/** Si config.yaml no se puede leer, no hay chat: la página entera explica qué corregir. */
export function ConfigErrorBanner({ error }: { error: ApiError["error"] }) {
  return (
    <main className="grid min-h-dvh place-items-center bg-ground px-6 py-12">
      <section
        role="alert"
        className="w-full max-w-xl rounded-lg border border-rule bg-surface p-8 shadow-[0_1px_3px_rgb(22_24_29/0.08),0_8px_24px_-8px_rgb(22_24_29/0.12)]"
      >
        <FileWarning aria-hidden className="size-8 text-danger" strokeWidth={1.75} />
        <h1 className="mt-4 text-2xl leading-tight font-bold text-balance">config.yaml tiene un error</h1>
        <p className="mt-3 text-[1.0625rem] leading-relaxed text-ink-soft">{error.message}</p>

        {(error.field || error.line) && (
          <dl className="mt-5 grid grid-cols-[auto_1fr] gap-x-6 gap-y-1.5 rounded-md bg-ground px-4 py-3">
            {error.field && (
              <>
                <dt className="text-sm text-muted">Campo</dt>
                <dd className="font-mono text-sm font-medium">{error.field}</dd>
              </>
            )}
            {error.line && (
              <>
                <dt className="text-sm text-muted">Línea</dt>
                <dd className="font-mono text-sm font-medium tabular-nums">{error.line}</dd>
              </>
            )}
          </dl>
        )}

        <p className="mt-6 font-semibold">Corrige config.yaml y recarga la página</p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="pressable mt-4 inline-flex items-center gap-2 rounded-md bg-ink px-4 py-2.5 font-semibold text-white hover:bg-ink-soft"
        >
          <RotateCw aria-hidden className="size-4" strokeWidth={2.25} />
          Recargar
        </button>
      </section>
    </main>
  );
}
