import { Fragment } from "react";
import { useTranslation } from "react-i18next";
import { NavLink } from "react-router-dom";
import { WORKFLOW } from "../routes";
import { isScheduled, useBlocks, useCurrentPlan, useImports } from "../state/data";
import { Icon } from "./Icon";

type StationState = "todo" | "done" | "attention";

/** The planner's five steps drawn as a production line; each station shows where the work stands. */
export function Rail() {
  const { t } = useTranslation();
  const imports = useImports().data;
  const { plan } = useCurrentPlan();
  const blocks = useBlocks(plan);
  const latestImport = imports?.[0];
  const planIsCurrent = !!plan && !!latestImport && plan.import_id === latestImport.id;
  const toDecide = plan ? plan.items.filter((i) => i.flags.length || i.needs_decision.length).length : 0;
  const scheduled = plan ? blocks.filter((b) => isScheduled(plan, b.block)).length : 0;
  const allScheduled = !!plan && blocks.length > 0 && scheduled === blocks.length;

  const stations: Record<string, { state: StationState; meta: string }> = {
    import: latestImport
      ? { state: "done", meta: t("rail.orders", { count: latestImport.orders }) }
      : { state: "todo", meta: t("rail.noFile") },
    plan: planIsCurrent
      ? { state: "done", meta: t("rail.blocks", { count: plan!.summary.blocks }) }
      : { state: "todo", meta: t("rail.waiting") },
    decisions: !planIsCurrent
      ? { state: "todo", meta: t("rail.waiting") }
      : toDecide
        ? { state: "attention", meta: t("rail.toDecide", { count: toDecide }) }
        : { state: "done", meta: t("rail.nothingToDecide") },
    schedule: !planIsCurrent
      ? { state: "todo", meta: t("rail.waiting") }
      : { state: allScheduled ? "done" : "todo", meta: t("rail.scheduled", { done: scheduled, total: blocks.length }) },
    send:
      allScheduled && planIsCurrent
        ? { state: "done", meta: t("rail.ready") }
        : { state: "todo", meta: t("rail.notReady") },
  };

  return (
    <div className="line" aria-label={t("menu.workflow")}>
      {WORKFLOW.map((item, i) => {
        const s = stations[item.key];
        const prevDone = i > 0 && stations[WORKFLOW[i - 1].key].state !== "todo";
        return (
          <Fragment key={item.key}>
            {i > 0 && <span className="connector" data-done={prevDone && s.state !== "todo"} aria-hidden />}
            <NavLink to={item.path} className="station" data-state={s.state} data-testid={`nav-${item.key}`}>
              <span className="station__dot" aria-hidden>
                {s.state === "done" ? <Icon name="check" size={13} /> : s.state === "attention" ? "!" : item.step}
              </span>
              <span className="station__text">
                <span className="station__label">{t(`menu.${item.key}`)}</span>
                <span className="station__meta">{s.meta}</span>
              </span>
            </NavLink>
          </Fragment>
        );
      })}
    </div>
  );
}
