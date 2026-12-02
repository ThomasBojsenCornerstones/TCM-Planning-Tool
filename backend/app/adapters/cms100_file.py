"""Adapter: M3 CMS100 export file (.xlsx / .xlsm / .csv) -> canonical orders + validation report.

The column layout comes from `seed/cms100_import_mapping.csv` (loaded into the database). The header row is
found by matching the mapped headers, so the same adapter reads the raw export and the pasted copy in the
master workbook. Columns are matched by position because the export repeats the header "Sched no".
"""

from __future__ import annotations

import csv
import io
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from app.domain.orders import CanonicalOrder, ImportRejected, ImportResult, ValidationReport
from app.domain.values import ValueProblem, is_blank, to_date, to_decimal, to_hhmm, to_text
from app.ports.order_source import ImportContext

HEADER_SCAN_ROWS = 25
HEADER_MATCH_SHARE = 0.8


def _norm_header(value: Any) -> str:
    return " ".join(str(value).split()).casefold() if value is not None else ""


class Cms100FileSource:
    name = "cms100_file"

    def read(
        self, payload: Any, context: ImportContext, filename: str | None = None, sheet: str | None = None
    ) -> ImportResult:
        """payload: a path, or bytes together with `filename` (extension decides the format)."""
        if isinstance(payload, str | Path):
            path = Path(payload)
            filename = filename or path.name
            data = path.read_bytes()
        else:
            data = payload
        if not filename:
            raise ImportRejected("Filnavnet mangler, så filtypen kan ikke afgøres.")
        suffix = Path(filename).suffix.lower()
        report = ValidationReport(source=self.name, filename=filename)
        if suffix in (".xlsx", ".xlsm"):
            sheets = self._xlsx_sheets(data, report)
        elif suffix in (".csv", ".txt"):
            sheets = [("csv", self._csv_rows(data, report))]
        else:
            raise ImportRejected(f"Filtypen {suffix or '(ingen)'} kan ikke læses. Brug .xlsx, .xlsm eller .csv.")
        return self._read_rows(sheets, context, report, wanted_sheet=sheet)

    # -- file formats ------------------------------------------------------------------------------------

    @staticmethod
    def _xlsx_sheets(data: bytes, report: ValidationReport) -> list[tuple[str, list[tuple]]]:
        import zipfile

        from openpyxl import load_workbook

        try:
            wb = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
        except (zipfile.BadZipFile, KeyError, OSError, ValueError) as exc:
            raise ImportRejected(
                "Filen kan ikke åbnes som Excel-fil. Den er måske beskadiget eller afkortet.", report
            ) from exc
        try:
            return [(ws.title, list(ws.iter_rows(values_only=True))) for ws in wb.worksheets]
        finally:
            wb.close()

    @staticmethod
    def _csv_rows(data: bytes, report: ValidationReport) -> list[tuple]:
        for encoding in ("utf-8-sig", "cp1252"):
            try:
                text = data.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:  # pragma: no cover - cp1252 decodes nearly everything
            raise ImportRejected("Filens tegnsæt kan ikke læses.", report)
        sample = text[:4096]
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=";,\t")
        except csv.Error:
            dialect = csv.excel
            dialect.delimiter = ";" if sample.count(";") > sample.count(",") else ","
        return [tuple(r) for r in csv.reader(io.StringIO(text), dialect)]

    # -- layout --------------------------------------------------------------------------------------------

    @staticmethod
    def _find_header(rows: list[tuple], columns: list) -> tuple[int, int] | None:
        """Returns (header row index, column offset) or None."""
        expected = [(c.column_index - 1, _norm_header(c.export_header)) for c in columns]
        first_header = _norm_header(columns[0].export_header)
        for r_idx, row in enumerate(rows[:HEADER_SCAN_ROWS]):
            cells = [_norm_header(v) for v in row]
            for offset, cell in enumerate(cells):
                if cell != first_header:
                    continue
                hits = sum(1 for idx, name in expected if offset + idx < len(cells) and cells[offset + idx] == name)
                if hits >= HEADER_MATCH_SHARE * len(expected):
                    return r_idx, offset
        return None

    def _read_rows(
        self,
        sheets: list[tuple[str, list[tuple]]],
        context: ImportContext,
        report: ValidationReport,
        wanted_sheet: str | None,
    ) -> ImportResult:
        columns = sorted(context.columns, key=lambda c: c.column_index)
        if not columns:
            raise ImportRejected("Der er ingen kolonneopsætning for importen.", report)
        found = None
        for title, rows in sheets:
            if wanted_sheet and title != wanted_sheet:
                continue
            hit = self._find_header(rows, columns)
            if hit:
                found = (title, rows, *hit)
                break
        if found is None:
            names = ", ".join(c.export_header for c in columns[:6])
            raise ImportRejected(
                f"Kolonneoverskrifterne blev ikke fundet. Filen skal have overskrifterne fra CMS100 ({names} …).",
                report,
            )
        title, rows, header_idx, offset = found
        report.sheet = title if title != "csv" else None
        report.header_row = header_idx + 1
        header_cells = rows[header_idx]
        for col in columns:
            pos = offset + col.column_index - 1
            actual = header_cells[pos] if pos < len(header_cells) else None
            if _norm_header(actual) != _norm_header(col.export_header):
                report.warn(
                    "header_mismatch",
                    "Kolonneoverskrift afviger fra den forventede; kolonnen læses ud fra placeringen",
                    detail_column=col.column_letter,
                    expected=col.export_header,
                    actual=actual,
                )
        data_rows = ((header_idx + 1 + i + 1, row) for i, row in enumerate(rows[header_idx + 1 :]))
        orders = list(self._convert(data_rows, columns, offset, context, report))
        report.rows_accepted = len(orders)
        self._post_checks(orders, context, report)
        return ImportResult(orders=orders, report=report)

    # -- rows ------------------------------------------------------------------------------------------------

    def _convert(
        self,
        data_rows: Iterable[tuple[int, tuple]],
        columns: list,
        offset: int,
        context: ImportContext,
        report: ValidationReport,
    ) -> Iterator[CanonicalOrder]:
        date_formats = tuple(context.settings.get("_accepted_date_formats") or ("excel_date", "yyyymmdd", "ddmmyy"))
        seen: set[str] = set()
        kinds: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        for row_no, row in data_rows:
            raw = {
                c.canonical_field: (
                    row[offset + c.column_index - 1] if offset + c.column_index - 1 < len(row) else None
                )
                for c in columns
            }
            if all(is_blank(v) for v in raw.values()):
                continue
            report.rows_read += 1
            values: dict[str, Any] = {"source_row": row_no}
            for col in columns:
                value = raw[col.canonical_field]
                if not is_blank(value) and col.type == "text":
                    kinds[col.canonical_field]["number" if isinstance(value, int | float) else "text"] += 1
                try:
                    values[col.canonical_field] = self._typed(value, col, date_formats, report, row_no)
                except ValueProblem as problem:
                    report.warn(
                        f"bad_{col.canonical_field}",
                        f"Kolonnen {col.export_header} ({col.column_letter}) kunne ikke læses og er sat tom: {problem}",
                        row_no,
                    )
                    values[col.canonical_field] = None
            order_no = values.get("order_no")
            if not order_no:
                report.reject("missing_order_no", "Rækken har intet ordrenummer", row_no)
                continue
            if order_no in seen:
                report.reject("duplicate_order_no", "Ordrenummeret findes allerede tidligere i filen", row_no)
                continue
            seen.add(order_no)
            yield CanonicalOrder(**values)
        for field, counts in kinds.items():
            if counts.get("number") and counts.get("text"):
                col = next(c for c in columns if c.canonical_field == field)
                report.warn(
                    "mixed_types_normalised",
                    f"Kolonnen {col.export_header} ({col.column_letter}) havde både tal og tekst; "
                    f"alle værdier er gjort til tekst",
                    column=col.column_letter,
                    numbers=counts["number"],
                    texts=counts["text"],
                )

    @staticmethod
    def _typed(value: Any, col, date_formats: tuple[str, ...], report: ValidationReport, row_no: int) -> Any:
        if col.type == "text":
            return to_text(value, col.pad_to)
        if col.type == "decimal":
            return to_decimal(value)
        if col.type == "date":
            parsed, _fmt = to_date(value, date_formats)
            return parsed
        if col.type == "time":
            return to_hhmm(value)
        raise ValueProblem(f"ukendt kolonnetype {col.type}")

    @staticmethod
    def _post_checks(orders: list[CanonicalOrder], context: ImportContext, report: ValidationReport) -> None:
        limit = context.settings.get("import_row_limit")
        if limit and report.rows_read >= int(limit):
            report.warn(
                "row_limit_reached",
                f"Filen har {report.rows_read:,} rækker, som er eksportens grænse. Den er sandsynligvis "
                f"afkortet, så ordrer kan mangle.".replace(",", "."),
                limit=int(limit),
                rows=report.rows_read,
            )
            if context.settings.get("import_row_limit_action") == "stop":
                report.blocked = True
        source = context.settings.get("schedule_number_source") or "schedule_no"
        for other in ("schedule_no", "schedule_no_alt1", "schedule_no_alt2"):
            if other == source:
                continue
            for order in orders:
                a, b = getattr(order, source), getattr(order, other)
                if (a or b) and a != b:
                    report.warn(
                        f"schedule_no_mismatch_{other}",
                        "Kolonnerne med schedule-nummer er ikke ens; den valgte kolonne bruges",
                        order.source_row,
                        compared=other,
                        used=source,
                    )
