const HEX_COLOR = /^#[0-9a-fA-F]{6}$/;
export const DEFAULT_COLOR = "#1e3a8a";
const LIGHT_TEXT = "#ffffff";
const DARK_TEXT = "#17181c";

function luminance(hex: string): number {
  const channel = (start: number) => {
    const c = parseInt(hex.slice(start, start + 2), 16) / 255;
    return c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
  };
  return 0.2126 * channel(1) + 0.7152 * channel(3) + 0.0722 * channel(5);
}

/**
 * El color lo elige cada alumno en config.yaml y puede ser muy claro: el texto
 * que va encima es blanco o casi negro, el que dé más contraste (criterio
 * WCAG), para que ningún botón quede ilegible.
 */
export function onPrimaryColor(hex: string): string {
  const l = luminance(hex);
  const withWhite = 1.05 / (l + 0.05);
  const withDark = (l + 0.05) / (luminance(DARK_TEXT) + 0.05);
  return withWhite >= withDark ? LIGHT_TEXT : DARK_TEXT;
}

function escapeXml(text: string): string {
  return text.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]!);
}

function emojiFavicon(emoji: string): string {
  // El favicon es un SVG con el emoji dentro; se escapa por si config.yaml trae otra cosa
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">` +
    `<text y=".9em" font-size="90">${escapeXml(emoji)}</text></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}

/** Aplica la marca del alumno: color principal, título de la pestaña y favicon. */
export function applyBrand(
  color: string,
  identity: { name?: string; emoji?: string } = {},
  doc: Document = document,
): void {
  const primary = HEX_COLOR.test(color) ? color : DEFAULT_COLOR;
  const root = doc.documentElement;
  root.style.setProperty("--color-primary", primary);
  root.style.setProperty("--color-on-primary", onPrimaryColor(primary));

  if (identity.name) doc.title = identity.name;

  if (identity.emoji) {
    let icon = doc.querySelector<HTMLLinkElement>('link[rel="icon"]');
    if (!icon) {
      icon = doc.createElement("link");
      icon.rel = "icon";
      doc.head.appendChild(icon);
    }
    icon.setAttribute("href", emojiFavicon(identity.emoji));
  }
}
