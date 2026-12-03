import * as Dialog from "@radix-ui/react-dialog";
import { useQuery } from "@tanstack/react-query";
import { useTranslation } from "react-i18next";
import { api, type PlanItem } from "../api/client";
import { formatMm, formatNumber } from "../format";
import { explain } from "./explain";
import { Icon } from "./Icon";

const STEPS = ["1", "2", "3", "4", "5"];

export function WhyDrawer({
  planId,
  item,
  total,
  onClose,
}: {
  planId: number;
  item: PlanItem | null;
  total: number;
  onClose: () => void;
}) {
  const { t } = useTranslation();
  const orderNo = item?.values.order_no;
  const { data, isLoading } = useQuery({
    queryKey: ["trace", planId, orderNo],
    queryFn: () => api.trace(planId, orderNo!),
    enabled: !!orderNo,
  });
  const v = item?.values;
  const first = v?.primary_dimension;
  return (
    <Dialog.Root open={!!item} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        <Dialog.Overlay className="overlay" />
        <Dialog.Content className="drawer" aria-describedby={undefined}>
          {item && v && (
            <>
              <div className="drawer__head">
                <span className="eyebrow">{t("pages.why.title")}</span>
                <Dialog.Title className="drawer__title">{v.order_no}</Dialog.Title>
                <p className="drawer__sub">{v.item_name}</p>
                <Dialog.Close className="drawer__close" aria-label={t("pages.why.close")}>
                  <Icon name="close" size={20} />
                </Dialog.Close>
                <div className="position">
                  <div className="position__item">
                    <span className="position__value">{item.position != null ? formatNumber(item.position) : "–"}</span>
                    <span className="position__label">
                      {item.position != null
                        ? `${t("pages.why.position")} ${t("pages.why.of", { total: formatNumber(total) })}`
                        : t("pages.why.notPlaced")}
                    </span>
                  </div>
                  <div className="position__item">
                    <span className="position__value">{item.block ?? "–"}</span>
                    <span className="position__label">{t("pages.why.block")}</span>
                  </div>
                  <div className="position__item">
                    <span className="position__value">{formatNumber(v.primary_sort_value)}</span>
                    <span className="position__label">{first ? t(`dimension.${first}`) : t("common.noRule")}</span>
                  </div>
                </div>
              </div>
              <div className="drawer__body">
                <div className="summary-path" aria-label={t("pages.why.path")}>
                  <span>{v.gtc_description ?? v.gtc ?? t("common.noGtc")}</span>
                  <span className="summary-path__arrow">→</span>
                  <span>{v.family || t("common.noRule")}</span>
                  <span className="summary-path__arrow">→</span>
                  <span>
                    {first === "width" ? t("common.widthFirst") : first === "height" ? t("common.heightFirst") : "–"}
                  </span>
                  <span className="summary-path__arrow">→</span>
                  <span>
                    {formatMm(v.primary_sort_value)} · {formatMm(v.secondary_sort_value)}
                  </span>
                </div>
                {isLoading && <p className="muted">{t("pages.why.loading")}</p>}
                <ol className="timeline">
                  {STEPS.map((step) => {
                    const entries = (data?.trace ?? []).filter((e) => e.step === step);
                    if (!entries.length) return null;
                    return (
                      <li className="timeline__step" key={step}>
                        <span className="timeline__num">{step}</span>
                        <div>
                          <div className="timeline__title">{t(`steps.${step}`)}</div>
                          {entries.map((e, i) => {
                            const { text, quiet } = explain(e, t);
                            return (
                              <div className="timeline__entry" data-quiet={quiet} key={`${e.rule}-${i}`}>
                                <div className="timeline__text">{text}</div>
                                <div className="timeline__meta">
                                  {t("pages.why.ruleMeta", {
                                    rule: e.rule,
                                    version: e.version,
                                    status: t(`rule.status.${e.status}`).toLowerCase(),
                                  })}
                                </div>
                              </div>
                            );
                          })}
                        </div>
                      </li>
                    );
                  })}
                </ol>
              </div>
            </>
          )}
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
