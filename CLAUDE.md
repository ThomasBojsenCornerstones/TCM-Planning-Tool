# Planning on the line – POC

Web tool that replaces the Excel workbook "MASTER Planlægning på gaden PMS100 - PMS170" for facility 130.
It reads the M3 CMS100 export, sequences orders with rules planners can read and change, and writes the PMS170MI Updat upload file.

Full plan: `docs/BUILD_PLAN.md`. Analysis of the workbook: `docs/ANALYSIS.md`. Work one milestone at a time (`prompts/MILESTONES.md`).

## Non-negotiable rules

1. **Business language first.** Every rule, setting, warning and button is shown in plain Danish as a planner would say it. M3 codes appear second, in grey: "Sidepaneler (SIDE)". All UI text lives in `frontend/src/i18n/da.json` (and `en.json`). Rule sentences are generated from rule parameters by templates in `backend/app/language/`, never hand-written per rule.
2. **Rules as data, logic as code.** The engine implements rule types. Rule instances, reference tables, thresholds and settings live in the database, loaded from `seed/`.
3. **No factory in code.** No facility number, item group, GTC code, work centre, status value or company number in source code outside `seed/` and tests. CI greps for them.
4. **Every placement is explained.** Each rule writes a trace entry per order (rule key, version, inputs, outcome). The UI shows it under "Hvorfor her?".
5. **Nothing silent.** Never sort an order by a hidden default unless the setting `missing_rule_behaviour` is `legacy_height_and_flag`. Reject or warn on truncated or malformed files.
6. **Parity before improvement.** Legacy mode must reproduce the workbook exactly (`seed/golden/`). Do not change legacy behaviour to "fix" it; add an improved option behind a setting.
7. **Adapters at the edges.** Core code depends only on `ports/OrderSource` and `ports/PlanSink`. File adapters and M3 API mocks implement them.
8. **Client data stays local.** Files in `fixtures/private/` are never committed, logged in full, or copied into tests. Tests that need them are skipped when the files are absent.

## Look and feel (TCM Group identity, from tcmgroup.dk)

Put these in `frontend/src/theme/tokens.ts` and use nothing else.

- Header: white; main menu left in small capitals (13 px); TCM Group logo centred (file supplied by TCM in `frontend/public/brand/`, never hot-linked); "EN" language switch and factory selector right.
- Headings: Times New Roman, uppercase, weight 900, colour #151515 (page titles 28 px).
- Body, tables and forms: Open Sans, colour #333333.
- Primary button: background #238296, white text.
- Light tint (selected rows, run-block bands): #E0EDED.
- Neutrals: #F8F8F8 (page background), #E7E7E7 (borders), #6D6E70 (secondary text, M3 codes).
- Footer: #151515, slim, shows factory, rule version and last run.
- Status: muted amber for "Kræver beslutning", muted red for errors (define in tokens).
- No photo banners. Desktop first; no mobile layout in the POC.

Menu: HENT ORDRER · PLAN · KRÆVER BESLUTNING · TIDSPLAN · SEND TIL M3 · PLANLÆGNINGSREGLER · FABRIKKER · HISTORIK

## Formats

- Danish number format in the UI (9.999; 120,5 mm). Dates "1. okt. 2026"; times "07:00".
- Upload file: STDT = YYYYMMDD, MSTI = HMM without leading zero (700).
- Import: start date may be an Excel date, YYYYMMDD or DDMMYY (with or without leading zero).
- Status, routing and product numbers are text; keep leading zeros.

## Stack

Backend: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2 + Alembic, SQLite (schema must also run on PostgreSQL), openpyxl, pytest.
Frontend: React 18 + TypeScript + Vite, Radix UI primitives, TanStack Table + Query, react-i18next, Playwright.
Run: `make up` (Docker Compose: api, web). `make test` runs all tests.

## Definition of done for every milestone

- Acceptance criteria in `prompts/MILESTONES.md` pass as automated tests where possible.
- `make test` and lint are green.
- New UI text exists in `da.json`; new rule parameters have a sentence template and a test that changing the parameter changes the sentence.
- Summarise what was built and what is left in `docs/PROGRESS.md`.
