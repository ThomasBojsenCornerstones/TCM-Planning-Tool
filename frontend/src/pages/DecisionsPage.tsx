import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, type PlanItem } from "../api/client";
import { Empty, Named, PageHead } from "../components/ui";
import { WhyDrawer } from "../components/WhyDrawer";
import { formatNumber } from "../format";
import { useCurrentPlan } from "../state/data";
import { useFactory } from "../state/factory";

const REASONS = ["missing_rule", "missing_gtc", "missing_dimensions", "schedule_no_mismatch"] as const;
const PREVIEW = 8;

function Reason({
  reason,
  items,
  groupNames,
  legacy,
  onOpen,
}: {
  reason: (typeof REASONS)[number];
  items: PlanItem[];
  groupNames: Map<string, string | null>;
  legacy: boolean;
  onOpen: (item: PlanItem) => void;
}) {
  const { t } = useTranslation();
  const [all, setAll] = useState(false);
  const byGroup = useMemo(() => {
    const m = new Map<string, number>();
    for (const it of items) m.set(it.values.item_group ?? "–", (m.get(it.values.item_group ?? "–") ?? 0) + 1);
    return [...m.entries()].sort((a, b) => b[1] - a[1]);
  }, [items]);
  const text =
    reason === "missing_rule"
      ? t(`pages.decisions.reasons.missing_rule.${legacy ? "legacy" : "decide"}`)
      : t(`pages.decisions.reasons.${reason}.text`);
  const shown = all ? items : items.slice(0, PREVIEW);
  return (
    <section className="reason" data-testid={`reason-${reason}`}>
      <div className="reason__count">
        {formatNumber(items.length)}
        <small>{t("pages.decisions.orders")}</small>
      </div>
      <div>
        <div className="reason__title">{t(`pages.decisions.reasons.${reason}.title`)}</div>
        <p className="reason__text">{text}</p>
        <div className="chips" aria-label={t("pages.decisions.itemGroups")}>
          {byGroup.map(([group, n]) => (
            <span className="chip" key={group}>
              <Named name={groupNames.get(group)} code={group} /> <strong>{formatNumber(n)}</strong>
            </span>
          ))}
        </div>
        <table className="mini-table">
          <thead>
            <tr>
              <th>{t("pages.plan.columns.order")}</th>
              <th>{t("pages.plan.columns.item")}</th>
              <th>{t("pages.plan.columns.itemGroup")}</th>
              <th className="num">{t("pages.plan.columns.pos")}</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {shown.map((it) => (
              <tr key={it.values.order_no} onClick={() => onOpen(it)}>
                <td>{it.values.order_no}</td>
                <td>{it.values.item_name}</td>
                <td>
                  <Named name={groupNames.get(it.values.item_group ?? "")} code={it.values.item_group} />
                </td>
                <td className="num">{it.position != null ? formatNumber(it.position) : "–"}</td>
                <td>
                  {it.position != null ? (
                    <span className="badge badge--neutral">{t("pages.decisions.inPlan")}</span>
                  ) : (
                    <span className="badge badge--warning">{t("pages.decisions.waiting")}</span>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length > PREVIEW && (
          <p className="more">
            <button className="link-btn" onClick={() => setAll(!all)}>
              {all ? t("common.showFewer") : t("common.showAll", { n: formatNumber(items.length) })}
            </button>
          </p>
        )}
      </div>
    </section>
  );
}

export function DecisionsPage() {
  const { t } = useTranslation();
  const { factoryId } = useFactory();
  const { plan, hasPlan, isLoading } = useCurrentPlan();
  const [selected, setSelected] = useState<PlanItem | null>(null);
  const groups = useQuery({
    queryKey: ["item-groups", factoryId],
    queryFn: () => api.itemGroups(factoryId!),
    enabled: !!factoryId,
  });
  const groupNames = useMemo(
    () => new Map((groups.data ?? []).map((g) => [g.item_group, g.business_name_da])),
    [groups.data],
  );
  const byReason = useMemo(
    () =>
      REASONS.map((r) => ({
        reason: r,
        items: (plan?.items ?? []).filter((i) => i.flags.includes(r) || i.needs_decision.includes(r)),
      })).filter((g) => g.items.length),
    [plan],
  );
  const legacy = plan?.items.some((i) => i.values.flag) ?? true;

  return (
    <>
      <PageHead step={3} title={t("pages.decisions.title")} lead={t("pages.decisions.lead")} />
      {!hasPlan && !isLoading && (
        <Empty
          title={t("pages.plan.emptyTitle")}
          text={t("pages.plan.emptyText")}
          action={{ to: "/hent-ordrer", label: t("common.goToImport") }}
        />
      )}
      {plan && byReason.length === 0 && (
        <Empty
          title={t("pages.decisions.emptyTitle")}
          text={t("pages.decisions.emptyText")}
          action={{ to: "/tidsplan", label: t("common.goToSchedule") }}
        />
      )}
      {byReason.map((g) => (
        <Reason
          key={g.reason}
          reason={g.reason}
          items={g.items}
          groupNames={groupNames}
          legacy={legacy}
          onOpen={setSelected}
        />
      ))}
      {plan && (
        <WhyDrawer planId={plan.id} item={selected} total={plan.summary.in_plan} onClose={() => setSelected(null)} />
      )}
    </>
  );
}
