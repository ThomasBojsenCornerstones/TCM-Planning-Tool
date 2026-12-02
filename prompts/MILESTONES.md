# Milestone prompts for Claude Code

Start each milestone in a fresh Claude Code session from the repository root. Paste the prompt. Do not start the next milestone until the acceptance criteria pass.

---

## M0 – Foundation

Read CLAUDE.md and docs/BUILD_PLAN.md. Build milestone M0:
- Repository layout as in BUILD_PLAN.md ("Architecture, tech stack and repository").
- Docker Compose with services `api` (FastAPI) and `web` (Vite/React), a Makefile with `up`, `down`, `test`, `lint`, `seed`.
- `frontend/src/theme/tokens.ts` with the TCM tokens from CLAUDE.md; `da.json` and `en.json` with the menu items.
- App shell: TCM-style header (menu left in small capitals, logo placeholder centred until TCM's logo file is added to `frontend/public/brand/`, "EN" and factory selector right), empty page per menu item, slim dark footer.
- CI script that fails if facility numbers, item-group codes or GTC codes appear in source outside `seed/` and tests.

Acceptance: `make up` serves the shell; `make test` and `make lint` are green; the header matches the description.

---

## M1 – Planning logic database and seed

Build milestone M1: the tables in BUILD_PLAN.md ("Planning logic database"), Alembic migrations, and a seed loader that reads everything in `seed/` (factories.yaml, rules.yaml, settings.yaml, item_groups.csv, gtc_codes.csv, both mapping files). Implement scope resolution: work centre, then factory, then global; most specific wins. Rule parameters are validated against a Pydantic schema per rule type.

Acceptance: running the seed twice gives no duplicates; tests cover a global rule, a factory override and a work-centre override; a rule version stores who approved it and when; all 13 rules, 16 item groups and 36 GTC codes are loaded for facility:130.

---

## M2 – Import adapter

Build milestone M2: `ports/OrderSource`, `adapters/cms100_file` for .xlsx and .csv following `seed/cms100_import_mapping.csv`, and `adapters/m3_api` as a mock returning canonical orders. Produce a validation report: rows read, rows rejected with reasons, warnings (row limit reached, schedule-number columns disagree, mixed types normalised).

Acceptance (with files in fixtures/private/, tests skipped if absent):
- The 2 Dec 2026 export loads 9,999 orders and raises the row-limit warning.
- The master workbook's 102 orders load with DDMMYY start dates read correctly (151026 → 2026-10-15; 71026 → 2026-10-07).
- Status 90 and "90" become "90"; routing 1 and "01" become "01".

---

## M3 – Rule engine, legacy parity

Build milestone M3: the seven rule types (normalise, inherit_from_reference, lookup_family, extract_dimensions, primary_dimension, sequence, validate), the five-step pipeline, and the explanation trace. Implement Excel sort semantics for legacy mode (see BUILD_PLAN.md "Parity with the workbook").

Acceptance:
- For the 102 orders in `seed/golden/master_sort_keys.csv`: family, height, width, primary and secondary sort values and the primary-dimension flag match exactly.
- The sequence equals `fixtures/private/expected_sequence.csv` (a real Excel sort of the master, prepared by Cornerstones).
- On the 2 Dec export: 6,520 orders without a rule, 8,714 without GTC, 1,053 without dimensions from the name.
- Every order has a trace with at least one entry per step.

---

## M4 – Export adapter

Build milestone M4: `ports/PlanSink`, `adapters/pms170mi_file` following `seed/pms170mi_export_mapping.csv` and the client's template in fixtures/private/, and an M3 API mock sink.

Acceptance: output matches the template column for column (34 columns, field names in row 1, descriptions in row 2); STDT is YYYYMMDD and MSTI is HMM; constants come from factory config, not code. Manual acceptance: a planner uploads the file in the M3 training environment without errors.

---

## M5 – Planner screens

Build milestone M5: HENT ORDRER, PLAN, KRÆVER BESLUTNING, TIDSPLAN, SEND TIL M3, HISTORIK, as described in BUILD_PLAN.md ("The planner's interface"). Plan screen: bands per GTC (with GTC description), families, size blocks; "Hvorfor her?" per order from the trace. Scheduling: set start date, time and schedule number for one or more blocks at once.

Acceptance: a planner completes import → plan → decisions → schedule → export on the 2 Dec export without help; Playwright tests cover the flow; the plan scrolls smoothly at 10,000 orders; all text in Danish from da.json.

---

## M6 – Rule library

Build milestone M6: PLANLÆGNINGSREGLER with rule cards grouped by step (sentence, example from the last run, why, scope, owner, status, version, source), editing through forms and grids (item-group table with a dropdown "bredde først / højde først"), versions, draft → approve, "Prøv reglen" (runs a draft against the last import and lists orders that move), test cases, assumptions with confirmed/not confirmed. Settings from settings.yaml appear as questions with plain answers.

Acceptance: a planner changes SHELF from height first to width first as a draft, sees which orders move, approves, and the next run uses version 2; a test proves that changing a parameter changes the card's sentence.

---

## M7 – Comparison and second factory

Build milestone M7: comparison report (this tool's sequence vs the Excel sequence), full run history, and the FABRIKKER screen. Then create "Fabrik Demo" through the UI only: inherit global rules, override one rule, add its own small GTC list, run a plan on a fictional test file.

Acceptance: no code change is needed for the demo factory; in legacy mode the comparison shows no difference from Excel; in improved mode every moved order is listed with the reason.
