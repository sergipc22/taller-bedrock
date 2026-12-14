import type { Citation } from "../types";

export type AnswerPiece = { text: string; markers: number[] };

/**
 * Parte la respuesta en trozos y pone tras cada uno los números de las
 * fuentes que lo respaldan. Los fragmentos se localizan buscándolos en el
 * texto, porque las posiciones que devuelve Bedrock se desplazan y no son
 * fiables. Se busca aquí, donde se pinta, porque JavaScript y Python cuentan
 * distinto algunos caracteres (los emojis, por ejemplo).
 */
export function segmentAnswer(answer: string, citations: Citation[]): AnswerPiece[] {
  const insertions = new Map<number, number[]>();

  citations.forEach((citation, index) => {
    for (const fragment of citation.supports) {
      if (!fragment) continue;
      const start = answer.indexOf(fragment);
      if (start === -1) continue;
      const at = start + fragment.length;
      const numbers = insertions.get(at) ?? [];
      if (!numbers.includes(index + 1)) numbers.push(index + 1);
      insertions.set(at, numbers);
    }
  });

  const pieces: AnswerPiece[] = [];
  let cursor = 0;
  for (const at of [...insertions.keys()].sort((a, b) => a - b)) {
    pieces.push({ text: answer.slice(cursor, at), markers: [...insertions.get(at)!].sort((a, b) => a - b) });
    cursor = at;
  }
  if (cursor < answer.length || pieces.length === 0) {
    pieces.push({ text: answer.slice(cursor), markers: [] });
  }
  return pieces;
}
