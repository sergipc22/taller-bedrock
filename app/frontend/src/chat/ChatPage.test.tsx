import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";

import type { AskResponse, Assistant } from "../types";
import { ChatPage } from "./ChatPage";

const ASSISTANT: Assistant = {
  name: "Biblio DAW",
  color: "#1e3a8a",
  emoji: "📚",
  welcome: "Pregúntame sobre el reglamento del instituto.",
  examples: ["¿Cuándo son los exámenes?", "¿Qué pasa si falto?"],
  configHash: "hash-1",
};

function answer(overrides: Partial<AskResponse> = {}): AskResponse {
  return {
    answer: "Los exámenes son en junio. Hay recuperación en julio.",
    grounded: true,
    citations: [
      {
        text: "Las pruebas ordinarias se celebran en junio.",
        source: "calendario.pdf",
        page: 4,
        uri: "s3://docs/alumno01/calendario.pdf",
        url: null,
        supports: ["Los exámenes son en junio."],
      },
      {
        text: "La convocatoria extraordinaria tiene lugar en julio.",
        source: "reglamento.pdf",
        page: 12,
        uri: "s3://docs/alumno01/reglamento.pdf",
        url: null,
        supports: ["Hay recuperación en julio."],
      },
    ],
    sessionId: "sesion-1",
    configHash: "hash-1",
    sessionReset: false,
    bedrock: { request: {}, retrieved: [], latencyMs: 812 },
    ...overrides,
  };
}

type Reply = { status: number; body: unknown };

/** Simula el backend: GET /api/assistant y una cola de respuestas para POST /api/ask. */
function mockApi(assistant: Reply | Reply[], asks: Reply[] = []) {
  const queue = [...asks];
  const assistants = Array.isArray(assistant) ? [...assistant] : [assistant];
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    // Con varias respuestas para /api/assistant, se dan en orden y la última se repite
    const reply = url === "/api/assistant" ? (assistants.length > 1 ? assistants.shift() : assistants[0]) : queue.shift();
    if (!reply) throw new Error(`Petición inesperada: ${init?.method ?? "GET"} ${url}`);
    return new Response(JSON.stringify(reply.body), {
      status: reply.status,
      headers: { "Content-Type": "application/json" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function askBodies(fetchMock: ReturnType<typeof mockApi>) {
  return fetchMock.mock.calls
    .filter(([url]) => url === "/api/ask")
    .map(([, init]) => JSON.parse(String(init?.body)));
}

afterEach(() => {
  vi.unstubAllGlobals();
});

test("renders welcome and examples", async () => {
  mockApi({ status: 200, body: ASSISTANT });
  render(<ChatPage />);

  expect(await screen.findByRole("heading", { name: /Biblio DAW/ })).toBeInTheDocument();
  expect(within(screen.getByRole("banner")).getByText("📚")).toBeInTheDocument();
  expect(screen.getByText("Pregúntame sobre el reglamento del instituto.")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "¿Cuándo son los exámenes?" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "¿Qué pasa si falto?" })).toBeInTheDocument();
});

test("clicking example sends question", async () => {
  const fetchMock = mockApi({ status: 200, body: ASSISTANT }, [{ status: 200, body: answer() }]);
  render(<ChatPage />);

  await userEvent.click(await screen.findByRole("button", { name: "¿Cuándo son los exámenes?" }));

  await screen.findByText(/Los exámenes son en junio\./);
  expect(askBodies(fetchMock)).toEqual([
    { question: "¿Cuándo son los exámenes?", sessionId: null, configHash: "hash-1" },
  ]);
  expect(screen.getByText("¿Cuándo son los exámenes?", { selector: "[data-turn='question'] *" })).toBeInTheDocument();
});

test("grounded answer shows markers and sources", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [{ status: 200, body: answer() }]);
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "¿Exámenes?");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  const reply = await screen.findByTestId("answer");
  expect(reply).toHaveAttribute("data-grounded", "true");
  expect(within(reply).getByRole("button", { name: "Ver fuente 1" })).toBeInTheDocument();
  expect(within(reply).getByRole("button", { name: "Ver fuente 2" })).toBeInTheDocument();

  const sources = screen.getByRole("list", { name: "Fuentes" });
  const items = within(sources).getAllByRole("listitem");
  expect(items).toHaveLength(2);
  expect(within(items[0]).getByText("calendario.pdf")).toBeInTheDocument();
  expect(within(items[0]).getByText("pág. 4")).toBeInTheDocument();
  expect(within(items[0]).getByText(/Las pruebas ordinarias se celebran en junio\./)).toBeInTheDocument();
  expect(within(items[1]).getByText("reglamento.pdf")).toBeInTheDocument();
  expect(within(items[1]).getByText("pág. 12")).toBeInTheDocument();
});

test("each answer has the bedrock panel, collapsed", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [
    { status: 200, body: answer() },
    { status: 200, body: answer({ answer: "No lo sé.", grounded: false, citations: [] }) },
  ]);
  render(<ChatPage />);

  const input = await screen.findByRole("textbox", { name: "Tu pregunta" });
  await userEvent.type(input, "Primera");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  await screen.findByTestId("answer");
  await userEvent.type(input, "Segunda");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  await waitFor(() => expect(screen.getAllByTestId("answer")).toHaveLength(2));

  const panels = screen.getAllByRole("button", { name: "Qué se ha enviado a Bedrock" });
  expect(panels).toHaveLength(2);
  for (const panel of panels) expect(panel).toHaveAttribute("aria-expanded", "false");
});

test("ungrounded answer shows notice", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [
    { status: 200, body: answer({ answer: "No lo sé.", grounded: false, citations: [] }) },
  ]);
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "¿Quién ganó la liga?");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  const reply = await screen.findByTestId("answer");
  expect(reply).toHaveAttribute("data-grounded", "false");
  expect(within(reply).getByText("No he encontrado esto en tus documentos")).toBeInTheDocument();
  expect(screen.queryByRole("list", { name: "Fuentes" })).not.toBeInTheDocument();
});

test("throttled error keeps question and shows wait message", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [
    {
      status: 429,
      body: { error: { kind: "throttled", message: "Bedrock ha limitado las peticiones.", detail: null } },
    },
  ]);
  render(<ChatPage />);

  const input = await screen.findByRole("textbox", { name: "Tu pregunta" });
  await userEvent.type(input, "¿Cuándo son los exámenes?");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  const alert = await screen.findByRole("alert");
  expect(
    within(alert).getByText(
      "Hay mucha gente preguntando a la vez: espera unos segundos y vuelve a intentarlo",
    ),
  ).toBeInTheDocument();
  expect(input).toHaveValue("¿Cuándo son los exámenes?");
  expect(screen.getByRole("button", { name: "Enviar" })).toBeEnabled();
});

test("muestra el mensaje del backend en los demás errores", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [
    {
      status: 401,
      body: {
        error: { kind: "credentials", message: "Las claves de AWS no son válidas: revisa .env.", detail: null },
      },
    },
  ]);
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "Hola");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  const alert = await screen.findByRole("alert");
  expect(within(alert).getByText("Las claves de AWS no son válidas: revisa .env.")).toBeInTheDocument();
});

test("el botón de enviar se desactiva mientras se espera la respuesta", async () => {
  let release: (value: Response) => void = () => {};
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url === "/api/assistant") return new Response(JSON.stringify(ASSISTANT), { status: 200 });
      return new Promise<Response>((resolve) => (release = resolve));
    }),
  );
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "Hola");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  expect(screen.getByRole("button", { name: "Enviar" })).toBeDisabled();
  release(new Response(JSON.stringify(answer()), { status: 200 }));
  await screen.findByTestId("answer");
  expect(screen.getByRole("button", { name: "Enviar" })).toBeDisabled(); // campo vacío
});

test("config error shows banner with line", async () => {
  mockApi({
    status: 422,
    body: {
      error: {
        kind: "config",
        message: "Falta el campo obligatorio nombre.",
        field: "asistente.nombre",
        line: 4,
      },
    },
  });
  render(<ChatPage />);

  const banner = await screen.findByRole("alert");
  expect(within(banner).getByText("Falta el campo obligatorio nombre.")).toBeInTheDocument();
  expect(within(banner).getByText("asistente.nombre")).toBeInTheDocument();
  expect(within(banner).getByText("4")).toBeInTheDocument();
  expect(within(banner).getByText("Corrige config.yaml y recarga la página")).toBeInTheDocument();
  expect(screen.queryByRole("textbox", { name: "Tu pregunta" })).not.toBeInTheDocument();
});

test("session reset shows notice", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [
    { status: 200, body: answer({ sessionReset: true, configHash: "hash-2" }) },
  ]);
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "Hola");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  expect(
    await screen.findByText("Has cambiado la configuración: empiezo una conversación nueva"),
  ).toBeInTheDocument();
});

test("un error de configuración al preguntar dice cómo arreglarlo", async () => {
  mockApi({ status: 200, body: ASSISTANT }, [
    {
      status: 422,
      body: {
        error: { kind: "config", message: "Falta el campo obligatorio prompt.", field: "prompt", line: 20 },
      },
    },
  ]);
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "Hola");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  const alert = await screen.findByRole("alert");
  expect(within(alert).getByText("Hay un error en config.yaml")).toBeInTheDocument();
  expect(within(alert).getByText("Falta el campo obligatorio prompt.")).toBeInTheDocument();
  expect(within(alert).getByText("Corrige config.yaml y recarga la página")).toBeInTheDocument();
});

test("tras reiniciar la sesión por cambio de configuración, recarga la marca y usa la huella nueva", async () => {
  const renamed: Assistant = { ...ASSISTANT, name: "Nuevo nombre", color: "#fde047", emoji: "🧪", configHash: "hash-2" };
  const fetchMock = mockApi(
    [
      { status: 200, body: ASSISTANT },
      { status: 200, body: renamed },
    ],
    [
      { status: 200, body: answer({ sessionReset: true, configHash: "hash-2", sessionId: "sesion-9" }) },
      { status: 200, body: answer({ configHash: "hash-2", sessionId: "sesion-9" }) },
    ],
  );
  render(<ChatPage />);

  const input = await screen.findByRole("textbox", { name: "Tu pregunta" });
  await userEvent.type(input, "Primera");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  expect(await screen.findByRole("heading", { name: "Nuevo nombre" })).toBeInTheDocument();
  expect(within(screen.getByRole("banner")).getByText("🧪")).toBeInTheDocument();
  expect(document.documentElement.style.getPropertyValue("--color-primary")).toBe("#fde047");

  await userEvent.type(input, "Segunda");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  await waitFor(() => expect(screen.getAllByTestId("answer")).toHaveLength(2));

  expect(askBodies(fetchMock)[1]).toEqual({ question: "Segunda", sessionId: "sesion-9", configHash: "hash-2" });
  expect(fetchMock.mock.calls.filter(([url]) => url === "/api/assistant")).toHaveLength(2);
});

test("anuncia a los lectores de pantalla cuándo llega la respuesta", async () => {
  let release: (value: Response) => void = () => {};
  vi.stubGlobal(
    "fetch",
    vi.fn(async (url: string) => {
      if (url === "/api/assistant") return new Response(JSON.stringify(ASSISTANT), { status: 200 });
      return new Promise<Response>((resolve) => (release = resolve));
    }),
  );
  render(<ChatPage />);

  await userEvent.type(await screen.findByRole("textbox", { name: "Tu pregunta" }), "Hola");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));

  const status = screen.getByRole("status");
  expect(status).toHaveTextContent("Buscando en tus documentos…");
  release(new Response(JSON.stringify(answer()), { status: 200 }));
  await screen.findByTestId("answer");
  expect(screen.getByRole("status")).toBe(status);
  expect(status).toHaveTextContent("Respuesta lista");
});

test("new conversation clears session", async () => {
  const fetchMock = mockApi({ status: 200, body: ASSISTANT }, [
    { status: 200, body: answer() },
    { status: 200, body: answer({ sessionId: "sesion-2" }) },
    { status: 200, body: answer({ sessionId: "sesion-3" }) },
  ]);
  render(<ChatPage />);

  const input = await screen.findByRole("textbox", { name: "Tu pregunta" });
  await userEvent.type(input, "Primera");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  await screen.findByTestId("answer");

  await userEvent.type(input, "Segunda");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  await waitFor(() => expect(screen.getAllByTestId("answer")).toHaveLength(2));

  await userEvent.click(screen.getByRole("button", { name: "Nueva conversación" }));
  expect(screen.queryByTestId("answer")).not.toBeInTheDocument();
  expect(screen.getByText("Pregúntame sobre el reglamento del instituto.")).toBeInTheDocument();

  await userEvent.type(input, "Tercera");
  await userEvent.click(screen.getByRole("button", { name: "Enviar" }));
  await screen.findByTestId("answer");

  expect(askBodies(fetchMock)).toEqual([
    { question: "Primera", sessionId: null, configHash: "hash-1" },
    { question: "Segunda", sessionId: "sesion-1", configHash: "hash-1" },
    { question: "Tercera", sessionId: null, configHash: "hash-1" },
  ]);
});
