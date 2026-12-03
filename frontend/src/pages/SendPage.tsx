import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api } from "../api/client";
import { Icon } from "../components/Icon";
import { Empty, PageHead } from "../components/ui";
import { formatNumber } from "../format";
import { isScheduled, useBlocks, useCurrentPlan } from "../state/data";

/** The first columns are what the planner recognises; the rest are constants or empty. */
const PREVIEW_COLUMNS = 12;

export function SendPage() {
  const { t } = useTranslation();
  const { plan, hasPlan, isLoading } = useCurrentPlan();
  const blocks = useBlocks(plan);
  const preview = useQuery({
    queryKey: ["export-preview", plan?.id, plan?.schedule],
    queryFn: () => api.exportPreview(plan!.id),
    enabled: !!plan,
  });

  if (!hasPlan && !isLoading) {
    return (
      <>
        <PageHead step={5} title={t("pages.send.title")} lead={t("pages.send.lead")} />
        <Empty
          title={t("pages.send.emptyTitle")}
          text={t("pages.send.emptyText")}
          action={{ to: "/hent-ordrer", label: t("common.goToImport") }}
        />
      </>
    );
  }
  if (!plan) return <PageHead step={5} title={t("pages.send.title")} lead={t("common.loading")} />;

  const done = blocks.filter((b) => isScheduled(plan, b.block)).length;
  const flagged = plan.items.filter((i) => i.flags.length).length;
  const waiting = plan.summary.needs_decision;
  const ready = done === blocks.length && blocks.length > 0;
  const checks = [
    {
      ok: true,
      title: t("pages.send.checks.plan"),
      text: t("pages.send.checks.planText", {
        orders: t("common.ordersCount", { count: plan.summary.in_plan }),
        blocks: plan.summary.blocks,
      }),
    },
    {
      ok: ready,
      title: t("pages.send.checks.scheduled"),
      text: t("pages.send.checks.scheduledText", { done, total: blocks.length }),
    },
    {
      ok: waiting === 0,
      title: t("pages.send.checks.decisions"),
      text: waiting ? t("pages.send.checks.decisionsText", { count: waiting }) : t("pages.send.checks.decisionsOk"),
    },
    {
      ok: flagged === 0,
      title: t("pages.send.checks.flagged"),
      text: t("pages.send.checks.flaggedText", { count: flagged }),
    },
  ];
  const fields = preview.data?.fields.slice(0, PREVIEW_COLUMNS) ?? [];

  return (
    <>
      <PageHead step={5} title={t("pages.send.title")} lead={t("pages.send.lead")} />
      <div className="send">
        <div>
          <ul className="checklist">
            {checks.map((c) => (
              <li key={c.title} data-ok={c.ok}>
                <span className="checklist__mark">{c.ok ? <Icon name="check" size={14} /> : "!"}</span>
                <div>
                  <div className="checklist__title">{c.title}</div>
                  <div className="checklist__text">{c.text}</div>
                </div>
              </li>
            ))}
          </ul>
          <div className="send__cta">
            <a
              className="btn btn--primary btn--large"
              href={ready ? api.exportUrl(plan.id) : undefined}
              aria-disabled={!ready}
              download
            >
              <Icon name="download" size={16} />
              {t("pages.send.download")}
            </a>
            <span className="muted">{ready ? t("pages.send.ready") : t("pages.send.notReady")}</span>
          </div>
        </div>
        <section className="filepreview">
          <div className="filepreview__head">
            <h2>{t("pages.send.preview")}</h2>
            {preview.data && (
              <span className="code">
                {t("pages.send.previewMeta", {
                  rows: formatNumber(preview.data.total_rows),
                  columns: preview.data.fields.length,
                })}
              </span>
            )}
          </div>
          <div className="filepreview__scroll">
            <table className="sheet">
              <thead>
                <tr>
                  {fields.map((f) => (
                    <th key={f}>{f}</th>
                  ))}
                  <th>…</th>
                </tr>
                <tr>
                  {preview.data?.descriptions.slice(0, PREVIEW_COLUMNS).map((d, i) => (
                    <th key={i}>{d}</th>
                  ))}
                  <th />
                </tr>
              </thead>
              <tbody>
                {preview.data?.rows.map((r, i) => (
                  <tr key={i}>
                    {fields.map((f) => (
                      <td key={f}>{r[f] ?? ""}</td>
                    ))}
                    <td />
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      </div>
    </>
  );
}
