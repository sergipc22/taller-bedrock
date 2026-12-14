import type { Citation } from "../types";
import { segmentAnswer } from "./segmentAnswer";

function cita(supports: string[]): Citation {
  return { text: "…", source: "apuntes.pdf", page: 3, uri: "s3://b/apuntes.pdf", url: null, supports };
}

test("sin citas la respuesta es un solo trozo sin marcas", () => {
  expect(segmentAnswer("Texto.", [])).toEqual([{ text: "Texto.", markers: [] }]);
});

test("coloca la marca justo después del fragmento que respalda", () => {
  const respuesta = "La entrega es el viernes. Hay que subirla a Aules.";

  expect(segmentAnswer(respuesta, [cita(["La entrega es el viernes."])])).toEqual([
    { text: "La entrega es el viernes.", markers: [1] },
    { text: " Hay que subirla a Aules.", markers: [] },
  ]);
});

test("numera las fuentes por su orden en la lista de citas", () => {
  expect(segmentAnswer("Primero. Segundo.", [cita(["Primero."]), cita(["Segundo."])])).toEqual([
    { text: "Primero.", markers: [1] },
    { text: " Segundo.", markers: [2] },
  ]);
});

test("un fragmento respaldado por dos fuentes lleva las dos marcas en orden", () => {
  expect(segmentAnswer("Uno.", [cita(["Uno."]), cita(["Uno."])])).toEqual([
    { text: "Uno.", markers: [1, 2] },
  ]);
});

test("una misma fuente que respalda dos fragmentos repite su número", () => {
  expect(segmentAnswer("A. B.", [cita(["A.", "B."])])).toEqual([
    { text: "A.", markers: [1] },
    { text: " B.", markers: [1] },
  ]);
});

test("un fragmento que no aparece en la respuesta no lleva marca", () => {
  expect(segmentAnswer("Texto.", [cita(["No está."])])).toEqual([{ text: "Texto.", markers: [] }]);
});

test("ignora fragmentos vacíos", () => {
  expect(segmentAnswer("Texto.", [cita([""])])).toEqual([{ text: "Texto.", markers: [] }]);
});
