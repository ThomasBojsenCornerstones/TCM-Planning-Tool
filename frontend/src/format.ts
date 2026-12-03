/** Danish formats: 9.999 · 120,5 mm · 1. okt. 2026 · 07:00 */

const number = new Intl.NumberFormat("da-DK", { maximumFractionDigits: 2 });
const day = new Intl.DateTimeFormat("da-DK", { day: "numeric", month: "short", year: "numeric" });
const weekday = new Intl.DateTimeFormat("da-DK", { weekday: "short", day: "numeric", month: "short" });
const clock = new Intl.DateTimeFormat("da-DK", { hour: "2-digit", minute: "2-digit", hour12: false });

const asDate = (value: string | Date) => (typeof value === "string" ? new Date(value) : value);

export const formatNumber = (value: number | null | undefined) => (value == null ? "–" : number.format(value));
export const formatMm = (value: number | null | undefined) => (value == null ? "–" : `${number.format(value)} mm`);
export const formatDate = (value: string | Date) => day.format(asDate(value));
export const formatDay = (value: string | Date) => weekday.format(asDate(value));
export const formatTime = (value: string | Date) => clock.format(asDate(value)).replace(".", ":");
export const formatDateTime = (value: string) => `${formatDate(value)} · ${formatTime(value)}`;
/** "2026-10-01" (no time zone) -> "1. okt. 2026" */
export const formatIsoDay = (iso: string) => {
  const [y, m, d] = iso.split("-").map(Number);
  return day.format(new Date(y, m - 1, d));
};
