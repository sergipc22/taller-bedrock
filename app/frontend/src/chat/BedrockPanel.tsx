import { ChevronRight } from "lucide-react";
import { useEffect, useId, useRef, useState, type ReactNode, type Ref } from "react";

import { scrollBehavior } from "../motion";
import type { BedrockTrace, RetrievedChunk } from "../types";

const COLLAPSE_AFTER = 300;
const EMPTY = "—";

const twoDecimals = new Intl.NumberFormat("es-ES", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const upToTwoDecimals = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 2 });

/** Lee un valor anidado de la petición sin fiarse de su forma: si falta algo, undefined. */
function dig(value: unknown, ...path: string[]): unknown {
  let current = value;
  for (const key of path) {
    if (typeof current !== "object" || current === null) return undefined;
    current = (current as Record<string, unknown>)[key];
  }
  return current;
}

function isNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

/** De «arn:aws:bedrock:…:foundation-model/amazon.nova-lite-v1:0» se queda con el modelo. */
function modelName(arn: unknown): string {
  if (typeof arn !== "string" || arn === "") return EMPTY;
  return arn.slice(arn.lastIndexOf("/") + 1);
}

function summarize(trace: BedrockTrace) {
  const kb = dig(trace.request, "retrieveAndGenerateConfiguration", "knowledgeBaseConfiguration");
  const temperature = dig(kb, "generationConfiguration", "inferenceConfig", "textInferenceConfig", "temperature");
  const chunks = dig(kb, "retrievalConfiguration", "vectorSearchConfiguration", "numberOfResults");
  const template = dig(kb, "generationConfiguration", "promptTemplate", "textPromptTemplate");
  return {
    prompt: typeof template === "string" && template !== "" ? template : null,
    model: modelName(dig(kb, "modelArn")),
    temperature: isNumber(temperature) ? upToTwoDecimals.format(temperature) : EMPTY,
    chunks: isNumber(chunks) ? String(chunks) : EMPTY,
    latency: isNumber(trace.latencyMs) ? `${twoDecimals.format(trace.latencyMs / 1000)} s` : EMPTY,
  };
}

/** De mayor a menor puntuación; los que no traen puntuación, al final. */
function byScore(chunks: RetrievedChunk[]): RetrievedChunk[] {
  return [...chunks].sort((a, b) => (b.score ?? -Infinity) - (a.score ?? -Infinity));
}

function Disclosure({
  label,
  open,
  onToggle,
  controls,
  className = "",
}: {
  label: string;
  open: boolean;
  onToggle: () => void;
  controls: string;
  className?: string;
}) {
  return (
    <button
      type="button"
      aria-expanded={open}
      aria-controls={controls}
      onClick={onToggle}
      className={`pressable group -mx-1 inline-flex items-center gap-1.5 rounded-sm px-1 py-0.5 text-sm font-semibold text-muted hover:text-ink aria-expanded:text-ink ${className}`}
    >
      <ChevronRight
        aria-hidden
        strokeWidth={2.5}
        className={`size-4 shrink-0 transition-[rotate] duration-150 ease-out motion-reduce:transition-none ${open ? "rotate-90" : ""}`}
      />
      {label}
    </button>
  );
}

/** Aparece ya casi en su sitio: un desplazamiento mínimo y opacidad, nada que empuje el resto. */
function Reveal({
  id,
  children,
  className = "",
  ref,
}: {
  id: string;
  children: ReactNode;
  className?: string;
  ref?: Ref<HTMLDivElement>;
}) {
  return (
    <div
      id={id}
      ref={ref}
      className={`transition-[opacity,translate] duration-150 ease-out starting:-translate-y-1 starting:opacity-0 motion-reduce:starting:translate-y-0 ${className}`}
    >
      {children}
    </div>
  );
}

function Chunk({ chunk }: { chunk: RetrievedChunk }) {
  const [expanded, setExpanded] = useState(false);
  const long = chunk.text.length > COLLAPSE_AFTER;
  const text = long && !expanded ? `${chunk.text.slice(0, COLLAPSE_AFTER).trimEnd()}…` : chunk.text;
  const hasScore = isNumber(chunk.score);
  const fill = hasScore ? Math.min(Math.max(chunk.score as number, 0), 1) : 0;

  return (
    <li className="py-3 first:pt-2.5">
      <div className="flex items-center gap-3">
        <span data-testid="score" className="w-10 shrink-0 text-[0.9375rem] font-bold text-ink tabular-nums">
          {hasScore ? twoDecimals.format(chunk.score as number) : EMPTY}
        </span>
        {/* La barra solo acompaña: la información es el número */}
        <span aria-hidden className="h-1.5 w-28 shrink-0 overflow-hidden rounded-full bg-ground">
          <span className="block h-full rounded-full bg-primary" style={{ width: `${fill * 100}%` }} />
        </span>
        <span data-testid="source" className="min-w-0 flex-1 text-[0.9375rem] font-bold break-words text-ink">
          {chunk.source}
        </span>
      </div>
      <p className="mt-1.5 text-[0.9375rem] leading-relaxed text-ink-soft">«{text}»</p>
      {long && (
        <button
          type="button"
          aria-expanded={expanded}
          className="mt-1 text-sm font-medium text-ink underline decoration-primary-rule decoration-2 underline-offset-4 hover:decoration-primary"
          onClick={() => setExpanded((value) => !value)}
        >
          {expanded ? "Ver menos" : "Ver fragmento completo"}
        </button>
      )}
    </li>
  );
}

const PLACEHOLDER = /(\$search_results\$|\$output_format_instructions\$)/;

/** La plantilla tal cual, con sus saltos de línea y los huecos que rellena Bedrock resaltados. */
function PromptBlock({ id, template }: { id: string; template: string }) {
  return (
    <section aria-labelledby={id} className="border-t border-rule px-4 pt-3.5 pb-4">
      <h4 id={id} className="text-sm font-semibold text-ink">
        Prompt que recibe el modelo
      </h4>
      <p className="mt-0.5 text-sm text-muted">
        Bedrock sustituye <code className="font-mono">$search_results$</code> por los fragmentos encontrados y{" "}
        <code className="font-mono">$output_format_instructions$</code> por sus instrucciones para citar.
      </p>
      <p
        data-testid="prompt"
        tabIndex={0}
        aria-label="Plantilla del prompt"
        className="mt-2.5 max-h-[24rem] overflow-auto rounded-sm bg-ground px-3.5 py-3 text-[0.9375rem] leading-relaxed break-words whitespace-pre-wrap text-ink-soft focus-visible:-outline-offset-2"
      >
        {template.split(PLACEHOLDER).map((piece, index) =>
          index % 2 === 1 ? (
            <mark
              key={index}
              className="rounded-sm bg-primary-soft px-1 font-mono text-sm font-semibold text-ink shadow-[inset_0_0_0_1px_var(--color-primary-rule)]"
            >
              {piece}
            </mark>
          ) : (
            piece
          ),
        )}
      </p>
    </section>
  );
}

/**
 * Lo que la app envió a Bedrock y lo que encontró la búsqueda, para entender
 * el RAG sin leer código. Plegado por defecto: no compite con la respuesta.
 */
export function BedrockPanel({ trace }: { trace: BedrockTrace }) {
  const [open, setOpen] = useState(false);
  const [showJson, setShowJson] = useState(false);
  const id = useId();
  const bodyId = `${id}-panel`;
  const jsonId = `${id}-json`;
  const chunksId = `${id}-fragmentos`;
  const promptId = `${id}-prompt`;
  const body = useRef<HTMLDivElement>(null);

  // Al abrir el de la última respuesta, que no quede escondido detrás del campo de pregunta
  useEffect(() => {
    if (open) body.current?.scrollIntoView?.({ block: "nearest", behavior: scrollBehavior() });
  }, [open]);

  const summary = summarize(trace);
  const facts: [string, string, boolean][] = [
    ["Modelo", summary.model, true],
    ["Temperatura", summary.temperature, false],
    ["Fragmentos pedidos", summary.chunks, false],
    ["Latencia", summary.latency, false],
  ];

  return (
    <section className="mt-5">
      <Disclosure
        label="Qué se ha enviado a Bedrock"
        open={open}
        onToggle={() => setOpen((value) => !value)}
        controls={bodyId}
      />

      {open && (
        <Reveal
          id={bodyId}
          ref={body}
          className="mt-2.5 scroll-mt-28 scroll-mb-32 rounded-md border border-rule bg-surface shadow-[0_1px_2px_rgb(22_24_29/0.06)]"
        >
          <ul
            aria-label="Resumen de la petición"
            className="flex flex-wrap gap-x-10 gap-y-3 border-b border-primary-rule px-4 pt-3 pb-3"
          >
            {facts.map(([label, value, literal]) => (
              <li key={label} className="min-w-0 max-w-full">
                <span className="block text-sm text-muted">{label}</span>
                <span
                  className={`block font-semibold break-words text-ink tabular-nums ${literal && value !== EMPTY ? "font-mono text-sm leading-6" : "text-[0.9375rem] leading-6"}`}
                >
                  {value}
                </span>
              </li>
            ))}
          </ul>

          <div className="px-4 pt-4 pb-1">
            <h4 id={chunksId} className="text-sm font-semibold text-ink">
              Fragmentos que encontró la búsqueda
            </h4>
            <p className="mt-0.5 text-sm text-muted">
              Ordenados por parecido con tu pregunta: de 0 (nada) a 1 (idéntico).
            </p>
            {trace.retrieved.length > 0 ? (
              <ol aria-labelledby={chunksId} className="divide-y divide-rule">
                {byScore(trace.retrieved).map((chunk, index) => (
                  <Chunk key={`${chunk.source}-${index}`} chunk={chunk} />
                ))}
              </ol>
            ) : (
              <p className="pt-2 pb-3 text-[0.9375rem] text-muted">No se han podido recuperar las puntuaciones</p>
            )}
          </div>

          {summary.prompt && <PromptBlock id={promptId} template={summary.prompt} />}

          <div className="border-t border-rule px-4 pt-3 pb-3">
            <Disclosure
              label="Petición completa (JSON)"
              open={showJson}
              onToggle={() => setShowJson((value) => !value)}
              controls={jsonId}
            />
            {showJson && (
              <Reveal id={jsonId} className="mt-2.5">
                <pre
                  data-testid="request-json"
                  tabIndex={0}
                  aria-label="Petición completa enviada a Bedrock"
                  className="max-h-[32rem] overflow-auto rounded-sm bg-ground px-3.5 py-3 font-mono text-sm leading-relaxed break-words whitespace-pre-wrap text-ink-soft focus-visible:-outline-offset-2"
                >
                  {JSON.stringify(trace.request, null, 2)}
                </pre>
              </Reveal>
            )}
          </div>
        </Reveal>
      )}
    </section>
  );
}
