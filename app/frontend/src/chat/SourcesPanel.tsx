import { ArrowUpRight } from "lucide-react";
import { useState } from "react";

import type { Citation } from "../types";

const COLLAPSE_AFTER = 320;
/** Caracteres finales de la etiqueta que no se separan del icono de enlace externo. */
const GLUED_TAIL = 6;

export function sourceId(turnId: number, number: number): string {
  return `fuente-${turnId}-${number}`;
}

/** Solo se enlazan URL http/https bien formadas; cualquier otra cosa queda como texto. */
function webUrl(url: string | null): string | null {
  if (!url) return null;
  try {
    const { protocol } = new URL(url);
    return protocol === "http:" || protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}

function Ficha({
  id,
  number,
  citation,
  active,
}: {
  id: string;
  number: number;
  citation: Citation;
  active: boolean;
}) {
  const [expanded, setExpanded] = useState(false);
  const long = citation.text.length > COLLAPSE_AFTER;
  const href = webUrl(citation.url);
  // Los últimos caracteres viajan con el icono; el resto puede partirse como siempre.
  const labelHead = citation.source.slice(0, -GLUED_TAIL);
  const labelTail = citation.source.slice(-GLUED_TAIL);
  const passage =
    long && !expanded ? `${citation.text.slice(0, COLLAPSE_AFTER).trimEnd()}…` : citation.text;

  return (
    <li
      id={id}
      tabIndex={-1}
      data-active={active}
      className="ficha rounded-md border border-rule bg-surface shadow-[0_1px_2px_rgb(22_24_29/0.06)]"
    >
      <div className="flex items-baseline gap-2.5 border-b border-primary-rule px-3.5 pt-2.5 pb-2">
        <span className="grid size-5 shrink-0 translate-y-[-1px] place-items-center rounded-sm bg-primary text-xs font-bold text-on-primary tabular-nums">
          {number}
        </span>
        <span className="min-w-0 flex-1 text-[0.9375rem] font-bold break-words text-ink">
          {href ? (
            <>
              <a
                href={href}
                target="_blank"
                rel="noopener noreferrer"
                aria-describedby={`${id}-pestana`}
                className="underline decoration-primary-rule decoration-2 underline-offset-4 transition-colors duration-150 hover:decoration-primary motion-reduce:transition-none"
              >
                {labelHead}
                {/* El final de la etiqueta y el icono van juntos: el icono nunca queda solo en una línea */}
                <span className="whitespace-nowrap">
                  {labelTail}
                  <ArrowUpRight aria-hidden className="ml-0.5 inline size-3.5 align-[-1px] text-muted" strokeWidth={2.25} />
                </span>
              </a>
              <span id={`${id}-pestana`} className="sr-only">
                se abre en una pestaña nueva
              </span>
            </>
          ) : (
            citation.source
          )}
        </span>
        {citation.page !== null && (
          <span className="shrink-0 text-sm text-muted tabular-nums">pág. {citation.page}</span>
        )}
      </div>
      <p className="px-3.5 pt-2 pb-3 text-[0.9375rem] leading-relaxed text-ink-soft">«{passage}»</p>
      {long && (
        <button
          type="button"
          className="mx-3.5 mb-3 -mt-1 text-sm font-medium text-ink underline decoration-primary-rule decoration-2 underline-offset-4 hover:decoration-primary"
          onClick={() => setExpanded((value) => !value)}
        >
          {expanded ? "Ver menos" : "Ver pasaje completo"}
        </button>
      )}
    </li>
  );
}

/**
 * Cada fuente es una ficha: documento, página y el pasaje completo que
 * devolvió Bedrock. No se resalta ninguna frase dentro del pasaje: Bedrock no
 * dice cuál usó el modelo.
 */
export function SourcesPanel({
  turnId,
  citations,
  activeSource,
}: {
  turnId: number;
  citations: Citation[];
  activeSource: number | null;
}) {
  return (
    <section aria-labelledby={`fuentes-${turnId}`}>
      <h3 id={`fuentes-${turnId}`} className="mb-2.5 text-sm font-semibold text-muted">
        Fuentes
      </h3>
      <ol aria-label="Fuentes" className="space-y-2.5">
        {citations.map((citation, index) => (
          <Ficha
            key={`${citation.uri}-${citation.page}`}
            id={sourceId(turnId, index + 1)}
            number={index + 1}
            citation={citation}
            active={activeSource === index + 1}
          />
        ))}
      </ol>
    </section>
  );
}
