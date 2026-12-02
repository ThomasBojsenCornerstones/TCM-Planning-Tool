/** Danish formats: 9.999 · 120,5 mm · 1. okt. 2026 · 07:00 */

const number = new Intl.NumberFormat("da-DK", { maximumFractionDigits: 2 });
const day = new Intl.DateTimeFormat("da-DK", { day: "numeric", month: "short", year: "numeric" });
const clock = new Intl.DateTimeFormat("da-DK", { hour: "2-digit", minute: "2-digit", hour12: false });

export const formatNumber = (value: number) => number.format(value);
export const formatMm = (value: number) => `${number.format(value)} mm`;
export const formatDate = (value: string | Date) => day.format(typeof value === "string" ? new Date(value) : value);
export const formatTime = (value: string | Date) =>
  clock.format(typeof value === "string" ? new Date(value) : value).replace(".", ":");
export const formatDateTime = (value: string) => `${formatDate(value)} ${formatTime(value)}`;
