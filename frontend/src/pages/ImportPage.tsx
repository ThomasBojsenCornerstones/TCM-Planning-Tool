import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRef, useState, type DragEvent } from "react";
import { useTranslation } from "react-i18next";
import { useNavigate } from "react-router-dom";
import type { TFunction } from "i18next";
import { api, ApiError, type Issue, type Report } from "../api/client";
import { Icon } from "../components/Icon";
import { Figures, Notice, PageHead } from "../components/ui";
import { formatDateTime, formatNumber } from "../format";
import { useImports } from "../state/data";
import { useFactory } from "../state/factory";

function rowsText(issue: Issue, t: TFunction) {
  if (!issue.rows.length) return null;
  const shown = issue.rows.slice(0, 6).join(", ");
  const more = issue.count - Math.min(issue.count, 6);
  return more > 0
    ? t("pages.import.rowsMore", { rows: shown, more: formatNumber(more) })
    : t("pages.import.rows", { rows: shown });
}

function IssueList({ report }: { report: Report }) {
  const { t } = useTranslation();
  const issues = [
    ...report.rejected.map((i) => ({ ...i, tone: "error" as const })),
    ...report.warnings.map((i) => ({ ...i, tone: "warning" as const })),
  ];
  if (!issues.length) {
    return (
      <Notice tone="success" title={t("pages.import.cleanTitle")}>
        {t("pages.import.cleanText")}
      </Notice>
    );
  }
  return (
    <div className="stack">
      {issues.map((i) => (
        <Notice key={`${i.tone}-${i.code}`} tone={i.tone} title={i.message_da}>
          <span className="muted">
            {formatNumber(i.count)} ×{" "}
            {i.tone === "error" ? t("pages.import.rejectedTitle") : t("pages.import.warningTitle")}
            {rowsText(i, t) && ` · ${rowsText(i, t)}`}
          </span>
        </Notice>
      ))}
    </div>
  );
}

export function ImportPage() {
  const { t } = useTranslation();
  const { factoryId } = useFactory();
  const qc = useQueryClient();
  const navigate = useNavigate();
  const input = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);
  const imports = useImports();
  const latest = imports.data?.[0];

  const upload = useMutation({
    mutationFn: (file: File) => api.upload(factoryId!, file),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["imports"] }),
  });
  const plan = useMutation({
    mutationFn: (importId: number) => api.createPlan(importId),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["plans"] });
      await qc.invalidateQueries({ queryKey: ["status"] });
      navigate("/plan");
    },
  });

  const pick = (files: FileList | null) => {
    if (files?.[0] && factoryId) upload.mutate(files[0]);
  };
  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setOver(false);
    pick(e.dataTransfer.files);
  };

  const report = latest?.report;
  const error = upload.error instanceof ApiError ? upload.error.messageDa : upload.error ? t("common.error") : null;

  return (
    <>
      <PageHead step={1} title={t("pages.import.title")} lead={t("pages.import.lead")} />

      <div
        className="drop"
        role="button"
        tabIndex={0}
        data-over={over}
        data-busy={upload.isPending}
        onClick={() => input.current?.click()}
        onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          setOver(true);
        }}
        onDragLeave={() => setOver(false)}
        onDrop={onDrop}
        data-testid="dropzone"
      >
        <span className="drop__icon">
          <Icon name="upload" size={26} />
        </span>
        <div>
          <div className="drop__title">
            {upload.isPending ? t("pages.import.reading") : t("pages.import.dropTitle")}
          </div>
          <div className="drop__text">{t("pages.import.dropText")}</div>
        </div>
        <span className="btn btn--ghost">{t("pages.import.choose")}</span>
        <input
          ref={input}
          type="file"
          accept=".xlsx,.xlsm,.csv"
          hidden
          data-testid="file-input"
          onChange={(e) => {
            pick(e.target.files);
            e.target.value = "";
          }}
        />
        {upload.isPending && <span className="progress" aria-hidden />}
      </div>

      {error && (
        <div className="section">
          <Notice tone="error" title={t("pages.import.rejectedFile")}>
            {error}
          </Notice>
        </div>
      )}

      {latest && report && (
        <div className="report">
          <div>
            <div className="file-line">
              <Icon name="file" />
              <div>
                <div className="file-line__name">{latest.filename}</div>
                <div className="code">
                  {latest.created_at && formatDateTime(latest.created_at)}
                  {report.header_row &&
                    ` · ${
                      report.sheet
                        ? t("pages.import.where", { sheet: report.sheet, row: report.header_row })
                        : t("pages.import.whereCsv", { row: report.header_row })
                    }`}
                </div>
              </div>
            </div>
            <div className="section">
              <Figures
                items={[
                  { label: t("pages.import.read"), value: formatNumber(report.rows_read) },
                  { label: t("pages.import.accepted"), value: formatNumber(report.rows_accepted), tone: "primary" },
                  {
                    label: t("pages.import.rejected"),
                    value: formatNumber(report.rejected.reduce((s, i) => s + i.count, 0)),
                  },
                  {
                    label: t("pages.import.warnings"),
                    value: formatNumber(report.warnings.reduce((s, i) => s + i.count, 0)),
                    tone: report.warnings.length ? "warning" : undefined,
                  },
                ]}
              />
            </div>
            <div className="section">
              <div className="section__head">
                <h2>{t("pages.import.issuesTitle")}</h2>
              </div>
              <IssueList report={report} />
            </div>
          </div>

          <aside className="next">
            {report.blocked ? (
              <>
                <div className="next__title">{t("pages.import.blockedTitle")}</div>
                <p>{t("pages.import.blockedText")}</p>
              </>
            ) : (
              <>
                <div className="next__title">{t("pages.import.nextTitle")}</div>
                <p>{t("pages.import.nextText")}</p>
                <button
                  className="btn btn--primary btn--large"
                  disabled={plan.isPending}
                  onClick={() => plan.mutate(latest.id)}
                >
                  {plan.isPending ? t("pages.import.planning") : t("pages.import.makePlan")}
                  <Icon name="arrow" size={16} />
                </button>
              </>
            )}
          </aside>
        </div>
      )}
    </>
  );
}
