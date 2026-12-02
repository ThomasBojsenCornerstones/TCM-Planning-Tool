export type Scope = { id: string; parent_id: string | null; kind: "global" | "factory" | "work_centre"; name_da: string };

export type Status = {
  scope: { id: string; name_da: string };
  rules: number;
  rules_approved: number;
  rule_set_version: number;
  last_run: { id: number; at: string } | null;
};

export type RuleCard = {
  key: string;
  type: string;
  step: string;
  title_da: string;
  sentence_da: string;
  description_en: string;
  source: string;
  scope_proposal: string;
  scope_id: string;
  version: number;
  status: "draft" | "approved" | "retired";
  owner: string | null;
  approved_by: string | null;
  approved_at: string | null;
  assumptions: { text: string; confirmed: boolean }[];
};

async function get<T>(path: string, params?: Record<string, string>): Promise<T> {
  const query = params ? `?${new URLSearchParams(params)}` : "";
  const res = await fetch(`/api${path}${query}`);
  if (!res.ok) throw new Error(`${res.status} ${path}`);
  return (await res.json()) as T;
}

export const api = {
  scopes: () => get<Scope[]>("/scopes"),
  status: (scope: string) => get<Status>("/status", { scope }),
  rules: (scope: string) => get<RuleCard[]>("/rules", { scope }),
};
