import type { TFunction } from "i18next";
import type { TraceEntry } from "../api/client";
import { formatNumber } from "../format";

const QUIET = new Set(["inherit.not_applicable", "fallback.not_needed", "normalise.in_scope", "validate.ok"]);

const capitalise = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

/** One trace entry as a Danish sentence, from the templates in da.json. */
export function explain(entry: TraceEntry, t: TFunction): { text: string; quiet: boolean } {
  const p: Record<string, unknown> = { ...entry.inputs, ...entry.outcome };
  const params: Record<string, string> = {};
  for (const [k, v] of Object.entries(p)) {
    if (typeof v === "number") params[k] = formatNumber(v);
    else if (v == null) params[k] = "–";
    else if (typeof v === "string") params[k] = v;
  }
  if (typeof p.dimension === "string") {
    const dim = t(`dimension.${p.dimension}`);
    params.dimension = dim;
    params.Dimension = capitalise(dim);
  }
  if (typeof p.primary_dimension === "string") params.dimension = t(`dimension.${p.primary_dimension}`);
  if (entry.code === "sortvalues.set") {
    const first = String(p.primary_dimension ?? "");
    const second = first === "height" ? "width" : "height";
    params.primary = `${t(`dimension.${first}`)} (${params.primary} mm)`;
    params.secondary = `${t(`dimension.${second}`)} (${params.secondary} mm)`;
  }
  if (Array.isArray(p.flags)) params.flags = (p.flags as string[]).map((f) => t(`flags.${f}`).toLowerCase()).join(", ");
  return { text: t(`trace.${entry.code}`, params), quiet: QUIET.has(entry.code) };
}
