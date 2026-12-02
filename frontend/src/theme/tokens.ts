/**
 * TCM Group identity (from tcmgroup.dk). The only source of colours, fonts and sizes in the interface.
 * Components use the CSS variables produced by `cssVariables()`, never literal values.
 */

export const color = {
  ink: "#151515", // headings, footer background
  text: "#333333", // body, tables, forms
  textSecondary: "#6D6E70", // secondary text, M3 codes
  primary: "#238296", // primary button
  primaryHover: "#1C6B7C",
  onPrimary: "#FFFFFF",
  tint: "#E0EDED", // selected rows, run-block bands
  page: "#F8F8F8", // page background
  surface: "#FFFFFF", // header, cards
  border: "#E7E7E7",
  onInk: "#FFFFFF",
  onInkMuted: "#A9AAAB",
  warning: "#B7862B", // muted amber: "Kræver beslutning"
  warningTint: "#F6EEDC",
  error: "#A94442", // muted red: errors
  errorTint: "#F4E1E0",
  success: "#4E7D5B",
} as const;

export const font = {
  heading: '"Times New Roman", Times, serif',
  body: '"Open Sans", "Segoe UI", Arial, sans-serif',
} as const;

export const size = {
  pageTitle: "28px",
  sectionTitle: "18px",
  menu: "13px",
  body: "14px",
  small: "12px",
  code: "12px",
  lead: "15px",
  badge: "11px",
  wordmark: "22px",
} as const;

export const weight = {
  heading: 900,
  body: 400,
  strong: 600,
} as const;

export const space = {
  xs: "4px",
  sm: "8px",
  md: "16px",
  lg: "24px",
  xl: "40px",
  xxl: "64px",
} as const;

export const layout = {
  headerHeight: "72px",
  navHeight: "48px",
  footerHeight: "36px",
  contentMax: "1600px",
  radius: "2px",
  shadow: "0 8px 24px rgba(21, 21, 21, 0.08)",
} as const;

/** CSS custom properties for :root, generated from the tokens above. */
export function cssVariables(): Record<string, string> {
  const vars: Record<string, string> = {};
  const add = (prefix: string, group: Record<string, string | number>) => {
    for (const [k, v] of Object.entries(group)) {
      vars[`--${prefix}-${k.replace(/[A-Z]/g, (m) => `-${m.toLowerCase()}`)}`] = String(v);
    }
  };
  add("color", color);
  add("font", font);
  add("size", size);
  add("weight", weight);
  add("space", space);
  add("layout", layout);
  return vars;
}

export function applyTokens(root: HTMLElement = document.documentElement): void {
  for (const [k, v] of Object.entries(cssVariables())) root.style.setProperty(k, v);
}
