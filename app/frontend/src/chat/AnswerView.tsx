import { SearchX } from "lucide-react";

import type { AskResponse } from "../types";
import { segmentAnswer } from "./segmentAnswer";

/**
 * Una respuesta sin respaldo se ve distinta: el alumno tiene que distinguir
 * de un vistazo lo que sale de sus documentos de lo que no.
 */
export function AnswerView({
  response,
  onMarker,
}: {
  response: AskResponse;
  onMarker: (number: number) => void;
}) {
  if (!response.grounded) {
    return (
      <div
        data-testid="answer"
        data-grounded="false"
        className="rounded-md border border-notice-rule bg-notice px-4 py-3 text-notice-ink"
      >
        <p className="flex items-center gap-2 font-bold">
          <SearchX aria-hidden className="size-[1.125rem] shrink-0" strokeWidth={2.25} />
          <span>No he encontrado esto en tus documentos</span>
        </p>
        {response.answer && <p className="mt-1.5 whitespace-pre-wrap leading-relaxed">{response.answer}</p>}
      </div>
    );
  }

  return (
    <p
      data-testid="answer"
      data-grounded="true"
      className="max-w-[68ch] whitespace-pre-wrap text-[1.0625rem] leading-[1.65] text-ink"
    >
      {segmentAnswer(response.answer, response.citations).map((piece, index) => (
        <span key={index}>
          {piece.text}
          {piece.markers.map((number) => (
            <button
              key={number}
              type="button"
              aria-label={`Ver fuente ${number}`}
              onClick={() => onMarker(number)}
              className="pressable relative -top-[0.45em] ml-0.5 inline-grid h-[1.15rem] min-w-[1.15rem] place-items-center rounded-sm bg-primary px-1 align-baseline text-[0.6875rem] leading-none font-bold text-on-primary tabular-nums hover:brightness-110"
            >
              {number}
            </button>
          ))}
        </span>
      ))}
    </p>
  );
}
