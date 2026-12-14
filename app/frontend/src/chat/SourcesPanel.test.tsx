import { render, screen } from "@testing-library/react";

import type { Citation } from "../types";
import { SourcesPanel } from "./SourcesPanel";

const WEB_URL = "https://portal.edu.gva.es/iesperemaria/horaris";
const WEB_SOURCE = "portal.edu.gva.es/iesperemaria/horaris";

function cita(overrides: Partial<Citation> = {}): Citation {
  return {
    text: "El horario de secretaría es de 9 a 14 h.",
    source: WEB_SOURCE,
    page: null,
    uri: WEB_URL,
    url: WEB_URL,
    supports: [],
    ...overrides,
  };
}

function pinta(citation: Citation) {
  render(<SourcesPanel turnId={1} citations={[citation]} activeSource={null} />);
}

test("una fuente web enlaza a la página original en una pestaña nueva", () => {
  pinta(cita());

  const enlace = screen.getByRole("link", { name: WEB_SOURCE });
  expect(enlace).toHaveAttribute("href", WEB_URL);
  expect(enlace).toHaveAttribute("target", "_blank");
  const rel = enlace.getAttribute("rel") ?? "";
  expect(rel).toContain("noopener");
  expect(rel).toContain("noreferrer");
});

test("una fuente de S3 (url null) se muestra como texto, sin enlace", () => {
  pinta(cita({ source: "calendario.pdf", uri: "s3://docs/calendario.pdf", url: null, page: 4 }));

  expect(screen.getByText("calendario.pdf")).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: "calendario.pdf" })).toBeNull();
});

test("una url javascript: no se convierte en enlace", () => {
  pinta(cita({ url: "javascript:alert(1)" }));

  expect(screen.getByText(WEB_SOURCE)).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: WEB_SOURCE })).toBeNull();
});

test("una url con el esquema en mayúsculas también se enlaza", () => {
  pinta(cita({ url: "HTTPS://portal.edu.gva.es/iesperemaria/horaris" }));

  expect(screen.getByRole("link", { name: WEB_SOURCE })).toBeInTheDocument();
});

test("una url malformada se muestra como texto, sin romper la ficha", () => {
  pinta(cita({ url: "https://" }));

  expect(screen.getByText(WEB_SOURCE)).toBeInTheDocument();
  expect(screen.queryByRole("link", { name: WEB_SOURCE })).toBeNull();
});

test("el enlace avisa a los lectores de pantalla de que abre una pestaña nueva", () => {
  pinta(cita());

  expect(screen.getByRole("link", { name: WEB_SOURCE })).toHaveAccessibleDescription(
    /se abre en una pestaña nueva/,
  );
});
