# Progress

Status per milestone in `prompts/MILESTONES.md`. "Verified" means covered by an automated test that passes.

| Milestone | State |
| --- | --- |
| M0 Foundation | Done (Docker not run in the build sandbox) |
| M1 Planning logic database and seed | Done |
| M2 Import adapter | Done; client-file tests waiting for `fixtures/private/` |
| M3 Rule engine, legacy parity | Done; golden sort keys verified, Excel sequence and 2 Dec counts waiting for client files |
| M4 Export adapter | Done; template comparison waiting for client file |
| M5 Planner screens | Built: import, plan, Hvorfor her?, decisions, schedule, send; e2e flow test from golden data |
| M6 Rule library | Read-only cards done; editing, drafts, "Prøv reglen" not started |
| M7 Comparison and second factory | Not started |

## How to run

```bash
make install   # venv + npm ci
make seed      # alembic upgrade + seed loader (idempotent)
make dev       # api :8000, web :5173
make lint
make test      # factory-code guard, pytest, Playwright (needs the api on :8000)
```

`make up` runs the same in Docker Compose.

## M0 – Foundation

- Layout: `backend/` (FastAPI, `app/{db,seed,rules,domain,ports,adapters,engine,language}`), `frontend/` (Vite/React/TS), `seed/`, `scripts/`, `fixtures/private/`.
- `frontend/src/theme/tokens.ts` holds every colour, font and size; `global.css` only uses the CSS variables generated from it.
- Shell: white top bar (product name left, logo centred, EN and factory selector right), menu row below, slim dark footer with factory, rule-set approval count and last run.
  - Design choice: the menu sits on its own row under the logo. The five workflow pages are numbered steps on the left (HENT ORDRER → SEND TIL M3); setup pages sit on the right. Eight items plus a centred logo did not fit one row at 1440 px.
- Logo: `frontend/public/brand/tcm-group-logo.svg` when TCM supplies it; a typographic wordmark until then.
- `scripts/check_factory_codes.py` reads the codes from `seed/` and fails if they appear in `backend/app`, `backend/alembic` or `frontend/src`. Runs in `make lint`, `make test` and CI.

## M1 – Planning logic database

- Tables: `scopes`, `rules`, `rule_versions` (params, status, owner, created_by, approved_by, approved_at), `rule_assumptions`, `settings`, `item_groups`, `gtc_codes`, `import_columns`, `export_columns`, plus `import_batches` and `plan_runs` for runs. Alembic migration `0001`. JSON columns only, so the schema runs on PostgreSQL.
- Scope resolution: work centre → factory → global; most specific wins for rules, settings and reference rows (merged by key).
- Rule versions: the latest approved version at the most specific scope wins. With nothing approved, the seeded version runs (trace marks it draft). A planner's draft never affects a run.
- Parameters validated by a Pydantic schema per rule type (`app/rules/schemas.py`).
- Seed loader is idempotent and never overwrites planner changes.

## M2 – Import

- `ports/OrderSource`; `adapters/cms100_file` (.xlsx, .xlsm, .csv with `;`, `,` or tab); `adapters/m3_api` mock.
- The header row is found by matching the mapped headers, with any number of title rows above and any column offset; columns are read by position because "Sched no" appears three times.
- Validation report: rows read/accepted, rejections with reasons (no order number, duplicate), warnings (row limit, schedule-number columns disagree, mixed number/text normalised, unreadable cells, header mismatch). Wrong layout, unknown file type or a damaged/truncated .xlsx are rejected with a Danish message. `import_row_limit_action: stop` blocks planning.
- Dates: date cell, YYYYMMDD, DDMMYY with or without leading zero (151026 → 15 Oct 2026; 71026 → 7 Oct 2026). Times HMM → "07:00". Status and routing padded to two characters (`pad_to` column in the import mapping).

## M3 – Engine

- Seven rule types, five steps, trace entry per rule per order (`step, rule, version, status, code, inputs, outcome`). Trace codes are rendered by the interface through `da.json` (M5).
- Excel sort semantics (`engine/excel_sort.py`): numbers < text < blanks ascending; text > numbers descending, blanks last; formula `""` is text; case-insensitive; hyphen/apostrophe ignored; stable. Improved mode treats `""` as missing.
- Blocks break on `block_break_fields` (GTC, family, primary value).
- `missing_rule_behaviour: needs_decision` takes orders without a rule out of the sequence and lists them for decision.
- Verified: all 102 golden orders match family, height, width, primary and secondary values and the Bredde/Højde/MANGLER REGEL column.

## M4 – Export

- `ports/PlanSink`; `adapters/pms170mi_file` (34 columns, field names row 1, descriptions row 2, orders from row 3); M3 API mock sink.
- STDT written as YYYYMMDD number, MSTI as HMM number (700); all other fields text.
- CONO, PSTS and DSP flags come from the factory's `m3` block in `factories.yaml` (export mapping source `factory` / `factory_flag`).
- When `fixtures/private/pms170mi_template.xlsx` exists, rows 1–2 are copied from it and its field names are checked against the mapping.

## Seed changes made during the build

- `rules.yaml`: added **R14 "Kontrol før planen sendes"** (type `validate`, step 5). The milestone asks for a trace entry in every step, and no rule in the catalogue covered step 5. The 13 workbook rules are unchanged.
- `cms100_import_mapping.csv`: new column `pad_to` (2 for status and alternative routing).
- `pms170mi_export_mapping.csv`: CONO, PSTS and DSP1–8 now point at factory config instead of literal values; new empty column `description` for row 2.

## Open

- `docs/BUILD_PLAN.md` and `docs/ANALYSIS.md` were not in the starter package; the build followed CLAUDE.md, MILESTONES.md and the seed files.
- Client files in `fixtures/private/` are needed to close the skipped tests: 2 Dec export (9,999 rows; 6,520/8,714/1,053 counts), master workbook (102 orders, sheet choice), `expected_sequence.csv` (Excel sequence parity, including Danish collation of e.g. HKORRÅ), PMS170MI template (row-2 descriptions).
- Row-2 descriptions for the PMS170MI file: taken from the template when present; otherwise the field name is repeated.
- Which sheet in the master workbook holds the 102 orders: the adapter takes the first sheet with CMS100 headers; a sheet name can be passed explicitly.
- Assumptions in `rules.yaml` are in English and appear so on the rule cards.
- `make up` (Docker) not run in the build sandbox.

## M5 – Planner screens and visual design

- **The line.** Under the top bar, the five workflow steps are drawn as stations on a production line. Each station shows where the work stands (ordrer hentet, blokke, at afgøre, blokke med tidsplan, klar til at sende) and turns teal when done, amber when something needs a decision. Setup pages (regler, fabrikker, historik) sit to the right.
- **Hent ordrer:** drop zone, validation report with key figures and issues, "Næste skridt" panel that creates the plan.
- **Plan:** key figures, technology-group index with progress bars, search and "Kun markerede", virtualised grid with GTC bands and block markers. Clicking an order opens **Hvorfor her?**: a drawer with position, block and primary value, a one-line summary (GTC → familie → først → mål) and a timeline of every rule per step.
- **Kræver beslutning:** grouped by reason, with item-group chips and the affected orders.
- **Tidsplan:** blocks grouped by GTC; select one, several or a whole group and set date, time and schedule number in a floating action bar.
- **Send til M3:** checklist, download (enabled when every block has a schedule), preview of the first rows of the PMS170MI file.
- **Planlægningsregler** (read-only), **Fabrikker** (scope tree, M3 setup, settings, item groups, GTC with "Egen"/"Arvet fra"), **Historik**.
- Design: editorial serif headings and key figures, hairlines instead of boxes, small-caps labels, tint for selection and run blocks; every value comes from `tokens.ts`.
- New endpoints: `GET /api/imports`, `GET /api/plans`, `GET /api/plans/{id}/export/preview`; `/api/scopes` returns the factory config.
- Tests: `e2e/shell.spec.ts` (menu, headings, language, no horizontal overflow at 1440 px, rule library) and `e2e/flow.spec.ts` (upload a CSV built from `seed/golden` → plan → Hvorfor her? → schedule all blocks → download).

## Demo data

`fixtures/demo/` holds two CMS100 exports built from `seed/golden` (`scripts/make_demo_import.py`); `tests/test_demo_files.py` checks they import and plan.

## Next

- M5 open: deciding an order from "Kræver beslutning" (today the page shows and explains; the decision is made in the rule tables).
- M6: rule editing, drafts, approval and "Prøv reglen".
