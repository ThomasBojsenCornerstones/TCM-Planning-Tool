import { useTranslation } from "react-i18next";
import { Empty, PageHead } from "../components/ui";
import { formatDateTime, formatNumber } from "../format";
import { usePlans } from "../state/data";

export function HistoryPage() {
  const { t } = useTranslation();
  const { data, isLoading } = usePlans();
  const h = (k: string) => t(`pages.history.${k}`);
  return (
    <>
      <PageHead title={h("title")} lead={h("lead")} />
      {!isLoading && !data?.length && (
        <Empty
          title={h("emptyTitle")}
          text={h("emptyText")}
          action={{ to: "/hent-ordrer", label: t("common.goToImport") }}
        />
      )}
      {!!data?.length && (
        <section className="panel panel--pad">
          <table className="mini-table runs">
            <thead>
              <tr>
                <th>{h("when")}</th>
                <th>{h("file")}</th>
                <th className="num">{h("orders")}</th>
                <th className="num">{h("inPlan")}</th>
                <th className="num">{h("blocks")}</th>
                <th className="num">{h("flagged")}</th>
                <th className="num">{h("decisions")}</th>
                <th className="num">{h("scheduled")}</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.map((r, i) => (
                <tr key={r.id} className={i === 0 ? "current" : undefined}>
                  <td>{r.created_at ? formatDateTime(r.created_at) : "–"}</td>
                  <td>{r.filename}</td>
                  <td className="num">{formatNumber(r.summary.orders)}</td>
                  <td className="num">{formatNumber(r.summary.in_plan)}</td>
                  <td className="num">{formatNumber(r.summary.blocks)}</td>
                  <td className="num">{formatNumber(r.summary.without_rule)}</td>
                  <td className="num">{formatNumber(r.summary.needs_decision)}</td>
                  <td className="num">
                    {r.scheduled_blocks} / {r.summary.blocks}
                  </td>
                  <td>{i === 0 && <span className="badge badge--primary">{h("current")}</span>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      )}
    </>
  );
}
