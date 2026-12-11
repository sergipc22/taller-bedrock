import { ArrowUp, CornerDownRight, MessageSquarePlus, RotateCcw } from "lucide-react";
import { useEffect, useRef, useState, type FormEvent, type KeyboardEvent } from "react";

import { ask, getAssistant } from "../api";
import { applyBrand } from "../brand";
import { isApiError, type ApiError, type AskResponse, type Assistant } from "../types";
import { AnswerView } from "./AnswerView";
import { BedrockPanel } from "./BedrockPanel";
import { ConfigErrorBanner } from "./ConfigErrorBanner";
import { ErrorNotice } from "./ErrorNotice";
import { SourcesPanel, sourceId } from "./SourcesPanel";

type Turn = { id: number; question: string; response: AskResponse | null };
type Failure = ApiError["error"];

const RESET_TEXT = "Has cambiado la configuración: empiezo una conversación nueva";

function prefersReducedMotion(): boolean {
  return typeof window.matchMedia === "function" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export function ChatPage() {
  const [assistant, setAssistant] = useState<Assistant | null>(null);
  const [loadError, setLoadError] = useState<Failure | null>(null);

  const [turns, setTurns] = useState<Turn[]>([]);
  const [question, setQuestion] = useState("");
  const [waiting, setWaiting] = useState(false);
  const [error, setError] = useState<Failure | null>(null);
  const [active, setActive] = useState<{ turnId: number; number: number } | null>(null);
  const [announcement, setAnnouncement] = useState(""); // para lectores de pantalla

  // Se envían con cada pregunta: la sesión de Bedrock y la huella de config.yaml
  const sessionId = useRef<string | null>(null);
  const configHash = useRef<string | null>(null);
  const conversation = useRef(0); // para descartar respuestas de una conversación ya cerrada
  const nextId = useRef(1);
  const input = useRef<HTMLTextAreaElement>(null);
  const bottom = useRef<HTMLDivElement>(null);

  function brand(result: Assistant) {
    applyBrand(result.color, { name: result.name, emoji: result.emoji });
    setAssistant(result);
  }

  useEffect(() => {
    getAssistant().then((result) => {
      if (isApiError(result)) {
        setLoadError(result.error);
        return;
      }
      configHash.current = result.configHash;
      brand(result);
    });
  }, []);

  useEffect(() => {
    if (turns.length === 0 && !error) return;
    bottom.current?.scrollIntoView?.({ block: "end", behavior: prefersReducedMotion() ? "auto" : "smooth" });
  }, [turns, error]);

  useEffect(() => {
    if (!active) return;
    const timer = window.setTimeout(() => setActive(null), 1400);
    return () => window.clearTimeout(timer);
  }, [active]);

  async function send(text: string) {
    const q = text.trim();
    if (!q || waiting) return;

    const id = nextId.current++;
    const current = conversation.current;
    setError(null);
    setAnnouncement("Buscando en tus documentos…");
    setWaiting(true);
    setQuestion("");
    setTurns((previous) => [...previous, { id, question: q, response: null }]);

    const result = await ask({ question: q, sessionId: sessionId.current, configHash: configHash.current });
    if (current !== conversation.current) return;
    setWaiting(false);

    if (isApiError(result)) {
      // La pregunta vuelve al campo para poder reintentarla tal cual
      setTurns((previous) => previous.filter((turn) => turn.id !== id));
      setQuestion(q);
      setError(result.error);
      setAnnouncement("");
      return;
    }

    sessionId.current = result.sessionId;
    configHash.current = result.configHash;
    setTurns((previous) => previous.map((turn) => (turn.id === id ? { ...turn, response: result } : turn)));
    setAnnouncement("Respuesta lista");
    if (result.sessionReset) {
      // config.yaml ha cambiado: el nombre, el color o el emoji pueden ser otros
      const fresh = await getAssistant();
      if (!isApiError(fresh) && current === conversation.current) brand(fresh);
    }
    input.current?.focus();
  }

  function onSubmit(event: FormEvent) {
    event.preventDefault();
    void send(question);
  }

  function onKeyDown(event: KeyboardEvent<HTMLTextAreaElement>) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) {
      event.preventDefault();
      void send(question);
    }
  }

  function askExample(example: string) {
    setQuestion(example);
    void send(example);
  }

  function newConversation() {
    conversation.current++;
    sessionId.current = null;
    setTurns([]);
    setWaiting(false);
    setError(null);
    setActive(null);
    setAnnouncement("");
    setQuestion("");
    input.current?.focus();
  }

  function showSource(turnId: number, number: number) {
    setActive({ turnId, number });
    const target = document.getElementById(sourceId(turnId, number));
    target?.scrollIntoView?.({ block: "nearest", behavior: prefersReducedMotion() ? "auto" : "smooth" });
    target?.focus({ preventScroll: true });
  }

  if (loadError) {
    return loadError.kind === "config" ? (
      <ConfigErrorBanner error={loadError} />
    ) : (
      <main className="grid min-h-dvh place-items-center px-6">
        <div className="w-full max-w-xl">
          <ErrorNotice error={loadError} />
        </div>
      </main>
    );
  }

  if (!assistant) {
    return (
      <main className="grid min-h-dvh place-items-center" aria-busy="true">
        <p className="text-muted">Cargando tu asistente…</p>
      </main>
    );
  }

  const empty = turns.length === 0;

  return (
    <div className="flex min-h-dvh flex-col">
      <header className="sticky top-0 z-10 bg-primary text-on-primary shadow-[0_1px_0_rgb(22_24_29/0.12)]">
        <div className="mx-auto flex h-16 max-w-6xl items-center gap-3 px-8">
          {assistant.emoji && (
            <span
              aria-hidden
              className="grid size-10 place-items-center rounded-md bg-[color-mix(in_oklab,var(--color-on-primary)_14%,transparent)] text-[1.375rem] leading-none"
            >
              {assistant.emoji}
            </span>
          )}
          <h1 className="min-w-0 flex-1 truncate text-xl font-bold">{assistant.name}</h1>
          <button
            type="button"
            onClick={newConversation}
            className="pressable inline-flex items-center gap-2 rounded-md border border-[color-mix(in_oklab,var(--color-on-primary)_40%,transparent)] px-3.5 py-2 text-sm font-semibold hover:bg-[color-mix(in_oklab,var(--color-on-primary)_12%,transparent)] focus-visible:outline-on-primary"
          >
            <MessageSquarePlus aria-hidden className="size-4" strokeWidth={2.25} />
            Nueva conversación
          </button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-8 pt-10 pb-8">
        {empty && (
          <section className="max-w-3xl pt-6">
            {assistant.emoji && (
              <p aria-hidden className="mb-4 text-5xl leading-none">
                {assistant.emoji}
              </p>
            )}
            <p className="text-[1.75rem] leading-snug font-bold text-balance">{assistant.welcome}</p>
            {assistant.examples.length > 0 && (
              <div className="mt-8">
                <h2 className="mb-3 text-sm font-semibold text-muted">Prueba a preguntar</h2>
                <ul className="divide-y divide-rule overflow-hidden rounded-lg border border-rule bg-surface">
                  {assistant.examples.map((example) => (
                    <li key={example}>
                      <button
                        type="button"
                        onClick={() => askExample(example)}
                        disabled={waiting}
                        className="group flex w-full items-center gap-3 px-4 py-3.5 text-left text-[1.0625rem] transition-colors duration-150 hover:bg-primary-soft focus-visible:-outline-offset-2 active:bg-primary-soft disabled:opacity-60"
                      >
                        <CornerDownRight
                          aria-hidden
                          className="size-4 shrink-0 text-muted transition-colors duration-150 group-hover:text-ink"
                          strokeWidth={2.25}
                        />
                        <span>{example}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              </div>
            )}
          </section>
        )}

        <div className="space-y-12">
          {turns.map((turn) => (
            <article key={turn.id} className="space-y-5">
              {turn.response?.sessionReset && (
                <p className="flex items-center gap-3 text-sm text-muted">
                  <span className="h-px flex-1 bg-rule" />
                  <RotateCcw aria-hidden className="size-4" strokeWidth={2.25} />
                  <span>{RESET_TEXT}</span>
                  <span className="h-px flex-1 bg-rule" />
                </p>
              )}

              <div data-turn="question" className="flex justify-end">
                <p className="max-w-[60ch] rounded-lg rounded-br-sm bg-primary-soft px-4 py-2.5 whitespace-pre-wrap text-ink">
                  {turn.question}
                </p>
              </div>

              {turn.response ? (
                <div
                  className={
                    turn.response.citations.length > 0
                      ? "grid grid-cols-[minmax(0,1fr)_22rem] items-start gap-10"
                      : "max-w-[68ch]"
                  }
                >
                  <div className="min-w-0">
                    <AnswerView response={turn.response} onMarker={(n) => showSource(turn.id, n)} />
                    <BedrockPanel trace={turn.response.bedrock} />
                  </div>
                  {turn.response.citations.length > 0 && (
                    <SourcesPanel
                      turnId={turn.id}
                      citations={turn.response.citations}
                      activeSource={active?.turnId === turn.id ? active.number : null}
                    />
                  )}
                </div>
              ) : (
                <div className="max-w-[68ch]">
                  <p className="mb-3 text-sm text-muted">Buscando en tus documentos…</p>
                  <div aria-hidden className="space-y-2.5">
                    <div className="skeleton h-3.5 w-[92%] rounded-sm" />
                    <div className="skeleton h-3.5 w-[78%] rounded-sm" />
                    <div className="skeleton h-3.5 w-[55%] rounded-sm" />
                  </div>
                </div>
              )}
            </article>
          ))}
        </div>

        {error && (
          <div className="mt-8 max-w-[68ch]">
            <ErrorNotice error={error} />
          </div>
        )}
        <div ref={bottom} className="scroll-mb-32" />
      </main>

      <p role="status" className="sr-only">
        {announcement}
      </p>

      <div className="sticky bottom-0 border-t border-rule bg-ground/95 backdrop-blur-sm">
        <form onSubmit={onSubmit} className="mx-auto max-w-6xl px-8 pt-4 pb-5">
          <div className="flex items-end gap-2 rounded-lg border border-rule bg-surface p-2 shadow-[0_1px_2px_rgb(22_24_29/0.05)] transition-[border-color,box-shadow] duration-150 focus-within:border-ink focus-within:shadow-[0_0_0_3px_var(--color-primary-soft)]">
            <label htmlFor="pregunta" className="sr-only">
              Tu pregunta
            </label>
            <textarea
              id="pregunta"
              ref={input}
              rows={1}
              value={question}
              maxLength={1000}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={onKeyDown}
              placeholder="Escribe tu pregunta"
              className="max-h-40 min-h-11 flex-1 resize-none bg-transparent px-2.5 py-2.5 text-[1.0625rem] leading-6 [field-sizing:content] placeholder:text-muted focus:outline-none"
            />
            <button
              type="submit"
              disabled={waiting || question.trim() === ""}
              className="pressable inline-flex h-11 items-center gap-2 rounded-md bg-primary px-4 font-semibold text-on-primary hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-45"
            >
              <ArrowUp aria-hidden className="size-[1.125rem]" strokeWidth={2.5} />
              Enviar
            </button>
          </div>
          <p className="mt-2 px-1 text-xs text-muted">Intro envía la pregunta; Mayús + Intro añade una línea.</p>
        </form>
      </div>
    </div>
  );
}
