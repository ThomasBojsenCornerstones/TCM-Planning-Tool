/** A small line-icon set, drawn on a 20 px grid with 1.5 px strokes. */
const PATHS: Record<string, string> = {
  upload: "M10 13V3m0 0L6 7m4-4 4 4M3 13v3a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3",
  download: "M10 3v10m0 0-4-4m4 4 4-4M3 13v3a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1v-3",
  check: "M4.5 10.5 8 14l7.5-8",
  arrow: "M4 10h12m0 0-4.5-4.5M16 10l-4.5 4.5",
  close: "M5 5l10 10M15 5 5 15",
  search: "M9 15a6 6 0 1 0 0-12 6 6 0 0 0 0 12Zm4.5-1.5L17 17",
  alert:
    "M10 7v4m0 3h.01M8.6 3.5 2.4 14.5A1.6 1.6 0 0 0 3.8 17h12.4a1.6 1.6 0 0 0 1.4-2.5L11.4 3.5a1.6 1.6 0 0 0-2.8 0Z",
  info: "M10 9v5m0-8h.01M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z",
  chevron: "M6 8l4 4 4-4",
  file: "M12 2H6a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h9a1 1 0 0 0 1-1V6l-4-4Zm0 0v4h4",
  minus: "M5 10h10",
  clock: "M10 5.5V10l3 2M10 18a8 8 0 1 0 0-16 8 8 0 0 0 0 16Z",
};

export type IconName = keyof typeof PATHS;

export function Icon({ name, size = 18 }: { name: IconName; size?: number }) {
  return (
    <svg width={size} height={size} viewBox="0 0 20 20" fill="none" aria-hidden focusable="false">
      <path d={PATHS[name]} stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}
