/**
 * TCM Group identity (from tcmgroup.dk). The only source of colours, fonts, sizes and motion in the interface.
 * Components use the CSS variables produced by `cssVariables()`, never literal values.
 */

export const color = {
  ink: "#151515", // headings, footer background
  text: "#333333", // body, tables, forms
  textSecondary: "#6D6E70", // secondary text, M3 codes
  textFaint: "#9C9D9F",
  primary: "#238296", // primary button, the line
  primaryHover: "#1C6B7C",
  primaryDeep: "#155866",
  primarySoft: "#F1F7F7",
  onPrimary: "#FFFFFF",
  tint: "#E0EDED", // selected rows, run-block bands
  page: "#F8F8F8", // page background
  surface: "#FFFFFF", // header, panels
  sunken: "#F3F3F2",
  border: "#E7E7E7",
  borderStrong: "#D6D6D6",
  hairline: "#EFEFEF",
  onInk: "#FFFFFF",
  onInkMuted: "#9FA0A2",
  warning: "#A8791F", // muted amber: "Kræver beslutning"
  warningTint: "#F8F1E2",
  error: "#A94442", // muted red: errors
  errorTint: "#F6E5E4",
  success: "#4E7D5B",
  successTint: "#E8F0EA",
  overlay: "rgba(21, 21, 21, 0.28)",
} as const;

export const font = {
  heading: '"Times New Roman", Times, serif',
  body: '"Open Sans", "Segoe UI", Arial, sans-serif',
} as const;

export const size = {
  display: "44px", // key figures
  figure: "30px",
  pageTitle: "28px",
  sectionTitle: "18px",
  lead: "16px",
  body: "14px",
  menu: "13px",
  small: "12px",
  micro: "11px",
  wordmark: "21px",
} as const;

export const weight = {
  heading: 900,
  body: 400,
  strong: 600,
  bold: 700,
} as const;

export const space = {
  xxs: "2px",
  xs: "4px",
  sm: "8px",
  md: "16px",
  lg: "24px",
  xl: "40px",
  xxl: "64px",
} as const;

export const layout = {
  topbarHeight: "64px",
  railHeight: "76px",
  footerHeight: "32px",
  contentMax: "1480px",
  gutter: "48px",
  radius: "2px",
  radiusLg: "4px",
  rowHeight: "38px",
  drawerWidth: "560px",
  shadowSm: "0 1px 2px rgba(21, 21, 21, 0.06)",
  shadow: "0 6px 20px rgba(21, 21, 21, 0.07)",
  shadowLg: "0 24px 64px rgba(21, 21, 21, 0.16)",
} as const;

export const motion = {
  fast: "120ms",
  base: "220ms",
  ease: "cubic-bezier(0.2, 0.7, 0.2, 1)",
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
  add("motion", motion);
  return vars;
}

export function applyTokens(root: HTMLElement = document.documentElement): void {
  for (const [k, v] of Object.entries(cssVariables())) root.style.setProperty(k, v);
}
