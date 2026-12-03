import * as Checkbox from "@radix-ui/react-checkbox";
import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";
import { api, ApiError, type Plan } from "../api/client";
import { Icon } from "../components/Icon";
import { Empty, Notice, PageHead } from "../components/ui";
import { formatIsoDay, formatNumber } from "../format";
import { isScheduled, useBlocks, useCurrentPlan, type Block } from "../state/data";

function Check({
  checked,
  onChange,
  label,
}: {
  checked: boolean | "indeterminate";
  onChange: (v: boolean) => void;
  label: string;
}) {
  return (
    <Checkbox.Root
      className="check"
      checked={checked}
      onCheckedChange={(v) => onChange(v === true)}
      onClick={(e) => e.stopPropagation()}
      aria-label={label}
    >
      <Checkbox.Indicator>
        <Icon name={checked === "indeterminate" ? "minus" : "check"} size={12} />
      </Checkbox.Indicator>
    </Checkbox.Root>
  );
}

function When({ plan, block }: { plan: Plan; block: number }) {
  const { t } = useTranslation();
  const s = plan.schedule?.[String(block)] ?? {};
  const missing = <span className="when when--missing">{t("pages.schedule.notSet")}</span>;
  return (
    <>
      <span>{s.start_date ? <span className="when">{formatIsoDay(s.start_date)}</span> : missing}</span>
      <span>{s.start_time ? <span className="when">{s.start_time}</span> : missing}</span>
      <span>{s.schedule_no ? <span className="when">{s.schedule_no}</span> : missing}</span>
    </>
  );
}

export function SchedulePage() {
  const { t } = useTranslation();
  const qc = useQueryClient();
  const { plan, hasPlan, isLoading } = useCurrentPlan();
  const blocks = useBlocks(plan);
  const [selected, setSelected] = useState<Set<number>>(new Set());
  const [date, setDate] = useState("");
  const [time, setTime] = useState("");
  const [scheduleNo, setScheduleNo] = useState("");

  const groups = useMemo(() => {
    const out: { key: string; name: string; gtc: string | null; blocks: Block[] }[] = [];
    for (const b of blocks) {
      const key = b.gtc ?? "";
      let g = out[out.length - 1];
      if (!g || g.key !== key) {
        g = { key, name: b.gtcDescription ?? b.gtc ?? t("common.noGtc"), gtc: b.gtc, blocks: [] };
        out.push(g);
      }
      g.blocks.push(b);
    }
    return out;
  }, [blocks, t]);

  const save = useMutation({
    mutationFn: () =>
      api.setSchedule(plan!.id, {
        blocks: [...selected],
        start_date: date || undefined,
        start_time: time || undefined,
        schedule_no: scheduleNo || undefined,
      }),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ["plan", plan!.id] });
      await qc.invalidateQueries({ queryKey: ["plans"] });
      setSelected(new Set());
    },
  });

  const toggle = (ids: number[], on: boolean) =>
    setSelected((prev) => {
      const next = new Set(prev);
      ids.forEach((id) => (on ? next.add(id) : next.delete(id)));
      return next;
    });

  if (!hasPlan && !isLoading) {
    return (
      <>
        <PageHead step={4} title={t("pages.schedule.title")} lead={t("pages.schedule.lead")} />
        <Empty
          title={t("pages.schedule.emptyTitle")}
          text={t("pages.schedule.emptyText")}
          action={{ to: "/hent-ordrer", label: t("common.goToImport") }}
        />
      </>
    );
  }
  if (!plan) return <PageHead step={4} title={t("pages.schedule.title")} lead={t("common.loading")} />;

  const done = blocks.filter((b) => isScheduled(plan, b.block)).length;
  const c = (k: string) => t(`pages.schedule.columns.${k}`);

  return (
    <>
      <PageHead
        step={4}
        title={t("pages.schedule.title")}
        lead={t("pages.schedule.lead")}
        actions={
          <div className="meter" aria-label={t("pages.schedule.progress", { done, total: blocks.length })}>
            <span className="code">{t("pages.schedule.progress", { done, total: blocks.length })}</span>
            <span className="meter__track">
              <span className="meter__fill" style={{ width: `${(done / Math.max(1, blocks.length)) * 100}%` }} />
            </span>
          </div>
        }
      />
      {save.error && (
        <Notice tone="error" title={t("common.error")}>
          {save.error instanceof ApiError ? save.error.messageDa : null}
        </Notice>
      )}
      <div className="blocks" data-testid="blocks">
        <div className="blocks__row blocks__row--head">
          <span />
          <span>{c("block")}</span>
          <span>{c("family")}</span>
          <span className="num">{c("orders")}</span>
          <span className="num">{c("positions")}</span>
          <span>{c("date")}</span>
          <span>{c("time")}</span>
          <span>{c("scheduleNo")}</span>
        </div>
        {groups.map((g) => {
          const ids = g.blocks.map((b) => b.block);
          const n = ids.filter((id) => selected.has(id)).length;
          const state = n === 0 ? false : n === ids.length ? true : "indeterminate";
          return (
            <div key={g.key}>
              <div className="blocks__group">
                <Check
                  checked={state}
                  onChange={(v) => toggle(ids, v)}
                  label={t("pages.schedule.selectGroup", { name: g.name })}
                />
                <span className="grid__band-title">
                  <span className="grid__band-name">{g.name}</span>
                  {g.gtc && g.gtc !== g.name && <span className="code">{g.gtc}</span>}
                </span>
                <span className="code">{t("rail.blocks", { count: g.blocks.length })}</span>
              </div>
              {g.blocks.map((b) => (
                <div
                  key={b.block}
                  className="blocks__row"
                  data-selected={selected.has(b.block)}
                  onClick={() => toggle([b.block], !selected.has(b.block))}
                >
                  <Check
                    checked={selected.has(b.block)}
                    onChange={(v) => toggle([b.block], v)}
                    label={t("pages.schedule.selectBlock", { block: b.block })}
                  />
                  <span>
                    <span className="block-num">{b.block}</span>
                  </span>
                  <span>
                    <strong>{b.family || t("common.noRule")}</strong>{" "}
                    <span className="muted">
                      · {b.primaryDimension ? t(`dimension.${b.primaryDimension}`) : ""} {formatNumber(b.primaryValue)}{" "}
                      mm
                    </span>
                  </span>
                  <span className="num">{formatNumber(b.items.length)}</span>
                  <span className="num muted">
                    {b.first === b.last ? formatNumber(b.first) : `${formatNumber(b.first)}–${formatNumber(b.last)}`}
                  </span>
                  <When plan={plan} block={b.block} />
                </div>
              ))}
            </div>
          );
        })}
      </div>

      {selected.size > 0 && (
        <form
          className="actionbar"
          onSubmit={(e) => {
            e.preventDefault();
            save.mutate();
          }}
          data-testid="actionbar"
        >
          <div className="actionbar__count">
            <strong>{selected.size}</strong>
            <span>{t("pages.schedule.selected")}</span>
          </div>
          <label className="field">
            <span className="field__label">{t("pages.schedule.date")}</span>
            <input className="input" type="date" value={date} onChange={(e) => setDate(e.target.value)} />
          </label>
          <label className="field">
            <span className="field__label">{t("pages.schedule.time")}</span>
            <input className="input" type="time" value={time} onChange={(e) => setTime(e.target.value)} />
          </label>
          <label className="field">
            <span className="field__label">{t("pages.schedule.scheduleNo")}</span>
            <input
              className="input"
              value={scheduleNo}
              inputMode="numeric"
              onChange={(e) => setScheduleNo(e.target.value)}
              placeholder="000000000"
            />
          </label>
          <button className="btn btn--primary" type="submit" disabled={save.isPending}>
            {save.isPending ? t("pages.schedule.saving") : t("pages.schedule.apply")}
          </button>
          <button className="btn btn--quiet" type="button" onClick={() => setSelected(new Set())}>
            {t("pages.schedule.clear")}
          </button>
        </form>
      )}
    </>
  );
}
