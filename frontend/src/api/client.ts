export type Scope = {
  id: string;
  parent_id: string | null;
  kind: "global" | "factory" | "work_centre";
  name_da: string;
  config: Record<string, unknown>;
};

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

export type Setting = {
  key: string;
  value: unknown;
  scope_id: string;
  options: string[] | null;
  question_da: string;
  options_da: Record<string, string> | null;
};

export type Issue = {
  code: string;
  message_da: string;
  rows: number[];
  count: number;
  detail: Record<string, unknown>;
};

export type Report = {
  source: string;
  filename: string | null;
  sheet: string | null;
  header_row: number | null;
  rows_read: number;
  rows_accepted: number;
  rejected: Issue[];
  warnings: Issue[];
  blocked: boolean;
};

export type ImportBatch = {
  id: number;
  filename: string | null;
  created_at: string | null;
  report: Report;
  orders: number;
};

export type Summary = {
  orders: number;
  in_plan: number;
  excluded: number;
  needs_decision: number;
  blocks: number;
  without_rule: number;
  without_gtc: number;
  without_dimensions: number;
  schedule_no_mismatch: number;
};

export type PlanValues = {
  order_no: string;
  gtc: string | null;
  gtc_description: string | null;
  item_group: string | null;
  item_name: string | null;
  product_no: string | null;
  family: string | null;
  height: number | null;
  width: number | null;
  primary_dimension: "height" | "width" | null;
  primary_sort_value: number | null;
  secondary_sort_value: number | null;
  flag?: string | null;
  responsible?: string | null;
  acquisition_code?: string | null;
  [key: string]: unknown;
};

export type PlanItem = {
  position: number | null;
  block: number | null;
  excluded: boolean;
  has_rule: boolean;
  flags: string[];
  needs_decision: string[];
  values: PlanValues;
};

export type BlockSchedule = { start_date?: string; start_time?: string; schedule_no?: string };

export type Plan = {
  id: number;
  scope_id: string;
  import_id: number;
  created_at: string | null;
  summary: Summary;
  rule_versions: Record<string, number>;
  schedule: Record<string, BlockSchedule>;
  items: PlanItem[];
};

export type PlanListItem = {
  id: number;
  created_at: string | null;
  summary: Summary;
  rule_versions: Record<string, number>;
  scheduled_blocks: number;
  filename: string | null;
  import_id: number;
};

export type TraceEntry = {
  step: string;
  rule: string;
  version: number;
  status: string;
  code: string;
  inputs: Record<string, unknown>;
  outcome: Record<string, unknown>;
};

export type ItemGroupRow = {
  item_group: string;
  family: string;
  finish_first: "height" | "width";
  business_name_da: string | null;
  scope_id: string;
};

export type GtcRow = { gtc: string; description: string; scope_id: string };

export class ApiError extends Error {
  constructor(
    public status: number,
    public messageDa: string | null,
  ) {
    super(messageDa ?? `HTTP ${status}`);
  }
}

async function request<T>(
  method: string,
  path: string,
  opts: { params?: Record<string, string>; body?: unknown } = {},
) {
  const query = opts.params ? `?${new URLSearchParams(opts.params)}` : "";
  const init: RequestInit = { method };
  if (opts.body instanceof FormData) init.body = opts.body;
  else if (opts.body !== undefined) {
    init.body = JSON.stringify(opts.body);
    init.headers = { "Content-Type": "application/json" };
  }
  const res = await fetch(`/api${path}${query}`, init);
  if (!res.ok) {
    let message: string | null = null;
    try {
      const data = await res.json();
      message = data?.detail?.message_da ?? (typeof data?.detail === "string" ? data.detail : null);
    } catch {
      /* no body */
    }
    throw new ApiError(res.status, message);
  }
  return (await res.json()) as T;
}

const get = <T>(path: string, params?: Record<string, string>) => request<T>("GET", path, { params });

export const api = {
  scopes: () => get<Scope[]>("/scopes"),
  status: (scope: string) => get<Status>("/status", { scope }),
  rules: (scope: string) => get<RuleCard[]>("/rules", { scope }),
  settings: (scope: string) => get<Setting[]>("/settings", { scope }),
  itemGroups: (scope: string) => get<ItemGroupRow[]>("/reference/item-groups", { scope }),
  gtcCodes: (scope: string) => get<GtcRow[]>("/reference/gtc-codes", { scope }),
  imports: (scope: string) => get<ImportBatch[]>("/imports", { scope, limit: "5" }),
  plans: (scope: string) => get<PlanListItem[]>("/plans", { scope }),
  plan: (id: number) => get<Plan>(`/plans/${id}`),
  trace: (planId: number, orderNo: string) =>
    get<{ order_no: string; position: number | null; trace: TraceEntry[] }>(
      `/plans/${planId}/orders/${encodeURIComponent(orderNo)}/trace`,
    ),
  upload: (scope: string, file: File) => {
    const body = new FormData();
    body.append("file", file);
    return request<{ id: number; report: Report; orders: number }>("POST", "/imports", { params: { scope }, body });
  },
  createPlan: (importId: number) => request<Plan>("POST", "/plans", { body: { import_id: importId } }),
  setSchedule: (
    planId: number,
    body: { blocks: number[]; start_date?: string; start_time?: string; schedule_no?: string },
  ) => request<{ schedule: Record<string, BlockSchedule> }>("PUT", `/plans/${planId}/schedule`, { body }),
  exportPreview: (planId: number) =>
    get<{
      fields: string[];
      descriptions: string[];
      rows: Record<string, string | number | null>[];
      total_rows: number;
    }>(`/plans/${planId}/export/preview`),
  exportUrl: (planId: number) => `/api/plans/${planId}/export`,
};
