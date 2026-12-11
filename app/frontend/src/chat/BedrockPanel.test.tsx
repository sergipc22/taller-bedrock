import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { BedrockTrace } from "../types";
import { BedrockPanel } from "./BedrockPanel";

const TEMPLATE =
  "Eres un asistente que responde solo con los documentos.\n\n$search_results$\n\nPregunta: $query$\n" +
  "Responde en castellano y cita las fuentes. ".repeat(12);

const LONG_CHUNK = "El alumnado puede presentar una reclamación en el plazo de dos días. ".repeat(8);

function trace(overrides: Partial<BedrockTrace> = {}): BedrockTrace {
  return {
    request: {
      input: { text: "¿Cuándo son los exámenes?" },
      retrieveAndGenerateConfiguration: {
        type: "KNOWLEDGE_BASE",
        knowledgeBaseConfiguration: {
          knowledgeBaseId: "KB123",
          modelArn: "arn:aws:bedrock:eu-west-1::foundation-model/amazon.nova-lite-v1:0",
          retrievalConfiguration: { vectorSearchConfiguration: { numberOfResults: 5 } },
          generationConfiguration: {
            promptTemplate: { textPromptTemplate: TEMPLATE },
            inferenceConfig: { textInferenceConfig: { temperature: 0.2, maxTokens: 800 } },
          },
        },
      },
    },
    retrieved: [
      { text: "La convocatoria extraordinaria tiene lugar en julio.", source: "reglamento.pdf", score: 0.4567 },
      { text: LONG_CHUNK, source: "calendario.pdf", score: 0.8123 },
      { text: "Las faltas se justifican en tutoría.", source: "faltas.pdf", score: 0.6 },
    ],
    latencyMs: 1240,
    ...overrides,
  };
}

async function open(data: BedrockTrace = trace()) {
  const user = userEvent.setup();
  render(<BedrockPanel trace={data} />);
  await user.click(screen.getByRole("button", { name: "Qué se ha enviado a Bedrock" }));
  return user;
}

test("collapsed by default", () => {
  render(<BedrockPanel trace={trace()} />);

  const toggle = screen.getByRole("button", { name: "Qué se ha enviado a Bedrock" });
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  expect(screen.queryByText("Fragmentos que encontró la búsqueda")).not.toBeInTheDocument();
  expect(screen.queryByText("calendario.pdf")).not.toBeInTheDocument();
});

test("shows model temperature chunks latency", async () => {
  await open();

  expect(screen.getByRole("button", { name: "Qué se ha enviado a Bedrock" })).toHaveAttribute("aria-expanded", "true");
  const summary = screen.getByRole("list", { name: "Resumen de la petición" });
  const value = (label: string) => within(summary).getByText(label).nextElementSibling?.textContent;
  expect(value("Modelo")).toBe("amazon.nova-lite-v1:0");
  expect(value("Temperatura")).toBe("0,2");
  expect(value("Fragmentos pedidos")).toBe("5");
  expect(value("Latencia")).toBe("1,24 s");
});

test("missing request fields show a dash", async () => {
  await open(trace({ request: { input: { text: "hola" } } }));

  const summary = screen.getByRole("list", { name: "Resumen de la petición" });
  for (const label of ["Modelo", "Temperatura", "Fragmentos pedidos"]) {
    expect(within(summary).getByText(label).nextElementSibling?.textContent).toBe("—");
  }
});

test("lists retrieved chunks sorted by score with two decimals", async () => {
  const user = await open();

  expect(screen.getByRole("heading", { name: "Fragmentos que encontró la búsqueda" })).toBeInTheDocument();
  const chunks = within(screen.getByRole("list", { name: "Fragmentos que encontró la búsqueda" })).getAllByRole(
    "listitem",
  );
  expect(chunks.map((chunk) => within(chunk).getByTestId("score").textContent)).toEqual(["0,81", "0,60", "0,46"]);
  expect(chunks.map((chunk) => within(chunk).getByTestId("source").textContent)).toEqual([
    "calendario.pdf",
    "faltas.pdf",
    "reglamento.pdf",
  ]);

  // El texto largo sale recortado y se puede desplegar
  const first = chunks[0];
  expect(first.textContent).not.toContain(LONG_CHUNK.trim());
  await user.click(within(first).getByRole("button", { name: "Ver fragmento completo" }));
  expect(first.textContent).toContain(LONG_CHUNK.trim());
  expect(within(first).getByRole("button", { name: "Ver menos" })).toBeInTheDocument();
  expect(within(chunks[1]).queryByRole("button")).not.toBeInTheDocument();
});

test("shows full json with prompt template", async () => {
  const user = await open();

  const toggle = screen.getByRole("button", { name: "Petición completa (JSON)" });
  expect(toggle).toHaveAttribute("aria-expanded", "false");
  await user.click(toggle);
  expect(toggle).toHaveAttribute("aria-expanded", "true");

  const json = screen.getByTestId("request-json").textContent ?? "";
  expect(JSON.parse(json)).toEqual(trace().request);
  expect(json).toContain(JSON.stringify(TEMPLATE)); // entera, sin recortar
});

test("empty retrieved shows message", async () => {
  await open(trace({ retrieved: [] }));

  expect(screen.getByText("No se han podido recuperar las puntuaciones")).toBeInTheDocument();
  expect(screen.queryByRole("list", { name: "Fragmentos que encontró la búsqueda" })).not.toBeInTheDocument();
});
