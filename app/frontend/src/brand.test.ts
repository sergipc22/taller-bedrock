import { applyBrand, onPrimaryColor } from "./brand";

afterEach(() => {
  document.documentElement.removeAttribute("style");
  document.head.innerHTML = "";
  document.title = "";
});

test("light color gets dark text", () => {
  expect(onPrimaryColor("#fde047")).toBe("#17181c");
  applyBrand("#fde047");
  const root = document.documentElement.style;
  expect(root.getPropertyValue("--color-primary")).toBe("#fde047");
  expect(root.getPropertyValue("--color-on-primary")).toBe("#17181c");
});

test("dark color gets white text", () => {
  expect(onPrimaryColor("#1e3a8a")).toBe("#ffffff");
  applyBrand("#1e3a8a");
  expect(document.documentElement.style.getPropertyValue("--color-on-primary")).toBe("#ffffff");
});

test("pone el nombre como título y el emoji como favicon", () => {
  applyBrand("#1e3a8a", { name: "Mi asistente", emoji: "📚" });

  expect(document.title).toBe("Mi asistente");
  const icon = document.querySelector<HTMLLinkElement>('link[rel="icon"]');
  expect(decodeURIComponent(icon?.getAttribute("href") ?? "")).toContain("📚");
});

test("un color que no es #RRGGBB cae al color por defecto", () => {
  applyBrand("rojo");
  expect(document.documentElement.style.getPropertyValue("--color-primary")).toBe("#1e3a8a");
});
