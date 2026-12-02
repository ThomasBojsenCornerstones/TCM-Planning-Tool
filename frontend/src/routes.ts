export type MenuItem = { key: string; path: string; step?: number };

/** The planner's flow, in order, then the setup pages. */
export const WORKFLOW: MenuItem[] = [
  { key: "import", path: "/hent-ordrer", step: 1 },
  { key: "plan", path: "/plan", step: 2 },
  { key: "decisions", path: "/kraever-beslutning", step: 3 },
  { key: "schedule", path: "/tidsplan", step: 4 },
  { key: "send", path: "/send-til-m3", step: 5 },
];

export const SETUP: MenuItem[] = [
  { key: "rules", path: "/planlaegningsregler" },
  { key: "factories", path: "/fabrikker" },
  { key: "history", path: "/historik" },
];

export const MENU: MenuItem[] = [...WORKFLOW, ...SETUP];
